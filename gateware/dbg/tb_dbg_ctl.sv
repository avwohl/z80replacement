// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of the debug unit under the control port (z80r_ctl.sv,
// docs/z80_control.md): z80r_bus with DEBUG = 1 and CTL = 1, a model of the
// JTAGG outputs, a host that follows the rules of the link register (as in
// tb_dbg.sv), and a bus model with memory and ports.  The program is
// dbg_ctl_prog.z80.  The bench checks:
//
//   1. before the removal: a halt works, and a breakpoint at loop2 is set
//   2. the Z80 program turns the debug unit off (the key and the command
//      00h).  Then, while the host asks for a stop again and again:
//      the core keeps running (WORK2 counts), the unit never stops it at the
//      breakpoint, the bus is never idle, the host gets no reply ("debug
//      disabled by target"), and no cycle of the memory port is made
//   3. a reset (the bus /RESET, which at the top level is also /CORE_RESET)
//      gives the unit back: the host gets replies, a halt works, and the
//      breakpoint of 1 is gone (the program runs to loop2 and on)
//
// HALF sets the bus clock.

`timescale 1ns/100ps

module tb_dbg_ctl #(
    parameter int  HALF = 50,          // half a T-state in ns: 10 MHz
    parameter real TCKH = 83.0         // half a TCK period in ns: about 6 MHz
);

  localparam logic [15:0] WORK = 16'h8000, WORK2 = 16'h8002, DONE = 16'h8004,
                          LOOP2 = 16'h0200;

  logic clk = 1'b0;
  always #(HALF) clk = ~clk;

  integer seed = 32'h0DB7;
  integer fails = 0;
  task automatic fail(input string what);
    if (fails < 20) $display("  FAIL at %0t ns: %0s", $time, what);
    fails = fails + 1;
  endtask

  logic reset_n = 1'b0, wait_n = 1'b1, int_n = 1'b1, nmi_n = 1'b1, busrq_n = 1'b1;
  wire [15:0] a;
  wire  [7:0] d_out;
  wire        d_drive, mreq_n, iorq_n, rd_n, wr_n, m1_n, rfsh_n, halt_n, busak_n;
  wire        aoe_n, coe_n, stopped;
  logic       jtck = 1'b0, jtdi = 1'b0, jce1 = 1'b0, jshift = 1'b0;
  logic       jupdate = 1'b0, jrstn = 1'b1;
  wire        jtdo1;

  logic [7:0] mem [0:65535];
  logic [7:0] go = 8'h00;
  logic [7:0] resp;
  logic       resp_en;
  wire  [7:0] b_d      = d_drive ? d_out : (resp_en ? resp : 8'hzz);
  wire [15:0] b_a      = aoe_n ? 16'hzzzz : a;
  wire        b_mreq_n = coe_n ? 1'b1 : mreq_n;
  wire        b_iorq_n = coe_n ? 1'b1 : iorq_n;
  wire        b_rd_n   = coe_n ? 1'b1 : rd_n;
  wire        b_wr_n   = coe_n ? 1'b1 : wr_n;

  z80r_bus #(.DEBUG (1'b1), .DBG_TIMEOUT_CLKS (2000), .CTL (1'b1), .CTL_BASE (8'hEE)) dut (
      .clk (clk), .reset_n (reset_n), .wait_n (wait_n), .int_n (int_n),
      .nmi_n (nmi_n), .busrq_n (busrq_n), .d_in (b_d), .a (a), .d_out (d_out),
      .d_drive (d_drive), .mreq_n (mreq_n), .iorq_n (iorq_n), .rd_n (rd_n),
      .wr_n (wr_n), .m1_n (m1_n), .rfsh_n (rfsh_n), .halt_n (halt_n),
      .busak_n (busak_n), .aoe_n (aoe_n), .coe_n (coe_n),
      .jt_tck (jtck), .jt_tdi (jtdi), .jt_ce1 (jce1), .jt_shift (jshift),
      .jt_update (jupdate), .jt_rstn (jrstn), .jt_tdo1 (jtdo1),
      .dbg_stopped (stopped)
  );

  always_comb begin
    resp_en = 1'b0;
    resp    = 8'h00;
    if (!b_rd_n && !b_mreq_n)      begin resp_en = 1'b1; resp = mem[b_a]; end
    else if (!b_rd_n && !b_iorq_n) begin resp_en = 1'b1; resp = (b_a[7:0] == 8'h41) ? go : 8'hA5; end
    else if (!m1_n && !b_iorq_n)   begin resp_en = 1'b1; resp = 8'hFF; end
  end
  always @(posedge clk) #1 if (d_drive && resp_en) fail("two drivers on the data bus");

  logic [15:0] la;  logic [7:0] ld;  logic lm = 1'b0, li = 1'b0;
  always @(posedge clk) if (!b_wr_n) begin la = b_a; ld = b_d; lm = !b_mreq_n; li = !b_iorq_n; end
  always @(posedge b_wr_n) if (reset_n) begin
    if (lm) mem[la] = ld;
    else if (!li) fail("/WR without /MREQ or /IORQ");
  end
  always @(posedge clk) begin #10; wait_n = ($random(seed) & 3) != 0; end

  // after the removal: the bus must never be idle, the unit must never stop
  // the core, and the memory port must never run
  logic watch = 1'b0;
  integer n_idle = 0, n_stopped = 0, n_xcyc = 0, n_m1 = 0;
  always @(posedge clk) if (watch) begin
    if (dut.idle) n_idle++;
    if (stopped) n_stopped++;
    if (dut.x_cyc_on) n_xcyc++;
  end
  always @(negedge m1_n) n_m1++;

  // ----------------------------------------------------------- JTAGG and host
  task automatic tck_cycle(input logic ce1, input logic shf, input logic upd,
                           input logic di, output logic dout);
    jce1 = ce1;  jshift = shf;  jupdate = upd;  jtdi = di;
    #(TCKH);
    dout = jtdo1;
    jtck = 1'b1;
    #(TCKH);
    jtck = 1'b0;
  endtask
  task automatic scan(input logic [9:0] wi, output logic [9:0] wo);
    logic b;
    tck_cycle(0, 0, 0, 0, b);
    tck_cycle(1, 0, 0, 0, b);
    for (int i = 0; i < 10; i++) begin
      tck_cycle(1, 1, 0, wi[i], b);
      wo[i] = b;
    end
    tck_cycle(0, 0, 0, 0, b);
    tck_cycle(0, 0, 1, 0, b);
    tck_cycle(0, 0, 0, 0, b);
  endtask

  logic [7:0] rxq [$];
  task automatic send_byte(input logic [7:0] v);
    logic [9:0] r;
    for (int tries = 0; tries < 1000; tries++) begin
      scan({2'b01, v}, r);
      if (r[8]) rxq.push_back(r[7:0]);
      if (!r[9]) return;
      scan(10'h000, r);
      if (r[8]) rxq.push_back(r[7:0]);
    end
    fail("a byte was rejected 1000 times");
  endtask
  // wait for n reply bytes; ok = 0 after `limit` scans with no reply
  logic [7:0] rep [0:7];
  task automatic recv(input int n, input int limit, output bit ok);
    logic [9:0] r;
    int got;
    got = 0;
    ok = 1'b1;
    for (int tries = 0; got < n; tries++) begin
      if (rxq.size() > 0) begin rep[got] = rxq.pop_front(); got++; end
      else if (tries >= limit) begin ok = 1'b0; return; end
      else begin
        scan(10'h000, r);
        if (r[8]) rxq.push_back(r[7:0]);
      end
    end
  endtask
  task automatic cmd1(input logic [7:0] c0, input int nrep);
    bit ok;
    send_byte(c0);
    recv(nrep, 20000, ok);
    if (!ok) fail($sformatf("no reply from the unit to %s", c0));
  endtask
  task automatic cmd6(input logic [7:0] c0, c1, c2, c3, c4, c5, input int nrep);
    bit ok;
    send_byte(c0); send_byte(c1); send_byte(c2); send_byte(c3); send_byte(c4); send_byte(c5);
    recv(nrep, 20000, ok);
    if (!ok) fail("no reply from the unit to B");
  endtask
  task automatic status(output logic [7:0] st);
    cmd1("S", 4);
    st = rep[1];
  endtask
  task automatic wait_stopped(input string what);
    logic [7:0] st;
    for (int i = 0; i < 400; i++) begin
      status(st);
      if (st[0]) return;
    end
    fail($sformatf("%s: the core did not stop", what));
  endtask

  function automatic logic [15:0] word(input logic [15:0] at);
    return {mem[at + 16'd1], mem[at]};
  endfunction
  task automatic wait_mem(input logic [15:0] at, input logic [7:0] want, input string what);
    for (int i = 0; i < 40000 && mem[at] !== want; i++) @(posedge clk);
    if (mem[at] !== want) fail($sformatf("%s: %02h at %04h, not %02h", what, mem[at], at, want));
  endtask

  logic [7:0] st;
  logic [15:0] w2;
  bit ok;
  integer n_noreply, m1_0;

  initial begin
    for (int i = 0; i < 65536; i++) mem[i] = 8'h00;
    $readmemh("build/dbg_ctl_prog.hex", mem, 0, 32767);
    repeat (5) @(posedge clk);
    #20 reset_n = 1'b1;
    repeat (300) @(posedge clk);

    // 1. the unit works; a breakpoint at loop2
    cmd1("N", 1);
    cmd1("H", 1);
    wait_stopped("halt");
    cmd6("B", 8'd0, LOOP2[7:0], LOOP2[15:8], 8'h00, 8'h01, 1);
    cmd1("C", 1);
    status(st);
    if (st[0]) fail("stopped after C");
    if (!dut.ctl_dbg) fail("ctl_dbg is 0 before the removal");
    repeat (1000) @(posedge clk);
    if (mem[DONE] !== 8'h00) fail("the program removed the unit by itself");

    // 2. the program removes the unit
    go = 8'h01;
    fork
      begin
        // the host asks for a stop at the same time
        for (int i = 0; i < 300 && mem[DONE] !== 8'h55; i++) begin
          send_byte("H");
          recv(1, 50, ok);
          if (ok) begin send_byte("C"); recv(1, 50, ok); end
        end
      end
      wait_mem(DONE, 8'h55, "removal");
    join
    rxq.delete();
    watch = 1'b1;
    if (dut.ctl_dbg) fail("ctl_dbg is 1 after the command 00h");
    repeat (2000) @(posedge clk);
    w2 = word(WORK2);
    m1_0 = n_m1;
    n_noreply = 0;
    for (int i = 0; i < 6; i++) begin
      send_byte("H");
      recv(1, 200, ok);
      if (!ok) n_noreply++;
      send_byte("S");
      recv(4, 200, ok);
      if (!ok) n_noreply++;
    end
    repeat (3000) @(posedge clk);
    if (n_noreply != 12) fail($sformatf("the host got a reply %0d times of 12 after the removal", 12 - n_noreply));
    if (word(WORK2) == w2) fail("the core does not run after the removal");
    if (n_m1 - m1_0 < 100) fail("too few opcode fetches after the removal");
    if (n_idle) fail($sformatf("the bus was idle for %0d clocks after the removal", n_idle));
    if (n_stopped) fail($sformatf("the unit stopped the core for %0d clocks after the removal", n_stopped));
    if (n_xcyc) fail($sformatf("%0d cycles of the memory port after the removal", n_xcyc));
    if (word(WORK2) < 16'd10) fail("the core never reached loop2 (the breakpoint stopped it?)");
    watch = 1'b0;

    // 3. a reset gives the unit back, with no breakpoint
    go = 8'h00;
    reset_n = 1'b0;
    repeat (6) @(posedge clk);
    reset_n = 1'b1;
    repeat (300) @(posedge clk);
    if (!dut.ctl_dbg) fail("ctl_dbg is 0 after the reset");
    cmd1("N", 1);
    cmd1("H", 1);
    wait_stopped("halt after the reset");
    cmd1("C", 1);
    go = 8'h03;                        // to loop2 without a removal
    repeat (4000) @(posedge clk);
    status(st);
    if (st[0]) fail("the breakpoint of before the removal is still there");
    if (word(WORK2) == 16'h0000) fail("the program did not reach loop2 after the reset");
    cmd1("H", 1);
    wait_stopped("halt in loop2 after the reset");

    $display("tb_dbg_ctl at %0d MHz: %0d clocks of the removed unit watched, %0d failures",
             500 / HALF, 5000, fails);
    if (fails == 0) $display("PASS"); else $display("FAIL");
    $finish;
  end

  initial begin
    #(300_000_000);
    $display("FAIL: timeout");
    $finish;
  end

endmodule
