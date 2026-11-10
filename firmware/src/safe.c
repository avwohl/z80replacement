// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl

#include "safe.h"
#include "board.h"
#include "hal.h"
#include "tap.h"

// ---------------------------------------------------------------- trigger
void safe_trig_init(safe_trig_t *t)
{
    t->must_release = true;
    t->pressing = false;
    t->t0 = 0;
}

bool safe_trig_update(safe_trig_t *t, uint64_t now_us, bool sw1_down,
                      bool usb_request)
{
    if (usb_request)
        return true;
    if (!sw1_down) {
        t->must_release = false;
        t->pressing = false;
        return false;
    }
    if (t->must_release)
        return false;
    if (!t->pressing) {
        t->pressing = true;
        t->t0 = now_us;
        return false;
    }
    if (now_us - t->t0 >= SAFE_HOLD_US) {
        t->must_release = true;     // one push, one start
        t->pressing = false;
        return true;
    }
    return false;
}

// ------------------------------------------------------------------ image
uint32_t safe_crc32(const uint8_t *p, size_t n)
{
    uint32_t c = 0xFFFFFFFFu;
    for (size_t i = 0; i < n; i++) {
        c ^= p[i];
        for (int b = 0; b < 8; b++)
            c = (c >> 1) ^ (0xEDB88320u & (0u - (c & 1u)));
    }
    return ~c;
}

static uint32_t le32(const uint8_t *p)
{
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 |
           (uint32_t)p[3] << 24;
}

bool safe_image_check(const uint8_t *img, size_t max, const uint8_t **data,
                      size_t *len)
{
    if (!img || max < SAFE_HDR_LEN)
        return false;
    if (img[0] != 'Z' || img[1] != '8' || img[2] != '0' || img[3] != 'E')
        return false;
    uint32_t n = le32(img + 4);
    if (n == 0 || n > max - SAFE_HDR_LEN)
        return false;
    if (safe_crc32(img + SAFE_HDR_LEN, n) != le32(img + 8))
        return false;
    *data = img + SAFE_HDR_LEN;
    *len = n;
    return true;
}

// ------------------------------------------------------------------ run
// The instructions of the ECP5 (Lattice FPGA-TN-02039 and the sequence of
// openFPGALoader for the SRAM).  The test on a board is to do.
#define ECP5_ISC_ENABLE         0xC6
#define ECP5_ISC_DISABLE        0x26
#define ECP5_ISC_ERASE          0x0E
#define ECP5_LSC_INIT_ADDRESS   0x46
#define ECP5_LSC_BITSTREAM_BURST 0x7A
#define ECP5_LSC_CHECK_BUSY     0xF0

#define ERASE_TIMEOUT_MS   2000
#define DONE_TIMEOUT_MS    1000

static bool idcode_valid(uint32_t id)
{
    return id != 0 && id != 0xFFFFFFFFu && (id & 1);
}

static void ir(uint8_t i)
{
    tap_ir_scan(i, ECP5_IR_LEN, NULL);
}

static void ir_dr8(uint8_t i, uint8_t operand)
{
    ir(i);
    tap_dr_scan(operand, 8, NULL);
}

static bool wait_not_busy(void)
{
    for (int ms = 0; ms < ERASE_TIMEOUT_MS; ms++) {
        uint64_t busy = 1;
        ir(ECP5_LSC_CHECK_BUSY);
        tap_dr_scan(0, 1, &busy);
        if (!busy)
            return true;
        hal_delay_us(1000);
    }
    return false;
}

bool safe_part_decode(uint32_t info, uint32_t *first_sector, uint32_t *nsectors)
{
    uint32_t first = info & SAFE_LOC_SECTOR_MASK;
    uint32_t last = (info >> SAFE_LOC_LAST_LSB) & SAFE_LOC_SECTOR_MASK;
    if (last < first)
        return false;
    *first_sector = first;
    *nsectors = last - first + 1;
    return true;
}

safe_result_t safe_run(const uint8_t *image, size_t max, void (*yield)(void))
{
    hal_tck(false);
    hal_set_tck_khz(TCK_ER1_KHZ);

    // 1. Check the image first.  A bad or absent image leaves the FPGA as it
    //    was: the FPGA still runs, and the JTAG pins are not used.
    const uint8_t *data;
    size_t len;
    if (!safe_image_check(image, max, &data, &len))
        return SAFE_BAD_IMAGE;

    if (!idcode_valid(tap_read_idcode()))
        return SAFE_NO_POWER;

    // 2. Erase the configuration of the FPGA: the bus outputs go off at once
    //    (the 10 kOhm pull-ups hold the translators off, bus_interface.md).
    ir_dr8(ECP5_ISC_ENABLE, 0x00);
    ir_dr8(ECP5_ISC_ERASE, 0x01);
    if (!wait_not_busy()) {
        ir(ECP5_ISC_DISABLE);
        return SAFE_LOAD_FAILED;
    }

    // 3. Load the bitstream into the SRAM.
    ir_dr8(ECP5_LSC_INIT_ADDRESS, 0x01);
    ir(ECP5_LSC_BITSTREAM_BURST);
    size_t pos = 0;
    while (pos < len) {
        size_t chunk = len - pos;
        if (chunk > 4096)
            chunk = 4096;
        tap_dr_stream(data + pos, (uint32_t)chunk, pos == 0, pos + chunk == len);
        pos += chunk;
        if (yield)
            yield();
    }
    ir(ECP5_ISC_DISABLE);

    // 4. DONE goes high when the FPGA starts.
    for (int ms = 0; ms < DONE_TIMEOUT_MS; ms++) {
        if (hal_done())
            return SAFE_OK;
        hal_delay_us(1000);
    }
    return SAFE_LOAD_FAILED;
}

const char *safe_result_text(safe_result_t r)
{
    switch (r) {
    case SAFE_OK:           return "the emergency bitstream operates";
    case SAFE_NO_POWER:     return "the FPGA side has no power, nothing done";
    case SAFE_BAD_IMAGE:    return "no valid emergency bitstream; the FPGA is not changed";
    case SAFE_LOAD_FAILED:  return "the load failed; the FPGA is empty";
    }
    return "?";
}
