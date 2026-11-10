// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The GPIO numbers of the RP2354A.  docs/board_pins.md is the pin list for
// the schematic: the package pin of each GPIO, the isolator channel and the
// ECP5 ball.  A change here is a change there too.
//
// GPIO 0 to 3 face the Si8641 (U3) and GPIO 8 to 11 face the Si8642 (U4) in
// hardware/placement_study, in the order of the isolator channels, so that
// no trace crosses another.  The forward channels of the Si8642 are A1 and
// A2, so the console UART is UART1 with TX on GPIO 8 (UART function) and RX
// on GPIO 11 (UART_AUX function of the RP2350).

#ifndef Z80R_BOARD_H
#define Z80R_BOARD_H

#define PIN_TCK         0   // Si8641 A1 (forward)
#define PIN_TMS         1   // Si8641 A2 (forward)
#define PIN_TDI         2   // Si8641 A3 (forward)
#define PIN_TDO         3   // Si8641 A4 (reverse)
#define PIN_UART_TX     8   // console input, to the FPGA: Si8642 A1 (forward)
#define PIN_CORE_RESET  9   // /CORE_RESET: Si8642 A2 (forward), low holds the CPU core
// The /CORE_RESET pulse of hal_core_reset(): at the slowest bus clock of the
// module (2 MHz) it is 200 clocks.  It does not drive the bus /RESET.
#define CORE_RESET_PULSE_US 100
#define PIN_DONE        10  // DONE of the ECP5: Si8642 A3 (reverse), high = configured
#define PIN_UART_RX     11  // console output, from the FPGA: Si8642 A4 (reverse)
#define PIN_EFUSE_EN    12  // EN of the eFuse U22 (100 kOhm pull-down on the board)
#define PIN_EFUSE_FLT_N 13  // open-drain fault output of U22; NO external pull-up
                            // (docs/board_pins.md): hal_board_init() turns on the
                            // pull-up of the GPIO

// The safe mode (docs/recovery.md, level 3): SW1 pushed for SAFE_HOLD_US.
#define SAFE_HOLD_US    5000000
#define SAFE_PART_ID    3   // partition with the emergency bitstream (partition_table.json)

// The console ACIA in the FPGA (docs/console.md).  The link is always
// CONSOLE_BAUD, 8N1: the FPGA side (gateware/bus/z80r_acia.sv, BAUD) must
// have the same value.
#define CONSOLE_UART        uart1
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
