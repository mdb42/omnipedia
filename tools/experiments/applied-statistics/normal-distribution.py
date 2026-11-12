"""Numbers for the MTH 645 article normal-distribution.

Part 1: the standard normal: density at 0 and +-1, central areas within 1, 2, 3, the
  quantiles z_0.95, z_0.975, z_0.995, Phi at the table values used in the text; numerical
  integration of the density, of x f(x) and of x^2 f(x) (midpoint rule on [-12, 12]).
Part 2: men's heights (NHANES 2017-2018 adults of descdata, sex = 1): mean and SD (divisor n),
  normal-model probabilities P(H > 190), P(165 <= H <= 180) and the 90th percentile,
  against the observed shares and the observed 90th percentile (numpy linear interpolation).
Part 3: systolic pressure (all 5,247 adults): the same comparisons for P(SBP >= 140),
  P(SBP >= 180), P(SBP < 100); and the same after log and reciprocal transformations
  (model fitted on the transformed scale, probabilities of the same events).
Part 4: normal probability plots: Filliben's order statistic medians (NIST e-Handbook 1.3.3.21);
  probability plot correlation coefficient (PPCC) and skewness for men's heights, SBP,
  log SBP, 1/SBP, BMI and log BMI; Box-Cox normality plot for SBP (NIST 1.3.3.6), lambda from
  -2 to 2 in steps of 0.05; a sample of 25 men (seed 7) for a small-sample plot; and the
  PPCC of 30 seeded samples of 25 from a true normal, median and IQR.
Part 4 also: heights of all adults and of women (skewness, excess kurtosis, PPCC).
Part 5: Shapiro-Wilk test (scipy.stats.shapiro) on all men and on 30 seeded samples of 50 men:
  p-values, median and IQR, share below 0.05.
Writes data/normal-distribution.json for the figure script.

Run: python tools/experiments/applied-statistics/normal-distribution.py
"""
import math
import os
import sys
from statistics import NormalDist

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import distdata  # noqa: E402
distdata.fix_sas_zeros()
import descdata  # noqa: E402

SLUG = 'normal-distribution'
N01 = NormalDist()
out = {}

print('=== Part 1: standard normal ===')
print(f'phi(0) = {N01.pdf(0):.4f}; phi(1) = {N01.pdf(1):.4f}; 1/sqrt(2 pi) = {1 / math.sqrt(2 * math.pi):.6f}')
for k in (1, 2, 3):
    print(f'P(|Z| < {k}) = {N01.cdf(k) - N01.cdf(-k):.4f}; outside {2 * N01.cdf(-k):.4f}')
for q in (0.90, 0.95, 0.975, 0.995):
    print(f'z_{q} = {N01.inv_cdf(q):.4f}')
for z in (1.0, 1.28, 1.645, 1.96, 2.0, 2.33, -0.5, 0.25, 2.18, -1.09, 0.85):
    print(f'Phi({z}) = {N01.cdf(z):.4f}')
print(f'P(|Z| < 1.96) = {N01.cdf(1.96) - N01.cdf(-1.96):.4f}; P(|Z| < 1.645) = {N01.cdf(1.645) - N01.cdf(-1.645):.4f}')
h = 1e-4
x = np.arange(-12 + h / 2, 12, h)
f = np.exp(-x ** 2 / 2) / math.sqrt(2 * math.pi)
print(f'integral f = {(f * h).sum():.10f}; integral x f = {(x * f * h).sum():.2e}; integral x^2 f = {(x * x * f * h).sum():.10f}')

print("\n=== Part 2: men's heights ===")
D = descdata.nhanes_describe()
men = D.height[D.sex == 1].dropna().to_numpy()
mu, sg = men.mean(), men.std()
M = NormalDist(mu, sg)
print(f'n = {len(men)}; mean {mu:.2f}; SD {sg:.3f}')
z190 = (190 - mu) / sg
print(f'P(H > 190): z = {z190:.3f}; model {1 - M.cdf(190):.4f}; observed {(men > 190).mean():.4f} ({(men > 190).sum()} men)')
za, zb = (165 - mu) / sg, (180 - mu) / sg
print(f'P(165 <= H <= 180): z = {za:.3f} to {zb:.3f}; model {M.cdf(180) - M.cdf(165):.4f}; '
      f'observed {((men >= 165) & (men <= 180)).mean():.4f}')
print(f'90th percentile: model mu + 1.2816 sigma = {M.inv_cdf(0.9):.2f}; observed {np.percentile(men, 90):.2f}')
print(f'P(H < 160): model {M.cdf(160):.4f}; observed {(men < 160).mean():.4f}')
out['men'] = sorted(men.tolist())

print('\n=== Part 3: systolic pressure ===')
sbp = D.sbp.to_numpy()
events = [('>= 140', lambda v: v >= 140, 140, 'upper'), ('>= 180', lambda v: v >= 180, 180, 'upper'),
          ('< 100', lambda v: v < 100, 100, 'lower')]
for name, tf, inv in [('raw', lambda v: v, lambda v: v), ('log', np.log, np.log),
                      ('reciprocal', lambda v: 1 / v, lambda v: 1 / v)]:
    t = tf(sbp)
    m, s = t.mean(), t.std()
    G = NormalDist(m, s)
    line = []
    for ev, obs, cut, side in events:
        c = inv(cut)
        # the reciprocal reverses the order of values
        if name == 'reciprocal':
            side = 'lower' if side == 'upper' else 'upper'
        pm = 1 - G.cdf(c) if side == 'upper' else G.cdf(c)
        line.append(f'P(SBP {ev}) model {pm:.4f} observed {obs(sbp).mean():.4f}')
    print(f'{name}: mean {m:.5g}, SD {s:.5g}; ' + '; '.join(line))
print(f'SBP: n = {len(sbp)}; >= 180: {(sbp >= 180).sum()} adults; < 100: {(sbp < 100).sum()}')


def filliben(n):
    u = np.empty(n)
    u[-1] = 0.5 ** (1 / n)
    u[0] = 1 - u[-1]
    i = np.arange(2, n)
    u[1:-1] = (i - 0.3175) / (n + 0.365)
    return np.array([N01.inv_cdf(v) for v in u])


def skew(v):
    v = np.asarray(v, float)
    return ((v - v.mean()) ** 3).mean() / v.std() ** 3


def ppcc(v):
    v = np.sort(np.asarray(v, float))
    return np.corrcoef(filliben(len(v)), v)[0, 1]


print('\n=== Part 4: normal probability plots ===')
bmi = D.bmi.dropna().to_numpy()
for name, v in [("men's height", men), ('SBP', sbp), ('log SBP', np.log(sbp)), ('1/SBP', 1 / sbp),
                ('BMI', bmi), ('log BMI', np.log(bmi))]:
    print(f'{name:13s} n {len(v)}: skewness {skew(v):+.3f}, PPCC {ppcc(v):.5f}')
allh = D.height.dropna().to_numpy()
wom = D.height[D.sex == 2].dropna().to_numpy()
k4 = lambda v: ((v - v.mean()) ** 4).mean() / v.std() ** 4 - 3  # noqa: E731
for name, v in [('all adults height', allh), ("women's height", wom), ("men's height", men)]:
    print(f'{name}: n {len(v)}, mean {v.mean():.2f}, SD {v.std():.3f}, skewness {skew(v):+.3f}, '
          f'excess kurtosis {k4(v):+.3f}, PPCC {ppcc(v):.5f}')
G2 = NormalDist(sbp.mean(), sbp.std())
print(f'expected adults with SBP >= 180 under the normal model: {len(sbp) * (1 - G2.cdf(180)):.1f}')
lams = np.round(np.arange(-2, 2.0001, 0.05), 2)
q = filliben(len(sbp))
s_sorted = np.sort(sbp)
cc = []
for L in lams:
    t = np.log(s_sorted) if abs(L) < 1e-9 else (s_sorted ** L - 1) / L
    cc.append(np.corrcoef(q, t)[0, 1])
best = lams[int(np.argmax(cc))]
print(f'Box-Cox normality plot: best lambda {best:.2f}, PPCC {max(cc):.5f}; at 1: {cc[list(lams).index(1.0)]:.5f}; '
      f'at 0: {cc[list(lams).index(0.0)]:.5f}; at -1: {cc[list(lams).index(-1.0)]:.5f}')
out['boxcox'] = {'lams': lams.tolist(), 'cc': cc}
g = np.random.default_rng(7)
small = np.sort(g.choice(men, 25, replace=False))
print(f'sample of 25 men (seed 7): mean {small.mean():.2f}, PPCC {ppcc(small):.4f}')
out['small'] = small.tolist()
pp = []
for seed in range(30):
    g = np.random.default_rng(100 + seed)
    pp.append(ppcc(g.normal(size=25)))
med, q1, q3 = sd.median_iqr(pp)
print(f'PPCC of 25 true normal values: median {med:.4f} (IQR {q1:.4f} to {q3:.4f}); min {min(pp):.4f}')
out['sbp'] = sorted(sbp.tolist())

print('\n=== Part 5: Shapiro-Wilk ===')
from scipy import stats  # noqa: E402
import scipy  # noqa: E402
print('scipy', scipy.__version__)
w, pval = stats.shapiro(men)
print(f'all {len(men)} men: W = {w:.5f}, p = {pval:.3g}')
w, pval = stats.shapiro(sbp)
print(f'all {len(sbp)} SBP: W = {w:.5f}, p = {pval:.3g}')
w, pval = stats.shapiro(np.log(sbp))
print(f'log SBP: W = {w:.5f}, p = {pval:.3g}')
ps, pss = [], []
for seed in range(30):
    g = np.random.default_rng(200 + seed)
    ps.append(stats.shapiro(g.choice(men, 50, replace=False)).pvalue)
    pss.append(stats.shapiro(g.choice(sbp, 50, replace=False)).pvalue)
for name, v in [('men, n = 50', ps), ('SBP, n = 50', pss)]:
    med, q1, q3 = sd.median_iqr(v)
    print(f'{name}: p median {med:.3f} (IQR {q1:.3f} to {q3:.3f}); share < 0.05: {np.mean(np.array(v) < 0.05):.3f}')

print('\n=== Part 6: numbers for the check questions ===')
print(f'peak density of heights of men: per cm {1 / (sg * math.sqrt(2 * math.pi)):.4f}; '
      f'per meter {1 / (sg / 100 * math.sqrt(2 * math.pi)):.3f}')
print(f'10th percentile: model mu - 1.2816 sigma = {M.inv_cdf(0.1):.2f}; observed {np.percentile(men, 10):.2f}')
print(f'P(H < mu - 16.47) = P(H > 190) by symmetry: {M.cdf(2 * mu - 190):.4f}; height {2 * mu - 190:.2f}; '
      f'observed {(men < 2 * mu - 190).mean():.4f}')
sd.save(SLUG, out)
