# The DDR3L controller

Memory mode 2 ([memory.md](memory.md)) keeps the banked ROM and RAM of a
RomWBW system in the DDR3L part. This file describes the controller:
LiteDRAM, generated for the ECP5 DDR PHY.

STATUS: FIT TEST ONLY. `litedram_gen` makes the controller, and the
controller goes through place and route on the real DDR3L balls. Mode 2 does not use the controller yet.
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
| Clocks | 25 MHz oscillator in. The PLL of the core makes the system clock (50 MHz) and twice the system clock for the PHY (100 MHz, the DDR3L clock CK). |
| CPU | none. The control bus (`wb_ctrl`, Wishbone) is a port of the core. |
| User port | `z80`, native: 128-bit words, a 24-bit word address (256 MB) |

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
port, and reads them back. A read takes 12 to 14 system clocks (240 ns to
280 ns) from the command to the data.

## The fit test

`gateware/ddr/ddr_fit.sv` puts the core on the DDR3L balls of
`gateware/top/z80r_mg285.lpf`, with a traffic source on the user port and
on the control bus. `mingw32-make fit` runs place and route on the
LFE5U-85F (8 November 2026, seeds 1 and 2):

| Item | Result |
|---|---|
| LUT4 | 2296 |
| Flip-flops | 1122 |
| Block RAM | 0 |
| PLL | 1 of 4 |
| DQSBUFM | 2 of 14 |
| System clock | 71.8 MHz to 74.1 MHz (50 MHz is necessary) |

nextpnr placed each DQ, DM and DQS ball of the LPF, and placed the two
DQSBUFM in the DQS groups of F2 and K2. Thus the bank split and the DQS
groups of [fpga_pinout.md](fpga_pinout.md) agree with the ECP5 DDR PHY.
The full design with mode 1 uses 7605 LUT4. Thus the full design with the
controller uses about 10000 of the 83640 LUT4 of the 85F.

## Open items

- **The DRAM init and the read leveling.** With no CPU, a master on
  `wb_ctrl` must write the init sequence (`init_sequence()` in the
  generated `sdram_phy.h`), and then do the read leveling of the ECP5 PHY
  (8 delays and 4 bit slips for each byte, with the burst detect flag). In
  a LiteX SoC, the BIOS does this work. The module needs a small state
  machine for the same steps.
- **The DDR3L clock.** CK is 100 MHz. The JEDEC limit for the DLL-on mode
  of DDR3 is 300 MHz minimum. LiteDRAM on ECP5 boards (for example the
  OrangeCrab) operates DDR3L at about 100 MHz, below this limit. A higher
  system clock (75 MHz gives CK 150 MHz) is possible only if the timing
  improves. Read the data sheet of the selected part, and test the board.
- **The reset synchronizers.** The synchronous set of item 3 above needs a
  clock while the PLL locks. Check this on the board, or find a yosys and
  nextpnr version that accept the asynchronous set.
- **Simulation of the PHY.** The simulation core has no ECP5 PHY. Thus no
  bench tests the read leveling or the init sequence of the real core.
- **The bridge to the Z80.** Mode 2 needs these parts:
  - the bank decode: 32 KB banks, ports 78H and 7CH
  - the clock crossing to the 50 MHz system clock
  - internal wait states for the core while a read waits for the DRAM
