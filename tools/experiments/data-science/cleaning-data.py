"""Numbers for /library/cleaning-data.

Data (public, pinned by SHA-256 in dsdata.py and the Applied Statistics helpers):
- NHANES 2017-2018 DEMO_J, BPX_J, BMX_J and WHQ_J (weight history: self-reported height in
  inches and weight in pounds), National Center for Health Statistics;
- NCHS Weekly Counts of Deaths by State and Select Causes, 2014-2019 (data.cdc.gov 3yf8-kanr).
Special codes, structural and unknown missing values, the SAS transport zero, units,
aggregate rows and suppressed counts, and a simulation of four ways of handling missing
values under three missing-data mechanisms (30 seeded runs, seeds 0-29; median and IQR).
Writes data/cleaning-data.json.

Run: python tools/experiments/data-science/cleaning-data.py
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsdata as ds  # noqa: E402

SLUG = 'cleaning-data'
out = {}
LB = 0.45359237      # kilograms per pound (exact by definition)
IN = 2.54            # centimetres per inch (exact)

demo = ds.nhanes('DEMO_J.xpt')
bmx = ds.nhanes('BMX_J.xpt')
whq = ds.nhanes('WHQ_J.xpt')

print('=== Special codes in self-reported weight and height ===')
res = {}
for col, unit in [('WHD020', 'lb'), ('WHD010', 'in')]:
    x = whq[col]
    codes = x[x >= 7777].value_counts().sort_index()
    clean = x.where(x < 7777)
    res[col] = dict(n=int(x.notna().sum()), blank=int(x.isna().sum()), codes={str(int(k)): int(v) for k, v in codes.items()},
                    raw_mean=round(x.mean(), 1), clean_mean=round(clean.mean(), 1), raw_median=float(x.median()),
                    clean_median=float(clean.median()), clean_n=int(clean.notna().sum()),
                    raw_sd=round(x.std(), 1), clean_sd=round(clean.std(), 1),
                    lo=float(clean.min()), hi=float(clean.max()))
    print(col, res[col])
out['codes'] = res
whq_n = len(whq)
print('WHQ_J rows', whq_n, 'ages', demo.set_index('SEQN').loc[whq.SEQN, 'RIDAGEYR'].agg(['min', 'max']).to_dict())

print('\n=== Unknown versus inapplicable: education ===')
e = demo.DMDEDUC2
print(e.value_counts(dropna=False).sort_index().to_dict())
blank_ages = demo.RIDAGEYR[e.isna()]
print('blank education: n', int(e.isna().sum()), 'ages', blank_ages.min(), '-', blank_ages.max(),
      '; every adult 20+ has a code:', bool(e[demo.RIDAGEYR >= 20].notna().all()))
out['educ'] = dict(blank=int(e.isna().sum()), blank_max_age=float(blank_ages.max()), refused=int((e == 7).sum()),
                   dont_know=int((e == 9).sum()), adults20=int((demo.RIDAGEYR >= 20).sum()))
print('adults 20+', out['educ']['adults20'])

print('\n=== The SAS transport zero ===')
raw = ds.nhanes_raw('BPX_J.xpt')
fix = ds.nhanes('BPX_J.xpt')
z = {}
for col in ['BPXDI1', 'BPXDI2', 'BPXDI3']:
    r = raw[col]
    tiny = r[(r > 0) & (r < 1e-30)]
    z[col] = dict(raw_eq0=int((r == 0).sum()), tiny=len(tiny), fixed_eq0=int((fix[col] == 0).sum()),
                  nan_before=int(r.isna().sum()), nan_after_replace=int(r.replace(0, np.nan).isna().sum()))
    print(col, z[col])
v = raw.BPXDI1[(raw.BPXDI1 > 0) & (raw.BPXDI1 < 1e-30)].iloc[0]
print('value', repr(float(v)), float(v).hex(), 'equals 2**-260:', float(v) == 2.0 ** -260)
print('other columns with such values:', [col for col in raw.columns
                                         if ((raw[col] > 0) & (raw[col] < 1e-30)).any() and not col.startswith('BPXDI')])
out['xport'] = dict(per_col=z, value=float(v), hex=float(v).hex())

print('\n=== Units: self-reported against measured ===')
m = whq[['SEQN', 'WHD010', 'WHD020']].merge(bmx[['SEQN', 'BMXWT', 'BMXHT']], on='SEQN', how='left', indicator=True) \
    .merge(demo[['SEQN', 'RIAGENDR', 'RIDAGEYR']], on='SEQN')
print('WHQ rows with an exam record', m._merge.value_counts().to_dict())
w_self = m.WHD020.where(m.WHD020 < 7777) * LB
h_self = m.WHD010.where(m.WHD010 < 7777) * IN
okw = w_self.notna() & m.BMXWT.notna()
okh = h_self.notna() & m.BMXHT.notna()
dw = (w_self - m.BMXWT)[okw]
dh = (h_self - m.BMXHT)[okh]
units = dict(w_pairs=int(okw.sum()), w_mean_self=round(w_self[okw].mean(), 2), w_mean_meas=round(m.BMXWT[okw].mean(), 2),
             w_diff=round(dw.mean(), 2), w_diff_median=round(dw.median(), 2), w_diff_sd=round(dw.std(), 2),
             h_pairs=int(okh.sum()), h_diff=round(dh.mean(), 2), h_diff_median=round(dh.median(), 2),
             pounds_as_kg=round(m.WHD020.where(m.WHD020 < 7777)[okw].mean(), 1),
             ratio=round(m.WHD020.where(m.WHD020 < 7777)[okw].mean() / m.BMXWT[okw].mean(), 3))
for s, name in [(1, 'men'), (2, 'women')]:
    k = okw & (m.RIAGENDR == s)
    units[f'w_diff_{name}'] = round((w_self - m.BMXWT)[k].mean(), 2)
    k = okh & (m.RIAGENDR == s)
    units[f'h_diff_{name}'] = round((h_self - m.BMXHT)[k].mean(), 2)
big = (dw.abs() > 20).sum()
units['w_off_by_20'] = int(big)
print(units)
out['units'] = units

print('\n=== Aggregate rows and overlapping jurisdictions (weekly deaths, MMWR year 2019) ===')
w = ds.weekly_deaths_raw()
key = ['Jurisdiction of Occurrence', 'MMWR Year', 'MMWR Week']
print('duplicate keys', int(w.duplicated(key).sum()), 'exact duplicate rows', int(w.duplicated().sum()))
y = w[w['MMWR Year'] == 2019]
tot = y.groupby('Jurisdiction of Occurrence')['All  Cause'].sum()
agg = dict(us=int(tot['United States']), all_rows=int(tot.sum()),
           states_dc_nyc=int(tot.drop(['United States', 'Puerto Rico']).sum()), pr=int(tot['Puerto Rico']),
           ny=int(tot['New York']), nyc=int(tot['New York City']), jurisdictions=int(tot.size))
print(agg)
out['aggregate'] = agg

print('\n=== Suppressed counts (1-9) ===')
fl = w.filter(like='flag')
cells = int(fl.notna().sum().sum())
rows_any = int(fl.notna().any(axis=1).sum())
print('flagged cells', cells, 'rows with any flag', rows_any, 'of', len(w))
s = y[y['Jurisdiction of Occurrence'] != 'United States']
s = s[s['Jurisdiction of Occurrence'] != 'Puerto Rico']
sup = {}
for col, flag in [('Septicemia (A40-A41)', 'flag_sept'), ('Alzheimer disease (G30)', 'flag_alz'),
                  ('Influenza and pneumonia (J10-J18)', 'flag_inflpn')]:
    k = s[flag].notna()
    known = s[col].sum()
    usv = y.loc[y['Jurisdiction of Occurrence'] == 'United States', col].sum()
    sup[col] = dict(suppressed=int(k.sum()), known=int(known), lower=int(known + k.sum()), upper=int(known + 9 * k.sum()),
                    us=int(usv), us_suppressed=int(y.loc[y['Jurisdiction of Occurrence'] == 'United States', flag].notna().sum()))
    print(col, sup[col])
out['suppressed'] = dict(cells=cells, rows_any=rows_any, rows=len(w), by_cause=sup)

print('\n=== Who is missing a blood pressure reading? ===')
mm = demo[['SEQN', 'RIDAGEYR', 'RIAGENDR', 'RIDSTATR']].merge(fix, on='SEQN', how='left')
ex = mm[(mm.RIDAGEYR >= 18) & (mm.RIDSTATR == 2)].copy()
ex['missing'] = ex[['BPXSY1', 'BPXSY2', 'BPXSY3']].isna().all(axis=1)
ex['age_group'] = pd.cut(ex.RIDAGEYR, [17, 39, 59, 79, 80], labels=['18-39', '40-59', '60-79', '80 (80 and over)'])
tab = ex.groupby('age_group', observed=True).missing.agg(['size', 'sum', 'mean'])
print(tab.to_string())
sx = ex.groupby('RIAGENDR').missing.agg(['size', 'sum', 'mean'])
print(sx.to_string())
out['real_missing'] = dict(n=len(ex), missing=int(ex.missing.sum()),
                           by_age={str(k): dict(n=int(r['size']), miss=int(r['sum']), pct=round(100 * r['mean'], 1)) for k, r in tab.iterrows()},
                           by_sex={('men' if k == 1 else 'women'): dict(n=int(r['size']), miss=int(r['sum']), pct=round(100 * r['mean'], 1)) for k, r in sx.iterrows()})

print('\n=== Simulation: mechanisms and remedies ===')
pop = ex[~ex.missing].copy()
pop['sbp'] = pop[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1)
age = pop.RIDAGEYR.to_numpy(float)
sbp = pop.sbp.to_numpy(float)
n = len(sbp)
truth = dict(mean=sbp.mean(), sd=sbp.std(ddof=1), r=np.corrcoef(age, sbp)[0, 1], slope=np.polyfit(age, sbp, 1)[0])
print('complete data, n =', n, {k: round(v, 3) for k, v in truth.items()})
out['truth'] = dict(n=n, **{k: round(v, 3) for k, v in truth.items()})
RATE = 0.30


def expit(x):
    return 1 / (1 + np.exp(-x))


def calibrate(score):
    """Intercept a such that the mean of expit(a + score) is RATE (bisection)."""
    lo, hi = -20.0, 20.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if expit(mid + score).mean() < RATE:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


za = (age - age.mean()) / age.std()
zs = (sbp - sbp.mean()) / sbp.std()
P = {'MCAR': np.full(n, RATE),
     'MAR': expit(calibrate(1.5 * za) + 1.5 * za),
     'MNAR': expit(calibrate(1.5 * zs) + 1.5 * zs)}
for k, p in P.items():
    print(k, 'mean P(missing) %.3f; for the youngest 10%% %.3f, the oldest 10%% %.3f' % (
        p.mean(), p[age <= np.quantile(age, 0.1)].mean(), p[age >= np.quantile(age, 0.9)].mean()))
out['mech'] = {k: dict(mean=round(p.mean(), 3), young=round(p[age <= np.quantile(age, 0.1)].mean(), 3),
                       old=round(p[age >= np.quantile(age, 0.9)].mean(), 3)) for k, p in P.items()}


def estimates(x, y):
    return dict(mean=y.mean(), sd=y.std(ddof=1), r=np.corrcoef(x, y)[0, 1], slope=np.polyfit(x, y, 1)[0])


METHODS = ['complete cases', 'mean imputation', 'regression imputation', 'stochastic regression']
runs = {mech: {meth: [] for meth in METHODS} for mech in P}
for seed in range(30):
    rng = np.random.default_rng(seed)
    for mech, p in P.items():
        miss = rng.random(n) < p
        obs = ~miss
        runs[mech]['complete cases'].append(estimates(age[obs], sbp[obs]))
        y = sbp.copy()
        y[miss] = sbp[obs].mean()
        runs[mech]['mean imputation'].append(estimates(age, y))
        b1, b0 = np.polyfit(age[obs], sbp[obs], 1)
        resid_sd = np.std(sbp[obs] - (b0 + b1 * age[obs]), ddof=2)
        y = sbp.copy()
        y[miss] = b0 + b1 * age[miss]
        runs[mech]['regression imputation'].append(estimates(age, y))
        y = sbp.copy()
        y[miss] = b0 + b1 * age[miss] + rng.normal(0, resid_sd, miss.sum())
        runs[mech]['stochastic regression'].append(estimates(age, y))
summary = {}
for mech in P:
    summary[mech] = {}
    print(f'-- {mech}')
    for meth in METHODS:
        df = pd.DataFrame(runs[mech][meth])
        q = df.quantile([0.25, 0.5, 0.75])
        summary[mech][meth] = {stat: dict(med=round(q.loc[0.5, stat], 3), q1=round(q.loc[0.25, stat], 3),
                                          q3=round(q.loc[0.75, stat], 3)) for stat in df.columns}
        print(f'   {meth:<22}', '  '.join(f'{stat} {q.loc[0.5, stat]:.3f} [{q.loc[0.25, stat]:.3f}, {q.loc[0.75, stat]:.3f}]'
                                         for stat in df.columns))
out['sim'] = summary
out['sim_rate'] = RATE

ds.save(SLUG, ds.jsonable(out))

print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rhu(x, nd):
    """Round half up from the exact binary value of x."""
    return float(Decimal(float(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


print('pandas', pd.__version__, 'numpy', np.__version__)

print('\n-- Body: pandas still returns 2**-260 for a stored zero --')
assert z['BPXDI1']['raw_eq0'] == 0 and z['BPXDI1']['tiny'] == 134 and float(v) == 2.0 ** -260

print('\n-- Body: self-reported weight and pregnancy --')
preg = demo.set_index('SEQN').RIDEXPRG
mw = m.assign(preg=m.SEQN.map(preg))
kw = okw & (m.RIAGENDR == 2)
kw_np = kw & (mw.preg != 1)
gap_all = (w_self - m.BMXWT)[kw].mean(); gap_np = (w_self - m.BMXWT)[kw_np].mean()
n_preg = int((kw & (mw.preg == 1)).sum())
print('women: gap %.2f kg (n %d); without the %d pregnant at exam %.2f kg' % (gap_all, int(kw.sum()), n_preg, gap_np))
bodyp = dict(n_preg=n_preg, gap_all=rhu(gap_all, 2), gap_np=rhu(gap_np, 2))
print(bodyp)
dpreg = (w_self - m.BMXWT)[kw & (mw.preg == 1)]
print('pregnant women: mean gap %.2f kg' % dpreg.mean())
bodyp['gap_preg'] = rhu(dpreg.mean(), 2)

print('\n-- Worked problem 1: what mean imputation does to the spread, exactly --')
rng = np.random.default_rng(0)
miss = rng.random(n) < P['MCAR']
obs = ~miss
mobs, nn = int(obs.sum()), n
y = sbp.copy(); y[miss] = sbp[obs].mean()
lhs = y.var(ddof=1); rhs = (mobs - 1) / (nn - 1) * sbp[obs].var(ddof=1)
print('seed 0 MCAR: m = %d of n = %d; var after imputation %.4f, (m-1)/(n-1) s_obs^2 %.4f' % (mobs, nn, lhs, rhs))
assert abs(lhs - rhs) / rhs < 1e-12
cov_imp = math.fsum((age - age.mean()) * (y - y.mean())) / (nn - 1)
cov_obs_part = math.fsum((age[obs] - age.mean()) * (sbp[obs] - sbp[obs].mean())) / (nn - 1)
assert abs(cov_imp - cov_obs_part) < 1e-9
pred = dict(sd=truth['sd'] * math.sqrt(0.7), r=truth['r'] * math.sqrt(0.7), slope=truth['slope'] * 0.7)
print('approximations with p = 0.3: sd %.2f r %.3f slope %.3f' % (pred['sd'], pred['r'], pred['slope']))
med = summary['MCAR']['mean imputation']
print('medians over 30 runs: sd %.2f r %.3f slope %.3f' % (med['sd']['med'], med['r']['med'], med['slope']['med']))
wp1 = dict(sd=rhu(pred['sd'], 2), r=rhu(pred['r'], 3), slope=rhu(pred['slope'], 3))
print(wp1)

print('\n-- Worked problem 2: complete cases under MAR on age --')
keep = 1 - P['MAR']
exp_mean = math.fsum(sbp * keep) / math.fsum(keep)
xm = math.fsum(age * keep) / math.fsum(keep)
exp_slope = math.fsum(keep * (age - xm) * sbp) / math.fsum(keep * (age - xm) ** 2)
print('expected complete-case mean %.2f (median of runs %.2f); expected slope %.3f (median %.3f)' % (
    exp_mean, summary['MAR']['complete cases']['mean']['med'], exp_slope, summary['MAR']['complete cases']['slope']['med']))
wp2 = dict(mean=rhu(exp_mean, 2), slope=rhu(exp_slope, 3))
# the same weighted slope with a quadratic term: the age curve bends
b2, b1q, b0q = np.polyfit(age, sbp, 2)
print('quadratic fit to the complete data: %.5f age^2 + %.3f age + %.2f' % (b2, b1q, b0q))
wp2['quad'] = rhu(b2, 5)
by_dec = pd.Series(sbp).groupby(pd.cut(age, [17, 29, 39, 49, 59, 69, 80]), observed=True).mean()
print('mean sbp by age band', by_dec.round(1).tolist())
print(wp2)

print('\n-- Worked problem 3: is the real missingness MCAR? chi-square tests --')
def chi2_sf(x, df):
    if df == 1:
        return math.erfc(math.sqrt(x / 2))
    if df == 3:
        return math.erfc(math.sqrt(x / 2)) + math.sqrt(2 * x / math.pi) * math.exp(-x / 2)
    raise ValueError


def chi2_table(sizes, misses):
    sizes = np.asarray(sizes, float); misses = np.asarray(misses, float)
    obs_t = np.vstack([misses, sizes - misses])
    rowp = obs_t.sum(1) / obs_t.sum()
    expd = np.outer(rowp, sizes)
    return math.fsum(((obs_t - expd) ** 2 / expd).ravel()), expd


x_age, e_age = chi2_table(tab['size'], tab['sum'])
x_sex, e_sex = chi2_table(sx['size'], sx['sum'])
p_age, p_sex = chi2_sf(x_age, 3), chi2_sf(x_sex, 1)
print('age groups: X2 = %.2f, df 3, p = %.5f; smallest expected count %.1f' % (x_age, p_age, e_age.min()))
print('sex: X2 = %.2f, df 1, p = %.3f' % (x_sex, p_sex))
try:
    from scipy import stats
    assert abs(stats.chi2.sf(x_age, 3) - p_age) < 1e-12 and abs(stats.chi2.sf(x_sex, 1) - p_sex) < 1e-12
except ImportError:
    pass
wp3 = dict(x_age=rhu(x_age, 2), p_age=rhu(p_age, 4), x_sex=rhu(x_sex, 2), p_sex=rhu(p_sex, 2), emin=rhu(e_age.min(), 1))
print(wp3)

print('\n-- Worked problem 4: the national row pins the suppressed total --')
wp4 = {}
for col, r in sup.items():
    hidden = r['us'] - r['known']
    wp4[col.split(' (')[0]] = dict(hidden=hidden, cells=r['suppressed'], mean=rhu(hidden / r['suppressed'], 2),
                                  within=r['suppressed'] <= hidden <= 9 * r['suppressed'])
print(wp4)
assert bodyp == dict(n_preg=53, gap_all=-1.29, gap_np=-1.2, gap_preg=-5.91)
assert mobs == 3682 and nn == 5247
assert wp1 == dict(sd=16.84, r=0.407, slope=0.369)
assert (rhu(med['sd']['med'], 2), rhu(med['r']['med'], 3), rhu(med['slope']['med'], 3)) == (16.81, 0.408, 0.368)
assert wp2 == dict(mean=123.03, slope=0.519, quad=0.0015)
assert [rhu(v, 1) for v in by_dec] == [113.2, 117.0, 122.0, 130.1, 134.3, 139.8]
assert wp3 == dict(x_age=17.19, p_age=0.0006, x_sex=2.54, p_sex=0.11, emin=19.7)
assert wp4 == {'Septicemia': dict(hidden=4933, cells=1215, mean=4.06, within=True),
               'Alzheimer disease': dict(hidden=2792, cells=504, mean=5.54, within=True),
               'Influenza and pneumonia': dict(hidden=4875, cells=1039, mean=4.69, within=True)}
print('review checks passed')

print('\n-- Worked problem 4, week by week: is the national row additive, and how many weeks have one suppressed cell? --')
yy = w[w['MMWR Year'] == 2019]
st52 = yy[~yy['Jurisdiction of Occurrence'].isin(['United States', 'Puerto Rico'])]
us_wk = yy[yy['Jurisdiction of Occurrence'] == 'United States'].set_index('MMWR Week')
add_all = (st52.groupby('MMWR Week')['All  Cause'].sum() == us_wk['All  Cause']).all()
one_sup = st52.groupby('MMWR Week').flag_sept.apply(lambda s: int(s.notna().sum()))
print('all-cause additive in every 2019 week:', bool(add_all), '; weeks with exactly one suppressed septicemia cell:', int((one_sup == 1).sum()))
known_wk = st52.groupby('MMWR Week')['Septicemia (A40-A41)'].sum()
rec = (us_wk['Septicemia (A40-A41)'] - known_wk)[one_sup == 1]
print('recovered single cells (deaths):', sorted(rec.astype(int).tolist())[:10])
assert bool(add_all) and int((one_sup == 1).sum()) == 0
print('review checks passed (weekly)')
