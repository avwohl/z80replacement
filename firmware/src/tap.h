// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// TAP sequences on the pins of hal.h.  TCK is low between cycles.  One cycle
// sets TMS and TDI, waits half a period, samples TDO, raises TCK, waits half a
// period and lowers TCK.  TDO changes on the falling edge, so the sample is
// half a period after that edge (docs/usb_power.md, "JTAG clock").

#ifndef Z80R_TAP_H
#define Z80R_TAP_H

#include <stdbool.h>
#include <stdint.h>

bool tap_cycle(bool tms, bool tdi);

// Test-Logic-Reset (five cycles with TMS high), then Run-Test/Idle.
void tap_reset_to_idle(void);

// From Run-Test/Idle, shift n bits (bit 0 first) through IR or DR, and back to
// Run-Test/Idle through Update.  Returns the captured bits in *out (may be
// NULL).  n is 1 to 64.
void tap_ir_scan(uint64_t in, int n, uint64_t *out);
void tap_dr_scan(uint64_t in, int n, uint64_t *out);

// The IDCODE: a TAP reset makes IDCODE the data register of the ECP5.
uint32_t tap_read_idcode(void);

#endif
