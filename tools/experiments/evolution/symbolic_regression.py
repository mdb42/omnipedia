"""Symbolic regression with tree-based GP: the course's quadratic, Koza's quartic, and overfitting.

Article: symbolic-regression (bloat.py, for bloat-in-genetic-programming, imports run_gp).

The GP system (tree primitives and operators from gp.py in this folder):
- population M = 500, created by ramped half-and-half with depths 2..6 (gp.py's convention:
  the root is at depth 0);
- generational: every offspring is made by subtree crossover with probability 0.9 (two
  tournament winners, one child; crossover points chosen with Koza's 90/10 rule, 90% function
  nodes) or by reproduction (a tournament winner copied) otherwise; no mutation, as in most of
  Koza's (1992) runs; tournament size 7;
- depth limit 17: a crossover child deeper than 17 is replaced by a copy of its first parent
  (Koza's convention, gp.crossover);
- at most 50 generations after generation 0;
- fitness: the sum over the fitness cases of the absolute error (Koza's raw fitness);
  a program whose output is not finite (overflow in exp, for example) at any fitness case
  gets fitness +infinity;
- a hit is a fitness case with absolute error below 0.01; a run succeeds when one program
  scores a hit on every case, and stops there (Parts 1 and 2);
- all randomness from one random.Random(seed) per run; seeds 0..29.
Programs are evaluated on all fitness cases at once with numpy (evaluate_vec below).

Part 1. The course's problem, set up as in Poli, Langdon and McPhee (2008, ch. 4): target
x^2 + x + 1; 21 fitness cases x = -1.0, -0.9, ..., 1.0; F = {+, -, *, %} with % protected
division (1 when the divisor is 0); T = {x, R}, R an ephemeral random constant uniform on
[-5, 5).

Part 2. Koza's quartic: target x^4 + x^3 + x^2 + x; 20 fitness cases with x drawn uniformly
from [-1, 1] once (numpy default_rng(2024)) and shared by every run; F = {+, -, *, %, sin,
cos, exp, rlog} with rlog(a) = log|a| and rlog(0) = 0; T = {x}, no constants.
For Parts 1 and 2: success rate, the generation of success (median [Q1, Q3] over successful
runs), Koza's cumulative probability of success P(M, i) and computational effort
I(M, i, z) = min over i of M (i + 1) ceil(ln(1 - z) / ln(1 - P(M, i))) with z = 0.99, and
the best-of-run program of every successful run and of the first three unsuccessful
runs. Programs are "simplified" numerically: a program
is called polynomial when a least-squares polynomial of degree <= 12 fitted at 61 points on
[-2, 2] reproduces it within 1e-6 at 401 other points of [-2, 2]; its coefficients are then
printed, rounded to 6 decimals.

Part 3. Generalization of the Part 2 best-of-run programs: mean absolute error against the
true quartic on 401 evenly spaced points of [-1, 1] (interpolation) and of [-2, 2]
(extrapolation), and the number of programs equal to the quartic (maximum error on [-2, 2]
below 1e-6).

Part 4. Overfitting. One noisy data set (numpy default_rng(7)): 20 training points with x
uniform on [-1, 1] and y = x^2 + x + 1 + Gaussian noise of standard deviation 0.1; the test
set is the noise-free target at 401 evenly spaced points of [-1, 1]. Part 1's GP settings
(ERC on [-5, 5)), but all 50 generations are run (no hits criterion). Each generation, the
best program on the training data is scored on the test set. Reported: median [Q1, Q3] over
30 runs of training MAE, test MAE and size of that program, at selected generations; the
training MAE of the true function x^2 + x + 1, which a program can beat only by fitting the
noise; the number of runs whose generation-50 program has a lower training MAE than that;
the number of runs in which the generation-50 program's test error exceeds its best test
error over the run by more than 10%; and the number of runs in which some generation's
best program was exactly x^2 + x + 1 (test MAE below 1e-9), and how many still had it at
generation 50.

Quartiles are numpy.percentile with linear interpolation.
Run: python tools/experiments/evolution/symbolic_regression.py   (about 2 minutes on 16
cores; set SR_PROCESSES=1 to run serially)
"""
import math
import os
import random
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp  # noqa: E402

SEEDS = range(30)
POP, GENS, TOURN, PX, MAXD = 500, 50, 7, 0.9, 17
HIT = 0.01


# ------------------------------------------------------------------ primitive sets

def _rlog(a):
    a = np.abs(np.asarray(a, dtype=float))
    out = np.zeros(a.shape)
    np.log(a, out=out, where=(a != 0))
    return out


def quadratic_pset():
    ps = gp.arithmetic_set(("x",), erc=(-5.0, 5.0), vectorized=True)
    return ps


def koza_pset():
    fs = gp.arithmetic_set(("x",), vectorized=True).functions + [
        gp.Function("sin", 1, np.sin),
        gp.Function("cos", 1, np.cos),
        gp.Function("exp", 1, np.exp),
        gp.Function("rlog", 1, _rlog),
    ]
    return gp.PrimitiveSet(fs, [gp.Variable("x")])


def arithmetic_x_pset():
    """{+, -, *, %} with the single terminal x (used by bloat.py)."""
    return gp.arithmetic_set(("x",), vectorized=True)


# ------------------------------------------------------------------ evaluation

def evaluate_vec(tree, x):
    """Evaluate a tree on the numpy array x (recursive; no nesting limit problems)."""
    p = tree.prim
    if isinstance(p, gp.Function):
        return p.fn(*[evaluate_vec(c, x) for c in tree.children])
    if isinstance(p, gp.Variable):
        return x
    return np.full(x.shape, float(p.value))


def errors(tree, x, y):
    with np.errstate(all="ignore"):
        out = np.broadcast_to(evaluate_vec(tree, x), x.shape)
        return np.abs(out - y)


def raw_fitness(tree, x, y):
    e = errors(tree, x, y)
    s = float(e.sum())
    return s if math.isfinite(s) else math.inf


def hits(tree, x, y):
    e = errors(tree, x, y)
    return int(np.sum(np.isfinite(e) & (e < HIT)))


# ------------------------------------------------------------------ the GP loop

def run_gp(pset, x, y, seed, generations=GENS, stop_on_success=True, max_depth=MAXD,
           control=None, coef=0.0, tarpeian_p=0.0, track=None):
    """Generational GP as described in the module docstring.

    control (bloat.py): None; "parsimony" (selection uses error + coef * size);
    "tarpeian" (Poli 2003: after the offspring are created, each one whose size exceeds the
    offspring's mean size is, with probability tarpeian_p, given fitness +infinity without
    being evaluated; one rng.random() per above-mean offspring, in population order);
    "lexicographic" (Luke and Panait 2002: tournaments compare error, then size).
    max_depth=None removes the depth limit.
    track(gen, pop, errs) is called after each generation's evaluation; its return values
    are collected in the result's "track" list.
    Returns a dict: best (tree), best_error, solved_at (generation or None), history (per
    generation: best error, mean size, max size, number of offspring skipped by the Tarpeian
    method), track.
    """
    rng = random.Random(seed)
    n = len(x)

    def evaluate_population(pop, skip=()):
        errs = []
        for i, t in enumerate(pop):
            errs.append(math.inf if i in skip else raw_fitness(t, x, y))
        return errs

    def selection_keys(pop, errs):
        if control == "parsimony":
            return [e + coef * t.size() for t, e in zip(pop, errs)]
        if control == "lexicographic":
            return [(e, t.size()) for t, e in zip(pop, errs)]
        return errs

    def solved(t):
        return hits(t, x, y) == n

    pop = gp.ramped_half_and_half(pset, POP, rng, 2, 6)
    errs = evaluate_population(pop)
    history, tracked = [], []
    best_i = min(range(POP), key=errs.__getitem__)
    best, best_err = pop[best_i].copy(), errs[best_i]
    solved_at = None

    def record(gen, skipped=0):
        sizes = [t.size() for t in pop]
        history.append((min(errs), sum(sizes) / POP, max(sizes), skipped))
        if track:
            tracked.append(track(gen, pop, errs))

    def first_solved(pop, errs):
        # a program with every hit need not have the lowest error sum, so check every
        # program whose error sum allows it, best first
        for i in sorted(range(POP), key=errs.__getitem__):
            if errs[i] >= n * HIT:
                return None
            if solved(pop[i]):
                return i
        return None

    record(0)
    if stop_on_success:
        k = first_solved(pop, errs)
        if k is not None:
            best, best_err, solved_at = pop[k].copy(), errs[k], 0
    for gen in range(1, generations + 1):
        if solved_at is not None:
            break
        keys = selection_keys(pop, errs)
        new = []
        while len(new) < POP:
            r = rng.random()
            a = pop[gp.tournament(keys, TOURN, rng)]
            if r < PX:
                b = pop[gp.tournament(keys, TOURN, rng)]
                new.append(gp.crossover(a, b, rng, 0.9, max_depth))
            else:
                new.append(a.copy())
        pop = new
        skip = set()
        if control == "tarpeian":
            sizes = [t.size() for t in pop]
            mean = sum(sizes) / POP
            skip = {i for i, s in enumerate(sizes) if s > mean and rng.random() < tarpeian_p}
        errs = evaluate_population(pop, skip)
        i = min(range(POP), key=errs.__getitem__)
        if errs[i] < best_err:
            best, best_err = pop[i].copy(), errs[i]
        record(gen, len(skip))
        if stop_on_success:
            k = first_solved(pop, errs)
            if k is not None:
                best, best_err, solved_at = pop[k].copy(), errs[k], gen
    return {"best": best, "best_error": best_err, "solved_at": solved_at,
            "history": history, "track": tracked}


# ------------------------------------------------------------------ reporting helpers

def q(values):
    v = np.asarray(values, dtype=float)
    return np.percentile(v, 50), np.percentile(v, 25), np.percentile(v, 75)


def fmt_q(values, digits=2):
    m, a, b = q(values)
    return f"{m:.{digits}f} [{a:.{digits}f}, {b:.{digits}f}]"


def as_polynomial(tree, max_degree=12):
    """Coefficients (constant term first) if the program is a polynomial in x, else None."""
    xf = np.linspace(-2, 2, 61)
    xc = np.linspace(-2, 2, 401)
    with np.errstate(all="ignore"):
        yf = np.broadcast_to(evaluate_vec(tree, xf), xf.shape).astype(float)
        yc = np.broadcast_to(evaluate_vec(tree, xc), xc.shape).astype(float)
    if not (np.all(np.isfinite(yf)) and np.all(np.isfinite(yc))):
        return None
    for d in range(max_degree + 1):
        c = np.polynomial.polynomial.polyfit(xf, yf, d)
        if np.max(np.abs(np.polynomial.polynomial.polyval(xc, c) - yc)) < 1e-6:
            return np.round(c, 6)
    return None


def poly_str(c):
    terms = []
    for k in range(len(c) - 1, -1, -1):
        a = float(c[k])
        if abs(a) < 5e-7:
            continue
        mag = "" if (abs(abs(a) - 1) < 5e-7 and k > 0) else f"{abs(a):g}"
        var = "" if k == 0 else ("x" if k == 1 else f"x^{k}")
        sep = "*" if mag and var else ""
        terms.append(("-" if a < 0 else "+") + " " + mag + sep + var)
    if not terms:
        return "0"
    s = " ".join(terms)
    return s[2:] if s.startswith("+") else "-" + s[2:]


def effort(solved_ats, runs, M=POP, z=0.99, G=GENS):
    """Koza's computational effort I(M, i, z) from the generations of success."""
    best = None
    for i in range(G + 1):
        p = sum(1 for g in solved_ats if g is not None and g <= i) / runs
        if p == 0:
            continue
        r = 1 if p >= 1 else math.ceil(math.log(1 - z) / math.log(1 - p))
        e = M * (i + 1) * r
        if best is None or e < best[0]:
            best = (e, i, p, r)
    return best


# ------------------------------------------------------------------ problems

QUAD_X = np.round(np.linspace(-1.0, 1.0, 21), 10)
QUAD_Y = QUAD_X ** 2 + QUAD_X + 1
QUART_X = np.random.default_rng(2024).uniform(-1.0, 1.0, 20)
QUART_Y = QUART_X ** 4 + QUART_X ** 3 + QUART_X ** 2 + QUART_X


def quartic(x):
    return x ** 4 + x ** 3 + x ** 2 + x


def job_quadratic(seed):
    r = run_gp(quadratic_pset(), QUAD_X, QUAD_Y, seed)
    return seed, gp.to_prefix(r["best"], 17), r["best_error"], r["solved_at"]


def job_quartic(seed):
    r = run_gp(koza_pset(), QUART_X, QUART_Y, seed)
    return seed, gp.to_prefix(r["best"], 17), r["best_error"], r["solved_at"]


_noise_rng = np.random.default_rng(7)
NOISY_X = _noise_rng.uniform(-1.0, 1.0, 20)
NOISY_Y = NOISY_X ** 2 + NOISY_X + 1 + _noise_rng.normal(0.0, 0.1, 20)
TEST_X = np.linspace(-1.0, 1.0, 401)
TEST_Y = TEST_X ** 2 + TEST_X + 1
REPORT_GENS = (0, 5, 10, 20, 30, 40, 50)


def _track_overfit(gen, pop, errs):
    i = min(range(len(pop)), key=errs.__getitem__)
    t = pop[i]
    with np.errstate(all="ignore"):
        test = float(np.mean(errors(t, TEST_X, TEST_Y)))
    return errs[i] / len(NOISY_X), test if math.isfinite(test) else math.inf, t.size()


def job_overfit(seed):
    r = run_gp(quadratic_pset(), NOISY_X, NOISY_Y, seed, stop_on_success=False,
               track=_track_overfit)
    return seed, r["track"]


def pool_map(fn, items):
    procs = int(os.environ.get("SR_PROCESSES", "0")) or None
    if procs == 1:
        return [fn(s) for s in items]
    with Pool(procs) as p:
        return p.map(fn, items)


def report_runs(title, results, ncases, show=3):
    print(title)
    solved = [r[3] for r in results]
    ok = [g for g in solved if g is not None]
    print(f"  successful runs (all {ncases} hits by generation {GENS}): {len(ok)} of {len(results)}")
    if ok:
        print(f"  generation of success, successful runs: median [Q1, Q3] = {fmt_q(ok, 1)}, "
              f"range {min(ok)}..{max(ok)}")
    e = effort(solved, len(results))
    if e:
        print(f"  computational effort I(M, i, z=0.99) = {e[0]:,} individuals "
              f"(i = {e[1]}, P(M, i) = {e[2]:.3f}, R = {e[3]} runs)")
    print(f"  best-of-run programs: every successful run, then the first {show} unsuccessful runs")
    chosen = [r for r in results if r[3] is not None] + [r for r in results if r[3] is None][:show]
    for seed, best, err, g in chosen:
        poly = as_polynomial(best)
        simp = poly_str(poly) if poly is not None else "not a polynomial"
        print(f"    seed {seed:2d}: gen {g if g is not None else '-':>2}, size {best.size():3d}, "
              f"error {err:.4f}: {gp.to_prefix(best, 4)}")
        print(f"             = {simp}")
    return solved


def main():
    print("Part 1. x^2 + x + 1, 21 cases on [-1, 1], F = {+,-,*,%}, T = {x, R in [-5, 5)}")
    quad = [(sd, gp.parse(t, quadratic_pset()), e, g)
            for sd, t, e, g in sorted(pool_map(job_quadratic, SEEDS))]
    report_runs("", quad, 21)
    polys = [as_polynomial(r[1]) for r in quad if r[3] is not None]
    exact = sum(1 for c in polys if c is not None and len(c) == 3 and
                np.allclose(c, [1, 1, 1], atol=1e-6))
    print(f"  successful programs that are exactly x^2 + x + 1: {exact} of {len(polys)}")
    sizes = [r[1].size() for r in quad if r[3] is not None]
    if sizes:
        print(f"  size of successful programs: median [Q1, Q3] = {fmt_q(sizes, 1)}, "
              f"range {min(sizes)}..{max(sizes)} (the shortest form, (+ (* x x) (+ x 1)), has 7)")
    print()

    print("Part 2. Koza's quartic x^4 + x^3 + x^2 + x, 20 random cases on [-1, 1],")
    print("        F = {+,-,*,%,sin,cos,exp,rlog}, T = {x}")
    print("  fitness cases x:", " ".join(f"{v:.3f}" for v in sorted(QUART_X)))
    quart = [(sd, gp.parse(t, koza_pset()), e, g)
             for sd, t, e, g in sorted(pool_map(job_quartic, SEEDS))]
    report_runs("", quart, 20)
    print()

    print("Part 3. Generalization of the Part 2 best-of-run programs")
    xi = np.linspace(-1, 1, 401)
    xe = np.linspace(-2, 2, 401)
    rows = []
    for seed, best, err, g in quart:
        with np.errstate(all="ignore"):
            ei = float(np.mean(errors(best, xi, quartic(xi))))
            ee_all = errors(best, xe, quartic(xe))
            ee = float(np.mean(ee_all))
            mx = float(np.max(ee_all))
        rows.append((seed, g is not None, ei, ee, mx))
    for label, sel in (("successful runs", [r for r in rows if r[1]]),
                       ("unsuccessful runs", [r for r in rows if not r[1]])):
        if not sel:
            continue
        exact = sum(1 for r in sel if math.isfinite(r[4]) and r[4] < 1e-6)
        fin = [r for r in sel if math.isfinite(r[3])]
        print(f"  {label}: {len(sel)}; equal to the quartic on [-2, 2]: {exact}")
        print(f"    MAE on [-1, 1]: median [Q1, Q3] = {fmt_q([r[2] for r in sel], 4)}")
        print(f"    MAE on [-2, 2]: median [Q1, Q3] = {fmt_q([r[3] for r in fin], 4)}"
              f" ({len(sel) - len(fin)} not finite)")
        worst = max(fin, key=lambda r: r[3]) if fin else None
        if worst:
            print(f"    largest MAE on [-2, 2]: seed {worst[0]}, {worst[3]:.4g}")
    print()

    print("Part 4. Overfitting: x^2 + x + 1 + N(0, 0.1^2) noise, 20 training points, "
          "401 noise-free test points")
    true_train = float(np.mean(np.abs(NOISY_X ** 2 + NOISY_X + 1 - NOISY_Y)))
    print(f"  training MAE of the true function x^2 + x + 1: {true_train:.4f}")
    over = sorted(pool_map(job_overfit, SEEDS))
    print("  gen | train MAE           | test MAE            | size")
    for g in REPORT_GENS:
        tr = [r[1][g][0] for r in over]
        te = [r[1][g][1] for r in over]
        sz = [r[1][g][2] for r in over]
        print(f"  {g:3d} | {fmt_q(tr, 4):19s} | {fmt_q(te, 4):19s} | {fmt_q(sz, 0)}")
    below = sum(1 for r in over if r[1][-1][0] < true_train)
    worse = 0
    for _, trk in over:
        tests = [t[1] for t in trk]
        if tests[-1] > 1.1 * min(tests):
            worse += 1
    print(f"  runs whose final program has training MAE below the true function's: {below} of 30")
    print(f"  runs whose final test MAE exceeds their best test MAE by more than 10%: {worse} of 30")
    found = [trk for _, trk in over if any(t[1] < 1e-9 for t in trk)]
    kept = sum(1 for trk in found if trk[-1][1] < 1e-9)
    print(f"  runs in which some generation's best program was exactly x^2 + x + 1 (test MAE < 1e-9): "
          f"{len(found)} of 30; still exact at generation 50: {kept}")
    print("  final programs of the first runs:")
    for seed, trk in over[:3]:
        print(f"    seed {seed}: train {trk[-1][0]:.4f}, test {trk[-1][1]:.4f}, size {trk[-1][2]}")


if __name__ == "__main__":
    main()
