# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Route the signal tails of the board with Freerouting.

    python route.py [--passes N] [--ses FILE]

1. Export build/z80r.dsn from build/unrouted.kicad_pcb (make_pcb.py
   writes it: the board before the signal routing).
2. prep_dsn.py: fixed copper, plane layers, through vias only, via
   keepouts over the BGA ball fields, the class "power" for the supply nets.
3. Freerouting (the jar, Java 25) writes build/z80r.ses.  The router
   ignores the class "power": make_pcb.py makes all supply copper.
4. Copy the session file to route/z80r.ses (in git).  make_pcb.py adds
   its tracks and vias to the board (import_ses.py).

With --ses FILE, steps 1 to 3 are not done; FILE is the session file.

The paths of Java and of the jar come from the environment (JAVA,
FREEROUTING_JAR), with the defaults of docs/pcb.md.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
KICAD_PY = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0", "bin",
                        "python.exe")
JAVA = os.environ.get("JAVA", "C:/temp/tools/jre25/jdk-25.0.5+8-jre/bin/java.exe")
JAR = os.environ.get("FREEROUTING_JAR", "C:/temp/tools/freerouting-2.5.0/freerouting-2.5.0.jar")

EXPORT = """
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for r in ("U1", "U5"):
    fp = b.FindFootprintByReference(r)
    xs = [p.GetPosition().x / 1e6 for p in fp.Pads()]
    ys = [p.GetPosition().y / 1e6 for p in fp.Pads()]
    print("%.3f,%.3f,%.3f,%.3f" % (min(xs) - 0.4, min(ys) - 0.4, max(xs) + 0.4, max(ys) + 0.4))
if not pcbnew.ExportSpecctraDSN(b, sys.argv[2]):
    raise SystemExit("the DSN export failed")
"""


def copper_hash():
    """The same hash as copper_hash() in make_pcb.py."""
    h = hashlib.sha256()
    for p in (("build", "base.json"), ("escape", "u1.json"), ("power", "power.json")):
        with open(os.path.join(HERE, *p), "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=20)
    ap.add_argument("--ses")
    a = ap.parse_args()
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(os.path.join(HERE, "route"), exist_ok=True)
    ses = a.ses
    copper = copper_hash()
    if not ses:
        raw = os.path.join(BUILD, "z80r_raw.dsn")
        dsn = os.path.join(BUILD, "z80r.dsn")
        ses = os.path.join(BUILD, "z80r.ses")
        r = subprocess.run([KICAD_PY, "-c", EXPORT, os.path.join(BUILD, "unrouted.kicad_pcb"), raw],
                           check=True, capture_output=True, text=True)
        boxes = [l for l in r.stdout.split() if l.count(",") == 3]
        args = [sys.executable, os.path.join(HERE, "prep_dsn.py"), raw, dsn]
        for b in boxes:
            args += ["--keepout", b]
        subprocess.run(args, check=True)
        log = os.path.join(BUILD, "freerouting.log")
        with open(log, "w") as f:
            subprocess.run([JAVA, "-Xmx8g", "-jar", JAR,
                            "--gui.enabled=false",
                            "--usage_and_diagnostic_data.disable_analytics=true",
                            "--router.automatic_neckdown=false",
                            "--router.fanout.enabled=false",
                            "--router.autorouter.ignore_net_classes=power",
                            "-de", dsn, "-do", ses, "-mp", str(a.passes)],
                           check=True, stdout=f, stderr=subprocess.STDOUT, cwd=BUILD)
        print("route: Freerouting log in %s" % log)
    shutil.copy(ses, os.path.join(HERE, "route", "z80r.ses"))
    with open(os.path.join(HERE, "route", "z80r.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"copper": copper}, f)
    print("route: route/z80r.ses written; run make_pcb.py to add the tracks to the board")
    return 0


if __name__ == "__main__":
    sys.exit(main())
