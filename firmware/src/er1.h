// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The debug port: the bytes of the debug CDC port, through the 10-bit link
// register of z80fpga's debug unit on the ECP5 user register ER1
// (docs/debugger.md, item 1).  The rules are those of JtagLink in z80fpga's
// tools/z80dbg_bridge.py and of "JTAG link" in z80fpga docs/debug_unit.md:
//
//   - A scan is Capture-DR, 10 Shift-DR cycles and Update-DR, then one
//     Run-Test/Idle cycle.
//   - A host byte goes in bits 7 to 0 with HV (bit 8) at 1.  If the capture
//     of its scan has RJ (bit 9), the byte is lost, and so is every later
//     byte of the batch.  One scan with HV at 0 clears the sticky flag, and
//     the firmware sends again from the first rejected byte.
//   - A captured word with FV (bit 8) carries a byte from the unit.
//   - With nothing to send, scans with HV at 0 poll the unit.
//
// While openFPGALoader uses the JTAG pins (djtag_active()), the debug port
// makes no scans and keeps its bytes.  Then it waits for DONE, reads the
// IDCODE to find out whether the Z80 side has power, and loads ER1 again.

#ifndef Z80R_ER1_H
#define Z80R_ER1_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    // the bytes from the host that wait: copy up to max, do not remove
    size_t (*host_peek)(uint8_t *buf, size_t max);
    // remove n bytes that the unit took
    void (*host_consume)(size_t n);
    // room for bytes to the host, and the write of those bytes
    size_t (*unit_room)(void);
    void (*unit_write)(const uint8_t *buf, size_t n);
    // the Z80 side gets power (true) or loses it (false); may be NULL
    void (*power)(bool on);
} er1_io_t;

#define ER1_BATCH 32

void er1_init(const er1_io_t *io);
void er1_task(void);

// For tests and status: true when ER1 is loaded and the scans run.
bool er1_ready(void);

// True when the last probe read a valid IDCODE (the JTAG path to the FPGA
// works).  The TBYB self-test uses it.
bool er1_idcode_ok(void);

#endif
