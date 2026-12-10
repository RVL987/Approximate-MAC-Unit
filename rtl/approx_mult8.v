// approx_mult8.v
// Significance-aware approximate 8x8 unsigned multiplier.
//   K = number of approximated least-significant columns (0..8).
//   Partial-product bits a[i]&b[j] with i+j >= K are summed exactly.
//   In every column c < K the bits are OR-ed (carry-free approximate
//   compression) and no carry leaves the approximated region.
//   K = 0 gives the exact multiplier, so exact and approximate designs
//   share the same RTL and differ only in K.
//   MODE selects the treatment of the K low columns (baselines for comparison):
//     0 = OR per column (proposed)
//     1 = truncation (low columns dropped)
//     2 = truncation + constant compensation C = floor(((K-1)*2^K + 1) / 4)
`timescale 1ns / 1ps
module approx_mult8 #(
    parameter integer K    = 4,
    parameter integer MODE = 0
) (
    input  wire [7:0]  a,
    input  wire [7:0]  b,
    output wire [15:0] p
);
    // ---- exact (high-significance) region: masked array rows ----
    wire [127:0] rows;   // 8 rows x 16 bits, row gj at rows[gj*16 +: 16]
    genvar gj;
    generate
        for (gj = 0; gj < 8; gj = gj + 1) begin : g_row
            // in row gj, keep bit i only if i + gj >= K
            localparam integer SH = (K > gj) ? (K - gj) : 0;
            wire [7:0] mask = (SH >= 8) ? 8'h00 : (8'hFF << SH);
            assign rows[gj*16 +: 16] = {8'd0, (a & {8{b[gj]}} & mask)} << gj;
        end
    endgenerate

    wire [15:0] hi = rows[  0 +: 16] + rows[ 16 +: 16]
                   + rows[ 32 +: 16] + rows[ 48 +: 16]
                   + rows[ 64 +: 16] + rows[ 80 +: 16]
                   + rows[ 96 +: 16] + rows[112 +: 16];

    // ---- approximate (low-significance) region: OR per column ----
    reg [7:0] lo;
    integer c, i;
    always @* begin
        lo = 8'd0;
        for (c = 0; c < 8; c = c + 1)
            if (c < K)
                for (i = 0; i <= c; i = i + 1)
                    lo[c] = lo[c] | (a[i] & b[c - i]);
    end

    // compensation constant (mean of the dropped bits, rounded down)
    localparam integer CMP = (K > 0) ? (((K - 1) * (1 << K) + 1) / 4) : 0;

    // hi has no bits below column K, so OR is the same as addition
    generate
        if (MODE == 0)      begin : g_or    assign p = hi | {8'd0, lo};  end
        else if (MODE == 1) begin : g_trunc assign p = hi;               end
        else                begin : g_comp  assign p = hi + CMP[15:0];   end
    endgenerate
endmodule
