# Databases collection under the revised style guide (2026-12-24)

The first collection after Information Retrieval: the collection page and its seven articles (Relational Databases,
Simple SQL Queries, Special Operators and Clauses, Aggregate Functions, Join Queries, Subqueries, Queries in Python),
with their scripts in `tools/experiments/data-science/`.

## Method

As for the IR parts: a writer per page under the guide and the IR lessons, a fact diff against the live page, a
separate reviewer, a fix round by the writer, and a re-check by the same reviewer. All agents were Claude Opus 5.5.
New for this collection: every SQL query a page shows must be the query its script runs, with the stated result;
reviewers reran the queries against the script's database and checked dialect statements against current vendor
documentation. The baseline run reproduced every script's committed JSON byte for byte. Script edits were
append-only: every earlier output line is unchanged.

## What changed

- **Errors fixed in the old pages:** codes beginning with I placed in the wrong ICD-10-CM chapter (I00-I99 is chapter 9);
  a nine-drug list described as eight; NHANES education code 9 called a refusal (it is "don't know"); "the education
  question is asked of adults 20 and over" (DMDEDUC3 asks ages 6-19; the database loads only DMDEDUC2); "up to four
  readings per person" (readings are numbered 1-4, but no one has more than three rows); reason codes called diagnoses
  (the survey says they "should not be considered as diagnoses from physicians"); a Bloom filter said to screen lookups
  it never consults; a Codd location; several unsourced or overstated dialect and performance claims.
- **Every page's "computed by the script" sentence is now true.** Each writer had added numbers from hand-run queries;
  the fix rounds added them to the scripts with asserts (for example Join Queries 7 -> 44 assert statements, Special
  Operators 7 -> 56). Query plans are asserted only on SQLite 3.49.1.
- **Open questions** sections were removed, as on 180 of 183 revised IR pages: each limit now stands in the body where
  its result is derived; proposed experiments are kept for the experiment pass.
- **MySQL.** dev.mysql.com refused automated access. Under the owner's rule not to get around a refusal (archive copies
  included), MySQL claims were kept only as the live pages stated them, and new ones were dropped; three bibliography
  ids no longer cited are recorded as removed (two MySQL pages, and Heath (1971), which could not be consulted and which
  no consulted source credits with the theorem). The list of claims for the owner to check in a browser is kept with the
  working papers.
- Shared files: the folder README and `sqldata.py`'s docstring lost their "unit" wording and record the two NHANES
  corrections; `sql-aggregate-functions.py` finds the older SQLite's Python from its own checkout (or
  `OLD_SQLITE_PYTHON`) and skips that comparison with a note when it is absent.

## Records

Working papers (briefs, memos, reviews with re-checks, fact diffs, the owner's browser-check list and the experiment
list) are in the owner's vault, `vault-claude/databases-wording-2026-12-24/`. Ledger: one `guide-rewrite-1` row per page.
