# Open questions

These decisions are not made yet. Each question gives the default that the
plan uses until the question has an answer.

| # | Question | Default in the plan |
|---|---|---|
| 3 | Which short end of the module has the USB-C connector? | Decide from the layout of the RC2014 CPU module and other target boards. |
| 4 | Is one PCB for lite and full correct, or does the lite version need a cheaper PCB? | One PCB. See [mechanical.md](mechanical.md). |
| 5 | Which systems other than the RC2014 are targets? | RC2014 first. See the test systems in [plan.md](plan.md). |
| 6 | The repository uses GPL-3.0. CERN-OHL-S-2.0 is a strong copyleft license made for hardware. Do the KiCad files use GPL-3.0 or CERN-OHL-S-2.0? | GPL-3.0 for all files. |
| 7 | Does the z80fpga core come in as a git submodule or as a copy? | A git submodule at a fixed commit. |

## Answered

| # | Question | Answer |
|---|---|---|
| 1 | Is the RAM 256 Mbit (32 MB) or 256 MByte? | 256 MByte if the parts fit, in DDR3L. See [memory.md](memory.md). |
| 2 | What is the highest bus clock that the module must support? | Most Z80 systems use 2 MHz to 4 MHz. Required: DC to 10 MHz. Goal: 20 MHz. See [clock_speeds.md](clock_speeds.md). |
