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

print('\n== Page numbers and checks run on their failures (Dec 2026)')
print('pandas', pd.__version__, 'numpy', np.__version__)

print('\n-- Page numbers from the main run --')
assert out['raw']['demo'] == [9254, 46] and out['raw']['bpx'] == [8704, 21]
assert out['raw']['nonnull'] == {'BPXSY1': 6302, 'BPXSY2': 6563, 'BPXSY3': out['raw']['nonnull']['BPXSY3'], 'BPXDI1': 6302}
assert (demo.dtypes == 'float64').all() and (bpx.dtypes == 'float64').all()
assert demo.RIDSTATR.value_counts().sort_index().to_dict() == {1.0: 550, 2.0: 8704}
assert out['extremes'] == dict(di_min=0.0, di_max=136.0, sy_min=72.0, sy_max=228.0)
assert out['join'] == {'both': 8704, 'left_only': 550, 'right_only': 0}
assert bool((m.loc[m._merge == 'left_only', 'RIDSTATR'] == 1).all())
assert out['funnel'] == dict(all=9254, adults=5856, examined=5533, no_sbp=286, kept=5247)
assert all(v == dict(sys_le_dia=0, dia_without_sys=0) for v in viol.values()) and all_even
n_allzero = int((final[di].replace(0, np.nan).isna().all(axis=1) & final[di].notna().any(axis=1)).sum())
assert int(zeros.sum().sum()) == 83 and int(zeros.any(axis=1).sum()) == 53 and n_allzero == 15
assert int(final.dbp.isna().sum()) == 15 and int(final.dbp.notna().sum()) == 5232
assert rhu(final.dbp_zero_in.mean(), 2) == 72.12 and rhu(final.dbp.mean(), 2) == 72.49
assert [int(v) for v in res.n] == [1745, 1579, 1923]
assert [rhu(v, 1) for v in res.sbp] == [114.8, 126.3, 136.8] and [rhu(v, 1) for v in res.dbp] == [69.8, 77.4, 70.9]
assert rhu(final.sbp.mean(), 1) == 126.4 and rhu(final.dbp.mean(), 1) == 72.5
assert len(ex_all) == 6714 and ex_all.RIDAGEYR.min() == 8 and rhu(ex_all[sy].mean(axis=1).mean(), 1) == 121.7
print('main-run page numbers asserted')

print('\n-- Codebook counts (NCHS 2020a, 2020b; typed from the codebooks, 26 Dec 2026) --')
CODEBOOK = dict(RIDSTATR={1.0: 550, 2.0: 8704}, BPXSY1_present=6302, BPXSY1_range=(72.0, 228.0),
                BPXDI1_range=(0.0, 136.0), WTMEC2YR_zero=550)
assert demo.RIDSTATR.value_counts().sort_index().to_dict() == CODEBOOK['RIDSTATR']
assert int(bpx.BPXSY1.notna().sum()) == CODEBOOK['BPXSY1_present']
assert (bpx.BPXSY1.min(), bpx.BPXSY1.max()) == CODEBOOK['BPXSY1_range']
assert (bpx.BPXDI1.min(), bpx.BPXDI1.max()) == CODEBOOK['BPXDI1_range']
assert int((demo.WTMEC2YR == 0).sum()) == CODEBOOK['WTMEC2YR_zero']
print('reader counts match the codebooks')

print('\n-- The uncorrected reader: which checks see it --')
raw = ds.nhanes_raw('BPX_J.xpt')
print('raw BPXDI1 min', repr(raw.BPXDI1.min()))
# the codebook count passes: the reader changes values, not counts
assert int(raw.BPXSY1.notna().sum()) == CODEBOOK['BPXSY1_present']
# the codebook minimum does not
assert raw.BPXDI1.min() != CODEBOOK['BPXDI1_range'][0] and 0 < raw.BPXDI1.min() < 1e-70


def not_even(df, cols):
    v = df[cols].stack().dropna()
    return int((v % 2 != 0).sum())


# the documented rule "even numbers only", applied to all six readings of the whole file
ne_ok, ne_raw = not_even(bpx, sy + di), not_even(raw, sy + di)
print('readings that are not even: corrected reader', ne_ok, 'uncorrected', ne_raw)
assert ne_ok == 0 and ne_raw == 385
assert int((bpx[di].stack().dropna() == 0).sum()) == 385
mr = demo[['SEQN', 'RIAGENDR', 'RIDAGEYR', 'RIDSTATR']].merge(raw, on='SEQN', how='left',
                                                             validate='one_to_one', indicator=True)
fr = mr[(mr.RIDAGEYR >= 18) & (mr._merge == 'both')]
fr = fr[fr[sy].notna().any(axis=1)].copy()
assert len(fr) == 5247
fr_dbp = fr[di].replace(0, np.nan).mean(axis=1)
print('uncorrected: zero readings found %d, not-even readings among the 5,247 %d, '
      'diastolic mean with zeros "as missing" %.2f, adults without one %d'
      % (int((fr[di] == 0).sum().sum()), not_even(fr, di), fr_dbp.mean(), int(fr_dbp.isna().sum())))
assert int((fr[di] == 0).sum().sum()) == 0 and not_even(fr, di) == 83
assert rhu(fr_dbp.mean(), 2) == 72.12 and int(fr_dbp.isna().sum()) == 0

print('\n-- validate= on a key that is not unique --')
dup = pd.concat([bpx, bpx.iloc[[0]]], ignore_index=True)
try:
    demo[['SEQN', 'RIDAGEYR']].merge(dup, on='SEQN', how='left', validate='one_to_one')
    raised = None
except pd.errors.MergeError as e:
    raised = str(e)
print('MergeError:', raised)
assert raised is not None
n_noval = len(demo[['SEQN', 'RIDAGEYR']].merge(dup, on='SEQN', how='left'))
print('rows without validate:', n_noval)
assert n_noval == 9255

print('\n-- Age bins that stop short of the top-coded age --')
n80 = int((final.RIDAGEYR == 80).sum())
assert demo.RIDAGEYR.max() == 80 and int((demo.RIDAGEYR == 80).sum()) == 427
short = pd.cut(final.RIDAGEYR, [17, 39, 59, 79], labels=['18-39', '40-59', '60-79'])
res_short = final.assign(age_group=short).groupby('age_group', observed=True).sbp.size()
print('adults kept aged 80 (80 and over):', n80, '; group sizes with bins ending at 79:', res_short.tolist(),
      'sum', int(res_short.sum()), 'of', len(final))
assert int(res.n.sum()) == len(final) == 5247          # the check passes on the right bins
assert int(res_short.sum()) == len(final) - n80 != len(final)   # and fires on the short ones
assert int(short.isna().sum()) == n80

print('\n-- The age filter: minimum age of the result --')
assert final.RIDAGEYR.min() >= 18 and not ex_all.RIDAGEYR.min() >= 18
print('checks on failures passed')

print('\n-- Worked problem 1: the drop and its composition share, from unrounded values --')
U, Wm = final.sbp.mean(), wmean(sbp, w)
print('unweighted %.4f weighted %.4f composition-only %.4f; drop %.4f, composition part %.4f (%.1f%%)'
      % (U, Wm, comp, U - Wm, U - comp, 100 * (U - comp) / (U - Wm)))
assert rhu(U - Wm, 2) == 2.98 and rhu(U - Wm, 1) == 3.0 and rhu(U - comp, 2) == 1.41
assert rhu(100 * (U - comp) / (U - Wm), 0) == 47

print('\n-- Fix round: exact counts and the fourth reading --')
assert n80 == 350 and res_short.tolist() == [1745, 1579, 1573] and int(res_short.sum()) == 4897
v_raw, v_ok = raw[sy + di], bpx[sy + di]
assert (((v_raw % 2 != 0) & v_raw.notna()) == (v_ok == 0)).all().all()   # the 385 non-even are exactly the zeros
sy4, di4 = sy + ['BPXSY4'], di + ['BPXDI4']
no3 = exam[exam[sy].isna().all(axis=1)]
n4_final = int(final.BPXSY4.notna().sum())
n4_of286 = int(no3.BPXSY4.notna().sum())
z4_final = int((final.BPXDI4 == 0).sum())
all8_even = bool((bpx[sy4 + di4].stack().dropna() % 2 == 0).all())
raw8 = int((raw[sy4 + di4].stack().dropna() % 2 != 0).sum())
print('fourth systolic reading: %d of the 5,247; %d of the 286 without BPXSY1-3 (%d have none of BPXSY1-4); '
      'zeros in BPXDI4 among the 5,247: %d; all eight reading columns even: %s; uncorrected non-even over eight: %d'
      % (n4_final, n4_of286, len(no3) - n4_of286, z4_final, all8_even, raw8))
assert len(no3) == 286 and n4_final == 451 and n4_of286 == 3 and z4_final == 7
assert all8_even and raw8 == 394
assert int(final[sy].notna().sum().sum()) == 15146
print('all page checks passed')
