# Information Retrieval, part 6: Probabilistic Retrieval under the revised guide (2026-12-21)

The sixth part of the Information Retrieval collection, the part's page and its fifteen articles, revised after part 5
([2026-12-20-ir-retrieval-evaluation.md](2026-12-20-ir-retrieval-evaluation.md), #394). Merged part by part, as the
owner approved.

## Method

As in parts 3 to 5, every writer and reviewer was a Claude Opus 5.5 subagent, one writer and one reviewer per page,
with a fix round by the same writer. The brief added part 5's lessons: claims at the strength of their source, the
version of any tool described, a year on every reference, References notes for works not read in full, and no searches
or downloads outside the scratch folder.

- **Pages' own scripts.** Each writer added asserts to its page's own scripts in the fix round, so that every number
  the page takes from them is checked. Scripts that write tracked JSON (or the BM25 tuner demo's data) were run from
  copies outside the repository, and every output came out byte-identical. `twopois.py`, `bm25var.py` and
  `probability_primer.py`'s worked problems had no asserts before.
- **Four shared scripts.** `cranexp.py`, `cranfb.py`, `prf_detail.py` and `compare_detail.py` serve several pages.
  Writers listed the asserts they needed; one agent added them at the end (115 asserts) and made the scripts print the
  numbers the pages stated but no script printed (the test-half split, BM25's precision by rank band, the token
  counts behind the query 185 expansion terms, the spread of abstract lengths). Their JSON is byte-identical.
- **Sources first.** Writers read the original papers where they were open: Robertson and Zaragoza (2009), Robertson
  and Walker (1994), the Okapi TREC-3 paper, Turtle and Croft (1990), the INQUERY TREC papers, Croft (2000), Strohman
  et al. (2005), Zhai and Lafferty (2001, 2004), Metzler and Croft (2005), Salton and Buckley (1990), Xu and Croft
  (1996), Lavrenko and Croft (2001), Zaragoza et al. (2004), Fox and Shaw (1994), Lee (1997), Montague and Aslam (2002),
  Cormack, Clarke and Büttcher (2009), Kamphuis et al. (2020), and the source of Lucene 10.6.1, rank_bm25 0.2.2,
  Pyserini and Indri. Where text extraction garbled a table, reviewers checked the page image. Works read only in
  abstract or through another work say so in References.

The part page was written alongside the articles, synced to their final text, and reviewed last.

Memos, reviews and diffs are kept in `vault-claude/ir-probabilistic-retrieval-2026-12-21/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Probabilistic Retrieval | 1,416 | 3,673 |
| Probability for Information Retrieval | 4,950 | 6,718 |
| The Probability Ranking Principle | 4,665 | 5,931 |
| Binary Independence Model | 6,587 | 7,489 |
| The 2-Poisson Model and Eliteness | 5,916 | 7,787 |
| Okapi BM25 | 5,635 | 7,928 |
| BM25F | 6,324 | 7,392 |
| Bayesian Inference Networks | 4,462 | 6,664 |
| Language Models for Retrieval | 6,995 | 9,176 |
| Term Dependence Models | 6,828 | 8,059 |
| Relevance Feedback | 7,355 | 9,042 |
| Pseudo-Relevance Feedback | 5,319 | 7,139 |
| Query Expansion | 5,539 | 7,349 |
| Implementing BM25 | 5,278 | 7,236 |
| Comparing Ranking Models | 3,843 | 5,347 |
| Rank Fusion | 5,653 | 7,246 |
| Total | 86,765 | 114,176 |

Every results paragraph is within 130 words. Coursework is gone from the pages (the homework and Goodreads links on the
part page and Binary Independence Model, "the course text", "this unit") and from script comments and docstrings
("/wiki/", "the unit's running queries"). Worked problems that reused a textbook exercise's numbers (Language Models,
Relevance Feedback, Query Expansion) now use new numbers, credited, and the scripts assert them.

## What the reviews found

Strength and scope were again the largest class of error:

- The Probability Ranking Principle said every probabilistic model estimates the probability of relevance; language
  models rank by P(q|d). Its proof for any measure with nonincreasing position weights is now marked as the page's own.
- The 2-Poisson weight is unbounded whenever no nonrelevant document is elite (p0 = 0), whatever p1; eliteness equal to
  relevance is needed only for the weight to be linear (Robertson and Walker 1994, §4.1).
- Harter's 2-Poisson fit was "acceptable for the purposes of the study" in his own words, beside the 62 percent
  rejection reported later; Margulis's 70 percent is of frequently occurring words.
- Lucene's collection statistics are not "never stale": they follow the searcher's last-opened index and may count
  deleted documents not yet merged away. Elasticsearch's 1.2 and 0.75 are Lucene's defaults.
- Fox and Shaw fused runs of one system, SMART; neither they nor Cormack et al. measured how far their inputs' errors
  overlapped, so neither result tests Rank Fusion's closing. Only Lee measured overlap.
- Okapi BM25's curve has the 2-Poisson shape at a pace set by experiment; Robertson and Walker say the model "tells us
  nothing" about k1. TREC-3 states that it gives no results for BM25 at different settings.
- Inference networks reduce to Boolean logic only for #and, #or and #not, and the 0.311 against 0.307 difference is not
  established (p = 0.12).

The reviews also corrected the old pages against their sources and scripts:

- Binary Independence Model tested the independence assumption on the whole collection; the assumption is conditional
  on relevance, and within the nonrelevant class 11 abstracts hold both terms against about 1.2 predicted.
- Term Dependence Models: Metzler and Croft's Table 6 marks all four sequential-dependence gains significant (text
  extraction had dropped the dagger). The site's net 2 percent gain is a significant gain from word position
  (0.280 to 0.291, p = 0.0014) less a loss from the length effect of the window features.
- Pseudo-relevance feedback's "conservative settings work best" was contradicted by its own grid; Xu and Croft's own
  test of the poor-query worry (TREC 4) is now reported beside Cranfield's.
- Query Expansion's held-out thesaurus run scored BM25's 0.297 to three decimals, not exactly; query 180's contrast
  between thesaurus and relevance model was contradicted by the script's data.
- Writing asserts found five misrounded numbers, all from rounding a rounded value: the fish weight in Binary
  Independence Model (3.27, not 3.28), two normalized IDFs in Bayesian Inference Networks (0.243 and 0.475), abstract
  858's contribution in Okapi BM25 (2.078), and two cells of Comparing Ranking Models' query 17 table (0.085 and 5.04).
  Probability for Information Retrieval's 9.04 is computed before rounding, not from 7.40 and 0.818.
- Outside the part: TF-IDF's Croft and Harper (1979) entry now carries the published title, with an alias for its old
  bibliography id, and Query Performance Prediction no longer says "the course's BM25".

## Left for later

- Relevance Feedback says reweighting leaves the BIM's ranking unchanged on 56 queries, now qualified on the page; only average precision is
  asserted, because `cranfb.score_with` lacks the rounding `bim()` uses and three rankings order tied documents
  differently. Adding the rounding could change stored values.
- Part pages' entries run five to eight sentences, as in parts 4 and 5; the guide suggests one or two. For the owner.
- `infnet_example.py` keeps its seed `Random(790)`; changing it would change every number on its page.
- The items left by part 5 (A History of Information Retrieval's screening counts, Dynamic Pruning, three part-2 pages
  with unasserted numbers).
