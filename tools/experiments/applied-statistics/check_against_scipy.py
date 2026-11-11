"""Check statdata's t and chi-squared functions against scipy.

Run with a Python that has scipy (the experiment scripts themselves do not need it):
    python tools/experiments/applied-statistics/check_against_scipy.py
Prints the largest absolute differences; all should be below 1e-9.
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
