# Requirements

This file lists what the module must do. Each requirement has an
identifier, so that the other documents can refer to it.

## Why the project exists

Zilog (a Littelfuse company) issued an end-of-life notice for the Z84C00
family on 15 April 2024. The last-time-buy date was 14 June 2024. The
Z84C00 is the standalone CMOS Z80 in DIP-40 and other packages. Kit
suppliers such as [RC2014](https://rc2014.co.uk/) use the DIP-40 part.
When the remaining stock is gone, these kits need a different CPU.

## Requirements

| ID | Requirement |
|---|---|
| R1 | The module plugs into a Z80 DIP-40 socket and replaces the Z80 CPU. |
| R2 | Target: the module has the same length and width as a DIP-40 Z80. The module can be taller than the chip. Status: the length is met (52.4 mm). The width is not met: the board is 25.34 mm wide, 4 mm wider than the DIP-40 outline on each long side (8 mm in total). The strips hold the long tracks to the socket pins and have no parts. See [mechanical.md](mechanical.md). |
| R3 | The module drives and receives 5 V Z80 bus levels. The FPGA operates at 3.3 V or less, so the module has level translators. |
| R4 | The module puts the address bus, the data bus, MREQ, IORQ, RD and WR into the high-impedance state when a real Z80 does: during reset and after BUSACK. |
| R5 | Every bus cycle that goes outside the module has Z80 timing. Required, from DC to 10 MHz: the bus signals meet the AC limits of the Z84C0010, at each clock in this range. A limit that the data sheet gives as a function of the clock period uses the clock of the host. Required: a memory or I/O board that operates with a real Z84C0010 at a clock of 10 MHz or less also operates with the module at that clock, with no change. Goal, from 10 MHz to 20 MHz: the bus signals meet the AC limits of the Z84C0020. The design does not meet this goal yet, and the project makes no promise for a host above 10 MHz. The clocks of common systems, for example 7.3728 MHz for the RC2014, are examples in the required range, not limits. Status: no board test confirms R5 yet. [bus_timing.md](bus_timing.md) gives selected AC limits and the differences that remain. See also [clock_speeds.md](clock_speeds.md) and "History of R5" below. |
| R6 | All components are surface-mount parts. The only exception is the 40 socket pins, because a DIP socket needs through-hole pins. |
| R7 | A USB-C connector loads the FPGA configuration, ROM images and RAM contents. |
| R8 | By default, the USB-C connector is electrically isolated from the Z80 power and ground. |
| R9 | As an option, the USB-C connector can supply power to the Z80 system. |
| R10 | The full version has 2 MB of asynchronous SRAM. Memory mode 2 uses 1 MB of the 2 MB (512 KB ROM and 512 KB RAM, as RomWBW needs). See [memory.md](memory.md). |
| R11 | All design tools are open source: schematic and PCB, FPGA synthesis, place and route, bitstream, and loader. No Vivado, no vendor IDE. |
| R12 | The schematic and PCB use KiCad, unless a better open-source tool exists. See [toolchain.md](toolchain.md). |
| R13 | PCBWay makes and assembles the boards. The design must not need hand soldering of surface-mount parts. |
| R14 | The FPGA family has a long remaining production life. |
| R15 | If the large FPGA is expensive, there are two versions: a lite version with the smallest FPGA that fits and little or no RAM, and a full version with the largest FPGA in the family and all of the RAM. |
| R16 | The documents are written for a public repository. |
| R17 | Z80 code can use or remove each extra part. With all parts removed, the module is a plain Z80 on the bus. The USB side can restore the parts. See [z80_control.md](z80_control.md). |

## History of R5

Until 9 December 2026, R5 was: "Every bus cycle that goes outside the
module has Z80 timing. Existing memory and I/O boards must operate with
no change. The module operates from DC to 10 MHz. 20 MHz is a goal."

In the rc2014-z80 group, two readers did not agree about the speed range
of R5 and of the clock table ([group_replies.md](group_replies.md)). One
reader pointed to the 10 MHz requirement and the 20 MHz goal, and did
not accept the 7.3728 MHz clock of the RC2014 as a limit. The other
reader took the no-change rule as a requirement, 20 MHz as optional, and
the RC2014 at 7.3728 MHz as the case that matters. Also, the old text
did not name the speed grade whose AC limits apply. The new text names
the Z84C0010 for the required range and the Z84C0020 for the goal. The
new text does not change the range or the goal.

## History of R10

Until 9 November 2026, R10 was: "The full version has 256 MB of RAM if the parts fit. If 256 MB does not fit, the full version has 32 MB." The RAM was a DDR3L part. On 9 November 2026 the user changed R10 to 2 MB of SRAM, to make the PCB routable: the DDR3L escape of the FPGA was the main routing block. The DDR3L material is in [ddr3.md](ddr3.md).
