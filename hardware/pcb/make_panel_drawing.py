"""Panel drawing for the Z80R 1x2 panel (2 boards), for PCBWay.

Top view.  x = 0 is the USB-C (J1) end of each board.  All sizes in mm.
Labels in English and Simplified Chinese.  The rules are in the PCBWay
messages of 25 November 2026 (see docs/todo.md); the drawing shows the
geometry.  The Chinese labels need the Microsoft YaHei font (Windows) or
the Noto Sans CJK font (Linux: the package fonts-noto-cjk; matplotlib
names the font file "Noto Sans CJK JP", and the file has all the
Chinese glyphs).

Usage: python make_panel_drawing.py [out.png]
Default output: fab/order/z80r-panel-1x2.png next to this script.
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["font.family"] = ["Microsoft YaHei", "Noto Sans CJK SC",
                                      "Noto Sans CJK JP", "DejaVu Sans"]
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

OUT = (sys.argv[1] if len(sys.argv) > 1 else
       os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "fab", "order", "z80r-panel-1x2.png"))

BW, BH = 52.4, 25.34      # board size
SLOT = 2.0                # routed slot
RAIL = 5.0                # rail width (PCBWay standard is OK)
TAB_W = 2.0               # tab width (solid tab, no holes)
TABS_X = (4.0, 14.0, 51.0)      # tab centres
KEEP_X0, KEEP_X1 = 18.0, 49.5   # no tab here
# J1 outline (F.Fab, board frame, y down): x -0.06 to 7.28, y 8.2 to 17.14
J1_X0, J1_X1, J1_Y0, J1_Y1 = -0.06, 7.28, 8.2, 17.14

# panel stack, bottom to top (plot y up)
y_rail_lo = 0.0
y_b1 = RAIL + SLOT                  # board 1 bottom edge
y_b2 = y_b1 + BH + SLOT             # board 2 bottom edge
y_rail_hi = y_b2 + BH + SLOT        # top rail bottom edge
PH = y_rail_hi + RAIL               # panel height

fig, ax = plt.subplots(figsize=(11.5, 9.0), dpi=110)
ax.set_aspect("equal")

GREEN = "#cfe8cf"
RAILC = "#d9d9d9"
TABC = "#5f8a5f"
FS = 8.5

# rails
for y in (y_rail_lo, y_rail_hi):
    ax.add_patch(Rectangle((0, y), BW, RAIL, fc=RAILC, ec="black", lw=1.0))
    ax.text(BW / 2, y + RAIL / 2, "RAIL 工艺边  5 mm (or your standard 或按贵司标准)",
            ha="center", va="center", fontsize=FS)

# fiducials on the rails
for (fx, fy) in ((2.5, y_rail_lo + RAIL / 2), (BW - 2.5, y_rail_lo + RAIL / 2),
                 (2.5, y_rail_hi + RAIL / 2)):
    ax.add_patch(Circle((fx, fy), 0.5, fc="gold", ec="black", lw=0.8))
ax.annotate("Fiducials on rails\n工艺边上加Mark点", xy=(BW - 2.5, y_rail_lo + RAIL / 2 - 0.6),
            xytext=(BW + 7, y_rail_lo - 9.5), fontsize=FS,
            arrowprops=dict(arrowstyle="->", lw=0.7))

# boards (plot y up; board frame y down, so flip y inside the board)
for i, yb in enumerate((y_b1, y_b2), start=1):
    ax.add_patch(Rectangle((0, yb), BW, BH, fc=GREEN, ec="black", lw=1.4))
    ax.text(BW / 2 + 4, yb + BH / 2,
            f"BOARD {i}  板{i}\n52.4 x 25.34 mm\nsame direction 方向一致",
            ha="center", va="center", fontsize=10)
    # J1 outline at x = 0
    ax.add_patch(Rectangle((J1_X0, yb + BH - J1_Y1), J1_X1 - J1_X0, J1_Y1 - J1_Y0,
                           fc="white", ec="black", lw=0.8, hatch="..."))
    ax.text(J1_X1 + 0.6, yb + BH / 2, "J1\nUSB-C", ha="left", va="center", fontsize=FS)
    # keep-out bands on both long edges
    for ye in (yb, yb + BH - 1.0):
        ax.add_patch(Rectangle((KEEP_X0, ye), KEEP_X1 - KEEP_X0, 1.0,
                               fc="none", ec="red", lw=0.8, hatch="////"))

# solid tabs across each of the 3 slots
for ys in (y_rail_lo + RAIL, y_b1 + BH, y_b2 + BH):
    for tx in TABS_X:
        ax.add_patch(Rectangle((tx - TAB_W / 2, ys), TAB_W, SLOT,
                               fc=TABC, ec="black", lw=0.8))

# labels on the left
LX = -27
ax.annotate("Solid tab 2 mm, no holes\n实心连接位 2 mm，不打邮票孔\ncentres x = 4, 14, 51 mm\n中心 x = 4、14、51 mm",
            xy=(14.0, y_rail_hi - SLOT / 2), xytext=(LX, y_rail_hi - 2),
            fontsize=FS, arrowprops=dict(arrowstyle="->", lw=0.7))
ax.annotate("2 mm routed slot, no V-cut\n铣槽 2 mm，不可V割", xy=(9.0, y_b1 + BH + SLOT / 2),
            xytext=(LX, y_b1 + BH + 3.5), fontsize=FS,
            arrowprops=dict(arrowstyle="->", lw=0.7))
ax.annotate("x = 0, USB-C end\nUSB-C端\nno panel material\n不加工艺边/连接位",
            xy=(-0.3, y_b1 + BH / 2), xytext=(LX, y_b1 + BH / 2 - 2),
            fontsize=FS, arrowprops=dict(arrowstyle="->", lw=0.7))

# labels on the right
ax.annotate("NO TAB, x = 18 to 49.5 mm\n此区域不加连接位",
            xy=(40.0, y_b2 + BH - 0.5), xytext=(BW + 3, y_b2 + BH + 1),
            fontsize=FS, color="red",
            arrowprops=dict(arrowstyle="->", lw=0.7, color="red"))
ax.annotate("Short edge x = 52.4:\nno rail, no tab\n短边不加工艺边、\n不加连接位",
            xy=(BW + 0.3, y_b1 + BH / 2), xytext=(BW + 3, y_b1 + BH / 2 - 4),
            fontsize=FS, arrowprops=dict(arrowstyle="->", lw=0.7))

# panel height dimension on the right
DX = BW + 28
ax.annotate("", xy=(DX, 0), xytext=(DX, PH),
            arrowprops=dict(arrowstyle="<->", lw=0.7))
ax.text(DX + 1, PH / 2, f"about {PH:.1f} mm\n(5 mm rails)\n约 {PH:.1f} mm", ha="left",
        va="center", fontsize=FS)

# x dimension marks under the panel
ydim = -2.0
for x in (0.0,) + TABS_X + (KEEP_X0, KEEP_X1, BW):
    ax.plot([x, x], [ydim - 0.6, ydim + 0.6], color="black", lw=0.7)
for x, lab in ((0.0, "0"), (4.0, "4"), (14.0, "14"), (18.0, "18"),
               (49.5, "49.5"), (51.0, "51"), (BW, "52.4")):
    dx = {49.5: -1.6, 52.4: 1.9}.get(x, 0.0)
    dy = 2.6 if x == 51.0 else 1.0
    if x == 51.0:
        ax.plot([x, x], [ydim - 0.6, ydim - dy + 0.1], color="black", lw=0.5)
    ax.text(x + dx, ydim - dy, lab, ha="center", va="top", fontsize=FS)
ax.plot([0, BW], [ydim, ydim], color="black", lw=0.7)
ax.text(BW / 2 - 8, ydim - 4.4, "x (mm), same for both boards  两块板相同",
        ha="center", va="top", fontsize=FS)

ax.set_title("Z80R panel 1x2 (2 boards), top view, mm\nZ80R 1x2拼板（2块板），顶视图，单位 mm",
             fontsize=12)
ax.set_xlim(LX - 1, BW + 40)
ax.set_ylim(-12, PH + 3)
ax.axis("off")
fig.savefig(OUT, bbox_inches="tight")
print(f"panel {BW} x {PH:.2f} mm -> {OUT}")
