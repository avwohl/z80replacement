# The DDR3L controller

Memory mode 2 ([memory.md](memory.md)) keeps the banked ROM and RAM of a
RomWBW system in the DDR3L part. This file describes the controller:
LiteDRAM, generated for the ECP5 DDR PHY.

STATUS: SIMULATION AND FIT TEST ONLY. `litedram_gen` makes the controller, and the
controller goes through place and route on the real DDR3L balls. Memory mode 2
uses the controller ([memory.md](memory.md), "Mode 2 in the gateware").
No board test is done yet.

## Tools

| Tool | Version | Use |
|---|---|---|
| LiteDRAM | 2024.12 | The controller and the ECP5 DDR PHY |
| LiteX | 2024.12 | The generator framework of LiteDRAM |
| Migen | 0.10.0 | The HDL of LiteX |
| LiteEth, LiteScope | 2024.12 | Only for `litedram_gen --sim` |

The tools are in a Python venv. On the Windows build machine, the venv is
`C:\temp\tools\litex-venv`:

```
python -m venv C:\temp\tools\litex-venv
C:\temp\tools\litex-venv\Scripts\python -m pip install litex==2024.12 litedram==2024.12 migen==0.10.0 liteeth==2024.12 litescope==2024.12 pyyaml
```

## The configuration

`gateware/ddr/litedram_ecp5.yml` holds the settings of `litedram_gen`:

| Setting | Value |
|---|---|
| Memory | DDR3, 2 bytes (one x16 part), timing of the MT41K128M16 (the class of the IS43TR16128DL) |
| PHY | `ECP5DDRPHY`, rate 1:2 |
| Clocks | 25 MHz oscillator in. The PLL of the core makes the system clock (48 MHz) and twice the system clock for the PHY (96 MHz, the DDR3L clock CK). The PLL gives 575 MHz / 6 = 95.8 MHz, within the 1% of `litedram_gen`. |
| CPU | none. The control bus (`wb_ctrl`, Wishbone) is a port of the core. |
| User port | `z80`, native: 128-bit words, a 24-bit word address (256 MB). The port does not wait for `init_done` (`block_until_ready` is `False`), because the init sequencer uses the port for the read leveling. |

`mingw32-make core` in `gateware/ddr` writes
`build/litedram/gateware/litedram_core.v`. Then `fix_core.py` patches the
Verilog:

1. The DQ and DQS ports become `inout`. The core drives these ports
   through its own `TRELLIS_IO` buffers.
2. The generator writes 26 `assign` lines two times. The script removes
   the second copy of each.
3. The 8 `FD1S3BX` flip-flops of the reset synchronizers become flip-flops
   with a synchronous set and a power-up value of 1. With Yosys 0.70+344
   and nextpnr-ecp5 0.11.1-88, nextpnr stops in the packer on these
   flip-flops with an asynchronous set.
4. Each `always @(*)` block gets blocking assignments. The generator
   writes these blocks with nonblocking assignments, for Verilator.
   Synthesis gives the same logic.

## Simulation

`litedram_gen --sim` writes `litedram_sim.v`, with a model of the PHY and
the DRAM in place of the ECP5 primitives. `mingw32-make sim-core` makes a
copy for iverilog:

- `fix_core.py --sim` does items 2 and 4 above. Each `always @(*)` block
  also becomes `always_comb`, which runs once at time 0. An `always @(*)`
  block first runs when an input changes. Without the change, the
  wishbone-to-CSR bridge keeps a wrong start value in its idle state, and
  takes the address of a write without the data.
- The model holds all of the 256 MB in 8 arrays of 2M words. The copy keeps
  64K words in each array (8 MB in all).

`mingw32-make test` runs `tb_native.sv`. The bench sets `init_done`
through the control bus, writes words and one byte through the native
port, and reads them back. A read takes 12 to 14 system clocks (250 ns to
290 ns at 48 MHz) from the command to the data.

## The init sequencer

With no CPU, `gateware/ddr/z80r_dram_init.sv` does the work of the LiteX
BIOS in `sdram_init()`. The sequencer operates on the system clock of the
core. It is the master of the control bus, and of the native port until the
init ends.

`make_init.py` makes the program of the sequencer from the headers of the
core (`csr.h` and `sdram_phy.h`):

1. Each step of `init_sequence()`: a CSR write, or a delay. A `cdelay(n)`
   becomes 4 × n system clocks.
2. The DFII control register to `DFII_CONTROL_SEL`. The controller then
   drives the DRAM.
3. The read leveling of the ECP5 PHY (only with `--level`).
4. `init_done` to 1.

The program of the hardware core has 34 steps, and the delays take
241600 clocks (5.0 ms at 48 MHz).

The read leveling writes a test word through the native port. Then, for
each byte lane, for each bitslip (0 to 3) and each read delay (0 to 7),
the sequencer clears the burst detector and reads the test word. A setting
passes if the bytes of the lane are correct and the burst detector saw the
read. The sequencer keeps the bitslip with the most passing delays, and the
middle of the longest run of passing delays. Then the sequencer syncs the
DQSBUFM, as the BIOS does (`DLY_SEL` to 0, FFH, 0). A lane with no passing
setting sets `error`.

The sequencer uses 623 LUT4 and 175 flip-flops (`mingw32-make
synth-init`).

`mingw32-make test` runs `tb_dram_init.sv` against the simulation core
three times:

| Run | Test |
|---|---|
| 0 | No leveling. `init_done` goes to 1, and the native port then works. |
| 1 | The leveling. The bench models the PHY registers at an address that the simulation core does not use, and corrupts the read data of a lane outside a good window. The sequencer must find bitslip 2, delay 3 for lane 0, and bitslip 1, delay 5 for lane 1. One setting has correct data but no burst detect, and the sequencer must not count it. |
| 2 | Lane 1 has no good setting. The sequencer must set `error`. |

Each of 5 deliberately broken versions of the sequencer fails run 1.

## The fit test

`gateware/ddr/ddr_fit.sv` puts the core on the DDR3L balls of
`gateware/top/z80r_mg285.lpf`, with a traffic source on the user port and
on the control bus. `mingw32-make fit` runs place and route on the
LFE5U-85F (8 November 2026, seeds 1 and 2):

| Item | Result |
|---|---|
| LUT4 | 2279 |
| Flip-flops | 1121 |
| Block RAM | 0 |
| PLL | 1 of 4 |
| DQSBUFM | 2 of 14 |
| System clock | 69.7 MHz to 73.3 MHz (48 MHz is necessary) |

nextpnr placed each DQ, DM and DQS ball of the LPF, and placed the two
DQSBUFM in the DQS groups of F2 and K2. Thus the bank split and the DQS
groups of [fpga_pinout.md](fpga_pinout.md) agree with the ECP5 DDR PHY.
The full design with mode 1 uses 7605 LUT4. Thus the full design with the
controller uses about 10000 of the 83640 LUT4 of the 85F.

## Open items

- **The leveling on a board.** The bench tests the leveling only against
  a model of the PHY registers. Compare the result on the first board
  with the result of the LiteX BIOS (`sdram_leveling`) on the same board.
- **The DDR3L clock.** CK is 96 MHz. The JEDEC limit for the DLL-on mode
  of DDR3 is 300 MHz minimum. LiteDRAM on ECP5 boards (for example the
  OrangeCrab, with a 48 MHz system clock) operates DDR3L at about 100 MHz,
  below this limit. Read the data sheet of the selected part, and test the
  board.
- **The reset synchronizers.** The synchronous set of item 3 above needs a
  clock while the PLL locks. Check this on the board, or find a yosys and
  nextpnr version that accept the asynchronous set.
- **Simulation of the PHY.** The simulation core has no ECP5 PHY. Thus no
  bench tests the read leveling or the init sequence of the real core.
- **Timing margin.** At 50 MHz, the full design with mode 2 and the boot
  copy did not meet the timing on one of three seeds (49.8 MHz). The
  critical path is in LiteDRAM (the ZQ calibration timer and the
  refresher). Thus the system clock is 48 MHz. The full design then
  reaches 49.2 MHz to 52.7 MHz on three seeds, a margin of 2.6 % or more
  ([memory.md](memory.md), "Size and speed").
