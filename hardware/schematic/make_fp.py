#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Write z80r.pretty, the footprints of the module that KiCad does not have.

    python make_fp.py

The geometry is the geometry of hardware/placement_study/make_study.py:

  Lattice_csfBGA-285_10x10mm_P0.5mm   18 x 18 grid at 0.5 mm, 285 balls (the
                                      39 empty places from the Lattice
                                      pinout files), 0.23 mm round pads
  DHVQFN-24-1EP_3.5x5.5mm_P0.5mm      Nexperia SOT815-1, 24 pads and the
                                      exposed pad 25
  Z80_DIP-40_SocketPins               40 plated holes, 2.54 mm pitch, rows
                                      15.24 mm apart, pin 1 at the USB-C end,
                                      counterclockwise seen from F.Cu: pins 1-20
                                      at y = +7.62 left to right, pins 21-40 at
                                      y = -7.62 right to left

  TI_VQFN-HR-10_2x2mm_P0.5mm          the TPS259470 (TI RPW0010A, drawing
                                      4225183/A)
  ISSI_miniBGA-48_6x8mm_P0.75mm       the SRAM IS61WV20488FBLL: 6 x 8 balls
                                      at 0.75 mm, 0.35 mm round pads (KiCad
                                      has the ball pattern only with a
                                      6 x 10 mm body)

docs/schematic.md lists the footprints that a person must check against the
manufacturer drawings before the layout.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisexp as S  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "z80r.pretty")

CSFBGA285_EMPTY = set("""A1 A5 A14 A18 B5 B14 C5 C14 D5 D14 E1 E2 E3 E4 E15 E16 E17
    E18 P1 P2 P3 P4 P15 P16 P17 P18 R4 R5 R6 R7 R8 R9 R11 R12 R13 R14 R15 V1
    V18""".split())


def text(kind, value, y, layer):
    return ["property", S.q(kind), S.q(value), ["at", 0, y, 0], ["layer", S.q(layer)],
            ["effects", ["font", ["size", 1, 1], ["thickness", 0.15]]]]


def rect(w, h, layer, width=0.05):
    return ["fp_rect", ["start", -w / 2, -h / 2], ["end", w / 2, h / 2],
            ["stroke", ["width", width], ["type", "solid"]], ["fill", "no"], ["layer", S.q(layer)]]


def dot(x, y, r=0.15):
    """A pin 1 dot on the silkscreen."""
    return ["fp_circle", ["center", x, y], ["end", round(x + r, 4), y],
            ["stroke", ["width", 0.15], ["type", "solid"]], ["fill", "yes"],
            ["layer", S.q("F.SilkS")]]


def smd(num, x, y, w, h, shape="rect"):
    return ["pad", S.q(num), "smd", shape, ["at", round(x, 4), round(y, 4)], ["size", w, h],
            ["layers", S.q("F.Cu"), S.q("F.Paste"), S.q("F.Mask")]]


def footprint(name, descr, attr, items, w, h, crtyd=None):
    fp = ["footprint", S.q(name), ["version", 20241229], ["generator", S.q("make_fp")],
          ["layer", S.q("F.Cu")], ["descr", S.q(descr)],
          text("Reference", "REF**", -h / 2 - 1, "F.SilkS"),
          text("Value", name, h / 2 + 1, "F.Fab"),
          ["attr", attr]]
    fp += items
    fp += crtyd if crtyd else [rect(w, h, "F.CrtYd")]
    fp.append(rect(w - 0.4, h - 0.4, "F.Fab", 0.1))
    return fp


def csfbga285():
    items = []
    for i, r in enumerate("ABCDEFGHJKLMNPRTUV"):
        for c in range(18):
            n = "%s%d" % (r, c + 1)
            if n not in CSFBGA285_EMPTY:
                items.append(smd(n, (c - 8.5) * 0.5, (i - 8.5) * 0.5, 0.23, 0.23, "circle"))
    assert len(items) == 285
    items.append(dot(-5.25, -5.25))      # the A1 corner, outside the body
    return footprint("Lattice_csfBGA-285_10x10mm_P0.5mm",
                     "Lattice csfBGA-285, 10 x 10 mm, 0.5 mm pitch (ECP5 MG285)", "smd", items, 11.0, 11.0)


def dhvqfn24():
    """Nexperia SOT815-1 (DHVQFN24), 3.5 x 5.5 mm, long axis vertical, top view.
    The lands are the reflow pattern of the package drawing: long-side lands
    0.9 x 0.29 mm at 0.5 mm pitch, centres at x = +-1.8 mm; short-side lands
    0.29 x 0.9 mm, centres at y = +-2.8 mm and 1.5 mm apart; centre land
    2.0 x 4.0 mm.  Pin 1 is on the short side at the top left: pins 2 to 11 go
    down the left side, 12 and 13 are on the bottom (left, right), 14 to 23 go
    up the right side, 24 and 1 are on the top (right, left).  (Until
    10 November 2026 the pads were one place off and the short-side pads
    0.5 mm apart.)"""
    items = []
    items.append(smd("1", -0.75, -2.8, 0.29, 0.9))
    for k in range(10):
        items.append(smd(str(k + 2), -1.8, (k - 4.5) * 0.5, 0.9, 0.29))
    items.append(smd("12", -0.75, 2.8, 0.29, 0.9))
    items.append(smd("13", 0.75, 2.8, 0.29, 0.9))
    for k in range(10):
        items.append(smd(str(k + 14), 1.8, (4.5 - k) * 0.5, 0.9, 0.29))
    items.append(smd("24", 0.75, -2.8, 0.29, 0.9))
    # centre pad: the paste is reduced to 50 % of the pad area.  (50 % is a general QFN
    # practice for a large exposed pad, not a figure of Nexperia; the owner decides the
    # ratio.)  KiCad takes the margin
    # ratio off each side of the pad: -0.146 gives 1.416 x 2.832 mm, which is 50.1 %.
    # (Until 11 November 2026 the ratio was -0.29: 0.84 x 1.68 mm, only 17.6 %.)
    ep = ["pad", S.q("25"), "smd", "rect", ["at", 0, 0], ["size", 2.0, 4.0],
          ["layers", S.q("F.Cu"), S.q("F.Paste"), S.q("F.Mask")],
          ["solder_paste_margin_ratio", -0.146]]
    items.append(ep)
    # pin 1 mark on the fab layer: a triangle at the top left corner of the body
    items.append(["fp_poly", ["pts", ["xy", -1.75, -2.75], ["xy", -1.25, -2.75], ["xy", -1.75, -2.25]],
                  ["stroke", ["width", 0.1], ["type", "solid"]], ["fill", "yes"],
                  ["layer", S.q("F.Fab")]])
    # pin 1 dot on the silkscreen, outside the courtyard, beside pin 1 (the
    # short end is too near the board edge for the parts at the east end)
    items.append(["fp_circle", ["center", -2.7, -2.8], ["end", -2.6, -2.8],
                  ["stroke", ["width", 0.15], ["type", "solid"]], ["fill", "yes"],
                  ["layer", S.q("F.SilkS")]])
    return footprint("DHVQFN-24-1EP_3.5x5.5mm_P0.5mm",
                     "Nexperia DHVQFN24 (SOT815-1), 3.5 x 5.5 mm, 0.5 mm pitch", "smd", items, 4.7, 6.7)


def socket_pins():
    # F.Cu is the top view of the chip (the header body is under the board), so
    # the numbers go counterclockwise as on a DIP-40: with the notch (pin 1,
    # the J1 end) on the left, pin 1 is at the bottom left.  (Until 10 November
    # 2026 the rows were the other way round: a mirror image.)
    items = []
    for n in range(1, 41):
        if n <= 20:
            x, y = (n - 10.5) * 2.54, 7.62
        else:
            x, y = (30.5 - n) * 2.54, -7.62
        items.append(["pad", S.q(str(n)), "thru_hole", "rect" if n == 1 else "circle",
                      ["at", round(x, 4), round(y, 4)], ["size", 1.5, 1.5], ["drill", 0.9],
                      ["layers", S.q("*.Cu"), S.q("*.Mask")]])
    # the pin 1 mark on the top silkscreen (11 November 2026): a filled triangle
    # west of the square pad of pin 1, pointing at the pad (0.2 mm from the copper;
    # the line is 0.15 mm wide).  No notch at the J1 end: J1 is there.
    items.append(["fp_poly", ["pts", ["xy", -25.75, 7.12], ["xy", -25.75, 8.12], ["xy", -25.15, 7.62]],
                  ["stroke", ["width", 0.15], ["type", "solid"]], ["fill", "yes"],
                  ["layer", S.q("F.SilkS")]])
    # the courtyard covers the two pin rows only: the parts of the module go
    # between the rows, on both sides
    def row(y):
        return ["fp_rect", ["start", -25.4, y - 0.9], ["end", 25.4, y + 0.9],
                ["stroke", ["width", 0.05], ["type", "solid"]], ["fill", "no"],
                ["layer", S.q("F.CrtYd")]]
    return footprint("Z80_DIP-40_SocketPins",
                     "40 turned pins for a DIP-40 socket, 2.54 mm pitch, rows 15.24 mm apart",
                     "through_hole", items, 52.0, 17.0, crtyd=[row(-7.62), row(7.62)])


def rpw10():
    """TI RPW0010A (VQFN-HR, 2 x 2 mm): the land pattern example of drawing
    4225183/A in the TPS25947 data sheet (SLVSFC9C).  Pins 1 to 4 on the left
    (top to bottom), 7 to 10 on the right (bottom to top), 5 (IN) and 6 (OUT)
    in the middle.  The corner pads 1, 4, 7 and 10 are L-shaped: a pad and a
    leg to the package edge, two rectangles with one number."""
    items = []
    for num, x, y in (("1", -0.9, -0.7), ("4", -0.9, 0.7), ("7", 0.9, 0.7), ("10", 0.9, -0.7)):
        items.append(smd(num, x, y, 0.6, 0.3))
        lx = -0.725 if x < 0 else 0.725
        ly = -0.875 if y < 0 else 0.875
        items.append(smd(num, lx, ly, 0.25, 0.65))
    for num, x, y in (("2", -0.9, -0.225), ("3", -0.9, 0.225), ("8", 0.9, 0.225), ("9", 0.9, -0.225)):
        items.append(smd(num, x, y, 0.6, 0.25))
    items.append(smd("5", -0.25, 0, 0.3, 2.4))
    items.append(smd("6", 0.25, 0, 0.3, 2.4))
    items.append(dot(-1.45, -1.05, 0.12))      # beside pin 1
    return footprint("TI_VQFN-HR-10_2x2mm_P0.5mm",
                     "TI RPW0010A VQFN-HR, 2 x 2 mm (TPS25947), land pattern of drawing 4225183/A",
                     "smd", items, 2.6, 2.6)      # 0.1 mm around the pads (IPC least): the USB end is full


def jumper2():
    """A small open solder jumper: two 0.6 x 1.0 mm pads with a 0.3 mm gap,
    to close with a solder bridge.  The KiCad SolderJumper-2_P1.3mm is
    3.4 x 2.6 mm with its courtyard; this one is 2.0 x 1.5 mm."""
    items = [smd("1", -0.45, 0, 0.6, 1.0), smd("2", 0.45, 0, 0.6, 1.0)]
    # no solder paste: paste on the two pads can close the 0.3 mm gap in the
    # reflow oven (until 11 November 2026 the pads had paste)
    for pad in items:
        pad[-1] = ["layers", S.q("F.Cu"), S.q("F.Mask")]
    return footprint("SolderJumper-2_P0.9mm_Open_Pad0.6x1.0mm",
                     "Open solder jumper, 0.3 mm gap, close with a solder bridge",
                     "smd", items, 2.0, 1.5)


def minibga48():
    """ISSI 48-ball mini BGA, 6 x 8 mm body, 6 columns (x) by 8 rows (y) at
    0.75 mm, ball 0.30 mm to 0.40 mm: a 0.35 mm round pad."""
    items = []
    for i, r in enumerate("ABCDEFGH"):
        for c in range(6):
            items.append(smd("%s%d" % (r, c + 1), (c - 2.5) * 0.75, (i - 3.5) * 0.75, 0.35, 0.35,
                             "circle"))
    items.append(dot(-3.2, -4.2))      # the A1 corner, outside the body
    return footprint("ISSI_miniBGA-48_6x8mm_P0.75mm",
                     "ISSI 48-ball mini BGA, 6 x 8 mm, 0.75 mm pitch (IS61WV20488FBLL, IS62WV20488FBLL)", "smd",
                     items, 6.5, 8.5)


def aota2016():
    """Abracon AOTA-B201610S (2.0 x 1.6 mm metal alloy inductor): two pads of
    0.8 x 1.6 mm with a gap of 0.9 mm (pitch 1.7 mm).  The data sheet (AOTA-B201610S3R3-101-T)
    shows a land of 1.0 x 1.6 mm per pad with a gap of 1.0 mm (pitch 2.0 mm, 3.0 mm over the
    pads).  The board has 2.5 mm over the pads: the pads are 0.8 mm wide, not 1.0 mm, because
    of the distance to the capacitors C67 and C75 (1.355 mm and 1.405 mm from the centre of
    L4), so the courtyard is 2.6 mm long (0.05 mm around the pads).  The terminals of the part
    are 0.6 +/- 0.2 mm wide, so the pad is still wider than the terminal.  (Until
    11 November 2026 L4 had the footprint L_Murata_DFE201610P of KiCad: pads of 0.55 x 1.6 mm,
    2.0 mm over the pads, which is the length of the part: no solder fillet at the ends.)
    Pad 1 is the end with the dot.  The silkscreen has a dot above pad 1 (round 3c): on the
    bottom side of the board it is on B.SilkS, not on a pad, and make_pcb.py silk() keeps it."""
    items = [smd("1", -0.85, 0, 0.8, 1.6), smd("2", 0.85, 0, 0.8, 1.6)]
    # pin 1 mark on the fabrication layer
    items.append(["fp_circle", ["center", -0.7, -0.5], ["end", -0.6, -0.5],
                  ["stroke", ["width", 0.1], ["type", "solid"]], ["fill", "yes"],
                  ["layer", S.q("F.Fab")]])
    # polarity dot on the silkscreen: 0.15 mm line, above pad 1 (pad edge y -0.8), so the
    # dot (outer radius 0.225 mm) is 0.175 mm from the pad
    items.append(dot(-0.85, -1.2))
    fp = footprint("L_Abracon_AOTA-B201610S", "Abracon AOTA-B201610S, 2.0 x 1.6 x 1.0 mm, "
                   "0.8 x 1.6 mm pads, 0.9 mm gap", "smd", items,
                   2.6, 2.1)
    fp[-1] = rect(2.0, 1.6, "F.Fab", 0.1)      # the body
    return fp


def testpad():
    """A 0.8 mm round test pad, no paste: for a probe or a wire.  The KiCad
    TestPoint_Pad_D1.0mm has a 2.1 mm courtyard; this one has 1.2 mm."""
    pad = ["pad", S.q("1"), "smd", "circle", ["at", 0, 0], ["size", 0.8, 0.8],
           ["layers", S.q("F.Cu"), S.q("F.Mask")]]
    return footprint("TestPoint_Pad_D0.8mm", "Test pad, 0.8 mm, no paste", "smd", [pad], 1.2, 1.2)


def main():
    os.makedirs(OUT, exist_ok=True)
    for fp in (csfbga285(), dhvqfn24(), socket_pins(), rpw10(), jumper2(), testpad(),
               minibga48(), aota2016()):
        with open(os.path.join(OUT, fp[1] + ".kicad_mod"), "w", encoding="utf-8", newline="\n") as f:
            f.write(S.dump(fp) + "\n")
        print("%s/%s.kicad_mod" % (OUT, fp[1]))


if __name__ == "__main__":
    main()
