"""Numbers for /library/sql-operators-and-clauses.

Data: NHANES 2017-2018 public files (pinned by SHA-256), loaded into SQLite by sqldata.build().
IN and NOT IN with NULLs; BETWEEN and its closed interval; LIKE, GLOB and ESCAPE on drug names;
CASE, COALESCE and NULLIF on survey codes; DISTINCT with NULLs; ORDER BY with NULLs and ties;
LIMIT and OFFSET, and an emulation of FETCH FIRST ... WITH TIES. Deterministic.

Run: python tools/experiments/data-science/sql-operators-and-clauses.py
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sqldata as S  # noqa: E402

con = S.build()
show = lambda q, limit=None: S.show(con, q, limit=limit)  # noqa: E731
print('SQLite', sqlite3.sqlite_version)

print('\n=== IN ===')
show('SELECT code, label FROM race')
show('SELECT COUNT(*) FROM person WHERE race IN (1, 2)')
show('SELECT COUNT(*) FROM person WHERE race = 1 OR race = 2')
show('SELECT COUNT(*) FROM questionnaire WHERE health IN (4, 5)')

print('\n=== NOT IN and NULL ===')
show('SELECT smq020, smq040, COUNT(*) AS people FROM smoking GROUP BY smq020, smq040')
show('SELECT COUNT(*) FROM smoking WHERE smq040 NOT IN (1, 2)')
show('SELECT COUNT(*) FROM smoking WHERE smq040 NOT IN (1, 2) OR smq040 IS NULL')
show('SELECT COUNT(*) FROM smoking WHERE smq020 IN (1, 2)')
show('SELECT COUNT(*) FROM smoking WHERE smq040 NOT IN (1, 2, NULL)')
show('SELECT COUNT(*) FROM smoking WHERE smq040 IN (1, 2, NULL)')

print('\n=== BETWEEN ===')
show('SELECT COUNT(*) FROM person WHERE age BETWEEN 18 AND 39')
show('SELECT COUNT(*) FROM exam WHERE bmi BETWEEN 25 AND 30')
show('SELECT COUNT(*) FROM exam WHERE bmi BETWEEN 30 AND 35')
show('SELECT COUNT(*) FROM exam WHERE bmi = 30')
show('SELECT COUNT(*) FROM exam WHERE bmi >= 25 AND bmi < 30')
show('SELECT COUNT(*) FROM exam WHERE bmi >= 30 AND bmi < 35')

print('\n=== LIKE ===')
show("SELECT drug_id, name FROM drug WHERE name LIKE '%STATIN' ORDER BY name")
show("""
SELECT COUNT(*) AS prescriptions, COUNT(DISTINCT p.seqn) AS people
FROM prescription AS p JOIN drug AS d USING (drug_id)
WHERE d.name LIKE '%STATIN' AND d.name <> 'NYSTATIN'""")
show("""
SELECT COUNT(*) AS prescriptions, COUNT(DISTINCT p.seqn) AS people
FROM prescription AS p JOIN drug AS d USING (drug_id)
WHERE d.name LIKE '%STATIN%' AND d.name <> 'NYSTATIN'""")
show("SELECT name FROM drug WHERE name LIKE '%STATIN%' AND name NOT LIKE '%STATIN' ORDER BY name")
show("SELECT COUNT(*) FROM drug WHERE name LIKE '%;%'")
show("SELECT 'atorvastatin' LIKE 'ATORVASTATIN', 'atorvastatin' GLOB 'ATORVASTATIN', 'ATORVASTATIN' GLOB '*STATIN'")
show("SELECT icd10, description FROM condition WHERE icd10 LIKE 'E11%' ORDER BY icd10")
show("SELECT icd10, description FROM condition WHERE icd10 LIKE 'E11._' ORDER BY icd10")
show("SELECT icd10 FROM condition WHERE icd10 LIKE '___' ORDER BY icd10", limit=5)
show("SELECT COUNT(*) FROM condition WHERE icd10 LIKE '___'")
show(r"SELECT '100%' LIKE '100\%' ESCAPE '\', '1000' LIKE '100\%' ESCAPE '\', '1000' LIKE '100%'")

print('\n=== CASE ===')
show("""
SELECT CASE
         WHEN smq020 = 2 THEN 'never'
         WHEN smq020 = 1 AND smq040 = 3 THEN 'former'
         WHEN smq020 = 1 AND smq040 IN (1, 2) THEN 'current'
       END AS smoking_status,
       COUNT(*) AS people
FROM smoking
GROUP BY smoking_status
ORDER BY people DESC""")
show("""
SELECT CASE health
         WHEN 1 THEN 'excellent' WHEN 2 THEN 'very good' WHEN 3 THEN 'good'
         WHEN 4 THEN 'fair' WHEN 5 THEN 'poor'
         ELSE 'refused or unknown'
       END AS self_rated_health,
       COUNT(*) AS people
FROM questionnaire
GROUP BY self_rated_health
ORDER BY MIN(health)""")
show("SELECT CASE WHEN NULL THEN 'yes' ELSE 'no' END, CASE NULL WHEN NULL THEN 'equal' ELSE 'not equal' END")

print('\n=== COALESCE and NULLIF ===')
show('SELECT COUNT(*) AS readings, SUM(dbp = 0) AS zero_dbp FROM bp_reading')
show("""
SELECT reading, sbp, dbp, NULLIF(dbp, 0) AS dbp_or_null
FROM bp_reading
WHERE dbp = 0
ORDER BY seqn, reading
LIMIT 3""")
show("""
SELECT COUNT(*) AS days_rows, SUM(days IN (77777, 99999)) AS coded,
       SUM(days IS NULL) AS missing,
       MAX(days) AS max_raw,
       MAX(CASE WHEN days IN (77777, 99999) THEN NULL ELSE days END) AS max_clean
FROM prescription""")
show("SELECT COALESCE(NULL, NULL, 'third'), COALESCE(income_ratio, -1) FROM person WHERE seqn = 93706")

print('\n=== DISTINCT ===')
show('SELECT DISTINCT smq040 FROM smoking ORDER BY smq040')
show('SELECT COUNT(DISTINCT smq040) AS values_, COUNT(*) AS rows_ FROM smoking')
show('SELECT COUNT(*) FROM (SELECT DISTINCT race FROM person)')
show('SELECT COUNT(*) FROM (SELECT DISTINCT race, sex FROM person)')
show('SELECT COUNT(DISTINCT seqn) AS people, COUNT(*) AS prescriptions FROM prescription')

print('\n=== ORDER BY: NULLs and ties ===')
show('SELECT seqn, income_ratio FROM person ORDER BY income_ratio LIMIT 3')
show('SELECT seqn, income_ratio FROM person ORDER BY income_ratio NULLS LAST LIMIT 3')
show('SELECT COUNT(*) FROM person WHERE income_ratio = 0')
show('SELECT seqn, age FROM person ORDER BY age DESC LIMIT 5')
show('SELECT COUNT(*) FROM person WHERE age = 80')
show('SELECT seqn, age FROM person ORDER BY age DESC, seqn LIMIT 5')
show('SELECT seqn, age FROM person ORDER BY age DESC, seqn DESC LIMIT 5')
show('SELECT seqn, age FROM person ORDER BY age DESC, seqn LIMIT 5 OFFSET 5')
show("""
SELECT COUNT(*) FROM person
WHERE age >= (SELECT age FROM person ORDER BY age DESC LIMIT 1 OFFSET 4)""")
con.execute('CREATE INDEX person_age ON person (age)')
print('with an index on age, the query without a tie-breaker:')
print(con.execute('EXPLAIN QUERY PLAN SELECT seqn, age FROM person ORDER BY age DESC LIMIT 5').fetchall())
show('SELECT seqn, age FROM person ORDER BY age DESC LIMIT 5')
show('SELECT seqn, age FROM person ORDER BY age DESC, seqn LIMIT 5')
con.execute('DROP INDEX person_age')

print('\n== Review pass (Nov 2026)')
print('  SQLite', sqlite3.sqlite_version)
one = lambda sql: con.execute(sql).fetchone()[0]
assert one(r"SELECT 'a\b' LIKE 'a\b'") == 1      # no default escape character in SQLite
# Worked problem 1: closed classes double count the shared boundary
c1, c2 = one('SELECT COUNT(*) FROM exam WHERE bmi BETWEEN 25 AND 30'), one('SELECT COUNT(*) FROM exam WHERE bmi BETWEEN 30 AND 35')
union_closed = one('SELECT COUNT(*) FROM exam WHERE bmi BETWEEN 25 AND 35')
at30, at35 = one('SELECT COUNT(*) FROM exam WHERE bmi = 30'), one('SELECT COUNT(*) FROM exam WHERE bmi = 35')
h1, h2 = (one('SELECT COUNT(*) FROM exam WHERE bmi >= 25 AND bmi < 30'), one('SELECT COUNT(*) FROM exam WHERE bmi >= 30 AND bmi < 35'))
union_half = one('SELECT COUNT(*) FROM exam WHERE bmi >= 25 AND bmi < 35')
print(f'  WP1: closed {c1} + {c2} = {c1 + c2}; union {union_closed}; at 30.0 {at30}; at 35.0 {at35}; '
      f'half-open {h1} + {h2} = {h1 + h2} = union {union_half}')
assert (c1, c2, union_closed, at30, at35, h1, h2, union_half) == (1990, 1289, 3246, 33, 20, 1957, 1269, 3226)
assert c1 + c2 - at30 == union_closed and h1 + h2 == union_half == union_closed - at35

# Worked problem 2: "first k with ties" by a subquery equals RANK() <= k
def with_ties(table, col, k):
    sub = one(f'SELECT COUNT(*) FROM {table} WHERE {col} >= (SELECT {col} FROM {table} WHERE {col} IS NOT NULL '
              f'ORDER BY {col} DESC LIMIT 1 OFFSET {k - 1})')
    rnk = one(f'SELECT COUNT(*) FROM (SELECT RANK() OVER (ORDER BY {col} DESC) AS r FROM {table} '
              f'WHERE {col} IS NOT NULL) WHERE r <= {k}')
    return sub, rnk
wt = {(c, k): with_ties(t, c, k) for t, c, k in (('person', 'age', 5), ('exam', 'height', 5), ('exam', 'height', 7))}
kth_height = [r[0] for r in con.execute('SELECT height FROM exam WHERE height IS NOT NULL ORDER BY height DESC LIMIT 8')]
too_few = one("SELECT COUNT(*) FROM drug WHERE name LIKE '%VASTATIN' AND name >= "
              "(SELECT name FROM drug WHERE name LIKE '%VASTATIN' ORDER BY name DESC LIMIT 1 OFFSET 9)")
n_vast = one("SELECT COUNT(*) FROM drug WHERE name LIKE '%VASTATIN'")
print(f'  WP2: (subquery, RANK) {wt}; top heights {kth_height}; fewer rows ({n_vast}) than k = 10 gives {too_few}')
assert wt == {('age', 5): (427, 427), ('height', 5): (5, 5), ('height', 7): (8, 8)}
assert kth_height[6] == kth_height[7] == 194.6 and too_few == 0 and n_vast < 10

# Worked problem 3: COALESCE then NULLIF is undone only by a value that never occurs
nulls = one('SELECT COUNT(*) FROM person WHERE income_ratio IS NULL')
zeros = one('SELECT COUNT(*) FROM person WHERE income_ratio = 0')
neg = one('SELECT COUNT(*) FROM person WHERE income_ratio = -1')
back_m1 = one('SELECT COUNT(*) FROM person WHERE NULLIF(COALESCE(income_ratio, -1), -1) IS NULL')
back_0 = one('SELECT COUNT(*) FROM person WHERE NULLIF(COALESCE(income_ratio, 0), 0) IS NULL')
mean_true = one('SELECT AVG(income_ratio) FROM person')
mean_m1 = one('SELECT AVG(COALESCE(income_ratio, -1)) FROM person')
mean_0back = one('SELECT AVG(NULLIF(COALESCE(income_ratio, 0), 0)) FROM person')
print(f'  WP3: NULL {nulls}, zero {zeros}, -1 {neg}; round trip via -1 gives {back_m1} NULLs, via 0 gives {back_0}; '
      f'mean {mean_true:.4f}, with NULL as -1 {mean_m1:.4f}, after the round trip via 0 {mean_0back:.4f}')
assert (nulls, zeros, neg, back_m1, back_0) == (1231, 91, 0, 1231, 1322)
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402
r2 = lambda x: str(Decimal(x).quantize(Decimal('0.01'), ROUND_HALF_UP))
assert (r2(mean_true), r2(mean_m1), r2(mean_0back)) == ('2.38', '1.93', '2.40')

# Fix round (Dec 2026): every other value the page states from its own queries, asserted.
print('\n== Page values (Dec 2026)')
rows = lambda sql: con.execute(sql).fetchall()
# IN and NOT IN
assert one('SELECT COUNT(*) FROM person WHERE race IN (1, 2)') == one('SELECT COUNT(*) FROM person WHERE race = 1 OR race = 2') == 2187
status = dict(rows('SELECT smq020, COUNT(*) FROM smoking GROUP BY smq020'))
never, former = status[2], one('SELECT COUNT(*) FROM smoking WHERE smq020 = 1 AND smq040 = 3')
assert (never, former) == (3497, 1338)
assert one('SELECT COUNT(*) FROM smoking WHERE smq040 NOT IN (1, 2)') == 1338
non_smokers = one('SELECT COUNT(*) FROM smoking WHERE smq020 = 2 OR (smq020 = 1 AND smq040 = 3)')
assert non_smokers == never + former == 4835 and non_smokers / 1338 > 3
assert one('SELECT COUNT(*) FROM smoking WHERE smq040 NOT IN (1, 2) OR smq040 IS NULL') == 5703 == 1338 + 3497 + 868
assert one('SELECT COUNT(*) FROM smoking WHERE smq040 NOT IN (1, 2, NULL)') == 0
assert one('SELECT COUNT(*) FROM smoking WHERE smq040 IN (1, 2, NULL)') == 1021
unasked = rows('SELECT MIN(p.age), MAX(p.age), COUNT(*) FROM smoking AS s JOIN person AS p USING (seqn) WHERE s.smq020 IS NULL')[0]
asked = rows('SELECT MIN(p.age), COUNT(*) FROM smoking AS s JOIN person AS p USING (seqn) WHERE s.smq020 IS NOT NULL')[0]
assert unasked == (12, 17, 868) and asked == (18, 5856)
assert one('SELECT COUNT(*) FROM smoking WHERE smq040 NOT IN ()') == 6724 and one('SELECT NULL NOT IN ()') == 1
print(f'  non-smokers {non_smokers} (never {never}, former {former}); not asked {unasked}; asked {asked}')
# BETWEEN
assert one('SELECT COUNT(*) FROM person WHERE age BETWEEN 18 AND 39') == 1974
assert one('SELECT COUNT(*) FROM exam WHERE bmi IS NOT NULL AND ROUND(bmi, 1) <> bmi') == 0
# LIKE, GLOB, ESCAPE
statins = rows("SELECT drug_id, name FROM drug WHERE name LIKE '%STATIN' ORDER BY name")
assert statins == [('d04105', 'ATORVASTATIN'), ('d05348', 'EZETIMIBE; SIMVASTATIN'), ('d03183', 'FLUVASTATIN'),
                   ('d00280', 'LOVASTATIN'), ('d01233', 'NYSTATIN'), ('d07637', 'PITAVASTATIN'),
                   ('d00348', 'PRAVASTATIN'), ('d04851', 'ROSUVASTATIN'), ('d00746', 'SIMVASTATIN')]
rx = lambda pat: rows(f"""SELECT COUNT(*), COUNT(DISTINCT p.seqn) FROM prescription AS p JOIN drug AS d USING (drug_id)
                          WHERE d.name LIKE '{pat}' AND d.name <> 'NYSTATIN'""")[0]
assert rx('%STATIN') == (1217, 1210) and rx('%STATIN%') == (1225, 1216)
assert rows("SELECT name FROM drug WHERE name LIKE '%STATIN%' AND name NOT LIKE '%STATIN' ORDER BY name") == [
    ('NYSTATIN TOPICAL',), ('NYSTATIN; TRIAMCINOLONE TOPICAL',)]
assert one("SELECT COUNT(*) FROM drug WHERE name LIKE '%;%'") == 117
assert one('SELECT COUNT(*) FROM drug WHERE name <> UPPER(name)') == 0
assert rows("SELECT 'atorvastatin' LIKE 'ATORVASTATIN', 'atorvastatin' GLOB 'ATORVASTATIN', 'ATORVASTATIN' GLOB '*STATIN'") == [(1, 0, 1)]
assert [r[0] for r in rows("SELECT icd10 FROM condition WHERE icd10 LIKE 'E11%' ORDER BY icd10")] == ['E11', 'E11.2', 'E11.2P', 'E11.4', 'E11.8', 'E11.P']
assert [r[0] for r in rows("SELECT icd10 FROM condition WHERE icd10 LIKE 'E11._' ORDER BY icd10")] == ['E11.2', 'E11.4', 'E11.8', 'E11.P']
assert one("SELECT description FROM condition WHERE icd10 = 'E11.P'") == 'Prevent diabetes'
assert one("SELECT COUNT(*) FROM condition WHERE icd10 LIKE '___'") == 92
assert rows(r"SELECT '100%' LIKE '100\%' ESCAPE '\', '1000' LIKE '100\%' ESCAPE '\', '1000' LIKE '100%'") == [(1, 0, 1)]
con.execute('PRAGMA case_sensitive_like = ON')
csl = one("SELECT 'atorvastatin' LIKE 'ATORVASTATIN'")
con.execute('PRAGMA case_sensitive_like = OFF')
assert csl == 0 and one("SELECT 'atorvastatin' LIKE 'ATORVASTATIN'") == 1
try:
    con.execute("SELECT 'a' REGEXP 'a'")
    regexp_error = None
except sqlite3.OperationalError as e:
    regexp_error = str(e)
assert regexp_error == 'no such function: REGEXP'
print(f'  case_sensitive_like ON gives {csl}; REGEXP without a function: {regexp_error}')
# CASE
assert rows("""SELECT CASE WHEN smq020 = 2 THEN 'never' WHEN smq020 = 1 AND smq040 = 3 THEN 'former'
                    WHEN smq020 = 1 AND smq040 IN (1, 2) THEN 'current' END AS s, COUNT(*) AS n
               FROM smoking GROUP BY s ORDER BY n DESC""") == [('never', 3497), ('former', 1338), ('current', 1021), (None, 868)]
assert rows("""SELECT CASE health WHEN 1 THEN 'excellent' WHEN 2 THEN 'very good' WHEN 3 THEN 'good'
                    WHEN 4 THEN 'fair' WHEN 5 THEN 'poor' ELSE 'refused or unknown' END AS h, COUNT(*) AS n
               FROM questionnaire GROUP BY h ORDER BY MIN(health)""") == [
    ('excellent', 2303), ('very good', 2501), ('good', 2847), ('fair', 1335), ('poor', 261), ('refused or unknown', 7)]
assert rows("SELECT CASE WHEN NULL THEN 'yes' ELSE 'no' END, CASE NULL WHEN NULL THEN 'equal' ELSE 'not equal' END, CASE NULL WHEN NULL THEN 1 END") == [('no', 'not equal', None)]
# NULLIF and COALESCE
assert rows('SELECT COUNT(*), SUM(dbp = 0) FROM bp_reading') == [(19959, 394)]
d = rows('SELECT SUM(days IN (77777, 99999)), MAX(days), MAX(CASE WHEN days IN (77777, 99999) THEN NULL ELSE days END) FROM prescription')[0]
assert d == (282, 99999, 21900) and round(99999 / 365) == 274 and 21900 / 365 == 60
assert rows('SELECT COALESCE(NULL, NULL, \'third\'), COALESCE(income_ratio, -1) FROM person WHERE seqn = 93706') == [('third', -1)]
assert one('SELECT MIN(income_ratio) FROM person') == 0.0
# DISTINCT
assert [r[0] for r in rows('SELECT DISTINCT smq040 FROM smoking ORDER BY smq040')] == [None, 1, 2, 3]
assert rows('SELECT COUNT(DISTINCT smq040) FROM smoking') == [(3,)]
assert one('SELECT COUNT(*) FROM (SELECT DISTINCT race FROM person)') == 6 and one('SELECT COUNT(*) FROM (SELECT DISTINCT race, sex FROM person)') == 12
assert rows('SELECT COUNT(DISTINCT seqn), COUNT(*) FROM prescription') == [(4045, 14434)]
# ORDER BY: NULLs and ties
assert one('SELECT COUNT(*) FROM (SELECT income_ratio FROM person ORDER BY income_ratio LIMIT 1231) WHERE income_ratio IS NULL') == 1231
assert [r[1] for r in rows('SELECT seqn, income_ratio FROM person ORDER BY income_ratio NULLS LAST LIMIT 91')] == [0.0] * 91
first5 = [r[0] for r in rows('SELECT seqn FROM person ORDER BY age DESC LIMIT 5')]
asc5 = [r[0] for r in rows('SELECT seqn FROM person WHERE age = 80 ORDER BY seqn LIMIT 5')]
desc5 = [r[0] for r in rows('SELECT seqn FROM person WHERE age = 80 ORDER BY seqn DESC LIMIT 5')]
assert first5 == asc5 == [93768, 93785, 93800, 93816, 93869] and desc5 == [102890, 102883, 102871, 102856, 102828]
assert [r[0] for r in rows('SELECT seqn FROM person ORDER BY age DESC, seqn LIMIT 5 OFFSET 5')] == \
       [r[0] for r in rows('SELECT seqn FROM person ORDER BY age DESC, seqn LIMIT 5, 5')]
# EXPLAIN statements are not re-prepared after a schema change, and Python's sqlite3 caches statements by text,
# so each plan below is asked for with its own text (the trailing comment) to avoid a stale cached plan.
plan_noidx = [r[3] for r in rows('EXPLAIN QUERY PLAN SELECT seqn, age FROM person ORDER BY age DESC LIMIT 5 -- no index')]
con.execute('CREATE INDEX person_age ON person (age)')
idx5 = [r[0] for r in rows('SELECT seqn FROM person ORDER BY age DESC LIMIT 5')]
idx_tb = [r[0] for r in rows('SELECT seqn FROM person ORDER BY age DESC, seqn LIMIT 5')]
plan_idx = [r[3] for r in rows('EXPLAIN QUERY PLAN SELECT seqn, age FROM person ORDER BY age DESC LIMIT 5 -- index')]
con.execute('DROP INDEX person_age')
assert idx5 == desc5 and idx_tb == asc5
plan_key = [r[3] for r in rows('EXPLAIN QUERY PLAN SELECT seqn, age FROM person WHERE seqn > 93869 ORDER BY seqn LIMIT 5')]
plan_off = [r[3] for r in rows('EXPLAIN QUERY PLAN SELECT seqn, age FROM person ORDER BY seqn LIMIT 5 OFFSET 5000')]
print(f'  plans: no index {plan_noidx}; index {plan_idx}; keyset {plan_key}; offset {plan_off}')
if sqlite3.sqlite_version == '3.49.1':   # plans depend on the SQLite version
    assert plan_noidx == ['SCAN person', 'USE TEMP B-TREE FOR ORDER BY']
    assert plan_idx == ['SCAN person USING COVERING INDEX person_age']
    assert plan_key == ['SEARCH person USING INTEGER PRIMARY KEY (rowid>?)'] and plan_off == ['SCAN person']
assert one('SELECT MIN(seqn) FROM person WHERE seqn > 93869') == 93870
# Worked problem 2: heights, missing heights and the NULLS FIRST imitation of PostgreSQL's default
assert kth_height[3] == kth_height[4] == 195.5 and kth_height[5] == 195.0
assert (one('SELECT COUNT(*) FROM exam WHERE height IS NULL'), one('SELECT COUNT(*) FROM exam')) == (688, 8704)
no_filter = one('SELECT COUNT(*) FROM exam WHERE height >= (SELECT height FROM exam ORDER BY height DESC LIMIT 1 OFFSET 4)')
nulls_first = one('SELECT COUNT(*) FROM exam WHERE height >= (SELECT height FROM exam ORDER BY height DESC NULLS FIRST LIMIT 1 OFFSET 4)')
assert (no_filter, nulls_first) == (5, 0)
print(f'  WP2: heights 4-6 {kth_height[3:6]}; no height {688} of 8704; without the filter {no_filter}, NULLS FIRST {nulls_first}')
# In Python: the REGEXP function and the pandas filter find the eight statin products
import re  # noqa: E402
con.create_function('regexp', 2, lambda pattern, s: s is not None and re.search(pattern, s) is not None)
via_re = sorted(r[0] for r in rows("SELECT name FROM drug WHERE name REGEXP '(^|; )[A-Z]+VASTATIN'"))
import pandas as pd  # noqa: E402
drugs = pd.read_sql('SELECT * FROM drug', con)
via_pd = sorted(drugs[drugs.name.str.endswith('STATIN') & (drugs.name != 'NYSTATIN')].name)
assert via_re == via_pd and len(via_re) == n_vast == 8
print(f'  In Python: {len(via_re)} statin products by REGEXP and by pandas')
