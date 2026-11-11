// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl

#include "efuse.h"
#include "hal.h"

static bool on;
static bool tripped;
static bool fault_seen;
static uint64_t fault_t0;

void efuse_init(void)
{
    on = false;
    tripped = false;
    fault_seen = false;
    hal_efuse_enable(false);
}

void efuse_set(bool want)
{
    // On while the eFuse is on with no fault: no change.  A pulse on EN would
    // switch the supply of the host off for the time of a new start.
    if (want && on && !hal_efuse_fault())
        return;
    // EN goes low first: a latched fault of the eFuse clears when EN is below
    // the shutdown threshold.
    hal_efuse_enable(false);
    if (want) {
        hal_delay_us(100);
        hal_efuse_enable(true);
    }
    on = want;
    tripped = false;
    fault_seen = false;
}

bool efuse_task(uint64_t now_us)
{
    if (!on)
        return false;
    if (!hal_efuse_fault()) {
        fault_seen = false;
        return false;
    }
    if (!fault_seen) {
        fault_seen = true;
        fault_t0 = now_us;
        return false;
    }
    if (now_us - fault_t0 < EFUSE_FAULT_US)
        return false;
    hal_efuse_enable(false);
    on = false;
    tripped = true;
    fault_seen = false;
    return true;
}

uint8_t efuse_status(void)
{
    return (uint8_t)((on ? EFUSE_ST_ON : 0) |
                     (hal_efuse_fault() ? EFUSE_ST_FAULT : 0) |
                     (tripped ? EFUSE_ST_TRIPPED : 0));
}
