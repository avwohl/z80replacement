# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Import a Freerouting session file into the board.

    python import_ses.py BOARD.kicad_pcb ROUTE.ses OUT.kicad_pcb

Needs the KiCad Python (pcbnew).  The KiCad import of a session file
removes all tracks and vias of the board and adds the wiring of the file.
The file does not have the fixed copper (prep_dsn.py sets all copper of
the board to (type fix)).  Thus this script imports the file into a copy
of the board and adds the new tracks and vias to the board.  Then it
refills the zones.
"""
import sys

import pcbnew


def key(t):
    if t.Type() == pcbnew.PCB_VIA_T:
        p = t.GetPosition()
        return ("v", p.x, p.y, t.TopLayer(), t.BottomLayer(), t.GetNetname())
    a, b = t.GetStart(), t.GetEnd()
    ends = tuple(sorted([(a.x, a.y), (b.x, b.y)]))
    return ("t", ends, t.GetLayer(), t.GetNetname())


def merge(board, ses):
    """Add the tracks and vias of the session file ses to board.  Returns
    the counts of new tracks and new vias."""
    have = {key(t) for t in board.GetTracks()}
    routed = pcbnew.LoadBoard(board.GetFileName())
    if not pcbnew.ImportSpecctraSES(routed, ses):
        raise SystemExit("import_ses: the import of %s failed" % ses)
    nets = board.GetNetsByName()
    nt = nv = 0
    for t in routed.GetTracks():
        if key(t) in have:
            continue
        net = nets[t.GetNetname()]
        if t.Type() == pcbnew.PCB_VIA_T:
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(t.GetPosition())
            v.SetLayerPair(t.TopLayer(), t.BottomLayer())
            v.SetViaType(pcbnew.VIATYPE_THROUGH if (t.TopLayer(), t.BottomLayer()) ==
                         (pcbnew.F_Cu, pcbnew.B_Cu) else t.GetViaType())
            v.SetWidth(t.GetWidth(t.TopLayer()))
            v.SetDrill(t.GetDrillValue())
            v.SetNet(net)
            board.Add(v)
            nv += 1
        else:
            n = pcbnew.PCB_TRACK(board)
            n.SetStart(t.GetStart())
            n.SetEnd(t.GetEnd())
            n.SetLayer(t.GetLayer())
            n.SetWidth(t.GetWidth())
            n.SetNet(net)
            board.Add(n)
            nt += 1
    return nt, nv


def main(src, ses, dst):
    board = pcbnew.LoadBoard(src)
    nt, nv = merge(board, ses)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(dst)
    print("import_ses: %s: %d new tracks, %d new vias" % (dst, nt, nv))


if __name__ == "__main__":
    main(*sys.argv[1:4])
