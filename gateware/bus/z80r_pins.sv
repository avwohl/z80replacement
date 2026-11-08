// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The pin stage: the edges of a real Z80 bus, made from the z80fpga core's
// bus status (z80fpga docs/bus_pins.md).  The core changes its state on the
// rising edge of CLK, one T-state per edge.  This module adds the edges the
// real part makes on the falling edge in the middle of a T-state, samples the
// inputs on the edges the real part samples them, and drives the output
// enables of the translators.  docs/pin_stage.md describes it; the edge table
// it follows is in docs/bus_timing.md.
//
// The core must be built with LATE_READ, BUSREQ and REAL_ACK (z80fpga 0.2.0 or
// later, which has the din_late input).
//
// The x_ ports are for the debug unit (docs/debugger.md); a build without one
// ties them to 0.  While x_idle is high the unit holds the core, and the bus is
// idle: every strobe inactive, the data bus not driven, the address driven.
// While x_rfsh is high (and the bus is idle) it runs a refresh cycle: /RFSH
// and /MREQ as in T3 and T4 of an opcode fetch, with no /M1 and no /RD.
// While x_cyc_on is high the debug memory port runs a memory read or write, or
// an I/O write (x_io), on the bus: its T-state (x_t) and address take the
// place of the core's, so the edges are those of the core's own cycles.
//
// How each output is made:
//
//   - An output that changes only on rising edges (/M1, /RFSH, the address,
//     /HALT) is a decode of the core's state, which the rising edge sets.
//   - An output that changes only on falling edges is a register clocked on
//     the falling edge.  It samples the core's state in the middle of the
//     T-state, so its value is the one for the second half of that T-state.
//   - An output that changes on one rising and one falling edge is the AND of
//     one of each.  The two never change on the same edge, so the AND does
//     not glitch where the falling-edge register holds it at 0.
//
// The o_ ports are for the internal memory and ports: memory mode 1, the
// overlay (z80r_ovl.sv), and the console ACIA (z80r_acia.sv); a build with
// neither ties o_hit to 0.  A cycle with o_hit high is internal: the byte of a
// read comes from o_q, not from the data pins, and the bus sees no /MREQ or
// /IORQ, and no /RD or /WR, except in one case.  An opcode fetch keeps /M1 and /RD, and
// with the echo on (ECHO = 1 and o_echo) the pin stage drives o_q on the data bus from the T2 rise to
// the T3 fall, as a memory does.  Z80 peripherals (PIO, CTC, SIO) read the
// fetched opcode on the bus to find RETI, so an interrupt routine in the
// overlay still ends their interrupt.  The refresh of a fetch goes to the bus.
//
// T-state numbers are the core's bus_t.  For the acknowledge they are
// 1 T1, 2 T2, 3 TW1, 4 TW2 (repeated by /WAIT), 5 T3, 6 T4.  For an I/O cycle
// they are 1 T1, 2 T2, 3 TW (repeated by /WAIT), 4 T3.

module z80r_pins #(
    parameter bit ECHO = 1'b1          // drive the opcode of an internal fetch
) (
    input  logic        clk,          // bus CLK, through the Schmitt buffer U16

    // ---------------------------------------------- FPGA side of the translators
    input  logic        p_reset_n,
    input  logic        p_wait_n,
    input  logic        p_int_n,
    input  logic        p_nmi_n,
    input  logic        p_busrq_n,
    input  logic  [7:0] p_d_in,       // data bus, from U12
    output logic [15:0] p_a,
    output logic  [7:0] p_d_out,      // data bus, to U12
    output logic        p_d_drive,    // DDIR of U12: 1 = drive the bus
    output logic        p_mreq_n,
    output logic        p_iorq_n,
    output logic        p_rd_n,
    output logic        p_wr_n,
    output logic        p_m1_n,
    output logic        p_rfsh_n,
    output logic        p_halt_n,
    output logic        p_busak_n,
    output logic        p_aoe_n,      // /OE of U10 and U11 (address)
    output logic        p_coe_n,      // /OE of U13 (/MREQ, /IORQ, /RD, /WR)

    // ---------------------------------------------- the core
    output logic        c_rst_n,
    output logic  [7:0] c_din,        // the live bus: fetch and acknowledge
    output logic  [7:0] c_din_late,   // the held byte: memory and I/O read
    output logic        c_wait_n,
    output logic        c_int_n,
    output logic        c_nmi_n,
    output logic        c_busrq_n,
    input  logic [15:0] c_a,
    input  logic  [7:0] c_dout,
    input  logic        c_halt_n,
    input  logic  [3:0] c_bus_t,
    input  logic  [2:0] c_bus_cyc,
    input  logic        c_bus_float,
    input  logic        c_bus_resume,

    // ---------------------------------------------- the debug unit
    input  logic        x_idle,       // the unit holds the core: an idle bus
    input  logic        x_cyc_on,     // a cycle of the debug memory port
    input  logic        x_we,         // 1: memory write, 0: memory read
    input  logic        x_io,         // 1: an I/O write (x_t as for C_IOW)
    input  logic        x_rfsh,       // a refresh cycle at a stop, x_t 1 to 4
    input  logic  [3:0] x_t,          // memory: 1 T1, 2 T2 (repeated for /WAIT),
                                      // 3 T3.  I/O: 1 T1, 2 T2, 3 TW, 4 T3
    input  logic [15:0] x_a,
    input  logic  [7:0] x_dout,
    output logic  [7:0] x_rdata,      // the byte of a read, from the T3 fall
    output logic        x_wait_n,     // /WAIT as the last falling edge saw it

    // ---------------------------------------------- the overlay (memory mode 1)
    output logic  [2:0] b_cy,         // the cycle on the pins (C_ codes below)
    output logic  [3:0] b_t,          // its T-state
    output logic        b_run,        // the pins drive the bus
    input  logic        o_hit,        // the cycle on the pins is internal
    input  logic  [7:0] o_q,          // the byte of an internal read
    input  logic        o_echo,       // the echo setting of the flash (with ECHO = 1)
    input  logic        o_wait_n      // the internal /WAIT (memory mode 2); 1 otherwise
);

  // The echo: ECHO = 0 takes it out of the build; o_echo is the setting of
  // the boot copy (z80r_boot.sv), steady while the core runs.
  logic echo;
  assign echo = ECHO && o_echo;

  localparam logic [2:0] C_INT  = 3'd0, C_M1  = 3'd1, C_MR   = 3'd2, C_MW = 3'd3,
                         C_IOR  = 3'd4, C_IOW = 3'd5, C_INTA = 3'd6, C_NMIA = 3'd7;

  // ------------------------------------------------------------------ reset
  // /RESET comes from the bus, so it goes through registers before the core
  // sees it.  The real part uses two T-states after /RESET goes high before
  // its first T1; with three registers the core's first T1 starts on the
  // second rising edge after the edge that sees /RESET high.  A low /RESET
  // clears all three registers on the first edge that sees it, so the core
  // stops and the outputs float one edge after /RESET goes low, not three.
  logic [2:0] rst_s = 3'b000;
  always_ff @(posedge clk)
    if (!p_reset_n) rst_s <= 3'b000;
    else            rst_s <= {rst_s[1:0], 1'b1};
  assign c_rst_n = rst_s[2];

  // ------------------------------------------------------------------ inputs
  // /WAIT: the real part samples it on the falling edge of T2 and of each
  // wait state.  The core reads wait_n only at the rising edge after such a
  // T-state, so a sample on every falling edge is the same.  o_wait_n is the
  // internal /WAIT of memory mode 2 (z80r_mem2.sv): a cache miss.
  logic wait_f = 1'b1;
  always_ff @(negedge clk) wait_f <= p_wait_n && o_wait_n;
  assign c_wait_n = wait_f;

  // /INT and /NMI: the real part samples them on the rising edge that starts
  // the last T-state of an instruction.  The core reads them on the edge that
  // ends that T-state, so they go through one rising-edge register.
  logic int_r = 1'b1, nmi_r = 1'b1;
  always_ff @(posedge clk) begin
    int_r <= p_int_n;
    nmi_r <= p_nmi_n;
  end
  assign c_int_n = int_r;
  assign c_nmi_n = nmi_r;

  // /BUSREQ: the core samples it on each rising edge itself.
  assign c_busrq_n = p_busrq_n;

  // Data: an opcode fetch and the vector of an acknowledge are taken on the
  // rising edge that starts T3, from the live bus.  A memory read and an I/O
  // read are taken on the falling edge in T3; the byte is held here until the
  // core takes it at the end of T3, or later if a bus hold starts on that
  // edge (the register does not load while the bus is floated, or during
  // /RESET).
  // The T-state and the cycle on the bus: the core's, an idle bus while the
  // debug unit holds the core, or a cycle of the debug memory port.
  logic [3:0] t;
  logic [2:0] cy;
  assign t  = (x_cyc_on || x_rfsh) ? x_t : c_bus_t;
  assign cy = x_cyc_on ? (x_io ? C_IOW : x_we ? C_MW : C_MR)
            : x_idle   ? C_INT : c_bus_cyc;

  logic       cap;
  logic [7:0] d_f = 8'h00;
  assign cap = c_rst_n && !c_bus_float &&
               (((cy == C_MR)  && (t == 4'd3)) ||
                ((cy == C_IOR) && (t == 4'd4)));
  always_ff @(negedge clk) if (cap) d_f <= o_hit ? o_q : p_d_in;
  // The core reads the live bus on din only for a fetch and an acknowledge,
  // and the held byte on din_late for a memory read and an I/O read.  The
  // live bus thus goes only to the opcode register and the dispatch ROM of
  // the core, not into its action logic: the fetch path from the data pins
  // is short, and no path goes from the data pins back to the data pins.
  assign c_din      = o_hit ? o_q : p_d_in;
  assign c_din_late = d_f;
  assign x_rdata    = d_f;
  assign x_wait_n   = wait_f;

  // ------------------------------------------------------------------ outputs
  logic       run, fetch, io, wcyc;
  assign run   = c_rst_n && !c_bus_float;
  assign fetch = (cy == C_M1) || (cy == C_NMIA);       // the NMI response is a fetch
  assign io    = (cy == C_IOR) || (cy == C_IOW);
  assign wcyc  = (cy == C_MW) || (cy == C_IOW);
  assign b_cy  = cy;
  assign b_t   = t;
  assign b_run = run;

  // Rising-edge terms: the state of this whole T-state.
  logic r_m1, r_rfsh, r_io, r_ia, r_wd;
  assign r_m1   = run && ((fetch && (t <= 4'd2)) ||
                          ((cy == C_INTA) && (t <= 4'd4)));            // T1 rise to T3 rise
  assign r_rfsh = run && ((fetch && ((t == 4'd3) || (t == 4'd4))) ||
                          ((cy == C_INTA) && ((t == 4'd5) || (t == 4'd6))) ||
                          (x_rfsh && ((t == 4'd3) || (t == 4'd4))));
  assign r_io   = run && io && (t >= 4'd2) && !o_hit;                 // from T2 rise
  assign r_ia   = run && (cy == C_INTA) && (t <= 4'd4);                // to T3 rise
  assign r_wd   = run && (((cy == C_MW)  && (t <= 4'd3)) ||
                          ((cy == C_IOW) && (t <= 4'd4)));               // to the end of T3

  // Falling-edge terms: the state of the second half of the T-state.
  logic f_fetch = 1'b0, f_frd = 1'b0, f_rfm = 1'b0, f_mrd = 1'b0, f_mwr = 1'b0;
  logic f_wr = 1'b0, f_io_on = 1'b0, f_ia = 1'b0, f_wd = 1'b0, f_resume = 1'b0;
  logic f_echo = 1'b0;
  logic [7:0] f_echo_d = 8'h00;
  always_ff @(negedge clk) begin
    // fetch /MREQ, and fetch /RD: T1 fall on (the rising part ends them at T3
    // rise).  An internal fetch has no /MREQ, and /RD only with ECHO.
    f_fetch  <= run && fetch && (t <= 4'd2) && !o_hit;
    f_frd    <= run && fetch && (t <= 4'd2) && (!o_hit || echo);
    // refresh /MREQ: T3 fall to T4 fall (T3 is the 5th T-state of an acknowledge)
    f_rfm    <= run && ((fetch && (t == 4'd3)) || ((cy == C_INTA) && (t == 4'd5)) ||
                        (x_rfsh && (t == 4'd3)));
    // memory read /MREQ and /RD, memory write /MREQ: T1 fall to T3 fall
    f_mrd    <= run && (cy == C_MR) && (t <= 4'd2) && !o_hit;
    f_mwr    <= run && (cy == C_MW) && (t <= 4'd2) && !o_hit;
    // memory write /WR: T2 fall to T3 fall
    f_wr     <= run && (cy == C_MW) && (t == 4'd2) && !o_hit;
    // the opcode of an internal fetch on the data bus: the falling part, T2
    // fall to T3 fall, with the byte held from the T2 fall (o_q changes at
    // the T3 rise, when the block RAM reads the refresh address)
    f_echo   <= echo && run && fetch && (t == 4'd2) && o_hit;
    if (echo && run && fetch && (t == 4'd2) && o_hit) f_echo_d <= o_q;
    // I/O strobes: on until the T3 fall (the rising part starts them at T2 rise)
    f_io_on  <= !(run && io && (t == 4'd4));
    // acknowledge /IORQ: from the TW1 fall (the rising part ends it at T3 rise)
    f_ia     <= run && (cy == C_INTA) && ((t == 4'd3) || (t == 4'd4));
    // write data: from T1 fall (the rising part ends it at the end of T3).
    // The register is the rising part one half T-state later, so that two
    // writes in a row keep the data on the bus over the first half of T1.
    f_wd     <= r_wd;
    // /BUSACK goes high at the fall of the last T-state of a hold
    f_resume <= c_rst_n && c_bus_float && c_bus_resume;
  end

  // the rising part of the echo: T2 rise to T3 rise, with o_q of T2
  logic r_echo;
  assign r_echo    = echo && run && fetch && (t == 4'd2) && o_hit;

  assign p_a       = (x_cyc_on || x_rfsh) ? x_a : c_a;
  assign p_d_out   = f_echo ? f_echo_d : r_echo ? o_q : x_cyc_on ? x_dout : c_dout;
  assign p_d_drive = (f_wd && r_wd) || r_echo || f_echo;

  assign p_m1_n    = !r_m1;
  assign p_rfsh_n  = !r_rfsh;
  assign p_mreq_n  = !((f_fetch && r_m1) || f_rfm || f_mrd || f_mwr);
  assign p_rd_n    = !((f_frd && r_m1) || f_mrd ||
                       (r_io && f_io_on && (cy == C_IOR)));
  assign p_wr_n    = !(f_wr || (r_io && f_io_on && (cy == C_IOW)));
  assign p_iorq_n  = !((r_io && f_io_on) || (f_ia && r_ia));
  assign p_halt_n  = !c_rst_n || c_halt_n;
  assign p_busak_n = !(c_rst_n && c_bus_float && !f_resume);

  // The address and the control strobes float during /RESET and during a bus
  // hold.  They go to high impedance on the rising edge that lowers /BUSACK
  // and come back on the rising edge after /BUSACK goes high, as on the real
  // part (#44, #43).  Pull-ups on the bus side hold the strobes high.
  assign p_aoe_n   = !run;
  assign p_coe_n   = !run;

endmodule
