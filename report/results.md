# Detailed Results

_Generated from `python -m experiments.run_experiments` (full run, ~35 s),
`python -m experiments.plot_results` and `python -m experiments.summarize`,
which prints every number quoted here. Figures are in `data/results/`._

**Machine.** Intel Core i9-14900HX, Ubuntu under WSL2, CPython 3.12.3, single
thread. Timings are from one run on this machine and are meaningful relative to
each other; every other number is fixed by the random seeds.

**Setup.** All instances are synthetic (`src/generator.py`), with random seeds
so they can be reproduced. Exact optima come from brute force, so the experiments
that compare against OPT (E1, E4) use small instances (14–16 tests). E2 and E3 use
large instances (up to 4,000 tests) to measure speed and runtime savings.

**What "overlap" means below.** The generator's `overlap` knob is a
popularity-skew (Zipf) exponent: at 0 every function is equally likely to be
covered by a test; higher values concentrate tests on a few "hot" functions.
Changed functions are sampled uniformly, so most of them are not hot. Raising
the knob therefore increases overlap among tests on the hot functions, but
leaves the typical changed function with *fewer* covering tests, and more of
them with none (E5 measures this directly).

## Headline numbers

| | Result |
|---|---|
| Runtime saved vs full suite | Greedy selects **2–6%** of full-suite runtime (E3) |
| Greedy vs optimal (min-cost) | Mean **5.1%** above OPT, worst **28%**; optimal in 39% of instances (E1) |
| With redundancy pruning | Mean **0.6%** above OPT; optimal in **90%** of instances (E1) |
| Budgeted greedy, k=1 | **96–99%** of OPT coverage on average, worst 81% (E4) |
| Budgeted greedy, k=3 | Matched OPT in **100/100** suite–budget settings (E4) |
| Greedy vs optimal at 300 tests | At most **1.56×** OPT (median) when coverage is concentrated, by the forced-cost bound (E5) |
| Selection time | 1.7 s for 4,000 tests; **0.05 s** with lazy greedy, same output (E2) |

## E1 — How close is min-cost greedy to optimal? (`e1_quality.png`)

160 instances (16 tests, 60 functions, 20 changed): 4 overlap levels × 2 cost
distributions × 20 seeds.

- Greedy is not guaranteed to be optimal, but in practice it is close: mean cost
  ratio 1.051, max 1.283. That is far inside the worst-case H(d) bound,
  which `tests/test_greedy.py` checks on 25 separate random instances.
- **Pruning is a cheap, large win.** Removing redundant tests afterwards improved
  87/160 solutions and took the optimal rate from 39% to 90%.
- **Higher overlap → greedy closer to OPT** (mean ratio ~1.02–1.03 at overlap 1.5
  vs ~1.05–1.08 at 0–0.5). **Skewed costs hurt slightly** at low overlap
  (1.07–1.08 vs 1.05–1.06), which fits the idea that unequal costs make
  the per-second ratio more misleading.
- **Caveat on the overlap trend.** Raising the knob also shrinks the problem:
  on these 16-test instances the coverable target falls from about 16 to about
  10 of the 20 changed functions (`coverable` column in `e1_quality.csv`). Part
  of "closer to OPT" is simply that there is less left to decide.

## E2 — Scalability (`e2_scalability.png`)

| Tests | 100 | 250 | 500 | 1000 | 2000 | 4000 |
|---|---|---|---|---|---|---|
| Greedy (s) | 0.0003 | 0.002 | 0.013 | 0.079 | 0.34 | 1.67 |
| Lazy greedy (s) | 0.0001 | 0.0002 | 0.0008 | 0.003 | 0.010 | 0.051 |
| Tests selected | 15 | 34 | 46 | 66 | 80 | 95 |

- From 1,000 to 4,000 tests, greedy's time grows ~21×, i.e. roughly **n^2.2**.
  The worst-case bound O(T·F·min(T,F)) is cubic here (F grows with n), but the
  number of rounds is the number of tests selected, which grows only from 66 to
  95 while min(T,F) grows from 200 to 800. So the bound is loose in its last
  factor.
- **Lazy greedy selects exactly the same tests about 30× faster** at 4,000
  tests (0.051 s vs 1.67 s). It keeps tests in a heap keyed by their last
  computed ratio and only recomputes the top entry; this is valid because a
  test's ratio can only fall as more functions get covered. The speedup has two
  sources: lazy greedy restricts each test's set to the changed functions once,
  where eager greedy redoes that intersection every round, and it evaluates far
  fewer ratios. A one-off measurement at 4,000 tests (not part of the scripted
  experiments) put each at roughly 6×. Its growth is
  about n^2.0. `tests/test_greedy.py` checks the selections are identical on
  60 random instances plus tie-heavy and hand-built ones.
- Budgeted greedy (k=1) costs about the same as eager min-cost greedy.
- Selection time is negligible next to the test runtime it saves.

## E3 — Savings vs baselines (`e3_savings.png`)

300 tests, 1,000 functions, 50 changed, skewed costs, 20 seeds.

| Method | Overlap 0 | Overlap 1 |
|---|---|---|
| Run all | 100% | 100% |
| Relevant-only (every test touching a change) | 75% | 75% |
| Random cover | 12% | 13% |
| Reverse delete (prune the full suite) | 2.2% | 5.3% |
| **Greedy** | **2.2%** | **5.5%** |
| Greedy + pruning | 2.1% | 5.3% |

| Selection overhead (300 tests) | Greedy | Pruning greedy's answer | Reverse delete |
|---|---|---|---|
| Mean time | 5–7 ms | under 1 ms | ~29 ms |

- The naive "run every relevant test" approach saves only ~25%, because most tests
  touch at least one changed function. Greedy is 5.4× cheaper than a random cover
  (relevant tests added in random order until everything is covered) at overlap 0,
  but only 2.3× cheaper at overlap 1, where forced tests leave less room to
  choose (see E5).
- **Reverse delete is as good as greedy here, but slower.** Starting from the
  full suite and deleting redundant tests (most expensive first) lands within
  0.2 points of greedy at both settings, at about 5× the selection time,
  because it must test every one of the 300 tests for redundancy. Unlike
  greedy it has no constant-factor guarantee. Take m single-function tests of
  cost 1 and one test of cost 1.1 covering all m functions: reverse delete
  removes the 1.1 test first (it is the most expensive and redundant) and ends
  at cost m, against OPT = 1.1. `tests/test_greedy.py` checks the small
  version of this on `greedy_trap` (3.0 vs OPT 2.1).
- **Puzzle:** greedy costs *more* in absolute terms at high overlap (5.5% vs
  2.2%), even though E1 shows it is *closer to optimal* there. E5 explains why.

## E4 — Budgeted max coverage (`e4_budgeted.png`)

14 tests, budgets of 5–50% of full-suite runtime: the same 20 suites at each of
5 budgets, so 100 suite–budget settings.

| Budget | OPT covers | k=1 mean ratio (min) | k=1 optimal | k=3 optimal |
|---|---|---|---|---|
| 5% | 7.0 / 16.6 | 0.957 (0.833) | 14/20 | 20/20 |
| 10% | 10.3 | 0.995 (0.900) | 19/20 | 20/20 |
| 20% | 13.3 | 0.988 (0.909) | 17/20 | 20/20 |
| 30% | 15.1 | 0.978 (0.812) | 16/20 | 20/20 |
| 50% | 16.3 | 0.988 (0.938) | 16/20 | 20/20 |

- Even the weakest worst case (0.81) is far above the proven ½(1−1/e) ≈ 0.316
  guarantee for k=1.
- Coverage shows **diminishing returns**: a 10% budget already reaches ~62% of
  coverable functions, and a 30% budget ~91%.
- **Caveat:** k=3 being perfect is partly an artifact of small instances. At the
  5–10% budgets optimal solutions usually have ≤ 3–4 tests, so enumerating
  3-test seeds nearly searches everything. At 20–50% they need 5–7 tests, so
  there the greedy completion is doing real work, but 14-test synthetic
  instances still say little about larger ones. k=3 is also costly: on these
  14-test instances it takes about 70× as long as k=1 (~5 ms vs ~0.07 ms mean;
  `k1_sec`, `k3_sec` in `e4_budgeted.csv`), and its O(T⁵·F) bound grows much
  faster. We have not measured its quality on larger instances.

## E5 — Why high overlap raises cost (`e5_overlap_diagnosis.png`)

Same instances as E3 (300 tests, 50 changed functions, skewed costs), 4 overlap
levels × 20 seeds.

**Hypothesis.** When tests cluster on popular functions, many changed functions
are covered by only one or two tests. A test that is the *only* coverer of a
changed function is **forced**: it is in every feasible solution, including OPT.
So the total runtime of forced tests is a lower bound on OPT that no algorithm
can avoid.

**Competing explanation.** Each test covers fewer changed functions, so more
tests are needed.

| Overlap | Median tests covering each coverable changed fn | Fns covered by exactly 1 test | Forced cost | Greedy cost | Forced share | Changed fns per relevant test | Uncoverable |
|---|---|---|---|---|---|---|---|
| 0.0 | 8.8 | 0.05 | 0.1 | 21.0 | 0% | 1.97 | 0.0 |
| 0.5 | 7.2 | 0.7 | 2.2 | 27.8 | 7% | 1.93 | 0.05 |
| 1.0 | 4.1 | 6.3 | 20.8 | 52.9 | 37% | 1.90 | 3.3 |
| 1.5 | 2.4 | 12.4 | 35.7 | 55.4 | 63% | 1.88 | 14.1 |

**Findings.**

- **Hypothesis supported.** As overlap rises, the median number of tests
  covering each changed function drops from 8.8 to 2.4. Forced cost goes from ~0
  to 63% of greedy's total. Across all 80 instances, forced cost and greedy cost
  correlate at **r = 0.93**. (Forced cost is part of greedy cost, so some of
  this correlation is built in; the forced *share* in the table is the cleaner
  evidence.)
- **Not just a side effect of overlap.** The correlation holds *within* a single
  overlap level (r = 0.61, 0.88, 0.94 at overlap 0.5, 1.0, 1.5; n = 20 each). At
  a fixed overlap, instances with more forced cost still cost greedy more. The
  *runtime* of forced tests predicts cost better than the *count* of rarely
  covered functions (r = 0.50 vs 0.88 at overlap 1.0).
- **Competing explanation not supported.** Changed functions per relevant test barely
  moves (1.97 → 1.88 from overlap 0 to 1.5). Greedy also selects only somewhat
  more tests (25 → 32 at overlap 1.0, back to 27 at 1.5). The cost rise comes
  mostly from **pricier tests** (mean selected-test runtime 0.85 → 1.65 → 2.02
  at overlap 0, 1.0, 1.5): when a function has one coverer, greedy can't pick a
  cheap alternative.
- **A plausible link to E1, not a demonstrated one.** Forced tests appear in
  both greedy's answer and OPT, so greedy has fewer real decisions to get wrong.
  But E5 only measures the 300-test instances; on the 16-test E1 instances the
  shrinking coverable target (see the E1 caveat) is the simpler explanation.
- **Side effect: blind spots.** At overlap 1.5, 14 of 50 changed functions (28%)
  are covered by no test at all. This is why greedy's cost levels off from
  overlap 1.0 to 1.5, and it shows the value of the tool reporting uncoverable
  changes.

**A quality bound where brute force cannot run.** Every forced test is in every
feasible solution, so forced cost ≤ OPT, and therefore
greedy / OPT ≤ greedy / forced cost. This needs no exact solver, so it works at
300 tests (`ratio_upper_bound` in `e5_overlap_diagnosis.csv`):

| Overlap | Instances with a forced test | Median bound on greedy / OPT |
|---|---|---|
| 0.0 | 1 / 20 | 10.6 (uninformative) |
| 0.5 | 8 / 20 | 7.2 |
| 1.0 | 20 / 20 | 2.9 |
| 1.5 | 20 / 20 | 1.56 |

The bound is only as good as the forced share: at overlap 1.5 it certifies
greedy within 1.56× of optimal on the median instance, while at overlap 0
almost no test is forced and it says nothing. It is a certificate, not an
estimate: the true ratio is probably much closer to 1, as in E1.

**Takeaway.** On these synthetic instances, in heavily clustered test suites
most of the cost is fixed by the coverage data, not by the algorithm. There the
bigger saving comes from adding cheaper tests for rarely covered functions
rather than from a better selection algorithm.

## Challenges

- **Generator bottleneck.** The first full run took >10 min. Profiling showed
  the instance generator, not the algorithms, was the problem:
  `random.choices` rebuilt the cumulative weight table on every draw, making
  generation roughly cubic in instance size. Precomputing `cum_weights` once
  cut the full experiment run to well under a minute.
- **Exact search limits evaluation size.** Brute force is O(2^T), so quality vs
  OPT is measured only up to ~16 tests.

## Not done

- Budgeted k=3 quality on larger instances. Brute force stops at 22 tests, so
  this needs an ILP solver or a coverage upper bound to compare against.
- Real coverage data (for example from `coverage.py`) in addition to synthetic
  instances.
