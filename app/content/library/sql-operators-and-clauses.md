---
title: Special Operators and Clauses
summary: The operators and clauses that filter and shape a query's result, on the NHANES 2017-2018 database in SQLite 3.49.1. IN and the NOT IN trap, in which a natural query about non-smokers loses all 3,497 never-smokers and one NULL in the list returns no rows; BETWEEN and the 33 people at BMI 30.0 that closed classes count twice; LIKE, GLOB and ESCAPE across dialects, where a search for statins also finds an antifungal; CASE, COALESCE and NULLIF, and when a stand-in for NULL can be undone; DISTINCT and NULLs; ORDER BY with NULLs and ties; and LIMIT, OFFSET and the dialects' top-N forms, where 427 people tie for oldest.
tags: data science, SQL, IN, NOT IN, BETWEEN, LIKE, pattern matching, CASE, COALESCE, NULLIF, DISTINCT, ORDER BY, LIMIT, NULL, SQLite, NHANES
parent: databases
---

For a non-empty list, `WHERE x NOT IN (...)` drops every row where `x` is NULL, and it keeps none when the list holds a NULL; on the NHANES 2017-2018 smoking questions in SQLite 3.49.1, a natural query for non-smokers loses all 3,497 never-smokers. `BETWEEN` includes both ends, so adjacent BMI classes written with it count the 33 people at exactly 30.0 twice; half-open classes count everyone once. `LIKE '%STATIN'` also finds the antifungal nystatin, and its escape and case rules differ by dialect. `CASE` without `ELSE` leaves unmatched rows NULL, `NULLIF` turns missing-value codes into NULL, and `NULLIF(COALESCE(x, c), c)` gives back `x` exactly when `c` never occurs in the column. By default SQLite sorts NULLs first in ascending order and PostgreSQL last, and with age top-coded at 80, "the five oldest people" with ties are 427. Limits: other dialects are described from their documentation, not run, and every count comes from this one database.

NHANES asks adults two questions about smoking: whether they have smoked at least 100 cigarettes in their life (`smq020`: 1 yes, 2 no) and, if so, whether they smoke now (`smq040`: 1 every day, 2 some days, 3 not at all). Someone who has never smoked 100 cigarettes is not asked the second question, so their `smq040` is NULL. A query for the people who do not currently smoke is easy to write, and it runs without error. It returns the 1,338 former smokers and none of the 3,497 people who never smoked, because for them `smq040 NOT IN (1, 2)` is unknown, not true, so the 4,835 adults who do not smoke are undercounted by a factor of more than three:

```sql
SELECT COUNT(*) FROM smoking WHERE smq040 NOT IN (1, 2);   -- 1,338
```

The operators of this page, `IN`, `BETWEEN`, `LIKE`, `CASE`, `COALESCE` and `NULLIF`, and the clauses `DISTINCT`, `ORDER BY` and `LIMIT`, make filtering and presenting results practical. Several of them are short ways of writing comparisons: `IN` is a chain of equalities joined by `OR`, `BETWEEN` a pair of inequalities joined by `AND`, `NULLIF` an equality test. A short form inherits the behavior of the comparisons it stands for, including their three-valued logic, and each of these operators and clauses also settles some case by a fixed rule that the query does not mention: what a missing value matches, which side of a boundary a value falls on, where NULLs sort, which of several tied rows come first. The never-smokers fell to the first of those rules.

This page assumes `SELECT`, `FROM`, `WHERE` and SQL's three-valued logic from [[simple-sql-queries|Simple SQL Queries]], and the NHANES database and the kinds of missing value a NULL stands for from [[relational-databases|Relational Databases]]. It is the home of `IN` and `NOT IN` with a list of values, `BETWEEN`, `LIKE` and `GLOB`, the conditional expressions `CASE`, `COALESCE` and `NULLIF`, `DISTINCT`, the placement of NULLs and ties in `ORDER BY`, and `LIMIT`, `OFFSET` and their equivalents in other dialects. `IN` with a subquery belongs to [[sql-subqueries|Subqueries]], and the full logical order of a query's clauses to [[sql-aggregate-functions|Aggregate Functions]]. SQLite's behavior follows its documentation (SQLite, n.d.-a, §§5–8; n.d.-c, §§1, 2, 4 and 5) and was run in version 3.49.1; PostgreSQL 19, SQL Server and Oracle are described from their documentation as read on 24 December 2026, and MySQL 8.4 from its reference manual, which was not rechecked on that date; none was run. Every count from this page's own queries is computed and asserted by `tools/experiments/data-science/sql-operators-and-clauses.py`; numbers credited to other pages come from those pages' scripts.

## IN and NOT IN

`x IN (a, b, c)` is true when `x` equals a value in the list, and for a non-empty list it has the same truth value as `x = a OR x = b OR x = c`. The NHANES race and Hispanic origin codes 1 and 2 are Mexican American and other Hispanic, so

```sql
SELECT COUNT(*) FROM person WHERE race IN (1, 2);   -- 2,187
```

counts the 2,187 Hispanic participants, the same count as `race = 1 OR race = 2`. The list can also be a subquery that produces the values, `WHERE seqn IN (SELECT seqn FROM ...)`, which [[sql-subqueries|Subqueries]] treats.

`NOT IN` negates the test, and so inherits the three-valued logic of the comparisons behind it. When `x` is NULL, every comparison `x = a` is unknown, so `x IN (...)` and `x NOT IN (...)` are both unknown and `WHERE` drops the row either way. SQLite's documentation gives the full table of results for `IN` and `NOT IN`, which agrees (SQLite, n.d.-a, §8), with one exception: for an empty list, which SQLite accepts and most other engines and the SQL-92 standard do not, `IN` is false and `NOT IN` true even when `x` is NULL. In the smoking table the never-smokers' `smq040` is NULL, so they fall out of `smq040 NOT IN (1, 2)`. pandas' nullable missing value `pd.NA` follows the same three-valued logic, while a comparison with NaN gives `False` (and `!=` gives `True`), as [[pandas|The pandas Package]] shows. The repair is to say what should happen to the NULL rows:

```sql
SELECT COUNT(*) FROM smoking
WHERE smq040 NOT IN (1, 2) OR smq040 IS NULL;   -- 5,703
```

This returns 5,703 people: 1,338 former smokers, 3,497 never-smokers and 868 adolescents aged 12 to 17, who have no answer to either adult question (their `smq020` is also NULL). Whether those 868 belong in the answer is a second decision, and the `CASE` expression below, which classifies people from both questions, makes it visible.

A NULL inside the list is worse. For a value not in the list, `x NOT IN (1, 2, NULL)` has the truth value of `x <> 1 AND x <> 2 AND x <> NULL`, and the last term is unknown, so the whole condition is never true for any row:

```sql
SELECT COUNT(*) FROM smoking WHERE smq040 NOT IN (1, 2, NULL);   -- 0
```

`IN` with a NULL in the list still finds the matches, 1,021 current smokers for `IN (1, 2, NULL)`, because one true term makes an `OR` true. Nobody writes `NULL` into a literal list on purpose, but a subquery that returns a NULL among its values has the same effect: in [[sql-subqueries|Subqueries]], a `NOT IN` over the drugs that children take returns 0 drugs where `NOT EXISTS` returns 475.

## BETWEEN and closed intervals

`x BETWEEN a AND b` is equivalent to `x >= a AND x <= b`, except that `x` is evaluated once (SQLite, n.d.-a, §6): both ends are included. For integers that is natural. `age BETWEEN 18 AND 39` includes 18-year-olds and 39-year-olds, 1,974 people in all.

For measurements cut into classes, closed intervals are a trap. The usual BMI classes are overweight from 25 to under 30 and obesity class 1 from 30 to under 35. Written with `BETWEEN`,

```sql
SELECT COUNT(*) FROM exam WHERE bmi BETWEEN 25 AND 30;   -- 1,990
SELECT COUNT(*) FROM exam WHERE bmi BETWEEN 30 AND 35;   -- 1,289
```

the two classes share their boundary. BMI is recorded to one decimal in the examination file, and 33 people have a BMI of exactly 30.0; they are counted in both classes, so the classes overlap and their counts cannot be added. Half-open intervals avoid this: `bmi >= 25 AND bmi < 30` gives 1,957 and `bmi >= 30 AND bmi < 35` gives 1,269, and every person falls in exactly one class. Problem 1 below finds the size of the overcount exactly. The same choice of closed side arises with `pd.cut` in pandas, whose intervals are closed on the right by default, and [[enriching-data|Enriching Data]] shows it losing the 144 adults aged exactly 18.

## Pattern matching with LIKE and GLOB

### Wildcards, and what a pattern on drug names finds

`LIKE` compares text with a pattern in which `%` matches any sequence of characters, including none, and `_` matches exactly one character; every other character matches itself (SQLite, n.d.-a, §5). Drug names in the NHANES prescription file are stored in capitals, and the statins, the cholesterol-lowering drugs, have generic names that share an ending, so a first attempt to find them is:

```sql
SELECT drug_id, name FROM drug WHERE name LIKE '%STATIN' ORDER BY name;
```

| drug_id | name |
|---|---|
| d04105 | ATORVASTATIN |
| d05348 | EZETIMIBE; SIMVASTATIN |
| d03183 | FLUVASTATIN |
| d00280 | LOVASTATIN |
| d01233 | NYSTATIN |
| d07637 | PITAVASTATIN |
| d00348 | PRAVASTATIN |
| d04851 | ROSUVASTATIN |
| d00746 | SIMVASTATIN |

The pattern does what it says, not what was meant. Nystatin is an antifungal, not a statin; it matches because its name ends in the same letters. The combination of ezetimibe with simvastatin is a statin product and is found only because simvastatin comes last in its name; the table holds 117 drug names with a semicolon, the mark of a combination. Changing the pattern to `'%STATIN%'` adds two more products, both containing nystatin, `NYSTATIN TOPICAL` and `NYSTATIN; TRIAMCINOLONE TOPICAL`, so no combination in this table lists a statin first; on another drug list the suffix pattern could miss one. Excluding the name `NYSTATIN` explicitly, `'%STATIN'` counts 1,217 prescriptions to 1,210 people. With `'%STATIN%'` the same exclusion gives 1,225 prescriptions to 1,216 people, and all eight extra prescriptions are for the two topical nystatin products, which the exclusion of the exact name does not catch. A pattern on names is a quick first pass whose results need reading. A reliable classification of drugs needs a table of drug classes keyed by drug identifier, which is a join, not a pattern; how many statin prescriptions the patterns miss or wrongly include against such a table was not measured here.

The single-character wildcard is useful when the length of a code matters. The reasons for use in the prescription file are ICD-10-CM codes: a three-character category, in this file sometimes followed by a dot and more characters. `icd10 LIKE '___'` finds the 92 reason codes that are bare categories. `icd10 LIKE 'E11._'` finds the type 2 diabetes codes with exactly one character after the dot, `E11.2`, `E11.4`, `E11.8` and `E11.P` (described in the file as "Prevent diabetes"), while `'E11%'` also matches `E11` itself and `E11.2P`.

### Escape characters

A pattern that must match a literal `%` or `_` names a character that escapes it, with an `ESCAPE` clause: `'100%' LIKE '100\%' ESCAPE '\'` is true, and `'1000' LIKE '100\%' ESCAPE '\'` is false, while `'1000' LIKE '100%'` is true. Without an `ESCAPE` clause the dialects part. In SQLite 3.49.1, `'a\b' LIKE 'a\b'` is true, the backslash matching itself, so SQLite has no default escape character. PostgreSQL's documentation states the standard's rule, that omitting `ESCAPE` means there is no escape character, and calls its own behavior "slightly nonstandard": PostgreSQL uses backslash as the default (PostgreSQL Global Development Group, n.d.-a, §9.7.1). MySQL also treats backslash as the escape character when no `ESCAPE` clause is given, unless its `NO_BACKSLASH_ESCAPES` mode is set (MySQL, n.d.-a). A pattern containing a backslash can therefore mean one thing in PostgreSQL or MySQL and another in SQLite.

### Case sensitivity in the dialects

Whether `LIKE` ignores case depends on the dialect. In SQLite, `LIKE` by default ignores case for the letters of the ASCII alphabet only: `'atorvastatin' LIKE 'ATORVASTATIN'` is true, but the documentation notes that `'æ' LIKE 'Æ'` is false, and `PRAGMA case_sensitive_like` makes `LIKE` case-sensitive (SQLite, n.d.-a, §5). In PostgreSQL, `LIKE` matches case-sensitively under every standard and predefined collation, since all of them are deterministic, comparing strings as equal only when they consist of the same bytes (PostgreSQL Global Development Group, n.d.-e, §23.2.2.4). `ILIKE`, a PostgreSQL extension, matches case-insensitively "according to the active locale", and `LIKE` ignores case only under a nondeterministic case-insensitive collation that the user creates and names in the query (PostgreSQL Global Development Group, n.d.-a, §9.7.1). In MySQL the answer depends on the collation: comparisons ignore case unless an operand uses a case-sensitive collation or is a binary string, so `'abc' LIKE 'ABC'` is true under the default collation (MySQL, n.d.-a). SQLite's `GLOB` operator matches case-sensitively with the Unix file wildcards `*` and `?` (SQLite, n.d.-a, §5): `'atorvastatin' GLOB 'ATORVASTATIN'` is false and `'ATORVASTATIN' GLOB '*STATIN'` true.

### Regular expressions

For patterns beyond these wildcards, the dialects provide regular expressions in different ways. PostgreSQL implements `SIMILAR TO`, added to the SQL standard in SQL:1999, which like `LIKE` must match the whole string, and its own POSIX operator `~` (PostgreSQL Global Development Group, n.d.-a, §§9.7.2–9.7.3). MySQL has `REGEXP`. SQLite parses `X REGEXP Y` as a call to a function `regexp(Y, X)` but defines no such function by default (SQLite, n.d.-a, §5); in Python's `sqlite3` with SQLite 3.49.1 the operator raises `no such function: REGEXP` until the program registers one, as the code at the end of this page does with Python's `re` module.

## Conditional expressions: CASE, COALESCE and NULLIF

### CASE

`CASE` chooses a value by conditions, like `if ... elif ... else`, and it is the standard way to recode survey answers into categories. The two NHANES smoking questions, ever smoked 100 cigarettes (`smq020`: 1 yes, 2 no) and smoking now (`smq040`: 1 every day, 2 some days, 3 not at all, NULL when not asked), combine into a three-category status:

```sql
SELECT CASE
         WHEN smq020 = 2 THEN 'never'
         WHEN smq020 = 1 AND smq040 = 3 THEN 'former'
         WHEN smq020 = 1 AND smq040 IN (1, 2) THEN 'current'
       END AS smoking_status,
       COUNT(*) AS people
FROM smoking
GROUP BY smoking_status
ORDER BY people DESC;
```

| smoking_status | people |
|---|---|
| never | 3,497 |
| former | 1,338 |
| current | 1,021 |
| NULL | 868 |

The `WHEN` conditions are tried in order and the first true one wins. When none is true and there is no `ELSE`, the result is NULL (SQLite, n.d.-a, §7), which is how the 868 adolescents who were not asked end up in a group of their own. Leaving out the `ELSE` here is a choice: a missing answer stays visibly missing, instead of being filed under a category it does not belong to. (`GROUP BY`, which forms one row per status, is explained in [[sql-aggregate-functions|Aggregate Functions]].)

The second form, `CASE x WHEN v1 THEN r1 WHEN v2 THEN r2 ... END`, compares one expression with a list of values and suits code tables, such as the five answers to the question on general health:

```sql
SELECT CASE health
         WHEN 1 THEN 'excellent' WHEN 2 THEN 'very good' WHEN 3 THEN 'good'
         WHEN 4 THEN 'fair' WHEN 5 THEN 'poor'
         ELSE 'refused or unknown'
       END AS self_rated_health,
       COUNT(*) AS people
FROM questionnaire
GROUP BY self_rated_health
ORDER BY MIN(health);
```

This gives 2,303, 2,501, 2,847, 1,335 and 261 people from excellent to poor and 7 who refused or did not know. Two rules on NULL apply to `CASE`, both stated in SQLite's documentation (SQLite, n.d.-a, §7). A `WHEN` condition that is NULL counts as not true, so `CASE WHEN NULL THEN 'yes' ELSE 'no' END` is `'no'`. And the second form compares as `=` does, so it cannot match NULL: a NULL base expression always gives the `ELSE` value, or NULL when there is no `ELSE`, and `CASE NULL WHEN NULL THEN 'equal' ELSE 'not equal' END` is `'not equal'`. Testing for NULL needs the first form with `IS NULL`. For a long code table, the site's practice is a separate lookup table joined to the data, which keeps each label in one place for every query that needs it; the `race` table of this database is one.

### NULLIF: from codes to NULL

`NULLIF(a, b)` returns NULL when `a` and `b` are the same and `a` otherwise (SQLite, n.d.-e), and it is the tool for codes that stand for missing values. The NHANES blood pressure table records a diastolic pressure of 0 in 394 of its 19,959 readings. The survey's documentation allows such values: among its data-processing rules is "Diastolic BP can be zero" (National Center for Health Statistics, 2020, Data Processing and Editing), and [[cleaning-data|Cleaning Data]] gives the reason from the examination manual and treats the zeros as missing when averaging, because 0 is not a pressure. `NULLIF(dbp, 0)` turns those zeros into NULL, which averages and other aggregates skip; in [[sql-aggregate-functions|Aggregate Functions]] the mean over all readings rises from 68.31 to 69.68 mm Hg. Two codes need `CASE`. The number of days a medicine has been taken holds 282 entries coded 77777 (refused) or 99999 (don't know), so its largest raw value is 99999 days, about 274 years; mapping the codes to NULL leaves a largest value of 21,900 days, 60 years.

### COALESCE: from NULL to a value

`COALESCE(a, b, ...)` returns its first argument that is not NULL, or NULL if all are (SQLite, n.d.-e), so it goes the other way from `NULLIF`, and it is easy to misuse. `COALESCE(income_ratio, -1)` turns the missing ratio of family income to the poverty line of person 93706 into -1, a number that any average or comparison then treats as real: averaged with its 1,231 NULLs as -1, the mean income ratio is 1.93 instead of 2.38. `COALESCE` is safe for display ("not recorded") and for genuine defaults, and unsafe as a way of making NULLs disappear before analysis, which is imputation by accident. Problem 3 below finds exactly when `NULLIF` can undo it.

## DISTINCT and the equality of NULLs

`SELECT DISTINCT` removes duplicate rows from a result, turning SQL's multiset back into a set ([[relational-databases|Relational Databases]]). It applies to whole rows, so `SELECT DISTINCT race, sex FROM person` returns the 12 combinations that occur, where `SELECT DISTINCT race` returns 6.

For `DISTINCT`, two NULLs count as equal, unlike in a comparison with `=`: `SELECT DISTINCT smq040 FROM smoking` returns four rows, 1, 2, 3 and one NULL. SQLite compares rows for `DISTINCT` with `IS DISTINCT FROM`, under which two NULLs are equal (SQLite, n.d.-c, §2). Its developers record why: in tests run by volunteers on other engines from May 2002, updated in July 2003, no engine treated NULLs as distinct in `SELECT DISTINCT` or `UNION`, and SQLite was changed to match, although NULLs stay distinct in a `UNIQUE` column and, in their reading, "the SQL standards documents suggest that NULLs should be distinct everywhere" (SQLite, n.d.-b). Counting differs again: `COUNT(DISTINCT smq040)` is 3, because `COUNT` of a column ignores NULLs.

`COUNT(DISTINCT ...)` is the right count when a table has more rows than the entities being counted: the prescription table has 14,434 rows, but `COUNT(DISTINCT seqn)` is 4,045 people. A `DISTINCT` added to make duplicates disappear after a join repairs counts and not sums or means, as [[sql-joins|Join Queries]] shows, and it is sometimes a sign that the join was wrong.

## ORDER BY: NULLs and ties

`ORDER BY` is the only way to ask for an order: without it, the order of the rows is undefined (SQLite, n.d.-c, §4), and PostgreSQL's documentation adds that the order then depends on the plan and the order on disk "but it must not be relied on" (PostgreSQL Global Development Group, n.d.-b, §7.5). It takes a list of expressions, each sorted ascending (`ASC`, the default) or descending (`DESC`); the second expression breaks ties in the first, and so on. The expressions need not appear in the `SELECT` list. They may name an output column's alias, though PostgreSQL accepts an alias only standing alone and not inside a larger expression (PostgreSQL Global Development Group, n.d.-b, §7.5), or its position (`ORDER BY 2`), which sorts by a different column without warning once the `SELECT` list is edited.

### Where NULLs sort

SQLite treats NULL as smaller than every other value for sorting, so NULLs come first in ascending order and last in descending order (SQLite, n.d.-c, §4). Sorting the NHANES participants by income ratio, ascending, starts with the 1,231 people whose ratio is NULL. PostgreSQL and Oracle do the opposite: by default they sort NULLs as if larger than any other value, last in ascending order and first in descending order (PostgreSQL Global Development Group, n.d.-b, §7.5; Oracle, n.d.), so the same query returns different first rows on different systems. The standard clauses `NULLS FIRST` and `NULLS LAST` settle it explicitly. SQLite supports them from version 3.30.0 of 4 October 2019 (SQLite, n.d.-d), and `ORDER BY income_ratio NULLS LAST` starts with the 91 people whose recorded ratio is 0, the smallest value in the column.

### Ties

When rows tie on every `ORDER BY` expression, their order is undefined (SQLite, n.d.-c, §4). NHANES top-codes age at 80, and 427 people are recorded as 80. A query for "the five oldest people" is therefore not a well-defined question:

```sql
SELECT seqn, age FROM person ORDER BY age DESC LIMIT 5;
```

On the table as built, SQLite 3.49.1's plan scans the table and sorts, and it returns persons 93768, 93785, 93800, 93816 and 93869, the five smallest respondent numbers among the 427. After an index on age is created, the plan reads the index instead, and the same query returns persons 102890, 102883, 102871, 102856 and 102828, the five largest. Both answers are correct; any five of the 427 are. A query whose result must be reproducible needs a tie-breaker that makes the order total, usually the key: `ORDER BY age DESC, seqn` returns the first five persons with or without the index.

## LIMIT, OFFSET and the dialects' top-N forms

`LIMIT n` keeps the first `n` rows of the sorted result, and `OFFSET m` skips `m` rows first, which is how results are shown a page at a time: `LIMIT 5 OFFSET 5` gives rows 6 to 10. SQLite also accepts `LIMIT m, n` with the offset first, a reversal its documentation calls intentional, for compatibility with other systems, and advises against (SQLite, n.d.-c, §5). Without `ORDER BY`, "first" has no meaning, and a limited query returns whichever rows the plan meets first; PostgreSQL's documentation warns that its planner takes `LIMIT` into account, so that different limits can yield different plans and different row orders (PostgreSQL Global Development Group, n.d.-d, §7.6). With ties, even an `ORDER BY` may not be enough, as the 427 people aged 80 show.

The syntax is one of the least standardized parts of SQL. The standard form, `OFFSET ... FETCH FIRST`, arrived in SQL:2008, while `LIMIT` and `OFFSET` are PostgreSQL syntax also used by MySQL, according to PostgreSQL's documentation, which also names IBM Db2 among the users of the standard form (PostgreSQL Global Development Group, n.d.-c, Compatibility, LIMIT and OFFSET):

| Dialect | First five rows |
|---|---|
| SQLite, PostgreSQL, MySQL | `... ORDER BY x LIMIT 5` |
| SQL Server | `SELECT TOP (5) ... ORDER BY x` |
| SQL standard, PostgreSQL, Oracle, Db2 | `... ORDER BY x FETCH FIRST 5 ROWS ONLY` |

Microsoft recommends `OFFSET` and `FETCH` in the `ORDER BY` clause, rather than `TOP`, for paging in SQL Server (Microsoft, n.d.). The standard form has a variant that keeps ties, `FETCH FIRST 5 ROWS WITH TIES`, which returns the first five rows and every row tied with the fifth; PostgreSQL and Oracle support it (PostgreSQL Global Development Group, n.d.-c, LIMIT Clause; Oracle, n.d.), and SQL Server has `TOP (5) WITH TIES`, whose documentation adds that "the returned order of tying records is arbitrary" (Microsoft, n.d.). SQLite has no such clause, but a subquery gives the same result for a column without NULLs: find the value in fifth place, then keep every row at least that large.

```sql
SELECT COUNT(*) FROM person
WHERE age >= (SELECT age FROM person ORDER BY age DESC LIMIT 1 OFFSET 4);   -- 427
```

"The five oldest people, with ties" are 427 people, the answer that the top-coding allows. Problem 2 below proves the subquery equivalent to `WITH TIES` and to a rank filter, and finds where it differs. Window functions, in [[sql-aggregate-functions|Aggregate Functions]], number and rank rows with ties more generally.

`OFFSET` paging has a cost: "The rows skipped by an OFFSET clause still have to be computed inside the server; therefore a large OFFSET might be inefficient" (PostgreSQL Global Development Group, n.d.-d, §7.6). Paging by key instead remembers the last key shown and asks for the rows after it, `WHERE seqn > 93869 ORDER BY seqn LIMIT 5`. In SQLite 3.49.1 the plan for that query is `SEARCH person USING INTEGER PRIMARY KEY (rowid>?)`, a jump to the first respondent number above 93869, where the plan for `ORDER BY seqn LIMIT 5 OFFSET 5000` is `SCAN person`, reading from the start.

## Where these clauses take effect

With these clauses the full single-table query is written in a fixed order:

```sql
SELECT DISTINCT columns
FROM table
WHERE conditions
ORDER BY expressions
LIMIT n OFFSET m;
```

They take effect in a different order: `FROM`, `WHERE`, then `SELECT` and `DISTINCT`, then `ORDER BY`, then `LIMIT` and `OFFSET`. SQLite's documentation describes its `SELECT` as such a series of steps, with the caution that the description "is purely illustrative" and that no engine is required to follow it (SQLite, n.d.-c, §1). According to PostgreSQL's documentation, the SQL standard computes the output list before `DISTINCT`, `ORDER BY` and `LIMIT`, while PostgreSQL evaluates output expressions after sorting and limiting whenever they are not referenced in `DISTINCT`, `ORDER BY` or `GROUP BY` (PostgreSQL Global Development Group, n.d.-c, SELECT List). The logical order explains why `ORDER BY` can sort by an alias defined in `SELECT`, and why `LIMIT` cuts the sorted rows rather than sorting the first rows it meets. [[sql-aggregate-functions|Aggregate Functions]] adds `GROUP BY` and `HAVING` and gives the order in full.

## Terms used on this page

- **Three-valued logic**: SQL's logic of true, false and unknown, in which any comparison with NULL is unknown and `WHERE` keeps only rows whose condition is true ([[simple-sql-queries|Simple SQL Queries]]).
- **Closed interval** and **half-open interval**: an interval that includes both ends (`BETWEEN 25 AND 30`), and one that includes its lower end and excludes its upper end (`>= 25 AND < 30`).
- **Wildcard**: a pattern character that matches other characters: in `LIKE`, `%` for any sequence and `_` for one character; in `GLOB`, `*` and `?`.
- **Escape character**: a character that makes the next wildcard in a pattern match itself.
- **Collation**: the rules by which a database compares and sorts text, including whether case matters.
- **Conditional expression**: an expression whose value depends on conditions or on NULL: `CASE`, `COALESCE`, `NULLIF`.
- **Stand-in value**: an ordinary value used in place of NULL, such as -1 for a missing income ratio.
- **Top-coding**: recording every value above a limit as the limit, as NHANES records every age over 80 as 80.
- **Tie**: two rows equal on every `ORDER BY` expression, whose order SQL leaves undefined.
- **Keyset paging**: paging by the last key shown (`WHERE key > last ORDER BY key LIMIT n`) instead of by `OFFSET`.

## Worked problems

The three problems turn three warnings of this page into exact statements: what closed intervals overcount, why the subquery for ties is correct, and when replacing NULL by a value can be undone. The block headed `== Review pass` in `sql-operators-and-clauses.py` asserts the numbers of each on SQLite 3.49.1.

**Problem 1 (what closed classes overcount).** The NHANES BMI classes written with `BETWEEN 25 AND 30` and `BETWEEN 30 AND 35` held 1,990 and 1,289 people. Find exactly how much their sum overstates the number of people in the two classes together, and show that half-open classes overstate nothing.

*Approach.* For two sets of rows $A$ and $B$, inclusion and exclusion gives $|A \cup B| = |A| + |B| - |A \cap B|$: the sum counts the rows in both sets twice. The question is what $A \cap B$ is for each way of writing the classes.

*Solution.* With `BETWEEN`, $A$ is $25 \le \text{bmi} \le 30$ and $B$ is $30 \le \text{bmi} \le 35$, so $A \cap B$ is $\text{bmi} = 30$ exactly: 33 people. The union is $25 \le \text{bmi} \le 35$, which holds 3,246 people, and indeed $1{,}990 + 1{,}289 - 33 = 3{,}246$. With half-open classes, $25 \le \text{bmi} < 30$ and $30 \le \text{bmi} < 35$, no value satisfies both, so $A \cap B$ is empty and the counts add: $1{,}957 + 1{,}269 = 3{,}226$, the number with $25 \le \text{bmi} < 35$. The two unions differ by the 20 people at exactly 35.0, who belong to the next class up. The argument needs no assumption about the data: adjacent closed classes always share their boundary, half-open ones never do, and the overcount equals the number of values that fall exactly on the shared boundary. Values recorded to one decimal make that number large; finer recording would make it smaller, though not necessarily zero.

**Problem 2 (the subquery for "first k with ties").** This page found the five oldest people, with ties, by keeping every row whose age is at least the fifth largest age. Prove that this returns exactly the first $k$ rows in descending order together with every row tied with the $k$th, which is what `FETCH FIRST k ROWS WITH TIES` returns, and find where it differs.

*Proof.* Sort the non-NULL values in descending order, $v_1 \ge v_2 \ge \cdots \ge v_n$, and suppose $n \ge k$. The subquery `ORDER BY x DESC LIMIT 1 OFFSET k - 1`, over the non-NULL values, returns $v_k$. A row is kept when its value is at least $v_k$. Every one of the first $k$ rows has a value at least $v_k$, so all are kept. A later row is kept exactly when its value equals $v_k$, since no later value exceeds it, and those are the rows tied with the $k$th. Which $k$ rows count as "first" when there are ties does not matter, because the kept set depends only on $v_k$. The same set is the rows with `RANK() OVER (ORDER BY x DESC) <= k`: a row's rank is one more than the number of rows with a strictly larger value, and that number is below $k$ exactly when the value is at least $v_k$.

*Checks.* For age the three forms give 427 rows, the whole tied group at 80. For height, the fourth and fifth tallest people are both 195.5 cm and the sixth is 195.0 cm, so the five tallest with ties are five people; the seventh and eighth are both 194.6 cm, so the seven tallest with ties are eight. The subquery and `RANK()` agree in all three cases.

*Where it differs.* When the column has fewer than $k$ non-NULL values, the subquery returns no row, its value is NULL, and the comparison with NULL keeps nothing, while `FETCH FIRST k ROWS WITH TIES` would return every row. Asking for the ten largest drug names ending in VASTATIN, of which there are eight, returns 0 rows by the subquery. NULLs in the column are a second edge. No age is NULL, but height is missing for 688 of the 8,704 examined people, and the subquery for a nullable column should exclude them (`WHERE height IS NOT NULL`), as the script's check does. Without that filter, SQLite's descending sort puts NULLs last, so in SQLite the result is the same. Under PostgreSQL's default, which sorts NULLs first in descending order, the fifth value would be NULL and the subquery would keep nothing; written in SQLite with `NULLS FIRST` to imitate that default, it keeps 0 rows.

**Problem 3 (when COALESCE can be undone).** `COALESCE(x, c)` replaces NULL by a value $c$, and `NULLIF(y, c)` replaces $c$ by NULL. When does `NULLIF(COALESCE(x, c), c)` give back $x$, and what goes wrong when it does not?

*Solution.* Consider one row. If $x$ is NULL, `COALESCE` gives $c$ and `NULLIF` turns it back into NULL, correctly. If $x$ is not NULL and $x \ne c$, both functions leave it alone. If $x = c$, `COALESCE` leaves it and `NULLIF` turns it into NULL, wrongly. So the round trip returns $x$ on every row exactly when the value $c$ never occurs in the column. On the NHANES income ratio, which is never negative, $c = -1$ is safe: the round trip gives back exactly the 1,231 NULLs. With $c = 0$ it is not: 91 people have a recorded ratio of 0, and the round trip makes 1,322 NULLs, losing 91 real values and raising the mean from 2.38 to 2.40. A stand-in also damages any analysis that runs before it is undone: averaged with the NULLs as $-1$, the mean income ratio is 1.93 instead of 2.38. A stand-in value is safe only when it cannot occur and is never averaged; a NULL meets both conditions, because aggregates skip it.

## Each operator settles a case the query does not state

A query fixes its answer only as far as it states it. Every operator on this page also decides, by a fixed rule, a case the query leaves unstated, and a query that runs without error can still answer a different question from the one meant. `NOT IN` with a list of values drops the rows where the value is NULL, which lost the 3,497 never-smokers, and returns nothing when the list holds a NULL. `BETWEEN` puts a boundary value in both adjacent classes, which counted the 33 people at a BMI of 30.0 twice. `LIKE` matches spelling, which found nystatin among the statins. `CASE` without `ELSE` makes unmatched rows NULL, `COALESCE` turns NULL into a value that averages then count, and `DISTINCT` treats two NULLs as equal although `=` does not. `ORDER BY` leaves the order of tied rows undefined, so "the five oldest" changed when an index changed the plan, and SQLite and PostgreSQL disagree on where NULLs sort. The remedy each time is to state the case: `OR smq040 IS NULL`, a half-open interval, a table of drug classes, an `ELSE`, `NULLS LAST`, a tie-breaker or `WITH TIES`.

[[sql-aggregate-functions|Aggregate Functions]] goes from rows to summaries: what `COUNT`, `SUM` and `AVG` do with NULL, `GROUP BY`, which the `CASE` example used ahead of its explanation, and window functions that rank rows with ties. [[sql-joins|Join Queries]] combines tables and shows the row counts that `DISTINCT` cannot repair for means. [[sql-subqueries|Subqueries]] puts a query inside `IN` and finds exactly when `NOT IN` and `NOT EXISTS` agree.

## In Python

```python
import re
import sqlite3
import pandas as pd

con = sqlite3.connect("nhanes.db")

# a REGEXP operator for SQLite, implemented in Python
con.create_function("regexp", 2, lambda pattern, s: s is not None and re.search(pattern, s) is not None)
con.execute("SELECT name FROM drug WHERE name REGEXP '(^|; )[A-Z]+VASTATIN'").fetchall()

# the same filter in pandas, for comparison
drugs = pd.read_sql("SELECT * FROM drug", con)
drugs[drugs.name.str.endswith("STATIN") & (drugs.name != "NYSTATIN")]
```

SQLite turns `X REGEXP Y` into a call `regexp(Y, X)`, so the function receives the pattern first (SQLite, n.d.-a, §5). Both filters return the eight statin products, the seven single statins and the combination with ezetimibe. The numbers from this page's own queries, these two filters included, are computed and asserted by `tools/experiments/data-science/sql-operators-and-clauses.py` in the site's repository, which builds the database with `sqldata.py`.

## References

- Microsoft (n.d.). TOP (Transact-SQL). https://learn.microsoft.com/en-us/sql/t-sql/queries/top-transact-sql. Accessed 24 December 2026.
- MySQL (n.d.-a). String comparison functions and operators. *MySQL 8.4 Reference Manual*. https://dev.mysql.com/doc/refman/8.4/en/string-comparison-functions.html
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Blood Pressure (BPX_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPX_J.htm. Accessed 24 December 2026.
- Oracle (n.d.). SELECT. *Oracle Database SQL Language Reference, 23ai*. https://docs.oracle.com/en/database/oracle/oracle-database/23/sqlrf/SELECT.html. Release 26 documentation served at this URL; accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-a). Pattern matching. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/functions-matching.html. Version 19, accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-b). Sorting rows (ORDER BY). *PostgreSQL documentation*. https://www.postgresql.org/docs/current/queries-order.html. Version 19, accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-c). SELECT. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/sql-select.html. Version 19, accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-d). LIMIT and OFFSET. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/queries-limit.html. Version 19, accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-e). Collation support. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/collation.html. Version 19, accessed 24 December 2026.
- SQLite (n.d.-a). SQL language expressions. https://sqlite.org/lang_expr.html. Accessed 24 December 2026.
- SQLite (n.d.-b). NULL handling in SQLite versus other database engines. https://sqlite.org/nulls.html. Accessed 24 December 2026.
- SQLite (n.d.-c). The SELECT statement. https://sqlite.org/lang_select.html. Accessed 24 December 2026.
- SQLite (n.d.-d). Release history. https://sqlite.org/changes.html. Accessed 24 December 2026.
- SQLite (n.d.-e). Built-in scalar SQL functions. https://sqlite.org/lang_corefunc.html. Accessed 24 December 2026.
