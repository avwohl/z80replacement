# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The copper of the supply nets: the hops of the pads and the rail tracks
on L3 (In2.Cu) and L6 (In5.Cu).

    python power_route.py build/base.json escape/u1.json,escape/u1_fan.json power/power.json

Needs the system Python with numpy, scipy and shapely.  The input is the
dump of the board after the placement and the fixed fanout, and the
escape of U1.  The output is committed; make_pcb.py reads it.

0. Direct tracks (DIRECT, 11 November 2026, third round).  The switch nodes of the
   two buck converters (SW_3V3, SW_1V1), their feedback nets, the tracks from the
   input and output capacitors to the pins, and the tracks from the isolators to
   their capacitors are fixed tracks on B.Cu, from pad to pad, with no via.  The
   parts have fixed places (FIX in make_pcb.py).
1. Hops.  Each supply pad that is not a BGA ball and not GND gets a chain:
   V1 in the pad, a 0.089 mm stub on L2 (top pad) or L7 (bottom pad), and
   V2 at 0.35 mm to 1.0 mm from the pad.  The V2 of a top pad lands on L3,
   the V2 of a bottom pad on L6.  The BGA balls have their hops from the
   fanout of make_pcb.py.
2. Rails.  A maze router on a 0.05 mm raster joins the hops of each rail
   on L3 and L6, with buried vias V3 (L3-L6, through the core) between the
   two layers.  For +3V3_USB, L6 is the plane: a bottom hop is in the
   plane, a top hop gets a short L3 track to a V3 into the plane.  The
   other rails are trees of tracks.  The order of the rails and the cost of
   L6 (four times the cost of L3, to keep the +3V3 fill whole) come from a
   study on this board (docs/pcb.md).  L4 and L5 are for the signals.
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

from geom import BALL_HOPS, BH, BW, CY, PIN_PAD, ROW, USB_YHI, USB_YLO

RES = 0.05
NX, NY = int(BW / RES) + 1, int(BH / RES) + 1
# The order of the rails.  The +3V3 balls of U1 come before the long +3V3
# tree; "NET@NAME" routes only the terminals over the area NAME (ZONE_MARGIN
# around the ball field of U1 or U5) first.  The +3V3 terminals of the
# SRAM (U5) come first: its hops are in a full ball array.
# (+1V1 first since 10 November 2026: with the old order "+2V5", "+3V3@U5",
# "+1V1", ... four +3V3 hops of U1 found no route after the placement of the
# support parts; POWER_ORDER in the environment overrides this list)
# (round 3c: "NET#trunk" routes the TRUNK terminals of the net first, with wide tracks)
ORDER = ["+1V1", "+3V3#trunk", "+5V#trunk", "+2V5", "+3V3@U5", "+3V3", "+3V3_USB", "+5V", "VBUS",
         "+1V1_USB", "+5V_EFUSE", "VREG_AVDD"]
# The trunks (round 3c).  root: the pad where the current enters; pads: the pads that the
# trunk joins to it, as a tree (each one to the nearest copper of the trunk); widths: the
# widest track that routes is used.  At each layer change of a trunk there are 2 V3 in
# parallel.  The +3V3 trunk (r3b: 0.15 mm tracks, 250 to 300 mohm from L1.2 to the far
# supply pins of the translators and the SRAM) goes from the L1 output to the supply pins of
# U10 to U15, U5 and U16; the +5V trunk (r3b: 80 to 94 mohm) from socket pin 11 to the
# input pins of U18 and U19.
TRUNK = {
    "+3V3": dict(root=("L1", "2"),
                 pads=[(r, n) for r in ("U10", "U11", "U12", "U13", "U14", "U15") for n in ("23", "24")]
                 + [("U5", "D6"), ("U5", "E1"), ("U16", "5")],
                 widths=(0.6, 0.5, 0.4, 0.3)),
    "+5V": dict(root=("P1", "11"),
                pads=[("C52", "1"), ("U18", "3"), ("U18", "5"), ("C55", "1"), ("U19", "3"), ("U19", "5")],
                widths=(0.6, 0.5, 0.4, 0.3)),
}
TRUNK_L6COST = float(os.environ.get("TRUNK_L6COST", "1.0"))   # the cost of L6 for a trunk
TRUNK_BGA = float(os.environ.get("TRUNK_BGA", "8.0"))          # the cost of the ball field for a trunk
# L6 is also a signal layer; +3V3_USB is a plane on the USB side.  +3V3 is
# a tree.  After the routing, a +3V3 zone fills the free area of L6
# (make_pcb.py).
PLANE = {"+3V3_USB": "usb"}
AREA = {"+1V1": 0}               # the layer of the area of the rail
# parts whose signal pins also get a hop, like a supply pad (none: the
# signal router makes the hops of the translators)
HOP_ALL = ()     # the signal router makes the hops of the translators (bottom hops)
# 11 November 2026: +1V1 0.5 mm (was 0.25), +5V, VBUS and +5V_EFUSE 0.4 mm (were 0.2, 0.3,
# 0.2): the 1.5 A of the eFuse and the core current of U1 (review: 90 mohm from L2 to U1)
WIDTH = {"+1V1": 0.5, "+2V5": 0.15,
         "+5V": 0.4, "VBUS": 0.4, "+1V1_USB": 0.15, "+5V_EFUSE": 0.4, "VREG_AVDD": 0.15,
         "+3V3": 0.15, "+3V3_USB": 0.15}
BGA = ("U1", "U5")
# The fixed tracks on B.Cu: (net, width, points).  Each end of a track is in a pad of the
# net on the bottom side or on another track of the net (direct() checks this, and the
# clearance to the pads of the other nets).  The places of the parts are FIX in
# make_pcb.py.  A track that ends in a pin of U18 or U19 (0.35 mm wide lands at 0.5 mm
# pitch) starts where its round end stays inside the land.
DIRECT = [
    # U18, the 3.3 V buck: pin 4 (SW) to L1 pad 1: 1.0 mm long, 0.5 mm wide
    ("SW_3V3", 0.5, [(24.79, 8.60), (24.79, 9.575)]),
    # pin 3 (VIN) and pin 2 (GND) to the input capacitor C52
    ("+5V", 0.3, [(26.30, 8.50), (27.30, 8.62)]),
    ("GND", 0.3, [(26.30, 8.00), (26.85, 8.00), (27.25, 7.60)]),
    # L1 pad 2 to the output capacitor C53
    ("+3V3", 0.5, [(24.32, 11.05), (24.32, 12.12)]),
    # pin 1 (FB) to C51, R32 and R33, north of C52
    ("FB_3V3", 0.12, [(26.21, 7.45), (26.21, 6.90), (26.50, 6.61), (28.45, 6.61), (28.75, 6.73),
                      (28.75, 8.33)]),
    # U19, the 1.1 V buck: pin 4 (SW) to L2 pad 1: 1.0 mm long, 0.5 mm wide
    ("SW_1V1", 0.5, [(20.89, 9.10), (20.89, 10.085)]),
    # pin 3 (VIN) to the input capacitor C55
    ("+5V", 0.3, [(22.40, 9.05), (22.45, 10.20)]),
    # L2 pad 2 to the output capacitors C57 and C56
    ("+1V1", 0.5, [(20.86, 11.55), (20.86, 12.59)]),
    ("+1V1", 0.4, [(20.86, 12.59), (22.05, 13.07)]),
    # the +1V1 ends of C54 and R34 (the top of the feedback divider) are one node; their
    # hops join the +1V1 rail on L6, after the output capacitors
    ("+1V1", 0.2, [(22.92, 6.73), (23.85, 6.76)]),
    # pin 1 (FB) to C54, R35 and R34
    ("FB_1V1", 0.12, [(22.30, 7.95), (22.28, 6.80)]),
    ("FB_1V1", 0.12, [(22.45, 8.00), (23.25, 8.26), (23.85, 7.40)]),
    # the isolators: pin 16 (VDD2) of U3 to C76, pins 16 and 15 (GND) of U4 to C78
    ("+3V3", 0.2, [(19.10, 12.06), (19.85, 12.50)]),
    ("+3V3", 0.25, [(19.10, 17.745), (19.90, 17.75)]),
    ("GND", 0.25, [(19.10, 17.107), (19.90, 17.11)]),
]
DIRECT_CLR = 0.15              # a fixed track to a pad or a fixed track of another net
# The stub of a hop on L2 or L7 is WIDE_STUB wide (not 0.089 mm) for the pads of WIDE:
# the pads that carry the supply current of a rail.
WIDE_STUB = 0.2
WIDE = {("U22", "5"), ("U22", "6"), ("JP1", "1"), ("JP1", "2"), ("L1", "2"), ("L2", "2"),
        ("C14", "1"), ("C52", "1"), ("C53", "1"), ("C55", "1"), ("C56", "1"), ("C57", "1"),
        ("U18", "3"), ("U19", "3")}
# The pads of TWO get a second hop (a second V1 in the pad, 0.3 mm or more from the
# first, and a second V2), if a site is free.  The other pads of WIDE are on a fixed
# track of B.Cu with one more pad of the net, so they have two or three hops in parallel.
TWO = {("U22", "5"), ("U22", "6"), ("JP1", "1"), ("JP1", "2"), ("C14", "1")}
# The +1V1 current goes from L2 and its output capacitors (PARALLEL_V3) on L6 to the +1V1
# area of L3 under U1.  The L6 copper that these pads are on gets V3 into the area until it
# has N_V3 of them (it had one).
PARALLEL_V3 = {"L2", "C56", "C57"}
N_V3 = 3
# The +1V1 pads of the feedback divider of U19 (R34, C54) carry no current: their track is
# THIN_W wide, not the width of the rail.  It goes to the +1V1 copper that is nearest,
# after the output capacitors.
THIN = {"R34", "C54"}
THIN_W = 0.15
R_UV = 0.11                    # laser via land radius
V1_PITCH = 0.35                # the pitch of the two V1 of a pad of TWO: land to land 0.13 mm
R_V3 = 0.18                    # buried via land radius
STUB = 0.089
ZONE_MARGIN = 2.5              # mm around a ball field: the area of NET@U1, NET@U5
NECK = 0.1                     # the width of a neck-down to a terminal with no room for the rail
CLR_BGA, CLR = 0.089, 0.1016   # clearance inside and outside the BGA boxes
L6COST = float(os.environ.get("L6COST", "4.0"))
# The ring of L3 outside the U1 ball field (BAND mm wide): the hops of the
# U1 escape exits land there (signal router).  A rail there costs BAND_COST.
BAND = float(os.environ.get("BAND", "2.0"))
BAND_COST = float(os.environ.get("BAND_COST", "6.0"))
V3COST = 8.0                   # mm
U1_MARGIN = 0.6                # the +3V3 area: the U1 ball field + this
EDGE = 0.3
# the isolation boundary of the planes (make_pcb.py, planes())
USB_X, ISO = 16.35, 0.5
DIRS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.4142), (1, -1, 1.4142),
        (-1, 1, 1.4142), (-1, -1, 1.4142)]
YY, XX = np.mgrid[0:NY, 0:NX] * RES
STACK = ["F", "I1", "I2", "I3", "I4", "I5", "I6", "B"]
RAIL = ("I2", "I5")             # the rail layers 0 and 1 of the router


def span(v):
    """The layers of a via, from its top to its bottom layer."""
    a, b = STACK.index(v["top"]), STACK.index(v["bot"])
    return STACK[min(a, b):max(a, b) + 1]


def disc_mask(m, x, y, r):
    i0, i1 = max(0, int((y - r) / RES) - 1), min(NY, int((y + r) / RES) + 2)
    j0, j1 = max(0, int((x - r) / RES) - 1), min(NX, int((x + r) / RES) + 2)
    m[i0:i1, j0:j1] |= ((XX[i0:i1, j0:j1] - x) ** 2 + (YY[i0:i1, j0:j1] - y) ** 2) <= r * r


def seg_mask(m, a, b, r):
    n = max(2, int(math.dist(a, b) / (RES / 2)))
    for i in range(n + 1):
        disc_mask(m, a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, r)


def hops(d, esc, out, sig_hops=()):
    """Step 1: the hop sites of the non-BGA supply pads."""
    items = {l: [] for l in ("I1", "I2", "I5", "I6")}
    for v in d["vias"]:
        for l in span(v):
            if l in items:
                items[l].append((Point(v["x"], v["y"]).buffer(v["d"] / 2), v["net"]))
    for t in d["tracks"]:
        if t["layer"] in items:
            items[t["layer"]].append((LineString([(t["x1"], t["y1"]), (t["x2"], t["y2"])])
                                      .buffer(t["w"] / 2), t["net"]))
    for h in sig_hops:                          # the hops of the fan-out (fanout_bga.py)
        items["I1"] += [(Point(*h["pad"]).buffer(R_UV), h["net"]), (Point(*h["hop"]).buffer(R_UV), h["net"]),
                        (LineString([h["pad"], h["hop"]]).buffer(STUB / 2), h["net"])]
        items["I2"].append((Point(*h["hop"]).buffer(R_UV), h["net"]))
    for e in esc:
        if e.get("ball") in BALL_HOPS:
            continue          # not on the board: the ball hop of base.json is its copper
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

    # two pads at one point (J1: VBUS A4/B9, A9/B4) share one hop: the first
    # pad gets it, the second is skipped (else the V1 in the pad is doubled)
    uniq, seen = [], set()
    for p in sorted(pads, key=lambda p: (p["ref"], p["num"])):
        k = (p["net"], p["side"], round(p["x"], 3), round(p["y"], 3))
        if k not in seen:
            seen.add(k)
            uniq.append(p)
    pads = uniq
    # the V1 land in each pad: the V2 of the hop of another pad of the same net
    # keeps 0.2 mm land to land from it (adjacent pins of a 0.5 mm pitch part)
    plands = [((p["ref"], p["num"]), p["side"], p["net"], Point(p["x"], p["y"]).buffer(R_UV)) for p in pads]

    res, fail = [], []
    jobs = [(p, None) for p in pads]
    for p, first in jobs:
        key = (p["ref"], p["num"])
        bot = p["side"] == "B"
        l_stub, l_pw = ("I6", "I5") if bot else ("I1", "I2")
        sw = WIDE_STUB if key in WIDE else STUB
        tall = max(p["w"], p["h"]) > 1.5
        shifts = [(0, 0)]
        if tall:
            shifts += [(0, o) if p["h"] > p["w"] else (o, 0) for o in (0.4, -0.4, 0.8, -0.8)]
        if first is not None:
            # the second hop: its V1 is V1_PITCH (0.35 mm, round 3c: was 0.3, which left a
            # 0.080 mm slit between the lands on L7) or more from the first V1, in the pad
            steps = (0.4, -0.4, 0.8, -0.8) if tall else (V1_PITCH, -V1_PITCH)
            shifts = [s for s in [(0, 0)] + [(0, o) if p["h"] > p["w"] else (o, 0) for o in steps]
                      if math.hypot(p["x"] + s[0] - first[0], p["y"] + s[1] - first[1]) >= V1_PITCH - 1e-9
                      and abs(s[0]) <= p["w"] / 2 - R_UV + 1e-9 and abs(s[1]) <= p["h"] / 2 - R_UV + 1e-9]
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
                    if any(k != (p["ref"], p["num"]) and sd == p["side"] and nt == p["net"] and g.distance(land) < 0.2
                           for k, sd, nt, g in plands):
                        continue                # too close to the V1 of another pad
                    if not (0.5 <= x <= BW - 0.5 and 0.5 <= y <= BH - 0.5):
                        continue                # a rail must reach the hop
                    if any(math.hypot(hx - x, hy - y) < hs / 2 + 0.2 + R_UV for hx, hy, hs in holes):
                        continue
                    stub = LineString([(px, py), (x, y)]).buffer(sw / 2)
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
            if first is None:
                fail.append("%s.%s %s" % (p["ref"], p["num"], p["net"]))
            else:
                print("power_route: no site for a second hop of %s.%s" % key)
            continue
        px, py, x, y = best
        items[l_stub] += [(Point(px, py).buffer(R_UV), p["net"]), (Point(x, y).buffer(R_UV), p["net"]),
                          (LineString([(px, py), (x, y)]).buffer(sw / 2), p["net"])]
        items[l_pw].append((Point(x, y).buffer(R_UV), p["net"]))
        h = dict(ref=p["ref"], num=p["num"], net=p["net"], bot=bot,
                 pad=(round(px, 4), round(py, 4)), hop=(round(x, 4), round(y, 4)))
        if sw != STUB:
            h["w"] = sw
        res.append(h)
        if first is None and key in TWO:
            jobs.append((p, (px, py)))          # the list grows: the second hops come last
    out["hops"] = res
    return fail


def direct(d):
    """Step 0: the fixed tracks of DIRECT on B.Cu, as {net: [track]}.  Stops if an end
    of a track is not in a pad of the net (or on another fixed track of the net), or if
    a track is nearer than DIRECT_CLR to a pad or a fixed track of another net."""
    pads = [p for p in d["pads"] if p["side"] == "B" or p["attr"] in (0, 3)]

    def geo(p):
        return Point(p["x"], p["y"]).buffer(max(p["w"], p["h"]) / 2) if p["attr"] in (0, 3) else \
            Polygon([(p["x"] - p["w"] / 2, p["y"] - p["h"] / 2), (p["x"] + p["w"] / 2, p["y"] - p["h"] / 2),
                     (p["x"] + p["w"] / 2, p["y"] + p["h"] / 2), (p["x"] - p["w"] / 2, p["y"] + p["h"] / 2)])
    pg = [(geo(p), p) for p in pads]
    lines = [(LineString(pts).buffer(w / 2), net) for net, w, pts in DIRECT]
    out = collections.defaultdict(list)
    for k, (net, w, pts) in enumerate(DIRECT):
        line = lines[k][0]
        for end in (pts[0], pts[-1]):
            q = Point(end)
            if not any(p["net"] == net and g.contains(q) for g, p in pg) and \
                    not any(n == net and j != k and g.contains(q) for j, (g, n) in enumerate(lines)):
                raise SystemExit("power_route: DIRECT %s: the end %s is not in a pad of the net" % (net, end))
        for g, p in pg:
            if p["net"] != net and g.distance(line) < DIRECT_CLR:
                raise SystemExit("power_route: DIRECT %s: %.3f mm from %s.%s (%s)" % (
                    net, g.distance(line), p["ref"], p["num"], p["net"]))
        for j, (g, n) in enumerate(lines):
            if n != net and g.distance(line) < DIRECT_CLR:
                raise SystemExit("power_route: DIRECT %s: %.3f mm from a track of %s" % (
                    net, g.distance(line), n))
        for a, b in zip(pts, pts[1:]):
            out[net].append(dict(layer="B", a=(round(a[0], 4), round(a[1], 4)),
                                 b=(round(b[0], 4), round(b[1], 4)), w=w))
    return out


class Router:
    """Step 2: the rails on L3 (layer 0) and L6 (layer 1)."""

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
            s = span(v)
            if s in (["I1", "I2"], ["I5", "I6"]):            # the V2 of a hop (BGA fanout)
                l = 0 if s[0] == "I1" else 1
                if v["net"] in nid:
                    self.terms[v["net"]].append((v["x"], v["y"], l))
                    self.hops.append((v["x"], v["y"]))
                self.disc(l, v["x"], v["y"], R_UV, nid.get(v["net"], self.other))
            else:                                            # through or buried
                for l, name in enumerate(RAIL):
                    if name in s:
                        self.disc(l, v["x"], v["y"], v["d"] / 2, nid.get(v["net"], self.other))
        for t in d["tracks"]:
            l = {"I2": 0, "I5": 1}.get(t["layer"])
            if l is not None:
                m = np.zeros((NY, NX), bool)
                seg_mask(m, (t["x1"], t["y1"]), (t["x2"], t["y2"]), t["w"] / 2)
                self.own[l][m] = nid.get(t["net"], self.other)
        self.ref_of = {}                 # terminal -> the reference of its part
        self.pad_of = {}                 # terminal -> (reference, number) of its pad
        bypos = {(p["net"], round(p["x"], 3), round(p["y"], 3)): (p["ref"], p["num"])
                 for p in d["pads"] if p["attr"] == 1}
        self.trunk_info = []
        self.pads_all = d["pads"]
        for h in hop_list:
            l = 1 if h["bot"] else 0
            x, y = h["hop"]
            if h["net"] in nid:
                self.terms[h["net"]].append((x, y, l))
                self.ref_of[(x, y, l)] = h.get("ref")
                self.pad_of[(x, y, l)] = (h["ref"], h["num"]) if h.get("ref") else \
                    bypos.get((h["net"], round(h["pad"][0], 3), round(h["pad"][1], 3)))
            self.hops.append((x, y))
            self.disc(l, x, y, R_UV, nid.get(h["net"], self.other))
        for p in d["pads"]:
            if p["attr"] == 0:                                   # plated hole
                for l in (0, 1):
                    self.disc(l, p["x"], p["y"], max(p["w"], p["h"]) / 2, nid.get(p["net"], self.other))
                if p["net"] in nid and p["net"] not in PLANE:
                    self.terms[p["net"]].append((p["x"], p["y"], 0))
                    self.pad_of[(p["x"], p["y"], 0)] = (p["ref"], p["num"])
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
        u1 = [p for p in d["pads"] if p["ref"] == "U1"]
        bx0, bx1 = min(p["x"] for p in u1), max(p["x"] for p in u1)
        by0, by1 = min(p["y"] for p in u1), max(p["y"] for p in u1)
        ring = ((XX >= bx0 - BAND) & (XX <= bx1 + BAND) & (YY >= by0 - BAND) & (YY <= by1 + BAND)
                & ~((XX >= bx0) & (XX <= bx1) & (YY >= by0) & (YY <= by1)))
        self.lcost = [np.where(ring, BAND_COST, 1.0), np.full((NY, NX), L6COST)]
        bga = np.zeros((NY, NX), bool)
        for ref in BGA:
            ps = [p for p in d["pads"] if p["ref"] == ref]
            x0, x1 = min(p["x"] for p in ps) - 0.4, max(p["x"] for p in ps) + 0.4
            y0, y1 = min(p["y"] for p in ps) - 0.4, max(p["y"] for p in ps) + 0.4
            bga |= (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
        self.clr = np.where(bga, CLR_BGA, CLR)
        self.bga_box = bga
        u1 = [p for p in d["pads"] if p["ref"] == "U1"]
        self.u1_box = (min(p["x"] for p in u1) - U1_MARGIN, min(p["y"] for p in u1) - U1_MARGIN,
                       max(p["x"] for p in u1) + U1_MARGIN, max(p["y"] for p in u1) + U1_MARGIN)
        x0, y0, x1, y1 = self.u1_box
        self.area = {"+1V1": self.core,
                     "+3V3": (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)}
        self.zone = {}
        for ref in BGA:
            ps = [p for p in d["pads"] if p["ref"] == ref]
            x0, x1 = min(p["x"] for p in ps) - ZONE_MARGIN, max(p["x"] for p in ps) + ZONE_MARGIN
            y0, y1 = min(p["y"] for p in ps) - ZONE_MARGIN, max(p["y"] for p in ps) + ZONE_MARGIN
            self.zone[ref] = (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
        self.fails = []
        self.necks = []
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

    def astar(self, start, l0, blk, vok, tree, plane_goal=None, vcost=V3COST, strict=False):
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
                    near_start = (not strict) and l == l0 and abs(nx - sx) * RES < 0.3 and abs(ny - sy) * RES < 0.3
                    if not (near_start or (tree is not None and tree[l][ny, nx])):
                        continue
                ng = gc + c * RES * self.lcost[l][ny, nx]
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
                self.routed[net].append(dict(layer=RAIL[l], a=(round(a[0], 4), round(a[1], 4)),
                                             b=(round(b[0], 4), round(b[1], 4)), w=w))
        for vx, vy in r["vias"]:
            for l in (0, 1):
                self.disc(l, vx, vy, R_V3 + 0.03, n)     # + a raster margin
            self.v3.append((vx, vy))
            self.routed[net].append(dict(layer="V3", a=(round(vx, 4), round(vy, 4))))

    def parallel(self, net, vx, vy, w, blk, vok, count):
        """Up to count more V3 beside the V3 at (vx, vy), each joined to it by a track of
        the width w on L3 and on L6.  Returns the new V3."""
        n = self.nid[net]
        added = []
        cands = [(r, a) for r in (0.47, 0.5, 0.55, 0.6, 0.7, 0.8, 1.0) for a in range(0, 360, 15)]
        for r, a in cands:
            if len(added) >= count:
                break
            x = round((vx + r * math.cos(math.radians(a))) / RES) * RES
            y = round((vy + r * math.sin(math.radians(a))) / RES) * RES
            i, j = int(round(y / RES)), int(round(x / RES))
            if not (0 <= i < NY and 0 <= j < NX) or not vok[i, j]:
                continue
            if any(math.hypot(x - qx, y - qy) < 0.46 for qx, qy in self.v3 if (qx, qy) != (vx, vy)):
                continue
            if math.hypot(x - vx, y - vy) < 0.46:
                continue
            ok = True
            for l in (0, 1):
                m = np.zeros((NY, NX), bool)
                seg_mask(m, (vx, vy), (x, y), RES)
                if (blk[l] & m).any():
                    ok = False
            if not ok:
                continue
            for l in (0, 1):
                self.disc(l, x, y, R_V3 + 0.03, n)
                m = np.zeros((NY, NX), bool)
                seg_mask(m, (vx, vy), (x, y), w / 2)
                self.own[l][m] = n
                self.routed[net].append(dict(layer=RAIL[l], a=(round(vx, 4), round(vy, 4)),
                                             b=(round(x, 4), round(y, 4)), w=w))
            self.v3.append((x, y))
            self.routed[net].append(dict(layer="V3", a=(round(x, 4), round(y, 4))))
            added.append((x, y))
        return added

    def pad_for(self, t, net):
        """The (reference, number) of the pad of a terminal: its own, or for the V2 of a hop of
        the SRAM (no reference in the data) the nearest pad of the net within 1.3 mm."""
        if t in self.pad_of:
            return self.pad_of[t]
        best = None
        for p in self.pads_all:
            if p["net"] == net and p["attr"] in (0, 1):
                dd = math.hypot(p["x"] - t[0], p["y"] - t[1])
                if dd < 1.3 and (best is None or dd < best[0]):
                    best = (dd, (p["ref"], p["num"]))
        return best[1] if best else None

    def route(self, net, inside="", trunk=None):
        """_route; for a trunk, with the layer cost of TRUNK_L6COST on L6."""
        saved = self.lcost
        if trunk:
            # (the ring around U1 costs BAND_COST on L6 too: the exits of U1 land there)
            # and the ball field of U1 and U5 costs TRUNK_BGA on both layers: the supply and signal
            # hops of the balls need the copper there
            self.lcost = [np.where(self.bga_box, TRUNK_BGA, saved[0]),
                          np.where(self.bga_box, TRUNK_BGA, np.where(saved[0] > 1.0, saved[0], TRUNK_L6COST))]
        try:
            self._route(net, inside, trunk)
        finally:
            self.lcost = saved

    def _route(self, net, inside="", trunk=None):
        """Route the terminals of net that are not yet connected; with
        inside, only those over the area of the net.  With trunk (TRUNK[net]): only the
        terminals of its pads, with the widest track of trunk["widths"] that routes."""
        t0 = time.time()
        widths = list(trunk["widths"]) if trunk else [WIDTH[net]]
        w = widths[0]
        n = self.nid[net]
        dists = []
        for l in (0, 1):
            foreign = (self.own[l] != 0) & (self.own[l] != n)
            dists.append(ndi.distance_transform_edt(~foreign) * RES)

        def blocks(w):
            """The blocked cells of each layer for a track of width w."""
            m = EDGE + w / 2 + 0.03                    # copper to the board edge
            self.edge_w = (XX < m) | (XX > BW - m) | (YY < m) | (YY > BH - m)
            # (a track wider than 0.3 mm: 0.1 mm more margin: the raster gave 0.06 mm
            # clearance between a 0.5 mm +1V1 track and a +5V track)
            return [(dd < self.clr + w / 2 + 0.05 + 0.1 * (w > 0.3)) | self.edge_w for dd in dists]
        blk = blocks(w)
        vok = (dists[0] >= 0.34) & (dists[1] >= 0.34) & ~self.edge
        for vx, vy in self.hops:
            vok &= ((XX - vx) ** 2 + (YY - vy) ** 2) >= 0.45 ** 2
        for vx, vy in self.v3:
            vok &= ((XX - vx) ** 2 + (YY - vy) ** 2) >= 0.4 ** 2
        terms = [p for p in self.terms[net] if p not in self.done[net]]
        if inside:
            am = self.zone[inside] if inside in self.zone else self.area[net]
            terms = [p for p in terms if am[int(round(p[1] / RES)), int(round(p[0] / RES))]]
        if trunk:
            keep = set([trunk["root"]] + list(trunk["pads"]))
            terms = [p for p in terms if self.pad_for(p, net) in keep]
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
        elif self.done[net]:
            # the copper of an earlier pass of this net (NET@NAME) is the tree
            for it in self.routed[net]:
                if it["layer"] == "V3":
                    for gl in (0, 1):
                        disc_mask(tree[gl], it["a"][0], it["a"][1], R_V3)
                else:
                    seg_mask(tree[RAIL.index(it["layer"])], it["a"], it["b"], it["w"] / 2)
            for x, y, l in self.done[net]:
                disc_mask(tree[l], x, y, R_UV)
        else:
            def freedom(p):
                i, j = int(round(p[1] / RES)), int(round(p[0] / RES))
                return (~blk[p[2]][max(0, i - 16):i + 17, max(0, j - 16):j + 17]).sum()
            if not pend:
                self.stats[net] = (0, 0, round(time.time() - t0, 1))
                return
            pend.sort(key=lambda p: ((self.pad_for(p, net) != trunk["root"]) if trunk else 0, -freedom(p), p))
            x, y, l = pend.pop(0)
            disc_mask(tree[l], x, y, R_UV)
            self.done[net].add((x, y, l))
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
            if trunk:
                r, wr, bw = None, w, blk
                for wi in widths:
                    bw = blocks(wi)
                    r = self.astar((x, y), l, bw, vok, tree, vcost=V3COST, strict=True)
                    if r is not None:
                        wr = wi
                        break
                blocks(w)
                if r is None:
                    print("power_route: trunk of %s: no route to %s %s" % (net, self.pad_for((x, y, l), net), (x, y, l)))
                    continue
                self.commit(net, r, wr)
                vias = list(r["vias"])
                wl = min(wr, 0.3)               # the tracks to the parallel V3 are 0.3 mm at most
                bl = blocks(wl)
                for vx, vy in r["vias"]:
                    vias += self.parallel(net, vx, vy, wl, bl, vok, 1)
                blocks(w)
                self.trunk_info.append((net, self.pad_for((x, y, l), net), wr, len(r["vias"]), len(vias)))
                for vx, vy in vias:
                    vok &= ((XX - vx) ** 2 + (YY - vy) ** 2) >= 0.46 ** 2
                self.done[net].add((x, y, l))
                ok += 1
                for lx, pts in r["segs"]:
                    for a, b in zip(pts[:-1], pts[1:]):
                        seg_mask(tree[lx], a, b, wr / 2)
                for vx, vy in vias:
                    for gl in (0, 1):
                        disc_mask(tree[gl], vx, vy, R_V3)
                disc_mask(tree[l], x, y, R_UV)
                continue
            # over the area, a V3 down into it is cheaper than a track
            # along L3 to the copper of another terminal
            if self.ref_of.get((x, y, l)) in THIN:
                r = self.astar((x, y), l, blocks(THIN_W), vok, tree, vcost=V3COST)
                blocks(w)
                wr = THIN_W
            else:
                r = self.astar((x, y), l, blk, vok, tree, vcost=0.5 if inside and net in AREA else V3COST)
                wr = w
            if r is None and not inside and w > NECK:
                # a neck-down: a NECK track for this terminal only
                r = self.astar((x, y), l, blocks(NECK), vok, tree, vcost=V3COST)
                blocks(w)
                wr = NECK
                if r is not None:
                    self.necks.append((net, round(x, 3), round(y, 3)))
            if r is None:
                if not inside:
                    self.fails.append((net, x, y, l, "no route"))
                continue
            self.commit(net, r, wr)
            self.done[net].add((x, y, l))
            ok += 1
            for lx, pts in r["segs"]:
                for a, b in zip(pts[:-1], pts[1:]):
                    seg_mask(tree[lx], a, b, wr / 2)
            for vx, vy in r["vias"]:
                for gl in (0, 1):
                    disc_mask(tree[gl], vx, vy, R_V3)
            disc_mask(tree[l], x, y, R_UV)
        if net in AREA and not inside:
            self.more_v3(net, w, blk, vok)
        self.stats[net] = (ok, len(terms), round(time.time() - t0, 1))

    def more_v3(self, net, w, blk, vok):
        """The L6 copper of the pads of PARALLEL_V3 gets V3 into the area of the net on L3
        until it has N_V3: first at places where the L6 copper is under the area (no new
        track), then beside a V3 that it has (parallel())."""
        n = self.nid[net]
        src = [t for t in self.terms[net] if self.ref_of.get(t) in PARALLEL_V3 and t[2] == 1]
        if not src:
            return
        lab, _ = ndi.label(self.own[1] == n, structure=np.ones((3, 3)))
        sx, sy, _ = src[0]
        k = lab[int(round(sy / RES)), int(round(sx / RES))]
        mine = [tuple(it["a"]) for it in self.routed[net] if it["layer"] == "V3"]
        have = [v for v in mine if lab[int(round(v[1] / RES)), int(round(v[0] / RES))] == k]
        added = []
        # the centre of the land 0.2 mm inside the L6 copper and inside the area
        deep6 = ndi.distance_transform_edt(lab == k) * RES >= 0.2
        deep3 = ndi.distance_transform_edt(self.area[net]) * RES >= 0.2
        ii, jj = np.nonzero(deep6 & deep3 & vok)
        for o in np.argsort(np.hypot(jj * RES - sx, ii * RES - sy)):
            if len(have) + len(added) >= N_V3:
                break
            x, y = round(jj[o] * RES, 4), round(ii[o] * RES, 4)
            if any(math.hypot(x - qx, y - qy) < 0.45 for qx, qy in self.v3):
                continue
            for l in (0, 1):
                self.disc(l, x, y, R_V3 + 0.03, n)
            self.v3.append((x, y))
            self.routed[net].append(dict(layer="V3", a=(x, y)))
            added.append((x, y))
        for vx, vy in sorted(have, key=lambda v: math.hypot(v[0] - sx, v[1] - sy)):
            need = N_V3 - len(have) - len(added)
            if need <= 0:
                break
            added += self.parallel(net, vx, vy, w, blk, vok, need)
        print("power_route: %s: the L6 copper of %s had %d V3 %s, %d more: %s" % (
            net, "/".join(sorted(PARALLEL_V3)), len(have), have, len(added), added), flush=True)


def main(src, esc_file, dst):
    with open(src, encoding="utf-8") as f:
        d = json.load(f)
    esc, sig_hops = [], []
    for name in esc_file.split(","):            # escape/u1.json,escape/u1_fan.json
        with open(name, encoding="utf-8") as f:
            e = json.load(f)
        esc += e["escape"]
        sig_hops += [dict(net=h["net"], bot=False, pad=h["v1"], hop=h["v2"]) for h in e.get("hops", [])]
    with open(src, "rb") as f:
        out = {"base": hashlib.sha256(f.read()).hexdigest()[:16], "by": "power_route.py"}
    fixed = direct(d)
    print("power_route: %d fixed tracks on B.Cu (%s)" % (
        sum(len(v) for v in fixed.values()), " ".join(sorted(fixed))), flush=True)
    fail = hops(d, esc, out, sig_hops)
    print("power_route: %d hops, %d without a site %s" % (len(out["hops"]), len(fail), fail), flush=True)
    order = os.environ.get("POWER_ORDER", "").split(",") if os.environ.get("POWER_ORDER") else ORDER
    # if a rail has an open terminal, route it earlier (after the +3V3 area
    # under U1) and try again
    for attempt in range(6):
        r = Router(d, out["hops"] + sig_hops)
        for item in order:
            tr = None
            if "#" in item:
                net, _, _ = item.partition("#")
                part, tr = "", TRUNK[net]
            else:
                net, _, part = item.partition("@")
            if r.terms[net]:
                r.route(net, inside=part, trunk=tr)
                print("power_route: %-10s %d of %d terminals (%.1f s)" % ((item,) + r.stats[net]), flush=True)
        if not r.fails:
            break
        bad = []
        for f in r.fails:
            if f[0] not in bad:
                bad.append(f[0])
        print("power_route: attempt %d: open terminals on %s: %s" % (attempt + 1, " ".join(bad), r.fails), flush=True)
        order = order[:1] + [o for o in order[1:] if "#" in o] + bad +             [o for o in order[1:] if "#" not in o and o not in bad]
    out["order"] = order
    out["trunks"] = [list(t) for t in r.trunk_info]
    for t in r.trunk_info:
        print("power_route: trunk %s to %s: width %.2f, %d V3 (with the parallel ones: %d)" % (
            (t[0], "%s.%s" % t[1] if t[1] else "?") + t[2:]))
    for net, items in fixed.items():
        r.routed[net] += items
    out["rails"] = r.routed
    out["fails"] = [[f[0], round(f[1], 3), round(f[2], 3), f[3], f[4]] for f in r.fails]
    out["necks"] = r.necks
    for nk in r.necks:
        print("power_route: neck-down (%.1f mm) to %s at (%.3f, %.3f)" % ((NECK,) + tuple(nk)))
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
