# The schematic

`hardware/schematic` holds the KiCad 10 schematic of the full version
(LFE5U-85F and DDR3L). A Python program writes the schematic from a model of
the circuit. Do not edit the `.kicad_sch` files by hand: change the model in
`make_sch.py`, and write the files again.

STATUS: DRAFT, NOT REVIEWED. The schematic passes ERC with no errors, and
the netlist agrees with the pin assignment of the FPGA and of the RP2354A.
A person must still check the values and the footprints in "Items to check"
below against the data sheets. No layout exists yet.

## Files

| File | Function |
|---|---|
| `make_lib.py` | Writes `z80r.kicad_sym`: the ECP5 in csfBGA285, the 74LVC4245A in DHVQFN24, the TPS259470, and the power symbols of the rails |
| `make_fp.py` | Writes `z80r.pretty`: the footprints of the csfBGA285, the DHVQFN24 and the 40 socket pins (the geometry of the placement study), and of the TPS259470 (TI RPW0010A) |
| `make_sch.py` | Writes the project, the root sheet and five sheets, and `model.json` |
| `check_sch.py` | Runs ERC and compares the netlist with the model and with the other sources |
| `ecp5_csfbga285.csv` | The 285 balls of the csfBGA285: function, bank, dual function, pair. Made from the Lattice pinout file. |
| `kisexp.py`, `kilib.py` | Read and write KiCad s-expressions, and load library symbols |

## Make and check the schematic

KiCad 10 must be installed. The programs find KiCad in the folder of a user
install on Windows, or in the folder of the `KICAD_DIR` variable.

```
cd hardware/schematic
python make_lib.py
python make_fp.py
python make_sch.py
python check_sch.py
```

`check_sch.py` examines these items:

1. ERC gives no errors. The 12 warnings are spare translator inputs on GND.
2. Each pin of each part is on the net of the model, and each pin with no
   net in the model has a no-connect flag.
3. Each signal of `gateware/top/make_lpf.py` is on its ECP5 ball.
4. For each row of the isolator table in [board_pins.md](board_pins.md),
   the RP2354A pin, the isolator pins and the ECP5 ball are on the same
   nets.
5. No net has only one pin.

The last line is `PASS` or `FAIL`. A swap of two RP2354A GPIOs in the model
makes item 4 fail.

## How the sheets connect

Each pin gets a global label with the name of its net, a power symbol, or a
no-connect flag. The sheets have no wires and no sheet pins: a global label
connects to each label of the same name on each sheet. Net names come from
the LPF names: `a[0]` becomes `A0`, and `mreq_n` becomes `MREQ_N`. The nets
on the bus side of the translators start with `Z_`, for example `Z_A0`. The
nets on the USB side of the isolators end with `_U`, for example
`JTAG_TCK_U`.

| Sheet | Contents |
|---|---|
| Power | The three buck converters (3.3 V, 1.1 V, 1.35 V), the 2.5 V LDO, the PWR_FLAGs |
| Bus interface | The 40 socket pins, the six 74LVC4245A, the CLK buffer, the pull-ups |
| FPGA | The nine units of the ECP5, the configuration flash, the 25 MHz oscillator, the LEDs, the decoupling |
| DDR3L | The DDR3L part, VREF, ZQ, the CK termination, the decoupling |
| USB side | The USB-C connector, the RP2354A, the 12 MHz oscillator, the isolators, the eFuse and the jumpers of the USB power option |

## Decisions in the model

- **Translator direction.** DIR low sends B to A (toward the bus). U13 and
  U14 have DIR on GND. U15 has DIR on 5 V and /OE on GND. U10 and U11 take
  ADIR from the FPGA, and U12 takes DDIR. The spare inputs of U13 to U15
  are on GND.
- **Configuration.** CFG[2:0] = 010 (master SPI), with 10 kΩ resistors.
  PROGRAMN, INITN and DONE have 10 kΩ pull-ups to 3.3 V.
- **DDR3L.** The support parts follow the OrangeCrab r0.2.1
  (orangecrab-hardware, `DRAM.sch`), an ECP5 board with DDR3L:
  - VREF from two 1 kΩ 1 % resistors from 1.35 V, with 100 nF and 1 µF
    (VREFCA, VREFDQ and the VREF ball J1 of bank 3)
  - ZQ: 240 Ω 1 % to GND
  - CK and /CK: 51 Ω each to a 100 nF capacitor
  - VDD and VDDQ: each through a 600 Ω ferrite bead from 1.35 V. VDD and
    VDDQ each have 2 × 100 nF and 2 × 1 µF after the bead. The 1.35 V side
    of the beads has 2 × 22 µF and 2 × 1 µF.

  The model also has 10 kΩ pull-downs on RESET# and CKE. Ball T7 (A14)
  has no connection on a 2 Gbit part.
- **ECP5 decoupling.** As on the OrangeCrab (`DECOUPLING.sch`): pairs of
  10 nF and 100 nF, five on VCC, two on VCCAUX, two on the 1.35 V banks,
  and five on the 3.3 V banks, and one bulk capacitor on each rail.
- **Supplies.** The TLV62569 has a 0.6 V reference: 453 kΩ / 100 kΩ gives
  3.32 V, 100 kΩ / 120 kΩ gives 1.10 V, 100 kΩ / 80.6 kΩ gives 1.344 V.
- **RP2354A.** The GPIOs of [board_pins.md](board_pins.md). CC1 and CC2
  go to GPIO 26 and 27 (ADC). GPIO 12 enables the eFuse, and GPIO 13
  reads its fault output. USB D+ and D- have 27 Ω series resistors.
- **eFuse.** RILM 2.21 kΩ gives a current limit of about 1.5 A. The OVLO
  divider (383 kΩ / 100 kΩ) turns the eFuse off above about 5.8 V. A
  100 kΩ pull-down keeps the eFuse off until the RP2354A turns it on.

## Items to check

Check these items against the data sheets before the layout:

1. **CFG[2:0].** Done: 010 is master SPI. The OrangeCrab r0.2.1, which
   boots from its SPI flash, ties CFG_1 to 3.3 V and CFG_0 and CFG_2 to GND
   (`FPGA.sch`). The table of the ECP5-5G Versa board manual agrees.
2. **ECP5 decoupling and supplies.** The decoupling copies the OrangeCrab.
   Check it, the power-up order and VCCAUX against the ECP5 hardware
   checklist (TN1269). The
   csfBGA285 pinout file has no VCCJ ball. The ECP5 sysIO usage guide
   (TN1262) gives VCCIO8 as the supply of the JTAG balls, and VCCIO8 is
   3.3 V. The model has the JTAG resistors of TN1269: 4.7 kΩ pull-ups on
   TDI, TMS and TDO, and a 4.7 kΩ pull-down on TCK.
3. **74LVC4245A in DHVQFN24.** The pin numbers come from the TI data sheet
   (SCAS375) for the 24-pin packages. Check them, and the footprint, against
   the Nexperia data sheet and the SOT815-1 drawing. TI marks pin 23 as "NC,
   VCCB". The model puts pin 23 on 3.3 V.
4. **TPS259470 footprint.** Done: `make_fp.py` draws
   `z80r:TI_VQFN-HR-10_2x2mm_P0.5mm` from the land pattern example of TI
   drawing 4225183/A (RPW0010A) in the TPS25947 data sheet (SLVSFC9C). The
   corner pads 1, 4, 7 and 10 are L-shaped. Compare the footprint with the
   drawing once more before the order.
5. **RP2354A support parts.** "Hardware design with RP2350" (8 November
   2026) agrees with these parts of the model:
   - 33 Ω and 4.7 µF on VREG_AVDD
   - 4.7 µF on VREG_VIN and on the core supply
   - the Abracon AOTA-B201610S3R3 (3.3 µH)
   - 27 Ω on USB D+ and D-, and 100 nF at each IOVDD
   - 1 kΩ from QSPI_SS to the BOOTSEL contact (the button SW1)

   The guide has no pull-up on RUN. The 10 kΩ
   pull-up of the model does no harm. The layout of the regulator must
   copy the layout of the guide, with the inductor in the correct
   direction.
6. **Buck converters.** The TLV62569 data sheet (SLVSDG1C) agrees with the
   model: 2.2 µH, 10 µF at the input, 6.8 pF across the upper feedback
   resistor, and from table 4 two 22 µF on the 1.1 V output and one 22 µF
   on the 1.35 V and 3.3 V outputs. Check the saturation current of the
   2016 inductors against the load of each rail.
7. **DDR3L.** The support parts copy the OrangeCrab r0.2.1, which has a
   1 Gbit part. Check them against the data sheet of the selected 2 Gbit
   part.
8. **Inductor footprints.** L1 to L4 use `L_Murata_DFE201610P` (KiCad),
   the 2.0 × 1.6 mm body of the Murata DFE201610E (L1 to L3) and of the
   Abracon AOTA-B201610S3R3 (L4). Check the pads of the Abracon part
   against its data sheet.
9. **The USB-C shield.** The shield connects to GND_USB with no filter.

## Not in the schematic yet

- The lite version (LFE5U-12F, no DDR3L).
- Mounting holes, fiducials and logos.
- A connector for SWD. The RP2354A has test pads for SWCLK, SWDIO and RUN.
  BOOTSEL has the button SW1 ([recovery.md](recovery.md)).
