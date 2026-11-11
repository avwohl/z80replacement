// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The eFuse U22 (TPS259470A) of the USB power option (docs/usb_power.md,
// "Option: power the Z80 system from USB").  Policy:
//   - The eFuse is OFF at reset and stays off until the host sends the USB
//     command EFUSE_REQ_SET with the value 1.  Nothing turns it on by itself.
//   - A fault on EFUSE_FLT_N (low) for EFUSE_FAULT_US without a break turns
//     the eFuse off again.  The state "tripped" stays until the host gives a
//     new command.
//   - The safe mode does not change the state of the eFuse.

#ifndef Z80R_EFUSE_H
#define Z80R_EFUSE_H

#include <stdbool.h>
#include <stdint.h>

// USB vendor control requests (any recipient, wIndex 0).
#define EFUSE_REQ_SET 0xE0      // host to device, wValue 1 = on, 0 = off
#define EFUSE_REQ_GET 0xE1      // device to host, 1 byte: EFUSE_ST_* bits

#define EFUSE_ST_ON      0x01   // the firmware drives EFUSE_EN high
#define EFUSE_ST_FAULT   0x02   // the pin EFUSE_FLT_N is low now
#define EFUSE_ST_TRIPPED 0x04   // the firmware turned the eFuse off after a fault

// The TPS259470A pulls FLT low while it limits the current, on reverse
// current, and on thermal shutdown.  A fault that is shorter than this time
// does not turn the eFuse off.
#define EFUSE_FAULT_US   20000

// Drives EFUSE_EN low (off, not tripped).
void efuse_init(void);

// A command of the host.  Turning on clears "tripped".  Turning off or on
// again also resets the fault latch of the eFuse (EN goes low first).
void efuse_set(bool on);

// Called in the main loop.  Returns true once, when the firmware has just
// turned the eFuse off because of a fault.
bool efuse_task(uint64_t now_us);

uint8_t efuse_status(void);

#endif
