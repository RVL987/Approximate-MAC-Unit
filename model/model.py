#!/usr/bin/env python3
"""Golden model for the significance-aware approximate 8x8 multiplier.

Approximation (parameter K = number of approximated LSB columns):
  - every partial-product bit a[i]&b[j] with i+j >= K is summed exactly;
  - in each column c < K the bits are OR-ed (carry-free approximate
    compression); no carry leaves the approximated region.
K = 0 is the exact multiplier.

Writes:
         mem/exp_all.mem    (all K values in KS order, index = n*65536 + a*256 + b)
         model/error_metrics.csv
"""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

def approx_mult(a, b, k):
    hi, lo = 0, 0
    for i in range(8):
        for j in range(8):
            bit = ((a >> i) & 1) & ((b >> j) & 1)
            if i + j >= k:
                hi += bit << (i + j)
            else:
                lo |= bit << (i + j)
    return hi | lo          # hi has no bits below column k, so OR == add

def trunc_mult(a, b, k, comp=False):
    """Baselines: drop the K low columns (MODE 1), optionally add C (MODE 2)."""
    hi = 0
    for i in range(8):
        for j in range(8):
            if i + j >= k:
                hi += (((a >> i) & 1) & ((b >> j) & 1)) << (i + j)
    if comp and k > 0:
        hi += ((k - 1) * 2**k + 1) // 4
    return hi

def mult(a, b, k, mode=0):
    if mode == 0:
        return approx_mult(a, b, k)
    return trunc_mult(a, b, k, comp=(mode == 2))

def metrics(k, mode=0):
    s_ed = s_red = 0.0
    n_nz = 0
    max_e = 0
    min_e = 0
    for a in range(256):
        for b in range(256):
            p = a * b
            e = p - mult(a, b, k, mode)
            s_ed += abs(e)
            max_e = max(max_e, e)
            min_e = min(min_e, e)
            if p:
                s_red += abs(e) / p
                n_nz += 1
    med = s_ed / 65536
    return {"K": k, "MODE": mode, "MED": med, "NMED_pct": 100 * med / (255 * 255),
            "MRED_pct": 100 * s_red / n_nz, "max_err": max_e, "min_err": min_e}

if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "mem"), exist_ok=True)
    rows = []
    KS = (0, 2, 3, 4, 5, 6, 8)          # must match tb_mult.sv
    with open(os.path.join(ROOT, "mem", "exp_all.mem"), "w") as f:
        for k in KS:
            for a in range(256):
                for b in range(256):
                    f.write(f"{approx_mult(a, b, k):04x}\n")
    for k in KS:
        m = metrics(k)
        rows.append(m)
        print(f"K={k}: MED={m['MED']:.4f}  NMED={m['NMED_pct']:.4f}%  "
              f"MRED={m['MRED_pct']:.4f}%  error range [{m['min_err']}, {m['max_err']}]")
    with open(os.path.join(HERE, "error_metrics.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    # ---- baselines: truncation (MODE 1) and truncation + constant (MODE 2) ----
    BASE = [(k, m) for m in (1, 2) for k in (4, 6, 8)] + [(2, 1), (3, 1)]   # must match tb_base.sv
    with open(os.path.join(ROOT, "mem", "exp_base.mem"), "w") as f:
        for k, m in BASE:
            for a in range(256):
                for b in range(256):
                    f.write(f"{mult(a, b, k, m):04x}\n")
    brows = [metrics(k, m) for k, m in [(2, 1), (3, 1)] + [(k, m) for k in (4, 6, 8) for m in (0, 1, 2)]]
    for m in brows:
        print(f"K={m['K']} MODE={m['MODE']}: MED={m['MED']:.3f} MRED={m['MRED_pct']:.3f}% "
              f"range [{m['min_err']}, {m['max_err']}]")
    with open(os.path.join(HERE, "baseline_metrics.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(brows[0]))
        w.writeheader(); w.writerows(brows)
