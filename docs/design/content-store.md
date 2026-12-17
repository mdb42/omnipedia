# Content store: detailed design, draft 10 (Dec 2026)

**Status.** For review. Seven reviews so far: Gemini three times (drafts 3, 4 and 7), ChatGPT (draft 5),
Claude Fable 5.2 (draft 6), Claude Opus 5.5 (draft 8) and Codex (draft 9). The reviews are kept verbatim in
`docs/reviews/` (`*-content-store-review-*.md`), and section 18 records what each changed. Nothing here is built.

**What draft 10 changes.** Two owner decisions (2026-12-15) reshape it, both suggested by the Codex review:
- **The blob provider is a planned stopping point.** Publishing without a build while git stays the authority
  (step 4) meets the first goal. The site runs on it, and content development resumes on it, before anyone
  decides whether to move authority into SQL. SQL authority matters once people and agents outside git
  contribute; that phase (steps 5 to 8) is kept here as a sketch with its known open problems (section 5 and
  section 11), to be designed in full when outside contributions are near.
- **Measure before tying the end of the content hold to the search rewrite.** A measurement step on B1 decides
  whether reconciliation and the blob provider can run on today's search first, with the compact search rewrite
  after (section 14).

And the review's findings on steps 1 to 4: suppression is checked against every source a served generation drew
from, and its record is versioned and only grows; the manifest names every input the builder reads and is
written last; publishing orders manifests by git ancestry; content declares the code it needs and instances wait
for it; a code-only deploy rebuilds through a separate build identity; one conservative build digest replaces the
per-kind production versions; the builder has a memory budget and a watchdog; startup's raw-tree level is
dropped; test oracles are made consistent; the store's tables, when they come, get their own schema (option B).

It supersedes Part 1 of the former `content-store-and-review-design.md`; its Part 2, the review process, is
`docs/design/review-process.md`.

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
11. Git and the publishing job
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
3. **Reconciliation over replay, everywhere.** Serving instances and the publishing job (and, later, any bridge or export) each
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
2. **One way in for every contributor.** Through step 4 that way is git: our own agents, through pull requests.
   People with accounts and registered AI agents come with the SQL phase, if it is built.
3. **Every revision kept, attributed and reviewable.** History, review status and sources are shown per page;
   reviews are tied to the exact text reviewed.
4. **The current library keeps serving when the database or blob storage is down.** Qualified:
   - current pages, search and the read API serve from the last activated generation;
   - History (old revisions, read from the warehouse) may be unavailable during a database outage;
   - figures and media served from blob storage may be unavailable while it is down;
   - redaction is enforced by a suppression record that every startup path applies (section 10); the remaining
     window is stated there.
5. **Memory grows slowly with the library**, so the B1 plan holds thousands more pages.
6. **Search quality is unchanged by the move**, with intentional changes named and measured.
7. **Git remains the record** of the content (through step 4, its authority).
8. **New content can resume early**: as soon as publishing needs no build (migration step 4). The owner keeps the content hold until then (2026-12-14), so new pages are the first test of the
   new publishing path.

Non-goals: identity, moderation and open contribution themselves (each gets its own design); the review
process redesign; real-time collaborative editing; a WYSIWYG editor; multi-region hosting; anything designed for
millions of documents (no search cluster, message broker, distributed cache or event-sourcing framework).

## 3. Constraints

- **Hosting:** B1, 1 vCPU, 1.75 GB RAM, one gunicorn worker today. `/home` is a network share (Azure Files over
  SMB); `/tmp` is local to the container, wiped on restarts, deploys and host moves, and shared by all workers.
  Measured in step 0 (Appendix B): `/tmp` is the container's overlay disk, not tmpfs, with about 16 GB free.
  Its free space and filesystem type were to be measured before step 2 (`df -h /tmp`, `findmnt -T /tmp`): if it is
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

**Git stays the authority for the foreseeable future; SQL may become it later.** The seam that makes either path
gradual is the **manifest provider**: the component that tells serving instances the current state of the library
(section 7.1). It has three possible implementations:

| Provider | Authority | Publishing path | Arrives at |
|---|---|---|---|
| File | git | the deploy ships the working tree's manifest and sources | step 3 (today's behaviour, reconciled) |
| Blob | git | a no-build Actions job uploads the manifest and changed inputs to a private container; instances reconcile from it | step 4, **the planned stopping point** |
| SQL | SQL | an API and a bridge from git write the store; instances reconcile from it | later (steps 5 to 8), only if outside contributions call for it |

**Authority of each kind of data through step 4** (git is the authority for all content):

| Data | Authority |
|---|---|
| Page sources, frontmatter (including hierarchy), the page lock file (GUIDs, aliases) | git (`main`) |
| Review records | the ledger and pass registry in git |
| Bibliography work identities, aliases and overrides | the lock and overrides files in git |
| Search evaluation queries and judgments | files in git |
| Redactions | the suppression record (section 10): a versioned blob, mirrored by a file in git |
| Original figures, demos and uploads | binary assets in blob storage, with their own backups |
| Parsed citations, sections, passages, links, tags; the warehouse | derived |
| Rendered bodies, token records, arrays, vectors, bundles | derived |
| Publication failures, alerts, monitoring | operational |

History in this phase is git's: the History tab reads the warehouse's per-commit table (`content.page_revision`,
loaded from git), so nothing between two publications is lost from the record.

**If SQL becomes the authority later**, the earlier drafts' plan stands in outline: phase A, closed authoring, in
which a bridge carries `main` into SQL and git still holds everything; then phase B, open contribution, in which
SQL decides what is accepted and git receives an export. Section 5 sketches its tables and section 11 lists the
problems the Codex review found in its bridge, which a full design must solve first.

## 5. Data model

**Through step 4 there are no new SQL tables.** The authority is git; instances read manifests from blob
storage; the warehouse stays a derived copy, loaded after each deploy as today (and, from step 4, also after each
publication: section 12).

**The state.** Each manifest carries `(provider_incarnation, state_version)`:
- `state_version` increases by one with each published manifest (assigned by the publishing job with a
  conditional write; section 11);
- `provider_incarnation` is a random id written once when the provider's container is created, and replaced
  only by a deliberate recovery procedure (section 12); bundles and pointers from another incarnation are never
  promoted over the current one.

Instances compare the whole manifest digest for change and use the version only to order manifests and bundles.

### The SQL phase, sketched (steps 5 to 8; not designed in full)

Owner's decision on names (2026-12-15, option B in `docs/design/schema.md`): the store's tables live in their own
**`store` schema**, keyed by `page_uid`, and never share a table with the warehouse; the warehouse maps its rows to
the store's by uid, and can lag, fail or be rebuilt on its own. Sketch only:

```sql
store.state        (incarnation_id uniqueidentifier,  -- set by the recovery procedure, never derived
                    state_token uniqueidentifier,     -- NEWID() per change: detects change across restores
                    state_version bigint)             -- +1 per change under the lock: orders bundles
store.principal, store.api_key                        -- the bridge and the owner only, at first
store.page         (page_uid PK, current_revision_id, publication_status, parent_uid NULL, sort_order NULL)
store.route        (path PK, page_uid, kind CHECK (canonical|alias))   -- full paths, as the warehouse keeps
                                                                       -- old routes, so every prefix survives
store.revision     (revision_id PK, page_uid, source_gz, source_sha256, body_sha256, frontmatter_version,
                    UNIQUE (page_uid, source_sha256))  -- a text that returns reuses its revision
store.revision_author (revision_id, name_as_given, model_as_given NULL, attested)   -- who wrote the text
store.publication  (seq PK, page_uid, revision_id NULL, kind CHECK (publish|retire|restore|rename),
                    origin, submitted_by, base_revision_id NULL, decision, decided_by, credits, at)
                    -- one occurrence per publication: acceptance, credit and actor belong here, not to the text
store.git_commit_seen (commit_sha, page_uid, revision_id)   -- the bridge's per-commit import, idempotent
store.redaction    (source_sha256 PK, reason, decided_by, at, replicated_at NULL)
store.review       (review_id PK, page_uid, source_sha256, body_sha256, pass, kind, reviewer, match
                    CHECK (recorded|inferred|unknown), ...)   -- keeps the ledger's provenance distinctions
store.work_identity, store.work_alias                -- permanent bibliography ids, apart from bib.* (derived)
```

What the Codex review established for this phase, to be solved in its full design: acceptance belongs to a
publication occurrence, never to a reused text's origin; redaction falls back only to a previously published,
eligible revision, or retires the page; the incarnation id is explicit and the bridge's compare-and-swap includes
it; the warehouse's snapshot identity and its coordination with redaction need specifying, and its foreign keys
from `review.ledger` and `search.judgment` keep pointing at the per-commit table; `search.run*` joins the recovery
inventory; database space is budgeted for everything, not only compressed sources; and `meta.table_class` is a
classification, not a permission, so locking authoritative tables needs real grants.

## 6. The revision API

Not needed through step 4: content arrives by git, reviews by the ledger, and redaction by the owner's tool
(section 10). The SQL phase's API (changesets, structural operations, reviews, redactions, history reads) is
sketched in draft 9 and will be designed with that phase. Two parts carry over now:

**Validation at the door.** The publishing job (section 11) runs the same checks as CI's page checks before it
uploads anything: size caps before parsing; frontmatter schema, by frontmatter version (a historical text must
pass current validation before it can become current again); UTF-8 and LF canonicalization; control characters
and split inline math; link and shortcode syntax; path traversal and asset references; refusal of any source whose
`source_sha256` is in the suppression record; a trial render with an HTML sanitizer (allowlist), URL scheme
allowlist and escaped link labels.

**Committed versus live.** `/api/version` reports three identities (section 7.1): the content state the instance
serves, its build identity, and the digest of the generation serving the request; every content response carries
the generation digest as `X-Content-Generation`.

## 7. Serving: reconciliation with memoized keys

### 7.1 The manifest, and three identities

The **manifest** names every input the builder reads, so the builder is a pure function of the manifest, the
objects it names and the cache:

```
provider_incarnation, state_version, git_commit (the main tip it was made from), compatibility_version
pages:        page_uid, slug, source_sha256, publication_status
routes:       full path -> page_uid (canonical and alias)
reviews:      digest of the ledger and pass registry at that commit
bibliography: digest of the lock and overrides files
assets:       digest of the asset manifest (figure, demo and upload hashes)
suppression:  the suppression record's version
```

Every named object is stored content-addressed (by its SHA-256) in the provider's private container and verified
against its digest when fetched. The manifest is **written last**, after every object it names is uploaded and
verified, so no instance can read a manifest whose inputs are missing. Hierarchy is not listed: it is in each
page's frontmatter.

**Three identities**, never confused (Codex, finding 5):

| Identity | What it is | Changes when |
|---|---|---|
| Content state | the manifest digest | anything the manifest names changes |
| Build identity | one conservative digest of the code that builds artifacts (section 9.3) | a deploy changes that code |
| Generation digest | the hash of the artifacts actually served | either of the above, or a rebuild |

An instance reconciles when the newest content state **or** its own build identity differs from what its current
generation was built from. `/api/version` reports all three.

**Content declares the code it needs.** `compatibility_version` is a small integer in the repository, raised by
hand (and checked in CI) when content starts to use something older code cannot handle: a new shortcode, a new
frontmatter field, a new frontmatter version. An instance whose code supports a lower version does not activate
the manifest; it keeps serving, logs it, and reconciles again after the next deploy. This moves the "wait for
the code" check from the publisher to the instance, where it is checked at the moment of activation.

### 7.2 Reconciling

1. Read the suppression record; if its version is newer than the one applied, **apply suppression at once**
   (section 10), before anything else.
2. Read the manifest pointer (one small blob, by ETag). If neither the content state nor the build identity
   differs from the current generation's, stop.
3. If the manifest's `compatibility_version` is above this code's, stop (above).
4. Fetch the objects the instance does not have (by digest) and verify them.
5. Run the builder (section 9) on the manifest, the objects and the cache; it returns a new generation directory,
   or a failure.
6. Activate: open the generation, re-check the suppression record against it (section 10), and replace the
   current `Site` reference in one assignment.

On a failure, re-read the pointer first: if it moved during the build, start over rather than recording a failure
for a state that no longer exists. Otherwise keep serving the current generation, record `(instance, manifest
digest, build identity, page, error class)` in the application log (no page text, which may be redacted later),
and retry with backoff, except after a resource failure (memory or time, section 9.1): the same state and build
are not retried until either changes, and an alert is raised. Alerts go by email from an Azure Monitor alert on
the failure's log line (to be tested for delivery and cost before relying on it). A scheduled check also alerts on
**staleness**: when the instance's content state is more than an hour behind the newest manifest, or the newest
manifest is more than an hour behind `main` (section 11), whatever the reason, since a stalled path logs no
error. Recovery is always a change in git (a corrected page, a retirement) or a redaction; nothing is skipped
locally.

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

The builder is a **pure function** from (manifest, named objects, cache directory) to a generation directory, run as
a separate low-priority process. A separate process means:
- its memory returns to the operating system when it exits (an in-process rebuild in CPython tends to ratchet
  resident memory through fragmentation; reviewer 3);
- the same program is the CI deploy gate (9.3), the recovery path (9.4), and, with an empty cache, the oracle;
- it loads the MiniLM encoder (about 100 MB, a second copy beside the server's query encoder) only when a run has
  at least one passage key with no cached vector. Most reviews, retirements and body edits of one page need few
  new vectors; but a changed title changes resolved link text in every page that links to it, so a popular
  page's rename can invalidate many passages (Codex, finding 13).

**Memory and CPU.** Both processes share the container's memory limit and one vCPU, and lowering the builder's
priority does not reserve the CPU for the server. So:
- a **memory budget** for the builder, set from the step-0 measurements (section 14; Appendix B: 850 MB of
  resident memory to start, reviewed every 100 pages), enforced by a watchdog
  thread in the builder that aborts the run when its resident memory passes the budget, before the container's
  limit is near;
- the encoder runs in **bounded batches**, and numerical libraries are limited to one thread
  (`OMP_NUM_THREADS=1` and the onnxruntime session options);
- a run that fails for memory or time is a **resource failure**: not retried for the same content state and build
  identity, and alerted (7.2);
- as a last mitigation, the builder lowers its priority (`nice` 10) and writes `1000` to
  `/proc/self/oom_score_adj`, so the kernel prefers it as the victim. This influences the choice; it does not
  guarantee the server survives, which depends on the container's memory controller and App Service's
  supervisor. All of this is tested by deliberate exhaustion on a **disposable** app with the same plan and
  configuration, never on the serving site.

### 9.2 Bundles are the cache

A **bundle** is one archive holding a complete generation: the manifest; the named objects; rendered bodies; token
records; the passage-key index and vector matrix; the ready-to-map search arrays; bibliography, navigation,
link-graph and review data; per-artifact source provenance (section 10); and the three identities. There are no
per-artifact blob uploads to manage or garbage-collect: blob storage holds bundles only, and the local cache
directory is the unpacked current and previous bundle.

- **Pointers are per build identity**: `bundles/<build identity>/current.json`. A bundle built by one version of
  the code never replaces another's pointer, so a code-only deploy is never blocked by an equal content version,
  and an old deploy never moves the new code's pointer.
- **Writing**, by the running site after activating a generation, when idle, at most once an hour: upload the
  bundle; verify it; move its build identity's pointer with a conditional write (blob ETag), only if the new
  bundle's `state_version` is higher in the same `provider_incarnation`; keep the previous verified bundle until
  the new one is verified; retain three per build identity, and delete the bundles of build identities no longer
  deployed after a week.
- **Deterministic** where it can be: fixed timestamps and ordering in archives, so the same inputs and build
  give the same bytes on the same pinned environment. Vectors are compared within a tolerance (onnxruntime need
  not be byte-identical across machines), so bundle hashes are compared only between builds on one environment.

### 9.3 Code deploys

**One conservative build digest** (Codex, finding 14): a hash of everything under `app/` that the builder can
execute or read (the source, templates, KaTeX macros, the shortcode registry, the stop list, sanitizer
allowlists), the pinned dependency lock, the model files and the builder's configuration. Any change to any of
them is a new build identity, and every artifact is rebuilt from the previous bundle's reusable parts only where
their *format* is unchanged and their inputs are keyed. The per-revision extraction (links, References entries,
shortcodes, frontmatter) is keyed by `source_sha256` **and** the build identity, so a parser change can never
reuse an old extraction. Finer invalidation (per artifact kind) waits until measured rebuild times call for it.

- **Can this code serve this bundle?** A *format version* per artifact kind, changed only when a layout changes.
  A new deploy may serve an older build's bundle while its own builds, unless the deploy declares that older
  build **unsafe** (a `min_servable_build` setting, used for a sanitizer or security fix): then it serves only
  bundles of its own build.
- **The deploy gate.** The deploy job runs the builder in CI against the current manifest, starting from the
  current bundle, and fails the deploy if any current page cannot be built with the new code. On success it
  uploads the new bundle under the new build identity and ships it in the deploy package, so the new code starts
  from a bundle it produced and startup never builds.

### 9.4 Startup

Startup only loads; it never builds inside App Service's start time limit:
1. the newest bundle of this build identity in blob storage (verify digests, format, incarnation), then
   reconcile in the background;
2. the bundle shipped inside the deploy package (the gate's output, of this build identity);
3. a servable bundle of an older build (unless declared unsafe), with a rebuild in the background.

If none can be read, the site serves a small "temporarily unavailable" page and its diagnostic endpoints, and
alerts. Draft 9's fourth level (rendering from the raw git tree in the package) is dropped: it was a second
serving path for the rarest failure (Codex, section 4). Every level applies suppression before serving (section
10).

## 10. Redaction and visibility

| Operation | Meaning | Historical text public? |
|---|---|---|
| Supersede | a new text replaces the current one | yes, in History |
| Retire | the page leaves the active library | yes, in History |
| Redact | access to a text is suppressed (spam, personal data, copyright, hazardous text) | no |

**What a redaction guarantees, and what it does not.** It is keyed by the exact text (`source_sha256`): that text
cannot be served or republished. A copy with one changed character has another hash; finding substantive copies
is a human procedure (search the library and the warehouse for the offending material), not something the hash can
do.

**The suppression record** is a small, versioned list of redacted source hashes, with reasons kept elsewhere. It
only grows. Its home through step 4 is a blob, `visibility/suppressed.json`, written with conditional writes as a
**union** (read, add, write if the ETag is unchanged, else retry), so two redactions in quick succession can never
overwrite each other and the version only increases. The same list is mirrored in git
(`app/content/suppressed.json`; hashes only, no text), and the publishing job writes the union of the two, so
either copy restores the other.

**Redacting, through step 4** (the emergency procedure):
1. the owner runs `tools/redact.py <slug or hash> --reason ...`: it adds the hash to the blob record (the moment
   suppression takes effect everywhere), then commits the mirror and a fix commit that removes or replaces the
   text in `main`;
2. instances apply the new record on their next poll (within 30 seconds; the record is polled on its own, before
   the manifest);
3. the publishing job publishes the fix like any change; the next bundles omit the text;
4. the owner decides whether to rewrite git history (a force push, never done without the owner's explicit
   decision), covering tags such as `paper-submitted-2026-11-23` that keep old trees reachable.
The response of `tools/redact.py` says separately: recorded in the blob, mirrored in git, and applied by each
instance (from `/api/version`, which reports the applied suppression version).

**Applying suppression to a served generation** (Codex, finding 2). Hiding the redacted page is not enough: its
title is link text in other pages' bodies, its terms are in the search index and suggestions, its entries may be
in the bibliography. So each generation records **provenance**: for every artifact, the source hashes it drew from
(a body: its own source plus each linked page's source, whose title it used; token records and passages likewise;
the bibliography's entries by the page they came from). On a new suppression record, before any rebuild:
- every artifact whose provenance includes a suppressed hash is withheld: those pages are served as temporarily
  unavailable (a 503 with a notice), the redacted page itself as gone (410);
- search, suggestions, backlinks, tag and topic listings, browse and sitemap are served in a conservative mode
  (search off, listings without the affected pages) until a clean generation is active, at this size a matter of
  minutes;
- revision-text endpoints refuse the redacted hashes.
Then the builder makes a clean generation as usual. A failing build therefore cannot keep redacted text live,
though it can keep search off until fixed; suppression takes precedence over availability.

**Startup.** Every startup level reads the suppression record (from blob storage, else from the copy in the bundle
being loaded, else from the mirror in the deploy package) and applies it before serving. If the blob cannot be
read, the newest readable copy is used, and the remaining window is stated: text redacted after that copy was
written is suppressed only if the instance was running when the redaction happened. Old-revision endpoints fail
closed whenever the blob record could not be read.

**Caching.** Content responses are sent with `Cache-Control: no-cache` and an `ETag` derived from the generation
digest **and the applied suppression version**, so a revalidation after a redaction can never get a 304 for a
representation that should have disappeared. Only versioned static files keep long-lived immutable caching.

**Everything a redaction touches:** the text and every artifact whose provenance includes it (above); the
warehouse's derived rows (passages, sections, citations: deleted by the redaction tool through the warehouse's
loader, and a refresh never writes them back, because the loader refuses any page whose hash is in the suppression
record); title, summary and any slug or alias the text introduced (renamed or retired by the fix commit); the blob
provider's object container (the object is deleted once no retained bundle names it); older bundles (deleted once
a newer verified bundle exists, never before); the CC BY bulk download in the `datasets` container and article
snapshots in the `articles` container (regenerated without the text); application logs and alerts (which never
contain page text); git history and tags (the owner's decision, step 4 above).

## 11. Git and the publishing job

### The publishing job (step 4)

A small GitHub Actions job, with no build, publishes `main` to the blob provider. It runs after each push to
`main` and **also on a schedule** (every hour), so a run lost to cancellation or failure is made up without
another push:
1. check out the **current tip of `main`** (not the commit that triggered the run), with enough history to test
   ancestry;
2. read the current manifest pointer. If the current manifest's `git_commit` is the tip, stop (nothing to do).
   If it is a descendant of the tip (a newer run already published), stop. If it is **not an ancestor** of the
   tip, history was rewritten (or is missing from the checkout: fetch more and test again before concluding):
   stop and alert; the owner's runbook re-publishes from the new tip deliberately;
3. validate every changed page at the door (section 6), and check that `compatibility_version` was raised if the
   change needs it (CI checks this too);
4. upload every object the new manifest names that the container lacks (sources, the ledger and registry, the
   bibliography files, the asset manifest, the union suppression record), verify each, then write the manifest
   itself, and last move the pointer with a conditional write: `state_version + 1`, only if the pointer's ETag is
   the one read in step 2. On a conflict, start again from step 1.

Ordering is by git ancestry, so an older push that finishes late can never publish an older tree over a newer one
(Codex, finding 11). Runs share a concurrency group with `cancel-in-progress: false`, but correctness does not
depend on it: the compare-and-swap and the ancestry test make parallel or repeated runs safe, and the schedule
makes up lost ones. A validation refusal stops the job, opens a GitHub issue naming the page and the check (the job
has a token; instances do not), and the staleness alert (7.2) fires if it stays stopped; a fix commit always gets
past it, since the job publishes the tip.

**Code ordering.** The job does not need to know what is deployed: instances refuse manifests whose
`compatibility_version` their code does not support (7.1) and pick them up after the deploy.

**Rollback** is a revert commit in git, published like any change. Switching from the blob provider back to the
file provider (the deploy package's own tree) needs nothing kept in step, since both read the same git.

### The SQL phase's bridge and export (sketch)

Known requirements from the Codex review, for the full design: the bridge imports the range commit by commit
(`store.git_commit_seen`), so a page that goes A, B, A between two runs keeps B, and a ledger row reviewing B finds
it; publication occurrences, not reused texts, carry acceptance and credit; the bridge's compare-and-swap includes
the incarnation; after a history rewrite it reconciles the tree and repairs credit provenance before advancing
its checkpoint, never by resetting it blindly to HEAD; and the phase B export goes to its own branch or repository,
never over `main`, where it could overwrite a merged contribution SQL has not yet received.

## 12. Other data

- **The warehouse.** Through step 4 it stays a derived copy loaded from git. Today it loads after each deploy;
  from step 4 publications happen without deploys, so the publishing job also writes the loader's snapshot
  (`load.py --snapshot`, which needs git, available in the job) as one more named object, and one instance applies
  it in the background, as the startup load does now. Its derived rows never resurrect redacted text (section 10).
  Other readers of derived data, intake first (`docs/design/intake.md`), read passage vectors from the current
  bundle or the warehouse, keyed by encoder version, not from the running site.
- **Bibliography identities** stay files in git through step 4 (the lock and overrides), named in the manifest.
- **Figures and media.** Authoritative binary assets in blob storage, with their own backup and retention.
- **The blob provider's recovery.** Everything in its container is derived from git except the suppression
  record, which git mirrors. If the container is lost or corrupted: create a new one with a new
  `provider_incarnation`, restore the suppression record from the git mirror (union with any surviving copy),
  and run the publishing job. Instances refuse the new incarnation's bundles only until its first manifest is
  verified.

| Authoritative data | Second copy | Maximum loss |
|---|---|---|
| Content, reviews, bibliography files (git) | GitHub and every clone | none |
| Suppression record | its mirror in git; bundles' copies | the seconds between the blob write and the mirror commit, during which the record exists only in blob storage |
| Figures and media | blob backup container | since the last backup |
| Search evaluation records (`search.run*`, written by `tools/db/record_run.py`) | the weekly database backup | since the last backup |

- **Network.** The database firewall's "Allow Azure services" exception admits connections from any Azure
  subscription's outbound addresses, not only this app's (reviewer 3). Before SQL ever holds key hashes or
  authoritative content, evaluate managed-identity authentication and a private network path.

## 13. Security and attribution

- **From the first version:** the validation and sanitization of section 6; one visibility policy for every
  revision-read endpoint. Keys and rate limits per contributor come with the SQL phase.
- **KaTeX** renders in the browser, outside the server's sanitizer: keep `trust: false`, set `maxExpand` and
  `maxSize`, pin the version (already pinned with an integrity hash) and update it when advisories appear
  (reviewer 3 reports past expansion-limit bypasses).
- **Content is evidence, not instruction.** API and MCP responses carry provenance and trust metadata (credits,
  review status, outside contribution or not).
- **Attribution roles** per action (through step 4 from commit trailers and the ledger; the SQL phase stores them): submitted by (the key), authored by (person or model, with the model as it
  was at the time), reviewed by (review records), approved by (publication and moderation records). Each credit
  states whether it is authenticated, self-reported or taken from a commit trailer.

## 14. Migration

Each step ships on its own and leaves the site working.

0. **Measurements on B1: done 2026-12-16, results in Appendix B.** Run on the live app instead (owner: downtime
   acceptable), with a temporary probe since removed. Outcome: steps 3 and 4 may come before step 2. Planned:
   on a disposable app with the same plan and configuration where a test could disturb
   the site: `/tmp` free space and filesystem type; the cgroup's `memory.current`, `memory.stat` and
   `memory.events`; `oom_score_adj` and nice read back; process and thread limits; startup time to first request;
   and **today's search rebuilt in a subprocess while the server serves**: peak memory of both, and whether the
   result can be handed to the server without doubling its memory. This decides the order below.
1. **Immutable serving state.** The `Site` abstraction, generations, request consistency.
2. **The builder and compact search.** The builder program; token records with local dictionaries; flat arrays;
   bodies on disk; bibliography links as request-time placeholders; the suggestion endpoint; the section 8
   measurements; the identical-results comparisons.
3. **Reconciliation with the file provider.** On today's search (step 0), in four parts (2026-12-16): **3a** the
   manifest of the working tree and the three identities (`app/manifest.py`); **3b** the builder program, a separate
   process with the memory watchdog, writing a generation directory the server loads; **3c** the deploy gate,
   startup levels and background reconciliation; **3d** suppression with provenance. The builder (3b) does not yet
   rebuild the dense passage vectors: until step 4 does, a page added by a generation is ranked by BM25F alone
   in the hybrid. 3c with the file provider (`app/startup.py`): the deploy job's builder run is the gate and its
   output is the shipped generation (level 2 of 9.4, the only level until blob storage); startup loads it strictly;
   if it is refused, the site serves 503 and runs the builder in the background (the "temporarily unavailable" page
   of 9.4, with recovery). Content changes only by deploy until step 4, so there is no other reconciliation yet.
   3d (`app/suppression.py`): the record's git copy (`app/content/suppressed.json`), its version in the manifest
   (pages marked `redacted`), provenance per page in each generation, and section 10's serving rules (410, 503 with a
   notice, conservative mode for everything assembled from many pages; `no-cache` and ETags). Provenance covers
   every page whose title a page shows: links, backlinks, topic ancestors and members. The blob record, its 30-second poll,
   `tools/redact.py` and the warehouse loader's refusal come with step 4, where a redaction can arrive without a
   deploy; until then a redaction is a commit (the record, or the record and the fix together).
   Step 4, part 1 (2026-12-16): the tree abstraction (`app/tree.py`; builds and loads from any materialized tree,
   which uses its published manifest, checked page by page); the store layout, publisher and pointer
   compare-and-swap with ancestry (`app/blob_provider.py`, `tools/storage/publish.py`, `.github/workflows/publish.yml`);
   reconciliation in each worker (`app/reconcile.py`: poll, materialize, build in the builder process, activate;
   compatibility wait, backoff, resource-failure records, one build lock shared with startup's recovery). Manifest
   records are named by the hash of their bytes, which the pointer carries, so a materialized tree is verified file by
   file; a revert gets its own record. Reconciliation never goes backwards: the pointer carries the commit's
   first-parent depth and the deploy writes its own (`app/content/.commit-depth`), and a pointer behind either, or
   with an older suppression record, waits (status `behind`). Instances read with the site's managed identity (no
   secret); the publisher writes with a container SAS, and no error message can carry its URL. Review by Antigravity
   (`docs/reviews/2026-12-16-store-step4-review-antigravity.md`). Deploys for content-only changes stayed on through
   part 2 (`SKIP_PUBLISHED_CONTENT` in `tools/deploy_needed.py`), until the warehouse loaded per publication and
   the staleness check alerted when publication stops; they stopped after the publishing test (2026-12-17).
   Step 4, part 2a: the suppression record in the blob (`visibility/suppressed.json`, a union under conditional
   writes; the publisher publishes the union with the git mirror and restores either; the same commit is published
   again when only the record changed), read at startup before the first activation and every 30 seconds on its own
   thread; a suppression floor in `site.activate` (the cover of every record read or served, compared by hashes as
   well as versions) means no activation from any path serves under less, and a newer record applies to the active
   generation at once (`Site.replace`, no rebuild; a generation that cannot re-apply serves only fixed pages);
   `tools/redact.py` (records directly with a local SAS, else through the `redact` workflow, which holds it; mirrors
   in git; reasons kept locally; reports recorded, mirrored and applied separately); the staleness check, as an
   hourly GitHub Actions job that opens one issue per category unless one is open (GitHub emails the owner)
   instead of an Azure Monitor alert: it
   needs no Azure setup and costs nothing (delivery: checked on its first run). It covers publication behind main, the site
   behind the store (which also catches a builder's resource failure within the hour), an unapplied redaction and
   the SAS's expiry, re-reading transient states before they count. Review by Antigravity
   (`docs/reviews/2026-12-16-store-step4-part2a-review-antigravity.md`).
   Step 4, part 2b: dense vectors for published content. The builder writes each generation's `vectors.npz`,
   reusing the vector of every passage whose text (by hash, now kept in the deploy's vectors too) the previous
   generation or the deploy holds, and encoding only new or changed passages with the server's own encoder on one
   thread; a generation without them searches with BM25F alone. The passage cutting moved into `app/`
   (`app/passages.py`, `app/chunker.py`), so the builder can run it on the server and the evaluation uses the same
   code. The query encoder is shared between generations (one model in memory, one inference at a time). The
   dense step has its own budget inside the builder's (half the time left; room for the encoder under the memory
   budget): past it the generation gets BM25F alone, never a resource failure that would block its content state.
   Vectors are reused only from the deploy's and from a generation the same code built (the tokenizer is not in the
   recipe); the deploy's cache is keyed by `app/dense.py` too.
   Step 4, part 2c: the warehouse per publication. The publishing job writes the commit's warehouse snapshot
   (`tools/db/load.py --snapshot`) as one more object, named in the pointer by its hash; reconciliation hands it to
   the startup load's machinery (`warehouse_load.apply_published`), once per snapshot and suppression version, in
   one worker. With a store, the startup load is deferred to reconciliation, which hands over the newer by commit depth
   of the published snapshot and the deploy's (a tie goes to the published one), never an older one than it handed
   before, and only while the blob suppression record is known; one load runs at a time, and a failed one backs off
   (30 s, doubling to an hour). Loads are keyed by commit and parser version plus the suppression version, so a
   redaction loads the same commit again; the loader refuses the text of a page whose hash is suppressed: the
   snapshot leaves it out, and each load blanks the page row and deletes what an earlier load derived from that text
   (sections, passages, links, citations, tags, and works nothing else cites), whether the page is still in the
   source or a fix commit removed it. A publication whose snapshot could not be built keeps the commit's earlier
   one, and the next run adds the missing one (the job opens an issue meanwhile). Review by Antigravity
   (`docs/reviews/2026-12-16-store-step4-part2bc-review-antigravity.md`).
   Not yet: bundles (each instance builds; a single worker on B1 makes them unnecessary for now). Skipping deploys
   for content-only changes (`SKIP_PUBLISHED_CONTENT`) has been on since the publishing test with new pages (2026-12-17:
   IR unit 9's code and figures in #365, its pages alone in #366; publication 10 minutes, the site's build on App
   Service 12, the pages served 23 minutes after the merge while the fallback deploy took 44). Manifests from the working tree; memoized keys; the three
   identities; bundles; suppression with provenance; the deploy gate; startup levels; property-based tests
   (section 17).
4. **The blob provider: publishing without a build.** The publishing job; the suppression record and
   `tools/redact.py`; the warehouse snapshot per publication; staleness alerts. **Goal 1 is met here, and the
   content hold ends here**, with new pages as the first test of the path. **This is the planned stopping
   point** (owner, 2026-12-15): the site runs on it while content development resumes, and its publication
   latency, memory, reliability and upkeep are measured before anything further is decided.

   **If step 0 allows**, steps 3 and 4 come before step 2: reconciliation and the blob provider on today's search
   (rebuilt whole in the builder process and loaded by the server), and the compact search rewrite after, so the
   content hold does not wait for the hardest part. If today's search cannot be rebuilt and swapped within the
   memory budget, the order stays 1 to 4.
4a. **The one-library tree, in git** (owner, 2026-12-14). While git is the only authority: `topic:` becomes
   `parent:`; courses become collections and like collections merge; library threads become child pages; URLs move
   to `/library/<slug>` with permanent redirects; the "wiki" wording goes; CI checks one parent per page, no
   cycles, every page reaching a root, and an explicit order. It has its own short design and review, and a
   before-and-after report (uids, aliases, body hashes, review statuses, search results). Changing frontmatter
   changes every whole-file hash, so **review status must first learn to compare body hashes**: the ledger gains
   a `body_sha256` (backfilled from git for past rows where the reviewed text can be found, never upgrading an
   inferred match to an exact one), and a page whose body is unchanged since its review shows "reviewed;
   metadata changed since" instead of "changed since review" (Codex, finding 12). The warehouse's `type`,
   `topic_page_id`, `course` and staging columns follow the new frontmatter in the same change.
5. to 8. **The SQL phase**, only if outside contributions call for it (section 4): designed in full first, with
   the requirements in sections 5 and 11.

Apart from the tree migration (step 4a, in git), content pages need no rewriting at any step; the only other
content change is the bibliography placeholder, which is in rendering, not in the files.

## 15. Failure modes and costs

| Failure | Effect | Handling |
|---|---|---|
| Database down | the warehouse and History unavailable | serve the current generation; publishing is unaffected (it needs blob storage only) |
| Blob storage down | no publishing; no bundle upload or download | serve the current generation; startup from the deploy package's bundle; suppression from the newest readable copy (section 10) |
| A generation cannot be built | instance stays on its current generation | re-read the pointer; alert; recovery is a change in git |
| A deploy's code cannot build a current page | caught before deploy | the deploy gate fails the deploy |
| Builder exceeds time or memory | slow publishing | separate process, measured; segments deferred |
| Bundle pointer race | could regress | conditional, newer-only writes |
| Provider container lost | no manifests or bundles in blob | recovery from git with a new incarnation (section 12) |
| Publishing job refused | content in `main` not published | issue opened; a fix commit publishes past it; staleness alert |
| A late, older publishing run | could publish an older tree | ordering by git ancestry; conditional pointer write |
| Content ahead of its code | an instance cannot build the manifest | `compatibility_version`: the instance waits for the deploy |
| History rewritten | the manifest's commit is not an ancestor of `main` | the job stops and alerts; the owner re-publishes deliberately |
| Builder over its memory budget | slow or failed publication | the watchdog aborts the build; no retry for the same state and build; alert |
| A path stalls silently | content stops updating | staleness alerts on the gaps between `main`, the manifest and each instance |
| Divergent instances | wrong content served | the three identities are reported in `/api/version`; instances on the same content state and build identity must report the same generation digest; a mismatch is an alert |

**Costs.** GitHub Actions: no build per content change; the publishing job (seconds to a minute per push, plus
the hourly scheduled run, which usually finds nothing to do); the deploy gate reuses the previous bundle, so it
encodes only new passages. Blob storage: polls of the pointer and the suppression record every 30 seconds per
instance (two small reads), three bundles per deployed build identity, content-addressed objects. Azure SQL:
unchanged (the warehouse). App Service: unchanged
plan; memory falls (Appendix A).

## 16. Questions for reviewers

Draft 9's questions were answered by the Codex review; its answers are recorded in section 18. For draft 10:

1. **Provenance-based suppression** (section 10): is recording, per artifact, the source hashes it drew from
   enough to withhold every derived trace of a redacted text, including search statistics (document frequencies
   still count the redacted page until a clean generation)?
2. **The suppression record** (section 10): is a union-only blob with a git mirror, and the stated window, sound?
3. **Ordering by ancestry** (section 11): any sequence of pushes, force pushes, cancelled runs and shallow
   checkouts where the publishing job publishes an older tree, or never publishes?
4. **`compatibility_version`** (7.1): is a hand-raised integer, checked in CI, enough for content that needs
   newer code, or does it need to be derived?
5. **Pointers per build identity** (9.2): does this fully solve the code-only deploy, including an instance that
   runs old code during a deploy's restart?
6. **The interim order** (step 0 and step 4): is reconciliation on today's Python-object search, rebuilt in a
   subprocess, practical, and how should the result reach the server without doubling memory?
7. **Body-hash review status** (step 4a): what should the status say when only metadata changed, and which review
   kinds should carry over?
8. **Simplicity**: with SQL deferred, what else in steps 1 to 4 is more than the site needs?

## 17. Tests

**Oracles, each compared on what it can decide** (Codex, finding 15):
- **Authority content and public projections:** the builder with an empty cache. A reconciled generation must
  equal it in canonical form: identical bodies, token records, arrays, statistics and rankings; vectors equal by
  key within a tolerance.
- **Search behaviour:** today's Python-object search, kept as an independent ranking oracle until the new search
  has replaced it for a release.
- **Archive bytes:** two builds of the same inputs on one pinned environment are byte-identical; across
  environments only canonical forms are compared.
- **Providers:** the file and blob providers on the same commit produce the same canonical generation, compared
  after excluding transport and incarnation metadata.
- Two instances on different build identities may differ; instances on the same content state and build identity
  must report the same generation digest.

**Property-based tests.** Random sequences of operations through git (create, edit, revert, rename, retire a page;
change a parent or an order in frontmatter; add a ledger row; change a linked page's title; merge two bibliography
works in the overrides; raise `compatibility_version`; redact), published through the real publishing job against
a throwaway container, interleaved with **faults**: kill the builder mid-run, run two publishing jobs out of order,
cancel a run, force-push, deploy new code mid-reconcile, restart an instance from an older bundle, lose the
container. After each sequence, the reconciled generation equals the empty-cache build of the tip, and no
suppressed hash is reachable from any served response.

**Specific tests:**
1. A one-page change is live within two minutes of its push, with no build or deploy.
2. Rankings and snippets equal the oracle on every evaluation, parity and title query.
3. A broken page corrected any number of pushes later: the instance recovers with no manual action.
4. Renaming a linked page changes the keys of every linking body; a work merge changes no body (bibliography
   links are placeholders).
5. A ledger row with no text change updates the review display (the manifest's review digest changes).
6. A move made in frontmatter updates navigation and the stored source together.
7. A redaction takes effect before a rebuild, including while the builder is failing, and survives a restart at
   every startup level; republishing the same text is refused at the door.
8. A deploy whose new renderer cannot build a current page fails the deploy gate.
9. A new deploy with a changed analyzer serves the previous build's bundle and activates its own build within the
   start limit, never building at startup.
10. Two bundles completed in reverse order: the pointer does not move backward; deletion never leaves no bundle.
11. Hundreds of successive publications under query load: server memory flat, builder memory returned, `/tmp` and
    bundle counts bounded.
12. A page whose text goes A, B, A in one push range: through step 4 the served state is A and the warehouse's
    per-commit history holds all three commits.
13. A silent stall (the publishing job disabled): the staleness alert fires within the hour.
14. Losing the provider's container: recovery from git and the suppression mirror, with a new incarnation, and no
    redacted text served at any point.
15. Importing history with unusual YAML and CRLF files (SQL phase, later): every imported hash equals its ledger
    hash.
16. A change to any file under `app/` changes the build identity; a warm build after a parser change re-extracts
    every page (the extraction key includes the build identity) and equals the empty-cache build.
17. A code-only deploy activates its own build for the same content state; a deploy declaring an older build
    unsafe never serves that build's bundles.
18. On a disposable B1 app: the builder's memory watchdog aborts before the container's limit; `oom_score_adj` and
    nice read back as set; deliberate exhaustion under query load, with the outcome recorded.
19. Redacting a page whose title other pages use as link text: those bodies, snippets, suggestions and listings
    are withheld before any rebuild, including while the builder is failing and while an older build is running;
    a revalidation after the redaction never gets a 304.
20. Two redactions in quick succession, their blob writes racing: the record holds both; the git mirror and the
    blob restore each other.
21. Publishing runs that finish out of order, are cancelled, or start after a force push: no older tree is ever
    published; a lost run is made up by the schedule; a rewrite stops the job.
22. A manifest with a higher `compatibility_version` than the deployed code: instances keep serving the previous
    generation and activate it after the deploy.
23. The tree migration on a copy of the repository: every page keeps its uid and review status ("metadata changed
    since" where the body is unchanged); every old URL redirects; search results agree with the before-report
    except named changes.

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

*Draft 10 replaced several of these after the Codex review:* `content.page_state`, `content.event_credit`, the
derived epoch and the bridge's code wait.

**Decided by the owner rather than adopted:** the content hold stays until step 4 (the review asked whether it
was about cost or memory; the owner wants new pages to be the first test of the new publishing path).
**Not adopted yet:** an interim content-only CI path (moot once step 4 publishes without a build).

### Codex (draft 9)
Review: `docs/reviews/2026-12-15-content-store-review-codex.md`. Verdict: approve the direction and steps 1 to 3;
not the SQL cutover as designed. Checked against the DDL before adopting: `content.page` requires the warehouse's
descriptive columns and load ids on every insert (0002), so draft 9's shared identity insert could not work.

**Owner's decisions on its suggestions (2026-12-15):** the blob provider is a planned stopping point, and the SQL
phase is designed in full only when outside contributions are near (sections 4, 14); a measurement step decides
whether the content hold can end before the compact search rewrite (step 0); the store's tables, when they come,
get their own `store` schema (option B; section 5).

**Adopted:**
- redaction: a versioned, union-only suppression record with a git mirror and a stated window; suppression by
  provenance across every artifact that drew from a redacted text; conservative search and listings until a clean
  generation; the suppression version in the `ETag`; the hash guarantee stated honestly (section 10);
- a code-only deploy: content state, build identity and generation digest kept apart; pointers per build
  identity; older builds can be declared unsafe (7.1, 9.2, 9.3);
- the code wait moved to the instance, as a `compatibility_version` that content declares (7.1);
- a complete manifest naming every input, objects verified by digest, the manifest written last (7.1);
- step 4's own protocol: ordering by git ancestry, the current tip, a scheduled run, an ancestry stop on
  rewritten history, staleness alerts (7.2, section 11);
- one conservative build digest, the extraction keyed by it (9.3);
- builder memory: a budget, a watchdog, bounded batches, one thread, no retry after a resource failure, exhaustion
  tests on a disposable app; the encoder claim corrected (9.1);
- startup's raw-tree level dropped (9.4);
- the tree migration: review status by body hash first, provenance of inferred matches kept, a before-and-after
  report, the warehouse's columns in the same change; the "no rewriting" claim corrected (step 4a);
- test oracles made consistent with what each can decide (section 17);
- for the SQL phase, recorded as requirements: occurrences carry acceptance and credit; explicit incarnation ids
  with the token kept; per-commit import; bibliography identities in their own tables; full routes; warehouse
  coordination and foreign keys; real grants; space for everything; an export branch (sections 5, 11).

**Answered differently:** the review proposed the bridge check compatibility at submission; with SQL deferred, the
check sits at the instance instead, where activation happens (7.1).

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

## Appendix B. Step 0 measurements on B1 (2026-12-16)

Measured on the live app (889 pages, commit 84f6ef99) with a temporary probe (`app/step0.py`, PR #351, removed
afterwards). The child process stood in for the builder: it imported only `app.wiki`, `app.search` and
`app.render_cache`, lowered its priority and set `oom_score_adj` to 1000, built today's search index and wrote it as
a search cache to `/tmp`.

**The container.**
- cgroup v1 with no memory limit (`memory.limit_in_bytes` effectively unlimited), `pids.max` unlimited, 1 CPU. The
  ceiling is the B1 machine's 1.75 GB, and the machine has swap: idle server pages were swapped out under pressure.
- `/tmp`: the container's overlay filesystem on disk (not tmpfs), about 16 GB free of 35 GB. Memory-mapped files
  there do save memory. `/home`: the CIFS network share, about 10 GB.
- A child can set `nice` and `oom_score_adj` 1000 and both read back (the server runs at nice 9 or so: the child read
  back 19 after `nice(10)`; the server's own `oom_score_adj` is 1).
- Gunicorn: one worker, `--timeout 600`. The app finished importing 37 s into the worker's life.

**The server.** 610 to 660 MB resident after startup (high-water mark up to 860 MB), container 680 to 785 MB.

**Rebuild in a child while serving** (two runs):

| | Pages from the render cache | All pages re-rendered |
|---|---|---|
| Wall time | 450 s | 461 s |
| Pages / index / write | 24 s / 334 s / 84 s | 164 s / 222 s / 67 s |
| Child peak resident | 643 MB | 719 MB |
| Container peak | 973 MB | 909 MB |
| Server resident before → after | 659 → 213 MB (swapped out) | 582 → 111 MB (swapped out) |
| Server search latency meanwhile | median 149 ms, max 4.3 s | median 89 ms, max 1.4 s |

The index build is about 20 times slower than on the owner's workstation (14 s): one shared vCPU at the lowest
priority. The written search cache is 31.6 MB.

**Handoff** (the child's index loaded beside the live one, then dropped): the load took 10 s and added about 275 MB
(351 → 626 MB). After dropping it, 153 MB stayed resident; `malloc_trim(0)` returned all but about 64 MB.

**Exhaustion** (a child at `oom_score_adj` 1000 and nice 10 allocating 50 MB at a time, cap 4 GB): **the server did
not survive.** The site was unreachable for about 3 minutes and came back as a new process; the cgroup recorded no
OOM kill, so the restart came from outside the container's own controls (the machine's OOM killer or App Service's
health check). `oom_score_adj` does not protect the server here.

**Conclusions.**
1. Today's search can be rebuilt in a separate process and handed over within B1's memory: steps 3 and 4 may come
   before step 2 (section 14), so the content hold need not wait for the compact search rewrite.
2. The builder's watchdog is the only real guard: budget 850 MB of builder resident memory to start (the full
   re-render peaked at 719 MB), checked every 100 pages; a breach aborts the run as a resource failure.
3. The builder must exit before the server loads its result (a handoff adds about 275 MB), and the server should call
   `malloc_trim(0)` after dropping an old index.
4. A publication costs about 8 minutes of builder time on B1 today; the hourly publishing job has room. Search
   latency rises while it runs (swapped server pages), within the "consistency over latency" constraint (section 3).
