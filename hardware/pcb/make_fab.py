# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Make the files for PCBWay from the board: BOM, placement (CPL), Gerber
and drill files.

    python make_fab.py [--no-gerber]

Output in fab/ (not in git):
  z80r-bom.csv      the PCBWay BOM: one line for each part type
  z80r-cpl.csv      the PCBWay placement file: Designator, Mid X, Mid Y,
                    Layer, Rotation
  gerber/           the Gerber files of all layers and the drill files
                    (with --no-gerber, not made)

The ICs, the oscillators, the connectors and the inductors have their
part numbers in the schematic.  For a resistor or a capacitor, the BOM
gives the specification, and PCBWay buys a part to it: the capacitor
voltage rating comes from the highest voltage of its two nets, the
dielectric from the value.  Solder jumpers and test pads are not parts.
"""
import csv
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCH = os.path.join(os.path.dirname(HERE), "schematic")
FAB = os.path.join(HERE, "fab")
KICAD_CLI = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0",
                         "bin", "kicad-cli.exe")
if not os.path.exists(KICAD_CLI):
    KICAD_CLI = "kicad-cli"
BOARD = os.path.join(HERE, "z80r.kicad_pcb")

# the voltage of each net that is not 3.3 V or less
NET_V = {"+5V": 5.0, "VBUS": 5.5, "+5V_EFUSE": 5.5, "EFUSE_OVLO": 5.5,
         # the dVdT capacitor of the TPS25947: the data sheet asks for a
         # rating of VIN + 5 V
         "EFUSE_DVDT": 5.5}
# the text of the column "Your Instructions / Notes" for a part
NOTES = {
    "U3": "Default output LOW type (Si8641Bx). Si8641BA-B-IU (1 kV) is OK too.",
    "X1": "A different packing code (last letter) is OK.",
    "X2": "2.0 x 1.6 mm package (code 7). A different packing code (last letter) is OK. "
          "The type SiT8008BI-72-33E-12.000000 (25 ppm) is OK too.",
    "U4": "Default output HIGH type only (Si8642Ex). Si8642EA-B-IU is OK too. "
          "Do not use Si8642BA or Si8642BB.",
    "L4": "Polarised: the end with the dot goes to pad 1, net VREG_LX (U2 pin 48). "
          "See the placement file and the order remarks.",
}
# parts with a part number that the value does not give
MPN = {
    "L1": ("Murata", "DFE201610E-2R2M=P2"), "L2": ("Murata", "DFE201610E-2R2M=P2"),
    "L4": ("Abracon", "AOTA-B201610S3R3-101-T"),
    "SW1": ("C&K", "KXT311LHS"),          # LCSC C221820
}
# parts that PCBWay buys to a specification
SPEC = {"D2": "LED, green, 0402, about 2 V at 1 mA", "D3": "LED, green, 0402, about 2 V at 1 mA"}
LED_MPN = ("Kingbright", "APHHS1005LCGCK")
MAKER = {"74LVC": "Nexperia", "LFE5U": "Lattice", "W25Q": "Winbond", "SiT8008": "SiTime",
         "IS62WV": "ISSI", "IS61WV": "ISSI", "TLV": "Texas Instruments", "TPS": "Texas Instruments",
         "USB4105": "GCT", "USBLC6": "STMicroelectronics", "RP2354": "Raspberry Pi",
         "Si864": "Skyworks"}
# the part number with the package code, where the value has only the type
# (GW: SOT353-1, SC-70-5; ",125" and ",118" are the reel codes of Nexperia)
FULL_MPN = {"74LVC1G17": "74LVC1G17GW,125", "74LVC4245ABQ": "74LVC4245ABQ,118",
            "RP2354A": "RP2354A0A4 (SC1511-A4)",
            # stock of 11 November 2026: the 1 kV types of U3 and U4 (Si8641BA, Si8642EA)
            # had no distributor stock.  The 2.5 kV types (Si8641BB, Si8642EB) have the
            # same data sheet rows but for the isolation rating, and the same pins.
            "Si8641BA-B-IU": "Si8641BB-B-IU", "Si8642EA-B-IU": "Si8642EB-B-IU",
            # the 12 MHz part with +/-25 ppm (code 72) is programmed to order only.  The
            # +/-50 ppm part (code 73) has the same 2.0 x 1.6 mm package and has stock.
            # USB full speed permits 2500 ppm.  "G" is the packing code with stock
            # (tape and reel of 250 pieces).
            "SiT8008BI-72-33E-12.000000": "SiT8008BI-73-33E-12.000000G",
            "SiT8008BI-72-33E-25.000000": "SiT8008BI-72-33E-25.000000G"}
# a part number for each passive line (11 November 2026).  The key is the description
# without the "Capacitor, ceramic, " or "Resistor, thick film, " at the start.  The
# numbers come from distributor pages; docs/pcb.md ("Part numbers of the passive parts")
# gives how sure each one is.  PASSIVE_NOTE lets PCBWay use an equivalent part.
SAMSUNG, MURATA, YAGEO = "Samsung Electro-Mechanics", "Murata", "Yageo"
PASSIVE = {
    "100nF, 10V, X5R, 0201": (SAMSUNG, "CL03A104KP3NNNC"),
    "100nF, 6.3V, X5R, 0201": (SAMSUNG, "CL03A104KQ3NNNC"),
    "22uF, 10V, X5R, 0603": (SAMSUNG, "CL10A226MP8NUNE"),
    "10uF, 6.3V, X5R, 0402": (SAMSUNG, "CL05A106MQ5NUNC"),
    "10nF, 6.3V, X7R, 0201": (SAMSUNG, "CL03B103KP3NNNC"),   # the 6.3 V type had no stock
    "4.7uF, 6.3V, X5R, 0603": (SAMSUNG, "CL10A475KQ8NNNC"),
    "1uF, 6.3V, X5R, 0201": (SAMSUNG, "CL03A105KQ3CSNC"),
    "6.8pF, 6.3V, C0G, 0201": (MURATA, "GRM0335C1E6R8CA01D"),
    "10uF, 10V, X5R, 0603": (SAMSUNG, "CL10A106KP8NNNC"),
    "22uF, 6.3V, X5R, 0402": (SAMSUNG, "CL05A226MQ5QUNC"),
    "1uF, 25V, X5R, 0402": (SAMSUNG, "CL05A105KA5NQNC"),
    "10nF, 25V, X7R, 0201": (MURATA, "GRM033R71E103KE14D"),
    "5.1k ohm, 1%, 0201": (YAGEO, "RC0201FR-075K1L"),
    "10k ohm, 1%, 0201": (YAGEO, "RC0201FR-0710KL"),
    "470 ohm, 1%, 0201": (YAGEO, "RC0201FR-07470RL"),
    "4.7k ohm, 1%, 0201": (YAGEO, "RC0201FR-074K7L"),
    "1k ohm, 1%, 0201": (YAGEO, "RC0201FR-071KL"),
    "453k ohm, 1%, 0201": (YAGEO, "RC0201FR-07453KL"),
    "100k ohm, 1%, 0201": (YAGEO, "RC0201FR-07100KL"),
    "120k ohm, 1%, 0201": (YAGEO, "RC0201FR-07120KL"),
    "27 ohm, 1%, 0201": (YAGEO, "RC0201FR-0727RL"),
    "33 ohm, 1%, 0201": (YAGEO, "RC0201FR-0733RL"),
    "383k ohm, 1%, 0201": (YAGEO, "RC0201FR-07383KL"),
    "2.21k ohm, 1%, 0201": (YAGEO, "RC0201FR-072K21L"),
}
PART_RATING = {"GRM0335C1E6R8CA01D": "25V", "CL03B103KP3NNNC": "10V"}
PASSIVE_NOTE = ("An equivalent part is OK: same value, tolerance, size and dielectric, "
                "same or higher voltage.")
LED_NOTE = "An equivalent part is OK."
FLASH_NOTE = "Use the -IQ type only (QE bit set). Do not use -IM or -JM."
NOT_PARTS = ("JP", "TP")


def size(fp):
    m = re.search(r"_(0201|0402|0603)_", fp)
    return m.group(1) if m else ""


def net_volts(nets):
    v = 0.0
    for n in nets:
        if n in NET_V:
            v = max(v, NET_V[n])
        elif n.startswith("Z_"):
            v = max(v, 5.0)          # the Z80 bus side
        elif n not in ("GND", "GND_USB"):
            v = max(v, 3.3)
    return v


def farads(value):
    m = re.fullmatch(r"([\d.]+)\s*([pnu])F", value)
    if not m:
        raise SystemExit("make_fab: capacitor value %r" % value)
    return float(m.group(1)) * {"p": 1e-12, "n": 1e-9, "u": 1e-6}[m.group(2)]


def describe(part, nets):
    """(maker, MPN, description) of one part."""
    ref, value, fp = part["ref"], part["value"], part["footprint"]
    if ref in MPN:
        return MPN[ref] + ("%s %s" % (value, size(fp)),)
    if ref in SPEC:
        return LED_MPN + (SPEC[ref],)
    if ref.startswith("C"):
        f = farads(value)
        v = net_volts(nets)
        rating = "25V" if v > 5.0 else "10V" if v > 3.6 else "6.3V"
        diel = "C0G" if f < 1e-9 else "X7R" if f <= 10e-9 else "X5R"
        spec = "%s, %s, %s, %s" % (value, rating, diel, size(fp))
        maker, mpn = PASSIVE[spec]
        if mpn in PART_RATING:      # the part has a higher rating than the net needs
            spec = spec.replace(rating, PART_RATING[mpn])
        return (maker, mpn, "Capacitor, ceramic, " + spec)
    if ref.startswith("R"):
        tol = "1%"
        val = value.replace(" 1%", "")
        spec = "%s ohm, %s, %s" % (val, tol, size(fp))
        return PASSIVE[spec] + ("Resistor, thick film, " + spec,)
    if ref == "P1":
        return ("chxunda", "XDZ254C-1-20-Z-3.0-G1",
                "Round-pin header, 20 pins, 2.54 mm; 2 for each board (P1 is the two rows). "
                "The plastic body is on the BOTTOM side, end A down (docs/mechanical.md).")
    maker = next((m for k, m in MAKER.items() if value.startswith(k)), "")
    mpn = value.replace("(", "").replace(")", "")
    return (maker, FULL_MPN.get(mpn, mpn), part["desc"])


def bom(parts, model):
    rows = {}
    for p in parts:
        if p["ref"].startswith(NOT_PARTS):
            continue
        nets = [n for n in model[p["ref"]].values() if n]
        maker, mpn, desc = describe(p, nets)
        key = (maker, mpn, desc, p["footprint"])
        rows.setdefault(key, []).append(p["ref"])
    out = os.path.join(FAB, "z80r-bom.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #",
                    "Description / Value", "Package/Footprint", "Type", "Your Instructions / Notes"])
        key_ref = lambda r: (re.sub(r"\d+", "", r), int(re.sub(r"\D", "", r) or 0))
        for i, (key, refs) in enumerate(sorted(rows.items(), key=lambda kv: key_ref(min(kv[1], key=key_ref))), 1):
            maker, mpn, desc, fp = key
            refs.sort(key=key_ref)
            qty = 2 * len(refs) if refs == ["P1"] else len(refs)
            note = " ".join(NOTES[r] for r in refs if r in NOTES)
            if desc.startswith(("Capacitor, ceramic", "Resistor, thick film")):
                note = PASSIVE_NOTE
            elif desc.startswith("LED"):
                note = LED_NOTE
            elif mpn.startswith("W25Q"):
                note = FLASH_NOTE
            w.writerow([i, ",".join(refs), qty, maker, mpn, desc, fp.split(":")[1],
                        "THT" if refs == ["P1"] else "SMD", note])
    return out, len(rows)


def cpl(parts):
    """The placement of each SMD part from the board (kicad-cli pos)."""
    tmp = os.path.join(FAB, "pos.csv")
    subprocess.run([KICAD_CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm",
                    "--side", "both", "--use-drill-file-origin", "-o", tmp, BOARD], check=True, stdout=subprocess.DEVNULL)
    keep = {p["ref"] for p in parts if not p["ref"].startswith(NOT_PARTS) and p["ref"] != "P1"}
    out = os.path.join(FAB, "z80r-cpl.csv")
    n = 0
    with open(tmp, newline="", encoding="utf-8") as f, \
            open(out, "w", newline="", encoding="utf-8") as g:
        w = csv.writer(g)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in csv.DictReader(f):
            if row["Ref"] not in keep:
                continue
            w.writerow([row["Ref"], "%smm" % row["PosX"], "%smm" % row["PosY"],
                        "Top" if row["Side"] == "top" else "Bottom", row["Rot"]])
            n += 1
    os.remove(tmp)
    if n != len(keep):
        raise SystemExit("make_fab: %d parts in the CPL, %d expected" % (n, len(keep)))
    return out, n


def gerber():
    d = os.path.join(FAB, "gerber")
    os.makedirs(d, exist_ok=True)
    layers = ("F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,"
              "F.Mask,B.Mask,Edge.Cuts")
    subprocess.run([KICAD_CLI, "pcb", "export", "gerbers", "--layers", layers,
                    "--subtract-soldermask", "--use-drill-file-origin", "-o", d + os.sep, BOARD],
                   check=True, stdout=subprocess.DEVNULL)
    subprocess.run([KICAD_CLI, "pcb", "export", "drill", "--format", "excellon",
                    "--drill-origin", "plot",
                    "--excellon-separate-th", "--generate-map", "--map-format", "pdf",
                    "-o", d + os.sep, BOARD], check=True, stdout=subprocess.DEVNULL)
    return d, len(os.listdir(d))


def main():
    with open(os.path.join(SCH, "model.json")) as f:
        model = json.load(f)
    with open(os.path.join(SCH, "parts.json")) as f:
        parts = json.load(f)
    os.makedirs(FAB, exist_ok=True)
    out, n = bom(parts, model)
    print("make_fab: %s, %d lines" % (out, n))
    out, n = cpl(parts)
    print("make_fab: %s, %d parts" % (out, n))
    if "--no-gerber" not in sys.argv[1:]:
        out, n = gerber()
        print("make_fab: %s, %d files" % (out, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
