# Content store and review process: design, draft 1 (Nov 2026)

A first design for the two systems the roadmap puts first after the paper: where the site's content lives and
how it reaches readers (the content store), and how pages are checked, recorded and corrected (the review
process). Written for the owner and for the outside critic who reviews it before anything is built, as the
warehouse schema was (`docs/db-schema-draft.md`). Nothing here is scheduled. The review half is meant to be
iterated on, with pilots, before any of it is implemented.

Context: `docs/site-roadmap.md` (recommended order, publication rules, "One library, one tree"),
`docs/reviews/2026-11-15-code-review.md` (steps 2 and 3), `docs/reviews/2026-11-24-site-pass.md` (lessons
from the latest pass), `app/review_status.py`, `docs/review-passes.tsv`.

## Summary

1. **Keep git as the record of published text, and stop tying publication to deploys.** The roadmap planned
   to move the source of truth into Azure SQL. This draft argues for a different split: content commits build
   a versioned *content bundle* (rendered pages, search index, vectors, bibliography, review status), upload it
   to blob storage, and the running site switches to it without a deploy. Outside contributions, when they
   come, wait in the database as pending revisions; an accepted revision is committed to git by the site.
2. **The bundle is also the memory fix.** Its search index is packed arrays read through memory mapping, and
   pages are read from disk, not held in memory. The work in code-review step 2 becomes the first step here.
3. **Existing pages need no conversion for the store.** Markdown and frontmatter stay as they are. The cost of
   adding content now is therefore small; the real changeover cost is in the review records (below), and most
   of that can be automated.
4. **Review moves from pages to claims.** A page is reviewed today as a whole, so one corrected number makes
   the whole page "changed since review". The draft proposes a claim index (numbers, quotations,
   attributions, formulas, code outputs, each with a stable id), review events recorded against claims, a log
   of the sources actually read, and findings kept as records with their resolution.
5. **Measure the review, not only the pages.** Random audits of already-reviewed claims estimate the error
   rate that remains at each review level, with intervals. Agents, the site's main readers, can also be used as
   test readers: give an agent a question and the site, and measure whether a page version helps it answer.
6. **Borrow the editing profession's stages and tools**: developmental editing, copyediting against a style
   sheet, fact-checking, proofreading the rendered page, and queries to the writer rather than silent
   changes. A small local shelf of style and process sources (starting with *The Copyeditor's Handbook*)
   grounds the rules.

---

# Part 1. The content store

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

## 1.3 Where the truth lives: options

| Option | Publish path | Strengths | Weaknesses |
|---|---|---|---|
| A. Database as source of truth (the roadmap's plan) | edits write `content.page_revision`; git is a nightly export | live edits are natural; one place for pending and published text | Azure SQL Basic (5 DTUs) becomes a dependency of publishing; our whole workflow (PRs, diffs, agent worktrees, CI checks) would need rebuilding around the database; two histories to keep consistent |
| B. Git as truth, publish by bundle | a content commit builds a bundle; the site swaps to it | keeps every tool and check we have; diffs and review stay in git; the database stays derived; rollback is a pointer change | outside contributions need a path into git (below) |
| C. An append-only revision log in blob storage | edits append; site reads the log | simple and durable | reinvents what git already does |

**Recommendation: B, with the database as the queue for pending work.** The reason the roadmap moved truth into
the database was "no rebuild when content changes". Bundles give that without moving the truth. When outside
contribution opens (roadmap steps 4 to 6), a contribution is written to the database as a *pending revision*;
when moderation accepts it, the site commits it to git with trailers naming the contributor and the reviewers,
and the normal publish path takes over. Git stays the one history of published text; the database holds what
is not yet published (drafts, pending revisions, Talk, logs), which is the *authoritative* class the schema
already reserves for data only the database can hold.

This departs from the roadmap and needs the critic's view in particular. Points against it to weigh: commit
latency for accepted contributions (seconds, acceptable), the site needing write access to the repository (a
narrowly scoped deploy key or GitHub App, only from the moderation path), and very high edit volume (not a
concern at our scale).

## 1.4 The content bundle

A bundle is everything the site serves that comes from content, built from one commit:

```
bundles/<bundle-id>/
  manifest.json        bundle id, content commit, builder version, format version, file list with sha256
  pages/               rendered HTML per page (gzip), read on demand
  pages.meta.npy/json  per page: uid, slug, title, summary, type, parent, tags, dates, word count
  search/              BM25F postings as packed numeric arrays (.npy), term dictionary, field lengths
  dense/               passage ids and vectors (float16 or int8), passage text offsets
  bibliography/        works, citations, linking data
  review/              review status per page (and later per claim)
  suggest/             data for instant search (replacing the downloaded index)
```

- **Bundle id** = hash of (content commit, builder version). The same commit and builder give the same id.
- **Incremental build.** Rendering and dense encoding are already cached by content hash (the render cache;
  passage vectors can be keyed the same way, as code review step 2 proposed), so a one-page change re-renders
  one page and re-encodes its passages. The index is rebuilt whole but is cheap (seconds).
- **Format version.** The app declares which bundle formats it reads. A bundle with an unknown format is
  refused and the current one keeps serving; a code deploy that changes the format ships with a freshly built
  bundle.
- **Where it is built.** At first in GitHub Actions, as a separate content workflow that runs only the content
  checks (page text, links, search title test, locks) and not the full application tests. Measured before and
  after; if Actions minutes are the limit, the owner's machine can build and upload bundles with the same
  script, since a bundle is verifiable by its manifest hashes.

## 1.5 Publishing and switching

1. A content commit lands on main.
2. The content workflow builds the bundle, uploads it to a blob container (`bundles`), and then writes a small
   pointer file, `bundles/current.json`, naming the bundle id. Writing the pointer last makes the publish
   atomic.
3. The site checks the pointer every minute (and on a signed webhook later). On a new id it downloads the
   bundle to local disk, verifies every file hash, opens it, runs a self-check (a few known searches and page
   loads), and only then swaps its `Site` object (code review step 3) to the new bundle in one assignment.
   Requests in flight finish on the old one.
4. The previous two bundles stay on disk; rollback is writing the old id into the pointer.
5. A code deploy ships with the bundle current at deploy time, so a fresh instance can start even if blob
   storage is unreachable.

**Local disk, to verify on App Service.** On Linux App Service the site's files live on a network share
(`/home`); memory-mapping files there may be slow. Bundles should be copied to the instance's local disk.
How much local disk B1 gives, and whether it survives restarts, must be checked before building.

## 1.6 Memory

- **Search index.** Postings, positions and field lengths as numpy arrays saved with `numpy.save` and opened
  with `mmap_mode='r'`. The OS loads only the pages of the file a query touches, can drop them under pressure,
  and shares them between workers. Expected resident size well under 100 MB for today's index (now about
  240 MB as Python objects); to be measured.
- **Pages.** Rendered HTML read from disk per request, with a small LRU cache of popular pages (about 130 MB
  saved today, growing with the library).
- **Instant search.** Replace the 3.2 MB (gzip) downloaded index with a server suggestion endpoint over the
  same mmapped dictionary; the parity test then compares the endpoint with the full search.
- **Dense.** The encoder is a fixed cost; vectors as float16 halve the 24 MB, int8 quarters it, measured
  against the evaluation before adopting.
- **Workers.** With mmapped data, a second worker costs mostly the interpreter, the encoder and caches. Decide
  the worker count only after measuring on App Service (the standing rule in `CLAUDE.md`).

## 1.7 Revisions, identity and the tree

- **Revisions** stay git commits. `content.page_revision` in the warehouse already records them with trailers;
  the bundle carries each page's revision count and first and latest commit (as `app/lastmod.py` does now), so
  the History tab can be served without the database and enriched from it when it is up.
- **Permanent ids** stay in `pages.lock.json`, unchanged. Renames keep using `SLUG_ALIASES`.
- **The tree.** The one-library migration replaces `topic:` and `course:` with a single `parent:` field. It is
  the only change to page files this design needs, and it is mechanical (a script and a CI rule: one parent,
  no cycles, every page reaches a root). It should be designed with this document's critic review and done
  before the tabs are built, so URLs move once.

## 1.8 Steps, each shippable on its own

1. **`Site` object** owning pages, index and bibliography, swapped by one assignment (code review step 3).
2. **Bundle builder and loader, still deployed with the app.** The memory work lands here: mmapped index,
   pages from disk, suggestion endpoint. Measured on App Service.
3. **Publish without deploy.** Content workflow, blob upload, pointer, polling, self-check, rollback.
   `tools/deploy_needed.py` gains the rule that content-only commits publish a bundle instead of deploying.
4. **The tree** (`parent:`), then URLs and redirects.
5. **Page tabs**: History, Sources, View source, review status, from bundle data.
6. **Pending revisions in the database**, with identity and moderation (roadmap steps 4 to 6).

## 1.9 Acceptance tests

1. Building the same commit twice gives the same bundle id and identical files.
2. A one-page change publishes in under ten minutes and re-encodes only that page's passages.
3. A corrupt or partial bundle (bad hash, missing file, failed self-check) is refused; the old one serves.
4. Blob storage down: the site keeps serving; a fresh instance starts from the bundle in its deploy.
5. Rollback by pointer restores the previous content within two polling intervals.
6. Search results from a bundle equal today's in-memory results on the full evaluation (byte-for-byte rank
   lists), and instant suggestions pass the parity test.
7. Resident memory after startup and after a 1,000-query run, recorded per bundle.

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
1. Git as the record of published text, with the database as the pending queue (1.3), instead of the database
   as the source of truth. Agree, or keep the roadmap's plan?
2. Where bundles are built when Actions minutes run short: Actions, or the owner's machine?
3. Cross-vendor review on a sample, using the OpenAI and Gemini subscriptions?
4. The local craft shelf in `docs/craft/` (public on GitHub if the repository is) or in the vault (private)?
5. Which sources from the owner's editing and technical-communication courses should come first?

For the critic:
1. Is a claim a workable unit, or will extraction noise make claim-level status misleading?
2. Is polling blob storage every minute safe on App Service, and is the self-check before the swap enough?
3. What fails if the site's commit for an accepted contribution conflicts with a concurrent content PR?
4. Is memory mapping from local disk on App Service Linux sound, and what local disk does B1 provide?
