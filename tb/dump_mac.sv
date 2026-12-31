// dump_mac.sv  -  records the waveforms of tb_mac to tb_mac.vcd
// Elaborate as a second top module next to tb_mac (see scripts/run_sims_iverilog.sh).
`timescale 1ns / 1ps
module dump_mac;
    initial begin
        $dumpfile("tb_mac.vcd");
        $dumpvars(0, tb_mac);
    end
endmodule
