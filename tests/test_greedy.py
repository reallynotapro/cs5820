import math

import pytest

from src.baseline import run_all
from src.exact import exact_min_cost
from src.generator import generate_instance
from src.greedy import greedy_min_cost, remove_redundant
from src.model import Instance, Test


def covers_target(result, instance):
    cov = set()
    for t in result.selected:
        cov |= t.covered_functions
    return instance.coverable_changed() <= cov


def test_easy_matches_optimum(easy_instance):
    res = greedy_min_cost(easy_instance)
    assert res.selected_ids == ["t3"]
    assert res.total_runtime == pytest.approx(2.5)
    assert res.uncovered_functions == frozenset()


def test_greedy_trap_is_suboptimal(greedy_trap):
    """Documents a known weakness: greedy is feasible but not optimal."""
    res = greedy_min_cost(greedy_trap)
    assert covers_target(res, greedy_trap)
    assert res.selected_ids == ["tB", "tC", "tD"]
    assert res.total_runtime == pytest.approx(3.0)
    assert exact_min_cost(greedy_trap).total_runtime == pytest.approx(2.1)


def test_blind_spot_reported(with_blind_spot):
    res = greedy_min_cost(with_blind_spot)
    assert res.uncovered_functions == frozenset({"f9"})
    assert set(res.selected_ids) == {"t1", "t2"}


def test_no_changed_functions_selects_nothing(easy_instance):
    easy_instance.changed_functions = frozenset()
    res = greedy_min_cost(easy_instance)
    assert res.selected == [] and res.total_runtime == 0


def test_remove_redundant_drops_superseded_test():
    """Greedy picks 'early' first (ratio 2 vs 1.5), then needs 'later' for c."""
    inst = Instance(tests=[Test("early", 1.0, frozenset({"a", "b"})),
                           Test("later", 2.0, frozenset({"a", "b", "c"}))],
                    changed_functions=frozenset("abc"))
    g = greedy_min_cost(inst)
    assert g.selected_ids == ["early", "later"] and g.total_runtime == pytest.approx(3.0)
    p = remove_redundant(g, inst)
    assert p.selected_ids == ["later"] and p.total_runtime == pytest.approx(2.0)


def test_reverse_delete_from_full_suite(greedy_trap):
    """Pruning the whole suite is a cover algorithm on its own: feasible, not optimal.

    It deletes the most expensive redundant test first, which here is tA, the
    one test OPT uses, so it ends at 3.0 like greedy (OPT is 2.1).
    """
    res = remove_redundant(run_all(greedy_trap), greedy_trap)
    assert covers_target(res, greedy_trap)
    assert set(res.selected_ids) == {"tB", "tC", "tD"}
    assert res.total_runtime == pytest.approx(3.0)


def test_remove_redundant_never_worse_and_stays_feasible():
    for seed in range(20):
        inst = generate_instance(n_tests=30, n_functions=60, n_changed=20,
                                 density=0.15, seed=seed)
        g = greedy_min_cost(inst)
        p = remove_redundant(g, inst)
        assert covers_target(p, inst)
        assert p.total_runtime <= g.total_runtime + 1e-9


@pytest.mark.parametrize("seed", range(25))
def test_feasible_and_within_hd_bound(seed):
    """Greedy always covers the target and respects cost <= H(d) * OPT."""
    inst = generate_instance(n_tests=12, n_functions=40, n_changed=15,
                             density=0.15, overlap=0.5, cost_dist="skewed", seed=seed)
    g = greedy_min_cost(inst)
    opt = exact_min_cost(inst)
    assert covers_target(g, inst)
    assert g.uncovered_functions == inst.uncoverable_changed()
    target = inst.coverable_changed()
    d = max((len(t.covered_functions & target) for t in inst.tests), default=1)
    h_d = sum(1 / i for i in range(1, d + 1))
    assert g.total_runtime <= h_d * opt.total_runtime + 1e-9
    assert g.total_runtime >= opt.total_runtime - 1e-9
