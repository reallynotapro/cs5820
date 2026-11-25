"""Shared hand-built instances whose optimal answers are known."""
import pytest

from src.model import Instance, Test


def T(id, runtime, *funcs):
    return Test(id=id, runtime=runtime, covered_functions=frozenset(funcs))


@pytest.fixture
def easy_instance():
    """One test covers everything cheaply; greedy and OPT both pick it (cost 2.5)."""
    return Instance(
        tests=[T("t1", 2.0, "f1", "f2"), T("t2", 2.0, "f2", "f3"),
               T("t3", 2.5, "f1", "f2", "f3")],
        changed_functions=frozenset({"f1", "f2", "f3"}),
    )


@pytest.fixture
def greedy_trap():
    """Greedy is lured by tB's high ratio and ends at cost 3.0; OPT is tA at 2.1.

    Ratios at step 1: tA = 4/2.1 ~ 1.90, tB = 2/1 = 2.0 (greedy picks tB).
    """
    return Instance(
        tests=[T("tA", 2.1, "f1", "f2", "f3", "f4"), T("tB", 1.0, "f1", "f2"),
               T("tC", 1.0, "f3"), T("tD", 1.0, "f4")],
        changed_functions=frozenset({"f1", "f2", "f3", "f4"}),
    )


@pytest.fixture
def with_blind_spot():
    """f9 is changed but no test covers it."""
    return Instance(
        tests=[T("t1", 1.0, "f1"), T("t2", 1.0, "f2", "f_unrelated")],
        changed_functions=frozenset({"f1", "f2", "f9"}),
    )


@pytest.fixture
def budget_trap():
    """Ratio-greedy alone grabs the cheap 1-function test and can't afford tBig.

    Budget 10: tSmall (ratio 1/0.5 = 2) fits first, leaving 9.5 < 10 for tBig.
    tBig alone covers 5 functions (ratio 0.5). Best-single-test fixes this.
    """
    return Instance(
        tests=[T("tSmall", 0.5, "f0"), T("tBig", 10.0, "f1", "f2", "f3", "f4", "f5")],
        changed_functions=frozenset({"f0", "f1", "f2", "f3", "f4", "f5"}),
    )
