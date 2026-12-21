---
title: Comparing Ranking Models
summary: Boolean AND, TF-IDF with lnc.ltc cosine weighting, the Binary Independence Model and BM25 run on all 225 Cranfield queries with one text pipeline. Query 185 under each model; MAP, P@10 and nDCG@10; why Boolean AND returns nothing for most natural-language questions; what term frequency and length add to the BIM; BM25 against TF-IDF query by query, with query 17 scored term by term; randomization, sign, t and bootstrap tests with Holm's correction; tuning BM25 on held-out queries; what relevance feedback and other rankers add; four worked problems.
tags: information retrieval, evaluation, BM25, TF-IDF, experiment
parent: probabilistic-retrieval
---

On Cranfield's 225 queries, with one text pipeline and standard settings, mean average precision (MAP) is 0.010 for strict Boolean AND, which returns nothing for 216 queries, 0.220 for the Binary Independence Model (BIM) without relevance information, 0.294 for TF-IDF with lnc.ltc cosine weighting, and 0.307 for BM25 ($k_1 = 1.2$, $b = 0.75$). TF-IDF and BM25 each beat the BIM in a paired randomization test ($p < 0.001$). BM25's lead over TF-IDF, 0.012, is not significant ($p = 0.075$; bootstrap 95 percent interval $-0.001$ to $0.026$), although BM25 is better on more queries, 129 to 84 (sign test $p = 0.0025$). BM25 tuned on 112 queries gained 0.003 on the other 113. Limits: one small collection of abstracts with full-sentence questions, one pipeline, default settings, one random tuning split.

Cranfield query 185 asks for *experimental studies on panel flutter*, and 9 of the collection's 1,400 aerodynamics abstracts are judged relevant to it. Strict [[boolean-retrieval|Boolean]] AND returns two abstracts, both relevant, and nothing else, for an average precision of 0.222. TF-IDF reaches 0.624, the [[binary-independence-model|Binary Independence Model]] 0.659, and [[okapi-bm25|BM25]] 0.784. Taken in the order Manning, Raghavan and Schütze (2008) present them (chapters 1, 6 and 11), each model beats the one before it on this query. Over all 225 queries the order does not hold: the BIM falls below TF-IDF, and BM25's lead over TF-IDF is too small for 225 queries to establish.

A comparison of ranking models runs every model on the same documents and queries, with the same text processing and the same relevance judgments, and compares their scores query by query. Holding everything else fixed is what lets a difference be credited to the model. The comparison matters because each later model answers a limitation that the texts name in an earlier one. Manning, Raghavan and Schütze (2008, §1.4) write that AND operators tend to give high precision and low recall. The same book (§11.4.3) says the BIM was designed for short catalog records and abstracts, and that a model for full-text collections "should pay attention to term frequency and document length". A shared experiment asks whether those limitations show up as differences larger than the variation from query to query.

This page assumes [[boolean-model|The Boolean Retrieval Model]], [[tf-idf-variants|Variants of TF-IDF Weighting]], the [[binary-independence-model|Binary Independence Model]] and [[okapi-bm25|Okapi BM25]] for the models, and [[mean-average-precision|Mean Average Precision]] and [[significance-testing|Comparing Systems with Significance Tests]] for the measures and tests. It is the home of the four-model comparison on Cranfield and of the query-by-query analysis of BM25 against TF-IDF. It follows Manning, Raghavan and Schütze (2008, §6.4.3, §8.1 and §11.4.3) and Robertson and Zaragoza (2009, §3.4 and §3.5). The main table, the pairwise tests and the tuning split are computed by `tools/experiments/cranfield/cranexp.py`; the precision-recall curves, per-query differences, bootstrap, $t$ test, Holm's adjustment, query 17 and the worked problems by `tools/experiments/cranfield/compare_detail.py`; the figures by `tools/figures/comparing-ranking-models.py`. The numbers were reproduced on 20 December 2026 with ir_datasets 0.6.3, NLTK 3.10.4 and Python 3.11, and are rounded at the last digit shown.

## One collection, one pipeline, four models

**Collection.** The Cranfield collection has 1,400 abstracts of aerodynamics papers and 225 queries, each a natural-language question; [[test-collections|Test Collections and the Cranfield Paradigm]] tells how its questions and judgments were made. It was loaded with the ir_datasets library (MacAvaney et al., 2021). Judgments are graded from 1, a complete answer, to 4, a reference of minimum interest; grades 1 to 4 count as relevant for the binary measures, and nDCG uses $5 - \text{grade}$ as the gain, with the code −1 treated as nonrelevant. A query has 7.2 relevant documents on average.

**Text processing.** Every model used the same analysis, in this order:

1. lowercase the text;
2. split on non-alphanumeric characters;
3. remove the 33 words of Lucene's English [[stop-words|stop list]];
4. stem with the original [[porter-stemmer|Porter algorithm]] (NLTK's `ORIGINAL_ALGORITHM` mode).

After processing, the documents average 111.6 tokens, and the vocabulary has 4,803 terms.

**Models.** The table gives each model's scoring as the scripts compute it.

| Model | Scoring |
|---|---|
| Boolean AND | documents containing every query term, in ascending document number |
| TF-IDF | cosine similarity with lnc.ltc weighting: log-weighted term frequency in both vectors, base-10 IDF on the query side only, cosine normalization of both ([[tf-idf-variants|Variants of TF-IDF Weighting]]) |
| BIM | the Robertson–Spärck Jones weight without relevance information, $p_t = 0.5$ and $u_t = (\mathrm{df}_t + 0.5)/(N + 1)$, in base-10 logs, summed over the distinct query terms a document contains |
| BM25 | $k_1 = 1.2$, $b = 0.75$, Lucene's IDF $\ln\bigl(1 + \frac{N - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}\bigr)$, a repeated query term counted again ([[implementing-bm25|Implementing BM25]]) |

Ties in score are broken by ascending document number. That choice matters for the BIM, whose scores tie for every document with the same set of query terms: [[implementing-evaluation-measures|Implementing Evaluation Measures]] finds its MAP 0.2204 under this rule and 0.2182 under trec_eval's, with 179 queries changing, while TF-IDF and BM25 barely move.

**Measures.** Each run keeps a query's top 1,000 documents.

- [[mean-average-precision|Mean average precision]] over those 1,000.
- Precision at 10 (the fraction of the top ten that is relevant) and [[ndcg|nDCG]] at 10.
- Paired randomization tests on per-query average precision: 20,000 random sign assignments, seed 1 ([[significance-testing|Comparing Systems with Significance Tests]]; [[permutation-tests|Permutation Tests]] proves why such a test is valid).

## Results on the 225 Cranfield queries

**Example (Boolean AND over all queries).** Boolean AND put query 185's two relevant abstracts first and second, yet its MAP over all 225 queries is 0.010: query 185 is one of only nine queries for which it returns anything. The four models on all 225 queries:

| Model | MAP | P@10 | nDCG@10 | Queries with no results |
|---|---|---|---|---|
| Boolean AND | 0.010 | 0.006 | 0.013 | 216 |
| BIM (no relevance information) | 0.220 | 0.172 | 0.268 | 0 |
| TF-IDF (lnc.ltc) | 0.294 | 0.228 | 0.356 | 0 |
| BM25 ($k_1 = 1.2$, $b = 0.75$) | 0.307 | 0.234 | 0.368 | 0 |

The three ranked models compared in pairs, on per-query average precision:

| Comparison | MAP difference | Queries better | Queries worse | $p$ |
|---|---|---|---|---|
| TF-IDF over BIM | +0.074 | 166 | 51 | < 0.001 |
| BM25 over BIM | +0.086 | 192 | 25 | < 0.001 |
| BM25 over TF-IDF | +0.012 | 129 | 84 | 0.075 |

In both comparisons with the BIM, none of the 20,000 random sign assignments reached the observed difference, so $p = 1/20{,}001$, the smallest value the test can give with that many trials.

MAP condenses each ranking into one number. The interpolated precision-recall curves, averaged over the 225 queries, show where along the ranking the models differ ([[ranked-retrieval-evaluation|Evaluating Ranked Results]] defines them):

{{figure: pr-curves.svg | Interpolated precision at eleven recall levels, averaged over the 225 Cranfield queries. Notice that BM25 (circles) and TF-IDF (squares) nearly coincide, BM25 slightly ahead at low and middle recall. The BIM (triangles) is 0.1 or more below both at recall 0 to 0.3, and Boolean AND (diamonds) is near zero everywhere because it returns nothing for most queries.}}

At recall 0, the BIM's interpolated precision is 0.455, against 0.563 for TF-IDF and 0.580 for BM25. At recall 0.5 the three are 0.238, 0.326 and 0.342; by recall 1 they are 0.083, 0.113 and 0.114. BM25 and TF-IDF differ by about 0.02 at most, at low and middle recall, and by 0.004 or less from recall 0.7 on.

## Boolean AND returns nothing for most natural-language questions

Strict conjunction fails on Cranfield because its queries are full questions. Query 1, for example, asks "what similarity laws must be obeyed when constructing aeroelastic models of heated high speed aircraft". After stop-word removal and stemming, the queries still have 11.6 distinct terms on average, from 3 to 29. Requiring every one of them to appear in a document returns nothing for 216 of the 225 queries. The nine queries that return something have four to seven analyzed terms each, and between them they retrieve 20 documents. Query 185, with four terms, is one of the nine.

This is the famine side of exact matching: [[boolean-model|The Boolean Retrieval Model]] shows a query swinging between too few documents and too many, with no ranking to say which to read first. Manning, Raghavan and Schütze (2008, §1.4) describe typical expert Boolean queries as "carefully defined and incrementally developed until they obtain what look to be good results". The Cranfield questions were written in plain language and run once, so this experiment measures Boolean AND as a ranking model on such questions, not what a searcher could do by rewriting them. On these questions the three ranked models return the relevant abstracts that strict conjunction does not.

The mean hides how Boolean AND does on the nine queries it answers. On query 172 it returns five documents and scores an average precision of 1; on query 70 it returns one, not relevant, and scores 0.

## Term frequency and length separate the BIM from the other two

The BIM sees only whether a term occurs in a document. TF-IDF and BM25 also count how often it occurs and correct for the document's length. On Cranfield both beat the BIM by a third or more in MAP (0.294 and 0.307 against 0.220) and on most queries individually, 166 and 192 of the 225.

The two additions can be separated within BM25 itself. [[implementing-bm25|Implementing BM25]] runs the same queries over a grid of settings. At $k_1 = 0$, which discards term frequency, BM25 scores 0.225, close to the BIM's 0.220. At $k_1 = 1.2$ with $b = 0$, which counts term frequency but ignores length, it scores 0.271, and with $b = 0.75$, the default, 0.307. On this collection, then, term frequency and length normalization each account for a share of the gap.

Robertson and Walker (1994) set out to bring within-document term frequency, document length and within-query term frequency into the probabilistic model (§1), and they measured the same kind of gap on TREC. On topics 101 to 150, with queries built from the title and concepts fields, binary weights (their BM1) reached an average precision of 0.199, against 0.300 for their BM11, whose term-frequency component is scaled by document length (equation 10; the separate length correction was set to zero in that table, Table 1). Those experiments searched about 743,000 documents (§7.2), against Cranfield's 1,400. Robertson and Zaragoza (2009, §3.5.1) cite the paper as the original BM25.

Cranfield's abstracts are the kind of text for which Manning, Raghavan and Schütze (2008, §11.4.3) say the BIM "works reasonably", though they describe it as designed for abstracts "of fairly consistent length", and two of Cranfield's 1,400 abstracts are empty after processing while the rest run from 19 to 414 tokens. The BIM does not lose everywhere. Query 185 is one of the 51 queries on which TF-IDF does worse than the BIM, 0.624 against 0.659.

## BM25 and TF-IDF are close on Cranfield

BM25 has the higher MAP and is better on more queries, 129 to 84, with 12 tied. But its lead of 0.012 in MAP is not significant at the 0.05 level ($p = 0.075$), and a $t$ test, a bootstrap interval and Holm's adjustment agree.

Robertson and Zaragoza (2009, §3.4.3, p. 356) write that BM25's saturating function of term frequency "has frequently been shown to work better than traditional tf*idf", meaning a weight linear in term frequency. The TF-IDF run here is not linear: lnc.ltc uses $1 + \log_{10} \mathit{tf}$. Robertson and Zaragoza (2009, §3.5, p. 360) note that a $1 + \log \mathit{tf}$ curve has "a somewhat similar shape" to BM25's saturation, though without its maximum. Our reading, not tested here, is that this similarity is part of why the two are close on Cranfield: the claim Robertson and Zaragoza make concerns a weight linear in term frequency, so it does not predict how BM25 should do against a logarithmic one. This experiment cannot say what happens on larger and more varied collections.

## Per-query differences between BM25 and TF-IDF

A difference of 0.012 in MAP is an average over 225 queries that differ far more individually. On query 185, BM25 beats TF-IDF by 0.160; only 23 of the other 224 queries show a larger difference between the two models, in either direction. Plotting each query's average precision under the two models shows how the average arises:

{{figure: per-query.svg | Left: each point is one of the 225 queries, at its TF-IDF average precision (horizontal) and its BM25 average precision (vertical); points above the dashed diagonal are queries where BM25 does better. Right: the per-query differences, sorted. Notice that most differences are small, a few are larger than 0.3 in either direction, and the positive side is somewhat larger, which is all a MAP difference of 0.012 means.}}

Most queries sit close to the diagonal: on the 136 queries whose difference is below 0.05, the two models' top ten documents share 7.7 on average. The large differences fall on both sides, so the lead of 0.012 is the net of many differences in both directions rather than the effect of a few queries. Problem 1 below shows how the count of wins and the mean answer different questions about the same differences.

### Query 17: the same evidence added up differently

The largest single disagreement shows how two models that weight the same words can rank a query's documents so differently. Query 17 is BM25's largest loss against TF-IDF. It asks "can the three-dimensional problem of a transverse potential flow about a body of revolution be reduced to a two-dimensional problem". That analyzes to 14 terms, among them *dimension* and *problem* twice each. It has two relevant documents, 106 and 196. TF-IDF ranks document 106 first and has an average precision of 0.514. BM25 ranks it sixth and has 0.092. BM25's first document is 1108, *a study of second-order supersonic flow theory*, not relevant, which TF-IDF ranks third. The contribution of each query term to documents 106 and 1108 under each model:

| Term | df | Doc 106 tf | Doc 1108 tf | TF-IDF, 106 | TF-IDF, 1108 | BM25, 106 | BM25, 1108 |
|---|---|---|---|---|---|---|---|
| transvers | 61 | 2 | | 0.085 | | 5.18 | |
| potenti | 58 | 3 | | 0.099 | | 5.74 | |
| revolut | 77 | 3 | 2 | 0.090 | 0.043 | 5.23 | 3.47 |
| bodi | 293 | 4 | 5 | 0.053 | 0.030 | 2.96 | 2.58 |
| flow | 730 | 3 | 6 | 0.020 | 0.013 | 1.18 | 1.12 |
| can | 289 | | 4 | | 0.029 | | 2.45 |
| three | 140 | | 2 | | 0.034 | | 2.76 |
| dimension (twice in query) | 237 | | 2 | | 0.034 | | 4.26 |
| problem (twice in query) | 323 | | 6 | | 0.038 | | 5.04 |
| reduc | 130 | | 3 | | 0.040 | | 3.35 |
| **Total** | | | | **0.347** | **0.260** | **20.28** | **25.03** |

Document 106, *the transverse potential flow past a body of revolution*, is a 44-token abstract that matches five query terms, among them the most specific, *transverse*, *potential* and *revolution*, several times each. Document 1108 is a 170-token abstract that matches eight, mostly general ones such as *can*, *three*, *problem* and *reduce*. The two models combine these matches in different ways, read from their formulas:

- **TF-IDF with cosine normalization** divides every contribution by the length of the document's weight vector. Document 1108's vector has length 11.5, against 6.2 for document 106, so each of its matches counts for less.
- **BM25** lets each matching term add its own saturated contribution. Length enters only through each term's saturation, which comes sooner in a short document; it does not divide the whole score. Eight moderate matches then outweigh five strong ones.
- **Repeated query terms** count twice in BM25, as in Lucene, so *dimension* and *problem* add 4.26 and 5.04, the largest of document 1108's contributions. Under ltc weighting a term that occurs twice in the query gets $1 + \log_{10} 2$, about 1.3 times the weight of a single occurrence, and in TF-IDF's column those two terms rank third and fourth among document 1108's contributions.

Within document 106 the two models order the five terms' contributions identically. The disagreement lies in how the matches are added up and scaled by length, and in how much a repeated query term weighs.

On query 173 the opposite happens. It asks for "references on lyapunov's method on the stability of linear differential equations with periodic coefficients". TF-IDF ranks first document 532, a 46-token abstract on the pitch-yaw stability of a missile by Lyapunov's second method, which is not judged relevant, and puts the two relevant abstracts second and third, for an average precision of 0.583. BM25 ranks the two relevant abstracts first and second, for 1.000.

## How confident the BM25 lead over TF-IDF is

**Example (129 wins against 84 losses).** On Cranfield's 225 queries BM25 beats TF-IDF on 129 and loses on 84. That count shows that BM25 is better on more queries than chance would give (Problem 1 runs the sign test), but not that its mean average precision is higher on queries like these. The per-query differences are large in both directions (query 17's loss of 0.422, query 173's gain of 0.417), with a standard deviation of 0.103 against a mean of 0.012 (Problem 2), so 225 of them leave the mean uncertain. A count of wins records only their directions.

The paired randomization test of [[significance-testing|Comparing Systems with Significance Tests]] asks about the mean. If the labels "BM25" and "TF-IDF" were arbitrary, each query's difference would be as likely to point one way as the other. So the test keeps the 225 per-query differences in average precision and, in each of 20,000 trials, flips the sign of each difference at random. In 1,495 of the trials the mean difference is at least as large in magnitude as the observed 0.0124. The observed assignment of signs counts as one more sample, so the $p$ value is $(1{,}495 + 1)/(20{,}000 + 1) = 0.075$. The bare fraction of trials, $1{,}495/20{,}000$, is not a valid $p$ value ([[permutation-tests|Permutation Tests]], Theorem 6).

Other ways of asking the same question agree ([[paired-comparisons-of-models|Paired Comparisons of Models]] relates them):

- A paired $t$ test gives $t = 1.80$ with 224 degrees of freedom, $p = 0.073$.
- A [[bootstrap-confidence-intervals|bootstrap]] 95 percent [[confidence-intervals|confidence interval]] for the mean difference, from 10,000 resamplings of the queries (seed 11), runs from $-0.001$ to $0.026$. It barely includes zero.
- Three comparisons were made, so the chance of at least one false positive is higher than 0.05. Holm's adjustment ([[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]] covers it) multiplies the smallest $p$ value by 3, the next by 2 and the largest by 1. The two comparisons with the BIM stay below 0.001, and BM25 against TF-IDF stays at 0.075. No conclusion changes.

"Not significant" here means that 225 queries are not enough to distinguish a mean difference of this size from the variation in per-query results. It does not mean that the models are equivalent. The interval says that the mean difference on queries like these is plausibly anywhere from a slight loss to a gain of about 0.026. [[comparing-systems-across-tasks|Comparing Systems Across Many Tasks]] compares twelve Cranfield runs at once, BM25, TF-IDF and the BIM among them.

## Tuning BM25 on held-out queries

Tuning BM25's two parameters on Cranfield does not open a clearer gap over TF-IDF: on the 113 test queries below, TF-IDF scores 0.2886 and tuned BM25 0.3002, a difference a paired randomization test does not find significant ($p = 0.25$). To tune them fairly, the 225 queries were split at random (seed 7) into a development set of 112 and a test set of 113, as [[test-collections|Test Collections and the Cranfield Paradigm]] recommends, following Manning, Raghavan and Schütze (2008, §8.1). A grid search over $k_1 \in \{0.3, 0.6, 0.9, 1.2, 1.5, 2.0, 3.0\}$ and $b \in \{0, 0.25, 0.5, 0.75, 1\}$ on the development queries chose $k_1 = 1.5$ and $b = 0.75$.

| | Development queries | Test queries |
|---|---|---|
| Default ($k_1 = 1.2$, $b = 0.75$) | 0.316 | 0.297 |
| Tuned ($k_1 = 1.5$, $b = 0.75$) | 0.320 | 0.300 |

Tuning gained 0.004 on the queries it was tuned on and 0.003 on the unseen ones. One split is one draw. [[test-collections|Test Collections and the Cranfield Paradigm]] repeats the split 30 times on the same grid and finds a median gain of 0.0071 on the tuning half and 0.0020 on the held-out half, so the shrinkage seen here is the usual pattern and not luck of this split. The same grid evaluated on all 225 queries, and extended, is plotted in [[implementing-bm25|Implementing BM25]]: it has a broad plateau around the defaults.

The defaults are close to the best setting found for this collection. Robertson and Zaragoza (2009, §3.5, pp. 360–361) write that experiments "suggest that in general values such as 0.5 < b < 0.8 and 1.2 < k1 < 2 are reasonably good in many circumstances", and add that there is "also evidence that optimal values do depend on other factors (such as the type of documents or queries)". The usual defaults sit at the edge of the first range and inside the second.

## What relevance information adds

The BIM was designed to use relevance judgments, and the comparison above denies it any. Two other pages supply them on the same queries:

- [[relevance-feedback|Relevance Feedback]] judges each query's top 10 documents and scores the remaining ones (the residual collection). Reweighting with the Robertson–Spärck Jones weight raises the BIM's residual MAP from 0.095 to 0.140, and Rocchio feedback raises TF-IDF's from 0.114 to 0.258.
- [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]], which needs no judgments, adds 10 terms from BM25's top 10 documents at weight 0.5, settings chosen in advance, and raises BM25's MAP from 0.307 to 0.324 ($p = 0.021$), improving 128 queries and harming 91.

## Limits of the comparison

- **One small, old collection.** Cranfield is 1,400 abstracts in one technical field, and its queries are full questions, 17 words at the median ([[test-collections|Test Collections and the Cranfield Paradigm]]). Results on web pages, news or short keyword queries can differ.
- **One text pipeline.** Other stop lists, stemmers or tokenizers would change the numbers. Without the Porter stemmer, for example, BM25's MAP is 0.282 rather than 0.307 ([[significance-testing|Comparing Systems with Significance Tests]]). Whether the order of the models would change was not measured.
- **Default settings.** Each model ran with standard settings, and TF-IDF with one weighting scheme of many ([[tf-idf-variants|Variants of TF-IDF Weighting]]). A model tuned more carefully may close or widen a gap.
- **Four classical models.** Other rankers have been run on the same 225 queries on their own pages. Query likelihood with its best smoothing reaches a MAP of 0.284 ([[language-models-for-retrieval|Language Models for Retrieval]]), the sequential dependence model 0.291 ([[term-dependence-models|Term Dependence Models]]), and the inference network's `#sum` belief 0.311, not significantly above BM25 ($p = 0.12$; [[inference-network-model|Bayesian Inference Networks]]). Four linear learned rankers re-ranking BM25's top 100 gained 0.007 to 0.008, none significantly ([[learning-to-rank|Learning to Rank]]). A pretrained dense retriever is level with BM25 in nDCG@10, 0.382 against 0.368 ($p = 0.31$), and fused with it reaches 0.419 ([[dense-passage-retrieval|Dense Passage Retrieval]]); [[learned-sparse-retrieval|Learned Sparse Retrieval]] runs a pretrained SPLADE model from an ordinary inverted index.

## Terms used on this page

- **Average precision (AP):** for one query, the precision at the rank of each relevant document, averaged over all its relevant documents, a missed one counting zero. **MAP** is its mean over queries ([[mean-average-precision|Mean Average Precision]]).
- **P@10:** the fraction of the top ten documents that are relevant.
- **nDCG@10:** discounted cumulative gain of the top ten, divided by that of the best possible ranking, so graded judgments count ([[ndcg|Discounted Cumulative Gain and nDCG]]).
- **Paired randomization test:** a test of whether the mean per-query difference between two systems is zero, built by flipping the signs of the observed differences at random.
- **Sign test:** a test of whether one system is better on more queries than chance would give, ignoring the size of each difference.
- **Bootstrap interval:** a confidence interval from resampling the queries with replacement.
- **Holm's adjustment:** a correction of several $p$ values for the number of comparisons made.
- **Development and test queries:** a split of the queries so that settings chosen on one part are measured on the other.
- **Residual collection:** the documents left after removing those a searcher has judged, used to score feedback fairly.

## Worked problems

Each problem recomputes a number of this page from the data behind it; `compare_detail.py` prints and asserts every one under its "Worked problems" heading.

**Problem 1.** On Cranfield's 225 queries, BM25 has the higher average precision on 129 queries, TF-IDF on 84, and 12 are tied. Test with a sign test whether BM25 wins more often than chance would give, and reconcile the answer with the randomization test's $p = 0.075$.

The sign test of [[significance-testing|Comparing Systems with Significance Tests]] drops the ties and asks how surprising 129 wins in 213 trials would be if each query were a fair coin flip. Under that hypothesis the number of wins is binomial with mean $213/2 = 106.5$ and standard deviation $\sqrt{213 \times \tfrac14} = 7.30$. The observed count is $(129 - 106.5)/7.30 = 3.08$ standard deviations above the mean. The exact two-sided probability of a split at least this uneven is $p = 0.0025$.

So the two tests disagree, and both are right, because they test different statements. The sign test establishes that BM25 beats TF-IDF on more queries than it loses. The randomization test asks whether the *mean* difference in average precision is distinguishable from zero, and at the 0.05 level it is not: the differences are large in both directions (query 17's loss of 0.422, query 173's gain of 0.417), with a standard deviation of 0.103 against a mean of 0.012 (Problem 2), so 225 of them leave the mean uncertain. The sign test counts only their directions. Which statement matters depends on the use. A system judged by its average over queries is described by the second.

**Problem 2.** The 225 per-query differences (BM25 minus TF-IDF) have mean 0.0124 and standard deviation 0.1032. Compute the paired $t$ statistic and a 95 percent confidence interval for the mean difference, and compare the interval with the bootstrap's.

The standard error of the mean is $0.1032/\sqrt{225} = 0.1032/15 = 0.00688$. The statistic is $t = 0.0124/0.00688 = 1.80$. With 224 degrees of freedom the two-sided 5 percent critical value is 1.97, so the interval is

$$0.0124 \pm 1.97 \times 0.00688 = 0.0124 \pm 0.0136,$$

from $-0.001$ to $0.026$. The bootstrap interval, which assumes nothing about the shape of the differences, rounds to the same ends (to four decimals, $-0.0012$ to $0.0260$ for $t$ against $-0.0012$ to $0.0256$ for the bootstrap). The agreement is consistent with the mean of 225 differences being close to normally distributed, and both intervals include zero by a hair.

**Problem 3.** Query 17 has two relevant documents. TF-IDF ranks them 1st and 69th, and BM25 ranks them 6th and 112th. Compute the average precision of each ranking.

Average precision averages, over the relevant documents, the precision at each one's rank ([[mean-average-precision|Mean Average Precision]]). For TF-IDF the precisions are $1/1$ and $2/69$, so the average precision is $(1 + 0.0290)/2 = 0.514$. For BM25 they are $1/6$ and $2/112$, giving $(0.1667 + 0.0179)/2 = 0.092$. The difference, 0.422, comes almost entirely from the first relevant document: moving it from rank 1 to rank 6 costs $(1 - 0.1667)/2 = 0.417$. With only two relevant documents, one displacement near the top decides the query, which is how a single query can outweigh dozens of small wins in a mean.

**Problem 4.** Verify one cell of the query 17 table: the BM25 contribution of *revolut* to document 106, which has 44 tokens and contains the term 3 times. The term occurs in 77 of the 1,400 abstracts, and the average length is 111.65 tokens.

The IDF is $\ln\bigl(1 + \frac{1400 - 77 + 0.5}{77 + 0.5}\bigr) = \ln 18.08 = 2.8947$. The length factor is $K = 1.2 \times (0.25 + 0.75 \times 44/111.65) = 0.6547$, well below $k_1 = 1.2$ because the abstract is short. The term-frequency part is $\frac{2.2 \times 3}{3 + 0.6547} = 1.8059$, and the contribution is $2.8947 \times 1.8059 = 5.23$, as in the table. The same term in document 1108, with 2 occurrences in 170 tokens, earns 3.47: fewer occurrences, in a longer document.

## What a mean over 225 queries can settle

A comparison of ranking models is a statement about per-query differences, and each summary of those differences answers its own question. On Cranfield two steps are settled. Ranking answers natural-language questions that strict conjunction cannot: Boolean AND returned nothing at all for 216 of the 225 queries, which no test is needed to read. Term frequency and length normalization improve on binary weighting by a third or more in MAP, far beyond chance in the paired tests. The mean does not settle the third step: BM25 with default settings is better than lnc.ltc TF-IDF on more queries, but 225 queries cannot show that its 0.012 lead in MAP is real. [[significance-testing|Comparing Systems with Significance Tests]] develops the same point for tests: each answers the question its statistic asks. Every summary also hides queries that go the other way: Boolean AND scored 1 on query 172, the BIM beat TF-IDF on query 185, and TF-IDF beat BM25 by 0.422 on query 17.

Those per-query disagreements suggest combining models rather than choosing one, which works only where their errors differ. [[rank-fusion|Rank Fusion]] establishes how several rankings are merged by scores or by ranks, and finds that fusing BM25, query likelihood and TF-IDF on these 225 queries never beat BM25; the three share most of their nonrelevant documents, which the published conditions for fusion count against it. [[hybrid-retrieval|Hybrid Retrieval]] pairs BM25 with a dense retriever, which shares about half as many nonrelevant abstracts with BM25 as the lexical rankers share with one another, and reciprocal rank fusion of the two leads BM25 by 0.051 in nDCG@10 and the dense retriever by 0.037.

## References

- MacAvaney, S., Yates, A., Feldman, S., Downey, D., Cohan, A., and Goharian, N. (2021). Simplified data wrangling with ir_datasets. In *Proceedings of SIGIR 2021*, 2429–2436. Version 0.6.3 of the library was used; the page takes no claim from the paper.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*. Cambridge University Press. Section numbers follow the print edition; quotations were checked in the free online edition (2009).
- Robertson, S. E., and Walker, S. (1994). Some simple effective approximations to the 2-Poisson model for probabilistic weighted retrieval. In *Proceedings of SIGIR 1994*, 232–241. Authors' reprint, whose header gives the pages as 345–354.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
