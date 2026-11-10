#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Write z80r.kicad_sym, the symbols of the module that KiCad does not have.

    python make_lib.py

  LFE5U-85F-6MG285C   the ECP5 in csfBGA285, from ecp5_csfbga285.csv: one
                      unit for each group of I/O banks, one for the
                      configuration and JTAG balls, one for the supplies
                      (the balls of one supply are stacked pins)
  74LVC4245A_DHVQFN24 the bus translator (TI SCAS375 pin functions; the
                      Nexperia DHVQFN24 has the same numbers, pad 25 is the
                      exposed pad)
  TPS259470ARPW       the eFuse of the USB power option (TI SLVSFC9C)
  IS61WV20488FBLL     the 2 MB SRAM, 2M x 8 (ISSI), with the ball names of
                      the 48-ball mini BGA as pin numbers
  power symbols       one for each rail of the module, as KiCad's +3V3 and
                      GND symbols
"""
import copy
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisexp as S  # noqa: E402
import kilib  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
P = 2.54                      # pin pitch

# rails that use the shape of +3V3 (an arrow), and of GND
RAILS = ["+5V", "+3V3", "+2V5", "+1V1", "VBUS", "+3V3_USB", "+1V1_USB", "+5V_EFUSE"]
GROUNDS = ["GND", "GND_USB"]


def font():
    return ["effects", ["font", ["size", 1.27, 1.27]]]


def prop(name, value, x, y, hide=False):
    p = ["property", S.q(name), S.q(value), ["at", x, y, 0]]
    if hide:
        p.append(["hide", "yes"])
    p.append(font())
    return p


def pin(kind, x, y, ang, name, num, hide=False):
    p = ["pin", kind, "line", ["at", x, y, ang], ["length", P]]
    if hide:
        p.append(["hide", "yes"])
    p += [["name", S.q(name), font()], ["number", S.q(num), font()]]
    return p


def rect(x1, y1, x2, y2):
    return ["rectangle", ["start", x1, y1], ["end", x2, y2],
            ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]


def symbol(name, ref, value, footprint, desc, units):
    """units: [(unit number, left pins, right pins)]; a pin is (type, name,
    number) or a list of them (stacked at one place)."""
    sym = ["symbol", S.q(name), ["pin_names", ["offset", 1.016]],
           ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"]]
    hmax = max(max(len(l), len(r)) for _, l, r in units)
    sym += [prop("Reference", ref, 0, (hmax / 2 + 2) * P),
            prop("Value", value, 0, -(hmax / 2 + 2) * P),
            prop("Footprint", footprint, 0, 0, hide=True),
            prop("Datasheet", "", 0, 0, hide=True),
            prop("Description", desc, 0, 0, hide=True)]
    for u, left, right in units:
        n = max(len(left), len(right), 1)
        # half the body width: room for the longest pin name on each side
        longest = max([len(x[1]) for ps in left + right if ps for x in (ps if isinstance(ps, list) else [ps])] + [4])
        w = max(3 * P, round((longest * 2 + 4) * 1.0 / 2 / P) * P)
        top = (n - 1) / 2 * P
        sub = ["symbol", S.q("%s_%d_1" % (name, u)),
               rect(-w, top + P, w, top - n * P)]
        for side, plist in ((0, left), (1, right)):
            for i, ps in enumerate(plist):
                if ps is None:
                    continue
                y = top - i * P
                x = -w - P if side == 0 else w + P
                ang = 0 if side == 0 else 180
                group = ps if isinstance(ps, list) else [ps]
                # stacked pins: the first one is the real pin; the others are
                # hidden passive pins (a hidden power_in pin would join a
                # global net of its own name)
                for k, (kind, pname, num) in enumerate(group):
                    sub.append(pin(kind if k == 0 else "passive", x, y, ang, pname, num,
                                   hide=(k > 0)))
        sym.append(sub)
    return sym


def fpga():
    balls = []
    with open(os.path.join(HERE, "ecp5_csfbga285.csv")) as f:
        rows = [r for r in csv.reader(f) if r and not r[0].startswith("#")]
    for ball, func, bank, dual, diff in rows[1:]:
        balls.append((ball, func, bank, dual))

    def io(b):
        ball, func, bank, dual = b
        name = func if dual in ("-", "") else "%s/%s" % (func, dual)
        return ("bidirectional", name, ball)

    def bank(*names):
        return [io(b) for b in balls if b[2] in names and b[1].startswith("P")
                and b[1] != "PROGRAMN"]

    def by(func):
        return [b for b in balls if b[1] == func]

    units = []
    # 1: banks 0 and 1, 2: bank 2, 3: bank 3, 4: bank 6, 5: bank 7, 6: bank 8
    for u, banks in ((1, ("0", "1")), (2, ("2",)), (3, ("3",)), (4, ("6",)),
                     (5, ("7",)), (6, ("8",))):
        pl = bank(*banks)
        half = (len(pl) + 1) // 2
        units.append((u, pl[:half], pl[half:]))
    # 7: configuration and JTAG
    cfg = []
    for func, kind in (("CCLK", "bidirectional"), ("PROGRAMN", "input"), ("INITN", "bidirectional"),
                       ("DONE", "bidirectional"), ("CFG_0", "input"), ("CFG_1", "input"),
                       ("CFG_2", "input")):
        for b in by(func):
            cfg.append((kind, func, b[0]))
    jtag = []
    for func, kind in (("TCK", "input"), ("TMS", "input"), ("TDI", "input"), ("TDO", "output")):
        for b in by(func):
            jtag.append((kind, func, b[0]))
    units.append((7, cfg, jtag))
    # 8: supplies, each stacked; 9: GND, stacked
    pw = []
    for func in ("VCC", "VCCAUX", "VCCIO0", "VCCIO1", "VCCIO2", "VCCIO3", "VCCIO6",
                 "VCCIO7", "VCCIO8"):
        bs = by(func)
        if bs:
            pw.append([("power_in", func, b[0]) for b in bs])
    rsv = [[("no_connect", "RESERVED", b[0])] for b in by("RESERVED")]
    units.append((8, pw, [r[0] for r in rsv]))
    units.append((9, [[("power_in", "GND", b[0]) for b in by("GND")]], []))
    n = sum(len(x if isinstance(x, list) else [x]) for _, l, r in units for x in l + r)
    assert n == 285, n
    return symbol("LFE5U-85F-6MG285C", "U", "LFE5U-85F-6MG285C",
                  "z80r:Lattice_csfBGA-285_10x10mm_P0.5mm",
                  "ECP5 FPGA, 84k LUT, csfBGA-285 (the 12F, 25F and 45F have the same balls)",
                  units)


def lvc4245():
    left = [("power_in", "VCCA", "1"), ("input", "DIR", "2")] + \
           [("bidirectional", "A%d" % i, str(2 + i)) for i in range(1, 9)] + \
           [[("power_in", "GND", "11"), ("power_in", "GND", "12"), ("power_in", "GND", "13"),
             ("passive", "EP", "25")]]
    right = [[("power_in", "VCCB", "24"), ("power_in", "VCCB", "23")], ("input", "~{OE}", "22")] + \
            [("bidirectional", "B%d" % i, str(22 - i)) for i in range(1, 9)]
    return symbol("74LVC4245A_DHVQFN24", "U", "74LVC4245ABQ",
                  "z80r:DHVQFN-24-1EP_3.5x5.5mm_P0.5mm",
                  "Octal transceiver, A port 5 V, B port 3.3 V; DIR low: B to A, DIR high: A to B",
                  [(1, left, right)])


def tps259470():
    left = [("power_in", "IN", "5"), ("input", "EN/UVLO", "1"), ("input", "OVLO", "2"),
            ("passive", "DVDT", "7"), ("power_in", "GND", "8")]
    right = [("power_out", "OUT", "6"), ("open_collector", "~{FLT}", "4"),
             ("open_collector", "AUXOFF", "3"), ("passive", "ILM", "9"), ("passive", "ITIMER", "10")]
    return symbol("TPS259470ARPW", "U", "TPS259470ARPW",
                  "z80r:TI_VQFN-HR-10_2x2mm_P0.5mm", "eFuse, 2.7 V to 23 V, reverse current blocking",
                  [(1, left, right)])


# the ball map of the IS61WV20488FBLL-10BLI (top view, single chip select);
# docs/sram.md.  Until 10 November 2026 the part was the IS62WV20488FBLL with
# two chip selects and other ball places for the data and A19/A20.
SRAM_BALLS = """
A1 NC   A2 OE   A3 A0   A4 A1   A5 A2   A6 NC
B1 NC   B2 NC   B3 A3   B4 A4   B5 CS   B6 IO0
C1 NC   C2 NC   C3 A5   C4 A6   C5 IO1  C6 IO2
D1 GND  D2 NC   D3 A17  D4 A7   D5 IO3  D6 VDD
E1 VDD  E2 NC   E3 NC   E4 A16  E5 IO4  E6 GND
F1 NC   F2 NC   F3 A14  F4 A15  F5 IO5  F6 IO6
G1 NC   G2 A19  G3 A12  G4 A13  G5 WE   G6 IO7
H1 A18  H2 A8   H3 A9   H4 A10  H5 A11  H6 A20
"""


def sram():
    m = SRAM_BALLS.split()
    ball = dict(zip(m[1::2], m[0::2]))           # the NC balls overwrite each other
    nc = [b for b, f in zip(m[0::2], m[1::2]) if f == "NC"]
    left = [("input", "A%d" % i, ball["A%d" % i]) for i in range(21)]
    right = [("bidirectional", "I/O%d" % i, ball["IO%d" % i]) for i in range(8)] + \
            [("input", "~{CS}", ball["CS"]),
             ("input", "~{OE}", ball["OE"]), ("input", "~{WE}", ball["WE"]),
             [("power_in", "VDD", "D6"), ("power_in", "VDD", "E1")],
             [("power_in", "GND", "D1"), ("power_in", "GND", "E6")],
             [("no_connect", "NC", b) for b in nc]]
    return symbol("IS61WV20488FBLL", "U", "IS61WV20488FBLL-10BLI",
                  "z80r:ISSI_miniBGA-48_6x8mm_P0.75mm",
                  "SRAM, 16 Mbit (2M x 8), 2.4 V to 3.6 V, 10 ns, 48-ball mini BGA",
                  [(1, left, right)])


def power_symbol(name, template):
    base = kilib.load("power", template)
    sym = copy.deepcopy(base)
    sym[1] = S.q(name)
    for p in S.findall(sym, "property"):
        if p[1] == "Value":
            p[2] = S.q(name)
        if p[1] == "Description":
            p[2] = S.q('Power symbol creates a global label with name "%s"' % name)
    for sub in S.findall(sym, "symbol"):
        sub[1] = S.q(name + sub[1][len(template):])
        for pn in S.findall(sub, "pin"):
            S.find(pn, "name")[1] = S.q(name)
    return sym


def main():
    lib = ["kicad_symbol_lib", ["version", 20251024], ["generator", S.q("make_lib")],
           ["generator_version", S.q("10.0")]]
    lib += [fpga(), lvc4245(), tps259470(), sram()]
    lib += [power_symbol(r, "+3V3") for r in RAILS]
    lib += [power_symbol(g, "GND") for g in GROUNDS]
    out = os.path.join(HERE, "z80r.kicad_sym")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(S.dump(lib) + "\n")
    print("%s: %d symbols" % (out, len(lib) - 4))


if __name__ == "__main__":
    main()
