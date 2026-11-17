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
            cov.append(sd.share(np.abs(m - mu) <= zq * s_e))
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
    cov.append(sd.share(np.abs(m - mu) <= z95 * se))
med, q1, q3 = sd.median_iqr(cov)
med_old = med
print(f'coverage of the all-adult mean: median {med:.4f} (IQR {q1:.4f} to {q3:.4f})')

print('\n=== Does a second study land inside the first study\'s 95% interval? ===')
theory = 2 * sd.N01.cdf(z95 / np.sqrt(2)) - 1
inside = []
for seed in SEEDS:
    r = np.random.default_rng(3000 + seed)
    m1 = r.choice(pop, (REPS, n)).mean(axis=1)
    m2 = r.choice(pop, (REPS, n)).mean(axis=1)
    inside.append(sd.share(np.abs(m2 - m1) <= z95 * se))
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

print('\n== Reference pass (Nov 2026)')
# Worked problems. Every number added to the article is recomputed and asserted here.
Phi = sd.N01.cdf
# Problem 1: women aged 30 to 34 with diabetes, n = 10, sigma known (course text exercise).
p1 = {}
for lab, lev, xb1, sg in (('a', 0.95, 130.0, 11.8), ('c', 0.90, 84.0, 9.1), ('d', 0.99, 84.0, 9.1)):
    zq = sd.z(1 - (1 - lev) / 2)
    se1 = sg / math.sqrt(10)
    p1[lab] = (se1, zq * se1, xb1 - zq * se1, xb1 + zq * se1)
    print(f'P1({lab}): SE {se1:.4f}, z {zq:.3f}, margin {zq * se1:.2f}, '
          f'interval [{xb1 - zq * se1:.2f}, {xb1 + zq * se1:.2f}], width {2 * zq * se1:.2f}')
assert round(p1['a'][0], 4) == 3.7315 and round(p1['a'][1], 2) == 7.31
assert (round(p1['a'][2], 2), round(p1['a'][3], 2)) == (122.69, 137.31)
assert round(p1['c'][0], 4) == 2.8777 and round(p1['c'][1], 2) == 4.73
assert (round(p1['c'][2], 2), round(p1['c'][3], 2)) == (79.27, 88.73)
assert round(p1['d'][1], 2) == 7.41 and (round(p1['d'][2], 2), round(p1['d'][3], 2)) == (76.59, 91.41)
assert round(2 * p1['c'][1], 2) == 9.47 and round(2 * p1['d'][1], 2) == 14.82
assert round(sd.z(0.995) / sd.z(0.95), 2) == 1.57
# Problem 2: the confidence level of a given half-width, n = 25.
lev_a = 2 * Phi(1) - 1
lev_b = 2 * Phi(5 / se) - 1
print(f'P2: level of +/- 1 SE = {lev_a:.4f}; 5 mm Hg = {5 / se:.3f} SE, level {lev_b:.4f}; '
      f'Phi(1) = {Phi(1):.4f}, Phi(1.242) = {Phi(1.242):.4f}')
assert round(lev_a, 3) == 0.683 and round(Phi(1), 4) == 0.8413
assert round(5 / se, 3) == 1.242 and round(lev_b, 3) == 0.786 and round(Phi(1.242), 4) == 0.8929
assert round(2 * Phi(5 / 4.025) - 1, 3) == 0.786   # the same with the rounded standard error
# Problem 3: misses among 100 intervals.
pm = [math.comb(100, j) * 0.05 ** j * 0.95 ** (100 - j) for j in range(101)]
print(f'P3: SD {math.sqrt(4.75):.2f}; P(M <= 8) = {sum(pm[:9]):.4f}; P(M >= 9) = {sum(pm[9:]):.4f}; '
      f'P(M = 5) = {pm[5]:.4f}; mode {int(np.argmax(pm))}')
assert round(math.sqrt(4.75), 2) == 2.18 and round(sum(pm[:9]), 4) == 0.9369 and round(sum(pm[9:]), 3) == 0.063
assert round(pm[5], 3) == 0.180 and int(np.argmax(pm)) == 5 and round(1 / sum(pm[9:])) == 16
# Problem 4: coverage of the all-adult mean by intervals centered on samples of older adults,
# computed as on the page from the rounded values (136.85, 21.02, 126.36, 7.89), then unrounded.
sd_old = old.std()
assert round(sd_old, 2) == 21.02 and round(old.mean(), 2) == 136.85 and round(z95 * se, 2) == 7.89
se_old = 21.02 / math.sqrt(n)
lim_lo, lim_hi = round(126.36 - 7.89, 2), round(126.36 + 7.89, 2)
z_hi = (lim_hi - 136.85) / se_old
z_lo = (lim_lo - 136.85) / se_old
approx = Phi(z_hi) - Phi(z_lo)
exact_in = Phi((mu + z95 * se - old.mean()) / (sd_old / math.sqrt(n))) - Phi((mu - z95 * se - old.mean()) / (sd_old / math.sqrt(n)))
print(f'P4: older adults SD {sd_old:.2f}, SE {se_old:.3f}; limits {lim_lo} and {lim_hi}; z {z_hi:.3f} and {z_lo:.3f}; '
      f'Phi {Phi(z_hi):.4f} and {Phi(z_lo):.6f}; normal approximation {approx:.3f} (unrounded inputs {exact_in:.3f}); '
      f'simulated median {med_old:.3f}')
assert round(se_old, 3) == 4.204 and (lim_lo, lim_hi) == (118.47, 134.25)
assert round(z_hi, 3) == -0.618 and round(z_lo, 3) == -4.372
assert round(approx, 3) == 0.268 and round(exact_in, 3) == 0.268 and round(Phi(z_lo), 6) == 0.000006
assert round(med_old, 3) == 0.274
# Review (Nov 2026): the printed standard error reproduces from the printed sigma, 20.125/5 = 4.025.
assert round(sigma, 3) == 20.125 and round(20.125 / 5, 3) == 4.025 and round(se, 3) == 4.025
# The first Edgeworth correction, gamma (1 - z^2) phi(z) / (6 sqrt(n)), at the upper limit of Problem 4.
skew_old = ((old - old.mean()) ** 3).mean() / sd_old ** 3
phi_hi = math.exp(-0.618 ** 2 / 2) / math.sqrt(2 * math.pi)
edge = 0.75 * (1 - 0.618 ** 2) * phi_hi / (6 * math.sqrt(n))
print(f'P4: skewness of older adults {skew_old:.2f}; phi(0.618) = {phi_hi:.4f}; 1 - 0.618^2 = {1 - 0.618 ** 2:.3f}; '
      f'Edgeworth term {edge:.4f}; corrected {approx + edge:.3f}')
assert round(skew_old, 2) == 0.75 and round(phi_hi, 4) == 0.3296 and round(1 - 0.618 ** 2, 3) == 0.618
assert round(edge, 3) == 0.005 and round(approx + edge, 3) == 0.273 and abs(approx + edge - med_old) < 0.002
print('reference pass checks passed')
