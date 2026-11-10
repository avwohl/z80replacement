#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Make the emergency bitstream image of the safe mode (src/safe.h).

  python3 mk_safe_image.py emergency.bit safe.bin

The input is the bitstream of ecppack --compress.  Load safe.bin into the
partition "safe_bitstream" with picotool load -o <address> safe.bin.
"""
import struct
import sys
import zlib

if len(sys.argv) != 3:
    sys.exit(__doc__)
data = open(sys.argv[1], "rb").read()
if len(data) == 0 or len(data) > 1024 * 1024 - 12:
    sys.exit("the bitstream does not fit in 1 MB: use ecppack --compress")
open(sys.argv[2], "wb").write(
    b"Z80E" + struct.pack("<II", len(data), zlib.crc32(data) & 0xFFFFFFFF) + data)
