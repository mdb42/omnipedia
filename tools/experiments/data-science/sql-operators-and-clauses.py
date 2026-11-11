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
