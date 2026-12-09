"""Print every number quoted in the report from data/results/*.csv.

Usage:  python -m experiments.summarize

Run experiments.run_experiments first. Timings depend on the machine; every
other number is determined by the seeds.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from statistics import correlation, mean, median

RES = Path(__file__).resolve().parent.parent / "data" / "results"


def read(name):
    with open(RES / name) as fh:
        return list(csv.DictReader(fh))


def col(rows, key):
    return [float(r[key]) for r in rows]


def by(rows, key):
    """Group rows by the value of ``key``, in sorted numeric order."""
    groups = {}
    for r in rows:
        groups.setdefault(float(r[key]), []).append(r)
    return sorted(groups.items())


def is_opt(rows, key):
    return sum(abs(float(r[key]) - 1) < 1e-9 for r in rows)


def e1():
    rows = read("e1_quality.csv")
    print(f"E1  {len(rows)} instances")
    print(f"  greedy/OPT: mean {mean(col(rows, 'ratio')):.3f}  max {max(col(rows, 'ratio')):.3f}"
          f"  optimal {is_opt(rows, 'ratio')}/{len(rows)}")
    improved = sum(float(r["greedy_pruned"]) < float(r["greedy"]) - 1e-9 for r in rows)
    print(f"  pruned/OPT: mean {mean(col(rows, 'ratio_pruned')):.3f}"
          f"  optimal {is_opt(rows, 'ratio_pruned')}/{len(rows)}  improved {improved}")
    for ov, g in by(rows, "overlap"):
        per_dist = {d: mean(col([r for r in g if r["cost_dist"] == d], "ratio"))
                    for d in ("uniform", "skewed")}
        print(f"  skew {ov}: uniform {per_dist['uniform']:.3f}  skewed {per_dist['skewed']:.3f}"
              f"  coverable target {mean(col(g, 'coverable')):.2f}")


def e2():
    rows = read("e2_scalability.csv")
    means = {}
    print("E2  mean selection time (s)")
    for n, g in by(rows, "n_tests"):
        means[n] = {k: mean(col(g, k)) for k in ("greedy_sec", "lazy_sec", "budgeted_sec")}
        print(f"  T={n:>5.0f}: greedy {means[n]['greedy_sec']:.4f}  lazy {means[n]['lazy_sec']:.4f}"
              f"  budgeted {means[n]['budgeted_sec']:.4f}"
              f"  tests selected {mean(col(g, 'n_selected')):.0f}")
    for k in ("greedy_sec", "lazy_sec"):
        growth = means[4000][k] / means[1000][k]
        print(f"  {k}: 1000 -> 4000 tests grows {growth:.1f}x, exponent {math.log(growth, 4):.2f}")


def e3():
    rows = read("e3_savings.csv")
    methods = ["relevant_only", "random", "reverse_delete", "greedy", "greedy_pruned"]
    print("E3  selected runtime as % of the full suite; selection time in ms")
    for ov, g in by(rows, "overlap"):
        full = mean(col(g, "run_all"))
        print(f"  skew {ov}: " + "  ".join(f"{m} {100 * mean(col(g, m)) / full:.1f}%" for m in methods))
        print("            " + "  ".join(f"{k} {1000 * mean(col(g, k)):.1f}"
                                         for k in ("greedy_sec", "prune_sec", "reverse_delete_sec")))


def e4():
    rows = read("e4_budgeted.csv")
    print(f"E4  {len(rows)} suite-budget settings; k=3 matches OPT in "
          f"{sum(r['greedy_k3'] == r['opt'] for r in rows)}")
    for frac, g in by(rows, "budget_frac"):
        ratios = [float(r["greedy_k1"]) / float(r["opt"]) if float(r["opt"]) else 1.0 for r in g]
        print(f"  budget {frac:.2f}: OPT covers {mean(col(g, 'opt')):.1f} of {mean(col(g, 'target')):.1f}"
              f"  k1/OPT mean {mean(ratios):.3f} min {min(ratios):.3f}"
              f"  k1 optimal {sum(r['greedy_k1'] == r['opt'] for r in g)}/{len(g)}"
              f"  k3 optimal {sum(r['greedy_k3'] == r['opt'] for r in g)}/{len(g)}")
    k1, k3 = mean(col(rows, "k1_sec")), mean(col(rows, "k3_sec"))
    print(f"  selection time: k1 {1000 * k1:.3f} ms  k3 {1000 * k3:.2f} ms  ({k3 / k1:.0f}x)")


def e5():
    rows = read("e5_overlap_diagnosis.csv")
    print("E5  means over seeds")
    print(f"  forced cost vs greedy cost, all instances: r = "
          f"{correlation(col(rows, 'forced_cost'), col(rows, 'greedy_cost')):.2f}")
    for ov, g in by(rows, "overlap"):
        share = mean(f / c for f, c in zip(col(g, "forced_cost"), col(g, "greedy_cost")))
        forced = col(g, "forced_cost")
        r = correlation(forced, col(g, "greedy_cost")) if len(set(forced)) > 1 else float("nan")
        bounds = [float(x["ratio_upper_bound"]) for x in g if x["ratio_upper_bound"]]
        bound = (f"greedy/OPT <= {median(bounds):.2f} (median of {len(bounds)}/{len(g)}"
                 f" instances with a forced test)" if bounds else "no forced tests")
        print(f"  skew {ov}: median coverers {mean(col(g, 'median_coverers')):.2f}"
              f"  fns with 1 coverer {mean(col(g, 'unique_cover_fns')):.2f}"
              f"  forced {mean(forced):.1f}  greedy {mean(col(g, 'greedy_cost')):.1f}"
              f"  share {100 * share:.0f}%  uncoverable {mean(col(g, 'uncoverable')):.2f}"
              f"  selected {mean(col(g, 'greedy_n_selected')):.1f}"
              f"  mean test runtime {mean(col(g, 'greedy_mean_test_runtime')):.2f}"
              f"  hits/test {mean(col(g, 'mean_target_hits_per_relevant_test')):.2f}  r {r:.2f}")
        print(f"            {bound}")


if __name__ == "__main__":
    for section in (e1, e2, e3, e4, e5):
        section()
        print()
