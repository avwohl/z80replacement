// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The DirtyJTAG protocol on USB interface 0, for openFPGALoader
// (docs/usb_power.md).  The commands are those that openFPGALoader's
// dirtyJtag.cpp sends; the firmware answers CMD_INFO with "DJTAG2\n", so
// every command fits in one 64-byte packet.

#ifndef Z80R_DJTAG_H
#define Z80R_DJTAG_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// The reply of a command goes out in one write, which also sends the packet.
typedef void (*djtag_write_fn)(const uint8_t *buf, size_t len);

// Called for CMD_GOTOBOOTLOADER; may be NULL.
typedef void (*djtag_boot_fn)(void);

void djtag_init(djtag_write_fn write, djtag_boot_fn boot);

// Bytes from the OUT endpoint.  The USB stack gives a byte stream, so a
// command can come in two parts: the function keeps an incomplete command
// until the rest comes.  Returns the number of bytes it took (it takes fewer
// than len only when its buffer is full).
size_t djtag_feed(const uint8_t *buf, size_t len);

// The room in the buffer of djtag_feed.
size_t djtag_room(void);

// True from the first command until DJTAG_IDLE_US with no command: the JTAG
// pins then belong to openFPGALoader, and the debug port stops its scans.
#define DJTAG_IDLE_US 500000
bool djtag_active(void);

#endif
