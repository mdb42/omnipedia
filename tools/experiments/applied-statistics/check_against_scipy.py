"""Check statdata's t, F and chi-squared functions against scipy.

Run with a Python that has scipy (the experiment scripts themselves do not need it):
    python tools/experiments/applied-statistics/check_against_scipy.py
Prints the largest absolute differences; all should be below 1e-9, except the studentized
range (below 1e-7 for the CDF and 1e-6 for quantiles).
"""
import os
import sys

import scipy
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

print('scipy', scipy.__version__)
worst_q = worst_c = worst_x = 0.0
for df in [1, 2, 3, 4, 5, 9, 13, 23, 25, 29, 49, 99, 389, 1000]:
    for p in [0.5, 0.8, 0.9, 0.95, 0.975, 0.99, 0.995, 0.999, 0.05, 0.025]:
        worst_q = max(worst_q, abs(sd.t(p, df) - stats.t.ppf(p, df)))
    for x in [-6, -2.5, -1, -0.3, 0, 0.4, 1.3, 2.1, 4.06, 10]:
        worst_c = max(worst_c, abs(sd.t_cdf(x, df) - stats.t.cdf(x, df)))
    for x in [0.1, 1, df * 0.5, df, df * 1.5, df * 3]:
        worst_x = max(worst_x, abs(sd.chi2_cdf(x, df) - stats.chi2.cdf(x, df)))
print(f'max |t quantile diff| = {worst_q:.2e}')
print(f'max |t cdf diff|      = {worst_c:.2e}')
print(f'max |chi2 cdf diff|   = {worst_x:.2e}')
print(f'normal quantile 0.975: {sd.z(0.975):.12f} vs {stats.norm.ppf(0.975):.12f}')

worst_n = 0.0
for df in [1, 4, 9, 24, 49, 199]:
    for nc in [0.0, 0.5, 1.578, 2.8, 5.0]:
        for x in [-3, -1.5, 0, 1.2, 2.26, 4.0]:
            worst_n = max(worst_n, abs(sd.nct_cdf(x, df, nc) - stats.nct.cdf(x, df, nc)))
print(f'max |noncentral t cdf diff| = {worst_n:.2e}')
for d, n in [(0.5, 34), (0.4991, 26), (1.0, 11)]:
    c = stats.t.ppf(0.975, n - 1)
    ref = stats.nct.sf(c, n - 1, d * n ** 0.5) + stats.nct.cdf(-c, n - 1, d * n ** 0.5)
    print(f'power d={d}, n={n}: statdata {sd.t_test_power(d, n, 0.05):.10f} scipy {ref:.10f}')

worst_f = worst_fq = 0.0
for d1, d2 in [(1, 1), (4, 9), (9, 9), (9, 39), (24, 24), (11, 29), (99, 99)]:
    for x in [0.2, 0.5, 1.0, 1.7, 3.0, 8.0]:
        worst_f = max(worst_f, abs(sd.f_cdf(x, d1, d2) - stats.f.cdf(x, d1, d2)))
    for p in [0.025, 0.05, 0.5, 0.95, 0.975]:
        worst_fq = max(worst_fq, abs(sd.f(p, d1, d2) - stats.f.ppf(p, d1, d2)))
print(f'max |F cdf diff| = {worst_f:.2e}; max |F quantile diff| = {worst_fq:.2e}')
for d, n1, n2 in [(0.2378, 278, 278), (0.5, 64, 64), (1.0, 10, 20)]:
    df, nc = n1 + n2 - 2, d / (1 / n1 + 1 / n2) ** 0.5
    c = stats.t.ppf(0.975, df)
    ref = stats.nct.sf(c, df, nc) + stats.nct.cdf(-c, df, nc)
    print(f'two-sample power d={d}, n=({n1},{n2}): statdata {sd.two_sample_t_power(d, n1, n2, 0.05):.10f} scipy {ref:.10f}')

worst_r = worst_rq = 0.0
for k, df in [(2, 10), (3, 12), (4, 36), (6, 20), (8, 72), (4, 5), (10, 200)]:
    for x in [1.0, 2.5, 3.8, 5.0]:
        worst_r = max(worst_r, abs(sd.ptukey(x, k, df) - stats.studentized_range.cdf(x, k, df)))
    worst_rq = max(worst_rq, abs(sd.qtukey(0.95, k, df) - stats.studentized_range.ppf(0.95, k, df)))
print(f'max |studentized range cdf diff| = {worst_r:.2e} (interpolated normal table; below 1e-7); '
      f'max |0.95 quantile diff| = {worst_rq:.2e}')
