# To do

The work that is not done yet, in the order to do it. Items 1 and 2 can
cause a change to the board. Thus do them before the items that cost
money. When an item is done, mark the item "Done" and give the date and
the result.

## Before the order of the boards

1. Check the SRAM ball map. Compare all 48 balls of the IS62WV20488FBLL
   with the official ISSI datasheet (Rev A5 or later). Compare
   `SRAM_BALLS` in `hardware/schematic/make_lib.py` and the footprint of
   `make_fp.py` (`minibga48()`). The ball map now comes from a search
   result, for example G2 = A20. If a ball is wrong, correct the symbol,
   do the pin swap again and route the board again
   ([pcb.md](pcb.md)).
   Done (10 November 2026): all 48 balls and the footprint agree with the
   official ISSI datasheet of May 2020 ([sram.md](sram.md), "The ball
   map").
2. Confirm the SRAM stock. Look at LCSC C1352595 and at the part
   service of PCBWay. Digikey shows 0 (November 2026). If the part is
   not available, select a different 2 MB SRAM, change the schematic and
   route the board again.
   Status (10 November 2026): no distributor has stock. No drop-in
   replacement has confirmed stock. [sram.md](sram.md), "Stock and
   replacements", gives the parts and three possible paths. The owner of
   the project selects the path.
   Decision (10 November 2026): the owner selected the ISSI
   IS61WV20488FBLL-10BLI (Mouser 870-61W20488FBLL10BI, 548 in stock,
   22.10 USD). The part has the same package, but 4 data balls are at
   different positions, and A19 and A20 change places. The change is in
   work, together with the fix of item 4.
   Done (10 November 2026): U5 is the IS61WV20488FBLL-10BLI. All 48 balls
   agree with the ISSI map ([sram.md](sram.md)).
3. Make sure that the Z80 control of the extra hardware (see
   [Z80 control of the extra hardware](#z80-control-of-the-extra-hardware))
   needs no change to the board. If the control of a part needs a pin, a
   switch or a different connection, change the board before the order.
   Done (10 November 2026): the control needs no change to the board. All
   extra parts are in the FPGA, and the FPGA sees each Z80 cycle. The
   USB side can reset the Z80 core through /CORE_RESET (isolator U4,
   FPGA ball N17), so the USB side can always restore a removed part.
4. Do the board checks:
   - The +3V3 copper fill on L6 (In5.Cu). Make sure that the fill
     connects all +3V3 pads and has no thin necks.
   - The ERC of the schematic, after the change from the DDR3L to the
     SRAM.
   - The pin numbers of the Nexperia DHVQFN24 footprint. Compare them
     with the Nexperia package data.
   - The fab files of `make_fab.py`. Open the Gerber and drill files in
     the KiCad Gerber viewer. Compare the BOM and the placement file with
     the board.

   Status (10 November 2026):
   - The +3V3 fill on L6 connects nothing alone: the board has no
     unconnected item without the fill. But the two halves of the fill
     touch only through a neck of 0.10 mm at (51.0, 13.7), and the fill
     has one island of 14.3 mm² near U10. A fix is in work.
   - The ERC gives 12 warnings and no errors. All 12 come from the
     generator (11 tied spare translator pins against the GND PWR_FLAG,
     and the stacked NC balls of U5). The schematic and the PCB have the
     same nets.
   - The pin numbers of the 74LVC4245A agree with a summary of the
     Nexperia datasheet. The pad sizes and the exposed pad (2.0 mm ×
     4.0 mm) are not compared with the SOT815-1 drawing yet: nexperia.com
     refuses automatic access. Compare them in a browser.
     BLOCKER found in the browser (10 November 2026): the footprint
     `DHVQFN-24-1EP_3.5x5.5mm_P0.5mm` does not agree with the Nexperia
     SOT815-1 drawing and the pin diagram of the 74LVC4245A data sheet
     (Rev. 15). Pin 1 and pin 24 are on a short side, and pins 2 to 11
     are on a long side. The footprint has pins 1 to 10 on a long side.
     Thus each pad is one position off. Also the two pads of a short side
     are 0.5 mm apart, but the terminals are 1.5 mm apart. Thus pin 1
     (VCCA, 5 V) has no solder joint on all six translators. The fix
     (the Nexperia land pattern, new places for the translators, and a
     new routing run) is in work.
     Fixed (10 November 2026): the footprint has the Nexperia land
     pattern and pin order. A check of all 150 pads of U10 to U15 found
     the correct position and net on each pad. The routed board passes
     the KiCad DRC. [pcb.md](pcb.md), "The DHVQFN24 footprint", gives
     the details.
   - Other checks in the browser (10 November 2026):
     - Si8641BA-B-IU and Si8642EA-B-IU (Skyworks Si864x data sheet,
       section 5): QSOP-16, pin 1 VDD1, 2 and 8 GND1, 3 to 6 A1 to A4,
       7 EN1, 9 and 15 GND2, 10 EN2, 11 to 14 B4 to B1, 16 VDD2. The
       schematic agrees. The reverse channels are A4/B4 (Si8641) and
       A3, A4/B3, B4 (Si8642), as on the board.
     - TPS259470 (TI data sheet SLVSFC9C, drawing 4225183/A): the
       footprint `TI_VQFN-HR-10_2x2mm_P0.5mm` agrees with the land
       pattern example (pad sizes, positions and numbers).
     - IS61WV20488FBLL (ISSI data sheet, August 2019): the package is
       the same as on the board. The -10BLI has one chip select.
     - The RP2354A pins come from the KiCad symbol
       `MCU_RaspberryPi:RP2354A` and the KiCad footprint QFN-60 7 × 7 mm.
       The USB lines have 27 Ω series resistors, and CC1 and CC2 have
       5.1 kΩ to GND.
   - The fab files have all 8 copper layers and a drill file for each via
     span. The BOM and the placement file agree. Problems found: two
     VBUS laser vias are on the board twice, two pairs of laser vias are
     only 0.15 mm apart, and the files have no stack-up and no surface
     finish. A fix is in work. The order needs remarks about the via
     rings, the 8:1 through vias and the slots of J1.

   Fixes (10 November 2026, [pcb.md](pcb.md), "Checks before the order"):
   - Each VBUS laser via of J1 is on the board one time.
   - No two laser vias of one net are closer than 0.32 mm.
   - The +3V3 fill on L6 has no island and no neck below 0.30 mm.
   - The board file and the job file have the stack-up and ENIG.

   [pcb.md](pcb.md), "Order remarks for PCBWay",
   has the remarks for the order. The router routes all 168 nets, and the
   KiCad DRC has no violation and no unconnected item. Still open: the
   SOT815-1 pad sizes (a check in a browser).
5. Do an independent review before the order. Use separate reviews of the
   schematic, the power, the footprints and the fab files. A second
   reviewer checks each problem that a review finds.
   Status (10 November 2026): the review found 16 possible problems. Two
   reviewers checked each problem. They confirmed these:
   - BLOCKER: the footprint of the socket pins (`socket_pins()` in
     `make_fp.py`) has the pins in clockwise order, seen from the top.
     A DIP has the pins in counterclockwise order. Thus each Z80 signal
     goes to the wrong pin of the host socket. The fix swaps the two pin
     rows. Then the pin swap, the placement and the routing must be done
     again. Fixed on 10 November 2026: pin 1 is at the bottom left at the
     J1 end, and the pins go counterclockwise. A check of all 40 pads found
     the correct Z80 signal on each pad. [pcb.md](pcb.md), "History: the
     mirrored pin numbers", gives the details.
   - The order remark about filled vias in pads said "BGA pads" only.
     Fixed in [pcb.md](pcb.md), "Order remarks for PCBWay", remark 2.

   After the fix, do this review again.

   Second review (10 November 2026), on the corrected board: no blocker.
   - A check of each Z80 signal found the correct path from the socket
     pin through one translator to the FPGA ball, the LPF and the port of
     `z80r_top.sv` (38 signals, +5V on pin 11, GND on pin 29). The
     translator directions, the OE nets and the IO types agree.
   - The ERC has only the 12 known warnings. The schematic and the board
     have the same nets. Each power pin of a translator has a capacitor
     within 1.3 mm.
   - Fixed: the order remarks now give 52 through vias (not 54), and
     remark 11 gives the pin 1 position of each IC with no silkscreen
     mark.
   - Accepted: some 0201 parts and the pads of JP2 are up to 0.1 mm under
     the edge of the header body. Check the fit with a sample header.

   Third review (10 November 2026), after the fix of the DHVQFN24
   footprint: the larger translators filled the bottom side, and the
   placement program put many support parts far from their ICs:
   - The feedback divider of U19 (the 1.1 V core buck): 22 mm from the FB
     pin.
   - C46 (flash): 23 mm from U17. C47: 22 mm from X1.
   - The capacitors of U21: 13 to 16 mm from the LDO.
   - The capacitors of U3 and U4: 11 to 12 mm from their pins.

   On the board before the fix, these parts were within 1 to 3 mm. A fix
   of the placement is in work.
   Fixed (10 November 2026), with the decision of the owner: free space,
   strict limits for the supply parts.
   - The 10 uF and 22 uF capacitors on nets of 3.3 V or less are 0402
     (C15, C31, C53, C56, C57). The test pads can go to any free place.
   - All 86 supply parts are within their limits. C13 and C14 are 1.9 mm
     from U16.
   - Four other parts are farther than before: R39 and the test pads TP1
     to TP3. [pcb.md](pcb.md), "Placement of the support parts", has the
     lists.

   Check on the first boards: the output ripple of U18. The 22 uF 0402
   capacitor C53 has less capacitance at 3.3 V than a 0603 part.

   Fourth review (11 November 2026), with a different model (Claude
   Fable 5.2). The earlier reviews used the model that made the design.
   15 reviewers examined one area each: the socket pins, the translators,
   the FPGA balls, the power, the RP2354A and the USB-C port, the SRAM,
   the footprints, the nets of the schematic and the board, the fab
   files, the BOM, the gateware, the first start, the power states, the
   layout, and the PCBWay order. The reviewers used the board file and
   the data sheets of the manufacturers, not these documents. Two more
   reviewers tried to refute each blocker and each major problem.

   - BLOCKER, confirmed by the two reviewers: the net FLASH_CS_N is on
     ball R17 of U1. R17 is SN/CSN, the chip select input of the slave
     SPI mode. In the master SPI mode the ECP5 drives CSSPIN, ball U17,
     and U17 has no connection. R27 holds the chip select of the flash
     high. Thus the FPGA cannot load from the flash, and the module
     operates only with a JTAG load through the USB-C port. The Lattice
     pinout file and the OrangeCrab (the same package, flash chip select
     on U17) show the error. The check in `make_lpf.py` asked for the
     ball "SN/CSN", thus the earlier checks passed. The fix moves
     FLASH_CS_N to U17. Then the escape, the fan-out, the power routing
     and the signal routing must run again.
     Fixed (11 November 2026): FLASH_CS_N is on ball U17, and R17 has no
     connection. The router routes all nets, and the KiCad DRC has no
     violation and no unconnected item. [pcb.md](pcb.md), "Checks of the
     final board (11 November 2026)", gives the details.
   - Not checked: the SRAM ball map of the IS61WV20488FBLL. No reviewer
     could get the ISSI data sheet (the web sites refuse automatic
     access). One reader put the map in [sram.md](sram.md) on
     10 November 2026. Before the order, compare all 48 balls with page 2
     of the data sheet in a browser. Make sure that the drawing is a top
     view and that the -10BLI has one chip select (ball A6 not
     connected).
   - Confirm with PCBWay before the payment: 521 laser vias (V2, L2-L3
     and L6-L7) have a 0.10 mm hole through 0.116 mm prepreg. That is
     1.16:1, and the ring is 0.06 mm. The HDI page of PCBWay gives about
     0.75:1. The order remark lets PCBWay change the materials, thus the
     remark must keep the thickness of these two layers.
   - 18 through vias (0.15 mm hole) are in SMD pads. Eight of these pads
     are pads of 0201 parts (C79, R3, R4, R37, R40, R43, R44, R46). The
     order remarks ask for a fill only in the laser vias, and PCBWay
     plugs holes of 0.20 mm to 0.40 mm only. The fix: the router keeps
     the through vias out of the small pads, and a remark gives the
     through vias that stay in large pads.
     Fixed (11 November 2026): the board has 52 through vias. 5 are in
     pads, all in large pads (D1, TP3, TP4, X2). Remark 4 of
     [pcb.md](pcb.md), "Order remarks for PCBWay", gives them.
   - L4 (the inductor of the RP2354A core regulator) has a polarity dot,
     but the board, the BOM and the order remarks did not give its
     direction. The RP2350 data sheet asks for a correct direction. The
     fix: a BOM note and an order remark.
     Fixed (11 November 2026): the BOM line of L4 and remark 12 say that
     the end with the dot goes to pad 1 (VREG_LX). Not checked in the
     text of the Abracon data sheet: which end the dot marks. Compare
     the first board with the figure of the data sheet.
   - C79 (the dVdT capacitor of the eFuse U22) had a rating of 6.3 V.
     The TPS25947 data sheet asks for VIN + 5 V. The fix: a 25 V part in
     the BOM.
     Fixed (11 November 2026): the BOM has C79 as a 25 V part.
   - U1, U5 and U22 have no pin 1 mark on the silkscreen. The fix: a dot
     at the A1 corner of U1 and U5 and beside pin 1 of U22.
     Fixed (11 November 2026): the three dots are on the top silkscreen.

   Smaller items, to check on the first boards or to decide:
   - The inductor L4 and the output capacitor of the RP2354A core
     regulator are on the side opposite to U2, about 7 mm from the pins.
     The RP2350 data sheet asks for a short loop on the same side.
   - The pin diameters of the header P1 (0.50 mm and 0.60 mm) come from
     no data sheet that a reviewer could read. Measure a sample header.
   - The board has no fiducial marks, and the order remarks do not ask
     for panel rails.
   - The resistors and the capacitors have a specification and no part
     number in the BOM.
   - The pull-ups of the translator /OE nets go to +3V3. Thus the
     translators can be on for a short time while +3V3 rises.
   - The firmware does not set EFUSE_EN. Thus USB cannot supply the host
     (JP1) with the firmware of today. A firmware change corrects this.
   - The flash pins /WP and /HOLD have no pull-up resistors.
   - `make_lpf.py --check` gives bank errors for some SRAM balls: the
     bank column of the table is old after the pin swap. All banks are
     at 3.3 V, thus the errors have no effect on the board.

   The review found these items correct: all 40 socket pins, all pads and
   directions of the six translators, the other balls of U1 (supply,
   GND, banks, the LPF against the board), the pins of the RP2354A, the
   channels and the default states of the isolators, and the nets of the
   schematic against the board. A new DRC and a new ERC gave no new
   error, and the fab files agreed with the board of that commit.

   Fifth review (11 November 2026), on the corrected board, with the
   same 15 areas and one more area: the new board against the board of
   the commit before. No blocker.
   - The placement is the same. Each pad has the same net as before,
     but ball R17 of U1 has no net and ball U17 has FLASH_CS_N.
   - A check that does not use the KiCad DRC found no two nets nearer
     than 0.089 mm, and each of the 179 nets is one piece.
   - The fab files agree with the board. The Gerber files have the three
     new dots at the correct corners.
   - Confirmed: the open solder jumpers JP1 and JP2 had solder paste on
     their pads, and the paste can close the 0.3 mm gap in the reflow
     oven. JP2 connects GND_USB to GND. Fixed: the pads of the jumper
     footprint have no paste (`jumper2()` in `make_fp.py`).
   - Fixed: the BOM has the part number 74LVC1G17GW (SOT353-1) for U16.
     Before, the part number had no package code.
   - Fixed: the assembly remark says that the y of the placement file is
     25.34 minus the y of the remark.

   Smaller items of the fifth review, to decide or to check on the first
   boards:
   - The pads of R34, R25, R9 and R11 and one pad of JP2 are 0.03 mm to
     0.17 mm under the edge of the header body, if the body is 2.54 mm
     wide. Measure a sample header.
   - +5V goes from socket pin 11 to the two buck converters on 0.2 mm
     tracks of 18 um copper, with no plane. The +1V1 tracks from L2 to
     the VCC balls of U1 have about 90 milliohm.
   - CFG0 and CFG2 have 10 kilohm pull-down resistors, and FLASH_CLK has
     no pull-up. The Lattice guide asks for lower values.
   - No bitstream setting gives a fast SPI clock. With the default clock
     the 85F loads in 6 to 8 seconds. Set the clock and the compression
     in `ecppack`.
   - The 12 MHz oscillator X2 (SiT8008) had no confirmed stock.
   - 130 tracks of 0.089 mm are outside the BGA areas, and the order
     remark gives 0.089 mm for the BGA areas. The form text gives
     0.089 mm for the board.
   - The quote form has 1 oz outer copper, and the stack-up has 18 um
     base copper plus plating. Ask PCBWay which value they use for
     0.089 mm tracks.
   - Z_A10, Z_A9 and Z_A12 go 11 mm to 14 mm along the gap between the
     GND and GND_USB planes.
   - Some through vias have the hole 0.03 mm to 0.08 mm from a small pad
     of the same net (for example Z_MREQ_N at U13 pad 9).
   - The module has no mark for pin 1 of the socket on the silkscreen.
6. Update the totals in [cost.md](cost.md).
   Status (10 November 2026): the parts total and the summary have the
   SRAM, with a price range. Do the item again when the owner selects the
   SRAM part and the 8-layer PCB quote is available.
   Status (10 November 2026): the SRAM part is selected, and the parts
   total has the IS61 ($113.39 for 5 boards). Only the 8-layer PCB quote
   is still open.
   Done (10 November 2026): the summary has the 8-layer quote for
   5 boards: PCB $851.73, assembly $141.75, about $312 a board. The
   50-board PCB line is still the 6-layer quote.
   Done (10 November 2026): the 50-board quote is in: PCB $975.27,
   assembly $724.72, about $143 a board.
7. Get the PCBWay quote and order the boards: 52.4 × 25.34 mm, 8 layers,
   HDI 1+1+4+1+1, 1.2 mm thick, with the files in `hardware/pcb/fab/`.
   The owner of the project sends the quote form and the order.
   Status (10 November 2026): the online quote is done (cost.md). The
   form settings and the short remarks are in pcb.md, "Order remarks for
   PCBWay". The top silkscreen now has the URL of the repository, the
   version "V0" and the licence. Still open: upload the files, the
   PCBWay review and the order.

## Z80 control of the extra hardware

Requirement: Z80 code can control all hardware that a real Z80 does not
have. A Z80 program can use each extra part, or remove each extra part.
With all extra parts removed, the module operates as a plain Z80 on the
bus.

The extra hardware:

- The internal ROM and RAM: the overlay pages of memory mode 1, the
  banked ROM and RAM of memory mode 2 (the SRAM), and the boot copy
  ([memory.md](memory.md)).
- The console ACIA and the console port of the USB-C connector
  ([console.md](console.md)).
- The debug port and the loader on the USB-C connector
  ([debugger.md](debugger.md), [loader.md](loader.md)).

Now the FPGA configuration and the settings in the flash select these
parts. Z80 code cannot change them.

1. Design a control register, for example an I/O port. Decide these
   items:
   - The port address. Find a method to move the port address, so that
     the port does not clash with the I/O of the host system.
   - A lock, for example a write sequence, so that a stray write does not
     remove a part.
   - The state after a reset. The settings in the flash give this state.
   - What a removed part does. A removed part does not answer at its
     addresses, and the cycle goes to the bus, as on a real Z80.
   - Whether Z80 code can remove the control register until the next
     reset, so that the I/O map is the same as on a real Z80.
   - Recovery. The USB side must always have access to the debug port
     ([recovery.md](recovery.md)). Thus Z80 code must not remove the
     debug port for the USB side, or a power cycle must restore the debug
     port.
2. Write the design in the docs, and add a requirement to
   [requirements.md](requirements.md).
3. Add the gateware and the tests (the test benches and the cosim).

Done (10 November 2026): [z80_control.md](z80_control.md) gives the
design, and `gateware/bus/z80r_ctl.sv` is the control port. All test
benches pass (31 in `gateware/bus`, the SRAM and the debug benches, and
the firmware host test). An independent review found no defect that stops
the merge. Open items:

- The default port is EEH. Check that EEH is free on the target systems.
- Z80 code can remove the debug unit, because the requirement asks for
  that. Then only /CORE_RESET (with a bus clock) or a power cycle restores
  the debug unit. Flag bit 5 of the flash header (`--dbg-locked`) keeps
  the debug unit on.
- No check stops a build with `CTL_BASE` equal to the port of the ACIA.
- Test /CORE_RESET from the firmware (SEND_BREAK) on the real board.
- The mean bus clock of the 85F build went from 17.8 MHz to 17.2 MHz.
  With the new pin assignment of the socket fix, the mean is 17.6 MHz.

## After the order

These items do not stop the order of the boards:

- Firmware: the pull-up on GPIO 13 for EFUSE_FLT_N. Done (10 November
  2026).
- Firmware and gateware: the safe mode and the A/B firmware images with
  "try before you buy" ([recovery.md](recovery.md)). The firmware is done
  (10 November 2026, 194 host test checks). Still to do: the emergency
  bitstream for the flash partition `safe_bitstream`. Also test the safe
  mode and an A/B update on the real board. The emergency
  bitstream is done (10 November 2026, [safe_bitstream.md](safe_bitstream.md)):
  `make safe` in `gateware/top` makes the images for the 85F (281892
  bytes) and the 12F, and a check of the routed pads makes sure that
  the bus pins float or stay high. Still to do: the tests on the real
  board.
- Gateware: the bus clock is 16.7 MHz. The target is 20 MHz. After the
  Z80 control port and the new pin assignment (10 November 2026), the mean
  of five seeds is 17.6 MHz.
  A patch to the z80fpga core (`gateware/top/z80fpga-wait-hold.patch`)
  gives a mean of 20.5 MHz and a minimum of 19.7 MHz (memory mode 2: mean
  25.7 MHz). The patch is not applied, because z80fpga is a different
  repository. Before you apply the patch there, run the full z80fpga tests
  (`make test-full`, `test-debug` and the RomWBW build).
  [bus_timing.md](bus_timing.md), "The /WAIT path and 20 MHz", gives the
  details.
- Hardware test: the SRAM pin timing on the real board.
