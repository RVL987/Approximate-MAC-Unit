// tb_saif.sv  -  drives the MAC with the real operand stream of the quantised
// MLP (mem/ops.mem, from inference/dump_operands.py) to record switching
// activity (SAIF) for power analysis. Used by scripts/power_saif.tcl on the
// post-route functional netlist, so mac_top is instantiated without parameters.
`timescale 1ns / 1ps
module tb_saif;
    localparam int MAXN = 65536;
    logic        clk = 0, rst = 1, clear = 0, en = 0;
    logic [7:0]  a = 0, b = 0;
    wire  [23:0] acc;
    logic [19:0] ops [0:MAXN-1];
    int n;

    mac_top dut (.clk(clk), .rst(rst), .clear(clear), .en(en), .a(a), .b(b), .acc(acc));

    always #5 clk = ~clk;                       // 100 MHz

    initial begin
        for (int i = 0; i < MAXN; i++) ops[i] = 'x;
        $readmemh("ops.mem", ops);
        repeat (20) @(negedge clk);             // wait for glbl GSR and reset
        rst = 0;
        n = 0;
        while (n < MAXN && !$isunknown(ops[n])) begin
            @(negedge clk);
            {clear, a, b} = ops[n][16:0];
            en = 1;
            n++;
        end
        @(negedge clk); en = 0; clear = 0;
        repeat (4) @(negedge clk);
        $display("tb_saif: streamed %0d MAC operations", n);
        $stop;
    end
endmodule
