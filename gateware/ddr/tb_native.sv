// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// A first bench of the LiteDRAM simulation core (litedram_gen --sim, with the
// DRAM arrays made small, see the Makefile): the minimum init through the
// control bus, then writes and reads on the native user port.  The bench
// prints the latency of each read, in system clocks.

`timescale 1ns/100ps

module tb_native;

  logic clk = 1'b0;
  always #10 clk = ~clk;                // 50 MHz, the system clock

  logic        init_done, init_error, uclk, urst;
  logic        cmd_valid = 1'b0, cmd_we = 1'b0, cmd_ready;
  logic [23:0] cmd_addr = '0;
  logic        wvalid = 1'b0, wready;
  logic [127:0] wdata = '0;
  logic [15:0] wwe = '0;
  logic        rvalid;
  logic [127:0] rdata;
  logic        wb_cyc = 1'b0, wb_stb = 1'b0, wb_we = 1'b0, wb_ack, wb_err;
  logic [29:0] wb_adr = '0;
  logic [31:0] wb_dw = '0, wb_dr;

  litedram_sim dut (
      .clk (clk), .init_done (init_done), .init_error (init_error), .sim_trace (1'b0),
      .user_clk (uclk), .user_rst (urst),
      .user_port_z80_cmd_addr (cmd_addr), .user_port_z80_cmd_ready (cmd_ready),
      .user_port_z80_cmd_valid (cmd_valid), .user_port_z80_cmd_we (cmd_we),
      .user_port_z80_rdata_data (rdata), .user_port_z80_rdata_ready (1'b1),
      .user_port_z80_rdata_valid (rvalid),
      .user_port_z80_wdata_data (wdata), .user_port_z80_wdata_ready (wready),
      .user_port_z80_wdata_valid (wvalid), .user_port_z80_wdata_we (wwe),
      .wb_ctrl_ack (wb_ack), .wb_ctrl_adr (wb_adr), .wb_ctrl_bte (2'b00), .wb_ctrl_cti (3'b000),
      .wb_ctrl_cyc (wb_cyc), .wb_ctrl_dat_r (wb_dr), .wb_ctrl_dat_w (wb_dw),
      .wb_ctrl_err (wb_err), .wb_ctrl_sel (4'hF), .wb_ctrl_stb (wb_stb), .wb_ctrl_we (wb_we)
  );

  integer fails = 0;

  // a write on the control bus: byte address a (the bus takes word addresses)
  task automatic csr_wr(input logic [31:0] a, input logic [31:0] v);
    @(posedge clk);
    wb_adr <= a[31:2]; wb_dw <= v; wb_we <= 1'b1; wb_cyc <= 1'b1; wb_stb <= 1'b1;
    do @(posedge clk); while (!wb_ack);
    wb_cyc <= 1'b0; wb_stb <= 1'b0; wb_we <= 1'b0;
  endtask

  task automatic mem_wr(input logic [23:0] a, input logic [127:0] v, input logic [15:0] be);
    @(posedge clk);
    cmd_addr <= a; cmd_we <= 1'b1; cmd_valid <= 1'b1;
    do @(posedge clk); while (!cmd_ready);
    cmd_valid <= 1'b0;
    wdata <= v; wwe <= be; wvalid <= 1'b1;
    do @(posedge clk); while (!wready);
    wvalid <= 1'b0;
  endtask

  task automatic mem_rd(input logic [23:0] a, output logic [127:0] v, output integer lat);
    integer n;
    @(posedge clk);
    cmd_addr <= a; cmd_we <= 1'b0; cmd_valid <= 1'b1;
    n = 0;
    do begin @(posedge clk); n = n + 1; end while (!cmd_ready);
    cmd_valid <= 1'b0;
    do begin @(posedge clk); n = n + 1; end while (!rvalid);
    v = rdata;
    lat = n;
  endtask

  initial begin
    logic [127:0] v;
    integer lat;
    wait (!urst);
    repeat (10) @(posedge clk);
    csr_wr(32'h800, 32'h1);           // DFII control: SEL, the controller drives the DRAM
    csr_wr(32'h000, 32'h1);           // init_done
    repeat (10) @(posedge clk);
    if (!init_done) begin $display("  FAIL: init_done is 0"); fails++; end

    mem_wr(24'h000010, {4{32'hA5A50000}} | 128'h0123_4567_89AB_CDEF_0011_2233_4455_6677, 16'hFFFF);
    mem_wr(24'h000011, {4{32'h5A5A1234}}, 16'hFFFF);
    mem_wr(24'h000010, {16{8'hEE}}, 16'h0001);        // one byte: byte 0 only
    mem_rd(24'h000010, v, lat);
    $display("tb_native: read 000010 after %0d clocks: %032h", lat, v);
    if (v !== ({4{32'hA5A50000}} | 128'h0123_4567_89AB_CDEF_0011_2233_4455_66EE)) begin
      $display("  FAIL: word 000010"); fails++;
    end
    mem_rd(24'h000011, v, lat);
    $display("tb_native: read 000011 after %0d clocks: %032h", lat, v);
    if (v !== {4{32'h5A5A1234}}) begin $display("  FAIL: word 000011"); fails++; end
    mem_rd(24'h000011, v, lat);
    $display("tb_native: read 000011 again (row open) after %0d clocks", lat);
    if (fails) $display("FAIL"); else $display("PASS");
    $finish;
  end

  initial begin #2000000; $display("  FAIL: timeout"); $display("FAIL"); $finish; end

endmodule
