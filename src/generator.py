"""Synthetic instance generator.

Knobs map directly onto the evaluation questions in the project handout
("how coverage overlap and unequal test costs affect results"):

* n_tests, n_functions, n_changed: input size.
* density: average fraction of functions each test covers.
* overlap: 0 -> tests pick functions uniformly; higher -> tests concentrate on a
  small "hot" set of functions, so their coverage overlaps more.
* cost_dist: "uniform" runtimes in [cost_min, cost_max], or "skewed"
  (log-normal-like: most tests fast, a few very slow).
* uncoverable: fraction of changed functions that no test covers.
"""
from __future__ import annotations

import math
import random
from itertools import accumulate

from .model import Instance, Test


def generate_instance(
    n_tests: int = 50,
    n_functions: int = 200,
    n_changed: int = 30,
    density: float = 0.05,
    overlap: float = 0.0,
    cost_dist: str = "uniform",
    cost_min: float = 0.5,
    cost_max: float = 10.0,
    uncoverable: float = 0.0,
    seed: int | None = None,
) -> Instance:
    if not 0 <= uncoverable < 1:
        raise ValueError("uncoverable must be in [0, 1)")
    if n_changed > n_functions:
        raise ValueError("n_changed cannot exceed n_functions")

    rng = random.Random(seed)
    functions = [f"f{i}" for i in range(n_functions)]
    changed = rng.sample(functions, n_changed)

    n_blind = int(round(uncoverable * n_changed))
    blind = set(changed[:n_blind])
    pool = [f for f in functions if f not in blind]

    # Popularity weights: weight_i = 1 / (i+1)^overlap (Zipf-like).
    # Precompute cumulative weights once so each draw is O(log n) (bisect)
    # instead of O(n); otherwise generation is ~cubic in instance size.
    cum_weights = list(accumulate(1.0 / (i + 1) ** overlap for i in range(len(pool))))
    rng.shuffle(pool)

    tests = []
    for i in range(n_tests):
        k = max(1, int(round(rng.gauss(density * n_functions, density * n_functions / 3))))
        k = min(k, len(pool))
        cov: set = set()
        while len(cov) < k:
            cov.add(rng.choices(pool, cum_weights=cum_weights, k=1)[0])
        tests.append(Test(id=f"t{i}", runtime=_draw_cost(rng, cost_dist, cost_min, cost_max),
                          covered_functions=frozenset(cov)))

    return Instance(tests=tests, changed_functions=frozenset(changed))


def _draw_cost(rng: random.Random, dist: str, lo: float, hi: float) -> float:
    if dist == "uniform":
        return round(rng.uniform(lo, hi), 3)
    if dist == "skewed":
        # Log-uniform: many cheap tests, a few expensive ones.
        return round(math.exp(rng.uniform(math.log(lo), math.log(hi))), 3)
    raise ValueError(f"unknown cost_dist {dist!r}")
