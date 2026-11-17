"""A binary GA on four De Jong-style test functions: the CSC 742 second assignment, rerun.

Article: de-jong-test-functions-ga.

The functions are the assignment's versions, which differ from De Jong (1975) in places
(see the article):
  f1 sphere      sum x_i^2,                         n = 3, x_i in [-5.12, 5.12]
  f2 Rosenbrock  100 (x1^2 - x2)^2 + (1 - x1)^2,    n = 2, x_i in [-2.048, 2.048]
  f3 step        sum floor(x_i),                    n = 4, x_i in [-5.12, 5.12]
  f4 quartic     sum i x_i^4 + U[0, 1),             n = 4, x_i in [-1.28, 1.28]
All are minimized.

The GA is a port of the submitted binary_ga.py, with its operators unchanged:
- each variable is b bits (b = 8 or 16), most significant bit first, decoded linearly:
  x = L + (U - L) * k / (2^b - 1) for the integer k;
- initial bits uniform; population 20; 50 generations; generational replacement with no
  elitism; the best individual ever evaluated is reported (as the submission did);
- roulette-wheel selection on 1 / (f' + 1), where f' = f - min f + 1 if min f < 0 in the
  current population and f' = f otherwise;
- two parents per pair, each chosen by its own spin; two-point crossover with probability
  0.9 (cut points randint(1, L-2) and randint(p1+1, L-1)); bit-flip mutation with
  probability 1/L per bit, L = n * b.
The submission seeded nothing (random.seed was commented out), so its single runs cannot be
regenerated. Here each (function, b) pair is run with seeds 0..29, one random.Random(seed)
per run, which also draws the f4 noise.

Reported per function and encoding, over the 30 runs: median [Q1, Q3], min and max of the
best fitness found; for f4 also the noise-free quartic value of that best individual; for f3
the number of runs that reached the minimum -24. Also printed: the best value representable
on each grid, the Vargha-Delaney A statistic (probability that a random 16-bit run ends lower
than a random 8-bit run, ties counted 1/2), and, for f1, the expected number of copies of the
current best individual that roulette selection makes in the last generation (20 * p_best).

Run: python tools/experiments/evolution/dejong_ga.py
"""
import math
import random
from itertools import product

import numpy as np

POP, GENS, PC, RUNS = 20, 50, 0.9, 30


def f1(x, rng):
    return sum(v * v for v in x)


def f2(x, rng):
    return 100 * (x[0] ** 2 - x[1]) ** 2 + (1 - x[0]) ** 2


def f3(x, rng):
    return sum(math.floor(v) for v in x)


def quartic(x):
    return sum((i + 1) * v ** 4 for i, v in enumerate(x))


def f4(x, rng):
    return quartic(x) + rng.random()


FUNCS = {
    "f1": ("sphere", f1, 3, (-5.12, 5.12)),
    "f2": ("Rosenbrock", f2, 2, (-2.048, 2.048)),
    "f3": ("step", f3, 4, (-5.12, 5.12)),
    "f4": ("noisy quartic", f4, 4, (-1.28, 1.28)),
}

# Extension, not part of the assignment: De Jong's F5, Shekel's foxholes, run with the same GA.
FOX = [-32, -16, 0, 16, 32]
HOLES = [(FOX[(j - 1) % 5], FOX[(j - 1) // 5]) for j in range(1, 26)]  # (a_1j, a_2j)


def f5(x, rng=None):
    s = 1 / 500 + sum(1 / (j + (x[0] - a1) ** 6 + (x[1] - a2) ** 6)
                      for j, (a1, a2) in enumerate(HOLES, 1))
    return 1 / s


def hole_of(x):
    """Index j (1..25) of the foxhole nearest to x."""
    return min(range(1, 26), key=lambda j: (x[0] - HOLES[j - 1][0]) ** 2 + (x[1] - HOLES[j - 1][1]) ** 2)


EXTENSION = {"f5": ("Shekel's foxholes (De Jong's F5)", f5, 2, (-65.536, 65.536))}


def decode(chrom, n, bits, lo, hi):
    xs = []
    for i in range(n):
        k = 0
        for bit in chrom[i * bits:(i + 1) * bits]:
            k = 2 * k + bit
        xs.append(lo + (hi - lo) * k / (2 ** bits - 1))
    return xs


def roulette_probs(fits):
    m = min(fits)
    shifted = [f - m + 1.0 for f in fits] if m < 0 else fits
    t = [1.0 / (f + 1.0) for f in shifted]
    s = sum(t)
    return [v / s for v in t]


def spin(pop, probs, rng):
    r, c = rng.random(), 0.0
    for ind, p in zip(pop, probs):
        c += p
        if r <= c:
            return ind[:]
    return pop[-1][:]


def run(fid, bits, seed, trace=None):
    """One run. If `trace` is a list, append per generation (best so far, population mean
    of f); this draws no random numbers, so traced and untraced runs are identical."""
    _, func, n, (lo, hi) = {**FUNCS, **EXTENSION}[fid]
    rng = random.Random(seed)
    L = n * bits
    pop = [[rng.randint(0, 1) for _ in range(L)] for _ in range(POP)]
    best, best_f = None, float("inf")
    last_copies = None
    for _ in range(GENS):
        fits = []
        for c in pop:
            f = func(decode(c, n, bits, lo, hi), rng)
            fits.append(f)
            if f < best_f:
                best, best_f = c[:], f
        if trace is not None:
            trace.append((best_f, sum(fits) / len(fits)))
        probs = roulette_probs(fits)
        last_copies = POP * probs[min(range(POP), key=lambda i: fits[i])]
        new = []
        while len(new) < POP:
            p1, p2 = spin(pop, probs, rng), spin(pop, probs, rng)
            if rng.random() < PC:
                a = rng.randint(1, L - 2)
                b = rng.randint(a + 1, L - 1)
                c1 = p1[:a] + p2[a:b] + p1[b:]
                c2 = p2[:a] + p1[a:b] + p2[b:]
            else:
                c1, c2 = p1, p2
            for c in (c1, c2):
                for k in range(L):
                    if rng.random() < 1.0 / L:
                        c[k] = 1 - c[k]
            new.extend([c1, c2])
        pop = new[:POP]
    return best_f, decode(best, n, bits, lo, hi), last_copies


def grid_floor(fid, bits):
    """Best noise-free value representable on the b-bit grid."""
    _, func, n, (lo, hi) = {**FUNCS, **EXTENSION}[fid]
    step = (hi - lo) / (2 ** bits - 1)
    if fid == "f5":  # search the grid points around the deepest hole, (-32, -32)
        k = round((-32 - lo) / step)
        return min(f5([lo + a * step, lo + b * step]) for a in range(k - 3, k + 4) for b in range(k - 3, k + 4))
    if fid == "f3":
        return n * math.floor(lo)  # the grid includes the bound L itself
    if fid in ("f1", "f4"):
        k = round((0 - lo) / step)
        v = min(abs(lo + (k + d) * step) for d in (-1, 0, 1))
        return sum((i + 1 if fid == "f4" else 1) * v ** (4 if fid == "f4" else 2) for i in range(n))
    # f2: search grid points near (1, 1) and along the valley x2 = x1^2
    best = float("inf")
    for k1 in range(2 ** bits):
        x1 = lo + k1 * step
        if abs(x1 - 1) > 0.2:
            continue
        k2c = round((x1 * x1 - lo) / step)
        for k2 in (k2c - 1, k2c, k2c + 1):
            if 0 <= k2 < 2 ** bits:
                best = min(best, f2([x1, lo + k2 * step], None))
    return best


def a12(xs, ys):
    """P(x < y) + 0.5 P(x = y) for x from xs, y from ys (lower is better)."""
    wins = sum((x < y) + 0.5 * (x == y) for x, y in product(xs, ys))
    return wins / (len(xs) * len(ys))


def fmt(v):
    return f"{v:.4g}"


def main():
    print(f"Population {POP}, {GENS} generations, pc {PC}, pm 1/L, {RUNS} seeds (0..{RUNS - 1})")
    for fid, (name, _, n, _) in FUNCS.items():
        print(f"\n{fid} {name} (n = {n})")
        res = {}
        for bits in (8, 16):
            runs = [run(fid, bits, s) for s in range(RUNS)]
            best = [r[0] for r in runs]
            res[bits] = best
            q1, med, q3 = np.percentile(best, [25, 50, 75])
            line = (f"  {bits:>2}-bit: grid floor {fmt(grid_floor(fid, bits))}; best found "
                    f"median {fmt(med)} [{fmt(q1)}, {fmt(q3)}], min {fmt(min(best))}, max {fmt(max(best))}")
            if fid == "f3":
                line += f"; runs reaching -24: {sum(b == -24 for b in best)}/{RUNS}"
            if fid == "f4":
                true = [quartic(r[1]) for r in runs]
                tq1, tmed, tq3 = np.percentile(true, [25, 50, 75])
                noise = [b - t for b, t in zip(best, true)]
                line += (f"; noise-free quartic of that individual median {fmt(tmed)} "
                         f"[{fmt(tq1)}, {fmt(tq3)}]; its noise draw median {fmt(np.median(noise))}")
            if fid == "f1":
                copies = [r[2] for r in runs]
                line += f"; expected copies of best in last generation median {np.median(copies):.2f}"
            print(line)
        print(f"  A(16-bit better than 8-bit) = {a12(res[16], res[8]):.2f}")

    print("\nExtension: f5, Shekel's foxholes (De Jong's F5, n = 2, [-65.536, 65.536]), same GA")
    for j in (1, 2, 6, 25):
        print(f"  value at the centre of hole {j:2d} {HOLES[j - 1]}: {f5(HOLES[j - 1]):.4f}")
    print(f"  value at (0, 50), between holes: {f5([0, 50]):.4f}; at (8, 8): {f5([8, 8]):.4f}")
    for bits in (8, 16):
        runs = [run("f5", bits, s) for s in range(RUNS)]
        best = [r[0] for r in runs]
        holes = [hole_of(r[1]) for r in runs]
        q1, med, q3 = np.percentile(best, [25, 50, 75])
        counts = {j: holes.count(j) for j in sorted(set(holes))}
        print(f"  {bits:>2}-bit: grid floor {fmt(grid_floor('f5', bits))}; best found median {fmt(med)} "
              f"[{fmt(q1)}, {fmt(q3)}], min {fmt(min(best))}, max {fmt(max(best))}; "
              f"runs ending in hole 1: {holes.count(1)}/{RUNS}; holes reached (hole: runs) {counts}")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # A common scale for ranking the four functions: of the thirty 8-bit runs, how many end with
    # a best individual at the best point the 8-bit grid can represent (for the noisy quartic,
    # judged by the noise-free value of that individual).
    reached = {}
    for fid, (name, func, n, _) in FUNCS.items():
        floor = grid_floor(fid, 8)
        runs = [run(fid, 8, s) for s in range(RUNS)]
        if fid == "f4":
            vals = [quartic(r[1]) for r in runs]
        elif fid == "f3":
            vals = [r[0] for r in runs]
        else:
            vals = [func(r[1], None) for r in runs]
        reached[fid] = sum(v <= floor + 1e-12 * max(1.0, abs(floor)) for v in vals)
        print(f"  {fid} {name}: best value on the 8-bit grid {fmt(floor)}; runs that reached it "
              f"{reached[fid]}/{RUNS}")
    assert reached == {"f1": 7, "f2": 2, "f3": 14, "f4": 0}
    assert fmt(grid_floor("f1", 8)) == "0.001209" and fmt(grid_floor("f2", 8)) == "0.001565"
    assert grid_floor("f3", 8) == -24 and f"{grid_floor('f4', 8):.1e}" == "6.3e-09"
    # Which pairs of counts thirty runs separate: Fisher's exact test, two-sided (the sum of the
    # probabilities of all tables with the same margins that are no more likely than the observed).
    def fisher(a, b, n=RUNS):
        total = a + b
        prob = lambda x: math.comb(n, x) * math.comb(n, total - x) / math.comb(2 * n, total)
        return sum(prob(x) for x in range(max(0, total - n), min(n, total) + 1)
                   if prob(x) <= prob(a) * (1 + 1e-9))
    names = {"f3": "step", "f1": "sphere", "f2": "Rosenbrock", "f4": "quartic"}
    pvals = {}
    for x, y in (("f3", "f1"), ("f1", "f2"), ("f2", "f4"), ("f3", "f2"), ("f1", "f4"), ("f3", "f4")):
        pvals[(x, y)] = fisher(reached[x], reached[y])
        print(f"  {names[x]} ({reached[x]}) against {names[y]} ({reached[y]}): Fisher exact p = {pvals[(x, y)]:.4f}")
    assert [round(pvals[k], 2) for k in (("f3", "f1"), ("f1", "f2"), ("f2", "f4"))] == [0.10, 0.15, 0.49]
    assert round(pvals[("f3", "f2")], 3) == 0.001 and round(pvals[("f1", "f4")], 3) == 0.011
    assert pvals[("f3", "f4")] < 0.0001
    separated = sorted(k for k, p in pvals.items() if p < 0.05)
    assert separated == [("f1", "f4"), ("f3", "f2"), ("f3", "f4")]      # no neighboring pair
    # The size of each target: how many 8-bit strings decode to the best value on the grid.
    step8 = lambda lo, hi: [lo + k * (hi - lo) / 255 for k in range(256)]
    per_axis = {}
    for fid, term in (("f1", lambda x: x * x), ("f3", math.floor), ("f4", lambda x: x ** 4)):
        xs = step8(*FUNCS[fid][3])
        best = min(term(x) for x in xs)
        per_axis[fid] = sum(term(x) <= best + 1e-15 for x in xs)   # a sum of per-variable terms
    xs = step8(*FUNCS["f2"][3])
    all_f2 = [f2([a, b], None) for a in xs for b in xs]             # full search of the 65,536 points
    assert abs(min(all_f2) - grid_floor("f2", 8)) < 1e-15
    targets = {"f1": per_axis["f1"] ** 3, "f3": per_axis["f3"] ** 4, "f4": per_axis["f4"] ** 4,
               "f2": sum(v <= min(all_f2) * (1 + 1e-9) for v in all_f2)}
    assert per_axis == {"f1": 2, "f3": 3, "f4": 2}
    assert targets == {"f1": 8, "f2": 1, "f3": 81, "f4": 16}
    bits = {fid: 8 * FUNCS[fid][2] for fid in FUNCS}
    assert bits == {"f1": 24, "f2": 16, "f3": 32, "f4": 32}
    for fid in ("f3", "f1", "f2", "f4"):
        print(f"  {names[fid]}: {targets[fid]} optimal strings of {bits[fid]} bits")
    # F5 at the center of a hole is a little below the hole's index.
    assert all(f5(HOLES[j - 1]) < j for j in range(1, 26)) and round(f5(HOLES[0]), 3) == 0.998


if __name__ == "__main__":
    main()
    reference_pass()
