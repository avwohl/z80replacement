// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The console port: CDC port 0 to and from the console UART in the FPGA
// (docs/usb_power.md, "The console").

#ifndef Z80R_CONSOLE_H
#define Z80R_CONSOLE_H

void console_init(void);
void console_task(void);

// A message of the firmware to the console port, for example "no power".
void console_message(const char *s);

#endif
