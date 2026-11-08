// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The DRAM side of memory mode 2 (gateware/bus/z80r_mem2.sv), on the clock of
// the LiteDRAM core: the init sequencer (z80r_dram_init.sv) first, then the
// entries of the FIFO from the bus side, one at a time, on the native port:
//
//   {1, addr, data}  write one byte: the native word BASE + addr[19:4], with
//                    the byte enable of addr[3:0]
//   {0, addr, -}     read the native word BASE + addr[19:4]; the 16 bytes go
//                    to line_data, and line_t toggles one clock later
//
// The boot copy (z80r_boot.sv, on clk25) writes the ROM image through a
// second FIFO (b_ ports); its bytes go before the entries of the bus side
// (the core is in reset during the copy anyway), as byte writes.
//
// `ready` is high when the init is done with no error; the bus side holds the
// core in reset until then, and the boot copy starts then.

module z80r_mem2_dram #(
    parameter              PROG      = "init.memh",
    parameter int          NSTEPS    = 64,
    parameter int          MODULES   = 2,
    parameter logic [23:0] BASE      = 24'h000000,   // native word of address 0
    parameter logic [23:0] TEST_ADDR = 24'h010000    // the leveling test word
) (
    input  logic         clk,
    input  logic         rst,
    // the FIFO from the bus side
    input  logic  [28:0] req_data,
    input  logic         req_valid,
    output logic         req_pop,
    output logic [127:0] line_data,
    output logic         line_t,
    output logic         ready,
    output logic         error,
    // the boot copy, on bclk (clk25)
    input  logic         bclk,
    input  logic         b_we,
    input  logic  [19:0] b_addr,
    input  logic   [7:0] b_data,
    output logic         b_full,
    // the control bus of the core
    output logic         wb_cyc,
    output logic         wb_stb,
    output logic         wb_we,
    output logic  [29:0] wb_adr,
    output logic  [31:0] wb_dat_w,
    input  logic         wb_ack,
    input  logic  [31:0] wb_dat_r,
    // the native port of the core
    output logic         cmd_valid,
    output logic         cmd_we,
    output logic  [23:0] cmd_addr,
    input  logic         cmd_ready,
    output logic         wdata_valid,
    output logic [127:0] wdata,
    output logic  [15:0] wdata_we,
    input  logic         wdata_ready,
    input  logic         rdata_valid,
    input  logic [127:0] rdata,
    output logic [5*MODULES-1:0] lvl_result
);

  // ---------------------------------------------------------------- the init
  logic         s_busy, s_done, s_err;
  logic         s_cvalid, s_cwe, s_wvalid;
  logic  [23:0] s_caddr;
  logic [127:0] s_wdata;
  logic  [15:0] s_wwe;
  z80r_dram_init #(.PROG (PROG), .NSTEPS (NSTEPS), .MODULES (MODULES),
                   .TEST_ADDR (TEST_ADDR)) u_init (
      .clk (clk), .rst (rst),
      .wb_cyc (wb_cyc), .wb_stb (wb_stb), .wb_we (wb_we), .wb_adr (wb_adr),
      .wb_dat_w (wb_dat_w), .wb_ack (wb_ack), .wb_dat_r (wb_dat_r),
      .cmd_valid (s_cvalid), .cmd_we (s_cwe), .cmd_addr (s_caddr), .cmd_ready (cmd_ready),
      .wdata_valid (s_wvalid), .wdata (s_wdata), .wdata_we (s_wwe), .wdata_ready (wdata_ready),
      .rdata_valid (rdata_valid), .rdata (rdata),
      .busy (s_busy), .done (s_done), .error (s_err), .lvl_result (lvl_result)
  );
  // a register: `ready` crosses to the bus clocks (two synchronizers in
  // z80r_bus), and a decode of the state of z80r_dram_init can glitch
  always_ff @(posedge clk) ready <= !rst && s_done && !s_err;
  assign error = s_err;

  // ---------------------------------------------------------------- the FIFOs
  logic [27:0] b_entry;
  logic        b_valid, b_pop;
  z80r_afifo #(.W (28), .DEPTH (16)) u_bfifo (
      .wclk (bclk), .wrst (1'b0), .wpush (b_we), .wdata ({b_addr, b_data}), .wfull (b_full),
      .rclk (clk), .rrst (rst), .rpop (b_pop), .rdata (b_entry), .rvalid (b_valid)
  );
  typedef enum logic [2:0] {M_IDLE, M_WCMD, M_WDATA, M_RCMD, M_RDATA, M_TOGGLE} mstate_t;
  mstate_t     ms = M_IDLE;
  logic [28:0] e = '0;
  logic        m_cvalid = 1'b0, m_cwe = 1'b0, m_wvalid = 1'b0, lt = 1'b0;
  logic [127:0] ld = '0;

  always_ff @(posedge clk) begin
    if (rst) begin
      ms <= M_IDLE;  m_cvalid <= 1'b0;  m_wvalid <= 1'b0;
    end else case (ms)
      M_IDLE: if (ready && b_valid) begin
        e <= {1'b1, b_entry};
        m_cvalid <= 1'b1;  m_cwe <= 1'b1;  ms <= M_WCMD;
      end else if (ready && req_valid) begin
        e <= req_data;
        m_cvalid <= 1'b1;  m_cwe <= req_data[28];
        if (req_data[28]) ms <= M_WCMD; else ms <= M_RCMD;
      end
      M_WCMD: if (cmd_ready) begin m_cvalid <= 1'b0; m_wvalid <= 1'b1; ms <= M_WDATA; end
      M_WDATA: if (wdata_ready) begin m_wvalid <= 1'b0; ms <= M_IDLE; end
      M_RCMD: if (cmd_ready) begin m_cvalid <= 1'b0; ms <= M_RDATA; end
      M_RDATA: if (rdata_valid) begin ld <= rdata; ms <= M_TOGGLE; end
      M_TOGGLE: begin lt <= !lt; ms <= M_IDLE; end
      default: ms <= M_IDLE;
    endcase
  end
  assign b_pop     = (ms == M_IDLE) && ready && b_valid;
  assign req_pop   = (ms == M_IDLE) && ready && req_valid && !b_valid;
  assign line_data = ld;
  assign line_t    = lt;

  // ---------------------------------------------------------------- the port
  logic [23:0] m_addr;
  assign m_addr      = BASE + {4'h0, e[27:12]};
  assign cmd_valid   = s_busy ? s_cvalid : m_cvalid;
  assign cmd_we      = s_busy ? s_cwe : m_cwe;
  assign cmd_addr    = s_busy ? s_caddr : m_addr;
  assign wdata_valid = s_busy ? s_wvalid : m_wvalid;
  assign wdata       = s_busy ? s_wdata : {16{e[7:0]}};
  assign wdata_we    = s_busy ? s_wwe : (16'h1 << e[11:8]);

endmodule
