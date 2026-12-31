#!/usr/bin/env bash
# Runs tb_mult, tb_base and tb_mac with Icarus Verilog (12.0 or later); Vivado is
# not needed. Logs and the tb_mac waveform (tb_mac.vcd) go to results/sim_iverilog/.
# Exits non-zero if any testbench does not print "RESULT: PASS".
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
dir="$root/results/sim_iverilog"
mkdir -p "$dir"
cp "$root/mem/exp_all.mem" "$root/mem/exp_base.mem" "$dir/"
cd "$dir"

rtl=("$root/rtl/approx_mult8.v" "$root/rtl/mac_top.v")
iverilog -g2012 -s tb_mult -o tb_mult.vvp "$root/tb/tb_mult.sv" "${rtl[@]}"
iverilog -g2012 -s tb_base -o tb_base.vvp "$root/tb/tb_base.sv" "${rtl[@]}"
iverilog -g2012 -s tb_mac -s dump_mac -o tb_mac.vvp \
    "$root/tb/tb_mac.sv" "$root/tb/dump_mac.sv" "${rtl[@]}"

# the three simulations are independent, so run them side by side
for tb in tb_mult tb_base tb_mac; do
    vvp "$tb.vvp" > "$tb.log" &
done
wait

status=0
for tb in tb_mult tb_base tb_mac; do
    if grep -q "RESULT: PASS" "$tb.log"; then
        echo "$tb: $(grep RESULT "$tb.log")"
    else
        echo "$tb: FAILED, see $dir/$tb.log"
        status=1
    fi
done
exit $status
