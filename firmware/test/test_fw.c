// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Host test of the firmware logic (tap.c, djtag.c, er1.c) on the model of
// hal_host.c.  make -C firmware/test
//
//   1. the IDCODE through tap.c
//   2. the debug port: 3000 random bytes through ER1 to the unit and back,
//      with rejects, in order and complete
//   3. power: no power gives a "no power" report and no scans; power again
//      gives a report and the scans start again
//   4. DirtyJTAG: the packets of openFPGALoader's dirtyJtag.cpp (version,
//      frequency, TMS moves, XFER with the last bit on TMS) read the IDCODE;
//      a command in two parts; no ER1 scan while DirtyJTAG is active, and
//      the debug port again after the idle time
//   5. DONE low: no ER1 scans until DONE is high
//   6. the pull-up of GPIO 13 (EFUSE_FLT_N)
//   7. the safe mode: the SW1 and USB trigger, the image check, the JTAG
//      sequence on the model (erase, load, DONE), the bad cases
//   8. TBYB: the buy decision
//   9. the last IDCODE probe (the TBYB self-test input), and its age
//  10. the decode of the partition location word

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../src/board.h"
#include "../src/djtag.h"
#include "../src/er1.h"
#include "../src/hal.h"
#include "../src/safe.h"
#include "../src/tbyb.h"
#include "../src/efuse.h"
#include "../src/tap.h"
#include "model.h"

static int fails, checks;
#define CHECK(cond, ...) do { checks++; if (!(cond)) { fails++; \
    printf("FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

// ------------------------------------------------------------ the debug port
static uint8_t h_out[8192];     // bytes the host sends
static size_t h_out_n, h_out_pos;
static uint8_t h_in[8192];      // bytes the host received
static size_t h_in_n;
static size_t room_limit = 256;
static int power_reports, power_last = -1;

static size_t io_peek(uint8_t *buf, size_t max)
{
    size_t n = h_out_n - h_out_pos;
    if (n > max)
        n = max;
    memcpy(buf, h_out + h_out_pos, n);
    return n;
}
static void io_consume(size_t n) { h_out_pos += n; }
static size_t io_room(void) { return room_limit; }
static void io_write(const uint8_t *buf, size_t n)
{
    for (size_t i = 0; i < n && h_in_n < sizeof(h_in); i++)
        h_in[h_in_n++] = buf[i];
}
static void io_power(bool on) { power_reports++; power_last = on; }

static const er1_io_t io = {io_peek, io_consume, io_room, io_write, io_power};

// The main loop of the firmware, without USB: 10 us of other work per pass.
static void run_us(uint64_t us)
{
    uint64_t end = hal_time_us() + us;
    while (hal_time_us() < end) {
        er1_task();
        model_advance_ns(10000);
    }
}

static void test_idcode(void)
{
    uint32_t id = tap_read_idcode();
    CHECK(id == MODEL_IDCODE, "IDCODE %08x", (unsigned)id);
}

static void test_echo(size_t n, const char *what)
{
    h_out_n = h_out_pos = h_in_n = 0;
    for (size_t i = 0; i < n; i++)
        h_out[h_out_n++] = (uint8_t)rand();
    uint64_t rej0 = model.rejects;
    uint64_t start = hal_time_us();
    while (h_in_n < n && hal_time_us() - start < 20000000)
        run_us(1000);
    CHECK(h_in_n == n, "%s: %zu of %zu bytes came back", what, h_in_n, n);
    size_t bad = 0;
    for (size_t i = 0; i < h_in_n; i++)
        if (h_in[i] != (h_out[i] ^ 0x5A))
            bad++;
    CHECK(bad == 0, "%s: %zu bytes wrong", what, bad);
    printf("  %s: %zu bytes, %llu rejects, %.1f ms\n", what, n,
           (unsigned long long)(model.rejects - rej0), (hal_time_us() - start) / 1000.0);
    if (model.take_ppm < 100000)
        CHECK(model.rejects > rej0, "%s: a slow unit and no rejects", what);
}

// ---------------------------------------------------- DirtyJTAG, host side
static uint8_t dj_rx[512];
static size_t dj_rx_n;

static void dj_out(const uint8_t *buf, size_t len)
{
    memcpy(dj_rx + dj_rx_n, buf, len);
    dj_rx_n += len;
}

// one bulk OUT transfer, then the reply (if any)
static size_t dj_xfer(const uint8_t *pkt, size_t n, uint8_t *reply)
{
    dj_rx_n = 0;
    CHECK(n <= 64, "packet of %zu bytes", n);
    size_t took = djtag_feed(pkt, n);
    CHECK(took == n, "djtag_feed took %zu of %zu", took, n);
    if (reply)
        memcpy(reply, dj_rx, dj_rx_n);
    return dj_rx_n;
}

enum { SIG_TCK = 2, SIG_TDI = 4, SIG_TDO = 8, SIG_TMS = 16 };
static uint8_t h_tms, h_tdi;

// dirtyJtag.cpp writeTMS
static void dj_tms(uint32_t bits, int len)
{
    uint8_t buf[64];
    size_t k = 0;
    const uint8_t mask = SIG_TCK | SIG_TMS | SIG_TDI;
    for (int i = 0; i < len; i++) {
        h_tms = ((bits >> i) & 1) ? SIG_TMS : 0;
        uint8_t val = h_tdi | h_tms;
        buf[k++] = 0x04; buf[k++] = mask; buf[k++] = val;
        buf[k++] = 0x04; buf[k++] = mask; buf[k++] = val | SIG_TCK;
        if (k + 9 >= sizeof(buf) || i == len - 1) {
            if (i == len - 1) { buf[k++] = 0x04; buf[k++] = mask; buf[k++] = val; }
            buf[k++] = 0x00;
            dj_xfer(buf, k, NULL);
            k = 0;
        }
    }
}

// dirtyJtag.cpp writeTDI, version 2, with rx and end = true; len <= 64
static uint64_t dj_tdi(uint64_t tx, int len)
{
    uint64_t rx = 0;
    int nbits = len - 1;
    uint8_t buf[64], reply[64];
    buf[0] = 0x03;
    buf[1] = (uint8_t)nbits;
    int nbytes = (nbits + 7) / 8;
    memset(buf + 2, 0, nbytes);
    for (int i = 0; i < nbits; i++)
        if ((tx >> i) & 1)
            buf[2 + (i >> 3)] |= 0x80 >> (i & 7);
    size_t r = dj_xfer(buf, 2 + nbytes, reply);
    CHECK((int)r >= nbytes, "XFER reply of %zu bytes", r);
    for (int i = 0; i < nbits; i++)
        if (reply[i >> 3] & (0x80 >> (i & 7)))
            rx |= (uint64_t)1 << i;
    // the last bit with TMS high: SETSIG, SETSIG with TCK, GETSIG
    h_tdi = ((tx >> (len - 1)) & 1) ? SIG_TDI : 0;
    h_tms = SIG_TMS;
    const uint8_t mask = SIG_TMS | SIG_TDI | SIG_TCK;
    uint8_t val = h_tms | h_tdi;
    uint8_t last[] = {0x04, mask, val, 0x04, mask, (uint8_t)(val | SIG_TCK), 0x05, 0x00};
    r = dj_xfer(last, sizeof(last), reply);
    CHECK(r == 1, "GETSIG reply of %zu bytes", r);
    if (reply[0] & SIG_TDO)
        rx |= (uint64_t)1 << (len - 1);
    uint8_t low[] = {0x04, mask, val, 0x00};
    dj_xfer(low, sizeof(low), NULL);
    return rx;
}

static void test_djtag(void)
{
    uint8_t reply[64];
    // getVersion
    uint8_t info[] = {0x01, 0x00};
    size_t r = dj_xfer(info, sizeof(info), reply);
    CHECK(r == 7 && memcmp(reply, "DJTAG2\n", 7) == 0, "INFO reply");
    // setClkFreq 6000 kHz
    uint8_t freq[] = {0x02, 6000 >> 8, 6000 & 0xFF, 0x00};
    dj_xfer(freq, sizeof(freq), NULL);

    uint64_t scans0 = model.er1_scans;
    // Test-Logic-Reset, Run-Test/Idle, then Select-DR, Capture-DR, Shift-DR
    dj_tms(0x1F, 5);
    dj_tms(0x0, 1);
    dj_tms(0x1, 3);             // TMS 1, 0, 0
    uint64_t id = dj_tdi(0, 32);
    CHECK(id == MODEL_IDCODE, "IDCODE through DirtyJTAG: %08llx", (unsigned long long)id);
    dj_tms(0x1, 2);             // Exit1 -> Update -> Run-Test/Idle
    // a command in two parts: XFER of 8 bits, header and data apart
    dj_rx_n = 0;
    uint8_t part1[] = {0x03, 8};
    uint8_t part2[] = {0xA5, 0x00};
    djtag_feed(part1, sizeof(part1));
    CHECK(dj_rx_n == 0, "a reply before the data of XFER");
    djtag_feed(part2, sizeof(part2));
    CHECK(dj_rx_n == 1, "no reply after the data of XFER");

    // no ER1 scan while DirtyJTAG is active, even with bytes to send
    h_out_n = h_out_pos = h_in_n = 0;
    h_out[h_out_n++] = 0x11;
    for (int i = 0; i < 40; i++) {
        er1_task();
        model_advance_ns(10000);    // 400 us in all, less than DJTAG_IDLE_US
    }
    CHECK(model.er1_scans == scans0, "%llu ER1 scans while DirtyJTAG is active",
          (unsigned long long)(model.er1_scans - scans0));
    CHECK(djtag_active(), "DirtyJTAG not active after 400 us");
    // after the idle time the debug port loads ER1 again and works
    run_us(DJTAG_IDLE_US + 600000);
    CHECK(!djtag_active(), "DirtyJTAG still active");
    CHECK(er1_ready(), "ER1 not loaded again after DirtyJTAG");
    test_echo(200, "echo after DirtyJTAG");
}

static void test_power(void)
{
    int reports = power_reports;
    model.powered = false;
    run_us(3000000);            // the idle check finds it
    CHECK(power_reports == reports + 1 && power_last == 0, "no 'no power' report");
    CHECK(!er1_ready(), "ER1 ready with no power");
    uint64_t scans = model.er1_scans;
    run_us(2000000);
    CHECK(model.er1_scans == scans, "ER1 scans with no power");
    model.powered = true;
    run_us(1000000);
    CHECK(power_last == 1, "no 'power' report");
    CHECK(er1_ready(), "ER1 not ready with power");
    test_echo(100, "echo after power");
}

static void test_done(void)
{
    model.done = false;
    run_us(1500000);
    CHECK(!er1_ready(), "ER1 ready while DONE is low");
    model.done = true;
    run_us(1000000);
    CHECK(er1_ready(), "ER1 not ready after DONE");
    test_echo(100, "echo after DONE");
}

static void test_core_reset(void)
{
    uint64_t n = model.core_resets;
    hal_core_reset();
    CHECK(model.core_resets == n + 1, "hal_core_reset did not pulse /CORE_RESET");
    test_echo(100, "echo after a /CORE_RESET pulse");
}

// ------------------------------------------------------- the pull-up of GPIO 13
static void test_board(void)
{
    CHECK(!model.flt_pullup, "pull-up on before hal_board_init");
    hal_board_init();
    CHECK(model.flt_pullup, "hal_board_init did not turn on the pull-up of GPIO 13");
    CHECK(PIN_EFUSE_FLT_N == 13 && PIN_EFUSE_EN == 12, "eFuse GPIO numbers");
    model.flt_pin_low = false;
    CHECK(!hal_efuse_fault(), "fault reported with the pin high");
    model.flt_pin_low = true;
    CHECK(hal_efuse_fault(), "no fault reported with the pin low");
    model.flt_pin_low = false;
}

// ------------------------------------------------------------------ the eFuse
static void test_efuse(void)
{
    uint64_t t = 1000000;
    model.flt_pin_low = false;
    model.efuse_en = true;      // as if a bad state: init must drive it low
    efuse_init();
    CHECK(!model.efuse_en, "eFuse: EN high after efuse_init");
    CHECK(efuse_status() == 0, "eFuse: status after init is %02x", efuse_status());
    CHECK(PIN_EFUSE_EN == 12 && EFUSE_REQ_SET != EFUSE_REQ_GET, "eFuse: constants");

    // no command, no enable: also with a fault on the pin
    model.flt_pin_low = true;
    CHECK(!efuse_task(t) && !efuse_task(t + 10 * EFUSE_FAULT_US) && !model.efuse_en,
          "eFuse: on without a command");
    CHECK(efuse_status() == EFUSE_ST_FAULT, "eFuse: off and fault, status %02x",
          efuse_status());
    model.flt_pin_low = false;

    // on
    uint32_t n = model.efuse_on_count;
    efuse_set(true);
    CHECK(model.efuse_en && model.efuse_on_count == n + 1 && efuse_status() == EFUSE_ST_ON,
          "eFuse: command on");

    // a short fault does not turn it off
    model.flt_pin_low = true;
    CHECK(!efuse_task(t), "eFuse: trip at the first sample");
    CHECK(!efuse_task(t + EFUSE_FAULT_US - 1) && model.efuse_en, "eFuse: trip 1 us early");
    model.flt_pin_low = false;
    CHECK(!efuse_task(t + EFUSE_FAULT_US + 5) && model.efuse_en && efuse_status() == EFUSE_ST_ON,
          "eFuse: glitch turned it off");
    // and the time starts again
    t += 10 * EFUSE_FAULT_US;
    model.flt_pin_low = true;
    CHECK(!efuse_task(t) && !efuse_task(t + EFUSE_FAULT_US - 1), "eFuse: time did not restart");

    // a fault for EFUSE_FAULT_US turns it off, once
    CHECK(efuse_task(t + EFUSE_FAULT_US), "eFuse: no trip after EFUSE_FAULT_US");
    CHECK(!model.efuse_en, "eFuse: EN still high after a trip");
    CHECK(efuse_status() == (EFUSE_ST_FAULT | EFUSE_ST_TRIPPED), "eFuse: tripped status %02x",
          efuse_status());
    CHECK(!efuse_task(t + 5 * EFUSE_FAULT_US), "eFuse: second trip report");
    model.flt_pin_low = false;
    CHECK(!efuse_task(t + 6 * EFUSE_FAULT_US) && !model.efuse_en &&
              efuse_status() == EFUSE_ST_TRIPPED,
          "eFuse: it turned itself on again after a trip");

    // a command clears the trip; off clears it too
    efuse_set(true);
    CHECK(model.efuse_en && efuse_status() == EFUSE_ST_ON, "eFuse: on after a trip");
    efuse_set(false);
    CHECK(!model.efuse_en && efuse_status() == 0, "eFuse: off command");
    efuse_set(true);
    model.flt_pin_low = true;
    efuse_task(t + 10 * EFUSE_FAULT_US);
    efuse_task(t + 11 * EFUSE_FAULT_US);
    CHECK(efuse_status() & EFUSE_ST_TRIPPED, "eFuse: second trip");
    efuse_set(false);
    CHECK(efuse_status() == EFUSE_ST_FAULT, "eFuse: off did not clear the trip");
    model.flt_pin_low = false;
    efuse_set(false);
}

// ------------------------------------------------------------- the safe mode
static void test_safe_trigger(void)
{
    safe_trig_t t;
    uint64_t now = 1000000;

    // SW1 pushed at the start: release first
    safe_trig_init(&t);
    CHECK(!safe_trig_update(&t, now, true, false), "start with SW1 down");
    CHECK(!safe_trig_update(&t, now + 2 * SAFE_HOLD_US, true, false),
          "SW1 held from the start gave a start");
    safe_trig_update(&t, now + 3 * SAFE_HOLD_US, false, false);

    // a push of exactly SAFE_HOLD_US
    now += 10000000;
    CHECK(!safe_trig_update(&t, now, true, false), "start of the push");
    CHECK(!safe_trig_update(&t, now + SAFE_HOLD_US - 1, true, false),
          "start 1 us early");
    CHECK(safe_trig_update(&t, now + SAFE_HOLD_US, true, false),
          "no start after SAFE_HOLD_US");
    // one push, one start
    CHECK(!safe_trig_update(&t, now + 3 * SAFE_HOLD_US, true, false),
          "second start with no release");
    // a release restarts the time
    now += 20000000;
    safe_trig_update(&t, now, false, false);
    safe_trig_update(&t, now + 10, true, false);
    safe_trig_update(&t, now + 4000000, true, false);
    safe_trig_update(&t, now + 4000010, false, false);     // release at 4 s
    safe_trig_update(&t, now + 4000020, true, false);      // push again
    CHECK(!safe_trig_update(&t, now + 4000020 + SAFE_HOLD_US - 1, true, false),
          "the time did not restart after a release");
    CHECK(safe_trig_update(&t, now + 4000020 + SAFE_HOLD_US, true, false),
          "no start after the second push");
    // the USB command starts at once, with SW1 up or down
    CHECK(safe_trig_update(&t, now, false, true), "no start for the USB command");
    CHECK(safe_trig_update(&t, now, true, true), "no start for the USB command (SW1 down)");
}

static uint8_t simg[SAFE_HDR_LEN + 20000];

static void put_le32(uint8_t *p, uint32_t v)
{
    for (int i = 0; i < 4; i++)
        p[i] = (uint8_t)(v >> (8 * i));
}

static size_t make_image(size_t n)
{
    uint32_t x = 7;
    for (size_t i = 0; i < n; i++) {
        x = x * 1664525u + 1013904223u;
        simg[SAFE_HDR_LEN + i] = (uint8_t)(x >> 24);
    }
    memcpy(simg, "Z80E", 4);
    put_le32(simg + 4, (uint32_t)n);
    put_le32(simg + 8, safe_crc32(simg + SAFE_HDR_LEN, n));
    return SAFE_HDR_LEN + n;
}

static int yields;
static void yield_cb(void) { yields++; }

static void test_safe_image(void)
{
    CHECK(safe_crc32((const uint8_t *)"123456789", 9) == 0xCBF43926u, "CRC-32 check value");
    size_t total = make_image(10000);
    const uint8_t *d;
    size_t len;
    CHECK(safe_image_check(simg, total, &d, &len) && len == 10000 &&
          d == simg + SAFE_HDR_LEN, "good image rejected");
    CHECK(safe_image_check(simg, total + 5000, &d, &len), "good image in a larger partition");
    CHECK(!safe_image_check(NULL, 100, &d, &len), "NULL image");
    CHECK(!safe_image_check(simg, 8, &d, &len), "short image");
    CHECK(!safe_image_check(simg, total - 1, &d, &len), "truncated image");
    simg[100] ^= 1;
    CHECK(!safe_image_check(simg, total, &d, &len), "bad CRC accepted");
    simg[100] ^= 1;
    simg[0] = 'X';
    CHECK(!safe_image_check(simg, total, &d, &len), "bad magic accepted");
    simg[0] = 'Z';
    put_le32(simg + 4, 0);
    CHECK(!safe_image_check(simg, total, &d, &len), "length 0 accepted");
}

static void test_safe_run(void)
{
    size_t total = make_image(10000);
    uint32_t crc = safe_crc32(simg + SAFE_HDR_LEN, 10000);

    // good image: erase, load, DONE, the bus outputs on again
    model_reset();
    model.accept_len = 10000;
    model.accept_crc = crc;
    yields = 0;
    uint64_t t0 = model_now_ns();
    safe_result_t r = safe_run(simg, total, yield_cb);
    CHECK(r == SAFE_OK, "safe_run result %d, not OK", r);
    CHECK(model.erases == 1, "erase count %u", (unsigned)model.erases);
    CHECK(model.load_bytes == 10000, "loaded %llu bytes", (unsigned long long)model.load_bytes);
    CHECK(model.load_crc == crc, "CRC of the loaded stream differs");
    CHECK(model.done && model.bus_on, "FPGA does not run after the load");
    CHECK(!model.isc_enabled, "ISC mode left on");
    CHECK(yields == 3, "yield called %d times, expected 3", yields);
    CHECK(model_now_ns() > t0, "no time passed");

    // the erase waits for the busy flag
    model_reset();
    model.accept_len = 10000;
    model.accept_crc = crc;
    model.erase_busy_polls = 50;
    CHECK(safe_run(simg, total, NULL) == SAFE_OK, "slow erase failed");

    // no power: nothing done
    model_reset();
    model.powered = false;
    CHECK(safe_run(simg, total, NULL) == SAFE_NO_POWER, "no power not reported");
    CHECK(model.erases == 0, "erase with no power");

    // bad image: the FPGA is not touched and runs as before
    model_reset();
    simg[SAFE_HDR_LEN + 5] ^= 0x10;
    uint64_t tck0 = model_now_ns();
    r = safe_run(simg, total, NULL);
    simg[SAFE_HDR_LEN + 5] ^= 0x10;
    CHECK(r == SAFE_BAD_IMAGE, "bad image result %d", r);
    CHECK(model.erases == 0 && model.done && model.bus_on && !model.isc_enabled,
          "FPGA touched by a bad image");
    CHECK(model.load_bytes == 0, "bytes loaded from a bad image");
    CHECK(model_now_ns() == tck0, "JTAG used for a bad image");

    // bad magic and bad length: the same
    model_reset();
    simg[0] = 'X';
    r = safe_run(simg, total, NULL);
    simg[0] = 'Z';
    CHECK(r == SAFE_BAD_IMAGE && model.erases == 0 && model.done && model.bus_on,
          "FPGA touched by an image with bad magic");
    model_reset();
    CHECK(safe_run(simg, SAFE_HDR_LEN + 100, NULL) == SAFE_BAD_IMAGE &&
          model.erases == 0 && model.done && model.bus_on,
          "FPGA touched by a truncated image");

    // no partition at all
    model_reset();
    CHECK(safe_run(NULL, 0, NULL) == SAFE_BAD_IMAGE, "NULL image result");
    CHECK(model.erases == 0 && model.done && model.bus_on,
          "FPGA touched with no image");

    // the FPGA does not start (the model wants another stream)
    model_reset();
    model.accept_len = 9999;
    model.accept_crc = crc;
    CHECK(safe_run(simg, total, NULL) == SAFE_LOAD_FAILED, "failed load not reported");
    CHECK(!model.done && !model.bus_on, "FPGA runs after a failed load");

    // the debug port works again after the safe mode
    model_reset();
    model.accept_len = 10000;
    model.accept_crc = crc;
    er1_init(&io);
    CHECK(safe_run(simg, total, NULL) == SAFE_OK, "safe run before echo");
    er1_init(&io);
    run_us(3000);
    CHECK(er1_ready(), "ER1 not ready after the safe mode");
    test_echo(100, "echo after the safe mode");
}

// ----------------------------------------------------------------------- TBYB
static void test_tbyb(void)
{
    tbyb_t t;
    uint64_t now = 500000;

    tbyb_init(&t);
    // USB only: no buy
    for (int i = 0; i < 30; i++, now += 100000)
        CHECK(tbyb_update(&t, now, true, false) == TBYB_WAIT, "buy with no IDCODE");
    // IDCODE only: no buy
    for (int i = 0; i < 30; i++, now += 100000)
        CHECK(tbyb_update(&t, now, false, true) == TBYB_WAIT, "buy with no USB");
    // both: buy after TBYB_HOLD_US
    CHECK(tbyb_update(&t, now, true, true) == TBYB_WAIT, "buy at once");
    CHECK(tbyb_update(&t, now + TBYB_HOLD_US - 1, true, true) == TBYB_WAIT,
          "buy 1 us early");
    // a loss in between restarts the time
    CHECK(tbyb_update(&t, now + TBYB_HOLD_US, true, false) == TBYB_WAIT, "loss ignored");
    CHECK(tbyb_update(&t, now + TBYB_HOLD_US + 10, true, true) == TBYB_WAIT, "restart");
    now += TBYB_HOLD_US + 10;
    CHECK(tbyb_update(&t, now + TBYB_HOLD_US - 1, true, true) == TBYB_WAIT,
          "time did not restart");
    CHECK(tbyb_update(&t, now + TBYB_HOLD_US, true, true) == TBYB_BUY, "no buy");
    tbyb_result(&t, 0);
    CHECK(tbyb_update(&t, now + 10 * TBYB_HOLD_US, true, true) == TBYB_DONE, "not done");
    CHECK(tbyb_update(&t, now + 11 * TBYB_HOLD_US, false, false) == TBYB_DONE,
          "done state lost");

    // a failing explicit_buy: TBYB_MAX_TRIES tries, then wait for the reset
    tbyb_init(&t);
    now = 0;
    int buys = 0;
    for (int i = 0; i < 100; i++, now += TBYB_HOLD_US / 2) {
        if (tbyb_update(&t, now, true, true) == TBYB_BUY) {
            buys++;
            tbyb_result(&t, -1);
        }
    }
    CHECK(buys == TBYB_MAX_TRIES, "%d buy tries, expected %d", buys, TBYB_MAX_TRIES);
    CHECK(tbyb_update(&t, now, true, true) == TBYB_FAILED, "no FAILED state");

    // hal_explicit_buy goes to the ROM call
    model.buys = 0;
    model.buy_rc = 0;
    CHECK(hal_explicit_buy() == 0 && model.buys == 1, "hal_explicit_buy");
}

static void test_idcode_ok(void)
{
    model_reset();
    er1_init(&io);
    CHECK(!er1_idcode_ok(), "IDCODE ok before the first probe");
    run_us(3000);
    CHECK(er1_idcode_ok(), "IDCODE not ok with power");
    model.powered = false;
    run_us(3000000);
    CHECK(!er1_idcode_ok(), "IDCODE ok with no power");
    model.powered = true;
    run_us(3000000);
    CHECK(er1_idcode_ok(), "IDCODE not ok after power returns");
}

// The location word of a partition from the boot ROM (boot/picobin.h):
// FIRST_SECTOR bits 0 to 12, LAST_SECTOR bits 13 to 25, permissions 26 to 31.
static void test_part_decode(void)
{
    uint32_t first, n;
    CHECK(safe_part_decode(0x00000000u, &first, &n) && first == 0 && n == 1,
          "location 0");
    // first 0x123, last 0x1a5, permissions bits set
    uint32_t w = 0x123u | (0x1a5u << 13) | (0x3fu << 26);
    CHECK(safe_part_decode(w, &first, &n) && first == 0x123 && n == 0x1a5 - 0x123 + 1,
          "location %08x: first %x count %x", (unsigned)w, (unsigned)first, (unsigned)n);
    // a 1 MB partition at 4 MB: sectors 1024 to 1279
    w = 1024u | (1279u << 13);
    CHECK(safe_part_decode(w, &first, &n) && first == 1024 && n == 256,
          "1 MB partition: first %u count %u", (unsigned)first, (unsigned)n);
    // the largest values
    w = 0x1fffu | (0x1fffu << 13);
    CHECK(safe_part_decode(w, &first, &n) && first == 0x1fff && n == 1, "largest sectors");
    // last before first
    w = 10u | (9u << 13);
    CHECK(!safe_part_decode(w, &first, &n), "last before first accepted");
    // the old wrong decode (16-bit halves) would give other numbers here
    w = 5u | (6u << 13);
    CHECK(safe_part_decode(w, &first, &n) && first == 5 && n == 2, "5..6");
}

// The buy decision reads a fresh IDCODE.
static void test_idcode_fresh(void)
{
    // data streams without a gap and the power goes away: the old value of
    // id_ok must not stay
    model_reset();
    er1_init(&io);
    run_us(3000);
    CHECK(er1_idcode_ok(), "IDCODE not ok at the start");
    model.powered = false;
    uint64_t end = hal_time_us() + 3000000;
    while (hal_time_us() < end) {
        if (h_out_pos == h_out_n)
            h_out_pos = h_out_n = 0;
        while (h_out_n + 32 <= sizeof(h_out))
            h_out[h_out_n++] = 0x11;
        er1_task();
        model_advance_ns(10000);
    }
    CHECK(er1_idcode_ok() == false, "stale IDCODE ok while data streams");
    h_out_n = h_out_pos = h_in_n = 0;

    // the same, and the buy decision: no buy
    model_reset();
    er1_init(&io);
    run_us(3000);
    tbyb_t t;
    tbyb_init(&t);
    uint64_t now = hal_time_us();
    CHECK(tbyb_update(&t, now, true, er1_idcode_ok()) == TBYB_WAIT, "first");
    model.powered = false;
    end = now + 3 * TBYB_HOLD_US;
    int buys = 0;
    while (hal_time_us() < end) {
        if (h_out_pos == h_out_n)
            h_out_pos = h_out_n = 0;
        while (h_out_n + 32 <= sizeof(h_out))
            h_out[h_out_n++] = 0x11;
        er1_task();
        model_advance_ns(10000);
        if (tbyb_update(&t, hal_time_us(), true, er1_idcode_ok()) == TBYB_BUY)
            buys++;
    }
    CHECK(buys == 0, "%d buys with no IDCODE while data streams", buys);
    h_out_n = h_out_pos = h_in_n = 0;

    // DirtyJTAG has the pins: no IDCODE ok
    model_reset();
    er1_init(&io);
    run_us(3000);
    CHECK(er1_idcode_ok(), "IDCODE not ok before DirtyJTAG");
    dj_tms(0x1F, 5);
    CHECK(djtag_active(), "DirtyJTAG not active");
    CHECK(!er1_idcode_ok(), "IDCODE ok while DirtyJTAG is active");
    run_us(DJTAG_IDLE_US + 600000);
    CHECK(er1_idcode_ok(), "IDCODE not ok after DirtyJTAG");
}

int main(void)
{
    srand(12345);
    model_reset();
    hal_set_tck_khz(TCK_ER1_KHZ);
    djtag_init(dj_out, NULL);
    er1_init(&io);

    test_idcode();
    run_us(1000);
    CHECK(er1_ready(), "ER1 not ready after the start");
    CHECK(power_last == 1, "no power report at the start");
    test_echo(3000, "echo");
    model.take_ppm = 20000;     // a slow unit: many rejects
    test_echo(500, "echo, slow unit");
    model.take_ppm = 300000;
    room_limit = 3;             // little room to the host: small batches
    test_echo(300, "echo, little room");
    room_limit = 256;
    test_power();
    test_done();
    test_djtag();
    test_core_reset();
    test_board();
    test_efuse();
    test_safe_trigger();
    test_safe_image();
    test_safe_run();
    test_tbyb();
    test_idcode_ok();
    test_part_decode();
    test_idcode_fresh();

    printf("test_fw: %d checks, %d failures\n", checks, fails);
    printf("%s\n", fails ? "FAIL" : "PASS");
    return fails ? 1 : 0;
}
