"""Escaping local optima on a TSPLIB instance: four methods at an equal evaluation budget.

Article: escaping-local-optima.

Instance kroA100 (TSPLIB, 100 cities, optimal tour length 21,282). Neighborhood: 2-opt
(see tsp.py), n(n-3)/2 = 4,850 moves. One evaluation = computing the length change of one
2-opt move. Every run of every method gets the same budget of evaluations (2 million, then
10 million) and starts from a uniformly random tour. Each run reports the shortest tour found.

- HC-restart: steepest-descent 2-opt (scan all moves, take the one with the most negative
  change, lowest index on ties); at a local optimum, restart from a new random tour. A scan
  that would exceed the budget is not started.
- SA: simulated annealing. Each step draws one 2-opt move uniformly at random, accepts it if
  the change d <= 0, and otherwise with probability exp(-d / T) (Metropolis rule). Geometric
  cooling from T0 to T_END over the budget B: T_k = T0 * (T_END / T0) ** (k / B).
- Tabu: each iteration scans all moves and makes the best admissible one, even if it lengthens
  the tour. The two edges a move removes become tabu through the next TENURE - 1 iterations; a move is
  inadmissible if it would add a tabu edge, unless it gives a tour shorter than the best so far
  (aspiration). Lowest index on ties. If every move is inadmissible, the iteration makes no
  move (its scan still counts).
- ILS: iterated local search. Steepest-descent 2-opt to a local optimum, then repeat: apply a
  random double-bridge move (cut the tour into four segments A B C D at three distinct random
  points and reconnect as A C B D), descend to a local optimum, and keep the result if it is no
  longer than the current one.

SA's temperatures and the tabu tenure were chosen in a short pilot at the 2-million budget on
seeds 900-904, outside the reported range (run with the argument "pilot"); the same settings are
used at both budgets. Reported runs use seeds 0-29. We report the median and interquartile range
of the percentage excess of the best tour over the optimum.
Run: python tools/experiments/evolution/local_search.py          (about 5 minutes)
     python tools/experiments/evolution/local_search.py pilot
"""
import math
import random
import sys

import numpy as np

from tsp import OPTIMA, all_deltas, apply, length, load, moves, quartiles

NAME = "kroA100"
BUDGETS = (2_000_000, 10_000_000)
RUNS = 30
T0, T_END = 100.0, 1.0
TENURE = 40


def random_tour(n, rng):
    t = list(range(n))
    rng.shuffle(t)
    return t


def descend(D, t, I, J, budget_left):
    """Steepest-descent 2-opt from t. Returns (tour, length, evaluations used, at local optimum)."""
    m, used = len(I), 0
    cur = length(D, t)
    while used + m <= budget_left:
        dl = all_deltas(D, t, I, J)
        used += m
        k = int(np.argmin(dl))
        if dl[k] >= 0:
            return t, cur, used, True
        apply(t, int(I[k]), int(J[k]))
        cur += int(dl[k])
    return t, cur, used, False


def hc_restart(D, I, J, seed, budget):
    rng = random.Random(seed)
    n, used, best, climbs = len(D), 0, math.inf, 0
    while used + len(I) <= budget:
        t, cur, u, done = descend(D, random_tour(n, rng), I, J, budget - used)
        used += u
        best = min(best, cur)
        climbs += done
    return best, climbs


def sa(D, I, J, seed, budget, t0=T0, t_end=T_END):
    rng = random.Random(seed)
    n = len(D)
    Dl = D.tolist()
    Il, Jl = I.tolist(), J.tolist()
    m = len(Il)
    t = random_tour(n, rng)
    cur = length(D, t)
    best = cur
    ratio = (t_end / t0) ** (1.0 / budget)
    T = t0
    for _ in range(budget):
        k = int(rng.random() * m)
        i, j = Il[k], Jl[k]
        a, b, c = t[i], t[i + 1], t[j]
        e = t[j + 1] if j + 1 < n else t[0]
        d = Dl[a][c] + Dl[b][e] - Dl[a][b] - Dl[c][e]
        if d <= 0 or rng.random() < math.exp(-d / T):
            t[i + 1:j + 1] = t[i + 1:j + 1][::-1]
            cur += d
            if cur < best:
                best = cur
        T *= ratio
    return best


def tabu(D, I, J, seed, budget, tenure=TENURE):
    rng = random.Random(seed)
    n, m = len(D), len(I)
    t = np.array(random_tour(n, rng))
    cur = length(D, t)
    best = cur
    until = np.zeros((n, n), dtype=np.int64)  # edge (u, v) is tabu while iteration < until
    it, used = 0, 0
    while used + m <= budget:
        it += 1
        dl = all_deltas(D, t, I, J)
        used += m
        a, b = t[I], t[(I + 1) % n]
        c, d = t[J], t[(J + 1) % n]
        is_tabu = (until[a, c] > it) | (until[b, d] > it)
        ok = ~is_tabu | (cur + dl < best)
        if not ok.any():
            continue
        k = int(np.flatnonzero(ok)[np.argmin(dl[ok])])
        i, j = int(I[k]), int(J[k])
        for u, v in ((t[i], t[(i + 1) % n]), (t[j], t[(j + 1) % n])):
            until[u, v] = until[v, u] = it + tenure
        t[i + 1:j + 1] = t[i + 1:j + 1][::-1].copy()
        cur += int(dl[k])
        best = min(best, cur)
    return best


def double_bridge(t, rng):
    n = len(t)
    p1, p2, p3 = sorted(rng.sample(range(1, n), 3))
    return t[:p1] + t[p2:p3] + t[p1:p2] + t[p3:]


def ils(D, I, J, seed, budget):
    rng = random.Random(seed)
    n = len(D)
    t, cur, used, _ = descend(D, random_tour(n, rng), I, J, budget)
    kicks = 0
    while used + len(I) <= budget:
        s, sl, u, _ = descend(D, double_bridge(t, rng), I, J, budget - used)
        used += u
        kicks += 1
        if sl <= cur:
            t, cur = s, sl
    return cur, kicks


def excess(L, opt):
    return 100.0 * (L - opt) / opt


def report(label, lengths, opt):
    ex = [excess(L, opt) for L in lengths]
    med, q1, q3 = quartiles(ex)
    print(f"  {label:11s} median excess {med:5.2f}%  IQR {q1:.2f} to {q3:.2f}%  "
          f"best {min(lengths)}  worst {max(lengths)}  optimum reached {sum(L == opt for L in lengths)}/{len(lengths)}")


def pilot(D, I, J, opt):
    seeds, budget = range(900, 905), BUDGETS[0]
    for t0, t_end in ((30.0, 1.0), (100.0, 0.3), (100.0, 1.0), (300.0, 1.0), (300.0, 3.0),
                      (300.0, 10.0), (1000.0, 3.0)):
        report(f"SA {t0:g}/{t_end:g}", [sa(D, I, J, s, budget, t0, t_end) for s in seeds], opt)
    for ten in (5, 10, 20, 40, 60, 100):
        report(f"tabu {ten}", [tabu(D, I, J, s, budget, ten) for s in seeds], opt)


def main():
    D = load(NAME)
    opt = OPTIMA[NAME]
    n = len(D)
    I, J = moves(n)
    print(f"{NAME}: n = {n}, optimum {opt}, 2-opt neighborhood {len(I)} moves")
    if len(sys.argv) > 1 and sys.argv[1] == "pilot":
        pilot(D, I, J, opt)
        return
    print(f"SA T0 = {T0:g}, T_end = {T_END:g}; tabu tenure {TENURE}; {RUNS} runs per method")
    seeds = range(RUNS)
    for budget in BUDGETS:
        print(f"Budget {budget:,} evaluations per run")
        hc = [hc_restart(D, I, J, s, budget) for s in seeds]
        report("HC-restart", [b for b, _ in hc], opt)
        print(f"    completed climbs per run: median {np.median([c for _, c in hc]):.0f}")
        report("SA", [sa(D, I, J, s, budget) for s in seeds], opt)
        report("Tabu", [tabu(D, I, J, s, budget) for s in seeds], opt)
        print(f"    iterations per run: {budget // len(I)}")
        il = [ils(D, I, J, s, budget) for s in seeds]
        report("ILS", [b for b, _ in il], opt)
        print(f"    kicks per run: median {np.median([k for _, k in il]):.0f}")


if __name__ == "__main__":
    main()
