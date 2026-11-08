#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Patch the Verilog that litedram_gen writes, for yosys, nextpnr-ecp5 and iverilog.

    python3 fix_core.py build/litedram/gateware/litedram_core.v
    python3 fix_core.py --sim build/litedram_sim/gateware/litedram_sim.v

1. The DQ and DQS ports: Migen declares them "input", but the core drives
   them through its own TRELLIS_IO buffers.  As a submodule they must be
   inout.  (Not with --sim: the simulation core has no DRAM ports.)
2. Assign lines that the generator writes twice, word for word: yosys sees
   two drivers on each bit.  The second copy goes.
3. The FD1S3BX flip-flops of the reset synchronizers (AsyncResetSynchronizer):
   with Yosys 0.70+344 and nextpnr-ecp5 0.11.1-88, nextpnr stops in the
   packer on these flip-flops with an asynchronous set ("$PACKER_GND_NET ...
   connected to incorrect net").  Each one becomes a flip-flop with a
   synchronous set and a power-up value of 1.  The set then needs a clock:
   the PLL clocks run while the PLL locks, and the power-up value holds the
   reset until then.  docs/ddr3.md lists this as an open item.  (Not with
   --sim: the simulation core has no FD1S3BX.)
4. The combinational blocks: litedram_gen builds with regular_comb=False, so
   Migen writes each "always @(*)" block with nonblocking assignments.
   Verilator accepts that, but iverilog then sees the next-state values one
   delta late, and the wishbone-to-CSR bridge takes the address of a write
   without its data.  The assignments of these blocks become blocking, as
   regular_comb=True writes them.  Synthesis gives the same logic either way.
   With --sim, each block also becomes always_comb (SystemVerilog), which
   runs once at time 0, as Verilator does: an always @(*) block whose inputs
   keep their start values never runs, and its outputs keep wrong start
   values (the idle state of the wishbone-to-CSR bridge, for example).

The script changes the file in place and fails if a change does not apply.
"""
import re
import sys

PORTS = [("input  wire   [15:0] ddram_dq,", "inout  wire   [15:0] ddram_dq,"),
         ("input  wire    [1:0] ddram_dqs_p,", "inout  wire    [1:0] ddram_dqs_p,")]

FD = re.compile(r"^FD1S3BX (\w+)\(\n"
                r"\t// Inputs\.\n"
                r"\t\.CK \((.+)\),\n"
                r"\t\.D  \((.+)\),\n"
                r"\t\.PD \((.+)\),\n"
                r"\n"
                r"\t// Outputs\.\n"
                r"\t\.Q  \((.+)\)\n"
                r"\);\n", re.M)

# an assignment statement: the target, then "<=" (not a "<=" inside an
# expression, which follows other text on the line)
NBA = re.compile(r"^(\s*[A-Za-z_][\w$]*(?:\[[^\]]*\])*\s*)<=(\s)")


def fix_ports(text):
    for old, new in PORTS:
        if text.count(old) != 1:
            raise SystemExit("fix_core: port line not found: " + old)
        text = text.replace(old, new)
    return text


def fix_dups(text):
    out, prev, dups = [], None, 0
    for line in text.split("\n"):
        if line.startswith("assign ") and line == prev:
            dups += 1
            continue
        out.append(line)
        prev = line
    return "\n".join(out), dups


def fix_fd(text):
    def ff(m):
        name, ck, d, pd, q = m.groups()
        return ("// %s: FD1S3BX as a flip-flop with a synchronous set (fix_core.py)\n"
                "wire %s_pd = %s;\n"
                "always @(posedge %s) if (%s_pd) %s <= 1'b1; else %s <= %s;\n"
                % (name, name, pd, ck, name, q, q, d))
    text, nff = FD.subn(ff, text)
    if nff == 0:
        raise SystemExit("fix_core: no FD1S3BX instance found")
    # The Q nets of the old instances are wires; an always block needs regs.
    for q in re.findall(r"^always @\(posedge \w+\) if \(FD1S3BX\w*_pd\) (\w+) <=", text, flags=re.M):
        text, n = re.subn(r"^wire(\s+)%s;" % re.escape(q), r"reg\1%s = 1'b1;" % q, text,
                          count=1, flags=re.M)
        if n != 1:
            raise SystemExit("fix_core: no wire declaration for " + q)
    return text, nff


def fix_comb(text, sim):
    """Blocking assignments in each always @(*) block (top-level "end" closes it).

    With sim, each block also becomes always_comb, which runs once at time 0.
    An always @(*) block first runs when an input changes: a block whose
    inputs keep their start values (the idle state of an FSM, for example)
    then keeps the start values of its outputs, which can be wrong.
    """
    out, in_comb, nblocks, nlines = [], False, 0, 0
    for line in text.split("\n"):
        if line == "always @(*) begin":
            in_comb = True
            nblocks += 1
            if sim:
                line = "always_comb begin"
        elif in_comb and line == "end":
            in_comb = False
        elif in_comb:
            new = NBA.sub(r"\1=\2", line, count=1)
            if new != line:
                nlines += 1
            line = new
        out.append(line)
    if in_comb or nblocks == 0:
        raise SystemExit("fix_core: the always @(*) blocks do not have the expected form")
    return "\n".join(out), nblocks, nlines


def main():
    args = sys.argv[1:]
    sim = "--sim" in args
    args = [a for a in args if a != "--sim"]
    if len(args) != 1:
        raise SystemExit(__doc__)
    path = args[0]
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read().replace("\r\n", "\n")    # the generator writes CRLF on Windows
    notes = []
    if not sim:
        text = fix_ports(text)
        notes.append("2 ports inout")
    text, dups = fix_dups(text)
    notes.append("%d duplicate assigns removed" % dups)
    if not sim:
        text, nff = fix_fd(text)
        notes.append("%d FD1S3BX replaced" % nff)
    text, nblocks, nlines = fix_comb(text, sim)
    notes.append("%d lines blocking in %d always @(*) blocks" % (nlines, nblocks))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("fix_core: %s: %s" % (path, ", ".join(notes)))


if __name__ == "__main__":
    main()
