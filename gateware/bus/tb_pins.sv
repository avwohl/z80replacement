// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// Test bench of the pin stage (docs/pin_stage.md).
//
// z80r_bus (the core and the pin stage) runs a program on a model of the bus
// side of the translators: pull-ups on the strobes, memory, I/O ports, and a
// device that answers the interrupt acknowledge.  A second core, `gold`, runs
// the same program on the core's own simple bus with no wait states, no bus
// requests and no interrupts.
//
// The bench checks the module in four ways:
//
//   1. Each pin, in each half T-state, against the edge table of
//      docs/bus_timing.md.  The table here is written as "active from edge
//      to edge" and does not share code with z80r_pins.sv.  The T-state and
//      the cycle type come from the core's status ports.
//   2. Read data is valid on the bus only near the edge on which the real
//      part samples it: 20 ns before that edge to 2.5 ns after it.  Before
//      that window the device drives a random byte while the strobe is
//      active.  A module that samples on another edge thus reads a wrong
//      byte, and the results differ from `gold`.  /WAIT is random and
//      changes after each edge: the value at a falling edge is the one the
//      real part uses, and the value at a rising edge is noise.
//   3. The bus cycles of the module (fetches, reads and writes, in order,
//      with the address and the written data) are the same as those of
//      `gold`, and so are the memory and the registers at the end.
//   4. The module and the device never drive the data bus at the same time.
//
// INT_TEST = 0 runs z80fpga's sim/busrq_prog.z80 with random /WAIT and
// /BUSREQ.  INT_TEST = 1 runs irq_prog.z80 with random /INT and /NMI too, in
// IM 2; it compares the results of the work and counts the acknowledges.
//
// RESET_TEST = 1 also pulls /RESET low four times in the run, at a random
// point in a T-state, for 3 to 6 clocks.  Each edge that sees /RESET low
// must stop the core and float the outputs, and the core must start again
// on the third edge that sees /RESET high.  The fourth reset also resets
// `gold` and loads the memory again, so the comparison with `gold` covers
// the run after a reset in the middle of a bus cycle.

`timescale 1ns/100ps

module tb_pins #(
    parameter bit INT_TEST = 1'b0,
    parameter bit RESET_TEST = 1'b0,
    parameter int HALF     = 50          // half a T-state in ns: 10 MHz
);

  localparam logic [2:0] C_INT  = 3'd0, C_M1  = 3'd1, C_MR   = 3'd2, C_MW = 3'd3,
                         C_IOR  = 3'd4, C_IOW = 3'd5, C_INTA = 3'd6, C_NMIA = 3'd7;
  localparam logic [7:0] VECTOR = 8'h40;

  logic clk = 1'b0;
  always #(HALF) clk = ~clk;

  integer seed  = 32'h5EED;
  integer seed2 = 32'hBEEF;
  function automatic integer rnd(input integer n);
    rnd = ($random(seed) & 32'h7fffffff) % n;
  endfunction

  // ======================================================================
  // the module and the bus side of the translators
  // ======================================================================
  logic reset_n = 1'b0, wait_n = 1'b1, int_n = 1'b1, nmi_n = 1'b1, busrq_n = 1'b1;
  wire [15:0] a;
  wire  [7:0] d_out;
  wire        d_drive, mreq_n, iorq_n, rd_n, wr_n, m1_n, rfsh_n, halt_n, busak_n;
  wire        aoe_n, coe_n;

  logic [7:0] resp_d = 8'h00;
  logic       resp_en = 1'b0;
  wire  [7:0] b_d      = d_drive ? d_out : (resp_en ? resp_d : 8'hzz);
  wire [15:0] b_a      = aoe_n ? 16'hzzzz : a;
  wire        b_mreq_n = coe_n ? 1'b1 : mreq_n;     // pull-ups on the strobes
  wire        b_iorq_n = coe_n ? 1'b1 : iorq_n;
  wire        b_rd_n   = coe_n ? 1'b1 : rd_n;
  wire        b_wr_n   = coe_n ? 1'b1 : wr_n;

  z80r_bus dut (
      .clk (clk), .reset_n (reset_n), .wait_n (wait_n), .int_n (int_n),
      .nmi_n (nmi_n), .busrq_n (busrq_n), .d_in (b_d), .a (a), .d_out (d_out),
      .d_drive (d_drive), .mreq_n (mreq_n), .iorq_n (iorq_n), .rd_n (rd_n),
      .wr_n (wr_n), .m1_n (m1_n), .rfsh_n (rfsh_n), .halt_n (halt_n),
      .busak_n (busak_n), .aoe_n (aoe_n), .coe_n (coe_n), .jt_tck (1'b0), .jt_tdi (1'b0), .jt_ce1 (1'b0), .jt_shift (1'b0), .jt_update (1'b0), .jt_rstn (1'b1), .jt_tdo1 (), .dbg_stopped ()
  );

  logic [7:0] mem0 [0:65535];          // gold
  logic [7:0] mem1 [0:65535];          // the module

  // a port returns a byte made from its whole address
  function automatic logic [7:0] port_val(input logic [15:0] p);
    port_val = p[7:0] ^ {p[14:8], p[15]} ^ 8'h5A;
  endfunction

  // ======================================================================
  // gold: the same core on its own bus, as z80fpga's tb_busrq uses it
  // ======================================================================
  logic [15:0] g_a;
  logic  [7:0] g_din, g_dout;
  logic        g_mreq_n, g_iorq_n, g_rd_n, g_wr_n, g_m1_n, g_halt_n;
  logic  [2:0] g_cyc;
  logic        g_rst_n = 1'b0;

  assign g_din = (g_cyc == C_IOR) ? port_val(g_a) : mem0[g_a];
  always @(posedge clk) if (!g_mreq_n && !g_wr_n) mem0[g_a] <= g_dout;

  z80_core gold (
      .clk (clk), .rst_n (g_rst_n), .clk_en (1'b1),
      .a (g_a), .din (g_din), .din_late (g_din), .dout (g_dout),
      .mreq_n (g_mreq_n), .iorq_n (g_iorq_n), .rd_n (g_rd_n), .wr_n (g_wr_n),
      .m1_n (g_m1_n), .rfsh_n (), .halt_n (g_halt_n), .busak_n (),
      .wait_n (1'b1), .int_n (1'b1), .nmi_n (1'b1), .busrq_n (1'b1),
      .bus_t (), .bus_cyc (g_cyc), .bus_last (), .bus_float (), .bus_resume (),
      .dbg_at_boundary (), .dbg_pc (), .dbg_reg_sel (5'd0), .dbg_reg_hi (1'b0),
      .dbg_reg_rdata (), .dbg_wr_en (1'b0), .dbg_wr_sel (5'd0),
      .dbg_wr_hi (1'b0), .dbg_wr_data (8'd0)
  );

  // ======================================================================
  // transaction logs: {kind, address, data}
  //   1 fetch, 2 memory read, 3 memory write, 4 I/O read, 5 I/O write
  // ======================================================================
  localparam int LOGN = 16384;
  logic [27:0] tlog [0:1][0:LOGN-1];
  integer      nlog [0:1];

  task automatic note(input integer c, input logic [3:0] kind,
                      input logic [15:0] ad, input logic [7:0] dv);
    if (nlog[c] < LOGN) tlog[c][nlog[c]] = {kind, ad, dv};
    nlog[c] = nlog[c] + 1;
  endtask

  // gold: one entry when a strobe goes active, as in z80fpga's tb_busrq
  logic gp_m1 = 1'b1, gp_rd = 1'b1, gp_wr = 1'b1;
  always @(negedge clk) if (g_rst_n) begin
    if (g_halt_n) begin
      if (!g_m1_n && !g_mreq_n && gp_m1)  note(0, 4'd1, g_a, 8'h00);
      if (!g_rd_n && g_m1_n && gp_rd)     note(0, g_mreq_n ? 4'd4 : 4'd2, g_a, 8'h00);
      if (!g_wr_n && gp_wr)               note(0, g_mreq_n ? 4'd5 : 4'd3, g_a, g_dout);
    end
    gp_m1 = g_m1_n || g_mreq_n;
    gp_rd = g_rd_n;
    gp_wr = g_wr_n;
  end

  // ======================================================================
  // the state of each half T-state, from the core's status ports
  // ======================================================================
  logic [3:0] st_t   = 4'd1;
  logic [2:0] st_c   = 3'd0;
  logic       st_fl  = 1'b0, st_rs = 1'b0, st_rst = 1'b0;
  logic       half   = 1'b1;       // 0: rise to fall, 1: fall to rise
  logic       w_fall = 1'b1;       // /WAIT as the last falling edge saw it
  realtime    t_rise = 0, t_fall = 0;
  logic       p_wts  = 1'b0;       // the T-state that just ended samples /WAIT
  logic       st_rep = 1'b0;       // this T-state is a wait state: it repeats the last
  logic [3:0] p_t;
  logic [2:0] p_c;

  integer fails = 0, tstates = 0, waits = 0, holds = 0, n_inta = 0, n_nmi = 0;

  task automatic fail(input string what);
    if (fails < 25) $display("  FAIL at %0t ns (T-state %0d, cycle %0d, t %0d, half %0d): %0s",
                             $time, tstates, st_c, st_t, half, what);
    fails = fails + 1;
  endtask

  function automatic logic wait_ts(input logic [2:0] c, input logic [3:0] t);
    wait_ts = ((c == C_M1 || c == C_NMIA || c == C_MR || c == C_MW) && t == 4'd2) ||
              ((c == C_IOR || c == C_IOW) && t == 4'd3) ||
              (c == C_INTA && t == 4'd4);
  endfunction

  integer rst_hi = 0;               // edges in a row that saw /RESET high

  always @(posedge clk) begin
    t_rise = $realtime;
    if (!reset_n) rst_hi = 0; else if (rst_hi < 10) rst_hi = rst_hi + 1;
    #1;
    if (dut.c_rst_n !== (rst_hi >= 3))
      fail($sformatf("the core %0s after %0d edges with /RESET high",
                     dut.c_rst_n ? "runs" : "is in reset", rst_hi));
    p_t = st_t; p_c = st_c;
    p_wts = st_rst && !st_fl && wait_ts(st_c, st_t);
    st_t  = dut.c_t;
    st_c  = dut.c_cyc;
    st_fl = dut.c_float;
    st_rs = dut.c_resume;
    st_rst = dut.c_rst_n;
    half  = 1'b0;
    if (st_rst) tstates = tstates + 1;
    if (st_fl) holds = holds + 1;
    // /WAIT, as the real part uses it: a wait-sampling T-state repeats if and
    // only if the falling edge in it saw /WAIT low.
    st_rep = p_wts && !st_fl && !w_fall;
    if (p_wts && !st_fl) begin
      if (!w_fall) begin
        waits = waits + 1;
        if (st_t !== p_t || st_c !== p_c) fail("/WAIT low at the falling edge, and no wait state");
      end else if (st_t === p_t && st_c === p_c)
        fail("/WAIT high at the falling edge, and a wait state");
    end
    if (st_rst && !st_fl && st_t == 4'd1) begin
      if (st_c == C_INTA) n_inta = n_inta + 1;
      if (st_c == C_NMIA) n_nmi  = n_nmi + 1;
    end
  end

  always @(negedge clk) begin
    t_fall = $realtime;
    w_fall = wait_n;
    #1;
    half = 1'b1;
  end

  // ======================================================================
  // the device side: drive read data only near the real part's sample edge
  // ======================================================================
  logic [7:0] hold_v = 8'h00;

  task automatic respond();
    logic       valid, strobe;
    logic [7:0] v;
    realtime    tr, tf;
    tr = $realtime - t_rise;
    tf = $realtime - t_fall;
    valid = 1'b0;
    v = 8'h00;
    if (st_rst && !st_fl) begin
      case (st_c)
        C_M1, C_NMIA: begin       // sampled on the rise that starts T3
          if (st_t == 4'd2 && half && w_fall && tf >= HALF - 20) begin valid = 1; v = mem1[b_a]; end
          else if (st_t == 4'd3 && !half && tr <= 2.5)           begin valid = 1; v = hold_v; end
        end
        C_MR: begin               // sampled on the fall in T3
          if (st_t == 4'd3 && !half && tr >= HALF - 20)          begin valid = 1; v = mem1[b_a]; end
          else if (st_t == 4'd3 && half && tf <= 2.5)            begin valid = 1; v = hold_v; end
        end
        C_IOR: begin              // T3 is the 4th T-state
          if (st_t == 4'd4 && !half && tr >= HALF - 20)          begin valid = 1; v = port_val(b_a); end
          else if (st_t == 4'd4 && half && tf <= 2.5)            begin valid = 1; v = hold_v; end
        end
        C_INTA: begin             // sampled on the rise that starts T3, after TW2
          if (st_t == 4'd4 && half && w_fall && tf >= HALF - 20) begin valid = 1; v = VECTOR; end
          else if (st_t == 4'd5 && !half && tr <= 2.5)           begin valid = 1; v = hold_v; end
        end
        default: ;
      endcase
    end
    strobe = !b_rd_n || (!m1_n && !b_iorq_n);
    if (valid) begin
      resp_en = 1'b1; resp_d = v; hold_v = v;
    end else if (strobe) begin
      resp_en = 1'b1; resp_d = $random(seed2);
    end else begin
      resp_en = 1'b0;
    end
    if (d_drive && resp_en) fail("the module and the device drive the data bus together");
  endtask

  // every 5 ns, never on a clock edge
  initial begin
    #2.5;
    forever begin
      respond();
      #5;
    end
  end

  // ======================================================================
  // stimulus: /WAIT, /BUSREQ, /INT, /NMI
  // ======================================================================
  logic irq_on = INT_TEST;
  logic int_acked = 1'b0;
  integer nmi_left = 0;

  always @(posedge clk) begin
    #10;
    wait_n = rnd(100) >= 25;               // what the next falling edge sees
    if (int_acked) begin
      int_n = 1'b1;
      int_acked = 1'b0;
    end
  end

  always @(negedge clk) begin
    #10;
    wait_n = rnd(2);                       // noise until the next rise
    if (busrq_n) begin
      if (rnd(100) < 6) busrq_n = 1'b0;
    end else begin
      if (rnd(100) < 35) busrq_n = 1'b1;
    end
    if (irq_on) begin
      if (int_n && rnd(250) == 0) int_n = 1'b0;
      if (nmi_left > 0) begin
        nmi_left = nmi_left - 1;
        if (nmi_left == 0) nmi_n = 1'b1;
      end else if (rnd(3000) == 0) begin
        nmi_n = 1'b0;
        nmi_left = 3;
      end
    end
  end

  // ======================================================================
  // the edge table, checked at the end of each half T-state
  // ======================================================================
  // p counts half T-states from the rise that starts T1: an edge "Tn rise" is
  // p = 2(n-1), "Tn fall" is 2(n-1)+1.  A signal "from E1 to E2" is active
  // for E1 <= p < E2.  A wait state repeats its T-state and thus its p.
  function automatic logic in_rng(input integer p, input integer lo, input integer hi);
    in_rng = (p >= lo) && (p < hi);
  endfunction

  logic        q_wr_lo = 1'b0, q_mreq_lo = 1'b0, q_iorq_lo = 1'b0;
  logic [15:0] q_a;
  logic  [7:0] q_d, wd_first;
  logic        wd_seen = 1'b0;
  logic        q_drv = 1'b0;      // the last half T-state drove write data

  task automatic check_half();
    integer p;
    logic e_m1, e_mreq, e_iorq, e_rd, e_wr, e_rfsh, e_busak, e_float, run;
    logic e_drv, drv_care, wcyc;
    // A wait state lies wholly inside the span of a signal that is active at
    // the falling edge before it, so both of its halves count as that edge.
    p = st_rep ? 2 * (st_t - 1) + 1 : 2 * (st_t - 1) + half;
    run = st_rst && !st_fl;
    e_m1 = 0; e_mreq = 0; e_iorq = 0; e_rd = 0; e_wr = 0; e_rfsh = 0;
    e_drv = 0; drv_care = 1;
    wcyc = (st_c == C_MW) || (st_c == C_IOW);
    if (run) begin
      case (st_c)
        C_M1, C_NMIA: begin
          e_m1   = in_rng(p, 0, 4);                          // T1 rise to T3 rise
          e_mreq = in_rng(p, 1, 4) || in_rng(p, 5, 7);       // T1 fall to T3 rise; T3 fall to T4 fall
          e_rd   = in_rng(p, 1, 4);
          e_rfsh = in_rng(p, 4, 8);                          // T3 rise to the end of T4
        end
        C_MR: begin
          e_mreq = in_rng(p, 1, 5);                          // T1 fall to T3 fall
          e_rd   = in_rng(p, 1, 5);
        end
        C_MW: begin
          e_mreq = in_rng(p, 1, 5);
          e_wr   = in_rng(p, 3, 5);                          // T2 fall to T3 fall
          e_drv  = in_rng(p, 1, 6);                          // T1 fall to the end of T3
        end
        C_IOR: begin                                         // T3 is the 4th T-state
          e_iorq = in_rng(p, 2, 7);                          // T2 rise to T3 fall
          e_rd   = in_rng(p, 2, 7);
        end
        C_IOW: begin
          e_iorq = in_rng(p, 2, 7);
          e_wr   = in_rng(p, 2, 7);
          e_drv  = in_rng(p, 1, 8);
        end
        C_INTA: begin                                        // T1 T2 TW1 TW2 T3 T4
          e_m1   = in_rng(p, 0, 8);                          // T1 rise to T3 rise
          e_iorq = in_rng(p, 5, 8);                          // TW1 fall to T3 rise
          e_mreq = in_rng(p, 9, 11);                         // T3 fall to T4 fall
          e_rfsh = in_rng(p, 8, 12);
        end
        default: ;
      endcase
      // The first half of T1 of a write right after the data of a write may
      // keep the data on the bus; nobody else drives it then.
      if (wcyc && p == 0 && q_drv) drv_care = 0;
    end
    e_busak = st_rst && st_fl && !(half && st_rs);
    e_float = !run;

    if (m1_n     !== !e_m1)    fail($sformatf("/M1 is %b", m1_n));
    if (b_mreq_n !== !e_mreq)  fail($sformatf("/MREQ is %b", b_mreq_n));
    if (b_iorq_n !== !e_iorq)  fail($sformatf("/IORQ is %b", b_iorq_n));
    if (b_rd_n   !== !e_rd)    fail($sformatf("/RD is %b", b_rd_n));
    if (b_wr_n   !== !e_wr)    fail($sformatf("/WR is %b", b_wr_n));
    if (rfsh_n   !== !e_rfsh)  fail($sformatf("/RFSH is %b", rfsh_n));
    if (busak_n  !== !e_busak) fail($sformatf("/BUSACK is %b", busak_n));
    if (aoe_n    !== e_float)  fail($sformatf("/AOE is %b", aoe_n));
    if (coe_n    !== e_float)  fail($sformatf("/COE is %b", coe_n));
    if (drv_care && d_drive !== e_drv) fail($sformatf("DDIR (drive the data bus) is %b", d_drive));
    q_drv = e_drv;

    // the refresh address is I and R
    if (run && (((st_c == C_M1 || st_c == C_NMIA) && in_rng(p, 4, 8)) ||
                (st_c == C_INTA && in_rng(p, 8, 12))) &&
        b_a !== {dut.u_core.rI, dut.u_core.rR})
      fail($sformatf("refresh address %04h, I and R are %02h%02h",
                     b_a, dut.u_core.rI, dut.u_core.rR));

    // write data: the same byte from T1 fall to the end of T3
    if (run && e_drv) begin
      if (!wd_seen) begin wd_first = b_d; wd_seen = 1'b1; end
      else if (b_d !== wd_first) fail("write data changes during the cycle");
      if (^b_d === 1'bx) fail("write data is not valid");
    end else if (!(run && wcyc)) wd_seen = 1'b0;

    // the byte the core takes on the next rising edge: din_late in a late
    // read (memory read, I/O read), din in a fetch and an acknowledge
    if (half && st_rst && dut.u_core.latch_now &&
        ^(dut.u_core.late_cyc ? dut.c_din_late : dut.c_din) === 1'bx)
      fail($sformatf("the core takes an undefined byte: address %04h, memory %02h, bus %02h",
                     b_a, mem1[b_a], b_d));
    if (run && wcyc && p == 0) wd_seen = 1'b0;

    // the module's transactions, for the comparison with gold
    if (run && halt_n) begin
      if (st_c == C_M1 && st_t == 4'd2 && half && w_fall) note(1, 4'd1, b_a, 8'h00);
      if (st_c == C_MR  && p == 4) note(1, 4'd2, b_a, 8'h00);
      if (st_c == C_IOR && p == 6) note(1, 4'd4, b_a, 8'h00);
    end
    // memory and port writes take the data when /WR goes high
    if (q_wr_lo && b_wr_n) begin
      if (q_mreq_lo) begin
        mem1[q_a] = q_d;
        if (halt_n) note(1, 4'd3, q_a, q_d);
      end else if (q_iorq_lo) begin
        if (halt_n) note(1, 4'd5, q_a, q_d);
      end else fail("/WR without /MREQ or /IORQ");
    end
    q_wr_lo   = !b_wr_n;
    q_mreq_lo = !b_mreq_n;
    q_iorq_lo = !b_iorq_n;
    q_a       = b_a;
    q_d       = b_d;

    if (INT_TEST && st_c == C_INTA && st_t == 4'd5) int_acked = 1'b1;
  endtask

  initial begin
    #(HALF - 1);
    forever begin
      check_half();
      #(HALF);
    end
  end

  // ======================================================================
  // run, then compare
  // ======================================================================
  integer i, n, bad_mem, lo, hi, k;

  task automatic load_mem();
    // The programs read some bytes they never write (above the stack, and
    // past the end of the copied block), so all memory starts with a pattern.
    for (int i = 0; i < 65536; i = i + 1) begin
      mem0[i] = i[7:0] ^ i[15:8] ^ 8'hA5;
      mem1[i] = i[7:0] ^ i[15:8] ^ 8'hA5;
    end
    if (INT_TEST) begin
      $readmemh("build/irq_prog.hex", mem0, 0, 32767);
      $readmemh("build/irq_prog.hex", mem1, 0, 32767);
      for (int i = 16'h7E00; i < 16'h7F00; i = i + 1) begin
        mem0[i] = 8'h5B; mem1[i] = 8'h5B;
      end
      mem0[16'h7E40] = 8'h00; mem0[16'h7E41] = 8'h03;   // isr at 0300h
      mem1[16'h7E40] = 8'h00; mem1[16'h7E41] = 8'h03;
    end else begin
      $readmemh("build/busrq_prog.hex", mem0, 0, 32767);
      $readmemh("build/busrq_prog.hex", mem1, 0, 32767);
    end
  endtask

  initial begin
    load_mem();
    nlog[0] = 0; nlog[1] = 0;
    repeat (5) @(posedge clk);
    #20;
    reset_n = 1'b1;
    // gold starts on the rising edge on which the module's core leaves reset
    wait (dut.c_rst_n);
    g_rst_n = 1'b1;

    // Resets in the middle of the run.  Only the last one restarts gold and
    // the comparison; the ones before it test the restart of the module.
    if (RESET_TEST) begin
      for (k = 0; k < 4; k = k + 1) begin
        repeat (100 + rnd(400)) @(posedge clk);
        #(1 + rnd(2 * HALF - 2));
        reset_n = 1'b0;
        if (k == 3) g_rst_n = 1'b0;
        // The core takes an NMI if /NMI is low when /RESET goes high, before
        // the program clears its NMI count.  Thus release /INT and /NMI
        // during a reset and for the start of the program.
        irq_on = 1'b0; int_n = 1'b1; nmi_n = 1'b1; nmi_left = 0;
        repeat (3 + rnd(4)) @(posedge clk);
        #(1 + rnd(2 * HALF - 2));
        if (k == 3) begin
          load_mem();
          nlog[0] = 0; nlog[1] = 0;
          n_inta = 0; n_nmi = 0;
        end
        reset_n = 1'b1;
        wait (dut.c_rst_n);
        if (k == 3) g_rst_n = 1'b1;
        repeat (200) @(posedge clk);
        irq_on = INT_TEST;
      end
    end

    fork
      begin
        wait (!g_halt_n);
        if (INT_TEST) wait (mem1[16'h9200] == 8'h55 || mem1[16'h9201] == 8'hAA);
        irq_on = 1'b0;
        wait (!halt_n);
        repeat (300) @(posedge clk);    // bus requests during HALT, too
      end
      begin
        repeat (INT_TEST ? 2000000 : 400000) @(posedge clk);
        fail("timeout: the two cores did not both reach HALT");
      end
    join_any
    disable fork;

    if (!INT_TEST) begin
      if (nlog[0] != nlog[1])
        fail($sformatf("gold made %0d bus cycles, the module %0d", nlog[0], nlog[1]));
      n = (nlog[0] < nlog[1]) ? nlog[0] : nlog[1];
      if (n > LOGN) n = LOGN;
      for (i = 0; i < n; i = i + 1)
        if (tlog[0][i] !== tlog[1][i]) begin
          $display("  bus cycle %0d: gold %07h module %07h", i, tlog[0][i], tlog[1][i]);
          fail("bus cycles differ");
          i = n;
        end
      lo = 16'h8000; hi = 16'hFFFF;
    end else begin
      lo = 16'h9000; hi = 16'h9300;
      if (mem1[16'h9201] === 8'hAA) fail("an acknowledge read a wrong vector");
      if (mem1[16'h9300] !== n_inta[7:0])
        fail($sformatf("%0d acknowledges on the bus, the handler counted %0d",
                       n_inta, mem1[16'h9300]));
      if (mem1[16'h9301] !== n_nmi[7:0])
        fail($sformatf("%0d NMI responses on the bus, the handler counted %0d",
                       n_nmi, mem1[16'h9301]));
      if (n_inta < 20) fail("too few interrupts to mean anything");
    end

    bad_mem = 0;
    for (i = lo; i < hi; i = i + 1)
      if (mem0[i] !== mem1[i]) bad_mem = bad_mem + 1;
    if (bad_mem) fail($sformatf("%0d bytes of memory differ", bad_mem));
    if ({gold.rB, gold.rC, gold.rD, gold.rE, gold.rH, gold.rL,
         gold.rIX, gold.rIY, gold.rSP} !==
        {dut.u_core.rB, dut.u_core.rC, dut.u_core.rD, dut.u_core.rE,
         dut.u_core.rH, dut.u_core.rL, dut.u_core.rIX, dut.u_core.rIY, dut.u_core.rSP})
      fail("registers differ");
    if (!INT_TEST && {gold.rA, gold.rF, gold.rPC, gold.rWZ} !==
                     {dut.u_core.rA, dut.u_core.rF, dut.u_core.rPC, dut.u_core.rWZ})
      fail("A, F, PC or WZ differ");
    if (mem1[16'h9200] !== 8'h55) fail("the program did not reach its end");
    if (holds < 50) fail("too few bus holds to mean anything");

    $display("tb_pins INT_TEST=%0d RESET_TEST=%0d at %0d MHz: %0d bus cycles, %0d T-states, %0d wait states, %0d T-states held, %0d acknowledges, %0d NMI, %0d failures",
             INT_TEST, RESET_TEST, 500 / HALF, nlog[1], tstates, waits, holds, n_inta, n_nmi, fails);
    if (fails == 0) $display("PASS"); else $display("FAIL");
    $finish;
  end

endmodule
