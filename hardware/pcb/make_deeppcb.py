# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The board for a routing run on DeepPCB (deeppcb.ai): the board before the
signal routing, with the copper that DeepPCB must keep locked.

Run with KiCad's own Python, after make_pcb.py:

    "<KiCad>/bin/python.exe" make_deeppcb.py

Input:  build/unrouted.kicad_pcb (make_pcb.py), escape/u1_fan.json
Output: build/deeppcb/z80r_deeppcb.kicad_pcb, .kicad_pro and .kicad_dru

Locked: each footprint, each zone (the planes), the escape of U1, the hops
of U5, the GND stitching vias and the supply copper.  DeepPCB does not do
the fan-out of a fine-pitch BGA, and a routing run may remove each item
that is not locked.

Not locked: the fan-out of U1 (fanout_bga.py), the F.Cu tracks from the
escape exits to the hops and the hops.  11 of the 13 nets that
route_signals.py cannot route are exits that the hops of other exits
enclose (docs/pcb.md, "Routing").  DeepPCB may move these hops.

The board has no signal tracks: DeepPCB routes all signal connections.
"""
import json
import os
import shutil
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
TOL = 0.002                     # mm, for the match of the coordinates


def key(x, y):
    return (round(x / TOL), round(y / TOL))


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
    for fp in board.GetFootprints():
        fp.SetLocked(True)
        n["fp"] += 1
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
    out = os.path.join(out_dir, "z80r_deeppcb")
    board.Save(out + ".kicad_pcb")
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copyfile(os.path.join(HERE, "z80r" + ext), out + ext)
    print("make_deeppcb: %d footprints and %d zones locked; %d tracks and vias locked; "
          "not locked: %d tracks and %d vias of the fan-out of U1 (%d hops); %s.kicad_pcb"
          % (n["fp"], n["zone"], n["locked"], n["free_track"], n["free_via"], len(fan["hops"]), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
