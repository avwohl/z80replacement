// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The top level of the emergency bitstream (docs/safe_bitstream.md): the
// JTAGG primitive and z80r_safe_core.  The port list is that of z80r_top.
// The TAP pins are dedicated balls, so the TCK, TMS, TDI and TDO of JTAGG
// are not connected here.

module z80r_safe (
    input  logic        clk,
    input  logic        reset_n,
    input  logic        wait_n,
    input  logic        int_n,
    input  logic        nmi_n,
    input  logic        busrq_n,
    output logic [15:0] a,
    inout  wire   [7:0] d,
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
    inout  wire   [3:0] flash_d,
    output logic        flash_cs_n,
    output logic [20:0] sram_a,
    inout  wire   [7:0] sram_d,
    output logic        sram_ce_n,
    output logic        sram_oe_n,
    output logic        sram_we_n
);

  logic jt_tck, jt_tdi, jt_ce1, jt_shift, jt_tdo1;

  JTAGG #(.ER1 ("ENABLED"), .ER2 ("DISABLED")) u_jtagg (
      .JTCK (jt_tck), .JTDI (jt_tdi), .JCE1 (jt_ce1), .JCE2 (),
      .JSHIFT (jt_shift), .JUPDATE (), .JRSTN (),
      .JRTI1 (), .JRTI2 (), .JTDO1 (jt_tdo1), .JTDO2 (1'b0)
  );

  z80r_safe_core u_core (.*);

endmodule
