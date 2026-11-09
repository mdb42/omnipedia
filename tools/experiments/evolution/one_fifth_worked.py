"""Worked numbers and run traces for the (1+1)-ES article.

Article: one-fifth-success-rule. Complements one_plus_one_es.py (same runs, same seeds).

Part A. The large-n model of one mutation on the sphere. A parent at distance R, offspring
  y = x + sigma z. Writing z_1 for the component of z pointing at the optimum,
  |y|^2 = R^2 - 2 sigma R z_1 + sigma^2 |z|^2, and |z|^2 is close to n, so the normalized
  improvement Q = n (R^2 - |y|^2) / (2 R^2) is approximately sigma* z_1 - sigma*^2 / 2 with
  sigma* = sigma n / R. Monte Carlo check (seed 2, 200,000 mutations) of the mean and the
  standard deviation of Q against -sigma*^2/2 and sigma* for n = 10, 100, 1000 at sigma* = 1.224.
Part B. phi* as a function of the success probability: sigma* = 2 Phi^-1(1 - P_s); the loss
  of progress at P_s = 0.2 and at 1/(2e) = 0.184 relative to the optimum, and the range of
  P_s that keeps 90% of the best progress.
Part C. The first 24 generations of seed 0, n = 10, with the per-generation 1/5 rule (the
  run of one_plus_one_es.py part B, rule "per-step"): sigma used, f(offspring), success,
  f(parent) after selection, sigma after the update.
Part D. Traces for the figures (functions used by tools/figures/one-fifth-success-rule.py):
  seed 0, n = 10, 3,000 evaluations, rules fixed 0.01, fixed 1.2, oracle, per-step:
  f(parent), sigma and sigma* = sigma n / R after every evaluation. Checked against
  one_plus_one_es.run_sphere (the final f must agree exactly).
  Ellipsoid, kappa = 1e6, n = 10, seed 0, per-step rule, 1e6 evaluations: |x_i| for the
  flattest (i = 1), a middle (i = 5) and the steepest (i = 10) coordinate, at 400
  log-spaced evaluation counts.

Run: python tools/experiments/evolution/one_fifth_worked.py     (about 1 minute)
"""
import math
import os
import sys

import numpy as np
from scipy.stats import norm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from one_plus_one_es import phi_star, run_sphere  # noqa: E402

S_OPT = 1.224


def part_a():
    print("A. Normalized improvement Q = n (R^2 - |y|^2) / (2 R^2) at sigma* = 1.224 (model: mean -0.749, sd 1.224)")
    rng = np.random.default_rng(2)
    for n in (10, 100, 1000):
        x = np.zeros(n)
        x[0] = 1.0
        sigma = S_OPT / n
        Q = []
        for _ in range(10):
            z = rng.standard_normal((20_000, n))
            y = x + sigma * z
            Q.append(n * (1 - np.sum(y * y, axis=1)) / 2)
        Q = np.concatenate(Q)
        print(f"   n = {n:4d}: mean {Q.mean():.3f}, sd {Q.std():.3f}, P(Q > 0) = {(Q > 0).mean():.3f}")
    print(f"   model: mean {-S_OPT ** 2 / 2:.3f}, sd {S_OPT:.3f}, P = 1 - Phi({S_OPT / 2:.3f}) = {1 - norm.cdf(S_OPT / 2):.3f}")


def part_b():
    grid = np.arange(1e-4, 6, 1e-4)
    phis = np.array([phi_star(s) for s in grid])
    best = phis.max()
    print(f"\nB. phi* against P_s (best phi* = {best:.4f} at sigma* = {grid[phis.argmax()]:.3f})")
    for ps in (0.5, 0.4, 0.3, 0.27, 0.2, 1 / (2 * math.e), 0.161, 0.1, 0.05):
        s = 2 * norm.ppf(1 - ps)
        print(f"   P_s = {ps:.3f}: sigma* = {s:.3f}, phi* = {phi_star(s):.4f} ({100 * phi_star(s) / best:.1f}% of best)")
    ok = grid[phis >= 0.9 * best]
    print(f"   phi* >= 90% of best for sigma* in [{ok.min():.3f}, {ok.max():.3f}], "
          f"P_s in [{1 - norm.cdf(ok.max() / 2):.3f}, {1 - norm.cdf(ok.min() / 2):.3f}]")


def trace_sphere(n, seed, rule, budget):
    """The loop of one_plus_one_es.run_sphere for the rules fixed 1.2, fixed 0.01, oracle and
    per-step, recording f(parent), sigma (after the update) and sigma* = sigma n / R."""
    rng = np.random.default_rng(seed)
    x = rng.uniform(-2, 2, n)
    fx = float(x @ x)
    sigma = 0.01 if rule == "fixed 0.01" else 1.2
    up, down = math.exp(1 / 3), math.exp(-1 / 12)
    F, S, rows = [fx], [sigma], []
    for t in range(1, budget + 1):
        if rule == "oracle":
            sigma = 1.224 * math.sqrt(fx) / n
        s_used = sigma
        y = x + sigma * rng.standard_normal(n)
        fy = float(y @ y)
        ok = fy <= fx
        if ok:
            x, fx = y, fy
        if rule == "per-step":
            sigma *= up if ok else down
        F.append(fx)
        S.append(sigma)
        rows.append((t, s_used, fy, ok, fx, sigma))
    F = np.array(F)
    S = np.array(S)
    return {"f": F, "sigma": S, "star": S * n / np.sqrt(F), "rows": rows}


def part_c():
    t = trace_sphere(10, 0, "per-step", 24)
    print("\nC. Seed 0, n = 10, per-generation rule, first 24 generations")
    print(f"   start: f = {t['f'][0]:.4f}, sigma = 1.2, R = {math.sqrt(t['f'][0]):.4f}, sigma* = {t['star'][0]:.3f}")
    for g, s_used, fy, ok, fx, s_new in t["rows"]:
        print(f"   g={g:2d} sigma={s_used:.4f} f(y)={fy:8.4f} {'success' if ok else 'failure'} "
              f"f(x)={fx:7.4f} sigma'={s_new:.4f} sigma*'={s_new * 10 / math.sqrt(fx):.3f}")
    succ = sum(r[3] for r in t["rows"])
    print(f"   successes: {succ} of 24; sigma after 24: {t['sigma'][-1]:.4f} = 1.2 * exp({succ}/3 - {24 - succ}/12)"
          f" = {1.2 * math.exp(succ / 3 - (24 - succ) / 12):.4f}")


def ellipsoid_trace(seed=0, budget=1_000_000):
    n = 10
    coef = 1e6 ** (np.arange(n) / (n - 1))
    rng = np.random.default_rng(seed)
    x = rng.uniform(-2, 2, n)
    fx = float(coef @ (x * x))
    sigma = 1.2
    up, down = math.exp(1 / 3), math.exp(-1 / 12)
    T, X, S, Fs = [0], [np.abs(x)], [sigma], [fx]
    keep = set(np.unique(np.round(np.logspace(0, math.log10(budget), 400)).astype(int)).tolist())
    for t in range(1, budget + 1):
        y = x + sigma * rng.standard_normal(n)
        fy = float(coef @ (y * y))
        if fy <= fx:
            x, fx = y, fy
            sigma *= up
        else:
            sigma *= down
        if t in keep:
            T.append(t)
            X.append(np.abs(x))
            S.append(sigma)
            Fs.append(fx)
    return {"t": np.array(T), "absx": np.array(X), "sigma": np.array(S), "f": np.array(Fs)}


def part_d():
    print("\nD. Traces, seed 0, n = 10, 3,000 evaluations")
    for rule in ("fixed 0.01", "fixed 1.2", "oracle", "per-step"):
        t = trace_sphere(10, 0, rule, 3000)
        ref = run_sphere(10, 0, rule, 3000)["cp"][3000]
        assert t["f"][-1] == ref, (rule, t["f"][-1], ref)
        line = ", ".join(f"{k}: {math.log10(t['f'][k]):.1f}" for k in (0, 500, 1000, 2000, 3000))
        print(f"   {rule:<10} log10 f at {line}")
        if rule == "per-step":
            st = t["star"][300:]
            print(f"   per-step sigma* over evaluations 300..3000: median {np.median(st):.2f}, "
                  f"5% {np.percentile(st, 5):.2f}, 95% {np.percentile(st, 95):.2f}")
    e = ellipsoid_trace()
    print("   ellipsoid kappa = 1e6, seed 0: log10 |x_1|, |x_5|, |x_10| at")
    for t in (0, 1000, 10_000, 100_000, 1_000_000):
        i = int(np.searchsorted(e["t"], t))
        a = e["absx"][i]
        print(f"     {int(e['t'][i]):>9}: {math.log10(a[0]):6.2f} {math.log10(a[4]):6.2f} {math.log10(a[9]):6.2f}"
              f"   sigma {e['sigma'][i]:.2e}, f {e['f'][i]:.3g}")


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
    part_d()
