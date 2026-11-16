"""Worked examples for the article escaping-local-optima.

1. Metropolis acceptance probabilities exp(-delta / T) for a few cost increases and
   temperatures.

2. Simulated annealing on the 1-D landscape of hill_climbing_examples.py (maximize f on
   x = 0..60). Proposal: x - 1 or x + 1 with probability 1/2 each (a proposal off the end is
   rejected, so the chain stays put). Acceptance: always if f does not fall, otherwise with
   probability exp(-(f(x) - f(y)) / T_k). The depth of every local maximum is computed by
   the definition (the smallest descent needed to reach a strictly higher state), giving d*.
   The distribution of the chain, started uniformly, is propagated EXACTLY (no sampling) for
   10^6 steps under four schedules: logarithmic T_k = c / log(k + 1) with c = d* and with
   c = d*/3, geometric cooling, and a fixed low temperature. Reported: the probability of
   being at the global maximum and at the local maximum x = 8 at k = 10, 100, ..., 10^6.

3. Simulated annealing on kroA100 exactly as in local_search.py (seed 0, 2 million steps,
   T from 100 to 1), instrumented: temperature, current and best length, and the share of
   proposed worsening moves that were accepted, and the median increase of a proposed
   worsening move, in windows of 20,000 steps.

4. Tabu search traced on a 12-city instance (the first 12 cities of kroA100): 2-opt
   neighborhood (54 moves), tenure 3 (and tenure 0 for contrast), aspiration by best-so-far, ties by move order, as in
   local_search.py. Started from a 2-opt local optimum reached by steepest descent from a
   seeded random tour (seed 0), so that the first moves are uphill. The optimum of the
   12-city instance is computed exactly by the Held-Karp dynamic program.

5. Random restarts on 8-queens: the distribution of the number of runs needed, measured with
   the restart trials of hill_climbing_puzzles.py (10,000 trials, seed 1000, random ties),
   against the geometric prediction P(solved within k runs) = 1 - (1 - p)^k.

Run: python tools/experiments/evolution/escaping_examples.py
"""
import math
import random

import numpy as np

from hill_climbing_examples import LANDSCAPE_1D

# ---------------------------------------------------------------- 1. acceptance table

DELTAS = (10, 50, 200)
TEMPS = (1, 10, 100, 1000)


def report_acceptance():
    print('exp(-delta/T):')
    for d in DELTAS:
        print(f'  delta {d:4d}: ' + '  '.join(f'T={T}: {math.exp(-d / T):.4g}' for T in TEMPS))


# ---------------------------------------------------------------- 2. exact SA chain on 1-D

def depths(f=LANDSCAPE_1D):
    """Depth of each non-global local maximum (states with no strictly higher neighbor),
    maximization version of Hajek's definition: the smallest d > 0 such that a strictly
    higher state can be reached without going below f(x) - d."""
    n, top = len(f), max(f)
    out = {}
    for x in range(n):
        nb = [y for y in (x - 1, x + 1) if 0 <= y < n]
        if any(f[y] > f[x] for y in nb) or f[x] == top:
            continue
        # walk left and right; the cheapest route to a higher state goes one way
        best = math.inf
        for step in (-1, 1):
            low, y = f[x], x
            while 0 <= y + step < n:
                y += step
                if f[y] > f[x]:
                    best = min(best, f[x] - low)
                    break
                low = min(low, f[y])
        if best > 0:              # a shoulder can be left without descending: not a local maximum
            out[x] = best
    return out


def transition_parts(f=LANDSCAPE_1D):
    f = np.asarray(f, float)
    up = np.append(f[1:] - f[:-1], np.nan)       # change moving x -> x+1
    down = np.insert(f[:-1] - f[1:], 0, np.nan)   # change moving x -> x-1
    return up, down


def propagate(schedule, steps, checkpoints, f=LANDSCAPE_1D):
    """Exact distribution of the chain after each checkpoint. schedule(k) -> T_k, k >= 1."""
    n = len(f)
    up, down = transition_parts(f)
    p = np.full(n, 1.0 / n)
    out = {}
    cps = set(checkpoints)
    for k in range(1, steps + 1):
        T = schedule(k)
        with np.errstate(over='ignore', invalid='ignore'):
            a_up = np.where(np.isnan(up), 0.0, np.minimum(1.0, np.exp(np.minimum(up, 0) / T)))
            a_dn = np.where(np.isnan(down), 0.0, np.minimum(1.0, np.exp(np.minimum(down, 0) / T)))
        go_up, go_dn = 0.5 * a_up, 0.5 * a_dn
        q = p * (1 - go_up - go_dn)
        q[1:] += (p * go_up)[:-1]
        q[:-1] += (p * go_dn)[1:]
        p = q
        if k in cps:
            out[k] = p.copy()
    return out


SCHEDULES = {
    'log c=6': lambda k: 6.0 / math.log(k + 1),
    'log c=2': lambda k: 2.0 / math.log(k + 1),
    'geometric 10 to 0.1': lambda k: 10.0 * (0.01 ** (k / 1_000_000)),
    'fixed T=0.5': lambda k: 0.5,
}
STEPS_1D = 1_000_000
CHECKS_1D = sorted(set(int(round(10 ** e)) for e in np.arange(0, 6.01, 0.125)))


def chain_results():
    return {name: propagate(s, STEPS_1D, CHECKS_1D) for name, s in SCHEDULES.items()}


def boltzmann(T, f=LANDSCAPE_1D):
    """Stationary distribution of the chain at fixed T: proportional to exp(f(x) / T)
    (Metropolis acceptance with a symmetric proposal is reversible with respect to it)."""
    w = np.exp((np.asarray(f, float) - max(f)) / T)
    return w / w.sum()


def report_chain(res=None):
    d = depths()
    print('\ndepths of the local maxima of the 1-D landscape:', d, ' d* =', max(d.values()))
    for T in (0.5, 1.0, 2.0, 5.0):
        b = boltzmann(T)
        print(f'  Boltzmann at T={T}: P(x=36) {b[36]:.4f}  P(x=35..37) {b[35:38].sum():.4f}'
              f'  P(flat max 45..50) {b[45:51].sum():.4f}  P(x=8) {b[8]:.4f}')
    for T in (1.0, 0.5):
        print(f'  Boltzmann P(x=8) at T={T}: {boltzmann(T)[8]:.3g}')
    for T in (2.0, 0.5):
        print(f'  six proposed-and-accepted falls of 1 in a row at T={T}: {(math.exp(-1 / T) / 2) ** 6:.3g}')
    for d_ in (1, 2, 3, 6):
        print(f'  accept a drop of {d_} at T=2: {math.exp(-d_ / 2):.4f}; at T=0.5: {math.exp(-d_ / 0.5):.4g}')
    if res is None:
        res = chain_results()
    for name, r in res.items():
        line = '  '.join(f'k=1e{int(math.log10(k))}: {r[k][36]:.4f}/{r[k][8]:.4f}'
                         for k in (10, 100, 1000, 10_000, 100_000, 1_000_000))
        print(f'  {name:20s} P(x=36)/P(x=8): {line}')
    return res


# ---------------------------------------------------------------- 3. SA trace on kroA100

SA_STATS = {}


def sa_trace(seed=0, budget=2_000_000, t0=100.0, t_end=1.0, window=20_000):
    from tsp import length, load, moves
    D = load('kroA100')
    I, J = moves(len(D))
    rng = random.Random(seed)
    n = len(D)
    Dl = D.tolist()
    Il, Jl = I.tolist(), J.tolist()
    m = len(Il)
    t = list(range(n))
    rng.shuffle(t)
    cur = length(D, t)
    best = cur
    ratio = (t_end / t0) ** (1.0 / budget)
    T = t0
    rows = []
    worse = acc_worse = acc_all = 0
    pos = []
    SA_STATS.clear()
    SA_STATS.update(accepted_worse=[], last_move=0, last_best=0)
    for step in range(1, budget + 1):
        k = int(rng.random() * m)
        i, j = Il[k], Jl[k]
        a, b, c = t[i], t[i + 1], t[j]
        e = t[j + 1] if j + 1 < n else t[0]
        d = Dl[a][c] + Dl[b][e] - Dl[a][b] - Dl[c][e]
        if d > 0:
            worse += 1
            pos.append(d)
        if d <= 0 or rng.random() < math.exp(-d / T):
            t[i + 1:j + 1] = t[i + 1:j + 1][::-1]
            cur += d
            acc_all += 1
            if d != 0:
                SA_STATS['last_move'] = step
            if d > 0:
                acc_worse += 1
                SA_STATS['accepted_worse'].append((step, d))
            if cur < best:
                best = cur
                SA_STATS['last_best'] = step
        T *= ratio
        if step % window == 0:
            rows.append((step, T, cur, best, acc_worse / max(worse, 1), acc_all / window,
                         float(np.median(pos))))
            worse = acc_worse = acc_all = 0
            pos = []
    return rows, best


def report_sa(rows=None, best=None):
    if rows is None:
        rows, best = sa_trace()
    print(f'\nSA on kroA100, seed 0: best {best} ({100 * (best - 21282) / 21282:.2f}% above optimum)')
    for r in rows[::10]:
        print(f'  step {r[0]:>9,}  T {r[1]:7.2f}  current {r[2]:6d}  best {r[3]:6d}'
              f'  worsening accepted {100 * r[4]:5.2f}%  all accepted {100 * r[5]:5.2f}%'
              f'  median worsening delta {r[6]:.0f}')
    med = [r[6] for r in rows]
    print(f'  median proposed worsening delta per window: {min(med):.0f} to {max(med):.0f}')
    aw = SA_STATS['accepted_worse']
    print(f"  accepted worsening moves: {len(aw)}, median delta {np.median([d for _, d in aw]):.0f},"
          f" 90th percentile {np.percentile([d for _, d in aw], 90):.0f}, max {max(d for _, d in aw)};"
          f" last at step {aw[-1][0]:,}")
    print(f"  last move that changed the length at step {SA_STATS['last_move']:,};"
          f" last new best at step {SA_STATS['last_best']:,}")
    return rows, best


# ---------------------------------------------------------------- 4. tabu trace

def small_instance(k=10):
    from tsp import load
    return load('kroA100')[:k, :k]


def tour_len(D, t):
    return int(sum(D[t[i], t[(i + 1) % len(t)]] for i in range(len(t))))


def two_opt_moves(n):
    return [(i, j) for i in range(n - 1) for j in range(i + 2, n) if not (i == 0 and j == n - 1)]


def move_delta(D, t, i, j):
    n = len(t)
    a, b, c, d = t[i], t[(i + 1) % n], t[j], t[(j + 1) % n]
    return int(D[a, c] + D[b, d] - D[a, b] - D[c, d])


def descend_small(D, t):
    mv = two_opt_moves(len(t))
    t = list(t)
    while True:
        dl = [move_delta(D, t, i, j) for i, j in mv]
        k = int(np.argmin(dl))
        if dl[k] >= 0:
            return t
        i, j = mv[k]
        t[i + 1:j + 1] = t[i + 1:j + 1][::-1]


def tabu_trace(D, t, tenure=3, iters=12):
    n = len(t)
    mv = two_opt_moves(n)
    t = list(t)
    cur = tour_len(D, t)
    best = cur
    until = {}
    rows = []
    for it in range(1, iters + 1):
        cand = []
        for k, (i, j) in enumerate(mv):
            a, b, c, d = t[i], t[(i + 1) % n], t[j], t[(j + 1) % n]
            dl = move_delta(D, t, i, j)
            tabu = until.get(frozenset((a, c)), 0) > it or until.get(frozenset((b, d)), 0) > it
            ok = (not tabu) or cur + dl < best
            cand.append((dl, k, tabu, ok, (a, b, c, d)))
        ranked = sorted(cand)
        chosen = next(c for c in ranked if c[3])
        skipped = [c for c in ranked if c[0] < chosen[0] or (c[0] == chosen[0] and c[1] < chosen[1])]
        dl, k, tabu, _, (a, b, c, d) = chosen
        i, j = mv[k]
        for u, v in ((a, b), (c, d)):
            until[frozenset((u, v))] = it + tenure
        t[i + 1:j + 1] = t[i + 1:j + 1][::-1]
        cur += dl
        best = min(best, cur)
        rows.append({'it': it, 'removed': ((a, b), (c, d)), 'added': ((a, c), (b, d)), 'delta': dl,
                     'skipped_tabu': [(s[0], s[4]) for s in skipped if s[2] and not s[3]],
                     'aspiration': tabu, 'length': cur, 'best': best, 'tour': list(t)})
    return rows


def held_karp(D):
    """Optimal tour length by dynamic programming over subsets (Held and Karp)."""
    n = len(D)
    INF = 1 << 60
    dp = np.full((1 << n, n), INF, dtype=np.int64)
    dp[1, 0] = 0
    for S in range(1, 1 << n, 2):
        row = dp[S]
        for j in range(n):
            if row[j] >= INF:
                continue
            for k in range(1, n):
                if not (S >> k) & 1:
                    T = S | (1 << k)
                    v = row[j] + D[j, k]
                    if v < dp[T, k]:
                        dp[T, k] = v
    full = (1 << n) - 1
    return int(min(dp[full, j] + D[j, 0] for j in range(1, n)))


TABU_CITIES, TABU_SEED, TABU_TENURE = 12, 0, 3


def tabu_example(tenure=TABU_TENURE, iters=12):
    D = small_instance(TABU_CITIES)
    rng = random.Random(TABU_SEED)
    t0 = list(range(TABU_CITIES))
    rng.shuffle(t0)
    start = descend_small(D, t0)
    return D, t0, start, tabu_trace(D, start, tenure, iters)


def report_tabu():
    D, t0, start, rows = tabu_example()
    opt = held_karp(D)
    print(f'\nTabu on the first {TABU_CITIES} cities of kroA100. Optimum {opt}')
    print(f'  random tour {t0} length {tour_len(D, t0)}; 2-opt local optimum {start}'
          f' length {tour_len(D, start)}')
    for tenure in (0, TABU_TENURE):
        print(f'  tenure {tenure}:')
        for r in tabu_example(tenure)[3]:
            print(f"  it {r['it']:2d}: remove {r['removed']} add {r['added']} delta {r['delta']:+5d}"
                  f" -> {r['length']} best {r['best']}  tabu moves skipped {r['skipped_tabu']}"
                  + ('  (aspiration)' if r['aspiration'] else ''))


# ---------------------------------------------------------------- 5. restarts on 8-queens

def restart_runs(sideways):
    from hill_climbing_puzzles import queens_climb, random_queens
    rng = random.Random(1000)
    runs_list = []
    for _ in range(10000):
        runs = 0
        while True:
            runs += 1
            solved, *_ = queens_climb(random_queens(rng), rng, sideways, 'random')
            if solved:
                break
        runs_list.append(runs)
    return runs_list


P_QUEENS = {0: 0.1402, 100: 0.9428}   # pooled success rates, hill_climbing_puzzles.py Q1


def report_restarts():
    print('\n8-queens random restarts: P(solved within k runs), measured vs 1-(1-p)^k')
    out = {}
    for sw in (0, 100):
        runs = np.array(restart_runs(sw))
        p = P_QUEENS[sw]
        out[sw] = runs
        print(f'  sideways {sw}: mean runs {runs.mean():.2f}')
        for k in (1, 2, 5, 10, 20, 30):
            print(f'    k={k:2d}: measured {np.mean(runs <= k):.4f}  predicted {1 - (1 - p) ** k:.4f}')
        for target in (0.9, 0.99):
            k = math.ceil(math.log(1 - target) / math.log(1 - p))
            print(f'    runs for {target:.0%} confidence: {k}; measured share within {k}: {np.mean(runs <= k):.4f}')
    return out


def transition_matrix(T, f=LANDSCAPE_1D):
    """One annealing step at fixed T as a matrix: P[x, y] = probability of moving x -> y."""
    n = len(f)
    P = np.zeros((n, n))
    for x in range(n):
        for y in (x - 1, x + 1):
            if 0 <= y < n:
                P[x, y] = 0.5 * min(1.0, math.exp((float(f[y]) - float(f[x])) / T))
        P[x, x] = 1.0 - P[x].sum()
    return P


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    f = LANDSCAPE_1D
    # Geometric distribution: sum k q^(k-1) = 1/(1-q)^2, so the mean number of climbs is 1/p.
    p = 0.1402
    q = 1 - p
    s = sum(k * q ** (k - 1) for k in range(1, 5000))
    assert abs(s - 1 / (1 - q) ** 2) < 1e-9 and abs(p * s - 1 / p) < 1e-9
    assert round(1 / p, 1) == 7.1
    for pp, c_s, c_f in ((0.1402, 4.09, 3.05), (0.9428, 19.16, 60.68)):
        assert round(c_s + (1 - pp) / pp * c_f, 1) == 22.8
    assert math.ceil(math.log(0.1) / math.log(0.8598)) == 16
    assert math.ceil(math.log(0.01) / math.log(0.8598)) == 31
    # Acceptance example.
    assert round(math.exp(-50 / 100), 3) == 0.607 and round(math.exp(-10 / 10), 3) == 0.368
    # Detailed balance and stationarity of the Boltzmann distribution, every pair of
    # neighbors (including pairs of equal height), at each temperature of the table.
    for T in (5.0, 2.0, 1.0, 0.5):
        P, pi = transition_matrix(T), boltzmann(T)
        for x in range(len(f) - 1):
            assert abs(pi[x] * P[x, x + 1] - pi[x + 1] * P[x + 1, x]) < 1e-15
        assert np.allclose(pi @ P, pi, atol=1e-15)
        assert P[0, 0] >= 0.5                         # the chain can stay put at x = 0
        assert all(P[x, x + 1] > 0 and P[x + 1, x] > 0 for x in range(len(f) - 1))   # irreducible
    b = boltzmann(5.0)
    assert round(b[45:51].sum(), 4) == 0.1907 and round(b[36], 4) == 0.0579
    # Convergence at fixed T = 2 from three different starts (repeated squaring: 2^20 steps).
    P, pi = transition_matrix(2.0), boltzmann(2.0)
    M = P.copy()
    for _ in range(20):
        M = M @ M
    for start in (0, 8, 60):
        assert np.abs(M[start] - pi).max() < 1e-9
    assert np.abs(np.full(len(f), 1 / len(f)) @ M - pi).max() < 1e-9
    print('  detailed balance, stationarity and convergence at T = 2 checked')
    # Logarithmic schedule T_k = c / log(k + 1).
    assert round(math.exp(10) - 1, -3) == 22000
    assert f'{math.exp(20):.2g}' == '4.9e+08'
    c = 100 * math.log(2)                              # T_1 = c / log 2 = 100
    assert abs(math.exp(c) - 2.0 ** 100) / 2.0 ** 100 < 1e-9   # T_k = 1 at k + 1 = 2^100
    assert f'{2.0 ** 100:.2g}' == '1.3e+30'
    # Depths and Hajek's constant; the example with c = 4.
    d = depths()
    assert (d[8], d[45], d[60]) == (6, 3, 4) and max(d.values()) == 6 and 4 < max(d.values())
    # Tabu trace: three uphill moves, then three downhill moves, as the page totals them.
    rows = tabu_example()[3]
    assert [r['delta'] for r in rows[:6]] == [11, 32, 113, -180, -32, -11]
    assert sum(r['delta'] for r in rows[:3]) == 156 and sum(r['delta'] for r in rows[3:6]) == -223
    rows0 = tabu_example(0)[3]
    assert [r['delta'] for r in rows0[:4]] == [11, -11, 11, -11]
    # Scans available to a full-scan method at 2 million evaluations.
    assert 2_000_000 // 4850 == 412
    print('  all reference-pass checks passed')


if __name__ == '__main__':
    report_acceptance()
    report_tabu()
    report_restarts()
    report_sa()
    report_chain()
    reference_pass()
