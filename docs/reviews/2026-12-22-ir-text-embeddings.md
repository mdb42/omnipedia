# Information Retrieval, part 11: Text Embeddings and Dense Retrieval under the revised guide (2026-12-22)

Part 11 of the Information Retrieval collection, the first part after the classical core, covers the part's page and
its eight articles, revised after part 10 ([2026-12-21-ir-topic-modeling.md](2026-12-21-ir-topic-modeling.md), #401).
Parts are merged one at a time, as the owner decided (2026-12-21).

## Method

The method was the one used in parts 3 to 10. Every writer and reviewer was a Claude Opus 5.5 subagent, with one
writer and one reviewer per page, and the same writer made the fix round. The brief added part 10's lessons: a page's
claims about its own experiment are the likeliest to be wrong; a number that depends on a convention is given under
each choice or with the choice named; "every" is checked against the whole matrix or run.

- **Scripts that check the page.** This part's scripts already ended by asserting that every number they compute is
  on the page (`Checks` in `siteruns.py`). Writers ran their page's script against their revision, so a lost or
  changed number failed the run; reviewers ran it again. Each run used a detached checkout of the commit, because the
  scripts read pinned files with `git show` and write tracked JSON.
- **Baseline.** The main session ran every script first. Two problems surfaced before any writing:
  - The system temporary folder had been cleared, taking the pinned Brown, WordSim-353 and SimLex-999 downloads and
    the 30 trained skip-gram seeds with it. The files were fetched again (the scripts check their hashes) and the
    seeds retrained; the outputs are reproducible from the fixed seeds.
  - `dense-passage-retrieval.py` counted 199 known-item queries where its pages and frozen snapshot have 200. The
    known-item list was read from the working tree, which lost one row when a page was withdrawn on 2026-12-18, while
    the judgments were already read at their pinned commit. `siteruns.known_items()` now reads the list at the same
    commit (`EVAL_COMMIT`), and the three scripts that use it pass.
- **One stale number.** Word Embeddings showed 0.089 for a 240-step run where the script prints 0.090. The script names
  the system Python (3.13, NumPy 2.2) as the reference for trained numbers; a run there with a fresh seed cache printed
  0.090 and output identical to the project environment's, so the page was corrected.
- **Page-owned scripts** gained checks in the fix rounds; a shared pass then made each script that computes a number
  printed on another page assert it there too (13 cross-page strings), and removed structural "unit" wording from the
  shared modules and the README. Page checks went from 1,030 to 1,130 values on the seven pages that use `Checks`,
  plus Word Embeddings' own check and the 13 cross-page strings. Every changed script was rerun: earlier output lines
  unchanged, new lines only appended. Regenerated data JSON differs from the committed files only in the last digits
  (floating-point noise) and was never committed.
- **Sources first.** Writers read the papers each page cites; where text extraction lost glyphs or columns (Bachrach
  et al. 2014, Sentence-BERT's tables, DSSM, Zhan et al. 2021, Luan et al. 2021, BEIR, Matryoshka), writers and
  reviewers read the rendered page images. The part page's claims about papers were checked in the papers, not taken
  from the articles.

The part page was written alongside the articles, synced to their final text and reviewed last. Memos, reviews and
diffs are kept in `vault-claude/ir-text-embeddings-2026-12-22/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Text Embeddings and Dense Retrieval | 1,459 | 3,434 |
| Word Embeddings | 11,486 | 12,293 |
| Similarity Measures for Embeddings | 9,610 | 10,786 |
| Sentence and Passage Encoders | 6,413 | 7,696 |
| Contrastive Training for Retrieval | 8,690 | 10,254 |
| Dense Passage Retrieval | 7,701 | 8,797 |
| Hard Negatives and Distillation | 8,308 | 9,989 |
| Limits of Single-Vector Retrieval | 9,737 | 11,190 |
| Evaluating Embedding Models | 7,918 | 9,163 |
| Total | 71,322 | 83,602 |

(Counted with `wc -w` over the whole file.)

- Every results paragraph is within 130 words.
- Course and unit wording is gone from the pages and from the scripts, shared modules and README.
- The pinned model is "pair-trained" throughout, against "the MiniLM checkpoint" and "BERT" (all three pretrained;
  "untrained" and "untuned" misled).
- The figure of Sentence and Passage Encoders was regenerated with panel titles in those terms (owner, 2026-12-22),
  uploaded to blob storage and verified; only the title text changed.
- Retyped paper tables were cut to the rows and columns the prose uses, each attributed (DPR's Tables 2 and 3, BEIR's
  Table 2), under "Nothing republished".

## What the reviews found

Statements about this site that were not true as written:

- **Dense Passage Retrieval, Limits of Single-Vector Retrieval:** both described the site's search as BM25F alone.
  Full results and the API fuse BM25F with the pair-trained model (`app/hybrid.py`); only instant results, operator
  queries and queries with no BM25F match are BM25F alone. The pages now say so, dated.
- **Dense Passage Retrieval, Evaluating Embedding Models:** the judgments were described as a model judge's. At the
  pinned commit, 1,049 of 1,199 pairs carry the skim judge's grade alone; the 150 calibration pairs carry the mean of
  three grades (the skim judge, a full-reading run and the owner).
- **Contrastive Training for Retrieval:** the example batch holds three relevant abstracts among its six negatives,
  not one; the pinned model's 1,170,060,424 tuples are the pool it sampled from, not pairs it saw.
- **Evaluating Embedding Models:** the closing's query 185 had the comparison backwards (both top hundreds hold the
  same nine relevant abstracts; BM25's top ten is far better).
- **Hard Negatives and Distillation:** a recall fall of 0.017 came from subtracting rounded medians (0.016 unrounded).
- **Limits of Single-Vector Retrieval:** "when a lexical ranker wins" listed cases where it lost; dense recall@1 is
  the exact 16.5%, not 17%.

Sources stated beyond what they say:

- **Word Embeddings:** Levy, Goldberg and Dagan's comparison has one exception and a footnote limiting it to their
  data; the optimum exists only in enough dimensions; stability claims hold on WordSim-353, not SimLex-999.
- **Similarity Measures for Embeddings:** Bachrach et al.'s reductions return an index, not a ranking, and their
  Theorem 2's printed argmax selects the farthest vector; Shrivastava and Li's hash with Neyshabur and Srebro's
  impossibility result; DPR's dot product against cosine from both of its sentences; Steck et al.'s non-uniqueness
  only under their first penalty.
- **Sentence and Passage Encoders:** Sentence-BERT's 5 seconds rests on a measured rate (Table 7), its 65 hours on
  none; Humeau et al. came first with bi-encoders.
- **Contrastive Training for Retrieval:** Chen et al.'s batch-size gains hold at 100 epochs and shrink with longer
  training; Henderson et al. and DPR report one number per setting, not a stated run count.
- **Dense Passage Retrieval:** the 995 questions per second has no thread count; Table 6 has no cosine row; the batch
  grew sixteenfold; the score combination beat both inputs on 3 of 5 datasets.
- **Hard Negatives and Distillation:** Zhan et al. refresh every 5,000 steps (extraction dropped an italic k), count
  ANCE's refreshed negatives as static and contradict its account; ANCE's like-for-like rows start from BM25 warm-up;
  RocketQA speculates about false negatives; an unsourced chronology was removed.
- **Limits of Single-Vector Retrieval:** BM25 is below five of six neural models on LIMIT's synonym version (four of
  five single-vector); the Student t law holds for Gaussian maps only; Sciavolino et al. show unseen entities handled
  once the pattern is seen.
- **Evaluating Embedding Models:** MTEB's v1 entry still recommends v2 (21 December 2026); the Matryoshka authors' own
  Table 2 shows SVD far above truncation, as on this site.

Bibliography: no locked id was lost. Three works were added: Huang et al. (2013, DSSM), Achlioptas (2003) and
Ben-David, Eiron and Simon (2002), the last two cited from Luan et al. (2021). The lock holds 3,242 works.

## Left for later

- **Untested causes.** Nineteen causes the pages mark as the site's reading are listed in the open-causes table, with
  the experiment that would test each, for one pass after the collection.
- **Temp-folder caches.** The dense scripts keep downloads and trained seeds in the system temporary folder; a cold
  run retrains and refetches. The audit after the collection should list every script with such a cache and state a
  cold run's cost in its README.
- **For part 12:** Hybrid Retrieval still says "this unit" once, and its closing calls adding a dense stage the
  owner's decision, though `app/hybrid.py` fuses BM25F with the dense ranking by default.
- **The items left by parts 5 to 10.**
