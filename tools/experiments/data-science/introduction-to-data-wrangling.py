"""Numbers for /library/introduction-to-data-wrangling.

Data: NHANES 2017-2018 demographics (DEMO_J) and blood pressure examination (BPX_J), public
files from the National Center for Health Statistics, downloaded once and checked by SHA-256
(dsdata.nhanes, which reads through the Applied Statistics helper statdata.read_xpt).
A small end-to-end wrangle: from the two raw files to mean blood pressure of adults by age
group, counting the rows kept and dropped at each step. Deterministic (no randomness).
Writes data/introduction-to-data-wrangling.json.

Run: python tools/experiments/data-science/introduction-to-data-wrangling.py
"""
import io
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsdata as ds  # noqa: E402

SLUG = 'introduction-to-data-wrangling'
out = {}

demo = ds.nhanes('DEMO_J.xpt')
bpx = ds.nhanes('BPX_J.xpt')
print('=== Raw files ===')
print('DEMO_J', demo.shape, 'BPX_J', bpx.shape)
print('dtypes DEMO_J', demo.dtypes.value_counts().to_dict(), 'BPX_J', bpx.dtypes.value_counts().to_dict())
print(demo[['SEQN', 'RIAGENDR', 'RIDAGEYR', 'RIDSTATR']].head(3).to_string())
print('SEQN unique:', demo.SEQN.is_unique, bpx.SEQN.is_unique)
buf = io.StringIO()
bpx[['SEQN', 'BPXSY1', 'BPXDI1', 'BPXSY2', 'BPXDI2']].info(buf=buf)
print(buf.getvalue())
out['raw'] = dict(demo=list(demo.shape), bpx=list(bpx.shape),
                  nonnull={c: int(bpx[c].notna().sum()) for c in ['BPXSY1', 'BPXSY2', 'BPXSY3', 'BPXDI1']})
print('status codes', demo.RIDSTATR.value_counts().sort_index().to_dict())

print('\n=== Extremes by sorting ===')
s = bpx.sort_values('BPXDI1')
print('lowest BPXDI1:', s.BPXDI1.head(3).tolist(), 'highest:', s.BPXDI1.dropna().tail(3).tolist())
print('lowest BPXSY1:', bpx.BPXSY1.min(), 'highest:', bpx.BPXSY1.max())
out['extremes'] = dict(di_min=float(bpx.BPXDI1.min()), di_max=float(bpx.BPXDI1.max()),
                       sy_min=float(bpx.BPXSY1.min()), sy_max=float(bpx.BPXSY1.max()))

print('\n=== Join on SEQN ===')
m = demo[['SEQN', 'RIAGENDR', 'RIDAGEYR', 'RIDSTATR']].merge(bpx, on='SEQN', how='left',
                                                            validate='one_to_one', indicator=True)
print(m._merge.value_counts().to_dict())
print('left_only all interview-only:', bool((m.loc[m._merge == 'left_only', 'RIDSTATR'] == 1).all()))
out['join'] = {k: int(v) for k, v in m._merge.value_counts().items()}

print('\n=== Filter adults ===')
adults = m[m.RIDAGEYR >= 18]
exam = adults[adults._merge == 'both']
sy = ['BPXSY1', 'BPXSY2', 'BPXSY3']
di = ['BPXDI1', 'BPXDI2', 'BPXDI3']
has = exam[sy].notna().any(axis=1)
final = exam[has].copy()
print('adults', len(adults), 'examined', len(exam), 'no systolic', int((~has).sum()), 'kept', len(final))
out['funnel'] = dict(all=len(demo), adults=len(adults), examined=len(exam), no_sbp=int((~has).sum()), kept=len(final))

print('\n=== Validate the documented edit rules ===')
viol = {}
for a, b in zip(sy, di):
    viol[a] = dict(sys_le_dia=int(((exam[a] <= exam[b]) & exam[a].notna() & exam[b].notna()).sum()),
                   dia_without_sys=int((exam[b].notna() & exam[a].isna()).sum()))
print(viol)
all_even = bool((final[sy].stack().dropna() % 2 == 0).all())   # pandas 3 stack() keeps NaN
print('all systolic readings even:', all_even)
out['validate'] = dict(rules=viol, all_even=all_even)

print('\n=== Diastolic zeros ===')
zeros = (final[di] == 0)
print('readings of 0 among adults kept:', int(zeros.sum().sum()), 'adults with any', int(zeros.any(axis=1).sum()),
      'all available zero', int((final[di].replace(0, np.nan).isna().all(axis=1) & final[di].notna().any(axis=1)).sum()))
final['sbp'] = final[sy].mean(axis=1)
final['dbp_zero_in'] = final[di].mean(axis=1)
final['dbp'] = final[di].replace(0, np.nan).mean(axis=1)
print('mean dbp, zeros averaged in: %.2f; zeros as missing: %.2f' % (final.dbp_zero_in.mean(), final.dbp.mean()))
out['zeros'] = dict(readings=int(zeros.sum().sum()), adults=int(zeros.any(axis=1).sum()),
                    dbp_zero_in=round(final.dbp_zero_in.mean(), 2), dbp=round(final.dbp.mean(), 2),
                    dbp_missing=int(final.dbp.isna().sum()))
print('adults with no usable diastolic:', int(final.dbp.isna().sum()))

print('\n=== Result: mean pressure by age group ===')
final['age_group'] = pd.cut(final.RIDAGEYR, [17, 39, 59, 80], labels=['18-39', '40-59', '60 and over'])
res = final.groupby('age_group', observed=True).agg(n=('sbp', 'size'), sbp=('sbp', 'mean'), dbp=('dbp', 'mean'))
print(res.round(1).to_string())
out['result'] = {str(k): dict(n=int(r.n), sbp=round(r.sbp, 1), dbp=round(r.dbp, 1)) for k, r in res.iterrows()}
print('all adults: sbp %.1f dbp %.1f' % (final.sbp.mean(), final.dbp.mean()))
out['overall'] = dict(sbp=round(final.sbp.mean(), 1), dbp=round(final.dbp.mean(), 1))

print('\n=== Without the age filter ===')
ex_all = m[(m._merge == 'both') & m[sy].notna().any(axis=1)]
print('everyone with a reading:', len(ex_all), 'ages', ex_all.RIDAGEYR.min(), '-', ex_all.RIDAGEYR.max(),
      'mean sbp %.1f' % ex_all[sy].mean(axis=1).mean())
out['no_filter'] = dict(n=len(ex_all), min_age=float(ex_all.RIDAGEYR.min()), sbp=round(ex_all[sy].mean(axis=1).mean(), 1))

ds.save(SLUG, ds.jsonable(out))

print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rhu(x, nd):
    """Round half up from the exact binary value of x."""
    return float(Decimal(float(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


print('pandas', pd.__version__, 'numpy', np.__version__)

print('\n-- Body: the filters commute (they are row predicates) --')
k1 = m[(m._merge == 'both') & m[sy].notna().any(axis=1)]
k1 = k1[k1.RIDAGEYR >= 18]
assert sorted(k1.SEQN) == sorted(final.SEQN) and len(k1) == 5247

print('\n-- Worked problem 1: what the sampling weights change --')
w = demo.set_index('SEQN').loc[final.SEQN, 'WTMEC2YR'].to_numpy()
print('weights: min %.1f max %.1f, any zero %s' % (w.min(), w.max(), bool((w == 0).any())))
assert (w > 0).all()


def wmean(y, wt):
    ok = ~np.isnan(y)
    return math.fsum(y[ok] * wt[ok]) / math.fsum(wt[ok])


sbp = final.sbp.to_numpy(); dbp = final.dbp.to_numpy()
wp1 = {}
for g in ['18-39', '40-59', '60 and over']:
    k = (final.age_group == g).to_numpy()
    wp1[g] = dict(sbp=rhu(wmean(sbp[k], w[k]), 1), dbp=rhu(wmean(dbp[k], w[k]), 1),
                  share=rhu(100 * math.fsum(w[k]) / math.fsum(w), 1), nshare=rhu(100 * k.mean(), 1))
wp1['all'] = dict(sbp=rhu(wmean(sbp, w), 1), dbp=rhu(wmean(dbp, w), 1))
print(wp1)
print('sum of weights of the 5,247 adults: %.0f' % math.fsum(w))
wsum = math.fsum(w)

print('\n-- Worked problem 2: mean of person means against mean of all readings --')
k_i = final[sy].notna().sum(axis=1).to_numpy()
pooled = math.fsum(np.nan_to_num(final[sy].to_numpy()).ravel()) / k_i.sum()
pm = math.fsum(sbp) / len(sbp)
print('readings', int(k_i.sum()), 'person-mean %.3f pooled %.3f' % (pm, pooled))
byk = final.assign(k=k_i).groupby('k').sbp.agg(['size', 'mean'])
print(byk.round(2).to_string())
# pooled = sum_i k_i m_i / sum_i k_i ; check the identity exactly in floating point within 1e-9
ident = math.fsum(k_i * sbp) / k_i.sum()
assert abs(ident - pooled) < 1e-9
assert wp1 == {'18-39': dict(sbp=115.1, dbp=70.2, share=38.0, nshare=33.3),
               '40-59': dict(sbp=124.1, dbp=76.8, share=33.7, nshare=30.1),
               '60 and over': dict(sbp=133.6, dbp=70.3, share=28.4, nshare=36.6),
               'all': dict(sbp=123.4, dbp=72.4)}
assert rhu(wsum / 1e6, 1) == 236.7
# the weighted overall mean is the weight-share average of the weighted group means
recon = math.fsum(math.fsum(w[(final.age_group == g).to_numpy()]) / wsum * wmean(sbp[(final.age_group == g).to_numpy()], w[(final.age_group == g).to_numpy()])
                  for g in ['18-39', '40-59', '60 and over'])
assert abs(recon - wmean(sbp, w)) < 1e-9
# unweighted overall mean with the weighted age shares (composition alone)
comp = math.fsum(math.fsum(w[(final.age_group == g).to_numpy()]) / wsum * final.loc[final.age_group == g, 'sbp'].mean()
                 for g in ['18-39', '40-59', '60 and over'])
print('unweighted group means with weighted age shares: %.2f' % comp)
print(repr(comp)); assert rhu(comp, 2) == 124.95
assert int(k_i.sum()) == 15146 and rhu(pm, 2) == 126.36 and rhu(pooled, 2) == 126.01
assert byk['size'].tolist() == [78, 439, 4730]
assert [rhu(v, 2) for v in byk['mean']] == [134.82, 135.55, 125.37]
print('review checks passed')
