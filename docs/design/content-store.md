# Content store: detailed design, draft 9 (Dec 2026)

**Status.** Reviewed by Codex on 2026-12-15 (section 18, "Codex (draft 9)"): its findings are triaged there and
will be worked into draft 10 after the owner's decisions. Six earlier reviews: Gemini three times (drafts 3, 4 and 7), ChatGPT (draft 5),
Claude Fable 5.2 (draft 6) and Claude Opus 5.5 (draft 8). The reviews are kept verbatim in `docs/reviews/` (`*-content-store-review-*.md`),
and section 18 records what each changed. Draft 6 made serving **reconcile** against the store's current state;
draft 7 carries the same principle to the edges (the publish bridge and the export), removes dependency
tracking in favour of **memoized keys**, moves building into **one builder program**, covers **code deploys**,
makes **frontmatter the only home** of a page's metadata, makes redaction **suppress first**, and reorders the
migration so publishing without a build arrives **before** any SQL work. Draft 8 makes small corrections from
Gemini's third round (ordering bundles, a page's own slug in its key, the bridge's concurrency, the builder's
memory, caching). Draft 9 answers a sixth review, Claude Opus 5.5's of draft 8
(`docs/reviews/2026-12-14-content-store-review-claude.md`): reverts reuse a revision; the store gets its own
revision table, so nothing has two writers during shadow mode; the bridge waits for the code it needs and stops on
a rewritten history; redaction reaches three more places and startup fails closed; production versions hash the
files a module reads; the builder makes itself the out-of-memory victim; phase A acceptance is a rule; one ordered
state value replaces the random token; phase A drops what only phase B needs; and the one-library tree moves into
git before the import (owner, 2026-12-14). Nothing here is built. It supersedes
Part 1 of the former `content-store-and-review-design.md`; its Part 2, the review process, is now `docs/design/review-process.md`.

**For reviewers.** This document stands alone: section 1 describes the site as it is. Section 16 lists the open
questions; section 18 shows what earlier reviews changed, so you can check those changes. Please say where the
design is wrong, where it is more complex than it needs to be, and what it misses. Claims about Azure or GitHub
behaviour should come with a source or a way to measure them; we verify them before relying on them.

## Contents

0. Principles
1. The site today
2. Goals and non-goals
3. Constraints
4. Authority, the manifest provider, and the phases
5. Data model
6. The revision API
7. Serving: reconciliation with memoized keys
8. Search: per-page token records and a full rebuild of flat arrays
9. The builder, bundles, code deploys and startup
10. Redaction and visibility
11. Git: the reconciling bridge and the export
12. Other data: warehouse, bibliography identities, media, database recovery, network
13. Security and attribution
14. Migration
15. Failure modes and costs
16. Questions for reviewers
17. Tests
18. Review log
Appendix A. Current memory measurements

---

## 0. Principles

1. **One authority.** One source decides the accepted state of the library: git until the cutover, SQL after
   it. Everything else (snapshots, indexes, rendered content, the other of git and SQL) reflects that state.
2. **Immutable evidence.** Every submitted revision has an exact, verifiable source representation.
   Publication, review and moderation decisions are separate records, each attributed.
3. **Reconciliation over replay, everywhere.** Serving instances, the publish bridge and the export each
   compare current states and act on the difference; none of them replays a history of events.
4. **Keys over inputs.** Every derived artifact is named by a hash of the inputs that determine it, computed
   without doing the work. Rebuilding is "build whatever key is missing", with no dependency tracking.
5. **Derived state is disposable.** Losing a search index, a rendered body or a bundle never loses
   authoritative information.
6. **Visibility is a security boundary.** Redaction takes effect before anything is rebuilt, survives restarts
   and restores, and is not an ordinary edit.
7. **Correctness before optimization.** A simple full build is the oracle; every optimized path must agree with
   it, and the current search implementation remains an independent oracle for rankings.
8. **Operational simplicity is a feature.** One owner maintains this: bounded resources, understandable
   failures, recoverable state.

## 1. The site today

**What it is.** omnipedia.tech is a personal research library: about 890 pages (counts in `docs/facts.md`; course articles in
information retrieval, evolutionary computing, statistics and abstract algebra; reading notes on AI research
papers; collections on data science, statistics, IR and language models). Pages are written by AI models and
reviewed by other models, under rules the owner sets; the owner claims authorship only of their own writing.
Its main intended readers are AI agents: it offers a JSON API (`/api/search`, `/api/page/<slug>`,
`/api/browse/<slug>`) and an MCP server (`/mcp`) besides the HTML pages. Text is CC BY 4.0.

**Stack.** A Flask application on Azure App Service (Linux, plan B1: 1 vCPU, 1.75 GB RAM), run by gunicorn with
one worker. Azure SQL Database (Basic tier: 5 DTUs, 2 GB). Azure Blob Storage for figures, demos and backups.
GitHub for the repository; GitHub Actions builds, tests and deploys every push to `main`.

**Pages.** Markdown files with YAML-like frontmatter (`title`, `summary`, `tags`, and for structure `type`,
`topic`, `course`, `order`, plus `date`, `authors`, `source` on reading notes). The slug is the file name. The
body allows `$...$` and `$$...$$` math (rendered by KaTeX in the browser), `[[slug]]` and `[[slug|text]]`
internal links (a link to an unwritten page renders as plain text), and shortcodes for figures, videos and
demos. Each page has a permanent id (a GUID) in a lock file; renames keep aliases for old URLs.

**Rendering.** At startup the app parses every page, renders it to HTML and holds it in memory. A page's
output depends on other pages: each `[[link]]` takes the target's current title as link text and resolves only
if the target exists; each page lists its backlinks ("links in", also in the API); topic (landing) pages carry
a curated list of `[[links]]` to their articles; after rendering, the bibliography inserts into each body a link
after every References entry to its work's page. A render cache built at deploy, keyed by a hash of each page's
inputs (including linked pages' titles), saves the rendering time.

**Search.** A custom engine built at startup:
- a fielded positional inverted index (fields: title, summary with tags, headings, body, and the names of Greek
  letters in the math), Porter stemming, a stop list whose positions are kept for phrase queries;
- BM25F ranking (field weights title 12, headings 4, summary 1, body 1, math 0.1; b = 0.5; k1 = 1.2) with a
  title bonus; ties broken by title; a query language (phrases, field filters, boolean operators, prefixes);
  spelling correction from a bigram index over the vocabulary; snippets from per-sentence term lists;
- hybrid ranking for full results: reciprocal rank fusion of BM25F and a dense ranking (MiniLM sentence
  encoder run with onnxruntime over heading-bounded passages of 150 to 400 words; 16,669 passages, 384
  dimensions, float32);
- instant results in the browser from a downloaded export of the index (3.2 MB gzipped), which must rank
  exactly like the server's BM25F (a parity test checks 5,604 ranked lists);
- an evaluation set (200 known-item and 60 topical queries with graded judgments) and CI tests that every
  page is the top result for its own title.

**Bibliography.** Every References entry on every page is parsed at startup, grouped into works (about 3,000),
and served as pages, BibLaTeX and JSON. Work ids are locked in a file in git so they stay stable.

**Review records.** A ledger (TSV in git, about 3,500 rows, about four per page) records each review: date,
pass, reviewer, checks, verdict, and the SHA-256 of the text reviewed, computed over the file's bytes as git
stores them (CRLF read as LF). The app derives each page's review status and shows it in the API, MCP and page
footer.

**History.** Git holds every revision. Since 2026-11-15, commits carry trailers naming who did the work.

**Warehouse.** Azure SQL holds a *derived* copy of the content (pages, revisions from git, sections, passages,
links, tags, bibliography, ledger, search evaluation), reloaded after each deploy. The site never depends on
the database to serve. The database's firewall admits App Service through the "Allow Azure services" exception.

**Publishing today.** Any change goes through a pull request (full build and tests, 11 to 16 minutes), then a
push to `main` that builds, tests, re-encodes every passage, and deploys (about 25 to 40 minutes in all).
Documentation-only pushes skip the deploy. Actions minutes are billed past the free allowance.

**Memory.** About 765 MB per process after startup (Appendix A); about 0.45 MB more per added page.

## 2. Goals and non-goals

Goals, in priority order:
1. **A content change never rebuilds or redeploys the application.** Publishing costs no CI build.
2. **One way in for every contributor.** Our own agents today; people with accounts and registered AI agents
   later; reviews as well as content.
3. **Every revision kept, attributed and reviewable.** History, review status and sources are shown per page;
   reviews are tied to the exact text reviewed.
4. **The current library keeps serving when the database or blob storage is down.** Qualified:
   - current pages, search and the read API serve from the last activated generation;
   - History (old revisions) may be unavailable during a database outage;
   - figures and media served from blob storage may be unavailable while it is down;
   - redaction is enforced by a suppression set that every startup path applies (section 10); the remaining
     window is stated there.
5. **Memory grows slowly with the library**, so the B1 plan holds thousands more pages.
6. **Search quality is unchanged by the move**, with intentional changes named and measured.
7. **Git remains a readable record** of the content, under the export policy of section 11.
8. **New content can resume early**: as soon as publishing needs no build (migration step 4), not at the SQL
   cutover. The owner keeps the content hold until then (2026-12-14), so new pages are the first test of the
   new publishing path.

Non-goals: identity, moderation and open contribution themselves (each gets its own design); the review
process redesign; real-time collaborative editing; a WYSIWYG editor; multi-region hosting; anything designed for
millions of documents (no search cluster, message broker, distributed cache or event-sourcing framework).

## 3. Constraints

- **Hosting:** B1, 1 vCPU, 1.75 GB RAM, one gunicorn worker today. `/home` is a network share (Azure Files over
  SMB); `/tmp` is local to the container, wiped on restarts, deploys and host moves, and shared by all workers.
  Its free space and filesystem type are measured before step 2 (`df -h /tmp`, `findmnt -T /tmp`): if it is
  tmpfs, files there are RAM and memory mapping saves nothing. App Service fails a container start that takes
  longer than 230 seconds by default (configurable up to 1,800; reviewer 3), so startup must never include a
  full rebuild.
- **Database:** Azure SQL Basic, 5 DTUs, 2 GB, T-SQL, migrations applied by hand. Point-in-time restore keeps
  one week and produces a second database on the same server (reviewers 2 and 3; to confirm). Both row
  versioning options (READ COMMITTED SNAPSHOT and SNAPSHOT isolation) are on by default in Azure SQL Database
  and off in a stock SQL Server; the local test database must turn both on.
- **Storage size:** about 34 KB per page; 5,000 pages with eight revisions each would be about 1.4 GB of source
  (reviewer 3), not "well inside 2 GB". Revision sources are stored compressed (section 5).
- **Budget:** Azure about $30 a month; GitHub Actions on a small monthly budget; an RTX 5060 Ti workstation that
  is not always on.
- **People:** one owner, not a full-time operator; model agents do most writing and review.
- **Readers:** mostly agents through the API and MCP. Consistency and correctness matter more than latency.

## 4. Authority, the manifest provider, and the phases

**The decision stands: SQL becomes the source of truth** (confirmed by all four reviews), but not first. The
seam that makes the migration gradual is the **manifest provider**: the component that tells serving instances
the current state of the library (section 7.1). It has three implementations, used in turn:

| Provider | Authority | Publishing path | Arrives at |
|---|---|---|---|
| File | git | the deploy ships the working tree | step 3 (today's behaviour, reconciled) |
| Blob | git | a no-build Actions job uploads the manifest and changed sources to a private container; instances reconcile from it | step 4 |
| SQL | SQL | the API and the reconciling bridge write the store; instances reconcile from it | step 7 (cutover) |

**Authority of each kind of data after cutover:**

| Data | Authority |
|---|---|
| Revision source, page identity, current revision | SQL |
| Slugs and aliases | SQL (renames are structural operations; the slug is not in frontmatter) |
| Hierarchy and ordering | frontmatter of the current revision (columns in SQL are derived from it) |
| Contributors, keys, attribution | SQL |
| Publication, moderation, visibility decisions | SQL |
| Review records | SQL (bridged from the ledger file in phase A) |
| Bibliography work identities and merges | SQL (from the lock file at import) |
| Search evaluation queries and judgments | authoritative research records (files in git, imported) |
| Original figures, demos and uploads | authoritative binary assets in blob storage, with their own backups |
| Parsed citations, sections, passages, links, tags | derived |
| Rendered bodies, token records, arrays, vectors, bundles | derived |
| Apply failures, alerts, monitoring | operational |

**Phases after cutover.**
- **Phase A, closed authoring.** Our agents write in git worktrees and pull requests. The **reconciling bridge**
  (section 11) is the only content writer: after each push to `main` it diffs the tree at HEAD against the
  store's manifest and submits the difference. Owner API calls that bypass git are limited to redaction. Git
  therefore holds everything SQL holds, and rolling back to git authority means switching the provider back.
- **Phase B, open contribution.** People and agents submit through the API; SQL decides what is accepted; git
  receives an export. A merge to `main` is then a submission like any other, which SQL can refuse.

## 5. Data model

Sketch, not final DDL. Every table is listed beside the warehouse's in `docs/design/schema.md`.

**Beside the warehouse, not on top of it** (review 1.3 and 2.2). The warehouse's `content.page_revision` holds one
row per git commit, reconciled by the deploy-time loader; the store's holds one row per distinct text and becomes
authoritative. Sharing the name would give the table two writers from step 5. So, provisionally (option A in
`schema.md`; the owner leans to it and is still reading, 2026-12-15):
- migration 0009, before step 5, renames the warehouse's table to `content.git_revision` (and
  `content.page.current_revision_id` to `current_git_revision_id`); the loader, `review.page_review_status` and
  the tests follow;
- `content.page` keeps only identity and the loader's derived description of each page. Rows are inserted by
  `page_uid` from the lock file, by either the loader or the bridge (an idempotent insert guarded by
  `UNIQUE (page_uid)`; identity never changes, so two inserters cannot disagree);
- everything the store decides about a page lives in the store's own **`content.page_state`**: the current
  revision, publication status and the derived tree columns. The loader never writes it;
- at cutover `meta.table_class` marks the store's tables *authoritative* (the loader already refuses those), and
  the loader's nightly refresh derives `content.page`'s descriptive columns from the store's current revisions
  instead of from git.

```sql
meta.store (state_version bigint)          -- +1 in every transaction that changes anything the manifest
                                            -- reads (content, routes, reviews, bibliography identities,
                                            -- visibility), under the lock
-- store_epoch is not stored: it is computed, as a hash of @@SERVERNAME, DB_NAME() and
-- sys.databases.create_date for DB_NAME(). A point-in-time restore creates a new database with a new
-- create_date, so the epoch changes by itself, with no runbook step (review, answer 8; verified at the
-- quarterly test restore). The pair (store_epoch, state_version) is the STATE: compared for equality to
-- detect change, and ordered by version within one epoch; a restore cannot make a change look old.

identity.principal (principal_id PK, kind CHECK (owner|person|agent|system|bridge), display_name,
                    operator NULL, status CHECK (active|suspended|retired), created_at)
identity.api_key   (key_id PK, principal_id FK, key_hash binary(32) UNIQUE, scopes, created_at,
                    last_used_at, revoked_at NULL)

content.route      (slug PK, page_id FK, kind CHECK (canonical|alias), created_at)  -- one namespace

content.page       (page_id PK, page_uid UNIQUE, ...)   -- the warehouse's table: identity plus derived
                                                         -- description; the store adds no columns to it
content.page_state (page_id PK FK -> content.page, current_revision_id, publication_status
                    CHECK (active|retired),
                    parent_page_id NULL, sort_order NULL,     -- DERIVED from the current revision's
                                                              -- frontmatter in the publication transaction
                    FK (page_id, current_revision_id) -> content.page_revision (page_id, revision_id))

content.page_revision (
  revision_id PK, page_id FK, UNIQUE (page_id, revision_id), UNIQUE (page_id, source_sha256),
  base_revision_id NULL, FK (page_id, base_revision_id) -> (page_id, revision_id),
  source_gz      varbinary(max),     -- the exact canonical file (UTF-8, LF, as git stores it), compressed
  source_sha256  binary(32),         -- over the canonical uncompressed bytes; equals the ledger's hash
  body_sha256    binary(32),         -- over the body alone, so a metadata-only revision keeps body reviews
  parsed_frontmatter nvarchar(max), title, summary,   -- derived
  changeset_id FK NULL, submitted_by_key FK, edit_summary, submitted_at,
  origin CHECK (git-import|git-bridge|api), git_commit_sha NULL)

content.revision_credit (revision_id FK, role CHECK (author|reviser), principal_id FK NULL,
                         name_as_given, model_as_given NULL,
                         attested CHECK (authenticated|self-reported|trailer))
content.event_credit (seq FK -> content.publication_event, the same columns)
                     -- credit for a publication that reuses an existing revision (a revert, below)

content.changeset  (changeset_id PK, submitted_by_key FK, expected_checkpoint NULL, created_at, note)
content.publication_event (seq bigint PK CLUSTERED, store_epoch, changeset_id NULL, page_id FK,
                           kind CHECK (publish|retire|restore|rename),
                           revision_id NULL, new_slug NULL, old_slug NULL, approved_by FK, at)
                           -- an audit trail and the History tab's source; nothing replays it

-- Redaction is keyed by the text itself, so a restore or a re-submission cannot bring it back
content.redaction (source_sha256 binary(32) PK, reason, decided_by FK, at)

-- Reviews (bridged from the ledger in phase A; written through the API later)
review.record (review_id PK, page_id FK, source_sha256, body_sha256, pass, kind, reviewer_name,
               reviewer_model NULL, checks, verdict, notes, reviewed_at, origin CHECK (ledger|api))

content.bridge_checkpoint (one row: last_commit_sha, at)   -- compared and swapped by each bridge changeset

-- Phase B only (review, answer 7): in phase A the bridge is the only writer and its compare-and-swap already
-- makes retries safe, so these wait.
content.moderation_decision (decision_id PK, revision_id FK, decision CHECK (accepted|rejected),
                             decided_by FK, reason, at)
api.idempotency (key_id FK, idempotency_key, request_sha256 binary(32), response_json, created_at,
                 PK (key_id, idempotency_key))
```

**Invariants**, by constraint or inside the publication transaction:
1. A revision's source is never updated; corrections are new revisions.
2. The current and base revisions belong to the same page (composite foreign keys).
3. The current revision is accepted and its `source_sha256` is not in `content.redaction`. **Accepted** means:
   its origin is `git-import` or `git-bridge` (accepted by policy: in phase A the bridge carries what was merged
   to `main`, review 2.7), or, from phase B, it has an `accepted` row in `content.moderation_decision`.
4. Slugs and aliases share one namespace.
5. A page is never its own ancestor (checked when a revision changes its parent).
6. Hierarchy has one home: the current revision's frontmatter. Moving or reordering a page is a new revision;
   the derived columns are set in the same transaction, so the stored source, the export and every fallback
   agree.
7. Publicly, a revision is addressed by `(page_uid, source_sha256)`; `revision_id` is internal and may differ
   after a restore.
8. Historical attribution is never rewritten; corrections to credit are new rows marked as corrections.
9. **A text that returns reuses its revision** (review 2.1). A page whose text goes A, B, A again keeps
   `UNIQUE (page_id, source_sha256)`: a submission whose `source_sha256` already exists for the page does not
   insert a revision; the publication transaction moves `current_revision_id` back to it and writes a
   `publish` event, and the change's credits go to `content.event_credit` on that event. History lists events,
   so the revert appears in order, with its own credit. Import, the bridge and rollback all take this path.

**The publication transaction.** Every change to public state (a changeset, a rename, a retirement, a
restoration, a redaction, a review) is one transaction that:
1. takes `sp_getapplock @Resource = 'publication', @LockMode = 'Exclusive', @LockOwner = 'Transaction',
   @LockTimeout = 10000`, treats a return value `>= 0` as success (0 granted at once, 1 granted after waiting;
   every failure is negative) and rolls back otherwise;
2. validates the invariants (and, for a bridge changeset, that `expected_checkpoint` equals the stored
   checkpoint, which it then swaps);
3. writes the changes, any events (`seq` monotonic, assigned inside the lock) and `state_version + 1`;
4. commits. Nothing slow (rendering, encoding, blob calls) happens under the lock.

**Review records.** `review.record` holds page-level reviews in phase A, bridged from the ledger. When the review
process (`docs/design/review-process.md`) adds claim-level records, they take the same path (the bridge in phase
A, the reviews endpoint later), and the manifest's per-page review hash covers them, so a new claim event moves
the state like any other review (review 1.5).

**Size.** Compressed sources (Markdown compresses roughly 3 to 4 times) bring the 1.4 GB estimate for 5,000 pages
with eight revisions to well under 0.5 GB; measured at import (step 5).

## 6. The revision API

Bearer tokens per key (hashed at rest, scoped, revocable). At first only the bridge and the owner hold keys.

| Method and path | Purpose |
|---|---|
| `POST /api/changesets` | One or more revisions (full source documents, base revisions, edit summary, credits), validated together and published atomically. A single revision is a changeset of one. |
| `POST /api/changesets/<id>/publish`, `.../reject` | Moderation. **Phase B only**; in phase A the bridge's changesets are accepted by policy (section 5, invariant 3). |
| `POST /api/pages/<uid>/rename`, `/retire`, `/restore` | Structural operations, each a publication transaction. (Moves are revisions: section 5, invariant 6.) |
| `POST /api/reviews` | Review records for a page, tied to a `source_sha256` (and its `body_sha256`). |
| `POST /api/redactions` | Redact a text by `source_sha256` (owner only), section 10. |
| `GET /api/pages/<slug>/history`, `GET /api/pages/<uid>/revisions/<source_sha256>` | History reads, through the visibility policy. |
| `GET /api/state` | The state (`store_epoch`, `state_version`) and the manifest hash, for instances and monitoring. |

**Validation at the door** (before any transaction; the same code as CI's page checks, plus): size caps before
parsing; frontmatter schema; UTF-8 and LF canonicalization; control characters and split inline math; link and
shortcode syntax; path traversal and asset references; refusal of any source whose `source_sha256` is redacted;
a trial render with an HTML sanitizer (allowlist), URL scheme allowlist and escaped link labels. These apply from
the first version, to our own agents' output too.

**Idempotency** (phase B; in phase A the bridge's compare-and-swap makes its retries safe). `Idempotency-Key` is optional; with it, the server stores the key, a SHA-256 of the canonical
request and the response. Same key and fingerprint: the stored response (checked before the stale-base test);
same key, different fingerprint: `409`.

**Committed versus live.** Responses to writes give the new state and whether this instance has
activated a generation including it. Every response carries `X-Content-Generation` (the manifest hash of the
generation that served it), also reported by `/api/version`.

## 7. Serving: reconciliation with memoized keys

### 7.1 The manifest

The **manifest** is the library's current public state:

```
store_epoch, state_version
pages:   page_uid, source_sha256, slug, publication_status
routes:  slug -> page_uid (canonical and alias)
reviews: per page, the review records' hash
bibliography: hash of the work identity and alias tables
suppressed: the redacted source hashes
```

Hierarchy is not listed: it is in each page's frontmatter. The SQL provider reads the manifest in one snapshot
(one statement, or a `SNAPSHOT` isolation transaction). Instances poll the state every 30 seconds (one
tiny query) and fetch the manifest only when it differs from the state they last reconciled.

### 7.2 Reconciling

1. If the state (or, for the blob provider, the manifest's ETag) is unchanged, stop.
2. Fetch the manifest. If it lists new suppressed hashes, **apply suppression at once** (section 10), before
   anything else.
3. Fetch the sources the instance does not have (by `source_sha256`).
4. Run the builder (section 9) on the manifest, the sources and the cache; it returns a new generation
   directory, or a failure.
5. Activate: open the generation and replace the current `Site` reference in one assignment.

On a failure, re-check the state first: if it moved during the build, start over rather than logging a
failure for a state that no longer exists. Otherwise keep serving the current generation, record
`(instance, manifest hash, page, error)` in `ops.apply_failure` (no page text in the error, which may be
redacted later), raise an alert by email (an Azure Monitor alert on the failure's log line; opening GitHub
issues from the instance would need a repository token stored on App Service, review answer 7), and retry with
backoff. Recovery is
always an authoritative change (a corrected revision, a restoration, a retirement or a redaction); nothing is
skipped locally and nothing is quarantined.

### 7.3 Keys instead of dependency tracking

The builder does not compute an affected set. On every run it recomputes, for **every** page, the key of each
artifact from the manifest plus a small per-revision **extraction** (cached by `source_sha256`: outgoing link
slugs, References entries, shortcodes used, frontmatter), and builds only the keys it does not already have. At
5,000 pages this is a few hundred thousand hash operations: cheap, and nothing can be missed. A dangling link
that later resolves changes the key of the page that holds it, with no reverse index.

| Artifact | Key (inputs only; computable without doing the work) |
|---|---|
| Rendered body | renderer version; `source_sha256`; the page's own canonical slug (figure shortcodes resolve to `app/static/wiki/<slug>/`, so a rename changes the body); for each outgoing link, the target's (exists, title, canonical URL); for each shortcode, its configuration and asset hashes |
| Token record | analyzer version; `source_sha256`; the same resolved link tuple (link text is indexed) |
| Passage vector | encoder version; hash of the passage text (passages are cut from the body with resolved link text, a cheap text operation) |
| Search arrays | index format version; hash of the generation's ordered token record keys |
| Generation | hash of the manifest and of every artifact key |

**Bibliography links leave the body.** Today the bibliography writes a work link into each References entry
after rendering, which would make every body depend on the work grouping of other pages (reviewer 3). Draft 7
renders each entry with a placeholder carrying the entry's hash and resolves it per request from the
generation's bibliography map, as backlinks are. No shortcode today depends on other pages; the builder refuses
any new one that declares such a dependency without a key input for it.

### 7.4 Projections assembled per request

Only the article body is a cached artifact. Assembled per request from the current generation's precomputed
structures: breadcrumbs and navigation (from frontmatter hierarchy), member lists with titles and summaries on
topic pages, backlinks with their source titles, bibliography links, review status, tag listings, browse and
sitemap listings, and the API and MCP envelopes. Today's topic pages list their articles as `[[links]]` written
in their Markdown; that text stays in the body and in the index, so rankings do not change.

### 7.5 Concurrency inside the process

1. Each request captures the current `Site` reference once.
2. Everything reachable from a published `Site` is immutable (read-only arrays and memory maps, frozen
   structures).
3. One reconcile at a time per process.
4. A generation's directory is deleted only when no longer referenced (at the earliest, at the next activation
   after the one that replaced it).

## 8. Search: per-page token records and a full rebuild of flat arrays

- **Token records**, one per key (section 7.3): the analyzed fields with a local dictionary (the page's distinct
  terms; field term ids, positions, stop-word positions and lengths as integer arrays), per-sentence term lists,
  surface forms and passage boundaries. `.npz` with `allow_pickle=False` and no object arrays.
- **Generation-local vocabulary.** Each rebuild merges the local dictionaries, assigns term ids in sorted
  order, and translates each record through an integer lookup array. No persistent vocabulary.
- **Flat arrays.** Term dictionary, CSR postings (document ids per term with offsets; delta-coded positions per
  posting with offsets), field lengths, document frequencies, spelling and prefix structures over the
  generation's terms, snippet structures; individual `.npy` files, memory-mapped read-only.
- **Dense.** The passage matrix is assembled by reusing rows of the previous generation's matrix by passage key
  and encoding only new keys; no file per vector. Float32 unless measurements require float16 or int8 (each
  evaluated on the judged queries first). At 100,000 passages float32 is about 154 MB.
- **Budget.** A full rebuild of 15 to 30 seconds is acceptable if query latency holds and the two-minute
  publication goal is met. The deferred segment design (section 18) returns only if measurements require it.
- **Suggestions.** `/api/suggest?q=` over the same arrays replaces the downloaded instant index.

**Measurements on the B1 instance** (step 2), with synthetic data of realistic lengths, vocabulary, passages and
links at 900 and 5,000 pages: anonymous versus file-backed memory from the cgroup's `memory.stat` (resident size
counts reclaimable mapped pages too); peak memory of the builder process; peak `/tmp` usage and its filesystem
type; `memory.current` and `memory.stat` of the container's cgroup while queries run and the builder runs with
the encoder loaded (both processes share one limit); `ulimit -u` and whether `nice -n 10` is permitted; cold and
warm build time; search p95 and p99 latency while the builder runs; dense encoding throughput
under load; memory and disk after 100 successive builds; **byte determinism** (build the same generation twice
and compare: gzip headers, `.npz` zip entries and tar metadata embed timestamps unless fixed).

**What "identical" means:**

| Comparison | Requirement |
|---|---|
| Generation built incrementally vs. built from an empty cache | identical bodies, arrays, statistics and rankings; vectors equal by key, within a tolerance (onnxruntime output need not be byte-identical across machines) |
| New search vs. today's Python-object implementation | identical lexical rankings on the evaluation, parity and title queries, except named intentional changes (the slug as final tie-break; any quantization), each measured |
| Suggestion endpoint vs. lexical search | identical lexical ranking where candidate sets agree |

## 9. The builder, bundles, code deploys and startup

### 9.1 One builder program

The builder is a **pure function** from (manifest, sources, cache directory) to a generation directory, run as a
separate low-priority process. At startup the builder lowers its own priority (`nice` 10) and writes `1000` to
`/proc/self/oom_score_adj`, so that when the container's shared memory limit is reached the kernel kills the
builder, not the much larger server (review 2.6; raising either value needs no privilege). Both values are read
back and the choice of victim is tested by a deliberate over-allocation on B1 in step 2; a separate memory cap
for the builder is added if B1 allows one. A separate process means:
- the server process keeps the single vCPU for requests;
- the builder's memory returns to the operating system when it exits (an in-process rebuild in CPython tends to
  ratchet resident memory through fragmentation; reviewer 3);
- the same program is the CI deploy gate (9.3), the recovery path (9.4), and, with an empty cache, the oracle;
- it loads the MiniLM encoder (about 100 MB, a second copy beside the server's query encoder) only when a run
  has at least one passage key with no cached vector, so reconciles for reviews, renames, retirements and
  metadata-only edits never pay for it (reviewer 1, round 3).

### 9.2 Bundles are the cache

A **bundle** is one archive holding a complete generation: the manifest; current sources; rendered bodies;
token records; the passage-key index and vector matrix; the ready-to-map search arrays; bibliography,
navigation, link-graph and review data; format and version metadata; `store_epoch`. There are no per-artifact
blob uploads to manage or garbage-collect: blob storage holds bundles only, and the local cache directory is the
unpacked current and previous bundle.

- **Writing**, by the running site after activating a generation, when idle, at most once an hour: capture one
  `Site` reference; upload the bundle; verify it; update `bundles/current.json` with a conditional write (blob
  ETag), only if the new bundle has a higher `state_version` in the same `store_epoch` and its format is compatible
  (with the blob provider the upload job assigns the version, incrementing it with a conditional write, and the
  epoch is a GUID written once when the provider's container is created); keep the
  previous verified bundle until the new one is verified; retain three.
- Built deterministically (fixed timestamps and ordering), so the same generation always has the same hash.

### 9.3 Code deploys

A deploy that changes the renderer, analyzer or encoder invalidates every artifact of that kind and can make
the newest bundle unservable. Draft 7 separates two questions:
- **Can this code serve this bundle?** A *format version* per artifact kind, changed only when the layout
  changes. A new deploy keeps serving an older bundle whose formats it reads.
- **Would this code produce these artifacts?** A *production version* per artifact kind, derived automatically
  from a hash of the module source, the pinned dependency versions, and **every data or configuration file the
  module reads** (KaTeX macros, the shortcode registry, the stop list, stemmer data, sanitizer allowlists,
  templates that shape the cached body; review 2.5), so it can never be forgotten. Each artifact kind declares
  its files, and a CI check fails if a module opens a file it has not declared. A mismatch
  means "rebuild in the background", not "cannot serve".

**The deploy gate.** The deploy job runs the builder in CI against the current manifest (from git in phases 0 to
A; through the site's authenticated API after cutover), starting from the current bundle so unchanged artifacts
are reused. It fails the deploy if any current page cannot be built with the new code, which would otherwise
leave nothing to activate. On success it uploads the new bundle, so the new code starts from a bundle it
produced and startup never rebuilds.

### 9.4 Startup

Startup only loads; it never runs a full build inside App Service's start time limit:
1. the newest bundle this code can serve (verify hashes, format, epoch), then reconcile in the background;
2. the previous servable bundle;
3. the bundle shipped inside the deploy package (the gate's output);
4. if none can be read, the git working tree in the deploy package, served in degraded mode (a banner and an
   API flag) while the builder runs in the background. The deploy package also carries the suppression set as
   it stood at deploy; content-only pushes do not redeploy, so the tree can predate a later redaction, and at
   this level any page whose text cannot be checked against a current suppression set is **not served** (fail
   closed; review 2.4).

Every level applies the persisted suppression set before serving (section 10). A bundle from another
`store_epoch` is servable, but reconciliation compares manifests, not sequence numbers, so an epoch change can
never cause a skipped or repeated change; and since the epoch is computed from the database's identity, no
restore can leave it unchanged.

## 10. Redaction and visibility

| Operation | Meaning | Historical text public? |
|---|---|---|
| Supersede | a new revision replaces the current one | yes |
| Retire | the page leaves the active library | yes, in History |
| Redact | access to a text is suppressed (spam, personal data, copyright, hazardous text) | no |

**Suppress first, rebuild after.** A redaction, in one transaction, adds the text's `source_sha256` to
`content.redaction`, falls back to the latest unredacted revision if the redacted one was current, and moves the
state (`state_version + 1`). Before returning, the API writes the **suppression set** (all redacted hashes and the page uids
whose current text is affected) to a small blob, `visibility/suppressed.json`. Every instance, on seeing a new
set (through the manifest or the blob), immediately and before any rebuild:
- serves affected pages as unavailable (a 410 with a notice), and filters them from search results, snippets,
  passages, backlinks and listings;
- refuses every revision-text endpoint for the redacted hashes.

Then it rebuilds normally. A broken build therefore cannot keep redacted text live.

**Every startup level** reads the suppression set (from blob storage, else from the database, else from the copy
inside the bundle being loaded, else, at level 4, from the copy in the deploy package) and applies it before
serving. The remaining window: an instance that restarts
while both blob storage and the database are unreachable can serve only what its newest readable bundle's own
suppression set covers; any text redacted after that bundle was written stays suppressed only if the instance
was running when the redaction happened. Old-revision endpoints fail closed whenever no current suppression set
could be read.

**Caching.** Content responses (HTML pages, `/api/page`, MCP results) are sent with `Cache-Control: no-cache` and
an `ETag` derived from the serving generation's hash, so browsers and proxies revalidate and never keep serving
suppressed text; only versioned static files (figures, scripts, styles) keep long-lived immutable caching.

**Restores and re-submissions.** Redaction is keyed by `source_sha256`, the door refuses any submission with a
redacted hash, and the redaction table is exported to the backups container after every change. A database
restored to before a redaction, or the bridge republishing from git, therefore cannot bring the text back under
a new id.

**Everything a redaction touches:** the revision's body and every derived artifact (handled by suppression, then
dropped from the next bundles); the warehouse's derived passage and section rows (deleted in the transaction's
follow-up); contributor-controlled text outside the body: title, summary, edit summary, `name_as_given`, and any
slug or alias the text introduced (renamed or retired); operational records (`ops.apply_failure` and GitHub
issues never contain page text); older bundles (the next bundle omits the text; older ones are deleted once a
newer verified bundle exists, never before, so there is always a servable bundle); and, added in draft 9
(review 2.4): the blob provider's private container of sources (step 4), the CC BY bulk download in the
`datasets` container, and article snapshots in the `articles` container. Git tags (for example
`paper-submitted-2026-11-23`) keep old trees reachable; a history rewrite (phase A, step 4) has to cover them.

**Phase A procedure**, where the text is in `main` by construction and in the deploy package:
1. a fix commit removes or replaces the text; the bridge publishes it;
2. the owner redacts the old text's hash through the API (suppression takes effect at once);
3. the next deploy's package and bundle no longer contain it;
4. the owner decides whether to rewrite git history (a force push, never done without the owner's explicit
   decision). The bridge needs no checkpoint repair afterwards: it reconciles against the tree at HEAD (section
   11), and its checkpoint is reset to the new HEAD as the last step of the runbook.

Automating purges beyond this (deleting text from old bundles at once, scrubbing backups) waits until History
endpoints serve old revisions publicly.

## 11. Git: the reconciling bridge and the export

### The bridge (shadow mode from step 5, the writer in phase A)

A small GitHub Actions job (no build; it talks to the site's API, never to the database) runs after each push to
`main`, and **after the deploy job** when the push also changes code. That rule is per workflow run, but the
bridge reconciles HEAD, which can include an earlier push whose deploy is still running (review 2.3). So:
1. read the store's manifest and checkpoint. **If the checkpoint is not an ancestor of HEAD** (history was
   rewritten), stop and open an issue: `expected_checkpoint..HEAD` is no longer a valid range for credits. The
   redaction runbook's last step resets the checkpoint, after which the bridge continues (review, answer 5);
2. **wait for the code:** find the latest commit in `expected_checkpoint..HEAD` that changes code, and compare it
   with the commit the site reports at `/api/version`. If that commit is not yet deployed, exit cleanly without
   submitting; the deploy job's own bridge step reconciles after it finishes;
3. read the tree at HEAD: every page's canonical bytes, the page lock file (GUIDs) and the ledger;
4. compute the difference: pages whose `source_sha256` differs (a text the page had before reuses its revision,
   section 5, invariant 9); new pages; renames (a GUID whose file name changed, from the lock file, never from
   git's rename detection); retirements; new ledger rows;
5. submit it as one changeset carrying `expected_checkpoint` = the stored checkpoint and the new HEAD; the
   publication transaction compares and swaps it.

Duplicated or overlapping runs are harmless (the second finds no difference, or fails the compare-and-swap and
re-reads). Commits that land between two runs collapse into one revision per page, credited from the trailers of every
commit in `expected_checkpoint..HEAD` that touched the page, not only HEAD's. A 5xx or timeout (for example during a deploy's restart) is retried with backoff; a 4xx refusal stops
the bridge and opens an issue. Because the bridge reconciles against HEAD, a fix commit always gets past a refused
state: there is no immutable refused commit to resubmit. The workflow declares its own concurrency group with
`cancel-in-progress: false`: without one, GitHub Actions runs pushes in parallel; with one, a running bridge is
never killed mid-request, and only the newest waiting run is kept, which suits a reconciling bridge (the
compare-and-swap keeps parallel runs safe as well).

### The export (phase B)

If the owner chooses current-content export for outside contributions (the recommended option; see below), the
export also reconciles: a nightly job reads the manifest through the API, writes the current public source of
every changed page to its path on `main` with the watermark file `content/.export-state.json` (`store_epoch`,
manifest hash, format), and commits. Nothing replays `publication_event`, so its sequence needs only to be
monotonic, not gap-free; the lock is kept for the invariants. Redacted text is never exported. Pushes that lose a
race with a PR merge rebase and retry. Export commits made with the built-in `GITHUB_TOKEN` do not trigger
push workflows; a `[skip ci]` marker covers any other token.

**Open policy question for the owner (before phase B):** export outside contributions' current content only,
with the full revision history kept in SQL (recommended by reviewer 2; text committed to git cannot be fully
withdrawn), or their full history (reviewer 1 judged a one-day lag acceptable)? Content written by our own agents
keeps its full history in git either way.

## 12. Other data

- **The warehouse.** Its derived tables (sections, passages, links, tags, citations) are refreshed nightly by a
  low-priority job on the instance, outside the publication lock, reusing the existing loader's apply half; it
  shares 5 DTUs with publication, so it never runs per publish. Redactions delete derived rows at once. At
  cutover `meta.table_class` marks the store's tables *authoritative* (the loader already refuses to touch
  those) and the old deploy-time loader's database login loses write permission on them. Other readers of
  derived data, intake first (`docs/design/intake.md`), read passage vectors from the current bundle or the
  warehouse, keyed by encoder version, not from the running site.
- **Bibliography identities.** Imported from the lock file at step 5 into `bib.work_identity` and
  `bib.work_alias`; after cutover a changeset that introduces a new work gets its permanent id inside the
  publication transaction. Grouping citations into works stays derived.
- **Figures and media.** Authoritative binary assets in blob storage, with their own backup and retention.
- **Database recovery.** Policy set at step 5; restore tested quarterly into a throwaway database.

| Authoritative data | Second copy | Maximum loss |
|---|---|---|
| Revisions (phase A) | git (`main`) | none: git holds everything first |
| Revisions (phase B) | point-in-time restore (7 days); weekly `tools/db/backup.py`; nightly export | since the last restore point (minutes) within 7 days |
| Redactions | the redaction table exported to `backups` after every change; the suppression blob | none |
| Reviews | ledger file in git (phase A); point-in-time restore and weekly backup (later) | none in phase A |
| Principals, keys, decisions, credits | point-in-time restore; weekly backup | minutes within 7 days |
| Bibliography identities | point-in-time restore; weekly backup; lock file export | minutes |
| Figures and media | blob backup container | since the last backup |

  A point-in-time restore produces a second database on the same server; cutting over to it means repointing
  the app. Its `create_date` differs, so its `store_epoch` differs without any runbook step, and instances
  reconcile in full.
- **Network.** The firewall's "Allow Azure services" exception admits connections from any Azure subscription's
  outbound addresses, not only this app's (reviewer 3). Before SQL holds key hashes and authoritative content,
  evaluate managed-identity authentication and a private network path (VNet integration with a service endpoint
  or private endpoint) and what the B1 plan supports; credentials remain required either way.

## 13. Security and attribution

- **From the first version:** the validation and sanitization of section 6; one visibility policy for every
  revision-read endpoint; rate limits per key.
- **KaTeX** renders in the browser, outside the server's sanitizer: keep `trust: false`, set `maxExpand` and
  `maxSize`, pin the version (already pinned with an integrity hash) and update it when advisories appear
  (reviewer 3 reports past expansion-limit bypasses).
- **Content is evidence, not instruction.** API and MCP responses carry provenance and trust metadata (credits,
  review status, outside contribution or not).
- **Attribution roles** per action: submitted by (the key), authored by (person or model, with the model as it
  was at the time), reviewed by (review records), approved by (publication and moderation records). Each credit
  states whether it is authenticated, self-reported or taken from a commit trailer.

## 14. Migration

Each step ships on its own and leaves the site working.

1. **Immutable serving state.** The `Site` abstraction, generations, request consistency.
2. **The builder and compact search.** The builder program; token records with local dictionaries; flat
   arrays; bodies on disk; bibliography links as request-time placeholders; the suggestion endpoint; the
   measurements of section 8 on B1; the identical-results comparisons.
3. **Reconciliation with the file provider.** Manifests from the working tree; memoized keys; bundles;
   suppression; the deploy gate; startup levels; property-based tests (section 17).
4. **The blob provider: publishing without a build.** A no-build Actions job uploads the manifest and changed
   sources to a private container after each content push; instances reconcile from it within a minute. Git is
   still the authority. **Goal 1 is met here, and the content hold ends here**, with new pages as the first test
   of the path.
4a. **The one-library tree, in git** (owner, 2026-12-14, following review 1.2). While git is still the only
   authority: `topic:` becomes `parent:`; courses become collections and like collections merge; library
   threads become child pages; URLs move to `/library/<slug>` with permanent redirects; the "wiki" wording goes;
   CI checks one parent per page, no cycles, every page reaching a root, and an explicit order. It has its own
   short design and review. Done here, the import at step 5 brings in pages that already carry the tree, so it
   never writes a new revision of every page, and no review is pinned to a pre-tree hash.
5. **SQL in shadow.** Migration 0009 first (the warehouse's per-commit table renamed, section 5). Import history (exact bytes; every reviewed revision's hash must equal its ledger row's),
   bibliography identities and routes; the reconciling bridge in shadow mode keeps SQL following `main`
   incrementally; build generations from the SQL provider and compare with the blob provider's, byte for byte.
   The backup and recovery policy, and the network decision, are made here.
6. **API, reviews, redaction and bundles against SQL**, exercised on a throwaway local database with both row
   versioning options on: changesets, reverts, reviews, redaction, the bridge's compare-and-swap and its two
   stops (code not yet deployed; a rewritten history).
7. **Cutover (phase A).** Switch the provider to SQL; the bridge becomes the writer; the old loader loses write
   access to authoritative tables. Rollback is switching the provider back, since git holds everything (owner
   calls outside git are limited to redaction, which carries over through the suppression blob).
8. **Library features and open contribution**: History and Sources tabs, the review system, identity, then
   phase B with what it alone needs (moderation decisions and endpoints, idempotency, the export).

Apart from the tree migration (step 4a, done in git), content pages need no rewriting at any step; the only other
content change is the bibliography placeholder, which is
in rendering, not in the files.

## 15. Failure modes and costs

| Failure | Effect | Handling |
|---|---|---|
| Database down | no publishing | serve the current generation; History of old revisions unavailable |
| Blob storage down | no bundle upload or download | serve; publish from local state; startup from the deploy package's bundle |
| A generation cannot be built | instance stays on its current generation | re-check the token; alert; recovery is an authoritative change |
| A deploy's code cannot build a current page | caught before deploy | the deploy gate fails the deploy |
| Builder exceeds time or memory | slow publishing | separate process, measured; segments deferred |
| Bundle pointer race | could regress | conditional, newer-only writes |
| Database restored | ids reissued | public addresses use `source_sha256`; the token forces a full reconcile |
| Bridge refused | content in `main` not in the store | issue opened; a fix commit reconciles past it |
| Bridge ahead of a deploy | content would meet code that refuses it | the bridge exits cleanly; the deploy's own bridge step reconciles |
| History rewritten | the checkpoint is not an ancestor of HEAD | the bridge stops with an issue until the runbook resets the checkpoint |
| Builder out of memory | the kernel must kill a process | the builder's `oom_score_adj` of 1000 makes it the victim; the server keeps serving |
| Divergent instances | wrong content served | each generation's hash is reported in responses and `/api/version`; instances on the same manifest must report the same hash (deterministic builds); a mismatch is an alert |

**Costs.** GitHub Actions: no build per content change; the manifest upload (step 4) or bridge (seconds per
push); the deploy gate reuses the previous bundle, so it encodes only new passages. Azure SQL: Basic; a state
poll per instance every 30 seconds. Blob storage: three bundles and a suppression blob. App Service: unchanged
plan; memory falls (Appendix A).

## 16. Questions for reviewers

Draft 8's eight questions were answered by the sixth review and are recorded in section 18. For draft 9:

1. **Two tables for one page** (section 5): `content.page` for identity and the warehouse's description,
   `content.page_state` for what the store decides. Is the split clean through shadow mode and cutover, and is an
   idempotent identity insert by two writers safe?
2. **Reverts** (invariant 9): is reusing the revision, with credit on the event, right for History, for
   reviews pinned to the old text (they apply again when the text returns), and for the export?
3. **The derived epoch** (section 5): does a hash of server name, database name and `create_date` change on
   every restore, copy and geo-restore, and never otherwise (a rename of the database? a scale change?)?
4. **The bridge's wait for code** (section 11): any sequence of pushes and deploys where it still submits too
   early, or never submits?
5. **Failing closed at startup level 4** (9.4): is it acceptable that pages are unavailable rather than possibly
   redacted, in a state that needs both blob storage and the database to be down?
6. **Declared files for production versions** (9.3): how should the CI check detect an undeclared file read
   (an audit hook on `open`, or a test run with a restricted filesystem)?
7. **The tree before the import** (step 4a): anything that makes it harder to do in git than in the store?
8. **Simplicity**: what else can wait for phase B?

## 17. Tests

**Oracles.** (a) The builder with an empty cache, for everything it produces. (b) Today's Python-object search
implementation, kept as an independent ranking oracle until the new search has replaced it for a release.
(c) A fold of `publication_event`, which must agree with the SQL manifest and with the test model (the only
test of the audit trail's completeness). It stays a small test helper: nothing in production replays the events.

**Property-based tests.** Random sequences of operations (create page, publish changeset, change a parent or an
order in frontmatter, rename, retire, restore, add review, redact, change a linked page's title, merge two
bibliography works), through the real API against a throwaway database with row versioning on, interleaved with
**faults**: kill the builder mid-run, restore the database to an earlier point, deliver a bridge changeset twice,
restart an instance from an older bundle. After each sequence, the reconciled generation equals the empty-cache
build in canonical form (vectors by key within tolerance), and the fold of events agrees with the manifest.

**Specific tests:**
1. A one-page revision is live within two minutes, with no build or deploy (blob provider and SQL provider).
2. Rankings and snippets equal the oracle on every evaluation, parity and title query.
3. A broken revision corrected any number of publications later: the instance recovers with no manual action.
4. Renaming a linked page changes the keys of every linking body; a work merge changes no body (bibliography
   links are placeholders).
5. A review with no text change updates the review display (the state moves).
6. A move made in frontmatter updates navigation, the stored source and the export together.
7. Stale bases, idempotent retries and fingerprint conflicts behave as specified.
8. A redaction takes effect before a rebuild, including while the builder is failing; survives a restart at
   every startup level; and a restored database or a republishing bridge cannot bring the text back.
9. The bridge: a refused state followed by a fix commit; duplicate and overlapping runs; a push during a deploy
   (5xx, retried); a content push while an earlier code push is still deploying (the bridge exits, then the
   deploy's bridge step submits); a force push (the bridge stops until the checkpoint is reset).
10. A deploy whose new renderer cannot build a current page fails the deploy gate.
11. A new deploy with a changed analyzer serves the previous bundle and activates its own build within the start
    limit, never building at startup.
12. Two bundles completed in reverse order: the pointer does not move backward; deletion never leaves no bundle.
13. The same generation built twice is byte-identical.
14. Hundreds of successive publications under query load: server memory flat, builder memory returned, `/tmp`
    and bundle counts bounded.
15. Importing history with unusual YAML and CRLF files: every imported hash equals its ledger hash; a page whose
    text goes A, B, A imports as two revisions and three events (also in the property-based tests).
16. A change to a declared data file (the stop list, a KaTeX macro) changes the production version and rebuilds
    the affected artifacts; reading an undeclared file fails CI.
17. Startup level 4 with no readable current suppression set serves no page whose text it cannot check.
18. On B1: the builder's `oom_score_adj` and nice value read back as set, and a deliberate over-allocation in the
    builder under query load kills the builder, not the server.
19. A restored database computes a different `store_epoch`, and an instance reconciles in full against it.

## 18. Review log

### Gemini, round 1 (draft 3)
Adopted: the lock for feed ordering; no local skipping; old dense passages; export duplicates; full rebuild of
flat arrays instead of segments; ghost terms and tie-breaks; renames, backlinks and bibliography as dependencies;
`/tmp`; polling cost; API key table, principal status, redaction, idempotency. Adjusted: export kept on `main`.

### Gemini, round 2 (draft 4)
Adopted: alerts; `ISNULL(MAX(seq), 0) + 1`, clustered `seq`; RCSI default; push retry; checks against the store;
binary token records, CSR; snapshots written by the site. Gemini said its `/tmp` size figure had no source; draft
7 measures instead. Superseded later: per-page coalescing; the persistent vocabulary.

### ChatGPT (draft 5)
Adopted almost entirely (see draft 6): reconciliation against a manifest; content-addressed artifacts; no
coalescing or quarantine; redaction as a security boundary; local dictionaries; `.npy` for mapped arrays; a
15 to 30 second budget; three notions of identical; dependencies by projection with bodies only cached; separate
decision records, composite keys, one route namespace, idempotency fingerprints, exact source bytes; one writer
per phase, changesets; snapshots as generations, conditional pointer writes, store epochs, database recovery;
request-scoped generations; the authority table; sanitization from the first version; attribution roles;
property-based tests and a reference implementation; a migration with shadow validation. Left to the owner: the
phase B export policy.

### Claude Fable 5.2 (draft 6)
Verdict: the core holds; the problems were at the edges. **Adopted:**
- the bridge could not get past a refused commit, and would see deploy restarts as refusals: it now reconciles
  HEAD against the store with a compare-and-swap checkpoint, retries 5xx, stops on 4xx, runs after the deploy
  job, and takes renames from the GUID lock file (section 11);
- change detection missed reviews and bibliography, and reviews had no way in: one `state_token` compared for
  equality; a reviews endpoint; ledger rows bridged in phase A (sections 5 to 7);
- redaction could be blocked by a failed build and undone by a restore: suppress first, a persisted suppression
  set applied at every startup level, redaction keyed by `source_sha256` and refused at the door, a phase A
  procedure, and the missing touched data (section 10);
- bibliography links inside bodies made bodies depend on other pages: placeholders resolved per request (7.3);
- hierarchy had two homes: frontmatter only, moves are revisions, `body_sha256` keeps body reviews (section 5);
- code deploys were not covered: format versus production versions, versions derived from source hashes, a
  deploy gate that builds the new bundle, startup that never builds (section 9);
- simplifications: one builder program in a separate process; memoized keys instead of an affected set; the
  bundle as the cache, no per-artifact uploads; vectors reused by matrix row; the warehouse refreshed nightly;
  purge automation deferred (sections 7 to 10, 12);
- sequencing: the manifest provider as the seam; publishing without a build at step 4 ends the content hold;
  the bridge in shadow mode is the import; rollback is switching the provider (sections 4, 14);
- answers: re-check the token before logging a failure; member titles, tags, browse and sitemap as projections;
  public addressing by `source_sha256`; a recovery table; today's index as an independent oracle; a fold check;
  fault rules; vectors by tolerance;
- platform: lock success is `>= 0`; row versioning on in the test database; restores produce a second
  database; the "Allow Azure services" exception admits other subscriptions (raised with the owner); GitHub's
  concurrency (corrected in round 3 of Gemini's review: there is no default group; the bridge declares one);
  `GITHUB_TOKEN` commits trigger no workflows; KaTeX settings;
- measurements: `/tmp` filesystem type, `memory.stat`, compressed source for database size, byte determinism.

**Checked against the code before adopting:** bibliography links are indeed inserted into rendered bodies
(`app/bibliography.py`, `_link_html`); topic pages' member lists are `[[links]]` in their Markdown, so they stay
in the index; the roadmap records the "Allow Azure services" exception as on.

### Gemini, round 3 (draft 7)
Verdict: a major step forward; one real bug and small corrections. **Adopted:**
- a random `state_token` cannot order bundles: a `state_version` bigint, incremented under the lock, orders
  them. **Adjusted:** the random token is kept for change detection, because after a restore whose epoch step
  was missed a counter can repeat values instances have already seen, making a change look unchanged; the token
  cannot (sections 5, 9.2). *Superseded in draft 9:* the epoch is now computed from the database's identity, so
  a restore always changes it and the token is no longer needed;
- GitHub Actions has no default concurrency group: the bridge workflow declares one with
  `cancel-in-progress: false` (section 11). Checked: our deploy workflow already declares its own group;
- the builder loads a second encoder: loaded only when a run has uncached passages (9.1);
- long-lived caching could keep redacted text in browsers and proxies: `no-cache` with a generation `ETag` on
  content responses (section 10). Checked: today only versioned static files are cached long;
- a page's own slug enters its body: added to the body key (7.3). Checked: figure shortcodes resolve to
  `app/static/wiki/<slug>/`;
- bridge credits from every commit in `expected_checkpoint..HEAD` touching a page (section 11);
- measure cgroup memory with both processes, `ulimit -u` and `nice` (section 8);
- keep the event fold a small test helper (section 17).

### Claude Opus 5.5 (draft 8)
Verdict: the core holds; the surrounding documents had drifted, and a few defects sat at the boundary with the
warehouse and at the bridge (`docs/reviews/2026-12-14-content-store-review-claude.md`). **Adopted:**
- reverts collided with `UNIQUE (page_id, source_sha256)`: the revision is reused and the event carries the
  credit (section 5, invariant 9);
- the store's `content.page_revision` would have shared a name and a table with the warehouse's per-commit table:
  the warehouse's is renamed `content.git_revision` (provisional, owner) and the store's per-page decisions
  move to `content.page_state`; `meta.table_class` locks the store's tables at cutover (sections 5, 12);
- the bridge could submit content before its code was deployed: it compares with `/api/version` and exits
  cleanly; it stops on a checkpoint that is not an ancestor of HEAD (section 11);
- redaction missed the blob provider's container, the bulk download and article snapshots; startup level 4 had
  no suppression copy: added, and level 4 fails closed (sections 9.4, 10);
- production versions hash the data files a module reads, enforced by a CI check (9.3);
- the out-of-memory victim would have been the server: the builder raises its own `oom_score_adj` (9.1);
- phase A acceptance was undefined: accepted by policy on origin (invariant 3);
- the epoch is derived from the database's identity, so one ordered state replaces the random token (section 5);
- moderation decisions, idempotency, the publish and reject endpoints and the export wait for phase B; failures
  alert by email instead of opening issues from the instance (sections 5 to 7);
- the tree migration moves into git before the import (owner's decision on the review's question; step 4a).

**Decided by the owner rather than adopted:** the content hold stays until step 4 (the review asked whether it
was about cost or memory; the owner wants new pages to be the first test of the new publishing path).
**Not adopted yet:** an interim content-only CI path (moot once step 4 publishes without a build).

### Codex (draft 9) — triage, to be worked into draft 10
Review: `docs/reviews/2026-12-15-content-store-review-codex.md`. Verdict: approve the direction and steps 1 to 3;
not the SQL cutover as designed. Checked against the DDL before triage: `content.page` requires the warehouse's
descriptive columns and load ids on every insert (0002), so draft 9's shared identity insert cannot work.

**Draft 9 was wrong; to fix in draft 10:**
- the shared `content.page` (finding 3): the store gets its own small page table keyed by `page_uid` (option B in
  `schema.md`), or an identity table is extracted first; needs the owner's choice;
- the tree migration changes every whole-file hash, so every review shows "changed" unless review status
  compares body hashes for metadata-only changes (finding 12); the claim that no review is pinned to a pre-tree
  hash was false;
- authoritative bibliography identities were to go into the warehouse's derived `bib.work_alias` (finding 4):
  separate tables, and the bibliography lock and overrides join the bridge's inputs;
- the derived epoch rests on undocumented metadata behaviour and a rename would change it; the pointer rule could
  not change epochs (finding 9): an explicit incarnation id set by the recovery procedure, the random token kept as
  insurance, the epoch in the bridge's compare-and-swap.

**Adopt (defects in draft 8 that draft 9 did not catch):**
- redaction's SQL commit and blob write are not atomic and can reorder (finding 1): a monotonic suppression record
  with pending replication, conditional union writes, retries, and an honest loss window;
- suppressing a page does not remove its title from other pages' link text, snippets and suggestions (finding 2):
  suppression checks every source hash in the served generation; search and aggregates go conservative until a
  clean generation is active; the visibility version enters the `ETag`;
- a code-only deploy cannot advance the bundle pointer (finding 5): authority state, build identity and
  generation digest kept apart and all three in `/api/version`;
- the bridge's code wait still has gaps (finding 6): a compatibility version checked at submission, a scheduled
  retry and an alert on the age of the gap between `main` and the checkpoint;
- commits A to B to A between two bridge runs lose B (finding 7): the bridge takes the range commit by commit;
- acceptance belongs to the publication occurrence, not the revision's origin (finding 8); one occurrence record
  with credits replaces `event_credit` (section 4);
- the manifest must name every input the builder reads (finding 10); step 4 needs its own ordering by git
  ancestry and an emergency redaction procedure (finding 11);
- builder memory: a budget, bounded encoder batches and a watchdog, not only `oom_score_adj` (finding 13);
- one conservative build digest first, extraction versioned (finding 14); test oracles made consistent (15);
- warehouse migration details and `search.run*` in the recovery table (16); the phase B export to its own branch
  (17).

**For the owner before draft 10** (section 4 of the review): make the blob provider (step 4) a deliberate stopping
point and decide on SQL later; and whether ending the content hold must wait for the compact search rewrite
(step 2), or a reconciliation path on today's search can come first if it fits in memory.

**The deferred segment design**, if measurement ever requires it: a memory-mapped base segment, an in-memory
delta segment, and deletion masks for documents and passages; exact statistics need N = unmasked base documents
+ delta documents, average field length from base lengths minus masked documents' plus delta lengths, and
document frequency = base df minus masked documents containing the term plus delta df; spelling and prefix
expansion filtered to terms with a corrected df above zero.

## Appendix A. Current memory measurements

Measured on 2026-11-24 on the owner's Windows workstation, one process, 889 pages, by resident set size after
each startup stage (production on Linux will differ; it also loads pages from a render cache).

| Part | Memory | Grows with pages |
|---|---|---|
| Python and libraries | ~40 MB | no |
| Rendered pages held in memory | ~130 MB | ~0.14 MB per page |
| BM25F index as Python objects | ~240 MB | ~0.27 MB per page |
| Instant-search export held in memory | ~15 MB | yes |
| Dense search: encoder and vectors (vectors 24 MB) | ~130 MB | vectors only |
| Bibliography, review status, other | remainder | slowly |
| **Total** | **~765 MB** | **~0.45 MB per page** |

The working limit in `docs/plan.md` (capacity) is 1.4 GB on the 1.75 GB plan.
