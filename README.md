# Significance-aware approximate MAC (8-bit, Artix-7)

Reproducible RTL, golden model, testbenches and Vivado flow behind the
ETECIS 2026 paper.

| Folder | Contents |
|---|---|
| `model/model.py` | Golden model; writes expected outputs and exhaustive error metrics |
| `rtl/approx_mult8.v` | 8x8 multiplier, parameter K = approximated LSB columns (K=0 is exact) |
| `rtl/mac_top.v` | Pipelined MAC (operand regs, multiply, 24-bit accumulate) |
| `tb/tb_mult.sv` | Exhaustive self-checking test, all 65,536 pairs for K = 0,2,3,4,5,6,8 |
| `tb/tb_mac.sv` | Exact vs approximate MAC, dot products of 16/64/256 terms |
| `tb/tb_base.sv` | Exhaustive test of the truncation baselines (MODE 1, 2) for K = 4, 6, 8 |
| `scripts/run_all.tcl` | Synthesis, place & route, Fmax and power for every K |
| `scripts/run_baselines.tcl` | Same flow for the truncation baselines |
| `scripts/run_sims.tcl` | Runs tb_mult, tb_base and tb_mac in xsim |
| `scripts/power_saif.tcl` | Activity-based (SAIF) power with real network operands, post-route netlist simulation |
| `tb/tb_saif.sv` | Streams the real operand stream `mem/ops.mem` into the MAC |
| `inference/dump_operands.py` | Writes `mem/ops.mem` from the quantised MLP |
| `inference/digits_eval.py` | Quantised MLP on the digits dataset with the bit-exact multiplier |

Approximation: partial-product bits in columns >= K are summed exactly; in
each column below K they are OR-ed, with no carry out of that region.

Parameter `MODE` of `approx_mult8` / `mac_top`: 0 = OR compression (proposed),
1 = truncation of the K low columns, 2 = truncation + constant
C = floor(((K-1)*2^K + 1)/4).

## How to reproduce

1. `python3 model/model.py` writes `mem/exp_all.mem`, `mem/exp_base.mem` and the
   error-metric CSVs in `model/`.
2. In the Vivado Tcl console: `cd <repo>` then `source scripts/run_sims.tcl`;
   every testbench must print `RESULT: PASS`.
3. In the Vivado Tcl console: `cd <repo>` then `source scripts/run_all.tcl`
   then `source scripts/run_baselines.tcl` and `source scripts/power_saif.tcl`.
   Results go to `results/`.
4. `python3 inference/digits_eval.py` (needs numpy and scikit-learn).

Tested with Vivado 2018.2, part xc7a100tcsg324-1, DSP blocks disabled.

## License

MIT (see `LICENSE`).
