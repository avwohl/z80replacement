# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Pin assignment of the module: write the LPF file and check the balls.

    python make_lpf.py                       write z80r_mg285.lpf
    python make_lpf.py --check ECP5U-12.csv  also check against the Lattice
                                             pinout file (FPGA-SC-02032)
    python make_lpf.py --rings               print the ball ring of each signal

The table below is the pin assignment.  docs/fpga_pinout.md explains the
choices.  The balls are the same on the LFE5U-12F, -25F, -45F and -85F, so
the LPF uses ball names, never PIO names.

Orientation on the board (hardware/placement_study): row A faces the DDR3L
and the translators (+x), row V faces the isolators (-x), column 1 faces
socket pins 1 to 20 (low y) and column 18 faces pins 21 to 40 (high y).
This is the footprint turned 90 degrees on the top side.
"""
import csv
import os
import sys

# signal, ball, bank, kind.  kind: in, out, io (3.3 V LVCMOS), clk (3.3 V
# clock input on a PCLK ball), ddr (SSTL135), ddrd (SSTL135 differential,
# true ball; the complement ball is implied), flash (bank 8 configuration
# ball, used by the design after configuration too).
PINS = [
    # --- Z80 bus, through the translators -------------------------------
    # bank 2, rows A to D, the low-y corner: U12 (D0-D7) and U13 (strobes)
    # on the outer rings, U11 (A8-A15) on the inner rings
    ("d[0]",   "A2",  2, "io"),  ("d[1]",   "A3",  2, "io"),
    ("d[2]",   "A4",  2, "io"),  ("d[3]",   "A6",  2, "io"),
    ("d[4]",   "A7",  2, "io"),  ("d[5]",   "B1",  2, "io"),
    ("d[6]",   "C1",  2, "io"),  ("d[7]",   "D1",  2, "io"),
    ("mreq_n", "B2",  2, "out"), ("iorq_n", "B4",  2, "out"),
    ("rd_n",   "B6",  2, "out"), ("wr_n",   "B7",  2, "out"),
    ("a[8]",   "C2",  2, "out"), ("a[9]",   "C3",  2, "out"),
    ("a[10]",  "C4",  2, "out"), ("a[11]",  "C6",  2, "out"),
    ("a[12]",  "C7",  2, "out"), ("a[13]",  "D2",  2, "out"),
    ("a[14]",  "D3",  2, "out"), ("a[15]",  "D4",  2, "out"),
    # bank 7, rows A to D, the high-y corner: U10 (A0-A7), U14 (status)
    # and U15 (inputs)
    ("a[0]",   "A12", 7, "out"), ("a[1]",   "A13", 7, "out"),
    ("a[2]",   "A15", 7, "out"), ("a[3]",   "A16", 7, "out"),
    ("a[4]",   "A17", 7, "out"), ("a[5]",   "B18", 7, "out"),
    ("a[6]",   "B17", 7, "out"), ("a[7]",   "C17", 7, "out"),
    ("m1_n",   "B12", 7, "out"), ("rfsh_n", "B13", 7, "out"),
    ("halt_n", "B15", 7, "out"), ("busak_n","C16", 7, "out"),
    ("reset_n","C12", 7, "in"),  ("wait_n", "C13", 7, "in"),
    ("int_n",  "C15", 7, "in"),  ("nmi_n",  "D13", 7, "in"),
    ("busrq_n","D15", 7, "in"),
    # banks 0 and 1, the middle of row A: CLK, the translator controls,
    # and the 25 MHz oscillator
    ("clk",    "B10", 0, "clk"),  # PCLKT0_0, from the CLK buffer U16
    ("adir",   "A11", 0, "out"), ("aoe_n",  "A10", 0, "out"),
    ("ddir",   "B11", 0, "out"), ("doe_n",  "C11", 0, "out"),
    ("coe_n",  "C10", 0, "out"), ("soe_n",  "A8",  1, "out"),
    ("clk25",  "A9",  1, "clk"),  # PCLKT1_0, from X1
    # --- bank 8: the configuration flash, and slow signals ---------------
    ("flash_d[0]", "U18", 8, "flash"), ("flash_d[1]", "T18", 8, "flash"),
    ("flash_d[2]", "R18", 8, "flash"), ("flash_d[3]", "N18", 8, "flash"),
    ("flash_cs_n", "R17", 8, "flash"),
    # the console and /CORE_RESET go through the Si8642 (U4); the channels
    # are in docs/board_pins.md.  The three balls can swap with each other.
    ("uart_rx",    "N15", 8, "in"),   # U4 B1 (forward), from RP2354A GPIO 8
    ("uart_tx",    "N16", 8, "out"),  # U4 B4 (reverse), to RP2354A GPIO 11
    ("core_rst_n", "N17", 8, "in"),   # U4 B2 (forward), from RP2354A GPIO 9
    ("led[0]",     "M18", 8, "out"),
    ("led[1]",     "R16", 8, "out"),
    # --- DDR3L, banks 3 and 6 at 1.35 V ----------------------------------
    # bank 3, columns 1 to 4 (low y): both byte lanes.  Each lane is in the
    # DQS group of its DQS pair: DQS32 (F2/G1) and DQS44 (K2/L1).
    ("ddr_dqs_p[0]", "F2", 3, "ddrd"),
    ("ddr_dq[0]", "F1", 3, "ddr"), ("ddr_dq[1]", "H1", 3, "ddr"),
    ("ddr_dq[2]", "H2", 3, "ddr"), ("ddr_dq[3]", "J2", 3, "ddr"),
    ("ddr_dq[4]", "F3", 3, "ddr"), ("ddr_dq[5]", "G3", 3, "ddr"),
    ("ddr_dq[6]", "H3", 3, "ddr"), ("ddr_dq[7]", "J3", 3, "ddr"),
    ("ddr_dm[0]", "F4", 3, "ddr"),
    ("ddr_dqs_p[1]", "K2", 3, "ddrd"),
    ("ddr_dq[8]",  "K1", 3, "ddr"), ("ddr_dq[9]",  "M1", 3, "ddr"),
    ("ddr_dq[10]", "N1", 3, "ddr"), ("ddr_dq[11]", "M2", 3, "ddr"),
    ("ddr_dq[12]", "N2", 3, "ddr"), ("ddr_dq[13]", "K3", 3, "ddr"),
    ("ddr_dq[14]", "L3", 3, "ddr"), ("ddr_dq[15]", "M3", 3, "ddr"),
    ("ddr_dm[1]",  "N3", 3, "ddr"),
    ("ddr_reset_n", "G4", 3, "ddr"),
    # bank 6, columns 15 to 18 (high y): address, command and CK
    ("ddr_clk_p", "G18", 6, "ddrd"),
    ("ddr_a[0]",  "F18", 6, "ddr"), ("ddr_a[1]",  "F17", 6, "ddr"),
    ("ddr_a[2]",  "F16", 6, "ddr"), ("ddr_a[3]",  "F15", 6, "ddr"),
    ("ddr_a[4]",  "G16", 6, "ddr"), ("ddr_a[5]",  "G15", 6, "ddr"),
    ("ddr_a[6]",  "H18", 6, "ddr"), ("ddr_a[7]",  "H16", 6, "ddr"),
    ("ddr_a[8]",  "J18", 6, "ddr"), ("ddr_a[9]",  "J17", 6, "ddr"),
    ("ddr_a[10]", "J16", 6, "ddr"), ("ddr_a[11]", "K18", 6, "ddr"),
    ("ddr_a[12]", "K16", 6, "ddr"), ("ddr_a[13]", "K15", 6, "ddr"),
    ("ddr_ba[0]", "L18", 6, "ddr"), ("ddr_ba[1]", "L16", 6, "ddr"),
    ("ddr_ba[2]", "L15", 6, "ddr"),
    ("ddr_ras_n", "D18", 6, "ddr"), ("ddr_cas_n", "D17", 6, "ddr"),
    ("ddr_we_n",  "C18", 6, "ddr"),
    ("ddr_cs_n",  "K17", 6, "ddr"), ("ddr_cke",   "M16", 6, "ddr"),
    ("ddr_odt",   "M17", 6, "ddr"),
]

# The balls that the design leaves free, so that a later change has room.
# VREF balls: bank 3 uses J1 (VREF1_3) for the DQ inputs; bank 6 has only
# outputs and leaves H15 (VREF1_6) free.
VREF = {"J1": 3}

IOTYPE = {"in": "LVCMOS33", "out": "LVCMOS33", "io": "LVCMOS33",
          "clk": "LVCMOS33", "flash": "LVCMOS33",
          "ddr": "SSTL135_I", "ddrd": "SSTL135D_I"}

ROWS = "ABCDEFGHJKLMNPRTUV"


def ring(ball):
    """0 = the outer ring of the 18 x 18 grid."""
    r, c = ROWS.index(ball[0]), int(ball[1:]) - 1
    return min(r, c, 17 - r, 17 - c)


def check(path):
    balls = {}
    with open(path, encoding="utf-8") as f:
        hdr = None
        for line in csv.reader(f):
            if line and line[0] == "PAD":
                hdr = line
                continue
            if hdr and line and line[0] and not line[0].startswith("#"):
                d = dict(zip(hdr, line))
                if d.get("CSFBGA285", "-") not in ("-", ""):
                    balls[d["CSFBGA285"]] = d
    err = []
    seen = {}
    dqs_group = {}
    for sig, ball, bank, kind in PINS:
        d = balls.get(ball)
        if d is None:
            err.append(f"{sig}: no ball {ball}")
            continue
        if ball in seen:
            err.append(f"{sig}: ball {ball} also has {seen[ball]}")
        seen[ball] = sig
        if d["Bank"] != str(bank):
            err.append(f"{sig}: {ball} is in bank {d['Bank']}, not {bank}")
        fn = d["Pin/Ball Function"]
        if not (fn[:2] in ("PL", "PR", "PT", "PB") and fn[2:3].isdigit()):
            err.append(f"{sig}: {ball} is {fn}, not a user I/O")
        if kind == "clk" and "PCLK" not in d["Dual Function"]:
            err.append(f"{sig}: {ball} is not a PCLK ball")
        if kind == "ddrd" and not d["Differential"].startswith("True_OF"):
            err.append(f"{sig}: {ball} is not the true ball of a pair")
        if kind in ("ddr", "ddrd") and bank not in (3, 6):
            err.append(f"{sig}: DDR3L signal outside banks 3 and 6")
        if kind not in ("ddr", "ddrd") and bank in (3, 6):
            err.append(f"{sig}: 3.3 V signal in a 1.35 V bank")
        if ball in VREF:
            err.append(f"{sig}: {ball} is the VREF ball of its bank")
        if d["Dual Function"].endswith("_IN") and "GPLL" in d["Dual Function"]:
            pass   # PLL inputs on all densities; plain I/O is fine
        if sig.startswith(("ddr_dq[", "ddr_dm[", "ddr_dqs_p[")):
            lane = (int(sig.split("[")[1].rstrip("]")) // 8
                    if sig.startswith("ddr_dq[") else int(sig.split("[")[1].rstrip("]")))
            grp = d["DQS"].replace("RDQSN", "").replace("RDQS", "").replace("RDQ", "")
            dqs_group.setdefault(lane, set()).add(grp)
    for lane, g in dqs_group.items():
        if len(g) != 1:
            err.append(f"byte lane {lane} uses DQS groups {sorted(g)}")
    # the complement of each differential pair must be free
    for sig, ball, bank, kind in PINS:
        if kind == "ddrd":
            comp = None
            pio = balls[ball]["Differential"].split("True_OF_")[1]
            for b, d in balls.items():
                if d["Pin/Ball Function"] == pio:
                    comp = b
            if comp in seen:
                err.append(f"{sig}: complement ball {comp} has {seen[comp]}")
    flash = {"flash_d[0]": "D0/MOSI", "flash_d[1]": "D1/MISO", "flash_d[2]": "D2",
             "flash_d[3]": "D3", "flash_cs_n": "SN/CSN"}
    for sig, ball, bank, kind in PINS:
        if sig in flash and not balls[ball]["Dual Function"].startswith(flash[sig]):
            err.append(f"{sig}: {ball} is {balls[ball]['Dual Function']}")
    used = set(seen) | set(VREF)
    for sig, ball, bank, kind in PINS:          # the implied complement balls
        if kind == "ddrd":
            pio = balls[ball]["Differential"].split("True_OF_")[1]
            used |= {b for b, d in balls.items() if d["Pin/Ball Function"] == pio}
    def user_io(fn):
        return fn[:2] in ("PL", "PR", "PT", "PB") and fn[2:3].isdigit()
    free = sorted((b for b, d in balls.items()
                   if user_io(d["Pin/Ball Function"]) and b not in used),
                  key=lambda b: (ROWS.index(b[0]), int(b[1:])))
    return err, free


def write_lpf(path):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# SPDX-License-Identifier: GPL-3.0-or-later\n")
        f.write("# Written by make_lpf.py.  Do not edit; change make_lpf.py.\n")
        f.write("# ECP5 csfBGA285 (MG285): one file for the LFE5U-12F to -85F.\n\n")
        f.write('LOCATE COMP "clk" SITE "B10";\n')
        f.write('FREQUENCY PORT "clk" 20 MHZ;\n')
        f.write('FREQUENCY PORT "clk25" 25 MHZ;\n\n')
        for sig, ball, bank, kind in PINS:
            if sig == "clk":
                pass
            else:
                f.write(f'LOCATE COMP "{sig}" SITE "{ball}";\n')
            extra = ""
            if kind in ("in", "clk"):
                extra = " PULLMODE=UP"
            if kind in ("out", "io"):
                extra = " DRIVE=8 SLEWRATE=FAST"
            f.write(f'IOBUF PORT "{sig}" IO_TYPE={IOTYPE[kind]}{extra};\n')


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "z80r_mg285.lpf")
    write_lpf(out)
    print("wrote", out, "with", len(PINS), "signals")
    if "--check" in sys.argv:
        err, free = check(sys.argv[sys.argv.index("--check") + 1])
        for e in err:
            print("ERROR:", e)
        print("free user I/O balls:", len(free), " ".join(free))
        if err:
            sys.exit(1)
    if "--rings" in sys.argv:
        by = {}
        for sig, ball, bank, kind in PINS:
            by.setdefault(ring(ball), []).append(f"{sig}={ball}")
        for k in sorted(by):
            print(f"ring {k + 1}: {len(by[k])} signals")


if __name__ == "__main__":
    main()
