// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// hal.h on the RP2354A: the JTAG pins are GPIOs, TCK is made by software.

#include "hal.h"
#include "board.h"
#include "hardware/clocks.h"
#include "hardware/gpio.h"
#include "hardware/sync.h"
#include "pico/time.h"

static uint32_t half_cycles;

void hal_jtag_init(void)
{
    const uint outs[] = {PIN_TCK, PIN_TMS, PIN_TDI};
    for (unsigned i = 0; i < sizeof(outs) / sizeof(outs[0]); i++) {
        gpio_init(outs[i]);
        gpio_put(outs[i], 0);
        gpio_set_dir(outs[i], GPIO_OUT);
    }
    gpio_init(PIN_TDO);
    gpio_set_dir(PIN_TDO, GPIO_IN);
    gpio_init(PIN_DONE);
    gpio_set_dir(PIN_DONE, GPIO_IN);
    hal_set_tck_khz(TCK_ER1_KHZ);
}

void hal_tck(bool v) { gpio_put(PIN_TCK, v); }
void hal_tms(bool v) { gpio_put(PIN_TMS, v); }
void hal_tdi(bool v) { gpio_put(PIN_TDI, v); }
bool hal_tdo(void)   { return gpio_get(PIN_TDO); }
bool hal_done(void)  { return gpio_get(PIN_DONE); }

void hal_core_reset(void)
{
    gpio_put(PIN_CORE_RESET, 0);
    busy_wait_us(CORE_RESET_PULSE_US);
    gpio_put(PIN_CORE_RESET, 1);
}

uint32_t hal_set_tck_khz(uint32_t khz)
{
    if (khz == 0)
        khz = 1;
    if (khz > TCK_MAX_KHZ)
        khz = TCK_MAX_KHZ;
    // about 4 cycles of each half period go to the GPIO writes and the loop
    uint32_t c = clock_get_hz(clk_sys) / (2000u * khz);
    half_cycles = c > 4 ? c - 4 : 1;
    return khz;
}

void hal_half_period(void)
{
    busy_wait_at_least_cycles(half_cycles);
}

uint64_t hal_time_us(void)
{
    return time_us_64();
}
