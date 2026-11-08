---
title: Comparing Ranking Models
summary: An experiment running Boolean retrieval, TF-IDF with cosine normalization, the Binary Independence Model, and BM25 on the Cranfield collection. Setup, results by MAP, P@10, and nDCG@10, significance tests, per-query wins and losses, tuning BM25 on separate queries, and what the comparison does and does not show.
tags: information retrieval, evaluation, BM25, TF-IDF, experiment
topic: probabilistic-retrieval
---

The course presents four models of retrieval in sequence: [[boolean-model|Boolean retrieval]], the [[vector-space-model|vector space model]] with [[tf-idf|TF-IDF]] weighting, the [[binary-independence-model|Binary Independence Model]], and [[okapi-bm25|BM25]]. Ranking was introduced to overcome exact matching, and BM25 to add term frequency and length to the BIM. This article tests those motivations directly, by running all four on the same test collection with the same text processing and measuring them with the methods of [[retrieval-evaluation|evaluation]] (Manning, Raghavan, and Schütze, 2008, chapters 6, 8, and 11). The experiment is small, but it is a real one, and its results agree with what the field found at much larger scale.

## Setup

**Collection.** The Cranfield collection, from the experiments that founded test-collection evaluation (Cleverdon, 1967): 1,400 abstracts of aerodynamics papers and 225 queries, each a natural-language question written by a researcher, with graded relevance judgments (see [[test-collections|test collections]]), loaded with the ir_datasets library (MacAvaney et al., 2021). Grades 1 to 4 were treated as relevant for binary measures. Grade 1 marks a complete answer and grade 4 a reference of minimum interest, so nDCG used 5 minus the grade as the gain. Queries have 7.2 relevant documents on average.

**Text processing.** Every model used the same analysis: lowercase, split on non-alphanumeric characters, remove a 33-word stop list (Lucene's English list), and stem with the original [[porter-stemmer|Porter algorithm]]. The documents average 111.6 tokens after processing, and the vocabulary has 4,803 terms.

**Models.**

| Model | Scoring |
|---|---|
| Boolean AND | documents containing every query term, in document order |
| TF-IDF | cosine similarity with lnc.ltc weighting (see [[tf-idf-variants|variants of TF-IDF]]) |
| BIM | Robertson–Spärck Jones weight with no relevance information: $p_t = 0.5$, smoothed $u_t$, as in my HW04 |
| BM25 | $k_1 = 1.2$, $b = 0.75$, Lucene's IDF (see [[implementing-bm25|implementing BM25]]) |

**Measures.** Mean average precision over the top 1,000 results (the feedback and variant experiments in other articles rank all 1,400 documents, which makes no practical difference here), precision at 10, and nDCG at 10, with paired randomization tests on per-query average precision (see [[significance-testing|significance testing]]).

## Results

| Model | MAP | P@10 | nDCG@10 | Queries with no results |
|---|---|---|---|---|
| Boolean AND | 0.010 | 0.006 | 0.013 | 216 |
| BIM (no relevance information) | 0.220 | 0.172 | 0.268 | 0 |
| TF-IDF (lnc.ltc) | 0.294 | 0.228 | 0.356 | 0 |
| BM25 | 0.307 | 0.234 | 0.368 | 0 |

Pairwise comparisons on average precision:

| Comparison | MAP difference | Queries better | Queries worse | $p$ |
|---|---|---|---|---|
| TF-IDF over BIM | +0.074 | 166 | 51 | < 0.001 |
| BM25 over BIM | +0.086 | 192 | 25 | < 0.001 |
| BM25 over TF-IDF | +0.012 | 129 | 84 | 0.075 |

## What the results show

**Boolean AND fails on natural-language queries.** The Cranfield queries are full questions, such as "what similarity laws must be obeyed when constructing aeroelastic models of heated high speed aircraft". Even after stop-word removal, requiring every word to appear in a document returns nothing for 216 of the 225 queries. This is the feast-or-famine problem of the [[boolean-model|Boolean model]], in its famine form. Boolean retrieval was designed for short queries carefully composed by expert searchers, not for questions in plain language. On such questions, ranked retrieval returns useful results where strict conjunction returns none.

**Term frequency matters.** The BIM sees only whether a term is present. TF-IDF and BM25 also count how often it occurs and correct for document length. Both beat the BIM decisively, by a third or more in MAP, and on most queries individually. This reproduces the finding, from the early TREC evaluations, that binary probabilistic weighting fell short of weighting that used term frequency, which was the motivation for BM25 (Robertson and Walker, 1994).

**BM25 and TF-IDF are close.** BM25 is better on average and wins on more queries, 129 to 84, but the difference in MAP, 0.012, is not significant at the 0.05 level. On a small collection of short, uniform abstracts, carefully normalized TF-IDF is a strong method, and BM25's advantages, saturation and tunable length normalization, have less to work with. On larger and more varied collections, BM25's margin is typically larger and more consistent.

## Tuning BM25

BM25 has two parameters. To tune them fairly, the 225 queries were split at random into a development set of 112 and a test set of 113, as [[test-collections|test collections]] recommends. A grid search over $k_1 \in \{0.3, 0.6, 0.9, 1.2, 1.5, 2.0, 3.0\}$ and $b \in \{0, 0.25, 0.5, 0.75, 1\}$ on the development queries chose $k_1 = 1.5$ and $b = 0.75$.

| | Development queries | Test queries |
|---|---|---|
| Default ($k_1 = 1.2$, $b = 0.75$) | 0.316 | 0.297 |
| Tuned ($k_1 = 1.5$, $b = 0.75$) | 0.320 | 0.300 |

Tuning gained 0.004 on the queries it was tuned on and 0.003 on the unseen ones. The defaults are close to optimal for this collection, which is common: values near $k_1 = 1.2$ and $b = 0.75$ work well across many collections (Robertson and Zaragoza, 2009), which is why they became the defaults. The gain on development queries slightly exceeds the gain on test queries, the usual sign of a little overfitting.

## Adding relevance information

The BIM was designed to use relevance judgments, and the comparison above denies it any. [[relevance-feedback|Relevance feedback]] supplies them. Using the judgments of each query's top 10 documents raised the BIM's effectiveness on the remaining documents by nearly half, and Rocchio feedback more than doubled that of TF-IDF. [[pseudo-relevance-feedback|Pseudo-relevance feedback]], which needs no judgments, raised BM25's MAP from 0.307 to 0.324 with settings fixed in advance, while harming 91 of the 225 queries.

## Limits of the comparison

The results should be read with the limits of the experiment in mind:

- **One small, old collection.** Cranfield is 1,400 abstracts in one technical field, and its queries are unusually long and well formed. Results on web pages, news, or short keyword queries can differ.
- **One text processing pipeline.** Different stop lists, stemmers, or tokenizers would change every number, though usually not the ordering of models.
- **Default settings.** Each model was run largely with standard settings. A model tuned more carefully may close or widen a gap.
- **No modern methods.** [[learning-to-rank|Learned rankers]] and neural models, which exceed all four on collections they are trained for, are outside the course and this comparison.

Within those limits, the experiment shows each step of the course's progression doing what it was designed to do. Ranking answers the questions that strict Boolean matching cannot, term frequency and length normalization improve on binary weighting, and BM25 with default settings matches or slightly exceeds standard TF-IDF weighting without needing relevance information.

## References

- Cleverdon, C. W. (1967). The Cranfield tests on index language devices. *Aslib Proceedings*, 19(6), 173–194.
- MacAvaney, S., Yates, A., Feldman, S., Downey, D., Cohan, A., and Goharian, N. (2021). Simplified data wrangling with ir_datasets. In *Proceedings of SIGIR 2021*, 2429–2436.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapters 6, 8, and 11. Cambridge University Press.
- Robertson, S. E., and Walker, S. (1994). Some simple effective approximations to the 2-Poisson model for probabilistic weighted retrieval. In *Proceedings of SIGIR 1994*, 232–241.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
