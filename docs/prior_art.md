# Prior art

A search in November 2026 found no FPGA-based Z80 replacement in the DIP-40
size. These related projects exist:

| Project | Method | Difference from this project |
|---|---|---|
| [picoZ80](https://eaw.app/picoz80/) | A Raspberry Pi RP2350B (48 GPIO) on a DIP-40-sized board, with an ESP32, 8 MB of PSRAM and 16 MB of flash. The PIO state machines make the bus cycles. The project page describes an ICE debugger through a USB serial port. The project page names tests in Sharp MZ machines, the Amstrad PCW, the Tatung Einstein and an RC2014 Micro. The source is at <https://git.eaw.app/eaw/pico>. | The CPU is software emulation, not logic. The timing measurements on the project page are for a 250 ns clock period (4 MHz). The README gives GPL v3 for the firmware and CC BY-NC-SA 4.0 for the hardware. The README also says that all of the project is for personal, educational and non-commercial use, unless the author gives written permission. |
| [FOSS Z80 / z80-open-silicon](https://github.com/rejunity/z80-open-silicon) | An open-source Z80 in custom silicon. Has working silicon. | A chip, not a module. No internal memory or USB. |
| [eZ80 for RC2014](https://dinoboards.github.io/ez80-for-rc2014-backplanes) | A Zilog eZ80 on a module for the RC2014 bus. | A bus module, not a drop-in DIP-40 part. In October 2026, Littelfuse (the owner of Zilog) announced the end of the eZ80 and of its other microcontroller lines, in notice ZAC26-0074. Littelfuse accepts orders until 21 December 2026, and the last deliveries occur in 2027 ([Hackaday, 11 October 2026](https://hackaday.com/2026/10/11/littelfuse-announces-retirement-of-the-ez80/)). |
| [z80fpga](https://github.com/avwohl/z80fpga) | The Z80 core that this project uses. Runs on development boards. | No 5 V bus interface and no DIP-40 form. |

The replies to the Google Groups posts of 29 November 2026 named more
designs: Z80 emulation on an RP2350 without an FPGA, the NextZ80 core on
a MachXO2 FPGA card, and a Z80 in-circuit debugger.
[group_replies.md](group_replies.md) gives these designs and the checks
of their claims.

## Sources

- [Zilog end-of-life notice, RC2014 news](https://rc2014.co.uk/?p=2757)
- [End-of-life for Z80 CPU and peripherals announced, Hackaday, 19 April 2024](https://hackaday.com/2024/04/19/end-of-life-for-z80-cpu-and-peripherals-announced/)
- [Zilog discontinues the standalone Z84C00, Hackster](https://www.hackster.io/news/zilog-calls-time-on-the-venerable-z80-discontinues-the-standalone-z84c00-cpu-family-723594464754)
- [picoZ80 announcement, CNX Software, 26 March 2026](https://www.cnx-software.com/2026/03/26/picoz80-a-z80-microprocessor-drop-in-replacement-based-on-raspberry-pi-rp2350b-and-esp32/)
- [picoZ80 project page](https://eaw.app/picoz80/) and [picoZ80 source and README](https://git.eaw.app/eaw/pico) (read on 9 December 2026)
- [Littelfuse announces retirement of the eZ80, Hackaday, 11 October 2026](https://hackaday.com/2026/10/11/littelfuse-announces-retirement-of-the-ez80/)
