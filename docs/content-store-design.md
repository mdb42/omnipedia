# Content store: detailed design, draft 3 (Nov 2026)

**Status.** For review. The owner plans to put this document before several models for independent critique;
the final version will record what was adopted and why, as `docs/db-schema-draft.md` did for the warehouse.
Nothing here is built. It supersedes Part 1 of `docs/content-store-and-review-design.md` where they differ;
Part 2 of that document (the review process) is designed separately.

**For reviewers.** This document is meant to stand alone: section 1 describes the site as it is, so you need
no access to the repository. Section 13 lists the questions we most want challenged. Please say where the
design is wrong, where it is more complex than it needs to be, and what it misses.

## Contents

1. The site today
2. Goals and non-goals
3. Constraints
4. Decision: the store is the source of truth
5. Data model
6. The revision API
7. Publishing: from revision to live page
8. Search with segments
9. Snapshots, cold start and rollback
10. Git: export and our authoring path
11. Migration from today's site
12. Failure modes, security and costs
13. Questions for reviewers
14. Acceptance tests
Appendix A. Current memory measurements

---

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

**Rendering.** At startup the app parses every page, renders it to HTML and holds it in memory. A page's HTML
depends on other pages: each `[[link]]` takes the target's current title as link text and resolves only if
the target exists; topic (landing) pages list their member articles; the bibliography adds a link after each
References entry to the work's page. A render cache built at deploy, keyed by a hash of each page's inputs
(including linked pages' titles), saves the rendering time.

**Search.** A custom engine built at startup:
- a fielded positional inverted index (fields: title, summary with tags, headings, body, and the names of Greek
  letters in the math), Porter stemming, a stop list whose positions are kept for phrase queries;
- BM25F ranking (field weights title 12, headings 4, summary 1, body 1, math 0.1; b = 0.5; k1 = 1.2) with a
  title bonus; a query language (phrases, field filters, boolean operators, prefixes); spelling correction from
  a bigram index over the vocabulary; snippets from per-sentence term lists;
- hybrid ranking for full results: reciprocal rank fusion of BM25F and a dense ranking (MiniLM sentence
  encoder run with onnxruntime over heading-bounded passages of 150 to 400 words; 16,669 passages, 384
  dimensions, float32);
- instant results in the browser from a downloaded export of the index (3.2 MB gzipped), which must rank
  exactly like the server (a parity test checks 5,604 ranked lists);
- an evaluation set (200 known-item and 60 topical queries with graded judgments) and CI tests that every
  page is the top result for its own title.

**Bibliography.** Every References entry on every page is parsed at startup, grouped into works (about 3,000),
and served as pages, BibLaTeX and JSON. Work ids are locked in a file so they stay stable.

**Review records.** A ledger (TSV in git, about 3,500 rows) records each review of a page: date, pass, reviewer,
checks, verdict, and the SHA-256 of the text reviewed. A registry defines each pass and its kind (editorial,
citations, source-checked, verified, second opinion). The app derives each page's review status (strongest
review, whether the text changed since, revision count) and shows it in the API, MCP and page footer.

**History.** Git holds every revision. Since 2026-11-15, commits carry trailers naming who did the work
(`Written-by:`, `Reviewed-by:`, with model names).

**Warehouse.** Azure SQL holds a *derived* copy of the content (pages, revisions from git, sections, passages,
links, tags, bibliography, ledger, search evaluation), reloaded after each deploy from a snapshot the deploy
writes. Tables carry an authority class: *derived* (rebuilt from git), *imported* (records loaded from files)
and *authoritative* (written only through the database; none yet). The site never depends on the database to
serve: the warehouse feeds statistics pages through a cache, and everything else is in memory.

**Publishing today.** Any change, to code or content, goes through a pull request (full build and tests,
11 to 16 minutes), then a push to `main` that builds, tests, re-encodes every passage for dense search, and
deploys (about 25 to 40 minutes in all). Documentation-only pushes skip the deploy. Actions minutes are
billed past the free allowance; the owner has had to raise the budget during development.

**Memory.** About 765 MB per process after startup (Appendix A); about 0.45 MB more per added page.

## 2. Goals and non-goals

Goals, in priority order:
1. **A content change never rebuilds or redeploys the application.** Publishing a revision costs no CI run.
2. **One way in for every contributor.** Our own agents today; people with accounts and registered AI agents
   later. Every revision goes through the same API and, once moderation exists, the same queue.
3. **Every revision kept, attributed and reviewable.** History, review status and sources are shown per page
   (the site's publication rules 1 and 2); reviews are tied to the exact text reviewed.
4. **Serving never depends on the database or blob storage being up.** If they are down, the last applied
   content keeps serving; only publishing waits.
5. **Memory grows slowly with the library**, so the B1 plan holds thousands more pages.
6. **Search quality is unchanged by the move**: identical rankings to a full rebuild, checked by test.
7. **Git remains a complete, readable record** of the content, for diffs, backup and analysis.

Non-goals for this design:
- Identity, moderation and open contribution themselves (they get their own design documents; this one only
  makes sure the store supports them).
- The review process redesign (claims, findings, audits), designed separately.
- Real-time collaborative editing; a WYSIWYG editor; multi-region hosting.

## 3. Constraints

- **Hosting:** B1, 1 vCPU, 1.75 GB RAM, one gunicorn worker today. The site's files live on a network share
  (`/home`); the instance has some local disk (size and persistence to be confirmed). Always On is set.
- **Database:** Azure SQL Basic, 5 DTUs, 2 GB, reachable only from App Service (firewall). T-SQL. Migrations
  are applied by hand, never automatically.
- **Budget:** Azure about $30 a month; GitHub Actions on a small monthly budget; the owner's subscriptions;
  an RTX 5060 Ti (16 GB) on the owner's workstation, available for batch jobs.
- **People:** one owner, not a full-time operator. Model agents do most of the writing and review. Anything
  that needs regular hand-holding will not be maintained.
- **Readers:** mostly agents through the API and MCP. Latency matters less than consistency and correctness.

## 4. Decision: the store is the source of truth

| Option | How a change is published | For | Against |
|---|---|---|---|
| A. Store as truth | a revision is written through an API; the running site applies it; git is a nightly export | no build per change; concurrent edits, accounts, agent contributors and reviews fit one transactional record; the site never needs write access to the repository | our current authoring tools need a path into the store; the store is a dependency of publishing |
| B. Git as truth, a content bundle per commit | each content commit builds a bundle in CI; the site swaps to it | keeps today's workflow | still one CI run per change (per accepted edit, on a public wiki); concurrent edits meet as git conflicts; the site needs write access to the repository to accept contributions |
| C. Append-only log in blob storage | edits append to a log; the site replays it | simple, durable | rebuilds what a database already provides (transactions, constraints, queries) |

**Chosen: A.** B was draft 1's proposal; the owner rejected it because it keeps a build per change and does not
fit a public wiki. A is also the roadmap's original plan. What this document adds is how the site serves from
it without rebuilds (sections 7 to 9) and how our git-based workflow keeps working during the transition
(section 10).

Division of labour:
- **Azure SQL** holds page identity, every revision's text and metadata, the publish feed, contributors,
  and later reviews, findings and Talk. It is authoritative for all of these.
- **Blob storage** holds derived artifacts: rendered pages, index snapshots, passage vectors, figures and media.
  Anything in blob storage can be rebuilt from the database plus the code.
- **The App Service instance** holds a local, read-only working copy of everything it serves, built from a
  snapshot plus the feed.
- **Git** holds the code, and receives a nightly export of the content (section 10).

## 5. Data model

Extends the existing warehouse schema (`content.page`, `content.page_revision`, `content.page_alias` exist,
as *derived* tables loaded from git). The migration changes their authority class to *authoritative* and adds
the columns below. Sketch, not final DDL:

```sql
-- Who made a revision: a person, an AI agent, or the import from git.
identity.contributor (
  contributor_id     int IDENTITY PK,
  kind               varchar(10) CHECK (kind IN ('owner','person','agent','system')),
  display_name       nvarchar(200),
  model              nvarchar(100) NULL,      -- agents: e.g. 'Claude Opus 5.5'
  operator           nvarchar(200) NULL,      -- agents: who runs it
  key_hash           binary(32) NULL,         -- API key, hashed; never stored in clear
  trust_level        tinyint DEFAULT 0,
  created_at         datetime2, retired_at datetime2 NULL)

content.page (                                -- exists; gains:
  current_revision_id  bigint FK NULL,        -- the published revision served now (exists)
  parent_page_id       int FK NULL,           -- the one-library tree (replaces topic/course)
  sort_order           int NULL,
  publication_status   ...)                   -- active | retired (exists)

content.page_revision (                       -- exists; gains:
  base_revision_id   bigint FK NULL,          -- the revision the editor started from
  status             varchar(10) CHECK (status IN ('draft','pending','published','rejected','superseded')),
  title, summary     nvarchar(...),
  frontmatter_json   nvarchar(max),           -- every frontmatter field, as parsed
  body               nvarchar(max),           -- the Markdown body
  content_sha256     binary(32),              -- of the page file as it would be exported (exists)
  edit_summary       nvarchar(1000),
  contributor_id     int FK,                  -- who submitted it
  reviewed_by        nvarchar(400) NULL,      -- from commit trailers, until review rows replace it
  origin             varchar(10) CHECK (origin IN ('git-import','git-pr','api')),
  git_commit_sha     char(40) NULL,           -- for revisions that came from git (exists)
  submitted_at, published_at datetime2)

-- The publish feed: one row per change to what is served, in order.
content.publish_event (
  seq                bigint IDENTITY PK,
  page_id            int FK,
  revision_id        bigint FK NULL,
  kind               varchar(10) CHECK (kind IN ('publish','retire','rename','move')),
  old_slug           nvarchar(200) NULL,
  at                 datetime2)
```

Rules:
- A revision's text is never updated after submission. Corrections are new revisions.
- Publishing a revision, in one transaction: check that `base_revision_id` equals the page's
  `current_revision_id` (else refuse as stale), set the revision `published`, set the page's
  `current_revision_id`, insert a `publish_event`. The feed's `seq` gives every instance the same order.
- Slugs stay unique across the site (a constraint, as now). A rename is a `rename` event plus an alias row.
- Retiring is an event; pages are never deleted (as now).
- Size: today's pages are about 30 MB of text; with every historical revision imported, a few times that.
  Well inside 2 GB for years; the next tier is a setting, not a migration.

## 6. The revision API

Authenticated with per-contributor keys (an `Authorization` header; keys hashed in the database). At first only
the owner's publish tool holds a key.

| Method and path | Purpose |
|---|---|
| `POST /api/revisions` | submit a revision: page uid (or a new slug), `base_revision_id`, frontmatter, body, edit summary. Validates (frontmatter schema, size caps, page-text checks such as control characters, link syntax) and stores it as `pending`, or `published` for contributors allowed to publish directly (only the owner's tool at first). Returns the revision id, or `409` with a diff if the base is stale. |
| `GET /api/revisions/<id>` | a revision with its status and metadata |
| `POST /api/revisions/<id>/publish` | publish a pending revision (moderators only; later the moderation queue) |
| `POST /api/revisions/<id>/reject` | reject with a reason |
| `GET /api/pages/<slug>/history` | published revisions, contributors, dates, edit summaries, reviews |
| `GET /api/pages/<slug>/revisions/<id>` | the text of any published revision (old versions stay readable) |
| `GET /api/feed?after=<seq>` | publish events after a sequence number (used by instances and mirrors) |

Validation is the same code as the CI page checks, so a revision that would fail CI today is refused at the
door. The existing public read API (`/api/search`, `/api/page`) is unchanged.

## 7. Publishing: from revision to live page

Each instance keeps a local working copy (pages' rendered HTML on local disk, the search index, passage
vectors, bibliography, review status) and the `seq` of the last event it applied.

**The loop.** Every 30 seconds (and immediately when this instance itself accepted a publish), the instance
asks the database for events after its `seq` (one indexed query). For each event, in order, it applies the
change and advances `seq`. Applying is idempotent: replaying an event leaves the same state.

**Applying a publish event for page P:**
1. Load P's new revision (frontmatter and body).
2. Work out the **affected set**: P itself; if P's title or existence changed, every page that links to P
   (their link text or link resolution changes) from the link table; P's old and new topic/parent pages
   (their member lists change); and pages whose References cite a work whose grouping changes (rare; see
   below).
3. Re-render each affected page; write its HTML to local disk and to blob storage (keyed by revision id and
   renderer version).
4. Update search (section 8) for each affected page whose indexed text changed (link text enters the index,
   so a title change touches linking pages' body field too).
5. Re-encode P's passages for dense search, reusing vectors for passages whose text hash is unchanged. MiniLM
   on one CPU core encodes a passage in roughly 10 to 30 ms; a typical page has 10 to 30 passages.
6. Update the bibliography: re-parse P's References; regroup works only if P adds or removes an entry; work
   ids stay stable through the existing lock and alias rules.
7. Update review status for P (its text hash changed, so earlier reviews show as "changed since").
8. Swap: build a new immutable `Site` view (the code review's planned single object owning pages, index and
   bibliography) that shares everything unchanged with the old one, and replace the current view in one
   assignment. Requests in flight finish on the old view.

A typical publish applies in about one to three seconds. A title change on a page linked from 50 others costs
50 re-renders and index updates, still seconds.

**Order of work vs. consistency.** All of steps 3 to 7 are computed before the swap, so no request sees a page
rendered for the new revision with a search index for the old one.

## 8. Search with segments

The design borrows the standard approach of Lucene and most production engines: immutable segments plus
deletions.

- **Base segment.** Built from a snapshot of all published pages. Stored as flat arrays (numpy `.npy` files):
  the term dictionary (sorted terms with offsets), per-field postings (document ids, term frequencies,
  delta-coded positions), field lengths per document, the stop-word positions for phrase checks, the surface
  forms for spelling, and per-sentence term lists for snippets. Opened with memory mapping, so the operating
  system loads only the parts that queries touch.
- **Delta segment.** An ordinary in-memory index (today's structures) of pages changed since the base was
  built. Small: hundreds of pages at most between base rebuilds.
- **Deletion mask.** A bit per base document; a page changed or retired since the base is masked there and,
  if still published, lives in the delta.

**Exact BM25F across segments.** BM25F needs collection statistics: the number of documents N, the average
length of each field, and each term's document frequency. These must be those of the live collection, or
rankings drift from a full rebuild:
- N = base documents unmasked + delta documents.
- Average field length = (sum of base lengths minus masked documents' lengths, plus delta lengths) / N. The
  base stores each document's field lengths, so subtracting masked ones is exact.
- Document frequency of a term = base df minus masked base documents containing the term, plus delta df.
  Computing the masked part needs each masked document's term list: the base stores a forward index (document
  to its distinct terms) for this purpose, and the instance keeps per-term corrections updated as documents
  are masked.
- Scores are then computed per document from its own segment's postings with the corrected statistics, and
  candidates from both segments are merged.

The acceptance test (section 14) is strict: after any sequence of publishes, the ranked lists for the full
evaluation and the parity queries are identical to those of an index rebuilt from scratch over the same
pages.

**Rebuilding the base.** When the delta passes a threshold (say 200 pages or 50 MB), or nightly, a job builds
a new base from the current published pages and publishes it as a snapshot (section 9). Instances load it
when ready and drop the delta entries it covers. Where that job runs is a question for reviewers (section 13):
on the instance (simple, but its memory peak competes with serving), in a scheduled GitHub Actions run (once
a day is cheap), or on the owner's workstation.

**Dense search.** Passage vectors are keyed by passage text hash, stored with the base as an array (float16 or
int8 if the evaluation shows no loss), plus a small in-memory array for delta passages. Exhaustive similarity
over 17,000 to 100,000 vectors takes milliseconds; an approximate index is not needed at this size.

**Instant search.** The downloaded browser index grows with the content and cannot follow incremental
updates cheaply. It is replaced by a server endpoint (`/api/suggest?q=`) that ranks with the same code over the
same segments; the parity test then compares the endpoint with full search.

## 9. Snapshots, cold start and rollback

A **snapshot** is a consistent set of derived artifacts as of a feed position `seq`: the base segment, passage
vectors, rendered pages (or a manifest pointing to the per-revision rendered files in blob storage), the
bibliography's parsed state, and a manifest with every file's hash, the `seq`, the code's format version and
the renderer version.

- **Publishing a snapshot:** upload all files, then write `snapshots/current.json` naming it. Writing the
  pointer last makes it atomic. Keep the last several snapshots.
- **Cold start** (a new instance, a restart, a deploy): download the current snapshot to local disk, verify
  hashes, load it, then replay feed events after its `seq`. If blob storage is unreachable, use the snapshot
  already on local disk if any; if none, fall back to the content files shipped with the deploy (git export),
  building in memory as today. The site comes up in every case.
- **Code changes that change formats:** the app declares the snapshot format versions it reads. A deploy whose
  format changes builds a snapshot in CI from the store (or rebuilds locally at first start) before switching.
- **Rollback of content:** publish the previous revision again as a new revision (history is never rewritten;
  publication rule 6). **Rollback of a bad snapshot:** point `current.json` at the previous one.

**Local disk.** Memory-mapped files must be on the instance's local disk, not the `/home` network share.
How much local disk B1 provides and whether it survives restarts must be verified first; the design needs a
few hundred MB.

## 10. Git: export and our authoring path

**Export.** A nightly job (and on demand) writes the content from the store into this repository, at the same
paths the pages have today (`app/content/wiki/`, `app/content/library/`), one commit per published revision
since the last export, in feed order, with the revision's contributor and reviewers as commit trailers and the
revision id in the message. The repository therefore keeps the complete history in one place, the owner's
preference, with no duplicate copies of pages to clutter searches. Export commits are marked so that CI runs no
build and the deploy check treats them as needing no deploy.

**Our authoring path during the transition.** Our agents keep writing in git worktrees and pull requests,
because that workflow, its reviews and its checks work well. On merge, a publish tool sends each changed page
to `POST /api/revisions` as a published revision:
- its `base_revision_id` is the store's revision whose text equals the file at the PR's merge base (found by
  content hash); if the page has changed in the store since, the tool stops and reports the conflict, exactly
  as the API refuses any stale edit;
- contributor and reviewers come from the commit trailers;
- the tool is idempotent: a page whose text already equals the current revision is skipped, so the nightly
  export coming back through git is never re-published.

PR checks for content-only changes run only the cheap checks (page text, links, title search, locks), not the
full application suite or the dense re-encode. Later, agents can write to the API directly, through the same
moderation as any contributor.

## 11. Migration from today's site

Each step ships on its own and leaves the site working.

1. **The `Site` object** owning pages, index and bibliography, replaced by one assignment (needed for every
   later step).
2. **Memory work, still built at startup from files:** base segment as memory-mapped arrays, pages read from
   disk with a small cache, the suggestion endpoint replacing the downloaded index. Measured on App Service.
3. **Delta segment and incremental apply**, still fed from files: the exactness test against full rebuilds
   passes on every evaluation query.
4. **The store:** migration adding the columns and tables of section 5; import of every page's full git
   history into `content.page_revision` with text (blob SHAs are already recorded, so each text is `git show`
   of its blob); the publish feed; the API (owner key only); the publish tool from merged PRs; polling and
   apply; snapshots in blob storage; the nightly export. Cutover: the deploy stops shipping content as the
   source; it ships the export only as the last-resort fallback.
5. **The tree** (`parent_page_id`), then the URL merge and redirects (designed with the one-library plan).
6. **Page tabs:** History, Sources, View source, review status, from the store.
7. **Identity, moderation, open contribution**, each with its own design document.

Content pages need no rewriting at any step. The content plan holds new content until step 4 is in place, so
the import is done once.

## 12. Failure modes, security and costs

**Failure modes.**

| Failure | Effect | Handling |
|---|---|---|
| Database down | no publishing; feed polling fails | keep serving the current view; retry with backoff; log once per outage |
| Blob storage down | rendered pages and snapshots cannot be uploaded or fetched | publishing still updates local state; uploads retried; cold start uses local disk or the git-export fallback |
| A revision fails to apply (render error, bad math) | the page cannot be updated | validation at submission makes this rare; on failure the instance keeps the old view, records the error with the event, and continues with later events; the page keeps its previous revision until fixed |
| Two instances apply at different speeds | briefly different content | acceptable; each converges in feed order |
| Delta grows without a base rebuild | memory grows slowly | alert past a threshold; the site keeps working |
| Feed gap or corruption | instance state diverges | each instance records its `seq` and a running hash of applied revision ids; a mismatch with the database triggers a reload from snapshot |

**Security.**
- API keys are per contributor, hashed at rest, revocable; publishing rights are explicit.
- Before any outside contribution (not needed for our own tool): an HTML sanitizer with an allowlist on
  rendered Markdown, a URL scheme allowlist, escaped link labels, length caps before parsing, rate limits per
  key, and review of content written to manipulate the AI agents that read the site (prompt injection),
  treated as untrusted data by our reviewer agents. Already listed as step 4 of the code review.
- The site never gets write access to the git repository; the export runs as a separate job with its own
  narrowly scoped credential.

**Costs.**
- GitHub Actions: no run per content change; one export commit batch nightly (no build); content PRs run only
  cheap checks; a base rebuild daily at most if run in Actions.
- Azure SQL: Basic tier; one small query per instance every 30 seconds (to be checked against 5 DTUs).
- Blob storage: rendered pages and snapshots, a few hundred MB; cents a month.
- App Service: unchanged plan; memory falls (Appendix A).

## 13. Questions for reviewers

1. **Store as truth versus git as truth.** Given one owner, mostly agent writers, and a future public wiki, is
   option A right? Is anything lost by making git an export?
2. **Exact BM25F over segments.** Is the statistics correction in section 8 complete (document frequencies,
   average field lengths, the title bonus, phrase checks, prefix expansion, spelling suggestions)? What is the
   simplest structure that keeps rankings identical to a rebuild?
3. **Dependency tracking.** Is the affected set in section 7 complete? (Link text and resolution, landing page
   member lists, bibliography grouping, the "in:" grouping of results, review status.) What other cross-page
   dependencies does a wiki usually miss?
4. **Where the base rebuild runs** on a 1.75 GB, single-CPU plan: in-process, a scheduled CI job, or the
   owner's machine?
5. **Polling every 30 seconds** against a 5-DTU database: acceptable, or should the API notify instances?
6. **Memory mapping on App Service Linux**: local disk size and persistence on B1; any known problems.
7. **The transition path**: git PRs publishing through the API, plus a nightly export back to git. Is the
   loop safe (no double publishing, no lost edits)? Would a simpler cutover be better?
8. **Simplicity.** Which parts could be dropped or deferred without losing the goals? For example, could the
   delta segment be replaced by a fast full in-process rebuild at this scale (about 900 pages, perhaps 5,000
   later)?
9. **What is missing** for the later steps (identity, moderation, open contribution, a History tab), so that
   they do not force a redesign of the store?

## 14. Acceptance tests

1. A one-page revision is live within two minutes of submission, with no build or deploy.
2. After any sequence of publishes, renames and retirements, search ranks identically to a full rebuild over
   the same pages: every evaluation query, every parity query, every page's own-title test.
3. A page's rendered HTML after incremental updates equals its HTML from a full render, for every page.
4. Two revisions from the same base: the second is refused with a diff; nothing is lost.
5. Database down: the site serves; publishing fails cleanly and resumes.
6. A fresh instance reaches the current state from a snapshot plus the feed, and from the git-export fallback
   with blob storage unreachable.
7. The nightly export reproduces every published page byte for byte, and re-running the publish tool on it
   publishes nothing.
8. Importing git history reproduces every page's text at every commit (`git show <blob>`).
9. Resident memory after startup and after a 1,000-query load, recorded per snapshot, stays under the plan's
   limit with margin.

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
