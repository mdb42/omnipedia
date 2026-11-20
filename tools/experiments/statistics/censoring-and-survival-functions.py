"""Numbers for the library article `censoring-and-survival-functions` (Censoring, Survival Functions and Hazards),
statistics collection, unit Survival Analysis.

Needs NumPy and pandas (system Python 3.13); a few seconds once the data are cached. Data from survdata.py (NCHS public-use Linked
Mortality Files, 2019 release, joined to NHANES 2017-2018 and 1999-2000 adults; downloaded once, hash-checked).
Run from the repository root:

    python tools/experiments/statistics/censoring-and-survival-functions.py [--draft]

Sections:
1. The running example: NHANES 2017-2018 adults followed to December 31, 2019: deaths, the spread of censoring
   times, naive proportions, the product-limit estimate, the exponential maximum likelihood rate.
2. The 1999-2000 cohort, complete to month 225: its survival at 5, 10 and 15 years.
3. Artificial censoring of the 1999-2000 cohort (30 seeds, 20261120 + s): independent censoring, then censoring
   that depends on age; naive analyses, product-limit, complete-follow-up, exponential fit, age-stratified
   product-limit; the assumption-free bounds.
4. Tsiatis's example (Gumbel's bivariate exponential): the net survival and the answer under independence.
5. Worked problems.
"""
import math
import os
import sys
from fractions import Fraction as F

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402
import survdata as sv  # noqa: E402

page = Page('censoring-and-survival-functions', allow_missing=('--draft' in sys.argv))
show, text = page.show, page.text
fs = math.fsum


def median_iqr(v):
    v = np.sort(np.asarray(v, float))
    return float(np.median(v)), float(np.quantile(v, 0.25)), float(np.quantile(v, 0.75))


def km(y, delta, t):
    """Product-limit estimate of S(t): product over event times s <= t of (1 - d/n), n = #{Y >= s}
    (an observation censored at s counts as at risk at s)."""
    y = np.asarray(y); delta = np.asarray(delta)
    s = 1.0
    for u in np.unique(y[(delta == 1) & (y <= t)]):
        n = int(np.sum(y >= u))
        d = int(np.sum((y == u) & (delta == 1)))
        s *= 1 - d / n
    return s


# ------------------------------------------------------------------ 1. NHANES 2017-2018
print('=== 1. NHANES 2017-2018 ===')
A = sv.nhanes_2017_survival()
y, dl = A.months.to_numpy(), A.death.to_numpy()
n, d = len(A), int(dl.sum())
text('n', f'{n:,}', near='adults')
text('deaths', f'{d}', near='died')
cens = y[dl == 0]
show('min censoring', int(cens.min()), 0, near='months')
show('max censoring', int(cens.max()), 0, near='months')
show('median censoring', float(np.median(cens)), 0, near='median')
show('naive death proportion', d / n, 4, near='116')
show('mean months among deaths', float(np.mean(y[dl == 1])), 1, near='deaths')
for t in (12, 24, 36):
    s_km = km(y, dl, t)
    at_risk = int(np.sum(y >= t))
    print(f'  t={t}: KM {s_km:.4f} at risk {at_risk} P(Y>t) {np.mean(y > t):.4f}')
show('KM 24', km(y, dl, 24), 4, near='24 months')
show('P(Y>24)', float(np.mean(y > 24)), 4, near='24 months')
show('at risk at 24', int(np.sum(y >= 24)), 0, near='24 months')
show('deaths by 24', int(np.sum((y <= 24) & (dl == 1))), 0, near='24 months')
show('naive 1 - d24/n', 1 - np.sum((y <= 24) & (dl == 1)) / n, 4, near='24 months')
# bounds at 24 months: P(Y > t) <= S(t) <= P(Y > t) + P(Y <= t, delta = 0)
# sharp lower bound (Theorem 7): P(Y > t) + P(Y = t, delta = 0); width P(Y < t, delta = 0)
at24 = int(np.sum((y == 24) & (dl == 0)))
assert int(np.sum((y == 24) & (dl == 1))) == 0
show('censored at exactly 24', at24, 0, near='exactly 24 months')
lo24 = float(np.mean(y > 24)) + at24 / n; hi24 = 1 - float(np.mean((y <= 24) & (dl == 1)))
show('bound lo 24', lo24, 4, near='the bounds are therefore')
show('bound hi 24', hi24, 4, near='the bounds are therefore')
show('width 24', float(np.mean((y < 24) & (dl == 0))), 4, near='a width of')
show('censored before 24', int(np.sum((y < 24) & (dl == 0))), 0, near='a width of')
show('difference of rounded bounds', F(9805 - 5037, 10000), 4, near='rounded bounds differ')
assert (round(hi24, 4), round(lo24, 4)) == (0.9805, 0.5037)
assert abs(hi24 - lo24 - float(np.mean((y < 24) & (dl == 0)))) < 1e-12
# exponential MLE: rate = d / sum y (per person-month); per 1,000 person-years
py = fs(y) / 12
show('person-years', py, 0, near='person-years')
lam = d / fs(y)
show('rate per 1000 py', lam * 12 * 1000, 2, near='person-years')
show('SE per 1000 py', lam / math.sqrt(d) * 12 * 1000, 2, near='person-years')
show('exp S(24)', math.exp(-lam * 24), 4, near='Under this model')
# by age group: the hazard is not constant across people
old = A.age >= 65
for g, msk in (('18-64', ~old), ('65+', old)):
    yy, dd = A.months[msk].to_numpy(), A.death[msk].to_numpy()
    print(f'  {g}: n {msk.sum()} deaths {dd.sum()} rate/1000py {dd.sum() / yy.sum() * 12000:.2f}')
show('deaths 65+', int(A.death[old].sum()), 0, near='65 and over')
show('n 65+', int(old.sum()), 0, near='65 and over')
show('rate 65+', A.death[old].sum() / A.months[old].sum() * 12000, 1, near='65 and over')
show('rate <65', A.death[~old].sum() / A.months[~old].sum() * 12000, 1, near='65 and over')

# ------------------------------------------------------------------ 2. 1999-2000
print('=== 2. NHANES 1999-2000 ===')
B = sv.nhanes_1999_survival()
yB, dB = B.months.to_numpy(), B.death.to_numpy()
text('n99', f'{len(B):,}', near='1999')
text('deaths99', f'{int(dB.sum()):,}', near='died during follow-up')
show('min censoring 99', int(yB[dB == 0].min()), 0, near='1999')
TRUTH = {}
for t in (60, 120, 180):
    TRUTH[t] = float(np.mean(yB > t))
    assert abs(km(yB, dB, t) - TRUTH[t]) < 1e-12    # no censoring before month 226
    show(f'S99({t})', TRUTH[t], 4, near='no censoring')

# ------------------------------------------------------------------ 3. artificial censoring
print('=== 3. artificial censoring ===')
T0 = 120
ageB = B.age.to_numpy()
oldB = ageB >= 60
show('share 60+', float(np.mean(oldB)), 3, near='60 or over')
show('S120 under 60', float(np.mean(yB[~oldB] > T0)), 3, near='60 or over')
show('S120 60+', float(np.mean(yB[oldB] > T0)), 3, near='60 or over')


def estimators(yc, dc, cpot, t):
    out = {}
    out['km'] = km(yc, dc, t)
    # naive 1: drop people censored before t, proportion of the rest alive at t
    keep = ~((yc <= t) & (dc == 0))
    out['drop'] = float(np.mean(yc[keep] > t))
    # naive 2: treat censoring as death
    out['asevent'] = float(np.mean(yc > t))
    # complete follow-up: only people whose censoring time is beyond t
    full = cpot > t
    out['complete'] = float(np.mean(yc[full] > t))
    # exponential fit
    out['exp'] = math.exp(-dc.sum() / fs(yc) * t)
    for u in (60, 180):
        out[f'exp{u}'] = math.exp(-dc.sum() / fs(yc) * u)
        out[f'km{u}'] = km(yc, dc, u)
    # bounds
    out['lo'] = float(np.mean(yc > t)) + float(np.mean((yc == t) & (dc == 0)))     # sharp lower bound
    out['hi'] = 1 - float(np.mean((yc <= t) & (dc == 1)))
    out['cens_frac'] = float(np.mean(dc == 0))
    return out


res = {'indep': [], 'dep': []}
strat = []
for s in range(30):
    rng = np.random.default_rng(20_261_120 + s)
    # independent: C uniform on 0..240 months
    c = rng.integers(0, 241, size=len(B))
    yc = np.minimum(yB, c); dc = (dB == 1) & (yB <= c)
    res['indep'].append(estimators(yc, dc.astype(int), c, T0))
    # dependent: people aged 60 and over followed for at most 120 months
    c2 = np.where(oldB, rng.integers(0, 121, size=len(B)), rng.integers(0, 241, size=len(B)))
    yc = np.minimum(yB, c2); dc = ((dB == 1) & (yB <= c2)).astype(int)
    r = estimators(yc, dc, c2, T0)
    w = float(np.mean(oldB))
    r['strat'] = (1 - w) * km(yc[~oldB], dc[~oldB], T0) + w * km(yc[oldB], dc[oldB], T0)
    res['dep'].append(r)
truth = TRUTH[T0]
for scen in ('indep', 'dep'):
    keys = ['km', 'drop', 'asevent', 'complete', 'exp', 'lo', 'hi'] + (['strat'] if scen == 'dep' else ['exp60', 'exp180', 'km60', 'km180'])
    for k in keys:
        v = [r[k] for r in res[scen]]
        med, lo, hi = median_iqr(v)
        print(f'  {scen} {k}: median {med:.4f} IQR {lo:.4f}-{hi:.4f}')
        sec = 'What naive analyses do'
        show(f'{scen} {k} median', med, 3, section=sec)
        if k in ('km', 'strat', 'complete'):
            show(f'{scen} {k} q1', lo, 3, section=sec)
            show(f'{scen} {k} q3', hi, 3, section=sec)
show('truth S120', truth, 3, section='What naive analyses do')

# ------------------------------------------------------------------ 4. Tsiatis's example
print('=== 4. Tsiatis ===')
lam1, mu1, th = 0.1, 0.2, 0.02
assert th <= lam1 * mu1 + 1e-15
for t in (5, 10, 20):
    true = math.exp(-lam1 * t)
    indep = math.exp(-(lam1 * t + th * t * t / 2))
    print(f'  t={t}: net {true:.4f}, under independence {indep:.4f}')
show('net S(10)', math.exp(-1), 3, near='t = 10')
show('indep S(10)', math.exp(-(1 + th * 100 / 2)), 3, near='t = 10')
show('net S(20)', math.exp(-2), 3, near='t = 20')
show('indep S(20)', math.exp(-(2 + th * 400 / 2)), 3, near='t = 20')
show('median net', math.log(2) / lam1, 2, near='median')
# median under independence: lam t + th t^2/2 = ln 2
med_ind = (-lam1 + math.sqrt(lam1 ** 2 + 2 * th * math.log(2))) / th
show('median indep', med_ind, 2, near='median')

# ------------------------------------------------------------------ 5. worked problems
print('=== 5. worked problems ===')
# Problem: discrete hazards 1/10, 1/9, 1/8 -> S = 9/10 * 8/9 * 7/8 = 7/10
S = F(1)
for hj in (F(1, 10), F(1, 9), F(1, 8)):
    S *= 1 - hj
assert S == F(7, 10)
# Problem: linear hazard h(t) = a + b t with a = 0.1, b = 0.02: S, median, mean
a_, b_ = 0.1, 0.02
med_lin = (-a_ + math.sqrt(a_ ** 2 + 2 * b_ * math.log(2))) / b_
show('linear hazard median', med_lin, 2, section='Worked problems')
# mean = int_0^inf exp(-a t - b t^2/2) dt = sqrt(pi/(2b)) e^{a^2/(2b)} erfc(a/sqrt(2b))
mean_lin = math.sqrt(math.pi / (2 * b_)) * math.exp(a_ ** 2 / (2 * b_)) * math.erfc(a_ / math.sqrt(2 * b_))
# check by numerical integration
tt = np.linspace(0, 200, 2_000_001)
num = np.trapezoid(np.exp(-a_ * tt - b_ * tt ** 2 / 2), tt)
assert abs(num - mean_lin) < 1e-6
show('linear hazard mean', mean_lin, 2, section='Worked problems')
# Problem: five observations, exponential MLE
obs = [(2, 1), (5, 0), (7, 1), (8, 0), (12, 1)]
dd = sum(e for _, e in obs); yy = sum(t for t, _ in obs)
lam_hat = F(dd, yy)
show('toy lambda', lam_hat, 4, section='Worked problems')
show('toy loglik', dd * math.log(dd / yy) - dd, 3, section='Worked problems')
# naive: drop censored -> 3/22? mean of event times 7 -> rate 1/7
show('toy naive drop rate', F(3, 21), 4, section='Worked problems')
show('toy naive as-event rate', F(5, 34), 4, section='Worked problems')
# Problem: T ~ Exp(lam), C ~ Exp(mu): P(delta = 1) = lam/(lam+mu)
lt, mc = F(1, 10), F(1, 40)
show('P(delta=1)', lt / (lt + mc), 2, section='Worked problems')
show('S(10) true', math.exp(-1), 3, section='Worked problems')
show('S(10) naive', math.exp(-float((lt + mc) * 10)), 3, section='Worked problems')

# discrete hazards against exp(-sum h)
sum_h = F(1, 10) + F(1, 9) + F(1, 8)
show('sum h', sum_h, 3, section='Worked problems')
show('exp(-sum h)', math.exp(-float(sum_h)), 3, section='Worked problems')

# ------------------------------------------------------------------ figure data
import json
curve = {'t': list(range(0, 38)), 'km': [km(y, dl, t) for t in range(0, 38)],
         'lo': [float(np.mean(y > t)) + float(np.mean((y == t) & (dl == 0))) for t in range(0, 38)],
         'asevent': [float(np.mean(y > t)) for t in range(0, 38)],
         'hi': [float(np.mean(y > t)) + float(np.mean((y <= t) & (dl == 0))) for t in range(0, 38)]}
tt = np.linspace(0, 30, 301)
curve['ts_t'] = list(tt)
curve['ts_net'] = list(np.exp(-lam1 * tt))
curve['ts_ind'] = list(np.exp(-(lam1 * tt + th * tt ** 2 / 2)))
json.dump(curve, open(os.path.join(HERE, 'data', 'censoring-and-survival-functions.json'), 'w'), indent=0)
show('KM 36', km(y, dl, 36), 4, near='36 months')
show('at risk 36', int(np.sum(y >= 36)), 0, near='36 months')

# ------------------------------------------------------------------ further statements on the page
print('=== further checks ===')
show('alive at end', n - d, 0, near='still alive at the end')
for t in (60, 180):
    show(f'S99({t}) 3dp', TRUTH[t], 3, section='What naive analyses do')
# dependent censoring: product-limit too high by about 0.04 in every seed
excess = [r['km'] - truth for r in res['dep']]
assert all(e > 0 for e in excess)
show('min excess', min(excess), 3, near='in every seed, by')
show('max excess', max(excess), 3, near='in every seed, by')
# share censored before 120 months (upper minus lower bound)
for scen in ('indep', 'dep'):
    med, _, _ = median_iqr([r['hi'] - r['lo'] for r in res[scen]])
    show(f'{scen} censored before 120', med, 3, near='censored before 120 months')
NCHS = sv.nchs_life_table_2019()
show('NCHS e0', NCHS['e'][0], 2, near='at birth')
show('NCHS e65', NCHS['e'][65], 2, near='at 65')
show('65 + e65', 65 + NCHS['e'][65], 1, near='at 65')
m_n = NCHS['d'] / NCHS['L']
show('NCHS m84/m75', m_n[84] / m_n[75], 2, near='2.59 times')

page.done()
