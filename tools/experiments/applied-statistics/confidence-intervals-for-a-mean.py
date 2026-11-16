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
            cz.append(np.mean(np.abs(xb - mu) <= z95 * sem))
            ct.append(np.mean(np.abs(xb - mu) <= tq * sem))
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
# Problem 3: the rotation by hand for the first three differences.
x3 = d[:3]
w3 = helmert(3) @ x3
dev3 = x3 - x3.mean()
print(f'P3: x = {x3.tolist()}; w = {np.round(w3, 3).tolist()}; xbar = {x3.mean():.4f}; deviations '
      f'{np.round(dev3, 4).tolist()}, squares {np.round(dev3 ** 2, 4).tolist()} sum {(dev3 ** 2).sum():.4f}; '
      f'w^2 = {np.round(w3 ** 2, 4).tolist()}; sum x^2 = {(x3 ** 2).sum():.2f}; variance {x3.var(ddof=1):.4f}')
assert [round(float(v), 3) for v in w3] == [2.829, -0.849, 0.408]
assert round(x3.mean(), 4) == 1.6333 and round(math.sqrt(3) * x3.mean(), 3) == 2.829
assert [round(float(v), 4) for v in dev3] == [-0.4333, 0.7667, -0.3333]
assert [round(float(v), 4) for v in dev3 ** 2] == [0.1878, 0.5878, 0.1111]
assert [round(float(v), 4) for v in w3 ** 2] == [8.0033, 0.72, 0.1667]
assert round((dev3 ** 2).sum(), 4) == 0.8867 and round((w3[1:] ** 2).sum(), 4) == 0.8867
assert round((x3 ** 2).sum(), 2) == 8.89 and round((w3 ** 2).sum(), 2) == 8.89 and round(x3.var(ddof=1), 4) == 0.4433
# Problem 4: a 95% interval for sigma from the ten differences.
a9, b9 = chi2_q(0.025, 9), chi2_q(0.975, 9)
ss = ((d - dbar) ** 2).sum()
lo_v, hi_v = ss / b9, ss / a9
print(f'P4: chi2_9 quantiles {a9:.3f} and {b9:.3f}; sigma^2 in [{lo_v:.3f}, {hi_v:.3f}]; '
      f'sigma in [{math.sqrt(lo_v):.3f}, {math.sqrt(hi_v):.3f}]; ratio of ends {math.sqrt(hi_v / lo_v):.2f}')
assert round(a9, 3) == 2.700 and round(b9, 3) == 19.023 and round(ss, 3) == 13.616
assert (round(lo_v, 3), round(hi_v, 3)) == (0.716, 5.042)
assert (round(math.sqrt(lo_v), 3), round(math.sqrt(hi_v), 3)) == (0.846, 2.245)
assert round(math.sqrt(hi_v / lo_v), 1) == 2.7 and round(s, 3) == 1.230
print('reference pass checks passed')
