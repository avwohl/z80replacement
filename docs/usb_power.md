# USB-C and power

## Two power domains

The module has two power domains with a digital isolator between them.

| Domain | Supply | Contents |
|---|---|---|
| Z80 side | +5V from DIP pin 11, GND from DIP pin 29 | Level translators, FPGA, DDR3L, flash, regulators, the Z80 side of the isolator |
| USB side | VBUS and GND of the USB-C connector | USB-C connector, ESD protection, 3.3 V LDO, USB microcontroller, the USB side of the isolator |

By default, no copper connects the two domains (R8). A computer on the
USB cable thus does not connect its ground to the ground of the Z80
system, and a ground loop cannot occur.

## USB side

| Function | Part (candidate) | Note |
|---|---|---|
| Connector | 16-pin USB 2.0 Type-C receptacle | At one short end of the module. See [mechanical.md](mechanical.md). |
| CC resistors | 5.1 kΩ on CC1 and CC2 | The module is a USB sink. |
| ESD protection | 2-line USB ESD diode array | On D+ and D−. |
| Regulator | 3.3 V LDO from VBUS | Supplies only the USB side, less than 50 mA. |
| USB microcontroller | Raspberry Pi RP2354A | RP2350 with 2 MB of flash in the package, QFN-60 (7 mm × 7 mm). Needs a 12 MHz crystal. |
| Isolator | Two 4-channel digital isolators, for example TI ISO7741 (3 forward, 1 reverse) and ISO7742 (2 forward, 2 reverse) | Confirm the package size and data rate. |

The RP2354A firmware uses the Raspberry Pi pico-sdk (BSD 3-clause). The
firmware gives the host computer these USB functions:

- a JTAG adapter that openFPGALoader can use, for example the DirtyJTAG
  protocol (pico-dirtyJtag already does this on the RP2040)
- a USB serial port that connects to a UART in the FPGA, for the console
  and for the ROM image loader

### Signals through the isolator

| Signal | Direction | Use |
|---|---|---|
| TCK, TMS, TDI | USB side to FPGA | ECP5 JTAG |
| TDO | FPGA to USB side | ECP5 JTAG |
| UART TX | USB side to FPGA | Loader commands, console input |
| UART RX | FPGA to USB side | Loader replies, console output |
| /CORE_RESET | USB side to FPGA | Holds the CPU core in reset during a load. Does not drive the bus /RESET. |
| DONE | FPGA to USB side | Tells the firmware that the FPGA has a configuration. |

openFPGALoader writes the ECP5 configuration flash through the ECP5 JTAG
port. Thus the isolator needs only the four JTAG signals for FPGA updates.

The Z80 side must have power during a load, because the FPGA and the flash
are on the Z80 side. If the Z80 system is off, the firmware reports that
the FPGA does not answer.

## Z80 side

| Rail | Source | Loads |
|---|---|---|
| 5 V | DIP pin 11 | Translator A ports, input of the regulators |
| 3.3 V | Buck converter from 5 V | FPGA VCCIO of the bus banks, flash, translator B ports, Z80 side of the isolator |
| 1.35 V | Buck converter from 5 V (full version) | DDR3L VDD and VDDQ, FPGA VCCIO of the DDR3L banks |
| 0.675 V | VREF divider or DDR termination regulator (full version) | DDR3L VREF. Decide if the short traces need VTT termination. |
| 2.5 V | LDO from 3.3 V | ECP5 VCCAUX |
| 1.1 V | Buck converter from 5 V | ECP5 core (VCC) |
| Oscillator | 25 MHz or 50 MHz, 2.0 mm × 1.6 mm | DDR3L controller and housekeeping logic |

Before the schematic, read the Lattice ECP5 hardware checklist for the
power-up order, the decoupling and the VCCAUX requirements.

### Current from the Z80 socket

A CMOS Z84C00 takes a few tens of milliamperes. An NMOS Z80 takes up to
about 200 mA. The module will take more than a CMOS Z80. Estimate the
current from the Lattice power calculator, then measure the current on the
first board. Put both values in this file. A system with a weak 5 V
supply can need a larger supply.

## Option: power the Z80 system from USB (R9)

Two solder jumpers make this option:

| Jumper | Default | When closed |
|---|---|---|
| JP1 | open | Connects VBUS to the Z80 +5V through a load switch with reverse current blocking and a current limit |
| JP2 | open | Connects the USB ground to the Z80 ground |

WARNING: WHEN YOU CLOSE JP1 AND JP2, THE USB CABLE IS NOT ISOLATED. The
ground of the computer then connects to the ground of the Z80 system.

The reverse current blocking prevents current from the Z80 supply into the
USB host if both supplies operate at the same time.

A USB-C sink with 5.1 kΩ CC resistors gets the default USB current, 500 mA
for USB 2.0. A USB-C source can advertise 1.5 A or 3.0 A on the CC line.
The RP2354A reads the CC voltage with its ADC and turns on the load switch
only when the source advertises enough current. A small RC2014 system can
operate from 1.5 A. A large system with many boards can need more current
than USB gives.
