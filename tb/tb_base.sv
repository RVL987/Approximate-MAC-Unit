// tb_base.sv  -  exhaustive self-checking test of the truncation baselines
// MODE 1 (truncation) for K = 2, 3, 4, 6, 8 and
// MODE 2 (truncation + constant) for K = 4, 6, 8,
// against the Python golden model (exp_base.mem).
`timescale 1ns / 1ps
module tb_base;
    localparam int NB = 8;                 // (K, MODE) order as in BASE, model.py
    function automatic int kval(input int n); return (n >= 6) ? n - 4 : (n % 3 == 0) ? 4 : (n % 3 == 1) ? 6 : 8; endfunction
    function automatic int mval(input int n); return (n < 3 || n >= 6) ? 1 : 2; endfunction

    logic [7:0]  a, b;
    logic [15:0] p [NB];
    logic [15:0] expv [0:NB*65536-1];

    approx_mult8 #(.K(4), .MODE(1)) d0 (.a(a), .b(b), .p(p[0]));
    approx_mult8 #(.K(6), .MODE(1)) d1 (.a(a), .b(b), .p(p[1]));
    approx_mult8 #(.K(8), .MODE(1)) d2 (.a(a), .b(b), .p(p[2]));
    approx_mult8 #(.K(4), .MODE(2)) d3 (.a(a), .b(b), .p(p[3]));
    approx_mult8 #(.K(6), .MODE(2)) d4 (.a(a), .b(b), .p(p[4]));
    approx_mult8 #(.K(8), .MODE(2)) d5 (.a(a), .b(b), .p(p[5]));
    approx_mult8 #(.K(2), .MODE(1)) d6 (.a(a), .b(b), .p(p[6]));
    approx_mult8 #(.K(3), .MODE(1)) d7 (.a(a), .b(b), .p(p[7]));

    int mism [NB];
    int total;
    initial begin
        $readmemh("exp_base.mem", expv);
        for (int n = 0; n < NB; n++) mism[n] = 0;
        for (int ia = 0; ia < 256; ia++)
            for (int ib = 0; ib < 256; ib++) begin
                a = ia[7:0]; b = ib[7:0]; #1;
                for (int n = 0; n < NB; n++)
                    if (p[n] !== expv[n*65536 + ia*256 + ib]) mism[n]++;
            end
        total = 0;
        for (int n = 0; n < NB; n++) begin
            $display("K=%0d MODE=%0d mismatches=%0d", kval(n), mval(n), mism[n]);
            total += mism[n];
        end
        if (total == 0) $display("RESULT: PASS (all %0d checks matched)", NB*65536);
        else            $display("RESULT: FAIL (%0d mismatches)", total);
        $finish;
    end
endmodule
