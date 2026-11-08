// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The boot copy of memory mode 1 (docs/memory.md, "The boot copy"): after the
// configuration, read a ROM image from the configuration flash and write it
// into the block RAM of the overlay (z80r_ovl.sv, port B).  The core stays in
// reset until `done`.
//
// The image at flash address OFS: the 4 bytes "Z80R", then BYTES bytes, the
// block RAM from address 0 (tools/z80r_romimg.py makes the file).  With no
// "Z80R" at OFS (an erased flash, for example), the copy stops after the 4
// bytes, `ok` stays 0, and the block RAM keeps its start contents.
//
// SPI mode 0 with the READ command (03h), on clk25: SCK is clk25 / 2, 12.5 MHz,
// below the 50 MHz of READ on the usual 128 Mbit parts.  MOSI changes while
// SCK is low; MISO is taken on the clk25 edge that raises SCK, half an SCK
// period after the falling edge on which the flash changes it.

module z80r_boot #(
    parameter logic [23:0] OFS   = 24'h400000,
    parameter int          BYTES = 16384
) (
    input  logic        clk25,
    output logic        cs_n,
    output logic        sck,
    output logic        mosi,
    input  logic        miso,
    output logic        we,          // a byte for the block RAM
    output logic [15:0] waddr,
    output logic  [7:0] wdata,
    output logic        done,
    output logic        ok
);

  localparam logic [31:0] MAGIC = 32'h5A383052;   // "Z80R", first byte first
  localparam int AW = (BYTES > 1) ? $clog2(BYTES) : 1;

  typedef enum logic [2:0] {S_WAIT, S_CMD, S_MAGIC, S_DATA, S_END} state_t;
  state_t     st = S_WAIT;
  logic [9:0] wait_n = '0;          // about 40 us after the configuration
  logic       ph = 1'b0;            // 0: SCK low, 1: SCK high
  logic [31:0] osh = 32'h0;         // the bits to send, MSB first
  logic [5:0] obits = '0;
  logic [7:0] ish = 8'h0;
  logic [2:0] ibits = '0;
  logic [31:0] mag = 32'h0;
  logic [2:0] mbytes = '0;
  logic [AW:0] n = '0;              // bytes written

  logic cs_r = 1'b1, we_r = 1'b0, done_r = 1'b0, ok_r = 1'b0;
  logic [15:0] wa = 16'h0;
  logic [7:0]  wd = 8'h0;

  always_ff @(posedge clk25) begin
    we_r <= 1'b0;
    case (st)
      S_WAIT: begin
        wait_n <= wait_n + 1'b1;
        if (&wait_n) begin
          cs_r  <= 1'b0;
          osh   <= {8'h03, OFS};
          obits <= 6'd32;
          ph    <= 1'b0;
          st    <= S_CMD;
        end
      end
      S_CMD: begin                    // 03h and the address
        ph <= !ph;
        if (ph) begin                 // SCK falls: the next bit
          osh   <= {osh[30:0], 1'b0};
          obits <= obits - 1'b1;
          if (obits == 6'd1) begin st <= S_MAGIC; ibits <= '0; mbytes <= '0; end
        end
      end
      S_MAGIC, S_DATA: begin
        ph <= !ph;
        if (!ph) begin                // SCK rises: take MISO
          ish   <= {ish[6:0], miso};
          ibits <= ibits + 1'b1;
          if (ibits == 3'd7) begin
            if (st == S_MAGIC) begin
              mag    <= {mag[23:0], ish[6:0], miso};
              mbytes <= mbytes + 1'b1;
              if (mbytes == 3'd3) begin
                if ({mag[23:0], ish[6:0], miso} == MAGIC) st <= S_DATA;
                else st <= S_END;
              end
            end else begin
              we_r <= 1'b1;
              wa   <= n[15:0];
              wd   <= {ish[6:0], miso};
              n    <= n + 1'b1;
              if (n == BYTES - 1) begin ok_r <= 1'b1; st <= S_END; end
            end
          end
        end
      end
      S_END: begin
        cs_r   <= 1'b1;
        ph     <= 1'b0;
        done_r <= 1'b1;
      end
      default: st <= S_END;
    endcase
  end

  assign cs_n  = cs_r;
  assign sck   = ph && (st == S_CMD || st == S_MAGIC || st == S_DATA);
  assign mosi  = osh[31];
  assign we    = we_r;
  assign waddr = wa;
  assign wdata = wd;
  assign done  = done_r;
  assign ok    = ok_r;

endmodule
