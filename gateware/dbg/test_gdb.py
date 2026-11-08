#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""GDB with the z80 target against the debug path of the module, in simulation.

  mingw32-make test-gdb         (or make test-gdb)

docs/debugger.md, Tests item 2.  um80 and ul80 build dbg_prog.z80 with debug
information, and dbg2elf (um80 0.4.2) makes build/udb/dbg_prog.elf.  Then the
test starts z80fpga's bridge on build/tb_dbg_cosim.vvp and runs GDB in batch
mode with um80's unwinder (udb80_unwind.py): a breakpoint on a label, the
registers, a step, a backtrace through the stack, monitor status, a write to
memory, and the results of the program.

The GDB must have the z80 target: $Z80R_GDB, else gdb-multiarch, else gdb.
On Windows, MSYS2 has gdb-multiarch (pacman -S mingw-w64-ucrt-x86_64-gdb-multiarch).
With no such GDB the test says SKIP, or fails when Z80R_REQUIRE_GDB=1.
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


def has_z80(gdb):
    try:
        p = subprocess.run([gdb, "-nx", "-batch", "-ex", "set architecture z80"],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return 'set to "z80"' in p.stdout


def find_gdb():
    names = [os.environ.get("Z80R_GDB"), "gdb-multiarch", "gdb"]
    if os.name == "nt":
        names.append(r"C:\msys64\ucrt64\bin\gdb-multiarch.exe")
    for n in names:
        if n and shutil.which(n) and has_z80(shutil.which(n)):
            return shutil.which(n)
    return None


def main():
    gdb = find_gdb()
    if gdb is None:
        if os.environ.get("Z80R_REQUIRE_GDB") == "1":
            print("no GDB with the z80 target\nFAIL")
            return 1
        print("no GDB with the z80 target: set Z80R_GDB\nSKIP")
        return 0
    for tool in ("um80", "ul80", "dbg2elf"):
        if shutil.which(tool) is None:
            sys.exit("%s is missing: pip install um80 (0.4.2 or later)" % tool)
    if not os.path.exists(VVP):
        sys.exit("%s is missing: run make cosim first" % VVP)

    # ---- the program with debug information, and its ELF file
    os.makedirs(UDB, exist_ok=True)
    shutil.copy(os.path.join(HERE, "dbg_prog.z80"), os.path.join(UDB, "dbg_prog.mac"))
    run(["um80", "-e", ".Z80", "--aseg", "-g", "--debug-info", "dbg_prog.mac",
         "-o", "dbg_prog.rel"], UDB)
    run(["ul80", "--debug-info", "--bin", "-p", "0", "--allow-overlap",
         "-o", "dbg_prog.bin", "dbg_prog.rel"], UDB)
    run(["dbg2elf", "dbg_prog.dbg"], UDB)
    unwinder = run(["dbg2elf", "--unwinder-path"], UDB).strip()

    # ---- the bridge on the cosim
    pf = os.path.join(tempfile.mkdtemp(prefix="z80r_gdb."), "port")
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

    # "break *sub" stops at the label; "break sub" would skip the prologue.
    cmds = ["set confirm off", "set pagination off", "source " + unwinder.replace("\\", "/"),
            "target remote 127.0.0.1:%d" % port,
            "break *sub", "continue", "info registers pc", "stepi", "x/i $pc",
            "backtrace", "monitor status",
            "set {char}0x9000 = 0xa5", "x/1xb 0x9000",
            "delete", "break *loop2", "continue", "x/5xb 0x8000", "kill"]
    args = [gdb, "-nx", "-batch", "dbg_prog.elf"]
    for c in cmds:
        args += ["-ex", c]
    p = subprocess.run(args, cwd=UDB, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True, timeout=900)
    out = p.stdout
    try:
        bridge.wait(60)
    except subprocess.TimeoutExpired:
        bridge.kill()

    check("breakpoint on sub", "Breakpoint 1, sub () at dbg_prog.mac:" in out)
    check("pc 0x128 in info registers", "0x128 <sub>" in out)
    check("stepi goes to the next instruction", "<sub+3>" in out)
    check("backtrace through the stack to loop", "in loop () at dbg_prog.mac:" in out)
    check("monitor status: the bank copy", "cpu-bank=8E" in out)
    check("a memory write reads back", "0x9000:\t0xa5" in out)
    check("breakpoint on loop2", "Breakpoint 2, loop2 () at dbg_prog.mac:" in out)
    check("COUNT 200, SUM 20100, DONE 55H",
          "0x8000:\t0xc8\t0x00\t0x84\t0x4e\t0x55" in out)
    if fails or os.environ.get("Z80R_SHOW"):
        print(out)
    print("test_gdb: %s, %d failures, %.0f s" % (gdb, fails, time.time() - t0))
    print("PASS" if fails == 0 else "FAIL")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
