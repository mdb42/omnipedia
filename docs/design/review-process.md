# Review process: design, draft 2 (Nov 2026)

How pages are checked, recorded and corrected once the content store exists. This was Part 2 of
"Content store and review process: design, draft 2" (2026-11-24); Part 1 of that document, the store, was
superseded by `docs/design/content-store.md` and dropped when the documents were consolidated (2026-12-14;
the full original is in git history). Nothing here is scheduled. It is meant to be iterated on, with
pilots, before any of it is implemented; the store's data model (`content-store.md`, section 5) leaves room
for it.

Context: `docs/plan.md` (publication rules, order of work), `docs/reviews/2026-11-24-site-pass.md` (lessons
from the latest pass), `app/review_status.py`, `docs/review-passes.tsv`.

Note (2026-12-14): until this design is built, review records live in one place only, `docs/review-ledger.tsv`
with its pass registry `docs/review-passes.tsv`. The store's tables take them over at its import step; see
`plan.md`, open decisions.

## Summary

1. **Review moves from pages to claims.** A page is reviewed today as a whole, so one corrected number makes
   the whole page "changed since review". The draft proposes a claim index (numbers, quotations,
   attributions, formulas, code outputs, each with a stable id), review events recorded against claims, a log
   of the sources actually read, and findings kept as records with their resolution.
2. **Measure the review, not only the pages.** Random audits of already-reviewed claims estimate the error
   rate that remains at each review level, with intervals. Agents, the site's main readers, can also be used as
   test readers: give an agent a question and the site, and measure whether a page version helps it answer.
3. **Borrow the editing profession's stages and tools**: developmental editing, copyediting against a style
   sheet, fact-checking, proofreading the rendered page, and queries to the writer rather than silent
   changes. A small local shelf of style and process sources (starting with *The Copyeditor's Handbook*)
   grounds the rules.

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
1. Cross-vendor review on a sample, using the OpenAI and Gemini subscriptions?
2. The local craft shelf in `docs/craft/` (public on GitHub if the repository is) or in the vault (private)?
3. Which sources from the owner's editing and technical-communication courses should come first?

For the critic:
1. Is a claim a workable unit, or will extraction noise make claim-level status misleading?
