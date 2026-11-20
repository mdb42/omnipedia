"""Numbers for the library article `parametric-survival-models` (Parametric Survival Models), statistics
collection, unit Survival Analysis.

System Python (pandas for the NHANES files; NumPy, SciPy). About ten minutes, most of it the simulations.
Run from the repository root:

    python tools/experiments/statistics/parametric-survival-models.py [--draft]

Sections
1. Exact checks: the Weibull profile score; the PH-and-AFT functional equation counterexample (a log-periodic
   cumulative hazard that is proportional for one factor only); Type II censoring, 2 lambda T ~ chi-squared
   with 2r degrees of freedom (simulation of the pivot, seeds 82,000,001-82,000,030).
2. The NHANES 1999-2000 cohort (survcovars.nhanes_1999_cohort(): 4,114 adults, 1,240 deaths; months since
   the examination): exponential rate with Wald, log-Wald, likelihood ratio and exact-Poisson (Garwood)
   intervals; Weibull MLE by the profile in the shape, observed information, likelihood ratio test of k = 1;
   comparison with the Kaplan-Meier curve (figure data).
3. Regression on the cohort, time on study: exponential, Weibull, Gompertz (PH), log-logistic and log-normal
   (AFT), each with age, sex, smoking and diabetes; AIC; Weibull PH coefficients against Cox's; the time
   ratios of the Weibull's AFT form.
4. Age as the time scale (entry at the examination age, RIDAGEEX, delayed entry): the same families with
   sex, smoking and diabetes; the Gompertz slope and its doubling time; Cox-Snell residuals (figure data).
5. Gompertz fitted to the U.S. life table of 2019 (Arias and Xu 2022, survdata.nchs_life_table_2019()),
   ages 30 to 95: Poisson-form fit of the life-table deaths d_x with offset ln L_x.
6. Piecewise exponential = Poisson regression: yearly pieces against Cox; monthly pieces with full-month
   exposure for everyone at risk reproduce Breslow's Cox fit (checked with a general optimizer).
7. Simulations (30 seeds, 1,000 samples of 200 each per seed): the median estimated by the exponential or
   Weibull MLE and by Kaplan-Meier, when the model is right (seeds 81,000,001-81,000,030) and wrong
   (log-normal data fitted by a Weibull: 83,000,001-; Weibull data with shape 2 fitted by an exponential:
   84,000,001-); coverage of four intervals for an exponential rate (85,000,001-).
8. Worked problems.
"""
import json
import math
import os
import sys
import tempfile
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from scipy import optimize, special, stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402
import coxcore as cc  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('parametric-survival-models', allow_missing=DRAFT)
Z = float(stats.norm.ppf(0.975))
OUT = {}


def sh(label, value, places, **kw):
    return page.show(label, value, places, **kw)


def med_iqr(v):
    q = np.percentile(np.asarray(v, dtype=float), [25, 50, 75])
    return float(q[1]), float(q[0]), float(q[2])


def show3(label, v, places, **kw):
    m, lo, hi = med_iqr(v)
    sh(label + ' median', m, places, **kw)
    sh(label + ' q1', lo, places, **kw)
    sh(label + ' q3', hi, places, **kw)
    return m, lo, hi


# ------------------------------------------------------------------ general parametric regression
def lnS_lnh(family, theta, t, eta):
    """log survival and log hazard at times t (array) for linear predictor eta.
    theta: family parameters on unconstrained scales.
      exponential (PH): [ln lam];           H = lam e^eta t
      weibull (PH):     [ln k, ln lam];     H = (lam t)^k e^eta
      gompertz (PH):    [ln a, b];          H = (a/b)(e^{bt} - 1) e^eta   (b may be of either sign)
      loglogistic (AFT):[mu, ln sigma];     z = (ln t - mu - eta)/sigma, S = 1/(1 + e^z)
      lognormal (AFT):  [mu, ln sigma];     z as above, S = 1 - Phi(z)
    """
    t = np.asarray(t, dtype=float)
    if family == 'exponential':
        lam = math.exp(theta[0])
        H = lam * np.exp(eta) * t
        return -H, np.log(lam) + eta + 0 * t
    if family == 'weibull':
        k, lam = math.exp(theta[0]), math.exp(theta[1])
        lt = np.log(t)
        lH = k * (math.log(lam) + lt) + eta
        return -np.exp(lH), math.log(k) + lH - lt
    if family == 'gompertz':
        a, b = math.exp(theta[0]), theta[1]
        g = np.expm1(b * t) / b if abs(b) > 1e-12 else t
        H = a * g * np.exp(eta)
        return -H, math.log(a) + b * t + eta
    lt = np.log(t)
    mu, sig = theta[0], math.exp(theta[1])
    z = (lt - mu - eta) / sig
    if family == 'loglogistic':
        lS = -np.logaddexp(0, z)
        lf = z - 2 * np.logaddexp(0, z) - math.log(sig) - lt
        return lS, lf - lS
    if family == 'lognormal':
        lS = special.log_ndtr(-z)
        lf = -0.5 * z * z - 0.5 * math.log(2 * math.pi) - math.log(sig) - lt
        return lS, lf - lS
    raise ValueError(family)


NPAR = {'exponential': 1, 'weibull': 2, 'gompertz': 2, 'loglogistic': 2, 'lognormal': 2}


def negll(params, family, y, d, X, entry):
    m = NPAR[family]
    theta, beta = params[:m], params[m:]
    eta = X @ beta if X is not None and X.shape[1] else np.zeros(len(y))
    lS, lh = lnS_lnh(family, theta, y, eta)
    ll = float(np.sum(d * lh) + np.sum(lS))
    if entry is not None:
        pos = entry > 0
        lS0, _ = lnS_lnh(family, theta, np.where(pos, entry, 1.0), eta)
        ll -= float(np.sum(np.where(pos, lS0, 0.0)))
    return -ll


def num_hess(f, x, h=1e-4):
    x = np.asarray(x, dtype=float)
    n = len(x)
    H = np.zeros((n, n))
    for i in range(n):
        for j in range(i, n):
            ei = np.zeros(n)
            ej = np.zeros(n)
            ei[i] = h
            ej[j] = h
            v = (f(x + ei + ej) - f(x + ei - ej) - f(x - ei + ej) + f(x - ei - ej)) / (4 * h * h)
            H[i, j] = H[j, i] = v
    return H


def pfit(family, y, d, X=None, entry=None, start=None):
    """Maximum likelihood fit; returns params, loglik, covariance (inverse numerical Hessian), AIC."""
    p = 0 if X is None else X.shape[1]
    if start is None:
        lam0 = d.sum() / np.sum(y - (0 if entry is None else entry))
        start = {'exponential': [math.log(lam0)], 'weibull': [0.0, math.log(lam0)],
                 'gompertz': [math.log(lam0) - 2, 0.05], 'loglogistic': [math.log(np.median(y)) + 1, 0.0],
                 'lognormal': [math.log(np.median(y)) + 1, 0.0]}[family] + [0.0] * p
    def f(v):
        try:
            with np.errstate(all='ignore'):
                val = negll(v, family, y, d, X, entry)
        except (OverflowError, ValueError):
            return 1e300
        return val if math.isfinite(val) else 1e300
    r = optimize.minimize(f, np.array(start, dtype=float), method='BFGS', options={'gtol': 1e-7, 'maxiter': 5000})
    r = optimize.minimize(f, r.x, method='Nelder-Mead', options={'xatol': 1e-10, 'fatol': 1e-12, 'maxiter': 20000})
    r = optimize.minimize(f, r.x, method='BFGS', options={'gtol': 1e-9, 'maxiter': 5000})
    H = num_hess(f, r.x)
    cov = np.linalg.inv(H)
    k = len(r.x)
    return dict(x=r.x, loglik=-r.fun, cov=cov, se=np.sqrt(np.diag(cov)), aic=2 * r.fun + 2 * k, k=k)


# ------------------------------------------------------------------ 1. exact checks
print('1. exact checks')
# the log-periodic cumulative hazard: H(t) = t exp(eps sin(2 pi ln t / ln 2)), eps = 0.1
eps = 0.1
tt = np.exp(np.linspace(-3, 3, 2001))
Hlp = tt * np.exp(eps * np.sin(2 * np.pi * np.log(tt) / math.log(2)))
assert np.all(np.diff(Hlp) > 0)                                  # increasing
Hlp2 = (2 * tt) * np.exp(eps * np.sin(2 * np.pi * np.log(2 * tt) / math.log(2)))
assert np.allclose(Hlp2, 2 * Hlp)                                # H(2t) = 2 H(t)
H3 = (3 * tt) * np.exp(eps * np.sin(2 * np.pi * np.log(3 * tt) / math.log(2)))
ratio3 = H3 / Hlp
sh('loglog ratio3 min', ratio3.min(), 2, section='Proportional hazards and accelerated failure time')
sh('loglog ratio3 max', ratio3.max(), 2, section='Proportional hazards and accelerated failure time')
assert eps < math.log(2) / (2 * math.pi)
sh('eps bound', math.log(2) / (2 * math.pi), 3, section='Proportional hazards and accelerated failure time')

# Type II censoring: 2 lam T ~ chi2(2r); simulate the pivot
piv_p = []
for s in range(30):
    rng = np.random.default_rng(82_000_001 + s)
    nn, rr, lam = 10, 7, 0.2
    x = np.sort(rng.exponential(1 / lam, size=(20000, nn)), axis=1)
    T = x[:, :rr].sum(axis=1) + (nn - rr) * x[:, rr - 1]
    piv = 2 * lam * T
    piv_p.append(stats.kstest(piv, 'chi2', args=(2 * rr,)).pvalue)
show3('type II KS p', piv_p, 2, section='The exponential model')

# ------------------------------------------------------------------ 2. cohort, exponential and Weibull
print('2. cohort')
import survcovars as scov  # noqa: E402
import survdata as sv  # noqa: E402
import pandas as pd  # noqa: E402

d = scov.nhanes_1999_cohort()
url, sha = sv.NHANES_1999['DEMO.xpt']
demo = pd.read_sas(sv._get(url, Path(tempfile.gettempdir()) / 'nhanes-1999-2000-DEMO.xpt', sha), format='xport')
demo['seqn'] = demo.SEQN.astype(int)
d = d.merge(demo[['seqn', 'RIDAGEEX']], on='seqn', how='left', validate='one_to_one')
n, D = len(d), int(d.death.sum())
y = d.months.to_numpy(dtype=float)
ev = d.death.to_numpy(dtype=float)
assert y.min() >= 1
cur = (d.smoke == 'current').to_numpy(dtype=float)
form = (d.smoke == 'former').to_numpy(dtype=float)
dia = d.diabetes.to_numpy(dtype=float)
male = (d.sex == 1).to_numpy(dtype=float)
age = d.age.to_numpy(dtype=float)
X = np.column_stack([(age - 60) / 10, male, cur, form, dia])

ex = cc.exponential_fit(y, ev)
T = ex['T']
lam = ex['lam']
per = 12 * 1000                                                    # per 1,000 person-years
page.text('total months', f'{int(T):,}', near='person-months')
sh('person-years', T / 12, 1, near='person-years')
sh('lam per 1000 py', lam * per, 2, section='The exponential model')
se_log = 1 / math.sqrt(D)
sh('se lam', lam / math.sqrt(D) * per, 2, section='The exponential model')
sh('wald lo', (lam - Z * lam / math.sqrt(D)) * per, 2, section='The exponential model')
sh('wald hi', (lam + Z * lam / math.sqrt(D)) * per, 2, section='The exponential model')
sh('logwald lo', lam * math.exp(-Z * se_log) * per, 2, section='The exponential model')
sh('logwald hi', lam * math.exp(Z * se_log) * per, 2, section='The exponential model')
g_lo = stats.chi2.ppf(0.025, 2 * D) / 2 / T
g_hi = stats.chi2.ppf(0.975, 2 * D + 2) / 2 / T
sh('garwood lo', g_lo * per, 2, section='The exponential model')
sh('garwood hi', g_hi * per, 2, section='The exponential model')


def lr_stat(l):
    return 2 * (D * math.log(lam / l) - D + l * T)        # 2[l(lam_hat) - l(l)]


lr_lo = optimize.brentq(lambda l: lr_stat(l) - stats.chi2.ppf(0.95, 1), lam * 0.5, lam)
lr_hi = optimize.brentq(lambda l: lr_stat(l) - stats.chi2.ppf(0.95, 1), lam, lam * 1.5)
sh('lr lo', lr_lo * per, 2, section='The exponential model')
sh('lr hi', lr_hi * per, 2, section='The exponential model')
sh('exp median years', math.log(2) / lam / 12, 1, section='The exponential model')

wb = cc.weibull_fit(y, ev)
k_hat, lam_w = wb['k'], wb['lam']
sh('weibull k', k_hat, 3, section='The Weibull model')
se_k = k_hat * math.sqrt(wb['cov_loglog'][0, 0])
sh('weibull k se', se_k, 3, section='The Weibull model')
sh('weibull k lo', k_hat * math.exp(-Z * math.sqrt(wb['cov_loglog'][0, 0])), 3, section='The Weibull model')
sh('weibull k hi', k_hat * math.exp(Z * math.sqrt(wb['cov_loglog'][0, 0])), 3, section='The Weibull model')
sh('weibull scale years', 1 / lam_w / 12, 1, section='The Weibull model')
lr_k = 2 * (wb['loglik'] - ex['loglik'])
sh('LR k=1', lr_k, 1, section='The Weibull model')
sh('loglik exp', ex['loglik'], 1, section='The Weibull model')
sh('loglik weib', wb['loglik'], 1, section='The Weibull model')
# check against the general optimizer
gw = pfit('weibull', y, ev)
assert abs(math.exp(gw['x'][0]) - k_hat) < 1e-5 and abs(gw['loglik'] - wb['loglik']) < 1e-6
# Sum of (lam y)^k over everyone equals D (the Cox-Snell residuals sum to the number of events)
assert abs(math.fsum(((lam_w * y) ** k_hat).tolist()) - D) < 1e-6
# profile score is decreasing (checked on a grid)
grid = np.linspace(0.3, 3, 200)


def pscore(k):
    w = y ** k
    return D / k + float(ev @ np.log(y)) - D * float(w @ np.log(y)) / float(w.sum())


assert np.all(np.diff([pscore(k) for k in grid]) < 0)
# KM and fitted curves for the figure
kt, ks = cc.km(y, ev)
OUT['km'] = [[float(a), float(b)] for a, b in zip(kt, ks)]
OUT['exp'] = {'lam': lam}
OUT['weib'] = {'k': k_hat, 'lam': lam_w}
for yrs in (5, 10, 20):
    i = np.searchsorted(kt, 12 * yrs, side='right') - 1
    sh(f'KM {yrs}y', ks[i], 3, section='The Weibull model')
    sh(f'exp S {yrs}y', math.exp(-lam * 12 * yrs), 3, section='The Weibull model')
    sh(f'weib S {yrs}y', math.exp(-(lam_w * 12 * yrs) ** k_hat), 3, section='The Weibull model')

# ------------------------------------------------------------------ 3. regression, time on study
print('3. regression, time on study')
fams = ['exponential', 'weibull', 'gompertz', 'loglogistic', 'lognormal']
yy_ = y / 12                                                       # years for the regression fits
fits = {f: pfit(f, yy_, ev, X) for f in fams}
cox = cc.cox_fit(y, ev, X, ties='efron')
for f in fams:
    sh(f'AIC {f}', fits[f]['aic'], 1, section='Choosing among the models')
    sh(f'loglik {f}', fits[f]['loglik'], 1, section='Choosing among the models')
best = min(fams, key=lambda f: fits[f]['aic'])
OUT['aic_study'] = {f: fits[f]['aic'] for f in fams}
fw = fits['weibull']
kw = math.exp(fw['x'][0])
sh('reg weibull k', kw, 3, section='Regression: the cohort with covariates')
for j, nm in enumerate(['age', 'male', 'current', 'former', 'diabetes']):
    sh(f'weib HR {nm}', math.exp(fw['x'][2 + j]), 2, section='Regression: the cohort with covariates')
    sh(f'cox HR {nm}', math.exp(cox['beta'][j]), 2, section='Regression: the cohort with covariates')
    sh(f'weib se {nm}', fw['se'][2 + j], 3, section='Regression: the cohort with covariates')
    sh(f'cox se {nm}', cox['se'][j], 3, section='Regression: the cohort with covariates')
    # AFT time ratio of the Weibull: exp(-beta/k)
    sh(f'time ratio {nm}', math.exp(-fw['x'][2 + j] / kw), 2, section='Regression: the cohort with covariates')
fg = fits['gompertz']
sh('gompertz b study per year', fg['x'][1], 4, section='Choosing among the models')
fll = fits['loglogistic']
sh('loglogistic sigma', math.exp(fll['x'][1]), 3, section='Choosing among the models')
sh('lognormal sigma', math.exp(fits['lognormal']['x'][1]), 3, section='Choosing among the models')
for j, nm in enumerate(['current']):
    sh('lognormal time ratio current', math.exp(fits['lognormal']['x'][2 + 2]), 2, section='Choosing among the models')
    sh('loglogistic time ratio current', math.exp(fll['x'][2 + 2]), 2, section='Choosing among the models')

# ------------------------------------------------------------------ 4. age as the time scale
print('4. age scale')
ok = d.RIDAGEEX.notna().to_numpy()
entry = d.RIDAGEEX.to_numpy(dtype=float)[ok] / 12
exit_ = entry + y[ok] / 12
ea = ev[ok]
Xa = np.column_stack([male, cur, form, dia])[ok]
afits = {}
for f in fams:
    start = None
    if f == 'gompertz':
        start = [math.log(1e-5), 0.09, 0, 0, 0, 0]
    if f == 'weibull':
        start = [math.log(7.0), math.log(1 / 85), 0, 0, 0, 0]
    if f in ('loglogistic', 'lognormal'):
        start = [math.log(85), math.log(0.12), 0, 0, 0, 0]
    afits[f] = pfit(f, exit_, ea, Xa, entry=entry, start=start)
    sh(f'age AIC {f}', afits[f]['aic'], 1, section='Choosing among the models')
OUT['aic_age'] = {f: afits[f]['aic'] for f in fams}
ga = afits['gompertz']
b_age = ga['x'][1]
sh('gompertz b', b_age, 4, section='Age as the time scale: the Gompertz law')
sh('gompertz b se', ga['se'][1], 4, section='Age as the time scale: the Gompertz law')
sh('doubling', math.log(2) / b_age, 2, section='Age as the time scale: the Gompertz law')
for j, nm in enumerate(['male', 'current', 'former', 'diabetes']):
    sh(f'gomp HR {nm}', math.exp(ga['x'][2 + j]), 2, section='Age as the time scale: the Gompertz law')
coxa = cc.cox_fit(exit_, ea, Xa, ties='efron', start=entry)
for j, nm in enumerate(['male', 'current', 'former', 'diabetes']):
    sh(f'cox age HR {nm}', math.exp(coxa['beta'][j]), 2, section='Age as the time scale: the Gompertz law')
sh('weibull age k', math.exp(afits['weibull']['x'][0]), 2, section='Age as the time scale: the Gompertz law')
# Cox-Snell residuals: H(exit) - H(entry), with delayed entry the residual of a survivor of entry
def cs_resid(fam, fit, t0, t1, Xm):
    m = NPAR[fam]
    eta = Xm @ fit['x'][m:]
    lS1, _ = lnS_lnh(fam, fit['x'][:m], t1, eta)
    if t0 is None:
        return -lS1
    lS0, _ = lnS_lnh(fam, fit['x'][:m], t0, eta)
    return lS0 - lS1


def na_curve(r, dd):
    o = np.argsort(r)
    r, dd = r[o], dd[o]
    ts = np.unique(r[dd == 1])
    out = []
    Hc = 0.0
    for t in ts:
        nrisk = int((r >= t).sum())
        Hc += int(((r == t) & (dd == 1)).sum()) / nrisk
        out.append([float(t), Hc])
    return out


rw = cs_resid('weibull', fw, None, yy_, X)
rg = cs_resid('gompertz', ga, entry, exit_, Xa)
re_ = cs_resid('exponential', afits['exponential'], entry, exit_, Xa)
assert abs(math.fsum(rw.tolist()) - D) < 1e-3          # residuals sum to the number of events at the MLE
OUT['cs_weibull_study'] = na_curve(rw, ev)
OUT['cs_gompertz_age'] = na_curve(rg, ea)
OUT['cs_exponential_age'] = na_curve(re_, ea)
for nm, cur_ in (('weibull study', OUT['cs_weibull_study']), ('gompertz age', OUT['cs_gompertz_age']),
                 ('exponential age', OUT['cs_exponential_age'])):
    a = np.array(cur_)
    i = np.searchsorted(a[:, 0], 0.5, side='right') - 1
    sh(f'CS NA at 0.5 {nm}', a[i, 1], 3, section='Checking a fitted model')
sh('weibull residual sum', math.fsum(rw.tolist()), 1, section='Checking a fitted model')
# AFT models have no free hazard multiplier: their residuals need not sum to D
for fam in ('lognormal', 'loglogistic'):
    rs_ = cs_resid(fam, fits[fam], None, yy_, X)
    sh(f'{fam} residual sum', math.fsum(rs_.tolist()), 1, section='The Weibull model')

# ------------------------------------------------------------------ 5. Gompertz on the life table
print('5. life table')
lt = sv.nchs_life_table_2019()
ages = np.arange(30, 96)
dx, Lx = lt['d'][ages], lt['L'][ages]
mx = dx / Lx
Xl = np.column_stack([np.ones(len(ages)), ages - 60.0])
beta_lt = np.array([math.log(float(mx[30])), 0.08])
for _ in range(50):                                     # Poisson IRLS with offset ln L
    mu = Lx * np.exp(Xl @ beta_lt)
    U = Xl.T @ (dx - mu)
    I = (Xl * mu[:, None]).T @ Xl
    step = np.linalg.solve(I, U)
    beta_lt = beta_lt + step
    if np.max(np.abs(step)) < 1e-13:
        break
b_lt = beta_lt[1]
sh('lt b', b_lt, 4, section='Age as the time scale: the Gompertz law')
sh('lt doubling', math.log(2) / b_lt, 2, section='Age as the time scale: the Gompertz law')
sh('lt m60', math.exp(beta_lt[0]) * 1000, 2, section='Age as the time scale: the Gompertz law')
sh('lt m60 obs', mx[30] * 1000, 2, section='Age as the time scale: the Gompertz law')
fitted = np.exp(Xl @ beta_lt)
rel = mx / fitted
for a_ in (30, 40, 50, 70, 80, 90, 95):
    sh(f'lt ratio {a_}', rel[a_ - 30], 2, section='Age as the time scale: the Gompertz law')
OUT['lifetable'] = {'ages': ages.tolist(), 'mx': mx.tolist(), 'fit': fitted.tolist()}
# NHANES Gompertz baseline (women, never smokers, no diabetes) at the same ages, for the figure
a_g = math.exp(ga['x'][0])
OUT['nhanes_gompertz'] = {'a': a_g, 'b': b_age}
sh('nhanes h60 per 1000', a_g * math.exp(b_age * 60) * 1000, 2, section='Age as the time scale: the Gompertz law')

# ------------------------------------------------------------------ 6. piecewise exponential
print('6. piecewise exponential')
# yearly pieces: rows (person, year) with exposure in months and the event indicator
rows_x, rows_off, rows_d, rows_piece = [], [], [], []
K = 21
for i in range(n):
    for kpiece in range(K):
        a0, a1 = 12 * kpiece, 12 * (kpiece + 1)
        if y[i] <= a0:
            break
        expo = min(y[i], a1) - a0
        rows_x.append(X[i])
        rows_off.append(math.log(expo))
        rows_d.append(1.0 if (ev[i] == 1 and y[i] <= a1) else 0.0)
        rows_piece.append(kpiece)
Xp = np.array(rows_x)
P = np.zeros((len(rows_piece), K))
P[np.arange(len(rows_piece)), rows_piece] = 1.0
Xfull = np.hstack([P, Xp])
off = np.array(rows_off)
dd = np.array(rows_d)
bfull = np.concatenate([np.full(K, math.log(D / T)), np.zeros(5)])
for _ in range(100):
    mu = np.exp(Xfull @ bfull + off)
    U = Xfull.T @ (dd - mu)
    I = (Xfull * mu[:, None]).T @ Xfull
    step = np.linalg.solve(I, U)
    bfull = bfull + step
    if np.max(np.abs(step)) < 1e-12:
        break
pw_beta = bfull[K:]
pw_se = np.sqrt(np.diag(np.linalg.inv(I)))[K:]
sh('pw rows', len(rows_d), 0, section='Piecewise exponential models are Poisson regressions')
for j, nm in enumerate(['age', 'male', 'current', 'former', 'diabetes']):
    sh(f'pw beta {nm}', pw_beta[j], 3, section='Piecewise exponential models are Poisson regressions')
sh('pw max diff cox', np.max(np.abs(pw_beta - cox['beta'])), 3,
   section='Piecewise exponential models are Poisson regressions')
# monthly pieces with full-month exposure for everyone in the risk set: equals Breslow's Cox fit.
coxb = cc.cox_fit(y, ev, X, ties='breslow')
evt = np.unique(y[ev == 1])
ys = np.sort(y)


o_m = np.argsort(y)
idx_m = np.searchsorted(y[o_m], evt, side='left')
dk_m = np.array([np.sum((y == t) & (ev == 1)) for t in evt], dtype=float)


def negll_monthly(v):
    """Poisson log-likelihood with a log rate per event month and full exposure for y_i >= month;
    returns (value, gradient)."""
    al, beta = v[:len(evt)], v[len(evt):]
    eta = X @ beta
    r = np.exp(eta)
    S0 = np.cumsum(r[o_m][::-1])[::-1][idx_m]
    S1 = np.cumsum((r[:, None] * X)[o_m][::-1], axis=0)[::-1][idx_m]
    ea = np.exp(al)
    ll = float(np.sum(ev * eta)) + float(np.sum(dk_m * al)) - float(np.sum(ea * S0))
    g_al = dk_m - ea * S0
    g_b = X.T @ ev - ea @ S1
    return -ll, -np.concatenate([g_al, g_b])


v0 = np.concatenate([np.full(len(evt), math.log(D / T)), np.zeros(5)])
rm = optimize.minimize(negll_monthly, v0, jac=True, method='L-BFGS-B', options={'maxiter': 50000, 'ftol': 1e-16, 'gtol': 1e-9})
diff_monthly = float(np.max(np.abs(rm.x[len(evt):] - coxb['beta'])))
assert diff_monthly < 1e-5, diff_monthly
sh('monthly pieces', len(evt), 0, section='Piecewise exponential models are Poisson regressions')

# ------------------------------------------------------------------ 7. simulations
print('7. simulations')
NREP, NS = 1000, 200


def km_median_vec(t, e):
    """Kaplan-Meier median for continuous data without ties (vectorized)."""
    o = np.argsort(t)
    ts, es = t[o], e[o]
    S = np.cumprod(1.0 - es / (len(t) - np.arange(len(t))))
    idx = np.nonzero(S <= 0.5)[0]
    return float(ts[idx[0]]) if len(idx) else float('nan')


def weib_median(t, e):
    w = cc.weibull_fit(t, e)
    return math.log(2) ** (1 / w['k']) / w['lam']


def sim(seed0, draw, true_median, fitters):
    out = {k: [] for k in fitters}
    for s in range(30):
        rng = np.random.default_rng(seed0 + s)
        est = {k: [] for k in fitters}
        for _ in range(NREP):
            t, c = draw(rng)
            yy = np.minimum(t, c)
            ee = (t <= c).astype(float)
            for k, fn in fitters.items():
                est[k].append(fn(yy, ee))
        for k in fitters:
            a = np.array(est[k])
            a = a[np.isfinite(a)]
            out[k].append((float(np.mean(a) / true_median - 1), float(np.mean((a - true_median) ** 2)), len(a)))
    return out


fit_exp_med = lambda t, e: math.log(2) * float(np.sum(t)) / float(np.sum(e))  # noqa: E731
fitters = {'km': km_median_vec, 'weibull': weib_median, 'exponential': fit_exp_med}

# (a) Weibull k = 1.5, scale 1 (median ln2^(1/1.5)); exponential censoring with rate 0.3 (22.5057% censored, exact)
kA = 1.5
draw_a = lambda rng, m=NS: (rng.weibull(kA, m), rng.exponential(1 / 0.3, m))  # noqa: E731
med_a = math.log(2) ** (1 / kA)
res_a = sim(81_000_001, draw_a, med_a, {'km': km_median_vec, 'weibull': weib_median})
# (b) exponential rate 1; censoring rate 0.3
draw_b = lambda rng, m=NS: (rng.exponential(1.0, m), rng.exponential(1 / 0.3, m))  # noqa: E731
res_b = sim(81_100_001, draw_b, math.log(2), fitters)
# (c) log-normal (mu 0, sigma 1) fitted by a Weibull; censoring rate 0.15
draw_c = lambda rng, m=NS: (rng.lognormal(0.0, 1.0, m), rng.exponential(1 / 0.15, m))  # noqa: E731
res_c = sim(83_000_001, draw_c, 1.0, {'km': km_median_vec, 'weibull': weib_median})
# (d) Weibull shape 2 fitted by an exponential; censoring rate 0.3
draw_d = lambda rng, m=NS: (rng.weibull(2.0, m), rng.exponential(1 / 0.3, m))  # noqa: E731
res_d = sim(84_000_001, draw_d, math.log(2) ** 0.5, {'km': km_median_vec, 'exponential': fit_exp_med})


def report(tag, res, pairs):
    for k in res:
        show3(f'{tag} bias {k}', [100 * r[0] for r in res[k]], 1, section='Efficiency and robustness: a simulation')
    for k in pairs:
        show3(f'{tag} eff {k}', [rk[1] / rp[1] for rk, rp in zip(res['km'], res[k])], 2,
              section='Efficiency and robustness: a simulation')
    for k in res:
        assert min(r[2] for r in res[k]) >= 990, (tag, k)       # undefined medians are rare


report('A', res_a, ['weibull'])
report('B', res_b, ['weibull', 'exponential'])
report('C', res_c, ['weibull'])
report('D', res_d, ['exponential'])
# censored share in each design, exactly by quadrature: P(C < T) = 1 - int f_T(t) S_C(t) dt
from scipy import integrate  # noqa: E402
DESIGNS = {  # (density of T, censoring rate)
    'A': (lambda t: stats.weibull_min.pdf(t, 1.5), 0.3),
    'B': (lambda t: math.exp(-t), 0.3),
    'C': (lambda t: stats.lognorm.pdf(t, 1.0), 0.15),
    'D': (lambda t: stats.weibull_min.pdf(t, 2.0), 0.3),
}
for tag, (fT, cr) in DESIGNS.items():
    pev = integrate.quad(lambda t: fT(t) * math.exp(-cr * t), 0, np.inf, limit=400, epsabs=1e-13)[0]
    sh(f'censored share {tag}', 100 * (1 - pev), 0, section='Efficiency and robustness: a simulation')
assert abs(100 * (1 - integrate.quad(lambda t: DESIGNS['A'][0](t) * math.exp(-0.3 * t), 0, np.inf)[0]) - 22.5057) < 1e-3


# limits of the misspecified fits (maximizers of the expected censored log-likelihood), by quadrature
def censored_moments(fT, ST, cr):
    """E[delta], E[delta ln Y], and functions E[Y], E[Y^k] for Y = min(T, C), C exponential with rate cr."""
    Ed = integrate.quad(lambda t: fT(t) * math.exp(-cr * t), 0, np.inf, limit=400)[0]
    Edl = integrate.quad(lambda t: math.log(t) * fT(t) * math.exp(-cr * t), 0, np.inf, limit=400)[0]

    def EYk(k):
        return integrate.quad(lambda t: k * t ** (k - 1) * ST(t) * math.exp(-cr * t), 0, np.inf, limit=400)[0]
    return Ed, Edl, EYk


# design D: exponential fitted to Weibull(2) lifetimes; lambda* = E[delta]/E[Y]
Ed, Edl, EYk = censored_moments(DESIGNS['D'][0], lambda t: math.exp(-t * t), 0.3)
lam_star = Ed / EYk(1.0)
bias_D = (math.log(2) / lam_star) / math.sqrt(math.log(2)) - 1
# design C: Weibull fitted to log-normal lifetimes; profile in k: rho = E[delta]/E[Y^k]
Ed, Edl, EYk = censored_moments(DESIGNS['C'][0], lambda t: float(stats.lognorm.sf(t, 1.0)), 0.15)
prof = lambda k: -(Ed * math.log(k) + Ed * math.log(Ed / EYk(k)) + (k - 1) * Edl)  # noqa: E731
kst = optimize.minimize_scalar(prof, bounds=(0.3, 5), method='bounded', options={'xatol': 1e-10}).x
lam_c = (Ed / EYk(kst)) ** (1 / kst)
bias_C = math.log(2) ** (1 / kst) / lam_c - 1                    # true median of the log-normal is 1
sh('limit bias D', 100 * bias_D, 2, section='Efficiency and robustness: a simulation')
sh('limit bias C', 100 * bias_C, 2, section='Efficiency and robustness: a simulation')

# coverage of four intervals for an exponential rate, small samples: n = 20, rate 1, censoring rate 0.5
cov = {'wald': [], 'logwald': [], 'lr': [], 'garwood': []}
for s in range(30):
    rng = np.random.default_rng(85_000_001 + s)
    hits = {k: 0 for k in cov}
    m = 0
    for _ in range(2000):
        t = rng.exponential(1.0, 20)
        c = rng.exponential(2.0, 20)
        yy, ee = np.minimum(t, c), (t <= c)
        Dk, Tk = int(ee.sum()), float(yy.sum())
        if Dk == 0:
            continue
        m += 1
        lh = Dk / Tk
        hits['wald'] += abs(lh - 1) <= Z * lh / math.sqrt(Dk)
        hits['logwald'] += abs(math.log(lh)) <= Z / math.sqrt(Dk)
        hits['lr'] += 2 * (Dk * math.log(lh) - Dk + Tk) <= stats.chi2.ppf(0.95, 1)
        hits['garwood'] += stats.chi2.ppf(0.025, 2 * Dk) / 2 / Tk <= 1 <= stats.chi2.ppf(0.975, 2 * Dk + 2) / 2 / Tk
    for k in cov:
        cov[k].append(F(hits[k], m))
for k in cov:
    show3(f'coverage {k}', [float(v) for v in cov[k]], 3, section='The exponential model')

# ------------------------------------------------------------------ 8. worked problems
print('8. worked problems')
# Problem 1: Type II, n = 10, r = 7, total time on test 36 (thousand hours)
Tt, r_ = 36.0, 7
sh('P1 mean', Tt / r_, 3, section='Worked problems')
lo_m = 2 * Tt / stats.chi2.ppf(0.975, 2 * r_)
hi_m = 2 * Tt / stats.chi2.ppf(0.025, 2 * r_)
sh('P1 chi lo q', stats.chi2.ppf(0.025, 2 * r_), 3, section='Worked problems')
sh('P1 chi hi q', stats.chi2.ppf(0.975, 2 * r_), 3, section='Worked problems')
sh('P1 lo', lo_m, 2, section='Worked problems')
sh('P1 hi', hi_m, 2, section='Worked problems')
sh('P1 wald lo', Tt / r_ * math.exp(-Z / math.sqrt(r_)), 2, section='Worked problems')
sh('P1 wald hi', Tt / r_ * math.exp(Z / math.sqrt(r_)), 2, section='Worked problems')
# Problem 2: Weibull fit by hand on five times, two censored
y5 = np.array([2.0, 3.0, 5.0, 7.0, 8.0])
d5 = np.array([1.0, 1.0, 0.0, 1.0, 0.0])
w5 = cc.weibull_fit(y5, d5)
sh('P2 k', w5['k'], 3, section='Worked problems')
sh('P2 lam', w5['lam'], 4, section='Worked problems')
sh('P2 sum ln y events', float(d5 @ np.log(y5)), 4, section='Worked problems')
ex5 = cc.exponential_fit(y5, d5)
sh('P2 exp lam', F(3, 25), 2, section='Worked problems')
assert abs(ex5['lam'] - 0.12) < 1e-15
sh('P2 LR', 2 * (w5['loglik'] - ex5['loglik']), 3, section='Worked problems')
score1 = 3 / 1 + float(d5 @ np.log(y5)) - 3 * float(y5 @ np.log(y5)) / float(y5.sum())
sh('P2 score at 1', score1, 3, section='Worked problems')
# Problem 3: time ratio vs hazard ratio for current smoking in the Weibull fit
sh('P3 beta cur', fw['x'][4], 3, section='Worked problems')
sh('P3 k', kw, 3, section='Worked problems')
# Problem 4: Gompertz median remaining life at 60 for the NHANES baseline and for a current smoker
for nm, mult in (('base', 1.0), ('current', math.exp(ga['x'][3]))):
    a60 = a_g * math.exp(b_age * 60) * mult
    s_med = math.log(1 + b_age * math.log(2) / a60) / b_age
    sh(f'P4 median remaining {nm}', s_med, 1, section='Worked problems')
    sh(f'P4 h60 {nm}', a60 * 1000, 2, section='Worked problems')
# Problem 5: log-logistic proportional odds: odds ratio of dying by any time for current smokers
sig_ll = math.exp(fll['x'][1])
sh('P5 odds ratio', math.exp(-fll['x'][4] / sig_ll), 2, section='Worked problems')
sh('P5 gamma', fll['x'][4], 3, section='Worked problems')
sh('P5 sigma', sig_ll, 3, section='Worked problems')

# claims in the text
assert afits['exponential']['aic'] - afits['gompertz']['aic'] > 1900
sh('AIC gap loglogistic-weibull', fits['loglogistic']['aic'] - fits['weibull']['aic'], 1, section='Worked problems')
hr_d = max(abs(math.exp(fw['x'][2 + j]) - math.exp(cox['beta'][j])) for j in range(5))
hr_d2 = max(abs(math.exp(ga['x'][2 + j]) - math.exp(coxa['beta'][j])) for j in range(4))
print('max HR diffs', hr_d, hr_d2)
assert max(hr_d, hr_d2) <= 0.051
se_d = max(abs(fw['se'][2 + j] - cox['se'][j]) for j in range(5))
print('max SE diff', se_d)
assert se_d < 0.0015
inv_c = 1 / med_iqr([rk[1] / rp[1] for rk, rp in zip(res_c['km'], res_c['weibull'])])[0]
inv_d = 1 / med_iqr([rk[1] / rp[1] for rk, rp in zip(res_d['km'], res_d['exponential'])])[0]
sh('inv eff C', inv_c, 1, section='Efficiency and robustness: a simulation')
sh('inv eff D', inv_d, 0, section='Efficiency and robustness: a simulation')
print('1/eff C, D', 1 / med_iqr([rk[1] / rp[1] for rk, rp in zip(res_c['km'], res_c['weibull'])])[0],
      1 / med_iqr([rk[1] / rp[1] for rk, rp in zip(res_d['km'], res_d['exponential'])])[0])
mid = (ages >= 50) & (ages <= 90)
print('life table max dev 50-90', np.max(np.abs(rel[mid] - 1)))
sh('life table max dev 50-90', 100 * np.max(np.abs(rel[mid] - 1)), 0, section='Age as the time scale: the Gompertz law')
print('age shift', math.log(math.exp(ga['x'][3])) / b_age)
# where the exponential crosses the Kaplan-Meier curve
Sexp = np.exp(-lam * kt)
cross = kt[np.nonzero(Sexp >= ks)[0][-1]] if np.any(Sexp >= ks) else None
first_above = kt[np.nonzero((Sexp >= ks) & (kt > 24))[0][0]]
sh('exp crosses KM years', first_above / 12, 1, near='crosses')
assert 8.5 < math.log(math.exp(ga['x'][3])) / b_age < 9.5

json_path = os.path.join(HERE, 'data', 'parametric-survival-models.json')
with open(json_path, 'w') as fh:
    json.dump(OUT, fh)
page.done()
