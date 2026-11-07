#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""udb80 against the debug path of the module, in simulation.

  mingw32-make test-udb80       (or make test-udb80)

docs/debugger.md, Tests item 2.  um80 and ul80 build dbg_prog.z80 again with
debug information (build/udb/dbg_prog.dbg); the code bytes are the same as
those of the zasm image that the cosim runs (only the fill between the
blocks differs, FFH against 00H).  Then the test starts z80fpga's bridge on
build/tb_dbg_cosim.vvp and runs a udb80 session in batch mode: a breakpoint
on a label, the registers, a step, a backtrace through the stack (memory
reads on the bus), monitor status, and the results of the program.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
Z80FPGA = os.path.abspath(os.environ.get("Z80FPGA", os.path.join(HERE, "..", "..", "..", "z80fpga")))
BRIDGE = os.path.join(Z80FPGA, "tools", "z80dbg_bridge.py")
VVP = os.path.join(HERE, "build", "tb_dbg_cosim.vvp")
UDB = os.path.join(HERE, "build", "udb")

fails = 0


def check(what, ok):
    global fails
    if not ok:
        fails += 1
        print("FAIL: " + what)


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True)
    if p.returncode != 0:
        sys.exit("%s failed:\n%s" % (cmd[0], p.stdout))
    return p.stdout


def main():
    for tool in ("um80", "ul80", "udb80"):
        if shutil.which(tool) is None:
            sys.exit("%s is missing: pip install um80 (0.4.2 or later)" % tool)
    if not os.path.exists(VVP):
        sys.exit("%s is missing: run make cosim first" % VVP)

    # ---- the program with debug information
    os.makedirs(UDB, exist_ok=True)
    shutil.copy(os.path.join(HERE, "dbg_prog.z80"), os.path.join(UDB, "dbg_prog.mac"))
    run(["um80", "-e", ".Z80", "--aseg", "-g", "--debug-info", "dbg_prog.mac",
         "-o", "dbg_prog.rel"], UDB)
    run(["ul80", "--debug-info", "--bin", "-p", "0", "--allow-overlap",
         "-o", "dbg_prog.bin", "dbg_prog.rel"], UDB)
    ul = open(os.path.join(UDB, "dbg_prog.bin"), "rb").read()
    zasm = bytes(int(b, 16) for b in open(os.path.join(HERE, "build", "dbg_prog.hex")).read().split())
    same = all(u == z for u, z in zip(ul, zasm) if u != 0xFF)
    check("the ul80 image has the code bytes of the zasm image", same)

    # ---- the bridge on the cosim
    pf = os.path.join(tempfile.mkdtemp(prefix="z80r_udb."), "port")
    t0 = time.time()
    bridge = subprocess.Popen([sys.executable, BRIDGE, "--vvp-jtag", VVP, "--listen", "0",
                               "--port-file", pf],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.PIPE, universal_newlines=True)
    port = None
    for _ in range(1200):
        if os.path.exists(pf) and open(pf).read().endswith("\n"):
            port = int(open(pf).read())
            break
        if bridge.poll() is not None:
            break
        time.sleep(0.05)
    if port is None:
        bridge.kill()
        sys.exit("the bridge gave no port: " + bridge.stderr.read())

    cmds = ["break SUB", "continue", "info registers", "stepi", "backtrace",
            "monitor status", "delete", "break LOOP2", "continue",
            "x/6xb 0x8000", "kill"]
    args = ["udb80", "dbg_prog.dbg", "-d", ".", "--connect", "127.0.0.1:%d" % port, "--batch"]
    for c in cmds:
        args += ["-ex", c]
    p = subprocess.run(args, cwd=UDB, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True, timeout=900)
    out = p.stdout
    try:
        bridge.wait(60)
    except subprocess.TimeoutExpired:
        bridge.kill()

    check("breakpoint on SUB with its source line",
          "Breakpoint 1, SUB () at dbg_prog.mac:" in out and "sub:     ld hl,(COUNT)" in out)
    check("pc in info registers", "pc   0x0128" in out)
    check("stepi goes to the next line", "inc hl" in out)
    check("backtrace through the stack to LOOP", "in LOOP () at dbg_prog.mac:" in out)
    check("monitor status: the bank copy", "cpu-bank=8E" in out)
    check("breakpoint on LOOP2", "Breakpoint 2, LOOP2 () at dbg_prog.mac:" in out)
    check("COUNT 200, SUM 20100, DONE 55H",
          "0xc8\t0x00\t0x84\t0x4e\t0x55" in out)
    if fails:
        print(out)
    print("test_udb80: %d failures, %.0f s" % (fails, time.time() - t0))
    print("PASS" if fails == 0 else "FAIL")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
