// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The memory side of memory mode 2 (gateware/bus/z80r_mem2.sv) for the 2 MB
// asynchronous SRAM (ISSI IS61WV20488FBLL-10BLI: 2M x 8, 10 ns; designed for
// the IS62WV20488FBLL-45BLI, 45 ns, the part until 10 November 2026).  It runs on
// the 25 MHz clock (40 ns) and takes the entries of the FIFO from the bus
// side, one at a time:
//
//   {1, addr, data}  write one byte
//   {0, addr, -}     read the 16 bytes of the line addr[19:4]; they go to
//                    line_data, and line_t toggles one clock later
//
// The boot copy (z80r_boot.sv, on bclk) writes the ROM image through a second
// FIFO (the b_ ports); its bytes go before the entries of the bus side.
// Both wait for `ready`, which goes high READY_DLY clocks after the reset.
//
// All pins come from registers.  CE# is low for a whole access.
//
// Read: the address goes out on an edge together with CE# and OE# low; the
// data is sampled RD_CYC edges later (tAA is 45 ns on the IS62 and 10 ns on
// the IS61, so RD_CYC = 2 gives 80
// ns).  A line read changes only A3-A0 and samples each byte on the edge that
// launches the next address.  The bytes shift into `acc`; `line_data` takes
// `acc` in one clock, and the clock after that line_t toggles.
//
// Write: the address, the data and CE# go out on edge E0, with the data pins
// driven.  /WE falls on E1 and rises on E(WR_CYC-1), so it is low for
// WR_CYC-2 clocks (WR_CYC = 4 gives 80 ns; tPWE is 35 ns).  On the next edge
// CE# rises and the data pins go to high impedance; the address stays until
// the next access, so it holds past the rise of /WE for a whole clock.
// WR_CYC is at least 3.
//
// The data pins never drive while OE# is low: a read turns OE# off at its last
// sample, a write turns the data pins on at least three clocks later; a write
// turns the data pins off and one clock after that a read turns OE# on.
//
// `stall` (test only) stops the start of the next access.

module z80r_mem2_sram #(
    parameter int RD_CYC    = 2,
    parameter int WR_CYC    = 4,
    parameter int READY_DLY = 4
) (
    input  logic         clk,
    input  logic         rst,           // synchronous
    // the FIFO from the bus side
    input  logic  [28:0] req_data,
    input  logic         req_valid,
    output logic         req_pop,
    output logic [127:0] line_data,
    output logic         line_t,
    output logic         ready,
    output logic         error,
    // the boot copy, on bclk (clk25)
    input  logic         bclk,
    input  logic         b_we,
    input  logic  [19:0] b_addr,
    input  logic   [7:0] b_data,
    output logic         b_full,
    // the SRAM
    output logic  [20:0] sram_a,
    inout  wire    [7:0] sram_d,
    output logic         sram_ce_n,
    output logic         sram_oe_n,
    output logic         sram_we_n,
    input  logic         stall
);

  // ---------------------------------------------------------------- ready
  logic [15:0] rc = '0;
  logic        rdy = 1'b0;
  always_ff @(posedge clk) begin
    if (rst) begin
      rc <= '0;  rdy <= 1'b0;
    end else begin
      if (rc != 16'(READY_DLY)) rc <= rc + 1'b1;
      rdy <= (rc == 16'(READY_DLY));
    end
  end
  assign ready = rdy;
  assign error = 1'b0;

  // ---------------------------------------------------------------- the FIFOs
  logic [27:0] b_entry;
  logic        b_valid, b_pop;
  z80r_afifo #(.W (28), .DEPTH (16)) u_bfifo (
      .wclk (bclk), .wrst (1'b0), .wpush (b_we), .wdata ({b_addr, b_data}), .wfull (b_full),
      .rclk (clk), .rrst (rst), .rpop (b_pop), .rdata (b_entry), .rvalid (b_valid)
  );

  typedef enum logic [2:0] {S_IDLE, S_RD, S_COPY, S_TOG, S_WR, S_WEND} st_t;
  st_t          st = S_IDLE;
  logic         go;
  logic         d_oe = 1'b0;
  logic   [7:0] d_o  = '0;
  logic  [15:0] ph = '0;                // clocks into the byte of a read
  logic   [3:0] bi = '0;                // byte of a read
  logic  [15:0] wc = '0;
  logic [127:0] acc = '0, ld = '0;
  logic         lt = 1'b0;
  logic         ce_n = 1'b1, oe_n = 1'b1, we_n = 1'b1;
  logic  [19:0] ad = '0;

  assign go       = (st == S_IDLE) && rdy && !stall;
  assign b_pop    = go && b_valid;
  assign req_pop  = go && !b_valid && req_valid;

  always_ff @(posedge clk) begin
    if (rst) begin
      st <= S_IDLE;  ce_n <= 1'b1;  oe_n <= 1'b1;  we_n <= 1'b1;  d_oe <= 1'b0;
    end else case (st)
      S_IDLE: begin
        if (b_pop) begin                // a write of the boot copy
          ad <= b_entry[27:8];  d_o <= b_entry[7:0];
          d_oe <= 1'b1;  ce_n <= 1'b0;  wc <= 16'd1;  st <= S_WR;
        end else if (req_pop) begin
          if (req_data[28]) begin       // a write
            ad <= req_data[27:8];  d_o <= req_data[7:0];
            d_oe <= 1'b1;  ce_n <= 1'b0;  wc <= 16'd1;  st <= S_WR;
          end else begin                // a line read
            ad <= {req_data[27:12], 4'h0};
            ce_n <= 1'b0;  oe_n <= 1'b0;  ph <= '0;  bi <= '0;  st <= S_RD;
          end
        end
      end
      S_RD: begin
        if (ph == 16'(RD_CYC - 1)) begin
          acc <= {sram_d, acc[127:8]};  // byte bi; byte 0 ends at bits 7:0
          ph  <= '0;
          if (bi == 4'd15) begin
            ce_n <= 1'b1;  oe_n <= 1'b1;  st <= S_COPY;
          end else begin
            bi <= bi + 1'b1;  ad[3:0] <= bi + 1'b1;
          end
        end else ph <= ph + 1'b1;
      end
      S_COPY: begin ld <= acc;  st <= S_TOG; end
      S_TOG:  begin lt <= !lt;  st <= S_IDLE; end
      S_WR: begin
        wc <= wc + 1'b1;
        if (wc == 16'd1) we_n <= 1'b0;
        if (wc == 16'(WR_CYC - 1)) begin we_n <= 1'b1;  st <= S_WEND; end
      end
      S_WEND: begin
        ce_n <= 1'b1;  d_oe <= 1'b0;  st <= S_IDLE;
      end
      default: st <= S_IDLE;
    endcase
  end

  assign line_data = ld;
  assign line_t    = lt;
  assign sram_a    = {1'b0, ad};        // A20 is 0: the physical address has 20 bits
  assign sram_d    = d_oe ? d_o : 8'hzz;
  assign sram_ce_n = ce_n;
  assign sram_oe_n = oe_n;
  assign sram_we_n = we_n;

endmodule
