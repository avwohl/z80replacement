# Memory

## Amount of RAM

The full version has 256 MB (2 Gbit) of RAM, if the parts fit on the
board (R10). The fallback is 32 MB (256 Mbit) of SDR SDRAM.

The Z80 addresses 64 KB. A RomWBW system uses 512 KB of ROM and 512 KB of
RAM. The rest of the 256 MB can hold RAM disks and ROM images.

## Why DDR3L

The largest SDR SDRAM chip is 512 Mbit (64 MB). Thus 256 MB of SDR SDRAM
needs four chips, and four chips do not fit. The ECP5 does not support DDR4.
DDR3L is the only memory type that gives 256 MB in one chip on an ECP5.

| Item | Selection |
|---|---|
| Type | DDR3L, 1.35 V, 16-bit, 2 Gbit (128M × 16) |
| Candidates | ISSI IS43TR16128, Micron MT41K128M16, Nanya, Alliance. Check each for stock and status. |
| Package | 96-ball FBGA, about 8 mm × 14 mm |
| FPGA pins | about 49, in the DDR-capable banks |
| Controller | LiteDRAM (BSD-2-Clause), which runs on the ECP5 with yosys and nextpnr |
| Precedent | The OrangeCrab board has an LFE5U-25F in csfBGA285 with 128 MB of DDR3L and LiteDRAM. |

A 4 Gbit (512 MB) part has the same package. The module uses 2 Gbit
because the Z80 cannot use more.

## Problems that DDR3L adds

- **Supply rails.** DDR3L needs 1.35 V for VDD and VDDQ, and a VREF of
  half of VDDQ. The ECP5 banks for DDR3L also operate at 1.35 V. See
  [usb_power.md](usb_power.md).
- **Pins.** The DDR3L banks operate at 1.35 V, so their unused pins cannot
  connect to the 3.3 V translators. Count the pins in each csfBGA285 bank.
  The 3.3 V banks must hold about 55 pins: the bus, the translator controls,
  the flash and the UART.
- **Layout.** DDR3L needs length-matched traces and controlled impedance.
  The traces are short on a board of this size, which helps.
- **Supply life.** Samsung stopped DDR3 production in 2024, and SK hynix
  stopped at the end of 2023. Micron, Nanya and ISSI continue to make
  DDR3. Before the schematic, find two sources of the selected part.
- **Area.** The 96-ball FBGA is larger than a 54-ball SDRAM. See
  [mechanical.md](mechanical.md).

If the placement study or the pin count fails, the full version uses
256 Mbit SDR SDRAM (ISSI IS42S16160J, Winbond W9825G6KH or Alliance
AS4C16M16SA) and a 3.3 V bank.

## Memory modes

The FPGA configuration selects one of these modes. The mode is also a
setting that the USB tool can change.

| Mode | Description | Lite | Full |
|---|---|---|---|
| 0, plain CPU | Every memory and I/O cycle goes to the bus. The module is a Z80 and nothing more. This is the default. | yes | yes |
| 1, overlay | Address ranges that the user selects come from internal memory. The bus interface does not assert /MREQ for these ranges. All other cycles go to the bus. | up to 64 KB | yes |
| 2, banked | The module contains the banked ROM and RAM of a RomWBW system: 32 KB banks, bank select at ports 78h and 7Ch, as in z80fpga. The system then needs no memory board. | no | yes |

Mode 2 uses the bank scheme of the RomWBW SBC and MBC boards. Other bank
schemes, for example the RC2014 512K ROM 512K RAM module, are a later
addition.

## Access time

In mode 1 and mode 2, the internal memory must deliver data before the CPU
reads it. An opcode fetch gives about 1.5 T-states from the address to the
data read:

| Bus clock | Time for an opcode fetch |
|---|---|
| 4 MHz | about 375 ns |
| 7.3728 MHz | about 200 ns |
| 10 MHz | about 150 ns |
| 20 MHz | about 75 ns |

A random DDR3L access through LiteDRAM, plus the clock domain crossing,
takes some tens of nanoseconds more than an SDR SDRAM access. Up to
10 MHz, which is the required range (see [clock_speeds.md](clock_speeds.md)),
the time is sufficient. At 20 MHz, the module puts the most used area in
block RAM (the 85F has 468 KB), or inserts internal wait states as a
setting. Measure the real latency in simulation in phase 1.

## Configuration flash

A 128 Mbit QSPI NOR flash holds the FPGA configuration and the ROM images.
The LFE5U-85F bitstream is a few megabytes. The rest of the flash holds ROM
images, for example a 512 KB RomWBW image. At power-up, the FPGA copies the
selected ROM image from flash to internal memory.
