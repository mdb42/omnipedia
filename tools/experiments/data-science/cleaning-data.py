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
