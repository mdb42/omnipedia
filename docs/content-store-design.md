# Content store: detailed design, draft 5 (Nov 2026)

**Status.** For review. Drafts 3 and 4 had two rounds of outside review (reviewer 1, Gemini); draft 5 adopts
most of both, and section 15 records what changed and why. The owner is putting this draft before further models for independent
critique; the final version will record every review's outcome, as `docs/db-schema-draft.md` did for the
warehouse. Nothing here is built. It supersedes Part 1 of `docs/content-store-and-review-design.md` where they
differ; Part 2 of that document (the review process) is designed separately.

**For reviewers.** This document is meant to stand alone: section 1 describes the site as it is, so you need
no access to the repository. Section 13 lists the questions we most want challenged; section 15 shows what an
earlier review changed, so you can check whether the changes are right. Please say where the design is wrong,
where it is more complex than it needs to be, and what it misses.

## Contents

1. The site today
2. Goals and non-goals
3. Constraints
4. Decision: the store is the source of truth
5. Data model
6. The revision API
7. Publishing: from revision to live page
8. Search: per-page token records and a full rebuild of flat arrays
9. Snapshots, cold start and rollback
10. Git: export and our authoring path
11. Migration from today's site
12. Failure modes, security and costs
13. Questions for reviewers
14. Acceptance tests
15. Review log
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
  (`/home`, Azure Files over SMB); the container has local disk at `/tmp`, fast but wiped on restarts, deploys
  and host moves, shared by all workers in the container; its free space (part of the container's local disk,
  shared with the image) must be measured with `df -h /tmp` on the instance before step 2. Always On is set.
- **Database:** Azure SQL Basic, 5 DTUs, 2 GB, reachable only from App Service (firewall). T-SQL. Migrations
  are applied by hand, never automatically.
- **Budget:** Azure about $30 a month; GitHub Actions on a small monthly budget; the owner's subscriptions;
  an RTX 5060 Ti (16 GB) on the owner's workstation, available for batch jobs but not always on.
- **People:** one owner, not a full-time operator. Model agents do most of the writing and review. Anything
  that needs regular hand-holding will not be maintained.
- **Readers:** mostly agents through the API and MCP. Latency matters less than consistency and correctness.

## 4. Decision: the store is the source of truth

| Option | How a change is published | For | Against |
|---|---|---|---|
| A. Store as truth | a revision is written through an API; the running site applies it; git is a nightly export | no build per change; concurrent edits, accounts, agent contributors and reviews fit one transactional record; the site never needs write access to the repository | our current authoring tools need a path into the store; the store is a dependency of publishing |
| B. Git as truth, a content bundle per commit | each content commit builds a bundle in CI; the site swaps to it | keeps today's workflow | still one CI run per change (per accepted edit, on a public wiki); concurrent edits meet as git conflicts; the site needs write access to the repository to accept contributions |
| C. Append-only log in blob storage | edits append to a log; the site replays it | simple, durable | rebuilds what a database already provides (transactions, constraints, queries) |

**Chosen: A** (confirmed by reviewer 1). B was draft 1's proposal; the owner rejected it because it keeps a build
per change and does not fit a public wiki. A is also the roadmap's original plan. What this document adds is
how the site serves from it without rebuilds (sections 7 to 9) and how our git-based workflow keeps working
during the transition (section 10).

Division of labour:
- **Azure SQL** holds page identity, every revision's text and metadata, the publish feed, contributors and
  their keys, and later reviews, findings and Talk. It is authoritative for all of these.
- **Blob storage** holds derived artifacts: rendered pages, per-page token records, passage vectors,
  snapshots, figures and media. Anything in blob storage can be rebuilt from the database plus the code.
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
  status             varchar(10) CHECK (status IN ('active','suspended','retired')),
  trust_level        tinyint DEFAULT 0,
  created_at         datetime2)

-- Keys apart from contributors: rotation without downtime, several keys per agent.
identity.api_key (
  key_id             int IDENTITY PK,
  contributor_id     int FK,
  key_hash           binary(32) UNIQUE,       -- never stored in clear
  scopes             varchar(200),            -- e.g. 'submit', 'publish'
  created_at, last_used_at, revoked_at datetime2 NULL)

content.page (                                -- exists; gains:
  current_revision_id  bigint FK NULL,        -- the published revision served now (exists)
  parent_page_id       int FK NULL,           -- the one-library tree (replaces topic/course)
  sort_order           int NULL,
  publication_status   ...)                   -- active | retired (exists)

content.page_revision (                       -- exists; gains:
  base_revision_id   bigint FK NULL,          -- the revision the editor started from
  status             varchar(10) CHECK (status IN ('draft','pending','published','rejected','superseded')),
  visibility         varchar(10) DEFAULT 'public' CHECK (visibility IN ('public','redacted')),
  redacted_reason    nvarchar(400) NULL,
  title, summary     nvarchar(...),
  frontmatter_json   nvarchar(max),           -- every frontmatter field, as parsed
  body               nvarchar(max),           -- the Markdown body
  content_sha256     binary(32),              -- of the page file as it would be exported (exists)
  edit_summary       nvarchar(1000),
  contributor_id     int FK,                  -- who submitted it
  key_id             int FK NULL,             -- which key submitted it
  idempotency_key    varchar(100) NULL,       -- UNIQUE (contributor_id, idempotency_key)
  reviewed_by        nvarchar(400) NULL,      -- from commit trailers, until review rows replace it
  origin             varchar(10) CHECK (origin IN ('git-import','git-pr','api')),
  git_commit_sha     char(40) NULL,           -- for revisions that came from git (exists)
  submitted_at, published_at datetime2)

-- The publish feed: one row per change to what is served, in commit order.
content.publish_event (
  seq                bigint PK,               -- assigned under a lock (rule 2 below), not IDENTITY
  page_id            int FK,
  revision_id        bigint FK NULL,
  kind               varchar(10) CHECK (kind IN ('publish','retire','rename','move','redact')),
  old_slug           nvarchar(200) NULL,
  at                 datetime2)

-- Events an instance could not apply (section 7), and the shared decision to pass one.
content.apply_failure (instance_id, seq FK, error nvarchar(max), first_at, last_at, attempts,
                       PK(instance_id, seq))
content.quarantine    (seq PK FK, decided_by contributor_id FK, reason nvarchar(400), at datetime2)
```

Rules:
1. A revision's text is never updated after submission. Corrections are new revisions. **Redaction** (spam,
   personal data, copyright, hazardous text) hides a revision's text from the API, the History tab and the
   export without deleting the row, so foreign keys and the feed stay intact; it is a `redact` event, and the
   page falls back to its latest public revision if the redacted one was current.
2. **Publishing, in one transaction:** take an exclusive transaction-scoped application lock
   (`sp_getapplock @Resource = 'publish', @LockMode = 'Exclusive', @LockOwner = 'Transaction'`); check that
   `base_revision_id` equals the page's `current_revision_id` (else refuse as stale); set the revision
   `published` and the page's `current_revision_id`; insert the `publish_event` with
   `seq = ISNULL(MAX(seq), 0) + 1` (`seq` is the clustered primary key, so `MAX` is a single seek). The lock serializes publishes, so events commit in `seq` order with no gaps; a poller
   reading `seq > n` can never see event n+2 before n+1 has committed. (An `IDENTITY` column would not
   guarantee this: values are allocated before commit, so a later value can commit first and be skipped.)
   Publishes are a few per minute at most, so serializing them costs nothing. Pollers never take the lock;
   under READ COMMITTED SNAPSHOT (on by default in Azure SQL Database; the migration checks
   `is_read_committed_snapshot_on = 1`) they read the last committed rows and never block a publish.
3. Slugs stay unique across the site (a constraint, as now). A rename is a `rename` event plus an alias row.
4. Retiring is an event; pages are never deleted (as now).
5. Size: today's pages are about 30 MB of text; with every historical revision imported, a few times that.
   Well inside 2 GB for years; the next tier is a setting, not a migration.

## 6. The revision API

Authenticated with per-key bearer tokens (`identity.api_key`; hashed at rest; scoped; revocable). At first only
the owner's publish tool holds a key.

| Method and path | Purpose |
|---|---|
| `POST /api/revisions` | submit a revision: page uid (or a new slug), `base_revision_id`, frontmatter, body, edit summary; optional `Idempotency-Key` header. Validates (frontmatter schema, size caps, page-text checks such as control characters, link syntax, and a trial render) and stores it as `pending`, or `published` for keys with the publish scope (only the owner's tool at first). Returns the revision id, or `409` with a diff if the base is stale. A retry with the same idempotency key returns the first result instead of creating a duplicate or a false conflict. |
| `GET /api/revisions/<id>` | a revision with its status and metadata |
| `POST /api/revisions/<id>/publish` | publish a pending revision (moderators only; later the moderation queue) |
| `POST /api/revisions/<id>/reject` | reject with a reason |
| `POST /api/revisions/<id>/redact` | redact with a reason (moderators only) |
| `GET /api/pages/<slug>/history` | published public revisions, contributors, dates, edit summaries, reviews |
| `GET /api/pages/<slug>/revisions/<id>` | the text of any published public revision (old versions stay readable) |
| `GET /api/feed?after=<seq>` | publish events after a sequence number (used by instances and mirrors) |

Validation is the same code as the CI page checks plus a trial render, so a revision that would fail CI or fail
to render is refused at the door rather than failing later on every instance. The existing public read API
(`/api/search`, `/api/page`) is unchanged.

## 7. Publishing: from revision to live page

Each instance keeps a local working copy on `/tmp` (rendered pages, token records, search arrays, passage
vectors, bibliography state) plus, in memory, the current `Site` view, and the `seq` of the last event it
processed.

**The loop.** Every 30 seconds, and immediately when this instance itself accepted a publish, the instance
reads events after its `seq` (one indexed query, `SELECT TOP 100 ... WHERE seq > @seq ORDER BY seq`). It
applies them in order as one batch and advances `seq`. Applying is idempotent: replaying an event leaves the
same state.

**Applying a batch of events:**
1. **Coalesce per page:** within the batch, only the last event for each page counts (a later revision
   supersedes an earlier one), so a failed revision followed by its correction applies as the correction alone.
   Load each page's resulting revision (frontmatter and body), or for `retire` and `redact` the fallback state.
2. Work out the **affected set**, the pages whose output can change:
   - the changed pages themselves;
   - if a page's title, slug or existence changed: every page that links to it (link text, link resolution,
     and for a rename the link target, so links point to the new URL instead of bouncing through an alias);
   - every page whose backlinks change: pages linked to or unlinked by the changed pages' old and new text;
   - the old and new topic (parent) pages of each changed page (member lists, order);
   - pages citing a work whose grouping, canonical title or work page changes because of the batch (the
     bibliography reports which works changed);
   - the "in:" grouping data of search results and the API's browse structure, rebuilt whole (small);
   - review status of the changed pages (their text hash changed, so earlier reviews show as "changed since").
3. Re-render each affected page; write its HTML to local disk and to blob storage (keyed by revision id and
   renderer version).
4. Re-tokenize each affected page whose indexed text changed (link text enters the index, so a title change
   touches linking pages' body field too), write the new token records to local disk and blob storage, and
   rebuild the search arrays (section 8).
5. Re-encode passages of changed pages for dense search, reusing vectors for passages whose text hash is
   unchanged; write new vectors to local disk and blob storage (keyed by passage text hash and encoder
   version); and rebuild the vector array without the old passages (no stale passage can rank). MiniLM on one
   CPU core encodes a passage in roughly 10 to 30 ms (to be measured); a typical page has 10 to 30 passages.
6. Update the bibliography; work ids stay stable through the existing lock and alias rules.
7. Swap: build a new immutable `Site` view (the code review's planned single object owning pages, index and
   bibliography) and replace the current view in one assignment. Requests in flight finish on the old view.

All of steps 3 to 6 complete before the swap, so no request sees a page rendered for a new revision with a
search index for the old one.

**When an event cannot be applied** (rare, since submissions are trial-rendered): the instance stops at that
event, keeps serving its current view, records the failure in the database (`content.apply_failure`: instance,
seq, error, time) and logs it once, and retries with backoff. It does not skip the event: skipping would leave
the instance serving content that disagrees with the store and with other instances. A moderator fixes it by
publishing a corrected revision or redacting the bad one; because batches coalesce per page, the stuck
instance's next batch reads past the failed event to the fix and moves on. If one page must be unblocked
without a new revision, an explicit `quarantine` decision recorded in the database (not a local choice) lets
every instance skip the same event. Nothing is quarantined automatically: a code bug that broke every apply
would otherwise skip every publish silently.

**Alerts.** A new row in `content.apply_failure`, or an instance more than an hour behind the feed, opens a
GitHub issue in the repository (through a token scoped to issues only; the site still has no write access to
code), so a freeze is seen the same day rather than weeks later. The same state shows on `/stats`.

## 8. Search: per-page token records and a full rebuild of flat arrays

Draft 3 proposed a Lucene-style index (an immutable memory-mapped base segment, an in-memory delta segment, a
deletion mask, and statistics corrections so BM25F stays exact). Reviewer 1 judged it the main complexity risk,
and we agree: at 900 to 5,000 pages, the 240 MB index is Python object overhead, not a scale problem. Draft 4
replaces it with a simpler design that is exact by construction:

- **Token records.** For each page revision, the analyzed text is stored once as a compact binary record
  (numpy arrays in one `.npz`, not JSON, which would dominate rebuild time): per field, the term ids and
  positions (delta-coded integers), the stop-word positions, field lengths, the per-sentence term lists for
  snippets, the surface forms seen, and the passage boundaries. Keyed by (revision id, analyzer version);
  kept on local disk and in blob storage. Tokenizing and stemming, the expensive part of indexing, happen
  once per revision.
- **A persistent vocabulary.** Term strings get stable integer ids when a page is first tokenized (a
  vocabulary file versioned with the analyzer, append-only), so records hold only integers and a rebuild
  never hashes strings; it concatenates and sorts integer arrays. Terms whose document frequency drops to
  zero stay in the vocabulary but are left out of the spelling and prefix structures.
- **Layout.** Postings as compressed-sparse-row arrays: one contiguous array of document ids per term with an
  offsets array, and one contiguous array of delta-coded positions with an offsets array per posting; no
  arrays of Python lists.
- **Flat arrays, rebuilt whole.** On each publish batch, the instance assembles the index from all current
  token records into flat numpy arrays (term dictionary, postings with document ids, frequencies and
  positions, field lengths, document frequencies, the spelling bigram index, the prefix table), writes them to
  a new uniquely named directory on `/tmp`, opens them memory-mapped, and swaps. The previous directory is
  deleted right after the swap, and orphaned directories are removed at startup, so `/tmp` cannot fill with
  old builds (a full disk fails writes with `ENOSPC` and can get the container recycled). Statistics (N, average field lengths, document frequencies) are computed from the current pages, so
  rankings equal a full rebuild by construction, terms that no longer occur disappear from spelling and prefix
  expansion, and no deletion mask or statistics correction is needed.
- **Cost to measure first.** Reviewer 1 estimates, for vectorized numpy on one vCPU: 0.3 to 1.5 s and a
  transient peak of 50 to 80 MB at 900 pages (about 1.7 million posting integers), 2 to 6 s and 250 to 400 MB
  at 5,000 pages, with 15 to 30 MB and 80 to 150 MB of arrays on disk. These are estimates; step 2 of the
  migration measures them at 900 pages and at a synthetic 5,000, with peak memory (old and new arrays exist
  together briefly). **Only if** a rebuild takes more than about 5 seconds or its peak memory threatens the
  plan does the design add a delta segment, with draft 3's statistics corrections (preserved in section 15).
- **Ties.** Ranking already breaks score ties by title; the slug is added as the final key, so the order never
  depends on internal document numbers, which change between rebuilds.
- **Dense search.** The passage vector array is rebuilt the same way on each batch: current pages' passages
  only, with vectors reused by passage text hash (float16 or int8 if the evaluation shows no loss).
  Exhaustive similarity over 17,000 to 100,000 vectors takes milliseconds; an approximate index is not needed
  at this size.
- **Instant search.** The downloaded browser index grows with the content and would have to be re-downloaded
  after every publish. It is replaced by a server endpoint (`/api/suggest?q=`) that ranks with the same code
  over the same arrays; the parity test then compares the endpoint with full search.

No base rebuild job is needed: every instance rebuilds its own arrays on each batch, from token records.

## 9. Snapshots, cold start and rollback

A **snapshot** is a consistent set of artifacts as of a feed position `seq`: the token records, passage vectors
and rendered pages of every current page (or a manifest pointing to the per-revision files in blob storage),
the bibliography's parsed state, and a manifest with every file's hash, the `seq`, the format versions and the
renderer and analyzer versions.

- **Writing snapshots: the site does it.** The running instance already writes every rendered page, token
  record and passage vector to blob storage as it applies events, so a snapshot is mostly a manifest of the
  current files' names and hashes plus the bibliography's state. Once a day, or every N events, when idle,
  the instance writes `snapshots/<seq>.json` and then updates `snapshots/current.json` (the pointer last, so
  the switch is atomic). It costs milliseconds and no build; no GitHub Actions job is needed, and nothing
  outside App Service needs the database. Several snapshots are kept. Instances do not need fresh snapshots
  to stay current (the feed does that); snapshots only make cold starts fast.
- **Cold start** (a restart, a deploy, a host move; `/tmp` is empty after each): download the current snapshot's
  files to `/tmp`, verify hashes, assemble the arrays, then replay feed events after its `seq`. Thousands of
  small blob downloads may be slow; if measurement shows it, the instance also writes a packed archive of the
  current files when it writes a snapshot, and cold start downloads that one file. If blob storage is
  unreachable, fall back to the content files shipped with the deploy (the git export), building as today. The
  site comes up in every case.
- **Code changes that change formats:** the app declares the format and analyzer versions it reads. A deploy
  whose analyzer changes rebuilds token records from the revisions' text at first start (minutes, once) or
  from the revisions' text in the store; until then the instance serves from the previous arrays.
- **Rollback of content:** publish the previous revision again as a new revision (history is never rewritten;
  publication rule 6), or redact. **Rollback of a bad snapshot:** point `current.json` at the previous one.

## 10. Git: export and our authoring path

**Export.** A nightly job (and on demand) writes revisions published through the API into this repository on
`main`, at the paths the pages have today (`app/content/wiki/`, `app/content/library/`), one commit per
revision in feed order, with the revision's contributor and reviewers as trailers and the revision id in the
message. The repository therefore keeps the complete history in one place, the owner's preference, with no
duplicate copies of pages. Export commits are marked so that CI runs no build and the deploy check treats them
as needing no deploy. The export runs in GitHub Actions and reads the store through the site's authenticated
API (the database's firewall admits only App Service). If a PR merges while the export is pushing, the push is
rejected as non-fast-forward; the exporter rebases onto the new `main` and retries, up to three times.

- **No double history.** Revisions that came from git (`origin = 'git-pr'` or `'git-import'`, which have a
  `git_commit_sha`) are already on `main` and are never exported again.
- **Redacted revisions are never exported.** Public contributions are exported only after moderation has
  published them, and the export lags publication by at least a day, so a redaction soon after publishing
  normally never reaches git. A redaction of text already exported is recorded in the next export as a
  revision that removes it; rewriting git history is left as a manual, exceptional step.

**Our authoring path during the transition.** Our agents keep writing in git worktrees and pull requests,
because that workflow, its reviews and its checks work well. On merge, a publish tool sends each changed page
to `POST /api/revisions` as a published revision, with an idempotency key derived from the commit and path:
- its `base_revision_id` is the store's revision whose text equals the file at the PR's merge base (found by
  content hash); if the page has changed in the store since, the tool stops and reports the conflict, exactly
  as the API refuses any stale edit;
- contributor and reviewers come from the commit trailers; the revision records the merge commit's SHA;
- the tool is idempotent: a page whose text already equals the current revision is skipped.

During the transition only our tool writes to the store, so every API revision has a git commit and the export
writes nothing; the two paths cannot loop. Once outside contributions exist, an open PR may touch a page that
changed in the store: the PR's checks ask the store, through the API, for each touched page's current
`content_sha256` and compare it with the PR's base (not with `main`, which lags the store until the next
export), fail early on a mismatch, and the author rebases after the next export.

PR checks for content-only changes run only the cheap checks (page text, links, title search, locks), not the
full application suite or the dense re-encode. Later, agents can write to the API directly, through the same
moderation as any contributor.

## 11. Migration from today's site

Each step ships on its own and leaves the site working.

1. **The `Site` object** owning pages, index and bibliography, replaced by one assignment (needed for every
   later step).
2. **Memory work, still built at startup from files:** token records, flat arrays memory-mapped from local
   disk, pages read from disk with a small cache, the suggestion endpoint replacing the downloaded index.
   Measured on App Service, including the array rebuild time and peak memory.
3. **Incremental apply, still fed from files:** changing a page's file at runtime (a test hook) re-renders the
   affected set and rebuilds the arrays; the exactness tests in section 14 pass.
4. **The store:** migration adding the columns and tables of section 5; import of every page's full git
   history into `content.page_revision` with text (blob SHAs are already recorded, so each text is `git show`
   of its blob); the publish feed; the API (owner key only); the publish tool from merged PRs; polling and
   apply; snapshots; the nightly export. Cutover: the deploy stops shipping content as the source and ships
   the export only as the last-resort fallback.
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
| Blob storage down | artifacts cannot be uploaded or fetched | publishing still updates local state; uploads retried; cold start falls back to the git export |
| An event fails to apply | that instance stops advancing | serve the current view; record in `content.apply_failure`; retry; never skip locally (section 7); a moderator's corrected revision, redaction or recorded quarantine resolves it |
| Two instances apply at different speeds | briefly different content | acceptable; each converges in feed order |
| Out-of-order commits in the feed | a poller could skip an event | prevented: publishes are serialized under an application lock and `seq` is assigned inside it (section 5) |
| Local state diverges (a bug, a corrupt `/tmp`) | wrong content served | each instance keeps a running hash over the `seq` values and revision ids it has processed, including quarantined ones; the database computes the same hash; a mismatch triggers a reload from snapshot, which cannot loop because quarantine is shared, not local |
| A rebuild exceeds its time or memory budget | slow publishing | measured in step 2; the delta segment of draft 3 is the fallback design |

**Security.**
- API keys are per key, scoped, hashed at rest, revocable; contributors can be suspended without deleting
  their history.
- Before any outside contribution (not needed for our own tool): an HTML sanitizer with an allowlist on
  rendered Markdown, a URL scheme allowlist, escaped link labels, length caps before parsing, rate limits per
  key, redaction tooling, and review of content written to manipulate the AI agents that read the site (prompt
  injection), treated as untrusted data by our reviewer agents. Already listed as step 4 of the code review.
- The site never gets write access to the git repository; the export runs as a separate job with its own
  narrowly scoped credential.

**Costs.**
- GitHub Actions: no run per content change; a nightly export (minutes; snapshots are written by the site);
  content PRs run only cheap checks.
- Azure SQL: Basic tier; one small indexed query per instance every 30 seconds (reviewer 1: well under 1% of
  5 DTUs).
- Blob storage: rendered pages, token records and snapshots, a few hundred MB; cents a month.
- App Service: unchanged plan; memory falls (Appendix A).

## 13. Questions for reviewers

Reviewer 1's answers are in section 15. Still open, or worth a second opinion:
1. **Store as truth versus git as truth.** Given one owner, mostly agent writers, and a future public wiki, is
   option A right? Is anything lost by making git an export?
2. **Full rebuild of flat arrays** (section 8). Is the assumption that a numpy rebuild from token records takes
   seconds at 5,000 pages sound? Is there a simpler structure still?
3. **Dependency tracking.** Is the affected set in section 7 complete for this site? What other cross-page
   dependencies does a wiki usually miss?
4. **Apply failures** (section 7): is "stop, retry, resolve centrally" better than skipping, for a site with
   one owner who may not see an alert for a day?
5. **The export and the transition path** (section 10): is exporting only API-origin revisions to `main` safe,
   and is the redaction policy for exported text acceptable?
6. **Snapshots written by the site** (section 9): is a manifest over per-revision blobs enough for a fast,
   safe cold start, or should snapshots always be packed archives?
7. **Simplicity.** What else could be dropped or deferred without losing the goals?
8. **What is missing** for the later steps (identity, moderation, open contribution, a History tab), so that
   they do not force a redesign of the store?

## 14. Acceptance tests

1. A one-page revision is live within two minutes of submission, with no build or deploy.
2. After any sequence of publishes, renames, retirements and redactions, search ranks identically to a full
   rebuild over the same pages: every evaluation query, every parity query, every page's own-title test;
   spelling and prefix expansion offer no term absent from the current pages.
3. A page's rendered HTML (with backlinks and member lists) after incremental updates equals its HTML from a
   full render, for every page.
4. Two revisions from the same base: the second is refused with a diff; nothing is lost. A retried submission
   with the same idempotency key creates one revision.
5. Concurrent publishes from several sessions produce feed events with consecutive `seq` values, and a poller
   running throughout misses none.
6. An event that fails to apply stops the instance at that event without skipping it; a corrected revision
   unblocks it; a recorded quarantine lets every instance pass it alike.
7. Database down: the site serves; publishing fails cleanly and resumes.
8. A fresh instance reaches the current state from a snapshot plus the feed, and from the git-export fallback
   with blob storage unreachable.
9. The nightly export reproduces every API-published public page byte for byte, never re-exports git-origin
   revisions, never exports redacted text, and re-running the publish tool on it publishes nothing.
10. Importing git history reproduces every page's text at every commit (`git show <blob>`).
11. Resident memory after startup and after a 1,000-query load, and array rebuild time and peak memory, recorded
    per snapshot, stay under the plan's limit with margin.

## 15. Review log

### Reviewer 1 (Gemini), on draft 3

**Adopted.**
- *Out-of-order `IDENTITY` commits in the feed* (a real bug): publishes take an exclusive application lock and
  assign `seq` inside it (section 5, rule 2; test 5).
- *Skipping a failed event breaks the consistency hash* (a real contradiction): failures now stop the instance
  at the event; skipping happens only through a quarantine recorded centrally, which every instance applies
  alike, and the hash covers processed events including quarantined ones (sections 7 and 12; test 6).
- *Dense search had no passage deletion mask* (a real bug in draft 3): the vector array is now rebuilt from
  current pages' passages on each batch (section 8).
- *Export duplicated git-origin revisions*: the export skips revisions with a git commit (section 10; test 9).
- *The segmented index is the main complexity risk*: replaced by per-page token records and a full array
  rebuild, measured before any delta segment is considered (section 8).
- *Ghost terms in spelling and prefix expansion; tie-breaking by internal ids*: the full rebuild removes ghost
  terms; the slug is added as the final tie-break key (section 8; test 2).
- *Missed dependencies*: renames re-render linking pages with the new URL; backlinks (which the site shows)
  and bibliography metadata changes are in the affected set (section 7).
- *`/tmp` for memory-mapped files, ephemeral*; *snapshots built by a scheduled Actions job, not in-process or on
  the workstation*; *30-second polling is negligible on 5 DTUs* (sections 3, 9, 12).
- *For later steps*: a separate `identity.api_key` table, contributor `status`, revision `visibility` with
  redaction, and `Idempotency-Key` support (sections 5 and 6).

**Adjusted.**
- *Export to a separate branch during the transition.* Not needed: during the transition every API revision
  comes from git and is skipped by the export, so nothing is written to `main` that could collide with PRs.
  The owner prefers one branch and one place for history. Kept on `main` (section 10).
- *Skip a failed event and track it in a local dead-letter list.* Changed to stop-and-retry with a central
  quarantine, because a local skip lets instances diverge from the store and from each other.
- *Jobs in Actions* (found after the review, by us): the database's firewall admits only App Service, so the
  nightly export reads the store through the site's authenticated API, never the database.
- *Nightly base rebuild in Actions.* With full array rebuilds on every instance, no base rebuild exists.
  (Draft 4 kept a nightly Actions job for snapshots; round 2 replaced it, below.)

### Reviewer 1 (Gemini), round 2, on draft 4

**Adopted.**
- *A failed event followed by its fix would still block in strict order* (a real trap in draft 4): batches
  now coalesce events per page, so the correction supersedes the failed revision (section 7).
- *No automatic quarantine; add an alert channel*: failures and lag open a GitHub issue through an
  issues-only token, and show on `/stats` (section 7).
- *Snapshots written by the site, not an Actions job*: the instance already uploads every artifact, so a
  snapshot is a manifest it writes when idle (section 9).
- *Rebuild implementation*: binary token records, a persistent integer vocabulary, CSR layout, spelling and
  prefix structures over active terms only; the reviewer's time and memory estimates recorded as estimates
  to measure (section 8).
- *`/tmp`*: shared by workers, wiped on restart, size to be measured with `df -h`; unique build directories,
  prompt deletion and startup cleanup to avoid `ENOSPC` (sections 3 and 8). The reviewer said plainly that its
  size figure was not from a cited source.
- *The lock*: `ISNULL(MAX(seq), 0) + 1`, `seq` as the clustered key, RCSI checked at migration (section 5).
- *Export*: push retry with rebase on a non-fast-forward; PR checks compare with the store's current hash
  through the API, not with `main` (section 10).

**Kept.** The one-day export lag with history rewriting as a manual exception (the reviewer agreed); no
special export rule for new contributors, since moderation already gates them.

**Draft 3's segment design, kept as the fallback.** If the full rebuild proves too slow: a memory-mapped base
segment, an in-memory delta segment, and deletion masks for documents and passages. Exact statistics then need
N = unmasked base documents + delta documents; average field length from base lengths minus masked documents'
lengths plus delta lengths; document frequency = base df minus masked base documents containing the term (from
a stored forward index) plus delta df; spelling and prefix expansion filtered to terms with a corrected df above
zero.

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
