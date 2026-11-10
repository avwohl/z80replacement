# Recovery

This document is about the recovery of a module with bad firmware, a bad
FPGA bitstream or bad flash contents. It gives the recovery levels, the
BOOTSEL button, and the rules that keep each level available.

## Summary

| Level | What is bad | Recovery | Status |
|---|---|---|---|
| 0 | The RP2354A firmware (USB does not start) | The BOOTSEL button SW1 and the USB boot loader in the boot ROM | Hardware done |
| 1 | An RP2354A firmware update | A/B firmware images with "try before you buy" (TBYB) | Firmware to do |
| 2 | The bitstream, the selector or a ROM slot in the flash U17 | JTAG through USB: openFPGALoader writes the flash | Works now (test on the board) |
| 3 | A bitstream that configures but does not operate correctly | A safe mode: the RP2354A erases the FPGA and loads an emergency bitstream | Gateware and firmware to do |

## Level 0: the BOOTSEL button

SW1 is a C&K KXT311LHS tactile switch (3.0 × 2.0 × 0.6 mm, top actuated).
It is on the top side at the USB end: the top side is the only side that
you can touch with the module in the socket. SW1 connects QSPI_SS of the
RP2354A to GND_USB through 1 kΩ, as the BOOTSEL button of the Pico 2.

To load new RP2354A firmware:

1. Push and hold SW1.
2. Connect the USB-C cable (or disconnect it and connect it again).
3. Release SW1. The computer shows the drive `RP2350`.
4. Copy the UF2 file of the firmware to the drive, or use `picotool load`.

The USB boot loader is in the mask ROM of the RP2354A. A bad flash cannot
erase it. The firmware can also read SW1 when it operates (the pico-examples
example `picoboard/button` shows how), so that SW1 can also start the
safe mode of level 3.

The SWD test pads (SWCLK, SWDIO, RUN) are the last path for the RP2354A,
with a Raspberry Pi Debug Probe.

## Level 1: firmware images

The 2 MB flash in the RP2354A package can hold two firmware images (A and
B) and a recovery image:

- The updater writes a new image into the other partition of the A/B
  pair. The boot ROM starts it in TBYB mode. The image must call `explicit_buy()`
  within 16.7 s, after USB starts and after a read of the ECP5 IDCODE.
  If it does not, the watchdog resets the chip and the boot ROM starts
  the old image.
- `explicit_buy()` erases the first sector of the other partition. Thus
  the recovery image (DirtyJTAG only) must be a separate partition, not
  the other half of the A/B pair.

This level is not in the firmware yet.

## Level 2: the flash of the FPGA

The JTAG port of the ECP5 is a dedicated port. It is always on, and it
has a higher priority than PROGRAMN (Lattice FPGA-TN-02039). The flash
contents do not change this. openFPGALoader writes the flash U17 through
the SPI pass-through of the ECP5 JTAG port. This needs no correct
bitstream. Thus one command through the USB-C port can write the
bitstream, the selector sector and each ROM slot again
([memory.md](memory.md)).

Conditions:

- The FPGA side must have power: 5 V on the socket, or JP1 closed (the
  USB 5 V then supplies the Z80 side through the eFuse).
- The RP2354A firmware must operate (level 0 repairs it).
- The test of a write with an empty or a bad flash on the board is to do.

An empty FPGA (no bitstream, or an erased configuration) does not drive
the Z80 bus: 10 kΩ pull-ups hold the output enables of the level
translators off ([bus_interface.md](bus_interface.md)).

## Level 3: the safe mode

The automatic golden-image fallback of the ECP5 (dual boot) starts only
on a CRC error or on a DONE time-out. A bitstream that configures but does
not operate correctly does not start it. Also, you cannot trust a bad
bitstream to read a button. Thus the safe mode uses JTAG from the RP2354A:

1. The firmware sees SW1 pushed for 5 s, or a USB command.
2. It erases the FPGA configuration through JTAG. The bus outputs go off
   immediately.
3. It loads an emergency bitstream directly into the FPGA SRAM. This
   bitstream does not come from the flash U17. It has a small monitor ROM
   and the flash programming path.

A first stage in the flash (a small bitstream at address 0 that only
selects the main image or the emergency image and jumps to it, as on the
apfaudio Tiliqua) is a possible addition. W25Q block protection on that
first stage prevents an accidental overwrite.

There is no spare isolator channel (the eight signals use all eight
channels of U3 and U4, [board_pins.md](board_pins.md)). Thus the RP2354A cannot pull
PROGRAMN. It uses the JTAG REFRESH instruction instead.

## When Z80 code removed the debug unit

Z80 code can turn off the debug unit and the other parts with the control
port ([z80_control.md](z80_control.md)). Any reset gives the parts back. The
firmware pulses `/CORE_RESET` when the host sends a break on the debug
port. The pulse needs the bus clock. Without the bus clock, use a power
cycle or level 3. Level 2 does not depend on the control port.

## Rules

- Do not write the OTP of the RP2354A. Do not set secure boot, debug
  disable or the BOOTSEL disable bits.
- Do not set the security, the password or the one-time options of the
  ECP5 in a bitstream.
- Do not use the Z80 RESET_N for recovery: the host drives it.

## Other projects

| Project | Recovery |
|---|---|
| [picoZ80](https://eaw.app/picoz80-usermanual/) | No buttons. BOOTSEL is a header pin that you connect to GND with a jumper. Two firmware slots with a checksum, updates through Wi-Fi into the inactive slot. No golden image. |
| [tranZPUter Fusion](https://git.eaw.app/eaw/tzpuFusion/raw/branch/main/README.md) | A JTAG header only |
| [apfaudio Tiliqua](https://apfaudio.github.io/tiliqua/bootloader.html) | ECP5 and RP2040: a boot loader bitstream at address 0, the RP2040 reconfigures the ECP5 through JTAG |
