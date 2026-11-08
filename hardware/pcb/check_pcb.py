# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Check the PCB: the KiCad DRC with the rules of z80r.kicad_pro.

    python check_pcb.py [--routed]

Writes build/drc.json and prints each violation.  Exit status 0 when the
DRC has no violation.  Without --routed, the unconnected items (the nets
that have no tracks yet), the isolated copper of the planes and the
dangling vias (the hops that the routing connects) are counted but are not
a failure.
"""
import collections
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD_CLI = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0",
                         "bin", "kicad-cli.exe")
if not os.path.exists(KICAD_CLI):
    KICAD_CLI = "kicad-cli"


def main():
    routed = "--routed" in sys.argv[1:]
    os.makedirs(os.path.join(HERE, "build"), exist_ok=True)
    out = os.path.join(HERE, "build", "drc.json")
    subprocess.run([KICAD_CLI, "pcb", "drc", "--format", "json", "--severity-all",
                    "-o", out, os.path.join(HERE, "z80r.kicad_pcb")],
                   check=True, stdout=subprocess.DEVNULL)
    with open(out, encoding="utf-8") as f:
        d = json.load(f)
    bad = d["violations"]
    if not routed:
        bad = [v for v in bad if v["type"] not in ("isolated_copper", "via_dangling", "track_dangling")]
    for v in bad:
        print("%s: %s: %s" % (v["type"], v["description"],
                              "; ".join(i["description"] for i in v["items"])))
    nunc = len(d.get("unconnected_items", []))
    print("check_pcb: %d violations %s; %d unconnected items" % (
        len(bad), dict(collections.Counter(v["type"] for v in bad)), nunc))
    fail = bad or (routed and nunc)
    print("FAIL" if fail else "PASS")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
