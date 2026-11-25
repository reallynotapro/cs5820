"""Command-line interface.

Examples::

    # Min-cost cover (default)
    python -m src.cli data/example_small.json

    # Budgeted max coverage with a 5-second budget
    python -m src.cli data/example_small.json --budget 5

    # Compare against the exact optimum (small instances only)
    python -m src.cli data/example_small.json --exact
"""
from __future__ import annotations

import argparse
import sys

from .baseline import run_all
from .budgeted import budgeted_max_coverage
from .exact import exact_budgeted, exact_min_cost
from .greedy import greedy_min_cost, remove_redundant
from .io_utils import load_instance


def _fmt(ids) -> str:
    return ", ".join(ids) if ids else "(none)"


def main(argv: list | None = None) -> int:
    p = argparse.ArgumentParser(description="Regression test suite optimizer")
    p.add_argument("input", help="Path to instance JSON")
    p.add_argument("--budget", type=float, help="Time budget (enables budgeted mode)")
    p.add_argument("--exact", action="store_true", help="Also compute exact optimum")
    p.add_argument("--prune", action="store_true",
                   help="Remove redundant tests after greedy (min-cost mode)")
    args = p.parse_args(argv)

    inst = load_instance(args.input)
    full = run_all(inst)
    print(f"Tests: {len(inst.tests)}   Changed functions: {len(inst.changed_functions)}")
    print(f"Full suite runtime: {full.total_runtime:.3f}")
    blind = sorted(inst.uncoverable_changed())
    print(f"Uncoverable changed functions: {_fmt(blind)}\n")

    if args.budget is None:
        res = greedy_min_cost(inst)
        if args.prune:
            res = remove_redundant(res, inst)
        print("[Greedy min-cost cover]")
        print(f"  Selected tests : {_fmt(res.selected_ids)}")
        print(f"  Total runtime  : {res.total_runtime:.3f} "
              f"({100 * res.total_runtime / full.total_runtime:.1f}% of full suite)")
        print(f"  Uncovered      : {_fmt(sorted(res.uncovered_functions))}")
        if args.exact:
            opt = exact_min_cost(inst)
            ratio = res.total_runtime / opt.total_runtime if opt.total_runtime else 1.0
            print("[Exact optimum]")
            print(f"  Selected tests : {_fmt(opt.selected_ids)}")
            print(f"  Total runtime  : {opt.total_runtime:.3f}")
            print(f"  Greedy / OPT   : {ratio:.3f}")
    else:
        res = budgeted_max_coverage(inst, args.budget)
        print(f"[Greedy budgeted max coverage, budget={args.budget}]")
        print(f"  Selected tests : {_fmt(res.selected_ids)}")
        print(f"  Total runtime  : {res.total_runtime:.3f}")
        print(f"  Covered        : {res.num_covered}/{res.target_size} coverable changed functions")
        if args.exact:
            opt = exact_budgeted(inst, args.budget)
            ratio = res.num_covered / opt.num_covered if opt.num_covered else 1.0
            print("[Exact optimum]")
            print(f"  Selected tests : {_fmt(opt.selected_ids)}")
            print(f"  Covered        : {opt.num_covered}/{opt.target_size}")
            print(f"  Greedy / OPT   : {ratio:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
