# Routing study

This file gives the first results of the routing study of phase 1. The
study uses the placement study ([mechanical.md](mechanical.md)) and the pin
assignment ([fpga_pinout.md](fpga_pinout.md)). The study is not a layout
yet. The KiCad board has no nets and no tracks.

## Files

| File | Function |
|---|---|
| `gateware/top/make_lpf.py` | The pin assignment. Writes `z80r_mg285.lpf` and checks the balls against the Lattice pinout file. |
| `gateware/top/z80r_top.sv` | The top level on the real balls: the core and the pin stage |
| `gateware/top/z80r_time.sv` | A timing wrapper: one group of pins per build (`mingw32-make timing`) |
| `hardware/placement_study/route_estimate.py` | The length of each bus and DDR3L route |

Run the length estimate after `make_study.py`, with the Python that comes
with KiCad:

```
"%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" route_estimate.py
```

## PCB technology: the OrangeCrab method

The OrangeCrab r0.2.1 has the same FPGA package and a DDR3L. Its KiCad
board shows how it connects the balls:

- 6 copper layers: signals on F.Cu, In2 and B.Cu, ground planes on In1
  and In4, and the split power planes on In3 (with some tracks)
- no microvias (`uvias_allowed no`)
- through vias between the balls: 0.15 mm drill, 0.28 mm pad
- 0.089 mm (3.5 mil) track and 0.089 mm clearance
- 0.23 mm round ball pads

A via sits in the middle of four balls. The distance from the via centre
to a ball centre is 0.35 mm, so the copper clearance is 0.10 mm. One
0.089 mm track goes between two ball pads (0.27 mm gap).

The OrangeCrab connects 153 signal balls with this method, down to the
fifth ring of balls from the edge. This module has 100 signal balls and 11
JTAG and configuration balls. No signal is deeper than the fourth ring:

| Ring (1 = outer) | Signal balls |
|---|---|
| 1 | 36 |
| 2 | 26 |
| 3 | 28 |
| 4 | 10 |

Thus the OrangeCrab method is sufficient for this module. The module then
does not need HDI microvias. The board is a standard 6-layer board with
small vias and fine tracks. Before the layout, ask PCBWay for these
items:

- 3.5 mil track and space on a 6-layer board
- 0.15 mm drill with a 0.28 mm pad (0.065 mm annular ring)
- the price of this board, against the HDI price in [cost.md](cost.md)

## Route lengths

`route_estimate.py` measures each route as the Manhattan distance between
the pad centres. A real route is longer. A translator counts as one point
at its centre.

### Bus

The longest 5 V routes go from the socket pins at the USB-C end to the
translators at the other end:

- 14 socket pins are in the USB-side area (x < 19.7 mm): A4 to A15, CLK
  and D4. Their 5 V routes must cross the USB-side area on the Z80 side.
- A8 to A10 (pins 38 to 40) need 41 mm to 46 mm to reach U11. A11 (pin 1)
  needs 40 mm.
- The 5 V routes total about 790 mm.

The CLK buffer U16 was at the far end. The CLK route was 43 mm at 5 V and
18 mm at 3.3 V. U16 is now on the bottom side next to socket pin 6, and
the 5 V CLK route is 8 mm. The 3.3 V route to ball B10 is 18 mm.

The 3.3 V routes from the translators to the FPGA are 4 mm to 16 mm.

The translators are in two rows on the bottom side, under the DDR3L:

- low y, next to socket pins 1 to 20: U11 (A8–A15), U12 (D0–D7), U13
  (the strobes)
- high y, next to socket pins 21 to 40: U10 (A0–A7), U15 (the inputs), U14
  (the status outputs)

### DDR3L

The FPGA ball to DDR3L ball distances use the JEDEC x16 ball map of the
96-ball FBGA (Micron MT41K128M16). Check the map against the data sheet
of the selected part.

| Group | Signals | Length | Spread |
|---|---|---|---|
| Byte lane 0 | 10 | 10.3 mm to 17.4 mm | 7.1 mm |
| Byte lane 1 | 10 | 10.1 mm to 16.8 mm | 6.6 mm |
| Address, command and CK | 25 | 14.0 mm to 26.1 mm | 12.1 mm |

All routes are shorter than 30 mm. The layout must match the lengths
inside each group.

## Timing on the real balls

`mingw32-make timing` in `gateware/top/` places and routes the top level
with `z80r_mg285.lpf`. Each build has one group of pins. The builds use
the LFE5U-12F and the LFE5U-85F, speed grade 6, seed 1. The table gives the FPGA part of
each path, from the clock edge to the output pin, or from the input pin to
the register.

The chain totals use the method of [bus_timing.md](bus_timing.md):

- An output adds 18.7 ns: U16 (5 ns), the FPGA clock input (4 ns), the
  output buffer (3 ns) and the translator (6.7 ns).
- An input adds 6.7 ns for the translator and subtracts 9 ns for the
  clock path. The result is the setup time that the module needs at the
  socket pin.

| Pins | Edge | FPGA, 12F to 85F | Chain total | Z84C00 limit at 10 MHz | at 20 MHz |
|---|---|---|---|---|---|
| Address | rise | 11.6 ns to 15.0 ns | about 34 ns | 65 ns (#6) | 57 ns |
| /MREQ, /RD, /WR | fall | 8.0 ns to 8.2 ns | about 27 ns | 55 ns (#8) | 40 ns |
| /MREQ, /IORQ, /RD, /WR | rise | 14.8 ns to 18.0 ns | about 37 ns | not in the table | |
| /M1, /RFSH, /HALT, /BUSACK | rise | 11.4 ns to 12.6 ns | about 31 ns | 65 ns (#19) | 45 ns |
| Data out | fall | 15.9 ns to 16.7 ns | about 35 ns | 110 ns (#53) | 75 ns |
| Translator controls | rise | 10.4 ns to 14.6 ns | about 33 ns | | |
| /WAIT, /INT, /NMI, /BUSREQ, /RESET | | 1.7 ns to 3.7 ns | setup about 1 ns | 20 ns (#17) | 7.5 ns |
| Data in, memory and I/O read | fall | 4.0 ns to 4.3 ns | setup about 2 ns | 25 ns (#25) | 12 ns |
| **Data in, opcode fetch** | **rise** | **26.9 ns to 28.1 ns** | **setup about 26 ns** | **25 ns (#15)** | **12 ns** |

The highest bus clock is 17.2 MHz to 20.8 MHz, depending on the build.
The path that limits the bus clock is the /WAIT path inside the FPGA, as
in [pin_stage.md](pin_stage.md).

### The opcode fetch fails

CAUTION: THE OPCODE FETCH DOES NOT MEET THE 10 MHZ LIMIT.

In an opcode fetch, the byte from the data pins goes directly into the
decode logic of the core. The core loads many registers from the byte on
the T3 rise. The path is 27 ns to 28 ns long.

Thus the module needs the opcode at the socket pin about 26 ns before the
T3 rise. The Z84C00 gives the memory 25 ns at 10 MHz (#15), so the margin
is less than zero. At 20 MHz the limit is 12 ns.

A memory read does not have this problem: the pin stage holds the byte in
a register on the T3 fall, and the core takes the byte at the next rise.

A fix needs a change to the z80fpga core. The core takes the opcode from
a register that the T3 rise loads, and decodes the opcode one T-state
later, in T4. T3 and T4 of an opcode fetch are the refresh, so the bus
does not need the opcode earlier. The core must still end each
instruction on the correct T-state.

Make this change before the schematic, and repeat this measurement.

## Next steps

1. Change the z80fpga core so that the opcode fetch meets the limit (see
   above). Measure again with `mingw32-make timing`.
2. Put nets on the placement study: the bus, the DDR3L, the translator
   controls and the power. Then KiCad shows the ratsnest.
3. Move the address translators closer to their socket pins, if the
   bottom side has room. Otherwise route the 5 V address lines on an inner
   layer along the board edges.
4. Route the escape of the FPGA with the OrangeCrab method, and the DDR3L
   byte lanes. These are the most difficult routes.
5. Get the PCBWay answer about the 3.5 mil and 0.15 mm via rules.
