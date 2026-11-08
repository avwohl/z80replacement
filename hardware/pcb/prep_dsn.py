# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Prepare the Specctra DSN file of the board for Freerouting.

    python prep_dsn.py IN.dsn OUT.dsn [--keepout X0,Y0,X1,Y1 ...]

The board script (make_pcb.py) makes all copper of the supply nets, the
fanout and the BGA escape.  Freerouting routes only the signal tails, on
F.Cu, In2.Cu, In3.Cu and B.Cu.  This script:

  - sets all wires and vias of the export to (type fix), so that the
    router does not move or remove them;
  - sets In1.Cu and In4.Cu (the GND planes) to (type power): the router
    does not route on them.  In3.Cu is a signal layer; its +3V3 zone fills
    the free area after the routing, so the (plane) statements of In3.Cu
    are removed;
  - offers only the through via (V4) and the buried via (V3) to the
    router.  The padstacks of the laser vias stay in the library,
    because the fixed vias use them;
  - adds a via keepout for each --keepout box (in mm, KiCad coordinates),
    for the BGA ball fields.
"""
import re
import sys

THROUGH = "Via[0-5]_360:150_um"
BURIED = "Via[2-3]_360:150_um"
PLANES = ("In1.Cu", "In4.Cu")
SUPPLY = {"GND", "GND_USB", "+3V3", "+3V3_USB", "+2V5", "+1V1", "+1V35", "DDR_VDD", "DDR_VDDQ",
          "+5V", "VBUS", "+1V1_USB", "+5V_EFUSE", "VREG_AVDD"}


def main(argv):
    src, dst = argv[0], argv[1]
    boxes = []
    i = 2
    while i < len(argv):
        if argv[i] == "--keepout":
            boxes.append([float(v) for v in argv[i + 1].split(",")])
            i += 2
        else:
            raise SystemExit("prep_dsn: unknown argument %s" % argv[i])
    with open(src, encoding="utf-8") as f:
        t = f.read()
    if "(unit um)" not in t or "(resolution um 10)" not in t:
        raise SystemExit("prep_dsn: expected (unit um) and (resolution um 10)")
    # the export takes the rules from the .kicad_pro beside the board; with
    # no project file the KiCad default (0.2 mm) comes in
    rule = t[t.index("    (rule"):]
    if not rule.startswith("    (rule\n      (width 89)\n      (clearance 89)"):
        raise SystemExit("prep_dsn: the DSN rule is not width 89 um, clearance 89 um "
                         "(is the .kicad_pro beside the board?)")
    for layer in PLANES:
        t, n = re.subn(r"\(layer %s\n(\s*)\(type signal\)" % re.escape(layer),
                       r"(layer %s\n\1(type power)" % layer, t)
        if n != 1:
            raise SystemExit("prep_dsn: layer %s not found" % layer)
    # the via list of the structure and of the net classes: the through via only
    t, n = re.subn(r"\(via \"Via\[[^)]*\)", '(via "%s" "%s")' % (THROUGH, BURIED), t, count=1)
    if n != 1:
        raise SystemExit("prep_dsn: no via list in the structure")
    t = re.sub(r"\(use_via [^)]*\)", '(use_via "%s" "%s")' % (THROUGH, BURIED), t)
    def drop_fill(m):
        xs = [float(v) for v in m.group(1).split()[1::2]]    # after the aperture width
        return "" if max(xs) - min(xs) > 30000 else m.group(0)
    # the +3V3 fill of In3.Cu is not a plane for the router (it is wider
    # than 30 mm); the +3V3 area under U1 and the +3V3_USB plane stay
    t = re.sub(r"    \(plane \S+ \(polygon In3\.Cu([^)]*)\)\)\n", drop_fill, t)
    if '(padstack "%s"' % BURIED not in t:
        raise SystemExit("prep_dsn: the board has no buried via (V3) padstack")
    if THROUGH not in t.split("(library", 1)[1]:
        # no through via on the board yet: add its padstack
        stack = ('    (padstack "%s"\n' % THROUGH
                 + "".join("      (shape (circle %s 360))\n" % l for l in
                           ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"))
                 + "      (attach off)\n    )\n")
        k = t.index("  (network")
        k = t.rindex("  )\n", 0, k)
        t = t[:k] + stack + t[k:]
    keep = "".join("    (via_keepout (rect signal %d %d %d %d))\n" % (
        round(x0 * 1000), round(-y1 * 1000), round(x1 * 1000), round(-y0 * 1000))
        for x0, y0, x1, y1 in boxes)
    k = t.index("  (placement")
    k = t.rindex("  )\n", 0, k)
    t = t[:k] + keep + t[k:]
    # the supply nets: make_pcb.py makes all their copper.  They go into the
    # class "power", which the router ignores (route.py:
    # router.autorouter.ignore_net_classes)
    m = re.search(r"\(class kicad_default ([^(]*)", t)
    if not m:
        raise SystemExit("prep_dsn: no class kicad_default")
    names = m.group(1).split()
    power = [n for n in names if n in SUPPLY]
    signal = [n for n in names if n not in SUPPLY]
    rest = t[m.end():]
    body = rest[:rest.index("\n    )\n") + len("\n    )\n")]
    t = (t[:m.start()] + "(class kicad_default " + " ".join(signal) + "\n      " + body
         + "    (class power " + " ".join(power) + "\n      " + body + t[m.end() + len(body):])
    # the existing copper is fixed
    w = t.index("  (wiring")
    t = t[:w] + t[w:].replace("(type route)", "(type fix)")
    with open(dst, "w", encoding="utf-8", newline="") as f:
        f.write(t)


if __name__ == "__main__":
    main(sys.argv[1:])
