---
title: Join Queries
summary: Combining tables in SQL, on the NHANES 2017-2018 database in SQLite 3.49.1. Joins as filtered Cartesian products, from Codd's natural join to inner joins, USING and NATURAL JOIN; LEFT, RIGHT and FULL joins on a smoking questionnaire and a laboratory table sharing 6,401 people; FULL JOIN before SQLite 3.39.0 and its emulation; ON against WHERE in an outer join, 5,265 rows against 518; self-, anti- and band joins; the row count of a join, which raises a mean systolic pressure from 136.47 to 137.69 mm Hg; and how SQLite orders a join. Worked problems prove the row count, the emulation and the ON-WHERE rule.
tags: data science, SQL, joins, inner join, outer join, full outer join, self-join, anti-join, non-equijoin, join cardinality, relational model, SQLite, NHANES
parent: databases
---

A join is a Cartesian product filtered by a condition. An inner join on equal keys returns $\sum_k m_k n_k$ rows, $m_k$ and $n_k$ counting the key value $k$ in each table (proved), so a key unique on one side cannot multiply rows. Outer joins pad unmatched rows with NULLs after `ON` and before `WHERE`, so a `WHERE` condition that is never true on the right-hand table's NULLs makes a left join an inner one. On the NHANES 2017-2018 database in SQLite 3.49.1, such a condition kept 518 of 5,265 examined adults aged 20 and over, and joining blood pressure readings to hypertension prescriptions gave a mean systolic pressure of 137.69 mm Hg over 6,490 rows, against 136.47 for the 1,497 people counted once. `EXISTS`, or reducing every table to one row per person before joining, avoids this. Limits: other engines from documentation, not runs; plans are SQLite 3.49.1's; means are unweighted.

Suppose we want the mean blood pressure of people who take a medicine for high blood pressure. In the NHANES database the answer is spread over three tables: the readings in `bp_reading`, the medicines in `prescription`, and the reasons given for each medicine in `rx_reason`, where the code `I10` stands for essential (primary) hypertension. A first attempt joins them, keeping each person's first three readings:

```sql
SELECT COUNT(*) AS rows_, COUNT(DISTINCT r.seqn) AS people, AVG(r.sbp) AS mean_sbp
FROM bp_reading AS r
JOIN prescription AS p ON p.seqn = r.seqn
JOIN rx_reason AS x ON x.rx_id = p.rx_id
WHERE x.icd10 = 'I10' AND r.reading <= 3;
```

It returns a mean systolic pressure of 137.69 mm Hg, computed from 6,490 rows that describe 1,497 people. Each person appears once for every pairing of one of their readings with one of their prescriptions given for hypertension, so someone with three readings and four such prescriptions counts twelve times. The mean of the 1,497 people, each counted once, is 136.47. The query is valid, runs without error, and answers a different question from the one asked.

A **join** combines two tables into one result by pairing rows of the first with rows of the second that satisfy a condition, most often that a key in one equals a key in the other. A relational database keeps each kind of fact in its own table, as [[relational-databases|Relational Databases]] shows for the prescription file, so any question that spans two kinds of fact needs a join. The result has its own **grain**, what one of its rows stands for: here one row per pairing of a reading with a prescription. Whether an average or a count over the result means what was intended depends on whether that grain is the grain of the question.

This article assumes [[relational-databases|Relational Databases]] for keys and [[simple-sql-queries|Simple SQL Queries]] for `SELECT`, `WHERE`, NULL and three-valued logic, and uses the `person_bp` view of [[sql-aggregate-functions|Aggregate Functions]]. It is the site's home for inner, outer, self-, semi-, anti- and band joins, for the difference between conditions in `ON` and in `WHERE`, and for the number of rows a join returns. It follows Codd (1970, §2.1.3) for the natural join and, among other documentation read on 24 December 2026, the SQLite documentation of the `SELECT` statement (§2.1 to §2.3, §9) and of the query optimizer (§7, §14, §16). Every SQL query in the article was run, and every number and query plan it reports was checked, by the article's script, `tools/experiments/data-science/sql-joins.py`, in SQLite 3.49.1 under Python 3.13.5. The pandas side of the same operations, `merge` with its `validate` and `indicator` checks, is in [[enriching-data|Enriching Data]].

## Joins as filtered Cartesian products

Codd (1970, §2.1.3, p. 383) defined the **natural join** of a binary relation $R$ with a binary relation $S$, where the values in the second column of $R$ are those in the first column of $S$:

$$R * S = \{(a, b, c) : R(a, b) \wedge S(b, c)\},$$

the set of triples formed from a pair of $R$ and a pair of $S$ that agree on the shared value $b$. Every join in SQL has this shape: take every pairing of a row from the left table with a row from the right table, the **Cartesian product**, and keep the pairings that satisfy a condition. The SQLite documentation states it directly: "All joins in SQLite are based on the cartesian product of the left and right-hand datasets" (SQLite, n.d.-a, §2.1). The documentation describes the result, not the method; the database does not usually form the product, and the section on how SQLite carries out a join below shows what it does instead. The product is still the right model of what the result contains.

Without a condition the product is the result. The `person` table has 9,254 rows and the `race` table 6, so

```sql
SELECT COUNT(*) FROM person CROSS JOIN race;   -- 55,524
```

returns $9{,}254 \times 6 = 55{,}524$ rows, each person paired with every race. Writing `FROM person, race` with no condition returns the same 55,524 rows. A forgotten join condition therefore shows itself in the row count: a result whose size is the product of the two tables' sizes has no condition at work.

## Inner joins: keeping the pairs that match

An **inner join** keeps the pairs that satisfy its condition, which goes in an `ON` clause. Joining each person to the label of their race code and counting people per label:

```sql
SELECT r.label, COUNT(*) AS people
FROM person AS p
JOIN race AS r ON p.race = r.code
GROUP BY r.label
ORDER BY people DESC;
```

| label | people |
|---|---|
| Non-Hispanic White | 3,150 |
| Non-Hispanic Black | 2,115 |
| Mexican American | 1,367 |
| Non-Hispanic Asian | 1,168 |
| Other Hispanic | 820 |
| Other or multiracial | 634 |

Each person's race code matches exactly one row of `race`, so the join has 9,254 rows, one per person, each with the label column added. `JOIN` means `INNER JOIN`. The short names after the tables, `p` and `r`, are **aliases**: they keep long queries readable and are required when a table appears twice. The older form puts the condition in `WHERE`, `FROM person AS p, race AS r WHERE p.race = r.code`, and returns the same 9,254 rows; in SQLite "There is no difference between the "INNER JOIN", "JOIN" and "," join operators" (SQLite, n.d.-a, §2.2). This article writes `JOIN ... ON`, which keeps the conditions that link tables apart from the conditions that filter rows; the two kinds of condition stop being interchangeable in outer joins.

When both tables have a column of the same name, a reference to it must say which table it means. `SELECT seqn, bmi FROM person JOIN exam ON person.seqn = exam.seqn` fails with "ambiguous column name: seqn". When the join condition is equality on identically named columns, `USING (seqn)` states it briefly, and for an inner or left join the result keeps the left table's `seqn` and omits the right one's (SQLite, n.d.-a, §2.1). `person JOIN exam USING (seqn)` returns 8,704 rows, one per examined person.

`NATURAL JOIN` goes one step further and joins on every column name the two tables share. `exam NATURAL JOIN lab` joins on `seqn` and returns the expected 7,435 rows. `person NATURAL JOIN race` shares no column name (the code is called `race` in one table and `code` in the other), and the SQLite documentation states that in that case "the NATURAL keyword has no effect on the results of the join" (SQLite, n.d.-a, §2.1): the result is the full product of 55,524 rows. The same section advises against natural joins in any engine, for reasons that include that a natural join "does not show the reader what the join criteria are" and that "Any ALTER TABLE that adds or renames a column can change the meaning of a NATURAL join unintentionally."

A row whose join column is NULL matches nothing in an equality join, because `NULL = NULL` is not true ([[simple-sql-queries|Simple SQL Queries]]). The 134 prescriptions with no drug identifier disappear from `prescription JOIN drug USING (drug_id)`, which has 14,300 rows, not 14,434. pandas behaves differently: its `merge` matches missing keys with each other, a difference [[enriching-data|Enriching Data]] quotes from the pandas documentation.

## Outer joins: keeping the rows without a partner

An inner join drops every row that has no partner. An **outer join** keeps such rows and fills the columns of the missing side with NULL. Of the 9,254 people in `person`, 550 were interviewed but not examined:

```sql
SELECT COUNT(*) AS rows_, COUNT(e.seqn) AS with_exam, SUM(e.seqn IS NULL) AS without_exam
FROM person AS p
LEFT JOIN exam AS e ON e.seqn = p.seqn;
```

The query returns 9,254 rows, 8,704 with an examination and 550 without. A `LEFT JOIN` keeps every row of the left table, the table named in `FROM`, and for the 550 people without an examination it fills the `exam` columns with NULL; testing `e.seqn IS NULL` identifies them. These are the same 550 people that [[enriching-data|Enriching Data]] finds with a left merge of the demographic and blood pressure files in pandas. `RIGHT JOIN` keeps every row of the right table, the one named after `JOIN`, and `FULL JOIN` keeps every row of both. Left and right are positions in the query, not properties of the tables: `A LEFT JOIN B` and `B RIGHT JOIN A` keep the same rows. The SQLite documentation, as one way to avoid surprises from its order of evaluating joins, advises preferring `LEFT JOIN` over the other outer joins (SQLite, n.d.-a, §9.3).

The four kinds of join are clearest on two tables that overlap only in part. The smoking questionnaire, `smoking`, has 6,724 interviewed people aged 12 and over. The laboratory table, `lab`, has 7,435 examined people aged 6 and over. Joined on `seqn`:

{{figure: join-types.svg | The rows kept by each kind of join of the smoking questionnaire (left circle) and the laboratory table (right circle), with the number of people in each region in the last panel. Each circle stands for the keys of one table; because seqn is unique in both, every key is one row. With duplicate keys a join can return more rows than either circle holds, which a diagram of this kind cannot show.}}

| Join | Keeps | Rows |
|---|---|---|
| `smoking JOIN lab` | people in both | 6,401 |
| `smoking LEFT JOIN lab` | all of `smoking` | 6,724 |
| `smoking RIGHT JOIN lab` | all of `lab` | 7,435 |
| `smoking FULL JOIN lab` | everyone in either | 7,758 |

Each unmatched group in this join has an explanation in the data. The 323 people in `smoking` but not in `lab` were all interviewed but not examined. The 1,034 in `lab` but not in `smoking` are all aged 6 to 11, younger than anyone in the smoking table. A group of unmatched rows that has no such explanation is worth investigating before any result is used; the candidates include a code that differs between the tables, a filter applied to one table and not the other, and a misunderstanding of whom a table covers.

The diagram of overlapping circles is the common way of picturing joins, and it holds only under the condition its caption states. Circles show sets of keys. When a key appears more than once in either table, a join pairs every copy with every matching copy, and the result is not a region of the diagram but something larger, as the section on how many rows a join returns shows.

### RIGHT and FULL joins in SQLite and other engines

SQLite added `RIGHT` and `FULL OUTER JOIN` in version 3.39.0, released on 25 June 2022, with the release note "Add (long overdue) support for RIGHT and FULL OUTER JOIN" (SQLite, n.d.-b). Which SQLite a program gets depends on the Python build that runs it. The local virtual environment used for this site's tools (Python 3.11.0 on Windows) carried SQLite 3.38.4 on 24 December 2026, which rejects a full join with "RIGHT and FULL OUTER JOINs are not currently supported"; the Python 3.13.5 that ran this article's script carries 3.49.1. MySQL has no `FULL JOIN` at all: its join syntax accepts inner, cross, left, right and natural joins and its own `STRAIGHT_JOIN`, but no full join (MySQL, n.d.). These notes on other engines come from their documentation: the site has not run this article's queries, the full join emulation among them, in MySQL or PostgreSQL. A right join can always be rewritten as a left join with the tables swapped, and a full join as a left join plus the rows of the right table that have no partner:

```sql
SELECT s.seqn, s.smq020, l.seqn, l.chol
FROM smoking AS s LEFT JOIN lab AS l ON l.seqn = s.seqn
UNION ALL
SELECT s.seqn, s.smq020, l.seqn, l.chol
FROM lab AS l LEFT JOIN smoking AS s ON s.seqn = l.seqn
WHERE s.seqn IS NULL;
```

The first half returns everyone in `smoking`, matched or not; the second adds the people in `lab` who have no row in `smoking`. `UNION ALL` stacks the two results without removing duplicates. That is correct here because the two halves cannot share a row, and it matters in general: `UNION` would also merge rows that were genuinely duplicated in the data. On this database the emulation returns the same 7,758 rows as the native `FULL JOIN`, compared as sorted lists of rows. Problem 2 below proves that it always does, provided the `IS NULL` test is on a column that is never NULL in a real row.

### Conditions in ON against conditions in WHERE

In an inner join a condition gives the same result whether it is written in `ON` or in `WHERE`. In an outer join it does not, and the SQLite documentation gives the reason: "the extra NULL rows for non-matched rows on the other operand are added after ON clause processing but before WHERE clause processing" (SQLite, n.d.-a, §2.3). Two queries over the 5,265 examined adults aged 20 and over show the difference, with high cholesterol taken as a total cholesterol of 240 mg/dL or more:

```sql
-- the condition on lab is part of the match
SELECT COUNT(*) AS rows_, COUNT(l.seqn) AS matched
FROM person AS p
LEFT JOIN lab AS l ON l.seqn = p.seqn AND l.chol >= 240
WHERE p.age >= 20 AND p.status = 2;                      -- 5,265 rows, 518 matched

-- the condition on lab filters the joined rows
SELECT COUNT(*) AS rows_, COUNT(l.seqn) AS matched
FROM person AS p
LEFT JOIN lab AS l ON l.seqn = p.seqn
WHERE p.age >= 20 AND p.status = 2 AND l.chol >= 240;    -- 518 rows
```

The first keeps every adult and attaches a laboratory row only to the 518 with high cholesterol, the right form for "all adults, with their result if it is high". In the second, `l.chol >= 240` is unknown for every row whose `l.chol` is NULL, and `WHERE` keeps only rows for which its condition is true (SQLite, n.d.-a, §2.3), so every adult without a high result is removed and the left join has become an inner join. SQLite's planner draws the same conclusion where its prover can see it: its documentation says that if a column of the right-hand table "must be non-NULL in order for the WHERE clause to be true, then the LEFT JOIN is demoted to an ordinary JOIN" (SQLite, n.d.-c, §16). In SQLite 3.49.1 the plan of the first query marks the lookup into `lab` as `LEFT-JOIN` and the plan of the second does not. A query that needs the unmatched rows keeps its conditions on the optional table in `ON`. Problem 3 below states the rule in general and proves it.

## Self-joins, anti-joins and joins on intervals

### Self-joins: drugs taken together

A table can be joined to itself under two aliases. Joining the prescription table to itself on the person pairs every medicine a person takes with every other one, and counting people per pair finds the drugs most often taken together:

```sql
SELECT d1.name AS drug_1, d2.name AS drug_2, COUNT(DISTINCT a.seqn) AS people
FROM prescription AS a
JOIN prescription AS b ON b.seqn = a.seqn AND a.drug_id < b.drug_id
JOIN drug AS d1 ON d1.drug_id = a.drug_id
JOIN drug AS d2 ON d2.drug_id = b.drug_id
GROUP BY a.drug_id, b.drug_id
ORDER BY people DESC, drug_1, drug_2
LIMIT 5;
```

| drug_1 | drug_2 | people |
|---|---|---|
| METFORMIN | ATORVASTATIN | 185 |
| LISINOPRIL | METFORMIN | 179 |
| LISINOPRIL | ATORVASTATIN | 154 |
| METOPROLOL | ATORVASTATIN | 124 |
| AMLODIPINE | ATORVASTATIN | 120 |

The database's own reason codes say what the five drugs are given for. The reason most often recorded with metformin is type 2 diabetes (`E11`), with atorvastatin pure hypercholesterolemia (`E78.0`), and with lisinopril, metoprolol and amlodipine essential hypertension (`I10`). The commonest pairs therefore combine treatments for diabetes, high cholesterol and high blood pressure; the table records which drugs people take together, not why.

The condition `a.drug_id < b.drug_id` does two jobs. It stops a medicine pairing with itself, and it lists each pair once instead of twice, once in each order; with it the self-join has 36,875 rows. Of the 37,083 pairs of two different prescriptions of one person, it also drops the 148 in which either prescription has no drug identifier and the 60 in which both are the same drug. Without it the self-join on the person alone has 88,600 rows, the sum over people of the square of their number of prescriptions, and the one person with 22 prescriptions contributes $22^2 = 484$ of them. A self-join on a grouping column therefore grows with the square of the group sizes.

### Semi-joins and anti-joins: testing whether a match exists

Often a join is used only to test whether a match exists. A **semi-join** keeps the rows of one table that have a match in another, without adding columns or repeating rows; an **anti-join** keeps those that have none. SQL has no keyword for either. They are written with `EXISTS` and `NOT EXISTS` ([[sql-subqueries|Subqueries]]), with `IN` and `NOT IN`, or with a left join and a NULL test. For the examined people who have no laboratory row, all three forms return 1,269:

```sql
SELECT COUNT(*) FROM exam AS e
LEFT JOIN lab AS l ON l.seqn = e.seqn
WHERE l.seqn IS NULL;                                                -- 1,269

SELECT COUNT(*) FROM exam AS e
WHERE NOT EXISTS (SELECT 1 FROM lab AS l WHERE l.seqn = e.seqn);    -- 1,269

SELECT COUNT(*) FROM exam
WHERE seqn NOT IN (SELECT seqn FROM lab);                            -- 1,269
```

All 1,269 are aged 0 to 5, and the laboratory table holds no one younger than 6. The three forms agree here because `lab.seqn` is a primary key and cannot be NULL. When the column in the subquery can be NULL, `NOT IN` can return no rows at all, and [[sql-subqueries|Subqueries]] shows on a real case that `NOT EXISTS` is then the form that keeps its meaning.

### Band joins: matching a value to the interval that contains it

A join condition need not be an equality; a join on any other comparison is a **non-equijoin**. A **band join** matches each row with the row of another table whose interval contains it. The adult BMI classes are intervals, and storing them as a table, `bmi_class`, with a lower and an upper bound for each class (the script creates it, with 0 and 1,000 as the outer bounds), turns classification into a join:

```sql
SELECT c.label, COUNT(*) AS adults
FROM exam AS e
JOIN person AS p USING (seqn)
JOIN bmi_class AS c ON e.bmi >= c.lower AND e.bmi < c.upper
WHERE p.age >= 20
GROUP BY c.label
ORDER BY MIN(c.lower);
```

The six classes hold 82, 1,255, 1,667, 1,132, 569 and 470 adults, from underweight to obesity class 3. Together they hold 5,175, exactly the number of adults aged 20 and over with a recorded BMI. That total is the check: with half-open intervals each adult falls in exactly one class. Writing the condition as `e.bmi BETWEEN c.lower AND c.upper` returns 5,261 rows, because the 86 adults whose BMI is exactly 18.5, 25, 30, 35 or 40 match two classes each, the trap that [[sql-operators-and-clauses|Special Operators and Clauses]] describes for `BETWEEN`. A band join does in SQL what `pd.cut` does in pandas, with the bins kept as data.

## How many rows a join returns

The number of rows an inner join returns depends on how many rows carry each key value on each side. If a key value $k$ occurs $m_k$ times in the left table and $n_k$ times in the right, the join pairs every one of the $m_k$ rows with every one of the $n_k$, so it produces $m_k n_k$ rows for $k$, and

$$\text{rows} = \sum_k m_k \, n_k,$$

summed over the key values $k$ (Problem 1 proves it). For a key that is unique in one table, as when a foreign key is joined to the primary key it refers to, each $n_k$ is 0 or 1, and the join cannot have more rows than the other table. Only a key value that repeats on both sides gives more rows than either side holds for that value.

Codd (1970, §2.1.3, pp. 383–384) met the same values from another direction. He called an element of the joining domain that has more than one relative under both relations a "point of ambiguity", noting that "It is this element which gives rise to the plurality of joins", and observed that when $S$, or $R$ read in reverse, is a function, no such point can occur and the natural join is the only join. His question was whether two relations determine one combined relation, not how many rows a join returns; the connection is this article's. The key values that make Codd's joins ambiguous, those with $m_k \ge 2$ and $n_k \ge 2$, are exactly the values at which a SQL join returns more rows than either table holds for that value.

The opening query joins through such values. A person has up to three readings in the query and can have several prescriptions given for hypertension, so joining the two through the person pairs every reading with every such prescription: 6,490 rows for 1,497 people. The mean over those rows is a weighted mean, in which each person counts in proportion to the number of their readings times the number of their hypertension prescriptions. In this database, people with more hypertension prescriptions have higher mean systolic pressures:

| Hypertension prescriptions | People | Mean systolic (mm Hg) |
|---|---|---|
| 1 | 938 | 134.84 |
| 2 | 400 | 137.63 |
| 3 | 124 | 140.19 |
| 4 | 27 | 148.04 |

Eight more people have five to seven. Because the weights are largest where the pressures are highest, the weighting pulls the mean up, to 137.69 against the 136.47 of the 1,497 people each counted once. Averaging each person's readings first does not remove the problem: joining the per-person view `person_bp` to the prescriptions still repeats each person once per hypertension prescription, 2,261 rows with a mean of 138.07. The error is not one of syntax. The grain of the result, one row per pairing, is not the grain of the question, one row per person. How far such multiplication goes on larger joins, for example with the dietary recall files, which hold several rows per person, has not been measured here; the formula predicts the row count of any such join before it runs.

Three ways keep the grain of the question.

- **Test for existence instead of joining.** "People who take a medicine for hypertension" is a semi-join. `WHERE EXISTS (SELECT 1 FROM prescription AS p JOIN rx_reason AS x ON x.rx_id = p.rx_id WHERE p.seqn = b.seqn AND x.icd10 = 'I10')`, applied to the `person_bp` view, keeps each of the 1,497 people once, whatever their number of prescriptions, and gives 136.47.
- **Aggregate before joining.** Reducing every table to one row per person first, as the `person_bp` view of [[sql-aggregate-functions|Aggregate Functions]] does for the readings, makes each join one-to-one. Reducing only one side is not enough, as the 2,261 rows above show.
- **Use DISTINCT only for counts.** `COUNT(DISTINCT seqn)` counts people correctly in a multiplied join, but `AVG(DISTINCT sbp)` averages the distinct values of `sbp`, not people. On the opening join it returns 153.06, the mean of the 70 different systolic values that occur, each counted once however many rows carry it.

The guard against all of these is to predict the number of rows before running a join and to check it afterward, with `COUNT(*)` beside `COUNT(DISTINCT key)`. [[enriching-data|Enriching Data]] shows the same failure at a larger scale, a pandas merge on a non-unique key that turns 2,808 rows into more than 12 million, and the `validate` argument that catches it. SQL has no such argument. Its nearest equivalent is the schema: a primary key or a `UNIQUE` constraint on the joined column of the right-hand table makes every $n_k$ at most 1, so a join to it cannot multiply rows.

## How SQLite orders and carries out a join

A query states its result, not its method, so the database chooses how to carry out a join, and the choice changes the work, not the result. "SQLite implements joins as nested loops" (SQLite, n.d.-c, §7): for each row of an outer table, it looks up the matching rows of the next table. By default the left-most table in `FROM` forms the outer loop, but SQLite "will nest the loops in a different order if doing so will help it to select better indexes"; inner joins "can be freely reordered", while outer joins "will not be reordered" (SQLite, n.d.-c, §7). Writing `CROSS JOIN` stops the reordering: the operator returns the same rows as `JOIN` but SQLite never reorders the tables in it (SQLite, n.d.-a, §2.2; n.d.-c, §7.1.2).

`EXPLAIN QUERY PLAN` reports the choice ([[simple-sql-queries|Simple SQL Queries]]). In SQLite 3.49.1 the plan of the opening query names a temporary B-tree for `COUNT(DISTINCT ...)` and then three lookups in loop order: `SCAN x`, then `SEARCH p USING INTEGER PRIMARY KEY (rowid=?)`, then `SEARCH r USING INDEX sqlite_autoindex_bp_reading_1 (seqn=? AND reading<?)`. The planner starts from `rx_reason`, the last table written, and reaches each prescription by its primary key and each person's readings through the index that implements the primary key of `bp_reading`. It never looks up prescriptions by person, so it does not need an index on `prescription.seqn`, which has none: SQLite keeps an index, or the rowid, for every primary key and `UNIQUE` constraint (SQLite, n.d.-c, §14) but not for the columns that refer to them, and its documentation notes that "Indices are not required for child key columns but they are almost always beneficial" (SQLite, n.d.-d, §3). The 36,875-row self-join on `b.seqn = a.seqn` cannot avoid that lookup. Its plan reads `SCAN a`, then `BLOOM FILTER ON b (seqn=?)` and `SEARCH b USING AUTOMATIC COVERING INDEX (seqn=?)`: SQLite builds an index on `prescription.seqn` that lasts for the one statement, a device its documentation calls "almost the same thing as a hash join", differing in that "a B-Tree is used instead of a hash table" (SQLite, n.d.-c, §14, §14.1). The Bloom filter line reflects a query-planner change of version 3.38.0, "Use a Bloom filter to speed up large analytic queries" (SQLite, n.d.-e); the documentation cited here does not describe how the filter is used in this plan. The site has not timed these plans, nor compared them with the plans after an index on `prescription.seqn` is created: the plans show which lookups run, not how long they take.

Choosing a join order is, in this article's reading, the problem a search engine meets when it intersects postings lists, where processing the rarest term first keeps every intermediate result small ([[boolean-query-optimization|Optimizing Boolean Queries]]). [[knowledge-graphs|Knowledge Graphs]] shows the same on a graph query, where the two orders of one join return the same answers from very different numbers of intermediate triples.

## Terms used on this page

- **Alias**: a short name given to a table in `FROM` (`prescription AS a`), required when a table appears twice.
- **Anti-join**: the rows of one table that have no match in another.
- **Band join**: a join that matches a value to the row whose interval contains it; a kind of non-equijoin.
- **Cartesian product**: every pairing of a row of one table with a row of another; `CROSS JOIN`.
- **Grain**: what one row of a table or result stands for (a person, a reading, a pairing of a reading with a prescription).
- **Inner join**: the pairs of rows that satisfy the join condition.
- **Natural join**: a join on every column name the two tables share; in Codd's definition, the join of two relations on their shared domain.
- **Non-equijoin**: a join whose condition is a comparison other than equality.
- **Null-rejecting**: said of a condition that is false or unknown whenever all the columns of a given table are NULL.
- **Outer join** (left, right, full): an inner join plus the rows of the left table, the right table or both that have no partner, padded with NULLs.
- **Self-join**: a join of a table with itself under two aliases.
- **Semi-join**: the rows of one table that have a match in another, each kept once.

## Worked problems

The three problems prove the claims the article's warnings rest on: the row count of a join, the emulation of a full join, and the conversion of a left join into an inner join by a `WHERE` condition. The last block of `sql-joins.py` checks each on SQLite 3.49.1.

**Problem 1 (the row count of a join and the mean it produces).** Prove that an inner join on equality of a key returns $\sum_k m_k n_k$ rows, and use the formula to say exactly what the opening query's mean of 137.69 mm Hg averages.

*Proof of the formula.* The join is the Cartesian product filtered by the condition. A pair of rows, one from each table, passes exactly when both carry the same key value $k$. For a fixed $k$ there are $m_k$ left rows and $n_k$ right rows with that value, so $m_k n_k$ pairs pass; pairs with different values, or with a NULL key on either side, do not, because the equality is then false or unknown. Each passing pair has exactly one key value, so the values partition the passing pairs and the total is $\sum_k m_k n_k$. A join through a third table applies the same argument twice. Joining `prescription` to `rx_reason` and keeping the code `I10` leaves, for each person $p$, $h_p$ rows, one per prescription that gives hypertension as a reason; joining those to the readings on the person gives $\sum_p r_p h_p$ rows, where $r_p$ is the number of readings of person $p$ in the query.

*Check.* Summing $r_p h_p$ over the 1,643 people with a prescription given for hypertension gives 6,490, the row count of the opening query; 146 of those people have no reading and contribute nothing, which leaves 1,497. The self-join of the prescription table on the person gives $\sum_p c_p^2 = 88{,}600$, where $c_p$ is the number of prescriptions of person $p$, the count given in the section on self-joins.

*What the mean averages.* Each reading of person $p$ appears $h_p$ times, so `AVG(r.sbp)` over the join is

$$\frac{\sum_p h_p \sum_{j} x_{pj}}{\sum_p h_p\, r'_p},$$

where the $x_{pj}$ are the person's systolic readings and $r'_p$ is the number of them that are not NULL. This is a mean of the readings in which each person's readings are weighted by the number of their hypertension prescriptions. Computed this way in exact arithmetic, it is 137.69, the query's result. The person-level mean of 136.47 gives each person weight 1; [[sql-aggregate-functions|Aggregate Functions]] derives how the difference between two such weightings depends on the covariance between the weights and the values.

**Problem 2 (the full join emulation, and how it breaks).** Prove that the `UNION ALL` of a left join and the unmatched rows of the reversed left join returns the same rows as `FULL JOIN`, and find the condition that the second half's NULL test must meet.

*Proof.* `FULL JOIN` returns three kinds of rows: matched pairs; left rows with no match, padded with NULLs on the right; and right rows with no match, padded with NULLs on the left. The first half, `smoking LEFT JOIN lab`, returns exactly the first two kinds. The second half, `lab LEFT JOIN smoking`, returns the matched pairs again and the unmatched `lab` rows, padded on the `smoking` side. Its `WHERE s.seqn IS NULL` must keep the padded rows and drop the matched ones. It does, because `s.seqn` is the primary key of `smoking`, never NULL in a real row and NULL in every padded row. So the second half returns exactly the third kind, and the union has each kind once. On this database both forms return 7,758 rows, the same multiset of rows.

*The condition.* The test must be on a column that is never NULL in a real row of the table being padded, such as its primary key or a join column. Testing a column that can be NULL breaks the argument: matched rows whose value of that column is NULL pass the test and are added a second time. Writing `WHERE s.smq020 IS NULL` returns 8,626 rows, 868 too many. The 868 are the people in both tables whose `smq020` is NULL, all of them aged 12 to 17; every respondent under 18 in `smoking` has no value for it. Each of the 868 appears once as a matched pair in the first half and again in the second. The query runs without error, and only the row count betrays it.

**Problem 3 (when a `WHERE` condition turns a left join into an inner join).** State and prove the general rule behind the 518 rows of the cholesterol queries in the section on `ON` and `WHERE`.

*Rule.* Call a condition null-rejecting on a table if it is false or unknown whenever all of that table's columns are NULL. A `WHERE` condition that is null-rejecting on the right-hand table of a left join gives the same result as the inner join with the same `WHERE`.

*Proof.* The left join returns the inner join's rows plus one padded row for each left row without a match; the padding is added after `ON` and before `WHERE` (SQLite, n.d.-a, §2.3). In every padded row the right-hand columns are all NULL, so a null-rejecting condition is not true there, and `WHERE`, which keeps only rows for which its condition is true, removes every padded row. What remains is the inner join's rows filtered by the same condition. `l.chol >= 240` is null-rejecting on `lab`: with `l.chol` NULL it is unknown. So the left join with this `WHERE` and the inner join with it both return 518 rows, as observed. SQLite's planner applies the same rule when its prover recognizes such a condition and demotes the left join to an ordinary join; the documentation calls the prover imperfect, able to miss a case where the demotion is safe (SQLite, n.d.-c, §16).

*What else the `WHERE` form removes.* All 5,265 examined adults aged 20 and over have a laboratory row, so here the left join pads no row at all. The `WHERE` form nevertheless loses 4,747 adults that the `ON` form keeps: 4,419 whose cholesterol is below 240 and 328 who have a laboratory row but no cholesterol result. The `ON` form keeps them, with the laboratory columns NULL, because a row whose `ON` condition fails is padded like a row with no match. Adding `OR l.seqn IS NULL` to the `WHERE` does not restore them, since their `l.seqn` is not NULL (the query returns 518 again); the condition belongs in `ON`.

## A join counts pairings, so its grain must be checked against the question

A join returns pairings of rows, together with padded rows in an outer join, not the things a question asks about. Which pairings it returns is decided by the join condition, by the kind of join, and by whether a condition sits in `ON`, where it decides which rows match, or in `WHERE`, where it filters the rows after the unmatched ones have been padded. For an inner join on equal keys, how many pairings it returns is $\sum_k m_k n_k$; an outer join adds one padded row for each row without a partner. Every count or mean computed over the result counts those rows. On this database, counting rows of the result in place of the things asked about is what moved the mean systolic pressure from 136.47 to 137.69 mm Hg, what added 86 rows to a classification written with `BETWEEN`, and what added 868 rows to a full join emulated with the wrong `IS NULL` test. In each case the query ran without error, and the row count, set beside `COUNT(DISTINCT key)` or beside the size of a table, showed the problem.

[[sql-subqueries|Subqueries]] gives the other way of combining tables: a query inside a query, with `IN` and `EXISTS` as semi-joins that keep each row once, and the conditions under which `NOT IN` and `NOT EXISTS` agree. [[sql-aggregate-functions|Aggregate Functions]] derives, as a covariance, how far a mean over readings departs from a mean over people. [[enriching-data|Enriching Data]] carries the same checks into pandas, where `validate` and `indicator` state and test the grain of a merge.

## In Python

```python
import sqlite3
import pandas as pd

con = sqlite3.connect("nhanes.db")

# the join in SQL ...
both = pd.read_sql("""SELECT s.seqn, s.smq020, l.chol
                      FROM smoking AS s JOIN lab AS l USING (seqn)""", con)

# ... or in pandas, with the checks that SQL leaves to the schema
smoking = pd.read_sql("SELECT * FROM smoking", con)
lab = pd.read_sql("SELECT * FROM lab", con)
merged = smoking.merge(lab, on="seqn", how="outer", validate="one_to_one", indicator=True)
merged["_merge"].value_counts()      # both 6,401, left_only 323, right_only 1,034
```

The numbers in this article are computed by `tools/experiments/data-science/sql-joins.py` in the site's repository, which also runs the `FULL JOIN` test against the older SQLite, and the figure is drawn by `tools/figures/sql-joins.py`.

## References

- Codd, E. F. (1970). A relational model of data for large shared data banks. *Communications of the ACM*, 13(6), 377–387. https://doi.org/10.1145/362384.362685
- MySQL (n.d.). JOIN clause. *MySQL 8.4 Reference Manual*. https://dev.mysql.com/doc/refman/8.4/en/join.html
- SQLite (n.d.-a). The SELECT statement. https://sqlite.org/lang_select.html. Accessed 24 December 2026; page last updated 5 December 2026.
- SQLite (n.d.-b). Release 3.39.0 on 2022-06-25. https://sqlite.org/releaselog/3_39_0.html
- SQLite (n.d.-c). The SQLite query optimizer overview. https://sqlite.org/optoverview.html. Accessed 24 December 2026; page last updated 31 May 2025.
- SQLite (n.d.-d). SQLite foreign key support. https://sqlite.org/foreignkeys.html. Accessed 24 December 2026; page last updated 5 December 2026.
- SQLite (n.d.-e). Release 3.38.0 on 2022-02-22. https://sqlite.org/releaselog/3_38_0.html
