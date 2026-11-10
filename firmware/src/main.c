// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The RP2354A firmware of the module (docs/firmware.md): one USB device with
// a DirtyJTAG adapter for openFPGALoader, the console port and the debug
// port.  One loop, no interrupts of its own: TinyUSB, then DirtyJTAG, then
// the console, then the debug port.

#include <string.h>
#include "board.h"
#include "console.h"
#include "djtag.h"
#include "er1.h"
#include "hal.h"
#include "hardware/gpio.h"
#include "pico/bootrom.h"
#include "pico/stdlib.h"
#include "tusb.h"

#define CDC_DEBUG 1

// ---------------------------------------------------------------- DirtyJTAG
static void djtag_out(const uint8_t *buf, size_t len)
{
    tud_vendor_write(buf, (uint32_t)len);
    tud_vendor_write_flush();
}

static void djtag_boot(void)
{
    reset_usb_boot(0, 0);
}

static void djtag_task(void)
{
    uint8_t tmp[64];
    while (tud_vendor_available() && djtag_room()) {
        size_t want = djtag_room() < sizeof(tmp) ? djtag_room() : sizeof(tmp);
        uint32_t n = tud_vendor_read(tmp, (uint32_t)want);
        if (n == 0)
            break;
        djtag_feed(tmp, n);
    }
}

// --------------------------------------------------------------- debug port
// The bytes from the host wait here until the unit takes them: the scan of a
// byte can be rejected, and then the byte is sent again.
static uint8_t dbg_in[256];
static size_t dbg_n;

static size_t dbg_peek(uint8_t *buf, size_t max)
{
    if (dbg_n < sizeof(dbg_in)) {
        uint32_t n = tud_cdc_n_read(CDC_DEBUG, dbg_in + dbg_n,
                                    (uint32_t)(sizeof(dbg_in) - dbg_n));
        dbg_n += n;
    }
    size_t n = dbg_n < max ? dbg_n : max;
    memcpy(buf, dbg_in, n);
    return n;
}

static void dbg_consume(size_t n)
{
    memmove(dbg_in, dbg_in + n, dbg_n - n);
    dbg_n -= n;
}

static size_t dbg_room(void)
{
    return tud_cdc_n_write_available(CDC_DEBUG);
}

static void dbg_write(const uint8_t *buf, size_t n)
{
    tud_cdc_n_write(CDC_DEBUG, buf, (uint32_t)n);
    tud_cdc_n_write_flush(CDC_DEBUG);
}

static bool had_power = true;

static void dbg_power(bool on)
{
    if (!on)
        console_message("\r\n[z80replacement: the FPGA does not answer; "
                        "the Z80 side has no power]\r\n");
    else if (!had_power)
        console_message("\r\n[z80replacement: the Z80 side has power]\r\n");
    had_power = on;
}

static const er1_io_t dbg_io = {
    .host_peek = dbg_peek,
    .host_consume = dbg_consume,
    .unit_room = dbg_room,
    .unit_write = dbg_write,
    .power = dbg_power,
};

// ---------------------------------------------------------------- recovery
// A break on the debug port (pyserial send_break, the CDC request
// SEND_BREAK) pulses /CORE_RESET (docs/z80_control.md, "Recovery").  Z80 code
// can turn the debug unit off; the pulse loads the settings of the flash
// again and gives the unit back.  The break does not touch the host bus
// /RESET, and the gateware sees the pulse only while the bus clock runs.
void tud_cdc_send_break_cb(uint8_t itf, uint16_t duration_ms)
{
    if (itf == CDC_DEBUG && duration_ms != 0)
        hal_core_reset();
}

// --------------------------------------------------------------------- main
int main(void)
{
    // /CORE_RESET high: the CPU core runs.  The loader will use it.
    gpio_init(PIN_CORE_RESET);
    gpio_put(PIN_CORE_RESET, 1);
    gpio_set_dir(PIN_CORE_RESET, GPIO_OUT);

    hal_jtag_init();
    console_init();
    djtag_init(djtag_out, djtag_boot);
    er1_init(&dbg_io);
    tud_init(0);

    for (;;) {
        tud_task();
        djtag_task();
        console_task();
        er1_task();
    }
}
