// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The emergency bitstream of the safe mode (docs/recovery.md, level 3), without
// the JTAGG primitive (z80r_safe.sv has the primitive, so a simulator can test
// this module).  The port list is that of z80r_top, so the same LPF applies.
//
// The bitstream does nothing to the bus:
//   - The four translator /OE pins are high: the 74LVC4245A are off and the
//     host bus is high impedance.  The DIR pins are high (A to B), so a
//     translator that is on would not drive the bus.
//   - The FPGA side of the bus has constant values: address 0, strobes high,
//     the data pins are inputs (see below).
//   - The SRAM is deselected (CE#, OE#, /WE high, data pins high impedance).
//   - The configuration flash is not used: /CS is high, the data balls float,
//     so the SPI pass-through of the JTAG port reaches the flash (level 2).
//   - There is no Z80 core and no debug unit.
//
// The JTAG port stays on (it is a dedicated port).  The user register ER1
// returns the 64 bit identification ID_SAFE, so a scan of ER1 can tell the
// emergency bitstream from the normal one.  The two LEDs blink in turn
// (about 1.5 Hz on the 25 MHz clock), so a person can see the safe mode.

module z80r_safe_core #(
    parameter logic [63:0] ID_SAFE = 64'h5A38304553414645   // "Z80ESAFE"
) (
    input  logic        clk,
    input  logic        reset_n,
    input  logic        wait_n,
    input  logic        int_n,
    input  logic        nmi_n,
    input  logic        busrq_n,
    output logic [15:0] a,
    input  wire   [7:0] d,
    output logic        mreq_n,
    output logic        iorq_n,
    output logic        rd_n,
    output logic        wr_n,
    output logic        m1_n,
    output logic        rfsh_n,
    output logic        halt_n,
    output logic        busak_n,
    output logic        adir,
    output logic        aoe_n,
    output logic        ddir,
    output logic        doe_n,
    output logic        coe_n,
    output logic        soe_n,
    output logic  [1:0] led,
    input  logic        clk25,
    input  logic        uart_rx,
    output logic        uart_tx,
    input  logic        core_rst_n,
    input  wire   [3:0] flash_d,
    output logic        flash_cs_n,
    output logic [20:0] sram_a,
    input  wire   [7:0] sram_d,
    output logic        sram_ce_n,
    output logic        sram_oe_n,
    output logic        sram_we_n,
    // the outputs of JTAGG (ER1) and TDO of ER1
    input  logic        jt_tck,
    input  logic        jt_ce1,
    input  logic        jt_shift,
    input  logic        jt_tdi,
    output logic        jt_tdo1
);

  // the translators off, pointing toward the FPGA
  assign aoe_n = 1'b1;
  assign doe_n = 1'b1;
  assign coe_n = 1'b1;
  assign soe_n = 1'b1;
  assign adir  = 1'b1;
  assign ddir  = 1'b1;

  // the FPGA side of the bus: constant.  The data balls of the bus, of the
  // SRAM and of the flash are input ports with no driver.  Do not write
  // "assign d = 8'hzz": yosys makes a BIDIR pad with T not connected and
  // nextpnr then drives the ball low.  check_safe_pins.py checks the result.
  assign a       = 16'h0000;
  assign mreq_n  = 1'b1;
  assign iorq_n  = 1'b1;
  assign rd_n    = 1'b1;
  assign wr_n    = 1'b1;
  assign m1_n    = 1'b1;
  assign rfsh_n  = 1'b1;
  assign halt_n  = 1'b1;
  assign busak_n = 1'b1;

  // the SRAM deselected
  assign sram_a    = '0;
  assign sram_ce_n = 1'b1;
  assign sram_oe_n = 1'b1;
  assign sram_we_n = 1'b1;

  // the configuration flash: the JTAG pass-through has it
  assign flash_cs_n = 1'b1;

  // no console link
  assign uart_tx = 1'b1;

  // the LEDs: blink in turn
  logic [23:0] cnt = '0;
  always_ff @(posedge clk25) cnt <= cnt + 24'd1;
  assign led = {cnt[23], !cnt[23]};

  // ER1: load ID_SAFE in Capture-DR, shift it out (least significant bit
  // first) in Shift-DR
  logic [63:0] id_sr = ID_SAFE;
  always_ff @(posedge jt_tck) begin
    if (jt_ce1 && !jt_shift)     id_sr <= ID_SAFE;
    else if (jt_ce1 && jt_shift) id_sr <= {jt_tdi, id_sr[63:1]};
  end
  assign jt_tdo1 = id_sr[0];

  // the inputs that the bitstream does not use
  logic unused;
  assign unused = &{1'b0, d, sram_d, flash_d, clk, reset_n, wait_n, int_n, nmi_n, busrq_n, uart_rx, core_rst_n};

endmodule
