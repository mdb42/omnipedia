"""Numbers for the Library article confidence-intervals-for-a-mean.

Part 1: Student's sleep data (statdata.SLEEP; Student 1908, from Cushny and Peebles 1905).
  The ten differences, their mean and standard deviation (divisor n - 1, and Student's divisor
  n), the standard error, the t statistic and Student's z, 90/95/99% t intervals, and the
  interval that wrongly uses z with s.
Part 2: critical values t_{n-1, 1-a/2} for several n, from statdata (checked against scipy).
Part 3: why n - 1: the average of the sample variance with divisor n - 1 and n, n = 5.
Part 4: coverage of the 95% interval xbar +/- 1.96 s/sqrt(n) and of the t interval, for a normal
  population, the NHANES systolic blood pressure population and a lognormal population, over
  30 seeds x 10,000 samples (median and IQR); and the correlation of xbar and s in each.
Writes data/confidence-intervals-for-a-mean.json for the figure script.

Run: python tools/experiments/applied-statistics/confidence-intervals-for-a-mean.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'confidence-intervals-for-a-mean'
SEEDS = range(30)
REPS = 10_000

print('=== Part 1: Student\'s sleep data ===')
d = sd.sleep_differences()
n = len(d)
dbar = d.mean()
s = d.std(ddof=1)
s_student = d.std(ddof=0)
se = s / math.sqrt(n)
print('col 1:', [a for _, a, _ in sd.SLEEP])
print('col 2:', [b for _, _, b in sd.SLEEP])
print('differences d:', d.tolist())
print(f'n = {n}, sum d = {d.sum():.1f}, dbar = {dbar:.3f}')
print('deviations d - dbar:', np.round(d - dbar, 2).tolist())
print(f'sum of squared deviations = {((d - dbar) ** 2).sum():.3f}')
print(f's_d (divisor n-1) = {s:.4f}; Student\'s s (divisor n) = {s_student:.4f}')
print(f'SE = s_d/sqrt(n) = {se:.4f}')
c1 = np.array([a for _, a, _ in sd.SLEEP])
c2 = np.array([b for _, _, b in sd.SLEEP])
print(f'col 1 mean {c1.mean():.2f}, Student s {c1.std():.2f}; col 2 mean {c2.mean():.2f}, Student s {c2.std():.2f}')
z_student = dbar / s_student
t_stat = dbar / se
print(f'Student\'s z = dbar / s(divisor n) = {z_student:.4f}; t = dbar/SE = {t_stat:.4f}; '
      f'z*sqrt(n-1) = {z_student * math.sqrt(n - 1):.4f}')
print(f'P(T_9 <= {t_stat:.3f}) = {sd.t_cdf(t_stat, n - 1):.5f}')
for lev in (0.90, 0.95, 0.99):
    tq = sd.t(1 - (1 - lev) / 2, n - 1)
    print(f'  {lev:.0%}: t_(9,{1 - (1 - lev) / 2}) = {tq:.4f}, margin = {tq * se:.4f}, '
          f'interval [{dbar - tq * se:.3f}, {dbar + tq * se:.3f}]')
z95 = sd.z(0.975)
print(f'  wrong: dbar +/- 1.96*SE = [{dbar - z95 * se:.3f}, {dbar + z95 * se:.3f}] (margin {z95 * se:.4f})')
t95 = sd.t(0.975, n - 1)
print(f'  ratio of t to z margins: {t95 / z95:.3f}')

print('\n=== Part 2: critical values ===')
crit = {}
for nn in (2, 3, 5, 10, 15, 20, 30, 50, 100, 1000):
    row = [sd.t(p, nn - 1) for p in (0.95, 0.975, 0.995)]
    crit[nn] = row
    print(f'n = {nn:4d}, df = {nn - 1:4d}: t_0.95 = {row[0]:.3f}, t_0.975 = {row[1]:.3f}, t_0.995 = {row[2]:.3f}')
print(f'normal: z_0.95 = {sd.z(0.95):.3f}, z_0.975 = {sd.z(0.975):.3f}, z_0.995 = {sd.z(0.995):.3f}')
print(f't_9 variance = 9/7 = {9 / 7:.4f}; P(|T_9| > 1.96) = {2 * (1 - sd.t_cdf(1.96, 9)):.4f}; '
      f'P(|T_4| > 1.96) = {2 * (1 - sd.t_cdf(1.96, 4)):.4f}')
tails = {str(df): 2 * (1 - sd.t_cdf(1.96, df)) for df in (1, 4, 9)}
tails['normal'] = 2 * (1 - sd.NormalDist().cdf(1.96))
print('two-sided tail area beyond +/-1.96: ' + ', '.join(f'{k}: {v:.4f}' for k, v in tails.items()))

print('\n=== Part 3: divisor n - 1 versus n (normal population, sigma^2 = 1, n = 5) ===')
v1, v0 = [], []
for seed in SEEDS:
    r = np.random.default_rng(seed)
    x = r.standard_normal((REPS, 5))
    v1.append(x.var(axis=1, ddof=1).mean())
    v0.append(x.var(axis=1, ddof=0).mean())
m1, a1, b1 = sd.median_iqr(v1)
m0, a0, b0 = sd.median_iqr(v0)
print(f'mean of s^2 (n-1): median {m1:.4f} (IQR {a1:.4f} to {b1:.4f}); theory 1')
print(f'mean of s^2 (n):   median {m0:.4f} (IQR {a0:.4f} to {b0:.4f}); theory (n-1)/n = 0.8')

print('\n=== Part 4: coverage of xbar +/- 1.96 s/sqrt(n) and of the t interval ===')
pop, _ = sd.nhanes_sbp()
mu_sbp = pop.mean()
LN_S = 1.0
mu_ln = math.exp(LN_S ** 2 / 2)
skew_ln = (math.exp(LN_S ** 2) + 2) * math.sqrt(math.exp(LN_S ** 2) - 1)
print(f'lognormal population: log-SD {LN_S}, mean {mu_ln:.4f}, skewness {skew_ln:.2f}')


def draw(kind, r, size):
    if kind == 'normal':
        return r.standard_normal(size), 0.0
    if kind == 'sbp':
        return r.choice(pop, size), mu_sbp
    return r.lognormal(0.0, LN_S, size), mu_ln


NS = (3, 5, 10, 20, 30, 50, 100)
cov = {}
for kind in ('normal', 'sbp', 'lognormal'):
    for nn in NS:
        tq = sd.t(0.975, nn - 1)
        cz, ct = [], []
        for seed in SEEDS:
            r = np.random.default_rng(10_000 + 100 * nn + seed)
            x, mu = draw(kind, r, (REPS, nn))
            xb = x.mean(axis=1)
            sem = x.std(axis=1, ddof=1) / math.sqrt(nn)
            cz.append(sd.share(np.abs(xb - mu) <= z95 * sem))
            ct.append(sd.share(np.abs(xb - mu) <= tq * sem))
        mz, qz1, qz3 = sd.median_iqr(cz)
        mt, qt1, qt3 = sd.median_iqr(ct)
        cov[f'{kind}_{nn}'] = {'z': [mz, qz1, qz3], 't': [mt, qt1, qt3]}
        print(f'{kind:9s} n = {nn:3d}: z with s {mz:.4f} (IQR {qz1:.4f}-{qz3:.4f}); '
              f't {mt:.4f} (IQR {qt1:.4f}-{qt3:.4f})')

print('\n=== Correlation of xbar and s, n = 10 (seed 0, 10,000 samples) ===')
for kind in ('normal', 'sbp', 'lognormal'):
    r = np.random.default_rng(0)
    x, mu = draw(kind, r, (REPS, 10))
    print(f'{kind:9s}: corr(xbar, s) = {np.corrcoef(x.mean(axis=1), x.std(axis=1, ddof=1))[0, 1]:.3f}')
# where the lognormal t interval misses at n = 10
r = np.random.default_rng(1)
x, mu = draw('lognormal', r, (REPS, 10))
xb = x.mean(axis=1)
sem = x.std(axis=1, ddof=1) / math.sqrt(10)
tq = sd.t(0.975, 9)
print(f'lognormal n=10, t interval: misses below mu (interval too low) {np.mean(xb + tq * sem < mu):.4f}, '
      f'above mu {np.mean(xb - tq * sem > mu):.4f}')

grid = np.linspace(-5, 5, 401)
sd.save(SLUG, {
    'd': d.tolist(), 'dbar': dbar, 'se': se, 't95': t95, 'z95': z95,
    'grid': grid.tolist(),
    'pdf_normal': [math.exp(-g * g / 2) / math.sqrt(2 * math.pi) for g in grid],
    'pdf_t': {str(df): [sd.t_pdf(g, df) for g in grid] for df in (1, 4, 9)},
    'NS': list(NS), 'coverage': cov, 'tails': tails,
})

print('\n== Reference pass (Nov 2026)')
# Checks of the proofs added to the article, and the worked problems. Every number added to the
# article is recomputed and asserted here.
# The checks of the chi-squared and t distribution theory (the rotation proof, the densities and
# two worked problems) moved with that material to chi-squared-and-t-distributions.py.
# Review (Nov 2026). The coverage of xbar +/- c s/sqrt(n) for a normal sample is P(|T_(n-1)| <= c).
# With the exact quantile c = z_0.975 it is below 0.95 at every n; with c = 1.96 it is below
# g(1) = 2 Phi(1.96) - 1 = 0.950004 at every n, and passes 0.95 itself near n = 65,900.
g1 = 2 * sd.N01.cdf(1.96) - 1
print(f'g(1) = 2 Phi(1.96) - 1 = {g1:.6f}; z_0.975 = {z95:.6f}')
assert round(g1, 6) == 0.950004 and round(z95, 6) == 1.959964 and round(g1 - 0.95, 6) == 0.000004
# (Up to n = 1,000,000, where the deficit is about 6e-8; beyond that it nears the precision of t_cdf.)
for m in (2, 3, 5, 10, 30, 100, 1000, 10_000, 60_000, 70_000, 1_000_000):
    assert 2 * sd.t_cdf(z95, m - 1) - 1 < 0.95, m
    assert 2 * sd.t_cdf(1.96, m - 1) - 1 < g1, m
assert 2 * sd.t_cdf(1.96, 60_000 - 1) - 1 < 0.95 < 2 * sd.t_cdf(1.96, 70_000 - 1) - 1
lo_n, hi_n = 60_000, 70_000
while hi_n - lo_n > 1:
    mid_n = (lo_n + hi_n) // 2
    if 2 * sd.t_cdf(1.96, mid_n - 1) - 1 >= 0.95:
        hi_n = mid_n
    else:
        lo_n = mid_n
print(f'coverage with 1.96 first reaches 0.95 at n = {hi_n}: {2 * sd.t_cdf(1.96, hi_n - 1) - 1 - 0.95:.2e} above; '
      f'at n = 60,000 it is {0.95 - (2 * sd.t_cdf(1.96, 59_999) - 1):.1e} below')
assert 65_800 < hi_n < 65_950 and round(hi_n, -2) == 65_900

# Problem 1: gestational ages (course text exercise), n = 14, mean 29.6, s = 3.6.
t13 = sd.t(0.975, 13)
se14 = 3.6 / math.sqrt(14)
cov_z = 2 * sd.t_cdf(z95, 13) - 1
print(f'P1: SE {se14:.4f}; t_(13,0.975) = {t13:.4f}; margin {t13 * se14:.3f}; interval '
      f'[{29.6 - t13 * se14:.2f}, {29.6 + t13 * se14:.2f}]; length {2 * t13 * se14:.2f}; with 1.96: '
      f'[{29.6 - z95 * se14:.2f}, {29.6 + z95 * se14:.2f}], shorter by {1 - z95 / t13:.3f}, coverage {cov_z:.3f}')
assert round(se14, 4) == 0.9621 and round(t13, 4) == 2.1604 and round(t13 * se14, 3) == 2.079
assert (round(29.6 - t13 * se14, 2), round(29.6 + t13 * se14, 2)) == (27.52, 31.68)
assert round(2 * t13 * se14, 2) == 4.16
assert (round(29.6 - z95 * se14, 2), round(29.6 + z95 * se14, 2)) == (27.71, 31.49)
assert round(1 - z95 / t13, 2) == 0.09 and round(cov_z, 3) == 0.928
# Problem 2: n = 2. t with 1 df is Cauchy; quantiles are tangents.
for p, shown in ((0.95, 6.314), (0.975, 12.706), (0.995, 63.657)):
    q = math.tan(math.pi * (p - 0.5))
    assert round(q, 3) == shown and abs(q - sd.t(p, 1)) < 1e-6 * q
    assert abs(0.5 + math.atan(q) / math.pi - sd.t_cdf(q, 1)) < 1e-9
x2 = d[:2]
se2 = x2.std(ddof=1) / math.sqrt(2)
m2 = math.tan(math.pi * 0.475) * se2
print(f'P2: first two differences {x2.tolist()}: mean {x2.mean():.1f}, SE {se2:.1f} = |x1 - x2|/2, '
      f'margin {m2:.2f}, interval [{x2.mean() - m2:.2f}, {x2.mean() + m2:.2f}]')
assert abs(se2 - abs(x2[0] - x2[1]) / 2) < 1e-12 and round(se2, 6) == 0.6 and round(m2, 2) == 7.62
assert (round(x2.mean() - m2, 2), round(x2.mean() + m2, 2)) == (-5.82, 9.42)
assert round(sd.t(0.975, 9) * se, 2) == 0.88
print('reference pass checks passed')

# Second-opinion pass (Nov 2026): headline numbers asserted.
# Coverage tables, as printed on the page (medians of 30 runs).
page_cov = {
    'normal': {3: (0.810, 0.949), 5: (0.879, 0.951), 10: (0.920, 0.950), 20: (0.935, None), 30: (0.941, 0.950),
               50: (0.945, None), 100: (0.948, 0.951)},
    'sbp': {3: (0.795, 0.939), 5: (0.859, 0.934), 10: (0.904, 0.936), 30: (0.933, 0.943), 100: (0.945, 0.948)},
    'lognormal': {3: (0.675, 0.837), 5: (0.741, 0.821), 10: (0.808, 0.840), 30: (0.873, 0.883), 100: (0.915, 0.917)},
}
for kind, rows in page_cov.items():
    for nn, (cz_, ct_) in rows.items():
        got = cov[f'{kind}_{nn}']
        assert abs(got['z'][0] - cz_) < 0.0006, (kind, nn, got['z'][0])
        if ct_ is not None:
            assert abs(got['t'][0] - ct_) < 0.0006, (kind, nn, got['t'][0])
# The simulations use z_0.975 = 1.959964; with 1.96 itself the exact normal-population coverage
# P(|T_(n-1)| <= c) is the same to three decimals at every n of the table.
for nn in NS + (14,):
    a_ = 2 * sd.t_cdf(1.96, nn - 1) - 1
    b_ = 2 * sd.t_cdf(z95, nn - 1) - 1
    assert round(a_, 3) == round(b_, 3) and abs(a_ - b_) < 2e-5, nn
assert (round(29.6 - 1.96 * se14, 2), round(29.6 + 1.96 * se14, 2)) == (27.71, 31.49)
# Correlations of xbar and s (one run, seed 0) and the lognormal misses (one run, seed 1).
corr = {}
for kind in ('normal', 'sbp', 'lognormal'):
    r = np.random.default_rng(0)
    x, _ = draw(kind, r, (REPS, 10))
    corr[kind] = np.corrcoef(x.mean(axis=1), x.std(axis=1, ddof=1))[0, 1]
assert (round(corr['normal'], 2), round(corr['sbp'], 2), round(corr['lognormal'], 2)) == (-0.02, 0.55, 0.88)
r = np.random.default_rng(1)
x, mu = draw('lognormal', r, (REPS, 10))
xb = x.mean(axis=1)
sem = x.std(axis=1, ddof=1) / math.sqrt(10)
tq = sd.t(0.975, 9)
assert round(np.mean(xb + tq * sem < mu), 3) == 0.163 and round(np.mean(xb - tq * sem > mu), 3) == 0.001
assert round(1 - cov['lognormal_10']['t'][0], 3) == 0.160
# Student's ratio and the 1908 figures.
assert round(z_student, 3) == 1.354 and round(t_stat, 3) == 4.062 and round(sd.t_cdf(t_stat, 9), 5) == 0.99858
assert round(m1, 3) == 0.998 and round(m0, 3) == 0.798
print('second-opinion asserts passed')
