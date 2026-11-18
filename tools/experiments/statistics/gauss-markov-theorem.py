"""Numbers for the library article `gauss-markov-theorem` (The Gauss-Markov Theorem).

System Python (pandas for the NHANES loader through lmdata.py, NumPy). About 1 to 3 minutes.

Sections
1. Exact variances (in units of sigma^2) on the twelve adults' design: the least squares slope of
   pressure on age against two other linear unbiased slopes (the endpoint slope and the slope of
   group means, halves by age); the full model's covariance factor; E[s^2] by the trace.
2. Correlated errors: equicorrelated errors with an intercept (least squares is generalized least
   squares; E[s^2] = (1 - rho) sigma^2), and an autoregressive covariance, where they differ.
3. Seeded experiment (30 seeds 23,000,000 + 1000 k + s, 2,000 data sets each): 50 ages drawn once
   from the 5,176 adults (seed 23,999,999); pressure = population line + error, for four error laws;
   variance of four slope estimators relative to least squares. Median and IQR over seeds.
4. Worked problems.
"""
import math
import os
import sys
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'applied-statistics'))
import lmdata  # noqa: E402
from pagecheck import Page  # noqa: E402
from statdata import median_iqr  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('gauss-markov-theorem', allow_missing=DRAFT)
F = Fraction

pop = lmdata.nhanes_lm()
sm = lmdata.small_sample(pop)
n = len(sm)

# ---------------------------------------------------------------- 1. exact variances, twelve adults
print('1. twelve adults, slope on age')
x = [F(int(a)) for a in sm.age]
xb = sum(x) / n
Sxx = sum((v - xb) ** 2 for v in x)
a_ols = [(v - xb) / Sxx for v in x]                    # coefficient vector of the LS slope
var_ols = sum(c * c for c in a_ols)                     # = 1/Sxx
assert var_ols == 1 / Sxx
page.show('Sxx twelve', Sxx, 2, near='S_{xx}')
page.show('var ols slope', var_ols, 6, near='S_{xx}')
# endpoint slope: oldest and youngest
io, iy = max(range(n), key=lambda i: x[i]), min(range(n), key=lambda i: x[i])
a_end = [F(0)] * n
a_end[io] = 1 / (x[io] - x[iy]); a_end[iy] = -1 / (x[io] - x[iy])
var_end = sum(c * c for c in a_end)
assert sum(c for c in a_end) == 0 and sum(c * v for c, v in zip(a_end, x)) == 1   # unbiased
page.show('var end', var_end, 6, near='endpoint')
page.show('ratio end', var_end / var_ols, 3, near='endpoint')
assert third == 16 if 'third' in globals() else True
# group means, halves by age
order = sorted(range(n), key=lambda i: x[i])
lo, hi = order[:6], order[6:]
xl = sum(x[i] for i in lo) / 6; xh = sum(x[i] for i in hi) / 6
a_grp = [F(0)] * n
for i in hi:
    a_grp[i] = F(1, 6) / (xh - xl)
for i in lo:
    a_grp[i] = -F(1, 6) / (xh - xl)
assert sum(a_grp) == 0 and sum(c * v for c, v in zip(a_grp, x)) == 1
var_grp = sum(c * c for c in a_grp)
page.show('xl', xl, 2, near='younger')
page.show('xh', xh, 2, near='older')
page.show('var grp', var_grp, 6, near='group')
page.show('ratio grp', var_grp / var_ols, 3, near='group')
# decomposition |a|^2 = |Ha|^2 + |(I-H)a|^2 for the group estimator
X1 = np.column_stack([np.ones(n), [float(v) for v in x]])
H1 = X1 @ np.linalg.inv(X1.T @ X1) @ X1.T
ag = np.array([float(c) for c in a_grp])
assert np.allclose(H1 @ ag, [float(c) for c in a_ols])
page.show('excess grp', float(var_grp - var_ols), 6, near='excess')

# full model covariance factor (X'X)^{-1}, sigma^2 = 1
X = lmdata.design(sm, ['age', 'female', 'bmi'])
G = np.linalg.inv(X.T @ X)
page.show('full var age', G[1, 1], 6, near='age coefficient')
page.show('ratio full/simple', G[1, 1] / float(var_ols), 3, near='age coefficient')
H = X @ G @ X.T
page.show('n-p', n - 4, 0, near='trace')
page.show('1-h max', 1 - H.diagonal().max(), 3, near='1 - h')

# ---------------------------------------------------------------- 2. correlated errors
print('2. correlated errors')
y = sm.sbp.to_numpy(float)
for rho in (0.5,):
    V = (1 - rho) * np.eye(n) + rho * np.ones((n, n))
    Vi = np.linalg.inv(V)
    b_gls = np.linalg.solve(X.T @ Vi @ X, X.T @ Vi @ y)
    b_ols = np.linalg.solve(X.T @ X, X.T @ y)
    assert np.allclose(b_gls, b_ols)
    Es2 = np.trace((np.eye(n) - H) @ V) / (n - 4)
    assert abs(Es2 - (1 - rho)) < 1e-12
    # true covariance of the intercept vs the naive formula
    Ctrue = G @ X.T @ V @ X @ G
    page.show('true var intercept', Ctrue[0, 0], 3, near='intercept')
    page.show('naive var intercept', (1 - rho) * G[0, 0], 3, near='intercept')
    page.show('true var age eq', Ctrue[1, 1], 6, near='intercept')
    page.show('naive var age eq', (1 - rho) * G[1, 1], 6, near='intercept')
# autoregressive covariance in order of age
phi = 0.6
ordx = np.argsort([float(v) for v in x], kind='stable')
rank = np.empty(n, int); rank[ordx] = np.arange(n)
Var = phi ** np.abs(rank[:, None] - rank[None, :])
Vari = np.linalg.inv(Var)
C_ols = G @ X.T @ Var @ X @ G
C_gls = np.linalg.inv(X.T @ Vari @ X)
page.show('AR ols var age', C_ols[1, 1], 6, near='autoregressive', window=700)
page.show('AR gls var age', C_gls[1, 1], 6, near='autoregressive', window=700)
page.show('AR ratio', C_ols[1, 1] / C_gls[1, 1], 3, near='autoregressive', window=700)
assert np.all(np.linalg.eigvalsh(C_ols - C_gls) > -1e-12)

# ---------------------------------------------------------------- 3. experiment
print('3. experiment')
rng0 = np.random.default_rng(23_999_999)
ages = pop.age.to_numpy(float)[rng0.choice(len(pop), size=50, replace=False)]
m = len(ages)
A = np.column_stack([np.ones(m), ages])
beta = np.linalg.lstsq(lmdata.design(pop, ['age']), pop.sbp.to_numpy(float), rcond=None)[0]
resid_sd = float(np.sqrt(np.mean((pop.sbp.to_numpy(float) - lmdata.design(pop, ['age']) @ beta) ** 2)))
page.show('beta0', beta[0], 2, near='population line')
page.show('beta1', beta[1], 4, near='population line')
page.show('resid sd', resid_sd, 1, near='population line')
xa = ages - ages.mean(); Sa = float(xa @ xa)
o = np.argsort(ages, kind='stable'); third = m // 3
low, high = o[:third], o[-third:]
grp_w = np.zeros(m)
grp_w[high] = 1 / third; grp_w[low] = -1 / third
grp_w /= grp_w @ ages
assert third == 16
page.text('per third', '16 adults each')
assert abs(grp_w.sum()) < 1e-12 and abs(grp_w @ ages - 1) < 1e-12
grp_ratio_exact = float(grp_w @ grp_w) * Sa
page.show('grp ratio exact', grp_ratio_exact, 3, near='thirds')


def lad_slopes(Y):
    """Least absolute deviations slope for each row of Y (design: intercept + ages), by golden-section
    search on the slope of the convex function b -> min_a sum |y - a - b x| = sum |r - median(r)|."""
    def obj(b):
        r = Y - b[:, None] * ages[None, :]
        med = np.median(r, axis=1, keepdims=True)
        return np.abs(r - med).sum(axis=1)
    lo_ = np.full(len(Y), -20.0); hi_ = np.full(len(Y), 20.0)
    g = (math.sqrt(5) - 1) / 2
    c = hi_ - g * (hi_ - lo_); d = lo_ + g * (hi_ - lo_)
    fc, fd = obj(c), obj(d)
    for _ in range(90):
        left = fc < fd
        hi_ = np.where(left, d, hi_); lo_ = np.where(left, lo_, c)
        c2 = hi_ - g * (hi_ - lo_); d2 = lo_ + g * (hi_ - lo_)
        c, d = c2, d2
        fc, fd = obj(c), obj(d)
    bstar = (lo_ + hi_) / 2
    # The minimizing slopes form an interval [b_lo, b_hi] (the projection of the convex set of
    # minimizers). Its midpoint commutes with y -> Xg + y and y -> -y, so it is the selection used.
    fmin = obj(bstar)
    tol = 1e-9 * np.maximum(1.0, fmin)

    def edge(outer):
        a_, b_ = outer.copy(), bstar.copy()           # a_ outside the set, b_ inside
        for _ in range(80):
            m = (a_ + b_) / 2
            inside = obj(m) <= fmin + tol
            b_ = np.where(inside, m, b_); a_ = np.where(inside, a_, m)
        return b_
    b_lo = edge(np.full(len(Y), -20.0)); b_hi = edge(np.full(len(Y), 20.0))
    LAD_STATS['n'] += len(Y)
    LAD_STATS['segments'] += int(np.sum(b_hi - b_lo > 1e-6))
    LAD_STATS['maxdiff'] = max(LAD_STATS['maxdiff'], float(np.max(np.abs((b_lo + b_hi) / 2 - bstar))))
    return (b_lo + b_hi) / 2


LAD_STATS = {'n': 0, 'segments': 0, 'maxdiff': 0.0}


scen = ['normal', 't3', 'laplace', 'hetero']
NREP = 2000
res = {k: {'grp': [], 'lad': [], 'wls': []} for k in scen}
w_het = ages / ages.mean()                                   # error sd proportional to age
for k, name in enumerate(scen):
    for s in range(30):
        rng = np.random.default_rng(23_000_000 + 1000 * k + s)
        if name == 'normal':
            E = rng.standard_normal((NREP, m))
        elif name == 't3':
            E = rng.standard_t(3, (NREP, m)) / math.sqrt(3)
        elif name == 'laplace':
            E = rng.laplace(0, 1 / math.sqrt(2), (NREP, m))
        else:
            E = rng.standard_normal((NREP, m)) * w_het
        Y = beta[0] + beta[1] * ages[None, :] + resid_sd * E
        b_ols = (Y - Y.mean(axis=1, keepdims=True)) @ xa / Sa
        v_ols = float(np.var(b_ols))
        res[name]['grp'].append(float(np.var(Y @ grp_w)) / v_ols)
        if name != 'hetero':
            res[name]['lad'].append(float(np.var(lad_slopes(Y))) / v_ols)
        else:
            W = 1 / w_het ** 2
            xw = ages - (W @ ages) / W.sum()
            b_w = (Y * W) @ xw / float((W * xw) @ xw)
            res[name]['wls'].append(float(np.var(b_w)) / v_ols)
for name in scen:
    for est, vals in res[name].items():
        if not vals:
            continue
        med, q1, q3 = median_iqr(vals)
        print(f'  {name:8s} {est}: median {med:.3f} IQR {q1:.3f}-{q3:.3f}')
        page.show(f'{name} {est} median', med, 3, near={'normal': 'normal', 't3': 't3', 'laplace': 'Laplace', 'hetero': 'unequal variances'}[name])
        page.show(f'{name} {est} q1', q1, 3, near={'normal': 'normal', 't3': 't3', 'laplace': 'Laplace', 'hetero': 'unequal variances'}[name])
        page.show(f'{name} {est} q3', q3, 3, near={'normal': 'normal', 't3': 't3', 'laplace': 'Laplace', 'hetero': 'unequal variances'}[name])
# exact WLS/OLS ratio for the heteroscedastic design
W = 1 / w_het ** 2
xw = ages - (W @ ages) / W.sum()
v_ols_ex = float((xa ** 2) @ (w_het ** 2)) / Sa ** 2
v_wls_ex = 1 / float((W * xw) @ xw)
page.show('hetero exact ratio', v_wls_ex / v_ols_ex, 3, near='exact')

# ---------------------------------------------------------------- 4. worked problems
print('4. worked problems')
xs = [F(v) for v in (1, 2, 3, 4)]
s1, s2, s3 = sum(xs), sum(v * v for v in xs), sum(v ** 3 for v in xs)
v_o = s3 / s2 ** 2; v_g = 1 / s1
page.show('P4 var ols', v_o, 4, section='Worked problems')
page.show('P4 var gls', v_g, 4, section='Worked problems')
page.show('P4 ratio', v_o / v_g, 3, section='Worked problems')
# ---- review round: four significant digits where a difference is shown
v_end4, v_ols4, ex4 = float(var_end), float(var_ols), float(var_end - var_ols)
page.show('var end 7dp', var_end, 7, section='Worked problems')
page.show('var ols 7dp', var_ols, 7, section='Worked problems')
page.show('excess 7dp', var_end - var_ols, 7, section='Worked problems')
assert round(round(v_end4, 7) - round(v_ols4, 7), 7) == round(ex4, 7)
assert abs(round(float(var_grp), 6) - round(float(var_ols), 6) - round(float(var_grp - var_ols), 6)) < 1e-12
# exact group-means ratio under the unequal-variance scenario
grp_het = float((grp_w ** 2) @ (w_het ** 2)) / v_ols_ex
# where each estimator puts its squared weight (shares of sum a_i^2), oldest and youngest thirds
a_ls = xa / Sa
sh = lambda w, idx: float(np.sum(w[idx] ** 2) / np.sum(w ** 2))  # noqa: E731
page.show('grp share oldest', 100 * sh(grp_w, high), 0, near='squared weight')
page.show('ls share oldest', 100 * sh(a_ls, high), 0, near='squared weight')
page.show('ls share youngest', 100 * sh(a_ls, low), 0, near='squared weight')
assert round(100 * sh(grp_w, high)) == 50 and round(100 * sh(a_ls, high)) == 40
# least absolute deviations: how often the minimizing slopes form a segment, and how far the
# golden-section point lies from the midpoint used
seg_share = LAD_STATS['segments'] / LAD_STATS['n']
print('  LAD segments', LAD_STATS, seg_share)
page.text('LAD segments', str(LAD_STATS['segments']), near='positive length')
page.text('LAD datasets', f"{LAD_STATS['n']:,}", near='positive length')
assert LAD_STATS['segments'] == 20 and LAD_STATS['n'] == 180_000
assert LAD_STATS['maxdiff'] < 1e-6                 # 'less than 10^{-6}'
page.text('LAD max diff', '10^{-6}', near='positive length')
page.show('grp hetero exact', grp_het, 3, near='exact')
# the mean error sd in the unequal-variance scenario
assert abs(np.mean(w_het) - 1) < 1e-12
page.done()
