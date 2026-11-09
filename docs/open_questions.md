# Open questions

These decisions are not made yet. Each question gives the default that the
plan uses until the question has an answer.

| # | Question | Default in the plan |
|---|---|---|
| 4 | Is one PCB for lite and full correct, or does the lite version need a cheaper PCB? | One PCB. See [mechanical.md](mechanical.md). |
| 5 | Which systems other than the RC2014 are targets? | RC2014 first. See the test systems in [plan.md](plan.md). |

## Answered

| # | Question | Answer |
|---|---|---|
| 1 | Is the RAM 256 Mbit (32 MB) or 256 MByte? | Neither. On 9 November 2026 the user chose 2 MB of asynchronous SRAM (ISSI IS62WV20488FBLL-45BLI), to make the PCB routable. The earlier answer was 256 MByte in DDR3L, if the parts fit ([ddr3.md](ddr3.md)). See [memory.md](memory.md). |
| 2 | What is the highest bus clock that the module must support? | Most Z80 systems use 2 MHz to 4 MHz. Required: DC to 10 MHz. Goal: 20 MHz. See [clock_speeds.md](clock_speeds.md). |
| 3 | Which short end of the module has the USB-C connector? | The pin 1 end. The placement study puts the USB-C connector there. See [mechanical.md](mechanical.md). |
| 6 | Do the KiCad files use GPL-3.0 or CERN-OHL-S-2.0? | CERN-OHL-S-2.0 for the hardware files, GPL-3.0 for all other files. See [licensing.md](licensing.md). |
| 7 | Does the z80fpga core come in as a git submodule or as a copy? | Neither. z80fpga is a separate checkout next to this repository. Each build makes sure that the z80fpga version is at or above the lowest version that the build needs. See [pin_stage.md](pin_stage.md). |
