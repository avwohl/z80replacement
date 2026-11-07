# SPDX-License-Identifier: GPL-3.0-or-later
# Phase 1 timing probe: the z80fpga core and a two-edge pin stage, placed and
# routed on the LFE5U-12F and the LFE5U-85F in csfBGA285, speed grade 6.
#
#   mingw32-make            -> both reports
#   mingw32-make DEV=12k    -> one device
#
# Source ../../../z80fpga/tools/ossenv.sh first.  yosys on Windows does not
# read MSYS paths (/c/...), so every path here is relative.
#
# No LPF pin locations exist yet (the pinout check is a separate phase 1
# task), so nextpnr places the I/O itself.  The clock constraint is on the
# command line.  FREQ is the bus clock in MHz; the falling-edge registers make
# nextpnr check the rising-to-falling paths against half of that period.

SHELL   := /bin/sh
# python3 where it exists (macOS has no python), else python (Windows).
PYTHON  ?= $(shell python3 -c "" >/dev/null 2>&1 && echo python3 || echo python)
Z80FPGA ?= ../../../z80fpga
# The lowest z80fpga version that has LATE_READ and BUSREQ.
Z80FPGA_MIN := 0.1.0
CORE    := $(Z80FPGA)/rtl/core
PACKAGE := CSFBGA285
SPEED   := 6
FREQ    ?= 20
SEEDS   ?= 1 2 3

SRC := $(CORE)/z80_alu.sv $(CORE)/z80_core.sv probe_top.sv

all: report-12k report-85k

check-z80fpga:
	@$(PYTHON) -I ../check_z80fpga.py "$(Z80FPGA)" "$(Z80FPGA_MIN)"

z80_ucode.mem: $(CORE)/z80_ucode.mem | check-z80fpga
	cp $< $@
z80_dispatch.mem: $(CORE)/z80_dispatch.mem | check-z80fpga
	cp $< $@

build/probe.json: $(SRC) z80_ucode.mem z80_dispatch.mem
	mkdir -p build
	yosys -q -p "read_verilog -sv -I $(CORE) $(SRC); synth_ecp5 -top probe_top -json $@" -l build/yosys.log

# One place-and-route per seed.  nextpnr exits 1 when timing fails; keep going
# so that every seed reports, and read the numbers rather than the exit code.
report-%: build/probe.json
	@for s in $(SEEDS); do \
	  nextpnr-ecp5 --$* --package $(PACKAGE) --speed $(SPEED) \
	    --json build/probe.json --lpf-allow-unconstrained \
	    --freq $(FREQ) --seed $$s --timing-allow-fail \
	    --report build/report-$*-$$s.json \
	    -l build/nextpnr-$*-$$s.log >/dev/null 2>&1; \
	  echo "== $* seed $$s"; \
	  grep -E "Max frequency for clock|Max delay|TRELLIS_COMB|TRELLIS_FF|DP16KD|TRELLIS_IO" build/nextpnr-$*-$$s.log | tail -12; \
	done

clean:
	rm -rf build z80_ucode.mem z80_dispatch.mem

.PHONY: all clean check-z80fpga
