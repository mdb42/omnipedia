"""Numbers for the library article `kaplan-meier-estimator` (The Kaplan-Meier Estimator), statistics
collection, unit Survival Analysis.

Needs the system Python (NumPy, SciPy, pandas for the NHANES loaders). About 12 seconds (Python 3.13).
Run from the repository root:

    python tools/experiments/statistics/kaplan-meier-estimator.py [--draft]

Data
- Freireich et al. (1963), remission times in weeks of 21 children given 6-mercaptopurine (6-MP) and 21 given
  placebo. Values as distributed in two independent places that agree: the KMsurv R package (drug6mp,
  after Klein and Moeschberger), the lifelines Python package (gehan.dat) and the MASS R package (gehan; weeks;
  Cox and Oakes 1984 after Gehan 1965, checked by the citation audit). Time unit weeks as MASS and lifelines give it
  (KMsurv and the Klein-Moeschberger file say months); not checked against the paper.
- NHANES 2017-2018 adults with NCHS linked mortality follow-up (survdata.nhanes_2017_survival(): 5,219
  adults, 116 deaths, follow-up from the examination to 31 December 2019, in months).
- NHANES 1999-2000 adults with linked mortality follow-up, the unit's cohort (survcovars.nhanes_1999_cohort():
  4,114 adults aged 20-84 with diagnosed diabetes and smoking known, 1,240 deaths, up to 249 months).

Sections
1. The 6-MP group by hand: exact Kaplan-Meier (fractions), Greenwood, Nelson-Aalen, the three 95% intervals,
   the median and its Brookmeyer-Crowley interval; the placebo group (no censoring) against the empirical
   survival function and the binomial variance.
2. Checks of the theorems: the NPMLE property (the KM likelihood against random discrete distributions and
   against a direct numerical maximization over the hazards); KM <= exp(-NA) on all data used.
3. NHANES 2017-2018: why the naive share of survivors is wrong; KM at 12, 24, 36 months.
4. NHANES 1999-2000 by diagnosed diabetes: KM at 5, 10, 15, 20 years with the three intervals; medians and
   Brookmeyer-Crowley intervals; Nelson-Aalen; KM against the empirical survival function before the first
   censoring; the tail after the last death.
5. Simulation, coverage (30 seeds 81,000,000 + s, 2,000 data sets each): exponential lifetimes (rate 1),
   exponential censoring (rate 3/7: 30% censored), n = 20, 50, 200; pointwise 95% intervals (plain, log,
   log-log) at the times where S = 0.9, 0.5, 0.1; Greenwood's variance against the Monte Carlo variance;
   the Brookmeyer-Crowley interval for the median.
6. Simulation, informative censoring (30 seeds 82,000,000 + s, 2,000 data sets of n = 200 each): two latent
   risk types; censoring independent of T, or more likely for the frail, or for the robust; bias of KM at
   two times against the limit computed from the crude hazard.
7. Worked problems.
"""
import math
import os
import sys
from fractions import Fraction as Fr

import numpy as np
from scipy import integrate, optimize, stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402
from survtools import Z975, km, km_at, km_ci, median_bc, nelson_aalen, risk_table  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('kaplan-meier-estimator', allow_missing=DRAFT)
show, text = page.show, page.text

MP = [(6, 1), (6, 1), (6, 1), (6, 0), (7, 1), (9, 0), (10, 1), (10, 0), (11, 0), (13, 1), (16, 1), (17, 0),
      (19, 0), (20, 0), (22, 1), (23, 1), (25, 0), (32, 0), (32, 0), (34, 0), (35, 0)]
PLACEBO = [1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23]


def med_iqr(values):
    a = np.asarray(values, dtype=float)
    q = np.percentile(a, [25, 50, 75])
    return float(q[1]), float(q[0]), float(q[2])


def show3(label, values, places, near=None, section=None):
    m, lo, hi = med_iqr(values)
    show(label + ' median', m, places, near=near, section=section)
    show(label + ' q1', lo, places, near=near, section=section)
    show(label + ' q3', hi, places, near=near, section=section)
    return m, lo, hi


def exact_table(data):
    """Distinct event times with n_j, d_j and the exact KM, Greenwood sum and NA as Fractions."""
    times = sorted({t for t, e in data if e})
    rows, S, gw, H = [], Fr(1), Fr(0), Fr(0)
    for t in times:
        n = sum(1 for y, _ in data if y >= t)
        d = sum(1 for y, e in data if y == t and e)
        S *= Fr(n - d, n)
        if n > d:
            gw += Fr(d, n * (n - d))
        H += Fr(d, n)
        rows.append(dict(t=t, n=n, d=d, S=S, gw=gw, H=H))
    return rows


# ------------------------------------------------------------------ 1. 6-MP by hand
print('1. 6-MP')
rows = exact_table(MP)
sec = 'The estimator on a small trial'
for r in rows:
    show(f"n at {r['t']}", r['n'], 0, near=f"| {r['t']} |", section=sec)
    show(f"S at {r['t']}", r['S'], 3, section=sec)
    se = float(r['S']) * math.sqrt(r['gw'])
    show(f"Greenwood se at {r['t']}", se, 3, section=sec)
r6 = rows[0]
show('first factor', Fr(18, 21), 3, near='18/21')
# exact fractions shown on the page
assert rows[1]['S'] == Fr(96, 119)
text('S(7) fraction', '96/119', section='The estimator on a small trial')
text('S(23) fraction', str(rows[-1]['S']), section='The estimator on a small trial')
print('  S(23) =', rows[-1]['S'])
# Greenwood by hand at 6 and 7
assert rows[0]['gw'] == Fr(3, 21 * 18) and rows[1]['gw'] == Fr(3, 378) + Fr(1, 17 * 16)
# intervals at t = 13 and t = 23
for r in (rows[3], rows[-1]):
    S, gw = float(r['S']), float(r['gw'])
    for kind in ('plain', 'log', 'loglog'):
        lo, hi = km_ci(np.array([S]), np.array([gw]), kind)
        show(f"{kind} lo at {r['t']}", lo[0], 3, section='Three confidence intervals')
        show(f"{kind} hi at {r['t']}", hi[0], 3, section='Three confidence intervals')
# plain upper end above 1 before clipping at the first time? report raw plain interval at 6
S6, g6 = float(rows[0]['S']), float(rows[0]['gw'])
show('plain raw hi at 6', S6 + Z975 * S6 * math.sqrt(g6), 3, section='Three confidence intervals')
# Nelson-Aalen at 23 and exp(-NA)
H23 = rows[-1]['H']
show('NA at 23', H23, 4, section='The Nelson–Aalen estimator')
show('exp(-NA) at 23', math.exp(-float(H23)), 4, section='The Nelson–Aalen estimator')
show('KM at 23 (4dp)', rows[-1]['S'], 4, section='The Nelson–Aalen estimator')
# NA variances at 23
va = sum((Fr(r['d'], r['n'] ** 2) for r in rows), Fr(0))
vb = sum((Fr(r['d'] * (r['n'] - r['d']), r['n'] ** 3) for r in rows), Fr(0))
show('NA var aalen 23', va, 5, section='The Nelson–Aalen estimator')
show('NA var binom 23', vb, 5, section='The Nelson–Aalen estimator')
show('NA se aalen 23', math.sqrt(va), 3, section='The Nelson–Aalen estimator')
# median and Brookmeyer-Crowley interval
y = np.array([t for t, _ in MP], float)
dl = np.array([e for _, e in MP])
tab = risk_table(y, dl)
S, gw = km(tab)
med, lo, hi = median_bc(tab, S, gw)
assert med == 23 and lo == 13 and hi is None
show('6-MP median', 23, 0, near='median', section='The median and its interval')
show('6-MP BC lower', 13, 0, near='13 weeks', section='The median and its interval')
# test statistics at 13 and 16 against 1.96
for r in rows:
    zstat = (float(r['S']) - 0.5) / (float(r['S']) * math.sqrt(r['gw']))
    print(f"  BC z at {r['t']}: {zstat:.3f}")
for r, shown in zip(rows, ('4.68', '3.53', None, None, '1.12', '0.30', '0.39')):
    zz = (float(r['S']) - 0.5) / (float(r['S']) * math.sqrt(r['gw']))
    if shown:
        show(f"BC z list {r['t']}", zz, 2, section='The median and its interval')
z10 = (float(rows[2]['S']) - 0.5) / (float(rows[2]['S']) * math.sqrt(rows[2]['gw']))
show('BC z at 10', z10, 2, section='The median and its interval')
z13 = (float(rows[3]['S']) - 0.5) / (float(rows[3]['S']) * math.sqrt(rows[3]['gw']))
show('BC z at 13', z13, 2, section='The median and its interval')
# placebo: no censoring
yp = np.array(PLACEBO, float)
tabp = risk_table(yp, np.ones(21, int))
Sp, gwp = km(tabp)
for t, s in zip(tabp['t'], Sp):
    assert abs(s - np.mean(yp > t)) < 1e-12
rp = exact_table([(t, 1) for t in PLACEBO])
for r in rp:
    emp = Fr(sum(1 for t in PLACEBO if t > r['t']), 21)
    assert r['S'] == emp
    if r['S'] > 0:
        assert r['S'] ** 2 * r['gw'] == r['S'] * (1 - r['S']) / 21
medp, lop, hip = median_bc(tabp, Sp, gwp)
show('placebo median', medp, 0, near='placebo', section='The median and its interval')
show('placebo BC lo', lop, 0, section='The median and its interval')
show('placebo BC hi', hip, 0, section='The median and its interval')
r8 = [r for r in rp if r['t'] == 8][0]
show('placebo S(8)', r8['S'], 3, section='No censoring: the empirical survival function')
text('placebo S(8) frac', '8/21', section='No censoring: the empirical survival function')
assert r8['S'] == Fr(8, 21)

# ------------------------------------------------------------------ 2. theorem checks
print('2. checks')


def loglik_discrete(probs_at, tail_after, data):
    """log L for a discrete distribution: probs_at = dict time -> P(T = time); censored y contributes
    P(T > y) = sum of masses at times > y plus tail_after (mass placed beyond every observation)."""
    ll = 0.0
    for t, e in data:
        if e:
            p = probs_at.get(t, 0.0)
            if p <= 0:
                return -np.inf
            ll += math.log(p)
        else:
            s = math.fsum(v for k, v in probs_at.items() if k > t) + tail_after
            if s <= 0:
                return -np.inf
            ll += math.log(s)
    return ll


km_mass = {}
prev = 1.0
for r in rows:
    km_mass[r['t']] = prev - float(r['S'])
    prev = float(r['S'])
ll_km = loglik_discrete(km_mass, prev, MP)
# the closed form: sum d ln(d/n) + (n - d) ln(1 - d/n)
ll_closed = math.fsum(r['d'] * math.log(r['d'] / r['n']) + (r['n'] - r['d']) * math.log(1 - r['d'] / r['n'])
                      for r in rows)
assert abs(ll_km - ll_closed) < 1e-9
show('KM loglik 6-MP', ll_km, 3, section='The estimator as a maximum likelihood estimate')
rng = np.random.default_rng(80_000_000)
support = sorted({t for t, _ in MP}) + [40]
best = -np.inf
for _ in range(20000):
    w = rng.dirichlet(np.ones(len(support)))
    ll = loglik_discrete(dict(zip(support[:-1], w[:-1])), w[-1], MP)
    best = max(best, ll)
    assert ll <= ll_km + 1e-9
print(f'  best random discrete loglik {best:.3f} <= KM {ll_km:.3f}')


def negll_h(h):
    return -math.fsum(r['d'] * math.log(hj) + (r['n'] - r['d']) * math.log(1 - hj) for r, hj in zip(rows, h))


opt = optimize.minimize(negll_h, x0=np.full(len(rows), 0.3), bounds=[(1e-9, 1 - 1e-9)] * len(rows),
                        method='L-BFGS-B', options=dict(ftol=1e-15, gtol=1e-12))
assert np.max(np.abs(opt.x - np.array([r['d'] / r['n'] for r in rows]))) < 1e-5
# KM <= exp(-NA)
for r in rows + rp:
    assert float(r['S']) <= math.exp(-float(r['H'])) + 1e-15

# ------------------------------------------------------------------ 3. NHANES 2017-2018
print('3. NHANES 2017-2018')
import survdata as sv  # noqa: E402
import survcovars as sc  # noqa: E402

d17 = sv.nhanes_2017_survival()
n17, dead17 = len(d17), int(d17.death.sum())
sec17 = 'Why the obvious estimate is wrong'
show('n 2017', n17, 0, section=sec17)
show('deaths 2017', dead17, 0, section=sec17)
cens17 = d17[d17.death == 0].months
show('min censoring 2017', int(cens17.min()), 0, near='months', section=sec17)
show('max follow-up 2017', int(d17.months.max()), 0, near='months', section=sec17)
naive = Fr(n17 - dead17, n17)
show('naive share alive', naive, 4, section=sec17)
show('naive share dead', 1 - naive, 4, section=sec17)
tab17 = risk_table(d17.months.to_numpy(), d17.death.to_numpy())
S17, gw17 = km(tab17)
s36 = km_at(tab17, S17, gw17, [12, 24, 36])
for t, s in zip([12, 24, 36], s36[0]):
    show(f'KM 2017 at {t}', s, 4, section=sec17)
show('KM 2017 death prob at 36', 1 - s36[0][2], 4, section=sec17)
n_at36 = int((d17.months >= 36).sum())
show('at risk at 36', n_at36, 0, near='36', section=sec17)
deaths_by = {t: int(((d17.months <= t) & (d17.death == 1)).sum()) for t in (12, 24, 36)}
at_risk = {t: int((d17.months >= t).sum()) for t in (12, 24, 36)}
for t in (12, 24, 36):
    print(f'  2017: deaths by {t}: {deaths_by[t]}, followed at least {t}: {at_risk[t]}')
show('followed 24', at_risk[24], 0, section=sec17)
# Theorem 7 bounds of censoring-and-survival-functions at 24 months (no assumption on censoring)
yy17, dd17 = d17.months.to_numpy(), d17.death.to_numpy()
lower24 = Fr(int((yy17 > 24).sum()) + int(((yy17 == 24) & (dd17 == 0)).sum()), n17)
upper24 = 1 - Fr(int(((yy17 <= 24) & (dd17 == 1)).sum()), n17)
show('bound lower 24', lower24, 4, section=sec17)
show('bound upper 24', upper24, 4, section=sec17)
show('deaths after 24', dead17 - deaths_by[24], 0, section=sec17)

# ------------------------------------------------------------------ 4. NHANES 1999-2000 by diabetes
print('4. NHANES 1999-2000')
d99 = sc.nhanes_1999_risk()
dd = sc.nhanes_1999_cohort()
S99 = 'Twenty years of NHANES follow-up'
show('n 1999 all', len(d99), 0, section=S99)
show('n cohort', len(dd), 0, section=S99)
show('deaths cohort', int(dd.death.sum()), 0, section=S99)
show('age 85 top-coded', int((d99.age == 85).sum()), 0, section=S99)
young = (d99.age < 20).to_numpy()
old85 = (d99.age >= 85).to_numpy()
mid = ~young & ~old85
nodiab = mid & d99.diabetes.isna().to_numpy()
nosmoke = mid & d99.smoke.isna().to_numpy()
show('aged 18-19', int(young.sum()), 0, section=S99)
show('aged 20-84', int(mid.sum()), 0, section=S99)
show('diabetes not yes/no', int(nodiab.sum()), 0, section=S99)
show('smoking unknown', int(nosmoke.sum()), 0, section=S99)
show('both missing', int((nodiab & nosmoke).sum()), 0, near='both', section=S99)
assert int(mid.sum()) - int((nodiab | nosmoke).sum()) == len(dd)
assert (int(young.sum()), int(old85.sum()), int(nodiab.sum()), int(nosmoke.sum()), int((nodiab & nosmoke).sum())) == (517, 112, 52, 9, 2)
c99 = dd[dd.death == 0].months
first_cens = int(c99.min())
show('first censoring 1999', first_cens, 0, section=S99)
show('last follow-up 1999', int(dd.months.max()), 0, section=S99)
last_death = int(dd[dd.death == 1].months.max())
show('last death 1999', last_death, 0, section=S99)
sec99 = 'Twenty years of NHANES follow-up'
res99 = {}
for g, name in ((1, 'diabetes'), (0, 'no diabetes')):
    m = (dd.diabetes == g).to_numpy()
    y = dd.months.to_numpy()[m]
    e = dd.death.to_numpy()[m]
    tab = risk_table(y, e)
    S, gw = km(tab)
    H, va, vb = nelson_aalen(tab)
    res99[g] = (tab, S, gw, H, y, e)
    show(f'n {name}', int(m.sum()), 0, section=sec99)
    show(f'deaths {name}', int(e.sum()), 0, section=sec99)
    show(f'mean age {name}', float(dd.age[m].mean()), 1, section=sec99)
    for t in (60, 120, 180, 240):
        s, gg = km_at(tab, S, gw, [t])
        show(f'KM {name} at {t}', s[0], 3, section=sec99)
    # before the first censoring KM equals the empirical share
    for t in (60, 120, 180, 225):
        s, _ = km_at(tab, S, gw, [t])
        assert abs(s[0] - np.mean(y > t)) < 1e-12
    med, lo, hi = median_bc(tab, S, gw)
    medl, lol, hil = median_bc(tab, S, gw, kind='loglog')
    print(f'  {name}: median {med}, BC plain {lo}-{hi}, loglog {lol}-{hil}')
    if g == 1:
        assert int(((y <= 178) & (e == 1)).sum()) == 208 and int(m.sum()) == 416 and int(y[e == 0].min()) > 179
        assert int(((y <= 177) & (e == 1)).sum()) < 208 and int(((y <= 179) & (e == 1)).sum()) > 208
        text('208/416', '208/416', section=sec99)
        show('median diabetes', med, 0, near='median', section=sec99)
        show('BC lo diabetes', lo, 0, section=sec99)
        show('BC hi diabetes', hi, 0, section=sec99)
        show('BC loglog lo diabetes', lol, 0, section=sec99)
        show('BC loglog hi diabetes', hil, 0, section=sec99)
    # 20-year intervals, three kinds
    s, gg = km_at(tab, S, gw, [240])
    for kind in ('plain', 'log', 'loglog'):
        lo_, hi_ = km_ci(s, gg, kind)
        show(f'{kind} lo 240 {name}', lo_[0], 3, section=sec99)
        show(f'{kind} hi 240 {name}', hi_[0], 3, section=sec99)
    if g == 1:
        s240 = km_at(tab, S, gw, [240])[0][0]
        deaths240 = int(((y <= 240) & (e == 1)).sum())
        assert deaths240 == 272 and int(e.sum()) == 273
        lower_share = Fr(int(m.sum()) - deaths240, int(m.sum()))      # share not seen to die by 240 months
        assert s240 < lower_share          # not a share of survivors: censoring began at 226
        show('share not seen to die, diabetes', lower_share, 3, section=sec99)
    # Nelson-Aalen vs KM at 240
    idx = np.searchsorted(tab['t'], 240, side='right') - 1
    show(f'NA 240 {name}', H[idx], 4, section=sec99)
    show(f'exp(-NA) 240 {name}', math.exp(-H[idx]), 4, section=sec99)
    show(f'KM 240 {name} 4dp', S[idx], 4, section=sec99)
    assert np.all(S <= np.exp(-H) + 1e-15)
    # the tail: S at the last death and after
    show(f'KM at end {name}', S[-1], 3, section='The tail of the curve')
    show(f'last death {name}', int(tab['t'][-1]), 0, section='The tail of the curve')
    show(f'at risk at last death {name}', int(tab['n'][-1]), 0, section='The tail of the curve')

# ------------------------------------------------------------------ 5. coverage simulation
print('5. coverage')
CRATE = 3 / 7          # censoring rate: P(censored) = c / (1 + c) = 0.3
TARGETS = (0.9, 0.5, 0.1)
NS = (20, 50, 200)
REPS = 2000
SEEDS = 30


def km_rows(y, e, t0):
    """Row-wise KM at time t0 and Greenwood's sum, for continuous data (no ties): y, e of shape (R, n)."""
    R, n = y.shape
    order = np.argsort(y, axis=1)
    ys = np.take_along_axis(y, order, axis=1)
    es = np.take_along_axis(e, order, axis=1)
    atrisk = n - np.arange(n)                         # n, n-1, ..., 1
    use = (es == 1) & (ys <= t0)
    fac = np.where(use, 1.0 - 1.0 / atrisk, 1.0)
    S = np.prod(fac, axis=1)
    with np.errstate(divide='ignore'):
        g = np.where(use, 1.0 / (atrisk * (atrisk - 1.0)), 0.0)
    gw = np.sum(g, axis=1)
    return S, gw, ys, es


def bc_rows(ys, es, z=Z975):
    """Row-wise Brookmeyer-Crowley interval for the median (plain Greenwood), as in survtools.median_bc."""
    R, n = ys.shape
    atrisk = n - np.arange(n)
    fac = np.where(es == 1, 1.0 - 1.0 / atrisk, 1.0)
    S = np.cumprod(fac, axis=1)
    with np.errstate(divide='ignore'):
        g = np.cumsum(np.where(es == 1, 1.0 / (atrisk * (atrisk - 1.0)), 0.0), axis=1)
    ok = (es == 1) & ((S - 0.5) ** 2 <= z ** 2 * S ** 2 * g)
    lower = np.full(R, np.inf)
    upper = np.full(R, np.inf)
    for r in range(R):
        idx = np.nonzero(ok[r])[0]
        if len(idx) == 0:
            continue
        lower[r] = ys[r, idx[0]]
        later = np.nonzero(es[r, idx[-1] + 1:] == 1)[0]
        upper[r] = ys[r, idx[-1] + 1 + later[0]] if len(later) else np.inf
    return lower, upper


cov = {}       # (n, target, kind) -> list over seeds
below = {}     # (n, target, kind) -> share of data sets whose interval lies wholly below the target
above = {}
gwratio_all = {}
gwratio = {}
bc_cov = {}
undefined = {}
for s in range(SEEDS):
    rng = np.random.default_rng(81_000_000 + s)
    for n in NS:
        T = rng.exponential(1.0, size=(REPS, n))
        Cn = rng.exponential(1 / CRATE, size=(REPS, n))
        y = np.minimum(T, Cn)
        e = (T <= Cn).astype(int)
        for target in TARGETS:
            t0 = -math.log(target)
            S, gw, ys, es = km_rows(y, e, t0)
            for kind in ('plain', 'log', 'loglog'):
                lo, hi = km_ci(S, gw, kind)
                hit = (lo <= target) & (target <= hi)
                hit = np.where(np.isnan(lo) | np.isnan(hi), False, hit)
                cov.setdefault((n, target, kind), []).append(float(np.mean(hit)))
                below.setdefault((n, target, kind), []).append(float(np.mean(hi < target)))
                above.setdefault((n, target, kind), []).append(float(np.mean(lo > target)))
                if kind == 'loglog' and (n, target) == (50, 0.9):
                    # the log-log interval's misses above are exactly the data sets with S-hat = 1 (no event yet),
                    # where the formula is 0/0 and km_ci returns the degenerate interval [1, 1]
                    assert np.array_equal(lo > target, S >= 1.0)
            und = np.mean((S <= 0) | (S >= 1) | ~np.isfinite(gw))
            undefined.setdefault((n, target), []).append(float(und))
            okv = np.isfinite(gw) & (S > 0)
            # the same data sets on both sides: those with a finite Greenwood sum and S-hat > 0
            gwratio.setdefault((n, target), []).append(float(np.mean((S ** 2 * gw)[okv]) / np.var(S[okv])))
            gwratio_all.setdefault((n, target), []).append(float(np.mean((S ** 2 * gw)[okv]) / np.var(S)))
        lo, hi = bc_rows(*km_rows(y, e, 0.0)[2:])
        m = math.log(2)
        bc_cov.setdefault(n, []).append(float(np.mean((lo <= m) & (m < hi))))
secc = 'Which interval to use'
for n in NS:
    for target in TARGETS:
        for kind in ('plain', 'log', 'loglog'):
            v = cov[(n, target, kind)]
            m_, q1, q3 = med_iqr(v)
            print(f'  n={n} S={target} {kind}: {m_:.3f} ({q1:.3f}-{q3:.3f})')
            show3(f'cov n{n} S{target} {kind}', v, 3, section=secc)
        m_, q1, q3 = med_iqr(gwratio[(n, target)])
        print(f'  n={n} S={target} Greenwood/MC var: {m_:.3f} ({q1:.3f}-{q3:.3f}); undefined {np.median(undefined[(n, target)]):.4f}')
for n in NS:
    m_, q1, q3 = med_iqr(bc_cov[n])
    print(f'  BC median n={n}: {m_:.3f} ({q1:.3f}-{q3:.3f})')
    show3(f'BC cov n{n}', bc_cov[n], 3, section='The median and its interval')
    assert bc_cov[n] == cov[(n, 0.5, 'plain')]          # identical in every run
for n in NS:
    for target in TARGETS:
        print(f'  n={n} S={target}: Greenwood/MC same sets {med_iqr(gwratio[(n, target)])}, '
              f'MC over all sets {med_iqr(gwratio_all[(n, target)])}')
show('gw ratio all n20 S0.1', med_iqr(gwratio_all[(20, 0.1)])[0], 2, section='Which interval to use')
show('gw ratio all n50 S0.1', med_iqr(gwratio_all[(50, 0.1)])[0], 2, section='Which interval to use')
for n, target in ((200, 0.9), (200, 0.5), (200, 0.1), (50, 0.1), (20, 0.1)):
    show3(f'gw ratio n{n} S{target}', gwratio[(n, target)], 2, section=secc)
show3('undefined n20 S0.1', undefined[(20, 0.1)], 3, section=secc)
show3('undefined n50 S0.1', undefined[(50, 0.1)], 3, section=secc)
show3('undefined n20 S0.9', undefined[(20, 0.9)], 3, section=secc)
for kind in ('plain', 'log', 'loglog'):
    b_, a_ = med_iqr(below[(50, 0.9, kind)])[0], med_iqr(above[(50, 0.9, kind)])[0]
    print(f'  n=50 S=0.9 {kind}: interval below target {b_:.4f}, above {a_:.4f}')
    show(f'below n50 S0.9 {kind}', b_, 3, section=secc)
    show(f'above n50 S0.9 {kind}', a_, 3, section=secc)
show('expected at risk n20 S0.1', 20 * 0.1 * math.exp(-CRATE * math.log(10)), 2, section=secc)
for n in NS:
    print(f'  BC vs plain at S = 0.5, n = {n}: max per-seed difference '
          f'{max(abs(a - b) for a, b in zip(bc_cov[n], cov[(n, 0.5, "plain")])):.5f}')

# ------------------------------------------------------------------ 6. informative censoring
print('6. informative censoring')
A = np.array([0.5, 2.0])          # hazards of the robust and the frail type, equal shares
PI = np.array([0.5, 0.5])
SCEN = {'independent': np.array([0.5, 0.5]), 'frail leave': np.array([0.1, 0.9]),
        'robust leave': np.array([0.9, 0.1])}
# censoring rates chosen per scenario; the 'independent' one does not depend on the type


def true_S(t):
    return float(np.sum(PI * np.exp(-A * t)))


def km_limit(t, c):
    """exp(-integral of the crude hazard) for type hazards A and type censoring rates c (continuous)."""
    def crude(u):
        w = PI * np.exp(-(A + c) * u)
        return float(np.sum(w * A) / np.sum(w))
    val, _ = integrate.quad(crude, 0, t, epsabs=1e-13, epsrel=1e-13)
    return math.exp(-val)


T_EVAL = (0.5, 1.5)
N_IC = 200
bias = {}
cens_share = {}
for s in range(SEEDS):
    rng = np.random.default_rng(82_000_000 + s)
    for name, c in SCEN.items():
        typ = rng.random((REPS, N_IC)) < PI[1]
        rate_t = np.where(typ, A[1], A[0])
        rate_c = np.where(typ, c[1], c[0])
        T = rng.exponential(1 / rate_t)
        Cn = rng.exponential(1 / rate_c)
        y = np.minimum(T, Cn)
        e = (T <= Cn).astype(int)
        cens_share.setdefault(name, []).append(float(1 - e.mean()))
        for t0 in T_EVAL:
            S, gw, _, _ = km_rows(y, e, t0)
            bias.setdefault((name, t0), []).append(float(np.mean(S) - true_S(t0)))
seci = 'When censoring is informative'
for t0 in T_EVAL:
    show(f'true S({t0})', true_S(t0), 3, section=seci)
for name, c in SCEN.items():
    show(f'censored share {name}', med_iqr(cens_share[name])[0], 3, section=seci)
    for t0 in T_EVAL:
        lim = km_limit(t0, c)
        m_, q1, q3 = med_iqr(bias[(name, t0)])
        print(f'  {name} t={t0}: bias {m_:.4f} ({q1:.4f}-{q3:.4f}); limit - true {lim - true_S(t0):.4f}; limit {lim:.4f}')
        show(f'limit {name} {t0}', lim, 3, section=seci)
        show3(f'bias {name} {t0}', bias[(name, t0)], 3, section=seci)
        assert abs(m_ - (lim - true_S(t0))) < 0.001
# independent censoring: the limit is the truth
for t0 in T_EVAL:
    assert abs(km_limit(t0, SCEN['independent']) - true_S(t0)) < 1e-10

# ------------------------------------------------------------------ 7. worked problems
print('7. worked problems')
secw = 'Worked problems'
# Problem 1: 6-MP S(16) with log-log interval (by hand)
r16 = [r for r in rows if r['t'] == 16][0]
show('P1 S16', r16['S'], 4, section=secw)
show('P1 gw16', r16['gw'], 5, section=secw)
lnS = math.log(float(r16['S']))
show('P1 lnS16', lnS, 4, section=secw)
sig = math.sqrt(r16['gw'])
show('P1 sig16', sig, 4, section=secw)
a = Z975 * sig / lnS
show('P1 a', a, 4, section=secw)
lo, hi = km_ci(np.array([float(r16['S'])]), np.array([float(r16['gw'])]), 'loglog')
show('P1 lo', lo[0], 3, section=secw)
show('P1 hi', hi[0], 3, section=secw)
show('P1 exp(a)', math.exp(a), 4, section=secw)
show('P1 exp(-a)', math.exp(-a), 4, section=secw)
# Problem 2: KM vs exp(-NA) on the placebo group at 8 weeks
r8 = [r for r in rp if r['t'] == 8][0]
show('P2 NA8', r8['H'], 4, section=secw)
show('P2 exp(-NA8)', math.exp(-float(r8['H'])), 4, section=secw)
show('P2 KM8', r8['S'], 4, section=secw)
show('P2 1-1/3', Fr(2, 3), 3, section=secw)
show('P2 exp(-1/3)', math.exp(-1 / 3), 3, section=secw)
assert [(r['n'], r['d']) for r in rp if r['t'] <= 8] == [(21, 2), (19, 2), (17, 1), (16, 2), (14, 2), (12, 4)]
# Problem 3: the placebo median's interval
for t, shown_s, shown_z in ((3, '0.762', '2.82'), (4, '0.667', '1.62'), (5, None, '0.66'), (8, None, '1.12'),
                            (11, '0.286', '2.17')):
    r = [x for x in rp if x['t'] == t][0]
    Sv = r['S']
    zz = (float(Sv) - 0.5) / math.sqrt(float(Sv * (1 - Sv)) / 21)
    show(f'P3 z at {t}', zz, 2, section=secw)
    if shown_s:
        show(f'P3 S at {t}', Sv, 3, section=secw)
    print(f'  P3 t={t}: S={float(Sv):.4f} z={zz:.3f}')
r11 = [x for x in rp if x['t'] == 11][0]
show('P3 se at 11', math.sqrt(float(r11['S'] * (1 - r11['S'])) / 21), 4, section=secw)
# Problem 4: redistribution: tiny sample 1, 2+, 3, 4+, 5 (exact)
tiny = [(1, 1), (2, 0), (3, 1), (4, 0), (5, 1)]
rt = exact_table(tiny)
for r in rt:
    print('  tiny', r['t'], r['n'], r['d'], r['S'])
text('P4 S(1)', '4/5', section=secw)
text('P4 S(3)', '8/15', section=secw)
assert [r['S'] for r in rt] == [Fr(4, 5), Fr(8, 15), Fr(0)]
# redistribute-to-the-right: mass 1/5 each; censored at 2 gives 1/15 to each of the 3 later observations;
# censored at 4 gives its (1/5 + 1/15) to the single later observation
m1, m3 = Fr(1, 5), Fr(1, 5) + Fr(1, 15)
m5 = Fr(1, 5) + Fr(1, 15) + (Fr(1, 5) + Fr(1, 15))
assert (m1, m3, m5) == (1 - rt[0]['S'], rt[0]['S'] - rt[1]['S'], rt[1]['S'])
text('P4 share', '1/15', section=secw)
text('P4 mass at 3', '4/15', section=secw)
page.done()
