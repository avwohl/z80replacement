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

Orientation on the board (hardware/placement_study): row A faces the SRAM
and the translators (+x), row V faces the isolators (-x), column 1 faces
socket pins 1 to 20 (low y) and column 18 faces pins 21 to 40 (high y).
This is the footprint turned 90 degrees on the top side.
"""
import csv
import os
import sys

# signal, ball, bank, kind.  kind: in, out, io (3.3 V LVCMOS), clk (3.3 V
# clock input on a PCLK ball), flash (bank 8 configuration ball, used by the
# design after configuration too).  All banks are at 3.3 V.
PINS = [
    # --- Z80 bus, through the translators -------------------------------
    # The order of the balls comes from hardware/pcb/pin_swap.py: few
    # crossings between the escape of U1 and the pins of the translators
    # (docs/pcb.md).  Each ball of banks 0, 1, 2 and 7 can carry each
    # of these signals, but CLK and CLK25 must stay on their PCLK balls.
    # the banks 0, 1, 2 and 7 (the bank of each ball is the bank of the Lattice
    # pinout file; checked by --check)
    ("d[2]",   "C15",   7, "io"), ("a[13]",  "A15",   7, "out"),
    ("a[8]",   "A11",   0, "out"), ("d[3]",   "B11",   0, "io"),
    ("a[10]",  "A13",   7, "out"), ("d[7]",   "B17",   7, "io"),
    ("mreq_n", "C1",   2, "out"), ("doe_n",  "B18",   7, "out"),
    ("a[11]",  "B12",   7, "out"), ("aoe_n",  "A10",   0, "out"),
    ("coe_n",  "D3",   2, "out"), ("ddir",   "D15",   7, "out"),
    ("d[4]",   "B15",   7, "io"), ("a[14]",  "C12",   7, "out"),
    ("a[12]",  "B13",   7, "out"), ("a[9]",   "A12",   7, "out"),
    ("d[1]",   "C17",   7, "io"), ("iorq_n", "C2",   2, "out"),
    ("d[0]",   "A17",   7, "io"), ("d[5]",   "A16",   7, "io"),
    ("rd_n",   "B2",  2, "out"), ("adir",   "D4",  2, "out"),
    ("a[4]",   "B7",  2, "out"), ("a[3]",   "C7",  2, "out"),
    ("reset_n", "C3",  2, "in"), ("a[2]",   "C6",  2, "out"),
    ("a[5]",   "A6",  2, "out"), ("a[6]",   "A7",  2, "out"),
    ("int_n",  "B4",  2, "in"), ("rfsh_n", "A4",  2, "out"),
    ("a[1]",   "C11",  0, "out"), ("a[7]",   "A8",  1, "out"),
    ("nmi_n",  "C4",  2, "in"), ("m1_n",   "A3",  2, "out"),
    ("busrq_n", "D1",  2, "in"), ("d[6]",   "C10",  0, "io"),
    ("busak_n", "A2",  2, "out"),
    # banks 0 and 1, the middle of row A, and the 25 MHz oscillator
    ("halt_n", "C16",   7, "out"),
    ("clk25",  "A9",   1, "clk"),  # PCLKT1_0, from X1
    ("wr_n",   "D2",  2, "out"), ("a[0]",   "B6",  2, "out"),
    ("clk",    "B10",  0, "clk"),  # PCLKT0_0, from the CLK buffer U16
    ("wait_n", "B1",  2, "in"), ("soe_n",  "D13",  7, "out"),
    ("a[15]",  "C13",  7, "out"),
    # --- bank 8: the configuration flash, and slow signals ---------------
    ("flash_d[0]", "U18", 8, "flash"), ("flash_d[1]", "T18", 8, "flash"),
    ("flash_d[2]", "R18", 8, "flash"), ("flash_d[3]", "N18", 8, "flash"),
    ("flash_cs_n", "U17", 8, "flash"),   # CSSPIN: the master SPI chip select
    # the console and /CORE_RESET go through the Si8642 (U4); the channels
    # are in docs/board_pins.md.  The three balls can swap with each other.
    ("uart_rx",    "N15", 8, "in"),   # U4 B1 (forward), from RP2354A GPIO 8
    ("uart_tx",    "N16", 8, "out"),  # U4 B4 (reverse), to RP2354A GPIO 11
    ("core_rst_n", "N17", 8, "in"),   # U4 B2 (forward), from RP2354A GPIO 9
    ("led[0]",     "M18", 8, "out"),
    ("led[1]",     "R16", 8, "out"),
    # --- SRAM (U5, 2M x 8, 3.3 V), banks 3 and 6 at 3.3 V ------------------
    # The SRAM uses 32 of the balls that the DDR3L used (docs/memory.md).
    # The balls of the DDR3L exits that had no hop are free now.  Each
    # address ball can carry each address bit and each data ball each
    # data bit: the order comes from hardware/pcb/pin_swap.py.
    # the banks 3 and 6 (the pin swap mixed them)
    ("sram_d[0]", "H2", 3, "io"), ("sram_d[1]", "J3", 3, "io"),
    ("sram_d[2]", "F3", 3, "io"), ("sram_d[3]", "K1", 3, "io"),
    ("sram_d[4]", "M2", 3, "io"), ("sram_d[5]", "M1", 3, "io"),
    ("sram_d[6]", "N1", 3, "io"), ("sram_d[7]", "F2", 3, "io"),
    ("sram_a[0]", "L15", 6, "out"), ("sram_a[1]", "F15", 6, "out"),
    ("sram_a[2]", "L3", 3, "out"), ("sram_a[3]", "K15", 6, "out"),
    ("sram_a[4]", "G4", 3, "out"), ("sram_a[5]", "K16", 6, "out"),
    ("sram_a[6]", "H3", 3, "out"), ("sram_a[7]", "K3", 3, "out"),
    ("sram_a[8]", "G16", 6, "out"), ("sram_a[9]", "C18", 6, "out"),
    ("sram_a[10]", "M16", 6, "out"), ("sram_a[11]", "H1", 3, "out"),
    ("sram_a[12]", "G15", 6, "out"), ("sram_a[13]", "L16", 6, "out"),
    ("sram_a[14]", "F16", 6, "out"), ("sram_a[15]", "N2", 3, "out"),
    ("sram_a[16]", "M3", 3, "out"), ("sram_a[17]", "K17", 6, "out"),
    ("sram_a[18]", "D18", 6, "out"), ("sram_a[19]", "D17", 6, "out"),
    ("sram_a[20]", "G1", 3, "out"), ("sram_ce_n", "N3", 3, "out"),
    ("sram_oe_n", "M17", 6, "out"), ("sram_we_n", "G3", 3, "out"),
]

# The balls that the design leaves free, so that a later change has room.
# The VREF balls J1 (VREF1_3) and H15 (VREF1_6) are free: no bank uses a
# reference voltage since the SRAM replaced the DDR3L.
VREF = {}

IOTYPE = {"in": "LVCMOS33", "out": "LVCMOS33", "io": "LVCMOS33",
          "clk": "LVCMOS33", "flash": "LVCMOS33"}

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
        if ball in VREF:
            err.append(f"{sig}: {ball} is the VREF ball of its bank")
        if d["Dual Function"].endswith("_IN") and "GPLL" in d["Dual Function"]:
            pass   # PLL inputs on all densities; plain I/O is fine
    flash = {"flash_d[0]": "D0/MOSI", "flash_d[1]": "D1/MISO", "flash_d[2]": "D2",
             "flash_d[3]": "D3", "flash_cs_n": "CSSPIN"}
    # flash_cs_n is on CSSPIN (HOLDN/DI/BUSY/CSSPIN/CEN): the ECP5 drives this
    # ball as the chip select when it loads from the flash (master SPI).
    # Until 11 November 2026 this check asked for SN/CSN (ball R17), which is
    # the chip select INPUT of the slave SPI mode: the FPGA could not load.
    for sig, ball, bank, kind in PINS:
        if sig in flash and flash[sig] not in balls[ball]["Dual Function"].split("/")                 and not balls[ball]["Dual Function"].startswith(flash[sig]):
            err.append(f"{sig}: {ball} is {balls[ball]['Dual Function']}")
    used = set(seen) | set(VREF)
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
