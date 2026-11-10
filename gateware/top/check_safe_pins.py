#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Check the pad cells of the emergency bitstream in a nextpnr JSON file.

usage: check_safe_pins.py build/safe-85k.pnr.json

The simulation of z80r_safe_core cannot see what the tools do with a
constant z.  yosys turns "assign d = 8'hzz" into a BIDIR pad with T not
connected and I = GND, and nextpnr then drives the ball low.  This check
reads the pad cells (TRELLIS_IO) after place and route:

- A ball that must float (d, sram_d, flash_d) must be an INPUT pad, or a
  BIDIR pad with T tied to VCC.  An OUTPUT pad, or a BIDIR pad with T not
  tied to VCC, drives the ball: this is an error.
- A ball that must be high (the translator enables and DIR pins, the bus
  strobes, the SRAM and flash selects, the UART output) must be an OUTPUT
  pad with I tied to VCC.
Exit status: 0 for pass, 1 for fail.
"""
import json
import re
import sys

FLOAT = [("d", 8), ("sram_d", 8), ("flash_d", 4)]
HIGH = ["aoe_n", "doe_n", "coe_n", "soe_n", "adir", "ddir", "mreq_n", "iorq_n",
        "rd_n", "wr_n", "m1_n", "rfsh_n", "halt_n", "busak_n", "flash_cs_n",
        "sram_ce_n", "sram_oe_n", "sram_we_n", "uart_tx"]


def main(path):
    with open(path, encoding="utf-8") as f:
        mod = next(iter(json.load(f)["modules"].values()))
    vcc = set(mod["netnames"]["$PACKER_VCC_NET"]["bits"])
    pads = {re.sub(r"\$tr_io$", "", n): c for n, c in mod["cells"].items()
            if c["type"] == "TRELLIS_IO"}
    errors = []
    count = 0

    def pin(name, port):
        bits = pads[name]["connections"][port]
        return bits[0] if bits else None

    for base, width in FLOAT:
        for i in range(width):
            name = f"{base}[{i}]"
            count += 1
            if name not in pads:
                errors.append(f"{name}: no pad cell")
                continue
            d = pads[name]["parameters"]["DIR"]
            if d == "INPUT":
                continue
            if d == "BIDIR" and pin(name, "T") in vcc:
                continue
            errors.append(f"{name}: DIR={d}, T={pin(name, 'T')}: the ball is driven")
    for name in HIGH:
        count += 1
        if name not in pads:
            errors.append(f"{name}: no pad cell")
            continue
        d = pads[name]["parameters"]["DIR"]
        if d != "OUTPUT" or pin(name, "I") not in vcc:
            errors.append(f"{name}: DIR={d}, I={pin(name, 'I')}: not an output tied to VCC")
    for e in errors:
        print("FAIL", e)
    if errors:
        print(f"FAIL check_safe_pins: {len(errors)} of {count} balls wrong")
        return 1
    print(f"PASS check_safe_pins: {count} balls ({sum(w for _, w in FLOAT)} float, {len(HIGH)} high)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
