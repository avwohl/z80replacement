// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// A FIFO between two clocks, for memory mode 2 (z80r_mem2.sv): Gray-code
// pointers, each synchronized with two registers into the other clock.
// DEPTH is a power of 2.  The read side shows the oldest entry on rdata while
// `rvalid`; `rpop` takes it.  `wfull` and `rvalid` are safe: a pointer that
// is late in the other clock only makes the FIFO look fuller or emptier.

module z80r_afifo #(
    parameter int W     = 29,
    parameter int DEPTH = 16
) (
    input  logic         wclk,
    input  logic         wrst,
    input  logic         wpush,
    input  logic [W-1:0] wdata,
    output logic         wfull,
    input  logic         rclk,
    input  logic         rrst,
    input  logic         rpop,
    output logic [W-1:0] rdata,
    output logic         rvalid
);

  localparam int AW = $clog2(DEPTH);

  logic [W-1:0] mem [0:DEPTH-1];
  logic [AW:0] wbin = '0, wgray = '0, rbin = '0, rgray = '0;
  logic [AW:0] wq1 = '0, wq2 = '0;      // wgray in rclk
  logic [AW:0] rq1 = '0, rq2 = '0;      // rgray in wclk

  function automatic logic [AW:0] b2g(input logic [AW:0] b);
    b2g = b ^ (b >> 1);
  endfunction

  // the write side
  logic [AW:0] wbin_n;
  assign wbin_n = wbin + 1'b1;
  assign wfull  = (wgray == {~rq2[AW:AW-1], rq2[AW-2:0]});
  always_ff @(posedge wclk) begin
    if (wrst) begin
      wbin <= '0;  wgray <= '0;
    end else if (wpush && !wfull) begin
      mem[wbin[AW-1:0]] <= wdata;
      wbin  <= wbin_n;
      wgray <= b2g(wbin_n);
    end
    rq1 <= rgray;  rq2 <= rq1;
  end

  // the read side
  logic [AW:0] rbin_n;
  assign rbin_n = rbin + 1'b1;
  assign rvalid = (rgray != wq2);
  assign rdata  = mem[rbin[AW-1:0]];
  always_ff @(posedge rclk) begin
    if (rrst) begin
      rbin <= '0;  rgray <= '0;
    end else if (rpop && rvalid) begin
      rbin  <= rbin_n;
      rgray <= b2g(rbin_n);
    end
    wq1 <= wgray;  wq2 <= wq1;
  end

endmodule
