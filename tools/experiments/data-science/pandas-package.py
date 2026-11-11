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
