# Regression Test Suite Optimizer

CS 5820 course project. Given which tests cover which functions, how long each
test takes, and which functions changed, pick tests to run so that testing is
fast but the changes are still exercised.

Two problem variants:

| Variant | Question | Model | Algorithm | Guarantee |
|---|---|---|---|---|
| **Min-cost cover** | Cheapest set of tests covering every coverable changed function? | Weighted set cover | Cost-effective greedy (+ optional redundancy pruning) | cost ≤ H(d)·OPT ≤ (ln d + 1)·OPT |
| **Budgeted max coverage** | With only *B* seconds, how many changed functions can we cover? | Budgeted maximum coverage | Greedy + best single test (k=1), or enumeration of seeds (k=3) | ≥ ½(1−1/e)·OPT (k=1); ≥ (1−1/e)·OPT (k=3) |

Both problems are NP-hard, so `src/exact.py` provides brute-force solvers for
small instances (≤ 22 tests) that serve as ground truth in the evaluation.

> Scope: "coverage" is with respect to the supplied coverage data only; it does
> not guarantee that every regression is detected.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python -m src.cli data/example_small.json                     # min-cost cover
python -m src.cli data/example_small.json --exact --prune     # compare with OPT
python -m src.cli data/example_small.json --budget 5 --exact  # budgeted mode
python -m src.cli data/example_greedy_trap.json --exact       # greedy 3.0 vs OPT 2.1
```

Output lists the selected tests, total runtime, and any **changed functions no
test covers** (e.g. `search.rank` in the example).

### Input format

```json
{
  "tests": [
    {"id": "test_login", "runtime": 1.2, "covered_functions": ["auth.hash", "session.create"]}
  ],
  "changed_functions": ["auth.hash", "search.rank"]
}
```

## Tests

```bash
pytest -q
```

Covers hand-built cases with known optima (including an instance where greedy
is provably suboptimal), blind-spot reporting, budget feasibility, and
randomized checks that every greedy answer is feasible and within its
theoretical approximation bound of the exact optimum.

## Empirical evaluation

```bash
python -m experiments.run_experiments      # add --quick for a smoke run
python -m experiments.plot_results
python -m experiments.summarize            # prints every number quoted in report/
```

Writes CSVs and figures to `data/results/`:

- **E1** greedy vs OPT cost ratio as coverage overlap and cost skew vary
- **E2** selection time vs number of tests (eager vs lazy greedy, budgeted)
- **E3** runtime and selection overhead of greedy vs run-all / relevant-only /
  random / reverse-delete (prune the full suite) baselines
- **E4** budgeted coverage and selection time vs budget: greedy k=1, k=3, and exact
- **E5** why high coverage overlap raises cost (forced tests, rarely covered functions)

Run a subset with e.g. `python -m experiments.run_experiments --only e3 e5`.

## Layout

```
src/
  model.py       Test, Instance, result types
  io_utils.py    JSON load/save
  greedy.py      min-cost greedy (eager and lazy) + redundancy pruning
  budgeted.py    budgeted max-coverage greedy
  exact.py       brute-force optimum for both variants
  baseline.py    run-all, relevant-only, random
  generator.py   synthetic instances (size, density, overlap, cost skew, blind spots)
  cli.py         command-line tool
tests/           pytest suite
experiments/     evaluation + plotting
report/          written report
```

## Report

`report/report.md` is the written report; `report/results.md` has the full
tables behind it. To build the PDF (needs pandoc and XeLaTeX):

```bash
cd report && pandoc report.md -o report.pdf --pdf-engine=xelatex \
  -V geometry:margin=1in -V fontsize=11pt -V colorlinks=true \
  -V header-includes='\setkeys{Gin}{width=0.48\linewidth}'
```
