// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Memory mode 1, the overlay (docs/memory.md): 4 KB pages of the 64 KB
// address space come from block RAM in the FPGA, and the pin stage keeps the
// cycles of those pages off the bus (z80r_pins.sv, the o_ ports).
//
//   map   bit p set: page p (addresses p000h to pFFFh) is internal
//   ro    bit p set: the core cannot write page p (a ROM).  The write is
//         dropped, and the bus does not see it either.  The debug memory port
//         writes it all the same: that is how a ROM image gets loaded.
//         map and ro are inputs: the OVL_MAP and OVL_RO of the bitstream, or
//         the settings of the flash image (z80r_boot.sv).  They stay steady
//         while the core runs.
//   KB    the size of the block RAM, 4 to 64 KB, a power of 2.  A page goes to
//         block RAM page (p mod KB/4), so the pages of map must differ in that.
//   INIT  a hex file for $readmemh (one byte per word), or "" for zeros
//
// The cycle is the one on the bus pins (the core's, or the debug memory
// port's): an opcode fetch, the fetch of an NMI response, a memory read or a
// memory write.  A refresh, an I/O cycle and an acknowledge never hit.
//
// The block RAM reads on each rising edge, from the address of the T-state
// that ends: the address of T1 gives q in T2, before the fetch takes the byte
// at the T3 rise and a memory read takes it at the T3 fall.  A write takes
// place on the rising edge at the end of T3.

module z80r_ovl #(
    parameter int          KB   = 16,
    parameter              INIT = "",
    parameter bit          BOOT = 1'b0   // port B: the boot copy (z80r_boot.sv)
) (
    input  logic        clk,
    input  logic [15:0] map,       // the internal pages
    input  logic [15:0] ro,        // the read-only pages
    input  logic        en,        // 0: the overlay is off (z80r_ctl.sv); the block RAM keeps its contents
    input  logic        run,       // the pin stage drives the bus (no reset, no hold)
    input  logic  [2:0] cy,        // the cycle on the pins (z80r_pins C_ codes)
    input  logic  [3:0] t,         // its T-state
    input  logic [15:0] a,         // the address on the pins
    input  logic        x_cyc,     // the cycle is the debug memory port's
    input  logic  [7:0] wdata,     // the data of a write
    output logic        hit,
    output logic  [7:0] q,
    // port B, on clk25: the writes of the boot copy, while the core is in reset
    input  logic        bclk,
    input  logic        bwe,
    input  logic [15:0] baddr,
    input  logic  [7:0] bdata
);

  localparam logic [2:0] C_M1 = 3'd1, C_MR = 3'd2, C_MW = 3'd3, C_NMIA = 3'd7;
  localparam int AW = $clog2(KB * 1024);
  localparam int NP = KB / 4;

  // The pages of map must not share a block RAM page.  The check runs in
  // simulation, at each change of map; tools/z80r_romimg.py makes the same
  // check for the flash settings.
  function automatic bit pages_ok(input logic [15:0] m);
    bit ok;
    ok = 1'b1;
    for (int i = 0; i < 16; i++)
      for (int j = i + 1; j < 16; j++)
        if (m[i] && m[j] && (i % NP) == (j % NP)) ok = 1'b0;
    pages_ok = ok;
  endfunction

  logic [7:0] mem [0:(1 << AW) - 1];

`ifndef SYNTHESIS
  initial begin
    if (KB < 4 || KB > 64 || (KB & (KB - 1)) != 0)
      $fatal(1, "z80r_ovl: KB = %0d; use 4, 8, 16, 32 or 64", KB);
    // zeros, then the file: in one block, so the order is fixed
    for (int i = 0; i < (1 << AW); i++) mem[i] = 8'h00;
    if (INIT != "") $readmemh(INIT, mem);
  end
  always @(map)
    if (!pages_ok(map))
      $fatal(1, "z80r_ovl: map %04h has two pages in the same block RAM page of KB = %0d",
             map, KB);
`else
  // The block RAM of the ECP5 starts at 0 after the configuration.
  generate
    if (INIT != "") begin : g_init
      initial $readmemh(INIT, mem);
    end
  endgenerate
`endif

  logic mcyc, we;
  assign mcyc = (cy == C_M1) || (cy == C_NMIA) || (cy == C_MR) || (cy == C_MW);
  assign hit  = en && run && mcyc && map[a[15:12]];
  assign we   = hit && (cy == C_MW) && (t == 4'd3) && (x_cyc || !ro[a[15:12]]);

  always_ff @(posedge clk) begin
    q <= mem[a[AW-1:0]];
    if (we) mem[a[AW-1:0]] <= wdata;
  end

  generate
    if (BOOT) begin : g_boot
      always_ff @(posedge bclk) if (bwe) mem[baddr[AW-1:0]] <= bdata;
    end
  endgenerate

endmodule
