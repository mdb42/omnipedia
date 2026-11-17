"""Numbers for the MTH 645 article type-i-and-type-ii-errors.

Populations: a standard normal population, and the NHANES 2017-2018 systolic blood pressure
population (statdata.nhanes_sbp), all adults and the 1,923 aged 60 and over.
Part 1: Type I error rate of the t test at alpha = 0.05 when H0 is true (two-sided, and each
  one-sided direction), normal and blood pressure populations, n = 5, 10, 25, 100.
Part 2: distribution of p-values when H0 is true (normal, n = 10) and when it is false (aged 60+
  tested against the all-adult mean, n = 10 and 25): decile shares, for the figure.
Part 3: Type II error rate for the aged-60+ test (true difference 10.49 mm Hg), by simulation
  from the real population and by the noncentral t for a normal population; and the trade-off
  with alpha at n = 25.
Part 4: optional stopping: a t test after every 10 observations up to 100, stopping at the
  first p < 0.05, when H0 is true (normal population).
Part 5: the share of "significant" results that are false positives, by Bayes' rule.
Simulations: 30 seeds x 10,000 samples, median and IQR.
Writes data/type-i-and-type-ii-errors.json for the figure script.

Run: python tools/experiments/applied-statistics/type-i-and-type-ii-errors.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'type-i-and-type-ii-errors'
SEEDS = range(30)
REPS = 10_000


def tstats(x, mu0):
    n = x.shape[1]
    return (x.mean(axis=1) - mu0) / (x.std(axis=1, ddof=1) / math.sqrt(n))


def pvals(tt, df):
    return np.array([2 * (1 - sd.t_cdf(abs(v), df)) for v in tt])


pop, age = sd.nhanes_sbp()
mu = pop.mean()
old = pop[age >= 60]
mu_old, sd_old = old.mean(), old.std()
delta = mu_old - mu
print(f'all adults mu = {mu:.2f}; aged 60+ mean = {mu_old:.2f}, SD = {sd_old:.2f}; difference {delta:.2f}; '
      f'delta/sigma = {delta / sd_old:.4f}')
print(f'aged 60+: N = {len(old)}, skewness = {((old - mu_old) ** 3).mean() / sd_old ** 3:.2f}')

print('\n=== Part 1: Type I error rate, alpha = 0.05 ===')
for kind in ('normal', 'sbp'):
    for n in (5, 10, 25, 100):
        two, lo, hi = [], [], []
        c2, c1 = sd.t(0.975, n - 1), sd.t(0.95, n - 1)
        for seed in SEEDS:
            r = np.random.default_rng(2000 + seed)
            if kind == 'normal':
                x, m0 = r.standard_normal((REPS, n)), 0.0
            else:
                x, m0 = r.choice(pop, (REPS, n)), mu
            tt = tstats(x, m0)
            two.append(sd.share(np.abs(tt) > c2))
            hi.append(sd.share(tt > c1))   # H_A: mu > mu0
            lo.append(sd.share(tt < -c1))  # H_A: mu < mu0
        a, b, c = sd.median_iqr(two), sd.median_iqr(hi), sd.median_iqr(lo)
        print(f'{kind:6s} n = {n:3d}: two-sided {a[0]:.4f} (IQR {a[1]:.4f}-{a[2]:.4f}); '
              f'upper-tailed {b[0]:.4f}; lower-tailed {c[0]:.4f}')

print('\n=== Part 2: distribution of p-values ===')
edges = np.linspace(0, 1, 21)
hist = {}
for name, n in (('null', 10), ('alt10', 10), ('alt25', 25)):
    shares = []
    small = []
    for seed in SEEDS:
        r = np.random.default_rng(3000 + seed)
        if name == 'null':
            tt = tstats(r.standard_normal((REPS, n)), 0.0)
        else:
            tt = tstats(r.choice(old, (REPS, n)), mu)
        pp = pvals(tt, n - 1)
        shares.append([sd.share(k, REPS) for k in np.histogram(pp, edges)[0]])
        small.append([sd.share(pp < 0.05), sd.share(pp < 0.01), sd.share(pp > 0.5)])
    shares = [sd.median_iqr(col)[0] for col in zip(*shares)]   # medians over the seeds, bin by bin (exact)
    small = [sd.median_iqr(col)[0] for col in zip(*small)]
    hist[name] = shares
    print(f'{name}: n = {n}; share p < 0.05 = {small[0]:.4f}, p < 0.01 = {small[1]:.4f}, p > 0.5 = {small[2]:.4f}')
    print('   shares in 0.05-wide bins:', [round(v, 3) for v in shares])

print('\n=== Part 3: Type II error, aged 60+ vs all-adult mean ===')
beta_tab = []
for n in (5, 10, 25, 50):
    sims = []
    c2 = sd.t(0.975, n - 1)
    for seed in SEEDS:
        r = np.random.default_rng(4000 + seed)
        tt = tstats(r.choice(old, (REPS, n)), mu)
        sims.append(sd.share(np.abs(tt) <= c2))
    m, q1, q3 = sd.median_iqr(sims)
    th = 1 - sd.t_test_power(delta / sd_old, n, 0.05)
    zth = 1 - sd.z_test_power(delta / sd_old, n, 0.05)
    beta_tab.append((n, m, th))
    print(f'n = {n:2d}: beta simulated {m:.4f} (IQR {q1:.4f}-{q3:.4f}); normal theory (t) {th:.4f}; '
          f'z test with sigma known {zth:.4f}')

print('\n alpha trade-off at n = 25:')
trade = []
for a in (0.10, 0.05, 0.01, 0.001):
    sims = []
    c2 = sd.t(1 - a / 2, 24)
    for seed in SEEDS:
        r = np.random.default_rng(4500 + seed)
        tt = tstats(r.choice(old, (REPS, 25)), mu)
        sims.append(sd.share(np.abs(tt) <= c2))
    m, q1, q3 = sd.median_iqr(sims)
    th = 1 - sd.t_test_power(delta / sd_old, 25, a)
    trade.append((a, m, th))
    print(f'  alpha = {a}: t_(24,1-a/2) = {c2:.3f}; beta simulated {m:.4f} (IQR {q1:.4f}-{q3:.4f}); '
          f'normal theory {th:.4f}')

print('\n=== Part 4: optional stopping (normal population, H0 true) ===')
looks = list(range(10, 101, 10))
cum = []
for seed in SEEDS:
    r = np.random.default_rng(5000 + seed)
    x = r.standard_normal((REPS, 100))
    rejected = np.zeros(REPS, bool)
    row = []
    for k in looks:
        tt = tstats(x[:, :k], 0.0)
        rejected |= np.abs(tt) > sd.t(0.975, k - 1)
        row.append(sd.share(rejected))
    cum.append(row)
stop = [sd.median_iqr(col) for col in zip(*cum)]             # per look: median, quartiles over the seeds (exact)
med = [v[0] for v in stop]
for k, (v, a, b) in zip(looks, stop):
    print(f'  stop at first p < 0.05 among looks up to n = {k:3d}: Type I error {v:.4f} (IQR {a:.4f}-{b:.4f})')
# looking after every observation from 10 to 100
every = []
for seed in SEEDS:
    r = np.random.default_rng(5500 + seed)
    x = r.standard_normal((REPS, 100))
    cs = np.cumsum(x, axis=1)
    cs2 = np.cumsum(x * x, axis=1)
    rejected = np.zeros(REPS, bool)
    for k in range(10, 101):
        m = cs[:, k - 1] / k
        v = (cs2[:, k - 1] - k * m * m) / (k - 1)
        tt = m / np.sqrt(v / k)
        rejected |= np.abs(tt) > sd.t(0.975, k - 1)
    every.append(sd.share(rejected))
m, q1, q3 = sd.median_iqr(every)
print(f'  look after every observation from 10 to 100: Type I error {m:.4f} (IQR {q1:.4f}-{q3:.4f})')

print('\n=== Part 5: false positives among significant results ===')
for prior in (0.5, 0.1):
    for power in (0.8, 0.25):
        tp = prior * power
        fp = (1 - prior) * 0.05
        print(f'  share of tested hypotheses with a real effect {prior}, power {power}, alpha 0.05: '
              f'significant = {tp + fp:.4f} of all tests; false share among them = {fp / (tp + fp):.3f}')

sd.save(SLUG, {
    'edges': edges.tolist(), 'hist': hist, 'looks': looks, 'stop': med,
    'delta': delta, 'sd_old': sd_old,
})

print('\n== Reference pass (Nov 2026)')
# Every number added to the article is recomputed and asserted here.
Phi = sd.N01.cdf
# One-sided p-values are uniform under H0 too (normal samples of 10, 200,000 samples).
rr = np.random.default_rng(99)
tt0 = tstats(rr.standard_normal((200_000, 10)), 0.0)
p_up = 1 - np.array([sd.t_cdf(v, 9) for v in tt0[:50_000]])
for a in (0.01, 0.05, 0.3, 0.65):
    assert abs(np.mean(p_up <= a) - a) < 0.006
    assert np.array_equal(p_up <= a, tt0[:50_000] >= sd.t(1 - a, 9))
# A one-sided 5% test whose side is chosen after looking rejects exactly when |t| >= t_(n-1,0.95).
c1 = sd.t(0.95, 9)
chosen = np.where(tt0 > 0, tt0 >= c1, tt0 <= -c1)
assert abs(chosen.mean() - 0.10) < 0.003
print(f'side chosen after looking, H0 true: rejection rate {chosen.mean():.4f}')
# Example (where a null p-value lands) and the many-tests arithmetic.
assert round(1 - 0.95 ** 2, 4) == 0.0975 and round(1 - 0.95 ** 10, 2) == 0.40

# Problem 1: beta of the z version of the older-adult test at n = 25.
lam25 = delta / sd_old * 5
z975, z995 = sd.z(0.975), sd.z(0.995)
b05 = Phi(z975 - lam25) - Phi(-z975 - lam25)
b01 = Phi(z995 - lam25) - Phi(-z995 - lam25)
print(f'P1: lambda = {lam25:.3f}; alpha 0.05: Phi({z975 - lam25:.3f}) - Phi({-z975 - lam25:.3f}) = '
      f'{Phi(z975 - lam25):.4f} - {Phi(-z975 - lam25):.6f} = {b05:.3f}; alpha 0.01: Phi({z995 - lam25:.3f}) - '
      f'Phi({-z995 - lam25:.3f}) = {b01:.3f}; t-test theory {1 - sd.t_test_power(delta / sd_old, 25, 0.05):.3f} '
      f'and {1 - sd.t_test_power(delta / sd_old, 25, 0.01):.3f}')
assert round(lam25, 3) == 2.494 and round(b05, 3) == 0.297 and round(b01, 3) == 0.532
# Review (Nov 2026): the solution as printed, from the inputs as printed (four decimals).
assert round(delta, 4) == 10.4883 and round(sd_old, 3) == 21.024 and round(21.024 / 5, 4) == 4.2048
assert round(10.4883 / 4.2048, 4) == 2.4944 == round(lam25, 4)
assert round(z975, 4) == 1.9600 and round(z995, 4) == 2.5758
assert round(1.9600 - 2.4944, 4) == -0.5344 and round(-1.9600 - 2.4944, 4) == -4.4544
assert round(Phi(-0.5344), 4) == 0.2965 and round(Phi(-4.4544), 6) == 0.000004
assert round(Phi(-0.5344) - Phi(-4.4544), 3) == 0.297
assert round(2.5758 - 2.4944, 4) == 0.0814 and round(-2.5758 - 2.4944, 4) == -5.0702
assert round(Phi(0.0814), 4) == 0.5324 and round(Phi(-5.0702), 7) == 0.0000002
assert round(Phi(0.0814) - Phi(-5.0702), 3) == 0.532
lam_r = 10.49 / (21.02 / 5)
assert round(lam_r, 3) == 2.495 and round(Phi(z975 - lam_r) - Phi(-z975 - lam_r), 3) == 0.296
# The likelihood ratio of the Neyman-Pearson paragraph: the closed form against a direct computation,
# and its monotonicity in the sample mean (normal samples of 8, sigma 1.5, mu0 = 1, mu1 = 1.7).
xs8 = rr.normal(1.2, 1.5, (2000, 8))


def loglik(xv, m):
    return -((xv - m) ** 2).sum(axis=1) / (2 * 1.5 ** 2)


direct = loglik(xs8, 1.7) - loglik(xs8, 1.0)
closed = 8 * (1.7 - 1.0) * xs8.mean(axis=1) / 1.5 ** 2 - 8 * (1.7 ** 2 - 1.0 ** 2) / (2 * 1.5 ** 2)
order = np.argsort(xs8.mean(axis=1))
assert np.allclose(direct, closed) and np.all(np.diff(direct[order]) >= -1e-9)
# The skewed population's p-values are not uniform: the two-sided rate at n = 5 printed in Part 1.
r5 = np.random.default_rng(2000)
assert np.mean(np.abs(tstats(r5.choice(pop, (REPS, 5)), mu)) > sd.t(0.975, 4)) > 0.058
assert round(1 - sd.t_test_power(delta / sd_old, 25, 0.05), 3) == 0.332
assert round(1 - sd.t_test_power(delta / sd_old, 25, 0.01), 3) == 0.600
assert abs(b05 - (1 - sd.z_test_power(delta / sd_old, 25, 0.05))) < 1e-12
# Problem 2: many independent tests of true null hypotheses.
m_half = next(m for m in range(1, 100) if 1 - 0.95 ** m > 0.5)
print(f'P2: 1 - 0.95^13 = {1 - 0.95 ** 13:.3f}, 1 - 0.95^14 = {1 - 0.95 ** 14:.3f}; ln 0.5 / ln 0.95 = '
      f'{math.log(0.5) / math.log(0.95):.2f}; ten tests at 0.005: {1 - 0.995 ** 10:.4f}; '
      f'both of two p <= 0.05: {0.05 ** 2:.4f}')
assert m_half == 14 and round(1 - 0.95 ** 13, 3) == 0.487 and round(1 - 0.95 ** 14, 3) == 0.512
assert round(math.log(0.5) / math.log(0.95), 2) == 13.51 and round(1 - 0.995 ** 10, 4) == 0.0489
# Problem 3: the share of significant results that are false.


def false_share(prior, power, alpha):
    return (1 - prior) * alpha / ((1 - prior) * alpha + prior * power)


print(f'P3: prior 0.2, power 0.5: alpha 0.05 -> {false_share(0.2, 0.5, 0.05):.3f}; alpha 0.005 -> '
      f'{false_share(0.2, 0.5, 0.005):.3f}; prior 0.1, power 0.8, alpha 0.05 -> {false_share(0.1, 0.8, 0.05):.3f}')
assert round(false_share(0.2, 0.5, 0.05), 3) == 0.286 and round(false_share(0.2, 0.5, 0.005), 3) == 0.038
assert round(false_share(0.1, 0.8, 0.05), 3) == 0.360
assert round(40 / 140, 3) == round(false_share(0.2, 0.5, 0.05), 3) and round(4 / 104, 3) == round(false_share(0.2, 0.5, 0.005), 3)
print('reference pass checks passed')
