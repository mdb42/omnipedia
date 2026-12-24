"""Numbers for /library/sql-joins.

Data: NHANES 2017-2018 public files (pinned by SHA-256), loaded into SQLite by sqldata.build().
Cross, natural, inner, left, right and full joins and their row counts; FULL JOIN emulated for
SQLite before 3.39.0 and checked against the native one (and the error from an older SQLite, when
one is available); ON against WHERE in an outer join; a self-join of drugs taken together; three
anti-joins; a band join to BMI classes; a join that multiplies rows and the mean it distorts.
Deterministic. Writes data/sql-joins.json (for the figure).

Run: python tools/experiments/data-science/sql-joins.py
"""
import os
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsdata as ds  # noqa: E402
import sqldata as S  # noqa: E402

con = S.build()
show = lambda q, limit=None: S.show(con, q, limit=limit)  # noqa: E731
one = lambda q: con.execute(q).fetchone()[0]  # noqa: E731
print('SQLite', sqlite3.sqlite_version)
out = {}

print('\n=== Cartesian product and NATURAL JOIN ===')
show('SELECT COUNT(*) FROM person CROSS JOIN race')
show('SELECT COUNT(*) FROM person, race')
show('SELECT COUNT(*) FROM person NATURAL JOIN race')
show('SELECT COUNT(*) FROM exam NATURAL JOIN lab')

print('\n=== Inner join ===')
show("""
SELECT r.label, COUNT(*) AS people
FROM person AS p
JOIN race AS r ON p.race = r.code
GROUP BY r.label
ORDER BY people DESC""")
show('SELECT COUNT(*) FROM person AS p, race AS r WHERE p.race = r.code')
try:
    con.execute('SELECT seqn, bmi FROM person JOIN exam ON person.seqn = exam.seqn').fetchall()
except sqlite3.Error as e:
    print('ambiguous:', type(e).__name__, e)
show('SELECT COUNT(*) FROM person JOIN exam USING (seqn)')

print('\n=== Left join ===')
show("""
SELECT COUNT(*) AS rows_, COUNT(e.seqn) AS with_exam, SUM(e.seqn IS NULL) AS without_exam
FROM person AS p
LEFT JOIN exam AS e ON e.seqn = p.seqn""")
show("""
SELECT p.status, COUNT(*) AS people, COUNT(e.seqn) AS with_exam
FROM person AS p LEFT JOIN exam AS e USING (seqn)
GROUP BY p.status""")

print('\n=== Smoking questionnaire against laboratory: every join type ===')
parts = {
    'smoking': one('SELECT COUNT(*) FROM smoking'),
    'lab': one('SELECT COUNT(*) FROM lab'),
    'inner': one('SELECT COUNT(*) FROM smoking AS s JOIN lab AS l ON l.seqn = s.seqn'),
    'left': one('SELECT COUNT(*) FROM smoking AS s LEFT JOIN lab AS l ON l.seqn = s.seqn'),
    'right': one('SELECT COUNT(*) FROM smoking AS s RIGHT JOIN lab AS l ON l.seqn = s.seqn'),
    'full': one('SELECT COUNT(*) FROM smoking AS s FULL JOIN lab AS l ON l.seqn = s.seqn'),
}
parts['smoking_only'] = parts['left'] - parts['inner']
parts['lab_only'] = parts['right'] - parts['inner']
print(parts)
out['venn'] = parts
show("""
SELECT CASE WHEN s.seqn IS NULL THEN 'lab only'
            WHEN l.seqn IS NULL THEN 'smoking only' ELSE 'both' END AS part,
       COUNT(*) AS people,
       MIN(COALESCE(p1.age, p2.age)) AS min_age, MAX(COALESCE(p1.age, p2.age)) AS max_age
FROM smoking AS s
FULL JOIN lab AS l ON l.seqn = s.seqn
LEFT JOIN person AS p1 ON p1.seqn = s.seqn
LEFT JOIN person AS p2 ON p2.seqn = l.seqn
GROUP BY part
ORDER BY part""")
show("""
SELECT p.status, COUNT(*) FROM smoking AS s JOIN person AS p USING (seqn)
WHERE NOT EXISTS (SELECT 1 FROM lab AS l WHERE l.seqn = s.seqn)
GROUP BY p.status""")
show("""
SELECT COUNT(*) FROM smoking AS s JOIN person AS p USING (seqn)
WHERE p.status = 2 AND p.age >= 18 AND NOT EXISTS (SELECT 1 FROM lab AS l WHERE l.seqn = s.seqn)""")

native = sorted(con.execute("""
SELECT s.seqn, s.smq020, l.seqn, l.chol
FROM smoking AS s FULL JOIN lab AS l ON l.seqn = s.seqn""").fetchall(), key=repr)
emulated = sorted(con.execute("""
SELECT s.seqn, s.smq020, l.seqn, l.chol
FROM smoking AS s LEFT JOIN lab AS l ON l.seqn = s.seqn
UNION ALL
SELECT s.seqn, s.smq020, l.seqn, l.chol
FROM lab AS l LEFT JOIN smoking AS s ON s.seqn = l.seqn
WHERE s.seqn IS NULL""").fetchall(), key=repr)
print('native FULL JOIN rows:', len(native), ' emulated:', len(emulated), ' identical:', native == emulated)
out['emulated_equal'] = native == emulated
venv = r'C:/Dropbox/omniverse-web/.venv/Scripts/python.exe'
if os.path.exists(venv):
    code = ("import sqlite3; c = sqlite3.connect(':memory:'); print('SQLite', sqlite3.sqlite_version)\n"
            "c.execute('CREATE TABLE a(x)'); c.execute('CREATE TABLE b(x)')\n"
            "try:\n    c.execute('SELECT * FROM a FULL JOIN b ON a.x = b.x')\n    print('FULL JOIN accepted')\n"
            "except sqlite3.Error as e:\n    print(type(e).__name__, e)")
    r = subprocess.run([venv, '-I', '-c', code], capture_output=True, text=True)
    print('older SQLite (project venv):', r.stdout.strip().replace('\n', ' | '), r.stderr.strip()[-200:])
    out['old_sqlite'] = r.stdout.strip()

print('\n=== ON against WHERE in a left join ===')
show("""
SELECT COUNT(*) AS rows_, COUNT(l.seqn) AS matched
FROM person AS p
LEFT JOIN lab AS l ON l.seqn = p.seqn AND l.chol >= 240
WHERE p.age >= 20 AND p.status = 2""")
show("""
SELECT COUNT(*) AS rows_, COUNT(l.seqn) AS matched
FROM person AS p
LEFT JOIN lab AS l ON l.seqn = p.seqn
WHERE p.age >= 20 AND p.status = 2 AND l.chol >= 240""")

print('\n=== Self-join: drugs taken together ===')
show("""
SELECT d1.name AS drug_1, d2.name AS drug_2, COUNT(DISTINCT a.seqn) AS people
FROM prescription AS a
JOIN prescription AS b ON b.seqn = a.seqn AND a.drug_id < b.drug_id
JOIN drug AS d1 ON d1.drug_id = a.drug_id
JOIN drug AS d2 ON d2.drug_id = b.drug_id
GROUP BY a.drug_id, b.drug_id
ORDER BY people DESC, drug_1, drug_2
LIMIT 5""")
show("""
SELECT COUNT(*) FROM prescription AS a
JOIN prescription AS b ON b.seqn = a.seqn AND a.drug_id < b.drug_id""")
show("""
SELECT COUNT(*) FROM prescription AS a
JOIN prescription AS b ON b.seqn = a.seqn""")
show("SELECT MAX(n), SUM(n * n) FROM (SELECT COUNT(*) AS n FROM prescription GROUP BY seqn)")

print('\n=== Anti-joins: examined people with no laboratory row ===')
show("""
SELECT COUNT(*) FROM exam AS e
LEFT JOIN lab AS l ON l.seqn = e.seqn
WHERE l.seqn IS NULL""")
show("""
SELECT COUNT(*) FROM exam AS e
WHERE NOT EXISTS (SELECT 1 FROM lab AS l WHERE l.seqn = e.seqn)""")
show("""
SELECT COUNT(*) FROM exam
WHERE seqn NOT IN (SELECT seqn FROM lab)""")
show("""
SELECT MIN(p.age), MAX(p.age) FROM exam AS e JOIN person AS p USING (seqn)
WHERE NOT EXISTS (SELECT 1 FROM lab AS l WHERE l.seqn = e.seqn)""")
show("""
SELECT SUM(p.age >= 6) AS aged_6_plus FROM exam AS e JOIN person AS p USING (seqn)
WHERE NOT EXISTS (SELECT 1 FROM lab AS l WHERE l.seqn = e.seqn)""")

print('\n=== Band join: BMI classes ===')
con.executescript("""
CREATE TABLE bmi_class (label TEXT PRIMARY KEY, lower REAL, upper REAL);
INSERT INTO bmi_class VALUES
  ('underweight', 0, 18.5), ('healthy weight', 18.5, 25), ('overweight', 25, 30),
  ('obesity class 1', 30, 35), ('obesity class 2', 35, 40), ('obesity class 3', 40, 1000);
""")
show("""
SELECT c.label, COUNT(*) AS adults
FROM exam AS e
JOIN person AS p USING (seqn)
JOIN bmi_class AS c ON e.bmi >= c.lower AND e.bmi < c.upper
WHERE p.age >= 20
GROUP BY c.label
ORDER BY MIN(c.lower)""")
show("SELECT COUNT(*) FROM exam JOIN person USING (seqn) WHERE age >= 20 AND bmi IS NOT NULL")
show("""
SELECT COUNT(*) FROM exam AS e JOIN person AS p USING (seqn)
JOIN bmi_class AS c ON e.bmi BETWEEN c.lower AND c.upper
WHERE p.age >= 20""")

print('\n=== A join that multiplies rows ===')
con.executescript("""
CREATE VIEW person_bp AS
SELECT seqn, AVG(sbp) AS sbp, COUNT(sbp) AS sbp_readings
FROM bp_reading WHERE reading <= 3 GROUP BY seqn;
""")
show("""
SELECT COUNT(*) AS rows_, COUNT(DISTINCT r.seqn) AS people, ROUND(AVG(r.sbp), 2) AS mean_sbp
FROM bp_reading AS r
JOIN prescription AS p ON p.seqn = r.seqn
JOIN rx_reason AS x ON x.rx_id = p.rx_id
WHERE x.icd10 = 'I10' AND r.reading <= 3""")
show("""
SELECT COUNT(*) AS people, ROUND(AVG(b.sbp), 2) AS mean_sbp
FROM person_bp AS b
WHERE EXISTS (SELECT 1 FROM prescription AS p JOIN rx_reason AS x ON x.rx_id = p.rx_id
              WHERE p.seqn = b.seqn AND x.icd10 = 'I10')""")
show("""
SELECT n_drugs, COUNT(*) AS people, ROUND(AVG(sbp), 2) AS mean_sbp FROM (
  SELECT b.seqn, b.sbp, COUNT(*) AS n_drugs
  FROM person_bp AS b
  JOIN prescription AS p ON p.seqn = b.seqn
  JOIN rx_reason AS x ON x.rx_id = p.rx_id
  WHERE x.icd10 = 'I10'
  GROUP BY b.seqn)
GROUP BY n_drugs
ORDER BY n_drugs""")
show("""
SELECT COUNT(*) AS rows_, COUNT(DISTINCT b.seqn) AS people, ROUND(AVG(b.sbp), 2) AS mean_sbp
FROM person_bp AS b
JOIN prescription AS p ON p.seqn = b.seqn
JOIN rx_reason AS x ON x.rx_id = p.rx_id
WHERE x.icd10 = 'I10'""")

print('\n== Review pass (Nov 2026)')
print('  SQLite', sqlite3.sqlite_version)
from fractions import Fraction  # noqa: E402
one = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731
# Worked problem 1: the cardinality formula on the opening join and on the self-join
r_p = dict(con.execute('SELECT seqn, COUNT(*) FROM bp_reading WHERE reading <= 3 GROUP BY seqn'))
s_p = {k: (n, Fraction(t)) for k, n, t in con.execute(
    'SELECT seqn, COUNT(sbp), SUM(sbp) FROM bp_reading WHERE reading <= 3 GROUP BY seqn')}
h_p = dict(con.execute("""SELECT p.seqn, COUNT(*) FROM prescription AS p JOIN rx_reason AS x ON x.rx_id = p.rx_id
                          WHERE x.icd10 = 'I10' GROUP BY p.seqn"""))
formula = sum(r_p.get(k, 0) * n for k, n in h_p.items())
joined = one("""SELECT COUNT(*) FROM bp_reading AS r JOIN prescription AS p ON p.seqn = r.seqn
                JOIN rx_reason AS x ON x.rx_id = p.rx_id WHERE x.icd10 = 'I10' AND r.reading <= 3""")
num = sum((n * s_p[k][1] for k, n in h_p.items() if k in s_p), Fraction(0))
den = sum(n * s_p[k][0] for k, n in h_p.items() if k in s_p)
avg_join = one("""SELECT AVG(r.sbp) FROM bp_reading AS r JOIN prescription AS p ON p.seqn = r.seqn
                  JOIN rx_reason AS x ON x.rx_id = p.rx_id WHERE x.icd10 = 'I10' AND r.reading <= 3""")
c_p = [n for (n,) in con.execute('SELECT COUNT(*) FROM prescription GROUP BY seqn')]
self_rows = one('SELECT COUNT(*) FROM prescription AS a JOIN prescription AS b ON b.seqn = a.seqn')
sq = 0
for n in c_p:
    sq += n * n
print(f'  WP1: opening join rows {joined}, sum of r_p * h_p {formula}; people with I10 medicines {len(h_p)}, '
      f'of them with readings {sum(1 for k in h_p if k in r_p)}; mean over rows {avg_join:.4f} = '
      f'{float(num / den):.4f} (weights h_p on each reading); self-join {self_rows} = sum c_p^2 {sq}')
assert joined == formula == 6490 and self_rows == sq == 88600 and abs(avg_join - float(num / den)) < 1e-9
assert round(float(num / den), 2) == 137.69

# Worked problem 2: the FULL JOIN emulation, and the same with the NULL test on a nullable column
full = con.execute('SELECT s.seqn, s.smq020, l.seqn, l.chol FROM smoking AS s FULL JOIN lab AS l ON l.seqn = s.seqn').fetchall()
emul = lambda test: con.execute(f"""
SELECT s.seqn, s.smq020, l.seqn, l.chol FROM smoking AS s LEFT JOIN lab AS l ON l.seqn = s.seqn
UNION ALL
SELECT s.seqn, s.smq020, l.seqn, l.chol FROM lab AS l LEFT JOIN smoking AS s ON s.seqn = l.seqn
WHERE {test} IS NULL""").fetchall()
good, bad = emul('s.seqn'), emul('s.smq020')
null_020_in_lab = one('SELECT COUNT(*) FROM smoking AS s JOIN lab AS l USING (seqn) WHERE s.smq020 IS NULL')
print(f'  WP2: FULL JOIN {len(full)}; emulation on s.seqn {len(good)} (same multiset {sorted(map(repr, good)) == sorted(map(repr, full))}); '
      f'on s.smq020 {len(bad)}, extra {len(bad) - len(full)} = matched people with smq020 NULL {null_020_in_lab}')
assert len(full) == len(good) == 7758 and sorted(map(repr, good)) == sorted(map(repr, full))
assert len(bad) - len(full) == null_020_in_lab and null_020_in_lab > 0

# Worked problem 3: a null-rejecting WHERE turns a left join into an inner join
base = 'FROM person AS p {j} lab AS l ON l.seqn = p.seqn WHERE p.age >= 20 AND p.status = 2'
left_where = one('SELECT COUNT(*) ' + base.format(j='LEFT JOIN') + ' AND l.chol >= 240')
inner_where = one('SELECT COUNT(*) ' + base.format(j='JOIN') + ' AND l.chol >= 240')
keep_unmatched = one('SELECT COUNT(*) ' + base.format(j='LEFT JOIN') + ' AND (l.chol >= 240 OR l.seqn IS NULL)')
unmatched = one('SELECT COUNT(*) ' + base.format(j='LEFT JOIN') + ' AND l.seqn IS NULL')
on_form = one("""SELECT COUNT(*) FROM person AS p LEFT JOIN lab AS l ON l.seqn = p.seqn AND l.chol >= 240
                 WHERE p.age >= 20 AND p.status = 2""")
lab_no_chol = one('SELECT COUNT(*) ' + base.format(j='JOIN') + ' AND l.chol IS NULL')
print(f'  WP3: LEFT + WHERE {left_where} = INNER + WHERE {inner_where}; WHERE with OR IS NULL {keep_unmatched} '
      f'(= 518 + {unmatched} without a lab row); ON form {on_form}; adults with a lab row but no cholesterol {lab_no_chol}')
assert left_where == inner_where == 518 and keep_unmatched == 518 + unmatched and on_form == 5265
low = one('SELECT COUNT(*) ' + base.format(j='JOIN') + ' AND l.chol < 240')
assert (unmatched, low, lab_no_chol) == (0, 4419, 328) and on_form == 518 + low + lab_no_chol
assert on_form - keep_unmatched == one('SELECT COUNT(*) ' + base.format(j='JOIN') + ' AND NOT (l.chol >= 240 AND l.chol IS NOT NULL)')

print('\n== Style-guide revision (Dec 2026): values on the page not asserted above')
q = lambda sql: con.execute(sql).fetchall()  # noqa: E731
# Inner joins: NULL keys match nothing; USING
n_rx, n_null, n_joined = one('SELECT COUNT(*) FROM prescription'), \
    one('SELECT COUNT(*) FROM prescription WHERE drug_id IS NULL'), \
    one('SELECT COUNT(*) FROM prescription JOIN drug USING (drug_id)')
n_using = one('SELECT COUNT(*) FROM person JOIN exam USING (seqn)')
print(f'  prescriptions {n_rx}, NULL drug_id {n_null}, prescription JOIN drug {n_joined}; person JOIN exam USING {n_using}')
assert (n_rx, n_null, n_joined, n_using) == (14434, 134, 14300, 8704)
# Self-join: the drug_id < condition, and what it drops besides the reversed duplicates
lt = one('SELECT COUNT(*) FROM prescription AS a JOIN prescription AS b ON b.seqn = a.seqn AND a.drug_id < b.drug_id')
unordered = (self_rows - n_rx) // 2
null_pairs = one("""SELECT COUNT(*) FROM prescription AS a JOIN prescription AS b
                    ON b.seqn = a.seqn AND a.rx_id < b.rx_id WHERE a.drug_id IS NULL OR b.drug_id IS NULL""")
same_pairs = one("""SELECT COUNT(*) FROM prescription AS a JOIN prescription AS b
                    ON b.seqn = a.seqn AND a.rx_id < b.rx_id WHERE a.drug_id = b.drug_id""")
print(f'  self-join with a.drug_id < b.drug_id {lt}; unordered pairs of distinct rows {unordered}, '
      f'of them with a NULL drug_id {null_pairs}, of one drug {same_pairs}')
assert lt == 36875 and unordered == 37083 and (null_pairs, same_pairs) == (148, 60) and lt == unordered - null_pairs - same_pairs
# Self-join: the commonest reason code of each of the five drugs
top_reason = {}
for d in ['METFORMIN', 'ATORVASTATIN', 'LISINOPRIL', 'METOPROLOL', 'AMLODIPINE']:
    top_reason[d] = q(f"""SELECT x.icd10, COUNT(*) AS n FROM prescription AS p JOIN drug AS d USING (drug_id)
                          JOIN rx_reason AS x USING (rx_id) WHERE d.name = '{d}'
                          GROUP BY x.icd10 ORDER BY n DESC, x.icd10 LIMIT 2""")
    print(f'  {d}: commonest reason codes {top_reason[d]}')
assert [v[0][0] for v in top_reason.values()] == ['E11', 'E78.0', 'I10', 'I10', 'I10']
assert all(v[0][1] > v[1][1] for v in top_reason.values())
assert q("SELECT icd10, description FROM condition WHERE icd10 IN ('E11', 'E78.0', 'I10') ORDER BY icd10") == [
    ('E11', 'Type 2 diabetes mellitus'), ('E78.0', 'Pure hypercholesterolemia'), ('I10', 'Essential (primary) hypertension')]
# Band join: adults exactly on a class boundary
edge = q("""SELECT e.bmi, COUNT(*) FROM exam AS e JOIN person AS p USING (seqn)
            WHERE p.age >= 20 AND e.bmi IN (18.5, 25, 30, 35, 40) GROUP BY e.bmi ORDER BY e.bmi""")
print('  adults with BMI on a boundary:', edge)
assert edge == [(18.5, 4), (25.0, 30), (30.0, 30), (35.0, 16), (40.0, 6)] and sum(n for _, n in edge) == 86
assert one("""SELECT COUNT(*) FROM exam AS e JOIN person AS p USING (seqn) JOIN bmi_class AS c
              ON e.bmi BETWEEN c.lower AND c.upper WHERE p.age >= 20""") == 5175 + 86
# Anti-joins and the smoking/lab parts: ages
assert q('SELECT MIN(p.age), MAX(p.age) FROM lab JOIN person AS p USING (seqn)') == [(6, 80)]
assert q('SELECT MIN(p.age), MAX(p.age) FROM smoking JOIN person AS p USING (seqn)') == [(12, 80)]
assert one('SELECT COUNT(*) FROM person WHERE status = 1') == 550
# Problem 2: who the 868 are
ages_868 = q("""SELECT MIN(p.age), MAX(p.age), COUNT(*) FROM smoking AS s JOIN lab AS l USING (seqn)
                JOIN person AS p USING (seqn) WHERE s.smq020 IS NULL""")
under18 = q('SELECT COUNT(*), SUM(s.smq020 IS NULL) FROM smoking AS s JOIN person AS p USING (seqn) WHERE p.age < 18')
adult_null = one('SELECT COUNT(*) FROM smoking AS s JOIN person AS p USING (seqn) WHERE p.age >= 18 AND s.smq020 IS NULL')
print(f'  WP2: matched with smq020 NULL (min age, max age, n) {ages_868}; under 18 in smoking (n, NULL) {under18}; '
      f'18 and over with NULL {adult_null}')
assert ages_868 == [(12, 17, 868)] and under18 == [(868, 868)] and adult_null == 0
# The multiplied join: EXISTS form, per-person view joined, and AVG(DISTINCT)
ex_n, ex_mean = q("""SELECT COUNT(*), AVG(b.sbp) FROM person_bp AS b
                     WHERE EXISTS (SELECT 1 FROM prescription AS p JOIN rx_reason AS x ON x.rx_id = p.rx_id
                                   WHERE p.seqn = b.seqn AND x.icd10 = 'I10')""")[0]
pv_rows, pv_mean = q("""SELECT COUNT(*), AVG(b.sbp) FROM person_bp AS b JOIN prescription AS p ON p.seqn = b.seqn
                        JOIN rx_reason AS x ON x.rx_id = p.rx_id WHERE x.icd10 = 'I10'""")[0]
avg_d, n_d = q("""SELECT AVG(DISTINCT r.sbp), COUNT(DISTINCT r.sbp) FROM bp_reading AS r
                  JOIN prescription AS p ON p.seqn = r.seqn JOIN rx_reason AS x ON x.rx_id = p.rx_id
                  WHERE x.icd10 = 'I10' AND r.reading <= 3""")[0]
print(f'  EXISTS: {ex_n} people, mean {ex_mean:.4f}; person_bp joined: {pv_rows} rows, mean {pv_mean:.4f}; '
      f'AVG(DISTINCT sbp) {avg_d:.4f} over {n_d} values')
assert ex_n == 1497 and round(ex_mean, 2) == 136.47 and pv_rows == 2261 and round(pv_mean, 2) == 138.07
assert round(avg_d, 2) == 153.06 and n_d == 70
by_n = q("""SELECT n_drugs, COUNT(*), AVG(sbp) FROM (SELECT b.seqn, b.sbp, COUNT(*) AS n_drugs FROM person_bp AS b
            JOIN prescription AS p ON p.seqn = b.seqn JOIN rx_reason AS x ON x.rx_id = p.rx_id
            WHERE x.icd10 = 'I10' GROUP BY b.seqn) GROUP BY n_drugs ORDER BY n_drugs""")
assert [(k, n, round(m, 2)) for k, n, m in by_n[:4]] == [(1, 938, 134.84), (2, 400, 137.63), (3, 124, 140.19), (4, 27, 148.04)]
assert sum(n for k, n, _ in by_n if k >= 5) == 8 and max(k for k, _, _ in by_n) == 7
# In Python: the outer merge's indicator counts are the join's parts
assert (parts['inner'], parts['smoking_only'], parts['lab_only']) == (6401, 323, 1034)
# Query plans (SQLite 3.49.1 only; another version may plan differently)
plan = lambda sql: [r[3] for r in con.execute('EXPLAIN QUERY PLAN ' + sql)]  # noqa: E731
plans = {
    'opening': plan("""SELECT COUNT(*) AS rows_, COUNT(DISTINCT r.seqn) AS people, AVG(r.sbp) AS mean_sbp
FROM bp_reading AS r
JOIN prescription AS p ON p.seqn = r.seqn
JOIN rx_reason AS x ON x.rx_id = p.rx_id
WHERE x.icd10 = 'I10' AND r.reading <= 3"""),
    'on_form': plan("""SELECT COUNT(*) AS rows_, COUNT(l.seqn) AS matched FROM person AS p
LEFT JOIN lab AS l ON l.seqn = p.seqn AND l.chol >= 240 WHERE p.age >= 20 AND p.status = 2"""),
    'where_form': plan("""SELECT COUNT(*) AS rows_, COUNT(l.seqn) AS matched FROM person AS p
LEFT JOIN lab AS l ON l.seqn = p.seqn WHERE p.age >= 20 AND p.status = 2 AND l.chol >= 240"""),
    'self_join': plan('SELECT COUNT(*) FROM prescription AS a JOIN prescription AS b ON b.seqn = a.seqn AND a.drug_id < b.drug_id'),
}
for k, v in plans.items():
    print(f'  plan ({k}, SQLite {sqlite3.sqlite_version}):', ' | '.join(v))
assert not q("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'prescription'")
if sqlite3.sqlite_version == '3.49.1':
    assert plans['opening'] == ['USE TEMP B-TREE FOR count(DISTINCT)', 'SCAN x', 'SEARCH p USING INTEGER PRIMARY KEY (rowid=?)',
                                'SEARCH r USING INDEX sqlite_autoindex_bp_reading_1 (seqn=? AND reading<?)']
    assert plans['on_form'] == ['SCAN p', 'SEARCH l USING INTEGER PRIMARY KEY (rowid=?) LEFT-JOIN']
    assert plans['where_form'] == ['SCAN p', 'SEARCH l USING INTEGER PRIMARY KEY (rowid=?)']
    assert plans['self_join'] == ['SCAN a', 'BLOOM FILTER ON b (seqn=?)', 'SEARCH b USING AUTOMATIC COVERING INDEX (seqn=?)']

# Values the sections above print without asserting
assert one('SELECT COUNT(*) FROM person CROSS JOIN race') == one('SELECT COUNT(*) FROM person, race') \
    == one('SELECT COUNT(*) FROM person NATURAL JOIN race') == 9254 * 6 == 55524
assert one('SELECT COUNT(*) FROM exam NATURAL JOIN lab') == 7435
assert one('SELECT COUNT(*) FROM person AS p, race AS r WHERE p.race = r.code') == one('SELECT COUNT(*) FROM person') == 9254
assert q("""SELECT r.label, COUNT(*) AS people FROM person AS p JOIN race AS r ON p.race = r.code
            GROUP BY r.label ORDER BY people DESC""") == [
    ('Non-Hispanic White', 3150), ('Non-Hispanic Black', 2115), ('Mexican American', 1367),
    ('Non-Hispanic Asian', 1168), ('Other Hispanic', 820), ('Other or multiracial', 634)]
assert q("""SELECT COUNT(*), COUNT(e.seqn), SUM(e.seqn IS NULL) FROM person AS p
            LEFT JOIN exam AS e ON e.seqn = p.seqn""") == [(9254, 8704, 550)]
assert (parts['smoking'], parts['lab'], parts['left'], parts['right'], parts['full']) == (6724, 7435, 6724, 7435, 7758)
anti = [one("SELECT COUNT(*) FROM exam AS e LEFT JOIN lab AS l ON l.seqn = e.seqn WHERE l.seqn IS NULL"),
        one("SELECT COUNT(*) FROM exam AS e WHERE NOT EXISTS (SELECT 1 FROM lab AS l WHERE l.seqn = e.seqn)"),
        one("SELECT COUNT(*) FROM exam WHERE seqn NOT IN (SELECT seqn FROM lab)")]
assert anti == [1269] * 3
assert q("""SELECT MIN(p.age), MAX(p.age) FROM exam AS e JOIN person AS p USING (seqn)
            WHERE NOT EXISTS (SELECT 1 FROM lab AS l WHERE l.seqn = e.seqn)""") == [(0, 5)]
classes = q("""SELECT c.label, COUNT(*) FROM exam AS e JOIN person AS p USING (seqn)
               JOIN bmi_class AS c ON e.bmi >= c.lower AND e.bmi < c.upper
               WHERE p.age >= 20 GROUP BY c.label ORDER BY MIN(c.lower)""")
assert [n for _, n in classes] == [82, 1255, 1667, 1132, 569, 470] and sum(n for _, n in classes) == 5175
assert one('SELECT COUNT(*) FROM exam JOIN person USING (seqn) WHERE age >= 20 AND bmi IS NOT NULL') == 5175
pairs = q("""SELECT d1.name, d2.name, COUNT(DISTINCT a.seqn) AS people FROM prescription AS a
             JOIN prescription AS b ON b.seqn = a.seqn AND a.drug_id < b.drug_id
             JOIN drug AS d1 ON d1.drug_id = a.drug_id JOIN drug AS d2 ON d2.drug_id = b.drug_id
             GROUP BY a.drug_id, b.drug_id ORDER BY people DESC, d1.name, d2.name LIMIT 5""")
assert pairs == [('METFORMIN', 'ATORVASTATIN', 185), ('LISINOPRIL', 'METFORMIN', 179), ('LISINOPRIL', 'ATORVASTATIN', 154),
                 ('METOPROLOL', 'ATORVASTATIN', 124), ('AMLODIPINE', 'ATORVASTATIN', 120)]
assert max(c_p) == 22 and max(c_p) ** 2 == 484 and c_p.count(22) == 1
assert len(h_p) == 1643 and len(h_p) - sum(1 for k in h_p if k in r_p) == 146
print('  asserted: the counts printed in the sections above (cross, natural and inner joins, race table, left join, '
      'join types, anti-joins, BMI classes, drug pairs, 22 prescriptions, 1,643 and 146)')

ds.save('sql-joins', ds.jsonable(out))
