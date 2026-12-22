# Information Retrieval, part 14: Retrieval-Augmented Generation under the revised guide (2026-12-22)

Part 14 of the Information Retrieval collection revises the part page and its nine articles. It came after part 13
([2026-12-22-ir-neural-ranking.md](2026-12-22-ir-neural-ranking.md), #406). Parts are merged one at a time (owner,
2026-12-21).

## Method

The method was the same as in parts 3 to 13. Every writer and reviewer was a Claude Opus 5.5 subagent: one writer and
one reviewer per page, with the same writer making the fix round. Part 13 added these lessons to the brief:

- Each closing sentence is paired with the body sentence it summarizes, and must keep that sentence's conditions.
- Universals hold over everything the script ran.
- "Cited from X" requires X to be a published work, never a library page.
- Dates count as facts.

**Recorded model runs.** Several pages of this part rest on recorded runs of Claude Haiku 5.5 and Claude Opus 5.5. These
were made in November 2026, with `llm.py` keeping each request and response in `tools/experiments/rag/data/runs/`. The
brief made those runs the data. Writers and reviewers replayed them and never extended them: no `--live`, no model API,
no key. The pass made no model call.

**Scripts that check the page.** Every article script in `tools/experiments/rag/` ends by checking that each number it
shows appears on the page (`pagecheck.py` or `Checks`). Writers and reviewers ran the scripts only in their checking
modes, in detached checkouts of the commit.

**Baseline.** The main session first ran every script on the base commit:

- **Assembling the Context failed one check.** A later edit had put a link to the Bonferroni page inside a checked
  sentence; the numbers were right. These scripts do not run in CI, so the failure had gone unnoticed. The revision
  fixes it.
- **Caches had to be rebuilt.** The system temporary folder had been cleared. The kNN-LM's 30 seeds were retrained
  (35 minutes) and reproduced the committed results exactly. The chunk sets of Passages and Chunking were re-encoded
  (85 minutes), with identical results.
- **Downloads.** The venv's SSL check fails on GitHub, so three pinned downloads were fetched again with curl: the
  tiny-shakespeare text and two files of Liu et al.'s released data. All three matched their pinned hashes.

**Fix rounds.** They followed part 13's brief:

- Each must-fix was checked against its source before it was applied.
- Each page's own script gained asserts for the numbers it prints. No earlier output line changed.
- The closing was paired sentence by sentence with the body.

Fusion-in-Decoder's fix round added a new result with a proof, so the changed parts went back to the same reviewer.
That re-check confirmed the proof and found four more errors, two of them in the new text.

**Shared pass.** It added 11 cross-page checks, each in the script that computes the value. It also removed "unit"
and coursework wording from the README, the shared modules and two comment lines of the hand-label files. No label
changed.

**Final run.** Every script was run once more against the final pages, and all passed. Memos, reviews and diffs are
in `vault-claude/ir-retrieval-augmented-generation-2026-12-22/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Retrieval-Augmented Generation | 1,662 | 4,342 |
| Open-Domain Question Answering | 8,461 | 9,456 |
| The RAG Models | 7,345 | 8,630 |
| Fusion-in-Decoder and Reading Many Passages | 6,535 | 9,101 |
| Nearest Neighbor Language Models | 6,722 | 8,183 |
| Passages and Chunking | 7,482 | 8,932 |
| Assembling the Context | 6,631 | 7,719 |
| Retrieval in a Loop | 7,401 | 8,701 |
| Attribution and Citation | 5,560 | 7,132 |
| Evaluating Retrieval-Augmented Systems | 5,570 | 7,230 |
| Total | 63,369 | 79,426 |

Words are counted with `wc -w` over the whole file.

Values checked on the pages, before and after:

| Page | Before | After |
|---|---:|---:|
| Open-Domain Question Answering | 77 | 77 |
| The RAG Models | 47 | 52 |
| Fusion-in-Decoder | 51 | 59 |
| Nearest Neighbor Language Models | 128 | 139 |
| Passages and Chunking | 198 | 212 |
| Assembling the Context | 87 (one failing) | 93 |
| Retrieval in a Loop | 81 | 85 |
| Attribution and Citation | 47 | 52 |
| Evaluating Retrieval-Augmented Systems | 72 | 79 |

Across the scripts, the lines with a check or `assert` went from 685 to 800.

Every results paragraph is within 130 words by the lint counter. The part page and the articles no longer use "unit"
as a structural level, and the scripts and README no longer mention a course.

## What the reviews found

The reviews found 43 must-fixes across the ten pages, plus 4 in Fusion-in-Decoder's re-check.

**This site's experiments, stated beyond what was measured.**

- *Assembling the Context:*
  - Opus's gain over closed-book at position 20 is not distinguishable from chance (14 to 6, p = 0.115).
  - The answering passage is inserted by construction, not retrieved.
  - The claim that the distractors cost accuracy wherever the answer sat is now tested at every position. Opus at
    position 5 is the weakest (18 to 5, p = 0.011).
- *Evaluating Retrieval-Augmented Systems:*
  - Every gain-against-loss comparison now carries an exact McNemar test. Opus's 9 gained and 19 lost gives
    p = 0.087.
  - The ranker scored at commit 817b13a was the BM25F site search, not a "live ranker".
- *Passages and Chunking:*
  - "Whole pages were best for BM25" holds on the known-item queries only.
  - The figure caption claimed more than the sizes that were run.
  - A boundary effect "at most about 0.04" was 0.046.
- *Attribution and Citation:* ALCE's released code scores only an answer's first line. 42 of Opus's 50 answers run to
  more than one line, so only 134 of its 382 statements would be scored that way. The page now states this
  difference from the site's run, which scores every line.
- *Nearest Neighbor Language Models:* new paired tests over the stored seeds, recomputed by the reviewer, and the
  kNN-LM below the model alone at all 126 settings for all 30 seeds.

**Sources stated beyond what they say, or misread.**

- *Fusion-in-Decoder:*
  - Order invariance holds for a reader with no position term in cross-attention. The released FiD runs on
    Transformers 3.0.2, which adds a learned one-directional bias in block 0's cross-attention. The bias is present
    but untrained in the T5 checkpoints, and FiD's fine-tuning trains it.
  - A new Proposition 1b shows that only which passage stands first can then matter, and nothing at the first output
    position.
  - Figure 3 trains and tests on the same number of passages.
  - Assembling the Context had grouped the original FiD with readers trained together with their retriever.
- *The RAG Models:*
  - Retrievers are "trained through the output's likelihood with no passage labels", not "from answers alone": RAG
    starts from DPR.
  - Figure 2 shows a posterior.
  - The top-k normalization is the page's own choice.
- *Open-Domain Question Answering:*
  - The TREC-8 ranked-list curve approximates containment and is not a lower bound, because the judges accepted
    unsupported correct strings.
  - The report "suggests"; DrQA is quoted at its strength; RAG's 11.8% is accuracy on the cases with no answer
    retrieved.
- *Retrieval in a Loop:*
  - IRCoT's gains were read from the rendered figures, and the 15.3 points belong to Flan-T5-XXL.
  - FLARE's Table 6 is on ASQA-hint and WikiAsp.
  - Haiku's misreading is now quoted from the passage it actually received.
- *Attribution and Citation:*
  - An example credited to Rashkin et al. is not in their paper.
  - The kappa scale had been cited through a library page; it is now cited from Manning, Raghavan and Schütze §8.5
    directly.
  - A history of the splitter that git cannot confirm was dropped.
- *The part page:*
  - Author-year names without References entries were consulted and listed, or attributed to the linked pages.
  - The extractive bound now carries its whole-word condition.

**Bibliography.** No locked id was lost. Eight works were added, including:

- the FiD and knnlm repositories;
- Transformers;
- the t5-base and t5-large configurations;
- the OpenAPI Specification 3.1.0;
- Shazeer (2019) and Sachan et al. (2021), both cited from listed works.

The lock holds 3,261 works. Fusion-in-Decoder's REALM entry now uses the proceedings title, as The RAG Models does, so
the work keeps its id.

## Left for later

- **Untested causes.** The causes the pages mark as the site's reading are listed in the open-causes table, each with
  the experiment that would test it, for one pass after the collection. Among them is the released FiD readers'
  sensitivity to which passage stands first, which no cited paper measures.
- **Scoring by ALCE's first-line rule** would need new model judgments. That is a decision for later, not this pass.
- **Anthropic's documentation** now presents Opus 5.6. The temperature sentence Assembling the Context cited is gone,
  so that page cites the docs as accessed on 18 November 2026.
- **A code default and a tracked file.** `llm.py`'s default ledger note and `data/spend.json` still say "unit". That
  is a code default and a tracked data file, left unchanged.
- **The items left by parts 5 to 13.**
