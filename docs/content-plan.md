# Content plan

Status: DRAFT for the owner's approval, 2026-11-23. Once it is approved, this file is the master list of planned
work across the site. Each area's detailed plan is in `docs/course-plans/`. Change the status of an item here when
it ships, and record its review passes in `docs/review-ledger.tsv` as usual.

## How the plan works

- **One master order.** The areas below each have their own detailed plan. This file decides which comes first and
  which area owns a subject that several plans claim.
- **A unit is one batch and one PR**, as with the Statistics and Information Retrieval units: about eight writer
  agents, then a blind review, the writers' fixes and a citation audit; locks, ledger and tests last. When a unit
  starts, its topic page is written first, with its planned articles as `[[links]]`. Those links render as plain
  text until the articles exist.
- **Status words:** planned, in progress, shipped. A shipped unit has a blind review and a citation audit in the
  ledger.
- **Fast-moving material** (products, standards, recent methods) carries the date it was written and the version of
  the documentation it read.

## Detailed plans

| Area | Plan | Size proposed |
|---|---|---|
| Statistics (16 units, shipped) | `course-plans/statistics-collection-plan.md` | done; additions below |
| Information Retrieval (units 1-7 shipped) | `course-plans/ir-beyond-course-plan.md`, `course-plans/library-demand-survey.md` | units 8-11, about 20 articles |
| Demand across the site | `course-plans/library-demand-survey.md` | about 25 articles, ranked |
| Data Science as backbone | `course-plans/data-science-backbone-plan.md` | review pass over 76 articles; 7 new collections, 37 units, about 178 articles |
| Databases | `course-plans/databases-collection-plan.md` | 15 units, 89 articles |
| Neural Language Models (from Language Models from Scratch) | `course-plans/language-models-collection-plan.md` | 8 new units, about 52 articles |
| Academics courses | `course-plans/academics-remaining-work.md`, `mth-532.md`, `mth-645.md` | small fixes; a few articles |

In all, about 350 new articles and about two million words. At the pace of IR unit 7 (15 pages in a day of work),
that is many months of work, so the order matters more than the total.

## Subjects claimed by more than one plan

Each subject has one home article; the other collections list it on their unit pages and link to it.

| Subject | Home | Also listed by |
|---|---|---|
| Language models as judges | Statistics, Statistics of Model Evaluation (`language-models-as-judges`, with `prediction-powered-inference`) | Neural LMs, Evaluation |
| Benchmark contamination and membership inference | IR unit 10, Searching the Training Data (`benchmark-contamination`, `membership-inference-for-language-models`) | Neural LMs, Evaluation (its `contamination-and-memorization` is dropped) |
| Reward models, RLHF with PPO, DPO, reward overoptimization | Neural LMs, Fine-Tuning and Preference Learning | Reinforcement Learning, unit 5 (its page lists these and keeps only general RL articles) |
| Weight initialization; Adam and AdamW | Neural LMs, Training (written first; generic slugs `weight-initialization`, `adam-and-adamw`) | Deep Learning, Training |
| Conformal prediction | Statistics, Prediction Error and Model Choice | Responsible ML |
| Missing data | Data Preparation, Missing Data (the unit starts with mechanisms and multiple imputation) | Statistics, Study Design |
| Algorithms for massive data (reservoir sampling, Bloom filters, sketches) | Databases, as one more unit | Data Science |
| Mechanistic interpretability | Neural LMs, Inside a Small Language Model | Responsible ML keeps classical explanation methods only |
| Agent memory | `memory-for-language-model-agents`, owner's own article | Databases, Databases for Language Models (storage only) |

## Progress

| Wave | Status | PR |
|---|---|---|
| 0 | shipped 2026-11-23 | #321 |
| 1 | shipped 2026-11-24: Statistics (judges, PPI, Monte Carlo, effect sizes, pass@k); IR unit 8 core (QPP, deciding whether to retrieve, conversational rewriting; three unit-8 articles still planned) | #322 |
| 2 | shipped 2026-11-24: all 76 Data Science articles reviewed, 14 unit pages; collection page unchanged apart from linked section headings | #323 |
| 3 onward | **on hold (owner, 2026-11-24)** until the content store is in place (`docs/content-store-design.md`, migration step 4 in drafts 7 and 8, when publishing needs no build; proposed, owner to confirm), so pages are imported once; then reassess the order (agent memory and long context first was proposed) | |

## Order

Each wave is about one batch at a time. A later wave can start while an earlier one is in review.

| Wave | Work | Why here |
|---|---|---|
| 0 | **Small fixes, one PR.** Stale text on the MTH 532 course page and in `mth-532.md`; the CSC 742 hill-climbing article, whose report and code are in the vault after all; the CSC 742 course page Projects section; Slutsky's theorem in a title or glossary; refresh the CSC 790 course page. | Cheap, and they correct what the site says now |
| 1 | **Statistics additions:** `language-models-as-judges`, `prediction-powered-inference`, `monte-carlo-integration-and-importance-sampling`, `effect-sizes`, `pass-at-k`. **IR unit 8** core: `query-performance-prediction`, `deciding-whether-to-retrieve`, `conversational-query-rewriting`. | The site's largest unmet demand (about 60, 49 and 21 linking pages), and unit 8 is closest to the site's purpose |
| 2 | **Data Science review and reference pass**, in batches, with its 14 unit pages and worked problems. | Its 76 articles were never reviewed and everything planned below links down to them |
| 3 | **Neural LMs units 2-4:** Tokenization, Training, Decoding and Inference. | Builds on the owner's own build; fills the gap in neural training that the RL and Deep Learning plans also need |
| 4 | **Databases C1-C3, then M7** (Databases for Language Models, except agent memory storage). | Foundations, then the part that serves the site's purpose; the site's own warehouse as case study |
| 5 | **IR unit 9**, Long Context and Context Management; **Neural LMs unit 5**, Inside a Small Language Model. | Demand (about 40 pages) and the owner's research interests |
| 6 | **Reinforcement Learning** collection (bandits, MDPs, model-free, policy optimization; unit 5 links to Neural LMs). | Named on 78 library pages with no definition |
| 7 | **Databases C4-C6 and M3** (Vector Databases); **Deep Learning** collection. | The bridge to IR's vector search; then the remaining neural gap |
| 8 | IR unit 10 (Searching the Training Data); Neural LMs units 6-9; Machine Learning. | |
| Later | Databases C7-C8, M1, M2, M4-M6; Responsible ML; Data Preparation; Data Visualization; Numerical Computing; Statistics smoothing and forecasting units; IR unit 11 (Retrieval Beyond Plain Text); the rest of IR unit 8. | |

`memory-for-language-model-agents` stays the owner's, written whenever their agent-memory design work is ready;
12 pages already link to it.

## Capacity checks

Adding about 40% more pages puts load on the hosting, and these checks keep it from causing an outage:

- **Memory.** One gunicorn process uses about 1 GB of the B1 plan's 1.75 GB (pages, search index, dense vectors,
  bibliography). Before wave 3 and then every 100 new pages, measure the process's memory after startup (with the
  dense index) and record it here. Stop adding pages and take up the efficiency work if it passes about 1.4 GB.
- **Bibliography startup budget.** `test_startup_budget` allows 1 s and takes 1.1-1.2 s locally; it passes in CI
  with an unknown margin. Decide before it fails in CI: raise the budget deliberately or make that step faster.
- **CI time.** A PR build takes 11-16 minutes, and the deploy re-encodes every passage for dense search. Record it
  with the memory figure.
- **Search titles.** Every new title must win its own search; short titles ("Key-Value Cache") need checking
  before writing.
- **Review records.** Link-ins edit pages that were already reviewed. Note them as link-only edits in the ledger
  so the later review-history work can tell them apart.

## Questions for the owner

Most decisions can follow the recommendations in the detailed plans. These need the owner:

1. **This order and the ownership table.** Approve them, or say which area should come first.
2. **Data Science split:** seven new collections, or five (Numerical Computing folded into Data Preparation and
   Responsible ML into Machine Learning)?
3. **Neural Language Models:** the collection's title; whether experiment code goes in this site's `tools/` or in
   `ml-demos`; whether the trained 10.8M-parameter checkpoint from the build still exists; 10 seeds instead of 30
   for training comparisons on the 0.8M-parameter models (30 do not fit in an hour).
4. **Compute:** is a local GPU available for Deep Learning and RL experiments, or should smaller datasets (MNIST,
   CartPole) stand in on CPU?
5. **Worked problems** where a course had no assignments: textbook exercises (ISLR, *Database System Concepts*),
   credited and solved anew, or worked examples on the site's own data?
6. **Databases:** install DuckDB and PostgreSQL with pgvector for local experiments; how much of the site's own
   warehouse may be described on public pages; whether to pay for recorded model runs in the text-to-SQL article.
7. **Academics:** the CSC 742 AS4 handout (its questions are not in the vault); for the CSC 790 term project,
   the Goodreads repository and how to describe the teammate's part.

The detailed plans hold further, smaller questions; each has a recommendation.
