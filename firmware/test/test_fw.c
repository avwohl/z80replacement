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

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../src/board.h"
#include "../src/djtag.h"
#include "../src/er1.h"
#include "../src/hal.h"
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

    printf("test_fw: %d checks, %d failures\n", checks, fails);
    printf("%s\n", fails ? "FAIL" : "PASS");
    return fails ? 1 : 0;
}
