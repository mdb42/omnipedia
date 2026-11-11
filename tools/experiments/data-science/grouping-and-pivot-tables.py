"""Numbers for /library/grouping-and-pivot-tables.

Data: the 5,247 adults (18 and over) examined in NHANES 2017-2018 with at least one systolic
reading, as built by the Applied Statistics helper descdata.nhanes_describe() (sex, age, race
and Hispanic origin, systolic and diastolic pressure, body measurements, self-rated health),
with the usual-place-of-care question HUQ030 (HUQ_J) attached for the reversal.
Split-apply-combine with groupby, frequency and contingency tables, pivot tables, a reversal
between crude and age-specific means, direct age standardization, group-wise transforms and
one regression per group. Deterministic (no randomness).
Writes data/grouping-and-pivot-tables.json.

Run: python tools/experiments/data-science/grouping-and-pivot-tables.py
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsdata as ds  # noqa: E402

ds._statdata()
import descdata as dd  # noqa: E402

SLUG = 'grouping-and-pivot-tables'
out = {}
a = dd.nhanes_describe()
a['sex'] = a.sex.map({1: 'Men', 2: 'Women'})
a['age_group'] = pd.cut(a.age, [17, 39, 59, 80], labels=['18-39', '40-59', '60+'])
a['race_name'] = a.race.map(dd.RACE)
N = len(a)
print('adults', N, 'mean sbp %.2f' % a.sbp.mean())
out['N'] = N
out['overall_sbp'] = round(a.sbp.mean(), 2)

print('\n=== Split-apply-combine on nine adults (first three of each age group) ===')
toy = a.groupby('age_group', observed=True).head(3)[['age', 'age_group', 'sbp']]
toy = toy.sort_values(['age_group'], kind='stable').reset_index()
print(toy.round(2).to_string())
tm = toy.groupby('age_group', observed=True).sbp.mean()
print(tm.round(2).to_dict())
out['toy'] = dict(rows=[dict(i=int(r['index']) + 1, age=int(r.age), g=str(r.age_group), sbp=round(r.sbp, 2))
                        for _, r in toy.iterrows()], means={str(k): round(v, 2) for k, v in tm.items()})

print('\n=== groupby: several statistics by age group ===')
g = a.groupby('age_group', observed=True).sbp.agg(['size', 'mean', 'std', 'median'])
print(g.round(2).to_string())
out['by_age'] = {str(k): dict(n=int(r['size']), mean=round(r['mean'], 2), sd=round(r['std'], 2), median=round(r['median'], 2))
                 for k, r in g.iterrows()}

print('\n=== size versus count ===')
sc = a.groupby('sex')[['sbp', 'dbp', 'bmi']].agg(['size', 'count'])
print(sc.to_string())
out['size_count'] = {s: dict(size=int(sc.loc[s, ('bmi', 'size')]), bmi=int(sc.loc[s, ('bmi', 'count')]),
                             dbp=int(sc.loc[s, ('dbp', 'count')])) for s in ['Men', 'Women']}
print('mean bmi by sex', a.groupby('sex').bmi.mean().round(2).to_dict())

print('\n=== Missing group keys: self-rated health ===')
h = a.groupby('health', dropna=False).sbp.agg(['size', 'mean'])
print(h.round(1).to_string())
print('dropna=True groups total', int(a.groupby('health').size().sum()))
out['health'] = dict(missing=int(a.health.isna().sum()), with_key=int(a.groupby('health').size().sum()))

print('\n=== Pivot table: mean sbp by sex and age group, with margins ===')
pt = a.pivot_table(values='sbp', index='sex', columns='age_group', aggfunc='mean', margins=True, observed=True)
print(pt.round(2).to_string())
cnt = pd.crosstab(a.sex, a.age_group, margins=True)
print(cnt.to_string())
out['pivot'] = {str(i): {str(c): round(v, 2) for c, v in row.items()} for i, row in pt.iterrows()}
out['pivot_n'] = {str(i): {str(c): int(v) for c, v in row.items()} for i, row in cnt.iterrows()}
same = a.groupby(['sex', 'age_group'], observed=True).sbp.mean().unstack()
print('groupby + unstack equals pivot_table body:', bool(np.allclose(same.to_numpy(), pt.iloc[:2, :3].to_numpy())))
mean_of_means = pt.loc['All', ['18-39', '40-59', '60+']].mean()
print('unweighted mean of the three age-group means: %.2f (All column %.2f)' % (mean_of_means, pt.loc['All', 'All']))
out['mean_of_means'] = round(mean_of_means, 2)

print('\n=== Contingency table: blood pressure category by age group ===')
bp = a[a.dbp.notna()].copy()
bp['bp_cat'] = pd.Categorical.from_codes(dd.bp_category(bp.sbp.to_numpy(), bp.dbp.to_numpy()).astype(int), categories=dd.BPCAT)
ct = pd.crosstab(bp.age_group, bp.bp_cat, margins=True)
print(ct.to_string())
pct = pd.crosstab(bp.age_group, bp.bp_cat, normalize='index') * 100
print(pct.round(1).to_string())
colpct = pd.crosstab(bp.age_group, bp.bp_cat, normalize='columns') * 100
print(colpct.round(1).to_string())
out['bp_n'] = len(bp)
out['bp_counts'] = {str(i): {str(c): int(v) for c, v in row.items()} for i, row in ct.iterrows()}
out['bp_pct'] = {str(i): {str(c): round(v, 1) for c, v in row.items()} for i, row in pct.iterrows()}
out['bp_colpct'] = {str(i): {str(c): round(v, 1) for c, v in row.items()} for i, row in colpct.iterrows()}

print('\n=== A reversal: usual place of health care, crude and age-specific means ===')
# HUQ030 "Is there a place that you usually go when you are sick or need advice about your
# health?": 1 yes, 2 there is no place, 3 there is more than one place, 9 don't know.
# descdata.nhanes_describe() keeps no SEQN, so its rows are rebuilt in the same order to attach it.
sd = dd.sd
m = sd.read_xpt('BPX_J.xpt').merge(sd.read_xpt('DEMO_J.xpt')[['SEQN', 'RIDAGEYR']], on='SEQN')
m = m[m.RIDAGEYR >= 18]
m = m[m[['BPXSY1', 'BPXSY2', 'BPXSY3']].notna().any(axis=1)].reset_index(drop=True)
assert len(m) == N and np.array_equal(m.RIDAGEYR.to_numpy(), a.age.to_numpy())
a['care_code'] = m[['SEQN']].merge(sd.read_xpt('HUQ_J.xpt')[['SEQN', 'HUQ030']], on='SEQN', how='left').HUQ030.to_numpy()
print('HUQ030 among the adults', a.care_code.value_counts(dropna=False).sort_index().to_dict())
pair = a[a.care_code.isin([1, 2, 3])].copy()
pair['care'] = np.where(pair.care_code == 2, 'No usual place', 'Usual place')
crude = pair.groupby('care').sbp.mean()
spec = pair.pivot_table(values='sbp', index='care', columns='age_group', aggfunc='mean', observed=True)
n = pd.crosstab(pair.care, pair.age_group)
share = pd.crosstab(pair.care, pair.age_group, normalize='index')
age = pair.groupby('care').age.mean()
print('adults with an answer', len(pair))
print('crude', crude.round(2).to_dict())
print(spec.round(2).to_string())
print(n.to_string())
print(share.round(3).to_string())
print(age.round(1).to_dict())
std_w = a.age_group.value_counts(normalize=True).sort_index()
adj = (spec * std_w).sum(axis=1)
print('standard weights (all 5,247 adults):', std_w.round(4).to_dict())
print('age-standardized:', adj.round(2).to_dict())
out['reversal'] = dict(n_pair=len(pair), crude={k: round(v, 2) for k, v in crude.items()},
                       specific={i: {str(c): round(v, 2) for c, v in r.items()} for i, r in spec.iterrows()},
                       n={i: {str(c): int(v) for c, v in r.items()} for i, r in n.iterrows()},
                       share={i: {str(c): round(v, 3) for c, v in r.items()} for i, r in share.iterrows()},
                       mean_age={k: round(v, 1) for k, v in age.items()},
                       weights={str(k): round(v, 4) for k, v in std_w.items()},
                       adjusted={k: round(v, 2) for k, v in adj.items()})
print('\n=== transform: standardize within age group ===')
a['z_in_group'] = a.groupby('age_group', observed=True).sbp.transform(lambda s: (s - s.mean()) / s.std())
a['z_all'] = (a.sbp - a.sbp.mean()) / a.sbp.std()
ex = {}
for gname in ['18-39', '60+']:
    r = a[(a.age_group == gname) & (a.sbp.round(2) == 140.0)].iloc[0]
    ex[gname] = dict(sbp=140.0, z_group=round(r.z_in_group, 2), z_all=round(r.z_all, 2))
print(ex)
out['transform'] = ex
print('group means of z_in_group:', a.groupby('age_group', observed=True).z_in_group.mean().round(12).to_dict())

print('\n=== filter: self-rated health groups with at least 100 adults in every age group ===')
print(pd.crosstab(a.health, a.age_group).to_string())
keep = a.groupby('health').filter(lambda d: d.groupby('age_group', observed=True).size().min() >= 100)
print('groups kept', sorted(keep.health.unique()), 'rows', len(keep))
out['filter'] = dict(groups=[int(g) for g in sorted(keep.health.unique())], rows=len(keep),
                     poor_by_age={str(k): int(v) for k, v in a[a.health == 5].groupby('age_group', observed=True).size().items()})


print('\n=== apply: a regression line for each sex ===')


def line(d):
    b1, b0 = np.polyfit(d.age, d.sbp, 1)
    return pd.Series({'n': len(d), 'intercept': b0, 'slope': b1})


fits = a.groupby('sex')[['age', 'sbp']].apply(line)
print(fits.round(3).to_string())
out['fits'] = {s: dict(n=int(r.n), b0=round(r.intercept, 2), b1=round(r.slope, 3)) for s, r in fits.iterrows()}
for s, r in fits.iterrows():
    print(s, 'predicted at 30: %.1f, at 70: %.1f' % (r.intercept + 30 * r.slope, r.intercept + 70 * r.slope))
out['fits_pred'] = {s: dict(at30=round(r.intercept + 30 * r.slope, 1), at70=round(r.intercept + 70 * r.slope, 1))
                    for s, r in fits.iterrows()}

ds.save(SLUG, ds.jsonable(out))
