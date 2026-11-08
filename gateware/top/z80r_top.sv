// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The top level of the module, as far as it exists: the core and the pin
// stage (z80r_bus) on the balls of z80r_mg285.lpf.  The FPGA side of the data
// translator U12 is one bidirectional pin per bit.  The DDR3L controller comes
// later; its balls are in the LPF already, so nextpnr reports them as
// unmatched constraints.
//
// DEBUG = 1 adds the debug unit (docs/debugger.md) on the user register ER1
// of the JTAGG primitive.  The TAP pins of the ECP5 are dedicated balls, so
// TCK, TMS, TDI and TDO of JTAGG are not connected here: the tools route them.
//
// OVL_MAP not 0 gives memory mode 1, the overlay (docs/memory.md): OVL_KB of
// block RAM, for the 4 KB pages of OVL_MAP, read-only for the core in OVL_RO.
//
// ACIA = 1 (the default) gives the console ACIA at ACIA_BASE (z80r_acia.sv),
// with its link to the RP2354A on uart_rx and uart_tx at 115200 baud, on the
// 25 MHz clock.  ACIA = 0 for a system with a serial board at that address.

module z80r_top #(
    parameter bit DEBUG = 1'b1,
    parameter logic [15:0] OVL_MAP = 16'h0000,
    parameter logic [15:0] OVL_RO  = 16'h0000,
    parameter int          OVL_KB  = 16,
    parameter bit          ACIA    = 1'b1,
    parameter logic [7:0]  ACIA_BASE = 8'h80
) (
    input  logic        clk,          // bus CLK, through U16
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
    output logic        adir,         // DIR of U10 and U11: 1 = toward the bus
    output logic        aoe_n,        // /OE of U10 and U11
    output logic        ddir,         // DIR of U12: 1 = toward the bus
    output logic        doe_n,        // /OE of U12
    output logic        coe_n,        // /OE of U13
    output logic        soe_n,        // /OE of U14
    output logic  [1:0] led,
    input  logic        clk25,        // X1
    input  logic        uart_rx,      // console link, from the isolator
    output logic        uart_tx       // console link, to the isolator
);

  logic [7:0] d_out;
  logic       d_drive;

  // the outputs of JTAGG, and TDO of ER1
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

  z80r_bus #(.DEBUG (DEBUG), .OVL_MAP (OVL_MAP), .OVL_RO (OVL_RO), .OVL_KB (OVL_KB),
             .ACIA (ACIA), .ACIA_BASE (ACIA_BASE)) u_bus (
      .clk     (clk),
      .reset_n (reset_n),
      .wait_n  (wait_n),
      .int_n   (int_n),
      .nmi_n   (nmi_n),
      .busrq_n (busrq_n),
      .d_in    (d),
      .a       (a),
      .d_out   (d_out),
      .d_drive (d_drive),
      .mreq_n  (mreq_n),
      .iorq_n  (iorq_n),
      .rd_n    (rd_n),
      .wr_n    (wr_n),
      .m1_n    (m1_n),
      .rfsh_n  (rfsh_n),
      .halt_n  (halt_n),
      .busak_n (busak_n),
      .aoe_n   (aoe_n),
      .coe_n   (coe_n),
      .jt_tck  (jt_tck), .jt_tdi (jt_tdi), .jt_ce1 (jt_ce1), .jt_shift (jt_shift),
      .jt_update (jt_update), .jt_rstn (jt_rstn), .jt_tdo1 (jt_tdo1),
      .dbg_stopped (),
      .clk25 (clk25), .uart_rx (uart_rx), .uart_tx (uart_tx)
  );

  // U12 drives the bus when DDIR is 1, and then the FPGA drives the B port.
  assign d     = d_drive ? d_out : 8'hzz;
  assign ddir  = d_drive;
  // The address translators always point toward the bus.  /DOE and /SOE are
  // low after the configuration; the pull-ups hold them high before it.
  assign adir  = 1'b1;
  assign doe_n = 1'b0;
  assign soe_n = 1'b0;
  assign led   = {!halt_n, !reset_n};

endmodule
