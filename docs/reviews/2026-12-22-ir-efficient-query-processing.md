# Information Retrieval, part 15: Efficient Query Processing under the revised guide (2026-12-22)

Part 15 of the Information Retrieval collection revises the part page and its six articles. It came after part 14
([2026-12-22-ir-retrieval-augmented-generation.md](2026-12-22-ir-retrieval-augmented-generation.md), #407). Parts are
merged one at a time (owner, 2026-12-21).

## Method

The method was the same as in parts 3 to 14. Every writer and reviewer was a Claude Opus 5.5 subagent: one writer and
one reviewer per page, with the same writer making the fix round. Part 14 added these lessons to the brief:

- Released code is a source at its pinned version: a page that describes an implementation (Lucene, a codec library)
  checks the claim in that version's code or documentation.
- Every comparison of methods on the same queries or seeds carries a paired test.
- A fix round that adds a proof, a derivation or a new result goes back to the reviewer for those parts.
- A speed claim names its counter or clock and its conditions.

**Scripts that check the page.** Every article script in `tools/experiments/query-processing/` ends by checking that
each value or table row it shows appears on the page (`qp_common`'s page check, or `chk`). Writers and reviewers ran
them in detached checkouts of the commit.

**Baseline.** The main session first ran every script on the base commit (32b1af83). Three failed, on one cause.
The site-index scripts read this site's pages as they were at commit 643484d, but they index them with the
working tree's search code. Commit 601ed5c2 later folded the Latin letters that NFKD leaves whole (ß, ł). That moved
the index from 472,166 postings to 472,168, and from 1,678,301 positions to 1,678,311.

With the asserts relaxed and `QP_DRAFT=1`, every other checked value and table row was unchanged: 103, 93 and 98
strings. The pages now give the new counts and say that the pages of 643484d were indexed by the current search
code. Modern Postings Compression also gives the old counts. The shared pass added `qp_common.site_check()`, which
prints a hash of the search code and stops with this explanation on any future drift.

**Re-checks.** Three fix rounds added new material and went back to their reviewers:
- Updating an Index's 318 + 280 split: no remaining must-fix.
- Modern Postings Compression's new worked problems: one remaining must-fix, a condition ("of 128") that the rewrite
  had dropped from the opening.
- Block-Max Indexes' corrected derivation and its new result on this site's queries: one remaining must-fix, a
  timing range taken from four of seven runs.

**Shared pass.** Besides `site_check()`, it added 13 cross-page checks, each in the script that computes the value,
and removed "unit" and `/wiki/` wording from the README, `qp_common.py` and one printed line.

**Final run.** Every script was run once more at the branch head, and all passed. Memos, reviews and diffs are in
`vault-claude/ir-efficient-query-processing-2026-12-22/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Efficient Query Processing | 887 | 3,910 |
| Dynamic Pruning with MaxScore and WAND | 10,466 | 11,765 |
| Block-Max Indexes | 7,107 | 9,029 |
| Modern Postings Compression | 9,547 | 10,885 |
| Updating an Index | 9,287 | 10,249 |
| Caching in Search Engines | 7,759 | 9,749 |
| Federated Search | 8,235 | 9,624 |
| Total | 53,288 | 65,211 |

Words are counted with `wc -w` over the whole file.

Values checked on the pages, before and after:

| Page | Before | After |
|---|---:|---:|
| Dynamic Pruning with MaxScore and WAND | 103 strings (failing at the site count) | 144, plus 6 cross-page |
| Block-Max Indexes | 93 (failing at the site assert) | 135 |
| Modern Postings Compression | 98 (failing at the site assert) | 167, plus 7 cross-page |
| Updating an Index | 64 chk sites | 74, plus section 6's per-seed asserts |
| Caching in Search Engines | 139 chk values | 141, plus section 7's per-seed and paired asserts |
| Federated Search | 185 chk values, 5 page strings | 192 and 16 |

Across the scripts, the lines with a check or `assert` went from 571 to 721.

Every results paragraph is within 130 words by the lint counter. The part page and the articles no longer use "unit"
as a structural level, and the scripts and README no longer mention a course or `/wiki/` paths.

## What the reviews found

The reviews found 40 must-fixes across the seven pages, plus 2 in the re-checks.

**Results paragraphs that dropped conditions to fit.** This was the largest class, with 11 must-fixes. Every results
paragraph ended at 127 to 130 words, and the conditions were what went:
- "with shared statistics", "under uniform sampling" and "ties broken alike" (Federated Search);
- the LRU setting and "under Poisson requests and changes" (Caching in Search Engines);
- "with blocks of 64" and "in 30 samples" (Block-Max Indexes and the part page);
- exact summation and ties to the smaller docID (the part page);
- "of 128" (Modern Postings Compression).

**Sources stated beyond what they say, or misread.**
- *Dynamic Pruning:* the old page credited safe WAND with Broder et al.'s 92.6 and 95.2 percent fewer full
  evaluations "without any loss". The paper's run used estimated bounds that can fall below a true score
  (F = 1.0), and the absence of loss was measured on their queries, not guaranteed. The page now says so.
  Separately, Petri et al. measured WAND only, and a problem credited Computing Vector Scores with a claim that page
  does not make (an error from the old page).
- *Updating an Index:* Büttcher and Clarke's seek claim ("may be several thousand times greater", §2.4, p. 182) had
  been dropped as wrong in the first round; it was sourced and is restored at its strength. O'Neil et al.'s argument
  is now for deferring against a B-tree, not a place in the merge table.
- *Modern Postings Compression:* three statements were false: "every code measured", gamma beating Elias–Fano "only"
  on long lists (it is smaller on 344 lists, 275 of them under 1,000 postings), and the size "ignoring" docID order.
  The worked problems used the textbook's own Exercise 5.6 list; they now use a new list, with every value asserted.
- *Caching:* the old page said the engine's load falls by the same factor as its cost; it falls to the miss share.
  Fagni et al.'s Alta Vista figure "lies nearer" their text's 46 percent rather than matching it.
- *Federated Search:* Callan (2000), which the writer could not reach, was reopened from the author's own copy; every
  claim held, and each citation now carries its section.

**This site's experiments, stated beyond what was measured.**
- *Block-Max Indexes:* the writer's new derivation said the block test can fail only where a block sits below its
  list's bound. A list that ends before the pivot also fails it, and the page's own Problem 1 is a counterexample.
- *Dynamic Pruning:* the page said exhaustive evaluation was timed at k = 10; the script times it while selecting the
  top 1,000. Timings now name the wall clock and the setting.
- *Caching:* the closing's "a trained static cache falls below LRU" had no body sentence; the drift paragraph now
  states and tests it (29 and 30 of 30 seeds).
- *Federated Search and Caching:* causes the site never measured were stated as fact. They are now marked as the
  site's reading and listed for the open-causes pass.

**Timings.** Block-Max WAND's timing is given as the range of eight wall-clock runs of 22 December 2026 (Python 3.11.0,
an uncontrolled shared machine), all at k = 10 with blocks of 64:

| Run | WAND (ms per query) | Block-Max WAND |
|---|---:|---:|
| baseline | 7.3 | 10.2 |
| QP_DRAFT run | 7.8 | 10.9 |
| writer, first round | 7.4 | 10.4 |
| writer, fix round (1) | 7.2 | 10.1 |
| writer, fix round (2) | 6.6 | 9.2 |
| writer, relaxed bounds variant | 7.9 | 11.0 |
| reviewer | 7.1 | 9.8 |
| main session, final page | 6.8 | 9.6 |

Block-Max WAND was the slower in every run, by a factor of about 1.4.

**Bibliography.** No locked id was lost. Five works were added: Che, Tung and Wang (2002); Crane et al. (2017); Kaszkiel
and Zobel (1998); Mallia and Porciani (2019); and Shan et al. (2012). Four of them are cited from listed works; Mallia and Porciani was consulted. The
lock holds 3,266 works.

## Left for later

- **Untested causes.** The causes the pages mark as the site's reading are listed in the open-causes table, each with
  the experiment that would test it, for one pass after the collection.
- **The 130-word results paragraph.** This part's reviews are evidence for the owner's open question on the limit: the
  limit was binding on every page, and conditions were what writers cut. Two options are set out for the owner; nothing
  changes until they decide.
- **Numbers no script in the part checks:** Rice's 4.82 bits and "two thirds of the gaps" on Modern Postings
  Compression, computed in `tools/experiments/indexing/`. Also the textbook disk figures on Updating an Index, and
  Index Compression's quotation of 6.91.
- **An owner question.** The search code keeps a 200,000-entry cache of word stems in memory, which holds recent query
  words until it evicts them or the process restarts; nothing is logged or written. The privacy page says searches
  "are not stored by the site".
- **The items left by parts 5 to 14.**
