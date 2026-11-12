"""Every number in the worked examples of /wiki/crawl-freshness. Requires numpy and scipy.

Model (Cho and Garcia-Molina): a page changes as a Poisson process with rate lam (changes per
day) and is revisited at fixed intervals I = 1/f days. Derived in the article:
    expected freshness at time t after a visit:  exp(-lam t)
    time-averaged freshness:   F(lam, f) = (1 - exp(-r)) / r,               r = lam / f
    expected age at time t:    t - (1 - exp(-lam t)) / lam
    time-averaged age:         A(lam, f) = I (1/2 - 1/r + (1 - exp(-r)) / r**2)

Sections:
  1. one page, lam = 1 per day, revisited daily: freshness and age at a few times, and averages.
  2. check of the closed forms by simulating Poisson changes (30 seeded runs, median and IQR).
  3. two pages (lam = 9 and 1), 10 visits a day: uniform, proportional, best split.
  4. the optimal allocation for five pages with lam = 1..5 and 5 visits a day (Lagrange condition).
  5. the marginal value dF/df of an extra visit, for the Lagrange explanation.

Run:  python freshness_math.py
"""
import math
import random
import statistics

import numpy as np
from scipy.optimize import brentq


def F(lam, f):
    """Time-averaged freshness of a page with change rate lam visited f times per unit time."""
    if f <= 0:
        return 0.0
    r = lam / f
    return (1 - math.exp(-r)) / r


def A(lam, f):
    """Time-averaged age (in time units) of the same page."""
    I = 1 / f
    r = lam * I
    return I * (0.5 - 1 / r + (1 - math.exp(-r)) / r ** 2)


def dF(lam, f):
    """Derivative of F(lam, f) with respect to f: the freshness gained by one more visit per unit time."""
    r = lam / f
    return (1 - math.exp(-r)) / lam - math.exp(-r) / f


def simulate(lam, I, horizon, rng):
    """Simulate Poisson changes and fixed-interval visits; return time-averaged freshness and age."""
    fresh = age = 0.0
    t0 = 0.0
    while t0 < horizon:
        first = rng.expovariate(lam)            # time of first change after the visit
        if first < I:
            fresh += first
            age += (I - first) ** 2 / 2         # age grows linearly from the change until the next visit
        else:
            fresh += I
        t0 += I
    n = horizon / I
    return fresh / (n * I), age / (n * I)


def optimal_allocation(lams, total):
    """Maximize sum F(lam_i, f_i) subject to sum f_i = total, f_i >= 0.
    Lagrange: dF/df_i = mu for every page that gets visits; pages whose dF at f -> 0 is below mu get none.
    dF/df at f -> 0 tends to 1/lam (visiting a page that never stays fresh still buys 1/lam per visit)."""
    def f_for(lam, mu):
        if 1 / lam <= mu:                       # even the first visit is worth less than mu
            return 0.0
        return brentq(lambda f: dF(lam, f) - mu, 1e-9, 1e4)  # dF decreases in f
    lo, hi = 1e-6, max(1 / l for l in lams) - 1e-9
    mu = brentq(lambda mu: sum(f_for(l, mu) for l in lams) - total, lo, hi)
    fs = [f_for(l, mu) for l in lams]
    # When mu lands at 1/lam for a fast page, dF(lam, f) is within ~1e-12 of 1/lam over a range of
    # small f (its copy is almost never fresh at the next visit, so each visit buys 1/lam), and the
    # root finder cannot resolve f there: the sum can miss the budget (total 2 gave 0.314 + 1.764).
    # Every f in that flat range meets the Lagrange condition, so that page takes the remainder.
    flat = [i for i, l in enumerate(lams) if fs[i] > 0 and abs(1 / l - mu) < 1e-9]
    if flat and abs(sum(fs) - total) > 1e-9:
        i = flat[0]
        fs[i] = max(0.0, fs[i] + total - sum(fs))
    return fs, mu


if __name__ == "__main__":
    print("== 1. one page, lam = 1/day, visited daily (I = 1)")
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        print(f"  t = {t:4.2f}: P(fresh) = {math.exp(-t):.3f}, expected age = {t - (1 - math.exp(-t)):.3f} days")
    print(f"  time-averaged freshness {F(1, 1):.4f} (= 1 - 1/e), age {A(1, 1):.4f} days")
    for f in (0.5, 1, 2, 4, 10):
        print(f"  visits/day {f:4}: r = {1 / f:.2f}, freshness {F(1, f):.3f}, age {A(1, f):.3f} days ({A(1, f) * 24:.1f} h)")
    r80 = brentq(lambda r: (1 - math.exp(-r)) / r - 0.8, 1e-6, 5)
    print(f"  freshness 0.8 needs r = {r80:.3f}, i.e. {1 / r80:.2f} visits per change")

    print("== 2. simulation check, 30 runs of 2,000 days each, median [IQR]")
    for lam, I in ((1, 1), (9, 0.2), (1, 0.2)):
        fs, ags = [], []
        for seed in range(30):
            fr, ag = simulate(lam, I, 2000, random.Random(seed))
            fs.append(fr); ags.append(ag)
        qf = statistics.quantiles(fs, n=4, method='inclusive'); qa = statistics.quantiles(ags, n=4, method='inclusive')
        print(f"  lam {lam}, I {I}: freshness {statistics.median(fs):.4f} [{qf[0]:.4f}, {qf[2]:.4f}] vs formula {F(lam, 1 / I):.4f};"
              f" age {statistics.median(ags):.4f} [{qa[0]:.4f}, {qa[2]:.4f}] vs formula {A(lam, 1 / I):.4f}")

    print("== 3. two pages, lam = 9 and 1, 10 visits a day")
    for name, (f1, f2) in (("uniform", (5, 5)), ("proportional", (9, 1))):
        a, b = F(9, f1), F(1, f2)
        print(f"  {name:12s} f = ({f1}, {f2}): F = {a:.3f}, {b:.3f}, mean {(a + b) / 2:.3f};"
              f" dF/df = {dF(9, f1):.4f}, {dF(1, f2):.4f}")
    grid = [x / 100 for x in range(1, 1000)]
    best = max(grid, key=lambda f1: F(9, f1) + F(1, 10 - f1))
    print(f"  best split on a 0.01 grid: f = ({best:.2f}, {10 - best:.2f}), F = {F(9, best):.3f}, {F(1, 10 - best):.3f},"
          f" mean {(F(9, best) + F(1, 10 - best)) / 2:.3f}")
    fopt, mu = optimal_allocation([9, 1], 10)
    print(f"  exact optimum: f = ({fopt[0]:.4f}, {fopt[1]:.4f}), mu = {mu:.4f}, mean {(F(9, fopt[0]) + F(1, fopt[1])) / 2:.4f}")
    for total in (1, 2, 3, 5):
        fo, _ = optimal_allocation([9, 1], total)
        print(f"  total {total}: optimum f = ({fo[0]:.3f}, {fo[1]:.3f}), mean {(F(9, fo[0]) + F(1, fo[1])) / 2:.3f};"
              f" uniform {(F(9, total / 2) + F(1, total / 2)) / 2:.3f}; proportional {(F(9, 0.9 * total) + F(1, 0.1 * total)) / 2:.3f}")

    print("== 4. five pages, lam = 1..5, 5 visits a day")
    lams = [1, 2, 3, 4, 5]
    fo, mu = optimal_allocation(lams, 5)
    print("  optimal f:", ", ".join(f"{x:.2f}" for x in fo), f" mu = {mu:.4f}")
    for name, alloc in (("uniform", [1] * 5), ("proportional", [l / 3 for l in lams]), ("optimal", fo)):
        print(f"  {name:12s} mean freshness {np.mean([F(l, f) for l, f in zip(lams, alloc)]):.3f}")
    # where does the optimal-frequency curve peak? f*(lam) for a fixed mu
    xs = np.linspace(0.05, 5, 991)
    fs = []
    for l in xs:
        fs.append(0.0 if 1 / l <= mu else brentq(lambda f: dF(l, f) - mu, 1e-9, 1e4))
    print(f"  with this mu, f*(lam) peaks at lam = {xs[int(np.argmax(fs))]:.2f} (f = {max(fs):.2f}), and is 0 for lam >= {1 / mu:.2f}")

    print("== 5. marginal value of a visit, dF/df, for lam = 1 and lam = 9")
    for f in (1, 2, 3, 5, 9):
        print(f"  f = {f}: lam=1 {dF(1, f):.4f}   lam=9 {dF(9, f):.4f}")
