# Regression Test Suite Optimizer

CS 5820 course project. Repository: <https://github.com/reallynotapro/cs5820>. NetIDs: sg2636, wc739

## 1. Introduction

Running a whole regression suite after every change is slow, and most changes
touch only a few functions. Our tool takes a table of which tests cover which
functions, each test's execution time, and the list of changed functions. It
outputs the tests to run, their total execution time, and every changed function
that no available test covers. "Covered" always means covered according to the
supplied table. The tool does not claim that every regression is detected.

We solve two versions of the problem. In *min-cost cover*, the goal is the
cheapest set of tests that covers every changed function that can be covered.
In *budgeted coverage*, only $B$ seconds are available and the goal is to cover
as many changed functions as possible.

## 2. Implementation design

**Model.** Let $U$ be the changed functions covered by at least one test, with
$n = |U|$. Each of the $T$ tests $t$ has a cost $c_t > 0$ (its runtime) and a
set $S_t$, its covered functions restricted to $U$. Min-cost cover is weighted
set cover: choose tests of minimum total cost whose sets have union $U$.
Changed functions outside $U$ can never be covered, so they are reported as
uncoverable and do not make the instance infeasible. Both problems are NP-hard:
with unit costs they are set cover and maximum coverage.

**Algorithms** (`src/`, Python, standard library only).

- *Greedy*: repeatedly pick the test maximising newly covered functions per
  second, $|S_t \setminus C| / c_t$, where $C$ is what is covered so far. Ties go
  to the cheaper test, then the smaller id, so runs are deterministic.
- *Lazy greedy*: the same selections, computed with a priority queue.
- *Pruning*: scan the chosen tests from most to least expensive and drop any
  whose functions are all covered by the others.
- *Reverse delete*: pruning applied to the full suite, with no greedy step.
- *Budgeted greedy*: ratio greedy over tests that still fit, compared with the
  best single test ($k=1$); or restarted from every feasible seed of up to
  three tests ($k=3$).
- *Exact*: enumerate all $2^T$ subsets. This is the ground truth for
  measuring quality, limited to $T \le 22$.
- *Baselines*: run everything; run every test touching a changed function; go
  through relevant tests in random order, keeping each that covers something
  new, until $U$ is covered.

**Design choices.** Only the functions in $U$ have to be covered, so a cover
always exists. Budget comparisons allow a tolerance of $10^{-9}$, because
floating-point sums such as $0.1 + 0.2$ exceed $0.3$; the greedy and exact
solvers apply the same rule. The guarantees in section 3 are stated for exact
arithmetic and hold for ordinary runtimes; costs at the limits of floating
point (around $10^{\pm 300}$) are out of scope. Input is validated
(positive finite runtimes, unique test ids, lists of names), and the command
line reports bad input as a one-line error.

## 3. Algorithmic analysis

**Feasibility versus optimality.** Greedy always returns a cover: while some
function of $U$ is uncovered, a test containing it exists, so each round covers
at least one new function, and it stops after at most $\min(T, n)$ rounds with
all of $U$ covered. It is not always optimal. With tests
$A = \{f_1,\dots,f_4\}$ at cost 2.1, $B = \{f_1, f_2\}$, $C = \{f_3\}$ and
$D = \{f_4\}$ at cost 1 each, greedy takes $B$ (ratio 2 against 1.9), then $C$
and $D$, for a total of 3.0 against an optimum of 2.1.

**Guarantee for greedy.** Let $d = \max_t |S_t|$ and $H(d) = 1 + 1/2 + \dots + 1/d$.
Greedy costs at most $H(d) \cdot \mathrm{OPT}$ (Chvátal, 1979). *Proof.* When
greedy picks a test that covers $q$ new functions at cost $c$, charge each of
them $c/q$; the charges add up to greedy's total cost. Take any test $S$ of an
optimal solution, with cost $c_S$ and $k \le d$ functions, numbered
$e_1, \dots, e_k$ in the order greedy covers them. Just before $e_j$ is covered,
at least $k - j + 1$ functions of $S$ are uncovered, so $S$ has ratio at least
$(k-j+1)/c_S$, and greedy picks a test at least that good. Hence $e_j$ is
charged at most $c_S/(k-j+1)$, and the functions of $S$ together at most
$c_S \cdot H(k) \le c_S \cdot H(d)$. Every function of $U$ lies in some optimal
test, so the total is at most $H(d) \cdot \mathrm{OPT}$. $\square$

**Pruning** only removes tests whose removal keeps $U$ covered, so the result
is feasible, never costs more, and keeps the $H(d)$ bound. One pass is enough:
removing tests only shrinks coverage, so a test that was needed when examined
stays needed. **Lazy greedy** returns exactly greedy's answer. The number of
new functions a test covers can only fall as $C$ grows, so a ratio computed
earlier is an upper bound on the current one. The queue is ordered by these
stored ratios; when the top entry's ratio is up to date, it beats every other
test's upper bound and is therefore the true best. The queue key repeats the
tie-break, so even ties resolve identically.

**Reverse delete** is feasible but has no constant-factor guarantee. Take $m \ge 2$
single-function tests of cost 1 and one test of cost 1.1 covering all $m$
functions: it deletes the 1.1 test first and ends with cost $m$ against an
optimum of 1.1.

**Budgeted coverage.** Every algorithm adds a test only if it fits, so the
total stays within $B$ (up to the $10^{-9}$ tolerance). Ratio greedy alone has
no guarantee: with budget $M$, a test covering $M$ functions at cost $M$ and a
single-function test at cost 0.5, it takes the small test (ratio 2 against 1)
and can no longer afford the large one, covering 1 instead of $M$. Taking the
better of greedy and the best single test covers at least
$\tfrac12(1 - 1/e) \approx 0.316$ of the optimum. Taking the better of the
best feasible set of at most two tests and greedy restarted from every feasible
seed of three tests covers at least $(1 - 1/e) \approx 0.632$ (Khuller, Moss
and Naor, 1999; we cite this result without re-proving it). Our $k=3$ variant extends the
one- and two-test sets greedily as well, which can only add coverage, so the
bound carries over. It is
still not exact: with four disjoint two-function tests at cost 1, a 0.25-cost
test covering one function of each, and $B = 4$, it covers 7 of 8 functions.

**Complexity.** $T$ tests, $n = |U|$, $m$ the largest number of functions any
one test covers, $N$ the total input size, and $s$ the number of tests
selected. Building $U$ and the list of uncoverable functions reads the input once, $O(N)$;
space is $O(N)$. The table gives the selection work on top of that.

| Algorithm | Time |
|---|---|
| Greedy | $O(s \cdot T \cdot n)$, with $s \le \min(T, n)$ |
| Lazy greedy | same worst case, times $\log T$; far fewer evaluations in practice |
| Pruning $s$ tests | $O(s^2 m)$ |
| Reverse delete | $O(T^2 m)$ |
| Budgeted greedy, $k=1$ | $O(T^2 n)$ |
| Budgeted greedy, $k=3$ | $O(T^3) \cdot O(T^2 n) = O(T^5 n)$ |
| Exact | $O(2^T \cdot T \cdot m)$ |

## 4. Evaluation and results

**Setup.** Instances are synthetic (`src/generator.py`) and seeded. Knobs:
number of tests and functions, coverage density, uniform or skewed (log-uniform)
costs, and a *popularity skew* exponent that concentrates tests on a few "hot"
functions. Changed functions are sampled uniformly, so higher skew leaves the
typical changed function with fewer covering tests. Machine: Intel Core
i9-14900HX, Ubuntu under WSL2, CPython 3.12.3, one thread.
`python -m experiments.summarize` prints every number below unless noted;
`report/results.md` has the full tables.

![](../data/results/e1_quality.png) ![](../data/results/e3_savings.png)

**Quality against the optimum (E1, left).** On 160 instances of 16 tests,
greedy averages 5.1% above optimal (worst 28%) and is optimal on 62. With
pruning it averages 0.6% above and is optimal on 144. Skewed costs make greedy
slightly worse (7 to 8% above optimal against 5 to 6% at low skew). Greedy is
closest to optimal at the highest skew (2 to 3% above), but those instances are
also smaller (9.75 coverable functions against 16.4), so the comparison mixes
two effects.

**Savings and selection overhead (E3, right; 300 tests, log scale).**

| | Run all | Relevant only | Random cover | Reverse delete | Greedy | Greedy + pruning |
|---|---|---|---|---|---|---|
| Runtime, skew 0 | 100% | 75% | 12% | 2.2% | 2.2% | 2.1% |
| Runtime, skew 1 | 100% | 75% | 13% | 5.3% | 5.5% | 5.3% |
| Selection time | | | | 29 ms | 5 to 7 ms | under 1 ms more |

Running every relevant test saves little, because most tests touch some changed
function. Reverse delete matches greedy here at about five times the selection
time, and without greedy's guarantee.

![](../data/results/e2_scalability.png) ![](../data/results/e5_overlap_diagnosis.png)

**Scalability (E2, left).** At 4,000 tests greedy takes 1.67 s, growing roughly
as $T^{2.2}$. The bound above is cubic for this sweep, but its factor $s$ grows
only from 66 to 95 selected tests while $\min(T, n)$ grows from 200 to 800.
Lazy greedy selects the identical tests in 0.051 s, about 30 times faster. The
gain has two sources: it restricts each test's set to $U$ once where the plain
version redoes that every round, and it re-evaluates only the top of the queue.
A one-off measurement at 4,000 tests put each at roughly 6 times.

**Budgeted coverage (E4).** On 20 suites of 14 tests at five budgets, $k=1$
reaches 96 to 99.5% of optimal coverage on average (worst 81%, far above the
0.316 guarantee). $k=3$ matched the optimum in all 100 settings but took about
70 times longer, and these instances are too small to conclude it is exact.
The E4 chart is left out for space; it is `data/results/e4_budgeted.png` in the
repository.

**Why skew raises cost (E5, right).** A test that is the only one covering some
changed function is *forced*: it is in every solution. As skew goes from 0 to
1.5, forced tests grow from 0% to 63% of greedy's cost, and uncoverable changed
functions from 0 to 14 of 50. Forced cost is a lower bound on the optimum, so
greedy divided by forced cost bounds greedy's ratio where brute force cannot
run: at skew 1.5 the median bound is 1.56. At skew 0 only 1 of 20 instances
has any forced test, so there is no useful bound.

## 5. Challenges and takeaways

- The slowest part of the first full experiment run was the instance generator.
  The run took over ten minutes because weighted sampling rebuilt its cumulative
  table on every draw. Precomputing the table brought it under a minute.
- Floating-point rounding gave wrong answers at the budget boundary. Tests whose
  runtimes summed exactly to the budget were rejected, and greedy and the exact
  solver disagreed on the same instance until both used one shared tolerance.
- The "overlap" parameter did not behave the way its name suggests. Raising it
  shrinks the coverable target and creates forced tests. We found this by
  measuring both directly (E5), which replaced our earlier explanation of why
  cost rises with skew.
- Our first test suite still passed with pruning or seeding disabled, so we
  added instances where each of them changes the answer.

The worst-case bounds were loose on our instances. Greedy with pruning averaged
0.6% above optimal, and at the highest skew 63% of greedy's cost is forced
tests, which every solution has to include.

## 6. Conclusion

On 300-test suites the selected tests take 2 to 6% of full-suite runtime on
average and cover every coverable changed function. The tool also reports the
changed functions that no test covers. The guarantees are proved in section 3
and checked against brute force in the test suite. The limitations are that the
data is synthetic, coverage is static, and exact comparison stops at 22 tests.
The next steps would be real coverage data and an integer-programming baseline.

## 7. Individual contributions

The initial implementation (the problem model, the greedy, budgeted and exact
algorithms, the generator, the first test suite and experiments E1 to E5,
committed by Welford) was developed jointly by both members. The later work was
done by Sahas: the bug fixes and input validation, the strengthened tests,
lazy greedy, the reverse-delete and timing comparisons, the forced-cost bound,
the rerun of all experiments, and this report.

## 8. AI usage disclosure

AI coding assistants (Anthropic's Claude Code and OpenAI's Codex CLI) were used
in this project. In the final phase they reviewed the code against the project
handout, found and fixed bugs (the budget rounding error, input validation,
command-line crashes), strengthened the tests, added lazy greedy, the
reverse-delete comparison, the timing measurements and the forced-cost bound,
reran the experiments, and drafted this report.

## References

1. V. Chvátal. A greedy heuristic for the set-covering problem. *Mathematics of
   Operations Research*, 4(3):233–235, 1979.
2. S. Khuller, A. Moss and J. Naor. The budgeted maximum coverage problem.
   *Information Processing Letters*, 70(1):39–45, 1999.
3. M. Minoux. Accelerated greedy algorithms for maximizing submodular set
   functions. In *Optimization Techniques*, Springer, 1978 (lazy evaluation).
