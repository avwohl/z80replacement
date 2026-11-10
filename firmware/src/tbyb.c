// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl

#include "tbyb.h"

void tbyb_init(tbyb_t *t)
{
    t->ok = false;
    t->ok_since = 0;
    t->tries = 0;
    t->state = TBYB_WAIT;
}

tbyb_action_t tbyb_update(tbyb_t *t, uint64_t now_us, bool usb_mounted,
                          bool idcode_ok)
{
    if (t->state == TBYB_DONE || t->state == TBYB_FAILED)
        return t->state;
    if (!(usb_mounted && idcode_ok)) {
        t->ok = false;
        return TBYB_WAIT;
    }
    if (!t->ok) {
        t->ok = true;
        t->ok_since = now_us;
        return TBYB_WAIT;
    }
    if (now_us - t->ok_since >= TBYB_HOLD_US)
        return TBYB_BUY;
    return TBYB_WAIT;
}

void tbyb_result(tbyb_t *t, int rc)
{
    if (rc == 0) {
        t->state = TBYB_DONE;
        return;
    }
    // Do not buy a bad image: after TBYB_MAX_TRIES the image waits for the
    // reset of the boot ROM, which starts the old image.
    t->ok = false;
    if (++t->tries >= TBYB_MAX_TRIES)
        t->state = TBYB_FAILED;
}
