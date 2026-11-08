// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Aaron Wohl
//
// The DRAM init sequencer of memory mode 2 (docs/ddr3.md): the work of the
// LiteX BIOS in sdram_init(), with no CPU.  It runs on the system clock of
// the LiteDRAM core, and is the master of the control bus (wb_ctrl) of the
// core, and of the native user port until `done`.
//
// The program (PROG, from make_init.py) is a list of 64-bit steps:
//   {op[3:0], 12'b0, csr word address[15:0], value[31:0]}
//   op 0 end, 1 CSR write, 2 wait `value` clocks, 3 read leveling
//
// The read leveling (op 3) is for the ECP5 PHY.  The address of the step is
// DLY_SEL; RDLY_DQ_RST, RDLY_DQ_INC, RDLY_DQ_BITSLIP_RST, RDLY_DQ_BITSLIP,
// BURSTDET_CLR and BURSTDET_SEEN follow it.  The controller drives the DRAM
// by then (the program writes DFII_CONTROL_SEL first).  The step writes a
// test word at TEST_ADDR through the native port, then for each byte lane:
//
//   for each bitslip 0..3, for each read delay 0..7: clear the burst
//   detector, read the test word, and pass if the bytes of the lane match
//   and the burst detector of the lane saw the read
//
// It keeps the bitslip with the most passing delays (the first one, if two
// have as many), and in that row the middle of the longest run of passing
// delays.  It sets those, and syncs the DQSBUFM as the BIOS does (DLY_SEL to
// 0, FFh, 0).  A lane with no passing delay sets `error`.
//
// A read delay changes only how the PHY takes the read data, so the test
// word stays good in the DRAM for all of the settings.

module z80r_dram_init #(
    parameter              PROG      = "init.memh",
    parameter int          NSTEPS    = 64,
    parameter int          MODULES   = 2,          // byte lanes
    parameter logic [23:0] TEST_ADDR = 24'h010000  // native word address
) (
    input  logic         clk,
    input  logic         rst,
    // the control bus of the core
    output logic         wb_cyc,
    output logic         wb_stb,
    output logic         wb_we,
    output logic  [29:0] wb_adr,
    output logic  [31:0] wb_dat_w,
    input  logic         wb_ack,
    input  logic  [31:0] wb_dat_r,
    // the native user port, while busy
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
    output logic         busy,          // the sequencer owns the native port
    output logic         done,
    output logic         error,
    // the result of the leveling, for a bench: {bitslip, delay} of each lane
    output logic [5*MODULES-1:0] lvl_result
);

  localparam logic [127:0] PATTERN = 128'h3C96_A55A_0FF0_C33C_6996_5AA5_F00F_9669;
  localparam logic [3:0]   OP_END = 4'd0, OP_WR = 4'd1, OP_DLY = 4'd2, OP_LVL = 4'd3;

  logic [63:0] prog [0:NSTEPS-1];
  initial $readmemh(PROG, prog);

  typedef enum logic [4:0] {
    S_FETCH, S_EXEC, S_DELAY, S_CSR, S_CSR_WAIT,
    L_WCMD, L_WDATA, L_LANE, L_BS_RST, L_BS_STEP, L_DLY, L_CLR, L_RCMD, L_RDATA,
    L_SEEN, L_INC, L_PICK, L_PICK_B, L_PICK_C, L_SET_RST, L_SET_BS, L_SET_DLY, L_SYNC, L_NEXT,
    S_DONE
  } state_t;

  state_t      st = S_FETCH, ret = S_FETCH;
  logic [$clog2(NSTEPS)-1:0] pc = '0;
  logic [63:0] step;
  logic [31:0] cnt = '0;
  logic [15:0] base = '0;               // DLY_SEL, for the leveling
  // a CSR access: address, value, write; S_CSR goes back to `ret`
  logic [15:0] c_adr = '0;
  logic [31:0] c_val = '0;
  logic        c_we = 1'b0;
  logic [31:0] c_rd = '0;

  // the leveling
  logic [$clog2(MODULES > 1 ? MODULES : 2)-1:0] lane = '0;
  logic [1:0]  bs = '0;
  logic [2:0]  dly = '0;
  logic [2:0]  k = '0;                  // steps left of a bitslip or an increment
  logic [7:0]  pass [0:3];              // pass map of the lane: [bitslip][delay]
  logic        lane_ok = 1'b0;
  logic [1:0]  best_bs = '0;
  logic [2:0]  best_d = '0;
  logic        err_r = 1'b0;

  // the bytes of `lane` in a native word: byte i is lane (i mod MODULES)
  function automatic logic lane_match(input logic [127:0] got, input int ln);
    logic ok;
    ok = 1'b1;
    for (int i = 0; i < 16; i++)
      if ((i % MODULES) == ln && got[8*i +: 8] != PATTERN[8*i +: 8]) ok = 1'b0;
    lane_match = ok;
  endfunction

  // The best setting of a pass map, in three clocks (L_PICK, L_PICK_B,
  // L_PICK_C), so that the logic stays short: the count of passes of each
  // bitslip; the bitslip with the most (the first one, if two have as many);
  // the middle of the longest run of passes in its row.
  function automatic logic [3:0] count8(input logic [7:0] r);
    logic [3:0] n;
    n = 0;
    for (int j = 0; j < 8; j++) n = n + r[j];
    count8 = n;
  endfunction
  function automatic logic [2:0] middle8(input logic [7:0] row);
    logic [3:0] run, bestrun, start, beststart;
    run = 0; bestrun = 0; start = 0; beststart = 0;
    for (int j = 0; j < 8; j++) begin
      if (row[j]) begin
        if (run == 0) start = 4'(j);
        run = run + 1;
        if (run > bestrun) begin bestrun = run; beststart = start; end
      end else run = 0;
    end
    middle8 = 3'(beststart + (bestrun - 1) / 2);
  endfunction
  logic [3:0] rowcnt [0:3];
  logic [7:0] best_row = '0;

  always_ff @(posedge clk) begin
    if (rst) begin
      st <= S_FETCH;  pc <= '0;  err_r <= 1'b0;
      wb_cyc <= 1'b0;  wb_stb <= 1'b0;  wb_we <= 1'b0;
      cmd_valid <= 1'b0;  wdata_valid <= 1'b0;
    end else begin
      case (st)
        S_FETCH: begin step <= prog[pc]; pc <= pc + 1'b1; st <= S_EXEC; end
        S_EXEC: begin
          case (step[63:60])
            OP_WR: begin
              c_adr <= step[47:32]; c_val <= step[31:0]; c_we <= 1'b1;
              ret <= S_FETCH; st <= S_CSR;
            end
            OP_DLY: begin cnt <= step[31:0]; st <= S_DELAY; end
            OP_LVL: begin base <= step[47:32]; lane <= '0; st <= L_WCMD; end
            default: st <= S_DONE;
          endcase
        end
        S_DELAY: if (cnt <= 32'd1) st <= S_FETCH; else cnt <= cnt - 1'b1;

        // ---- one CSR access on the control bus, then back to `ret`
        S_CSR: begin
          wb_adr <= {14'd0, c_adr}; wb_dat_w <= c_val; wb_we <= c_we;
          wb_cyc <= 1'b1; wb_stb <= 1'b1; st <= S_CSR_WAIT;
        end
        S_CSR_WAIT: if (wb_ack) begin
          wb_cyc <= 1'b0; wb_stb <= 1'b0; wb_we <= 1'b0;
          c_rd <= wb_dat_r; st <= ret;
        end

        // ---- the leveling: the test word, once
        L_WCMD: begin
          cmd_addr <= TEST_ADDR; cmd_we <= 1'b1; cmd_valid <= 1'b1;
          if (cmd_valid && cmd_ready) begin cmd_valid <= 1'b0; st <= L_WDATA; end
        end
        L_WDATA: begin
          wdata <= PATTERN; wdata_we <= '1; wdata_valid <= 1'b1;
          if (wdata_valid && wdata_ready) begin wdata_valid <= 1'b0; st <= L_LANE; end
        end
        // a lane: DLY_SEL to the lane, bitslip 0
        L_LANE: begin
          bs <= '0;
          c_adr <= base; c_val <= 32'(1) << lane; c_we <= 1'b1;
          ret <= L_BS_RST; st <= S_CSR;
        end
        // a bitslip: reset the delay and the bitslip, then `bs` bitslip steps
        L_BS_RST: begin
          dly <= '0; k <= 3'(bs);
          c_adr <= base + 16'd1; c_val <= 32'd1; ret <= L_BS_STEP; st <= S_CSR;
        end
        L_BS_STEP: begin                // RDLY_DQ_BITSLIP_RST, then the steps
          c_adr <= base + 16'd3; c_val <= 32'd1; ret <= L_DLY; st <= S_CSR;
        end
        L_DLY: begin
          if (k != 0) begin
            k <= k - 1'b1;
            c_adr <= base + 16'd4; c_val <= 32'd1; ret <= L_DLY; st <= S_CSR;
          end else st <= L_CLR;
        end
        // a delay: clear the burst detector, read, check
        L_CLR: begin c_adr <= base + 16'd5; c_val <= 32'd1; c_we <= 1'b1; ret <= L_RCMD; st <= S_CSR; end
        L_RCMD: begin
          cmd_addr <= TEST_ADDR; cmd_we <= 1'b0; cmd_valid <= 1'b1;
          if (cmd_valid && cmd_ready) begin cmd_valid <= 1'b0; st <= L_RDATA; end
        end
        L_RDATA: if (rdata_valid) begin
          lane_ok <= lane_match(rdata, int'(lane));
          c_adr <= base + 16'd6; c_we <= 1'b0; ret <= L_SEEN; st <= S_CSR;
        end
        L_SEEN: begin
          pass[bs][dly] <= lane_ok && c_rd[lane];
          c_we <= 1'b1;
          if (dly == 3'd7) begin
            if (bs == 2'd3) st <= L_PICK;
            else begin bs <= bs + 1'b1; st <= L_BS_RST; end
          end else st <= L_INC;
        end
        L_INC: begin                    // RDLY_DQ_INC: the next delay
          dly <= dly + 1'b1;
          c_adr <= base + 16'd2; c_val <= 32'd1; ret <= L_CLR; st <= S_CSR;
        end
        // the best setting of the lane, and set it
        L_PICK: begin
          for (int i = 0; i < 4; i++) rowcnt[i] <= count8(pass[i]);
          st <= L_PICK_B;
        end
        L_PICK_B: begin
          if (rowcnt[0] >= rowcnt[1] && rowcnt[0] >= rowcnt[2] && rowcnt[0] >= rowcnt[3]) begin
            best_bs <= 2'd0; best_row <= pass[0];
          end else if (rowcnt[1] >= rowcnt[2] && rowcnt[1] >= rowcnt[3]) begin
            best_bs <= 2'd1; best_row <= pass[1];
          end else if (rowcnt[2] >= rowcnt[3]) begin
            best_bs <= 2'd2; best_row <= pass[2];
          end else begin
            best_bs <= 2'd3; best_row <= pass[3];
          end
          if (rowcnt[0] == 0 && rowcnt[1] == 0 && rowcnt[2] == 0 && rowcnt[3] == 0) err_r <= 1'b1;
          st <= L_PICK_C;
        end
        L_PICK_C: begin
          best_d <= middle8(best_row);
          lvl_result[5*lane +: 5] <= {best_bs, middle8(best_row)};
          c_adr <= base + 16'd1; c_val <= 32'd1; ret <= L_SET_RST; st <= S_CSR;
        end
        L_SET_RST: begin                // RDLY_DQ_BITSLIP_RST
          k <= 3'(best_bs);
          c_adr <= base + 16'd3; c_val <= 32'd1; ret <= L_SET_BS; st <= S_CSR;
        end
        L_SET_BS: begin
          if (k != 0) begin
            k <= k - 1'b1;
            c_adr <= base + 16'd4; c_val <= 32'd1; ret <= L_SET_BS; st <= S_CSR;
          end else begin k <= best_d; st <= L_SET_DLY; end
        end
        L_SET_DLY: begin
          if (k != 0) begin
            k <= k - 1'b1;
            c_adr <= base + 16'd2; c_val <= 32'd1; ret <= L_SET_DLY; st <= S_CSR;
          end else begin cnt <= 32'd0; st <= L_SYNC; end
        end
        // DLY_SEL to 0, FFh, 0: the DQSBUFM sync of the BIOS
        L_SYNC: begin
          cnt <= cnt + 1'b1;
          c_adr <= base; c_val <= (cnt == 32'd1) ? 32'hFF : 32'h0;
          if (cnt == 32'd2) ret <= L_NEXT; else ret <= L_SYNC;
          st <= S_CSR;
        end
        L_NEXT: begin
          if (int'(lane) == MODULES - 1) st <= S_FETCH;
          else begin lane <= lane + 1'b1; st <= L_LANE; end
        end
        S_DONE: ;
        default: st <= S_DONE;
      endcase
    end
  end

  assign busy  = (st != S_DONE);
  assign done  = (st == S_DONE);
  assign error = err_r;

endmodule
