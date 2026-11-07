# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
#
# Phase 1 placement study: put every part of the full version on a DIP-40
# outline, on both sides, and let KiCad's DRC report courtyard overlaps.
#
# Run with KiCad's own Python, which has the pcbnew module:
#   "<KiCad>/bin/python.exe" make_study.py
# It writes placement_study.kicad_pcb next to this script.
#
# This is a study, not a layout: no nets, no tracks.  The csfBGA285 and the
# DHVQFN24 footprints are generated here (KiCad has no library footprint for
# either) and are approximate: right body size, right pitch.

import os
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD_FP = os.path.join(os.path.dirname(os.path.dirname(pcbnew.__file__)),
                        "share", "kicad", "footprints")
if not os.path.isdir(KICAD_FP):
    KICAD_FP = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KiCad",
                            "10.0", "share", "kicad", "footprints")

MM = pcbnew.FromMM

# Board: 600 mil DIP-40.  The rows are 15.24 mm apart.  The width is set by
# the pin pads (1.5 mm) plus 0.3 mm copper-to-edge clearance on each side:
# 15.24 + 1.5 + 0.6 = 17.34 mm.  A 600 mil socket body is wider than that.
BW = 52.4
BH = 17.34
PIN_PAD = 1.5
PIN_DRILL = 0.9
CY = BH / 2

board = pcbnew.BOARD()


def outline():
    r = pcbnew.PCB_SHAPE(board)
    r.SetShape(pcbnew.SHAPE_T_RECT)
    r.SetStart(pcbnew.VECTOR2I(MM(0), MM(0)))
    r.SetEnd(pcbnew.VECTOR2I(MM(BW), MM(BH)))
    r.SetLayer(pcbnew.Edge_Cuts)
    r.SetWidth(MM(0.1))
    board.Add(r)


def note_line(x, label):
    """A vertical line on User.Comments: the isolation boundary."""
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(MM(x), MM(0)))
    s.SetEnd(pcbnew.VECTOR2I(MM(x), MM(BH)))
    s.SetLayer(pcbnew.Cmts_User)
    s.SetWidth(MM(0.15))
    board.Add(s)
    t = pcbnew.PCB_TEXT(board)
    t.SetText(label)
    t.SetLayer(pcbnew.Cmts_User)
    t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(-1.0)))
    board.Add(t)


def pin1_notch():
    """A U on the top silkscreen at the pin 1 end, centred between pins 1
    and 40, like the notch in the end of a DIP Z80.  The USB-C receptacle
    fills the place of a small notch, so the U goes around the receptacle:
    the arms run between the pin pads and the shell tabs (y 1.8 to 3.85),
    and the base runs between the receptacle pads (x 7.96) and U6 (x 9.2)."""
    w = 0.15                      # line width
    x0, xb = 0.15, 8.55           # open end at the board edge, base
    half, r = 5.67, 1.6           # half width of the U, corner radius
    V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a))
        s.SetEnd(V(*b))
        s.SetLayer(pcbnew.F_SilkS)
        s.SetWidth(MM(w))
        board.Add(s)
    def arc(a, m, b):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(V(*a), V(*m), V(*b))
        s.SetLayer(pcbnew.F_SilkS)
        s.SetWidth(MM(w))
        board.Add(s)
    k = r * (1 - 0.5 ** 0.5)      # 45 degree point of a corner
    for sgn in (-1, 1):
        ya = CY + sgn * half      # the arm
        yc = ya - sgn * r         # centre line of the corner
        seg((x0, ya), (xb - r, ya))
        arc((xb - r, ya), (xb - k, ya - sgn * k), (xb, yc))
    seg((xb, CY - half + r), (xb, CY + half - r))


def lib(libname, name):
    fp = pcbnew.FootprintLoad(os.path.join(KICAD_FP, libname + ".pretty"), name)
    if fp is None:
        raise SystemExit(f"footprint not found: {libname}:{name}")
    return fp


def rect_courtyard(fp, w, h, layer=pcbnew.F_CrtYd):
    r = pcbnew.PCB_SHAPE(fp)
    r.SetShape(pcbnew.SHAPE_T_RECT)
    r.SetStart(pcbnew.VECTOR2I(MM(-w / 2), MM(-h / 2)))
    r.SetEnd(pcbnew.VECTOR2I(MM(w / 2), MM(h / 2)))
    r.SetLayer(layer)
    r.SetWidth(MM(0.05))
    fp.Add(r)
    f = pcbnew.PCB_SHAPE(fp)
    f.SetShape(pcbnew.SHAPE_T_RECT)
    f.SetStart(pcbnew.VECTOR2I(MM(-w / 2 + 0.25), MM(-h / 2 + 0.25)))
    f.SetEnd(pcbnew.VECTOR2I(MM(w / 2 - 0.25), MM(h / 2 - 0.25)))
    f.SetLayer(pcbnew.F_Fab)
    f.SetWidth(MM(0.1))
    fp.Add(f)


def smd_pad(fp, num, x, y, w, h, shape=pcbnew.PAD_SHAPE_RECT):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetShape(shape)
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    p.SetLayerSet(p.SMDMask())
    p.SetSize(pcbnew.VECTOR2I(MM(w), MM(h)))
    p.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    fp.Add(p)


def socket_pins():
    """40 plated holes for turned DIP pins, 2.54 mm pitch, rows 15.24 mm
    apart.  Each pad has its own courtyard, so parts may sit between the
    rows.  Pin 1 is at the USB-C end, on the -y row, as on a Z80 viewed
    from the top."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("study", "DIP40_socket_pins_W15.24mm"))
    for n in range(1, 41):
        if n <= 20:
            x, y = (n - 10.5) * 2.54, -7.62
        else:
            x, y = (30.5 - n) * 2.54, 7.62
        p = pcbnew.PAD(fp)
        p.SetNumber(str(n))
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetLayerSet(p.PTHMask())
        p.SetSize(pcbnew.VECTOR2I(MM(PIN_PAD), MM(PIN_PAD)))
        p.SetDrillSize(pcbnew.VECTOR2I(MM(PIN_DRILL), MM(PIN_DRILL)))
        p.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        fp.Add(p)
        for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            c = pcbnew.PCB_SHAPE(fp)
            c.SetShape(pcbnew.SHAPE_T_RECT)
            h = PIN_PAD / 2 + 0.1
            c.SetStart(pcbnew.VECTOR2I(MM(x - h), MM(y - h)))
            c.SetEnd(pcbnew.VECTOR2I(MM(x + h), MM(y + h)))
            c.SetLayer(layer)
            c.SetWidth(MM(0.05))
            fp.Add(c)
    return fp


# The 39 empty positions of the 18 x 18 grid of the csfBGA285 (from the
# Lattice pinout files; the same on the 12F to the 85F).
CSFBGA285_EMPTY = set("""A1 A5 A14 A18 B5 B14 C5 C14 D5 D14 E1 E2 E3 E4 E15 E16 E17
    E18 P1 P2 P3 P4 P15 P16 P17 P18 R4 R5 R6 R7 R8 R9 R11 R12 R13 R14 R15 V1
    V18""".split())


def csfbga285():
    """Lattice csfBGA285: 10 x 10 mm, 18 x 18 grid at 0.5 mm, 285 balls,
    0.23 mm round pads as on the OrangeCrab.  Row A is at the top (-y) and
    column 1 at the left (-x), as in the Lattice drawing."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("study", "Lattice_csfBGA-285_10x10mm_P0.5mm"))
    rows = "ABCDEFGHJKLMNPRTUV"
    for i, r in enumerate(rows):
        for c in range(18):
            name = f"{r}{c + 1}"
            if name not in CSFBGA285_EMPTY:
                smd_pad(fp, name, (c - 8.5) * 0.5, (i - 8.5) * 0.5, 0.23, 0.23,
                        pcbnew.PAD_SHAPE_CIRCLE)
    rect_courtyard(fp, 11.0, 11.0)
    return fp


def dhvqfn24():
    """Nexperia DHVQFN24 (SOT815-1): 3.5 x 5.5 mm, 0.5 mm pitch."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("study", "DHVQFN-24-1EP_3.5x5.5mm_P0.5mm"))
    n = 1
    for k in range(10):                       # long sides, 10 pads each
        y = (k - 4.5) * 0.5
        smd_pad(fp, n, -1.6, y, 0.7, 0.25); n += 1
    for k in range(2):                        # short side
        smd_pad(fp, n, (k - 0.5) * 0.5, 2.6, 0.25, 0.7); n += 1
    for k in range(10):
        y = (4.5 - k) * 0.5
        smd_pad(fp, n, 1.6, y, 0.7, 0.25); n += 1
    for k in range(2):
        smd_pad(fp, n, (0.5 - k) * 0.5, -2.6, 0.25, 0.7); n += 1
    smd_pad(fp, n, 0, 0, 2.0, 4.0)            # exposed pad
    rect_courtyard(fp, 4.1, 6.1)
    return fp


def place(fp, ref, x, y, rot=0, bottom=False, value=""):
    fp.SetReference(ref)
    fp.SetValue(value or ref)
    board.Add(fp)
    fp.SetOrientationDegrees(rot)
    if bottom:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    # Put the centre of the courtyard (or the pads, if no courtyard) on (x, y).
    # The socket pins go by their pads, so that the rows land on the outline.
    layer = pcbnew.B_CrtYd if bottom else pcbnew.F_CrtYd
    poly = fp.GetCourtyard(layer)
    if ref == "P1" or not poly.OutlineCount():
        bb = fp.GetBoundingBox(False)
    else:
        bb = poly.BBox()
    cx = (bb.GetLeft() + bb.GetRight()) / 2
    cy = (bb.GetTop() + bb.GetBottom()) / 2
    pos = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(int(pos.x + MM(x) - cx), int(pos.y + MM(y) - cy)))
    return fp


# Each entry: ref, footprint, x, y, rotation, bottom, value.  x runs along the
# module from the USB-C end, y across it.  Positions are courtyard centres.
# The inductors are 2.0 x 1.6 mm parts (Murata DFE201610E, Abracon
# AOTA-B201610): this footprint has the same size.
def l2016():
    return lib("Inductor_SMD", "L_Murata_DFE201610P")


U1_ROT = 270


PARTS = [
    # --- the 40 socket pins: rows along x, pin 1 at the USB-C end
    ("P1",  socket_pins(), BW / 2, CY, 0, False, "40 socket pins"),

    # --- top side, USB domain.  The receptacle front sits 0.5 mm past the
    # board end, as the GCT drawing intends.
    ("J1",  lib("Connector_USB", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal"),
            4.0, CY, 270, False, "USB-C"),
    ("U6",  lib("Package_TO_SOT_SMD", "SOT-23-5"), 11.0, CY - 4.4, 0, False, "LDO 3V3 (USB)"),
    ("D1",  lib("Package_TO_SOT_SMD", "SOT-23-6"), 11.0, CY + 4.4, 0, False, "USB ESD"),
    ("X2",  lib("Oscillator", "Oscillator_SMD_SiT_PQFN-4Pin_2.0x1.6mm"), 11.0, CY, 0, False, "12 MHz"),
    ("L4",  l2016(), 14.6, CY, 90, False, "L RP2354A core"),
    ("R3",  lib("Resistor_SMD", "R_0402_1005Metric"), 14.6, CY - 3.6, 90, False, "5.1k CC1"),
    ("R4",  lib("Resistor_SMD", "R_0402_1005Metric"), 14.6, CY + 3.6, 90, False, "5.1k CC2"),

    # --- top side, the isolators straddle the boundary
    ("U3",  lib("Package_SO", "SSOP-16_3.9x4.9mm_P0.635mm"), 19.7, CY - 2.95, 0, False, "Si8641"),
    ("U4",  lib("Package_SO", "SSOP-16_3.9x4.9mm_P0.635mm"), 19.7, CY + 2.95, 0, False, "Si8642"),

    # --- top side, Z80 domain
    # row A faces the DDR3L and the translators (+x), column 1 faces socket
    # pins 1 to 20 (low y); gateware/top/make_lpf.py uses this orientation
    ("U1",  csfbga285(), 29.1, CY, U1_ROT, False, "LFE5U-85F csfBGA285"),
    ("U5",  lib("Package_BGA", "FBGA-96_8x14mm_Layout9x16_P0.8mm"), 42.85, CY, 90, False, "DDR3L 2Gb x16"),
    ("R1",  lib("Resistor_SMD", "R_0402_1005Metric"), 51.4, CY - 1.2, 90, False, "VREF 1k"),
    ("R2",  lib("Resistor_SMD", "R_0402_1005Metric"), 51.4, CY + 1.2, 90, False, "VREF 1k"),

    # --- bottom side, USB domain
    ("U2",  lib("Package_DFN_QFN", "QFN-60-1EP_7x7mm_P0.4mm_EP3.4x3.4mm"),
            12.6, CY, 0, True, "RP2354A"),

    # --- bottom side: the CLK buffer next to socket pin 6 (x 14.8), so that
    # the 5 V CLK trace is short; its 3.3 V output goes to ball B10
    ("U16", lib("Package_TO_SOT_SMD", "SOT-353_SC-70-5"), 19.5, 3.75, 90, True, "74LVC1G17 CLK"),

    # --- bottom side, Z80 domain, beside the isolators
    ("U17", lib("Package_SON", "WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm"), 22.0, CY + 3.6, 0, True, "QSPI flash 128Mb"),
    ("X1",  lib("Oscillator", "Oscillator_SMD_SiT_PQFN-4Pin_2.0x1.6mm"), 23.1, CY - 0.6, 0, True, "25 MHz"),
    ("U18", lib("Package_TO_SOT_SMD", "SOT-563"), 22.3, CY - 4.4, 0, True, "buck 3V3"),
    ("L1",  l2016(), 24.7, CY - 4.9, 90, True, "L 3V3"),

    # --- bottom side, Z80 domain, between the FPGA decoupling and the
    # translators: the FPGA core and DDR3L supplies, close to their loads
    ("U19", lib("Package_TO_SOT_SMD", "SOT-563"), 33.9, CY - 5.0, 0, True, "buck 1V1"),
    ("L2",  l2016(), 33.9, CY - 2.1, 90, True, "L 1V1"),
    ("U20", lib("Package_TO_SOT_SMD", "SOT-563"), 33.9, CY + 1.0, 0, True, "buck 1V35"),
    ("L3",  l2016(), 33.9, CY + 3.9, 90, True, "L 1V35"),

    # --- bottom side, Z80 domain, under the DDR3L: the six translators
    # low y, next to socket pins 1 to 20: A8-A15, D0-D7, the strobes
    ("U11", dhvqfn24(), 37.6, CY - 3.2, 0, True, "74LVC4245A A8-15"),
    ("U12", dhvqfn24(), 42.0, CY - 3.2, 0, True, "74LVC4245A D0-7"),
    ("U13", dhvqfn24(), 46.4, CY - 3.2, 0, True, "74LVC4245A ctrl"),
    # high y, next to socket pins 21 to 40: A0-A7, the inputs, the status
    ("U10", dhvqfn24(), 37.6, CY + 3.2, 0, True, "74LVC4245A A0-7"),
    ("U15", dhvqfn24(), 42.0, CY + 3.2, 0, True, "74LVC4245A inputs"),
    ("U14", dhvqfn24(), 46.4, CY + 3.2, 0, True, "74LVC4245A status"),
    ("U21", lib("Package_SON", "WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm"), 50.4, CY - 4.0, 0, True, "LDO 2V5"),

    # --- bottom side, the option to power the Z80 system from USB (R9).
    # The eFuse sits in the gap at the isolation boundary; its input is VBUS
    # and its output is the Z80 +5V.  The TPS259470A RPW package is 2 x 2 mm,
    # 10 pins at 0.5 mm; this footprint has the same body and pitch.  The two
    # solder jumpers sit at the USB-C end, between the shell tabs of J1.
    ("U22", lib("Package_DFN_QFN", "Texas_RUN0010A_WQFN-10_2x2mm_P0.5mm"), 19.2, CY - 1.3, 0, True, "eFuse TPS259470A"),
    ("JP1", lib("Jumper", "SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm"), 3.0, CY - 1.75, 0, True, "VBUS to +5V"),
    ("JP2", lib("Jumper", "SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm"), 3.0, CY + 1.75, 0, True, "GND to GND"),
]

# Decoupling: a grid of 0201 capacitors under the FPGA (bottom), the usual
# size under a 0.5 mm BGA, and a row of 0402 beside the DDR3L (top).  Counts
# are first estimates.
for k in range(16):
    r, c = divmod(k, 4)
    PARTS.append((f"C{1 + k}", lib("Capacitor_SMD", "C_0201_0603Metric"),
                  26.2 + c * 1.9, CY - 3.0 + r * 2.0, 0, True, "100n"))
for k in range(12):
    side = -1 if k < 6 else 1
    PARTS.append((f"C{20 + k}", lib("Capacitor_SMD", "C_0402_1005Metric"),
                  35.8 + (k % 6) * 2.5, CY + side * 5.6, 0, False, "100n"))

# Not placed: the input and output capacitors of the regulators (about
# 12 parts) and the RP2354A decoupling (about 10 parts).
UNPLACED = [
    ("C*", "regulator input and output capacitors, about 12 x 0402", 20.0),
    ("C*", "RP2354A decoupling, about 10 x 0402", 16.0),
]

board.GetDesignSettings().m_CopperEdgeClearance = MM(0.3)   # PCBWay minimum
outline()
note_line(19.7, "isolation boundary (USB | Z80)")
pin1_notch()
for ref, fp, x, y, rot, bot, val in PARTS:
    place(fp, ref, x, y, rot, bot, val)

out = os.path.join(HERE, "placement_study.kicad_pcb")
board.Save(out)
print("wrote", out)
for ref, what, area in UNPLACED:
    print(f"not placed: {ref} {what} (about {area} mm2)")

# Area in use per side: courtyard areas against the strip between the pin
# rows (the pin courtyards bound it), the full length of the board.
strip_lo = CY - 7.62 + PIN_PAD / 2 + 0.1
strip_hi = CY + 7.62 - PIN_PAD / 2 - 0.1
strip = (strip_hi - strip_lo) * BW
for name, layer, bottom in (("top", pcbnew.F_CrtYd, False), ("bottom", pcbnew.B_CrtYd, True)):
    used = 0.0
    for fp in board.GetFootprints():
        if fp.GetReference() == "P1" or fp.IsFlipped() != bottom:
            continue
        poly = fp.GetCourtyard(layer)
        if poly.OutlineCount():
            used += poly.Area() / 1e12
    print(f"{name}: courtyards {used:.0f} mm2 of {strip:.0f} mm2 between the pin rows")
