"""Turn data/results/*.csv into figures for the report.

Usage:  python -m experiments.plot_results
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RES = Path(__file__).resolve().parent.parent / "data" / "results"


def read(name):
    with open(RES / name) as fh:
        return list(csv.DictReader(fh))


def group_mean(rows, key, val, filt=None):
    acc = defaultdict(list)
    for r in rows:
        if filt and not filt(r):
            continue
        acc[float(r[key])].append(float(r[val]))
    xs = sorted(acc)
    return xs, [mean(acc[x]) for x in xs]


def save(fig, name):
    fig.tight_layout()
    fig.savefig(RES / name, dpi=150)
    plt.close(fig)
    print(f"wrote {RES / name}")


def plot_e1():
    rows = read("e1_quality.csv")
    fig, ax = plt.subplots(figsize=(5, 3.5))
    for dist in ["uniform", "skewed"]:
        for col, style in [("ratio", "-o"), ("ratio_pruned", "--s")]:
            xs, ys = group_mean(rows, "overlap", col, lambda r, d=dist: r["cost_dist"] == d)
            ax.plot(xs, ys, style, label=f"{dist}, {'pruned' if 'pruned' in col else 'greedy'}")
    ax.axhline(1.0, color="gray", lw=0.8)
    ax.set(xlabel="popularity skew (overlap knob)", ylabel="mean cost / OPT",
           title="E1: greedy solution quality")
    ax.legend(fontsize=7)
    save(fig, "e1_quality.png")


def plot_e2():
    rows = read("e2_scalability.csv")
    fig, ax = plt.subplots(figsize=(5, 3.5))
    for col, label in [("greedy_sec", "min-cost greedy"),
                       ("lazy_sec", "lazy min-cost greedy"),
                       ("budgeted_sec", "budgeted greedy")]:
        xs, ys = group_mean(rows, "n_tests", col)
        ax.plot(xs, ys, "-o", label=label)
    ax.set(xscale="log", yscale="log", xlabel="number of tests",
           ylabel="selection time (s)", title="E2: scalability")
    ax.legend()
    save(fig, "e2_scalability.png")


def plot_e3():
    rows = read("e3_savings.csv")
    methods = ["run_all", "relevant_only", "random", "reverse_delete",
               "greedy", "greedy_pruned"]
    fig, ax = plt.subplots(figsize=(5, 3.5))
    width = 0.38
    for i, ov in enumerate(["0.0", "1.0"]):
        sub = [r for r in rows if r["overlap"] == ov]
        vals = [mean(float(r[m]) for r in sub) for m in methods]
        ax.bar([j + i * width for j in range(len(methods))], vals, width,
               label=f"overlap={ov}")
    ax.set_xticks([j + width / 2 for j in range(len(methods))], methods,
                  fontsize=7, rotation=20)
    # Log scale: run_all is ~40x greedy, which would flatten the bars we compare.
    ax.set(yscale="log", ylabel="mean selected runtime (log scale)",
           title="E3: runtime vs baselines")
    ax.legend()
    save(fig, "e3_savings.png")


def plot_e4():
    rows = read("e4_budgeted.csv")
    fig, ax = plt.subplots(figsize=(5, 3.5))
    # OPT is drawn thick and faded underneath, since greedy_k3 often overlaps it.
    xs, ys = group_mean(rows, "budget_frac", "opt")
    ax.plot(xs, ys, "-", color="gray", lw=6, alpha=0.4, label="opt")
    for col, style in [("greedy_k3", "-o"), ("greedy_k1", "--s")]:
        xs, ys = group_mean(rows, "budget_frac", col)
        ax.plot(xs, ys, style, label=col)
    ax.set(xlabel="budget (fraction of full suite runtime)",
           ylabel="mean functions covered", title="E4: budgeted max coverage")
    ax.legend()
    save(fig, "e4_budgeted.png")


def plot_e5():
    """Greedy cost split into unavoidable (forced) cost and the rest, by overlap."""
    rows = read("e5_overlap_diagnosis.csv")
    xs, forced = group_mean(rows, "overlap", "forced_cost")
    _, total = group_mean(rows, "overlap", "greedy_cost")
    _, uncov = group_mean(rows, "overlap", "uncoverable")
    rest = [t - f for t, f in zip(total, forced)]
    labels = [f"{x:g}" for x in xs]
    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.bar(labels, forced, label="forced (only test covering some change)",
           color="#c0504d")
    ax.bar(labels, rest, bottom=forced, label="other selected tests", color="#4f81bd")
    for i, (t, u) in enumerate(zip(total, uncov)):
        ax.text(i, t + 1, f"{u:.0f} uncov.", ha="center", fontsize=7)
    ax.set(xlabel="popularity skew (overlap knob)", ylabel="mean greedy runtime",
           title="E5: forced tests drive cost at high overlap",
           ylim=(0, max(total) * 1.15))
    ax.legend(fontsize=7, loc="upper left")
    save(fig, "e5_overlap_diagnosis.png")


if __name__ == "__main__":
    plot_e1()
    plot_e2()
    plot_e3()
    plot_e4()
    plot_e5()
