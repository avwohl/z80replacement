// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The host model behind hal_host.c: the ECP5 TAP, and the 10-bit link of
// z80fpga's dbg_jtag_link.sv on ER1 with a debug unit that answers each byte
// with the byte XOR 5AH.  The unit takes a byte from the host mailbox only
// now and then (take_ppm per half TCK period), so the firmware sees RJ.

#ifndef Z80R_MODEL_H
#define Z80R_MODEL_H

#include <stdbool.h>
#include <stdint.h>

#define MODEL_IDCODE 0x21111043u    // LFE5U-12F

typedef struct {
    bool powered;           // false: TDO and DONE read low, as with the Si864xBA
    bool done;
    uint32_t take_ppm;      // chance that the unit takes a waiting byte
    // counters
    uint64_t er1_scans;     // Update-DR with ER1 as the instruction
    uint64_t rejects;       // HV scans that the link rejected
    uint64_t tap_resets;
    uint64_t core_resets;   // hal_core_reset() calls
} model_t;

extern model_t model;

void model_reset(void);
uint64_t model_now_ns(void);
void model_advance_ns(uint64_t ns);

#endif
