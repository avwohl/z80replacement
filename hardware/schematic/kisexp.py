# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""A small reader and writer of KiCad s-expressions, for make_sch.py.

A list is a Python list; an atom is a str (a symbol such as `pin`) or a
Quoted (a string in double quotes).  dump() writes the KiCad layout: one
tab for each level, short lists on one line.
"""
import re

TOKEN = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


class Quoted(str):
    """A string atom that KiCad writes in double quotes."""


def parse(text):
    stack, cur = [], []
    pos = 0
    while True:
        m = TOKEN.match(text, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        if m.group(1):
            stack.append(cur)
            cur = []
        elif m.group(2):
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif m.group(3) is not None:
            cur.append(Quoted(m.group(3).replace('\\"', '"').replace("\\\\", "\\")))
        else:
            cur.append(m.group(4))
    if stack:
        raise ValueError("unbalanced s-expression")
    return cur[0] if len(cur) == 1 else cur


def q(s):
    return Quoted(s)


def atom(a):
    if isinstance(a, Quoted):
        return '"' + a.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(a, float):
        s = ("%.4f" % a).rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(a)


def dump(x, level=0):
    if not isinstance(x, list):
        return atom(x)
    if all(not isinstance(e, list) for e in x) and len(x) <= 8:
        return "(" + " ".join(atom(e) for e in x) + ")"
    tab = "\t" * (level + 1)
    parts = []
    head = []
    for e in x:
        if isinstance(e, list) or parts:
            parts.append(e)
        else:
            head.append(e)
    s = "(" + " ".join(atom(e) for e in head)
    for e in parts:
        s += "\n" + tab + dump(e, level + 1)
    return s + "\n" + "\t" * level + ")"


def find(x, key):
    """The first child list of x whose head is key."""
    for e in x:
        if isinstance(e, list) and e and e[0] == key:
            return e
    return None


def findall(x, key):
    return [e for e in x if isinstance(e, list) and e and e[0] == key]
