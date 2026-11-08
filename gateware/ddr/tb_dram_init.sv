// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of the DRAM init sequencer (z80r_dram_init.sv) against the
// LiteDRAM simulation core.
//
// LEVEL = 0: the program of the simulation core with no leveling
// (build/init_sim.memh).  The sequencer must set init_done, and the native
// port must then work.
//
// LEVEL = 1: the same program with the leveling step, at the PHY address
// 1800h (build/init_sim_lvl.memh).  The simulation core has no PHY, so the
// bench is the PHY there: it answers the control bus at 1800h to 181Bh, keeps
// DLY_SEL and the delay and bitslip of each lane, and on each native read
// corrupts the bytes of a lane, and clears its burst detect bit, unless the
// lane setting is in the good window of the lane:
//
//   lane 0: bitslip 2, delays 2 to 5            -> expect bitslip 2, delay 3
//           (delay 6: right data, but no burst detect)
//   lane 1: bitslip 1, delays 4 to 7, and
//           bitslip 3, delays 0 and 1 (fewer)   -> expect bitslip 1, delay 5
//
// The bench checks the result of each lane and the final PHY state.
//
// LEVEL = 2: lane 1 has no good setting: the sequencer must set error.

`timescale 1ns/100ps

module tb_dram_init #(
    parameter int LEVEL = 1
);

  localparam PROG = (LEVEL == 0) ? "build/init_sim.memh" : "build/init_sim_lvl.memh";
  localparam logic [29:0] PHY = 30'h600;   // 1800h, a word address

  logic clk = 1'b0;
  always #10 clk = ~clk;

  logic        init_done, init_error, uclk, urst;
  // the native port: the sequencer, then the bench after done
  logic        s_cvalid, s_cwe, s_wvalid, cmd_ready, wready, rvalid;
  logic [23:0] s_caddr;
  logic [127:0] s_wdata, rdata_core, rdata_seq;
  logic [15:0] s_wwe;
  logic        t_cvalid = 1'b0, t_cwe = 1'b0, t_wvalid = 1'b0;
  logic [23:0] t_caddr = '0;
  logic [127:0] t_wdata = '0;
  logic        busy, done, error;
  logic [9:0]  lvl;
  // the control bus: the sequencer, to the core or to the PHY model
  logic        wb_cyc, wb_stb, wb_we, c_ack, c_err;
  logic [29:0] wb_adr;
  logic [31:0] wb_dw, c_dr;
  logic        phy_sel, p_ack = 1'b0;
  logic [31:0] p_dr = '0;
  assign phy_sel = wb_adr >= PHY && wb_adr < PHY + 30'd7;

  litedram_sim dut (
      .clk (clk), .init_done (init_done), .init_error (init_error), .sim_trace (1'b0),
      .user_clk (uclk), .user_rst (urst),
      .user_port_z80_cmd_addr (busy ? s_caddr : t_caddr), .user_port_z80_cmd_ready (cmd_ready),
      .user_port_z80_cmd_valid (busy ? s_cvalid : t_cvalid), .user_port_z80_cmd_we (busy ? s_cwe : t_cwe),
      .user_port_z80_rdata_data (rdata_core), .user_port_z80_rdata_ready (1'b1),
      .user_port_z80_rdata_valid (rvalid),
      .user_port_z80_wdata_data (busy ? s_wdata : t_wdata), .user_port_z80_wdata_ready (wready),
      .user_port_z80_wdata_valid (busy ? s_wvalid : t_wvalid), .user_port_z80_wdata_we (busy ? s_wwe : 16'hFFFF),
      .wb_ctrl_ack (c_ack), .wb_ctrl_adr (wb_adr), .wb_ctrl_bte (2'b00), .wb_ctrl_cti (3'b000),
      .wb_ctrl_cyc (wb_cyc && !phy_sel), .wb_ctrl_dat_r (c_dr), .wb_ctrl_dat_w (wb_dw),
      .wb_ctrl_err (c_err), .wb_ctrl_sel (4'hF), .wb_ctrl_stb (wb_stb && !phy_sel), .wb_ctrl_we (wb_we)
  );

  z80r_dram_init #(.PROG (PROG), .NSTEPS (64), .MODULES (2), .TEST_ADDR (24'h010000)) u_seq (
      .clk (clk), .rst (urst),
      .wb_cyc (wb_cyc), .wb_stb (wb_stb), .wb_we (wb_we), .wb_adr (wb_adr), .wb_dat_w (wb_dw),
      .wb_ack (phy_sel ? p_ack : c_ack), .wb_dat_r (phy_sel ? p_dr : c_dr),
      .cmd_valid (s_cvalid), .cmd_we (s_cwe), .cmd_addr (s_caddr), .cmd_ready (cmd_ready),
      .wdata_valid (s_wvalid), .wdata (s_wdata), .wdata_we (s_wwe), .wdata_ready (wready),
      .rdata_valid (rvalid), .rdata (rdata_seq),
      .busy (busy), .done (done), .error (error), .lvl_result (lvl)
  );

  // ------------------------------------------------------------ the PHY model
  logic [7:0] dly_sel = 8'h00;
  logic [2:0] rdly [0:1];
  logic [1:0] bslip [0:1];
  logic [1:0] seen = 2'b00;
  integer     n_csr = 0, n_sync = 0;
  initial begin rdly[0] = 0; rdly[1] = 0; bslip[0] = 0; bslip[1] = 0; end

  // good: the burst detector sees the read and the data is right.  At lane 0,
  // bitslip 2, delay 6 the data is right but the burst detector does not see
  // the read (gooddata only): the sequencer must not count it.
  function automatic logic good(input int ln, input logic [1:0] b, input logic [2:0] d);
    if (ln == 0) return b == 2'd2 && d >= 3'd2 && d <= 3'd5;
    if (LEVEL == 2) return 1'b0;
    return (b == 2'd1 && d >= 3'd4) || (b == 2'd3 && d <= 3'd1);
  endfunction
  function automatic logic gooddata(input int ln, input logic [1:0] b, input logic [2:0] d);
    return good(ln, b, d) || (ln == 0 && b == 2'd2 && d == 3'd6);
  endfunction

  always @(posedge clk) begin
    p_ack <= 1'b0;
    if (wb_cyc && wb_stb && phy_sel && !p_ack) begin
      p_ack <= 1'b1;
      n_csr = n_csr + 1;
      p_dr  <= {30'd0, seen};
      if (wb_we)
        case (wb_adr - PHY)
          0: begin
            if (dly_sel == 8'hFF && wb_dw == 0) n_sync = n_sync + 1;
            dly_sel <= wb_dw[7:0];
          end
          1: for (int l = 0; l < 2; l++) if (dly_sel[l]) rdly[l] <= 0;
          2: for (int l = 0; l < 2; l++) if (dly_sel[l]) rdly[l] <= rdly[l] + 1'b1;
          3: for (int l = 0; l < 2; l++) if (dly_sel[l]) bslip[l] <= 0;
          4: for (int l = 0; l < 2; l++) if (dly_sel[l]) bslip[l] <= bslip[l] + 1'b1;
          5: seen <= 2'b00;
          default: ;
        endcase
    end
    if (rvalid && LEVEL != 0)
      for (int l = 0; l < 2; l++) if (good(l, bslip[l], rdly[l])) seen[l] <= 1'b1;
  end

  // the read data through the model: the bytes of a lane with a bad setting
  // are inverted
  always_comb begin
    rdata_seq = rdata_core;
    if (LEVEL != 0)
      for (int i = 0; i < 16; i++)
        if (!gooddata(i % 2, bslip[i % 2], rdly[i % 2])) rdata_seq[8*i +: 8] = ~rdata_core[8*i +: 8];
  end

  // ------------------------------------------------------------------ the run
  integer fails = 0;
  task automatic fail(input string what);
    $display("  FAIL: %0s", what);
    fails = fails + 1;
  endtask

  task automatic mem_wr(input logic [23:0] a, input logic [127:0] v);
    @(posedge clk);
    t_caddr <= a; t_cwe <= 1'b1; t_cvalid <= 1'b1;
    do @(posedge clk); while (!cmd_ready);
    t_cvalid <= 1'b0;
    t_wdata <= v; t_wvalid <= 1'b1;
    do @(posedge clk); while (!wready);
    t_wvalid <= 1'b0;
  endtask

  task automatic mem_rd(input logic [23:0] a, output logic [127:0] v);
    @(posedge clk);
    t_caddr <= a; t_cwe <= 1'b0; t_cvalid <= 1'b1;
    do @(posedge clk); while (!cmd_ready);
    t_cvalid <= 1'b0;
    do @(posedge clk); while (!rvalid);
    v = rdata_core;
  endtask

  initial begin
    logic [127:0] v;
    wait (done);
    repeat (20) @(posedge clk);
    if (LEVEL == 2) begin
      if (!error) fail("no error with a lane that has no good setting");
    end else begin
      if (error) fail("error is 1");
      if (!init_done) fail("init_done of the core is 0");
    end
    if (LEVEL == 1) begin
      if (lvl[4:0] != {2'd2, 3'd3}) fail($sformatf("lane 0: bitslip %0d delay %0d, expected 2 and 3", lvl[4:3], lvl[2:0]));
      if (lvl[9:5] != {2'd1, 3'd5}) fail($sformatf("lane 1: bitslip %0d delay %0d, expected 1 and 5", lvl[9:8], lvl[7:5]));
      if (bslip[0] != 2 || rdly[0] != 3) fail($sformatf("PHY lane 0 at bitslip %0d delay %0d", bslip[0], rdly[0]));
      if (bslip[1] != 1 || rdly[1] != 5) fail($sformatf("PHY lane 1 at bitslip %0d delay %0d", bslip[1], rdly[1]));
      if (dly_sel != 0) fail("DLY_SEL is not 0 at the end");
      if (n_sync != 2) fail($sformatf("%0d DQSBUFM syncs, expected 2", n_sync));
    end
    if (LEVEL != 2) begin
      mem_wr(24'h000123, {8{16'hBEEF}});
      mem_rd(24'h000123, v);
      if (v !== {8{16'hBEEF}}) fail($sformatf("native port after the init: %032h", v));
    end
    $display("tb_dram_init: LEVEL %0d, done at %0t, %0d PHY accesses, result %03h",
             LEVEL, $time, n_csr, lvl);
    if (fails) $display("FAIL"); else $display("PASS");
    $finish;
  end

  initial begin #20_000_000; $display("  FAIL: timeout"); $display("FAIL"); $finish; end

endmodule
