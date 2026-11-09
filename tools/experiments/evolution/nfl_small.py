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
