# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The ZIP for a quote request to a PCB company other than PCBWay
(docs/us_build.md).

Run after make_fab.py:

    python3 make_quote_zip.py

Input:  fab/gerber/*, fab/z80r-bom.csv, fab/z80r-cpl.csv and
        fab/order/z80r-order-remarks.txt (the PCBWay order remarks)
Output: fab/quote/z80r-readme.txt and fab/quote/z80r-quote.zip

The readme is the PCBWay order remarks without the text that is only for
PCBWay (its order form and its web pages), plus the items that the owner
decided after the PCBWay order remarks: the panel, the outer copper, the
U5 bake, the U3 alternative and the X-ray.  Each replacement must occur
once in the remarks; if a replacement does not occur, the script stops.
"""
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAB = HERE / "fab"
SRC = FAB / "order" / "z80r-order-remarks.txt"
OUT = FAB / "quote"

TOP = "If an item is not possible, tell the buyer before production.\n"
ADDED = TOP + """
QUOTE ITEMS (December 2026)

A. Quantities: 2 and 5 assembled boards, turnkey (PCB, parts and
   assembly). The buyer needs good boards only: no X-out boards.
B. Outer copper: 0.5 oz (18 um) base copper. A finished outer copper
   from 0.5 oz to 1 oz is OK if the 3.5/3.5 mil track and space on the
   outer layers stays possible. State the finished copper of each layer.
C. Panel: your choice, with these conditions. Routed slots and
   breakaway tabs, no V-cut (copper is 0.29 mm from the board edge).
   Tabs of 2 mm on the long edges only, at x = 4, 14 and 51 mm. No tab
   from x = 18 mm to x = 49.5 mm. No tab, rail or other panel material
   on the 2 short edges. The mouse-bite holes stay outside the board
   edge, or the tabs have no holes. Remove the tab remains flush with
   the edge. The board has no fiducials: use fiducials on the rails.
D. U5 (IS61WV20488FBLL-10BLI) is moisture sensitive (MSL 3). Bake U5
   per J-STD-033 before the placement if the floor life is over or
   unknown.
E. U3: the BOM part is Si8641BB-B-IU. The Si8641BA-B-IU (or the reel
   type Si8641BA-B-IUR) is permitted.
F. X-ray of U1 and U5 on each board.
"""

REPLACEMENTS = [
    (TOP, ADDED),
    ('(see Remark 2 of "Order\n   remarks for PCBWay")', "(see Remark 2)"),
    ("- Options: custom stack-up, via in pad, via filled with copper. These\n"
     "  options apply to the V1 only (files z80r-front-in1.drl and\n"
     "  z80r-in6-back.drl).\n",
     "- Via in pad and via filled with copper apply to the V1 only (files\n"
     "  z80r-front-in1.drl and z80r-in6-back.drl).\n"),
    ('- Layer order: the "Custom stackup" box opens a window for the layer\n'
     "  order, from the top side to the bottom side. Use the Gerber names:",
     "- Layer order, from the top side to the bottom side, with the Gerber\n"
     "  names:"),
    (" The HDI page of PCBWay\n   gives a dielectric of 0.15 mm or less for a "
     "0.20 mm laser hole (0.75\n   to 1).", ""),
    ('A hole of less than 0.2 mm\n   is "medium difficulty" at PCBWay. ', ""),
    (' PCBWay gives 8:1 or less as "normal".', ""),
    (" PCBWay\n   plugs holes of 0.20 mm to 0.40 mm only.", ""),
]


def main():
    # The remarks file has CRLF line ends; work with LF, write CRLF.
    text = SRC.read_bytes().decode("utf-8").replace("\r\n", "\n")
    for old, new in REPLACEMENTS:
        n = text.count(old)
        if n != 1:
            sys.exit(f"make_quote_zip: {n} hits, need 1: {old[:60]!r}")
        text = text.replace(old, new)
    left = [ln for ln in text.split("\n") if "PCBWay" in ln]
    if left:
        sys.exit("make_quote_zip: PCBWay still in: " + " / ".join(left))

    OUT.mkdir(parents=True, exist_ok=True)
    readme = OUT / "z80r-readme.txt"
    readme.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))

    zpath = OUT / "z80r-quote.zip"
    gerbers = sorted(p for p in (FAB / "gerber").iterdir() if p.is_file())
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for p in gerbers:
            z.write(p, p.name)
        z.write(FAB / "z80r-bom.csv", "z80r-bom.csv")
        z.write(FAB / "z80r-cpl.csv", "z80r-cpl.csv")
        z.write(readme, "z80r-readme.txt")
    print(f"make_quote_zip: {zpath} ({zpath.stat().st_size} bytes, "
          f"{len(gerbers) + 3} files)")


if __name__ == "__main__":
    main()
