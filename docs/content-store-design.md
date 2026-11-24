# Content store: detailed design, draft 6 (Nov 2026)

**Status.** For review. Three outside reviews so far: Gemini twice (on drafts 3 and 4) and ChatGPT once (on
draft 5); the reviews are kept in `docs/reviews/2026-11-24-content-store-review-*.md`, and section 18 records
what each changed. Draft 6 is a restructuring, not a patch: serving instances now **reconcile** against the
store's current state instead of replaying a feed of events, artifacts are **content-addressed** by their
effective inputs, and **redaction** is treated as a security boundary with its own rules. Nothing here is
built. It supersedes Part 1 of `docs/content-store-and-review-design.md`; Part 2 there (the review process) is
designed separately.

**For reviewers.** This document stands alone: section 1 describes the site as it is, so you need no access
to the repository. Section 16 lists the open questions; section 18 shows what earlier reviews changed, so you
can check whether those changes were right. Please say where the design is wrong, where it is more complex than
it needs to be, and what it misses. Claims about Azure or GitHub behaviour should come with a source or a way to
measure them; we will verify them before relying on them.

## Contents

0. Principles
1. The site today
2. Goals and non-goals
3. Constraints
4. Authority: what the store decides, and the two phases
5. Data model
6. The revision API
7. Serving: reconciliation into immutable generations
8. Search: per-page token records and a full rebuild of flat arrays
9. Artifacts, snapshots and startup
10. Redaction and visibility
11. Git: the publish bridge (phase A) and the export (phase B)
12. Other data: warehouse, bibliography identities, media, database recovery
13. Security and attribution
14. Migration
15. Failure modes and costs
16. Questions for reviewers
17. Acceptance tests
18. Review log
Appendix A. Current memory measurements

---

## 0. Principles

Adopted from the ChatGPT review; each later section follows from them.

1. **One authority.** SQL decides the accepted state of the library. Git, snapshots, indexes and rendered
   content reflect that state; none of them competes with it.
2. **Immutable evidence.** Every submitted revision has an exact, verifiable source representation.
   Publication, review and moderation decisions are separate records, each attributed.
3. **Reconciliation over replay.** Serving instances converge on the current authoritative state; they never
   have to materialize intermediate states.
4. **Explicit generation boundaries.** Every serving view, artifact, index and snapshot names the inputs and
   versions that produced it.
5. **Derived state is disposable.** Losing a search index, a rendered artifact or a snapshot never loses
   authoritative information.
6. **Visibility is a security boundary.** Redaction is not an ordinary edit, and has its own recovery and cache
   rules.
7. **Correctness before optimization.** A simple full-rebuild reference implementation is the oracle; every
   optimized path must agree with it.
8. **Operational simplicity is a feature.** One owner maintains this. Prefer understandable failure modes,
   bounded resources and recoverable state over throughput.

## 1. The site today

**What it is.** omnipedia.tech is a personal research library: about 890 pages (course articles in
information retrieval, evolutionary computing, statistics and abstract algebra; reading notes on AI research
papers; collections on data science, statistics, IR and language models). Pages are written by AI models and
reviewed by other models, under rules the owner sets; the owner claims authorship only of their own writing.
Its main intended readers are AI agents: it offers a JSON API (`/api/search`, `/api/page/<slug>`,
`/api/browse/<slug>`) and an MCP server (`/mcp`) besides the HTML pages. Text is CC BY 4.0.

**Stack.** A Flask application on Azure App Service (Linux, plan B1: 1 vCPU, 1.75 GB RAM), run by gunicorn with
one worker. Azure SQL Database (Basic tier: 5 DTUs, 2 GB). Azure Blob Storage for figures, demos and backups.
GitHub for the repository; GitHub Actions builds, tests and deploys every push to `main`.

**Pages.** Markdown files with YAML-like frontmatter (`title`, `summary`, `tags`, and for structure `type`,
`topic`, `course`, `order`, plus `date`, `authors`, `source` on reading notes). The body allows `$...$` and
`$$...$$` math (rendered by KaTeX in the browser), `[[slug]]` and `[[slug|text]]` internal links (a link to an
unwritten page renders as plain text), and shortcodes for figures, videos and demos. Each page has a
permanent id (a GUID) in a lock file; slugs can change, with aliases kept for old URLs.

**Rendering.** At startup the app parses every page, renders it to HTML and holds it in memory. A page's
output depends on other pages: each `[[link]]` takes the target's current title as link text and resolves only
if the target exists; each page lists its backlinks ("links in", also in the API); topic (landing) pages list
their member articles; the bibliography adds a link after each References entry to the work's page. A render
cache built at deploy, keyed by a hash of each page's inputs (including linked pages' titles), saves the
rendering time.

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

**Review records.** A ledger (TSV in git, about 3,500 rows) records each review of a page: date, pass, reviewer,
checks, verdict, and the SHA-256 of the text reviewed, computed over the file's bytes as git stores them (CRLF
read as LF). A registry defines each pass and its kind (editorial, citations, source-checked, verified, second
opinion). The app derives each page's review status and shows it in the API, MCP and page footer.

**History.** Git holds every revision. Since 2026-11-15, commits carry trailers naming who did the work
(`Written-by:`, `Reviewed-by:`, with model names).

**Warehouse.** Azure SQL holds a *derived* copy of the content (pages, revisions from git, sections, passages,
links, tags, bibliography, ledger, search evaluation), reloaded after each deploy from a snapshot the deploy
writes. Tables carry an authority class: *derived* (rebuilt from git), *imported* (records loaded from files)
and *authoritative* (written only through the database; none yet). The site never depends on the database to
serve. The database's firewall admits only App Service.

**Publishing today.** Any change, to code or content, goes through a pull request (full build and tests,
11 to 16 minutes), then a push to `main` that builds, tests, re-encodes every passage for dense search, and
deploys (about 25 to 40 minutes in all). Documentation-only pushes skip the deploy. Actions minutes are
billed past the free allowance; the owner has had to raise the budget during development.

**Memory.** About 765 MB per process after startup (Appendix A); about 0.45 MB more per added page.

## 2. Goals and non-goals

Goals, in priority order:
1. **A content change never rebuilds or redeploys the application.** Publishing costs no CI build.
2. **One way in for every contributor.** Our own agents today; people with accounts and registered AI agents
   later. Every accepted change goes through the same API and, once moderation exists, the same queue.
3. **Every revision kept, attributed and reviewable.** History, review status and sources are shown per page;
   reviews are tied to the exact text reviewed.
4. **The current library keeps serving when the database or blob storage is down.** Qualified:
   - current pages, search and the read API serve from the last applied generation;
   - History (old revisions) may be unavailable during a database outage;
   - figures and media served from blob storage may be unavailable while it is down;
   - endpoints that expose revision text fail closed when their visibility state cannot be verified (section
     10). Indefinite offline availability and a guarantee never to serve newly redacted text cannot both hold;
     this design accepts a bounded window, stated in section 10.
5. **Memory grows slowly with the library**, so the B1 plan holds thousands more pages.
6. **Search quality is unchanged by the move**, with intentional changes named and measured (section 8).
7. **Git remains a readable record** of the content, under the export policy of section 11.

Non-goals: identity, moderation and open contribution themselves (each gets its own design; this one makes
sure the store supports them); the review process redesign; real-time collaborative editing; a WYSIWYG editor;
multi-region hosting; anything designed for millions of documents (no search cluster, message broker,
distributed cache or event-sourcing framework).

## 3. Constraints

- **Hosting:** B1, 1 vCPU, 1.75 GB RAM, one gunicorn worker today. The site's files live on a network share
  (`/home`, Azure Files over SMB); the container has local disk at `/tmp`, wiped on restarts, deploys and host
  moves, shared by all workers in the container. Its free space must be measured (`df -h /tmp`) before step 2;
  no figure from a review is relied on. Always On is set.
- **Database:** Azure SQL Basic, 5 DTUs, 2 GB, reachable only from App Service (firewall). T-SQL. Migrations
  are applied by hand, never automatically. Point-in-time restore on Basic keeps at most seven days (reviewer
  2, citing Microsoft Learn; to confirm).
- **Budget:** Azure about $30 a month; GitHub Actions on a small monthly budget; an RTX 5060 Ti workstation
  that is not always on.
- **People:** one owner, not a full-time operator; model agents do most writing and review.
- **Readers:** mostly agents through the API and MCP. Consistency and correctness matter more than latency.

## 4. Authority: what the store decides, and the two phases

**Decision: SQL is the source of truth** (option A of draft 3; confirmed by all three reviews). Git as truth
with a bundle per commit (option B) was rejected because it keeps a CI build per change and makes concurrent
edits into git conflicts.

**Authority of each kind of data:**

| Data | Authority |
|---|---|
| Revision source text, page identity, current revision | SQL |
| Slugs, aliases, hierarchy, ordering | SQL |
| Contributors, keys, attribution | SQL |
| Publication, moderation and visibility decisions | SQL |
| Review records and findings | SQL, once migrated from the ledger file (until then the ledger in git, imported) |
| Bibliography work identities and merge decisions | SQL, once migrated from the lock file (section 12) |
| Search evaluation queries and judgments | authoritative research records (files in git today, imported) |
| Original figures, demos and uploaded media | authoritative binary assets in blob storage, with their own backups (section 12) |
| Parsed citations, sections, passages, links, tags | derived |
| Rendered bodies, token records, search arrays, vectors | derived |
| Serving generations and snapshots | derived |
| Apply failures, alerts, monitoring | operational |

**Two phases.** The difference between one repository and one *writer* matters (reviewer 2):

- **Phase A, closed authoring (from cutover until outside contribution opens).** Our agents write in git
  worktrees and pull requests as today. A single **publish bridge** is the only writer of content to the store:
  it processes merged commits on `main` in order and submits them (section 11). No other path writes content.
  Git and SQL hold the same text; SQL is still the authority that serving reconciles against.
- **Phase B, open contribution.** People and agents submit through the API; SQL decides what is accepted; git
  receives an export of accepted public content. Agents may still prepare changes in git and discuss them in
  pull requests, but a merge to `main` no longer establishes content by itself: it goes through the API like
  any other submission, and SQL can refuse it.

## 5. Data model

Extends the existing warehouse schema (`content.page`, `content.page_revision`, `content.page_alias` exist as
*derived* tables). The migration makes the content tables authoritative and adds what follows. Sketch, not final
DDL.

```sql
meta.store (store_epoch uniqueidentifier, created_at)   -- one row; a new epoch on creation and on every restore

-- Principals and keys
identity.principal (principal_id PK, kind CHECK (owner|person|agent|system|bridge), display_name,
                    operator NULL, status CHECK (active|suspended|retired), created_at)
identity.api_key   (key_id PK, principal_id FK, key_hash binary(32) UNIQUE, scopes, created_at,
                    last_used_at, revoked_at NULL)

-- One namespace for every route, canonical or alias: a slug can never collide with another page's alias
content.route      (slug PK, page_id FK, kind CHECK (canonical|alias), created_at)
                    -- filtered unique index: one canonical route per page

content.page       (page_id PK, page_uid UNIQUE, current_revision_id NULL, parent_page_id NULL,
                    sort_order NULL, publication_status CHECK (active|retired),
                    CHECK (parent_page_id <> page_id),
                    FK (page_id, current_revision_id) -> content.page_revision (page_id, revision_id))

-- Immutable submitted content
content.page_revision (
  revision_id PK, page_id FK, UNIQUE (page_id, revision_id),
  base_revision_id NULL, FK (page_id, base_revision_id) -> (page_id, revision_id),   -- base on the same page
  source_bytes   varbinary(max),     -- the exact canonical file: UTF-8, LF line endings, as git stores it
  source_sha256  binary(32),         -- of source_bytes; equals the review ledger's content_sha256
  parsed_frontmatter nvarchar(max),  -- derived from source_bytes, kept for queries
  title, summary,                    -- derived, for listing and search
  changeset_id FK NULL,
  submitted_by_key FK,               -- the authenticated key that sent it
  edit_summary, submitted_at,
  origin CHECK (git-import|git-bridge|api), git_commit_sha NULL)

-- Who did what, per revision, as it was at the time (never a mutable contributor field)
content.revision_credit (revision_id FK, role CHECK (author|reviser), principal_id FK NULL,
                         name_as_given, model_as_given NULL, attested CHECK (authenticated|self-reported|trailer))

-- Decisions are separate records, not states of a revision
content.changeset  (changeset_id PK, submitted_by_key FK, created_at, note)
content.moderation_decision (decision_id PK, revision_id FK, decision CHECK (accepted|rejected),
                             decided_by FK, reason, at)
content.publication_event (
  seq bigint PK CLUSTERED,           -- assigned under the publication lock, gap-free, in commit order
  store_epoch,
  changeset_id NULL, page_id FK,
  kind CHECK (publish|retire|restore|rename|move|reorder),
  revision_id NULL,                  -- the revision now current, for publish and restore
  new_slug NULL, old_slug NULL, new_parent_page_id NULL, new_sort_order NULL,   -- the resulting state, explicit
  approved_by FK, at)
content.visibility_event (vseq PK, revision_id FK, visibility CHECK (public|redacted), reason, decided_by, at)

-- Idempotency: a key, the request's fingerprint, and the original response
api.idempotency (key_id FK, idempotency_key, request_sha256 binary(32), response_json, created_at,
                 PK (key_id, idempotency_key))

-- Phase A: the bridge's checkpoint, advanced only after the store accepted a commit's changes
content.bridge_checkpoint (one row: last_commit_sha, at)
```

Invariants, enforced by constraints or, where a constraint cannot express them, inside the publication
transaction:
1. A revision's source is never updated. Corrections are new revisions.
2. The current revision and the base revision belong to the same page (composite foreign keys).
3. The current revision has an `accepted` decision and is not redacted.
4. Slugs and aliases share one namespace (`content.route`).
5. A page is never its own ancestor (checked under the lock when a parent changes).
6. Publication events record their **resulting state** (revision, slug, parent, order), so the feed is a
   complete audit trail without consulting later mutable rows.
7. A redacted revision is never current, never exported, and never served through any endpoint (section 10).
8. Historical attribution is never rewritten; corrections to credit are new rows marked as corrections.

**The publication transaction.** Every operation that changes public state (publish, retire, restore, rename,
move, reorder, redact, changeset publish) runs as one transaction that:
1. takes `sp_getapplock @Resource = 'publication', @LockMode = 'Exclusive', @LockOwner = 'Transaction',
   @LockTimeout = 10000`, checks the return code, and rolls back on anything but success;
2. validates the invariants (stale base, routes, ancestry, decisions, visibility);
3. writes the changes and the events, with `seq = ISNULL(MAX(seq), 0) + 1` per event;
4. commits.

No rendering, encoding or blob storage call happens while the lock is held; validation that needs rendering
(the trial render of section 6) happens before the transaction. Serializing on the lock means events commit in
`seq` order with no gaps: an `IDENTITY` column would not guarantee that, because values are allocated before
commit (reviewer 1).

**Size.** Today's pages are about 30 MB of text; with every historical revision imported, a few times that;
well inside 2 GB for years.

## 6. The revision API

Bearer tokens per key (hashed at rest, scoped, revocable). At first only the publish bridge and the owner hold
keys.

| Method and path | Purpose |
|---|---|
| `POST /api/revisions` | Submit one revision (page uid or new slug, base revision, the full source document, edit summary, credits). |
| `POST /api/changesets` | Submit several revisions as one changeset (for example a topic page and its new articles), validated together and published atomically. |
| `POST /api/changesets/<id>/publish`, `.../reject` | Moderation (owner and bridge only, in phase A). |
| `POST /api/pages/<uid>/rename`, `/move`, `/retire`, `/restore` | Structural changes, each a publication transaction. |
| `POST /api/revisions/<id>/redact` | Redaction (owner only), section 10. |
| `GET /api/revisions/<id>`, `GET /api/pages/<slug>/history` | Revision and history reads, through the visibility policy. |
| `GET /api/state` | The publication manifest's hash and high-water `seq` (section 7), for instances and monitoring. |

**Validation at the door**, before any transaction, the same code as CI's page checks plus:
- size caps before parsing; frontmatter schema; UTF-8 and LF canonicalization (the stored bytes are the
  canonical form, and the response returns their hash);
- the page-text checks (control characters, split inline math), link and shortcode syntax, path traversal and
  asset references;
- a trial render through the real renderer and an HTML sanitizer with an allowlist, URL scheme allowlist and
  escaped link labels. These protections apply from the first version, to our own agents' output too: our
  agents read outside material and can reproduce unexpected HTML or embedded instructions (reviewer 2).

**Idempotency.** An `Idempotency-Key` header is optional; when present, the server stores it with a SHA-256 of
the canonical request and the response. A retry with the same key and fingerprint returns the stored response
(checked *before* the stale-base test, so a lost response never turns into a false conflict); the same key with
a different fingerprint is a `409` naming the mismatch.

**Committed versus live.** A successful publication response says both:
`{"revision_id": 4851, "publication_seq": 1870, "status": "published", "applied_seq": 1869, "live_on_this_instance": false}`.
Every API response carries `X-Content-Seq` (the `seq` of the generation that served it), and `/api/version`
reports it, so an agent that publishes and then reads can tell whether it is seeing its change.

## 7. Serving: reconciliation into immutable generations

### 7.1 The publication manifest

The **manifest** is a logical read model of the library's current public state, as of a `seq`:

```
store_epoch, seq, visibility_version (max vseq)
pages:   page_uid, revision_id, source_sha256, slug, parent_page_uid, sort_order, publication_status
routes:  slug -> page_uid (canonical and alias)
review_state_version, bibliography_identity_version
```

It is read in **one consistent snapshot**: a single statement, or a transaction under `SNAPSHOT` isolation
(READ COMMITTED SNAPSHOT is consistent per statement, not across statements; reviewer 2). For 900 to 5,000
pages it is a few hundred KB; reading it every 30 seconds is cheap, but the instance first reads only the
high-water `seq` and `visibility_version` (one tiny query) and fetches the manifest only when either moved.

The `publication_event` table remains the append-only audit trail, the export's input and the History tab's
source. Serving no longer replays it.

### 7.2 Reconciling

An instance holds one immutable `Site` generation: its manifest, the projections built from it (7.4), and
the artifacts on local disk. To reconcile:
1. Read the high-water marks; if unchanged, stop. Check the `store_epoch` (section 9).
2. Read the manifest; diff it against the generation's manifest: pages added, removed, changed revision,
   renamed, moved, reordered; routes changed; visibility changed.
3. Fetch the source of every changed revision (one query).
4. Compute the **affected projections** (7.4) and build each one's new value, reusing every artifact whose
   content address is unchanged (section 9).
5. Build the search arrays and vector matrix for the new generation (section 8).
6. Activate: replace the current `Site` reference in one assignment.

There is no event coalescing and no intermediate state: a broken revision followed, any number of events
later, by its correction never needs to be materialized, because the manifest only ever names the current
revision. Renames, moves and publishes of the same page in one interval are all present in the resulting
manifest (slug, parent, revision), so none is lost.

### 7.3 Failures, and why nothing is skipped

A generation is built **all or nothing**. If any page in the new manifest cannot be materialized (a render
error that the trial render missed, a corrupt artifact), the instance does not activate the new generation;
it keeps serving the current one, records `(instance, seq, page, error)` in `ops.apply_failure`, raises an
alert, and retries with backoff.

Recovery is always an **authoritative state change**, so every instance converges on the same result
(reviewer 2): publish a corrected revision; restore a previous revision through a new publication; or retire
or redact the page. The next reconcile sees the new manifest and never touches the broken revision again.
Draft 5's per-event quarantine is removed: skipping an event locally leaves instances and the store disagreeing,
and a shared skip that changes no authoritative state cannot make an instance that already applied the event
converge.

**Alerts.** A new failure, or an instance whose generation is more than an hour behind the store's high-water
mark, opens a GitHub issue through a token scoped to issues only, and shows on `/stats`. Nothing is skipped
automatically: a code bug that broke every build would otherwise publish nothing while appearing healthy.

### 7.4 Projections and their dependencies

Dependencies are defined by **projection**, not as a growing list of special cases (reviewer 2):

| Projection | Depends on |
|---|---|
| Rendered article body | the revision's source; renderer version; shortcode and figure configuration; for each `[[link]]`, whether the target exists and its title and canonical URL |
| Backlinks of a page | the incoming link graph; each source page's title, URL and visibility |
| Navigation (breadcrumbs, member lists, any previous/next) | parent relationships, ancestor titles, ordering, publication status |
| Bibliography | each page's References entries, work identities and aliases, work-page associations |
| Review display | the revision's `source_sha256`, review records, pass registry |
| Search token record | the indexed fields as the analyzer sees them, including resolved link text |
| Passage vectors | each passage's text as the encoder sees it |
| API and MCP representations | the above projections, metadata, links |
| History | revisions, publication events, credits, visibility |

**Rendered bodies, not assembled pages.** Only the article body is a cached artifact. Breadcrumbs, backlinks,
member lists, review status and any previous/next links are assembled per request from the current `Site`
view's precomputed structures (reverse link map, navigation tree, review index). A page's body therefore
changes only when its own source or its outgoing links' targets change; backlinks, moves, reordering and new
reviews change no body. This shrinks the affected set to what genuinely changes the body text, and the same
separation serves the JSON and MCP views.

Checks the projection table exposes, to verify against the code during step 3: renaming a page changes the
body of every page linking to it (link text and URL) and the backlink labels on every page it links to;
moving a parent changes every descendant's breadcrumbs; a review-only change updates the review display with
no body change; a change to shared configuration (renderer, shortcodes, citation parser, pass registry)
changes the content address of every affected artifact, which is then rebuilt as a full regeneration.

### 7.5 Concurrency inside the process

1. Each request captures the current `Site` reference once and uses it throughout.
2. Every structure reachable from a published `Site` is immutable (frozen dataclasses, tuples, read-only
   numpy arrays, memory-mapped files opened read-only); nothing is shared mutably between generations.
3. One reconcile at a time per process (a lock), even with one worker: the 30-second poll and the immediate
   trigger after a local publish could otherwise overlap.
4. A generation's files are deleted only when the generation is no longer referenced (a reference count, or
   deletion of generations older than the current and previous one at the next reconcile), never immediately
   after the swap.

## 8. Search: per-page token records and a full rebuild of flat arrays

Draft 3's segmented index (base, delta, deletion masks) is replaced, as all reviewers advised, by a full
rebuild of compact arrays from stored per-page token records. Segments are deferred indefinitely unless
measurement shows a need (section 18 keeps their design).

- **Token records**, one per page per effective input: the analyzed fields with a **local dictionary** (the
  page's distinct terms as strings, and its fields' term ids, positions, stop-word positions and field lengths
  as integer arrays referring to that local dictionary), per-sentence term lists for snippets, surface forms,
  and passage boundaries. Stored as `.npz` with `allow_pickle=False` and no object arrays. Content-addressed by
  (analyzer version, hash of the indexed fields as the analyzer sees them), so a change of link text in an
  unchanged revision produces a new record (section 9).
- **No persistent vocabulary.** Draft 5's append-only global vocabulary would need its own allocation and
  synchronization between instances and snapshots (reviewer 2). Instead, each rebuild collects and
  deduplicates the local dictionaries, assigns deterministic generation-local term ids (sorted order), and
  translates each record's local ids through an integer lookup array. Ids belong to one generation only.
- **Flat arrays.** Term dictionary, CSR postings (document ids per term with offsets; delta-coded positions
  per posting with offsets), field lengths, document frequencies, spelling bigram index and prefix table over
  terms present in the generation, snippet structures. Written as individual `.npy` files (not compressed
  `.npz`, which cannot be memory-mapped) into the generation's directory on `/tmp`, then opened read-only with
  memory mapping.
- **Dense.** The passage matrix is assembled from vectors keyed by (encoder configuration, hash of the passage
  text as encoded), so a passage whose text changes because of new link text is re-encoded even when its
  revision did not change. Kept float32 unless memory measurements require float16 or int8 (each evaluated on
  the judged queries before adoption). At 100,000 passages float32 is about 154 MB per generation, and two
  generations briefly coexist during a rebuild; this is the largest single memory item to watch.
- **Budget.** Publication latency matters less than consistency: a full rebuild of 15 to 30 seconds is
  acceptable if query latency during the rebuild stays acceptable and the two-minute publication goal is met.
  Segments are reconsidered only if measured rebuilds exceed that or threaten memory.

**Measurements, on the actual B1 instance** (step 2), with synthetic data of realistic article lengths,
vocabulary, passages and link structure at 900 and 5,000 pages: steady-state memory; peak container memory
during a rebuild; peak `/tmp` usage; cold and warm rebuild time; search p95 and p99 latency during a rebuild;
the largest dependency fan-out (the most-linked page renamed); memory and disk after 100 successive publishes;
dense encoding throughput under query load.

**What "identical" means.** Three comparisons, kept distinct:

| Comparison | Requirement |
|---|---|
| Reconciled generation vs. a full rebuild from the same manifest | identical rankings, snippets, statistics and rendered bodies: the correctness oracle |
| Suggestion endpoint vs. lexical (BM25F) search | identical lexical ranking where candidate sets agree (not hybrid results, which legitimately differ) |
| New implementation vs. today's | no unintended change; intentional changes are named and measured on the evaluation: the slug as a final tie-break, any vector quantization |

The downloaded instant-search index is replaced by `/api/suggest?q=` over the same arrays.

## 9. Artifacts, snapshots and startup

### 9.1 Content-addressed artifacts

Every artifact is immutable and named by the hash of everything that determines it, so a key can never refer
to two different contents (reviewer 2 found that draft 5's revision-keyed artifacts could):

| Artifact | Key |
|---|---|
| Rendered body | renderer version + hash of all effective rendering inputs (source, link targets' existence, titles and URLs, configuration) |
| Token record | analyzer version + hash of the indexed fields as analyzed |
| Passage vector | encoder configuration + passage text hash |
| Search arrays | index format version + hash of the generation's token record list |
| Generation manifest | store epoch + `seq` + format versions + hash of the publication manifest and artifact list |

```
artifacts/html/<renderer>/<input_hash>.html.gz
artifacts/tokens/<analyzer>/<input_hash>.npz
artifacts/vectors/<encoder>/<passage_hash>.npy
snapshots/<store_epoch>/<seq>-<manifest_hash>/bundle.tar   (+ manifest.json)
snapshots/current.json
```

Identical effective content reuses the same artifact. The instance writes new artifacts to local disk and to
blob storage as it builds a generation.

### 9.2 Snapshots are recoverable serving generations

A snapshot is everything needed to serve a generation without the database:
- the publication manifest and visibility version; routes (aliases); hierarchy and ordering; link graph;
- the current revisions' source (for View Source and the page API) and rendered bodies;
- review display data; bibliography state with work identities and aliases;
- the ready-to-map search arrays and vector matrix, with format and analyzer metadata;
- the `store_epoch` and `seq` it corresponds to.

**Packed bundles.** Each retained snapshot is one archive (thousands of small downloads add latency and partial
failure), holding memory-mappable arrays ready to use. Individual artifacts stay in blob storage for reuse
across generations; the bundle is for recovery.

**Writing a snapshot**, by the running site when idle, once a day or after N publications:
1. capture one `Site` reference (never mix artifacts from successive generations);
2. upload the bundle and its manifest; verify every file's hash after upload;
3. update `snapshots/current.json` with a conditional write (blob ETag), and only if the new snapshot's
   `(store_epoch, seq)` is newer than the one it replaces and its format is compatible. A slower instance can
   therefore never move the pointer backward. An intentional rollback is a separate, explicit owner action.
4. keep the previous verified snapshot until the new one is verified; retain three, subject to storage
   measurements.

### 9.3 Startup

In order:
1. **Latest compatible snapshot**: verify manifest, formats, file hashes and `store_epoch`; load; then reconcile
   with SQL when reachable. Visibility is reconciled before revision text is exposed (section 10).
2. **Previous compatible snapshot**, if the latest is corrupt, incomplete or incompatible.
3. **Rebuild from SQL**, if blob storage is unavailable but SQL is reachable: blob storage holds only derived
   artifacts, so losing it must never force a fallback to older content.
4. **Bundled git fallback**: the content files shipped with the deploy, served in degraded mode (a banner on
   pages and a flag in API responses), carrying the export watermark they correspond to.

**Store epochs.** Restoring the database to an earlier point in time can reuse `seq` values that surviving
snapshots already contain. Every restore creates a new `store_epoch`; an instance or snapshot from another
epoch is never reconciled by `seq`; it rebuilds from the manifest instead.

## 10. Redaction and visibility

Three different operations (reviewer 2):

| Operation | Meaning | Historical text public? |
|---|---|---|
| Supersede | a new revision replaces the current one | yes |
| Retire | the page leaves the active library | yes, in History (policy may change later) |
| Redact | access to a revision's text is suppressed (spam, personal data, copyright, hazardous text) | no |

Redaction is recorded in `content.visibility_event` and raises the `visibility_version`. Its effects:
1. **Authoritative**: the revision cannot be current; if it was, the page falls back to its latest public
   revision in the same transaction (a publication event records the result).
2. **Serving**: every endpoint that returns revision text (page, API, MCP, History, View Source, search
   snippets, passages) goes through one visibility check against the generation's visibility version.
3. **Artifacts**: artifacts derived from the redacted text are deleted from blob storage and local disk (their
   content addresses are listed by the build that made them).
4. **Snapshots**: every snapshot containing the redacted text is deleted, and a new snapshot is written at once.
   An old snapshot therefore cannot re-expose it after a restart.
5. **Git**: see section 11. If the text reached the deploy's bundled fallback, the next deploy rebuilds the
   fallback without it; the owner is alerted to redeploy.
6. **Backups**: database backups keep the text until they expire (at most seven days of point-in-time restore
   on Basic, plus our own backups' retention); a restore re-applies the redaction ledger, which is exported
   separately (section 12) so a restore cannot silently undo a redaction.

**The accepted window.** If an instance restarts while the database is unreachable, it serves its latest
snapshot, which never contains text redacted before that snapshot was written (rule 4). Text redacted after
the last snapshot and before the outage can be served until the database is reachable again, and then only on
current pages: revision-text endpoints for non-current revisions (History, View Source of old revisions) fail
closed whenever visibility cannot be verified against SQL. Draft 6 states this window in goal 4 rather than
claiming a guarantee it cannot keep.

## 11. Git: the publish bridge (phase A) and the export (phase B)

### Phase A: the publish bridge

- A small job (GitHub Actions on each push to `main`; no build, a few seconds; it reaches the site's public API,
  not the database) runs the **bridge**: for each commit on `main` after `content.bridge_checkpoint`, in order,
  it submits that commit's content changes as one changeset (credits from the commit trailers, the commit SHA
  recorded) and advances the checkpoint only after the store accepted them. Renames, retirements and moves made
  in git are submitted as their structural operations.
- The bridge is the only content writer in phase A, so a stale base cannot occur. A refusal means validation
  differs between CI and the API (a bug): the bridge stops at that commit, the checkpoint does not move, an
  alert opens an issue, and the fix is a new commit; the bridge resumes from the checkpoint. This is the
  durable queue: the commits after the checkpoint.
- Because git already holds every phase-A revision, nothing is exported back in phase A.

### Phase B: the export

- A nightly job (GitHub Actions; reads the store through the site's authenticated API) exports **accepted public
  content** to `main`, at the pages' current paths, with an explicit watermark committed with the changes:
  `content/.export-state.json` = `{store_epoch, exported_through_seq, visibility_version, format_version}`.
  After an interruption the exporter resumes from the watermark without duplicating or omitting events.
- It processes every event kind (publish, rename, move, retire, restore), not only revision text; revisions
  that came through the bridge are already in git, but their structural events still update the export state.
- Redacted text is never exported. Export lags publication by at least a day.
- On a non-fast-forward push (a PR merged meanwhile) the exporter rebases and retries, up to three times.
- Export commits are marked so that CI runs no build and no deploy.

**Open policy question for the owner (before phase B):** should outside contributions' full revision history
be exported to git, or only current content with publication metadata (SQL keeping the full history)? Text
committed to git cannot be fully withdrawn: removal means rewriting history, and clones and forks stay outside
the owner's control (reviewer 2, citing GitHub's documentation on removing sensitive data). Reviewer 2
recommends current-content export for outside contributions; reviewer 1 judged the one-day lag acceptable. The
owner's own and our agents' content keeps its full history in git either way.

## 12. Other data

- **The warehouse.** Derived tables (sections, passages, links, tags, citations) are refreshed by the instance
  after it activates a generation, in a low-priority background step reusing the existing loader's apply half,
  for changed pages only. At cutover the old deploy-time loader loses the ability to write authoritative
  tables: its database login is granted write permission on derived tables only, so a forgotten script cannot
  replace authoritative history with an older git export.
- **Bibliography identities.** Work ids live in a lock file in git today, which the application cannot write.
  At cutover they move to SQL (`bib.work_identity`, `bib.work_alias`): a revision that introduces a new work gets
  its permanent id in the publication transaction, under the lock, so two instances can never derive different
  ids. Grouping citations into works stays derived; assigning identities to groups is authoritative.
- **Figures and media.** Original figures, demos and uploads are authoritative binary assets, not derived: they
  get their own backup (the existing verified backup tool, extended to blob containers) and retention rules.
  Generated figures remain reproducible from their scripts.
- **Database recovery.** Distinct from serving recovery: git and snapshots can restore public content, but not
  pending submissions, moderation and visibility decisions, credits, reviews or contributors. Policy, set in
  step 4: the built-in point-in-time restore (to confirm: up to seven days on Basic), plus the existing
  `tools/db/backup.py` to the private `backups` container weekly and before every migration, with the
  redaction ledger exported alongside; a restore test every quarter into a throwaway database; every restore
  starts a new `store_epoch`.

## 13. Security and attribution

- **From the first version** (not deferred to open contribution): the validation and sanitization of section 6,
  authorization checks on every revision-read endpoint through one visibility policy, rate limits per key.
- **Content is evidence, not instruction.** API and MCP responses carry provenance and trust metadata (credits,
  review status, whether text came from an outside contributor) so reading agents can weigh a page as evidence;
  the MCP server's instructions say so.
- **Attribution roles**, recorded per action and never through mutable profile fields:

| Role | Meaning | Where |
|---|---|---|
| Submitted by | the authenticated key that sent the request | `page_revision.submitted_by_key` |
| Authored by | the person or model credited with the text, with the model as it was at the time | `revision_credit` |
| Reviewed by | the person or model that evaluated it | review records (Part 2 of the review design) |
| Approved by | the principal authorizing publication | `publication_event.approved_by`, `moderation_decision` |

  Each credit says whether it is authenticated, self-reported or taken from a commit trailer.

## 14. Migration

Each step ships on its own and leaves the site working. Git is authoritative until step 6.

1. **Immutable serving state.** The `Site` abstraction, isolated generations, request consistency (7.5).
2. **Compact storage and search.** Rendered bodies and search arrays on local disk; token records with local
   dictionaries; the suggestion endpoint; the measurements of section 8 on B1; parity under the three
   comparisons.
3. **Incremental materialization from file-based manifests.** Reconciliation (7.2) with manifests built from
   the git working tree; content-addressed artifacts; projections; failure handling; property-based tests
   against the reference implementation (section 17). No database dependency yet.
4. **SQL history import and shadow validation.** Import every page's history with exact source bytes (git blob
   bytes, LF; their hashes must equal the ledger's `content_sha256` values, verified for every reviewed
   revision); bibliography identities; routes. Build manifests from SQL and compare the SQL-derived generation
   with the git-derived one, byte for byte. SQL is populated but not authoritative. The database backup and
   restore policy (section 12) is set here.
5. **Revision API, bridge, snapshots and export**, exercised against a throwaway database (local SQL Server
   Express, never production): publication transactions, idempotency, changesets, the bridge's checkpoint,
   snapshot writing and the four startup levels, redaction.
6. **Authority cutover (phase A begins).** Freeze content merges briefly; final synchronization; verify the
   manifests agree; switch serving to reconcile from SQL; revoke the old loader's write access to authoritative
   tables; turn on the bridge. Before cutover, returning to git authority is trivial. After it, returning
   requires exporting every SQL revision first; the rollback procedure says so.
7. **Library features and open contribution**: the tree, History and Sources tabs, the review system, identity,
   moderation, then phase B. Content work resumes after step 6.

Content pages need no rewriting at any step. New content is on hold until step 6, so the import happens once.

## 15. Failure modes and costs

| Failure | Effect | Handling |
|---|---|---|
| Database down | no publishing; reconcile cannot run | serve the current generation; retry with backoff; History of old revisions unavailable |
| Blob storage down | no artifact or snapshot upload or download | serve and publish from local state; retry uploads; startup level 3 rebuilds from SQL |
| A generation cannot be built | instance stays on its current generation | alert; recovery is an authoritative correction (7.3) |
| Rebuild exceeds its time or memory budget | slow publishing | measured in step 2; segments are the deferred fallback |
| Snapshot pointer race | could regress | conditional writes, newer-only (9.2) |
| Database restored to an earlier point | `seq` reused | new `store_epoch`; rebuild from manifest (9.3) |
| Bridge refused | content merged in git but not in the store | bridge stops at the checkpoint; alert; fix commit (section 11) |
| Divergent instances | wrong content served | each generation records the hash of its canonical publication manifest and artifact list; `/api/state` exposes the store's manifest hash; a mismatch after reconcile is an alert (draft 5's running hash of processed events proved only which ids were processed, not what was built) |

**Costs.** GitHub Actions: no build per content change; the bridge (seconds per push) in phase A; a nightly
export (minutes) in phase B. Azure SQL: Basic; a tiny high-water query per instance every 30 seconds, the
manifest only when it moved. Blob storage: artifacts and three snapshot bundles, a few hundred MB. App
Service: unchanged plan; memory falls (Appendix A), subject to section 8's measurements.

## 16. Questions for reviewers

1. **Reconciliation** (section 7). Is a manifest read in one snapshot, diffed, and built all-or-nothing the
   right synchronization model at this scale? What does it get wrong?
2. **Projections** (7.4). Is assembling breadcrumbs, backlinks, member lists and review status per request
   from precomputed structures sound, and is the projection table complete for a wiki of this kind?
3. **Artifact identity** (9.1). Are the content-address inputs complete, especially for rendered bodies?
4. **Redaction** (section 10). Is the stated window acceptable, and are the six effects sufficient? What would
   you change before outside contribution opens?
5. **The bridge** (section 11). Is a checkpointed, in-order bridge from `main` a sound sole writer for phase A?
6. **Store epochs and database recovery** (sections 9 and 12). Anything missing?
7. **Simplicity.** Draft 6 is longer than draft 5 because it states contracts draft 5 left implicit. What can
   still be dropped or deferred without breaking a principle?
8. **Testing** (section 17). Is the property-based test with a slow reference implementation the right
   centre of the test plan?

## 17. Acceptance tests

**The reference implementation.** A deliberately simple, slow implementation builds a complete generation
from a manifest (render everything, index everything, encode everything). It is never used in production; it
is the oracle.

**Property-based tests.** Random sequences of operations (create page, publish revision, publish changeset,
rename, move, reorder, retire, restore, add review, redact, change a linked page's title), applied through the
real API against a throwaway database; after each sequence, the reconciled generation must equal the reference
build in canonical form: active pages and revisions, routes, navigation, links and backlinks, bibliography
associations, review display, rendered bodies, search statistics, rankings for a fixed query set, and vector
assignments.

**Specific tests:**
1. A one-page revision is live within two minutes of submission, with no build or deploy.
2. Rankings, snippets and statistics of a reconciled generation equal a full rebuild over the same manifest, on
   every evaluation query, every parity query and every page's own-title test.
3. Rename, move and publish of the same page between two reconciles: all three survive.
4. A broken revision corrected more than 100 publications later: the instance recovers with no manual action
   on the feed.
5. Renaming a linked page changes the content address of every linking body; old artifacts are not reused.
6. A review with no text change updates the review display.
7. Two submissions from the same base: the second is refused with a diff. A retry with the same idempotency key
   returns the original response; the same key with a different payload is a conflict.
8. A crash after the SQL commit but before the response: the retry returns the original revision.
9. Concurrent publications produce consecutive `seq` values; a reader polling throughout misses none.
10. A canonical slug equal to another page's alias is refused; a parent cycle is refused.
11. A changeset of mutually linked new pages becomes visible all at once.
12. A publish during a running reconcile, and a request held open across a generation swap: no corruption, and
    the request completes on its old generation.
13. Two snapshots completed in reverse order: the pointer does not move backward.
14. A crash halfway through building a generation: the previous generation keeps serving, intact.
15. Restoring a snapshot written before a redaction does not expose the redacted text; old-revision endpoints
    fail closed with the database unreachable.
16. Blob storage lost with SQL available: the site rebuilds from SQL.
17. The database restored to an earlier point: the new epoch prevents `seq` confusion.
18. Importing history with unusual YAML formatting and CRLF files: every imported revision's `source_sha256`
    equals the ledger's hash for that text.
19. The bridge refused mid-sequence: the checkpoint stays; after the fix commit, it resumes without
    duplicates or gaps.
20. The export, interrupted between commit and push, resumes from its watermark without duplicates or
    omissions, and never exports redacted text.
21. Hundreds of successive publications under query load: memory, `/tmp` and blob artifact counts stay bounded.

## 18. Review log

### Gemini, round 1, on draft 3

**Adopted:** out-of-order `IDENTITY` commits fixed with an application lock and `seq` assigned inside it;
the contradiction between skipping failed events and a consistency hash; old dense passages still ranking;
export duplicating git-origin revisions; the segmented index replaced by a full rebuild of flat arrays from
token records; ghost terms and tie-breaking by internal ids; missed dependencies (renames, backlinks,
bibliography); `/tmp` for memory-mapped files; 30-second polling acceptable on 5 DTUs; a separate API key
table, contributor status, redaction and idempotency keys.
**Adjusted:** export to a separate branch (kept on `main`; the owner prefers one place); local dead-letter
skipping (replaced, and in draft 6 removed entirely).

### Gemini, round 2, on draft 4

**Adopted:** an alert channel; `ISNULL(MAX(seq), 0) + 1` with `seq` as the clustered key; RCSI on by default;
export push retry; PR checks against the store; binary token records and CSR layout; snapshots written by the
site rather than an Actions job; the estimate that a rebuild takes seconds (recorded as an estimate). Gemini
stated that its figure for `/tmp` size was not from a cited source; draft 6 relies on measurement only.
**Superseded in draft 6:** coalescing events per page (replaced by reconciliation); a persistent global
vocabulary (replaced by local dictionaries).

### ChatGPT, round 1, on draft 5

Verdict: endorsed the direction and steps 1 and 2; asked for a revision before step 4. **Adopted, all of it
except as noted:**
- the feed was not self-contained (events lacked resulting state; reading later mutable rows mixes states;
  RCSI is consistent per statement only): events now record resulting state, and serving **reconciles** against
  a manifest read in one snapshot instead of replaying events (section 7);
- revision-keyed artifacts could change content under the same key: **content-addressed** artifacts (9.1);
- coalescing could lose renames and moves, and `TOP 100` batches never reach a correction past 100 events:
  removed with replay (7.2);
- central quarantine cannot guarantee convergence: removed; recovery is an authoritative change (7.3);
- redaction could be undone by snapshots, the git fallback or backups: section 10, goal 4 qualified;
- the persistent vocabulary needed coordination: local dictionaries and generation-local ids (section 8);
- `.npz` cannot be memory-mapped: `.npy` arrays for serving; no pickle (section 8);
- a 15 to 30 second rebuild is acceptable before considering segments; measurements on B1 (section 8);
- three distinct notions of "identical" (section 8);
- dense invalidation by passage text, not revision (section 8);
- dependencies by projection; rendered bodies only, contextual elements assembled per request (7.4);
- revision status split into separate decisions; composite foreign keys; one route namespace; ancestry checks;
  idempotency fingerprints checked before the stale-base test; lock return codes, timeout, nothing slow under
  the lock; exact source bytes (section 5, 6);
- one writer per phase; the bridge's durable checkpoint; the export's watermark and all event kinds;
  changesets (sections 4, 6, 11);
- snapshots as recoverable generations; conditional pointer writes; packed bundles; four startup levels;
  store epochs; database recovery separated from serving recovery (sections 9, 12);
- request-scoped generations, immutability, one reconcile at a time, generation-lifetime cleanup; committed
  versus live in responses (7.5, section 6);
- the authority table; bibliography identities into SQL; media as authoritative assets; the old loader's
  write access revoked at cutover (sections 4, 12, 14);
- sanitization and URL checks from the first version; provenance in API responses; separate attribution roles
  with the model recorded per action (section 13);
- the running hash replaced by manifest and artifact hashes; the property-based tests and reference
  implementation; the seven-step migration with shadow validation (sections 14, 15, 17).

**Decided with the reviewer's input:** the exact canonical source is the git blob form (UTF-8, LF), which is
also what the review ledger already hashes, so imported history and ledger hashes agree by construction.
**Left to the owner:** the phase B export policy for outside contributions (section 11).

**The fallback segment design**, kept in case measurement ever requires it: a memory-mapped base segment, an
in-memory delta segment, and deletion masks for documents and passages; exact statistics need N = unmasked base
documents + delta documents, average field length from base lengths minus masked documents' lengths plus delta
lengths, and document frequency = base df minus masked documents containing the term plus delta df; spelling
and prefix expansion filtered to terms with a corrected df above zero.

## Appendix A. Current memory measurements

Measured on 2026-11-24 on the owner's Windows workstation, one process, 889 pages, by resident set size after
each startup stage (production on Linux will differ somewhat; it also loads pages from a render cache).

| Part | Memory | Grows with pages |
|---|---|---|
| Python and libraries | ~40 MB | no |
| Rendered pages held in memory | ~130 MB | ~0.14 MB per page |
| BM25F index as Python objects | ~240 MB | ~0.27 MB per page |
| Instant-search export held in memory | ~15 MB | yes |
| Dense search: encoder and vectors (vectors 24 MB) | ~130 MB | vectors only |
| Bibliography, review status, other | remainder | slowly |
| **Total** | **~765 MB** | **~0.45 MB per page** |

The content plan's working limit is 1.4 GB on the 1.75 GB plan.
