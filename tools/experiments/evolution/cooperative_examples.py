"""Worked examples and recorded curves for the article cooperative-coevolution.

Part 1. Convergence curves of cooperative_coevolution.py part 1 (same algorithms, seeds and
functions; the objective is wrapped to record, after every batch of evaluations, the number
of evaluations used and the best value so far). Writes data/coop_curves.json with the
median and quartiles of the best value at every 1,000 evaluations, and prints the final
medians (which must equal cooperative_coevolution.py's).

Part 2. Coordinate-wise best response in two dimensions, the idealized limit of CCGA-1 with
one species per variable and a perfect optimizer inside each species: starting from a point,
replace x1 by the value in [-5.12, 5.12] (grid of step 0.0005) that minimizes f with x2
fixed, then x2 with x1 fixed, and so on until neither changes. On Rastrigin's function
f(x) = 20 + sum(x_i^2 - 10 cos(2 pi x_i)) and on the same function rotated by 30 degrees,
f(R x). Prints the path from (3.3, -2.7), and, over 1,000 starting points drawn uniformly
from the box (numpy.random.default_rng(0)), the share that end within 0.01 of the global
minimum and the median final value.

Part 3. Relative overgeneralization on a continuous two-agent payoff of our own
construction, f(x, y) = max(peak, hill) on [0, 1]^2, with
    peak = 10 exp(-((x - 0.8)^2 + (y - 0.8)^2) / (2 * 0.05^2))   (narrow, the optimum)
    hill =  6 exp(-((x - 0.25)^2 + (y - 0.25)^2) / (2 * 0.25^2))  (broad, suboptimal).
For each x on a grid of 1,001 points: the mean over y (hedge credit, partners uniform on
[0, 1]) and the maximum over y (optimistic credit). Prints the maximizers.

Part 4. Infinite-population dynamics of the climbing game (cooperative_coevolution.py part 2)
with binary tournament selection and mutation rate 0.05, both populations starting uniform.
The game is not symmetric (payoff[1][2] = 6, payoff[2][1] = 0), so the row population A and
the column population B follow different paths and are tracked separately. For each action:
fitness under "average" credit is its expected payoff against the other population's
mixture; under "optimistic" credit it is the expected maximum payoff over 5 independent
partners drawn from that mixture. Binary tournament (two
draws with replacement, the fitter wins) in an infinite population selects action a with
probability p_a^2 + 2 p_a (sum of p_b over actions with lower fitness) + p_a (sum of p_b
over other actions with equal fitness); mutation then gives p' = 0.95 s + 0.05 / 3.
Prints the shares and fitnesses for the first generations.

Run: python tools/experiments/evolution/cooperative_examples.py
"""
import json
import math
from pathlib import Path

import numpy as np

import cooperative_coevolution as cc

DATA = Path(__file__).resolve().parent / "data"


# ------------------------------------------------------------ Part 1

def recorded(f):
    log = {"n": 0, "best": math.inf, "trace": []}

    def g(X):
        v = f(X)
        log["n"] += int(np.prod(v.shape))
        log["best"] = min(log["best"], float(np.min(v)))
        log["trace"].append((log["n"], log["best"]))
        return v
    return g, log


GRID = np.arange(1000, cc.BUDGET + 1, 1000)


def on_grid(trace):
    n = np.array([t[0] for t in trace])
    b = np.array([t[1] for t in trace])
    idx = np.searchsorted(n, GRID, side="right") - 1
    return np.where(idx >= 0, b[np.maximum(idx, 0)], np.nan)


def part1():
    print("Part 1. Convergence curves (best value at every 1,000 evaluations), 30 seeds")
    out = {"grid": GRID.tolist()}
    for name in ("rastrigin", "rotated", "rosenbrock"):
        out[name] = {}
        for alg in ("GA", "CCGA-1", "CCGA-2"):
            rows, finals = [], []
            for seed in cc.SEEDS:
                f, n, lo, hi = cc.problem(name, seed)
                g, log = recorded(f)
                rng = np.random.default_rng(seed)
                if alg == "GA":
                    _, best = cc.run_ga(g, n, lo, hi, rng)
                else:
                    _, best = cc.run_cc(g, n, lo, hi, rng, 1 if alg == "CCGA-1" else 2)
                rows.append(on_grid(log["trace"]))
                finals.append(best)
            arr = np.array(rows)
            q1, m, q3 = np.nanpercentile(arr, [25, 50, 75], axis=0)
            out[name][alg] = {"median": m.tolist(), "q1": q1.tolist(), "q3": q3.tolist()}
            print(f"  {name:10s} {alg:7s} final median {np.median(finals):.4g}; "
                  f"at 10,000: {m[9]:.4g}; at 50,000: {m[49]:.4g}")
    DATA.mkdir(exist_ok=True)
    (DATA / "coop_curves.json").write_text(json.dumps(out))
    print()


# ------------------------------------------------------------ Part 2

XS = np.arange(-5.12, 5.12 + 1e-9, 0.0005)
THETA = math.pi / 6
R = np.array([[math.cos(THETA), -math.sin(THETA)], [math.sin(THETA), math.cos(THETA)]])


def rast(X):
    return 10 * X.shape[-1] + (X ** 2 - 10 * np.cos(2 * np.pi * X)).sum(axis=-1)


def f2(name, X):
    return rast(X) if name == "separable" else rast(X @ R.T)


def best_response(name, x0, max_moves=50):
    x = np.array(x0, dtype=float)
    path = [x.copy()]
    for k in range(max_moves):
        i = k % 2
        X = np.tile(x, (len(XS), 1))
        X[:, i] = XS
        new = XS[int(np.argmin(f2(name, X)))]
        if abs(new - x[i]) < 1e-12 and k > 0:
            # converged when a full sweep changes nothing
            if len(path) >= 2 and np.allclose(path[-1], path[-2]):
                break
        x[i] = new
        path.append(x.copy())
    # trim repeated points
    out = [path[0]]
    for p in path[1:]:
        if not np.allclose(p, out[-1]):
            out.append(p)
    return np.array(out)


def part2():
    print("Part 2. Coordinate-wise best response in 2-D, start (3.3, -2.7)")
    paths = {}
    for name in ("separable", "rotated"):
        p = best_response(name, (3.3, -2.7))
        paths[name] = p.tolist()
        steps = " -> ".join(f"({a:.3f}, {b:.3f})" for a, b in p)
        print(f"  {name}: {steps}; final f = {f2(name, p[-1][None, :])[0]:.4f}")
    rng = np.random.default_rng(0)
    starts = rng.uniform(-5.12, 5.12, size=(1000, 2))
    for name in ("separable", "rotated"):
        finals = np.array([f2(name, best_response(name, s)[-1][None, :])[0] for s in starts])
        print(f"  {name}: {np.mean(finals < 0.01):.3f} of 1,000 starts end within 0.01 of the "
              f"minimum; median final f {np.median(finals):.3f}; quartiles "
              f"[{np.percentile(finals, 25):.3f}, {np.percentile(finals, 75):.3f}]")
    DATA.mkdir(exist_ok=True)
    (DATA / "coop_best_response.json").write_text(json.dumps(paths))
    print()


# ------------------------------------------------------------ Part 3

G = np.linspace(0, 1, 1001)


def payoff(x, y):
    peak = 10 * np.exp(-((x - 0.8) ** 2 + (y - 0.8) ** 2) / (2 * 0.05 ** 2))
    hill = 6 * np.exp(-((x - 0.25) ** 2 + (y - 0.25) ** 2) / (2 * 0.25 ** 2))
    return np.maximum(peak, hill)


def part3():
    X, Y = np.meshgrid(G, G, indexing="ij")
    F = payoff(X, Y)
    mean, mx = F.mean(axis=1), F.max(axis=1)
    print("Part 3. Two-agent payoff surface")
    print(f"  global maximum {F.max():.3f} at x = y = {G[np.unravel_index(F.argmax(), F.shape)[0]]:.3f}")
    print(f"  mean over partners (hedge): maximized at x = {G[mean.argmax()]:.3f}, value "
          f"{mean.max():.3f}; at x = 0.8 it is {mean[800]:.3f}")
    print(f"  max over partners (optimistic): maximized at x = {G[mx.argmax()]:.3f}, value "
          f"{mx.max():.3f}; at x = 0.25 it is {mx[250]:.3f}")
    print()


# ------------------------------------------------------------ Part 4

def tournament(p, fit):
    s = np.zeros(3)
    for a in range(3):
        lower = sum(p[b] for b in range(3) if fit[b] < fit[a] - 1e-12)
        equal = sum(p[b] for b in range(3) if b != a and abs(fit[b] - fit[a]) <= 1e-12)
        s[a] = p[a] ** 2 + 2 * p[a] * lower + p[a] * equal
    return s


def expected_max(row, p, k=5):
    vals = sorted(set(row))
    e = 0.0
    for v in vals:
        below = sum(p[b] for b in range(3) if row[b] <= v)
        below_strict = sum(p[b] for b in range(3) if row[b] < v)
        e += v * (below ** k - below_strict ** k)
    return e


def part4():
    # The climbing game is not symmetric (payoff[1, 2] = 6 but payoff[2, 1] = 0), so the row
    # population A and the column population B are tracked separately: A's action a is scored
    # on row a against B's mixture q, B's action b on column b against A's mixture p.
    P = cc.climb()
    print("Part 4. Climbing game, infinite populations, binary tournament, mutation 0.05")
    for scheme in ("average", "optimistic"):
        p = np.full(3, 1 / 3)
        q = np.full(3, 1 / 3)
        print(f"  {scheme}:")
        for g in range(51):
            if scheme == "average":
                fa, fb = P @ q, P.T @ p
            else:
                fa = np.array([expected_max(P[a], q) for a in range(3)])
                fb = np.array([expected_max(P[:, b], p) for b in range(3)])
            if g <= 18 or g == 50:
                print(f"    gen {g:2d}: A shares {p[0]:.3f} {p[1]:.3f} {p[2]:.3f}, fitness "
                      f"{fa[0]:7.2f} {fa[1]:6.2f} {fa[2]:6.2f} | B shares {q[0]:.3f} {q[1]:.3f} "
                      f"{q[2]:.3f}, fitness {fb[0]:7.2f} {fb[1]:6.2f} {fb[2]:6.2f}")
            p, q = 0.95 * tournament(p, fa) + 0.05 / 3, 0.95 * tournament(q, fb) + 0.05 / 3


def dg_evaluations(n, group_of):
    """Evaluations used by differential grouping (Omidvar et al. 2014, Algorithm 1) on a
    function whose variables i and j interact exactly when group_of[i] == group_of[j]:
    the function is the sum over groups of (sum of the group's variables)^2. Each scan takes
    the first remaining variable i, evaluates f at two points that differ in x_i, and for
    every other remaining variable j evaluates two more points with x_j moved; j joins i's
    group when the two differences differ by more than 1e-3. Returns (evaluations, groups)."""
    gid = np.asarray(group_of)
    ngroups = int(gid.max()) + 1
    count = 0

    def f(x):
        nonlocal count
        count += 1
        return float((np.bincount(gid, weights=x, minlength=ngroups) ** 2).sum())

    dims, groups = list(range(n)), []
    while dims:
        i = dims[0]
        p1 = np.full(n, -1.0)
        p2 = p1.copy()
        p2[i] = 1.0
        d1 = f(p1) - f(p2)
        group = [i]
        for j in dims[1:]:
            q1, q2 = p1.copy(), p2.copy()
            q1[j] = q2[j] = 0.0
            d2 = f(q1) - f(q2)
            if abs(d1 - d2) > 1e-3:
                group.append(j)
        groups.append(group)
        dims = [j for j in dims if j not in set(group)]
    return count, groups


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # climbing game, uniform partner: the three row averages
    P = np.array([[11, -30, 0], [-30, 7, 6], [0, 0, 5]], dtype=float)
    avg = P.mean(axis=1)
    assert [round(float(a), 2) for a in avg] == [-6.33, -5.67, 1.67]
    assert int(np.argmax(avg)) == 2 and int(np.argmin(avg)) == 0
    print("  climbing game, uniform partner: row averages", [round(float(a), 2) for a in avg])
    # random grouping: P_1, P_2, and five variables together at least once in 50 cycles
    N, m = 50, 10
    p1 = 1 - (1 - 1 / m) ** N
    p2 = p1 - N * (1 / m) * (1 - 1 / m) ** (N - 1)
    p2_sum = sum(math.comb(N, r) * (1 / m) ** r * (1 - 1 / m) ** (N - r) for r in range(2, N + 1))
    assert round(p1, 4) == 0.9948 and round(p2, 4) == 0.9662 and abs(p2 - p2_sum) < 1e-12
    five = 1 - (1 - (1 / m) ** 4) ** N
    assert abs((1 / m) ** 4 - 1e-4) < 1e-18 and round(100 * five, 1) == 0.5
    print(f"  random grouping: P_1 = {p1:.4f}, P_2 = {p2:.4f}, five together at least once {five:.4%}")
    # the same with groups of exactly s = n / m variables: a pair shares a group with
    # probability (s - 1) / (n - 1), five variables with the product of (s - k) / (n - k)
    from fractions import Fraction
    nv, sv = 1000, 100
    pe = Fraction(sv - 1, nv - 1)
    e1 = 1 - (1 - pe) ** N
    e2 = e1 - N * pe * (1 - pe) ** (N - 1)
    p5 = Fraction(1)
    for k in range(1, 5):
        p5 *= Fraction(sv - k, nv - k)
    e5 = 1 - (1 - p5) ** N
    assert round(float(pe), 4) == 0.0991 and round(float(e1), 4) == 0.9946 and round(float(e2), 4) == 0.9648
    assert round(float(p5) * 1e5, 1) == 9.1 and round(100 * float(e5), 2) == 0.46
    rng = np.random.default_rng(0)      # Monte Carlo of the pair probability with equal groups
    hits = sum(1 for _ in range(200000) if (lambda perm: perm[0] // sv == perm[1] // sv)(rng.choice(nv, 2, replace=False)))
    assert abs(hits / 200000 - float(pe)) < 0.003
    print(f"  equal groups of {sv}: pair {float(pe):.4f}, P_1 = {float(e1):.4f}, P_2 = {float(e2):.4f}, "
          f"five together {float(p5):.2e} per cycle, {float(e5):.2%} in {N} cycles")
    # differential grouping: a scan of a list of r variables costs 2r evaluations
    n = 1000
    grouped = 2 * sum(range(50, 1001, 50))
    separable = 2 * sum(range(1, 1001))
    assert sum(range(50, 1001, 50)) == 10500 and grouped == 21000
    assert sum(range(1, 1001)) == 500500 and separable == 1001000
    c, g = dg_evaluations(n, [i // 50 for i in range(n)])
    assert c == grouped and len(g) == 20 and all(len(x) == 50 for x in g)
    c2, g2 = dg_evaluations(n, list(range(n)))
    assert c2 == separable and len(g2) == n
    print(f"  differential grouping, 1,000 variables: 20 groups of 50 -> {c} evaluations, "
          f"fully separable -> {c2}")
    # the test on the article's two functions, delta = 1
    fa = lambda a, b: a * a + a * b + b * b
    assert fa(1, 0) - fa(0, 0) == 1 and fa(1, 1) - fa(0, 1) == 2
    # the converse fails: f = x_i^2 x_j^2 on [-L, L]; moving x_i from -L to L changes f by 0
    # at every x_j, yet f is not g(x_i) + h(x_j) (its mixed second difference is not 0)
    fc = lambda a, b: a * a * b * b
    for L in (1.0, 5.0, 100.0):
        for xj in (-L, -0.3 * L, 0.0, 0.7 * L, L):
            assert fc(L, xj) - fc(-L, xj) == 0
    assert fc(1, 1) - fc(0, 1) - fc(1, 0) + fc(0, 0) != 0
    # a chain: x_1 and x_3 in Rosenbrock's function are not detected against each other
    ros = lambda x: sum(100 * (x[i + 1] - x[i] ** 2) ** 2 + (1 - x[i]) ** 2 for i in range(len(x) - 1))
    d_a = ros([1.0, -1.0, -1.0, -1.0]) - ros([-2.0, -1.0, -1.0, -1.0])
    d_b = ros([1.0, -1.0, 1.5, -1.0]) - ros([-2.0, -1.0, 1.5, -1.0])
    d_c = ros([1.0, 0.5, -1.0, -1.0]) - ros([-2.0, 0.5, -1.0, -1.0])
    assert abs(d_a - d_b) < 1e-9 and abs(d_a - d_c) > 1e-3
    print("  differential grouping: x^2 y^2 gives equal changes (not detected); Rosenbrock x_1 against "
          "x_3 not detected, x_1 against x_2 detected")
    fb = lambda a, b: a * a + b * b
    assert fb(1, 0) - fb(0, 0) == 1 and fb(1, 1) - fb(0, 1) == 1


if __name__ == "__main__":
    import sys
    if "--reference" in sys.argv:        # the hand checks only, without the experiments
        reference_pass()
    else:
        part1()
        part2()
        part3()
        part4()
        reference_pass()
