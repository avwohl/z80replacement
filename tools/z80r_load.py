#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Load RAM images into the Z80 system through the debug port of the module.

  python3 tools/z80r_load.py --serial COM5 prog.bin@9000 --run 9000
  python3 tools/z80r_load.py --serial /dev/cu.usbmodem3 --bank 85 disk.hex
  python3 tools/z80r_load.py --vvp-jtag gateware/dbg/build/tb_dbg_cosim.vvp ...

The loader stops the core with the debug unit (z80fpga dbg_unit.sv), writes
each image with the unit's P command, reads the image back with M, and then
leaves the core stopped, starts it at --run, or lets it go on (--resume).
The writes are real memory cycles on the Z80 bus (docs/debugger.md, item 5),
so the target must be RAM.  A ROM or a flash chip on a memory board does not
take the bytes, and the read-back reports the difference.

An image is FILE@ADDR for a binary file (ADDR in hex), or FILE for an Intel
HEX file (.hex or .ihx), which holds its own addresses.  --bank XX writes the
low 32 KB in bank XX with the unit's K command (the bank select of RomWBW at
ports 78h and 7Ch); the high 32 KB is common to all banks.

The bridge (z80dbg_bridge.py) and the loader use the same debug port.  Stop
the bridge before a load.  The loader takes the unit code from the z80fpga
checkout: --z80fpga, else $Z80FPGA, else ../z80fpga next to this repository.
"""
import argparse
import os
import sys
import time

R_SP, R_PC, R_MISC = 10, 11, 14


def bridge_module(z80fpga):
    tools = os.path.join(z80fpga, "tools")
    if not os.path.isfile(os.path.join(tools, "z80dbg_bridge.py")):
        raise SystemExit("z80r_load: %s/z80dbg_bridge.py not found; give --z80fpga" % tools)
    sys.path.insert(0, tools)
    import z80dbg_bridge
    return z80dbg_bridge


# ------------------------------------------------------------------ images

class ImageError(Exception):
    pass


def parse_hex16(text, what):
    try:
        v = int(text, 16)
    except ValueError:
        raise ImageError("%s %r is not a hex number" % (what, text))
    if not 0 <= v <= 0xFFFF:
        raise ImageError("%s %s is not in 0000 to FFFF" % (what, text))
    return v


def read_ihex(path):
    """Intel HEX: record types 00 (data), 01 (end), 02 and 04 (an upper
    address, which must be 0), 03 and 05 (a start address, ignored)."""
    segs = []
    upper = 0
    with open(path, encoding="ascii", errors="replace") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            where = "%s:%d" % (path, n)
            if line[0] != ":" or len(line) < 11 or len(line) % 2 == 0:
                raise ImageError("%s: not an Intel HEX record" % where)
            try:
                rec = bytes.fromhex(line[1:])
            except ValueError:
                raise ImageError("%s: not an Intel HEX record" % where)
            if len(rec) != rec[0] + 5:
                raise ImageError("%s: wrong record length" % where)
            if sum(rec) & 0xFF:
                raise ImageError("%s: bad checksum" % where)
            kind, data = rec[3], rec[4:-1]
            addr = (rec[1] << 8) | rec[2]
            if kind == 0x00:
                if upper:
                    raise ImageError("%s: an address above FFFF" % where)
                if addr + len(data) > 0x10000:
                    raise ImageError("%s: the data goes past FFFF" % where)
                if segs and segs[-1][0] + len(segs[-1][1]) == addr:
                    segs[-1][1].extend(data)
                else:
                    segs.append((addr, bytearray(data)))
            elif kind == 0x01:
                break
            elif kind in (0x02, 0x04):
                upper = int.from_bytes(data, "big")
            elif kind in (0x03, 0x05):
                pass
            else:
                raise ImageError("%s: record type %02X" % (where, kind))
    return [(a, bytes(d)) for a, d in segs]


def read_image(spec):
    """FILE@ADDR (binary) or FILE (Intel HEX) -> [(address, bytes), ...]"""
    path, at, addr = spec, None, None
    if "@" in spec:
        path, at = spec.rsplit("@", 1)
        addr = parse_hex16(at, "the address of " + path)
    ext = os.path.splitext(path)[1].lower()
    if not os.path.isfile(path):
        raise ImageError("%s: no such file" % path)
    if ext in (".hex", ".ihx"):
        if at is not None:
            raise ImageError("%s: an Intel HEX file holds its own addresses; remove @%s"
                             % (path, at))
        segs = read_ihex(path)
    else:
        if at is None:
            raise ImageError("%s: a binary file needs an address: %s@ADDR" % (path, path))
        with open(path, "rb") as f:
            data = f.read()
        if addr + len(data) > 0x10000:
            raise ImageError("%s: %d bytes at %04X go past FFFF" % (path, len(data), addr))
        segs = [(addr, data)] if data else []
    if not segs:
        raise ImageError("%s: no data" % path)
    return segs


def check_overlap(segs):
    spans = sorted((a, a + len(d), name) for name, a, d in segs)
    for (a0, e0, n0), (a1, e1, n1) in zip(spans, spans[1:]):
        if a1 < e0:
            raise ImageError("%s and %s both write %04X" % (n0, n1, a1))


# -------------------------------------------------------------------- load

def stop_core(unit, timeout=2.0):
    """Stop the core; return True when it was running before."""
    was_running = not unit.status().stopped
    if was_running:
        unit.halt()
        end = time.monotonic() + timeout
        while not unit.status().stopped:
            if time.monotonic() > end:
                raise IOError("the core did not stop: is /WAIT held low, "
                              "or /BUSREQ, or is the core in reset?")
    return was_running


def load(unit, segs, bank=None, verify=True, log=print):
    """Write each (name, address, bytes) and read it back.  Return the number
    of bytes that differ."""
    bad = 0
    if bank is not None:
        unit.set_override(True, bank)
    try:
        for name, addr, data in segs:
            t0 = time.monotonic()
            unit.write_mem(addr, data)
            msg = "%s: %d bytes at %04X" % (name, len(data), addr)
            if bank is not None and addr < 0x8000:
                msg += " in bank %02X" % bank
            if verify:
                back = unit.read_mem(addr, len(data))
                diff = [i for i in range(len(data)) if back[i] != data[i]]
                if diff:
                    i = diff[0]
                    msg += ", %d bytes differ, the first at %04X (wrote %02X, read %02X)" % (
                        len(diff), addr + i, data[i], back[i])
                    bad += len(diff)
                else:
                    msg += ", verified"
            dt = time.monotonic() - t0
            if dt > 0:
                msg += ", %.2f s" % dt
            log(msg)
    finally:
        if bank is not None:
            unit.set_override(False, 0)
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n")[0],
        epilog="An image is FILE@ADDR (binary, ADDR in hex) or FILE.hex (Intel HEX).")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--serial", metavar="PORT",
                     help="the debug port of the module (the second CDC port)")
    src.add_argument("--vvp-jtag", metavar="FILE",
                     help="the cosim of the module (gateware/dbg/build/tb_dbg_cosim.vvp)")
    ap.add_argument("--z80fpga", default=None,
                    help="the z80fpga checkout (default $Z80FPGA, else ../z80fpga)")
    ap.add_argument("--bank", metavar="XX", help="write the low 32 KB in bank XX (hex)")
    ap.add_argument("--no-verify", action="store_true", help="do not read the images back")
    ap.add_argument("--di", action="store_true",
                    help="clear IFF1 and IFF2 before the core runs again")
    ap.add_argument("--sp", metavar="ADDR", help="set SP (hex) before the core runs again")
    go = ap.add_mutually_exclusive_group()
    go.add_argument("--run", metavar="ADDR", help="start the core at ADDR (hex)")
    go.add_argument("--resume", action="store_true",
                    help="let the core go on from where it stopped")
    ap.add_argument("image", nargs="+", help="FILE@ADDR or FILE.hex")
    a = ap.parse_args(argv)

    try:
        bank = None
        if a.bank is not None:
            bank = int(a.bank, 16)
            if not 0 <= bank <= 0xFF:
                raise ValueError
    except ValueError:
        ap.error("--bank %s: a bank number in hex, 00 to FF" % a.bank)
    try:
        run_at = parse_hex16(a.run, "--run") if a.run is not None else None
        sp = parse_hex16(a.sp, "--sp") if a.sp is not None else None
        segs = []
        for spec in a.image:
            name = spec.rsplit("@", 1)[0] if "@" in spec else spec
            segs.extend((os.path.basename(name), addr, data) for addr, data in read_image(spec))
        check_overlap(segs)
    except ImageError as e:
        ap.error(str(e))
    if (a.di or sp is not None) and run_at is None and not a.resume:
        ap.error("--di and --sp need --run or --resume")

    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    z80fpga = os.path.abspath(a.z80fpga or os.environ.get("Z80FPGA")
                              or os.path.join(here, "..", "z80fpga"))
    br = bridge_module(z80fpga)
    if a.vvp_jtag:
        transport = br.VvpJtagTransport(os.path.abspath(a.vvp_jtag), cwd=z80fpga)
    else:
        transport = br.SerialTransport(a.serial)
    unit = br.Unit(transport)
    try:
        unit.sync()
        was_running = stop_core(unit)
        print("core stopped at PC %04X%s" % (unit.read_reg(R_PC),
                                             "" if was_running else " (it was stopped before)"))
        bad = load(unit, segs, bank, not a.no_verify)
        if bad:
            print("z80r_load: %d bytes differ; is the target RAM?" % bad)
            print("the core stays stopped")
            return 1
        if run_at is not None or a.resume:
            if sp is not None:
                unit.write_reg(R_SP, sp)
            if a.di:
                unit.write_reg(R_MISC, unit.read_reg(R_MISC) & ~3)
            if run_at is not None:
                unit.write_reg(R_PC, run_at)
            pc = unit.read_reg(R_PC)
            unit.cont()
            print("core runs from %04X" % pc)
        else:
            print("the core stays stopped; the bridge or --resume starts the core")
        return 0
    except TimeoutError as e:
        # The JTAG link answers a scan with no unit behind it: Z80 code can turn
        # the debug unit off with the control port (docs/z80_control.md).
        print("z80r_load: %s" % e)
        print("z80r_load: debug disabled by target?  Z80 code can turn the debug unit off.")
        print("z80r_load: a reset of the module (the /CORE_RESET pulse, see docs/recovery.md) "
              "or a power cycle gives the unit back.")
        return 3
    finally:
        transport.close()


if __name__ == "__main__":
    sys.exit(main())
