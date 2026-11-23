"""Numbers for /library/pandas.

Data: NHANES 2017-2018 DEMO_J and BPX_J and the adults of exploredata.adults() (public CDC files,
pinned by SHA-256). Index alignment, dtypes (float NaN, nullable Int64, strings, categories),
loc against iloc, operator precedence in Boolean masks, copy-on-write, a method chain, and
row-wise apply timed against vectorized arithmetic (best of 5 repeats, reported as a ratio).
The article reports a run under pandas 2.2 and one under pandas 3.1; the outputs differ only
where noted. No randomness.

Run: python tools/experiments/data-science/pandas-package.py
(Not pandas.py: a file of that name here would shadow the real pandas for every script in this
folder.)
"""
import os
import platform
import sys
import timeit
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exploredata as ed  # noqa: E402

print('Python', platform.python_version(), '| pandas', pd.__version__, '| NumPy', np.__version__)

demo = ed.sd.read_xpt('DEMO_J.xpt')
bpx = ed.sd.read_xpt('BPX_J.xpt')
adults = ed.adults()

print('\n=== Alignment by label ===')
age = demo.set_index(demo.SEQN.astype(int)).RIDAGEYR
sys1 = bpx.set_index(bpx.SEQN.astype(int)).BPXSY1
print('age: length', len(age), '| first systolic: length', len(sys1), 'non-missing', int(sys1.notna().sum()))
ratio = sys1 / age
print('sys1 / age: length', len(ratio), '| non-missing', int(ratio.notna().sum()),
      '| index is the union:', ratio.index.equals(age.index.union(sys1.index)))
try:
    sys1.to_numpy() / age.to_numpy()
except ValueError as e:
    print('same division on bare arrays -> ValueError:', e)
rev = sys1.iloc[::-1]
print('reversed order still aligns:', bool(((sys1 - rev).dropna() == 0).all()))
print('age.index.is_unique:', age.index.is_unique, '| age.loc[93705]:', age.loc[93705])

print('\n=== dtypes ===')
print('BPX_J dtypes:', dict(bpx.dtypes.astype(str).value_counts()))
print('SEQN as read:', bpx.SEQN.dtype, bpx.SEQN.iloc[0])
s = bpx.BPXSY1
print('BPXSY1 dtype', s.dtype, '| NaN count', int(s.isna().sum()))
try:
    s.astype('int64')
except Exception as e:  # noqa: BLE001
    print('astype(int64) ->', type(e).__name__ + ':', e)
si = s.astype('Int64')
print('astype(Int64): dtype', si.dtype, '| missing shown as', si[si.isna()].iloc[0], '| mean', round(float(si.mean()), 2))
print('nullable arithmetic: pd.NA + 1 =', pd.NA + 1, '| pd.NA == pd.NA ->', pd.NA == pd.NA)
print('smoking dtype', adults.smoking.dtype, '| values', adults.smoking.dropna().unique().tolist())
mem_obj = adults.smoking.memory_usage(deep=True, index=False)
cat = adults.smoking.astype('category')
mem_cat = cat.memory_usage(deep=True, index=False)
print(f'smoking memory: {mem_obj:,} bytes as {adults.smoking.dtype}, {mem_cat:,} as category; codes dtype {cat.cat.codes.dtype}')
print('convert_dtypes on a slice:', dict(adults[['seqn', 'sbp', 'smoking', 'cd_below']].convert_dtypes().dtypes.astype(str)))

print('\n=== loc and iloc ===')
print('adults.loc[0:2] rows', len(adults.loc[0:2]), '| adults.iloc[0:2] rows', len(adults.iloc[0:2]))
srt = adults.sort_values('sbp', ascending=False)
print('after sorting by sbp: first labels', srt.index[:3].tolist(), '| srt.iloc[0:3] seqn', srt.iloc[0:3].seqn.tolist())
print('srt.loc[0:2] rows (label 0 up to label 2 in sorted order):', len(srt.loc[0:2]))
labels = [0, 1, 2]
print("srt.loc[labels] seqn:", srt.loc[labels].seqn.tolist())

print('\n=== Masks and precedence ===')
try:
    adults[adults.age >= 60 & adults.sex == 2]
except Exception as e:  # noqa: BLE001
    print('adults[adults.age >= 60 & adults.sex == 2] ->', type(e).__name__ + ':', e)
ok = adults[(adults.age >= 60) & (adults.sex == 2)]
print('with parentheses:', len(ok), 'women aged 60 and over')
try:
    adults[(adults.age >= 60) and (adults.sex == 2)]
except ValueError as e:
    print('`and` instead of & -> ValueError:', e)
print('query:', len(adults.query('age >= 60 and sex == 2')))
hi = adults.sbp >= 130
print('~ on a mask with missing sbp: sbp >= 130', int(hi.sum()), '| ~(sbp >= 130)', int((~hi).sum()),
      '| sbp < 130', int((adults.sbp < 130).sum()), '| missing sbp', int(adults.sbp.isna().sum()))

print('\n=== Copy-on-write ===')
df = adults[['seqn', 'age', 'sbp']].head(3).copy()
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    col = df['sbp']
    col.iloc[0] = 0.0
print('after col = df["sbp"]; col.iloc[0] = 0 -> df.sbp[0] =', df['sbp'].iloc[0], '| warnings', sorted({x.category.__name__ for x in w}))
df = adults[['seqn', 'age', 'sbp']].head(3).copy()
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    df['sbp'][df['age'] >= 60] = 0.0
print('chained df["sbp"][df["age"] >= 60] = 0 ->', df['sbp'].round(1).tolist(), '| warnings', sorted({x.category.__name__ for x in w}))
df.loc[df['age'] >= 60, 'sbp'] = 0.0
print('df.loc[df["age"] >= 60, "sbp"] = 0 ->', df['sbp'].round(1).tolist())
arr = adults['age'].to_numpy()
print('to_numpy() of a column writeable:', arr.flags.writeable)
print('sort_values(inplace=True) returns', df.sort_values('sbp', inplace=True))

print('\n=== Missing values ===')
print('mean skips NaN:', round(adults.sbp.mean(), 2), '| skipna=False:', adults.sbp.mean(skipna=False), '| count', adults.sbp.count(), 'of', len(adults))
print('missing per column (top 4):', adults.isna().sum().sort_values(ascending=False).head(4).to_dict())

print('\n=== A method chain ===')
table = (
    adults
    .dropna(subset=['sbp'])
    .assign(age_group=lambda d: pd.cut(d.age, [17, 39, 59, 80], labels=['18-39', '40-59', '60+']),
            sex=lambda d: d.sex.map({1: 'male', 2: 'female'}))
    .groupby(['age_group', 'sex'], observed=True)
    .sbp.agg(['count', 'mean'])
    .round(1)
    .unstack('sex')
)
print(table)

print('\n=== apply against vectorized ===')
sub = adults[['weight', 'height', 'bmi']].dropna()
row = sub.apply(lambda r: r.weight / (r.height / 100) ** 2, axis=1)
vec = sub.weight / (sub.height / 100) ** 2
print('rows', len(sub), '| apply equals vectorized:', bool(np.allclose(row, vec)),
      '| max |computed - published BMI|', round(float((vec - sub.bmi).abs().max()), 3))
t_row = min(timeit.repeat(lambda: sub.apply(lambda r: r.weight / (r.height / 100) ** 2, axis=1), number=3, repeat=5)) / 3
t_vec = min(timeit.repeat(lambda: sub.weight / (sub.height / 100) ** 2, number=200, repeat=5)) / 200
print(f'apply {t_row * 1e3:.1f} ms, vectorized {t_vec * 1e6:.0f} us, ratio {t_row / t_vec:.0f}')

print('\n== Review pass (Nov 2026)')

print('\n-- Worked problem 1: why the quotient has 9,254 entries and 6,302 numbers --')
in_demo = set(age.index)
in_bpx = set(sys1.index)
print('BPX respondents also in DEMO:', in_bpx <= in_demo, '| ages missing:', int(age.isna().sum()),
      '| age 0 with a reading:', int(((age == 0) & sys1.reindex(age.index).notna()).sum()),
      '| infinite quotients:', int(np.isinf(ratio).sum()))
assert in_bpx <= in_demo and len(in_demo | in_bpx) == len(age) == 9254
assert int(age.isna().sum()) == 0 and int(np.isinf(ratio).sum()) == 0
assert int(ratio.notna().sum()) == int(sys1.notna().sum()) == 6302
print('youngest age with a first systolic reading:', int(age[sys1.reindex(age.index).notna()].min()))

print('\n-- Worked problem 2: counting the rows of srt.loc[0:2] --')
p0, p2 = srt.index.get_loc(0), srt.index.get_loc(2)
print('position of label 0:', p0, '| of label 2:', p2, '| p2 - p0 + 1 =', p2 - p0 + 1)
assert len(srt.loc[0:2]) == p2 - p0 + 1 == 1022
print('srt.loc[2:0] rows:', len(srt.loc[2:0]), '(label 2 comes after label 0, so the slice is empty)')
assert p2 > p0 and len(srt.loc[2:0]) == 0
dup = srt.copy()
dup.index = [0] + list(dup.index[1:])          # a second row labeled 0, index not monotonic
try:
    dup.loc[0:2]
    print('duplicate label: slice worked')
    dup_msg = None
except KeyError as e:
    dup_msg = str(e)
    print('duplicate, unsorted label 0 -> KeyError:', dup_msg)
assert dup_msg is not None
print('dup.loc[0] returns', len(dup.loc[0]), 'rows (labels need not be unique)')
assert len(dup.loc[0]) == 2

print('\n-- Worked problem 3: what the unparenthesized mask actually computes --')
inner = 60 & adults.sex
print('values of 60 & sex:', sorted(inner.unique().tolist()), '| 60 in binary', bin(60))
assert set(inner.unique().tolist()) == {0}
left = adults.age >= inner
print('first comparison, age >= (60 & sex): True for', int(left.sum()), 'of', len(adults))
assert bool(left.all())
print('label 0 is', int(srt.loc[0, 'seqn']), 'with sbp', srt.loc[0, 'sbp'], '| isin(range(3)) rows:', len(srt[srt.index.isin(range(3))]))
assert int(srt.loc[0, 'seqn']) == 93705 and srt.loc[0, 'sbp'] == 202.0 and len(srt[srt.index.isin(range(3))]) == 3
assert int(age[sys1.reindex(age.index).notna()].min()) == 8
print('True | pd.NA ->', True | pd.NA, '| False & pd.NA ->', False & pd.NA, '| True & pd.NA ->', True & pd.NA)
assert (True | pd.NA) is True and (False & pd.NA) is False and (True & pd.NA) is pd.NA
adj = pd.Series(range(5), index=[3, 0, 0, 1, 2])
print('adjacent duplicate 0 in [3, 0, 0, 1, 2]: loc[0:2] rows', len(adj.loc[0:2]))
assert len(adj.loc[0:2]) == 4
assert int(dup.index.get_indexer_for([0]).tolist() == [0, 21]) == 1
print('np.nan != np.nan:', np.nan != np.nan)
assert (np.nan != np.nan) and not (np.nan == np.nan)
