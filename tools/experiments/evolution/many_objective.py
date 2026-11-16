"""Two facts behind many-objective optimization, computed.

Article: multi-objective-evolutionary-algorithms.

1. Dominance stops discriminating as objectives are added. For M = 2, 3, 5, 10 and 15
   objectives, draw N = 100 points uniformly at random from [0, 1]^M (minimization) and count
   how many are non-dominated, i.e. how many would share rank 1 in non-dominated sorting.
   30 seeded samples per M; median and interquartile range (25th to 75th percentile) of the
   non-dominated fraction, and the mean number of fronts.
   The simulated mean is checked against the exact expectation E(N, M) / N, where E(n, m) is
   the expected number of non-dominated points among n independent points with m independent
   continuous coordinates. Take the point with the largest first coordinate: it cannot
   dominate any other point, and it is non-dominated exactly when no other point is at least
   as good in coordinates 2..m, which by symmetry has probability E(n, m - 1) / n. Hence
       E(n, m) = E(n - 1, m) + E(n, m - 1) / n,   E(n, 1) = 1,   E(1, m) = 1.

2. Das and Dennis's structured reference points. With p divisions of each objective, the
   points w on the unit simplex (w_i >= 0, sum w_i = 1) whose coordinates are multiples of 1/p
   number H = C(M + p - 1, p). The script enumerates them for the settings used by Deb and
   Jain (2014) and checks the count, and counts the points that lie strictly inside the
   simplex (all w_i > 0), which is zero whenever p < M.

Run: python tools/experiments/evolution/many_objective.py
"""
from functools import lru_cache
from itertools import combinations
from math import comb

import numpy as np

N, RUNS = 100, 30


def nondominated_mask(F):
    le = np.all(F[:, None, :] <= F[None, :, :], axis=2)
    lt = np.any(F[:, None, :] < F[None, :, :], axis=2)
    dominated = (le & lt).any(axis=0)
    return ~dominated


def count_fronts(F):
    remaining = np.arange(len(F))
    fronts = 0
    while len(remaining):
        nd = nondominated_mask(F[remaining])
        remaining = remaining[~nd]
        fronts += 1
    return fronts


@lru_cache(maxsize=None)
def expected_maxima(n, m):
    """Expected number of non-dominated points among n i.i.d. points with m continuous,
    independent coordinates: E(n, m) = E(n-1, m) + E(n, m-1)/n."""
    if m == 1 or n == 1:
        return 1.0
    return expected_maxima(n - 1, m) + expected_maxima(n, m - 1) / n


def das_dennis(M, p):
    """All points of the unit simplex in R^M with coordinates that are multiples of 1/p
    (stars and bars: choose M - 1 bar positions among p + M - 1 slots)."""
    pts = []
    for bars in combinations(range(p + M - 1), M - 1):
        prev, w = -1, []
        for b in bars:
            w.append(b - prev - 1)
            prev = b
        w.append(p + M - 1 - prev - 1)
        pts.append(w)
    return np.array(pts) / p


def main():
    print(f"Non-dominated fraction of N = {N} uniform random points, {RUNS} samples per M")
    for M in [2, 3, 5, 10, 15]:
        fr, nf = [], []
        for seed in range(RUNS):
            F = np.random.default_rng(seed).random((N, M))
            fr.append(nondominated_mask(F).mean())
            nf.append(count_fronts(F))
        q1, med, q3 = np.percentile(fr, [25, 50, 75])
        print(f"  M = {M:2d}: median {med:.2f} (IQR {q1:.2f} to {q3:.2f}), "
              f"mean {np.mean(fr):.3f}, expected {expected_maxima(N, M) / N:.3f}; "
              f"mean number of fronts {np.mean(nf):.1f}")

    print("\nDas-Dennis reference points H = C(M + p - 1, p)")
    for M, p in [(2, 4), (3, 12), (5, 6), (10, 3), (10, 9)]:
        W = das_dennis(M, p)
        assert np.allclose(W.sum(axis=1), 1) and len(np.unique(W, axis=0)) == len(W)
        interior = int(np.all(W > 0, axis=1).sum())
        print(f"  M = {M:2d}, p = {p:2d}: enumerated {len(W):6d}, formula {comb(M + p - 1, p):6d}, "
              f"strictly interior {interior}")
    print("  M = 3, p = 2 points:", [tuple(float(v) for v in w) for w in das_dennis(3, 2)])


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    from fractions import Fraction
    from itertools import permutations, product
    # E(n, 2) is the harmonic number.
    for n in (1, 2, 5, 100):
        assert abs(expected_maxima(n, 2) - sum(1 / k for k in range(1, n + 1))) < 1e-12
    assert f"{expected_maxima(100, 2):.2f}" == "5.19" and f"{expected_maxima(100, 2) / 100:.3f}" == "0.052"

    # The recursion against exact enumeration: dominance depends only on the m rank orders,
    # each uniformly random and independent, so average over all tuples of m - 1 permutations
    # (the first order can be fixed as the identity by relabelling the points).
    def exact(n, m):
        total, count = Fraction(0), 0
        perms = list(permutations(range(n)))
        for orders in product(perms, repeat=m - 1):
            pts = [(i,) + tuple(o[i] for o in orders) for i in range(n)]
            nd = sum(1 for p in pts
                     if not any(all(a <= b for a, b in zip(q, p)) and q != p for q in pts))
            total += nd
            count += 1
        return total / count

    def rec(n, m):
        if m == 1 or n == 1:
            return Fraction(1)
        return rec(n - 1, m) + rec(n, m - 1) / n

    for n, m in [(2, 2), (3, 2), (4, 2), (5, 2), (2, 3), (3, 3), (4, 3), (3, 4)]:
        assert exact(n, m) == rec(n, m), (n, m)
        assert abs(float(rec(n, m)) - expected_maxima(n, m)) < 1e-12
    print("  recursion E(n, m) equals exact enumeration for (n, m) up to (5, 2), (4, 3), (3, 4)")
    # Reference-point counts quoted in the article, and the interior argument (p < M).
    assert [len(das_dennis(M, p)) for M, p in [(3, 12), (5, 6), (10, 3)]] == [91, 210, 220]
    for M, p in [(2, 4), (3, 2), (3, 12), (4, 5), (5, 6), (10, 3)]:
        assert len(das_dennis(M, p)) == comb(M + p - 1, p)
    for M, p in [(3, 2), (5, 3), (10, 3), (10, 9)]:
        assert int(np.all(das_dennis(M, p) > 0, axis=1).sum()) == 0
    assert int(np.all(das_dennis(3, 12) > 0, axis=1).sum()) == 55
    print("  all reference-pass assertions passed")


if __name__ == "__main__":
    main()
    reference_pass()
