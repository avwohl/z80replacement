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
| BGA fanout | The fixed part is done: the vias of the GND and supply balls and pads. See [Fanout structure](#fanout-structure). |
| Routing | Not started. See [Routing](#routing). |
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
- `gerber/`: the Gerber files of the copper layers, the masks, the paste
  layers, the silkscreen and the outline. The drill files are also there,
  with the same origin.

P1 is two 20-pin headers. The BOM tells PCBWay to put their plastic body
on the bottom side. Solder jumpers and test pads are not parts.

## PCB technology: second-order staggered HDI

The board has parts on the two sides. The bottom side has the translators
under the DDR3L, and the buck regulators and capacitors under the FPGA.

[routing_study.md](routing_study.md) examined the OrangeCrab method:
through vias between the BGA balls, with no microvias.

A through via goes through all layers and has a pad on the bottom side
too. Thus, under the two BGAs, the bottom side has vias at almost all
positions between the balls. The bottom side then has no area for parts
there: approximately 280 mm². The parts do not fit on the board without
that area.

Thus the board is an HDI board. A study with four candidate structures and
three judges (8 November 2026) selected the second-order staggered
structure 1+1+2+1+1. PCBWay calls this structure "normal process". The
other candidates were:

- 1+4+1: a supply ball of the FPGA cannot get to a plane. A buried via pad
  next to the microvia pads in the balls has a gap of only 0.069 mm.
- Stacked microvias (any-layer, or 2+N+2): "medium" or "high difficulty"
  at PCBWay, and not necessary.
- The OrangeCrab method: not possible, see above.

Layer stack (6 layers, 1.0 mm):

| Layer | KiCad | Use |
|---|---|---|
| L1 | F.Cu | Parts. The escape of the BGA signals (approximately 105 of the 115 FPGA signals). |
| L2 | In1.Cu | GND plane (GND and GND_USB). The escape of the other BGA signals. |
| L3 | In2.Cu | The +1V1 area over the core of the FPGA. Supply and signal routing. |
| L4 | In3.Cu | +3V3 plane (+3V3 and +3V3_USB) |
| L5 | In4.Cu | GND plane (GND and GND_USB) |
| L6 | B.Cu | Parts, signals |

## Fanout structure

Via types:

| Name | Layers | Drill and land | Where |
|---|---|---|---|
| V1 | L1-L2, L6-L5 | 0.10 mm laser, 0.22 mm land, filled with copper | In the pad of a BGA ball or of a part |
| V2 | L2-L3, L5-L4 | 0.10 mm laser, 0.22 mm land | At the centre of four balls, offset from its V1 by a short track. Never on a V1. |
| V3 | L3-L4 | 0.15 mm mechanical, 0.36 mm pad (buried) | Away from the BGA ball pattern lands |
| V4 | L1-L6 | 0.15 mm mechanical, 0.36 mm pad (through) | Only outside the two BGAs |

The ball rings 4 to 8 of the FPGA (the core) have only GND and supply
balls. All 115 signal balls are in the outer four rings.

`make_pcb.py` (the function `fanout`) makes the fixed part of the fanout:

- A GND ball gets V1 in its pad, onto the L2 GND plane.
- A supply ball gets V1 in its pad, a 0.089 mm track on L2 to the centre
  of four balls, and V2 there onto L3. The +1V1 balls of the FPGA go
  toward the core, into the +1V1 area of L3. The other supply balls go
  outward. The corners of the +1V1 area are cut so that the other supply
  hops stay outside it.
- On the DDR3L, the hops point away from the signal channel between the
  two ball groups.
- Each GND pad of the other parts gets V1 in its pad, onto L2 (top side)
  or L5 (bottom side). An exposed pad gets a grid of V1.

The signal escape and the rest of the connections are for the router.

Design rules (`z80r.kicad_pro` and `z80r.kicad_dru`):

| Rule | Value |
|---|---|
| Track and clearance | 0.089 mm (3.5 mil) |
| Laser via (V1, V2) | 0.10 mm drill, 0.22 mm land, 0.06 mm ring, 0.15 mm hole to copper |
| Mechanical via (V3, V4) | 0.15 mm drill, 0.36 mm pad (0.105 mm ring: 4 mil) |
| Copper to board edge | 0.3 mm. The socket pin pads are 0.3 mm from the long edges. |
| Hole to copper | 0.2 mm. J1 has 0.19 mm between pads A1, A12, B1, B12 and its pegs (the GCT land pattern), with a custom rule in `z80r.kicad_dru`. |

## Notes for the PCBWay order

Put these items in the remarks of the order. PCBWay reviews the files
before production and tells you if an item is not possible:

1. HDI 1+1+2+1+1, staggered microvias, no stacked microvias. 6 layers,
   1.0 mm, ENIG, 18 µm base copper on the outer layers.
2. Laser vias 0.10 mm with a 0.22 mm land, filled with copper and plated
   over, in the BGA pads (FPGA ball pad 0.23 mm).
3. Local 3.5/3.5 mil (0.089 mm) track and space in the BGA areas, on the
   outer and the inner layers.
4. Buried vias L3-L4: 0.15 mm drill, 0.36 mm pad.

Item 3 is important. Without it on the outer layers, only approximately
57 of the 115 FPGA signals escape on L1. The escape then needs a third
signal layer.

## PCBWay capabilities

These values are from the PCBWay web pages, read on 8 November 2026
([HDI PCB](https://www.pcbway.com/hdi-pcb.html),
[PCB capabilities](https://www.pcbway.com/capabilities.html)):

| Item | PCBWay value |
|---|---|
| HDI structures | 1+N+1 to 6+N+6 |
| Track and space on an HDI board | 0.065 mm minimum |
| Laser drill | 0.1 mm (4 mil) standard, 0.2 mm (8 mil) maximum |
| Mechanical drill | 0.15 mm minimum. Less than 0.2 mm is "medium difficulty". |
| Microvia filling | Copper filling on the plating line |
| Blind and buried vias, "normal process" | 1+1+N+1+1: two microvia layers with offset (staggered) microvias |
| "Medium difficulty" | Any-layer HDI (stacked microvias) |
| "High difficulty" (special review) | 2+N+2 with stacked microvias |
| Via annular ring, outer layer, 18 µm copper | 5 mil normal, 4 mil medium |
| Inner layer track and space, 18 µm copper | 4/4 mil normal, 4/3.5 mil medium |
| Outer layer track and space, 18 µm copper | 4/5 mil normal; 3.5/3.5 mil only in a BGA area |
| Inner layer, hole to copper (6 layers) | 8 mil normal, 6.5 mil medium |
| BGA pad, immersion gold | 11 mil normal, 8 mil medium |

Thus 3.5 mil (0.089 mm) track and space is possible on the HDI board.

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

The board has no signal tracks yet. These steps are necessary:

1. The routing of approximately 460 connections, with the via types of
   [Fanout structure](#fanout-structure). KiCad has no autorouter.
   Freerouting can route a board that KiCad exports in the Specctra DSN
   format.
2. The supply copper on L3 for +1V35, +2V5, +5V, DDR_VDD and DDR_VDDQ.
3. The DRC with `check_pcb.py --routed`.

Freerouting 2.5.0 is in `C:/temp/tools/freerouting-2.5.0`. The native
command line program (`freerouting-cli.exe`) stops with an error on this
board: its native image cannot serialize some board items
(`ComponentOutline`, `ObstacleArea`). The Java version
(`freerouting-2.5.0.jar`) does not have this problem and needs a Java 25
runtime. The jar and an Adoptium Temurin 25 runtime are in
`C:/temp/tools/dl-freerouting`; their SHA-256 values agree with the
published values.

The KiCad Specctra export has only the through via. Before the routing,
the DSN file must get the padstacks of V1, V2 and V3. Then the router
can use them.
