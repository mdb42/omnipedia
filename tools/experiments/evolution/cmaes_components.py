"""What each part of CMA-ES contributes: ablations, the step-size path, and the learned axes.

Article: cma-es. Uses the CMAES class of cmaes.py unchanged, with some learning rates
overridden after construction:
  full            the defaults of Hansen (2016, Table 1), positive weights only
  rank-mu only    c_1 = 0 (no rank-one update)
  rank-one only   c_mu = 0 (no rank-mu update)
  no cumulation   c_c = 1, so p_c is just the current step sqrt(mu_eff) <y>_w and the
                  rank-one update forgets the sign of earlier steps
  no CMA          c_1 = c_mu = 0: C stays I, so this is a (mu/mu_W, lambda)-ES with CSA only
Part A. n = 10, the ellipsoid and the sphere of cmaes.py, seeds 0..29, m0 ~ U[-2, 2]^10,
  sigma0 = 1.2, budget 1e5 evaluations (2e5 for lambda = 50), target 1e-8, counted as in
  cmaes.py; at the default lambda = 10 and at lambda = 50 (mu = 25).
Part B. The step-size path. Sphere, n = 10, seed 0, default parameters: per generation
  |p_sigma| / E|N(0, I)| and sigma, over 150 generations. Then the same strategy under random
  selection: f replaced by independent uniform random numbers (np.random.default_rng(100)),
  1,000 generations; reported: the mean and the 5% and 95% quantiles of |p_sigma| / E|N(0,I)|
  over generations 50..1000, and log10 sigma at generations 0, 250, 500, 750, 1000.
  Also the same with sigma0 a thousand times too small (1.2e-3) on the sphere: the first
  generations' path ratios and the generation at which sigma has grown tenfold.
Part C. The learned axes. Ellipsoid, n = 10, seed 0: per generation the square roots of the
  eigenvalues of C (the principal axis lengths, D), sigma, and the best f of the generation,
  until f <= 1e-8. Reported: the ratio D_max / D_min at the end against sqrt(1e6) = 1000.
The traces of parts B and C are returned by trace_* functions for the figure script.

Run: python tools/experiments/evolution/cmaes_components.py     (about 2 minutes)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cmaes import CMAES, TARGET, ellipsoid, sphere  # noqa: E402

SEEDS = range(30)
VARIANTS = ["full", "rank-mu only", "rank-one only", "no cumulation", "no CMA"]


def make(m0, sigma0, lam, variant):
    es = CMAES(m0, sigma0, lam)
    if variant in ("rank-mu only", "no CMA"):
        es.c1 = 0.0
    if variant in ("rank-one only", "no CMA"):
        es.cmu = 0.0
    if variant == "no cumulation":
        es.cc = 1.0
    return es


def evals_to_target(func, seed, lam, variant, budget):
    rng = np.random.default_rng(seed)
    es = make(rng.uniform(-2, 2, 10), 1.2, lam, variant)
    used = 0
    while used < budget:
        X = es.ask(rng)
        f = np.array([func(x) for x in X])
        for k, v in enumerate(f):
            if v <= TARGET:
                return used + k + 1
        used += len(f)
        es.tell(f)
    return None


def q(v):
    lo, med, hi = np.percentile(v, [25, 50, 75])
    return f"{med:.0f} [{lo:.0f}, {hi:.0f}]"


def part_a():
    print("A. Evaluations to f <= 1e-8, n = 10, 30 runs: median [IQR] (runs reaching the target)")
    for lam, budget in ((None, 100_000), (50, 200_000)):
        for fname, func in (("sphere", sphere), ("ellipsoid", ellipsoid)):
            for variant in VARIANTS:
                if fname == "sphere" and variant in ("no cumulation",):
                    continue
                res = [evals_to_target(func, s, lam, variant, budget) for s in SEEDS]
                ok = [r for r in res if r is not None]
                txt = q(ok) if ok else "none"
                print(f"   lambda={lam or 10:<3} {fname:<9} {variant:<14} {txt} ({len(ok)}/30)")


def trace_sphere_path(seed=0, gens=150, sigma0=1.2):
    rng = np.random.default_rng(seed)
    es = CMAES(rng.uniform(-2, 2, 10), sigma0)
    out = {"ratio": [], "sigma": [es.sigma], "f": []}
    for _ in range(gens):
        X = es.ask(rng)
        f = np.array([sphere(x) for x in X])
        es.tell(f)
        out["ratio"].append(np.linalg.norm(es.ps) / es.chiN)
        out["sigma"].append(es.sigma)
        out["f"].append(sphere(es.m))
    return out


def trace_random_selection(seed=0, gens=1000):
    rng = np.random.default_rng(seed)
    frng = np.random.default_rng(100)
    es = CMAES(rng.uniform(-2, 2, 10), 1.2)
    out = {"ratio": [], "sigma": [es.sigma]}
    for _ in range(gens):
        es.ask(rng)
        es.tell(frng.uniform(size=es.lam))
        out["ratio"].append(np.linalg.norm(es.ps) / es.chiN)
        out["sigma"].append(es.sigma)
    return out


def trace_ellipsoid_axes(seed=0, max_gens=2000):
    rng = np.random.default_rng(seed)
    es = CMAES(rng.uniform(-2, 2, 10), 1.2)
    out = {"D": [np.sort(es.D)[::-1].copy()], "sigma": [es.sigma], "fbest": [], "evals": [0]}
    used = 0
    for _ in range(max_gens):
        X = es.ask(rng)
        f = np.array([ellipsoid(x) for x in X])
        used += len(f)
        es.tell(f)
        out["D"].append(np.sort(es.D)[::-1].copy())
        out["sigma"].append(es.sigma)
        out["fbest"].append(float(f.min()))
        out["evals"].append(used)
        if f.min() <= TARGET:
            break
    out["D"] = np.array(out["D"])
    return out


def part_b():
    t = trace_sphere_path()
    r = t["ratio"]
    print("\nB. Sphere, seed 0: |p_sigma| / E|N(0,I)| by generation")
    print("   gens 1-10:", " ".join(f"{v:.2f}" for v in r[:10]))
    print(f"   mean over generations 21..150: {np.mean(r[20:]):.3f}; median {np.median(r[20:]):.3f}")
    print(f"   sigma at 0, 50, 100, 150: " + ", ".join(f"{t['sigma'][g]:.3g}" for g in (0, 50, 100, 150)))
    print(f"   f(m) at 50, 100, 150: " + ", ".join(f"{t['f'][g - 1]:.3g}" for g in (50, 100, 150)))
    rs = trace_random_selection()
    rr = np.array(rs["ratio"][49:])
    print("   random selection, 1000 generations:")
    print(f"   path ratio over gens 50..1000: mean {rr.mean():.3f}, 5% {np.percentile(rr, 5):.3f}, "
          f"95% {np.percentile(rr, 95):.3f}")
    print("   log10 sigma at 0, 250, 500, 750, 1000: " +
          ", ".join(f"{math.log10(rs['sigma'][g]):.2f}" for g in (0, 250, 500, 750, 1000)))
    ts = trace_sphere_path(sigma0=1.2e-3, gens=150)
    tenfold = next(g for g, s in enumerate(ts["sigma"]) if s >= 1.2e-2)
    best = int(np.argmax(ts["sigma"]))
    print(f"   sigma0 = 1.2e-3: path ratio gens 1-10: " + " ".join(f"{v:.2f}" for v in ts["ratio"][:10]))
    print(f"   sigma reaches 10 sigma0 at generation {tenfold}; peak sigma {max(ts['sigma']):.3g} at generation {best}")


def part_c():
    t = trace_ellipsoid_axes()
    D = t["D"]
    print("\nC. Ellipsoid, seed 0: principal axis lengths of C")
    print(f"   reached 1e-8 after {t['evals'][-1]} evaluations ({len(D) - 1} generations)")
    for g in (0, 50, 100, 200, 300, 400, len(D) - 1):
        if g < len(D):
            print(f"   g={g:4d}: D_max/D_min = {D[g, 0] / D[g, -1]:9.1f}, sigma = {t['sigma'][g]:.3g}")


if __name__ == "__main__":
    part_b()
    part_c()
    part_a()
