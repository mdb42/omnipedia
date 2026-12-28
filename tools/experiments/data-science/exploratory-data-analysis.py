"""Numbers for the Library article exploratory-data-analysis.

A systematic first look at a table of NHANES 2017-2018 adults joined from ten public files
(exploredata.adults(): demographics, blood pressure, body measures, glycohemoglobin, total and
HDL cholesterol, C-reactive protein, blood metals, smoking and prescription medicines).
Deterministic.

1. Structure: rows, columns, keys, types; what describe() does with coded categories.
2. Missing values: counts per column, which columns are missing together, and how missingness
   varies with age.
3. One column at a time: skewness, number of distinct values, heaping, top-coding, detection
   limits, and the most extreme values.
4. Pairs: the strongest correlations and a check of one surprising relation.
5. Groups: blood cadmium by smoking status, the finding the routine leads to.
Writes data/exploratory-data-analysis.json for tools/figures/exploratory-data-analysis.py.

Run: python tools/experiments/data-science/exploratory-data-analysis.py
"""
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import jsonable, save  # noqa: E402
import exploredata as ed  # noqa: E402

out = {}
A = ed.adults()
NUM = ['age', 'sbp', 'dbp', 'height', 'weight', 'bmi', 'waist', 'hba1c', 'chol', 'hdl', 'crp', 'cadmium',
       'lead', 'n_rx']

# ------------------------------------------------------------------ 1. structure
print('== 1. Structure')
print(f'  rows {len(A)}, columns {A.shape[1]}: {list(A.columns)}')
print(f'  seqn unique: {A.seqn.is_unique}')
print('  dtypes:', A.dtypes.astype(str).value_counts().to_dict())
print(f'  describe() of the race code: mean {A.race.mean():.3f}, sd {A.race.std():.3f}, median {A.race.median():.0f}')
print('  race counts:', {ed.RACE[k]: int(v) for k, v in A.race.value_counts().sort_index().items()})
print('  sex counts:', A.sex.value_counts().sort_index().to_dict(), '; smoking counts:',
      A.smoking.value_counts().to_dict())

# ------------------------------------------------------------------ 2. missing values
print('== 2. Missing values')
miss = A[NUM].isna()
cnt = miss.sum()
print('  missing per column:', {k: int(v) for k, v in cnt.items()})
print(f'  rows complete on all {len(NUM)} numeric columns: {int((~miss.any(axis=1)).sum())} '
      f'({(~miss.any(axis=1)).mean():.4f}); pairs of numeric columns {len(NUM) * (len(NUM) - 1) // 2}')
labs = ['hba1c', 'chol', 'hdl', 'crp', 'cadmium', 'lead']
print('  missing together: chol & hdl', int((miss.chol & miss.hdl).sum()),
      '; chol but not hdl', int((miss.chol & ~miss.hdl).sum()),
      '; all six lab columns', int(miss[labs].all(axis=1).sum()),
      '; any lab column', int(miss[labs].any(axis=1).sum()))
print('  height missing & weight missing', int((miss.height & miss.weight).sum()),
      '; waist missing but height present', int((miss.waist & ~miss.height).sum()),
      '; sbp missing & dbp missing', int((miss.sbp & miss.dbp).sum()),
      '; dbp missing but sbp present', int((miss.dbp & ~miss.sbp).sum()))
ag = (A.age // 10 * 10).clip(lower=20, upper=70)   # 18-29 as 20s
by_age = {}
for col in ('sbp', 'waist', 'chol', 'cadmium'):
    r = miss[col].groupby(ag).mean()
    by_age[col] = r.to_numpy()
    print(f'  share missing {col} by age group 18-29..70+:', [round(v, 4) for v in r])
print('  age groups n:', ag.value_counts().sort_index().to_dict())
pattern = miss[['sbp', 'waist', 'chol', 'cadmium']].value_counts().head(6)
print('  most common missingness patterns (sbp, waist, chol, cadmium):',
      [(tuple(int(x) for x in k), int(v)) for k, v in pattern.items()])
out['missing'] = dict(cols=NUM, counts=cnt.to_numpy(), n=len(A), age_groups=['18-29', '30s', '40s', '50s', '60s', '70+'],
                      by_age=by_age)

# ------------------------------------------------------------------ 3. one column at a time
print('== 3. One column at a time')
for c in NUM:
    x = A[c].dropna()
    print(f'  {c:8s} n {len(x):5d} distinct {x.round(4).nunique():5d} mean {x.mean():8.3f} median {x.median():8.3f} '
          f'sd {x.std():7.3f} skew {stats.skew(x):6.2f} min {x.min():7.2f} max {x.max():7.2f}')
s = A.sbp.dropna()
print(f'  sbp: share of means that are whole even numbers {((s % 2) == 0).mean():.4f}')
print(f'  age: adults recorded as 80 {int((A.age == 80).sum())}, as 79 {int((A.age == 79).sum())}, as 78 {int((A.age == 78).sum())}')
print(f'  cadmium below LOD {int(A.cd_below.sum())} ({A.cd_below.mean():.4f} of all rows; '
      f'{A.cd_below.sum() / A.cadmium.notna().sum():.4f} of measured); filled value {A.cadmium[A.cd_below].unique()}')
print(f'  crp below LOD {int(A.crp_below.sum())}; filled value {A.crp[A.crp_below].unique()}')
_pb = ed.sd.read_xpt('PBCD_J.xpt').set_index('SEQN').reindex(A.seqn)
print(f'  lead below LOD (LBDBPBLC = 1) {int((_pb.LBDBPBLC == 1).sum())}; filled value {_pb.LBXBPB[_pb.LBDBPBLC == 1].unique()}')
low = A[A.dbp < 40][['seqn', 'age', 'sex', 'sbp', 'dbp']]
print(f'  dbp below 40 mm Hg: {len(low)}; lowest five:', low.nsmallest(5, 'dbp').round(2).to_dict('records'))
for c, k in (('weight', 3), ('bmi', 3), ('hba1c', 3), ('hdl', 3), ('lead', 3), ('crp', 3)):
    print(f'  largest {c}:', [round(v, 2) for v in A[c].nlargest(k)])
print(f'  n_rx: share 0 {(A.n_rx == 0).mean():.4f}; 10 or more {(A.n_rx >= 10).sum()}; max {A.n_rx.max():.0f}')
ln = {c: np.log10(A[c].dropna()) for c in ('crp', 'cadmium', 'lead')}
for c, v in ln.items():
    print(f'  log10 {c}: skew {stats.skew(v):.2f}')
out['univariate'] = {c: A[c].dropna().to_numpy() for c in NUM}

# ------------------------------------------------------------------ 4. pairs
print('== 4. Pairs')
R = A[NUM].corr()
iu = np.triu_indices(len(NUM), 1)
pr = sorted(((R.values[i, j], NUM[i], NUM[j]) for i, j in zip(*iu)), key=lambda t: -abs(t[0]))
print('  strongest:', [(a, b, round(r, 3)) for r, a, b in pr[:10]])
print(f'  r(age, n_rx) {R.loc["age", "n_rx"]:.3f}; r(cadmium, lead) {R.loc["cadmium", "lead"]:.3f}; '
      f'Spearman(cadmium, lead) {A[["cadmium", "lead"]].corr("spearman").iloc[0, 1]:.3f}; '
      f'r(age, cadmium) {R.loc["age", "cadmium"]:.3f}')

# ------------------------------------------------------------------ 5. cadmium by smoking
print('== 5. Blood cadmium by smoking status')
Cd = A[['cadmium', 'cd_below', 'smoking', 'age']].dropna(subset=['cadmium'])
res = {}
for g in ('never', 'former', 'current'):
    x = Cd[Cd.smoking == g]
    gm = 10 ** np.log10(x.cadmium).mean()
    res[g] = dict(x=x.cadmium.to_numpy(), n=len(x), median=x.cadmium.median(), gmean=gm,
                  below=x.cd_below.mean(), q=np.percentile(x.cadmium, [25, 75]))
    print(f'  {g:8s} n {len(x):5d} median {x.cadmium.median():.3f} geometric mean {gm:.3f} '
          f'IQR {np.percentile(x.cadmium, 25):.3f}-{np.percentile(x.cadmium, 75):.3f} below LOD {x.cd_below.mean():.4f} '
          f'mean age {x.age.mean():.1f}')
print(f'  ratio of geometric means, current / never: {res["current"]["gmean"] / res["never"]["gmean"]:.2f}; '
      f'medians {res["current"]["median"] / res["never"]["median"]:.2f}')
top = Cd.nlargest(20, 'cadmium')
print(f'  of the 20 highest cadmium values, current smokers: {(top.smoking == "current").sum()}')
cut = np.percentile(Cd.cadmium, 95)
print(f'  95th percentile {cut:.3f}; above it, share current smokers {(Cd[Cd.cadmium > cut].smoking == "current").mean():.4f} '
      f'vs {(Cd.smoking == "current").mean():.4f} overall')
# within never smokers: age
nv = Cd[Cd.smoking == 'never']
print(f'  never smokers: Spearman(age, cadmium) {stats.spearmanr(nv.age, nv.cadmium)[0]:.3f}; '
      f'women median {A[(A.smoking == "never") & (A.sex == 2)].cadmium.median():.3f}, '
      f'men median {A[(A.smoking == "never") & (A.sex == 1)].cadmium.median():.3f}')
out['cadmium'] = {g: dict(x=v['x'], n=v['n'], median=v['median'], gmean=v['gmean'], below=v['below'])
                  for g, v in res.items()}
out['cd_lod'] = ed.CD_LOD

save('exploratory-data-analysis', jsonable(out))

# ------------------------------------------------------------------ review pass
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
import math  # noqa: E402


def rh(x, nd):
    q = Decimal(1).scaleb(-nd)
    return float(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP))


# Numbers on the page, asserted.
assert len(A) == 5533 and len(NUM) == 14 and int(cnt['crp']) == 387 and int(cnt['waist']) == 349
complete = int((~miss.any(axis=1)).sum())
assert complete == 4669 and rh(complete / len(A), 3) == 0.844

# Why is waist missing? The examination file's comment code BMIWAIST (1 = could not obtain).
bmx = ed.sd.read_xpt('BMX_J.xpt').set_index('SEQN').reindex(A.seqn)
wmiss = A.waist.isna().to_numpy()
code1 = (bmx.BMIWAIST.to_numpy() == 1)
old = (A.age >= 70).to_numpy()
no_body = (A.height.isna() & A.weight.isna()).to_numpy()
print(f'  waist missing {wmiss.sum()}: comment "could not obtain" {int((wmiss & code1).sum())}; '
      f'no comment {int((wmiss & ~code1).sum())}; also missing height and weight {int((wmiss & no_body).sum())}')
print(f'    aged 70 and over: waist missing {int((wmiss & old).sum())} of {int(old.sum())}; '
      f'"could not obtain" {int((wmiss & old & code1).sum())}')
waist_codes = (int(wmiss.sum()), int((wmiss & code1).sum()), int((wmiss & old).sum()), int((wmiss & old & code1).sum()))

# Worked problem 1: how many complete rows would independent missingness give?
p_miss = miss.mean().to_numpy()
prod = 1.0
for p_ in p_miss:
    prod *= (1 - p_)
n_any_obs = int(miss.any(axis=1).sum())
print(f'  WP1: product of (1 - share missing) over 14 columns = {prod:.4f} ({prod * len(A):.0f} adults) '
      f'against {complete} observed ({complete / len(A):.4f}); missing at least one column: {n_any_obs}')
# a column-by-column check of the largest overlap
both = int((miss.chol & miss.hdl).sum())
exp_both = len(A) * miss.chol.mean() * miss.hdl.mean()
print(f'    cholesterol and HDL both missing: {both}; expected under independence {exp_both:.1f}')
wp1 = (rh(prod, 3), rh(prod * len(A), 0), rh(exp_both, 1), n_any_obs)
print('    rounded', wp1)

# Worked problem 2: how the fill value below the detection limit moves the summaries.
LOD = ed.CD_LOD
res2 = {}
for label, fill in (('LOD/sqrt2', LOD / math.sqrt(2)), ('LOD/2', LOD / 2), ('LOD', LOD)):
    row = {}
    for grp in ('never', 'current'):
        g_ = Cd[Cd.smoking == grp]
        v_ = np.where(g_.cd_below.to_numpy(), fill, g_.cadmium.to_numpy())
        row[grp] = (float(np.median(v_)), float(np.exp(np.log(v_).mean())))
    row['ratio_gm'] = row['current'][1] / row['never'][1]
    res2[label] = row
    print(f'  WP2: fill {label:9s} ({fill:.4f}): never median {row["never"][0]:.3f} gm {row["never"][1]:.4f}; '
          f'current median {row["current"][0]:.3f} gm {row["current"][1]:.4f}; ratio of gm {row["ratio_gm"]:.3f}')
# the stored value is 0.07, not 0.0707: the script's own numbers use the file's value
nv_ = Cd[Cd.smoking == 'never']
print(f'    never smokers below the limit: {int(nv_.cd_below.sum())} of {len(nv_)} '
      f'({nv_.cd_below.mean():.4f}); median {nv_.cadmium.median():.3f} is above the limit {LOD}')
assert nv_.cd_below.mean() < 0.5 and nv_.cadmium.median() > LOD
assert len(set(round(r_['never'][0], 6) for r_ in res2.values())) == 1   # median unchanged by the fill
wp2 = {k: (rh(v['never'][1], 3), rh(v['current'][1], 3), rh(v['ratio_gm'], 2)) for k, v in res2.items()}
print('    rounded', wp2)

# Worked problem 3: how large a correlation is "significant" with about 5,000 adults.
def r_crit(n_, alpha):
    t_ = stats.t.ppf(1 - alpha / 2, n_ - 2)
    return t_ / math.sqrt(n_ - 2 + t_ ** 2)


ncnt = A[NUM].notna().astype(int).T @ A[NUM].notna().astype(int)
over05 = over_b = 0
for i, j in zip(*iu):
    nij = int(ncnt.values[i, j])
    r_ij = abs(R.values[i, j])
    over05 += r_ij > r_crit(nij, 0.05)
    over_b += r_ij > r_crit(nij, 0.05 / 91)
rc1, rc2 = r_crit(5000, 0.05), r_crit(5000, 0.05 / 91)
print(f'  WP3: n = 5000: |r| > {rc1:.4f} at 0.05, > {rc2:.4f} at 0.05/91; pairs of the 91 beyond each '
      f'(own n): {over05}, {over_b}')
wp3 = (rh(rc1, 3), rh(rc2, 3), int(over05), int(over_b))
print('    rounded', wp3)
assert waist_codes == (349, 265, 109, 79) and int((wmiss & no_body).sum()) == 78
assert wp1 == (0.559, 3091.0, 23.0, 864)
assert wp2 == {'LOD/sqrt2': (0.245, 0.903, 3.68), 'LOD/2': (0.238, 0.901, 3.79), 'LOD': (0.253, 0.906, 3.57)}
assert wp3 == (0.028, 0.049, 77, 66)
print('  review-pass asserts passed')

print('== Review corrections (Nov 2026)')
Wt = A[['weight', 'sex']].dropna()
wm, ww = Wt.weight[Wt.sex == 1], Wt.weight[Wt.sex == 2]
pooled_w = math.sqrt(((len(wm) - 1) * wm.var() + (len(ww) - 1) * ww.var()) / (len(Wt) - 2))
dw = wm.mean() - ww.mean()
print(f'  weight: men {wm.mean():.3f} (n {len(wm)}), women {ww.mean():.3f} (n {len(ww)}), difference {dw:.3f}, '
      f'pooled sd {pooled_w:.3f}, difference / pooled sd {dw / pooled_w:.4f}, skewness {stats.skew(Wt.weight):.4f}')
assert rh(wm.mean(), 1) == 88.2 and rh(ww.mean(), 1) == 77.1 and rh(dw, 1) == 11.2
assert rh(pooled_w, 1) == 22.3 and rh(dw / pooled_w, 2) == 0.50 and rh(stats.skew(Wt.weight), 2) == 1.12
print('  correction asserts passed')

# ------------------------------------------------------------------ Data Science part 4 revision (Dec 2026)
# Each thing a summary or display hides on the page is computed here and asserted, with the check that
# reveals it. Rounding is half up from unrounded values (rh), as the page prints.
print('== Revision checks (Dec 2026)')

# Structure: the race codes are labels. Relabeling them in order of size (a choice as arbitrary as the
# survey's) changes the mean, which a statistic of the people could not do. A dtype check cannot tell
# them from a measurement: race, sex and age are all stored as int64.
assert A.seqn.is_unique and A.shape == (5533, 20)
assert A.dtypes.astype(str).value_counts().to_dict() == {'float64': 13, 'int64': 4, 'bool': 2, 'object': 1}
assert sorted(A.select_dtypes('int64').columns) == ['age', 'race', 'seqn', 'sex']
assert sorted(int(c) for c in A.race.unique()) == [1, 2, 3, 4, 6, 7]          # code 5 unused
_vc = A.race.value_counts()
_relab = A.race.map({c: i + 1 for i, c in enumerate(_vc.index)}).mean()
print(f'  race mean {A.race.mean():.4f} (sd {A.race.std():.4f}); relabeled 1..6 by size {_relab:.4f}')
assert rh(A.race.mean(), 3) == 3.504 and rh(A.race.std(), 3) == 1.655 and rh(_relab, 3) == 2.562
assert {ed.RACE[k]: int(v) for k, v in _vc.items()} == {
    'Non-Hispanic White': 1898, 'Non-Hispanic Black': 1283, 'Non-Hispanic Asian': 793, 'Mexican American': 752,
    'Other Hispanic': 519, 'Other or multiracial': 288}
assert A.smoking.value_counts().to_dict() == {'never': 3301, 'former': 1260, 'current': 972}

# Missing values: a count per column hides which columns are missing together.
assert {k: int(v) for k, v in cnt.items()} == {'age': 0, 'sbp': 286, 'dbp': 301, 'height': 89, 'weight': 89,
    'bmi': 99, 'waist': 349, 'hba1c': 272, 'chol': 357, 'hdl': 357, 'crp': 387, 'cadmium': 269, 'lead': 269,
    'n_rx': 9}
assert rh(cnt['crp'] / len(A), 3) == 0.070
assert int((miss.chol & miss.hdl).sum()) == 357 and int((miss.chol ^ miss.hdl).sum()) == 0
assert int(miss[labs].all(axis=1).sum()) == 262 and int(miss[labs].any(axis=1).sum()) == 396
assert int((miss.sbp & ~miss.dbp).sum()) == 0 and int((miss.dbp & ~miss.sbp).sum()) == 15
assert int((miss.waist & ~miss.height).sum()) == 266
assert n_any_obs == 864 and rh(n_any_obs / len(A), 3) == 0.156
# The 15 adults with a systolic but no diastolic mean are exactly those whose every diastolic reading among the
# first three columns is 0 (BPX_J); 3 adults with no systolic in the first three have a fourth reading.
_bpx = ed.sd.read_xpt('BPX_J.xpt').set_index('SEQN').reindex(A.seqn)
_di = _bpx[['BPXDI1', 'BPXDI2', 'BPXDI3']]
_only0 = (_di.notna().any(axis=1) & ~(_di > 0).any(axis=1)).to_numpy()
_has_sys = _bpx[['BPXSY1', 'BPXSY2', 'BPXSY3']].notna().any(axis=1).to_numpy()
assert ((miss.dbp & ~miss.sbp).to_numpy() == (_only0 & _has_sys)).all()
_fourth = int((miss.sbp.to_numpy() & _bpx.BPXSY4.notna().to_numpy()).sum())
print(f'  diastolic readings of 0 in the first three columns: {int((_di == 0).sum().sum())} in '
      f'{int((_di == 0).any(axis=1).sum())} adults; only zeros (with a systolic) {int((_only0 & _has_sys).sum())}; '
      f'no systolic in the first three but a fourth reading: {_fourth}')
assert int((_di == 0).sum().sum()) == 83 and int((_di == 0).any(axis=1).sum()) == 53 and _fourth == 3
assert _di.loc[102054].tolist() == [0.0, 0.0, 8.0]
# Missing by age: the overall share hides the oldest group's waist.
_mc = {c: (miss[c].groupby(ag).sum().to_numpy(), miss[c].groupby(ag).count().to_numpy())
       for c in ('sbp', 'waist', 'chol', 'cadmium')}
assert _mc['waist'][0][-1] == 109 and _mc['waist'][1][-1] == 961 and rh(109 / 961, 3) == 0.113
_w_young = _mc['waist'][0][:-1] / _mc['waist'][1][:-1]
assert (rh(_w_young.min(), 3), rh(_w_young.max(), 3)) == (0.045, 0.058)
_others = np.concatenate([_mc[c][0] / _mc[c][1] for c in ('sbp', 'chol', 'cadmium')])
print(f'  share missing by age: waist 70+ {109 / 961:.4f}, younger {_w_young.min():.4f}-{_w_young.max():.4f}; '
      f'sbp, chol, cadmium {_others.min():.4f}-{_others.max():.4f}')
assert (rh(_others.min(), 3), rh(_others.max(), 3)) == (0.027, 0.080)

# One column at a time: the table on the page, asserted cell by cell (rounded as printed).
_tab = {  # n, distinct, mean, median, sd, skew, min, max, decimals for mean/median/sd, for min/max
    'age': (5533, 63, 49.8, 51.0, 18.6, -0.06, 18, 80, 1, 0), 'sbp': (5247, 237, 126.4, 123.3, 20.1, 1.04, 72.7, 238.0, 1, 1),
    'dbp': (5232, 163, 72.5, 72.7, 12.0, 0.18, 8.0, 135.3, 1, 1), 'height': (5444, 505, 166.4, 165.9, 10.1, 0.14, 138.3, 197.7, 1, 1),
    'weight': (5444, 1022, 82.5, 78.9, 23.0, 1.12, 32.6, 242.6, 1, 1), 'bmi': (5434, 409, 29.7, 28.5, 7.4, 1.26, 14.2, 86.2, 1, 1),
    'waist': (5184, 810, 100.2, 98.9, 17.2, 0.48, 56.4, 169.5, 1, 1), 'hba1c': (5261, 94, 5.84, 5.60, 1.09, 3.19, 3.8, 16.2, 2, 1),
    'chol': (5176, 250, 186.9, 183.0, 41.2, 0.67, 76, 446, 1, 0), 'hdl': (5176, 107, 53.2, 51.0, 15.6, 1.31, 10, 189, 1, 0),
    'crp': (5146, 1191, 4.17, 1.94, 8.20, 7.89, 0.11, 182.82, 2, 2), 'cadmium': (5264, 287, 0.479, 0.310, 0.566, 5.30, 0.07, 13.03, 3, 2),
    'lead': (5264, 491, 1.25, 0.92, 1.41, 9.26, 0.05, 42.48, 2, 2), 'n_rx': (5524, 22, 2.30, 1, 3.08, 1.79, 0, 22, 2, 0)}
for c, (n_, k_, mu, med, sd_, sk, lo, hi, d1, d2) in _tab.items():
    x = A[c].dropna()
    got = (len(x), x.round(4).nunique(), rh(x.mean(), d1), rh(x.median(), d1), rh(x.std(), d1), rh(stats.skew(x), 2),
           rh(x.min(), d2), rh(x.max(), d2))
    assert got == (n_, k_, mu, med, sd_, sk, lo, hi), (c, got)
_hb = A.hba1c.dropna()
assert np.allclose(_hb * 10, np.round(_hb * 10))                        # one decimal place
# 1,839 of 5,247: 0.35049, printed 35.0% (the old page's 35.1% rounded the printed 0.3505)
assert int(((s % 2) == 0).sum()) == 1839 and rh(((s % 2) == 0).mean(), 3) == 0.350
assert (int((A.age == 80).sum()), int((A.age == 79).sum()), int((A.age == 78).sum())) == (382, 43, 43)
assert sorted(A.age.unique()) == list(range(18, 81))
assert int(A.cd_below.sum()) == 357 and rh(A.cd_below.sum() / A.cadmium.notna().sum(), 3) == 0.068
assert set(A.cadmium[A.cd_below].unique()) == {0.07} and A.cadmium[~A.cd_below].min() >= ed.CD_LOD
assert int(A.crp_below.sum()) == 12 and set(A.crp[A.crp_below].unique()) == {0.11}
assert int((_pb.LBDBPBLC == 1).sum()) == 1 and set(_pb.LBXBPB[_pb.LBDBPBLC == 1].unique()) == {0.05}
assert rh(ed.CD_LOD / math.sqrt(2), 4) == 0.0707
# What a log-axis histogram shows. An earlier drawing of univariate-grid.svg used 40 logarithmic bins from
# 10**log10(min) to 10**log10(max); for cadmium 10**log10(0.07) is 0.07000000000000002, above the stored 0.07, so
# np.histogram (and matplotlib's hist) left all 357 filled values out: bars 4,907 of 5,264 (and lead's maximum,
# 42.48, fell above the top edge). A check of bar totals against the count found it; the figure script now pins the
# end edges to the data and asserts the total. With pinned edges (as drawn now), cadmium's filled values form a bar
# of 357 followed by one empty bin; CRP's 12 and lead's 1 filled values do not stand apart, so only the flag column
# finds those.
_fig, _fixed = {}, {}
for c in ('cadmium', 'crp', 'lead'):
    x = A[c].dropna().to_numpy()
    e = np.logspace(np.log10(x.min()), np.log10(x.max()), 40)
    _fig[c] = int(np.histogram(x, e)[0].sum())
    e[0], e[-1] = x.min(), x.max()
    k_ = np.histogram(x, e)[0]
    assert k_.sum() == len(x)
    _fixed[c] = k_[:3].tolist()
print('  log-axis histograms, bar totals with unpinned edges (earlier drawing):', _fig,
      '; first three bins with pinned edges (as drawn):', _fixed)
assert _fig == {'cadmium': 4907, 'crp': 5146, 'lead': 5263}
_xl = A.lead.dropna().to_numpy()
assert 10 ** np.log10(_xl.max()) < _xl.max() == 42.48
assert _fixed == {'cadmium': [357, 0, 89], 'crp': [12, 6, 9], 'lead': [1, 1, 0]}
assert len(low) == 21 and rh(A.dbp.min(), 1) == 8.0
assert [round(v, 2) for v in A.weight.nlargest(1)] == [242.6] and rh(A.crp.max(), 2) == 182.82
assert rh((A.n_rx == 0).mean(), 3) == 0.414 and int((A.n_rx >= 10).sum()) == 199 and A.n_rx.max() == 22
assert tuple(rh(stats.skew(v), 2) for v in ln.values()) == (0.35, 0.34, 0.27)

# Pairs: Pearson against Spearman over all 91 pairs, and the log scale for cadmium and lead.
S_ = A[NUM].corr('spearman')
_gap = sorted(((S_.values[i, j] - R.values[i, j], NUM[i], NUM[j]) for i, j in zip(*iu)), key=lambda t: -abs(t[0]))
_n_gap = sum(abs(g) > 0.1 for g, _, _ in _gap)
_logcp = np.log(A[['cadmium', 'lead']].dropna()).corr().iloc[0, 1]
print(f'  pairs with |Spearman - Pearson| > 0.1: {_n_gap} of 91; largest {_gap[0][1]}-{_gap[0][2]} '
      f'(Pearson {R.loc["age", "lead"]:.3f}, Spearman {S_.loc["age", "lead"]:.3f}); '
      f'Pearson of log cadmium and log lead {_logcp:.3f}')
assert _n_gap == 12 and _gap[0][1:] == ('age', 'lead')
# in all 12 Spearman's coefficient is the larger in size, and each pair includes CRP, lead, cadmium or HbA1c
assert all(abs(S_.loc[a, b]) > abs(R.loc[a, b]) and {a, b} & {'crp', 'lead', 'cadmium', 'hba1c'} for _, a, b in _gap[:_n_gap])
assert (rh(R.loc['age', 'lead'], 3), rh(S_.loc['age', 'lead'], 3)) == (0.244, 0.486)
assert (rh(R.loc['cadmium', 'lead'], 3), rh(S_.loc['cadmium', 'lead'], 3), rh(_logcp, 3)) == (0.156, 0.358, 0.349)
assert (rh(R.loc['age', 'n_rx'], 3), rh(R.loc['hba1c', 'n_rx'], 3), rh(R.loc['age', 'sbp'], 3),
        rh(R.loc['sbp', 'dbp'], 3)) == (0.506, 0.336, 0.487, 0.453)
assert all(rh(R.loc[a, b], 3) in (0.905, 0.896, 0.894) for a, b in (('bmi', 'waist'), ('weight', 'waist'), ('weight', 'bmi')))
# age-n_rx is the strongest correlation of age with any other column
assert R['age'].drop('age').abs().idxmax() == 'n_rx'

# Groups: blood cadmium by smoking status (table, ratios, tail, fills, ages, other definitions).
_g = {g: Cd[Cd.smoking == g] for g in ('never', 'former', 'current')}
assert len(Cd) == 5264 and Cd.smoking.notna().all()
assert {g: (len(v), rh(v.cadmium.median(), 3), rh(res[g]['gmean'], 3), rh(res[g]['q'][0], 3), rh(res[g]['q'][1], 3),
            rh(v.cd_below.mean(), 3)) for g, v in _g.items()} == {
    'never': (3128, 0.240, 0.245, 0.160, 0.390, 0.093), 'former': (1218, 0.315, 0.307, 0.200, 0.480, 0.049),
    'current': (918, 0.930, 0.903, 0.570, 1.440, 0.007)}
assert rh(res['current']['median'] / res['never']['median'], 2) == 3.88
assert rh(res['current']['gmean'] / res['never']['gmean'], 2) == 3.68
_qr = (res['current']['q'][0] / res['never']['q'][0], res['current']['q'][1] / res['never']['q'][1])
assert (rh(_qr[0], 2), rh(_qr[1], 2)) == (3.56, 3.69)
assert int((top.smoking == 'current').sum()) == 19 and rh(cut, 2) == 1.45
assert rh((Cd[Cd.cadmium > cut].smoking == 'current').mean(), 3) == 0.858
assert rh((Cd.smoking == 'current').mean(), 3) == 0.174
_below_by = Cd[Cd.cd_below].smoking.value_counts().to_dict()
assert _below_by == {'never': 291, 'former': 60, 'current': 6}
_ages = {g: rh(v.age.mean(), 1) for g, v in _g.items()}
assert _ages == {'never': 47.5, 'former': 58.5, 'current': 47.4}
# The documentation's "smokers" against "nonsmokers": current smokers against never and former together.
_non = Cd[Cd.smoking != 'current'].cadmium
_cur = _g['current'].cadmium
_r_med_non = _cur.median() / _non.median()
_r_gm_non = np.exp(np.log(_cur).mean() - np.log(_non).mean())
print(f'  current against never and former together (n {len(_non)}): median {_non.median():.3f}, '
      f'ratio of medians {_r_med_non:.3f}, of geometric means {_r_gm_non:.3f}')
assert len(_non) == 4346 and rh(_non.median(), 3) == 0.260 and rh(_r_med_non, 2) == 3.58 and rh(_r_gm_non, 2) == 3.46
# Leads among never smokers (not tested here), with the mean ages of the two sexes beside them.
_nv = _g['never']
assert rh(stats.spearmanr(_nv.age, _nv.cadmium)[0], 3) == 0.306
_nvs = A[(A.smoking == 'never') & A.cadmium.notna()]
_wn, _mn = _nvs[_nvs.sex == 2], _nvs[_nvs.sex == 1]
print(f'  never smokers: women n {len(_wn)} mean age {_wn.age.mean():.2f}, men n {len(_mn)} mean age {_mn.age.mean():.2f}')
assert (rh(_wn.cadmium.median(), 3), rh(_mn.cadmium.median(), 3)) == (0.290, 0.190)
assert (len(_wn), len(_mn), rh(_wn.age.mean(), 1), rh(_mn.age.mean(), 1)) == (1890, 1238, 48.5, 46.0)
# Worked problem 2: both medians are unchanged by the fill, and the never smokers' count below the limit.
assert len(set(round(r_['current'][0], 6) for r_ in res2.values())) == 1
assert (int(nv_.cd_below.sum()), len(nv_)) == (291, 3128)
assert (rh(res2['LOD/sqrt2']['never'][0], 3), rh(res2['LOD/sqrt2']['current'][0], 3)) == (0.240, 0.930)
# Skewness conventions: the table uses scipy.stats.skew's default (bias=True); pandas' Series.skew() is the
# bias-corrected version (equal to bias=False), checked on every numerical column.
for c in NUM:
    x = A[c].dropna()
    assert math.isclose(x.skew(), stats.skew(x, bias=False), rel_tol=1e-9) and x.skew() != stats.skew(x)
assert rh(262 / len(A), 3) == 0.047
# Of the 21 diastolic means below 40 mm Hg, 8 involve a reading of 0 treated as missing; 13 are means of low
# nonzero readings (the old page's list said all of them arose from zeros).
_low40 = (A.dbp < 40).to_numpy()
assert int(_low40.sum()) == 21 and int((_low40 & (_di == 0).any(axis=1).to_numpy()).sum()) == 8
# Fix round (Dec 2026): "twice as often from 70" (summary) against the younger groups pooled, and the grid's bins.
_wy = (int(_mc['waist'][0][:-1].sum()), int(_mc['waist'][1][:-1].sum()))
print(f'  fix round: waist missing under 70 {_wy[0]} of {_wy[1]} ({_wy[0] / _wy[1]:.4f}); 70+ / under 70 '
      f'{(109 / 961) / (_wy[0] / _wy[1]):.3f}; log-axis grid: 40 edges, 39 bins')
assert _wy == (240, 4572) and rh((109 / 961) / (240 / 4572), 2) == 2.16
assert len(np.logspace(0, 1, 40)) - 1 == 39
print('  revision asserts passed')
