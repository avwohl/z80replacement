# SPDX-License-Identifier: GPL-3.0-or-later
# The debug path of the module (docs/debugger.md) and its test bench.
#
#   mingw32-make test         -> tb_dbg at 10 MHz with a 6 MHz TCK, and at
#                                4 MHz with a 12.5 MHz TCK
#   mingw32-make test-bridge  -> GDB remote protocol through z80fpga's bridge
#                                (--vvp-jtag) against tb_dbg_cosim
#   mingw32-make test-udb80   -> a udb80 session through the bridge, against
#                                tb_dbg_cosim
#   mingw32-make test-gdb     -> a GDB session (z80 target) through the bridge,
#                                against tb_dbg_cosim
#   mingw32-make test-load    -> the RAM loader (tools/z80r_load.py) against
#                                tb_dbg_cosim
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
SRC     := $(CORE)/z80_alu.sv $(CORE)/z80_core.sv \
           $(SOC)/dbg_uart.sv $(SOC)/dbg_jtag_link.sv $(SOC)/dbg_unit.sv \
           $(SOC)/z80_mmu.sv $(BUS)/z80r_pins.sv $(BUS)/z80r_ovl.sv $(BUS)/z80r_boot.sv $(BUS)/z80r_acia.sv $(BUS)/z80r_ctl.sv \
           $(BUS)/z80r_afifo.sv $(BUS)/z80r_mem2.sv $(BUS)/z80r_bus.sv \
           z80r_er1.sv z80r_dbg_mem.sv
IVERILOG ?= iverilog
VVP     ?= vvp

all: test

check-z80fpga:
	@$(PYTHON) -I ../check_z80fpga.py "$(Z80FPGA)" "$(Z80FPGA_MIN)"

z80_ucode.mem: $(CORE)/z80_ucode.mem | check-z80fpga
	cp $< $@
z80_dispatch.mem: $(CORE)/z80_dispatch.mem | check-z80fpga
	cp $< $@
MEMS := z80_ucode.mem z80_dispatch.mem

build/dbg_prog.hex: dbg_prog.z80
	mkdir -p build
	$(PYTHON) -I $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768

build/tb_dbg.vvp: tb_dbg.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -o $@ tb_dbg.sv $(SRC)
build/tb_dbg_4m.vvp: tb_dbg.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_dbg.HALF=125 -Ptb_dbg.TCKH=40.0 -o $@ tb_dbg.sv $(SRC)

# The debug unit under the control port: Z80 code removes it, a reset gives it back
build/dbg_ctl_prog.hex: dbg_ctl_prog.z80
	mkdir -p build
	$(PYTHON) -I $(Z80FPGA)/tools/zasm.py $< -o $@ --size 32768
build/tb_dbg_ctl.vvp: tb_dbg_ctl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -o $@ tb_dbg_ctl.sv $(SRC)
build/tb_dbg_ctl_4m.vvp: tb_dbg_ctl.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -Ptb_dbg_ctl.HALF=125 -Ptb_dbg_ctl.TCKH=40.0 -o $@ tb_dbg_ctl.sv $(SRC)

BENCHES := build/tb_dbg.vvp build/tb_dbg_4m.vvp build/tb_dbg_ctl.vvp build/tb_dbg_ctl_4m.vvp
$(BENCHES) build/tb_dbg_cosim.vvp build/tb_dbg_cosim_ovl.vvp build/tb_dbg_cosim_ctl.vvp: | check-z80fpga $(MEMS)

# The cosim server for z80fpga's bridge (--vvp-jtag).  The bridge starts vvp
# in the z80fpga folder, so the bench gets this folder as an absolute path:
# the Windows form (C:/...) under MSYS, because vvp is a native program.
HERE := $(shell pwd -W 2>/dev/null || pwd)
build/tb_dbg_cosim.vvp: tb_dbg_cosim.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -DDBG_DIR='"$(HERE)"' -o $@ tb_dbg_cosim.sv $(SRC)

# The same cosim with memory mode 1: pages A and B (A000H to BFFFH) internal
# ROM, page C internal RAM
build/tb_dbg_cosim_ovl.vvp: tb_dbg_cosim.sv $(SRC)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -DDBG_DIR='"$(HERE)"' -Ptb_dbg_cosim.OVL_MAP=7168 \
	    -Ptb_dbg_cosim.OVL_RO=3072 -o $@ tb_dbg_cosim.sv $(SRC)

# The same cosim with the control port: Z80 code removes the debug unit
build/tb_dbg_cosim_ctl.vvp: tb_dbg_cosim.sv $(SRC) | check-z80fpga $(MEMS)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -DDBG_DIR='"$(HERE)"' -Ptb_dbg_cosim.CTL=1 -o $@ tb_dbg_cosim.sv $(SRC)

# The same cosim with memory mode 2: the SRAM side and the model of the SRAM
# from ../sram
SRAM    := ../sram
SRAM_SRC := $(SRAM)/z80r_mem2_sram.sv $(SRAM)/sram_model.sv
build/tb_dbg_cosim_mem2.vvp: tb_dbg_cosim.sv $(SRC) $(SRAM_SRC) | check-z80fpga $(MEMS)
	mkdir -p build
	$(IVERILOG) -g2012 -I $(CORE) -DDBG_DIR='"$(HERE)"' -Ptb_dbg_cosim.MEM2=1 -o $@ tb_dbg_cosim.sv \
	    $(SRC) $(SRAM_SRC)

# GDB remote protocol through the bridge, against the cosim
cosim: build/tb_dbg_cosim.vvp build/tb_dbg_cosim_ovl.vvp build/tb_dbg_cosim_mem2.vvp build/tb_dbg_cosim_ctl.vvp build/dbg_prog.hex $(MEMS)
test-bridge: cosim
	Z80FPGA=$(Z80FPGA) $(PYTHON) -I test_bridge.py

# udb80 through the bridge, against the cosim (needs um80 0.4.2 or later)
test-udb80: cosim
	Z80FPGA=$(Z80FPGA) $(PYTHON) -I test_udb80.py

# GDB through the bridge, against the cosim (a GDB with the z80 target, and
# um80 0.4.2 or later for dbg2elf)
test-gdb: cosim
	Z80FPGA=$(Z80FPGA) $(PYTHON) -I test_gdb.py

# The RAM loader against the cosim
test-load: cosim
	Z80FPGA=$(Z80FPGA) $(PYTHON) -I test_load.py

# Each bench prints PASS or FAIL as its last line.  The target fails if a
# bench does not print PASS.
test: $(BENCHES) $(MEMS) build/dbg_prog.hex build/dbg_ctl_prog.hex
	@fail=0; for b in $(BENCHES); do \
	  $(VVP) -n $$b > $$b.log 2>&1; \
	  grep -v "^VCD" $$b.log | tail -25; \
	  grep -q "^PASS" $$b.log || { echo "** $$b did not pass"; fail=1; }; \
	done; exit $$fail

clean:
	rm -rf build $(MEMS)

.PHONY: all test clean check-z80fpga cosim test-bridge test-udb80 test-gdb test-load
