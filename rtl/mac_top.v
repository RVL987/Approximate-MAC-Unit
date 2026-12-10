// mac_top.v
// Pipelined MAC around approx_mult8.
//   Stage 0: operand registers (a_r, b_r)
//   Stage 1: multiply -> product register p_r
//   Stage 2: accumulate into ACC_W-bit accumulator
// Latency: 3 clock cycles from inputs to acc; one MAC per cycle after fill.
// clear: when its pipelined copy reaches stage 2, acc is loaded with the
//        current product (or 0 if en was low), starting a new dot product.
// Overflow: the accumulator wraps modulo 2^ACC_W. With ACC_W = 24,
//           at least 256 full-scale products (255*255) fit without overflow.
`timescale 1ns / 1ps
module mac_top #(
    parameter integer K     = 4,
    parameter integer MODE  = 0,     // 0 = OR (proposed), 1 = truncation, 2 = truncation + constant
    parameter integer ACC_W = 24
) (
    input  wire             clk,
    input  wire             rst,      // synchronous, active high
    input  wire             clear,
    input  wire             en,
    input  wire [7:0]       a,
    input  wire [7:0]       b,
    output reg  [ACC_W-1:0] acc
);
    reg  [7:0]  a_r, b_r;
    reg         en_r, clr_r;
    wire [15:0] p;
    reg  [15:0] p_r;
    reg         en_p, clr_p;

    approx_mult8 #(.K(K), .MODE(MODE)) u_mult (.a(a_r), .b(b_r), .p(p));

    always @(posedge clk) begin
        if (rst) begin
            a_r <= 8'd0;  b_r <= 8'd0;  en_r <= 1'b0; clr_r <= 1'b0;
            p_r <= 16'd0; en_p <= 1'b0; clr_p <= 1'b0;
            acc <= {ACC_W{1'b0}};
        end else begin
            // stage 0
            a_r <= a;   b_r <= b;   en_r <= en;   clr_r <= clear;
            // stage 1
            p_r <= p;   en_p <= en_r;   clr_p <= clr_r;
            // stage 2
            if (clr_p)
                acc <= en_p ? {{(ACC_W-16){1'b0}}, p_r} : {ACC_W{1'b0}};
            else if (en_p)
                acc <= acc + {{(ACC_W-16){1'b0}}, p_r};
        end
    end
endmodule
