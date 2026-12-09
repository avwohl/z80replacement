# Z80 clock speeds

This file gives the Z80 speed grades and the clock speeds of common Z80
systems. The module requirement comes from these values.

## Speed grades

| Part | Technology | Highest clock |
|---|---|---|
| Z80 | NMOS | 2.5 MHz |
| Z80A | NMOS | 4 MHz |
| Z80B | NMOS | 6 MHz |
| Z80H | NMOS | 8 MHz |
| Z84C0004 | CMOS | 4 MHz |
| Z84C0006 | CMOS | 6 MHz |
| Z84C0008 | CMOS | 8 MHz |
| Z84C0010 | CMOS | 10 MHz |
| Z84C0020 | CMOS | 20 MHz |

The CMOS parts are static. Each one operates from DC up to the highest
clock. The NMOS parts have a lowest clock, because their registers are
dynamic. The Zilog Z8400 and Z84C00 data sheets give the limits.

## Clock speeds of common systems

These are the clocks that the usual references give for each system.
Check the schematic of a system before a test.

| System | Clock |
|---|---|
| TRS-80 Model I | 1.77 MHz |
| Kaypro II | 2.5 MHz |
| Sinclair ZX80, ZX81 | 3.25 MHz |
| Sinclair ZX Spectrum | 3.5 MHz |
| MSX, ColecoVision, Sega Master System | 3.58 MHz |
| Amstrad CPC, Amstrad PCW | 4 MHz |
| Osborne 1, Kaypro 4, TRS-80 Model 4 | 4 MHz |
| NEC PC-8801 (later models) | 4 MHz or 8 MHz |
| RC2014 and most RCBus CPU modules | 7.3728 MHz |
| RCBus turbo CPU modules | up to 20 MHz |

The RC2014 uses 7.3728 MHz because the 68B50 ACIA divides this clock to
the standard baud rates, for example 115,200. The SC149 CPU module from
Small Computer Central uses a Z84C0008 or a Z84C0010 with a 7.3728 MHz
crystal. Some RC2014 clock modules also divide 7.3728 MHz by 2, 3, 6, 8,
12 or 24.

## The requirement for the module

Requirement R5 of [requirements.md](requirements.md) gives the range.

| Range | Status | AC limits |
|---|---|---|
| DC to 10 MHz | Required. This range contains the clocks of the vintage systems and of the standard RC2014. | Z84C0010, at the clock of the host |
| 10 MHz to 20 MHz | Goal. The design does not meet this goal yet: see [bus_timing.md](bus_timing.md), "The /WAIT path and 20 MHz". | Z84C0020 |

The clocks in the table "Clock speeds of common systems" are examples in
these ranges. They are not limits of the module.

A stopped CLK is part of the required range. The ZX Spectrum ULA stops
CLK during contended memory cycles, and single-step clock circuits stop
CLK too.

## Sources

- [Zilog Z80, TekWiki](https://w140.com/tekwiki/wiki/Zilog_Z80)
- [Zilog Z8400/Z84C00 data sheet, Mouser](https://www.mouser.com/datasheet/2/450/z8400-36282.pdf)
- [SC149 Z80 CPU module, Small Computer Central](https://smallcomputercentral.com/sc149-z80-cpu-module-rc2014/)
- [RC2014 dual clock module, Tindie](https://www.tindie.com/products/Semachthemonkey/rc2014-dual-clock-module/)
- [Turbo CPU module for RC2014, Tindie](https://www.tindie.com/products/dinotron/turbo-cpu-module-designed-for-rc2014/)
