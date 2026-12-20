"""Cosines and distances between random directions in many dimensions
(/library/cosine-similarity, section "Cosines of random directions in many dimensions").

Proposition checked: if u is uniform on the unit sphere of R^m and v is a fixed unit vector,
the cosine u . v has mean 0 and variance exactly 1/m. The simulation draws uniform directions
by normalizing vectors of independent standard normal coordinates.

1. For m = 2, 6, 100, 1,000 and 10,000: the standard deviation of 20,000 cosines with a fixed
   direction, in each of 30 seeded runs (seeds 790 .. 819); median and quartiles over runs,
   beside 1 / sqrt(m).
2. For the same m: 1,000 random unit vectors and one random unit query; the ratio of the
   largest to the smallest Euclidean distance from the query, median and quartiles over the
   30 runs. Beyer, Goldstein, Ramakrishnan and Shaft (1999) prove that this ratio tends to 1
   under a condition on the variance of the distances; here it is only measured.

Run:  python high_dimensions.py      (about a minute)
"""
import math
import statistics

import numpy as np

DIMS = (2, 6, 100, 1_000, 10_000)
SEEDS = range(790, 820)


def unit(rng, n, m):
    x = rng.standard_normal((n, m))
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def quartiles(xs):
    q = statistics.quantiles(xs, n=4)
    return q[1], q[0], q[2]


def main():
    print('== Reference pass (Nov 2026)')
    print('m | 1/sqrt(m) | sd of cosine: median [quartiles] | max/min distance: median [quartiles]')
    out = {}
    for m in DIMS:
        sds, ratios, big = [], [], []
        for seed in SEEDS:
            rng = np.random.default_rng(seed)
            v = unit(rng, 1, m)[0]
            n = 20_000 if m <= 1_000 else 2_000
            cos = np.concatenate([unit(rng, 2_000, m) @ v for _ in range(n // 2_000)])
            sds.append(float(np.sqrt(np.mean(cos ** 2))))          # the mean is 0, so this is the sd
            big.append(float(np.mean(np.abs(cos) >= 0.1)))         # for the Chebyshev bound
            pts = unit(rng, 1_000, m)
            q = unit(rng, 1, m)[0]
            dist = np.linalg.norm(pts - q, axis=1)
            assert np.allclose(dist ** 2, 2 * (1 - pts @ q))        # the proposition on unit vectors
            ratios.append(float(dist.max() / dist.min()))
        sd, r = quartiles(sds), quartiles(ratios)
        out[m] = (sd, r, max(big))
        print(f'{m:6d} | {1 / math.sqrt(m):.4f} | {sd[0]:.4f} [{sd[1]:.4f}, {sd[2]:.4f}] | '
              f'{r[0]:.2f} [{r[1]:.2f}, {r[2]:.2f}]')
        assert abs(sd[0] * math.sqrt(m) - 1) < 0.02, (m, sd)
    # the values printed in the article
    assert [f'{out[m][0][0]:.3f}' for m in DIMS] == SD_EXPECTED, [f'{out[m][0][0]:.3f}' for m in DIMS]
    assert [f'{out[m][1][0]:.2f}' for m in DIMS[1:]] == RATIO_EXPECTED, [f'{out[m][1][0]:.2f}' for m in DIMS[1:]]
    assert 100 < out[2][1][0] < 1000            # m = 2: "in the hundreds", not tabulated
    got = [f'{out[m][1][1]:.2f} {out[m][1][2]:.2f}' for m in DIMS[1:]]
    assert got == RATIO_QUARTILES_EXPECTED, got
    # Chebyshev: P(|cos| >= e) <= 1 / (m e^2). The largest observed share over the 30 runs
    # must respect the bound (it is far below it: the bound is not tight).
    for m, e in ((1_000, 0.1), (10_000, 0.1)):
        bound = 1 / (m * e * e)
        print(f'Chebyshev bound, m = {m}: P(|cos| >= {e}) <= {bound:.3f}; largest observed share {out[m][2]:.5f}')
        assert f'{bound:.2f}' == {1_000: '0.10', 10_000: '0.01'}[m] and out[m][2] <= bound
    # the largest observed shares printed on the page: 0.002 (m = 1,000) and none (m = 10,000)
    assert f'{out[1_000][2]:.3f}' == '0.002' and out[10_000][2] == 0, (out[1_000][2], out[10_000][2])
    # 1/sqrt(m) column of the page's table, and "a cosine of 0.3 is thirty standard deviations" at m = 10,000
    assert [f'{1 / math.sqrt(m):.3f}' for m in DIMS] == ['0.707', '0.408', '0.100', '0.032', '0.010']
    assert round(0.3 * math.sqrt(10_000)) == 30 and f'{0.3 / out[10_000][0][0]:.0f}' == '30'
    assert len(SEEDS) == 30   # 30 runs, seeds 790 to 819


SD_EXPECTED = ['0.706', '0.408', '0.100', '0.032', '0.010']
RATIO_EXPECTED = ['6.46', '1.39', '1.11', '1.03']        # m = 6, 100, 1,000, 10,000
RATIO_QUARTILES_EXPECTED = ['5.24 8.13', '1.37 1.43', '1.11 1.11', '1.03 1.03']

if __name__ == '__main__':
    main()
