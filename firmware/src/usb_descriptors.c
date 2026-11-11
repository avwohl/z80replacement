// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The USB functions of the module (docs/usb_power.md, "One USB device"):
//
//   interface 0      vendor-specific, DirtyJTAG: OUT 0x01, IN 0x82
//                    (openFPGALoader's dirtyJtag.cpp claims interface 0 and
//                    uses these two endpoints)
//   interfaces 1, 2  CDC ACM with an IAD: the console port
//   interfaces 3, 4  CDC ACM with an IAD: the debug port
//
// VID 0x1209, PID 0xC0CA: the IDs of DirtyJTAG, so openFPGALoader finds the
// module with no options.  MS OS 2.0 descriptors give interface 0 the
// compatible ID WINUSB, so Windows binds WinUSB to it with no driver
// install, and libusb (openFPGALoader) can open it.  The layout of the MS OS
// 2.0 descriptor set follows the TinyUSB example webusb_serial (MIT).

#include <string.h>
#include "efuse.h"
#include "tusb.h"
#include "pico/unique_id.h"

#define USB_VID 0x1209
#define USB_PID 0xC0CA
#define USB_BCD 0x0210          // 2.1: the host asks for the BOS descriptor

enum {
    ITF_DJTAG = 0,
    ITF_CDC_CONSOLE,            // 1, and its data interface 2
    ITF_CDC_CONSOLE_DATA,
    ITF_CDC_DEBUG,              // 3, and its data interface 4
    ITF_CDC_DEBUG_DATA,
    ITF_TOTAL
};

#define EP_DJTAG_OUT     0x01
#define EP_DJTAG_IN      0x82
#define EP_CONSOLE_NOTIF 0x83
#define EP_CONSOLE_OUT   0x04
#define EP_CONSOLE_IN    0x84
#define EP_DEBUG_NOTIF   0x85
#define EP_DEBUG_OUT     0x06
#define EP_DEBUG_IN      0x86

enum {
    STR_LANGID = 0,
    STR_MANUFACTURER,
    STR_PRODUCT,
    STR_SERIAL,
    STR_DJTAG,
    STR_CONSOLE,
    STR_DEBUG,
};

// ------------------------------------------------------------------ device
static tusb_desc_device_t const desc_device = {
    .bLength            = sizeof(tusb_desc_device_t),
    .bDescriptorType    = TUSB_DESC_DEVICE,
    .bcdUSB             = USB_BCD,
    // IAD: the device class is "miscellaneous, common class"
    .bDeviceClass       = TUSB_CLASS_MISC,
    .bDeviceSubClass    = MISC_SUBCLASS_COMMON,
    .bDeviceProtocol    = MISC_PROTOCOL_IAD,
    .bMaxPacketSize0    = CFG_TUD_ENDPOINT0_SIZE,
    .idVendor           = USB_VID,
    .idProduct          = USB_PID,
    .bcdDevice          = 0x0100,
    .iManufacturer      = STR_MANUFACTURER,
    .iProduct           = STR_PRODUCT,
    .iSerialNumber      = STR_SERIAL,
    .bNumConfigurations = 1,
};

uint8_t const *tud_descriptor_device_cb(void)
{
    return (uint8_t const *)&desc_device;
}

// ----------------------------------------------------------- configuration
#define CONFIG_TOTAL_LEN (TUD_CONFIG_DESC_LEN + TUD_VENDOR_DESC_LEN + 2 * TUD_CDC_DESC_LEN)

static uint8_t const desc_configuration[] = {
    TUD_CONFIG_DESCRIPTOR(1, ITF_TOTAL, 0, CONFIG_TOTAL_LEN, 0x00, 500),
    TUD_VENDOR_DESCRIPTOR(ITF_DJTAG, STR_DJTAG, EP_DJTAG_OUT, EP_DJTAG_IN, 64),
    TUD_CDC_DESCRIPTOR(ITF_CDC_CONSOLE, STR_CONSOLE, EP_CONSOLE_NOTIF, 8,
                       EP_CONSOLE_OUT, EP_CONSOLE_IN, 64),
    TUD_CDC_DESCRIPTOR(ITF_CDC_DEBUG, STR_DEBUG, EP_DEBUG_NOTIF, 8,
                       EP_DEBUG_OUT, EP_DEBUG_IN, 64),
};

uint8_t const *tud_descriptor_configuration_cb(uint8_t index)
{
    (void)index;
    return desc_configuration;
}

// --------------------------------------------------------- BOS, MS OS 2.0
#define VENDOR_REQUEST_MICROSOFT 1
#define MS_OS_20_DESC_LEN        0xB2
#define BOS_TOTAL_LEN            (TUD_BOS_DESC_LEN + TUD_BOS_MICROSOFT_OS_DESC_LEN)

static uint8_t const desc_bos[] = {
    TUD_BOS_DESCRIPTOR(BOS_TOTAL_LEN, 1),
    TUD_BOS_MS_OS_20_DESCRIPTOR(MS_OS_20_DESC_LEN, VENDOR_REQUEST_MICROSOFT),
};

uint8_t const *tud_descriptor_bos_cb(void)
{
    return desc_bos;
}

// The descriptor set: a configuration subset with one function subset, for
// interface 0 only.  The CDC interfaces keep the built-in driver.
static uint8_t const desc_ms_os_20[] = {
    // set header: length, type, Windows version 8.1, total length
    U16_TO_U8S_LE(0x000A), U16_TO_U8S_LE(MS_OS_20_SET_HEADER_DESCRIPTOR),
    U32_TO_U8S_LE(0x06030000), U16_TO_U8S_LE(MS_OS_20_DESC_LEN),

    // configuration subset header: length, type, configuration index, 0, length
    U16_TO_U8S_LE(0x0008), U16_TO_U8S_LE(MS_OS_20_SUBSET_HEADER_CONFIGURATION), 0, 0,
    U16_TO_U8S_LE(MS_OS_20_DESC_LEN - 0x0A),

    // function subset header: length, type, first interface, 0, length
    U16_TO_U8S_LE(0x0008), U16_TO_U8S_LE(MS_OS_20_SUBSET_HEADER_FUNCTION), ITF_DJTAG, 0,
    U16_TO_U8S_LE(MS_OS_20_DESC_LEN - 0x0A - 0x08),

    // compatible ID: WINUSB
    U16_TO_U8S_LE(0x0014), U16_TO_U8S_LE(MS_OS_20_FEATURE_COMPATBLE_ID),
    'W', 'I', 'N', 'U', 'S', 'B', 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,

    // registry property: DeviceInterfaceGUIDs (REG_MULTI_SZ)
    U16_TO_U8S_LE(MS_OS_20_DESC_LEN - 0x0A - 0x08 - 0x08 - 0x14),
    U16_TO_U8S_LE(MS_OS_20_FEATURE_REG_PROPERTY),
    U16_TO_U8S_LE(0x0007), U16_TO_U8S_LE(0x002A),
    'D', 0, 'e', 0, 'v', 0, 'i', 0, 'c', 0, 'e', 0, 'I', 0, 'n', 0, 't', 0, 'e', 0,
    'r', 0, 'f', 0, 'a', 0, 'c', 0, 'e', 0, 'G', 0, 'U', 0, 'I', 0, 'D', 0, 's', 0, 0, 0,
    U16_TO_U8S_LE(0x0050),
    // {C561DF6B-CA32-4CF3-A0AA-98E3E44F9A8A}, a GUID of this project
    '{', 0, 'C', 0, '5', 0, '6', 0, '1', 0, 'D', 0, 'F', 0, '6', 0, 'B', 0, '-', 0,
    'C', 0, 'A', 0, '3', 0, '2', 0, '-', 0, '4', 0, 'C', 0, 'F', 0, '3', 0, '-', 0,
    'A', 0, '0', 0, 'A', 0, 'A', 0, '-', 0, '9', 0, '8', 0, 'E', 0, '3', 0, 'E', 0,
    '4', 0, '4', 0, 'F', 0, '9', 0, 'A', 0, '8', 0, 'A', 0, '}', 0, 0, 0, 0, 0,
};

TU_VERIFY_STATIC(sizeof(desc_ms_os_20) == MS_OS_20_DESC_LEN, "MS OS 2.0 descriptor size");

bool tud_vendor_control_xfer_cb(uint8_t rhport, uint8_t stage,
                                tusb_control_request_t const *request)
{
    if (stage != CONTROL_STAGE_SETUP)
        return true;
    if (request->bmRequestType_bit.type == TUSB_REQ_TYPE_VENDOR &&
        request->bRequest == VENDOR_REQUEST_MICROSOFT && request->wIndex == 7)
        return tud_control_xfer(rhport, request, (void *)(uintptr_t)desc_ms_os_20,
                                MS_OS_20_DESC_LEN);
    // the eFuse of the USB power option (efuse.h)
    if (request->bmRequestType_bit.type == TUSB_REQ_TYPE_VENDOR) {
        static uint8_t st;
        // only the exact request switches the supply: wValue 0 or 1, wIndex 0,
        // no data stage.  All other forms get a STALL.
        if (request->bRequest == EFUSE_REQ_SET &&
            request->bmRequestType_bit.direction == TUSB_DIR_OUT) {
            if (request->wValue > 1 || request->wIndex != 0 || request->wLength != 0)
                return false;
            efuse_set(request->wValue == 1);
            return tud_control_status(rhport, request);
        }
        if (request->bRequest == EFUSE_REQ_GET &&
            request->bmRequestType_bit.direction == TUSB_DIR_IN &&
            request->wIndex == 0 && request->wLength >= 1) {
            st = efuse_status();
            return tud_control_xfer(rhport, request, &st, 1);
        }
    }
    return false;
}

// ----------------------------------------------------------------- strings
static char const *const string_desc_arr[] = {
    [STR_MANUFACTURER] = "z80replacement",
    [STR_PRODUCT]      = "Z80 replacement module",
    [STR_DJTAG]        = "DirtyJTAG (ECP5)",
    [STR_CONSOLE]      = "Z80 console",
    [STR_DEBUG]        = "Z80 debug port",
};

static uint16_t desc_str[33];

uint16_t const *tud_descriptor_string_cb(uint8_t index, uint16_t langid)
{
    (void)langid;
    uint8_t n;
    if (index == STR_LANGID) {
        desc_str[1] = 0x0409;
        n = 1;
    } else {
        char buf[2 * PICO_UNIQUE_BOARD_ID_SIZE_BYTES + 1];
        char const *s;
        if (index == STR_SERIAL) {
            pico_get_unique_board_id_string(buf, sizeof(buf));
            s = buf;
        } else if (index < sizeof(string_desc_arr) / sizeof(string_desc_arr[0]) &&
                   string_desc_arr[index]) {
            s = string_desc_arr[index];
        } else {
            return NULL;
        }
        n = (uint8_t)strlen(s);
        if (n > 32)
            n = 32;
        for (uint8_t i = 0; i < n; i++)
            desc_str[1 + i] = (uint8_t)s[i];
    }
    desc_str[0] = (uint16_t)((TUSB_DESC_STRING << 8) | (2 * n + 2));
    return desc_str;
}
