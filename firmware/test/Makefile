# SPDX-License-Identifier: GPL-3.0-or-later
# Host test of the firmware logic (test_fw.c): no pico-sdk, no board.
#
#   make          (mingw32-make on Windows)

CC      ?= cc
CFLAGS  ?= -O2 -g -Wall -Wextra -Werror -std=c11
SRC     := test_fw.c hal_host.c ../src/tap.c ../src/djtag.c ../src/er1.c ../src/safe.c ../src/tbyb.c ../src/efuse.c

all: test

build/test_fw: $(SRC) model.h ../src/*.h
	mkdir -p build
	$(CC) $(CFLAGS) -I../src -o $@ $(SRC)

test: build/test_fw
	./build/test_fw

clean:
	rm -rf build

.PHONY: all test clean
