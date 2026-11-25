"""Simple baselines for comparison."""
from __future__ import annotations

import random

from .model import CoverResult, Instance


def run_all(instance: Instance) -> CoverResult:
    """Status quo: run the entire suite."""
    covered: set = set()
    for t in instance.tests:
        covered |= t.covered_functions
    return CoverResult(
        selected=list(instance.tests),
        total_runtime=sum(t.runtime for t in instance.tests),
        uncovered_functions=frozenset(instance.changed_functions - covered),
    )


def relevant_only(instance: Instance) -> CoverResult:
    """Run every test touching at least one changed function (naive selection)."""
    sel = [t for t in instance.tests if t.covered_functions & instance.changed_functions]
    return CoverResult(
        selected=sel,
        total_runtime=sum(t.runtime for t in sel),
        uncovered_functions=instance.uncoverable_changed(),
    )


def random_cover(instance: Instance, seed: int | None = None) -> CoverResult:
    """Add relevant tests in random order until the target is covered."""
    rng = random.Random(seed)
    target = set(instance.coverable_changed())
    order = [t for t in instance.tests if t.covered_functions & target]
    rng.shuffle(order)
    covered: set = set()
    sel = []
    for t in order:
        if covered >= target:
            break
        if (t.covered_functions & target) - covered:
            sel.append(t)
            covered |= t.covered_functions & target
    return CoverResult(
        selected=sel,
        total_runtime=sum(t.runtime for t in sel),
        uncovered_functions=frozenset(instance.changed_functions - covered),
    )
