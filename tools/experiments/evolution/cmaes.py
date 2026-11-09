"""A minimal CMA-ES in numpy, following Hansen's tutorial (arXiv:1604.00772, Appendix A).

Article: cma-es.

The algorithm is the (mu/mu_W, lambda)-CMA-ES of Figure 6 of the tutorial with the default
parameters of its Table 1, except that it uses only the mu = floor(lambda/2) positive
recombination weights (no negative "active" weights), as Hansen's purecma does by default:
  lambda = 4 + floor(3 ln n),  mu = floor(lambda / 2),
  w'_i = ln((lambda + 1) / 2) - ln i for i = 1..mu, normalized to sum to 1,
  mu_eff = 1 / sum w_i^2,  c_m = 1,
  c_sigma = (mu_eff + 2) / (n + mu_eff + 5),
  d_sigma = 1 + 2 max(0, sqrt((mu_eff - 1) / (n + 1)) - 1) + c_sigma,
  c_c = (4 + mu_eff / n) / (n + 4 + 2 mu_eff / n),
  c_1 = 2 / ((n + 1.3)^2 + mu_eff),
  c_mu = min(1 - c_1, 2 (1/4 + mu_eff + 1/mu_eff - 2) / ((n + 2)^2 + mu_eff)).
One generation (g counts completed generations, starting at 1 in the first):
  z_k ~ N(0, I), y_k = B D z_k, x_k = m + sigma y_k               (k = 1..lambda)
  sort by f; <y>_w = sum_{i<=mu} w_i y_{i:lambda};  m <- m + sigma <y>_w
  p_sigma <- (1 - c_sigma) p_sigma + sqrt(c_sigma (2 - c_sigma) mu_eff) C^(-1/2) <y>_w
  sigma <- sigma exp((c_sigma / d_sigma) (|p_sigma| / E|N(0,I)| - 1))
  h_sigma = 1 if |p_sigma| / sqrt(1 - (1 - c_sigma)^(2 g)) < (1.4 + 2/(n+1)) E|N(0,I)|, else 0
  p_c <- (1 - c_c) p_c + h_sigma sqrt(c_c (2 - c_c) mu_eff) <y>_w
  C <- (1 + c_1 delta(h_sigma) - c_1 - c_mu) C + c_1 p_c p_c^T + c_mu sum_i w_i y_i y_i^T,
       delta(h) = (1 - h) c_c (2 - c_c)
with E|N(0,I)| ~ sqrt(n) (1 - 1/(4n) + 1/(21 n^2)). C^(-1/2) uses the eigendecomposition of C
from before the update; C is re-decomposed every generation. All randomness comes from one
numpy Generator per run (np.random.default_rng(seed)), drawn in a fixed order: the initial
mean first (if random), then lambda x n standard normals per generation.

Experiments (seeds 0..29 throughout):
 A. Evaluations to reach f <= 1e-8 on three n = 10 functions, from m0 ~ U[-2, 2]^n and
    sigma0 = 0.3 * 4 = 1.2 (the tutorial's suggestion of 0.3 (b - a) for a search interval
    [a, b]); budget 1e5 evaluations; an evaluation is counted at its position within the
    generation in which the target is first met.
      sphere     sum x_i^2
      ellipsoid  sum 10^(6 (i-1)/(n-1)) x_i^2    (condition number 1e6)
      rotated ellipsoid  ellipsoid(R x) with one fixed random rotation R (seed 12345)
      Rosenbrock sum_{i<n} 100 (x_i^2 - x_{i+1})^2 + (1 - x_i)^2
    Also printed: for the ellipsoid, the condition number of C^(1/2) H C^(1/2) at the end of
    each run, where H = diag(2 * 10^(6 (i-1)/(n-1))) is the Hessian; it is 1 when C is a
    multiple of H^(-1).
 B. Rosenbrock with n = 2 in [-2.048, 2.048]^2 (the CSC 742 assignment's "weighted sphere"),
    at the assignment GA's budget of 1,000 evaluations: m0 ~ U[-2.048, 2.048]^2,
    sigma0 = 0.3 * 4.096; lambda = 6, so 166 generations = 996 evaluations. No bound handling:
    the run is unconstrained, and the script reports how many best points lie outside the box.
 C. Rastrigin, n = 10, 10 n + sum (x_i^2 - 10 cos(2 pi x_i)), m0 ~ U[-5.12, 5.12]^n,
    sigma0 = 5.12, budget 1e5 evaluations, target 1e-8: one default-lambda run (stopped when
    a restart criterion fires) versus IPOP
    (Auger and Hansen 2005: restart from a new uniform m0 with lambda doubled whenever a
    stopping criterion fires). Restart criteria used here, a subset of theirs: the range of the
    best values over the last 10 + ceil(30 n / lambda) generations is zero, or that range
    together with the current generation's values is below 1e-12; sigma * max(sqrt(diag C)) < 1e-12 * sigma0;
    condition number of C > 1e14; adding 0.1 standard deviations along a principal axis
    (cycled) or 0.2 in any coordinate leaves m unchanged.

Run:  python tools/experiments/evolution/cmaes.py              (about a minute)
      python tools/experiments/evolution/cmaes.py --reference  (also runs pycma, if installed:
      cma.purecma, which uses the same positive weights with slightly different sigma damping
      and c_mu without the 1/4 term,
      and cma.CMAEvolutionStrategy with its defaults, which include negative weights)
"""
import math
import random
import sys

import numpy as np

TARGET = 1e-8
SEEDS = range(30)


class CMAES:
    def __init__(self, m0, sigma0, lam=None):
        n = len(m0)
        self.n = n
        self.lam = lam or 4 + int(math.floor(3 * math.log(n)))
        self.mu = self.lam // 2
        w = math.log((self.lam + 1) / 2) - np.log(np.arange(1, self.mu + 1))
        self.w = w / w.sum()
        self.mueff = 1.0 / np.sum(self.w ** 2)
        me = self.mueff
        self.cs = (me + 2) / (n + me + 5)
        self.ds = 1 + 2 * max(0.0, math.sqrt((me - 1) / (n + 1)) - 1) + self.cs
        self.cc = (4 + me / n) / (n + 4 + 2 * me / n)
        self.c1 = 2 / ((n + 1.3) ** 2 + me)
        self.cmu = min(1 - self.c1, 2 * (0.25 + me + 1 / me - 2) / ((n + 2) ** 2 + me))
        self.chiN = math.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
        self.m = np.array(m0, dtype=float)
        self.sigma = float(sigma0)
        self.sigma0 = float(sigma0)
        self.C = np.eye(n)
        self.B = np.eye(n)
        self.D = np.ones(n)
        self.ps = np.zeros(n)
        self.pc = np.zeros(n)
        self.g = 0
        self.degenerate = False

    def ask(self, rng):
        z = rng.standard_normal((self.lam, self.n))
        self.y = z @ (self.B * self.D).T          # rows y_k = B D z_k
        return self.m + self.sigma * self.y

    def tell(self, f):
        self.g += 1
        idx = np.argsort(f, kind="stable")
        ysel = self.y[idx[:self.mu]]
        yw = self.w @ ysel
        m_old = self.m
        self.m = self.m + self.sigma * yw
        Cinvsqrt_yw = self.B @ ((self.B.T @ yw) / self.D)
        self.ps = (1 - self.cs) * self.ps + math.sqrt(self.cs * (2 - self.cs) * self.mueff) * Cinvsqrt_yw
        nps = np.linalg.norm(self.ps)
        self.sigma *= math.exp((self.cs / self.ds) * (nps / self.chiN - 1))
        hs = nps / math.sqrt(1 - (1 - self.cs) ** (2 * self.g)) < (1.4 + 2 / (self.n + 1)) * self.chiN
        self.pc = (1 - self.cc) * self.pc + hs * math.sqrt(self.cc * (2 - self.cc) * self.mueff) * yw
        delta = (1 - hs) * self.cc * (2 - self.cc)
        rank_mu = (ysel * self.w[:, None]).T @ ysel
        self.C = ((1 + self.c1 * delta - self.c1 - self.cmu) * self.C
                  + self.c1 * np.outer(self.pc, self.pc) + self.cmu * rank_mu)
        self.C = (self.C + self.C.T) / 2
        d2, B = np.linalg.eigh(self.C)
        if d2.min() <= 0 or not np.all(np.isfinite(d2)):
            self.degenerate = True  # numerically broken; keep the last valid B, D
        else:
            self.B, self.D = B, np.sqrt(d2)
        return m_old

    def should_restart(self, hist, f):
        n = self.n
        if self.degenerate or not np.all(np.isfinite(self.C)):
            return True
        k = 10 + math.ceil(30 * n / self.lam)
        if len(hist) >= k:
            recent = hist[-k:]
            if max(recent) == min(recent):
                return True
            if max(max(recent), f.max()) - min(min(recent), f.min()) < 1e-12:
                return True
        if self.sigma * math.sqrt(np.max(np.diag(self.C))) < 1e-12 * self.sigma0:
            return True
        if self.D.max() ** 2 / self.D.min() ** 2 > 1e14:
            return True
        i = self.g % n
        if np.all(self.m == self.m + 0.1 * self.sigma * self.D[i] * self.B[:, i]):
            return True
        if np.any(self.m == self.m + 0.2 * self.sigma * np.sqrt(np.diag(self.C))):
            return True
        return False


def sphere(x):
    return float(x @ x)


def ellipsoid(x):
    n = len(x)
    return float(np.sum(10 ** (6 * np.arange(n) / (n - 1)) * x * x))


ROT = np.linalg.qr(np.random.default_rng(12345).standard_normal((10, 10)))[0]


def rot_ellipsoid(x):
    return ellipsoid(ROT @ x)


def rosenbrock(x):
    return float(np.sum(100 * (x[:-1] ** 2 - x[1:]) ** 2 + (1 - x[:-1]) ** 2))


def rastrigin(x):
    return float(10 * len(x) + np.sum(x * x - 10 * np.cos(2 * np.pi * x)))


def evals_to_target(func, n, seed, lo, hi, sigma0, budget=100_000):
    """Evaluations until f <= TARGET (None if the budget runs out or a restart criterion of
    part C fires first), the final strategy, and the best f."""
    rng = np.random.default_rng(seed)
    es = CMAES(rng.uniform(lo, hi, n), sigma0)
    used, best, hist = 0, math.inf, []
    while used < budget:
        X = es.ask(rng)
        f = np.array([func(x) for x in X])
        for k, v in enumerate(f):
            best = min(best, v)
            if v <= TARGET:
                return used + k + 1, es, best
        used += len(f)
        es.tell(f)
        hist.append(float(f.min()))
        if es.should_restart(hist, f):  # stuck: count as a failure
            break
    return None, es, best


def run_fixed_budget(func, n, seed, lo, hi, sigma0, generations):
    rng = np.random.default_rng(seed)
    es = CMAES(rng.uniform(lo, hi, n), sigma0)
    best, bestx = math.inf, None
    for _ in range(generations):
        X = es.ask(rng)
        f = np.array([func(x) for x in X])
        k = int(np.argmin(f))
        if f[k] < best:
            best, bestx = f[k], X[k].copy()
        es.tell(f)
    return best, bestx, generations * es.lam


def ipop(func, n, seed, lo, hi, sigma0, budget, restarts=True):
    """Returns (evaluations to target or None, best f, largest lambda used, number of runs)."""
    rng = np.random.default_rng(seed)
    lam = 4 + int(math.floor(3 * math.log(n)))
    used, best, runs = 0, math.inf, 0
    while used < budget:
        es = CMAES(rng.uniform(lo, hi, n), sigma0, lam)
        runs += 1
        hist = []
        while used < budget:
            X = es.ask(rng)
            f = np.array([func(x) for x in X])
            for k, v in enumerate(f):
                best = min(best, v)
                if v <= TARGET:
                    return used + k + 1, best, lam, runs
            used += len(f)
            es.tell(f)
            hist.append(float(f.min()))
            if es.should_restart(hist, f):
                break
        if not restarts:
            break
        lam *= 2
    return None, best, lam, runs


def summary(vals):
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    return f"median {med:.0f} [IQR {q1:.0f}, {q3:.0f}], min {min(vals):.0f}, max {max(vals):.0f}"


def part_a():
    n = 10
    print(f"A. n = {n}: evaluations to f <= {TARGET:g}, m0 ~ U[-2,2]^n, sigma0 = 1.2, budget 1e5")
    p = CMAES(np.zeros(n), 1.0)
    print(f"   lambda = {p.lam}, mu = {p.mu}, mu_eff = {p.mueff:.3f}, c_sigma = {p.cs:.4f}, "
          f"d_sigma = {p.ds:.4f}, c_c = {p.cc:.4f}, c_1 = {p.c1:.5f}, c_mu = {p.cmu:.5f}")
    for name, func in [("sphere", sphere), ("ellipsoid", ellipsoid),
                       ("rotated ellipsoid", rot_ellipsoid), ("Rosenbrock", rosenbrock)]:
        res = [evals_to_target(func, n, s, -2.0, 2.0, 1.2) for s in SEEDS]
        ok = [r[0] for r in res if r[0] is not None]
        line = f"   {name:<17} reached in {len(ok)}/30 runs; {summary(ok)}"
        if name == "ellipsoid":
            H = np.diag(2 * 10 ** (6 * np.arange(n) / (n - 1)))
            conds = []
            for _, es, _ in res:
                Ch = es.B @ np.diag(es.D) @ es.B.T
                ev = np.linalg.eigvalsh(Ch @ H @ Ch)
                conds.append(ev.max() / ev.min())
            line += f"; cond(C^1/2 H C^1/2) at end: median {np.median(conds):.2f} (max {max(conds):.2f})"
        if name == "Rosenbrock":
            fails = [r[2] for r in res if r[0] is None]
            if fails:
                line += f"; failed runs ended at f = {', '.join(f'{v:.4f}' for v in fails)}"
        print(line)


def part_b():
    lo, hi = -2.048, 2.048
    gens = 1000 // 6
    print(f"\nB. Rosenbrock n = 2, m0 ~ U[{lo}, {hi}]^2, sigma0 = {0.3 * (hi - lo):.4f}, "
          f"{gens} generations of 6 = {gens * 6} evaluations")
    res = [run_fixed_budget(rosenbrock, 2, s, lo, hi, 0.3 * (hi - lo), gens) for s in SEEDS]
    best = [r[0] for r in res]
    q1, med, q3 = np.percentile(best, [25, 50, 75])
    outside = sum(np.any(np.abs(r[1]) > hi) for r in res)
    print(f"   best f: median {med:.3g} [IQR {q1:.3g}, {q3:.3g}], min {min(best):.3g}, max {max(best):.3g}")
    print(f"   runs with best f <= 1e-8: {sum(b <= 1e-8 for b in best)}/30; "
          f"runs below 0.0016 (8-bit GA grid floor): {sum(b < 0.0016 for b in best)}/30; "
          f"best points outside the box: {outside}/30")
    reach = [evals_to_target(rosenbrock, 2, s, lo, hi, 0.3 * (hi - lo), budget=996)[0] for s in SEEDS]
    ok = [r for r in reach if r is not None]
    print(f"   evaluations to f <= 1e-8 within 996: {len(ok)}/30 runs; {summary(ok) if ok else ''}")


def part_c():
    n, budget = 10, 100_000
    print(f"\nC. Rastrigin n = {n}, m0 ~ U[-5.12, 5.12]^n, sigma0 = 5.12, budget {budget}, target {TARGET:g}")
    for label, rs in [("single run, default lambda", False), ("IPOP restarts", True)]:
        res = [ipop(rastrigin, n, s, -5.12, 5.12, 5.12, budget, rs) for s in SEEDS]
        ok = [r[0] for r in res if r[0] is not None]
        bests = [r[1] for r in res]
        line = f"   {label}: solved {len(ok)}/30; best f median {np.median(bests):.3g}"
        if ok:
            line += f"; evaluations when solved {summary(ok)}"
            lams = sorted(r[2] for r in res if r[0] is not None)
            line += f"; lambda at success: {lams}"
        print(line)


def part_reference():
    try:
        import cma
        from cma import purecma
    except ImportError:
        print("\npycma is not installed; skipping the reference runs")
        return
    print(f"\nReference: pycma {cma.__version__}, same functions, starts and sigma0 (n = 10)")
    n = 10
    for name, func in [("sphere", sphere), ("ellipsoid", ellipsoid), ("Rosenbrock", rosenbrock)]:
        for label in ("purecma", "cma.CMAEvolutionStrategy"):
            counts = []
            for s in SEEDS:
                rng = np.random.default_rng(s)
                m0 = rng.uniform(-2, 2, n)
                if label == "purecma":
                    random.seed(s)
                    es = purecma.CMAES(list(m0), 1.2, maxfevals=100_000, ftarget=TARGET)
                    while not es.stop():
                        X = es.ask()
                        es.tell(X, [func(np.array(x)) for x in X])
                    counts.append(es.counteval if es.best.f <= TARGET else None)
                else:
                    es = cma.CMAEvolutionStrategy(m0, 1.2, {"ftarget": TARGET, "maxfevals": 100_000,
                                                            "seed": s + 1, "verbose": -9})
                    es.optimize(lambda x: func(np.asarray(x)))
                    counts.append(es.result.evaluations if es.result.fbest <= TARGET else None)
            ok = [c for c in counts if c is not None]
            print(f"   {name:<10} {label:<25} reached in {len(ok)}/30; {summary(ok)} "
                  f"(counted per generation)")


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
    if "--reference" in sys.argv:
        part_reference()
