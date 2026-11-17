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


def reference_pass():
    """Numbers added to the article by the reference pass: the derivative of phi*, the step-size
    arithmetic of the labelled examples, and the constants of the convergence section."""
    print('\n== Reference pass (Nov 2026)')
    # E[z 1(z > a)] = phi(a): numerical integral against the closed form
    for a in (0.0, 0.612, 1.0, 2.0):
        z = np.linspace(a, 12, 1_200_001)
        y = z * norm.pdf(z)
        integral = float(np.sum((y[1:] + y[:-1]) / 2) * (z[1] - z[0]))
        assert abs(integral - norm.pdf(a)) < 1e-9, (a, integral)
    # d phi*/d sigma* = phi(a) - 2 a (1 - Phi(a)), a = sigma*/2: against a central difference
    def dphi(s):
        return norm.pdf(s / 2) - s * (1 - norm.cdf(s / 2))
    for s in (0.3, 1.0, 1.224, 2.0, 5.0):
        h = 1e-5
        assert abs((phi_star(s + h) - phi_star(s - h)) / (2 * h) - dphi(s)) < 1e-7, s
    # the root, by bisection, and the number of sign changes on a grid
    lo, hi = 0.5, 2.0
    assert dphi(lo) > 0 > dphi(hi)
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if dphi(mid) > 0 else (lo, mid)
    root = (lo + hi) / 2
    grid = np.arange(1, 10_001) / 1000
    d = norm.pdf(grid / 2) - grid * (1 - norm.cdf(grid / 2))
    changes = np.nonzero(np.sign(d[1:]) != np.sign(d[:-1]))[0]
    print(f"   d phi*/d sigma* = 0 at sigma* = {root:.4f} (a = {root / 2:.4f}); phi* there {phi_star(root):.4f}, "
          f"P_s {1 - norm.cdf(root / 2):.4f}; sign changes on 0.001..10: {len(changes)}")
    assert round(root, 3) == 1.224 and round(root / 2, 3) == 0.612
    assert len(changes) == 1 and d[0] > 0 and d[-1] < 0
    assert grid[changes[0]] <= root <= grid[changes[0] + 1]
    assert round(phi_star(root), 3) == 0.202 and round(1 - norm.cdf(root / 2), 2) == 0.27
    # uniqueness proof: M(a) = (1 - Phi(a)) / phi(a); the steps of the article's argument, numerically
    def M(a):
        return norm.sf(a) / norm.pdf(a)
    def u(a):
        return norm.sf(a) - a * norm.pdf(a) / (1 + a * a)
    aa = np.arange(0, 20.0005, 0.001)
    h = 1e-5
    inner = aa[1:-1]
    # M' = a M - 1 and (a M)' = (1 + a^2) M - a, against central differences (a up to 8, where M is well resolved)
    sel = inner[inner <= 8]
    assert np.max(np.abs((M(sel + h) - M(sel - h)) / (2 * h) - (sel * M(sel) - 1))) < 1e-6
    assert np.max(np.abs(((sel + h) * M(sel + h) - (sel - h) * M(sel - h)) / (2 * h) - ((1 + sel ** 2) * M(sel) - sel))) < 1e-6
    # u' = -2 phi / (1 + a^2)^2 against central differences; u > 0 and decreasing on the grid; u(20) is tiny
    assert np.max(np.abs((u(sel + h) - u(sel - h)) / (2 * h) + 2 * norm.pdf(sel) / (1 + sel ** 2) ** 2)) < 1e-6
    assert np.all(u(aa) > 0) and np.all(np.diff(u(aa)) < 0) and u(20.0) < 1e-80
    # a M(a) increases strictly from 0, passes 1/2 once, and is 0.656 at a = 1
    am = aa * M(aa)
    cross = np.nonzero((am[:-1] < 0.5) & (am[1:] >= 0.5))[0]
    print(f"   a M(a): 0 at a = 0, {1 * M(1.0):.3f} at a = 1, {am[-1]:.4f} at a = 20; strictly increasing: "
          f"{bool(np.all(np.diff(am) > 0))}; passes 1/2 between a = {aa[cross[0]]:.3f} and {aa[cross[0] + 1]:.3f}")
    assert am[0] == 0 and np.all(np.diff(am) > 0) and len(cross) == 1 and f"{M(1.0):.3f}" == "0.656"
    assert aa[cross[0]] <= root / 2 <= aa[cross[0] + 1]
    # the derivative of phi* equals phi(a) (1 - 2 a M(a))
    for s in (0.3, 1.224, 2.0, 5.0):
        assert abs(dphi(s) - norm.pdf(s / 2) * (1 - s * M(s / 2))) < 1e-12
    # R shrinks by (1 - phi*/n)^n over n generations, close to exp(-phi*)
    best = phi_star(root)
    v30, v100, lim = (1 - best / 30) ** 30, (1 - best / 100) ** 100, math.exp(-best)
    print(f"   (1 - phi*/n)^n: n = 30 {v30:.4f}, n = 100 {v100:.4f}; exp(-phi*) = {lim:.4f}")
    assert f"{v30:.3f}" == "0.816" and f"{v100:.3f}" == "0.817" and f"{lim:.3f}" == "0.817"
    # example: sigma = 0.01 at the start (R about 4) and at the stall (f = 10^-3.8), n = 10
    R = math.sqrt(10 ** -3.8)
    print(f"   sigma n / R: start {0.01 * 10 / 4:.3f}; at f = 10^-3.8, R = {R:.4f}, sigma n / R = {0.01 * 10 / R:.2f}")
    assert round(R, 3) == 0.013 and round(0.01 * 10 / R) == 8
    # example: 2 successes and 22 failures from sigma = 1.2, against the run's own trace
    s24 = 1.2 * math.exp(2 / 3 - 22 / 12)
    t = trace_sphere(10, 0, "per-step", 24)
    assert sum(r[3] for r in t["rows"]) == 2 and abs(t["sigma"][-1] - s24) < 1e-12 and f"{s24:.4f}" == "0.3737"
    # mean change of ln sigma per generation is alpha (p - p_target) / (1 - p_target): simulate the
    # update on random success sequences (the rule of trace_sphere: e^(1/3) on success, e^(-1/12) on failure)
    rng = np.random.default_rng(3)
    up, down = math.exp(1 / 3), math.exp(-1 / 12)
    for p in (0.1, 0.2, 0.27):
        ok = rng.random(400_000) < p
        mean = float(np.mean(np.log(np.where(ok, up, down))))
        want = (1 / 3) * (p - 0.2) / (1 - 0.2)
        print(f"   success rate {p}: mean change of ln sigma {mean:+.4f} (formula {want:+.4f})")
        assert abs(mean - want) < 1e-3
    # decimal places of f per 100 n evaluations at normalized rate c (printed for the article; plain arithmetic)
    k = 200 / math.log(10)
    print(f"   200 / ln 10 = {k:.2f}; with c = 0.161: {k * 0.161:.1f} decimal places per 100 n evaluations")
    print("   all reference-pass checks passed")


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
    part_d()
    reference_pass()
