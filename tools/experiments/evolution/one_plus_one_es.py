"""The (1+1)-ES with Gaussian mutation: progress rate, the 1/5 success rule, and its limits.

Article: one-fifth-success-rule.

Minimization throughout. One run of the (1+1)-ES keeps a parent x with value f(x) and a step
size sigma. Each generation draws z ~ N(0, I) and evaluates y = x + sigma z (one evaluation).
The offspring is a success if f(y) <= f(x); it then replaces the parent. Every run uses its
own generator np.random.default_rng(seed), drawn in a fixed order: the start point
x0 ~ U[-2, 2]^n first, then n standard normals per generation. sigma0 = 1.2 (as in cmaes.py).

Part A. Theory. The asymptotic (n -> infinity) normalized progress rate of the (1+1)-ES on the
sphere, phi*(s) = s / sqrt(2 pi) exp(-s^2 / 8) - (s^2 / 2) (1 - Phi(s / 2)), and its success
probability P_s(s) = 1 - Phi(s / 2), where s = sigma* = sigma n / R is the normalized step
size and phi* = n E[R - R'] / R the expected relative decrease of the distance R to the
optimum per generation, times n. Printed: the maximizing s (grid step 1e-4), phi* and P_s
there, and the corridor model's optimal success probability 1/(2e) for comparison. Then a
Monte Carlo check at finite n = 10, 30, 100 (seed 1, 200,000 mutations each) of phi* and P_s
at the asymptotically optimal s, from a parent at distance R = 1.

Part B. Sphere f(x) = sum x_i^2, n = 10 and 30, seeds 0..29, a fixed budget of 300 n
evaluations (the run does not stop at the target). Step-size rules:
  fixed 1.2       sigma = sigma0 throughout
  fixed 0.01      sigma = 0.01 throughout
  oracle          sigma = 1.224 |x| / n before every mutation (uses the known optimum)
  B&S a=0.85      Beyer and Schwefel (2002), Fig. 11: keep sigma fixed for G = n generations,
                  count successes G_s, then sigma /= a if G_s / G > 1/5, sigma *= a if < 1/5
  B&S a=0.817     the same with a = 0.817
  per-step        sigma *= exp(1/3) after a success, sigma *= exp(-1/12) after a failure
                  (target success probability 1/5 with learning rate 1/3, as in Auger and
                  Hansen 2016, eq. A.11 and Fig. 5.1)
Reported (median and interquartile range over the 30 runs):
  log10 f at 0, 25 n, 50 n, 100 n, 200 n, 300 n evaluations;
  evaluations until f <= 1e-8 first holds (and how many runs got there within the budget);
  the normalized convergence rate n ln(R_a / R_b) / (t_b - t_a), where t_a and t_b are the
  first evaluations with f <= 1e-2 and f <= 1e-8, so ln(R_a / R_b) is about 0.5 ln 1e6;
  the success rate (successes per evaluation) between t_a and t_b.

Part C. Ellipsoid f(x) = sum kappa^((i-1)/(n-1)) x_i^2, n = 10, kappa = 1, 1e2, 1e4, 1e6
(kappa = 1e6 is the ellipsoid of cmaes.py), per-step rule only, seeds 0..29, budget 1e6
evaluations. Reported: evaluations to f <= 1e-8 (runs that got there), log10 f at the end of
the budget, and the late convergence rate in decades of f per 1,000 evaluations, measured
over the last half of the run or, for runs that reached 1e-20, between 1e-8 and 1e-20.
Also the overall success rate, and at the end of each kappa = 1e6 run the ratio between the
distance to the optimum along the flattest axis, |x_1|, and the steepest, |x_n|.

Run: python tools/experiments/evolution/one_plus_one_es.py      (about 3 minutes)
"""
import math

import numpy as np

SEEDS = range(30)
SIGMA0 = 1.2


def q(vals, fmt="{:.2f}"):
    """Median and interquartile range as a string."""
    v = np.asarray(vals, dtype=float)
    if len(v) == 0:
        return "n/a"
    lo, med, hi = np.percentile(v, [25, 50, 75])
    return (fmt + " (" + fmt + " to " + fmt + ")").format(med, lo, hi)


def Phi(u):
    return 0.5 * (1 + math.erf(u / math.sqrt(2)))


def phi_star(s):
    return s / math.sqrt(2 * math.pi) * math.exp(-s * s / 8) - s * s / 2 * (1 - Phi(s / 2))


def part_a():
    print("Part A. (1+1)-ES progress rate on the sphere, n -> infinity")
    grid = np.arange(1e-4, 4, 1e-4)
    vals = [phi_star(s) for s in grid]
    i = int(np.argmax(vals))
    s_opt = grid[i]
    print(f"  optimal sigma* = {s_opt:.4f}, phi* = {vals[i]:.4f}, P_s = {1 - Phi(s_opt / 2):.4f}")
    for s in (0.5, 1.0, 2.0, 3.0, 4.0):
        print(f"  sigma* = {s:.1f}: phi* = {phi_star(s):.4f}, P_s = {1 - Phi(s / 2):.4f}")
    print(f"  corridor optimum P_s = 1/(2e) = {1 / (2 * math.e):.4f}")
    print("  Monte Carlo at sigma* = %.4f (200,000 mutations, seed 1):" % s_opt)
    rng = np.random.default_rng(1)
    for n in (10, 30, 100):
        sigma = s_opt / n  # R = 1
        x = np.zeros(n)
        x[0] = 1.0
        tot_phi, tot_succ, m = 0.0, 0, 200_000
        for start in range(0, m, 20_000):
            z = rng.standard_normal((20_000, n))
            r_new = np.linalg.norm(x + sigma * z, axis=1)
            gain = np.where(r_new <= 1.0, 1.0 - r_new, 0.0)
            tot_phi += gain.sum()
            tot_succ += int((r_new <= 1.0).sum())
        print(f"    n = {n:3d}: phi* = {n * tot_phi / m:.4f}, P_s = {tot_succ / m:.4f}")


def sphere(x):
    return float(x @ x)


def run_sphere(n, seed, rule, budget):
    rng = np.random.default_rng(seed)
    x = rng.uniform(-2, 2, n)
    fx = sphere(x)
    sigma = 0.01 if rule == "fixed 0.01" else SIGMA0
    a = 0.817 if rule == "B&S a=0.817" else 0.85
    up, down = math.exp(1 / 3), math.exp(-1 / 12)
    checkpoints = {0: fx}
    succ_window = 0
    t_a = t_b = None
    succ_at = [0]  # cumulative successes after each evaluation
    total_succ = 0
    for t in range(1, budget + 1):
        if rule == "oracle":
            sigma = 1.224 * math.sqrt(fx) / n
        y = x + sigma * rng.standard_normal(n)
        fy = sphere(y)
        ok = fy <= fx
        if ok:
            x, fx = y, fy
            total_succ += 1
        succ_at.append(total_succ)
        if rule == "per-step":
            sigma *= up if ok else down
        elif rule.startswith("B&S"):
            succ_window += ok
            if t % n == 0:
                ps = succ_window / n
                if ps > 0.2:
                    sigma /= a
                elif ps < 0.2:
                    sigma *= a
                succ_window = 0
        if t_a is None and fx <= 1e-2:
            t_a, f_a = t, fx
        if t_b is None and fx <= 1e-8:
            t_b, f_b = t, fx
        if t % (25 * n) == 0:
            checkpoints[t] = fx
    res = {"cp": checkpoints, "t_b": t_b}
    if t_a is not None and t_b is not None and t_b > t_a:
        res["rate"] = n * 0.5 * math.log(f_a / f_b) / (t_b - t_a)
        res["succ"] = (succ_at[t_b] - succ_at[t_a]) / (t_b - t_a)
    return res


def part_b():
    rules = ["fixed 1.2", "fixed 0.01", "oracle", "B&S a=0.85", "B&S a=0.817", "per-step"]
    for n in (10, 30):
        budget = 300 * n
        print(f"\nPart B. Sphere, n = {n}, budget {budget} evaluations, 30 runs")
        for rule in rules:
            runs = [run_sphere(n, s, rule, budget) for s in SEEDS]
            print(f"  {rule}")
            line = []
            for k in (0, 25, 50, 100, 200, 300):
                v = [math.log10(max(r['cp'][k * n], 1e-300)) for r in runs]
                line.append(f"{k}n: {np.median(v):.1f}")
            print("    median log10 f at " + ", ".join(line))
            print("    IQR of log10 f at 300n: " + q([math.log10(max(r['cp'][300 * n], 1e-300)) for r in runs], "{:.1f}"))
            reached = [r["t_b"] for r in runs if r["t_b"] is not None]
            print(f"    evals to f <= 1e-8: {q(reached, '{:.0f}')}, reached {len(reached)}/30")
            rates = [r["rate"] for r in runs if "rate" in r]
            succ = [r["succ"] for r in runs if "succ" in r]
            if rates:
                print(f"    normalized rate n ln(R_a/R_b)/evals: {q(rates, '{:.3f}')}; success rate {q(succ, '{:.3f}')}")


def run_ellipsoid(coef, seed, budget):
    n = len(coef)
    rng = np.random.default_rng(seed)
    x = rng.uniform(-2, 2, n)
    fx = float(coef @ (x * x))
    sigma = SIGMA0
    up, down = math.exp(1 / 3), math.exp(-1 / 12)
    t8 = t20 = None
    half = None
    succ = 0
    for t in range(1, budget + 1):
        y = x + sigma * rng.standard_normal(n)
        fy = float(coef @ (y * y))
        if fy <= fx:
            x, fx = y, fy
            sigma *= up
            succ += 1
        else:
            sigma *= down
        if t8 is None and fx <= 1e-8:
            t8 = t
        if t20 is None and fx <= 1e-20:
            t20 = t
            break
        if t == budget // 2:
            half = fx
    if t20 is not None:
        rate = 12 / (t20 - t8) * 1000
        end_f, used = fx, t20
    else:
        rate = math.log10(half / fx) / (budget - budget // 2) * 1000
        end_f, used = fx, budget
    return {"t8": t8, "end": end_f, "rate": rate, "succ": succ / used,
            "axis_ratio": abs(x[0]) / abs(x[-1])}


def part_c():
    n, budget = 10, 1_000_000
    print(f"\nPart C. Ellipsoid, n = {n}, per-step 1/5 rule, budget {budget}, 30 runs")
    for kappa in (1, 1e2, 1e4, 1e6):
        coef = kappa ** (np.arange(n) / (n - 1))
        runs = [run_ellipsoid(coef, s, budget) for s in SEEDS]
        reached = [r["t8"] for r in runs if r["t8"] is not None]
        print(f"  kappa = {kappa:g}")
        print(f"    evals to f <= 1e-8: {q(reached, '{:.0f}')}, reached {len(reached)}/30")
        print(f"    log10 f at stop: {q([math.log10(r['end']) for r in runs], '{:.1f}')}")
        print(f"    late rate, decades of f per 1000 evals: {q([r['rate'] for r in runs], '{:.4f}')}")
        print(f"    success rate: {q([r['succ'] for r in runs], '{:.3f}')}")
        if kappa == 1e6:
            print(f"    |x_1| / |x_n| at the end: {q([r['axis_ratio'] for r in runs], '{:.0f}')}")


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
