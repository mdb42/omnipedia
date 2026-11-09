"""Self-adaptation of mutation step sizes: comma against plus selection, recombination, and CSA.

Article: mu-lambda-selection-and-self-adaptation.

Minimization, n = 10, on the sphere sum x_i^2 and the ellipsoid sum 10^(6 (i-1)/(n-1)) x_i^2
(condition number 1e6, as in cmaes.py). Every run uses np.random.default_rng(seed), seeds
0..29, and starts all parents at the same point m0 ~ U[-2, 2]^n with step size sigma0 = 1.2
(the setup of cmaes.py). Fixed budgets: 20,000 evaluations on the sphere, 100,000 on the
ellipsoid; runs do not stop at the target.

Strategies (sigma-SA = mutative self-adaptation of the step size, Beyer and Schwefel 2002, 4.2):
  (1+1)-sSA, (1,10)-sSA, (1+10)-sSA     one step size, tau = 1 / sqrt(n)
  (15/15,100)-sSA, (15/15+100)-sSA      the same, with intermediate recombination
  (15/15,100)-nSA                       n step sizes, tau' = 1/sqrt(2n), tau = 1/sqrt(2 sqrt n)
  (15/15,100)-CSA                       cumulative step-size adaptation, no self-adaptation
  (5/5,10)-sSA, (5/5,10)-CSA            the same two at the default population size of
                                        Hansen (2016) for n = 10, lambda = 4 + floor(3 ln n)
One generation of a sigma-SA strategy with mu parents and lambda offspring:
  recombinant: with 15/15 (intermediate recombination), the mean of all mu parents' x and
    the arithmetic mean of their sigma (vectors, for nSA), the same for every offspring;
    with mu = 1, the parent itself;
  draws, in this order: lambda normals xi_k (nSA: lambda normals xi_k, then lambda x n normals
    eta_k), then lambda x n normals z_k;
  sSA:  sigma_k = sigma * exp(tau xi_k),                    x_k = x + sigma_k z_k
  nSA:  sigma_k = sigma * exp(tau' xi_k + tau eta_k) (componentwise), x_k = x + sigma_k * z_k
  selection: comma keeps the best mu of the lambda offspring; plus keeps the best mu of the
    mu parents and lambda offspring (parents keep their step sizes). Ties: stable sort, parents
    first in the plus pool.
CSA (Beyer and Schwefel 2002, eq. 32; Hansen 2016, eqs. 31-32 with C = I and equal weights):
  z_k ~ N(0, I), x_k = m + sigma z_k; m <- mean of the best mu x_k; zbar = mean of their z_k;
  p <- (1 - c) p + sqrt(c (2 - c) mu) zbar;  sigma <- sigma exp((c / d) (|p| / E|N(0,I)| - 1)),
  c = (mu + 2) / (n + mu + 5), d = 1 + 2 max(0, sqrt((mu - 1) / (n + 1)) - 1) + c,
  E|N(0,I)| ~ sqrt(n) (1 - 1/(4n) + 1/(21 n^2)).
Calibration (printed first): on the sphere, n = 10, the same strategies with the step size
  held at a fixed normalized value sigma* = sigma n / R (R = distance of the parents' centroid
  to the optimum, recomputed every generation; no self-adaptation, mutation and selection as
  above with a single sigma), started at distance 1, 300 generations, seeds 0..9 (np.random.
  default_rng(1000 + seed)). Printed: the normalized rate n ln(R_0 / R_300) / (300 lambda)
  per evaluation, averaged over the 10 runs, for each sigma* on a grid. The best sigma* on
  the grid is the target a step-size rule should hit.
Reported, as median and interquartile range over the 30 runs:
  evaluations until some offspring has f <= 1e-8 (counted at its position in its generation),
    and how many runs got there;
  log10 of the best f in the parent population at evaluation checkpoints;
  on the sphere, the normalized rate n ln(R(5000) / R(20000)) / 15000 per evaluation, and
    the number of runs that stalled (best f unchanged over the last 5,000 evaluations);
  on the sphere, the normalized step size sigma* = sigma n / R, where sigma is the mean step
    size of the parents (or the CSA sigma) and R the distance to the optimum of the parents'
    centroid, at the same checkpoints; and its median over all generations of a run;
  on the ellipsoid, log10 of the geometric mean step size at the checkpoints, and for nSA the
    ratio sigma_1 / sigma_n of the parents' mean step sizes at the end (the ideal ratio, which
    makes the ellipsoid look like a sphere, is sqrt(1e6) = 1000).

Run: python tools/experiments/evolution/self_adaptation.py      (about 4 minutes)
"""
import math

import numpy as np

N = 10
SEEDS = range(30)
SIGMA0 = 1.2
COEF = {"sphere": np.ones(N), "ellipsoid": 10 ** (6 * np.arange(N) / (N - 1))}
BUDGET = {"sphere": 20_000, "ellipsoid": 100_000}
CHECKS = {"sphere": [0, 500, 1000, 2000, 5000, 10000, 15000, 20000],
          "ellipsoid": [0, 2000, 5000, 10000, 20000, 50000, 100000]}
STRATEGIES = [("(1+1)-sSA", 1, 1, "plus", "s"), ("(1,10)-sSA", 1, 10, "comma", "s"),
              ("(1+10)-sSA", 1, 10, "plus", "s"), ("(15/15,100)-sSA", 15, 100, "comma", "s"),
              ("(15/15+100)-sSA", 15, 100, "plus", "s"), ("(15/15,100)-nSA", 15, 100, "comma", "n"),
              ("(15/15,100)-CSA", 15, 100, "comma", "csa"), ("(5/5,10)-sSA", 5, 10, "comma", "s"),
              ("(5/5,10)-CSA", 5, 10, "comma", "csa")]


def q(vals, fmt="{:.2f}"):
    v = np.asarray(vals, dtype=float)
    if len(v) == 0:
        return "n/a"
    lo, med, hi = np.percentile(v, [25, 50, 75])
    return (fmt + " (" + fmt + " to " + fmt + ")").format(med, lo, hi)


def run(fname, mu, lam, sel, kind, seed, trace=None):
    """trace: an optional list; each generation appends (evaluations, sigma*, best f,
    the parents' mean step-size vector or scalar) to it (used by the figure script)."""
    coef, budget, checks = COEF[fname], BUDGET[fname], CHECKS[fname]
    n = N
    rng = np.random.default_rng(seed)
    m0 = rng.uniform(-2, 2, n)
    X = np.tile(m0, (mu, 1))
    F = np.full(mu, float(coef @ (m0 * m0)))
    if kind == "n":
        S = np.full((mu, n), SIGMA0)
    else:
        S = np.full(mu, SIGMA0)
    tau = 1 / math.sqrt(n)
    tau_g, tau_i = 1 / math.sqrt(2 * n), 1 / math.sqrt(2 * math.sqrt(n))
    c = (mu + 2) / (n + mu + 5)
    d = 1 + 2 * max(0.0, math.sqrt((mu - 1) / (n + 1)) - 1) + c
    chi = math.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
    p = np.zeros(n)
    sigma_csa = SIGMA0
    evals, hit = 0, None
    rec = {0: (F.min(), SIGMA0 * n / np.linalg.norm(m0), SIGMA0)}
    star_all = []
    while evals < budget:
        xr = X.mean(axis=0)
        if kind == "csa":
            Z = rng.standard_normal((lam, n))
            Y = xr + sigma_csa * Z
        else:
            sr = S.mean(axis=0)
            if kind == "s":
                Sk = sr * np.exp(tau * rng.standard_normal(lam))
                Z = rng.standard_normal((lam, n))
                Y = xr + Sk[:, None] * Z
            else:
                g = rng.standard_normal(lam)
                e = rng.standard_normal((lam, n))
                Sk = sr * np.exp(tau_g * g[:, None] + tau_i * e)
                Z = rng.standard_normal((lam, n))
                Y = xr + Sk * Z
        Fy = (Y * Y) @ coef
        if hit is None:
            idx = np.flatnonzero(Fy <= 1e-8)
            if len(idx):
                hit = evals + int(idx[0]) + 1
        evals += lam
        if kind == "csa":
            best = np.argsort(Fy, kind="stable")[:mu]
            X, F = Y[best], Fy[best]
            zbar = Z[best].mean(axis=0)
            p = (1 - c) * p + math.sqrt(c * (2 - c) * mu) * zbar
            sigma_csa *= math.exp((c / d) * (np.linalg.norm(p) / chi - 1))
        elif sel == "comma":
            best = np.argsort(Fy, kind="stable")[:mu]
            X, F, S = Y[best], Fy[best], Sk[best]
        else:
            PX = np.vstack([X, Y])
            PF = np.concatenate([F, Fy])
            PS = np.concatenate([S, Sk])
            best = np.argsort(PF, kind="stable")[:mu]
            X, F, S = PX[best], PF[best], PS[best]
        cen = X.mean(axis=0)
        R = np.linalg.norm(cen)
        if kind == "csa":
            sig = sigma_csa
            sig_g = sigma_csa
        else:
            ms = S.mean(axis=0)
            sig = float(np.mean(ms))
            sig_g = float(np.exp(np.mean(np.log(ms))))
        star = sig * n / R if R > 0 else float("nan")
        star_all.append(star)
        if trace is not None:
            trace.append((evals, star, float(F.min()), S.mean(axis=0).copy() if kind != "csa" else sigma_csa))
        for t in checks:
            if t not in rec and evals >= t:
                rec[t] = (F.min(), star, sig_g)
    out = {"hit": hit, "rec": rec, "star_med": float(np.nanmedian(star_all))}
    if kind == "n":
        ms = S.mean(axis=0)
        out["ratio"] = ms[0] / ms[-1]
    return out


def calibrate(mu, lam, sel, star, seed):
    n = N
    rng = np.random.default_rng(1000 + seed)
    x0 = np.ones(n) / math.sqrt(n)
    X = np.tile(x0, (mu, 1))
    F = np.full(mu, 1.0)
    log_shrink = 0.0
    for g in range(300):
        xr = X.mean(axis=0)
        s = star * np.linalg.norm(xr) / n
        Y = xr + s * rng.standard_normal((lam, n))
        Fy = (Y * Y).sum(axis=1)
        if sel == "comma":
            best = np.argsort(Fy, kind="stable")[:mu]
            X, F = Y[best], Fy[best]
        else:
            PX, PF = np.vstack([X, Y]), np.concatenate([F, Fy])
            best = np.argsort(PF, kind="stable")[:mu]
            X, F = PX[best], PF[best]
        # The sphere with sigma proportional to R is scale-invariant: rescale the population
        # to centroid distance 1 each generation and accumulate the log of the shrink factor.
        r = np.linalg.norm(X.mean(axis=0))
        log_shrink += math.log(r)
        X, F = X / r, F / (r * r)
    return -n * log_shrink / (300 * lam)


def lg(v):
    return math.log10(max(v, 1e-300))


def main():
    grid = [0.5, 1, 1.5, 2, 3, 4, 6, 8, 10, 12, 15, 20]
    print(f"Calibration: sphere, n = {N}, fixed sigma*, normalized rate per evaluation (10 runs)")
    print("  sigma*:       " + " ".join(f"{g:>6}" for g in grid))
    for name, mu, lam, sel in [("(1+1)", 1, 1, "plus"), ("(1,10)", 1, 10, "comma"),
                               ("(1+10)", 1, 10, "plus"), ("(5/5,10)", 5, 10, "comma"),
                               ("(15/15,100)", 15, 100, "comma"), ("(15/15+100)", 15, 100, "plus")]:
        rates = [np.mean([calibrate(mu, lam, sel, g, s) for s in range(10)]) for g in grid]
        print(f"  {name:12s} " + " ".join(f"{r:6.3f}" for r in rates))
    for fname in ("sphere", "ellipsoid"):
        print(f"\n{fname}, n = {N}, budget {BUDGET[fname]} evaluations, 30 runs")
        checks = CHECKS[fname]
        for name, mu, lam, sel, kind in STRATEGIES:
            runs = [run(fname, mu, lam, sel, kind, s) for s in SEEDS]
            hits = [r["hit"] for r in runs if r["hit"] is not None]
            print(f"  {name}")
            print(f"    evals to f <= 1e-8: {q(hits, '{:.0f}')}, reached {len(hits)}/30")
            fl = ", ".join(f"{t}: {np.median([lg(r['rec'][t][0]) for r in runs]):.1f}" for t in checks)
            print(f"    median log10 f at  {fl}")
            print(f"    log10 f at end: {q([lg(r['rec'][checks[-1]][0]) for r in runs], '{:.1f}')}")
            if fname == "sphere":
                rate = [N * 0.5 * (lg(r['rec'][5000][0]) - lg(r['rec'][20000][0])) * math.log(10) / 15000 for r in runs]
                stalled = sum(r['rec'][15000][0] == r['rec'][20000][0] for r in runs)
                print(f"    normalized rate 5000-20000: {q(rate, '{:.3f}')}; stalled runs: {stalled}/30")
                sl = ", ".join(f"{t}: {np.median([r['rec'][t][1] for r in runs]):.2f}" for t in checks)
                print(f"    median sigma* at   {sl}")
                print(f"    per-run median sigma*: {q([r['star_med'] for r in runs])}")
            else:
                sl = ", ".join(f"{t}: {np.median([lg(r['rec'][t][2]) for r in runs]):.1f}" for t in checks)
                print(f"    median log10 sigma at {sl}")
                if kind == "n":
                    print(f"    sigma_1 / sigma_n at end: {q([r['ratio'] for r in runs], '{:.0f}')}")


if __name__ == "__main__":
    main()
