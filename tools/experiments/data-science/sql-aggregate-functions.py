"""Numbers for /library/sql-aggregate-functions.

Data: NHANES 2017-2018 public files (pinned by SHA-256), loaded into SQLite by sqldata.build().
Scalar functions; COUNT, SUM, TOTAL, AVG, MIN, MAX and how each treats NULL; integer division in
a proportion; GROUP BY (reproducing the grouped means of /library/grouping-and-pivot-tables) and
HAVING; SQLite's bare columns; a standard deviation and a median without built-in functions;
window functions for ranks, running totals, shares and differences from a group mean, with the
default RANGE frame. Deterministic.

Run: python tools/experiments/data-science/sql-aggregate-functions.py
"""
import os
import sqlite3
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sqldata as S  # noqa: E402

con = S.build()
show = lambda q, limit=None: S.show(con, q, limit=limit)  # noqa: E731
print('SQLite', sqlite3.sqlite_version)

print('\n=== Scalar functions ===')
show("SELECT ROUND(16.25, 1), ROUND(-2.5), ABS(-5), LENGTH('ATORVASTATIN'), LOWER('ATORVASTATIN'), SUBSTR('E78.0', 1, 3)")
print('Python round(16.25, 1), round(-2.5), round(2.5):', round(16.25, 1), round(-2.5), round(2.5))
show("SELECT ROUND(2.5), ROUND(0.125, 2)")
show("SELECT log(100), ln(100), log10(100), log(2, 8), sqrt(-1)")
show("SELECT julianday('2018-12-31') - julianday('2017-01-01'), date('2017-01-01', '+729 days'), strftime('%Y', '2018-06-30')")
show("""
SELECT SUBSTR(icd10, 1, 1) AS chapter_letter, COUNT(*) AS reasons
FROM rx_reason
GROUP BY chapter_letter
ORDER BY reasons DESC
LIMIT 4""")
show("SELECT name, LENGTH(name) AS characters FROM drug ORDER BY characters DESC, name LIMIT 1")

print('\n=== COUNT and NULL ===')
show("""
SELECT COUNT(*) AS rows_, COUNT(chol) AS chol_values, COUNT(hba1c) AS hba1c_values,
       COUNT(DISTINCT chol) AS distinct_chol
FROM lab""")
show("""
SELECT AVG(chol) AS avg_chol,
       SUM(chol) * 1.0 / COUNT(chol) AS sum_over_count_chol,
       SUM(chol) * 1.0 / COUNT(*) AS sum_over_count_rows,
       AVG(COALESCE(chol, 0)) AS avg_with_zeros
FROM lab""")
show("SELECT MIN(chol), MAX(chol), MIN(hdl), MAX(hdl) FROM lab")

print('\n=== Zeros that mean missing ===')
show("""
SELECT COUNT(dbp) AS readings, SUM(dbp = 0) AS zeros,
       AVG(dbp) AS mean_with_zeros, AVG(NULLIF(dbp, 0)) AS mean_zeros_as_null
FROM bp_reading""")

print('\n=== A proportion and integer division ===')
show("""
SELECT SUM(CASE WHEN smq040 IN (1, 2) THEN 1 ELSE 0 END) AS current,
       COUNT(*) AS adults,
       SUM(CASE WHEN smq040 IN (1, 2) THEN 1 ELSE 0 END) / COUNT(*) AS integer_ratio,
       SUM(CASE WHEN smq040 IN (1, 2) THEN 1 ELSE 0 END) * 1.0 / COUNT(*) AS proportion,
       AVG(CASE WHEN smq040 IN (1, 2) THEN 1.0 ELSE 0.0 END) AS proportion_avg
FROM smoking
WHERE smq020 IN (1, 2)""")

print('\n=== Empty input ===')
show("SELECT COUNT(*), COUNT(chol), SUM(chol), TOTAL(chol), AVG(chol), MAX(chol) FROM lab WHERE chol > 1000")

print('\n=== GROUP BY: reproduce the grouped means of grouping-and-pivot-tables ===')
con.executescript("""
CREATE VIEW person_bp AS
SELECT seqn,
       AVG(sbp) AS sbp,
       AVG(NULLIF(dbp, 0)) AS dbp,
       COUNT(sbp) AS sbp_readings
FROM bp_reading
WHERE reading <= 3
GROUP BY seqn;
""")
show("""
SELECT COUNT(*) AS adults, ROUND(AVG(b.sbp), 2) AS mean_sbp
FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL""")
show("""
SELECT p.sex, COUNT(*) AS adults, ROUND(AVG(b.sbp), 2) AS mean_sbp
FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL
GROUP BY p.sex""")
show("""
SELECT p.sex,
       CASE WHEN p.age < 40 THEN '18-39' WHEN p.age < 60 THEN '40-59' ELSE '60+' END AS age_group,
       COUNT(*) AS adults, ROUND(AVG(b.sbp), 2) AS mean_sbp
FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL
GROUP BY p.sex, age_group
ORDER BY p.sex, age_group""")
show("""
SELECT COUNT(*) AS readings, ROUND(AVG(r.sbp), 2) AS mean_over_readings
FROM bp_reading AS r JOIN person AS p USING (seqn)
WHERE p.age >= 18 AND r.reading <= 3 AND r.sbp IS NOT NULL""")
show("""
SELECT b.sbp_readings, COUNT(*) AS adults, ROUND(AVG(b.sbp), 2) AS mean_sbp
FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL
GROUP BY b.sbp_readings""")
show("SELECT reading, COUNT(*) FROM bp_reading GROUP BY reading")

print('\n=== A NULL group ===')
show("""
SELECT education, COUNT(*) AS people
FROM person
GROUP BY education
ORDER BY education""")

print('\n=== HAVING ===')
show("""
SELECT d.name, COUNT(DISTINCT p.seqn) AS people
FROM prescription AS p JOIN drug AS d USING (drug_id)
GROUP BY d.name
HAVING COUNT(DISTINCT p.seqn) >= 300
ORDER BY people DESC""")
show("""
SELECT COUNT(*) FROM (
  SELECT drug_id FROM prescription WHERE drug_id IS NOT NULL
  GROUP BY drug_id HAVING COUNT(DISTINCT seqn) = 1)""")
show("""
SELECT COUNT(*) AS drugs_in_use FROM (SELECT DISTINCT drug_id FROM prescription WHERE drug_id IS NOT NULL)""")
show("""
SELECT p.sex, COUNT(*) AS adults_with_high_chol
FROM person AS p JOIN lab AS l USING (seqn)
WHERE p.age >= 20 AND l.chol >= 240
GROUP BY p.sex
HAVING COUNT(*) > 250""")
show("""
SELECT p.sex, COUNT(*) AS adults_with_high_chol
FROM person AS p JOIN lab AS l USING (seqn)
WHERE p.age >= 20 AND l.chol >= 240
GROUP BY p.sex""")
show("SELECT COUNT(*) FROM lab WHERE chol > 1000 HAVING COUNT(*) > 0")
show("SELECT COUNT(*) FROM lab WHERE chol > 1000")

print('\n=== Bare columns (SQLite only) ===')
show("SELECT race, age, COUNT(*) AS people FROM person GROUP BY race ORDER BY race")
show("SELECT race, MAX(age) AS oldest, seqn FROM person GROUP BY race ORDER BY race")
show("SELECT seqn, MAX(bmi) FROM exam")

print('\n=== Standard deviation and median without built-ins ===')
show("""
SELECT COUNT(chol) AS n, AVG(chol) AS mean,
       sqrt((SUM(chol * chol) - SUM(chol) * SUM(chol) / COUNT(chol)) / (COUNT(chol) - 1)) AS sd_one_pass
FROM lab""")
vals = [r[0] for r in con.execute('SELECT chol FROM lab WHERE chol IS NOT NULL')]
print('Python statistics: mean %.6f  sd %.6f  median %s' % (statistics.fmean(vals), statistics.stdev(vals),
                                                             statistics.median(vals)))
show("""
SELECT sqrt(SUM((chol - m) * (chol - m)) / (COUNT(chol) - 1)) AS sd_two_pass
FROM lab, (SELECT AVG(chol) AS m FROM lab)""")
show("""
SELECT AVG(chol) AS median FROM (
  SELECT chol FROM lab WHERE chol IS NOT NULL ORDER BY chol
  LIMIT 2 - (SELECT COUNT(chol) FROM lab) % 2
  OFFSET ((SELECT COUNT(chol) FROM lab) - 1) / 2)""")
try:
    con.execute('SELECT median(chol) FROM lab').fetchall()
    print('median() available')
except sqlite3.Error as e:
    print('median():', type(e).__name__, e)
try:
    con.execute('SELECT stddev(chol) FROM lab').fetchall()
except sqlite3.Error as e:
    print('stddev():', type(e).__name__, e)

print('\n=== Window functions: ranks ===')
show("""
SELECT d.name, COUNT(DISTINCT p.seqn) AS people,
       ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT p.seqn) DESC) AS row_number,
       RANK()       OVER (ORDER BY COUNT(DISTINCT p.seqn) DESC) AS rank,
       DENSE_RANK() OVER (ORDER BY COUNT(DISTINCT p.seqn) DESC) AS dense_rank
FROM prescription AS p JOIN drug AS d USING (drug_id)
GROUP BY d.name
ORDER BY people DESC, d.name
LIMIT 26""")

print('\n=== Window functions: running totals and shares ===')
show("""
SELECT name, prescriptions,
       SUM(prescriptions) OVER (ORDER BY prescriptions DESC, name
                                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running,
       ROUND(100.0 * SUM(prescriptions) OVER (ORDER BY prescriptions DESC, name
                                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
             / SUM(prescriptions) OVER (), 1) AS running_pct
FROM (SELECT d.name, COUNT(*) AS prescriptions
      FROM prescription AS p JOIN drug AS d USING (drug_id)
      GROUP BY d.name)
ORDER BY prescriptions DESC, name
LIMIT 10""")
cum = con.execute("""
SELECT COUNT(*) FROM (
  SELECT SUM(n) OVER (ORDER BY n DESC, name ROWS UNBOUNDED PRECEDING) * 1.0 / SUM(n) OVER () AS share
  FROM (SELECT d.name, COUNT(*) AS n FROM prescription AS p JOIN drug AS d USING (drug_id) GROUP BY d.name))
WHERE share < 0.5""").fetchone()[0]
print('drugs needed to reach half of identified prescriptions:', cum + 1)
show("SELECT COUNT(*) AS identified FROM prescription WHERE drug_id IS NOT NULL")
show("SELECT COUNT(DISTINCT name) AS distinct_names FROM drug")

print('\n=== The default frame: RANGE and peers ===')
show("""
SELECT seqn, age,
       COUNT(*) OVER (ORDER BY age) AS range_running,
       COUNT(*) OVER (ORDER BY age ROWS UNBOUNDED PRECEDING) AS rows_running
FROM person
WHERE age >= 18
ORDER BY age, seqn
LIMIT 4""")
show("SELECT COUNT(*) FROM person WHERE age = 18")

print('\n=== PARTITION BY: the most common drug in each age group ===')
show("""
SELECT age_group, name, people FROM (
  SELECT CASE WHEN pe.age < 18 THEN '0-17' WHEN pe.age < 40 THEN '18-39'
              WHEN pe.age < 60 THEN '40-59' ELSE '60+' END AS age_group,
         d.name, COUNT(DISTINCT p.seqn) AS people,
         ROW_NUMBER() OVER (PARTITION BY CASE WHEN pe.age < 18 THEN '0-17' WHEN pe.age < 40 THEN '18-39'
                                             WHEN pe.age < 60 THEN '40-59' ELSE '60+' END
                            ORDER BY COUNT(DISTINCT p.seqn) DESC, d.name) AS rn
  FROM prescription AS p JOIN drug AS d USING (drug_id) JOIN person AS pe USING (seqn)
  GROUP BY age_group, d.name)
WHERE rn <= 2
ORDER BY age_group, rn""")

print('\n=== Difference from the group mean, without collapsing rows ===')
show("""
SELECT p.seqn, p.sex, p.age, ROUND(b.sbp, 2) AS sbp,
       ROUND(AVG(b.sbp) OVER (PARTITION BY p.sex, p.age / 10), 2) AS group_mean,
       ROUND(b.sbp - AVG(b.sbp) OVER (PARTITION BY p.sex, p.age / 10), 2) AS difference
FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL
ORDER BY p.seqn
LIMIT 3""")
show("""
SELECT COUNT(*) AS adults, SUM(diff >= 20) AS at_least_20_above FROM (
  SELECT b.sbp - AVG(b.sbp) OVER (PARTITION BY p.sex, p.age / 10) AS diff
  FROM person AS p JOIN person_bp AS b USING (seqn)
  WHERE p.age >= 18 AND b.sbp IS NOT NULL)""")

print('\n=== Row counts at each logical step of one query (for the figure) ===')
QUERY = """
SELECT d.name, COUNT(DISTINCT p.seqn) AS people
FROM prescription AS p
JOIN drug AS d USING (drug_id)
JOIN person AS pe USING (seqn)
WHERE pe.age >= 60
GROUP BY d.name
HAVING COUNT(DISTINCT p.seqn) >= 100
ORDER BY people DESC
LIMIT 5"""
show(QUERY)
base = 'FROM prescription AS p JOIN drug AS d USING (drug_id) JOIN person AS pe USING (seqn)'
steps = {
    'from': con.execute(f'SELECT COUNT(*) {base}').fetchone()[0],
    'where': con.execute(f'SELECT COUNT(*) {base} WHERE pe.age >= 60').fetchone()[0],
    'group': con.execute(f'SELECT COUNT(*) FROM (SELECT 1 {base} WHERE pe.age >= 60 GROUP BY d.name)').fetchone()[0],
    'having': con.execute(f'SELECT COUNT(*) FROM (SELECT 1 {base} WHERE pe.age >= 60 GROUP BY d.name '
                          'HAVING COUNT(DISTINCT p.seqn) >= 100)').fetchone()[0],
    'limit': len(con.execute(QUERY).fetchall()),
}
print(steps)
print('\n== Review pass (Nov 2026)')
print('  SQLite', sqlite3.sqlite_version)
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402
from fractions import Fraction  # noqa: E402
def rq(x, q='0.01'):
    if isinstance(x, Fraction):
        x = Decimal(x.numerator) / Decimal(x.denominator)
    return str(Decimal(x).quantize(Decimal(q), ROUND_HALF_UP))
one = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731
assert (one('SELECT ROUND(16.25, 1)'), one('SELECT ROUND(-2.5)'), one('SELECT ROUND(2.5)')) == (16.3, -3.0, 3.0)
n4 = one('SELECT COUNT(DISTINCT seqn) FROM bp_reading WHERE reading = 4')
print(f'  people with a fourth reading {n4}')
assert n4 == 556

# Worked problem 1: the reading-weighted mean as a weighted mean of person means (exact arithmetic)
rows = con.execute("""
SELECT r.seqn, r.sbp FROM person AS p JOIN bp_reading AS r USING (seqn)
WHERE p.age >= 18 AND r.reading <= 3 AND r.sbp IS NOT NULL""").fetchall()
byp = {}
for sq, x in rows:
    byp.setdefault(sq, []).append(Fraction(x))
pmean = {sq: sum(xs, Fraction(0)) / len(xs) for sq, xs in byp.items()}
groups = {}
for sq, xs in byp.items():
    g = groups.setdefault(len(xs), [0, Fraction(0)])
    g[0] += 1
    g[1] += pmean[sq]
people = len(byp)
readings = len(rows)
person_mean = sum(pmean.values(), Fraction(0)) / people
reading_mean = sum((Fraction(x) for _, x in rows), Fraction(0)) / readings
weighted = sum((len(byp[sq]) * m for sq, m in pmean.items()), Fraction(0)) / readings
gm = {k: rq(g[1] / g[0]) for k, g in sorted(groups.items())}
print(f'  WP1: people {people}, readings {readings}; group sizes {[(k, g[0]) for k, g in sorted(groups.items())]}; '
      f'group means {gm}; person mean {rq(person_mean)}; reading mean {rq(reading_mean)}')
assert people == 5247 and readings == 15146 and reading_mean == weighted
assert gm == {1: '134.82', 2: '135.55', 3: '125.37'} and (rq(person_mean), rq(reading_mean)) == ('126.36', '126.01')
kbar = Fraction(readings, people)
cov = sum(((len(byp[sq]) - kbar) * (m - person_mean) for sq, m in pmean.items()), Fraction(0)) / people
assert reading_mean - person_mean == cov / kbar
print(f'    difference {rq(reading_mean - person_mean, "0.0001")} = cov(k, person mean) / mean k = '
      f'{rq(cov, "0.0001")} / {rq(kbar, "0.0001")}')
assert (rq(reading_mean - person_mean, '0.0001'), rq(cov, '0.0001'), rq(kbar, '0.0001')) == ('-0.3536', '-1.0208', '2.8866')

# Worked problem 2: the median query for odd and even counts
def median_sql(where):
    return one(f"""SELECT AVG(chol) FROM (SELECT chol FROM lab WHERE chol IS NOT NULL AND {where} ORDER BY chol
      LIMIT 2 - (SELECT COUNT(chol) FROM lab WHERE {where}) % 2
      OFFSET ((SELECT COUNT(chol) FROM lab WHERE {where}) - 1) / 2)""")
cases = {}
for where in ('1', 'seqn % 2 = 0', 'seqn % 7 = 0', 'seqn < 93800'):
    vals = [r[0] for r in con.execute(f'SELECT chol FROM lab WHERE chol IS NOT NULL AND {where}')]
    cases[where] = (len(vals), median_sql(where), statistics.median(vals))
    assert cases[where][1] == cases[where][2]
print(f'  WP2: (n, SQL median, statistics.median) {cases}')
assert cases['1'][:2] == (6738, 176.0) and any(c[0] % 2 for c in cases.values())

# Worked problem 3: the one-pass variance on shifted data
def sds(shift):
    one_pass = one(f"""SELECT (SUM((chol + {shift}) * (chol + {shift})) - SUM(chol + {shift}) * SUM(chol + {shift}) / COUNT(chol))
                       / (COUNT(chol) - 1) FROM lab""")
    two_pass = one(f"""SELECT SUM((chol + {shift} - m) * (chol + {shift} - m)) / (COUNT(chol) - 1)
                       FROM lab, (SELECT AVG(chol + {shift}) AS m FROM lab)""")
    return one_pass, two_pass
vals = [Fraction(r[0]) for r in con.execute('SELECT chol FROM lab WHERE chol IS NOT NULL')]
mu = sum(vals, Fraction(0)) / len(vals)
var_exact = sum(((v - mu) ** 2 for v in vals), Fraction(0)) / (len(vals) - 1)
res = {s: sds(s) for s in (0, 10**6, 10**8, 10**9, 10**10)}
for s, (a, b) in res.items():
    print(f'  WP3: shift {s:>10}: one-pass variance {a!r}, two-pass {b!r}; exact {float(var_exact)!r}')
assert rq((Decimal(var_exact.numerator) / Decimal(var_exact.denominator)).sqrt()) == '40.60'
assert abs(res[0][0] - float(var_exact)) < 1e-6 and abs(res[0][1] - float(var_exact)) < 1e-6
assert all(abs(b - float(var_exact)) < 1e-3 for a, b in res.values())
sd1 = {s: (rq(Decimal(a).sqrt()) if a > 0 else f'not positive ({a!r})') for s, (a, b) in res.items()}
print(f'    one-pass SD by shift {sd1}')
assert [sd1[k] for k in (0, 10**6, 10**8, 10**9)] == ['40.60', '40.60', '40.61', '39.45'] and res[10**10][0] == 0.0
# The same one-pass query on the older SQLite of the project venv, and the two summation rules in Python
import math  # noqa: E402
import subprocess  # noqa: E402
xs = [float(v) for v in vals]
naives = {}
for s_ in (10**8, 10**9, 10**10):
    ys = [x + s_ for x in xs]
    naive_sum, naive_sq = 0.0, 0.0
    for y in ys:
        naive_sum += y
        naive_sq += y * y
    n_ = len(ys)
    naive = (naive_sq - naive_sum * naive_sum / n_) / (n_ - 1)
    naives[s_] = naive
    fs, fsq = math.fsum(ys), math.fsum(y * y for y in ys)
    compensated = (fsq - fs * fs / n_) / (n_ - 1)
    assert compensated == res[s_][0], (s_, compensated, res[s_][0])
    print(f'    shift {s_}: Python naive loop {naive!r}, math.fsum {compensated!r} (= SQLite {sqlite3.sqlite_version})')
# The project venv (Python 3.11.0, SQLite 3.38.4): OLD_SQLITE_PYTHON if set, else .venv at the root of this checkout.
_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
old_venv = os.environ.get('OLD_SQLITE_PYTHON') or os.path.join(_root, '.venv', 'Scripts', 'python.exe')
old_out = None
if os.path.exists(old_venv):
    code = ('import sqlite3, sys; c = sqlite3.connect(sys.argv[1]); print(sqlite3.sqlite_version); '
            '[print(repr(c.execute("SELECT (SUM((chol + %d) * (chol + %d)) - SUM(chol + %d) * SUM(chol + %d) / COUNT(chol))'
            ' / (COUNT(chol) - 1) FROM lab" % (s, s, s, s)).fetchone()[0])) for s in (0, 10**6, 10**8, 10**9, 10**10)]')
    r = subprocess.run([old_venv, '-I', '-c', code, str(S.DEFAULT)], capture_output=True, text=True)
    lines = r.stdout.split()
    if r.returncode == 0 and len(lines) == 6 and lines[0] == '3.38.4':
        old_out = lines
    else:
        print(f'    project venv at {old_venv} did not give SQLite 3.38.4 results; the comparison is skipped')
else:
    print('    project venv not found; the SQLite 3.38.4 comparison is skipped')
if old_out:
    old_version, old_vals = old_out[0], [float(v) for v in old_out[1:]]
    print(f'    one-pass variance on SQLite {old_version} (project venv): {old_vals}')
    assert [rq(v) for v in old_vals] == ['1648.54', '1648.54', '1645.21', '778.22', '-79689.91']
    assert old_vals[4] < 0
    assert old_vals[2:] == [naives[10**8], naives[10**9], naives[10**10]]   # 3.38.4 sums like a plain loop
assert one('SELECT ROUND(2.675, 2)') == 2.67 and round(2.675, 2) == 2.67   # not an exact half in binary
assert one("SELECT string_agg(name, ',') FROM (SELECT name FROM drug ORDER BY name LIMIT 2)") is not None

# == Fix round (Dec 2026): asserts for every page number the script prints or the page states
print('\n== Fix round (Dec 2026)')
nchk = 0
def chk(cond, label):
    global nchk
    assert cond, label
    nchk += 1
rows_ = lambda sql: con.execute(sql).fetchall()  # noqa: E731
# Scalar functions
sc = rows_("SELECT ROUND(0.125, 2), ABS(-5), LENGTH('ATORVASTATIN'), LOWER('ATORVASTATIN'), SUBSTR('E78.0', 1, 3), "
           "log(100), ln(100), sqrt(-1), julianday('2018-12-31') - julianday('2017-01-01'), strftime('%Y', '2018-06-30')")[0]
chk(sc[:5] == (0.13, 5, 12, 'atorvastatin', 'E78') and sc[5] == 2.0 and rq(sc[6], '0.001') == '4.605', 'scalar')
chk(sc[7] is None and sc[8] == 729.0 and sc[9] == '2018', 'scalar 2')
# ICD-10-CM first letters and the codes that dominate them
letters = dict(rows_("SELECT SUBSTR(icd10, 1, 1), COUNT(*) FROM rx_reason GROUP BY 1"))
chk(one('SELECT COUNT(*) FROM rx_reason') == 15565, 'reasons')
chk((letters['I'], letters['E'], letters['F'], letters['R']) == (3273, 3027, 1479, 1475), 'letters')
codes3 = dict(rows_("SELECT SUBSTR(icd10, 1, 3), COUNT(*) FROM rx_reason GROUP BY 1"))
chk(codes3['I10'] == 2492 and 2 * codes3['I10'] > letters['I'], 'I10 most of I')
chk((codes3['E11'], codes3['E78']) == (1158, 1263) and 2 * (codes3['E11'] + codes3['E78']) > letters['E'], 'E11+E78 most of E')
print(f"  reasons 15565; I {letters['I']} (I10 {codes3['I10']}), E {letters['E']} (E11 {codes3['E11']}, E78 {codes3['E78']})")
# COUNT, AVG and the denominator
c = rows_('SELECT COUNT(*), COUNT(chol), COUNT(hba1c), COUNT(DISTINCT chol) FROM lab')[0]
chk(c == (7435, 6738, 6045, 253) and c[0] - c[1] == 697, 'counts')
chk(one('SELECT COUNT(*) FROM lab WHERE chol IS NOT NULL AND chol <> CAST(chol AS INTEGER)') == 0, 'whole numbers')
a = rows_('SELECT AVG(chol), SUM(chol) * 1.0 / COUNT(chol), SUM(chol) * 1.0 / COUNT(*), AVG(COALESCE(chol, 0)) FROM lab')[0]
chk(rq(a[0]) == rq(a[1]) == '179.89' and rq(a[2]) == rq(a[3]) == '163.03' and rq(a[0] - a[2], '1') == '17', 'means')
d = rows_('SELECT COUNT(dbp), SUM(dbp = 0), AVG(dbp), AVG(NULLIF(dbp, 0)) FROM bp_reading')[0]
chk(d[:2] == (19959, 394) and (rq(d[2]), rq(d[3])) == ('68.31', '69.68'), 'dbp zeros')
sm = rows_("""SELECT SUM(CASE WHEN smq040 IN (1, 2) THEN 1 ELSE 0 END), COUNT(*),
       SUM(CASE WHEN smq040 IN (1, 2) THEN 1 ELSE 0 END) / COUNT(*),
       SUM(CASE WHEN smq040 IN (1, 2) THEN 1 ELSE 0 END) * 1.0 / COUNT(*),
       AVG(CASE WHEN smq040 IN (1, 2) THEN 1.0 ELSE 0.0 END) FROM smoking WHERE smq020 IN (1, 2)""")[0]
chk(sm[:3] == (1021, 5856, 0) and rq(sm[3], '0.0001') == rq(sm[4], '0.0001') == '0.1744', 'smoking')
chk(rows_('SELECT COUNT(*), COUNT(chol), SUM(chol), TOTAL(chol), AVG(chol), MAX(chol) FROM lab WHERE chol > 1000')[0]
    == (0, 0, None, 0.0, None, None), 'empty input')
# GROUP BY
g = rows_("""SELECT p.sex, COUNT(*), AVG(b.sbp) FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL GROUP BY p.sex""")
chk([(s, n, rq(m)) for s, n, m in g] == [('female', 2700, '125.37'), ('male', 2547, '127.41')], 'by sex')
chk(rq(one("""SELECT AVG(b.sbp) FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL""")) == '126.36', 'all adults')
g2 = rows_("""SELECT p.sex, CASE WHEN p.age < 40 THEN '18-39' WHEN p.age < 60 THEN '40-59' ELSE '60+' END AS age_group,
COUNT(*), AVG(b.sbp) FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL GROUP BY p.sex, age_group ORDER BY p.sex, age_group""")
chk([(n, rq(m)) for _, _, n, m in g2] == [(921, '110.83'), (836, '126.18'), (943, '138.85'),
                                         (824, '119.31'), (743, '126.49'), (980, '134.93')], 'sex by age')
# A NULL group, and pandas' default
ed = dict(rows_('SELECT education, COUNT(*) FROM person GROUP BY education'))
chk(len(ed) == 8 and ed[None] == 3685 and (ed[7], ed[9]) == (2, 11), 'education groups')
chk(rows_('SELECT MIN(age), MAX(age) FROM person WHERE education IS NULL')[0] == (0, 19)
    and one('SELECT COUNT(*) FROM person WHERE education IS NULL AND age >= 20') == 0, 'NULL education ages')
import pandas as pd  # noqa: E402
edu = pd.read_sql('SELECT education FROM person', con)
n_default, n_all = edu.groupby('education').size().shape[0], edu.groupby('education', dropna=False).size().shape[0]
print(f'  pandas {pd.__version__}: groupby education {n_default} groups, dropna=False {n_all}')
if pd.__version__ == '2.2.3':
    chk((n_default, n_all) == (7, 8), 'pandas groups')
# HAVING
HV = [('ATORVASTATIN', 593), ('METFORMIN', 570), ('LISINOPRIL', 498), ('AMLODIPINE', 451), ('METOPROLOL', 433),
      ('LEVOTHYROXINE', 404), ('OMEPRAZOLE', 324), ('LOSARTAN', 318), ('SIMVASTATIN', 305)]
chk(rows_("""SELECT d.name, COUNT(DISTINCT p.seqn) AS people FROM prescription AS p JOIN drug AS d USING (drug_id)
GROUP BY d.name HAVING COUNT(DISTINCT p.seqn) >= 300 ORDER BY people DESC""") == HV, 'HAVING table')
chk([r[0] for r in rows_("""SELECT d.name FROM prescription AS p JOIN drug AS d USING (drug_id)
GROUP BY d.name HAVING COUNT(DISTINCT p.seqn) >= 300 ORDER BY COUNT(DISTINCT p.seqn) DESC""")] == [n for n, _ in HV],
    'HAVING without the aggregate in SELECT')
chk(one("""SELECT COUNT(*) FROM prescription AS p JOIN drug AS d USING (drug_id) WHERE d.name = 'ATORVASTATIN'""") == 594,
    'atorvastatin prescriptions')
top = dict((n, c3) for n, c3, rn in rows_("""SELECT name, c, ROW_NUMBER() OVER (PARTITION BY name ORDER BY k DESC) FROM (
  SELECT d.name, SUBSTR(x.icd10, 1, 3) AS c, COUNT(*) AS k
  FROM prescription AS p JOIN drug AS d USING (drug_id) JOIN rx_reason AS x USING (rx_id)
  GROUP BY d.name, c)""") if rn == 1)
reasons = {'ATORVASTATIN': 'E78', 'SIMVASTATIN': 'E78', 'METFORMIN': 'E11', 'LISINOPRIL': 'I10', 'AMLODIPINE': 'I10',
           'METOPROLOL': 'I10', 'LOSARTAN': 'I10', 'LEVOTHYROXINE': 'E03', 'OMEPRAZOLE': 'K21'}
chk({n: top[n] for n in reasons} == reasons, 'most common reason per drug')
print('  most common reason per drug:', {n: top[n] for n in reasons})
chk(one("""SELECT COUNT(*) FROM (SELECT drug_id FROM prescription WHERE drug_id IS NOT NULL
GROUP BY drug_id HAVING COUNT(DISTINCT seqn) = 1)""") == 166
    and one('SELECT COUNT(DISTINCT drug_id) FROM prescription WHERE drug_id IS NOT NULL') == 666, '166 of 666')
chk(rows_("""SELECT p.sex, COUNT(*) FROM person AS p JOIN lab AS l USING (seqn) WHERE p.age >= 20 AND l.chol >= 240
GROUP BY p.sex""") == [('female', 292), ('male', 226)], 'high cholesterol by sex')
chk(rows_('SELECT COUNT(*) FROM lab WHERE chol > 1000 HAVING COUNT(*) > 0') == [], 'HAVING without GROUP BY')
misuse = []
for q in ('SELECT COUNT(*) FROM lab WHERE AVG(chol) > 0',
          'SELECT seqn FROM person WHERE ROW_NUMBER() OVER (ORDER BY age) <= 3',
          'SELECT seqn, age FROM person GROUP BY seqn HAVING RANK() OVER (ORDER BY age) = 1'):
    try:
        con.execute(q).fetchall()
        misuse.append(None)
    except sqlite3.OperationalError as e:
        misuse.append(str(e))
print('  errors:', misuse)
chk(misuse == ['misuse of aggregate: AVG()', 'misuse of window function ROW_NUMBER()',
               'misuse of window function RANK()'], 'misuse errors')
# Bare columns
chk([r[1] for r in rows_('SELECT race, age, COUNT(*) AS people FROM person GROUP BY race ORDER BY race')]
    == [18, 57, 2, 66, 2, 13], 'bare ages')
chk(rows_('SELECT seqn, MAX(bmi) FROM exam') == [(97938, 86.2)], 'max bmi row')
chk({r[1] for r in rows_('SELECT race, MAX(age) FROM person GROUP BY race')} == {80}, 'oldest 80')
at80 = [n for _, n in rows_('SELECT race, COUNT(*) FROM person WHERE age = 80 GROUP BY race ORDER BY race')]
print('  people aged 80 by race:', at80)
chk(at80 == [19, 16, 291, 67, 23, 11] and (min(at80), max(at80)) == (11, 291), 'aged 80 per race')
# Missing built-ins
for fn in ('median', 'stddev'):
    try:
        con.execute(f'SELECT {fn}(chol) FROM lab').fetchall()
        ok = False
    except sqlite3.OperationalError as e:
        ok = str(e) == f'no such function: {fn}'
    chk(ok, fn)
# Window functions
rk = rows_("""SELECT d.name, COUNT(DISTINCT p.seqn) AS people,
       ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT p.seqn) DESC),
       RANK()       OVER (ORDER BY COUNT(DISTINCT p.seqn) DESC),
       DENSE_RANK() OVER (ORDER BY COUNT(DISTINCT p.seqn) DESC)
FROM prescription AS p JOIN drug AS d USING (drug_id) GROUP BY d.name ORDER BY people DESC, d.name LIMIT 26""")
chk(rk[21:] == [('TAMSULOSIN', 129, 22, 22, 22), ('SERTRALINE', 127, 23, 23, 23), ('AMOXICILLIN', 126, 25, 24, 24),
                ('RANITIDINE', 126, 24, 24, 24), ('IBUPROFEN', 120, 26, 26, 25)], 'rank rows')
shares = [r[0] for r in rows_("""SELECT SUM(n) OVER (ORDER BY n DESC, name ROWS UNBOUNDED PRECEDING) * 1.0 / SUM(n) OVER ()
FROM (SELECT d.name, COUNT(*) AS n FROM prescription AS p JOIN drug AS d USING (drug_id) GROUP BY d.name)
ORDER BY n DESC, name""")]
chk(rq(100 * shares[0], '0.1') == '4.2' and rq(100 * shares[9], '0.1') == '29.5'
    and sum(s < 0.5 for s in shares) + 1 == 31 and len(shares) == 666, 'running shares')
chk(one('SELECT COUNT(*) FROM prescription WHERE drug_id IS NOT NULL') == 14300, 'identified prescriptions')
fr = rows_("""SELECT seqn, age, COUNT(*) OVER (ORDER BY age), COUNT(*) OVER (ORDER BY age ROWS UNBOUNDED PRECEDING)
FROM person WHERE age >= 18 ORDER BY age, seqn LIMIT 4""")
chk(fr == [(93706, 18, 144, 1), (93712, 18, 144, 2), (93938, 18, 144, 3), (94001, 18, 144, 4)], 'frame rows')
pt = rows_("""SELECT age_group, name, people FROM (
  SELECT CASE WHEN pe.age < 18 THEN '0-17' WHEN pe.age < 40 THEN '18-39'
              WHEN pe.age < 60 THEN '40-59' ELSE '60+' END AS age_group,
         d.name, COUNT(DISTINCT p.seqn) AS people,
         ROW_NUMBER() OVER (PARTITION BY CASE WHEN pe.age < 18 THEN '0-17' WHEN pe.age < 40 THEN '18-39'
                                             WHEN pe.age < 60 THEN '40-59' ELSE '60+' END
                            ORDER BY COUNT(DISTINCT p.seqn) DESC, d.name) AS rn
  FROM prescription AS p JOIN drug AS d USING (drug_id) JOIN person AS pe USING (seqn)
  GROUP BY age_group, d.name)
WHERE rn <= 2 ORDER BY age_group, rn""")
chk([(a_, n) for a_, _, n in pt] == [('0-17', 115), ('0-17', 88), ('18-39', 36), ('18-39', 36), ('40-59', 159),
                                     ('40-59', 140), ('60+', 449), ('60+', 380)]
    and [r[1] for r in pt] == ['ALBUTEROL', 'AMOXICILLIN', 'ETHINYL ESTRADIOL; NORETHINDRONE',
                               'ETHINYL ESTRADIOL; NORGESTIMATE', 'METFORMIN', 'LISINOPRIL', 'ATORVASTATIN', 'METFORMIN'],
    'top two per age group')
gm = rows_("""SELECT p.seqn, p.sex, p.age, b.sbp, AVG(b.sbp) OVER (PARTITION BY p.sex, p.age / 10)
FROM person AS p JOIN person_bp AS b USING (seqn) WHERE p.age >= 18 AND b.sbp IS NOT NULL ORDER BY p.seqn LIMIT 1""")[0]
chk(gm[:4] == (93705, 'female', 66, 202.0) and rq(gm[4]) == '134.88' and rq(gm[3] - gm[4]) == '67.12', 'group mean')
chk(one("""SELECT SUM(diff >= 20) FROM (SELECT b.sbp - AVG(b.sbp) OVER (PARTITION BY p.sex, p.age / 10) AS diff
  FROM person AS p JOIN person_bp AS b USING (seqn) WHERE p.age >= 18 AND b.sbp IS NOT NULL)""") == 558, '558')
chk(steps == {'from': 14300, 'where': 8848, 'group': 523, 'having': 19, 'limit': 5}, 'figure steps')
# Problem 3: "about ten times larger" at 10^8 and 10^9 (3.38.4 against 3.49.1, both against the exact variance)
if not old_out:
    print('  error ratio 3.38.4 / 3.49.1: skipped (no SQLite 3.38.4 results)')
else:
    ratios = [abs(old_vals[i] - float(var_exact)) / abs(res[s_][0] - float(var_exact)) for i, s_ in ((2, 10**8), (3, 10**9))]
    print('  error ratio 3.38.4 / 3.49.1 at 1e8, 1e9:', [rq(r_, '0.01') for r_ in ratios])
    chk(all(9 < r_ < 11 for r_ in ratios), 'ten times larger')
print(f'  fix-round checks passed: {nchk}')

import dsdata as ds  # noqa: E402
ds.save('sql-aggregate-functions', dict(steps=steps, query=QUERY.strip()))
