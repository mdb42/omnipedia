---
title: Simple SQL Queries
summary: Reading one table with SELECT, FROM and WHERE, on the NHANES 2017-2018 database in SQLite 3.49.1. Computed columns, with body mass index recomputed for 8,005 people; integer division across dialects; operator precedence, where one pair of parentheses moves a count from 3,831 to 2,742, exactly the 1,089 men aged 60 and over; NULL and three-valued logic, derived as minimum and maximum, which makes a condition and its negation miss 1,231 people; SQLite's quotes and its comparisons of numbers with text; the logical order of clauses; and one query run with two plans.
tags: data science, SQL, SELECT, WHERE, operators, operator precedence, NULL, three-valued logic, SQLite, PostgreSQL, query plan, NHANES
parent: databases
---

A query reads one table with `FROM`, keeps the rows whose `WHERE` condition is true (not false, not NULL) and computes columns in `SELECT`: body mass index recomputed in SQL and rounded to one decimal matches the published value for all 8,005 NHANES 2017-2018 people with weight, height and BMI recorded. Integers divide by truncation toward zero in SQLite, PostgreSQL and SQL Server (`7 / 2` is 3) but not in MySQL. `AND` binds before `OR`: moving one pair of parentheses changes a count from 3,831 to 2,742, a difference proved to be exactly the 1,089 men aged 60 and over. Any comparison with NULL is unknown, so a condition and its negation together miss the 1,231 people with no income ratio; `IS NULL` finds them, and a condition, its negation and its NULL test split any table exactly. An index changed the plan, not the rows returned. Limits: queries ran on SQLite 3.49.1 only; other dialects are described from their documentation, not run.

The NHANES database's table of people, `person`, holds one row for each of the 9,254 people in the National Health and Nutrition Examination Survey of 2017-2018, with their sex, their age and the ratio of their family's income to the poverty line. Two questions about it go wrong in SQL without any error. Asked for the women and girls who are either 60 and over or under 18, a one-line query returns 2,742 people when written with a pair of parentheses and 3,831 when written without them. Asked for the people whose income ratio is missing, `WHERE income_ratio = NULL` returns none, although the ratio is missing for 1,231 people. Both queries are valid SQL, and each answers exactly a question other than the one meant.

A **query** is a statement that describes a result table: `FROM` names the table to read, `WHERE` keeps the rows for which a condition is true, and `SELECT` says which columns, or values computed from them, to return. It does not say how to find the rows; the database chooses the method. What a query means is settled by its text under SQL's rules: which operators bind first, how a condition treats a missing value, how a quoted word is read. The database rejects text that breaks the grammar, but it has no way to tell a valid query that asks the wrong question from one that asks the right one, so those rules are what a reader of SQL has to know.

This article assumes the NHANES database and the kinds of missing value described in [[relational-databases|Relational Databases]]. It is the home of `SELECT`, `FROM` and `WHERE` on one table, operator precedence, SQL's three-valued logic, and SQLite's rules for quotes and for comparing numbers with text. It follows the SQLite documentation: SQL Language Expressions §2 for operators, The SELECT Statement §§1–2 for the clauses, Datatypes In SQLite §4.2 for comparisons and Quirks §§8 and 13 for quotes and literals. Every query on the page was run on SQLite 3.49.1, the version in Python 3.13.5. Notes on PostgreSQL, SQL Server and Oracle come from their documentation, read on 24 December 2026, and the note on MySQL cites its manual (not reread this time); none of them was run.

## SELECT, FROM and WHERE on one table

A query on one table names the table in `FROM`, filters its rows in `WHERE` and chooses its columns in `SELECT`. A first query against the `person` table asks for the adults:

```sql
SELECT seqn, sex, age
FROM person
WHERE age >= 18
ORDER BY seqn
LIMIT 3;
```

| seqn | sex | age |
|---|---|---|
| 93705 | female | 66 |
| 93706 | male | 18 |
| 93708 | female | 66 |

The statement has the shape of almost every SQL query. The last two lines sort the result by the survey number `seqn` and keep the first three rows; [[sql-operators-and-clauses|Special Operators and Clauses]] covers both. Without them the query returns all 5,856 people aged 18 or over, in no promised order.

The `SELECT` list names the columns of the result, in the order wanted. `SELECT *` returns all columns of the table. It is convenient for a first look and fragile in code that is kept, because the result changes shape when a column is added to the table.

### Computed columns

A `SELECT` list may contain expressions as well as columns. The `exam` table stores weight in kilograms, height in centimeters and the published body mass index, BMI, which is weight divided by the square of height in meters. A query can recompute it:

```sql
SELECT seqn, weight, height, bmi,
       weight / ((height / 100) * (height / 100)) AS bmi_computed
FROM exam
ORDER BY seqn
LIMIT 3;
```

| seqn | weight | height | bmi | bmi_computed |
|---|---|---|---|---|
| 93703 | 13.7 | 88.6 | 17.5 | 17.452 |
| 93704 | 13.9 | 94.2 | 15.7 | 15.664 |
| 93705 | 79.5 | 158.3 | 31.7 | 31.725 |

The computed column is shown rounded to three decimals. The expression is evaluated once for each row, with the column names replaced by that row's values: for person 93703, $13.7 / 0.886^2 = 17.452$. `AS` names the computed column. Without it, the SQLite documentation says that the name of a result column "is unspecified and may change from one release of SQLite to the next" (SQLite, n.d.-g); SQLite 3.49.1 uses the expression's text as written, such as `7 / 2`. Code that reads a computed column by name should therefore give it one.

Rounded to one decimal, the computed value agrees with the published `bmi` for all 8,005 of the 8,704 rows of `exam` that have a weight, a height and a BMI, the same check that [[enriching-data|Enriching Data]] makes in pandas. A recomputed value that agrees with a published one checks both the formula and the reading of the units.

The result of a query is itself a table, with named columns and rows, but it is not stored anywhere. Because it is a table, a query can be used inside another query wherever a table is expected, the subject of [[sql-subqueries|Subqueries]].

## Integer division and other arithmetic that differs between dialects

SQL has the arithmetic operators `+`, `-`, `*`, `/` and `%` (remainder), and division of integers is where dialects first part ways. In SQLite 3.49.1:

| Expression | SQLite result |
|---|---|
| `7 / 2` | 3 |
| `7 / 2.0` | 3.5 |
| `CAST(7 AS REAL) / 2` | 3.5 |
| `7 % 2` | 1 |
| `-7 / 2` | -3 |

When both operands are integers, SQLite divides as integers: "Integer divide yields an integer result, truncated toward zero" (SQLite, n.d.-c, §2), which is why `-7 / 2` is $-3$ and not $-4$. PostgreSQL's documentation states the same rule for integral types, with `5 / 2` giving 2 (PostgreSQL Global Development Group, n.d.-a, Table 9.4), and SQL Server's states that an integer divided by an integer is an integer "that has any fractional part of the result truncated" (Microsoft, n.d.-a). MySQL does not: its `/` returns a decimal, and it has a separate operator, `DIV`, for integer division (MySQL, n.d.-a). Writing one operand as a real number, `2.0`, or converting it with `CAST`, gives real division in SQLite, as the table shows, and in PostgreSQL, whose documentation gives `5.0 / 2` as 2.5000000000000000.

Truncation is useful on purpose and harmful by accident. On purpose, `age / 10 * 10` turns an age into its decade. By accident, a proportion computed as a count divided by a count comes out as 0, an error that [[sql-aggregate-functions|Aggregate Functions]] shows on this database.

Some notations differ more. String concatenation is `||` in SQLite, PostgreSQL and Oracle (SQLite, n.d.-c, §2; PostgreSQL Global Development Group, n.d.-d, Table 9.9; Oracle, n.d.). There is no common exponentiation operator: `^` raises to a power in PostgreSQL (PostgreSQL Global Development Group, n.d.-a, Table 9.4), means bitwise exclusive or in SQL Server (Microsoft, n.d.-b), and is a syntax error in SQLite 3.49.1 (`unrecognized token: "^"`), as it was in SQLite 3.38.4. PostgreSQL and SQLite both have the function `POWER(x, y)`. SQLite's mathematical functions exist only when SQLite is compiled with the option that enables them (SQLite, n.d.-h, §1); both builds tried here, SQLite 3.49.1 in Python 3.13.5 and SQLite 3.38.4 in Python 3.11.0 (run separately), have them: `POWER(2, 3)` gives 8.0 in each.

## Operator precedence: AND binds before OR

The comparison operators are `=`, `<>` (also written `!=`), `<`, `<=`, `>` and `>=`. Equality is a single `=`, not Python's `==`, although SQLite accepts both (SQLite, n.d.-c, §2). Comparisons work on text as well as numbers, but text compares character by character, so `'10' < '9'` is true in SQLite 3.49.1: the character 1 sorts before 9. A number stored as text sorts like text, which is one reason column types matter.

The logical operators `AND`, `OR` and `NOT` combine conditions, and the order in which operators bind decides what a condition means. The table gives the levels of SQLite's documentation (SQLite, n.d.-c, §2) and, beside them, those of PostgreSQL's table of precedence (PostgreSQL Global Development Group, n.d.-c, §4.1.6, Table 4.2), each numbered from the tightest. Operators on the same level of one dialect share a number. PostgreSQL's table also has levels for `.`, `::`, `[ ]` and `AT`, which SQLite lacks; a dash marks an operator that a dialect's table does not list.

| Operators | SQLite level | PostgreSQL level |
|---|---|---|
| prefix `-` and `+` | 1 (with `~`) | 4 |
| `COLLATE` | 2 | 5 |
| `||` (concatenation) | 3 (with `->`, `->>`) | 10 (all other operators) |
| `^` | none (a syntax error) | 7 |
| `*`, `/`, `%` | 4 | 8 |
| `+`, `-` | 5 | 9 |
| `&`, `|`, `<<`, `>>` | 6 | 10 (all other operators) |
| `ESCAPE` | 7 | - |
| `<`, `<=`, `>`, `>=` | 8 | 12 |
| `=`, `<>` | 9 (with `==`, `!=`, `IS`, `IS NOT`) | 12 |
| `IS DISTINCT FROM` | 10 | 13 (with `IS`, `ISNULL`, `NOTNULL`) |
| `BETWEEN` | 11 | 11 |
| `IN`, `LIKE` | 12 (with `MATCH`, `REGEXP`, `GLOB`) | 11 (with `ILIKE`, `SIMILAR`) |
| `ISNULL`, `NOTNULL` | 13 | 13 |
| `NOT` | 14 | 14 |
| `AND` | 15 | 15 |
| `OR` | 16 | 16 |

In both, arithmetic binds before comparison, so `weight / 2 > 40` compares half the weight with 40, as intended, and the last three levels are `NOT`, then `AND`, then `OR`. Elsewhere the dialects differ. PostgreSQL puts `+` and `-` above `||`, which falls among "all other native and user-defined operators", and all six comparison operators on one level. So `'age ' || 40 + 2` is `'age ' || 42` there, the text `age 42` by that table, since PostgreSQL's `||` accepts a number when the other operand is text, as in its example `'Value: ' || 42` (PostgreSQL Global Development Group, n.d.-d, Table 9.9); this was read, not run. SQLite 3.49.1 reads the same expression as `('age ' || 40) + 2` and returns 2. In the addition, the text `age 40` is an operand "that does not look in any way numeric" and so "is converted to 0" (SQLite, n.d.-b, §5); a text with a numeric prefix is not, and `'40 age' + 2` gives 42.

The trap is `AND` and `OR`. Suppose the question is how many people are women or girls who are either 60 and over or under 18:

```sql
SELECT COUNT(*) FROM person
WHERE age >= 60 OR age < 18 AND sex = 'female';      -- 3,831

SELECT COUNT(*) FROM person
WHERE (age >= 60 OR age < 18) AND sex = 'female';    -- 2,742
```

The first query binds `AND` first and means "60 and over, or a girl under 18": the 2,150 people aged 60 and over of both sexes plus the 1,681 girls, 3,831 in all. Tracing one row shows the difference. Person 93713 is a man aged 67. In the first query, `age < 18 AND sex = 'female'` is false for him, and `age >= 60 OR false` is true, so he is counted. In the second, `age >= 60 OR age < 18` is true, and `true AND sex = 'female'` is false, so he is not. Only the parenthesized version answers the question. Both run without error, and the wrong one returns a plausible number. Worked problem 2 proves that the two counts differ by exactly the men aged 60 and over. Parentheses cost nothing and remove the question of precedence, which is why careful SQL writes them whenever `AND` and `OR` are mixed.

## NULL and three-valued logic in WHERE

`WHERE` keeps a row when its condition is true. The SQLite documentation states the rule: "Rows are excluded from the result if the WHERE clause evaluates to either false or NULL" (SQLite, n.d.-e, §2.3). A condition in SQL can therefore have three values, not two: true, false and NULL, read as unknown.

### Comparisons with NULL

`NULL` marks a missing value ([[relational-databases|Relational Databases]] describes the kinds of missing value it stands for in this database). Any comparison with it returns `NULL`, because nothing is known about the missing value. That includes comparing `NULL` with `NULL`. In SQLite 3.49.1:

| Expression | Result |
|---|---|
| `NULL = NULL` | NULL |
| `NULL <> NULL` | NULL |
| `NULL IS NULL` | 1 (true) |
| `1 + NULL` | NULL |
| `NULL * 0` | NULL |

Arithmetic with `NULL` is also `NULL`, even multiplication by zero. SQLite's documentation says that its operators "generally evaluate to NULL when any operand is NULL", with stated exceptions for `AND`, `OR`, `IS` and `IS NOT`, "in accordance with the SQL92 standard" (SQLite, n.d.-c, §2). Because the standards documents seemed ambiguous to them, the SQLite developers had a test script run on other engines in May 2002, with corrections recorded in July 2003, so that SQLite would work like them. On adding to NULL, multiplying NULL by zero, `null OR true` and `not (null AND false)`, every engine in their table (PostgreSQL, Oracle, Informix, DB2, Microsoft SQL Server, Firebird and others) agreed, except that MySQL 3.23.41 did not give true for `not (null AND false)` (SQLite, n.d.-d).

The consequence for queries is immediate. The ratio of family income to the poverty line is missing for 1,231 people, but a query that looks for them with `=` finds none:

```sql
SELECT COUNT(*) FROM person WHERE income_ratio = NULL;    -- 0
SELECT COUNT(*) FROM person WHERE income_ratio IS NULL;   -- 1,231
```

`income_ratio = NULL` is unknown for every row, so no row is kept. Testing for a missing value needs `IS NULL` and `IS NOT NULL`, which never return NULL.

### The truth tables

When conditions are combined, `AND`, `OR` and `NOT` extend to the third value by one rule: if the result would be the same whatever the unknown value turned out to be, the result is that value; otherwise it is unknown. `TRUE OR unknown` is true, because an `OR` with one true side is true either way. `FALSE AND unknown` is false. `TRUE AND unknown` is unknown, because the answer depends on the missing value. SQLite 3.49.1 computes the full tables (1 is true, 0 false):

| p | q | p AND q | p OR q | NOT p |
|---|---|---|---|---|
| 1 | 1 | 1 | 1 | 0 |
| 1 | 0 | 0 | 1 | 0 |
| 1 | NULL | NULL | 1 | 0 |
| 0 | 1 | 0 | 1 | 1 |
| 0 | 0 | 0 | 0 | 1 |
| 0 | NULL | 0 | NULL | 1 |
| NULL | 1 | NULL | 1 | NULL |
| NULL | 0 | 0 | NULL | NULL |
| NULL | NULL | NULL | NULL | NULL |

These are the tables of the strong three-valued logic that Kleene (1952, §64) gives for predicates that may be undefined; he describes them as "the strongest possible regular extensions of the classical 2-valued tables" (p. 335). Worked problem 1 proves that they are the minimum, the maximum and the complement of the values 1, ½ and 0.

### A condition and its negation do not cover every row

In two-valued logic, every row satisfies either a condition or its negation. In SQL, rows where the condition is unknown satisfy neither:

```sql
SELECT COUNT(*) FROM person WHERE income_ratio < 1;          -- 1,837
SELECT COUNT(*) FROM person WHERE NOT (income_ratio < 1);    -- 6,186
SELECT COUNT(*) FROM person
WHERE income_ratio < 1 OR NOT (income_ratio < 1);            -- 8,023
```

1,837 people live below the poverty line and 6,186 at or above it, 8,023 together; the remaining 1,231 of the 9,254 are in neither group, and even the condition "below or not below" excludes them. The same happens with `<>`. A query for everyone whose income ratio is not at the top code of 5 returns 6,815 rows and silently drops the 1,231 people whose ratio is unknown. Whether they belong in the answer is a question about the analysis, not about SQL, but the query has to answer it one way or the other. Writing `income_ratio <> 5 OR income_ratio IS NULL`, or in SQLite the shorter `income_ratio IS NOT 5`, includes them (8,046 rows). SQLite's documentation calls the compact `IS` and `IS NOT` between two values an SQLite extension, and names `IS DISTINCT FROM` and `IS NOT DISTINCT FROM` as the forms most other engines need (SQLite, n.d.-c, §2). SQLite accepts `IS DISTINCT FROM` from version 3.39.0 (SQLite, n.d.-f): SQLite 3.49.1 returns the same 8,046 rows with it, and SQLite 3.38.4, run separately with Python 3.11.0, rejects it with `near "DISTINCT": syntax error`. PostgreSQL's table of precedence lists `IS DISTINCT FROM` among its operators (PostgreSQL Global Development Group, n.d.-c, Table 4.2).

The practical rule is to decide, for every condition on a column that can be NULL, which side the NULL rows should fall on, and to say so in the query. [[sql-operators-and-clauses|Special Operators and Clauses]] shows the same trap with `NOT IN`, where it can make a query return nothing at all.

## Quotes, literals and comparisons between numbers and text

Text literals take single quotes: `sex = 'male'`. SQLite's documentation states the standard's rule: "The SQL standard requires double-quotes around identifiers and single-quotes around string literals" (SQLite, n.d.-a, §8). Identifiers are the names of tables and columns, and quoting one allows a name that would otherwise be illegal, such as a column called `"All Cause"`. SQLite also reads a double-quoted word as a string when it matches no column, a choice its documentation traces to compatibility with MySQL 3.x. A misspelled column in double quotes is therefore not an error:

```sql
SELECT COUNT(*) FROM person WHERE "sexx" = 'male';   -- 0, no error
SELECT COUNT(*) FROM person WHERE sexx = 'male';     -- Error: no such column: sexx
```

The first query compares the string `'sexx'` with `'male'` for every row and returns 0, where the correctly spelled `sex = 'male'` finds 4,557 men. The SQLite documentation calls this a "misfeature" that "lures developers who are new to the SQL language into the bad habit of using double-quoted string literals", and recommends disabling it when SQLite is compiled (SQLite, n.d.-a, §8); in the Python 3.13.5 build used here it is enabled. In PostgreSQL a double-quoted name is a "delimited identifier" (PostgreSQL Global Development Group, n.d.-c, §4.1.1), so by its documentation both queries name the missing column `sexx`. Single quotes for strings and double quotes only for identifiers is the habit that works in both.

Comparisons between numbers and text follow each product's type rules. In SQLite, `1 = '1'` is false, because an integer is not a string, and the documentation adds that "Every other major SQL database engine says this is true" (SQLite, n.d.-a, §13). But when one side is a column with a numeric type, SQLite first converts a text operand that looks like a number (SQLite, n.d.-b, §4.2), so `age = '80'` and `age = 80` both find the 427 people recorded as 80. The two rules give opposite answers to what looks like the same comparison, which is a reason to compare numbers with numbers. Worked problem 3 shows the reverse case, numbers stored as text.

## The order in which clauses take effect

A query is written `SELECT ... FROM ... WHERE ...`, but its parts take effect in a different order. Logically, `FROM` comes first and produces the input rows; `WHERE` filters them; then `SELECT` computes the output columns for each surviving row; then `ORDER BY` sorts and `LIMIT` cuts. The SQLite documentation describes the result in this sequence of steps, with the caution that "this is purely illustrative - in practice neither SQLite nor any other SQL engine is required to follow this or any other specific process" (SQLite, n.d.-e, §1). What is fixed is the result, not the procedure. [[sql-aggregate-functions|Aggregate Functions]] adds grouping to the sequence and gives it in full.

The order explains a rule that PostgreSQL enforces: a column alias defined in `SELECT` cannot be used in `WHERE`, because `WHERE` takes effect before the alias exists. PostgreSQL's documentation says that an output column's name can be used in `ORDER BY` and `GROUP BY` "but not in the WHERE or HAVING clauses; there you must write out the expression instead" (PostgreSQL Global Development Group, n.d.-b, "SELECT List"). SQLite 3.49.1 does not enforce the rule: it accepts the following query and returns the four people whose computed BMI exceeds 70:

```sql
SELECT seqn, weight / ((height / 100) * (height / 100)) AS bmi_computed
FROM exam
WHERE bmi_computed > 70;
```

The portable form repeats the expression in `WHERE`, or computes it in a subquery or common table expression and filters outside ([[sql-subqueries|Subqueries]]). An alias can be used in `ORDER BY`, which comes after `SELECT`: SQLite 3.49.1 accepts it, PostgreSQL's documentation allows it, and the same documentation notes that in the SQL-92 standard "an ORDER BY clause can only use output column names or numbers" (PostgreSQL Global Development Group, n.d.-b, Compatibility, "Namespace Available to GROUP BY and ORDER BY").

## One query, two plans: what an index changes

A query describes a result, not a method. The database's query planner chooses the method, and SQLite reports its choice when a query is prefixed with `EXPLAIN QUERY PLAN`, in a line that begins with `SCAN` for a full-table scan or `SEARCH` when only a subset of the rows is visited (SQLite, n.d.-i, §1.1). For the query

```sql
SELECT seqn, bmi FROM exam WHERE bmi > 70;
```

the plan on the table as built is `SCAN exam`: read every one of the 8,704 rows and test each. After `CREATE INDEX exam_bmi ON exam (bmi)`, the plan for the unchanged query becomes `SEARCH exam USING COVERING INDEX exam_bmi (bmi>?)`. An SQLite index is a second table that stores each row's indexed value followed by its rowid, sorted by the value (SQLite, n.d.-j, §1.3); because `seqn` is the `INTEGER PRIMARY KEY`, it is the rowid, so the index holds every column the query needs and is called covering (SQLite, n.d.-j, §1.7). The search finds the first entry above 70 by binary search and reads on from there. Both plans returned the same four people, in different orders, as [[relational-databases|Relational Databases]] shows.

No time was measured here. SQLite's documentation puts the cost of a lookup by binary search proportional to $\log N$ for a table of $N$ rows, against $N$ for a full scan (SQLite, n.d.-j, §1.2), so the gap grows with the table, and it is obtained without changing the query. The query's text fixes the rows; the planner fixes only the work, which is the separation that [[relational-databases|Relational Databases]] calls data independence. When a query is slow, its plan is the first thing to read: `EXPLAIN QUERY PLAN` in SQLite, `EXPLAIN` in PostgreSQL (PostgreSQL Global Development Group, n.d.-e).

## Comments and layout

Two hyphens start a comment that runs to the end of the line, and `/* ... */` encloses a comment that can span lines; SQLite treats both as whitespace, and they do not nest (SQLite, n.d.-k); in PostgreSQL, block comments nest, "as specified in the SQL standard but unlike C" (PostgreSQL Global Development Group, n.d.-c, §4.1.5). Commenting out a line is a common way to try a query with and without a condition:

```sql
SELECT seqn, age      -- the person and age
FROM person
-- WHERE age >= 18
ORDER BY age DESC, seqn;
```

With the condition commented out, this query returns all 9,254 people, oldest first. Keywords are not case-sensitive and line breaks are ignored, so layout is for readers (PostgreSQL Global Development Group, n.d.-c, §4.1.1, states the first for PostgreSQL). The convention used in these articles, keywords in capitals and each clause on its own line, makes the structure of a query visible at a glance. A semicolon ends a statement. Python's `sqlite3` runs a single statement per call to `execute` and raises an error if given more than one (Python Software Foundation, n.d.). A trailing semicolon is optional there: with Python 3.13.5, a query gives the same rows with and without one.

## Terms used on this page

- **Query**: a `SELECT` statement, which describes a result table and changes nothing.
- **Expression**: operators, operands and parentheses that evaluate to one value for each row.
- **Operator precedence**: the order in which operators bind when an expression has no parentheses.
- **NULL**: the marker of a missing value; a comparison with it is unknown.
- **Three-valued logic**: the logic of true, false and unknown that SQL's conditions follow.
- **Literal**: a value written in the query, such as `'male'` or `80`.
- **Identifier**: the name of a table or column; in standard SQL it may be put in double quotes.
- **Affinity**: in SQLite, a column's preferred type, which decides how values are converted when stored and compared.
- **Alias**: a name given to a result column with `AS`.
- **Query plan**: the method the database chooses to compute a query, shown by `EXPLAIN QUERY PLAN` in SQLite.
- **Index**: a stored copy of one or more columns, sorted, with a pointer to each row; **covering** when it holds every column a query needs.

## Worked problems

The three problems prove the logic behind the article's examples and show one more failure of the same kind. The review-pass and fix-round blocks of `simple-sql-queries.py` check each on SQLite 3.49.1.

**Problem 1 (the three-valued truth tables as minimum and maximum).** Show that SQL's `AND`, `OR` and `NOT` are the minimum, the maximum and the complement when true, unknown and false are given the values 1, ½ and 0, and use this to prove that a condition, its negation and its NULL test split any table exactly.

*Approach.* The rule stated with the truth tables is: if the result would be the same whatever the unknown value turned out to be, the result is that value; otherwise it is unknown. Check the rule against the formulas case by case, then read the consequences off the formulas.

*AND.* If either operand is false, the conjunction is false whatever the other is, and the minimum is 0. If both are true, both give 1. Otherwise neither is false and at least one is unknown, so the minimum is ½; and replacing the unknown operands by true gives true while replacing one of them by false gives false, so the rule gives unknown as well. *OR.* If either operand is true, the disjunction is true whatever the other is, and the maximum is 1. If both are false, both give 0. Otherwise neither is true and at least one is unknown, so the maximum is ½; replacing the unknown operands by false gives false while replacing one of them by true gives true, so the rule gives unknown. *NOT.* Negation exchanges true and false and leaves unknown unknown, which is $1 - p$. SQLite's results agree with the formulas on all nine pairs of operands. These are the tables of the strong three-valued logic of Kleene (1952, §64), who credits them to a paper of his from 1938.

*Consequences.* Two of the usual laws survive and one does not. De Morgan's laws hold, because $1 - \min(p, q) = \max(1 - p, 1 - q)$, and SQLite confirms that `NOT (p AND q)` and `NOT p OR NOT q` agree in all nine cases. The law of the excluded middle fails: $\max(p, 1 - p) = \tfrac{1}{2}$ when $p = \tfrac{1}{2}$, so `p OR NOT p` is unknown for a row where `p` is unknown, which is why the query "below or not below" the poverty line still excluded 1,231 people. For any condition $p$ and any row, exactly one of `p`, `NOT p` and `(p) IS NULL` is true, since the row's value of $p$ is exactly one of 1, 0 and ½. Counting rows therefore gives, for every condition,

$$\#\{p\} + \#\{\text{NOT } p\} + \#\{p \text{ IS NULL}\} = N,$$

where $\#\{\cdot\}$ is the number of rows for which a condition is true and $N$ the number of rows in the table. For `income_ratio < 1` the three counts are 1,837, 6,186 and 1,231, and for `income_ratio <> 5` they are 6,815, 1,208 and 1,231; both sum to the 9,254 people. The identity is a cheap check to run on any important filter.

**Problem 2 (what the misplaced parentheses cost).** The two queries for women and girls 60 and over or under 18 returned 3,831 without parentheses and 2,742 with them. Prove that the difference is exactly the number of men aged 60 and over.

*Approach.* Write $A$ for `age >= 60`, $B$ for `age < 18` and $C$ for `sex = 'female'`. Neither column is ever NULL here, so ordinary two-valued logic applies. Because `AND` binds first, the first query is $A \lor (B \land C)$; the second is $(A \lor B) \land C$.

*Solution.* By distribution, $(A \lor B) \land C = (A \land C) \lor (B \land C)$. Both disjuncts imply $A \lor (B \land C)$, so every row the second query keeps, the first keeps too. A row kept by the first and not the second satisfies $A \lor (B \land C)$ but neither $A \land C$ nor $B \land C$. It cannot satisfy $B \land C$, so it satisfies $A$; and since it fails $A \land C$, it fails $C$. Conversely a row satisfying $A \land \lnot C$ is kept by the first query and fails both disjuncts of the second. The difference is therefore exactly $A \land \lnot C$, the men aged 60 and over. On the data there are 1,089 of them, and $3{,}831 - 2{,}742 = 1{,}089$. The second count splits as well: $A$ and $B$ cannot both hold, so $(A \land C) \lor (B \land C)$ is a disjoint union of 1,061 women aged 60 and over and 1,681 girls, 2,742 in all. The proof holds on any data in which `age` and `sex` are never NULL; the numbers only confirm it.

**Problem 3 (numbers stored as text).** In SQLite `'10' < '9'` is true. What happens to queries on age if the column is stored as text, and what restores the right answers?

*The experiment.* Copy `seqn` and `age` into a table whose `age` column is declared `TEXT`, with every age converted to a string, and rerun three queries. `MAX(age)` returns `'9'`, not `'80'`, because text compares character by character and `'9'` sorts after every string beginning with 1 to 8. Sorted, the ages begin `'0'`, `'1'`, `'10'`, `'11'`. The condition `age > 18` counts 7,224 people where the numeric column gives 5,712.

*Why the count changes by 1,512.* SQLite converts the operands of a comparison by their affinity before comparing (SQLite, n.d.-b, §4.2). A column with `TEXT` affinity compared with a number that has no affinity turns the number into text, so `age > 18` becomes the text comparison `age > '18'`, and the two queries return the same 7,224. As text, every two-digit age from 19 up still exceeds `'18'`, and 10 to 17 still do not. The one-digit ages 2 to 9 are the difference: each is greater than `'18'` as a string, because its first character exceeds 1, and 1,512 people have such an age. The count rises by exactly that number.

*What works.* Equality is unaffected in this direction, since `age = 80` converts 80 to `'80'` and still finds the 427 people recorded at 80. `CAST(age AS INTEGER) > 18` restores the count of 5,712. So does copying the text into a column declared `INTEGER`, which converts each well-formed number to an integer as it is stored (SQLite, n.d.-b, §3); in SQLite 3.49.1 that copy again gives 5,712. A `STRICT` table goes further: its `INTEGER` column accepts the numeric strings as integers but rejects a value such as `'x'` with "cannot store TEXT value in INTEGER column" ([[relational-databases|Relational Databases]] describes `STRICT` tables). The rule that came out of the comparisons of numbers with text applies here too: compare numbers with numbers, and give numeric data a numeric type.

## A query answers the question its text states

A valid query always answers some question: the one its text states under SQL's rules, which the database applies without comment. Every wrong answer on this page was of that kind. A missing pair of parentheses counted 1,089 men in a question about women and girls, because `AND` binds before `OR`. A comparison with NULL dropped 1,231 people from a condition and from its negation alike, because SQL's logic has a third value and `WHERE` keeps only true. A misspelled column in double quotes became a string in SQLite and matched nothing, and ages stored as text compared as text. None raised an error. Each can be exposed by a check from outside the query: the counting identity of Worked problem 1, which any filter can be held to; a count set beside one known to be right, as 0 beside the 4,557 men; a recomputed value set beside a published one. The method is another matter. The same query returned the same four rows with and without an index; the text fixes the result, and the planner chooses only the work.

[[sql-operators-and-clauses|Special Operators and Clauses]] adds `IN`, `BETWEEN`, `LIKE` and `CASE` and the clauses that shape a result, `DISTINCT`, `ORDER BY` and `LIMIT`, and shows the three-valued logic of this article at work in `NOT IN`. [[sql-aggregate-functions|Aggregate Functions]] shows how `COUNT`, `SUM` and `AVG` treat NULL and gives the full logical order of a query with grouping. An SQLite index, a list of values sorted for binary search with the rows that hold them, plays the part that the sorted dictionary and postings play in a search engine's [[inverted-index|inverted index]], with one difference: the database index has one entry per row, where the inverted index gathers all the documents of a term into one list.

## In Python

```python
import sqlite3

con = sqlite3.connect("nhanes.db")
rows = con.execute("""
    SELECT seqn, sex, age
    FROM person
    WHERE age >= ? AND income_ratio IS NOT NULL
""", (18,)).fetchall()

con.execute("EXPLAIN QUERY PLAN SELECT seqn FROM exam WHERE bmi > 70").fetchall()
```

The `?` is a placeholder for a value supplied separately, the safe way to put Python values into a query, explained with the rest of the `sqlite3` interface in [[sql-queries-in-python|Queries in Python]]. The numbers in this article are computed by `tools/experiments/data-science/simple-sql-queries.py` in the site's repository, which builds the database from the public NHANES files with `sqldata.py`.

## References

- Kleene, S. C. (1952). *Introduction to Metamathematics*. North-Holland. Consulted in the 1971 printing (Wolters-Noordhoff and North-Holland); §64, pp. 332–335.
- Microsoft (n.d.-a). / (Division) (Transact-SQL). https://learn.microsoft.com/en-us/sql/t-sql/language-elements/divide-transact-sql Accessed 24 December 2026.
- Microsoft (n.d.-b). ^ (Bitwise exclusive OR) (Transact-SQL). https://learn.microsoft.com/en-us/sql/t-sql/language-elements/bitwise-exclusive-or-transact-sql Accessed 24 December 2026.
- MySQL (n.d.-a). Arithmetic operators. *MySQL 8.4 Reference Manual*. https://dev.mysql.com/doc/refman/8.4/en/arithmetic-functions.html
- Oracle (n.d.). Concatenation operator. *Oracle Database SQL Language Reference*, release 23. https://docs.oracle.com/en/database/oracle/oracle-database/23/sqlrf/Concatenation-Operator.html Accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-a). Mathematical functions and operators. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/functions-math.html Accessed 24 December 2026 (PostgreSQL 19).
- PostgreSQL Global Development Group (n.d.-b). SELECT. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/sql-select.html Accessed 24 December 2026 (PostgreSQL 19).
- PostgreSQL Global Development Group (n.d.-c). Lexical structure. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/sql-syntax-lexical.html Accessed 24 December 2026 (PostgreSQL 19).
- PostgreSQL Global Development Group (n.d.-d). String functions and operators. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/functions-string.html Accessed 24 December 2026 (PostgreSQL 19).
- PostgreSQL Global Development Group (n.d.-e). EXPLAIN. *PostgreSQL documentation*. https://www.postgresql.org/docs/current/sql-explain.html Accessed 24 December 2026 (PostgreSQL 19).
- Python Software Foundation (n.d.). sqlite3: DB-API 2.0 interface for SQLite databases. *Python 3.13 documentation*. https://docs.python.org/3.13/library/sqlite3.html Accessed 24 December 2026.
- SQLite (n.d.-a). Quirks, caveats, and gotchas in SQLite. https://sqlite.org/quirks.html Accessed 24 December 2026.
- SQLite (n.d.-b). Datatypes in SQLite. https://sqlite.org/datatype3.html Accessed 24 December 2026 (page last updated 5 December 2026).
- SQLite (n.d.-c). SQL language expressions. https://sqlite.org/lang_expr.html Accessed 24 December 2026 (page last updated 14 August 2026).
- SQLite (n.d.-d). NULL handling in SQLite versus other database engines. https://sqlite.org/nulls.html Accessed 24 December 2026 (page last updated 18 April 2022).
- SQLite (n.d.-e). The SELECT statement. https://sqlite.org/lang_select.html Accessed 24 December 2026 (page last updated 5 December 2026).
- SQLite (n.d.-f). Release 3.39.0 on 2022-06-25. https://sqlite.org/releaselog/3_39_0.html Accessed 24 December 2026.
- SQLite (n.d.-g). Column names in a result set. https://sqlite.org/c3ref/column_name.html Accessed 24 December 2026.
- SQLite (n.d.-h). Built-in mathematical SQL functions. https://sqlite.org/lang_mathfunc.html Accessed 24 December 2026 (page last updated 2 February 2026).
- SQLite (n.d.-i). EXPLAIN QUERY PLAN. https://sqlite.org/eqp.html Accessed 24 December 2026 (page last updated 31 May 2025).
- SQLite (n.d.-j). Query planning. https://sqlite.org/queryplanner.html Accessed 24 December 2026 (page last updated 22 March 2026).
- SQLite (n.d.-k). SQL comment syntax. https://sqlite.org/lang_comment.html Accessed 24 December 2026 (page last updated 18 November 2026).
