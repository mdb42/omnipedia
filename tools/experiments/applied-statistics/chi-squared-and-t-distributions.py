"""Checks for the article chi-squared-and-t-distributions.

The article was split out of confidence-intervals-for-a-mean (Nov 2026); these checks moved with it
from that article's script, unchanged. They cover the proofs and the two worked problems:

Part 1: Helmert's matrix is orthogonal; the rotation identity w1 = sqrt(n) xbar and
  w2^2 + ... + wn^2 = sum of squared deviations, on arbitrary numbers and on Student's sleep data
  (statdata.SLEEP).
Part 2: the three facts about normal samples by simulation (400,000 samples of 6).
Part 3: E(Z^4) = 3; the chi-squared density (area, mean, variance, E(1/V), E(sqrt V), agreement
  with statdata.chi2_cdf); E(S)/sigma for a normal sample.
Part 4: the t density formula against statdata.t_pdf, the Cauchy case, the variance nu/(nu - 2).
Part 5: the worked problems (the rotation by hand; a 95% interval for sigma).
Every number in the article that is not in confidence-intervals-for-a-mean.py is asserted here.

Run: python tools/experiments/applied-statistics/chi-squared-and-t-distributions.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'chi-squared-and-t-distributions'

d = sd.sleep_differences()
n = len(d)
dbar = d.mean()
s = d.std(ddof=1)
print(f'sleep differences: n = {n}, dbar = {dbar:.3f}, s_d = {s:.4f}')


def helmert(m):
    """Helmert's matrix: row 1 is (1,...,1)/sqrt(m); row k has k-1 ones, then -(k-1), then zeros."""
    Q = np.zeros((m, m))
    Q[0] = 1 / math.sqrt(m)
    for k in range(2, m + 1):
        Q[k - 1, :k - 1] = 1
        Q[k - 1, k - 1] = -(k - 1)
        Q[k - 1] /= math.sqrt(k * (k - 1))
    return Q


def integrate(fn, lo, hi, m=200_000):
    """Midpoint rule."""
    h = (hi - lo) / m
    xs = lo + h * (np.arange(m) + 0.5)
    return float(np.sum(fn(xs)) * h)


def chi2_pdf(x, df):
    return x ** (df / 2 - 1) * np.exp(-x / 2) / (2 ** (df / 2) * math.gamma(df / 2))


def chi2_q(p, df):
    return sd._bisect(lambda x: sd.chi2_cdf(x, df) - p, 1e-9, 500.0)


print('\n=== Part 1: the rotation ===')
# Step 2 of the proof: Helmert's matrix is orthogonal for n = 2..12; step 3: w1 = sqrt(n) xbar and
# w2^2 + ... + wn^2 = sum of squared deviations, for arbitrary numbers.
rr = np.random.default_rng(42)
for m in range(2, 13):
    Q = helmert(m)
    assert np.allclose(Q @ Q.T, np.eye(m)) and np.allclose(Q.T @ Q, np.eye(m))
    assert abs(abs(np.linalg.det(Q)) - 1) < 1e-12
    xx = rr.normal(3.0, 2.0, m)
    w = Q @ xx
    assert abs(w[0] - math.sqrt(m) * xx.mean()) < 1e-12
    assert abs((w[1:] ** 2).sum() - ((xx - xx.mean()) ** 2).sum()) < 1e-10
    assert abs((w ** 2).sum() - (xx ** 2).sum()) < 1e-10
print('Helmert matrices n = 2..12: orthogonal; w1 = sqrt(n) xbar; sum of w_k^2 (k >= 2) = sum of squared deviations')
w = helmert(n) @ d
print(f'sleep differences rotated: w1 = {w[0]:.3f}; sum of squares of the other nine = {(w[1:] ** 2).sum():.3f}')
assert round(w[0], 3) == 4.996 and round((w[1:] ** 2).sum(), 3) == 13.616

print('\n=== Part 2: the three facts by simulation ===')
# Step 1 and the three facts, by simulation (normal population mean 5, SD 2, n = 6, 400,000 samples):
# the rotated coordinates are uncorrelated standard normals; V = (n-1)S^2/sigma^2 has mean n-1 and
# variance 2(n-1) and matches the chi-squared distribution function; xbar and S^2 are uncorrelated.
m6 = 6
xs = rr.normal(5.0, 2.0, (400_000, m6))
ws = ((xs - 5.0) / 2.0) @ helmert(m6).T
cw = np.cov(ws.T)
vv = xs.var(axis=1, ddof=1) * (m6 - 1) / 4.0
corr = np.corrcoef(xs.mean(axis=1), xs.var(axis=1, ddof=1))[0, 1]
ks = max(abs(np.mean(vv <= q) - sd.chi2_cdf(q, m6 - 1)) for q in (1, 2, 3, 4, 5, 7, 9, 12, 15))
print(f'simulation n = 6: max |cov(W) - I| = {np.abs(cw - np.eye(m6)).max():.4f}; mean V = {vv.mean():.3f}, '
      f'var V = {vv.var():.3f}; max gap to chi2_5 cdf = {ks:.4f}; corr(xbar, S^2) = {corr:.4f}')
assert np.abs(cw - np.eye(m6)).max() < 0.01 and abs(vv.mean() - 5) < 0.02 and abs(vv.var() - 10) < 0.15
assert ks < 0.003 and abs(corr) < 0.005

print('\n=== Part 3: the chi-squared distribution ===')
# E(Z^4) = 3, so Var(Z^2) = 2.
ez4 = integrate(lambda z: z ** 4 * np.exp(-z * z / 2) / math.sqrt(2 * math.pi), -12, 12)
assert abs(ez4 - 3) < 1e-8
# The chi-squared density: integrates to 1, mean nu, variance 2 nu, agrees with the distribution
# function; E(1/V) = 1/(nu - 2); E(sqrt V) = sqrt(2) Gamma((nu+1)/2) / Gamma(nu/2). Gamma(1/2) = sqrt(pi).
# The base case's normalization, by numerical integration with x = u^2: the integral of
# x^(-1/2) e^(-x/2) over x > 0 is sqrt(2 pi), which is what gives Gamma(1/2) = sqrt(pi).
base = integrate(lambda u: 2 * np.exp(-u * u / 2), 0, 40)
assert abs(base - math.sqrt(2 * math.pi)) < 1e-9 and abs(base / math.sqrt(2) - math.gamma(0.5)) < 1e-9
for df in (3, 4, 9, 13):
    one = integrate(lambda x: chi2_pdf(x, df), 0, 200)
    mean = integrate(lambda x: x * chi2_pdf(x, df), 0, 200)
    var = integrate(lambda x: x * x * chi2_pdf(x, df), 0, 200) - mean ** 2
    inv = integrate(lambda u: 2 * chi2_pdf(u * u, df) / u, 0, 15)   # E(1/V), with x = u^2
    root = integrate(lambda x: np.sqrt(x) * chi2_pdf(x, df), 0, 200)
    part = integrate(lambda x: chi2_pdf(x, df), 0, df)
    assert abs(one - 1) < 1e-6 and abs(mean - df) < 1e-5 and abs(var - 2 * df) < 1e-4
    assert abs(inv - 1 / (df - 2)) < 1e-6 and abs(part - sd.chi2_cdf(df, df)) < 1e-6
    assert abs(root - math.sqrt(2) * math.gamma((df + 1) / 2) / math.gamma(df / 2)) < 1e-6
print('chi-squared density: area, mean, variance, E(1/V), E(sqrt V) and agreement with chi2_cdf checked for df 3, 4, 9, 13')


def es_over_sigma(m):
    return math.sqrt(2 / (m - 1)) * math.gamma(m / 2) / math.gamma((m - 1) / 2)


print(f'E(S)/sigma: n = 3: {es_over_sigma(3):.3f}; n = 10: {es_over_sigma(10):.3f}')
assert round(es_over_sigma(3), 3) == 0.886 and round(es_over_sigma(10), 3) == 0.973

print('\n=== Part 4: the t distribution ===')
# The t density formula agrees with statdata's, integrates to 1, and has variance nu/(nu-2).


def t_pdf_formula(t, df):
    return (math.gamma((df + 1) / 2) / (math.sqrt(df * math.pi) * math.gamma(df / 2))
            * (1 + t * t / df) ** (-(df + 1) / 2))


for df in (1, 4, 9, 13):
    assert all(abs(t_pdf_formula(g, df) - sd.t_pdf(g, df)) < 1e-12 for g in (-3.0, -0.5, 0.0, 1.0, 2.5))
assert abs(t_pdf_formula(1.7, 1) - 1 / (math.pi * (1 + 1.7 ** 2))) < 1e-15
for df in (5, 9):
    v_t = integrate(lambda t: t * t * t_pdf_formula(t, df), -4000, 4000, 4_000_000)
    assert abs(v_t - df / (df - 2)) < 2e-3, v_t
print(f't density formula checked against statdata.t_pdf; variance with 9 df = 9/7 = {9 / 7:.2f}')
assert round(9 / 7, 2) == 1.29

print('\n=== Part 5: worked problems ===')
# Problem 1: the rotation by hand for the first three differences.
x3 = d[:3]
w3 = helmert(3) @ x3
dev3 = x3 - x3.mean()
print(f'P1: x = {x3.tolist()}; w = {np.round(w3, 3).tolist()}; xbar = {x3.mean():.4f}; deviations '
      f'{np.round(dev3, 4).tolist()}, squares {np.round(dev3 ** 2, 4).tolist()} sum {(dev3 ** 2).sum():.4f}; '
      f'w^2 = {np.round(w3 ** 2, 4).tolist()}; sum x^2 = {(x3 ** 2).sum():.2f}; variance {x3.var(ddof=1):.4f}')
assert [round(float(v), 3) for v in w3] == [2.829, -0.849, 0.408]
assert round(x3.mean(), 4) == 1.6333 and round(math.sqrt(3) * x3.mean(), 3) == 2.829
assert [round(float(v), 4) for v in dev3] == [-0.4333, 0.7667, -0.3333]
assert [round(float(v), 4) for v in dev3 ** 2] == [0.1878, 0.5878, 0.1111]
assert [round(float(v), 4) for v in w3 ** 2] == [8.0033, 0.72, 0.1667]
assert round((dev3 ** 2).sum(), 4) == 0.8867 and round((w3[1:] ** 2).sum(), 4) == 0.8867
assert round((x3 ** 2).sum(), 2) == 8.89 and round((w3 ** 2).sum(), 2) == 8.89 and round(x3.var(ddof=1), 4) == 0.4433
# Problem 2: a 95% interval for sigma from the ten differences.
a9, b9 = chi2_q(0.025, 9), chi2_q(0.975, 9)
ss = ((d - dbar) ** 2).sum()
lo_v, hi_v = ss / b9, ss / a9
print(f'P2: chi2_9 quantiles {a9:.3f} and {b9:.3f}; sigma^2 in [{lo_v:.3f}, {hi_v:.3f}]; '
      f'sigma in [{math.sqrt(lo_v):.3f}, {math.sqrt(hi_v):.3f}]; ratio of ends {math.sqrt(hi_v / lo_v):.2f}')
assert round(a9, 3) == 2.700 and round(b9, 3) == 19.023 and round(ss, 3) == 13.616
assert (round(lo_v, 3), round(hi_v, 3)) == (0.716, 5.042)
assert (round(math.sqrt(lo_v), 3), round(math.sqrt(hi_v), 3)) == (0.846, 2.245)
assert round(math.sqrt(hi_v / lo_v), 1) == 2.7 and round(s, 3) == 1.230
print('checks passed')
