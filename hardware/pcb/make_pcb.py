# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Make the PCB of the full version from the schematic model.

Run with KiCad's own Python, which has the pcbnew module:

    "<KiCad>/bin/python.exe" make_pcb.py

Inputs:
  ../schematic/model.json   the net of each pin of each part (make_sch.py)
  ../schematic/parts.json   the footprint, value, sheet and owner of each part

PLACE gives the place of the large parts.  HINT gives a start point for some
parts that the program places itself.  NEAR lists the support parts that must
be close to the pins of their owner (find_near(): the shortest distance from
each pad to the same net of the owner, on both sides; LIMIT is the longest
distance that is allowed).  The other parts (capacitors,
resistors, beads, LEDs, test pads) go near the pad of their owner IC that
has their net, in the domain of their nets (USB or Z80, on each side of the
isolation boundary), between the socket pin rows, with no courtyard
overlap.

Output: z80r.kicad_pcb, with the outline, 8 copper layers, the design
rules, every footprint and the net of every pad.  The board has no tracks.
"""
import collections
import hashlib
import json
import math
import os
import random
import sys

import numpy as np
import pcbnew

import dump_board
from geom import (BALL_HOPS, BH, BW, CY, JP2_NOTCH, JP2_X, OVERHANG, PIN_PAD, ROW, USB_YHI,
                  USB_YLO)

HERE = os.path.dirname(os.path.abspath(__file__))
SCH = os.path.join(os.path.dirname(HERE), "schematic")
KICAD_FP = os.path.join(os.path.dirname(os.path.dirname(pcbnew.__file__)), "share", "kicad", "footprints")
if not os.path.isdir(KICAD_FP):
    KICAD_FP = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KiCad", "10.0", "share",
                            "kicad", "footprints")
MM = pcbnew.FromMM
TOMM = pcbnew.ToMM

# The isolation boundary (x) on each side.  The USB domain is compact: J1
# and the RP2354A on the top; the isolators on the bottom straddle the
# boundary.
BOUNDARY = {False: 17.3, True: 15.8}       # top, bottom
GAP = 0.6                      # no part of one domain within GAP of the boundary
EDGE = 0.3                     # copper to board edge (PCBWay)
THICKNESS = 1.2                # mm: the PCBWay "normal process" minimum for 8 layers
SPACE = 0.0                    # courtyard to courtyard: may touch, not overlap

# The large parts: ref -> (x, y, rotation, bottom).  (x, y) is the courtyard
# centre in mm, x from the USB-C end, y across the board (top view).
U5_SHIFT = 1.5
JP2_DY = 0.2                   # the offset of the jumper JP2 and of the plane gap beside it
# geom.py: JP2_X (the plane gap has its notch for x < JP2_X, planes()) and JP2_NOTCH.
# (11 November 2026, third round) the notch of the plane gap is JP2_NOTCH deep (was JP2_DY,
# 0.2 mm): the GND plane ends at y 6.50 for x < 1.9 and the GND_USB plane starts at y 7.00.
# The pad 2 (GND) of JP2 has its two V1 at y 6.25 (JP2_VIA): the 0.22 mm lands end at
# y 6.36, 0.14 mm inside the GND plane.  (With the V1 at the pad centre, y 6.40, the land
# was only 0.06 mm inside the plane, which ended at y 6.35.)  The lands of the pad 1 start
# at y 7.19, 0.19 mm inside the GND_USB plane.
# (round 3c) The GND plane steps at x = JP2_X - JP2_GND_STEP (was JP2_X - 0.3): the corner of
# the GND fill (1.7, 6.50) is then 0.52 mm from the corner of the GND_USB fill (2.2, 6.65)
# (0.38 mm before).  The lands of the V1 of the pad 2 (x 0.64 to 1.36) stay 0.34 mm inside
# the step.
JP2_GND_STEP = 0.5
JP2_VIA = {"1": (0.0, 0.0), "2": (0.0, -0.15)}     # the offset of the V1 from the pad centre
JP2_VIAS = (-0.25, 0.25)       # two V1 in each pad of JP2, at these x offsets
T_X = (34.3, 42.0, 48.8)       # the translator columns: a 0.9 mm gap for a capacitor after the first
# The header bodies of P1 are on the bottom side: 2.54 mm wide strips centred on the pin
# rows.  No pad of a bottom-side part is inside a strip widened by 0.2 mm on each
# side (11 November 2026, second round).  HDR_LO..HDR_HI is the y range that the pads of
# the bottom parts may use.  The translators are in PLACE and stay where they were: with
# the rows 0.1 mm farther in (T_YN 8.825, T_YS 16.525, which gives 0.245 mm), no router
# variant routed SRAM_A20 (18 variants of 3 boards).  Their pads are 0.145 mm from the
# strip (0.055 mm inside the widened strip) on the south row.
BODY_HALF, BODY_MARGIN = 1.27, 0.20
HDR_LO = CY - ROW + BODY_HALF + BODY_MARGIN      # 6.52
HDR_HI = CY + ROW - BODY_HALF - BODY_MARGIN      # 18.82
T_YN, T_YS = 8.725, 16.625     # the translator rows
PLACE = {
    # top, USB domain: the receptacle front 0.5 mm past the board end (GCT
    # drawing); the RP2354A beside it, rotated so that its USB pins face J1
    "J1":  (3.9, CY, 270, False),
    # JP2 joins GND_USB and GND: its pads are on the two sides of the low
    # edge of the USB area, left of socket pin 1 (no channel track there)
    # (11 November 2026: on the top side, 0.2 mm farther in: the pad 2 is 0.3 mm from the
    # pad of socket pin 40, and no bottom pad is in the body strip of the header;
    # planes() has a notch of 0.2 mm in the plane gap there)
    "JP2": (1.0, USB_YLO + JP2_DY, 90, False),
    "U2":  (12.75, CY + 0.9, 90, False),   # down: SW1 and U22 above it
    # bottom, USB domain: L4 (the inductor of the core regulator of U2) has its own
    # footprint with wider pads since the third round of 11 November 2026 (a wider
    # courtyard).  It is here, at the place that find() gave it before, so that it does
    # not move.
    "L4":  (9.8, 8.0, 0, True),
    # top, Z80 domain
    "U17": (20.65, OVERHANG + 5.35, 90, False),        # QSPI flash
    "X1":  (19.4, OVERHANG + 10.5, 0, False),          # 25 MHz
    "U16": (19.4, OVERHANG + 13.6, 0, False),          # CLK buffer
    "U1":  (29.1, CY, 270, False),          # ECP5, the routing study orientation
    # the SRAM (memory mode 2): at the place of the old DDR3L, 1.5 mm east
    # of the middle of the free length (route_signals.py)
    "U5":  (42.85 + U5_SHIFT, CY, 90, False),
    # bottom: the isolators straddle the boundary, side 1 (pins 1-8) toward
    # the USB end
    "U3":  (15.8, CY - 2.85, 180, True),
    "U4":  (15.8, CY + 2.85, 180, True),
    # bottom: the translators.  The Z80 side (pins 3-10) of U10/U15 faces the
    # north pin row (pins 21-40), of U11/U12 the south pin row (pins 1-20), of
    # U13/U14 the board end.  (Until 10 November 2026 the socket pin numbers
    # were mirrored, and U11/U12 were north and U10/U15 south.)
    # (docs/pcb.md, "Routing").
    # Since 10 November 2026 (the SOT815-1 footprint with the 0.9 mm lands of the
    # package drawing, courtyard 4.8 x 6.8 mm) all six lie with the long axis
    # along x, in two rows of three that touch the header body strips: the north
    # row (y = 8.725) U10, U15, U13 and the south row (y = 16.625) U11, U12, U14.
    # The Z80 side (pins 3-10) faces the pin row of the part, the 3.3 V side
    # the 3.2 mm strip in the middle, where their capacitors are.
    "U10": (T_X[0], T_YN, 270, True), "U15": (T_X[1], T_YN, 270, True),
    "U13": (T_X[2], T_YN, 270, True),
    "U11": (T_X[0], T_YS, 90, True), "U12": (T_X[1], T_YS, 90, True),
    "U14": (T_X[2], T_YS, 90, True),
}
# Parts that the program places, with a start point: ref -> (x, y, bottom).
# They are placed first, in this order.
# parts that must be on the top side: the only side that is reachable with
# the module in the socket
TOP_ONLY = {"SW1"}
# (round 3c: with D2 and D3 in TOP_ONLY the placement finds no place for D3 on the top side:
# D3 lands 21.8 mm from its owner, LIMIT 2.7 mm.  So D2 stays on the top side and D3 on the
# bottom side, as in the third round.)
HINT = {
    "SW1": (10.8, OVERHANG + 4.2, False),                                # BOOTSEL button
    "U19": (21.6, OVERHANG + 4.5, True),                                 # buck 1V1
    "U18": (25.5, OVERHANG + 4.0, True), "U21": (32.0, OVERHANG + 13.0, True),     # buck 3V3, LDO 2V5
    "D1":  (5.0, CY, True), "U6": (5.0, OVERHANG + 4.0, True), "X2": (9.5, OVERHANG + 13.5, True),
    "U22": (14.3, OVERHANG + 4.2, False),
    "JP1": (11.0, OVERHANG + 14.6, True),
    # two +1V1 capacitors of U1 that stay out of the middle under U1: their
    # hops on L6 and L7 blocked the V3 of four +3V3 balls (power_route.py)
    "C18": (27.85, 16.42, True), "C22": (25.85, 14.17, True),
    # the decoupling of the translators: the 5 V capacitor next to pin 1 (the
    # short end with the supply pins: west for the north row, east for the
    # south row), the 3.3 V capacitor in the 3.2 mm strip in the middle next
    # to pin 23.  A 5 V capacitor over pin 1 goes on the top side where that
    # is free (x > 39.8 mm and not under U5).
    "C1": (T_X[0] - 3.1, T_YN - 0.75, True), "C2": (T_X[0] - 2.25, 11.55, True),
    "C12": (T_X[1] - 2.25, 11.55, True),
    "C7": (T_X[2] - 2.8, T_YN - 0.75, False), "C8": (T_X[2] - 2.25, 11.55, True),
    "C3": (T_X[0] + 3.85, T_YS + 0.75, True), "C4": (T_X[0] + 2.25, 13.8, True),
    "C5": (T_X[1] + 2.8, T_YS + 0.75, False), "C6": (T_X[1] + 2.25, 13.8, True),
    "C9": (T_X[2] + 2.8, T_YS + 0.75, False), "C10": (T_X[2] + 2.25, 13.8, True),
}

# The parts with a fixed place (11 November 2026, third round): ref -> (x, y, rotation,
# bottom), the origin of the footprint; the rotation is the rotation before the flip to the
# bottom side (the flip mirrors x: a part with rotation 0 has its pad 1 at +x).  They are placed after the HINT parts and before all
# other parts.  power_route.py (DIRECT) joins their pads with tracks on B.Cu, so a
# change here needs a change there.
#   U18 (3.3 V buck, pins 1 to 3 at x 26.21, pin 4 SW at (24.79, 8.50)): L1 is below pin 4
#   as before the second round; the input capacitor C52 is beside pins 2 and 3; the output
#   capacitor C53 is below L1; the feedback parts C51, R32, R33 are east of C52.
#   U19 (1.1 V buck, pins 1 to 3 at x 22.31, pin 4 SW at (20.89, 9.00)): L2 is below pin 4,
#   the input capacitor C55 is below pin 3, the output capacitors C56 and C57 are below L2;
#   the feedback parts C54, R34, R35 are beside pin 1 (FB).
#   C26 (4.7 uF, +2V5) is at ball N6 of U1; C76 and C78 are beside pin 16 of the isolators
#   U3 and U4; C46 is the nearest place to pin 8 of U17 that the header body strip and the
#   courtyard of U3 permit; R47 (the pull-up of FLASH_CLK) is under pin 6 of U17.
FIX = {
    "L1":  (24.80, 10.30, -90, True), "C52": (27.53, 8.06, 90, True),
    "C53": (24.80, 12.12, 180, True),
    "C51": (29.07, 6.73, 0, True), "R32": (29.07, 7.53, 0, True),
    "R33": (29.07, 8.33, 180, True),
    "L2":  (20.65, 10.81, -90, True), "C55": (22.53, 11.03, -90, True),
    "C57": (20.86, 13.07, -90, True), "C56": (22.53, 13.07, 180, True),
    "C54": (22.60, 6.73, 0, True), "R34": (23.85, 7.08, -90, True),
    "R35": (23.25, 8.58, -90, True),
    "C26": (28.50, 11.40, 180, True),
    "C76": (19.95, 12.86, -90, True), "C78": (19.95, 17.43, 90, True),
    "C46": (19.95, 7.08, -90, True),
    "R47": (21.10, 6.73, 180, True),
}

# The support parts that must lie close to the pins that they serve (the
# decoupling of the ICs, the feedback of the bucks, the inductors, the
# bypass of the oscillators): ref -> the distance in mm (the pad to the nearest
# pad of the owner IC on the same net) that the part aims at.  find_near()
# places these after the HINT parts, the nearest radius first, with the
# search on the true distance of both pads, on both sides of the board.
NEAR = {
    "C15": 2.5, "C16": 2.5, "C17": 2.5, "C18": 2.5, "C19": 2.5, "C20": 2.5, "C21": 2.8,
    "C22": 2.5, "C23": 2.5, "C24": 3.0, "C25": 3.0, "C26": 2.5, "C27": 3.0, "C28": 3.0,
    "C29": 2.5, "C30": 3.0, "C31": 3.0, "C32": 3.0, "C33": 3.0, "C34": 3.0, "C35": 3.0,
    "C36": 3.0, "C37": 3.0, "C38": 2.5, "C39": 3.0, "C40": 2.5, "C41": 3.0, "C42": 2.0,
    "C43": 3.0, "C44": 3.0, "C45": 3.0, "C46": 1.5, "C47": 1.5, "C48": 3.0, "C49": 3.0,
    "C50": 3.0, "C51": 1.0, "C52": 2.0, "C53": 2.0, "C54": 1.0, "C55": 2.0, "C56": 2.0,
    "C57": 2.0, "C58": 1.5, "C59": 1.5, "C60": 2.0, "C61": 2.0, "C62": 2.0, "C63": 2.0,
    "C64": 2.0, "C65": 3.0, "C66": 3.0, "C67": 3.0, "C68": 3.0, "C69": 3.0, "C70": 3.0,
    "C71": 3.0, "C72": 3.0, "C73": 3.0, "C74": 1.5, "C75": 1.5, "C76": 1.5, "C77": 1.5,
    "C78": 1.5, "C79": 5.0, "L1": 2.0, "L2": 2.0, "L4": 2.0, "R17": 4.0, "R18": 4.0,
    "R19": 4.0, "R20": 4.0, "R21": 4.0, "R22": 3.0, "R23": 4.0, "R24": 4.0, "R25": 4.0,
    "R26": 3.0, "R27": 4.0, "R30": 2.5, "R31": 3.0, "R32": 1.0, "R33": 1.0, "R34": 1.0,
    "R35": 1.0, "R38": 2.2, "R39": 3.5, "R40": 2.5, "R41": 4.0, "R42": 4.0, "R43": 5.0,
    "R44": 5.0, "R45": 5.0, "R46": 5.0,
    "C11": 2.0, "C13": 2.0, "C14": 2.0, "D2": 2.5, "D3": 2.5, "R3": 4.0, "R4": 3.0, "R5": 2.0,
    "R6": 2.0, "R7": 2.0, "R8": 2.0, "R36": 5.0, "R37": 5.0,
    "TP1": 6.0, "TP2": 6.0, "TP3": 6.0, "TP4": 6.0,
}

# The longest distance that each part of NEAR may have: the distance on the board
# of 9 November 2026 (commit 94c30a5) plus 1.0 mm, or 2.5 mm if that is more
# (mm, from the pad of the part to the nearest pad of the owner with the same
# net).  find_near() puts a part that is too far in front of the others.
# (11 November 2026, second round: D3, R20, R21, R23, R24 and R25 are best-effort parts: their
# LIMIT is the distance of the new placement plus 0.1 mm, the pad rule for the header
# bodies took their old places)
LIMIT = {
    "C1": 4.99, "C2": 4.6, "C3": 4.49, "C4": 4.4, "C5": 4.03, "C6": 3.93, "C7": 2.5, "C8":
    2.75, "C9": 2.5, "C10": 2.75, "C11": 2.68, "C12": 3.1, "C13": 4.34, "C14": 3.33, "C15":
    2.5, "C16": 2.5, "C17": 2.5, "C18": 2.5, "C19": 2.5, "C20": 2.5, "C21": 2.84, "C22":
    2.5, "C23": 2.5, "C24": 2.99, "C25": 3.03, "C26": 2.5, "C27": 3.26, "C28": 3.43, "C29":
    2.5, "C30": 4.41, "C31": 4.01, "C32": 3.67, "C33": 3.52, "C34": 3.61, "C35": 4.5, "C36":
    3.76, "C37": 4.44, "C38": 2.5, "C39": 4.27, "C40": 2.5, "C41": 3.75, "C42": 3.19, "C43":
    4.36, "C44": 4.51, "C45": 4.59, "C46": 5.6, "C47": 5.39, "C48": 3.27, "C49": 3.96,
    "C50": 3.05, "C51": 3.67, "C52": 3.78, "C53": 5.94, "C54": 3, "C55": 10.08, "C56": 7.42,
    "C57": 8.18, "C58": 11.72, "C59": 13.22, "C60": 3.46, "C61": 9.63, "C62": 6.45, "C63":
    8.02, "C64": 8.91, "C65": 4.06, "C66": 5.94, "C67": 7.25, "C68": 5.29, "C69": 6.87,
    "C70": 6.61, "C71": 6.39, "C72": 5.23, "C73": 7.34, "C74": 13.57, "C75": 13.61, "C76":
    15.03, "C77": 13.12, "C78": 17.42, "C79": 16.93, "D1": 5.18, "D2": 2.5, "D3": 2.7, "L1":
    5.69, "L2": 10.09, "L4": 4.9, "R3": 6.02, "R4": 4.76, "R5": 2.72, "R6": 2.6, "R7": 3.95,
    "R8": 3.11, "R17": 3.99, "R18": 9.81, "R19": 4.19, "R20": 9.8, "R21": 11.4, "R22":
    4.75, "R23": 10.7, "R24": 12.5, "R25": 13.0, "R26": 3.9, "R27": 6.41, "R30": 2.5,
    "R31": 3.68, "R32": 3.58, "R33": 6.31, "R34": 2.5, "R35": 3.79, "R36": 6.75, "R37":
    7.01, "R38": 3, "R39": 7.82, "R40": 3.11, "R41": 14.15, "R42": 14.43, "R43": 15.47,
    "R44": 14.26, "R45": 17.62, "R46": 16.77, "TP1": 3.0, "TP2": 10.22, "TP3": 11.73, "TP4":
    16.48
}

# mm: find_near() tries to put each of these parts within SOFT of its owner, if
# its LIMIT is longer (the bucks and the LDOs: the loops of the switching current)
SOFT = 3.5
NPASS = 6
# the parts with a long LIMIT (more than 7.5 mm, not the supply parts of the
# bucks): find_near() puts them at half of the LIMIT, not at the nearest place
LOOSE = set()      # (10 November 2026: the best-effort parts go last, to the nearest place)
# The strict parts (10 November 2026, owner decision): each one stays within its
# LIMIT of its owner.  The buck parts, the LDO capacitors, the VREG parts of
# the RP2354A, the bypass of U16, the oscillators, the flash, the isolators and
# every decoupling capacitor of U1, U2, U5 and U10-U15.
STRICT = ({"C%d" % i for i in range(1, 16)} | {"C%d" % i for i in range(16, 51)} |
          {"C51", "C52", "C53", "C54", "C55", "C56", "C57", "C58", "C59", "C60", "C61", "C62",
           "C63", "C64", "C65", "C66", "C67", "C68", "C69", "C70", "C71", "C72", "C73", "C74",
           "C75", "C76", "C77", "C78", "L1", "L2", "L4", "R32", "R33", "R34", "R35", "R38"})
# the test pads: any place on either side, no limit (placed last)
TESTPADS = {"TP1", "TP2", "TP3", "TP4"}
TP_BOTTOM = 4.0      # mm: a test pad on the bottom side costs this much more
# the parts that find_near() places first, in this order (the bypass of U16 and
# the pull-ups of the OE_N lines: the other parts of NEAR go around them)
PRE = ["C14", "C13", "R27"]
NREPAIR = 60
NSTALL = 15
SOFT_REFS = {"L1", "L2", "C52", "C53", "C55", "C56", "C57", "C58", "C59", "C60", "C61", "L4",
             "C62", "C63", "C64"}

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


SILK_MIN = 0.15           # mm: the thinnest silkscreen line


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
    # (round 3c: L4 keeps the polarity dot of its footprint)
    if fp.GetReference() != "L4" and (fp.GetReference()[:2] in ("C", "R", "FB", "L", "TP", "JP")
                                      or fp.GetReference()[0] in "CRL"):
        for item in list(fp.GraphicalItems()):
            if item.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                fp.Remove(item)
    # every stroke that stays on the silkscreen is at least SILK_MIN wide (the footprints of
    # the KiCad libraries have 0.10 and 0.12 mm lines; PCBWay: 0.153 mm for text, 0.15 mm lines)
    for item in fp.GraphicalItems():
        if item.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            if hasattr(item, "SetTextThickness"):
                if item.GetTextThickness() < MM(SILK_MIN):
                    item.SetTextThickness(MM(SILK_MIN))
            elif item.GetWidth() < MM(SILK_MIN):
                item.SetWidth(MM(SILK_MIN))


LED_DOT = 0.25            # mm: the cathode dot of an LED stays this far from a pad of another part


def led_dots(board):
    """The cathode dot of an LED (LED_0402_1005Metric: a small circle on the silkscreen,
    1.09 mm from the centre, outside the courtyard) must not lie at a pad of another
    part: beside the anode pad of the next LED it marks the wrong end.  A dot that is
    less than LED_DOT from a pad of another part on its side moves beside the cathode
    pad (pad 1), across the axis of the LED, to the first side that is free."""
    moved = []
    for fp in board.GetFootprints():
        if "LED" not in fp.GetFPID().GetUniStringLibItemName():
            continue
        side = fp.IsFlipped()
        dots = [it for it in fp.GraphicalItems()
                if it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and it.GetClass() == "PCB_SHAPE"
                and it.GetShape() == pcbnew.SHAPE_T_CIRCLE]
        pads = {pd.GetNumber(): pd.GetPosition() for pd in fp.Pads()}
        if len(dots) != 1 or "1" not in pads or "2" not in pads:
            continue
        dot = dots[0]
        others = [pd for o in board.GetFootprints() if o is not fp and o.IsFlipped() == side
                  for pd in o.Pads() if pd.IsOnCopperLayer()]

        def clear(pt):
            for pd in others:
                b = pd.GetBoundingBox()
                dx = max(b.GetLeft() - pt[0], 0, pt[0] - b.GetRight())
                dy = max(b.GetTop() - pt[1], 0, pt[1] - b.GetBottom())
                if math.hypot(dx, dy) < MM(LED_DOT):
                    return False
            return True
        c = dot.GetCenter()
        if clear((c.x, c.y)):
            continue
        k, a = pads["1"], pads["2"]
        ll = math.hypot(k.x - a.x, k.y - a.y)
        nx, ny = -(k.y - a.y) / ll, (k.x - a.x) / ll          # across the axis
        for sgn in (1, -1):
            pt = (k.x + sgn * nx * MM(0.66), k.y + sgn * ny * MM(0.66))
            if clear(pt):
                dot.Move(pcbnew.VECTOR2I(int(round(pt[0] - c.x)), int(round(pt[1] - c.y))))
                moved.append(fp.GetReference())
                break
        else:
            raise SystemExit("make_pcb: no free place for the cathode dot of %s" % fp.GetReference())
    return moved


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
    """The HDI rules of docs/pcb.md (second-order staggered, 1+1+4+1+1)."""
    board.SetCopperLayerCount(8)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(MM(THICKNESS))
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


def zone(board, netinfo, layer, net, pts, prio, min_thickness=0.1):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(netinfo[net])
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(MM(0.15))
    z.SetMinThickness(MM(min_thickness))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(MM(x), MM(y))
    board.Add(z)
    return z


# The vias of docs/pcb.md, "Fanout structure" (8 layers, second-order
# staggered HDI 1+1+4+1+1):
#   V1  laser, L1-L2 (F.Cu-In1) and L8-L7 (B.Cu-In6), in the pad, filled
#   V2  laser, L2-L3 (In1-In2) and L7-L6 (In6-In5), offset from its V1
#   V3  buried, L3-L6 (In2-In5, through the core), mechanical
#   V4  through, outside the BGAs
UVIA = (0.22, 0.10)            # land, drill
BURIED = (0.36, 0.15)
STUB = 0.089
SUPPLY = ("+1V1", "+2V5", "+3V3")
HOP_SIGNALS = ("U5",)          # BGAs whose signal balls also get a hop to L3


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


def u5_centres(fp, cx, cy, half):
    """The hop centre of each connected non-GND ball of U5: a maximum
    matching of the balls to their four diagonal centres (Kuhn), each ball
    tries the centres away from the middle of the package first."""
    balls = {}
    for pad in fp.Pads():
        n = pad.GetNetname()
        if not n or n == "GND":
            continue
        p = pad.GetPosition()
        x, y = TOMM(p.x), TOMM(p.y)
        sx = 1 if x > cx else -1
        sy = 1 if y > cy else -1
        balls[pad.GetNumber()] = [(round(x + dx * half, 3), round(y + dy * half, 3))
                                  for dx, dy in ((sx, sy), (sx, -sy), (-sx, sy), (-sx, -sy))]
    owner = {}

    def take(b, seen):
        for h in balls[b]:
            if h in seen:
                continue
            seen.add(h)
            if h not in owner or take(owner[h], seen):
                owner[h] = b
                return True
        return False
    for b in sorted(balls):
        if not take(b, set()):
            raise SystemExit("make_pcb: no free hop for U5 %s" % b)
    return {b: h for h, b in owner.items()}


BALL_CLR = 0.1                 # clearance of a ball hop on L2 and L3 (CLR_IN)
BALL_R = UVIA[0] / 2
BALL_STUB = STUB / 2


def _pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ll = dx * dx + dy * dy
    t = 0 if ll == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
    return ((p[0] - a[0] - t * dx) ** 2 + (p[1] - a[1] - t * dy) ** 2) ** 0.5


def _seg_seg(a, b, c, d):
    def ori(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if ori(a, b, c) * ori(a, b, d) < 0 and ori(c, d, a) * ori(c, d, b) < 0:
        return 0.0
    return min(_pt_seg(a, c, d), _pt_seg(b, c, d), _pt_seg(c, a, b), _pt_seg(d, a, b))


def ball_hops(board):
    """Hops for the U1 balls in BALL_HOPS (geom.py): V1 in the ball pad, a
    stub on L2 and V2 outward (+x) at 0.35 to 0.75 mm, at the first free
    site.  add_escape() and fanout_bga.py skip the escape of these balls;
    route_signals.py takes the net from the V2 on L3."""
    fp = board.FindFootprintByReference("U1")
    l2c, l2s, l3c = [], [], []     # L2 circles (x, y, r, net), L2 segments, L3 circles
    for t in board.GetTracks():
        net = t.GetNetname()
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            c = (TOMM(p.x), TOMM(p.y), TOMM(t.GetWidth(pcbnew.F_Cu)) / 2, net)
            if t.IsOnLayer(pcbnew.In1_Cu):
                l2c.append(c)
            if t.IsOnLayer(pcbnew.In2_Cu):
                l3c.append(c)
        elif t.GetLayer() == pcbnew.In1_Cu:
            a, b = t.GetStart(), t.GetEnd()
            l2s.append(((TOMM(a.x), TOMM(a.y)), (TOMM(b.x), TOMM(b.y)), TOMM(t.GetWidth()) / 2, net))
    # the L2 escapes of U1 that stay (the raw file: fanout() runs before the
    # hash of the board exists; make_pcb.py checks the hash when it adds the
    # escape)
    path = os.path.join(HERE, "escape", "u1.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for e in json.load(f)["escape"]:
                if e["ball"] in BALL_HOPS:
                    continue
                if e["layer"] == "I1":
                    pts = e["path"]
                    for a, b in zip(pts, pts[1:]):
                        l2s.append((tuple(a), tuple(b), 0.0445, e["net"]))
                    for q in (pts[0], pts[-1]):
                        l2c.append((q[0], q[1], BALL_R, e["net"]))
    balls = []
    for pad in fp.Pads():
        n = pad.GetNetname()
        num = pad.GetNumber()
        if not n or n == "GND" or n in SUPPLY:
            continue
        if num in BALL_HOPS:
            balls.append((num, pad))
    balls.sort(key=lambda b: (b[0][0], int(b[0][1:])))
    done = []
    for num, pad in balls:
        net = pad.GetNetname()
        p = pad.GetPosition()
        x, y = TOMM(p.x), TOMM(p.y)
        v1 = (x, y)
        cands = []
        for r in [0.35 + 0.05 * k for k in range(9)]:
            for ang in range(0, 91, 15):
                for s in ((1, -1) if ang else (1,)):
                    a = math.radians(ang * s)
                    cands.append((round(r, 2), ang, (round(x + r * math.cos(a), 3), round(y + r * math.sin(a), 3))))
        cands.sort(key=lambda c: (c[0], c[1]))
        pick = None
        for r, ang, v2 in cands:
            ok = True
            for cx, cy, cr, cn in l2c:
                if cn == net:
                    continue
                if math.hypot(cx - v2[0], cy - v2[1]) < cr + BALL_R + BALL_CLR or \
                        _pt_seg((cx, cy), v1, v2) < cr + BALL_STUB + BALL_CLR - 0.01:
                    ok = False
                    break
            if not ok:
                continue
            for a, b, hw, sn in l2s:
                if sn == net:
                    continue
                if _pt_seg(v2, a, b) < hw + BALL_R + BALL_CLR or \
                        _seg_seg(v1, v2, a, b) < hw + BALL_STUB + BALL_CLR - 0.01:
                    ok = False
                    break
            if not ok:
                continue
            for cx, cy, cr, cn in l3c:
                if cn != net and math.hypot(cx - v2[0], cy - v2[1]) < cr + BALL_R + BALL_CLR:
                    ok = False
                    break
            if not ok:
                continue
            if any(math.hypot(o[0] - v2[0], o[1] - v2[1]) < 0.5 for o in done):
                continue
            pick = v2
            break
        if pick is None:
            raise SystemExit("make_pcb: no ball hop site for U1 %s" % num)
        done.append(pick)
        print("make_pcb: ball hop U1 %s %s V2 (%.3f, %.3f) d=%.2f" % (
            num, net, pick[0], pick[1], math.hypot(pick[0] - x, pick[1] - y)))
        add_hop(board, pad.GetNet(), v1, pick, False)
        # later balls see this hop
        l2c += [(x, y, BALL_R, net), (pick[0], pick[1], BALL_R, net)]
        l2s.append((v1, pick, BALL_STUB, net))
        l3c.append((pick[0], pick[1], BALL_R, net))
    return [h for h in done]


def fanout(board):
    """The deterministic part of the fanout.

    BGA balls (U1, 0.5 mm; U5, the SRAM, 0.75 mm): a GND ball gets V1 in its
    pad onto the L2 GND plane.  A supply ball gets V1 in its pad, a stub on L2
    to the centre of four balls, and V2 there onto L3.  On U1 the +1V1 balls
    hop toward the centre of the package (the +1V1 area of L3 covers the
    core), the other supply balls hop outward.  The signal balls of U5
    (HOP_SIGNALS) also get a hop: the router takes them from L3.  The 6 x 8
    array of U5 has a hop for 35 of its 37 connected balls, so the centres
    come from a matching (each ball one of its four diagonal centres, the
    outward ones first).  The signal balls of U1 have their escape
    (escape_bga.py).

    Other parts: each GND or GND_USB pad gets V1 in the pad onto the GND
    plane next to its side (L2 or L7); an exposed pad gets a grid of V1.

    Returns the L2-L3 hop points of U1: of its +1V1 balls (for the L3
    area), and of its other supply balls (which must stay outside it)."""
    core, other = [], []
    for ref in ("U1", "U5"):
        fp = board.FindFootprintByReference(ref)
        c = fp.GetPosition()
        cx, cy = TOMM(c.x), TOMM(c.y)
        half = 0.25 if ref == "U1" else 0.375
        taken = set()
        supply = lambda n: n in SUPPLY
        if ref == "U5":
            centre = u5_centres(fp, cx, cy, half)
        # the supply balls first: they get the preferred centres
        for pad in sorted(fp.Pads(), key=lambda pd: not supply(pd.GetNetname())):
            n = pad.GetNetname()
            if not n:
                continue
            p = pad.GetPosition()
            x, y = TOMM(p.x), TOMM(p.y)
            if n == "GND":
                add_via(board, pad.GetNet(), x, y, pcbnew.F_Cu, pcbnew.In1_Cu)
                continue
            if not supply(n) and ref not in HOP_SIGNALS:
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
                h = centre[pad.GetNumber()]
            else:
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
    ball_hops(board)
    done = set()          # two pads at one point (J1) get one via

    def pad_via(net, x, y, layers):
        k = (round(x, 3), round(y, 3), layers)
        if k not in done:
            done.add(k)
            add_via(board, net, x, y, *layers)

    for fp in board.GetFootprints():
        if fp.GetReference() in ("U1", "U5"):
            continue
        top = not fp.IsFlipped()
        layers = (pcbnew.F_Cu, pcbnew.In1_Cu) if top else (pcbnew.B_Cu, pcbnew.In6_Cu)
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
                        pad_via(pad.GetNet(), vx, vy, layers)
            elif fp.GetReference() == "JP2":
                # two V1 in each pad of JP2 (it carries the return current of the USB
                # side); the V1 of the pad 2 are 0.15 mm off the centre, inside the GND
                # plane (JP2_VIA)
                p = pad.GetPosition()
                ox, oy = JP2_VIA[pad.GetNumber()]
                for dx in JP2_VIAS:
                    pad_via(pad.GetNet(), TOMM(p.x) + ox + dx, TOMM(p.y) + oy, layers)
            else:
                p = pad.GetPosition()
                pad_via(pad.GetNet(), TOMM(p.x), TOMM(p.y), layers)
    return core, other


def stitch_gnd(board):
    """GND vias (V4, through) along the two long board edges, at the x of
    the gaps between the socket pins.  They join the GND planes of L2 and
    L7.  They are at the outer edge of the overhang strips: the gaps
    between the pins are for the tracks into the strips."""
    p1 = board.FindFootprintByReference("P1")
    gnd = board.GetNetsByName()["GND"]
    rows = collections.defaultdict(list)
    for pad in p1.Pads():
        rows[round(TOMM(pad.GetPosition().y), 2)].append(TOMM(pad.GetPosition().x))
    n = 0
    for y, xs in sorted(rows.items()):
        xs.sort()
        y = EDGE + BURIED[0] / 2 + 0.05 if y < CY else BH - EDGE - BURIED[0] / 2 - 0.15
        for a, b in zip(xs, xs[1:]):
            if (a + b) / 2 < USB_X + ISO + 1.0:
                continue      # the GND strip beside the USB area is too narrow
            add_via(board, gnd, round((a + b) / 2, 4), y, pcbnew.F_Cu, pcbnew.B_Cu,
                    kind=pcbnew.VIATYPE_THROUGH, size=BURIED)
            n += 1
    return n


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


# The stack-up that docs/pcb.md asks PCBWay for ("Order remarks for PCBWay"):
# 8 layers, 1.2 mm, second-order staggered HDI 1+1+4+1+1, ENIG.  The values
# are a request, not the PCBWay specification.  pcbnew has no Python API for
# the stack-up, so the (stackup) block is put in the board file after the save.
_CU_OUT, _CU_IN, _MASK = 0.035, 0.018, 0.020
_STACK = [   # (name, kind, thickness in mm)
    ("F.Cu", "cu", _CU_OUT), ("d1", "prepreg", 0.075), ("In1.Cu", "cu", _CU_IN),
    ("d2", "prepreg", 0.116), ("In2.Cu", "cu", _CU_IN), ("d3", "core", 0.2),
    ("In3.Cu", "cu", _CU_IN), ("d4", "prepreg", 0.2), ("In4.Cu", "cu", _CU_IN),
    ("d5", "core", 0.2), ("In5.Cu", "cu", _CU_IN), ("d6", "prepreg", 0.116),
    ("In6.Cu", "cu", _CU_IN), ("d7", "prepreg", 0.075), ("B.Cu", "cu", _CU_OUT)]


def stackup_text():
    def block(name, kind, **kv):
        lines = ['\t\t\t(layer "%s"' % name, '\t\t\t\t(type "%s")' % kind]
        for k, v in kv.items():
            lines.append('\t\t\t\t(%s %s)' % (k, v))
        lines.append("\t\t\t)")
        return lines

    mask = dict(thickness="%g" % _MASK, material='"Solder Mask"', epsilon_r="3.3", loss_tangent="0")
    t = ["\t\t(stackup"]
    t += block("F.SilkS", "Top Silk Screen") + block("F.Paste", "Top Solder Paste")
    t += block("F.Mask", "Top Solder Mask", **mask)
    n = 0
    for name, kind, th in _STACK:
        if kind == "cu":
            t += block(name, "copper", thickness="%g" % th)
        else:
            n += 1
            t += block("dielectric %d" % n, kind, thickness="%g" % th, material='"FR4"',
                       epsilon_r="4.4", loss_tangent="0.02")
    t += block("B.Mask", "Bottom Solder Mask", **mask)
    t += block("B.Paste", "Bottom Solder Paste") + block("B.SilkS", "Bottom Silk Screen")
    t += ['\t\t\t(copper_finish "ENIG")', "\t\t\t(dielectric_constraints no)", "\t\t)"]
    total = sum(th for _, _, th in _STACK) + 2 * _MASK
    assert abs(total - THICKNESS) < 1e-9, total
    return "\n".join(t) + "\n"


def save(board, path):
    """Save the board with the stack-up in its setup."""
    board.Save(path)
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if "(stackup" not in text:
        nl = "\r\n" if "\r\n" in text else "\n"
        key = "\t(setup" + nl
        assert key in text
        text = text.replace(key, key + stackup_text().replace("\n", nl), 1)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)


VERSION = "V0"         # the board version on the silkscreen; change it for each new order
REPO_URL = "github.com/avwohl/z80replacement"
TEXT_H = 1.0           # mm: silkscreen text height (PCBWay: 0.8 mm minimum, 1.0 mm advised)
TEXT_W = 0.16          # mm: silkscreen line width (PCBWay: 0.153 mm minimum)
# The two free strips of the top side, outside the socket pin rows (the
# rows are at y 5.05 and 20.29): y 0.5 to 3.4 and y 21.4 to 24.4, x 0.5 to
# 51.9.  Each line: (text, x, y of the text centre line, justification).
BOARD_TEXT = [
    (REPO_URL, 1.0, 1.95, "left"),
    ("Z80R " + VERSION, 51.4, 1.95, "right"),
    ("CERN-OHL-S-2.0", 1.0, 22.9, "left"),
    ("(C) 2026 Aaron Wohl", 51.4, 22.9, "right"),
]


def board_text(board):
    """The repository URL, the board version and the licence on the top
    silkscreen.  The text is not in build/base.json, thus a change of the
    text does not make the escape, power or signal data old."""
    al = {"left": pcbnew.GR_TEXT_H_ALIGN_LEFT, "right": pcbnew.GR_TEXT_H_ALIGN_RIGHT}
    edge = board.GetBoardEdgesBoundingBox()
    ox, oy = TOMM(edge.GetX()) + 0.05, TOMM(edge.GetY()) + 0.05   # the centre line of Edge.Cuts
    boxes = []
    for s, x, y, just in BOARD_TEXT:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(MM(TEXT_H), MM(TEXT_H)))
        t.SetTextThickness(MM(TEXT_W))
        t.SetHorizJustify(al[just])
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetPosition(pcbnew.VECTOR2I(MM(ox + x), MM(oy + y)))
        board.Add(t)
        r = t.GetBoundingBox()
        boxes.append((s, TOMM(r.GetLeft()) - ox, TOMM(r.GetRight()) - ox,
                      TOMM(r.GetTop()) - oy, TOMM(r.GetBottom()) - oy))
    for s, l, r, t, b in boxes:
        assert 0.5 <= l and r <= 51.9 and (0.5 <= t and b <= 3.4 or 21.4 <= t and b <= 24.4), \
            "board text %r is outside its free strip: x %.2f-%.2f y %.2f-%.2f" % (s, l, r, t, b)
    for i, a in enumerate(boxes):
        for c in boxes[i + 1:]:
            assert a[2] + 0.5 <= c[1] or c[2] + 0.5 <= a[1] or a[4] <= c[3] or c[4] <= a[3], \
                "board texts %r and %r overlap" % (a[0], c[0])
    return boxes


ISLAND_MIN = 30.0      # mm2: a piece of the +3V3 fill of L6 below this area is removed


def fill_zones(board):
    """Fill the zones.  KiCad keeps a piece of the +3V3 fill of L6 that has a
    via of the net in it, however small (the routing cuts the fill in
    pieces).  Such an island is a manufacturing risk and has no use: the
    vias have other layers.  The pieces below ISLAND_MIN are deleted from
    the stored fill; the connectivity does not change (the DRC checks it)."""
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    for z in board.Zones():
        if z.GetLayer() != pcbnew.In5_Cu or z.GetNetname() != "+3V3":
            continue
        ps = z.GetFilledPolysList(pcbnew.In5_Cu)
        small = []
        for i in range(ps.OutlineCount()):
            a = ps.Outline(i).Area()
            for h in range(ps.HoleCount(i)):
                a -= abs(ps.Hole(i, h).Area())
            if abs(a) / 1e12 < ISLAND_MIN:
                small.append(i)
        for i in reversed(small):
            ps.DeletePolygon(i)


def planes(board, netinfo, core=(), other=()):
    """L2 (In1.Cu) and L7 (In6.Cu): GND and GND_USB.  L3 (In2.Cu): the
    +1V1 area over the core of the FPGA, around the L2-L3 hops of its +1V1
    balls (core); the rest of L3 is for the routing.  L6 (In5.Cu): the
    +3V3_USB plane on the USB side; the rest of L6 is for the routing, and
    a +3V3 zone with a low priority fills the free area after the routing.
    L4 and L5 (In3.Cu, In4.Cu) are signal layers with no zone.  The rails
    get their tracks from power_route.py."""
    ylo, yhi = USB_YLO, USB_YHI               # geom.py: the Z80-side channels at the edges
    usb = [(0, ylo), (USB_X, ylo), (USB_X, yhi), (0, yhi)]
    e = ISO
    z80 = [(0, 0), (BW, 0), (BW, BH), (0, BH), (0, yhi + e), (USB_X + e, yhi + e),
           (USB_X + e, ylo - e), (0, ylo - e)]
    # the jumper JP2 (top side, x 0.5 to 1.5) is JP2_DY farther in: its GND pad needs the
    # GND plane under its V1, its GND_USB pad the GND_USB plane.  The notch is JP2_NOTCH deep.
    d = JP2_NOTCH
    usb_n = [(0, ylo + d), (JP2_X, ylo + d), (JP2_X, ylo)] + usb[1:]
    z80_n = z80[:-2] + [(USB_X + e, ylo - e), (JP2_X - JP2_GND_STEP, ylo - e), (JP2_X - JP2_GND_STEP, ylo - e + d),
                        (0, ylo - e + d)]
    for layer, gnd, usbnet in ((pcbnew.In1_Cu, "GND", "GND_USB"),
                               (pcbnew.In6_Cu, "GND", "GND_USB"),
                               (pcbnew.In5_Cu, "+3V3", "+3V3_USB")):
        up, zp = (usb, z80) if layer == pcbnew.In5_Cu else (usb_n, z80_n)
        zone(board, netinfo, layer, usbnet, up, 1)
        # the +3V3 zone of L6: a wide minimum width, so that the fill has no
        # neck below 0.3 mm (the fill of 0.1 mm made a neck of 0.10 mm)
        # (10 November 2026: 0.12 mm for the GND planes: the fill of 0.1 mm made one
        # copper connection of 0.066 mm in the GND zone of L2 after the new placement)
        zone(board, netinfo, layer, gnd, zp, 0, 0.3 if gnd == "+3V3" else 0.12)
    if core:
        zone(board, netinfo, pcbnew.In2_Cu, "+1V1", core_area(core, other), 2)
    fill_zones(board)


# The BGAs with an escape from escape_bga.py.  The signal balls of U5 (the
# SRAM) have hops to L3 (fanout(), HOP_SIGNALS).
ESCAPE = ("U1",)
LAYER = {"F": pcbnew.F_Cu, "I1": pcbnew.In1_Cu, "I2": pcbnew.In2_Cu, "I3": pcbnew.In3_Cu,
         "I4": pcbnew.In4_Cu, "I5": pcbnew.In5_Cu, "I6": pcbnew.In6_Cu, "B": pcbnew.B_Cu}


def base_hash(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def load_data(path, base):
    """The data file of escape_bga.py, power_route.py or route_signals.py,
    if it was made from this board (the hash of build/base.json); else None."""
    if not os.path.exists(path):
        print("make_pcb: %s is missing" % os.path.relpath(path, HERE))
        return None
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if d.get("base") != base:
        print("make_pcb: %s is not from this board (build/base.json changed); run %s again"
              % (os.path.relpath(path, HERE), d.get("by", "its script")))
        return None
    return d


def add_escape(board, d):
    """The escape of a BGA (escape_bga.py): 0.089 mm tracks on L1 or L2; an L2
    escape has V1 at its start (in the ball pad) and at its end."""
    nets = board.GetNetsByName()
    nt = nv = 0
    for e in d["escape"]:
        if e.get("ball") in BALL_HOPS:
            continue                # a hop in the ball pad instead (ball_hops)
        net = nets[e["net"]]
        pts = e["path"]
        # merge the collinear lattice steps
        segs = []
        for a, b in zip(pts, pts[1:]):
            dv = (round(b[0] - a[0], 4), round(b[1] - a[1], 4))
            if segs and segs[-1][2] == dv:
                segs[-1][1] = b
            else:
                segs.append([a, b, dv])
        for a, b, _ in segs:
            add_track(board, net, a, b, LAYER[e["layer"]], w=0.089)
            nt += 1
        if e["layer"] == "I1":
            for x, y in (pts[0], pts[-1]):
                add_via(board, net, x, y, pcbnew.F_Cu, pcbnew.In1_Cu)
                nv += 1
    return nt, nv


def add_power(board, d):
    """The supply copper (power_route.py): the hops of the pads (V1, a stub
    on L2 or L7, V2) and the rail tracks on L3 and L6 with V3."""
    nets = board.GetNetsByName()
    for h in d["hops"]:
        add_hop(board, nets[h["net"]], h["pad"], h["hop"], h["bot"], h.get("w", STUB))
    nt = nv = 0
    for n, items in sorted(d["rails"].items()):
        for it in items:
            if it["layer"] == "V3":
                add_via(board, nets[n], it["a"][0], it["a"][1], pcbnew.In2_Cu, pcbnew.In5_Cu,
                        kind=pcbnew.VIATYPE_BURIED, size=BURIED)
                nv += 1
            else:
                add_track(board, nets[n], it["a"], it["b"], LAYER[it["layer"]], w=it["w"])
                nt += 1
    return len(d["hops"]), nt, nv


def add_hop(board, net, v1, v2, bot, w=STUB):
    """A hop: V1 at v1 (L1-L2 or L8-L7), a stub on L2 (L7) and V2 at v2
    (L2-L3 or L7-L6).  w is the width of the stub."""
    if bot:
        a, stub, b = (pcbnew.B_Cu, pcbnew.In6_Cu), pcbnew.In6_Cu, (pcbnew.In6_Cu, pcbnew.In5_Cu)
    else:
        a, stub, b = (pcbnew.F_Cu, pcbnew.In1_Cu), pcbnew.In1_Cu, (pcbnew.In1_Cu, pcbnew.In2_Cu)
    add_via(board, net, v1[0], v1[1], *a)
    add_track(board, net, v1, v2, stub, w=w)
    add_via(board, net, v2[0], v2[1], *b)


CORE = ("I2", "I3", "I4", "I5")    # the layers of a V3 (L3-L6)
STACK = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu,
         pcbnew.In5_Cu, pcbnew.In6_Cu, pcbnew.B_Cu]


def seg_dist(p, a, b):
    """The distance of the point p to the segment a-b (any unit)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ll = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll)) if ll else 0.0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def via_bridges(v, p, tracks, pads):
    """A via that only one layer uses is removed.  The tracks that end in its
    land on that layer were joined by the land.  Return (net, layer, track,
    end, centre) for each track end that needs a short track to the centre of
    the via, so that the tracks stay joined.  Nothing if fewer than two items
    use the land, or for an end that lies in a pad."""
    out = []
    rad = v.GetWidth(v.TopLayer()) / 2 + 1000
    centre = pcbnew.VECTOR2I(int(p[0]), int(p[1]))
    lo, hi = sorted((STACK.index(v.TopLayer()), STACK.index(v.BottomLayer())))
    for L in STACK[lo:hi + 1]:
        near = [(t, e) for t in tracks if t.GetNetname() == v.GetNetname() and t.GetLayer() == L
                for e in (t.GetStart(), t.GetEnd()) if math.hypot(e.x - p[0], e.y - p[1]) <= rad]
        if len(near) + sum(1 for pad in pads if pad.IsOnLayer(L) and pad.HitTest(centre)) < 2:
            continue
        for t, e in near:
            if math.hypot(e.x - p[0], e.y - p[1]) > 1000 and \
                    not any(pad.IsOnLayer(L) and pad.HitTest(e) for pad in pads):
                out.append((v.GetNetname(), L, t, (e.x, e.y), p))
    return out


def trim_point(t, good, loose, others, vias):
    """The track t has a loose end and a good end.  Return the point (nm) on
    t, nearest to the loose end, where another track of the net on the same
    layer, or a via of the net, touches its side, or None.  The track then
    ends there."""
    ax, ay, bx, by = good.x, good.y, loose.x, loose.y
    dx, dy = bx - ax, by - ay
    ll = dx * dx + dy * dy
    best = None
    cands = []
    for o in others:
        if o is not t and o.GetLayer() == t.GetLayer():
            cands += [o.GetStart(), o.GetEnd()]
    for o in vias:
        lo, hi = sorted((STACK.index(o.TopLayer()), STACK.index(o.BottomLayer())))
        if t.GetLayer() in STACK[lo:hi + 1]:
            cands.append(o.GetPosition())
    for q in cands:
        u = ((q.x - ax) * dx + (q.y - ay) * dy) / ll if ll else 0.0
        if not 0.0 < u < 1.0:
            continue
        if seg_dist((q.x, q.y), (ax, ay), (bx, by)) > t.GetWidth() / 2:
            continue
        if best is None or u > best:
            best = u
    if best is None:
        return None
    return int(round(ax + best * dx)), int(round(ay + best * dy))


def prune_dangling(board, netnames):
    """Remove the copper of the signal nets that leads nowhere: the fan-out
    vias and stubs that the router did not use.  A track is removed when an
    end touches no other copper of its net on its layer; a via is removed when
    fewer than two of its layers have other copper of the net.  Repeats until
    nothing changes.  Returns the number of tracks and vias removed."""
    tol = 1000                                   # nm
    pads = collections.defaultdict(list)
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() in netnames:
                pads[pad.GetNetname()].append(pad)
    nt = nv = 0
    while True:
        tracks, vias = [], []
        for t in board.GetTracks():
            if t.GetNetname() not in netnames:
                continue
            if t.Type() == pcbnew.PCB_VIA_T:
                vias.append(t)
            else:
                tracks.append(t)
        bynet_t, bynet_v = collections.defaultdict(list), collections.defaultdict(list)
        for t in tracks:
            bynet_t[t.GetNetname()].append(t)
        for v in vias:
            bynet_v[v.GetNetname()].append(v)

        def touched(net, layer, p, skip, rad=0):
            """Other copper of the net on the layer at the point p (nm); rad
            is the land radius when p is a via: a track end inside the land
            is a connection."""
            for o in bynet_t[net]:
                if o is skip or o.GetLayer() != layer:
                    continue
                a, b = (o.GetStart().x, o.GetStart().y), (o.GetEnd().x, o.GetEnd().y)
                if seg_dist(p, a, b) <= o.GetWidth() / 2 + tol:
                    return True
                if rad and min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in (a, b)) <= rad + tol:
                    return True
            for o in bynet_v[net]:
                if o is skip:
                    continue
                lo, hi = sorted((STACK.index(o.TopLayer()), STACK.index(o.BottomLayer())))
                if STACK[lo:hi + 1].count(layer) and \
                        math.hypot(p[0] - o.GetPosition().x, p[1] - o.GetPosition().y) <= o.GetWidth(o.TopLayer()) / 2 + tol:
                    return True
            for pad in pads[net]:
                if pad.IsOnLayer(layer) and pad.HitTest(pcbnew.VECTOR2I(int(p[0]), int(p[1]))):
                    return True
            return False

        drop = []
        bridge = []
        trimmed = 0
        for t in tracks:
            ends = [t.GetStart(), t.GetEnd()]
            loose = [not touched(t.GetNetname(), t.GetLayer(), (e.x, e.y), t) for e in ends]
            if not any(loose):
                continue
            # one loose end: cut the track back to the last item that touches
            # its side (a track that starts on the side of this track)
            cut = trim_point(t, ends[0] if loose[1] else ends[1], ends[1] if loose[1] else ends[0],
                             bynet_t[t.GetNetname()], bynet_v[t.GetNetname()]) if not all(loose) else None
            if cut is None:
                drop.append(t)
            else:
                (t.SetEnd if loose[1] else t.SetStart)(pcbnew.VECTOR2I(*cut))
                trimmed += 1
        for v in vias:
            lo, hi = sorted((STACK.index(v.TopLayer()), STACK.index(v.BottomLayer())))
            p = (v.GetPosition().x, v.GetPosition().y)
            used = sum(1 for L in STACK[lo:hi + 1]
                       if touched(v.GetNetname(), L, p, v, v.GetWidth(v.TopLayer()) / 2))
            if used < 2:
                drop.append(v)
                if used == 1:
                    bridge += via_bridges(v, p, tracks, pads[v.GetNetname()])
        if not drop and not trimmed:
            return nt, nv
        dropped = set(id(it) for it in drop)
        for net, layer, t, e, p in bridge:
            if id(t) not in dropped:
                add_track(board, board.GetNetsByName()[net], (TOMM(e[0]), TOMM(e[1])), (TOMM(p[0]), TOMM(p[1])),
                          layer, w=TOMM(t.GetWidth()))
        for it in drop:
            if it.Type() == pcbnew.PCB_VIA_T:
                nv += 1
            else:
                nt += 1
            board.Remove(it)


def add_signals(board, d):
    """The signal tracks, vias and hops of route_signals.py.  A via
    between two core layers is a V3 (buried L3-L6), each other via is a V4
    (through)."""
    nets = board.GetNetsByName()
    for tr in d["tracks"]:
        add_track(board, nets[tr["net"]], tr["a"], tr["b"], LAYER[tr["layer"]], w=tr["w"])
    for v in d["vias"]:
        if v["top"] in CORE and v["bot"] in CORE:
            add_via(board, nets[v["net"]], v["x"], v["y"], pcbnew.In2_Cu, pcbnew.In5_Cu,
                    kind=pcbnew.VIATYPE_BURIED, size=BURIED)
        else:
            add_via(board, nets[v["net"]], v["x"], v["y"], pcbnew.F_Cu, pcbnew.B_Cu,
                    kind=pcbnew.VIATYPE_THROUGH, size=BURIED)
    for h in d["hops"]:
        add_hop(board, nets[h["net"]], h["v1"], h["v2"], h["side"] == "B")
    # the fan-out copper that the router did not use
    names = {x["net"] for k in ("tracks", "vias", "hops") for x in d[k]}
    nt, nv = prune_dangling(board, names)
    print("make_pcb: removed %d dangling tracks and %d vias of the signal nets" % (nt, nv))
    return len(d["tracks"]), len(d["vias"]), len(d["hops"])


def main():
    with open(os.path.join(SCH, "model.json")) as f:
        model = json.load(f)
    with open(os.path.join(SCH, "parts.json")) as f:
        parts = json.load(f)
    byref = {p["ref"]: p for p in parts}
    missing = [r for r in list(PLACE) + list(HINT) + [f for f in FIX if f != "R47"] if r not in byref]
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
            fpl = load_fp(p["footprint"])
            if ref == "JP2":
                # JP2 (the jumper between GND_USB and GND, top side) is 0.3 mm from the pad
                # of socket pin 40 and its pad 1 (y 7.0 to 7.6) is under the courtyard of J1
                # (from y 7.30; the pad of J1 is at 7.85).  JP2 has no courtyard: its
                # place is the box of its pads.
                for item in list(fpl.GraphicalItems()):
                    if item.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                        fpl.Remove(item)
            add(fpl, ref, p["value"], x, y, rot, bot, centre=True)
        else:
            loose.append(p)

    # the space beside U1 on the top side is for the fan-out of its escape
    # (route_signals.py): no small part there
    u1 = board.FindFootprintByReference("U1")
    bx = [TOMM(p.GetPosition().x) for p in u1.Pads()]
    by = [TOMM(p.GetPosition().y) for p in u1.Pads()]
    # (the fan-out of the escape reaches 1.5 mm west of the balls: x0)
    x0, x1, y0, y1 = min(bx) - 1.7, max(bx) + 1.0, min(by), max(by)
    u5 = board.FindFootprintByReference("U5")
    u5x0 = min(TOMM(p.GetPosition().x) for p in u5.Pads()) - 0.3
    # west: the 2 mm of the escape border and the fan-out ring (a capacitor
    # there had no site for its supply hop)
    placed["top"] += [(x0, 0, x1, y0), (x0, y1, x1, BH), (max(bx), 0, u5x0, BH),
                      (min(bx) - 2.6, y0, min(bx), y1)]
    # the supply hops of the +3V3 balls M5 and N5 (between the balls, at
    # (27.60, 10.17) and (27.10, 10.17), power_route.py): no part on the bottom
    # side over them and west of them (a 0201 over them, or the +2V5 capacitor
    # C30 beside them, left the two hops with no route: the +2V5 tracks that
    # come first wall them in)
    placed["bot"] += [(25.9, 9.6, 27.95, 10.60)]

    # 2. the other parts, near their owner
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    strip = (CY - ROW + PIN_PAD / 2 + 0.15, CY + ROW - PIN_PAD / 2 - 0.15)
    turn = {}                  # (owner, net) -> the count of parts that aimed at it
    hint_order = list(HINT)
    # the parts with a hint first, then the larger parts (an 0201 fits into a
    # gap that a larger part cannot use), the decoupling of the BGAs and the
    # QFN first in each size
    # (the parts of NEAR after the HINT parts, the nearest radius first, the
    # larger part first)
    loose.sort(key=lambda p: (hint_order.index(p["ref"]) if p["ref"] in HINT else 99,
                              (NEAR[p["ref"]], "0201" in p["footprint"]) if p["ref"] in NEAR
                              else (99, 0),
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
        # a part of the USB side stays in the USB area (geom.py)
        ys = (max(strip[0], USB_YLO), min(strip[1], USB_YHI)) if usb else strip
        ty = min(max(target[1], ys[0]), ys[1])
        best = None
        for bottom in ((False,) if ref in TOP_ONLY else (oside, not oside)):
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
                # the pads of a bottom part stay out of the body strips of the header
                pt = min(TOMM(pd.GetBoundingBox().GetTop()) for pd in probe.Pads())
                pb = max(TOMM(pd.GetBoundingBox().GetBottom()) for pd in probe.Pads())
                if bottom:
                    b0 = (-b0[2], b0[1], -b0[0], b0[3])
                for k in range(0, int(55 / step)):
                    found = None
                    for i in range(-k, k + 1):
                        for j in (-k, k) if abs(i) != k else range(-k, k + 1):
                            x, y = tx + i * step, ty + j * step
                            bb = (b0[0] + x, b0[1] + y, b0[2] + x, b0[3] + y)
                            if bb[0] < xlo or bb[2] > xhi or bb[1] < ys[0] or bb[3] > ys[1]:
                                continue
                            if bottom and (y + pt < HDR_LO - 1e-6 or y + pb > HDR_HI + 1e-6):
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

    probes = {}
    fields = {}
    FS = 0.05
    FNX, FNY = int(BW / FS) + 1, int(BH / FS) + 1

    def probe(ident, rot, bottom):
        """The courtyard box and the pad offsets of a footprint with its origin
        at (0, 0), for a rotation and a side: ((box), [(pad number, dx, dy)])."""
        key = (ident, rot, bottom)
        if key not in probes:
            fp = load_fp(ident)
            scratch = pcbnew.BOARD()
            scratch.Add(fp)
            fp.SetPosition(pcbnew.VECTOR2I(0, 0))
            fp.SetOrientationDegrees(rot)
            if bottom:
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            b = bbox(fp, pcbnew.B_CrtYd if bottom else pcbnew.F_CrtYd)
            pads = [(pd.GetNumber(), TOMM(pd.GetPosition().x), TOMM(pd.GetPosition().y))
                    for pd in fp.Pads()]
            # the y range of the pad copper (the body strips of the header)
            pext = (min(TOMM(pd.GetBoundingBox().GetTop()) for pd in fp.Pads()),
                    max(TOMM(pd.GetBoundingBox().GetBottom()) for pd in fp.Pads()))
            probes[key] = (b, pads, scratch, pext)
        return probes[key][:2]

    def find_near(p, pl, step=0.1, jit=0.0):
        """The best place (cost, x, y, rot, bottom, distance) for a part of NEAR, or
        None, with pl the boxes of the parts that are in place.
        The cost is the longest of the distances of the pads of the part to the
        nearest pad of the owner with the same net (the distance that
        counts for a bypass capacitor); the other side of the board from the
        owner costs 0.3 mm more."""
        ref = p["ref"]
        nets = [n for n in model[ref].values() if n]
        usb = usb_side(nets)
        owner = board.FindFootprintByReference(p["owner"])
        opads = collections.defaultdict(list)
        for pd in owner.Pads():
            if pd.GetNetname():
                opads[pd.GetNetname()].append((TOMM(pd.GetPosition().x), TOMM(pd.GetPosition().y)))
        opads = {n: np.array(v) for n, v in opads.items()}

        def field(oref, n):
            """The distance from each point of a grid of FS mm to the nearest pad of the net n."""
            if (oref, n) not in fields:
                q = opads[n]
                gxx, gyy = np.meshgrid(np.arange(FNX) * FS, np.arange(FNY) * FS)
                f = np.full(gxx.shape, 1e3)
                for qx, qy in q:
                    f = np.minimum(f, np.hypot(gxx - qx, gyy - qy))
                fields[(oref, n)] = f
            return fields[(oref, n)]
        ys = (max(strip[0], USB_YLO), min(strip[1], USB_YHI)) if usb else strip
        oside = owner.IsFlipped()
        if p["owner"] == "U1":
            oside = True
        best = None
        cands = [(b, ys, True) for b in ((False,) if ref in TOP_ONLY else (False, True))]
        if ref in TESTPADS and not usb:     # a USB net stays in the USB area (its domain in route_signals.py)
            # a test pad may also lie in the overhang beside the socket pins: on the
            # top side up to the pads of the socket, on the bottom side up to the
            # body strip of the header (docs/pcb.md, "Placement of the support parts")
            lo = CY - ROW
            hi = CY + ROW
            cands += [(False, (0.6, lo - PIN_PAD / 2 - 0.3), False), (True, (0.6, lo - 1.6), False),
                      (False, (hi + PIN_PAD / 2 + 0.3, BH - 0.6), False), (True, (hi + 1.6, BH - 0.6), False)]
        for bottom, ys, inner in cands:
            side = "bot" if bottom else "top"
            xlo, xhi = ((EDGE, BOUNDARY[bottom] - GAP) if usb else
                        (BOUNDARY[bottom] + GAP, BW - EDGE))
            boxes = np.array(pl[side]).reshape(-1, 4)
            for rot in (0, 90, 180, 270):
                b0, pads = probe(p["footprint"], rot, bottom)
                if b0[2] - b0[0] > xhi - xlo or b0[3] - b0[1] > ys[1] - ys[0]:
                    continue
                xs = np.arange(math.ceil((xlo - b0[0]) / step), math.floor((xhi - b0[2]) / step) + 1) * step
                yv = np.arange(math.ceil((ys[0] - b0[1]) / step), math.floor((ys[1] - b0[3]) / step) + 1) * step
                if bottom and inner:
                    # the rows next to the body strips of the header (the grid of the
                    # step would lose up to one step there)
                    pe = probes[(p["footprint"], rot, bottom)][3]
                    yv = np.unique(np.concatenate([yv, [HDR_LO - pe[0] + 1e-4, HDR_HI - pe[1] - 1e-4]]))
                    yv = yv[(yv + b0[1] >= ys[0] - 1e-6) & (yv + b0[3] <= ys[1] + 1e-6)]
                gx, gy = np.meshgrid(xs, yv)
                gx, gy = gx.ravel(), gy.ravel()
                cost = np.zeros(len(gx))
                cmean = np.zeros(len(gx))
                for num, dx, dy in pads:
                    n = model[ref].get(num)
                    if not n or n not in opads:
                        continue
                    d = field(p["owner"], n)[np.clip(np.rint((gy + dy) / FS).astype(int), 0, FNY - 1),
                                             np.clip(np.rint((gx + dx) / FS).astype(int), 0, FNX - 1)]
                    cost = np.maximum(cost, d)
                    cmean += d
                dist = cost.copy()
                if ref in LOOSE:
                    # a part with a long LIMIT stays out of the best places
                    cost = np.abs(cost - 0.5 * LIMIT[ref])
                cost = cost + 0.05 * cmean + (0.0 if bottom == oside else 0.3)
                if ref in TESTPADS and bottom:
                    cost = cost + TP_BOTTOM     # the top side is reachable with the module in the socket
                if jit:
                    cost = cost + nprng.uniform(0.0, jit, len(cost))
                ok = np.ones(len(gx), dtype=bool)
                for o in boxes:
                    # separated from the box o (the opposite of overlap())
                    ok &= ((gx + b0[2] + SPACE <= o[0] + 1e-6) | (o[2] + SPACE <= gx + b0[0] + 1e-6) |
                           (gy + b0[3] + SPACE <= o[1] + 1e-6) | (o[3] + SPACE <= gy + b0[1] + 1e-6))
                if bottom and inner:
                    # no pad inside the body strip of the header, widened (HDR_LO, HDR_HI)
                    pe = probes[(p["footprint"], rot, bottom)][3]
                    ok &= (gy + pe[0] >= HDR_LO - 1e-6) & (gy + pe[1] <= HDR_HI + 1e-6)
                if not ok.any():
                    continue
                cost[~ok] = 1e9
                i = int(np.argmin(cost))
                if best is None or cost[i] < best[0]:
                    best = (float(cost[i]), float(gx[i]), float(gy[i]), rot, bottom, float(dist[i]))
        return best

    # the parts with a hint, then the parts of NEAR, then the others (the sort
    # above gives that order)
    fixed = [p for p in loose if p["ref"] in FIX]
    loose = [p for p in loose if p["ref"] not in FIX]
    hinted = [p for p in loose if p["ref"] in HINT]
    nears = [p for p in loose if p["ref"] in NEAR and p["ref"] not in HINT]
    rest = [p for p in loose if p["ref"] not in HINT and p["ref"] not in NEAR]
    left = []
    for p in hinted:
        best = find(p, 0.25) or find(p, 0.1)
        if best is None:
            left.append(p)
            continue
        _, x, y, rot, bottom = best
        add(load_fp(p["footprint"]), p["ref"], p["value"], x, y, rot, bottom)

    # the parts of FIX: each one at its place; the program stops if a part of FIX lies
    # over another part, or has a pad of a bottom part in a body strip of the header
    for p in fixed:
        x, y, rot, bottom = FIX[p["ref"]]
        side = "bot" if bottom else "top"
        before = list(placed[side])
        fpx = add(load_fp(p["footprint"]), p["ref"], p["value"], x, y, rot, bottom)
        bb = placed[side][len(before)]
        hit = [o for o in before if overlap(bb, o)]
        if hit:
            raise SystemExit("make_pcb: the fixed part %s %s lies over %s" % (p["ref"], bb, hit))
        if bottom:
            for pd in fpx.Pads():
                pb = pd.GetBoundingBox()
                if TOMM(pb.GetTop()) < HDR_LO - 1e-6 or TOMM(pb.GetBottom()) > HDR_HI + 1e-6:
                    raise SystemExit("make_pcb: the fixed part %s has a pad in a header body strip"
                                     % p["ref"])

    # the parts of PRE (the bypass of the clock buffer U16, the pull-ups of the
    # OE_N lines) go first, to the best place for each, before all other parts
    # of NEAR; the other parts of NEAR then go around them
    for p in sorted([q for q in nears if q["ref"] in PRE], key=lambda q: PRE.index(q["ref"])):
        best = find_near(p, placed, step=0.05)
        if best is None:
            left.append(p)
            continue
        _, x, y, rot, bottom, d = best
        add(load_fp(p["footprint"]), p["ref"], p["value"], x, y, rot, bottom)
        print("make_pcb: PRE %s at (%.2f, %.2f) %s, %.2f mm from its owner" % (
            p["ref"], x, y, "bottom" if bottom else "top", d))
    nears = [p for p in nears if p["ref"] not in PRE]
    # the best-effort parts (pull-ups, LEDs, USB resistors, eFuse resistors) and
    # the test pads go after the strict parts, to the nearest free place
    effort = [p for p in nears if p["ref"] not in STRICT and p["ref"] not in TESTPADS]
    tps = [p for p in nears if p["ref"] in TESTPADS]
    nears = [p for p in nears if p["ref"] in STRICT]

    def plan_near(order):
        """The places of the parts of NEAR, in the order of the list order."""
        pl = {"top": list(placed["top"]), "bot": list(placed["bot"])}
        plan = {}
        for p in order:
            best = find_near(p, pl)
            if best is None:
                continue
            plan[p["ref"]] = best
            b0 = probe(p["footprint"], best[3], best[4])[0]
            pl["bot" if best[4] else "top"].append((b0[0] + best[1], b0[1] + best[2],
                                                    b0[2] + best[1], b0[3] + best[2]))
        return plan

    # the order: the aim of the part, the larger part first.  A part that is
    # farther than its LIMIT (or than SOFT mm, when no part is over a LIMIT)
    # moves to the front of the order (the others keep their order), and the
    # plan is made again; the best plan is the one with the fewest parts over
    # a LIMIT, then over SOFT
    order = sorted(nears, key=lambda p: (NEAR[p["ref"]], "0201" in p["footprint"], p["ref"]))
    nprng = np.random.default_rng(int(os.environ.get("PL_SEED", "1")))
    best_plan = None
    for it in range(NPASS):
        plan = plan_near(order)
        hard = [p["ref"] for p in nears if p["ref"] not in plan or
                plan[p["ref"]][5] > LIMIT.get(p["ref"], 99) - 0.15]
        soft = [p["ref"] for p in nears if p["ref"] in SOFT_REFS and p["ref"] not in hard and
                plan[p["ref"]][5] > min(LIMIT.get(p["ref"], 99), SOFT) - 0.15]
        excess = sum(plan[r][5] - SOFT for r in soft)
        score = (len(hard), len(soft), excess)
        print("make_pcb: pass %d: %d over a LIMIT (%s), %d over SOFT" % (it + 1, len(hard), " ".join(hard), len(soft)))
        if best_plan is None or score < best_plan[0]:
            best_plan = (score, plan, hard, soft)
        if not hard and not soft:
            break
        front = set(hard) if hard else set(soft)
        order = [p for p in order if p["ref"] in front] + [p for p in order if p["ref"] not in front]
    # the repair: a part that is over its LIMIT goes to its best place with no
    # other part of NEAR in the way, the parts in the way are placed again, and
    # the change stays if the parts over a LIMIT are not more or farther
    fpof = {p["ref"]: p["footprint"] for p in nears}
    limof = {p["ref"]: LIMIT.get(p["ref"], 99) - 0.05 for p in nears}
    byref = {p["ref"]: p for p in nears}

    def box_of(ref, e):
        b0 = probe(fpof[ref], e[3], e[4])[0]
        return ("bot" if e[4] else "top"), (b0[0] + e[1], b0[1] + e[2], b0[2] + e[1], b0[3] + e[2])

    def build_pl(plan, exclude):
        pl = {"top": list(placed["top"]), "bot": list(placed["bot"])}
        for r, e in plan.items():
            if r not in exclude:
                sd, bx = box_of(r, e)
                pl[sd].append(bx)
        return pl

    def hard_of(plan):
        return [r for r in byref if r not in plan or plan[r][5] > limof[r]]

    def score_of(plan):
        hs = hard_of(plan)
        return (len(hs), sum(max(0.0, plan[r][5] - limof[r]) if r in plan else 99.0 for r in hs))

    def put_ideal(cand, h, fixed, depth, jit):
        """h goes to its best place with only the parts of fixed in the way; the
        parts that were in the way are placed again, and one of them that is
        then over its LIMIT goes the same way (depth more levels)."""
        ideal = find_near(byref[h], build_pl(cand, set(byref) - fixed), jit=jit)
        if ideal is None:
            return 0
        sd, bx = box_of(h, ideal)
        evict = []
        for r, e in cand.items():
            if r == h or r in fixed:
                continue
            sd2, b2 = box_of(r, e)
            if sd2 == sd and not (bx[2] + SPACE <= b2[0] + 1e-6 or b2[2] + SPACE <= bx[0] + 1e-6 or
                                  bx[3] + SPACE <= b2[1] + 1e-6 or b2[3] + SPACE <= bx[1] + 1e-6):
                evict.append(r)
        for r in evict:
            del cand[r]
        cand[h] = ideal
        fixed.add(h)
        pl = build_pl(cand, ())
        for r in sorted(evict, key=lambda r: (limof[r], r)):
            e = find_near(byref[r], pl)
            if e is None:
                continue
            cand[r] = e
            sd2, b2 = box_of(r, e)
            pl[sd2].append(b2)
        if depth > 0:
            for r in evict:
                if r in hard_of(cand) and r not in fixed:
                    put_ideal(cand, r, fixed, depth - 1, 0.0)
        return len(evict)

    cur = dict(best_plan[1])
    cur_score = score_of(cur)
    tried = collections.Counter()

    def excess_key(plan):
        """The key of the best state: the total excess over the limits, then the count."""
        hs = hard_of(plan)
        return (sum(max(0.0, plan[r][5] - limof[r]) if r in plan else 99.0 for r in hs), len(hs))
    # the best state seen stays; the loop stops after NREPAIR repairs, or when
    # NSTALL repairs in a row give no better state
    best_cur, best_key, stall = dict(cur), excess_key(cur), 0
    for it2 in range(NREPAIR):
        hs = hard_of(cur)
        if not hs:
            break
        h = hs[int(nprng.integers(len(hs)))]
        jit = min(1.5, 0.15 * tried[h])
        tried[h] += 1
        cand = dict(cur)
        n_ev = put_ideal(cand, h, set(), 3, jit)
        sc = score_of(cand)
        if sc <= cur_score:
            cur, cur_score = cand, sc
        key = excess_key(cur)
        if key < best_key:
            best_cur, best_key, stall = dict(cur), key, 0
        else:
            stall += 1
        print("make_pcb: repair %d: %s with %d evicted: %d over a LIMIT (%.2f), best %.2f mm over %d parts"
              % (it2 + 1, h, n_ev, cur_score[0], cur_score[1], best_key[0], best_key[1]))
        if stall >= NSTALL:
            print("make_pcb: repair: no better state for %d repairs, stop" % NSTALL)
            break
    cur = best_cur
    cur_score = score_of(cur)
    print("make_pcb: final over-limit list: %s" % (" ".join(
        "%s %.2f>%.2f" % (r, cur[r][5] if r in cur else -1, limof[r] + 0.05) for r in hard_of(cur)) or "none"))
    hard = hard_of(cur)
    soft = [r for r in SOFT_REFS if r in cur and r not in hard and cur[r][5] > min(LIMIT.get(r, 99), SOFT) - 0.15]
    best_plan = (cur_score, cur, hard, soft)
    print("make_pcb: %d passes for the parts near their owner, %d over the limit: %s; %d over %.1f mm"
          % (it + 1, len(best_plan[2]), " ".join(best_plan[2]), len(best_plan[3]), SOFT))
    plan = best_plan[1]
    for p in nears:
        if p["ref"] not in plan:
            left.append(p)
            continue
        _, x, y, rot, bottom, _ = plan[p["ref"]]
        add(load_fp(p["footprint"]), p["ref"], p["value"], x, y, rot, bottom)

    # the test pads (any free place, no limit), then the best-effort parts: the nearest free place, no limit
    for grp in (tps, sorted(effort, key=lambda q: (NEAR[q["ref"]], "0201" in q["footprint"], q["ref"]))):
        for p in grp:
            best = find_near(p, placed, step=0.05)
            if best is None:
                left.append(p)
                continue
            _, x, y, rot, bottom, d = best
            add(load_fp(p["footprint"]), p["ref"], p["value"], x, y, rot, bottom)
    # a 0.25 mm search grid, then a 0.1 mm grid for the parts with no place
    todo = rest + left
    for step in (0.25, 0.1):
        left = []
        for p in todo:
            best = find(p, step)
            if best is None:
                left.append(p)
                continue
            _, x, y, rot, bottom = best
            add(load_fp(p["footprint"]), p["ref"], p["value"], x, y, rot, bottom)
        todo = left
    retry = todo
    unplaced = [p["ref"] for p in retry]

    # the check of the LIMIT of every part that has one (the parts of HINT too)
    over = []
    for ref, lim in LIMIT.items():
        fp = board.FindFootprintByReference(ref)
        ow = next((p["owner"] for p in loose + fixed if p["ref"] == ref), None)
        ow = board.FindFootprintByReference(ow) if ow else None
        if fp is None or ow is None:
            continue
        worst = 0.0
        for pd in fp.Pads():
            q = [math.hypot(TOMM(pd.GetPosition().x) - TOMM(o.GetPosition().x),
                            TOMM(pd.GetPosition().y) - TOMM(o.GetPosition().y))
                 for o in ow.Pads() if pd.GetNetname() and o.GetNetname() == pd.GetNetname()]
            if q:
                worst = max(worst, min(q))
        if worst > lim + 1e-6:
            over.append("%s %.2f>%.2f" % (ref, worst, lim))
    print("make_pcb: %d parts over their LIMIT: %s" % (len(over), " ".join(over)))
    print("make_pcb: cathode dots moved: %s" % (" ".join(led_dots(board)) or "none"))
    core, other = fanout(board)
    print("make_pcb: %d GND stitching vias" % stitch_gnd(board))
    planes(board, netinfo, core, other)
    # the dump of the board for escape_bga.py and power_route.py (system
    # Python); their data files have the hash of the dump that they used
    os.makedirs(os.path.join(HERE, "build"), exist_ok=True)
    base_json = os.path.join(HERE, "build", "base.json")
    with open(base_json, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dump_board.dump(board), f, indent=0, sort_keys=True)
    base = base_hash(base_json)
    stale = 0
    for ref in ESCAPE:
        esc = load_data(os.path.join(HERE, "escape", ref.lower() + ".json"), base)
        if esc:
            print("make_pcb: escape of %s: %d tracks, %d V1" % ((ref,) + add_escape(board, esc)))
        else:
            stale += 1
        # the fan-out of the escape (fanout_bga.py): F.Cu tracks to hops
        fan = load_data(os.path.join(HERE, "escape", ref.lower() + "_fan.json"), base)
        if fan:
            nets = board.GetNetsByName()
            for h in fan["hops"]:
                add_hop(board, nets[h["net"]], h["v1"], h["v2"], False)
            print("make_pcb: fan-out of %s: %d tracks, %d hops" % (ref, add_escape(board, fan)[0],
                                                                    len(fan["hops"])))
        else:
            stale += 1
    pw = load_data(os.path.join(HERE, "power", "power.json"), base)
    if pw:
        print("make_pcb: supply copper: %d hops, %d tracks, %d V3" % add_power(board, pw))
    else:
        stale += 1
    for s, l, r, t, b in board_text(board):
        print("make_pcb: silkscreen text %r: x %.1f-%.1f y %.1f-%.1f" % (s, l, r, t, b))
    fill_zones(board)
    out = os.path.join(HERE, "z80r.kicad_pcb")
    save(board, out)
    # the board before the signal routing: route_signals.py routes it
    save(board, os.path.join(HERE, "build", "unrouted.kicad_pcb"))
    unrouted = os.path.join(HERE, "build", "unrouted.json")
    with open(unrouted, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dump_board.dump(board), f, indent=0, sort_keys=True)
    # the signal routing of route_signals.py, if it was made on this board
    if not stale:
        sig = load_data(os.path.join(HERE, "signals", "signals.json"), base_hash(unrouted))
        if sig:
            print("make_pcb: signals: %d tracks, %d vias, %d hops, open nets: %s" % (
                add_signals(board, sig) + (" ".join(sig["failed"]) or "none",)))
            fill_zones(board)
            save(board, out)
        else:
            stale += 1
    # the rules of the project also for build/unrouted.kicad_pcb, for a DRC
    # of the board before the signal routing
    for name in (os.path.join(HERE, "z80r"), os.path.join(HERE, "build", "unrouted")):
        write_project(name + ".kicad_pro")
        with open(name + ".kicad_dru", "w", encoding="utf-8", newline="\n") as f:
            f.write(DRU)
    print("make_pcb: %d footprints, %d nets, %d parts placed by the program, %d with no place: %s"
          % (len(board.GetFootprints()), len(netinfo), len(loose) + len(fixed) - len(unplaced),
             len(unplaced), " ".join(unplaced)))
    return 1 if unplaced or stale else 0


if __name__ == "__main__":
    sys.exit(main())
