# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""The KiCad symbol libraries for make_sch.py: load a symbol, flatten
`extends`, and list its pins with their connection points.
"""
import copy
import os

import kisexp as S

KICAD = os.environ.get("KICAD_DIR") or os.path.join(
    os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0")
SYMDIR = os.path.join(KICAD, "share", "kicad", "symbols")

_libs = {}


def library(name, path=None):
    if name not in _libs:
        p = path or os.path.join(SYMDIR, name + ".kicad_sym")
        with open(p, encoding="utf-8") as f:
            _libs[name] = S.parse(f.read())
    return _libs[name]


def raw(lib, name, path=None):
    for e in S.findall(library(lib, path), "symbol"):
        if e[1] == name:
            return e
    raise KeyError("%s:%s not in the library" % (lib, name))


def load(lib, name, path=None):
    """A copy of the symbol with `extends` resolved, named lib:name."""
    sym = copy.deepcopy(raw(lib, name, path))
    ext = S.find(sym, "extends")
    if ext:
        base = load(lib, ext[1], path)
        props = {p[1]: p for p in S.findall(sym, "property")}
        out = [base[0], S.q(name)]
        for e in base[2:]:
            if isinstance(e, list) and e[0] == "property" and e[1] in props:
                out.append(props.pop(e[1]))
            elif isinstance(e, list) and e[0] == "symbol":
                sub = copy.deepcopy(e)
                suffix = sub[1][len(ext[1]):]
                sub[1] = S.q(name + suffix)
                out.append(sub)
            else:
                out.append(e)
        # properties of the derived symbol that the base does not have
        i = 2
        while i < len(out) and not (isinstance(out[i], list) and out[i][0] == "symbol"):
            i += 1
        for p in props.values():
            out.insert(i, p)
            i += 1
        sym = out
    sym[1] = S.q("%s:%s" % (lib, name.split(":")[-1]))
    for sub in S.findall(sym, "symbol"):
        if ":" in sub[1]:
            sub[1] = S.q(sub[1].split(":")[-1])
    return sym


def pins(sym):
    """[(unit, number, name, type, x, y, angle)] of a loaded symbol."""
    out = []
    base = sym[1].split(":")[-1]
    for sub in S.findall(sym, "symbol"):
        suffix = sub[1][len(base):]                  # _<unit>_<style>
        parts = suffix.strip("_").split("_")
        unit = int(parts[0]) if parts and parts[0].isdigit() else 0
        style = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
        if style > 1:
            continue                                  # the alternate body style
        for p in S.findall(sub, "pin"):
            at = S.find(p, "at")
            name = S.find(p, "name")[1]
            num = S.find(p, "number")[1]
            out.append((unit, num, name, p[1], float(at[1]), float(at[2]),
                        float(at[3]) if len(at) > 3 else 0.0))
    return out


def units(sym):
    return sorted({u for u, *_ in pins(sym) if u > 0}) or [1]
