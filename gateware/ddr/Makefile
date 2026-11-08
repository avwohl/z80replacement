# SPDX-License-Identifier: GPL-3.0-or-later
# The DDR3L controller of memory mode 2 (docs/ddr3.md).
#
#   mingw32-make core   -> build/litedram/gateware/litedram_core.v, from
#                          litedram_ecp5.yml with litedram_gen
#   mingw32-make test   -> tb_native.sv against the simulation core
#   mingw32-make fit    -> place and route of ddr_fit.sv (the core on the
#                          DDR3L balls of z80r_mg285.lpf) on the LFE5U-85F
#
# litedram_gen is LiteDRAM 2024.12 with LiteX 2024.12 and Migen 0.10.0, in a
# Python venv (docs/ddr3.md, "Tools").  LITEDRAM_GEN is its path.  Source
# ../../../z80fpga/tools/ossenv.sh first for yosys and nextpnr.

SHELL        := /bin/sh
LITEDRAM_GEN ?= /c/temp/tools/litex-venv/Scripts/litedram_gen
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
test: build/tb_native.vvp
	@$(VVP) -n build/tb_native.vvp > build/tb_native.log 2>&1; \
	  grep -v "^VCD" build/tb_native.log | tail -6; grep -q "^PASS" build/tb_native.log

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
	rm -rf build

.PHONY: all core sim-core test fit clean
