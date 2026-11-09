# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The board for a routing run on DeepPCB (deeppcb.ai): the board before the
signal routing, with the copper that DeepPCB must keep locked.

Run with KiCad's own Python, after make_pcb.py:

    "<KiCad>/bin/python.exe" make_deeppcb.py

Input:  build/unrouted.kicad_pcb (make_pcb.py), escape/u1_fan.json and
        the schematic (../schematic/*.kicad_sch)
Output: build/deeppcb/z80r.kicad_pcb, z80r.kicad_pro and the six
        .kicad_sch files of the schematic.  The name stays z80r: the
        symbols of the schematic have their references for the project
        "z80r".

DeepPCB reads the .kicad_pcb, the .kicad_pro and the .kicad_sch, not the
.kicad_dru.  The rules of the .kicad_pro are 0.089 mm track and space on
the full board; the .kicad_dru only relaxes the rules for the J1 pads and
the laser vias.

Without the .kicad_dru, the KiCad DRC reports each laser via (annular
width 0.06 mm, hole clearance 0.15 mm).  These vias are locked.

make_pcb.py does not link the footprints to the symbols.  This script
reads the netlist of the schematic (kicad-cli sch export netlist) and
gives each footprint the path of its symbol, its footprint ID with the
library and its description, and each pad with no net the net of the
schematic (a no-connect pin has its own "unconnected-" net).  Thus the
board and the schematic agree (kicad-cli pcb drc --schematic-parity).

Locked: each footprint, each zone (the planes), the escape of U1, the hops
of U5 (the SRAM), the GND stitching vias and the supply copper.  DeepPCB does not do
the fan-out of a fine-pitch BGA, and a routing run may remove each item
that is not locked.

Not locked: the fan-out of U1 (fanout_bga.py), the F.Cu tracks from the
escape exits to the hops and the hops.  11 of the 13 nets that
route_signals.py cannot route are exits that the hops of other exits
enclose (docs/pcb.md, "Routing").  DeepPCB may move these hops.

The board has no signal tracks: DeepPCB routes all signal connections.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
SCH = os.path.join(os.path.dirname(HERE), "schematic")
TOL = 0.002                     # mm, for the match of the coordinates


def key(x, y):
    return (round(x / TOL), round(y / TOL))


def netlist(path):
    """The netlist of the schematic: ref -> dict(path, sheetname, sheetfile,
    footprint, description), and (ref, pad) -> net name."""
    cli = os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe")
    if not os.path.exists(cli):
        cli = "kicad-cli"
    subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadxml", "-o", path,
                    os.path.join(SCH, "z80r.kicad_sch")], check=True, capture_output=True)
    root = ET.parse(path).getroot()
    comps = {}
    for c in root.find("components"):
        prop = {p.get("name"): p.get("value") for p in c.findall("property")}
        comps[c.get("ref")] = dict(
            path=c.find("sheetpath").get("tstamps") + c.find("tstamps").text.strip(),
            sheetname=prop.get("Sheetname", ""), sheetfile=prop.get("Sheetfile", ""),
            footprint=c.findtext("footprint", ""), description=c.findtext("description", ""))
    pads = {}
    for net in root.find("nets"):
        for node in net.findall("node"):
            pads[(node.get("ref"), node.get("pin"))] = net.get("name")
    return comps, pads


def main():
    src = os.path.join(HERE, "build", "unrouted.kicad_pcb")
    fan_file = os.path.join(HERE, "escape", "u1_fan.json")
    if not os.path.exists(src):
        raise SystemExit("make_deeppcb: %s is missing; run make_pcb.py first" % src)
    with open(fan_file, encoding="utf-8") as f:
        fan = json.load(f)
    # the points of the fan-out of U1, for each net: the vertices of the
    # F.Cu paths, and the V1 and V2 of the hops
    fpts, hpts = {}, {}
    for e in fan["escape"]:
        fpts.setdefault(e["net"], set()).update(key(*p) for p in e["path"])
    for h in fan["hops"]:
        hpts.setdefault(h["net"], set()).update((key(*h["v1"]), key(*h["v2"])))
    board = pcbnew.LoadBoard(src)
    tm = pcbnew.ToMM
    n = dict(fp=0, zone=0, locked=0, free_track=0, free_via=0)
    comps, pads = netlist(os.path.join(HERE, "build", "netlist.xml"))
    nolink, differ, newnet = [], [], 0
    for fp in board.GetFootprints():
        fp.SetLocked(True)
        n["fp"] += 1
        ref = fp.GetReference()
        c = comps.get(ref)
        if c is None:
            nolink.append(ref)
            continue
        fp.SetPath(pcbnew.KIID_PATH(c["path"]))
        fp.SetSheetname(c["sheetname"])
        fp.SetSheetfile(c["sheetfile"])
        lib, _, name = c["footprint"].partition(":")
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.GetField(pcbnew.FIELD_T_DESCRIPTION).SetText(c["description"])
        for pad in fp.Pads():
            want = pads.get((ref, pad.GetNumber()))
            if want is None:
                continue
            if pad.GetNetCode() == 0:
                # a no-connect pin: the net of the schematic.  KiCad
                # writes a "/" of the pin name as {slash} in a net name.
                want = want.replace("/", "{slash}")
                ni = board.FindNet(want)
                if ni is None:
                    ni = pcbnew.NETINFO_ITEM(board, want)
                    board.Add(ni)
                    newnet += 1
                pad.SetNet(ni)
            elif pad.GetNetname() != want:
                differ.append("%s.%s %s/%s" % (ref, pad.GetNumber(), pad.GetNetname(), want))
    if nolink or differ:
        raise SystemExit("make_deeppcb: no symbol for %s; other net in the schematic: %s" % (
            " ".join(nolink) or "none", " ".join(differ[:20]) or "none"))
    for z in board.Zones():
        z.SetLocked(True)
        n["zone"] += 1
    for t in board.GetTracks():
        net = t.GetNetname()
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            free = key(tm(p.x), tm(p.y)) in hpts.get(net, ())
            kind = "free_via"
        else:
            a, b = t.GetStart(), t.GetEnd()
            ends = {key(tm(a.x), tm(a.y)), key(tm(b.x), tm(b.y))}
            if t.GetLayer() == pcbnew.F_Cu:
                free = ends <= fpts.get(net, set())
            elif t.GetLayer() == pcbnew.In1_Cu:
                free = ends <= hpts.get(net, set())     # the stub of a hop
            else:
                free = False
            kind = "free_track"
        t.SetLocked(not free)
        n[kind if free else "locked"] += 1
    # a check: each hop of the fan-out has its two vias free
    if n["free_via"] != 2 * len(fan["hops"]):
        raise SystemExit("make_deeppcb: %d free vias, %d hops in %s" % (
            n["free_via"], len(fan["hops"]), fan_file))
    out_dir = os.path.join(HERE, "build", "deeppcb")
    os.makedirs(out_dir, exist_ok=True)
    for old in glob.glob(os.path.join(out_dir, "*")):
        os.remove(old)
    out = os.path.join(out_dir, "z80r")
    board.Save(out + ".kicad_pcb")
    shutil.copyfile(os.path.join(HERE, "z80r.kicad_pro"), out + ".kicad_pro")
    for fn in glob.glob(os.path.join(SCH, "*.kicad_sch")):
        shutil.copyfile(fn, os.path.join(out_dir, os.path.basename(fn)))
    print("make_deeppcb: %d footprints (each with its symbol) and %d zones locked; %d tracks and vias locked; "
          "not locked: %d tracks and %d vias of the fan-out of U1 (%d hops); %d no-connect nets; %s.kicad_pcb"
          % (n["fp"], n["zone"], n["locked"], n["free_track"], n["free_via"], len(fan["hops"]), newnet, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
