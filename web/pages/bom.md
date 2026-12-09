---
title: Bill of materials
lede: This page gives the BOM of the full version, the stock check of each BOM line and the parts that the project replaced. No board exists yet.
desc: The BOM of the z80replacement full version (LFE5U-85F), the stock checks of 11 November and 9 December 2026 and the part changes.
---

## What the BOM covers

This page gives the BOM of the full version. The full version has the
Lattice LFE5U-85F FPGA and a 2 MB SRAM. The lite version (LFE5U-12F, no
SRAM) uses the same PCB. But the lite version is not in the schematic
yet, and it has no BOM.

The BOM went to PCBWay on 12 November 2026. On 27 November 2026, the
order had 2 boards in one 1x2 panel, and PCBWay approved the PCB and the
assembly. On 10 December 2026, the repository records no payment for
the order. No board exists yet. Thus no board has a test result.

The BOM has 51 lines and 45 different part numbers. The script
`hardware/pcb/make_fab.py` makes one line for each group of parts with
the same manufacturer, part number, description and footprint. Each of
the six bus transceivers U10 to U15 has a line of its own, because each
transceiver has a different description (A0-A7, A8-A15 and other
signals). U18 and U19 also have one line each, because the two
descriptions give different output voltages (3.3 V and 1.1 V).

## The main parts

| Designators | Part | Function | Reason for the choice |
|---|---|---|---|
| U1 | Lattice LFE5U-85F-6MG285C | FPGA, holds the Z80 core | A mature open toolchain (yosys, nextpnr, Project Trellis). The 10 mm csfBGA285 package fits between the two rows of socket pins. |
| U5 | ISSI IS61WV20488FBLL-10BLI | SRAM, 2 MB (2M x 8), 10 ns | The same 48-ball footprint as the IS62WV20488FBLL-45BLI, which had no stock. Mouser had stock. |
| U17 | Winbond W25Q128JVPIQ | 128 Mbit QSPI flash for the bitstream and the ROM images | Costs less than a 64 Mbit flash in a 4 mm x 4 mm package. The -IQ type has the QE bit set. |
| U2 | Raspberry Pi RP2354A (RP2354A0A4) | USB microcontroller | One USB device with three functions: a JTAG adapter and two USB serial ports. 2 MB of flash in the package. The ADC can read the CC voltage for the USB power option, but the firmware does not read it yet. |
| U3, U4 | Skyworks Si8641BB-B-IU and Si8642EB-B-IU | Digital isolators between the USB side and the Z80 side | Two 4-channel parts in QSOP-16 for the 8 signals. U4 has a high default output. Thus the CPU core does not stay in reset when the module has no USB cable. The TI ISO7741 and ISO7742 had no Digi-Key stock. |
| U10 to U15 | Nexperia 74LVC4245ABQ,118 | 5 V bus transceivers | The 5 V A port reads a TTL logic 1 of 2.0 V. The SN74LVC8T245 does not. TI and Nexperia make the part. The DHVQFN24 package is small. |
| U22 | TI TPS259470ARPWR | eFuse for the USB power option | A current limit of about 1.5 A, an overvoltage cutoff at about 5.8 V and reverse current blocking. The RP2354A turns the eFuse on and off. |
| X1 | SiTime SiT8008BI-72-33E-25.000000G | 25 MHz oscillator for the FPGA | A 2.0 mm x 1.6 mm CMOS oscillator. The 25 MHz clock drives the SRAM controller with no PLL. |
| X2 | SiTime SiT8008BI-73-33E-12.000000G | 12 MHz oscillator for the RP2354A | A 12 MHz crystal in a 2.0 mm x 1.6 mm package has a high ESR. The RP2350 accepts a CMOS clock on XIN. Same family as X1. |
| J1 | GCT USB4105-GF-A | USB-C receptacle | A 16-pin USB 2.0 receptacle at one short end of the module. The repository gives no other reason for this part. |
| P1 | chxunda XDZ254C-1-20-Z-3.0-G1 | The 40 socket pins, 2 headers for each board | The 0.50 mm end of each pin fits a DIP socket. The two headers cost less than $1 a board. The Mill-Max 350-10-120-00-006000 header is the fallback. |

These documents give the details:
[fpga.md](/z80replacement/docs/fpga/) (U1),
[sram.md](/z80replacement/docs/sram/) (U5),
[usb_power.md](/z80replacement/docs/usb_power/) (U2, U3, U4, U22),
[bus_interface.md](/z80replacement/docs/bus_interface/) (U10 to U15),
[mechanical.md](/z80replacement/docs/mechanical/) (P1 and J1) and
[cost.md](/z80replacement/docs/cost/) (all parts). The
[Pricing](/z80replacement/pricing/) page gives the costs.

## The stock check

Each line of the BOM must have distributor stock before an order. The
last check of all BOM lines is from 9 December 2026, before the
payment ([bom_stock.md](/z80replacement/docs/bom_stock/)). That check
covers the 2 boards of the PCBWay order. The first check, of
11 November 2026, covers 5 boards.

### The check of 9 December 2026

Each line of the BOM had shelf stock for 2 boards at one distributor or
more. Chrome read the live Mouser, Digi-Key and LCSC pages of the lines
with little stock. Agents read the other lines, most of them on the
aggregator oemstrade.com.

| Designators | Part number | Stock read on 9 December 2026 | Note |
|---|---|---|---|
| U1 | LFE5U-85F-6MG285C | Mouser 104, Digi-Key 150 | Lead time 40 weeks for more |
| U3 | Si8641BB-B-IU | LCSC 13, Digi-Key 5 | Mouser 0 (25,273 on 11 November). The permitted Si8641BA-B-IUR: LCSC 1,655 |
| U5 | IS61WV20488FBLL-10BLI | Mouser 548 | Mouser only. PCBWay buys U5 from local stock in China |
| U6 | TLV75533PDBVR | LCSC C404027: 31,075 | LCSC only |
| U18, U19 | TLV62569DRLR | LCSC C163217: 3,415 | Digi-Key 4,974 (agent). No longer LCSC only |
| U22 | TPS259470ARPWR | LCSC C3662799: 5,220 | LCSC only |
| P1 | XDZ254C-1-20-Z-3.0-G1 | LCSC C19184352: 799 | LCSC only |
| C14 | CL10A226MP8NUNE (22 µF) | LCSC C86295: 1,886,690 | The LCSC page shows no "not recommended" flag |
| D2, D3 | APHHS1005LCGCK | LCSC C5354975: 4,080 (agent) | One source found |
| L1, L2 | DFE201610E-2R2M=P2 | LCSC C337891: 7,455 (agent) | Mouser 0 |
| X1 | SiT8008BI-72-33E-25.000000G | Mouser 158 | Lead time 6 weeks |
| X2 | SiT8008BI-73-33E-12.000000G | Mouser 190 | Lead time 6 weeks |

### Method of 11 November 2026

- The check read distributor pages in a web browser and by web fetch.
- When a distributor blocked a page, the check read an aggregator page
  (for example Findchips or oemstrade). A figure from an aggregator is
  not a figure from the distributor page.
- Chrome readings of live pages on 11 November 2026: Mouser for U1, U3,
  U4, U5, X1 and X2. LCSC for U3, four Samsung capacitors,
  TLV62569DRLR, TPS259470ARPWR and the P1 headers.
- The check also read Digi-Key for most of these parts.
- All other readings are agent readings of distributor pages or of
  aggregator pages.
- Only part numbers went to web services.

On 11 November 2026, each line of the BOM had stock at a distributor.
The check found no open problem.

### Lines with thin or single-source stock (11 November 2026)

| Designators | Part number | Stock read on 11 November 2026 | Note |
|---|---|---|---|
| U1 | LFE5U-85F-6MG285C | Mouser 104, Digi-Key Canada 150 | Lead time 40 weeks for more |
| U5 | IS61WV20488FBLL-10BLI | Mouser 548 | Mouser only. The 8 ns type -8BLI has a lead time of 12 weeks |
| P1 | XDZ254C-1-20-Z-3.0-G1 | LCSC C19184352: 798 | LCSC only |
| U18, U19 | TLV62569DRLR | LCSC C163217: 2,810 | LCSC only. Mouser 2, Digi-Key 0 |
| U22 | TPS259470ARPWR | LCSC C3662799: 3,078 | LCSC only |
| C14 | CL10A226MP8NUNE (22 µF) | LCSC C86295: 372,270 | LCSC only |
| C52, C55 | CL10A106KP8NNNC (10 µF) | LCSC C19702: 140,340 | LCSC only. A search result says that LCSC marks the part "not recommended for new designs" (not confirmed) |
| C53, C56, C57 | CL05A226MQ5QUNC (22 µF) | LCSC C105226: 140,024 | Mouser has restricted availability |
| R32 | RC0201FR-07453KL | Mouser 104 (aggregator) | Newark has 9,400 |
| X1 | SiT8008BI-72-33E-25.000000G | Mouser 163 | Tape and reel of 250 pieces |
| X2 | SiT8008BI-73-33E-12.000000G | Mouser 292 | Tape and reel of 250 pieces |
| D2, D3 | APHHS1005LCGCK | Digi-Key 112,650 (agent) | One distributor read |
| J1 | USB4105-GF-A | Digi-Key 263,569 (agent) | One distributor read |

### The checks of 27 November 2026

On 27 November 2026, PCBWay sent a quote file for the parts of 2 boards.
A check compared the quote file with the CSV file of the BOM. The check
used a script and an Excel export of the quote file. The 51 lines agree:
the designators, the quantities and the part numbers.

On the same day, a check read the distributor pages of U1 and U5 in
Chrome:

- U1: Digi-Key 150 in stock, Mouser 104 in stock.
- U5: Mouser 548 in stock, factory lead time 12 weeks. Mouser marks the
  part as moisture sensitive.

The quote gives a delivery time of 7 to 10 workdays for L4, U1, U2 and
X1. For U5, the quote asks if a part made in 2020 or later is
acceptable. The final price of U5 is the price on the day of the
purchase.

The answer of the owner on 27 November 2026 has these items:

- The owner asked PCBWay to buy U1 at Digi-Key and U5 at Mouser.
- The owner accepts a U5 from another source only with a date code of
  2020 or later. The part must be in the original sealed ISSI bag with
  a humidity card.
- The owner does not accept used parts or reballed parts.
- Before the purchase, PCBWay must send a photo of the label and the
  price.

The order stays turnkey: PCBWay buys all the parts. Consigned parts
from the owner save at most about $80 after the courier cost. But
PCBWay asks for 1 to 5 spares of expensive parts. Also, the assembly time
starts only when all parts are at PCBWay.

On 29 November 2026 (PCBWay date), PCBWay sent a new parts quote. U1 is
$101.835 (before: $128.82), and U5 stays at $34.213. PCBWay buys U5 from
local stock in China, because Mouser China does not sell the part.

On 30 November 2026, the owner asked PCBWay to confirm the U5 conditions
and to send the label photo before the purchase. On 3 December 2026,
the owner asked again, and also asked for the price before the
purchase. The
[Pricing](/z80replacement/pricing/) page gives the new quote.

On 4 December 2026 (PCBWay date), PCBWay answered that U5 comes from
local stock, not from a full reel. Thus PCBWay does not seal U5 again in
a bag. On 5 December 2026, the owner accepted this with these
conditions:

- The parts are new original ISSI parts with a date code of 2020 or
  later. The parts are not used, not removed from boards and not
  reballed.
- U5 is MSL 3 (168 hours floor life) on the Digi-Key page, read on
  4 December 2026. Thus PCBWay must bake U5 per J-STD-033 before the
  reflow.
- Before the purchase, PCBWay must send the photo of the label (date
  code and lot) and the price. The owner approves before PCBWay buys.

On 8 December 2026 (PCBWay date), PCBWay answered that the supplier
sends the photos only after the order. On 10 December 2026, the owner
accepted this with these conditions:

- Before the SMT assembly, PCBWay sends photos of the U5 label and of
  the top marking of the chip (date code and lot).
- No SMT assembly of the board, no part at all, before the owner
  approves the photos. Thus the factory cannot put the U5 BGA on the
  board later by rework.
- The conditions of 5 December 2026 stay.

## BOM changes

### The SRAM (9 and 10 November 2026)

The first design had a DDR3L (ISSI IS43TR16128DL, 2 Gbit). The DDR3L
escape of U1 was the main routing block of the PCB. 13 to 15 nets
stayed open. On 9 November 2026, the owner replaced the DDR3L with a
2 MB SRAM, the IS62WV20488FBLL-45BLI, to make the PCB routable. The
board then lost the 1.35 V buck converter U20 with L3, the DDR3L
passives, the VREF parts and the ferrite beads FB1 and FB2.

On 10 November 2026, the IS62WV20488FBLL-45BLI had no stock at LCSC,
Digi-Key, Mouser, Newark, Avnet or TME. Thus U5 became the
IS61WV20488FBLL-10BLI (10 ns). Mouser had 548 in stock. The package and
the footprint are the same.

The ball map of the IS61WV20488FBLL-10BLI is different. Thus the
schematic symbol changed, and the FPGA pin swap ran again. The SRAM
controller of the gateware did not change, and its simulation passes
again. [sram.md](/z80replacement/docs/sram/) gives the ball map and the
other replacement parts that the check compared.

### Parts with no stock (11 November 2026)

The stock check of 11 November 2026 found four part numbers with no
shelf stock, or with very low stock. The project replaced these parts.
The project also added a packing letter to the part number of X1.

| Designators | Old part number | New part number | Reason | Difference |
|---|---|---|---|---|
| U3 | Si8641BA-B-IU | Si8641BB-B-IU | No stock at Mouser and Digi-Key | Isolation rating 2.5 kV in place of 1.0 kV. The pins, the package, the speed and the default state (low) are the same |
| U4 | Si8642EA-B-IU | Si8642EB-B-IU | Mouser 3, Digi-Key 0 | Isolation rating 2.5 kV in place of 1.0 kV. The default output is high as before |
| 14 capacitors of 10 nF, 0201 (C16, C18 and others) | CL03B103KQ3NNNC (6.3 V) | CL03B103KP3NNNC (10 V) | A long lead time and a Digi-Key stock of 2 | A higher voltage rating |
| X2 | SiT8008BI-72-33E-12.000000 | SiT8008BI-73-33E-12.000000G | No stock on the shelf. Digi-Key programs the part to order | A stability of 50 ppm in place of 25 ppm. The package, the pins and the electrical limits are the same |
| X1 | SiT8008BI-72-33E-25.000000 | SiT8008BI-72-33E-25.000000G | No shelf stock for the part number with no letter | The packing letter G only (tape and reel of 250 pieces). X1 stays at 25 ppm |

The 50 ppm stability of X2 is sufficient. The RP2350 data sheet permits
1000 ppm for the external clock. USB full speed permits 2500 ppm. The
firmware and the gateware have no timing that depends on 25 ppm.

These five changes are only in `make_fab.py`. The table `FULL_MPN` maps
the values of the schematic symbols of U3, U4, X1 and X2 to the BOM part
numbers. The table `PASSIVE` has the new capacitor. Thus the footprints,
the placement file and the Gerber files did not change. The
[schematic sheets](/z80replacement/files/z80r-schematic.pdf) still show
Si8641BA-B-IU for U3, Si8642EA-B-IU for U4 and `-72-` in the value of
X2.

The BOM notes still permit the old parts of U3, U4 and X2. But the
stock check shows that the old parts are not available.

## The full BOM

The script `hardware/pcb/make_fab.py` makes the BOM from two files:
`hardware/schematic/parts.json` (the parts) and
`hardware/schematic/model.json` (the nets). The script is in the
repository at <https://github.com/avwohl/z80replacement>. The script
uses these rules:

- The value of each IC, oscillator and connector gives the part number.
  The table `FULL_MPN` adds the package code or the reel code, and maps
  the replaced parts.
- The script itself gives the part numbers of the inductors (L1, L2,
  L4), the button SW1, the LEDs D2 and D3 and the headers of P1.
- For each resistor and each capacitor, the script makes a
  specification. The voltage rating of a capacitor comes from the
  highest voltage of its two nets. The dielectric comes from the value.
- The table `PASSIVE` gives a manufacturer and a part number for each
  specification (11 November 2026). The note of each passive line lets
  PCBWay use an equivalent part.
- Solder jumpers (JP) and test pads (TP) are not parts. Thus the BOM
  does not list them.
- P1 has a quantity of 2, because two 20-pin headers make the 40 socket
  pins.

The column "Qty" gives the quantity for one board. The table has no
column for LCSC numbers.
[bom_stock.md](/z80replacement/docs/bom_stock/) gives the LCSC numbers
of some lines. The CSV file also has the column "Type" (SMD or THT).

The build makes the table again each time. The BOM of the PCBWay order
comes from commit `167c742` of 12 November 2026. On 29 November 2026,
the git log shows no later change to `make_fab.py`, `parts.json` and
`model.json`. Thus on that date the table agreed with the BOM of the
order.

<!-- BOM_TABLE -->

Download: [z80r-bom.csv](/z80replacement/files/z80r-bom.csv), the BOM as
a CSV file with all columns.

## Before each order

> **CAUTION:** DO A NEW STOCK CHECK OF EACH BOM LINE BEFORE EACH ORDER.
> Stock changes each day. The stock figures on this page are from 10, 11
> and 27 November 2026.

1. On the day of the order, read the stock of each BOM line at a
   distributor.
2. Compare each stock figure with the quantity of the order.
3. If a line has no stock, find a replacement part with the same
   footprint and pins.
4. Compare the data sheet of the replacement part with the data sheet
   of the old part.
5. Put the new part number in `make_fab.py` (table `FULL_MPN`, `MPN` or
   `PASSIVE`).
6. Do a stock check of the new part.
7. Record the date, the distributor, the stock and the source of each
   stock figure in [bom_stock.md](/z80replacement/docs/bom_stock/).
8. Run `make_fab.py` again to make a new BOM file.
9. Send the new BOM file to PCBWay for a new quote.
10. On the day of the payment, do the stock check again.
