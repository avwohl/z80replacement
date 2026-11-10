// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The z80fpga core and the pin stage: a Z80 at the FPGA side of the level
// translators, with no memory of its own yet.  The core runs on the bus CLK,
// one T-state per rising edge, with no PLL (docs/bus_interface.md).
//
// DEBUG = 1 adds z80fpga's debug unit on the ECP5 user register ER1
// (docs/debugger.md): the jt_ ports are the outputs of the JTAGG primitive.
// The unit runs on the bus CLK and takes the power-up reset of the FPGA, not
// the bus /RESET, so its breakpoints stay through a reset of the Z80 system.
//
// A stop on the bus.  The unit stops the core in T1 of an opcode fetch, after
// the bus has seen that T1.  On the edge that would end T1, `idle` rises: the
// pin stage makes the bus idle, and the fetch is abandoned, as a fetch that
// ends early.  On a resume, the edge that clears `idle` holds the core for one
// more edge, so the bus sees a whole T1 again before the core goes on to T2.
// The unit sees that edge as a clock enable that is low (`clk_en` of the unit
// is !idle), so its `skip` flag stays set until the core really moves.
//
// At a stop (docs/debugger.md, item 3):
//   - DBG_REFRESH = 1: the memory port runs refresh cycles, one each 4
//     T-states, for a Z80 system with DRAM (z80r_dbg_mem.sv).
//   - DBG_BUSRQ = 1: a low /BUSREQ gets the bus, with /BUSACK, as from a
//     running core: the bus floats on the rising edge that lowers /BUSACK.
//     When /BUSREQ goes high, the next T-state is the last of the hold,
//     /BUSACK goes high at its fall, and the bus comes back on the next rise.
// A resume waits for the end of a refresh and of a hold: idle stays high, so
// the core and the unit stay frozen until then.
//
// OVL_MAP not 0 gives memory mode 1, the overlay (docs/memory.md,
// z80r_ovl.sv): those 4 KB pages come from block RAM, for the core and for the
// memory port of the debug unit, and the bus does not see their cycles.
//
// BOOT = 1 adds the boot copy (z80r_boot.sv), and the block RAM of the
// overlay even with OVL_MAP at 0: after the configuration, the module reads a
// ROM image and its settings from the configuration flash, on clk25, and
// holds the core in reset until the copy ends.  A correct image replaces
// OVL_MAP, OVL_RO and OVL_ECHO, and the enable and the address of the ACIA.
// These settings change only before the core starts, so the bus clock uses
// them with no synchronizer.  With no correct image, the module uses the
// parameters.
//
// MEM2 = 1 gives memory mode 2 (z80r_mem2.sv): every memory cycle goes to the
// banked ROM and RAM in the SRAM, through a cache in block RAM, and the
// bank ports 78h and 7Ch are internal.  The SRAM side (dclk and the m2_ ports)
// is gateware/sram/z80r_mem2_sram.sv, outside this module.  The core stays in
// reset until m2_ready (the SRAM side is ready).  MEM2 takes the place of the
// overlay.  With BOOT = 1 the boot copy writes the ROM image (MEM2_ROM_KB)
// into the ROM of mode 2, through the b2_ ports and a FIFO of the SRAM side,
// after `ready`; the header of the image gives the echo and the ACIA.
//
// ACIA = 1 adds the console UART (z80r_acia.sv): a 68B50 at ports ACIA_BASE
// and ACIA_BASE+1, whose cycles the bus does not see either, and a serial
// link on clk25 to the RP2354A.  Its interrupt goes to the core with /INT.
// ACIA = 0 (a system with its own serial board at that address) leaves the
// ports to the bus.

module z80r_bus #(
    parameter bit DEBUG = 1'b0,
    parameter int DBG_TIMEOUT_CLKS = 20_000,   // 10 ms at 2 MHz, 1 ms at 20 MHz
    parameter int DBG_BP_N = 4,
    // 1: `monitor bank XX` works on the bus, through I/O writes to the RomWBW
    // SBC bank ports 78h and 7Ch (z80r_dbg_mem.sv).  0 for a Z80 system with
    // another bank scheme: the view then has no effect on the bus.
    parameter bit DBG_BUS_BANK = 1'b1,
    // 1: refresh cycles while the unit holds the core (DRAM in the system)
    parameter bit DBG_REFRESH = 1'b1,
    // 1: a bus hold (/BUSREQ, /BUSACK) while the unit holds the core
    parameter bit DBG_BUSRQ = 1'b1,
    // memory mode 1 (z80r_ovl.sv): the internal pages, the read-only pages,
    // the block RAM in KB, its contents, and the opcode echo (z80r_pins.sv)
    parameter logic [15:0] OVL_MAP  = 16'h0000,
    parameter logic [15:0] OVL_RO   = 16'h0000,
    parameter int          OVL_KB   = 16,
    parameter              OVL_INIT = "",
    parameter bit          OVL_ECHO = 1'b1,
    parameter bit          BOOT     = 1'b0,
    parameter logic [23:0] BOOT_OFS = 24'h400000,
    // the console ACIA (z80r_acia.sv)
    parameter bit          ACIA      = 1'b0,
    parameter logic [7:0]  ACIA_BASE = 8'h80,
    // the control port (z80r_ctl.sv, docs/z80_control.md): 0 keeps the
    // enables as they are, 1 adds the port at CTL_BASE
    parameter bit          CTL       = 1'b0,
    parameter logic [7:0]  CTL_BASE  = 8'hEE,
    // memory mode 2 (z80r_mem2.sv)
    parameter bit          MEM2       = 1'b0,
    parameter int          MEM2_LINES = 2048,
    parameter int          MEM2_ROM_KB = 512   // the image of the boot copy in mode 2
) (
    input  logic        clk,
    input  logic        reset_n,
    input  logic        wait_n,
    input  logic        int_n,
    input  logic        nmi_n,
    input  logic        busrq_n,
    input  logic  [7:0] d_in,
    output logic [15:0] a,
    output logic  [7:0] d_out,
    output logic        d_drive,
    output logic        mreq_n,
    output logic        iorq_n,
    output logic        rd_n,
    output logic        wr_n,
    output logic        m1_n,
    output logic        rfsh_n,
    output logic        halt_n,
    output logic        busak_n,
    output logic        aoe_n,
    output logic        coe_n,
    // the debug unit (DEBUG = 1): the outputs of JTAGG, and the stop state
    input  logic        jt_tck,
    input  logic        jt_tdi,
    input  logic        jt_ce1,
    input  logic        jt_shift,
    input  logic        jt_update,
    input  logic        jt_rstn,
    output logic        jt_tdo1,
    output logic        dbg_stopped,
    // the console link (ACIA = 1): the 25 MHz clock, and the two lines to the
    // isolator
    input  logic        clk25,
    input  logic        uart_rx,
    output logic        uart_tx,
    // the configuration flash (BOOT = 1); SCK goes to USRMCLK in the top level
    output logic        fl_cs_n,
    output logic        fl_sck,
    output logic        fl_mosi,
    input  logic        fl_miso,
    output logic        boot_ok,      // the copy found an image (clk25 domain)
    // memory mode 2 (MEM2 = 1): the SRAM side, on dclk
    input  logic        dclk,
    input  logic        drst,
    output logic [28:0] m2_req_data,
    output logic        m2_req_valid,
    input  logic        m2_req_pop,
    input  logic [127:0] m2_line_data,
    input  logic        m2_line_t,
    input  logic        m2_ready,     // the SRAM side is ready (dclk domain)
    // the boot copy in mode 2 (MEM2 = 1, BOOT = 1): the ROM image bytes, on
    // clk25, into a FIFO of the SRAM side; b2_full stops the copy
    output logic        b2_we,
    output logic [19:0] b2_addr,
    output logic  [7:0] b2_data,
    input  logic        b2_full
);

  logic        c_rst_n, c_wait_n, c_int_n, c_nmi_n, c_busrq_n;
  logic  [7:0] c_din, c_din_late, c_dout;
  logic [15:0] c_a;
  logic        c_halt_n, c_float, c_resume;
  logic  [3:0] c_t;
  logic  [2:0] c_cyc;

  // the debug hooks of the core, and the debug signals of the pin stage
  logic        core_en, idle;
  logic        d_at_boundary, d_wr_en, d_reg_hi, d_wr_hi;
  logic [15:0] d_pc;
  logic  [7:0] d_reg_rdata, d_wr_data;
  logic  [4:0] d_reg_sel, d_wr_sel;
  logic        x_cyc_on, x_we, x_io, x_rfsh, x_wait_n;
  logic        h_float, h_resume;          // a bus hold at a stop
  logic  [3:0] x_t;
  logic [15:0] x_a;
  logic  [7:0] x_dout, x_rdata;
  logic  [2:0] b_cy;                       // the cycle on the pins, for the overlay
  logic  [3:0] b_t;
  logic        b_run, o_hit;
  logic  [7:0] o_q;
  logic        v_hit, u_hit, u_irq_n;            // the overlay, the ACIA
  logic        boot_go;                          // the boot copy has ended
  logic        b_we;                             // the writes of the boot copy
  logic [19:0] b_waddr;
  logic  [7:0] b_wdata;
  logic  [7:0] v_q, u_q;
  // the settings: the parameters, or the header of the flash image
  logic        s_ok;
  logic [15:0] s_map, s_ro, f_map, f_ro;
  logic  [7:0] s_flags, s_base, f_flags, f_base, f_ctl;
  assign s_map   = s_ok ? f_map   : OVL_MAP;
  assign s_ro    = s_ok ? f_ro    : OVL_RO;
  assign s_flags = s_ok ? f_flags : {6'd0, ACIA, OVL_ECHO};
  assign s_base  = s_ok ? f_base  : ACIA_BASE;
  // the control port: the address of the flash header (0: the parameter), the
  // enables of the parts, and the hit of the port itself
  logic  [7:0] s_ctl;
  logic        ctl_hit, ctl_ovl, ctl_m2, ctl_acia, ctl_dbg;
  logic  [7:0] ctl_q;
  assign s_ctl   = (s_ok && f_ctl != 8'h00) ? f_ctl : CTL_BASE;
  logic        m_hit, m_wait_n, m2_go;       // memory mode 2
  logic  [7:0] m_q;
  assign o_hit = ctl_hit || v_hit || u_hit || m_hit;
  assign o_q   = ctl_hit ? ctl_q : u_hit ? u_q : m_hit ? m_q : v_q;

  // The control port (CTL = 1): present and the state after a reset, in the
  // order OVL, M2, ACIA, DBG.  The settings are valid when the core starts
  // (boot_go holds the reset), so no synchronizer.  The ACIA needs the flag of
  // the header (s_flags[1]) to be there at all.
  localparam bit OVL_IN = (OVL_MAP != 16'h0000 || BOOT) && !MEM2;
  generate
    if (CTL) begin : g_ctl
      logic [3:0] present;
      assign present = {DEBUG, ACIA && s_flags[1], MEM2, OVL_IN};
      z80r_ctl u_ctl (
          .clk (clk), .rst_n (c_rst_n), .run (b_run), .cy (b_cy), .t (b_t), .a (a[7:0]),
          .x_cyc (x_cyc_on), .wdata (c_dout), .present (present),
          .init_en ({DEBUG, ACIA && s_flags[1], MEM2 && !s_flags[3], OVL_IN && !s_flags[4]}),
          .init_gone (s_flags[2]), .init_base (s_ctl), .dbg_lock (s_flags[5]),
          .hit (ctl_hit), .q (ctl_q), .en ({ctl_dbg, ctl_acia, ctl_m2, ctl_ovl})
      );
    end else begin : g_no_ctl
      assign ctl_hit  = 1'b0;
      assign ctl_q    = 8'h00;
      assign ctl_ovl  = 1'b1;
      assign ctl_m2   = 1'b1;
      assign ctl_acia = s_flags[1];
      assign ctl_dbg  = 1'b1;
    end
  endgenerate

  z80_core #(
      .STROBE_1T (1'b0),
      .LATE_READ (1'b1),
      .BUSREQ    (1'b1),
      .REAL_ACK  (1'b1),
      .DEBUG_UNIT (DEBUG)
  ) u_core (
      .clk     (clk),
      .rst_n   (c_rst_n),
      .clk_en  (core_en),
      .a       (c_a),
      .din     (c_din),
      .din_late (c_din_late),
      .dout    (c_dout),
      // The core's own strobes change on whole T-states; the pin stage makes
      // the pins from the status ports instead.
      .mreq_n  (),
      .iorq_n  (),
      .rd_n    (),
      .wr_n    (),
      .m1_n    (),
      .rfsh_n  (),
      .halt_n  (c_halt_n),
      .busak_n (),
      .wait_n  (c_wait_n),
      .int_n   (c_int_n),
      .nmi_n   (c_nmi_n),
      .busrq_n (c_busrq_n),
      .bus_t      (c_t),
      .bus_cyc    (c_cyc),
      .bus_last   (),
      .bus_float  (c_float),
      .bus_resume (c_resume),
      .dbg_at_boundary (d_at_boundary),
      .dbg_pc          (d_pc),
      .dbg_reg_sel     (d_reg_sel),
      .dbg_reg_hi      (d_reg_hi),
      .dbg_reg_rdata   (d_reg_rdata),
      .dbg_wr_en       (d_wr_en),
      .dbg_wr_sel      (d_wr_sel),
      .dbg_wr_hi       (d_wr_hi),
      .dbg_wr_data     (d_wr_data)
  );

  // ECHO = 1 keeps the echo in the build, for a flash setting that turns it on
  z80r_pins #(.ECHO (1'b1)) u_pins (
      .clk          (clk),
      .p_reset_n    (reset_n && boot_go && m2_go),
      .p_wait_n     (wait_n),
      .p_int_n      (int_n && u_irq_n),
      .p_nmi_n      (nmi_n),
      .p_busrq_n    (busrq_n),
      .p_d_in       (d_in),
      .p_a          (a),
      .p_d_out      (d_out),
      .p_d_drive    (d_drive),
      .p_mreq_n     (mreq_n),
      .p_iorq_n     (iorq_n),
      .p_rd_n       (rd_n),
      .p_wr_n       (wr_n),
      .p_m1_n       (m1_n),
      .p_rfsh_n     (rfsh_n),
      .p_halt_n     (halt_n),
      .p_busak_n    (busak_n),
      .p_aoe_n      (aoe_n),
      .p_coe_n      (coe_n),
      .c_rst_n      (c_rst_n),
      .c_din        (c_din),
      .c_din_late   (c_din_late),
      .c_wait_n     (c_wait_n),
      .c_int_n      (c_int_n),
      .c_nmi_n      (c_nmi_n),
      .c_busrq_n    (c_busrq_n),
      .c_a          (c_a),
      .c_dout       (c_dout),
      .c_halt_n     (c_halt_n),
      .c_bus_t      (c_t),
      .c_bus_cyc    (c_cyc),
      .c_bus_float  (c_float || h_float),
      .c_bus_resume (c_resume || h_resume),
      .x_idle       (idle),
      .x_cyc_on     (x_cyc_on),
      .x_we         (x_we),
      .x_io         (x_io),
      .x_rfsh       (x_rfsh),
      .x_t          (x_t),
      .x_a          (x_a),
      .x_dout       (x_dout),
      .x_rdata      (x_rdata),
      .x_wait_n     (x_wait_n),
      .b_cy         (b_cy),
      .b_t          (b_t),
      .b_run        (b_run),
      .o_hit        (o_hit),
      .o_q          (o_q),
      .o_echo       (s_flags[0]),
      .o_wait_n     (m_wait_n)
  );

  generate
    if (OVL_IN) begin : g_ovl
      z80r_ovl #(.KB (OVL_KB), .INIT (OVL_INIT), .BOOT (BOOT)) u_ovl (
          .clk (clk), .en (ctl_ovl), .map (s_map), .ro (s_ro), .run (b_run), .cy (b_cy), .t (b_t), .a (a),
          .x_cyc (x_cyc_on), .wdata (x_cyc_on ? x_dout : c_dout),
          .hit (v_hit), .q (v_q),
          .bclk (clk25), .bwe (b_we), .baddr (b_waddr[15:0]), .bdata (b_wdata)
      );
    end else begin : g_no_ovl
      assign v_hit = 1'b0;
      assign v_q   = 8'h00;
    end
    if (BOOT && !MEM2) begin : g_boot
      logic done;
      logic [1:0] done_s = 2'b00;      // to the bus clock
      z80r_boot #(.OFS (BOOT_OFS), .BYTES (OVL_KB * 1024)) u_boot (
          .clk25 (clk25), .go (1'b1), .hold (1'b0),
          .cs_n (fl_cs_n), .sck (fl_sck), .mosi (fl_mosi),
          .miso (fl_miso), .we (b_we), .waddr (b_waddr), .wdata (b_wdata),
          .done (done), .ok (s_ok), .map (f_map), .ro (f_ro),
          .flags (f_flags), .base (f_base), .ctl (f_ctl)
      );
      always_ff @(posedge clk) done_s <= {done_s[0], done};
      assign boot_go = done_s[1];
      assign boot_ok = s_ok;
      assign b2_we = 1'b0;  assign b2_addr = '0;  assign b2_data = '0;
    end else if (BOOT && MEM2) begin : g_boot2
      // mode 2: the ROM image goes to the SRAM side; the copy starts when the
      // SRAM side is ready
      logic done;
      logic [1:0] done_s = 2'b00;      // to the bus clock
      logic [1:0] rdy25 = 2'b00;       // m2_ready to clk25
      always_ff @(posedge clk25) rdy25 <= {rdy25[0], m2_ready};
      z80r_boot #(.OFS (BOOT_OFS), .BYTES (MEM2_ROM_KB * 1024)) u_boot (
          .clk25 (clk25), .go (rdy25[1]), .hold (b2_full),
          .cs_n (fl_cs_n), .sck (fl_sck), .mosi (fl_mosi),
          .miso (fl_miso), .we (b2_we), .waddr (b2_addr), .wdata (b2_data),
          .done (done), .ok (s_ok), .map (f_map), .ro (f_ro),
          .flags (f_flags), .base (f_base), .ctl (f_ctl)
      );
      always_ff @(posedge clk) done_s <= {done_s[0], done};
      assign boot_go = done_s[1];
      assign boot_ok = s_ok;
      assign b_we = 1'b0;  assign b_waddr = '0;  assign b_wdata = '0;
    end else begin : g_no_boot
      assign s_ok    = 1'b0;
      assign f_map   = 16'h0000;
      assign f_ro    = 16'h0000;
      assign f_flags = 8'h00;
      assign f_base  = 8'h00;
      assign f_ctl   = 8'h00;
      assign boot_go = 1'b1;
      assign fl_cs_n = 1'b1;
      assign fl_sck  = 1'b0;
      assign fl_mosi = 1'b0;
      assign boot_ok = 1'b0;
      assign b_we    = 1'b0;
      assign b_waddr = 20'h00000;
      assign b2_we = 1'b0;  assign b2_addr = '0;  assign b2_data = '0;
      assign b_wdata = 8'h00;
    end
    if (MEM2) begin : g_mem2
      logic [2:0] rdy_s = 3'b000;               // m2_ready to the bus clock
      always_ff @(posedge clk) rdy_s <= {rdy_s[1:0], m2_ready};
      assign m2_go = rdy_s[2];
      z80r_mem2 #(.LINES (MEM2_LINES)) u_mem2 (
          .clk (clk), .rst_n (c_rst_n), .en (ctl_m2), .run (b_run), .cy (b_cy), .t (b_t), .a (a),
          .x_cyc (x_cyc_on), .wdata (x_cyc_on ? x_dout : c_dout),
          .hit (m_hit), .q (m_q), .wait_n (m_wait_n),
          .bank_ovr_en (1'b0), .bank_ovr (8'h00), .cur_bank (),
          .dclk (dclk), .drst (drst), .req_data (m2_req_data), .req_valid (m2_req_valid),
          .req_pop (m2_req_pop), .line_data (m2_line_data), .line_t (m2_line_t)
      );
    end else begin : g_no_mem2
      assign m2_go        = 1'b1;
      assign m_hit        = 1'b0;
      assign m_q          = 8'h00;
      assign m_wait_n     = 1'b1;
      assign m2_req_data  = '0;
      assign m2_req_valid = 1'b0;
    end
    if (ACIA) begin : g_acia
      // A removed ACIA (ctl_acia 0) is held in reset: the FIFOs, rie and tie
      // clear, so /INT is released, and the bytes of the console are dropped.
      z80r_acia u_acia (
          .clk (clk), .rst_n (c_rst_n && (ctl_acia || !CTL)), .en (ctl_acia), .base (s_base), .run (b_run), .cy (b_cy), .t (b_t), .a (a),
          .x_cyc (x_cyc_on), .wdata (c_dout), .hit (u_hit), .q (u_q), .irq_n (u_irq_n),
          .clk25 (clk25), .rxd (uart_rx), .txd (uart_tx)
      );
    end else begin : g_no_acia
      assign u_hit   = 1'b0;
      assign u_q     = 8'h00;
      assign u_irq_n = 1'b1;
      assign uart_tx = 1'b1;
    end
  endgenerate

  generate
    if (DEBUG) begin : g_dbg
      // power-up reset of the unit: 15 clocks after the configuration
      logic [3:0] por = 4'd0;
      logic       u_rst_n;
      always_ff @(posedge clk) if (!(&por)) por <= por + 4'd1;
      // a removed unit (ctl_dbg 0) is held in reset: no stop, no hold, no
      // memory port cycle, no breakpoint
      // (registered: the reset of the unit reaches many flip-flops)
      logic u_rst_r = 1'b0;
      always_ff @(posedge clk) u_rst_r <= (&por) && ctl_dbg;
      assign u_rst_n = u_rst_r;

      // the bank of the Z80 system: copies of the RomWBW SBC bank ports 78h
      // and 7Ch, from the core's I/O writes (docs/debugger.md, item 6).  The
      // unit's cur_bank is the last write to either, as in z80fpga's MMU; the
      // memory port restores both after a `monitor bank` access.
      logic [7:0] cur_bank = 8'h00, bank78 = 8'h00, bank7c = 8'h00;
      logic       c_iow;
      assign c_iow = c_cyc == 3'd5 && c_t == 4'd4 && !idle;
      always_ff @(posedge clk)
        if (!c_rst_n) begin
          cur_bank <= 8'h00;  bank78 <= 8'h00;  bank7c <= 8'h00;
        end else if (c_iow && c_a[7:0] == 8'h78) begin
          cur_bank <= c_dout;  bank78 <= c_dout;
        end else if (c_iow && c_a[7:0] == 8'h7C) begin
          cur_bank <= c_dout;  bank7c <= c_dout;
        end

      logic tck, sel, capture, shift, update, tdi, treset, tdo;
      z80r_er1 u_er1 (
          .jtck (jt_tck), .jtdi (jt_tdi), .jce1 (jt_ce1), .jshift (jt_shift),
          .jupdate (jt_update), .jrstn (jt_rstn), .jtdo1 (jt_tdo1),
          .tck (tck), .sel (sel), .capture (capture), .shift (shift),
          .update (update), .tdi (tdi), .reset (treset), .tdo (tdo)
      );

      logic        u_core_en, ovr_en;
      logic  [7:0] ovr_bank;
      logic        m_req, m_we, m_ack;
      logic [15:0] m_addr;
      logic  [7:0] m_wdata, m_rdata;
      logic        tx_nc;

      dbg_unit #(
          .CLK_HZ (20_000_000), .BP_N (DBG_BP_N), .HALT_ON_RESET (1'b0),
          .COMMON_BANK (8'h8F), .TIMEOUT_CLKS (DBG_TIMEOUT_CLKS),
          .JTAG_LINK (1'b1)
      ) u_dbg (
          .clk (clk), .rst_n (u_rst_n), .rx (1'b1), .tx (tx_nc),
          .jt_tck (tck), .jt_sel (sel), .jt_capture (capture),
          .jt_shift (shift), .jt_update (update), .jt_tdi (tdi),
          .jt_reset (treset), .jt_tdo (tdo),
          .clk_en (!idle), .core_clk_en (u_core_en),
          .at_boundary (d_at_boundary), .core_pc (d_pc),
          .reg_sel (d_reg_sel), .reg_hi (d_reg_hi), .reg_rdata (d_reg_rdata),
          .reg_wr_en (d_wr_en), .reg_wr_sel (d_wr_sel), .reg_wr_hi (d_wr_hi),
          .reg_wr_data (d_wr_data),
          .cur_bank (cur_bank), .ovr_en (ovr_en), .ovr_bank (ovr_bank),
          .mem_req (m_req), .mem_we (m_we), .mem_addr (m_addr),
          .mem_wdata (m_wdata), .mem_rdata (m_rdata), .mem_ack (m_ack),
          .stopped (dbg_stopped)
      );

      // The stop on the bus (see the header).  While the core runs, idle
      // rises on the first edge that the unit gates.  While idle, it falls on
      // the first edge after the unit lets the core go; that edge is gated
      // too, because clk_en of the unit is !idle.
      logic idle_r = 1'b0;
      logic rf_busy;
      always_ff @(posedge clk)
        if (!idle_r) idle_r <= !u_core_en;
        else         idle_r <= dbg_stopped || rf_busy || h_float;
      assign idle    = idle_r;
      assign core_en = u_core_en;

      // The bus hold at a stop.  It starts at a T-state with no cycle of the
      // memory port and no refresh.  While /BUSREQ is low, the port starts
      // nothing, so the two never start on the same edge.
      logic hf = 1'b0, hr = 1'b0;
      always_ff @(posedge clk)
        if (!c_rst_n) begin
          hf <= 1'b0;  hr <= 1'b0;
        end else if (!hf) begin
          if (DBG_BUSRQ && idle && dbg_stopped && !c_busrq_n && !x_cyc_on && !rf_busy)
            hf <= 1'b1;
        end else if (hr) begin
          hf <= 1'b0;  hr <= 1'b0;               // the bus comes back
        end else if (c_busrq_n) begin
          hr <= 1'b1;                            // the last T-state of the hold
        end
      assign h_float  = hf;
      assign h_resume = hr;

      z80r_dbg_mem #(.BUS_BANK (DBG_BUS_BANK), .REFRESH (DBG_REFRESH)) u_mem (
          .clk (clk), .rst_n (u_rst_n),
          .idle (idle && dbg_stopped && !hf && (c_busrq_n || !DBG_BUSRQ)),
          .mem_req (m_req), .mem_we (m_we), .mem_addr (m_addr),
          .mem_wdata (m_wdata), .mem_rdata (m_rdata), .mem_ack (m_ack),
          .ovr_en (ovr_en), .ovr_bank (ovr_bank), .bank78 (bank78), .bank7c (bank7c),
          .x_cyc_on (x_cyc_on), .x_we (x_we), .x_io (x_io), .x_rfsh (x_rfsh),
          .rf_busy (rf_busy), .x_t (x_t), .x_a (x_a),
          .x_dout (x_dout), .x_rdata (x_rdata), .x_wait_n (x_wait_n)
      );
    end else begin : g_nodbg
      assign core_en     = 1'b1;
      assign idle        = 1'b0;
      assign jt_tdo1     = 1'b0;
      assign dbg_stopped = 1'b0;
      assign d_reg_sel   = 5'd0;
      assign d_reg_hi    = 1'b0;
      assign d_wr_en     = 1'b0;
      assign d_wr_sel    = 5'd0;
      assign d_wr_hi     = 1'b0;
      assign d_wr_data   = 8'd0;
      assign x_cyc_on    = 1'b0;
      assign x_we        = 1'b0;
      assign x_io        = 1'b0;
      assign x_rfsh      = 1'b0;
      assign h_float     = 1'b0;
      assign h_resume    = 1'b0;
      assign x_t         = 4'd1;
      assign x_a         = 16'h0000;
      assign x_dout      = 8'h00;
    end
  endgenerate

endmodule
