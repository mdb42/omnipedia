---
title: Relational Databases
summary: The relational model and the database the SQL articles query. Codd's 1970 proposal and the data independence it set out to give programs; relations, tuples and domains, and how SQL tables differ from them; primary, foreign and surrogate keys; integrity constraints and the ones SQLite does not enforce by default; normalization to first, second and third normal form, worked on the NHANES prescription file, whose 19,643 rows store one reason for use 2,483 times; functional dependencies tested in SQL and a split on one proved lossless; and the several kinds of missing value that SQL's single NULL has to represent. Built on eleven tables of NHANES 2017-2018 in SQLite 3.49.1.
tags: data science, SQL, relational model, relational database, Codd, keys, foreign key, normalization, normal forms, data independence, NULL, SQLite, NHANES
parent: databases
---

The relational model (Codd, 1970) presents data as relations, sets of tuples over named domains with no access paths, so a query keeps its meaning when storage changes: in SQLite 3.49.1 an index changed the order of four returned rows, not the rows. Keys tie tables together, and a database can enforce entity, referential and domain integrity; SQLite enforces foreign keys only after `PRAGMA foreign_keys = ON` and treats declared types as advisory outside `STRICT` tables. In third normal form, the NHANES 2017-2018 prescription file (19,643 rows, 13 columns) becomes four tables that store "Essential (primary) hypertension" once, not 2,483 times. No set of its columns is a key, so a surrogate key makes the rows distinct; for such a table a split on a functional dependency provably neither loses nor adds rows, and the rejoined tables matched the file in all 12 columns kept, save 134 drug-name codes stored as NULL. Limits: data can refute a dependency, not establish it; one NULL covers several kinds of missing value.

The prescription medicines file of the National Health and Nutrition Examination Survey (NHANES) for 2017 to 2018 has 19,643 rows and 13 columns. Each row is either one medicine reported by one person or, for the 5,209 people who reported none or did not answer, a single row saying so. A person who takes 22 medicines has 22 rows, and each of them repeats that person's answer to "In the past 30 days, have you used or taken medication for which a prescription is needed?" and the count of medicines, 22. The reasons for use are coded in three columns, of which the second is filled in 1,070 rows and the third in 187. The phrase "Essential (primary) hypertension", one of those reasons, is stored 2,483 times.

None of this is wrong. The file is a convenient way to publish the data in one piece, and an awkward way to keep data that many people will update, check and query. The reasons are the subject of the **relational model of data**, proposed by Edgar F. Codd in 1970: data are presented to their users as tables of values, called relations, with no pointers, orderings or access paths that a program could come to depend on, and the tables are tied together only by values they share, called keys. Every table of the NHANES database that the SQL articles query has a primary key, so its rows are distinct, as a relation's are; the ways in which SQL tables in general fall short of relations are where several of SQL's surprises begin.

This page assumes no earlier page; [[introduction-to-data-wrangling|Introduction to Data Wrangling]] shows the same kind of data worked in files. It is the home of the relational model's vocabulary (relation, tuple, domain, key, foreign key, schema), of integrity constraints, of normalization to third normal form and of functional dependencies, and it describes the NHANES database of eleven tables in SQLite that the other articles query. It follows Codd (1970, §§1–2), Kent (1983, §§1–3) for the normal forms, Abiteboul, Hull and Vianu (1995, §§8.2–8.3) for the decomposition theorem, and the SQLite documentation for SQLite's behavior.

## What a database adds to files

Files are enough for one analyst working on a fixed dataset, as in [[introduction-to-data-wrangling|Introduction to Data Wrangling]]. When data are shared and changing, a database adds what files lack: rules that reject data violating the declared structure, and transactions. A transaction bundles several changes "into a single, all-or-nothing operation"; its intermediate states are not visible to other transactions running at the same time, and once it is reported complete it is not lost in a crash that follows (PostgreSQL Global Development Group, n.d.-a, §3.4). Codd (1970, §1.5, p. 382) made retrieval through his proposed language "subject to security constraints", so that who may read what is the system's business too. [[data-engineering|Data Engineering]] places databases among the other systems that store data, such as warehouses and data lakes. This page is about the model of data that relational databases share.

## Codd's relational model

### The problem: programs tied to how data were stored

Codd's paper begins with a requirement: "Future users of large data banks must be protected from having to know how the data is organized in the machine (the internal representation)" (Codd, 1970, abstract, p. 377). He defined the goal, **data independence**, as "the independence of application programs and terminal activities from growth in data types and changes in data representation" (§1.1, p. 377), and named three ways in which the systems of 1970 fell short of it (§1.2, pp. 377–379):

- **Ordering dependence.** Systems stored records in an order tied to the hardware, such as ascending part number, and allowed programs to assume that records came back in that order. Such programs "are likely to fail to operate correctly" when the stored order has to change, and Codd found no well-known system then marketed that separated the order of presentation from the stored order.
- **Indexing dependence.** An index speeds up queries and slows down insertions, so a system that is to perform well as patterns of use change will "probably" need to create and drop indexes. In IDS, one of the systems he discusses, programs that used an indexing chain referred to it by name and "do not operate correctly if these chains are later removed."
- **Access path dependence.** Where data were declared as trees or networks of records, a program had to follow the paths of the structure.

The third case is the one Codd works through. A data bank records parts, projects and the quantity of each part committed to each project, and a system built on hierarchies lets the designer arrange those facts in any of five structures: projects under parts, parts under projects, and three arrangements in which parts and projects are peers and the commitments sit under one of them or beside both. A program that prints the parts used by the project named "alpha", written for one structure and making no test for which is in effect, "will fail on at least three of the remaining structures" (p. 379). Codd also considers the policy of never retiring an access path while a program uses it, and rejects it: the number of access paths for a community of users "would eventually become excessively large" (p. 379). Data description tables, which let some properties of the storage change without breaking programs, were a "major advance" in his view, but the changes they allowed were "still quite limited" (§1.2, p. 377).

His answer was to give users a model of the data that has no paths at all: a collection of tables, which he called relations, whose only structure is their values. How the tables are stored, sorted and indexed is the system's business, and it can change without changing what any query means.

### Relations, tuples and domains

Codd used "relation" in its mathematical sense (§1.3, p. 379). Given sets $S_1, S_2, \ldots, S_n$, not necessarily distinct, a relation $R$ on them is a set of $n$-tuples whose first element comes from $S_1$, second from $S_2$, and so on; that is,

$$R \subseteq S_1 \times S_2 \times \cdots \times S_n,$$

a subset of the Cartesian product. The sets $S_j$ are the **domains** of the relation, the pools of values a column may take (all possible ages, all drug identifiers), and $n$ is its **degree**. In words: a relation is a set of rows, each row taking its $j$th value from the $j$th domain.

Codd drew a relation as an array with five properties (p. 379): each row represents one tuple, "the ordering of rows is immaterial", "all rows are distinct", the ordering of columns "is significant", corresponding to the order of the domains, and each column is labeled with the name of its domain. He then removed the column order from what users see (p. 380). In commercial, governmental and scientific data banks some relations have many domains ("a degree of 30 is not at all uncommon"), and users should not have to remember which comes first, so he proposed that users work with columns identified by name, with a role name added where two columns draw on the same domain: in a relation of parts and their subassemblies, the two part columns become `sub.part` and `super.part`.

The vocabulary of the model, of SQL and of data analysis map onto one another like this:

| Relational model | SQL | Data analysis |
|---|---|---|
| relation | table | dataset |
| tuple | row | observation, record |
| attribute (named domain) | column | variable, feature |
| domain | data type, constraints | set of possible values |

### Where SQL tables differ from relations

SQL, the language that grew out of the model, does not follow it exactly, and the differences change answers.

**Tables may contain duplicate rows.** A relation is a set, so its rows are distinct, and Codd's projection operation (keeping some columns) removes the duplicates it creates. An SQL table without a key is a multiset. Copying the `sex` column of the 9,254 people in the NHANES database into a table of its own gives a table of 9,254 rows, 4,697 of them `'female'`; the relation it represents has two tuples. SQL removes duplicates only when asked, with `SELECT DISTINCT`, which [[sql-operators-and-clauses|Special Operators and Clauses]] covers.

**Rows have no order, and SQL keeps that rule.** The SQLite documentation states that if a query "does not have an ORDER BY clause, the order in which the rows are returned is undefined" (SQLite, n.d.-b, §4). The same query can return the same rows in a different order when the storage changes. Asking the NHANES database for the four examined people with a body mass index (BMI) above 70 returns them in the order of their survey numbers, 94117, 97938, 100082 and 102778. After an index on BMI is created, the identical query returns them in the order 100082, 94117, 102778, 97938, sorted by BMI. SQLite's query plan shows why: before the index it scans the table (`SCAN exam`), and after it searches the index (`SEARCH exam USING COVERING INDEX exam_bmi`), whose entries are kept in BMI order. The set of rows is the same, which is all the query asked for. This is data independence at work, and it is why a program must not rely on an order it did not request.

**Columns keep an order.** Codd's users were to name columns and never count them, but an SQL table has a fixed column order, which `SELECT *` exposes.

**Values can be missing.** The 1970 paper has no notion of a missing value. SQL has `NULL`, discussed below and, with its three-valued logic, in [[simple-sql-queries|Simple SQL Queries]].

## Keys

### Primary keys

A key is how a row is identified without an address. Codd (1970, §1.3, p. 380) defined it: "Normally, one domain (or combination of domains) of a given relation has values which uniquely identify each element (n-tuple) of that relation. Such a domain (or combination) is called a primary key." He called a key nonredundant when none of its columns is "superfluous in uniquely identifying each element", and noted that a relation may have more than one nonredundant key, one of which "is arbitrarily selected and called the primary key". These minimal keys are the **candidate keys**.

In the NHANES database, every person has a respondent sequence number, `seqn`, which is the primary key of `person`. The blood pressure table holds each person's readings, numbered from 1 to 4, so its key is the pair `(seqn, reading)`, a **composite key**. The prescription table shows that choosing a key is a question about the data. The natural candidate is the pair of person and drug, on the assumption that a person reports a drug once. The data say otherwise: 60 person and drug pairs occur twice, 34 of them for albuterol, an asthma medicine. The survey documentation explains such repeats: a participant may have reported two brand names with the same generic name, different forms or dosages of one product (its example is albuterol as an oral tablet and as an inhalation solution), or different lengths or reasons of use (National Center for Health Statistics, 2020a, Analytic Notes). Because no combination of the published columns identifies a row (Worked problem 1), the table is given a **surrogate key**, `rx_id`, a number given to each reported medicine in file order, with no meaning beyond identity.

The database that holds this site's own page statistics uses surrogate keys for a different reason. Its table `content.page` (SQL Server; migration `0002_content_core.sql` in the site's repository) has a natural key that is unique, the slug in a page's address, and still gives each page an integer `page_id` as its join key and a permanent identifier `page_uid`, read from a lock file so that a rebuilt database gives each page the same identifier. Slugs can be renamed, and a page's former addresses are kept in a table `content.page_alias`. The same table declares a domain constraint, `CHECK (slug <> '' AND slug NOT LIKE '%[^a-z0-9-]%')`, which in SQL Server's pattern syntax rejects an empty slug and any slug containing a character outside the class `[a-z0-9-]`, such as a space or a slash. Whether a capital letter falls inside `[a-z]` depends on the column's collation: Microsoft's documentation states that the characters a range includes "may vary depending on the sorting rules of the collation" (Microsoft, n.d.-b, Arguments). The slug column takes the database's default collation, which the migration describes as case-insensitive, so the check does not by itself guarantee lowercase slugs; the migration gives tag names, where case matters, a binary collation instead.

### Foreign keys

A key also lets one table refer to rows of another. Codd's definition (1970, §1.3, p. 380): a column or combination of columns of relation $R$ is a **foreign key** "if it is not the primary key of R but its elements are values of the primary key of some relation S (the possibility that S and R are identical is not excluded)." The last clause allows a table to refer to itself. Codd's own example (§2.2.1, p. 386) is an employee relation whose `manager#` column is a foreign key to the employee numbers of the same relation.

{{figure: nhanes-schema.svg | The eleven tables of the NHANES database used by the SQL articles. Each arrow runs from a foreign key to the primary key it refers to; for example, prescription.seqn must be the seqn of a person and rx_reason.icd10 the code of a condition. Tables that share a key one-to-one, such as person and exam, could be merged; they are kept apart because they come from different survey files, and exam covers 8,704 of the 9,254 people.}}

The diagram of the eleven tables is the database's **schema**: the tables, their columns and the links between them. Each link has a **cardinality**. A person has at most one row in `exam` (one to zero-or-one, since 550 people were interviewed but not examined: `person` has 9,254 rows and `exam` 8,704), but any number of rows in `prescription` (one-to-many). A prescription can have up to three reasons, and a condition can be the reason for many prescriptions, so `rx_reason` links prescriptions and conditions many-to-many. A join written without these cardinalities in mind can count one person many times, as [[sql-joins|Join Queries]] shows with a join that counts a person once for every pairing of one of their readings with one of their prescriptions given for hypertension.

### Integrity constraints

A database can enforce rules that a file cannot. The common ones:

- **Entity integrity**: a primary key is unique and never null, so every row can be identified.
- **Referential integrity**: every value of a foreign key matches an existing primary key, or is null where that is allowed. No prescription may name a person who does not exist.
- **Domain constraints**: a column's values have the declared type, may be required (`NOT NULL`), and may be restricted by a `CHECK` condition.

Codd (1970, §2.3, pp. 386–387) framed it as consistency. A set of relations that is redundant comes with constraint statements "which define all of the redundancies", and a state of the data is consistent when its values satisfy them. He described two ways a system could check: on every insertion, deletion or key update, which slows those operations, or as a batch "once a day or less frequently". SQL databases declare constraints with the table and check them on each change. Two tables of the NHANES database:

```sql
CREATE TABLE drug (
    drug_id  TEXT PRIMARY KEY NOT NULL,
    name     TEXT NOT NULL
);
CREATE TABLE prescription (
    rx_id    INTEGER PRIMARY KEY,
    seqn     INTEGER NOT NULL REFERENCES person (seqn),
    drug_id  TEXT REFERENCES drug (drug_id),
    days     INTEGER
);
```

`drug_id` in `prescription` may be null: 134 reported medicines are recorded only as the codes 55555 (unknown drug), 77777 (refused) or 99999 (don't know), with no drug identifier (National Center for Health Statistics, 2020a, Data Processing and Editing), and a foreign key that is null refers to nothing and violates nothing.

With the constraints switched on, the database rejects bad data at the moment it arrives. On a scratch copy of the database, inserting a second drug with the identifier `d00749` fails with `UNIQUE constraint failed: drug.drug_id`; a drug without a name fails with `NOT NULL constraint failed: drug.name`; a prescription for person number 1, who does not exist, fails with `FOREIGN KEY constraint failed`.

The phrase "with the constraints switched on" marks where SQLite differs from the client-server databases. SQLite ships with Python as the standard library's `sqlite3` module (Python Software Foundation, n.d.), and its documentation lists the differences as quirks (SQLite, n.d.-a):

- **Foreign keys are not enforced by default** (§4). SQLite parsed foreign key constraints long before version 3.6.19 (2009) began to enforce them, and to avoid breaking existing databases, some of whose constraints were not correct, enforcement must be switched on with `PRAGMA foreign_keys = ON`, separately for each database connection (SQLite, n.d.-e, §2). With it off, the prescription for the nonexistent person 1 is accepted without complaint; the database is now inconsistent, and only an explicit `PRAGMA foreign_key_check` reports the orphan row.
- **A primary key may contain NULLs** (§5) unless it is an `INTEGER PRIMARY KEY`, is declared `NOT NULL`, or belongs to a `WITHOUT ROWID` or `STRICT` table, a behavior the documentation calls "a bug" kept because many databases depended on it. A test table with a `TEXT PRIMARY KEY` accepted two rows whose key was null. The tables above say `NOT NULL` for this reason.
- **Types are advisory** (§3). SQLite stores what it is given: setting a person's weight, declared `REAL`, to the text `'not weighed'` succeeds, and the value is stored as text. Since version 3.37.0 a table declared `STRICT` rejects it ("cannot store TEXT value in REAL column", followed by the table and column name).

The other engines are stricter about types, and PostgreSQL's reference makes constraints enforced by default. SQLite's documentation describes the others as "rigidly typed" and its `STRICT` tables as imposing "the mandatory datatype constraints found in other SQL database engines" (SQLite, n.d.-a, §3). PostgreSQL 19's reference for `CREATE TABLE` makes a declared constraint `ENFORCED` unless it says otherwise (PostgreSQL Global Development Group, n.d.-b, Parameters), SQL Server's documentation describes a foreign key as a link the database enforces (Microsoft, n.d.-a, Foreign key constraints), and Oracle's says that an enabled constraint checks new data as it is entered or updated (Oracle, n.d.-a, Checks for Modified and Existing Data). These statements come from the vendors' documentation, read on 24 December 2026; the site ran only SQLite.

## Normalization

### Codd's normal form

Normalization is the procedure that turns a table like the prescription file into tables that store each fact once, and its first form comes from Codd (1970, §1.4, p. 381). Some domains in the data systems of his time were themselves relations: an employee record held a job history, which held a salary history, and a list of children. He called such domains nonsimple, and noted that the "repeating group" of then-current terminology is "roughly analogous" to a nonsimple domain (§1.3, pp. 380–381). His procedure eliminates them: copy the primary key of the parent into each subordinate relation, make the copied key part of the subordinate's key, and remove the nonsimple domain from the parent. His employee example ends as four flat relations: employee, keyed by the employee number, and job history, salary history and children, each keyed by the employee number together with its own identifying columns. A relation whose domains are all simple can be stored as a plain two-dimensional array, and Codd noted that this form also suits the exchange of data between systems, being "devoid of pointers". "Further operations of a normalizing kind are possible", he wrote, but "These are not discussed in this paper." Kent (1983, §3, p. 120) cites Codd (1972) among the sources of the second and third normal forms.

Kent (1983) states the first three normal forms in a sentence each, in terms that are easier to apply than the formal definitions:

- **First normal form**: "all occurrences of a record type must contain the same number of fields"; it "excludes variable repeating fields and groups" (§2, p. 120).
- **Second normal form** "is violated when a nonkey field is a fact about a subset of a key." It matters only when the key has more than one column (§3.1, p. 121).
- **Third normal form** "is violated when a nonkey field is a fact about another nonkey field" (§3.2, p. 121).

Kent's summary of the second and third together is that "a nonkey field must provide a fact about the key, the whole key, and nothing but the key" (§3, pp. 120–121), and he ends §3.2 by restating it: a record satisfies both "if every field is either part of the key or provides a (single-valued) fact about exactly the whole key and nothing else" (p. 121). For his examples, an inventory record whose warehouse address is a fact about the warehouse alone and an employee record whose department location is a fact about the department, he lists the same problems: the fact is repeated in many records, a change to it must be made in all of them, the copies can come to disagree, and the fact has no place to live when no record refers to it (§§3.1–3.2, p. 121). The design goal behind the forms is that each fact is stored in exactly one place.

These one-sentence forms are informal. The formal definitions are stated in terms of **functional dependencies** (Kent, 1983, §3.3, p. 121): a column $Y$ is functionally dependent on a set of columns $X$, written $X \to Y$, when rows that agree on $X$ always agree on $Y$. Kent's wording is that it is "invalid" to have two records with the same $X$ and different $Y$, which on this page's reading makes a dependency a rule about what the data may be, not a fact observed in them; Worked problem 2 tests dependencies on the prescription file in that light. Boyce–Codd normal form, the fourth and fifth normal forms that Kent goes on to describe, and algorithms that reach a normal form belong to database design theory. Worked problem 3 proves the one result about decompositions that the page needs.

### Worked example: the prescription file

The published file, `RXQ_RX_J`, has these columns for each row: the person (`SEQN`), whether they took any prescription medicine (`RXDUSE`), the generic drug name and its identifier (`RXDDRUG`, `RXDDRGID`), whether the container was seen (`RXQSEEN`), the number of days taken (`RXDDAYS`), up to three reason codes from the ICD-10-CM classification (`RXDRSC1` to `RXDRSC3`) with their descriptions (`RXDRSD1` to `RXDRSD3`), and the number of medicines the person reported (`RXDCOUNT`). The reasons were reported by the participants, and the survey documentation warns that the codes "should not be considered as diagnoses from physicians" (National Center for Health Statistics, 2020a, Analytic Notes).

**First normal form.** The three reason columns are a repeating group laid out horizontally: a medicine has from zero to three reasons, and the file reserves three slots for every row, mostly empty. A question such as "how many medicines are taken for hypertension" must look in three places. The repair is Codd's procedure: a table `rx_reason` with one row per reason, keyed by the prescription and the position of the reason (1, 2 or 3), which holds 15,565 rows. Whether a value is atomic depends on the questions to be asked of it. 1,073 rows name combination products, such as `ENALAPRIL; HYDROCHLOROTHIAZIDE`. The survey treats each as one product with one identifier, and so does this database; an analysis of individual ingredients would need to split the name into a table of ingredients, and until then a search for one ingredient must use pattern matching, as [[sql-operators-and-clauses|Special Operators and Clauses]] does.

**Second normal form.** Once the rows of the file have an identifier, the medicine within the person, any column that describes the person alone is a fact about part of the key. `RXDUSE` and `RXDCOUNT` are such columns: one person with 22 medicines repeats the same two values 22 times, and nothing prevents two of the copies from disagreeing. `RXDUSE` moves to a table with one row per person (here `questionnaire`). `RXDCOUNT` can be dropped altogether, because it is derivable: for every one of the 4,045 people who reported medicines, it equals the number of their rows. Codd (1970, §2.2.1, pp. 385–386) called a set of relations strongly redundant when it contains a relation with a projection "derivable from other projections of relations in the set", and his first example is a single employee relation that stores the manager's name beside the manager's number, a name the employee rows already hold. A count of rows is derived by aggregation rather than by relational operations, so it falls outside his definition, but the risk is the same: each stored copy of a derivable value is a chance for inconsistency.

**Third normal form.** The drug name is a fact about the drug identifier, not about the prescription; the description of a reason is a fact about its code. These are dependencies between nonkey columns. They can be checked on the data rather than assumed: each of the 666 drug identifiers has exactly one name, and the 241 reason codes include the three special codes 55555, 77777 and 99999, which have no description, while each of the others has exactly one. So drug names move to a `drug` table keyed by identifier, and descriptions to a `condition` table keyed by code. The text "Essential (primary) hypertension", stored 2,483 times in the file, is now stored once.

The result is the right-hand part of the schema above: `prescription` (one row per reported medicine), `drug`, `rx_reason` and `condition`. The four tables hold 106,245 values, and the person-level answers moved to `questionnaire` another 9,254, where the file held 255,359. The comparison flatters the design somewhat, because the database also leaves out two things the file records: whether the interviewer saw the container (`RXQSEEN`), and which of the three codes stands in the name of the 134 medicines without an identifier. Keeping both, as a column of `prescription` and a small table of coded names, brings the four tables to 120,947 values, and 130,201 with the person-level answers in `questionnaire`, about half (51%) of the file (Worked problem 3). These are counts of values, not of bytes on disk, which also depend on how each value and any index is stored; this page measures no bytes. The saving in space is the least of the gains. The normalized design removes the problems Kent lists for his examples, which fall into three kinds of anomaly, here on the prescription file:

- **Update anomalies.** Correcting the wording of a reason's description in the file means changing every row that carries it, 2,483 of them for hypertension; miss one and the data contradict themselves. In `condition` it is one row.
- **Insertion anomalies.** The file cannot record a drug identifier and its name unless someone takes the drug. The `drug` table can.
- **Deletion anomalies.** Deleting the only person who takes a rare drug deletes the only record of its name. With a separate table, it does not.

The design has a cost, which Kent (1983, §1, p. 120) names: normalized records "tend to penalize retrieval", since data once read from one record must be gathered from several. A question that spans the tables, such as which conditions are most often treated with a given drug, now needs joins, the subject of [[sql-joins|Join Queries]]. The usual division of labor follows from that cost: data are stored normalized, so that each fact has one home and updates are safe, and are joined into a wide table, one row per person with many columns, when a model or a plot needs them. The table of 5,533 examined adults used throughout [[exploratory-data-analysis|Performing Exploratory Data Analysis]] is such a join of ten NHANES files. The two views are close relatives: Wickham (2014, §2.3, p. 4) describes tidy data, in which each variable forms a column, each observation a row and each type of observational unit a table, as "Codd's 3rd normal form (Codd 1990), but with the constraints framed in statistical language, and the focus put on a single dataset rather than the many connected datasets common in relational databases" ([[structuring-data|Structuring Data]]).

## Missing values and NULL

SQL marks a missing value with `NULL`, which is not zero, not an empty string and not equal to anything, including another `NULL`. One marker has to stand for situations that are different in kind, and the NHANES tables contain several of them, each documented in the survey's codebooks (National Center for Health Statistics, 2020a, 2020b):

- **Not applicable.** The education question was asked only of adults aged 20 and over, so `education` is NULL for all 3,685 people under 20. Nothing is unknown; the question did not apply.
- **Unknown.** The ratio of family income to the poverty line is NULL for 1,231 of the 9,254 people. A value exists in principle; the survey does not have it.
- **Refused or not known by the respondent.** These are not NULL at all in the published data but codes: 7 for refused and 9 for don't know in `education` (13 adults), 77777 and 99999 in the drug names and the days of use. A query that averages a column holding the code 99999 as if it were a number of days gets an absurd answer, which [[cleaning-data|Cleaning Data]] discusses for the same survey.
- **Known only to a limit.** Age is top-coded at 80, so the 427 people recorded as 80 are 80 or older, and the income ratio is capped at 5 (1,208 people). These values are present but not exact.

The database stores these as published, except the drug-name codes of the 134 medicines without an identifier, which it keeps as NULL (Worked problem 3), so the SQL articles can show how each is handled. Collapsing them into one `NULL` loses the distinction between "did not apply", "refused" and "unknown", which matters whenever the people who refuse a question differ from those who answer it, the case [[cleaning-data|Cleaning Data]] treats as data missing not at random. NULL's behavior in comparisons and logic is covered in [[simple-sql-queries|Simple SQL Queries]], and its behavior in aggregates in [[sql-aggregate-functions|Aggregate Functions]]. One small example of the second: counting the refusal codes separately for the people under 20 and those 20 and over gives 13 for the older group and `NULL`, not 0, for the younger, because a sum over values that are all null is null.

## SQL: a declarative language in several dialects

Codd (1970, §1.5, p. 381) proposed that users query relations through a "universal data sublanguage based on an applied predicate calculus", a language that describes the set of data wanted rather than the steps for finding it. Chamberlin and Boyce (1974), at the same IBM laboratory, wrote for users who were not computer specialists, such as accountants, engineers, architects and urban planners (p. 250). In the calculus-based languages a query typically required its writer to define variables ranging over rows and to state conditions with quantifiers (p. 251), which they "believed" required too much sophistication for the ordinary user (pp. 257–258). Their earlier language SQUARE eliminated the quantifiers (p. 251), and SEQUEL, a "structured English query language", put the same operations into English keywords (pp. 251, 253); the authors state that, without bound variables or quantifiers, its operations can be shown to have power equivalent to the first-order predicate calculus (abstract, p. 249). Oracle's SQL reference states that "SEQUEL later became SQL" (Oracle, n.d.-b, History of SQL), and IBM's account of the period credits Chamberlin and Boyce as the co-inventors of SQL, developed alongside the System R project begun in 1973 (IBM, n.d.).

SQL became an American National Standard, ANSI X3.135, approved on 16 October 1986 (American National Standards Institute, 1986, Foreword). The international standard is ISO/IEC 9075, revised in 2023, the latest version PostgreSQL 19's documentation names (read 24 December 2026), and products depart from it. PostgreSQL's documentation notes that most systems claiming conformance to SQL-92 met only its entry level, and says of its own support that many required features are present, "though sometimes with slightly differing syntax or function" (PostgreSQL Global Development Group, n.d.-c, Appendix D); it adds that "no current version of any database management system claims full conformance to Core SQL:2023". SQL comes in **dialects**: PostgreSQL, MySQL, SQL Server, Oracle and SQLite differ in details, from the function that computes a logarithm ([[sql-aggregate-functions|Aggregate Functions]]) to whether `FULL JOIN` exists ([[sql-joins|Join Queries]]). The articles of the Databases collection use SQLite, because it ships with Python and needs no server, and note the differences from the other main dialects where they change a result. The SQLite documentation states that SQLite "is not intended as a replacement or competitor" to client-server databases such as PostgreSQL (SQLite, n.d.-a, §2): it is an embedded engine with no separate server process, and a complete database is "contained in a single disk file" (SQLite, n.d.-c).

SQL statements fall into a few groups:

- **Data definition**: `CREATE TABLE`, `ALTER TABLE`, `DROP TABLE`, `CREATE INDEX`, as in the tables above.
- **Data manipulation**: `INSERT`, `UPDATE`, `DELETE`.
- **Queries**: `SELECT`, which reads data and changes nothing. Most of a data scientist's SQL is queries, and so are the articles from [[simple-sql-queries|Simple SQL Queries]] to [[sql-subqueries|Subqueries]].
- **Transaction control**: `BEGIN`, `COMMIT`, `ROLLBACK`, covered with Python in [[sql-queries-in-python|Queries in Python]].

A few lexical rules, as PostgreSQL's documentation states them (PostgreSQL Global Development Group, n.d.-d, §4.1): key words are not case-sensitive (`SELECT` and `select` are the same), and writing them in capitals is a convention; tokens are normally separated by whitespace (spaces, tabs, newlines), so line breaks and indentation can be used freely for layout; a semicolon ends a command; and two hyphens begin a comment that runs to the end of the line, which SQLite's documentation states in the same terms (SQLite, n.d.-d). String literals take single quotes, `'female'`, and the standard reserves double quotes for identifiers such as column names; SQLite relaxes that rule, reading a double-quoted string as a literal when it names no column, with consequences shown in [[simple-sql-queries|Simple SQL Queries]] (SQLite, n.d.-a, §8).

SQL is **declarative**. A query states what result is wanted, and the database decides how to compute it: which table to read first, whether to use an index, how to perform a join. Chamberlin and Boyce (1974, p. 250) placed their language in a "gradual evolution from procedural to declarative problem specification". The BMI query in the NHANES database returned the same rows with and without an index because it described a set, not a procedure. The SQLite documentation, describing the steps by which a `SELECT` is evaluated, cautions that the description "is purely illustrative" and that "in practice neither SQLite nor any other SQL engine is required to follow this or any other specific process" (SQLite, n.d.-b, §1). The logical order in which the clauses of a query take effect is set out in [[simple-sql-queries|Simple SQL Queries]] and [[sql-aggregate-functions|Aggregate Functions]].

## Terms used on this page

- **Relation**: a set of tuples over named domains; in SQL, approximated by a table with a key.
- **Tuple**: one element of a relation; a row.
- **Domain**: the set of values a column may take.
- **Degree**: the number of domains (columns) of a relation.
- **Data independence**: programs that keep working when the way data are stored changes.
- **Primary key**: a column or set of columns whose values identify each row; a **candidate key** is any minimal such set, a **composite key** one of several columns, and a **surrogate key** a value with no meaning beyond identity.
- **Foreign key**: a column or set of columns whose values must be values of a primary key, in another table or the same one.
- **Schema**: the tables, their columns and the links between them.
- **Cardinality**: how many rows on one side of a link can match one row on the other (one-to-one, one-to-many, many-to-many).
- **Functional dependency** $X \to Y$: rows that agree on $X$ agree on $Y$.
- **Normal forms**: first (no repeating groups), second (no nonkey fact about part of a key) and third (no nonkey fact about another nonkey column).
- **Update, insertion and deletion anomalies**: the inconsistencies and losses that storing one fact in many rows invites.
- **NULL**: SQL's marker for a missing value.
- **Dialect**: one product's version of SQL.

## Worked problems

The three problems settle claims made above about the prescription file: that it has no natural key, that its dependencies can be tested, and that the split into four tables loses nothing that the database keeps. The script `relational-databases.py` computes every number in them on SQLite 3.49.1 (Python 3.13).

**Problem 1 (no set of the file's columns is a key).** Show that no combination of the 13 published columns can serve as the primary key of the 14,434 rows of reported medicines, so that a surrogate key is needed and not only convenient.

*Approach.* A set of columns is a key only if no two rows agree on all of it. If two rows agree on every column, they agree on every subset of the columns, so a single pair of identical rows rules out every candidate at once. It is therefore enough to look for rows that repeat an earlier row in all 13 columns.

*Solution.* Fifteen rows do: 30 rows form 15 identical pairs, the same person reporting the same generic drug with the same days of use, the same reasons and the same answer about the container. No subset of the columns separates the two rows of a pair, so no subset is a key. The weaker candidate tried first above, the pair (person, drug identifier), fails more often, with 60 repeated pairs, because rows that differ in days or reasons still repeat it. The NCHS documentation's reasons for such repeats (two brand names with one generic name, two forms of one product) describe distinctions the public file does not record, so no choice among its columns can recover them. Kent (1983, §3.3, p. 121) notes that functional dependencies "only exist when the things involved have unique and singular identifiers"; on this page's reading, the 15 pairs are such a case: the published columns hold nothing that tells the two medicines of a pair apart. The surrogate `rx_id`, a number given to each reported medicine in file order, is the only identifier the data support. Whether any public NHANES file records the brand names or dosage forms that would separate the 15 pairs, and so whether a natural key exists for these data at all, has not been checked.

**Problem 2 (testing a functional dependency in SQL).** A column $Y$ is functionally dependent on a set of columns $X$, written $X \to Y$, when any two rows that agree on $X$ also agree on $Y$. Give a query that tests a dependency on a table, prove that it does, and apply it to the dependencies the normalization relied on.

*The test.* Group the rows by $X$. The dependency holds exactly when no group contains two different values of $Y$:

```sql
SELECT RXDDRGID FROM raw_rx WHERE RXDDRGID <> ''
GROUP BY RXDDRGID
HAVING COUNT(DISTINCT RXDDRUG) > 1;      -- no rows: each identifier has one name
```

*Proof.* If two rows agree on $X$ and differ on $Y$, they fall in the same group, and that group has at least two distinct values of $Y$, so the query returns it. Conversely, a group returned by the query has two rows with the same $X$ and different $Y$, which is a violation. So the query returns no rows if and only if the dependency holds on the table.

*A gap, and its repair.* `COUNT(DISTINCT Y)` ignores NULLs ([[sql-aggregate-functions|Aggregate Functions]]), so a group holding one value and one NULL passes the test. On a three-row table with $x = 1$ paired with `'a'` and with NULL, the query above finds no violation. Adding `MAX(Y IS NULL)` to the count, so that a NULL counts as one more value, finds it. Whether a NULL should count as a disagreement is a choice; the strict form is the safe one for normalization, since a NULL beside a value means the two rows do not record the same fact.

*Results.* On the raw file, in both forms, the drug identifier determines the name and the name the identifier (666 of each, one to one); the person determines `RXDUSE` and `RXDCOUNT`; and the first reason code determines its description, once the three special codes, which have none, are set aside. As a check that the test can fail, the person does not determine the drug: 2,719 of the 4,045 people who reported medicines have more than one drug identifier (2,730 if a medicine recorded without an identifier, which the file stores as an empty string, counts as one more value). `RXDCOUNT` equals the number of rows for all 4,045, the fact that made it removable. A query of this kind can refute a dependency but not establish it: the data show that no two rows disagree, not that no future row will. The dependency is a statement about what the columns mean, and the data are only evidence for it. Two such statements matter beyond this file and are untested here: whether each drug identifier keeps one name in other survey cycles (the same test on the union of this file and the 2015 to 2016 file, `RXQ_RX_I`, would show it), and whether each reason code keeps one description across revisions of ICD-10-CM (a comparison of the 241 descriptions with the official code tables of later years would show it, and a failure would mean `condition` needs a version column).

**Problem 3 (the decomposition loses nothing that the database keeps).** Prove that splitting a table on a functional dependency loses no information, and check that joining `prescription`, `drug`, `rx_reason`, `condition` and `questionnaire` gives back the file.

*The theorem.* Let a table have columns $X$, $Y$ and $Z$ (each a set of columns, with $Z$ the columns in neither $X$ nor $Y$), and let $X \to Y$ hold in it. Split it into its projections on $X \cup Y$ and on $X \cup Z$. Then the natural join of the two projections is the original table (Abiteboul, Hull and Vianu, 1995, Proposition 8.2.2, p. 164). In words: when $X$ determines $Y$, the facts about $Y$ can be stored once per value of $X$ and joined back without creating or losing a row. The splits of the drug name and of the reason descriptions above are of this kind; moving the reasons to `rx_reason` is a reshaping, which the rebuild below checks.

*Proof.* Every row $t = (x, y, z)$ of the table has projections $(x, y)$ and $(x, z)$, which agree on $X$, so the join contains $t$. For the converse, take a row $(x, y, z)$ of the join. It comes from a row $t_1 = (x, y, z_1)$ of the table and a row $t_2 = (x, y_2, z)$. These two rows agree on $X$, so by the dependency $y_2 = y$, and $t_2 = (x, y, z)$ is a row of the table. The join therefore contains exactly the original rows. Without the dependency the converse can fail: the join can pair $y$ from one row with $z$ from another and create rows that were never there. Abiteboul, Hull and Vianu (1995, Proposition 8.3.3, p. 171) state the exact condition: when $X$, $Y$ and $Z$ partition the columns and only functional dependencies are known, the split is lossless on every table satisfying them if and only if they imply $X \to Y$ or $X \to Z$.

*Application.* The theorem is stated for relations, which have neither duplicate rows nor NULLs, and the file has both. The surrogate `rx_id` removes the duplicates: with it in $X$, every row is distinct. The split of the drug name uses `drug_id` $\to$ name; the split of each reason's description uses code $\to$ description; and the reasons themselves move to `rx_reason` with their position, so the three columns can be laid out again. NULL drug identifiers match nothing in a join, so the rebuild uses left joins for them. The query in the script rebuilds all 14,434 rows of reported medicines with the person, `RXDUSE`, the drug identifier and name, the days, the three codes and descriptions, and `RXDCOUNT` computed as a count, and it agrees with the file in all 12 of these columns in every row, with the drug name of the 134 medicines without an identifier taken as missing on both sides. The 5,209 rows of people who reported no medicine are recovered from `questionnaire`, where `rx_use` is not 1 for exactly 5,209 people.

*What the database does not keep.* Two things in the file do not come back. `RXQSEEN` was not loaded at all (the interviewer saw the container for 12,543 medicines). And for the 134 medicines without an identifier, the file's name column holds which of the codes 55555, 77777 or 99999 applied, while the database keeps only a NULL. Neither loss is caused by normalization; they are choices of what to load. Adding `RXQSEEN` as a column of `prescription` and a two-column table of the 134 coded names would make the rebuild complete at a cost of 14,702 more values (120,947 against 106,245): 120,947 in the four tables, 130,201 with `questionnaire`, 51% of the file's 255,359. How much of that saving survives on disk has not been measured; storing the file as one wide SQLite table and as the normalized tables, with and without indexes on the foreign keys, and comparing their page counts from SQLite's `dbstat` table would measure it.

## A database keeps the meaning that is declared

A relational database separates what the data mean from how they are stored, and it keeps only as much meaning as is declared to it. Row order was never declared, so an index could change it, and the BMI query kept its rows and lost its order. A key is declared, and the database rejects a second drug `d00749`; a foreign key is declared too, and SQLite accepted an orphan prescription while enforcement was switched off, so a declaration holds only where the engine enforces it. A functional dependency is a statement about meaning that the data can refute and never prove: the prescription file refuted the candidate key (person, drug) with 60 repeated pairs and did not refute `drug_id` $\to$ name, and normalization turned each dependency it split on into a table with a key, where the database can then guard it. What was never declared is lost when the data are reduced to one marker: one `NULL` cannot say whether a question did not apply, was refused or went unanswered.

[[simple-sql-queries|Simple SQL Queries]] begins querying the NHANES database: reading one table with `SELECT`, `FROM` and `WHERE`, and the three-valued logic that the NULLs described here bring into every condition. [[sql-joins|Join Queries]] puts the four prescription tables back together and shows what happens when a join ignores the cardinalities of the schema, and [[sql-queries-in-python|Queries in Python]] covers transactions, the other guarantee a database adds to files. [[structuring-data|Structuring Data]] does in pandas the reshaping that tidy data and third normal form share.

## In Python

The database is built from the public NHANES files by `tools/experiments/data-science/sqldata.py` in the site's repository. The pattern is the one [[sql-queries-in-python|Queries in Python]] explains in detail: connect, create the tables, insert the rows with placeholders, commit.

```python
import sqlite3

con = sqlite3.connect("nhanes.db")
con.execute("PRAGMA foreign_keys = ON")      # SQLite does not enforce them by default
con.executescript(SCHEMA)                     # the CREATE TABLE statements
con.executemany("INSERT INTO drug VALUES (?, ?)", drug_rows)
con.commit()
con.execute("PRAGMA foreign_key_check").fetchall()   # [] when every reference resolves
```

The numbers in this article are computed by `tools/experiments/data-science/relational-databases.py`, which builds the database, checks the dependencies on the raw file and exercises the constraints on a scratch copy.

## References

- Abiteboul, S., Hull, R., and Vianu, V. (1995). *Foundations of Databases*, §§8.2–8.3 (Definition 8.2.1, p. 163; Proposition 8.2.2, p. 164; Proposition 8.3.3, p. 171). Addison-Wesley. Chapter 8 as published by the authors online, http://webdam.inria.fr/Alice/
- American National Standards Institute (1986). *American National Standard for Information Systems - Database Language - SQL* (ANSI X3.135-1986). Approved 16 October 1986. Copy consulted: the National Bureau of Standards' issue as FIPS PUB 127 (1987), https://nvlpubs.nist.gov/nistpubs/Legacy/FIPS/fipspub127.pdf
- Chamberlin, D. D., and Boyce, R. F. (1974). SEQUEL: A structured English query language. In *Proceedings of the 1974 ACM SIGFIDET Workshop on Data Description, Access and Control* (Ann Arbor, May 1974), 249–264. https://doi.org/10.1145/800296.811515 (The DOI's registered metadata dates the proceedings 1976; the workshop and paper are from 1974.)
- Codd, E. F. (1970). A relational model of data for large shared data banks. *Communications of the ACM*, 13(6), 377–387. https://doi.org/10.1145/362384.362685
- Codd, E. F. (1972). Further normalization of the data base relational model. In R. Rustin (Ed.), *Data Base Systems* (Courant Computer Science Symposia 6). Prentice-Hall. Also IBM Research Report RJ909. Cited from Kent (1983, References).
- IBM (n.d.). The relational database. *IBM History*. https://www.ibm.com/history/relational-database Accessed 24 December 2026.
- Kent, W. (1983). A simple guide to five normal forms in relational database theory. *Communications of the ACM*, 26(2), 120–125. https://doi.org/10.1145/358024.358054 Quotations and pages follow the printed article; section numbers are the same in the author's web copy, https://www.bkent.net/Doc/simple5.htm
- Microsoft (n.d.-a). Primary and foreign key constraints. *SQL Server documentation*. https://learn.microsoft.com/en-us/sql/relational-databases/tables/primary-and-foreign-key-constraints Accessed 24 December 2026.
- Microsoft (n.d.-b). LIKE (Transact-SQL). *SQL Server documentation*. https://learn.microsoft.com/en-us/sql/t-sql/language-elements/like-transact-sql Accessed 24 December 2026.
- National Center for Health Statistics (2020a). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Prescription Medications (RXQ_RX_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/RXQ_RX_J.htm
- National Center for Health Statistics (2020b). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Demographic Variables and Sample Weights (DEMO_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DEMO_J.htm
- Oracle (n.d.-a). Data integrity. *Oracle AI Database Concepts*, release 23. https://docs.oracle.com/en/database/oracle/oracle-database/23/cncpt/data-integrity.html Accessed 24 December 2026.
- Oracle (n.d.-b). History of SQL. *Oracle AI Database SQL Language Reference*, release 23. https://docs.oracle.com/en/database/oracle/oracle-database/23/sqlrf/History-of-SQL.html Accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-a). Transactions. *PostgreSQL documentation*, version 19. https://www.postgresql.org/docs/current/tutorial-transactions.html Accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-b). CREATE TABLE. *PostgreSQL documentation*, version 19. https://www.postgresql.org/docs/current/sql-createtable.html Accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-c). SQL conformance. *PostgreSQL documentation*, version 19. https://www.postgresql.org/docs/current/features.html Accessed 24 December 2026.
- PostgreSQL Global Development Group (n.d.-d). Lexical structure. *PostgreSQL documentation*, version 19. https://www.postgresql.org/docs/current/sql-syntax-lexical.html Accessed 24 December 2026.
- Python Software Foundation (n.d.). sqlite3: DB-API 2.0 interface for SQLite databases. *The Python Standard Library*. https://docs.python.org/3/library/sqlite3.html Accessed 24 December 2026.
- SQLite (n.d.-a). Quirks, caveats, and gotchas in SQLite. https://sqlite.org/quirks.html Accessed 24 December 2026.
- SQLite (n.d.-b). The SELECT statement. https://sqlite.org/lang_select.html Accessed 24 December 2026 (page last updated 5 December 2026).
- SQLite (n.d.-c). About SQLite. https://sqlite.org/about.html Accessed 24 December 2026.
- SQLite (n.d.-d). SQL comment syntax. https://sqlite.org/lang_comment.html Accessed 24 December 2026.
- SQLite (n.d.-e). SQLite foreign key support. https://sqlite.org/foreignkeys.html Accessed 24 December 2026.
- Wickham, H. (2014). Tidy data. *Journal of Statistical Software*, 59(10), 1–23. https://doi.org/10.18637/jss.v059.i10
