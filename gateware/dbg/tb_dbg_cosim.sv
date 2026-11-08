// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The debug path of the module as a co-simulation server for z80fpga's
// bridge (tools/z80dbg_bridge.py --vvp-jtag), docs/debugger.md, Tests item 1.
// The RTL is the one of tb_dbg.sv: z80r_bus with DEBUG = 1, the debug unit on
// ER1, a model of the JTAGG outputs, and a bus model with memory, ports and a
// random /WAIT.  The program is dbg_prog.z80.
//
// The line protocol is the one of z80fpga's sim/tb_debug_cosim.sv in its
// JTAG build:
//   J w0 w1 ...   one DR scan of ER1 per word (hex, {reserved, HV, byte});
//                 answer "JR r0 r1 ..." ({RJ, FV, byte}, 3 hex digits each)
//   X             a TAP reset (JRSTN low); answer "XR"
//   R n           run n bus clocks (decimal); answer "RECV" (no bytes: the
//                 link has no serial pair)
//   S ...         answer "ERR S needs the serial build"
//   B aaaa n      bus memory: n bytes (hex) from address aaaa (hex); answer
//                 "BR f b0 b1 ...", f = the faults of the overlay so far (a
//                 /MREQ or a /WR on the bus for an internal page), in decimal
//   Q             stop
// Time stands still between commands.  The bus clock is 1 MHz, as the
// bridge's VvpJtagTransport.CLOCK_HZ assumes; TCK is about 6 MHz.
//
// The bench holds /INT and /NMI high.  The bus model has 64 KB of RAM, with
// dbg_prog.z80 at 0000H, and a bank latch on port 78h: bank 85h shows a
// second 32 KB (`alt`, 85H at every byte) in the low half, for `monitor bank`.
//
// OVL_MAP not 0 builds the module with memory mode 1 (z80r_ovl.sv, 16 KB of
// block RAM, read-only pages OVL_RO).  The bus memory of the internal pages
// then holds 76H, so a read that goes to the bus shows.
//
// MEM2 = 1 builds the module with memory mode 2 (z80r_mem2.sv): the DRAM side
// (gateware/ddr/z80r_mem2_dram.sv, the init program with short delays) and
// the LiteDRAM simulation core, all of the DRAM filled with 00H.  The B
// command then counts as a fault each /MREQ on the bus that is not a refresh.
//
// The bridge starts vvp in the z80fpga folder, so the build gives the folder
// of this bench as DBG_DIR (an absolute path), and every file name below
// starts with it.

`ifndef DBG_DIR
`define DBG_DIR "."
`endif

`timescale 1ns/100ps

module tb_dbg_cosim #(
    parameter int  HALF = 500,          // half a bus clock in ns: 1 MHz
    parameter real TCKH = 83.0,         // half a TCK period in ns
    parameter logic [15:0] OVL_MAP = 16'h0000,
    parameter logic [15:0] OVL_RO  = 16'h0000,
    parameter bit          MEM2    = 1'b0
);

  logic clk = 1'b0;
  always #(HALF) clk = ~clk;

  integer seed = 32'h0C05;

  // --------------------------------------------------------------- the module
  logic reset_n = 1'b0, wait_n = 1'b1;
  wire [15:0] a;
  wire  [7:0] d_out;
  wire        d_drive, mreq_n, iorq_n, rd_n, wr_n, m1_n, rfsh_n, halt_n, busak_n;
  wire        aoe_n, coe_n, stopped;
  logic       jtck = 1'b0, jtdi = 1'b0, jce1 = 1'b0, jshift = 1'b0;
  logic       jupdate = 1'b0, jrstn = 1'b1;
  wire        jtdo1;

  logic [7:0] mem [0:65535];
  logic [7:0] resp;
  logic       resp_en;
  wire  [7:0] b_d      = d_drive ? d_out : (resp_en ? resp : 8'hzz);
  wire [15:0] b_a      = aoe_n ? 16'hzzzz : a;
  wire        b_mreq_n = coe_n ? 1'b1 : mreq_n;
  wire        b_iorq_n = coe_n ? 1'b1 : iorq_n;
  wire        b_rd_n   = coe_n ? 1'b1 : rd_n;
  wire        b_wr_n   = coe_n ? 1'b1 : wr_n;

  // memory mode 2: the DRAM side and the DRAM model
  logic        dclk, drst, m2_ready, m2_req_valid, m2_req_pop, m2_line_t;
  logic [28:0] m2_req_data;
  logic [127:0] m2_line_data;
  generate
    if (MEM2) begin : g_dram
      logic sclk = 1'b0;
      always #10.4 sclk = ~sclk;          // 48 MHz
      logic        wb_cyc, wb_stb, wb_we, wb_ack, wb_err, cvalid, cwe, cready;
      logic        wvalid, wready, rvalid, init_done, init_error;
      logic [29:0] wb_adr;
      logic [31:0] wb_dw, wb_dr;
      logic [23:0] caddr;
      logic [127:0] wdat, rdat;
      logic [15:0] wwe;
      z80r_mem2_dram #(.PROG ({`DBG_DIR, "/../ddr/build/init_sim_fast.memh"}), .NSTEPS (64)) u_side (
          .clk (dclk), .rst (drst), .req_data (m2_req_data), .req_valid (m2_req_valid),
          .req_pop (m2_req_pop), .line_data (m2_line_data), .line_t (m2_line_t),
          .ready (m2_ready), .error (),
          .bclk (1'b0), .b_we (1'b0), .b_addr (20'h0), .b_data (8'h00), .b_full (),
          .wb_cyc (wb_cyc), .wb_stb (wb_stb), .wb_we (wb_we), .wb_adr (wb_adr),
          .wb_dat_w (wb_dw), .wb_ack (wb_ack), .wb_dat_r (wb_dr),
          .cmd_valid (cvalid), .cmd_we (cwe), .cmd_addr (caddr), .cmd_ready (cready),
          .wdata_valid (wvalid), .wdata (wdat), .wdata_we (wwe), .wdata_ready (wready),
          .rdata_valid (rvalid), .rdata (rdat), .lvl_result ()
      );
      litedram_sim u_ram (
          .clk (sclk), .init_done (init_done), .init_error (init_error), .sim_trace (1'b0),
          .user_clk (dclk), .user_rst (drst),
          .user_port_z80_cmd_addr (caddr), .user_port_z80_cmd_ready (cready),
          .user_port_z80_cmd_valid (cvalid), .user_port_z80_cmd_we (cwe),
          .user_port_z80_rdata_data (rdat), .user_port_z80_rdata_ready (1'b1),
          .user_port_z80_rdata_valid (rvalid),
          .user_port_z80_wdata_data (wdat), .user_port_z80_wdata_ready (wready),
          .user_port_z80_wdata_valid (wvalid), .user_port_z80_wdata_we (wwe),
          .wb_ctrl_ack (wb_ack), .wb_ctrl_adr (wb_adr), .wb_ctrl_bte (2'b00), .wb_ctrl_cti (3'b000),
          .wb_ctrl_cyc (wb_cyc), .wb_ctrl_dat_r (wb_dr), .wb_ctrl_dat_w (wb_dw),
          .wb_ctrl_err (wb_err), .wb_ctrl_sel (4'hF), .wb_ctrl_stb (wb_stb), .wb_ctrl_we (wb_we)
      );
      // the DRAM: 00H everywhere (the 1 MB of mode 2 is native words 0 to FFFFh)
      initial begin
        #1;
        for (int w = 0; w < 65536; w++) begin
          logic [15:0] i;
          i = {w[16:10], w[6:0]};
          case (w[9:7])
            3'd0: u_ram.mem[i]   = '0;
            3'd1: u_ram.mem_1[i] = '0;
            3'd2: u_ram.mem_2[i] = '0;
            3'd3: u_ram.mem_3[i] = '0;
            3'd4: u_ram.mem_4[i] = '0;
            3'd5: u_ram.mem_5[i] = '0;
            3'd6: u_ram.mem_6[i] = '0;
            3'd7: u_ram.mem_7[i] = '0;
          endcase
        end
      end
    end else begin : g_nodram
      assign dclk = 1'b0;  assign drst = 1'b1;  assign m2_ready = 1'b0;
      assign m2_req_pop = 1'b0;  assign m2_line_data = '0;  assign m2_line_t = 1'b0;
    end
  endgenerate

  z80r_bus #(.DEBUG (1'b1), .DBG_TIMEOUT_CLKS (20_000),
             .OVL_MAP (OVL_MAP), .OVL_RO (OVL_RO), .OVL_KB (16), .MEM2 (MEM2)) dut (
      .clk (clk), .reset_n (reset_n), .wait_n (wait_n), .int_n (1'b1),
      .nmi_n (1'b1), .busrq_n (1'b1), .d_in (b_d), .a (a), .d_out (d_out),
      .d_drive (d_drive), .mreq_n (mreq_n), .iorq_n (iorq_n), .rd_n (rd_n),
      .wr_n (wr_n), .m1_n (m1_n), .rfsh_n (rfsh_n), .halt_n (halt_n),
      .busak_n (busak_n), .aoe_n (aoe_n), .coe_n (coe_n),
      .jt_tck (jtck), .jt_tdi (jtdi), .jt_ce1 (jce1), .jt_shift (jshift),
      .jt_update (jupdate), .jt_rstn (jrstn), .jt_tdo1 (jtdo1),
      .dbg_stopped (stopped),
      .clk25 (1'b0), .uart_rx (1'b1), .uart_tx (),
      .fl_cs_n (), .fl_sck (), .fl_mosi (), .fl_miso (1'b1), .boot_ok (),
      .dclk (dclk), .drst (drst), .m2_req_data (m2_req_data), .m2_req_valid (m2_req_valid),
      .m2_req_pop (m2_req_pop), .m2_line_data (m2_line_data), .m2_line_t (m2_line_t),
      .m2_ready (m2_ready), .b2_we (), .b2_addr (), .b2_data (), .b2_full (1'b0)
  );
  defparam dut.u_core.UCODE_MEM = {`DBG_DIR, "/z80_ucode.mem"};
  defparam dut.u_core.DISP_MEM  = {`DBG_DIR, "/z80_dispatch.mem"};

  // ------------------------------------------------------------ the bus model
  logic [7:0] latch78 = 8'h00;
  logic [7:0] alt [0:32767];
  function automatic logic alt_sel(input logic [15:0] at);
    return latch78 == 8'h85 && !at[15];
  endfunction

  always_comb begin
    resp_en = 1'b0;
    resp    = 8'h00;
    if (!b_rd_n && !b_mreq_n)      begin resp_en = 1'b1; resp = alt_sel(b_a) ? alt[b_a[14:0]] : mem[b_a]; end
    else if (!b_rd_n && !b_iorq_n) begin resp_en = 1'b1; resp = 8'hA5;    end
    else if (!m1_n && !b_iorq_n)   begin resp_en = 1'b1; resp = 8'hFF;    end
  end

  logic [15:0] la;  logic [7:0] ld;  logic lm = 1'b0, li = 1'b0;
  always @(posedge clk) if (!b_wr_n) begin la = b_a; ld = b_d; lm = !b_mreq_n; li = !b_iorq_n; end
  always @(posedge b_wr_n) if (reset_n) begin
    if (lm) begin if (alt_sel(la)) alt[la[14:0]] = ld; else mem[la] = ld; end
    else if (li && la[7:0] == 8'h78) latch78 = ld;
  end

  always @(posedge clk) begin #10; wait_n = ($random(seed) & 3) != 0; end

  // the faults of the overlay: the bus must not see a cycle of an internal page
  integer ovl_faults = 0;
  always @(negedge b_mreq_n) #1 if (reset_n && rfsh_n && (MEM2 || OVL_MAP[b_a[15:12]]))
    ovl_faults = ovl_faults + 1;
  always @(negedge b_wr_n) #1 if (reset_n && b_mreq_n && b_iorq_n)
    ovl_faults = ovl_faults + 1;


  // ----------------------------------------------------------------- the TAP
  task automatic tck_cycle(input logic ce1, input logic shf, input logic upd,
                           input logic di, output logic dout);
    jce1 = ce1;  jshift = shf;  jupdate = upd;  jtdi = di;
    #(TCKH);
    dout = jtdo1;
    jtck = 1'b1;
    #(TCKH);
    jtck = 1'b0;
  endtask

  task automatic scan(input logic [9:0] wi, output logic [9:0] wo);
    logic b;
    tck_cycle(0, 0, 0, 0, b);           // Select-DR-Scan
    tck_cycle(1, 0, 0, 0, b);           // Capture-DR
    for (int i = 0; i < 10; i++) begin
      tck_cycle(1, 1, 0, wi[i], b);     // Shift-DR
      wo[i] = b;
    end
    tck_cycle(0, 0, 0, 0, b);           // Exit1-DR
    tck_cycle(0, 0, 1, 0, b);           // Update-DR
    tck_cycle(0, 0, 0, 0, b);           // Run-Test/Idle
  endtask

  task automatic tap_reset;
    logic b;
    jrstn = 1'b0;
    for (int i = 0; i < 5; i++) tck_cycle(0, 0, 0, 0, b);
    jrstn = 1'b1;
  endtask

  // ------------------------------------------------------------ the commands
  function automatic integer hexval(input integer c);
    if (c >= "0" && c <= "9")      return c - "0";
    else if (c >= "a" && c <= "f") return c - "a" + 10;
    else if (c >= "A" && c <= "F") return c - "A" + 10;
    else                           return -1;
  endfunction

  integer fd, ch, val, have, nw;
  logic [9:0] jw [0:4095];
  logic [9:0] jr [0:4095];
  logic [7:0] cmd;

  // two hex numbers from the rest of a command line
  integer bn [0:1];
  task automatic read_hex2;
    int k;
    k = 0;
    bn[0] = 0;  bn[1] = 0;
    ch = $fgetc(fd);
    while (ch != "\n" && ch != -1) begin
      if (hexval(ch) >= 0) begin
        val = 0;
        while (hexval(ch) >= 0) begin val = val * 16 + hexval(ch); ch = $fgetc(fd); end
        if (k < 2) bn[k] = val;
        k = k + 1;
      end else ch = $fgetc(fd);
    end
  endtask

  initial begin
    for (int i = 0; i < 65536; i++) mem[i] = OVL_MAP[i[15:12]] ? 8'h76 : 8'h00;
    for (int i = 0; i < 32768; i++) alt[i] = 8'h85;
    $readmemh({`DBG_DIR, "/build/dbg_prog.hex"}, mem, 0, 32767);
    fd = 32'h8000_0000;                 // standard input (also on Windows vvp)
    repeat (5) @(posedge clk);
    #20 reset_n = 1'b1;
    tap_reset;
    repeat (50) @(posedge clk);
    $write("READY\n");
    $fflush();
    forever begin
      ch = $fgetc(fd);
      while (ch == " " || ch == "\n" || ch == "\r") ch = $fgetc(fd);
      if (ch == -1 || ch == "Q") $finish;
      cmd = ch;
      if (cmd == "J" || cmd == "X" || cmd == "S") begin
        nw = 0;
        ch = $fgetc(fd);
        while (ch != "\n" && ch != -1) begin
          while (ch == " " || ch == "\r") ch = $fgetc(fd);
          have = 0; val = 0;
          while (hexval(ch) >= 0) begin
            val = val * 16 + hexval(ch);
            have = 1;
            ch = $fgetc(fd);
          end
          if (have) begin
            if (nw < 4096) jw[nw] = val[9:0];
            nw = nw + 1;
          end else if (ch != "\n" && ch != -1) ch = $fgetc(fd);
        end
        if (cmd == "J") begin
          for (int i = 0; i < nw && i < 4096; i++) scan(jw[i], jr[i]);
          $write("JR");
          for (int i = 0; i < nw && i < 4096; i++) $write(" %03x", jr[i]);
          $write("\n");
        end else if (cmd == "X") begin
          tap_reset;
          $write("XR\n");
        end else begin
          $write("ERR S needs the serial build\n");
        end
        $fflush();
      end else if (cmd == "B") begin
        read_hex2;
        $write("BR %0d", ovl_faults);
        for (int i = 0; i < bn[1]; i++) $write(" %02x", mem[(bn[0] + i) & 16'hFFFF]);
        $write("\n");
        $fflush();
      end else if (cmd == "R") begin
        val = 0;
        ch = $fgetc(fd);
        while (ch == " ") ch = $fgetc(fd);
        while (ch >= "0" && ch <= "9") begin
          val = val * 10 + (ch - "0");
          ch = $fgetc(fd);
        end
        repeat (val) @(posedge clk);
        $write("RECV\n");
        $fflush();
      end else begin
        while (ch != "\n" && ch != -1) ch = $fgetc(fd);
        $write("ERR unknown command %c\n", cmd);
        $fflush();
      end
    end
  end

endmodule
