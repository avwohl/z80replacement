# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The fan-out of the escape of U1: from each escape exit a short F.Cu
track to a hop (V1 F-L2, a stub on L2, V2 L2-L3).  An integer linear
program (ILP), as escape_bga.py.

    python fanout_bga.py U1 build/base.json escape/u1.json escape/u1_fan.json

Needs the system Python with numpy, scipy and shapely.  The escape exits
are on the border 0.75 mm outside the outer balls, 0.25 mm to 0.5 mm
apart.  A hop needs approximately 0.56 mm, so the signal router could not
put a hop at each exit: it ran the nets along F.Cu across the other exits.

Model.  The lattice of escape_bga.py (half the ball pitch), in a ring of
RING lattice steps outside the border.  Each exit is the source of one
flow; a flow ends at a hop node.  The constraints:

  - flow conservation; at most one flow through each node;
  - the clearance claims of escape_bga.py (an edge claims each node within
    one track pitch), and no two crossing diagonals in one lattice square;
  - a hop node keeps the via reach to each edge of another flow and to
    each other exit;
  - in each 2 x 2 square of nodes, at most one hop (the V1 lands keep
    their clearance);
  - each edge and each hop node keeps the clearance to the fixed copper of
    F.Cu (pads, vias, the escape tracks) and each hop node to the fixed
    copper of L2.

After the ILP, each hop gets its V2 at 0.35 mm, in the first direction
(outward first) with the clearance on L2 and L3.

An exit with no hop site may end at the outer edge of the ring (on F.Cu;
the signal router goes on from there).

Cost: the track length; an exit at the edge of the ring costs more, an
exit with no path much more.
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
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box

W = 0.089                   # track width
CLR = 0.089                 # clearance (the BGA area rule)
R_VIA = 0.11                # V1 and V2 land radius
VREACH = R_VIA + W / 2 + CLR + 0.04      # a hop to another track (+ raster margin)
TRK = W + CLR
CLR_IN = 0.1                # the clearance of a V2 on L2 and L3
RING = 5                    # lattice steps outside the border
BORDER = 3                  # the border of escape_bga.py (lattice steps)
HOP_D = 0.35                # V1 to V2
EDGE = 0.3
from geom import BALL_HOPS, BH, BW  # noqa: E402
DIRS = ((1, 0), (0, 1), (1, 1), (1, -1), (-1, 0), (0, -1), (-1, -1), (-1, 1))
NOHOP = 200.0               # the cost of an exit with no path (an edge costs 1)
OUTCOST = 60.0              # the cost of an exit that ends at the edge of the ring, not at a hop
# exits that must have a path (to a hop or to the edge of the ring): CLK
# comes out in the middle of the full east side of U1 and has no other way
# out (docs/pcb.md, "Routing")
MUST = {"CLK"}


def shape(kind, par):
    if kind == "rect":
        x, y, w, h = par
        return box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    if kind == "circle":
        x, y, r = par
        return Point(x, y).buffer(r, 16)
    pts, hw = par
    return LineString(pts).buffer(hw, 8)


def main(ref, src, esc_file, dst):
    with open(src, "rb") as f:
        base = hashlib.sha256(f.read()).hexdigest()[:16]
    with open(src, encoding="utf-8") as f:
        d = json.load(f)
    with open(esc_file, encoding="utf-8") as f:
        esc = json.load(f)
    if esc.get("base") != base:
        raise SystemExit("fanout_bga: %s is not from this board; run escape_bga.py again" % esc_file)
    balls = [p for p in d["pads"] if p["ref"] == ref]
    x0 = min(p["x"] for p in balls)
    y0 = min(p["y"] for p in balls)
    xs = sorted({round(p["x"], 3) for p in balls})
    pitch = round(min(b - a for a, b in zip(xs, xs[1:])), 3)
    U = pitch / 2
    ncol = round((max(p["x"] for p in balls) - x0) / pitch) + 1
    nrow = round((max(p["y"] for p in balls) - y0) / pitch) + 1
    LOX, HIX, LOY, HIY = -BORDER, 2 * (ncol - 1) + BORDER, -BORDER, 2 * (nrow - 1) + BORDER

    def mm(n):
        return (x0 + n[0] * U, y0 + n[1] * U)

    def lat(p):
        return (round((p[0] - x0) / U), round((p[1] - y0) / U))

    # the fixed copper of F.Cu and of L2 (In1.Cu), with the net
    fcu, l2 = [], []
    for p in d["pads"]:
        if p["side"] == "F" or p["attr"] in (0, 3):
            fcu.append((shape("rect", (p["x"], p["y"], p["w"], p["h"])), p["net"] or "#"))
    for v in d["vias"]:
        if v["top"] == "F":
            fcu.append((shape("circle", (v["x"], v["y"], v["d"] / 2)), v["net"]))
        if "I1" in (v["top"], v["bot"]) or (v["top"] == "F" and v["bot"] != "I1"):
            l2.append((shape("circle", (v["x"], v["y"], v["d"] / 2)), v["net"]))
    for t in d["tracks"]:
        g = shape("seg", ([(t["x1"], t["y1"]), (t["x2"], t["y2"])], t["w"] / 2))
        if t["layer"] == "F":
            fcu.append((g, t["net"]))
        elif t["layer"] == "I1":
            l2.append((g, t["net"]))
    exits = {}
    for e in esc["escape"]:
        if e["ball"] in BALL_HOPS:
            continue                # a hop in the ball pad (make_pcb.py), no escape
        g = shape("seg", (e["path"], W / 2))
        if e["layer"] == "F":
            fcu.append((g, e["net"]))
        else:
            l2.append((g, e["net"]))
            for q in (e["path"][0], e["path"][-1]):
                fcu.append((shape("circle", (q[0], q[1], R_VIA)), e["net"]))
                l2.append((shape("circle", (q[0], q[1], R_VIA)), e["net"]))
        exits[lat(e["path"][-1])] = e["net"]
    ftree = STRtree([g for g, _ in fcu])
    l2tree = STRtree([g for g, _ in l2])

    def clear(tree, items, geom, dist, net=None):
        for i in tree.query(geom, predicate="dwithin", distance=dist):
            if items[i][1] != net and items[i][0].distance(geom) < dist - 1e-9:
                return False
        return True

    def border(n):
        return LOX <= n[0] <= HIX and LOY <= n[1] <= HIY

    def inside_board(n):
        x, y = mm(n)
        m = EDGE + 0.2
        return m <= x <= BW - m and m <= y <= BH - m

    ring = [(i, j) for i in range(LOX - RING, HIX + RING + 1) for j in range(LOY - RING, HIY + RING + 1)
            if not border((i, j)) and inside_board((i, j))]
    rset = set(ring)
    # the nodes a track may pass: clear of the fixed F.Cu copper
    tnode = {n for n in ring if clear(ftree, fcu, Point(*mm(n)), CLR + W / 2)}
    # the hop nodes: a V1 land with clearance on F.Cu and L2
    hnode = [n for n in tnode if clear(ftree, fcu, Point(*mm(n)), CLR + R_VIA)
             and clear(l2tree, l2, Point(*mm(n)), CLR + R_VIA)]
    edges = []                  # (a, b, length, claimed nodes)
    for a in list(exits) + sorted(tnode):
        for di, dj in DIRS:
            b = (a[0] + di, a[1] + dj)
            if b not in tnode:
                continue
            seg = LineString([mm(a), mm(b)])
            # an edge from an exit may touch the escape track of its own net
            if not clear(ftree, fcu, seg, CLR + W / 2, exits.get(a)):
                continue
            near = []
            for i in range(min(a[0], b[0]) - 1, max(a[0], b[0]) + 2):
                for j in range(min(a[1], b[1]) - 1, max(a[1], b[1]) + 2):
                    m = (i, j)
                    if m in (a, b):
                        continue
                    if seg.distance(Point(*mm(m))) < TRK - 1e-6 and (m in rset or m in exits):
                        near.append(m)
            if any(m in exits for m in near):
                continue                # too near another exit
            edges.append((a, b, math.hypot(di, dj), near))
    print("fanout_bga %s: %d exits, %d ring nodes, %d hop nodes, %d edges" % (
        ref, len(exits), len(ring), len(hnode), len(edges)), flush=True)

    # --- the model
    nv = 0
    ev = list(range(len(edges)))
    nv = len(edges)
    hv = {n: nv + k for k, n in enumerate(hnode)}
    nv += len(hnode)
    # the outer edge of the ring: an exit with no hop site ends there on
    # F.Cu (the signal router goes on from it)
    outer = [n for n in sorted(tnode) if n[0] in (LOX - RING, HIX + RING) or n[1] in (LOY - RING, HIY + RING)]
    ov = {n: nv + k for k, n in enumerate(outer)}
    nv += len(outer)
    sv = {n: nv + k for k, n in enumerate(sorted(exits))}      # 1: the exit has a hop
    nv += len(exits)
    cost = np.zeros(nv)
    for k, (a, b, ln, near) in enumerate(edges):
        cost[k] = ln
    for n, v in sv.items():
        cost[v] = -NOHOP
    for n, v in ov.items():
        cost[v] = OUTCOST
    rows, cols, vals, lo, hi = [], [], [], [], []

    def add(co, a, b):
        r = len(lo)
        for c, val in co:
            rows.append(r)
            cols.append(c)
            vals.append(val)
        lo.append(a)
        hi.append(b)

    inc, outc = collections.defaultdict(list), collections.defaultdict(list)
    for k, (a, b, ln, near) in enumerate(edges):
        outc[a].append(k)
        inc[b].append(k)
    # flow conservation: an exit sends sv; a ring node passes its inflow on
    # or ends it in a hop
    for n, v in sv.items():
        add([(k, 1) for k in outc[n]] + [(v, -1)], 0, 0)
    for n in tnode:
        co = [(k, 1) for k in inc[n]] + [(k, -1) for k in outc[n]]
        if n in hv:
            co.append((hv[n], -1))
        if n in ov:
            co.append((ov[n], -1))
        if co:
            add(co, 0, 0)
        if inc[n]:
            add([(k, 1) for k in inc[n]], 0, 1)          # one flow through a node
    for n in hnode:
        if not inc[n]:
            add([(hv[n], 1)], 0, 0)
    # the claims: an edge and a flow through a node near it
    for k, (a, b, ln, near) in enumerate(edges):
        for m in near:
            if inc[m]:
                add([(k, 1)] + [(kk, 1) for kk in inc[m] if kk != k], 0, 1)
    # crossing diagonals
    diag = collections.defaultdict(list)
    for k, (a, b, ln, near) in enumerate(edges):
        if abs(a[0] - b[0]) == 1 and abs(a[1] - b[1]) == 1:
            sq = (min(a[0], b[0]), min(a[1], b[1]))
            diag[(sq, (b[0] - a[0]) * (b[1] - a[1]))].append(k)
    for (sq, kd), ks in diag.items():
        if kd == 1 and (sq, -1) in diag:
            add([(k, 1) for k in ks + diag[(sq, -1)]], 0, 1)
    # a hop node: no edge of another flow within the via reach (an edge
    # into the hop node is its own flow)
    for n, v in hv.items():
        p = Point(*mm(n))
        for k, (a, b, ln, near) in enumerate(edges):
            if b == n or abs(a[0] - n[0]) > 3 or abs(a[1] - n[1]) > 3:
                continue
            if a == n:
                continue                # the flow does not leave a hop node (conservation)
            if LineString([mm(a), mm(b)]).distance(p) < VREACH - 1e-6:
                add([(v, 1), (k, 1)], 0, 1)
        # an exit near the hop node: the flow into the hop must come from it
        for m in exits:
            if abs(m[0] - n[0]) <= 2 and abs(m[1] - n[1]) <= 2 and \
                    Point(*mm(m)).distance(p) < VREACH - 1e-6:
                direct = [k for k in inc[n] if edges[k][0] == m]
                add([(v, 1)] + [(k, -1) for k in direct], -1, 0)
    # at most one hop in each 2 x 2 square
    for n in hnode:
        sq = [(n[0] + di, n[1] + dj) for di in (0, 1) for dj in (0, 1)]
        vs = [hv[m] for m in sq if m in hv]
        if len(vs) > 1:
            add([(v, 1) for v in vs], 0, 1)
    A = coo_matrix((vals, (rows, cols)), shape=(len(lo), nv)).tocsr()
    print("fanout_bga %s: %d variables, %d rows" % (ref, nv, len(lo)), flush=True)
    t0 = time.time()
    lb = np.zeros(nv)
    for n, v in sv.items():
        if exits[n] in MUST:
            lb[v] = 1
    res = milp(cost, constraints=LinearConstraint(A, lo, hi), integrality=np.ones(nv),
               bounds=Bounds(lb, 1), options=dict(time_limit=1800, mip_rel_gap=0.005))
    print("fanout_bga %s: %s (%.0f s)" % (ref, res.message, time.time() - t0), flush=True)
    if res.x is None:
        raise SystemExit("fanout_bga %s: no solution" % ref)
    x = res.x
    nxt = {}
    for k, (a, b, ln, near) in enumerate(edges):
        if x[k] > 0.5:
            nxt[a] = b
    used_hop = {n for n, v in hv.items() if x[v] > 0.5}
    used_out = {n for n, v in ov.items() if x[v] > 0.5}
    # the V2 of each hop: 0.35 mm from the V1, outward first
    cx, cy = mm(((LOX + HIX) / 2, (LOY + HIY) / 2))
    l3 = []
    for v in d["vias"]:
        if "I2" in (v["top"], v["bot"]) or (v["top"] in ("F", "I1") and v["bot"] in ("B", "I3", "I4", "I5", "I6")):
            l3.append((shape("circle", (v["x"], v["y"], v["d"] / 2)), v["net"]))
    for t in d["tracks"]:
        if t["layer"] == "I2":
            l3.append((shape("seg", ([(t["x1"], t["y1"]), (t["x2"], t["y2"])], t["w"] / 2)), t["net"]))
    for z in d["zones"]:
        if z["layer"] == "I2" and z["pts"] and max(q[0] for q in z["pts"]) - min(q[0] for q in z["pts"]) < 30:
            l3.append((Polygon(z["pts"]), z["net"]))
    l3tree = STRtree([g for g, _ in l3])
    # the copper of the hops on L2: all V1 lands, and the V2 lands and stubs so far
    hop_net = {}
    for n0, net in exits.items():
        if x[sv[n0]] > 0.5:
            p = n0
            while p not in used_hop and p not in used_out:
                p = nxt[p]
            if p in used_hop:
                hop_net[p] = net
    placed = [(Point(*mm(p)).buffer(R_VIA, 16), net) for p, net in hop_net.items()]
    out_tracks, out_hops, missing, no_ilp, to_edge = [], [], [], [], []
    angles = [k * math.pi / 4 for k in range(8)]
    for n0, net in sorted(exits.items()):
        if x[sv[n0]] <= 0.5:
            missing.append(net)
            no_ilp.append(net)
            continue
        path = [n0]
        while path[-1] not in used_hop and path[-1] not in used_out:
            path.append(nxt[path[-1]])
        if path[-1] in used_out:
            out_tracks.append(dict(net=net, layer="F", path=[tuple(round(c, 4) for c in mm(p)) for p in path]))
            missing.append(net)
            to_edge.append(net)
            continue
        hx, hy = mm(path[-1])
        out = math.atan2(hy - cy, hx - cx)
        best = None
        for a in sorted(angles, key=lambda a: abs(math.remainder(a - out, 2 * math.pi))):
            vx, vy = hx + HOP_D * math.cos(a), hy + HOP_D * math.sin(a)
            land = Point(vx, vy).buffer(R_VIA, 16)
            stub = LineString([(hx, hy), (vx, vy)]).buffer(W / 2, 8)
            if not (EDGE + 0.2 <= vx <= BW - EDGE - 0.2 and EDGE + 0.2 <= vy <= BH - EDGE - 0.2):
                continue
            if not clear(l2tree, l2, land, CLR, net) or not clear(l2tree, l2, stub, CLR, net):
                continue
            if not clear(l3tree, l3, land, CLR_IN, net):
                continue
            if any(g.distance(land) < CLR_IN or g.distance(stub) < CLR_IN for g, nn in placed if nn != net):
                continue
            best = (round(vx, 4), round(vy, 4))
            break
        if best is None:
            missing.append(net)
            continue
        v1 = (round(hx, 4), round(hy, 4))
        placed += [(Point(*best).buffer(R_VIA, 16), net), (LineString([v1, best]).buffer(W / 2, 8), net)]
        pts = [tuple(round(c, 4) for c in mm(p)) for p in path]
        out_tracks.append(dict(net=net, layer="F", path=pts))
        out_hops.append(dict(net=net, v1=v1, v2=best))
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(base=base, by="fanout_bga.py %s" % ref, ref=ref, escape=out_tracks, hops=out_hops,
                       missing=missing), f, indent=1)
    print("fanout_bga %s: %d of %d exits with a hop; no hop: %s" % (
        ref, len(out_hops), len(exits), " ".join(missing) or "none"))
    print("fanout_bga %s: %d to the edge of the ring, %d with no path, %d without a V2 site" % (
        ref, len(to_edge), len(no_ilp), len(missing) - len(no_ilp) - len(to_edge)))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
