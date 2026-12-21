---
title: Evaluating Ranked Results
summary: Measures for rankings rather than sets, each read from precision and recall at every cutoff and each assuming a place where the reader stops. A worked ranking of ten results traced rank by rank; the sawtooth precision-recall curve, interpolated precision and the 11-point average, with averaged curves for BM25, TF-IDF and the BIM on Cranfield; precision at k and its ceiling; recall and success at k and the ceiling a reranker inherits; R-precision and the break-even point; reciprocal rank; why ROC curves suit retrieval poorly; an interactive demo; and four worked problems, one adapted from a textbook exercise with new numbers.
tags: information retrieval, evaluation, precision, recall, ranking
parent: retrieval-evaluation
---

The measures on this page, all but the ROC curve, read precision and recall at each cutoff and differ in where they assume the reader stops. On a worked ranking of ten results (relevant at ranks 1, 3, 6 and 9; five relevant in all), interpolation smooths the sawtooth precision-recall curve into one that never rises; its 11-point average is 0.566, and BM25's over Cranfield's 225 queries is 0.330. A perfect system's mean precision at 10 on Cranfield is 0.605, against BM25's 0.234. Recall at $k$ bounds the recall of any reranking of the top $k$. R-precision is precision at rank $R$, where precision equals recall. Limits: one constructed ranking and one small collection; on Cranfield query 2, the first 100 results fill 7 percent of the ROC curve's width.

Six short documents about the Arctic stand in for a thesis student's literature in [[what-is-information-retrieval|What Information Retrieval Is]]. Three of them, B, C and D, serve the student's need, and three do not. Ranked for the query `climate arctic biodiversity` by how many of its words each contains, they come out A and B first, then F, then C and E, and D last. Nothing is excluded, so recall is no longer the difficulty. The order is the difficulty now: the student must read all six documents to reach the three useful ones. A ranking that put B, C and D first would hold exactly the same six documents and serve the student far better, yet precision and recall of the whole list are identical for the two orders, 0.5 and 1. A measure that can tell them apart has to look at the list one rank at a time.

A **measure of a ranked result** does that. It takes the top $k$ results as a set, for each cutoff $k$, computes precision and recall of that set, and combines the values in some way that rewards relevant documents for appearing early. The measures differ in which cutoffs they read and how they weigh them, and on this page's reading each choice amounts to an assumption about how far down the list a reader goes. That matters because measures with different readers judge the same rankings differently. In the worked ranking used throughout this page (relevant at ranks 1, 3, 6 and 9 of ten; five relevant in all), moving the relevant document at rank 9 to rank 2 leaves precision at 10 unchanged at 0.4 and raises average precision, the mean of the precision at each relevant document's rank ([[mean-average-precision|Mean Average Precision]]), from 0.522 to 0.733.

This page assumes [[precision-and-recall|Precision, Recall, and the F Measure]], which defines precision and recall for a set. It is the home of the precision-recall curve, interpolated precision and the 11-point average, precision, recall and success at $k$, R-precision and the break-even point, reciprocal rank, and the ROC curve as it applies to retrieval. [[mean-average-precision|Mean Average Precision]] and [[ndcg|Discounted Cumulative Gain and nDCG]] continue the same worked ranking. The page follows Manning, Raghavan and Schütze (2008, §8.4). Its numbers are computed by `tools/experiments/eval_measures/worked_examples.py` and `cranfield_measures.py` in the site's repository and rounded to three decimals; the figures come from `tools/figures/ranked-retrieval-evaluation.py`.

## Precision and recall at every rank of a worked ranking

A ranking is evaluated by computing precision and recall for the top $k$ results at every cutoff $k$. In the worked ranking, a query has 5 relevant documents in the collection, and a system returns 10 documents, of which these ranks are relevant (R) or not (N):

| Rank $k$ | Judgment | Relevant so far | Precision at $k$ | Recall at $k$ |
|---|---|---|---|---|
| 1 | R | 1 | 1.000 | 0.2 |
| 2 | N | 1 | 0.500 | 0.2 |
| 3 | R | 2 | 0.667 | 0.4 |
| 4 | N | 2 | 0.500 | 0.4 |
| 5 | N | 2 | 0.400 | 0.4 |
| 6 | R | 3 | 0.500 | 0.6 |
| 7 | N | 3 | 0.429 | 0.6 |
| 8 | N | 3 | 0.375 | 0.6 |
| 9 | R | 4 | 0.444 | 0.8 |
| 10 | N | 4 | 0.400 | 0.8 |

Precision at $k$ is the number of relevant documents in the top $k$ divided by $k$. Recall at $k$ is the same number divided by 5, the total number of relevant documents. The fifth relevant document is never retrieved, so recall never reaches 1. This ranking is also the running example of [[mean-average-precision|Mean Average Precision]] and [[ndcg|Discounted Cumulative Gain and nDCG]].

The two columns behave differently as $k$ grows, and the difference shapes every measure built from them.

- **Recall is a staircase.** It moves up by $1/5$ at each relevant document and is flat otherwise, so it never falls.
- **Precision moves at every rank.** Write $h$ for the number of relevant documents in the top $k$. At a relevant document precision rises, or stays at 1, because numerator and denominator both grow by one and $(h+1)/(k+1) \ge h/k$ whenever $h \le k$. (Cross-multiplying, the inequality is $k(h + 1) \ge h(k + 1)$, that is, $k \ge h$.) At a nonrelevant document it falls from $h/k$ to $h/(k+1)$, or stays at 0 if $h = 0$.

**Example (where precision equals recall).** In the worked ranking, precision and recall take the same value at rank 5, where both are 0.4, and at no other rank. Rank 5 is also the number of relevant documents, and that is no coincidence: at rank $k$ precision is $h/k$ and recall is $h/5$, and with $h > 0$ the two are equal exactly when $k = 5$. R-precision, the precision at rank $R$, is the general form of this equality.

{{figure: precision-recall-at-k.svg | Precision and recall at each rank of the worked ranking, with relevant ranks shaded. Notice that recall climbs in equal steps at ranks 1, 3, 6 and 9 and never falls, while precision rises at each relevant document and falls at each nonrelevant one. The two curves meet at rank 5, the number of relevant documents, where both equal 0.4.}}

## The precision-recall curve and its sawtooth

A **precision-recall curve** plots precision against recall, one point per cutoff of a ranking. Manning, Raghavan and Schütze (2008, §8.4) note its "distinctive saw-tooth shape", which follows from the two behaviors of the worked ranking's columns.

- Each relevant document raises recall and does not lower precision: a step to the right, and up unless precision is already 1.
- Each nonrelevant document leaves recall unchanged and lowers precision: a drop straight down.

In the worked ranking, precision rises to 0.667 at rank 3, falls to 0.4 by rank 5, rises to 0.5 at rank 6, and so on. Several ranks share a recall value: ranks 3, 4 and 5 all sit at recall 0.4, stacked vertically at precision 0.667, 0.5 and 0.4. A single recall value therefore has several precisions, which makes *the precision at recall 0.4* ambiguous and makes two such curves hard to compare or to average point by point.

### Interpolated precision

**Interpolated precision** removes the sawtooth. The interpolated precision at recall level $r$ is the highest precision at any recall level $r' \ge r$:

$$p_{\text{interp}}(r) = \max_{r' \ge r} p(r'),$$

where $p(r')$ is the precision at a point of the curve with recall $r'$. In words: the best precision a reader can reach by reading on until recall is at least $r$.

The justification Manning, Raghavan and Schütze (2008, §8.4) give is about that reader: "almost anyone would be prepared to look at a few more documents if it would increase the percentage of the viewed set that were relevant." The best precision at or beyond a recall level is then the one a reader aiming for that recall would choose to stop at.

Interpolation turns the sawtooth into a curve that never rises as recall grows, and the reason lies in the definition. If $r_1 \le r_2$, every recall level $r' \ge r_2$ also satisfies $r' \ge r_1$, so the maximum for $r_1$ is taken over a set that contains the set for $r_2$, and a maximum over a larger set cannot be smaller. Hence $p_{\text{interp}}(r_1) \ge p_{\text{interp}}(r_2)$. When no cutoff reaches recall $r$, the set is empty; this page takes the interpolated precision to be 0 there, as the site's `measures.py` and trec_eval both do. [[implementing-evaluation-measures|Implementing Evaluation Measures]] shows where trec_eval's interpolation otherwise departs from the textbook definition.

The computation is a running maximum. Recall only grows with rank, so "recall at least $r$" means "rank at least the first rank where recall reaches $r$", and the interpolated precision at each point is the maximum precision from that rank to the bottom of the ranking. For the worked ranking, from rank 10 back to rank 1:

| Rank $k$ | Precision at $k$ | Recall at $k$ | Max precision at rank $k$ or below |
|---|---|---|---|
| 10 | 0.400 | 0.8 | 0.400 |
| 9 | 0.444 | 0.8 | 0.444 |
| 8 | 0.375 | 0.6 | 0.444 |
| 7 | 0.429 | 0.6 | 0.444 |
| 6 | 0.500 | 0.6 | 0.500 |
| 5 | 0.400 | 0.4 | 0.500 |
| 4 | 0.500 | 0.4 | 0.500 |
| 3 | 0.667 | 0.4 | 0.667 |
| 2 | 0.500 | 0.2 | 0.667 |
| 1 | 1.000 | 0.2 | 1.000 |

Reading the last column at the first rank of each recall value gives the interpolated curve of the worked ranking: 1.000 for recall up to 0.2 (rank 1), 0.667 above 0.2 and up to 0.4 (rank 3), 0.500 above 0.4 and up to 0.6 (rank 6), 0.444 above 0.6 and up to 0.8 (rank 9), and 0 beyond 0.8, which the system never reaches. The tooth at ranks 4 and 5 disappears: a reader who wants recall 0.4 does best to stop at rank 3.

{{figure: pr-curve.svg | The precision-recall curve of the worked ranking. Blue dots are the raw (recall, precision) points, labeled by rank and joined in rank order: the sawtooth. The dashed orange line is interpolated precision, the highest precision at that recall or beyond. Notice how it irons out every tooth, stepping down from 1 to 0.667, 0.5, 0.444 and finally 0 after recall 0.8. Squares mark its values at the eleven standard recall levels.}}

### The 11-point interpolated average

The **11-point interpolated average precision** summarizes a precision-recall curve by its interpolated precision at the eleven recall levels 0.0, 0.1, ..., 1.0. Manning, Raghavan and Schütze (2008, §8.4) call it the traditional way to boil the curve down, "used for instance in the first 8 TREC Ad Hoc evaluations."

**Example (a recall level no rank reaches exactly).** In the worked ranking, the interpolated precision at recall 0.5 is 0.500. No rank has recall exactly 0.5, so we take the best precision at recall 0.5 or more. The first rank past 0.5 is rank 6, at recall 0.6, and the best precision from there down is 0.500. The full row:

| Recall level | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Interpolated precision | 1.000 | 1.000 | 1.000 | 0.667 | 0.667 | 0.500 | 0.500 | 0.444 | 0.444 | 0 | 0 |

At recall 0.3, the best precision at any recall of 0.3 or more is 0.667, reached at rank 3 with recall 0.4. At recall 0.9 and 1.0 the interpolated precision is 0, because the system never reaches those levels. The value at recall 0 comes from rank 1, where the first document is relevant and precision is 1. The 11-point average of the worked ranking is the mean of the row:

$$\frac{3 \times 1 + 2 \times 0.667 + 2 \times 0.5 + 2 \times 0.444 + 0 + 0}{11} = 0.566.$$

Over a set of queries, the interpolated precision at each of the eleven levels is averaged across queries, which gives an averaged precision-recall curve (Manning, Raghavan and Schütze, 2008, §8.4). On the Cranfield collection (1,400 abstracts, 225 queries), with the BM25, TF-IDF and Binary Independence Model (BIM) rankings of [[comparing-ranking-models|Comparing Ranking Models]], the averaged curves are these:

| Recall level | BM25 | TF-IDF | BIM |
|---|---|---|---|
| 0.0 | 0.580 | 0.563 | 0.455 |
| 0.1 | 0.556 | 0.541 | 0.428 |
| 0.2 | 0.503 | 0.487 | 0.379 |
| 0.3 | 0.427 | 0.406 | 0.298 |
| 0.4 | 0.379 | 0.359 | 0.265 |
| 0.5 | 0.342 | 0.326 | 0.238 |
| 0.6 | 0.248 | 0.232 | 0.171 |
| 0.7 | 0.197 | 0.193 | 0.128 |
| 0.8 | 0.159 | 0.157 | 0.105 |
| 0.9 | 0.122 | 0.121 | 0.088 |
| 1.0 | 0.114 | 0.113 | 0.083 |
| 11-point mean | 0.330 | 0.318 | 0.240 |

{{figure: cranfield-11-point.svg | Averaged 11-point interpolated precision-recall curves for BM25, TF-IDF and the Binary Independence Model over Cranfield's 225 queries. Notice that BM25 and TF-IDF are nearly indistinguishable, BM25 slightly ahead up to recall 0.6, while the BIM is lower at every level. All three fall steeply: at recall 0.5 the best system's mean interpolated precision is about a third.}}

The curves show the whole trade-off at once. BM25 leads TF-IDF by between 0.015 and 0.021 at every level from 0 to 0.6, and by 0.004 or less from 0.7 on. The BIM is below both at every level. A curve is still eleven numbers, though, and two curves that cross cannot be ranked without deciding which part of the curve matters more. Manning, Raghavan and Schütze (2008, §8.4) describe "a desire to boil this information down to a few numbers, or perhaps even a single number," and report that by 2008 other measures had become more common, mean average precision the most standard in the TREC community. The single-number measures that follow each pick one place on the curve, or one kind of reader, and the simplest picks a fixed depth.

## Precision at k and its ceiling

**Precision at $k$** (P@$k$) is the fraction of the top $k$ results that are relevant. It models a reader who looks at exactly the first $k$ results, the reader Manning, Raghavan and Schütze (2008, §8.4) have in mind when they write that for web search what matters "is rather how many good results there are on the first page or the first three pages." In the worked ranking (relevant at ranks 1, 3, 6 and 9 of ten; five relevant in all), P@5 = 2/5 = 0.4 and P@10 = 4/10 = 0.4. It needs no estimate of how many relevant documents exist, which they name as its advantage.

Its weaknesses come from the same fixed depth.

- **It ignores the order within the top $k$.** A ranking with relevant documents at positions 1 and 2 has the same P@5 as one with them at 4 and 5.
- **Its best value depends on the number of relevant documents.** A query with only two relevant documents can never exceed P@10 = 0.2, however good the system. Averages of P@$k$ across queries mix those different ceilings. Manning, Raghavan and Schütze (2008, §8.4) say that P@$k$ "does not average well" for this reason, and call it "the least stable of the commonly used evaluation measures."

**Example (a low mean P@10 is not by itself a weak system).** The ceiling is not a corner case on Cranfield. Of its 225 queries, 173 have fewer than 10 relevant documents, and the median query has 6. A perfect system puts $\min(R_q, 10)$ relevant documents in the top ten for a query $q$ with $R_q$ relevant documents, so the best possible mean over the set of queries $Q$ is

$$\frac{1}{\lvert Q \rvert} \sum_{q \in Q} \frac{\min(R_q, 10)}{10}.$$

On Cranfield this is 0.605, not 1. BM25's mean P@10 of 0.234 looks poor in absolute terms; as a fraction of what was achievable it is $0.234/0.605 = 0.387$.

## Recall and success at k, and the ceiling a reranker inherits

**Recall at $k$** (R@$k$) is the fraction of all relevant documents found in the top $k$. In the worked ranking (relevant at ranks 1, 3, 6 and 9 of ten; five relevant in all), R@5 $= 2/5 = 0.4$ and R@10 $= 4/5 = 0.8$. It suits a ranking whose top $k$ is passed to a later stage rather than read by a person, as in the first stage of [[multi-stage-ranking|Multi-Stage Ranking]], which must not lose relevant documents before the reranker sees them.

The reason is a ceiling of a different kind from the one on P@$k$. A later stage that reorders the top $k$ can change where the relevant documents stand, but it cannot add one that the first stage left out. The recall at $k$ of the first stage is therefore an upper bound on the recall of anything computed from its output. [[multi-stage-ranking|Multi-Stage Ranking]] proves this ceiling, and the matching one for nDCG, and measures both on Cranfield at several depths.

**Example (the ceiling a reranker inherits).** A perfect reranker applied to the worked ranking's ten results raises its average precision to 0.8 and no further. Average precision, which [[mean-average-precision|Mean Average Precision]] defines, is the mean over all $R$ relevant documents of the precision at each one's rank, with 0 for a relevant document not retrieved. The best a reranker can do is move the four retrieved relevant documents to ranks 1 to 4, and average precision is then $(1 + 1 + 1 + 1 + 0)/5 = 0.8$: the fifth relevant document is not among the ten, and no reordering recovers it. The value 0.8 is the first stage's recall at 10. The same holds for any perfect reranking: the $h$ retrieved relevant documents each have precision 1 at their new ranks, so the average over all $R$ relevant documents is $h/R$, the recall.

**Success at $k$**, also called the hit rate, asks less: it is 1 if at least one relevant document is in the top $k$ and 0 otherwise, and its mean over queries is the share of queries with something useful in the top $k$. It suits a consumer that needs one good document. The worked ranking has success at 1 equal to 1. A ranking whose first relevant document is at rank 2 has success at 1 equal to 0 and success at 2 equal to 1. Unlike recall, success at $k$ needs no knowledge of how many relevant documents exist.

On Cranfield, BM25's mean recall and success at four depths over the 225 queries, computed by `worked_examples.py`, are these:

| Depth $k$ | Mean recall at $k$ | Success at $k$ |
|---|---|---|
| 1 | | 0.324 |
| 10 | 0.397 | 0.858 |
| 100 | 0.737 | 0.969 |
| 1,000 | 0.952 | 0.982 |

A reranker fed BM25's top 100 on this collection starts with a ceiling of 0.737 on mean recall; [[dense-passage-retrieval|Dense Passage Retrieval]] measures a dense retriever's recall at the same cutoff on the same queries. Success at 1,000 stops at $221/225 = 0.982$. For three of the four remaining queries, no relevant document shares an indexed term with the query, so BM25 never scores one. For the fourth, the single relevant document stands at rank 1,171, beyond the depth of the run.

The same two measures evaluate the retrievers that feed question answering ([[open-domain-question-answering|Open-Domain Question Answering]]) and retrieval-augmented generation, since the reader or generator that follows can use only what the top $k$ contains. Karpukhin et al. (2020) evaluate a passage retriever by "top-k retrieval accuracy", which they define as "the fraction of questions for which" the retrieved set "contains a span that answers the question" (§2), and report it at $k = 20$ and $k = 100$ (Table 2). That is success at $k$, with an answer-bearing passage counting as relevant.

## R-precision and the break-even point

**R-precision** removes the ceiling of P@$k$ by fitting the cutoff to the query. If a query has $R$ relevant documents, R-precision is the precision at rank $R$. In the worked ranking $R = 5$, so R-precision is P@5 = 0.4. A perfect system scores 1 on every query, whatever its number of relevant documents, so averages across queries no longer mix ceilings; Manning, Raghavan and Schütze (2008, §8.4) contrast this with a perfect system's P@20 of 0.4 on a query with 8 relevant documents. R-precision needs $R$, so it needs the same judgment effort as recall, and they note that the known relevant set may be incomplete, as when it is built by judging only the pooled top results of several systems.

At rank $R$, precision and recall are equal, since both are the number of relevant documents in the top $R$ divided by $R$. For that reason R-precision is also the **break-even point**, the point of a ranking where precision equals recall. This is the general form of the example in the worked ranking, where the two curves meet at rank 5 because the query has 5 relevant documents. There, rank 5 is the only rank where they are equal: the table shows precision above recall at every earlier rank and below it at every later one. On a precision-recall plot, the break-even point is where the curve meets the diagonal on which precision equals recall.

R-precision describes one point of the curve, as P@$k$ does. Manning, Raghavan and Schütze (2008, §8.4) find it "somewhat unclear" why the break-even point should interest anyone more than the point of highest F measure or a depth that matters to an application, and add that R-precision "turns out to be highly correlated with MAP empirically." On Cranfield, BM25's mean R-precision is 0.309 and its mean average precision 0.307. Two close means are consistent with that report but do not measure a correlation, which is a statement about queries one by one.

## Reciprocal rank

**Reciprocal rank** models a reader who stops at the first relevant result, as in a known-item search, a navigational query or a question with one answer. It is $1/k$, where $k$ is the rank of the first relevant document, and 0 if none is retrieved. It is also a precision, the precision at the rank of the first relevant document, as [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] shows within Robertson's model of average precision. Averaged over queries it is the **mean reciprocal rank** (MRR).

MRR was the score of the first TREC question answering track, where each system returned five ranked answer strings per question (Voorhees, 1999, §1); [[open-domain-question-answering|Open-Domain Question Answering]] describes that track. Voorhees gives the measure's advantages as being "closely related to the average precision measure", bounded between 0 and 1, averaging well, and penalizing a system that finds no correct answer "but not unduly so"; its drawbacks, with five answers per question, are that a question can score only six values (0, 0.2, 0.25, 0.33, 0.5 and 1) and that a second correct answer earns nothing (§1). The same measure reports link prediction on knowledge graphs, beside Hits@$k$ ([[knowledge-graph-embeddings|Knowledge Graph Embeddings]]).

In the worked ranking the first result is relevant, so the reciprocal rank is 1. If the first relevant result had been at rank 2, it would be 0.5. Over four queries whose first relevant results are at ranks 1, 2 and 5, and never, the reciprocal ranks are 1, 0.5, 0.2 and 0, and

$$\text{MRR} = \frac{1 + 0.5 + 0.2 + 0}{4} = 0.425.$$

Reciprocal rank falls steeply near the top and hardly at all further down. Moving the first relevant result from rank 1 to rank 2 halves the score, while moving it from rank 9 to rank 10 lowers it by $1/9 - 1/10 = 1/90$.

**Example (MRR is not the reciprocal of the mean rank).** For the three of those four queries that found something, the mean rank of the first relevant result is $(1 + 2 + 5)/3 = 2.67$, whose reciprocal is 0.375. Their mean reciprocal rank is $1.7/3 = 0.567$. The reciprocal of 0.567, 1.76, is the *harmonic* mean of the ranks, not the arithmetic mean. A harmonic mean is pulled toward the small values, so the query answered at rank 1 counts for far more than the one answered at rank 5. On Cranfield, BM25 puts a relevant document first for 73 of the 225 queries and has an MRR of 0.534.

## Why ROC curves suit retrieval poorly

The **receiver operating characteristic** (ROC) curve, widely used for classifiers and diagnostic tests ([[binary-classification-metrics|Binary Classification Metrics]], [[roc-curves-for-diagnostic-tests|ROC Curves for Diagnostic Tests]]), plots the true positive rate, which is recall, against the false positive rate, $FP/(FP + TN)$, where $FP$ counts nonrelevant documents retrieved and $TN$ nonrelevant documents not retrieved. Manning, Raghavan and Schütze (2008, §8.4) describe it as "another concept sometimes used in evaluation" and explain the difficulty: the set of true negatives is so large that the false positive rate is almost 0 for any result set a person would read. This is the imbalance that also defeats accuracy as a retrieval measure ([[precision-and-recall|Precision, Recall, and the F Measure]]). In their example the interesting part of a precision-recall curve, recall below 0.4, is compressed into a small corner of the ROC curve. Precision-recall curves, which ignore true negatives, keep that region visible. They allow that an ROC curve "could make sense when looking over the full retrieval spectrum."

A real query shows how extreme the compression is. For BM25 on Cranfield query 2, which has 24 relevant documents among 1,400, the first 100 results contain 8 relevant and 92 nonrelevant documents. Their false positive rate is $92/1{,}376 = 0.067$. So a hundred results, far more than a reader would look at, occupy the leftmost 7 percent of the ROC plot. On the precision-recall plot the same hundred results span precision from 1, at rank 1, down to 0.08.

{{figure: roc-vs-pr.svg | The same BM25 ranking for Cranfield query 2 drawn as an ROC curve (left) and a precision-recall curve (right). Notice that the first 100 results, highlighted, are squeezed into a narrow strip at the left edge of the ROC plot, where the curve looks like a near-vertical line. On the precision-recall plot the same results occupy the whole upper part of the curve, where the differences between systems are visible.}}

The usual one-number summary of an ROC curve is the **area under the curve** (AUC), which Manning, Raghavan and Schütze (2008, §8.4) call the ROC analog of mean average precision. It equals the probability that a randomly chosen relevant document is ranked above a randomly chosen nonrelevant one, counting ties as half; [[roc-curves-for-diagnostic-tests|ROC Curves for Diagnostic Tests]] proves this, and [[binary-classification-metrics|Binary Classification Metrics]] works one by hand. A ranking in random order scores 0.5 and a perfect one 1.

The area under the ROC curve for Cranfield query 2 is 0.748, which sounds respectable. It is dominated by how the ranking orders hundreds of documents nobody reads, including the 617 that share no indexed term with the query and that BM25 therefore never scores (the script appends them in document-number order). Each of the 24 relevant documents is compared with all 1,376 nonrelevant ones, and nearly all of those comparisons involve a nonrelevant document far below any rank a reader would reach. The AUC models no reader who stops.

## Trying the measures in the demo

The demo holds a ranking of 10 or 20 results. Clicking a result cycles its grade from 0 (not relevant) through 3 (highly relevant); any grade above 0 counts as relevant for the binary measures. The sliders set the cutoff $k$ and the number of relevant documents the system did not retrieve, which changes recall, average precision, R-precision and the ideal ranking of nDCG. The presets load the worked ranking of this page, the second query of [[mean-average-precision|Mean Average Precision]], and the graded example of [[ndcg|Discounted Cumulative Gain and nDCG]].

{{demo: ranking-measures | Mark each result's relevance grade and watch precision and recall at k, average precision, R-precision, reciprocal rank and nDCG update, together with the precision-recall curve and its interpolation. Notice that moving a relevant result up changes AP more near the top than near the bottom, and that adding unretrieved relevant documents lowers recall, AP and nDCG but not P@k.}}

Three settings of the demo, starting from the worked ranking, show what separates the measures.

- **Moving a relevant document up.** Mark rank 9 as not relevant and rank 2 as relevant, so the relevant ranks are 1, 2, 3 and 6. P@10 stays at 0.4, since the top ten still hold four relevant documents. Average precision rises from 0.522 to $(1 + 1 + 1 + 4/6 + 0)/5 = 0.733$, a gain of 0.211, because it rewards the earlier position and P@10 cannot see it.
- **No unretrieved relevant documents.** Set the unretrieved count to 0, so that $R = 4$. The recall steps become 0.25, 0.5, 0.75 and 1, and the interpolated curve now reaches recall 1, at precision 0.444. The eleven interpolated values are 1 (three levels), 0.667 (three), 0.5 (two) and 0.444 (three), with mean 0.667, and average precision becomes $2.611/4 = 0.653$. The ranking did not change; only the number of relevant documents it is measured against did.
- **Nothing relevant at all.** Load the all-nonrelevant preset and set the unretrieved count to 0. With no relevant documents, recall and nDCG are undefined, and the demo, like most tools, reports 0 ([[implementing-evaluation-measures|Implementing Evaluation Measures]] compares the conventions).

## Choosing a measure by the reader it models

The measures in the table, all but nDCG, are read from the same sequence of precision and recall values; nDCG adds graded gains. Read as this page reads them, they part in where they assume the reader stops and what that reader needs.

| Measure | Models a reader who |
|---|---|
| P@$k$ | reads exactly the first $k$ results |
| Recall at $k$ | passes the top $k$ to a later stage, or must find everything within $k$ |
| Success at $k$ | needs one relevant document somewhere in the top $k$ |
| R-precision | reads as many results as there are relevant documents |
| Reciprocal rank | stops at the first relevant result |
| Interpolated precision at $r$ | reads on until recall reaches $r$, and stops where precision is best |
| [[mean-average-precision|Average precision]] | wants every relevant document, and values finding each one early |
| [[ndcg|nDCG]] | reads with declining attention, and values some documents more than others |

This reading of each measure as a reader is the site's, and the table is informal; [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] makes it exact, deriving measures such as rank-biased precision and expected reciprocal rank from stated models of the reader. Two measures with different readers can judge the same pair of rankings differently, as the first demo setting shows for P@10 and average precision, so a measure is chosen for the task, and reporting several shows whether a conclusion depends on the choice. [[evaluating-embedding-models|Evaluating Embedding Models]] makes this choice for a first-stage retriever, pairing recall at a cutoff with nDCG@10.

## Terms used on this page

- **Cutoff** $k$: the number of top results taken as a set.
- **Precision at $k$, recall at $k$**: precision and recall of the top $k$ results.
- **Precision-recall curve**: precision plotted against recall, one point per cutoff.
- **Interpolated precision** $p_{\text{interp}}(r)$: the highest precision at any recall of $r$ or more.
- **11-point interpolated average precision**: the mean of interpolated precision at recall 0.0, 0.1, ..., 1.0.
- **Success at $k$** (hit rate): 1 if the top $k$ hold a relevant document, else 0.
- **R-precision**: precision at rank $R$, the number of relevant documents.
- **Break-even point**: the point where precision equals recall; at a nonzero value, rank $R$.
- **Reciprocal rank, MRR**: $1/k$ for the first relevant document at rank $k$ (0 if none), and its mean over queries.
- **ROC curve, AUC**: recall plotted against the false positive rate, and the area under that curve.

## Worked problems

Problems 1 to 3 are adapted from Manning, Raghavan and Schütze (2008), Exercises 8.4, 8.5 and 8.6, and Problem 4 from parts a to d of their Exercise 8.9, with a new ranking and new numbers. The solutions are the site's own, and `tools/experiments/eval_measures/worked_examples.py` checks the general claims on small cases and recomputes the numbers of Problem 4.

**Problem 1 (interpolated precision at recall 0; adapted from Exercise 8.4).** Find the possible values of interpolated precision at a recall level of 0.

*Solution.* It is 0 if the ranking contains no relevant document. Otherwise it is the largest precision at any rank, which can be any rational number in $(0, 1]$ and equals 1 exactly when the first document is relevant.

Every rank has recall at least 0, so $p_{\text{interp}}(0) = \max_k P@k$, the maximum over all ranks of the ranking. If no relevant document is retrieved, every $P@k$ is 0 and so is the maximum. Otherwise the maximum is positive, and it is reached at the rank of a relevant document: at a nonrelevant rank $k$ with $h > 0$ relevant documents above it, $P@k = h/k$ is smaller than $P@(k-1) = h/(k-1)$, so a nonrelevant rank never holds the maximum. It equals 1 exactly when some top $k$ consists only of relevant documents, which happens exactly when the document at rank 1 is relevant. Every rational value $h/k$ with $1 \le h \le k$ occurs: rank $k - h$ nonrelevant documents first and then $h$ relevant ones. Precision is 0 through rank $k - h$, and then $j/(k - h + j)$ after the $j$-th relevant document, which increases with $j$ to $h/k$ at rank $k$. In the worked ranking the value is 1, from rank 1.

**Problem 2 (must a break-even point exist?; adapted from Exercise 8.5).** Must there always be a break-even point between precision and recall? Show that there must be, or give a counterexample.

*Solution.* In a ranking of at least $R$ documents there always is one, at rank $R$; a ranking shorter than $R$ can have none at a nonzero value.

At rank $k$, with $h$ relevant documents in the top $k$, precision is $h/k$ and recall is $h/R$. These are equal exactly when $h = 0$, where both are zero, or $k = R$. So:

- if the system ranks at least $R$ documents (in particular, if it ranks the whole collection), precision equals recall at rank $R$, whatever the ranking. This is R-precision, and the common value may be 0;
- at every rank before the first relevant document, both are 0, a trivial break-even;
- no other rank is a break-even point.

A counterexample for short result lists: a query has $R = 5$ relevant documents and the system returns three documents, of which only the first is relevant. Precision at the three ranks is 1, 1/2 and 1/3, and recall is 1/5 at each, so they are never equal. No three-document list with a relevant first document does better, since equality with $h \ge 1$ needs $k = 5$ and the list ends at rank 3. In the worked ranking, with ten results and $R = 5$, the break-even point is rank 5, at the value 0.4.

**Problem 3 ($F_1$ at the break-even point; adapted from Exercise 8.6).** State the relationship between the value of $F_1$ and the break-even point.

*Solution.* At the break-even point, $F_1$ equals the common value of precision and recall. If $P = R = b > 0$, then $F_1 = 2PR/(P + R) = 2b^2/(2b) = b$. The same holds for every mean of the two, since any mean of two equal numbers is that number. In the worked ranking, $F_1$ of the top 5 is $2(0.4)(0.4)/0.8 = 0.4$. The break-even value is not in general the largest $F_1$ along the ranking: at rank 3 of the worked ranking, $P = 0.667$ and $R = 0.4$ give $F_1 = 0.5$.

**Problem 4 (one ranking, five measures; adapted from Exercise 8.9, parts a to d).** A query has 10 relevant documents in the collection. A system returns 20 documents, judged relevant (R) or not (N) in this order, the top of the ranking on the left:

```text
N R R N N  N N N R N  N R N R N  N R N N R
```

Seven of the 20 are relevant, at ranks 2, 3, 9, 12, 14, 17 and 20. Find (a) the precision of the top 20, (b) $F_1$ of the top 20, (c) the uninterpolated precision at 20 percent recall, (d) the interpolated precision at 25 percent recall, and (e) the R-precision.

*Solution.* (a) $7/20 = 0.350$.

(b) Recall of the top 20 is $7/10 = 0.7$, so $F_1 = 2(0.35)(0.7)/(0.35 + 0.7) = 0.49/1.05 = 0.467$. In counts, $TP = 7$, $FP = 13$ and $FN = 3$, and $F_1 = 2TP/(2TP + FP + FN) = 14/30$.

(c) Recall is 20 percent when 2 of the 10 relevant documents have been retrieved. That is first true at rank 3, where precision is $2/3 = 0.667$. It stays true through rank 8, because ranks 4 to 8 are nonrelevant, and precision at those ranks is $2/k$: 0.5, 0.4, 0.333, 0.286 and 0.25. So the uninterpolated precision at 20 percent recall is not one number. It is 0.667 at the rank where that recall is reached and falls to 0.25 before recall next rises, the ambiguity that interpolation removes.

(d) Interpolated precision at recall 0.25 is the largest precision at any rank with recall at least 0.25. No rank has recall between 0.2 and 0.3, so the qualifying ranks are those from rank 9 on, where the third relevant document arrives. Precision falls at nonrelevant ranks, so only the relevant ranks need checking: $3/9 = 0.333$ at rank 9, $4/12 = 0.333$ at rank 12, $5/14 = 0.357$ at rank 14, $6/17 = 0.353$ at rank 17 and $7/20 = 0.350$ at rank 20. The largest is $5/14 = 0.357$, at a rank two relevant documents beyond the first that reaches the recall level: interpolation looks ahead past the first qualifying point.

(e) $R = 10$, and the top 10 hold the relevant documents at ranks 2, 3 and 9, so R-precision is $3/10 = 0.3$. Recall at rank 10 is also $3/10$, the break-even point of Problem 2.

## Where each measure assumes its reader stops

Every measure on this page but the ROC curve is read from precision and recall at each cutoff; what separates them is the cutoffs each one reads, and so, on this page's reading, the reader it assumes. P@10 assumes a reader of ten results and inherits that reader's ceiling: on Cranfield a perfect system's mean is 0.605. R-precision moves the stopping point to rank $R$ and removes the ceiling. Recall at $k$ assumes the next stage reads $k$ results, and bounds what any reranking of them can reach, 0.8 in average precision for the worked ranking's top ten. Interpolated precision assumes a reader who will read on if precision improves, and reciprocal rank a reader who stops at the first relevant result. The ROC curve is the exception: it measures its width in the nonrelevant documents of the whole collection, so the first 100 results of Cranfield query 2 fill 7 percent of it, and its area weighs all 1,376 nonrelevant documents alike, assuming no stopping point at all. A number from one of these measures is therefore read together with the reader it models and the best value that reader allows.

[[mean-average-precision|Mean Average Precision]] defines a single number that uses every relevant document at once, rewarding a system for finding all of them and for finding each one early, and continues the worked ranking. [[ndcg|Discounted Cumulative Gain and nDCG]] lets relevance be graded and attention decline with rank. [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] derives measures from explicit models of when the reader stops. [[implementing-evaluation-measures|Implementing Evaluation Measures]] computes them all in code and shows where trec_eval's conventions change the numbers, and [[significance-testing|Comparing Systems with Significance Tests]] asks when a difference in any of them across queries is more than chance.

## References

- Karpukhin, V., Oğuz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., and Yih, W. (2020). Dense passage retrieval for open-domain question answering. In *Proceedings of EMNLP 2020*, 6769–6781. Authors' preprint (arXiv:2004.04906); section and table numbers follow it.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §8.4 and Exercises 8.4 to 8.6 and 8.9. Cambridge University Press. Online edition (2009); quotations and exercise numbers follow it.
- Voorhees, E. M. (1999). The TREC-8 question answering track report. In *Proceedings of the Eighth Text REtrieval Conference (TREC-8)*, 77–82.
