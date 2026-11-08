# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Make the PCB of the full version from the schematic model.

Run with KiCad's own Python, which has the pcbnew module:

    "<KiCad>/bin/python.exe" make_pcb.py

Inputs:
  ../schematic/model.json   the net of each pin of each part (make_sch.py)
  ../schematic/parts.json   the footprint, value, sheet and owner of each part

PLACE gives the place of the large parts.  HINT gives a start point for some
parts that the program places itself.  The other parts (capacitors,
resistors, beads, LEDs, test pads) go near the pad of their owner IC that
has their net, in the domain of their nets (USB or Z80, on each side of the
isolation boundary), between the socket pin rows, with no courtyard
overlap.

Output: z80r.kicad_pcb, with the outline, 6 copper layers, the design
rules, every footprint and the net of every pad.  The board has no tracks.
"""
import json
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
SCH = os.path.join(os.path.dirname(HERE), "schematic")
KICAD_FP = os.path.join(os.path.dirname(os.path.dirname(pcbnew.__file__)), "share", "kicad", "footprints")
if not os.path.isdir(KICAD_FP):
    KICAD_FP = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KiCad", "10.0", "share",
                            "kicad", "footprints")
MM = pcbnew.FromMM
TOMM = pcbnew.ToMM

BW, BH = 52.4, 17.34
CY = BH / 2
ROW = 7.62                     # the socket pin rows at CY +/- ROW
PIN_PAD = 1.5
# The isolation boundary (x) on each side.  The USB domain is compact: J1
# and the RP2354A on the top; the isolators on the bottom straddle the
# boundary.
BOUNDARY = {False: 17.3, True: 15.8}       # top, bottom
GAP = 0.6                      # no part of one domain within GAP of the boundary
EDGE = 0.3                     # copper to board edge (PCBWay)
SPACE = 0.0                    # courtyard to courtyard: may touch, not overlap

# The large parts: ref -> (x, y, rotation, bottom).  (x, y) is the courtyard
# centre in mm, x from the USB-C end, y across the board (top view).
PLACE = {
    # top, USB domain: the receptacle front 0.5 mm past the board end (GCT
    # drawing); the RP2354A beside it, rotated so that its USB pins face J1
    "J1":  (4.0, CY, 270, False),
    "U2":  (12.75, CY + 0.45, 90, False),   # 0.45 mm down: U22 above it
    # top, Z80 domain
    "U17": (20.65, 5.35, 90, False),        # QSPI flash
    "X1":  (19.4, 10.5, 0, False),          # 25 MHz
    "U16": (19.4, 13.6, 0, False),          # CLK buffer
    "U1":  (29.1, CY, 270, False),          # ECP5, the routing study orientation
    "U5":  (42.85, CY, 90, False),          # DDR3L
    # bottom: the isolators straddle the boundary, side 1 (pins 1-8) toward
    # the USB end
    "U3":  (15.8, CY - 2.85, 180, True),
    "U4":  (15.8, CY + 2.85, 180, True),
    # bottom, under the DDR3L: the translators
    "U11": (37.2, CY - 3.2, 0, True), "U12": (41.5, CY - 3.2, 0, True),
    "U13": (45.8, CY - 3.2, 0, True), "U10": (37.2, CY + 3.2, 0, True),
    "U15": (41.5, CY + 3.2, 0, True), "U14": (45.8, CY + 3.2, 0, True),
}
# Parts that the program places, with a start point: ref -> (x, y, bottom).
# They are placed first, in this order.
HINT = {
    "U19": (21.6, 4.5, True), "U20": (21.6, 12.8, True),     # bucks 1V1, 1V35
    "U18": (25.5, 4.0, True), "U21": (32.0, 13.0, True),     # buck 3V3, LDO 2V5
    "D1":  (5.0, CY, True), "U6": (5.0, 4.0, True), "X2": (9.5, 13.5, True),
    "L4":  (9.8, 4.5, True), "U22": (12.75, 3.45, False),
    "JP1": (11.0, 14.6, True), "JP2": (8.0, 14.6, True),
}

# the nets of the USB domain (and every net that ends in _U)
USB_NETS = {"VBUS", "GND_USB", "+3V3_USB", "+1V1_USB", "+5V_EFUSE", "CC1", "CC2",
            "USB_DP", "USB_DM", "USB_DP_C", "USB_DM_C", "RUN", "SWCLK", "SWDIO", "QSPI_SS",
            "BOOTSEL", "CLK12", "VREG_LX", "VREG_AVDD", "EFUSE_EN", "EFUSE_FLT_N",
            "EFUSE_OVLO", "EFUSE_DVDT", "EFUSE_ILM"}
GROUNDS = {"GND", "GND_USB"}


def load_fp(ident):
    lib, name = ident.split(":")
    path = os.path.join(SCH, "z80r.pretty") if lib == "z80r" else os.path.join(KICAD_FP, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit("make_pcb: no footprint %s" % ident)
    return fp


def usb_side(nets):
    return any(n in USB_NETS or n.endswith("_U") for n in nets)


def bbox(fp, side_layer):
    """The courtyard box of a footprint in mm, or the pad box if it has none."""
    poly = fp.GetCourtyard(side_layer)
    if poly.OutlineCount():
        b = poly.BBox()
    else:
        b = fp.GetBoundingBox(False)
    return (TOMM(b.GetLeft()), TOMM(b.GetTop()), TOMM(b.GetRight()), TOMM(b.GetBottom()))


def silk(fp, bottom):
    """The reference goes to the fabrication layer (the assembly drawing); a
    passive part has no silkscreen.  The board is too dense for references
    on the silkscreen, and PCBWay places the parts from the placement file.
    The ICs, the connectors and the LEDs keep their outlines and pin 1
    marks."""
    fab = pcbnew.B_Fab if bottom else pcbnew.F_Fab
    ref = fp.Reference()
    ref.SetLayer(fab)
    ref.SetTextSize(pcbnew.VECTOR2I(MM(0.4), MM(0.4)))
    ref.SetTextThickness(MM(0.06))
    ref.SetPosition(fp.GetPosition())
    if fp.GetReference()[:2] in ("C", "R", "FB", "L", "TP", "JP") or fp.GetReference()[0] in "CRL":
        for item in list(fp.GraphicalItems()):
            if item.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                fp.Remove(item)


def overlap(a, b, gap=SPACE):
    return not (a[2] + gap <= b[0] + 1e-6 or b[2] + gap <= a[0] + 1e-6 or
                a[3] + gap <= b[1] + 1e-6 or b[3] + gap <= a[1] + 1e-6)


# Custom design rules (z80r.kicad_dru).
DRU = """(version 1)
# GCT USB4105: the land pattern of GCT puts pads A1, A12, B1 and B12 0.194 mm
# from the holes of the pegs (no plating).
(rule "J1 pads to its pegs"
  (condition "A.memberOfFootprint('J1') && B.memberOfFootprint('J1')")
  (constraint hole_clearance (min 0.19mm)))
# Laser microvias, 0.10 mm drill and 0.22 mm land (docs/pcb.md): the ring
# is 0.06 mm.  The board rules for the ring and the hole clearance are for
# mechanical drills; a laser via has no drill wander.  Land to land, the
# offset hop of the next ball keeps 0.134 mm.
(rule "laser via ring"
  (condition "A.isMicroVia()")
  (constraint annular_width (min 0.06mm)))
(rule "laser via hole to copper"
  (condition "A.isMicroVia()")
  (constraint hole_clearance (min 0.15mm)))
"""


def write_project(path):
    """z80r.kicad_pro: the design rules and the net classes live in the
    project file, not in the board file.  The base is a project file of the
    KiCad templates."""
    tpl = os.path.join(os.path.dirname(KICAD_FP), "template", "Arduino_Nano", "Arduino_Nano.kicad_pro")
    with open(tpl, encoding="utf-8") as f:
        pro = json.load(f)
    pro["meta"]["filename"] = os.path.basename(path)
    pro.pop("sheets", None)
    pro["boards"] = []
    rules = pro["board"]["design_settings"]["rules"]
    rules.update({
        "allow_microvias": True, "allow_blind_buried_vias": True,
        "min_clearance": 0.089, "min_track_width": 0.089, "min_connection": 0.089,
        # the pin pads are EDGE from the edge; 0.01 mm for the rounding to nm
        "min_copper_edge_clearance": EDGE - 0.01, "min_hole_clearance": 0.2,
        "min_hole_to_hole": 0.25,
        "min_microvia_diameter": 0.22, "min_microvia_drill": 0.1,
        "min_through_hole_diameter": 0.15, "min_via_diameter": 0.36, "min_via_annular_width": 0.1,
        "min_silk_clearance": 0.0, "min_text_height": 0.6, "min_text_thickness": 0.1,
    })
    # silkscreen over a pad of the next part: the Gerber plot removes the
    # silkscreen in the solder mask openings, so this causes no defect
    pro["board"]["design_settings"]["rule_severities"]["silk_over_copper"] = "ignore"
    ns = pro["net_settings"]
    ns["classes"] = [dict(ns["classes"][0], name="Default", clearance=0.089, track_width=0.089,
                          via_diameter=0.36, via_drill=0.15, microvia_diameter=0.22,
                          microvia_drill=0.1, diff_pair_width=0.1, diff_pair_gap=0.12)]
    ns.pop("netclass_assignments", None)
    ns.pop("netclass_patterns", None)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(pro, f, indent=2)
        f.write("\n")


def design_rules(board):
    """The HDI rules of docs/pcb.md (second-order staggered, 1+1+2+1+1)."""
    board.SetCopperLayerCount(6)
    ds = board.GetDesignSettings()
    ds.m_CopperEdgeClearance = MM(EDGE)
    ds.m_TrackMinWidth = MM(0.089)
    ds.m_MinClearance = MM(0.089)
    ds.m_ViasMinSize = MM(0.36)
    ds.m_MinThroughDrill = MM(0.15)
    ds.m_ViasMinAnnularWidth = MM(0.1)
    ds.m_MicroViasAllowed = True
    ds.m_MicroViasMinSize = MM(0.22)
    ds.m_MicroViasMinDrill = MM(0.1)
    ds.m_HoleClearance = MM(0.2)
    ds.m_HoleToHoleMin = MM(0.25)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(MM(0.089))
    nc.SetClearance(MM(0.089))
    nc.SetViaDiameter(MM(0.36))
    nc.SetViaDrill(MM(0.15))
    nc.SetuViaDiameter(MM(0.22))
    nc.SetuViaDrill(MM(0.1))


# The USB area of the planes: inside the socket pin rows, ISO from the pin
# pads (they are Z80 nets), and up to the boundary between the RP2354A
# (top) and the isolators (bottom).  The Z80 planes keep ISO from it.
ISO = 0.5
USB_X = 16.35


def zone(board, netinfo, layer, net, pts, prio):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(netinfo[net])
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(MM(0.15))
    z.SetMinThickness(MM(0.1))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(MM(x), MM(y))
    board.Add(z)
    return z


# The vias of docs/pcb.md, "Fanout structure" (6 layers, second-order
# staggered HDI 1+1+2+1+1):
#   V1  laser, L1-L2 (F.Cu-In1) and L6-L5 (B.Cu-In4), in the pad, filled
#   V2  laser, L2-L3 (In1-In2) and L5-L4 (In4-In3), offset from its V1
#   V3  buried, L3-L4 (In2-In3), mechanical
#   V4  through, outside the BGAs
UVIA = (0.22, 0.10)            # land, drill
BURIED = (0.36, 0.15)
STUB = 0.089
SUPPLY = ("+1V1", "+1V35", "+2V5", "+3V3", "DDR_VDD", "DDR_VDDQ", "VREF_DDR")


def add_via(board, net, x, y, top, bot, kind=pcbnew.VIATYPE_MICROVIA, size=UVIA):
    v = pcbnew.PCB_VIA(board)
    board.Add(v)
    v.SetViaType(kind)
    v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    v.SetLayerPair(top, bot)
    v.SetWidth(MM(size[0]))
    v.SetDrill(MM(size[1]))
    v.SetNet(net)
    return v


def add_track(board, net, a, b, layer, w=STUB):
    t = pcbnew.PCB_TRACK(board)
    board.Add(t)
    t.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1])))
    t.SetEnd(pcbnew.VECTOR2I(MM(b[0]), MM(b[1])))
    t.SetLayer(layer)
    t.SetWidth(MM(w))
    t.SetNet(net)
    return t


def fanout(board):
    """The deterministic part of the fanout.

    BGA balls (U1, 0.5 mm; U5, 0.8 mm): a GND ball gets V1 in its pad onto
    the L2 GND plane.  A supply ball gets V1 in its pad, a stub on L2 to the
    centre of four balls, and V2 there onto L3.  On U1 the +1V1 balls hop
    toward the centre of the package (the +1V1 area of L3 covers the core),
    the other supply balls hop outward; on U5 the hops point away from the
    signal channel between the two ball groups.  The signal balls are for
    the router.

    Other parts: each GND or GND_USB pad gets V1 in the pad onto the GND
    plane next to its side (L2 or L5); an exposed pad gets a grid of V1.

    Returns the L2-L3 hop points of U1: of its +1V1 balls (for the L3
    area), and of its other supply balls (which must stay outside it)."""
    core, other = [], []
    for ref in ("U1", "U5"):
        fp = board.FindFootprintByReference(ref)
        c = fp.GetPosition()
        cx, cy = TOMM(c.x), TOMM(c.y)
        half = 0.25 if ref == "U1" else 0.4
        taken = set()
        for pad in fp.Pads():
            n = pad.GetNetname()
            if not n:
                continue
            p = pad.GetPosition()
            x, y = TOMM(p.x), TOMM(p.y)
            if n == "GND":
                add_via(board, pad.GetNet(), x, y, pcbnew.F_Cu, pcbnew.In1_Cu)
                continue
            if n not in SUPPLY or n == "VREF_DDR":
                continue
            add_via(board, pad.GetNet(), x, y, pcbnew.F_Cu, pcbnew.In1_Cu)
            sx = 1 if x > cx else -1
            sy = 1 if y > cy else -1
            if ref == "U1":
                inward = n == "+1V1"
                if inward:
                    sx, sy = -sx, -sy
            # the four diagonal centres, the preferred one first
            cands = [(sx, sy), (sx, -sy), (-sx, sy), (-sx, -sy)]
            if ref == "U5":
                cands = [(sx, sy), (-sx, sy), (sx, -sy), (-sx, -sy)]
            for dx, dy in cands:
                h = (round(x + dx * half, 3), round(y + dy * half, 3))
                if h not in taken:
                    break
            else:
                raise SystemExit("make_pcb: no free hop for %s %s" % (ref, pad.GetNumber()))
            taken.add(h)
            add_track(board, pad.GetNet(), (x, y), h, pcbnew.In1_Cu)
            add_via(board, pad.GetNet(), h[0], h[1], pcbnew.In1_Cu, pcbnew.In2_Cu)
            if ref == "U1":
                (core if n == "+1V1" else other).append(h)
    for fp in board.GetFootprints():
        if fp.GetReference() in ("U1", "U5"):
            continue
        top = not fp.IsFlipped()
        layers = (pcbnew.F_Cu, pcbnew.In1_Cu) if top else (pcbnew.B_Cu, pcbnew.In4_Cu)
        for pad in fp.Pads():
            if pad.GetNetname() not in GROUNDS or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            b = pad.GetBoundingBox()
            x0, y0, x1, y1 = (TOMM(b.GetLeft()), TOMM(b.GetTop()), TOMM(b.GetRight()),
                              TOMM(b.GetBottom()))
            if (x1 - x0) * (y1 - y0) > 1.0:
                # an exposed pad: a grid of V1 at 0.6 mm, 0.2 mm inside the edge
                nx = max(1, int((x1 - x0 - 0.4) / 0.6) + 1)
                ny = max(1, int((y1 - y0 - 0.4) / 0.6) + 1)
                for i in range(nx):
                    for j in range(ny):
                        vx = (x0 + x1) / 2 + (i - (nx - 1) / 2) * 0.6
                        vy = (y0 + y1) / 2 + (j - (ny - 1) / 2) * 0.6
                        add_via(board, pad.GetNet(), vx, vy, *layers)
            else:
                p = pad.GetPosition()
                add_via(board, pad.GetNet(), TOMM(p.x), TOMM(p.y), *layers)
    return core, other


def core_area(core, other, m=0.2, keep=0.25):
    """The L3 +1V1 area: the box around the +1V1 hops (margin m), with each
    corner cut at 45 degrees so that every other hop is at least keep
    outside it."""
    x0, x1 = min(x for x, _ in core) - m, max(x for x, _ in core) + m
    y0, y1 = min(y for _, y in core) - m, max(y for _, y in core) + m
    cut = {}
    for px, py in other:
        if not (x0 - keep < px < x1 + keep and y0 - keep < py < y1 + keep):
            continue
        cx = x0 if px - x0 < x1 - px else x1
        cy = y0 if py - y0 < y1 - py else y1
        need = abs(px - cx) + abs(py - cy) + keep * 2 ** 0.5
        if need > min(x1 - x0, y1 - y0) / 2:
            raise SystemExit("make_pcb: hop (%.2f, %.2f) is inside the +1V1 area" % (px, py))
        cut[(cx, cy)] = max(cut.get((cx, cy), 0), need)
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    pts = []
    for i, (cx, cy) in enumerate(corners):
        c = cut.get((cx, cy), 0)
        if not c:
            pts.append((cx, cy))
            continue
        for qx, qy in (corners[i - 1], corners[(i + 1) % 4]):
            # a point c from the corner along the edge toward (qx, qy)
            dx = (qx > cx) - (qx < cx)
            dy = (qy > cy) - (qy < cy)
            pts.append((cx + dx * c, cy + dy * c))
    return pts


def planes(board, netinfo, core=(), other=()):
    """L2 (In1.Cu) and L5 (In4.Cu): GND and GND_USB.  L4 (In3.Cu): +3V3
    and +3V3_USB.  L3 (In2.Cu): the +1V1 area over the core of the FPGA,
    around the L2-L3 hops of its +1V1 balls (core); the rest of L3 is for
    the router.  The other rails (+1V35, +2V5, +5V, DDR_VDD, DDR_VDDQ) get
    their copper with the routing."""
    pin_in = CY - ROW + PIN_PAD / 2           # the inner edge of the pin pads
    ylo, yhi = pin_in + ISO, BH - pin_in - ISO
    usb = [(0, ylo), (USB_X, ylo), (USB_X, yhi), (0, yhi)]
    e = ISO
    z80 = [(0, 0), (BW, 0), (BW, BH), (0, BH), (0, yhi + e), (USB_X + e, yhi + e),
           (USB_X + e, ylo - e), (0, ylo - e)]
    for layer, gnd, usbnet in ((pcbnew.In1_Cu, "GND", "GND_USB"),
                               (pcbnew.In4_Cu, "GND", "GND_USB"),
                               (pcbnew.In3_Cu, "+3V3", "+3V3_USB")):
        zone(board, netinfo, layer, usbnet, usb, 1)
        zone(board, netinfo, layer, gnd, z80, 0)
    if core:
        zone(board, netinfo, pcbnew.In2_Cu, "+1V1", core_area(core, other), 2)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def main():
    with open(os.path.join(SCH, "model.json")) as f:
        model = json.load(f)
    with open(os.path.join(SCH, "parts.json")) as f:
        parts = json.load(f)
    byref = {p["ref"]: p for p in parts}
    missing = [r for r in list(PLACE) + list(HINT) if r not in byref]
    if missing:
        raise SystemExit("make_pcb: not in the schematic: %s" % missing)

    board = pcbnew.BOARD()
    design_rules(board)
    # the origin of the drill, Gerber and placement files: the lower left
    # corner of the board (make_fab.py)
    board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(0, MM(BH)))

    r = pcbnew.PCB_SHAPE(board)
    r.SetShape(pcbnew.SHAPE_T_RECT)
    r.SetStart(pcbnew.VECTOR2I(MM(0), MM(0)))
    r.SetEnd(pcbnew.VECTOR2I(MM(BW), MM(BH)))
    r.SetLayer(pcbnew.Edge_Cuts)
    r.SetWidth(MM(0.1))
    board.Add(r)

    netinfo = {}
    for ref, pins in model.items():
        for n in pins.values():
            if n and n not in netinfo:
                ni = pcbnew.NETINFO_ITEM(board, n)
                board.Add(ni)
                netinfo[n] = ni

    def set_nets(fp, ref):
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num and num not in model[ref]:
                raise SystemExit("make_pcb: %s pad %s is not in the model" % (ref, num))
            n = model[ref].get(num)
            if n:
                pad.SetNet(netinfo[n])

    placed = {"top": [], "bot": []}

    def add(fp, ref, value, x, y, rot, bottom, centre=False):
        """Put fp at (x, y): its origin, or with centre its courtyard centre."""
        fp.SetReference(ref)
        fp.SetValue(value)
        board.Add(fp)
        fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        fp.SetOrientationDegrees(rot)
        if bottom:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        if centre:
            b = bbox(fp, pcbnew.B_CrtYd if bottom else pcbnew.F_CrtYd)
            fp.Move(pcbnew.VECTOR2I(MM(x - (b[0] + b[2]) / 2), MM(y - (b[1] + b[3]) / 2)))
        set_nets(fp, ref)
        silk(fp, bottom)
        side = "bot" if bottom else "top"
        # P1's courtyard is the whole board; its pads are outside the strip
        # that the other parts use, so it is no obstacle
        if ref == "P1":
            return fp
        placed[side].append(bbox(fp, pcbnew.B_CrtYd if bottom else pcbnew.F_CrtYd))
        # a hole is an obstacle on the other side too: a plated pad with the
        # copper clearance, a hole with no plating (a peg) with the hole
        # clearance and the courtyard margin
        other = "top" if bottom else "bot"
        for pad in fp.Pads():
            m = {pcbnew.PAD_ATTRIB_PTH: 0.2, pcbnew.PAD_ATTRIB_NPTH: 0.45}.get(pad.GetAttribute())
            if m is not None:
                b = pad.GetBoundingBox()
                placed[other].append((TOMM(b.GetLeft()) - m, TOMM(b.GetTop()) - m,
                                      TOMM(b.GetRight()) + m, TOMM(b.GetBottom()) + m))
        return fp

    # 1. the socket pins and the parts in PLACE
    loose = []
    for p in parts:
        ref = p["ref"]
        if ref == "P1":
            # the origin of P1 is the centre of the pin pattern
            add(load_fp(p["footprint"]), ref, p["value"], BW / 2, CY, 0, False)
        elif ref in PLACE:
            x, y, rot, bot = PLACE[ref]
            add(load_fp(p["footprint"]), ref, p["value"], x, y, rot, bot, centre=True)
        else:
            loose.append(p)

    # 2. the other parts, near their owner
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    strip = (CY - ROW + PIN_PAD / 2 + 0.15, CY + ROW - PIN_PAD / 2 - 0.15)
    turn = {}                  # (owner, net) -> the count of parts that aimed at it
    hint_order = list(HINT)
    # the parts with a hint first, then the larger parts (an 0201 fits into a
    # gap that a larger part cannot use), the decoupling of the BGAs and the
    # QFN first in each size
    loose.sort(key=lambda p: (hint_order.index(p["ref"]) if p["ref"] in HINT else 99,
                              "0201" in p["footprint"], "0402" in p["footprint"],
                              0 if p["owner"] in ("U1", "U5", "U2") else 1))
    def find(p, step):
        """The best place (d, x, y, rot, bottom) for part p, or None."""
        ref = p["ref"]
        nets = [n for n in model[ref].values() if n]
        usb = usb_side(nets)
        owner = fps.get(p["owner"])
        sig = [n for n in nets if n not in GROUNDS] or nets
        target = None
        if owner is not None:
            pads = sorted((pd for pd in owner.Pads() if pd.GetNetname() in sig),
                          key=lambda pd: (pd.GetNetname(), pd.GetNumber()))
            if pads:
                # successive parts on one net aim at different pads of it
                k = (owner.GetReference(), pads[0].GetNetname())
                n = turn.get(k, 0)
                turn[k] = n + 1
                c = pads[(n * 7) % len(pads)].GetPosition()
            else:
                c = owner.GetPosition()
            target = (TOMM(c.x), TOMM(c.y))
        # the decoupling of the FPGA goes under it, on the bottom
        oside = owner.IsFlipped() if owner is not None else True
        if p["owner"] == "U1":
            oside = True
        if ref in HINT:
            target = HINT[ref][:2]
            oside = HINT[ref][2]
        if target is None:
            target = (BW / 2, CY)
        ty = min(max(target[1], strip[0]), strip[1])
        best = None
        for bottom in (oside, not oside):
            side = "bot" if bottom else "top"
            xlo, xhi = ((EDGE, BOUNDARY[bottom] - GAP) if usb else
                        (BOUNDARY[bottom] + GAP, BW - EDGE))
            tx = min(max(target[0], xlo), xhi)
            for rot in (0, 90):
                # the courtyard at the origin; on the bottom it is mirrored
                # in x (a footprint off the board must not be flipped: pcbnew
                # crashes)
                probe = load_fp(p["footprint"])
                probe.SetOrientationDegrees(rot)
                b0 = bbox(probe, pcbnew.F_CrtYd)
                if bottom:
                    b0 = (-b0[2], b0[1], -b0[0], b0[3])
                for k in range(0, int(55 / step)):
                    found = None
                    for i in range(-k, k + 1):
                        for j in (-k, k) if abs(i) != k else range(-k, k + 1):
                            x, y = tx + i * step, ty + j * step
                            bb = (b0[0] + x, b0[1] + y, b0[2] + x, b0[3] + y)
                            if bb[0] < xlo or bb[2] > xhi or bb[1] < strip[0] or bb[3] > strip[1]:
                                continue
                            if any(overlap(bb, o) for o in placed[side]):
                                continue
                            d = (x - tx) ** 2 + (y - ty) ** 2 + (0 if bottom == oside else 4.0)
                            if found is None or d < found[0]:
                                found = (d, x, y)
                    if found:
                        if best is None or found[0] < best[0]:
                            best = (found[0], found[1], found[2], rot, bottom)
                        break
        return best

    # a 0.25 mm search grid, then a 0.1 mm grid for the parts with no place
    for step in (0.25, 0.1):
        left = []
        for p in loose if step == 0.25 else retry:
            best = find(p, step)
            if best is None:
                left.append(p)
                continue
            _, x, y, rot, bottom = best
            add(load_fp(p["footprint"]), p["ref"], p["value"], x, y, rot, bottom)
        retry = left
    unplaced = [p["ref"] for p in retry]

    core, other = fanout(board)
    planes(board, netinfo, core, other)
    out = os.path.join(HERE, "z80r.kicad_pcb")
    board.Save(out)
    write_project(os.path.join(HERE, "z80r.kicad_pro"))
    with open(os.path.join(HERE, "z80r.kicad_dru"), "w", encoding="utf-8", newline="\n") as f:
        f.write(DRU)
    print("make_pcb: %d footprints, %d nets, %d parts placed by the program, %d with no place: %s"
          % (len(board.GetFootprints()), len(netinfo), len(loose) - len(unplaced),
             len(unplaced), " ".join(unplaced)))
    return 1 if unplaced else 0


if __name__ == "__main__":
    sys.exit(main())
