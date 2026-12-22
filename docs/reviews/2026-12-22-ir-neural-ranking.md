# Information Retrieval, part 13: Neural Ranking and Hybrid Retrieval under the revised guide (2026-12-22)

Part 13 of the Information Retrieval collection revises the part page and its six articles. It came after part 12
([2026-12-22-ir-vector-search.md](2026-12-22-ir-vector-search.md), #403). Parts are merged one at a time (owner,
2026-12-21).

## Method

The method was the same as in parts 3 to 12. Every writer and reviewer was a Claude Opus 5.5 subagent: one writer and
one reviewer per page, with the same writer making the fix round. Part 12 added these lessons to the brief:

- Statements about this site's search are checked against `app/` and dated. The search is hybrid (`app/hybrid.py`
  fuses BM25F with the dense ranking of `app/dense.py`).
- A universal ("every", "always", "no") covers only what was run.
- A closing says no more than its body.
- A source's location is checked in the copy consulted.

**Scripts that check the page.** Every article script in `tools/experiments/neural-ranking/` ends by asserting that
each number it shows appears on the page (`Checks` from `tools/experiments/dense/siteruns.py`). Writers and reviewers
ran each script in a detached checkout of the commit, from the cached scores. The seeded runs were not repeated beyond
what the scripts do by default.

**Baseline.** First, the main session ran every script on the base commit, including the late-interaction seeds
(`--kmeans 0 30`) and the site run of Hybrid Retrieval (`--site`). All passed. The cross-encoder's score cache had been
cleared from the system temporary folder. It was rebuilt in the baseline run, which took 44 minutes. The tracked JSON
outputs differed from the committed ones only in timings and float noise.

**Fix rounds.** One fix-round brief served every page. As in part 12:

- The page's own script is edited only in the fix round.
- New output is appended only.
- Numbers from another script are listed for the main session.

**Shared pass.** It added cross-page checks: each one asserts a value that a page takes from another page's script, in
the script that computes it.

- In Hybrid Retrieval's and Multi-Stage Ranking's scripts.
- In four scripts of the dense part, for the numbers this part quotes from Sentence and Passage Encoders, Dense Passage
  Retrieval, Hard Negatives and Distillation, and The Limits of Single-Vector Retrieval.

It also cleared structural wording from the README, the shared modules and `tools/search/eval/rankers.py`. It renamed
the late-interaction script's label for the MiniLM variant to say which model's token vectors it uses.

At the end, every script of both parts was run once more against the final pages. All passed.

**Part page.** It was written last, from the six final articles, and reviewed last. Memos, reviews and diffs are in
`vault-claude/ir-neural-ranking-2026-12-22/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Neural Ranking and Hybrid Retrieval | 1,726 | 3,815 |
| Cross-Encoder Re-ranking | 6,578 | 8,003 |
| Multi-Stage Ranking | 6,951 | 8,607 |
| Late Interaction and ColBERT | 6,118 | 8,007 |
| Learned Sparse Retrieval | 5,973 | 7,515 |
| Hybrid Retrieval | 7,918 | 8,981 |
| Result Diversification | 8,438 | 9,753 |
| Total | 43,702 | 54,681 |

Words are counted with `wc -w` over the whole file.

Values checked on the pages, before and after:

| Page | Before | After |
|---|---:|---:|
| Cross-Encoder Re-ranking | 117 | 123 |
| Multi-Stage Ranking | 125 | 132 |
| Late Interaction and ColBERT | 120 | 136 |
| Learned Sparse Retrieval | 120 | 151 |
| Hybrid Retrieval | 125 | 131 |
| Hybrid Retrieval, with the site run | 224 | 231 |
| Result Diversification | 81 | 82 |

In the scripts of this part and the dense part, the lines with a check or `assert` went from 920 to 982.

Every results paragraph is within 130 words by the lint counter. Course and unit wording is gone from the pages, the
scripts and the README. This covers the three items part 12 left for this part:

- Hybrid Retrieval's "this unit".
- Its closing, which called adding a dense stage the owner's decision.
- The part page's summary.

## What the reviews found

The reviews found 25 must-fixes across the seven pages. Each writer checked them against the source before applying
them.

**Derivations.**

- *Cross-Encoder Re-ranking:* the page bounded what can be prepared before the query at one twenty-fourth of the
  work. The reviewer showed that part of block 1's attention at the passage positions can also be stored, which
  loosens the bound. The writer then showed that the output projection saves nothing, and derived
  $(3m + 2L)/(72m + 12L) = 13/240$ at $m = 384$, $L = 256$. The main session checked it.
- *Result Diversification:* Chen and Karger's NP-hardness was stated as sketched. Their §6 gives one sentence naming
  the reduction, and for expected k-call in general.

**The pages' own experiments, stated beyond what was measured.**

- *Hybrid Retrieval:*
  - "Every fusion tried" beat both inputs; interpolation at some fixed weights does not. Now "every fusion in the
    table", and the same correction was made on the part page.
  - The closing's principle about wrong answers is now scoped to where the page measured their overlap.
- *Multi-Stage Ranking:*
  - The opening's 0.016 holds at depth 20, and its 0.027 when every passage is read.
  - Depth 20 against 100 was never tested.
  - The Proposition 2 check covers the two depth tables only.
  - The closing stated an untested mechanism as fact, and said that RankGPT's ablation "measured" something.
- *Late Interaction and ColBERT:* the closing generalized one checkpoint on one collection, and left out the page's own
  variant.
- *Learned Sparse Retrieval:* query 185's weight range did not contain the words listed in it.
- *Cross-Encoder Re-ranking:*
  - The closing's heading was stronger than its section.
  - The closing dropped Fact 3's assumption.
  - Problem 1 said only high-scored non-relevant candidates have large gradients.
  - A dated fact (the pool re-drawn on 17 November) had been lost.
- *The part page:*
  - Its closing left out the differences detected inside ColBERTv2 and SPLADE (the maximum, the `[MASK]` vectors, the
    expansion).
  - It misdescribed what Assembling the Context derives.

**Sources stated beyond what they say, or located wrongly.**

- *Late Interaction and ColBERT:*
  - The centroid rule is in Santhanam et al.'s footnote 3, not left open.
  - ColBERT (version 1) retrieves by nearest token vectors and re-ranks in full, not by lower bounds.
  - Dense Passage Retrieval's reading of query 185 concerns one word, not two.
- *Learned Sparse Retrieval:* Lin and Ma's framework and "learned impacts" are in their §1, not §2.
- *Multi-Stage Ranking:* Nogueira et al.'s footnote 1 on interpolation belongs to their news-collection setup.
- *Result Diversification:* Santos et al.'s "in general" lower performance, and Agrawal et al.'s quotation, which is
  about tacit use of topics, with user feedback as the other route.
- *Hybrid Retrieval:* Lee (1997) and Vogt and Cottrell (1998) had been cited "from" the Rank Fusion page. A library
  page is not a listed work, so the writer consulted both papers directly and lists them with version notes.

**Bibliography.** No locked id was lost. One work was added: Matveeva et al. (2006), on nested rankers.

## Left for later

- **Untested causes.** The causes the pages mark as the site's reading are listed in the open-causes table, each with
  the experiment that would test it, for one pass after the collection. Two candidates were added there:
  - paired tests at $\lambda$ = 0.9, 0.8 and 0.6 for Result Diversification;
  - a paired test of Multi-Stage Ranking's 0.752 against 0.755.
- **Values no script prints.** No script prints these:
  - the size of `model.safetensors` (90,868,376 bytes), stated on Hybrid Retrieval as checked on the site;
  - the 1,199 judged pairs, taken from the evaluation records;
  - the ordering of 658 and 864 above 856 on Late Interaction and ColBERT, credited to Dense Passage Retrieval.
- **Earlier pages.** Enterprise, Personal and Product Search cites "from" a library page, as Hybrid Retrieval did.
  Fix it in the audit.
- **The items left by parts 5 to 12.**
