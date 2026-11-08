# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The signal escape of the FPGA (U1): an exact solution with an integer
linear program (ILP).

    python escape_u1.py build/base.json escape/u1.json

Needs the system Python with numpy and scipy (HiGHS, scipy.optimize.milp).
The input is the dump of the board after the placement and the fixed
fanout (make_pcb.py writes build/base.json).  The output is committed; make_pcb.py
reads it and adds the tracks and vias.

Model.  The lattice has a 0.25 mm pitch; the balls are at the even nodes.
A track goes along lattice edges (also diagonal).  An edge is legal on L1
(F.Cu) if the track (0.089 mm) has 0.089 mm clearance to each ball pad
that is not an end of the edge.  An edge is legal on L2 (In1.Cu) if it has
the clearance to the copper of the fixed fanout on L2 (V1 lands, hop
stubs).  Each signal ball is the source of one flow to a border node
(0.5 mm outside the outer ball centres) on one of the four sides.  An L2
flow starts with a V1 in the ball pad and ends with a V1 at the border
node.  The constraints:

  - flow conservation for each side group and layer;
  - one flow through each node and layer;
  - the clearance claims: an edge claims each node within one track
    pitch (0.178 mm); a claimed node cannot carry another flow;
  - the V1 lands (0.22 mm) at the L2 starts and ends keep the via
    clearance to other edges.

Cost: the track length, a higher cost on L2, and a cost for the distance
from the exit to the other pads of the net (so that a net leaves on the
side of its destination).
"""
import collections
import hashlib
import json
import math
import sys
import time

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

U = 0.25                    # lattice pitch
W = 0.089                   # track width
CLR = 0.089                 # clearance
R_BALL = 0.115              # U1 pad radius
R_VIA = 0.11                # V1 land radius
PADREACH = R_BALL + W / 2 + CLR
VREACH = R_VIA + W / 2 + CLR
TRK = W + CLR
LO, HI = -2, 36             # the border nodes (balls at 0 .. 34)
L2COST = 3.0                # cost factor of an L2 edge
DEST = 1.5                  # cost of 1 mm from the exit to the destination
DIRS = ((1, 0), (0, 1), (1, 1), (1, -1), (-1, 0), (0, -1), (-1, -1), (-1, 1))
GROUPS = ("N", "S", "E", "W")


def is_signal(net):
    return bool(net) and net != "GND" and not net.startswith("+") and not net.startswith("DDR_VDD")


def segdist(p, a, b):
    """Distance in mm from lattice point p to the segment a-b."""
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    ll = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / ll)) if ll else 0.0
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy) * U


def nodes_near(a, b, r):
    res = []
    for i in range(min(a[0], b[0]) - 2, max(a[0], b[0]) + 3):
        for j in range(min(a[1], b[1]) - 2, max(a[1], b[1]) + 3):
            if LO <= i <= HI and LO <= j <= HI and segdist((i, j), a, b) < r - 1e-6:
                res.append((i, j))
    return res


def side(n):
    s = []
    if n[0] == LO:
        s.append("W")
    if n[0] == HI:
        s.append("E")
    if n[1] == LO:
        s.append("N")
    if n[1] == HI:
        s.append("S")
    return s[0] if len(s) == 1 else (None if not s else "corner")


def main(src, dst):
    with open(src, "rb") as f:
        base = hashlib.sha256(f.read()).hexdigest()[:16]
    with open(src, encoding="utf-8") as f:
        d = json.load(f)
    u1 = [p for p in d["pads"] if p["ref"] == "U1"]
    x0 = min(p["x"] for p in u1)
    y0 = min(p["y"] for p in u1)

    def lat(x, y):
        return ((x - x0) / U, (y - y0) / U)

    def mm(n):
        return (round(x0 + n[0] * U, 4), round(y0 + n[1] * U, 4))

    balls = {(round((p["x"] - x0) / 0.5) * 2, round((p["y"] - y0) / 0.5) * 2): p for p in u1}
    others = collections.defaultdict(list)
    for p in d["pads"]:
        if p["ref"] != "U1" and p["net"]:
            others[p["net"]].append((p["x"], p["y"]))
    # the copper of the fixed fanout on L2
    circ = [lat(v["x"], v["y"]) for v in d["vias"] if "I1" in (v["top"], v["bot"])]
    segs = [(lat(t["x1"], t["y1"]), lat(t["x2"], t["y2"])) for t in d["tracks"] if t["layer"] == "I1"]

    def legal1(a, b):
        for i in range(min(a[0], b[0]) - 2, max(a[0], b[0]) + 3):
            for j in range(min(a[1], b[1]) - 2, max(a[1], b[1]) + 3):
                if (i, j) in balls and (i, j) not in (a, b) and segdist((i, j), a, b) < PADREACH - 1e-6:
                    return False
        return True

    def legal2(a, b):
        for c in circ:
            if abs(c[0] - a[0]) <= 4 and abs(c[1] - a[1]) <= 4 and segdist(c, a, b) < VREACH - 1e-6:
                return False
        pts = [(a[0] + (b[0] - a[0]) * t / 4, a[1] + (b[1] - a[1]) * t / 4) for t in range(5)]
        for s in segs:
            if abs(s[0][0] - a[0]) > 6 or abs(s[0][1] - a[1]) > 6:
                continue
            dd = min(min(segdist(p, s[0], s[1]) for p in pts), segdist(s[0], a, b), segdist(s[1], a, b))
            if dd < TRK - 1e-6:
                return False
        return True

    nodes = [(i, j) for i in range(LO, HI + 1) for j in range(LO, HI + 1)]
    edges = {1: [], 2: []}
    for a in nodes:
        for di, dj in DIRS:
            b = (a[0] + di, a[1] + dj)
            if not (LO <= b[0] <= HI and LO <= b[1] <= HI):
                continue
            ln = math.hypot(di, dj)
            if legal1(a, b):
                edges[1].append((a, b, ln, nodes_near(a, b, TRK)))
            if legal2(a, b):
                edges[2].append((a, b, ln, nodes_near(a, b, TRK)))
    print("escape_u1: %d L1 edges, %d L2 edges" % (len(edges[1]), len(edges[2])), flush=True)

    srcs = {}
    for n, p in balls.items():
        if is_signal(p["net"]):
            o = others[p["net"]]
            dest = (sum(q[0] for q in o) / len(o), sum(q[1] for q in o) / len(o)) if o else mm(n)
            srcs[n] = dict(p, dest=dest)

    def exitpt(n, g):
        return {"N": (n[0], LO), "S": (n[0], HI), "W": (LO, n[1]), "E": (HI, n[1])}[g]

    def cand(n):
        i, j = n[0] / 2, n[1] / 2
        dd = {"N": j, "S": 17 - j, "W": i, "E": 17 - i}
        m = min(dd.values())
        return [g for g in GROUPS if dd[g] <= m + 2.1]

    def sidecost(n, g):
        x, y = mm(exitpt(n, g))
        dx, dy = srcs[n]["dest"]
        return DEST * (abs(x - dx) + abs(y - dy))

    # --- the model
    var = {}

    def v_(key):
        if key not in var:
            var[key] = len(var)
        return var[key]

    cost = {}
    inc, outc, edge_of = {}, {}, {}
    for l in (1, 2):
        for g in GROUPS:
            for k, (a, b, ln, cl) in enumerate(edges[l]):
                if a in balls and a not in srcs:
                    continue
                if b in balls:
                    continue                 # never into a ball
                if side(a) is not None:
                    continue                 # never out of a border node
                sb = side(b)
                if sb is not None and sb != g:
                    continue                 # only into the sinks of its own side
                v = v_(("x", g, l, k))
                cost[v] = ln * (1 if l == 1 else L2COST)
                outc.setdefault((g, l, a), []).append(v)
                inc.setdefault((g, l, b), []).append(v)
                edge_of[v] = (g, l, k)
    S = {}
    for n in srcs:
        for g in cand(n):
            for l in (1, 2):
                v = v_(("s", n, g, l))
                S[(n, g, l)] = v
                cost[v] = -1000 + sidecost(n, g) + (5 if l == 2 else 0)
    rows, cols, vals, lo, hi = [], [], [], [], []

    def add(co, a, b):
        r = len(lo)
        for c, val in co:
            rows.append(r)
            cols.append(c)
            vals.append(val)
        lo.append(a)
        hi.append(b)

    for key in set(outc) | set(inc):
        g, l, n = key
        if side(n) is not None:
            continue
        co = [(v, 1) for v in inc.get(key, [])] + [(v, -1) for v in outc.get(key, [])]
        if (n, g, l) in S:
            co.append((S[(n, g, l)], 1))
        add(co, 0, 0)
    for n in srcs:
        add([(S[(n, g, l)], 1) for g in cand(n) for l in (1, 2)], 0, 1)
    use = {}
    for (g, l, n), vs in inc.items():
        use.setdefault((l, n), []).extend(vs)
    for (n, g, l), v in S.items():
        use.setdefault((l, n), []).append(v)
    for vs in use.values():
        add([(v, 1) for v in vs], 0, 1)
    for n in nodes:
        if side(n) is None:
            continue
        vs = use.get((1, n), []) + use.get((2, n), [])
        if len(vs) > len(use.get((1, n), [])):
            add([(v, 1) for v in vs], 0, 1)         # one flow at a border node
        for dn in ((1, 0), (0, 1)):
            m = (n[0] + dn[0], n[1] + dn[1])
            a, b = use.get((2, n), []), use.get((2, m), [])
            if a and b:
                add([(v, 1) for v in a + b], 0, 1)  # no two exit vias side by side
    byedge = collections.defaultdict(list)
    for v, (g, l, k) in edge_of.items():
        byedge[(l, k)].append(v)
    for (l, k), vs in byedge.items():
        a, b, ln, cl = edges[l][k]
        for m in cl:
            if m in (a, b):
                continue
            u = use.get((l, m))
            if u:
                add([(v, 1) for v in vs] + [(v, 1) for v in u if v not in vs], 0, 1)
    # the exit V1 of an L2 flow: no edge of either layer within the via reach
    for (g, l, n), vs in list(inc.items()):
        if l != 2 or side(n) is None:
            continue
        for ll in (1, 2):
            for k, (a, b, ln, cl) in enumerate(edges[ll]):
                if n in (a, b) or abs(a[0] - n[0]) > 3 or abs(a[1] - n[1]) > 3:
                    continue
                if segdist(n, a, b) < VREACH - 1e-6 and (ll, k) in byedge:
                    add([(vv, 1) for vv in byedge[(ll, k)]] + [(v, 1) for v in vs], 0, 1)
    # the start V1 of an L2 flow: no other L2 edge within the via reach
    for (n, g, l), v in S.items():
        if l != 2:
            continue
        for k, (a, b, ln, cl) in enumerate(edges[2]):
            if n in (a, b) or abs(a[0] - n[0]) > 3 or abs(a[1] - n[1]) > 3:
                continue
            if segdist(n, a, b) < VREACH - 1e-6 and (2, k) in byedge:
                add([(vv, 1) for vv in byedge[(2, k)]] + [(v, 1)], 0, 1)
    nv = len(var)
    A = coo_matrix((vals, (rows, cols)), shape=(len(lo), nv)).tocsr()
    c = np.zeros(nv)
    for v, w in cost.items():
        c[v] = w
    print("escape_u1: %d variables, %d rows, %d signal balls" % (nv, len(lo), len(srcs)), flush=True)
    t0 = time.time()
    res = milp(c, constraints=LinearConstraint(A, lo, hi), integrality=np.ones(nv),
               bounds=Bounds(0, 1), options=dict(time_limit=900, mip_rel_gap=0.02))
    print("escape_u1: %s (%.0f s)" % (res.message, time.time() - t0), flush=True)
    if res.x is None:
        raise SystemExit("escape_u1: no solution")
    x = res.x
    nxt = {}
    for v, (g, l, k) in edge_of.items():
        if x[v] > 0.5:
            a, b = edges[l][k][:2]
            nxt[(g, l, a)] = b
    out = []
    for (n, g, l), v in sorted(S.items()):
        if x[v] <= 0.5:
            continue
        path = [n]
        while side(path[-1]) is None:
            path.append(nxt[(g, l, path[-1])])
        out.append(dict(ball=balls[n]["num"], net=balls[n]["net"], side=g,
                        layer="F" if l == 1 else "I1", path=[mm(p) for p in path]))
    missing = sorted(srcs[n]["num"] + " " + srcs[n]["net"] for n in srcs
                     if not any(o["ball"] == srcs[n]["num"] for o in out))
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(base=base, by="escape_u1.py", escape=out, missing=missing), f, indent=1)
    print("escape_u1: %d of %d balls; sides %s; on L2: %s" % (
        len(out), len(srcs), dict(collections.Counter(o["side"] for o in out)),
        " ".join(o["net"] for o in out if o["layer"] == "I1")))
    if missing:
        print("escape_u1: no escape for", ", ".join(missing))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
