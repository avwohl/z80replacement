# Replies to the Google Groups posts

On 29 November 2026 the owner posted a short description of the project
to three Google Groups. The post asked the readers for changes. This file
records the replies up to 9 December 2026, the checks of the claims in the
replies, and the work that comes from them.

The checks used the repository, data sheets and public web pages. When
no check confirmed a claim, this file says so.

A poster has the name that the group shows, or the name that the poster
signs. Two posters in retro-comp show no name. This file calls them "the
first retro-comp poster" and "the second retro-comp poster", and does not
guess who they are.

## The threads

| Group | Thread | Messages | Dates |
|---|---|---|---|
| rc2014-z80 | <https://groups.google.com/g/rc2014-z80/c/6VmlIU3gHy0> | 32 | 29 November to 9 December 2026 |
| retro-comp | <https://groups.google.com/g/retro-comp/c/-5w1cLgvvoM> | 3 | 29 to 30 November 2026 |
| s100computers | <https://groups.google.com/g/s100computers/c/ep9cMGV75GA> | 3 | 29 November 2026 |

The subject of the three threads is "z80replacement open source module".
On 9 December 2026, a search of the three groups found no other thread
that names the project.

After the fifth message, most of the rc2014-z80 thread is about other
designs:

- picoZ80, a DIP-40 Z80 replacement that emulates the CPU in software on
  an RP2350B ([prior_art.md](prior_art.md)).
- The RP2350 Z80 boards of Samster, with bus timing measurements.
- The Z80 in-circuit debugger (ICD) of Ed Silky:
  <https://github.com/AESilky/sd-zid>.

Two posts have attachments: a schematic of the ICD and a diagram of the
PIO handshakes of the RP2350 code. The review did not open the schematic
or the diagram.

## The replies by subject

### Cost and complexity

- Samster: the price is high for a part that costs $7 to $15 on eBay. The
  order costs $535 a board. The RP2350 RCBus board of Samster costs $17 a
  board at JLCPCB.
- Rico (s100computers): the 85k ECP5 (the LFE5U-85F) costs about $70, and
  about $90 through PCBWay. The 85k has more logic than one CPU core
  needs. A BGA and 8 layers make the board expensive and difficult for
  hobby assembly. Rico offered to tell the lessons of an ECP5 card for
  the Apple II.
- The second retro-comp poster: Z84C00 parts are still for sale in large
  quantities. A system with a real Z80 costs much less, needs no BGA
  assembly and no X-ray inspection, and needs fewer tools.
- Ed Silky: real 20 MHz Z80 parts are still for sale.

### A stack of simpler boards

Samster: surface-mount (SMD) pins, or a stack of a carrier board and a
module board, can save about $250 for each prototype board. Samster also
noted that the board is 8 mm too wide.

### Parts to remove

Samster gave a list of parts to remove, one step after another: the DIR
lines, the isolators, the SRAM, the FPGA, the flash, the translators, USB
and the crystal. In this list, the RP2354A replaces the FPGA. See "The
parts that look removable" below.

### An RP2350 in place of the FPGA

- Samster: emulate the Z80 on an RP2350. Samster posted a table of bus
  timings and said that Claude wrote the RP2350B code and reported the
  timings. The measurements used a Digilent Digital Discovery at 800 MS/s.
- The table compares the timings at a 7.3728 MHz clock with the limits of
  the Z84C0008 and the Z84C0010. With an RP2350 clock of 340 MHz, it
  also compares the timings at 20 MHz with the limits of the Z84C0020.
  The table shows no violation.
- Ed Silky: an RP2350 can probably not make all Z80 signals with
  clock-accurate timing, for example /BUSREQ, /BUSACK, /WAIT, /HALT and
  /RESET. A simulated Z80 can operate in many systems, but probably not
  as the CPU in the ICD of Ed Silky. Ed Silky wants to do a test of a
  picoZ80 before more comment.
- Alan Cox: picoZ80 already does this, and operates in an RC2014.
- Richard Deane asked: OneROM gets good timing in an RC2014, so why can
  the RP2354A not operate as an 8 MHz Z80?

### The speed requirement

Ed Silky and Samster did not agree about the speed range of R5 and of
the clock table ([requirements.md](requirements.md), "History of R5").
Ed Silky pointed to the 10 MHz requirement and the 20 MHz goal. For Ed
Silky, the 7.3728 MHz clock of the RC2014 is a note, not a limit. For
Samster, the no-change rule is a requirement and 20 MHz is optional. In
the rc2014-z80 group, the RC2014 at 7.3728 MHz is the case that matters
to Samster. Samster also noted that the documents name no speed grade.

Bill Shen: an ordinary CMOS Z80 can generally operate at 20 MHz, and 22
MHz is the default clock of many RC2014-compatible boards of Bill Shen.
The RC2014 design is conservative, and an RC2014 operates at 14.7 MHz
with no change, except a faster serial speed.

### Feature ideas

- The first retro-comp poster: old accelerator boards for the CPU socket
  had a write-once lock for their extra functions. Some boards started a
  ROM with a menu. A paging register with a programmable I/O port and
  address range can copy many old memory expansions, for example the
  TRS-80 Supermem.
- Ed Silky: the ICD operates on a defective board. It reads and writes
  memory and I/O ports, does memory tests, and repeats one read or write
  for an oscilloscope. It can ignore /WAIT and the interrupts.
- Bill Shen, about the ICD of Ed Silky: a Z80 board in the DIP-40
  footprint is useful for prototype work and debug. But such a board
  must be cheap, because the chance of damage is high.
- Michelle Lawson: wants a drop-in part that needs no programming.

### Other replies

Ed Silky wants to see how the board operates. Jonathan Haddox will
follow the progress.

## Results of the checks

### The stack of simpler boards

The repository already has this layout as "Choice B"
([mechanical.md](mechanical.md), "Layout choices"). A lower board holds
the pins, the translators and the 5 V input. An upper board holds the
FPGA, the SRAM, the flash, USB and the isolators. Nobody got a price for
Choice B.

The main cause of the HDI board is the area, not only the 0.5 mm ball
pitch:

- The 40 through-hole pins block all layers along the two long edges.
  Thus the board has a 4 mm strip on each side for the tracks to the
  pins ([mechanical.md](mechanical.md)).
- The parts between the pin rows need both sides of the board. Through
  vias under the 0.5 mm BGAs would take the bottom side
  ([pcb.md](pcb.md)).
- The through-via escape of the OrangeCrab board can escape the
  csfBGA285 ([routing_study.md](routing_study.md)). But the escape needs
  a bottom side with no parts under the BGA.

The table gives estimates for 2 boards: PCB, assembly and connectors,
with no parts. No quote supports the estimates. Only the first line is
a real price, from the PCBWay cart.

| Layout | PCB and assembly, 2 boards | Saving for each board |
|---|---|---|
| The ordered board, 8-layer HDI | $701.49 (cart) | none |
| One board with SMD pins | about $700 | $0 to $2 |
| Stack, the upper board stays HDI | $580 to $690 | $5 to $60 |
| Stack, standard 6-layer upper board with through vias, 4-layer lower board | $140 to $306 | $200 to $280 |
| Three standard boards | $187 to $417 | $140 to $255 |

Results:

- SMD pins alone do not change the price. The fixed HDI setup cost sets
  the price, not the pins. Also, the SMD pin that the check found
  (Preci-Dip, 0.74 mm) is too thick for a DIP socket
  ([mechanical.md](mechanical.md)).
- A stack saves money only if the FPGA board is a standard board with
  through vias. Then each board can cost about $250 less, as Samster
  wrote. No quote confirms this yet.
- At 50 boards, the HDI PCB costs $19.51 a board. Then a stack probably
  costs more, because each board of the stack needs its own assembly.
  The high HDI cost is a cost of small orders.
- A stack needs a board-to-board connector with about 80 to 100
  contacts for the signals, the grounds and the power, not 60. The check
  found no candidate with confirmed stock (Hirose DF40, Panasonic AXK5
  and AXK6).
- A stack is taller: about 11.5 mm to 12.5 mm above the socket, against
  about 7.4 mm now (estimate).
- A stack has two advantages. The lower board can have the width of a
  DIP-40, and the 8 mm overhang goes away. Also, the lower board holds
  the 5 V parts that a wrong connection can damage, and a new lower
  board is cheap.

The proposal: keep the first order with no change. After the board test,
get quotes and measure the hosts ("Proposed work" below).

### The parts that look removable

Samster wrote the list as one step after another. The flash, translator,
USB and crystal lines assume that the RP2354A replaces the FPGA. The
table checks each line against the present design, which keeps the FPGA.

| Proposal of Samster | Result of the check |
|---|---|
| Remove the DIR lines from the FPGA to the translators | Partly correct. Only two DIR inputs, ADIR and DDIR, come from the FPGA. The gateware holds `adir` at 0 (`gateware/top/z80r_top.sv`). ADIR is for a later bus monitor and costs one pin ([bus_interface.md](bus_interface.md)). |
| Remove the isolators | Not correct for this design. R8 requires the isolation: a computer on the USB cable does not connect its ground to the Z80 system ([usb_power.md](usb_power.md)). The two isolators cost $5.65 ([cost.md](cost.md)), not $9.25. |
| Remove the SRAM | The lite version has no SRAM. |
| Remove the FPGA and emulate the Z80 on the RP2354A | Not possible with this part. The RP2354A has 30 GPIO, and the Z80 bus has 38 signals ([board_pins.md](board_pins.md), [fpga.md](fpga.md)). picoZ80 uses the RP2350B, which has 48 GPIO. |
| Remove the flash, because the RP2354A has 2 MB of flash | Correct only if the RP2354A replaces the FPGA. In the present design, the FPGA loads its configuration from the flash U17 when USB has no power. The flash also holds the ROM images ([memory.md](memory.md)). |
| Remove the translators, because the RP2350 A4 stepping is 5 V tolerant | Correct only if the RP2354A replaces the FPGA. In the present design, the ECP5 connects to the bus, and the ECP5 is not 5 V tolerant ([bus_interface.md](bus_interface.md)). |
| Remove USB and the crystal | Not correct for this design. R7 requires the USB-C port ([requirements.md](requirements.md)). |

Rico and Samster are correct that the full version uses little of the
85F. The full design uses 8251 LUT4 ([memory.md](memory.md), section
"Size and speed" of "Mode 2 in the gateware"). The LFE5U-85F has about
84,000 LUT4 ([fpga.md](fpga.md)), thus the design uses about 10%. The
same design is about 34% of the 24,000 LUT4 of an LFE5U-25F. The
LFE5U-25F has the same csfBGA285 package. [cost.md](cost.md) records no
Digi-Key stock of the LFE5U-25F, with 168 parts expected in January
2027.

### An RP2350 in place of the FPGA

- Raspberry Pi says that the RP2350 is now officially 5 V tolerant, if
  IOVDD has power when 5 V is on a GPIO pad (article about the A4
  stepping). For the pads and the packages, see the data sheet. This
  fact is not important for this board, because the RP2354A is on the
  isolated USB side.
- The limits in the table of Samster agree with
  [bus_timing.md](bus_timing.md) for the symbols that both tables have.
  The table has the strobe edges only. It has no lines for /BUSREQ,
  /WAIT, /INT, /RESET and /HALT. The code is not public yet, and Samster
  plans to share the useful parts. Thus no check confirms the result.
- The picoZ80 project page gives timing measurements for a 250 ns clock
  period (4 MHz) only ([prior_art.md](prior_art.md)).
- OneROM emulates a ROM. A ROM only answers the CPU. Thus good ROM
  timing does not show that an RP2350 can be the CPU.
- The NextZ80 core is not cycle-accurate (opencores page). The review
  found no public MachXO2 build of NextZ80 that drives a Z80 bus.

Thus neither side of the argument has a proof for all Z80 signals. This
project uses a Z80 core in logic. The core passes the SingleStepTests
suite with a bus trace for each cycle ([fpga.md](fpga.md)).

### The speed requirement

- The old R5 named no speed grade. The new R5 names the Z84C0010 for the
  required range and the Z84C0020 for the goal
  ([requirements.md](requirements.md)).
- The design does not meet 20 MHz yet. Place and route gives a mean
  highest bus clock of 17.64 MHz. A patch of the core gives a mean of
  20.54 MHz (minimum 19.70 MHz), but the patch is not in z80fpga yet
  ([bus_timing.md](bus_timing.md), "The /WAIT path and 20 MHz").
- Samster said that two web pages show that 20 MHz on an RC2014 needs
  changes to the memory or I/O boards. The review read the two pages on
  9 December 2026:
    - The Hackaday.io log of the eZ80 module for the RC2014 says that a
      20 MHz CPU with no wait states is too fast for many RC2014
      modules. The fix of that log is wait states and changed strobe
      timing in the CPU module.
    - The Lectronz turbo CPU module operates an RC2014 at 20 MHz with
      wait states for the memory and a slower clock for the I/O.
- Thus at 20 MHz, many RC2014 boards need help from the CPU module. The
  pages do not ask for a change to the memory or I/O boards.
- No check confirms the 14.7 MHz and 22 MHz statements of Bill Shen.

### The feature ideas

- Write-once lock: the design has one. A command with HIDE closes the
  control port until the next reset ([z80_control.md](z80_control.md)).
- Boot menu: the design has no menu for the Z80. Z80 code cannot load a
  ROM image again from the flash ([z80_control.md](z80_control.md)).
- Paging: memory mode 2 has only the RomWBW bank scheme, with ports 78h
  and 7Ch ([memory.md](memory.md)).
- ICD functions: the debug unit can stop, step, set 4 breakpoints, and
  read and write the registers and the memory
  ([debugger.md](debugger.md)). It has no memory test of the host, no
  repeat loop and no I/O port loop.
- Damage: only the ratings of the translators protect the 40 pins. The
  +5 V input from the host has no protection against reverse polarity or
  overvoltage. The eFuse U22 is only on the optional USB power path
  ([usb_power.md](usb_power.md)).
- No programming: a new board needs one load from a PC, the RP2354A
  firmware and the FPGA bitstream ([recovery.md](recovery.md), "First
  load of a new board"). After that load, the module operates with no
  cable.

### Z80 stock

Zilog issued the end-of-life notice of the Z84C00 on 15 April 2024. The
last-time-buy date was 14 June 2024. Digi-Key lists the Z84C0020PEG as
obsolete. Distributors and resellers still sell the stock that is left.
No check confirms the quantity of that stock.

### Corrections to the posts of 29 November 2026

- The posts said that the module "can optically isolate USB". The
  Si8641 and Si8642 are digital isolators with a capacitive barrier, not
  optocouplers. The repository says "digital isolator" and is correct.
  The posts still have the incorrect word.
- The cost of $535 a board that Samster gave is correct for the order of
  2 boards. Until 9 December 2026, [cost.md](cost.md) gave "about $312 a
  board" in its summary, which was the estimate for 5 boards.

## Changes of 9 December 2026

- [cost.md](cost.md): the summary gives the two PCBWay carts first. It
  tells why the estimate is lower than the carts.
- [requirements.md](requirements.md): R5 names the speed grade of the
  limits, and the new section "History of R5" gives the old text.
- [clock_speeds.md](clock_speeds.md): the requirement table names the AC
  limits and refers to R5.
- [bus_timing.md](bus_timing.md): a sentence names the speed grade of the
  10 MHz and 20 MHz columns.
- [mechanical.md](mechanical.md): Choice B gives the estimate of 80 to
  100 connector contacts.
- [README.md](../README.md): the dates of the Zilog notice, and the stock
  that is left.
- [prior_art.md](prior_art.md): the picoZ80 line gives the chip, the
  hosts, the timing, the licenses and the source. The eZ80 line gives the
  end-of-life notice of October 2026.
- The home page, the AI page and the Design page of the site got the
  same changes. The sentence "all pin groups meet the Z84C00 limits at
  10 MHz and at 20 MHz" now tells that the /WAIT path inside the FPGA,
  not a pin group, limits the bus clock. [debugger.md](debugger.md) and
  [plan.md](plan.md) got the same note.

## Proposed work

This work is not done. The owner decides.

Before the payment of the order:

- Make no change to the board. Each change needs a new layout and a new
  PCBWay review.
- Optional: put a paper copy of the 52.4 mm x 25.34 mm outline in real
  hosts, to find parts next to the Z80 socket.
- Optional: answer the offer of Rico.

After the board test:

1. Get PCBWay and JLCPCB quotes for three items. The first item is a
   standard 6-layer board with through vias, about 60 mm x 25 mm, with a
   0.15 mm drill. The second item is a 4-layer board of 52.4 mm x 25.34
   mm. The third item is a second assembly. Write the quotes in
   [cost.md](cost.md).
2. Measure the height under the module in a leaf socket, a turned-pin
   socket and a ZIF socket. Measure the space next to the Z80 socket on an
   RC2014 CPU module, an SC-series board and one other host. Write the
   values in [mechanical.md](mechanical.md).
3. Measure the FPGA use, the highest bus clock and the load time. Then
   choose the LFE5U-25F or the LFE5U-85F for the full version. Check the
   stock of the 25F first.
4. Add hardware tests to [plan.md](plan.md): /BUSREQ and /BUSACK during
   LDIR, /WAIT in memory, I/O and acknowledge cycles, /INT in IM 1 and
   IM 2, /NMI, /RESET, /HALT and a stopped CLK.
5. Measure the AC timing at 7.3728 MHz, 10 MHz and the highest clock that
   operates. Use a logic analyzer of 500 MS/s or more, and the symbol
   numbers of the data sheet. Measure a real Z84C0010 or Z84C0020 in the
   same host for comparison.
6. Ask Ed Silky if a test of the module in the ICD is possible. Ask Bill
   Shen for a host board at 18 MHz to 22 MHz.
7. Publish the bitstream, the firmware and the flash image, so that a
   user needs no development tools.
8. Add a memory test, an I/O port read and write, and a repeat loop to
   the debugger.

Next board revision:

- If the quotes and the measurements show a gain: a stack (Choice B)
  with a lower board of DIP-40 width.
- A TVS diode and reverse-polarity protection on the +5 V input from the
  host.
- A general paging register for memory mode 2: I/O port, bank bits,
  window address and window size. Read the TRS-80 Supermem documents
  first.

Documentation that is still open:

- A short text "why an FPGA and not an RP2350".
- In [toolchain.md](toolchain.md) and on the Build page, mark each tool
  as a tool for users or for developers.

## Questions for the owner

- What is the batch size of a later run? A stack is cheaper only for
  small runs.
- Which hosts must the module fit? The answer decides if the 8 mm
  overhang is a problem.
- Is the /HALT edge half a T-state late acceptable
  ([bus_timing.md](bus_timing.md), "Differences that remain")?
- Does the owner reply in the threads, for example to correct
  "optically"?

## Replies with an offer or a possible test

- Rico: offered to tell the lessons of an ECP5 card, with cost
  reduction.
- Ed Silky: the ICD operates on 20 MHz hosts. Ed Silky plans to compare
  the picoZ80 with a real Z80. Ed Silky made no offer to test this
  module.
- Bill Shen: has Z80 boards that operate at 20 MHz to 22 MHz. Bill Shen
  made no offer.
- Samster: the table of Samster shows a timing measurement method with
  the symbol numbers of the data sheet.

## Sources

- The three threads: see "The threads" above.
- [picoZ80 project page](https://eaw.app/picoz80/)
- [picoZ80 source and README](https://git.eaw.app/eaw/pico)
- [ICD of Ed Silky](https://github.com/AESilky/sd-zid)
- [RP2350 A4 stepping, Raspberry Pi](https://www.raspberrypi.com/news/rp2350-a4/)
- [Turbo CPU module for the RC2014, Lectronz](https://lectronz.com/products/turbo-cpu-module-designed-for-rc2014)
- [eZ80 CPU for the RC2014, RC2014/RCBus mapping, Hackaday.io](https://hackaday.io/project/196330-ez80-cpu-for-rc2014-and-other-backplanes/log/232634-rc2014rcbus-mapping)
- [One ROM, Hackaday, 3 September 2025](https://hackaday.com/2025/09/03/one-rom-the-latest-incarnation-of-the-software-defined-rom)
- [NextZ80, opencores](https://opencores.org/project/nextz80)
- [End-of-life for Z80 CPU and peripherals announced, Hackaday, 19 April 2024](https://hackaday.com/2024/04/19/end-of-life-for-z80-cpu-and-peripherals-announced/)
- [Z84C0020PEG, Digi-Key](https://www.digikey.de/en/products/detail/zilog/Z84C0020PEG/928994)
