// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of the flash settings of the control port (z80r_boot.sv header
// byte 12 and flags 2 to 5, docs/z80_control.md): z80r_bus with BOOT = 1,
// CTL = 1 (CTL_BASE EEh), mode 1 with page Eh as internal RAM, the ACIA at
// 80h, and a model of the configuration flash with one slot (no selector,
// slot 0).  The program is ctl_boot_prog.z80, in the bus memory.  CASE picks
// the header of slot 0 (tools/z80r_romimg.py makes the files):
//
//   0  an old header: byte 12 is 0 and flags 2 to 5 are 0: the behaviour of
//      today (port at EEh, overlay on, ACIA on)
//   1  --ctl-hidden: the port is hidden from power-up
//   2  --ovl-off: the overlay is off at reset (E000h is the bus)
//   3  --ctl-base 30: the port is at 30h, EEh goes to the bus
//   4  --no-acia: the ACIA is not there (flags bit 1 is 0)
//   5  an erased flash: the parameters (port at EEh, overlay on, ACIA on)
//   6  --mem2-off --dbg-locked in a build with no mode 2 and no debug unit:
//      no effect
//
// The results RES+0 to RES+3 of the program are compared with the values of
// each case.  HALF sets the bus clock.

`timescale 1ns/100ps

module tb_ctl_boot #(
    parameter int HALF = 68,
    parameter int CASE = 0
);

  localparam logic [15:0] RES = 16'h8000;

  logic clk = 1'b0, clk25 = 1'b0;
  always #(HALF) clk = ~clk;
  always #(20) clk25 = ~clk25;

  integer fails = 0;
  task automatic fail(input string what);
    if (fails < 20) $display("  FAIL at %0t ns: %0s", $time, what);
    fails = fails + 1;
  endtask

  logic reset_n = 1'b0, wait_n = 1'b1, int_n = 1'b1, nmi_n = 1'b1, busrq_n = 1'b1;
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

  wire fl_cs_n, fl_sck, fl_mosi, boot_ok;
  logic fl_miso = 1'b1;

  z80r_bus #(.DEBUG (1'b0), .OVL_MAP (16'h4000), .OVL_RO (16'h0000), .OVL_KB (16),
             .OVL_INIT (""), .OVL_ECHO (1'b1), .BOOT (1'b1), .BOOT_OFS (24'h400000),
             .ACIA (1'b1), .ACIA_BASE (8'h80), .CTL (1'b1), .CTL_BASE (8'hEE)) dut (
      .clk (clk), .reset_n (reset_n), .wait_n (wait_n), .int_n (int_n),
      .nmi_n (nmi_n), .busrq_n (busrq_n), .d_in (b_d), .a (a), .d_out (d_out),
      .d_drive (d_drive), .mreq_n (mreq_n), .iorq_n (iorq_n), .rd_n (rd_n),
      .wr_n (wr_n), .m1_n (m1_n), .rfsh_n (rfsh_n), .halt_n (halt_n),
      .busak_n (busak_n), .aoe_n (aoe_n), .coe_n (coe_n),
      .jt_tck (1'b0), .jt_tdi (1'b0), .jt_ce1 (1'b0), .jt_shift (1'b0),
      .jt_update (1'b0), .jt_rstn (1'b1), .jt_tdo1 (jtdo1),
      .dbg_stopped (stopped),
      .clk25 (clk25), .uart_rx (1'b1), .uart_tx (),
      .fl_cs_n (fl_cs_n), .fl_sck (fl_sck), .fl_mosi (fl_mosi), .fl_miso (fl_miso),
      .boot_ok (boot_ok)
  );

  // the configuration flash: SPI mode 0, READ (03h); slot 0 at 500000h, the
  // rest reads FFh (an erased selector gives slot 0)
  logic [7:0]  fs0 [0:16399];
  function automatic logic [7:0] fbyte(input integer at);
    if (at >= 32'h500000 && at < 32'h500000 + 16400) return fs0[at - 32'h500000];
    return 8'hFF;
  endfunction
  logic [31:0] fcmd;
  integer      fbits = 0;
  always @(negedge fl_cs_n) fbits = 0;
  always @(posedge fl_sck) if (!fl_cs_n) begin
    if (fbits < 32) fcmd = {fcmd[30:0], fl_mosi};
    fbits = fbits + 1;
  end
  always @(negedge fl_sck) if (!fl_cs_n && fbits >= 32) begin
    integer at;
    logic [7:0] fb;
    at = fcmd[23:0] + (fbits - 32) / 8;
    fb = fbyte(at);
    #8 fl_miso = fb[7 - (fbits - 32) % 8];
  end

  // the bus model: memory and ports (A5h from any port)
  always_comb begin
    resp_en = 1'b0;
    resp    = 8'h00;
    if (!b_rd_n && !b_mreq_n)      begin resp_en = 1'b1; resp = mem[b_a]; end
    else if (!b_rd_n && !b_iorq_n) begin resp_en = 1'b1; resp = 8'hA5;    end
    else if (!m1_n && !b_iorq_n)   begin resp_en = 1'b1; resp = 8'hFF;    end
  end
  always @(posedge clk) #1 if (d_drive && resp_en) fail("two drivers on the data bus");
  logic [15:0] la;  logic [7:0] ld;  logic lm = 1'b0;
  always @(posedge clk) if (!b_wr_n) begin la = b_a; ld = b_d; lm = !b_mreq_n; end
  always @(posedge b_wr_n) if (reset_n && lm) mem[la] = ld;
  integer n_m1_early = 0;
  time    t_boot_end = 0;
  always @(posedge fl_cs_n) t_boot_end = $time;
  always @(negedge m1_n) if (t_boot_end == 0 || !fl_cs_n) n_m1_early = n_m1_early + 1;

  task automatic expect8(input logic [15:0] at, input logic [7:0] want, input string what);
    if (mem[at] !== want) fail($sformatf("%0s: %04h = %02h, expected %02h", what, at, mem[at], want));
  endtask

  logic [7:0] w0, w1, w2, w3;
  integer wn;
  initial begin
    for (int i = 0; i < 65536; i++) mem[i] = 8'h00;
    for (int i = 16'hE000; i < 16'hF000; i++) mem[i] = 8'h11;
    $readmemh("build/ctl_boot_prog.hex", mem, 0, 32767);
    for (int i = 0; i < 16400; i++) fs0[i] = 8'hFF;
    case (CASE)
      0: $readmemh("build/ctl_boot_c0.memh", fs0);
      1: $readmemh("build/ctl_boot_c1.memh", fs0);
      2: $readmemh("build/ctl_boot_c2.memh", fs0);
      3: $readmemh("build/ctl_boot_c3.memh", fs0);
      4: $readmemh("build/ctl_boot_c4.memh", fs0);
      6: $readmemh("build/ctl_boot_c6.memh", fs0);
      default: ;
    endcase
    // the values of each case: E000h, status at EEh, status at 30h, port 80h
    w0 = 8'h6D;  w1 = 8'h55;  w2 = 8'hA5;  w3 = 8'h02;
    case (CASE)
      1: w1 = 8'hA5;
      2: begin w0 = 8'h11;  w1 = 8'h54; end
      3: begin w1 = 8'hA5;  w2 = 8'h55; end
      4: begin w1 = 8'h11;  w3 = 8'hA5; end
      5: w0 = 8'h00;
      default: ;
    endcase
    repeat (5) @(posedge clk);
    reset_n = 1'b1;
    wn = 0;
    while (halt_n !== 1'b0 && wn < 20000) begin #(1000); wn = wn + 1; end
    repeat (20) @(posedge clk);
    if (halt_n !== 1'b0) fail("no HALT");
    if (n_m1_early) fail("the core ran before the boot copy ended");
    if (CASE != 5 && !boot_ok) fail("boot_ok is 0 with an image in the flash");
    if (CASE == 5 && boot_ok) fail("boot_ok is 1 with an erased flash");
    expect8(RES + 0, w0, "E000h");
    expect8(RES + 1, w1, "IN EEh");
    expect8(RES + 2, w2, "IN 30h");
    expect8(RES + 3, w3, "IN 80h");
    expect8(RES + 4, 8'h55, "end");
    $display("tb_ctl_boot: CASE %0d, HALF %0d ns: E000 %02h, EEh %02h, 30h %02h, 80h %02h",
             CASE, HALF, mem[RES], mem[RES + 1], mem[RES + 2], mem[RES + 3]);
    if (fails) $display("FAIL"); else $display("PASS");
    $finish;
  end

endmodule
