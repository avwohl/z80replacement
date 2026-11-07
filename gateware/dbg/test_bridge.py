#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""GDB remote protocol against the debug path of the module, in simulation.

  mingw32-make cosim            (or make cosim)
  python3 test_bridge.py

docs/debugger.md, Tests items 1 and 2.  The test starts z80fpga's bridge
(tools/z80dbg_bridge.py --vvp-jtag) on build/tb_dbg_cosim.vvp: the pin stage,
the core, the debug unit on ER1, a model of JTAGG and a bus model.  This file
is the GDB side: it sends the packets that GDB sends, over TCP, and checks the
answers against the listing of dbg_prog.z80.
"""
import os
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
Z80FPGA = os.path.abspath(os.environ.get("Z80FPGA", os.path.join(HERE, "..", "..", "..", "z80fpga")))
BRIDGE = os.path.join(Z80FPGA, "tools", "z80dbg_bridge.py")
VVP = os.path.join(HERE, "build", "tb_dbg_cosim.vvp")

# from the listing of dbg_prog.z80
SUB, LOOP2 = 0x0128, 0x0183
COUNT, SUM, DONE = 0x8000, 0x8002, 0x8004

fails = 0
checks = 0


def check(what, got, want):
    global fails, checks
    checks += 1
    if got != want:
        fails += 1
        print("FAIL: %s: got %r, expected %r" % (what, got, want))


def checksum(p):
    return sum(p) & 0xFF


class Rsp(object):
    """The GDB end of the remote serial protocol, packet by packet."""

    def __init__(self, port):
        self.s = socket.create_connection(("127.0.0.1", port))
        self.s.settimeout(600)
        self.buf = b""

    def _byte(self):
        while not self.buf:
            self.buf = self.s.recv(4096)
            if not self.buf:
                raise EOFError("the bridge closed the connection")
        b, self.buf = self.buf[:1], self.buf[1:]
        return b

    def ask(self, text):
        p = text.encode()
        self.s.sendall(b"$" + p + b"#" + ("%02x" % checksum(p)).encode())
        while True:
            c = self._byte()
            if c == b"+":
                break
            if c == b"-":
                raise IOError("the bridge refused a packet")
        while self._byte() != b"$":
            pass
        out = b""
        while True:
            c = self._byte()
            if c == b"#":
                break
            out += c
        cs = self._byte() + self._byte()
        check("reply checksum", int(cs, 16), checksum(out))
        self.s.sendall(b"+")
        return out.decode()

    def mon(self, text):
        return bytes.fromhex(self.ask("qRcmd," + text.encode().hex())).decode()


def le16(h):
    return int(h[2:4] + h[0:2], 16)


def hex16le(v):
    return "%02x%02x" % (v & 0xFF, v >> 8)


def reg(g, name):
    i = ["af", "bc", "de", "hl", "sp", "pc", "ix", "iy", "af'", "bc'", "de'", "hl'", "ir"].index(name)
    return le16(g[4 * i:4 * i + 4])


def word(c, at):
    return le16(c.ask("m%x,2" % at))


def main():
    if not os.path.exists(VVP):
        sys.exit("%s is missing: run make cosim first" % VVP)
    if not os.path.exists(BRIDGE):
        sys.exit("%s is missing: set Z80FPGA" % BRIDGE)
    image = open(os.path.join(HERE, "build", "dbg_prog.hex")).read().split()
    prog = bytes(int(b, 16) for b in image[0x0100:0x0108])

    pf = os.path.join(tempfile.mkdtemp(prefix="z80r_dbg."), "port")
    t0 = time.time()
    proc = subprocess.Popen([sys.executable, BRIDGE, "--vvp-jtag", VVP, "--listen", "0",
                             "--port-file", pf],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE, universal_newlines=True)
    port = None
    for _ in range(1200):
        if os.path.exists(pf) and open(pf).read().endswith("\n"):
            port = int(open(pf).read())
            break
        if proc.poll() is not None:
            break
        time.sleep(0.05)
    if port is None:
        proc.kill()
        sys.exit("the bridge gave no port: " + proc.stderr.read())
    c = Rsp(port)

    # ---- the handshake GDB makes; the bridge stops the running core
    sup = c.ask("qSupported:multiprocess+;swbreak+;hwbreak+")
    check("qSupported: hwbreak", "hwbreak+" in sup, True)
    # the core runs out of reset, so the bridge stopped it: SIGINT
    check("?", c.ask("?"), "T02")
    g = c.ask("g")
    check("g: 13 registers", len(g), 52)
    pc = reg(g, "pc")
    check("pc at the first stop is in the program", 0x0100 <= pc < 0x0200, True)

    # ---- memory through bus cycles
    check("m0100: the program", c.ask("m0100,%x" % len(prog)), prog.hex())
    check("M9000", c.ask("M9000,3:a1b2c3"), "OK")
    check("m9000", c.ask("m9000,3"), "a1b2c3")

    # ---- a breakpoint on sub, two passes, a step
    check("Z0 sub", c.ask("Z0,%x,1" % SUB), "OK")
    check("c to sub", c.ask("c"), "T05swbreak:;")
    check("pc at sub", reg(c.ask("g"), "pc"), SUB)
    n = word(c, COUNT)
    check("c to sub again", c.ask("c"), "T05swbreak:;")
    check("one pass between the stops", word(c, COUNT), n + 1)
    check("s", c.ask("s"), "T05")
    check("pc after ld hl,(COUNT)", reg(c.ask("g"), "pc"), SUB + 3)
    check("hl after ld hl,(COUNT)", reg(c.ask("g"), "hl"), n + 1)
    status = c.mon("status")
    check("monitor status: the bank copy of port 78h", "cpu-bank=8e" in status.lower(), True)

    # ---- monitor bank: the view of bank 85H, through I/O writes on the bus
    check("monitor bank 85", c.mon("bank 85").startswith("memory view: bank 85"), True)
    check("m1000 in bank 85", c.ask("m1000,4"), "85858585")
    check("M1000 in bank 85", c.ask("M1000,2:1122"), "OK")
    check("m1000 again", c.ask("m1000,3"), "112285")
    check("m9000 is the high 32 KB in any view", c.ask("m9000,3"), "a1b2c3")
    c.mon("bank cur")
    check("m1000 in the bank of the program", c.ask("m1000,3"), "000000")
    check("the bank copy after the view", "cpu-bank=8e" in c.mon("status").lower(), True)

    # ---- register write through P, then back
    g = c.ask("g")
    de = reg(g, "de")
    check("P2 (de)", c.ask("P2=" + hex16le(0x1234)), "OK")
    check("de written", reg(c.ask("g"), "de"), 0x1234)
    check("P2 back", c.ask("P2=" + hex16le(de)), "OK")

    # ---- a hardware breakpoint at loop2, at the end of phase 1
    check("z0 sub", c.ask("z0,%x,1" % SUB), "OK")
    check("Z1 loop2", c.ask("Z1,%x,1" % LOOP2), "OK")
    check("c to loop2", c.ask("c"), "T05hwbreak:;")
    check("pc at loop2", reg(c.ask("g"), "pc"), LOOP2)
    check("DONE", c.ask("m%x,1" % DONE), "55")
    check("COUNT", word(c, COUNT), 200)
    check("SUM", word(c, SUM), 20100)
    check("z1 loop2", c.ask("z1,%x,1" % LOOP2), "OK")

    # ---- interrupt from GDB while the program runs: GDB sends 0x03
    c.s.sendall(b"$c#63")
    while c._byte() != b"+":
        pass
    time.sleep(1.0)
    c.s.sendall(b"\x03")
    while c._byte() != b"$":
        pass
    out = b""
    while True:
        ch = c._byte()
        if ch == b"#":
            break
        out += ch
    c._byte(); c._byte()
    c.s.sendall(b"+")
    check("Ctrl-C stops the core", out.decode().startswith("T"), True)
    pc = reg(c.ask("g"), "pc")
    check("pc after Ctrl-C is in loop2", LOOP2 <= pc < LOOP2 + 9, True)

    c.s.sendall(b"$k#6b")
    try:
        proc.wait(60)
    except subprocess.TimeoutExpired:
        proc.kill()
    err = proc.stderr.read()
    if err.strip():
        print("bridge stderr:\n" + err)
    print("test_bridge: %d checks, %d failures, %.0f s" % (checks, fails, time.time() - t0))
    print("PASS" if fails == 0 else "FAIL")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
