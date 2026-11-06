# Mechanical design and PCB

## Outline

A 600 mil DIP-40 has two rows of 20 pins. The rows are 15.24 mm apart, and
the pins are 2.54 mm apart. The plastic body is about 52.5 mm long. Get the
exact limits from the Zilog package drawing before the PCB layout.

| Item | Value |
|---|---|
| Board length | 52.5 mm maximum |
| Board width | 15.24 mm plus the pin pad, about 16 mm maximum |
| Height above the socket | not limited by R2. Target 10 mm or less. |

Chips and capacitors near the Z80 socket on the host board limit the
overhang. The board must not be longer or wider than the Z80 body plus its
pins.

## Socket pins

The module needs 40 male pins that fit a DIP socket. Turned (machined)
pins from Mill-Max or Preci-Dip fit both leaf sockets and turned-pin
sockets. These pins are through-hole parts. PCBWay solders through-hole
parts during assembly, so R13 stays true.

CAUTION: A HOST BOARD WITH A SOLDERED Z80 AND NO SOCKET CANNOT TAKE THE
MODULE. The Z80 must first be removed and a socket installed.

The pin holes take the two long edges of the board, about 1.5 mm to 2 mm on
each edge, on all layers. The space between the pin rows is about 12 mm
wide.

## Area budget

These are first estimates, with space around each part for routing.

| Part | Package | Area (mm²) |
|---|---|---|
| ECP5 | csfBGA285, 10 × 10 | 144 |
| DDR3L | 96-ball FBGA, about 8 × 14 | 140 |
| QSPI flash | 8-pin leadless | 30 |
| Translators U1–U6 | DHVQFN24, 3.5 × 5.5, six parts | 150 |
| CLK buffer U7 | SOT-363 or smaller | 5 |
| USB-C receptacle | about 9 × 7.5 | 68 |
| RP2354A and crystal | QFN-60, 7 × 7 | 60 |
| Isolators | 2 × SSOP-16 | 60 |
| Regulators and inductors | 4 rails and VREF on the Z80 side, 1 on the USB side | 95 |
| Oscillator, LEDs, jumpers | | 20 |
| Total, without decoupling capacitors | | about 770 |

The board is about 52 mm × 15 mm = 780 mm² per side. The pin edges remove
about 190 mm². Thus one side has about 590 mm², which is less than the
budget. The full version needs parts on both sides, or two boards.

## Layout choices

| Choice | Description | Advantages | Problems |
|---|---|---|---|
| A, one board, parts on two sides | 6-layer HDI board. Tall parts on the top. Thin parts (translators, capacitors) on the bottom, between the pin rows. | One board, no board-to-board connector. | The bottom parts must clear the socket. Some sockets have a plastic bar between the rows. |
| B, two boards | The lower board has the pins, the translators and the 5 V input. The upper board has the FPGA, DDR3L, flash, USB and isolator. A board-to-board connector joins them. | Each board is simpler. The lower board can be a 4-layer board with no HDI. | Two boards, a connector with about 60 contacts, more height. |

Choice A is the first choice. Do a placement study in KiCad before the
schematic is complete. Measure the space under the board with the common
sockets: a leaf socket, a turned-pin socket and a ZIF socket. Then decide.

## PCB technology

The csfBGA285 has a 0.5 mm ball pitch. Standard PCB vias are too large to
go between 0.5 mm balls. The board needs one of these:

- laser microvias (HDI)
- vias in pads, filled and plated over (VIPPO)

PCBWay offers both. HDI costs more than a standard board. Get a quotation
for 5 and for 50 boards at the placement study step.

The lite version uses the same PCB. Thus the lite version also needs HDI.
If the lite version must cost much less, a separate lite PCB with an FPGA
in a larger-pitch package is possible. This document does not plan that
board.

## Assembly at PCBWay

For each version, PCBWay needs:

- Gerber files and drill files
- a bill of materials with manufacturer part numbers
- a component placement file (CPL)

KiCad writes all three. A KiCad plugin can write them in the PCBWay format.
The bill of materials for the two versions differs: the lite version does
not fit the DDR3L or its regulators, and uses the LFE5U-12F.

Order a small first batch. Check each board with the bring-up steps in
[plan.md](plan.md) before a larger order.
