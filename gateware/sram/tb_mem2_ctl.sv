// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of memory mode 2 under the control port (z80r_mem2.sv input en,
// z80r_ctl.sv, docs/z80_control.md): z80r_bus with MEM2 = 1 and CTL = 1, the
// SRAM side and the model of the SRAM as in tb_mem2.sv.  The program is
// mem2_ctl_prog.z80: with mode 2 on it writes common RAM and RAM bank 80h;
// the key and the command 00h turn mode 2 off; while it is off the program
// reads and writes 8100h (the bus memory) and writes the bank port 78h; then
// the key and the command 02h turn mode 2 on.  The bench checks:
//
//   - while mode 2 is off: no line request, no write to the SRAM (the model
//     sees no write cycle), no wait state, and the memory cycles on the bus
//   - the bank port write 78h while off is on the bus (and only then), and
//     the bank register follows it: after mode 2 is on again, 0100h is RAM
//     bank 81h
//   - the contents of mode 2 are as they were (8100h = 12h, bank 80h = 11h),
//     and the bus memory holds the write made while it was off (77h)
//   - while mode 2 is on: no /MREQ on the bus except for a refresh
//   - no /RD or /WR without /MREQ or /IORQ, and no two drivers on the data bus
//
// HALF sets the bus clock; LINES the size of the cache.

`timescale 1ns/100ps

module tb_mem2_ctl #(
    parameter int HALF  = 50,           // half a T-state in ns: 10 MHz
    parameter int LINES = 2048
);

  logic clk = 1'b0;
  always #(HALF) clk = ~clk;
  integer seed = 32'h3E2E;
  integer fails = 0;
  task automatic fail(input string what);
    if (fails < 20) $display("  FAIL at %0t ns: %0s", $time, what);
    fails = fails + 1;
  endtask

  logic reset_n = 1'b0, wait_n = 1'b1;
  wire [15:0] a;
  wire  [7:0] d_out;
  wire        d_drive, mreq_n, iorq_n, rd_n, wr_n, m1_n, rfsh_n, halt_n, busak_n;
  wire        aoe_n, coe_n, stopped, jtdo1, boot_ok;
  logic [7:0] resp;
  logic       resp_en;
  logic [7:0] bmem [0:65535];
  wire  [7:0] b_d      = d_drive ? d_out : (resp_en ? resp : 8'hzz);
  wire [15:0] b_a      = aoe_n ? 16'hzzzz : a;
  wire        b_mreq_n = coe_n ? 1'b1 : mreq_n;
  wire        b_iorq_n = coe_n ? 1'b1 : iorq_n;
  wire        b_rd_n   = coe_n ? 1'b1 : rd_n;
  wire        b_wr_n   = coe_n ? 1'b1 : wr_n;

  logic        dclk, drst = 1'b1;
  logic [28:0] req_data;
  logic        req_valid, req_pop, line_t, ready, derr;
  logic [127:0] line_data;

  logic clk25 = 1'b0;
  always #20 clk25 = ~clk25;
  wire  fl_cs_n, fl_sck, fl_mosi;
  wire        b2_we, b2_full;
  wire [19:0] b2_addr;
  wire  [7:0] b2_data;

  z80r_bus #(.DEBUG (1'b0), .MEM2 (1'b1), .MEM2_LINES (LINES), .BOOT (1'b0),
             .ACIA (1'b0), .CTL (1'b1), .CTL_BASE (8'hEE)) dut (
      .clk (clk), .reset_n (reset_n), .wait_n (wait_n), .int_n (1'b1),
      .nmi_n (1'b1), .busrq_n (1'b1), .d_in (b_d), .a (a), .d_out (d_out),
      .d_drive (d_drive), .mreq_n (mreq_n), .iorq_n (iorq_n), .rd_n (rd_n),
      .wr_n (wr_n), .m1_n (m1_n), .rfsh_n (rfsh_n), .halt_n (halt_n),
      .busak_n (busak_n), .aoe_n (aoe_n), .coe_n (coe_n),
      .jt_tck (1'b0), .jt_tdi (1'b0), .jt_ce1 (1'b0), .jt_shift (1'b0),
      .jt_update (1'b0), .jt_rstn (1'b1), .jt_tdo1 (jtdo1), .dbg_stopped (stopped),
      .clk25 (clk25), .uart_rx (1'b1), .uart_tx (),
      .fl_cs_n (fl_cs_n), .fl_sck (fl_sck), .fl_mosi (fl_mosi), .fl_miso (1'b1),
      .boot_ok (boot_ok),
      .b2_we (b2_we), .b2_addr (b2_addr), .b2_data (b2_data), .b2_full (b2_full),
      .dclk (dclk), .drst (drst), .m2_req_data (req_data), .m2_req_valid (req_valid),
      .m2_req_pop (req_pop), .m2_line_data (line_data), .m2_line_t (line_t),
      .m2_ready (ready)
  );

  assign dclk = clk25;
  initial begin
    repeat (4) @(posedge clk25);
    drst <= 1'b0;
  end

  wire [20:0] sram_a;
  wire  [7:0] sram_d;
  wire        sram_ce_n, sram_oe_n, sram_we_n;
  z80r_mem2_sram #(.RD_CYC (2), .WR_CYC (4), .READY_DLY (4)) u_side (
      .clk (dclk), .rst (drst),
      .req_data (req_data), .req_valid (req_valid), .req_pop (req_pop),
      .line_data (line_data), .line_t (line_t), .ready (ready), .error (derr),
      .bclk (clk25), .b_we (b2_we), .b_addr (b2_addr), .b_data (b2_data), .b_full (b2_full),
      .sram_a (sram_a), .sram_d (sram_d), .sram_ce_n (sram_ce_n),
      .sram_oe_n (sram_oe_n), .sram_we_n (sram_we_n), .stall (1'b0)
  );
  sram_model u_ram (.a (sram_a), .d (sram_d), .ce_n (sram_ce_n), .oe_n (sram_oe_n),
                    .we_n (sram_we_n), .fpga_drv (u_side.d_oe));

  // ---------------------------------------------------- the memories
  logic [7:0] rom0 [0:32767];
  initial begin
    $readmemh("build/mem2_ctl_prog.hex", rom0);
    for (int i = 0; i < 65536; i++) bmem[i] = 8'hEE;
    for (int i = 0; i < 32768; i++) bmem[i] = rom0[i];
    for (int i = 0; i < 512; i++) bmem[16'hC000 + i] = rom0[16'h0200 + i];
    #1;
    for (int i = 0; i < 1048576; i++) u_ram.mem[i] = 8'h00;
    for (int i = 0; i < 32768; i++) u_ram.mem[i] = rom0[i];
    u_ram.mem[20'h88100] = 8'h99;          // RAM bank 81h, address 0100h
  end

  // ------------------------------------------------------------ the bus model
  always_comb begin
    resp_en = 1'b0;
    resp    = 8'h00;
    if (!b_rd_n && !b_mreq_n)      begin resp_en = 1'b1; resp = bmem[b_a]; end
    else if (!b_rd_n && !b_iorq_n) begin resp_en = 1'b1; resp = 8'hA5; end
  end
  always @(posedge clk) #1 if (d_drive && resp_en) fail("two drivers on the data bus");
  always @(posedge clk) begin #10; wait_n = ($random(seed) & 3) != 0; end

  logic [7:0] got [$];
  logic [7:0] tests [$];
  logic [15:0] iolog [$];                  // {port, data} of the other I/O writes
  logic [15:0] la; logic [7:0] ld; logic li = 1'b0, lm = 1'b0;
  always @(posedge clk) if (!b_wr_n) begin la = b_a; ld = b_d; li = !b_iorq_n; lm = !b_mreq_n; end
  always @(posedge b_wr_n) if (reset_n) begin
    if (lm) bmem[la] = ld;
    else if (!li) fail("/WR with no /MREQ or /IORQ");
    else if (la[7:0] == 8'h40) got.push_back(ld);
    else if (la[7:0] == 8'h41) tests.push_back(ld);
    else iolog.push_back({la[7:0], ld});
  end

  // the state of mode 2, and the counts for each state
  logic m2on;
  assign m2on = dut.ctl_m2;
  integer n_push_off = 0, n_wait_off = 0, n_sramwr_off = 0, n_bus_mreq_off = 0, n_sramwr = 0;
  integer n_bus_mreq_on = 0, n_rfsh = 0;
  always @(posedge clk) if (reset_n && !m2on && dut.g_mem2.u_mem2.push) n_push_off++;
  always @(posedge clk) if (reset_n && !m2on && !dut.g_mem2.u_mem2.wait_n) n_wait_off++;
  always @(negedge sram_we_n) begin
    n_sramwr++;
    if (!m2on && reset_n) n_sramwr_off++;
  end
  always @(clk) if (reset_n) begin
    #(HALF / 2);
    if (!b_mreq_n && rfsh_n) begin
      if (m2on) begin n_bus_mreq_on++; fail($sformatf("/MREQ on the bus at %04h with mode 2 on", b_a)); end
      else n_bus_mreq_off++;
    end
    if (!b_rd_n && b_mreq_n && b_iorq_n && m1_n) fail($sformatf("/RD with no /MREQ and no /IORQ at %04h", b_a));
    if (!b_iorq_n && m1_n && m2on && (b_a[7:0] == 8'h78 || b_a[7:0] == 8'h7C))
      fail($sformatf("bank port %02h on the bus with mode 2 on", b_a[7:0]));
  end
  always @(negedge b_mreq_n) #1 if (reset_n && !rfsh_n) n_rfsh++;

  task automatic expect_got(input int i, input logic [7:0] want, input string what);
    if (i >= got.size()) fail($sformatf("%0s: no result %0d", what, i));
    else if (got[i] !== want) fail($sformatf("%0s: result %0d = %02h, expected %02h", what, i, got[i], want));
  endtask
  task automatic expect_io(input int i, input logic [7:0] p, input logic [7:0] d);
    if (i >= iolog.size()) fail($sformatf("no bus I/O %0d", i));
    else if (iolog[i] !== {p, d}) fail($sformatf("bus I/O %0d = %04h, expected %02h%02h", i, iolog[i], p, d));
  endtask

  initial begin
    repeat (5) @(posedge clk);
    reset_n = 1'b1;
    fork
      wait (!halt_n);
      begin #20_000_000; fail("no HALT"); end
    join_any
    disable fork;
    repeat (20) @(posedge clk);

    expect_got(0, 8'hEE, "8100h from the bus with mode 2 off");
    expect_got(1, 8'h99, "0100h after the bank write made while off (RAM bank 81h)");
    expect_got(2, 8'h12, "8100h, the old contents of mode 2");
    expect_got(3, 8'h11, "0100h of RAM bank 80h");
    if (got.size() != 4) fail($sformatf("%0d results, expected 4", got.size()));
    if (tests.size() != 4 || tests[3] != 8'hFF) fail("the program did not run all steps");
    if (bmem[16'h8100] !== 8'h77) fail($sformatf("bus memory 8100h = %02h, expected 77h", bmem[16'h8100]));
    if (iolog.size() != 9) fail($sformatf("%0d other I/O writes on the bus, expected 9", iolog.size()));
    expect_io(0, 8'hEE, 8'h5A);  expect_io(1, 8'hEE, 8'h38);  expect_io(2, 8'hEE, 8'h30);
    expect_io(3, 8'hEE, 8'h52);  expect_io(4, 8'h78, 8'h81);
    expect_io(5, 8'hEE, 8'h5A);  expect_io(6, 8'hEE, 8'h38);  expect_io(7, 8'hEE, 8'h30);
    expect_io(8, 8'hEE, 8'h52);
    if (n_push_off) fail($sformatf("%0d FIFO pushes while mode 2 was off", n_push_off));
    if (n_wait_off) fail($sformatf("%0d wait states while mode 2 was off", n_wait_off));
    if (n_sramwr_off) fail($sformatf("%0d SRAM write cycles while mode 2 was off", n_sramwr_off));
    if (n_sramwr < 2) fail("no SRAM write at all: the test does not test");
    if (n_bus_mreq_off < 10) fail($sformatf("only %0d memory cycles on the bus while off", n_bus_mreq_off));
    if (derr) fail("error");
    if (u_ram.errors) fail($sformatf("the SRAM model found %0d errors", u_ram.errors));
    if (n_rfsh < 50) fail($sformatf("only %0d refresh cycles", n_rfsh));
    $display("tb_mem2_ctl: HALF %0d ns, %0d lines: %0d memory cycles on the bus while off, %0d SRAM writes in all, %0d refresh",
             HALF, LINES, n_bus_mreq_off, n_sramwr, n_rfsh);
    if (fails) $display("FAIL"); else $display("PASS");
    $finish;
  end

endmodule
