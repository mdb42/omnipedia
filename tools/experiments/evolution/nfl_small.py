"""The No Free Lunch theorem small enough to check by eye, and the bijection behind it.

Article: no-free-lunch-theorems.

1. X = {p, q, r}, Y = {0, 1}: all 2^3 = 8 functions. Algorithm F evaluates p, q, r in that
   order. Algorithm A evaluates q first; if f(q) = 1 it evaluates r and then p, otherwise p
   and then r. For each function, the sequence of values each algorithm observes.
2. The bijection: for any deterministic non-revisiting algorithm that runs to the end, the map
   from a function to the full sequence of values it observes is one to one, so each of the
   |Y|^|X| sequences occurs exactly once. Checked for the three algorithms of nfl_check.py
   over all 6,561 functions on three bits.
3. Expected evaluations to find one of k marked points among n, in uniformly random order:
   (n + 1)/(k + 1), checked by enumerating all orders for n = 8, k = 1..3.
Run: python tools/experiments/evolution/nfl_small.py
"""
from collections import Counter
from fractions import Fraction
from itertools import combinations, product

import nfl_check as nc

POINTS = "pqr"


def run_fixed(f):
    return [("p", f["p"]), ("q", f["q"]), ("r", f["r"])]


def run_adaptive(f):
    order = ["q", "r", "p"] if f["q"] == 1 else ["q", "p", "r"]
    return [(x, f[x]) for x in order]


def fmt(run):
    return " ".join(f"{x}={v}" for x, v in run)


if __name__ == "__main__":
    print("1. All 8 functions on {p, q, r} -> {0, 1}")
    seqs_f, seqs_a = [], []
    for vals in product((0, 1), repeat=3):
        f = dict(zip(POINTS, vals))
        rf, ra = run_fixed(f), run_adaptive(f)
        sf = "".join(str(v) for _, v in rf)
        sa = "".join(str(v) for _, v in ra)
        seqs_f.append(sf)
        seqs_a.append(sa)
        print(f"  f(p)f(q)f(r) = {''.join(map(str, vals))}   F: {fmt(rf)} -> {sf}   A: {fmt(ra)} -> {sa}")
    print(f"  F's sequences: {sorted(seqs_f)}")
    print(f"  A's sequences: {sorted(seqs_a)}")
    print(f"  same multiset: {Counter(seqs_f) == Counter(seqs_a)}")
    for m in (1, 2, 3):
        bf = sum(max(map(int, s[:m])) for s in seqs_f)
        ba = sum(max(map(int, s[:m])) for s in seqs_a)
        print(f"  functions on which the best of the first {m} values is 1: F {bf}, A {ba}")
    # where A and F differ
    diff = [(''.join(map(str, v)), a, b) for v, a, b in
            zip(product((0, 1), repeat=3), seqs_f, seqs_a) if a != b]
    print(f"  functions on which the two sequences differ: {diff}")

    print("\n2. Bijection check on 6,561 functions")
    for name, run in (("fixed order", nc.run_fixed), ("hill climber", nc.run_hill),
                      ("hill descender", lambda f: nc.run_hill(f, -1))):
        seqs = [run(f) for f in nc.ALL]
        print(f"  {name}: distinct full sequences {len(set(seqs))} of {len(seqs)}")

    print("\n3. Evaluations to the first of k marked points among n = 8, all placements")
    n = 8
    for k in (1, 2, 3):
        firsts = [min(c) + 1 for c in combinations(range(n), k)]
        mean = Fraction(sum(firsts), len(firsts))
        print(f"  k={k}: mean {mean} = {float(mean):.4f}; (n+1)/(k+1) = {Fraction(n + 1, k + 1)}")

    print('\n== Reference pass (Nov 2026)')
    from math import factorial
    # Step 4 of the counting proof: every sequence of m first values occurs for |Y|^(|X|-m) functions,
    # for each of the three algorithms on the three-bit space (|X| = 8, |Y| = 3).
    for name, run in (("fixed order", nc.run_fixed), ("hill climber", nc.run_hill),
                      ("hill descender", lambda f: nc.run_hill(f, -1))):
        seqs = [tuple(run(f)) for f in nc.ALL]
        assert len(seqs) == 3 ** 8 == 6561 and len(set(seqs)) == 6561
        for m in range(1, 9):
            counts = Counter(s[:m] for s in seqs)
            assert len(counts) == 3 ** m and set(counts.values()) == {3 ** (8 - m)}, (name, m)
    print("  each prefix of m values occurs for 3^(8-m) functions, m = 1..8, for all three algorithms")
    # A stochastic algorithm as a mixture: A with probability 1/3, F with probability 2/3, on {p,q,r}.
    mix = Counter()
    for s in seqs_f:
        mix[s] += Fraction(2, 3)
    for s in seqs_a:
        mix[s] += Fraction(1, 3)
    assert set(mix.values()) == {Fraction(1)} and len(mix) == 8
    # Same histogram <=> one is a permutation of the other: the class with 2 once, 1 twice, 0 five times.
    cls = [f for f in product((0, 1, 2), repeat=8) if (f.count(2), f.count(1), f.count(0)) == (1, 2, 5)]
    assert len(cls) == factorial(8) // (factorial(1) * factorial(2) * factorial(5)) == 168
    print(f"  functions taking 2 once, 1 twice, 0 five times: {len(cls)}")
    # The k + 1 gaps left by k marked points among n have the same mean size, (n - k)/(k + 1).
    for k in (1, 2, 3):
        placements = list(combinations(range(n), k))
        sums = [Fraction(0)] * (k + 1)
        for c in placements:
            edges = (-1,) + c + (n,)
            for g in range(k + 1):
                sums[g] += edges[g + 1] - edges[g] - 1
        means = [x / len(placements) for x in sums]
        assert set(means) == {Fraction(n - k, k + 1)}, means
        # the first optimum is reached after the whole first gap plus one evaluation
        first_hit = Fraction(sum(min(c) + 1 for c in placements), len(placements))
        assert first_hit == means[0] + 1 == Fraction(n + 1, k + 1)
        print(f"  k={k}: mean size of each of the {k + 1} gaps = {means[0]}")
    print("  all reference-pass assertions hold")
