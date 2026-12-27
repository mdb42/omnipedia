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
# stronger: HUQ010 attached by SEQN through the rebuilt rows equals the loader's own health column (joined by SEQN)
_h = pd.Series(m[['SEQN']].merge(sd.read_xpt('HUQ_J.xpt')[['SEQN', 'HUQ010']], on='SEQN', how='left').HUQ010.to_numpy())
assert np.array_equal(_h.where(_h.isin([1, 2, 3, 4, 5])).to_numpy(), a.health.to_numpy(), equal_nan=True)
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

print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rhu(x, nd):
    """Round half up from the exact binary value of x."""
    return float(Decimal(float(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


print('pandas', pd.__version__, 'numpy', np.__version__)
G = ['18-39', '40-59', '60+']

print('\n-- Body: where the two regression lines cross --')
f = fits
cross = (f.loc['Men', 'intercept'] - f.loc['Women', 'intercept']) / (f.loc['Women', 'slope'] - f.loc['Men', 'slope'])
print('lines cross at age %.1f' % cross)
assert rhu(cross, 0) == 55

print('\n-- Body: margins are size-weighted means of the cells --')
cells = pt.loc[['Men', 'Women'], G].to_numpy(); ns = cnt.loc[['Men', 'Women'], G].to_numpy()
col_all = [math.fsum(ns[:, j] * cells[:, j]) / ns[:, j].sum() for j in range(3)]
assert all(abs(col_all[j] - pt.loc['All', G[j]]) < 1e-9 for j in range(3))
corner = math.fsum((ns * cells).ravel()) / ns.sum()
assert abs(corner - pt.loc['All', 'All']) < 1e-9 and rhu(corner, 2) == 126.36

print('\n-- Worked problem 1: splitting the crude difference (Kitagawa) --')
ybar = spec.loc[:, G].to_numpy()          # rows: No usual place, Usual place
wsh = share.loc[spec.index, G].to_numpy()
crude_d = crude['No usual place'] - crude['Usual place']
comp_part = math.fsum((wsh[0] - wsh[1]) * (ybar[0] + ybar[1]) / 2)
rate_part = math.fsum((ybar[0] - ybar[1]) * (wsh[0] + wsh[1]) / 2)
print('crude difference %.3f = composition %.3f + within-age %.3f' % (crude_d, comp_part, rate_part))
assert abs(crude_d - (comp_part + rate_part)) < 1e-9
wp1 = dict(crude=rhu(crude_d, 2), comp=rhu(comp_part, 2), rate=rhu(rate_part, 2))
print(wp1)

# other exact splits: weights alpha on group 1's means; composition is linear in alpha
ends = {}
for a in (0.0, 1.0):
    c = math.fsum((wsh[0] - wsh[1]) * (a * ybar[0] + (1 - a) * ybar[1]))
    r = math.fsum((ybar[0] - ybar[1]) * ((1 - a) * wsh[0] + a * wsh[1]))
    assert abs(c + r - crude_d) < 1e-9
    ends[a] = (rhu(c, 2), rhu(r, 2))
    ends1 = ends1 if 'ends1' in dir() else {}
    ends1[a] = (rhu(c, 1), rhu(r, 1))
print('alpha = 0 and 1 splits:', ends)

print('\n-- Worked problem 2: every standard gives the same sign --')
d = ybar[0] - ybar[1]
print('age-specific differences', [rhu(v, 2) for v in d])
assert (d > 0).all()
alt = {}
for name, wts in [('all adults', std_w.to_numpy()), ('no usual place', wsh[0]), ('usual place', wsh[1])]:
    alt[name] = rhu(math.fsum(wts * d), 2)
print('standardized difference under each standard', alt)
# the difference under any standard lies between the smallest and largest age-specific difference
assert all(min(d) <= v <= max(d) for v in alt.values())

print('\n-- Worked problem 3: is each age-specific gap larger than noise? (Welch) --')
wel = {}
for g in G:
    a1 = pair[(pair.care == 'No usual place') & (pair.age_group == g)].sbp.to_numpy()
    a2 = pair[(pair.care == 'Usual place') & (pair.age_group == g)].sbp.to_numpy()
    v1, v2 = a1.var(ddof=1) / len(a1), a2.var(ddof=1) / len(a2)
    t = (a1.mean() - a2.mean()) / math.sqrt(v1 + v2)
    df = (v1 + v2) ** 2 / (v1 ** 2 / (len(a1) - 1) + v2 ** 2 / (len(a2) - 1))
    try:
        from scipy import stats
        p = 2 * stats.t.sf(abs(t), df)
    except ImportError:
        p = None
    wel[g] = dict(n1=len(a1), n2=len(a2), sd1=rhu(a1.std(ddof=1), 2), sd2=rhu(a2.std(ddof=1), 2),
                  diff=rhu(a1.mean() - a2.mean(), 2), se=rhu(math.sqrt(v1 + v2), 2), t=rhu(t, 2), df=rhu(df, 0),
                  p=None if p is None else rhu(p, 4))
    print(g, wel[g])
assert (rhu(crude_d, 1), rhu(comp_part, 1), rhu(rate_part, 1)) == (-4.2, -7.0, 2.8)
assert [rhu(v, 2) for v in d] == [1.8, 1.11, 6.07]
assert alt == {'all adults': 3.16, 'no usual place': 2.24, 'usual place': 3.37}
exp = {'18-39': (578, 1167, 13.47, 12.5, 0.67, 2.69, 1078), '40-59': (267, 1311, 21.38, 17.93, 1.4, 0.79, 346),
       '60+': (147, 1776, 23.91, 20.71, 2.03, 2.99, 165)}
for g, (n1, n2, s1, s2, se, t, df) in exp.items():
    r = wel[g]
    assert (r['n1'], r['n2'], r['sd1'], r['sd2'], r['se'], r['t'], r['df']) == (n1, n2, s1, s2, se, t, df)
if wel['18-39']['p'] is not None:
    assert (wel['18-39']['p'], wel['40-59']['p'], wel['60+']['p']) == (0.0074, 0.4295, 0.0032)
assert ends == {0.0: (-6.43, 2.24), 1.0: (-7.55, 3.37)}
print(ends1)
assert ends1 == {0.0: (-6.4, 2.2), 1.0: (-7.6, 3.4)}
print('review checks passed')

print('\n== Revision (Dec 2026): silent failures, their checks, and the page numbers asserted')
# (the review block above reuses the name `a` as a loop variable, so the adults are rebuilt here)
A = dd.nhanes_describe()
A['sex'] = A.sex.map({1: 'Men', 2: 'Women'})
A['age_group'] = pd.cut(A.age, [17, 39, 59, 80], labels=G)
assert len(A) == N
P = lambda x, nd: rhu(x, nd)  # noqa: E731
g = A.groupby('age_group', observed=True).sbp.agg(['size', 'mean', 'std', 'median'])  # `g` was reused above too

print('\n-- Page numbers from the blocks above, rounded as printed on the page --')
assert P(A.sbp.mean(), 2) == 126.36
assert {k: (int(r['size']), P(r['mean'], 2), P(r['std'], 2), P(r['median'], 2)) for k, r in g.iterrows()} == {
    '18-39': (1745, 114.83, 12.85, 113.33), '40-59': (1579, 126.32, 18.56, 124.0), '60+': (1923, 136.85, 21.03, 134.0)}
assert all(r['median'] < r['mean'] for _, r in g.iterrows())
assert {s: (int(sc.loc[s, ('bmi', 'size')]), int(sc.loc[s, ('dbp', 'count')]), int(sc.loc[s, ('bmi', 'count')]))
        for s in ['Men', 'Women']} == {'Men': (2547, 2541, 2512), 'Women': (2700, 2691, 2664)}
assert (sc[('sbp', 'count')] == sc[('sbp', 'size')]).all()
bmi_mean = A.groupby('sex').bmi.mean()
assert (P(bmi_mean['Men'], 2), P(bmi_mean['Women'], 2)) == (29.25, 30.07)
assert P(h.loc[h.index.isna(), 'mean'].iloc[0], 1) == 105.3 and int(h.loc[h.index.isna(), 'size'].iloc[0]) == 5
assert {i: [P(pt.loc[i, c], 2) for c in G + ['All']] for i in ['Men', 'Women', 'All']} == {
    'Men': [119.31, 126.49, 134.93, 127.41], 'Women': [110.83, 126.18, 138.85, 125.37], 'All': [114.83, 126.32, 136.85, 126.36]}
assert (P(pt.loc['Men', '18-39'] - pt.loc['Women', '18-39'], 1), P(pt.loc['Men', '60+'] - pt.loc['Women', '60+'], 1)) == (8.5, -3.9)
assert P(mean_of_means, 2) == 126.0
assert cnt.loc[['Men', 'Women'], G].to_numpy().tolist() == [[824, 743, 980], [921, 836, 943]]
assert bool(np.allclose(same.to_numpy(), pt.iloc[:2, :3].to_numpy()))
assert len(bp) == 5232 and ct.to_numpy().tolist() == [[1142, 234, 267, 99, 1742], [568, 229, 409, 372, 1578],
                                                       [382, 352, 419, 759, 1912], [2092, 815, 1095, 1230, 5232]]
assert [[P(v, 1) for v in row] for row in pct.to_numpy()] == [[65.6, 13.4, 15.3, 5.7], [36.0, 14.5, 25.9, 23.6], [20.0, 18.4, 21.9, 39.7]]
assert (P(colpct.loc['60+', 'Stage 2'], 1), P(colpct.loc['18-39', 'Stage 2'], 1)) == (61.7, 8.0)
assert {k: P(v, 2) for k, v in crude.items()} == {'No usual place': 122.97, 'Usual place': 127.16}
assert P(crude['Usual place'] - crude['No usual place'], 1) == 4.2
assert [[P(v, 2) for v in spec.loc[i, G]] for i in spec.index] == [[116.03, 127.26, 142.46], [114.24, 126.15, 136.38]]
assert [P(v, 1) for v in d] == [1.8, 1.1, 6.1]
assert n.loc[:, G].to_numpy().tolist() == [[578, 267, 147], [1167, 1311, 1776]]
assert int((pair.care == 'No usual place').sum()) == 992 and int((pair.care == 'Usual place').sum()) == 4254 and len(pair) == 5246
assert [[P(100 * v, 1) for v in share.loc[i, G]] for i in share.index] == [[58.3, 26.9, 14.8], [27.4, 30.8, 41.7]]
assert {k: P(v, 1) for k, v in age.items()} == {'No usual place': 39.0, 'Usual place': 52.4}
assert [P(100 * v, 2) for v in std_w.loc[G]] == [33.26, 30.09, 36.65]
assert {k: P(v, 2) for k, v in adj.items()} == {'No usual place': 129.1, 'Usual place': 125.94}
assert P(adj['No usual place'] - adj['Usual place'], 1) == 3.2
assert ex == {'18-39': dict(sbp=140.0, z_group=1.96, z_all=0.68), '60+': dict(sbp=140.0, z_group=0.15, z_all=0.68)}
assert len(keep) == 5033 and sorted(int(v) for v in keep.health.unique()) == [1, 2, 3, 4]
assert int(((A.health == 5) & (A.age_group == '18-39')).sum()) == 32
assert {s: (P(r.intercept, 2), P(r.slope, 3)) for s, r in fits.iterrows()} == {'Men': (108.58, 0.374), 'Women': (92.06, 0.673)}
assert {s: (P(r.intercept + 30 * r.slope, 1), P(r.intercept + 70 * r.slope, 1)) for s, r in fits.iterrows()} == {
    'Men': (119.8, 134.8), 'Women': (112.3, 139.2)}
assert P(fits.loc['Women', 'slope'] / fits.loc['Men', 'slope'], 2) == 1.8
assert [(r['g'], r['sbp']) for r in out['toy']['rows']] == [('18-39', 111.33), ('18-39', 113.33), ('18-39', 118.67),
    ('40-59', 101.33), ('40-59', 164.0), ('40-59', 131.33), ('60+', 202.0), ('60+', 141.0), ('60+', 118.67)]
assert {k: P(v, 2) for k, v in tm.items()} == {'18-39': 114.44, '40-59': 132.22, '60+': 153.89}
assert (int(A[A.age_group == '60+'].age.min()), int(A[A.age_group == '60+'].age.max())) == (60, 80)
assert int((A.age < 18).sum()) == 0 and int(A.age_group.isna().sum()) == 0
assert int((a_care := m[['SEQN']].merge(sd.read_xpt('HUQ_J.xpt')[['SEQN', 'HUQ030']], on='SEQN', how='left').HUQ030).eq(9).sum()) == 1
print('page numbers asserted')

print('\n-- Failure 1: refusal codes as groups; check: the codes against the codebook (HUQ_J, HUQ010) --')
# HUQ010 codes in the codebook: 1-5 excellent to poor, 7 refused, 9 don't know. descdata sets 7 and 9 to missing.
raw = m[['SEQN']].merge(sd.read_xpt('HUQ_J.xpt')[['SEQN', 'HUQ010']], on='SEQN', how='left').HUQ010.to_numpy()
A['health_raw'] = raw
freq = A.health_raw.value_counts(dropna=False).sort_index()
print(freq.to_dict())
assert freq.to_dict() == {1.0: 603, 2.0: 1376, 3.0: 1959, 4.0: 1095, 5.0: 209, 7.0: 3, 9.0: 2}
rg = A.groupby('health_raw').sbp.agg(['size', 'mean'])
print(rg.round(2).to_string())
assert len(rg) == 7 and (P(rg.loc[7.0, 'mean'], 2), P(rg.loc[9.0, 'mean'], 2)) == (106.89, 103.0)
stray = sorted(set(A.health_raw.dropna().unique()) - {1, 2, 3, 4, 5})
print('codes outside the five ratings:', stray)
assert stray == [7.0, 9.0]                       # the check fires on the raw column
assert set(A.health.dropna().unique()) <= {1, 2, 3, 4, 5}   # and passes once 7 and 9 are set to missing

print('\n-- Failure 2: groupby drops missing keys; check: group sizes against the row count --')
tot = int(A.groupby('health').size().sum())
print('groups total', tot, 'rows', len(A))
assert tot == 5242 and tot != len(A)             # the check fires
assert int(A.groupby('health', dropna=False).size().sum()) == len(A)

print('\n-- Failure 3: a margin row summed with its parts; check: totals against the row count --')
col_total = int(ct['All'].sum())
print('sum of the All column', col_total, 'adults', len(bp))
assert col_total == 10464 == 2 * len(bp)         # the check fires
assert int(ct.to_numpy().sum()) == 20928 == 4 * len(bp)   # every cell, margins included
assert int(ct.loc['All', 'All']) == len(bp) and int(ct.drop(index='All', columns='All').to_numpy().sum()) == len(bp)

print('\n-- Failure 4: averaging cell means; check: the margin against the mean over all rows --')
assert P(mean_of_means, 2) == 126.0 and P(A.sbp.mean(), 2) == 126.36 and abs(A.sbp.mean() - pt.loc['All', 'All']) < 1e-9

print('\n-- What three age bands cannot see: age within the bands, and six narrower bands --')
pair_age = pair.pivot_table(values='age', index='care', columns='age_group', aggfunc='mean', observed=True)
print(pair_age.round(2).to_string())
assert [[P(v, 2) for v in pair_age.loc[i, G]] for i in pair_age.index] == [[27.35, 49.19, 66.41], [28.35, 49.96, 70.0]]
assert (pair_age.loc['No usual place', G] < pair_age.loc['Usual place', G]).all()
print('adults recorded at age 80 (80 and over):', int((A.age == 80).sum()))
assert int((A.age == 80).sum()) == 350
fine = pd.cut(pair.age, [17, 29, 39, 49, 59, 69, 80])
sp6 = pair.pivot_table(values='sbp', index='care', columns=fine, aggfunc='mean', observed=True)
n6 = pd.crosstab(pair.care, fine)
d6 = (sp6.loc['No usual place'] - sp6.loc['Usual place']).to_numpy()
print('six-band differences', [P(v, 2) for v in d6], 'smallest cell', int(n6.to_numpy().min()))
assert int((d6 > 0).sum()) == 6 and (P(d6.min(), 2), P(d6.max(), 2)) == (0.98, 8.31) and int(n6.to_numpy().min()) == 39

print('\n-- Worked problem 3: Holm within the family of three Welch tests, and a design-effect reading --')
if wel['18-39']['p'] is not None:
    from scipy import stats
    raw_p = {}
    tvals = {}
    for gname in G:
        a1 = pair[(pair.care == 'No usual place') & (pair.age_group == gname)].sbp.to_numpy()
        a2 = pair[(pair.care == 'Usual place') & (pair.age_group == gname)].sbp.to_numpy()
        r = stats.ttest_ind(a1, a2, equal_var=False)
        raw_p[gname], tvals[gname] = float(r.pvalue), float(r.statistic)
        assert abs(r.statistic - (a1.mean() - a2.mean()) / math.sqrt(a1.var(ddof=1) / len(a1) + a2.var(ddof=1) / len(a2))) < 1e-9
    order = sorted(G, key=lambda k: raw_p[k])
    holm, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(G) - i) * raw_p[k]))
        holm[k] = run
    print('raw', {k: round(v, 5) for k, v in raw_p.items()}, 'Holm', {k: round(v, 5) for k, v in holm.items()})
    assert {k: P(v, 4) for k, v in holm.items()} == {'18-39': 0.0147, '40-59': 0.4295, '60+': 0.0097}
    assert P(raw_p['40-59'], 2) == 0.43 and P(holm['40-59'], 2) == 0.43
    deff = 2.33   # Kish's weighting design effect for 5,182 NHANES adults, from the survey-weights page
    infl = math.sqrt(deff)
    td = {k: tvals[k] / infl for k in G}
    pd_ = {k: 2 * stats.t.sf(abs(td[k]), wel[k]['df']) for k in G}
    print('se factor %.3f' % infl, 't / sqrt(deff)', {k: round(v, 3) for k, v in td.items()},
          'p', {k: round(v, 4) for k, v in pd_.items()})
    assert P(infl, 2) == 1.53 and (P(td['18-39'], 2), P(td['60+'], 2)) == (1.76, 1.96)
    assert (P(pd_['18-39'], 2), P(pd_['60+'], 2)) == (0.08, 0.05)

print('\n-- Fix round: N, and the design effect measured for mean systolic pressure on the survey-weights page --')
assert N == 5247
if wel['18-39']['p'] is not None:
    infl345 = math.sqrt(3.45)
    td345 = {k: tvals[k] / infl345 for k in G}
    p345 = {k: 2 * stats.t.sf(abs(td345[k]), wel[k]['df']) for k in G}
    print('t / sqrt(3.45)', {k: round(v, 3) for k, v in td345.items()}, 'p', {k: round(float(v), 4) for k, v in p345.items()})
    assert (P(td345['18-39'], 2), P(td345['60+'], 2)) == (1.45, 1.61)
    assert (P(p345['18-39'], 2), P(p345['60+'], 2)) == (0.15, 0.11)
print('revision checks passed')
