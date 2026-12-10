// tb_mac.sv  -  pipeline / accumulation test of mac_top
// Runs exact (K=0) and approximate (K=4) MACs side by side on the same
// operands, checks both accumulators, and gives the waveform for the paper.
`timescale 1ns / 1ps
module tb_mac;
    localparam int ACC_W = 24;
    logic clk = 0, rst = 1, clear = 0, en = 0;
    logic [7:0] a = 0, b = 0;
    logic [ACC_W-1:0] acc_exact, acc_approx;
    logic [15:0] p_ref;                      // reference product (K=4)

    always #5 clk = ~clk;                    // 100 MHz

    mac_top #(.K(0), .ACC_W(ACC_W)) u_exact  (.clk, .rst, .clear, .en, .a, .b, .acc(acc_exact));
    mac_top #(.K(4), .ACC_W(ACC_W)) u_approx (.clk, .rst, .clear, .en, .a, .b, .acc(acc_approx));
    approx_mult8 #(.K(4)) u_ref (.a(a), .b(b), .p(p_ref));   // verified by tb_mult

    longint sum_exact, sum_approx;
    int errors = 0;

    task automatic dot_product(input int n, input int seed);
        int s = seed;
        sum_exact = 0; sum_approx = 0;
        for (int i = 0; i < n; i++) begin
            @(negedge clk);
            s = (s * 1103515245 + 12345) & 32'h7fffffff;   // simple LCG
            a = s[15:8]; b = s[23:16];
            clear = (i == 0); en = 1;
            #1;
            sum_exact  += a * b;
            sum_approx += p_ref;
        end
        @(negedge clk); en = 0; clear = 0;
        repeat (4) @(negedge clk);                          // drain the pipeline
        if (acc_exact  !== sum_exact[ACC_W-1:0])  begin errors++; $display("exact  MISMATCH: %0d vs %0d", acc_exact, sum_exact);  end
        if (acc_approx !== sum_approx[ACC_W-1:0]) begin errors++; $display("approx MISMATCH: %0d vs %0d", acc_approx, sum_approx); end
        $display("n=%0d  exact=%0d  approx=%0d  difference=%0d (%.3f%%)",
                 n, acc_exact, acc_approx, acc_exact - acc_approx,
                 100.0 * real'(acc_exact - acc_approx) / real'(acc_exact));
    endtask

    initial begin
        repeat (3) @(negedge clk);
        rst = 0;
        dot_product(16, 7);
        dot_product(64, 99);     // second dot product checks that clear restarts
        dot_product(256, 2026);  // 256 terms: the no-overflow limit of ACC_W = 24
        if (errors == 0) $display("RESULT: PASS");
        else             $display("RESULT: FAIL (%0d errors)", errors);
        $finish;
    end
endmodule
