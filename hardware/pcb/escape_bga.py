# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The signal escape of a BGA (U1, the FPGA; U5, the SRAM): an exact
solution with an integer linear program (ILP).

    python escape_bga.py REF build/base.json escape/REF.json

Needs the system Python with numpy and scipy (HiGHS, scipy.optimize.milp).
The input is the dump of the board after the placement and the fixed
fanout (make_pcb.py writes build/base.json).  The output is committed; make_pcb.py
reads it and adds the tracks and vias.

Model.  The lattice pitch is half the ball pitch; the balls are at the even
nodes.
A track goes along lattice edges (also diagonal).  An edge is legal on L1
(F.Cu) if the track (0.089 mm) has 0.089 mm clearance to each ball pad
that is not an end of the edge.  An edge is legal on L2 (In1.Cu) if it has
the clearance to the copper of the fixed fanout on L2 (V1 lands, hop
stubs).  Each signal ball is the source of one flow to a border node
(BORDER lattice steps outside the outer ball centres) on one of the four
sides.  An L2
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

from geom import BALL_HOPS

W = 0.089                   # track width
CLR = 0.089                 # clearance
R_VIA = 0.11                # V1 land radius
VREACH = R_VIA + W / 2 + CLR
# an exit V1 keeps more space to the other escapes: route_signals.py
# continues each escape on a raster with a margin of 0.036 mm
VREACH_EXIT = VREACH + 0.04
TRK = W + CLR
# each BGA: the border (lattice steps outside the outer balls), and the sides
# that a ball can use: those within NEAR ball rows of its nearest side
# and the cost of 1 mm from the exit to the destination (a lattice edge
# costs 1)
CONF = {"U1": dict(border=3, near=2.1, dest=1.5), "U5": dict(border=2, near=99, dest=4.0)}
# set by main() for the BGA
U = R_BALL = PADREACH = 0.0
LOX = HIX = LOY = HIY = 0
L2COST = 3.0                # cost factor of an L2 edge
DIRS = ((1, 0), (0, 1), (1, 1), (1, -1), (-1, 0), (0, -1), (-1, -1), (-1, 1))
GROUPS = ("N", "S", "E", "W")


def is_signal(net):
    return bool(net) and net != "GND" and not net.startswith("+")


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
            if LOX <= i <= HIX and LOY <= j <= HIY and segdist((i, j), a, b) < r - 1e-6:
                res.append((i, j))
    return res


def side(n):
    s = []
    if n[0] == LOX:
        s.append("W")
    if n[0] == HIX:
        s.append("E")
    if n[1] == LOY:
        s.append("N")
    if n[1] == HIY:
        s.append("S")
    return s[0] if len(s) == 1 else (None if not s else "corner")


def main(ref, src, dst):
    global U, R_BALL, PADREACH, LOX, HIX, LOY, HIY
    with open(src, "rb") as f:
        base = hashlib.sha256(f.read()).hexdigest()[:16]
    with open(src, encoding="utf-8") as f:
        d = json.load(f)
    u1 = [p for p in d["pads"] if p["ref"] == ref]
    x0 = min(p["x"] for p in u1)
    y0 = min(p["y"] for p in u1)
    xs = sorted({round(p["x"], 3) for p in u1})
    pitch = round(min(b - a for a, b in zip(xs, xs[1:])), 3)
    U = pitch / 2
    R_BALL = max(p["w"] for p in u1) / 2
    PADREACH = R_BALL + W / 2 + CLR

    def lat(x, y):
        return ((x - x0) / U, (y - y0) / U)

    def mm(n):
        return (round(x0 + n[0] * U, 4), round(y0 + n[1] * U, 4))

    balls = {(round((p["x"] - x0) / pitch) * 2, round((p["y"] - y0) / pitch) * 2): p for p in u1}
    ncol = max(i for i, j in balls) // 2 + 1
    nrow = max(j for i, j in balls) // 2 + 1
    b_ = CONF[ref]["border"]
    LOX, HIX, LOY, HIY = -b_, 2 * (ncol - 1) + b_, -b_, 2 * (nrow - 1) + b_
    others = collections.defaultdict(list)
    for p in d["pads"]:
        if p["ref"] != ref and p["net"]:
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

    nodes = [(i, j) for i in range(LOX, HIX + 1) for j in range(LOY, HIY + 1)]
    edges = {1: [], 2: []}
    for a in nodes:
        for di, dj in DIRS:
            b = (a[0] + di, a[1] + dj)
            if not (LOX <= b[0] <= HIX and LOY <= b[1] <= HIY):
                continue
            ln = math.hypot(di, dj)
            if legal1(a, b):
                edges[1].append((a, b, ln, nodes_near(a, b, TRK)))
            if legal2(a, b):
                edges[2].append((a, b, ln, nodes_near(a, b, TRK)))
    print("escape_bga %s: %d L1 edges, %d L2 edges" % (ref, len(edges[1]), len(edges[2])), flush=True)

    srcs = {}
    for n, p in balls.items():
        if is_signal(p["net"]):
            o = others[p["net"]]
            dest = (sum(q[0] for q in o) / len(o), sum(q[1] for q in o) / len(o)) if o else mm(n)
            srcs[n] = dict(p, dest=dest)

    def exitpt(n, g):
        return {"N": (n[0], LOY), "S": (n[0], HIY), "W": (LOX, n[1]), "E": (HIX, n[1])}[g]

    def cand(n):
        i, j = n[0] / 2, n[1] / 2
        dd = {"N": j, "S": nrow - 1 - j, "W": i, "E": ncol - 1 - i}
        m = min(dd.values())
        return [g for g in GROUPS if dd[g] <= m + CONF[ref]["near"]]

    def sidecost(n, g):
        x, y = mm(exitpt(n, g))
        dx, dy = srcs[n]["dest"]
        return CONF[ref]["dest"] * (abs(x - dx) + abs(y - dy))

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
    # two diagonals that cross in one lattice square: at most one (on a
    # 0.4 mm lattice the crossing point is far from each node, so the node
    # claims do not see it)
    diag = collections.defaultdict(list)
    for (l, k), vs in byedge.items():
        a, b = edges[l][k][:2]
        if abs(a[0] - b[0]) == 1 and abs(a[1] - b[1]) == 1:
            sq = (min(a[0], b[0]), min(a[1], b[1]))
            kind_ = (b[0] - a[0]) * (b[1] - a[1])          # +1: \ , -1: /
            diag[(l, sq, kind_)].extend(vs)
    for (l, sq, kind_), vs in diag.items():
        if kind_ == 1 and (l, sq, -1) in diag:
            add([(v, 1) for v in vs + diag[(l, sq, -1)]], 0, 1)
    # the exit V1 of an L2 flow: no edge of either layer within the via reach
    for (g, l, n), vs in list(inc.items()):
        if l != 2 or side(n) is None:
            continue
        for ll in (1, 2):
            for k, (a, b, ln, cl) in enumerate(edges[ll]):
                if n in (a, b) or abs(a[0] - n[0]) > 3 or abs(a[1] - n[1]) > 3:
                    continue
                if segdist(n, a, b) < VREACH_EXIT - 1e-6 and (ll, k) in byedge:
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
    print("escape_bga %s: " % ref + "%d variables, %d rows, %d signal balls" % (nv, len(lo), len(srcs)), flush=True)
    t0 = time.time()
    res = milp(c, constraints=LinearConstraint(A, lo, hi), integrality=np.ones(nv),
               bounds=Bounds(0, 1), options=dict(time_limit=900, mip_rel_gap=0.001))
    print("escape_bga %s: " % ref + "%s (%.0f s)" % (res.message, time.time() - t0), flush=True)
    if res.x is None:
        raise SystemExit("escape_bga %s: " % ref + "no solution")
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
            if (g, l, path[-1]) not in nxt:
                # A ball with no legal L2 edge can start an L2 flow that goes
                # nowhere: the model has no flow row for it.  That is correct
                # for a ball of BALL_HOPS (geom.py): its V1 is in the ball
                # pad, and make_pcb.py and fanout_bga.py do not use its
                # escape.  For each other ball it is an error.
                if len(path) > 1 or balls[n]["num"] not in BALL_HOPS:
                    raise SystemExit("escape_bga %s: the escape of ball %s stops at %s" % (
                        ref, balls[n]["num"], mm(path[-1])))
                break
            path.append(nxt[(g, l, path[-1])])
        out.append(dict(ball=balls[n]["num"], net=balls[n]["net"], side=g,
                        layer="F" if l == 1 else "I1", path=[mm(p) for p in path]))
    missing = sorted(srcs[n]["num"] + " " + srcs[n]["net"] for n in srcs
                     if not any(o["ball"] == srcs[n]["num"] for o in out))
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(base=base, by="escape_bga.py %s" % ref, ref=ref, escape=out, missing=missing), f, indent=1)
    print("escape_bga %s: " % ref + "%d of %d balls; sides %s; on L2: %s" % (
        len(out), len(srcs), dict(collections.Counter(o["side"] for o in out)),
        " ".join(o["net"] for o in out if o["layer"] == "I1")))
    if missing:
        print("escape_bga %s: " % ref + "no escape for", ", ".join(missing))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
