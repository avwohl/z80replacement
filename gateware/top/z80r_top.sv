// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The top level of the module, as far as it exists: the core and the pin
// stage (z80r_bus) on the balls of z80r_mg285.lpf.  The FPGA side of the data
// translator U12 is one bidirectional pin per bit.
//
// DEBUG = 1 adds the debug unit (docs/debugger.md) on the user register ER1
// of the JTAGG primitive.  The TAP pins of the ECP5 are dedicated balls, so
// TCK, TMS, TDI and TDO of JTAGG are not connected here: the tools route them.
//
// OVL_MAP not 0 gives memory mode 1, the overlay (docs/memory.md): OVL_KB of
// block RAM, for the 4 KB pages of OVL_MAP, read-only for the core in OVL_RO.
//
// BOOT = 1 copies a ROM image from the configuration flash into the overlay
// at power-up (z80r_boot.sv): the selector at BOOT_OFS gives the slot, and
// the header of the slot gives the settings (the pages, the echo and the
// ACIA) in place of the parameters.  The block RAM is in the build also with
// OVL_MAP at 0, so a flash image can turn on mode 1.  The flash
// is in SPI mode: D0 is MOSI, D1 is MISO, D2 (/WP) and D3 (/HOLD) are held
// high, and SCK goes out on the CCLK ball through USRMCLK.  With BOOT = 0 the
// flash pins float and /CS is high.
//
// /CORE_RESET (core_rst_n, from the RP2354A) holds the core in reset, as the
// bus /RESET does, but does not drive the bus /RESET.
//
// CTL = 1 (the default) adds the control port at CTL_BASE (z80r_ctl.sv,
// docs/z80_control.md): Z80 code can turn each extra part off and on.
//
// ACIA = 1 (the default) gives the console ACIA at ACIA_BASE (z80r_acia.sv),
// with its link to the RP2354A on uart_rx and uart_tx at 115200 baud, on the
// 25 MHz clock.  ACIA = 0 for a system with a serial board at that address.
//
// MEM2 = 1 gives memory mode 2 (z80r_mem2.sv): the SRAM side of mode 2
// (gateware/sram/z80r_mem2_sram.sv) on clk25, for the 2 MB asynchronous SRAM
// (ISSI IS61WV20488FBLL-10BLI, one chip select; until 10 November 2026 the
// IS62WV20488FBLL-45BLI with CS2 tied to 3.3 V) on the sram_ ports.  With MEM2 = 0 the SRAM stays deselected (CE#, OE#
// and /WE high).  MEM2 and BOOT copy the ROM image of the selected flash slot
// into the ROM of mode 2.

module z80r_top #(
    parameter bit DEBUG = 1'b1,
    parameter logic [15:0] OVL_MAP = 16'h0000,
    parameter logic [15:0] OVL_RO  = 16'h0000,
    parameter int          OVL_KB  = 16,
    parameter bit          BOOT    = 1'b0,
    parameter logic [23:0] BOOT_OFS = 24'h400000,
    parameter bit          ACIA    = 1'b1,
    parameter logic [7:0]  ACIA_BASE = 8'h80,
    parameter bit          CTL     = 1'b1,
    parameter logic [7:0]  CTL_BASE = 8'hEE,
    parameter bit          MEM2    = 1'b0,
    parameter int          MEM2_LINES = 2048
) (
    input  logic        clk,          // bus CLK, through U16
    input  logic        reset_n,
    input  logic        wait_n,
    input  logic        int_n,
    input  logic        nmi_n,
    input  logic        busrq_n,
    output logic [15:0] a,
    inout  wire   [7:0] d,
    output logic        mreq_n,
    output logic        iorq_n,
    output logic        rd_n,
    output logic        wr_n,
    output logic        m1_n,
    output logic        rfsh_n,
    output logic        halt_n,
    output logic        busak_n,
    output logic        adir,         // DIR of U10 and U11: 0 = toward the bus (B to A)
    output logic        aoe_n,        // /OE of U10 and U11
    output logic        ddir,         // DIR of U12: 0 = toward the bus (B to A)
    output logic        doe_n,        // /OE of U12
    output logic        coe_n,        // /OE of U13
    output logic        soe_n,        // /OE of U14
    output logic  [1:0] led,
    input  logic        clk25,        // X1
    input  logic        uart_rx,      // console link, from the isolator
    output logic        uart_tx,      // console link, to the isolator
    input  logic        core_rst_n,   // /CORE_RESET, from the isolator
    inout  wire   [3:0] flash_d,      // the configuration flash, bank 8
    output logic        flash_cs_n,
    // the SRAM (memory mode 2)
    output logic [20:0] sram_a,
    inout  wire   [7:0] sram_d,
    output logic        sram_ce_n,
    output logic        sram_oe_n,
    output logic        sram_we_n
);

  logic [7:0] d_out;
  logic       d_drive;

  // the outputs of JTAGG, and TDO of ER1
  logic jt_tck, jt_tdi, jt_ce1, jt_shift, jt_update, jt_rstn, jt_tdo1;
  generate
    if (DEBUG) begin : g_jtagg
      JTAGG #(.ER1 ("ENABLED"), .ER2 ("ENABLED")) u_jtagg (
          .JTCK (jt_tck), .JTDI (jt_tdi), .JCE1 (jt_ce1), .JCE2 (),
          .JSHIFT (jt_shift), .JUPDATE (jt_update), .JRSTN (jt_rstn),
          .JRTI1 (), .JRTI2 (), .JTDO1 (jt_tdo1), .JTDO2 (1'b0)
      );
    end else begin : g_nojtagg
      assign jt_tck = 1'b0;  assign jt_tdi = 1'b0;  assign jt_ce1 = 1'b0;
      assign jt_shift = 1'b0;  assign jt_update = 1'b0;  assign jt_rstn = 1'b1;
    end
  endgenerate

  logic fl_cs_n, fl_sck, fl_mosi;     // the boot copy (BOOT = 1)

  // memory mode 2: the SRAM side, on clk25
  logic         dclk, drst, m2_req_valid, m2_req_pop, m2_line_t, m2_ready;
  logic  [28:0] m2_req_data;
  logic [127:0] m2_line_data;
  logic         b2_we, b2_full;               // the boot copy into the SRAM
  logic  [19:0] b2_addr;
  logic   [7:0] b2_data;

  z80r_bus #(.DEBUG (DEBUG), .OVL_MAP (OVL_MAP), .OVL_RO (OVL_RO), .OVL_KB (OVL_KB),
             .BOOT (BOOT), .BOOT_OFS (BOOT_OFS),
             .ACIA (ACIA), .ACIA_BASE (ACIA_BASE),
             .CTL (CTL), .CTL_BASE (CTL_BASE),
             .MEM2 (MEM2), .MEM2_LINES (MEM2_LINES)) u_bus (
      .clk     (clk),
      .reset_n (reset_n && core_rst_n),
      .wait_n  (wait_n),
      .int_n   (int_n),
      .nmi_n   (nmi_n),
      .busrq_n (busrq_n),
      .d_in    (d),
      .a       (a),
      .d_out   (d_out),
      .d_drive (d_drive),
      .mreq_n  (mreq_n),
      .iorq_n  (iorq_n),
      .rd_n    (rd_n),
      .wr_n    (wr_n),
      .m1_n    (m1_n),
      .rfsh_n  (rfsh_n),
      .halt_n  (halt_n),
      .busak_n (busak_n),
      .aoe_n   (aoe_n),
      .coe_n   (coe_n),
      .jt_tck  (jt_tck), .jt_tdi (jt_tdi), .jt_ce1 (jt_ce1), .jt_shift (jt_shift),
      .jt_update (jt_update), .jt_rstn (jt_rstn), .jt_tdo1 (jt_tdo1),
      .dbg_stopped (),
      .clk25 (clk25), .uart_rx (uart_rx), .uart_tx (uart_tx),
      .fl_cs_n (fl_cs_n), .fl_sck (fl_sck), .fl_mosi (fl_mosi), .fl_miso (flash_d[1]),
      .boot_ok (),
      .dclk (dclk), .drst (drst), .m2_req_data (m2_req_data), .m2_req_valid (m2_req_valid),
      .m2_req_pop (m2_req_pop), .m2_line_data (m2_line_data), .m2_line_t (m2_line_t),
      .m2_ready (m2_ready),
      .b2_we (b2_we), .b2_addr (b2_addr), .b2_data (b2_data), .b2_full (b2_full)
  );

  generate
    if (MEM2) begin : g_dram
      // The reset of the SRAM side: set after the configuration, released
      // after three clocks of clk25 (synchronous: no async flip-flops)
      logic [2:0] rs = 3'b111;
      always_ff @(posedge clk25) rs <= {rs[1:0], 1'b0};
      assign dclk = clk25;
      assign drst = rs[2];
      z80r_mem2_sram u_side (
          .clk (dclk), .rst (drst),
          .req_data (m2_req_data), .req_valid (m2_req_valid), .req_pop (m2_req_pop),
          .line_data (m2_line_data), .line_t (m2_line_t), .ready (m2_ready), .error (),
          .bclk (clk25), .b_we (b2_we), .b_addr (b2_addr), .b_data (b2_data), .b_full (b2_full),
          .sram_a (sram_a), .sram_d (sram_d), .sram_ce_n (sram_ce_n),
          .sram_oe_n (sram_oe_n), .sram_we_n (sram_we_n), .stall (1'b0)
      );
    end else begin : g_nodram
      assign dclk = 1'b0;  assign drst = 1'b1;
      assign m2_req_pop = 1'b0;  assign m2_line_data = '0;
      assign m2_line_t = 1'b0;  assign m2_ready = 1'b0;  assign b2_full = 1'b0;
      // the SRAM deselected
      assign sram_a = '0;  assign sram_d = 8'hzz;
      assign sram_ce_n = 1'b1;  assign sram_oe_n = 1'b1;  assign sram_we_n = 1'b1;
    end
  endgenerate

  // the configuration flash after the configuration
  generate
    if (BOOT) begin : g_flash
      USRMCLK u_mclk (.USRMCLKI (fl_sck), .USRMCLKTS (fl_cs_n));
      assign flash_d[0] = fl_mosi;
      assign flash_d[1] = 1'bz;
      assign flash_d[2] = 1'b1;
      assign flash_d[3] = 1'b1;
    end else begin : g_noflash
      assign flash_d = 4'bzzzz;
    end
  endgenerate
  assign flash_cs_n = fl_cs_n;

  // The 74LVC4245A: DIR low sends B (the FPGA side) to A (the bus), DIR high
  // sends A to B (TI SCAS375, function table).  U12 drives the bus when DDIR
  // is 0, and then the FPGA drives the B port.
  assign d     = d_drive ? d_out : 8'hzz;
  assign ddir  = !d_drive;
  // The address translators always point toward the bus.  /DOE and /SOE are
  // low after the configuration; the pull-ups hold them high before it.
  assign adir  = 1'b0;
  assign doe_n = 1'b0;
  assign soe_n = 1'b0;
  assign led   = {!halt_n, !reset_n};

endmodule
