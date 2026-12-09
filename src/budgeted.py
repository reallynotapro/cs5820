"""Greedy budgeted maximum coverage.

Problem: given a time budget B, choose tests with total runtime <= B that cover
as many coverable changed functions as possible. This is the budgeted maximum
coverage problem, also NP-hard.

Algorithm (Khuller, Moss & Naor, 1999):
  1. Cost-effective greedy: repeatedly add the test with the best
     |new functions| / runtime ratio among tests that still fit in the budget.
  2. Best single test: the single feasible test covering the most functions.
  3. Return whichever of (1) and (2) covers more.

Why step 2 matters: plain ratio-greedy alone has no constant-factor guarantee.
Example: a cheap test covering 1 function (high ratio) can use up the budget,
blocking a test that would cover 100 functions. Comparing against the best
single test fixes this.

Approximation guarantee: this combined algorithm achieves at least
(1 - 1/e) / 2 ~ 0.316 of the optimum. (KMN's full (1 - 1/e) ~ 0.632 version also
enumerates all feasible triples of tests as starting points, at O(T^3) extra
cost; see ``budgeted_max_coverage(..., enumerate_k=3)``.)

Feasibility: every selected test is only added if it still fits, so the total
runtime never exceeds B.

Complexity: O(T * F) per greedy step, at most T steps -> O(T^2 * F). With
enumerate_k = k, multiply by O(T^k).
"""
from __future__ import annotations

from itertools import combinations

from .model import BudgetResult, Instance, fits


def _greedy_from(instance: Instance, budget: float, target: set, start: tuple):
    """Run cost-effective greedy starting from a fixed initial set of tests."""
    selected = list(start)
    cost = sum(t.runtime for t in selected)
    covered: set = set()
    for t in selected:
        covered |= t.covered_functions & target
    remaining = [t for t in instance.tests if t not in start]

    while True:
        best = None
        best_ratio = -1.0
        best_new: set = set()
        for t in remaining:
            if not fits(cost + t.runtime, budget):
                continue
            new = (t.covered_functions & target) - covered
            if not new:
                continue
            ratio = len(new) / t.runtime
            if (
                ratio > best_ratio
                or (ratio == best_ratio and best is not None and
                    (t.runtime, t.id) < (best.runtime, best.id))
            ):
                best, best_ratio, best_new = t, ratio, new
        if best is None:
            break
        covered |= best_new
        selected.append(best)
        cost += best.runtime
        remaining.remove(best)
    return selected, covered, cost


def budgeted_max_coverage(
    instance: Instance, budget: float, enumerate_k: int = 1
) -> BudgetResult:
    """Budgeted max coverage.

    Args:
        instance: The problem instance.
        budget: Maximum total runtime allowed.
        enumerate_k: 1 -> greedy + best single test ((1-1/e)/2 guarantee).
            3 -> also try every feasible set of up to 3 tests as a starting
            point ((1-1/e) guarantee, much slower).
    """
    target = set(instance.coverable_changed())
    best_sel, best_cov, best_cost = _greedy_from(instance, budget, target, ())

    # Candidate starting sets: all feasible subsets of size 1..enumerate_k.
    for k in range(1, enumerate_k + 1):
        for start in combinations(instance.tests, k):
            if not fits(sum(t.runtime for t in start), budget):
                continue
            if enumerate_k == 1:
                # Best-single-test candidate: do NOT extend it greedily, to
                # exactly match the classic (1-1/e)/2 algorithm.
                sel = list(start)
                cov = set(start[0].covered_functions & target)
                cost = start[0].runtime
            else:
                sel, cov, cost = _greedy_from(instance, budget, target, start)
            if len(cov) > len(best_cov) or (
                len(cov) == len(best_cov) and cost < best_cost
            ):
                best_sel, best_cov, best_cost = sel, cov, cost

    return BudgetResult(
        selected=best_sel,
        total_runtime=best_cost,
        covered_functions=frozenset(best_cov),
        target_size=len(target),
    )
