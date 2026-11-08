# SPDX-License-Identifier: GPL-3.0-or-later
# The DDR3L controller of memory mode 2 (docs/ddr3.md).
#
#   mingw32-make core   -> build/litedram/gateware/litedram_core.v, from
#                          litedram_ecp5.yml with litedram_gen
#   mingw32-make test   -> against the simulation core: tb_native.sv (the
#                          native port), tb_dram_init.sv (the init sequencer)
#                          and tb_mem2.sv (memory mode 2 with the Z80 core, at
#                          10, 4 and 20 MHz, and with a 1 KB cache)
#   mingw32-make fit    -> place and route of ddr_fit.sv (the core on the
#                          DDR3L balls of z80r_mg285.lpf) on the LFE5U-85F
#
# litedram_gen is LiteDRAM 2024.12 with LiteX 2024.12 and Migen 0.10.0, in a
# Python venv (docs/ddr3.md, "Tools").  LITEDRAM_GEN is its path.  Source
# ../../../z80fpga/tools/ossenv.sh first for yosys and nextpnr.

SHELL        := /bin/sh
LITEDRAM_GEN ?= /c/temp/tools/litex-venv/Scripts/litedram_gen
Z80FPGA      ?= ../../../z80fpga
Z80FPGA_MIN  := 0.2.1
CORE         := $(Z80FPGA)/rtl/core
BUS          := ../bus
# the Z80 side of memory mode 2, for tb_mem2
Z80_SRC      := $(CORE)/z80_alu.sv $(CORE)/z80_core.sv $(Z80FPGA)/rtl/soc/z80_mmu.sv \
                $(BUS)/z80r_pins.sv $(BUS)/z80r_ovl.sv $(BUS)/z80r_boot.sv $(BUS)/z80r_acia.sv \
                $(BUS)/z80r_afifo.sv $(BUS)/z80r_mem2.sv $(BUS)/z80r_bus.sv
CORE_V       := build/litedram/gateware/litedram_core.v
LPF          := ../top/z80r_mg285.lpf
SEEDS        ?= 1 2

all: fit

# The generator writes UTF-8, so Python must not use the Windows code page.
# fix_core.py then patches the Verilog for yosys and nextpnr (see its header).
PYTHON  ?= $(shell python3 -c "" >/dev/null 2>&1 && echo python3 || echo python)
core: $(CORE_V)
$(CORE_V): litedram_ecp5.yml fix_core.py
	PYTHONUTF8=1 $(LITEDRAM_GEN) litedram_ecp5.yml --output-dir build/litedram --name litedram_core
	$(PYTHON) -I fix_core.py $@

# The simulation core: a model of the PHY and the DRAM in place of the ECP5
# primitives.  The generator stops on the missing pythondata-misc-tapcfg
# after it writes the Verilog, so the rule checks for the file, not the exit
# code.  The model holds all of the 256 MB in 8 arrays of 2M words; the copy
# for iverilog keeps 64K words in each bank (8 MB in all).
SIM_V   := build/litedram_sim/gateware/litedram_sim.v
SIM_SMALL := build/litedram_sim_small.v
sim-core: $(SIM_SMALL)
$(SIM_SMALL): litedram_ecp5.yml fix_core.py
	-PYTHONUTF8=1 $(LITEDRAM_GEN) litedram_ecp5.yml --sim --output-dir build/litedram_sim \
	    --name litedram_sim >build/litedram_sim.log 2>&1
	test -s $(SIM_V)
	cp $(SIM_V) build/litedram_sim_fixed.v
	$(PYTHON) -I fix_core.py --sim build/litedram_sim_fixed.v
	sed -e 's/\[0:2097151\]/[0:65535]/' build/litedram_sim_fixed.v > $@
	test $$(grep -c '\[0:65535\]' $@) -eq 8

# The native user port of the simulation core: init, writes, reads
IVERILOG ?= iverilog
VVP      ?= vvp
build/tb_native.vvp: tb_native.sv $(SIM_SMALL)
	$(IVERILOG) -g2012 -o $@ tb_native.sv $(SIM_SMALL)

# The programs of the init sequencer (make_init.py): for the hardware core
# with the leveling, and for the simulation core with none, and with the
# leveling at a PHY address that tb_dram_init.sv models
GEN_HW  := build/litedram/software/include/generated
GEN_SIM := build/litedram_sim/software/include/generated
build/init_hw.memh: $(CORE_V) make_init.py
	$(PYTHON) -I make_init.py $(GEN_HW) -o $@ --level
build/init_sim.memh: $(SIM_SMALL) make_init.py
	$(PYTHON) -I make_init.py $(GEN_SIM) -o $@
build/init_sim_lvl.memh: $(SIM_SMALL) make_init.py
	$(PYTHON) -I make_init.py $(GEN_SIM) -o $@ --level --phy-base 1800

# The init sequencer: no leveling (0), the leveling (1), a lane with no good
# setting (2)
INIT_BENCHES := build/tb_dram_init_0.vvp build/tb_dram_init_1.vvp build/tb_dram_init_2.vvp
build/tb_dram_init_%.vvp: tb_dram_init.sv z80r_dram_init.sv $(SIM_SMALL)
	$(IVERILOG) -g2012 -Ptb_dram_init.LEVEL=$* -o $@ tb_dram_init.sv z80r_dram_init.sv $(SIM_SMALL)

# Memory mode 2: the Z80 core, the cache, the DRAM side and the simulation
# core.  The init program has short delays (--delay-div): the DRAM model does
# not check the init timing.
check-z80fpga:
	@$(PYTHON) -I ../check_z80fpga.py "$(Z80FPGA)" "$(Z80FPGA_MIN)"
z80_ucode.mem: $(CORE)/z80_ucode.mem | check-z80fpga
	cp $< $@
z80_dispatch.mem: $(CORE)/z80_dispatch.mem | check-z80fpga
	cp $< $@
MEMS := z80_ucode.mem z80_dispatch.mem
build/init_sim_fast.memh: $(SIM_SMALL) make_init.py
	$(PYTHON) -I make_init.py $(GEN_SIM) -o $@ --delay-div 1000
build/mem2_prog.hex: mem2_prog.z80
	$(PYTHON) -I $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768
MEM2_DEPS := tb_mem2.sv z80r_mem2_dram.sv z80r_dram_init.sv $(SIM_SMALL) $(Z80_SRC)
MEM2_CMD   = $(IVERILOG) -g2012 -I $(CORE) $(1) -o $@ tb_mem2.sv z80r_mem2_dram.sv z80r_dram_init.sv $(SIM_SMALL) $(Z80_SRC)
build/tb_mem2.vvp: $(MEM2_DEPS)
	$(call MEM2_CMD,)
build/tb_mem2_4m.vvp: $(MEM2_DEPS)
	$(call MEM2_CMD,-Ptb_mem2.HALF=125)
build/tb_mem2_20m.vvp: $(MEM2_DEPS)
	$(call MEM2_CMD,-Ptb_mem2.HALF=25)
build/tb_mem2_1k.vvp: $(MEM2_DEPS)
	$(call MEM2_CMD,-Ptb_mem2.LINES=64)
# The boot copy into the DRAM: a 4 KB slot of mem2_prog for mode 2, and an
# init that lasts longer than the start wait of the copy
build/init_sim_slow.memh: $(SIM_SMALL) make_init.py
	$(PYTHON) -I make_init.py $(GEN_SIM) -o $@ --delay-div 100
build/mem2_prog.bin: mem2_prog.z80
	$(PYTHON) -I $(Z80FPGA)/tools/zasm.py $< -o $@ --bin
build/mem2_slot.memh: build/mem2_prog.bin ../../tools/z80r_romimg.py ../../tools/z80r_load.py
	$(PYTHON) -I ../../tools/z80r_romimg.py --mode2 build/mem2_prog.bin --rom-kb 4 --acia-base 90 \
	    -o build/mem2_slot.bin --memh $@
build/tb_mem2_boot.vvp: $(MEM2_DEPS)
	$(call MEM2_CMD,-Ptb_mem2.BOOT=1)
MEM2_BENCHES := build/tb_mem2.vvp build/tb_mem2_4m.vvp build/tb_mem2_20m.vvp build/tb_mem2_1k.vvp \
                build/tb_mem2_boot.vvp
$(MEM2_BENCHES): | check-z80fpga $(MEMS)

BENCHES := build/tb_native.vvp $(INIT_BENCHES) $(MEM2_BENCHES)
test: $(BENCHES) build/init_sim.memh build/init_sim_lvl.memh build/init_sim_fast.memh \
      build/init_sim_slow.memh build/mem2_prog.hex build/mem2_slot.memh $(MEMS)
	@fail=0; for b in $(BENCHES); do \
	  $(VVP) -n $$b > $$b.log 2>&1; \
	  grep -v "^VCD" $$b.log | grep -E "^tb_|FAIL|PASS"; \
	  grep -q "^PASS" $$b.log || { echo "** $$b did not pass"; fail=1; }; \
	done; exit $$fail

# The sequencer alone through yosys, with the program of the hardware core
synth-init: build/init_hw.memh
	yosys -q -p "read_verilog -defer -sv -DSYNTHESIS z80r_dram_init.sv; chparam -set PROG \"build/init_hw.memh\" z80r_dram_init; synth_ecp5 -top z80r_dram_init" -l build/yosys-init.log
	grep -E "LUT4|TRELLIS_FF|DP16KD" build/yosys-init.log | tail -4

build/ddr_fit.json: ddr_fit.sv $(CORE_V)
	yosys -q -p "read_verilog $(CORE_V); read_verilog -sv ddr_fit.sv; synth_ecp5 -top ddr_fit -json $@" -l build/yosys-fit.log

fit: build/ddr_fit.json $(LPF)
	@for s in $(SEEDS); do \
	  nextpnr-ecp5 --85k --package CSFBGA285 --speed 6 --json build/ddr_fit.json \
	    --lpf $(LPF) --lpf-allow-unconstrained --seed $$s --timing-allow-fail \
	    -l build/nextpnr-fit-$$s.log >/dev/null 2>&1; \
	  echo "== 85k seed $$s"; \
	  grep -E "Max frequency for clock|TRELLIS_COMB:|TRELLIS_FF:|DP16KD:|EHXPLLL:|DQSBUFM:|ERROR" build/nextpnr-fit-$$s.log | tail -12; \
	done

clean:
	rm -rf build $(MEMS)

.PHONY: all core sim-core test synth-init fit clean check-z80fpga
