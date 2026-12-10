#!/usr/bin/env python3
"""Inference-accuracy evaluation of the approximate multiplier.

Dataset : scikit-learn 'digits' (1,797 handwritten digits, 8x8 pixels).
Model   : MLP 64-32-10 (ReLU), trained in floating point, then
          post-training quantised: activations unsigned 8-bit (0..255),
          weights sign-magnitude with an 8-bit magnitude (0..255).
MACs    : every product in both layers is |w_q| x a_q computed by the
          bit-exact approximate multiplier model (model.py) for each K;
          the weight sign is applied to the product (sign-magnitude
          accumulation). Biases and rescaling are in floating point.
Repeats : 5 random train/test splits (70/30) and trainings.
Output  : inference/accuracy.csv
"""
import csv, os, sys, warnings
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.exceptions import ConvergenceWarning

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "model"))
from model import approx_mult

KS = (0, 2, 3, 4, 5, 6, 8)
SEEDS = range(5)

# 256x256 product tables, one per K
A = np.arange(256)
TABLE = {k: np.array([[approx_mult(a, b, k) for b in range(256)] for a in range(256)],
                     dtype=np.int64) for k in KS}

def qlayer(xq, wq_mag, wq_sign, k):
    """Integer MAC: sum_i sign_ij * M_K(x_i, |w_ij|).  xq: (N,I), w: (I,J)."""
    N, I = xq.shape
    J = wq_mag.shape[1]
    acc = np.zeros((N, J), dtype=np.int64)
    T = TABLE[k]
    for i in range(I):
        acc += wq_sign[i] * T[xq[:, i][:, None], wq_mag[i][None, :]]
    return acc

def quant_w(W):
    s = np.abs(W).max() / 255.0
    q = np.rint(W / s).astype(np.int64)
    return np.abs(q), np.sign(q), s

def run(seed):
    d = load_digits()
    X = np.rint(d.data * 255.0 / 16.0).astype(np.int64)        # uint8 pixels
    Xtr, Xte, ytr, yte = train_test_split(X, d.target, test_size=0.3,
                                          random_state=seed, stratify=d.target)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        mlp = MLPClassifier(hidden_layer_sizes=(32,), activation="relu",
                            max_iter=600, random_state=seed).fit(Xtr / 255.0, ytr)
    float_acc = (mlp.predict(Xte / 255.0) == yte).mean()

    W1, W2 = mlp.coefs_
    b1, b2 = mlp.intercepts_
    m1, s1g, sw1 = quant_w(W1)
    m2, s2g, sw2 = quant_w(W2)
    sx = 1.0 / 255.0                                            # input scale
    # hidden-activation scale calibrated on the training set (exact arithmetic)
    h_tr = np.maximum(0, qlayer(Xtr, m1, s1g, 0) * sx * sw1 + b1)
    sh = h_tr.max() / 255.0

    res = {"float": float_acc}
    pred = {}
    for k in KS:
        h = np.maximum(0, qlayer(Xte, m1, s1g, k) * sx * sw1 + b1)
        hq = np.clip(np.rint(h / sh), 0, 255).astype(np.int64)
        z = qlayer(hq, m2, s2g, k) * sh * sw2 + b2
        pred[k] = z.argmax(1)
        res[k] = (pred[k] == yte).mean()
        res[("agree", k)] = (pred[k] == pred[0]).mean()   # same prediction as exact
    return res

if __name__ == "__main__":
    allr = [run(s) for s in SEEDS]
    rows = []
    for key in ["float"] + list(KS):
        v = np.array([r[key] for r in allr]) * 100
        ag = (np.array([r[("agree", key)] for r in allr]) * 100) if key != "float" else None
        rows.append({"config": key, "mean_acc_pct": round(v.mean(), 2),
                     "std_pct": round(v.std(ddof=1), 2),
                     "agree_with_exact_pct": "" if ag is None else round(ag.mean(), 2),
                     "per_seed": " ".join(f"{x:.2f}" for x in v)})
        print(f"{str(key):>6}: {v.mean():6.2f} % +/- {v.std(ddof=1):.2f}"
              + ("" if ag is None else f"   agree with exact: {ag.mean():6.2f} %"))
    with open(os.path.join(HERE, "accuracy.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
