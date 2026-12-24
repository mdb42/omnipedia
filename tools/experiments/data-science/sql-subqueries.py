"""Numbers for /library/sql-subqueries.

Data: NHANES 2017-2018 public files (pinned by SHA-256), loaded into SQLite by sqldata.build().
Scalar subqueries, including one that returns several rows; IN, EXISTS and the equivalent joins;
NOT IN against NOT EXISTS when the subquery returns a NULL; correlated subqueries compared with a
window function and a join to a derived table; common table expressions; a recursive CTE that
generates the bins of a histogram; query plans for subqueries. Deterministic.

Run: python tools/experiments/data-science/sql-subqueries.py
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sqldata as S  # noqa: E402

con = S.build()
show = lambda q, limit=None: S.show(con, q, limit=limit)  # noqa: E731
plan = lambda q: print('PLAN:', [r[3] for r in con.execute('EXPLAIN QUERY PLAN ' + q)])  # noqa: E731
print('SQLite', sqlite3.sqlite_version)
con.executescript("""
CREATE VIEW person_bp AS
SELECT seqn, AVG(sbp) AS sbp, COUNT(sbp) AS sbp_readings
FROM bp_reading WHERE reading <= 3 GROUP BY seqn;
CREATE VIEW adult_bp AS
SELECT p.seqn, p.sex, p.age, b.sbp
FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL;
""")

print('\n=== Scalar subqueries ===')
show('SELECT COUNT(*), AVG(sbp) FROM adult_bp')
show("""
SELECT COUNT(*) AS above_mean FROM adult_bp
WHERE sbp > (SELECT AVG(sbp) FROM adult_bp)""")
show("""
SELECT seqn, sbp, sbp - (SELECT AVG(sbp) FROM adult_bp) AS above_mean
FROM adult_bp ORDER BY seqn LIMIT 3""")
show('SELECT (SELECT seqn FROM person WHERE age = 80) AS one_of_427')
show('SELECT (SELECT seqn FROM person WHERE age = 200) AS none')
show('SELECT COUNT(*) FROM person WHERE age = 80')

print('\n=== IN, EXISTS and joins: people taking a statin ===')
STATIN = "d.name LIKE '%STATIN' AND d.name <> 'NYSTATIN'"
show(f"""
SELECT COUNT(*) FROM person
WHERE seqn IN (SELECT p.seqn FROM prescription AS p JOIN drug AS d USING (drug_id)
               WHERE {STATIN})""")
show(f"""
SELECT COUNT(*) FROM person AS pe
WHERE EXISTS (SELECT 1 FROM prescription AS p JOIN drug AS d USING (drug_id)
              WHERE p.seqn = pe.seqn AND {STATIN})""")
show(f"""
SELECT COUNT(*) FROM person AS pe
JOIN prescription AS p ON p.seqn = pe.seqn
JOIN drug AS d USING (drug_id)
WHERE {STATIN}""")
show(f"""
SELECT COUNT(DISTINCT pe.seqn) FROM person AS pe
JOIN prescription AS p ON p.seqn = pe.seqn
JOIN drug AS d USING (drug_id)
WHERE {STATIN}""")
show(f"""
SELECT ROUND(AVG(l.chol), 2) AS mean_chol, COUNT(l.chol) AS n FROM lab AS l
WHERE l.seqn IN (SELECT p.seqn FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE {STATIN})""")
show(f"""
SELECT ROUND(AVG(l.chol), 2) AS mean_chol, COUNT(l.chol) AS n FROM lab AS l
JOIN prescription AS p ON p.seqn = l.seqn JOIN drug AS d USING (drug_id)
WHERE {STATIN}""")
plan(f"SELECT COUNT(*) FROM person WHERE seqn IN (SELECT p.seqn FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE {STATIN})")
plan(f"SELECT COUNT(*) FROM person AS pe WHERE EXISTS (SELECT 1 FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE p.seqn = pe.seqn AND {STATIN})")

print('\n=== NOT IN when the subquery returns a NULL ===')
show("""
SELECT COUNT(*) AS rows_, COUNT(drug_id) AS with_id, SUM(drug_id IS NULL) AS without_id
FROM prescription WHERE seqn IN (SELECT seqn FROM person WHERE age < 18)""")
show("SELECT COUNT(*) FROM drug")
show("""
SELECT COUNT(*) AS drugs_no_child_takes FROM drug
WHERE drug_id NOT IN (SELECT p.drug_id FROM prescription AS p JOIN person AS pe USING (seqn)
                      WHERE pe.age < 18)""")
show("""
SELECT COUNT(*) AS drugs_no_child_takes FROM drug AS d
WHERE NOT EXISTS (SELECT 1 FROM prescription AS p JOIN person AS pe USING (seqn)
                  WHERE pe.age < 18 AND p.drug_id = d.drug_id)""")
show("""
SELECT COUNT(*) AS drugs_no_child_takes FROM drug
WHERE drug_id NOT IN (SELECT p.drug_id FROM prescription AS p JOIN person AS pe USING (seqn)
                      WHERE pe.age < 18 AND p.drug_id IS NOT NULL)""")
show("""
SELECT COUNT(*) AS drugs_a_child_takes FROM drug
WHERE drug_id IN (SELECT p.drug_id FROM prescription AS p JOIN person AS pe USING (seqn)
                  WHERE pe.age < 18)""")

print('\n=== Correlated subqueries ===')
show("""
SELECT COUNT(*) AS above_group_mean FROM adult_bp AS a
WHERE a.sbp > (SELECT AVG(b.sbp) FROM adult_bp AS b
               WHERE b.sex = a.sex AND b.age / 10 = a.age / 10)""")
show("""
SELECT COUNT(*) AS above_group_mean FROM (
  SELECT sbp, AVG(sbp) OVER (PARTITION BY sex, age / 10) AS m FROM adult_bp)
WHERE sbp > m""")
show("""
SELECT COUNT(*) AS above_group_mean
FROM adult_bp AS a
JOIN (SELECT sex, age / 10 AS decade, AVG(sbp) AS m FROM adult_bp GROUP BY sex, decade) AS g
  ON g.sex = a.sex AND g.decade = a.age / 10
WHERE a.sbp > g.m""")
plan("""SELECT COUNT(*) FROM adult_bp AS a WHERE a.sbp > (SELECT AVG(b.sbp) FROM adult_bp AS b
        WHERE b.sex = a.sex AND b.age / 10 = a.age / 10)""")
show("""
SELECT pe.seqn, pe.age,
       (SELECT COUNT(*) FROM prescription AS p WHERE p.seqn = pe.seqn) AS medicines
FROM person AS pe
ORDER BY pe.seqn
LIMIT 4""")

print('\n=== Derived tables and common table expressions ===')
show("""
SELECT sex, COUNT(*) AS adults, ROUND(AVG(sbp), 2) AS mean_sbp
FROM (SELECT p.seqn, p.sex, AVG(r.sbp) AS sbp
      FROM person AS p JOIN bp_reading AS r USING (seqn)
      WHERE p.age >= 18 AND r.reading <= 3
      GROUP BY p.seqn, p.sex) AS per_person
GROUP BY sex""")
show("""
WITH per_person AS (
    SELECT seqn, AVG(sbp) AS sbp
    FROM bp_reading
    WHERE reading <= 3
    GROUP BY seqn
),
statin_users AS (
    SELECT DISTINCT p.seqn
    FROM prescription AS p JOIN drug AS d USING (drug_id)
    WHERE d.name LIKE '%STATIN' AND d.name <> 'NYSTATIN'
)
SELECT CASE WHEN s.seqn IS NULL THEN 'no statin' ELSE 'statin' END AS group_,
       COUNT(*) AS adults,
       ROUND(AVG(b.sbp), 2) AS mean_sbp,
       ROUND(AVG(l.chol), 2) AS mean_chol
FROM person AS pe
JOIN per_person AS b USING (seqn)
LEFT JOIN lab AS l USING (seqn)
LEFT JOIN statin_users AS s USING (seqn)
WHERE pe.age >= 40
GROUP BY group_""")
show("""
WITH statin_users AS (
    SELECT DISTINCT p.seqn FROM prescription AS p JOIN drug AS d USING (drug_id)
    WHERE d.name LIKE '%STATIN' AND d.name <> 'NYSTATIN')
SELECT CASE WHEN s.seqn IS NULL THEN 'no statin' ELSE 'statin' END AS group_,
       COUNT(l.chol) AS with_chol, ROUND(AVG(pe.age), 1) AS mean_age
FROM person AS pe
LEFT JOIN lab AS l USING (seqn)
LEFT JOIN statin_users AS s USING (seqn)
WHERE pe.age >= 40 AND pe.seqn IN (SELECT seqn FROM bp_reading WHERE reading <= 3)
GROUP BY group_""")

print('\n=== Recursive CTE: the bins of a histogram ===')
show("""
WITH RECURSIVE bins(lower) AS (
    SELECT 10
    UNION ALL
    SELECT lower + 5 FROM bins WHERE lower < 85
)
SELECT b.lower, b.lower + 5 AS upper, COUNT(e.seqn) AS adults
FROM bins AS b
LEFT JOIN (SELECT e.seqn, e.bmi FROM exam AS e JOIN person AS p USING (seqn) WHERE p.age >= 20) AS e
  ON e.bmi >= b.lower AND e.bmi < b.lower + 5
GROUP BY b.lower
ORDER BY b.lower""")
show("""
SELECT CAST(bmi / 5 AS INTEGER) * 5 AS lower, COUNT(*) AS adults
FROM exam JOIN person USING (seqn)
WHERE age >= 20 AND bmi IS NOT NULL
GROUP BY lower ORDER BY lower""")
show("""
WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 5)
SELECT i, i * i AS square FROM n""")
show("""
WITH RECURSIVE fib(k, a, b) AS (
    SELECT 1, 0, 1
    UNION ALL
    SELECT k + 1, b, a + b FROM fib WHERE k < 10)
SELECT k, a FROM fib""")

print('\n== Review pass (Nov 2026)')
print('  SQLite', sqlite3.sqlite_version)
one = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731
# Worked problem 1: NOT IN and NOT EXISTS agree except for NULLs on either side and an empty list
child = 'SELECT p.drug_id FROM prescription AS p JOIN person AS pe USING (seqn) WHERE pe.age < 18'
a = one(f'SELECT COUNT(*) FROM drug WHERE drug_id NOT IN ({child})')
b = one(f'SELECT COUNT(*) FROM drug WHERE drug_id NOT IN ({child} AND p.drug_id IS NOT NULL)')
c = one(f"""SELECT COUNT(*) FROM drug AS d WHERE NOT EXISTS (SELECT 1 FROM prescription AS p JOIN person AS pe USING (seqn)
           WHERE pe.age < 18 AND p.drug_id = d.drug_id)""")
statin_ids = "SELECT drug_id FROM drug WHERE name LIKE '%STATIN' AND name <> 'NYSTATIN'"
d_in = one(f'SELECT COUNT(*) FROM prescription WHERE drug_id NOT IN ({statin_ids})')
d_ex = one(f"""SELECT COUNT(*) FROM prescription AS p WHERE NOT EXISTS
             (SELECT 1 FROM drug AS d WHERE d.name LIKE '%STATIN' AND d.name <> 'NYSTATIN' AND d.drug_id = p.drug_id)""")
null_rx = one('SELECT COUNT(*) FROM prescription WHERE drug_id IS NULL')
empty_in = one('SELECT COUNT(*) FROM prescription WHERE drug_id NOT IN (SELECT drug_id FROM drug WHERE 0)')
null_lit = (con.execute('SELECT NULL NOT IN (SELECT 1 WHERE 0), NULL NOT IN (1, 2), 3 NOT IN (1, NULL), 1 NOT IN (1, NULL)').fetchone())
print(f'  WP1: drugs no child takes: NOT IN {a}, NOT IN without NULLs {b}, NOT EXISTS {c}; '
      f'prescriptions not for a statin: NOT IN {d_in}, NOT EXISTS {d_ex} (NULL drug_id {null_rx}); '
      f'NOT IN an empty list {empty_in}; NULL NOT IN (), NULL NOT IN (1,2), 3 NOT IN (1,NULL), 1 NOT IN (1,NULL) = {null_lit}')
assert (a, b, c) == (0, 475, 475) and d_ex - d_in == null_rx == 134 and empty_in == 14434
assert null_lit == (1, None, None, 0)

# Worked problem 2: a correlated subquery and a window function differ when the group key can be NULL
con.execute("""CREATE TEMP TABLE adult_ed AS SELECT a.seqn, a.sbp, p.education FROM adult_bp AS a JOIN person AS p USING (seqn)""")
con.execute('CREATE INDEX temp.adult_ed_education ON adult_ed (education)')
corr_eq = one("""SELECT COUNT(*) FROM adult_ed AS a WHERE a.sbp > (SELECT AVG(b.sbp) FROM adult_ed AS b WHERE b.education = a.education)""")
corr_is = one("""SELECT COUNT(*) FROM adult_ed AS a WHERE a.sbp > (SELECT AVG(b.sbp) FROM adult_ed AS b WHERE b.education IS a.education)""")
window = one("""SELECT COUNT(*) FROM (SELECT sbp, AVG(sbp) OVER (PARTITION BY education) AS m FROM adult_ed) WHERE sbp > m""")
grouped = one("""SELECT COUNT(*) FROM adult_ed AS a JOIN (SELECT education, AVG(sbp) AS m FROM adult_ed GROUP BY education) AS g
                 ON g.education = a.education WHERE a.sbp > g.m""")
null_ed = one('SELECT COUNT(*) FROM adult_ed WHERE education IS NULL')
null_above = one("""SELECT COUNT(*) FROM adult_ed WHERE education IS NULL
                    AND sbp > (SELECT AVG(sbp) FROM adult_ed WHERE education IS NULL)""")
print(f'  WP2: above own education group: correlated with = {corr_eq}, with IS {corr_is}, window {window}, '
      f'grouped join on = {grouped}; adults with NULL education {null_ed}, of them above their group mean {null_above}')
assert corr_is == window == corr_eq + null_above and grouped == corr_eq and null_above > 0
# Worked problem 3: recursion with UNION ALL and with UNION
counting = [r[0] for r in con.execute('WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 5) SELECT i FROM n')]
cyc_union = [r[0] for r in con.execute('WITH RECURSIVE n(i) AS (SELECT 1 UNION SELECT i % 5 + 1 FROM n) SELECT i FROM n')]
cyc_all = [r[0] for r in con.execute('WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i % 5 + 1 FROM n LIMIT 12) SELECT i FROM n')]
bins = one('WITH RECURSIVE bins(lower) AS (SELECT 10 UNION ALL SELECT lower + 5 FROM bins WHERE lower < 85) SELECT COUNT(*) FROM bins')
print(f'  WP3: counting {counting}; cycle with UNION {cyc_union}; cycle with UNION ALL, LIMIT 12 {cyc_all}; BMI bins {bins}')
assert counting == [1, 2, 3, 4, 5] and sorted(cyc_union) == [1, 2, 3, 4, 5] and len(cyc_all) == 12 and bins == 16

# Fix round (Dec 2026): asserts for every number the page shows that the blocks above print without asserting,
# and for the checks the page reports as run on SQLite 3.49.1. New lines only; nothing above changes.
print('\n== Fix round (Dec 2026)')
import math  # noqa: E402
import pandas as pd  # noqa: E402
rows = lambda sql: con.execute(sql).fetchall()  # noqa: E731
n_adults, mean_sbp = con.execute('SELECT COUNT(*), AVG(sbp) FROM adult_bp').fetchone()
above = one('SELECT COUNT(*) FROM adult_bp WHERE sbp > (SELECT AVG(sbp) FROM adult_bp)')
no_alias = one('SELECT COUNT(*) FROM adult_bp WHERE sbp > (SELECT AVG(sbp) FROM adult_bp WHERE sex = sex AND age / 10 = age / 10)')
first80, min80, n80 = one('SELECT (SELECT seqn FROM person WHERE age = 80)'), one('SELECT MIN(seqn) FROM person WHERE age = 80'), one('SELECT COUNT(*) FROM person WHERE age = 80')
print(f'  scalar: adults {n_adults}, mean sbp {mean_sbp:.4f}, above {above}, without aliases {no_alias}; age 80: first {first80}, lowest {min80}, people {n80}')
assert (n_adults, round(mean_sbp, 2), above, no_alias) == (5247, 126.36, 2247, 2247)
assert (first80, min80, n80) == (93768, 93768, 427)
try:
    con.execute('SELECT (SELECT seqn, age FROM person WHERE age = 80)').fetchall()
    two_col = None
except sqlite3.OperationalError as e:
    two_col = str(e)
print(f'  two-column scalar subquery: {two_col}')
assert two_col == 'sub-select returns 2 columns - expected 1'
ST = "d.name LIKE '%STATIN' AND d.name <> 'NYSTATIN'"
s_in = one(f'SELECT COUNT(*) FROM person WHERE seqn IN (SELECT p.seqn FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE {ST})')
s_ex = one(f'SELECT COUNT(*) FROM person AS pe WHERE EXISTS (SELECT 1 FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE p.seqn = pe.seqn AND {ST})')
s_join, s_dist = con.execute(f'SELECT COUNT(*), COUNT(DISTINCT p.seqn) FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE {ST}').fetchone()
per_person = rows(f'SELECT n, COUNT(*) FROM (SELECT p.seqn, COUNT(*) AS n FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE {ST} GROUP BY p.seqn) GROUP BY n ORDER BY n')
chol_in = con.execute(f'SELECT AVG(chol), COUNT(chol) FROM lab WHERE seqn IN (SELECT p.seqn FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE {ST})').fetchone()
chol_join = con.execute(f'SELECT AVG(l.chol), COUNT(l.chol) FROM lab AS l JOIN prescription AS p ON p.seqn = l.seqn JOIN drug AS d USING (drug_id) WHERE {ST}').fetchone()
print(f'  statins: IN {s_in}, EXISTS {s_ex}, join rows {s_join}, distinct {s_dist}; people by statin rows {per_person}; '
      f'cholesterol IN {chol_in[0]:.4f} over {chol_in[1]}, join {chol_join[0]:.4f} over {chol_join[1]}')
assert (s_in, s_ex, s_join, s_dist) == (1210, 1210, 1217, 1210) and per_person == [(1, 1203), (2, 7)]
assert (round(chol_in[0], 2), chol_in[1], round(chol_join[0], 2), chol_join[1]) == (169.5, 1088, 169.41, 1093)
if sqlite3.sqlite_version == '3.49.1':
    q_in = f'SELECT COUNT(*) FROM person WHERE seqn IN (SELECT p.seqn FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE {ST})'
    q_ex = f'SELECT COUNT(*) FROM person AS pe WHERE EXISTS (SELECT 1 FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE p.seqn = pe.seqn AND {ST})'
    p_in = [r[3] for r in con.execute('EXPLAIN QUERY PLAN ' + q_in)]
    p_ex = [r[3] for r in con.execute('EXPLAIN QUERY PLAN ' + q_ex)]
    ops = [r[1] for r in con.execute('EXPLAIN ' + q_in)]
    p80 = [r[3] for r in con.execute('EXPLAIN QUERY PLAN SELECT (SELECT seqn FROM person WHERE age = 80)')]
    print(f'  plans (3.49.1): IN {p_in}; Bloom filter opcodes {[o for o in ops if "Filter" in o]}; EXISTS {p_ex[:2]}; age 80 {p80}')
    assert p_in[0] == 'SEARCH person USING INTEGER PRIMARY KEY (rowid=?)' and 'LIST SUBQUERY 1' in p_in and 'CREATE BLOOM FILTER' in p_in
    assert [o for o in ops if 'Filter' in o] == ['FilterAdd']  # filled, never probed
    assert p_ex[:2] == ['SCAN pe', 'CORRELATED SCALAR SUBQUERY 1'] and 'SCAN person' in p80
c_corr = one('SELECT COUNT(*) FROM adult_bp AS a WHERE a.sbp > (SELECT AVG(b.sbp) FROM adult_bp AS b WHERE b.sex = a.sex AND b.age / 10 = a.age / 10)')
c_win = one('SELECT COUNT(*) FROM (SELECT sbp, AVG(sbp) OVER (PARTITION BY sex, age / 10) AS m FROM adult_bp) WHERE sbp > m')
c_grp = one('SELECT COUNT(*) FROM adult_bp AS a JOIN (SELECT sex, age / 10 AS decade, AVG(sbp) AS m FROM adult_bp GROUP BY sex, decade) AS g ON g.sex = a.sex AND g.decade = a.age / 10 WHERE a.sbp > g.m')
n_groups = one('SELECT COUNT(*) FROM (SELECT DISTINCT sex, age / 10 FROM adult_bp)')
ed_age = rows('SELECT p.age, COUNT(*) FROM adult_bp AS a JOIN person AS p USING (seqn) WHERE p.education IS NULL GROUP BY p.age ORDER BY p.age')
ed_old = one('SELECT COUNT(*) FROM person WHERE age >= 20 AND education IS NULL')
meds = rows('SELECT pe.seqn, (SELECT COUNT(*) FROM prescription AS p WHERE p.seqn = pe.seqn) FROM person AS pe WHERE pe.seqn IN (93703, 93705) ORDER BY pe.seqn')
print(f'  correlated {c_corr}, window {c_win}, grouped join {c_grp}, groups {n_groups}; education: corr {corr_eq}, window {window}, '
      f'NULL {null_ed} by age {ed_age}, NULL at 20+ {ed_old}, above own group {null_above}; medicines {meds}')
assert (c_corr, c_win, c_grp, n_groups) == (2368, 2368, 2368, 16)
assert (corr_eq, corr_is, window, grouped, null_ed, null_above) == (2159, 2284, 2284, 2159, 251, 125)
assert ed_age == [(18, 128), (19, 123)] and ed_old == 0 and meds == [(93703, 0), (93705, 3)]
sex_rows = rows("""SELECT sex, COUNT(*), AVG(sbp) FROM (SELECT p.seqn, p.sex, AVG(r.sbp) AS sbp FROM person AS p JOIN bp_reading AS r USING (seqn)
                   WHERE p.age >= 18 AND r.reading <= 3 GROUP BY p.seqn, p.sex) AS per_person GROUP BY sex ORDER BY sex""")
unnamed = one('SELECT COUNT(*) FROM (SELECT seqn FROM person)')
cte = rows(f"""WITH per_person AS (SELECT seqn, AVG(sbp) AS sbp FROM bp_reading WHERE reading <= 3 GROUP BY seqn),
  statin_users AS (SELECT DISTINCT p.seqn FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE {ST})
SELECT s.seqn IS NOT NULL AS statin, COUNT(*), AVG(b.sbp), AVG(l.chol), COUNT(l.chol), AVG(pe.age)
FROM person AS pe JOIN per_person AS b USING (seqn) LEFT JOIN lab AS l USING (seqn) LEFT JOIN statin_users AS s USING (seqn)
WHERE pe.age >= 40 GROUP BY statin ORDER BY statin""")
print(f'  derived table by sex {[(s, n, round(m, 4)) for s, n, m in sex_rows]}; unnamed derived table {unnamed}; '
      f'CTE (no statin, statin) {[(n, round(b, 4), round(c, 4), nc, round(a, 4)) for _, n, b, c, nc, a in cte]}')
assert [(s, n, round(m, 2)) for s, n, m in sex_rows] == [('female', 2700, 125.37), ('male', 2547, 127.41)] and unnamed == 9254
assert [(n, round(b, 2), round(c, 2), nc, round(a, 1)) for _, n, b, c, nc, a in cte] == [(2411, 131.19, 202.02, 2267, 58.0), (1091, 134.12, 169.14, 1037, 66.9)]
assert round(cte[0][3] - cte[1][3]) == 33 and round(cte[1][2] - cte[0][2]) == 3
hist = rows("""WITH RECURSIVE bins(lower) AS (SELECT 10 UNION ALL SELECT lower + 5 FROM bins WHERE lower < 85)
SELECT b.lower, COUNT(e.seqn), COUNT(*) FROM bins AS b
LEFT JOIN (SELECT e.seqn, e.bmi FROM exam AS e JOIN person AS p USING (seqn) WHERE p.age >= 20) AS e
  ON e.bmi >= b.lower AND e.bmi < b.lower + 5 GROUP BY b.lower ORDER BY b.lower""")
grouped_bins = one('SELECT COUNT(*) FROM (SELECT CAST(bmi / 5 AS INTEGER) * 5 AS lower FROM exam JOIN person USING (seqn) WHERE age >= 20 AND bmi IS NOT NULL GROUP BY lower)')
try:
    rows('SELECT value FROM generate_series(1, 3)')
    gen_series = None
except sqlite3.OperationalError as e:
    gen_series = str(e)
depth_limit = one('WITH RECURSIVE n(i, d) AS (SELECT 1, 0 UNION SELECT i % 5 + 1, d + 1 FROM n LIMIT 12) SELECT COUNT(*) FROM n')
depth_where = rows('WITH RECURSIVE n(i, d) AS (SELECT 1, 0 UNION SELECT i % 5 + 1, d + 1 FROM n WHERE d < 9) SELECT i, COUNT(*) FROM n GROUP BY i ORDER BY i')
print(f'  histogram {[(b, c) for b, c, _ in hist]}; empty bin COUNT(*) {[a for b, _, a in hist if b == 75]}; GROUP BY rows {grouped_bins}; '
      f'generate_series: {gen_series}; depth column with UNION: LIMIT 12 gives {depth_limit} rows, d < 9 gives {depth_where}')
assert [c for _, c, _ in hist] == [3, 233, 1101, 1667, 1132, 569, 277, 101, 50, 22, 12, 5, 1, 0, 1, 1]
assert [a for b, _, a in hist if b == 75] == [1] and grouped_bins == 15
assert gen_series == 'no such table: generate_series'
assert depth_limit == 12 and depth_where == [(1, 2), (2, 2), (3, 2), (4, 2), (5, 2)]
child_sql = 'SELECT p.drug_id FROM prescription AS p JOIN person AS pe USING (seqn) WHERE pe.age < 18'
child_drugs = pd.read_sql(child_sql, con)
drug_df = pd.read_sql('SELECT * FROM drug', con)
pd_anti = int((~drug_df.drug_id.isin(child_drugs.drug_id)).sum())
print(f'  pandas {pd.__version__}: isin anti-join {pd_anti}; missing in the children\'s list {int(child_drugs.drug_id.isna().sum())}, '
      f'in drug {int(drug_df.drug_id.isna().sum())}; a_child_takes {one(f"SELECT COUNT(DISTINCT drug_id) FROM ({child_sql})")}')
assert pd_anti == 475 and int(child_drugs.drug_id.isna().sum()) == 23 and int(drug_df.drug_id.isna().sum()) == 0
assert one(f'SELECT COUNT(DISTINCT drug_id) FROM ({child_sql})') == 191 and one('SELECT COUNT(*) FROM drug') == 666
first_dev = con.execute('SELECT seqn, sbp - (SELECT AVG(sbp) FROM adult_bp) FROM adult_bp ORDER BY seqn LIMIT 1').fetchone()
child_rx = con.execute('SELECT COUNT(*), SUM(drug_id IS NULL) FROM prescription WHERE seqn IN (SELECT seqn FROM person WHERE age < 18)').fetchone()
print(f'  first adult {first_dev[0]} above the mean by {first_dev[1]:.4f}; children\'s prescriptions {child_rx[0]}, NULL drug_id {child_rx[1]}')
assert first_dev[0] == 93705 and round(first_dev[1], 2) == 75.64 and tuple(child_rx) == (1082, 23)
print('  fix-round asserts passed')
