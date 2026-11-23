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
wpath = ds.Path(ds.tempfile.gettempdir()) / 'nchs-weekly-deaths-2014-2019-3yf8-kanr.csv'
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
raw = pd.read_csv(wpath)
text = wpath.read_bytes()
row_z = len(zlib.compress(text, 9))
# each column's fields exactly as they are written in the file (not as pandas re-renders them,
# which would turn 123 into "123.0" and blanks into "nan")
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
assert wp3 == dict(bytes=2717713, line=1)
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
