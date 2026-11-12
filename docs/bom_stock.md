# BOM stock check

## Purpose

Each line of the BOM must have distributor stock before an order. The BOM
is `hardware/pcb/fab/z80r-bom.csv`. The script `hardware/pcb/make_fab.py`
generates the BOM. This file records the stock check of 11 November 2026
and the BOM changes that the check caused.

Stock changes each day. Do the check again on the day of each order, and
on the day of the payment.

## Open problems

None on 11 November 2026. Two points of the first check are closed:

- The packing letter G of X1 and X2. The data sheet of the SiT8008B
  (Rev 1.08) does not define the letter G. The Mouser product page of the
  SiT8008BI-73-33E-12.000000G gives "250 pcs T&R", packaging "Reel" and
  "Cut Tape", and a factory pack quantity of 250. Thus G is a packing
  code.
- U3. The first replacement was the Si8641BA-C-IU. The data sheet of the
  Si864x (Rev 2.16) does not define the letter after the first dash
  (B or C). Thus the BOM has the Si8641BB-B-IU. The data sheet row of
  the Si8641BB-B-IU is the row of the Si8641BA-B-IU with an isolation
  rating of 2.5 kV in place of 1.0 kV.

## Method

- Distributor pages were read in a web browser and by web fetch. A page
  that a distributor blocked was read through an aggregator page (for
  example Findchips or oemstrade). The column "Source" shows which.
- Chrome readings of live pages, 11 November 2026:
  - Mouser: U1, U3, U4, U5, X1 and X2. LCSC: U3.
  - LCSC: CL03B103KP3NNNC, CL10A226MP8NUNE, CL05A226MQ5QUNC and
    CL10A106KP8NNNC.
  - LCSC: TLV62569DRLR, TPS259470ARPWR and the P1 headers.
  - Digi-Key was also read for most of these parts.
- All other readings are agent readings of distributor pages or of
  aggregator pages. A figure from an aggregator is not a figure from the
  distributor page.
- Only part numbers were sent to web services.

## Stock of the new BOM

The column "Qty" is the quantity for each board. The check covers 5
boards. Where a reading covers 50 boards, the note says so only if the
stock is thin.

Stock by line of the BOM:

| Part number | Designators | Qty | Distributor and stock read | Note |
|---|---|---|---|---|
| CL03A104KP3NNNC | C1, C3, C5, C7, C9, C11 | 6 | TME 4,996, Avnet 50,000 (agent) | |
| CL03A104KQ3NNNC | 39 capacitors | 39 | TME 25,966, LCSC 548,928 (agent) | |
| CL10A226MP8NUNE | C14 | 1 | LCSC C86295 372,270 (Chrome) | LCSC only. Mouser 0, Digi-Key 0 |
| CL05A106MQ5NUNC | C15, C31 | 2 | TME 553,384, Mouser 20,000 (agent) | |
| CL03B103KP3NNNC | 14 capacitors | 14 | LCSC C87461 67,250 (Chrome) | New part. Digi-Key HK 3,147,479 (agent) |
| CL10A475KQ8NNNC | C26, C62, C63, C64 | 4 | TME 159,419, LCSC 1,116,200 (agent) | |
| CL03A105KQ3CSNC | C50, C58, C59, C61 | 4 | Digi-Key 460,752, Mouser 6,803 (agent) | |
| GRM0335C1E6R8CA01D | C51, C54 | 2 | Digi-Key 120,000, Mouser 14,947 (agent) | |
| CL10A106KP8NNNC | C52, C55 | 2 | LCSC C19702 140,340 (Chrome) | LCSC only. Digi-Key 0, Mouser 0. A search result says that LCSC marks the part "not recommended for new designs" (not confirmed) |
| CL05A226MQ5QUNC | C53, C56, C57 | 3 | LCSC C105226 140,024 (Chrome) | Thin. Mouser has restricted availability. Future 780,000 (agent) |
| CL05A105KA5NQNC | C60 | 1 | Mouser 369,171 (agent) | |
| GRM033R71E103KE14D | C79 | 1 | Newark 224,231, Mouser 125,000 (agent) | |
| USBLC6-2SC6 | D1 | 1 | Digi-Key 27,230, TME 143,794 (agent) | |
| APHHS1005LCGCK | D2, D3 | 2 | Digi-Key 112,650 (agent) | One source only |
| USB4105-GF-A | J1 | 1 | Digi-Key 263,569 (agent) | One source only |
| DFE201610E-2R2M=P2 | L1, L2 | 2 | Digi-Key 72,175 (agent) | |
| AOTA-B201610S3R3-101-T | L4 | 1 | Digi-Key 3,426 (agent) | |
| XDZ254C-1-20-Z-3.0-G1 | P1 (2 pieces) | 2 | LCSC C19184352 798 (Chrome) | LCSC only |
| RC0201FR-075K1L | R3, R4 | 2 | Mouser 274,245 (aggregator) | |
| RC0201FR-0710KL | 20 resistors | 20 | Mouser 7,382,456 (aggregator) | Digi-Key 0 |
| RC0201FR-07470RL | R17, R19 | 2 | Mouser 283,672 (aggregator) | |
| RC0201FR-074K7L | R23 to R26, R41, R42 | 6 | Mouser 2,946,450 (aggregator) | |
| RC0201FR-071KL | R28, R29, R40, R47 | 4 | Mouser 662,472 (aggregator) | |
| RC0201FR-07453KL | R32 | 1 | Newark 9,400, Mouser 104 (aggregator) | Thin at Mouser |
| RC0201FR-07100KL | R33, R34, R43, R45 | 4 | Mouser 2,732,992 (aggregator) | |
| RC0201FR-07120KL | R35 | 1 | Mouser 136,786 (aggregator) | |
| RC0201FR-0727RL | R36, R37 | 2 | Mouser 95,000 (aggregator) | |
| RC0201FR-0733RL | R38 | 1 | Mouser 1,350,028 (aggregator) | |
| RC0201FR-07383KL | R44 | 1 | Mouser 120,000 (aggregator) | |
| RC0201FR-072K21L | R46 | 1 | Newark 19,591, LCSC 8,900 (aggregator) | Mouser 0 |
| KXT311LHS | SW1 | 1 | Digi-Key 9,014 (agent) | Orderable name KXT-311-LHS |
| LFE5U-85F-6MG285C | U1 | 1 | Mouser 104 (Chrome), Digi-Key Canada 150 (agent) | Thin. Lead time 40 weeks for more |
| RP2354A0A4 (SC1511-A4) | U2 | 1 | Digi-Key 8,955 and 5,522 (agent) | |
| Si8641BB-B-IU | U3 | 1 | Mouser 25,273 (Chrome) | LCSC C6488071: 13 |
| Si8642EB-B-IU | U4 | 1 | Mouser 1,077 (Chrome), Digi-Key Canada 2,221 (agent) | |
| IS61WV20488FBLL-10BLI | U5 | 1 | Mouser 548 (Chrome) | Mouser only. Digi-Key 0, LCSC 0 |
| TLV75533PDBVR | U6 | 1 | LCSC C404027 75,495 (agent) | |
| 74LVC4245ABQ,118 | U10 to U15 | 6 | Digi-Key Canada 13,590 (agent) | |
| 74LVC1G17GW,125 | U16 | 1 | Digi-Key UK 54,000 (agent) | |
| W25Q128JVPIQ | U17 | 1 | Digi-Key Canada 83,314 (agent) | |
| TLV62569DRLR | U18, U19 | 2 | LCSC C163217 2,810 (Chrome) | LCSC only. Mouser 2, Digi-Key 0 |
| TLV75525PDRVR | U21 | 1 | LCSC C544744 1,100, Digi-Key UK 3,490 (agent) | |
| TPS259470ARPWR | U22 | 1 | LCSC C3662799 3,078 (Chrome) | LCSC only. Mouser 0, Digi-Key UK 0 |
| SiT8008BI-72-33E-25.000000G | X1 | 1 | Mouser 163 (Chrome) | Thin. Packing letter G: tape and reel of 250 pieces |
| SiT8008BI-73-33E-12.000000G | X2 | 1 | Mouser 292 (Chrome) | Thin. 50 ppm. Packing letter G: tape and reel of 250 pieces |

## BOM changes

The footprints, the placement file and the Gerber files did not change.
The script `make_fab.py` maps the values of the schematic symbols to the
BOM part numbers (table `FULL_MPN`). The schematic symbols still have the
names Si8641BA-B-IU and Si8642EA-B-IU, and the value of the oscillator X2
still has `-72-`. Thus the schematic and the board files did not change.

- U3: Si8641BA-B-IU to Si8641BB-B-IU. The old part has no stock at Mouser
  and Digi-Key. The new part has an isolation rating of 2.5 kV in place
  of 1.0 kV. The pins, the package, the speed and the default state (low)
  are the same (data sheet Rev 2.16, table 1.1).
- U4: Si8642EA-B-IU to Si8642EB-B-IU. The old part has Mouser 3 and
  Digi-Key 0. The new part has an isolation rating of 2.5 kV in place of
  1.0 kV. The default output is high as before.
- 14 capacitors of 10 nF, 0201 (C16, C18 and others): CL03B103KQ3NNNC
  (6.3 V) to CL03B103KP3NNNC (10 V). The old part has a long lead time
  and a Digi-Key stock of 2. The new part has a higher voltage rating.
- X2: SiT8008BI-72-33E-12.000000 to SiT8008BI-73-33E-12.000000G. The old
  part has no stock on the shelf. Digi-Key programs it to order. The new
  part has a stability of 50 ppm in place of 25 ppm. The package, the pins
  and the electrical limits are the same. The RP2350 data sheet permits
  1000 ppm for the external clock. USB full speed permits 2500 ppm. The
  firmware and the gateware have no timing that depends on 25 ppm.
- X1: the BOM adds the packing letter G: SiT8008BI-72-33E-25.000000G. The
  agent reading found no shelf stock for the part number with no letter.
  The Mouser page shows a stock of 163 for the part number with the
  letter G. X1 stays at 25 ppm.

The BOM notes still permit the old parts of U3, U4 and X2. The stock check
shows that the old parts are not available.

## Lines with thin or single-source stock

- U1 LFE5U-85F-6MG285C: Mouser 104, Digi-Key Canada 150. Lead time 40
  weeks for more.
- U5 IS61WV20488FBLL-10BLI: Mouser only, 548. The 8 ns type -8BLI has a
  lead time of 12 weeks.
- P1 headers XDZ254C-1-20-Z-3.0-G1: LCSC only, 798.
- U18, U19 TLV62569DRLR: LCSC only, 2,810.
- U22 TPS259470ARPWR: LCSC only, 3,078.
- C14 CL10A226MP8NUNE (22 uF), C52 and C55 CL10A106KP8NNNC (10 uF):
  Samsung parts, LCSC only.
- C53, C56 and C57 CL05A226MQ5QUNC: LCSC 140,024. Mouser has restricted
  availability.
- R32 RC0201FR-07453KL: Mouser 104. Newark has 9,400.
- X2 SiT8008BI-73-33E-12.000000G: Mouser 292.
- X1 SiT8008BI-72-33E-25.000000G: Mouser 163.
- APHHS1005LCGCK (D2, D3) and USB4105-GF-A (J1): one distributor read.
