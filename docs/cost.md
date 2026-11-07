# Cost

This file gives the cost of one module: the parts, the PCB and the
assembly at PCBWay. It gives two order sizes, 5 boards and 50 boards, and
two versions, full and lite ([fpga.md](fpga.md)).

All prices are in US dollars, without tax, duty or shipping. I read them on
6 November 2026 from the Digi-Key web site and from the PCBWay quote forms,
unless a line says otherwise. Prices and stock change often. Check them
again before an order.

## Summary

| Per board | Full, 5 boards | Full, 50 boards | Lite, 5 boards | Lite, 50 boards |
|---|---|---|---|---|
| Parts | $143 | $139 | $74 | $73 |
| PCB, 6-layer HDI | $98 | $11 | $98 | $11 |
| Assembly | $23 | $12 | $23 | $12 |
| **Total per board** | **about $264** | **about $162** | **about $195** | **about $96** |
| **Total for the order** | **about $1,320** | **about $8,100** | **about $970** | **about $4,800** |

The largest costs:

1. The FPGA: $69.63 for the LFE5U-85F, $23.02 for the LFE5U-12F.
2. The 40 socket pins: $29.72 for two Mill-Max headers. A cheaper pin can
   save most of that (see the notes on the parts).
3. For 5 boards, the PCB: $488.77 for all 5. The setup cost, not the board
   area, sets that price. 50 boards cost only $539.90.
4. For the full version, the DDR3L: $22.36.

The order totals do not include shipping. PCBWay gave $26.55 for DHL to the
USA for 5 bare PCBs.

## Parts, full version

The per-board quantity of each part is in the "Qty" column. "5 boards" and
"50 boards" give the unit price at the order quantity, where Digi-Key shows
a price break. Where it shows no break, both columns have the same price.

| Ref | Part (MPN) | Qty | 5 boards | 50 boards | Source and stock |
|---|---|---|---|---|---|
| U1 | Lattice LFE5U-85F-6MG285C | 1 | $69.63 | $66.44 | Digi-Key, 150 in stock, 40 weeks from the factory |
| U5 | ISSI IS43TR16128DL-125KBLI, DDR3L 2 Gbit x16 | 1 | $22.36 | $22.36 | Digi-Key, 157 in stock |
| U2 | Raspberry Pi RP2354A (SC1511-A4) | 1 | $1.15 | $1.15 | Digi-Key, 9,008 in stock |
| U17 | Winbond W25Q128JVPIQ, 128 Mbit QSPI | 1 | $1.81 | $1.81 | aggregator, Digi-Key price |
| U3 | Skyworks Si8641BA-B-IU, 3 forward + 1 reverse | 1 | $3.52 | $3.52 | Digi-Key |
| U4 | Skyworks Si8642BA-B-IU, 2 forward + 2 reverse | 1 | $3.52 | $3.52 | Digi-Key, 4,151 in stock |
| U10–U15 | Nexperia 74LVC4245ABQ,118 (DHVQFN24) | 6 | $0.67 | $0.67 | Digi-Key, 13,590 in stock |
| U16 | Nexperia 74LVC1G17GW | 1 | $0.14 | $0.14 | Digi-Key |
| U6 | TI TLV75533PDBVR, 3.3 V LDO | 1 | $0.13 | $0.11 | LCSC |
| D1 | ST USBLC6-2SC6, USB ESD | 1 | $0.13 | $0.13 | LCSC |
| U18–U20 | TI TLV62569DRLR, buck converter | 3 | $0.24 | $0.24 | Digi-Key |
| U21 | TI TLV75525PDRVR, 2.5 V LDO | 1 | $0.15 | $0.15 | LCSC |
| X1 | SiTime SiT8008BI-72-33E-25.000000, 25 MHz | 1 | $2.30 | $1.81 | Digi-Key, 15,714 at the factory |
| U22 | TI TPS259470ARPWR, eFuse for the USB power option | 1 | $1.48 | $1.48 | Digi-Key |
| Y1 | 12 MHz crystal, 2.0 × 1.6 mm | 1 | $0.50 | $0.50 | assumed, no part found |
| J1 | GCT USB4105-GF-A, USB-C | 1 | $0.73 | $0.44 | Digi-Key, Rutronik |
| L1–L3 | Murata DFE201610E-2R2M, 2.2 µH | 3 | $0.11 | $0.11 | LCSC |
| L4 | Abracon AOTA-B201610S3R3-101-T, 3.3 µH | 1 | $0.29 | $0.29 | LCSC |
| P1 | Mill-Max 350-10-120-00-006000, 20-pin turned-pin header | 2 | $14.86 | $14.86 | Digi-Key |
| C, R, LED | About 55 capacitors, 30 resistors, 2 LEDs | | | | LCSC, about $0.65 a board |
| | **Total per board** | | **$143.28** | **$139.29** | |

Notes on the parts:

- **DDR3L, not DDR3.** In the ISSI names, "DL" is the 1.35 V DDR3L part.
  The IS43TR16128D without the L is a 1.5 V DDR3 part. Do not order it. The
  IS43TR16128DL-107MBLI (744 in stock, same price) is also correct.
- **Isolators.** Digi-Key has no TI ISO7741DBQR or ISO7742DBQR in stock
  (back order only). The Skyworks Si8641 and Si8642 have the same 16-pin
  package. Compare the pinout and the default output state with
  [usb_power.md](usb_power.md) before the schematic. LCSC had a small stock
  of the ISO7742DBQR at about $2.01.
- **Socket pins.** The Mill-Max header costs $14.86 at Digi-Key. Get
  quotations for turned-pin headers from Preci-Dip and from Asian makers
  at LCSC, and check that the pin fits a DIP socket.
- **Flash.** The W25Q128JVPIQ is a 6 mm × 5 mm WSON-8. The placement study
  has a 4 mm × 4 mm package. Use a 4 × 4 part, or change the footprint.
- **Crystal.** No 12 MHz crystal in the 2.0 × 1.6 mm package was found.
  Abracon ABM8W (3.2 × 2.5 mm) costs about $0.63, but needs more area.
- **The FPGA lead time.** Digi-Key has 150 LFE5U-85F and 153 LFE5U-12F in
  stock. After that stock, the factory lead time is 40 weeks. Buy the
  FPGAs early. The LFE5U-25F had no stock (168 expected in January 2027).

## Parts, lite version

The lite version uses the LFE5U-12F and does not fit the DDR3L, the 1.35 V
buck converter and the DDR3L capacitors.

| Change from the full version | 5 boards | 50 boards |
|---|---|---|
| Full version | $143.28 | $139.29 |
| Remove LFE5U-85F | −$69.63 | −$66.44 |
| Remove DDR3L | −$22.36 | −$22.36 |
| Remove one buck converter | −$0.24 | −$0.24 |
| Add LFE5U-12F-6MG285C (Digi-Key, 153 in stock) | +$23.02 | +$23.02 |
| **Total per board, lite version** | **$74.07** | **$73.27** |

## PCB

Quote from the PCBWay online form (Standard PCB, material "HDI
(Buried/blind vias)"):

- 52.5 mm × 17.34 mm, single pieces, 6 layers
- FR-4 TG150, 1.0 mm thick
- 4/4 mil track and space, 0.15 mm minimum hole
- immersion gold (ENIG), 1 oz outer and inner copper
- build time 10 to 11 days

| Quantity | Total | Per board |
|---|---|---|
| 5 | $488.77 | $97.75 |
| 10 | $494.45 | $49.45 |
| 50 | $539.90 | $10.80 |
| 100 | $596.69 | $5.97 |

The form says that the price is for a 1+N+1 HDI structure, and that the
final price comes after PCBWay reviews the files. A board with more than
one level of microvias costs more. Order 10 boards in place of 5: they
cost only $5.68 more.

## Assembly

Quote from the PCBWay assembly form:

- turnkey (PCBWay buys the parts), single pieces, both sides
- 33 unique parts, 114 SMD parts per board
- 9 BGA, QFN and fine-pitch parts per board
- 2 through-hole parts (the pin headers)

| Quantity | Total | Per board |
|---|---|---|
| 5 | $113.60 | $22.72 |
| 20 | $482.55 | $24.13 |
| 50 | $597.93 | $11.96 |
| 200 | $936.96 | $4.68 |

This price is for the assembly work only. The parts are a separate cost:
with turnkey assembly, PCBWay buys them and adds their price after the
review. The form gives no separate stencil or X-ray line. The review can
change these prices.

## Turnkey or consigned parts

PCBWay can buy all the parts (turnkey), take parts from the customer
(consigned), or do both (combo). Turnkey is the easier choice for the
common parts. For the FPGA, the DDR3L and the RP2354A, check the stock
first. If PCBWay cannot get one of them, buy that part from Digi-Key and
send it to PCBWay in its sealed moisture barrier bag.

## How to get exact numbers

1. Make the KiCad layout, the Gerber files, the BOM and the placement file.
2. Upload them to the PCBWay forms. PCBWay then reviews the HDI structure,
   the assembly and the turnkey parts, and gives the final prices.
3. Put the final prices in this file.

## Sources

- [Digi-Key, LFE5U-85F-6MG285C](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5U-85F-6MG285C/6173839)
- [Digi-Key, LFE5U-12F-6MG285C](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5U-12F-6MG285C/6173821)
- [Digi-Key, LFE5U-25F-6MG285C](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5U-25F-6MG285C/6173827)
- [Digi-Key, search IS43TR16128DL](https://www.digikey.com/en/products/result?keywords=IS43TR16128DL)
- [Digi-Key, search RP2354A](https://www.digikey.com/en/products/result?keywords=RP2354A)
- [Digi-Key, search 74LVC4245ABQ](https://www.digikey.com/en/products/result?keywords=74LVC4245ABQ)
- [Digi-Key, ISO7742DBQR](https://www.digikey.com/en/products/detail/texas-instruments/ISO7742DBQR/7794739)
- [Digi-Key, search SI8641BA-B-IU](https://www.digikey.com/en/products/result?keywords=Si8641BA-B-IU)
- [Digi-Key, search 350-10-120-00-006000](https://www.digikey.com/en/products/result?keywords=350-10-120-00-006000)
- [Digi-Key, SIT8008BI-72-33E-25.000000](https://www.digikey.com/en/products/detail/sitime/SIT8008BI-72-33E-25-000000/10769862)
- [Digi-Key, TLV62569DRLR](https://www.digikey.com/en/products/detail/texas-instruments/TLV62569DRLR/7805188)
- [Digi-Key, TPS259470ARPWR](https://www.digikey.de/en/products/detail/texas-instruments/TPS259470ARPWR/14123984)
- [LCSC, W25Q128JV](https://www.lcsc.com/product-detail/C2803379.html)
- [LCSC, ISO7742DBQR](https://lcsc.com/product-detail/Digital-Isolators_Texas-Instruments-ISO7742DBQR_C2868557.html)
- [LCSC, TLV75533PDBVR](https://www.lcsc.com/product-image/C404027.html)
- [LCSC, USBLC6-2SC6](https://lcsc.com/product-detail/image/USBLC6-2SC6_C7519.html)
- [LCSC, TLV75525PDRVR](https://www.lcsc.com/product-image/C544744.html)
- [LCSC, DFE201610E-2R2M](https://lcsc.com/product-detail/Inductors-SMD_Murata-Electronics-DFE201610E-2R2M-P2_C337891.html)
- [LCSC, AOTA-B201610S3R3-101-T](https://www.lcsc.com/product-detail/C42411119.html)
- [Findchips, USB4105-GF-A](https://www.findchips.com/search/USB4105-GF-A)
- [PCBWay PCB quote form](https://www.pcbway.com/orderonline.aspx)
- [PCBWay assembly quote form](https://www.pcbway.com/quotesmt.aspx)
