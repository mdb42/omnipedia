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

print('\n== Review pass (Nov 2026)')
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402
rq_pct = lambda a, b: str((Decimal(100 * a) / Decimal(b)).quantize(Decimal('1'), ROUND_HALF_UP))  # noqa: E731
print('  SQLite', sqlite3.sqlite_version)
raw = S.rx_raw()
used = raw[raw.RXDUSE == 1].reset_index(drop=True)
# Worked problem 1: no set of the file's columns is a key
full_dups = int(used.duplicated().sum())
rows_in_dups = int(used.duplicated(keep=False).sum())
pair_dups = int(used[used.RXDDRGID != ''].duplicated(['SEQN', 'RXDDRGID']).sum())
print(f'  WP1: rows repeating an earlier row in all 13 columns {full_dups} ({rows_in_dups} rows involved); '
      f'repeated (person, drug) pairs {pair_dups}; all-file repeats {int(raw.duplicated().sum())}')
assert (full_dups, rows_in_dups, pair_dups, int(raw.duplicated().sum())) == (15, 30, 60, 15)

# Worked problem 2: functional dependencies tested in SQL on the raw file
raw.to_sql('raw_rx', con, index=False)
def violations(x, y, where='1'):
    strict = con.execute(f"""SELECT COUNT(*) FROM (SELECT {x} FROM raw_rx WHERE {where} GROUP BY {x}
        HAVING COUNT(DISTINCT {y}) + MAX(CASE WHEN {y} IS NULL OR {y} = '' THEN 1 ELSE 0 END) > 1)""").fetchone()[0]
    loose = con.execute(f"""SELECT COUNT(*) FROM (SELECT {x} FROM raw_rx WHERE {where} GROUP BY {x}
        HAVING COUNT(DISTINCT {y}) > 1)""").fetchone()[0]
    return loose, strict
fd = {
    'RXDDRGID -> RXDDRUG': violations('RXDDRGID', 'RXDDRUG', "RXDDRGID <> ''"),
    'RXDDRUG -> RXDDRGID': violations('RXDDRUG', 'RXDDRGID', "RXDDRGID <> ''"),
    'SEQN -> RXDUSE': violations('SEQN', 'RXDUSE'),
    'SEQN -> RXDCOUNT': violations('SEQN', 'RXDCOUNT', 'RXDUSE = 1'),
    'RXDRSC1 -> RXDRSD1': violations('RXDRSC1', 'RXDRSD1', "RXDRSC1 NOT IN ('', '55555', '77777', '99999')"),
    'SEQN -> RXDDRGID': violations('SEQN', 'RXDDRGID', 'RXDUSE = 1'),
    'SEQN -> RXDDRGID (identified only)': violations('SEQN', 'RXDDRGID', "RXDUSE = 1 AND RXDDRGID <> ''"),
}
for k, v in fd.items():
    print(f'    {k}: groups violating (COUNT DISTINCT only, with NULL/blank counted) {v}')
assert all(fd[k] == (0, 0) for k in list(fd)[:5])
assert fd['SEQN -> RXDDRGID'][0] == 2730 and fd['SEQN -> RXDDRGID (identified only)'][0] == 2719
seqn_drug = fd['SEQN -> RXDDRGID']
cnt_ok = con.execute("""SELECT COUNT(*), SUM(n = c) FROM (SELECT SEQN, COUNT(*) AS n, MAX(RXDCOUNT) AS c
    FROM raw_rx WHERE RXDUSE = 1 GROUP BY SEQN)""").fetchone()
print(f'    SEQN -> RXDDRGID violated by {seqn_drug[0]} people; RXDCOUNT equals the row count for {cnt_ok[1]} of {cnt_ok[0]}')
assert cnt_ok == (4045, 4045)
# a dependency that the loose test misses: a NULL beside a value
con.execute('CREATE TEMP TABLE fdt (x INTEGER, y TEXT)')
con.executemany('INSERT INTO fdt VALUES (?, ?)', [(1, 'a'), (1, None), (2, 'b')])
loose = con.execute('SELECT COUNT(*) FROM (SELECT x FROM fdt GROUP BY x HAVING COUNT(DISTINCT y) > 1)').fetchone()[0]
strict = con.execute('SELECT COUNT(*) FROM (SELECT x FROM fdt GROUP BY x HAVING COUNT(DISTINCT y) + MAX(y IS NULL) > 1)').fetchone()[0]
print(f'    toy table x=1 -> (a, NULL): loose test {loose} violations, strict test {strict}')
assert (loose, strict) == (0, 1)

# Worked problem 3: joining the tables back gives the file, except what the database leaves out
rec = con.execute("""
SELECT p.seqn, q.rx_use, d.name, d.drug_id, p.days,
       r1.icd10, c1.description, r2.icd10, c2.description, r3.icd10, c3.description,
       (SELECT COUNT(*) FROM prescription AS p2 WHERE p2.seqn = p.seqn)
FROM prescription AS p
JOIN questionnaire AS q USING (seqn)
LEFT JOIN drug AS d USING (drug_id)
LEFT JOIN rx_reason AS r1 ON r1.rx_id = p.rx_id AND r1.position = 1
LEFT JOIN condition AS c1 ON c1.icd10 = r1.icd10
LEFT JOIN rx_reason AS r2 ON r2.rx_id = p.rx_id AND r2.position = 2
LEFT JOIN condition AS c2 ON c2.icd10 = r2.icd10
LEFT JOIN rx_reason AS r3 ON r3.rx_id = p.rx_id AND r3.position = 3
LEFT JOIN condition AS c3 ON c3.icd10 = r3.icd10
ORDER BY p.rx_id""").fetchall()
def nz(v):
    return v if v not in ('',) and v == v else None
mism = {'kept columns': 0, 'drug name codes': 0}
for r, o in zip(rec, used.itertuples()):
    exp = (int(o.SEQN), int(o.RXDUSE), nz(o.RXDDRUG) if o.RXDDRGID else None, nz(o.RXDDRGID),
           None if o.RXDDAYS != o.RXDDAYS else int(o.RXDDAYS),
           nz(o.RXDRSC1), nz(o.RXDRSD1), nz(o.RXDRSC2), nz(o.RXDRSD2), nz(o.RXDRSC3), nz(o.RXDRSD3),
           int(o.RXDCOUNT))
    mism['kept columns'] += r != exp
    mism['drug name codes'] += (not o.RXDDRGID)
non_users = con.execute('SELECT COUNT(*) FROM questionnaire WHERE rx_use IS NOT 1').fetchone()[0]
seen = used.RXQSEEN.value_counts(dropna=False).sort_index().to_dict()
print(f'  WP3: {len(rec)} rows rebuilt, mismatches in the 12 kept columns {mism["kept columns"]}; '
      f'rows whose RXDDRUG code (55555/77777/99999) is lost {mism["drug name codes"]}; '
      f'non-user rows recoverable from questionnaire {non_users}; RXQSEEN values not stored {seen}')
assert len(rec) == 14434 and mism == {'kept columns': 0, 'drug name codes': 134} and non_users == 5209
assert len(raw) == 14434 + 5209
vals = 14434 * 4 + 666 * 2 + 15565 * 3 + 241 * 2
print(f'    values: normalized {vals}; with RXQSEEN in prescription and a table (rx_id, code) for the 134 coded names '
      f'{vals + 14434 + 134 * 2}; file {19643 * 13}')
assert vals == 106245 and vals + 14434 + 268 == 120947 and 19643 * 13 == 255359
assert 120947 + 9254 == 130201 and rq_pct(130201, 255359) == '51'

print('\n== Worked problems (page asserts, Dec 2026)')
# Numbers on the page printed above but not asserted until now (append-only block)
assert (int(second), int(third), int(combo), int(hyp)) == (1070, 187, 1073, 2483)
assert (r1, r2, r3) == (9254, 2, 4697)
assert ids.RXDDRGID.nunique() == 666 and codes.c.nunique() == 241
no_desc = [c for (c,) in con.execute('SELECT icd10 FROM condition WHERE description IS NULL ORDER BY icd10')]
assert no_desc == ['55555', '77777', '99999']
assert int(used.RXQSEEN.eq(1).sum()) == 12543
pairs = con.execute("""SELECT COUNT(*) FROM (SELECT seqn, drug_id FROM prescription WHERE drug_id IS NOT NULL
    GROUP BY seqn, drug_id HAVING COUNT(*) > 1)""").fetchone()[0]
albuterol = con.execute("""SELECT COUNT(*) FROM (SELECT seqn, drug_id FROM prescription WHERE drug_id IS NOT NULL
    GROUP BY seqn, drug_id HAVING COUNT(*) > 1) JOIN drug USING (drug_id) WHERE name = 'ALBUTEROL'""").fetchone()[0]
assert (pairs, albuterol) == (60, 34)
not_examined = con.execute('SELECT COUNT(*) FROM person WHERE seqn NOT IN (SELECT seqn FROM exam)').fetchone()[0]
assert not_examined == 550 == schema['person']['rows'] - schema['exam']['rows']
rd = con.execute('SELECT MIN(reading), MAX(reading) FROM bp_reading').fetchone()
most = con.execute('SELECT MAX(n) FROM (SELECT COUNT(*) AS n FROM bp_reading GROUP BY seqn)').fetchone()[0]
print(f'  not examined {not_examined}; readings numbered {rd[0]} to {rd[1]}, at most {most} rows per person')
assert tuple(rd) == (1, 4) and most == 3
miss = con.execute("""SELECT SUM(age >= 20 AND education IN (7, 9)), SUM(age < 20 AND education IS NULL),
    SUM(income_ratio IS NULL), SUM(income_ratio = 5), SUM(age = 80) FROM person""").fetchone()
assert tuple(miss) == (13, 3685, 1231, 1208, 427)
assert out['integrity']['dup_pk'] == 'IntegrityError: UNIQUE constraint failed: drug.drug_id'
assert out['integrity']['null_name'] == 'IntegrityError: NOT NULL constraint failed: drug.name'
assert out['integrity']['orphan_on'] == 'IntegrityError: FOREIGN KEY constraint failed'
assert out['integrity']['orphan_off'] == 'OK' and out['integrity']['null_pk_rows'] == 2
assert before == [(94117, 74.8), (97938, 86.2), (100082, 72.6), (102778, 84.4)]
assert after == [(100082, 72.6), (94117, 74.8), (102778, 84.4), (97938, 86.2)]
# the query plans before and after the index, on a fresh copy (plan text is version-specific)
fresh = sqlite3.connect(':memory:')
con.backup(fresh)
plan0 = [r[3] for r in fresh.execute('EXPLAIN QUERY PLAN ' + q)]
fresh.execute('CREATE INDEX exam_bmi ON exam (bmi)')
plan1 = [r[3] for r in fresh.execute('EXPLAIN QUERY PLAN ' + q)]
print('  plans for', q, ':', plan0, '->', plan1)
if sqlite3.sqlite_version == '3.49.1':
    assert plan0 == ['SCAN exam'] and plan1 == ['SEARCH exam USING COVERING INDEX exam_bmi (bmi>?)']

assert norm_cells == 106245 == vals   # the normalized cell count from the schema, not only the typed-in product
ds.save(SLUG, ds.jsonable(out))
