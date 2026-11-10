// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The control port (docs/z80_control.md): one 8-bit I/O port at BASE, with
// which Z80 code turns each extra part of the module on or off, down to a
// plain Z80.  The port is locked until Z80 code writes the key to it.
//
//   LOCKED  (after every reset)  The port is not internal.  Its cycles go to
//           the bus as on a real Z80 (hit 0).  The module only watches the
//           end of each I/O write to BASE.  Four writes in a row of 5Ah 38h
//           30h 52h ("Z80R") open the port; any other write to BASE starts
//           the count again (5Ah counts as the first byte).
//   OPEN    The next I/O cycles at BASE are internal.  A read gives
//           {present[3:0], enable[3:0]} and does not close the port.  The
//           first write is the command and closes the port; after a command
//           with MOVE the second write is the new BASE.
//   GONE    After a command with HIDE the port does nothing (no watch, no
//           decode) until the next reset.
//
// Command byte (bit 0 OVL, 1 M2, 2 ACIA, 3 DBG are in the order of present
// and enable):
//   0 OVL  memory mode 1 on        1 M2  memory mode 2 on
//   2 ACIA the console ACIA on     3 DBG the debug unit on the Z80 side
//   4, 5   must be 0: the write is ignored and the port closes
//   6 MOVE the next write is the new BASE, then the port closes
//   7 HIDE the port is gone until the next reset
// A bit for a part that is not in the build reads 0 and a write cannot set it.
// With dbg_lock the DBG bit cannot go to 0.
//
// Every reset loads init_*: the enables, the hide state and BASE.  The
// enables change on the edge that ends the command IOW (T-state 4), so the
// next T1 sees the new state and no cycle changes decode in flight.

module z80r_ctl (
    input  logic        clk,
    input  logic        rst_n,         // the core's reset: loads init_*
    input  logic        run,           // the pin stage drives the bus
    input  logic  [2:0] cy,            // the cycle on the pins (z80r_pins C_ codes)
    input  logic  [3:0] t,
    input  logic  [7:0] a,             // A7..A0 only, as a real OUT (n),A
    input  logic        x_cyc,         // a cycle of the debug memory port
    input  logic  [7:0] wdata,
    input  logic  [3:0] present,       // {DBG, ACIA, M2, OVL} in the build
    input  logic  [3:0] init_en,       // the enables after a reset
    input  logic        init_gone,     // 1: hidden from power-up
    input  logic  [7:0] init_base,
    input  logic        dbg_lock,      // 1: the DBG bit cannot go to 0
    output logic        hit,
    output logic  [7:0] q,
    output logic  [3:0] en             // {DBG, ACIA, M2, OVL}
);

  localparam logic [2:0] C_IOR = 3'd4, C_IOW = 3'd5;

  logic [3:0] en_r = 4'b0000;
  logic [7:0] base = 8'h00;
  logic       gone = 1'b1, open_r = 1'b0, mv = 1'b0;
  logic [1:0] seq = 2'd0;              // key bytes seen

  logic at_base, wr_end;
  assign at_base = run && !x_cyc && !gone && (a == base) && (cy == C_IOR || cy == C_IOW);
  assign wr_end  = at_base && (cy == C_IOW) && (t == 4'd4);
  assign hit     = at_base && open_r;
  assign q       = {present, en_r};
  assign en      = en_r;

  logic [7:0] key;
  always_comb
    case (seq)
      2'd0:    key = 8'h5A;
      2'd1:    key = 8'h38;
      2'd2:    key = 8'h30;
      default: key = 8'h52;
    endcase

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      en_r   <= init_en;
      gone   <= init_gone;
      base   <= init_base;
      open_r <= 1'b0;
      mv     <= 1'b0;
      seq    <= 2'd0;
    end else if (wr_end) begin
      if (open_r) begin
        if (mv) begin
          base   <= wdata;
          mv     <= 1'b0;
          open_r <= 1'b0;
        end else if (wdata[5:4] != 2'b00) begin
          open_r <= 1'b0;                       // reserved bits: ignored
        end else begin
          en_r <= {dbg_lock ? en_r[3] : (wdata[3] && present[3]), wdata[2:0] & present[2:0]};
          if (wdata[7]) begin gone <= 1'b1;  open_r <= 1'b0; end
          else if (wdata[6]) mv <= 1'b1;        // stays open for the new BASE
          else open_r <= 1'b0;
        end
      end else if (wdata == key) begin
        if (seq == 2'd3) begin open_r <= 1'b1;  seq <= 2'd0; end
        else seq <= seq + 2'd1;
      end else begin
        seq <= (wdata == 8'h5A) ? 2'd1 : 2'd0;
      end
    end
  end

endmodule
