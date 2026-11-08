# PCB

This document is about the PCB of the full version. The PCB is generated
from the circuit model of the schematic, in the same way as the schematic
([schematic.md](schematic.md)).

## Status

| Step | Status |
|---|---|
| Outline, layer count, design rules | Done |
| Placement of all 186 parts | Done. The KiCad DRC has no violation. |
| Planes | GND and GND_USB on In2.Cu, +3V3 and +3V3_USB on In3.Cu |
| BGA fanout, routing | Not started. See [Routing](#routing). |
| BOM and placement files for PCBWay | Done (`make_fab.py`) |
| Gerber and drill files | The script makes them. They are not for an order until the board is routed. |

## Files

| File | Function |
|---|---|
| `hardware/pcb/make_pcb.py` | Makes `z80r.kicad_pcb`, `z80r.kicad_pro` and `z80r.kicad_dru` from `hardware/schematic/model.json` and `parts.json` |
| `hardware/pcb/check_pcb.py` | Runs the KiCad DRC with the rules of the project |
| `hardware/pcb/make_fab.py` | Makes the PCBWay BOM, the placement file, and the Gerber and drill files in `hardware/pcb/fab/` |
| `hardware/schematic/parts.json` | The footprint, value and owner IC of each part. `make_sch.py` writes it. |

To make the board again and check it:

```
"%LOCALAPPDATA%/Programs/KiCad/10.0/bin/python.exe" hardware/pcb/make_pcb.py
python hardware/pcb/check_pcb.py
```

`make_pcb.py` needs the KiCad Python, because it uses the `pcbnew`
module. `check_pcb.py` and `make_fab.py` run `kicad-cli` and need only
Python.

## Files for PCBWay

`python hardware/pcb/make_fab.py` writes these files in `hardware/pcb/fab/`:

- `z80r-bom.csv`: the BOM in the PCBWay format, one line for each part
  type. The ICs, the oscillators, the connectors, the inductors and the
  ferrite beads have a part number. For a resistor, a capacitor or an LED,
  the line gives a specification, and PCBWay buys a part to it. The
  capacitor voltage rating comes from the highest voltage of its two nets:
  6.3 V up to 3.3 V, 10 V on 5 V, 25 V on VBUS.
- `z80r-cpl.csv`: the placement file (Designator, Mid X, Mid Y, Layer,
  Rotation) for the 178 SMD parts. The origin is the lower left corner of
  the board.
- `gerber/`: the Gerber files of the 6 copper layers, the masks, the paste
  layers, the silkscreen and the outline, and the drill files with the
  same origin.

P1 is two 20-pin headers. The BOM tells PCBWay to put their plastic body
on the bottom side. Solder jumpers and test pads are not parts.

## PCB technology: HDI 1+4+1

The board has parts on the two sides. The bottom side has the translators
under the DDR3L, and the buck regulators and capacitors under the FPGA.

[routing_study.md](routing_study.md) examined the OrangeCrab method:
through vias between the BGA balls, with no microvias. A through via goes
through all layers and has a pad on the bottom side too. Thus, under the
two BGAs, the bottom side has vias at almost all positions between the
balls. The bottom side then has no area for parts there. That is approximately
280 mm² of the bottom side. The parts do not fit on the board without that
area.

Thus the board is an HDI board with the 1+N+1 structure, as in the PCBWay
quotation in [cost.md](cost.md):

- Laser microvias from F.Cu to In1.Cu and from B.Cu to In4.Cu. A microvia
  stops at the first inner layer, so the other side has no pad.
- Microvias in the BGA pads, filled and plated over.
- Buried vias from In1.Cu to In4.Cu, and through vias where both sides
  have space.

Layer stack (6 layers, 1.0 mm):

| Layer | Use |
|---|---|
| F.Cu | Parts, the escape of the outer ball rows |
| In1.Cu | Signals: the escape of the BGAs through the microvias |
| In2.Cu | GND plane, split at the isolation boundary (GND and GND_USB) |
| In3.Cu | Power planes: +3V3, +1V1, +1V35, +2V5, +3V3_USB |
| In4.Cu | Signals |
| B.Cu | Parts, signals |

Design rules (`z80r.kicad_pro`):

| Rule | Value |
|---|---|
| Track and clearance | 0.089 mm (3.5 mil) |
| Microvia | 0.1 mm laser drill, 0.22 mm pad |
| Through or buried via | 0.15 mm drill, 0.35 mm pad |
| Copper to board edge | 0.3 mm. The socket pin pads are 0.3 mm from the long edges. |
| Hole to copper | 0.2 mm. J1 has 0.19 mm between pads A1, A12, B1, B12 and its pegs (the GCT land pattern), with a custom rule in `z80r.kicad_dru`. |

The PCBWay quotation in [cost.md](cost.md) has 4 mil track and space.
Before the routing, ask PCBWay if 3.5 mil is possible on the HDI board.
If PCBWay accepts only 4 mil, a track cannot go between two microvia
pads at 0.5 mm pitch, and the BGA escape needs one more signal layer.

## Placement

`make_pcb.py` puts the large parts at fixed positions (the `PLACE` table).
It puts each other part near a pad of its owner IC with the same net. The
part stays on the side of the isolation boundary of its nets.

| Area | Top side | Bottom side |
|---|---|---|
| USB end, x = 0 mm to 17 mm | J1, the RP2354A (U2), the eFuse (U22) | The 3.3 V regulator (U6), the ESD part (D1), the 12 MHz oscillator (X2), the RP2354A capacitors |
| Isolation boundary | | The isolators U3 and U4 |
| x = 17 mm to 24 mm | The QSPI flash (U17), the 25 MHz oscillator (X1), the CLK buffer (U16) | The buck regulators U19 and U20 |
| Under the FPGA | The FPGA (U1) | The FPGA capacitors and resistors, the 3.3 V buck (U18), the 2.5 V LDO (U21) |
| Under the DDR3L | The DDR3L (U5) and its capacitors | The six translators U10 to U15 |

The isolation boundary is at x = 17.3 mm on the top side and at
x = 15.8 mm on the bottom side. The RP2354A is on the top side, beside J1.
Its USB pins point to J1, and its JTAG and UART pins point to the
isolators.

To get all parts on the board, these changes were necessary:

- The resistors and the small capacitors are 0201. The capacitor on VBUS
  is 0402, for a higher voltage rating.
- JP1 and JP2 are small solder jumpers: two 0.6 mm × 1.0 mm pads with a
  0.3 mm gap (`z80r.pretty`). Close a jumper with a solder bridge.
- The test pads are 0.8 mm round pads with no solder paste.

The references are on the fabrication layers, not on the silkscreen. The
board does not have the area for them. PCBWay places the parts from the
placement file. The ICs, the connectors and the LEDs keep their outlines
and pin 1 marks on the silkscreen. The DRC check "silkscreen over copper"
is off: the Gerber plot removes the silkscreen in the solder mask openings.

## Routing

The board has no tracks yet. These steps are necessary:

1. The BGA fanout: a microvia in each inner ball pad of the FPGA and the
   DDR3L. A ball on GND or a supply must also get to In2.Cu or In3.Cu.
   That needs a microvia on a buried via (stacked) or next to one
   (staggered). Ask PCBWay which of these HDI structures it makes, and
   the price. The fanout script needs this answer.
2. The islands of +1V1, +1V35, +2V5 and +5V on In3.Cu, from the routing.
3. The routing of approximately 500 connections. KiCad has no autorouter.
   Freerouting can route a board that KiCad exports in the Specctra DSN
   format. Freerouting is not installed on the build computer yet.
4. The DRC with `check_pcb.py --routed`.
