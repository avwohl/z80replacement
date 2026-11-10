// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of the control port (z80r_ctl.sv, docs/z80_control.md): z80r_bus
// with CTL = 1 (port EEh), memory mode 1 (page Eh internal RAM), the console
// ACIA at 80h and no debug unit, a bus model with memory and ports, a random
// /WAIT, the 25 MHz clock, and the RP2354A end of the serial link.  The
// program is ctl_prog.z80.  The bench checks:
//
//   - a locked port: IN and OUT at EEh reach the bus, with an answer from the
//     bus model; a key with a wrong byte, a partial key, and a key with a
//     write in the middle do not open the port
//   - 5A 5A 38 30 52 opens the port: the status read has no cycle on the
//     bus, a second read does not close the port, a command with a reserved
//     bit closes it and does nothing
//   - the overlay off: E000h goes to the bus; on again: the old contents
//   - the ACIA off: ports 80h and 81h go to the bus; a removed ACIA with a
//     byte in and the RX interrupt on does not keep /INT low; the bytes of
//     the console that come while it is off are not there when it is back
//   - MOVE: the new base works, the old base goes to the bus
//   - HIDE with every part off: the key does nothing; a bus /RESET gives the
//     port at EEh and the parts back
//   - the I/O cycles on the bus are exactly the expected list (the key bytes
//     of a locked port are on the bus; the cycles of an open port are not)
//   - no /RD or /WR without /MREQ or /IORQ, and no two drivers on the data bus
//
// PLAIN = 1 (ctl_plain_prog.z80): one system removes every part and hides the
// port, then runs a payload; a second system built with no control port, no
// ACIA and no overlay runs the payload alone.  The bench compares the bus
// cycles of the two, one by one: kind, address, data and length in clocks.
// There is no /WAIT in this run, so the lengths must be equal.
//
// The end of the bench checks z80r_ctl alone: the present mask, dbg_lock, and
// the reset.
//
// HALF sets the bus clock.

`timescale 1ns/100ps

// One system: the module and a bus model with logs.
module ctl_sys #(
    parameter bit          CTL     = 1'b1,
    parameter bit          ACIA_ON = 1'b1,
    parameter logic [15:0] MAP     = 16'h4000
) (
    input  logic clk,
    input  logic clk25,
    input  logic reset_n,
    input  logic wait_n,
    input  logic urx,
    output logic utx,
    input  logic [7:0] go
);
  logic int_n = 1'b1, nmi_n = 1'b1, busrq_n = 1'b1;
  wire [15:0] a;
  wire  [7:0] d_out;
  wire        d_drive, mreq_n, iorq_n, rd_n, wr_n, m1_n, rfsh_n, halt_n, busak_n;
  wire        aoe_n, coe_n, stopped, jtdo1;

  logic [7:0] mem [0:65535];
  logic [7:0] resp;
  logic       resp_en;
  wire  [7:0] b_d      = d_drive ? d_out : (resp_en ? resp : 8'hzz);
  wire [15:0] b_a      = aoe_n ? 16'hzzzz : a;
  wire        b_mreq_n = coe_n ? 1'b1 : mreq_n;
  wire        b_iorq_n = coe_n ? 1'b1 : iorq_n;
  wire        b_rd_n   = coe_n ? 1'b1 : rd_n;
  wire        b_wr_n   = coe_n ? 1'b1 : wr_n;

  z80r_bus #(.DEBUG (1'b0), .OVL_MAP (MAP), .OVL_RO (16'h0000), .OVL_KB (16),
             .ACIA (ACIA_ON), .ACIA_BASE (8'h80), .CTL (CTL), .CTL_BASE (8'hEE)) dut (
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

  integer fails = 0;
  task automatic fail(input string what);
    if (fails < 20) $display("  FAIL at %0t ns: %0s", $time, what);
    fails = fails + 1;
  endtask

  // ------------------------------------------------------------ the bus model
  always_comb begin
    resp_en = 1'b0;
    resp    = 8'h00;
    if (!b_rd_n && !b_mreq_n)      begin resp_en = 1'b1; resp = mem[b_a]; end
    else if (!b_rd_n && !b_iorq_n) begin resp_en = 1'b1; resp = (b_a[7:0] == 8'h41) ? go : 8'hA5; end
    else if (!m1_n && !b_iorq_n)   begin resp_en = 1'b1; resp = 8'hFF; end
  end
  always @(posedge clk) #1 if (d_drive && resp_en) fail("two drivers on the data bus");

  // the I/O cycles on the bus, except ports 40h and 41h: {write, port, data}
  logic [16:0] iolog [0:4095];
  integer      n_iolog = 0;
  task automatic log_io(input logic w, input logic [7:0] p, input logic [7:0] d);
    if (p != 8'h40 && p != 8'h41) begin
      if (n_iolog < 4096) iolog[n_iolog] = {w, p, d};
      n_iolog = n_iolog + 1;
    end
  endtask

  logic [15:0] la;  logic [7:0] ld;  logic lm = 1'b0, li = 1'b0;
  logic [7:0] last_mark = 8'h00;
  always @(posedge clk) if (!b_wr_n) begin la = b_a; ld = b_d; lm = !b_mreq_n; li = !b_iorq_n; end
  always @(posedge b_wr_n) if (reset_n) begin
    if (lm) mem[la] = ld;
    else if (li) begin
      if (la[7:0] == 8'h40) last_mark = ld;
      log_io(1'b1, la[7:0], ld);
    end else fail("/WR without /MREQ or /IORQ");
  end
  logic [7:0] rpa, rpd;  logic rio = 1'b0;
  always @(clk) if (reset_n) begin
    #1;
    if (!b_rd_n && !b_iorq_n && m1_n) begin rio = 1'b1; rpa = b_a[7:0]; rpd = b_d; end
  end
  always @(posedge b_rd_n) if (reset_n && rio) begin rio = 1'b0; log_io(1'b0, rpa, rpd); end
  always @(negedge b_rd_n) #1 if (reset_n && b_mreq_n && b_iorq_n)
    fail("/RD without /MREQ or /IORQ");

  // the bus cycles: kind, address, data, length in clocks
  logic [31:0] clog [0:4095];
  integer      cdur [0:4095];
  integer      n_clog = 0, tick = 0, last_tick = 0;
  logic s_rd = 1'b0, s_wr = 1'b0, s_m1 = 1'b0, s_rf = 1'b0, s_io = 1'b0, s_any = 1'b0;
  logic [15:0] s_a;  logic [7:0] s_d;
  always @(posedge clk) tick = tick + 1;
  always @(clk) if (reset_n) begin
    #1;
    if (!b_mreq_n || !b_iorq_n) begin
      s_any = 1'b1;
      if (!b_rd_n) s_rd = 1'b1;
      if (!b_wr_n) s_wr = 1'b1;
      if (!m1_n) s_m1 = 1'b1;
      if (!rfsh_n) s_rf = 1'b1;
      if (!b_iorq_n) s_io = 1'b1;
      s_a = b_a;
      if (!b_rd_n || !b_wr_n) s_d = b_d;
    end
  end
  always @(posedge b_mreq_n or posedge b_iorq_n) if (reset_n && s_any && b_mreq_n && b_iorq_n) begin
    if (n_clog < 4096) begin
      clog[n_clog] = {3'd0, s_io, s_rd, s_wr, s_m1, s_rf, s_a, s_d};
      cdur[n_clog] = tick - last_tick;
    end
    n_clog = n_clog + 1;
    last_tick = tick;
    s_rd = 1'b0; s_wr = 1'b0; s_m1 = 1'b0; s_rf = 1'b0; s_io = 1'b0; s_any = 1'b0;
  end
endmodule

module tb_ctl #(
    parameter int HALF  = 68,           // half a T-state in ns: about 7.4 MHz
    parameter bit PLAIN = 1'b0
);

  localparam real BIT_NS = 1.0e9 / 115200.0;
  localparam logic [15:0] RES = 16'h8000;
  // clog: {3'd0, io, rd, wr, m1, rfsh, addr[15:0], data[7:0]}
  localparam int B_M1 = 25, B_IO = 28;

  logic clk = 1'b0, clk25 = 1'b0;
  always #(HALF) clk = ~clk;
  always #(20) clk25 = ~clk25;

  integer seed = 32'h0C71;
  integer fails = 0;
  task automatic fail(input string what);
    if (fails < 20) $display("  FAIL at %0t ns: %0s", $time, what);
    fails = fails + 1;
  endtask

  logic reset_n = 1'b0, reset_b = 1'b0, wait_a = 1'b1, wait_b = 1'b1;
  logic urx = 1'b1;
  wire  utx, utx_b;
  logic [7:0] go = 8'h00;

  ctl_sys #(.CTL (1'b1), .ACIA_ON (1'b1), .MAP (16'h4000)) u_a (
      .clk (clk), .clk25 (clk25), .reset_n (reset_n), .wait_n (wait_a), .urx (urx),
      .utx (utx), .go (go));
  ctl_sys #(.CTL (1'b0), .ACIA_ON (1'b0), .MAP (16'h0000)) u_b (
      .clk (clk), .clk25 (clk25), .reset_n (reset_b), .wait_n (wait_b), .urx (1'b1),
      .utx (utx_b), .go (8'h00));

  always @(posedge clk) begin
    #10;
    wait_a = PLAIN ? 1'b1 : (($random(seed) & 3) != 0);
  end

  // the RP2354A end of the link
  task automatic send(input logic [7:0] b);
    urx = 1'b0;  #(BIT_NS);
    for (int i = 0; i < 8; i++) begin urx = b[i];  #(BIT_NS); end
    urx = 1'b1;  #(BIT_NS);
  endtask

  integer wn;
  task wait_mark(input logic [7:0] m);
    wn = 0;
    while (u_a.last_mark != m && wn < 30000) begin #(1000); wn = wn + 1; end
    if (u_a.last_mark != m) fail($sformatf("no mark %0d", m));
  endtask

  task automatic expect8(input logic [15:0] at, input logic [7:0] want, input string what);
    if (u_a.mem[at] !== want) fail($sformatf("%0s: %04h = %02h, expected %02h", what, at, u_a.mem[at], want));
  endtask

  // the list of the I/O cycles on the bus
  integer ix = 0;
  task automatic ex(input logic w, input logic [7:0] p, input logic [7:0] d);
    if (ix >= u_a.n_iolog) begin
      if (ix == u_a.n_iolog) fail($sformatf("the bus I/O list ends early, expected %s %02h %02h", w ? "W" : "R", p, d));
    end else if (u_a.iolog[ix] !== {w, p, d})
      fail($sformatf("bus I/O %0d: %s %02h %02h, expected %s %02h %02h", ix,
                     u_a.iolog[ix][16] ? "W" : "R", u_a.iolog[ix][15:8], u_a.iolog[ix][7:0],
                     w ? "W" : "R", p, d));
    ix = ix + 1;
  endtask
  task automatic exkey(input logic [7:0] p);
    ex(1'b1, p, 8'h5A);  ex(1'b1, p, 8'h38);  ex(1'b1, p, 8'h30);  ex(1'b1, p, 8'h52);
  endtask

  // ---------------------------------------------------------------- the runs
  integer ia, ib, ha, hb, cmp_n;
  logic [31:0] ca, cb;
  initial begin
    for (int i = 0; i < 65536; i++) begin
      u_a.mem[i] = 8'h00;  u_b.mem[i] = 8'h00;
    end
    for (int i = 16'hE000; i < 16'hF000; i++) begin u_a.mem[i] = 8'h11; u_b.mem[i] = 8'h11; end
    if (PLAIN) begin
      $readmemh("build/ctl_plain_prog.hex", u_a.mem, 0, 32767);
      $readmemh("build/ctl_plain_prog.hex", u_b.mem, 0, 32767);
      u_b.mem[0] = 8'hC3;  u_b.mem[1] = 8'h00;  u_b.mem[2] = 8'h01;     // JP 0100h
    end else begin
      $readmemh("build/ctl_prog.hex", u_a.mem, 0, 32767);
    end
    repeat (5) @(posedge clk);
    reset_n = 1'b1;
    reset_b = PLAIN;

    if (PLAIN) begin
      wn = 0;
      while ((u_a.halt_n !== 1'b0 || u_b.halt_n !== 1'b0) && wn < 20000) begin #(1000); wn = wn + 1; end
      repeat (20) @(posedge clk);
      if (u_a.halt_n !== 1'b0 || u_b.halt_n !== 1'b0) fail("no HALT");
      // the first fetch of the payload (M1 at 0100h) in each log
      ia = -1;  ib = -1;
      for (int i = 0; i < u_a.n_clog && i < 4096; i++)
        if (ia < 0 && u_a.clog[i][B_M1] && !u_a.clog[i][24] && u_a.clog[i][23:8] == 16'h0100) ia = i;
      for (int i = 0; i < u_b.n_clog && i < 4096; i++)
        if (ib < 0 && u_b.clog[i][B_M1] && !u_b.clog[i][24] && u_b.clog[i][23:8] == 16'h0100) ib = i;
      if (ia < 0 || ib < 0) fail("no fetch at 0100h");
      else begin
        // up to the HALT fetch: after it each system repeats HALT cycles for a
        // different time.  The refresh address {I, R} differs (R counts the
        // fetches of the removal), so its low byte and its data are not compared.
        ha = -1;  hb = -1;
        for (int i = ia; i < u_a.n_clog && i < 4096; i++)
          if (ha < 0 && u_a.clog[i][B_M1] && !u_a.clog[i][24] && u_a.clog[i][7:0] == 8'h76) ha = i;
        for (int i = ib; i < u_b.n_clog && i < 4096; i++)
          if (hb < 0 && u_b.clog[i][B_M1] && !u_b.clog[i][24] && u_b.clog[i][7:0] == 8'h76) hb = i;
        if (ha < 0 || hb < 0) fail("no HALT fetch");
        else if (ha - ia != hb - ib)
          fail($sformatf("%0d cycles to the HALT after the removal, %0d on a plain Z80", ha - ia, hb - ib));
        cmp_n = 0;
        for (int i = 0; ia + i <= ha && ib + i <= hb; i++) begin
          ca = u_a.clog[ia + i];  cb = u_b.clog[ib + i];
          if (ca[24]) begin ca[7:0] = 8'h00; ca[15:8] = 8'h00; end
          if (cb[24]) begin cb[7:0] = 8'h00; cb[15:8] = 8'h00; end
          if (ca !== cb || (i > 0 && u_a.cdur[ia + i] != u_b.cdur[ib + i]))
            fail($sformatf("cycle %0d: %08h (%0d clk) against %08h (%0d clk)", i,
                           u_a.clog[ia + i], u_a.cdur[ia + i], u_b.clog[ib + i], u_b.cdur[ib + i]));
          cmp_n = cmp_n + 1;
        end
        if (u_a.mem[16'h8000] !== u_b.mem[16'h8000] || u_a.mem[16'hE100] !== u_b.mem[16'hE100])
          fail("the memory of the two systems differs");
        if (u_a.mem[16'hE000] !== 8'h5B) fail("E000h did not reach the bus memory");
        if (cmp_n < 50) fail("too few cycles compared");
        $display("tb_ctl: PLAIN, HALF %0d ns: %0d bus cycles equal to a plain Z80", HALF, cmp_n);
      end
    end else begin
      wait_mark(8'd1);
      wait_mark(8'd4);
      wait_mark(8'd5);
      send(8'h41);
      #(BIT_NS * 3);
      go = 8'h01;
      wait_mark(8'd6);
      send(8'h5A);                     // while the ACIA is off
      #(BIT_NS * 3);
      go = 8'h02;
      wait_mark(8'd8);
      repeat (50) @(posedge clk);
      reset_n = 1'b0;                  // a bus /RESET
      repeat (6) @(posedge clk);
      reset_n = 1'b1;
      wait_mark(8'd9);
      #(BIT_NS * 3);
      if (u_a.halt_n !== 1'b0) fail("no HALT");

      expect8(RES + 0, 8'hA5, "IN from the locked port");
      expect8(RES + 1, 8'hA5, "wrong last byte");
      expect8(RES + 2, 8'hA5, "partial key");
      expect8(RES + 3, 8'hA5, "key with a write in the middle");
      expect8(RES + 4, 8'h55, "status");
      expect8(RES + 5, 8'h55, "status, second read");
      expect8(RES + 6, 8'hA5, "reserved bits close the port");
      expect8(RES + 7, 8'h55, "state after a command with reserved bits");
      expect8(RES + 8, 8'h11, "E000h, overlay off");
      expect8(RES + 9, 8'h5B, "E000h, overlay on");
      expect8(RES + 10, 8'hA5, "IN 80h, ACIA off");
      expect8(RES + 11, 8'h00, "interrupts after the ACIA was removed");
      expect8(RES + 12, 8'h02, "ACIA status after it came back");
      expect8(RES + 13, 8'h83, "ACIA status with a byte and RX interrupt on");
      expect8(RES + 14, 8'hA5, "old base after MOVE");
      expect8(RES + 15, 8'h55, "new base");
      expect8(RES + 16, 8'hA5, "base after HIDE");
      expect8(RES + 17, 8'h22, "E000h after HIDE");
      expect8(RES + 18, 8'h55, "state after the reset");
      expect8(RES + 19, 8'h5B, "E000h after the reset");
      if (u_a.mem[16'hE000] !== 8'h22) fail("the bus memory E000h is not 22h");
      if (u_a.mem[16'hE001] !== 8'h11) fail("the bus memory E001h changed");

      // the list of the I/O cycles on the bus
      ex(0, 8'hEE, 8'hA5);  ex(1, 8'hEE, 8'h00);                                  // 1
      ex(1, 8'hEE, 8'h5A);  ex(1, 8'hEE, 8'h38);  ex(1, 8'hEE, 8'h30);  ex(1, 8'hEE, 8'h53);  // 2
      ex(0, 8'hEE, 8'hA5);
      ex(1, 8'hEE, 8'h5A);  ex(1, 8'hEE, 8'h38);  ex(1, 8'hEE, 8'h30);  ex(0, 8'hEE, 8'hA5);
      ex(1, 8'hEE, 8'h5A);  ex(1, 8'hEE, 8'h38);  ex(1, 8'hEE, 8'h00);  ex(1, 8'hEE, 8'h30);
      ex(1, 8'hEE, 8'h52);  ex(0, 8'hEE, 8'hA5);
      ex(1, 8'hEE, 8'h5A);  exkey(8'hEE);                                         // 3
      ex(0, 8'hEE, 8'hA5);                                                        // after the reserved bits
      exkey(8'hEE);
      exkey(8'hEE);                                                               // 4: overlay on
      exkey(8'hEE);  ex(0, 8'h80, 8'hA5);  ex(1, 8'h81, 8'h77);                   // 5
      exkey(8'hEE);                                                               // 6: ACIA on
      exkey(8'hEE);                                                               // ACIA off
      exkey(8'hEE);                                                               // ACIA on again
      exkey(8'hEE);                                                               // 7: MOVE
      ex(0, 8'hEE, 8'hA5);
      exkey(8'h30);
      exkey(8'h30);  ex(0, 8'h30, 8'hA5);  ex(0, 8'h80, 8'hA5);                   // 8
      exkey(8'hEE);                                                               // after the reset
      if (ix != u_a.n_iolog) fail($sformatf("%0d I/O cycles on the bus, %0d expected", u_a.n_iolog, ix));
      $display("tb_ctl: HALF %0d ns: %0d I/O cycles on the bus", HALF, u_a.n_iolog);
    end
    if (u_a.fails) fail("errors in the system");
    if (u_b.fails) fail("errors in the plain system");
    unit_test();
    if (fails) $display("FAIL"); else $display("PASS");
    $finish;
  end

  // --------------------------------------------- z80r_ctl alone (the masks)
  logic        c_rst_n = 1'b0, c_hit, c_dbg_lock = 1'b1;
  logic  [2:0] c_cy = 3'd0;
  logic  [3:0] c_t = 4'd1, c_en;
  logic  [7:0] c_a = 8'h00, c_wd = 8'h00, c_q;
  z80r_ctl u_c (
      .clk (clk), .rst_n (c_rst_n), .run (1'b1), .cy (c_cy), .t (c_t), .a (c_a), .x_cyc (1'b0),
      .wdata (c_wd), .present (4'hD), .init_en (4'hD), .init_gone (1'b0), .init_base (8'h20),
      .dbg_lock (c_dbg_lock), .hit (c_hit), .q (c_q), .en (c_en));
  task automatic cw(input logic [7:0] port, input logic [7:0] d);
    c_a = port;  c_wd = d;  c_cy = 3'd5;  c_t = 4'd4;
    @(posedge clk);  #1;
    c_cy = 3'd0;  c_t = 4'd1;
  endtask
  task automatic ckey(input logic [7:0] port);
    cw(port, 8'h5A);  cw(port, 8'h38);  cw(port, 8'h30);  cw(port, 8'h52);
  endtask
  task automatic unit_test();
    // present = D: OVL, ACIA, DBG (no mode 2)
    c_rst_n = 1'b0;  repeat (2) @(posedge clk);  #1;  c_rst_n = 1'b1;
    if (c_en !== 4'hD) fail("unit: enables after the reset");
    ckey(8'h20);
    c_a = 8'h20;  c_cy = 3'd4;  #1;
    if (!c_hit || c_q !== 8'hDD) fail($sformatf("unit: open read %b %02h", c_hit, c_q));
    c_cy = 3'd0;
    cw(8'h20, 8'h0F);                  // all on; mode 2 is not there
    if (c_en !== 4'hD) fail("unit: a bit for an absent part took effect");
    ckey(8'h20);  cw(8'h20, 8'h00);    // dbg_lock = 1: DBG stays
    if (c_en !== 4'h8) fail($sformatf("unit: dbg_lock, enables %b", c_en));
    c_dbg_lock = 1'b0;
    ckey(8'h20);  cw(8'h20, 8'h00);
    if (c_en !== 4'h0) fail($sformatf("unit: no dbg_lock, enables %b", c_en));
    ckey(8'h20);  cw(8'h20, 8'h0D);
    if (c_en !== 4'hD) fail("unit: enables back");
    c_rst_n = 1'b0;  repeat (2) @(posedge clk);  #1;  c_rst_n = 1'b1;
    if (c_en !== 4'hD) fail("unit: a reset");
    $display("tb_ctl: unit test of z80r_ctl done");
  endtask

endmodule
