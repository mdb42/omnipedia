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
