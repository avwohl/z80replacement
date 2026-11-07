// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The memory port of the debug unit on the Z80 bus (docs/debugger.md, items 5
// and 6).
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
// The bank view (the unit's 'K' command, `monitor bank XX`).  With BUS_BANK = 1
// and ovr_en high, an access to the low 32 KB is five cycles: an I/O write of
// ovr_bank to port 78h and to port 7Ch (the RomWBW SBC bank select writes
// both), the memory cycle, and I/O writes of the old values back to 78h and
// 7Ch.  bank78 and bank7c are the copies of the core's last writes to the two
// ports (z80r_bus).  An I/O write has the T-states of the core's OUT:
//
//   T1  address {data, port}, as OUT (n),A puts A on A15 to A8
//   T2  /IORQ and /WR from the T2 rise
//   TW  the automatic wait state; /WAIT sampled at its fall, repeated while low
//   T3  /IORQ and /WR end at the T3 fall
//
// The port does the switch and the restore for each byte, so the core never
// runs with the bank of the view.  With BUS_BANK = 0, ovr_en has no effect.
//
// Refresh at a stop (REFRESH = 1, docs/debugger.md item 3).  While `idle` is
// high and no access waits, the port runs refresh cycles back to back, one
// each 4 T-states, as a real Z80 does in HALT, but with no /M1 and no read:
//
//   T1, T2  no strobe
//   T3      /RFSH from the T3 rise; /MREQ from the T3 fall
//   T4      /MREQ ends at the T4 fall, /RFSH at the end of T4
//
// The address is {00H, 0, row}, and row counts 0 to 127.  The R register of
// the core does not change.  rf_busy is high from T1 to T4 of a refresh, so
// the bus (z80r_bus) waits for the end of the refresh before a resume or a
// bus hold.  An access waits for the end of the refresh too.
//
// A cycle starts only while the unit holds the core and the bus is idle
// (`idle`), so a cycle of the core is never cut.  The clock is the bus CLK.

module z80r_dbg_mem #(
    parameter bit BUS_BANK = 1'b1,
    parameter bit REFRESH  = 1'b1
) (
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
    // the bank view of dbg_unit, and the copies of the bank ports
    input  logic        ovr_en,
    input  logic  [7:0] ovr_bank,
    input  logic  [7:0] bank78,
    input  logic  [7:0] bank7c,
    // to and from z80r_pins
    output logic        x_cyc_on,
    output logic        x_we,
    output logic        x_io,
    output logic        x_rfsh,       // a refresh cycle: x_t 1 to 4, no x_cyc_on
    output logic        rf_busy,
    output logic  [3:0] x_t,
    output logic [15:0] x_a,
    output logic  [7:0] x_dout,
    input  logic  [7:0] x_rdata,
    input  logic        x_wait_n
);

  // the steps of one access: 0 and 1 switch, 2 is the memory cycle, 3 and 4
  // restore.  An access with no switch is step 2 only.
  logic  [2:0] step;
  logic        sw;                       // this access switches the bank
  logic        m_we;
  logic [15:0] m_addr;
  logic  [7:0] m_wdata, m_bank, o78, o7c;
  logic  [6:0] row;
  assign rf_busy = x_rfsh;

  // the cycle of a step: {io, address, data}
  task automatic load(input logic [2:0] s);
    x_t <= 4'd1;
    case (s)
      3'd0: begin x_io <= 1'b1; x_we <= 1'b1; x_a <= {m_bank, 8'h78}; x_dout <= m_bank; end
      3'd1: begin x_io <= 1'b1; x_we <= 1'b1; x_a <= {m_bank, 8'h7C}; x_dout <= m_bank; end
      3'd3: begin x_io <= 1'b1; x_we <= 1'b1; x_a <= {o78, 8'h78};    x_dout <= o78;    end
      3'd4: begin x_io <= 1'b1; x_we <= 1'b1; x_a <= {o7c, 8'h7C};    x_dout <= o7c;    end
      default: begin x_io <= 1'b0; x_we <= m_we; x_a <= m_addr;       x_dout <= m_wdata; end
    endcase
  endtask

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      x_cyc_on <= 1'b0;  x_we <= 1'b0;  x_io <= 1'b0;  x_t <= 4'd1;
      x_rfsh <= 1'b0;  row <= 7'd0;
      x_a <= 16'h0000;  x_dout <= 8'h00;
      mem_ack <= 1'b0;  mem_rdata <= 8'h00;
      step <= 3'd2;  sw <= 1'b0;  m_we <= 1'b0;  m_addr <= 16'h0000;
      m_wdata <= 8'h00;  m_bank <= 8'h00;  o78 <= 8'h00;  o7c <= 8'h00;
    end else begin
      mem_ack <= 1'b0;
      if (!x_cyc_on && x_rfsh && x_t != 4'd4) begin
        x_t <= x_t + 4'd1;                       // a refresh: T1 to T4
      end else if (!x_cyc_on) begin
        // nothing runs, or T4 of a refresh ends here
        x_rfsh <= 1'b0;
        x_t    <= 4'd1;
        if (mem_req && idle && !mem_ack) begin
          logic s;
          s = BUS_BANK && ovr_en && !mem_addr[15] &&
              (ovr_bank != bank78 || ovr_bank != bank7c);
          sw       <= s;
          m_we     <= mem_we;
          m_addr   <= mem_addr;
          m_wdata  <= mem_wdata;
          m_bank   <= ovr_bank;
          o78      <= bank78;
          o7c      <= bank7c;
          x_cyc_on <= 1'b1;
          x_t      <= 4'd1;
          if (s) begin
            step <= 3'd0;
            x_io <= 1'b1;  x_we <= 1'b1;
            x_a  <= {ovr_bank, 8'h78};  x_dout <= ovr_bank;
          end else begin
            step <= 3'd2;
            x_io <= 1'b0;  x_we <= mem_we;
            x_a  <= mem_addr;  x_dout <= mem_wdata;
          end
        end else if (REFRESH && idle) begin
          x_rfsh <= 1'b1;
          x_a    <= {9'h000, row};
          row    <= row + 7'd1;
        end
      end else begin
        if (!x_io) begin
          // memory: T1, T2 (repeated for /WAIT), T3
          case (x_t)
            4'd1:    x_t <= 4'd2;
            4'd2:    if (x_wait_n) x_t <= 4'd3;
            default: begin
              mem_rdata <= x_rdata;
              if (sw) begin step <= 3'd3;  load(3'd3); end
              else begin x_cyc_on <= 1'b0;  x_t <= 4'd1;  mem_ack <= 1'b1; end
            end
          endcase
        end else begin
          // I/O write: T1, T2, TW (repeated for /WAIT), T3
          case (x_t)
            4'd1:    x_t <= 4'd2;
            4'd2:    x_t <= 4'd3;
            4'd3:    if (x_wait_n) x_t <= 4'd4;
            default: begin
              if (step == 3'd4) begin
                x_cyc_on <= 1'b0;  x_io <= 1'b0;  x_t <= 4'd1;  mem_ack <= 1'b1;
              end else begin
                step <= step + 3'd1;
                load(step + 3'd1);
              end
            end
          endcase
        end
      end
    end
  end

endmodule
