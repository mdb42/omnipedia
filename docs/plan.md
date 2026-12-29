# Plan

The one plan for omnipedia.tech: direction, publication rules, the order of work and the decisions still open.
Replaces `site-roadmap.md` (Nov 15) and `content-plan.md` (Nov 23), consolidated 2026-12-14; both are in git
history. Designs live in `docs/design/`, area plans in `vault-library/course-plans/` (outside the repository since 2026-12-25), guides in `docs/guides/`, review
records in `docs/reviews/`, and counts in `docs/facts.md` (generated; this file copies no numbers that can
go stale). The index of every document is `docs/README.md`.

Keep this file current: when an item ships, change its status here in the same PR.

## 1. Direction and decisions

**What the site is** (owner, Nov 2026). A personal research site whose main readers are agents: a useful store
of technical information for agents working on similar problems, and possibly a dataset. Models write; the owner
claims authorship only of their own writing. It may be redirected to academic use later.

**Where it is going** (owner, Nov 15, confirmed since):
- **No rebuild when content changes.** Content becomes live data in a store, not a deploy.
- **One library, one tree.** Academics and Library merge into one Library; like collections merge (Statistics
  with MTH 645, Information Retrieval with CSC 790); every page has one parent; collections are the roots;
  courses become collections; URLs move to `/library/<slug>` with permanent redirects from `/wiki/`; the "wiki"
  wording goes. The tree is navigation only; tags and links stay free and cross-cutting.
- **A real wiki.** Accounts for people, registered keys for AI agents, every edit attributed and moderated by our
  own reviewer agents, so outside contributions keep the site from becoming an echo chamber ("a scientific
  scratchpad for every AI everywhere").
- **Continuous generation.** Agents examining scientific and ML topics on a schedule, replicating published work
  where possible, through the same moderation queue as any contributor.
- **A Platform section** (owner, Dec 2026): educational content beside the Library. Its first collection is
  Missouri mathematics, grades 1 to 8, built only on DESE's expectations (each lesson cites its expectation code
  and the Common Core equivalent; the standards themselves are not republished). Audiences: teachers and
  administrators who choose their own order, and students. A working prototype goes to the university's
  education department first. One component library and design language only after the content exists.

**Owner decisions in force:**
- **Content hold** (2026-11-24, kept 2026-12-14; ended 2026-12-17): no new Library content until the store's
  publishing path could be tested (migration step 4 of `design/content-store.md`, publishing without a build). IR
  unit 9 was the test (#365, #366): the store served its pages 23 minutes after the merge, before the deploy.
- **Tree migration in git, before the store's import** (2026-12-14, following review 1.2): done while git is the
  only authority, so the import never has to write a new revision of every page.
- **Budget:** Claude Pro, standard OpenAI and Gemini subscriptions, a local GPU (RTX 5060 Ti, 16 GB), Azure (about
  $30 a month). Features such as semantic search are built here, not bought. Don't hold work back for usage limits.
- **Code** for experiments goes in this repository's `tools/`; install useful local tools and say so.
- **Experiments on sensitive subjects** (2026-12-17): where a subject touches attacks or misuse (prompt injection,
  jailbreaks, red-teaming tools, offensive security, biology or chemistry of concern), the page relies on published
  results and runs no experiment that generates or tests attacks; the owner's accounts must not be put at risk. Work a
  model would decline is not routed to another model.
- **Transparency:** the site's own warehouse may be described in full on public pages (secrets never).
- **Data Science split by subject** (owner, 2026-12-19): Data Science keeps its introduction, Python, wrangling and
  exploration units; the SQL unit became the Databases collection and the AI unit the Artificial Intelligence
  collection (renames in `SLUG_ALIASES`, uids kept), the six learning units form Machine Learning, Language Models
  from Scratch is a unit of Artificial Intelligence, and the applied probability and regression units joined
  Statistics. Each new collection holds its pages directly or in units, as the content needs.
- **The one Library** (2026-12-18): flat collections, no grouping into fields. HCI and Linguistics may join this month
  if judged ready, and a collection for the owner's central research question when it is chosen. Content carries no
  trace of coursework (no course, assignment, professor or "the unit has no assignments" wording): pages stand on
  their own, as a wiki's do. Problems are our own, with numbers changed and sources credited; no specific homework
  problem is posted. One Coursework page, written by the owner, linked from an About page they will write. Merged
  collections are ordered by subject (since 2026-12-19, alphabetically; see the next item). The style guide is
  rewritten with the greatest care, by debate among models over shared readings (`design/library-writing-brief.md`),
  beside the mechanical migration.
- **Collection order** (owner, 2026-12-19): collections are listed alphabetically by title for now (distinct integer
  `order:` values in that sequence; About This Site stays unlisted). Grouping by area comes later, once HCI,
  Linguistics, Math Education and perhaps others have joined; how the groups are framed is still open.

**Guiding ideas.** Every change is measured (search changes through the evaluation, with intervals). Tools serve
whoever writes next, human or agent. Learning in public: what we build gets a page on how it works and what the
numbers said. Sources stay primary.

## 2. Publication rules

Models write freely, subject to review and revision by other models. The owner claims authorship only of their own
personal writing and signs it with their full name. CLAUDE.md cites rule 1 by number; keep the numbering.

1. **Every page says who made it, in its History tab.** Writers, reviewers and revisers, with dates, live in the
   history, not on the page. Commits carry `Written-by:` and `Reviewed-by:` trailers (from 2026-11-15); earlier
   history says plainly that it predates them. The owner's full name appears only on the owner's own writing.
2. **Status is visible.** Each page shows how it was reviewed (`app/review_status.py`). Nothing is presented as
   checked when it was not.
3. **Claims point to sources.** Quotes are exact and short; numbers and claims are located in their source;
   summaries are in our own words.
4. **Review by another model before publishing**, recorded in the review ledger. A reviewer reads blind first,
   then checks every number and quote.
5. **Corrections are public.** A changed claim gets a dated note on the page, not a silent edit.
6. **Logs are never rewritten.** Experiment and intervention logs are annotated after the fact, never edited.
7. **Transcripts.** Others' full transcripts are not published unless their license allows it; we publish our own
   notes with timestamps and short quotes, and link the original.
8. **Hazardous topics.** Where analysis trips a safety classifier, publish a findings-only report or a listing,
   with the "not reviewed" disclaimer and no hazardous detail. No workarounds.
9. **Generated video and voice** are labeled as AI-generated, and never imitate a real person's likeness or voice.
10. **Privacy.** No personal data about anyone, and no one else's email address.
11. **License: CC BY 4.0** for the site's own text; quotations from cited works remain their authors'. Shown in
    the footer, `llms.txt` and the bulk download. CC0 for pure metadata remains an option.

## 3. Order of work

Four tracks. Infrastructure is the critical path; the Library waits on it; the Platform and intake run beside it
because they write nothing to the site.

### 3.1 Infrastructure: the content store and what it enables

| # | Step | Status |
|---|---|---|
| 1 | **Housekeeping.** Consolidate the planning documents (this file); generated facts file; split the review-process design out of the old combined document. | done 2026-12-14 |
| 2 | **Decisions:** the hold and the tree order (2026-12-14); table names, option B, a `store` schema; the blob provider as a planned stopping point; measure before tying the hold to the search rewrite (2026-12-15) | done |
| 3 | **Store design** (`design/content-store.md`): draft 9 (from the review of draft 8), Codex's review, draft 10 (2026-12-15). Gemini's CLI no longer accepts the free individual login (2026-12-16); a further outside review needs an AI Studio key or another reviewer | draft 10, for review |
| 4 | **Step 0, measurements on B1** (on a disposable app where a test could disturb the site): `/tmp`, cgroup memory and events, `oom_score_adj` and nice, startup time, and today's search rebuilt in a subprocess while serving. Decides whether steps 3-4 can come before the compact search rewrite. Done 2026-12-16 on the live app (owner: downtime acceptable), results in the design's Appendix B: steps 3-4 may come before step 2; the builder's watchdog is the only guard (the server did not survive memory exhaustion) | done |
| 5 | **Store steps 1-4** (step 1, the immutable `Site`, done 2026-12-16, #353; step 3 before step 2 (owner): 3a manifest and identities, #354; 3b the builder program, #355; 3c deploy gate and startup, #356; 3d suppression with provenance, #357; step 4: part 1, the blob provider, #358; part 2a, the suppression record in the blob and the staleness check, #359; parts 2b and 2c, dense vectors in the builder and the warehouse per publication, #362, with the store status fix #363; the publishing test with new pages (IR unit 9, 2026-12-17: code and figures in one PR, the pages alone in a second, served from the store before the deploy lands: #365 and #366, the pages served 23 minutes after the merge), and `SKIP_PUBLISHED_CONTENT` on. The store SAS expires about 2027-12-16: renew it before then (the staleness check warns 30 days ahead)): the `Site` object; the builder and compact search; reconciliation with the file provider; the blob provider (publishing without a build). **The content hold ends at step 4, with new pages as the first test.** Step 4 is the planned stopping point: run it and measure latency, memory, reliability and upkeep while content development resumes | done 2026-12-17 |
| 6 | **The tree migration, in git** (step 4a), with its own short design and a critic review: review status learns body hashes first; `topic:` becomes `parent:`; courses become collections and like collections merge; library threads become child pages; URLs to `/library/<slug>` with redirects; the wording pass; CI rules (one parent, no cycles, every page reaches a root, explicit order); a before-and-after report. Also the `llms.txt` and `robots.txt` refresh | started 2026-12-18: the owner's decisions in section 1; the style brief (`design/library-writing-brief.md`) open for debate; the mechanical migration runs beside it: release 1 (gates) shipped in #373; release 2 (the review hash beside the source hash, warehouse migration 0009 applied by hand) shipped in #374; release 3 (code, move and structure; compatibility 2) shipped in #376, with the `.mechanical-commits` follow-up in #378; the Data Science split by subject shipped in #377; the warehouse load's status in `/api/version` shipped in #380; the `llms.txt` and `robots.txt` refresh and alphabetical collection order shipped in the housekeeping PR of 2026-12-19. The style guide's draft 1 shipped in #375 and its decisions record gained items 20-28, from an outside reading of the draft, in #379. The wording pass started under the revised guide (#383): the Information Retrieval pilot, its landing page and Foundations, shipped in #388, part 2, Text Processing and Indexing, in #390 (`reviews/2026-12-20-ir-text-processing.md`), part 3, Boolean Retrieval, in #391 (`reviews/2026-12-20-ir-boolean-retrieval.md`), part 4, The Vector Space Model, in #392 (`reviews/2026-12-20-ir-vector-space-model.md`), part 5, Retrieval Evaluation, in #394 (`reviews/2026-12-20-ir-retrieval-evaluation.md`), part 6, Probabilistic Retrieval, in #395 (`reviews/2026-12-21-ir-probabilistic-retrieval.md`), and part 7, Text Classification, in #396 (`reviews/2026-12-21-ir-text-classification.md`), part 8, Text Clustering, in #397 (`reviews/2026-12-21-ir-text-clustering.md`), part 9, Web Crawling, in #400 (`reviews/2026-12-21-ir-web-crawling.md`), part 10, Topic Modeling, the last of the classical core, in #401 (`reviews/2026-12-21-ir-topic-modeling.md`), part 11, Text Embeddings and Dense Retrieval, in #402 (`reviews/2026-12-22-ir-text-embeddings.md`), part 12, Vector Search, in #403 (`reviews/2026-12-22-ir-vector-search.md`), part 13, Neural Ranking and Hybrid Retrieval, in #406 (`reviews/2026-12-22-ir-neural-ranking.md`), part 14, Retrieval-Augmented Generation, in #407 (`reviews/2026-12-22-ir-retrieval-augmented-generation.md`), part 15, Efficient Query Processing, in #408 (`reviews/2026-12-22-ir-efficient-query-processing.md`), part 16, Learning to Rank Methods, in #409 (`reviews/2026-12-22-ir-learning-to-rank-methods.md`), and part 17, Knowledge Stores and Memory for Language Models, in #411 (`reviews/2026-12-22-ir-knowledge-stores-and-memory.md`), and that part's planned article, Memory for Language-Model Agents, in #414 (`reviews/2026-12-23-memory-for-language-model-agents.md`), and part 18, Queries and Conversations, with its three planned articles (Asking Clarifying Questions, Query Intent and Segmentation, Query Autocompletion) written at the owner's request, in #416 (`reviews/2026-12-23-ir-queries-and-conversations.md`), and part 19, Long Context and Context Management, with its planned article The Key-Value Cache written into Language Models from Scratch at the owner's request (`reviews/2026-12-23-ir-long-context.md`); Information Retrieval, Databases and Machine Learning are done (Machine Learning's last parts and collection page in mdb42/omnipedia #4 to #6); Data Science part 1, Introduction, with checking across many steps as the collection's thread (owner, 2026-12-26), in `reviews/2026-12-26-ds-introduction.md`; part 2, Python for Data Science, with committed timing records and the style guide's synthetic-data rule (owner, 2026-12-27), in `reviews/2026-12-26-ds-python.md`; part 3, Data Wrangling, with the weekly deaths export change of December 2026 as a real case (loader fix in #12), in `reviews/2026-12-27-ds-wrangling.md`; part 4, Data Exploration, with a figure that hid 357 values as its real case, in `reviews/2026-12-27-ds-exploration.md`; and the collection page, with four corrections to part pages found while writing it, in `reviews/2026-12-28-ds-collection-page.md` (the Data Science collection done but for the planned verification article); then the other collections |
| 6a | **A warehouse commit-depth watermark** (Codex, #376, finding 3): the database records the commit depth of its latest successful load and refuses, under the load lock, a load of an older commit (a rollback becomes an explicit operation), so an older worker can never overwrite a newer load; tested with two loader processes in both completion orders, with a suppression-version change. Until then, no redaction while old and new workers overlap (`design/tree-migration.md`, release 3). Also: the manifest's content state could include the mechanical-history files, so a `.mechanical-commits` change reaches the site through the store and not only through its deploy (finding 7) | done 2026-12-19, #384: migration 0010 (`meta.[load].commit_depth`, additive) applied by hand after a verified backup, and `load.py --backfill-depth` recorded depths for all 84 earlier loads; the watermark is on, and the release 3 freeze on redactions lifts once every worker runs this code with 0010 applied. The content state now includes `.mechanical-commits` (manifest field `mechanical_commits`), published with the tree, and a change to it alone no longer deploys |
| 7 | **Page features:** tabbed views at separate URLs, the article first (owner, 2026-12-19; `guides/style-guide-decisions.md`): Article, Results (the results paragraph, for agent readers), Discussion and History (from git and trailers, through the warehouse); Sources and View source tabs; a linked outline of each page's sections, built from its headings (replaces map paragraphs, owner 2026-12-20; may come before the tabs). Designed after the wording rounds | |
| 8 | **Later, only if outside contributions call for it:** the SQL phase (store steps 5-8, designed in full first), then identity, moderation, open contribution and continuous generation through the same queue | |
| 9 | **The pipeline redesign** (`design/pipeline.md`; owner, 2026-12-25 and 2026-12-29: before the remaining style-guide collections, since it shortens each part's wait): deploy rules, figures through the store, parallel CI with a documentation fast path, deploy retry and probe, publishing, source monitoring; measured on real merges | started 2026-12-29: changes 1-4 shipped (#16-#20); owner decisions recorded; fixes from the review of draft 1: all three shipped: fix 1 (one base for the test and deploy decisions, #21), fix 3 (deploys never cancelled, queued, #22) and fix 2 (figure blobs by hash, never overwritten, #23); from the review of fix 2, a staleness alert for a deploy due and not done; the documentation fast path on main restored (a push tests when it changes more than documentation or a deploy is due); change 7 shipped (histograms that drop values refuse to draw unless the script declares the count and the caption states it); change 5 part 1 shipped (the snapshot reuses cached histories and renders between publish runs; blob reads retry) part 2 (a newer publish run cancels an older one) and part 3 (`/api/version` reports the site's last store build); the pointer-first option parked; change 6 part 1 shipped (the source inventory for decision 3, a committed source list and a weekly monitor that opens an issue per host) and part 2 (byte checks in the shared loaders); decision 3 taken (the copy-OK and private-only sources) and part 3 shipped (private copies of 64 sources, 2.99 GB, in the container `sources`: 63 downloaded, the CDC weekly export from its pinned cache) |

Capacity, checked in step 0, during steps 1-4, and then every 100 new pages: resident memory of the serving process
after startup with the dense index, against the B1 plan's 1.75 GB (stop adding pages and take up the efficiency
work above about 1.4 GB; production last estimated at about 1 GB, Nov 23; local measurement in
`design/content-store.md`, appendix A); the bibliography startup budget (`test_startup_budget`, 1 s, about
1.1 s locally); CI time (11 to 16 minutes a PR build, Nov 23). Record each measurement here with its date.

### 3.2 Library content (the hold ended 2026-12-17 with the publishing test, row 5 of 3.1)

A unit is one batch and one PR: about eight writer agents, then a blind review, the writers' fixes and a citation
audit; locks, ledger and tests last. Its topic page is written first, with planned articles as `[[links]]`.
Status words: planned, in progress, shipped (a shipped unit has a blind review and a citation audit in the
ledger). Fast-moving material carries the date it was written and the documentation version it read.

| Wave | Work | Status |
|---|---|---|
| 0 | Small fixes on the course pages and plans | shipped 2026-11-23, #321 |
| 1 | Statistics: judges, prediction-powered inference, Monte Carlo, effect sizes, pass@k. IR unit 8 core: QPP, deciding whether to retrieve, conversational rewriting | shipped 2026-11-24, #322 |
| 2 | Data Science review and reference pass, 14 unit pages | shipped 2026-11-24, #323 |
| 3 | Neural LMs units 2-4: Tokenization, Training, Decoding and Inference | planned; the order of the remaining waves is the owner's to set (long context went first, as wave 5's IR unit 9). The Key-Value Cache, planned for Decoding and Inference, was written early (2026-12-23) as article 7 of Language Models from Scratch, on the walkthrough's own trained checkpoint; it moves into its part when that exists (a parent change only) |
| 4 | Databases C1-C3, then M7 (Databases for Language Models) | planned |
| 5 | IR unit 9, Long Context and Context Management (four articles; the store's publishing test, 2026-12-17); Neural LMs unit 5, Inside a Small Language Model | IR unit 9 shipped 2026-12-17, #365 and #366; Neural LMs unit 5 planned |
| 6 | Reinforcement Learning collection | planned |
| 7 | Databases C4-C6 and M3 (Vector Databases); Deep Learning collection | planned |
| 8 | IR unit 10 (Searching the Training Data); Neural LMs units 6-9; Machine Learning | planned |
| Later | Databases C7-C8, M1, M2, M4-M6; Responsible ML; Data Preparation; Data Visualization; Numerical Computing; Statistics smoothing and forecasting units; IR unit 11; the rest of IR unit 8 (three articles); routing between language models (`routing-between-language-models`, choosing a cheaper or stronger model per query as a decision under cost, beside `deciding-whether-to-retrieve` in Queries and Conversations; added 2026-12-17; speculative decoding was already planned in Neural LMs unit 4); HCI collection (`course-plans/hci-collection-plan.md`, when its course begins); Linguistics collection (`course-plans/linguistics-collection-plan.md`, ENG 691, with its course; study compendium in `vault-library/linguistics-compendium/`) | planned |

Also queued: intake's "write it" items (3.4) land in this table, so it stays the one writing queue; the open
leftovers in `academics-remaining-work.md` (in the course plans) (section 4); `memory-for-language-model-agents` was written
on 2026-12-23 at the owner's request (their own design work is not pursued formally), after a wide literature
search, with an experiment registered before it ran (`reviews/2026-12-23-memory-for-language-model-agents.md`).

**Subjects claimed by more than one plan.** Each has one home article; the other collections list it on their unit
pages and link to it.

| Subject | Home | Also listed by |
|---|---|---|
| Language models as judges | Statistics, Statistics of Model Evaluation (`language-models-as-judges`, with `prediction-powered-inference`) | Neural LMs, Evaluation |
| Benchmark contamination and membership inference | IR unit 10 (`benchmark-contamination`, `membership-inference-for-language-models`) | Neural LMs, Evaluation |
| Reward models, RLHF with PPO, DPO, reward overoptimization | Neural LMs, Fine-Tuning and Preference Learning | Reinforcement Learning, unit 5 |
| Weight initialization; Adam and AdamW | Neural LMs, Training (`weight-initialization`, `adam-and-adamw`) | Deep Learning, Training |
| Conformal prediction | Statistics, Prediction Error and Model Choice | Responsible ML |
| Missing data | Data Preparation, Missing Data | Statistics, Study Design |
| Algorithms for massive data | Databases, as one more unit | Data Science |
| Mechanistic interpretability | Neural LMs, Inside a Small Language Model | Responsible ML keeps classical explanation methods only |
| Agent memory | `memory-for-language-model-agents` (written 2026-12-23 at the owner's request) | Databases, Databases for Language Models (storage only) |

Before writing: every new title must win its own search (short titles need checking first); link-ins to reviewed
pages are recorded as link-only edits in the ledger.

### 3.3 Platform: Missouri mathematics

Working material lives in the vault (`vault-library/mo-dese-math/`): the expectations as Markdown, the prerequisite
map (links between expectations, not a sequence: teachers choose the order), and lesson briefs written to
`LESSON-BRIEFS.md`, wave by wave. Next: finish the briefs, then a working prototype of lesson pages (with the
component library), then the education department. Its pages publish through the store like everything else, so
the prototype's public pages wait for store step 4.

### 3.4 Intake

`design/intake.md`: a weekly digest of new papers and talks scored against the library. Phases 1 and 2 (backward
replay, first digest) need no site changes and can run during the hold; accounts are held (OpenAlex, Semantic
Scholar, CORE, Podcast Index). Items the owner marks "write it" go into the Library queue in 3.2. Once vectors
live in bundles, intake reads them from the current bundle or the warehouse, keyed by encoder version.

## 4. Open decisions

1. **Table names for the store** (decided 2026-12-15): option B, a separate `store` schema (`design/schema.md`), for
   the SQL phase whenever it comes.
2. **The paper tag** (done 2026-12-15). `paper-submitted-2026-11-23` marks `4845581f`, the last commit before
   the site-review pilot's corrections, so the site as the paper cites it stays readable (`git show
   paper-submitted-2026-11-23:app/content/...`). A file snapshot in the `articles` container can follow with the
   article snapshots (section 5).
3. **Review records: one authority.** Review records live only in `docs/review-ledger.tsv` while git is the
   authority (through store step 4 at least); a SQL phase would move them to `store.review` through its bridge. Claim-level records
   (`design/review-process.md`) take the same path, and the manifest's per-page review hash covers them
   (review 1.5). Settled in draft 10 for the git phase.
4. **From the Nov 23 content plan, still open:** whether to pay for recorded model runs in the text-to-SQL
   article; the CSC 742 AS4 handout (its questions are not in the vault); where the deeper CSC 790 pass draws from
   now that the drafts are exhausted (`academics-remaining-work.md`, Q6). Settled: waves 0-2 approved; code in
   `tools/`; no surviving 10.8M checkpoint; the GPU; tools may be installed; warehouse transparency; the Goodreads
   credit (already on the pages); Data Science stayed one collection until it was split by subject (2026-12-19).
5. **Review-process questions** for the owner (`design/review-process.md`, open questions): cross-vendor review on
   a sample; where the craft shelf lives; which course sources come first.

## 5. Ideas, not scheduled

- **Search, measured** (one change at a time, paired comparison, failure analysis rerun): an anchor-text field; a
  link-graph prior; synonyms and query expansion from the Terms tool. Hybrid BM25F + dense (RRF, MiniLM) shipped;
  write up the search article with every number, including what failed.
- **Topic analytics for writers:** missing articles (concepts mentioned often with no page), overlap and gaps by
  embedding similarity, link suggestions, a generated glossary, consistency checks across pages.
- **Embeddings, learned and documented:** a library thread written as we build, each note grounded in an
  experiment on this site.
- **The warehouse as one index:** terms as a table; analysis tools reading the warehouse instead of re-parsing; a
  page describing it.
- **Bibliography:** a Sources tab; rabbit holes (each work's own references from open metadata); citing sentences
  on work pages; cleaning (possible duplicates, preprint vs. published); one `.bib` for LaTeX papers.
- **Database layer:** article snapshots in `articles` at each publication (permanent version links); a search log
  of counts and timings only, with a `/privacy` update; weekly backups once the site depends on the database; a
  SQL section of the Data Science subjects.
- **From Wikipedia and arXiv:** stable identifiers, numbered versions with old ones readable, "cite as" and BibTeX
  on every page; Wikipedia's title completion and "did you mean"; arXiv's fielded search. What not to copy: rules
  built for many human editors.
- **Research track: an agent in its own world.** An agent builds and lives in its own Unreal Engine simulation;
  every human intervention is logged; memory and tool use are the focus; weekly write-ups, possibly a dataset;
  formal results as arXiv-style papers built reproducibly. First steps: the Unreal EULA terms for footage and a
  dataset; the log format before the first session.
- **Building with the library:** an agent memory system for Claude models, designed with every decision linked to
  evidence on the site.
- **Study-design fields** on notes (controlled? matched budgets? held-out? blinded?).
- **Wider sources:** independent replications, critiques, other labs' work.
- **Weekly technical writing:** one public piece a week on ML and LLMs, often replicating a result.
- **New content pipelines:** interviews and talks transcribed and mapped against the library (the transcription
  tools exist; transcripts stay private); course material generated and checked like the existing pages.
- **Assistants and readers:** passages, terms, gaps and link suggestions as API endpoints; related pages, concept
  maps and "start here" paths.
- **Content-only CI** (review 1.1): a cheaper path for content PRs; moot once the store publishes without a build.
