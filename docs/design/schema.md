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

## The naming proposal

Three ways out, any of which works; the choice is the owner's.

| Option | What changes | For | Against |
|---|---|---|---|
| **A. Rename the warehouse's per-commit table** to `content.git_revision`, before step 5 (draft 9) | one migration renames it (and `content.page.current_revision_id` to `current_git_revision_id`); `load.py`, `warehouse_load.py`, `review.page_review_status` and the tests follow; the store adds `content.page_state` | the store gets the natural name `content.page_revision`; the per-commit table says what it is; `content.page` is shared only for identity, which never changes; at cutover `meta.table_class` marks the store's tables *authoritative*, which the loader already refuses to touch | `content.page`'s descriptive columns change source at cutover (git, then the store's current revisions) |
| **B. A separate `store` schema** (`store.page`, `store.page_revision`, `store.route`, ...) | nothing in the warehouse changes | no table ever has two writers; the warehouse can be dropped and rebuilt freely | two `page` tables for good, and every query must know which one it means |
| **C. Store tables under new names in `content`** (`content.text_revision`, ...) | nothing in the warehouse changes | as B, without a new schema | names chosen to avoid a collision rather than to describe the data |

**Recommendation: A**, refined in draft 9: `content.page` keeps identity and the warehouse's description, and the
store's decisions about a page (current revision, status, tree columns) go in a new `content.page_state`, so no
row has two writers during shadow mode either. The owner leans to A (2026-12-15) and is still reading.

**Why A.** The warehouse's table is the one whose name misleads (it holds commits, not texts),
and the store is meant to become the place every page lives. The rename is cheap now and expensive after the
store has readers. Until the owner decides, draft 9 writes the store's tables with the names in section 5 and
marks this decision open.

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

## Store, as designed (draft 9, section 5)

New schemas: `identity`, and `api` in phase B. Everything here is *authoritative* after cutover (phase A), except the
columns marked derived.

**meta**
- `meta.store` (state_version): one row. `store_epoch` is computed from the server name, the database name and
  its `create_date`, so a restore changes it; the pair is the state instances compare.

**identity**
- `identity.principal` (principal_id, kind `owner|person|agent|system|bridge`, display_name, operator,
  status, created_at)
- `identity.api_key` (key_id, principal_id, key_hash, scopes, created_at, last_used_at, revoked_at)

**content**
- `content.route` (slug, page_id, kind `canonical|alias`, created_at)
- `content.page`: the warehouse's table above (identity and derived description); the store adds nothing to it
- `content.page_state` (page_id, current_revision_id, publication_status, parent_page_id and sort_order,
  derived from the current revision's frontmatter)
- `content.page_revision` (revision_id, page_id, base_revision_id, source_gz, source_sha256,
  body_sha256, parsed_frontmatter, title, summary, changeset_id, submitted_by_key, edit_summary,
  submitted_at, origin `git-import|git-bridge|api`, git_commit_sha)
- `content.revision_credit` (revision_id, role `author|reviser`, principal_id, name_as_given,
  model_as_given, attested `authenticated|self-reported|trailer`)
- `content.event_credit` (seq, the same credit columns): credit for a publication that reuses a revision
- `content.changeset` (changeset_id, submitted_by_key, expected_checkpoint, created_at, note)
- `content.publication_event` (seq, store_epoch, changeset_id, page_id, kind
  `publish|retire|restore|rename`, revision_id, new_slug, old_slug, approved_by, at)
- `content.redaction` (source_sha256, reason, decided_by, at)
- `content.bridge_checkpoint` (last_commit_sha, at): one row

**review**
- `review.record` (review_id, page_id, source_sha256, body_sha256, pass, kind, reviewer_name,
  reviewer_model, checks, verdict, notes, reviewed_at, origin `ledger|api`)
- Later (`review-process.md`, section 2.2): claims, review events, a source log and findings.

**Phase B only**
- `content.moderation_decision` (decision_id, revision_id, decision, decided_by, reason, at)
- `api.idempotency` (key_id, idempotency_key, request_sha256, response_json, created_at)

## Notes from draft 9

- **Reverts** (review 2.1): a text that returns (A, B, A) reuses its existing revision; the publication
  event carries the credit for the revert, in `content.event_credit`.
- **Tree columns** come from frontmatter (`parent:`); the tree migration is done in git before step 5
  (step 4a), so imported revisions already carry it.
