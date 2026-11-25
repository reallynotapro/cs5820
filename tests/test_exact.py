import pytest

from src.exact import exact_budgeted, exact_min_cost
from src.generator import generate_instance


def test_exact_min_cost_finds_trap_optimum(greedy_trap):
    res = exact_min_cost(greedy_trap)
    assert res.selected_ids == ["tA"]
    assert res.total_runtime == pytest.approx(2.1)


def test_exact_min_cost_reports_blind_spot(with_blind_spot):
    assert exact_min_cost(with_blind_spot).uncovered_functions == frozenset({"f9"})


def test_exact_budgeted(budget_trap):
    res = exact_budgeted(budget_trap, budget=10.0)
    assert res.num_covered == 5
    res = exact_budgeted(budget_trap, budget=10.5)
    assert res.num_covered == 6


def test_exact_refuses_huge_instances():
    inst = generate_instance(n_tests=40, n_functions=50, n_changed=10, seed=0)
    with pytest.raises(ValueError):
        exact_min_cost(inst)
