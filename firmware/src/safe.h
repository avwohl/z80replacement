// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The safe mode (docs/recovery.md, level 3).  A bitstream that configures but
// does not operate correctly does not start the dual boot of the ECP5, and a
// bad bitstream cannot read a button.  Thus the RP2354A does the work through
// JTAG: it erases the configuration of the FPGA (the bus outputs go off), and
// then it loads the emergency bitstream from its own flash into the SRAM of
// the FPGA.
//
// safe_trig_* is the decision (pure logic, host test).  safe_run() is the
// sequence of JTAG commands (host test on the model of the ECP5, not tested on
// a board).

#ifndef Z80R_SAFE_H
#define Z80R_SAFE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// ---------------------------------------------------------------- trigger
// The safe mode starts when SW1 is pushed without a break for SAFE_HOLD_US
// (board.h), or when the host sends a USB command (a break on the console
// port).  A SW1 that is pushed at the start must be released first, and one
// push gives one start: the user must release SW1 before the next start.
typedef struct {
    bool must_release;
    bool pressing;
    uint64_t t0;
} safe_trig_t;

void safe_trig_init(safe_trig_t *t);
bool safe_trig_update(safe_trig_t *t, uint64_t now_us, bool sw1_down,
                      bool usb_request);

// ------------------------------------------------------------------ image
// The emergency bitstream in the flash of the RP2354A:
//   bytes 0 to 3   the magic "Z80E"
//   bytes 4 to 7   the length N of the bitstream, little endian
//   bytes 8 to 11  CRC-32 of the bitstream (IEEE 802.3, as zlib), little endian
//   bytes 12 ...   the bitstream, N bytes
// (the output of firmware/tools/mk_safe_image.py).
// It must be a compressed bitstream (ecppack --compress): the partition has
// 1 MB, and an uncompressed bitstream of the LFE5U-85F has about 2.4 MB.
#define SAFE_HDR_LEN 12

uint32_t safe_crc32(const uint8_t *p, size_t n);

// Checks the header and the CRC of an image in max bytes. On success it gives
// the bitstream in *data and *len and returns true.
bool safe_image_check(const uint8_t *img, size_t max, const uint8_t **data,
                      size_t *len);

// The location word of a partition from the boot ROM (PT_INFO_PARTITION_
// LOCATION_AND_FLAGS, boot/picobin.h): FIRST_SECTOR in bits 0 to 12,
// LAST_SECTOR in bits 13 to 25, the permissions above them.  A sector is 4 kB.
// Returns false when the last sector is before the first.
#define SAFE_LOC_SECTOR_MASK 0x1fffu
#define SAFE_LOC_LAST_LSB    13
bool safe_part_decode(uint32_t info, uint32_t *first_sector, uint32_t *nsectors);

// ------------------------------------------------------------------ run
typedef enum {
    SAFE_OK,            // erased, loaded, DONE is high
    SAFE_NO_POWER,      // no valid IDCODE: nothing done (the FPGA side has no power)
    SAFE_BAD_IMAGE,     // no valid emergency bitstream: nothing done, the FPGA is as it was
    SAFE_LOAD_FAILED    // erased, loaded, DONE did not go high: the FPGA stays empty
} safe_result_t;

// image is the partition SAFE_PART_ID (NULL if the flash has none).  yield is
// called now and then (every 4 kB) so that the USB stack can run; it may be NULL.
safe_result_t safe_run(const uint8_t *image, size_t max, void (*yield)(void));

const char *safe_result_text(safe_result_t r);

#endif
