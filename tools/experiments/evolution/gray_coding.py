"""Standard binary versus reflected Gray coding in the same GA, on De Jong's F1 and F2.

Article: binary-encoding-and-gray-codes.

Part 1. Hamming cliffs on the 8-bit grid of [-5.12, 5.12]. Prints the codes on either side of
the origin under both codings, the decoded values, and the Hamming distance between them;
and, over all 255 pairs of adjacent integers k, k+1 on an 8-bit grid, the distribution of the
Hamming distance between their codes.

Part 2. The GA experiment. The functions (both minimized):
  F1 sphere      x1^2 + x2^2 + x3^2,                x_i in [-5.12, 5.12]
  F2 Rosenbrock  100 (x1^2 - x2)^2 + (1 - x1)^2,    x_i in [-2.048, 2.048]
The GA is the CSC 742 second-assignment GA (the same operators as dejong_ga.py), with only
the genotype-to-integer step changed:
- each variable is b bits (b = 8 or 16), most significant bit first. Standard binary reads
  the integer k directly; Gray coding reads the bits as a reflected Gray code g and converts
  it to k (b_1 = g_1, b_i = b_{i-1} XOR g_i). Then x = L + (U - L) k / (2^b - 1);
- initial bits uniform; population 20; generational replacement with no elitism; the best
  individual ever evaluated is reported;
- roulette-wheel selection on 1 / (f + 1) (f >= 0 here, so no shift is needed);
- two parents per pair, each chosen by its own spin; two-point crossover with probability
  0.9 (cut points randint(1, L-2) and randint(p1+1, L-1)); bit-flip mutation with
  probability 1/L per bit, L = n * b.
Budgets: 50 generations (the assignment's, 1,000 evaluations) and 500 generations (10,000).
Each of the 2 x 2 x 2 x 2 settings is run with seeds 0..29, one random.Random(seed) per run;
the standard-binary runs at 50 generations therefore repeat dejong_ga.py's f1 and f2 runs.

Part 3. The same comparison for a (1+1) EA, which isolates the effect of the coding on
mutation: one string, initial bits uniform; each step flips every bit independently with
probability 1/L and keeps the child if its value is no worse. Budgets 1,000 and 10,000
evaluations (counting the initial string), seeds 0..29, one random.Random(seed) per run.

Reported in Parts 2 and 3: median [Q1, Q3] of the best value found, and the Vargha-Delaney A
statistic (probability that a random Gray run ends lower than a random binary run, ties
counted 1/2).
For F1 in Part 3, also the number of runs that reached the best value on the grid,
n * (step / 2)^2.

Run: python tools/experiments/evolution/gray_coding.py
"""
import random
from itertools import product

import numpy as np

POP, PC, RUNS = 20, 0.9, 30


def f1(x):
    return sum(v * v for v in x)


def f2(x):
    return 100 * (x[0] ** 2 - x[1]) ** 2 + (1 - x[0]) ** 2


FUNCS = {
    "F1": ("sphere", f1, 3, (-5.12, 5.12)),
    "F2": ("Rosenbrock", f2, 2, (-2.048, 2.048)),
}


def to_gray(k):
    return k ^ (k >> 1)


def from_gray(g):
    k = 0
    while g:
        k ^= g
        g >>= 1
    return k


def bits_to_int(bits, gray):
    k = 0
    if gray:
        prev = 0
        for g in bits:
            prev ^= g          # b_i = b_{i-1} XOR g_i
            k = 2 * k + prev
    else:
        for b in bits:
            k = 2 * k + b
    return k


def decode(chrom, n, bits, lo, hi, gray):
    return [lo + (hi - lo) * bits_to_int(chrom[i * bits:(i + 1) * bits], gray) / (2 ** bits - 1)
            for i in range(n)]


def spin(pop, probs, rng):
    r, c = rng.random(), 0.0
    for ind, p in zip(pop, probs):
        c += p
        if r <= c:
            return ind[:]
    return pop[-1][:]


def run(fid, bits, gray, gens, seed):
    _, func, n, (lo, hi) = FUNCS[fid]
    rng = random.Random(seed)
    L = n * bits
    pop = [[rng.randint(0, 1) for _ in range(L)] for _ in range(POP)]
    best_f = float("inf")
    for _ in range(gens):
        fits = [func(decode(c, n, bits, lo, hi, gray)) for c in pop]
        best_f = min(best_f, min(fits))
        t = [1.0 / (f + 1.0) for f in fits]
        s = sum(t)
        probs = [v / s for v in t]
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
    return best_f


def a12(xs, ys):
    """P(x < y) + 0.5 P(x = y) for x from xs, y from ys (lower is better)."""
    wins = sum((x < y) + 0.5 * (x == y) for x, y in product(xs, ys))
    return wins / (len(xs) * len(ys))


def code(k, bits, gray):
    return format(to_gray(k) if gray else k, f"0{bits}b")


def hamming(a, b):
    return bin(a ^ b).count("1")


def part1():
    print("Part 1. Hamming cliffs, 8 bits on [-5.12, 5.12]")
    lo, hi, bits = -5.12, 5.12, 8
    eps = (hi - lo) / (2 ** bits - 1)
    print(f"  step = 10.24 / 255 = {eps:.6f}")
    for k in (127, 128):
        print(f"  k = {k}: x = {lo + k * eps:+.6f}, binary {code(k, bits, False)}, "
              f"Gray {code(k, bits, True)}")
    print(f"  Hamming distance 127 -> 128: binary {hamming(127, 128)}, "
          f"Gray {hamming(to_gray(127), to_gray(128))}")
    dist = {}
    for k in range(2 ** bits - 1):
        d = hamming(k, k + 1)
        dist[d] = dist.get(d, 0) + 1
    print("  binary, adjacent integers k, k+1 (255 pairs): Hamming distance -> count",
          dict(sorted(dist.items())))
    gd = {hamming(to_gray(k), to_gray(k + 1)) for k in range(2 ** bits - 1)}
    print("  Gray, adjacent integers: distances", sorted(gd))
    assert all(from_gray(to_gray(k)) == k for k in range(2 ** 16))
    for k in range(2 ** bits):
        g = [int(c) for c in code(k, bits, True)]
        assert bits_to_int(g, True) == k
    # integers one bit flip away from 0111 1111 (127), under each coding
    nb_bin = sorted(127 ^ (1 << i) for i in range(bits))
    nb_gray = sorted(from_gray(to_gray(127) ^ (1 << i)) for i in range(bits))
    print("  integers one bit flip from k = 127: binary", nb_bin)
    print("                                      Gray  ", nb_gray)
    print("\n  Local minima of F2 on the 8-bit grid (65,536 points; a point whose value is")
    print("  strictly below that of every neighbor):")
    print(f"    one-bit-flip neighbors, binary: {local_minima_f2(8, 'binary')}")
    print(f"    one-bit-flip neighbors, Gray:   {local_minima_f2(8, 'gray')}")
    print(f"    grid neighbors k +/- 1 in each variable: {local_minima_f2(8, 'grid')}")


def local_minima_f2(bits, nbhd):
    """Count strict local minima of F2 on the b-bit grid under one neighborhood."""
    lo, hi = FUNCS["F2"][3]
    N = 2 ** bits
    codes = np.arange(N)
    ks = np.array([from_gray(c) for c in codes]) if nbhd == "gray" else codes
    xs = lo + (hi - lo) * ks / (N - 1)          # value of each code (or grid index)
    F = 100 * (xs[:, None] ** 2 - xs[None, :]) ** 2 + (1 - xs[:, None]) ** 2
    is_min = np.ones_like(F, dtype=bool)
    if nbhd == "grid":
        for d in (-1, 1):
            idx = codes + d
            ok = (idx >= 0) & (idx < N)
            nb1 = np.full_like(F, np.inf)
            nb1[ok, :] = F[idx[ok], :]
            nb2 = np.full_like(F, np.inf)
            nb2[:, ok] = F[:, idx[ok]]
            is_min &= (F < nb1) & (F < nb2)
    else:
        for i in range(bits):
            idx = codes ^ (1 << i)
            is_min &= (F < F[idx, :]) & (F < F[:, idx])
    return int(is_min.sum())


def fmt(v):
    return f"{v:.3g}"


def part2():
    print(f"\nPart 2. Population {POP}, pc {PC}, pm 1/L, {RUNS} seeds (0..{RUNS - 1})")
    for gens in (50, 500):
        print(f"\n{gens} generations ({gens * POP:,} evaluations)")
        for fid, (name, _, n, _) in FUNCS.items():
            for bits in (8, 16):
                res = {}
                for gray in (False, True):
                    res[gray] = [run(fid, bits, gray, gens, s) for s in range(RUNS)]
                parts = []
                for gray in (False, True):
                    q1, med, q3 = np.percentile(res[gray], [25, 50, 75])
                    parts.append(f"{'Gray' if gray else 'binary'} {fmt(med)} [{fmt(q1)}, {fmt(q3)}]")
                print(f"  {fid} {name:<10} {bits:>2}-bit: " + "; ".join(parts)
                      + f"; A(Gray lower) = {a12(res[True], res[False]):.2f}")


def one_plus_one(fid, bits, gray, evals, seed):
    _, func, n, (lo, hi) = FUNCS[fid]
    rng = random.Random(seed)
    L = n * bits
    x = [rng.randint(0, 1) for _ in range(L)]
    fx = func(decode(x, n, bits, lo, hi, gray))
    for _ in range(evals - 1):
        y = [1 - b if rng.random() < 1.0 / L else b for b in x]
        fy = func(decode(y, n, bits, lo, hi, gray))
        if fy <= fx:
            x, fx = y, fy
    return fx


def part3():
    print(f"\nPart 3. (1+1) EA, pm 1/L, {RUNS} seeds (0..{RUNS - 1})")
    for evals in (1000, 10000):
        print(f"\n{evals:,} evaluations")
        for fid, (name, _, n, _) in FUNCS.items():
            for bits in (8, 16):
                res = {gray: [one_plus_one(fid, bits, gray, evals, s) for s in range(RUNS)]
                       for gray in (False, True)}
                parts = []
                for gray in (False, True):
                    q1, med, q3 = np.percentile(res[gray], [25, 50, 75])
                    parts.append(f"{'Gray' if gray else 'binary'} {fmt(med)} [{fmt(q1)}, {fmt(q3)}]")
                line = (f"  {fid} {name:<10} {bits:>2}-bit: " + "; ".join(parts)
                        + f"; A(Gray lower) = {a12(res[True], res[False]):.2f}")
                if fid == "F1":
                    lo, hi = FUNCS[fid][3]
                    floor = n * ((hi - lo) / (2 ** bits - 1) / 2) ** 2
                    at = {g: sum(v <= floor * (1 + 1e-9) for v in res[g]) for g in res}
                    line += f"; runs at the grid's best value: binary {at[False]}, Gray {at[True]}"
                print(line)


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    import math
    # Precision on [-5.12, 5.12]: ten bits fall just short of 0.01; bits needed for 0.01 and 0.001.
    assert 10.24 / 1023 > 0.01 and round(10.24 / 1023, 5) == 0.01001
    need = lambda eps: math.ceil(math.log2(10.24 / eps + 1))
    assert need(0.01) == 11 and need(0.001) == 14
    # The smallest n whose step (U - L)/(2^n - 1) is at most the target, found by search.
    smallest = lambda eps: next(n for n in range(1, 40) if 10.24 / (2 ** n - 1) <= eps)
    assert smallest(0.01) == 11 and smallest(0.001) == 14
    print(f"  bits for precision 0.01: {need(0.01)}; for 0.001: {need(0.001)}")
    # Adjacent integers on 8 bits: 2^(8-j) pairs differ in j bits, j = 1..8; they total 255.
    dist = {}
    for k in range(255):
        dist[hamming(k, k + 1)] = dist.get(hamming(k, k + 1), 0) + 1
    assert dist == {j: 2 ** (8 - j) for j in range(1, 9)} and sum(dist.values()) == 255
    # The number of bits that change is one more than the number of trailing ones of k.
    for k in range(255):
        trailing = len(format(k, "08b")) - len(format(k, "08b").rstrip("1"))
        assert hamming(k, k + 1) == trailing + 1
    # The reflected construction and the formula k ^ (k >> 1) give the same list, n = 1..12;
    # consecutive entries, and the last and first, differ in one bit.
    lst = ["0", "1"]
    for n in range(1, 13):
        if n > 1:
            lst = ["0" + s for s in lst] + ["1" + s for s in reversed(lst)]
        assert lst == [format(to_gray(k), f"0{n}b") for k in range(2 ** n)]
        vals = [int(s, 2) for s in lst]
        assert all(hamming(vals[i], vals[(i + 1) % len(vals)]) == 1 for i in range(len(vals)))
    print("  reflected construction == k ^ (k >> 1) for n = 1..12; every step, and the wrap, is one bit")
    # The second case of the proof: for k >= 2^(n-1), Gray(k) is 1 followed by the (n-1)-bit code of 2^n - 1 - k.
    for n in range(2, 11):
        for k in range(2 ** (n - 1), 2 ** n):
            assert format(to_gray(k), f"0{n}b") == "1" + format(to_gray(2 ** n - 1 - k), f"0{n - 1}b")
    # One variable of the sphere on the 8-bit grid of [-5.12, 5.12] under standard binary:
    # the strings that no single bit flip improves are exactly 127 and 128.
    eps = 10.24 / 255
    val = lambda k: (-5.12 + k * eps) ** 2
    stuck = [k for k in range(256) if all(val(k ^ (1 << i)) >= val(k) for i in range(8))]
    assert stuck == [127, 128]
    # Under Gray coding the same two points, and only they, have no improving flip, so the
    # count of local minima does not tell the two codes apart on the sphere.
    stuck_gray = [k for k in range(256)
                  if all(val(from_gray(to_gray(k) ^ (1 << i))) >= val(k) for i in range(8))]
    assert stuck_gray == [127, 128]
    print(f"  x^2 on the 8-bit grid: no improving flip from k in {stuck} (binary), {stuck_gray} (Gray)")
    # 5-bit example: steepest descent on (k - 15)^2. Ties between neighbors are broken toward
    # the lower-order bit (low_first) or, for comparison, toward the higher-order bit.
    def descend(k, gray, low_first=True):
        f = lambda v: (v - 15) ** 2
        path = [k]
        while True:
            order = range(5) if low_first else range(4, -1, -1)
            if gray:
                nb = [from_gray(to_gray(k) ^ (1 << i)) for i in order]
            else:
                nb = [k ^ (1 << i) for i in order]
            best = min(nb, key=f)          # min keeps the first of equal values
            if f(best) >= f(k):
                return path
            k = best
            path.append(k)
    for low_first in (True, False):        # the counts in the table hold under either rule
        ends_bin = [descend(k, False, low_first)[-1] for k in range(32)]
        ends_gray = [descend(k, True, low_first)[-1] for k in range(32)]
        assert ends_bin.count(15) == 17 and ends_bin.count(16) == 15 and ends_gray.count(15) == 32
    ends_bin = [descend(k, False)[-1] for k in range(32)]
    assert [k for k in range(32) if ends_bin[k] == 16] == [0, 1, 2] + list(range(16, 28))
    other = [descend(k, False, False)[-1] for k in range(32)]
    assert [k for k in range(32) if other[k] == 16] == [0, 1, 2, 3] + list(range(16, 27))
    assert descend(24, False) == [24, 16]
    nb24 = [from_gray(to_gray(24) ^ (1 << i)) for i in range(5)]               # Gray neighbors of 24
    low = min((v - 15) ** 2 for v in nb24)
    assert low == 64 and sorted(v for v in nb24 if (v - 15) ** 2 == low) == [7, 23]   # 23 and 7 tie
    assert descend(24, True) == [24, 23, 16, 15] and descend(24, True, False) == [24, 7, 8, 15]
    print(f"  steepest descent on (k - 15)^2, ties to the lower-order bit: binary reaches 15 from "
          f"{ends_bin.count(15)} starts and 16 from 0-2 and 16-27; Gray reaches 15 from all 32; "
          f"from 24 under Gray the path is {descend(24, True)} (other tie rule: {descend(24, True, False)})")


if __name__ == "__main__":
    part1()
    part2()
    part3()
    reference_pass()
