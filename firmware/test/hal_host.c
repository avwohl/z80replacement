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
    else
        dr_len = 1;     // BYPASS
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
        } else {
            dr_sr = 0;
        }
        break;
    case SH_DR:
        dr_sr = (dr_sr >> 1) | ((uint64_t)pin_tdi << (dr_len - 1));
        break;
    case UPD_DR:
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
