"""Run the empirical evaluation and write CSVs to data/results/.

Usage:
    python -m experiments.run_experiments            # full run
    python -m experiments.run_experiments --quick    # fewer seeds, for a smoke test

Each experiment answers one question from the project handout. Add or edit sweeps here;
plot_results.py turns the CSVs into figures for the report.

  E1  quality vs OPT:  greedy / exact cost ratio, varying overlap and cost skew
                       (small instances, so exact search is possible)
  E2  scalability:     selection time vs number of tests (greedy, lazy greedy,
                       budgeted greedy)
  E3  savings:         greedy vs run-all, relevant-only, random, reverse delete
                       (selected runtime and selection overhead)
  E4  budgeted:        coverage vs budget and selection time, greedy(k=1),
                       greedy(k=3), exact
  E5  overlap diagnosis: why high overlap raises greedy's absolute cost
                       (rarely covered functions, forced tests, hits per test)
"""
from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

from src.baseline import random_cover, relevant_only, run_all
from src.budgeted import budgeted_max_coverage
from src.exact import exact_budgeted, exact_min_cost
from src.generator import generate_instance
from src.greedy import greedy_min_cost, lazy_greedy_min_cost, remove_redundant

OUT = Path(__file__).resolve().parent.parent / "data" / "results"


def timed(fn, *args, **kw):
    start = time.perf_counter()
    res = fn(*args, **kw)
    return res, time.perf_counter() - start


def write_csv(name: str, rows: list) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {path} ({len(rows)} rows)")


def e1_quality(seeds):
    rows = []
    for overlap in [0.0, 0.5, 1.0, 1.5]:
        for cost_dist in ["uniform", "skewed"]:
            for seed in seeds:
                inst = generate_instance(n_tests=16, n_functions=60, n_changed=20,
                                         density=0.1, overlap=overlap,
                                         cost_dist=cost_dist, seed=seed)
                g = greedy_min_cost(inst)
                p = remove_redundant(g, inst)
                opt = exact_min_cost(inst)
                rows.append({
                    "overlap": overlap, "cost_dist": cost_dist, "seed": seed,
                    "coverable": len(inst.coverable_changed()),
                    "greedy": g.total_runtime, "greedy_pruned": p.total_runtime,
                    "opt": opt.total_runtime,
                    "ratio": g.total_runtime / opt.total_runtime if opt.total_runtime else 1.0,
                    "ratio_pruned": p.total_runtime / opt.total_runtime if opt.total_runtime else 1.0,
                })
    write_csv("e1_quality.csv", rows)


def e2_scalability(seeds):
    rows = []
    for n_tests in [100, 250, 500, 1000, 2000, 4000]:
        for seed in seeds:
            inst = generate_instance(n_tests=n_tests, n_functions=2 * n_tests,
                                     n_changed=n_tests // 5, density=0.02, seed=seed)
            g, t_g = timed(greedy_min_cost, inst)
            _, t_l = timed(lazy_greedy_min_cost, inst)
            _, t_b = timed(budgeted_max_coverage, inst,
                           0.1 * sum(t.runtime for t in inst.tests))
            rows.append({"n_tests": n_tests, "seed": seed,
                         "n_selected": len(g.selected),
                         "greedy_sec": t_g, "lazy_sec": t_l, "budgeted_sec": t_b})
    write_csv("e2_scalability.csv", rows)


def e3_savings(seeds):
    rows = []
    for overlap in [0.0, 1.0]:
        for seed in seeds:
            inst = generate_instance(n_tests=300, n_functions=1000, n_changed=50,
                                     density=0.03, overlap=overlap,
                                     cost_dist="skewed", seed=seed)
            full = run_all(inst)
            g, t_g = timed(greedy_min_cost, inst)
            p, t_p = timed(remove_redundant, g, inst)
            # Reverse delete: start from the full suite and drop redundant
            # tests, most expensive first (no greedy step at all).
            rd, t_rd = timed(remove_redundant, full, inst)
            rows.append({
                "overlap": overlap, "seed": seed, "run_all": full.total_runtime,
                "relevant_only": relevant_only(inst).total_runtime,
                "random": random_cover(inst, seed=seed).total_runtime,
                "greedy": g.total_runtime,
                "greedy_pruned": p.total_runtime,
                "reverse_delete": rd.total_runtime,
                "greedy_sec": t_g, "prune_sec": t_p, "reverse_delete_sec": t_rd,
            })
    write_csv("e3_savings.csv", rows)


def e4_budgeted(seeds):
    rows = []
    for frac in [0.05, 0.1, 0.2, 0.3, 0.5]:
        for seed in seeds:
            inst = generate_instance(n_tests=14, n_functions=50, n_changed=20,
                                     density=0.12, cost_dist="skewed", seed=seed)
            budget = frac * sum(t.runtime for t in inst.tests)
            g1, t1 = timed(budgeted_max_coverage, inst, budget, enumerate_k=1)
            g3, t3 = timed(budgeted_max_coverage, inst, budget, enumerate_k=3)
            opt = exact_budgeted(inst, budget)
            rows.append({
                "budget_frac": frac, "seed": seed, "target": opt.target_size,
                "greedy_k1": g1.num_covered, "greedy_k3": g3.num_covered,
                "opt": opt.num_covered,
                "k1_sec": t1, "k3_sec": t3,
            })
    write_csv("e4_budgeted.csv", rows)


def e5_overlap_diagnosis(seeds):
    """Why does greedy cost MORE at high overlap (E3) while being closer to OPT (E1)?

    Hypothesis: when tests cluster on popular functions, many changed functions
    are covered by only one or two tests. A test that is the *only* coverer of
    some changed function must appear in every feasible solution, so the sum of
    those tests' runtimes ("forced cost") is a lower bound on OPT that no
    algorithm can avoid.

    Competing explanation: each test simply covers fewer changed functions, so
    more tests are needed. We record both.
    """
    rows = []
    for overlap in [0.0, 0.5, 1.0, 1.5]:
        for seed in seeds:
            inst = generate_instance(n_tests=300, n_functions=1000, n_changed=50,
                                     density=0.03, overlap=overlap,
                                     cost_dist="skewed", seed=seed)
            target = inst.coverable_changed()
            coverers = {f: [t for t in inst.tests if f in t.covered_functions]
                        for f in target}
            counts = sorted(len(c) for c in coverers.values())
            forced = {c[0] for c in coverers.values() if len(c) == 1}
            hits = [len(t.covered_functions & target) for t in inst.tests]
            relevant_hits = [h for h in hits if h > 0]
            g = greedy_min_cost(inst)
            forced_cost = sum(t.runtime for t in forced)
            rows.append({
                "overlap": overlap, "seed": seed,
                "coverable": len(target),
                "uncoverable": len(inst.uncoverable_changed()),
                "unique_cover_fns": sum(1 for n in counts if n == 1),
                "rare_cover_fns": sum(1 for n in counts if n <= 2),
                "median_coverers": counts[len(counts) // 2] if counts else 0,
                "forced_tests": len(forced),
                "forced_cost": forced_cost,
                # Forced tests are in every cover, so forced_cost <= OPT and
                # greedy / forced_cost is an upper bound on greedy / OPT.
                "ratio_upper_bound": g.total_runtime / forced_cost if forced_cost else "",
                "mean_target_hits_per_relevant_test":
                    sum(relevant_hits) / len(relevant_hits) if relevant_hits else 0,
                "greedy_cost": g.total_runtime,
                "greedy_n_selected": len(g.selected),
                "greedy_mean_test_runtime":
                    g.total_runtime / len(g.selected) if g.selected else 0,
            })
    write_csv("e5_overlap_diagnosis.csv", rows)


EXPERIMENTS = {"e1": e1_quality, "e2": e2_scalability, "e3": e3_savings,
               "e4": e4_budgeted, "e5": e5_overlap_diagnosis}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only", nargs="+", choices=sorted(EXPERIMENTS),
                    help="run only these experiments, e.g. --only e3 e5")
    args = ap.parse_args()
    seeds = range(3) if args.quick else range(20)
    for name in args.only or sorted(EXPERIMENTS):
        s = (range(2) if args.quick else range(5)) if name == "e2" else seeds
        EXPERIMENTS[name](s)


if __name__ == "__main__":
    main()
