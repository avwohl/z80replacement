// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Timing wrapper for `mingw32-make timing`: nextpnr reports only the worst
// path between two clock domains.  This wrapper keeps one group of pins
// (GROUP) on the bus clock and moves every other pin through a register on
// the 25 MHz clock, so that the paths of the other pins belong to another
// domain.  Each build then reports the worst path of one group.  The logic of
// z80r_top does not change.  Not for a bitstream.
//
//   GROUP 0: a          1: mreq_n iorq_n rd_n wr_n   2: m1_n rfsh_n halt_n busak_n
//         3: d (output) 4: aoe_n coe_n ddir           5: wait_n int_n nmi_n busrq_n reset_n
//         6: d (input)

// DEBUG is that of z80r_top: 1 adds the debug unit on JTAGG ER1, as in the
// bitstream.
module z80r_time #(parameter int GROUP = 0, parameter bit DEBUG = 1'b1,
                   parameter logic [15:0] OVL_MAP = 16'h0000,
                   parameter logic [15:0] OVL_RO = 16'h0000,
                   parameter int OVL_KB = 16) (
    input  logic        clk,
    input  logic        clk25,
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
    output logic  [1:0] led
);

  // inputs: direct, or through a clk25 register
  logic [4:0] ci, ci_r;
  logic [7:0] di, di_r;
  always_ff @(posedge clk25) begin
    ci_r <= {reset_n, wait_n, int_n, nmi_n, busrq_n};
    di_r <= d;
  end
  assign ci = (GROUP == 5) ? {reset_n, wait_n, int_n, nmi_n, busrq_n} : ci_r;
  assign di = (GROUP == 6) ? d : di_r;

  logic [15:0] t_a;
  logic  [7:0] t_dout;
  logic        t_drive, t_mreq, t_iorq, t_rd, t_wr, t_m1, t_rfsh, t_halt, t_busak;
  logic        t_aoe, t_coe;

  logic jt_tck, jt_tdi, jt_ce1, jt_shift, jt_update, jt_rstn, jt_tdo1;
  generate
    if (DEBUG) begin : g_jtagg
      JTAGG #(.ER1 ("ENABLED"), .ER2 ("ENABLED")) u_jtagg (
          .JTCK (jt_tck), .JTDI (jt_tdi), .JCE1 (jt_ce1), .JCE2 (),
          .JSHIFT (jt_shift), .JUPDATE (jt_update), .JRSTN (jt_rstn),
          .JRTI1 (), .JRTI2 (), .JTDO1 (jt_tdo1), .JTDO2 (1'b0)
      );
    end else begin : g_nojtagg
      assign jt_tck = 1'b0;  assign jt_tdi = 1'b0;  assign jt_ce1 = 1'b0;
      assign jt_shift = 1'b0;  assign jt_update = 1'b0;  assign jt_rstn = 1'b1;
    end
  endgenerate
  z80r_bus #(.DEBUG (DEBUG), .OVL_MAP (OVL_MAP), .OVL_RO (OVL_RO), .OVL_KB (OVL_KB)) u_bus (
      .clk (clk), .reset_n (ci[4]), .wait_n (ci[3]), .int_n (ci[2]),
      .nmi_n (ci[1]), .busrq_n (ci[0]), .d_in (di),
      .a (t_a), .d_out (t_dout), .d_drive (t_drive),
      .mreq_n (t_mreq), .iorq_n (t_iorq), .rd_n (t_rd), .wr_n (t_wr),
      .m1_n (t_m1), .rfsh_n (t_rfsh), .halt_n (t_halt), .busak_n (t_busak),
      .aoe_n (t_aoe), .coe_n (t_coe), .jt_tck (jt_tck), .jt_tdi (jt_tdi), .jt_ce1 (jt_ce1), .jt_shift (jt_shift),
      .jt_update (jt_update), .jt_rstn (jt_rstn), .jt_tdo1 (jt_tdo1), .dbg_stopped ()
  );

  // outputs: direct, or through a clk25 register
  logic [15:0] r_a;
  logic  [7:0] r_dout;
  logic        r_drive, r_mreq, r_iorq, r_rd, r_wr, r_m1, r_rfsh, r_halt, r_busak;
  logic        r_aoe, r_coe;
  always_ff @(posedge clk25) begin
    r_a <= t_a; r_dout <= t_dout; r_drive <= t_drive;
    r_mreq <= t_mreq; r_iorq <= t_iorq; r_rd <= t_rd; r_wr <= t_wr;
    r_m1 <= t_m1; r_rfsh <= t_rfsh; r_halt <= t_halt; r_busak <= t_busak;
    r_aoe <= t_aoe; r_coe <= t_coe;
  end
  assign a       = (GROUP == 0) ? t_a : r_a;
  assign mreq_n  = (GROUP == 1) ? t_mreq : r_mreq;
  assign iorq_n  = (GROUP == 1) ? t_iorq : r_iorq;
  assign rd_n    = (GROUP == 1) ? t_rd : r_rd;
  assign wr_n    = (GROUP == 1) ? t_wr : r_wr;
  assign m1_n    = (GROUP == 2) ? t_m1 : r_m1;
  assign rfsh_n  = (GROUP == 2) ? t_rfsh : r_rfsh;
  assign halt_n  = (GROUP == 2) ? t_halt : r_halt;
  assign busak_n = (GROUP == 2) ? t_busak : r_busak;
  assign aoe_n   = (GROUP == 4) ? t_aoe : r_aoe;
  assign coe_n   = (GROUP == 4) ? t_coe : r_coe;
  assign ddir    = !((GROUP == 4) ? t_drive : r_drive);   // 0: toward the bus
  assign d       = ((GROUP == 3) ? t_drive : r_drive) ? ((GROUP == 3) ? t_dout : r_dout) : 8'hzz;
  assign adir    = 1'b0;
  assign doe_n   = 1'b0;
  assign soe_n   = 1'b0;
  assign led     = 2'b00;

endmodule
