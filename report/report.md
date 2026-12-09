# Regression Test Suite Optimizer — Project Report

_CS 5820 · Repository: https://github.com/reallynotapro/cs5820 · NetIDs: TODO_

> Target length: 3–5 pages. Each section below maps to a required item in the
> project outline. Replace the TODO notes with your own writing.
>
> The final-report announcement also requires: the project link and all NetIDs
> at the top (above), challenges and takeaways, a conclusion, individual
> contributions, and an AI usage disclosure (sections 6–8).

## 1. Problem

TODO: Motivate regression test selection (full suites are slow; most changes
touch few functions). Define inputs (coverage table, runtimes, changed
functions) and outputs (selected tests, total runtime, uncovered functions).
State the scope caveat: coverage is relative to the supplied data and does not
guarantee catching every regression.

## 2. Algorithmic design

### 2.1 Min-cost cover as weighted set cover
TODO: Universe U = coverable changed functions. Each test is a set S_t ⊆ U with
cost c_t = runtime. Goal: minimize Σ c_t subject to ∪ S_t = U. Note NP-hardness
(reduction from set cover).

Explain why the target is *coverable* changed functions, and how uncoverable
ones are reported instead of making the instance infeasible.

### 2.2 Budgeted max coverage
TODO: Given budget B, maximize |∪ S_t| subject to Σ c_t ≤ B. Explain when a
team would prefer this formulation (fixed CI time slot).

### 2.3 Algorithms
- Cost-effective greedy for min-cost cover; tie-breaking rule.
- Redundancy pruning post-pass.
- Budgeted greedy + best single test; k=3 seed enumeration.
- Exact brute force (ground truth for small instances).
- Baselines: run-all, relevant-only, random.

TODO: justify key design choices (why ratio-based greedy, why pruning
most-expensive-first, why include best single test).

## 3. Correctness

Distinguish **feasibility** from **optimality** (required by the outline).

- Min-cost greedy is always feasible: each step adds ≥ 1 newly covered target
  function, and the target is coverable by definition. TODO: write the argument.
- It is *not* always optimal: give the `greedy_trap` example (greedy = 3.0,
  OPT = 2.1).
- Guarantee: cost ≤ H(d)·OPT (Chvátal 1979). TODO: sketch the pricing proof.
- Budgeted greedy is always within budget. Without the best-single-test step it
  has no constant guarantee (`budget_trap` example). With it: ≥ ½(1−1/e)·OPT;
  with k=3 enumeration: ≥ (1−1/e)·OPT (Khuller, Moss & Naor 1999).
- Pruning preserves feasibility and never increases cost.

## 4. Complexity

| Algorithm | Time |
|---|---|
| Min-cost greedy | O(T·F·min(T,F)) |
| Pruning | O(k²·F) for k selected tests |
| Budgeted greedy (k=1) | O(T²·F) |
| Budgeted greedy (k=3) | O(T³·T²·F) = O(T⁵·F) |
| Exact | O(2^T·T·F) |

T = number of tests, F = number of coverable changed functions. These bounds
are for the selection loops; building the target first reads the whole coverage
table once, and pruning and exact min-cost union the *full* coverage sets, so
for those two F is the largest number of functions any test covers. TODO: discuss
space usage and whether a priority-queue / lazy-greedy speedup applies.

## 5. Empirical results

TODO: insert figures from `data/results/` and discuss each.

- **E1 Quality vs OPT** — how does overlap / cost skew affect greedy's ratio?
  Does pruning close the gap?
- **E2 Scalability** — does measured time match the complexity analysis?
- **E3 Savings** — how much runtime does greedy save vs baselines?
- **E4 Budgeted** — how close are k=1 and k=3 to OPT across budgets? Is the
  extra cost of k=3 worth it?

State the experimental setup: instance parameters, number of seeds, hardware.

## 6. Challenges, takeaways, and conclusion

TODO: challenges (see "Challenges so far" in `preliminary_results.md`) and the
main takeaway. Limitations: synthetic data; static coverage; no test
flakiness / dependency modeling; possible ILP solver for exact results on
larger instances.

## 7. Individual contributions

TODO: who did what.

## 8. AI usage disclosure

TODO: which AI tools were used, and for what.

## References

- V. Chvátal. A greedy heuristic for the set-covering problem. *Math. of
  Operations Research*, 1979.
- S. Khuller, A. Moss, J. Naor. The budgeted maximum coverage problem. *Information
  Processing Letters*, 1999.
