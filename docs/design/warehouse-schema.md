# Warehouse schema: draft 2, after review (Nov 2026)

The relational schema for omnipedia.tech's Azure SQL database. Draft 1 was critiqued by an outside reviewer
(Nov 14); this draft records what was adopted, what was adjusted and why, and the schema to build first.
Context: `docs/plan.md`, section "Database layer".

## Situation

- **The site.** A Flask site; about 650 Markdown pages (course wiki articles, a library of reading notes,
  topic landing pages) in git, which stays the source of truth for writing. Search (BM25F) and a
  bibliography (2,025 works, 3,281 citations) are built in memory at startup.
- **The database.** Azure SQL, Basic tier (2 GB, 5 DTUs), T-SQL, empty except `meta.schema_migrations`.
  Changes go through numbered migrations (`tools/db/migrate.py`), and backups are verified
  (`backup.py`, `restore.py`).
- **Purpose.**
  1. Analysis as SQL over the site's content and records.
  2. Later, data the live site writes.
  3. Daily T-SQL practice for the owner.
- **Rules.**
  - The site never depends on the database to serve pages.
  - No personal data.
  - Credentials only in settings.

## Decisions

### Adopted from the review

1. **Every table has an authority class**, recorded in `meta.table_class`:
   - *derived*: rebuilt from git by the loader;
   - *imported*: historical records loaded from files in git, such as the review ledger and search judgments;
   - *authoritative*: written only through the database, such as future runs, Talk pages and logs.

   The loader may only reconcile derived and imported tables, and it refuses to touch the rest.
2. **Integer surrogate keys, plus an identity that survives rebuilds.** `page_id` is for joins; `page_uid`
   (a GUID) is permanent; `slug` and route are current and may change; former routes go in `page_alias`.
3. **History comes from git, not temporal tables.** `content.page_revision` holds one row per commit that
   changed a page's file:
   - the commit SHA, the blob SHA, the path, author and commit dates, and the message;
   - the role trailers (`Written-by:`, `Reviewed-by:`) once commits carry them.

   A git commit's author is not assumed to be the page's writer: in this repository nearly every commit is
   the owner's account, co-authored by a model. Temporal tables are kept for future authoritative state
   only.
4. **Reconciling load, not wholesale replacement and not `MERGE`.**
   - The loader parses the whole source at one commit into staging, keyed by `load_id`, and validates it.
   - It then applies explicit `INSERT`, `UPDATE` and soft-retire statements in one short transaction.
   - Its invariants:
     - **idempotent:** the same commit twice changes nothing;
     - **atomic:** readers never see half a load;
     - **failure-isolated:** a failed load leaves the last good state, and is recorded in `meta.load`;
     - **never backwards** (0010): a load of a commit older, by first-parent depth on main, than the latest
       successful load is refused before it records anything; a rollback is explicit (`load.py --allow-rollback`).
   - A guard refuses to retire more than 5% of pages without an explicit flag.
5. **Pages are retired, never deleted.** `publication_status` is `active` or `retired`. A restored file with
   the same identity reactivates its old row.
6. **Reviews name what they reviewed.**
   - `review.ledger` gains `reviewed_revision_id` and `reviewed_content_sha256`, plus provenance: source row
     number and original row text.
   - For the 685 existing rows, the loader infers the revision (the last commit touching the page on or
     before the review date) and marks it `revision_match = 'inferred'`. A row it cannot match is
     left `NULL`, never guessed.
   - New ledger rows record the content hash directly. `ledger add` gains a column for it.
7. **A view separates three review states.** `review.page_review_status` distinguishes *never reviewed*,
   *outdated* (the content changed since the last review) and *incomplete* (the last verdict was not a pass).
8. **Search evaluation keeps its provenance.**
   - **Queries:** `search.query_version` holds the text and stated need, hashed.
   - **Judgments:** each belongs to a `search.judgment_set`, e.g. "skim, Nov 14", "full-read, Nov 14", or
     "owner, pending". Each judgment records the page revision judged, so provisional, independent and
     adjudicated grades never overwrite one another.
   - **Runs:** each `search.run` records its corpus load, code SHA, configuration (hash and JSON) and
     status. A document appears at most once per run and query (`UNIQUE (run_id, query_id, page_id)`).
9. **nDCG reports its coverage.**
   - The view returns nDCG@10 together with J@10, the share of the top ten that has been judged, and states
     that unjudged pages count as grade 0. That is what `tools/search/evaluate.py` does now.
   - Gain is 2^r − 1, and the ideal DCG comes from all judged pages for the query.
10. **Passages carry provenance:** text hash, `chunker_version`, and source offsets. Text before the first
    heading belongs to a section of its own. Fenced code, display math, tables and reference entries are
    never split.
11. **Links keep the raw target as written**, the resolved page if any, the anchor text and the position.
12. **Key-length safety:** no URL or free-text locator is part of a key. URLs and locators get surrogate
    keys, plus a hash column where lookups need one.
13. **Embeddings and full-text search are deferred** until a retrieval experiment needs them. Embeddings
    will go in their own table keyed by passage, model and text hash. Azure SQL's native `VECTOR` type is
    to be checked when that work starts.
14. **No logs yet.** Raw query text can carry personal data even with no IP address or user agent. When
    logging starts, it begins with non-content metrics (channel, result count, latency, time bucket,
    zero-result flag). Collecting query text, if ever, needs its own policy: filtering, a retention
    limit and a `/privacy` update.
15. **Authors stay ordered strings and tags stay flat** (soft labels, by the site's design).

### Adjusted, with reasons

- **The page identity lives in a lock file, not in frontmatter.** The review preferred a `uid:` field in
  each file. But:
  - adding it would touch all ~650 pages, including the library, which is frozen for the owner's paper;
  - the bibliography already uses a committed lock file, `app/content/bibliography/ids.lock.json`, the
    same way;
  - renames are rare: one in the site's life, recorded in `SLUG_ALIASES`.

  So `app/content/pages.lock.json` maps each `page_uid` to its current slug. A rename updates the lock and
  `SLUG_ALIASES` together, and CI fails if a locked page disappears without a retirement or alias.
- **Routes:** slugs are already unique across the wiki and the library (a site rule, enforced at startup),
  so the slug is unique by itself. The section is stored, and `(section, slug)` is unique as well.
- **Coverage:** the review assumed six judged pages per topical query. Six is the owner's calibration
  subset; the pooled set has 20 judged pages per query, every pooled pair judged by the model judges.
  J@10 is 0.998. The coverage caution stands for future rankers that surface new pages.
- **Heading fragments in links:** none are used today, so the column for them is left out. The raw-target
  column keeps them if they appear.

### Deferred

Explicit work-to-note mapping (`bib.work_note`, inspectable and correctable; the bibliography's URL match is
the starting point), claims and evidence, study and experiment records, publication events, logs.

## Schema to build first (migration 0002)

```sql
meta.table_class    (schema_name, table_name, authority /* derived | imported | authoritative */,
                     PK(schema_name, table_name))
meta.load           (load_id PK, git_sha, parser_version, started_at, finished_at, status,
                     pages_seen, pages_changed, pages_retired, error,
                     commit_depth NULL /* 0010: first-parent depth on main; the watermark */)

content.page        (page_id int IDENTITY PK, page_uid uniqueidentifier UNIQUE, section, slug,
                     UNIQUE(section, slug), type, title, summary, topic_page_id FK NULL, course,
                     sort_order, note_date, authors_text, source_url, word_count,
                     publication_status CHECK (active|retired), current_revision_id FK NULL,
                     content_sha256 binary(32), first_load_id, last_load_id)
content.page_alias  (alias_id PK, page_id FK, old_route nvarchar(400) UNIQUE, created_at)
content.page_revision (revision_id bigint IDENTITY PK, page_id FK, git_commit_sha char(40),
                     git_blob_sha char(40), source_path, authored_at, committed_at, author_name,
                     commit_message, written_by NULL, reviewed_by NULL, content_sha256 binary(32),
                     UNIQUE(page_id, git_commit_sha))
content.section     (section_id PK, page_id FK, ordinal, heading NULL, level, word_count,
                     UNIQUE(page_id, ordinal))
content.tag         (tag_id PK, name UNIQUE)
content.page_tag    (page_id FK, tag_id FK, PK(page_id, tag_id))
content.link        (link_id PK, from_page_id FK, from_section_id FK, ordinal, raw_target,
                     to_page_id FK NULL, anchor_text)
```

Passages, the bibliography, the review ledger and search evaluation follow in migrations 0003 to 0006,
each with its loader step and acceptance tests.

## As built

Migrations 0002 to 0006 follow the decisions above, with these departures. The migration files'
comments give the reasons in full.

**0002 to 0005 (content, passages, bibliography, review ledger)**

- **A `stage` schema.** The loader writes each parse into `stage.*` tables keyed by `load_id`, then
  reconciles from them (decision 4 names staging but not where it lives).
- **Extra constraints on sections and links.** `content.section` has a shape check (section 0 has no
  heading and level 1; others have a heading and level 2 or 3) and a redundant `UNIQUE (section_id,
  page_id)`, so `content.link` can use a composite foreign key that proves a link's section is on the
  link's page. Links are unique by `(from_page_id, ordinal)`.
- **Tags compare case-sensitively** (`Latin1_General_100_BIN2`), so two spellings on the site stay two tags.
- **`meta.[load]`** is bracketed in every statement, because `LOAD` is a reserved word.
- **`bib.note_source`**, a table not in the draft: the source of each page in the three keys
  `app/bibliography.py` matches notes by, so `bib.reading_queue` can reproduce the module's match in SQL.
  It is not the deferred `bib.work_note`.
- **Extra `bib.citation` columns**: `read_status`, `is_note`, `parse_error`, `subsection` and `body_line`,
  so every References entry is kept, including notes about the list and entries the parser failed on.
- **The ledger's own hash column.** `docs/review-ledger.tsv` gained a trailing `content_sha256` column
  (written by `ledger add`); `review.ledger` keeps it as `recorded_content_sha256`, separate from
  `reviewed_content_sha256`, which falls back to the inferred revision's hash.
- **A fifth review state, `unknown`**, in `review.page_review_status`: the reviewed text is not known (no
  recorded hash, no inferable revision), so whether the page changed cannot be told.
- **Only `pass` counts as a pass.** `revise` means the reviewer found problems and edited the page, so the
  edited text has not itself passed; such pages are `incomplete`.

**0006 (search evaluation)**

- **Query ids are the files' codes** (`T01`, `K042`, `L07`), used as the key instead of an integer
  surrogate: short, assigned by us and stable. The legacy ids are positional, as `metrics.py` makes them.
- **Queries are retired, never deleted**, and query versions are never deleted, because runs reference
  them. A query's `current_version_id` names the wording its file holds now; returning to an earlier
  wording reuses that version.
- **`search.run_query`**, a table not in the draft: each query a run ran, with the version it ran and its
  result count, so a query that returned nothing counts as nDCG 0 instead of dropping out of a mean.
  `run_result` is keyed by `(run_id, query_id, rank)` and still has `UNIQUE (run_id, query_id, page_id)`.
- **Runs record `code_dirty`**, and like loads a `finished_at` and an `error`. They are written only by
  `tools/db/record_run.py`, which refuses unless the working tree's pages are the latest succeeded load's.
- **Judgment sets come from a new file**, `tools/search/eval/judgment-sets.tsv` (name, judge, date,
  notes file, protocol). Set names are the `judge` values of `qrels.tsv`; the owner's set is added when
  their grades are.
- **Judgments keep the file's key**, `(set, query, slug as written)`, with the resolved `page_id` nullable,
  so sets never overwrite one another. A judgment's query version is the one current when it was first
  loaded and is never moved. Its `judged_revision_id` is inferred from the set's date and marked
  `revision_match = 'inferred'`, as for the ledger. Reasons come from judging-notes lines that name a query
  and page; method notes stay in the files.
- **A filtered unique index** allows at most one judgment per set, version and resolved page, so an old
  slug and its rename cannot both count one result.
- **`search.ndcg10` is per judgment set** (`evaluate.py` averages judges unless `--judge` is given). It
  returns NULL where the ideal DCG is 0, as `evaluate.py` returns NaN, and carries `dcg10` and
  `ideal_dcg10` beside `ndcg10` and `j10`.

**Loading after every deploy (Nov 15)**

- **Parse and apply are split.** The parse needs git history, which only the deploy job has; the database
  is reachable only from App Service (GitHub's runners are outside its firewall). The deploy job writes the
  parse as a snapshot (`tools/db/load.py --snapshot`: one gzipped file, a header line with the commit,
  parser version and latest migration number, then every stage table's rows), and ships it with the app.
  The apply half (`app/warehouse_load.py`: staging and the reconciling transaction, unchanged) runs at
  startup in a background thread. `load.py` locally does both, passing through the same format in memory.
- **Once per commit, one loader at a time.** A startup does nothing if the commit has a succeeded load;
  otherwise it takes an application lock (`sp_getapplock`, session-owned, 2 s wait), so one worker of one
  instance loads and the rest give up; `load.py` takes the same lock (waiting up to ten minutes). Loads
  left `running` by a killed process are marked failed (`abandoned`) by the next load.
- **No automatic migrations.** If `meta.schema_migrations` is behind the snapshot's latest migration, the
  startup load is skipped (logged); after three failed loads of a commit it stops retrying.

## Acceptance tests (run against a rebuild from the repository)

1. Loading the same commit twice changes nothing.
2. A renamed page keeps its identity, revisions and links.
3. Retiring and restoring a page keeps its history.
4. Changing one page marks only that page's reviews as outdated.
5. A failed load leaves the previous state intact and is recorded.
6. A link to an unwritten page is kept, and resolves when the page appears.
7. Page revisions reproduce the text at each commit (`git show <blob>`).
8. A clean rebuild gives the same logical data, though integer ids may differ.
9. All 685 ledger rows are recoverable, with no fabricated metadata.
10. Search runs stay tied to their corpus load and configuration.
