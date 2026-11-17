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

    # ------------------------------------------------------------------------------------------
    print('\n== Reference pass (Nov 2026)')
    from scipy.integrate import quad
    from scipy.optimize import minimize
    # numbers restated in the article
    assert round(F(1, 1), 3) == 0.632 and round(A(1, 1), 3) == 0.132 and round(A(1, 1) * 24, 1) == 3.2
    assert round(math.exp(-0.5), 3) == 0.607 and round(math.exp(-1), 3) == 0.368
    assert [round(F(9, 5), 3), round(F(1, 5), 3), round((F(9, 5) + F(1, 5)) / 2, 3)] == [0.464, 0.906, 0.685]
    assert round((F(9, 9) + F(1, 1)) / 2, 3) == 0.632
    assert [round(dF(9, 9), 3), round(dF(1, 1), 3), round(dF(9, 5), 3), round(dF(1, 5), 3)] == [0.029, 0.264, 0.060, 0.018]

    # --- the derivations written out in the article, checked numerically
    for lam, I in ((1, 1), (2, 0.25), (9, 0.2)):
        r = lam * I
        num_F = quad(lambda t: math.exp(-lam * t), 0, I)[0] / I
        num_A = quad(lambda t: t - (1 - math.exp(-lam * t)) / lam, 0, I)[0] / I
        # the three pieces of the age integral: I/2, -1/lam, (1 - e^-r)/(lam^2 I)
        pieces = I / 2 - 1 / lam + (1 - math.exp(-r)) / (lam ** 2 * I)
        assert abs(num_F - F(lam, 1 / I)) < 1e-10 and abs(num_A - A(lam, 1 / I)) < 1e-10 and abs(pieces - A(lam, 1 / I)) < 1e-12
        # expected age at time t: integral of (t - s) lam e^(-lam s) ds
        t = 0.7 * I
        ea = quad(lambda s: (t - s) * lam * math.exp(-lam * s), 0, t)[0]
        assert abs(ea - (t - (1 - math.exp(-lam * t)) / lam)) < 1e-10
    for lam, f in ((1, 1), (9, 5), (3, 0.7)):
        h = 1e-5
        d1 = (F(lam, f + h) - F(lam, f - h)) / (2 * h)
        d2 = (F(lam, f + 1e-3) - 2 * F(lam, f) + F(lam, f - 1e-3)) / 1e-6
        r = lam / f
        assert abs(d1 - dF(lam, f)) < 1e-8
        assert abs(d2 - (-lam * math.exp(-r) / f ** 3)) < 1e-5
    print("  freshness, age, first and second derivative formulas agree with numerical integration and differences")
    # marginal value as f -> 0 tends to 1/lam
    assert abs(dF(4, 1e-3) - 0.25) < 1e-9

    # --- the age-optimal rates for the five-page example (minimize the mean age, sum f = 5)
    def dA(lam, f):                     # dA/df = -1/(2 f^2) + (1 - e^-r)/lam^2 - e^-r/(lam f)
        r = lam / f
        return -1 / (2 * f * f) + (1 - math.exp(-r)) / lam ** 2 - math.exp(-r) / (lam * f)
    for lam, f in ((1, 1), (2, 1), (5, 0.3)):
        assert abs(dA(lam, f) - (A(lam, f + 1e-6) - A(lam, f - 1e-6)) / 2e-6) < 1e-7
        # second derivative (1 - e^-r) / f^3 > 0: age is convex in the visit rate
        d2A = (dA(lam, f + 1e-5) - dA(lam, f - 1e-5)) / 2e-5
        assert abs(d2A - (1 - math.exp(-lam / f)) / f ** 3) < 1e-5 * max(1, d2A) and d2A > 0
    assert dA(3, 1e-3) < -1e5                          # the derivative falls without bound as f -> 0
    def f_age(lam, nu):                 # visit rate at which -dA/df = nu  (A is decreasing and convex in f)
        return brentq(lambda f: -dA(lam, f) - nu, 1e-3, 1e3)
    nu = brentq(lambda nu: sum(f_age(l, nu) for l in lams) - 5, 1e-4, 10)
    fa = [f_age(l, nu) for l in lams]
    print("  age-optimal visits a day for lam = 1..5:", ", ".join(f"{x:.2f}" for x in fa),
          f" (sum {sum(fa):.3f}); mean age {np.mean([A(l, f) for l, f in zip(lams, fa)]) * 24:.2f} h,"
          f" uniform {np.mean([A(l, 1) for l in lams]) * 24:.2f} h")
    assert [round(x, 3) for x in fa] == [0.835, 0.968, 1.034, 1.071, 1.093] and abs(sum(fa) - 5) < 1e-6
    assert round(nu, 3) == 0.381
    assert np.mean([A(l, f) for l, f in zip(lams, fa)]) < np.mean([A(l, 1) for l in lams])
    fo5, mu5 = optimal_allocation(lams, 5)
    assert [round(x, 2) for x in fo5] == [1.15, 1.36, 1.35, 1.14, 0.00] and round(mu5, 4) == 0.2164

    # --- estimating the change rate from detected changes
    # one visit interval of length I detects a change with probability 1 - exp(-lam I)
    def estimates(n, X, I=1.0):
        naive = X / (n * I)
        mle = -math.log(1 - X / n) / I if X < n else float('inf')
        corrected = -math.log((n - X + 0.5) / (n + 0.5)) / I
        return naive, mle, corrected
    na, ml, co = estimates(30, 12)
    print(f"  30 daily visits, 12 with a change: naive {na:.3f}, maximum likelihood {ml:.3f}, with 0.5 added {co:.3f} per day")
    assert (round(na, 3), round(ml, 3), round(co, 3)) == (0.4, 0.511, 0.5)
    print(f"  lam = 2, daily visits: P(change detected) = {1 - math.exp(-2):.4f}")
    assert round(1 - math.exp(-2), 4) == 0.8647
    res = {"naive": [], "mle": [], "corrected": []}
    for seed in range(30):
        rng = random.Random(seed)
        n, X = 1000, 0
        for _ in range(n):
            X += rng.expovariate(2.0) < 1.0           # at least one change during the day
        a, b, c = estimates(n, X)
        res["naive"].append(a); res["mle"].append(b); res["corrected"].append(c)
    for k, v in res.items():
        qs = statistics.quantiles(v, n=4, method='inclusive')
        print(f"    {k:9s} median {statistics.median(v):.3f} [{qs[0]:.3f}, {qs[2]:.3f}]  (true rate 2)")
    assert abs(statistics.median(res["naive"]) - 0.865) < 0.01 and abs(statistics.median(res["mle"]) - 2.0) < 0.06
    assert round(statistics.median(res["mle"]), 3) == 1.970 and round(statistics.median(res["corrected"]), 3) == 1.967

    # --- worked problems
    f1, a1 = F(2, 4), A(2, 4)
    print(f"  lam = 2, visited every 6 h: r = 0.5, freshness {f1:.4f}, age {a1:.5f} days = {a1 * 24:.2f} h = {a1 * 24 * 60:.0f} min")
    assert round(f1, 3) == 0.787 and round(a1 * 24, 2) == 0.44 and round(a1, 4) == 0.0185
    assert round((1 - math.exp(-0.5)) / 0.25, 4) == 1.5739 and round(0.5 - 2 + 1.5739, 4) == 0.0739
    r90 = brentq(lambda r: (1 - math.exp(-r)) / r - 0.9, 1e-6, 5)
    print(f"  freshness 0.9 needs r = {r90:.4f}: {1 / r90:.2f} visits per change; series guess r = 0.2 gives {F(1, 5):.4f}")
    assert round(r90, 3) == 0.215 and round(1 / r90, 2) == 4.66 and round(F(1, 5), 4) == 0.9063
    assert round(F(1, 4.66), 3) == 0.900 and round(24 / (1 / r90), 2) == 5.15
    lam3 = [1, 2, 10]
    f3, mu3 = optimal_allocation(lam3, 3)
    mean = lambda alloc: float(np.mean([F(l, f) for l, f in zip(lam3, alloc)]))
    prop = [3 * l / 13 for l in lam3]
    print(f"  three pages lam = 1, 2, 10, budget 3: optimal f = {[round(x, 3) for x in f3]}, mu = {mu3:.4f}, "
          f"mean freshness {mean(f3):.3f}; uniform {mean([1, 1, 1]):.3f}; proportional {[round(x, 3) for x in prop]} -> {mean(prop):.3f}")
    print(f"    freshness of each under the optimum: {[round(F(l, f), 3) for l, f in zip(lam3, f3)]};"
          f" uniform: {[round(F(l, 1), 3) for l in lam3]}; marginal values at the optimum: {[round(dF(l, f), 4) if f > 0 else None for l, f in zip(lam3, f3)]}")
    assert f3[2] == 0.0 and 1 / 10 < mu3
    assert [round(x, 3) for x in f3] == [1.348, 1.652, 0.0] and round(mu3, 4) == 0.1706
    assert (round(mean(f3), 3), round(mean([1, 1, 1]), 3), round(mean(prop), 3)) == (0.429, 0.388, 0.228)
    assert [round(F(l, f), 3) for l, f in zip(lam3, f3)] == [0.706, 0.580, 0.0]
    assert [round(F(l, 1), 3) for l in lam3] == [0.632, 0.432, 0.100]
    assert round((1 - math.exp(-13 / 3)) / (13 / 3), 3) == 0.228
