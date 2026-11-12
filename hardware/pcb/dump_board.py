# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Write the copper of a board to a JSON file, for the scripts that run in
the system Python (escape_bga.py, power_route.py, route_signals.py).

    python dump_board.py BOARD.kicad_pcb OUT.json

Needs the KiCad Python (pcbnew).  Layer names in the file: F, I1 to I6, B
(F.Cu, In1.Cu to In6.Cu, B.Cu).  Units: mm.  A via has its top and bottom
layer in the order of the stack (F first).
"""
import json
import sys

import pcbnew

T = pcbnew.ToMM
LN = {pcbnew.F_Cu: "F", pcbnew.In1_Cu: "I1", pcbnew.In2_Cu: "I2", pcbnew.In3_Cu: "I3",
      pcbnew.In4_Cu: "I4", pcbnew.In5_Cu: "I5", pcbnew.In6_Cu: "I6", pcbnew.B_Cu: "B"}


def dump(board):
    out = {"pads": [], "vias": [], "tracks": [], "zones": [], "paste_ap": []}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            pos = p.GetPosition()
            has_paste = p.IsOnLayer(pcbnew.F_Paste) or p.IsOnLayer(pcbnew.B_Paste)
            if not p.IsOnCopperLayer() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                # a paste or mask aperture (the 0201 footprints): it is no pad, but a
                # via must keep out of a paste aperture (route_signals.py)
                if has_paste:
                    out["paste_ap"].append(dict(
                        ref=fp.GetReference(), x=round(T(pos.x), 4), y=round(T(pos.y), 4),
                        w=round(T(bb.GetWidth()), 4), h=round(T(bb.GetHeight()), 4),
                        side="B" if fp.IsFlipped() else "F"))
                continue
            # the corner radius of the pad: a round or oval pad is a circle or
            # a stadium, a rounded rectangle has its own radius, else 0
            shape = p.GetShape()
            if shape in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL):
                rad = min(bb.GetWidth(), bb.GetHeight()) / 2
            elif shape == pcbnew.PAD_SHAPE_ROUNDRECT:
                rad = p.GetRoundRectCornerRadius()
            else:
                rad = 0
            out["pads"].append(dict(
                ref=fp.GetReference(), num=p.GetNumber(), net=p.GetNetname(),
                x=round(T(pos.x), 4), y=round(T(pos.y), 4),
                w=round(T(bb.GetWidth()), 4), h=round(T(bb.GetHeight()), 4),
                r=round(T(rad), 4),
                side="B" if fp.IsFlipped() else "F", attr=int(p.GetAttribute()),
                paste=bool(has_paste)))
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            out["vias"].append(dict(
                x=round(T(t.GetPosition().x), 4), y=round(T(t.GetPosition().y), 4),
                net=t.GetNetname(), d=round(T(t.GetWidth(t.TopLayer())), 4),
                drill=round(T(t.GetDrill()), 4), top=LN[t.TopLayer()], bot=LN[t.BottomLayer()]))
        else:
            out["tracks"].append(dict(
                x1=round(T(t.GetStart().x), 4), y1=round(T(t.GetStart().y), 4),
                x2=round(T(t.GetEnd().x), 4), y2=round(T(t.GetEnd().y), 4),
                w=round(T(t.GetWidth()), 4), layer=LN[t.GetLayer()], net=t.GetNetname()))
    for z in board.Zones():
        o = z.Outline()
        pts = [(round(T(o.CVertex(i).x), 4), round(T(o.CVertex(i).y), 4))
               for i in range(o.VertexCount(0))] if o.OutlineCount() else []
        out["zones"].append(dict(layer=LN.get(z.GetFirstLayer(), str(z.GetFirstLayer())),
                                 net=z.GetNetname(), pts=pts))
    return out


def main(src, dst):
    d = dump(pcbnew.LoadBoard(src))
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=0, sort_keys=True)
    print("dump_board: %d pads, %d vias, %d tracks, %d zones" % (
        len(d["pads"]), len(d["vias"]), len(d["tracks"]), len(d["zones"])))


if __name__ == "__main__":
    main(*sys.argv[1:3])
