# z80replacement

**WARNING: NOBODY HAS BUILT THIS MODULE YET. THE FIRST SAMPLE RUN (2
BOARDS FROM PCBWAY) COMES SOON. WAIT UNTIL THE PROJECT HAS TESTED THESE
BOARDS BEFORE YOU SEND AN ORDER OR A BUILD REQUEST TO A FACTORY.**

The project web site is <https://www.awohl.com/z80replacement/>.

An open-hardware module that replaces the Zilog Z80 CPU in a DIP-40
socket. The module has the length of a DIP-40 Z80 and is 8 mm wider
(25.34 mm, see [mechanical.md](docs/mechanical.md)). It contains
a Lattice ECP5 FPGA, 5 V bus transceivers, optional 2 MB SRAM and an
isolated USB-C port. The USB-C port loads the FPGA, the ROM images and the
RAM.

Zilog issued an end-of-life notice for the Z84C00 (the standalone Z80)
on 15 April 2024. The last-time-buy date was 14 June 2024. Distributors
and resellers still sell the stock that is left, but no new parts come.
Kits such as the [RC2014](https://rc2014.co.uk/) need a CPU that stays
available. This module is one answer.

## Status

Status on 29 November 2026: the KiCad schematic and the routed PCB of the
full version exist ([schematic.md](docs/schematic.md), [pcb.md](docs/pcb.md)).
PCBWay approved the order of 2 boards on 27 November 2026. The order is
not paid, and no board exists yet.
[docs/plan.md](docs/plan.md) gives the phases and the risks.

## Summary of the design

- CPU: the microcoded Z80 core from
  [z80fpga](https://github.com/avwohl/z80fpga), which passes the
  SingleStepTests suite with a cycle-by-cycle bus trace.
- FPGA: Lattice ECP5 in the 10 mm csfBGA285 package. The lite version
  uses the LFE5U-12F and has no external RAM. The full version uses the
  LFE5U-85F and has 2 MB of SRAM.
- Bus: SN74LVC4245A transceivers with TTL-level inputs and 5 V outputs.
  The external CLK clocks the bus logic, so external bus cycles have
  Z80 timing, from DC to 10 MHz, with 20 MHz as a goal.
- USB-C: an RP2354A microcontroller behind a digital isolator. Solder
  jumpers let USB power the Z80 system as an option.
- Tools: KiCad, yosys, nextpnr, Project Trellis, openFPGALoader. No
  vendor tools.
- Manufacture: PCBWay makes and assembles the boards. PCBWay does not
  like to enable API keys for customers, thus no script can send the
  quote form or the order. Use the `/chrome` command of Claude Code:
  then Claude can do the PCBWay steps in your Chrome browser.

## Documentation

- [docs/project_spec.txt](docs/project_spec.txt) - the original project request
- [docs/requirements.md](docs/requirements.md) - what the module must do
- [docs/plan.md](docs/plan.md) - the phases, the tests and the risks
- [docs/fpga.md](docs/fpga.md) - the FPGA family, and the lite and full versions
- [docs/bus_interface.md](docs/bus_interface.md) - pins, level translators, high-impedance states, bus timing
- [docs/bus_timing.md](docs/bus_timing.md) - Z84C00 AC timing against the module delays, and the changes to the z80fpga core
- [docs/pin_stage.md](docs/pin_stage.md) - the pin stage that makes the Z80 bus edges, and its test bench
- [docs/fpga_pinout.md](docs/fpga_pinout.md) - the csfBGA285 pinout check, the bank split and the pin assignment
- [docs/routing_study.md](docs/routing_study.md) - PCB technology, route lengths and timing on the real balls
- [docs/memory.md](docs/memory.md) - the SRAM, flash and the memory modes
- [docs/sram.md](docs/sram.md) - the 2 MB SRAM: part, FPGA balls, controller, timing, tests, board
- [docs/ddr3.md](docs/ddr3.md) - HISTORY: the LiteDRAM DDR3L controller that the SRAM replaced on 9 November 2026
- [docs/clock_speeds.md](docs/clock_speeds.md) - Z80 speed grades, the clocks of common systems, and the clock range of the module
- [docs/usb_power.md](docs/usb_power.md) - USB-C, isolation and the power rails
- [docs/board_pins.md](docs/board_pins.md) - the RP2354A GPIOs, the isolator channels and the ECP5 balls, for the schematic
- [docs/schematic.md](docs/schematic.md) - the KiCad schematic of the full version: how it is made and checked, and what to check
- [docs/pcb.md](docs/pcb.md) - the PCB of the full version: HDI layer stack, design rules, placement, routing status
- [docs/debugger.md](docs/debugger.md) - GDB and udb80 through the USB-C port
- [docs/z80_control.md](docs/z80_control.md) - the control port: Z80 code turns the extra parts on or off
- [docs/recovery.md](docs/recovery.md) - the recovery levels, the BOOTSEL button, and the rules that keep them available
- [docs/firmware.md](docs/firmware.md) - the RP2354A firmware: build, host test, USB functions
- [docs/loader.md](docs/loader.md) - the RAM loader through the debug port
- [docs/console.md](docs/console.md) - the console ACIA in the FPGA
- [docs/cost.md](docs/cost.md) - estimated cost of the parts, the PCB and the assembly
- [docs/bom_stock.md](docs/bom_stock.md) - the distributor stock of each BOM line, and the BOM changes
- [docs/us_build.md](docs/us_build.md) - the US import duty of the PCBWay order, and companies that can make the board in the USA
- [docs/mechanical.md](docs/mechanical.md) - outline, socket pins, PCB technology, assembly at PCBWay, placement study
- [docs/toolchain.md](docs/toolchain.md) - the open-source tools, and why KiCad
- [docs/prior_art.md](docs/prior_art.md) - other Z80 replacement projects
- [docs/group_replies.md](docs/group_replies.md) - the replies to the Google Groups posts of 29 November 2026, the checks of the claims, and the work that comes from them
- [docs/open_questions.md](docs/open_questions.md) - decisions that are not made yet
- [docs/todo.md](docs/todo.md) - the work that is not done yet, in order
- [docs/pcbway_contest.md](docs/pcbway_contest.md) - the plan for the PCBWay contest entry and the order of the public steps
- [docs/website.md](docs/website.md) - the project web site: the source, the build script and how to change the site
- [docs/licensing.md](docs/licensing.md) - which files use CERN-OHL-S-2.0 and which use GPL-3.0, and the notices

## License

Copyright (C) 2026 Aaron Wohl.

The hardware design files in `hardware/` are licensed under the CERN Open
Hardware Licence Version 2, Strongly Reciprocal (CERN-OHL-S-2.0). See
[LICENSE-HARDWARE](LICENSE-HARDWARE).

All other files are free software: you can redistribute them and/or modify
them under the terms of the GNU General Public License as published by the
Free Software Foundation, either version 3 of the License, or (at your
option) any later version. See [LICENSE](LICENSE).

[docs/licensing.md](docs/licensing.md) gives the details.

## Related Projects

- [z80fpga](https://github.com/avwohl/z80fpga) - Zilog Z80 in SystemVerilog with RomWBW-compatible banked memory. It boots RomWBW and CP/M 2.2 on a Digilent Nexys A7-100T, and it is the CPU core of this module.
- [80un](https://github.com/avwohl/80un) - Unpacker for the CP/M archive and compression formats LBR, ARC, squeeze, crunch, and CrLZH. A Python 3 program and a native CP/M program give the same output.
- [cpmdroid](https://github.com/avwohl/cpmdroid) - Z80/CP/M emulator for Android phones and tablets. It emulates the RomWBW HBIOS interface and a VT100 terminal.
- [cpmemu](https://github.com/avwohl/cpmemu) - Z80/CP/M emulator for Linux and Windows, with Z80 and 8080 CPU cores. It translates the BDOS and BIOS calls of CP/M 2.2 programs to the host file system.
- [ioscpm](https://github.com/avwohl/ioscpm) - Z80/CP/M emulator for iOS and macOS. It emulates the RomWBW HBIOS interface and runs CP/M 2.2 and CP/M 3.
- [learn-ada-z80](https://github.com/avwohl/learn-ada-z80) - Collection of more than 90 Ada example programs for uada80, the Ada compiler for the Z80 processor and CP/M.
- [mbasic](https://github.com/avwohl/mbasic) - Python interpreter for MBASIC 5.21, the Microsoft BASIC-80 for CP/M. Two compiler backends compile the programs to CP/M .COM files or to JavaScript.
- [mbasic2025](https://github.com/avwohl/mbasic2025) - Reconstruction of the lost source code of MBASIC 5.21, the Microsoft BASIC-80 for CP/M. The MACRO-80 source code assembles to a binary that matches mbasic.com byte for byte.
- [mbasicc](https://github.com/avwohl/mbasicc) - C++17 interpreter for MBASIC 5.21, the Microsoft BASIC-80 for CP/M. It runs on Linux and macOS.
- [mbasicc_web](https://github.com/avwohl/mbasicc_web) - Web browser interpreter for MBASIC 5.21, the Microsoft BASIC-80 for CP/M. Emscripten compiles the mbasicc interpreter to WebAssembly.
- [mpm2](https://github.com/avwohl/mpm2) - Z80 emulator for MP/M II, the multi-user CP/M operating system. Users connect over SSH, and SFTP clients transfer files.
- [romwbw_disks](https://github.com/avwohl/romwbw_disks) - ROM images and CP/M disk images for the RomWBW emulators, served from a two-level JSON catalog. One stable index URL reaches every published RomWBW release, and every asset carries the SHA-256 a client checks it against.
- [romwbw_emu](https://github.com/avwohl/romwbw_emu) - Hardware-level Z80/CP/M emulator for Linux and macOS. It emulates the RomWBW HBIOS interface and switches banks in 512 KB of ROM and 512 KB of RAM.
- [scelbal](https://github.com/avwohl/scelbal) - Floating-point BASIC interpreter for the 8080 processor and CP/M. A translator converts the original 8008 source code to 8080 source code.
- [uada80](https://github.com/avwohl/uada80) - Ada compiler for the Z80 processor and CP/M 2.2. It compiles a subset of Ada 2012 to CP/M .COM files.
- [uc80](https://github.com/avwohl/uc80) - C compiler for the Z80 processor and CP/M. It optimizes for small code size.
- [ucow](https://github.com/avwohl/ucow) - Cowgol compiler for the Z80 processor and CP/M. It runs on Linux in Python.
- [um80_and_friends](https://github.com/avwohl/um80_and_friends) - Linux toolchain that is compatible with Microsoft MACRO-80. It has an assembler, a linker, a librarian, and a disassembler.
- [upeepz80](https://github.com/avwohl/upeepz80) - Peephole optimizer for Z80 compilers that write lowercase Z80 assembly language. It shortens jumps to jr, builds djnz loops, and removes dead stores.
- [uplm80](https://github.com/avwohl/uplm80) - PL/M-80 compiler for the Z80 processor and CP/M. It writes Intel 8080 and Zilog Z80 assembly language.
- [z80cpmw](https://github.com/avwohl/z80cpmw) - Z80/CP/M emulator for Windows. It emulates the RomWBW HBIOS interface and boots CP/M from disk images.
