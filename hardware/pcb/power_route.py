# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The copper of the supply nets: the hops of the pads and the rail tracks
on L3 (In2.Cu) and L4 (In3.Cu).

    python power_route.py build/base.json escape/u1.json,escape/u5.json power/power.json

Needs the system Python with numpy, scipy and shapely.  The input is the
dump of the board after the placement and the fixed fanout, and the
escape of U1.  The output is committed; make_pcb.py reads it.

1. Hops.  Each supply pad that is not a BGA ball and not GND gets a chain:
   V1 in the pad, a 0.089 mm stub on L2 (top pad) or L5 (bottom pad), and
   V2 at 0.35 mm to 1.0 mm from the pad.  The V2 of a top pad lands on L3,
   the V2 of a bottom pad on L4.  The BGA balls have their hops from the
   fanout of make_pcb.py.
2. Rails.  A maze router on a 0.05 mm raster joins the hops of each rail
   on L3 and L4, with buried vias V3 (L3-L4) between the two layers.  For
   +3V3 and +3V3_USB, L4 is the plane: a bottom hop is in the plane, a top
   hop gets a short L3 track to a V3 into the plane.  The other rails are
   trees of tracks.  The order of the rails and the cost of L4 (four times
   the cost of L3, to keep the +3V3 plane whole) come from a study on this
   board (docs/pcb.md).
"""
import collections
import hashlib
import heapq
import json
import math
import os
import sys
import time

import numpy as np
import scipy.ndimage as ndi
from shapely import contains_xy
from shapely.geometry import LineString, Point, Polygon

from geom import USB_YHI, USB_YLO

RES = 0.05
BW, BH = 52.4, 17.34
NX, NY = int(BW / RES) + 1, int(BH / RES) + 1
# The order of the rails.  The +3V3 balls of U1 come before the long +3V3
# tree; "NET@U1" routes only the terminals over the area of the net.
ORDER = ["+2V5", "+1V1", "+1V35", "+3V3", "+3V3_USB", "DDR_VDD", "DDR_VDDQ", "+5V", "VBUS",
         "+1V1_USB", "+5V_EFUSE", "VREG_AVDD"]
# L4 is a signal layer (the escape of the translators, the long Z80 bus
# runs, the signals under U1); +3V3_USB is a plane on the USB side.  +3V3 is
# a tree.  After the routing, a +3V3 zone fills the free area of L4
# (make_pcb.py).
PLANE = {"+3V3_USB": "usb"}
AREA = {"+1V1": 0}               # the layer of the area of the rail
# the level translators under U5 (0.5 mm pins, no space for an escape on
# B.Cu): each signal pin gets a hop to L4, like a supply pad
HOP_ALL = ()     # the signal router makes the hops of the translators (bottom hops)
WIDTH = {"+1V1": 0.25, "+1V35": 0.2, "+2V5": 0.15, "DDR_VDD": 0.15, "DDR_VDDQ": 0.15,
         "+5V": 0.2, "VBUS": 0.3, "+1V1_USB": 0.15, "+5V_EFUSE": 0.2, "VREG_AVDD": 0.15,
         "+3V3": 0.15, "+3V3_USB": 0.15}
BGA = ("U1", "U5")
R_UV = 0.11                    # laser via land radius
R_V3 = 0.18                    # buried via land radius
STUB = 0.089
CLR_BGA, CLR = 0.089, 0.1016   # clearance inside and outside the BGA boxes
L4COST = float(os.environ.get("L4COST", "4.0"))
V3COST = 8.0                   # mm
U1_MARGIN = 0.6                # the +3V3 area of L4: the U1 ball field + this
EDGE = 0.3
# the isolation boundary of the planes (make_pcb.py, planes())
USB_X, ISO = 16.35, 0.5
CY, ROW, PIN_PAD = BH / 2, 7.62, 1.5
DIRS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.4142), (1, -1, 1.4142),
        (-1, 1, 1.4142), (-1, -1, 1.4142)]
YY, XX = np.mgrid[0:NY, 0:NX] * RES


def disc_mask(m, x, y, r):
    i0, i1 = max(0, int((y - r) / RES) - 1), min(NY, int((y + r) / RES) + 2)
    j0, j1 = max(0, int((x - r) / RES) - 1), min(NX, int((x + r) / RES) + 2)
    m[i0:i1, j0:j1] |= ((XX[i0:i1, j0:j1] - x) ** 2 + (YY[i0:i1, j0:j1] - y) ** 2) <= r * r


def seg_mask(m, a, b, r):
    n = max(2, int(math.dist(a, b) / (RES / 2)))
    for i in range(n + 1):
        disc_mask(m, a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, r)


def hops(d, esc, out):
    """Step 1: the hop sites of the non-BGA supply pads."""
    items = {l: [] for l in ("I1", "I2", "I3", "I4")}
    span = {"F": ("F", "I1"), "I1": ("I1", "I2"), "B": ("B", "I4"), "I4": ("I4", "I3"),
            "I2": ("I2", "I3")}
    for v in d["vias"]:
        for l in span[v["top"]]:
            if l in items:
                items[l].append((Point(v["x"], v["y"]).buffer(v["d"] / 2), v["net"]))
    for t in d["tracks"]:
        if t["layer"] in items:
            items[t["layer"]].append((LineString([(t["x1"], t["y1"]), (t["x2"], t["y2"])])
                                      .buffer(t["w"] / 2), t["net"]))
    for e in esc:
        if e["layer"] == "I1":
            for x, y in (e["path"][0], e["path"][-1]):
                items["I1"].append((Point(x, y).buffer(R_UV), e["net"]))
            items["I1"].append((LineString(e["path"]).buffer(STUB / 2), e["net"]))
    holes = [(p["x"], p["y"], max(p["w"], p["h"])) for p in d["pads"] if p["attr"] in (0, 3)]
    pads = [p for p in d["pads"] if p["attr"] == 1 and p["ref"] not in BGA and p["net"]
            and (p["net"] in WIDTH or (p["ref"] in HOP_ALL and p["net"] not in ("GND", "GND_USB")))]
    dirs = [(math.cos(a * math.pi / 12), math.sin(a * math.pi / 12)) for a in range(24)]

    def near(lst, x, y):
        return [(g, n) for g, n in lst if g.bounds[0] < x + 1.5 and g.bounds[2] > x - 1.5
                and g.bounds[1] < y + 1.5 and g.bounds[3] > y - 1.5]

    res, fail = [], []
    for p in sorted(pads, key=lambda p: (p["ref"], p["num"])):
        bot = p["side"] == "B"
        l_stub, l_pw = ("I4", "I3") if bot else ("I1", "I2")
        tall = max(p["w"], p["h"]) > 1.5
        shifts = [(0, 0)]
        if tall:
            shifts += [(0, o) if p["h"] > p["w"] else (o, 0) for o in (0.4, -0.4, 0.8, -0.8)]
        best = None
        for r in (0.35, 0.4, 0.5, 0.6, 0.8, 1.0):
            for ox, oy in shifts:
                px, py = p["x"] + ox, p["y"] + oy
                # the V1 in the pad: clear of other nets' copper on the stub
                # layer.  0.13 mm from land to land gives 0.25 mm from hole
                # to hole (the pads of U2 have a 0.4 mm pitch)
                v1 = Point(px, py).buffer(R_UV)
                if any(n != p["net"] and g.distance(v1) < 0.13 for g, n in near(items[l_stub], px, py)):
                    continue
                for dx, dy in dirs:
                    x, y = px + dx * r, py + dy * r
                    land = Point(x, y).buffer(R_UV)
                    if any(g.distance(land) < 0.2 for lay in (l_stub, l_pw)
                           for g, n in near(items[lay], x, y)):
                        continue
                    if not (0.5 <= x <= BW - 0.5 and 0.5 <= y <= BH - 0.5):
                        continue                # a rail must reach the hop
                    if any(math.hypot(hx - x, hy - y) < hs / 2 + 0.2 + R_UV for hx, hy, hs in holes):
                        continue
                    stub = LineString([(px, py), (x, y)]).buffer(STUB / 2)
                    if any(n != p["net"] and g.distance(stub) < 0.089
                           for g, n in near(items[l_stub], x, y)):
                        continue
                    best = (px, py, x, y)
                    break
                if best:
                    break
            if best:
                break
        if best is None:
            fail.append("%s.%s %s" % (p["ref"], p["num"], p["net"]))
            continue
        px, py, x, y = best
        items[l_stub] += [(Point(px, py).buffer(R_UV), p["net"]), (Point(x, y).buffer(R_UV), p["net"]),
                          (LineString([(px, py), (x, y)]).buffer(STUB / 2), p["net"])]
        items[l_pw].append((Point(x, y).buffer(R_UV), p["net"]))
        res.append(dict(ref=p["ref"], num=p["num"], net=p["net"], bot=bot,
                        pad=(round(px, 4), round(py, 4)), hop=(round(x, 4), round(y, 4))))
    out["hops"] = res
    return fail


class Router:
    """Step 2: the rails on L3 (layer 0) and L4 (layer 1)."""

    def __init__(self, d, hop_list):
        self.nid = {n: i + 1 for i, n in enumerate(ORDER)}
        self.other = 99
        self.own = [np.zeros((NY, NX), np.int16) for _ in range(2)]
        self.terms = collections.defaultdict(list)
        self.hops = []
        self.v3 = []
        self.routed = collections.defaultdict(list)
        nid = self.nid
        for v in d["vias"]:
            if v["top"] == "I1" and v["bot"] == "I2":            # a BGA hop onto L3
                if v["net"] in nid:
                    self.terms[v["net"]].append((v["x"], v["y"], 0))
                    self.hops.append((v["x"], v["y"]))
                self.disc(0, v["x"], v["y"], R_UV, nid.get(v["net"], self.other))
            elif v["top"] == "I4" and v["bot"] == "I3":
                if v["net"] in nid:
                    self.terms[v["net"]].append((v["x"], v["y"], 1))
                    self.hops.append((v["x"], v["y"]))
                self.disc(1, v["x"], v["y"], R_UV, nid.get(v["net"], self.other))
            elif v["top"] in ("F", "I2") and v["bot"] in ("B", "I3"):   # through or buried
                for l in (0, 1):
                    self.disc(l, v["x"], v["y"], v["d"] / 2, nid.get(v["net"], self.other))
        for t in d["tracks"]:
            l = {"I2": 0, "I3": 1}.get(t["layer"])
            if l is not None:
                m = np.zeros((NY, NX), bool)
                seg_mask(m, (t["x1"], t["y1"]), (t["x2"], t["y2"]), t["w"] / 2)
                self.own[l][m] = nid.get(t["net"], self.other)
        for h in hop_list:
            l = 1 if h["bot"] else 0
            x, y = h["hop"]
            if h["net"] in nid:
                self.terms[h["net"]].append((x, y, l))
            self.hops.append((x, y))
            self.disc(l, x, y, R_UV, nid.get(h["net"], self.other))
        for p in d["pads"]:
            if p["attr"] == 0:                                   # plated hole
                for l in (0, 1):
                    self.disc(l, p["x"], p["y"], max(p["w"], p["h"]) / 2, nid.get(p["net"], self.other))
                if p["net"] in nid and p["net"] not in PLANE:
                    self.terms[p["net"]].append((p["x"], p["y"], 0))
            elif p["attr"] == 3:                                 # hole without copper
                for l in (0, 1):
                    self.disc(l, p["x"], p["y"], max(p["w"], p["h"]) / 2 + 0.2, self.other)
        self.core = np.zeros((NY, NX), bool)
        for z in d["zones"]:
            if z["layer"] == "I2" and z["net"] == "+1V1":
                self.core = contains_xy(Polygon(z["pts"]), XX, YY)
                self.own[0][self.core] = nid["+1V1"]
        ylo, yhi = USB_YLO, USB_YHI
        self.domain = {"usb": (XX <= USB_X) & (YY >= ylo) & (YY <= yhi),
                       "main": ~((XX <= USB_X + ISO) & (YY >= ylo - ISO) & (YY <= yhi + ISO))}
        self.edge = (XX < EDGE) | (XX > BW - EDGE) | (YY < EDGE) | (YY > BH - EDGE)
        bga = np.zeros((NY, NX), bool)
        for ref in BGA:
            ps = [p for p in d["pads"] if p["ref"] == ref]
            x0, x1 = min(p["x"] for p in ps) - 0.4, max(p["x"] for p in ps) + 0.4
            y0, y1 = min(p["y"] for p in ps) - 0.4, max(p["y"] for p in ps) + 0.4
            bga |= (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
        self.clr = np.where(bga, CLR_BGA, CLR)
        u1 = [p for p in d["pads"] if p["ref"] == "U1"]
        self.u1_box = (min(p["x"] for p in u1) - U1_MARGIN, min(p["y"] for p in u1) - U1_MARGIN,
                       max(p["x"] for p in u1) + U1_MARGIN, max(p["y"] for p in u1) + U1_MARGIN)
        x0, y0, x1, y1 = self.u1_box
        self.area = {"+1V1": self.core,
                     "+3V3": (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)}
        self.fails = []
        self.stats = {}
        self.done = collections.defaultdict(set)

    def disc(self, l, x, y, r, v):
        m = np.zeros((NY, NX), bool)
        disc_mask(m, x, y, r)
        self.own[l][m] = v

    @staticmethod
    def build(par, end):
        path = [end]
        while path[-1] in par:
            path.append(par[path[-1]][:3])
        path.reverse()
        segs, vias, cur, cl = [], [], [], path[0][2]
        for x, y, l in path:
            if l != cl:
                segs.append((cl, cur))
                vias.append((x * RES, y * RES))
                cur, cl = [], l
            cur.append((x * RES, y * RES))
        segs.append((cl, cur))
        out = []
        for l, pts in segs:
            sp = [pts[0]]
            for i in range(1, len(pts) - 1):
                a, b, c = sp[-1], pts[i], pts[i + 1]
                if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9:
                    sp.append(b)
            sp.append(pts[-1])
            out.append((l, sp))
        return dict(segs=out, vias=vias)

    def astar(self, start, l0, blk, vok, tree, plane_goal=None, vcost=V3COST):
        sx, sy = int(round(start[0] / RES)), int(round(start[1] / RES))
        gb = None
        if tree is not None:
            ys, xs = np.nonzero(tree[0] | tree[1])
            gb = (xs.min(), xs.max(), ys.min(), ys.max())

        def h(x, y):
            if gb is None:
                return 0.0
            return math.hypot(max(gb[0] - x, 0, x - gb[1]), max(gb[2] - y, 0, y - gb[3])) * RES

        pq = [(0.0, 0.0, sx, sy, l0)]
        g = {(sx, sy, l0): 0.0}
        par = {}
        n = 0
        while pq:
            f, gc, x, y, l = heapq.heappop(pq)
            if g.get((x, y, l), 1e9) < gc - 1e-9:
                continue
            n += 1
            if n > 400000:
                return None
            if plane_goal is not None:
                if l == 1 and par.get((x, y, l), (0, 0, 0, ""))[3] == "v" and plane_goal[y, x]:
                    return self.build(par, (x, y, l))
            elif tree[l][y, x] and (x, y, l) != (sx, sy, l0):
                return self.build(par, (x, y, l))
            for dx, dy, c in DIRS:
                nx, ny = x + dx, y + dy
                if nx < 0 or ny < 0 or nx >= NX or ny >= NY:
                    continue
                if self.edge_w[ny, nx]:
                    continue
                if blk[l][ny, nx]:
                    near_start = l == l0 and abs(nx - sx) * RES < 0.3 and abs(ny - sy) * RES < 0.3
                    if not (near_start or (tree is not None and tree[l][ny, nx])):
                        continue
                ng = gc + c * RES * (L4COST if l == 1 else 1.0)
                if g.get((nx, ny, l), 1e9) > ng:
                    g[(nx, ny, l)] = ng
                    par[(nx, ny, l)] = (x, y, l, "t")
                    heapq.heappush(pq, (ng + h(nx, ny), ng, nx, ny, l))
            if vok[y, x]:
                nl = 1 - l
                ng = gc + vcost
                if g.get((x, y, nl), 1e9) > ng:
                    g[(x, y, nl)] = ng
                    par[(x, y, nl)] = (x, y, l, "v")
                    heapq.heappush(pq, (ng + h(x, y), ng, x, y, nl))
        return None

    def commit(self, net, r, w):
        n = self.nid[net]
        for l, pts in r["segs"]:
            for a, b in zip(pts[:-1], pts[1:]):
                if math.dist(a, b) < 1e-6:
                    continue
                m = np.zeros((NY, NX), bool)
                seg_mask(m, a, b, w / 2)
                self.own[l][m] = n
                self.routed[net].append(dict(layer=("I2", "I3")[l], a=(round(a[0], 4), round(a[1], 4)),
                                             b=(round(b[0], 4), round(b[1], 4)), w=w))
        for vx, vy in r["vias"]:
            for l in (0, 1):
                self.disc(l, vx, vy, R_V3 + 0.03, n)     # + a raster margin
            self.v3.append((vx, vy))
            self.routed[net].append(dict(layer="V3", a=(round(vx, 4), round(vy, 4))))

    def route(self, net, inside=False):
        """Route the terminals of net that are not yet connected; with
        inside, only those over the area of the net."""
        t0 = time.time()
        w = WIDTH[net]
        n = self.nid[net]
        blk, vok2 = [], []
        for l in (0, 1):
            foreign = (self.own[l] != 0) & (self.own[l] != n)
            dist = ndi.distance_transform_edt(~foreign) * RES
            m = EDGE + w / 2 + 0.03                    # copper to the board edge
            self.edge_w = (XX < m) | (XX > BW - m) | (YY < m) | (YY > BH - m)
            blk.append((dist < self.clr + w / 2 + 0.05) | self.edge_w)
            vok2.append(dist >= 0.34)
        vok = vok2[0] & vok2[1] & ~self.edge
        for vx, vy in self.hops:
            vok &= ((XX - vx) ** 2 + (YY - vy) ** 2) >= 0.45 ** 2
        for vx, vy in self.v3:
            vok &= ((XX - vx) ** 2 + (YY - vy) ** 2) >= 0.4 ** 2
        terms = [p for p in self.terms[net] if p not in self.done[net]]
        if inside:
            am = self.area[net]
            terms = [p for p in terms if am[int(round(p[1] / RES)), int(round(p[0] / RES))]]
        ok = 0
        if net in PLANE:
            dom = self.domain[PLANE[net]]
            for x, y, l in terms:
                if l == 1:
                    if dom[int(round(y / RES)), int(round(x / RES))]:
                        ok += 1
                    else:
                        self.fails.append((net, x, y, l, "bottom hop outside the plane"))
                    continue
                r = self.astar((x, y), l, blk, vok, None, plane_goal=vok & dom)
                if r is None:
                    self.fails.append((net, x, y, l, "no V3 site"))
                else:
                    ok += 1
                    self.commit(net, r, w)
            self.stats[net] = (ok, len(terms), round(time.time() - t0, 1))
            return
        tree = [np.zeros((NY, NX), bool), np.zeros((NY, NX), bool)]
        pend = list(terms)
        if net in AREA:
            al, am = AREA[net], self.area[net]
            tree[al] |= am
            pend = [p for p in pend
                    if not (p[2] == al and am[int(round(p[1] / RES)), int(round(p[0] / RES))])]
            ok = len(terms) - len(pend)
        else:
            def freedom(p):
                i, j = int(round(p[1] / RES)), int(round(p[0] / RES))
                return (~blk[p[2]][max(0, i - 16):i + 17, max(0, j - 16):j + 17]).sum()
            pend.sort(key=lambda p: (-freedom(p), p))
            x, y, l = pend.pop(0)
            disc_mask(tree[l], x, y, R_UV)
            ok = 1
        while pend:
            cells = [np.argwhere(t)[::5] for t in tree]
            best = None
            for i, (x, y, l) in enumerate(pend):
                dmin = 1e9
                for gl in (0, 1):
                    c = cells[gl]
                    if len(c):
                        dd = np.min(np.hypot(c[:, 1] * RES - x, c[:, 0] * RES - y)) + (0 if gl == l else 1.0)
                        dmin = min(dmin, dd)
                if best is None or dmin < best[0]:
                    best = (dmin, i)
            x, y, l = pend.pop(best[1])
            # over the area, a V3 down into it is cheaper than a track
            # along L3 to the copper of another terminal
            r = self.astar((x, y), l, blk, vok, tree, vcost=0.5 if inside else V3COST)
            if r is None:
                if not inside:
                    self.fails.append((net, x, y, l, "no route"))
                continue
            self.commit(net, r, w)
            self.done[net].add((x, y, l))
            ok += 1
            for lx, pts in r["segs"]:
                for a, b in zip(pts[:-1], pts[1:]):
                    seg_mask(tree[lx], a, b, w / 2)
            for vx, vy in r["vias"]:
                for gl in (0, 1):
                    disc_mask(tree[gl], vx, vy, R_V3)
            disc_mask(tree[l], x, y, R_UV)
        self.stats[net] = (ok, len(terms), round(time.time() - t0, 1))


def main(src, esc_file, dst):
    with open(src, encoding="utf-8") as f:
        d = json.load(f)
    esc = []
    for name in esc_file.split(","):            # escape/u1.json,escape/u5.json
        with open(name, encoding="utf-8") as f:
            esc += json.load(f)["escape"]
    with open(src, "rb") as f:
        out = {"base": hashlib.sha256(f.read()).hexdigest()[:16], "by": "power_route.py"}
    fail = hops(d, esc, out)
    print("power_route: %d hops, %d without a site %s" % (len(out["hops"]), len(fail), fail), flush=True)
    order = os.environ.get("POWER_ORDER", "").split(",") if os.environ.get("POWER_ORDER") else ORDER
    # if a rail has an open terminal, route it earlier (after the +3V3 area
    # under U1) and try again
    for attempt in range(6):
        r = Router(d, out["hops"])
        for item in order:
            net, _, part = item.partition("@")
            if r.terms[net]:
                r.route(net, inside=bool(part))
                print("power_route: %-10s %d of %d terminals (%.1f s)" % ((item,) + r.stats[net]), flush=True)
        if not r.fails:
            break
        bad = []
        for f in r.fails:
            if f[0] not in bad:
                bad.append(f[0])
        print("power_route: attempt %d: open terminals on %s" % (attempt + 1, " ".join(bad)), flush=True)
        order = order[:1] + bad + [o for o in order[1:] if o not in bad]
    out["order"] = order
    out["rails"] = r.routed
    out["fails"] = [[f[0], round(f[1], 3), round(f[2], 3), f[3], f[4]] for f in r.fails]
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=0, sort_keys=True)
    length = collections.Counter()
    for items in r.routed.values():
        for it in items:
            if it["layer"] != "V3":
                length[it["layer"]] += math.dist(it["a"], it["b"])
    print("power_route: %d V3; track length %s mm" % (
        len(r.v3), {k: round(v, 1) for k, v in sorted(length.items())}))
    for f in out["fails"]:
        print("power_route: FAIL", f)
    return 1 if (fail or r.fails) else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
