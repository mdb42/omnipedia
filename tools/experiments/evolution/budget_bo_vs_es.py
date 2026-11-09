"""Small evaluation budgets: Bayesian optimization against a (1+1)-ES and random search.

Article: evolved-designs-in-engineering.

Test functions on x in [-5, 5]^5 (n = 5), both with minimum 0 at x = s,
s = (1.3, -0.7, 2.1, -1.9, 0.4), and z = x - s:
    ellipsoid : sum_i 10^(2 (i-1)/(n-1)) z_i^2          (smooth, unimodal, ill-conditioned)
    rastrigin : 10 n + sum_i (z_i^2 - 10 cos(2 pi z_i))  (many regularly spaced local minima)

Methods (each run has its own numpy.random.default_rng(seed), seeds 0..29; budget 200
evaluations; we report the best value found after 25, 50, 100 and 200 evaluations):
    random : points uniform in [-5, 5]^5.
    es     : (1+1)-ES. Start x uniform in the box, step size sigma = 3. Each step: y = x +
             sigma * N(0, I), clipped to the box; if f(y) <= f(x), x = y and sigma *= exp(1/3),
             else sigma *= exp(-1/12). (The two factors balance at a success rate of 1/5.)
    bo     : Gaussian-process Bayesian optimization. Inputs scaled to [0, 1]^5; first 5
             points uniform at random. Then, each step: standardize the observed values;
             fit a GP with an isotropic Matern-5/2 kernel, unit signal variance and noise
             variance 1e-6, choosing the length scale from {0.05, 0.1, 0.2, 0.3, 0.5, 0.75,
             1.0, 1.5} by maximum log marginal likelihood; maximize expected improvement over
             2,000 points uniform in the cube plus 500 points drawn from N(best, 0.05^2 I)
             clipped to the cube (best = the best point observed so far); evaluate the
             maximizer.
Also reported: the median wall-clock time of one BO proposal with 199 points observed,
against one ES step, on the machine that ran the script.
Usage: python budget_bo_vs_es.py
"""
import math
import time

import numpy as np

N = 5
LO, HI = -5.0, 5.0
SHIFT = np.array([1.3, -0.7, 2.1, -1.9, 0.4])
BUDGET = 200
CHECK = (25, 50, 100, 200)
LENGTHS = (0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5)
W = 10.0 ** (2 * np.arange(N) / (N - 1))


def ellipsoid(x):
    z = x - SHIFT
    return float(np.sum(W * z * z))


def rastrigin(x):
    z = x - SHIFT
    return float(10 * N + np.sum(z * z - 10 * np.cos(2 * np.pi * z)))


def trace_best(vals):
    b = np.minimum.accumulate(np.array(vals))
    return [b[c - 1] for c in CHECK]


def run_random(f, rng):
    return trace_best([f(rng.uniform(LO, HI, N)) for _ in range(BUDGET)])


def run_es(f, rng, timing=None):
    x = rng.uniform(LO, HI, N)
    fx = f(x)
    vals = [fx]
    sigma = 3.0
    while len(vals) < BUDGET:
        t0 = time.perf_counter()
        y = np.clip(x + sigma * rng.standard_normal(N), LO, HI)
        if timing is not None:
            timing.append(time.perf_counter() - t0)
        fy = f(y)
        vals.append(fy)
        if fy <= fx:
            x, fx = y, fy
            sigma *= math.exp(1 / 3)
        else:
            sigma *= math.exp(-1 / 12)
    return trace_best(vals)


def matern52(d, ell):
    r = math.sqrt(5) * d / ell
    return (1 + r + r * r / 3) * np.exp(-r)


def pdist(A, B):
    return np.sqrt(np.maximum(((A[:, None, :] - B[None, :, :]) ** 2).sum(-1), 0.0))


def gp_fit(X, y):
    """Return (ell, L, alpha) maximizing the log marginal likelihood over LENGTHS."""
    D = pdist(X, X)
    best = None
    for ell in LENGTHS:
        K = matern52(D, ell) + 1e-6 * np.eye(len(X))
        try:
            L = np.linalg.cholesky(K)
        except np.linalg.LinAlgError:
            continue
        alpha = np.linalg.solve(L.T, np.linalg.solve(L, y))
        lml = -0.5 * y @ alpha - np.log(np.diag(L)).sum()
        if best is None or lml > best[0]:
            best = (lml, ell, L, alpha)
    return best[1], best[2], best[3]


def norm_cdf(z):
    """Standard normal CDF via the erf approximation of Abramowitz and Stegun 7.1.26
    (absolute error below 1.5e-7)."""
    x = np.abs(z) / math.sqrt(2)
    t = 1 / (1 + 0.3275911 * x)
    poly = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027
                                                                       + t * 1.061405429))))
    erf = 1 - poly * np.exp(-x * x)
    return 0.5 * (1 + np.sign(z) * erf)


def expected_improvement(C, X, ell, L, alpha, ybest):
    Ks = matern52(pdist(C, X), ell)
    mu = Ks @ alpha
    v = np.linalg.solve(L, Ks.T)
    var = np.maximum(1.0 - (v * v).sum(0), 1e-12)
    sd = np.sqrt(var)
    z = (ybest - mu) / sd
    pdf = np.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)
    return (ybest - mu) * norm_cdf(z) + sd * pdf


def run_bo(f, rng, timing=None):
    U = list(rng.uniform(0, 1, (N, N)))
    vals = [f(LO + (HI - LO) * u) for u in U]
    while len(vals) < BUDGET:
        t0 = time.perf_counter()
        X = np.array(U)
        y = np.array(vals)
        ys = (y - y.mean()) / (y.std() if y.std() > 0 else 1.0)
        ell, L, alpha = gp_fit(X, ys)
        xb = X[int(np.argmin(ys))]
        C = np.vstack([rng.uniform(0, 1, (2000, N)),
                       np.clip(xb + 0.05 * rng.standard_normal((500, N)), 0, 1)])
        ei = expected_improvement(C, X, ell, L, alpha, ys.min())
        u = C[int(np.argmax(ei))]
        if timing is not None and len(vals) == BUDGET - 1:
            timing.append(time.perf_counter() - t0)
        U.append(u)
        vals.append(f(LO + (HI - LO) * u))
    return trace_best(vals)


def main():
    seeds = range(30)
    bo_time, es_time = [], []
    for fname, f in (("ellipsoid", ellipsoid), ("rastrigin", rastrigin)):
        print(f"\n{fname}: best value found, median [Q1, Q3] over 30 runs")
        print("%-8s" % "method" + "".join("%26s" % f"after {c}" for c in CHECK))
        res = {}
        for mname, runner in (("random", run_random), ("es", run_es), ("bo", run_bo)):
            rows = []
            for s in seeds:
                rng = np.random.default_rng(s)
                if mname == "bo":
                    rows.append(runner(f, rng, bo_time))
                elif mname == "es":
                    rows.append(runner(f, rng, es_time))
                else:
                    rows.append(runner(f, rng))
            R = np.array(rows)
            res[mname] = R
            cells = ["%.3g [%.3g, %.3g]" % (np.median(R[:, j]), np.percentile(R[:, j], 25),
                                            np.percentile(R[:, j], 75))
                     for j in range(len(CHECK))]
            print("%-8s" % mname + "".join("%26s" % c for c in cells))
        for j, c in enumerate(CHECK):
            share = np.mean(res["bo"][:, j][:, None] < res["es"][:, j][None, :])
            print("  after %3d: share of the 900 (BO run, ES run) pairs in which BO is better:"
                  " %.2f" % (c, share))
    print("\nmedian time per proposal: BO with 199 points %.3f s; ES step %.1e s" %
          (np.median(bo_time), np.median(es_time)))


if __name__ == "__main__":
    main()
