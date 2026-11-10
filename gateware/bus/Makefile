# SPDX-License-Identifier: GPL-3.0-or-later
# The pin stage and its test bench (docs/pin_stage.md).
#
#   mingw32-make test         -> both bench runs at 10 MHz and at 4 MHz, and
#                                with resets in the middle of the run; and
#                                tb_ovl (memory mode 1) at 10 MHz and 4 MHz,
#                                and with no opcode echo, and with the boot
#                                copy (settings from the flash, an erased
#                                flash); and tb_acia (the
#                                console ACIA) at 7.4, 20 and 2 MHz; tb_ctl (the control port,
#                                z80r_ctl.sv) at 7.4, 20 and 2 MHz, tb_ctl PLAIN (a Z80
#                                with every part removed against a plain Z80),
#                                and tb_ctl_boot (the flash settings of the port)
#   mingw32-make report       -> place and route on the LFE5U-12F and -85F
#
# Source ../../../z80fpga/tools/ossenv.sh first.  yosys on Windows does not
# read MSYS paths (/c/...), so every path here is relative.

SHELL   := /bin/sh
# python3 where it exists (macOS has no python), else python (Windows).
PYTHON  ?= $(shell python3 -c "" >/dev/null 2>&1 && echo python3 || echo python)
Z80FPGA ?= ../../../z80fpga
# The lowest z80fpga version that has LATE_READ, BUSREQ, REAL_ACK and the
# din_late input.
Z80FPGA_MIN := 0.2.0
CORE    := $(Z80FPGA)/rtl/core
CORE_SRC := $(CORE)/z80_alu.sv $(CORE)/z80_core.sv
SRC     := $(CORE_SRC) $(Z80FPGA)/rtl/soc/z80_mmu.sv z80r_pins.sv z80r_ovl.sv z80r_boot.sv \
           z80r_acia.sv z80r_ctl.sv z80r_afifo.sv z80r_mem2.sv z80r_bus.sv
IVERILOG ?= iverilog
VVP     ?= vvp
PACKAGE := CSFBGA285
SPEED   := 6
FREQ    ?= 20
SEEDS   ?= 1 2 3

all: test

# Every build reads the core, so every build checks its version first.
check-z80fpga:
	@$(PYTHON) -I ../check_z80fpga.py "$(Z80FPGA)" "$(Z80FPGA_MIN)"

z80_ucode.mem: $(CORE)/z80_ucode.mem | check-z80fpga
	cp $< $@
z80_dispatch.mem: $(CORE)/z80_dispatch.mem | check-z80fpga
	cp $< $@
MEMS := z80_ucode.mem z80_dispatch.mem

build/busrq_prog.hex: $(Z80FPGA)/sim/busrq_prog.z80
	mkdir -p build
	$(PYTHON) $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768

build/irq_prog.hex: irq_prog.z80
	mkdir -p build
	$(PYTHON) $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768

# The program of tb_ovl: the image of the 16 KB block RAM, with the internal
# ROM (pages 0 and 1) at its start
build/ovl_prog.hex: ovl_prog.z80
	mkdir -p build
	$(PYTHON) $(Z80FPGA)/tools/zasm.py $< -o $@ --size 16384

# Memory mode 1: at 10 MHz, at 4 MHz, and with ECHO = 0
build/tb_ovl.vvp: tb_ovl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -o $@ tb_ovl.sv $(SRC)
build/tb_ovl_4m.vvp: tb_ovl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ovl.HALF=125 -o $@ tb_ovl.sv $(SRC)
build/tb_ovl_noecho.vvp: tb_ovl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ovl.ECHO=0 -o $@ tb_ovl.sv $(SRC)

# The boot copy: the same program from a model of the configuration flash,
# whose files tools/z80r_romimg.py makes.  BOOT=1: the selector gives slot 1,
# whose header sets the pages, the echo and the ACIA at 90H.  BOOT=3: no
# selector, slot 0, no echo and no ACIA.  BOOT=2: an erased flash.
ROMIMG := ../../tools/z80r_romimg.py ../../tools/z80r_load.py
build/ovl_prog.bin: ovl_prog.z80
	mkdir -p build
	$(PYTHON) $(Z80FPGA)/tools/zasm.py $< -o $@ --bin
build/ovl_boot.memh: build/ovl_prog.bin $(ROMIMG)
	$(PYTHON) -I ../../tools/z80r_romimg.py --map 4003 --ro 0003 --kb 16 --acia-base 90 \
	    --slot 1 build/ovl_prog.bin@0000 -o build/ovl_boot.bin --memh $@
build/ovl_boot_noacia.memh: build/ovl_prog.bin $(ROMIMG)
	$(PYTHON) -I ../../tools/z80r_romimg.py --map 4003 --ro 0003 --kb 16 --no-echo --no-acia \
	    build/ovl_prog.bin@0000 -o build/ovl_boot_noacia.bin --memh $@
build/ovl_sel1.memh: $(ROMIMG)
	mkdir -p build
	$(PYTHON) -I ../../tools/z80r_romimg.py --select 1 -o build/ovl_sel1.bin --memh $@
FLASH_FILES := build/ovl_boot.memh build/ovl_boot_noacia.memh build/ovl_sel1.memh
build/tb_ovl_boot.vvp: tb_ovl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ovl.BOOT=1 -o $@ tb_ovl.sv $(SRC)
build/tb_ovl_boot3.vvp: tb_ovl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ovl.BOOT=3 -Ptb_ovl.ECHO=0 -o $@ tb_ovl.sv $(SRC)
# headers that are not correct: version 2, and 8 KB for a 16 KB bitstream
build/tb_ovl_badver.vvp: tb_ovl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ovl.BOOT=4 -o $@ tb_ovl.sv $(SRC)
build/tb_ovl_badkb.vvp: tb_ovl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ovl.BOOT=5 -o $@ tb_ovl.sv $(SRC)
build/tb_ovl_blank.vvp: tb_ovl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ovl.BOOT=2 -o $@ tb_ovl.sv $(SRC)

# The console ACIA: about 7.4 MHz, 20 MHz and 2 MHz, against the 25 MHz link
build/acia_prog.hex: acia_prog.z80
	mkdir -p build
	$(PYTHON) $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768
build/tb_acia.vvp: tb_acia.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -o $@ tb_acia.sv $(SRC)
build/tb_acia_20m.vvp: tb_acia.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_acia.HALF=25 -o $@ tb_acia.sv $(SRC)
build/tb_acia_2m.vvp: tb_acia.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_acia.HALF=250 -o $@ tb_acia.sv $(SRC)

# The control port (z80r_ctl.sv): the program, at 7.4, 20 and 2 MHz; and the
# plain run, in which a system with every part removed is compared with a
# plain Z80 cycle by cycle
build/ctl_prog.hex: ctl_prog.z80
	mkdir -p build
	$(PYTHON) $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768
build/ctl_plain_prog.hex: ctl_plain_prog.z80
	mkdir -p build
	$(PYTHON) $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768
build/tb_ctl.vvp: tb_ctl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -o $@ tb_ctl.sv $(SRC)
build/tb_ctl_20m.vvp: tb_ctl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl.HALF=25 -o $@ tb_ctl.sv $(SRC)
build/tb_ctl_2m.vvp: tb_ctl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl.HALF=250 -o $@ tb_ctl.sv $(SRC)
build/tb_ctl_plain.vvp: tb_ctl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl.PLAIN=1 -o $@ tb_ctl.sv $(SRC)
build/tb_ctl_plain_20m.vvp: tb_ctl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl.PLAIN=1 -Ptb_ctl.HALF=25 -o $@ tb_ctl.sv $(SRC)
build/tb_ctl_plain_2m.vvp: tb_ctl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl.PLAIN=1 -Ptb_ctl.HALF=250 -o $@ tb_ctl.sv $(SRC)

# The flash settings of the control port: slot 0 with a header whose byte 12
# and flags 2 to 5 are set (or not), and an erased flash (tb_ctl_boot)
build/ctl_boot_prog.hex: ctl_boot_prog.z80
	mkdir -p build
	$(PYTHON) $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768
build/e000.bin:
	mkdir -p build
	printf 'm' > $@
CTLIMG = $(PYTHON) -I ../../tools/z80r_romimg.py --map 4000 --kb 16
build/ctl_boot_c0.memh: build/e000.bin $(ROMIMG)
	$(CTLIMG) build/e000.bin@E000 -o build/ctl_boot_c0.bin --memh $@
build/ctl_boot_c1.memh: build/e000.bin $(ROMIMG)
	$(CTLIMG) --ctl-hidden build/e000.bin@E000 -o build/ctl_boot_c1.bin --memh $@
build/ctl_boot_c2.memh: build/e000.bin $(ROMIMG)
	$(CTLIMG) --ovl-off build/e000.bin@E000 -o build/ctl_boot_c2.bin --memh $@
build/ctl_boot_c3.memh: build/e000.bin $(ROMIMG)
	$(CTLIMG) --ctl-base 30 build/e000.bin@E000 -o build/ctl_boot_c3.bin --memh $@
build/ctl_boot_c4.memh: build/e000.bin $(ROMIMG)
	$(CTLIMG) --no-acia build/e000.bin@E000 -o build/ctl_boot_c4.bin --memh $@
build/ctl_boot_c6.memh: build/e000.bin $(ROMIMG)
	$(CTLIMG) --mem2-off --dbg-locked build/e000.bin@E000 -o build/ctl_boot_c6.bin --memh $@
CTL_FLASH := build/ctl_boot_c0.memh build/ctl_boot_c1.memh build/ctl_boot_c2.memh build/ctl_boot_c3.memh build/ctl_boot_c4.memh build/ctl_boot_c6.memh
build/tb_ctl_boot0.vvp: tb_ctl_boot.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl_boot.CASE=0 -o $@ tb_ctl_boot.sv $(SRC)
build/tb_ctl_boot1.vvp: tb_ctl_boot.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl_boot.CASE=1 -o $@ tb_ctl_boot.sv $(SRC)
build/tb_ctl_boot2.vvp: tb_ctl_boot.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl_boot.CASE=2 -o $@ tb_ctl_boot.sv $(SRC)
build/tb_ctl_boot3.vvp: tb_ctl_boot.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl_boot.CASE=3 -o $@ tb_ctl_boot.sv $(SRC)
build/tb_ctl_boot4.vvp: tb_ctl_boot.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl_boot.CASE=4 -o $@ tb_ctl_boot.sv $(SRC)
build/tb_ctl_boot5.vvp: tb_ctl_boot.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl_boot.CASE=5 -o $@ tb_ctl_boot.sv $(SRC)
build/tb_ctl_boot6.vvp: tb_ctl_boot.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl_boot.CASE=6 -o $@ tb_ctl_boot.sv $(SRC)
build/tb_ctl_boot0_20m.vvp: tb_ctl_boot.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_ctl_boot.CASE=0 -Ptb_ctl_boot.HALF=25 -o $@ tb_ctl_boot.sv $(SRC)

# One bench, four builds: the program with bus requests, and the program with
# interrupts, each at 10 MHz (HALF = 50 ns) and at 4 MHz (HALF = 125 ns).
build/tb_pins.vvp: tb_pins.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -o $@ tb_pins.sv $(SRC)
build/tb_pins_irq.vvp: tb_pins.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_pins.INT_TEST=1 -o $@ tb_pins.sv $(SRC)
build/tb_pins_4m.vvp: tb_pins.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_pins.HALF=125 -o $@ tb_pins.sv $(SRC)
build/tb_pins_irq_4m.vvp: tb_pins.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_pins.INT_TEST=1 -Ptb_pins.HALF=125 -o $@ tb_pins.sv $(SRC)

# The same two programs with resets in the middle of the run, at 10 MHz.
build/tb_pins_rst.vvp: tb_pins.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_pins.RESET_TEST=1 -o $@ tb_pins.sv $(SRC)
build/tb_pins_irq_rst.vvp: tb_pins.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_pins.INT_TEST=1 -Ptb_pins.RESET_TEST=1 -o $@ tb_pins.sv $(SRC)

BENCHES := build/tb_pins.vvp build/tb_pins_irq.vvp build/tb_pins_4m.vvp build/tb_pins_irq_4m.vvp \
           build/tb_pins_rst.vvp build/tb_pins_irq_rst.vvp \
           build/tb_ovl.vvp build/tb_ovl_4m.vvp build/tb_ovl_noecho.vvp \
           build/tb_ovl_boot.vvp build/tb_ovl_boot3.vvp build/tb_ovl_blank.vvp \
           build/tb_ovl_badver.vvp build/tb_ovl_badkb.vvp \
           build/tb_acia.vvp build/tb_acia_20m.vvp build/tb_acia_2m.vvp \
           build/tb_ctl.vvp build/tb_ctl_20m.vvp build/tb_ctl_2m.vvp \
           build/tb_ctl_plain.vvp build/tb_ctl_plain_20m.vvp build/tb_ctl_plain_2m.vvp \
           build/tb_ctl_boot0.vvp build/tb_ctl_boot1.vvp build/tb_ctl_boot2.vvp build/tb_ctl_boot3.vvp build/tb_ctl_boot4.vvp build/tb_ctl_boot5.vvp build/tb_ctl_boot6.vvp build/tb_ctl_boot0_20m.vvp
$(BENCHES): | check-z80fpga $(MEMS)

# Each bench prints PASS or FAIL as its last line.  The target fails if a
# bench does not print PASS.
test: $(BENCHES) $(MEMS) build/busrq_prog.hex build/irq_prog.hex build/ovl_prog.hex \
      $(FLASH_FILES) build/acia_prog.hex build/ctl_prog.hex build/ctl_plain_prog.hex \
      build/ctl_boot_prog.hex $(CTL_FLASH)
	@fail=0; for b in $(BENCHES); do \
	  $(VVP) -n $$b > $$b.log 2>&1; \
	  grep -v "^VCD" $$b.log | tail -30; \
	  grep -q "^PASS" $$b.log || { echo "** $$b did not pass"; fail=1; }; \
	done; exit $$fail

# The core's unused outputs are left open on purpose (PINCONNECTEMPTY), and
# the registers of the pin stage have power-up values that the ECP5 loads with
# the configuration (PROCASSINIT).  On Windows the OSS CAD Suite's verilator
# wrapper does not run; call verilator_bin with VERILATOR_ROOT set instead.
lint: $(MEMS)
	verilator --lint-only -Wall -I$(CORE) --top-module z80r_bus \
	    -Wno-DECLFILENAME -Wno-UNUSEDSIGNAL -Wno-UNUSEDPARAM -Wno-MULTIDRIVEN \
	    -Wno-PINCONNECTEMPTY -Wno-PROCASSINIT \
	    $(SRC)

# Place and route with no pin locations (the LPF does not exist yet).  FREQ
# is the bus clock in MHz.
build/bus.json: $(SRC) $(MEMS)
	mkdir -p build
	yosys -q -p "read_verilog -sv -I $(CORE) $(SRC); synth_ecp5 -top z80r_bus -json $@" -l build/yosys.log

report: report-12k report-85k

report-%: build/bus.json
	@for s in $(SEEDS); do \
	  nextpnr-ecp5 --$* --package $(PACKAGE) --speed $(SPEED) \
	    --json build/bus.json --lpf-allow-unconstrained \
	    --freq $(FREQ) --seed $$s --timing-allow-fail \
	    --report build/report-$*-$$s.json \
	    -l build/nextpnr-$*-$$s.log >/dev/null 2>&1; \
	  echo "== $* seed $$s"; \
	  grep -E "Max frequency for clock|TRELLIS_COMB|TRELLIS_FF|DP16KD|TRELLIS_IO" build/nextpnr-$*-$$s.log | tail -8; \
	done

clean:
	rm -rf build $(MEMS)

.PHONY: all test lint report clean check-z80fpga
