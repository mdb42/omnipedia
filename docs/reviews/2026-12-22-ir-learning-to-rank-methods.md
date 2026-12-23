# Information Retrieval, part 16: Learning to Rank Methods under the revised guide (2026-12-22)

Part 16 of the Information Retrieval collection revises the part page and its six articles. It came after part 15
([2026-12-22-ir-efficient-query-processing.md](2026-12-22-ir-efficient-query-processing.md), #408). Parts are merged
one at a time (owner, 2026-12-21).

## Method

The method was the same as in parts 3 to 15. Every writer and reviewer was a Claude Opus 5.5 subagent: one writer and
one reviewer per page, with the same writer making the fix round. Part 15 added these lessons to the brief:

- If a result does not fit in the results paragraph with its conditions, it stays in the body; a result is never
  kept without them.
- A derivation's "only" or "exactly when" is tested on every example on the page before it is written.
- Timings cite every logged run and say what the code times.
- The `summary` follows the body when a fix narrows a claim.

**Scripts that check the page.** Every article script in `tools/experiments/ltr/` ends by checking that each value
it shows appears on the page as a whole token after a stated context (`ltrlib.page_checker`, or `chk`).
`features-for-ranking.py` also checks the part page. In the fix round each writer owned their page's script: they
added asserts for the numbers the review found unchecked, appended only, with every earlier output line unchanged.

**Baseline.** The main session first ran every script on the base commit (898b4f6a). Two failed, each on one context
string that no longer matched its page: LambdaRank and LambdaMART ("0.73 after 'paired t statistic of'") and
Listwise Losses ("ListNet had the higher nDCG@10", where the page says "a higher"). Every computed value passed. Both
scripts now pass.

**Re-checks.** Six fix rounds added new results and went back to their reviewers:
- LambdaRank and LambdaMART's paired tests on Cranfield and the figures read from Burges, Ragno and Le's plot: none
  remaining.
- Learning from Clicks' randomization tests, moved from the writer's scratch file into the page's script: none.
- RankNet's title-weight range and new asserts: one remaining, the opening's "not significant on one assignment",
  which read as if the other 29 had been tested.
- Ranking SVM's gaps on Cranfield and MQ2008: none.
- Features for Ranking's new statements on permutation importance: none.
- Listwise Losses' per-query tests: one remaining, the opening's limit, which dropped "on one Cranfield fold
  assignment".

**Shared pass.** It asserted one count in the shared loader (`letor.py`'s median of 8 judged documents per query),
removed "unit", "topic page" and "course article" wording from the README and the shared modules, and added the
positive-propensity condition to Learning to Rank's sentence on Learning from Clicks. It also first hyphenated
"Plackett-Luce" across the pages, from a count whose pattern could not match an en dash. The library writes
two-person names with an en dash (Kullback–Leibler, Bradley–Terry), so the next commit set "Plackett–Luce" on every
page.

**Final run.** Every script was run once more at the branch head, in full, and all passed. As on main, the full runs
reproduce `data/lambdarank-and-lambdamart.json` and `data/features-for-ranking.json` only to the last floating-point
digit of some values; no printed or checked value changes, and the committed files were kept. Memos, reviews and diffs are in
`vault-claude/ir-learning-to-rank-methods-2026-12-22/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Learning to Rank Methods | 1,696 | 4,501 |
| Features for Ranking | 8,907 | 10,012 |
| Ranking SVM | 8,283 | 9,798 |
| RankNet | 9,192 | 10,987 |
| LambdaRank and LambdaMART | 8,737 | 10,573 |
| Listwise Losses | 6,566 | 8,286 |
| Learning from Clicks | 7,209 | 9,224 |
| Total | 50,590 | 63,381 |

Words are counted with `wc -w` over the whole file.

Values checked on the pages, before and after:

| Page | Before | After |
|---|---:|---:|
| Learning to Rank Methods | 14 | 70 |
| Features for Ranking | 113 | 117 |
| Ranking SVM | 83 | 88 |
| RankNet | 101, and 36 by `site_bm25f_weights.py` | 109 and 37 |
| LambdaRank and LambdaMART | 104 `chk` calls (failing one context) | 116, plus one page assert |
| Listwise Losses | 138 (failing one context) | 148 |
| Learning from Clicks | 145 | 163 |

Across the scripts, the lines with a check or `assert` went from 835 to 983.

Every results paragraph is within 130 words by the lint counter. The pages no longer use "unit" as a structural
level, and the scripts and README no longer mention a course.

## What the reviews found

The reviews found 20 must-fixes across the seven pages, plus 2 in the re-checks.

**Claims about this site's experiments that the data did not support.**
- *RankNet:* the page said the title weight "ends near 1 from random starts". Over the 30 starts it ends anywhere from
  0.19 to 6.58 (median 1.06); the script now prints and asserts the range. The page also described the evaluation set
  as it was at commit b5416d8, before its re-pooling of 17 November 2026, without saying so; it now names the commit.
- *Ranking SVM:* "ahead by a few thousandths on MQ2008, and no paired test found the difference significant" (from the
  old page). The MAP gap reached 0.011, and the MQ2008 paired tests were run on nDCG@10 only. The page now gives both
  ranges and says the MAP gaps were not tested.
- *LambdaRank and LambdaMART, Listwise Losses:* comparisons over 30 fold assignments had no test across queries. Both
  pages now give paired tests computed from the stored runs. LambdaMART was below the same trees without swap values
  in 20 of 30 assignments (paired t p = 0.011, sign test p = 0.099), and the page notes that the assignments reuse
  the same 225 queries. ListNet beat whole-ordering ListMLE in 26 of 30 assignments, but on the first assignment it
  was above on 53 queries and below on 63, and no difference was significant across queries.
- *Learning from Clicks:* eight p-values, counts and spreads came from a scratch file. They are now computed and
  asserted in the page's script.

**Sources reported one-sidedly or misread.**
- *LambdaRank and LambdaMART:* the page cited Burges, Ragno and Le (2006) only for their intranet null result. The
  same paper's web search data show LambdaRank above RankNet at every truncation level. It also left out McRank
  (69.7 on Wu et al.'s Web-1, above LambdaMART's 69.3), a pointwise method that bears on the paragraph's question.
- *Ranking SVM:* Herbrich, Graepel and Obermayer's risk had been described as an expected number of inversions; it
  is the probability that a random pair is misordered. Joachims's top feature is a cosine with the title words, not
  the abstract.
- *Learning from Clicks:* a sentence placed the 16- and 5-day split of the 21-day log inside the separate seven-day
  swap experiment.
- *Listwise Losses:* Ravikumar et al.'s repair compares normalized gains with unnormalized scores. It no longer
  compares two distributions, so "both later steps kept the probability model" was false.
- *Features for Ranking:* a new comparison with BM25F ignored that one of LETOR's five BM25 features scores the whole
  document; it was removed. A quotation lost its capitals ("Popularity-Attributes"). An example on Implementing BM25
  had been dropped for a false reason and is restored.

**Closings that claimed more than the body.** Five closings dropped a condition or a counter-result:
- "with binary relevance" (Ranking SVM's Theorem 1);
- "without a cutoff" (Listwise Losses);
- the logistic factor's separate role (LambdaRank and LambdaMART);
- the LambdaLoss results on larger data, beside Chapelle and Chang's "secondary importance" (the part page);
- "every article extends that experiment" on the part page, though Features for Ranking runs none.

**Bibliography.** No locked id was lost. One work was added: Yue and Burges (2007), cited from Burges (2010). Other
changes move existing works to new entry text (Craswell et al., 2008, is now cited from Chuklin, Markov and de Rijke).
The lock holds 3,267 works.

## Left for later

- **Untested causes.** The causes the pages mark as the site's reading are listed in the open-causes table for one
  pass after the collection, with two tests the reviews asked for: Ranking SVM against RankNet on Cranfield pooled
  over all 30 assignments (per-query results are stored for the first only), and a per-query test on MQ2008 for
  Listwise Losses.
- **The 130-word results paragraph.** Every revised results paragraph again ended at 128 to 130 words, and two
  re-check must-fixes were conditions cut to fit. The owner's question on the limit stays open.
- **Two-person names.** Thirteen pages outside this part write Bradley-Terry or Kullback-Leibler with a hyphen, where
  the library otherwise uses an en dash. A lint warning would catch them; it is left to the owner.
- **The items left by parts 5 to 15**, including the owner question on the stem cache and the privacy page.
