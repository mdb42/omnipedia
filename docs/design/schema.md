# The full schema: the warehouse as built and the store as designed (2026-12-14, store at draft 9)

One page with every table, for the decision on table names (`docs/plan.md`, open decisions). The warehouse
columns are read from `tools/db/migrations/0001` to `0008`; the store's are draft 9, section 5 of
`content-store.md` (a sketch, not final DDL). Constraints, types and the `stage.*` copies the loader writes
before reconciling are left out; the migration files have them.

## Where the two meet

The store was written as an extension of the warehouse, but three of its tables have the same names as
warehouse tables with a different meaning (review of draft 8, findings 1.3 and 2.2):

| Name | Warehouse (built, derived from git) | Store (designed, authoritative after cutover) |
|---|---|---|
| `content.page` | one row per page ever seen; frontmatter fields as columns; reconciled by the loader at each deploy | one row per page; current revision, status, and tree columns derived in the publication transaction |
| `content.page_revision` | one row per **git commit** touching a page; hashes and commit metadata, no text; `UNIQUE (page_id, git_commit_sha)` | one row per **distinct text** of a page; the compressed source; `UNIQUE (page_id, source_sha256)` |
| `content.page_alias` vs `content.route` | old routes (`/research/...`, renamed slugs) | canonical slugs and aliases in one namespace |
| `review.ledger` vs `review.record` | the TSV's rows, re-parsed at each load | review records, bridged from the TSV in phase A, written through the API later |

From step 5 of the migration, the bridge would write the store's rows while the deploy-time loader still
reconciles the warehouse's rows. If they share a table, two writers with different rules edit it.

## The decision: option B (owner, 2026-12-15)

Three options were considered: (A) rename the warehouse's per-commit table to `content.git_revision` and share
`content.page`; (B) a separate `store` schema; (C) new names inside `content`. Draft 9 chose A; the Codex review of
draft 9 showed from the DDL that `content.page` cannot take an identity-only insert (it requires `section`,
`slug`, `type`, `title`, `word_count`, `content_sha256` and two load ids, migration 0002), so sharing it would
give the store a dependency on the warehouse's loads. **The owner chose B:** the store's tables, when they come,
live in a `store` schema keyed by `page_uid`, and the warehouse maps its rows to them by uid. Nothing in the
warehouse is renamed, and no migration is needed now.

They come only with the SQL phase, which is deferred (`content-store.md`, section 4): through the blob provider
(step 4) git stays the authority and there are no new tables.

## Warehouse, as built (migrations 0001 to 0008)

Schemas: `meta`, `content`, `stage`, `bib`, `review`, `search`. Every table below is *derived* (rebuilt
from git and the repository's files at each deploy) except where marked.

**meta**
- `meta.schema_migrations` (id, name, sha256, applied_at): written by `tools/db/migrate.py`.
- `meta.table_class` (schema_name, table_name, authority `derived|imported|authoritative`, note): the
  loader refuses any table missing here or marked *authoritative*.
- `meta.[load]` (load_id, git_sha, parser_version, started_at, finished_at, status, pages_seen,
  pages_changed, pages_retired, error): one row per load attempt.

**content**
- `content.page` (page_id, page_uid, section `wiki|library`, slug, type `article|topic`, title, summary,
  topic_page_id, course, sort_order, note_date, authors_text, source_url, word_count,
  publication_status `active|retired`, current_revision_id, content_sha256, first_load_id, last_load_id)
- `content.page_alias` (alias_id, page_id, old_route, created_at)
- `content.page_revision` (revision_id, page_id, git_commit_sha, git_blob_sha, source_path, authored_at,
  committed_at, author_name, commit_message, written_by, reviewed_by, content_sha256)
- `content.section` (section_id, page_id, ordinal, heading, level, word_count)
- `content.tag` (tag_id, name), `content.page_tag` (page_id, tag_id)
- `content.link` (link_id, from_page_id, from_section_id, ordinal, raw_target, to_page_id, anchor_text)
- `content.passage` (passage_id, page_id, section_id, ordinal, text, word_count, text_sha256,
  chunker_version, source_start_offset, source_end_offset)

**bib**
- `bib.work` (work_id, work_key, title, year, container, container_type, volume, issue, page_range,
  edition, doi, arxiv, et_al, verification, publication_status, first_load_id, last_load_id)
- `bib.work_author` (work_id, ordinal, author), `bib.work_url` (work_url_id, work_id, ordinal, url,
  url_sha256, norm_url_sha256), `bib.work_alias` (work_alias_id, old_key, work_id)
- `bib.citation` (citation_id, page_id, ordinal, work_id, entry_text, read_status, is_note, parse_error,
  subsection, body_line), `bib.citation_locator` (citation_locator_id, citation_id, ordinal, locator)
- `bib.note_source` (page_id, norm_url_sha256, arxiv, doi)
- view `bib.reading_queue`

**review**
- `review.ledger` (ledger_id, source_line, row_text, review_date, page_slug, pass_name, reviewer, checks,
  verdict, notes, recorded_content_sha256, page_id, reviewed_revision_id, reviewed_content_sha256,
  revision_match)
- view `review.page_review_status` (compares whole-file hashes)

**search** (evaluation data, imported from `tools/search/eval/`)
- `search.query` (query_id, set_name, split, section, stratum, source, target_slug, target_page_id,
  current_version_id, status, first_load_id, last_load_id)
- `search.query_version` (query_version_id, query_id, version, query_text, need, definition_sha256,
  first_load_id)
- `search.judgment_set` (judgment_set_id, name, judge, protocol, created, notes_path)
- `search.judgment` (judgment_id, judgment_set_id, query_id, query_version_id, page_slug, page_id,
  judged_revision_id, revision_match, grade, reason)
- `search.run` (run_id, load_id, ranker, code_sha, code_dirty, config_sha256, config_json, status,
  created_at, finished_at, error): written by `tools/db/record_run.py`, not the loader
- `search.run_query` (run_id, query_id, query_version_id, result_count), `search.run_result` (run_id,
  query_id, rank, page_id, score)
- view `search.ndcg10`

## Store, as sketched (draft 10, section 5; the SQL phase, not designed in full)

- `store.state` (incarnation_id, state_token, state_version): the incarnation is set by the recovery procedure,
  never derived; the token detects change across restores; the version orders bundles.
- `store.principal`, `store.api_key`: the bridge and the owner only, at first.
- `store.page` (page_uid, current_revision_id, publication_status, parent_uid, sort_order)
- `store.route` (path, page_uid, kind `canonical|alias`): full paths, as the warehouse keeps old routes.
- `store.revision` (revision_id, page_uid, source_gz, source_sha256, body_sha256, frontmatter_version;
  unique per page and text, so a text that returns reuses its revision)
- `store.revision_author` (revision_id, name_as_given, model_as_given, attested): who wrote the text.
- `store.publication` (seq, page_uid, revision_id, kind, origin, submitted_by, base_revision_id, decision,
  decided_by, credits, at): one occurrence per publication; acceptance and credit belong here.
- `store.git_commit_seen` (commit_sha, page_uid, revision_id): the bridge's per-commit import.
- `store.redaction` (source_sha256, reason, decided_by, at, replicated_at)
- `store.review` (review_id, page_uid, source_sha256, body_sha256, pass, kind, reviewer, match
  `recorded|inferred|unknown`, ...): keeps the ledger's provenance distinctions.
- `store.work_identity`, `store.work_alias`: permanent bibliography ids, apart from the derived `bib.*`.
