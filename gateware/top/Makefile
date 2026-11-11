# SPDX-License-Identifier: GPL-3.0-or-later
# The top level on the real balls (z80r_mg285.lpf).
#
#   mingw32-make lpf          -> write z80r_mg285.lpf from make_lpf.py
#   mingw32-make report       -> place and route on the LFE5U-12F and -85F
#   mingw32-make report OVL_MAP=49155 OVL_KB=16 BOOT=1
#   mingw32-make report-85k MEM2=1 -> memory mode 2 with the SRAM controller
#                             -> the same with memory mode 1 (OVL_MAP and
#                                OVL_RO in decimal: 49155 is C003H)
#
# Source ../../../z80fpga/tools/ossenv.sh first.  yosys on Windows does not
# read MSYS paths (/c/...), so every path here is relative.

SHELL   := /bin/sh
# python3 where it exists (macOS has no python), else python (Windows).
PYTHON  ?= $(shell python3 -c "" >/dev/null 2>&1 && echo python3 || echo python)
Z80FPGA ?= ../../../z80fpga
Z80FPGA_MIN := 0.2.1
CORE    := $(Z80FPGA)/rtl/core
SOC     := $(Z80FPGA)/rtl/soc
BUS     := ../bus
DBG     := ../dbg
SRC     := $(CORE)/z80_alu.sv $(CORE)/z80_core.sv $(BUS)/z80r_pins.sv $(BUS)/z80r_ovl.sv \
           $(BUS)/z80r_boot.sv $(BUS)/z80r_acia.sv $(BUS)/z80r_ctl.sv $(BUS)/z80r_afifo.sv $(BUS)/z80r_mem2.sv \
           $(SOC)/z80_mmu.sv $(BUS)/z80r_bus.sv \
           $(SOC)/dbg_uart.sv $(SOC)/dbg_jtag_link.sv $(SOC)/dbg_unit.sv \
           $(DBG)/z80r_er1.sv $(DBG)/z80r_dbg_mem.sv z80r_top.sv
SYNTH   ?=
PNR     ?=
PACKAGE := CSFBGA285
SPEED   := 6
SEEDS   ?= 1 2 3
LPF     := z80r_mg285.lpf

all: report

check-z80fpga:
	@$(PYTHON) -I ../check_z80fpga.py "$(Z80FPGA)" "$(Z80FPGA_MIN)"

z80_ucode.mem: $(CORE)/z80_ucode.mem | check-z80fpga
	cp $< $@
z80_dispatch.mem: $(CORE)/z80_dispatch.mem | check-z80fpga
	cp $< $@
MEMS := z80_ucode.mem z80_dispatch.mem

lpf: $(LPF)
$(LPF): make_lpf.py
	$(PYTHON) -I make_lpf.py

# Memory mode 1 for the report: the pages, the read-only pages, the KB
OVL_MAP ?= 0
OVL_RO  ?= 0
OVL_KB  ?= 16
BOOT    ?= 0
# Memory mode 2 (MEM2=1, the 85F only): the SRAM side from ../sram.
MEM2    ?= 0
SRAM    := ../sram
SRAM_SRC := $(SRAM)/z80r_mem2_sram.sv
ifeq ($(MEM2),1)
SRAM_DEPS := $(SRAM_SRC)
SRAM_READ := read_verilog -defer -sv $(SRAM_SRC);
endif
TOP     := build/top-$(OVL_MAP)-$(OVL_RO)-$(OVL_KB)-$(BOOT)-$(MEM2).json
build/top-%.json: $(SRC) $(MEMS) $(SRAM_DEPS)
	mkdir -p build
	yosys -q -p "$(SRAM_READ) read_verilog -defer -sv -I $(CORE) $(SRC); chparam -set OVL_MAP $(OVL_MAP) -set OVL_RO $(OVL_RO) -set OVL_KB $(OVL_KB) -set BOOT $(BOOT) -set MEM2 $(MEM2) z80r_top; synth_ecp5 $(SYNTH) -top z80r_top -json $@" -l build/yosys-$*.log

report: report-12k report-85k

# The LPF can have balls that the top level does not use; nextpnr warns
# about them.
report-%: $(TOP) $(LPF)
	@for s in $(SEEDS); do \
	  nextpnr-ecp5 --$* --package $(PACKAGE) --speed $(SPEED) \
	    --json $(TOP) --lpf $(LPF) \
	    --seed $$s $(PNR) --timing-allow-fail \
	    --report build/report-$*-$$s.json \
	    -l build/nextpnr-$*-$$s.log >/dev/null 2>&1; \
	  echo "== $* seed $$s"; \
	  grep -E "Max frequency for clock|TRELLIS_COMB|DP16KD|TRELLIS_IO|ERROR" build/nextpnr-$*-$$s.log | tail -7; \
	done

# The delay of each group of pins on the real balls (z80r_time.sv): one
# yosys and nextpnr run per group, seed 1, on the 12F and the 85F.  The
# result is in build/timing.txt.  TDEBUG is DEBUG of z80r_top (1, the
# default of the bitstream); TDEBUG=0 measures the build without the unit.
# OVL_MAP, OVL_RO and OVL_KB (above) measure memory mode 1.  Run
# `mingw32-make clean` between two settings: the JSON names do not hold them.
GROUPS ?= 0 1 2 3 4 5 6
TDEBUG ?= 1
build/time-%.json: $(SRC) z80r_time.sv $(MEMS)
	mkdir -p build
	yosys -q -p "read_verilog -sv -I $(CORE) $(SRC) z80r_time.sv; chparam -set GROUP $* -set DEBUG $(TDEBUG) -set OVL_MAP $(OVL_MAP) -set OVL_RO $(OVL_RO) -set OVL_KB $(OVL_KB) z80r_time; synth_ecp5 -top z80r_time -json $@" -l build/yosys-time-$*.log

timing: $(foreach g,$(GROUPS),build/time-$(g).json) $(LPF)
	@rm -f build/timing.txt; for g in $(GROUPS); do for dev in 12k 85k; do \
	  nextpnr-ecp5 --$$dev --package $(PACKAGE) --speed $(SPEED) \
	    --json build/time-$$g.json --lpf $(LPF) --seed 1 --timing-allow-fail \
	    -l build/nextpnr-time-$$g-$$dev.log >/dev/null 2>&1; \
	  echo "== group $$g $$dev" >> build/timing.txt; \
	  awk '/Routing complete/ {r = 1} r && /Max (delay|frequency)/' build/nextpnr-time-$$g-$$dev.log \
	    | grep -v clk25 | sed 's/\$$glbnet\$$clk\$$TRELLIS_IO_IN/clk/g; s/^Info: //; s/^Warning: //' \
	    >> build/timing.txt; \
	done; done; cat build/timing.txt

# The ecppack options of every image that goes in the configuration flash
# or in the partition safe_bitstream.  Override BITOPT on the command line to
# change them (BITOPT= gives the defaults of ecppack: no compression, 2.4 MHz).
#   --compress           the 85F bitstream goes from 1948588 to about 410000
#                        bytes, and the 1 MB partition needs this.
#   --freq 38.8          the master clock (MCLK) of the ECP5 when it reads the
#                        flash U17.  The default is 2.4 MHz.  38.8 MHz is the
#                        value of ecppack under 50 MHz, the limit of the
#                        W25Q128JV for the read commands at 3.3 V.  The MCLK
#                        has a wide tolerance, so do not use 62.0 MHz.
#   --spimode fast-read  the read command 0BH with 8 dummy clocks, one data
#                        line.  The flash U17 accepts 0BH up to 133 MHz.
#                        dual-spi and qspi need the QE bit and the /WP and
#                        /HOLD balls as data lines.  At 38.8 MHz they save
#                        little, and the one-line mode has the least risk.
# BITOPT is for the file that goes into the flash U17 only.  --spimode adds
# the command 79 49 to the bitstream.  A load into the SRAM of the FPGA through
# JTAG with this command can stop (ecpdap README, ecppack.cpp of Project
# Trellis).  Thus the emergency bitstream and build/sram-%.bit use SRAMOPT.
BITOPT ?= --compress --freq 38.8 --spimode fast-read
SRAMOPT ?= --compress

# The production image: place and route of z80r_top with the settings of
# OVL_MAP, OVL_RO, OVL_KB, BOOT and MEM2 (above), then ecppack.  Example:
#   mingw32-make bit-85k MEM2=1
# The file is build/top-85k.bit.  Use BITOPT= for an uncompressed image.
build/top-%.config: $(TOP) $(LPF)
	nextpnr-ecp5 --$* --package $(PACKAGE) --speed $(SPEED) 	  --json $(TOP) --lpf $(LPF) --seed 1 $(PNR) --timing-allow-fail 	  --textcfg $@ -l build/nextpnr-top-$*.log >/dev/null 2>&1
build/top-%.bit: build/top-%.config
	ecppack $(BITOPT) --input $< --bit $@
	@ls -l $@ | awk '{print $$5, $$9}'
# the same design for a load into the SRAM of the FPGA through JTAG
build/sram-%.bit: build/top-%.config
	ecppack $(SRAMOPT) --input $< --bit $@
	@ls -l $@ | awk '{print $$5, $$9}'
bit-85k: build/top-85k.bit build/sram-85k.bit
bit-12k: build/top-12k.bit build/sram-12k.bit

# The emergency bitstream of the safe mode (z80r_safe.sv).  The RP2354A loads
# it through JTAG, thus SRAMOPT: the compression gives the size that fits in
# the 1 MB partition, and the file has no SPI mode command.  --usercode
# writes the identification Z80E (5A383045 hex, 1513304133) into the USERCODE register.
SAFE_SRC := z80r_safe_core.sv z80r_safe.sv
build/safe.json: $(SAFE_SRC)
	mkdir -p build
	yosys -q -p "read_verilog -sv $(SAFE_SRC); synth_ecp5 -top z80r_safe -json $@" -l build/yosys-safe.log

build/safe-%.config: build/safe.json $(LPF)
	nextpnr-ecp5 --$* --package $(PACKAGE) --speed $(SPEED) 	  --json build/safe.json --lpf $(LPF) --seed 1 --timing-allow-fail 	  --textcfg $@ --write build/safe-$*.pnr.json \
	  -l build/nextpnr-safe-$*.log >/dev/null 2>&1
	$(PYTHON) -I check_safe_pins.py build/safe-$*.pnr.json

build/safe-%.bit: build/safe-%.config
	ecppack $(SRAMOPT) --usercode 1513304133 --input $< --bit $@

build/safe-%.img: build/safe-%.bit ../../firmware/tools/mk_safe_image.py
	$(PYTHON) -I ../../firmware/tools/mk_safe_image.py $< $@
	@ls -l $< $@ | awk '{print $$5, $$9}'

safe: build/safe-85k.img build/safe-12k.img
	@for d in 85k 12k; do grep -E "TRELLIS_COMB|TRELLIS_FF|TRELLIS_IO|DP16KD" build/nextpnr-safe-$$d.log | tail -4; done

# check_safe_pins.py reads the pad cells after place and route: the balls
# that float are not driven, the enables are outputs tied to VCC.
build/tb_safe.vvp: tb_safe.sv z80r_safe_core.sv
	mkdir -p build
	iverilog -g2012 -o $@ tb_safe.sv z80r_safe_core.sv

test: build/tb_safe.vvp
	vvp build/tb_safe.vvp | tee build/tb_safe.log
	@grep -q "^PASS tb_safe" build/tb_safe.log

clean:
	rm -rf build $(MEMS)

.PRECIOUS: build/safe-%.config build/safe-%.bit build/top-%.config
.PHONY: all lpf report timing clean check-z80fpga safe test bit-85k bit-12k
