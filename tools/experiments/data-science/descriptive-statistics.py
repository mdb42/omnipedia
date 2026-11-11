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
