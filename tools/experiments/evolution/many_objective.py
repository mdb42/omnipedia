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


if __name__ == "__main__":
    main()
