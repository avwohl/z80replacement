#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Check the schematic: ERC, and the netlist against the model and against
the other sources of the pin assignment.

    python check_sch.py

1. kicad-cli ERC: no errors.  (Warnings are listed; the bidirectional
   spare pins on GND give pin_to_pin warnings.)
2. kicad-cli exports the netlist.  Each pin of model.json (make_sch.py) is
   on the net of the model, and each pin with no net is on no net with
   other pins.
3. Each signal of gateware/top/make_lpf.py is on its ECP5 ball.
4. Each row of the table in docs/board_pins.md: the RP2354A pin, the
   isolator side 1 pin, the isolator side 2 pin and the ECP5 ball are on
   the nets that the row gives.
5. No net has only one pin.

The last line is PASS or FAIL.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "gateware", "top"))
import kisexp as S  # noqa: E402
import make_lpf  # noqa: E402
from make_sch import net as lpf_net  # noqa: E402

KICAD = os.environ.get("KICAD_DIR") or os.path.join(
    os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0")
CLI = os.path.join(KICAD, "bin", "kicad-cli.exe" if os.name == "nt" else "kicad-cli")

fails = []


def fail(msg):
    if len(fails) < 40:
        print("  FAIL: " + msg)
    fails.append(msg)


def main():
    os.makedirs(os.path.join(HERE, "build"), exist_ok=True)
    sch = os.path.join(HERE, "z80r.kicad_sch")
    erc = os.path.join(HERE, "build", "erc.json")
    netf = os.path.join(HERE, "build", "z80r.net")
    subprocess.run([CLI, "sch", "erc", "--format", "json", "-o", erc, sch],
                   check=True, capture_output=True)
    subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", netf, sch],
                   check=True, capture_output=True)

    # 1. ERC
    with open(erc) as f:
        report = json.load(f)
    kinds = {}
    for s in report["sheets"]:
        for v in s["violations"]:
            kinds.setdefault((v["severity"], v["type"]), []).append(
                (s["path"], [i.get("description") for i in v.get("items", [])]))
    for (sev, typ), items in sorted(kinds.items()):
        print("ERC %s %s: %d" % (sev, typ, len(items)))
        if sev == "error":
            for path, desc in items[:10]:
                fail("ERC %s on %s: %s" % (typ, path, desc))

    # 2. the netlist against the model
    with open(netf, encoding="utf-8") as f:
        nl = S.parse(f.read())
    pin_net, net_pins = {}, {}
    for n in S.findall(S.find(nl, "nets"), "net"):
        name = S.find(n, "name")[1]
        nodes = [(S.find(x, "ref")[1], S.find(x, "pin")[1]) for x in S.findall(n, "node")]
        net_pins[name] = nodes
        for rp in nodes:
            pin_net[rp] = name
    with open(os.path.join(HERE, "model.json")) as f:
        model = json.load(f)
    npins = 0
    for ref, pins in model.items():
        if ref.startswith("#"):
            continue
        for pin, want in pins.items():
            npins += 1
            got = pin_net.get((ref, pin))
            if want is None:
                if got is not None and len(net_pins[got]) > 1 and not got.startswith("unconnected-"):
                    fail("%s pin %s: no net in the model, but on %s" % (ref, pin, got))
            elif got != want:
                fail("%s pin %s: net %s, the model has %s" % (ref, pin, got, want))

    # 3. make_lpf.py
    for sig, ball, bank, kind in make_lpf.PINS:
        want = lpf_net(sig)
        got = pin_net.get(("U1", ball))
        if got != want:
            fail("make_lpf %s on ball %s: net %s" % (sig, ball, got))

    # 4. docs/board_pins.md: | signal | GPIO | U2 pin | function | channel | side 1 | side 2 | ball | port |
    with open(os.path.join(ROOT, "docs", "board_pins.md"), encoding="utf-8") as f:
        rows = [ln for ln in f if re.match(r"\| [^|]+ \| \d+ \| \d+ \|", ln)]
    if len(rows) != 8:
        fail("docs/board_pins.md: %d rows of the isolator table, expected 8" % len(rows))
    for ln in rows:
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        sig, u2pin, chan, s1, s2, ball = c[0], c[2], c[4], c[5], c[6], c[7]
        iso = chan.split()[0]
        a = pin_net.get(("U2", u2pin))
        b = pin_net.get((iso, s1))
        c2 = pin_net.get((iso, s2))
        d = pin_net.get(("U1", ball))
        if a is None or a != b:
            fail("board_pins %s: U2 pin %s (%s) and %s pin %s (%s)" % (sig, u2pin, a, iso, s1, b))
        if c2 is None or c2 != d:
            fail("board_pins %s: %s pin %s (%s) and U1 ball %s (%s)" % (sig, iso, s2, c2, ball, d))

    # 5. nets with one pin
    for name, nodes in net_pins.items():
        real = [rp for rp in nodes if not rp[0].startswith("#")]
        if len(real) == 1 and not name.startswith("unconnected-"):
            fail("net %s has one pin: %s" % (name, real[0]))

    print("check_sch: %d pins of the model, %d nets, %d failures" % (npins, len(net_pins), len(fails)))
    print("FAIL" if fails else "PASS")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
