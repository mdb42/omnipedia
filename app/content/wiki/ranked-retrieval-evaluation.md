---
title: Evaluating Ranked Results
summary: Measures for rankings rather than sets. Precision and recall at each rank, the sawtooth precision-recall curve, interpolated precision and the 11-point average, precision at k, R-precision, reciprocal rank, and why ROC curves are rarely used in retrieval, all on one worked ranking.
tags: information retrieval, evaluation, precision, recall, ranking
topic: retrieval-evaluation
---

A ranked system does not return a set. It returns an ordered list, and a user reads it from the top until satisfied or discouraged. Two rankings can contain the same documents and be very different in quality: one puts the relevant documents first, the other buries them at the bottom. Measures for rankings must therefore reward relevant documents for appearing early. All of them start from the same computation: [[precision-and-recall|precision and recall]] for the top $k$ results, for each $k$.

This article works through one ranking and computes the standard measures for it, following Manning, Raghavan, and Schütze (2008, §8.4). [[mean-average-precision|Mean average precision]] and [[ndcg|nDCG]], the two most widely reported measures, have their own articles.

## A worked ranking

A query has 5 relevant documents in the collection. A system returns 10 documents, of which these ranks are relevant (R) or not (N):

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

Precision at $k$ is the number of relevant documents in the top $k$ divided by $k$. Recall at $k$ is that number divided by 5, the total number of relevant documents. The fifth relevant document is never retrieved, so recall never reaches 1.

## The precision-recall curve

Plotting precision against recall, one point per rank, gives a **precision-recall curve**. Its characteristic shape is a sawtooth. Each relevant document raises recall and does not lower precision, a step to the right and usually up. Each nonrelevant document leaves recall unchanged and lowers precision, a drop straight down. In the table, precision rises to 0.667 at rank 3, falls to 0.4 by rank 5, rises to 0.5 at rank 6, and so on.

### Interpolation

The sawtooth makes curves hard to compare and average. The standard fix is **interpolated precision**: the interpolated precision at recall level $r$ is the highest precision at any recall level $r' \ge r$,

$$p_{\text{interp}}(r) = \max_{r' \ge r} p(r').$$

The justification is that a user willing to read further to reach a higher recall would accept that extra effort if precision were at least as good, so the best precision achievable at or beyond a recall level is the meaningful one. Interpolation turns the sawtooth into a curve that never increases as recall grows.

### The 11-point average

A traditional summary measures interpolated precision at the eleven recall levels 0.0, 0.1, ..., 1.0. For the example:

| Recall level | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Interpolated precision | 1.000 | 1.000 | 1.000 | 0.667 | 0.667 | 0.500 | 0.500 | 0.444 | 0.444 | 0 | 0 |

At recall 0.3, the best precision at any recall of 0.3 or more is 0.667, reached at rank 3 with recall 0.4. At recall 0.9 and 1.0 the interpolated precision is 0, because the system never reaches those recall levels. The **11-point interpolated average precision** is the mean of these values, here 0.566. For a set of queries, the interpolated precision at each level is averaged across queries, giving an averaged precision-recall curve. Such curves were standard in early TREC reports. They show the whole trade-off at once but are hard to reduce to a single number, which is why single-figure measures replaced them.

## Precision at k

Most users look only at the first page of results. **Precision at $k$** (P@$k$) measures exactly that page: the fraction of the top $k$ results that are relevant. In the example, P@5 = 2/5 = 0.4 and P@10 = 4/10 = 0.4. It needs no knowledge of how many relevant documents exist, which makes it suitable for very large collections such as the web, where total recall is unknowable.

Its weaknesses are the other side of the same property. It ignores the order within the top $k$: a ranking with relevant documents at positions 1 and 2 has the same P@5 as one with them at 4 and 5. And it varies with the number of relevant documents. A query with only two relevant documents can never exceed P@10 = 0.2, however good the system. Averages of P@$k$ across queries mix those different ceilings.

**Recall at $k$**, the fraction of all relevant documents found in the top $k$, is the matching measure for systems whose top $k$ results feed a later stage, such as a reranker in a [[search-at-scale|multi-stage ranking]]. Such a system must not lose relevant documents before the reranker sees them.

## R-precision

**R-precision** adapts the cutoff to the query. If a query has $R$ relevant documents, R-precision is the precision at rank $R$. In the example $R = 5$, so R-precision is P@5 = 0.4. A perfect system scores 1 on every query regardless of how many relevant documents it has, which removes the ceiling problem of P@$k$. At rank $R$, precision and recall are equal, since both are the number of relevant documents retrieved divided by $R$. For that reason R-precision is also called the **break-even point**. It requires knowing $R$, so it needs the same judgment effort as recall.

## Reciprocal rank

Some needs are satisfied by a single document, as for a known-item search, a navigational query, or a question with one answer. For these, what matters is how far down the first relevant result appears. The **reciprocal rank** is $1/k$, where $k$ is the rank of the first relevant document, and 0 if none is retrieved. Averaged over queries it is the **mean reciprocal rank** (MRR), the measure used to evaluate question answering at TREC (Voorhees, 1999). In the example the first result is relevant, so the reciprocal rank is 1. If the first relevant result had been at rank 2, it would be 0.5.

MRR drops steeply with rank. Moving the first relevant result from rank 1 to rank 2 halves the score, while moving it from 9 to 10 barely changes it. That matches user behavior for single-answer needs, since few users read far down a list.

## ROC curves

Classification research often uses the **receiver operating characteristic** (ROC) curve, which plots the true positive rate (recall) against the false positive rate, $FP/(FP + TN)$. ROC curves are rarely used in retrieval. Because nearly every document is nonrelevant, the true negatives are enormous and the false positive rate stays close to zero across the part of the ranking any user would read. The curve compresses the region that matters into a sliver near its left edge (Manning, Raghavan, and Schütze, 2008, §8.4). Precision-recall curves, which ignore true negatives, show that region clearly.

## Choosing a measure

Each measure models a different user:

| Measure | Models a user who |
|---|---|
| P@$k$ | reads exactly the first $k$ results |
| Recall at $k$ | passes the top $k$ to a later stage, or must find everything within $k$ |
| R-precision | reads as many results as there are relevant documents |
| Reciprocal rank | stops at the first relevant result |
| [[mean-average-precision|Average precision]] | wants every relevant document, and values finding each one early |
| [[ndcg|nDCG]] | reads with declining attention, and values some documents more than others |

No measure is correct in general. A measure should be chosen to match the task, and reporting several, as TREC does, shows whether a conclusion depends on the choice.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 8.4. Cambridge University Press.
- Voorhees, E. M. (1999). The TREC-8 question answering track report. In *Proceedings of the Eighth Text REtrieval Conference (TREC-8)*, 77–82.
