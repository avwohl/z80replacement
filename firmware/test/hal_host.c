// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// hal.h on a model of the ECP5 TAP (model.h).  The TAP changes state on the
// rising edge of TCK and changes TDO on the falling edge, as IEEE 1149.1
// says.  The ER1 register follows the capture and update rules of z80fpga's
// dbg_jtag_link.sv.

#include "../src/board.h"
#include "../src/hal.h"
#include "model.h"

model_t model;

enum {
    TLR, RTI, SEL_DR, CAP_DR, SH_DR, EX1_DR, PA_DR, EX2_DR, UPD_DR,
    SEL_IR, CAP_IR, SH_IR, EX1_IR, PA_IR, EX2_IR, UPD_IR
};

static const uint8_t next_state[16][2] = {
    [TLR] = {RTI, TLR},       [RTI] = {RTI, SEL_DR},
    [SEL_DR] = {CAP_DR, SEL_IR}, [CAP_DR] = {SH_DR, EX1_DR},
    [SH_DR] = {SH_DR, EX1_DR}, [EX1_DR] = {PA_DR, UPD_DR},
    [PA_DR] = {PA_DR, EX2_DR}, [EX2_DR] = {SH_DR, UPD_DR},
    [UPD_DR] = {RTI, SEL_DR},  [SEL_IR] = {CAP_IR, TLR},
    [CAP_IR] = {SH_IR, EX1_IR}, [SH_IR] = {SH_IR, EX1_IR},
    [EX1_IR] = {PA_IR, UPD_IR}, [PA_IR] = {PA_IR, EX2_IR},
    [EX2_IR] = {SH_IR, UPD_IR}, [UPD_IR] = {RTI, SEL_DR},
};

#define IR_IDCODE 0xE0
#define IR_ISC_ENABLE  0xC6
#define IR_ISC_DISABLE 0x26
#define IR_ISC_ERASE   0x0E
#define IR_INIT_ADDR   0x46
#define IR_BURST       0x7A
#define IR_CHECK_BUSY  0xF0

static int busy_left;
static bool inited;
static uint32_t crc_run;
static uint8_t burst_byte;
static int burst_bits;

static uint32_t crc_update(uint32_t c, uint8_t b)
{
    c ^= b;
    for (int i = 0; i < 8; i++)
        c = (c >> 1) ^ (0xEDB88320u & (0u - (c & 1u)));
    return c;
}

static int state;
static uint8_t ir, ir_sr;
static uint64_t dr_sr;
static int dr_len;
static bool pin_tck, pin_tms, pin_tdi, tdo_reg;
static uint64_t now_ns, half_ns = 83;

// the link
static bool host_full, sticky, rj_cap, fv_cap;
static uint8_t host_byte;
static bool fpga_full;
static uint8_t fpga_byte;
// the unit's replies that wait for the FPGA mailbox
static uint8_t outq[4096];
static int outq_n;

void model_reset(void)
{
    model.powered = true;
    model.done = true;
    model.take_ppm = 300000;
    model.er1_scans = model.rejects = model.tap_resets = 0;
    model.core_resets = 0;
    model.flt_pullup = model.flt_pin_low = model.sw1_down = false;
    model.bus_on = true;
    model.isc_enabled = false;
    model.erases = 0;
    model.erase_busy_polls = 3;
    model.load_bytes = 0;
    model.load_crc = 0;
    model.accept_len = 0;
    model.accept_crc = 0;
    model.buys = 0;
    model.buy_rc = 0;
    busy_left = 0;
    inited = false;
    state = TLR;
    ir = IR_IDCODE;
    host_full = sticky = rj_cap = fv_cap = fpga_full = false;
    outq_n = 0;
    pin_tck = pin_tms = pin_tdi = tdo_reg = false;
}

uint64_t model_now_ns(void) { return now_ns; }

// a generator of the model's own: RAND_MAX is only 32767 on Windows
static uint32_t lcg = 1;
static uint32_t ppm_draw(void)
{
    lcg = lcg * 1664525u + 1013904223u;
    return (lcg >> 8) % 1000000u;
}

static void unit_step(void)
{
    if (host_full && ppm_draw() < model.take_ppm) {
        host_full = false;
        if (outq_n < (int)sizeof(outq))
            outq[outq_n++] = host_byte ^ 0x5A;
    }
    if (!fpga_full && outq_n > 0) {
        fpga_byte = outq[0];
        for (int i = 1; i < outq_n; i++)
            outq[i - 1] = outq[i];
        outq_n--;
        fpga_full = true;
    }
}

void model_advance_ns(uint64_t ns)
{
    // the unit's clock runs while time passes, about one step per 50 ns
    for (uint64_t t = 0; t < ns; t += 50)
        unit_step();
    now_ns += ns;
}

static void dr_select(void)
{
    if (ir == ECP5_IR_ER1)
        dr_len = 10;
    else if (ir == IR_IDCODE)
        dr_len = 32;
    else if (ir == IR_ISC_ENABLE || ir == IR_ISC_ERASE || ir == IR_INIT_ADDR)
        dr_len = 8;
    else
        dr_len = 1;     // BYPASS, CHECK_BUSY
}

static void rising_edge(void)
{
    if (!model.powered)
        return;
    switch (state) {
    case TLR:
        ir = IR_IDCODE;
        sticky = rj_cap = fv_cap = false;   // the TAP reset of the link
        break;
    case CAP_DR:
        dr_select();
        if (ir == ECP5_IR_ER1) {
            rj_cap = host_full || sticky;
            fv_cap = fpga_full;
            dr_sr = ((uint64_t)rj_cap << 9) | ((uint64_t)fv_cap << 8) |
                    (fv_cap ? fpga_byte : 0x00);
        } else if (ir == IR_IDCODE) {
            dr_sr = MODEL_IDCODE;
        } else if (ir == IR_CHECK_BUSY) {
            dr_sr = busy_left > 0;
            if (busy_left > 0)
                busy_left--;
        } else {
            dr_sr = 0;
        }
        break;
    case SH_DR:
        if (ir == IR_BURST) {
            // the stream: bytes with the most significant bit first
            if (inited && model.isc_enabled) {
                burst_byte = (uint8_t)((burst_byte << 1) | pin_tdi);
                if (++burst_bits == 8) {
                    crc_run = crc_update(crc_run, burst_byte);
                    model.load_bytes++;
                    burst_bits = 0;
                }
            }
            break;
        }
        dr_sr = (dr_sr >> 1) | ((uint64_t)pin_tdi << (dr_len - 1));
        break;
    case UPD_DR:
        if (ir == IR_ISC_ERASE) {
            if (model.isc_enabled && (dr_sr & 0xFF) == 0x01) {
                model.erases++;
                model.done = false;
                model.bus_on = false;
                busy_left = (int)model.erase_busy_polls;
                inited = false;
            }
        } else if (ir == IR_INIT_ADDR) {
            inited = model.isc_enabled && !model.done;
            model.load_bytes = 0;
            crc_run = 0xFFFFFFFFu;
            burst_bits = 0;
        } else if (ir == IR_BURST) {
            model.load_crc = ~crc_run;
        }
        if (ir == ECP5_IR_ER1) {
            model.er1_scans++;
            bool hv = (dr_sr >> 8) & 1;
            if (hv) {
                if (rj_cap) {
                    sticky = true;
                    model.rejects++;
                } else {
                    host_full = true;
                    host_byte = (uint8_t)dr_sr;
                }
            } else {
                sticky = false;
            }
            if (fv_cap)
                fpga_full = false;  // the host took the byte
            rj_cap = fv_cap = false;
        }
        break;
    case CAP_IR:
        ir_sr = 0x01;
        break;
    case SH_IR:
        ir_sr = (uint8_t)((ir_sr >> 1) | (pin_tdi << (ECP5_IR_LEN - 1)));
        break;
    case UPD_IR:
        ir = ir_sr;
        if (ir == IR_ISC_ENABLE) {
            model.isc_enabled = true;
        } else if (ir == IR_ISC_DISABLE) {
            model.isc_enabled = false;
            // the FPGA starts when it has the whole stream, and only that
            if (inited && model.load_bytes == model.accept_len &&
                model.load_crc == model.accept_crc && model.accept_len) {
                model.done = true;
                model.bus_on = true;
            }
            inited = false;
        }
        break;
    }
    int before = state;
    state = next_state[state][pin_tms];
    if (state == TLR && before != TLR)
        model.tap_resets++;
}

static void falling_edge(void)
{
    if (state == SH_DR)
        tdo_reg = dr_sr & 1;
    else if (state == SH_IR)
        tdo_reg = ir_sr & 1;
}

void hal_jtag_init(void) {}

void hal_board_init(void) { model.flt_pullup = true; }
void hal_efuse_enable(bool on)
{
    model.efuse_en = on;
    if (on)
        model.efuse_on_count++;
}

bool hal_efuse_fault(void) { return model.flt_pin_low; }
bool hal_sw1_down(void) { return model.sw1_down; }
void hal_delay_us(uint32_t us) { model_advance_ns((uint64_t)us * 1000); }
bool hal_safe_image(const uint8_t **p, uint32_t *max) { (void)p; (void)max; return false; }
int hal_explicit_buy(void) { model.buys++; return model.buy_rc; }

void hal_tck(bool v)
{
    if (v && !pin_tck)
        rising_edge();
    else if (!v && pin_tck)
        falling_edge();
    pin_tck = v;
}

void hal_tms(bool v) { pin_tms = v; }
void hal_tdi(bool v) { pin_tdi = v; }
bool hal_tdo(void)   { return model.powered && tdo_reg; }
bool hal_done(void)  { return model.powered && model.done; }

uint32_t hal_set_tck_khz(uint32_t khz)
{
    if (khz == 0)
        khz = 1;
    if (khz > TCK_MAX_KHZ)
        khz = TCK_MAX_KHZ;
    half_ns = 500000 / khz;
    return khz;
}

void hal_half_period(void)
{
    model_advance_ns(half_ns);
}

void hal_core_reset(void)
{
    model.core_resets++;
}

uint64_t hal_time_us(void)
{
    return now_ns / 1000;
}
