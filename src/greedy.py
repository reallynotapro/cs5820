"""Greedy weighted set cover (min-cost variant).

Problem: given tests (sets) with runtimes (costs), choose a subset covering every
*coverable* changed function at minimum total runtime. This is weighted set
cover, which is NP-hard.

Algorithm: repeatedly pick the test with the best cost-effectiveness

    ratio(t) = |new changed functions t covers| / runtime(t)

until every coverable changed function is covered.

Correctness (feasibility): each iteration adds at least one newly covered
target function, and the target is exactly the set of functions some test
covers, so the loop always terminates with the whole target covered.

Approximation guarantee: greedy cost <= H(d) * OPT, where d is the largest
number of target functions any single test covers and H(d) = 1 + 1/2 + ... + 1/d
<= ln(d) + 1. This is the classic Chvatal (1979) bound; it says nothing about
optimality on a given instance, only a worst-case ratio.

Complexity: with T tests and F target functions, each iteration scans all
remaining tests and computes a set difference of size <= F, i.e. O(T * F).
There are at most min(T, F) iterations, giving O(T * F * min(T, F)).
"""
from __future__ import annotations

from .model import CoverResult, Instance


def greedy_min_cost(instance: Instance) -> CoverResult:
    target = set(instance.coverable_changed())
    covered: set = set()
    selected = []
    remaining = list(instance.tests)

    while covered != target:
        best = None
        best_ratio = -1.0
        best_new: set = set()
        for t in remaining:
            new = (t.covered_functions & target) - covered
            if not new:
                continue
            ratio = len(new) / t.runtime
            # Tie-break: prefer the cheaper test, then the lexicographically
            # smaller id, so results are deterministic.
            if (
                ratio > best_ratio
                or (ratio == best_ratio and best is not None and
                    (t.runtime, t.id) < (best.runtime, best.id))
            ):
                best, best_ratio, best_new = t, ratio, new
        if best is None:  # Defensive: cannot happen when target is coverable.
            break
        covered |= best_new
        selected.append(best)
        remaining.remove(best)

    return CoverResult(
        selected=selected,
        total_runtime=sum(t.runtime for t in selected),
        uncovered_functions=frozenset(instance.changed_functions - covered),
    )


def remove_redundant(result: CoverResult, instance: Instance) -> CoverResult:
    """Post-processing: drop selected tests whose coverage is now redundant.

    Tries the most expensive tests first. Never makes the solution worse and
    keeps it feasible, so it can be layered on top of any cover algorithm.
    """
    target = set(instance.coverable_changed()) - set(result.uncovered_functions)
    kept = list(result.selected)
    for t in sorted(result.selected, key=lambda x: -x.runtime):
        others = [o for o in kept if o is not t]
        cov = set()
        for o in others:
            cov |= o.covered_functions
        if target <= cov:
            kept = others
    return CoverResult(
        selected=kept,
        total_runtime=sum(t.runtime for t in kept),
        uncovered_functions=result.uncovered_functions,
    )
