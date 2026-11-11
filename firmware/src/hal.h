// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The pins and the clock that the JTAG code uses.  hal_rp2354.c implements
// them on the RP2354A; test/hal_host.c implements them on a model of the
// ECP5 TAP, so the same tap.c, djtag.c and er1.c run in a host test.

#ifndef Z80R_HAL_H
#define Z80R_HAL_H

#include <stdbool.h>
#include <stdint.h>

void hal_jtag_init(void);
void hal_tck(bool v);
void hal_tms(bool v);
void hal_tdi(bool v);
bool hal_tdo(void);
bool hal_done(void);            // DONE of the ECP5: high = configured

// Half a TCK period.  hal_set_tck_khz() sets it; the value is clamped to
// TCK_MAX_KHZ.  Returns the frequency in kHz that it set.
uint32_t hal_set_tck_khz(uint32_t khz);
void hal_half_period(void);

uint64_t hal_time_us(void);

// Pulse /CORE_RESET low for CORE_RESET_PULSE_US.  The gateware loads the
// settings of the flash again (the control port, docs/z80_control.md:
// the parts that Z80 code removed come back, the debug unit included).  The
// pulse resets only the core and the FPGA state, not the host bus /RESET.
// The gateware sees it only while the bus clock runs.
void hal_core_reset(void);

// Board inputs that are not the JTAG pins.  hal_board_init() turns on the
// internal pull-up of GPIO 13 (EFUSE_FLT_N: the board has no external pull-up).
void hal_board_init(void);
void hal_efuse_enable(bool on); // drive EFUSE_EN (GPIO 12): true = high = eFuse on
bool hal_efuse_fault(void);     // true = the eFuse U22 reports a fault (pin low)
bool hal_sw1_down(void);        // true = SW1 (BOOTSEL button, QSPI_SS) is pushed

void hal_delay_us(uint32_t us);

// The emergency bitstream (safe mode): the address and the size of the
// partition SAFE_PART_ID.  Returns false when the flash has no such partition.
bool hal_safe_image(const uint8_t **p, uint32_t *max);

// Try before you buy (docs/recovery.md, level 1).  Returns the result code of
// the boot ROM: 0 is OK.
int hal_explicit_buy(void);

#endif
