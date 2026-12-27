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

print('\n== Review pass (Dec 2026): silent failures and the checks that catch them')
import importlib.util  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from pandas.api.types import is_string_dtype  # noqa: E402
PD3 = int(pd.__version__.split('.')[0]) >= 3
print('pandas 3 or later:', PD3, '| pyarrow installed:', importlib.util.find_spec('pyarrow') is not None,
      '| numexpr installed:', importlib.util.find_spec('numexpr') is not None)
assert importlib.util.find_spec('pyarrow') is None   # the page's string memory figures assume no PyArrow


def r2(x):
    return float(Decimal(repr(float(x))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


print('\n-- Values the page prints, asserted (both versions unless noted) --')
assert len(age) == 9254 and len(sys1) == 8704 and int(sys1.notna().sum()) == 6302
assert len(ratio) == 9254 and int(ratio.notna().sum()) == 6302 and ratio.index.equals(age.index.union(sys1.index))
assert age.index.is_unique and age.loc[93705] == 66
assert bool(((sys1 - rev).dropna() == 0).all())
assert set(bpx.dtypes.astype(str)) == {'float64'} and bpx.shape[1] == 21 and bpx.SEQN.iloc[0] == 93703.0
assert s.dtype == 'float64' and int(s.isna().sum()) == 2402
assert r2(si.mean()) == 121.33 and si.isna().sum() == 2402
assert (pd.NA + 1) is pd.NA and (pd.NA == pd.NA) is pd.NA
assert (np.nan == np.nan) is False and (np.nan != np.nan) is True
assert mem_obj == 301986 and adults.smoking.notna().sum() + adults.smoking.isna().sum() == len(adults) == 5533
assert mem_cat == (5698 if PD3 else 5806) and str(cat.cat.codes.dtype) == 'int8'
assert str(adults.smoking.dtype) == ('str' if PD3 else 'object')
assert str(pd.Series(['a', 'b']).dtype) == ('str' if PD3 else 'object')
assert dict(adults[['seqn', 'sbp', 'smoking', 'cd_below']].convert_dtypes().dtypes.astype(str)) == \
    {'seqn': 'Int64', 'sbp': 'Float64', 'smoking': 'string', 'cd_below': 'boolean'}
assert len(adults.loc[0:2]) == 3 and len(adults.iloc[0:2]) == 2
assert srt.index[:3].tolist() == [3174, 846, 5176] and srt.loc[labels].seqn.tolist() == [93705, 93706, 93708]
assert len(ok) == 996 == len(adults.query('age >= 60 and sex == 2'))
assert int(hi.sum()) == 1900 and int((~hi).sum()) == 3633 and int((adults.sbp < 130).sum()) == 3347
assert int(adults.sbp.isna().sum()) == 286
assert r2(adults.sbp.mean()) == 126.36 and adults.sbp.count() == 5247 and np.isnan(adults.sbp.mean(skipna=False))
assert adults.isna().sum().sort_values(ascending=False).head(4).to_dict() == {'crp': 387, 'chol': 357, 'hdl': 357, 'waist': 349}
assert table[('count', 'female')].tolist() == [921, 836, 943] and table[('count', 'male')].tolist() == [824, 743, 980]
assert table[('mean', 'female')].tolist() == [110.8, 126.2, 138.8] and table[('mean', 'male')].tolist() == [119.3, 126.5, 134.9]
assert len(sub) == 5434 and np.allclose(row, vec) and round(float((vec - sub.bmi).abs().max()), 3) == 0.05
assert float((vec - sub.bmi).abs().max()) <= 0.05 + 1e-9
print('all printed values asserted')

print('\n-- Opening: the same division on the files\' row numbers --')
q = bpx.BPXSY1 / demo.RIDAGEYR           # both tables keep the default index 0, 1, 2, ...
n_num, n_inf = int(q.notna().sum()), int(np.isinf(q).sum())
pairs = q.notna()
same_person = int((bpx.SEQN.reindex(q.index[pairs]).to_numpy() == demo.SEQN.reindex(q.index[pairs]).to_numpy()).sum())
agree_rows = bpx.SEQN.to_numpy() == demo.SEQN.to_numpy()[:len(bpx)]
first_off = int(np.argmin(agree_rows))
print('entries', len(q), '| non-missing', n_num, '| infinite', n_inf, '| non-missing entries that pair a person with their own age:', same_person)
print('rows where the two files hold the same respondent:', int(agree_rows.sum()), 'of', len(bpx), '| first row that differs:', first_off,
      '| demographics respondent there is examined:', bool(demo.SEQN.iloc[first_off] in set(bpx.SEQN)))
assert len(q) == 9254 and n_num == 6302 and n_inf == 236 and same_person == 21
assert int(agree_rows.sum()) == 31 and first_off == 31 and demo.SEQN.iloc[first_off] not in set(bpx.SEQN)
assert n_inf == int((bpx.BPXSY1.notna() & (demo.RIDAGEYR.iloc[:len(bpx)].to_numpy() == 0)).sum())
print('check 1, count of numbers against 6,302: passes on both divisions (', n_num, int(ratio.notna().sum()), ')')
print('check 2, no infinite entries: passes on the labeled division, fails here (', n_inf, ')')
key_ok = bool((bpx.SEQN.to_numpy() == demo.SEQN.reindex(bpx.index).to_numpy()).all())
print('check 3, keys of the rows paired agree: labeled division True by construction | row-number division', key_ok)
assert not key_ok

print('\n-- Labels of different types --')
sys1f = bpx.set_index(bpx.SEQN).BPXSY1                         # float labels 93705.0
qf = sys1f / age
print('float labels against integer labels: entries', len(qf), '| non-missing', int(qf.notna().sum()))
assert len(qf) == 9254 and int(qf.notna().sum()) == 6302     # equal values match: no failure
sys1s = bpx.set_index(bpx.SEQN.astype(int).astype(str)).BPXSY1   # text labels '93705'
qs = sys1s / age
print('text labels against integer labels: entries', len(qs), '| non-missing', int(qs.notna().sum()),
      '| share of labels found in the other index', float(sys1s.index.isin(age.index).mean()))
assert len(qs) == 9254 + 8704 and int(qs.notna().sum()) == 0 and not sys1s.index.isin(age.index).any()
assert bool(sys1.index.isin(age.index).all())

print('\n-- Finding text columns across versions --')
by_object = [c for c in adults.columns if adults[c].dtype == object]
by_check = [c for c in adults.columns if is_string_dtype(adults[c].dtype)]
print('columns with dtype == object:', by_object, '| is_string_dtype(dtype):', by_check)
assert by_object == ([] if PD3 else ['smoking']) and by_check == ['smoking']
mixed = pd.Series([pd.Timestamp('2018-01-01'), 3.5], dtype=object)
print('is_string_dtype on an object column holding a timestamp and a float:', is_string_dtype(mixed.dtype),
      '| on the Series itself:', is_string_dtype(mixed))
assert is_string_dtype(mixed.dtype) and not is_string_dtype(mixed)

print('\n-- Label slices on a reordered index --')
print('index monotonic increasing: adults', adults.index.is_monotonic_increasing, '| srt', srt.index.is_monotonic_increasing)
assert adults.index.is_monotonic_increasing and not srt.index.is_monotonic_increasing

print('\n-- Masks with missing values: the three groups must add to the rows --')
lo = adults.sbp < 130
na = adults.sbp.isna()
print('sbp >= 130:', int(hi.sum()), '+ sbp < 130:', int(lo.sum()), '+ missing:', int(na.sum()), '=', int(hi.sum() + lo.sum() + na.sum()), 'of', len(adults))
assert int(hi.sum() + lo.sum() + na.sum()) == len(adults) and int((~hi).sum() - lo.sum()) == int(na.sum())

print('\n-- The chain\'s counts against known totals --')
tot = table['count'].sum(axis=1).tolist()
print('adults with a reading per age group:', tot, '| all:', int(table['count'].to_numpy().sum()), '| sbp.count():', adults.sbp.count())
assert tot == [1745, 1579, 1923] and int(table['count'].to_numpy().sum()) == adults.sbp.count() == 5247

print('\n-- Warnings as errors on the copy-on-write examples --')


def as_error(step):
    d = adults[['seqn', 'age', 'sbp']].head(3).copy()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            step(d)
        return 'no warning', d['sbp'].round(1).tolist()
    except Warning as e:  # noqa: PERF203
        return type(e).__name__, d['sbp'].round(1).tolist()


def via_column(d):
    col = d['sbp']
    col.iloc[0] = 0.0


def chained(d):
    d['sbp'][d['age'] >= 60] = 0.0


def with_loc(d):
    d.loc[d['age'] >= 60, 'sbp'] = 0.0


r_col, r_ch, r_loc = as_error(via_column), as_error(chained), as_error(with_loc)
print('col = df["sbp"]; col.iloc[0] = 0 ->', r_col)
print('df["sbp"][df["age"] >= 60] = 0 ->', r_ch)
print('df.loc[df["age"] >= 60, "sbp"] = 0 ->', r_loc)
assert r_ch[0] == ('ChainedAssignmentError' if PD3 else 'FutureWarning')
assert r_col[0] == ('no warning' if PD3 else 'SettingWithCopyWarning')
assert r_loc == ('no warning', [0.0, 111.3, 0.0])
expected = [0.0, 111.3, 0.0]                      # by hand: the first and third respondents are 66
print('check by value after the loc assignment:', r_loc[1] == expected)

print('\n-- The chain\'s means: men minus women, unrounded --')
_a = adults.dropna(subset=['sbp'])
_g = pd.cut(_a.age, [17, 39, 59, 80], labels=['18-39', '40-59', '60+'])
_m = _a.groupby([_g, _a.sex], observed=True).sbp.mean().unstack()
gap = (_m[1] - _m[2]).tolist()
print('men minus women, mm Hg, by age group:', [round(x, 4) for x in gap])
assert [float(Decimal(repr(x)).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)) for x in gap] == [8.5, 0.3, -3.9]

print('\n-- Fix round: the version table, rows 4 to 7, asserted (warnings recorded, not raised) --')


def recorded(step):
    d = adults[['seqn', 'age', 'sbp']].head(3).copy()
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter('always')
        out = step(d)
    return d['sbp'].round(1).tolist(), sorted({x.category.__name__ for x in rec}), out


col_vals, col_warn, _ = recorded(via_column)
col_expected = [0.0, 111.3, 141.0]              # by hand: the col route sets row 0 only
col_check = col_vals == col_expected
print('row 4, col route: df.sbp ->', col_vals, '| warnings', col_warn, '| value check [0, 111.3, 141] passes:', col_check)
assert col_check is (not PD3)
assert col_vals == ([202.0, 111.3, 141.0] if PD3 else col_expected)
assert col_warn == ([] if PD3 else ['SettingWithCopyWarning'])
ch_vals, ch_warn, _ = recorded(chained)
print('row 5, chained assignment: df.sbp ->', ch_vals, '| warnings', ch_warn)
assert ch_vals == ([202.0, 111.3, 141.0] if PD3 else [0.0, 111.3, 0.0])
assert ch_warn == (['ChainedAssignmentError'] if PD3 else ['FutureWarning', 'SettingWithCopyWarning'])
print('row 6, adults["age"].to_numpy() writeable:', arr.flags.writeable)
assert arr.flags.writeable is (not PD3)
_, srt_warn, srt_ret = recorded(lambda d: d.sort_values('sbp', inplace=True))
print('row 7, sort_values(inplace=True) returns', srt_ret, '| warnings', srt_warn)
assert srt_ret is None and srt_warn == (['Pandas4Warning'] if PD3 else [])
