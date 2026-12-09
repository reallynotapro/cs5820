"""Core data types shared by every algorithm."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# Runtimes are floats, so a set of tests that exactly fills the budget can sum
# to a hair over it (0.1 + 0.2 > 0.3). Every budget comparison goes through
# fits() so the greedy and exact solvers agree on what is feasible.
BUDGET_EPS = 1e-9


def fits(cost: float, budget: float) -> bool:
    """True if ``cost`` is within ``budget``, up to float rounding error."""
    return cost <= budget + BUDGET_EPS


@dataclass(frozen=True)
class Test:
    """A single regression test.

    Attributes:
        id: Unique test name.
        runtime: Execution time (the "cost" in set cover). Must be > 0.
        covered_functions: Functions this test exercises.
    """

    __test__ = False  # stop pytest from trying to collect this class

    id: str
    runtime: float
    covered_functions: frozenset = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        # "not (finite and > 0)" rather than "<= 0" so that NaN is rejected too.
        if not (math.isfinite(self.runtime) and self.runtime > 0):
            raise ValueError(
                f"Test {self.id!r} must have a finite runtime > 0, got {self.runtime}")


@dataclass
class Instance:
    """A problem instance: the available tests and the changed functions."""

    tests: list
    changed_functions: frozenset

    def __post_init__(self) -> None:
        # Results are reported by test id, so ids must identify one test each.
        ids = [t.id for t in self.tests]
        if len(set(ids)) != len(ids):
            raise ValueError("test ids must be unique")

    def coverable_changed(self) -> frozenset:
        """Changed functions covered by at least one available test.

        This is the coverage target: functions outside it can never be covered,
        no matter which tests we pick.
        """
        covered = set()
        for t in self.tests:
            covered |= t.covered_functions
        return frozenset(self.changed_functions & covered)

    def uncoverable_changed(self) -> frozenset:
        """Changed functions that no available test covers (coverage blind spots)."""
        return frozenset(self.changed_functions - self.coverable_changed())


@dataclass
class CoverResult:
    """Output of a min-cost cover algorithm."""

    selected: list
    total_runtime: float
    uncovered_functions: frozenset  # changed functions left uncovered

    @property
    def selected_ids(self) -> list:
        return [t.id for t in self.selected]


@dataclass
class BudgetResult:
    """Output of a budgeted max-coverage algorithm."""

    selected: list
    total_runtime: float
    covered_functions: frozenset
    target_size: int  # number of coverable changed functions

    @property
    def selected_ids(self) -> list:
        return [t.id for t in self.selected]

    @property
    def num_covered(self) -> int:
        return len(self.covered_functions)
