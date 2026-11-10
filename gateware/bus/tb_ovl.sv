// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of memory mode 1, the overlay (docs/memory.md, z80r_ovl.sv):
// z80r_bus with pages 0 and 1 as internal ROM (ovl_prog.z80) and page Eh as
// internal RAM, a bus model with memory, a random /WAIT and one /INT.
//
// The bench checks, while ovl_prog runs:
//
//   - no /MREQ on the bus in an internal page, except for a refresh
//   - no /WR without /MREQ or /IORQ, and no /RD without /MREQ or /IORQ except
//     for an internal opcode fetch (with ECHO = 1; with ECHO = 0, none at all)
//   - ECHO = 1: on each internal opcode fetch, the data bus holds the byte of
//     the internal memory at the edges where the fetch takes it, and the bus
//     shows the RETI (EDh 4Dh) of the interrupt handler
//   - refresh cycles still go to the bus
//   - no two drivers on the data bus
//
// and at the end, the results of the program in bus memory, the bus memory of
// the internal pages unchanged (76h), and the internal ROM unchanged.
//
// BOOT = 1: the block RAM starts empty, and the boot copy (z80r_boot.sv) reads
// the ROM and its settings from a model of the configuration flash (files from
// tools/z80r_romimg.py).  The core must not start before the copy ends.  The
// parameters of the bitstream are mode 0 (OVL_MAP 0), no echo, and the ACIA
// at 80h.  The selector gives slot 1, and the header of slot 1 gives the
// pages 0, 1 and Eh, the echo, and the ACIA at 90h.  Thus the program runs
// only if the settings of the flash take effect.
// BOOT = 3: as BOOT = 1, but with no selector (slot 0), and a header with no
// echo and no ACIA.  Run it with ECHO = 0.
// BOOT = 2: the flash is erased (FFh): the copy reads the selector and the
// header of slot 0 and stops, boot_ok stays 0, the block RAM stays 0, and the
// core starts.  BOOT = 4 and 5: the same with the image of BOOT = 3 in slot
// 0, but with version 2 (BOOT = 4) or 8 KB (BOOT = 5) in its header.

`timescale 1ns/100ps

module tb_ovl #(
    parameter int HALF = 50,           // half a T-state in ns: 10 MHz
    parameter bit ECHO = 1'b1,
    parameter int BOOT = 0
);

  localparam logic [15:0] MAP = 16'h4003, RO = 16'h0003;   // the pages in effect
  localparam logic [15:0] RES = 16'h8000;
  // the parameters of the bitstream: with BOOT 1 and 3, the flash gives MAP
  localparam bit          FLASH_SET = (BOOT == 1 || BOOT == 3);
  localparam bit          NO_IMAGE  = (BOOT == 2 || BOOT == 4 || BOOT == 5);
  localparam logic [15:0] D_MAP  = FLASH_SET ? 16'h0000 : MAP;
  localparam logic [15:0] D_RO   = FLASH_SET ? 16'h0000 : RO;
  localparam bit          D_ECHO = FLASH_SET ? 1'b0 : ECHO;
  // SCK rises of a whole copy: the command and the selector (5 bytes), then
  // the command and the slot (16 + 16384 bytes).  The last bit of each read
  // has no rise after it.
  localparam int N_SCK_ALL   = 32 + 8 * 5 - 1 + 32 + 8 * (16 + 16384) - 1;
  localparam int N_SCK_BLANK = 32 + 8 * 5 - 1 + 32 + 8 * 16 - 1;

  logic clk = 1'b0;
  always #(HALF) clk = ~clk;

  integer seed = 32'h0E1A;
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
  logic [7:0] img [0:16383];   // the block RAM image (16 KB)
  logic [7:0] resp;
  logic       resp_en;
  wire  [7:0] b_d      = d_drive ? d_out : (resp_en ? resp : 8'hzz);
  wire [15:0] b_a      = aoe_n ? 16'hzzzz : a;
  wire        b_mreq_n = coe_n ? 1'b1 : mreq_n;
  wire        b_iorq_n = coe_n ? 1'b1 : iorq_n;
  wire        b_rd_n   = coe_n ? 1'b1 : rd_n;
  wire        b_wr_n   = coe_n ? 1'b1 : wr_n;

  logic clk25 = 1'b0;
  always #(20) clk25 = ~clk25;
  wire fl_cs_n, fl_sck, fl_mosi, boot_ok;
  logic fl_miso = 1'b1;

  z80r_bus #(.DEBUG (1'b0), .OVL_MAP (D_MAP), .OVL_RO (D_RO), .OVL_KB (16),
             .OVL_INIT (BOOT ? "" : "build/ovl_prog.hex"), .OVL_ECHO (D_ECHO),
             .BOOT (BOOT != 0), .BOOT_OFS (24'h400000),
             .ACIA (FLASH_SET), .ACIA_BASE (8'h80), .CTL (1'b1)) dut (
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

  // ------------------------------------------- the configuration flash (BOOT)
  // SPI mode 0, READ (03h) only.  Three regions: the selector at 400000h,
  // slot 0 at 500000h and slot 1 at 600000h; the rest reads FFh.
  logic [7:0]  fsel [0:15];
  logic [7:0]  fs0 [0:16399];
  logic [7:0]  fs1 [0:16399];
  function automatic logic [7:0] fbyte(input integer at);
    if (at >= 32'h400000 && at < 32'h400010) return fsel[at - 32'h400000];
    if (at >= 32'h500000 && at < 32'h500000 + 16400) return fs0[at - 32'h500000];
    if (at >= 32'h600000 && at < 32'h600000 + 16400) return fs1[at - 32'h600000];
    return 8'hFF;
  endfunction
  logic [31:0] fcmd;
  integer      fbits = 0, n_sck = 0;
  time         t_boot_end = 0;
  always @(negedge fl_cs_n) fbits = 0;
  always @(posedge fl_cs_n) t_boot_end = $time;
  // SCK rises only with /CS low (a pulse of zero width counts too)
  always @(posedge fl_sck) if (fl_cs_n !== 1'b0) fail("SCK rise with /CS high");
  always @(posedge fl_sck) if (!fl_cs_n) begin
    if (fbits < 32) fcmd = {fcmd[30:0], fl_mosi};
    fbits = fbits + 1;
    n_sck = n_sck + 1;
  end
  always @(negedge fl_sck) if (!fl_cs_n && fbits >= 32) begin
    integer at;
    logic [7:0] fb;
    at = fcmd[23:0] + (fbits - 32) / 8;
    fb = fbyte(at);
    if (fcmd[31:24] != 8'h03) fail($sformatf("flash command %02h, expected 03h", fcmd[31:24]));
    #8 fl_miso = fb[7 - (fbits - 32) % 8];
  end
  integer n_m1_early = 0;
  always @(negedge m1_n) if (BOOT != 0 && (t_boot_end == 0 || !fl_cs_n)) n_m1_early = n_m1_early + 1;

  function automatic logic internal(input logic [15:0] at);
    return MAP[at[15:12]];
  endfunction
  // the block RAM byte of an address (KB = 16: block RAM page = page mod 4)
  function automatic logic [7:0] ovl_byte(input logic [15:0] at);
    return dut.g_ovl.u_ovl.mem[at[13:0]];
  endfunction

  // ------------------------------------------------------------ the bus model
  always_comb begin
    resp_en = 1'b0;
    resp    = 8'h00;
    if (!b_rd_n && !b_mreq_n)      begin resp_en = 1'b1; resp = mem[b_a]; end
    else if (!b_rd_n && !b_iorq_n) begin resp_en = 1'b1; resp = 8'hA5;    end
    else if (!m1_n && !b_iorq_n)   begin resp_en = 1'b1; resp = 8'hFF;    end
  end
  always @(posedge clk) #1 if (d_drive && resp_en) fail("two drivers on the data bus");

  logic [15:0] la;  logic [7:0] ld;  logic lm = 1'b0, li = 1'b0;
  logic sum_out = 1'b0;       // the program wrote RES+6, just before IM 1
  always @(posedge clk) if (!b_wr_n) begin la = b_a; ld = b_d; lm = !b_mreq_n; li = !b_iorq_n; end
  always @(posedge b_wr_n) if (reset_n) begin
    if (lm) begin mem[la] = ld; if (la == RES + 16'd6) sum_out = 1'b1; end
    else if (!li) fail("/WR without /MREQ or /IORQ");
  end

  // the bus checks, in the middle of each half T-state
  integer n_rfsh = 0, n_echo = 0, n_mreq = 0;
  always @(clk) if (reset_n) begin
    #(HALF / 2);
    if (!b_mreq_n && rfsh_n && internal(b_a))
      fail($sformatf("/MREQ on the bus for internal address %04h", b_a));
    if (!b_mreq_n && rfsh_n) n_mreq = n_mreq + 1;
    if (!b_rd_n && b_mreq_n && b_iorq_n && (m1_n || !ECHO))
      fail($sformatf("/RD with no /MREQ and no /IORQ at %04h", b_a));
  end
  always @(negedge b_mreq_n) #1 if (reset_n && !rfsh_n) n_rfsh = n_rfsh + 1;

  // The opcode on the bus: the fetch takes the byte at the T3 rise.  At each
  // rising edge in T2 of a fetch (and its wait states), the byte must be on
  // the bus.  An internal fetch must show the byte of the internal memory.
  logic [7:0] cur_op;
  logic       cur_ok = 1'b0;
  logic [7:0] ops [$];
  always @(posedge clk) if (reset_n && !m1_n && !b_rd_n && b_iorq_n &&
                            dut.b_t == 4'd2) begin
    cur_op = b_d;
    cur_ok = 1'b1;
    if (b_mreq_n) begin
      n_echo = n_echo + 1;
      if (b_d !== ovl_byte(b_a))
        fail($sformatf("echo at %04h: bus %02h, internal %02h", b_a, b_d, ovl_byte(b_a)));
    end
  end
  always @(posedge m1_n) if (cur_ok) begin ops.push_back(cur_op); cur_ok = 1'b0; end

  // /INT, once, while the program waits for it; the acknowledge lets it go
  integer n_ack = 0;
  always @(negedge b_iorq_n) if (!m1_n) begin n_ack = n_ack + 1; int_n = 1'b1; end

  always @(posedge clk) begin #10; wait_n = ($random(seed) & 3) != 0; end

  // ------------------------------------------------------------------ the run
  task automatic expect8(input logic [15:0] at, input logic [7:0] want, input string what);
    if (mem[at] !== want) fail($sformatf("%0s: %04h = %02h, expected %02h", what, at, mem[at], want));
  endtask

  integer sum, reti_seen;
  initial begin
    for (int i = 0; i < 65536; i++) mem[i] = internal(i) ? 8'h76 : 8'h00;
    $readmemh("build/ovl_prog.hex", img);
    sum = 0;
    for (int i = 16'h0100; i < 16'h0200; i++) sum = sum + img[i];
    for (int i = 0; i < 16; i++) fsel[i] = 8'hFF;
    for (int i = 0; i < 16400; i++) begin fs0[i] = 8'hFF; fs1[i] = 8'hFF; end
    if (BOOT == 1) begin
      $readmemh("build/ovl_sel1.memh", fsel, 0, 4);
      $readmemh("build/ovl_boot.memh", fs1);
    end
    if (BOOT == 3 || BOOT == 4 || BOOT == 5) $readmemh("build/ovl_boot_noacia.memh", fs0);
    if (BOOT == 4) fs0[4] = 8'h02;     // a header of version 2
    if (BOOT == 5) fs0[5] = 8'd2;      // 8 KB (2 x 4 KB) for a 16 KB bitstream
    repeat (5) @(posedge clk);
    reset_n = 1'b1;

    if (BOOT != 0) begin
      wait (!m1_n);
      if (n_m1_early) fail("the core ran before the boot copy ended");
      if (FLASH_SET && !boot_ok) fail("boot_ok is 0 with an image in the flash");
      if (FLASH_SET && n_sck != N_SCK_ALL)
        fail($sformatf("%0d SCK edges, expected %0d", n_sck, N_SCK_ALL));
    end
    if (NO_IMAGE) begin
      if (boot_ok) fail("boot_ok is 1 with no correct image");
      if (n_sck != N_SCK_BLANK)
        fail($sformatf("%0d SCK edges, expected %0d", n_sck, N_SCK_BLANK));
      for (int i = 0; i < 16384; i++)
        if (dut.g_ovl.u_ovl.mem[i] !== 8'h00) begin fail("block RAM changed with no correct image"); break; end
      $display("tb_ovl: BOOT %0d: the copy ended at %0d ns, the core started", BOOT, t_boot_end);
      if (fails) $display("FAIL"); else $display("PASS");
      $finish;
    end

    // the interrupt, once the program waits for it (IM 1 set: the code at wint)
    fork
      begin
        wait (sum_out);
        repeat (2000) @(posedge clk);
        int_n = 1'b0;
      end
    join_none
    fork
      wait (!halt_n);
      begin repeat (600000) @(posedge clk); fail("no HALT"); end
    join_any
    disable fork;
    repeat (20) @(posedge clk);

    expect8(RES + 0, 8'h5A, "ROM read");
    expect8(RES + 1, 8'h5A, "ROM after a write");
    expect8(RES + 2, 8'h45, "routine in internal RAM");
    expect8(RES + 3, 8'h34, "word in internal RAM, low");
    expect8(RES + 4, 8'h12, "word in internal RAM, high");
    expect8(RES + 5, sum[7:0], "ROM sum, low");
    expect8(RES + 6, sum[15:8], "ROM sum, high");
    expect8(RES + 7, 8'h01, "interrupt count");
    expect8(RES + 8, 8'h55, "end");
    expect8(RES + 9, BOOT == 1 ? 8'h02 : 8'hA5, "IN from port 90h");
    expect8(RES + 10, 8'hA5, "IN from port 80h");
    for (int i = 0; i < 65536; i++)
      if (internal(i) && mem[i] !== 8'h76) begin
        fail($sformatf("bus memory of internal address %04h changed", i));
        break;
      end
    for (int i = 0; i < 8192; i++)
      if (ovl_byte(i) !== img[i]) begin
        fail($sformatf("internal ROM at %04h changed", i));
        break;
      end
    if (ovl_byte(16'hE100) !== 8'h34) fail("internal RAM E100h");
    if (n_ack != 1) fail($sformatf("%0d acknowledges, expected 1", n_ack));
    if (n_rfsh < 100) fail($sformatf("only %0d refresh cycles", n_rfsh));
    reti_seen = 0;
    for (int i = 0; i + 1 < ops.size(); i++)
      if (ops[i] == 8'hED && ops[i + 1] == 8'h4D) reti_seen = 1;
    if (ECHO && !reti_seen) fail("no RETI (ED 4D) on the bus");
    if (ECHO && n_echo < 100) fail($sformatf("only %0d echo checks", n_echo));
    if (!ECHO && n_echo != 0) fail("internal fetches with /RD on the bus, ECHO = 0");

    $display("tb_ovl: HALF %0d ns, ECHO %0d, BOOT %0d: %0d bus /MREQ, %0d refresh, %0d echo checks, %0d opcodes on the bus",
             HALF, ECHO, BOOT, n_mreq, n_rfsh, n_echo, ops.size());
    if (fails) $display("FAIL"); else $display("PASS");
    $finish;
  end

endmodule
