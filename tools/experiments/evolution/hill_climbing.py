"""Hill climbing variants: cost per step against number of steps, and basins of attraction.

Articles: hill-climbing, escaping-local-optima.

Part 1. Four hill climbers with the 2-opt neighborhood on the TSPLIB instance kroA100
(100 cities, optimal tour 21,282; 4,850 moves per tour; see tsp.py). One evaluation = the
length change of one move. Each of 30 seeded runs starts all four variants from the same
uniformly random tour; each variant stops at a 2-opt local optimum (no move shortens the tour).
- simple: scan the moves in the fixed order of tsp.moves, from the start of the list each
  step, and make the first move that shortens the tour.
- steepest: scan all moves and make the one with the most negative change (lowest index on
  ties).
- first-choice: draw the moves in a fresh uniformly random order each step, without
  replacement, and make the first that shortens the tour.
- stochastic: scan all moves and make one chosen uniformly at random among those that shorten
  the tour.
Every variant checks all 4,850 moves at the final tour to confirm a local optimum, and that
scan is counted. Reported: steps (moves made), evaluations, evaluations per step, and the
percentage excess of the final tour over the optimum, as median and interquartile range.

Part 2. Basins of steepest-ascent hill climbing on NK landscapes, N = 16, with the same
generator and seeds as tools/experiments/evolution/landscapes.py (locus i interacts with
i+1..i+K mod N; contributions uniform on [0, 1]; seed 300 + K). Neighborhood: one-bit flips.
Steepest ascent is deterministic (lowest bit index on ties), so it is run from every one of the
65,536 starting points. Reported: the fraction p of starts that end at the global optimum,
the expected number of climbs 1/p for random-restart hill climbing, and the expected number of
evaluations to reach the global optimum by random restarts, computed exactly. A climb that
makes s moves costs 1 + N(s + 1) evaluations (the start, plus one full scan per move and a
final scan that confirms the local optimum).

Run: python tools/experiments/evolution/hill_climbing.py
"""
import numpy as np

from tsp import OPTIMA, all_deltas, apply, length, load, moves, quartiles

RUNS = 30


def climb(D, t, I, J, rule, rng):
    """Run one variant to a local optimum. Returns (final length, steps, evaluations)."""
    t = list(t)
    m = len(I)
    cur, steps, evals = length(D, t), 0, 0
    while True:
        dl = all_deltas(D, t, I, J)
        if rule == "simple":
            neg = np.flatnonzero(dl < 0)
            if len(neg) == 0:
                return cur, steps, evals + m
            k = int(neg[0])
            evals += k + 1
        elif rule == "first-choice":
            order = rng.permutation(m)
            neg = np.flatnonzero(dl[order] < 0)
            if len(neg) == 0:
                return cur, steps, evals + m
            k = int(order[neg[0]])
            evals += int(neg[0]) + 1
        elif rule == "steepest":
            evals += m
            k = int(np.argmin(dl))
            if dl[k] >= 0:
                return cur, steps, evals
        elif rule == "stochastic":
            evals += m
            neg = np.flatnonzero(dl < 0)
            if len(neg) == 0:
                return cur, steps, evals
            k = int(neg[rng.integers(len(neg))])
        apply(t, int(I[k]), int(J[k]))
        cur += int(dl[k])
        steps += 1


def tsp_part():
    name = "kroA100"
    D, opt = load(name), OPTIMA[name]
    n = len(D)
    I, J = moves(n)
    print(f"Part 1: {name}, n = {n}, optimum {opt}, {len(I)} 2-opt moves, {RUNS} runs")
    rules = ("simple", "steepest", "first-choice", "stochastic")
    res = {r: [] for r in rules}
    for seed in range(RUNS):
        start = np.random.default_rng(seed).permutation(n)
        for r in rules:
            res[r].append(climb(D, start, I, J, r, np.random.default_rng(1000 + seed)))
    for r in rules:
        L, S, E = (np.array(x) for x in zip(*res[r]))
        ex = 100.0 * (L - opt) / opt
        parts = []
        for label, xs, fmt in (("steps", S, "{:.0f}"), ("evaluations", E, "{:,.0f}"),
                               ("evals/step", E / S, "{:,.0f}"), ("excess %", ex, "{:.2f}")):
            med, q1, q3 = quartiles(xs)
            parts.append(f"{label} {fmt.format(med)} ({fmt.format(q1)} to {fmt.format(q3)})")
        print(f"  {r:12s} " + "  ".join(parts))
    starts = [length(D, np.random.default_rng(s).permutation(n)) for s in range(RUNS)]
    med, q1, q3 = quartiles(100.0 * (np.array(starts) - opt) / opt)
    print(f"  random starting tours: excess {med:.0f}% ({q1:.0f} to {q3:.0f})")


def nk_table(N, K, rng):
    contrib = rng.random((N, 2 ** (K + 1)))
    xs = np.arange(2 ** N)
    bits = (xs[:, None] >> np.arange(N)) & 1
    total = np.zeros(2 ** N)
    for i in range(N):
        idx = np.zeros(2 ** N, dtype=np.int64)
        for j in range(K + 1):
            idx |= bits[:, (i + j) % N] << j
        total += contrib[i, idx]
    return total / N


def nk_part():
    N = 16
    size = 2 ** N
    xs = np.arange(size)
    print(f"\nPart 2: steepest-ascent basins on NK landscapes, N = {N}, all {size:,} starts")
    for K in (0, 2, 4, 8, 15):
        f = nk_table(N, K, np.random.default_rng(300 + K))
        best = int(np.argmax(f))
        # successor under steepest ascent (itself at a local optimum)
        nbr = xs[:, None] ^ (1 << np.arange(N))[None, :]
        fn = f[nbr]
        j = np.argmax(fn, axis=1)  # first index of the maximum: lowest bit on ties
        succ = np.where(fn[xs, j] > f, nbr[xs, j], xs)
        end, steps = xs.copy(), np.zeros(size, dtype=np.int64)
        while True:
            nxt = succ[end]
            moved = nxt != end
            if not moved.any():
                break
            steps += moved
            end = nxt
        cost = 1 + N * (steps + 1)
        win = end == best
        p = win.mean()
        n_opt = len(np.unique(end))
        line = (f"  K={K:2d}: local optima {n_opt:5d}  p = {p:.4f}  1/p = {1 / p:8.1f}"
                f"  mean steps {steps.mean():.1f}")
        expected = cost[~win].mean() * (1 - p) / p + cost[win].mean() if p < 1 else cost.mean()
        line += f"  expected evaluations with restarts {expected:,.0f}"
        print(line)


if __name__ == "__main__":
    tsp_part()
    nk_part()
