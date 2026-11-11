"""Numbers for the MTH 645 article sampling-distribution-of-the-mean.

Population: systolic blood pressure of the 5,247 adults examined in NHANES 2017-2018
(statdata.nhanes_sbp), treated as a finite population, as in confidence-intervals-and-coverage.
Simulations use 30 seeds; tables report the median over seeds and the interquartile range.

Prints:
- the population summary (N, mu, sigma with divisor N, skewness);
- five samples of 25 and their means, medians and standard deviations;
- a population of five adults drawn from the 5,247, with every sample of two enumerated, with
  and without replacement: the mean and variance of the sample means, exactly;
- for n = 4, 16, 64 (with replacement): mean and SD of 10,000 sample means per seed;
- without replacement, for several n up to N: SD of the sample means against sigma/sqrt(n)
  and the finite population correction;
- the estimated standard error s/sqrt(n) over samples of 25;
- the SD of sample medians of 25 against that of sample means;
- one sample of 25 as reported with its SD and with its standard error.
Writes data/sampling-distribution-of-the-mean.json for the figure script.

Run: python tools/experiments/applied-statistics/sampling-distribution-of-the-mean.py
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'sampling-distribution-of-the-mean'
SEEDS = range(30)
REPS = 10_000

pop, age = sd.nhanes_sbp()
N = len(pop)
mu = pop.mean()
sigma = pop.std()  # divisor N
skew = ((pop - mu) ** 3).mean() / sigma ** 3
print('=== Population: NHANES 2017-2018 adults, systolic blood pressure (mm Hg) ===')
print(f'N = {N}, mu = {mu:.3f}, sigma = {sigma:.3f}, sigma^2 = {sigma ** 2:.2f}, '
      f'median = {np.median(pop):.2f}, skewness = {skew:.3f}')

print('\n=== Five samples of 25 (seeds 101-105, with replacement) ===')
for s in range(101, 106):
    x = np.random.default_rng(s).choice(pop, 25)
    print(f'seed {s}: mean {x.mean():.2f}, median {np.median(x):.2f}, SD {x.std(ddof=1):.2f}, '
          f'min {x.min():.1f}, max {x.max():.1f}')

print('\n=== A population of five adults (seed 7, drawn without replacement from the 5,247) ===')
tiny = np.random.default_rng(7).choice(pop, 5, replace=False)
print('values:', [round(float(v), 2) for v in tiny])
tm, tv = tiny.mean(), tiny.var()  # divisor N = 5
print(f'mu = {tm:.4f}, sigma^2 (divisor 5) = {tv:.4f}, sigma = {np.sqrt(tv):.4f}')
pairs_w = [(a + b) / 2 for a, b in itertools.product(tiny, tiny)]
print(f'with replacement: {len(pairs_w)} ordered samples of 2; mean of means {np.mean(pairs_w):.4f}, '
      f'variance of means {np.var(pairs_w):.4f}, sigma^2/2 = {tv / 2:.4f}')
pairs_wo = [((i, j), (tiny[i] + tiny[j]) / 2) for i, j in itertools.combinations(range(5), 2)]
for (i, j), m in pairs_wo:
    print(f'  adults {i + 1} and {j + 1}: {tiny[i]:.2f}, {tiny[j]:.2f} -> mean {m:.3f}')
mwo = np.array([m for _, m in pairs_wo])
print(f'without replacement: {len(mwo)} samples of 2; mean of means {mwo.mean():.4f}, '
      f'variance of means {mwo.var():.4f}, sigma^2/2 * (5-2)/(5-1) = {tv / 2 * 3 / 4:.4f}')
c = -tv / 4
print(f'covariance of two draws without replacement, -sigma^2/(N-1) = {c:.4f}')
prod = np.mean([(tiny[i] - tm) * (tiny[j] - tm) for i in range(5) for j in range(5) if i != j])
print(f'  check: average of (x_i - mu)(x_j - mu) over the 20 ordered pairs i != j: {prod:.4f}')

print('\n=== Sampling distribution for n = 4, 16, 64 (with replacement), 30 seeds x 10,000 ===')
for n in (1, 4, 16, 25, 64):
    mm, ss, sk = [], [], []
    for seed in SEEDS:
        m = np.random.default_rng(10_000 * n + seed).choice(pop, (REPS, n)).mean(axis=1)
        mm.append(m.mean())
        ss.append(m.std())
        sk.append(((m - m.mean()) ** 3).mean() / m.std() ** 3)
    a, b, cc = sd.median_iqr(mm), sd.median_iqr(ss), sd.median_iqr(sk)
    print(f'n = {n:2d}: mean of means {a[0]:.2f} (IQR {a[1]:.2f} to {a[2]:.2f}); SD of means {b[0]:.3f} '
          f'(IQR {b[1]:.3f} to {b[2]:.3f}), sigma/sqrt(n) = {sigma / np.sqrt(n):.3f}; '
          f'skewness of means {cc[0]:.3f} (IQR {cc[1]:.3f} to {cc[2]:.3f}), skew/sqrt(n) = {skew / np.sqrt(n):.3f}')

print('\n=== Without replacement: SD of sample means, 30 seeds x 2,000 samples ===')
fpc_rows = []
for n in (25, 500, 1000, 2624, 4000, 5000, 5247):
    sds = []
    for seed in SEEDS:
        r = np.random.default_rng(50_000 + 31 * n + seed)
        m = np.array([r.choice(pop, n, replace=False).mean() for _ in range(2000)])
        sds.append(m.std())
    med, q1, q3 = sd.median_iqr(sds)
    se_wr = sigma / np.sqrt(n)
    fpc = np.sqrt((N - n) / (N - 1))
    fpc_rows.append((n, med, se_wr, se_wr * fpc))
    print(f'n = {n:4d} (fraction {n / N:.3f}): simulated SD {med:.4f} (IQR {q1:.4f} to {q3:.4f}); '
          f'sigma/sqrt(n) = {se_wr:.4f}; sqrt((N-n)/(N-1)) = {fpc:.4f}; corrected {se_wr * fpc:.4f}')

print('\n=== Estimated standard error s/sqrt(25), 30 seeds x 10,000 samples ===')
med_se, q1s, q3s, p_lo, p_hi = [], [], [], [], []
for seed in SEEDS:
    x = np.random.default_rng(70_000 + seed).choice(pop, (REPS, 25))
    se_hat = x.std(axis=1, ddof=1) / 5
    q = np.percentile(se_hat, [5, 25, 50, 75, 95])
    med_se.append(q[2]); q1s.append(q[1]); q3s.append(q[3]); p_lo.append(q[0]); p_hi.append(q[4])
print(f'true SE {sigma / 5:.3f}; estimated SE: median {np.median(med_se):.3f}, quartiles '
      f'{np.median(q1s):.3f} and {np.median(q3s):.3f}, 5th and 95th percentiles {np.median(p_lo):.3f} '
      f'and {np.median(p_hi):.3f} (each the median over 30 seeds)')

print('\n=== Medians versus means, n = 25, 30 seeds x 10,000 samples ===')
ratio, sdmed, sdmean, medmed = [], [], [], []
for seed in SEEDS:
    x = np.random.default_rng(80_000 + seed).choice(pop, (REPS, 25))
    a, b = np.median(x, axis=1), x.mean(axis=1)
    sdmed.append(a.std()); sdmean.append(b.std()); ratio.append(a.std() / b.std()); medmed.append(a.mean())
print(f'SD of sample medians {np.median(sdmed):.3f}, SD of sample means {np.median(sdmean):.3f}, '
      f'ratio {np.median(ratio):.3f} (IQR {sd.median_iqr(ratio)[1]:.3f} to {sd.median_iqr(ratio)[2]:.3f}); '
      f'average sample median {np.median(medmed):.2f} vs population median {np.median(pop):.2f}')
print(f'normal-population large-sample ratio sqrt(pi/2) = {np.sqrt(np.pi / 2):.4f}')
print(f'its inverse square, 2/pi = {2 / np.pi:.4f}, is the efficiency of the sign test relative to the t-test for normal data')
nr = []
for seed in SEEDS:
    zpop = np.random.default_rng(85_000 + seed).normal(size=(REPS, 25))
    nr.append(np.median(zpop, axis=1).std() / zpop.mean(axis=1).std())
print(f'  normal population, n = 25: ratio median {np.median(nr):.3f} (IQR {sd.median_iqr(nr)[1]:.3f} to {sd.median_iqr(nr)[2]:.3f})')

print('\n=== One sample of 25 reported two ways (seed 101) ===')
x = np.random.default_rng(101).choice(pop, 25)
s = x.std(ddof=1)
print(f'mean {x.mean():.1f}, SD {s:.1f}, SE {s / 5:.1f}; share of the 25 within mean +/- SD: '
      f'{((x >= x.mean() - s) & (x <= x.mean() + s)).mean():.2f}; within mean +/- SE: '
      f'{((x >= x.mean() - s / 5) & (x <= x.mean() + s / 5)).mean():.2f}')

# figure data
r0 = np.random.default_rng(0)
one = r0.choice(pop, 25)
means25 = r0.choice(pop, (REPS, 25)).mean(axis=1)
hist = {}
for n in (4, 16, 64):
    m = np.random.default_rng(90_000 + n).choice(pop, (REPS, n)).mean(axis=1)
    hist[str(n)] = np.histogram(m, bins=np.arange(90, 162, 1))[0].tolist()
print(f'\nfigure sample (seed 0): mean {one.mean():.2f}; 10,000 means of 25: mean {means25.mean():.2f}, SD {means25.std():.3f}')
sd.save(SLUG, {
    'mu': mu, 'sigma': sigma, 'N': N,
    'pop_counts': np.histogram(pop, bins=np.arange(70, 242, 4))[0].tolist(),
    'pop_edges': np.arange(70, 242, 4).tolist(),
    'one': one.tolist(),
    'means_counts': np.histogram(means25, bins=np.arange(110, 143, 1))[0].tolist(),
    'means_edges': np.arange(110, 143, 1).tolist(),
    'n_hist': hist, 'n_edges': np.arange(90, 162, 1).tolist(),
    'fpc_rows': fpc_rows,
})
