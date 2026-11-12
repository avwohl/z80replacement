# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The geometry of the board that make_pcb.py, power_route.py and
route_signals.py share (mm, KiCad coordinates: y down)."""

# The board is 4 mm wider than the DIP-40 outline on each long side
# (docs/mechanical.md): the strip outside each socket pin row is for the
# long Z80-side tracks.  No part is in these strips.
OVERHANG = 4.0
BW, BH = 52.4, 17.34 + 2 * OVERHANG
CY = BH / 2
ROW = 7.62                     # the socket pin rows at CY +/- ROW
PIN_PAD = 1.5
EDGE = 0.3                     # copper to board edge (PCBWay)
ISO = 0.5                      # the gap between the USB side and the Z80 side
USB_X = 16.35                  # the end of the USB planes (inner layers)
BOUNDARY = {False: 17.3, True: 15.8}       # top, bottom: the placement boundary
# The Z80-side channel along each long edge at the USB end: the tracks to
# the socket pins 1 to 6 and 35 to 40 (x < 17 mm) go through it.
USB_CHANNEL = 0.55             # 2 tracks on each of the 4 routing layers
# the gap between a channel and the USB area: 0.3 mm, the gap of the pads of
# JP2 (the jumper that joins GND_USB and GND)
ISO_CHANNEL = 0.3
PIN_IN = CY - ROW + PIN_PAD / 2            # the inner edge of the socket pin pads
USB_YLO = PIN_IN + USB_CHANNEL + ISO_CHANNEL       # the USB area in y
USB_YHI = BH - USB_YLO
# The jumper JP2 (GND_USB to GND, top side, x 0.5 to 1.5 at the low edge of the USB
# area) is 0.2 mm farther in than the edge of the USB area.  For x < JP2_X the gap
# between the GND and GND_USB planes of L2 and L7 is JP2_NOTCH farther in (make_pcb.py,
# planes()), and no track or via of a USB net is there (route_signals.py).
JP2_X = 2.2
JP2_NOTCH = 0.35

# U1 balls with a hop in the ball pad (make_pcb.py ball_hops): V1 in the pad,
# a stub on L2 and V2 outward (+x).  Their escape in escape/u1.json is not
# used: make_pcb.py and fanout_bga.py skip it.  These row-A balls were the
# exits that the hops of their neighbours enclosed on F.Cu (docs/pcb.md,
# "Routing").  A2 and A3 have no free V2 site (L2 escapes pass near them).
BALL_HOPS = ("A6", "A7", "A8", "A9", "A10", "A11", "A12", "A13", "A15")
