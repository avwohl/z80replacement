// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The memory port of the debug unit on the Z80 bus (docs/debugger.md, item 5).
//
// z80fpga's dbg_unit reads and writes memory through a port: it holds mem_req
// until mem_ack, and takes mem_rdata on the clock where mem_ack is high.  This
// module answers the port with a real memory read or memory write cycle on the
// bus.  It gives the pin stage a T-state and an address (the x_ ports of
// z80r_pins), so the pin stage makes the same edges as for a cycle of the core:
//
//   T1  address; /MREQ (and /RD) from the T1 fall; write data from the T1 fall
//   T2  /WR from the T2 fall; /WAIT sampled at the T2 fall
//   TW  T2 again while that sample is low
//   T3  the pin stage captures the read byte at the T3 fall; /MREQ, /RD and
//       /WR end at the T3 fall
//
// A cycle starts only while the unit holds the core and the bus is idle
// (`idle`), so a cycle of the core is never cut.  The clock is the bus CLK.

module z80r_dbg_mem (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        idle,
    // the memory port of dbg_unit
    input  logic        mem_req,
    input  logic        mem_we,
    input  logic [15:0] mem_addr,
    input  logic  [7:0] mem_wdata,
    output logic  [7:0] mem_rdata,
    output logic        mem_ack,
    // to and from z80r_pins
    output logic        x_cyc_on,
    output logic        x_we,
    output logic  [3:0] x_t,
    output logic [15:0] x_a,
    output logic  [7:0] x_dout,
    input  logic  [7:0] x_rdata,
    input  logic        x_wait_n
);

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      x_cyc_on <= 1'b0;  x_we <= 1'b0;  x_t <= 4'd1;
      x_a <= 16'h0000;  x_dout <= 8'h00;
      mem_ack <= 1'b0;  mem_rdata <= 8'h00;
    end else begin
      mem_ack <= 1'b0;
      if (!x_cyc_on) begin
        // mem_ack is high for one clock; the unit drops mem_req on the edge
        // that sees it, so a request seen here with mem_ack low is a new one
        if (mem_req && idle && !mem_ack) begin
          x_cyc_on <= 1'b1;
          x_t      <= 4'd1;
          x_we     <= mem_we;
          x_a      <= mem_addr;
          x_dout   <= mem_wdata;
        end
      end else begin
        case (x_t)
          4'd1:    x_t <= 4'd2;
          4'd2:    if (x_wait_n) x_t <= 4'd3;      // else a wait state
          default: begin                           // the end of T3
            x_cyc_on  <= 1'b0;
            x_t       <= 4'd1;
            mem_ack   <= 1'b1;
            mem_rdata <= x_rdata;
          end
        endcase
      end
    end
  end

endmodule
