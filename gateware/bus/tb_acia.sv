// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of the console ACIA (z80r_acia.sv): z80r_bus with ACIA = 1 at
// 80h, a bus model with memory and ports, a random /WAIT, the 25 MHz clock,
// and the RP2354A end of the serial link at 115200 baud, 8N1.  The program is
// acia_prog.z80.  The bench checks:
//
//   - "HELLO" CR LF on the link
//   - 20 bytes in a row while the program does not read: status 23h (RDRF,
//     TDRE, OVRN), 16 bytes kept in order, status 02h after the reads
//   - 5 bytes through the RX interrupt (IM 1), and their echo on the link
//   - 40 bytes in a row from the program, with a full TX FIFO on the way
//   - no cycle on the bus for ports 80h and 81h; the other ports on the bus
//   - no /RD or /WR without /MREQ or /IORQ, and no two drivers on the data bus
//
// HALF sets the bus clock, so the crossing to clk25 runs with a bus clock
// slower and faster than 25 MHz / 3.

`timescale 1ns/100ps

module tb_acia #(
    parameter int HALF = 68             // half a T-state in ns: about 7.4 MHz
);

  localparam real BIT_NS = 1.0e9 / 115200.0;
  localparam logic [15:0] RES = 16'h8000, BUF = 16'h8100;

  logic clk = 1'b0, clk25 = 1'b0;
  always #(HALF) clk = ~clk;
  always #(20) clk25 = ~clk25;

  integer seed = 32'h0AC1;
  integer fails = 0;
  task automatic fail(input string what);
    if (fails < 20) $display("  FAIL at %0t ns: %0s", $time, what);
    fails = fails + 1;
  endtask

  logic reset_n = 1'b0, wait_n = 1'b1, int_n = 1'b1, nmi_n = 1'b1, busrq_n = 1'b1;
  logic urx = 1'b1;
  wire  utx;
  wire [15:0] a;
  wire  [7:0] d_out;
  wire        d_drive, mreq_n, iorq_n, rd_n, wr_n, m1_n, rfsh_n, halt_n, busak_n;
  wire        aoe_n, coe_n, stopped, jtdo1;

  logic [7:0] mem [0:65535];
  logic [7:0] resp;
  logic       resp_en;
  logic [7:0] go = 8'h00;
  wire  [7:0] b_d      = d_drive ? d_out : (resp_en ? resp : 8'hzz);
  wire [15:0] b_a      = aoe_n ? 16'hzzzz : a;
  wire        b_mreq_n = coe_n ? 1'b1 : mreq_n;
  wire        b_iorq_n = coe_n ? 1'b1 : iorq_n;
  wire        b_rd_n   = coe_n ? 1'b1 : rd_n;
  wire        b_wr_n   = coe_n ? 1'b1 : wr_n;

  z80r_bus #(.DEBUG (1'b0), .ACIA (1'b1), .ACIA_BASE (8'h80)) dut (
      .clk (clk), .reset_n (reset_n), .wait_n (wait_n), .int_n (int_n),
      .nmi_n (nmi_n), .busrq_n (busrq_n), .d_in (b_d), .a (a), .d_out (d_out),
      .d_drive (d_drive), .mreq_n (mreq_n), .iorq_n (iorq_n), .rd_n (rd_n),
      .wr_n (wr_n), .m1_n (m1_n), .rfsh_n (rfsh_n), .halt_n (halt_n),
      .busak_n (busak_n), .aoe_n (aoe_n), .coe_n (coe_n),
      .jt_tck (1'b0), .jt_tdi (1'b0), .jt_ce1 (1'b0), .jt_shift (1'b0),
      .jt_update (1'b0), .jt_rstn (1'b1), .jt_tdo1 (jtdo1),
      .dbg_stopped (stopped),
      .clk25 (clk25), .uart_rx (urx), .uart_tx (utx)
  );

  // ------------------------------------------------------------ the bus model
  always_comb begin
    resp_en = 1'b0;
    resp    = 8'h00;
    if (!b_rd_n && !b_mreq_n)      begin resp_en = 1'b1; resp = mem[b_a]; end
    else if (!b_rd_n && !b_iorq_n) begin resp_en = 1'b1; resp = (b_a[7:0] == 8'h41) ? go : 8'hA5; end
    else if (!m1_n && !b_iorq_n)   begin resp_en = 1'b1; resp = 8'hFF; end
  end
  always @(posedge clk) #1 if (d_drive && resp_en) fail("two drivers on the data bus");

  logic [15:0] la;  logic [7:0] ld;  logic lm = 1'b0, li = 1'b0;
  logic [7:0] last_mark = 8'h00;
  always @(posedge clk) if (!b_wr_n) begin la = b_a; ld = b_d; lm = !b_mreq_n; li = !b_iorq_n; end
  always @(posedge b_wr_n) if (reset_n) begin
    if (lm) mem[la] = ld;
    else if (li) begin if (la[7:0] == 8'h40) last_mark = ld; end
    else fail("/WR without /MREQ or /IORQ");
  end
  integer n_io = 0, n_ack = 0;
  always @(negedge b_iorq_n) #1 if (reset_n) begin
    if (!m1_n) n_ack = n_ack + 1;
    else begin
      n_io = n_io + 1;
      if (b_a[7:1] == 7'h40) fail($sformatf("/IORQ on the bus for ACIA port %02h", b_a[7:0]));
    end
  end
  always @(negedge b_rd_n) #1 if (reset_n && b_mreq_n && b_iorq_n)
    fail("/RD without /MREQ or /IORQ");

  always @(posedge clk) begin #10; wait_n = ($random(seed) & 3) != 0; end

  // ----------------------------------------------- the RP2354A end of the link
  task automatic send(input logic [7:0] b);
    urx = 1'b0;  #(BIT_NS);
    for (int i = 0; i < 8; i++) begin urx = b[i];  #(BIT_NS); end
    urx = 1'b1;  #(BIT_NS);
  endtask

  logic [7:0] got [0:63];
  integer     got_n = 0;
  logic [7:0] rb;
  always @(negedge utx) if (reset_n) begin
    #(BIT_NS * 1.5);
    for (int i = 0; i < 8; i++) begin rb[i] = utx;  #(BIT_NS); end
    if (utx !== 1'b1) fail("no stop bit on the link");
    if (got_n < 64) got[got_n] = rb;
    got_n = got_n + 1;
  end

  // the bytes on the link against a string; then the next part starts empty
  integer bad;
  // crlf: CR and LF after the string.  (iverilog 14 reads a backslash-r in a
  // string literal as the letter r, so the string cannot hold the CR.)
  task check_got(input string want, input bit crlf, input string what);
    bad = (got_n != want.len() + (crlf ? 2 : 0));
    for (int i = 0; i < want.len() && i < got_n; i++) if (got[i] != want[i]) bad = 1;
    if (crlf && got_n == want.len() + 2 &&
        (got[want.len()] != 8'h0D || got[want.len() + 1] != 8'h0A)) bad = 1;
    if (bad) begin
      $write("  link bytes (%0s):", what);
      for (int i = 0; i < got_n && i < 64; i++) $write(" %02h", got[i]);
      $display("");
      fail($sformatf("%0s: %0d bytes on the link, %0d expected", what, got_n, want.len() + (crlf ? 2 : 0)));
    end
    got_n = 0;
  endtask

  // ------------------------------------------------------------------ the run
  // a poll, with a time limit of 20 ms
  integer wn;
  task wait_mark(input logic [7:0] m);
    wn = 0;
    while (last_mark != m && wn < 20000) begin #(1000); wn = wn + 1; end
    if (last_mark != m) fail($sformatf("no mark %0d", m));
  endtask

  // n bytes on the link, with a time limit of 100 bit times for each
  task wait_got(input integer n);
    wn = 0;
    while (got_n < n && wn < n * 100) begin #(BIT_NS); wn = wn + 1; end
    #(BIT_NS);
  endtask

  task automatic expect8(input logic [15:0] at, input logic [7:0] want, input string what);
    if (mem[at] !== want) fail($sformatf("%0s: %04h = %02h, expected %02h", what, at, mem[at], want));
  endtask

  initial begin
    for (int i = 0; i < 65536; i++) mem[i] = 8'h00;
    $readmemh("build/acia_prog.hex", mem, 0, 32767);
    repeat (5) @(posedge clk);
    reset_n = 1'b1;

    wait_mark(8'd1);
    // the program puts the 7 bytes in the TX FIFO at once; the link takes
    // 10 bit times for each
    wait_got(7);
    check_got("HELLO", 1'b1, "HELLO CR LF");

    for (int i = 0; i < 20; i++) send(8'h41 + i);   // A to T, back to back
    #(BIT_NS * 2);
    go = 8'h01;
    wait_mark(8'd2);
    expect8(RES + 0, 8'h23, "status with 20 bytes in");
    expect8(RES + 1, 8'd16, "bytes read");
    for (int i = 0; i < 16; i++) expect8(BUF + i, 8'h41 + i, "byte in the FIFO");
    expect8(RES + 2, 8'h02, "status after the reads");

    for (int i = 0; i < 5; i++) begin
      send(8'h76 + i);                 // v w x y z, with a gap after each
      #(BIT_NS * 3);
    end
    wait_mark(8'd3);
    wait_got(5);
    check_got("vwxyz", 1'b0, "the echo");
    wait_mark(8'd4);
    wait_got(40);
    #(BIT_NS * 20);                    // and no more bytes
    check_got("0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVW", 1'b0, "the burst");
    if (n_ack < 5) fail($sformatf("%0d acknowledges, expected 5 or more", n_ack));
    if (n_io < 3) fail("no I/O on the bus");
    if (halt_n) fail("no HALT");

    $display("tb_acia: HALF %0d ns: %0d I/O cycles on the bus, %0d acknowledges",
             HALF, n_io, n_ack);
    if (fails) $display("FAIL"); else $display("PASS");
    $finish;
  end

endmodule
