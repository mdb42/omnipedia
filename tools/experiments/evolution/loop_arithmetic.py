"""Exact probabilities behind the hand-traced OneMax run.

Article: what-is-evolutionary-computation.

The initial population of the trace in onemax_loop.py (seed 4) is
    A 01011000 (3), B 01100110 (4), C 01001100 (3), D 11101100 (5).

1. Binary tournament with replacement, ties going to the individual drawn first (as in
   onemax_loop.tournament): the probability that each individual wins one tournament, by
   enumerating the 16 equally likely ordered draws, and the expected number of times each
   is chosen as a parent in one generation (4 tournaments: two crossovers, each giving two
   children). Compared with fitness-proportional selection, f_i / sum f.
2. Bit-flip mutation at p_m = 1/8 on 8 bits: the distribution of the number of flipped bits.
3. The same for p_m = 1/L with L = 50, and the limit (1 - 1/L)^L -> 1/e.
4. One-point crossover of two parents: which cut points can change anything.

Run: python tools/experiments/evolution/loop_arithmetic.py
"""
from fractions import Fraction
from itertools import product
from math import comb, e

POP = [("A", "01011000"), ("B", "01100110"), ("C", "01001100"), ("D", "11101100")]


def fitness(s):
    return s.count("1")


def tournament_probs(pop):
    fits = [fitness(s) for _, s in pop]
    n = len(pop)
    wins = [Fraction(0)] * n
    for i, j in product(range(n), repeat=2):
        winner = max([i, j], key=lambda k: fits[k])  # first drawn wins ties
        wins[winner] += Fraction(1, n * n)
    return wins


def flips_dist(L, p):
    return [comb(L, k) * p ** k * (1 - p) ** (L - k) for k in range(L + 1)]


if __name__ == "__main__":
    fits = [fitness(s) for _, s in POP]
    total = sum(fits)
    wins = tournament_probs(POP)
    print("1. Binary tournament on the initial population")
    for (name, s), f, w in zip(POP, fits, wins):
        print(f"  {name} {s} f={f}: P(win) = {w} = {float(w):.4f}; expected parents of 4: "
              f"{float(4 * w):.2f}; fitness-proportional: {f}/{total} = {f / total:.4f},"
              f" expected {4 * f / total:.2f}")
    print(f"  check: probabilities sum to {sum(wins)}")
    for L in (8, 50):
        d = flips_dist(L, 1 / L)
        print(f"\n2/3. Bit-flip mutation, L={L}, p_m=1/{L}: P(0 flips) = {d[0]:.4f}, "
              f"P(1) = {d[1]:.4f}, P(2) = {d[2]:.4f}, P(3 or more) = {1 - d[0] - d[1] - d[2]:.4f};"
              f" mean flips = {sum(k * q for k, q in enumerate(d)):.3f}")
    print(f"  limit of (1 - 1/L)^L: 1/e = {1 / e:.4f}")
    # 4. crossover: positions where the parents differ decide which cuts matter
    a, b = "11101100", "01001100"   # D and C, the first pair of generation 1
    diff = [i + 1 for i in range(8) if a[i] != b[i]]
    print(f"\n4. Parents {a} and {b} differ at positions {diff}; a cut after bit c changes "
          f"the children only if a differing position lies on each side of the cut, so the "
          f"cuts that do nothing are those after bit {max(diff)} or later "
          f"({8 - max(diff)} of 7 cuts) or before bit {min(diff)} ({min(diff) - 1} of 7 cuts)")
