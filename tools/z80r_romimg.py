#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Make the flash files of the boot copy: a ROM image with its settings, or the slot selector.

  python3 tools/z80r_romimg.py --map C003 --ro 0003 --kb 16 --slot 0 rom.bin@0000 -o slot0.bin
  python3 tools/z80r_romimg.py --mode2 SBC_std.rom --slot 0 -o slot0.bin
  python3 tools/z80r_romimg.py --select 0 -o select.bin

The tool prints the openFPGALoader command that writes each file.

At power-up the module reads the selector at BOOT_OFS (400000H) of the
configuration flash, then the slot that the selector gives
(gateware/bus/z80r_boot.sv).  Slot n is at 500000H + n * 100000H, n = 0 to
10.  A slot holds a header of 16 bytes and then the block RAM of the overlay,
OVL_KB KB: page p of the Z80 address space (p000H to pFFFH) is at block RAM
page (p mod OVL_KB/4), as in z80r_ovl.sv.  The header holds the settings
that replace the parameters of the bitstream: the internal pages (--map),
the read-only pages (--ro), the opcode echo, the console ACIA, and the
Z80 control port (--ctl-base, --ctl-hidden, --mem2-off, --ovl-off,
--dbg-locked; docs/z80_control.md).  --kb
must be the OVL_KB of the bitstream.  Byte 5 of the header is the size of
the image in 4 KB units.

--mode2 FILE makes a slot for memory mode 2 instead: the header (with the
echo and the ACIA settings) and the ROM of the DRAM, from a raw ROM file
(for example a RomWBW .rom).  --rom-kb is the MEM2_ROM_KB of the bitstream
(default 512); a shorter file is padded with FFH.

An input is FILE@ADDR (binary) or FILE.hex (Intel HEX), as for z80r_load.py.
Every byte must fall in a page of --map.  Bytes that no input gives are 00H.
--memh also writes the file as one hex byte per line, for $readmemh.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import z80r_load  # noqa: E402

MAGIC = b"Z80R"
SEL_MAGIC = b"Z80S"
VERSION = 1
BOOT_OFS = 0x400000
STRIDE = 0x100000
NSLOT = 11
FLAG_ECHO = 0x01
FLAG_ACIA = 0x02
FLAG_HIDDEN = 0x04      # the control port is hidden from power-up (z80r_ctl.sv)
FLAG_M2_OFF = 0x08      # memory mode 2 is off at reset
FLAG_OVL_OFF = 0x10     # memory mode 1 is off at reset
FLAG_DBG_LOCKED = 0x20  # Z80 code may not remove the debug unit


def slot_address(n):
    """The flash address of slot n."""
    return BOOT_OFS + STRIDE * (n + 1)


def check_map(ovl_map, ro, kb):
    if kb not in (4, 8, 16, 32, 64):
        raise z80r_load.ImageError("--kb %d: use 4, 8, 16, 32 or 64" % kb)
    if ro & ~ovl_map & 0xFFFF:
        raise z80r_load.ImageError("--ro %04X has pages that are not in --map %04X"
                                   % (ro, ovl_map))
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


def header(ovl_map, ro, kb, flags, acia_base, ctl_base=0):
    """The 16-byte header of a slot (z80r_boot.sv); byte 5 is the size in 4 KB."""
    return (MAGIC + bytes([VERSION, kb // 4, ovl_map & 0xFF, ovl_map >> 8, ro & 0xFF, ro >> 8,
                           flags, acia_base, ctl_base]) + bytes(3))


def build_mode2(rom, rom_kb, flags=FLAG_ECHO | FLAG_ACIA, acia_base=0x80, ctl_base=0):
    """A raw ROM -> the slot image of memory mode 2, header first."""
    if rom_kb % 4 or not 4 <= rom_kb <= 1020:
        raise z80r_load.ImageError("--rom-kb %d: a multiple of 4, 4 to 1020" % rom_kb)
    if len(rom) > rom_kb * 1024:
        raise z80r_load.ImageError("the ROM is %d bytes, more than --rom-kb %d" % (len(rom), rom_kb))
    return header(0, 0, rom_kb, flags, acia_base, ctl_base) + rom + bytes([0xFF]) * (rom_kb * 1024 - len(rom))


def build(segs, ovl_map, kb, ro=0, flags=FLAG_ECHO | FLAG_ACIA, acia_base=0x80, ctl_base=0):
    """segs: [(name, address, bytes)] -> the slot image, header first."""
    check_map(ovl_map, ro, kb)
    npages = kb // 4
    ram = bytearray(kb * 1024)
    for name, addr, data in segs:
        for i, v in enumerate(data):
            a = addr + i
            p = a >> 12
            if not ovl_map >> p & 1:
                raise z80r_load.ImageError("%s: address %04X is not in a page of --map %04X"
                                           % (name, a, ovl_map))
            ram[(p % npages) * 4096 + (a & 0xFFF)] = v
    return header(ovl_map, ro, kb, flags, acia_base, ctl_base) + bytes(ram)


def selector(n):
    """The selector: boot slot n (0 to NSLOT-1), or None for no image."""
    return SEL_MAGIC + bytes([0xFF if n is None else n])


def parse_hex(ap, opt, s, lo, hi):
    try:
        v = int(s, 16)
        if not lo <= v <= hi:
            raise ValueError
    except ValueError:
        ap.error("%s %s: hex, %X to %X" % (opt, s, lo, hi))
    return v


def write(path, data, memh):
    with open(path, "wb") as f:
        f.write(data)
    if memh:
        with open(memh, "w") as f:
            f.write("".join("%02x\n" % v for v in data))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--select", metavar="N",
                    help="write the selector for slot N (0 to 10), or 'off' for no image")
    ap.add_argument("--map", help="the internal pages, a page mask in hex (0000 is mode 0)")
    ap.add_argument("--mode2", metavar="FILE", help="a slot for memory mode 2, from a raw ROM file")
    ap.add_argument("--rom-kb", type=int, default=512,
                    help="MEM2_ROM_KB of the bitstream, for --mode2 (default 512)")
    ap.add_argument("--ro", default="0", help="the read-only pages, in hex (default 0)")
    ap.add_argument("--kb", type=int, default=16, help="OVL_KB of the bitstream (default 16)")
    ap.add_argument("--no-echo", action="store_true", help="no opcode echo on the data bus")
    ap.add_argument("--acia-base", default="80", help="the I/O address of the ACIA, in hex (default 80)")
    ap.add_argument("--no-acia", action="store_true", help="the ACIA off: its ports go to the bus")
    ap.add_argument("--ctl-base", default="0",
                    help="the I/O address of the control port (docs/z80_control.md), in hex; "
                         "0 (default) is the CTL_BASE of the bitstream")
    ap.add_argument("--ctl-hidden", action="store_true",
                    help="the control port is hidden from power-up (until the next reset)")
    ap.add_argument("--mem2-off", action="store_true", help="memory mode 2 is off at reset")
    ap.add_argument("--ovl-off", action="store_true", help="memory mode 1 is off at reset")
    ap.add_argument("--dbg-locked", action="store_true",
                    help="Z80 code may not remove the debug unit")
    ap.add_argument("--slot", type=int, default=0, help="the slot, for the printed command (default 0)")
    ap.add_argument("-o", "--output", required=True, help="the file to write")
    ap.add_argument("--memh", help="also write the file as hex bytes, one per line")
    ap.add_argument("image", nargs="*", help="FILE@ADDR or FILE.hex")
    a = ap.parse_args(argv)

    if a.select is not None:
        if a.map is not None or a.image:
            ap.error("--select makes the selector only: no --map and no inputs")
        if a.select == "off":
            n = None
        else:
            try:
                n = int(a.select)
                if not 0 <= n < NSLOT:
                    raise ValueError
            except ValueError:
                ap.error("--select %s: 0 to %d, or off" % (a.select, NSLOT - 1))
        write(a.output, selector(n), a.memh)
        print("%s: the selector, %s" % (a.output, "no image" if n is None else "slot %d" % n))
        print("write it with: openFPGALoader -c dirtyJtag -f -o 0x%X %s" % (BOOT_OFS, a.output))
        return 0

    if a.map is None and a.mode2 is None:
        ap.error("give --map (a slot image), --mode2 (a slot for mode 2) or --select (the selector)")
    if a.map is not None and a.mode2 is not None:
        ap.error("--map and --mode2 make different slots: give one")
    if not 0 <= a.slot < NSLOT:
        ap.error("--slot %d: 0 to %d" % (a.slot, NSLOT - 1))
    base = parse_hex(ap, "--acia-base", a.acia_base, 0, 0xFE)
    if base & 1:
        ap.error("--acia-base %s: the address must be even" % a.acia_base)
    ctl_base = parse_hex(ap, "--ctl-base", a.ctl_base, 0, 0xFF)
    flags = ((0 if a.no_echo else FLAG_ECHO) | (0 if a.no_acia else FLAG_ACIA)
             | (FLAG_HIDDEN if a.ctl_hidden else 0) | (FLAG_M2_OFF if a.mem2_off else 0)
             | (FLAG_OVL_OFF if a.ovl_off else 0) | (FLAG_DBG_LOCKED if a.dbg_locked else 0))
    if a.mode2 is not None:
        if a.image:
            ap.error("--mode2 takes one ROM file, no other inputs")
        try:
            with open(a.mode2, "rb") as f:
                rom = f.read()
            img = build_mode2(rom, a.rom_kb, flags, base, ctl_base)
        except (OSError, z80r_load.ImageError) as e:
            ap.error(str(e))
        write(a.output, img, a.memh)
        print("%s: %d bytes (header and %d KB of ROM for mode 2), %d bytes from %s; echo %s, ACIA %s"
              % (a.output, len(img), a.rom_kb, len(rom), a.mode2,
                 "off" if a.no_echo else "on", "off" if a.no_acia else "at %02XH" % base))
        print("write it to slot %d with: openFPGALoader -c dirtyJtag -f -o 0x%X %s"
              % (a.slot, slot_address(a.slot), a.output))
        return 0
    ovl_map = parse_hex(ap, "--map", a.map, 0, 0xFFFF)
    ro = parse_hex(ap, "--ro", a.ro, 0, 0xFFFF)
    try:
        segs = []
        for spec in a.image:
            name = os.path.basename(spec.rsplit("@", 1)[0] if "@" in spec else spec)
            segs.extend((name, addr, data) for addr, data in z80r_load.read_image(spec))
        z80r_load.check_overlap(segs)
        img = build(segs, ovl_map, a.kb, ro, flags, base, ctl_base)
    except z80r_load.ImageError as e:
        ap.error(str(e))
    write(a.output, img, a.memh)
    print("%s: %d bytes (header and %d KB), %d bytes of program; map %04X, ro %04X, echo %s, ACIA %s"
          % (a.output, len(img), a.kb, sum(len(d) for _, _, d in segs), ovl_map, ro,
             "off" if a.no_echo else "on", "off" if a.no_acia else "at %02XH" % base))
    print("write it to slot %d with: openFPGALoader -c dirtyJtag -f -o 0x%X %s"
          % (a.slot, slot_address(a.slot), a.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
