// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Try before you buy (docs/recovery.md, level 1).  The boot ROM starts a new
// image of the A/B pair in TBYB mode and resets the chip after 16.7 s unless
// the image calls explicit_buy().  This is the decision: when the image may
// buy.  The self-test is the USB device (mounted by the host) and a valid
// ECP5 IDCODE (the JTAG path works), both without a break for TBYB_HOLD_US.

#ifndef Z80R_TBYB_H
#define Z80R_TBYB_H

#include <stdbool.h>
#include <stdint.h>

#define TBYB_HOLD_US     1000000
#define TBYB_MAX_TRIES   3

typedef enum { TBYB_WAIT, TBYB_BUY, TBYB_DONE, TBYB_FAILED } tbyb_action_t;

typedef struct {
    bool ok;
    uint64_t ok_since;
    int tries;
    tbyb_action_t state;
} tbyb_t;

void tbyb_init(tbyb_t *t);

// Called in the main loop.  TBYB_BUY: call explicit_buy() and give the result
// to tbyb_result().
tbyb_action_t tbyb_update(tbyb_t *t, uint64_t now_us, bool usb_mounted,
                          bool idcode_ok);

// rc is the result of explicit_buy(): 0 is OK.
void tbyb_result(tbyb_t *t, int rc);

#endif
