#!/usr/bin/env python3
"""Draws the README figures into docs/img/ (needs matplotlib).

  architecture.svg  block diagram of rtl/approx_mult8.v and rtl/mac_top.v
  waveform.svg      redrawn from results/sim_iverilog/tb_mac.vcd
                    (run scripts/run_sims_iverilog.sh first)
  tradeoff.svg      from reports/*.csv and model/baseline_metrics.csv
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMG = os.path.join(HERE, "img")

INK, MUTED, GRID = "#191919", "#666666", "#dddddd"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
BLUE_FILL, GREY_FILL = "#e3eefb", "#f3f3f3"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "text.color": INK, "svg.hashsalt": "approx-mac"})


def save(fig, name):
    fig.savefig(os.path.join(IMG, name), facecolor="white",
                bbox_inches="tight", pad_inches=0.15, metadata={"Date": None})
    plt.close(fig)


# ---------------------------------------------------------------- architecture
def architecture(k=4):
    fig, (top, bot) = plt.subplots(2, 1, figsize=(10.5, 8.2),
                                   gridspec_kw={"height_ratios": [1, 1.05]})

    # (a) partial-product matrix, column 0 on the right
    top.set_title(f"(a) Partial-product matrix, K = {k}", loc="left", fontsize=11, weight="bold")
    top.add_patch(Rectangle((-k + 0.5, -0.6), k, 8.2, color="#fdeee6", lw=0))
    for j in range(8):
        for i in range(8):
            c = i + j
            low = c < k
            top.add_patch(Circle((-c, j), 0.27, lw=1.6, edgecolor=ORANGE if low else BLUE,
                                 facecolor="white" if low else BLUE))
        top.text(1.0, j, f"b[{j}]", va="center", fontsize=9, color=MUTED)
    for c in range(15):
        top.text(-c, -1.05, str(c), ha="center", va="center", fontsize=9, color=MUTED)
    top.text(-15.0, -1.05, "column i + j", ha="right", va="center", fontsize=9, color=MUTED)
    top.add_patch(Circle((-19.6, 1.4), 0.27, lw=1.6, edgecolor=BLUE, facecolor=BLUE))
    top.text(-19.0, 1.4, "summed exactly", va="center")
    top.add_patch(Circle((-19.6, 2.6), 0.27, lw=1.6, edgecolor=ORANGE, facecolor="white"))
    top.text(-19.0, 2.6, "OR-ed per column,\nno carry out", va="center")
    top.set_xlim(-20.2, 2.2)
    top.set_ylim(7.8, -1.6)

    # (b) pipelined datapath
    bot.set_title("(b) Three-stage MAC datapath (mac_top)", loc="left", fontsize=11, weight="bold")

    def box(x, y, w, h, text, fill="white", edge=INK, size=9.5):
        bot.add_patch(Rectangle((x, y), w, h, facecolor=fill, edgecolor=edge, lw=1.4, zorder=3))
        bot.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, zorder=4)

    def reg(x, y, h, text, w=1.15):
        box(x, y, w, h, text, GREY_FILL)
        bot.add_patch(Polygon([(x + w / 2 - .14, y), (x + w / 2 + .14, y), (x + w / 2, y + .22)],
                              closed=True, facecolor="white", edgecolor=INK, lw=1, zorder=5))

    def wire(*pts, label=None, at=None, arrow=True):
        for p, q in zip(pts[:-2], pts[1:-1]):
            bot.plot(*zip(p, q), color=INK, lw=1.3, zorder=2, solid_capstyle="round")
        p, q = pts[-2:]
        if arrow:
            bot.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=11, color=INK,
                                          lw=1.3, shrinkA=0, shrinkB=0, zorder=2))
        else:
            bot.plot(*zip(p, q), color=INK, lw=1.3, zorder=2)
        if label:
            bot.text(*at, label, ha="center", va="bottom", fontsize=8.5, color=MUTED)

    # stage bands
    for x0, x1, name in ((0.95, 2.75, "stage 0"), (2.75, 9.35, "stage 1"), (9.35, 15.0, "stage 2")):
        bot.text((x0 + x1) / 2, 6.35, name, ha="center", fontsize=9.5, color=MUTED)
        if x0 > 1:
            bot.plot([x0, x0], [-0.1, 6.2], color=GRID, lw=1.2, ls=(0, (4, 3)), zorder=0)

    # operands
    for y, n in ((4.6, "a"), (2.9, "b")):
        bot.text(0.0, y + .4, n, ha="center", va="center", weight="bold")
        wire((0.2, y + .4), (1.2, y + .4), label="8", at=(0.65, y + .43))
        reg(1.2, y, .8, n + "_r")

    # multiplier
    bot.add_patch(Rectangle((3.2, 2.3), 4.45, 3.7, facecolor=BLUE_FILL, edgecolor=BLUE, lw=1.4, zorder=1))
    bot.text(5.47, 5.72, "approx_mult8 (MODE = 0)", ha="center", va="center", fontsize=9, weight="bold")
    box(3.95, 4.35, 2.3, .95, "exact sum of\ncolumns ≥ K")
    box(3.95, 2.65, 2.3, .95, "OR per column,\ncolumns < K", edge=ORANGE, size=9)
    wire((2.35, 5.0), (3.95, 5.0))
    wire((3.45, 5.0), (3.45, 3.3), (3.95, 3.3))
    wire((2.35, 3.0), (3.95, 3.0))
    wire((3.7, 3.0), (3.7, 4.6), (3.95, 4.6))
    for p in ((3.45, 5.0), (3.7, 3.0)):
        bot.plot(*p, "o", ms=4, color=INK, zorder=4)
    box(6.75, 3.55, .75, .9, "join", size=9)
    wire((6.25, 4.82), (7.12, 4.82), (7.12, 4.45), label="hi", at=(6.6, 4.85))
    wire((6.25, 3.12), (7.12, 3.12), (7.12, 3.55), label="lo", at=(6.6, 3.15))
    wire((7.5, 4.0), (8.1, 4.0), label="16", at=(7.93, 4.05))
    reg(8.1, 3.55, .9, "p_r", w=1.0)

    # accumulator
    wire((9.1, 4.0), (10.2, 4.0), label="16", at=(9.75, 4.03))
    bot.add_patch(Circle((10.5, 4.0), .3, facecolor="white", edgecolor=INK, lw=1.4, zorder=3))
    bot.text(10.5, 4.0, "+", ha="center", va="center", fontsize=13, zorder=4)
    bot.add_patch(Polygon([(11.5, 5.0), (12.0, 4.6), (12.0, 3.1), (11.5, 2.7)], closed=True,
                          facecolor="white", edgecolor=INK, lw=1.4, zorder=3))
    bot.text(11.75, 3.85, "mux", ha="center", va="center", rotation=90, fontsize=9, zorder=4)
    wire((10.8, 4.0), (11.5, 4.0))
    wire((9.8, 4.0), (9.8, 3.1), (11.5, 3.1), label="load on clear", at=(10.55, 2.72))
    bot.plot(9.8, 4.0, "o", ms=4, color=INK, zorder=4)
    wire((12.0, 3.85), (12.7, 3.85))
    reg(12.7, 3.4, .9, "acc", w=1.15)
    wire((13.85, 3.85), (15.0, 3.85), label="24", at=(14.65, 3.88))
    bot.text(15.1, 3.85, "acc", va="center", weight="bold")
    wire((14.25, 3.85), (14.25, 5.5), (10.5, 5.5), (10.5, 4.3))
    bot.plot(14.25, 3.85, "o", ms=4, color=INK, zorder=4)

    # control
    bot.text(0.0, .7, "en\nclear", ha="center", va="center", weight="bold")
    wire((0.35, .7), (1.2, .7))
    reg(1.2, .1, 1.2, "en_r\nclr_r\n")
    wire((2.35, .7), (8.1, .7))
    reg(8.1, .1, 1.2, "en_p\nclr_p\n", w=1.0)
    wire((9.1, .7), (11.75, .7), (11.75, 2.9))
    wire((11.75, .7), (13.27, .7), (13.27, 3.4))
    bot.plot(11.75, .7, "o", ms=4, color=INK, zorder=4)
    bot.text(11.6, 1.5, "select", ha="right", fontsize=8.5, color=MUTED)
    bot.text(13.4, 1.5, "enable", ha="left", fontsize=8.5, color=MUTED)
    bot.set_xlim(-0.5, 15.8)
    bot.set_ylim(-0.2, 6.7)

    for ax in (top, bot):
        ax.set_aspect("equal")
        ax.axis("off")
    fig.subplots_adjust(hspace=0.08)
    save(fig, "architecture.svg")


# -------------------------------------------------------------------- waveform
def read_vcd(path, wanted):
    """Returns {hierarchical name: [(time_ps, value or None if x/z), ...]}."""
    ids, scope, changes, t = {}, [], {n: [] for n in wanted}, 0
    with open(path) as f:
        for line in f:
            tok = line.split()
            if not tok:
                continue
            if tok[0] == "$scope":
                scope.append(tok[2])
            elif tok[0] == "$upscope":
                scope.pop()
            elif tok[0] == "$var":
                name = ".".join(scope + [tok[4]])
                if name in changes:
                    ids.setdefault(tok[3], []).append(name)
            elif line[0] == "#":
                t = int(line[1:])
            elif line[0] in "01xzbB":
                bits, code = (tok[0][1:], tok[1]) if line[0] in "bB" else (line[0], line[1:].strip())
                for name in ids.get(code, []):
                    value = int(bits, 2) if set(bits) <= {"0", "1"} else None
                    changes[name].append((t, value))
    missing = [n for n, c in changes.items() if not c]
    if missing:
        raise SystemExit(f"signals not found in {path}: {missing}")
    return changes


def segments(changes, t0, t1):
    """Constant-value segments (start, end, value) inside [t0, t1]."""
    out = []
    ends = [c[0] for c in changes[1:]] + [t1]
    for (start, value), end in zip(changes, ends):
        start, end = max(start, t0), min(end, t1)
        if end <= start:
            continue
        if out and out[-1][2] == value:
            out[-1] = (out[-1][0], end, value)
        else:
            out.append((start, end, value))
    return out


def waveform():
    vcd = os.path.join(ROOT, "results", "sim_iverilog", "tb_mac.vcd")
    rows = [("clk", "tb_mac.clk", INK), ("clear", "tb_mac.clear", INK), ("en", "tb_mac.en", INK),
            ("a", "tb_mac.a", INK), ("b", "tb_mac.b", INK),
            ("p_r  (K = 0)", "tb_mac.u_exact.p_r", BLUE), ("p_r  (K = 4)", "tb_mac.u_approx.p_r", ORANGE),
            ("acc  (K = 0)", "tb_mac.acc_exact", BLUE), ("acc  (K = 4)", "tb_mac.acc_approx", ORANGE)]
    sig = read_vcd(vcd, [r[1] for r in rows])
    panels = [(35, 115, "(a) Pipeline fill: the first product reaches acc on the third clock edge"),
              (185, 285, "(b) End of the 16-term dot product, then clear starts the next one")]
    fig, axes = plt.subplots(2, 1, figsize=(10.5, 8.4))
    for ax, (n0, n1, title) in zip(axes, panels):
        t0, t1 = n0 * 1000, n1 * 1000
        ax.set_title(title, loc="left", fontsize=11, weight="bold")
        for t, v in sig["tb_mac.clk"]:
            if v == 1 and t0 < t < t1:
                ax.axvline(t, color=GRID, lw=0.8, zorder=0)
        for r, (label, name, color) in enumerate(rows):
            y = -r
            ax.text(t0 - 0.012 * (t1 - t0), y + .3, label, ha="right", va="center", fontsize=9.5)
            segs = segments(sig[name], t0, t1)
            if label in ("clk", "clear", "en"):
                xs, ys = [], []
                for s, e, v in segs:
                    xs += [s, e]
                    ys += [y + .6 * v] * 2
                ax.plot(xs, ys, color=color, lw=1.4, solid_joinstyle="miter")
                continue
            d = 0.004 * (t1 - t0)
            for s, e, v in segs:
                ax.add_patch(Polygon([(s, y + .3), (s + d, y + .6), (e - d, y + .6), (e, y + .3),
                                      (e - d, y), (s + d, y)], closed=True, facecolor="white",
                                     edgecolor=color, lw=1.3, zorder=2))
                ax.text((s + e) / 2, y + .29, "x" if v is None else str(v), ha="center",
                        va="center", fontsize=8.5, zorder=3)
        ax.set_xlim(t0, t1)
        ax.set_ylim(-len(rows) + .8, .8)
        ax.set_yticks([])
        ax.set_xticks(range(t0, t1 + 1, 10000), [str(t // 1000) for t in range(t0, t1 + 1, 10000)])
        ax.tick_params(length=0, labelsize=8.5, labelcolor=MUTED)
        ax.set_xlabel("simulation time (ns)", fontsize=9, color=MUTED)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.subplots_adjust(hspace=0.32)
    save(fig, "waveform.svg")


# ------------------------------------------------------------------- trade-off
def tradeoff():
    def table(*path):
        with open(os.path.join(ROOT, *path)) as f:
            return {(int(r["K"]), int(r["MODE"])): r for r in csv.DictReader(f)}

    med = {c: float(r["MED"]) for c, r in table("model", "baseline_metrics.csv").items()}
    power = {c: float(r["Pdyn_vectorless_mW"]) for c, r in table("reports", "saif_power.csv").items()}
    power.update({c: float(r["Pdyn_100MHz_mW"]) for c, r in table("reports", "baselines.csv").items()})
    energy = {c: 10 * p for c, p in power.items()}      # mW at 100 MHz -> pJ per MAC

    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    ax.axhline(energy[0, 0], color=MUTED, lw=1.2, ls=(0, (5, 3)))
    ax.text(2.1, energy[0, 0] + .15, f"exact MAC (K = 0), {energy[0, 0]:.2f} pJ", fontsize=9, color=MUTED)
    series = [(0, "OR compression (this design)", BLUE, "o"), (1, "Truncation", ORANGE, "s"),
              (2, "Truncation + constant", AQUA, "^")]
    for mode, name, color, marker in series:
        ks = (4, 6, 8)
        ax.plot([med[k, mode] for k in ks], [energy[k, mode] for k in ks], color=color, lw=2,
                marker=marker, ms=9, mec="white", mew=1.5, label=name)
        for k in ks:
            below = mode == 2 or (mode == 1 and k == 4)
            ax.annotate(f"K={k}", (med[k, mode], energy[k, mode]), textcoords="offset points",
                        xytext=(-4, -17) if below else (0, 10), ha="center", fontsize=9)
    ax.set_xscale("log")
    ax.set_xlim(2, 700)
    ax.set_ylim(10, 22.6)
    ax.set_xticks([3, 10, 30, 100, 300], ["3", "10", "30", "100", "300"])
    ax.minorticks_off()
    ax.set_xlabel("Mean error distance (log scale)")
    ax.set_ylabel("Dynamic energy per MAC (pJ)")
    ax.grid(color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelcolor=MUTED)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.legend(frameon=False, loc="lower left", fontsize=9)
    save(fig, "tradeoff.svg")


if __name__ == "__main__":
    os.makedirs(IMG, exist_ok=True)
    architecture()
    waveform()
    tradeoff()
