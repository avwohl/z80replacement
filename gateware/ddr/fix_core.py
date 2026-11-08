#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Patch the Verilog that litedram_gen writes, for yosys and nextpnr-ecp5.

    python3 fix_core.py build/litedram/gateware/litedram_core.v

1. The DQ and DQS ports: Migen declares them "input", but the core drives
   them through its own TRELLIS_IO buffers.  As a submodule they must be
   inout.
2. Assign lines that the generator writes twice, word for word: yosys sees
   two drivers on each bit.  The second copy goes.
3. The FD1S3BX flip-flops of the reset synchronizers (AsyncResetSynchronizer):
   with Yosys 0.70+344 and nextpnr-ecp5 0.11.1-88, nextpnr stops in the
   packer on these flip-flops with an asynchronous set ("$PACKER_GND_NET ...
   connected to incorrect net").  Each one becomes a flip-flop with a
   synchronous set and a power-up value of 1.  The set then needs a clock:
   the PLL clocks run while the PLL locks, and the power-up value holds the
   reset until then.  docs/ddr3.md lists this as an open item.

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


def fix(text):
    for old, new in PORTS:
        if text.count(old) != 1:
            raise SystemExit("fix_core: port line not found: " + old)
        text = text.replace(old, new)

    out, prev, dups = [], None, 0
    for line in text.split("\n"):
        if line.startswith("assign ") and line == prev:
            dups += 1
            continue
        out.append(line)
        prev = line
    text = "\n".join(out)

    def ff(m):
        name, ck, d, pd, q = m.groups()
        return ("// %s: FD1S3BX as a flip-flop with an asynchronous set (fix_core.py)\n"
                "wire %s_pd = %s;\n"
                "always @(posedge %s) if (%s_pd) %s <= 1'b1; else %s <= %s;\n"
                % (name, name, pd, ck, name, q, q, d))
    text, nff = FD.subn(ff, text)
    if nff == 0:
        raise SystemExit("fix_core: no FD1S3BX instance found")
    # The Q nets of the old instances are wires; an always block needs regs.
    for q in re.findall(r"^always @\(posedge \w+\) if \(FD1S3BX\w*_pd\) (\w+) <=", text, flags=re.M):
        text, n = re.subn(r"^wire(\s+)%s;" % re.escape(q), r"reg\1%s = 1'b1;" % q, text, count=1, flags=re.M)
        if n != 1:
            raise SystemExit("fix_core: no wire declaration for " + q)
    return text, dups, nff


def main():
    path = sys.argv[1]
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read().replace("\r\n", "\n")    # the generator writes CRLF on Windows
    text, dups, nff = fix(text)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("fix_core: %s: 2 ports inout, %d duplicate assigns removed, %d FD1S3BX replaced"
          % (path, dups, nff))


if __name__ == "__main__":
    main()
