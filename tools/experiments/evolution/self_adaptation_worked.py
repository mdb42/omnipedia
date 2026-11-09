"""Worked numbers for the self-adaptation article: one generation, the restoring drift, noise.

Article: mu-lambda-selection-and-self-adaptation. Complements self_adaptation.py.

Part A. The log-normal operator with tau = 1/sqrt(10): quantiles and mean of exp(tau xi).
Part B. One generation of the (1,10)-sSA run of self_adaptation.py, seed 0 (sphere, n = 10):
  the parent, then for each offspring xi_k, sigma_k = sigma exp(tau xi_k), f_k and its rank,
  drawn in the order of self_adaptation.run (lambda normals xi, then lambda x n normals z).
Part C. The drift of the normalized step size. For a parent at distance R = 1 from the optimum
  of the sphere (n = 10) with step size sigma = sigma*/n, run one generation and record the
  change of ln sigma* = ln(sigma n / R) from parent to selected individual, and the xi of the
  selected offspring (0 if a plus strategy keeps its parent). 20,000 generations per sigma*
  (np.random.default_rng(500)); strategies (1,10), (1+10) and (1+1), tau = 1/sqrt(10).
  Printed: E[change of ln sigma*] and E[xi of the selected] by sigma*, and the zero crossing
  of the drift (linear interpolation on the grid), the sigma* the strategy is pulled toward.
Part D. Noise. Sphere, n = 10, observed value f(x) exp(eps N(0, 1)) with eps = 0.25, 0.5, 1
  (np.random.default_rng(10000 + seed) for the noise): log-normal noise, whose relative size
  does not shrink near the optimum. (1,10)-sSA against (1+10)-sSA, as in
  self_adaptation.py except that every evaluation is noisy and a plus parent keeps the noisy
  value it was selected with (it is not re-evaluated). 30 runs (seeds 0..29), 20,000
  evaluations. Printed: median [IQR] of log10 of the true f of the parent at 2,000,
  5,000 and 20,000 evaluations, the generation of the last replacement of the plus
  parent, and the ratio of its stored noisy value to its true value at the end.

Run: python tools/experiments/evolution/self_adaptation_worked.py   (about 2 minutes)
"""
import math

import numpy as np

N = 10
TAU = 1 / math.sqrt(N)


def part_a():
    print(f"A. tau = {TAU:.4f}: factor exp(tau xi)")
    for p in (0.05, 0.25, 0.5, 0.75, 0.95):
        from scipy.stats import norm
        print(f"   {int(p * 100)}% quantile: {math.exp(TAU * norm.ppf(p)):.3f}")
    print(f"   mean exp(tau^2 / 2) = {math.exp(TAU ** 2 / 2):.4f}; P(factor > 1.5) = P(factor < 1/1.5) = "
          f"{1 - norm.cdf(math.log(1.5) / TAU):.4f}")


def part_b():
    rng = np.random.default_rng(0)
    m0 = rng.uniform(-2, 2, N)
    sigma = 1.2
    R = np.linalg.norm(m0)
    xi = rng.standard_normal(10)
    Sk = sigma * np.exp(TAU * xi)
    Z = rng.standard_normal((10, N))
    Y = m0 + Sk[:, None] * Z
    F = (Y * Y).sum(axis=1)
    order = np.argsort(F, kind="stable")
    print(f"\nB. (1,10)-sSA, seed 0, generation 1: f(parent) = {m0 @ m0:.4f}, R = {R:.4f}, sigma = 1.2, "
          f"sigma* = {sigma * N / R:.3f}")
    for k in range(10):
        print(f"   k={k + 1:2d} xi={xi[k]:+.3f} sigma_k={Sk[k]:.4f} sigma*_k={Sk[k] * N / R:.3f} f={F[k]:8.4f} "
              f"rank {int(np.where(order == k)[0][0]) + 1}")
    b = order[0]
    Rn = math.sqrt(F[b])
    print(f"   selected k={b + 1}: sigma = {Sk[b]:.4f}, new R = {Rn:.4f}, new sigma* = {Sk[b] * N / Rn:.3f}")
    print(f"   mean xi of all 10: {xi.mean():+.3f}; mean sigma*_k of the 3 best: {np.mean(Sk[order[:3]]) * N / R:.3f}, "
          f"of the 3 worst: {np.mean(Sk[order[-3:]]) * N / R:.3f}")


def drift(lam, plus, star, rng, trials=20_000):
    x = np.zeros(N)
    x[0] = 1.0
    sigma = star / N
    xi = rng.standard_normal((trials, lam))
    Z = rng.standard_normal((trials, lam, N))
    Sk = sigma * np.exp(TAU * xi)
    Y = x + Sk[:, :, None] * Z
    F = (Y * Y).sum(axis=2)
    b = F.argmin(axis=1)
    fb = F[np.arange(trials), b]
    sb = Sk[np.arange(trials), b]
    xb = xi[np.arange(trials), b]
    if plus:
        keep = fb > 1.0
        fb = np.where(keep, 1.0, fb)
        sb = np.where(keep, sigma, sb)
        xb = np.where(keep, 0.0, xb)
    d = np.log(sb * N / np.sqrt(fb)) - math.log(star)
    return d.mean(), xb.mean()


GRID = [0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8]


def drift_table():
    rng = np.random.default_rng(500)
    res = {}
    for name, lam, plus in (("(1,10)", 10, False), ("(1+10)", 10, True), ("(1+1)", 1, True)):
        res[name] = [drift(lam, plus, s, rng) for s in GRID]
    return res


def crossing(vals):
    for i in range(len(GRID) - 1):
        a, b = vals[i], vals[i + 1]
        if a > 0 >= b:
            return GRID[i] + (GRID[i + 1] - GRID[i]) * a / (a - b)
    return None


def part_c():
    res = drift_table()
    print("\nC. Drift of ln sigma* per generation from a parent at R = 1 (20,000 generations per point)")
    print("   sigma*:      " + " ".join(f"{g:>7}" for g in GRID))
    for name, rows in res.items():
        print(f"   {name:7s} E[d ln sigma*] " + " ".join(f"{d:+7.3f}" for d, _ in rows))
        print(f"   {name:7s} E[xi selected] " + " ".join(f"{x:+7.3f}" for _, x in rows))
        c = crossing([d for d, _ in rows])
        print(f"   {name:7s} zero crossing: {c if c is None else round(c, 2)}")


def noisy_run(seed, plus, noise, budget=20_000):
    rng = np.random.default_rng(seed)
    nrng = np.random.default_rng(10_000 + seed)
    x = rng.uniform(-2, 2, N)
    fx_true = float(x @ x)
    fx_obs = fx_true * math.exp(noise * nrng.standard_normal())
    sigma = 1.2
    evals, gen, last_rep = 0, 0, 0
    rec = {}
    while evals < budget:
        gen += 1
        Sk = sigma * np.exp(TAU * rng.standard_normal(10))
        Z = rng.standard_normal((10, N))
        Y = x + Sk[:, None] * Z
        ft = (Y * Y).sum(axis=1)
        fo = ft * np.exp(noise * nrng.standard_normal(10))
        evals += 10
        b = int(np.argmin(fo))
        if not (plus and fo[b] > fx_obs):
            x, fx_true, fx_obs, sigma = Y[b], float(ft[b]), float(fo[b]), float(Sk[b])
            last_rep = gen
        for t in (2000, 5000, 20000):
            if t not in rec and evals >= t:
                rec[t] = fx_true
    return rec, gen, last_rep, fx_obs / fx_true


def part_d():
    print("\nD. Noisy sphere, observed f exp(eps N(0,1)), n = 10, 30 runs, 20,000 evaluations (2,000 generations)")
    for eps in (0.25, 0.5, 1.0):
        for name, plus in (("(1,10)-sSA", False), ("(1+10)-sSA", True)):
            runs = [noisy_run(s, plus, eps) for s in range(30)]
            line = []
            for t in (2000, 5000, 20000):
                v = [math.log10(r[0][t]) for r in runs]
                lo, med, hi = np.percentile(v, [25, 50, 75])
                line.append(f"{t}: {med:.1f} [{lo:.1f}, {hi:.1f}]")
            lr = [r[2] for r in runs]
            ratio = [r[3] for r in runs]
            print(f"   eps={eps} {name}: log10 true f at " + "; ".join(line))
            print(f"      last replacement: median generation {np.median(lr):.0f}; stored/true value of the final parent: "
                  f"median {np.median(ratio):.3f}")


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
    part_d()
