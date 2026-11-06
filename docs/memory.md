# Memory

## Amount of RAM

The request says "256mb". This plan reads that as 256 megabits (32 MB),
for these reasons:

- 256 Mbit is a standard size of SDR SDRAM in one small package.
- The Z80 addresses 64 KB. A RomWBW system uses 512 KB of ROM and 512 KB of
  RAM. 32 MB is 32 times more than a RomWBW system uses, and the extra
  space can hold RAM disks and ROM images.
- 256 MB (2 Gbit) needs DDR3 memory. DDR3 needs more FPGA pins, a
  termination supply, a more difficult PCB and a more complex controller.
  See [open_questions.md](open_questions.md).

## The SDRAM part

| Item | Selection |
|---|---|
| Type | SDR SDRAM, 3.3 V, 16-bit, 256 Mbit (16M × 16) |
| Candidates | ISSI IS42S16160J, Winbond W9825G6KH, Alliance AS4C16M16SA |
| Package | 54-ball BGA (8 mm × 8 mm) if available, else TSOP-II 54 (22.2 mm × 10.2 mm) |
| FPGA pins | 38 |
| Clock | 100 MHz to 133 MHz from the local oscillator and an ECP5 PLL |

SDR SDRAM has three or more manufacturers, a simple interface and a long
production history, which helps R14. The z80fpga project already has an
SDRAM backing store that runs on the Icepi Zero (ECP5) with open tools.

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
reads it. At 20 MHz, an opcode fetch gives about 1.5 T-states (75 ns) from
the address to the data read. A random SDRAM access at 100 MHz, plus the
clock domain crossing, is close to this limit.

The plan has three steps for this problem:

1. Measure the real latency of the SDRAM controller in simulation.
2. If the latency is too long at the fastest bus clock, put the most used
   area (the low 64 KB, or the common bank) in block RAM. The 85F has
   468 KB of block RAM.
3. As a last choice, the core inserts internal wait states for internal
   memory only. This changes software timing, so it is a setting and not
   the default.

At 4 MHz to 10 MHz, which covers most RC2014 systems (7.3728 MHz), the
SDRAM latency is not a problem.

## Configuration flash

A 128 Mbit QSPI NOR flash holds the FPGA configuration and the ROM images.
The LFE5U-85F bitstream is a few megabytes. The rest of the flash holds ROM
images, for example a 512 KB RomWBW image. At power-up, the FPGA copies the
selected ROM image from flash to internal memory.
