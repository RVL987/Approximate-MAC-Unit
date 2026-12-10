// tb_mult.sv  -  exhaustive self-checking test of approx_mult8
// Checks all 65,536 input pairs for every K against the Python golden
// model (exp_all.mem) and recomputes the error metrics in simulation.
`timescale 1ns / 1ps
module tb_mult;
    localparam int NK = 7;                 // K values: 0 2 3 4 5 6 8
    function automatic int kval(input int n);
        case (n)
            0: return 0;  1: return 2;  2: return 3;  3: return 4;
            4: return 5;  5: return 6;  default: return 8;
        endcase
    endfunction

    logic [7:0]  a, b;
    logic [15:0] p [NK];
    logic [15:0] expv [0:NK*65536-1];

    // one DUT per K value (explicit instances keep the testbench simple)
    approx_mult8 #(.K(0)) dut_k0 (.a(a), .b(b), .p(p[0]));
    approx_mult8 #(.K(2)) dut_k2 (.a(a), .b(b), .p(p[1]));
    approx_mult8 #(.K(3)) dut_k3 (.a(a), .b(b), .p(p[2]));
    approx_mult8 #(.K(4)) dut_k4 (.a(a), .b(b), .p(p[3]));
    approx_mult8 #(.K(5)) dut_k5 (.a(a), .b(b), .p(p[4]));
    approx_mult8 #(.K(6)) dut_k6 (.a(a), .b(b), .p(p[5]));
    approx_mult8 #(.K(8)) dut_k8 (.a(a), .b(b), .p(p[6]));

    longint sed  [NK];
    real    sred [NK];
    int     maxe [NK];
    int     mism [NK];
    int     exact_bad, nz, total_bad;

    initial begin
        $readmemh("exp_all.mem", expv);
        for (int k = 0; k < NK; k++) begin
            sed[k] = 0; sred[k] = 0.0; maxe[k] = 0; mism[k] = 0;
        end
        exact_bad = 0; nz = 0;

        for (int ia = 0; ia < 256; ia++) begin
            for (int ib = 0; ib < 256; ib++) begin
                a = ia[7:0]; b = ib[7:0];
                #1;
                if (ia * ib != 0) nz++;
                if (p[0] !== ia * ib) exact_bad++;      // K=0 must be exact
                for (int k = 0; k < NK; k++) begin
                    int e;
                    if (p[k] !== expv[k*65536 + ia*256 + ib]) mism[k]++;
                    e = ia * ib - int'(p[k]);
                    if (e < 0) e = -e;
                    sed[k] += e;
                    if (e > maxe[k]) maxe[k] = e;
                    if (ia * ib != 0) sred[k] += real'(e) / real'(ia * ib);
                end
            end
        end

        total_bad = exact_bad;
        $display("----------------------------------------------------------------");
        $display(" K | mismatches |    MED     |  NMED (%%)  |  MRED (%%)  | max err");
        for (int k = 0; k < NK; k++) begin
            total_bad += mism[k];
            $display("%2d | %10d | %10.4f | %10.4f | %10.4f | %0d",
                     kval(k), mism[k], real'(sed[k]) / 65536.0,
                     100.0 * real'(sed[k]) / 65536.0 / 65025.0,
                     100.0 * sred[k] / real'(nz), maxe[k]);
        end
        $display("K=0 vs a*b mismatches: %0d", exact_bad);
        $display("----------------------------------------------------------------");
        if (total_bad == 0) $display("RESULT: PASS (all %0d checks matched)", NK*65536);
        else                $display("RESULT: FAIL (%0d mismatches)", total_bad);
        $finish;
    end
endmodule
