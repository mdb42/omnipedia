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

    print('\n== Reference pass (Nov 2026)')
    from math import log
    # Example (children with no flip): the four probabilities, to three decimals.
    d8 = flips_dist(8, 1 / 8)
    assert abs(d8[2] - comb(8, 2) * (1 / 8) ** 2 * (7 / 8) ** 6) < 1e-15
    shown = [round(d8[0], 3), round(d8[1], 3), round(d8[2], 3), round(1 - d8[0] - d8[1] - d8[2], 3)]
    assert shown == [0.344, 0.393, 0.196, 0.067], shown
    print(f"  8 bits at 1/8: P(0), P(1), P(2), P(3 or more) = {shown}")
    # Example (random search on the same problem): mean of a geometric distribution with p = 1/256.
    strings8 = ["".join(bits) for bits in product("01", repeat=8)]
    assert len(strings8) == 256 and sum(fitness(s) == 8 for s in strings8) == 1
    p = Fraction(1, len(strings8))
    mean = sum(k * float(p) * float(1 - p) ** (k - 1) for k in range(1, 20000))
    assert abs(mean - 256) < 1e-6, mean
    print(f"  random search on 8 bits: mean draws to the first success = {mean:.3f}")
    # The bound i/(eL): (1 - 1/L)^(L-1) >= 1/e, by ln(1 + 1/(L-1)) <= 1/(L-1).
    for L in range(2, 2001):
        assert log(1 + 1 / (L - 1)) <= 1 / (L - 1)
        assert (1 - 1 / L) ** (L - 1) >= 1 / e
    L = 50
    for i in range(1, L + 1):
        assert i * (1 / L) * (1 - 1 / L) ** (L - 1) >= i / (e * L)
    assert round(1 / (50 * e), 4) == 0.0074 and round(50 * e) == 136
    print(f"  L = 50, one zero left: bound 1/(50e) = {1 / (50 * e):.4f}, wait at most 50e = {50 * e:.1f}")
    # A mutation improves a OneMax string only if it flips more zeros than ones (all pairs, L = 6).
    for x, y in product(range(64), repeat=2):
        gained = bin(~x & y & 63).count("1")          # zeros of x that the mutation turned into ones
        lost = bin(x & ~y & 63).count("1")
        assert (bin(y).count("1") > bin(x).count("1")) == (gained > lost)
    # Review (Nov 2026). Variation without selection is a blind random walk, not random search.
    # Exact, by enumerating the 256 mutation masks of an 8-bit parent at p_m = 1/8:
    #   a child differs from its parent in 1 bit on average, where two independent uniform strings
    #   differ in 4; and the child's expected fitness is pulled toward 4, whatever the parent's fitness.
    pm = Fraction(1, 8)
    masks = [(m, pm ** bin(m).count("1") * (1 - pm) ** (8 - bin(m).count("1"))) for m in range(256)]
    assert sum(w for _, w in masks) == 1
    step = sum(w * bin(m).count("1") for m, w in masks)
    indep = Fraction(sum(bin(a ^ b).count("1") for a in range(256) for b in range(256)), 256 * 256)
    assert step == 1 and indep == 4
    drift = {}
    for name, s in POP:
        x = int(s, 2)
        drift[name] = sum(w * bin(x ^ m).count("1") for m, w in masks)
        k = fitness(s)
        assert drift[name] == k * (1 - pm) + (8 - k) * pm
        assert abs(drift[name] - 4) < abs(k - 4) or k == 4
    print(f"  mutation only: mean Hamming distance child to parent = {step} (independent draws: {indep}); "
          f"expected child fitness for A, B, C, D = {[float(v) for v in drift.values()]}")
    print("  all reference-pass assertions hold")
