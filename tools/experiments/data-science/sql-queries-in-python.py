"""Numbers for /library/sql-queries-in-python.

Data: NHANES 2017-2018 public files (pinned by SHA-256), loaded into SQLite by sqldata.build().
The DB-API in Python's sqlite3: cursors, fetch methods, description and rowcount; parameter
binding; SQL injection demonstrated on an in-memory copy of the database (string formatting
against placeholders, a stacked statement, a UNION that reads another table); identifiers that
cannot be parameters; pandas.read_sql with parameters, the dtypes it returns and chunked reading;
transactions and rollback. SQLAlchemy is used only if it is installed. Deterministic.

Run: python tools/experiments/data-science/sql-queries-in-python.py
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sqldata as S  # noqa: E402

import pandas as pd  # noqa: E402

S.build().close()
DB = str(S.DEFAULT)
print('Python', sys.version.split()[0], ' SQLite', sqlite3.sqlite_version, ' pandas', pd.__version__)
print('DB-API: apilevel', sqlite3.apilevel, ' paramstyle', sqlite3.paramstyle, ' threadsafety', sqlite3.threadsafety)

print('\n=== Connection, cursor, fetch ===')
con = sqlite3.connect(DB)
cur = con.cursor()
cur.execute('SELECT seqn, sex, age FROM person WHERE age >= 18 ORDER BY seqn')
print('description:', [d[0] for d in cur.description])
print('rowcount after SELECT:', cur.rowcount)
print('fetchone:', cur.fetchone())
print('fetchmany(2):', cur.fetchmany(2))
rest = cur.fetchall()
print('fetchall: %d more rows, last %s' % (len(rest), rest[-1]))
print('fetchone at the end:', cur.fetchone())
n = sum(1 for _ in con.execute('SELECT seqn FROM person WHERE age >= 18'))
print('iterating a cursor:', n, 'rows')
con.row_factory = sqlite3.Row
row = con.execute('SELECT seqn, sex, age FROM person ORDER BY seqn LIMIT 1').fetchone()
print('sqlite3.Row:', row['seqn'], row['sex'], row['age'], 'keys', row.keys())
con.row_factory = None

print('\n=== Parameters ===')
q = 'SELECT COUNT(*) FROM person WHERE age >= ? AND sex = ?'
print('qmark:', con.execute(q, (18, 'female')).fetchone())
print('named:', con.execute('SELECT COUNT(*) FROM person WHERE age >= :lo AND sex = :sex',
                            {'lo': 18, 'sex': 'female'}).fetchone())
try:
    con.execute('SELECT COUNT(*) FROM person WHERE age >= ?', (18)).fetchone()
except Exception as e:
    print('(18) without the comma:', type(e).__name__, e)
print('(18,) with the comma:', con.execute('SELECT COUNT(*) FROM person WHERE age >= ?', (18,)).fetchone())
names = ['ATORVASTATIN', 'SIMVASTATIN', 'ROSUVASTATIN']
marks = ', '.join('?' for _ in names)
print('IN list:', f'... WHERE name IN ({marks})',
      con.execute(f'SELECT COUNT(*) FROM drug WHERE name IN ({marks})', names).fetchone())
try:
    con.execute('SELECT COUNT(*) FROM ?', ('drug',)).fetchone()
except sqlite3.Error as e:
    print('table name as a parameter:', type(e).__name__, e)
ALLOWED = {'person', 'exam', 'lab', 'drug'}


def count_rows(table):
    if table not in ALLOWED:
        raise ValueError(f'unknown table {table!r}')
    return con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]


print('whitelisted identifier:', count_rows('lab'))

print('\n=== SQL injection, on an in-memory copy ===')
mem = sqlite3.connect(':memory:')
con.backup(mem)


def find_drug_unsafe(c, name):
    return c.execute(f"SELECT drug_id, name FROM drug WHERE name = '{name}'").fetchall()


def find_drug_safe(c, name):
    return c.execute('SELECT drug_id, name FROM drug WHERE name = ?', (name,)).fetchall()


for text in ['ATORVASTATIN', "x' OR '1'='1", "x' UNION SELECT seqn, age FROM person --"]:
    unsafe = find_drug_unsafe(mem, text)
    safe = find_drug_safe(mem, text)
    print(f'input {text!r}: unsafe {len(unsafe)} rows {unsafe[:2]}, placeholder {len(safe)} rows')
stacked = "x'; DROP TABLE drug; --"
try:
    find_drug_unsafe(mem, stacked)
except sqlite3.Error as e:
    print('stacked statement through execute():', type(e).__name__, e)
print('drug table still there:', mem.execute('SELECT COUNT(*) FROM drug').fetchone())
mem.executescript(f"SELECT drug_id, name FROM drug WHERE name = '{stacked}'")
print('after the same text through executescript():',
      mem.execute("SELECT COUNT(*) FROM sqlite_master WHERE name = 'drug'").fetchone(), 'tables named drug')
print('placeholder with the stacked text:', find_drug_safe(con, stacked))

print('\n=== pandas.read_sql ===')
df = pd.read_sql('SELECT seqn, age, education, income_ratio FROM person WHERE age >= ?', con, params=(18,))
print(df.shape)
print(df.dtypes.to_dict())
print(df.head(3).to_string())
df2 = pd.read_sql('SELECT seqn, age, education FROM person WHERE age < ?', con, params=(18,))
print('education for people under 18:', df2.education.dtype, int(df2.education.isna().sum()), 'missing of', len(df2))
dfn = pd.read_sql('SELECT seqn, education FROM person WHERE age >= 18', con, dtype_backend='numpy_nullable')
print('numpy_nullable:', dfn.dtypes.to_dict())
chunks = list(pd.read_sql('SELECT * FROM prescription', con, chunksize=5000))
print('chunks of 5,000:', [len(c) for c in chunks])
named = pd.read_sql('SELECT COUNT(*) AS n FROM person WHERE sex = :sex', con, params={'sex': 'male'})
print('named params in read_sql:', named.n.iloc[0])

print('\n=== Transactions ===')
work = sqlite3.connect(':memory:')
con.backup(work)
print('autocommit attribute:', getattr(work, 'autocommit', 'n/a'),
      '(LEGACY_TRANSACTION_CONTROL =', getattr(sqlite3, 'LEGACY_TRANSACTION_CONTROL', 'n/a'), ')')
before = work.execute('SELECT COUNT(*) FROM prescription WHERE days IN (77777, 99999)').fetchone()[0]
try:
    with work:
        work.execute('UPDATE prescription SET days = NULL WHERE days = 77777')
        print('  rows changed by the first update:', work.total_changes, ' in transaction:', work.in_transaction)
        raise RuntimeError('something failed between the two updates')
        work.execute('UPDATE prescription SET days = NULL WHERE days = 99999')  # never reached
except RuntimeError as e:
    print('  error:', e)
after = work.execute('SELECT COUNT(*) FROM prescription WHERE days IN (77777, 99999)').fetchone()[0]
print('coded days before:', before, ' after the failed block:', after, ' in transaction:', work.in_transaction)
with work:
    work.execute('UPDATE prescription SET days = NULL WHERE days IN (77777, 99999)')
print('after the successful block:', work.execute('SELECT COUNT(*) FROM prescription WHERE days IN (77777, 99999)').fetchone()[0],
      ' NULL days:', work.execute('SELECT COUNT(*) FROM prescription WHERE days IS NULL').fetchone()[0])

print('\n=== Isolation between connections (file database) ===')
a = sqlite3.connect(DB)
b = sqlite3.connect(DB)
a.execute("UPDATE drug SET name = 'ATORVASTATIN (edited)' WHERE drug_id = 'd04105'")
print('connection a sees:', a.execute("SELECT name FROM drug WHERE drug_id = 'd04105'").fetchone(),
      ' b sees:', b.execute("SELECT name FROM drug WHERE drug_id = 'd04105'").fetchone())
a.rollback()
print('after rollback a sees:', a.execute("SELECT name FROM drug WHERE drug_id = 'd04105'").fetchone())
a.close()
b.close()

print('\n=== SQLAlchemy (optional) ===')
try:
    import sqlalchemy as sa
    engine = sa.create_engine(f'sqlite:///{DB}')
    with engine.connect() as c:
        r = c.execute(sa.text('SELECT COUNT(*) FROM person WHERE age >= :lo'), {'lo': 18}).scalar_one()
        frame = pd.read_sql(sa.text('SELECT sex, COUNT(*) AS n FROM person GROUP BY sex'), c)
    print('SQLAlchemy', sa.__version__, ':', r, frame.to_dict('records'))
    assert r == 5856 and engine.dialect.paramstyle == 'qmark'
except ImportError:
    print('SQLAlchemy not installed; skipped')
print('\n== Review pass (Nov 2026)')
print('  Python', sys.version.split()[0], ' SQLite', sqlite3.sqlite_version, ' pandas', pd.__version__)
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402
from fractions import Fraction  # noqa: E402
rq = lambda x, q='0.01': str((Decimal(x.numerator) / Decimal(x.denominator) if isinstance(x, Fraction) else Decimal(x)).quantize(Decimal(q), ROUND_HALF_UP))  # noqa: E731
rv = sqlite3.connect(':memory:')
sqlite3.connect(DB).backup(rv)
# Worked problem 1: escaping quotes by hand, and a numeric context where there are no quotes to escape
def by_escaping(name):
    return len(rv.execute("SELECT drug_id, name FROM drug WHERE name = '%s'" % name.replace("'", "''")).fetchall())
inputs = ['ATORVASTATIN', "x' OR '1'='1", "x' UNION SELECT seqn, age FROM person --"]
esc = [by_escaping(x) for x in inputs]
numeric_input = '0 OR 1=1'
num_fmt = len(rv.execute('SELECT seqn, age FROM person WHERE seqn = %s' % numeric_input).fetchall())
num_esc = len(rv.execute('SELECT seqn, age FROM person WHERE seqn = %s' % numeric_input.replace("'", "''")).fetchall())
num_par = len(rv.execute('SELECT seqn, age FROM person WHERE seqn = ?', (numeric_input,)).fetchall())
print(f'  WP1: escaped string inputs give {esc} rows; numeric context "{numeric_input}": formatted {num_fmt}, '
      f'escaped {num_esc}, placeholder {num_par}')
assert esc == [1, 0, 0] and num_fmt == num_esc == 9254 and num_par == 0

# Worked problem 2: the failing two-update block under the three transaction settings
def failing_block(**kw):
    c = sqlite3.connect(':memory:', **kw)
    sqlite3.connect(DB).backup(c)
    try:
        with c:
            c.execute('UPDATE prescription SET days = NULL WHERE days = 77777')
            raise RuntimeError('something failed between the two updates')
            c.execute('UPDATE prescription SET days = NULL WHERE days = 99999')  # never reached
    except RuntimeError:
        pass
    return c.execute('SELECT COUNT(*) FROM prescription WHERE days IN (77777, 99999)').fetchone()[0]
modes = {'default (legacy)': failing_block()}
if sys.version_info >= (3, 12):
    modes['autocommit=False'] = failing_block(autocommit=False)
    modes['autocommit=True'] = failing_block(autocommit=True)
modes['isolation_level=None'] = failing_block(isolation_level=None)
print(f'  WP2: coded days remaining after the failed block {modes}')
assert modes['default (legacy)'] == 282 and modes['isolation_level=None'] == 278
if sys.version_info >= (3, 12):
    assert modes['autocommit=False'] == 282 and modes['autocommit=True'] == 278

# Worked problem 3: combining chunk summaries
q = 'SELECT days FROM prescription WHERE days IS NOT NULL AND days NOT IN (77777, 99999) ORDER BY rx_id'
chunks = [ch['days'].tolist() for ch in pd.read_sql('SELECT rx_id, days FROM prescription ORDER BY rx_id', rv, chunksize=5000)]
clean = [[Fraction(int(v)) for v in ch if v == v and v not in (77777, 99999)] for ch in chunks]
sizes = [len(ch) for ch in clean]
means = [sum(ch, Fraction(0)) / len(ch) for ch in clean]
pooled = sum((n * m for n, m in zip(sizes, means)), Fraction(0)) / sum(sizes)
unweighted = sum(means, Fraction(0)) / len(means)
sql_mean = rv.execute('SELECT AVG(days) FROM prescription WHERE days NOT IN (77777, 99999)').fetchone()[0]
print(f'  WP3: chunks {[len(ch) for ch in chunks]}, usable days {sizes}, chunk means {[rq(m) for m in means]}; '
      f'size-weighted {rq(pooled)}, unweighted mean of means {rq(unweighted)}, SQL AVG {sql_mean:.2f}')
assert [len(ch) for ch in chunks] == [5000, 5000, 4434] and sum(sizes) == 14434 - 407
assert rq(pooled) == rq(Fraction(sql_mean)) and rq(pooled) != rq(unweighted)

con.close()

# Fix round (Dec 2026): asserts for the page's numbers not asserted above, and the explicit BEGIN case
print('\n== Fix round (Dec 2026)')
fx = sqlite3.connect(':memory:')
sqlite3.connect(DB).backup(fx)
inj_unsafe = [len(find_drug_unsafe(fx, t_)) for t_ in inputs]
inj_safe = [len(find_drug_safe(fx, t_)) for t_ in inputs]
print('  injection table: formatted', inj_unsafe, ' placeholder', inj_safe)
assert inj_unsafe == [1, 666, 9254] and inj_safe == [1, 0, 0]
q2 = [fx.execute('SELECT COUNT(*) FROM person WHERE age >= ? AND sex = ?', (18, 'female')).fetchone()[0],
      fx.execute('SELECT COUNT(*) FROM person WHERE age >= :lo AND sex = :sex', {'lo': 18, 'sex': 'female'}).fetchone()[0]]
adults = fx.execute('SELECT COUNT(*) FROM person WHERE age >= ?', (18,)).fetchone()[0]
c2 = fx.execute('SELECT seqn, sex, age FROM person WHERE age >= 18 ORDER BY seqn')
first3 = [c2.fetchone()] + c2.fetchmany(2)
rest2 = c2.fetchall()
rc = c2.rowcount
lab = fx.execute('SELECT COUNT(*) FROM "lab"').fetchone()[0]
print('  placeholders', q2, ' adults', adults, ' first rows', first3, ' remaining', len(rest2), ' rowcount', rc, ' lab', lab)
assert q2 == [3016, 3016] and adults == 5856 and len(rest2) == 5853 and rc == -1 and lab == 7435
assert first3 == [(93705, 'female', 66), (93706, 'male', 18), (93708, 'female', 66)]
assert df.shape == (5856, 4) and str(df.education.dtype) == 'float64' and str(df2.education.dtype) == 'object'
assert len(df2) == 3398 and int(df2.education.isna().sum()) == 3398
coded = 'SELECT COUNT(*) FROM prescription WHERE days IN (77777, 99999)'
assert before == 282 and after == 282
done = sqlite3.connect(':memory:')
sqlite3.connect(DB).backup(done)
missing_before = done.execute('SELECT COUNT(*) FROM prescription WHERE days IS NULL').fetchone()[0]
with done:
    done.execute('UPDATE prescription SET days = NULL WHERE days IN (77777, 99999)')
left_ok = done.execute(coded).fetchone()[0]
null_ok = done.execute('SELECT COUNT(*) FROM prescription WHERE days IS NULL').fetchone()[0]
print('  successful block: coded left', left_ok, ' NULL days', null_ok, ' missing before', missing_before)
assert (left_ok, null_ok, missing_before) == (0, 407, 125)

# An explicit BEGIN inside the context manager: rolled back under isolation_level=None, not under autocommit=True
def begin_block(**kw):
    c = sqlite3.connect(':memory:', **kw)
    sqlite3.connect(DB).backup(c)
    try:
        with c:
            c.execute('BEGIN')
            c.execute('UPDATE prescription SET days = NULL WHERE days = 77777')
            raise RuntimeError('something failed between the two updates')
    except RuntimeError:
        pass
    return c.execute(coded).fetchone()[0], c.in_transaction
begun = {'isolation_level=None': begin_block(isolation_level=None)}
if sys.version_info >= (3, 12):
    begun['autocommit=True'] = begin_block(autocommit=True)
print('  WP2, explicit BEGIN inside the with block (coded left, transaction still open):', begun)
assert begun['isolation_level=None'] == (282, False)
if sys.version_info >= (3, 12):
    assert begun['autocommit=True'] == (278, True)

st = sqlite3.connect(':memory:')
sqlite3.connect(DB).backup(st)
try:
    find_drug_unsafe(st, stacked)
    refused = False
except sqlite3.ProgrammingError:
    refused = True
kept = st.execute('SELECT COUNT(*) FROM drug').fetchone()[0]
st.executescript(f"SELECT drug_id, name FROM drug WHERE name = '{stacked}'")
gone = st.execute("SELECT COUNT(*) FROM sqlite_master WHERE name = 'drug'").fetchone()[0]
print('  stacked text: execute() refused', refused, ' drug rows kept', kept, ' tables named drug after executescript()', gone)
assert refused and kept == 666 and gone == 0

# Worked problem 3: weighted minus plain mean of chunk means is the size-mean covariance over the total size
nbar = Fraction(sum(sizes), len(sizes))
cov_form = sum(((n - nbar) * (m - unweighted) for n, m in zip(sizes, means)), Fraction(0)) / sum(sizes)
toy_n, toy_m = [1, 2, 1], [Fraction(0), Fraction(1), Fraction(2)]
toy_w = sum((n * m for n, m in zip(toy_n, toy_m)), Fraction(0)) / sum(toy_n)
toy_p = sum(toy_m, Fraction(0)) / len(toy_m)
print('  WP3 identity: weighted - plain', rq(pooled - unweighted), '= covariance form', rq(cov_form),
      '; sizes 1, 2, 1 with means 0, 1, 2: weighted', toy_w, 'plain', toy_p)
assert pooled - unweighted == cov_form and toy_w == toy_p == 1
