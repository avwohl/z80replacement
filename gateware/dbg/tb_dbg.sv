// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of the debug path of the module (docs/debugger.md): z80r_bus with
// DEBUG = 1, the debug unit on ER1, a model of the JTAGG outputs, and a host
// that follows the rules of the link register (JtagLink of z80fpga's
// z80dbg_bridge.py).  The bus model has memory and ports, pull-ups on the
// strobes, and a random /WAIT.
//
// The bench runs dbg_prog.z80 and, while it runs:
//
//   1. stops it with H, and checks that the bus is idle while it is stopped
//   2. reads PC and the bank (register 15, from the program's OUT to 78h)
//   3. reads memory with M and writes memory with P, through bus cycles
//   4. stops it at a breakpoint on sub, and steps one instruction with T
//   5. lets it run to the end, and checks the results in memory
//
// A wrong T1 after a resume, or a cycle that a stop cuts, gives wrong results
// in step 5.

`timescale 1ns/100ps

module tb_dbg #(
    parameter int  HALF = 50,          // half a T-state in ns: 10 MHz
    parameter real TCKH = 83.0         // half a TCK period in ns: about 6 MHz
);

  localparam logic [15:0] SUB = 16'h011D, COUNT = 16'h8000, SUM = 16'h8002,
                          DONE = 16'h8004;

  logic clk = 1'b0;
  always #(HALF) clk = ~clk;

  integer seed = 32'h0DB6;
  integer fails = 0;
  task automatic fail(input string what);
    if (fails < 20) $display("  FAIL at %0t ns: %0s", $time, what);
    fails = fails + 1;
  endtask

  // --------------------------------------------------------------- the module
  logic reset_n = 1'b0, wait_n = 1'b1;
  wire [15:0] a;
  wire  [7:0] d_out;
  wire        d_drive, mreq_n, iorq_n, rd_n, wr_n, m1_n, rfsh_n, halt_n, busak_n;
  wire        aoe_n, coe_n, stopped;
  logic       jtck = 1'b0, jtdi = 1'b0, jce1 = 1'b0, jshift = 1'b0;
  logic       jupdate = 1'b0, jrstn = 1'b1;
  wire        jtdo1;

  logic [7:0] mem [0:65535];
  logic [7:0] resp;
  logic       resp_en;
  wire  [7:0] b_d      = d_drive ? d_out : (resp_en ? resp : 8'hzz);
  wire [15:0] b_a      = aoe_n ? 16'hzzzz : a;
  wire        b_mreq_n = coe_n ? 1'b1 : mreq_n;
  wire        b_iorq_n = coe_n ? 1'b1 : iorq_n;
  wire        b_rd_n   = coe_n ? 1'b1 : rd_n;
  wire        b_wr_n   = coe_n ? 1'b1 : wr_n;

  z80r_bus #(.DEBUG (1'b1), .DBG_TIMEOUT_CLKS (2000)) dut (
      .clk (clk), .reset_n (reset_n), .wait_n (wait_n), .int_n (1'b1),
      .nmi_n (1'b1), .busrq_n (1'b1), .d_in (b_d), .a (a), .d_out (d_out),
      .d_drive (d_drive), .mreq_n (mreq_n), .iorq_n (iorq_n), .rd_n (rd_n),
      .wr_n (wr_n), .m1_n (m1_n), .rfsh_n (rfsh_n), .halt_n (halt_n),
      .busak_n (busak_n), .aoe_n (aoe_n), .coe_n (coe_n),
      .jt_tck (jtck), .jt_tdi (jtdi), .jt_ce1 (jce1), .jt_shift (jshift),
      .jt_update (jupdate), .jt_rstn (jrstn), .jt_tdo1 (jtdo1),
      .dbg_stopped (stopped)
  );

  // ------------------------------------------------------------ the bus model
  // memory and ports answer at once; a write takes its address and data from
  // the last rising edge before /WR goes high
  always_comb begin
    resp_en = 1'b0;
    resp    = 8'h00;
    if (!b_rd_n && !b_mreq_n)      begin resp_en = 1'b1; resp = mem[b_a]; end
    else if (!b_rd_n && !b_iorq_n) begin resp_en = 1'b1; resp = 8'hA5;    end
    else if (!m1_n && !b_iorq_n)   begin resp_en = 1'b1; resp = 8'hFF;    end
  end
  always @(posedge clk) #1 if (d_drive && resp_en) fail("two drivers on the data bus");

  logic [15:0] la;  logic [7:0] ld;  logic lm = 1'b0, li = 1'b0;
  integer n_mrd = 0, n_mwr = 0;
  always @(posedge clk) if (!b_wr_n) begin la = b_a; ld = b_d; lm = !b_mreq_n; li = !b_iorq_n; end
  always @(posedge b_wr_n) if (reset_n) begin
    if (lm) begin mem[la] = ld; n_mwr = n_mwr + 1; end
    else if (!li) fail("/WR without /MREQ or /IORQ");
  end
  always @(negedge b_rd_n) #1 if (!b_mreq_n && m1_n) n_mrd = n_mrd + 1;

  // /WAIT: random, so that the cycles of the debug memory port get wait states
  always @(posedge clk) begin #10; wait_n = ($random(seed) & 3) != 0; end

  // While the unit has the core stopped, outside its own memory cycles, the
  // bus must be idle.
  logic check_idle = 1'b0;
  always @(negedge clk) #2 if (check_idle)
    if (!m1_n || !b_mreq_n || !b_iorq_n || !b_rd_n || !b_wr_n || d_drive)
      fail($sformatf("bus not idle at a stop: /M1 %b /MREQ %b /IORQ %b /RD %b /WR %b drive %b",
                     m1_n, b_mreq_n, b_iorq_n, b_rd_n, b_wr_n, d_drive));

  // ----------------------------------------------------------- JTAGG and host
  // One TCK cycle in a TAP state: the JTAGG levels of that state, then the
  // rising edge on which the link samples them.
  task automatic tck_cycle(input logic ce1, input logic shf, input logic upd,
                           input logic di, output logic dout);
    jce1 = ce1;  jshift = shf;  jupdate = upd;  jtdi = di;
    #(TCKH);
    dout = jtdo1;                       // TDO before the rising edge
    jtck = 1'b1;
    #(TCKH);
    jtck = 1'b0;
  endtask

  // One DR scan of ER1 from Run-Test/Idle: Select-DR, Capture-DR, 10 x
  // Shift-DR, Exit1-DR, Update-DR, Run-Test/Idle.
  task automatic scan(input logic [9:0] wi, output logic [9:0] wo);
    logic b;
    tck_cycle(0, 0, 0, 0, b);           // Select-DR-Scan
    tck_cycle(1, 0, 0, 0, b);           // Capture-DR
    for (int i = 0; i < 10; i++) begin
      tck_cycle(1, 1, 0, wi[i], b);     // Shift-DR
      wo[i] = b;
    end
    tck_cycle(0, 0, 0, 0, b);           // Exit1-DR
    tck_cycle(0, 0, 1, 0, b);           // Update-DR
    tck_cycle(0, 0, 0, 0, b);           // Run-Test/Idle
  endtask

  logic [7:0] rxq [$];
  integer rejects = 0;

  task automatic send_byte(input logic [7:0] v);
    logic [9:0] r;
    for (int tries = 0; tries < 1000; tries++) begin
      scan({2'b01, v}, r);
      if (r[8]) rxq.push_back(r[7:0]);
      if (!r[9]) return;
      rejects = rejects + 1;
      scan(10'h000, r);                 // HV = 0 clears the sticky flag
      if (r[8]) rxq.push_back(r[7:0]);
    end
    fail("a byte was rejected 1000 times");
  endtask

  task automatic recv_byte(output logic [7:0] v);
    logic [9:0] r;
    for (int tries = 0; tries < 20000; tries++) begin
      if (rxq.size() > 0) begin v = rxq.pop_front(); return; end
      scan(10'h000, r);
      if (r[8]) rxq.push_back(r[7:0]);
    end
    fail("no reply from the unit");
    v = 8'h00;
  endtask

  // a command (the first n bytes of cb) and its reply (nrep bytes in rep);
  // the reply starts with the command byte
  logic [7:0] cb  [0:7];
  logic [7:0] rep [0:259];
  task automatic cmd(input int n, input int nrep);
    logic [7:0] b;
    for (int i = 0; i < n; i++) send_byte(cb[i]);
    for (int i = 0; i < nrep; i++) begin recv_byte(b); rep[i] = b; end
    if (rep[0] !== cb[0])
      fail($sformatf("command %s: reply %02h, not the command byte", cb[0], rep[0]));
  endtask
  task automatic cmd1(input logic [7:0] c0, input int nrep);
    cb[0] = c0; cmd(1, nrep);
  endtask
  task automatic cmd2(input logic [7:0] c0, c1, input int nrep);
    cb[0] = c0; cb[1] = c1; cmd(2, nrep);
  endtask
  task automatic cmd4(input logic [7:0] c0, c1, c2, c3, input int nrep);
    cb[0] = c0; cb[1] = c1; cb[2] = c2; cb[3] = c3; cmd(4, nrep);
  endtask
  task automatic cmd6(input logic [7:0] c0, c1, c2, c3, c4, c5, input int nrep);
    cb[0] = c0; cb[1] = c1; cb[2] = c2; cb[3] = c3; cb[4] = c4; cb[5] = c5;
    cmd(6, nrep);
  endtask
  task automatic cmd7(input logic [7:0] c0, c1, c2, c3, c4, c5, c6, input int nrep);
    cb[0] = c0; cb[1] = c1; cb[2] = c2; cb[3] = c3; cb[4] = c4; cb[5] = c5;
    cb[6] = c6; cmd(7, nrep);
  endtask

  task automatic status(output logic [7:0] st);
    cmd1("S", 4);
    st = rep[1];
  endtask

  task automatic wait_stopped(input logic [7:0] why, input string what);
    logic [7:0] st;
    for (int i = 0; i < 400; i++) begin
      status(st);
      if (st[0]) begin
        if ((st & why) == 8'h00) fail($sformatf("%s: status %02h", what, st));
        return;
      end
    end
    fail($sformatf("%s: the core did not stop", what));
  endtask

  task automatic read_reg(input logic [7:0] n, output logic [15:0] v);
    cmd2("R", n, 3);
    v = {rep[2], rep[1]};
  endtask

  // ----------------------------------------------------------------- the test
  logic [15:0] v;
  logic  [7:0] st;
  integer mrd0, mwr0;

  initial begin
    for (int i = 0; i < 65536; i++) mem[i] = 8'h00;
    $readmemh("build/dbg_prog.hex", mem, 0, 32767);
    repeat (5) @(posedge clk);
    #20 reset_n = 1'b1;
    repeat (300) @(posedge clk);

    cmd1("N", 1);
    status(st);
    if (st[0]) fail("stopped after reset");

    // 1. halt, and an idle bus
    cmd1("H", 1);
    wait_stopped(8'h08, "halt");
    @(posedge clk);  check_idle = 1'b1;
    repeat (40) @(posedge clk);
    check_idle = 1'b0;

    // 2. registers
    read_reg(8'd11, v);
    $display("  halted at PC %04h", v);
    read_reg(8'd15, v);
    if (v[7:0] !== 8'h8E) fail($sformatf("bank %02h, not 8E", v[7:0]));

    // 3. memory through bus cycles
    mrd0 = n_mrd;
    cmd4("M", 8'h00, 8'h01, 8'h04, 5);
    for (int i = 0; i < 4; i++)
      if (rep[1 + i] !== mem[16'h0100 + i])
        fail($sformatf("M byte %0d: %02h, memory %02h", i, rep[1 + i], mem[16'h0100 + i]));
    if (n_mrd - mrd0 != 4) fail($sformatf("M made %0d memory reads, not 4", n_mrd - mrd0));
    mwr0 = n_mwr;
    cmd7("P", 8'h00, 8'h90, 8'h03, 8'hA1, 8'hB2, 8'hC3, 1);
    if ({mem[16'h9000], mem[16'h9001], mem[16'h9002]} !== 24'hA1B2C3)
      fail("P did not write 9000h to 9002h");
    if (n_mwr - mwr0 != 3) fail($sformatf("P made %0d memory writes, not 3", n_mwr - mwr0));
    cmd4("M", 8'h00, 8'h90, 8'h03, 4);
    if ({rep[1], rep[2], rep[3]} !== 24'hA1B2C3) fail("M did not read back the bytes of P");

    // 4. a breakpoint on sub, then one step
    cmd6("B", 8'd0, SUB[7:0], SUB[15:8], 8'h00, 8'h01, 1);
    cmd1("C", 1);
    wait_stopped(8'h02, "breakpoint");
    read_reg(8'd11, v);
    if (v !== SUB) fail($sformatf("breakpoint stop at %04h, not %04h", v, SUB));
    @(posedge clk);  check_idle = 1'b1;
    repeat (20) @(posedge clk);
    check_idle = 1'b0;
    cmd1("T", 1);
    wait_stopped(8'h04, "step");
    read_reg(8'd11, v);
    if (v !== SUB + 16'd3) fail($sformatf("step stop at %04h, not %04h", v, SUB + 16'd3));
    // the breakpoint again, on the next pass
    cmd1("C", 1);
    wait_stopped(8'h02, "second breakpoint");
    read_reg(8'd11, v);
    if (v !== SUB) fail($sformatf("second breakpoint stop at %04h", v));

    // 5. run to the end
    cmd6("B", 8'd0, SUB[7:0], SUB[15:8], 8'h00, 8'h00, 1);
    cmd1("C", 1);
    for (int i = 0; i < 200000 && mem[DONE] !== 8'h55; i++) @(posedge clk);
    if (mem[DONE] !== 8'h55) fail("the program did not reach its end");
    if ({mem[COUNT + 1], mem[COUNT]} !== 16'd200)
      fail($sformatf("COUNT %04h, not 00C8", {mem[COUNT + 1], mem[COUNT]}));
    if ({mem[SUM + 1], mem[SUM]} !== 16'd20100)
      fail($sformatf("SUM %04h, not 4E84", {mem[SUM + 1], mem[SUM]}));

    $display("tb_dbg at %0d MHz, TCK %0.1f MHz: %0d rejected bytes, %0d failures",
             500 / HALF, 500.0 / TCKH, rejects, fails);
    if (fails == 0) $display("PASS"); else $display("FAIL");
    $finish;
  end

  initial begin
    #(200_000_000);
    $display("FAIL: timeout");
    $finish;
  end

endmodule
