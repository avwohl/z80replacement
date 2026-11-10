// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// A behavioural model of the ISSI IS62WV20488FBLL-45BLI (2M x 8, 45 ns) for
// the test benches.  The board has the IS61WV20488FBLL-10BLI (10 ns, one
// chip select) since 10 November 2026; the 45 ns timing of the model is the
// slower case, so a test that passes here has margin on the IS61.  The model
// has CE# only.
//
// Read: the data pins stay at the old value for tOHA after an address change,
// then are X until tAA after the address change, tACE after CE# low and tDOE
// after OE# low, whichever is last; they leave high impedance tLZOE after OE#
// low and return to it tHZOE after OE# or CE# high.
//
// Write (CE# low, /WE low then high): the model checks at the rise of /WE the
// width of /WE (tPWE), the time from the last change of the address (tAW) and
// of CE# (tSCE), the setup of the data (tSD), that the data has no X, and it
// checks that the address does not change while /WE is low, that CE# does not
// rise while /WE is low, and the holds tHA and tHD.  Any pulse of CE#, OE# or
// /WE, or any change of the address while CE# is low, that follows another
// change of the same signal within MINPULSE is a glitch.
//
// Two drivers: `fpga_drv` (the bench ties it to the output enable of the
// controller) high while the model drives the data pins is an error.
//
// The pins have a delay: PD_OUT from the FPGA ball to the chip, PD_IN from the
// chip to the ball.  The chip sees the delayed pins; the checks use them.
// PD_WE_SKEW is added to the delay of /WE.
//
// `errors` counts the errors.  The memory is X until written.

`timescale 1ns/100ps

module sram_model #(
    parameter real PD_OUT     = 8.0,
    parameter real PD_IN      = 5.0,
    parameter real PD_WE_SKEW = 0.0,
    parameter real MINPULSE   = 10.0,
    parameter real tAA   = 45.0, tACE = 45.0, tDOE = 20.0, tOHA = 10.0,
    parameter real tHZOE = 15.0, tLZOE = 5.0,
    parameter real tPWE  = 35.0, tSCE = 35.0, tAW = 35.0,
    parameter real tSA   = 0.0,  tHA = 0.0,   tSD = 25.0, tHD = 0.0
) (
    input  wire [20:0] a,
    inout  wire  [7:0] d,
    input  wire        ce_n,
    input  wire        oe_n,
    input  wire        we_n,
    input  wire        fpga_drv
);

  reg [7:0] mem [0:2097151];
  integer   errors = 0;
  reg       armed  = 1'b0;
  initial begin #100; armed = 1'b1; end

  task automatic err(input string what);
    errors = errors + 1;
    if (errors <= 10) $display("  SRAM MODEL at %0t: %0s", $time, what);
  endtask

  // the pins as the chip sees them: a transport delay
  reg [20:0] a_d  = 'x;
  reg  [7:0] w_d  = 'x;
  reg        ce_d = 1'bx, oe_d = 1'bx, we_d = 1'bx, drv_d = 1'b0;
  always @(a)        a_d   <= #(PD_OUT) a;
  always @(d)        w_d   <= #(PD_OUT) d;
  always @(ce_n)     ce_d  <= #(PD_OUT) ce_n;
  always @(oe_n)     oe_d  <= #(PD_OUT) oe_n;
  always @(we_n)     we_d  <= #(PD_OUT + PD_WE_SKEW) we_n;
  always @(fpga_drv) drv_d <= #(PD_OUT) fpga_drv;
  // the pins that never change after time 0 still reach the chip
  initial begin
    #1;
    a_d <= #(PD_OUT) a;  w_d <= #(PD_OUT) d;  ce_d <= #(PD_OUT) ce_n;
    oe_d <= #(PD_OUT) oe_n;  we_d <= #(PD_OUT + PD_WE_SKEW) we_n;
    drv_d <= #(PD_OUT) fpga_drv;
  end

  // ------------------------------------------------------------- the read
  reg [7:0] m_q  = 8'hxx;
  reg       m_en = 1'b0;
  reg [7:0] d_o;
  initial d_o = 8'hzz;
  always @(m_q or m_en) d_o <= #(PD_IN) (m_en ? m_q : 8'hzz);
  assign d = d_o;

  integer gen = 0;
  real t_a = 0.0, t_ce = 0.0, t_oe = 0.0, t_we = 0.0, t_w = 0.0;
  reg [20:0] a_p = 'x;
  reg        ce_p = 1'bx, oe_p = 1'bx, we_p = 1'bx;

  // kind 0: output on, X; 1: X; 2: data of the address; 3: high impedance
  task automatic at(input integer my, input real dt, input integer kind);
    #(dt);
    if (my == gen) begin
      case (kind)
        0: begin m_en = 1'b1;  m_q = 8'hxx; end
        1: m_q = 8'hxx;
        2: begin m_en = 1'b1;  m_q = mem[a_d]; end
        default: m_en = 1'b0;
      endcase
    end
  endtask

  always @(a_d or ce_d or oe_d or we_d) begin : rd
    real now, t_valid, tv;
    integer my;
    reg a_chg;
    now = $realtime;
    gen = gen + 1;  my = gen;
    a_chg = (a_d !== a_p);
    if (a_chg) t_a = now;
    if (ce_d === 1'b0 && ce_p !== 1'b0) t_ce = now;
    if (oe_d === 1'b0 && oe_p !== 1'b0) t_oe = now;
    a_p = a_d;  ce_p = ce_d;  oe_p = oe_d;  we_p = we_d;
    if (ce_d === 1'b0 && oe_d === 1'b0 && we_d === 1'b1) begin
      t_valid = t_a + tAA;
      tv = t_ce + tACE;  if (tv > t_valid) t_valid = tv;
      tv = t_oe + tDOE;  if (tv > t_valid) t_valid = tv;
      if (!m_en) fork at(my, tLZOE, 0); join_none
      else if (a_chg) fork at(my, tOHA, 1); join_none
      if (t_valid > now) fork at(my, t_valid - now, 2); join_none
      else begin m_en = 1'b1;  m_q = mem[a_d]; end
    end else if (m_en) begin
      fork at(my, tHZOE, 3); join_none
    end
  end

  // ------------------------------------------------------------- the write
  real t_ac = 0.0, t_dc = 0.0, t_cf = 0.0, t_wf = 0.0, t_wr = -1000.0;
  real t_ce_e = -1000.0, t_oe_e = -1000.0, t_we_e = -1000.0;
  reg  wlow = 1'b0;

  always @(ce_d) if (armed) begin
    if ($realtime - t_ce_e < MINPULSE) err("glitch on CE#");
    t_ce_e = $realtime;
    if (ce_d === 1'b0) t_cf = $realtime;
    if (ce_d === 1'b1 && wlow) err("CE# rose while /WE is low");
  end
  always @(oe_d) if (armed) begin
    if ($realtime - t_oe_e < MINPULSE) err("glitch on OE#");
    t_oe_e = $realtime;
  end
  always @(a_d) if (armed) begin
    if (ce_d === 1'b0 && $realtime - t_ac < MINPULSE) err("glitch on the address");
    if (ce_d === 1'b0 && wlow) err("address changed while /WE is low");
    if (ce_d === 1'b0 && $realtime - t_wr < tHA) err("address hold after /WE (tHA)");
    t_ac = $realtime;
  end
  always @(w_d) if (armed) begin
    if (ce_d === 1'b0 && wlow === 1'b0 && $realtime - t_wr < tHD) err("data hold after /WE (tHD)");
    t_dc = $realtime;
  end
  always @(we_d) if (armed) begin
    if ($realtime - t_we_e < MINPULSE && ce_d === 1'b0) err("glitch on /WE");
    t_we_e = $realtime;
    if (we_d === 1'b0 && ce_d === 1'b0) begin
      wlow = 1'b1;  t_wf = $realtime;
      if ($realtime - t_ac < tSA) err("address setup before /WE (tSA)");
    end else if (we_d === 1'b1 && wlow) begin
      wlow = 1'b0;
      if ($realtime - t_wf < tPWE) err($sformatf("/WE low %0.1f ns, tPWE is %0.1f", $realtime - t_wf, tPWE));
      if ($realtime - t_ac < tAW) err("address valid before the end of the write (tAW)");
      if ($realtime - t_cf < tSCE) err("CE# low before the end of the write (tSCE)");
      if ($realtime - t_dc < tSD) err($sformatf("data setup %0.1f ns, tSD is %0.1f", $realtime - t_dc, tSD));
      if (^w_d === 1'bx) err("write of X or Z data");
      else mem[a_d] = w_d;
      t_wr = $realtime;
    end else wlow = 1'b0;
  end

  // ------------------------------------------------------------ two drivers
  always @(drv_d or m_en) if (armed && drv_d === 1'b1 && m_en)
    err("two drivers on the data bus (FPGA and SRAM)");

endmodule
