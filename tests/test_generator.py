import pytest

from src.generator import generate_instance


def test_sizes_and_determinism():
    a = generate_instance(n_tests=20, n_functions=50, n_changed=10, seed=42)
    b = generate_instance(n_tests=20, n_functions=50, n_changed=10, seed=42)
    assert len(a.tests) == 20 and len(a.changed_functions) == 10
    assert [(t.runtime, t.covered_functions) for t in a.tests] == \
           [(t.runtime, t.covered_functions) for t in b.tests]


def test_uncoverable_fraction():
    inst = generate_instance(n_tests=30, n_functions=80, n_changed=20,
                             uncoverable=0.25, seed=1)
    assert len(inst.uncoverable_changed()) >= 5


@pytest.mark.parametrize("dist", ["uniform", "skewed"])
def test_costs_in_range(dist):
    inst = generate_instance(cost_dist=dist, cost_min=1.0, cost_max=8.0, seed=3)
    assert all(1.0 <= t.runtime <= 8.0 for t in inst.tests)


def test_bad_args():
    with pytest.raises(ValueError):
        generate_instance(n_functions=5, n_changed=10)
    with pytest.raises(ValueError):
        generate_instance(cost_dist="nope")
