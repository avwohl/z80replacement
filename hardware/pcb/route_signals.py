# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Route the signal nets of the board with the grid router sigroute.c.

    python route_signals.py [--iterations N]

Needs the system Python with numpy and shapely, and gcc (it compiles
sigroute.c into build/sigroute.dll when the source is newer).  The input
is build/unrouted.json: the dump of the board with the fixed fanout, the
escape of U1 and the supply copper (make_pcb.py writes it).  The output is
signals/signals.json (in git); make_pcb.py adds its tracks and vias.

Layers: F.Cu, In2.Cu to In5.Cu (L3 to L6, the core) and B.Cu.  Layer
changes: V4 (through, 0.36/0.15 mm) outside the BGA areas, V3 (buried
L3-L6, between two core layers), and a hop (V1, a stub on L2 or L7, V2)
between F.Cu and L3 or between B.Cu and L6.

Rules (the clearance of a track centre to other copper is the clearance
plus the half width plus a raster margin):

  - in a BGA area (the ball field + 2.0 mm): 0.089 mm track, 0.089 mm
    clearance (the PCBWay rule for a BGA area);
  - outside, outer layers: 0.1 mm track, 0.127 mm clearance (4/5 mil, the
    PCBWay normal rule);
  - outside, inner layers: 0.1 mm track, 0.1 mm clearance (4/4 mil).

The isolation: a net of the USB side stays in the USB area, a net of the
Z80 side stays out of it, with a 0.5 mm gap on each layer.
"""
import argparse
import collections
import ctypes
import hashlib
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
from matplotlib.path import Path as MPath
from shapely.geometry import LineString, Point, Polygon, box

from geom import BH, BW, CY, ISO_CHANNEL, JP2_NOTCH, JP2_X, PIN_PAD, ROW, USB_YHI, USB_YLO

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
RES = 0.05
# the grid origin: the ball rows of U1 and U5 (CY +/- the pitch) and the
# channels between them are on grid lines
OY = round((BH / 2) % RES, 4)
NX, NY = int(round(BW / RES)) + 1, int(round((BH - OY) / RES)) + 1
ALL = ["F", "I1", "I2", "I3", "I4", "I5", "I6", "B"]
RL = ["F", "I2", "I3", "I4", "I5", "B"]     # routing layers (sigroute.c: NL)
CORE = ("I2", "I3", "I4", "I5")             # the layers of a V3
OUTER = {"F", "B"}
MARGIN = 0.036                              # raster margin (half a diagonal step)
W_BGA, C_BGA = 0.089, 0.089
W_OUT, C_OUTER, C_INNER = 0.1, 0.127, 0.1
V_LAND, V_HOLE = 0.36, 0.15
U_LAND = 0.22                               # laser via land (V1, V2)
# the hop offsets in cells (0.35 mm): the V2 of a hop is at the V1 + HOP[d]
HOP = [(7, 0), (-7, 0), (0, 7), (0, -7), (5, 5), (5, -5), (-5, 5), (-5, -5)]
EDGE = 0.3
HOLE_CLR = 0.2                              # copper to the edge of a hole (hole_clearance rule)
BGA_MARGIN = 2.0                            # the ball field + this: the fan-out ring of fanout_bga.py
# PathFinder: the start congestion factor, its growth for each iteration,
# the history cost of a cell for each conflict
PRES0 = float(os.environ.get("PRES0", "0.5"))
PRES_MUL = float(os.environ.get("PRES_MUL", "1.1"))
# 11 November 2026: 1.5 (was 1.0): with 1.0, 11 of 12 variants of the board of the second
# round left 1 to 3 nets open (SRAM_A20 each time); with 1.5 the board routes
HIST_ADD = float(os.environ.get("HIST_ADD", "1.5"))
# the cost of a layer change, in mm of track: a via blocks space on several
# layers
COST_V4 = float(os.environ.get("COST_V4", "3.0"))
# the centre of a V4 stays this far out of a small SMD pad.  11 November 2026: 0.2 mm
# (was 0.1 mm): the 0.15 mm hole of the via is then at least 0.125 mm from the pad (the
# review asked for 0.1 mm: some holes were 0.03 to 0.08 mm from a pad of their net)
V4_PAD_KEEP = float(os.environ.get("V4_PAD_KEEP", "0.2"))
PASTE_RULE = os.environ.get("PASTE_RULE", "all")
PASTE_REFS = os.environ.get("PASTE_REFS", "L4,U17,D1,X2")
# (V3 1.0: with the own-hole spacing of sigroute.c, 1.5 left two nets open)
COST_V3 = float(os.environ.get("COST_V3", "1.0"))
# (hop 1.2: with the hop fixes of power_route.py, 1.5 left SRAM_A14 and AOE_N open)
# (hop 1.0 since 11 November 2026: with FLASH_CS_N on ball U17, 1.2 left CLK
# and FLASH_CLK open; 1.0 routes all nets)
COST_HOP = float(os.environ.get("COST_HOP", "1.0"))
# the cost factor of a track on F.Cu and B.Cu (the parts are there)
COST_OUTER = float(os.environ.get("COST_OUTER", "1.3"))
SUPPLY = {"GND", "GND_USB", "+3V3", "+3V3_USB", "+2V5", "+1V1",
          "+5V", "VBUS", "+1V1_USB", "+5V_EFUSE", "VREG_AVDD"}
# the nets of the USB side (as USB_NETS in make_pcb.py), and each net that ends in _U
USB_NETS = {"VBUS", "GND_USB", "+3V3_USB", "+1V1_USB", "+5V_EFUSE", "CC1", "CC2",
            "USB_DP", "USB_DM", "USB_DP_C", "USB_DM_C", "RUN", "SWCLK", "SWDIO", "QSPI_SS",
            "BOOTSEL", "CLK12", "VREG_LX", "VREG_AVDD", "EFUSE_EN", "EFUSE_FLT_N",
            "EFUSE_OVLO", "EFUSE_DVDT", "EFUSE_ILM"}
# the isolation boundary of each layer (make_pcb.py: BOUNDARY, USB_X, ISO)
ISO = 0.5
USB_XB = {"F": 17.3 - ISO / 2, "B": 15.8 - ISO / 2}
USB_XB.update({L: 16.35 for L in ALL if L.startswith("I")})
YY, XX = np.mgrid[0:NY, 0:NX] * RES
YY += OY


def usb_net(n):
    return n in USB_NETS or n.endswith("_U")


# ------------------------------------------------------------------ geometry
def window(x0, y0, x1, y1, pad):
    i0, i1 = max(0, int((y0 - pad - OY) / RES)), min(NY, int((y1 + pad - OY) / RES) + 2)
    j0, j1 = max(0, int((x0 - pad) / RES)), min(NX, int((x1 + pad) / RES) + 2)
    return i0, i1, j0, j1


def dist_rect(xs, ys, cx, cy, w, h):
    dx = np.maximum(np.abs(xs - cx) - w / 2, 0)
    dy = np.maximum(np.abs(ys - cy) - h / 2, 0)
    return np.hypot(dx, dy)


def dist_seg(xs, ys, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    ll = dx * dx + dy * dy
    t = np.clip(((xs - ax) * dx + (ys - ay) * dy) / ll, 0, 1) if ll > 0 else 0
    return np.hypot(xs - ax - t * dx, ys - ay - t * dy)


class Items:
    """The copper of the board as items with an exact distance function."""

    def __init__(self, d):
        self.items = []          # (layers, net, kind, params, bbox)
        self.holes = []          # (x, y, r, laser, layers)
        self.npth = []           # (x, y, r): the holes with no copper, a keep-out for tracks
        bga = {"U1", "U5"}
        for p in d["pads"]:
            if p["attr"] == 3:                      # hole, no copper: a hole obstacle
                self.holes.append((p["x"], p["y"], max(p["w"], p["h"]) / 2, False, ALL))
                self.npth.append((p["x"], p["y"], max(p["w"], p["h"]) / 2))
                continue
            layers = ALL if p["attr"] == 0 else [p["side"]]
            if p["attr"] == 0:
                self.holes.append((p["x"], p["y"], min(p["w"], p["h"]) / 2 - 0.15, False, ALL))
            kind = "circle" if p["ref"] in bga else "rrect"
            par = (p["x"], p["y"], p["w"], p["h"], p.get("r", 0.0))
            self.add(layers, p["net"] or "#%s.%s" % (p["ref"], p["num"]), kind, par,
                     (p["x"] - p["w"] / 2, p["y"] - p["h"] / 2, p["x"] + p["w"] / 2, p["y"] + p["h"] / 2))
        for v in d["vias"]:
            a, b = ALL.index(v["top"]), ALL.index(v["bot"])
            layers = ALL[min(a, b):max(a, b) + 1]
            r = v["d"] / 2
            self.add(layers, v["net"], "circle", (v["x"], v["y"], v["d"], v["d"]),
                     (v["x"] - r, v["y"] - r, v["x"] + r, v["y"] + r))
            self.holes.append((v["x"], v["y"], v["drill"] / 2, v["drill"] <= 0.101, layers))
        for t in d["tracks"]:
            hw = t["w"] / 2
            self.add([t["layer"]], t["net"], "seg", (t["x1"], t["y1"], t["x2"], t["y2"], hw),
                     (min(t["x1"], t["x2"]) - hw, min(t["y1"], t["y2"]) - hw,
                      max(t["x1"], t["x2"]) + hw, max(t["y1"], t["y2"]) + hw))
        for z in d["zones"]:
            if z["layer"] not in RL or not z["pts"]:
                continue
            xs = [q[0] for q in z["pts"]]
            if max(xs) - min(xs) > 30:
                continue                            # the +3V3 fill of L6: after the routing
            self.add([z["layer"]], z["net"], "poly", z["pts"],
                     (min(xs), min(q[1] for q in z["pts"]), max(xs), max(q[1] for q in z["pts"])))

    def add(self, layers, net, kind, par, bb):
        self.items.append((layers, net, kind, par, bb))

    @staticmethod
    def distance(kind, par, xs, ys):
        if kind == "rect":
            return dist_rect(xs, ys, par[0], par[1], par[2], par[3])
        if kind == "rrect":                     # a rounded rectangle (r = 0: a rectangle)
            r = par[4]
            return np.maximum(dist_rect(xs, ys, par[0], par[1], par[2] - 2 * r, par[3] - 2 * r) - r, 0)
        if kind == "circle":
            return np.maximum(np.hypot(xs - par[0], ys - par[1]) - par[2] / 2, 0)
        if kind == "seg":
            return np.maximum(dist_seg(xs, ys, *par[:4]) - par[4], 0)
        if kind == "poly":
            pts = np.array(par)
            inside = MPath(pts).contains_points(np.c_[xs.ravel(), ys.ravel()]).reshape(xs.shape)
            dd = np.full(xs.shape, 1e9)
            for a, b in zip(pts, np.roll(pts, -1, axis=0)):
                dd = np.minimum(dd, dist_seg(xs, ys, a[0], a[1], b[0], b[1]))
            return np.where(inside, 0, dd)
        raise ValueError(kind)

    @staticmethod
    def sdf(kind, par, xs, ys):
        """The signed distance to a pad (negative inside); for the other
        kinds the distance, which is 0 inside."""
        if kind == "circle":
            return np.hypot(xs - par[0], ys - par[1]) - par[2] / 2
        if kind in ("rect", "rrect"):
            r = par[4] if kind == "rrect" else 0.0
            qx = np.abs(xs - par[0]) - (par[2] / 2 - r)
            qy = np.abs(ys - par[1]) - (par[3] / 2 - r)
            return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
        return Items.distance(kind, par, xs, ys)


def nearest_two(items, netid, reach, zones=True):
    """For each layer: (d1, n1, d2): the distance to the nearest copper,
    its net, and the distance to the nearest copper of another net, within
    reach (farther is 9)."""
    out = {}
    for L in ALL:
        d1 = np.full((NY, NX), 9.0, np.float32)
        n1 = np.zeros((NY, NX), np.int32)
        d2 = np.full((NY, NX), 9.0, np.float32)
        n2 = np.zeros((NY, NX), np.int32)
        for layers, net, kind, par, bb in items.items:
            if L not in layers or (kind == "poly" and not zones):
                continue
            n = netid[net]
            i0, i1, j0, j1 = window(*bb, reach)
            xs, ys = XX[i0:i1, j0:j1], YY[i0:i1, j0:j1]
            d = Items.distance(kind, par, xs, ys).astype(np.float32)
            a1, b1 = d1[i0:i1, j0:j1], n1[i0:i1, j0:j1]
            a2, b2 = d2[i0:i1, j0:j1], n2[i0:i1, j0:j1]
            same1 = b1 == n
            same2 = (b2 == n) & ~same1
            other = ~same1 & ~same2
            # the same net as the nearest
            np.minimum(a1, np.where(same1, d, 9), out=a1)
            # the same net as the second
            upd = same2 & (d < a2)
            a2[upd] = d[upd]
            sw = same2 & (a2 < a1)
            t1, t2 = a1[sw].copy(), b1[sw].copy()
            a1[sw], b1[sw] = a2[sw], b2[sw]
            a2[sw], b2[sw] = t1, t2
            # a new net
            new1 = other & (d < a1)
            new2 = other & ~new1 & (d < a2)
            a2[new1], b2[new1] = a1[new1], b1[new1]
            a1[new1], b1[new1] = d[new1], n
            a2[new2], b2[new2] = d[new2], n
        out[L] = (d1, n1, d2)
    return out


def encode(near, thr):
    """0 = no copper within thr, net = only that net, -1 = two nets."""
    d1, n1, d2 = near
    v = np.where(d1 >= thr, 0, np.where(d2 < thr, -1, n1)).astype(np.int32)
    return v


def shift(a, dx, dy):
    """a moved so that out[y, x] = a[y + dy, x + dx] (the value at the
    cell + (dx, dy)); outside the grid: -1 (blocked)."""
    out = np.full(a.shape, -1, a.dtype)
    ys = slice(max(0, -dy), a.shape[0] - max(0, dy))
    xs = slice(max(0, -dx), a.shape[1] - max(0, dx))
    ys2 = slice(max(0, dy), a.shape[0] - max(0, -dy))
    xs2 = slice(max(0, dx), a.shape[1] - max(0, -dx))
    out[ys, xs] = a[ys2, xs2]
    return out


def combine(vals):
    """The value of a via site from the values of its layers."""
    out = np.zeros((NY, NX), np.int32)
    for v in vals:
        both = (out != 0) & (v != 0) & (out != v)
        out = np.where(out == 0, v, out)
        out[both | (v == -1)] = -1
    return out


# ------------------------------------------------------------------ main
def build_lib():
    src = os.path.join(HERE, "sigroute.c")
    dll = os.path.join(BUILD, "sigroute.dll")
    if not os.path.exists(dll) or os.path.getmtime(dll) < os.path.getmtime(src):
        subprocess.run(["gcc", "-O2", "-shared", "-o", dll, src], check=True)
    return ctypes.CDLL(dll)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iterations", type=int, default=60)
    a = ap.parse_args()
    src = os.path.join(BUILD, "unrouted.json")
    with open(src, "rb") as f:
        base = hashlib.sha256(f.read()).hexdigest()[:16]
    with open(src, encoding="utf-8") as f:
        d = json.load(f)
    t0 = time.time()
    items = Items(d)
    nets = sorted({it[1] for it in items.items})
    netid = {n: i + 1 for i, n in enumerate(nets)}

    # the areas
    bga = np.zeros((NY, NX), bool)
    keep4 = np.zeros((NY, NX), bool)              # no V4 here
    for ref in ("U1", "U5"):
        ps = [p for p in d["pads"] if p["ref"] == ref]
        x0, x1 = min(p["x"] for p in ps), max(p["x"] for p in ps)
        y0, y1 = min(p["y"] for p in ps), max(p["y"] for p in ps)
        bga |= (XX >= x0 - BGA_MARGIN) & (XX <= x1 + BGA_MARGIN) & (YY >= y0 - BGA_MARGIN) & (YY <= y1 + BGA_MARGIN)
        keep4 |= (XX >= x0 - 0.4) & (XX <= x1 + 0.4) & (YY >= y0 - 0.4) & (YY <= y1 + 0.4)
    # no V4 in a small SMD pad (0201, QFN, connector contact): PCBWay cannot
    # plug a 0.15 mm hole, and an open hole in a small pad takes the solder
    for p in d["pads"]:
        if p["attr"] == 1 and p["ref"] not in ("U1", "U5") and min(p["w"], p["h"]) < 0.5:
            ex, ey = p["w"] / 2 + V4_PAD_KEEP, p["h"] / 2 + V4_PAD_KEEP
            keep4 |= (XX >= p["x"] - ex) & (XX <= p["x"] + ex) & (YY >= p["y"] - ey) & (YY <= p["y"] + ey)
    # 11 November 2026 (round 3c): also no V4 in or near a pad that gets solder paste (the
    # hole is open: PCBWay plugs only 0.20 to 0.40 mm holes), on both sides.  The centre
    # stays V4_PAD_KEEP + the hole radius out of the pad or of the paste aperture, so the
    # hole edge is V4_PAD_KEEP out.  The test pads have no paste: they may keep their V4.
    # PASTE_RULE=small: only paste pads up to PASTE_SMALL mm, plus the refs in PASTE_REFS
    # (the through-hole shield pads of J1 have F.Paste in the footprint of the library too:
    # attr 0 and 1)
    paste_rects = [(p["x"], p["y"], p["w"], p["h"]) for p in d["pads"]
                   if p["attr"] in (0, 1) and p["ref"] not in ("U1", "U5") and p.get("paste")]
    paste_rects += [(p["x"], p["y"], p["w"], p["h"]) for p in d.get("paste_ap", [])
                    if p["ref"] not in ("U1", "U5")]
    if PASTE_RULE == "small":
        refs = set(PASTE_REFS.split(","))
        pr = [(p["x"], p["y"], p["w"], p["h"]) for p in d["pads"]
              if p["attr"] in (0, 1) and p["ref"] not in ("U1", "U5") and p.get("paste")
              and (min(p["w"], p["h"]) <= 0.8 or p["ref"] in refs)]
        pr += [(p["x"], p["y"], p["w"], p["h"]) for p in d.get("paste_ap", [])
               if p["ref"] not in ("U1", "U5") and (min(p["w"], p["h"]) <= 0.8 or p["ref"] in refs)]
        paste_rects = pr
    for cx, cy, w, h in paste_rects:
        ex, ey = w / 2 + V4_PAD_KEEP + V_HOLE / 2, h / 2 + V4_PAD_KEEP + V_HOLE / 2
        keep4 |= (XX >= cx - ex) & (XX <= cx + ex) & (YY >= cy - ey) & (YY <= cy + ey)
    ylo, yhi = USB_YLO, USB_YHI
    domain = {}
    for L in ALL:
        xb = USB_XB[L]
        usb = (XX <= xb) & (YY >= ylo) & (YY <= yhi)
        # the notch of the plane gap at JP2 (make_pcb.py, planes()): the GND plane of the
        # Z80 side is JP2_NOTCH farther in there, so the USB nets stay out of it (a V4 of
        # EFUSE_EN was 0.15 mm from the GND fill)
        usb &= ~((XX <= JP2_X + 0.2) & (YY < ylo + JP2_NOTCH))
        # the gap: ISO at the end of the USB area, ISO_CHANNEL to the
        # channels along the long edges (geom.py: 2 tracks on each layer)
        gap = (XX <= xb + ISO) & (YY >= ylo - ISO_CHANNEL) & (YY <= yhi + ISO_CHANNEL) & ~usb
        domain[L] = np.where(usb, 1, np.where(gap, 0, 2)).astype(np.uint8)
    edge = (XX < EDGE) | (XX > BW - EDGE) | (YY < EDGE) | (YY > BH - EDGE)

    # the fixed obstacles
    reach = 0.6
    near = nearest_two(items, netid, reach)
    print("route_signals: distance fields %.0f s" % (time.time() - t0), flush=True)
    block = []
    for L in RL:
        clr = np.where(bga, C_BGA, C_OUTER if L in OUTER else C_INNER)
        hw = np.where(bga, W_BGA, W_OUT) / 2
        v = encode(near[L], clr + hw + MARGIN)
        v[edge | ((XX < EDGE + hw) | (XX > BW - EDGE - hw) | (YY < EDGE + hw) | (YY > BH - EDGE - hw))] = -1
        # a track keeps clear of the holes with no copper (a connector peg)
        for hx, hy, hr in items.npth:
            v[np.hypot(XX - hx, YY - hy) < hr + HOLE_CLR + hw + MARGIN] = -1
        block.append(v)
    # the via sites
    # the holes near a via site: all holes for V4; for V3 only the holes
    # that reach the core (not the laser vias L1-L2 and L8-L7)
    vr = V_LAND / 2

    def hole_mask(sel, land=V_LAND / 2):
        holes = np.full((NY, NX), 9.0, np.float32)
        hole_l = np.full((NY, NX), 9.0, np.float32)
        for x, y, r, laser, layers in items.holes:
            if not sel(layers):
                continue
            i0, i1, j0, j1 = window(x - r, y - r, x + r, y + r, 0.6)
            dd = np.maximum(np.hypot(XX[i0:i1, j0:j1] - x, YY[i0:i1, j0:j1] - y) - r, 0).astype(np.float32)
            tgt = hole_l if laser else holes
            np.minimum(tgt[i0:i1, j0:j1], dd, out=tgt[i0:i1, j0:j1])
        return (holes < land + 0.2 + MARGIN) | (hole_l < land + 0.15 + MARGIN)
    hole_bad = hole_mask(lambda layers: True)
    hole_bad3 = hole_mask(lambda layers: any(L in layers for L in CORE))
    # a via of another net goes through a zone with a clearance hole: the
    # zones are no obstacle for a via
    near_v = nearest_two(items, netid, reach, zones=False)
    v4vals = []
    for L in ALL:
        clr = C_OUTER if L in OUTER else C_INNER
        v4vals.append(encode(near_v[L], vr + np.where(bga, C_BGA, clr) + MARGIN))
    v4 = combine(v4vals)
    v4[hole_bad | keep4 | (XX < EDGE + vr) | (XX > BW - EDGE - vr) | (YY < EDGE + vr) | (YY > BH - EDGE - vr)] = -1
    v3 = combine([encode(near_v[L], vr + np.where(bga, C_BGA, C_INNER) + MARGIN) for L in CORE])
    v3[hole_bad3 | edge] = -1
    # the hop sites: V1 at the cell (F-L2 or B-L7), a 0.089 mm stub on L2
    # (L7), V2 at the cell + HOP[d] (L2-L3 or L7-L6)
    hole_bad_u = hole_mask(lambda layers: True, land=U_LAND / 2)
    hop_t = np.zeros((8, NY, NX), np.int32)
    hop_b = np.zeros((8, NY, NX), np.int32)
    ur = U_LAND / 2
    for out_, outer, mid, inner in ((hop_t, "F", "I1", "I2"), (hop_b, "B", "I6", "I5")):
        v1 = combine([encode(near_v[outer], ur + np.where(bga, C_BGA, C_OUTER) + MARGIN),
                      encode(near_v[mid], ur + np.where(bga, C_BGA, C_INNER) + MARGIN)])
        v2 = combine([encode(near_v[mid], ur + np.where(bga, C_BGA, C_INNER) + MARGIN),
                      encode(near_v[inner], ur + np.where(bga, C_BGA, C_INNER) + MARGIN)])
        stub = encode(near_v[mid], W_BGA / 2 + np.where(bga, C_BGA, C_INNER) + MARGIN)
        v1[hole_bad_u | edge] = -1
        v2[hole_bad_u | edge] = -1
        for d, (dx, dy) in enumerate(HOP):
            parts = [v1, shift(v2, dx, dy)]
            for f in (0.25, 0.5, 0.75):
                parts.append(shift(stub, int(round(dx * f)), int(round(dy * f))))
            out_[d] = combine(parts)
    print("route_signals: obstacles %.0f s" % (time.time() - t0), flush=True)

    # the nets and their components
    signal = sorted(n for n in nets if n and not n.startswith("#") and n not in SUPPLY)
    by_net = collections.defaultdict(list)
    for it in items.items:
        by_net[it[1]].append(it)
    ncell = NX * NY
    jobs = []
    for n in signal:
        its = by_net[n]
        geo = []
        for layers, net, kind, par, bb in its:
            if kind == "rect":
                g = box(par[0] - par[2] / 2, par[1] - par[3] / 2, par[0] + par[2] / 2, par[1] + par[3] / 2)
            elif kind == "rrect":
                r = par[4]
                ix, iy = par[2] / 2 - r, par[3] / 2 - r
                if r <= 1e-6:
                    g = box(par[0] - ix, par[1] - iy, par[0] + ix, par[1] + iy)
                elif ix < 1e-6 and iy < 1e-6:
                    g = Point(par[0], par[1]).buffer(r)
                elif ix < 1e-6 or iy < 1e-6:
                    g = LineString([(par[0] - ix, par[1] - iy), (par[0] + ix, par[1] + iy)]).buffer(r)
                else:
                    g = box(par[0] - ix, par[1] - iy, par[0] + ix, par[1] + iy).buffer(r)
            elif kind == "circle":
                g = Point(par[0], par[1]).buffer(par[2] / 2)
            elif kind == "seg":
                g = LineString([(par[0], par[1]), (par[2], par[3])]).buffer(par[4])
            else:
                g = Polygon(par)
            geo.append((set(layers), g))
        parent = list(range(len(geo)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for i in range(len(geo)):
            for j in range(i + 1, len(geo)):
                if geo[i][0] & geo[j][0] and geo[i][1].intersects(geo[j][1]):
                    parent[find(i)] = find(j)
        comps = collections.defaultdict(list)
        for i in range(len(geo)):
            comps[find(i)].append(i)
        if len(comps) < 2:
            continue
        dom = 1 if usb_net(n) else 2
        cl = []
        for members in comps.values():
            nodes = []
            for i in members:
                layers, g = geo[i]
                layers_r = [L for L in RL if L in layers]
                if not layers_r:
                    continue
                x0, y0, x1, y1 = g.bounds
                i0, i1, j0, j1 = window(x0, y0, x1, y1, 0)
                xs, ys = XX[i0:i1, j0:j1], YY[i0:i1, j0:j1]
                kind, par = its[i][2], its[i][3]
                sd = Items.sdf(kind, par, xs, ys)
                # a terminal cell lies inside the copper by an inset, so the end
                # of a track is not a thin neck at a pad corner; when no cell is
                # free, the inset gets smaller
                for inset in (0.06, 0.03, 0.0):
                    inside = sd <= (-inset if inset else 1e-9)
                    found = []
                    for L in layers_r:
                        li = RL.index(L)
                        ok = inside & ((block[li][i0:i1, j0:j1] == 0) | (block[li][i0:i1, j0:j1] == netid[n])) \
                            & (domain[L][i0:i1, j0:j1] == dom)
                        ii, jj = np.nonzero(ok)
                        found += list(li * ncell + (ii + i0) * NX + (jj + j0))
                    if found:
                        break
                nodes += found
            nodes = sorted(set(nodes))
            if nodes:
                cl.append(nodes)
        if len(cl) < len(comps):
            print("route_signals: %s: %d of %d parts have no free cell" % (n, len(comps) - len(cl), len(comps)))
        if len(cl) >= 2:
            jobs.append((n, dom, cl))
    # short nets first
    def span(job):
        cells = [c % ncell for comp in job[2] for c in comp]
        xs = [c % NX for c in cells]
        ys = [c // NX for c in cells]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))
    jobs.sort(key=span)
    if os.environ.get("ROUTE_ONLY"):
        only = os.environ["ROUTE_ONLY"].split(",")
        jobs = [j for j in jobs if j[0] in only]
    print("route_signals: %d nets, %d connections, setup %.0f s" % (
        len(jobs), sum(len(j[2]) - 1 for j in jobs), time.time() - t0), flush=True)

    if os.environ.get("ROUTE_CUTS"):
        # free width of each layer along vertical cuts, and the nets that cross
        span = collections.Counter()
        for n, dom, cl in jobs:
            xs = [((c % ncell) % NX) * RES for comp in cl for c in comp]
            for x in range(2, 52, 2):
                if min(xs) < x < max(xs):
                    span[x] += 1
        for x in range(2, 52, 2):
            j = int(round(x / RES))
            free = []
            for li, L in enumerate(RL):
                col = block[li][:, j] == 0
                free.append(int(col.sum()) * RES)
            pitch = [0.236 if L in CORE else 0.263 for L in RL]
            cap = sum(f / p for f, p in zip(free, pitch))
            print("cut x=%2d: nets %3d; free mm %s; tracks about %.0f" % (
                x, span[x], " ".join("%s %.1f" % (L, f) for L, f in zip(RL, free)), cap))
        return 0
    if os.environ.get("ROUTE_SITES"):
        # the fixed grids and the terminals, for an analysis
        np.savez_compressed(os.path.join(BUILD, "sites.npz"), block=np.stack(block), v4=v4, v3=v3,
                            hop_t=hop_t, hop_b=hop_b, bga=bga)
        with open(os.path.join(BUILD, "jobs.json"), "w") as f:
            json.dump([[n, dom, [list(map(int, c)) for c in cl]] for n, dom, cl in jobs], f)
        return 0
    if os.environ.get("ROUTE_DEBUG"):
        import scipy.ndimage as ndi
        for n, dom, cl in jobs:
            if n not in os.environ["ROUTE_DEBUG"].split(","):
                continue
            nid = netid[n]
            for li, L in enumerate(RL):
                ok = ((block[li] == 0) | (block[li] == nid)) & (domain[L] == dom)
                lab, _ = ndi.label(ok, structure=np.ones((3, 3)))
                labs = []
                for comp in cl:
                    ls = sorted({int(lab.flat[c % ncell]) for c in comp if c // ncell == li})
                    labs.append(ls)
                sizes = {k: int((lab == k).sum()) for k in set(x for ls in labs for x in ls)}
                print("debug %s %s: component regions %s sizes %s" % (n, L, labs, sizes))
            use = [((block[li] == 0) | (block[li] == nid)) & (domain[L] == dom) for li, L in enumerate(RL)]
            v4ok = ((v4 == 0) | (v4 == nid)) & np.all([domain[L] == dom for L in RL], axis=0)
            core = [RL.index(L) for L in CORE]
            print("debug %s: V4 sites %d; with F and B free %d; V3 sites %d" % (
                n, int(v4ok.sum()), int((v4ok & use[0] & use[-1]).sum()),
                int((((v3 == 0) | (v3 == nid)) & np.all([use[li] for li in core], axis=0)).sum())))
            # flood with vias, in the search box of sigroute.c
            cs = [c % ncell for comp in cl for c in comp]
            xs_, ys_ = [c % NX for c in cs], [c // NX for c in cs]
            mm = int(5.0 / RES)
            bx = np.zeros((NY, NX), bool)
            bx[max(0, min(ys_) - mm):max(ys_) + mm + 1, max(0, min(xs_) - mm):max(xs_) + mm + 1] = True
            reach = [np.zeros((NY, NX), bool) for _ in RL]
            for c in cl[0]:
                reach[c // ncell].flat[c % ncell] = True
            v3ok = (v3 == 0) | (v3 == nid)
            for _ in range(20):
                before = sum(int(r.sum()) for r in reach)
                for li in range(len(RL)):
                    reach[li] = ndi.binary_propagation(reach[li], structure=np.ones((3, 3)), mask=use[li] & bx)
                anyr = np.any(reach, axis=0) & v4ok & bx
                for li in range(len(RL)):
                    reach[li] |= anyr & use[li]
                r3 = np.any([reach[li] for li in core], axis=0) & v3ok & bx
                for li in core:
                    reach[li] |= r3 & use[li]
                if sum(int(r.sum()) for r in reach) == before:
                    break
            hit = [any(reach[c // ncell].flat[c % ncell] for c in comp) for comp in cl]
            for comp in cl[1:]:
                for li in sorted({c // ncell for c in comp}):
                    cc = [c % ncell for c in comp if c // ncell == li]
                    cx, cy = cc[0] % NX, cc[0] // NX
                    win = (slice(max(0, cy - 20), cy + 21), slice(max(0, cx - 20), cx + 21))
                    print("   part on %s at (%.2f, %.2f): %d cells; within 1 mm: usable %d, reached %d, v4ok %d" % (
                        RL[li], cx * RES, cy * RES + OY, len(cc), int(use[li][win].sum()), int(reach[li][win].sum()),
                        int(v4ok[win].sum())))
            print("debug %s: flood from part 0 reaches %s; box x %.1f..%.1f y %.1f..%.1f" % (
                n, hit, (min(xs_) - mm) * RES, (max(xs_) + mm) * RES, (min(ys_) - mm) * RES, (max(ys_) + mm) * RES))
            np.save(os.path.join(BUILD, "debug_%s.npy" % n), np.stack([((block[li] == 0) | (block[li] == nid)) & (domain[L] == dom) for li, L in enumerate(RL)]))
        return 0
    # the call
    lib = build_lib()
    i32 = lambda a: np.ascontiguousarray(a, np.int32)
    f32 = lambda a: np.ascontiguousarray(a, np.float32)
    blk = i32(np.stack(block))
    region = np.ascontiguousarray(bga, np.uint8)
    dom_arr = np.ascontiguousarray(np.stack([domain[L] for L in RL]), np.uint8)
    lcost = np.array([COST_OUTER if L in OUTER else 1.0 for L in RL], np.float32)
    cells = lambda mm: mm / RES                         # a radius in cells, not rounded
    r_tt, r_tv, r_vt, r_ut = [], [], [], []
    for g in (0, 1):
        for L in RL:
            w = W_BGA if g else W_OUT
            c = C_BGA if g else (C_OUTER if L in OUTER else C_INNER)
            r_tt.append(cells(w + c + MARGIN))
            r_tv.append(cells(w / 2 + c + V_LAND / 2 + MARGIN))
            r_vt.append(cells(V_LAND / 2 + c + w / 2 + MARGIN))
            r_ut.append(cells(U_LAND / 2 + c + w / 2 + MARGIN))
    r_vv = cells(max(V_LAND + C_OUTER, V_HOLE + 0.25) + MARGIN)
    r_aux = cells(U_LAND + C_INNER + MARGIN)          # two hops on L2 (L7)
    r_a4 = cells(U_LAND / 2 + V_LAND / 2 + C_INNER + MARGIN)     # a hop and a V4 on L2 (L7)
    r_uv = cells(U_LAND / 2 + V_LAND / 2 + C_OUTER + MARGIN)      # a hop land and a via
    r_uu = cells(U_LAND + C_OUTER + MARGIN)                       # two hop lands
    net_ids, net_dom, net_comp, comp_off, term = [], [], [0], [0], []
    for n, dom, cl in jobs:
        net_ids.append(netid[n])
        net_dom.append(dom)
        for comp in cl:
            term += comp
            comp_off.append(len(term))
        net_comp.append(len(comp_off) - 1)
    nn = len(jobs)
    cap = 4_000_000
    out = np.zeros(cap, np.int32)
    out_off = np.zeros(nn + 1, np.int32)
    fail = np.zeros(nn, np.int32)
    log = np.zeros(2 * a.iterations, np.int32)
    conf_out = np.full(3 * 200000, -1, np.int32)
    P = ctypes.c_void_p
    ptr = lambda x: x.ctypes.data_as(P)
    lib.sr_route.restype = ctypes.c_int
    # each array in a name: a temporary array could be freed before the call
    keep = dict(v4=i32(v4), v3=i32(v3), hop_t=i32(hop_t), hop_b=i32(hop_b),
                r_tt=f32(r_tt), r_tv=f32(r_tv), r_vt=f32(r_vt), r_ut=f32(r_ut),
                net_ids=i32(net_ids), net_dom=i32(net_dom), net_comp=i32(net_comp),
                comp_off=i32(comp_off), term=i32(term))
    args = (NX, NY, ctypes.c_float(RES), ptr(blk), ptr(keep["v4"]), ptr(keep["v3"]),
            ptr(keep["hop_t"]), ptr(keep["hop_b"]),
            ptr(region), ptr(dom_arr), ptr(lcost), ctypes.c_float(COST_V4), ctypes.c_float(COST_V3),
            ctypes.c_float(COST_HOP),
            ptr(keep["r_tt"]), ptr(keep["r_tv"]), ptr(keep["r_vt"]), ctypes.c_float(r_vv),
            ptr(keep["r_ut"]), ctypes.c_float(r_aux), ctypes.c_float(r_a4), ctypes.c_float(r_uv),
            ctypes.c_float(r_uu),
            nn, ptr(keep["net_ids"]), ptr(keep["net_dom"]), ptr(keep["net_comp"]), ptr(keep["comp_off"]),
            ptr(keep["term"]),
            a.iterations, ctypes.c_float(PRES0), ctypes.c_float(PRES_MUL), ctypes.c_float(HIST_ADD),
            ctypes.c_float(5.0),
            ptr(out), cap, ptr(out_off), ptr(fail), ptr(log), ptr(conf_out), 200000)
    lib.sr_route.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_float] + [P] * 5 + \
        [P, P, P, ctypes.c_float, ctypes.c_float, ctypes.c_float, P, P, P, ctypes.c_float, P, ctypes.c_float,
         ctypes.c_float, ctypes.c_float, ctypes.c_float,
         ctypes.c_int, P, P, P, P, P, ctypes.c_int, ctypes.c_float, ctypes.c_float, ctypes.c_float,
         ctypes.c_float, P, ctypes.c_int, P, P, P, P, ctypes.c_int]
    t1 = time.time()
    conflicts = lib.sr_route(*args)
    for it in range(a.iterations):
        if log[2 * it] or log[2 * it + 1] or it == 0:
            print("route_signals: iteration %d: %d nets with conflicts (%d nodes), %d nets open" % (
                it + 1, log[2 * it], log[2 * it + 1] % 1000000, log[2 * it + 1] // 1000000))
        if it and not log[2 * it] and log[2 * it + 1] < 1000000:
            break
    print("route_signals: router %.0f s, %d nets with conflicts, %d nets open" % (
        time.time() - t1, conflicts, int(fail.sum())), flush=True)

    # the conflicts of the last iteration
    co = conf_out.reshape(-1, 3)
    co = co[:np.argmax(co[:, 0] < 0)] if (co[:, 0] < 0).any() else co
    if len(co):
        byk = collections.Counter(("track", "via", "hop")[k] for k in co[:, 2])
        byl = collections.Counter(RL[k // ncell] for k in co[:, 1])
        where = collections.Counter((RL[k // ncell], int(((k % ncell) % NX) * RES), int(((k % ncell) // NX) * RES + OY))
                                    for k in co[:, 1])
        print("route_signals: conflict nodes before the final pass %d: %s %s" % (len(co), dict(byk), dict(byl)))
        print("route_signals: places (layer, x, y mm): %s" % where.most_common(12))
        np.save(os.path.join(BUILD, "conflicts.npy"), co)
    # the result: tracks and vias
    tracks, vias, hops = [], [], []
    for k, (n, dom, cl) in enumerate(jobs):
        nodes = list(out[out_off[k]:out_off[k + 1]])
        runs, cur = [], []
        for v in nodes + [-1]:
            if v < 0:
                if cur:
                    runs.append(cur)
                cur = []
            else:
                cur.append(int(v))
        for run in runs:
            seg = [run[0]]
            for a_, b_ in zip(run, run[1:]):
                la, ca = divmod(a_, ncell)
                lb, cb = divmod(b_, ncell)
                if ca == cb:                         # a via
                    lo, hi = sorted((la, lb))
                    vias.append(dict(net=n, x=round((ca % NX) * RES, 4), y=round((ca // NX) * RES + OY, 4),
                                     top=RL[lo], bot=RL[hi]))
                    emit(tracks, n, seg, bga)
                    seg = [b_]
                elif la != lb:                       # a hop: V1 on the outer layer
                    outer = (0, len(RL) - 1)
                    (lv1, cv1), (lv2, cv2) = ((la, ca), (lb, cb)) if la in outer else ((lb, cb), (la, ca))
                    hops.append(dict(net=n, side="F" if lv1 == 0 else "B",
                                     v1=(round((cv1 % NX) * RES, 4), round((cv1 // NX) * RES + OY, 4)),
                                     v2=(round((cv2 % NX) * RES, 4), round((cv2 // NX) * RES + OY, 4))))
                    emit(tracks, n, seg, bga)
                    seg = [b_]
                else:
                    seg.append(b_)
            emit(tracks, n, seg, bga)
    # one via for each place and layer pair
    # (make_pcb.py puts each V3 on the same layers, so top and bot only tell
    # a V4 from a V3)
    uv = {(v["net"], v["x"], v["y"], v["top"] in CORE and v["bot"] in CORE): v for v in vias}
    # only a result with no conflict goes to signals/ (make_pcb.py adds it to
    # the board); else build/signals_conflicts.json, for the analysis
    ok = conflicts == 0 and not fail.any()
    out_dir = os.path.join(HERE, "signals") if ok else BUILD
    os.makedirs(out_dir, exist_ok=True)
    res = dict(base=base, by="route_signals.py", tracks=tracks, hops=hops, vias=sorted(uv.values(), key=lambda v: (v["net"], v["x"], v["y"])),
               failed=[jobs[k][0] for k in range(nn) if fail[k]], conflicts=conflicts)
    with open(os.path.join(out_dir, "signals.json" if ok else "signals_conflicts.json"), "w",
              encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=0, sort_keys=True)
    print("route_signals: %d tracks, %d vias, %d hops, open nets: %s" % (
        len(tracks), len(uv), len(hops), " ".join(res["failed"])))
    return 0 if conflicts == 0 and not res["failed"] else 1


def emit(tracks, n, seg, bga):
    """The tracks of a run of nodes on one layer: merge the steps in one
    direction; the width changes at the border of a BGA area."""
    if len(seg) < 2:
        return
    ncell = NX * NY
    layer = RL[seg[0] // ncell]
    pts = [((c % ncell) % NX, (c % ncell) // NX) for c in seg]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = out[-1], pts[i], pts[i + 1]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if cross != 0 or bga[b[1], b[0]] != bga[c[1], c[0]] or bga[a[1], a[0]] != bga[b[1], b[0]]:
            out.append(b)
    out.append(pts[-1])
    for a, b in zip(out, out[1:]):
        w = W_BGA if (bga[a[1], a[0]] or bga[b[1], b[0]]) else W_OUT
        tracks.append(dict(net=n, layer=layer, a=(round(a[0] * RES, 4), round(a[1] * RES + OY, 4)),
                           b=(round(b[0] * RES, 4), round(b[1] * RES + OY, 4)), w=w))


if __name__ == "__main__":
    sys.exit(main())
