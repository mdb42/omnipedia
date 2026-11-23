"""Numbers for the Library article "Summarizing Data with pandas" (descriptive-statistics).

Data: the 5,533 NHANES 2017-2018 examined adults of exploredata.adults() (blood pressure, body
measures, laboratory values, smoking, prescription counts); for weighted summaries, the 5,182
eligible adults with examination weights from psdata.survey_persons().
Prints: describe() of chosen columns; the categorical describe; divisors of the standard
deviation in pandas, NumPy, scipy and the statistics module; quantile methods on ten values
and on the full column; skewness and kurtosis in pandas and scipy, on the full column and on
small samples (30 seeds); mode; missing-value rules (skipna, min_count, count); pairwise
deletion in corr; grouped summaries; weighted mean and median; z-scores.
Run with the system Python; versions are printed.
"""
import statistics
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exploredata  # noqa: E402
import psdata as ps  # noqa: E402
import dsdata  # noqa: E402

print('numpy', np.__version__, 'pandas', pd.__version__, 'scipy', scipy.__version__)
pd.set_option('display.width', 160)
out = {}
a = exploredata.adults()
print('rows', len(a))

print('== describe')
cols = ['sbp', 'bmi', 'hba1c', 'crp', 'n_rx']
print(a[cols].describe().round(2).to_string())
print(a[['sbp']].describe(percentiles=[0.05, 0.5, 0.95]).round(2).T.to_string())
print('default describe of the whole table: columns', list(a.describe().columns))
print('bool columns', list(a.select_dtypes('bool').columns), 'object', list(a.select_dtypes('object').columns))
print(a.smoking.describe().to_string())
print('smoking value_counts (dropna=False):', a.smoking.value_counts(dropna=False).to_dict())
print('smoking normalize:', a.smoking.value_counts(normalize=True).round(4).to_dict())
print('share below CRP detection limit (mean of a bool column)', round(a.crp_below.mean(), 4),
      'counted over', int(a.crp.notna().sum()), 'with CRP; crp_below rows', len(a.crp_below))
print('share below limit among those with CRP', round(a.crp_below[a.crp.notna()].mean(), 4))

print('== standard deviation divisors (systolic)')
s = a.sbp.dropna()
x = s.to_numpy()
print('n', len(x))
print('pandas std', round(s.std(), 4), ' numpy std', round(x.std(), 4), ' numpy ddof=1', round(x.std(ddof=1), 4))
print('statistics.stdev', round(statistics.stdev(x), 4), ' pstdev', round(statistics.pstdev(x), 4))
d = stats.describe(x)
print('scipy.stats.describe variance', round(d.variance, 4), ' sqrt', round(np.sqrt(d.variance), 4))
print('scipy.stats.sem', round(stats.sem(x), 4), ' pandas sem', round(s.sem(), 4))
print('mean absolute deviation from the mean', round(np.mean(np.abs(x - x.mean())), 4), ' RMS deviation (ddof=0)', round(x.std(), 4))
small = s.iloc[:5]
print('first five', small.round(2).tolist(), 'pandas std', round(small.std(), 4), 'numpy std', round(small.to_numpy().std(), 4),
      'ratio', round(small.std() / small.to_numpy().std(), 4), 'sqrt(5/4)', round(np.sqrt(5 / 4), 4))
z_scipy = stats.zscore(x)
z_pd = (s - s.mean()) / s.std()
print('max |zscore scipy - pandas z|', float(np.max(np.abs(z_scipy - z_pd.to_numpy()))))
print('z of 180 mm Hg: pandas', round((180 - s.mean()) / s.std(), 4), 'ddof=0', round((180 - s.mean()) / x.std(), 4))
zs5 = stats.zscore(small.to_numpy())
zp5 = ((small - small.mean()) / small.std()).to_numpy()
print('five values: scipy zscore', np.round(zs5, 3).tolist(), 'pandas', np.round(zp5, 3).tolist())

print('== quantiles')
rng = np.random.default_rng(7)
ten = np.sort(rng.choice(x, 10, replace=False))
print('ten systolic values (seed 7)', np.round(ten, 2).tolist())
methods = ['inverted_cdf', 'averaged_inverted_cdf', 'closest_observation', 'interpolated_inverted_cdf',
           'hazen', 'weibull', 'linear', 'median_unbiased', 'normal_unbiased']
qtab = {}
for m in methods:
    q = np.quantile(ten, [0.25, 0.75], method=m)
    qtab[m] = q.tolist()
    print(f'  {m:26s} Q1 {q[0]:.3f} Q3 {q[1]:.3f} IQR {q[1] - q[0]:.3f}')
st = pd.Series(ten)
for interp in ['linear', 'lower', 'higher', 'midpoint', 'nearest']:
    print('  pandas interpolation', interp, st.quantile([0.25, 0.75], interpolation=interp).round(3).tolist())
print('statistics.quantiles default (exclusive)', [round(v, 3) for v in statistics.quantiles(ten, n=4)],
      'inclusive', [round(v, 3) for v in statistics.quantiles(ten, n=4, method='inclusive')])
full = {m: np.quantile(x, [0.25, 0.75], method=m) for m in methods}
spread = np.ptp(np.array(list(full.values())), axis=0)
print('full column: Q1 range across methods', round(spread[0], 3), 'Q3 range', round(spread[1], 3),
      'linear', full['linear'].round(3).tolist())
out['quantiles'] = {'ten': ten.tolist(), 'q': qtab}

print('== skewness and kurtosis')
for col in ['sbp', 'crp']:
    v = a[col].dropna()
    print(col, 'n', len(v), 'pandas skew', round(v.skew(), 4), 'scipy skew', round(stats.skew(v), 4),
          'scipy bias=False', round(stats.skew(v, bias=False), 4))
    print(col, 'pandas kurt', round(v.kurt(), 4), 'scipy kurtosis', round(stats.kurtosis(v), 4),
          'scipy bias=False', round(stats.kurtosis(v, bias=False), 4),
          'scipy fisher=False', round(stats.kurtosis(v, fisher=False), 4))
pop_skew = stats.skew(x)
res = {10: [], 30: []}
for seed in ps.SEEDS:
    rg = np.random.default_rng(seed)
    for n in res:
        g1, G1 = [], []
        for _ in range(2000):
            smp = rg.choice(x, n, replace=False)
            g1.append(stats.skew(smp))
            G1.append(stats.skew(smp, bias=False))
        res[n].append((np.mean(g1), np.mean(G1)))
for n, v in res.items():
    v = np.array(v)
    print(f'sbp skewness, samples of {n}: mean of scipy default {ps.fmt(ps.median_iqr(v[:, 0]))}, '
          f'mean of pandas-style {ps.fmt(ps.median_iqr(v[:, 1]))}; column skewness {pop_skew:.4f}')

print('== mode and distinct values')
print('sbp mode', s.mode().round(2).tolist(), 'count', int((s == s.mode().iloc[0]).sum()),
      'distinct', s.nunique())
print('age mode', a.age.mode().tolist(), 'count', int((a.age == a.age.mode().iloc[0]).sum()))
print('race mode (codes)', a.race.mode().tolist())

print('== missing values')
print('rows', len(a), 'sbp count', int(a.sbp.count()), 'waist count', int(a.waist.count()))
empty = a.loc[a.age > 200, 'sbp']
print('sum over no rows', empty.sum(), 'with min_count=1', empty.sum(min_count=1), 'mean', empty.mean())
allnan = pd.Series([np.nan, np.nan])
print('sum of all-NaN', allnan.sum(), 'min_count=1', allnan.sum(min_count=1))
print('skipna=False mean of waist', a.waist.mean(skipna=False), 'default', round(a.waist.mean(), 2))
print('numpy mean of waist array', np.mean(a.waist.to_numpy()), 'nanmean', round(np.nanmean(a.waist.to_numpy()), 2))

print('== correlation and pairwise deletion')
cc = ['sbp', 'hba1c', 'cadmium', 'crp']
pair_n = a[cc].notna().astype(int).T @ a[cc].notna().astype(int)
print(pair_n.to_string())
pw = a[cc].corr()
cca = a[cc].dropna()
print('complete cases', len(cca))
print('pairwise pearson\n', pw.round(4).to_string())
print('complete-case pearson\n', cca.corr().round(4).to_string())
print('spearman pairwise\n', a[cc].corr(method='spearman').round(4).to_string())
print('min_periods: corr(min_periods=5000)\n', a[cc].corr(min_periods=5000).round(4).to_string())
mixed = a[['sbp', 'smoking']]
try:
    mixed.corr()
    print('corr on mixed columns: no error')
except Exception as e:
    print('corr on mixed columns raises', type(e).__name__)
print('numeric_only corr cols', list(mixed.corr(numeric_only=True).columns))

print('== grouped summaries')
a['sexl'] = a.sex.map({1: 'men', 2: 'women'})
print(a.groupby('sexl').sbp.describe().round(2).to_string())
g = a.groupby('smoking', dropna=False).agg(n=('seqn', 'size'), cd_n=('cadmium', 'count'),
                                           cd_median=('cadmium', 'median'), cd_mean=('cadmium', 'mean'),
                                           cd_q90=('cadmium', lambda v: v.quantile(0.9)))
print(g.round(3).to_string())
print('groupby quantile', a.groupby('sexl').sbp.quantile([0.25, 0.75]).round(2).to_dict())

print('== weighted summaries')
P = ps.survey_persons()
E = P[P.elig]
w = E.w.to_numpy()
sb = E.sbp.to_numpy()
print('eligible', len(E), 'unweighted mean', round(sb.mean(), 2), 'weighted mean (np.average)', round(np.average(sb, weights=w), 2))
print('unweighted median', round(np.median(sb), 2),
      'weighted median', round(float(np.quantile(sb, 0.5, weights=w, method='inverted_cdf')), 2))
o = np.argsort(sb)
cw = np.cumsum(w[o]) / w.sum()
print('weighted median by hand', round(float(sb[o][np.searchsorted(cw, 0.5)]), 2))
wq = np.quantile(sb, [0.25, 0.75], weights=w, method='inverted_cdf')
print('weighted quartiles', np.round(wq, 2).tolist(), 'unweighted (inverted_cdf)',
      np.round(np.quantile(sb, [0.25, 0.75], method='inverted_cdf'), 2).tolist())
wv = np.average((sb - np.average(sb, weights=w)) ** 2, weights=w)
print('weighted SD (population form)', round(np.sqrt(wv), 2), 'unweighted SD', round(sb.std(ddof=1), 2))
try:
    np.quantile(sb, 0.5, weights=w)
except Exception as e:
    print('np.quantile with weights and the default method raises', type(e).__name__, str(e)[:80])

dsdata.save('descriptive-statistics', dsdata.jsonable(out))

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402
import math  # noqa: E402


def rhu(v, nd):
    """Round half up from the exact decimal value of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Problem 1: type 7 gives the narrowest IQR among the interpolating types 4 to 9
# Positions h (1-based) of the p-quantile, Hyndman and Fan (1996): h = (n + 1 - a - b) p + a
ab = {4: (0, 1), 5: (Fraction(1, 2), Fraction(1, 2)), 6: (0, 0), 7: (1, 1),
      8: (Fraction(1, 3), Fraction(1, 3)), 9: (Fraction(3, 8), Fraction(3, 8))}
n10 = 10
pos = {t: (n10 + 1 - a - b) * Fraction(1, 4) + a for t, (a, b) in ab.items()}
print('P1: Q1 positions for n = 10:', {t: float(v) for t, v in pos.items()})
assert [float(pos[t]) for t in range(4, 10)] == [2.5, 3.0, 2.75, 3.25, 35 / 12, 2.9375]
# symmetric types (a = b): h = (n + 1 - 2a) p + a, so h7 - h_a = (1 - a)(1 - 2p), >= 0 for p <= 1/2
for t, (a, b) in ab.items():
    if a != b:
        continue
    for pq in (Fraction(1, 4), Fraction(1, 10), Fraction(49, 100), Fraction(3, 4)):
        h7 = (n10 - 1) * pq + 1
        ht = (n10 + 1 - 2 * a) * pq + a
        assert h7 - ht == (1 - a) * (1 - 2 * pq)
mapping = {4: 'interpolated_inverted_cdf', 5: 'hazen', 6: 'weibull', 7: 'linear',
           8: 'median_unbiased', 9: 'normal_unbiased'}
for t, mth in mapping.items():
    hq = float(pos[t])
    k = int(np.floor(hq))
    byhand = ten[k - 1] + (hq - k) * (ten[k] - ten[k - 1])
    assert abs(byhand - np.quantile(ten, 0.25, method=mth)) < 1e-9
assert rhu(np.quantile(ten, 0.25, method='linear'), 3) == 133.833
rg = np.random.default_rng(2026)
viol = t4wider = 0
for _ in range(2000):
    nn = int(rg.integers(4, 40))
    smp = rg.choice(x, nn, replace=False)
    order = ['weibull', 'median_unbiased', 'normal_unbiased', 'hazen', 'linear']  # a = 0, 1/3, 3/8, 1/2, 1
    iq = [np.subtract(*np.quantile(smp, [0.75, 0.25], method=m)) for m in order]
    viol += any(iq[j + 1] > iq[j] + 1e-9 for j in range(4))
    t4wider += np.subtract(*np.quantile(smp, [0.75, 0.25], method='interpolated_inverted_cdf')) < iq[-1] - 1e-9
print('    IQR order 6 >= 8 >= 9 >= 5 >= 7 broken in', viol, 'of 2,000 random samples of 4 to 39 pressures;',
      'type 4 narrower than type 7 in', t4wider)
assert viol == 0 and t4wider > 0
# types 1 to 3 have no such ordering: n = 8, gap = 0.25 (x7 - x6) - 0.75 (x3 - x2)
eight = np.array([100.0, 110.0, 110.5, 120.0, 125.0, 130.0, 180.0, 190.0])
i1 = np.subtract(*np.quantile(eight, [0.75, 0.25], method='inverted_cdf'))
i7 = np.subtract(*np.quantile(eight, [0.75, 0.25], method='linear'))
print(f'    eight values: IQR type 1 {i1:.3f}, type 7 {i7:.3f}')
assert i1 == 20.0 and i7 == 32.125 and abs((i7 - i1) - (0.25 * 50 - 0.75 * 0.5) - 0) < 1e-12

# Problem 2: the bias adjustment is a constant factor for a given n
for n_, fac_expected in ((10, 1.1859), (30, 1.0534)):
    fac = np.sqrt(n_ * (n_ - 1)) / (n_ - 2)
    v = np.array(res[n_])
    assert np.allclose(v[:, 1], fac * v[:, 0], rtol=0, atol=1e-12)
    assert rhu(fac, 4) == fac_expected
    print(f'P2: n {n_}: factor {fac:.4f}; ratio of the averages per seed equals it (max gap '
          f'{np.max(np.abs(v[:, 1] - fac * v[:, 0])):.1e}); factor needed to reach {pop_skew:.4f}: '
          f'{pop_skew / ps.median_iqr(v[:, 0])[0]:.3f}')
assert rhu(pop_skew / ps.median_iqr(np.array(res[10])[:, 0])[0], 2) == 1.98

# Problem 3: how much of the weighted-unweighted gap in mean systolic pressure is age composition
grp_e = E.age_group.astype(str).to_numpy()
m_unw = {g: sb[grp_e == g].mean() for g in ps.AGE_LABELS}
m_w = {g: np.average(sb[grp_e == g], weights=w[grp_e == g]) for g in ps.AGE_LABELS}
sh_unw = {g: np.mean(grp_e == g) for g in ps.AGE_LABELS}
sh_w = {g: w[grp_e == g].sum() / w.sum() for g in ps.AGE_LABELS}
age_only = math.fsum(sh_w[g] * m_unw[g] for g in ps.AGE_LABELS)
check_unw = math.fsum(sh_unw[g] * m_unw[g] for g in ps.AGE_LABELS)
check_w = math.fsum(sh_w[g] * m_w[g] for g in ps.AGE_LABELS)
print('P3: unweighted means by age', {g: round(v, 2) for g, v in m_unw.items()},
      'weighted', {g: round(v, 2) for g, v in m_w.items()})
print('    shares unweighted', {g: round(v, 4) for g, v in sh_unw.items()}, 'weighted', {g: round(v, 4) for g, v in sh_w.items()})
print(f'    reweighting age groups only: {age_only:.4f}; unweighted {check_unw:.2f}; weighted {check_w:.2f}')
assert abs(check_unw - sb.mean()) < 1e-9 and abs(check_w - np.average(sb, weights=w)) < 1e-9
assert [rhu(m_unw[g], 2) for g in ps.AGE_LABELS] == [115.03, 126.35, 136.76]
assert [rhu(m_w[g], 2) for g in ps.AGE_LABELS] == [115.28, 124.09, 133.47]
assert [rhu(sh_w[g], 4) for g in ps.AGE_LABELS] == [0.3748, 0.3394, 0.2858]
print(f'    gap {sb.mean() - check_w:.4f} = age composition {sb.mean() - age_only:.4f} + within age groups {age_only - check_w:.4f}')
assert rhu(age_only, 2) == 125.08 and rhu(sb.mean() - check_w, 2) == 3.02
assert rhu(sb.mean() - age_only, 2) == 1.40 and rhu(age_only - check_w, 2) == 1.61
# what lies within the age groups: race and Hispanic origin (only non-Hispanic Black adults are clearly higher)
race_e = E.race.to_numpy()
for g in ('40-59', '60+'):
    mw_ = sb[(grp_e == g) & (race_e == 3)].mean()
    mb_ = sb[(grp_e == g) & (race_e == 4)].mean()
    print(f'    {g}: unweighted mean, non-Hispanic White {mw_:.1f}, non-Hispanic Black {mb_:.1f}')
assert rhu(sb[(grp_e == '40-59') & (race_e == 3)].mean(), 1) == 124.0
assert rhu(sb[(grp_e == '40-59') & (race_e == 4)].mean(), 1) == 133.6
# reweighting age group x sex x race together (unweighted cell means, weighted cell shares)
cell = pd.Series(grp_e).astype(str) + '|' + E.sex.astype(str).to_numpy() + '|' + pd.Series(race_e).astype(str)
cell = cell.to_numpy()
terms = []
for c in np.unique(cell):
    ix = cell == c
    terms.append(w[ix].sum() / w.sum() * sb[ix].mean())
asr = math.fsum(terms)
print(f'    reweighting age x sex x race: {asr:.4f}; accounts for {sb.mean() - asr:.4f} of {sb.mean() - check_w:.4f}')
assert rhu(sb.mean() - asr, 2) == 2.05
# the same with single years of age instead of three age groups
cell1 = (E.age.astype(str).to_numpy().astype(object) + '|' + E.sex.astype(str).to_numpy().astype(object)
         + '|' + pd.Series(race_e).astype(str).to_numpy().astype(object))
terms1 = [w[cell1 == c].sum() / w.sum() * sb[cell1 == c].mean() for c in np.unique(cell1)]
asr1 = math.fsum(terms1)
print(f'    reweighting single year of age x sex x race: accounts for {sb.mean() - asr1:.4f}')
assert rhu(sb.mean() - asr1, 2) == 2.31
print('review pass: all assertions passed')
