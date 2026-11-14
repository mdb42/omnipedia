# Warehouse schema: first draft for critique (Nov 2026)

A proposed relational schema for omnipedia.tech's Azure SQL database, written to be argued with. Context:
`docs/site-roadmap.md`, section "Database layer".

## Situation

- **The site.** A Flask site; about 650 Markdown pages (course wiki articles, a library of reading notes
  on ML research, topic landing pages) in git, which stays the source of truth for writing. Search
  (BM25F) and a bibliography (2,025 works, 3,281 citations) are built in memory at startup.
- **The database.** Azure SQL, Basic tier (2 GB, 5 DTUs), T-SQL. It is empty except `meta.schema_migrations`;
  the old wiki's tables were backed up, test-restored and dropped (migration 0001). Changes go through
  numbered `.sql` migrations (`tools/db/migrate.py`).
- **Purpose.**
  1. A *derived warehouse*, reloaded from the content: analysis as SQL views instead of Python loops.
  2. Later, data the live site *writes*: search and API query logs, Talk pages, agent runs.
  3. The owner wants real daily SQL practice for their career, so idiomatic T-SQL is a goal, not a side
     effect.
- **Rules.**
  - The site never depends on the database to serve pages.
  - No personal data in logs.
  - Credentials only in settings.

## The data that exists today

| Source | Shape |
|---|---|
| Page frontmatter | `title`, `summary`, `tags` (comma list, soft labels), `topic` (parent landing page), `type` (`topic` for landing pages), `course`, `order`; reading notes add `date`, `authors` (free text), `source` (URL) |
| Page body | Markdown with `##` sections; `[[slug]]` and `[[slug|text]]` links (links to unwritten pages allowed); math; a `## References` list |
| Bibliography | works with stable ids (a committed lock file), type, authors, year, title, container, DOI, arXiv id, URLs; citations = entries on pages, each with a page, a position, locators ("chapter 4"), a per-citation read status; variant renderings |
| Review ledger | `docs/review-ledger.tsv`, 685 rows: date, page, pass, reviewer, checks, verdict, notes |
| Search evaluation | queries (known-item and topical, with a stated need and a tune/held split), graded judgments (qid, slug, grade 0-3, judge), ranker runs |
| Git history | every commit touching each page (author, date, message, trailers) |

## Proposed schemas and tables

```sql
-- content: what the site says
content.page        (page_id PK, slug UNIQUE, section, type, title, summary, topic_page_id FK NULL,
                     course, sort_order, note_date, authors_text, source_url, word_count,
                     content_sha256, loaded_at)
content.section     (section_id PK, page_id FK, ordinal, heading, level, word_count)
content.passage     (passage_id PK, section_id FK, ordinal, text nvarchar(max), word_count)
content.tag         (tag_id PK, name UNIQUE)
content.page_tag    (page_id FK, tag_id FK, PK(page_id, tag_id))
content.link        (link_id PK, from_page_id FK, from_section_id FK, to_slug, to_page_id FK NULL,
                     anchor_text)            -- to_page_id NULL = planned page not yet written

-- bib: what the site cites
bib.work            (work_id PK, work_key UNIQUE /* the public id */, type, year, title, container,
                     volume, issue, pages, doi, arxiv_id, verification_status)
bib.work_author     (work_id FK, ordinal, name, PK(work_id, ordinal))
bib.work_url        (work_id FK, url, PK(work_id, url))
bib.work_alias      (old_key PK, work_id FK)
bib.citation        (citation_id PK, page_id FK, work_id FK NULL, ordinal, entry_text,
                     read_status, is_note bit)
bib.citation_locator(citation_id FK, locator, PK(citation_id, locator))
bib.page_work       -- view: our note about a work (page.source_url or arXiv id matches the work)

-- review: who checked what
review.ledger       (ledger_id PK, review_date, page_id FK NULL, page_slug, pass, reviewer,
                     checks, verdict, notes)

-- search: evaluation
search.query        (query_id PK /* 'T01', 'K042' */, set_name, text, need, split, target_page_id FK NULL)
search.judgment     (query_id FK, page_id FK, judge, grade tinyint CHECK 0-3, reason, judged_at,
                     PK(query_id, page_id, judge))
search.run          (run_id PK, ranker, code_sha, created_at)
search.run_result   (run_id FK, query_id FK, rank, page_id FK, score, PK(run_id, query_id, rank))

-- logs (later): what readers and agents ask
logs.search_event   (event_id bigint PK, at datetime2, channel /* web, api, instant */, query_text,
                     result_count, top_page_id FK NULL, latency_ms)   -- no IP, no user agent string

-- meta
meta.schema_migrations (exists)
meta.load           (load_id PK, git_sha, started_at, finished_at, pages, works, status)
```

**First views:**
- `content.missing_page`: link targets with no page, ranked by how many pages link to them.
- `content.orphan_page`: pages nothing links to.
- `bib.reading_queue`: works cited by two or more pages with no note of ours.
- `search.ndcg10`: nDCG@10 per query and run, computed with window functions.
- `review.unreviewed_page`: pages with no ledger row, or none since the page last changed.

## Load strategy (proposed)

`tools/db/load.py` runs locally now, and later at deploy:
- **Parsing.** It parses the content with the site's own code (`app/wiki.py`, `app/bibliography.py`), so the
  warehouse and the site never disagree.
- **Writing.** It writes into staging tables, then swaps them in within one transaction. It's a full
  reload, not an incremental upsert, at least while the data is this small. Each load is recorded in
  `meta.load` with the git commit it came from.

## Questions for the reviewer

1. **Surrogate or natural keys?** Integer ids with `slug` / `work_key` as unique columns, or the slugs
   themselves as keys? Slugs are stable, with aliases on rename; integers are compact and idiomatic.
2. **History.**
   - Should `content.page` be a system-versioned temporal table, so each load keeps the previous state
     and "what did this page say on date X" is a `FOR SYSTEM_TIME AS OF` query?
   - Or load git history into `content.page_version` from commits?
   - The site's planned History tab needs author, reviewer and date per change. Which design serves it?
3. **Full reload or MERGE?** A full reload is simple but churns identity values and breaks temporal
   history. MERGE keeps ids stable but is harder to get right. Which, and when to switch?
4. **Passages.** Heading-bounded sections split to roughly 150-400 words, stored as `nvarchar(max)`.
   Should passage text live in SQL at all, and should full-text search be enabled? Later, where should
   embeddings go: a `varbinary` column, a separate table, or out of SQL entirely?
5. **Authors.** `authors_text` on notes is free text ("Lance Martin (Anthropic)"). Normalize to a person
   table now, or wait until the bibliography's author parsing is reliable?
6. **Tags.** They are soft labels with no hierarchy, by design. Is a plain `tag` / `page_tag` right, or
   is there a reason to model more?
7. **Basic tier limits.** At 5 DTUs, what will hurt first: the reload, the window-function views, or
   full-text indexing? What should be indexed from day one?
8. **What is missing** that a research publishing platform will need within a year? Candidates: papers and
   versions, datasets, agent runs and the intervention log for the Unreal project, claims extracted
   from notes with their evidence, study-design fields per note.
