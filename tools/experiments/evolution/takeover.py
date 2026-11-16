"""Takeover times, selection intensity and loss of diversity of common selection schemes.

Article: selection-pressure-and-premature-convergence.

Part 1. Takeover time (Goldberg and Deb, 1991). Selection only: no crossover, no
mutation, generational replacement. The population of n individuals starts with one
individual in each of n fitness classes, class i (i = 1..n) having fitness f = i/n, so the
single best individual has f = 1. Each generation, n individuals are selected (with
replacement) and form the next population. The takeover time of a run is the first
generation at which at least n - 1 individuals belong to the best class, Goldberg and
Deb's definition. A run in which the best class dies out is counted as lost.

Schemes:
  roulette      fitness-proportional selection, n independent spins
  roulette-SUS  fitness-proportional selection, stochastic universal sampling (Baker 1987)
  rank s=2      linear ranking, P(rank r) = (2-s)/n + 2 r (s-1) / (n (n-1)), r = 0 (worst)
                .. n-1 (best), n independent spins; ties broken at random (the class
                totals do not depend on how ties are broken)
  rank s=1.5    the same with s = 1.5
  tourn k       tournament of k individuals drawn uniformly with replacement; the fittest
                wins (k = 2, 4, 8)
  trunc 0.5     truncation: the best half (ties broken at random) is kept and n
                individuals are drawn uniformly from it with replacement

For each scheme and n in (100, 1000): 30 seeded runs (seed = 0..29, one
numpy.random.default_rng(seed) per run), reported as median [Q1, Q3] and range of the
takeover time over the runs that were not lost, and the number of lost runs.
Two predictions are printed next to them:
  closed form   Goldberg and Deb's approximation (their Table 2):
                  proportionate, f = x^c:   (n ln n - 1) / c         (c = 1 here)
                  linear ranking, c0 = 2:   log2 n + log2(ln n)
                  linear ranking, c0 < 2:   (2 / (c0 - 1)) ln(n - 1) (base-e version)
                  tournament of size s:     (ln n + ln ln n) / ln s
                (truncation is not in their paper; log2 n is printed)
  recursion     the first generation at which the deterministic expected-proportion
                recursion reaches (n - 1)/n, starting from 1/n:
                  roulette:   share of class n after t steps = n^t / sum_i i^t
                  ranking:    P' = P (c0 - (c0 - 1) P)  (Goldberg and Deb, eq. 18)
                  tournament: Q' = Q^k with Q = 1 - P
                  truncation: P' = min(1, 2P)

Part 2. Selection intensity and loss of diversity (Blickle and Thiele, 1996). A population
of N = 10,000 fitness values is drawn from the standard normal distribution; N individuals
are selected with independent draws; the selection intensity is measured as the mean
fitness of the selected individuals divided by the population's standard deviation (after
subtracting the population mean), and the loss of diversity as the fraction of the
population never selected. 30 seeds; medians reported. Theory:
  tournament k:  I = E[max of k standard normals] (numerical integration);
                 p_d = k^(-1/(k-1)) - k^(-k/(k-1))
  ranking s:     I = (s - 1)/sqrt(pi);  p_d = (s - 1)/4
  truncation T:  I = phi(z)/T with z = Phi^-1(1 - T);  p_d = 1 - T
Blickle and Thiele's loss of diversity is the fraction of individuals whose expected
number of copies is below one; independent draws also miss some individuals by chance,
so the measured loss is larger. The same quantity with SUS sampling is printed for
ranking, where the expected copies are explicit.

Run: python tools/experiments/evolution/takeover.py
"""
import math
from statistics import NormalDist

import numpy as np

SEEDS = range(30)
MAX_GEN = 100_000


# ------------------------------------------------------------------ samplers


def sus(expected, rng):
    """Stochastic universal sampling: one spin, len(expected) equally spaced pointers.

    expected[i] is individual i's expected number of copies (sums to n)."""
    n = len(expected)
    cum = np.cumsum(expected)
    cum[-1] = n  # guard against rounding
    pointers = rng.random() + np.arange(n)
    return np.searchsorted(cum, pointers, side="right")


def spins(probs, rng):
    """n independent roulette spins."""
    n = len(probs)
    return rng.choice(n, size=n, p=probs)


def ranking_probs(n, s):
    r = np.arange(n)
    return (2 - s) / n + 2 * r * (s - 1) / (n * (n - 1))


# ------------------------------------------------------------- selection step


def select(pop, scheme, rng):
    """Return the indices into pop of the n selected individuals."""
    n = len(pop)
    name, param = scheme
    if name == "roulette":
        f = pop / n
        return spins(f / f.sum(), rng)
    if name == "roulette-SUS":
        f = pop / n
        return sus(n * f / f.sum(), rng)
    if name == "rank":
        # sort ascending with random tie-breaking
        order = np.lexsort((rng.random(n), pop))
        chosen = spins(ranking_probs(n, param), rng)
        return order[chosen]
    if name == "tourn":
        draws = rng.integers(0, n, size=(n, param))
        winners = np.argmax(pop[draws], axis=1)
        return draws[np.arange(n), winners]
    if name == "trunc":
        order = np.lexsort((rng.random(n), pop))
        top = order[n - int(round(param * n)):]
        return top[rng.integers(0, len(top), size=n)]
    raise ValueError(name)


def run(n, scheme, seed):
    rng = np.random.default_rng(seed)
    pop = np.arange(1, n + 1)  # fitness class i has fitness i/n
    for gen in range(1, MAX_GEN + 1):
        pop = pop[select(pop, scheme, rng)]
        best = int(np.sum(pop == n))
        if best == 0:
            return None
        if best >= n - 1:
            return gen
    raise RuntimeError("no takeover within MAX_GEN")


# ------------------------------------------------------------------ theory


def closed_form(n, scheme):
    name, p = scheme
    ln = math.log
    if name in ("roulette", "roulette-SUS"):
        return (n * ln(n) - 1) / 1.0
    if name == "rank":
        if p == 2:
            return math.log2(n) + math.log2(ln(n))
        return 2 / (p - 1) * ln(n - 1)
    if name == "tourn":
        return (ln(n) + ln(ln(n))) / ln(p)
    if name == "trunc":
        return math.log2(n)


def recursion(n, scheme):
    name, p = scheme
    target = (n - 1) / n
    if name in ("roulette", "roulette-SUS"):
        logs = np.log(np.arange(1, n + 1))
        t = 0
        while True:
            t += 1
            share = math.exp(t * logs[-1] - np.logaddexp.reduce(t * logs))
            if share >= target:
                return t
    P = 1 / n
    t = 0
    while P < target:
        t += 1
        if name == "rank":
            P = P * (p - (p - 1) * P)
        elif name == "tourn":
            P = 1 - (1 - P) ** p
        elif name == "trunc":
            P = min(1.0, 2 * P)
    return t


def describe(xs):
    a = np.array(xs, dtype=float)
    q1, med, q3 = np.percentile(a, [25, 50, 75])
    return f"{med:7.1f} [{q1:7.1f}, {q3:7.1f}]  range {int(a.min())}-{int(a.max())}"


SCHEMES = [
    ("roulette", None),
    ("roulette-SUS", None),
    ("rank", 2.0),
    ("rank", 1.5),
    ("tourn", 2),
    ("tourn", 4),
    ("tourn", 8),
    ("trunc", 0.5),
]


def label(scheme):
    name, p = scheme
    if p is None:
        return name
    if name == "rank":
        return f"rank s={p:g}"
    if name == "trunc":
        return f"trunc T={p:g}"
    return f"tourn k={p}"


def part1():
    print("Part 1: takeover time, selection only, one best individual, 30 seeds")
    for n in (100, 1000):
        print(f"\nn = {n}")
        print(f"{'scheme':14s} {'closed form':>11s} {'recursion':>9s}   "
              f"{'simulated median [Q1, Q3]  range':38s} lost")
        for scheme in SCHEMES:
            times = [run(n, scheme, s) for s in SEEDS]
            done = [t for t in times if t is not None]
            lost = len(times) - len(done)
            print(f"{label(scheme):14s} {closed_form(n, scheme):11.1f} "
                  f"{recursion(n, scheme):9d}   {describe(done):38s} {lost:2d}/30")


# --------------------------------------------------------------- part 2


def expected_max_normal(k):
    """E[max of k iid N(0,1)] = integral of x k phi(x) Phi(x)^(k-1) dx."""
    nd = NormalDist()
    xs = np.linspace(-10, 10, 200_001)
    phi = np.exp(-xs ** 2 / 2) / math.sqrt(2 * math.pi)
    Phi = np.array([nd.cdf(x) for x in xs[::100]])
    Phi = np.interp(xs, xs[::100], Phi)
    y = xs * k * phi * Phi ** (k - 1)
    return float(np.sum((y[1:] + y[:-1]) / 2) * (xs[1] - xs[0]))


def part2():
    N = 10_000
    print("\nPart 2: selection intensity and loss of diversity, N = 10,000 normal fitness "
          "values, 30 seeds (medians)")
    print(f"{'scheme':14s} {'I theory':>8s} {'I measured':>10s} {'p_d theory':>10s} "
          f"{'p_d measured':>12s}")
    nd = NormalDist()
    rows = []
    for k in (2, 4, 8):
        rows.append((("tourn", k), expected_max_normal(k),
                     k ** (-1 / (k - 1)) - k ** (-k / (k - 1))))
    for s in (2.0, 1.5):
        rows.append((("rank", s), (s - 1) / math.sqrt(math.pi), (s - 1) / 4))
    T = 0.5
    z = nd.inv_cdf(1 - T)
    rows.append((("trunc", T), nd.pdf(z) / T, 1 - T))
    for scheme, I_th, pd_th in rows:
        Is, pds = [], []
        for seed in SEEDS:
            rng = np.random.default_rng(1000 + seed)
            f = rng.standard_normal(N)
            idx = select_values(f, scheme, rng)
            Is.append((f[idx].mean() - f.mean()) / f.std())
            pds.append(1 - len(np.unique(idx)) / N)
        print(f"{label(scheme):14s} {I_th:8.4f} {np.median(Is):10.4f} {pd_th:10.4f} "
              f"{np.median(pds):12.4f}")
    for s in (2.0, 1.5):
        pds = []
        for seed in SEEDS:
            rng = np.random.default_rng(1000 + seed)
            f = rng.standard_normal(N)
            order = np.argsort(f, kind="stable")
            idx = order[sus(N * ranking_probs(N, s), rng)]
            pds.append(1 - len(np.unique(idx)) / N)
        print(f"rank s={s:g} with SUS: p_d measured {np.median(pds):.4f} "
              f"(theory {(s - 1) / 4:.4f})")


def select_values(f, scheme, rng):
    """Selection on real-valued fitness (no ties with probability 1)."""
    n = len(f)
    name, p = scheme
    if name == "tourn":
        draws = rng.integers(0, n, size=(n, p))
        return draws[np.arange(n), np.argmax(f[draws], axis=1)]
    order = np.argsort(f, kind="stable")
    if name == "rank":
        return order[spins(ranking_probs(n, p), rng)]
    if name == "trunc":
        top = order[n - int(round(p * n)):]
        return top[rng.integers(0, len(top), size=n)]
    raise ValueError(name)


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    r3 = lambda xs: [round(float(x), 3) for x in xs]
    # Proportional selection on fitness 1..4 and 101..104: expected copies 4 f / sum f.
    assert r3(4 * f / 10 for f in (1, 2, 3, 4)) == [0.4, 0.8, 1.2, 1.6]
    assert r3(4 * f / 410 for f in (101, 102, 103, 104)) == [0.985, 0.995, 1.005, 1.015]
    # SUS: an interval of width e holds floor(e) or floor(e) + 1 pointers, the latter with
    # probability e - floor(e); checked on Goldberg's expected copies with a fine grid of offsets.
    exp = [4 * f / 1170 for f in (169, 576, 64, 361)]
    edges = np.concatenate([[0.0], np.cumsum(exp)])
    offsets = (np.arange(200_000) + 0.5) / 200_000
    for i, e in enumerate(exp):
        counts = sum(((offsets + j >= edges[i]) & (offsets + j < edges[i + 1])).astype(int) for j in range(4))
        assert set(np.unique(counts)) <= {math.floor(e), math.floor(e) + 1}
        assert abs((counts == math.floor(e) + 1).mean() - (e - math.floor(e))) < 1e-4
        assert abs(counts.mean() - e) < 1e-4
    print("  SUS on Goldberg's strings: counts are floor or floor + 1, the latter with probability frac(e)")
    # Linear ranking: probabilities sum to 1; the best expects s copies and the worst 2 - s.
    for n in (4, 100):
        for s in (1.5, 2.0):
            p = ranking_probs(n, s)
            assert abs(p.sum() - 1) < 1e-12 and abs(n * p[-1] - s) < 1e-12 and abs(n * p[0] - (2 - s)) < 1e-12
    # Tournament of size k with replacement: the best expects n (1 - (1 - 1/n)^k) copies.
    best_tour = 100 * (1 - (1 - 1 / 100) ** 2)
    best_prop = 1.0 / np.mean(np.arange(1, 101) / 100)
    assert round(best_tour, 2) == 1.99 and round(best_prop, 2) == 1.98
    assert round(100 * (1 - 0.99 ** 4), 2) == 3.94
    print(f"  n = 100: the best expects {best_tour:.3f} copies under binary tournament, "
          f"{best_prop:.3f} under proportional selection on f = i/n")
    # Binary tournament among four: enumerate the 16 equally likely ordered pairs of contestants
    # (drawn with replacement); the higher rank wins. Four tournaments give the expected copies.
    wins = [0, 0, 0, 0]
    for a in range(4):
        for b in range(4):
            wins[max(a, b)] += 1
    assert wins == [1, 3, 5, 7] and [4 * c / 16 for c in wins] == [0.25, 0.75, 1.25, 1.75]
    assert wins == [2 * i - 1 for i in (1, 2, 3, 4)]
    # Ranking with s = 2 against binary tournament: 2r/(n-1) - (2r+1)/n = (2r - (n-1))/(n(n-1)),
    # at most 1/n in size; both are within 2/n of 2q with q = r/n.
    for n in (4, 100, 1000):
        r = np.arange(n)
        rank, tour = n * ranking_probs(n, 2.0), (2 * r + 1) / n
        assert np.allclose(rank, 2 * r / (n - 1))
        assert np.allclose(rank - tour, (2 * r - (n - 1)) / (n * (n - 1)))
        assert np.abs(rank - tour).max() <= 1 / n + 1e-12
        assert np.abs(rank - 2 * r / n).max() <= 2 / n + 1e-12 and np.abs(tour - 2 * r / n).max() <= 2 / n
    assert abs(4 * ranking_probs(4, 2.0)[-1] - 1.75 - 0.25) < 1e-12
    # The tournament recursion with k = 2 is the ranking recursion with c0 = 2.
    for P in np.linspace(0, 1, 101):
        assert abs((1 - (1 - P) ** 2) - P * (2 - P)) < 1e-12
    # Drift: the simulated median takeover time of proportional selection with independent
    # spins (runs in which the best survived) against the recursion, both recomputed here.
    rec = recursion(100, ("roulette", None))
    times = [t for t in (run(100, ("roulette", None), s) for s in SEEDS) if t is not None]
    assert rec == 459 and len(times) == 13 and np.median(times) == 100.0
    assert np.median(times) / rec < 0.25
    print(f"  proportional, independent spins, n = 100: median takeover {np.median(times):g} generations "
          f"in {len(times)} surviving runs; recursion {rec}")
    # Loss of diversity of a tournament of size k: the shortfall below one copy, summed over the
    # ranks that expect fewer than one, in a population of 100,000 (expected copies of rank
    # fraction q: n ((i/n)^k - ((i-1)/n)^k)), against the closed form k^(-1/(k-1)) - k^(-k/(k-1)).
    n = 100_000
    i = np.arange(1, n + 1)
    for k in (2, 4, 8):
        copies = n * ((i / n) ** k - ((i - 1) / n) ** k)
        shortfall = np.clip(1 - copies, 0, None).sum() / n
        assert abs(shortfall - (k ** (-1 / (k - 1)) - k ** (-k / (k - 1)))) < 1e-4
        if k == 2:
            assert round(shortfall, 4) == 0.25
    # Fitness sharing: three individuals of fitness 1 at 0, 0.1 and 1.0, sigma_share = 0.5, alpha = 1.
    pos = [0.0, 0.1, 1.0]
    sh = lambda d: 1 - d / 0.5 if d < 0.5 else 0.0
    niche = [sum(sh(abs(a - b)) for b in pos) for a in pos]
    shared = [1 / c for c in niche]
    copies = [3 * v / sum(shared) for v in shared]
    assert r3(niche) == [1.8, 1.8, 1.0] and r3(shared) == [0.556, 0.556, 1.0]
    assert round(sum(shared), 3) == 2.111 and [round(c, 2) for c in copies] == [0.79, 0.79, 1.42]
    print(f"  sharing example: niche counts {r3(niche)}, shared fitness {r3(shared)}, copies {r3(copies)}")


if __name__ == "__main__":
    part1()
    part2()
    reference_pass()
