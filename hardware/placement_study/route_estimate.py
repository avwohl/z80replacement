# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""First step of the routing study: estimate the length of each bus and
DDR3L route from the placement study and the pin assignment.

Run with the Python that comes with KiCad, after make_study.py:

    "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" route_estimate.py

The length is the Manhattan distance between the pad centres (x plus y), a
lower limit for a real route.  A translator counts as one point, its
courtyard centre, because the study footprint has no pin map.

- Bus signals: socket pin to translator (5 V side), translator to FPGA ball
  (3.3 V side).
- DDR3L: FPGA ball to DDR3L ball.  The DDR3L ball map is the JEDEC x16 map
  of the 96-ball FBGA (Micron MT41K128M16, ISSI IS43TR16128D).
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "gateware", "top"))
import make_lpf  # noqa: E402  (the pin assignment)

T = pcbnew.ToMM
ISOLATION_X = 19.7          # the USB side is x < 19.7 mm (docs/mechanical.md)

# Z80 DIP-40 pin of each bus signal
DIP = {"a[11]": 1, "a[12]": 2, "a[13]": 3, "a[14]": 4, "a[15]": 5, "clk": 6,
       "d[4]": 7, "d[3]": 8, "d[5]": 9, "d[6]": 10, "d[2]": 12, "d[7]": 13,
       "d[0]": 14, "d[1]": 15, "int_n": 16, "nmi_n": 17, "halt_n": 18,
       "mreq_n": 19, "iorq_n": 20, "rd_n": 21, "wr_n": 22, "busak_n": 23,
       "wait_n": 24, "busrq_n": 25, "reset_n": 26, "m1_n": 27, "rfsh_n": 28}
DIP.update({f"a[{i}]": 30 + i for i in range(11)})


def translator(sig):
    if sig.startswith("a["):
        return "U10" if int(sig[2:-1]) < 8 else "U11"
    if sig.startswith("d["):
        return "U12"
    if sig in ("mreq_n", "iorq_n", "rd_n", "wr_n"):
        return "U13"
    if sig in ("m1_n", "rfsh_n", "halt_n", "busak_n"):
        return "U14"
    if sig == "clk":
        return "U16"
    return "U15"


# JEDEC DDR3 x16 ball of each controller signal
DDR = {"ddr_dq[0]": "E3", "ddr_dq[1]": "F7", "ddr_dq[2]": "F2", "ddr_dq[3]": "F8",
       "ddr_dq[4]": "H3", "ddr_dq[5]": "H8", "ddr_dq[6]": "G2", "ddr_dq[7]": "H7",
       "ddr_dqs_p[0]": "F3", "ddr_dm[0]": "E7",
       "ddr_dq[8]": "D7", "ddr_dq[9]": "C3", "ddr_dq[10]": "C8", "ddr_dq[11]": "C2",
       "ddr_dq[12]": "A7", "ddr_dq[13]": "A2", "ddr_dq[14]": "B8", "ddr_dq[15]": "A3",
       "ddr_dqs_p[1]": "C7", "ddr_dm[1]": "D3",
       "ddr_a[0]": "N3", "ddr_a[1]": "P7", "ddr_a[2]": "P3", "ddr_a[3]": "N2",
       "ddr_a[4]": "P8", "ddr_a[5]": "P2", "ddr_a[6]": "R8", "ddr_a[7]": "R2",
       "ddr_a[8]": "T8", "ddr_a[9]": "R3", "ddr_a[10]": "L7", "ddr_a[11]": "R7",
       "ddr_a[12]": "N7", "ddr_a[13]": "T3",
       "ddr_ba[0]": "M2", "ddr_ba[1]": "N8", "ddr_ba[2]": "M3",
       "ddr_clk_p": "J7", "ddr_cke": "K9", "ddr_cs_n": "L2", "ddr_ras_n": "J3",
       "ddr_cas_n": "K3", "ddr_we_n": "L3", "ddr_odt": "K1", "ddr_reset_n": "T2"}


def main():
    board = pcbnew.LoadBoard(os.path.join(HERE, "placement_study.kicad_pcb"))
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}

    def pad(ref, num):
        for p in fps[ref].Pads():
            if p.GetNumber() == num:
                return T(p.GetPosition().x), T(p.GetPosition().y)
        raise KeyError(f"{ref} pad {num}")

    def centre(ref):
        fp = fps[ref]
        poly = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd)
        bb = poly.BBox() if poly.OutlineCount() else fp.GetBoundingBox(False)
        return T((bb.GetLeft() + bb.GetRight()) / 2), T((bb.GetTop() + bb.GetBottom()) / 2)

    def dist(p, q):
        return abs(p[0] - q[0]) + abs(p[1] - q[1])

    ball = {sig: b for sig, b, _, _ in make_lpf.PINS}
    print("Bus: socket pin -> translator -> FPGA ball (mm, Manhattan)")
    rows = []
    for sig, pin in sorted(DIP.items(), key=lambda kv: kv[1]):
        sp = pad("P1", str(pin))
        tr = translator(sig)
        tc = centre(tr)
        fb = pad("U1", ball[sig])
        rows.append((sig, pin, tr, dist(sp, tc), dist(tc, fb), sp[0] < ISOLATION_X))
    for sig, pin, tr, l5, l3, usb in rows:
        flag = "  pin in the USB-side area" if usb else ""
        print(f"  {sig:8s} pin {pin:2d}  {tr}  5 V {l5:5.1f}  3.3 V {l3:5.1f}{flag}")
    l5 = [r[3] for r in rows]
    print(f"  5 V side: longest {max(l5):.1f} mm, total {sum(l5):.0f} mm;"
          f" {sum(r[5] for r in rows)} socket pins in the USB-side area")

    print("DDR3L: FPGA ball -> DDR3L ball (mm, Manhattan)")
    lanes = {"byte lane 0": [], "byte lane 1": [], "address and command": []}
    for sig, b in DDR.items():
        d = dist(pad("U1", ball[sig]), pad("U5", b))
        if sig.startswith(("ddr_dq[", "ddr_dm[", "ddr_dqs_p[")):
            n = int(sig.split("[")[1].rstrip("]"))
            lane = n // 8 if sig.startswith("ddr_dq[") else n
            lanes[f"byte lane {lane}"].append((sig, d))
        else:
            lanes["address and command"].append((sig, d))
    for name, v in lanes.items():
        ds = [d for _, d in v]
        print(f"  {name}: {len(v)} signals, {min(ds):.1f} to {max(ds):.1f} mm,"
              f" spread {max(ds) - min(ds):.1f} mm")


if __name__ == "__main__":
    main()
