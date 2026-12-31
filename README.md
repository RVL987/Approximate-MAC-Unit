# Significance-aware approximate MAC (8-bit, Artix-7)

[![Simulation](https://github.com/RVL987/Approximate-MAC-Unit/actions/workflows/simulate.yml/badge.svg?branch=main)](https://github.com/RVL987/Approximate-MAC-Unit/actions/workflows/simulate.yml)

Neural-network inference spends most of its arithmetic on multiply-accumulate
(MAC) operations and tolerates small errors. This 8-bit MAC uses that tolerance:
in the K lowest columns of each multiplication, one OR gate per column replaces
the carry logic.

| Compared with the exact MAC (K = 0) | K = 4 |
|---|---:|
| LUTs | -15.4% (123 to 104) |
| Estimated energy per MAC | -7.3% random operands, -10.9% network operands |
| Mean relative error | 0.103% |
| Worst-case error | 34, on products up to 65,025 |

**Main limitation:** simply dropping the same K columns (truncation) is smaller and
uses less energy, but has a larger error. This project measures that trade-off; it
does not claim to beat truncation ([comparison](#comparison-with-truncation)).

Every operand pair is checked against a Python golden model for each of the seven
K values. The work was presented at ETECIS 2026 ([paper](#paper)).

Every number is traced to a file in this repository
([sources](#where-the-numbers-come-from)).

## Architecture

![Partial-product matrix for K = 4 and the three-stage MAC datapath](docs/img/architecture.svg)

The OR technique is not new; it follows the lower-part-OR idea of Mahdiani et al.
(2010). What this work adds is its characterisation at MAC level: a closed-form
error bound, exhaustive verification and a comparison of tool-reported cost with truncation.

- **Multiplier.** Partial-product bits in columns >= K are summed exactly. In each
  column below K the bits are OR-ed, and no carry leaves that region. The exact
  part has no bits below column K, so the two parts are joined without an adder.
- **Error bound.** An OR never exceeds the number of ones it combines, so the
  result is never too large. The worst case is **(K - 2) · 2^K + 2** for K >= 1,
  reached when the K low bits of both operands are all 1.
- **Pipeline.** Three stages, one MAC per cycle, three-cycle latency. The 24-bit
  accumulator holds at least 256 full-scale products and then wraps.

K and MODE are Verilog parameters, fixed when the design is built.
`MODE` selects how the K low columns are treated: 0 = OR (this design),
1 = truncation, 2 = truncation plus the constant floor(((K-1)·2^K + 1)/4).

## Simulation

![Waveforms of the exact and approximate MACs](docs/img/waveform.svg)

Drawn from the Icarus Verilog simulation of `tb/tb_mac.sv`, with K = 0 and K = 4
running side by side on the same operands. In (a), 79 x 78 is the first product
that differs: 6142 instead of 6162. In (b), the 16-term dot product ends at 177381
instead of 177417 (-0.020%), and `clear` starts the next one without a reset.

| Testbench | What it checks | Result |
|---|---|---|
| `tb_mult` | All 65,536 operand pairs for K = 0, 2, 3, 4, 5, 6, 8 against the golden model | 458,752 checks, 0 mismatches |
| `tb_base` | All 65,536 operand pairs for truncation at K = 2, 3, 4, 6, 8 and truncation + constant at K = 4, 6, 8 | 524,288 checks, 0 mismatches |
| `tb_mac` | Pipeline, `clear` and accumulation over 16, 64 and 256 terms | Pass |

## Results

### Error and hardware cost against K

| K | LUT | Fmax (MHz) | Energy, random operands (pJ) | Energy, network operands (pJ) | MED | MRED (%) | Worst-case error |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 (exact) | 123 | 191.9 | 21.33 | 25.56 | 0 | 0 | 0 |
| 2 | 122 | 185.9 | 21.31 | not run | 0.125 | 0.005 | 2 |
| 3 | 112 | 186.9 | 20.37 | not run | 0.813 | 0.030 | 10 |
| **4** | **104** | **180.5** | **19.78** | **22.77** | **3.344** | **0.103** | **34** |
| 5 | 100 | 182.5 | 19.12 | not run | 11.14 | 0.285 | 98 |
| 6 | 95 | 187.6 | 18.51 | 21.36 | 32.84 | 0.684 | 258 |
| 8 | 86 | 224.2 | 16.56 | 19.90 | 230.2 | 2.949 | 1538 |

MED is the mean of |error| over all operand pairs; MRED is the mean of
|error| / product over the pairs with a non-zero product. Up to K = 6 the
approximation does not improve Fmax, because the critical path runs through the
exact high columns.

### Comparison with truncation

![Energy per MAC against mean error distance for the three methods](docs/img/tradeoff.svg)

| K | Low columns | LUT | Fmax (MHz) | Energy, random operands (pJ) | MED | MRED (%) |
|---:|---|---:|---:|---:|---:|---:|
| 2 | OR (this design) | 122 | 185.9 | 21.31 | 0.125 | 0.005 |
| 2 | Truncation | 112 | 186.9 | 19.80 | 1.25 | 0.077 |
| 3 | OR (this design) | 112 | 186.9 | 20.37 | 0.813 | 0.030 |
| 3 | Truncation | 107 | 195.7 | 19.53 | 4.25 | 0.228 |
| 4 | OR (this design) | 104 | 180.5 | 19.78 | 3.34 | 0.103 |
| 4 | Truncation | 98 | 186.6 | 17.87 | 12.25 | 0.564 |
| 4 | Truncation + constant | 100 | 183.2 | 18.58 | 7.85 | 0.392 |
| 6 | OR (this design) | 95 | 187.6 | 18.51 | 32.84 | 0.684 |
| 6 | Truncation | 81 | 195.3 | 15.72 | 80.25 | 2.638 |
| 6 | Truncation + constant | 85 | 188.7 | 15.77 | 41.77 | 2.737 |
| 8 | OR (this design) | 86 | 224.2 | 16.56 | 230.2 | 2.949 |
| 8 | Truncation | 62 | 232.0 | 11.78 | 448.3 | 9.780 |
| 8 | Truncation + constant | 66 | 214.6 | 13.05 | 200.0 | 17.719 |

- At equal K, OR has 1.9 to 10 times lower MED than plain truncation, but
  truncation needs fewer LUTs and less energy.
- For a tight error budget, neither method wins outright. Compared with truncation at
  K = 2, OR at K = 4 uses 7% fewer LUTs (104 against 112) at the same estimated
  energy, but has a higher MRED (0.103% against 0.077%) and worst-case error
  (34 against 5). Each result is a single place-and-route run.
- With a looser budget, truncating fewer columns is the better choice.
  Truncation at K = 6 has fewer LUTs, less energy and lower MED and MRED than OR
  at K = 8; OR at K = 8 keeps only a higher Fmax.

### Neural-network accuracy

An 8-bit 64-32-10 MLP on the scikit-learn digits dataset, with every product
computed by the bit-exact multiplier model (five random splits):

| Configuration | Test accuracy (%) | Same prediction as exact (%) |
|---|---:|---:|
| Floating point | 97.11 ± 0.43 | |
| K = 0 (exact) | 97.15 ± 0.43 | 100 |
| K = 2 to 5 | 97.15 ± 0.43 | 100 |
| K = 6 | 97.22 ± 0.45 | 99.81 |
| K = 8 | 97.30 ± 0.55 | 99.59 |

The small gains at K = 6 and 8 are within the spread between splits.

### Where the numbers come from

| Numbers | Source |
|---|---|
| Error metrics | `model/error_metrics.csv`, `model/baseline_metrics.csv` |
| LUT, Fmax and energy (random operands) of the OR design | `reports/summary.csv`, reports in `reports/vivado/K*_M0/` |
| LUT, Fmax and energy (random operands) of the truncation baselines | `reports/baselines.csv`, reports in `reports/vivado/K*_M1/` and `K*_M2/` (not yet included for truncation at K = 2 and 3) |
| Energy with network operands | `reports/saif_power.csv` |
| Network accuracy | `inference/accuracy.csv` |

The OR-design reports come from a rerun of `scripts/run_all.tcl` on 31 December 2026
with the same Vivado version. It reproduced every LUT, Fmax and energy value in the paper.

LUT counts are LUT primitives. `util.rpt` lists fewer "Slice LUTs" because Vivado
packs some pairs of small LUTs into one physical LUT. Counted that way, the exact
MAC uses 104 and K = 4 uses 90, a saving of 13.5% instead of 15.4%.

## Limitations

- Energy figures are Vivado estimates, not board measurements. The network-operand
  figures use switching activity from a zero-delay simulation, which leaves out glitches.
- The exact baseline is this RTL with K = 0. A plain `a * b` has not been built for
  comparison, and Vivado may map it to a different number of LUTs.
- DSP blocks are disabled. The savings apply to LUT-based MACs, not to designs
  that map the multiplier to a DSP48 slice.
- K is fixed when the design is built and cannot change at run time.
- `en` stops accumulation but does not hold the operand and product registers, so
  they can still switch when the unit is idle.
- The MAC is unsigned. The accuracy test models a sign-magnitude datapath, on a
  small dataset.
- The unit is designed for RISC-V edge processors, but it has not been integrated
  into a core.

## How to reproduce

Without Vivado, using Icarus Verilog 12 and Python 3:

```sh
pip install numpy scikit-learn matplotlib
python3 model/model.py            # golden outputs and error metrics
scripts/run_sims_iverilog.sh      # all three testbenches, plus the waveform
python3 inference/digits_eval.py  # network accuracy
python3 docs/make_figures.py      # the figures above
```

With Vivado, in the Tcl console (tested with 2018.2, part xc7a100tcsg324-1):

```tcl
cd <repo>
source scripts/run_sims.tcl       ;# every testbench must print RESULT: PASS
source scripts/run_all.tcl        ;# LUT, Fmax and power for every K
source scripts/run_baselines.tcl  ;# the same for truncation
source scripts/power_saif.tcl     ;# power with real network operands
```

Vivado results go to `results/`, which git ignores.

## Repository layout

| Path | Contents |
|---|---|
| `rtl/approx_mult8.v` | 8x8 multiplier with parameters K and MODE |
| `rtl/mac_top.v` | Pipelined MAC |
| `tb/` | Self-checking testbenches; `tb_saif.sv` streams `mem/ops.mem` for power analysis; `dump_mac.sv` records the waveform |
| `model/` | Golden model and error metrics |
| `inference/` | Quantised network: accuracy test and operand dump |
| `mem/` | Expected outputs and the real operand stream |
| `scripts/` | Vivado and Icarus Verilog flows |
| `reports/` | Committed Vivado results |
| `docs/` | Figures and the script that draws them |

## Paper

Venkadalakshmi R, C. Gnana Kousalya and Pandimeena R, "FPGA Implementation of a
Significance-Aware Approximate MAC Unit Designed for RISC-V Edge-AI Processors",
presented at ETECIS 2026, 18-19 December 2026. Publication is in process.

## License

MIT (see `LICENSE`).
