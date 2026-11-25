import math

import pytest

from src.budgeted import budgeted_max_coverage
from src.exact import exact_budgeted
from src.generator import generate_instance


def test_best_single_test_rescues_greedy(budget_trap):
    res = budgeted_max_coverage(budget_trap, budget=10.0)
    assert res.selected_ids == ["tBig"]
    assert res.num_covered == 5


def test_respects_budget_and_handles_tiny_budget(budget_trap):
    res = budgeted_max_coverage(budget_trap, budget=0.4)  # nothing fits
    assert res.selected == [] and res.num_covered == 0
    res = budgeted_max_coverage(budget_trap, budget=0.5)
    assert res.selected_ids == ["tSmall"] and res.total_runtime <= 0.5


def test_large_budget_covers_everything(easy_instance):
    res = budgeted_max_coverage(easy_instance, budget=1e9)
    assert res.num_covered == res.target_size == 3


@pytest.mark.parametrize("seed", range(25))
@pytest.mark.parametrize("k", [1, 3])
def test_feasible_and_meets_guarantee(seed, k):
    inst = generate_instance(n_tests=12, n_functions=40, n_changed=15,
                             density=0.15, cost_dist="skewed", seed=seed)
    budget = 0.3 * sum(t.runtime for t in inst.tests)
    g = budgeted_max_coverage(inst, budget, enumerate_k=k)
    opt = exact_budgeted(inst, budget)
    assert g.total_runtime <= budget + 1e-9
    assert g.covered_functions <= inst.coverable_changed()
    assert g.num_covered <= opt.num_covered
    bound = (1 - 1 / math.e) / 2 if k == 1 else (1 - 1 / math.e)
    assert g.num_covered >= bound * opt.num_covered - 1e-9
