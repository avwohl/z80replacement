// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The console UART of the module (docs/usb_power.md, "The console"): a 68B50
// ACIA for the Z80 at ports BASE (control and status) and BASE+1 (data), and
// a serial link at a fixed BAUD, 8N1, to the RP2354A, which gives it to the
// computer as the console port.  The pin stage keeps the cycles of the two
// ports off the bus (z80r_pins.sv, o_hit), as for the overlay.
//
// The Z80 side runs on the bus CLK; the serial side on the 25 MHz clock
// (clk25), so the baud rate does not depend on the bus clock.  One byte at a
// time crosses between them with a toggle and a two-register synchronizer.
//
// Registers, as on the 68B50:
//   status (read BASE):  0 RDRF, 1 TDRE, 2 /DCD (0), 3 /CTS (0), 4 FE (0),
//                        5 OVRN, 6 PE (0), 7 IRQ.  A byte with no stop bit
//                        is dropped, so FE stays 0.
//   control (write BASE): 1:0 = 11 master reset; 6:5 = 01 TX interrupt on;
//                        7 RX interrupt on.  The divide and word bits have no
//                        effect: the link is always BAUD 8N1.
//   data (read BASE+1): the oldest received byte; clears OVRN
//   data (write BASE+1): a byte to send
//
// The ACIA has a 16-byte FIFO in each direction: RDRF means "a byte waits",
// TDRE means "the TX FIFO has room".  A byte that comes while the RX FIFO is
// full is lost, and OVRN is set, as on the 68B50.  The link has no flow
// control.  IRQ (to /INT, for IM 1) is RX on and (RDRF or OVRN), or TX on and
// TDRE.  A bus /RESET clears the FIFOs and the control bits.

module z80r_acia #(
    parameter int         CLK_HZ = 25_000_000,  // clk25
    parameter int         BAUD   = 115_200
) (
    // the Z80 side, on the bus CLK
    input  logic        clk,
    input  logic        rst_n,         // the core's reset (bus /RESET)
    input  logic        en,            // 0: the ports go to the bus
    input  logic  [7:0] base,          // BASE: the ACIA_BASE of the bitstream, or
                                       // the setting of the flash (z80r_boot.sv)
    input  logic        run,           // the pin stage drives the bus
    input  logic  [2:0] cy,            // the cycle on the pins (z80r_pins C_ codes)
    input  logic  [3:0] t,
    input  logic [15:0] a,
    input  logic        x_cyc,         // a cycle of the debug memory port
    input  logic  [7:0] wdata,         // the data of an I/O write
    output logic        hit,           // the cycle is an access to the ACIA
    output logic  [7:0] q,             // the byte of a read
    output logic        irq_n,
    // the serial side
    input  logic        clk25,
    input  logic        rxd,           // from the RP2354A (idle high)
    output logic        txd
);

  localparam logic [2:0] C_IOR = 3'd4, C_IOW = 3'd5;
  localparam int DIV = (CLK_HZ + BAUD / 2) / BAUD;

  // ------------------------------------------------------------- Z80 side
  logic io, rd_end, wr_end;
  assign io     = (cy == C_IOR) || (cy == C_IOW);
  assign hit    = en && run && io && !x_cyc && (a[7:1] == base[7:1]);
  // the end of T3 (I/O T-state 4): a write takes its data, a read its side
  // effect, after the pin stage took the byte at the T3 fall
  assign rd_end = hit && (cy == C_IOR) && (t == 4'd4);
  assign wr_end = hit && (cy == C_IOW) && (t == 4'd4);

  logic [7:0] rxf [0:15];
  logic [7:0] txf [0:15];
  logic [4:0] rx_n, tx_n;              // bytes in each FIFO
  logic [3:0] rx_rd, rx_wr, tx_rd, tx_wr;
  logic       rie = 1'b0, tie = 1'b0, ovrn = 1'b0;

  logic rdrf, tdre, irq;
  assign rdrf  = rx_n != 5'd0;
  assign tdre  = tx_n != 5'd16;
  assign irq   = (rie && (rdrf || ovrn)) || (tie && tdre);
  assign irq_n = !irq;

  assign q = a[0] ? rxf[rx_rd]
                  : {irq, 1'b0, ovrn, 1'b0, 1'b0, 1'b0, tdre, rdrf};

  // the crossing, Z80 side
  logic       rx_t, tx_t, tx_a;              // toggles (in the other domain)
  logic [7:0] rx_byte;                       // from the serial side
  logic [7:0] tx_byte = 8'h00;
  logic       tx_req = 1'b0;
  logic [2:0] rx_s = 3'b000;
  logic [1:0] ack_s = 2'b00;
  always_ff @(posedge clk) begin
    rx_s  <= {rx_s[1:0], rx_t};
    ack_s <= {ack_s[0], tx_a};
  end
  logic rx_new, tx_free;
  assign rx_new  = rx_s[2] != rx_s[1];
  assign tx_free = ack_s[1] == tx_req;       // the serial side took the last byte

  logic pop_rx, push_tx, pop_tx, push_rx;
  assign pop_rx  = rd_end && a[0] && rdrf;
  assign push_tx = wr_end && a[0] && tdre;
  assign pop_tx  = tx_free && (tx_n != 5'd0);
  assign push_rx = rx_new && (rx_n != 5'd16);

  logic mreset;
  assign mreset = wr_end && !a[0] && (wdata[1:0] == 2'b11);
  always_ff @(posedge clk) begin
    if (!rst_n) begin
      rie <= 1'b0;  tie <= 1'b0;
    end else if (wr_end && !a[0]) begin
      rie <= wdata[7];
      tie <= wdata[6:5] == 2'b01;
    end
    if (!rst_n || mreset) begin
      rx_n <= 5'd0;  rx_rd <= 4'd0;  rx_wr <= 4'd0;
      tx_n <= 5'd0;  tx_rd <= 4'd0;  tx_wr <= 4'd0;
      ovrn <= 1'b0;
    end else begin
      // RX FIFO
      if (push_rx) begin rxf[rx_wr] <= rx_byte;  rx_wr <= rx_wr + 4'd1; end
      if (pop_rx)  rx_rd <= rx_rd + 4'd1;
      rx_n <= rx_n + (push_rx ? 5'd1 : 5'd0) - (pop_rx ? 5'd1 : 5'd0);
      if (rx_new && rx_n == 5'd16 && !pop_rx) ovrn <= 1'b1;
      else if (rd_end && a[0]) ovrn <= 1'b0;
      // TX FIFO
      if (push_tx) begin txf[tx_wr] <= wdata;  tx_wr <= tx_wr + 4'd1; end
      if (pop_tx) begin
        tx_byte <= txf[tx_rd];
        tx_req  <= !tx_req;
        tx_rd   <= tx_rd + 4'd1;
      end
      tx_n <= tx_n + (push_tx ? 5'd1 : 5'd0) - (pop_tx ? 5'd1 : 5'd0);
    end
  end

  // ------------------------------------------------------------ serial side
  // transmitter: takes a byte when tx_req changes, acks when it has the byte
  logic [1:0] req_s = 2'b00;
  logic       ta = 1'b0, tbusy = 1'b0;
  logic [9:0] tsh = 10'h3FF;
  logic [3:0] tbits = 4'd0;
  logic [$clog2(DIV+1)-1:0] tcnt = '0;
  always_ff @(posedge clk25) begin
    req_s <= {req_s[0], tx_req};
    if (!tbusy) begin
      if (req_s[1] != ta) begin
        tsh   <= {1'b1, tx_byte, 1'b0};    // stop, data (LSB first), start
        ta    <= req_s[1];
        tbusy <= 1'b1;
        tbits <= 4'd10;
        tcnt  <= '0;
      end
    end else if (tcnt == DIV - 1) begin
      tcnt <= '0;
      tsh  <= {1'b1, tsh[9:1]};
      if (tbits == 4'd1) tbusy <= 1'b0;
      tbits <= tbits - 4'd1;
    end else tcnt <= tcnt + 1'b1;
  end
  assign txd  = tbusy ? tsh[0] : 1'b1;
  assign tx_a = ta;

  // receiver: the middle of each bit, from the falling edge of the start bit
  logic [2:0] rxd_s = 3'b111;
  logic       rbusy = 1'b0, rt = 1'b0;
  logic [7:0] rsh = 8'h00, rbyte = 8'h00;
  logic [3:0] rbits = 4'd0;
  logic [$clog2(DIV+1)-1:0] rcnt = '0;
  always_ff @(posedge clk25) begin
    rxd_s <= {rxd_s[1:0], rxd};
    if (!rbusy) begin
      if (rxd_s[2] && !rxd_s[1]) begin     // start bit
        rbusy <= 1'b1;
        rcnt  <= '0;
        rbits <= 4'd0;
      end
    end else if (rcnt == ((rbits == 4'd0) ? DIV / 2 : DIV) - 1) begin
      rcnt <= '0;
      if (rbits == 4'd0) begin
        if (rxd_s[1]) rbusy <= 1'b0;       // a glitch, not a start bit
        rbits <= 4'd1;
      end else if (rbits <= 4'd8) begin
        rsh   <= {rxd_s[1], rsh[7:1]};
        rbits <= rbits + 4'd1;
      end else begin                       // the stop bit
        rbusy <= 1'b0;
        if (rxd_s[1]) begin rbyte <= rsh;  rt <= !rt; end
      end
    end else rcnt <= rcnt + 1'b1;
  end
  assign rx_byte = rbyte;
  assign rx_t    = rt;

endmodule
