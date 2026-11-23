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
