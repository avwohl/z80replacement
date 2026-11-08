// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of memory mode 2 (gateware/bus/z80r_mem2.sv): z80r_bus with
// MEM2 = 1, the DRAM side (z80r_mem2_dram.sv with the init sequencer), and
// the LiteDRAM simulation core.  The bench puts mem2_prog.z80 in ROM bank 0
// of the DRAM model (physical 00000h), the marker C3h at 08123h (ROM bank 1,
// address 0123h), and zeros in the RAM (80000h to FFFFFh), straight into the
// arrays of the model.  A bus model with a random /WAIT answers I/O reads
// with A5h and takes the results on port 40h and the test numbers on port
// 41h.
//
// The bench checks the results of the program, and on the bus:
//   - no /MREQ except for a refresh: all memory is internal
//   - no I/O cycle on the bus for the bank ports 78h and 7Ch
//   - no /RD or /WR without /MREQ or /IORQ, except /RD of an internal fetch
//     (the opcode echo)
//   - the core does not start before the DRAM init is done
//
// BOOT = 1: the boot copy loads the program instead.  The flash model holds
// a slot 0 for mode 2 (tools/z80r_romimg.py --mode2, ROMKB KB, the ACIA at
// 90h) and no selector.  The bench fills ROM bank 0 of the DRAM with 76h
// (HALT), so the program runs only from the copy.  The bench also checks
// boot_ok, that the copy waits for the DRAM init, and that the core waits
// for the copy.

`timescale 1ns/100ps

module tb_mem2 #(
    parameter int HALF  = 50,           // half a T-state in ns: 10 MHz
    parameter int LINES = 2048,
    parameter int BOOT  = 0,
    parameter int ROMKB = 4
);

  logic clk = 1'b0;
  always #(HALF) clk = ~clk;
  logic sclk = 1'b0;
  always #10.4 sclk = ~sclk;            // 48 MHz, the clock of the DRAM core

  integer seed = 32'h3E2D;
  integer fails = 0;
  task automatic fail(input string what);
    if (fails < 20) $display("  FAIL at %0t ns: %0s", $time, what);
    fails = fails + 1;
  endtask

  // ---------------------------------------------------------------- the DUT
  logic reset_n = 1'b0, wait_n = 1'b1;
  wire [15:0] a;
  wire  [7:0] d_out;
  wire        d_drive, mreq_n, iorq_n, rd_n, wr_n, m1_n, rfsh_n, halt_n, busak_n;
  wire        aoe_n, coe_n, stopped, jtdo1, boot_ok;
  logic [7:0] resp;
  logic       resp_en;
  wire  [7:0] b_d      = d_drive ? d_out : (resp_en ? resp : 8'hzz);
  wire [15:0] b_a      = aoe_n ? 16'hzzzz : a;
  wire        b_mreq_n = coe_n ? 1'b1 : mreq_n;
  wire        b_iorq_n = coe_n ? 1'b1 : iorq_n;
  wire        b_rd_n   = coe_n ? 1'b1 : rd_n;
  wire        b_wr_n   = coe_n ? 1'b1 : wr_n;

  logic        dclk, drst, init_done, init_error;
  logic [28:0] req_data;
  logic        req_valid, req_pop, line_t, ready, derr;
  logic [127:0] line_data;

  logic clk25 = 1'b0;
  always #20 clk25 = ~clk25;
  wire  fl_cs_n, fl_sck, fl_mosi;
  logic fl_miso = 1'b1;
  wire        b2_we, b2_full;
  wire [19:0] b2_addr;
  wire  [7:0] b2_data;

  z80r_bus #(.DEBUG (1'b0), .MEM2 (1'b1), .MEM2_LINES (LINES), .BOOT (BOOT != 0),
             .MEM2_ROM_KB (ROMKB), .ACIA (BOOT != 0), .ACIA_BASE (8'h80)) dut (
      .clk (clk), .reset_n (reset_n), .wait_n (wait_n), .int_n (1'b1),
      .nmi_n (1'b1), .busrq_n (1'b1), .d_in (b_d), .a (a), .d_out (d_out),
      .d_drive (d_drive), .mreq_n (mreq_n), .iorq_n (iorq_n), .rd_n (rd_n),
      .wr_n (wr_n), .m1_n (m1_n), .rfsh_n (rfsh_n), .halt_n (halt_n),
      .busak_n (busak_n), .aoe_n (aoe_n), .coe_n (coe_n),
      .jt_tck (1'b0), .jt_tdi (1'b0), .jt_ce1 (1'b0), .jt_shift (1'b0),
      .jt_update (1'b0), .jt_rstn (1'b1), .jt_tdo1 (jtdo1), .dbg_stopped (stopped),
      .clk25 (clk25), .uart_rx (1'b1), .uart_tx (),
      .fl_cs_n (fl_cs_n), .fl_sck (fl_sck), .fl_mosi (fl_mosi), .fl_miso (fl_miso),
      .boot_ok (boot_ok),
      .b2_we (b2_we), .b2_addr (b2_addr), .b2_data (b2_data), .b2_full (b2_full),
      .dclk (dclk), .drst (drst), .m2_req_data (req_data), .m2_req_valid (req_valid),
      .m2_req_pop (req_pop), .m2_line_data (line_data), .m2_line_t (line_t),
      .m2_ready (ready)
  );

  logic        wb_cyc, wb_stb, wb_we, wb_ack, wb_err;
  logic [29:0] wb_adr;
  logic [31:0] wb_dw, wb_dr;
  logic        cvalid, cwe, cready, wvalid, wready, rvalid;
  logic [23:0] caddr;
  logic [127:0] wdat, rdat;
  logic [15:0] wwe;

  // BOOT: an init that lasts longer than the 40 us start wait of the boot
  // copy, so that the copy must wait for `go`; and a stall of the native port
  // for 20 us during the copy, so that the boot FIFO fills and `hold` must
  // stop the copy
  localparam PROG = BOOT ? "build/init_sim_slow.memh" : "build/init_sim_fast.memh";
  logic stall = 1'b0;
  initial if (BOOT) begin
    wait (ready);
    #100_000;
    @(negedge dclk) stall = 1'b1;      // between the edges of the DRAM clock
    #20_000;
    @(negedge dclk) stall = 1'b0;
  end
  integer n_hold = 0;
  always @(posedge clk25) if (b2_full) n_hold++;

  z80r_mem2_dram #(.PROG (PROG), .NSTEPS (64)) u_side (
      .clk (dclk), .rst (drst),
      .req_data (req_data), .req_valid (req_valid), .req_pop (req_pop),
      .line_data (line_data), .line_t (line_t), .ready (ready), .error (derr),
      .bclk (clk25), .b_we (b2_we), .b_addr (b2_addr), .b_data (b2_data), .b_full (b2_full),
      .wb_cyc (wb_cyc), .wb_stb (wb_stb), .wb_we (wb_we), .wb_adr (wb_adr),
      .wb_dat_w (wb_dw), .wb_ack (wb_ack), .wb_dat_r (wb_dr),
      .cmd_valid (cvalid), .cmd_we (cwe), .cmd_addr (caddr), .cmd_ready (cready && !stall),
      .wdata_valid (wvalid), .wdata (wdat), .wdata_we (wwe), .wdata_ready (wready && !stall),
      .rdata_valid (rvalid), .rdata (rdat), .lvl_result ()
  );

  litedram_sim u_ram (
      .clk (sclk), .init_done (init_done), .init_error (init_error), .sim_trace (1'b0),
      .user_clk (dclk), .user_rst (drst),
      .user_port_z80_cmd_addr (caddr), .user_port_z80_cmd_ready (cready),
      .user_port_z80_cmd_valid (cvalid && !stall), .user_port_z80_cmd_we (cwe),
      .user_port_z80_rdata_data (rdat), .user_port_z80_rdata_ready (1'b1),
      .user_port_z80_rdata_valid (rvalid),
      .user_port_z80_wdata_data (wdat), .user_port_z80_wdata_ready (wready),
      .user_port_z80_wdata_valid (wvalid && !stall), .user_port_z80_wdata_we (wwe),
      .wb_ctrl_ack (wb_ack), .wb_ctrl_adr (wb_adr), .wb_ctrl_bte (2'b00), .wb_ctrl_cti (3'b000),
      .wb_ctrl_cyc (wb_cyc), .wb_ctrl_dat_r (wb_dr), .wb_ctrl_dat_w (wb_dw),
      .wb_ctrl_err (wb_err), .wb_ctrl_sel (4'hF), .wb_ctrl_stb (wb_stb), .wb_ctrl_we (wb_we)
  );

  // ---------------------------------------------------- the DRAM contents
  // native word w: bank array w[9:7], index {w[23:10], w[6:0]}
  task automatic put(input logic [23:0] w, input logic [127:0] v);
    logic [15:0] i;
    i = {w[16:10], w[6:0]};
    case (w[9:7])
      3'd0: u_ram.mem[i]   = v;
      3'd1: u_ram.mem_1[i] = v;
      3'd2: u_ram.mem_2[i] = v;
      3'd3: u_ram.mem_3[i] = v;
      3'd4: u_ram.mem_4[i] = v;
      3'd5: u_ram.mem_5[i] = v;
      3'd6: u_ram.mem_6[i] = v;
      3'd7: u_ram.mem_7[i] = v;
    endcase
  endtask

  logic [7:0] rom0 [0:32767];
  initial begin
    logic [127:0] v;
    $readmemh("build/mem2_prog.hex", rom0);
    #1;
    for (int w = 0; w < 65536; w++) put(24'(w), 128'h0);
    for (int w = 0; w < 2048; w++) begin
      for (int b = 0; b < 16; b++) v[8*b +: 8] = BOOT ? 8'h76 : rom0[16*w + b];
      put(24'(w), v);
    end
    v = 128'h0;  v[8*3 +: 8] = 8'hC3;      // 08123h: word 0812h, byte 3
    put(24'h000812, v);
  end

  // ------------------------------------------------------------ the bus model
  always_comb begin
    resp_en = 1'b0;
    resp    = 8'h00;
    if (!b_rd_n && !b_mreq_n)      begin resp_en = 1'b1; resp = 8'h76; end
    else if (!b_rd_n && !b_iorq_n) begin resp_en = 1'b1; resp = 8'hA5; end
  end
  always @(posedge clk) #1 if (d_drive && resp_en) fail("two drivers on the data bus");
  always @(posedge clk) begin #10; wait_n = ($random(seed) & 3) != 0; end

  // the I/O writes on the bus
  logic [7:0] got [$];
  logic [7:0] tests [$];
  logic [15:0] la; logic [7:0] ld; logic li = 1'b0;
  always @(posedge clk) if (!b_wr_n) begin la = b_a; ld = b_d; li = !b_iorq_n; end
  always @(posedge b_wr_n) if (reset_n) begin
    if (!li) fail("/WR with no /IORQ");
    else if (la[7:0] == 8'h40) got.push_back(ld);
    else if (la[7:0] == 8'h41) tests.push_back(ld);
    else fail($sformatf("I/O write to port %02h on the bus", la[7:0]));
  end

  integer n_mreq = 0, n_rfsh = 0, n_fetch_rd = 0, n_req = 0, n_tw = 0;
  always @(clk) if (reset_n) begin
    #(HALF / 2);
    if (!b_mreq_n && rfsh_n) begin n_mreq++; fail($sformatf("/MREQ on the bus at %04h", b_a)); end
    if (!b_rd_n && b_mreq_n && b_iorq_n && m1_n) fail($sformatf("/RD with no /MREQ and no /IORQ at %04h", b_a));
    if (!b_iorq_n && m1_n && (b_a[7:0] == 8'h78 || b_a[7:0] == 8'h7C))
      fail($sformatf("bank port %02h on the bus", b_a[7:0]));
  end
  always @(negedge b_mreq_n) #1 if (reset_n && !rfsh_n) n_rfsh++;
  always @(posedge clk) if (dut.g_mem2.u_mem2.push && !dut.g_mem2.u_mem2.wfull
                            && !dut.g_mem2.u_mem2.entry[28]) n_req++;
  always @(posedge clk) if (!dut.c_wait_n) n_tw++;
  // the wait states of the cache: rising edges in T2 with the internal /WAIT low
  integer n_mw = 0;
  always @(posedge clk) if (dut.b_t == 4'd2 && !dut.g_mem2.u_mem2.wait_n && dut.g_mem2.u_mem2.rcyc) n_mw++;
  // a line request comes only from T2 (or a wait state) of a read, for the
  // line of the address on the pins
  always @(posedge clk) if (dut.g_mem2.u_mem2.push && !dut.g_mem2.u_mem2.wfull
                            && !dut.g_mem2.u_mem2.entry[28]) begin
    if (!(dut.g_mem2.u_mem2.rcyc && dut.b_t == 4'd2))
      fail($sformatf("a line request outside T2 of a read (cycle %0d, T %0d)", dut.b_cy, dut.b_t));
    if (dut.g_mem2.u_mem2.entry[27:12] != dut.g_mem2.u_mem2.pa[19:4])
      fail("a line request for a line that is not on the pins");
  end


  // ------------------------------------------------- the flash model (BOOT)
  // SPI mode 0, READ only: slot 0 at 500000h; the rest (the selector) reads FFh
  localparam int SLOT_N = 16 + 1024 * ROMKB;
  logic [7:0]  fs0 [0:SLOT_N-1];
  logic [31:0] fcmd;
  integer      fbits = 0, n_sck_early = 0;
  time         t_boot_end = 0, t_first_sck = 0;
  initial begin
    for (int i = 0; i < SLOT_N; i++) fs0[i] = 8'hFF;
    if (BOOT) $readmemh("build/mem2_slot.memh", fs0);
  end
  always @(negedge fl_cs_n) fbits = 0;
  always @(posedge fl_cs_n) t_boot_end = $time;
  always @(posedge fl_sck) if (!fl_cs_n) begin
    if (t_first_sck == 0) t_first_sck = $time;
    if (!ready) n_sck_early++;
    if (fbits < 32) fcmd = {fcmd[30:0], fl_mosi};
    fbits = fbits + 1;
  end
  always @(negedge fl_sck) if (!fl_cs_n && fbits >= 32) begin
    integer at;
    logic [7:0] fb;
    at = fcmd[23:0] + (fbits - 32) / 8 - 32'h500000;
    fb = (at >= 0 && at < SLOT_N) ? fs0[at] : 8'hFF;
    #8 fl_miso = fb[7 - (fbits - 32) % 8];
  end
  integer n_m1_early = 0;
  always @(negedge m1_n) if (!ready || (BOOT && (t_boot_end == 0 || !fl_cs_n))) n_m1_early++;

  // ------------------------------------------------------------------ the run
  task automatic expect_got(input int i, input logic [7:0] want, input string what);
    if (i >= got.size()) fail($sformatf("%0s: no result %0d", what, i));
    else if (got[i] !== want) fail($sformatf("%0s: result %0d = %02h, expected %02h", what, i, got[i], want));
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

    expect_got(0, 8'h5A, "ROM read");
    expect_got(1, 8'h5A, "ROM after a write");
    expect_got(2, 8'h12, "common RAM 8100h");
    expect_got(3, 8'h34, "common RAM 8101h");
    expect_got(4, 8'h56, "common RAM 8102h");
    expect_got(5, 8'hC3, "ROM bank 1 marker");
    expect_got(6, 8'h11, "RAM bank 80h");
    expect_got(7, 8'h22, "RAM bank 81h");
    expect_got(8, 8'd64, "RAM bank 82h, 64 bytes");
    expect_got(9, 8'd64, "RAM bank 83h, 64 bytes");
    if (got.size() != 10) fail($sformatf("%0d results, expected 10", got.size()));
    if (tests.size() != 5 || tests[4] != 8'hFF) fail("the program did not run all tests");
    if (n_m1_early) fail("the core ran before the DRAM init (and the boot copy) was done");
    if (BOOT) begin
      if (!boot_ok) fail("boot_ok is 0");
      if (n_sck_early) fail("the boot copy ran before the DRAM init was done");
      if (n_hold == 0) fail("the boot FIFO was never full: hold is not tested");
    end
    if (derr) fail("init error");
    if (n_rfsh < 100) fail($sformatf("only %0d refresh cycles", n_rfsh));
    $display("tb_mem2: HALF %0d ns, %0d lines: %0d line requests, %0d T-states of cache wait (%0d.%01d a request), %0d with /WAIT low, %0d refresh",
             HALF, LINES, n_req, n_mw, n_mw / n_req, (10 * n_mw / n_req) % 10, n_tw, n_rfsh);
    if (fails) $display("FAIL"); else $display("PASS");
    $finish;
  end

endmodule
