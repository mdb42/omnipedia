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
all_even = bool((final[sy].stack() % 2 == 0).all())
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
