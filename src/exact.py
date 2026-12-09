"""Exact (brute-force) solvers, used as ground truth on small instances.

Both enumerate all 2^T subsets of tests, so they are only practical for small T
and refuse instances with more than MAX_EXACT_TESTS tests. Their purpose is to measure the greedy algorithms' empirical
approximation ratio, not to be used on real suites.

Complexity: O(2^T * T * F).
"""
from __future__ import annotations

from itertools import combinations

from .model import BudgetResult, CoverResult, Instance, fits

MAX_EXACT_TESTS = 22


def _check_size(instance: Instance) -> None:
    if len(instance.tests) > MAX_EXACT_TESTS:
        raise ValueError(
            f"Exact search over {len(instance.tests)} tests is infeasible "
            f"(limit {MAX_EXACT_TESTS})."
        )


def exact_min_cost(instance: Instance) -> CoverResult:
    """Minimum total runtime subset covering every coverable changed function."""
    _check_size(instance)
    target = set(instance.coverable_changed())
    best: tuple = ()
    best_cost = float("inf")
    for r in range(len(instance.tests) + 1):
        for combo in combinations(instance.tests, r):
            cost = sum(t.runtime for t in combo)
            if cost >= best_cost:
                continue
            cov: set = set()
            for t in combo:
                cov |= t.covered_functions
            if target <= cov:
                best, best_cost = combo, cost
    return CoverResult(
        selected=list(best),
        # The full suite always covers the target, so best_cost is finite.
        total_runtime=best_cost,
        uncovered_functions=instance.uncoverable_changed(),
    )


def exact_budgeted(instance: Instance, budget: float) -> BudgetResult:
    """Subset with runtime <= budget covering the most changed functions."""
    _check_size(instance)
    target = set(instance.coverable_changed())
    best: tuple = ()
    best_cov: set = set()
    best_cost = 0.0
    for r in range(len(instance.tests) + 1):
        for combo in combinations(instance.tests, r):
            cost = sum(t.runtime for t in combo)
            if not fits(cost, budget):
                continue
            cov: set = set()
            for t in combo:
                cov |= t.covered_functions & target
            if len(cov) > len(best_cov) or (
                len(cov) == len(best_cov) and cost < best_cost
            ):
                best, best_cov, best_cost = combo, cov, cost
    return BudgetResult(
        selected=list(best),
        total_runtime=best_cost,
        covered_functions=frozenset(best_cov),
        target_size=len(target),
    )
