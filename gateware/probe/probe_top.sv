// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Phase 1 timing probe.  NOT the module's top level.
//
// The z80fpga core, clocked straight from the Z80 bus CLK (no PLL), with a
// pin stage of falling-edge registers in front of it, so that nextpnr reports
// the two numbers that phase 1 needs on the LFE5U-12F and LFE5U-85F:
//
//   - the size of the core plus a bus interface, and
//   - the rising-to-falling (half T-state) paths, which are the ones that
//     limit the bus clock.
//
// The core is built with LATE_READ and BUSREQ (z80fpga docs/bus_pins.md), so
// the half-T-state path from the T3-fall data capture into the core's action
// is in the report too.
//
// The strobe shaping here is only an approximation of the real part: it moves
// the core's whole-T-state strobe window half a T-state later.  The real pin
// stage makes each edge from the core's bus_t and bus_cyc; see
// docs/bus_timing.md.  Do not build on this file.

module probe_top (
    input  logic        clk,          // Z80 bus CLK, through the Schmitt buffer
    input  logic        reset_n,      // bus /RESET
    output logic [15:0] a,
    input  logic  [7:0] d_in,         // data bus, translator U12 toward the FPGA
    output logic  [7:0] d_out,        // data bus, translator U12 toward the bus
    output logic        d_dir,        // 1: U12 drives the bus
    output logic        mreq_n,
    output logic        iorq_n,
    output logic        rd_n,
    output logic        wr_n,
    output logic        m1_n,
    output logic        rfsh_n,
    output logic        halt_n,
    output logic        busak_n,
    input  logic        wait_n,
    input  logic        int_n,
    input  logic        nmi_n,
    input  logic        busrq_n
);

  // ------------------------------------------------------------ reset
  // /RESET is asynchronous to nothing here -- it comes off the same bus as
  // CLK -- but it still needs two flops before it reaches the core.
  logic [1:0] rst_sync = 2'b00;
  always_ff @(posedge clk) rst_sync <= {rst_sync[0], reset_n};

  // ------------------------------------------------------------ inputs
  // WAIT is sampled on the falling edge, as the real part does in T2.
  logic wait_f, int_r, nmi_r;
  logic [7:0] d_f;
  always_ff @(negedge clk) begin
    wait_f <= wait_n;
    d_f    <= d_in;
  end
  // /BUSREQ goes to the core as it is: the core samples it on the rising
  // edge itself, as the real part does.
  always_ff @(posedge clk) begin
    int_r   <= int_n;
    nmi_r   <= nmi_n;
  end

  // ------------------------------------------------------------ the core
  logic [15:0] c_a;
  logic  [7:0] c_dout;
  logic        c_mreq_n, c_iorq_n, c_rd_n, c_wr_n, c_m1_n, c_rfsh_n;
  logic        c_halt_n, c_busak_n, c_float;

  z80_core #(.STROBE_1T(1'b0), .LATE_READ(1'b1), .BUSREQ(1'b1)) u_core (
      .clk     (clk),
      .rst_n   (rst_sync[1]),
      .clk_en  (1'b1),
      .a       (c_a),
      .din     (d_f),
      .dout    (c_dout),
      .mreq_n  (c_mreq_n),
      .iorq_n  (c_iorq_n),
      .rd_n    (c_rd_n),
      .wr_n    (c_wr_n),
      .m1_n    (c_m1_n),
      .rfsh_n  (c_rfsh_n),
      .halt_n  (c_halt_n),
      .busak_n (c_busak_n),
      .wait_n  (wait_f),
      .int_n   (int_r),
      .nmi_n   (nmi_r),
      .busrq_n (busrq_n),
      .bus_t      (),
      .bus_cyc    (),
      .bus_last   (),
      .bus_float  (c_float),
      .bus_resume (),
      .dbg_at_boundary (),
      .dbg_pc          (),
      .dbg_reg_sel     (5'd0),
      .dbg_reg_hi      (1'b0),
      .dbg_reg_rdata   (),
      .dbg_wr_en       (1'b0),
      .dbg_wr_sel      (5'd0),
      .dbg_wr_hi       (1'b0),
      .dbg_wr_data     (8'd0)
  );

  // ------------------------------------------------------------ pin stage
  // Rising-edge signals: registered on the rising edge after the core output
  // settles would be one T-state late, so these leave the core
  // combinationally.  That is the clock-to-out path the report has to show.
  assign a       = c_a;
  assign m1_n    = c_m1_n;
  assign rfsh_n  = c_rfsh_n;
  assign halt_n  = c_halt_n;
  assign busak_n = c_busak_n;

  // Falling-edge signals: the strobes the real part moves on a falling edge.
  always_ff @(negedge clk) begin
    mreq_n <= c_mreq_n;
    iorq_n <= c_iorq_n;
    rd_n   <= c_rd_n;
    wr_n   <= c_wr_n;
    d_out  <= c_dout;
    d_dir  <= !c_wr_n && !c_float;
  end

endmodule
