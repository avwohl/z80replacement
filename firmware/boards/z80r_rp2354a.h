// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The RP2354A of the module (docs/usb_power.md): an RP2350A with 2 MB of
// flash in the package, and a 12 MHz oscillator on XIN.  The pico-sdk reads
// this file when PICO_BOARD is z80r_rp2354a (CMakeLists.txt).
//
// The GPIO numbers of the module's signals are in src/board.h.

#ifndef _BOARDS_Z80R_RP2354A_H
#define _BOARDS_Z80R_RP2354A_H

// pico_cmake_set PICO_PLATFORM=rp2350-arm-s

#define PICO_RP2350A 1

// The flash is inside the package, on the QSPI pins, as on the Pico 2.
#define PICO_BOOT_STAGE2_CHOOSE_W25Q080 1
#ifndef PICO_FLASH_SPI_CLKDIV
#define PICO_FLASH_SPI_CLKDIV 2
#endif
// pico_cmake_set_default PICO_FLASH_SIZE_BYTES = (2 * 1024 * 1024)
#ifndef PICO_FLASH_SIZE_BYTES
#define PICO_FLASH_SIZE_BYTES (2 * 1024 * 1024)
#endif

// The 12 MHz oscillator: no crystal start-up delay is needed, but keep the
// default of the SDK.
#ifndef PICO_XOSC_STARTUP_DELAY_MULTIPLIER
#define PICO_XOSC_STARTUP_DELAY_MULTIPLIER 1
#endif

// The console UART is not stdio: stdio goes nowhere.  These are the console
// pins of src/board.h, for picotool's pin list.
#define PICO_DEFAULT_UART 1
#define PICO_DEFAULT_UART_TX_PIN 8
#define PICO_DEFAULT_UART_RX_PIN 11

#ifndef PICO_RP2350_A2_SUPPORTED
#define PICO_RP2350_A2_SUPPORTED 1
#endif

#endif
