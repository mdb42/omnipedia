# Preregistration: query-intent-and-segmentation

Frozen before any of the experiments below was run (time and SHA-256 recorded in the writer's memo, not here). The
design is the writer's phase-1 plan as amended by the main session's review (2026-12-23). Nothing in this file is
edited after the run; changes made after seeing results are listed in the memo and marked on the page.

Script: `tools/experiments/queries-and-conversations/query-intent-and-segmentation.py`, writes
`data/query-intent-and-segmentation.json`. CPU only. No model is run (the Qwen zero-shot arm of the plan is dropped,
and with it prediction P12).

## Numbers seen before this file was written

- Sibling pages' published Cranfield numbers (from `term_dependence.py` and its page): query likelihood with
  Dirichlet mu = 200 (full independence, FI) MAP 0.2844 on all 225 queries, sequential dependence (SDM, weights
  0.85/0.10/0.05, window 8) MAP 0.2907 on all 225; on the 113 test queries of cranexp's split FI 0.2843 and SDM
  0.2937; BM25 (k1 = 1.2, b = 0.75) MAP 0.307 on 225 and 0.297 on the test half; 10.9 adjacent analyzed pairs per
  query on average; Cranfield queries average 17.4 surface words (median 17, range 5 to 44).
- ORCAS-I gold file: the label counts (Abstain 364, Factual 363, Instrumental 59, Navigational 171, Transactional
  43; three classes 786 / 171 / 43), and about 25 rows read while checking the file (navigational and transactional
  examples). No method below was fitted or adjusted to those rows.
- Published numbers of the sources (ORCAS-I Tables 5, 7 and 10 and its 0.55 threshold; Jansen et al. 2008 Tables
  4 and 5; Saha Roy et al. 2012 Tables 3 and 7; Bergsma and Wang 2007 Table 3; Hagen et al. 2011 Table 5).

## E1. Cranfield: segmenters feeding the dependence model, and quoting as a filter

Data: Cranfield through `ir_datasets`, analyzed by `cranexp.analyze` (33-word stop list, Porter original), graded
judgments with relevance > 0 relevant. English Wikipedia namespace-0 titles,
`enwiki-20261201-all-titles-in-ns0.gz` (dumps.wikimedia.org, 1 December 2026 dump, redirects included, CC BY-SA
4.0), SHA-256 c35cbf711e062693ca31aa3a7802b0dac4a8b68d9865ca78cb069307ae141faf (SHA-1
f18225125048be1fc3b10c8e15fa742e56e93873 as published in the dump's sha1sums file), cached in the system temporary
folder, never in the repository.

Splits: cranexp's development/test split (`random.Random(7)` shuffle of the 225 ids; 112 development, 113 test).
**Every comparison is reported on the 113 test queries**; the only tuned quantity (the PMI threshold) is chosen on the
112 development queries. Cranfield queries are full natural-language questions, while segmentation was designed for
short keyword queries: the page says so.

Query words: surface words are `[a-z0-9]+` of the lowercased query text (cranexp's tokenizer). Analyzed terms are the
surface words not in the stop list, stemmed, kept if in the vocabulary; each analyzed term remembers its surface
position. The adjacent analyzed pairs are those of `term_dependence.query_pairs` (pairs of equal terms skipped); the
script asserts that its pair list equals that function's.

Segmenters:

1. none: query likelihood, mu = 200 (FI).
2. all pairs: SDM, weights (0.85, 0.10, 0.05), unordered window 8 (`term_dependence.feature_sums`). Must reproduce MAP
   0.2907 on 225 queries (asserted).
3. PMI (Jones et al. 2006): an adjacent analyzed pair (a, b) is joined when PMI = ln(c(ab) T / (c(a) c(b))) >= theta,
   c(ab) the collection count of the ordered adjacent window `#1(a b)` (term_dependence's ordered count), c(a), c(b)
   collection frequencies, T the collection's token count. Pairs with c(ab) = 0 are never joined. theta from the grid
   {0, 1, 2, 3, 4, 5, 6}, chosen by MAP on the 112 development queries (ties: the smallest theta).
4. Wikipedia titles: a title is normalized to the tuple of `[a-z0-9]+` tokens of its lowercased text (underscores as
   spaces). Candidate segments are spans of 2 to 6 consecutive surface words equal to a title of that length whose
   first and last word are not in cranexp's stop list. Among non-overlapping sets of candidates, dynamic programming
   picks the one covering the most surface words, ties broken by fewer segments, then by the earliest segments.
5. naive (Hagen et al. 2011) with Cranfield counts: over the analyzed terms, a span s of 2 to 5 terms has frequency
   f(s), the number of its occurrences as consecutive analyzed positions in the abstracts; score(S) = sum over
   multiword segments of |s|^|s| f(s); segmentations holding a multiword span with f = 0 are not allowed (Hagen's -1
   rule); the maximum is found by dynamic programming, checked against enumeration of all segmentations for every
   query of at most 12 analyzed terms (asserted equal).
6. random control: for each query, the same number of adjacent analyzed pairs as segmenter 4 keeps, drawn uniformly
   without replacement from the query's pairs; seed s in 0..29 is `random.Random(s)`, used over the 225 queries in
   increasing numeric order.

Ranker for segmenters 3 to 6: SDM with the pair features restricted to the kept pairs (pairs inside one segment;
for PMI and random, the pairs chosen), features exactly as `term_dependence.feature_sums` (ordered `#1`, unordered
scan window 8, mu = 200, paper's weights, a pair's ordered or unordered feature left out when its collection count
is 0).

Quoting: BM25 (`cranexp.bm25`, k1 = 1.2, b = 0.75) with the multiword segments of segmenter 4 (and of segmenter 3,
whose segments are the maximal runs of joined pairs) as phrase filters on analyzed positions (a document must hold
the segment's analyzed terms at consecutive positions). Versions: unquoted, all quoted, and the oracle over the 2^m
subsets of the m multiword segments, by AP. Random segmentations for quoting: for each query, the analyzed lengths of
segmenter 4's multiword segments plus singletons for the remaining analyzed terms, placed in the order given by
`rng.shuffle` (seed s in 0..29, `random.Random(1000 + s)`, queries in increasing numeric order). Also: the share of
relevant (query, abstract) pairs, over test queries with at least one multiword title segment, whose abstract fails
the all-quoted filter.

Measures and tests: MAP over the top 1,000 and nDCG@10 (cranexp's functions). Paired randomization test
(`cranexp.randtest`, 20,000 trials, seed 1, two-sided) on per-query AP. Holm correction over six tests: segmenters
3, 4 and 5 against all pairs and against none. Random control: median and quartiles of test MAP over 30 seeds, the
number of seeds below segmenter 4, and the randomization test of segmenter 4 against the per-query mean AP over the
30 seeds. Cost: mean kept pairs per test query.

Predictions:

- P1. All-pairs SDM reproduces MAP 0.2907 on 225 queries.
- P2. Title segmentation keeps at most 3 pairs per test query on average (SDM: about 10.9).
- P3. Title-segmented SDM: Holm-adjusted p > 0.05 against all-pairs SDM and |Delta MAP| < 0.005 on the test half,
  and its test MAP at least the midpoint of FI and SDM on the test half (half of SDM's gain kept).
- P4. PMI segmentation (theta from development queries) within 0.005 test MAP of all-pairs SDM, Holm-adjusted
  p > 0.05.
- P5. The random control's median test MAP is below title segmentation's by at least 0.002, with at least 20 of 30
  seeds below.
- P6. The naive segmenter joins at least 80% of the test queries' adjacent analyzed pairs that occur in the
  collection as ordered pairs, and |Delta MAP| < 0.003 against all-pairs SDM on the test half.
- P7. Quoting every title segment lowers BM25's test MAP by at least 0.05, and at least 30% of the relevant pairs (as
  defined above) fail the filter.
- P8. The oracle over quoted versions beats unquoted BM25 on test MAP for title segments and for random segments
  (median over seeds), and random's oracle gain is at least half of the title segmentation's.

## E2. ORCAS-I gold: intent classifiers

Data: `ORCAS-I-gold.tsv`, ORCAS-I v1.0.0 (TU Wien research data, DOI 10.48436/pp7xz-n9a06, CC BY 4.0), MD5
d7634ed17e676afb015ae16d867a0809, 1,000 rows. Only the gold file is used: no ORCAS-I rule output and no weak labels
(ORCAS-I's rules were developed partly on AOL queries). Labels collapsed to three classes: informational = factual
+ instrumental + abstain; navigational; transactional. The annotators used the clicked page when in doubt (ORCAS-I
section 5.2), so URL features share evidence with the labels: methods that read the clicked URL measure agreement with
labels built with the click in view, not intent read from the query alone.

Methods:

1. majority: always informational.
2. Jansen query-only (Jansen et al. 2008, section 5.2; their term databases are unpublished, so the term list is the
   examples they print): navigational if the query holds a token matching
   `[a-z0-9-]+\.(com|org|net|edu|gov|mil|int|info|biz|io|co|us|uk|ca|tv|me)` or the word `www` or `http`, or has fewer
   than 3 whitespace-separated words; else transactional if a word is in {movie, movies, song, songs, lyrics, recipe,
   recipes, image, images, humor, porn, download, downloads, software, audio, video, videos, pictures, games, buy,
   chat, jpeg, zip, mp3}; else informational. Variant 2b: the same without the length rule.
3. click rule: navigational if the Levenshtein ratio (|a| + |b| - Lev(a, b)) / (|a| + |b|), unit-cost edit distance,
   between the query with spaces removed and the clicked URL's domain label is at least tau, or if the query holds a
   domain suffix or `www`/`http` as in 2; else 2's transactional or informational decision. Domain label: the host
   without a leading `www.`, split on dots; the label before a two-letter country code preceded by one of {co, com,
   org, net, ac, gov, edu}, else the second-to-last label. Primary (registered): tau = 0.55, ORCAS-I's published
   value. Secondary (labeled as such): tau chosen on each training half of the 30 splits below from {0.30, 0.35, ...,
   0.90} by macro-F1 (ties: the value nearest 0.55), applied to its test half.
4. logistic regression (scikit-learn 1.5.2, `LogisticRegression(class_weight='balanced', C=1.0, solver='lbfgs',
   max_iter=2000)`) on TF-IDF word 1-2-grams and TF-IDF `char_wb` 2-4-grams of the query (default `TfidfVectorizer`
   settings otherwise), stacked; variant 4b adds TF-IDF words (`[a-z0-9]+`) of the clicked URL without its scheme.
   30 stratified 50/50 splits (`train_test_split(test_size=0.5, stratify=y, random_state=s)`, s = 0..29), test halves
   only.

Measures and tests: accuracy, macro-F1, per-class precision and recall, Cohen's kappa against gold. Deterministic
methods (1, 2, 2b, 3 at 0.55) on all 1,000 with percentile bootstrap 95% intervals (2,000 resamples, seed 1) of
macro-F1. Exact two-sided McNemar tests on per-query correctness: 3 against 2, 3 against 2b, 2 against 2b, Holm
over the three. Seeded methods (4, 4b, 3 with tuned tau): median and quartiles over the 30 test halves; per split, the
difference from method 3 (tau 0.55) on the same test half, with the count of splits above and a Wilcoxon signed-rank
test over the 30 splits (splits overlap, so its p-value is indicative only). Break-even ratio (the page's
Proposition 1): treating the queries a method labels informational, with gain G on informational queries and loss L
on navigational ones (transactional assumed unaffected), gating beats treating every query iff L/G > pi_I (1 - r) /
(pi_N (1 - f)), r the informational recall and f the share of navigational queries labeled informational; computed
from each method's confusion counts (deterministic: all 1,000; seeded: median over test halves).

Predictions:

- P9. Jansen query-only (2): accuracy 0.65 to 0.80, macro-F1 at most 0.60, navigational precision at most 0.35.
- P10. The click rule (3, tau 0.55), which reads the clicked domain that the annotators also had in view in doubtful
  cases, agrees with the gold navigational labels far more than 2: navigational recall at least 0.60, macro-F1 at
  least 0.10 above 2, Holm-adjusted McNemar p < 0.05. This is agreement with labels built with the click in view.
- P11. Logistic regression on the query alone (4): median macro-F1 0.55 to 0.70. With URL words (4b): median macro-F1
  at least 0.70 and above 4 in at least 25 of 30 splits; as with P10, 4b's advantage measures agreement with labels
  assigned with the click available.
- P13. The break-even ratio exceeds 1 for every query-only method (2, 2b, 4) and is below 1 for the click rule (3).

## E3. This site's search: quoting known phrases

Data: `tools/search/queries.tsv` at the commit (58 known-item queries with their target page, both halves pooled).
The index is built in-process in the run copy from `app/content/library/` at the commit, as `tools/search/evaluate.py`
does (`app.search.SearchIndex(wiki.all())`). Ranking: `SearchIndex.search(query, limit=1000, correct=False)`, which is
BM25F with the title bonus and the exact-title ordering, **without the dense fusion of full results on either side**
(quoted queries are BM25F alone on the site; the unquoted baseline is run the same way so that only the quoting
differs; spelling correction is off on both sides). Phrase handling is checked in `app/query.py` at the commit.

Method: segment each query by (a) Wikipedia titles as in E1 and (b) the site's own page titles (tokens as in E1, 2
to 6 tokens, first and last not in cranexp's stop list, same dynamic programming); quote every multiword segment
(`"..."`); record the target's rank (reciprocal rank 0 if absent from the results). Oracle over the 2^m quoted
versions per query by reciprocal rank.

Measures: MRR, number of queries with at least one multiword segment, queries whose target rank changes, queries
whose target is filtered out; paired randomization test on reciprocal ranks (`cranexp.randtest`, 20,000 trials,
seed 1).

Predictions:

- P14. Under all-quoted, at most 10 of 58 queries change the target's rank, |Delta MRR| <= 0.03, and the change is not
  significant (p > 0.05), for both title sources.
- P15. At least one target is filtered out because its page writes the phrase differently (hyphen, plural, a word
  between).

## Run time estimate

About 6 minutes on this machine's CPU (titles streamed once; Cranfield features; 30 seeds; 30 logistic regressions;
site index build).
