#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""The RAM loader (tools/z80r_load.py) against the debug path, in simulation.

  mingw32-make test-load        (or make test-load)

The test drives build/tb_dbg_cosim.vvp through z80fpga's VvpJtagTransport:
the same ER1 scans that the firmware makes.  It loads a program, a block of
random bytes and an Intel HEX file in bank 85h, reads the memory back, starts
the program and checks what the program did.  Then it runs the loader as a
command, and checks the image errors and the report of a read-back
difference.

Last, on the cosim with memory mode 1 (tb_dbg_cosim_ovl.vvp: pages A and B
internal ROM, page C internal RAM), the loader writes a ROM image into the
internal pages.  The test reads the bus memory of the bench (its B command)
to see that no cycle of an internal page went to the bus, then runs a
program in the internal ROM.
"""
import contextlib
import io
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
Z80FPGA = os.path.abspath(os.environ.get("Z80FPGA", os.path.join(REPO, "..", "z80fpga")))
VVP = os.path.join(HERE, "build", "tb_dbg_cosim.vvp")
VVP_OVL = os.path.join(HERE, "build", "tb_dbg_cosim_ovl.vvp")
VVP_MEM2 = os.path.join(HERE, "build", "tb_dbg_cosim_mem2.vvp")
VVP_CTL = os.path.join(HERE, "build", "tb_dbg_cosim_ctl.vvp")
LOADER = os.path.join(REPO, "tools", "z80r_load.py")

sys.path.insert(0, os.path.join(REPO, "tools"))
import z80r_load  # noqa: E402

br = z80r_load.bridge_module(Z80FPGA)

fails = 0
checks = 0


def check(what, got, want):
    global fails, checks
    checks += 1
    if got != want:
        fails += 1
        g, w = repr(got), repr(want)
        print("FAIL: %s: got %s, expected %s" % (what, g[:80], w[:80]))


# The program for the run:
# 9000 21 34 12    LD HL,1234h
# 9003 22 00 91    LD (9100h),HL
# 9006 3E 5A       LD A,5Ah
# 9008 32 02 91    LD (9102h),A
# 900B 18 FE       JR 900Bh
PROG = bytes([0x21, 0x34, 0x12, 0x22, 0x00, 0x91, 0x3E, 0x5A,
              0x32, 0x02, 0x91, 0x18, 0xFE])
SPIN = 0x900B


def ihex(segs):
    """[(address, bytes)] -> Intel HEX text, 16 bytes a record."""
    out = []
    for addr, data in segs:
        for i in range(0, len(data), 16):
            chunk = data[i:i + 16]
            a = addr + i
            rec = bytes([len(chunk), a >> 8, a & 255, 0]) + chunk
            out.append(":" + (rec + bytes([-sum(rec) & 255])).hex().upper())
    out.append(":00000001FF")
    return "\n".join(out) + "\n"


def in_process(tmp):
    rng = random.Random(7)
    transport = br.VvpJtagTransport(VVP, cwd=Z80FPGA)
    unit = br.Unit(transport)
    log = []
    try:
        unit.sync()
        check("the core ran before the load", z80r_load.stop_core(unit), True)
        check("the core stopped", unit.status().stopped, True)

        # a program and 4 KB of random bytes in the high 32 KB
        block = bytes(rng.randrange(256) for _ in range(4096))
        bad = z80r_load.load(unit, [("prog", 0x9000, PROG), ("block", 0xA000, block)],
                             log=log.append)
        check("read-back differences", bad, 0)
        check("log of the program", log[0].startswith("prog: 13 bytes at 9000, verified"), True)
        check("the block in memory", unit.read_mem(0xA000, 4096), block)

        # an Intel HEX file in bank 85h, low 32 KB: two runs of records
        a = bytes(rng.randrange(256) for _ in range(40))
        b = bytes(rng.randrange(256) for _ in range(300))
        hx = os.path.join(tmp, "bank.hex")
        with open(hx, "w") as f:
            f.write(ihex([(0x1000, a), (0x2000, b)]))
        segs = z80r_load.read_image(hx)
        check("segments of the HEX file", [(s, len(d)) for s, d in segs], [(0x1000, 40), (0x2000, 300)])
        own = unit.read_mem(0x1000, 40) + unit.read_mem(0x2000, 300)
        log.clear()
        bad = z80r_load.load(unit, [("bank.hex", s, d) for s, d in segs], bank=0x85,
                             log=log.append)
        check("read-back differences in bank 85", bad, 0)
        check("log names the bank", "in bank 85" in log[0], True)
        check("the override is off after the load", unit.status().override, False)
        check("the CPU's own bank is unchanged",
              unit.read_mem(0x1000, 40) + unit.read_mem(0x2000, 300), own)
        unit.set_override(True, 0x85)
        check("bank 85 holds the file", unit.read_mem(0x1000, 40) + unit.read_mem(0x2000, 300), a + b)
        unit.set_override(False, 0)

        # start the program with interrupts off, then look at its results
        misc = unit.read_reg(z80r_load.R_MISC)
        unit.write_reg(z80r_load.R_MISC, misc | 3)
        check("IFF1 and IFF2 set", unit.read_reg(z80r_load.R_MISC) & 3, 3)
        unit.write_reg(z80r_load.R_MISC, misc & ~3)
        unit.write_reg(z80r_load.R_SP, 0xF000)
        unit.write_reg(z80r_load.R_PC, 0x9000)
        unit.cont()
        transport.pause_for(0.002)
        z80r_load.stop_core(unit)
        pc = unit.read_reg(z80r_load.R_PC)
        check("PC in the spin loop", pc in (SPIN, SPIN + 1), True)
        check("the program wrote 9100h", unit.read_mem(0x9100, 3), bytes([0x34, 0x12, 0x5A]))
        check("IFF1 and IFF2 off", unit.read_reg(z80r_load.R_MISC) & 3, 0)
        check("SP", unit.read_reg(z80r_load.R_SP), 0xF000)
    finally:
        transport.close()


class FakeUnit(object):
    """A unit whose memory loses bit 0 at 9005h: a byte that is not RAM."""

    def __init__(self):
        self.mem = bytearray(65536)
        self.override = []

    def write_mem(self, addr, data):
        self.mem[addr:addr + len(data)] = data
        if addr <= 0x9005 < addr + len(data):
            self.mem[0x9005] &= 0xFE

    def read_mem(self, addr, n):
        return bytes(self.mem[addr:addr + n])

    def set_override(self, on, bank):
        self.override.append((on, bank))


def fake_unit():
    u = FakeUnit()
    log = []
    bad = z80r_load.load(u, [("prog", 0x9000, bytes([0xFF] * 16))], bank=0x8E, log=log.append)
    check("differences found", bad, 1)
    check("difference reported", "1 bytes differ, the first at 9005 (wrote FF, read FE)" in log[0], True)
    check("override on, then off", u.override, [(True, 0x8E), (False, 0)])
    bad = z80r_load.load(u, [("prog", 0x9000, bytes([0xFF] * 16))], verify=False, log=log.append)
    check("no read-back with verify off", bad, 0)


class _TimeoutBridge:
    """A bridge whose unit never answers: the debug unit is off (z80r_ctl.sv)."""
    class SerialTransport:
        def __init__(self, port):
            pass

        def close(self):
            pass

    class Unit:
        def __init__(self, transport):
            pass

        def sync(self):
            raise TimeoutError("the debug unit did not answer")


def debug_off(tmp):
    binf = os.path.join(tmp, "off.bin")
    with open(binf, "wb") as f:
        f.write(bytes(4))
    saved = z80r_load.bridge_module
    z80r_load.bridge_module = lambda _path: _TimeoutBridge
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            rc = z80r_load.main(["--serial", "X", binf + "@9000"])
    finally:
        z80r_load.bridge_module = saved
    check("debug off: exit code", rc, 3)
    check("debug off: message", "debug disabled by target" in out.getvalue(), True)


def image_errors(tmp):
    binf = os.path.join(tmp, "p.bin")
    with open(binf, "wb") as f:
        f.write(bytes(32))
    hexf = os.path.join(tmp, "p.hex")
    with open(hexf, "w") as f:
        f.write(":03000000010203F7\n:00000001FF\n")
    badf = os.path.join(tmp, "bad.hex")
    with open(badf, "w") as f:
        f.write(":03000000010203F8\n:00000001FF\n")
    highf = os.path.join(tmp, "high.hex")
    with open(highf, "w") as f:
        f.write(":020000040001F9\n:0100000055AA\n:00000001FF\n")

    def err(spec):
        try:
            z80r_load.read_image(spec)
        except z80r_load.ImageError as e:
            return str(e)
        return None

    check("binary that ends at FFFF", z80r_load.read_image(binf + "@FFE0"), [(0xFFE0, bytes(32))])
    check("HEX file", z80r_load.read_image(hexf), [(0, bytes([1, 2, 3]))])
    check("binary with no address", "needs an address" in (err(binf) or ""), True)
    check("HEX file with an address", "holds its own addresses" in (err(hexf + "@100") or ""), True)
    check("binary past FFFF", "go past FFFF" in (err(binf + "@FFF0") or ""), True)
    check("bad address", "not a hex number" in (err(binf + "@xyz") or ""), True)
    check("bad checksum", "bad checksum" in (err(badf) or ""), True)
    check("address above FFFF", "above FFFF" in (err(highf) or ""), True)
    try:
        z80r_load.check_overlap([("a", 0x100, bytes(16)), ("b", 0x10F, bytes(4))])
        check("overlap found", False, True)
    except z80r_load.ImageError as e:
        check("overlap message", "both write 010F" in str(e), True)


# The program for the overlay, at A000h in the internal ROM:
# A000 3E 11       LD A,11h
# A002 32 00 A1    LD (A100h),A    internal ROM: the write is dropped
# A005 32 00 C1    LD (C100h),A    internal RAM
# A008 32 00 91    LD (9100h),A    the bus
# A00B 18 FE       JR A00Bh
OPROG = bytes([0x3E, 0x11, 0x32, 0x00, 0xA1, 0x32, 0x00, 0xC1,
               0x32, 0x00, 0x91, 0x18, 0xFE])


def overlay():
    rng = random.Random(9)
    transport = br.VvpJtagTransport(VVP_OVL, cwd=Z80FPGA)
    unit = br.Unit(transport)

    def bus(addr, n):
        got = transport._line("B %04x %x" % (addr, n), "BR")
        return int(got[0]), bytes(int(w, 16) for w in got[1:])

    try:
        unit.sync()
        z80r_load.stop_core(unit)
        rom = bytes(rng.randrange(256) for _ in range(2048))
        ram = bytes(rng.randrange(256) for _ in range(300))
        bad = z80r_load.load(unit, [("prog", 0xA000, OPROG), ("rom", 0xB800, rom),
                                    ("ram", 0xC000, ram)], log=lambda m: None)
        check("overlay: read-back differences", bad, 0)
        check("overlay: the image in the internal ROM", unit.read_mem(0xB800, 2048), rom)
        faults, b = bus(0xB800, 16)
        check("overlay: no bus cycle for an internal page", faults, 0)
        check("overlay: bus memory under the ROM unchanged", b, bytes([0x76] * 16))
        check("overlay: bus memory under the RAM unchanged", bus(0xC000, 16)[1], bytes([0x76] * 16))
        unit.write_reg(z80r_load.R_PC, 0xA000)
        unit.cont()
        transport.pause_for(0.002)
        z80r_load.stop_core(unit)
        check("overlay: PC in the spin loop", unit.read_reg(z80r_load.R_PC) in (0xA00B, 0xA00C), True)
        check("overlay: the ROM write was dropped", unit.read_mem(0xA100, 1), b"\x00")
        check("overlay: the RAM write", unit.read_mem(0xC100, 1), b"\x11")
        faults, b = bus(0x9100, 1)
        check("overlay: the bus write", b, b"\x11")
        check("overlay: bus memory under C100h", bus(0xC100, 1)[1], b"\x76")
        check("overlay: no bus cycle for an internal page after the run", faults, 0)
    finally:
        transport.close()


# The program for memory mode 2, at 0100h in ROM bank 0 (in the SRAM):
# 0100 3A 00 80    LD A,(8000h)    common RAM (bank 8Fh)
# 0103 32 00 81    LD (8100h),A
# 0106 3E 99       LD A,99h
# 0108 32 50 01    LD (0150h),A    ROM bank 0: the write is dropped
# 010B 18 FE       JR 010Bh
MPROG = bytes([0x3A, 0x00, 0x80, 0x32, 0x00, 0x81, 0x3E, 0x99, 0x32, 0x50, 0x01,
               0x18, 0xFE])


def mem2():
    """The debug unit and the loader in memory mode 2 (tb_dbg_cosim_mem2.vvp)."""
    rng = random.Random(12)
    transport = br.VvpJtagTransport(VVP_MEM2, cwd=Z80FPGA)
    unit = br.Unit(transport)
    try:
        unit.sync()
        z80r_load.stop_core(unit)
        ram = bytes(rng.randrange(256) for _ in range(64))
        b80 = bytes(rng.randrange(256) for _ in range(48))
        b81 = bytes(rng.randrange(256) for _ in range(48))
        bad = z80r_load.load(unit, [("prog", 0x0100, MPROG), ("ram", 0x8000, ram)],
                             log=lambda m: None)
        check("mode 2: read-back differences, ROM bank 0 and common RAM", bad, 0)
        bad = z80r_load.load(unit, [("b80", 0x2000, b80)], bank=0x80, log=lambda m: None)
        check("mode 2: read-back differences, RAM bank 80h", bad, 0)
        bad = z80r_load.load(unit, [("b81", 0x2000, b81)], bank=0x81, log=lambda m: None)
        check("mode 2: read-back differences, RAM bank 81h", bad, 0)
        unit.set_override(True, 0x80)
        check("mode 2: bank 80h after the write of bank 81h", unit.read_mem(0x2000, 48), b80)
        unit.set_override(True, 0x81)
        check("mode 2: bank 81h", unit.read_mem(0x2000, 48), b81)
        unit.set_override(False, 0)
        check("mode 2: ROM bank 0 in the low 32 KB", unit.read_mem(0x0100, len(MPROG)), MPROG)
        unit.write_reg(z80r_load.R_PC, 0x0100)
        unit.cont()
        transport.pause_for(0.002)
        z80r_load.stop_core(unit)
        check("mode 2: PC in the spin loop", unit.read_reg(z80r_load.R_PC) in (0x010B, 0x010C), True)
        check("mode 2: the program copied common RAM", unit.read_mem(0x8100, 1), ram[:1])
        check("mode 2: the ROM write was dropped", unit.read_mem(0x0150, 1), b"\x00")
        faults = int(transport._line("B 0000 1", "BR")[0])
        check("mode 2: no memory cycle on the bus", faults, 0)
    finally:
        transport.close()


# Z80 code that removes the debug unit (docs/z80_control.md): the key 5A 38 30 52
# and the command 00h to port EEh, then a loop that counts at 9100h
# 9000 3E 5A D3 EE  3E 38 D3 EE  3E 30 D3 EE  3E 52 D3 EE  AF D3 EE
# 9011 2A 00 91 23 22 00 91 18 F8
RPROG = bytes([0x3E, 0x5A, 0xD3, 0xEE, 0x3E, 0x38, 0xD3, 0xEE, 0x3E, 0x30, 0xD3, 0xEE,
               0x3E, 0x52, 0xD3, 0xEE, 0xAF, 0xD3, 0xEE,
               0x2A, 0x00, 0x91, 0x23, 0x22, 0x00, 0x91, 0x18, 0xF8])


def removed_unit():
    """The loader against a module whose Z80 code removed the debug unit: the
    unit does not answer, and the core goes on running."""
    transport = br.VvpJtagTransport(VVP_CTL, cwd=Z80FPGA)
    unit = br.Unit(transport)
    try:
        unit.sync()
        z80r_load.stop_core(unit)
        bad = z80r_load.load(unit, [("rprog", 0x9000, RPROG)], log=lambda m: None)
        check("remove: loaded", bad, 0)
        unit.write_reg(z80r_load.R_PC, 0x9000)
        unit.cont()
        transport.pause_for(0.002)
        got = None
        try:
            unit.status()
        except TimeoutError as e:
            got = str(e)
        check("remove: the unit does not answer (TimeoutError)", got is not None, True)
        a = transport._line("B 9100 2", "BR")[1:]
        transport.pause_for(0.002)
        b = transport._line("B 9100 2", "BR")[1:]
        check("remove: the core runs on (the counter at 9100h counts)", a != b, True)
    finally:
        transport.close()


def command(tmp):
    binf = os.path.join(tmp, "prog.bin")
    with open(binf, "wb") as f:
        f.write(PROG)
    env = dict(os.environ, Z80FPGA=Z80FPGA)
    p = subprocess.run([sys.executable, "-I", LOADER, "--vvp-jtag", VVP, "--di", "--sp", "F000",
                        "--run", "9000", binf + "@9000"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                       universal_newlines=True, timeout=600)
    print(p.stdout.rstrip())
    check("loader exit code", p.returncode, 0)
    check("loader verified", "prog.bin: 13 bytes at 9000, verified" in p.stdout, True)
    check("loader started the core", "core runs from 9000" in p.stdout, True)
    p = subprocess.run([sys.executable, "-I", LOADER, "--vvp-jtag", VVP, "--di", binf + "@9000"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                       universal_newlines=True, timeout=600)
    check("--di with no --run: exit code", p.returncode, 2)
    check("--di with no --run: message", "need --run or --resume" in p.stdout, True)


def main():
    if not all(os.path.isfile(v) for v in (VVP, VVP_OVL, VVP_MEM2)):
        sys.exit("%s not found: run make cosim first" % VVP)
    with tempfile.TemporaryDirectory() as tmp:
        image_errors(tmp)
        fake_unit()
        debug_off(tmp)
        in_process(tmp)
        command(tmp)
        overlay()
        mem2()
        if os.path.isfile(VVP_CTL):
            removed_unit()
    print("test_load: %d checks, %d failures" % (checks, fails))
    print("FAIL" if fails else "PASS")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
