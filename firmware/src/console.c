// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl

#include <string.h>
#include "console.h"
#include "board.h"
#include "hardware/gpio.h"
#include "hardware/uart.h"
#include "tusb.h"

#define CDC_CONSOLE 0

void console_init(void)
{
    uart_init(CONSOLE_UART, CONSOLE_BAUD);
    // UART_FUNCSEL_NUM gives GPIO_FUNC_UART_AUX for GPIO 11 (bit 1 set):
    // UART1 RX on a pin whose UART function is RTS
    gpio_set_function(PIN_UART_TX, UART_FUNCSEL_NUM(CONSOLE_UART, PIN_UART_TX));
    gpio_set_function(PIN_UART_RX, UART_FUNCSEL_NUM(CONSOLE_UART, PIN_UART_RX));
    uart_set_fifo_enabled(CONSOLE_UART, true);
}

void console_task(void)
{
    // host to FPGA: as many bytes as the UART FIFO takes
    while (tud_cdc_n_available(CDC_CONSOLE) && uart_is_writable(CONSOLE_UART)) {
        uint8_t c;
        if (tud_cdc_n_read(CDC_CONSOLE, &c, 1) != 1)
            break;
        uart_putc_raw(CONSOLE_UART, (char)c);
    }

    // FPGA to host.  With no room in the CDC buffer the bytes wait in the
    // UART FIFO (32 bytes), and then the UART drops them, as a serial line
    // with no flow control does.
    uint8_t buf[64];
    uint32_t n = 0;
    uint32_t room = tud_cdc_n_write_available(CDC_CONSOLE);
    while (n < sizeof(buf) && n < room && uart_is_readable(CONSOLE_UART))
        buf[n++] = (uint8_t)uart_getc(CONSOLE_UART);
    if (n) {
        tud_cdc_n_write(CDC_CONSOLE, buf, n);
        tud_cdc_n_write_flush(CDC_CONSOLE);
    }
}

void console_message(const char *s)
{
    if (!tud_cdc_n_connected(CDC_CONSOLE))
        return;
    tud_cdc_n_write(CDC_CONSOLE, s, (uint32_t)strlen(s));
    tud_cdc_n_write_flush(CDC_CONSOLE);
}

// The link to the console ACIA of the FPGA (gateware/bus/z80r_acia.sv) runs at
// a fixed CONSOLE_BAUD, 8N1, on the 25 MHz clock of the FPGA.  The baud rate
// that the terminal program sets has no effect, so this firmware does not
// implement tud_cdc_line_coding_cb.
