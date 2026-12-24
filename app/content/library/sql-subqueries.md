---
title: Subqueries
summary: Queries inside queries, on NHANES 2017-2018 data in SQLite 3.49.1. Scalar subqueries, and SQLite's first-row rule when one matches 427 rows; IN and EXISTS as semi-joins, which count 1,210 statin users where an inner join returns 1,217 rows; NOT IN against NOT EXISTS when the subquery holds a NULL, 0 drugs against 475, with the exact condition under which they agree; correlated subqueries, their rewrites as a window function and a grouped join, and the NULL group key that separates them; derived tables and common table expressions; and recursive common table expressions, which restore an empty histogram bin and stop on a cycle with UNION but not with UNION ALL.
tags: data science, SQL, subqueries, correlated subquery, EXISTS, NOT EXISTS, NOT IN, common table expressions, WITH, recursive CTE, semi-join, anti-join, SQLite, NHANES
parent: databases
---

On the NHANES 2017-2018 database in SQLite 3.49.1, a scalar subquery that matches several rows yields its first row (one person number for 427 people aged 80); PostgreSQL's documentation makes this an error. `IN` and `EXISTS` are semi-joins: both count 1,210 statin users, where an inner join returns 1,217 rows and averages cholesterol over 1,093 rows instead of 1,088 people. Against a subquery holding a NULL, `NOT IN` finds 0 drugs that no child takes and `NOT EXISTS` 475; the page derives exactly when the two agree, which includes whenever neither side holds a NULL. A correlated subquery, a window function and a grouped join each count 2,368 adults above their sex-and-decade mean, but part when the group key can be NULL (2,159 against 2,284 by education). Recursive common table expressions generate rows no table stores, such as an empty histogram bin. Limits: other dialects are described from their documentation, not run; nothing was timed.

How many of the 5,247 adults aged 18 and over in the NHANES 2017-2018 survey who have a measured blood pressure are above the average? The question has two steps, compute the average and then compare each adult with it, and SQL lets the first step be written inside the second:

```sql
SELECT COUNT(*) AS above_mean
FROM adult_bp
WHERE sbp > (SELECT AVG(sbp) FROM adult_bp);     -- 2,247
```

The inner query returns the mean systolic pressure, 126.36 mm Hg, and the outer query counts the 2,247 adults above it. The view `adult_bp` has one row per person aged 18 or over with a systolic value: person number, sex, age and `sbp`, the mean of up to three systolic readings. It is built on the `person_bp` view of [[sql-aggregate-functions|Aggregate Functions]], which reduces the readings to one row per person, by the page's script:

```sql
CREATE VIEW adult_bp AS
SELECT p.seqn, p.sex, p.age, b.sbp
FROM person AS p JOIN person_bp AS b USING (seqn)
WHERE p.age >= 18 AND b.sbp IS NOT NULL;
```

A **subquery** is a `SELECT` statement in parentheses, used inside another statement wherever a value, a list of values or a table is expected. A query's result is itself a table ([[simple-sql-queries|Simple SQL Queries]]), so a subquery lets one question be answered in terms of another without a temporary table or a second program. The same question can usually be written several ways, with a subquery, a join or a window function, and on most rows the forms agree. Where they part, on rows that repeat, on NULLs and on empty results, a query can run without error and answer a different question from the one asked.

This page assumes [[simple-sql-queries|Simple SQL Queries]] for `WHERE` and three-valued logic, [[sql-operators-and-clauses|Special Operators and Clauses]] for `IN`, `NOT IN` with a literal list and the `LIKE` pattern for statins, [[sql-aggregate-functions|Aggregate Functions]] for `GROUP BY` and window functions, and [[sql-joins|Join Queries]] for inner and left joins and the definitions of semi- and anti-joins. It is the site's home for scalar subqueries, `EXISTS` and `NOT EXISTS`, the exact relation between `NOT IN` and `NOT EXISTS`, correlated subqueries and their rewrites, derived tables, and ordinary and recursive common table expressions. It follows the SQLite documentation of expressions (§8, §10 to §12) and of the `WITH` clause (§1 to §4), with PostgreSQL's documentation for the comparisons between dialects. Every count, mean and query result on the page, except those credited to [[sql-joins|Join Queries]], is computed and checked by `tools/experiments/data-science/sql-subqueries.py` on the NHANES 2017-2018 database that `sqldata.py` builds, run with Python 3.13.5, its SQLite 3.49.1 and pandas 2.2.3.

## Scalar subqueries: one value, or the first row

A **scalar subquery** returns one column and is used where a single value is expected: in `WHERE`, as in the count of adults above the mean, or in the `SELECT` list, where it adds the same value to every row.

```sql
SELECT seqn, sbp, sbp - (SELECT AVG(sbp) FROM adult_bp) AS above_mean
FROM adult_bp;
```

The first adult in person-number order, person 93705, has a mean systolic pressure of 202 mm Hg, 75.64 above the mean. Because this subquery does not refer to the outer query, its value is the same for every row, and the SQLite documentation states that such an uncorrelated subquery "is evaluated only once and the result reused as necessary" (SQLite, n.d.-a, §12). It can be read by running it alone and substituting its result into the outer query.

What happens when a scalar subquery does not return exactly one row differs between databases. With no rows, the value is NULL in SQLite (`SELECT (SELECT seqn FROM person WHERE age = 200)` gives NULL) and in PostgreSQL, whose documentation says that "the scalar result is taken to be null" (PostgreSQL Global Development Group, n.d.-a, §4.2.11). With more than one row, PostgreSQL's documentation states that "It is an error to use a query that returns more than one row or more than one column as a scalar subquery" (n.d.-a, §4.2.11). SQLite's documentation states instead that "The value of a subquery expression is the first row of the result from the enclosed SELECT statement" (SQLite, n.d.-a, §11). So in SQLite 3.49.1

```sql
SELECT (SELECT seqn FROM person WHERE age = 80);   -- 93768
```

returns one person number although 427 people are aged 80. The plan reads `SCAN person`, a full scan of a table stored in person-number order, so here the first row is the lowest person number aged 80, 93768; without an `ORDER BY` SQLite promises no order, and nothing in the query asks for that person. SQLite does apply the other half of PostgreSQL's rule: a scalar subquery with two columns, `SELECT (SELECT seqn, age FROM person WHERE age = 80)`, fails with the error "sub-select returns 2 columns - expected 1" (run on SQLite 3.49.1). A lookup by a key that turns out not to be unique therefore gives an answer in SQLite that PostgreSQL's documentation would make an error. Aggregating inside the subquery (`MAX`, `COUNT`) or filtering on a primary key makes a single row certain.

## IN and EXISTS: semi-joins

### A list of values after IN

A subquery that returns many rows of one column can follow `IN`, and the outer row is kept if its value is among them. The people taking a statin:

```sql
SELECT COUNT(*) FROM person
WHERE seqn IN (SELECT p.seqn
               FROM prescription AS p JOIN drug AS d USING (drug_id)
               WHERE d.name LIKE '%STATIN' AND d.name <> 'NYSTATIN');   -- 1,210
```

The name pattern, and the exclusion of nystatin, an antifungal whose name also ends in "statin", are explained in [[sql-operators-and-clauses|Special Operators and Clauses]]. The subquery returns the person number of each of the 1,217 statin prescriptions; the outer query keeps each person once, however often their number appears in the list, and counts 1,210.

### EXISTS: is there a matching row

`EXISTS (subquery)` is true when the subquery returns at least one row. The SQLite documentation states that the number of columns and "the specific values returned have no effect on the results of the EXISTS operator" (SQLite, n.d.-a, §10), so the subquery is commonly written `SELECT 1`. The statin question in this form:

```sql
SELECT COUNT(*) FROM person AS pe
WHERE EXISTS (SELECT 1
              FROM prescription AS p JOIN drug AS d USING (drug_id)
              WHERE p.seqn = pe.seqn
                AND d.name LIKE '%STATIN' AND d.name <> 'NYSTATIN');   -- 1,210
```

The subquery refers to `pe.seqn`, a column of the outer query, so it is a correlated subquery and its result depends on the person being tested. `IN` asks whether a value is in a list; `EXISTS` asks whether a matching row exists. Both give 1,210 here, but SQLite 3.49.1 plans them differently. For `IN` the plan reads `LIST SUBQUERY`, then `SEARCH person USING INTEGER PRIMARY KEY`: the subquery is evaluated once into a list of person numbers, and SQLite then looks up each number in the list in `person` by its key. (The plan also lists `CREATE BLOOM FILTER`, a structure the planner has used since version 3.38.0 "to speed up large analytic queries" (SQLite, 2022); in this query's bytecode it is filled but never consulted.) For `EXISTS` the plan reads `SCAN pe` and `CORRELATED SCALAR SUBQUERY`: the subquery is evaluated again for each person. Which plan is faster was not measured here, and other databases' planners were not examined.

### Semi-joins against inner joins

Both forms are **semi-joins**, which keep the rows of the outer table that have a match in another table, each at most once ([[sql-joins|Join Queries]] defines them). An inner join is not a semi-join: it returns a row for every match.

| Query | Result |
|---|---|
| `IN (subquery)` | 1,210 people |
| `EXISTS (subquery)` | 1,210 people |
| `JOIN`, `COUNT(*)` | 1,217 rows |
| `JOIN`, `COUNT(DISTINCT pe.seqn)` | 1,210 people |

Seven people report two statin prescriptions each, and the join repeats them, adding seven rows. For a count the repair is `DISTINCT`, but for anything averaged over the joined rows the repeated people weigh twice. The mean total cholesterol of statin users with a cholesterol result is 169.50 mg/dL over 1,088 people when the users are selected with `IN`, and 169.41 over 1,093 rows when they are joined, a difference of less than 0.1 mg/dL here. [[sql-joins|Join Queries]] shows the same repetition raise a mean systolic pressure from 136.47 to 137.69 mm Hg. When the question is whether a match exists, a semi-join states it exactly.

### Rewriting a subquery as a join

A subquery can often be rewritten as a join. The steps are to move the subquery's tables into the outer `FROM` clause, turn the link between the two queries into a join condition, move the subquery's other conditions into `WHERE`, and add `DISTINCT` if the join can repeat outer rows. The table above shows why the last step is the one that matters, and why it has to come before any average: without it the count is wrong; `COUNT(DISTINCT pe.seqn)` repairs the count, but an average over the joined rows still uses 1,093 rows instead of 1,088 people, so the rows must be made distinct per person before the average is taken, or the semi-join kept. A negated test (`NOT EXISTS`) has no inner-join form at all, since an inner join keeps matches and the test asks for their absence; a left join with an `IS NULL` test takes its place ([[sql-joins|Join Queries]]).

Planners also rewrite subqueries themselves. SQLite flattens a subquery in the `FROM` clause into the outer query when a long list of conditions holds. Its documentation says that "flattening rules are subtle and complex", that over-aggressive flattening has caused bugs, and that "performance of complex queries and/or queries involving views tends to suffer if query flattening is more conservative" (SQLite, n.d.-c, §11). Because the rewritten and original forms can differ on repeated rows, as here, and on NULLs, as the next sections show, a hand rewrite is checked against the original on the cases where they can part, and `EXPLAIN QUERY PLAN` shows what the planner chose.

## NOT IN and NOT EXISTS when the subquery returns a NULL

`NOT IN` and `NOT EXISTS` both express an **anti-join**, the rows of one table with no match in another, and they part company when the subquery returns a NULL. The question: how many of the 666 drugs in the `drug` table does no child take? The 1,082 prescriptions reported for people under 18 include 23 recorded only as an unknown, refused or don't-know code, whose `drug_id` is NULL.

```sql
SELECT COUNT(*) FROM drug
WHERE drug_id NOT IN (SELECT p.drug_id
                      FROM prescription AS p JOIN person AS pe USING (seqn)
                      WHERE pe.age < 18);                                     -- 0

SELECT COUNT(*) FROM drug AS d
WHERE NOT EXISTS (SELECT 1
                  FROM prescription AS p JOIN person AS pe USING (seqn)
                  WHERE pe.age < 18 AND p.drug_id = d.drug_id);              -- 475
```

The `NOT EXISTS` query finds 475 drugs that no child takes, which with the 191 that some child takes accounts for all 666. The `NOT IN` query finds none. For a drug that no child takes, `drug_id NOT IN (list)` means `drug_id <> x` for every `x` in the list, joined by `AND`. One of those `x` is NULL, so one term is unknown and none is false, the whole condition is unknown rather than true, and the drug is dropped. The SQLite documentation's table of `IN` results gives exactly this: when the right operand contains a NULL and the left value is not found, both `IN` and `NOT IN` are NULL (SQLite, n.d.-a, §8). PostgreSQL's documentation states the same rule for `NOT IN` with a subquery (PostgreSQL Global Development Group, n.d.-d, §9.25.3). [[sql-operators-and-clauses|Special Operators and Clauses]] shows the effect with a literal list.

The query does not look dangerous, the NULLs are not visible in it, and the answer, zero, is plausible enough to pass a quick check. Adding `AND p.drug_id IS NOT NULL` to the subquery repairs it and gives 475. `NOT EXISTS` needs no repair, because it tests whether a matching row exists, and a comparison with NULL is never true, so a NULL never counts as a match. A left join with an `IS NULL` test, shown in [[sql-joins|Join Queries]], behaves the same way. How often this hazard arises in real query code was not measured; a check that flags every `NOT IN (subquery)` over a column that is not declared `NOT NULL` would find the candidates, and Problem 1 below gives the exact condition under which the two forms agree.

## Correlated subqueries and their rewrites

A subquery that refers to a column of the outer query is **correlated**: its result depends on the outer row, and the SQLite documentation states that "A correlated subquery is reevaluated each time its result is required" (SQLite, n.d.-a, §12). Comparing each adult's systolic pressure with the mean for adults of the same sex and decade of age:

```sql
SELECT COUNT(*) AS above_group_mean
FROM adult_bp AS a
WHERE a.sbp > (SELECT AVG(b.sbp)
               FROM adult_bp AS b
               WHERE b.sex = a.sex AND b.age / 10 = a.age / 10);   -- 2,368
```

The aliases carry the meaning: `a` is the outer adult and `b` ranges over the adults in the subquery. SQLite resolves an unqualified column name in the subquery to the subquery's own table, so without the aliases `sex = sex` compares each inner row with itself, the condition is always true, every adult is compared with the overall mean, and the count is 2,247 instead of 2,368 (run on SQLite 3.49.1). Read literally, the query computes a group mean 5,247 times, once per adult, although there are only 16 groups. SQLite 3.49.1's plan labels the subquery `CORRELATED SCALAR SUBQUERY`.

Two rewrites compute each group mean once. A window function places the group mean on every row ([[sql-aggregate-functions|Aggregate Functions]]):

```sql
SELECT COUNT(*) FROM (
  SELECT sbp, AVG(sbp) OVER (PARTITION BY sex, age / 10) AS m FROM adult_bp)
WHERE sbp > m;                                                      -- 2,368
```

A join to a grouped table, written as a subquery in `FROM`, does the same in SQL without window functions:

```sql
SELECT COUNT(*)
FROM adult_bp AS a
JOIN (SELECT sex, age / 10 AS decade, AVG(sbp) AS m
      FROM adult_bp GROUP BY sex, decade) AS g
  ON g.sex = a.sex AND g.decade = a.age / 10
WHERE a.sbp > g.m;                                                  -- 2,368
```

All three return 2,368, because sex and decade are never NULL. The correlated form reads most like the question. The other two compute 16 group means where the correlated form, read literally, computes 5,247; no timing was taken, so how much the difference costs in SQLite, and how it grows with the table, is not measured here. The three forms are not equivalent in general: they form groups differently when the grouping key can be NULL, and Problem 2 below finds a key for which they disagree.

A correlated scalar subquery in the `SELECT` list is also a way to attach a count to each row:

```sql
SELECT pe.seqn, pe.age,
       (SELECT COUNT(*) FROM prescription AS p WHERE p.seqn = pe.seqn) AS medicines
FROM person AS pe;
```

It gives 3 for person 93705 and 0 for person 93703, a child of 2 with no prescriptions, where an inner join to `prescription` would drop the child.

## Derived tables: subqueries in FROM

A subquery in the `FROM` clause produces a table for the outer query to read, called a **derived table**. It is one way to aggregate in two steps, first to one row per person and then across people:

```sql
SELECT sex, COUNT(*) AS adults, ROUND(AVG(sbp), 2) AS mean_sbp
FROM (SELECT p.seqn, p.sex, AVG(r.sbp) AS sbp
      FROM person AS p JOIN bp_reading AS r USING (seqn)
      WHERE p.age >= 18 AND r.reading <= 3
      GROUP BY p.seqn, p.sex) AS per_person
GROUP BY sex;
```

This gives 125.37 mm Hg for 2,700 women and 127.41 for 2,547 men, the person-weighted means of [[sql-aggregate-functions|Aggregate Functions]], without a stored view. Whether the derived table needs a name differs by dialect. PostgreSQL's documentation states that "According to the SQL standard, a sub-SELECT in the FROM list must have an alias" (PostgreSQL Global Development Group, n.d.-b, Compatibility), and that PostgreSQL allows it to be omitted, a change made in version 16 (n.d.-c, General Queries). MySQL requires the name (MySQL, n.d.), and SQL Server's documentation of the `FROM` clause calls the alias of a derived table "the required table_alias" (Microsoft, n.d., Arguments). SQLite 3.49.1 runs `SELECT COUNT(*) FROM (SELECT seqn FROM person)` without one. Naming it costs nothing and keeps the query portable.

## Common table expressions

Nested derived tables are read from the inside out, which becomes hard after two levels. A **common table expression** (CTE) names a subquery before the main query, with `WITH`, and the main query then uses the name like a table. The SQLite documentation describes CTEs as acting "like temporary views that exist only for the duration of a single SQL statement" (SQLite, n.d.-b, §1). Several can be defined in one `WITH`, and later ones can use earlier ones:

```sql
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
GROUP BY group_;
```

The query compares adults aged 40 and over who have a blood pressure reading, by whether they take a statin:

| group_ | adults | mean_sbp | mean_chol |
|---|---|---|---|
| no statin | 2,411 | 131.19 | 202.02 |
| statin | 1,091 | 134.12 | 169.14 |

The query reads top to bottom: define each person's blood pressure, define who takes a statin, then compare. In this group, the mean total cholesterol of statin users is 33 mg/dL lower and their mean systolic pressure 3 mm Hg higher than those of non-users (unweighted means over the people with each value: 1,037 statin users and 2,267 non-users have a cholesterol result). Neither difference measures the drug's effect. Statin users are older, 66.9 years on average against 58.0, and a person is given a statin for a reason that may itself involve their cholesterol, so the groups differ in more than the drug. [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]] discusses grouped comparisons of this kind, and [[confounding-and-causal-diagrams|Confounding and Causal Diagrams]] treats them formally.

CTEs are mainly a tool for readability. In SQLite the planner decides whether to compute a CTE once into a temporary table or to merge it into the main query; since version 3.35.0 it accepts `AS MATERIALIZED` and `AS NOT MATERIALIZED`, which its documentation calls "non-binding hints" copied from PostgreSQL, and it recommends using neither without "a compelling reason" (SQLite, n.d.-b, §4).

## Recursive common table expressions

A CTE declared with `WITH RECURSIVE` may refer to itself, which lets a query generate rows that are not stored anywhere and walk trees and graphs, which the SQLite documentation calls "a capability that is not otherwise available in the SQL language" (SQLite, n.d.-b, §1). The simplest example counts:

```sql
WITH RECURSIVE n(i) AS (
    SELECT 1                              -- initial row
    UNION ALL
    SELECT i + 1 FROM n WHERE i < 5       -- recursive step
)
SELECT i, i * i AS square FROM n;
```

It returns the integers 1 to 5 and their squares. The body is a compound select: an initial select that produces the starting rows, then `UNION ALL` or `UNION`, then a recursive select whose `FROM` clause names the CTE exactly once and which may not use aggregate or window functions (SQLite, n.d.-b, §3). SQLite evaluates it with a queue. It runs the initial select and adds its rows to the queue; then, while the queue is not empty, it takes one row out, adds it to the result, and runs the recursive select as if that row were the whole table, adding what it returns to the queue (SQLite, n.d.-b, §3). The `WHERE i < 5` is what empties the queue: the row 5 produces nothing. A recursion with no such condition continues until a `LIMIT` stops it, and the documentation calls a `LIMIT` "good practice" as a safety where an upper bound on the result is known (§3.1).

### Generating the bins of a histogram

A histogram of adult BMI in bins five units wide, computed with `GROUP BY`, has a row only for the bins that contain someone:

```sql
SELECT CAST(bmi / 5 AS INTEGER) * 5 AS lower, COUNT(*) AS adults
FROM exam JOIN person USING (seqn)
WHERE age >= 20 AND bmi IS NOT NULL
GROUP BY lower;
```

The result has 15 rows and jumps from the bin starting at 70 to the one starting at 80: no adult has a BMI from 75 to 80, so that bin is not in the output, and a chart drawn from it would silently close the gap. Generating the 16 bins first and joining the data to them puts the empty bin back:

```sql
WITH RECURSIVE bins(lower) AS (
    SELECT 10
    UNION ALL
    SELECT lower + 5 FROM bins WHERE lower < 85
)
SELECT b.lower, b.lower + 5 AS upper, COUNT(e.seqn) AS adults
FROM bins AS b
LEFT JOIN (SELECT e.seqn, e.bmi
           FROM exam AS e JOIN person AS p USING (seqn)
           WHERE p.age >= 20) AS e
  ON e.bmi >= b.lower AND e.bmi < b.lower + 5
GROUP BY b.lower;
```

The adults aged 20 and over with a BMI, by bin:

| lower | upper | adults |
|---|---|---|
| 10 | 15 | 3 |
| 15 | 20 | 233 |
| 20 | 25 | 1,101 |
| 25 | 30 | 1,667 |
| 30 | 35 | 1,132 |
| 35 | 40 | 569 |
| 40 | 45 | 277 |
| 45 | 50 | 101 |
| 50 | 55 | 50 |
| 55 | 60 | 22 |
| 60 | 65 | 12 |
| 65 | 70 | 5 |
| 70 | 75 | 1 |
| 75 | 80 | 0 |
| 80 | 85 | 1 |
| 85 | 90 | 1 |

`COUNT(e.seqn)` rather than `COUNT(*)` is what makes the empty bin 0 instead of 1: the left join produces one row for the empty bin with NULLs on the data side, and `COUNT` of a column skips them. The same pattern, a generated series left-joined to the data, fills missing dates in a time series and missing categories in a report. PostgreSQL has a built-in set-returning function, `generate_series`, for the purpose (PostgreSQL Global Development Group, n.d.-e, §9.27). SQLite's `generate_series` is a loadable extension compiled into its command-line shell (SQLite, n.d.-d, §1), and the SQLite in Python 3.13.5's `sqlite3` module answers `SELECT value FROM generate_series(1, 3)` with "no such table: generate_series". The documentation gives a recursive CTE equivalent to it for positive steps, which "works without having to load an extension", while the extension "is easier to program and faster" (SQLite, n.d.-d, §1.1).

### Hierarchies and graphs

The other classic use is hierarchies: an employee table whose rows point to their managers, a parts list in which parts contain parts. Codd's own example of a relation with two columns drawn from the same domain was such a table, `component`, with columns part, part and quantity, in which one part is an immediate component of another, "a relation which plays a critical role in the parts explosion problem" (Codd, 1970, §1.3, Figure 2, p. 379). A recursive CTE starts from one part and repeatedly joins the table to the rows found so far, listing every component at every level. The SQLite documentation works through such queries on an organization chart and a family tree (SQLite, n.d.-b, §3.2), and on a graph that may contain cycles, where it uses `UNION` instead of `UNION ALL` "to prevent the recursion from entering an infinite loop" (§3.3). Problem 3 below shows why that works and when it does not.

## Terms used on this page

- **Subquery:** a `SELECT` statement in parentheses inside another statement.
- **Scalar subquery:** a subquery of one column used as a single value; in SQLite its value is the first row, or NULL if there is none.
- **Correlated subquery:** a subquery that refers to a column of the outer query, so its result depends on the outer row; an uncorrelated subquery does not.
- **Semi-join:** the rows of one table that have at least one match in another, each kept once; written with `IN` or `EXISTS`.
- **Anti-join:** the rows of one table that have no match in another; written with `NOT EXISTS`, a left join and `IS NULL`, or, when no NULL can occur, `NOT IN`.
- **Derived table:** a subquery in the `FROM` clause, read by the outer query as a table.
- **Common table expression (CTE):** a subquery named in a `WITH` clause before the main query.
- **Recursive CTE:** a CTE whose recursive select refers to the CTE itself, evaluated from a queue until the queue is empty or a `LIMIT` is reached.
- **Flattening:** rewriting a subquery in `FROM` into its outer query, by hand or by the planner.

## Worked problems

The three problems state exactly when forms that the sections above use interchangeably are interchangeable, and what a recursive query computes. The review-pass and fix-round blocks of `sql-subqueries.py` check the numbers of each on SQLite 3.49.1.

**Problem 1 (when `NOT IN` and `NOT EXISTS` agree).** On the drugs that no child takes, `NOT IN` returned 0 drugs where `NOT EXISTS` returned 475. Characterize exactly when the two forms of an anti-join keep the same rows.

*Approach.* Write the subquery's values for a given outer row as a list $S$ and the outer value as $x$. We work out the truth value of each form from the three-valued logic of [[simple-sql-queries|Simple SQL Queries]]. `x NOT IN S` means $x \ne s$ for every $s$ in $S$, joined by `AND`. `NOT EXISTS` with the correlation `s = x` is true when the comparison $s = x$ is true for no element of $S$.

*Cases.* If $S$ is empty, the conjunction has no terms and is true, so `NOT IN` keeps every row, even one with $x$ NULL, and `NOT EXISTS` finds no element and keeps every row too. Otherwise:

- If $x$ equals some element, one term is false, so `NOT IN` is false, and `NOT EXISTS` finds the match and is false. They agree.
- If $x$ is not NULL, equals no element, and $S$ has no NULL, every term is true, and both forms are true. They agree.
- If $x$ is not NULL, equals no element, and $S$ contains a NULL, the term $x \ne \text{NULL}$ is unknown and no term is false, so `NOT IN` is unknown and drops the row, while `NOT EXISTS` finds no element equal to $x$ and keeps it.
- If $x$ is NULL, every term is unknown, so `NOT IN` drops the row, while `NOT EXISTS` finds no element with $s = x$ true and keeps it.

The two forms therefore disagree on a row exactly when $S$ is not empty and either the outer value is NULL (fourth case) or the outer value is not NULL, is not found and $S$ contains a NULL (third case). They keep the same rows exactly when, for every outer row, $S$ is empty, or $x$ is not NULL and either $x$ is found in $S$ or $S$ contains no NULL. In particular they agree whenever the outer column and the subquery's column are both declared `NOT NULL`.

*Checks.* The drug example is the third case: the children's prescriptions include 23 with a NULL `drug_id`, and `NOT IN` keeps no drug; adding `p.drug_id IS NOT NULL` gives the 475 of `NOT EXISTS`. The fourth case appears when the roles are reversed, with a list that contains no NULL at all. Counting prescriptions that are not for a statin, `NOT IN` the list of statin identifiers gives 13,083 and `NOT EXISTS` gives 13,217. The difference is the 134 prescriptions whose own `drug_id` is NULL, which are not statin prescriptions but for which `NOT IN` returns unknown. The empty case holds too: `NOT IN` an empty subquery keeps all 14,434 prescriptions, the 134 with NULL included, and SQLite evaluates `NULL NOT IN (SELECT 1 WHERE 0)` as true, as its table of `IN` results states (SQLite, n.d.-a, §8).

**Problem 2 (when the rewrites of a correlated subquery are not equivalent).** The correlated subquery comparing each adult with the mean of their sex and decade, its window-function rewrite and its grouped join all returned 2,368. Find a grouping for which they differ, and explain the difference.

*Approach.* The three forms compute the same group mean for each row only if they form the same groups. The correlated subquery and the join form a group with the condition `b.key = a.key`; the window function forms groups with `PARTITION BY key`. These treat NULL differently: equality with NULL is never true, but `PARTITION BY`, like `GROUP BY`, puts all NULL keys in one group. Sex and decade are never NULL, so the sex-and-decade example could not show the difference. Education can: in this database it is NULL for all 251 adults aged 18 and 19 in `adult_bp`, 128 aged 18 and 123 aged 19, and for no older adult. The database loads NHANES's adult education variable, DMDEDUC2, which covers ages 20 and over; the answers of people aged 6 to 19 are in a separate variable, DMDEDUC3, that the database does not load (National Center for Health Statistics, 2020).

*Results.* Comparing each adult's systolic pressure with the mean for their education level, the window function counts 2,284 adults above their group's mean, and the correlated subquery and the grouped join each count 2,159. The 251 adults with NULL education account for the difference. For each of them the correlated subquery averages over the rows with `b.education = NULL`, which is no row, so its mean is NULL and the comparison unknown; the join to the grouped table finds no group row to match. The window function puts them in a group of their own, and 125 of them are above that group's mean: $2{,}159 + 125 = 2{,}284$. Writing the correlation with SQLite's `IS`, `b.education IS a.education`, which treats two NULLs as equal, makes the correlated subquery agree with the window function. Which answer is right depends on whether the people without an education value should be compared with each other; the rewrite changed the question without any warning.

**Problem 3 (what a recursive query computes, and why it stops).** Prove that the counting query returns exactly the integers 1 to 5, and explain why a recursion over a cycle stops with `UNION` and not with `UNION ALL`.

*Proof for the counting query.* SQLite's evaluation keeps a queue: the initial select puts the row 1 in it; then, while the queue is not empty, one row is removed and added to the result, and the recursive select is run on that row alone, its results added to the queue (SQLite, n.d.-b, §3). The recursive select on a row $i$ produces $i + 1$ if $i < 5$ and nothing otherwise. By induction on $i$, the row $i$ is removed at the $i$-th step for $i = 1, \dots, 5$ and the queue then holds only $i + 1$ if $i < 5$; when 5 is removed it adds nothing, the queue is empty and the evaluation stops. So the rows are 1, 2, 3, 4, 5, once each. They are also the smallest set that contains 1 and contains $i + 1$ whenever it contains some $i < 5$.

*Cycles.* A recursive step `SELECT i % 5 + 1 FROM n` maps 1 to 2, 2 to 3 and so on, and 5 back to 1, a cycle. With `UNION ALL` every produced row joins the queue, so the queue never empties and a `LIMIT` has to stop it: `LIMIT 12` returns 1 to 5, 1 to 5, 1, 2. With `UNION`, SQLite adds a row to the queue only if no identical row has been added before (SQLite, n.d.-b, §3). The rows are drawn from a finite set, here five values, so at most five rows are ever added, and the evaluation stops after producing 1 to 5 once. The bin generator of the histogram, which steps from 10 by 5 while below 85, produces 16 rows and stops for the same reason as the counting query.

`UNION` stops a cycle only because rows repeat exactly. A recursion that also carries a depth or path column never repeats a row: with a second column `d` counting the steps, `UNION` with `LIMIT 12` returns 12 rows, and with the condition `WHERE d < 9` in place of the limit it returns 10 rows, the values 1 to 5 twice each (run on SQLite 3.49.1). Recursion over a graph that may contain cycles, such as a parts list with an error that makes a part contain itself, therefore uses `UNION` over rows that repeat when a node is revisited, or a depth condition or `LIMIT` that ends it. `UNION` has a cost: SQLite must keep every row generated so far to check for duplicates, and its documentation advises `UNION ALL` "when feasible" for that reason (SQLite, n.d.-b, §3.1).

## Where equivalent-looking queries part: extra rows, NULLs and missing rows

A subquery lets SQL answer one question in terms of another, and most questions have several formulations that agree on ordinary rows. Each pair of formulations meant to be equivalent that the page found disagreeing on this database parted at one of three kinds of row. Extra rows: a join counts seven statin users twice where a semi-join counts each once, and a recursion over a cycle with `UNION ALL` repeats rows until a `LIMIT` ends it; and across dialects, a scalar subquery matching 427 people yields the first row in SQLite where PostgreSQL's documentation makes it an error. NULLs: 23 NULLs among the children's prescriptions turn 475 drugs into 0 under `NOT IN`, a NULL education key splits the correlated subquery and the grouped join from the window function, and `COUNT(*)` counts the NULL-padded row of the empty BMI bin as 1. Missing rows: `GROUP BY` returns no row for that bin, so a list of the bins joined to the data restores it. Where two forms agreed, as on the sex-and-decade means, the data held no NULL key and no repeated row that would separate them. A rewrite that agrees on ordinary rows has therefore not yet been tested where these forms parted; the three problems above test `NOT IN`, the correlated rewrites and recursion on exactly those cases.

[[sql-queries-in-python|Queries in Python]] moves these queries into programs: the interface that database drivers share, parameters that keep data out of the SQL text, reading results into pandas, and transactions. [[sql-joins|Join Queries]] is the home of the joins that the semi- and anti-joins here are compared with, and of the row count that explains why an inner join repeats people.

## In Python

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(DB)     # DB: the file that sqldata.build() writes
drugs_no_child_takes = pd.read_sql("""
    SELECT d.name FROM drug AS d
    WHERE NOT EXISTS (SELECT 1 FROM prescription AS p JOIN person AS pe USING (seqn)
                      WHERE pe.age < 18 AND p.drug_id = d.drug_id)
    ORDER BY d.name""", con)
len(drugs_no_child_takes)     # 475

# the anti-join in pandas
child_drugs = pd.read_sql("""SELECT p.drug_id FROM prescription AS p
                             JOIN person AS pe USING (seqn) WHERE pe.age < 18""", con)
drug = pd.read_sql("SELECT * FROM drug", con)
(~drug.drug_id.isin(child_drugs.drug_id)).sum()   # 475
```

In pandas 2.2.3, `isin` returns true or false for every row and never an unknown value, so a missing value in the list cannot make a comparison unknown. The 23 missing `drug_id` values among the children's prescriptions can match only a missing value in the column, and the `drug` table has none, so the negated `isin` behaves like `NOT EXISTS`, not like SQL's `NOT IN`, and gives 475 (run with Python 3.13.5).

## References

- Codd, E. F. (1970). A relational model of data for large shared data banks. *Communications of the ACM*, 13(6), 377–387. https://doi.org/10.1145/362384.362685
- Microsoft (n.d.). FROM clause plus JOIN, APPLY, PIVOT (Transact-SQL). https://learn.microsoft.com/en-us/sql/t-sql/queries/from-transact-sql Accessed 24 December 2026.
- MySQL (n.d.). Derived tables. *MySQL 8.4 Reference Manual*. https://dev.mysql.com/doc/refman/8.4/en/derived-tables.html
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Demographic Variables and Sample Weights (DEMO_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DEMO_J.htm Accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-a). Value expressions. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/sql-expressions.html PostgreSQL 19 documentation, accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-b). SELECT. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/sql-select.html PostgreSQL 19 documentation, accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-c). PostgreSQL 16 release notes. https://www.postgresql.org/docs/release/16.0/ Accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-d). Subquery expressions. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/functions-subquery.html PostgreSQL 19 documentation, accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-e). Set returning functions. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/functions-srf.html PostgreSQL 19 documentation, accessed 24 December 2026.
- SQLite (2022). Release 3.38.0 on 2022-02-22. https://sqlite.org/releaselog/3_38_0.html
- SQLite (n.d.-a). SQL language expressions. https://sqlite.org/lang_expr.html Accessed 24 December 2026.
- SQLite (n.d.-b). The WITH clause. https://sqlite.org/lang_with.html Page dated 12 May 2025, accessed 24 December 2026.
- SQLite (n.d.-c). The SQLite query optimizer overview. https://sqlite.org/optoverview.html Page dated 31 May 2025, accessed 24 December 2026.
- SQLite (n.d.-d). The generate_series table-valued function. https://sqlite.org/series.html Accessed 24 December 2026.
