// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The boot copy (docs/memory.md, "The boot copy"): after the configuration,
// read a ROM image and its settings from the configuration flash, and write
// the image into the block RAM of the overlay (memory mode 1, z80r_ovl.sv
// port B), or into the ROM of memory mode 2 in the SRAM (through a FIFO; the
// copy waits for `go`, `ready` of the SRAM side, and stops SCK while `hold`).
// The core stays in reset until `done`.
//
// The flash from OFS on (tools/z80r_romimg.py makes the files):
//
//   OFS                      the selector: "Z80S" and a slot number (1 byte).
//                            With no "Z80S" (an erased sector), slot 0.
//   OFS + 100000h * (n + 1)  slot n, n = 0 to NSLOT-1: a header of 16 bytes,
//                            then BYTES bytes, from address 0 of the block
//                            RAM (mode 1) or of the ROM (mode 2).
//
// The header of a slot:
//
//   0-3   "Z80R"
//   4     1, the version of the header
//   5     the size of the image in 4 KB units: must be BYTES / 4096 (OVL_KB / 4
//         in mode 1, the ROM size / 4 KB in mode 2: 128 for 512 KB)
//   6-7   map, the internal pages (low byte first; mode 1 only)
//   8-9   ro, the read-only pages (mode 1 only)
//   10    flags: bit 0 the opcode echo, bit 1 the console ACIA,
//         bit 2 the control port is hidden from power-up, bit 3 memory mode 2
//         is off at reset, bit 4 memory mode 1 is off at reset, bit 5 Z80 code
//         may not remove the debug unit (z80r_ctl.sv, docs/z80_control.md)
//   11    the I/O address of the ACIA
//   12    the I/O address of the control port; 0: the CTL_BASE of the bitstream
//   13-15 0
//
// With a slot number of NSLOT or more, or a header that is not correct (an
// erased slot, for example), the copy stops after the header: `ok` stays 0,
// the block RAM keeps its start contents, and the module uses the settings of
// the bitstream.  With a correct header, the copy reads all BYTES bytes, and
// then sets `ok`: the module uses the settings of the header from then on.
//
// SPI mode 0 with the READ command (03h), on clk25: SCK is clk25 / 2, 12.5 MHz,
// below the 50 MHz of READ on the usual 128 Mbit parts.  MOSI changes while
// SCK is low; MISO is taken on the clk25 edge that raises SCK, half an SCK
// period after the falling edge on which the flash changes it.  The last bit
// of a read has no SCK rise after it: /CS goes high instead.  Between the
// selector and the slot, /CS is high for 8 clocks (320 ns).

module z80r_boot #(
    parameter logic [23:0] OFS   = 24'h400000,
    parameter int          BYTES = 16384,
    parameter int          NSLOT = 11
) (
    input  logic        clk25,
    input  logic        go,          // start (after the wait): 1 in mode 1
    input  logic        hold,        // stop before the next bit: 0 in mode 1
    output logic        cs_n,
    output logic        sck,
    output logic        mosi,
    input  logic        miso,
    output logic        we,          // a byte of the image
    output logic [19:0] waddr,
    output logic  [7:0] wdata,
    output logic        done,
    output logic        ok,          // the image and its settings are valid
    output logic [15:0] map,         // the settings of the header (with ok)
    output logic [15:0] ro,
    output logic  [7:0] flags,
    output logic  [7:0] base,
    output logic  [7:0] ctl          // header byte 12: the control port address, or 0
);

  localparam logic [31:0] SEL_MAGIC = 32'h5A383053;   // "Z80S", first byte first
  localparam logic [23:0] STRIDE    = 24'h100000;
  localparam logic  [7:0] K4        = 8'(BYTES / 4096);
  localparam int AW = (BYTES > 1) ? $clog2(BYTES) : 1;

  typedef enum logic [2:0] {S_WAIT, S_CMD, S_SEL, S_GAP, S_HDR, S_DATA, S_END} state_t;
  state_t     st = S_WAIT, nxt = S_SEL;
  logic [9:0] wait_n = '0;          // about 40 us after the configuration
  logic       ph = 1'b0;            // 0: SCK low, 1: SCK high
  logic [31:0] osh = 32'h0;         // the bits to send, MSB first
  logic [5:0] obits = '0;
  logic [7:0] ish = 8'h0;
  logic [2:0] ibits = '0;
  logic [39:0] sel = 40'h0;         // the selector: "Z80S" and the slot number
  logic [3:0] nb = '0;              // bytes of the selector or of the header
  logic [2:0] gap = '0;
  logic [7:0] hdr [0:12];
  logic [AW:0] n = '0;              // bytes written

  logic cs_r = 1'b1, we_r = 1'b0, done_r = 1'b0, ok_r = 1'b0;
  logic [19:0] wa = 20'h0;
  logic [7:0]  wd = 8'h0;

  // the byte that the current SCK rise completes
  logic [7:0] b;
  assign b = {ish[6:0], miso};

  // the slot that the selector gives, and its flash address
  logic [7:0]  slot;
  logic [23:0] slot_at;
  assign slot    = (sel[39:8] == SEL_MAGIC) ? sel[7:0] : 8'd0;
  assign slot_at = OFS + STRIDE * (24'(slot) + 24'd1);

  // the header so far (bytes 0 to 12 are in hdr when byte 15 arrives)
  logic hdr_ok;
  assign hdr_ok = hdr[0] == 8'h5A && hdr[1] == 8'h38 && hdr[2] == 8'h30 &&
                  hdr[3] == 8'h52 && hdr[4] == 8'h01 && hdr[5] == K4;

  // the last bit of a read: the end of the selector, of a header that is not
  // correct, or of the image
  logic rd_end;
  assign rd_end = !ph && ibits == 3'd7 &&
                  ((st == S_SEL && nb == 4'd4) ||
                   (st == S_HDR && nb == 4'd15 && !hdr_ok) ||
                   (st == S_DATA && n == BYTES - 1));

  always_ff @(posedge clk25) begin
    we_r <= 1'b0;
    case (st)
      S_WAIT: begin
        if (!(&wait_n)) wait_n <= wait_n + 1'b1;
        if (&wait_n && go) begin
          cs_r  <= 1'b0;
          osh   <= {8'h03, OFS};
          obits <= 6'd32;
          ph    <= 1'b0;
          nxt   <= S_SEL;
          st    <= S_CMD;
        end
      end
      S_CMD: begin                    // 03h and the address
        ph <= !ph;
        if (ph) begin                 // SCK falls: the next bit
          osh   <= {osh[30:0], 1'b0};
          obits <= obits - 1'b1;
          if (obits == 6'd1) begin st <= nxt; ibits <= '0; nb <= '0; end
        end
      end
      S_SEL, S_HDR, S_DATA: if (ph || !hold) begin
        // with SCK low and hold, nothing moves: the flash keeps its bit
        ph <= !ph && !rd_end;         // one write of ph: no SCK rise at the end
        if (!ph) begin                // SCK rises: take MISO
          ish   <= b;
          ibits <= ibits + 1'b1;
          if (ibits == 3'd7) begin
            nb <= nb + 1'b1;
            if (st == S_SEL) begin
              sel <= {sel[31:0], b};
              if (nb == 4'd4) begin   // the fifth byte: end the read
                cs_r <= 1'b1;
                gap  <= '0;
                st   <= S_GAP;
              end
            end else if (st == S_HDR) begin
              if (nb < 4'd13) hdr[nb] <= b;
              if (nb == 4'd15) begin
                if (hdr_ok) begin n <= '0; st <= S_DATA; end
                else st <= S_END;
              end
            end else begin
              we_r <= 1'b1;
              wa   <= 20'(n[AW-1:0]);
              wd   <= b;
              n    <= n + 1'b1;
              if (n == BYTES - 1) begin ok_r <= 1'b1; st <= S_END; end
            end
          end
        end
      end
      S_GAP: begin                    // /CS high, then the READ of the slot
        ph  <= 1'b0;
        gap <= gap + 1'b1;
        if (&gap) begin
          if (slot >= 8'(NSLOT)) st <= S_END;
          else begin
            cs_r  <= 1'b0;
            osh   <= {8'h03, slot_at};
            obits <= 6'd32;
            nxt   <= S_HDR;
            st    <= S_CMD;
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
  // ph is high only in S_CMD, S_SEL, S_HDR and S_DATA: the end of a read
  // (rd_end) holds it low.  Thus SCK is the register itself, with no glitch.
  assign sck   = ph;
  assign mosi  = osh[31];
  assign we    = we_r;
  assign waddr = wa;
  assign wdata = wd;
  assign done  = done_r;
  assign ok    = ok_r;
  assign map   = {hdr[7], hdr[6]};
  assign ro    = {hdr[9], hdr[8]};
  assign flags = hdr[10];
  assign base  = hdr[11];
  assign ctl   = hdr[12];

endmodule
