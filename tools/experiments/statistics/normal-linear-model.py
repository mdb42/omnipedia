"""Numbers for the library article normal-linear-model (Linear Models unit).

System Python (NumPy, SciPy, pandas through lmdata.py). About 30 seconds.

Part 1: the running sample: 50 adults drawn without replacement from the unit's population
  lmdata.nhanes_lm() (5,176 NHANES 2017-2018 adults) with numpy.random.default_rng(1).
  Least squares of systolic pressure on age, female, BMI; standard errors, t statistics,
  p-values, 95% intervals; s^2; the overall F test; R^2.
Part 2: the estimate and interval for the mean pressure, and the prediction interval, at a
  60-year-old woman with BMI 30.
Part 3: the joint confidence region: Scheffe's multiplier sqrt(p F) against t.
Part 4: the population as the truth: population least-squares coefficients and residual
  variance; the noncentrality and power of the overall F test for samples of 50.
Part 5: experiment (30 seeds 0..29, 2,000 samples of 50 each): coverage of the 95% t intervals
  for the three slopes (target: the population least-squares coefficients), of the joint
  F region for all four coefficients, of the prediction interval for one further adult, and the
  same under exactly normal errors with the running sample's X (control).
Worked problems: the 12-adult hand sample (simple regression on age); the diabetes model of
  multiple-linear-regression (BMI, BP, S5, and with sex); a contrast with t and Scheffe intervals.
"""
import math
import os
import sys

from fractions import Fraction

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'data-science'))
import lmdata as lm  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page("normal-linear-model")
COLS = ['age', 'female', 'bmi']
NAMES = ['intercept', 'age', 'female', 'BMI']


def ols(X, y):
    XtX = X.T @ X
    XtXi = np.linalg.inv(XtX)
    b = XtXi @ X.T @ y
    e = y - X @ b
    n, p = X.shape
    rss = float(e @ e)
    s2 = rss / (n - p)
    se = np.sqrt(s2 * np.diag(XtXi))
    return dict(b=b, e=e, rss=rss, s2=s2, se=se, XtXi=XtXi, n=n, p=p)


def exact_quantile(v, q):
    """numpy's default (linear) quantile, in exact arithmetic on Fractions."""
    v = sorted(v)
    pos = Fraction(q) * (len(v) - 1)
    i = int(pos)
    frac = pos - i
    return v[i] if frac == 0 else v[i] + frac * (v[i + 1] - v[i])


def median_iqr(v):
    """Median and quartiles of a list of Fractions (shares = counts / replications), exact, so that
    pagecheck rounds a half-way value up from the exact rational."""
    return exact_quantile(v, Fraction(1, 2)), exact_quantile(v, Fraction(1, 4)), exact_quantile(v, Fraction(3, 4))


print('=== Part 1: the running sample ===')
pop = lm.nhanes_lm()
page.show('population size', lm.N_POP, 0, near='adults')
rng = np.random.default_rng(1)
idx = rng.choice(len(pop), 50, replace=False)
d = pop.iloc[idx].reset_index(drop=True)
X = lm.design(d, COLS)
y = d.sbp.to_numpy()
n, p = X.shape
assert (n, p) == (50, 4)
page.show('women in sample', int(d.female.sum()), 0, near='women')
page.show('mean sbp', y.mean(), 2, near='The 50 have mean pressure')
women_mean = float(y[d.female.to_numpy() == 1].mean())
print('women mean sbp', women_mean)
page.show('women mean sbp', women_mean, 2, near='whose mean pressure is')
page.show('mean age', d.age.mean(), 2)
page.show('mean bmi', d.bmi.mean(), 2)
f = ols(X, y)
b, se = f['b'], f['se']
tcrit = stats.t.ppf(0.975, n - p)
page.show('t crit 46', tcrit, 4)
for j, nm in enumerate(NAMES):
    t = b[j] / se[j]
    pv = 2 * stats.t.sf(abs(t), n - p)
    lo, hi = b[j] - tcrit * se[j], b[j] + tcrit * se[j]
    print(f'{nm}: b {b[j]:.4f} se {se[j]:.4f} t {t:.3f} p {pv:.4g} CI ({lo:.3f}, {hi:.3f})')
    if j == 0:
        page.show('b0', b[j], 2)
        page.show('se0', se[j], 2)
    if j == 1:
        page.show('b age', b[j], 4)
        page.show('se age', se[j], 4)
        page.show('t age', t, 2)
        page.show('p age', pv, 4)
        page.show('CI age lo', lo, 3)
        page.show('CI age hi', hi, 3)
        T_AGE = t
    if j == 2:
        page.show('b female', b[j], 2)
        page.show('se female', se[j], 2)
        page.show('t female', t, 2)
        page.show('p female', pv, 2)
        page.show('CI female lo', lo, 2)
        page.show('CI female hi', hi, 2)
    if j == 3:
        page.show('b bmi', b[j], 3)
        page.show('se bmi', se[j], 3)
        page.show('t bmi', t, 2)
        page.show('p bmi', pv, 2)
        page.show('CI bmi lo', lo, 3)
        page.show('CI bmi hi', hi, 3)
page.show('RSS', f['rss'], 1)
page.show('s2', f['s2'], 2)
page.show('s', math.sqrt(f['s2']), 2)
print('diag (X^T X)^{-1}:', np.diag(f['XtXi']))
page.show('v age', f['XtXi'][1, 1], 6)
page.show('v age 7', f['XtXi'][1, 1], 7)
page.show('1 + v0', 1 + float(np.array([1.0, 60.0, 1.0, 30.0]) @ f['XtXi'] @ np.array([1.0, 60.0, 1.0, 30.0])), 4)
tss = float(((y - y.mean()) ** 2).sum())
ess = tss - f['rss']
R2 = ess / tss
Fall = (ess / (p - 1)) / f['s2']
pF = stats.f.sf(Fall, p - 1, n - p)
page.show('TSS', tss, 1)
page.show('ESS', ess, 1)
page.show('R2', R2, 4)
page.show('F overall', Fall, 3)
page.show('p overall', pF, 4)
page.show('F crit 3,46', stats.f.ppf(0.95, 3, 46), 4)
assert abs(Fall - (R2 / 3) / ((1 - R2) / 46)) < 1e-9
# unbiasedness check of the hat-matrix trace (ranks)
H = X @ f['XtXi'] @ X.T
assert abs(np.trace(H) - 4) < 1e-9 and abs(np.trace(np.eye(n) - H) - 46) < 1e-9

print('\n=== Part 2: mean and prediction at a 60-year-old woman with BMI 30 ===')
x0 = np.array([1.0, 60.0, 1.0, 30.0])
yhat0 = float(x0 @ b)
v0 = float(x0 @ f['XtXi'] @ x0)
se_mean = math.sqrt(f['s2'] * v0)
se_pred = math.sqrt(f['s2'] * (1 + v0))
page.show('yhat0', yhat0, 2)
page.show('v0', v0, 4)
page.show('se mean', se_mean, 2)
page.show('se pred', se_pred, 2)
page.show('CI mean lo', yhat0 - tcrit * se_mean, 1)
page.show('CI mean hi', yhat0 + tcrit * se_mean, 1)
page.show('PI lo', yhat0 - tcrit * se_pred, 1)
page.show('PI hi', yhat0 + tcrit * se_pred, 1)

print('\n=== Part 3: simultaneous intervals ===')
F4 = stats.f.ppf(0.95, 4, 46)
F3 = stats.f.ppf(0.95, 3, 46)
page.show('F 4,46', F4, 4)
page.show('Scheffe mult p=4', math.sqrt(4 * F4), 4)
page.show('Scheffe mult q=3', math.sqrt(3 * F3), 4)
lo, hi = b[1] - math.sqrt(4 * F4) * se[1], b[1] + math.sqrt(4 * F4) * se[1]
page.show('Scheffe age lo', lo, 3)
page.show('Scheffe age hi', hi, 3)

print('\n=== Part 4: the population as the truth ===')
Xp = lm.design(pop, COLS)
yp = pop.sbp.to_numpy()
bp = np.linalg.solve(Xp.T @ Xp, Xp.T @ yp)
rp = yp - Xp @ bp
sig2p = float(rp @ rp) / len(yp)
for j, nm in enumerate(NAMES):
    print(f'population {nm}: {bp[j]:.4f}')
page.show('pop b0', bp[0], 2)
page.show('pop age', bp[1], 3)
page.show('pop female', bp[2], 2)
page.show('pop bmi', bp[3], 3)
page.show('pop sigma2', sig2p, 2)
page.show('pop sigma', math.sqrt(sig2p), 2)
mu = X @ bp
lam = float(((mu - mu.mean()) ** 2).sum() - 0) / sig2p   # ||(H - P1) X beta||^2, X beta in C(X)
# (H - P1) X bp = X bp - mean(X bp) 1 since X bp lies in C(X)
page.show('lambda overall', lam, 2)
power = stats.ncf.sf(F3, 3, 46, lam)
page.show('power overall', power, 3)
lam_bmi = bp[3] ** 2 / (sig2p * f['XtXi'][3, 3])
pow_bmi = stats.nct.sf(tcrit, 46, math.sqrt(lam_bmi)) + stats.nct.cdf(-tcrit, 46, math.sqrt(lam_bmi))
page.show('delta bmi', math.sqrt(lam_bmi), 2)
page.show('power bmi', pow_bmi, 3)
# skewness and kurtosis of the population residuals
sk = float(np.mean(rp ** 3) / np.mean(rp ** 2) ** 1.5)
ku = float(np.mean(rp ** 4) / np.mean(rp ** 2) ** 2)
page.show('resid skew', sk, 2)
page.show('resid kurt', ku, 2)
# spread of residuals by age band (heteroscedasticity)
for lo_, hi_ in [(18, 39), (60, 80)]:
    m = (pop.age >= lo_) & (pop.age <= hi_)
    sdv = float(np.sqrt(np.mean(rp[m.to_numpy()] ** 2)))
    print(f'residual RMS ages {lo_}-{hi_}: {sdv:.2f}')
    page.show(f'rms {lo_}', sdv, 1)

print('\n=== Part 5: experiment, 30 seeds x 2,000 samples of 50 ===')
SEEDS = range(30)
REPS = 2000
F3c = F3
cov = {k: [] for k in ['age', 'female', 'bmi', 'joint', 'pred', 'n_age', 'n_female', 'n_bmi', 'n_joint',
                       'rej_age', 'rej_bmi', 'rej_all']}
Xs_fixed = X
XtXi_fixed = f['XtXi']
Hfix = Xs_fixed @ XtXi_fixed @ Xs_fixed.T
Npop = len(pop)
age_a, fem_a, bmi_a = pop.age.to_numpy(float), pop.female.to_numpy(float), pop.bmi.to_numpy(float)
by_band = {'young': [], 'old': []}
for seed in SEEDS:
    r = np.random.default_rng(1000 + seed)
    hits = {k: 0 for k in cov}
    band = {'young': [0, 0], 'old': [0, 0]}
    for _ in range(REPS):
        ii = r.choice(Npop, 51, replace=False)
        s_idx, new = ii[:50], ii[50]
        Xs = np.column_stack([np.ones(50), age_a[s_idx], fem_a[s_idx], bmi_a[s_idx]])
        ys = yp[s_idx]
        XtXi = np.linalg.inv(Xs.T @ Xs)
        bs = XtXi @ (Xs.T @ ys)
        es = ys - Xs @ bs
        s2 = float(es @ es) / 46
        ses = np.sqrt(s2 * np.diag(XtXi))
        for j, k in [(1, 'age'), (2, 'female'), (3, 'bmi')]:
            hits[k] += abs(bs[j] - bp[j]) <= tcrit * ses[j]
        dlt = bs - bp
        hits['joint'] += float(dlt @ (Xs.T @ Xs) @ dlt) / (4 * s2) <= F4
        xn = np.array([1.0, age_a[new], fem_a[new], bmi_a[new]])
        inside = abs(yp[new] - xn @ bs) <= tcrit * math.sqrt(s2 * (1 + xn @ XtXi @ xn))
        hits['pred'] += inside
        if age_a[new] <= 39:
            band['young'][0] += inside
            band['young'][1] += 1
        elif age_a[new] >= 60:
            band['old'][0] += inside
            band['old'][1] += 1
        hits['rej_age'] += abs(bs[1] / ses[1]) > tcrit
        hits['rej_bmi'] += abs(bs[3] / ses[3]) > tcrit
        yc = ys - ys.mean()
        r2 = 1 - float(es @ es) / float(yc @ yc)
        hits['rej_all'] += (r2 / 3) / ((1 - r2) / 46) > F3c
        # control: exactly normal errors around the population coefficients, X of the running sample
        yn = Xs_fixed @ bp + r.normal(0, math.sqrt(sig2p), 50)
        bn = XtXi_fixed @ (Xs_fixed.T @ yn)
        en = yn - Xs_fixed @ bn
        s2n = float(en @ en) / 46
        sen = np.sqrt(s2n * np.diag(XtXi_fixed))
        for j, k in [(1, 'n_age'), (2, 'n_female'), (3, 'n_bmi')]:
            hits[k] += abs(bn[j] - bp[j]) <= tcrit * sen[j]
        dn = bn - bp
        hits['n_joint'] += float(dn @ (Xs_fixed.T @ Xs_fixed) @ dn) / (4 * s2n) <= F4
    for k in cov:
        cov[k].append(Fraction(int(hits[k]), REPS))
    by_band['young'].append(Fraction(int(band['young'][0]), band['young'][1]))
    by_band['old'].append(Fraction(int(band['old'][0]), band['old'][1]))
for k in ('young', 'old'):
    m, q1, q3 = median_iqr(by_band[k])
    print(f'prediction coverage, new adult {k}: median {float(m):.5f} IQR ({float(q1):.5f}, {float(q3):.5f})')
    page.show(f'pred {k} median', m, 3)
    page.show(f'pred {k} q1', q1, 3)
    page.show(f'pred {k} q3', q3, 3)
res = {}
for k in cov:
    m, q1, q3 = median_iqr(cov[k])
    res[k] = (m, q1, q3)
    print(f'{k}: median {float(m):.5f} IQR ({float(q1):.5f}, {float(q3):.5f})')
for k, lab in [('age', 'cov age'), ('female', 'cov female'), ('bmi', 'cov bmi'), ('joint', 'cov joint'),
               ('pred', 'cov pred'), ('n_age', 'normal age'), ('n_female', 'normal female'),
               ('n_bmi', 'normal bmi'), ('n_joint', 'normal joint'), ('rej_bmi', 'rej bmi')]:
    m, q1, q3 = res[k]
    page.show(lab + ' median', m, 3)
    page.show(lab + ' q1', q1, 3)
    page.show(lab + ' q3', q3, 3)

print('\n=== Worked problem 1: the 12-adult sample, simple regression on age ===')
ss = lm.small_sample(pop)
xa = ss.age.to_numpy(float)
ya = ss.sbp.to_numpy()
print('ages', xa.tolist())
print('sbp', np.round(ya, 2).tolist())
Sxx = float(((xa - xa.mean()) ** 2).sum())
Sxy = float(((xa - xa.mean()) * (ya - ya.mean())).sum())
b1 = Sxy / Sxx
b0 = ya.mean() - b1 * xa.mean()
e1 = ya - b0 - b1 * xa
rss1 = float(e1 @ e1)
s21 = rss1 / 10
se1 = math.sqrt(s21 / Sxx)
t1 = b1 / se1
tc10 = stats.t.ppf(0.975, 10)
page.show('P1 mean age', xa.mean(), 2)
page.show('P1 mean sbp', ya.mean(), 2)
page.show('P1 Sxx', Sxx, 2)
page.show('P1 Sxy', Sxy, 2)
page.show('P1 b1', b1, 4)
page.show('P1 b0', b0, 2)
page.show('P1 RSS', rss1, 2)
page.show('P1 s2', s21, 2)
page.show('P1 se', se1, 4)
page.show('P1 t', t1, 2)
page.show('P1 p', 2 * stats.t.sf(abs(t1), 10), 4)
page.show('P1 tcrit', tc10, 4)
page.show('P1 lo', b1 - tc10 * se1, 3)
page.show('P1 hi', b1 + tc10 * se1, 3)
X1 = lm.design(ss, ['age'])
XtXi1 = np.linalg.inv(X1.T @ X1)
assert abs(XtXi1[1, 1] - 1 / Sxx) < 1e-12
page.show('P1 XtX 11', float((X1.T @ X1)[1, 1]), 0)
page.show('P1 sum age', float(xa.sum()), 0, near='ages sum')
det = 12 * float((X1.T @ X1)[1, 1]) - float(xa.sum()) ** 2
assert abs(det - 12 * Sxx) < 1e-6
page.show('P1 det', det, 0)
page.text('P1 ages', ', '.join(str(int(a)) for a in xa[:-1]) + ' and ' + str(int(xa[-1])))
page.text('P1 sbp', ', '.join(f'{v:.2f}' for v in ya[:-1]) + ' and ' + f'{ya[-1]:.2f}')

print('\n=== Worked problem 2: the diabetes model of multiple-linear-regression ===')
import dsdata  # noqa: E402
Xd, yd, names = dsdata.diabetes()
cols = [names.index(c) for c in ('bmi', 'bp', 's5')]
Xm = np.column_stack([np.ones(len(yd))] + [Xd[:, c] for c in cols])
fd = ols(Xm, yd)
page.show('D n', len(yd), 0, near='patients')
page.show('D b bmi', fd['b'][1], 3)
page.show('D se bmi', fd['se'][1], 3)
td = fd['b'][1] / fd['se'][1]
page.show('D t bmi', td, 2)
page.show('D s', math.sqrt(fd['s2']), 2)
tc438 = stats.t.ppf(0.975, 438)
page.show('D tcrit', tc438, 4)
page.show('D lo', fd['b'][1] - tc438 * fd['se'][1], 3)
page.show('D hi', fd['b'][1] + tc438 * fd['se'][1], 3)
print('p bmi', 2 * stats.t.sf(td, 438))
page.show('D v bmi', fd['XtXi'][1, 1], 7)
sexc = names.index('sex')
Xm2 = np.column_stack([Xm, (Xd[:, sexc] == 2).astype(float)])
fd2 = ols(Xm2, yd)
t2 = fd2['b'][4] / fd2['se'][4]
page.show('D2 b sex', fd2['b'][4], 2)
page.show('D2 se sex', fd2['se'][4], 2)
page.show('D2 t sex', t2, 2)
page.show('D2 p sex', 2 * stats.t.sf(abs(t2), 437), 4)
page.show('D2 tcrit 437', stats.t.ppf(0.975, 437), 4)

print('\n=== Worked problem 3: a contrast ===')
a = np.array([0.0, 30.0, 1.0, 5.0])     # 60-year-old woman BMI 30 against 30-year-old man BMI 25
est = float(a @ b)
va = float(a @ f['XtXi'] @ a)
sea = math.sqrt(f['s2'] * va)
page.show('P3 est', est, 2)
page.show('P3 va', va, 4)
page.show('P3 se', sea, 2)
page.show('P3 t lo', est - tcrit * sea, 2)
page.show('P3 t hi', est + tcrit * sea, 2)
page.show('P3 S lo', est - math.sqrt(4 * F4) * sea, 2)
page.show('P3 S hi', est + math.sqrt(4 * F4) * sea, 2)
page.show('P3 t', est / sea, 2)
page.show('P3 pop', float(a @ bp), 2)

page.done()
