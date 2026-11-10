# SPDX-License-Identifier: GPL-3.0-or-later
# The SRAM side of memory mode 2: a 2 MB asynchronous SRAM (ISSI
# IS61WV20488FBLL-10BLI, 2M x 8, 10 ns; until 10 November 2026 the
# IS62WV20488FBLL-45BLI, 45 ns) on the pins sram_* of z80r_mg285.lpf.
#
#   mingw32-make test   -> tb_sram.sv (the controller alone, with the model of
#                          the SRAM and its pad delays), then tb_sram with
#                          RD_CYC = 1, which must FAIL (the data of the SRAM is
#                          not there after 40 ns: a test of the test), then
#                          tb_mem2.sv (memory mode 2 with the Z80 core, at 10,
#                          4 and 20 MHz, with a 1 KB cache, and with the boot
#                          copy)
#   mingw32-make synth  -> yosys synth_ecp5 of the controller alone
#
# Source ../../../z80fpga/tools/ossenv.sh first for iverilog and yosys.
# yosys on Windows does not read MSYS paths, so every path here is relative.

SHELL        := /bin/sh
PYTHON       ?= $(shell python3 -c "" >/dev/null 2>&1 && echo python3 || echo python)
Z80FPGA      ?= ../../../z80fpga
Z80FPGA_MIN  := 0.2.1
CORE         := $(Z80FPGA)/rtl/core
BUS          := ../bus
IVERILOG     ?= iverilog
VVP          ?= vvp
# the Z80 side of memory mode 2, for tb_mem2
Z80_SRC      := $(CORE)/z80_alu.sv $(CORE)/z80_core.sv $(Z80FPGA)/rtl/soc/z80_mmu.sv \
                $(BUS)/z80r_pins.sv $(BUS)/z80r_ovl.sv $(BUS)/z80r_boot.sv $(BUS)/z80r_acia.sv $(BUS)/z80r_ctl.sv \
                $(BUS)/z80r_afifo.sv $(BUS)/z80r_mem2.sv $(BUS)/z80r_bus.sv
SRAM_SRC     := z80r_mem2_sram.sv sram_model.sv

all: test

check-z80fpga:
	@$(PYTHON) -I ../check_z80fpga.py "$(Z80FPGA)" "$(Z80FPGA_MIN)"
z80_ucode.mem: $(CORE)/z80_ucode.mem | check-z80fpga
	cp $< $@
z80_dispatch.mem: $(CORE)/z80_dispatch.mem | check-z80fpga
	cp $< $@
MEMS := z80_ucode.mem z80_dispatch.mem

# The controller alone
build/tb_sram.vvp: tb_sram.sv $(SRAM_SRC) $(BUS)/z80r_afifo.sv
	mkdir -p build
	$(IVERILOG) -g2012 -o $@ tb_sram.sv $(SRAM_SRC) $(BUS)/z80r_afifo.sv
build/tb_sram_rd1.vvp: tb_sram.sv $(SRAM_SRC) $(BUS)/z80r_afifo.sv
	mkdir -p build
	$(IVERILOG) -g2012 -Ptb_sram.RD_CYC=1 -o $@ tb_sram.sv $(SRAM_SRC) $(BUS)/z80r_afifo.sv

# Memory mode 2: the Z80 core, the cache, the SRAM side and the model
build/mem2_prog.hex: mem2_prog.z80
	mkdir -p build
	$(PYTHON) -I $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768
build/mem2_prog.bin: mem2_prog.z80
	mkdir -p build
	$(PYTHON) -I $(Z80FPGA)/tools/zasm.py $< -o $@ --bin
build/mem2_slot.memh: build/mem2_prog.bin ../../tools/z80r_romimg.py ../../tools/z80r_load.py
	$(PYTHON) -I ../../tools/z80r_romimg.py --mode2 build/mem2_prog.bin --rom-kb 4 --acia-base 90 \
	    -o build/mem2_slot.bin --memh $@
MEM2_DEPS := tb_mem2.sv $(SRAM_SRC) $(Z80_SRC)
MEM2_CMD   = $(IVERILOG) -g2012 -I $(CORE) $(1) -o $@ tb_mem2.sv $(SRAM_SRC) $(Z80_SRC)
build/tb_mem2.vvp: $(MEM2_DEPS)
	mkdir -p build
	$(call MEM2_CMD,)
build/tb_mem2_4m.vvp: $(MEM2_DEPS)
	$(call MEM2_CMD,-Ptb_mem2.HALF=125)
build/tb_mem2_20m.vvp: $(MEM2_DEPS)
	$(call MEM2_CMD,-Ptb_mem2.HALF=25)
build/tb_mem2_1k.vvp: $(MEM2_DEPS)
	$(call MEM2_CMD,-Ptb_mem2.LINES=64)
build/tb_mem2_boot.vvp: $(MEM2_DEPS)
	$(call MEM2_CMD,-Ptb_mem2.BOOT=1)
# Mode 2 under the control port: off and on again, at 10 MHz, 4 MHz, 20 MHz
# and with the 1 KB cache
build/mem2_ctl_prog.hex: mem2_ctl_prog.z80
	mkdir -p build
	$(PYTHON) -I $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768
MEM2C_DEPS := tb_mem2_ctl.sv $(SRAM_SRC) $(Z80_SRC)
MEM2C_CMD   = $(IVERILOG) -g2012 -I $(CORE) $(1) -o $@ tb_mem2_ctl.sv $(SRAM_SRC) $(Z80_SRC)
build/tb_mem2_ctl.vvp: $(MEM2C_DEPS)
	mkdir -p build
	$(call MEM2C_CMD,)
build/tb_mem2_ctl_4m.vvp: $(MEM2C_DEPS)
	$(call MEM2C_CMD,-Ptb_mem2_ctl.HALF=125)
build/tb_mem2_ctl_20m.vvp: $(MEM2C_DEPS)
	$(call MEM2C_CMD,-Ptb_mem2_ctl.HALF=25)
build/tb_mem2_ctl_1k.vvp: $(MEM2C_DEPS)
	$(call MEM2C_CMD,-Ptb_mem2_ctl.LINES=64)
MEM2_BENCHES := build/tb_mem2.vvp build/tb_mem2_4m.vvp build/tb_mem2_20m.vvp build/tb_mem2_1k.vvp \
                build/tb_mem2_boot.vvp build/tb_mem2_ctl.vvp build/tb_mem2_ctl_4m.vvp \
                build/tb_mem2_ctl_20m.vvp build/tb_mem2_ctl_1k.vvp
$(MEM2_BENCHES): | check-z80fpga $(MEMS)

BENCHES := build/tb_sram.vvp $(MEM2_BENCHES)
test: $(BENCHES) build/tb_sram_rd1.vvp build/mem2_prog.hex build/mem2_ctl_prog.hex build/mem2_slot.memh $(MEMS)
	@fail=0; for b in $(BENCHES); do \
	  $(VVP) -n $$b > $$b.log 2>&1; \
	  grep -v "^VCD" $$b.log | grep -E "^tb_|FAIL|PASS"; \
	  grep -q "^PASS" $$b.log || { echo "** $$b did not pass"; fail=1; }; \
	done; \
	$(VVP) -n build/tb_sram_rd1.vvp > build/tb_sram_rd1.vvp.log 2>&1; \
	if grep -q "^PASS" build/tb_sram_rd1.vvp.log || ! grep -q "^FAIL" build/tb_sram_rd1.vvp.log; then \
	  echo "** the negative test (RD_CYC 1) did not fail"; fail=1; \
	else echo "negative test (RD_CYC 1): FAIL as expected"; fi; \
	exit $$fail

# The controller alone through yosys
synth:
	mkdir -p build
	yosys -q -p "read_verilog -sv z80r_mem2_sram.sv $(BUS)/z80r_afifo.sv; synth_ecp5 -top z80r_mem2_sram" -l build/yosys-sram.log
	grep -E "LUT4|TRELLIS_FF|DP16KD|TRELLIS_IO" build/yosys-sram.log | tail -5

clean:
	rm -rf build $(MEMS)

.PHONY: all test synth clean check-z80fpga
