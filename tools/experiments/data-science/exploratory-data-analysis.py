"""Numbers for the Library article exploratory-data-analysis.

A systematic first look at a table of NHANES 2017-2018 adults joined from nine public files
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
