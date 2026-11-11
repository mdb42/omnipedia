"""Numbers for /library/simple-sql-queries.

Data: NHANES 2017-2018 public files (pinned by SHA-256), loaded into SQLite by sqldata.build().
SELECT, FROM and WHERE on single tables; expressions and integer division; operator precedence;
NULL and three-valued logic with their effect on real counts; SQLite's treatment of quotes and of
comparisons between numbers and text; a query plan before and after an index. Deterministic.

Run: python tools/experiments/data-science/simple-sql-queries.py
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sqldata as S  # noqa: E402

con = S.build()
show = lambda q, limit=None: S.show(con, q, limit=limit)  # noqa: E731
print('SQLite', sqlite3.sqlite_version)

print('\n=== SELECT, FROM, WHERE ===')
show("""
SELECT seqn, sex, age
FROM person
WHERE age >= 18
ORDER BY seqn
LIMIT 3""")
show('SELECT COUNT(*) AS adults FROM person WHERE age >= 18')
show('SELECT COUNT(*) AS examined_adults FROM person WHERE age >= 18 AND status = 2')
show('SELECT sex, COUNT(*) FROM person GROUP BY sex')

print('\n=== Expressions ===')
show("""
SELECT seqn, weight, height, bmi,
       weight / ((height / 100) * (height / 100)) AS bmi_computed
FROM exam
ORDER BY seqn
LIMIT 3""")
show("""
SELECT COUNT(*) AS measured,
       SUM(ROUND(weight / ((height / 100) * (height / 100)), 1) = bmi) AS agree
FROM exam
WHERE weight IS NOT NULL AND height IS NOT NULL AND bmi IS NOT NULL""")
show("SELECT 7 / 2, 7 / 2.0, CAST(7 AS REAL) / 2, 7 % 2, -7 / 2")
show("""
SELECT age / 10 * 10 AS decade, COUNT(*) AS people
FROM person
WHERE age >= 18
GROUP BY decade
ORDER BY decade""")

print('\n=== Precedence: AND before OR ===')
show("""
SELECT COUNT(*) FROM person
WHERE age >= 60 OR age < 18 AND sex = 'female'""")
show("""
SELECT COUNT(*) FROM person
WHERE (age >= 60 OR age < 18) AND sex = 'female'""")
show("SELECT COUNT(*) FROM person WHERE age >= 60")
show("SELECT COUNT(*) FROM person WHERE age < 18 AND sex = 'female'")

print('\n=== Three-valued logic ===')
show("""
WITH v(x) AS (VALUES (1), (0), (NULL))
SELECT a.x AS p, b.x AS q, a.x AND b.x AS p_and_q, a.x OR b.x AS p_or_q, NOT a.x AS not_p
FROM v AS a, v AS b""")
show("SELECT NULL = NULL, NULL <> NULL, NULL IS NULL, 1 + NULL, NULL * 0")

print('\n=== NULL in WHERE ===')
show("SELECT COUNT(*) FROM person WHERE income_ratio = NULL")
show("SELECT COUNT(*) FROM person WHERE income_ratio IS NULL")
show("SELECT COUNT(*) FROM person WHERE income_ratio < 1")
show("SELECT COUNT(*) FROM person WHERE NOT (income_ratio < 1)")
show("SELECT COUNT(*) FROM person WHERE income_ratio < 1 OR NOT (income_ratio < 1)")
show("SELECT COUNT(*) FROM person WHERE income_ratio <> 5")
show("SELECT COUNT(*) FROM person WHERE income_ratio <> 5 OR income_ratio IS NULL")
show("SELECT COUNT(*) FROM person WHERE income_ratio IS NOT 5")

print('\n=== Quotes, and numbers against text ===')
show("""SELECT COUNT(*) FROM person WHERE sex = 'male'""")
show("""SELECT COUNT(*) FROM person WHERE sex = "male" """)
show("""SELECT COUNT(*) FROM person WHERE "sexx" = 'male'""")
try:
    con.execute("SELECT COUNT(*) FROM person WHERE sexx = 'male'")
except sqlite3.Error as e:
    print('unquoted misspelling:', type(e).__name__, e)
show("SELECT 1 = '1', '10' < '9', 10 < 9")
show("SELECT COUNT(*) FROM person WHERE age = '80'")
show("SELECT COUNT(*) FROM person WHERE age = 80")

print('\n=== An alias in WHERE (SQLite accepts it; standard SQL does not) ===')
show("""
SELECT seqn, weight / ((height / 100) * (height / 100)) AS bmi_computed
FROM exam
WHERE bmi_computed > 70
ORDER BY seqn""")

print('\n=== The same query, two plans ===')
q = 'SELECT seqn, bmi FROM exam WHERE bmi > 70'
print('plan before index:', con.execute('EXPLAIN QUERY PLAN ' + q).fetchall())
r1 = con.execute(q).fetchall()
con.execute('CREATE INDEX exam_bmi ON exam (bmi)')
print('plan after index: ', con.execute('EXPLAIN QUERY PLAN ' + q).fetchall())
r2 = con.execute(q).fetchall()
print('rows before:', r1, '\nrows after: ', r2, '\nsame set:', sorted(r1) == sorted(r2))
con.execute('DROP INDEX exam_bmi')

print('\n=== Comments ===')
show("""
SELECT seqn, age      -- the person and age
FROM person
-- WHERE age >= 18
ORDER BY age DESC, seqn
LIMIT 2""")
