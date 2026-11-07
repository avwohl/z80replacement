// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The top level of the module, as far as it exists: the core and the pin
// stage (z80r_bus) on the balls of z80r_mg285.lpf.  The FPGA side of the data
// translator U12 is one bidirectional pin per bit.  The DDR3L controller,
// the console UART and the debug link come later; their balls are in the LPF
// already, so nextpnr reports them as unmatched constraints.

module z80r_top (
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
    output logic  [1:0] led
);

  logic [7:0] d_out;
  logic       d_drive;

  z80r_bus u_bus (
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
      .coe_n   (coe_n), .jt_tck (1'b0), .jt_tdi (1'b0), .jt_ce1 (1'b0), .jt_shift (1'b0), .jt_update (1'b0), .jt_rstn (1'b1), .jt_tdo1 (), .dbg_stopped ()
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
