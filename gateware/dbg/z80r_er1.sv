// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The ECP5 user register ER1 as the TAP ports of z80fpga's dbg_jtag_link,
// which were made for the Xilinx BSCANE2 (docs/debugger.md, item 2).
//
// The inputs are the outputs of the ECP5 JTAGG primitive (z80r_jtagg.sv in a
// build; a TAP model in a test bench):
//
//   jce1     high in Capture-DR and Shift-DR while ER1 (0x32) is the instruction
//   jshift   high in Shift-DR
//   jupdate  high in Update-DR, whatever the instruction
//   jrstn    low in Test-Logic-Reset
//
// BSCANE2 gives SEL for the whole of a DR scan of its instruction.  JTAGG has
// no such output, and its JUPDATE is not limited to ER1.  So `er1_scan` is set
// on the TCK rising edge that leaves Capture-DR with JCE1 high, and cleared on
// the edge that leaves Update-DR: the update of that scan is the only update
// that the link sees.  The levels are those of the TAP state, sampled on the
// rising edge of TCK, as dbg_jtag_link samples the BSCANE2 outputs.
//
// CAUTION: the JTAGG behaviour above is from the Lattice description of the
// primitive, not from a measurement.  Check it in the ECP5 sysCONFIG guide and
// on the first board (docs/debugger.md).

module z80r_er1 (
    // from JTAGG
    input  logic jtck,
    input  logic jtdi,
    input  logic jce1,
    input  logic jshift,
    input  logic jupdate,
    input  logic jrstn,
    output logic jtdo1,
    // to dbg_jtag_link
    output logic tck,
    output logic sel,
    output logic capture,
    output logic shift,
    output logic update,
    output logic tdi,
    output logic reset,
    input  logic tdo
);

  logic er1_scan = 1'b0;

  always_ff @(posedge jtck) begin
    if (!jrstn)                      er1_scan <= 1'b0;
    else if (jce1 && !jshift)        er1_scan <= 1'b1;   // leaving Capture-DR
    else if (jupdate)                er1_scan <= 1'b0;   // leaving Update-DR
  end

  assign tck     = jtck;
  assign tdi     = jtdi;
  assign reset   = !jrstn;
  assign capture = jce1 && !jshift;
  assign shift   = jce1 && jshift;
  assign update  = jupdate && er1_scan;
  assign sel     = jce1 || update;
  assign jtdo1   = tdo;

endmodule
