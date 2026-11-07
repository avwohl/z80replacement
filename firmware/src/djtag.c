// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The DirtyJTAG commands, from the host side in openFPGALoader's
// src/dirtyJtag.cpp:
//
//   0x00 STOP                     end of the commands of a packet
//   0x01 INFO                     reply "DJTAG2\n"
//   0x02 FREQ  khz_hi khz_lo      the TCK frequency in kHz
//   0x03 XFER  nbits data...      shift nbits on TDI, TMS unchanged; the
//                                 data is MSB first in each byte.  Flag 0x40
//                                 adds 256 to nbits, flag 0x80 (NO_READ)
//                                 means no reply.  The reply is the TDO bits
//                                 in the same format, (nbits + 7) / 8 bytes.
//   0x04 SETSIG mask value        set TCK, TDI, TMS (bits 1, 2, 4)
//   0x05 GETSIG                   reply one byte: the signals, TDO in bit 3
//   0x06 CLK   signals count      count TCK pulses with TMS and TDI of signals
//   0x08 GOTOBOOTLOADER           restart in the USB boot ROM (firmware update)
//
// The low four bits of the first byte are the command.

#include <string.h>
#include "djtag.h"
#include "hal.h"

#define CMD_STOP    0x00
#define CMD_INFO    0x01
#define CMD_FREQ    0x02
#define CMD_XFER    0x03
#define CMD_SETSIG  0x04
#define CMD_GETSIG  0x05
#define CMD_CLK     0x06
#define CMD_BOOT    0x08

#define EXTEND_LENGTH 0x40
#define NO_READ       0x80

#define SIG_TCK (1 << 1)
#define SIG_TDI (1 << 2)
#define SIG_TDO (1 << 3)
#define SIG_TMS (1 << 4)

static djtag_write_fn out;
static djtag_boot_fn boot_fn;
static uint8_t buf[256];
static size_t nbuf;
static uint64_t last_us;
static bool seen;
static bool tck, tms, tdi;

void djtag_init(djtag_write_fn write, djtag_boot_fn boot)
{
    out = write;
    boot_fn = boot;
    nbuf = 0;
    seen = false;
}

bool djtag_active(void)
{
    return seen && (hal_time_us() - last_us) < DJTAG_IDLE_US;
}

size_t djtag_room(void)
{
    return sizeof(buf) - nbuf;
}

static void set_pins(void)
{
    hal_tms(tms);
    hal_tdi(tdi);
    hal_tck(tck);
}

// One command at p (n bytes there).  Returns its length, or 0 if it is not
// complete yet.
static size_t command(const uint8_t *p, size_t n)
{
    uint8_t op = p[0] & 0x0F;
    switch (op) {
    case CMD_STOP:
        return 1;

    case CMD_INFO:
        out((const uint8_t *)"DJTAG2\n", 7);
        return 1;

    case CMD_FREQ:
        if (n < 3)
            return 0;
        hal_set_tck_khz(((uint32_t)p[1] << 8) | p[2]);
        return 3;

    case CMD_XFER: {
        if (n < 2)
            return 0;
        size_t nbits = p[1] + ((p[0] & EXTEND_LENGTH) ? 256 : 0);
        size_t nbytes = (nbits + 7) / 8;
        if (n < 2 + nbytes)
            return 0;
        uint8_t rx[64];
        memset(rx, 0, sizeof(rx));
        hal_tms(tms);
        for (size_t i = 0; i < nbits; i++) {
            uint8_t m = 0x80 >> (i & 7);
            tdi = (p[2 + (i >> 3)] & m) != 0;
            hal_tdi(tdi);
            hal_tck(false);
            hal_half_period();
            if (hal_tdo() && (i >> 3) < sizeof(rx))
                rx[i >> 3] |= m;
            hal_tck(true);
            hal_half_period();
        }
        hal_tck(false);
        tck = false;
        if (!(p[0] & NO_READ))
            out(rx, nbytes < sizeof(rx) ? nbytes : sizeof(rx));
        return 2 + nbytes;
    }

    case CMD_SETSIG:
        if (n < 3)
            return 0;
        if (p[1] & SIG_TCK) tck = (p[2] & SIG_TCK) != 0;
        if (p[1] & SIG_TDI) tdi = (p[2] & SIG_TDI) != 0;
        if (p[1] & SIG_TMS) tms = (p[2] & SIG_TMS) != 0;
        set_pins();
        return 3;

    case CMD_GETSIG: {
        uint8_t s = (tck ? SIG_TCK : 0) | (tdi ? SIG_TDI : 0) | (tms ? SIG_TMS : 0) |
                    (hal_tdo() ? SIG_TDO : 0);
        out(&s, 1);
        return 1;
    }

    case CMD_CLK:
        if (n < 3)
            return 0;
        tms = (p[1] & SIG_TMS) != 0;
        tdi = (p[1] & SIG_TDI) != 0;
        hal_tms(tms);
        hal_tdi(tdi);
        for (unsigned i = 0; i < p[2]; i++) {
            hal_tck(false);
            hal_half_period();
            hal_tck(true);
            hal_half_period();
        }
        hal_tck(false);
        tck = false;
        return 3;

    case CMD_BOOT:
        if (boot_fn)
            boot_fn();
        return 1;

    default:
        // Not a command of openFPGALoader: the rest of the stream cannot be
        // parsed, so drop it.  The host starts again with a new packet.
        return n;
    }
}

size_t djtag_feed(const uint8_t *in, size_t len)
{
    size_t take = len < djtag_room() ? len : djtag_room();
    if (take == 0)
        return 0;
    memcpy(buf + nbuf, in, take);
    nbuf += take;
    if (!djtag_active()) {
        // the pins become ours again (the debug port had them): TCK low
        tck = tms = tdi = false;
        set_pins();
    }
    seen = true;
    last_us = hal_time_us();

    size_t pos = 0;
    while (pos < nbuf) {
        size_t c = command(buf + pos, nbuf - pos);
        if (c == 0)
            break;
        pos += c;
    }
    memmove(buf, buf + pos, nbuf - pos);
    nbuf -= pos;
    return take;
}
