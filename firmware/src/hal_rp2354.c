// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// hal.h on the RP2354A: the JTAG pins are GPIOs, TCK is made by software.

#include "hal.h"
#include "board.h"
#include "safe.h"
#include "hardware/clocks.h"
#include "hardware/gpio.h"
#include "hardware/sync.h"
#include "hardware/structs/ioqspi.h"
#include "hardware/structs/sio.h"
#include "hardware/regs/addressmap.h"
#include "pico/bootrom.h"
#include "pico/time.h"
#include "boot/picobin.h"

static uint32_t half_cycles;

// safe_part_decode() must use the layout of the SDK.
_Static_assert(SAFE_LOC_SECTOR_MASK == PICOBIN_PARTITION_LOCATION_FIRST_SECTOR_BITS &&
               SAFE_LOC_LAST_LSB == PICOBIN_PARTITION_LOCATION_LAST_SECTOR_LSB &&
               (SAFE_LOC_SECTOR_MASK << SAFE_LOC_LAST_LSB) ==
                   PICOBIN_PARTITION_LOCATION_LAST_SECTOR_BITS,
               "partition location layout differs from boot/picobin.h");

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

void hal_board_init(void)
{
    // EFUSE_FLT_N is open-drain and the board has no pull-up for it.
    gpio_init(PIN_EFUSE_FLT_N);
    gpio_set_dir(PIN_EFUSE_FLT_N, GPIO_IN);
    gpio_pull_up(PIN_EFUSE_FLT_N);
}

void hal_efuse_enable(bool on)
{
    // After a reset GPIO 12 is an input and the 100 kOhm pull-down of the
    // board holds EN low.  The pad drives the pin only after the first call.
    gpio_init(PIN_EFUSE_EN);
    gpio_put(PIN_EFUSE_EN, on);
    gpio_set_dir(PIN_EFUSE_EN, GPIO_OUT);
}

bool hal_efuse_fault(void)
{
    return !gpio_get(PIN_EFUSE_FLT_N);
}

// SW1 pulls QSPI_SS to ground through 1 kOhm.  The pin is the chip select of
// the flash, so the code overrides the output enable for a short time, in RAM
// with the interrupts off (the method of pico-examples picoboard/button).
bool __no_inline_not_in_flash_func(hal_sw1_down)(void)
{
    const uint cs = 1;
    uint32_t flags = save_and_disable_interrupts();
    hw_write_masked(&ioqspi_hw->io[cs].ctrl,
                    GPIO_OVERRIDE_LOW << IO_QSPI_GPIO_QSPI_SS_CTRL_OEOVER_LSB,
                    IO_QSPI_GPIO_QSPI_SS_CTRL_OEOVER_BITS);
    for (volatile int i = 0; i < 1000; ++i)
        ;
    bool down = !(sio_hw->gpio_hi_in & SIO_GPIO_HI_IN_QSPI_CSN_BITS);
    hw_write_masked(&ioqspi_hw->io[cs].ctrl,
                    GPIO_OVERRIDE_NORMAL << IO_QSPI_GPIO_QSPI_SS_CTRL_OEOVER_LSB,
                    IO_QSPI_GPIO_QSPI_SS_CTRL_OEOVER_BITS);
    restore_interrupts(flags);
    return down;
}

void hal_delay_us(uint32_t us)
{
    busy_wait_us(us);
}

bool hal_safe_image(const uint8_t **p, uint32_t *max)
{
    uint32_t info[8];
    int n = rom_get_partition_table_info(
        info, 8,
        PT_INFO_PARTITION_LOCATION_AND_FLAGS | PT_INFO_SINGLE_PARTITION |
            ((uint32_t)SAFE_PART_ID << 24));
    if (n < 3)
        return false;
    // info[0] = the flags that the ROM supplied, info[1] = the location word
    // (first and last sector, 4 kB each), info[2] = the flags of the partition
    uint32_t first, count;
    if (!safe_part_decode(info[1], &first, &count))
        return false;
    *p = (const uint8_t *)(XIP_BASE + first * 4096u);
    *max = count * 4096u;
    return true;
}

int hal_explicit_buy(void)
{
    static uint8_t scratch[4096] __attribute__((aligned(4)));
    return rom_explicit_buy(scratch, sizeof(scratch));
}

uint64_t hal_time_us(void)
{
    return time_us_64();
}
