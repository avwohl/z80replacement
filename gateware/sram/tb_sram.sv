// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of the SRAM controller (z80r_mem2_sram.sv) alone, with the
// model of the SRAM (sram_model.sv, with pad delays).  The bench plays the
// FIFO of the bus side (a queue) and the boot copy.  It checks:
//   - byte writes and line reads against a reference memory
//   - a read right after a write of a byte of its line (the order)
//   - the boot entries go before the entries of the bus side
//   - `stall` stops all activity on the SRAM pins
//   - `ready` is low for READY_DLY clocks after the reset
//   - line_data changes only in the clock before line_t toggles
//   - the model finds no timing error (tAA, tPWE, tSD, the glitches, two
//     drivers on the data bus)
// RD_CYC = 1 must fail: the data is not there after 40 ns.

`timescale 1ns/100ps

module tb_sram #(
    parameter int RD_CYC = 2,
    parameter int WR_CYC = 4
);

  logic clk = 1'b0;
  always #20 clk = ~clk;

  integer fails = 0;
  task automatic fail(input string what);
    if (fails < 20) $display("  FAIL at %0t ns: %0s", $time, what);
    fails = fails + 1;
  endtask

  logic        rst = 1'b1, stall = 1'b0;
  logic [28:0] q [$];                    // the FIFO of the bus side
  logic [28:0] req_data;
  logic        req_valid, req_pop, line_t, ready, derr;
  logic [127:0] line_data;
  logic        b_we = 1'b0, b_full;
  logic [19:0] b_addr = '0;
  logic  [7:0] b_data = '0;
  wire  [20:0] sram_a;
  wire   [7:0] sram_d;
  wire         sram_ce_n, sram_oe_n, sram_we_n;

  task automatic refresh;
    req_valid = (q.size() != 0);
    if (q.size() != 0) req_data = q[0]; else req_data = 29'h0;
  endtask
  always @(posedge clk) if (req_pop && q.size() != 0) begin
    void'(q.pop_front());
    #1 refresh();
  end

  z80r_mem2_sram #(.RD_CYC (RD_CYC), .WR_CYC (WR_CYC), .READY_DLY (6)) dut (
      .clk (clk), .rst (rst),
      .req_data (req_data), .req_valid (req_valid), .req_pop (req_pop),
      .line_data (line_data), .line_t (line_t), .ready (ready), .error (derr),
      .bclk (clk), .b_we (b_we), .b_addr (b_addr), .b_data (b_data), .b_full (b_full),
      .sram_a (sram_a), .sram_d (sram_d), .sram_ce_n (sram_ce_n),
      .sram_oe_n (sram_oe_n), .sram_we_n (sram_we_n), .stall (stall)
  );

  sram_model u_ram (.a (sram_a), .d (sram_d), .ce_n (sram_ce_n), .oe_n (sram_oe_n),
                    .we_n (sram_we_n), .fpga_drv (dut.d_oe));

  // ---------------------------------------------------------- the reference
  logic [7:0] ref_mem [0:1048575];
  logic [19:0] wlog_a [$];
  logic  [7:0] wlog_d [$];

  // the writes at the pins: address and data at the rise of /WE
  always @(posedge sram_we_n) if (!sram_ce_n) begin
    wlog_a.push_back(sram_a[19:0]);  wlog_d.push_back(sram_d);
  end

  // line_data changes only in the clock before line_t toggles
  logic pend = 1'b0;
  integer n_toggle = 0;
  time t_ld;
  always @(line_data) begin
    if (pend) fail("line_data changed twice before the toggle");
    pend = 1'b1;  t_ld = $time;
  end
  always @(line_t) begin
    // a line equal to the last one gives no change of line_data
    if (pend && $time - t_ld > 45) fail("line_t toggled more than a clock after line_data");
    pend = 1'b0;  n_toggle++;
  end

  // stall: no CE# activity
  integer n_act_stall = 0;
  always @(negedge sram_ce_n) if (stall) n_act_stall++;

  // push helpers
  task automatic wr(input logic [19:0] a, input logic [7:0] d);
    q.push_back({1'b1, a, d});
    refresh();
    ref_mem[a] = d;
  endtask
  task automatic rd(input logic [19:0] a);
    q.push_back({1'b0, a[19:4], 4'h0, 8'h00});
    refresh();
  endtask
  task automatic wait_idle;
    while (q.size() != 0) @(posedge clk);
    repeat (50) @(posedge clk);
    wait (dut.st == dut.S_IDLE);
  endtask

  // the expected line
  function automatic logic [127:0] want(input logic [15:0] ln);
    for (int i = 0; i < 16; i++) want[8*i +: 8] = ref_mem[{ln, 4'(i)}];
  endfunction

  // read a line and compare
  task automatic check_line(input logic [15:0] ln, input string what);
    integer n0;
    n0 = n_toggle;
    rd({ln, 4'h0});
    wait (n_toggle == n0 + 1);
    @(posedge clk);
    if (line_data !== want(ln))
      fail($sformatf("%0s: line %04h = %032h, expected %032h", what, ln, line_data, want(ln)));
  endtask

  time t0, t1;
  integer seed = 32'h51A7;
  initial begin
    for (int i = 0; i < 1048576; i++) begin ref_mem[i] = 8'h00; u_ram.mem[i] = 8'h00; end
    // reset, and `ready` after READY_DLY clocks
    repeat (4) @(posedge clk);
    rst <= 1'b0;
    @(posedge clk);
    if (ready) fail("ready right after the reset");
    t0 = $time;
    wait (ready);
    t1 = $time;
    if (t1 - t0 < 100 || t1 - t0 > 400) fail($sformatf("ready after %0t ns", t1 - t0));
    repeat (3) @(posedge clk);

    // 1: bytes of one line, one by one, then the line
    for (int i = 0; i < 16; i++) wr({16'h0123, 4'(i)}, 8'h10 + 8'(i));
    check_line(16'h0123, "sequential bytes");

    // 2: scattered writes and reads
    for (int k = 0; k < 40; k++) begin
      logic [19:0] a;
      a = $random(seed);
      wr(a, $random(seed));
    end
    for (int k = 0; k < 8; k++) begin
      logic [19:0] a;
      a = $random(seed);
      for (int j = 0; j < 4; j++) wr({a[19:4], 4'($random(seed))}, $random(seed));
      check_line(a[19:4], "random line");
    end
    // the corners of the 1 MB
    wr(20'h00000, 8'hA1);  wr(20'hFFFFF, 8'hB2);  wr(20'h80000, 8'hC3);  wr(20'h7FFFF, 8'hD4);
    check_line(16'h0000, "line 0");  check_line(16'hFFFF, "line FFFF");
    check_line(16'h8000, "line 8000");  check_line(16'h7FFF, "line 7FFF");

    // 3: a write and then at once a read of its line: the read sees the byte;
    // all in one burst in the queue
    begin
      integer n0;
      n0 = n_toggle;
      wr(20'h2AAA5, 8'h5A);  rd(20'h2AAA0);  wr(20'h2AAA6, 8'hA5);  rd(20'h2AAA0);
      wait (n_toggle == n0 + 1);  @(posedge clk);
      if (line_data[8*5 +: 8] !== 8'h5A) fail("read after write: byte not written yet");
      if (line_data[8*6 +: 8] === 8'hA5) fail("first read saw the later write");
      wait (n_toggle == n0 + 2);  @(posedge clk);
      if (line_data[8*5 +: 8] !== 8'h5A || line_data[8*6 +: 8] !== 8'hA5) fail("second read after the writes");
    end
    wait_idle();

    // 4: the boot entries go first; stall holds everything
    begin
      integer nw;
      stall = 1'b1;
      repeat (4) @(posedge clk);
      nw = wlog_a.size();
      for (int i = 0; i < 6; i++) wr(20'h30000 + i, 8'hE0 + 8'(i));
      for (int i = 0; i < 6; i++) begin
        @(posedge clk);
        b_we <= 1'b1;  b_addr <= 20'h40000 + i;  b_data <= 8'h70 + 8'(i);
        ref_mem[20'h40000 + i] = 8'h70 + 8'(i);
      end
      @(posedge clk);  b_we <= 1'b0;
      repeat (30) @(posedge clk);
      if (wlog_a.size() != nw) fail("a write during stall");
      stall = 1'b0;
      wait_idle();
      if (wlog_a.size() != nw + 12) fail($sformatf("%0d writes, expected 12", wlog_a.size() - nw));
      else begin
        for (int i = 0; i < 6; i++) begin
          if (wlog_a[nw + i] !== 20'(20'h40000 + i) || wlog_d[nw + i] !== 8'(8'h70 + i))
            fail($sformatf("boot write %0d: %05h = %02h", i, wlog_a[nw + i], wlog_d[nw + i]));
          if (wlog_a[nw + 6 + i] !== 20'(20'h30000 + i) || wlog_d[nw + 6 + i] !== 8'(8'hE0 + i))
            fail($sformatf("bus write %0d: %05h = %02h", i, wlog_a[nw + 6 + i], wlog_d[nw + 6 + i]));
        end
      end
      check_line(16'h4000, "boot line");  check_line(16'h3000, "bus line");
    end

    // 5: a stalled read
    stall = 1'b1;
    rd(20'h30000);
    repeat (20) @(posedge clk);
    if (n_act_stall) fail("SRAM activity during stall");
    stall = 1'b0;
    wait_idle();

    // 6: a long mixed run with random writes and line reads
    for (int k = 0; k < 150; k++) begin
      logic [19:0] a;
      a = {$random(seed)} % 20'h400;
      if (($random(seed) & 3) == 0) check_line(a[19:4], "mixed");
      else wr(a, $random(seed));
    end
    wait_idle();

    if (u_ram.errors) fail($sformatf("the SRAM model found %0d errors", u_ram.errors));
    if (derr) fail("error");
    if (pend) fail("line_data changed with no toggle");
    $display("tb_sram: RD_CYC %0d, WR_CYC %0d: %0d line reads, %0d writes, %0d model errors",
             RD_CYC, WR_CYC, n_toggle, wlog_a.size(), u_ram.errors);
    if (fails) $display("FAIL"); else $display("PASS");
    $finish;
  end

  initial begin #50_000_000; $display("FAIL: timeout"); $finish; end

endmodule
