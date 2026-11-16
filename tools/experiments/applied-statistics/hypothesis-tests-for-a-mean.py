"""Numbers for the MTH 645 article hypothesis-tests-for-a-mean.

Part 1: the one-sample t test on Student's sleep data (statdata.SLEEP), two- and one-sided,
  with critical values, and the sign argument Fisher (1925) gave beside it.
Part 2: z and t tests on samples from the NHANES 2017-2018 systolic blood pressure population
  (statdata.nhanes_sbp): a sample of 25 from all adults (seed 1, the sample used in
  confidence-intervals-and-coverage) tested against the true mean, and a sample of 25 from the
  adults aged 60 and over (seed 1) tested against the all-adult mean.
Part 3: tests and intervals: the two-sided p-value of the sleep data as a function of the
  hypothesized mean mu0 (the endpoints where p = 0.05 are the 95% t interval).
Part 4: what a p-value does not measure (ASA principle 5): median p-value and share of
  samples with p < 0.05 for a 1.36 mm Hg difference with n = 5,000 and a 10.5 mm Hg
  difference with n = 10 (30 seeds x 10,000 samples, or x 2,000 samples for n = 5,000).
Writes data/hypothesis-tests-for-a-mean.json for the figure script.

Run: python tools/experiments/applied-statistics/hypothesis-tests-for-a-mean.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'hypothesis-tests-for-a-mean'
SEEDS = range(30)
REPS = 10_000


def p_two(tstat, df):
    return 2 * (1 - sd.t_cdf(abs(tstat), df))


print('=== Part 1: Student\'s sleep data, H0: mu = 0 ===')
d = sd.sleep_differences()
n = len(d)
dbar, s = d.mean(), d.std(ddof=1)
se = s / math.sqrt(n)
tst = dbar / se
print(f'n = {n}, dbar = {dbar:.3f}, s_d = {s:.4f}, SE = {se:.4f}, t = {tst:.3f}, df = {n - 1}')
print(f'two-sided p = 2 P(T_9 >= {tst:.3f}) = {p_two(tst, 9):.5f}')
print(f'one-sided p (H_A: mu > 0) = {1 - sd.t_cdf(tst, 9):.5f}')
for p in (0.95, 0.975, 0.995, 0.9995):
    print(f'  t_(9,{p}) = {sd.t(p, 9):.4f}')
print(f'z test with s in place of sigma: p = {2 * (1 - sd.N01.cdf(tst)):.6f}')
print(f'Fisher\'s sign argument: 9 nonzero differences all positive; P(all 9 same sign) = 2/512 = {2 / 512:.4f}')
print(f'drug 1 alone (H0: mu = 0): ', end='')
d1 = np.array([a for _, a, _ in sd.SLEEP])
t1 = d1.mean() / (d1.std(ddof=1) / math.sqrt(10))
print(f'mean {d1.mean():.3f}, s {d1.std(ddof=1):.4f}, t = {t1:.3f}, two-sided p = {p_two(t1, 9):.4f}')

print('\n=== Part 2: NHANES samples ===')
pop, age = sd.nhanes_sbp()
mu, sigma = pop.mean(), pop.std()
old = pop[age >= 60]
print(f'population: mu = {mu:.2f}, sigma = {sigma:.2f}; aged 60+: N = {len(old)}, mean = {old.mean():.2f}, '
      f'SD = {old.std():.2f}')
rng = np.random.default_rng(1)
x = rng.choice(pop, 25)
xbar = x.mean()
zst = (xbar - mu) / (sigma / 5)
print(f'(a) all adults, n = 25 (seed 1): xbar = {xbar:.2f}; z = ({xbar:.2f} - {mu:.2f}) / ({sigma:.2f}/5) '
      f'= {zst:.3f}; two-sided p = {2 * (1 - sd.N01.cdf(abs(zst))):.3f}')
print(f'    95% z interval [{xbar - 1.959964 * sigma / 5:.2f}, {xbar + 1.959964 * sigma / 5:.2f}]')
xs = x.std(ddof=1)
tx = (xbar - mu) / (xs / 5)
print(f'    t version: s = {xs:.2f}, t = {tx:.3f}, p = {p_two(tx, 24):.3f}')
rng = np.random.default_rng(1)
y = rng.choice(old, 25)
yb, ys = y.mean(), y.std(ddof=1)
ty = (yb - mu) / (ys / 5)
t24 = sd.t(0.975, 24)
print(f'(b) aged 60+, n = 25 (seed 1): ybar = {yb:.2f}, s = {ys:.2f}, SE = {ys / 5:.3f}, '
      f't = ({yb:.2f} - {mu:.2f}) / {ys / 5:.3f} = {ty:.3f}, df 24')
print(f'    t_(24,0.975) = {t24:.4f}; two-sided p = {p_two(ty, 24):.5f}; one-sided p = {1 - sd.t_cdf(ty, 24):.5f}')
print(f'    95% t interval [{yb - t24 * ys / 5:.2f}, {yb + t24 * ys / 5:.2f}]')

print('\n=== Part 3: p-value as a function of mu0 (sleep data) ===')
grid = np.round(np.arange(-0.5, 3.7001, 0.01), 3)
pf = [p_two((dbar - m0) / se, 9) for m0 in grid]
t975 = sd.t(0.975, 9)
print(f'95% t interval: [{dbar - t975 * se:.3f}, {dbar + t975 * se:.3f}]')
for m0 in (0.0, 0.5, 0.7, 1.0, 1.58, 2.0, 2.46, 3.0):
    print(f'  mu0 = {m0:.2f}: two-sided p = {p_two((dbar - m0) / se, 9):.4f}')
t995 = sd.t(0.995, 9)
print(f'99% t interval: [{dbar - t995 * se:.3f}, {dbar + t995 * se:.3f}]')

print('\n=== Part 4: p-values do not measure effect size ===')
mu0_small = 125.0
res = []
for seed in SEEDS:
    r = np.random.default_rng(1000 + seed)
    for _ in range(10):  # 2,000 samples of 5,000 per seed, in chunks to limit memory
        xx = r.choice(pop, (200, 5000))
        tt = (xx.mean(axis=1) - mu0_small) / (xx.std(axis=1, ddof=1) / math.sqrt(5000))
        res.append(tt)
tt = np.concatenate(res)
ps = np.array([p_two(v, 4999) for v in tt])
print(f'(a) all adults, n = 5,000, H0: mu = {mu0_small} (true mean {mu:.2f}, difference {mu - mu0_small:.2f}): '
      f'median t = {np.median(tt):.2f}, median p = {np.median(ps):.2e}, share p < 0.05 = {(ps < 0.05).mean():.3f}')
print(f'    expected t ~ {(mu - mu0_small) / (sigma / math.sqrt(5000)):.2f}')
meds, shares = [], []
for seed in SEEDS:
    r = np.random.default_rng(1100 + seed)
    yy = r.choice(old, (REPS, 10))
    tt = (yy.mean(axis=1) - mu) / (yy.std(axis=1, ddof=1) / math.sqrt(10))
    pp = 2 * (1 - np.array([sd.t_cdf(abs(v), 9) for v in tt]))
    meds.append(np.median(pp))
    shares.append((pp < 0.05).mean())
m, q1, q3 = sd.median_iqr(meds)
m2, a2, b2 = sd.median_iqr(shares)
print(f'(b) aged 60+, n = 10, H0: mu = {mu:.2f} (true difference {old.mean() - mu:.2f}): median p = {m:.3f} '
      f'(IQR of run medians {q1:.3f}-{q3:.3f}); share p < 0.05 = {m2:.3f} (IQR {a2:.3f}-{b2:.3f})')

sd.save(SLUG, {
    'dbar': dbar, 'se': se, 't': tst, 't975': t975,
    'grid': grid.tolist(), 'pfun': pf,
})

print('\n== Reference pass (Nov 2026)')
# Worked problems (course text exercises). Every number added to the article is recomputed and
# asserted here.
Phi = sd.N01.cdf
# The composite null: for mu <= mu0 the statistic computed at mu0 is at most the pivot T, so the
# chance of rejecting is at most alpha. Checked by simulation (normal samples of 10, mu = mu0 - 0.3).
rr = np.random.default_rng(77)
xx = rr.normal(-0.3, 1.0, (200_000, 10))
sem = xx.std(axis=1, ddof=1) / math.sqrt(10)
t_at_mu0 = xx.mean(axis=1) / sem                # mu0 = 0
t_pivot = (xx.mean(axis=1) + 0.3) / sem
# (t_at_mu0 <= t_pivot holds by algebra; the check that can fail is the rejection rate below, and the
# same for the z version with sigma = 1 known.)
z_at_mu0 = xx.mean(axis=1) * math.sqrt(10)
print(f'composite null, z test: P(reject) = {np.mean(z_at_mu0 >= sd.z(0.95)):.4f}')
assert np.mean(z_at_mu0 >= sd.z(0.95)) < 0.05
c95 = sd.t(0.95, 9)
print(f'composite null, mu = mu0 - 0.3 sigma, n = 10: P(reject) = {np.mean(t_at_mu0 >= c95):.4f} <= '
      f'P(T >= c) = {np.mean(t_pivot >= c95):.4f}')
assert np.mean(t_at_mu0 >= c95) < np.mean(t_pivot >= c95) < 0.053

# Problem 1: diastolic pressure, z test.
se1 = 9.1 / math.sqrt(10)
z1 = (84 - 74.4) / se1
p1 = 2 * (1 - Phi(z1))
print(f'P1: SE {se1:.4f}, z = {z1:.3f}, 1 - Phi = {1 - Phi(z1):.6f}, p = {p1:.5f}; z_0.995 = {sd.z(0.995):.3f}')
assert round(se1, 4) == 2.8777 and round(z1, 3) == 3.336 and round(1 - Phi(z1), 6) == 0.000425
assert round(p1, 5) == 0.00085 and round(p1, 4) == 0.0008 and round(sd.z(0.995), 3) == 2.576 < z1
# Problem 2: white blood cell counts, lower-tailed t test.
se2 = 3204 / math.sqrt(15)
t2 = (4476 - 7250) / se2
p2 = sd.t_cdf(t2, 14)
print(f'P2: SE {se2:.2f}, t = {t2:.3f}, p = {p2:.4f}; -t_(14,0.95) = {-sd.t(0.95, 14):.3f}; s/mean = {3204 / 4476:.3f}')
assert round(se2, 2) == 827.27 and round(t2, 3) == -3.353 and round(p2, 4) == 0.0024
assert round(sd.t(0.95, 14), 3) == 1.761 and 3204 / 4476 > 2 / 3
# Problem 3: body mass index, interval and test.
se3 = 2.7 / math.sqrt(58)
t57 = sd.t(0.975, 57)
t3 = (25.0 - 24.0) / se3
p3 = p_two(t3, 57)
print(f'P3: SE {se3:.4f}, t_(57,0.975) = {t57:.4f}, margin {t57 * se3:.3f}, interval '
      f'[{25 - t57 * se3:.2f}, {25 + t57 * se3:.2f}]; t = {t3:.3f}, p = {p3:.4f}')
assert round(se3, 4) == 0.3545 and round(t57, 4) == 2.0025 and round(t57 * se3, 3) == 0.710
assert (round(25 - t57 * se3, 2), round(25 + t57 * se3, 2)) == (24.29, 25.71)
assert round(t3, 3) == 2.821 and round(p3, 4) == 0.0066
assert (round(25 - t57 * se3 - 24, 2), round(25 + t57 * se3 - 24, 2)) == (0.29, 1.71)
# Problem 4: blood pressure after a coronary event, two t tests at 0.10.
c85 = sd.t(0.95, 85)
se4s, se4d = 24.4 / math.sqrt(86), 16.0 / math.sqrt(86)
t4s, t4d = (143 - 136) / se4s, (87 - 84) / se4d
p4s, p4d = p_two(t4s, 85), p_two(t4d, 85)
print(f'P4: t_(85,0.95) = {c85:.3f}; systolic SE {se4s:.4f}, t = {t4s:.3f}, p = {p4s:.4f}; '
      f'diastolic SE {se4d:.4f}, t = {t4d:.3f}, p = {p4d:.4f}')
assert round(c85, 3) == 1.663 and round(se4s, 4) == 2.6311 and round(t4s, 3) == 2.660 and round(p4s, 4) == 0.0093
assert round(se4d, 4) == 1.7253 and round(t4d, 3) == 1.739 and round(p4d, 3) == 0.086
assert p4s < 0.01 and 0.05 < p4d < 0.10
# Problem 5: percentage of ideal body weight, 18 values.
w = np.array([107, 119, 99, 114, 120, 104, 88, 114, 124, 116, 101, 121, 152, 100, 125, 114, 95, 117], float)
n5 = len(w)
ss5 = ((w - w.mean()) ** 2).sum()
s5 = w.std(ddof=1)
se5 = s5 / math.sqrt(n5)
t5 = (w.mean() - 100) / se5
p5 = p_two(t5, n5 - 1)
t17 = sd.t(0.975, 17)
w17 = w[w != 152]
t5b = (w17.mean() - 100) / (w17.std(ddof=1) / math.sqrt(17))
print(f'P5: n = {n5}, sum {w.sum():.0f}, mean {w.mean():.2f}, SS {ss5:.2f}, s^2 {ss5 / 17:.2f}, s {s5:.2f}, '
      f'SE {se5:.3f}, t = {t5:.3f}, p = {p5:.4f}, t_(17,0.975) = {t17:.3f}, interval '
      f'[{w.mean() - t17 * se5:.2f}, {w.mean() + t17 * se5:.2f}]; without 152: mean {w17.mean():.2f}, '
      f't = {t5b:.3f}, p = {p_two(t5b, 16):.5f}')
assert n5 == 18 and w.sum() == 2030 and round(w.mean(), 2) == 112.78 and round(ss5, 2) == 3537.11
assert round(ss5 / 17, 2) == 208.07 and round(s5, 2) == 14.42 and round(se5, 3) == 3.400
assert round(t5, 3) == 3.758 and round(p5, 4) == 0.0016 and round(t17, 3) == 2.110
assert (round(w.mean() - t17 * se5, 2), round(w.mean() + t17 * se5, 2)) == (105.60, 119.95)
assert len(w17) == 17 and round(w17.mean(), 2) == 110.47 and round(t5b, 2) == 3.95 and t5b > t5
se5b = w17.std(ddof=1) / math.sqrt(17)
assert round(se5b, 2) == 2.65 and round(se5, 2) == 3.40 and se5b / se5 < (w17.mean() - 100) / (w.mean() - 100)
# Review (Nov 2026): the printed quotients reproduce from the printed inputs.
assert round(20.12 / 5, 3) == 4.024 and round(2.52 / 4.024, 3) == 0.626 == round(zst, 3)
assert round(18.76 / 5, 3) == 3.752 and round(6.83 / 3.752, 3) == 1.820 == round(ty, 3)
assert round(sd.t(0.995, 9), 3) == 3.250 and round(p_two(3.250, 9), 3) == 0.010
print('reference pass checks passed')
