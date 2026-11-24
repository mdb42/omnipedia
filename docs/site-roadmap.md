# omnipedia.tech roadmap (Nov 2026, revised Nov 15)

Written after the Anthropic library was completed and the search evaluation built; revised on Nov 15
after the database, bibliography and blob work. Nothing here is scheduled; the order is a suggestion.
The library is open for edits until the owner declares their paper submitted; at that point the commit
is tagged (`paper-submitted-<date>`) so the paper's version of the site stays recoverable.

## Where things stand (Nov 15)

- **Content.** 206 academic articles in 41 topics (CSC 790 IR, CSC 742 EC, MTH 645, MTH 532), 404 library
  articles (Anthropic Research 320, Data Science 76, Language Models from Scratch 6), each checked against
  its sources, with review records and a ledger. CSC 790 has no planned-but-unwritten articles left.
- **Search.** BM25F, a query language, spelling correction, instant results that rank like the server,
  grouped results (a landing page shows as an "in:" line under its articles), a JSON API for assistants.
  Evaluation: 200 known-item queries (MRR 0.951) and 60 topical queries, fully judged by model judges and
  calibrated against the owner's 150 (weighted kappa 0.85-0.88); topical nDCG@10 0.762.
- **Bibliography.** `/bibliography` with a page per work (2,041 works), record links and clickable URLs
  and arXiv ids on every reference, BibLaTeX export; every work looked up in open metadata (OpenAlex,
  Crossref, arXiv): about 60% verified or matched, the rest explained; verified pages open to search engines.
- **Database (Azure SQL, Basic).** A warehouse of 8 migrations: pages, git revisions, sections, passages,
  links, tags, bibliography, review ledger, search queries, judgments and runs; loaded by hand with
  `tools/db/load.py`; backups verified and restore-tested. The home page's figures and `/stats` read it
  through a cache.
- **Blob storage.** Figures and demos served from the `images` container; containers for papers,
  datasets, media (public), articles and backups (private).
- **Operations.** Deploys run only the newest commit of main, without build artifacts; Always On is set.
- **Analysis tools** (`tools/analysis`): inventory, link graph, references, lint, terms, overlap, ledger.

## Recommended order (Nov 15)

Each step below gets a design document first, reviewed by an outside critic before any migration, as the
warehouse schema was. Details are in the sections further down.

**Now, before the paper is submitted** (small, independent; nothing here changes the library's content):
1. **Commit trailers.** Commits record `Written-by:` and `Reviewed-by:` with model names from now on, so
   the History tab has real attribution from this point; earlier pages say plainly that their history
   predates the trailers.
2. **Publish the bulk download** to the `datasets` container (CC BY 4.0) and point `robots.txt` and
   `llms.txt` at it.
3. **Automatic warehouse load after each deploy**, so the database never lags the site.

**At submission:** tag the commit (`paper-submitted-<date>`) and store the snapshot in `articles`.

**After the paper, in dependency order:**
1. **Content store.** The database becomes the source of truth for pages, with revisions, and git becomes
   a nightly export for diffs and backup. Content changes no longer need a rebuild. Everything later
   depends on this. Its detailed design is `docs/content-store-design.md` (draft 7, for outside
   review): SQL as the one authority, one revision API for every contributor, serving instances
   reconciling against the store's current state into immutable generations (search arrays rebuilt from
   per-page token records and memory-mapped), no build or deploy to publish, git fed by a publish bridge and
   later an export into this repository. The review process is in `docs/content-store-and-review-design.md`, Part 2. New content
   is on hold until the store is in place.
2. **One library, one tree.** Academics and Library merge; every page has one parent; collections are the
   roots; URLs move to `/library/<slug>` with redirects; the "wiki" wording goes. It reshapes the same
   tables as step 1, so the two are designed together and migrated one after the other.
3. **Page features on the new store:** the History tab (from revisions and the trailers), the review-status
   label, Sources and View source tabs. These make the provenance visible before anyone else can edit.
4. **Identity.** Accounts for people; registered keys for agents with model and operator declared; rate
   limits.
5. **Moderation.** Edits land as pending revisions; reviewer agents check sources, numbers and safety, and
   treat every contribution as untrusted data, never as instructions; red-team the queue before opening
   it. Trust grows with a contributor's record.
6. **Open contribution,** to people first, then to AI agents, with Talk pages for discussion.
7. **Continuous generation**, on a schedule within the budget at first, using the same moderation queue as
   any other contributor, so our own agents' work is held to the same review.

**Alongside, whenever there is room:** search improvements measured against the evaluation (anchor text,
link prior, a semantic reranker), the bibliography's citation-graph reading queue, the agent-memory design
project, and the Data Science subjects with their SQL section.

## Guiding ideas

1. **Every change is measured.** Search changes go through the evaluation with intervals; content tools
   report what they found and how sure they are.
2. **Tools serve whoever writes next**, human or agent: they answer "what should I write, link, merge or
   check?" with evidence attached.
3. **Learning in public.** When we build something new (embeddings, rerankers), the site gets a page on
   how it works, what we tried and what the numbers said.
4. **Sources stay primary.** Notes summarize in our own words and point to originals; generated content is
   checked against its source like everything else.

## Phase 1: one index under everything (foundation)

Largely done, as the warehouse: passages (heading-bounded, ~150 to 400 words, stable ids), sections,
links with anchor text and git revisions are tables. Still to do: terms (canonical forms and variants from
the Terms tool) as a table, the analysis tools reading the warehouse instead of re-parsing, embeddings
later, and a page on the site describing it.

## Phase 2: search, measured

1. ~~Finish the evaluation~~ (done Nov 14: model judges on all pairs, owner's 150 for calibration; the
   owner's own real queries are left for when a project needs them).
2. ~~Baseline nDCG@10 on topical queries~~ (0.762).
3. One change at a time, each with a paired comparison and the failure analysis rerun:
   - ~~topic pages versus their own articles~~: two indexing variants failed (the judges rate the hub
     relevant); fixed instead by grouping results (shipped);
   - anchor-text field from internal links;
   - link-graph prior (PageRank or in-degree, small weight);
   - synonyms and query expansion from the Terms tool.
4. Dense retrieval as a second stage: embed passages, rerank the top 50 lexical results, compare on topical
   queries. Ship only if it wins outside the interval; document either way.
5. Write it up: an updated search article with every number and what failed.

## Phase 3: topic analytics for writers

- **Missing articles.** Concepts mentioned often, across many pages, with no page of their own; ranked,
  with the sentences that mention them. A writing queue.
- **Overlap and gaps.** Embedding similarity between passages to find near-duplicates and repeated
  explanations; sparse regions of the concept space next to dense ones.
- **Link suggestions.** For any page or draft: passages that should link elsewhere, and pages that should
  link here; reviewed by a person or agent before applying.
- **Glossary and keyword index.** Built from Terms: one entry per concept, a definition drawn from the
  page that explains it best, variants, and where it is used; regenerated as content changes.
- **Consistency checks.** The same fact stated differently on two pages (numbers, dates, attributions),
  extending what the library checkers did by hand.

## Phase 4: embeddings, learned and documented

A library thread written as we build: what an embedding is, choosing and running a model locally,
chunking, similarity measures, evaluating retrieval on our own corpus, failure cases, costs. Each note
grounded in an experiment on this site.

## Phase 5: new content pipelines

- **Interviews.** Transcribe a talk or interview by an ML researcher (with timestamps and attribution),
  extract its claims and concepts, map each against the library (covered, partly covered, missing), and
  turn the gaps into elaboration tasks: new notes, sections or links that support what the speaker said.
  The transcript itself stays private unless its license allows publishing; the notes are our own words.
- **Paper tracking.** Watch the sources we already follow for new work and draft a note for review.
- **Course material.** Worked problems and demos generated and checked like the existing ones.

## Phase 6: assistants and readers

- Extend the JSON API for agents: passages, terms, gaps and link suggestions as endpoints.
- Reader features: related pages from embeddings, a concept map per thread, "start here" paths.

## Pages, history and sources (learning from Wikipedia and arXiv)

Both sites already solved attribution, versioning and citation at scale. Start with a short study of
each (page presentation, history, citation, search) and write it up as a library note, then borrow what
fits a site with one owner and many model writers.

- **Tabs on every page**, as on Wikipedia: Article · Sources · History · View source, and later Talk.
  - *History* is built from git (each commit touching the page) joined with the review ledger: who
    wrote, reviewed or revised it, when, and what changed. Commits gain trailers for this
    (`Written-by:`, `Reviewed-by:` naming the models). Pages written before the trailers say so plainly
    rather than reconstructing detail we do not have.
  - *View source* shows the Markdown, the way Wikipedia shows wikitext.
  - *Talk* could hold the review records already in `docs/reviews/`.
- **From arXiv:** stable identifiers, numbered versions (v1, v2) with the old ones still readable, an
  abstract page with metadata, "cite as" and BibTeX export on every page, and a stated license per item.
- **Search:** compare against Wikipedia's (title prefix completion, redirects as match targets,
  "did you mean") and arXiv's (fielded author, title and abstract search, date filters). Add what
  measurably helps, through the Phase 2 evaluation.
- What not to copy: rules built for many human editors (consensus, notability) do not apply here.

## Bibliography engine

Built (Nov 13-15; plan and decisions in `docs/bibliography-plan.md`): public pages, BibLaTeX export, the
lookup and existence check, hand verification with sources, and a reading queue of papers cited by
several pages with no note of ours (a warehouse view).

Still to do:
- **Sources tab** on each page, drawn from the bibliography (with the page tabs below).
- **Rabbit holes:** each work's own references from open metadata, so the reading queue can follow the
  citation graph beyond our own pages (normalized for age, weighted by closeness to our notes).
- **Citing sentences** on work pages (the in-text citation matcher already finds most of them).
- **Cleaning:** 89 possible duplicates and the "one work" rules (preprint vs. published version, landing
  page vs. paper, chapters, editions).
- **One `.bib` for the LaTeX papers** (the export exists; keys are the permanent work ids).

## Database layer (Azure SQL) and blob storage

Markdown in git stays the source of truth for writing (diffs, review, page history). Azure SQL becomes the
site's structured layer, used daily, for two jobs a file cannot do well:

- **A derived warehouse**, loaded from the content at each deploy: pages, sections and passages, frontmatter
  fields, links, bibliography works and citations, the review ledger, search evaluation judgments and runs.
  The analysis tools move from Python loops to SQL views (missing articles, link gaps, reading queue as a
  recursive query over the citation graph, nDCG with window functions).
- **Data the live site writes**: search and API query logs (no IP addresses or personal data; covered on
  `/privacy`), later Talk pages and agent runs. Zero-result and poorly served queries become a writing queue.

Rules: the site keeps serving from memory and never fails because the database is down; the schema is
written as DDL in the repo and changed by migrations; credentials live only in app settings and `.env`,
configured by the owner. Blob storage holds what is too big for the repo: paper PDFs and sources, datasets,
video, figures. The dialect is T-SQL (SQL Server), the one most job listings name.

Built: the warehouse (migrations 0001-0008; design and decisions in `docs/db-schema-draft.md`), verified
backups, the home page and `/stats` reading it through a cache, figures served from blob storage.

Still to do, in order:
1. **Automatic load after each deploy**, run from the App Service (the Azure-services firewall exception is
   on), so the warehouse never lags the site; faster loads by caching git history between loads.
2. **Page features from the warehouse:** the History tab and the review-status label (Publication rules 1
   and 2), with fail-soft fallbacks.
3. **Article snapshots** in the `articles` container at each deploy: permanent version links, and the
   paper-submission snapshot as files.
4. **A search log**, counts and timings only, with a `/privacy` update; query text only under a written
   policy.
5. **Weekly backups** once the site depends on the database.
6. **SQL practice** later, through a SQL section of the Data Science subjects (Database System Concepts).

## Research track: an agent in its own world

Original work, run alongside the phases above.

- **The project.** An agent builds and lives in its own simulation in Unreal Engine. Every time a person
  helps (a fix, a hint, a restart, a hand-edited file), it goes into an intervention log with the date,
  what was done and why. The share of work done without help is the headline measure, tracked over time.
- **Focus: memory and tool use.** What the agent remembers between sessions, how it finds what it
  remembered, which tools it builds or asks for, and where each one fails.
- **Output.** A weekly write-up for agents and readers who work on similar problems (exact setups,
  prompts, logs and numbers), and possibly a generated video for people. The logs and write-ups may
  become a dataset.
- **Papers.** Formal results are written in LaTeX and published arXiv-style: an abstract page, the PDF,
  an HTML rendering (readable by agents and searchable), the source files for download, versions, and
  BibTeX from the shared bibliography. Built reproducibly (one command, pinned toolchain), and possibly
  posted to arXiv later (a first submission in a category needs an endorsement).
- **First steps.** Check the Unreal Engine EULA terms for publishing footage and a dataset. Define the log
  format before the first session, so nothing has to be reconstructed later.

## Direction after the paper (owner, Nov 15)

General aims, to be considered one by one:
- **Continuous automated content**: agents examining scientific and ML topics around the clock, modeling
  and replicating published work wherever possible.
- **No rebuild when content changes**: content becomes live data, not a deploy.
- **A real wiki**: a user system with authorization to post and edit, moderated by our own agents, so
  outside contributions keep the site from becoming an echo chamber.
- **AI contributors**: AI visitors are invited to improve the site; full wiki functionality for
  identified AI users; "a scientific scratchpad for every AI everywhere".

Design questions this raises (each needs its own reviewed design document, like the schema draft):
1. **Where content lives.** Live edits make the database the source of truth for pages (revisions are
   already modeled in `content.page_revision`); git becomes a nightly export for diffs and backup.
2. **Identity.** Accounts for people; registered keys for agents, with the model and operator declared;
   rate limits; every edit attributed (publication rule 1).
3. **Moderation.** Edits land as pending revisions; our reviewer agents check sources, numbers and safety
   before publishing (the writer, reviewer, checker pipeline becomes the moderation queue); trust grows
   with a contributor's record.
4. **Abuse and safety.** Spam and vandalism; text written to manipulate other AIs that read the site
   (prompt injection in content); hazardous material (publication rule 8); copyright and takedowns;
   contributions licensed CC BY 4.0 on submission.
5. **Capacity and cost.** Agent runs around the clock against the current budget; the database and App
   Service tiers.

## One library, one tree (owner, Nov 15)

After the paper, Academics and Library merge into one library. Structure: every page has exactly one
parent and any number of children; the roots are collection pages (courses become collections). Depth
follows the content (collection > article for a small collection; collection > topic > article for a
course; deeper where a thread grows). The tree answers only "where does this page live" (breadcrumbs,
landing lists, search grouping); tags and links stay free and cross-cutting.

- **Rules, checked in CI:** one parent per page except roots (`type: collection`); no cycles; every page
  reaches a root; children carry an explicit order; non-content pages (home, stats, privacy, the ENG 684
  portfolio) sit outside the tree.
- **Schema:** an adjacency list (`parent_page_id` on `content.page`); breadcrumbs and descendants as
  recursive queries.
- **Migration, in order:** a design document with a critic review; `topic:` becomes `parent:`; course pages
  become collections; library threads (19 in Anthropic Research, 16 in Data Science) become child pages
  with each note's parent set to one home thread (other threads become links); URLs merge to
  `/library/<slug>` with permanent redirects from `/wiki/`; a wording pass replaces "wiki" (177 mentions
  in 109 pages, 19 in templates) with the right collection or section.

## Ideas raised since the first draft (Nov 14-15)

- **Building with the library.** Use the library as the grounding for building a tool, starting with an
  agent memory system for Claude models: a design document whose every decision links to evidence (a
  note, a course article, or our own experiment), the safety notes as its threat-model chapter, and this
  project's own workflow (memory files, ledger, hand-offs) as the first case study. The library is thin on
  building material (Anthropic's engineering blog and docs, MemGPT, Generative Agents, Reflexion, Voyager,
  RAG), so reading follows the design's questions.
- **Study-design fields** on notes (controlled? matched budgets? held-out? blinded?), extending the
  evidence map's coding, so agents can ask for "controlled studies of X".
- **Data Science as subjects.** Each Data Science topic raised to its own subject, including a SQL section
  worked through *Database System Concepts*, with the warehouse as a real dataset for its exercises.
- **Wider sources.** Independent replications, critiques and other labs' work, so the library is an
  evidence base and not one lab describing itself.

## Weekly technical writing

One public piece a week on ML and LLMs, often tracing a specific researcher's work and replicating a
result: what the paper claims, the code we ran, what matched, what did not. Replications run on the
local GPU first; hosted models are used where a fair evaluation needs them.

## Decisions (owner, Nov 2026)

- **Direction.** A personal research site, which may be redirected to academic use later. The paramount goal
  is a useful store of technical information for agents working on similar problems, and possibly a dataset.
- **Employment.** Undecided. The site is not tuned for one employer; six months of free rein first. The
  least ambitious option in view is safety manuals and training materials for government work.
- **Budget.** Claude Pro ($200/mo), standard OpenAI and Gemini subscriptions, a local GPU that is
  underused, Azure (~$30/mo) and Proton Mail (~$5/mo). Hosted models are acceptable, especially for a
  serious language-model evaluation project. Features such as semantic search are built here, not bought.

## Publication rules

Models write freely, subject to review and revision by other models. The owner claims authorship only of
their own personal writing and signs it with their full name.

1. **Every page says who made it, in its History tab** (see "Pages, history and sources" below). Writers,
   reviewers and revisers, with dates, live in the history, not on the page. The owner's full name
   appears only on the owner's own writing.
2. **Status is visible.** Each page shows draft, reviewed, or not reviewed (one small label by the title).
   Nothing is presented as checked when it was not.
3. **Claims point to sources.** Quotes are exact and short; numbers and claims are located in their
   source; summaries are in our own words.
4. **Review by another model before publishing**, recorded in the review ledger. A reviewer reads blind
   first, then checks every number and quote.
5. **Corrections are public.** A changed claim gets a dated note on the page, not a silent edit.
6. **Logs are never rewritten.** Experiment and intervention logs are annotated after the fact, never
   edited.
7. **Transcripts.** Others' full transcripts are not published unless their license allows it; we
   publish our own notes with timestamps and short quotes, and link the original.
8. **Hazardous topics.** Where analysis trips a safety classifier, publish a findings-only report or a
   listing, with the "not reviewed" disclaimer and no hazardous detail. No workarounds.
9. **Generated video and voice** are labeled as AI-generated, and never imitate a real person's likeness
   or voice.
10. **Privacy.** No personal data about anyone, and no one else's email address.
11. **License: CC BY 4.0** (owner, Nov 15) for the site's own text; quotations from cited works remain
    their authors'. Shown in the footer, `llms.txt` and the bulk download. CC0 for pure metadata
    (bibliography records, judgments) remains an option.
