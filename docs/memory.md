# Memory

## Amount of RAM

The full version has 256 MB (2 Gbit) of RAM, if the parts fit on the
board (R10). The fallback is 32 MB (256 Mbit) of SDR SDRAM.

The Z80 addresses 64 KB. A RomWBW system uses 512 KB of ROM and 512 KB of
RAM. The rest of the 256 MB can hold RAM disks and ROM images.

## Why DDR3L

The largest SDR SDRAM chip is 512 Mbit (64 MB). Thus 256 MB of SDR SDRAM
needs four chips, and four chips do not fit. The ECP5 does not support DDR4.
DDR3L is the only memory type that gives 256 MB in one chip on an ECP5.

| Item | Selection |
|---|---|
| Type | DDR3L, 1.35 V, 16-bit, 2 Gbit (128M × 16) |
| Candidates | ISSI IS43TR16128, Micron MT41K128M16, Nanya, Alliance. Check each for stock and status. |
| Package | 96-ball FBGA, about 8 mm × 14 mm |
| FPGA pins | about 49, in the DDR-capable banks |
| Controller | LiteDRAM (BSD-2-Clause), which runs on the ECP5 with yosys and nextpnr |
| Precedent | The OrangeCrab board has an LFE5U-25F in csfBGA285 with 128 MB of DDR3L and LiteDRAM. |

A 4 Gbit (512 MB) part has the same package. The module uses 2 Gbit
because the Z80 cannot use more.

## Problems that DDR3L adds

- **Supply rails.** DDR3L needs 1.35 V for VDD and VDDQ, and a VREF of
  half of VDDQ. The ECP5 banks for DDR3L also operate at 1.35 V. See
  [usb_power.md](usb_power.md).
- **Pins.** The DDR3L banks operate at 1.35 V, so their unused pins cannot
  connect to the 3.3 V translators. Count the pins in each csfBGA285 bank.
  The 3.3 V banks must hold about 55 pins: the bus, the translator controls,
  the flash and the UART.
- **Layout.** DDR3L needs length-matched traces and controlled impedance.
  The traces are short on a board of this size, which helps.
- **Supply life.** Samsung stopped DDR3 production in 2024, and SK hynix
  stopped at the end of 2023. Micron, Nanya and ISSI continue to make
  DDR3. Before the schematic, find two sources of the selected part.
- **Area.** The 96-ball FBGA is larger than a 54-ball SDRAM. See
  [mechanical.md](mechanical.md).

If the placement study or the pin count fails, the full version uses
256 Mbit SDR SDRAM (ISSI IS42S16160J, Winbond W9825G6KH or Alliance
AS4C16M16SA) and a 3.3 V bank.

## Memory modes

The FPGA configuration selects one of these modes. The mode is also a
setting that the USB tool can change.

| Mode | Description | Lite | Full |
|---|---|---|---|
| 0, plain CPU | Every memory and I/O cycle goes to the bus. The module is a Z80 and nothing more. This is the default. | yes | yes |
| 1, overlay | Address ranges that the user selects come from internal memory. The bus interface does not assert /MREQ for these ranges. All other cycles go to the bus. | up to 32 KB | yes |
| 2, banked | The module contains the banked ROM and RAM of a RomWBW system: 32 KB banks, bank select at ports 78h and 7Ch, as in z80fpga. The system then needs no memory board. | no | yes |

Mode 2 uses the bank scheme of the RomWBW SBC and MBC boards. Other bank
schemes, for example the RC2014 512K ROM 512K RAM module, are a later
addition.

## Mode 1 in the gateware

STATUS: SIMULATION ONLY. `gateware/bus/z80r_ovl.sv` has the block RAM and
the page decode. The pin stage (`z80r_pins.sv`) keeps the internal cycles
off the bus. Mode 2 does not exist yet.

### Settings

The settings are parameters of `z80r_bus` and `z80r_top`. A setting of the
USB tool does not exist yet.

| Parameter | Function |
|---|---|
| `OVL_MAP` | One bit for each 4 KB page. Bit p set: page p (p000H to pFFFH) comes from block RAM. 0 gives mode 0. |
| `OVL_RO` | One bit for each page. Bit p set: the CPU cannot write page p. The page is a ROM. |
| `OVL_KB` | The size of the block RAM: 4, 8, 16, 32 or 64 KB |
| `OVL_INIT` | A hex file for the start contents of the block RAM, or no file (all 0) |
| `OVL_ECHO` | 1 (the default): the opcode of an internal fetch goes on the data bus. See below. |

Page p uses block RAM page (p mod `OVL_KB`/4). Thus two pages of
`OVL_MAP` must not have the same remainder. The simulation stops with an
error if they do.

The lite version (LFE5U-12F) has 32 block RAMs of 2 KB, and the core uses
one block RAM. Thus the lite version has at most 32 KB of overlay. The
85F has 208 block RAMs, and 64 KB of overlay uses 32 of them. Note that
`nextpnr-ecp5 --12k` uses the 25F device with 56 block RAMs. Thus nextpnr
places a 64 KB overlay for the 12k, but the real 12F does not have enough
block RAM.

### The bus during an internal cycle

- A memory read or a memory write of an internal page has no /MREQ, no /RD
  and no /WR on the bus. The address is on the bus, as in mode 0.
- The CPU cannot write a page of `OVL_RO`. The write does not change the
  block RAM, and the bus does not see the write.
- An opcode fetch from an internal page has /M1 and /RD, but no /MREQ.
  With `OVL_ECHO` at 1, the module puts the opcode on the data bus from the
  T2 rise to the T3 fall. The Z80 PIO, CTC and SIO read the opcode of each
  fetch to find RETI. Thus an interrupt routine in an internal page still
  ends the interrupt of the peripheral.
- The refresh of each fetch goes to the bus, as in mode 0.
- Internal cycles obey /WAIT, as in mode 0.

CAUTION: With `OVL_ECHO` at 1, the module drives the data bus during an
internal fetch while /RD is low and /MREQ is high. If a board on the bus
decodes /RD without /MREQ or /IORQ, the board can also drive the data bus.
For such a system, set `OVL_ECHO` to 0. Then the peripherals do not see
RETI from an internal page.

### The debug unit and the loader

The memory port of the debug unit uses the same decode
([debugger.md](debugger.md), item 5). A read or a write of the unit to an
internal page uses the block RAM, with no cycle on the bus. The unit can
also write a page of `OVL_RO`. Thus the RAM loader
([loader.md](loader.md)) can load a ROM image into the internal pages.

### Size and speed

Place and route of `z80r_top` with the debug unit, seed 1, on the 12k
model:

| Setting | LUT4 | Block RAM | Highest bus clock |
|---|---|---|---|
| Mode 0 | 7052 | 1 | 17.5 MHz |
| 16 KB: pages 0, 1, E, F, with 0 and 1 read-only | 7292 | 9 | 17.7 MHz |
| 64 KB: all pages | 7265 | 33 | 17.0 MHz |

[routing_study.md](routing_study.md) has the delays of the pins with the
overlay.

### Tests

`mingw32-make test` in `gateware/bus` runs `tb_ovl.sv` at 10 MHz and 4 MHz,
and with `OVL_ECHO` at 0. The program `ovl_prog.z80` runs from internal
ROM in pages 0 and 1. The program uses internal RAM in page E for the
stack, and for a routine that the program copies there. The bus memory of the internal pages holds
76H (HALT), so a fetch from the bus stops the program. The bench examines
these items:

1. No /MREQ on the bus for an internal page, except for a refresh.
2. No /WR without /MREQ or /IORQ. No /RD without /MREQ or /IORQ, except for
   an internal fetch with `OVL_ECHO` at 1.
3. With `OVL_ECHO` at 1, the opcode on the bus at each internal fetch, and
   the RETI of the interrupt routine on the bus.
4. A write to the internal ROM has no effect.
5. The results of the program, the refresh cycles, and the one interrupt.

`mingw32-make test-load` in `gateware/dbg` loads a ROM image into the
internal pages with the RAM loader, and then runs a program from the
internal ROM ([loader.md](loader.md)).

### The boot copy

With `BOOT` at 1, the module copies a ROM image from the configuration
flash into the block RAM of the overlay at power-up
(`gateware/bus/z80r_boot.sv`). The core stays in reset until the copy
ends. The bus then sees the core in reset, as with a low /RESET.

| Parameter | Default | Function |
|---|---|---|
| `BOOT` | 0 | 1: the boot copy |
| `BOOT_OFS` | 400000H | The flash address of the image |

The image is 4 bytes `Z80R`, and then the block RAM: `OVL_KB` KB, in the
order of the block RAM pages. If the first 4 bytes are not `Z80R`, for
example in an erased flash, the copy stops after the 4 bytes. The block
RAM then keeps its start contents (`OVL_INIT`, or 0), and the core starts.

The copy uses the READ command (03H) of the flash in SPI mode, with SCK at
12.5 MHz from the 25 MHz clock. SCK goes out on the CCLK ball through the
`USRMCLK` primitive. A copy of 16 KB takes 10.5 ms, and a copy of 64 KB
takes 42 ms.

To make and write an image:

```
python3 tools/z80r_romimg.py --map C003 --kb 16 rom.bin@0000 -o rom_img.bin
openFPGALoader -c dirtyJtag -f -o 0x400000 rom_img.bin
```

`--map` and `--kb` must be the `OVL_MAP` and `OVL_KB` of the bitstream.
`z80r_romimg.py` puts each byte in the correct block RAM page, and stops
with an error if a byte is not in a page of `--map`. The inputs are the
same as for the RAM loader: `FILE@ADDR` for a binary file, or an Intel HEX
file.

CAUTION: The image must not overlap the bitstream. The uncompressed
bitstream of this design is 1948588 bytes on the LFE5U-85F and 603232 bytes
on the LFE5U-12F (`ecppack`, 8 November 2026). Thus 400000H (4 MB) leaves
space. Read
the flash back once on the first board, and compare the image, before you
trust the `openFPGALoader` command above.

`mingw32-make test` in `gateware/bus` also runs `tb_ovl.sv` with the boot
copy. The bench has a model of the flash with the image from
`z80r_romimg.py`, and the block RAM starts empty:

1. With the image: the core does not start before the copy ends, the copy
   reads all the image, and the program runs from the copied ROM.
2. With an erased flash: the copy stops after the 4 bytes, `boot_ok`
   stays 0, the block RAM stays 0, and the core starts.

Place and route of `z80r_top` with the debug unit, the ACIA, 16 KB of
overlay and the boot copy, seed 1: 7502 LUT4, 1068 flip-flops and 9 block
RAMs. The highest bus clock is 17.8 MHz to 18.2 MHz, and the 25 MHz clock
reaches 125 MHz to 132 MHz.

### Not done yet

- A setting of the USB tool for the mode and the pages.
- A choice between more than one ROM image in the flash.
- Mode 2.
- A board test.

## Access time

In mode 1 and mode 2, the internal memory must deliver data before the CPU
reads it. An opcode fetch gives about 1.5 T-states from the address to the
data read:

| Bus clock | Time for an opcode fetch |
|---|---|
| 4 MHz | about 375 ns |
| 7.3728 MHz | about 200 ns |
| 10 MHz | about 150 ns |
| 20 MHz | about 75 ns |

A random DDR3L access through LiteDRAM, plus the clock domain crossing,
takes some tens of nanoseconds more than an SDR SDRAM access. Up to
10 MHz, which is the required range (see [clock_speeds.md](clock_speeds.md)),
the time is sufficient. At 20 MHz, the module puts the most used area in
block RAM (the 85F has 468 KB), or inserts internal wait states as a
setting. Measure the real latency in simulation in phase 1.

## Configuration flash

A 128 Mbit QSPI NOR flash holds the FPGA configuration and the ROM images.
The LFE5U-85F bitstream is about 1.9 MB (measured, see "The boot copy").
The rest of the flash holds ROM images, for example a 512 KB RomWBW image. At power-up, the FPGA copies the
selected ROM image from flash to internal memory. In mode 1 the boot copy
does this (see "The boot copy" above).
