#!/usr/bin/env python3
"""Dump the real operand stream of the quantised MLP for activity-based power.

Uses the same model, quantisation and split as digits_eval.py (seed 0) and
writes the (activation, |weight|) pairs that a single MAC unit would see
when computing both layers for the first N_IMG test images, one dot product
after another (clear asserted on the first term of each dot product).

Output: mem/ops.mem, one 5-hex-digit word per cycle = {3'b0, clear, a, b}
        and prints the operand statistics.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import digits_eval as de
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
import warnings
from sklearn.exceptions import ConvergenceWarning

N_IMG = 20
SEED = 0

d = load_digits()
X = np.rint(d.data * 255.0 / 16.0).astype(np.int64)
Xtr, Xte, ytr, yte = train_test_split(X, d.target, test_size=0.3, random_state=SEED, stratify=d.target)
with warnings.catch_warnings():
    warnings.simplefilter("ignore", ConvergenceWarning)
    mlp = MLPClassifier(hidden_layer_sizes=(32,), activation="relu", max_iter=600,
                        random_state=SEED).fit(Xtr / 255.0, ytr)
W1, W2 = mlp.coefs_
b1, b2 = mlp.intercepts_
m1, s1, sw1 = de.quant_w(W1)
m2, s2, sw2 = de.quant_w(W2)
sx = 1.0 / 255.0
h_tr = np.maximum(0, de.qlayer(Xtr, m1, s1, 0) * sx * sw1 + b1)
sh = h_tr.max() / 255.0

words = []
for n in range(N_IMG):
    x = Xte[n]
    for j in range(m1.shape[1]):                 # layer 1: 32 dot products of 64 terms
        for i in range(64):
            words.append(((i == 0) << 16) | (int(x[i]) << 8) | int(m1[i, j]))
    h = np.maximum(0, de.qlayer(Xte[n:n+1], m1, s1, 0) * sx * sw1 + b1)
    hq = np.clip(np.rint(h / sh), 0, 255).astype(np.int64)[0]
    for j in range(m2.shape[1]):                 # layer 2: 10 dot products of 32 terms
        for i in range(32):
            words.append(((i == 0) << 16) | (int(hq[i]) << 8) | int(m2[i, j]))

os.makedirs(os.path.join(ROOT, "mem"), exist_ok=True)
with open(os.path.join(ROOT, "mem", "ops.mem"), "w") as f:
    for w in words:
        f.write(f"{w:05x}\n")
a = np.array([(w >> 8) & 255 for w in words]); b = np.array([w & 255 for w in words])
print(f"{len(words)} MAC cycles from {N_IMG} images")
print(f"activation = 0: {100*(a==0).mean():.1f}%   weight magnitude = 0: {100*(b==0).mean():.1f}%   "
      f"product = 0: {100*((a==0)|(b==0)).mean():.1f}%")
print(f"mean activation {a.mean():.1f}, mean |weight| {b.mean():.1f}")
