# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (C) 2026 Aaron Wohl
"""Pin swap: an order of the FPGA balls and the translator channels with few
crossings between the nets.

    python pin_swap.py [--seed N] [--moves N] [--out build/pin_swap.json]
    python pin_swap.py --renet OLD_BASE_JSON FILE...
                                  after the change: the new nets in the
                                  escape files of U1 (docs/pcb.md)

The program reads the board (build/base.json), the escape and the fan-out of
U1 (escape/u1.json, escape/u1_fan.json) and the hops of U5
(build/unrouted.json).  It keeps the set of the balls and the escape: it
only changes which net goes to which ball.

1. The translators (U10 to U15): the order of the channels follows the
   order of the socket pins along the board edge, so that the nets from the
   A side to P1 do not cross.
2. The FPGA balls: a simulated annealing over swaps in a pool of balls that
   can carry the same signals.  The cost is the number of crossings of the
   straight lines from the start of each net at U1 (its hop or the end of
   its escape) to its other pads, plus a small cost for the length.

The pools: the Z80 bus and the translator controls (3.3 V, banks 0, 1, 2
and 7, not the clock balls); the DQ and DM balls of each DQS group of bank
3; the address and command balls of bank 6.  The two byte lanes can swap as
a unit (the DQS group of the FPGA to the other byte of the DDR3L).

The result (build/pin_swap.json) has the new ball of each FPGA signal and
the new channel lists of the translators.  The pin table in
gateware/top/make_lpf.py and the translator lists in
hardware/schematic/make_sch.py are the source; copy the result to them.
"""
import argparse
import json
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "gateware", "top"))
import make_lpf  # noqa: E402

from geom import BH, BW  # noqa: E402
LEN_COST = 0.05          # cost for each mm of line
TRANS = ("U10", "U11", "U12", "U13", "U14", "U15")


def net_of(sig):
    """The net name of an LPF signal, as hardware/schematic/make_sch.py."""
    s = sig.upper().replace("[", "").replace("]", "")
    return s


def perim(x, y):
    """The position along the board edge, counterclockwise from the
    top right corner (y = 0 is the top edge, pins 1 to 20)."""
    if y < BH / 2:
        return BW - x
    return BW + BH + x


def load(p):
    with open(os.path.join(HERE, p)) as f:
        return json.load(f)


def segs_cross(p1, p2, q1, q2):
    """Proper crossings of the lines p1-p2 with the lines q1-q2 (arrays)."""
    def orient(a, b, c):
        return np.sign((b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1])
                       - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0]))
    o1 = orient(p1, p2, q1)
    o2 = orient(p1, p2, q2)
    o3 = orient(q1, q2, p1)
    o4 = orient(q1, q2, p2)
    return (o1 * o2 < 0) & (o3 * o4 < 0)


def renet(old_base, files):
    """After a pin swap: give the escape files of U1 the new net of each ball,
    and the hash of the new build/base.json.  The balls and the copper stay
    the same; thus escape_bga.py and fanout_bga.py need not run again."""
    import hashlib
    new_path = os.path.join(HERE, "build", "base.json")
    with open(new_path, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()[:16]
    old = load(old_base)
    new = load("build/base.json")
    on = {p["num"]: p["net"] for p in old["pads"] if p["ref"] == "U1"}
    nn = {p["num"]: p["net"] for p in new["pads"] if p["ref"] == "U1"}
    if set(on) != set(nn):
        sys.exit("pin_swap: the balls of U1 differ")
    m = {}
    for b in on:
        if on[b] in m and m[on[b]] != nn[b]:
            sys.exit("pin_swap: net %s goes to two nets" % on[b])
        m[on[b]] = nn[b]
    for fn in files:
        d = load(fn)
        for e in d.get("escape", []) + d.get("hops", []):
            e["net"] = m[e["net"]]
        d["missing"] = [m[n] for n in d.get("missing", [])]
        d["base"] = h
        with open(os.path.join(HERE, fn), "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, indent=1)
    print("pin_swap: %d nets of U1 change; %s" % (sum(1 for k, v in m.items() if k != v), " ".join(files)))


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--renet":
        renet(sys.argv[2], sys.argv[3:])
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--moves", type=int, default=150000)
    ap.add_argument("--out", default="build/pin_swap.json")
    a = ap.parse_args()
    random.seed(a.seed)

    base = load("build/base.json")
    unr = load("build/unrouted.json")
    esc = load("escape/u1.json")
    fan = load("escape/u1_fan.json")
    pads = base["pads"]

    # --- the start of each U1 net: its hop, or the end of its escape
    start = {}
    for e in esc["escape"]:
        start[e["net"]] = tuple(e["path"][-1])
    for e in fan["escape"]:
        start[e["net"]] = tuple(e["path"][-1])
    for h in fan["hops"]:
        start[h["net"]] = tuple(h["v2"])
    ball_net = {p["num"]: p["net"] for p in pads if p["ref"] == "U1"}
    ball_xy = {p["num"]: (p["x"], p["y"]) for p in pads if p["ref"] == "U1"}
    ball_start = {b: start.get(n, ball_xy[b]) for b, n in ball_net.items()}

    # --- the hops of U5: the V2 next to each signal ball
    v2s = [(v["x"], v["y"], v["net"]) for v in unr["vias"]
           if v["top"] == "I1" and v["bot"] == "I2"]

    def u5_point(p):
        best = None
        for x, y, n in v2s:
            if n == p["net"]:
                d = math.hypot(x - p["x"], y - p["y"])
                if d < 0.6 and (best is None or d < best[0]):
                    best = (d, (x, y))
        return best[1] if best else (p["x"], p["y"])

    # --- 1. the translator channels
    p1 = {p["net"]: (p["x"], p["y"]) for p in pads if p["ref"] == "P1"}
    tpads = {}
    for p in pads:
        if p["ref"] in TRANS:
            tpads[(p["ref"], int(p["num"]))] = p
    trans = {}
    for ref in TRANS:
        chans = []
        for i in range(8):
            za = tpads[(ref, 3 + i)]["net"]
            fb = tpads[(ref, 21 - i)]["net"]
            if za.startswith("Z_"):
                chans.append((i, za, fb))
            elif fb.startswith(("A", "D")) and not fb.startswith(("ADIR", "DDIR")):
                chans.append((i, za, fb))     # an address or data channel
        order = sorted(chans, key=lambda c: perim(*p1[c[1]]))
        # the nets to the top edge take the first channels (near the top
        # edge), the nets to the bottom edge the last channels
        top = [c for c in order if p1[c[1]][1] < BH / 2]
        bot = [c for c in order if p1[c[1]][1] >= BH / 2]
        slots = list(range(len(top))) + list(range(8 - len(bot), 8))
        # the direction of the channels: pin 3 at the end of the translator
        # that gives fewer crossings of its lines to P1 (the orientation of
        # the translator decides it)
        def zcross(sl):
            ends = [(tpads[(ref, 3 + s)]["x"], tpads[(ref, 3 + s)]["y"]) + p1[c[1]]
                    for s, c in zip(sl, top + bot)]
            L = np.array(ends, float).reshape(-1, 4)
            X = segs_cross(L[:, None, :2], L[:, None, 2:], L[None, :, :2], L[None, :, 2:])
            return int(X.sum())
        rev = [7 - s for s in slots]
        if zcross(rev) < zcross(slots):
            slots = rev
        new = {}
        for slot, (_, za, fb) in zip(slots, top + bot):
            new[slot] = (za, fb)
        trans[ref] = new
    # the far pads of each net after the new channel order
    far = {}
    for p in pads:
        if p["ref"] in ("U1", "P1") or p["ref"] in TRANS:
            continue
        if p["ref"] == "U5":
            far.setdefault(p["net"], []).append(u5_point(p))
        elif p["ref"].startswith("U"):
            far.setdefault(p["net"], []).append((p["x"], p["y"]))
    for ref in TRANS:
        for i in range(8):
            for pin in (2, 22):
                p = tpads[(ref, pin)]
                far.setdefault(p["net"], [])
                if (p["x"], p["y"]) not in far[p["net"]]:
                    far[p["net"]].append((p["x"], p["y"]))
        for slot, (za, fb) in trans[ref].items():
            p = tpads[(ref, 21 - slot)]
            far.setdefault(fb, []).append((p["x"], p["y"]))

    # --- 2. the pools of balls
    pins = {sig: (ball, bank, kind) for sig, ball, bank, kind in make_lpf.PINS}
    bus = [b for s, (b, bank, k) in pins.items() if k in ("in", "out", "io") and bank in (0, 1, 2, 7)]
    lane = [[pins["ddr_dq[%d]" % (8 * L + i)][0] for i in range(8)] + [pins["ddr_dm[%d]" % L][0]]
            for L in (0, 1)]
    ac = [b for s, (b, bank, k) in pins.items() if bank == 6 and k == "ddr"]
    pools = [bus, lane[0], lane[1], ac]
    # the DQS pairs: they move only with their lane
    dqs = [[pins["ddr_dqs_p[%d]" % L][0]] for L in (0, 1)]
    for L in (0, 1):
        comp = [b for b, n in ball_net.items() if n == ball_net[dqs[L][0]].replace("_P", "_N")]
        dqs[L] += comp

    nets_moving = {ball_net[b] for pl in pools + dqs for b in pl}
    # the fixed nets of U1 with a far end: they take part in the crossings
    fixed = [n for n in set(ball_net.values())
             if n not in nets_moving and n in far and n in start and not n.startswith(("+", "GND"))]

    def build(assign):
        """assign: ball -> net.  The lines: (net, start, end)."""
        lines = []
        for b, n in assign.items():
            for q in far.get(n, []):
                lines.append((n, ball_start[b], q))
        for n in fixed:
            for q in far[n]:
                lines.append((n, start[n], q))
        return lines

    def cost_all(assign):
        lines = build(assign)
        P = np.array([l[1] for l in lines])
        Q = np.array([l[2] for l in lines])
        names = [l[0] for l in lines]
        X = segs_cross(P[:, None], Q[:, None], P[None], Q[None])
        same = np.array([[x == y for y in names] for x in names])
        X &= ~same
        cr = int(X.sum()) // 2
        ln = float(np.hypot(*(Q - P).T).sum())
        return cr, ln

    def anneal(assign):
        """Swaps of two nets in a pool; the cost of a net is recomputed
        against all lines."""
        lines = build(assign)
        idx = {}
        for k, l in enumerate(lines):
            idx.setdefault(l[0], []).append(k)
        P = np.array([l[1] for l in lines], float)
        Q = np.array([l[2] for l in lines], float)
        owner = np.array([hash(l[0]) for l in lines])
        ball_of = {n: b for b, n in assign.items()}

        def net_cost(ns):
            ks = [k for n in ns for k in idx.get(n, [])]
            if not ks:
                return 0.0
            X = segs_cross(P[ks][:, None], Q[ks][:, None], P[None], Q[None])
            X &= owner[ks][:, None] != owner[None]
            # a crossing between the two nets counts twice: halve it
            inner = 0
            if len(ns) == 2:
                ka = idx.get(ns[0], [])
                kb = idx.get(ns[1], [])
                if ka and kb:
                    inner = int(segs_cross(P[ka][:, None], Q[ka][:, None], P[kb][None], Q[kb][None]).sum())
            return float(X.sum() - inner) + LEN_COST * float(np.hypot(*(Q[ks] - P[ks]).T).sum())

        T0, T1 = 3.0, 0.02
        cur = None
        for m in range(a.moves):
            T = T0 * (T1 / T0) ** (m / a.moves)
            pl = random.choice(pools)
            b1, b2 = random.sample(pl, 2)
            n1, n2 = assign[b1], assign[b2]
            before = net_cost([n1, n2])
            # move
            for k in idx.get(n1, []):
                P[k] = ball_start[b2]
            for k in idx.get(n2, []):
                P[k] = ball_start[b1]
            after = net_cost([n1, n2])
            d = after - before
            if d <= 0 or random.random() < math.exp(-d / T):
                assign[b1], assign[b2] = n2, n1
            else:
                for k in idx.get(n1, []):
                    P[k] = ball_start[b1]
                for k in idx.get(n2, []):
                    P[k] = ball_start[b2]
        return assign

    def run(swap_lanes):
        assign = {b: ball_net[b] for pl in pools + dqs for b in pl}
        if swap_lanes:
            for b0, b1 in zip(lane[0] + dqs[0], lane[1] + dqs[1]):
                assign[b0], assign[b1] = ball_net[b1], ball_net[b0]
        c0 = cost_all(assign)
        assign = anneal(assign)
        c1 = cost_all(assign)
        return assign, c0, c1

    results = []
    for sw in (False, True):
        assign, c0, c1 = run(sw)
        print("pin_swap: lanes %s: crossings %d, length %.0f mm -> crossings %d, length %.0f mm"
              % ("swapped" if sw else "as now", c0[0], c0[1], c1[0], c1[1]))
        results.append((c1[0] + LEN_COST * c1[1], sw, assign, c1))
    results.sort(key=lambda r: r[0])
    _, sw, assign, c1 = results[0]

    # the FPGA signal of each net, and its new ball
    sig_of = {net_of(s): s for s in pins}
    newball = {}
    for b, n in assign.items():
        if n in sig_of:
            newball[sig_of[n]] = b
    out = {"lanes_swapped": sw, "crossings": c1[0], "length": round(c1[1], 1),
           "balls": {s: newball[s] for s in sorted(newball) if newball[s] != pins[s][0]},
           "translators": {ref: {str(k): list(v) for k, v in sorted(ch.items())} for ref, ch in trans.items()}}
    with open(os.path.join(HERE, a.out), "w") as f:
        json.dump(out, f, indent=1)
    print("pin_swap: %d balls change; %s" % (len(out["balls"]), a.out))


if __name__ == "__main__":
    main()
