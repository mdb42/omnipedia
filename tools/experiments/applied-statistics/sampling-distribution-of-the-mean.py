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

print('\n== Reference pass (Nov 2026)')
import math  # noqa: E402
N01 = sd.N01
# Symmetry counts for sampling without replacement, checked by listing every ordering of 5 people.
perms = list(itertools.permutations(range(5)))
assert len(perms) == math.factorial(5)
assert sum(1 for p_ in perms if p_[1] == 3) == math.factorial(4)                  # person 3 in position 1
assert sum(1 for p_ in perms if p_[0] == 2 and p_[3] == 4) == math.factorial(3)   # a pair of positions
# The two forms of the finite population variance agree: (1 - n/N) S^2/n = sigma^2/n (N-n)/(N-1).
# Checked against the enumerated variance of the ten means of two of the five adults, with S^2 from the data.
S2_tiny = tiny.var(ddof=1)
assert abs((1 - 2 / 5) * S2_tiny / 2 - mwo.var()) < 1e-9
# Hypergeometric variance n p(1-p)(N-n)/(N-1): every sample of 3 from a population of 2 ones and 5 zeros.
zo = [1, 1, 0, 0, 0, 0, 0]
cnts = np.array([sum(c_) for c_ in itertools.combinations(zo, 3)])
assert abs(cnts.var() - 3 * (2 / 7) * (5 / 7) * (7 - 3) / (7 - 1)) < 1e-12
# Two independent means differ by sqrt(2) sigma/sqrt(n): the 25 x 25 pairs of with-replacement means of 2.
d2 = [a - b for a in pairs_w for b in pairs_w]
assert abs(np.var(d2) - 2 * tv / 2) < 1e-9
# E[s] < sigma: all 25 ordered samples of 2 of the five adults.
s_all = [np.std([a, b], ddof=1) for a, b in itertools.product(tiny, tiny)]
v_all = [np.var([a, b], ddof=1) for a, b in itertools.product(tiny, tiny)]
assert abs(np.mean(v_all) - tv) < 1e-9 and np.mean(s_all) < math.sqrt(tv)
print(f'five adults, samples of 2 with replacement: E[s^2] = {np.mean(v_all):.4f} = sigma^2; E[s] = {np.mean(s_all):.3f} < sigma = {math.sqrt(tv):.3f}')

print('-- Worked problems')
# Problem 1: weights of adult males, N(172.2, 29.8), samples of 25.
se_w = 29.8 / 5
z90, z80 = N01.inv_cdf(0.90), N01.inv_cdf(0.80)
up90, lo80 = 172.2 + z90 * se_w, 172.2 - z80 * se_w
z190 = (190 - 172.2) / se_w
p190 = 1 - N01.cdf(z190)
print(f'P1: SE = {se_w:.2f}; z_0.90 = {z90:.4f}; upper bound for 90% = {up90:.2f}; z_0.80 = {z80:.4f}; '
      f'lower bound for 80% = {lo80:.2f}; z(190) = {z190:.3f}; P(mean >= 190) = {p190:.4f} (1 in {1 / p190:.0f})')
assert round(se_w, 2) == 5.96 and round(z90, 4) == 1.2816 and round(z80, 4) == 0.8416
assert round(up90, 2) == 179.84 and round(lo80, 2) == 167.18
assert round(z190, 3) == 2.987 and round(p190, 4) == 0.0014 and 690 < 1 / p190 < 720
# Problem 2: every sample of three of the five adults.
tri = [((i, j, k), (tiny[i] + tiny[j] + tiny[k]) / 3) for i, j, k in itertools.combinations(range(5), 3)]
m3 = np.array([m for _, m in tri])
for (i, j, k), m in tri:
    print(f'  adults {i + 1}, {j + 1}, {k + 1}: mean {m:.2f}')
v3 = tv / 3 * (5 - 3) / (5 - 1)
print(f'P2: {len(m3)} samples of 3; mean of means {m3.mean():.2f}; variance of means {m3.var():.2f}; '
      f'sigma^2/3 = {tv / 3:.2f}; times (5-3)/(5-1) = {v3:.2f}; SD {math.sqrt(v3):.2f}; '
      f'(4/9) x variance for samples of 2 = {4 / 9 * mwo.var():.2f}')
assert len(m3) == 10 and abs(m3.mean() - tm) < 1e-9 and abs(m3.var() - v3) < 1e-9
assert abs(4 / 9 * mwo.var() - v3) < 1e-9
assert round(tv / 3, 2) == 97.72 and round(v3, 2) == 48.86 and round(math.sqrt(v3), 2) == 6.99
assert [round(float(m), 2) for m in m3] == [128.22, 112.67, 120.44, 120.0, 127.78, 112.22, 113.11, 120.89, 105.33, 112.67]
# Problem 3: sample size for a standard error of 2 mm Hg, with and without replacement.
n_ind = (sigma / 2) ** 2
n_fpc = N * sigma ** 2 / ((N - 1) * 2 ** 2 + sigma ** 2)
se = lambda n_: sigma / math.sqrt(n_)                               # noqa: E731
se_c = lambda n_: sigma / math.sqrt(n_) * math.sqrt((N - n_) / (N - 1))  # noqa: E731
print(f'P3: (sigma/2)^2 = {n_ind:.2f}; SE at 101 = {se(101):.4f}, at 102 = {se(102):.4f}; '
      f'without replacement n >= {n_fpc:.2f}; corrected SE at 99 = {se_c(99):.4f}, at 100 = {se_c(100):.4f}; '
      f'sigma^2 = {sigma ** 2:.2f}; N sigma^2 = {N * sigma ** 2:.0f}; (N-1) 4 + sigma^2 = {(N - 1) * 4 + sigma ** 2:.2f}')
assert round(n_ind, 2) == 101.25 and se(101) > 2 > se(102)
assert round(n_fpc, 2) == 99.35 and se_c(99) > 2 > se_c(100)
assert round(se(101), 4) == 2.0025 and round(se(102), 4) == 1.9926
assert round(se_c(99), 4) == 2.0036 and round(se_c(100), 4) == 1.9934
s2r = round(sigma ** 2, 2)                           # the page shows the arithmetic from the printed 405.01
print(f'P3: from the printed sigma^2 = {s2r}: N sigma^2 = {N * s2r:.0f}; 4(N-1) + sigma^2 = {4 * (N - 1) + s2r:.2f}; '
      f'quotient {N * s2r / (4 * (N - 1) + s2r):.2f}')
assert s2r == 405.01 and round(N * s2r) == 2125087 and round(4 * (N - 1) + s2r, 2) == 21389.01
assert round(N * s2r / (4 * (N - 1) + s2r), 2) == 99.35
print('reference pass checks passed')
