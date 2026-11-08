#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Make the program of the DRAM init sequencer (z80r_dram_init.sv) from the
headers that litedram_gen writes.

    python3 make_init.py GENERATED_DIR -o init.memh [--level] [--phy-base HEX]

GENERATED_DIR holds csr.h and sdram_phy.h of the core.  The program does
what the LiteX BIOS does in sdram_init(), with no CPU:

  1. each step of init_sequence() in sdram_phy.h: a CSR write, or a delay
     (cdelay(n) becomes 4 * n system clocks)
  2. the DFII control register to DFII_CONTROL_SEL: the controller drives
     the DRAM from then on
  3. with --level: the read leveling of the ECP5 PHY (one LVL step; the
     sequencer does the work, through the native port)
  4. init_done to 1

Each line of the output is one 64-bit step, in hex: op (4 bits), 12 bits of
0, the CSR word address (16 bits), and a 32-bit value.

  op 0  end
  op 1  write the value to the CSR
  op 2  wait the value in system clocks
  op 3  read leveling; the address is the DLY_SEL register of the PHY, and
        the six registers after it must be in the order of the ECP5 PHY

--phy-base gives the LVL step another PHY address, for a bench whose core
has no PHY registers (the simulation core).  --delay-div makes each delay
shorter, for a bench only: the DRAM model of the simulation core does not
check the init timing.
"""
import argparse
import os
import re
import sys

OP_END, OP_WR, OP_DLY, OP_LVL = 0, 1, 2, 3
PHY_REGS = ["DDRPHY_DLY_SEL", "DDRPHY_RDLY_DQ_RST", "DDRPHY_RDLY_DQ_INC",
            "DDRPHY_RDLY_DQ_BITSLIP_RST", "DDRPHY_RDLY_DQ_BITSLIP",
            "DDRPHY_BURSTDET_CLR", "DDRPHY_BURSTDET_SEEN"]


class InitError(Exception):
    pass


def read_csr(path):
    """csr.h -> {NAME: byte address} for each CSR_<NAME>_ADDR."""
    base = 0
    addrs = {}
    with open(path) as f:
        for line in f:
            m = re.match(r"#define CSR_BASE (0x[0-9a-fA-F]+)L?", line)
            if m:
                base = int(m.group(1), 16)
            m = re.match(r"#define CSR_(\w+)_ADDR \(CSR_BASE \+ (0x[0-9a-fA-F]+)L?\)", line)
            if m:
                addrs[m.group(1)] = base + int(m.group(2), 16)
    if not addrs:
        raise InitError("%s: no CSR addresses" % path)
    return addrs


def read_phy(path):
    """sdram_phy.h -> ({MACRO: value}, [the lines of init_sequence()])."""
    with open(path) as f:
        text = f.read()
    defs = {}
    for m in re.finditer(r"^#define (\w+) (0x[0-9a-fA-F]+|\d+)\s*$", text, re.M):
        defs[m.group(1)] = int(m.group(2), 0)
    m = re.search(r"static inline void init_sequence\(void\)\s*\{(.*?)\n\}", text, re.S)
    if not m:
        raise InitError("%s: no init_sequence()" % path)
    body = [ln.strip() for ln in m.group(1).split("\n")]
    return defs, [ln for ln in body if ln and not ln.startswith("/*")]


def value(expr, defs):
    """A C expression of numbers and DFII_ macros joined by |."""
    total = 0
    for term in expr.split("|"):
        term = term.strip()
        if re.fullmatch(r"0x[0-9a-fA-F]+|\d+", term):
            total |= int(term, 0)
        elif term in defs:
            total |= defs[term]
        else:
            raise InitError("unknown term %r in %r" % (term, expr))
    return total


def program(csr, defs, lines, level, phy_base, delay_div=1):
    def adr(name):
        if name not in csr:
            raise InitError("no CSR %s in csr.h" % name)
        return csr[name] >> 2

    steps = []
    for ln in lines:
        m = re.fullmatch(r"sdram_dfii_(\w+)_write\((.*)\);", ln)
        if m:
            steps.append((OP_WR, adr("SDRAM_DFII_" + m.group(1).upper()), value(m.group(2), defs)))
            continue
        m = re.fullmatch(r"command_p(\d)\((.*)\);", ln)
        if m:
            p = m.group(1)
            steps.append((OP_WR, adr("SDRAM_DFII_PI%s_COMMAND" % p), value(m.group(2), defs)))
            steps.append((OP_WR, adr("SDRAM_DFII_PI%s_COMMAND_ISSUE" % p), 1))
            continue
        m = re.fullmatch(r"cdelay\((\d+)\);", ln)
        if m:
            steps.append((OP_DLY, 0, max(1, 4 * int(m.group(1)) // delay_div)))
            continue
        raise InitError("init_sequence(): a line that the program cannot do: %r" % ln)

    steps.append((OP_WR, adr("SDRAM_DFII_CONTROL"), defs["DFII_CONTROL_SEL"]))
    if level:
        if phy_base is None:
            for i, name in enumerate(PHY_REGS):
                if adr(name) != adr(PHY_REGS[0]) + i:
                    raise InitError("the PHY registers are not in the order of the ECP5 PHY")
            base = adr(PHY_REGS[0])
        else:
            base = phy_base >> 2
        steps.append((OP_LVL, base, 0))
    steps.append((OP_WR, adr("DDRCTRL_INIT_DONE"), 1))
    steps.append((OP_END, 0, 0))
    return steps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("generated", help="the folder with csr.h and sdram_phy.h")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--level", action="store_true", help="add the read leveling step")
    ap.add_argument("--phy-base", help="the byte address of the PHY registers for --level, in hex")
    ap.add_argument("--pad", type=int, default=64,
                    help="end steps up to this count: NSTEPS of z80r_dram_init (default 64)")
    ap.add_argument("--delay-div", type=int, default=1,
                    help="divide each delay, for a bench only (the DRAM model has no timing)")
    a = ap.parse_args(argv)
    try:
        csr = read_csr(os.path.join(a.generated, "csr.h"))
        defs, lines = read_phy(os.path.join(a.generated, "sdram_phy.h"))
        steps = program(csr, defs, lines, a.level,
                        int(a.phy_base, 16) if a.phy_base else None, a.delay_div)
    except (InitError, OSError) as e:
        ap.error(str(e))
    if len(steps) > a.pad:
        ap.error("%d steps, more than --pad %d" % (len(steps), a.pad))
    with open(a.output, "w") as f:
        for op, ad, v in steps + [(OP_END, 0, 0)] * (a.pad - len(steps)):
            f.write("%016x\n" % (op << 60 | ad << 32 | v))
    print("%s: %d steps, %d CSR writes, %d delays (%d clocks), leveling %s"
          % (a.output, len(steps), sum(s[0] == OP_WR for s in steps),
             sum(s[0] == OP_DLY for s in steps), sum(s[2] for s in steps if s[0] == OP_DLY),
             "on" if a.level else "off"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
