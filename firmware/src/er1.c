// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl

#include "er1.h"
#include "board.h"
#include "djtag.h"
#include "hal.h"
#include "tap.h"

#define HV 0x100
#define FV 0x100
#define RJ 0x200

#define PROBE_US      500000    // retry after no power or no DONE
#define CHECK_US     1000000    // IDCODE check while idle
#define ER1_ID_FRESH_US  CHECK_US   // age limit of id_ok for er1_idcode_ok()
#define POLL_MIN_US       50
#define POLL_MAX_US     1000

static const er1_io_t *io;
static bool ready;              // ER1 is the instruction, the scans run
static bool powered;
static bool id_ok;
static uint64_t id_time;        // when id_ok was read
static bool power_known;
static bool need_clear;         // a sticky flag can be set
static uint64_t next_probe, next_check, next_poll;
static uint32_t poll_gap;

void er1_init(const er1_io_t *p)
{
    io = p;
    ready = false;
    power_known = false;
    id_ok = false;
    id_time = 0;
    next_probe = next_check = next_poll = 0;
    poll_gap = POLL_MIN_US;
}

bool er1_ready(void)
{
    return ready;
}

static void probe(void);

bool er1_idcode_ok(void)
{
    // A stale value is not good enough for a decision to buy: while
    // openFPGALoader has the pins, or while data streams without a gap,
    // probe() does not run.  So read the IDCODE again when the value is old.
    if (djtag_active()) {
        id_ok = false;
        return false;
    }
    if (id_ok && hal_time_us() - id_time >= ER1_ID_FRESH_US)
        probe();
    return id_ok;
}

static bool idcode_valid(uint32_t id)
{
    // bit 0 of an IDCODE is always 1, so all 0 and all 1 are not IDCODEs: an
    // isolator with no power on the FPGA side gives one of them
    return id != 0 && id != 0xFFFFFFFFu && (id & 1);
}

static void set_power(bool on)
{
    if (!power_known || on != powered) {
        powered = on;
        power_known = true;
        if (io->power)
            io->power(on);
    }
}

// TAP reset, IDCODE, and ER1 when the FPGA answers and has a configuration.
static void probe(void)
{
    hal_tck(false);
    hal_set_tck_khz(TCK_ER1_KHZ);
    id_ok = idcode_valid(tap_read_idcode());
    id_time = hal_time_us();
    set_power(id_ok);
    if (powered && hal_done()) {
        tap_ir_scan(ECP5_IR_ER1, ECP5_IR_LEN, NULL);
        ready = true;
        need_clear = true;
    } else {
        ready = false;
    }
}

static uint16_t scan10(uint16_t w)
{
    uint64_t r;
    tap_dr_scan(w, 10, &r);
    return (uint16_t)r;
}

void er1_task(void)
{
    uint64_t now = hal_time_us();

    if (djtag_active()) {
        id_ok = false;          // the IDCODE is not known any more
        ready = false;          // openFPGALoader has the pins
        next_probe = now + PROBE_US;
        return;
    }
    if (!ready) {
        if (now < next_probe)
            return;
        next_probe = now + PROBE_US;
        probe();
        next_check = now + CHECK_US;
        return;
    }

    // Room for the unit's bytes: each scan can carry one.
    size_t room = io->unit_room();
    if (room < 2)
        return;
    size_t max = room - 1;
    if (max > ER1_BATCH)
        max = ER1_BATCH;

    uint8_t bytes[ER1_BATCH];
    size_t lead = need_clear ? 1 : 0;
    size_t n = io->host_peek(bytes, max - lead);

    if (n == 0) {
        if (now < next_poll)
            return;
        if (now >= next_check) {
            // A check while idle: DONE, and the power (a TAP reset, so ER1
            // must be loaded again).
            next_check = now + CHECK_US;
            if (!hal_done()) {
                ready = false;
                return;
            }
            probe();
            if (!ready)
                return;
        }
        uint8_t got[4];
        size_t ng = 0;
        size_t np = max < 4 ? max : 4;  // each poll scan can bring one byte
        for (size_t i = 0; i < np; i++) {
            uint16_t r = scan10(0);
            if (r & FV)
                got[ng++] = (uint8_t)r;
        }
        need_clear = false;     // an HV = 0 scan has run
        if (ng) {
            io->unit_write(got, ng);
            poll_gap = POLL_MIN_US;
            next_poll = now;
        } else {
            next_poll = now + poll_gap;
            if (poll_gap < POLL_MAX_US)
                poll_gap *= 2;
        }
        return;
    }

    uint8_t got[ER1_BATCH + 1];
    size_t ng = 0;
    if (lead) {
        uint16_t r = scan10(0);
        if (r & FV)
            got[ng++] = (uint8_t)r;
        need_clear = false;
    }
    size_t taken = n;
    for (size_t i = 0; i < n; i++) {
        uint16_t r = scan10(HV | bytes[i]);
        if (r & FV)
            got[ng++] = (uint8_t)r;
        if ((r & RJ) && taken == n)
            taken = i;          // this byte and all later ones are lost
    }
    if (taken)
        io->host_consume(taken);
    if (taken < n)
        need_clear = true;
    if (ng)
        io->unit_write(got, ng);
    // a command usually has a reply soon: poll again at once
    poll_gap = POLL_MIN_US;
    next_poll = now;
    next_check = now + CHECK_US;
}
