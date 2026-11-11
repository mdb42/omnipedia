"""Check the binomial functions and intervals in proportions.py against scipy.

Run with a Python that has scipy (the experiment scripts themselves do not need it):
    python tools/experiments/applied-statistics/check_proportions_against_scipy.py
Prints the largest absolute differences; all should be below 1e-9.
"""
import os
import sys

import numpy as np
import scipy
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proportions as pr  # noqa: E402

print('scipy', scipy.__version__)
w_pmf = w_cdf = w_beta = 0.0
for n in [1, 5, 10, 22, 40, 50, 100, 592, 1698]:
    for p in [0.005, 0.1, 0.2291, 0.5, 0.83]:
        w_pmf = max(w_pmf, np.max(np.abs(pr.binom_pmf(n, p) - stats.binom.pmf(np.arange(n + 1), n, p))))
        for x in sorted({0, 1, n // 4, n // 2, n - 1}):
            w_cdf = max(w_cdf, abs(pr.binom_cdf(x, n, p) - stats.binom.cdf(x, n, p)))
for a, b in [(1, 10), (3, 38), (9, 32), (0.5, 0.5), (20, 21)]:
    for q in [0.025, 0.5, 0.975]:
        w_beta = max(w_beta, abs(pr.beta_ppf(q, a, b) - stats.beta.ppf(q, a, b)))
print(f'max |binomial pmf diff| = {w_pmf:.2e}; max |cdf diff| = {w_cdf:.2e}; '
      f'max |beta quantile diff| = {w_beta:.2e}')

w_ci = 0.0
for n, x in [(40, 9), (40, 0), (40, 40), (50, 12), (10, 1), (200, 46)]:
    r = stats.binomtest(x, n)
    for method, name in [('wilson', 'Wilson'), ('exact', 'Clopper-Pearson')]:
        ci = r.proportion_ci(0.95, method=method)
        lo, hi = pr.METHODS[name](x, n)
        w_ci = max(w_ci, abs(float(np.squeeze(lo)) - ci.low), abs(float(np.squeeze(hi)) - ci.high))
print(f'max |Wilson and Clopper-Pearson limit diff| vs scipy binomtest.proportion_ci = {w_ci:.2e}')

w_p = 0.0
for n, x, p0 in [(60, 26, 0.224), (60, 13, 0.224), (40, 2, 0.1), (25, 20, 0.5), (100, 50, 0.5)]:
    w_p = max(w_p, abs(pr.binom_test_two_sided(x, n, p0) - stats.binomtest(x, n, p0).pvalue))
print(f'max |exact binomial test p-value diff| = {w_p:.2e}')

tbl = np.array([[29, 51], [9, 71]])
chi = stats.chi2_contingency(tbl, correction=False)
zv, _, _ = pr.pooled_z(29, 80, 9, 80)
print(f'pooled z^2 = {zv ** 2:.10f}; scipy chi2 (no correction) = {chi.statistic:.10f}')
yates = stats.chi2_contingency(tbl).pvalue
print(f'Yates-corrected chi-square p (scipy) = {yates:.5f}; Fisher exact p (scipy) = '
      f'{stats.fisher_exact(tbl).pvalue:.5f}')
