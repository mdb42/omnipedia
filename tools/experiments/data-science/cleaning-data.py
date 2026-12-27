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

print('\n== Checks that catch each silent failure (Data Wrangling revision, Dec 2026)')
# Each check is run on the failure it is meant to catch and asserted to fire, and, where the page
# says what a check cannot see, that blind spot is run too.

print('\n-- Codes: a range check against the codebook --')
# Documented ranges of real values (NCHS codebooks: WHQ_J for WHD010/WHD020, DEMO_J for DMDEDUC2).
RANGES = {'WHD020': (72, 484), 'WHD010': (49, 82)}
outside = {c: int((whq[c].notna() & ~whq[c].between(lo, hi)).sum()) for c, (lo, hi) in RANGES.items()}
print('values outside the documented range:', outside)
# The codebook's frequency table, compared value by value (coded variables only).
educ_counts = {int(k): int(v) for k, v in demo.DMDEDUC2.value_counts().sort_index().items()}
inc_counts = {int(k): int(v) for k, v in demo.INDHHIN2.value_counts().sort_index().items()}
print('DMDEDUC2 counts', educ_counts)
print('INDHHIN2 counts', inc_counts)
# What the range check cannot see: a wrong value inside the range.
off20 = okw & ((w_self - m.BMXWT).abs() > 20)
print('self-report and measurement more than 20 kg apart:', int(off20.sum()),
      '; all inside the documented range:', bool(m.WHD020[off20].between(72, 484).all()))
# Of these, how many recorded a pound figure within 5% of the measured kilograms (consistent with kg entered as lb)?
slip = off20 & ((m.WHD020 / m.BMXWT - 1).abs() < 0.05)
print('of them, pound value within 5% of the measured kg:', int(slip.sum()))
print(m.loc[off20, ['WHD020', 'BMXWT']].assign(self_kg=w_self[off20].round(1)).sort_values('WHD020').head(12).to_string())

print('\n-- Structural missing: who is blank --')
print('blank education: max age', float(blank_ages.max()), '; every 20+ coded', bool(e[demo.RIDAGEYR >= 20].notna().all()))

print('\n-- The transport zero: the codebook range against the reader --')
# BPX_J codebook: BPXDI1 "0 to 136", Range of Values, count 6302 (no separate count for 0).
in_range_raw = int(raw.BPXDI1.between(0, 136).sum())
print('raw min', repr(float(raw.BPXDI1.min())), '; fixed min', float(fix.BPXDI1.min()),
      '; count in 0-136, raw', in_range_raw, 'fixed', int(fix.BPXDI1.between(0, 136).sum()))
tiny_cols = {c: int(((raw[c] > 0) & (raw[c] < 1e-30)).sum()) for c in raw.select_dtypes('number').columns
             if ((raw[c] > 0) & (raw[c] < 1e-30)).any()}
print('columns with values in (0, 1e-30):', tiny_cols, 'total', sum(tiny_cols.values()))

print('\n-- Units: comparing self-reports with measurements --')
ratio_raw = m.WHD020.where(m.WHD020 < 7777)[okw].mean() / m.BMXWT[okw].mean()
ratio_conv = w_self[okw].mean() / m.BMXWT[okw].mean()
print('mean self-report / mean measured: unconverted %.4f, converted %.4f' % (ratio_raw, ratio_conv))

print('\n-- Totals beside their parts: key uniqueness against a published total --')
dup_keys = int(w.duplicated(key).sum())
ratio_sum = tot.sum() / tot['United States']
print('duplicate keys', dup_keys, '; sum of all rows / national row %.4f' % ratio_sum)

print('\n-- The current export read with no options --')
_statdata = ds._statdata()
import distdata  # noqa: E402
wpath = distdata.weekly_path()
plain = pd.read_csv(wpath)
print('file bytes', os.path.getsize(wpath))
obj_counts = [c for c in plain.columns[4:17] if plain[c].dtype == object]
print('count columns read as text (dtype object):', len(obj_counts), 'of', len(plain.columns[4:17]),
      '; numeric:', [c for c in plain.columns[4:17] if plain[c].dtype != object])
s_plain = plain[plain['MMWR Year'] == 2019].groupby('Jurisdiction of Occurrence')['All  Cause'].sum()
print('grouped sum of the text column: type', type(s_plain['United States']).__name__,
      'first characters', s_plain['United States'][:30])
print('dtype check fires:', plain['All  Cause'].dtype == object, '; with thousands=",":', w['All  Cause'].dtype)

print('\n-- Duplicates: key uniqueness, and a doubled extract --')
print('SEQN unique in DEMO_J, BMX_J, WHQ_J, BPX_J:', demo.SEQN.is_unique, bmx.SEQN.is_unique, whq.SEQN.is_unique, fix.SEQN.is_unique)
twice = pd.concat([whq, whq], ignore_index=True)
print('doubled WHQ_J: rows', len(twice), 'duplicated rows', int(twice.duplicated().sum()), 'SEQN unique', twice.SEQN.is_unique)

print('\n-- Suppressed counts: every blank is flagged, every flag is blank --')
pairs = [(c, f) for c, f in zip(w.columns[4:17], w.columns[17:30])]
mism = {f: int((w[c].isna() != w[f].notna()).sum()) for c, f in pairs}
print('pairs', len(pairs), 'mismatches', mism)
print('2019 septicemia blanks among 52 jurisdictions', int(s['Septicemia (A40-A41)'].isna().sum()))

print('\n-- Simulation: every run, not only the medians --')
TR = dict(mean=truth['mean'], sd=truth['sd'], r=truth['r'], slope=truth['slope'])
allrun = {}
for mech in P:
    for meth in METHODS:
        dfr = pd.DataFrame(runs[mech][meth])
        allrun[(mech, meth)] = dfr
        print(f'{mech:5} {meth:22}', '  '.join(f'{st} below {int((dfr[st] < TR[st]).sum()):2d}/30 [{dfr[st].min():.3f}, {dfr[st].max():.3f}]' for st in dfr.columns))
for mech in P:
    for meth in METHODS:
        q = summary[mech][meth]
        inside = {st: q[st]['q1'] <= round(TR[st], 3) <= q[st]['q3'] for st in TR}
        print(mech, meth, 'IQR contains complete-data value:', inside)
cc, st_ = allrun[('MAR', 'complete cases')], allrun[('MAR', 'stochastic regression')]
print('MAR sd: stochastic closer than complete cases in', int(((st_.sd - TR['sd']).abs() < (cc.sd - TR['sd']).abs()).sum()), 'of 30')
print('MAR r: stochastic closer than complete cases in', int(((st_.r - TR['r']).abs() < (cc.r - TR['r']).abs()).sum()), 'of 30')
for meth in METHODS:
    d_ = allrun[('MAR', meth)]
    print('MAR', meth, 'sd closer than stochastic in', int(((d_.sd - TR['sd']).abs() < (st_.sd - TR['sd']).abs()).sum()), 'of 30')
mn = pd.concat([allrun[('MNAR', meth)]['mean'] for meth in METHODS])
print('MNAR means over all 120 estimates: min %.3f max %.3f' % (mn.min(), mn.max()))

print('\n-- Outliers named on the page --')
pw = pop[['SEQN', 'RIDAGEYR', 'sbp']].merge(bmx[['SEQN', 'BMXHT', 'BMXWT']], on='SEQN').dropna()
print('adults with height, weight and a systolic reading', len(pw), '; heaviest %.1f kg; highest mean systolic %.1f' % (pw.BMXWT.max(), pw.sbp.max()),
      '; highest mean systolic among all 5,247: %.1f' % pop.sbp.max())

print('\n-- Interquartile-range widths and sign tests across runs --')
widths = {st: max(summary[me][mt][st]['q3'] - summary[me][mt][st]['q1'] for me in P for mt in METHODS) for st in TR}
widths_exact = {st: max(float(np.subtract(*allrun[(me, mt)][st].quantile([0.75, 0.25]))) for me in P for mt in METHODS) for st in TR}
print('largest IQR width per statistic over the 12 cells:', {k: round(v, 4) for k, v in widths_exact.items()})


def sign_test(k, nn_):
    """Two-sided exact sign test: k of nn_ runs favour one side (no ties)."""
    kk = max(k, nn_ - k)
    return min(1.0, 2 * math.fsum(math.comb(nn_, j) for j in range(kk, nn_ + 1)) / 2 ** nn_)


# The family: every method-against-method comparison the page states (set after the runs were seen).
fam = {}
for meth in ['complete cases', 'mean imputation', 'regression imputation']:
    d_ = allrun[('MAR', meth)]
    k = int(((st_.sd - TR['sd']).abs() < (d_.sd - TR['sd']).abs()).sum())
    fam[f'MAR sd: stochastic closer than {meth}'] = (k, sign_test(k, 30))
k = int(((cc.r - TR['r']).abs() < (st_.r - TR['r']).abs()).sum())
fam['MAR r: complete cases closer than stochastic'] = (k, sign_test(k, 30))
order = sorted(fam, key=lambda x: fam[x][1])
holm, run_max = {}, 0.0
for i, name in enumerate(order):
    run_max = max(run_max, min(1.0, (len(order) - i) * fam[name][1]))
    holm[name] = run_max
for name in order:
    print('%-50s %2d/30  p = %.3g  Holm %.3g' % (name, fam[name][0], fam[name][1], holm[name]))
plain_sym = plain[plain.columns[14]]
print('the numeric count column:', plain.columns[14], plain_sym.dtype, 'max', plain_sym.max())

# ---- assertions for the checks above (values as the page prints them) ----
assert outside == {'WHD020': 113, 'WHD010': 129}
assert educ_counts == {1: 479, 2: 638, 3: 1325, 4: 1778, 5: 1336, 7: 2, 9: 11}
assert inc_counts[77] == 170 and inc_counts[99] == 220 and 11 not in inc_counts
assert int(off20.sum()) == 56 and bool(m.WHD020[off20].between(72, 484).all()) and int(slip.sum()) == 0
assert float(blank_ages.max()) == 19.0 and bool(e[demo.RIDAGEYR >= 20].notna().all())
assert float(raw.BPXDI1.min()) == 2.0 ** -260 and float(fix.BPXDI1.min()) == 0.0
assert in_range_raw == 6302 and int(fix.BPXDI1.between(0, 136).sum()) == 6302     # the in-range count cannot see it
assert tiny_cols == {'BPXDI1': 134, 'BPXDI2': 124, 'BPXDI3': 127, 'BPXDI4': 9}
assert rhu(ratio_raw, 3) == 2.185 and rhu(ratio_conv, 3) == 0.991
assert dup_keys == 0 and rhu(ratio_sum, 2) == 2.01 and agg['states_dc_nyc'] == agg['us']
assert os.path.getsize(wpath) == 3030630 and len(obj_counts) == 12
assert isinstance(s_plain['United States'], str) and plain['All  Cause'].dtype == object
assert str(w['All  Cause'].dtype) == 'int64' and plain_sym.dtype != object and plain_sym.max() < 1000
assert demo.SEQN.is_unique and bmx.SEQN.is_unique and whq.SEQN.is_unique and fix.SEQN.is_unique
assert len(twice) == 12322 and int(twice.duplicated().sum()) == 6161 and not twice.SEQN.is_unique
assert all(v == 0 for v in mism.values()) and len(mism) == 13
assert int(s['Septicemia (A40-A41)'].isna().sum()) == 1215
for mech in P:
    mi_, ri_ = allrun[(mech, 'mean imputation')], allrun[(mech, 'regression imputation')]
    assert (mi_.sd < TR['sd']).all() and (mi_.r < TR['r']).all() and (mi_.slope < TR['slope']).all()
    assert (ri_.sd < TR['sd']).all() and (ri_.r > TR['r']).all()
assert (allrun[('MAR', 'complete cases')]['mean'] < TR['mean']).all()
assert (allrun[('MAR', 'stochastic regression')].sd < TR['sd']).all() and (allrun[('MAR', 'stochastic regression')].r > TR['r']).all()
assert (mn < TR['mean']).all() and (rhu(mn.min(), 2), rhu(mn.max(), 2)) == (119.03, 120.80)
for st in TR:
    assert summary['MCAR']['stochastic regression'][st]['q1'] <= round(TR[st], 3) <= summary['MCAR']['stochastic regression'][st]['q3']
    assert summary['MCAR']['complete cases'][st]['q1'] <= round(TR[st], 3) <= summary['MCAR']['complete cases'][st]['q3']
for meth in ['regression imputation', 'stochastic regression']:
    for st in ['mean', 'slope']:
        assert summary['MAR'][meth][st]['q1'] <= round(TR[st], 3) <= summary['MAR'][meth][st]['q3']
assert {k: rhu(v, 3) for k, v in widths_exact.items()} == {'mean': 0.397, 'sd': 0.506, 'r': 0.012, 'slope': 0.017}
assert [fam[n][0] for n in fam] == [30, 30, 30, 21]
assert rhu(fam['MAR r: complete cases closer than stochastic'][1], 3) == 0.043
assert rhu(holm['MAR r: complete cases closer than stochastic'], 3) == 0.043 and max(holm[n] for n in order[:3]) < 1e-8
assert len(pw) == 5176 and rhu(pw.BMXWT.max(), 1) == 219.6 and rhu(pop.sbp.max(), 1) == 238.0
print('checks block passed')

print('\n== Page numbers from the first part of the script, asserted (Data Wrangling revision, Dec 2026)')
ed = demo.DMDEDUC2
ed_mean_raw, ed_mean_clean = ed.mean(), ed.where(ed <= 5).mean()
print('education code mean with 7 and 9: %.4f; without: %.4f' % (ed_mean_raw, ed_mean_clean))
okb = okw & okh
bmi_self = (w_self / (h_self / 100) ** 2)[okb]
bmi_meas = (m.BMXWT / (m.BMXHT / 100) ** 2)[okb]
print('BMI, self-reported against measured, n %d: %.2f against %.2f; difference %.2f; self lower for %d' % (
    int(okb.sum()), bmi_self.mean(), bmi_meas.mean(), (bmi_self - bmi_meas).mean(), int((bmi_self < bmi_meas).sum())))
tiny_all = np.concatenate([raw[c][(raw[c] > 0) & (raw[c] < 1e-30)].to_numpy() for c in tiny_cols])
under = (sup['Septicemia (A40-A41)']['us'] - sup['Septicemia (A40-A41)']['known']) / sup['Septicemia (A40-A41)']['us']
print('every tiny value equals 2**-260:', bool((tiny_all == 2.0 ** -260).all()), '; septicemia understatement %.4f' % under)
C = res['WHD020']; H = res['WHD010']
assert (C['n'], C['codes'], C['raw_mean'], C['clean_mean'], C['raw_sd'], C['clean_sd'], C['raw_median'], C['clean_median'], C['clean_n'], C['lo'], C['hi']) == \
    (6161, {'7777': 9, '9999': 104}, 355.3, 178.5, 1297.6, 48.7, 170.0, 170.0, 6048, 72.0, 484.0)
assert (H['n'], H['codes'], H['raw_mean'], H['clean_mean'], H['raw_median'], H['clean_median'], H['lo'], H['hi']) == \
    (6106, {'7777': 1, '9999': 128}, 275.7, 66.3, 66.0, 66.0, 49.0, 82.0)
assert whq_n == 6161 and out['educ'] == dict(blank=3685, blank_max_age=19.0, refused=2, dont_know=11, adults20=5569)
assert z['BPXDI1'] == dict(raw_eq0=0, tiny=134, fixed_eq0=134, nan_before=2402, nan_after_replace=2402)
assert bool((tiny_all == 2.0 ** -260).all()) and len(tiny_all) == 394
assert (rhu(ed_mean_raw, 2), rhu(ed_mean_clean, 2)) == (3.53, 3.51)
assert int(okb.sum()) == 5498 and (rhu(bmi_self.mean(), 2), rhu(bmi_meas.mean(), 2), rhu((bmi_self - bmi_meas).mean(), 2)) == (28.62, 29.46, -0.83)
assert int((bmi_self < bmi_meas).sum()) == 3786
assert units == dict(w_pairs=5637, w_mean_self=81.16, w_mean_meas=81.88, w_diff=-0.71, w_diff_median=-0.17, w_diff_sd=4.9,
                     h_pairs=5570, h_diff=1.65, h_diff_median=1.5, pounds_as_kg=178.9, ratio=2.185, w_diff_men=-0.1,
                     h_diff_men=1.89, w_diff_women=-1.29, h_diff_women=1.43, w_off_by_20=56)
assert rhu(m.BMXWT[okw].mean(), 1) == 81.9
assert agg == dict(us=2845957, all_rows=5721228, states_dc_nyc=2845957, pr=29314, ny=100060, nyc=54052, jurisdictions=54)
assert (cells, rows_any, len(w)) == (47649, 11271, 16902)
assert sup['Septicemia (A40-A41)'] == dict(suppressed=1215, known=33374, lower=34589, upper=44309, us=38307, us_suppressed=0)
assert (sup['Influenza and pneumonia (J10-J18)']['known'], sup['Influenza and pneumonia (J10-J18)']['us']) == (44641, 49516)
assert rhu(100 * under, 1) == 12.9
rm = out['real_missing']
assert (rm['n'], rm['missing']) == (5533, 286)
assert [v['pct'] for v in rm['by_age'].values()] == [6.0, 4.8, 3.9, 8.4] and [v['pct'] for v in rm['by_sex'].values()] == [4.7, 5.6]
assert (rhu(100 * tab['mean'].iloc[0], 1), rhu(100 * sx['mean'].iloc[1], 1)) == (6.0, 5.6)
assert n == 5247 and (rhu(truth['mean'], 2), rhu(truth['sd'], 2), rhu(truth['r'], 3), rhu(truth['slope'], 3)) == (126.36, 20.13, 0.487, 0.527)
young_mar = P['MAR'][age <= np.quantile(age, 0.1)].mean(); old_mar = P['MAR'][age >= np.quantile(age, 0.9)].mean()
assert (rhu(100 * young_mar, 1), rhu(100 * old_mar, 1)) == (2.5, 74.6)
TABLE = {  # medians over the 30 runs as the page's table prints them: mean, sd (2 places), r, slope (3 places)
    ('MCAR', 'complete cases'): (126.35, 20.07, 0.487, 0.526), ('MCAR', 'mean imputation'): (126.35, 16.81, 0.408, 0.368),
    ('MCAR', 'regression imputation'): (126.34, 17.66, 0.554, 0.526), ('MCAR', 'stochastic regression'): (126.28, 20.11, 0.485, 0.526),
    ('MAR', 'complete cases'): (123.04, 18.63, 0.472, 0.517), ('MAR', 'mean imputation'): (123.04, 15.63, 0.360, 0.305),
    ('MAR', 'regression imputation'): (126.22, 16.81, 0.574, 0.517), ('MAR', 'stochastic regression'): (126.29, 19.08, 0.507, 0.521),
    ('MNAR', 'complete cases'): (119.32, 14.43, 0.433, 0.340), ('MNAR', 'mean imputation'): (119.32, 12.06, 0.356, 0.230),
    ('MNAR', 'regression imputation'): (120.41, 12.58, 0.505, 0.340), ('MNAR', 'stochastic regression'): (120.37, 14.45, 0.437, 0.341)}
for cell, want in TABLE.items():
    med_ = allrun[cell].median()
    got = (rhu(med_['mean'], 2), rhu(med_['sd'], 2), rhu(med_['r'], 3), rhu(med_['slope'], 3))
    assert got == want, (cell, got, want)
print('page-number block passed')

print('\n== Blind spots, run (Data Wrangling revision, Dec 2026)')
# The mean-ratio check cannot see one unit slip: record one respondent's kilograms as pounds.
w_slip = w_self.copy()
i_slip = w_slip[okw].index[0]
w_slip[i_slip] = m.BMXWT[i_slip] * LB          # a kilogram figure entered as pounds, then converted
ratio_slip = w_slip[okw].mean() / m.BMXWT[okw].mean()
print('mean ratio with one slip %.4f (without %.4f)' % (ratio_slip, ratio_conv))
assert rhu(ratio_slip, 3) == rhu(ratio_conv, 3) == 0.991
# The loader's table hash cannot see a change in a cause column it does not cover.
alt = distdata.weekly_raw()
alt['Septicemia (A40-A41)'] = alt['Septicemia (A40-A41)'] + 1
d5 = pd.DataFrame({'state': alt['Jurisdiction of Occurrence'], 'year': alt['MMWR Year'].astype(int),
                   'week': alt['MMWR Week'].astype(int), 'allcause': alt['All  Cause'],
                   'cancer': alt['Malignant neoplasms (C00-C97)']}).sort_values(['state', 'year', 'week']).reset_index(drop=True)
same_hash = distdata._table_digest(d5) == distdata.WEEKLY_SHA
print('table hash unchanged after adding 1 to every septicemia count:', same_hash)
assert same_hash
print('blind-spot block passed')

print('\n== Fix round (Dec 2026): the fourth reading column, and a fifth comparison in the family')
four = ex.BPXSY4.notna()
print('adults without a reading in BPXSY1-3 who have BPXSY4:', int((ex.missing & four).sum()),
      '; kept adults with a BPXSY4 (not used):', int((~ex.missing & four).sum()))
assert int((ex.missing & four).sum()) == 3 and int((~ex.missing & four).sum()) == 451
ri_mn, cc_mn = allrun[('MNAR', 'regression imputation')]['mean'], allrun[('MNAR', 'complete cases')]['mean']
k5 = int(((ri_mn - TR['mean']).abs() < (cc_mn - TR['mean']).abs()).sum())
fam5 = dict(fam)
fam5['MNAR mean: regression imputation closer than complete cases'] = (k5, sign_test(k5, 30))
order5 = sorted(fam5, key=lambda x: fam5[x][1])
holm5, run_max = {}, 0.0
for i, name in enumerate(order5):
    run_max = max(run_max, min(1.0, (len(order5) - i) * fam5[name][1]))
    holm5[name] = run_max
for name in order5:
    print('%-62s %2d/30  p = %.3g  Holm %.3g' % (name, fam5[name][0], fam5[name][1], holm5[name]))
assert k5 == 30 and float(ri_mn.min()) > float(cc_mn.max())
assert max(holm5.values()) < 0.05 and rhu(holm5['MAR r: complete cases closer than stochastic'], 3) == 0.043
assert max(v for n_, v in holm5.items() if n_ != 'MAR r: complete cases closer than stochastic') < 1e-8
# The type check the page recommends fires on the text columns (pandas 2.2.3 here; under 3.1.1 the dtype is str,
# which a dtype == object test misses: checked in a scratch environment, not by this script).
num_check = {c: pd.api.types.is_numeric_dtype(plain[c]) for c in plain.columns[4:17]}
print('is_numeric_dtype false for', sum(not v for v in num_check.values()), 'of 13 count columns')
assert sum(not v for v in num_check.values()) == 12 and not num_check['All  Cause']
print('fix-round block passed')
