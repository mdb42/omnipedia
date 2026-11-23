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

print('\n== Review pass (Nov 2026)')
print('  SQLite', sqlite3.sqlite_version)
one = lambda sql: con.execute(sql).fetchone()[0]
# Worked problem 1: Kleene's three-valued logic as min, max and 1 - p
V = {1: 1.0, 0: 0.0, None: 0.5}
back = {1.0: 1, 0.0: 0, 0.5: None}
for p in (1, 0, None):
    for q in (1, 0, None):
        lit = lambda v: 'NULL' if v is None else str(v)
        a, o, n = con.execute(f'SELECT ({lit(p)}) AND ({lit(q)}), ({lit(p)}) OR ({lit(q)}), NOT ({lit(p)})').fetchone()
        assert a == back[min(V[p], V[q])] and o == back[max(V[p], V[q])] and n == back[1 - V[p]]
        # De Morgan holds in all nine cases; excluded middle fails only when p is unknown
        dm = con.execute(f'SELECT (NOT (({lit(p)}) AND ({lit(q)}))) IS (NOT ({lit(p)}) OR NOT ({lit(q)}))').fetchone()[0]
        assert dm == 1
    em = con.execute(f'SELECT ({lit(p)}) OR NOT ({lit(p)})').fetchone()[0]
    assert em == (None if p is None else 1)
print('  WP1: AND = min, OR = max, NOT = 1 - p on all nine pairs; De Morgan holds; p OR NOT p is NULL when p is NULL')
n_all = one('SELECT COUNT(*) FROM person')
for cond in ('income_ratio < 1', 'income_ratio <> 5'):
    t, f, u = (one(f'SELECT COUNT(*) FROM person WHERE {cond}'), one(f'SELECT COUNT(*) FROM person WHERE NOT ({cond})'),
               one(f'SELECT COUNT(*) FROM person WHERE ({cond}) IS NULL'))
    print(f'    {cond}: true {t}, false {f}, unknown {u}, total {t + f + u}')
    assert t + f + u == n_all == 9254
assert (one('SELECT COUNT(*) FROM person WHERE income_ratio <> 5'), one('SELECT COUNT(*) FROM person WHERE income_ratio = 5')) == (6815, 1208)

# Worked problem 2: the two parenthesizations differ by exactly the men aged 60 and over
A, B, C = 'age >= 60', 'age < 18', "sex = 'female'"
first = one(f'SELECT COUNT(*) FROM person WHERE {A} OR {B} AND {C}')
second = one(f'SELECT COUNT(*) FROM person WHERE ({A} OR {B}) AND {C}')
explicit = one(f'SELECT COUNT(*) FROM person WHERE {A} OR ({B} AND {C})')
men60 = one(f'SELECT COUNT(*) FROM person WHERE {A} AND NOT {C}')
women60 = one(f'SELECT COUNT(*) FROM person WHERE {A} AND {C}')
girls = one(f'SELECT COUNT(*) FROM person WHERE {B} AND {C}')
overlap = one(f'SELECT COUNT(*) FROM person WHERE {A} AND {B}')
nulls = one('SELECT COUNT(*) FROM person WHERE age IS NULL OR sex IS NULL')
print(f'  WP2: first {first} (= explicit {explicit}), second {second}; men 60+ {men60}, women 60+ {women60}, '
      f'girls {girls}; A and B overlap {overlap}; NULL age or sex {nulls}')
assert (first, explicit, second, men60, women60, girls, overlap, nulls) == (3831, 3831, 2742, 1089, 1061, 1681, 0, 0)
assert first - second == men60 and second == women60 + girls

# Worked problem 3: ages stored as text
con.execute('CREATE TEMP TABLE person_text (seqn INTEGER, age TEXT)')
con.execute('INSERT INTO person_text SELECT seqn, CAST(age AS TEXT) FROM person')
mx = one('SELECT MAX(age) FROM person_text')
gt_num = one('SELECT COUNT(*) FROM person WHERE age > 18')
gt_txt = one('SELECT COUNT(*) FROM person_text WHERE age > 18')
gt_txt_q = one("SELECT COUNT(*) FROM person_text WHERE age > '18'")
eq80 = one('SELECT COUNT(*) FROM person_text WHERE age = 80')
gt_cast = one('SELECT COUNT(*) FROM person_text WHERE CAST(age AS INTEGER) > 18')
single = one("SELECT COUNT(*) FROM person_text WHERE length(age) = 1")
single_gt = one("SELECT COUNT(*) FROM person_text WHERE length(age) = 1 AND age > '18'")
first_sorted = [r[0] for r in con.execute('SELECT DISTINCT age FROM person_text ORDER BY age LIMIT 4')]
print(f'  WP3: MAX(age) as text {mx!r}; age > 18: numbers {gt_num}, text column vs 18 {gt_txt}, '
      f"vs '18' {gt_txt_q}, CAST {gt_cast}; age = 80 on text {eq80}; one-digit ages {single}, of which > '18' {single_gt}; "
      f'sorted text {first_sorted}')
assert mx == '9' and gt_num == gt_cast and eq80 == 427 and gt_txt == gt_txt_q
assert gt_txt - gt_num == single_gt - one("SELECT COUNT(*) FROM person_text WHERE length(age) > 1 AND CAST(age AS INTEGER) > 18 AND age <= '18'")
