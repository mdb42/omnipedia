"""Numbers for /library/data-engineering.

Data (public, pinned by SHA-256 in dsdata.py and the Applied Statistics helpers):
- NCHS Weekly Counts of Deaths by State and Select Causes, 2014-2019 (data.cdc.gov 3yf8-kanr);
- NHANES 2017-2018 DEMO_J and BPX_J; Census Bureau Vintage 2019 state totals.
File sizes and compression of row and column layouts (zlib, level 9), what a CSV round trip
keeps and loses, content hashes, a schema check, an extract-load-transform pass through
SQLite (Python's sqlite3), a star schema, and the same aggregate as map and reduce steps.
Deterministic (no randomness). Writes data/data-engineering.json.

Run: python tools/experiments/data-science/data-engineering.py
"""
import hashlib
import io
import os
import sqlite3
import sys
import zlib
from collections import defaultdict

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsdata as ds  # noqa: E402

ds._statdata()
import distdata  # noqa: E402

SLUG = 'data-engineering'
out = {}

print('=== Files and hashes ===')
paths = {'DEMO_J.xpt': ds.nhanes_path('DEMO_J.xpt'), 'BPX_J.xpt': ds.nhanes_path('BPX_J.xpt'),
         'nst-est2019-alldata.csv': ds.census_2019_path()}
wpath = distdata.weekly_path()
ds.weekly_deaths_raw()
paths['weekly deaths CSV'] = wpath
files = {}
for k, p in paths.items():
    b = p.read_bytes()
    files[k] = dict(bytes=len(b), sha256=hashlib.sha256(b).hexdigest())
    print(k, files[k])
out['files'] = files

print('\n=== Hashing the parsed table instead of the file ===')
wd = distdata.weekly_deaths()
canon = wd.to_csv(index=False, lineterminator='\n')
h1 = hashlib.sha256(canon.encode()).hexdigest()
wd2 = wd.copy()
wd2.loc[0, 'allcause'] += 1
h2 = hashlib.sha256(wd2.to_csv(index=False, lineterminator='\n').encode()).hexdigest()
print('canonical table', wd.shape, h1, '\none count changed by 1:', h2)
diff_bits = bin(int(h1, 16) ^ int(h2, 16)).count('1')
print('bits that differ between the two digests: %d of 256' % diff_bits)
out['table_hash'] = dict(shape=list(wd.shape), h1=h1, h2=h2, diff_bits=diff_bits, pinned=distdata.WEEKLY_SHA)

print('\n=== Row layout against column layout ===')
# the v3 export quotes every field and writes counts with thousands separators ("3,381"),
# so the counts are parsed with thousands=',' (distdata.weekly_raw); see the last block below
raw = distdata.weekly_raw()
text = wpath.read_bytes()
row_z = len(zlib.compress(text, 9))
# each column's fields as the csv module reads them from the file: the quotes around every field
# removed, the text otherwise as written, thousands separators included (not as pandas re-renders
# them, which would turn 123 into "123.0" and blanks into "nan")
import csv  # noqa: E402
import io  # noqa: E402
fields = list(csv.reader(io.StringIO(text.decode('utf-8'))))
assert fields[0] == list(raw.columns) and len(fields) - 1 == len(raw)
col_parts = {c: '\n'.join(r[j] for r in fields[1:]).encode() for j, c in enumerate(raw.columns)}
col_z = {c: len(zlib.compress(v, 9)) for c, v in col_parts.items()}
col_raw = sum(len(v) for v in col_parts.values())
print('CSV %d bytes; compressed as rows %d; as separate columns %d (uncompressed column text %d)' % (
    len(text), row_z, sum(col_z.values()), col_raw))
one = 'All  Cause'
print('reading one column: compressed column %d bytes vs whole compressed file %d' % (col_z[one], row_z))
sorted_cols = {c: v for c, v in sorted(col_z.items(), key=lambda kv: kv[1])}
print('smallest compressed columns', list(sorted_cols.items())[:4])
print('largest', list(sorted_cols.items())[-3:])
out['layout'] = dict(csv=len(text), row_z=row_z, col_z=sum(col_z.values()), one_col=col_z[one],
                     flag_col=col_z['flag_sept'], date_col=col_z['Week Ending Date'], jur_col=col_z['Jurisdiction of Occurrence'],
                     n_cols=len(raw.columns))

print('\n=== What a CSV round trip keeps ===')
demo = ds.nhanes('DEMO_J.xpt')
bpx = ds.nhanes('BPX_J.xpt')
t = demo[['SEQN', 'RIAGENDR', 'RIDAGEYR']].merge(bpx[['SEQN', 'BPXSY1', 'BPXDI1']], on='SEQN')
t = t[t.RIDAGEYR >= 18].reset_index(drop=True)
t = t.astype({'SEQN': 'int64', 'RIDAGEYR': 'int64'})
t['sex'] = pd.Categorical(t.RIAGENDR.map({1: 'male', 2: 'female'}), categories=['female', 'male'])
t['exam_date'] = pd.Timestamp('2018-01-01')
t['reading_ok'] = t.BPXSY1.notna()
t['ratio'] = t.BPXDI1 / t.BPXSY1
t = t.drop(columns='RIAGENDR')
before = t.dtypes.astype(str).to_dict()
buf = io.StringIO()
t.to_csv(buf, index=False)
csv_text = buf.getvalue()
back = pd.read_csv(io.StringIO(csv_text))
after = back.dtypes.astype(str).to_dict()
print('before', before)
print('after ', after)
exact = bool(np.array_equal(t.ratio.to_numpy(), back.ratio.to_numpy(), equal_nan=True))
both_ok = t.ratio.notna()
ndiff = int((t.ratio[both_ok].to_numpy() != back.ratio[both_ok].to_numpy()).sum())
maxrel = float(np.max(np.abs(t.ratio[both_ok].to_numpy() - back.ratio[both_ok].to_numpy())))
back_rt = pd.read_csv(io.StringIO(csv_text), float_precision='round_trip')
exact_rt = bool(np.array_equal(t.ratio.to_numpy(), back_rt.ratio.to_numpy(), equal_nan=True))
print('ratio column identical after round trip:', exact, '; values that differ %d of %d, largest absolute difference %.2e;'
      ' with float_precision=round_trip identical: %s' % (ndiff, int(both_ok.sum()), maxrel, exact_rt), ' csv bytes', len(csv_text))
print(csv_text.splitlines()[0])
print(csv_text.splitlines()[1])
out['roundtrip'] = dict(before=before, after=after, ratio_exact=exact, ratio_ndiff=ndiff, ratio_n=int(both_ok.sum()), ratio_maxrel=maxrel, exact_rt=exact_rt, rows=len(t), bytes=len(csv_text),
                        header=csv_text.splitlines()[0], line1=csv_text.splitlines()[1])

print('\n=== A schema check ===')
tbl = demo[['SEQN', 'RIAGENDR', 'RIDAGEYR']].merge(bpx[['SEQN'] + [f'BPXSY{i}' for i in (1, 2, 3)] + [f'BPXDI{i}' for i in (1, 2, 3)]], on='SEQN')
whq = ds.nhanes('WHQ_J.xpt')
checks = {
    'SEQN unique': int(tbl.SEQN.duplicated().sum()),
    'sex in {1, 2}': int((~tbl.RIAGENDR.isin([1, 2])).sum()),
    'age 0-80': int((~tbl.RIDAGEYR.between(0, 80)).sum()),
    'systolic even, 60-260 or blank': int(sum((tbl[c].notna() & ~(tbl[c].between(60, 260) & (tbl[c] % 2 == 0))).sum()
                                              for c in ['BPXSY1', 'BPXSY2', 'BPXSY3'])),
    'diastolic below systolic': int(sum((tbl[f'BPXDI{i}'] >= tbl[f'BPXSY{i}']).sum() for i in (1, 2, 3))),
    'self-reported weight 50-700 lb or blank': int((whq.WHD020.notna() & ~whq.WHD020.between(50, 700)).sum()),
}
for k, v in checks.items():
    print(f'  {k}: {v} violations')
out['schema'] = checks

print('\n=== Extract, load, transform with SQLite ===')
con = sqlite3.connect(':memory:')
raw_load = raw.rename(columns=lambda c: ''.join(ch if ch.isalnum() else '_' for ch in c.lower()).strip('_'))
raw_load.to_sql('weekly_raw', con, index=False)
n_loaded = con.execute('select count(*) from weekly_raw').fetchone()[0]
q = """
select case when jurisdiction_of_occurrence = 'New York City' then 'New York'
            else jurisdiction_of_occurrence end as name,
       sum(all__cause) as deaths
from weekly_raw
where mmwr_year = 2019 and jurisdiction_of_occurrence not in ('United States')
group by 1
order by 1
"""
sql = pd.read_sql_query(q, con)
pd_way = raw[(raw['MMWR Year'] == 2019) & (raw['Jurisdiction of Occurrence'] != 'United States')] \
    .assign(name=lambda d: d['Jurisdiction of Occurrence'].replace({'New York City': 'New York'})) \
    .groupby('name', as_index=False)['All  Cause'].sum().rename(columns={'All  Cause': 'deaths'})
agree = bool((sql.deaths.to_numpy() == pd_way.deaths.to_numpy()).all() and (sql.name == pd_way.name).all())
print('rows loaded', n_loaded, 'columns', len(raw_load.columns), 'result rows', len(sql), 'agrees with pandas:', agree)
print('renamed column for All  Cause:', [c for c in raw_load.columns if c.startswith('all')])
out['elt'] = dict(loaded=int(n_loaded), result=len(sql), agree=agree, cols=list(raw_load.columns[:6]))

print('\n=== A star schema for the weekly counts ===')
causes = [c for c in raw.columns if '(' in c] + ['All  Cause', 'Natural Cause']
fact = raw.melt(id_vars=['Jurisdiction of Occurrence', 'MMWR Year', 'MMWR Week'], value_vars=causes,
                var_name='cause', value_name='deaths')
jur = pd.DataFrame({'name': sorted(raw['Jurisdiction of Occurrence'].unique())})
jur['jurisdiction_id'] = range(1, len(jur) + 1)
wk = raw[['MMWR Year', 'MMWR Week', 'Week Ending Date']].drop_duplicates().sort_values(['MMWR Year', 'MMWR Week'])
wk['week_id'] = range(1, len(wk) + 1)
cz = pd.DataFrame({'cause': causes})
cz['cause_id'] = range(1, len(cz) + 1)
f = fact.merge(jur, left_on='Jurisdiction of Occurrence', right_on='name', validate='many_to_one') \
    .merge(wk[['MMWR Year', 'MMWR Week', 'week_id']], on=['MMWR Year', 'MMWR Week'], validate='many_to_one') \
    .merge(cz, on='cause', validate='many_to_one')[['jurisdiction_id', 'week_id', 'cause_id', 'deaths']]
print('fact', f.shape, 'jurisdiction dim', jur.shape, 'week dim', wk.shape, 'cause dim', cz.shape)
out['star'] = dict(fact=list(f.shape), jur=len(jur), week=len(wk), cause=len(cz))

print('\n=== Map and reduce ===')
rows = raw[raw['MMWR Year'] == 2019][['Jurisdiction of Occurrence', 'All  Cause']].itertuples(index=False)
pairs = [(j_, d) for j_, d in rows]                      # map: one (key, value) pair per record
groups = defaultdict(list)
for k, v in pairs:                                     # shuffle: gather values by key
    groups[k].append(v)
reduced = {k: sum(v) for k, v in groups.items()}       # reduce: one result per key
check = raw[raw['MMWR Year'] == 2019].groupby('Jurisdiction of Occurrence')['All  Cause'].sum().to_dict()
print('keys', len(reduced), 'agrees with groupby:', reduced == check)
out['mapreduce'] = dict(keys=len(reduced), agree=reduced == check, pairs=len(pairs))

# the same field text written back as rows, quoted only where needed (csv module), for the figure's fourth bar
_mq = io.StringIO()
csv.writer(_mq, lineterminator='\n').writerows(fields)
out['layout']['row_mq'] = len(zlib.compress(_mq.getvalue().encode(), 9))
ds.save(SLUG, ds.jsonable(out))

print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rhu(x, nd):
    """Round half up from the exact binary value of x."""
    return float(Decimal(float(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


print('pandas', pd.__version__, 'numpy', np.__version__)
print('CSV round trip under this version: %d of %d ratio values differ' % (ndiff, int(both_ok.sum())))
print('types read back:', after['sex'], after['exam_date'])
assert int(both_ok.sum()) == 4899
if pd.__version__.startswith('2.2'):
    assert ndiff == 384 and after['sex'] == 'object' and rhu(maxrel * 1e17, 1) == 8.3
if pd.__version__.startswith('3.1'):
    assert ndiff == 0 and after['sex'] == 'str'

print('\n-- Worked problem 1: how many digest bits should change? --')
def table_digest(df):
    return hashlib.sha256(df.to_csv(index=False, lineterminator='\n').encode()).hexdigest()


bits = []
for i in range(30):
    d2 = wd.copy()
    d2.loc[i, 'allcause'] += 1
    bits.append(bin(int(h1, 16) ^ int(table_digest(d2), 16)).count('1'))
bits = np.array(bits)
q1, med, q3 = np.percentile(bits, [25, 50, 75])
print('30 single-count changes: bits differing median %.1f, IQR %.1f-%.1f, range %d-%d' % (med, q1, q3, bits.min(), bits.max()))
assert table_digest(wd) == h1 and bits[0] == diff_bits == 130
wp1 = dict(med=rhu(med, 1), q1=rhu(q1, 2), q3=rhu(q3, 2), lo=int(bits.min()), hi=int(bits.max()))
print(wp1)
# Binomial(256, 1/2): mean 128, sd 8; probability of 130 or more differing bits, exactly
p_ge130 = math.fsum(math.comb(256, k) for k in range(130, 257)) / 2 ** 256
print('P(X >= 130) = %.4f' % p_ge130)
wp1['p_ge130'] = rhu(p_ge130, 3)

print('\n-- Worked problem 2: a combiner shrinks the shuffle --')
r19 = raw[raw['MMWR Year'] == 2019]
tasks = [r19[(r19['MMWR Week'] - 1) // 13 == t] for t in range(4)]
partial = []
for task in tasks:                                    # each map task sums its own records by key
    acc = defaultdict(int)
    for j_, d in task[['Jurisdiction of Occurrence', 'All  Cause']].itertuples(index=False):
        acc[j_] += int(d)
    partial.extend(acc.items())
combined = defaultdict(int)
for k, v in partial:                                  # reduce the partial sums
    combined[k] += v
print('records per task', [len(t) for t in tasks], 'pairs shuffled with a combiner', len(partial), 'without', len(pairs))
assert dict(combined) == {k: int(v) for k, v in reduced.items()}
wp2 = dict(tasks=[len(t) for t in tasks], shuffled=len(partial), without=len(pairs))
print(wp2)

print('\n-- Worked problem 3: bytes of a file against content of a table --')
rewritten = raw.to_csv(index=False, lineterminator='\n').encode()
same_bytes = rewritten == text
h_file_old = hashlib.sha256(text).hexdigest(); h_file_new = hashlib.sha256(rewritten).hexdigest()
re_read = pd.read_csv(io.BytesIO(rewritten))
canon2 = pd.DataFrame({'state': re_read['Jurisdiction of Occurrence'], 'year': re_read['MMWR Year'].astype(int),
                       'week': re_read['MMWR Week'].astype(int), 'allcause': re_read['All  Cause'],
                       'cancer': re_read['Malignant neoplasms (C00-C97)']}).sort_values(['state', 'year', 'week']).reset_index(drop=True)
print('rewritten file: %d bytes (original %d), identical bytes: %s; file digests equal: %s; table digests equal: %s' % (
    len(rewritten), len(text), same_bytes, h_file_old == h_file_new, table_digest(canon2) == h1))
first_line_diff = next(i for i, (a, b) in enumerate(zip(text.decode().splitlines(), rewritten.decode().splitlines())) if a != b)
print('first differing line', first_line_diff)
print(' original :', text.decode().splitlines()[first_line_diff][:120])
print(' rewritten:', rewritten.decode().splitlines()[first_line_diff][:120])
assert not same_bytes and h_file_old != h_file_new and table_digest(canon2) == h1 == distdata.WEEKLY_SHA
wp3 = dict(bytes=len(rewritten), line=first_line_diff)
print(wp3)
assert wp1 == dict(med=129.0, q1=121.5, q3=134.75, lo=112, hi=141, p_ge130=0.426)
assert wp2 == dict(tasks=[702, 702, 702, 702], shuffled=216, without=2808)
# line 1 with the classic export (2,441,167 bytes, unquoted header); line 0, the header, with the v3
# export, which quotes every field name (Dec 2026)
assert wp3 == dict(bytes=2717713, line=0)
assert (rhu(128 - 0.674 * 8, 1), rhu(128 + 0.674 * 8, 1)) == (122.6, 133.4)
assert len(r19) == 2808 and len(r19['Jurisdiction of Occurrence'].unique()) == 54
uneq = [r19[r19['MMWR Week'].between(lo, hi)] for lo, hi in [(1, 10), (11, 23), (24, 36), (37, 52)]]
assert [t['MMWR Week'].nunique() for t in uneq] == [10, 13, 13, 16]
true_mean = r19.groupby('Jurisdiction of Occurrence')['All  Cause'].mean()
mom = pd.concat([t.groupby('Jurisdiction of Occurrence')['All  Cause'].mean() for t in uneq], axis=1).mean(axis=1)
eq = [r19[(r19['MMWR Week'] - 1) // 13 == t] for t in range(4)]
mom_eq = pd.concat([t.groupby('Jurisdiction of Occurrence')['All  Cause'].mean() for t in eq], axis=1).mean(axis=1)
print('mean of task means, equal tasks: max abs error %.2e; unequal tasks: %.2f deaths a week (US row %.2f)' % (
    (mom_eq - true_mean).abs().max(), (mom - true_mean).abs().max(), mom['United States'] - true_mean['United States']))
assert (mom_eq - true_mean).abs().max() < 1e-9 and (mom - true_mean).abs().max() > 1
assert rhu((mom - true_mean).abs().max(), 0) == 190 and (mom - true_mean).abs().idxmax() == 'United States'
print('review checks passed')


print('\n== The v3 export of the weekly file (revision of 27 December 2026)')
# The portal's classic export (/api/views/3yf8-kanr/rows.csv) answered 410 Gone on 27 December 2026; the
# committed JSON of the earlier run records it as 2,441,167 bytes, SHA-256 4917c114...1252edca. The v3
# export read now quotes every non-empty field and writes counts with thousands separators.
L = out['layout']
assert files['weekly deaths CSV'] == dict(
    bytes=3030630, sha256='53fd696f8a6120a8b2f45cb8dee59e89da59ea88346f25a9cc2439d2b29a0517')
assert (L['csv'], L['row_z'], L['col_z'], L['one_col'], L['n_cols']) == (3030630, 397260, 240096, 30003, 30)
assert col_z['flag_allcause'] == 40 and len(fields) - 1 == 16902
assert rhu(100 * (1 - L['col_z'] / L['row_z']), 0) == 40 and L['one_col'] / L['row_z'] < 0.08
print('columns against rows as published: %.4f less; one column / whole file %.4f' % (
    1 - L['col_z'] / L['row_z'], L['one_col'] / L['row_z']))
# like for like: the same field text written back as rows, quoted only where needed (csv module)
mq_buf = io.StringIO()
csv.writer(mq_buf, lineterminator='\n').writerows(fields)
mq = mq_buf.getvalue().encode()
row_mq = len(zlib.compress(mq, 9))
print('same fields as rows, minimal quoting: %d bytes, compressed %d; columns %.4f less' % (
    len(mq), row_mq, 1 - L['col_z'] / row_mq))
assert (len(mq), row_mq) == (2485396, 382767) and rhu(100 * (1 - L['col_z'] / row_mq), 0) == 37
assert out['layout']['row_mq'] == row_mq

# quoting: every non-empty field quoted, empty fields bare
import re  # noqa: E402
tok = re.compile(r'"(?:[^"]|"")*"|[^,]*')
n_quoted = n_bare = n_empty = 0
for ln in text.decode('utf-8').splitlines():
    pos = 0
    while True:
        m = tok.match(ln, pos)
        fld = m.group(0)
        if fld.startswith('"'):
            n_quoted += 1
        elif fld == '':
            n_empty += 1
        else:
            n_bare += 1
        pos = m.end()
        if pos >= len(ln):
            break
        pos += 1
print('fields: quoted %d, non-empty unquoted %d, empty %d' % (n_quoted, n_bare, n_empty))
assert n_bare == 0 and n_quoted + n_empty == 30 * 16903
print('first data line:', text.decode('utf-8').splitlines()[1][:60])

# read with no options: which count columns come back as text?
r_text = pd.read_csv(wpath)
count_cols = [c for c in raw.columns if '(' in c or c in ('All  Cause', 'Natural Cause')]
as_text = [c for c in count_cols if not pd.api.types.is_numeric_dtype(r_text[c])]
not_text = [c for c in count_cols if c not in as_text]
print('count columns %d, read as text without thousands=",": %d (dtype %s); numeric: %s, max %d' % (
    len(count_cols), len(as_text), r_text['All  Cause'].dtype, not_text, raw[not_text[0]].max()))
assert len(count_cols) == 13 and len(as_text) == 12
assert not_text == ['Symptoms, signs and abnormal clinical and laboratory findings, not elsewhere classified (R00-R99)']
assert raw[not_text[0]].max() < 1000
assert all(pd.api.types.is_numeric_dtype(raw[c]) for c in count_cols)   # with thousands=','
n_sep = int(sum(r_text[c].astype(str).str.contains(',').sum() for c in as_text))
print('count fields written with a thousands separator:', n_sep)
assert n_sep == 14743

# the same unparsed file through the three routes of this page
# (1) SQLite: loads the text, then sum() reads '3,381' as 3 and raises nothing
con_t = sqlite3.connect(':memory:')
r_text.rename(columns=lambda c: ''.join(ch if ch.isalnum() else '_' for ch in c.lower()).strip('_')) \
    .to_sql('weekly_raw', con_t, index=False)
types = con_t.execute('select typeof(all__cause), count(*) from weekly_raw group by 1').fetchall()
sql_t = pd.read_sql_query(q, con_t)
both = sql_t.merge(sql, on='name', suffixes=('_text', '_num'))
n_right = int((both.deaths_text == both.deaths_num).sum())
print('SQLite on the text: types', types, 'rows', len(sql_t), 'right', n_right, 'total %d against %d' % (
    sql_t.deaths.sum(), sql.deaths.sum()))
print(both.sort_values('name').head(3).to_string(index=False))
assert types == [('text', 16902)] and len(sql_t) == 52 and n_right == 28
assert (int(sql_t.deaths.sum()), int(sql.deaths.sum())) == (776599, 2875271)
az = both.set_index('name').loc['Arizona']
assert (az.deaths_text, az.deaths_num) == (52, 60450)
assert set(both.loc[both.deaths_text != both.deaths_num, 'name']) == set(
    sql.name[sql.name.map(raw[raw['MMWR Year'] == 2019].assign(
        name=lambda d: d['Jurisdiction of Occurrence'].replace({'New York City': 'New York'}))
        .groupby('name')['All  Cause'].max()) >= 1000])   # wrong exactly where some week reached 1,000
# (2) pandas: groupby sum joins the strings end to end, again without an error
pd_t = r_text[r_text['MMWR Year'] == 2019].groupby('Jurisdiction of Occurrence')['All  Cause'].sum()
print('pandas on the text: first value', repr(pd_t.iloc[0])[:40], '...', type(pd_t.iloc[0]).__name__)
assert isinstance(pd_t.iloc[0], str) and pd_t.iloc[0].startswith('1,0771,090')
# (3) Python's own sum: the only route that fails loudly
try:
    sum(v for v in r_text[r_text['MMWR Year'] == 2019]['All  Cause'])
    py_err = None
except TypeError as e:
    py_err = str(e)
print('Python sum on the text:', py_err)
assert py_err == "unsupported operand type(s) for +: 'int' and 'str'"

# the checks that fire on the unparsed file
# a dtype check on the count columns
assert len(as_text) > 0
# the pinned table digest (the canonical five columns built from the text)
canon_t = pd.DataFrame({'state': r_text['Jurisdiction of Occurrence'], 'year': r_text['MMWR Year'].astype(int),
                        'week': r_text['MMWR Week'].astype(int), 'allcause': r_text['All  Cause'],
                        'cancer': r_text['Malignant neoplasms (C00-C97)']}).sort_values(
    ['state', 'year', 'week']).reset_index(drop=True)
print('table digest from the text matches the pin:', table_digest(canon_t) == distdata.WEEKLY_SHA)
assert table_digest(canon_t) != distdata.WEEKLY_SHA
# comparing two routes: the ELT block's own agreement check, run on the text
pd_way_t = r_text[(r_text['MMWR Year'] == 2019) & (r_text['Jurisdiction of Occurrence'] != 'United States')] \
    .assign(name=lambda d: d['Jurisdiction of Occurrence'].replace({'New York City': 'New York'})) \
    .groupby('name', as_index=False)['All  Cause'].sum()
agree_t = bool((sql_t.deaths.astype(str).to_numpy() == pd_way_t['All  Cause'].astype(str).to_numpy()).all())
print('SQL and pandas agree on the text:', agree_t)
assert not agree_t

# what a dtype check cannot see: a separator that parses as a decimal point
# (synthetic: the v3 file with each thousands comma inside a quoted number replaced by a period)
dotted = re.sub(rb'"(\d{1,3}),(\d{3})"', rb'"\1.\2"', text)
r_dot = pd.read_csv(io.BytesIO(dotted))
dot_numeric = all(pd.api.types.is_numeric_dtype(r_dot[c]) for c in count_cols)
dot_whole = all(((r_dot[c].dropna() % 1) == 0).all() for c in count_cols)
print('period separators: every count column numeric %s; every count whole %s; Arizona week 1 of 2019: %s' % (
    dot_numeric, dot_whole, r_dot[(r_dot['Jurisdiction of Occurrence'] == 'Arizona') & (r_dot['MMWR Year'] == 2019)
                                  & (r_dot['MMWR Week'] == 1)]['All  Cause'].iloc[0]))
assert dot_numeric and not dot_whole
canon_dot = pd.DataFrame({'state': r_dot['Jurisdiction of Occurrence'], 'year': r_dot['MMWR Year'].astype(int),
                          'week': r_dot['MMWR Week'].astype(int), 'allcause': r_dot['All  Cause'],
                          'cancer': r_dot['Malignant neoplasms (C00-C97)']}).sort_values(
    ['state', 'year', 'week']).reset_index(drop=True)
assert table_digest(canon_dot) != distdata.WEEKLY_SHA
# ELT done properly on the text: load the fields as text, parse inside SQL
q_parse = q.replace('sum(all__cause)', "sum(cast(replace(all__cause, ',', '') as integer))")
sql_p = pd.read_sql_query(q_parse, con_t)
print('SQLite %s, text loaded and parsed in SQL: agrees with the numeric load: %s' % (
    sqlite3.sqlite_version, sql_p.equals(sql)))
assert sql_p.equals(sql)
# counts on the page: quoted data fields (the header's 30 names are quoted too), the empty flag column
assert (n_quoted - 30, n_empty) == (287334, 219726)
assert raw['flag_allcause'].notna().sum() == 0
# the classic export, as this script's runs recorded it before December 2026 (committed JSON in git
# history); printed here as recorded, not recomputed: that export is gone
CLASSIC = dict(bytes=2441167, sha256='4917c1141fc48c64160d92ce912c9971e22d57571840b266412f715b1252edca')
print('classic export as recorded:', CLASSIC)
# worked problem 3: the first data line before and after the pandas rewrite
l1_old, l1_new = text.decode().splitlines()[1], rewritten.decode().splitlines()[1]
print(' line 1 original :', l1_old[:80]); print(' line 1 rewritten:', l1_new[:80])
assert l1_old.startswith('"Florida","2014","43","10/25/2014","3,381","3,149","38",')
assert l1_new.startswith('Florida,2014,43,10/25/2014,3381,3149,38.0,')
# further page claims: quoted years still read as integers; the wrong SQLite totals are all too low;
# Arizona's 2019 weeks all between 1,000 and 1,999; the variant reads Arizona's 1,332 as 1.332;
# the pandas rewrite of problem 3 reads back as the same 30-column table
assert pd.api.types.is_integer_dtype(r_text['MMWR Year']) and pd.api.types.is_integer_dtype(r_text['MMWR Week'])
wrong = both[both.deaths_text != both.deaths_num]
assert len(wrong) == 24 and (wrong.deaths_text < wrong.deaths_num).all()
az19 = raw[(raw['Jurisdiction of Occurrence'] == 'Arizona') & (raw['MMWR Year'] == 2019)]
assert len(az19) == 52 and az19['All  Cause'].between(1000, 1999).all()
assert az19[az19['MMWR Week'] == 1]['All  Cause'].iloc[0] == 1332
assert r_dot[(r_dot['Jurisdiction of Occurrence'] == 'Arizona') & (r_dot['MMWR Year'] == 2019)
             & (r_dot['MMWR Week'] == 1)]['All  Cause'].iloc[0] == 1.332
print('problem 3 rewrite reads back as the same table:', re_read.equals(raw))
assert re_read.equals(raw)
print('v3 export checks passed')

print('\n-- Worked problem 1, a test of the binomial model on the 30 changes --')
# mean of the 30 counts against 128, with the model's standard deviation 8 (z test, two-sided)
z = (bits.mean() - 128) / (8 / math.sqrt(30))
p_z = math.erfc(abs(z) / math.sqrt(2))
print('mean %.4f, z %.4f, two-sided p %.4f' % (bits.mean(), z, p_z))
print('sample standard deviation (ddof=1) %.4f against the model\'s 8' % bits.std(ddof=1))
assert rhu(bits.mean(), 1) == 128.2 and rhu(p_z, 2) == 0.87


print('\n-- Fix round: asserts on printed values --')
assert out['roundtrip']['rows'] == 5533
assert after['exam_date'] == ('object' if pd.__version__.startswith('2.2') else 'str')
assert checks == {'SEQN unique': 0, 'sex in {1, 2}': 0, 'age 0-80': 0, 'systolic even, 60-260 or blank': 0,
                  'diastolic below systolic': 0, 'self-reported weight 50-700 lb or blank': 113}
assert out['star'] == dict(fact=[219726, 4], jur=54, week=313, cause=13)
assert agree and n_loaded == 16902 and len(raw_load.columns) == 30 and len(sql) == 52
assert 'all__cause' in raw_load.columns
assert reduced == check and len(reduced) == 54 and len(pairs) == 2808
assert rhu(bits.std(ddof=1), 1) == 7.8
assert rhu(mom['United States'] - true_mean['United States'], 2) == 190.33
s_txt = sqlite3.connect(':memory:').execute("select sum('3,381'), typeof(sum('3,381'))").fetchone()
print("SQLite %s: sum('3,381') = %r (%s)" % (sqlite3.sqlite_version, s_txt[0], s_txt[1]))
assert s_txt == (3.0, 'real')
print('fix-round asserts passed')
