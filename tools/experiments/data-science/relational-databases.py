"""Numbers for /library/relational-databases.

Data: NHANES 2017-2018 public files (pinned by SHA-256), loaded into SQLite by sqldata.build().
The raw prescription file RXQ_RX_J and its normalization into prescription, drug, rx_reason and
condition; functional dependencies checked on the data; keys and integrity constraints exercised
on a scratch copy; SQL tables as multisets; row order without ORDER BY; flexible typing; three
kinds of missing value. Deterministic. Writes data/relational-databases.json (for the schema figure).

Run: python tools/experiments/data-science/relational-databases.py
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsdata as ds  # noqa: E402
import sqldata as S  # noqa: E402

SLUG = 'relational-databases'
out = {}
con = S.build()
print('SQLite', sqlite3.sqlite_version)

print('\n=== The tables ===')
tables = [t for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY rowid")]
schema = {}
for t in tables:
    n = con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]
    cols = [(r[1], r[2], r[5]) for r in con.execute(f'PRAGMA table_info({t})')]  # name, type, pk position
    fks = [(r[3], r[2], r[4]) for r in con.execute(f'PRAGMA foreign_key_list({t})')]  # from, table, to
    schema[t] = dict(rows=n, cols=cols, fks=fks)
    print(f'{t:14s} {n:6d}  ', ', '.join(c + ('*' if pk else '') for c, _, pk in cols), ' FK:', fks)
out['schema'] = schema

print('\n=== The raw prescription file ===')
rx = S.rx_raw()
print('rows, columns:', rx.shape)
print('people:', rx.SEQN.nunique(), ' RXDUSE counts:', rx.RXDUSE.value_counts().to_dict())
used = rx[rx.RXDUSE == 1]
per = used.groupby('SEQN').size()
print('rows of users:', len(used), ' users:', per.size, ' max rows for one person:', per.max())
same = (per == used.groupby('SEQN').RXDCOUNT.first()).all()
print('RXDCOUNT equals the number of rows for every user:', same)
second, third = (used.RXDRSC2 != '').sum(), (used.RXDRSC3 != '').sum()
print('rows with a second reason:', second, ' a third:', third)
combo = (used.RXDDRUG.str.contains(';')).sum()
print('rows whose drug name lists more than one ingredient (;):', combo)
hyp = sum((used[f'RXDRSD{k}'] == 'Essential (primary) hypertension').sum() for k in (1, 2, 3))
print("times the text 'Essential (primary) hypertension' is stored:", hyp)
cells = rx.shape[0] * rx.shape[1]
norm_cells = sum(schema[t]['rows'] * len(schema[t]['cols']) for t in ('prescription', 'drug', 'rx_reason', 'condition'))
print('cells in the raw file:', cells, ' in the four normalized tables:', norm_cells)
out['raw'] = dict(rows=int(rx.shape[0]), cols=int(rx.shape[1]), people=int(rx.SEQN.nunique()),
                  used_rows=int(len(used)), users=int(per.size), max_rows=int(per.max()),
                  second=int(second), third=int(third), combo=int(combo), hyp=int(hyp),
                  cells=int(cells), norm_cells=int(norm_cells))

print('\n=== Functional dependencies, checked on the data ===')
ids = used[used.RXDDRGID != '']
print('drug ids:', ids.RXDDRGID.nunique(), ' ids with more than one name:',
      int((ids.groupby('RXDDRGID').RXDDRUG.nunique() > 1).sum()))
codes = __import__('pandas').concat([used[[f'RXDRSC{k}', f'RXDRSD{k}']].set_axis(['c', 'd'], axis=1) for k in (1, 2, 3)])
codes = codes[codes.c != '']
print('reason codes:', codes.c.nunique(), ' codes with more than one description:',
      int((codes.groupby('c').d.nunique() > 1).sum()))
print('rows whose drug name is a code (no id):', (used.RXDDRGID == '').sum(),
      used[used.RXDDRGID == ''].RXDDRUG.value_counts().to_dict())
S.show(con, """
SELECT COUNT(*) AS pairs FROM (
    SELECT seqn, drug_id FROM prescription
    WHERE drug_id IS NOT NULL
    GROUP BY seqn, drug_id
    HAVING COUNT(*) > 1)""")
S.show(con, """
SELECT d.name, COUNT(*) AS people FROM (
    SELECT seqn, drug_id FROM prescription
    WHERE drug_id IS NOT NULL
    GROUP BY seqn, drug_id HAVING COUNT(*) > 1) AS twice
JOIN drug AS d USING (drug_id)
GROUP BY d.name ORDER BY people DESC LIMIT 3""")
S.show(con, "SELECT * FROM condition WHERE icd10 IN ('I10', 'E78.0', 'E11', '99999')")

print('\n=== Keys and integrity on a scratch copy ===')
scratch = sqlite3.connect(':memory:')
con.backup(scratch)
scratch.execute('PRAGMA foreign_keys = ON')


def attempt(c, sql, params=()):
    try:
        c.execute(sql, params)
        print('  OK:', sql)
        return 'OK'
    except sqlite3.Error as e:
        print('  ', type(e).__name__, ':', e, '<-', sql)
        return f'{type(e).__name__}: {e}'


out['integrity'] = dict(
    dup_pk=attempt(scratch, "INSERT INTO drug VALUES ('d00749', 'SOMETHING ELSE')"),
    orphan_on=attempt(scratch, 'INSERT INTO prescription (seqn, drug_id) VALUES (1, NULL)'),
    null_name=attempt(scratch, "INSERT INTO drug VALUES ('d99999', NULL)"),
)
scratch.commit()   # the pragma has no effect inside an open transaction
scratch.execute('PRAGMA foreign_keys = OFF')
out['integrity']['orphan_off'] = attempt(scratch, 'INSERT INTO prescription (seqn, drug_id) VALUES (1, NULL)')
fkc = scratch.execute('PRAGMA foreign_key_check').fetchall()
print('  foreign_key_check after the insert:', fkc)
out['integrity']['fk_check'] = [list(r) for r in fkc]

print('\n  a PRIMARY KEY without NOT NULL (SQLite quirk):')
scratch.execute('CREATE TABLE k (code TEXT PRIMARY KEY, label TEXT)')
attempt(scratch, "INSERT INTO k VALUES (NULL, 'first')")
attempt(scratch, "INSERT INTO k VALUES (NULL, 'second')")
nulls = scratch.execute('SELECT COUNT(*) FROM k WHERE code IS NULL').fetchone()[0]
print('  rows with a NULL primary key:', nulls)
out['integrity']['null_pk_rows'] = nulls

print('\n=== SQL tables are multisets, relations are sets ===')
scratch.execute('CREATE TABLE nokey (sex TEXT)')
scratch.execute('INSERT INTO nokey SELECT sex FROM person')
r1 = scratch.execute('SELECT COUNT(*) FROM nokey').fetchone()[0]
r2 = scratch.execute('SELECT COUNT(*) FROM (SELECT DISTINCT sex FROM nokey)').fetchone()[0]
r3 = scratch.execute("SELECT COUNT(*) FROM nokey WHERE sex = 'female'").fetchone()[0]
print('rows in a keyless one-column table of sex:', r1, ' distinct rows:', r2, " rows 'female':", r3)
out['multiset'] = dict(rows=r1, distinct=r2, female=r3)

print('\n=== Row order is not part of the result ===')
q = 'SELECT seqn, bmi FROM exam WHERE bmi > 70'
before = scratch.execute(q).fetchall()
scratch.execute('CREATE INDEX exam_bmi ON exam (bmi)')
after = scratch.execute(q).fetchall()
print('before the index:', before)
print('after the index: ', after)
print('same set of rows:', sorted(before) == sorted(after), ' same order:', before == after)
out['order'] = dict(before=before, after=after)

print('\n=== Flexible typing ===')
attempt(scratch, "UPDATE exam SET weight = 'not weighed' WHERE seqn = 93703")
print('  ', scratch.execute("SELECT weight, typeof(weight) FROM exam WHERE seqn = 93703").fetchall())
scratch.execute('CREATE TABLE exam_strict (seqn INTEGER PRIMARY KEY, weight REAL) STRICT')
out['typing'] = attempt(scratch, "INSERT INTO exam_strict VALUES (93703, 'not weighed')")
print('  numeric text into REAL:', scratch.execute("SELECT typeof(CAST('72.5' AS REAL))").fetchone(),
      scratch.execute("INSERT INTO exam_strict VALUES (1, '72.5')") and
      scratch.execute('SELECT weight, typeof(weight) FROM exam_strict WHERE seqn = 1').fetchone())

print('\n=== Three kinds of missing ===')
S.show(con, """
SELECT CASE WHEN age < 20 THEN 'under 20' ELSE '20 and over' END AS age_group,
       COUNT(*) AS people,
       SUM(education IS NULL) AS null_education,
       SUM(education IN (7, 9)) AS refused_or_unknown
FROM person
GROUP BY age_group""")
S.show(con, """
SELECT COUNT(*) AS people, COUNT(income_ratio) AS with_ratio,
       SUM(income_ratio IS NULL) AS without, SUM(income_ratio = 5) AS at_cap
FROM person""")
S.show(con, 'SELECT COUNT(*) AS people, SUM(age = 80) AS aged_80 FROM person')

ds.save(SLUG, ds.jsonable(out))
