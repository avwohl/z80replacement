// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The z80fpga core and the pin stage: a Z80 at the FPGA side of the level
// translators, with no memory of its own yet.  The core runs on the bus CLK,
// one T-state per rising edge, with no PLL (docs/bus_interface.md).

module z80r_bus (
    input  logic        clk,
    input  logic        reset_n,
    input  logic        wait_n,
    input  logic        int_n,
    input  logic        nmi_n,
    input  logic        busrq_n,
    input  logic  [7:0] d_in,
    output logic [15:0] a,
    output logic  [7:0] d_out,
    output logic        d_drive,
    output logic        mreq_n,
    output logic        iorq_n,
    output logic        rd_n,
    output logic        wr_n,
    output logic        m1_n,
    output logic        rfsh_n,
    output logic        halt_n,
    output logic        busak_n,
    output logic        aoe_n,
    output logic        coe_n
);

  logic        c_rst_n, c_wait_n, c_int_n, c_nmi_n, c_busrq_n;
  logic  [7:0] c_din, c_din_late, c_dout;
  logic [15:0] c_a;
  logic        c_halt_n, c_float, c_resume;
  logic  [3:0] c_t;
  logic  [2:0] c_cyc;

  z80_core #(
      .STROBE_1T (1'b0),
      .LATE_READ (1'b1),
      .BUSREQ    (1'b1),
      .REAL_ACK  (1'b1)
  ) u_core (
      .clk     (clk),
      .rst_n   (c_rst_n),
      .clk_en  (1'b1),
      .a       (c_a),
      .din     (c_din),
      .din_late (c_din_late),
      .dout    (c_dout),
      // The core's own strobes change on whole T-states; the pin stage makes
      // the pins from the status ports instead.
      .mreq_n  (),
      .iorq_n  (),
      .rd_n    (),
      .wr_n    (),
      .m1_n    (),
      .rfsh_n  (),
      .halt_n  (c_halt_n),
      .busak_n (),
      .wait_n  (c_wait_n),
      .int_n   (c_int_n),
      .nmi_n   (c_nmi_n),
      .busrq_n (c_busrq_n),
      .bus_t      (c_t),
      .bus_cyc    (c_cyc),
      .bus_last   (),
      .bus_float  (c_float),
      .bus_resume (c_resume),
      .dbg_at_boundary (),
      .dbg_pc          (),
      .dbg_reg_sel     (5'd0),
      .dbg_reg_hi      (1'b0),
      .dbg_reg_rdata   (),
      .dbg_wr_en       (1'b0),
      .dbg_wr_sel      (5'd0),
      .dbg_wr_hi       (1'b0),
      .dbg_wr_data     (8'd0)
  );

  z80r_pins u_pins (
      .clk          (clk),
      .p_reset_n    (reset_n),
      .p_wait_n     (wait_n),
      .p_int_n      (int_n),
      .p_nmi_n      (nmi_n),
      .p_busrq_n    (busrq_n),
      .p_d_in       (d_in),
      .p_a          (a),
      .p_d_out      (d_out),
      .p_d_drive    (d_drive),
      .p_mreq_n     (mreq_n),
      .p_iorq_n     (iorq_n),
      .p_rd_n       (rd_n),
      .p_wr_n       (wr_n),
      .p_m1_n       (m1_n),
      .p_rfsh_n     (rfsh_n),
      .p_halt_n     (halt_n),
      .p_busak_n    (busak_n),
      .p_aoe_n      (aoe_n),
      .p_coe_n      (coe_n),
      .c_rst_n      (c_rst_n),
      .c_din        (c_din),
      .c_din_late   (c_din_late),
      .c_wait_n     (c_wait_n),
      .c_int_n      (c_int_n),
      .c_nmi_n      (c_nmi_n),
      .c_busrq_n    (c_busrq_n),
      .c_a          (c_a),
      .c_dout       (c_dout),
      .c_halt_n     (c_halt_n),
      .c_bus_t      (c_t),
      .c_bus_cyc    (c_cyc),
      .c_bus_float  (c_float),
      .c_bus_resume (c_resume)
  );

endmodule
