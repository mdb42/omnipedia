# Content store and review process: design, draft 2 (Nov 2026)

A first design for the two systems the roadmap puts first after the paper: where the site's content lives and
how it reaches readers (the content store), and how pages are checked, recorded and corrected (the review
process). Written for the owner and for the outside critic who reviews it before anything is built, as the
warehouse schema was (`docs/db-schema-draft.md`). Nothing here is scheduled. The review half is meant to be
iterated on, with pilots, before any of it is implemented.

Context: `docs/site-roadmap.md` (recommended order, publication rules, "One library, one tree"),
`docs/reviews/2026-11-15-code-review.md` (steps 2 and 3), `docs/reviews/2026-11-24-site-pass.md` (lessons
from the latest pass), `app/review_status.py`, `docs/review-passes.tsv`.

## Summary

1. **The store is the source of truth, as the roadmap planned, and a content change never rebuilds the app.**
   Page revisions live in Azure SQL (text and metadata) and blob storage (rendered pages, media, index
   snapshots). Everyone publishes through one revision API: our own agents first, accounts and visiting AI
   agents later, all through the same moderation queue. Git becomes a nightly export for diffs and backup.
2. **The site updates itself incrementally.** An accepted revision is rendered, indexed and encoded by the
   running site in seconds. Search uses segments, as Lucene does: a large memory-mapped base segment plus a
   small segment for recent changes, merged in the background. No GitHub Actions run is needed to publish.
3. **The memory fix comes first.** The memory-mapped base segment and pages read from disk are code-review
   step 2, and they are the first step here.
4. **Existing pages need no rewriting.** Markdown and frontmatter move into the store as they are. The cost of
   adding content now is small; the real changeover cost is in the review records (below), and most of that
   can be automated.
5. **Review moves from pages to claims.** A page is reviewed today as a whole, so one corrected number makes
   the whole page "changed since review". The draft proposes a claim index (numbers, quotations,
   attributions, formulas, code outputs, each with a stable id), review events recorded against claims, a log
   of the sources actually read, and findings kept as records with their resolution.
6. **Measure the review, not only the pages.** Random audits of already-reviewed claims estimate the error
   rate that remains at each review level, with intervals. Agents, the site's main readers, can also be used as
   test readers: give an agent a question and the site, and measure whether a page version helps it answer.
7. **Borrow the editing profession's stages and tools**: developmental editing, copyediting against a style
   sheet, fact-checking, proofreading the rendered page, and queries to the writer rather than silent
   changes. A small local shelf of style and process sources (starting with *The Copyeditor's Handbook*)
   grounds the rules.

---

# Part 1. The content store

The detailed design is `docs/content-store-design.md` (draft 5, written to stand alone for outside
reviewers); it supersedes this part where they differ.

## 1.1 The situation now

- **Source.** About 890 Markdown pages in git (`app/content/wiki/`, `app/content/library/`), with frontmatter;
  permanent page ids in `app/content/pages.lock.json`; review ledger and pass registry in `docs/`.
- **Publication = deploy.** Every content change runs the whole pipeline: build, all tests, the dense
  re-encode, deploy (about 25 to 40 minutes, and GitHub Actions minutes on a $20 monthly budget).
- **Serving.** One gunicorn worker builds everything in memory at startup: pages (~130 MB), BM25F index
  (~240 MB), dense encoder and vectors (~130 MB), bibliography and review status; about 765 MB in all,
  measured locally on 2026-11-24. Growth is about 0.45 MB per page; the content plan's stop line is 1.4 GB.
- **Warehouse.** Azure SQL holds a *derived* copy (pages, revisions, passages, links, bibliography, ledger,
  search evaluation), loaded after each deploy. The site never depends on it to serve.
- **History.** Git has every revision; commit trailers (`Written-by:`, `Reviewed-by:`) since 2026-11-15
  record who did the work.

## 1.2 What the store must do

1. Publish a content change without an application deploy, in minutes.
2. Serve from memory-light structures, so the library can grow by thousands of pages on the B1 plan.
3. Keep every published revision readable and attributable (History tab, rule 1), and every review tied to
   the exact text it reviewed (rule 2).
4. Never fail because the database or blob storage is down: the last good content keeps serving.
5. Roll back content as easily as code.
6. Later: accept revisions from outside contributors into a moderated queue, without trusting them.
7. Fit the one-library tree (one parent per page) when the academics and library sections merge.

## 1.3 Where the truth lives

| Option | Publish path | Strengths | Weaknesses |
|---|---|---|---|
| A. The store as source of truth (the roadmap's plan) | a revision is written to the store through an API; the site applies it; git is a nightly export | publishing costs no build; concurrent edits, accounts, agent contributors and reviews all fit one transactional record; the site never needs write access to the repository | our authoring tools (worktrees, PRs, diffs, CI checks) need a path into the store; the store becomes a dependency of publishing (not of serving) |
| B. Git as source of truth, publishing a bundle per commit (draft 1's first proposal) | each content commit builds a bundle in CI | keeps our current workflow unchanged | every edit is still a CI build: with public editing, one Actions run per accepted edit, which is the cost we need to remove; concurrent edits become merge conflicts; the site needs write access to the repository |
| C. An append-only revision log in blob storage | edits append; the site reads the log | simple and durable | reinvents what a database does |

**Decision: A.** The first proposal (B) kept a build per content change, only moved; under public editing that
is one GitHub Actions run per accepted edit, and concurrent edits would meet as git conflicts. A wiki with
accounts and agent contributors needs what a database gives: one revision table, optimistic concurrency (an
edit names the revision it started from; a stale base is refused and shown as a diff), reviews and Talk as
rows beside the revisions, and identity on every row.

**Git keeps two roles.**
- **Export.** A nightly job writes every page's current Markdown, the ledger and the revision metadata to the
  repository (or to a separate content repository, to keep app history clean), so diffs, backup and offline
  analysis work as today.
- **Our authoring path, during the transition.** Our agents keep writing in worktrees and PRs, with the cheap
  content checks in CI (page text, links, title search, locks). On merge, a small publish tool
  (`tools/store/publish.py`, run from the owner's machine or a minimal workflow step) sends each changed page
  to the revision API as a revision by its writer, with the reviewers from the commit trailers. Later our
  agents can write to the API directly, as any contributor will, and be held to the same moderation.

**What the store holds.**
- **Azure SQL**: `content.page` and `content.page_revision` become *authoritative* (the schema already models
  them; the text column is new), plus pending revisions, review events, findings and Talk. Page text is
  small (about 30 MB for today's library, with every revision a few times that), well inside the Basic
  tier's 2 GB for years; moving to the next tier is a setting, not a migration.
- **Blob storage**: rendered pages, figures and media (as today), and index snapshots (1.4).
- **Not the database's job:** serving. The site serves from its own local copy and keeps serving if the
  database is down; only publishing waits.

## 1.4 Serving: a local copy, updated incrementally

The site keeps a local, read-only copy of everything it serves, and applies each new revision to it:

1. **Notification.** The site polls the store for the latest revision id every 30 to 60 seconds (one small
   query), or is told by the revision API when it runs on the same instance.
2. **Apply.** For each new published revision: render the page (KaTeX-ready HTML, written to local disk and
   blob storage), re-index it in the delta segment, re-encode its passages with the dense encoder already in
   memory (milliseconds per passage on CPU), refresh its bibliography links and review status, and update the
   link graph. A typical page applies in about a second.
3. **Search segments.** The index has two parts, the way Lucene and most search engines handle updates:
   - a **base segment** of packed arrays, memory-mapped from local disk, built from a snapshot of all pages;
   - a **delta segment** in memory for pages changed since the base was built, with changed or retired pages
     masked out of the base.
   Queries read both and merge scores exactly (BM25F statistics are kept for the combined collection, so
   rankings match a full rebuild). When the delta passes a size limit, or nightly, a background job builds a
   new base from the store, uploads it to blob storage as an index snapshot, and every instance swaps to it.
4. **Atomic view.** Each request sees one consistent version: the `Site` object (code review step 3) holds
   the current base and delta, and an update replaces it in one assignment.
5. **Cold start.** A new instance downloads the latest index snapshot and rendered pages from blob storage,
   then applies the revisions published since that snapshot. A deploy ships no content at all.
6. **Rollback.** A bad revision is reverted by publishing the previous revision again (history is never
   rewritten, rule 6); a bad snapshot is replaced by the previous one.

**Local disk, to verify on App Service.** On Linux App Service the site's files live on a network share
(`/home`); memory-mapping there may be slow. Snapshots should sit on the instance's local disk. How much local
disk B1 gives, and whether it survives restarts, must be checked before building.

## 1.5 Memory

- **Search index.** The base segment's postings, positions and field lengths as numpy arrays opened with
  `mmap_mode='r'`. The OS loads only what queries touch, can drop it under pressure, and shares it between
  workers. Expected resident size well under 100 MB for today's index (now about 240 MB as Python objects);
  to be measured.
- **Pages.** Rendered HTML read from disk per request, with a small LRU cache of popular pages (about 130 MB
  saved today, growing with the library).
- **Instant search.** Replace the 3.2 MB (gzip) downloaded index with a server suggestion endpoint over the
  same dictionary; the parity test then compares the endpoint with the full search.
- **Dense.** The encoder is a fixed cost; vectors as float16 halve the 24 MB, int8 quarters it, measured
  against the evaluation before adopting.
- **Workers.** With mmapped data, a second worker costs mostly the interpreter, the encoder and caches.
  Several workers each apply revisions to their own copy (cheap), or one applies and the others reload; decide
  after measuring on App Service (the standing rule in `CLAUDE.md`).

## 1.6 Revisions, identity and the tree

- **Revisions** are rows: text, parent revision, author (account or agent key, with model and operator for
  agents), reviewers, status (pending, published, rejected), and a link to the git commit for revisions that
  came through git. History before the store is imported from git (`content.page_revision` already holds it,
  with trailers since 2026-11-15).
- **Permanent ids** move from `pages.lock.json` into `content.page.page_uid` (already the same values).
  Renames become alias rows, as `content.page_alias` already models.
- **The tree.** The one-library migration replaces `topic:` and `course:` with a parent column. It is the only
  structural change to pages this design needs, it is mechanical, and it should be designed with this
  document's critic review and done before the tabs are built, so URLs move once.

## 1.7 Costs

- **GitHub Actions.** Publishing content uses none. CI runs only for code changes and for our own content PRs'
  cheap checks (seconds to a few minutes, with no dense re-encode and no app test suite for content-only PRs).
  Until the store exists, the same split can start now: a content-only PR path in the workflow that skips the
  full build.
- **Azure.** The database tier stays Basic until revision traffic needs more; blob storage costs cents for
  snapshots; the App Service plan is unchanged, since the memory work lowers usage.

## 1.8 Steps, each shippable on its own

1. **`Site` object** owning pages, index and bibliography, swapped by one assignment (code review step 3).
2. **Memory work, still deployed with the app**: base segment as mmapped arrays, pages from disk, suggestion
   endpoint. Measured on App Service.
3. **Delta segment and incremental apply**, tested against a full rebuild (identical rankings), still fed
   from git at startup.
4. **The store**: text in `content.page_revision`, the revision API (authenticated, ours only at first), the
   publish tool from merged PRs, polling and apply, snapshots in blob storage, the nightly git export.
   `tools/deploy_needed.py` then treats content-only commits as needing no deploy at all.
5. **The tree** (parent column), then URLs and redirects.
6. **Page tabs**: History, Sources, View source, review status, from the store.
7. **Identity, moderation and open contribution** (roadmap steps 4 to 6), on the same revision API.

## 1.9 Acceptance tests

1. A one-page revision is live within two minutes of publishing, with no build or deploy.
2. Search after incremental updates ranks identically to a full rebuild over the same pages (byte-for-byte rank
   lists on the full evaluation), and instant suggestions pass the parity test.
3. Two edits from the same base revision: the second is refused as stale, with a diff, and nothing is lost.
4. Database down: the site keeps serving; publishing fails cleanly and retries.
5. A fresh instance reaches the current version from a snapshot plus later revisions.
6. The nightly git export reproduces every published page byte for byte.
7. Resident memory after startup and after a 1,000-query run, recorded per snapshot.

---

# Part 2. The review process

## 2.1 What we have and what it taught us

What works:
- **A ledger with hashes.** Each row names the page, the pass, the reviewer and the text it saw
  (`content_sha256`), so "changed since review" is computable.
- **A pass registry with kinds** (editorial, citations, source-checked, verified, second-opinion), shown per
  page in the API, MCP and footer (`app/review_status.py`).
- **Blind review by another model**, numbers recomputed with the reviewer's own code, scripts in the repo.
- **Rules become checks.** The site pass turned its failures into CI checks (control characters, split math),
  brief rules and the review status itself.

What it taught us:
1. **The page is the wrong unit.** A page holds dozens of claims checked to different depths at different
   times. One corrected number makes the whole page "changed since review"; a page "verified" in one pass may
   have had only its new section verified.
2. **We record that something was checked, not what was read.** The site-pass record had to list by hand the
   claims nobody could verify (paywalls, refusals, sources that would not load).
3. **Findings are scattered** across `docs/reviews/`, the scratchpad and the vault, and nothing tracks whether
   each was fixed, rejected with a reason, or deferred.
4. **We do not know how good a review level is.** The second-opinion pilot found 14 minor errors in 15
   reviewed pages. That is the only estimate we have of the error rate after review, and it is not broken
   down by kind of review.
5. **Pass names grow without structure** (`edit-1` to `edit-5`), and a pass name says little a reader can use.
6. **Independence is not recorded**: whether the reviewer read blind, whether it was a different model from
   the writer, whether it saw the writer's notes.

## 2.2 The model: revisions, claims, review events, sources, findings

**Claims.** A claim is the smallest unit a reviewer can check on its own:

| Kind | Example | How it is found |
|---|---|---|
| number | "nDCG@10 0.712", "14 of 15 pages" | numbers with their sentence |
| quotation | a quoted phrase with its attribution | quotation marks plus a citation |
| attribution | "Robertson and Walker (1994) show that ..." | a citation in the sentence |
| formula | a display equation, a derivation step | display math, numbered steps |
| proof | a theorem and its proof | headings and proof blocks |
| code output | a value produced by a script in `tools/experiments/` | asserted values in the scripts |
| reference | a References entry | the bibliography parser (exists) |
| statement | a factual sentence with no citation | flagged for the reviewer, not auto-extracted |

- A claim's id is a hash of its normalized text plus its section anchor. Editing a sentence changes only that
  sentence's claims; review events on other claims stay valid.
- Extraction is automatic for the first seven kinds and imperfect. Reviewers add or split claims by hand,
  and a missed claim is a finding in itself.

**Review events.** One record per check:
`(claim or page, revision, reviewer, model, method, source used, result, date, blind?, same model as writer?)`.
- **Methods**, a short fixed list replacing free pass names: `read` (editorial), `located` (found in the
  cited source at a stated place), `recomputed` (reviewer's own code or derivation agrees), `rerun` (the
  page's script reproduces it), `cited-only` (the reference exists and matches), `not-checked` (with a reason:
  paywall, refused, unavailable).
- **Results**: `confirmed`, `corrected` (with the finding), `unsupported`, `not-checked`.
- **Page status** is derived: for each claim kind, the share of claims at each method; shown as one line
  ("41 of 44 numbers recomputed; 12 of 12 quotations located; 3 statements unchecked") instead of one label.
  The existing kinds map onto this: source-checked = located, verified = recomputed or rerun.

**Source log.** Every `located` event names what was read: bibliography work id, the version (DOI, arXiv
version, edition), the locator (page, section, table, equation, timestamp for a video), the access route
(publisher, preprint server, the owner's copy, a third-party copy, allowed except for government, legal and
safety topics), and the date. The Sources tab can then say, for each cited work, which claims were checked
against it and in which version.

**Findings.** A finding is a record, not a paragraph:
`(id, claim, revision, reviewer, type, severity, evidence, proposed fix, resolution, resolved in commit)`.
- **Types**: error, unsupported, overstated, outdated, unclear, missing link, style.
- **Severity**: factual (changes what a reader would believe), minor (wording, a locator), style.
- **Resolution**: fixed, rejected (with the writer's reason), deferred (with where it is tracked).
- Factual findings that change a published claim generate the dated correction note that publication rule 5
  requires, so "corrections are public" stops depending on someone remembering.

**Storage.** Claims, events and findings as files in git (TSV or JSON Lines under `docs/review/`), like the
ledger today, loaded into the warehouse as *imported* tables. The ledger stays readable and its rows become
page-level events (below).

## 2.3 Stages, borrowed from editing

Professional editing separates kinds of work that we have been mixing within single passes. Mapping them:

| Editing stage | Its question | Our version |
|---|---|---|
| Developmental (substantive) edit | Is this the right piece, in the right order, for its reader? | scope, structure, opening, what a reader or agent needs first; the teaching-structure rules |
| Copyedit | Is it correct, consistent and clear at the sentence level, by the style sheet? | the style guide plus a **style sheet per collection** (below); terms, notation, numbers, citations |
| Fact-check | Is each claim supported by its source? | `located` events against the source log |
| Verification (technical edit) | Do the math and the numbers hold? | `recomputed` and `rerun` events |
| Proofread | Is the published page right as rendered? | rendered-HTML checks: math renders, figures load, links resolve, the opening reads alone |

- **The style sheet.** A copyeditor keeps a running sheet of decisions for one manuscript: spellings, terms,
  capitalization, notation, number style. Ours would be one per collection (for example: which symbol for a
  query, "BM25F" or "BM25F model", how years and editions are cited), kept as data so lint can check it, and
  built with the Terms tool the roadmap already plans.
- **Queries, not silent changes.** Copyeditors query the author when a change affects meaning. Our reviewers
  already write findings for the writer; the change is to make every meaning-changing fix a finding the
  writer accepts or rejects with a reason, and to send disagreements to a third reviewer.
- **One stage per pass.** A pass does one stage across many pages rather than every stage on a few pages. The
  site pass worked this way (openings and links), and it was the most consistent pass we have run.

## 2.4 Independence

- **Different models.** The reviewer should be a different model from the writer whenever possible, and the
  record says which. The owner's OpenAI and Gemini subscriptions make cross-vendor review possible for a
  sample, which tests for errors shared by one model family.
- **Blind first.** The reviewer reads the page and checks claims before reading the writer's notes or earlier
  findings, and the event records it.
- **Agents never review their own fixes.** A fix made after a finding is checked by someone other than its
  author (the lesson from the statistics waves, now a rule in the record).

## 2.5 Measuring the review

- **Audit sampling.** Each month, draw a random sample of claims stratified by method (located, recomputed,
  read only) and collection, re-check them blind, and report the error rate at each level with a confidence
  interval. This is acceptance sampling from quality control; the statistics collection already has the
  methods (`binomial-distribution`, `confidence-intervals-for-a-proportion`, `multiple-testing`). The result answers
  whether "verified" means what it says, and where review effort is best spent.
- **Agent reader tests.** The site's main readers are agents, so they can be its test readers, the way
  technical communication runs usability tests with users. A test is a question with a known answer, an agent
  given only the site (search, API or MCP), and measures: answered correctly, tool calls, tokens read, and
  whether it cited the right page. Comparing two versions of a page (or of the openings rule) on the same
  questions turns style rules into measured choices. The search evaluation's queries and judgments are a
  starting set of questions.
- **Writer and reviewer records.** Findings per thousand words by writer model and by reviewer model, kept
  internal, to decide who writes and who reviews what.

## 2.6 Grounding the writing rules

The style guide's rules came from practice and from failures. The next version should also rest on what is
known about readers, each rule with its source and, where possible, an agent reader test. Candidates to read
(to be checked against the sources before any rule cites them):

- Einsohn and Schwartz, *The Copyeditor's Handbook* (University of California Press; the owner's edition to
  confirm): the stages, the style sheet, querying, levels of edit.
- Gopen and Swan, "The Science of Scientific Writing", *American Scientist* 78 (1990): readers expect the
  subject and action early, old information before new, and the emphasis at the end of the sentence.
- Clark and Haviland (1977), the given-new contract: each sentence links what the reader knows to what is new.
- Williams, *Style: Lessons in Clarity and Grace*: characters as subjects, actions as verbs, cohesion and
  coherence.
- Sweller (1988), cognitive load theory, and the worked-example effect: why worked problems help novices and
  stop helping experts (relevant to the owner's "reference over instruction" decision and to agent readers,
  who are experts in some ways and novices in others).
- Mayer, *Multimedia Learning*: coherence, signaling and contiguity for figures and captions.
- Technical communication on usability testing and documentation for task performance (the owner's field;
  sources from the owner's courses).

**A local shelf, not a public collection.** The owner suggested a small collection for our own use. Proposal:
`docs/craft/`, one note per source in our own words with short attributed quotes (the same terms as reading
notes, never republishing), each ending with the rules it supports and where the style guide uses them. It
stays out of the site (not in `app/content/`), so the library's focus is unchanged; it could become a public
collection later if the owner wants. The owner supplies the books or PDFs; the first note is *The Copyeditor's
Handbook*.

## 2.7 Migrating the existing records

- **Ledger rows become page-level events** with their method mapped from the pass kind and marked
  `scope: page, claims not itemized`. Nothing is presented as checked claim by claim when it was not.
- **Claims are extracted from every page.** A claim that existed, unchanged, at a ledger row's reviewed text
  inherits that row as a page-level event; the page status then reads, for example, "numbers: 44 under a
  page-level verified review (2026-11-22), not itemized".
- **Records in `docs/reviews/` and the vault** are linked from the events that cite them; their findings are
  transcribed into finding records only for pages touched again, not back-filled wholesale.
- **Cost.** Mostly automatic. Itemized review then grows as pages are revised or audited. New content added
  before the changeover costs the same as existing content to migrate, so it need not wait for this.

## 2.8 Pilots before building

1. **Claim extraction** on 20 pages across collections: what share of claims the extractor finds, and how
   stable ids stay across a realistic revision.
2. **One itemized review** of those 20 pages with the source log, to see the cost per claim and whether the
   records are useful to the next reviewer.
3. **An audit sample** of 100 claims from pages reviewed as verified and as source-checked, for the first
   error-rate estimates.
4. **One agent reader test**: 30 questions, current openings against pre-pass openings (available in git), to
   see whether the site pass helped agents.
5. **Read *The Copyeditor's Handbook* together** and draft the first style sheet for one collection.

## 2.9 Acceptance tests

1. Editing one sentence invalidates only the review events of its claims.
2. Every `located` event names a source version and locator; every `not-checked` event a reason.
3. Every factual finding has a resolution; fixed findings name the commit, and changed published claims
   produce a dated correction note.
4. Page status lines are generated from events and never claim more than the events support.
5. Migrated ledger rows are all recoverable, with no fabricated claim-level detail.

---

## Open questions

For the owner:
1. Settled in draft 2 (owner, 2026-11-24): the store is the source of truth and content never rebuilds the
   app; git is a nightly export and, for now, our authoring path.
2. Settled (owner, 2026-11-24): the nightly git export goes into this repository, at the pages' current paths.
3. Should the content-only CI split (1.7) start now, before the store, to cut Actions costs during development?
4. Cross-vendor review on a sample, using the OpenAI and Gemini subscriptions?
5. The local craft shelf in `docs/craft/` (public on GitHub if the repository is) or in the vault (private)?
6. Which sources from the owner's editing and technical-communication courses should come first?

For the critic:
1. Is a claim a workable unit, or will extraction noise make claim-level status misleading?
2. Can BM25F scores over a base and a delta segment match a full rebuild exactly, including field-length
   normalization and document frequencies, and what does the parity test need to prove it?
3. During the transition, what happens when a content PR and a revision through the API change the same page
   (the publish tool must refuse a stale base, as any contributor's edit is refused)?
4. Is polling the database every 30 to 60 seconds acceptable on the Basic tier (5 DTUs)?
5. Is memory mapping from local disk on App Service Linux sound, and what local disk does B1 provide?
