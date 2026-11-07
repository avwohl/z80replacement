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
//   1. stops it with H, and checks that the bus is idle while it is stopped,
//      except for refresh cycles (/RFSH and /MREQ, rows counting up)
//   2. reads PC and the bank (register 15, from the program's OUT to 78h)
//   3. reads memory with M and writes memory with P, through bus cycles
//  3b. reads and writes another bank with K (`monitor bank XX`): the memory
//      port writes the bank to ports 78h and 7Ch, and then the old values
//  3c. a bus hold at a stop: /BUSACK, a floating bus, no refresh, and a
//      resume that waits for the end of the hold
//   4. stops it at a breakpoint on sub, and steps one instruction with T
//   5. lets it run to the end, and checks the results in memory
//
// A wrong T1 after a resume, or a cycle that a stop cuts, gives wrong results
// in step 5.
//
// Then the program runs its phase 2 (IM 1, interrupts on), and the bench does
// the interrupt cases of docs/debugger.md, item 7:
//
//   6. a step over an instruction while /INT is low
//   7. an NMI edge while the core is stopped, then a step
//   8. a breakpoint in the INT handler, and a step there while /INT is low
//      again (IFF1 is 0, so the step must not take the interrupt)
//
// The unit does not stop at an interrupt acknowledge: the acknowledge belongs
// to the instruction before it.  So a step that ends where the core takes an
// interrupt stops at the first instruction of the handler, with the return
// address on the stack.

`timescale 1ns/100ps

module tb_dbg #(
    parameter int  HALF = 50,          // half a T-state in ns: 10 MHz
    parameter real TCKH = 83.0         // half a TCK period in ns: about 6 MHz
);

  // addresses from the listing of dbg_prog.z80
  localparam logic [15:0] SUB = 16'h0128, COUNT = 16'h8000, SUM = 16'h8002,
                          DONE = 16'h8004, ICOUNT = 16'h8006,
                          NCOUNT = 16'h8008, WORK = 16'h800A,
                          LOOP2 = 16'h0183, LOOP2_END = 16'h018C,
                          ISR = 16'h0200;

  logic clk = 1'b0;
  always #(HALF) clk = ~clk;

  integer seed = 32'h0DB6;
  integer fails = 0;
  task automatic fail(input string what);
    if (fails < 20) $display("  FAIL at %0t ns: %0s", $time, what);
    fails = fails + 1;
  endtask

  // --------------------------------------------------------------- the module
  logic reset_n = 1'b0, wait_n = 1'b1, int_n = 1'b1, nmi_n = 1'b1, busrq_n = 1'b1;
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
      .clk (clk), .reset_n (reset_n), .wait_n (wait_n), .int_n (int_n),
      .nmi_n (nmi_n), .busrq_n (busrq_n), .d_in (b_d), .a (a), .d_out (d_out),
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
  // The bank latch of port 78h.  Bank 85h shows `alt` in the low 32 KB; every
  // other bank shows `mem`, so the program runs in any bank it selects.
  logic [7:0] latch78 = 8'h00, latch7c = 8'h00;
  logic [7:0] alt [0:32767];
  function automatic logic alt_sel(input logic [15:0] at);
    return latch78 == 8'h85 && !at[15];
  endfunction

  // the I/O writes, {high address byte, port, data}
  logic [23:0] plog [$];

  always_comb begin
    resp_en = 1'b0;
    resp    = 8'h00;
    if (!b_rd_n && !b_mreq_n)      begin resp_en = 1'b1; resp = alt_sel(b_a) ? alt[b_a[14:0]] : mem[b_a]; end
    else if (!b_rd_n && !b_iorq_n) begin resp_en = 1'b1; resp = 8'hA5;    end
    else if (!m1_n && !b_iorq_n)   begin resp_en = 1'b1; resp = 8'hFF;    end
  end
  always @(posedge clk) #1 if (d_drive && resp_en) fail("two drivers on the data bus");

  logic [15:0] la;  logic [7:0] ld;  logic lm = 1'b0, li = 1'b0;
  integer n_mrd = 0, n_mwr = 0;
  always @(posedge clk) if (!b_wr_n) begin la = b_a; ld = b_d; lm = !b_mreq_n; li = !b_iorq_n; end
  always @(posedge b_wr_n) if (reset_n) begin
    if (lm) begin
      if (alt_sel(la)) alt[la[14:0]] = ld; else mem[la] = ld;
      n_mwr = n_mwr + 1;
    end else if (li) begin
      plog.push_back({la, ld});
      if (la[7:0] == 8'h78) latch78 = ld;
      if (la[7:0] == 8'h7C) latch7c = ld;
    end else fail("/WR without /MREQ or /IORQ");
  end
  always @(negedge b_rd_n) #1 if (!b_mreq_n && m1_n) n_mrd = n_mrd + 1;

  // /INT: the bench pulls it low, and the acknowledge (/M1 and /IORQ) lets it
  // go, as the interrupt logic of a peripheral does
  integer n_ack = 0;
  always @(negedge b_iorq_n) if (!m1_n) begin n_ack = n_ack + 1; int_n = 1'b1; end

  // /WAIT: random, so that the cycles of the debug memory port get wait states
  always @(posedge clk) begin #10; wait_n = ($random(seed) & 3) != 0; end

  // While the unit has the core stopped, outside its own memory cycles, the
  // bus must be idle, except for refresh cycles.  A refresh is /MREQ with
  // /RFSH, no /M1 and no /RD, and the rows count up by one.
  logic check_idle = 1'b0;
  integer n_rf = 0, n_rf_all = 0, n_m1 = 0;
  logic [6:0] last_row;
  logic       have_row = 1'b0;
  always @(posedge check_idle) begin n_rf = 0; have_row = 1'b0; end
  always @(negedge mreq_n) if (rfsh_n == 1'b0) n_rf_all = n_rf_all + 1;
  always @(negedge m1_n) n_m1 = n_m1 + 1;
  always @(negedge b_mreq_n) #1 if (check_idle) begin
    if (rfsh_n || !m1_n || !b_rd_n)
      fail($sformatf("at a stop: /MREQ with /RFSH %b /M1 %b /RD %b", rfsh_n, m1_n, b_rd_n));
    if (have_row && b_a[6:0] !== last_row + 7'd1)
      fail($sformatf("refresh row %02h after %02h", b_a[6:0], last_row));
    last_row = b_a[6:0];
    have_row = 1'b1;
    n_rf = n_rf + 1;
  end
  always @(negedge clk) #2 if (check_idle)
    if (!m1_n || (!b_mreq_n && rfsh_n) || !b_iorq_n || !b_rd_n || !b_wr_n || d_drive)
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
  task automatic cmd3(input logic [7:0] c0, c1, c2, input int nrep);
    cb[0] = c0; cb[1] = c1; cb[2] = c2; cmd(3, nrep);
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

  // two bytes of memory, read by the unit through bus cycles
  task automatic read_word(input logic [15:0] at, output logic [15:0] v);
    cmd4("M", at[7:0], at[15:8], 8'd2, 3);
    v = {rep[2], rep[1]};
  endtask

  function automatic logic [15:0] word(input logic [15:0] at);
    return {mem[at + 16'd1], mem[at]};
  endfunction

  // the address after the instruction at pc, in loop2 of dbg_prog.z80
  function automatic logic [15:0] next_pc(input logic [15:0] pc);
    case (mem[pc])
      8'h2A, 8'h22: return pc + 16'd3;
      8'h23:        return pc + 16'd1;
      8'h18:        return pc + 16'd2 + {{8{mem[pc + 16'd1][7]}}, mem[pc + 16'd1]};
      default:      return 16'hFFFF;
    endcase
  endfunction

  task automatic idle_for(input int n);
    @(posedge clk);  check_idle = 1'b1;
    repeat (n) @(posedge clk);
    check_idle = 1'b0;
  endtask

  // a stop in loop2, with its PC and SP.  A halt can come while a handler
  // finishes; then the core runs on and the bench halts it again.
  task automatic stop_in_loop2(input string what, output logic [15:0] pc,
                               output logic [15:0] sp);
    for (int i = 0; i < 20; i++) begin
      cmd1("H", 1);
      wait_stopped(8'h08, what);
      read_reg(8'd11, pc);
      if (pc >= LOOP2 && pc < LOOP2_END) break;
      cmd1("C", 1);
      repeat (100) @(posedge clk);
    end
    read_reg(8'd10, sp);
    if (pc < LOOP2 || pc >= LOOP2_END)
      fail($sformatf("%s: stop at %04h, not in loop2", what, pc));
  endtask

  task automatic wait_mem(input logic [15:0] at, input logic [15:0] want,
                          input string what);
    for (int i = 0; i < 20000 && word(at) !== want; i++) @(posedge clk);
    if (word(at) !== want)
      fail($sformatf("%s: %04h at %04h, not %04h", what, word(at), at, want));
  endtask

  // ----------------------------------------------------------------- the test
  logic [15:0] v, pc0, sp0, w;
  logic  [7:0] st;
  integer mrd0, mwr0, ack0;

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
    if (n_rf < 8) fail($sformatf("%0d refresh cycles in 40 T-states at a stop, not 8 or more", n_rf));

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

    // 3b. the bank view on the bus
    for (int i = 0; i < 32768; i++) alt[i] = 8'h00;
    {alt[16'h1000], alt[16'h1001], alt[16'h1002], alt[16'h1003]} = 32'h5AA5C33C;
    {mem[16'h1000], mem[16'h1001], mem[16'h1002], mem[16'h1003]} = 32'h01020304;
    if (latch78 !== 8'h8E) fail($sformatf("bank latch %02h before K, not 8E", latch78));
    cmd3("K", 8'h01, 8'h85, 1);
    status(st);
    if (!st[4]) fail($sformatf("K: status %02h without the override bit", st));
    plog.delete();
    cmd4("M", 8'h00, 8'h10, 8'h04, 5);
    if ({rep[1], rep[2], rep[3], rep[4]} !== 32'h5AA5C33C)
      fail($sformatf("K M: %02h %02h %02h %02h, not the bytes of bank 85",
                     rep[1], rep[2], rep[3], rep[4]));
    if (plog.size() != 16)
      fail($sformatf("K M: %0d I/O writes, not 4 for each of 4 bytes", plog.size()));
    else for (int i = 0; i < 16; i += 4)
      if (plog[i] !== 24'h857885 || plog[i + 1] !== 24'h857C85 ||
          plog[i + 2] !== 24'h8E788E || plog[i + 3] !== 24'h007C00)
        fail($sformatf("K M: I/O writes %06h %06h %06h %06h", plog[i], plog[i + 1],
                       plog[i + 2], plog[i + 3]));
    if (latch78 !== 8'h8E || latch7c !== 8'h00)
      fail($sformatf("K M: bank latches %02h %02h after, not 8E 00", latch78, latch7c));
    cmd6("P", 8'h04, 8'h10, 8'h02, 8'h11, 8'h22, 1);
    if ({alt[16'h1004], alt[16'h1005]} !== 16'h1122) fail("K P: bank 85 not written");
    if ({mem[16'h1004], mem[16'h1005]} !== 16'h0000) fail("K P: wrote the bank of the program");
    plog.delete();
    cmd4("M", 8'h00, 8'h90, 8'h01, 2);
    if (rep[1] !== 8'hA1) fail($sformatf("K M 9000: %02h, not A1", rep[1]));
    if (plog.size() != 0) fail("K M 9000: I/O writes for the high 32 KB");
    cmd3("K", 8'h00, 8'h00, 1);
    status(st);
    if (st[4]) fail("K off: the override bit is still set");
    cmd4("M", 8'h00, 8'h10, 8'h04, 5);
    if ({rep[1], rep[2], rep[3], rep[4]} !== 32'h01020304)
      fail("K off: M does not read the bank of the program");
    if (plog.size() != 0) fail("K off: I/O writes");
    read_reg(8'd15, v);
    if (v[7:0] !== 8'h8E) fail($sformatf("K: the bank copy is %02h, not 8E", v[7:0]));

    // 3c. a bus hold at a stop
    busrq_n = 1'b0;
    for (int i = 0; i < 20 && busak_n; i++) @(posedge clk);
    if (busak_n) fail("hold: no /BUSACK at a stop");
    @(negedge clk);  #2;
    if (!aoe_n || !coe_n) fail("hold: the bus is driven while /BUSACK is low");
    mrd0 = n_rf_all;
    repeat (40) @(posedge clk);
    if (n_rf_all != mrd0) fail("hold: refresh cycles during the hold");
    // a resume during the hold waits for the end of the hold
    cmd1("C", 1);
    mwr0 = n_m1;
    repeat (50) @(posedge clk);
    if (n_m1 != mwr0) fail("hold: the core ran during the hold");
    if (busak_n || !aoe_n) fail("hold: the hold ended while /BUSREQ was low");
    busrq_n = 1'b1;
    for (int i = 0; i < 10 && !busak_n; i++) @(posedge clk);
    if (!busak_n) fail("hold: /BUSACK still low after /BUSREQ went high");
    repeat (50) @(posedge clk);
    if (n_m1 == mwr0) fail("hold: the core did not run after the hold");
    cmd1("H", 1);
    wait_stopped(8'h08, "halt after the hold");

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

    // phase 2 is running when WORK counts
    for (int i = 0; i < 20000 && word(WORK) < 16'd3; i++) @(posedge clk);
    if (word(WORK) < 16'd3) fail("phase 2 did not start");

    // 6. a step over an instruction while /INT is low
    stop_in_loop2("INT step: halt", pc0, sp0);
    read_reg(8'd14, v);
    if (v[0] !== 1'b1) fail($sformatf("INT step: IFF1 is 0 (reg 14 %04h)", v));
    ack0  = n_ack;
    int_n = 1'b0;
    idle_for(40);                         // a low /INT does not move a stopped core
    if (n_ack != ack0) fail("INT step: an acknowledge while stopped");
    cmd1("T", 1);
    wait_stopped(8'h04, "INT step");
    read_reg(8'd11, v);
    if (v !== 16'h0038) fail($sformatf("INT step: stop at %04h, not 0038", v));
    if (n_ack - ack0 != 1)
      fail($sformatf("INT step: %0d acknowledges, not 1", n_ack - ack0));
    if (int_n !== 1'b1) fail("INT step: /INT still low");
    read_reg(8'd10, v);
    if (v !== sp0 - 16'd2) fail($sformatf("INT step: SP %04h, not %04h", v, sp0 - 16'd2));
    read_word(v, w);
    if (w !== next_pc(pc0))
      fail($sformatf("INT step: return address %04h, not %04h (step from %04h)",
                     w, next_pc(pc0), pc0));
    read_reg(8'd14, v);
    if (v[1:0] !== 2'b00) fail($sformatf("INT step: IFF2 IFF1 %b, not 00", v[1:0]));
    idle_for(20);
    cmd1("C", 1);
    wait_mem(ICOUNT, 16'd1, "INT step: ICOUNT");

    // 7. an NMI edge while the core is stopped, then a step
    stop_in_loop2("NMI: halt", pc0, sp0);
    @(posedge clk);  check_idle = 1'b1;
    repeat (5) @(posedge clk);
    nmi_n = 1'b0;
    repeat (3) @(posedge clk);
    nmi_n = 1'b1;
    repeat (20) @(posedge clk);
    check_idle = 1'b0;
    status(st);
    if (!st[0]) fail("NMI: the edge started the core");
    if (word(NCOUNT) !== 16'd0) fail("NMI: the handler ran while stopped");
    cmd1("T", 1);
    wait_stopped(8'h04, "NMI step");
    read_reg(8'd11, v);
    if (v !== 16'h0066) fail($sformatf("NMI step: stop at %04h, not 0066", v));
    read_reg(8'd10, v);
    if (v !== sp0 - 16'd2) fail($sformatf("NMI step: SP %04h, not %04h", v, sp0 - 16'd2));
    read_word(v, w);
    if (w !== next_pc(pc0))
      fail($sformatf("NMI step: return address %04h, not %04h (step from %04h)",
                     w, next_pc(pc0), pc0));
    read_reg(8'd14, v);
    if (v[1:0] !== 2'b10) fail($sformatf("NMI step: IFF2 IFF1 %b, not 10", v[1:0]));
    cmd1("C", 1);
    wait_mem(NCOUNT, 16'd1, "NMI: NCOUNT");
    repeat (2000) @(posedge clk);
    if (word(NCOUNT) !== 16'd1) fail($sformatf("NMI: NCOUNT %04h, not 1", word(NCOUNT)));

    // 8. a breakpoint in the INT handler
    cmd6("B", 8'd0, ISR[7:0], ISR[15:8], 8'h00, 8'h01, 1);
    ack0  = n_ack;
    int_n = 1'b0;
    wait_stopped(8'h02, "INT breakpoint");
    read_reg(8'd11, v);
    if (v !== ISR) fail($sformatf("INT breakpoint: stop at %04h, not %04h", v, ISR));
    if (n_ack - ack0 != 1)
      fail($sformatf("INT breakpoint: %0d acknowledges, not 1", n_ack - ack0));
    read_reg(8'd14, v);
    if (v[0] !== 1'b0) fail("INT breakpoint: IFF1 is 1 in the handler");
    read_reg(8'd10, sp0);
    read_word(sp0, w);
    if (w < LOOP2 || w >= LOOP2_END)
      fail($sformatf("INT breakpoint: return address %04h, not in loop2", w));
    idle_for(20);
    // /INT low again: with IFF1 0 the step must not take it
    ack0  = n_ack;
    int_n = 1'b0;
    cmd1("T", 1);
    wait_stopped(8'h04, "handler step");
    read_reg(8'd11, v);
    if (v !== ISR + 16'd1) fail($sformatf("handler step: stop at %04h, not %04h", v, ISR + 16'd1));
    if (n_ack != ack0) fail("handler step: an acknowledge with IFF1 0");
    // without the breakpoint the handler ends (EI, RETI) and the core takes the
    // /INT that is still low: the handler runs once more
    cmd6("B", 8'd0, ISR[7:0], ISR[15:8], 8'h00, 8'h00, 1);
    cmd1("C", 1);
    wait_mem(ICOUNT, 16'd3, "INT breakpoint: ICOUNT");
    if (n_ack - ack0 != 1)
      fail($sformatf("INT breakpoint: %0d acknowledges after the step, not 1", n_ack - ack0));

    // the program still runs, and no interrupt comes from nowhere
    w = word(WORK);
    repeat (2000) @(posedge clk);
    if (word(WORK) == w) fail("phase 2 stopped counting");
    if (word(ICOUNT) !== 16'd3 || word(NCOUNT) !== 16'd1)
      fail($sformatf("at the end: ICOUNT %04h NCOUNT %04h, not 3 and 1",
                     word(ICOUNT), word(NCOUNT)));
    if (n_ack != 3) fail($sformatf("%0d acknowledges in all, not 3", n_ack));

    $display("tb_dbg at %0d MHz, TCK %0.1f MHz: %0d rejected bytes, %0d acknowledges, %0d failures",
             500 / HALF, 500.0 / TCKH, rejects, n_ack, fails);
    if (fails == 0) $display("PASS"); else $display("FAIL");
    $finish;
  end

  initial begin
    #(200_000_000);
    $display("FAIL: timeout");
    $finish;
  end

endmodule
