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

print('\n== Reference pass (Nov 2026)')
# General claims completed in the body, checked on cases.
# aX + b ~ N(a mu + b, |a| sigma), a < 0 included: P(aX + b <= y) against the stated normal.
for a_, b_ in [(2.0, 3.0), (-1.5, 4.0), (1 / 2.54, 0.0)]:
    Xd, Yd = NormalDist(10, 2), NormalDist(a_ * 10 + b_, abs(a_) * 2)
    for y in (-20.0, 0.0, 7.5, 20.0, 31.0):
        lhs = Xd.cdf((y - b_) / a_) if a_ > 0 else 1 - Xd.cdf((y - b_) / a_)
        assert abs(lhs - Yd.cdf(y)) < 1e-12
for z in (0.3, 1.0, 1.96, 2.5):
    assert abs(N01.cdf(-z) - (1 - N01.cdf(z))) < 1e-15           # symmetry
# Box-Cox: (y^lambda - 1)/lambda -> ln y as lambda -> 0, and it is increasing in y.
for y in (0.5, 2.0, 126.36):
    assert abs((y ** 1e-8 - 1) / 1e-8 - math.log(y)) < 1e-6
for lb in (-2, -1, -0.5, 0.5, 1, 2):
    ys = np.array([0.5, 1.0, 2.0, 100.0, 180.0])
    assert np.all(np.diff((ys ** lb - 1) / lb) > 0)

print('-- Worked problems')
# Problem 1: weights of adult males, N(172.2, 29.8) pounds.
Wd = NormalDist(172.2, 29.8)
z130, z210 = (130 - 172.2) / 29.8, (210 - 172.2) / 29.8
p_lo, p_hi = Wd.cdf(130), 1 - Wd.cdf(210)
p_out = p_lo + p_hi
two = math.comb(5, 2) * p_out ** 2 * (1 - p_out) ** 3
none = (1 - p_out) ** 5
print(f'P1: z(130) = {z130:.3f}; P(W < 130) = {p_lo:.4f}; z(210) = {z210:.3f}; P(W > 210) = {p_hi:.4f}; '
      f'outside {p_out:.4f}; inside {1 - p_out:.4f}; p^2 = {p_out ** 2:.5f}; (1-p)^3 = {(1 - p_out) ** 3:.5f}; '
      f'P(exactly 2 of 5) = {two:.4f}; (1-p)^5 = {none:.4f}; P(at least one) = {1 - none:.4f}')
assert round(z130, 3) == -1.416 and round(z210, 3) == 1.268
assert round(p_lo, 4) == 0.0784 and round(p_hi, 4) == 0.1023 and round(p_out, 4) == 0.1807
assert round(two, 4) == 0.1796 and round(none, 4) == 0.3692 and round(1 - none, 4) == 0.6308
# Problem 2: men's heights in inches.
mu_in, sg_in = mu / 2.54, sg / 2.54
Hin = NormalDist(mu_in, sg_in)
z75 = (75 - mu_in) / sg_in
obs75 = (men > 75 * 2.54).mean()
print(f'P2: mean {mu_in:.2f} in; SD {sg_in:.3f} in; z(75) = {z75:.3f}; P(H > 75 in) = {1 - Hin.cdf(75):.4f}; '
      f'in cm: z = {(190.5 - mu) / sg:.3f}, P = {1 - M.cdf(190.5):.4f}; observed {obs75:.4f} ({(men > 190.5).sum()} men)')
assert abs((1 - Hin.cdf(75)) - (1 - M.cdf(190.5))) < 1e-12 and abs(z75 - (190.5 - mu) / sg) < 1e-12
# Problem 3: the central 95% and the quartiles of the height model.
lo95, hi95 = mu - 1.96 * sg, mu + 1.96 * sg
in95 = ((men >= lo95) & (men <= hi95)).mean()
zq = N01.inv_cdf(0.75)
q1m, q3m = mu - zq * sg, mu + zq * sg
q1o, q3o = np.percentile(men, [25, 75])
print(f'P3: mu +- 1.96 sigma = {lo95:.2f} to {hi95:.2f}; observed share inside {in95:.4f} '
      f'({((men >= lo95) & (men <= hi95)).sum()} men); z_0.75 = {zq:.4f}; model quartiles {q1m:.2f}, {q3m:.2f}; '
      f'observed {q1o:.2f}, {q3o:.2f}; model IQR {q3m - q1m:.2f} = {2 * zq:.3f} sigma; observed IQR {q3o - q1o:.2f}')
# Problem 4: systolic pressure of 160 or more, on the raw and the log scale.
lm, ls = np.log(sbp).mean(), np.log(sbp).std()
m_raw, s_raw = sbp.mean(), sbp.std()
z_raw, z_log = (160 - m_raw) / s_raw, (math.log(160) - lm) / ls
print(f'P4: raw z = {z_raw:.3f}, P = {1 - N01.cdf(z_raw):.4f}; ln 160 = {math.log(160):.4f}; log mean {lm:.4f}, SD {ls:.5f}; '
      f'log z = {z_log:.3f}, P = {1 - N01.cdf(z_log):.4f}; observed {(sbp >= 160).mean():.4f} ({(sbp >= 160).sum()} adults); '
      f'exp(log mean) = {math.exp(lm):.2f}; observed median {np.median(sbp):.2f}; mean {m_raw:.2f}')
rm, rs = (1 / sbp).mean(), (1 / sbp).std()
z_rec = (1 / 160 - rm) / rs
print(f'P4: reciprocal mean {rm:.6f}, SD {rs:.7f}; 1/160 = {1 / 160:.5f}; z = {z_rec:.3f}; '
      f'P(1/SBP <= 1/160) = {N01.cdf(z_rec):.4f}')
assert round(mu_in, 2) == 68.32 and round(sg_in, 3) == 3.025 and round(z75, 3) == 2.208
assert round(1 - Hin.cdf(75), 4) == 0.0136 and round(obs75, 4) == 0.0131 and (men > 190.5).sum() == 33
assert round(lo95, 2) == 158.47 and round(hi95, 2) == 188.59 and round(in95, 4) == 0.9472
assert round(zq, 4) == 0.6745 and round(q1m, 2) == 168.35 and round(q3m, 2) == 178.71
assert round(q1o, 2) == 168.20 and round(q3o, 2) == 178.70 and round(q3m - q1m, 2) == 10.37
assert round(z_raw, 3) == 1.672 and round(1 - N01.cdf(z_raw), 4) == 0.0473
assert round(z_log, 3) == 1.631 and round(1 - N01.cdf(z_log), 4) == 0.0514
assert round(z_rec, 3) == -1.553 and round(N01.cdf(z_rec), 4) == 0.0602
assert round((sbp >= 160).mean(), 4) == 0.0665 and (sbp >= 160).sum() == 349
assert round(math.exp(lm), 2) == 124.87 and round(float(np.median(sbp)), 2) == 123.33
print('reference pass checks passed')
