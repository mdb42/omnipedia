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


if __name__ == "__main__":
    part1()
    part2()
