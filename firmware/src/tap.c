// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl

#include "tap.h"
#include "hal.h"

bool tap_cycle(bool tms, bool tdi)
{
    hal_tms(tms);
    hal_tdi(tdi);
    hal_half_period();
    bool tdo = hal_tdo();
    hal_tck(true);
    hal_half_period();
    hal_tck(false);
    return tdo;
}

void tap_reset_to_idle(void)
{
    for (int i = 0; i < 5; i++)
        tap_cycle(true, false);
    tap_cycle(false, false);            // Run-Test/Idle
}

// From Run-Test/Idle: Select-DR (and Select-IR for ir), Capture, Shift.
static void scan(bool ir, uint64_t in, int n, uint64_t *out)
{
    uint64_t got = 0;
    tap_cycle(true, false);             // -> Select-DR-Scan
    if (ir)
        tap_cycle(true, false);         // -> Select-IR-Scan
    tap_cycle(false, false);            // -> Capture
    tap_cycle(false, false);            // -> Shift
    for (int i = 0; i < n; i++) {
        bool last = (i == n - 1);
        // the last bit leaves Shift for Exit1
        if (tap_cycle(last, (in >> i) & 1))
            got |= (uint64_t)1 << i;
    }
    tap_cycle(true, false);             // Exit1 -> Update
    tap_cycle(false, false);            // Update -> Run-Test/Idle
    if (out)
        *out = got;
}

void tap_ir_scan(uint64_t in, int n, uint64_t *out) { scan(true, in, n, out); }
void tap_dr_scan(uint64_t in, int n, uint64_t *out) { scan(false, in, n, out); }

void tap_dr_stream(const uint8_t *buf, uint32_t n, bool first, bool last)
{
    if (first) {
        tap_cycle(true, false);         // -> Select-DR-Scan
        tap_cycle(false, false);        // -> Capture
        tap_cycle(false, false);        // -> Shift
    }
    for (uint32_t i = 0; i < n; i++) {
        for (int b = 7; b >= 0; b--) {
            bool end = last && i == n - 1 && b == 0;
            tap_cycle(end, (buf[i] >> b) & 1);
        }
    }
    if (last) {
        tap_cycle(true, false);         // Exit1 -> Update
        tap_cycle(false, false);        // Update -> Run-Test/Idle
    }
}

uint32_t tap_read_idcode(void)
{
    uint64_t id;
    tap_reset_to_idle();
    tap_dr_scan(0, 32, &id);
    return (uint32_t)id;
}
