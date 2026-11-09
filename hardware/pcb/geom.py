# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The geometry of the board that make_pcb.py, power_route.py and
route_signals.py share (mm, KiCad coordinates: y down)."""

# The board is 3 mm wider than the DIP-40 outline on each long side
# (docs/mechanical.md): the strip outside each socket pin row is for the
# long Z80-side tracks.  No part is in these strips.
OVERHANG = 3.0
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
