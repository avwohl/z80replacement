#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Make the flash image of the boot copy of memory mode 1 (docs/memory.md).

  python3 tools/z80r_romimg.py --map C003 --kb 16 rom.bin@0000 -o rom_img.bin
  openFPGALoader -c dirtyJtag -f -o 0x400000 rom_img.bin

At power-up the module reads the image at BOOT_OFS of the configuration
flash into the block RAM of the overlay (gateware/bus/z80r_boot.sv), before
the core starts.  The image is the 4 bytes "Z80R" and then the block RAM,
OVL_KB KB: page p of the Z80 address space (p000H to pFFFH) is at block RAM
page (p mod OVL_KB/4), as in z80r_ovl.sv.  --map and --kb must be the
OVL_MAP and OVL_KB of the bitstream.

An input is FILE@ADDR (binary) or FILE.hex (Intel HEX), as for z80r_load.py.
Every byte must fall in a page of --map.  Bytes that no input gives are 00H.
--memh also writes the image as one hex byte per line, for $readmemh.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import z80r_load  # noqa: E402

MAGIC = b"Z80R"


def build(segs, ovl_map, kb):
    """segs: [(name, address, bytes)] -> the image, MAGIC first."""
    if kb not in (4, 8, 16, 32, 64):
        raise z80r_load.ImageError("--kb %d: use 4, 8, 16, 32 or 64" % kb)
    npages = kb // 4
    used = {}
    for p in range(16):
        if ovl_map >> p & 1:
            b = p % npages
            if b in used:
                raise z80r_load.ImageError(
                    "--map %04X: pages %X and %X use the same block RAM page with --kb %d"
                    % (ovl_map, used[b], p, kb))
            used[b] = p
    ram = bytearray(kb * 1024)
    for name, addr, data in segs:
        for i, v in enumerate(data):
            a = addr + i
            p = a >> 12
            if not ovl_map >> p & 1:
                raise z80r_load.ImageError("%s: address %04X is not in a page of --map %04X"
                                           % (name, a, ovl_map))
            ram[(p % npages) * 4096 + (a & 0xFFF)] = v
    return MAGIC + bytes(ram)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--map", required=True, help="OVL_MAP of the bitstream, in hex")
    ap.add_argument("--kb", type=int, default=16, help="OVL_KB of the bitstream (default 16)")
    ap.add_argument("-o", "--output", required=True, help="the image file to write")
    ap.add_argument("--memh", help="also write the image as hex bytes, one per line")
    ap.add_argument("image", nargs="+", help="FILE@ADDR or FILE.hex")
    a = ap.parse_args(argv)
    try:
        ovl_map = int(a.map, 16)
        if not 0 < ovl_map <= 0xFFFF:
            raise ValueError
    except ValueError:
        ap.error("--map %s: a page mask in hex, 0001 to FFFF" % a.map)
    try:
        segs = []
        for spec in a.image:
            name = os.path.basename(spec.rsplit("@", 1)[0] if "@" in spec else spec)
            segs.extend((name, addr, data) for addr, data in z80r_load.read_image(spec))
        z80r_load.check_overlap(segs)
        img = build(segs, ovl_map, a.kb)
    except z80r_load.ImageError as e:
        ap.error(str(e))
    with open(a.output, "wb") as f:
        f.write(img)
    if a.memh:
        with open(a.memh, "w") as f:
            f.write("".join("%02x\n" % v for v in img))
    print("%s: %d bytes (Z80R and %d KB), %d bytes of program"
          % (a.output, len(img), a.kb, sum(len(d) for _, _, d in segs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
