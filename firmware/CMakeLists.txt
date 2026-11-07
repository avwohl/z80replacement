# SPDX-License-Identifier: GPL-3.0-or-later
# The RP2354A firmware of the module (docs/firmware.md).
#
#   cmake -S . -B build -G Ninja -DPICO_SDK_PATH=/path/to/pico-sdk
#   cmake --build build          -> build/z80r_usb.uf2
#
# The host test (test/) does not use CMake: see test/Makefile.

cmake_minimum_required(VERSION 3.13)

set(PICO_BOARD z80r_rp2354a CACHE STRING "board")
set(PICO_BOARD_HEADER_DIRS ${CMAKE_CURRENT_LIST_DIR}/boards)
set(PICO_PLATFORM rp2350-arm-s CACHE STRING "platform")

include(pico_sdk_import.cmake)

project(z80r_usb C CXX ASM)
set(CMAKE_C_STANDARD 11)

pico_sdk_init()

add_executable(z80r_usb
    src/main.c
    src/hal_rp2354.c
    src/tap.c
    src/djtag.c
    src/er1.c
    src/console.c
    src/usb_descriptors.c
)
target_include_directories(z80r_usb PRIVATE src)
target_compile_options(z80r_usb PRIVATE -Wall -Wextra -Werror)
target_link_libraries(z80r_usb
    pico_stdlib
    pico_unique_id
    pico_bootrom
    hardware_uart
    tinyusb_device
)
pico_enable_stdio_usb(z80r_usb 0)
pico_enable_stdio_uart(z80r_usb 0)
pico_add_extra_outputs(z80r_usb)
