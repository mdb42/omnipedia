---
title: Queries in Python
summary: Running SQL from Python, on the NHANES 2017-2018 database in SQLite. A drug search built by string formatting, where one crafted name returns all 666 drugs and another the ages of all 9,254 participants; the DB-API's connections and cursors, the fetch methods and what rowcount reports; placeholders, why they stop injection, why doubling quotes does not, and why table names need an allow-list; pandas.read_sql and the column types it infers from the values; transactions under each of sqlite3's settings, only some of which undo a failed two-step update; and SQLAlchemy's engine.
tags: data science, SQL, Python, sqlite3, DB-API, PEP 249, parameterized queries, SQL injection, pandas, read_sql, transactions, SQLAlchemy, NHANES
parent: databases
---

Values belong in a query as parameters bound to placeholders, never formatted into its text. On an in-memory copy of the NHANES 2017-2018 SQLite database, a drug search built by string formatting returns all 666 drugs for one crafted input and the age of all 9,254 participants for another; with a placeholder both return 0 rows. Doubling quotes stops those inputs but not `0 OR 1=1` in an unquoted number, and table and column names cannot be parameters, so they need an allow-list. `pandas.read_sql` types columns by the values that arrive, so an integer column with some NULLs becomes `float64`, and one with only NULLs `object`. The connection's context manager undoes a failed two-step update only inside a transaction: by default all 282 codes survive; under `autocommit=True`, 4 are converted and 278 remain. Limits: every result comes from the `sqlite3` driver (Python 3.13.5, SQLite 3.49.1, pandas 2.2.3); psycopg and MySQL were not run.

A search box on a small web application looks up a drug by name. Its code builds the query by inserting the user's text into a string:

```python
def find_drug(con, name):
    return con.execute(f"SELECT drug_id, name FROM drug WHERE name = '{name}'").fetchall()
```

Given `ATORVASTATIN`, it returns one row. Given `x' OR '1'='1`, it returns all 666 drugs in the database, because the text closes the quoted string and adds a condition that is always true. Given `x' UNION SELECT seqn, age FROM person --`, it returns 9,254 rows, the participant number and age of every person in the survey, through a search box meant for drug names. The same function written with a placeholder returns nothing for either input, because the text is then treated as a name to look for and never as SQL.

Both versions of the search pass through the same small interface. Python's database drivers implement the **DB-API**, a specification of connection and cursor objects (Lemburg, 1999), and within it the choice that decides what a query can do is how a value reaches the statement. A **parameter** is a value passed to `execute` separately from the SQL text, which marks the value's place with a **placeholder** such as `?`. The driver binds the value to the placeholder, so whatever characters it holds, it stays one value. Formatting the value into the text instead lets its characters become part of the statement; input that changes a statement's structure this way is **SQL injection**. The same question, what is fixed where the code is written and what is decided elsewhere, returns in the types pandas gives a result, which the arriving rows decide, and in whether a failed update is undone, which an argument passed to `connect` decides.

This page assumes the NHANES database and the relational model of [[relational-databases|Relational Databases]] and the `SELECT` queries of [[simple-sql-queries|Simple SQL Queries]]; it also uses `ORDER BY` and `IN` with a list from [[sql-operators-and-clauses|Special Operators and Clauses]], and `AVG` and `GROUP BY` from [[sql-aggregate-functions|Aggregate Functions]]. It is the collection's home of the DB-API, of parameter binding and SQL injection, and of transactions as a Python program controls them. It follows PEP 249 (Lemburg, 1999), the `sqlite3` documentation for Python 3.13 (Python Software Foundation, 2026) and the pandas 2.2 reference for `read_sql` (pandas development team, 2024). Statements about psycopg come from its documentation, consulted on 24 December 2026, and the one about MySQL from its reference manual; neither was run. The description of SQLAlchemy comes from its documentation, consulted the same day. Every result on the page was produced by `tools/experiments/data-science/sql-queries-in-python.py`, run with Python 3.13.5, SQLite 3.49.1 and pandas 2.2.3, except the SQLAlchemy example: the script runs that block only where SQLAlchemy is installed, and the section on SQLAlchemy gives the versions it ran with. The injection and transaction examples run on in-memory copies of the database; the one experiment that changes the database file rolls its change back.

## The DB-API: one interface across database drivers

Python's database drivers share one interface, the Python Database API Specification 2.0, published as PEP 249 (Lemburg, 1999). It defines two objects. A **connection**, returned by the driver's `connect` function, is a session with one database, and it owns the transactions: `commit` and `rollback` are connection methods. A **cursor**, returned by the connection's `cursor` method, executes statements and holds their results while they are fetched. PEP 249 states that cursors created from the same connection "are not isolated": a change made through one is immediately visible through the others ("Cursor Objects"). Because `sqlite3` (in the standard library), psycopg for PostgreSQL and MySQL Connector/Python implement the same interface, code moves between them with few changes beyond the placeholder style described below. A module states the version it follows: `sqlite3.apilevel` is `'2.0'`.

What differs between drivers is how a connection is made. SQLite is a library that reads a file, so a connection needs only a path; `sqlite3.connect(":memory:")` creates a database that lives in memory and disappears when closed. A server database needs a host, a database name and credentials:

```python
import os
import psycopg

con = psycopg.connect(host="db.example.org", dbname="survey", user="analyst",
                      password=os.environ["SURVEY_DB_PASSWORD"])
```

Passwords belong in the environment, a configuration file outside the code or a secrets manager, never in the source, where they end up in version control and in every copy of a notebook.

A connection holds resources until it is closed, and closing it ends any transaction still open. PEP 249 specifies that closing a connection without committing first rolls the changes back ("Connection Objects"). SQLite rolls back an open transaction when the database is closed (SQLite, n.d.-b, §2), and the `sqlite3` documentation, under `Connection.close`, tells programs to commit before closing "to avoid losing pending changes". A `with` block that closes the connection, such as `with contextlib.closing(sqlite3.connect(path)) as con:`, releases it even when the code inside raises an exception. A `sqlite3` connection's own `with` block does something else, described under transactions below, and drivers disagree here: in psycopg 3, `with connection` closes the connection at the end of the block, where in psycopg2 it closed only the transaction (Psycopg Team, n.d.-b, "with connection").

## Fetching results from a cursor

A cursor runs a statement with `execute` and then hands the rows over on request, keeping its place in the result:

```python
import sqlite3

con = sqlite3.connect("nhanes.db")
cur = con.cursor()
cur.execute("SELECT seqn, sex, age FROM person WHERE age >= 18 ORDER BY seqn")

[d[0] for d in cur.description]   # ['seqn', 'sex', 'age']
cur.fetchone()                    # (93705, 'female', 66)
cur.fetchmany(2)                  # [(93706, 'male', 18), (93708, 'female', 66)]
rest = cur.fetchall()             # the remaining 5,853 rows
cur.fetchone()                    # None: nothing left
```

`fetchone` returns the next row as a tuple, or `None` when there are no more; `fetchmany(n)` returns a list of up to `n` rows; `fetchall` returns all remaining rows as one list. A `sqlite3` cursor is also an iterator, so `for row in cur: ...` takes one row at a time and never builds the whole list in Python, which is how a large result is processed without holding it all; iterating the query above yields its 5,856 rows. `cur.description` gives the result's column names, each as the first field of a seven-field tuple whose other six fields `sqlite3` leaves as `None` (Python Software Foundation, 2026, `Cursor.description`). `sqlite3` connections have a shortcut, `con.execute`, that creates a cursor, executes and returns the cursor in one call.

Rows are tuples by default. Setting `con.row_factory = sqlite3.Row` makes them objects that can be indexed by column name, `row["age"]`, as well as by position, so code that reads several columns does not depend on their order in the `SELECT` list.

The attribute `rowcount` does not do for a query what its name suggests. PEP 249 defines it as the number of rows the last statement "produced (for DQL statements like SELECT) or affected (for DML statements like UPDATE or INSERT)", and allows -1 when the number "cannot be determined by the interface" (Lemburg, 1999, "Cursor Objects"). `sqlite3` takes that allowance for every query: its `rowcount` counts the rows modified by `INSERT`, `UPDATE`, `DELETE` and `REPLACE`, and "is -1 for other statements, including CTE queries" (Python Software Foundation, 2026, `Cursor.rowcount`). After the `SELECT` above it is -1. The number of rows a query returns is `len(cur.fetchall())`, or, without fetching them, a `SELECT COUNT(*)`.

## Parameters and placeholders

Values that come from Python, such as a user's input, a loop variable or a threshold from a configuration file, are passed to a query as parameters: the SQL text contains a placeholder, and the values are supplied separately as the second argument of `execute`.

```python
con.execute("SELECT COUNT(*) FROM person WHERE age >= ? AND sex = ?", (18, "female"))
con.execute("SELECT COUNT(*) FROM person WHERE age >= :lo AND sex = :sex",
            {"lo": 18, "sex": "female"})
```

Both return 3,016. `sqlite3` accepts question marks, matched to a sequence by position (its `paramstyle` is `'qmark'`), and named placeholders, matched to a dictionary (Python Software Foundation, 2026, "How to use placeholders to bind values in SQL queries"). Named placeholders with a sequence of values are deprecated since Python 3.12 and, by the same documentation, raise `ProgrammingError` from Python 3.14. PEP 249 allows five styles ("Module Interface"), and drivers differ: psycopg 3 uses `%s` and `%(name)s` (Psycopg Team, n.d.-a). Those markers look like Python's string formatting and are not: the psycopg documentation says that the Python `%` operator "must not be used" to fill them, and that the query and its values go to `execute` as two arguments. SQLite itself also accepts `?NNN`, `@name` and `$name`, and its documentation discourages the bare `?`, "because it is easy to miscount the question marks" (SQLite, n.d.-a, §4).

Two details catch people out. A single parameter must still be in a sequence: `(18)` is the integer 18 in parentheses, and `sqlite3` rejects it with "parameters are of unsupported type"; `(18,)` is a tuple, and the count it gives is 5,856. And a list of values for `IN` needs one placeholder per value, built from the list's length:

```python
names = ["ATORVASTATIN", "SIMVASTATIN", "ROSUVASTATIN"]
marks = ", ".join("?" for _ in names)                 # '?, ?, ?'
con.execute(f"SELECT COUNT(*) FROM drug WHERE name IN ({marks})", names)
```

The f-string here inserts only question marks, never data, so it is safe: the statement's structure is still fixed by the code, and only the number of placeholders depends on the list.

## SQL injection: input that changes the statement

String formatting fails as soon as the input contains SQL. The drug search at the top of this page builds its query with an f-string; run against an in-memory copy of the database, its three inputs give:

| Input | Formatted into the string | With a placeholder |
|---|---|---|
| `ATORVASTATIN` | 1 row | 1 row |
| `x' OR '1'='1` | 666 rows (every drug) | 0 rows |
| `x' UNION SELECT seqn, age FROM person --` | 9,254 rows (every person's age) | 0 rows |

This is SQL injection: input that changes the structure of the statement it is inserted into. The second input closes the string literal early and appends `OR '1'='1'`, a condition true for every row. The third appends a second query whose rows are added to the result, and the `--` comments out the stray quote that the original code supplies. A search box meant for drug names has disclosed data from a table the application never meant to show, so injection is a security flaw and not only a wrong answer. The `sqlite3` documentation gives the same warning with its own example and the instruction "Always use placeholders instead of string formatting to bind Python values to SQL statements, to avoid SQL injection attacks" (Python Software Foundation, 2026, "Tutorial").

A placeholder prevents injection in `sqlite3` because SQLite compiles the statement with the placeholder as a token, a hole whose value "is filled in at runtime using the sqlite3_bind() family of C/C++ interfaces" (SQLite, n.d.-a, §4), and `sqlite3` uses that interface: in the CPython 3.13 source it prepares the statement with `sqlite3_prepare_v2` and then binds each parameter with `sqlite3_bind_int64`, `sqlite3_bind_text` and their siblings (CPython developers, n.d.). The statement's structure is fixed before the value exists, so nothing in the value can become SQL; with a placeholder, `x' OR '1'='1` is a drug name that does not exist. Psycopg 3's default cursors likewise send "the query and the parameters to the server separately, instead of merging them on the client side", which works for `SELECT` and data-manipulation statements but not for many others; its client-side binding cursor, `ClientCursor`, merges them on the client, as psycopg2 does (Psycopg Team, n.d.-b, "Server-side binding"). A driver that merges on the client side quotes the value itself before sending one string; in the site's reading, its protection then rests on its quoting following the server's rules, which the driver, not each program, is responsible for.

A partial protection is sometimes mistaken for a complete one. `sqlite3`'s `execute` refuses to run more than one statement, so an input that tries to append a second, destructive statement, `x'; DROP TABLE drug; --`, fails with "You can only execute one statement at a time" and the table survives with its 666 rows. The `UNION` attack above needs only one statement, so this restriction does not stop it. The same text passed to `executescript`, which runs any number of statements, drops the table: on the in-memory copy, the `drug` table was gone afterward. Other drivers draw the line elsewhere. Psycopg 3 refuses several statements in one `execute` when parameters are passed, but runs them when none are (Psycopg Team, n.d.-b, "Multiple statements in the same query"), and a query built by formatting passes none. The one-statement rule is a property of one interface; the placeholder is the protection.

## Table and column names cannot be parameters

A placeholder stands for a value, not for the name of a table or column. `con.execute("SELECT COUNT(*) FROM ?", ("drug",))` fails with a syntax error (`near "?"`), because a table name is part of the statement's structure, which is fixed before any value is bound. Psycopg's documentation gives the same rule for its `%s` (Psycopg Team, n.d.-a). When a table or column name has to vary, the code checks it against a fixed set of allowed names before inserting it, so the set of statements that can run is still written in the code:

```python
ALLOWED = {"person", "exam", "lab", "drug"}

def count_rows(table):
    if table not in ALLOWED:
        raise ValueError(f"unknown table {table!r}")
    return con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]

count_rows("lab")     # 7,435
```

Psycopg offers `psycopg.sql.Identifier` for composing a name into a statement with the quoting it needs (Psycopg Team, n.d.-a). Quoting keeps a name from being read as SQL; it does not decide which tables a user may reach, which the allow-list does.

## Reading results into pandas

For analysis, the usual destination of a query result is a DataFrame. `pandas.read_sql` takes a query and a connection and does the execute, fetch and conversion in one call (pandas development team, 2024):

```python
import pandas as pd

df = pd.read_sql("SELECT seqn, age, education, income_ratio FROM person WHERE age >= ?",
                 con, params=(18,))
df.shape    # (5856, 4)
```

`params` passes values to the driver's placeholders, in the driver's style, so the rule about string formatting applies here too. `read_sql` accepts a `sqlite3` connection, an SQLAlchemy connection or an ADBC connection; for other DB-API drivers, pandas' documentation says "only sqlite3 is supported" (pandas development team, 2024).

The column types pandas chooses depend on the values that arrive, not on the table's declared types. `seqn` and `age` arrive as `int64`. `education` is declared `INTEGER`, but it is NULL for some adults, and a NumPy integer array cannot hold a missing value, so it arrives as `float64`, with 2.0 where the database has 2. For the 3,398 people under 18, every value of `education` is NULL, and the same column arrives as `object`, holding `None`. One declared column has thus arrived as two different types, depending on which rows the query selected. The `dtype_backend="numpy_nullable"` option returns pandas' nullable integer type, `Int64`, which keeps integers as integers alongside missing values. [[pandas|The pandas Package]] explains why NaN cannot live in an integer array and converts whole tables to the nullable types with `convert_dtypes`, and the checks of [[cleaning-data|Cleaning Data]] apply to data read from a database as much as to files.

For results too large for memory, `chunksize=5000` makes `read_sql` return an iterator of DataFrames of up to 5,000 rows; the prescription table arrives as chunks of 5,000, 5,000 and 4,434 rows. A summary is then computed chunk by chunk and combined, which needs care (Problem 3 below), or the aggregation is written in SQL so that only the summary is fetched ([[sql-aggregate-functions|Aggregate Functions]]). In the opposite direction, `DataFrame.to_sql(name, con)` writes a DataFrame to a table, which is how [[data-engineering|Data Engineering]] loads raw files into SQLite before transforming them with SQL.

## Transactions: changes that take effect together or not at all

A **transaction** groups statements so that they take effect together or not at all. The standard example is a transfer between two accounts, which must not stop after the withdrawal; in data work it is a cleaning step made of several updates, or a load that must not leave half a table behind. A transaction ends with `COMMIT`, which makes its changes permanent and visible to other connections, or `ROLLBACK`, which discards them.

DB-API connections open transactions implicitly. In `sqlite3`'s default mode, selected by the constant `LEGACY_TRANSACTION_CONTROL` that Python 3.12 introduced, a transaction is opened automatically before an `INSERT`, `UPDATE`, `DELETE` or `REPLACE` and stays open until `con.commit()` or `con.rollback()` is called (Python Software Foundation, 2026, "Transaction control via the isolation_level attribute"). Changes not committed are invisible to other connections and are lost when the connection closes. On a file database, an update made through one connection and not yet committed is visible to that connection but not to a second connection to the same file; after `rollback`, the first connection no longer sees it either.

The connection also works as a context manager that commits if the block finishes and rolls back if it raises an exception (Python Software Foundation, 2026, "How to use the connection context manager"). The prescription table's days-of-use column stores two codes from the published file, 77777 (refused, 4 rows) and 99999 (don't know, 278 rows) (National Center for Health Statistics, 2020, `RXDDAYS`). On a copy of the database, a cleaning step converts both codes to NULL in two updates and fails between them:

```python
try:
    with con:
        con.execute("UPDATE prescription SET days = NULL WHERE days = 77777")   # 4 rows
        raise RuntimeError("something failed between the two updates")
        con.execute("UPDATE prescription SET days = NULL WHERE days = 99999")   # never reached
except RuntimeError:
    pass
```

Before the block, 282 rows hold one of the codes; after the failed block, still 282, because the first update was rolled back with the rest. The same updates in a block that finishes leave none, and 407 rows with NULL days (the 282 converted and 125 that were missing already). Without the transaction, the failure would have left the four refused values converted and the 278 don't-know values not, a state that matches neither the old data nor the intended new data. The documentation adds that the context manager "neither implicitly opens a new transaction nor closes the connection"; closing needs `con.close()` or `contextlib.closing`.

Whether the block is atomic depends on a connection argument, not on the block. Since Python 3.12 the recommended way to set the behavior is the `autocommit` argument of `connect`, although the Python 3.13 documentation still makes `LEGACY_TRANSACTION_CONTROL` the default. `autocommit=False` gives the behavior PEP 249 specifies, in which a transaction is always open and must be committed explicitly; `autocommit=True` gives SQLite's own autocommit mode, in which each statement commits on its own (Python Software Foundation, 2026, "Transaction control via the autocommit attribute"). Under `autocommit=False`, as under the default, the failed block leaves all 282 codes in place. Under `autocommit=True`, and under the older `isolation_level=None`, with which `sqlite3` never opens a transaction implicitly, there is no transaction for the context manager to roll back: each statement commits as it runs, and the failed block leaves the four refused values converted and 278 codes in place (Problem 2 below). Grouping statements in those modes needs an explicit `BEGIN`, which opens a transaction that lasts until the next `COMMIT` or `ROLLBACK`, unless the database is closed first (SQLite, n.d.-b, §2). The two modes then part ways. Under `autocommit=True` the context manager does nothing (Python Software Foundation, 2026, "How to use the connection context manager"), so the program must end the transaction with `ROLLBACK` itself: with `BEGIN` before the first update, the failed block still leaves 278 codes, and the transaction is left open. Under `isolation_level=None` the context manager rolls back the transaction that `BEGIN` opened, and all 282 codes remain.

The property shown here is atomicity: a group of changes happens completely or not at all. What concurrent connections may see of each other's work (isolation) and what survives a crash once a commit returns (durability) are subjects of database systems that this collection does not treat; the second connection that does not see an uncommitted update, above, is the simplest case of isolation.

## SQLAlchemy: one engine over many drivers

SQLAlchemy is a Python library that sits above the DB-API drivers, in two layers. The Core provides SQL execution and the SQL Expression Language, and the Object Relational Mapper (ORM) builds on it to map Python classes to tables (SQLAlchemy authors, n.d.-a, "Overview"). The ORM matters more for applications than for analysis. For data work the Core's **engine** is the part most often met, because pandas uses it to reach databases other than SQLite. An engine is created from a URL that names the database and driver, and it holds a connection pool and a dialect, which "describes how to talk to a specific kind of database/DBAPI combination" (SQLAlchemy authors, n.d.-b, "Engine Configuration").

```python
import sqlalchemy as sa

engine = sa.create_engine("sqlite:///nhanes.db")        # postgresql+psycopg://user@host/db, ...
with engine.connect() as c:
    adults = c.execute(sa.text("SELECT COUNT(*) FROM person WHERE age >= :lo"),
                       {"lo": 18}).scalar_one()          # 5,856
    by_sex = pd.read_sql(sa.text("SELECT sex, COUNT(*) AS n FROM person GROUP BY sex"), c)
```

`sa.text` marks a string as SQL and takes bind parameters by name, in the form `:name`, whatever the driver's own style; its documentation calls this "backend-neutral support for bind parameters" (SQLAlchemy authors, n.d.-c, `text()`). The SQLite dialect passes the value to `sqlite3` as a `qmark` parameter, so SQLite's binding of the value, and its protection against injection, is kept. Changing the URL is enough to run the same code against PostgreSQL or MySQL, provided the SQL itself is portable; the dialect notes in the other articles of this collection say where it is not.

This section was run separately, because the system Python 3.13 that produced the rest of the page has no SQLAlchemy installed, and the script skips the section there. The script was run with Python 3.11 (SQLite 3.38.4, pandas 3.1.1, SQLAlchemy 2.0.43), with the same results as the rest of the page apart from the `autocommit` attribute, which Python 3.11 does not have. A rerun on 23 November 2026 with Python 3.13.5, SQLite 3.49.1, pandas 3.1.1 and SQLAlchemy 2.0.43 gave the same results. The script now checks the count of 5,856 and the dialect's `qmark` style wherever SQLAlchemy is installed; on 24 December 2026 those checks passed with Python 3.11.0, SQLite 3.38.4 and SQLAlchemy 2.0.41, in an environment without pandas, where the block's `read_sql` call was replaced by a direct query.

## The pattern, step by step

Running SQL from Python reduces to five steps that hold for any DB-API driver, with the placeholder style and the transaction setting checked in the driver's documentation:

1. Connect inside a `with` block that closes the connection (`contextlib.closing` for `sqlite3`), and keep credentials out of the code.
2. Write each query as a constant string with placeholders, pass every value as a parameter, and check any table or column name against an allow-list.
3. Fetch with `fetchall` for small results; iterate the cursor or use `chunksize` for large ones; and let SQL do the aggregation when only a summary is needed.
4. Read into pandas with `read_sql`, and check the column types it produced.
5. Group related changes in a transaction, under a setting in which the driver opens one or with an explicit `BEGIN` ended by `COMMIT` or `ROLLBACK`, so that a failure leaves the database as it was.

## Terms used on this page

- **DB-API**: the Python Database API Specification 2.0 (PEP 249), the interface Python's database drivers implement.
- **Connection**: a session with one database; it owns transactions, through `commit` and `rollback`.
- **Cursor**: the object that executes a statement and returns its rows on request.
- **Parameter**: a value passed to `execute` separately from the SQL text.
- **Placeholder**: the mark in the SQL text (`?`, `:name`, `%s`) where a parameter is bound; `paramstyle` names a driver's marks.
- **SQL injection**: input that changes the structure of the statement it is inserted into.
- **Identifier**: the name of a table or column, part of a statement's structure and never a parameter.
- **Transaction**: a group of statements that take effect together, ended by `COMMIT` or `ROLLBACK`.
- **Atomicity**: the property that a transaction's changes happen completely or not at all.
- **Autocommit mode**: SQLite's mode in which each statement commits as soon as it completes.
- **Engine**: SQLAlchemy's object that holds a connection pool and a dialect for one database URL.

## Worked problems

The three problems test the page's recommendations against the alternatives people try: escaping quotes instead of using placeholders, relying on the connection's transaction setting, and combining chunk summaries by hand. The review-pass block of `sql-queries-in-python.py` checks each with Python 3.13.5, SQLite 3.49.1 and pandas 2.2.3.

**Problem 1 (escaping quotes is not a substitute for placeholders).** A common repair of the unsafe `find_drug` doubles every single quote in the input before formatting it into the string, which is how SQL writes a quote inside a literal. Does it stop the attacks, and is it safe in general?

*The string case.* Doubling quotes does stop the three inputs of the drug search: they return 1, 0 and 0 rows, the same as with a placeholder. The input `x' OR '1'='1` becomes `x'' OR ''1''=''1`, which inside the quotes of the query is a single string literal, a drug name that does not exist. As long as the value goes inside a quoted literal and a quote is the only character that can end it, the escaping holds.

*The numeric case.* The second condition is the weak one. A query that looks up a person by number has no quotes around the value: `"SELECT seqn, age FROM person WHERE seqn = %s" % value`. Given the input `0 OR 1=1`, the query becomes `WHERE seqn = 0 OR 1=1` and returns all 9,254 people. The input contains no quote, so doubling quotes changes nothing, and the escaped query returns all 9,254 as well. With a placeholder, the input is bound as one text value, `'0 OR 1=1'`, which equals no person number, and the query returns 0 rows.

*Why binding works where escaping fails.* Escaping predicts how the parser will read the value, and the prediction depends on the context: inside quotes, outside quotes, inside an identifier, or in a dialect where a backslash escapes the next character inside a string literal. MySQL is such a dialect unless its `NO_BACKSLASH_ESCAPES` mode is enabled (MySQL, n.d.). By our reading of that rule, which was not run on MySQL, an input with a backslash before a quote, `\'`, becomes `\''` after doubling, which MySQL reads as an escaped quote followed by a quote that ends the literal, so the rest of the input is read as SQL. A placeholder bound by SQLite needs no prediction, because the statement is compiled before the value exists, so no character of the value can be read as SQL in any context. The `sqlite3` documentation states the rule without exception: always use placeholders.

**Problem 2 (what the transaction setting changes).** Run the failing cleaning step of the section on transactions, where the error comes after the first update and before the second, under each of the connection's transaction settings, and explain each result.

*Results.* The number of coded values left in `days` after the failed block, out of 282 before it:

| Connection setting | Coded values left | Why |
|---|---|---|
| default (legacy transaction control) | 282 | the first `UPDATE` opened a transaction; the context manager rolled it back |
| `autocommit=False` (Python 3.12 and later) | 282 | a transaction is always open; the context manager rolled it back |
| `autocommit=True` (Python 3.12 and later) | 278 | each statement committed at once; the 4 refused values stayed converted |
| `isolation_level=None` | 278 | the older spelling of SQLite's own autocommit mode, with the same effect |

*Explanation.* The context manager does only two things: it commits if the block finishes and rolls back if it raises. Rolling back undoes the changes made since the transaction began. In the first two settings a transaction was open when the first update ran, so the rollback undoes it. In the last two, SQLite commits each statement as it completes, so by the time the error is raised there is nothing uncommitted to undo, and the data are left in the mixed state described in the section on transactions: four codes converted, 278 not. The same code is therefore atomic or not depending on a connection argument that may be set far away from it. Where atomicity matters, either keep a setting in which the driver opens transactions, or open one explicitly with `BEGIN` and end it with `COMMIT` or `ROLLBACK`. The explicit `BEGIN` does not make the context manager act under `autocommit=True`: with `BEGIN` before the first update, the failed block leaves 278 codes and an open transaction under `autocommit=True`, and 282 codes under `isolation_level=None`, where the context manager rolls the transaction back.

**Problem 3 (combining summaries of chunks).** Reading the prescription table with `chunksize=5000` gives three chunks. How should the mean number of days of use be combined from them, leaving out the codes 77777 and 99999 and the missing values?

*Approach.* If chunk $c$ has $n_c$ usable values with mean $\bar{x}_c$, the sum of its values is $n_c \bar{x}_c$, so the mean of all the values is

$$\bar{x} = \frac{\sum_c n_c \bar{x}_c}{\sum_c n_c},$$

the chunk means weighted by their sizes. The plain mean of the chunk means equals it when every chunk has the same number of usable values or the chunk means are all equal, and in general exactly when the chunk sizes are uncorrelated with the chunk means: subtracting the plain mean from the weighted one leaves $\sum_c (n_c - \bar{n})(\bar{x}_c - \bar{m}) / \sum_c n_c$, where $\bar{n}$ and $\bar{m}$ are the plain means of the sizes and of the chunk means. Sizes 1, 2 and 1 with means 0, 1 and 2, for example, give 1 both ways.

*Results.* The chunks have 5,000, 5,000 and 4,434 rows, of which 4,874, 4,837 and 4,316 hold a usable number of days (14,027 in all, the 14,434 prescriptions less the 407 whose days are NULL once the codes are removed). Their means are 2,271.71, 2,194.82 and 2,115.09 days (rounded to two decimals from exact fractions). Weighted by size they give 2,197.01, which is SQL's `AVG(days)` over the same values. The plain mean of the three means is 2,193.87. The error is small here because the chunks are of similar size, but it has no bound in general: a last chunk of 10 rows would count as much as each chunk of 5,000. Carrying the sum and the count from each chunk, rather than the mean, makes the combination exact, and the same holds for any statistic built from sums, such as the variance through sums of squares, with the numerical caution of [[sql-aggregate-functions|Aggregate Functions]]. Medians and other quantiles cannot be combined this way at all.

## What the code fixes and what is decided elsewhere

A query run from Python is safe from injection when its structure is decided by the code and only its values arrive while it runs. Formatting input into the text let a drug name become a `UNION` that read 9,254 ages, and doubling quotes failed where the value had no quotes around it; a placeholder bound by SQLite cannot fail that way, because the statement is compiled before the value exists. Table names, which cannot be bound, are kept in the code by an allow-list. The same question, what is fixed where the code is written and what is decided elsewhere, returns more quietly: `read_sql` gave one declared integer column the type `float64` or `object` depending on which rows arrived, and the same failed `with` block left all 282 codes or only 278 depending on an argument passed to `connect`, far from the block. Each of these results was run with `sqlite3` alone, and other drivers draw some of the lines differently.

[[cleaning-data|Cleaning Data]] treats codes such as 77777 and 99999 as the decisions they are, and [[pandas|The pandas Package]] the nullable types that keep integers whole. [[data-engineering|Data Engineering]] loads files into SQLite with `to_sql` and transforms them in SQL. [[introduction-to-data-wrangling|Introduction to Data Wrangling]], in the [[data-science|Data Science]] collection, turns from retrieving data to preparing it, following two NHANES files from raw records to mean blood pressure by age.

## References

- CPython developers (n.d.). Modules/_sqlite/cursor.c and Modules/_sqlite/statement.c, branch 3.13. *CPython source code*. https://github.com/python/cpython/tree/3.13/Modules/_sqlite Accessed 24 December 2026.
- Lemburg, M.-A. (1999). *PEP 249: Python Database API Specification v2.0*. Python Enhancement Proposals. https://peps.python.org/pep-0249/
- MySQL (n.d.). String literals. *MySQL 8.4 Reference Manual*. https://dev.mysql.com/doc/refman/8.4/en/string-literals.html
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Prescription Medications (RXQ_RX_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/RXQ_RX_J.htm
- pandas development team (2024). pandas.read_sql. *pandas 2.2 API reference*. https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.read_sql.html
- Psycopg Team (n.d.-a). Passing parameters to SQL queries. *Psycopg 3 documentation*. https://www.psycopg.org/psycopg3/docs/basic/params.html Accessed 24 December 2026 (documentation of version 3.4.0.dev1).
- Psycopg Team (n.d.-b). Differences from psycopg2. *Psycopg 3 documentation*. https://www.psycopg.org/psycopg3/docs/basic/from_pg2.html Accessed 24 December 2026 (documentation of version 3.4.0.dev1).
- Python Software Foundation (2026). sqlite3: DB-API 2.0 interface for SQLite databases. *Python 3.13 documentation*. https://docs.python.org/3.13/library/sqlite3.html
- SQLAlchemy authors (n.d.-a). Overview. *SQLAlchemy 2.0 Documentation*. https://docs.sqlalchemy.org/en/20/intro.html Accessed 24 December 2026.
- SQLAlchemy authors (n.d.-b). Engine configuration. *SQLAlchemy 2.0 Documentation*. https://docs.sqlalchemy.org/en/20/core/engines.html Accessed 24 December 2026.
- SQLAlchemy authors (n.d.-c). Column elements and expressions. *SQLAlchemy 2.0 Documentation*. https://docs.sqlalchemy.org/en/20/core/sqlelement.html Accessed 24 December 2026.
- SQLite (n.d.-a). SQL language expressions. https://sqlite.org/lang_expr.html
- SQLite (n.d.-b). Transaction. https://sqlite.org/lang_transaction.html
