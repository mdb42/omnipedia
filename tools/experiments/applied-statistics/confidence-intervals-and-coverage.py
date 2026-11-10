"""Numbers for the Library article confidence-intervals-and-coverage.

Population: systolic blood pressure of the 5,247 adults examined in NHANES 2017-2018
(statdata.nhanes_sbp), treated as a finite population. Samples are drawn with replacement
(independent draws from the population). Sigma is the population standard deviation, so the
z interval with known sigma applies exactly as described in the article.

Prints: the population summary; one sample of 25 and its 90/95/99% intervals; the 100
intervals plotted in the figure; coverage over 30 seeds x 10,000 samples (median and IQR) for
three confidence levels and three sample sizes; coverage when only adults 60 and over are
sampled; the chance that a second study's mean falls inside the first study's 95% interval.
Writes data/confidence-intervals-and-coverage.json for the figure script.

Run: python tools/experiments/applied-statistics/confidence-intervals-and-coverage.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'confidence-intervals-and-coverage'
SEEDS = range(30)
REPS = 10_000

pop, age = sd.nhanes_sbp()
N = len(pop)
mu = pop.mean()
sigma = pop.std()  # population SD (divisor N)
skew = ((pop - mu) ** 3).mean() / sigma ** 3
print('=== Population: NHANES 2017-2018 adults, systolic blood pressure (mm Hg) ===')
print(f'N = {N}, mu = {mu:.2f}, sigma = {sigma:.2f}, median = {np.median(pop):.1f}, '
      f'min = {pop.min():.1f}, max = {pop.max():.1f}, skewness = {skew:.2f}')
print(f'share of adults with SBP >= 130: {(pop >= 130).mean():.3f}')

n = 25
se = sigma / np.sqrt(n)
print(f'\nn = {n}: standard error sigma/sqrt(n) = {se:.3f}')
for lev in (0.90, 0.95, 0.99):
    zq = sd.z(1 - (1 - lev) / 2)
    print(f'  level {lev:.2f}: z_(1-a/2) = {zq:.4f}, margin = {zq * se:.2f}, width = {2 * zq * se:.2f}')

print('\n=== One sample of 25 (seed 1) ===')
rng = np.random.default_rng(1)
x = rng.choice(pop, n)
xbar = x.mean()
print('values:', np.round(np.sort(x), 1).tolist())
print(f'xbar = {xbar:.2f}')
for lev in (0.90, 0.95, 0.99):
    zq = sd.z(1 - (1 - lev) / 2)
    lo, hi = xbar - zq * se, xbar + zq * se
    print(f'  {lev:.0%} interval: {xbar:.2f} +/- {zq * se:.2f} = [{lo:.2f}, {hi:.2f}], contains mu: {lo <= mu <= hi}')

print('\n=== Sampling distribution of the mean, n = 25 (seed 0, 10,000 samples) ===')
rng = np.random.default_rng(0)
means = rng.choice(pop, (REPS, n)).mean(axis=1)
print(f'mean of means = {means.mean():.2f}, SD of means = {means.std():.3f} (sigma/sqrt(n) = {se:.3f})')
zst = (means - mu) / se
print(f'share of |Z| <= 1.96: {(np.abs(zst) <= sd.z(0.975)).mean():.4f}')

print('\n=== 100 intervals for the figure (seed 0, the first 100 samples above) ===')
z95 = sd.z(0.975)
first = means[:100]
lo100, hi100 = first - z95 * se, first + z95 * se
miss = ~((lo100 <= mu) & (mu <= hi100))
print(f'misses: {miss.sum()} of 100, at samples {np.flatnonzero(miss).tolist()}')
print('missed intervals:', [(round(float(a), 1), round(float(b), 1)) for a, b in zip(lo100[miss], hi100[miss])])
k = int(miss.sum())
p_ge = sum(math.comb(100, j) * 0.05 ** j * 0.95 ** (100 - j) for j in range(k, 101))
print(f'misses in 100 intervals ~ Binomial(100, 0.05): mean 5, SD {math.sqrt(100 * 0.05 * 0.95):.2f}, '
      f'P(at least {k}) = {p_ge:.3f}')

print('\n=== Coverage: 30 seeds x 10,000 samples each ===')
cover = {}
for nn in (5, 25, 100):
    for lev in (0.90, 0.95, 0.99):
        if nn != 25 and lev != 0.95:
            continue
        zq = sd.z(1 - (1 - lev) / 2)
        s_e = sigma / np.sqrt(nn)
        cov = []
        for seed in SEEDS:
            r = np.random.default_rng(1000 + seed)
            m = r.choice(pop, (REPS, nn)).mean(axis=1)
            cov.append(np.mean(np.abs(m - mu) <= zq * s_e))
        med, q1, q3 = sd.median_iqr(cov)
        cover[f'{nn}_{lev}'] = cov
        print(f'n = {nn:3d}, level {lev:.2f}: coverage median {med:.4f} (IQR {q1:.4f} to {q3:.4f}), '
              f'min {min(cov):.4f}, max {max(cov):.4f}')

print('\n=== Sampling only adults aged 60 and over, n = 25, 95% ===')
old = pop[age >= 60]
print(f'{len(old)} adults aged 60+, their mean SBP = {old.mean():.2f} (all adults: {mu:.2f})')
cov = []
for seed in SEEDS:
    r = np.random.default_rng(2000 + seed)
    m = r.choice(old, (REPS, n)).mean(axis=1)
    cov.append(np.mean(np.abs(m - mu) <= z95 * se))
med, q1, q3 = sd.median_iqr(cov)
print(f'coverage of the all-adult mean: median {med:.4f} (IQR {q1:.4f} to {q3:.4f})')

print('\n=== Does a second study land inside the first study\'s 95% interval? ===')
theory = 2 * sd.N01.cdf(z95 / np.sqrt(2)) - 1
inside = []
for seed in SEEDS:
    r = np.random.default_rng(3000 + seed)
    m1 = r.choice(pop, (REPS, n)).mean(axis=1)
    m2 = r.choice(pop, (REPS, n)).mean(axis=1)
    inside.append(np.mean(np.abs(m2 - m1) <= z95 * se))
med, q1, q3 = sd.median_iqr(inside)
print(f'theory (normal means, same SE): {theory:.4f}; simulated median {med:.4f} (IQR {q1:.4f} to {q3:.4f})')

hist_counts, hist_edges = np.histogram(pop, bins=np.arange(70, 242, 4))
sd.save(SLUG, {
    'mu': mu, 'sigma': sigma, 'n': n, 'se': se, 'z95': z95,
    'hist_counts': hist_counts.tolist(), 'hist_edges': hist_edges.tolist(),
    'means_hist': np.histogram(means, bins=np.arange(110, 143, 1))[0].tolist(),
    'means_edges': np.arange(110, 143, 1).tolist(),
    'lo100': lo100.tolist(), 'hi100': hi100.tolist(), 'xbar100': first.tolist(),
    'miss100': np.flatnonzero(miss).tolist(),
})
