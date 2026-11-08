// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The GPIO numbers of the RP2354A (docs/usb_power.md, "Signals through the
// isolator").
//
// CAUTION: the schematic does not assign these GPIOs yet.  The numbers below
// are a proposal: UART0 on GPIO 0 and 1 (its default pins), and the JTAG pins
// together on GPIO 2 to 5.  Change them here when the schematic exists.

#ifndef Z80R_BOARD_H
#define Z80R_BOARD_H

#define PIN_UART_TX     0   // console input, to the FPGA (Si8642 forward)
#define PIN_UART_RX     1   // console output, from the FPGA (Si8642 reverse)
#define PIN_TCK         2   // Si8641 forward
#define PIN_TMS         3   // Si8641 forward
#define PIN_TDI         4   // Si8641 forward
#define PIN_TDO         5   // Si8641 reverse
#define PIN_DONE        6   // DONE of the ECP5 (Si8642 reverse), high = configured
#define PIN_CORE_RESET  7   // /CORE_RESET (Si8642 forward), low holds the CPU core

// The console ACIA in the FPGA (docs/console.md).  The link is always
// CONSOLE_BAUD, 8N1: the FPGA side (gateware/bus/z80r_acia.sv, BAUD) must
// have the same value.
#define CONSOLE_UART        uart0
#define CONSOLE_BAUD        115200

// The ECP5 TAP: an 8-bit instruction register, ER1 is 0x32 (docs/debugger.md,
// item 2).
#define ECP5_IR_LEN     8
#define ECP5_IR_ER1     0x32

// TCK: at most 6 MHz.  TDO crosses the isolator twice before the firmware
// samples it, half a period after the falling edge of TCK (docs/usb_power.md,
// "JTAG clock").  Half a period at 6 MHz is 83 ns.
#define TCK_MAX_KHZ     6000
#define TCK_ER1_KHZ     6000

#endif
