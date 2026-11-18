"""Numbers for the library article general-linear-hypothesis (Linear Models unit).

System Python (NumPy, SciPy, pandas through lmdata.py and statdata.py). About 1 minute.

Part 1: the running sample of normal-linear-model (50 adults, default_rng(1)): the hypothesis
  that the female and BMI coefficients are both zero, by the Wald form and by the extra sum of
  squares; restricted least squares; the likelihood ratio statistic and its chi-squared
  approximation; the joint 95% region for the two coefficients (data for the figure).
Part 2: a hypothesis with d != 0: the age coefficient equals 0.5 (F = t^2).
Part 3: the overall F as the largest squared t over combinations of slopes.
Part 4: one-way ANOVA of the course page (10 adults per age group, default_rng(1) as in
  applied-statistics/one-way-anova.py) as a general linear hypothesis; the pooled two-sample
  t-test (20 men and 20 women, default_rng(1)) as F = t^2.
Part 5: power. Noncentrality of the two-coefficient test at the population least-squares
  coefficients and residual variance, for the running sample's X; experiment, 30 seeds
  (default_rng(2000 + seed)) x 2,000 samples of 50: rejection rate of the test when sampling
  from the population, and under exactly normal errors with the running X (control).
Worked problems: the 12-adult sample; the population coefficients as a hypothesis; the
  likelihood ratio for the one-way ANOVA.
Writes data/general-linear-hypothesis.json for the figure script.
"""
import json
import math
import os
import sys

from fractions import Fraction

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import lmdata as lm  # noqa: E402
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('general-linear-hypothesis')
COLS = ['age', 'female', 'bmi']
out = {}


def exact_quantile(v, q):
    """numpy's default (linear) quantile in exact arithmetic on Fractions, so that a half-way
    value is rounded half up from the exact rational by pagecheck."""
    v = sorted(v)
    pos = Fraction(q) * (len(v) - 1)
    i = int(pos)
    frac = pos - i
    return v[i] if frac == 0 else v[i] + frac * (v[i + 1] - v[i])


def ols(X, y):
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    e = y - X @ b
    return b, float(e @ e), XtXi


def glh(X, y, C, d):
    """Wald form, restricted estimate and extra sum of squares for C beta = d."""
    n, p = X.shape
    q = C.shape[0]
    b, rss, XtXi = ols(X, y)
    M = C @ XtXi @ C.T
    r = C @ b - d
    Q = float(r @ np.linalg.solve(M, r))
    bt = b - XtXi @ C.T @ np.linalg.solve(M, r)
    et = y - X @ bt
    rss0 = float(et @ et)
    assert abs(rss0 - rss - Q) < 1e-6 * max(1, rss0)
    assert np.allclose(C @ bt, d)
    F = (Q / q) / (rss / (n - p))
    return dict(b=b, rss=rss, rss0=rss0, Q=Q, F=F, p=stats.f.sf(F, q, n - p), bt=bt, q=q, n=n, pp=p,
                XtXi=XtXi, M=M)


print('=== Part 1: female and BMI together ===')
pop = lm.nhanes_lm()
rng = np.random.default_rng(1)
idx = rng.choice(len(pop), 50, replace=False)
d = pop.iloc[idx].reset_index(drop=True)
X = lm.design(d, COLS)
y = d.sbp.to_numpy()
C = np.array([[0, 0, 1, 0], [0, 0, 0, 1.0]])
g = glh(X, y, C, np.zeros(2))
page.show('b female', g['b'][2], 2)
page.show('b bmi', g['b'][3], 3)
page.show('RSS', g['rss'], 1)
page.show('RSS0', g['rss0'], 1)
page.show('extra SS', g['rss0'] - g['rss'], 1)
page.show('F', g['F'], 3)
page.show('p', g['p'], 3)
page.show('Fcrit 2,46', stats.f.ppf(0.95, 2, 46), 4)
page.show('s2', g['rss'] / 46, 2)
for j, nm in ((2, 'female'), (3, 'bmi')):
    page.show('t ' + nm, g['b'][j] / math.sqrt(g['rss'] / 46 * g['XtXi'][j, j]), 2, near='statistics were')
page.show('b age', g['b'][1], 4)
page.show('se age', math.sqrt(g['rss'] / 46 * g['XtXi'][1, 1]), 4)
M = g['M']
print('C (X^T X)^-1 C^T =', M)
page.show('M11', M[0, 0], 5)
page.show('M12', M[0, 1], 6)
page.show('M22', M[1, 1], 7)
corr = M[0, 1] / math.sqrt(M[0, 0] * M[1, 1])
page.show('corr female bmi', corr, 3)
# reduced model: sbp on age
X0 = lm.design(d, ['age'])
b0, rss0, _ = ols(X0, y)
assert abs(rss0 - g['rss0']) < 1e-6
assert np.allclose(g['bt'][[0, 1]], b0) and np.allclose(g['bt'][2:], 0)
page.show('reduced b0', b0[0], 2)
page.show('reduced b1', b0[1], 4)
# likelihood ratio
n = 50
lr = n * math.log(g['rss0'] / g['rss'])
page.show('LR', lr, 3)
page.show('LR p chi2', stats.chi2.sf(lr, 2), 3)
assert abs(lr - n * math.log(1 + 2 * g['F'] / 46)) < 1e-9
# joint region for (female, bmi): ellipse data for the figure
s2 = g['rss'] / 46
F2 = stats.f.ppf(0.95, 2, 46)
Minv = np.linalg.inv(M)
th = np.linspace(0, 2 * np.pi, 400)
L = np.linalg.cholesky(M * 2 * s2 * F2)
ell = (L @ np.vstack([np.cos(th), np.sin(th)])).T + g['b'][2:]
tcrit = stats.t.ppf(0.975, 46)
se = np.sqrt(s2 * np.diag(M))
out['ellipse'] = ell.tolist()
out['center'] = g['b'][2:].tolist()
out['t_box'] = [[g['b'][2] - tcrit * se[0], g['b'][2] + tcrit * se[0]],
                [g['b'][3] - tcrit * se[1], g['b'][3] + tcrit * se[1]]]
out['scheffe_mult2'] = math.sqrt(2 * F2)
print('t box', out['t_box'])
# a point inside the box but outside the ellipse: search the box corners region
pts = []
for a1 in np.linspace(*out['t_box'][0], 81):
    for a2 in np.linspace(*out['t_box'][1], 81):
        v = np.array([a1, a2]) - g['b'][2:]
        if float(v @ Minv @ v) / (2 * s2) > F2:
            pts.append((a1, a2))
print('box points outside ellipse:', len(pts), 'of', 81 * 81)
# example point: female 12, bmi 1.2
ex = np.array([12.0, 1.2])
v = ex - g['b'][2:]
Fex = float(v @ Minv @ v) / (2 * s2)
inside_box = (out['t_box'][0][0] <= ex[0] <= out['t_box'][0][1]) and (out['t_box'][1][0] <= ex[1] <= out['t_box'][1][1])
print('example point', ex, 'inside box', inside_box, 'F', Fex)
assert inside_box and Fex > F2
page.show('example F', Fex, 2)
out['example'] = ex.tolist()
# origin
v = -g['b'][2:]
page.show('origin F', float(v @ Minv @ v) / (2 * s2), 3)

print('\n=== Part 2: the age coefficient equals 0.5 ===')
g2 = glh(X, y, np.array([[0, 1.0, 0, 0]]), np.array([0.5]))
se_age = math.sqrt(s2 * g['XtXi'][1, 1])
t2 = (g['b'][1] - 0.5) / se_age
page.show('t age 0.5', t2, 3)
page.show('F age 0.5', g2['F'], 3)
page.show('p age 0.5', g2['p'], 3)
assert abs(t2 ** 2 - g2['F']) < 1e-9
page.show('bt intercept', g2['bt'][0], 2)
page.show('bt female', g2['bt'][2], 2)
page.show('bt bmi', g2['bt'][3], 3)

print('\n=== Part 3: overall F as the largest squared t ===')
Cs = np.array([[0, 1.0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
g3 = glh(X, y, Cs, np.zeros(3))
page.show('overall F', g3['F'], 3)
maxt = math.sqrt(3 * g3['F'])
page.show('max t', maxt, 3)
page.show('scheffe 3', math.sqrt(3 * stats.f.ppf(0.95, 3, 46)), 4)
w = np.linalg.solve(g3['M'], Cs @ g3['b'])        # maximizing combination of the slopes
w = w / w[0]
a = Cs.T @ w
ta = float(a @ g3['b']) / math.sqrt(s2 * float(a @ g3['XtXi'] @ a))
assert abs(ta - maxt) < 1e-9
print('maximizing combination (age, female, bmi):', w)
page.show('w female', w[1], 3)
page.show('w bmi', w[2], 3)

print('\n=== Part 4: one-way ANOVA and the two-sample t-test ===')
A = sd.nhanes_adults()
GROUPS = [('18-29', 18, 29), ('30-44', 30, 44), ('45-59', 45, 59), ('60+', 60, 200)]
pops = [A[(A.age >= lo) & (A.age <= hi)].sbp.to_numpy() for _, lo, hi in GROUPS]
gg = np.random.default_rng(1)
S = [gg.choice(pp, 10, replace=False) for pp in pops]
ya = np.concatenate(S)
lab = np.repeat(np.arange(4), 10)
Xa = np.column_stack([(lab == j).astype(float) for j in range(4)])       # cell-means coding
Ca = np.array([[1.0, -1, 0, 0], [1, 0, -1, 0], [1, 0, 0, -1]])
ga = glh(Xa, ya, Ca, np.zeros(3))
page.show('anova SSW', ga['rss'], 2)
page.show('anova SSB', ga['rss0'] - ga['rss'], 2)
page.show('anova F', ga['F'], 3)
page.show('anova p', ga['p'], 4)
page.show('group means', ga['b'][0], 3)
for j in range(4):
    print(f'group {j} mean {ga["b"][j]:.3f}')
page.show('mean 60+', ga['b'][3], 3)
page.show('grand mean', ya.mean(), 3)
lr_a = 40 * math.log(ga['rss0'] / ga['rss'])
page.show('anova LR', lr_a, 2)
page.show('anova LR p', stats.chi2.sf(lr_a, 3), 4)
page.show('chi2 3 crit', stats.chi2.ppf(0.95, 3), 3)
lr_crit_F = 40 * math.log(1 + 3 * stats.f.ppf(0.95, 3, 36) / 36)
page.show('LR equivalent of F crit', lr_crit_F, 2)
page.show('F crit 3,36', stats.f.ppf(0.95, 3, 36), 4)
# two sample
men = A[A.sex == 1].sbp.to_numpy()
women = A[A.sex == 2].sbp.to_numpy()
g4 = np.random.default_rng(1)
am = g4.choice(men, 20, replace=False)
bw = g4.choice(women, 20, replace=False)
y2 = np.concatenate([am, bw])
X2 = np.column_stack([np.ones(40), np.r_[np.zeros(20), np.ones(20)]])
gt = glh(X2, y2, np.array([[0, 1.0]]), np.zeros(1))
sp2 = (19 * am.var(ddof=1) + 19 * bw.var(ddof=1)) / 38
tt = (am.mean() - bw.mean()) / math.sqrt(sp2 * 0.1)
assert abs(tt ** 2 - gt['F']) < 1e-9
page.show('men mean', am.mean(), 3)
page.show('women mean', bw.mean(), 3)
page.show('sp2', sp2, 2)
page.show('two-sample t', abs(tt), 3)
page.show('two-sample F', gt['F'], 3)
page.show('two-sample p', gt['p'], 4)

print('\n=== Part 5: power ===')
Xp = lm.design(pop, COLS)
yp = pop.sbp.to_numpy()
bp, rssp, _ = ols(Xp, yp)
sig2p = rssp / len(yp)
dl = C @ bp
lam = float(dl @ np.linalg.solve(M, dl)) / sig2p
page.show('lambda', lam, 2)
power = stats.ncf.sf(F2, 2, 46, lam)
page.show('power', power, 3)
page.show('pop female', bp[2], 2)
page.show('pop bmi', bp[3], 3)
# sample size for power 0.8 by scaling X'X with n (replicating the running design)
for k in range(1, 40):
    nn = 50 * k
    lam_k = lam * k
    pw = stats.ncf.sf(stats.f.ppf(0.95, 2, nn - 4), 2, nn - 4, lam_k)
    if pw >= 0.8:
        page.show('n for 0.8', nn, 0, near='adults')
        page.show('power at n', pw, 3)
        break
age_a, fem_a, bmi_a = pop.age.to_numpy(float), pop.female.to_numpy(float), pop.bmi.to_numpy(float)
rej_pop, rej_norm = [], []
XtX_fixed_inv = np.linalg.inv(X.T @ X)
for seed in range(30):
    r = np.random.default_rng(2000 + seed)
    hp = hn = 0
    for _ in range(2000):
        ii = r.choice(len(pop), 50, replace=False)
        Xs = np.column_stack([np.ones(50), age_a[ii], fem_a[ii], bmi_a[ii]])
        ys = yp[ii]
        XtXi = np.linalg.inv(Xs.T @ Xs)
        bs = XtXi @ Xs.T @ ys
        es = ys - Xs @ bs
        s2s = float(es @ es) / 46
        Ms = XtXi[2:, 2:]
        vv = bs[2:]
        hp += float(vv @ np.linalg.solve(Ms, vv)) / (2 * s2s) > F2
        yn = X @ bp + r.normal(0, math.sqrt(sig2p), 50)
        bn = XtX_fixed_inv @ X.T @ yn
        en = yn - X @ bn
        vn = bn[2:]
        hn += float(vn @ np.linalg.solve(M, vn)) / (2 * float(en @ en) / 46) > F2
    rej_pop.append(Fraction(int(hp), 2000))
    rej_norm.append(Fraction(int(hn), 2000))
for lab_, v in (('rej pop', rej_pop), ('rej normal', rej_norm)):
    m, q1, q3 = (exact_quantile(v, Fraction(k_, 4)) for k_ in (2, 1, 3))
    print(f'{lab_}: median {float(m):.5f} IQR ({float(q1):.5f}, {float(q3):.5f})')
    page.show(lab_ + ' median', m, 3)
    page.show(lab_ + ' q1', q1, 3)
    page.show(lab_ + ' q3', q3, 3)

print('\n=== Worked problem 1: the 12-adult sample, sex and BMI added to age ===')
ss = lm.small_sample(pop)
X12 = lm.design(ss, COLS)
y12 = ss.sbp.to_numpy()
g12 = glh(X12, y12, C, np.zeros(2))
_, rss12r, _ = ols(lm.design(ss, ['age']), y12)
assert abs(rss12r - g12['rss0']) < 1e-6
page.show('P1 women', int(ss.female.sum()), 0, near='women')
page.show('P1 RSS full', g12['rss'], 2)
page.show('P1 RSS reduced', g12['rss0'], 2)
page.show('P1 extra', g12['rss0'] - g12['rss'], 2)
page.show('P1 F', g12['F'], 3)
page.show('P1 p', g12['p'], 3)
page.show('P1 Fcrit 2,8', stats.f.ppf(0.95, 2, 8), 4)
page.show('P1 b female', g12['b'][2], 2)
page.show('P1 b bmi', g12['b'][3], 3)

print('\n=== Worked problem 2: are the sample and the population coefficients compatible? ===')
dpop = np.array([-1.92, 0.385])       # the population coefficients of female and BMI, as rounded on the page
ge = glh(X, y, C, dpop)
page.show('P2 F', ge['F'], 3)
page.show('P2 p', ge['p'], 3)
page.show('P2 bt intercept', ge['bt'][0], 2)
page.show('P2 bt age', ge['bt'][1], 4)
page.show('P2 rss0', ge['rss0'], 1)
page.show('P2 extra', ge['rss0'] - g['rss'], 1)
r_ = C @ g['b'] - dpop
page.show('P2 r1', r_[0], 2)
page.show('P2 r2', r_[1], 3)
# the same restricted fit as an ordinary regression of the offset response on age
yoff = y - dpop[0] * d.female.to_numpy() - dpop[1] * d.bmi.to_numpy()
bo, rsso, _ = ols(X0, yoff)
assert abs(rsso - ge['rss0']) < 1e-6 and np.allclose(bo, ge['bt'][:2])

page.done()
os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
with open(os.path.join(HERE, 'data', 'general-linear-hypothesis.json'), 'w') as fh:
    json.dump(out, fh, indent=1)
