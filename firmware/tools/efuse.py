#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Turn the eFuse U22 of the USB power option on or off, or show its state.

    efuse.py status | on | off

The commands are the USB vendor requests EFUSE_REQ_SET (E0H) and
EFUSE_REQ_GET (E1H) of firmware/src/efuse.h.  The tool needs pyusb and a
libusb backend.  On Windows, interface 0 uses WinUSB (docs/firmware.md).
Test: not run on a board.
"""
import sys

VID, PID = 0x1209, 0xC0CA
REQ_SET, REQ_GET = 0xE0, 0xE1
ST_ON, ST_FAULT, ST_TRIPPED = 1, 2, 4


def main(argv):
    if len(argv) != 2 or argv[1] not in ("status", "on", "off"):
        print(__doc__)
        return 2
    import usb.core
    dev = usb.core.find(idVendor=VID, idProduct=PID)
    if dev is None:
        print("no z80replacement module found")
        return 1
    # vendor request, recipient interface 0 (0x41 out, 0xC1 in)
    if argv[1] != "status":
        dev.ctrl_transfer(0x41, REQ_SET, 1 if argv[1] == "on" else 0, 0, None)
    st = dev.ctrl_transfer(0xC1, REQ_GET, 0, 0, 1)[0]
    print("eFuse: %s, fault pin: %s%s" % (
        "on" if st & ST_ON else "off",
        "LOW (fault)" if st & ST_FAULT else "high",
        ", turned off by the firmware after a fault" if st & ST_TRIPPED else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
