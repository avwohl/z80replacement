// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of the emergency bitstream (z80r_safe_core): every output that
// goes to a translator, to the SRAM or to the flash is inactive, whatever the
// inputs do, and ER1 returns ID_SAFE.

`timescale 1ns/1ps
module tb_safe;
  logic clk = 0, reset_n = 1, wait_n = 1, int_n = 1, nmi_n = 1, busrq_n = 1;
  logic clk25 = 0, uart_rx = 1, core_rst_n = 1;
  wire  [15:0] a;
  tri   [7:0]  d;
  wire  mreq_n, iorq_n, rd_n, wr_n, m1_n, rfsh_n, halt_n, busak_n;
  wire  adir, aoe_n, ddir, doe_n, coe_n, soe_n, uart_tx, flash_cs_n;
  wire  [1:0] led;
  tri   [3:0] flash_d;
  wire  [20:0] sram_a;
  tri   [7:0]  sram_d;
  wire  sram_ce_n, sram_oe_n, sram_we_n;
  logic jt_tck = 0, jt_ce1 = 0, jt_shift = 0, jt_tdi = 0;
  wire  jt_tdo1;

  z80r_safe_core dut (.*);

  // an outside driver on the data pins: the bitstream must not fight it
  logic [7:0] dv = 8'h5A;
  logic dvon = 0;
  assign d = dvon ? dv : 8'hzz;

  int errors = 0;
  task automatic check(input string what, input logic ok);
    if (!ok) begin errors++; $display("FAIL: %s", what); end
  endtask

  task automatic pins_off(input string when_);
    check({when_, ": aoe_n"}, aoe_n === 1'b1);
    check({when_, ": doe_n"}, doe_n === 1'b1);
    check({when_, ": coe_n"}, coe_n === 1'b1);
    check({when_, ": soe_n"}, soe_n === 1'b1);
    check({when_, ": adir"}, adir === 1'b1);
    check({when_, ": ddir"}, ddir === 1'b1);
    check({when_, ": a"}, a === 16'h0000);
    check({when_, ": strobes"}, {mreq_n, iorq_n, rd_n, wr_n, m1_n, rfsh_n, halt_n, busak_n} === 8'hFF);
    // with no outside driver the data pins are high impedance, with one
    // they show its value (no fight, no x)
    check({when_, ": d not driven"}, d === (dvon ? dv : 8'hzz));
    check({when_, ": sram"}, {sram_ce_n, sram_oe_n, sram_we_n} === 3'b111 && sram_a === 21'd0);
    check({when_, ": sram_d not driven"}, sram_d === 8'hzz);
    check({when_, ": flash_cs_n"}, flash_cs_n === 1'b1);
    check({when_, ": flash_d not driven"}, flash_d === 4'bzzzz);
    check({when_, ": uart_tx"}, uart_tx === 1'b1);
  endtask

  always #20 clk25 = ~clk25;
  always #50 clk = ~clk;

  logic [63:0] got;
  logic [1:0] led0;
  initial begin
    #1000;
    pins_off("idle");
    // the inputs move: no output follows
    repeat (50) begin
      #137;
      reset_n = $urandom; wait_n = $urandom; int_n = $urandom;
      nmi_n = $urandom; busrq_n = $urandom; uart_rx = $urandom;
      core_rst_n = $urandom; dv = $urandom; dvon = $urandom;
      #5;
      pins_off("inputs");
    end
    dvon = 0;
    // the LEDs blink in turn
    led0 = led;
    check("led in turn", led[0] !== led[1]);
    repeat (1 << 23) @(posedge clk25);
    check("led changes", led !== led0 && led[0] !== led[1]);
    // ER1: capture, then 64 shifts
    jt_ce1 = 1; jt_shift = 0; #10 jt_tck = 1; #10 jt_tck = 0;
    jt_shift = 1;
    for (int i = 0; i < 64; i++) begin
      #1 got[i] = jt_tdo1;
      #9 jt_tck = 1; #10 jt_tck = 0;
    end
    jt_ce1 = 0; jt_shift = 0;
    check("ER1 identification", got === 64'h5A38304553414645);
    pins_off("end");
    if (errors == 0) $display("PASS tb_safe");
    else $display("FAILED tb_safe: %0d errors", errors);
    $finish;
  end
endmodule
