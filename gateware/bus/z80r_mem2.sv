// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Memory mode 2, the banked memory (docs/memory.md): the ROM and the RAM of a
// RomWBW SBC system, in the SRAM, with a cache in block RAM.  Every
// memory cycle on the pins is internal: the pin stage keeps it off the bus
// (o_hit), as for the overlay.  The refresh still goes to the bus.
//
// The bank scheme is z80fpga's z80_mmu.sv: 32 KB banks, a write to port 78h
// or 7Ch selects the bank of the low 32 KB; banks 00h-0Fh are ROM and
// 80h-8Fh are RAM; the high 32 KB is always bank 8Fh.  The two ports are
// internal too.  The physical address is 20 bits: the ROM at 00000h-7FFFFh,
// the RAM at 80000h-FFFFFh.  A core write to a ROM bank is dropped; a write
// of the debug memory port (x_cyc) goes through, to load a ROM image.
//
// The cache: LINES lines of 16 bytes (16 bytes of the SRAM), direct
// mapped, in block RAM.  The data and the tags are read on each rising edge,
// from the address on the pins, as the overlay reads its block RAM: the
// address of T1 gives the line in T2.  `hit` compares the tag in T2, and
// a read that misses lowers the internal /WAIT (o_wait_n) before the falling
// edge of T2, where the pin stage samples /WAIT.  The miss sends a line
// request to the SRAM side, and the wait ends when the line is in the cache.
// Writes go through: a write updates the line if the line is in the cache,
// and always goes to the SRAM side.  One FIFO carries the writes and the line
// requests, so that a read never passes an earlier write.  A write waits only
// if the FIFO is full.
//
// The SRAM side (gateware/sram/z80r_mem2_sram.sv) runs on its own clock
// (dclk, clk25).  The FIFO crosses to it; the line comes back with a
// toggle and a two-register synchronizer (one request at a time).
//
// FIFO entry: {we, addr[19:0], data[7:0]}.  A read (we 0) asks for the line
// of addr; the answer is the 16 bytes of the line, byte i at bits 8i+7..8i.

module z80r_mem2 #(
    parameter int LINES = 2048          // 16-byte lines: 2048 is 32 KB
) (
    input  logic         clk,
    input  logic         rst_n,         // the core's reset (for the bank register)
    input  logic         en,            // 0: mode 2 is off (z80r_ctl.sv): the cycles go to the bus
    input  logic         run,
    input  logic   [2:0] cy,
    input  logic   [3:0] t,
    input  logic  [15:0] a,
    input  logic         x_cyc,
    input  logic   [7:0] wdata,
    output logic         hit,           // the cycle is internal
    output logic   [7:0] q,
    output logic         wait_n,        // internal /WAIT, sampled by the pin stage
    // the bank of the debug unit (z80_mmu.sv bank_ovr), and the CPU's bank
    input  logic         bank_ovr_en,
    input  logic   [7:0] bank_ovr,
    output logic   [7:0] cur_bank,
    // the SRAM side
    input  logic         dclk,
    input  logic         drst,
    output logic  [28:0] req_data,      // the FIFO, read side, on dclk
    output logic         req_valid,
    input  logic         req_pop,
    input  logic [127:0] line_data,     // on dclk: steady when line_t changes
    input  logic         line_t         // toggles when a line request is done
);

  localparam logic [2:0] C_M1 = 3'd1, C_MR = 3'd2, C_MW = 3'd3, C_IOR = 3'd4,
                         C_IOW = 3'd5, C_NMIA = 3'd7;
  localparam int IW = $clog2(LINES);
  localparam int TW = 16 - IW;           // tag bits of the 16-bit line address

  // ---------------------------------------------------------------- banks
  logic        io, iow, port_hit, sel_rom;
  logic [18:0] phys;
  logic  [7:0] port_q;
  // io and iow do not use en: the bank register follows the writes to the
  // bank ports also while mode 2 is off (the cycle then goes to the bus too)
  assign io  = run && (cy == C_IOR || cy == C_IOW);
  assign iow = run && cy == C_IOW && t == 4'd4;
  z80_mmu u_mmu (
      .clk (clk), .rst_n (rst_n),
      .cpu_addr (a), .port_addr (a[7:0]), .port_wdata (wdata), .port_wr (iow && port_hit),
      .port_rdata (port_q), .port_hit (port_hit),
      .phys_addr (phys), .sel_rom (sel_rom), .bank_valid (),
      .bank_ovr_en (bank_ovr_en), .bank_ovr (bank_ovr), .cur_bank_o (cur_bank)
  );

  logic [19:0] pa;                      // the physical address
  assign pa = {!sel_rom, phys};

  // ---------------------------------------------------------------- cache
  logic mcyc, rcyc, wcyc;
  // With en low there is no read, no write, no line request and no wait.
  assign mcyc = run && (cy == C_M1 || cy == C_NMIA || cy == C_MR || cy == C_MW);
  assign rcyc = en && run && (cy == C_M1 || cy == C_NMIA || cy == C_MR);
  assign wcyc = en && run && cy == C_MW;

  logic [127:0] cdata [0:LINES-1];
  logic [TW:0]  ctag  [0:LINES-1];      // {valid, tag}
`ifndef SYNTHESIS
  initial for (int i = 0; i < LINES; i++) ctag[i] = '0;
`endif

  logic [IW-1:0] idx, f_idx;
  logic        busy = 1'b0;             // a line request is out
  logic [15:0] req_line = '0;           // the line of the request
  assign idx = pa[IW+3:4];
  logic [127:0] dq;
  logic [TW:0]  tq;
  logic [19:0]  pa_q;
  // One write port: the write of a line (fill), or of one byte (a write cycle
  // whose line is in the cache); never both at once.
  logic         fill_we, byte_we;
  logic [127:0] fill_data;
  logic  [3:0]  byte_n;
  logic [15:0]  w_be;
  logic [IW-1:0] w_idx;
  logic [127:0] w_d;
  assign w_be  = fill_we ? 16'hFFFF : byte_we ? (16'h1 << byte_n) : 16'h0;
  assign w_idx = fill_we ? f_idx : idx;
  assign w_d   = fill_we ? fill_data : {16{wdata}};
  always_ff @(posedge clk) begin
    dq   <= cdata[idx];
    tq   <= ctag[idx];
    pa_q <= pa;
    for (int i = 0; i < 16; i++)
      if (w_be[i]) cdata[w_idx][8*i +: 8] <= w_d[8*i +: 8];
    if (fill_we) ctag[f_idx] <= {1'b1, req_line[15:IW]};
  end

  // The bypass: on the edge of a fill, the block RAM read still gives the old
  // line, so for the clock after the fill the line comes from byp_d.  The
  // wait of the miss then ends one clock sooner.  From the next edge on, the
  // block RAM gives the new line.
  logic         byp = 1'b0;
  logic [127:0] byp_d;
  logic [15:0]  byp_line;
  always_ff @(posedge clk) begin
    byp <= fill_we;
    if (fill_we) begin byp_d <= fill_data; byp_line <= req_line; end
  end

  logic fresh, inline, byp_hit;
  assign fresh   = (pa_q == pa);        // dq and tq belong to this address
  assign byp_hit = byp && byp_line == pa[19:4];
  assign inline  = (fresh && tq[TW] && tq[TW-1:0] == pa[19:IW+4]) || byp_hit;

  // ---------------------------------------------------------------- misses
  logic        push, wfull;
  logic [28:0] entry;
  logic        rom_w;                   // a core write to ROM: dropped
  assign rom_w = sel_rom && !x_cyc;

  // The reply: the toggle into clk.  The first register takes it on the
  // falling edge, the second on the rising edge: half a clock for each, which
  // is 25 ns even at 20 MHz, and the fill is 1.5 clocks sooner than with two
  // rising edges.
  logic       lt_n = 1'b0;
  logic [1:0] lt = '0;
  always_ff @(negedge clk) lt_n <= line_t;
  always_ff @(posedge clk) lt <= {lt[0], lt_n};
  logic got;
  assign got = lt[1] != lt[0];

  // A read that misses asks for the line in T2 or a wait state (t is 2 in
  // both).  Not later: in T3 and T4 of an opcode fetch the pins carry the
  // refresh address.  A write goes into the FIFO on the edge that ends T3,
  // the edge where the overlay writes.
  logic wr_end;
  assign wr_end = wcyc && t == 4'd3;
  always_comb begin
    push  = 1'b0;
    entry = {1'b0, pa, 8'h00};
    if (rcyc && t == 4'd2 && !inline && !busy && fresh) begin
      push = 1'b1;  entry = {1'b0, pa[19:4], 4'h0, 8'h00};
    end else if (wr_end && !rom_w) begin
      push = 1'b1;  entry = {1'b1, pa, wdata};
    end
  end

  always_ff @(posedge clk) begin
    if (push && !wfull && !entry[28]) begin busy <= 1'b1; req_line <= pa[19:4]; end
    if (got) busy <= 1'b0;
  end
  assign fill_we   = got;
  assign fill_data = line_data;          // steady: the SRAM side changed it before the toggle
  assign f_idx     = req_line[IW-1:0];
  assign byte_we   = wr_end && !rom_w && inline;
  assign byte_n    = pa[3:0];

  z80r_afifo #(.W (29), .DEPTH (16)) u_fifo (
      .wclk (clk), .wrst (1'b0), .wpush (push), .wdata (entry), .wfull (wfull),
      .rclk (dclk), .rrst (drst), .rpop (req_pop), .rdata (req_data), .rvalid (req_valid)
  );

  // ---------------------------------------------------------------- the core side
  // A read waits until its line is in the cache; a write waits while the FIFO
  // is full (it pushes at the end of T3, and only this side pushes).
  assign wait_n = !((rcyc && t == 4'd2 && !inline) || (wcyc && t == 4'd2 && wfull));
  assign hit    = en && (mcyc || (io && port_hit));
  assign q      = (io && port_hit) ? port_q : byp_hit ? byp_d[8*pa[3:0] +: 8] : dq[8*pa_q[3:0] +: 8];

endmodule
