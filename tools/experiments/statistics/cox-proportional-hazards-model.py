"""Numbers for the library article `cox-proportional-hazards-model` (The Cox Proportional Hazards Model),
statistics collection, unit Survival Analysis.

System Python (pandas for the NHANES files; NumPy and SciPy). About two minutes, most of it the exact
(discrete) partial likelihood on the cohort. Run from the repository root:

    python tools/experiments/statistics/cox-proportional-hazards-model.py [--draft]

Fitter: coxcore.py (written for this unit). It was checked against
- the closed-form results of Therneau's validation data ("test data 1", six subjects): Breslow
  beta = ln((3 + sqrt 33)/2) = 1.475285, Efron 1.676857 with loglik -3.358979, U(0) = 52/48,
  I(0) = 83/144, I(beta) = 0.612632, exact partial likelihood maximized only at infinity (Therneau,
  vignette "validate" of the R package survival, sections "Test data 1"; Therneau and Grambsch 2000,
  Appendix E);
- the SAS/STAT PROC PHREG Getting Started example 1 (rat carcinogen data of Kalbfleisch and Prentice):
  Breslow estimate -0.59590, standard error 0.34840, likelihood ratio 2.8784, score 3.0001, Wald 2.9254;
- R 4.5.0 with survival 3.8.3 (run by hand, not by this script), on the rats data: Efron -0.5686426891
  (SE 0.3472009363, LR 2.6415807856, score 2.7458674650), exact -0.6294874889 (SE 0.3613035077, LR
  3.0243704825, score 3.1227121013); and on the NHANES cohort below, coefficients, log-likelihoods and
  cox.zph tests (transform 'km' and 'identity') agree with this script to all digits R prints.
  Those R numbers are asserted below as constants (R_* names).

Sections
1. Validation (exact fractions where the closed forms allow).
2. The NHANES 1999-2000 mortality cohort (survcovars.nhanes_1999_cohort(), ages 20 to 84; time on study in
   months from the examination; follow-up to 31 December 2019).
3. Fits with the three tie methods; hazard ratios and intervals; global tests.
4. Theorem 3 on the cohort: score test at zero = log-rank (diabetes as the group).
5. Breslow's estimator: predicted survival at 10 years; at beta = 0 it is Nelson-Aalen.
6. Proportional hazards: the score tests of beta(t) = beta + theta g(t); log-minus-log curves (written to
   data/cox-proportional-hazards-model.json for the figure script).
7. Age as the time scale (delayed entry at the age at examination, RIDAGEEX, months).
8. Non-collapsibility: the marginal hazard ratio when an independent covariate is omitted (exact
   formula), the limit of the Cox estimate (numerical root of the limiting estimating equation),
   simulation (30 seeds 71,000,001 to 71,000,030, n = 2,000 each).
9. Worked problems.
"""
import json
import math
import os
import sys
import tempfile
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from scipy import integrate, optimize, stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page, fmt  # noqa: E402
import coxcore as cc  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('cox-proportional-hazards-model', allow_missing=DRAFT)
Z = float(stats.norm.ppf(0.975))
OUT = {}


def sh(label, value, places, **kw):
    return page.show(label, value, places, **kw)


def med_iqr(v):
    q = np.percentile(np.asarray(v, dtype=float), [25, 50, 75])
    return float(q[1]), float(q[0]), float(q[2])


# ------------------------------------------------------------------ 1. validation
print('1. validation')
t1 = [1, 1, 6, 6, 8, 9]
e1 = [1, 0, 1, 1, 0, 1]
x1 = [1, 1, 1, 0, 0, 0]
fb = cc.cox_fit(t1, e1, x1, ties='breslow')
fe = cc.cox_fit(t1, e1, x1, ties='efron')
fx = cc.cox_fit(t1, e1, x1, ties='exact')
b_closed = math.log((3 + math.sqrt(33)) / 2)
assert abs(fb['beta'][0] - b_closed) < 1e-9
assert abs(fe['beta'][0] - 1.676857) < 5e-7
# the vignette prints LL(beta) = -3.358979; its own closed form 2b - ln(3r+3) - ln(r+3) - ln(r/2+5/2) and
# R's coxph both give -3.35897484, so the printed last digits are a slip
rr = math.exp(fe['beta'][0])
assert abs(fe['loglik'] - (2 * fe['beta'][0] - math.log(3 * rr + 3) - math.log(rr + 3) - math.log(rr / 2 + 2.5))) < 1e-12
assert abs(fe['loglik'] + 3.35897484026) < 1e-10
assert abs(fe['U0'][0] - 52 / 48) < 1e-12 and abs(fe['I0'][0, 0] - 83 / 144) < 1e-12
assert abs(fe['info'][0, 0] - 0.612632) < 5e-7
assert fx['diverged']
# Breslow U(0) = 1 = O - E exactly, I(0) = 5/8 (from the closed forms r/(r+1)^2 + 6r/(r+3)^2 at r = 1)
assert abs(fb['U0'][0] - 1) < 1e-12 and abs(fb['I0'][0, 0] - (F(1, 4) + F(6, 16))) < 1e-12
# exact likelihood at time 6: risk set {x=1, x=0, x=0, x=0}; pairs: 3 with r, 3 with 1
# rats (SAS PHREG documentation, Breslow)
rats = np.array("""143 1 0 164 1 0 188 1 0 188 1 0 190 1 0 192 1 0 206 1 0 209 1 0 213 1 0 216 1 0 220 1 0 227 1 0
230 1 0 234 1 0 246 1 0 265 1 0 304 1 0 216 0 0 244 0 0 142 1 1 156 1 1 163 1 1 198 1 1 205 1 1 232 1 1 232 1 1
233 1 1 233 1 1 233 1 1 233 1 1 239 1 1 240 1 1 261 1 1 280 1 1 280 1 1 296 1 1 296 1 1 323 1 1 204 0 1 344 0 1
""".split(), dtype=float).reshape(-1, 3)
rb = cc.cox_fit(rats[:, 0], rats[:, 1], rats[:, 2], ties='breslow')
assert round(rb['beta'][0], 5) == -0.59590 and round(rb['se'][0], 5) == 0.34840
assert round(rb['lr'], 4) == 2.8784 and round(rb['score_test'], 4) == 3.0001
# SAS prints the Wald chi-squared as 2.9254; this fit and R's give 2.92532 (the last digit differs, as
# SAS's iterations stop earlier); agreement to 1e-4
assert abs(rb['wald'] - 2.9254) < 1.5e-4
R_RATS = {'efron': (-0.5686426891, 0.3472009363, 2.6415807856, 2.7458674650),
          'exact': (-0.6294874889, 0.3613035077, 3.0243704825, 3.1227121013)}
for ties, (b, s, lr, sc) in R_RATS.items():
    f = cc.cox_fit(rats[:, 0], rats[:, 1], rats[:, 2], ties=ties)
    assert abs(f['beta'][0] - b) < 1e-8 and abs(f['se'][0] - s) < 1e-8
    assert abs(f['lr'] - lr) < 1e-8 and abs(f['score_test'] - sc) < 1e-8
sh('test1 breslow', b_closed, 4, near='sqrt{33}')
sh('test1 efron', fe['beta'][0], 4, section='Worked problems')
sh('rats breslow', rb['beta'][0], 5, near='SAS')
sh('rats breslow se', rb['se'][0], 5, near='SAS')
sh('rats efron', R_RATS['efron'][0], 5, near='rat')
sh('rats exact', R_RATS['exact'][0], 5, near='rat')

# ------------------------------------------------------------------ 2. cohort
print('2. cohort')
import survcovars as scov  # noqa: E402
import survdata as sv  # noqa: E402
import pandas as pd  # noqa: E402

d = scov.nhanes_1999_cohort()            # ages 20-84, diabetes 1 vs 2, smoking known (writer B's function)
# age at examination in months (for the age time scale)
url, sha = sv.NHANES_1999['DEMO.xpt']
demo = pd.read_sas(sv._get(url, Path(tempfile.gettempdir()) / 'nhanes-1999-2000-DEMO.xpt', sha), format='xport')
demo['seqn'] = demo.SEQN.astype(int)
d = d.merge(demo[['seqn', 'RIDAGEEX']], on='seqn', how='left', validate='one_to_one')
n, D = len(d), int(d.death.sum())
assert (n, D) == (4114, 1240), (n, D)
y = d.months.to_numpy(dtype=float)
ev = d.death.to_numpy(dtype=int)
cur = (d.smoke == 'current').to_numpy(dtype=float)
form = (d.smoke == 'former').to_numpy(dtype=float)
dia = d.diabetes.to_numpy(dtype=float)
male = (d.sex == 1).to_numpy(dtype=float)
age = d.age.to_numpy(dtype=float)
X = np.column_stack([(age - 60) / 10, male, cur, form, dia])
names = ['age', 'male', 'current', 'former', 'diabetes']
evt = np.unique(y[ev == 1])
ties_max = int(pd.Series(y[ev == 1]).value_counts().max())
page.text('n', f'{n:,}', near='adults')
page.text('deaths', f'{D:,}', near='deaths')
sh('n current', int(cur.sum()), 0, near='smoked cigarettes')
sh('n female', int(n - male.sum()), 0, near='women')
sh('n former', int(form.sum()), 0, near='former')
sh('n never', int(n - cur.sum() - form.sum()), 0, near='never')
sh('n diabetes', int(dia.sum()), 0, near='diabetes')
sh('n male', int(male.sum()), 0, near='men')
for g, mask in (('current', cur == 1), ('former', form == 1), ('never', (cur == 0) & (form == 0))):
    sh(f'death share {g}', F(int(ev[mask].sum()), int(mask.sum())) * 100, 1, section=None, near='died')
    sh(f'male share {g}', F(int(male[mask].sum()), int(mask.sum())) * 100, 1, near='Men made up')
    if g != 'never':
        sh(f'mean age {g}', F(int(age[mask].sum()), int(mask.sum())), 1, near='years old')
sh('max months', int(y.max()), 0, near='months')
sh('median follow-up censored', float(np.median(y[ev == 0])), 0, near='months')
sh('distinct event months', len(evt), 0, near='distinct')
sh('max tie', ties_max, 0, near='deaths in')
assert y.min() == 1                                        # no follow-up time of 0 months in this cohort

# ------------------------------------------------------------------ 3. fits
print('3. fits')
fits = {t: cc.cox_fit(y, ev, X, ties=t) for t in ('breslow', 'efron', 'exact')}
fE = fits['efron']
for j, nm in enumerate(names):
    b, s = fE['beta'][j], fE['se'][j]
    sh(f'beta {nm}', b, 3, section='The cohort, fitted')
    sh(f'se {nm}', s, 3, section='The cohort, fitted')
    sh(f'HR {nm}', math.exp(b), 2, section='The cohort, fitted')
    sh(f'HR lo {nm}', math.exp(b - Z * s), 2, section='The cohort, fitted')
    sh(f'HR hi {nm}', math.exp(b + Z * s), 2, section='The cohort, fitted')
for t in ('breslow', 'exact'):
    for j, nm in enumerate(names):
        sh(f'beta {t} {nm}', fits[t]['beta'][j], 3, section='Tied times')
sh('max diff breslow-efron', np.max(np.abs(fits['breslow']['beta'] - fE['beta'])), 4, section='Tied times')
sh('max diff exact-efron', np.max(np.abs(fits['exact']['beta'] - fE['beta'])), 4, section='Tied times')
sh('LR', fE['lr'], 1, near='likelihood ratio')
sh('Wald', fE['wald'], 1, near='Wald')
sh('score', fE['score_test'], 1, near='score')
sh('loglik0', fE['loglik0'], 2, near='ell_P')
sh('loglik', fE['loglik'], 2, near='ell_P')
sh('iterations', fE['iterations'], 0, near='iterations')
# R 4.5.0 / survival 3.8.3 on the same cohort (constants pasted from the R session; see the docstring)
R_COEF = {'efron': [0.8866376307, 0.2665113856, 0.8199237001, 0.1091754109, 0.6227185379],
          'breslow': [0.8851646773, 0.2660746898, 0.8188875751, 0.1092996866, 0.6215188090],
          'exact': [0.8886584752, 0.2676172411, 0.8233575512, 0.1094295893, 0.6247809950]}
R_LOGLIK = {'efron': (-10082.68634782, -8984.29143814), 'breslow': (-10083.64930211, -8987.83406662),
            'exact': (-8753.29592577, -7654.68251900)}
R_SE_EFRON = [0.02370515031, 0.05919137856, 0.07773098843, 0.06675398192, 0.06915445000]
for t in R_COEF:
    assert np.allclose(fits[t]['beta'], R_COEF[t], atol=2e-8), t
    assert abs(fits[t]['loglik0'] - R_LOGLIK[t][0]) < 1e-6 and abs(fits[t]['loglik'] - R_LOGLIK[t][1]) < 1e-6, t
assert np.allclose(fE['se'], R_SE_EFRON, atol=2e-9)
# a combined contrast: current smoker with diabetes vs never smoker without, same age and sex
cvec = np.array([0, 0, 1, 0, 1.0])
bc = float(cvec @ fE['beta'])
sc_ = math.sqrt(float(cvec @ fE['cov'] @ cvec))
sh('combo HR', math.exp(bc), 2, section='Worked problems')
sh('combo lo', math.exp(bc - Z * sc_), 2, section='Worked problems')
sh('combo hi', math.exp(bc + Z * sc_), 2, section='Worked problems')
sh('combo se', sc_, 3, section='Worked problems')
sh('cov cur diab', fE['cov'][2, 4] * 1e4, 2, section='Worked problems')
OUT['beta'] = fE['beta'].tolist()

# smoking alone and diabetes alone (unadjusted), to show what adjustment does
fs = cc.cox_fit(y, ev, np.column_stack([cur, form]), ties='efron')
sh('HR current unadjusted', math.exp(fs['beta'][0]), 2, near='unadjusted')
sh('HR former unadjusted', math.exp(fs['beta'][1]), 2, near='unadjusted')

# ------------------------------------------------------------------ 4. Theorem 3
print('4. score = log-rank')
import survtools as st  # noqa: E402
lr_ = st.logrank(y, ev, dia.astype(int))
fx1 = cc.cox_fit(y, ev, dia, ties='exact')
fb1 = cc.cox_fit(y, ev, dia, ties='breslow')
fe1 = cc.cox_fit(y, ev, dia, ties='efron')
assert abs(lr_['chi2'] - 385.9684) < 5e-5            # R survdiff
assert abs(fx1['U0'][0] - lr_['U']) < 1e-8 and abs(fx1['I0'][0, 0] - lr_['V']) < 1e-7
assert abs(fb1['U0'][0] - lr_['U']) < 1e-8
sh('O1', lr_['O1'], 0, section='The score test at zero is the log-rank test')
sh('E1', lr_['E1'], 2, section='The score test at zero is the log-rank test')
sh('U', lr_['U'], 2, section='The score test at zero is the log-rank test')
sh('V hyper', lr_['V'], 2, section='The score test at zero is the log-rank test')
sh('V breslow', fb1['I0'][0, 0], 2, section='The score test at zero is the log-rank test')
sh('chi2 logrank', lr_['chi2'], 2, section='The score test at zero is the log-rank test')
sh('chi2 breslow', fb1['score_test'], 2, section='The score test at zero is the log-rank test')
sh('U efron', fe1['U0'][0], 2, section='The score test at zero is the log-rank test')
sh('chi2 efron', fe1['score_test'], 2, section='The score test at zero is the log-rank test')

# ------------------------------------------------------------------ 5. Breslow baseline
print('5. baseline')
tb, jb = cc.breslow_baseline(fE['beta'], y, ev, X, ties='efron')
H0 = np.cumsum(jb)


def H0_at(t):
    i = np.searchsorted(tb, t, side='right')
    return float(H0[i - 1]) if i > 0 else 0.0


profiles = {'never, no diabetes': np.array([0, 1, 0, 0, 0.0]),
            'current, no diabetes': np.array([0, 1, 1, 0, 0.0]),
            'never, diabetes': np.array([0, 1, 0, 0, 1.0]),
            'current, diabetes': np.array([0, 1, 1, 0, 1.0])}
S120 = {k: math.exp(-H0_at(120) * math.exp(float(v @ fE['beta']))) for k, v in profiles.items()}
for k, v in S120.items():
    sh(f'S120 {k}', v, 3, section='The baseline hazard, estimated')
sh('H0 120', H0_at(120), 4, section='The baseline hazard, estimated')
# at beta = 0, Breslow = Nelson-Aalen
t0, j0 = cc.breslow_baseline(np.zeros(5), y, ev, X)
tab = st.risk_table(y, ev)
assert np.allclose(np.cumsum(j0), np.cumsum(tab['d'] / tab['n']))
OUT['S_curves'] = {k: [[float(t), math.exp(-float(h) * math.exp(float(v @ fE['beta'])))] for t, h in zip(tb, H0)]
                   for k, v in profiles.items()}

# ------------------------------------------------------------------ 6. proportional hazards
print('6. PH checks')
kt, ks = cc.km(y, ev)


def gkm(u):
    i = np.searchsorted(kt, u)
    return 1 - (ks[i - 1] if i > 0 else 1.0)


zg, zdf, zs, _ = cc.ph_score_test(fE['beta'], y, ev, X, gkm, ties='efron')
R_ZPH_KM = [0.21573017, 1.67459647, 1.92447208, 0.53999446, 1.18714362, 6.17146217]  # R cox.zph, 'km'
assert np.allclose(zs + [zg], R_ZPH_KM, atol=1e-7)
for j, nm in enumerate(names):
    sh(f'zph {nm}', zs[j], 2, section='Checking proportional hazards')
    sh(f'zph p {nm}', float(stats.chi2.sf(zs[j], 1)), 2, section='Checking proportional hazards')
sh('zph global', zg, 2, section='Checking proportional hazards')
sh('zph global p', float(stats.chi2.sf(zg, zdf)), 2, section='Checking proportional hazards')
zgi, _, zsi, _ = cc.ph_score_test(fE['beta'], y, ev, X, lambda u: u, ties='efron')
assert abs(zgi - 6.43590223) < 1e-7                       # R cox.zph, transform 'identity'
sh('zph global identity', zgi, 2, section='Checking proportional hazards')
# scaled Schoenfeld residuals for the figure: beta_j + (d * V r)_j
ts_, rs_ = cc.schoenfeld(fE['beta'], y, ev, X, ties='efron')
scaled = fE['beta'][None, :] + D * rs_ @ fE['cov']
OUT['schoenfeld'] = {'t': ts_.tolist(), 'age': scaled[:, 0].tolist(), 'current': scaled[:, 2].tolist(),
                     'beta_age': float(fE['beta'][0]), 'beta_current': float(fE['beta'][2])}
# log-minus-log Kaplan-Meier curves by smoking group
OUT['loglog'] = {}
for g, mask in (('never', (cur == 0) & (form == 0)), ('former', form == 1), ('current', cur == 1)):
    gt, gs = cc.km(y[mask], ev[mask])
    OUT['loglog'][g] = [[float(a), float(b)] for a, b in zip(gt, gs) if 0 < b < 1]



def lml(g, m):
    a = np.array(OUT['loglog'][g])
    i = np.searchsorted(a[:, 0], m, side='right') - 1
    return math.log(-math.log(a[i, 1]))


for m in (12, 60, 120, 240):
    sh(f'gap current-never {m}', lml('current', m) - lml('never', m), 2, section='Checking proportional hazards')
for m in (12, 240):
    sh(f'gap former-never {m}', lml('former', m) - lml('never', m), 2, section='Checking proportional hazards')

# ------------------------------------------------------------------ 7. age as the time scale
print('7. age time scale')
okage = d.RIDAGEEX.notna().to_numpy()
sh('missing exam age', int((~okage).sum()), 0, near='RIDAGEEX')
entry = d.RIDAGEEX.to_numpy(dtype=float)[okage]
exit_ = entry + y[okage]
# an exit at the entry month (death in month 0) is moved to entry + 0.5 so that start < stop
exit_ = np.where(exit_ <= entry, entry + 0.5, exit_)
Xa = np.column_stack([male, cur, form, dia])[okage]
fa = cc.cox_fit(exit_, ev[okage], Xa, ties='efron', start=entry)
fT = cc.cox_fit(y[okage], ev[okage], X[okage], ties='efron')
for j, nm in enumerate(['male', 'current', 'former', 'diabetes']):
    sh(f'age-scale HR {nm}', math.exp(fa['beta'][j]), 2, section='Age as the time scale')
    sh(f'study-scale HR {nm}', math.exp(fT['beta'][j + 1]), 2, section='Age as the time scale')
sh('age-scale n', int(okage.sum()), 0, section='Age as the time scale', near='adults')

# ------------------------------------------------------------------ 8. non-collapsibility
print('8. non-collapsibility')
lam, beta_t, gam = 1.0, math.log(2), math.log(4)


def S_marg(t, x):
    a = lam * math.exp(beta_t * x)
    return 0.5 * math.exp(-a * t) + 0.5 * math.exp(-a * math.exp(gam) * t)


def f_marg(t, x):
    a = lam * math.exp(beta_t * x)
    return 0.5 * a * math.exp(-a * t) + 0.5 * a * math.exp(gam) * math.exp(-a * math.exp(gam) * t)


def hr_marg(t):
    return (f_marg(t, 1) / S_marg(t, 1)) / (f_marg(t, 0) / S_marg(t, 0))


hr_pts = {tt: hr_marg(tt) for tt in (0.0, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0)}
for tt, v in hr_pts.items():
    sh(f'marginal HR t={tt}', v, 3, section='Non-collapsibility: omitting an independent covariate')
tmin = optimize.minimize_scalar(hr_marg, bounds=(0.01, 5), method='bounded')
sh('HR min', tmin.fun, 3, section='Non-collapsibility: omitting an independent covariate')
sh('HR argmin', tmin.x, 2, section='Non-collapsibility: omitting an independent covariate')
OUT['marginal_hr'] = [[float(t), hr_marg(float(t))] for t in np.linspace(0, 4, 161)]


# the marginal ratio can cross 1: W in {1, 1000} with probability 1/2 each, e^beta = 1.1
def m_two(u):
    w = np.array([1.0, 1000.0])
    e = np.exp(-u * w)
    return float(w @ e / e.sum())


for u, shown in ((0.001, '1.022'), (0.002, '0.922'), (0.005, '0.725')):
    v = 1.1 * m_two(1.1 * u) / m_two(u)
    page.text(f'two-point ratio u={u}', fmt(v, 3), section='Non-collapsibility: omitting an independent covariate')
    assert fmt(v, 3) == shown
# gamma frailty: m(u) = kappa/(lambda + u); ratio between 1 and e^beta (spot check against quadrature)
kap, lamg = 2.0, 3.0
for u in (0.1, 1.0, 10.0):
    num = integrate.quad(lambda w: w * math.exp(-u * w) * stats.gamma.pdf(w, kap, scale=1 / lamg), 0, np.inf)[0]
    den = integrate.quad(lambda w: math.exp(-u * w) * stats.gamma.pdf(w, kap, scale=1 / lamg), 0, np.inf)[0]
    assert abs(num / den - kap / (lamg + u)) < 1e-8
    r_ = 2.0 * (lamg + u) / (lamg + 2.0 * u)
    assert 1 < r_ < 2
# a non-collapsible odds ratio: control risks 0.2, 0.8; conditional odds ratio 2
p0 = [F(1, 5), F(4, 5)]
p1 = [2 * p / (1 - p) / (1 + 2 * p / (1 - p)) for p in p0]
assert p1 == [F(1, 3), F(8, 9)]
m0, m1 = (p0[0] + p0[1]) / 2, (p1[0] + p1[1]) / 2
or_m = (m1 / (1 - m1)) / (m0 / (1 - m0))
sh('marginal treated risk', m1, 4, section='Non-collapsibility: omitting an independent covariate')
sh('marginal untreated risk', m0, 1, section='Non-collapsibility: omitting an independent covariate')
sh('1 - marginal treated', 1 - m1, 4, section='Non-collapsibility: omitting an independent covariate')
sh('marginal OR', or_m, 3, section='Non-collapsibility: omitting an independent covariate')


def limit_eq(b, tau=math.inf):
    """pi_1 P(event before tau in group 1) - int xbar(t; b) (density of events) dt; root = limit of beta-hat.
    Censoring: administrative at tau (none if tau = inf); groups of size 1/2 each."""
    def xbar(t):
        a1, a0 = 0.5 * S_marg(t, 1) * math.exp(b), 0.5 * S_marg(t, 0)
        return a1 / (a1 + a0)
    up = tau if math.isfinite(tau) else 60.0
    pts = [0.1, 0.5, 1, 2, 5, 10]
    lhs = 0.5 * (1 - S_marg(up, 1))
    rhs = integrate.quad(lambda t: xbar(t) * 0.5 * (f_marg(t, 0) + f_marg(t, 1)), 0, up,
                         points=[p for p in pts if p < up], limit=400, epsabs=1e-13, epsrel=1e-12)[0]
    return lhs - rhs


bstar = optimize.brentq(limit_eq, 0.0, 1.0, xtol=1e-12)
bstar1 = optimize.brentq(lambda b: limit_eq(b, 1.0), 0.0, 1.0, xtol=1e-12)
sh('beta star', bstar, 3, section='Non-collapsibility: omitting an independent covariate')
sh('HR star', math.exp(bstar), 3, section='Non-collapsibility: omitting an independent covariate')
sh('beta star tau1', bstar1, 3, section='Non-collapsibility: omitting an independent covariate')
sh('HR star tau1', math.exp(bstar1), 3, section='Non-collapsibility: omitting an independent covariate')
sh('beta true', beta_t, 3, section='Non-collapsibility: omitting an independent covariate')
# simulation: 30 seeds, n = 2,000, randomized x and independent z, no censoring
bm, bc2, zt = [], [], []
for s in range(30):
    rng = np.random.default_rng(71_000_001 + s)
    nn = 2000
    xs = rng.integers(0, 2, nn).astype(float)
    zs2 = rng.integers(0, 2, nn).astype(float)
    rate = lam * np.exp(beta_t * xs + gam * zs2)
    tt = rng.exponential(1 / rate)
    ee = np.ones(nn, dtype=int)
    bm.append(cc.cox_fit(tt, ee, xs, ties='breslow')['beta'][0])
    fz = cc.cox_fit(tt, ee, np.column_stack([xs, zs2]), ties='breslow')
    bc2.append(fz['beta'][0])
    fm = cc.cox_fit(tt, ee, xs, ties='breslow')
    kt2, ks2 = cc.km(tt, ee)

    def g2(u, kt2=kt2, ks2=ks2):
        i = np.searchsorted(kt2, u)
        return 1 - (ks2[i - 1] if i > 0 else 1.0)
    zt.append(cc.ph_score_test(fm['beta'], tt, ee, xs, g2)[0])
for lab, v, p in (('sim marginal', bm, 3), ('sim conditional', bc2, 3), ('sim zph', zt, 1)):
    m, lo, hi = med_iqr(v)
    sh(lab + ' median', m, p, section='Non-collapsibility: omitting an independent covariate')
    sh(lab + ' q1', lo, p, section='Non-collapsibility: omitting an independent covariate')
    sh(lab + ' q3', hi, p, section='Non-collapsibility: omitting an independent covariate')
sh('sim zph reject share', F(sum(1 for v in zt if v > stats.chi2.ppf(0.95, 1)), 30), 2,
   section='Non-collapsibility: omitting an independent covariate')

# ------------------------------------------------------------------ 9. worked problems
print('9. worked problems')
# Problem: Breslow estimator on test data 1 at the Breslow estimate
r = (3 + math.sqrt(33)) / 2
sh('test1 r', r, 4, section='Worked problems')
H_1 = 1 / (3 * r + 3)
H_6 = H_1 + 2 / (r + 3)
H_9 = H_6 + 1
sh('test1 H0(1)', H_1, 4, section='Worked problems')
sh('test1 H0(6)', H_6, 4, section='Worked problems')
sh('test1 H0(9)', H_9, 4, section='Worked problems')
tb1, jb1 = cc.breslow_baseline([b_closed], t1, e1, x1)
assert np.allclose(np.cumsum(jb1), [H_1, H_6, H_9])
# Efron on test data 1, the cubic
re_ = math.exp(fe['beta'][0])
assert abs(-re_ ** 3 + 23 * re_ + 30) < 1e-8
sh('test1 efron r', re_, 4, section='Worked problems')
# exact: loglik 2(beta - ln(3r+3)) -> -2 ln 3
sh('exact sup', -2 * math.log(3), 4, section='Worked problems')
# breslow test: U(0)=1, I(0)=5/8, score 8/5
sh('test1 breslow score test', F(8, 5), 1, section='Worked problems')
sh('test1 efron U0', F(13, 12), 4, section='Worked problems')
# hypergeometric at time 6: n=4, d=2, n1 = 1: E = 1/2, V = 2*(1/4)(3/4)(2/3) = 1/4
# exact score at 0: time 1: 1 - 3/6 = 1/2 (V = 1/4); time 6: 1 - 2*1/4 = 1/2 (V = 1/4); time 9: 0
assert abs(fx['U0'][0] - 1) < 1e-12 and abs(fx['I0'][0, 0] - 0.5) < 1e-12
sh('test1 exact score test', F(2), 1, section='Worked problems')
# Problem: the marginal hazards at t = 0.5 by hand
h0_05 = f_marg(0.5, 0) / S_marg(0.5, 0)
h1_05 = f_marg(0.5, 1) / S_marg(0.5, 1)
sh('h0(0.5)', h0_05, 3, section='Worked problems')
sh('h1(0.5)', h1_05, 3, section='Worked problems')
sh('hr(0.5)', h1_05 / h0_05, 3, section='Worked problems')
# a hazard ratio is not a risk ratio: 10-year risk of death, current vs never smoker (men aged 60, no diabetes)
risk_never, risk_cur = 1 - S120['never, no diabetes'], 1 - S120['current, no diabetes']
sh('risk never', risk_never, 3, near='risk ratio')
sh('risk current', risk_cur, 3, near='risk ratio')
sh('risk ratio', risk_cur / risk_never, 2, near='risk ratio')
# Schoenfeld residuals sum to the score, zero at the estimate
assert np.allclose(rs_.sum(axis=0), 0, atol=1e-7)

# claims in the text checked here
tab_d, tab_n = tab['d'].astype(float), tab['n'].astype(float)
assert float(np.max(tab_d / tab_n)) < 0.01                 # monthly death probabilities well under 1%
assert float(np.max(1 - (tab_n - tab_d) / (tab_n - 1))) < 0.005   # factor within half a percent of 1
ratios = [abs(math.exp(fa['beta'][j]) / math.exp(fT['beta'][j + 1]) - 1) for j in range(4)]
assert max(ratios) < 0.02                                   # the two clocks: hazard ratios within 2%
sh('2/(r+3)', 2 / (r + 3), 4, section='Worked problems')
sh('log combo', bc, 3, section='Worked problems')

json_path = os.path.join(HERE, 'data', 'cox-proportional-hazards-model.json')
with open(json_path, 'w') as fh:
    json.dump(OUT, fh)
page.done()
