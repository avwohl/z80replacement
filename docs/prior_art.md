# Prior art

A search in November 2026 found no FPGA-based Z80 replacement in the DIP-40
size. These related projects exist:

| Project | Method | Difference from this project |
|---|---|---|
| [picoZ80](https://www.cnx-software.com/2026/03/26/picoz80-a-z80-microprocessor-drop-in-replacement-based-on-raspberry-pi-rp2350b-and-esp32/) | A Raspberry Pi RP2350B on a DIP-40-sized board, with an ESP32, 8 MB of PSRAM and 16 MB of flash. The PIO state machines make the bus cycles. Tested on Sharp MZ machines and an RC2014 Mini. | The CPU is software emulation, not logic. The announced license permits only personal, educational and non-commercial use. |
| [FOSS Z80 / z80-open-silicon](https://github.com/rejunity/z80-open-silicon) | An open-source Z80 in custom silicon. Has working silicon. | A chip, not a module. No internal memory or USB. |
| [eZ80 for RC2014](https://dinoboards.github.io/ez80-for-rc2014-backplanes) | A Zilog eZ80 on a module for the RC2014 bus. | A bus module, not a drop-in DIP-40 part. The eZ80 is still in production. |
| [z80fpga](https://github.com/avwohl/z80fpga) | The Z80 core that this project uses. Runs on development boards. | No 5 V bus interface and no DIP-40 form. |

## Sources

- [Zilog end-of-life notice, RC2014 news](https://rc2014.co.uk/?p=2757)
- [End-of-life for Z80 CPU and peripherals announced, Hackaday, 19 April 2024](https://hackaday.com/2024/04/19/end-of-life-for-z80-cpu-and-peripherals-announced/)
- [Zilog discontinues the standalone Z84C00, Hackster](https://www.hackster.io/news/zilog-calls-time-on-the-venerable-z80-discontinues-the-standalone-z84c00-cpu-family-723594464754)
