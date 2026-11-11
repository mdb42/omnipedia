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
        work.execute('UPDATE prescription SET days = NULL WHERE days = 99999')
        raise RuntimeError('something failed before the work was finished')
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
except ImportError:
    print('SQLAlchemy not installed; skipped')
con.close()
