// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The top level of the module, as far as it exists: the core and the pin
// stage (z80r_bus) on the balls of z80r_mg285.lpf.  The FPGA side of the data
// translator U12 is one bidirectional pin per bit.  The DDR3L controller comes
// later; its balls are in the LPF already, so nextpnr reports them as
// unmatched constraints.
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
// ACIA = 1 (the default) gives the console ACIA at ACIA_BASE (z80r_acia.sv),
// with its link to the RP2354A on uart_rx and uart_tx at 115200 baud, on the
// 25 MHz clock.  ACIA = 0 for a system with a serial board at that address.
//
// MEM2 = 1 gives memory mode 2 (z80r_mem2.sv): the LiteDRAM core
// (gateware/ddr, litedram_core.v, with its own PLL from clk25) on the ddr_
// ports, and the DRAM side of mode 2 (z80r_mem2_dram.sv) on its system clock.
// INIT_PROG is the program of the init sequencer (make_init.py).  With
// MEM2 = 0 the DDR3L part stays in reset with CKE low.  MEM2 and BOOT copy the
// ROM image of the selected flash slot into the ROM of mode 2.

module z80r_top #(
    parameter bit DEBUG = 1'b1,
    parameter logic [15:0] OVL_MAP = 16'h0000,
    parameter logic [15:0] OVL_RO  = 16'h0000,
    parameter int          OVL_KB  = 16,
    parameter bit          BOOT    = 1'b0,
    parameter logic [23:0] BOOT_OFS = 24'h400000,
    parameter bit          ACIA    = 1'b1,
    parameter logic [7:0]  ACIA_BASE = 8'h80,
    parameter bit          MEM2    = 1'b0,
    parameter int          MEM2_LINES = 2048,
    parameter              INIT_PROG = "../ddr/build/init_hw.memh"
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
    // the DDR3L part (memory mode 2), banks 3 and 6
    output logic [13:0] ddr_a,
    output logic  [2:0] ddr_ba,
    output logic        ddr_ras_n,
    output logic        ddr_cas_n,
    output logic        ddr_we_n,
    output logic        ddr_cs_n,
    output logic        ddr_cke,
    output logic        ddr_odt,
    output logic        ddr_reset_n,
    output logic        ddr_clk_p,
    output logic  [1:0] ddr_dm,
    inout  wire  [15:0] ddr_dq,
    inout  wire   [1:0] ddr_dqs_p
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

  // memory mode 2: the DRAM side, on the system clock of the LiteDRAM core
  logic         dclk, drst, m2_req_valid, m2_req_pop, m2_line_t, m2_ready;
  logic  [28:0] m2_req_data;
  logic [127:0] m2_line_data;
  logic         b2_we, b2_full;               // the boot copy into the DRAM
  logic  [19:0] b2_addr;
  logic   [7:0] b2_data;

  z80r_bus #(.DEBUG (DEBUG), .OVL_MAP (OVL_MAP), .OVL_RO (OVL_RO), .OVL_KB (OVL_KB),
             .BOOT (BOOT), .BOOT_OFS (BOOT_OFS),
             .ACIA (ACIA), .ACIA_BASE (ACIA_BASE),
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
      logic         wb_cyc, wb_stb, wb_we, wb_ack, wb_err;
      logic  [29:0] wb_adr;
      logic  [31:0] wb_dw, wb_dr;
      logic         cvalid, cwe, cready, wvalid, wready, rvalid, init_done, init_error, locked;
      logic  [23:0] caddr;
      logic [127:0] wdat, rdat;
      logic  [15:0] wwe;
      litedram_core u_dram (
          .clk (clk25), .rst (1'b0),
          .ddram_a (ddr_a), .ddram_ba (ddr_ba), .ddram_cas_n (ddr_cas_n),
          .ddram_cke (ddr_cke), .ddram_clk_n (1'b0), .ddram_clk_p (ddr_clk_p),
          .ddram_cs_n (ddr_cs_n), .ddram_dm (ddr_dm), .ddram_dq (ddr_dq),
          .ddram_dqs_n (2'b00), .ddram_dqs_p (ddr_dqs_p), .ddram_odt (ddr_odt),
          .ddram_ras_n (ddr_ras_n), .ddram_reset_n (ddr_reset_n), .ddram_we_n (ddr_we_n),
          .init_done (init_done), .init_error (init_error), .pll_locked (locked),
          .user_clk (dclk), .user_rst (drst),
          .user_port_z80_cmd_addr (caddr), .user_port_z80_cmd_ready (cready),
          .user_port_z80_cmd_valid (cvalid), .user_port_z80_cmd_we (cwe),
          .user_port_z80_rdata_data (rdat), .user_port_z80_rdata_ready (1'b1),
          .user_port_z80_rdata_valid (rvalid),
          .user_port_z80_wdata_data (wdat), .user_port_z80_wdata_ready (wready),
          .user_port_z80_wdata_valid (wvalid), .user_port_z80_wdata_we (wwe),
          .wb_ctrl_ack (wb_ack), .wb_ctrl_adr (wb_adr), .wb_ctrl_bte (2'b00),
          .wb_ctrl_cti (3'b000), .wb_ctrl_cyc (wb_cyc), .wb_ctrl_dat_r (wb_dr),
          .wb_ctrl_dat_w (wb_dw), .wb_ctrl_err (wb_err), .wb_ctrl_sel (4'hF),
          .wb_ctrl_stb (wb_stb), .wb_ctrl_we (wb_we)
      );
      z80r_mem2_dram #(.PROG (INIT_PROG), .NSTEPS (64)) u_side (
          .clk (dclk), .rst (drst),
          .req_data (m2_req_data), .req_valid (m2_req_valid), .req_pop (m2_req_pop),
          .line_data (m2_line_data), .line_t (m2_line_t), .ready (m2_ready), .error (),
          .bclk (clk25), .b_we (b2_we), .b_addr (b2_addr), .b_data (b2_data), .b_full (b2_full),
          .wb_cyc (wb_cyc), .wb_stb (wb_stb), .wb_we (wb_we), .wb_adr (wb_adr),
          .wb_dat_w (wb_dw), .wb_ack (wb_ack), .wb_dat_r (wb_dr),
          .cmd_valid (cvalid), .cmd_we (cwe), .cmd_addr (caddr), .cmd_ready (cready),
          .wdata_valid (wvalid), .wdata (wdat), .wdata_we (wwe), .wdata_ready (wready),
          .rdata_valid (rvalid), .rdata (rdat), .lvl_result ()
      );
    end else begin : g_nodram
      assign dclk = 1'b0;  assign drst = 1'b1;
      assign m2_req_pop = 1'b0;  assign m2_line_data = '0;
      assign m2_line_t = 1'b0;  assign m2_ready = 1'b0;  assign b2_full = 1'b0;
      // the DDR3L part in reset, CKE low
      assign ddr_a = '0;  assign ddr_ba = '0;
      assign ddr_ras_n = 1'b1;  assign ddr_cas_n = 1'b1;  assign ddr_we_n = 1'b1;
      assign ddr_cs_n = 1'b1;  assign ddr_cke = 1'b0;  assign ddr_odt = 1'b0;
      assign ddr_reset_n = 1'b0;  assign ddr_clk_p = 1'b0;  assign ddr_dm = '0;
      assign ddr_dq = 16'hzzzz;  assign ddr_dqs_p = 2'bzz;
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
