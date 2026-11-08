// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// A fit test of the DDR3L controller (docs/ddr3.md): the LiteDRAM core of
// litedram_ecp5.yml on the DDR3L balls of gateware/top/z80r_mg285.lpf, with a
// traffic source on the user port and on the control bus, so that synthesis
// keeps all of the core.  The test measures the size and the clocks on the
// real balls.  It is not a design: the result goes to an LED.

module ddr_fit (
    input  logic        clk25,
    output logic [13:0] ddr_a,
    output logic  [2:0] ddr_ba,
    output logic        ddr_ras_n,
    output logic        ddr_cas_n,
    output logic        ddr_we_n,
    output logic        ddr_cs_n,
    output logic        ddr_cke,
    output logic        ddr_odt,
    output logic        ddr_reset_n,
    output logic        ddr_clk_p,
    output logic  [1:0] ddr_dm,
    inout  wire  [15:0] ddr_dq,
    inout  wire   [1:0] ddr_dqs_p,
    output logic  [1:0] led
);

  logic        uclk, urst, init_done, init_error, locked;
  logic        cmd_ready, wready, rvalid, wb_ack, wb_err;
  logic [127:0] rdata;
  logic  [31:0] wb_dat_r;

  // the traffic: an LFSR on the user clock
  logic [31:0] lfsr = 32'h1;
  always_ff @(posedge uclk) lfsr <= {lfsr[30:0], lfsr[31] ^ lfsr[21] ^ lfsr[1] ^ lfsr[0]};

  logic [127:0] acc = '0;
  always_ff @(posedge uclk) if (rvalid) acc <= acc ^ rdata ^ {96'h0, wb_dat_r};

  litedram_core u_dram (
      .clk (clk25), .rst (1'b0),
      .ddram_a (ddr_a), .ddram_ba (ddr_ba), .ddram_cas_n (ddr_cas_n),
      .ddram_cke (ddr_cke), .ddram_clk_n (1'b0), .ddram_clk_p (ddr_clk_p),
      .ddram_cs_n (ddr_cs_n), .ddram_dm (ddr_dm), .ddram_dq (ddr_dq),
      .ddram_dqs_n (2'b00), .ddram_dqs_p (ddr_dqs_p), .ddram_odt (ddr_odt),
      .ddram_ras_n (ddr_ras_n), .ddram_reset_n (ddr_reset_n), .ddram_we_n (ddr_we_n),
      .init_done (init_done), .init_error (init_error), .pll_locked (locked),
      .user_clk (uclk), .user_rst (urst),
      .user_port_z80_cmd_addr (lfsr[23:0]), .user_port_z80_cmd_ready (cmd_ready),
      .user_port_z80_cmd_valid (lfsr[3]), .user_port_z80_cmd_we (lfsr[5]),
      .user_port_z80_rdata_data (rdata), .user_port_z80_rdata_ready (1'b1),
      .user_port_z80_rdata_valid (rvalid),
      .user_port_z80_wdata_data ({4{lfsr}}), .user_port_z80_wdata_ready (wready),
      .user_port_z80_wdata_valid (lfsr[7]), .user_port_z80_wdata_we ({8{lfsr[9:8]}}),
      .wb_ctrl_ack (wb_ack), .wb_ctrl_adr ({22'h0, lfsr[15:8]}), .wb_ctrl_bte (2'b00),
      .wb_ctrl_cti (3'b000), .wb_ctrl_cyc (lfsr[11]), .wb_ctrl_dat_r (wb_dat_r),
      .wb_ctrl_dat_w (lfsr), .wb_ctrl_err (wb_err), .wb_ctrl_sel (4'hF),
      .wb_ctrl_stb (lfsr[11]), .wb_ctrl_we (lfsr[12])
  );

  assign led[0] = ^acc ^ cmd_ready ^ wready ^ wb_ack ^ wb_err;
  assign led[1] = init_done & !init_error & locked & !urst;

endmodule
