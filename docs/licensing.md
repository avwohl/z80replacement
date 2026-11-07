# Licensing

The project uses two licenses. The hardware design files use the CERN Open
Hardware Licence Version 2, Strongly Reciprocal (CERN-OHL-S-2.0). All other
files use the GNU General Public License version 3 or later (GPL-3.0).

## Which files use which license

| Files | License | SPDX identifier | License text |
|---|---|---|---|
| `hardware/`: KiCad schematics, PCB layouts, symbol and footprint libraries, 3D models, bill of materials, fabrication output | CERN-OHL-S-2.0 | `CERN-OHL-S-2.0` | [LICENSE-HARDWARE](../LICENSE-HARDWARE) |
| `gateware/`: HDL, constraint files | GPL-3.0 | `GPL-3.0-or-later` | [LICENSE](../LICENSE) |
| `firmware/`: RP2354A firmware | GPL-3.0 | `GPL-3.0-or-later` | [LICENSE](../LICENSE) |
| `tools/`: host tools | GPL-3.0 | `GPL-3.0-or-later` | [LICENSE](../LICENSE) |
| `docs/`, README and other files | GPL-3.0 | `GPL-3.0-or-later` | [LICENSE](../LICENSE) |

The gateware must use GPL-3.0, because the gateware includes the z80fpga
core, and the z80fpga core is GPL-3.0.

The two licenses are not compatible with each other. Thus no file may
combine material from both groups. The board design and the gateware are
separate works, and the module only connects the two.

## Material from other projects in firmware/

- `firmware/pico_sdk_import.cmake` is a file of the pico-sdk with no
  change. The file keeps its license, BSD-3-Clause, and its notice.
- The layout of the MS OS 2.0 descriptors in
  `firmware/src/usb_descriptors.c` follows the TinyUSB example
  `webusb_serial` (MIT). The MIT license is compatible with GPL-3.0.
- The firmware links with the pico-sdk (BSD-3-Clause) and TinyUSB (MIT).
  The UF2 file thus contains code under those licenses too.

## Parts that the licenses do not cover

The CERN-OHL-S-2.0 excludes "Available Components" (section 1.7). These
are parts that anyone can buy and use, for example the ECP5 FPGA, the
DDR3L, the SN74LVC4245A and the RP2354A. The design files must include
enough information to buy and use each part. The part number in the bill
of materials and the data sheet reference give this information.

## Notice in each hardware file

Each KiCad schematic and each PCB layout carries this notice, in the title
block or as a text item on a documentation layer:

```
SPDX-License-Identifier: CERN-OHL-S-2.0
Copyright (C) 2026 Aaron Wohl

This source describes Open Hardware and is licensed under the CERN-OHL-S v2.
You may redistribute and modify this source and make products using it
under the terms of the CERN-OHL-S v2 (LICENSE-HARDWARE in this repository).
This source is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY,
INCLUDING OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A
PARTICULAR PURPOSE. Please see the CERN-OHL-S v2 for applicable conditions.

Source location: https://github.com/avwohl/z80replacement

As per CERN-OHL-S v2 section 4, should You produce hardware based on this
source, You must where practicable maintain the Source Location visible on
the PCB silkscreen of the module or other products you make using this
source.
```

## Source location on the board

Section 4 of the CERN-OHL-S-2.0 requires the source location on a product
only if a notice in the source asks for the source location. The notice
above asks for the source location. Thus the silkscreen of each module
shows:

```
github.com/avwohl/z80replacement
CERN-OHL-S-2.0
```

The module is small. If the text does not fit on the top side, put the
text on the bottom side.

The repository is private at this time. Make the repository public before
the first module goes to anyone outside the project. The source location
must stay accessible for at least three years (section 1.9).

## Notice in each code file

Each HDL, firmware and tool source file starts with:

```
SPDX-License-Identifier: GPL-3.0-or-later
Copyright (C) 2026 Aaron Wohl
```
