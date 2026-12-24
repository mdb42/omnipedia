---
title: Aggregate Functions
summary: Summarizing rows in SQL, on the NHANES 2017-2018 database in SQLite 3.49.1. Scalar functions and where dialects disagree on rounding, logarithms and dates; COUNT, SUM and AVG with NULL, where mean cholesterol falls from 179.89 to 163.03 mg/dL when missing values count as zeros; a smoking share that integer division turns into 0; GROUP BY reproducing the pandas blood pressure means of 5,247 adults, and a mean over readings (126.01) against one over people (126.36) derived as a covariance; HAVING, the logical order of clauses and SQLite's bare columns; a standard deviation and a median without built-ins, the median query proved correct and the one-pass variance failing; window functions.
tags: data science, SQL, aggregate functions, GROUP BY, HAVING, COUNT, AVG, NULL, window functions, ranking, running total, SQLite, NHANES
parent: databases
---

SQL's aggregates skip NULLs, except `COUNT(*)`, so the denominator decides the answer: in NHANES 2017-2018, mean cholesterol is 179.89 mg/dL over 6,738 results and 163.03 if the 697 missing values count as zeros. Over no rows, `SUM` and `AVG` return NULL. Integer division turns a 0.1744 share of current smokers into 0 in SQLite (and, by their documentation, PostgreSQL and SQL Server). `GROUP BY` forms groups, NULL keys included, and `HAVING` filters them; grouped means reproduce the pandas blood pressure means of 5,247 adults to the hundredth. Averaging readings, not people, gives 126.01 mm Hg instead of 126.36, a gap derived exactly as a covariance. SQLite 3.49.1 lacks a standard deviation and a median; both come from basic aggregates, the median query proved correct. Window functions rank rows without collapsing them. Limits: dialect notes come from documentation, not runs; the one-pass variance fails when the mean is large relative to the spread; means are unweighted.

Among the 5,247 adults in NHANES 2017 to 2018 who had their blood pressure measured, the mean systolic pressure is 126.36 mm Hg: 127.41 for men and 125.37 for women. [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]] computes these numbers in pandas from a table built in memory. The same numbers come out of the database with one query, which joins each person's averaged blood pressure (`person_bp`, a view defined below) to their sex and age:

```sql
SELECT p.sex, COUNT(*) AS adults, ROUND(AVG(b.sbp), 2) AS mean_sbp
FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL
GROUP BY p.sex;
```

| sex | adults | mean_sbp |
|---|---|---|
| female | 2,700 | 125.37 |
| male | 2,547 | 127.41 |

`COUNT` and `AVG` in this query are **aggregate functions**: each takes a set of rows and returns one value for the set, so the 5,247 rows that pass the `WHERE` clause leave the database as two. The query computes where the data are stored and sends back only the summary. Every aggregate also makes a choice about what it counts as one: a row or a value, a reading or a person, a NULL or a zero. Most of the wrong numbers on this page come from a summary that counted something other than what the question meant, and each one is computed beside the right number.

This page assumes `SELECT`, `WHERE`, NULL and integer division from [[simple-sql-queries|Simple SQL Queries]], `CASE`, `COALESCE`, `NULLIF`, `ORDER BY` and `LIMIT` from [[sql-operators-and-clauses|Special Operators and Clauses]], and the tables of [[relational-databases|Relational Databases]]. The joins in its queries are explained in [[sql-joins|Join Queries]]. It is the home of scalar against aggregate functions, of how aggregates treat NULL, of `GROUP BY` and `HAVING`, of the logical order of a grouped query, of SQLite's bare columns and of window functions. It follows the SQLite documentation (aggregate functions; the SELECT statement, §§1, 2.4–2.5 and 4; window functions) for the behavior of SQLite 3.49.1, the version built into the Python 3.13.5 that ran every query, and, for the other dialects, the PostgreSQL and SQL Server documentation (read on 24 December 2026) and the MySQL 8.4 manual, none of them run.

## Scalar functions work row by row, and dialects disagree on them

A **scalar** function takes values from one row and returns one value for that row, so a query that applies one to 7,435 rows returns 7,435 values; an aggregate function returns one value for a whole set of rows. The scalar functions are mostly familiar from other languages, and they are where SQL dialects differ most, in names and in behavior. The results below are SQLite 3.49.1's.

| Expression | SQLite result | Note |
|---|---|---|
| `ROUND(16.25, 1)` | 16.3 | Python's `round(16.25, 1)` gives 16.2 |
| `ROUND(-2.5)` | -3 | Python's `round(-2.5)` gives -2 |
| `ABS(-5)` | 5 | |
| `LENGTH('ATORVASTATIN')` | 12 | characters |
| `LOWER('ATORVASTATIN')` | atorvastatin | |
| `SUBSTR('E78.0', 1, 3)` | E78 | positions start at 1, not 0 |
| `log(100)` | 2 | base 10 in SQLite and PostgreSQL |
| `ln(100)` | 4.605 | natural logarithm |
| `sqrt(-1)` | NULL | a domain error gives NULL |

**Rounding.** SQLite rounded each of the four exact halves it was given away from zero: 16.25 to one decimal, −2.5, 2.5, and 0.125 to two decimals (16.3, −3, 3 and 0.13). Its documentation does not state the rule (SQLite, n.d.-i, `round`). Python's `round` sends exact halves "toward the even choice" (Python Software Foundation, n.d., `round`), so the same data rounded in the database and in pandas can disagree in the last place. The disagreement is limited to values a double stores exactly. A decimal such as 2.675 is stored slightly below 2.675, and SQLite and Python both round it to 2.67, the case Python's documentation gives as an example. 16.25, 2.5 and 0.125 are sums of powers of two and are stored exactly.

**Logarithms.** SQLite's documentation states that "SQLite works like PostgreSQL in that the log() function computes a base-10 logarithm", while "most other SQL database engines compute a natural logarithm for log()" (SQLite, n.d.-d, §2). SQL Server's `LOG` returns the natural logarithm by default (Microsoft, n.d.-d). A query that uses `log` and moves from MySQL or SQL Server to PostgreSQL or SQLite therefore changes its answers by a factor of $\ln 10 \approx 2.303$, without an error. The math functions also return NULL "for domain errors, such as trying to take the square root of a negative number" rather than raising one, and in SQLite they are "only active if the amalgamation is compiled using the -DSQLITE_ENABLE_MATH_FUNCTIONS compile-time option" (SQLite, n.d.-d, §1), as it is in the Python used here.

**Strings.** String functions extract and reshape text. ICD-10-CM diagnosis codes begin with a letter, and the letter places a code in a chapter of the classification: I00–I99 are diseases of the circulatory system (chapter 9), E00–E89 endocrine, nutritional and metabolic diseases (chapter 4), F01–F99 mental, behavioral and neurodevelopmental disorders (chapter 5), and R00–R99 symptoms, signs and abnormal findings (chapter 18). A letter is not always a chapter: D codes are split between chapters 2 and 3, and H codes between chapters 7 and 8 (Centers for Medicare & Medicaid Services and National Center for Health Statistics, 2024, §I.C). Grouping the 15,565 reasons recorded for prescriptions by `SUBSTR(icd10, 1, 1)` puts 3,273 under I, 3,027 under E, 1,479 under F and 1,475 under R. Most of the I codes are I10, essential (primary) hypertension, and most of the E codes are E11, type 2 diabetes mellitus, or E78, whose entries in the survey's file include pure hypercholesterolemia.

**Dates.** Date functions differ between dialects more than any others. SQLite has no date type (SQLite, n.d.-b, §3.2) and stores dates as text, as numbers of days or as numbers of seconds; its functions `date`, `julianday` and `strftime` accept text and Julian day numbers directly, and numbers of seconds only with the `'unixepoch'` or `'auto'` modifier (SQLite, n.d.-f, §§1–2). In SQLite, `julianday('2018-12-31') - julianday('2017-01-01')` is 729 days, and `strftime('%Y', '2018-06-30')` extracts the year. MySQL has `DATEDIFF`, `YEAR` and `CURDATE`, where `DATEDIFF(a, b)` is the number of days from `b` to `a` (MySQL, n.d.-a). PostgreSQL subtracts one date from another directly, giving an integer number of days, and extracts fields with `EXTRACT` and `date_part` (PostgreSQL Global Development Group, n.d.-c, §9.9). SQL Server's `DATEDIFF(datepart, startdate, enddate)` takes the unit first and the dates in the opposite order to MySQL's (Microsoft, n.d.-b). By these four manuals, a query that computes a difference of dates has to be rewritten for each system.

## Aggregates skip NULL, and the denominator follows

The standard aggregates are `COUNT`, `SUM`, `AVG`, `MIN` and `MAX`. Without `GROUP BY`, each summarizes every row that passes the `WHERE` clause into a single row.

### COUNT has three forms

`COUNT` comes in three forms that answer different questions:

```sql
SELECT COUNT(*) AS rows_, COUNT(chol) AS chol_values, COUNT(hba1c) AS hba1c_values,
       COUNT(DISTINCT chol) AS distinct_chol
FROM lab;
```

| rows_ | chol_values | hba1c_values | distinct_chol |
|---|---|---|---|
| 7,435 | 6,738 | 6,045 | 253 |

`COUNT(*)` counts rows: 7,435 people have a row in the laboratory table. `COUNT(chol)` counts non-NULL values of the column: 6,738 have a total cholesterol result. `COUNT(DISTINCT chol)` counts distinct non-NULL values: every cholesterol result in the table is a whole number of milligrams per deciliter, and there are 253 different ones. The SQLite documentation defines the first two this way, `count(X)` as "a count of the number of times that X is not NULL in a group" and `count(*)` as "the total number of rows in the group" (SQLite, n.d.-a, §3). Reported side by side, `COUNT(*)` and `COUNT(column)` say how many rows a summary of that column rests on.

### The denominator of a mean

Every aggregate except `COUNT(*)` ignores NULLs. For `AVG`, this means the mean of the values present, which SQLite computes "as total()/count()" (SQLite, n.d.-a, §3). Two other means are easy to compute by accident, and both divide by the rows instead of the values:

| Expression | Result (mg/dL) | Divides by |
|---|---|---|
| `AVG(chol)` | 179.89 | 6,738 values |
| `SUM(chol) * 1.0 / COUNT(chol)` | 179.89 | 6,738 values |
| `SUM(chol) * 1.0 / COUNT(*)` | 163.03 | 7,435 rows |
| `AVG(COALESCE(chol, 0))` | 163.03 | 7,435 rows, NULLs as 0 |

The last two treat the 697 people without a result as having a cholesterol of zero and pull the mean down by about 17 mg/dL. A hand-written `SUM(x) / COUNT(*)` makes this substitution without saying so, and so does replacing NULLs by zero before averaging.

### Zeros that mean missing

The converse problem is a value that is not NULL but should be. The blood pressure table records a diastolic pressure of 0 in 394 of its 19,959 diastolic readings. The survey's documentation allows the value: its range for the first diastolic reading is "0 to 136", and its editing rules state that "Diastolic BP can be zero" (National Center for Health Statistics, 2020). [[cleaning-data|Cleaning Data]] treats such zeros as missing, as the pages on these data do. `AVG(dbp)` over all readings is 68.31 mm Hg; `AVG(NULLIF(dbp, 0))`, which turns the zeros into NULLs that `AVG` then skips, is 69.68. An aggregate's answer is right only when what NULL means in the data agrees with what the analysis needs it to mean.

### Integer division in a proportion

The share of adults who currently smoke is the number of current smokers divided by the number of adults asked. The `smoking` table asks whether a person has smoked at least 100 cigarettes in their life (`smq020`: 1 yes, 2 no) and, if so, whether they smoke now (`smq040`: 1 every day, 2 some days), as [[sql-operators-and-clauses|Special Operators and Clauses]] describes:

```sql
SELECT SUM(CASE WHEN smq040 IN (1, 2) THEN 1 ELSE 0 END) AS current,
       COUNT(*) AS adults,
       SUM(CASE WHEN smq040 IN (1, 2) THEN 1 ELSE 0 END) / COUNT(*) AS integer_ratio,
       SUM(CASE WHEN smq040 IN (1, 2) THEN 1 ELSE 0 END) * 1.0 / COUNT(*) AS proportion,
       AVG(CASE WHEN smq040 IN (1, 2) THEN 1.0 ELSE 0.0 END) AS proportion_avg
FROM smoking
WHERE smq020 IN (1, 2);
```

| current | adults | integer_ratio | proportion | proportion_avg |
|---|---|---|---|---|
| 1,021 | 5,856 | 0 | 0.1744 | 0.1744 |

The ratio in the third column is 0. Both the sum (1,021) and the count (5,856) are integers, and in SQLite "Integer divide yields an integer result, truncated toward zero" (SQLite, n.d.-j); PostgreSQL's and SQL Server's documentation state the same truncation for integer operands (PostgreSQL Global Development Group, n.d.-d, §9.3; Microsoft, n.d.-e), and [[simple-sql-queries|Simple SQL Queries]] shows it on other queries. Multiplying by `1.0` first gives 0.1744, and so does the fifth form: the mean of a 0 and 1 indicator is the proportion of ones, for the one-line reason [[types-of-numerical-data|Types of Numerical Data]] gives (the sum of the indicators counts the ones). That page also shows why the mean of other codes, such as race, means nothing. The type an average returns differs between systems as well. In SQLite, "The result of avg() is always a floating point value whenever there is at least one non-NULL input even if all inputs are integers" (SQLite, n.d.-a, §3); PostgreSQL's `avg` of an integer returns `numeric` (PostgreSQL Global Development Group, n.d.-a, §9.22); SQL Server's `AVG` of an `int` returns an `int` (Microsoft, n.d.-a). By that documentation, an indicator written with `1` and `0` averages to 0 in SQL Server, and the `1.0` and `0.0` of the fifth form are needed there.

### Aggregates over no rows

An aggregate query without `GROUP BY` "always returns exactly one row of data, even if there are zero rows of input data" (SQLite, n.d.-e, §2.4). For a condition no one meets, such as a cholesterol above 1,000:

```sql
SELECT COUNT(*), COUNT(chol), SUM(chol), TOTAL(chol), AVG(chol), MAX(chol) FROM lab WHERE chol > 1000;
```

returns 0, 0, NULL, 0, NULL and NULL. That `SUM` of nothing is NULL rather than 0 is, in the SQLite documentation's words, what "the SQL standard requires"; SQLite provides a non-standard `TOTAL()` that returns 0.0 instead, noting that "NULL is not normally a helpful result for the sum of no rows" (SQLite, n.d.-a, §3). Code that adds sums from several queries has to expect NULLs or write `COALESCE(SUM(x), 0)`.

## GROUP BY returns one row per group

`GROUP BY` partitions the rows that pass `WHERE` into groups with equal values of the grouping expressions, and computes the aggregates once per group. Wickham (2011, §1, p. 2) names "the SQL group by operator" among the existing tools for the split-apply-combine strategy, which is the pattern of pandas' `groupby` in [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]].

### Grouping by two expressions

Grouping the 5,247 adults by sex alone gives two rows, a mean systolic pressure of 125.37 mm Hg for women and 127.41 for men. Grouping by two expressions gives one row per combination, and reproduces the pivot table of the pandas page to the hundredth:

```sql
SELECT p.sex,
       CASE WHEN p.age < 40 THEN '18-39' WHEN p.age < 60 THEN '40-59' ELSE '60+' END AS age_group,
       COUNT(*) AS adults, ROUND(AVG(b.sbp), 2) AS mean_sbp
FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL
GROUP BY p.sex, age_group
ORDER BY p.sex, age_group;
```

The query returns six rows. The table arranges them with age groups as columns and gives the number of adults in parentheses:

| sex | 18-39 | 40-59 | 60+ |
|---|---|---|---|
| female | 110.83 (921) | 126.18 (836) | 138.85 (943) |
| male | 119.31 (824) | 126.49 (743) | 134.93 (980) |

Men's mean pressure is higher among adults aged 18 to 39 and women's among those 60 and over, the reversal that the pandas page discusses. The query groups by `age_group`, a name defined in its own `SELECT` list. SQLite and PostgreSQL accept that (SQLite, n.d.-e, §§2.4 and 4; PostgreSQL Global Development Group, n.d.-b, "GROUP BY Clause"), but SQL Server's documentation states that "A GROUP BY column expression can't contain a column alias that you define in the SELECT list" (Microsoft, n.d.-c); there the `CASE` expression is repeated in `GROUP BY`.

### A mean over readings is not a mean over people

`person_bp` in these queries is a **view**, a stored query that can be used like a table. It reduces the readings to one row per person:

```sql
CREATE VIEW person_bp AS
SELECT seqn,
       AVG(sbp) AS sbp,
       AVG(NULLIF(dbp, 0)) AS dbp,
       COUNT(sbp) AS sbp_readings
FROM bp_reading
WHERE reading <= 3
GROUP BY seqn;
```

Each adult's systolic pressure is the mean of up to three readings, the definition the pandas pages use. The survey's protocol takes "three consecutive BP readings", and "If a BP measurement is interrupted or incomplete, a fourth attempt may be made" (National Center for Health Statistics, 2020); 556 people have a fourth reading, and leaving it out is what makes the numbers match the pandas pages.

The view changes the answer. Averaging the 15,146 individual readings of the same adults directly, without first averaging within each person, gives 126.01 mm Hg, not 126.36:

```sql
SELECT COUNT(*) AS readings, ROUND(AVG(r.sbp), 2) AS mean_over_readings
FROM bp_reading AS r JOIN person AS p USING (seqn)
WHERE p.age >= 18 AND r.reading <= 3 AND r.sbp IS NOT NULL;
```

The two are different means: this one weights each reading equally, the view's each person. The adults with fewer than three readings, 78 with one and 439 with two, have higher mean pressures (134.82 and 135.55) than the 4,730 with three (125.37), so weighting by readings lowers the mean; Problem 1 below derives the gap exactly. Which mean is right depends on whether the unit of analysis is the person or the measurement, and in a table with many rows per person the query has to choose. The person-level means are the 5,247 values that [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]] treats as a known population with mean 126.36 mm Hg, to grade intervals drawn from it. Both means are unweighted means of the sample. NHANES samples some groups at higher rates than others, and an estimate for the population it represents needs the survey weights that [[survey-weights|Survey Weights and the Horvitz–Thompson Estimator]] describes; the weighted mean is written in SQL as `SUM(w * x) / SUM(w)` in place of `AVG(x)`. Aggregating in two steps, first to the unit and then across units, is a general pattern; [[sql-subqueries|Subqueries]] writes it without a view.

### NULL keys form a group

Rows whose grouping value is NULL are kept. The SQLite documentation states that "For the purposes of grouping rows, NULL values are considered equal" (SQLite, n.d.-e, §2.4), so grouping people by education gives eight rows: a NULL group of 3,685, five education levels, and the codes 7 (refused, 2 people) and 9 (don't know, 11 people). The column holds the survey's education variable for adults aged 20 and over (DMDEDUC2); the survey records the same question for ages 6 to 19 in a separate variable (DMDEDUC3) that this database does not load (National Center for Health Statistics, 2020). The 3,685 people in the NULL group are all aged 0 to 19. pandas' `groupby` drops missing keys by default (`dropna=True`; pandas development team, 2026): on the same column, pandas 2.2.3 returns seven groups, and eight only with `dropna=False`.

## HAVING filters groups after they are formed

`WHERE` filters rows before grouping; `HAVING` filters groups after it, and can therefore test aggregates. The drugs taken by at least 300 people:

```sql
SELECT d.name, COUNT(DISTINCT p.seqn) AS people
FROM prescription AS p JOIN drug AS d USING (drug_id)
GROUP BY d.name
HAVING COUNT(DISTINCT p.seqn) >= 300
ORDER BY people DESC;
```

| name | people |
|---|---|
| ATORVASTATIN | 593 |
| METFORMIN | 570 |
| LISINOPRIL | 498 |
| AMLODIPINE | 451 |
| METOPROLOL | 433 |
| LEVOTHYROXINE | 404 |
| OMEPRAZOLE | 324 |
| LOSARTAN | 318 |
| SIMVASTATIN | 305 |

By the reason most often recorded with each in the survey's own file, the list holds two drugs for high cholesterol (atorvastatin and simvastatin, E78), one for type 2 diabetes (metformin, E11), four for hypertension (lisinopril, amlodipine, metoprolol and losartan, I10), one for hypothyroidism (levothyroxine) and one for gastro-esophageal reflux (omeprazole). At the other end, 166 of the 666 drugs in use are reported by a single person. `COUNT(DISTINCT p.seqn)` counts people rather than prescriptions, and the two differ because some people report the same drug twice ([[relational-databases|Relational Databases]]): atorvastatin has 593 users and 594 prescriptions.

`HAVING` can test an aggregate that `SELECT` does not show, as well as one it does. The SQLite documentation states that "The HAVING expression may refer to values, even aggregate functions, that are not in the result" (SQLite, n.d.-e, §2.4). The query above with `SELECT d.name` alone, and the same `HAVING` and an `ORDER BY COUNT(DISTINCT p.seqn) DESC`, returns the same nine names.

Where a condition goes follows from when each clause takes effect. A condition on individual rows (`age >= 20`, `chol >= 240`) belongs in `WHERE`, where it also reduces the rows that reach the grouping. A condition on a group's aggregate (`COUNT(*) > 250`) can go only in `HAVING`, because the aggregate does not exist until the groups are formed; SQLite rejects `SELECT COUNT(*) FROM lab WHERE AVG(chol) > 0` with "misuse of aggregate: AVG()". Among adults aged 20 and over, 292 women and 226 men have a total cholesterol of 240 mg/dL or more; adding `HAVING COUNT(*) > 250` keeps only the women.

`HAVING` does not need `GROUP BY`. PostgreSQL's documentation states that "The presence of HAVING turns a query into a grouped query even if there is no GROUP BY clause", with all selected rows forming a single group (PostgreSQL Global Development Group, n.d.-b, "HAVING Clause"). SQLite accepts the form since version 3.39.0, whose release notes say that "The HAVING clause of a SELECT statement is now allowed on any aggregate query, even queries that do not have a GROUP BY clause" (SQLite, n.d.-c). In SQLite 3.49.1, `SELECT COUNT(*) FROM lab WHERE chol > 1000 HAVING COUNT(*) > 0` returns no row at all, where the same query without `HAVING` returns one row containing 0.

## The logical order of a grouped query

With grouping, the sequence in which a query's clauses take effect is:

{{figure: logical-order.svg | The clauses of a query are written in one order and take effect in another. For a query listing the drugs most often taken by people aged 60 and over, the join produces 14,300 rows, WHERE keeps 8,848, GROUP BY forms 523 groups (one per drug), HAVING keeps the 19 taken by at least 100 people, SELECT computes their output columns, ORDER BY sorts them, and LIMIT returns the top 5.}}

1. `FROM` and its joins assemble the input rows.
2. `WHERE` keeps the rows for which its condition is true.
3. `GROUP BY` forms the groups.
4. `HAVING` keeps the groups for which its condition is true.
5. `SELECT` computes the output columns, aggregates and window functions; `DISTINCT` then removes duplicate rows.
6. `ORDER BY` sorts.
7. `LIMIT` and `OFFSET` cut.

The SQLite documentation describes the evaluation of a `SELECT` in this order (SQLite, n.d.-e, §§2–5), with the caution that the description "is purely illustrative - in practice neither SQLite nor any other SQL engine is required to follow this or any other specific process" (§1); the order fixes the result, not the procedure. It explains several rules at once. An aggregate cannot appear in `WHERE`, because step 2 comes before groups exist. A window function cannot appear in `WHERE` or `HAVING` either, because it is computed at step 5: SQLite rejects both with "misuse of window function". It can rank the results of grouping, as the window functions below do. An alias defined in `SELECT` can be used in `ORDER BY`, which follows step 5. PostgreSQL's documentation allows an output column's name "in ORDER BY and GROUP BY clauses, but not in the WHERE or HAVING clauses" (PostgreSQL Global Development Group, n.d.-b, "SELECT List"), and notes that in SQL-92 "a GROUP BY clause can only use expressions based on input column names" ("Compatibility"). A `GROUP BY` on an alias, as in the age-group query under "GROUP BY returns one row per group", is therefore an extension that SQLite and PostgreSQL make and SQL Server does not.

## Bare columns: SQLite's extension to grouping

A column in the `SELECT` list of a grouped query is normally either a grouping expression or inside an aggregate. A query such as

```sql
SELECT race, age, COUNT(*) AS people FROM person GROUP BY race ORDER BY race;
```

breaks that rule: each race group contains people of many ages, and the query does not say which age to show. PostgreSQL rejects it unless "the ungrouped column is functionally dependent on the grouped columns", which it recognizes "only when a table's primary key is included in the GROUP BY list" (PostgreSQL Global Development Group, n.d.-b, "GROUP BY Clause" and "Compatibility"). MySQL rejects it too, because its `ONLY_FULL_GROUP_BY` mode is on by default, and like PostgreSQL it relaxes the rule when the extra column is functionally dependent on the grouping columns, as when the table's primary key is grouped on (MySQL, n.d.-b). SQL Server's documentation requires every column used in a nonaggregate expression of the select list to be in the `GROUP BY` list (Microsoft, n.d.-c).

SQLite accepts the query. Its documentation calls such a column "bare": its value comes from "one of the input rows that form the aggregate", and "you usually do not know which input row is used" (SQLite, n.d.-e, §2.5). The query above returned ages of 18, 57, 2, 66, 2 and 13 for the six race groups: the ages of whichever rows SQLite used. There is one deliberate use. When a query has exactly one `min()` or `max()`, "all bare columns in the result set take values from an input row which also contains the minimum or maximum" (§2.5): `SELECT seqn, MAX(bmi) FROM exam` returns person 97938 with the largest BMI, 86.2. With ties the row is again arbitrary. `SELECT race, MAX(age) AS oldest, seqn FROM person GROUP BY race ORDER BY race` returns 80 in every group, the top code for ages 80 and over (National Center for Health Statistics, 2020), which 11 to 291 people share in each group, and names one of them. SQLite's documentation describes the min-and-max behavior as found in SQLite "but not any other SQL implementation that we know of" (SQLite, n.d.-b, §6). Portable SQL finds the row with the maximum through a subquery or a window function.

## Standard deviation and median from the basic aggregates

PostgreSQL provides the sample variance and standard deviation as `var_samp` and `stddev_samp`, and ordered-set aggregates such as `percentile_cont` for medians and quantiles (PostgreSQL Global Development Group, n.d.-a, §9.22); MySQL provides `VAR_SAMP` and `STDDEV_SAMP` as well. SQLite's built-in set has no standard deviation: besides the basic five it has `TOTAL` and the string aggregate `group_concat`, also spelled `string_agg` from version 3.44.0 (SQLite, n.d.-h). Its `median`, `percentile` and related functions are "available since SQLite version 3.51.0 (2025-11-04) if the amalgamation is compiled using -DSQLITE_ENABLE_PERCENTILE, or as a loadable extension in prior versions" (SQLite, n.d.-a, §3). SQLite 3.49.1 in Python 3.13.5 has neither: `median` and `stddev` both fail with "no such function". Both statistics can be computed from the basic aggregates.

The sample standard deviation of $n$ values $x_i$ with mean $\bar{x}$ is

$$s = \sqrt{\frac{\sum_i (x_i - \bar{x})^2}{n-1}} = \sqrt{\frac{\sum_i x_i^2 - \left(\sum_i x_i\right)^2 / n}{n-1}},$$

where the second form follows by expanding the square and using $\sum_i x_i = n\bar{x}$. The second form needs one pass over the data:

```sql
SELECT COUNT(chol) AS n, AVG(chol) AS mean,
       sqrt((SUM(chol * chol) - SUM(chol) * SUM(chol) / COUNT(chol)) / (COUNT(chol) - 1)) AS sd_one_pass
FROM lab;
```

It gives 40.60 mg/dL for the 6,738 cholesterol values, agreeing with Python's `statistics.stdev`. The one-pass form subtracts two large, nearly equal numbers, and it loses precision when the mean is large relative to the spread, as Problem 3 measures. The two-pass form computes the mean first and sums squared deviations from it:

```sql
SELECT sqrt(SUM((chol - m) * (chol - m)) / (COUNT(chol) - 1)) AS sd_two_pass
FROM lab, (SELECT AVG(chol) AS m FROM lab);
```

It also gives 40.60 here.

A median is the middle value of the sorted data, or the mean of the two middle values when the count is even. With $n$ values, skipping $\lfloor (n-1)/2 \rfloor$ of them and keeping one (odd $n$) or two (even $n$) does it:

```sql
SELECT AVG(chol) AS median FROM (
  SELECT chol FROM lab WHERE chol IS NOT NULL ORDER BY chol
  LIMIT 2 - (SELECT COUNT(chol) FROM lab) % 2
  OFFSET ((SELECT COUNT(chol) FROM lab) - 1) / 2);
```

The median cholesterol is 176 mg/dL, below the mean of 179.89; a mean above the median is what a longer right tail produces, and [[measures-of-center-and-spread|Measures of Center and Spread]] shows how the two separate under skewness. Problem 2 proves the query correct for odd and even counts. Beyond a few summary statistics, the rows can be read into pandas ([[sql-queries-in-python|Queries in Python]]) and summarized there, with the divisors and quantile definitions that [[descriptive-statistics|Summarizing Data with pandas]] compares.

## Window functions keep the rows

`GROUP BY` collapses each group to one row. A **window function** computes a value over a set of rows related to the current row, its window, and returns it on every row, so the rows remain. It is written as a function followed by `OVER (...)`, in which `PARTITION BY` divides the rows into groups and `ORDER BY` orders them within each group. Window functions were added to SQLite in version 3.25.0 (15 September 2018), and "The SQLite developers used the PostgreSQL window function documentation as their primary reference"; "Many test cases have been run against PostgreSQL" (SQLite, n.d.-g, §6). Among the per-group steps of data preparation, Wickham (2011, §1, p. 1) lists "group-wise ranking, standardization, or normalization"; in pandas these are `groupby(...).rank` and `transform`, and window functions are the SQL form of them (the comparison is the site's).

### Ranks and ties

Ranking the drugs by the number of people taking them shows the three ranking functions, which differ only at ties:

```sql
SELECT d.name, COUNT(DISTINCT p.seqn) AS people,
       ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT p.seqn) DESC) AS row_number,
       RANK()       OVER (ORDER BY COUNT(DISTINCT p.seqn) DESC) AS rank,
       DENSE_RANK() OVER (ORDER BY COUNT(DISTINCT p.seqn) DESC) AS dense_rank
FROM prescription AS p JOIN drug AS d USING (drug_id)
GROUP BY d.name
ORDER BY people DESC, d.name
LIMIT 26;
```

The last five of the 26 rows:

| name | people | ROW_NUMBER | RANK | DENSE_RANK |
|---|---|---|---|---|
| TAMSULOSIN | 129 | 22 | 22 | 22 |
| SERTRALINE | 127 | 23 | 23 | 23 |
| AMOXICILLIN | 126 | 25 | 24 | 24 |
| RANITIDINE | 126 | 24 | 24 | 24 |
| IBUPROFEN | 120 | 26 | 26 | 25 |

Amoxicillin and ranitidine tie at 126 people. `ROW_NUMBER` numbers the rows consecutively "in the order defined by the ORDER BY clause in the window definition", which does not order the tied rows; here it gave ranitidine 24 and amoxicillin 25, though the outer `ORDER BY` lists them alphabetically. `RANK` is "the rank of the current row with gaps", so ibuprofen is 26th, and `DENSE_RANK` the rank "without gaps", so ibuprofen is 25th (SQLite, n.d.-g, §3). The window functions take effect after `GROUP BY`, so they can rank aggregates, as here.

### The top rows in each group

With `PARTITION BY`, the numbering restarts in each group, which answers "the top k in each group" questions. The two most common drugs in each age group:

```sql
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
ORDER BY age_group, rn;
```

| age group | first | second |
|---|---|---|
| 0-17 | albuterol (115) | amoxicillin (88) |
| 18-39 | ethinyl estradiol with norethindrone (36) | ethinyl estradiol with norgestimate (36) |
| 40-59 | metformin (159) | lisinopril (140) |
| 60+ | atorvastatin (449) | metformin (380) |

The number filter sits in the outer query because a window function cannot be tested in the `WHERE` of its own query. In the 18 to 39 group, two oral contraceptives tie at 36 people, and only the name in the window's `ORDER BY` decides which is "first"; `RANK` would have given both rank 1.

### Running totals and the default frame

An aggregate used as a window function, such as `SUM(...) OVER (ORDER BY ...)`, computes a running total. Cumulating prescriptions over drugs ordered from most to least prescribed shows how concentrated prescribing is: of the 14,300 prescriptions with an identified drug, atorvastatin alone accounts for 4.2%, the ten most prescribed drugs for 29.5%, and the 31 most prescribed for half, out of 666 drugs in use.

The window's **frame**, the set of rows the function reads, has a default that surprises. With an `ORDER BY` and no frame stated, the frame is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which reads "all rows from the beginning of the partition up to and including the current row and its peers", where the **peers** are the rows with "the same values for all ORDER BY expressions" (SQLite, n.d.-g, §2.2); PostgreSQL's documentation gives the same default (PostgreSQL Global Development Group, n.d.-e, §4.2.8). A running count of adults ordered by age therefore does not count 1, 2, 3:

```sql
SELECT seqn, age,
       COUNT(*) OVER (ORDER BY age) AS range_running,
       COUNT(*) OVER (ORDER BY age ROWS UNBOUNDED PRECEDING) AS rows_running
FROM person
WHERE age >= 18
ORDER BY age, seqn
LIMIT 4;
```

| seqn | age | range_running | rows_running |
|---|---|---|---|
| 93706 | 18 | 144 | 1 |
| 93712 | 18 | 144 | 2 |
| 93938 | 18 | 144 | 3 |
| 94001 | 18 | 144 | 4 |

All 144 eighteen-year-olds are peers, so each reads the whole group in its default frame and gets 144. A `ROWS` frame counts physical rows and gives 1, 2, 3, though the order among tied rows is then arbitrary unless the `ORDER BY` includes a tie-breaker. The running totals of prescriptions above state their frame as `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` and order by count and then name for this reason.

### Comparing each row with its group

An aggregate over a partition, with no `ORDER BY`, places the group's value on every row. Each adult's systolic pressure can then be compared with the mean of adults of the same sex and decade of age:

```sql
SELECT p.seqn, p.sex, p.age, ROUND(b.sbp, 2) AS sbp,
       ROUND(AVG(b.sbp) OVER (PARTITION BY p.sex, p.age / 10), 2) AS group_mean,
       ROUND(b.sbp - AVG(b.sbp) OVER (PARTITION BY p.sex, p.age / 10), 2) AS difference
FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL
ORDER BY p.seqn
LIMIT 3;
```

The first adult in the file, a 66-year-old woman with a mean systolic pressure of 202 mm Hg, is 67.12 above the mean of 134.88 for women aged 60 to 69; over all 5,247 adults, 558 are at least 20 mm Hg above the mean of their group. With `GROUP BY`, the group means would come back as separate rows to be joined to the people; the window function computes them in place, as pandas' `transform` does.

## Terms used on this page

- **Scalar function**: a function that takes values from one row and returns one value for that row, such as `ROUND` or `SUBSTR`.
- **Aggregate function**: a function that takes a set of rows and returns one value for the set, such as `COUNT` or `AVG`.
- **Grouping expression**: an expression in `GROUP BY`; rows with equal values of all grouping expressions, NULLs included, form one group.
- **View**: a stored query that can be used like a table.
- **Unit of analysis**: what one observation is in a summary, such as a person or a reading.
- **Bare column**: in SQLite, a column of a grouped query's result that is neither grouped on nor inside an aggregate.
- **Window function**: a function computed over a set of rows related to the current row and returned on every row.
- **Partition**: one of the groups into which `PARTITION BY` divides the rows of a window function.
- **Frame**: the rows of its partition that a window function reads for the current row.
- **Peers**: rows with the same values of all the window's `ORDER BY` expressions.

## Worked problems

The three problems prove the formulas the page uses for two levels of aggregation and for a median, and measure where the one-pass standard deviation fails. The block headed "Review pass" in `sql-aggregate-functions.py` checks each on SQLite 3.49.1, with exact rational arithmetic in Python where a decision depends on the last digit.

**Problem 1 (why the mean over readings differs from the mean over people).** The mean of the adults' person-level systolic pressures is 126.36 mm Hg and the mean of their 15,146 individual readings is 126.01. Derive the difference exactly from the numbers of readings.

*Approach.* Write $k_i$ for the number of readings of adult $i$ (1, 2 or 3), $m_i$ for the mean of those readings, and $N = 5{,}247$ for the number of adults. The person-weighted mean is $\bar{m} = \frac{1}{N}\sum_i m_i$. The readings of adult $i$ add up to $k_i m_i$, so the reading-weighted mean is

$$\bar{r} = \frac{\sum_i k_i m_i}{\sum_i k_i},$$

a weighted mean of the person means with weights $k_i$. The question is how weighting by $k_i$ moves it.

*Derivation.* Let $\bar{k} = \frac{1}{N}\sum_i k_i$ be the mean number of readings. Dividing the numerator and denominator of $\bar{r}$ by $N$ and subtracting $\bar{m}$,

$$\bar{r} - \bar{m} = \frac{\frac{1}{N}\sum_i k_i m_i - \bar{k}\,\bar{m}}{\bar{k}} = \frac{\operatorname{cov}(k, m)}{\bar{k}},$$

where $\operatorname{cov}(k, m) = \frac{1}{N}\sum_i (k_i - \bar{k})(m_i - \bar{m})$, by the identity $\frac{1}{N}\sum_i k_i m_i - \bar{k}\bar{m} = \operatorname{cov}(k, m)$ (proved in [[expectation-variance-and-covariance|Expectation, Variance and Covariance]] for random variables; the proof is the same for a finite population with equal weights $1/N$). Since $\bar{k} > 0$, the two means agree exactly when the number of readings has zero covariance with the person means, and the reading-weighted mean is lower exactly when that covariance is negative.

*Check.* The 78 adults with one reading have a mean of 134.82, the 439 with two 135.55, and the 4,730 with three 125.37, so people with more readings have lower pressures on average and the covariance is negative. Exactly, $\bar{k} = 15{,}146 / 5{,}247 = 2.8866$ and $\operatorname{cov}(k, m) = -1.0208$, so $\bar{r} - \bar{m} = -0.3536$, which is $126.01 - 126.36$ before rounding. The decomposition holds to the last digit in exact arithmetic. The same identity explains the mean over a join in [[sql-joins|Join Queries]], where readings joined to prescriptions weight each person by their number of readings times their number of matching prescriptions.

**Problem 2 (the median query is correct for odd and even counts).** Prove that `LIMIT 2 - n % 2 OFFSET (n - 1) / 2` on the $n \ge 1$ sorted non-NULL values selects the middle value when $n$ is odd and the two middle values when $n$ is even, so that their average is the median.

*Proof.* SQLite's integer division truncates toward zero, and $n \ge 1$, so $(n-1)/2$ is $\lfloor (n-1)/2 \rfloor$. Number the sorted values $x_{(1)} \le \cdots \le x_{(n)}$. Skipping $s$ values and keeping $\ell$ keeps $x_{(s+1)}, \ldots, x_{(s+\ell)}$. If $n = 2j + 1$ is odd, $s = j$ and $\ell = 2 - 1 = 1$, which keeps $x_{(j+1)}$, the middle value. If $n = 2j$ is even, $s = \lfloor (2j-1)/2 \rfloor = j - 1$ and $\ell = 2$, which keeps $x_{(j)}$ and $x_{(j+1)}$, the two middle values, and `AVG` returns their mean. Both cases match the definition of the median. Two details matter. The subqueries count with `COUNT(chol)`, which skips NULLs, so $n$ is the number of sorted values. And the inner query must filter out NULLs, because SQLite "considers NULL values to be smaller than any other values for sorting purposes" (SQLite, n.d.-e, §4), so unfiltered NULLs would come first and be counted among the skipped rows.

*Check.* The query agrees with Python's `statistics.median` on all 6,738 cholesterol values (176, an even count) and on three subsets chosen by person number: 3,360 values (176), 969 values (173, an odd count) and 72 values (178.5, where the two middle values differ).

**Problem 3 (when the one-pass standard deviation fails).** The one-pass numerator $\sum x_i^2 - (\sum x_i)^2/n$ subtracts two large, nearly equal numbers. How much precision does it lose on the cholesterol data when the mean is made large relative to the spread?

*Approach.* Add a constant $c$ to every value. The variance is unchanged in exact arithmetic, since every deviation from the mean is unchanged. In floating point, each term of the one-pass numerator grows like $n c^2$, while their difference stays near $(n-1)s^2 \approx 1.1 \times 10^7$. A double carries about 16 significant decimal digits, so once $n c^2$ exceeds about $10^{23}$, the rounding error of the sums is as large as the difference itself.

*Results.* The exact sample variance of the 6,738 values is 1,648.54 (standard deviation 40.60). The one-pass formula gives different answers on the two SQLite versions run for this page, SQLite 3.49.1 (Python 3.13.5) and SQLite 3.38.4 (the repository's Python 3.11 environment):

| Shift $c$ | One-pass variance, SQLite 3.49.1 | Standard deviation | One-pass variance, SQLite 3.38.4 |
|---|---|---|---|
| 0 | 1,648.54 | 40.60 | 1,648.54 |
| $10^6$ | 1,648.54 | 40.60 | 1,648.54 |
| $10^8$ | 1,648.86 | 40.61 | 1,645.21 |
| $10^9$ | 1,556.44 | 39.45 | 778.22 |
| $10^{10}$ | 0 | 0 | −79,689.91 |

The two versions add the same values differently. At the three largest shifts, the one-pass results of SQLite 3.49.1 equal exactly those computed from Python's `math.fsum`, which returns the correctly rounded sum, so on these values the only errors on that version are the rounding of each squared term and of the final arithmetic. At the same three shifts, the results of 3.38.4 equal exactly those of a plain left-to-right loop in Python, which rounds after every addition, so its error grows with the number of terms and is about ten times larger at $c = 10^8$ and $c = 10^9$. At $10^{10}$ it makes the variance negative, and `sqrt` of a negative number returns NULL. The change of summation lies somewhere between the two versions. SQLite's release history does not describe it; its entry for 3.43.1 (11 September 2023) fixes "a regression in the way that the sum(), avg(), and total() aggregate functions handle infinities" (SQLite, n.d.-h), which suggests, as the site's reading, that those functions changed shortly before, without saying how.

At $c = 10^{10}$ each sum in the numerator is about $6.7 \times 10^{23}$, and on 3.49.1 the two sums round to the same double, so the computed variance is exactly zero. The two-pass form, which subtracts the mean before squaring, gives 1,648.54 at every shift on SQLite 3.49.1. Shifted cholesterol is artificial, but the arithmetic is the same for real data with a large mean and a small spread, such as timestamps in seconds since 1970 (about $1.8 \times 10^9$) measured to the second. Computing the mean first and summing squared deviations from it avoids the cancellation in SQL as elsewhere.

## An aggregate is defined by the rows it counts

An aggregate returns a number for any set of rows, and the number answers the question only if the rows it counts, and the unit each row stands for, are the ones the question meant. In each case on this page where the choice was made two ways, the answer moved: dividing by rows instead of values took mean cholesterol from 179.89 to 163.03 mg/dL, zeros left as values took the mean diastolic reading from 69.68 to 68.31 mm Hg, weighting readings instead of people took mean systolic pressure from 126.36 to 126.01, prescriptions instead of people counted atorvastatin 594 times rather than 593, a NULL group kept by SQL and dropped by pandas gave eight education groups against seven, and a window frame that reads peers counted 144 where a running count expected 1. Two other wrong answers came from arithmetic rather than counting: integer division, which turned 0.1744 into 0, and the one-pass variance, which turned 1,648.54 into 0 at a shift of $10^{10}$ on SQLite 3.49.1.

[[sql-joins|Join Queries]] explains the joins that most queries here ran without comment: joins as filtered products, inner and outer joins, and the number of rows a join produces, which decides whether a mean computed over its result counts each person once or once per pill. [[sql-subqueries|Subqueries]] gives the derived tables and common table expressions that write a two-step aggregation, such as the view's, inside one query. [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]] does the same grouping in pandas and shows how age composition reverses a comparison between groups.

## In Python

```python
import sqlite3
import pandas as pd

con = sqlite3.connect("nhanes.db")
by_group = pd.read_sql("""
    SELECT p.sex, COUNT(*) AS adults, AVG(b.sbp) AS mean_sbp
    FROM person AS p JOIN person_bp AS b USING (seqn)
    WHERE p.age >= 18 AND b.sbp IS NOT NULL
    GROUP BY p.sex""", con)

# the same in pandas, from the rows
rows = pd.read_sql("""SELECT p.sex, b.sbp FROM person AS p JOIN person_bp AS b USING (seqn)
                      WHERE p.age >= 18 AND b.sbp IS NOT NULL""", con)
rows.groupby("sex").sbp.agg(["size", "mean"])
```

The first form moves two rows from the database; the second moves 5,247 and summarizes them in Python. Both give the same means. The numbers on this page are computed by `tools/experiments/data-science/sql-aggregate-functions.py` in the site's repository, and the figure by `tools/figures/sql-aggregate-functions.py`.

## References

- Centers for Medicare & Medicaid Services and National Center for Health Statistics (2024). *ICD-10-CM Official Guidelines for Coding and Reporting FY 2025*, Section I.C (chapter titles and code ranges). https://www.cms.gov/files/document/fy-2025-icd-10-cm-coding-guidelines.pdf
- Microsoft (n.d.-a). AVG (Transact-SQL). Accessed 24 December 2026. https://learn.microsoft.com/en-us/sql/t-sql/functions/avg-transact-sql
- Microsoft (n.d.-b). DATEDIFF (Transact-SQL). Accessed 24 December 2026. https://learn.microsoft.com/en-us/sql/t-sql/functions/datediff-transact-sql
- Microsoft (n.d.-c). GROUP BY (Transact-SQL). Accessed 24 December 2026. https://learn.microsoft.com/en-us/sql/t-sql/queries/select-group-by-transact-sql
- Microsoft (n.d.-d). LOG (Transact-SQL). Accessed 24 December 2026. https://learn.microsoft.com/en-us/sql/t-sql/functions/log-transact-sql
- Microsoft (n.d.-e). / (Division) (Transact-SQL). Accessed 24 December 2026. https://learn.microsoft.com/en-us/sql/t-sql/language-elements/divide-transact-sql
- MySQL (n.d.-a). Date and time functions. *MySQL 8.4 Reference Manual*. https://dev.mysql.com/doc/refman/8.4/en/date-and-time-functions.html
- MySQL (n.d.-b). MySQL handling of GROUP BY. *MySQL 8.4 Reference Manual*. https://dev.mysql.com/doc/refman/8.4/en/group-by-handling.html
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographic Variables and Sample Weights (DEMO_J) and Blood Pressure (BPX_J) data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- pandas development team (2026). pandas.DataFrame.groupby. *pandas 3.1.2 API reference*. Accessed 24 December 2026; the page's run used pandas 2.2.3, whose `dropna` default is the same. https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.groupby.html
- PostgreSQL Global Development Group (n.d.-a). Aggregate functions. *PostgreSQL documentation*, §9.22. PostgreSQL 19 edition, accessed 24 December 2026. https://www.postgresql.org/docs/current/functions-aggregate.html
- PostgreSQL Global Development Group (n.d.-b). SELECT. *PostgreSQL documentation*. PostgreSQL 19 edition, accessed 24 December 2026. https://www.postgresql.org/docs/current/sql-select.html
- PostgreSQL Global Development Group (n.d.-c). Date/time functions and operators. *PostgreSQL documentation*, §9.9. PostgreSQL 19 edition, accessed 24 December 2026. https://www.postgresql.org/docs/current/functions-datetime.html
- PostgreSQL Global Development Group (n.d.-d). Mathematical functions and operators. *PostgreSQL documentation*, §9.3. PostgreSQL 19 edition, accessed 24 December 2026. https://www.postgresql.org/docs/current/functions-math.html
- PostgreSQL Global Development Group (n.d.-e). Value expressions. *PostgreSQL documentation*, §4.2. PostgreSQL 19 edition, accessed 24 December 2026. https://www.postgresql.org/docs/current/sql-expressions.html
- Python Software Foundation (n.d.). Built-in functions. *Python 3.13 documentation*. Accessed 24 December 2026. https://docs.python.org/3.13/library/functions.html
- SQLite (n.d.-a). Built-in aggregate functions. Accessed 24 December 2026. https://sqlite.org/lang_aggfunc.html
- SQLite (n.d.-b). Quirks, caveats, and gotchas in SQLite. Accessed 24 December 2026. https://sqlite.org/quirks.html
- SQLite (n.d.-c). Release 3.39.0 on 2022-06-25. Accessed 24 December 2026. https://sqlite.org/releaselog/3_39_0.html
- SQLite (n.d.-d). Built-in mathematical SQL functions. Accessed 24 December 2026. https://sqlite.org/lang_mathfunc.html
- SQLite (n.d.-e). The SELECT statement. Accessed 24 December 2026. https://sqlite.org/lang_select.html
- SQLite (n.d.-f). Date and time functions. Accessed 24 December 2026. https://sqlite.org/lang_datefunc.html
- SQLite (n.d.-g). Window functions. Accessed 24 December 2026. https://sqlite.org/windowfunctions.html
- SQLite (n.d.-h). Release history. Accessed 24 December 2026. https://sqlite.org/changes.html
- SQLite (n.d.-i). Built-in scalar SQL functions. Accessed 24 December 2026. https://sqlite.org/lang_corefunc.html
- SQLite (n.d.-j). SQL language expressions. Accessed 24 December 2026. https://sqlite.org/lang_expr.html
- Wickham, H. (2011). The split-apply-combine strategy for data analysis. *Journal of Statistical Software*, 40(1), 1–29. https://doi.org/10.18637/jss.v040.i01
