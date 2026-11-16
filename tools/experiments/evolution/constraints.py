"""Constraint handling on test problem g06: static penalties, death penalty and Deb's rules.

Article: constraint-handling-in-evolutionary-algorithms.

Problem g06 (as listed by Runarsson and Yao, 2000, and in the CEC 2006 suite):
    minimize   f(x) = (x1 - 10)^3 + (x2 - 20)^3
    subject to g1(x) = -(x1 - 5)^2 - (x2 - 5)^2 + 100 <= 0
               g2(x) =  (x1 - 6)^2 + (x2 - 5)^2 - 82.81 <= 0
               13 <= x1 <= 100,  0 <= x2 <= 100.
The script first computes the optimum (the lower intersection of the two circles g1 = 0 and
g2 = 0) and estimates the feasible fraction of the box from 10^7 uniform samples.

Constraint violation uses normalized constraints g1/100 and g2/82.81:
    CV(x) = max(0, g1(x)/100) + max(0, g2(x)/82.81).
x is feasible when CV(x) = 0.

One real-coded GA is shared by all methods; only the comparison of two individuals differs.
  - Population N = 50, initialized uniformly in the box; G = 1000 generations (50,050
    evaluations).
  - Parent selection: N binary tournaments, each between two individuals drawn uniformly with
    replacement; the winner is decided by the method's comparison (ties go to the first drawn).
  - Variation: parents are paired in order; with probability 0.9 a pair undergoes simulated
    binary crossover (SBX, distribution index 15) on both variables; each variable of each child
    then undergoes polynomial mutation (distribution index 20) with probability 0.5. Values are
    clipped to the bounds.
  - Replacement: the children replace the population, except that the previous population's
    best individual (by the method's comparison) replaces the worst child (elitism of one).
Comparisons:
  - Deb's rules: a feasible solution beats an infeasible one; of two feasible solutions the one
    with lower f wins; of two infeasible solutions the one with lower CV wins.
  - Quadratic static penalty with weight R: lower
        F(x) = f(x) + R * [max(0, g1/100)^2 + max(0, g2/82.81)^2]
    wins. R in {10^2, 10^4, 10^6, 10^8, 10^10}.
  - Linear static penalty with weight R: lower F(x) = f(x) + R * CV(x) wins.
    R in {10^4, 10^5, 10^6}. For comparison the script prints the Lagrange multipliers of the
    two (normalized) constraints at the optimum; a linear penalty is exact when R exceeds them.
  - Death penalty: infeasible solutions get F = +infinity; lower F wins.
Each method returns the best individual of its final population by its own comparison.
30 seeded runs per method (seed s gives the same initial population for every method).

Run: python tools/experiments/evolution/constraints.py
"""
import numpy as np

LB = np.array([13.0, 0.0])
UB = np.array([100.0, 100.0])
N, G, RUNS = 50, 1000, 30
PC, ETA_C, PM_VAR, ETA_M = 0.9, 15.0, 0.5, 20.0


def objective(x):
    return (x[..., 0] - 10) ** 3 + (x[..., 1] - 20) ** 3


def violations(x):
    g1 = -(x[..., 0] - 5) ** 2 - (x[..., 1] - 5) ** 2 + 100
    g2 = (x[..., 0] - 6) ** 2 + (x[..., 1] - 5) ** 2 - 82.81
    return np.stack([np.maximum(0, g1 / 100), np.maximum(0, g2 / 82.81)], axis=-1)


def optimum():
    # g1 = 0 and g2 = 0: subtracting the circle equations gives 2*x1 - 11 = 100 - 82.81.
    x1 = (100 - 82.81 + 11) / 2
    x2 = 5 - np.sqrt(100 - (x1 - 5) ** 2)
    x = np.array([x1, x2])
    return x, float(objective(x))


# Each method maps (f, viol) to a sort key; a smaller key is better. Keys are tuples so that
# Deb's rules can be expressed lexicographically: (CV, f) for infeasible ranks by CV first, and
# feasible solutions (CV = 0) are ranked by f.
def deb_key(f, v):
    cv = v.sum(axis=-1)
    return np.stack([cv, np.where(cv > 0, 0.0, f)], axis=-1)


def penalty_key(R, power):
    def key(f, v):
        F = f + R * (v ** power).sum(axis=-1)
        return np.stack([F, np.zeros_like(F)], axis=-1)
    return key


def death_key(f, v):
    feas = v.sum(axis=-1) == 0
    F = np.where(feas, f, np.inf)
    return np.stack([F, np.zeros_like(F)], axis=-1)


def better(ka, kb):
    """True where key a is strictly better than key b (lexicographic)."""
    return (ka[..., 0] < kb[..., 0]) | ((ka[..., 0] == kb[..., 0]) & (ka[..., 1] < kb[..., 1]))


def argbest(k):
    order = np.lexsort((k[:, 1], k[:, 0]))
    return order[0], order[-1]


def sbx(p1, p2, rng):
    u = rng.random(p1.shape)
    beta = np.where(u <= 0.5, (2 * u) ** (1 / (ETA_C + 1)),
                    (1 / (2 * (1 - u))) ** (1 / (ETA_C + 1)))
    c1 = 0.5 * ((1 + beta) * p1 + (1 - beta) * p2)
    c2 = 0.5 * ((1 - beta) * p1 + (1 + beta) * p2)
    return c1, c2


def mutate(x, rng):
    u = rng.random(x.shape)
    delta = np.where(u < 0.5, (2 * u) ** (1 / (ETA_M + 1)) - 1,
                     1 - (2 * (1 - u)) ** (1 / (ETA_M + 1)))
    do = rng.random(x.shape) < PM_VAR
    return np.where(do, x + delta * (UB - LB), x)


def run(key, seed):
    rng = np.random.default_rng(seed)
    pop = LB + rng.random((N, 2)) * (UB - LB)
    f, v = objective(pop), violations(pop)
    k = key(f, v)
    for _ in range(G):
        best, _ = argbest(k)
        elite = pop[best].copy()
        a = rng.integers(0, N, size=N)
        b = rng.integers(0, N, size=N)
        win = np.where(better(k[b], k[a]), b, a)
        parents = pop[win]
        p1, p2 = parents[0::2], parents[1::2]
        c1, c2 = sbx(p1, p2, rng)
        cross = rng.random(N // 2) < PC
        c1 = np.where(cross[:, None], c1, p1)
        c2 = np.where(cross[:, None], c2, p2)
        children = np.clip(mutate(np.concatenate([c1, c2]), rng), LB, UB)
        f, v = objective(children), violations(children)
        k = key(f, v)
        _, worst = argbest(k)
        children[worst] = elite
        f[worst], v[worst] = objective(elite), violations(elite)
        k = key(f, v)
        pop = children
    best, _ = argbest(k)
    return pop[best], float(f[best]), float(v[best].sum())


def summary(xs):
    q1, med, q3 = np.percentile(xs, [25, 50, 75])
    return f"median {med:.3f}, IQR {q1:.3f} to {q3:.3f}"


def main():
    xstar, fstar = optimum()
    print(f"Optimum: x* = ({xstar[0]:.6f}, {xstar[1]:.7f}), f* = {fstar:.5f}")
    rng = np.random.default_rng(12345)
    hits = 0
    for _ in range(10):
        s = LB + rng.random((1_000_000, 2)) * (UB - LB)
        hits += int((violations(s).sum(axis=-1) == 0).sum())
    print(f"Feasible fraction of the box: {hits} of 10,000,000 uniform samples = "
          f"{100 * hits / 1e7:.4f}%")
    print(f"Probability that a uniform initial population of {N} has no feasible member: "
          f"{(1 - hits / 1e7) ** N:.4f}")
    xu = np.array([13.0, 0.0])
    print(f"Unconstrained minimum over the box: x = (13, 0), f = {objective(xu):.0f}, "
          f"normalized violations = {violations(xu).round(4)}")
    # First-order conditions at x*: grad f + lam1 grad(g1/100) + lam2 grad(g2/82.81) = 0.
    grad_f = np.array([3 * (xstar[0] - 10) ** 2, 3 * (xstar[1] - 20) ** 2])
    jac = np.array([[-2 * (xstar[0] - 5) / 100, -2 * (xstar[1] - 5) / 100],
                    [2 * (xstar[0] - 6) / 82.81, 2 * (xstar[1] - 5) / 82.81]])
    lam = np.linalg.solve(jac.T, -grad_f)
    print(f"Lagrange multipliers of the normalized constraints at x*: "
          f"{lam[0]:.4g}, {lam[1]:.4g}\n")

    methods = [("Deb's rules", deb_key)]
    methods += [(f"Quadratic penalty R=1e{e}", penalty_key(10.0 ** e, 2)) for e in (2, 4, 6, 8, 10)]
    methods += [(f"Linear penalty R=1e{e}", penalty_key(10.0 ** e, 1)) for e in (4, 5, 6)]
    methods += [("Death penalty", death_key)]

    print(f"GA: N={N}, G={G} ({N * (G + 1)} evaluations), {RUNS} runs per method")
    print(f"{'method':27} {'feasible':>8}  {'f of returned solution (feasible runs)':42}"
          f"  {'within 1 of f*':>14}  median CV of infeasible returns")
    for name, key in methods:
        res = [run(key, s) for s in range(RUNS)]
        feas = [r for r in res if r[2] == 0]
        infeas = [r for r in res if r[2] > 0]
        fs = [r[1] for r in feas]
        close = sum(1 for r in feas if r[1] - fstar <= 1.0)
        fstr = summary(fs) if fs else "none"
        cv = f"{np.median([r[2] for r in infeas]):.2e}" if infeas else "-"
        print(f"{name:27} {len(feas):5d}/30  {fstr:42}  {close:11d}/30  {cv}")
        if infeas:
            fi = [r[1] for r in infeas]
            xm = np.median([r[0] for r in infeas], axis=0)
            print(f"{'':27} infeasible returns: f {summary(fi)}; "
                  f"median x = ({xm[0]:.4f}, {xm[1]:.4f})")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # Quadratic penalty with R = 1e2: every one of the 30 runs returns the corner (13, 0), point D.
    res = [run(penalty_key(1e2, 2), s) for s in range(RUNS)]
    at_corner = sum(1 for x, f, cv in res if abs(x[0] - 13) < 1e-9 and abs(x[1]) < 1e-9)
    assert at_corner == RUNS and all(abs(f + 7973) < 1e-6 for _, f, _ in res)
    print(f"  quadratic penalty R = 1e2: {at_corner} of {RUNS} runs return (13, 0), f = -7973")
    # A uniform population of 50 holds no feasible point with probability (1 - 675/1e7)^50.
    assert round((1 - 675 / 1e7) ** 50, 3) == 0.997


if __name__ == "__main__":
    main()
    reference_pass()
