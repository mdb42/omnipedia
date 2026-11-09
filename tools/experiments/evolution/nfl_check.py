"""Exhaustive check of the No Free Lunch theorem on a tiny search space.

Article: no-free-lunch-theorems.

Search space X = {0,1}^3 (8 points, numbered 0..7), values Y = {0, 1, 2}, maximization.
There are 3^8 = 6,561 functions f: X -> Y, and every one is enumerated.

Two deterministic, non-revisiting algorithms:
  A (fixed order): evaluates 0, 1, 2, ..., 7.
  B (adaptive hill climber): starts at 7. Next it evaluates the lowest-numbered unvisited
    Hamming neighbor of the best point seen so far (the earliest one, if tied); if that point
    has no unvisited neighbor, the lowest-numbered unvisited point.
  C (hill descender): as B, but it follows the worst point seen so far.

For each algorithm and each f we record the sequence of values it observes. Performance
measures: the best value after m evaluations, and the number of evaluations until a point with
value max(f) is found.

1. Over all 6,561 functions: the multisets of value sequences, and so every performance
   histogram, are identical (Wolpert and Macready 1997).
2. A set closed under permutation (all functions whose values are a permutation of
   [0,0,0,0,0,1,1,2]): identical again (Schumacher, Vose and Whitley 2001).
3. A set not closed under permutation (smooth functions: Hamming neighbors differ by at most 1):
   the histograms differ.
4. The number of subsets closed under permutation (Igel and Toussaint 2003).
Run: python tools/experiments/evolution/nfl_check.py
"""
import itertools
import math
from collections import Counter

N_BITS, VALUES = 3, (0, 1, 2)
X = range(2 ** N_BITS)
NEIGHBORS = {x: [x ^ (1 << i) for i in range(N_BITS)] for x in X}
ALL = list(itertools.product(VALUES, repeat=len(X)))  # f[x] is the value at point x


def run_fixed(f):
    return tuple(f[x] for x in X)


def run_hill(f, sign=1):
    """sign=1: hill climber (B). sign=-1: hill descender (C), which follows the worst point."""
    seen, seq, best = [7], [f[7]], 7
    while len(seen) < len(X):
        cand = [y for y in sorted(NEIGHBORS[best]) if y not in seen]
        nxt = cand[0] if cand else min(y for y in X if y not in seen)
        seen.append(nxt)
        seq.append(f[nxt])
        if sign * f[nxt] > sign * f[best]:
            best = nxt
    return tuple(seq)


def best_after(seq, m):
    return max(seq[:m])


def evals_to_max(seq):
    return seq.index(max(seq)) + 1


def is_cup(functions):
    """Closed under permutation iff it is a union of whole histogram classes."""
    present = Counter(tuple(sorted(f)) for f in functions)
    for hist, count in present.items():
        class_size = math.factorial(len(hist))
        for v in set(hist):
            class_size //= math.factorial(hist.count(v))
        if count != class_size:
            return False
    return True


def compare(name, functions):
    seq_a = [run_fixed(f) for f in functions]
    seq_b = [run_hill(f) for f in functions]
    print(f"\n{name}: {len(functions)} functions, closed under permutation: {is_cup(functions)}")
    print(f"  identical multisets of full value sequences: {Counter(seq_a) == Counter(seq_b)}")
    print("  m  best-after-m histogram A (count of 0/1/2)    B                     mean A  mean B")
    for m in range(1, len(X) + 1):
        ha = Counter(best_after(s, m) for s in seq_a)
        hb = Counter(best_after(s, m) for s in seq_b)
        ma = sum(best_after(s, m) for s in seq_a) / len(functions)
        mb = sum(best_after(s, m) for s in seq_b) / len(functions)
        fmt = lambda h: "/".join(f"{h[v]}" for v in VALUES)
        print(f"  {m}  {fmt(ha):>22}  {fmt(hb):>22}  {ma:6.3f}  {mb:6.3f}")
    ea = [evals_to_max(s) for s in seq_a]
    eb = [evals_to_max(s) for s in seq_b]
    print(f"  evaluations to find a maximum: mean A {sum(ea) / len(ea):.3f}, mean B {sum(eb) / len(eb):.3f}")
    print(f"    histogram A {dict(sorted(Counter(ea).items()))}")
    print(f"    histogram B {dict(sorted(Counter(eb).items()))}")
    seq_c = [run_hill(f, -1) for f in functions]
    ec = [evals_to_max(s) for s in seq_c]
    print(f"  C (hill descender): identical to A: {Counter(seq_a) == Counter(seq_c)}; mean best after"
          f" m=3,4,5: " + ", ".join(f"{sum(best_after(s, m) for s in seq_c) / len(functions):.3f}"
                                   for m in (3, 4, 5))
          + f"; evaluations to find a maximum: mean {sum(ec) / len(ec):.3f}")


def smooth(f):
    return all(abs(f[x] - f[y]) <= 1 for x in X for y in NEIGHBORS[x])


if __name__ == "__main__":
    compare("All functions", ALL)
    compare("Permutations of [0,0,0,0,0,1,1,2]",
            [f for f in ALL if sorted(f) == [0, 0, 0, 0, 0, 1, 1, 2]])
    compare("Smooth functions (neighbors differ by at most 1)", [f for f in ALL if smooth(f)])
    classes = math.comb(len(X) + len(VALUES) - 1, len(X))
    print(f"\nHistogram classes (permutation orbits): {classes}")
    print(f"Non-empty subsets closed under permutation: 2^{classes} - 1 = {2 ** classes - 1:,}")
    print(f"All non-empty subsets: 2^{len(ALL)} - 1; fraction closed under permutation about "
          f"10^{(classes - len(ALL)) * math.log10(2):.0f}")
