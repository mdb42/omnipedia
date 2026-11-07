---
title: Precision, Recall, and the F Measure
summary: The basic measures for a retrieved set. The contingency table, precision and recall as conditional probabilities, why accuracy fails for retrieval, the trade-off between the two, and the F measure as a weighted harmonic mean, with worked examples.
tags: information retrieval, evaluation, precision, recall
topic: retrieval-evaluation
---

A collection holds 10,000 documents, of which 20 are relevant to a query. A system retrieves 40 documents, and 16 of them are relevant. How good is that? Two numbers describe it. Of the 40 documents retrieved, 16 are relevant, so **precision** is 0.4. Of the 20 relevant documents, 16 were found, so **recall** is 0.8. The system found most of what mattered but filled more than half its output with documents that do not. Whether that is good depends on the task, and that dependence is the main lesson of this article.

Precision and recall are defined for an unordered set of retrieved documents, the output of a [[boolean-model|Boolean]] system or the top portion of a ranking. They are the basis of every ranked measure in the following articles. This article follows Manning, Raghavan, and Schütze (2008, §8.3).

## The contingency table

Every document in the collection falls into one of four cells, according to whether it was retrieved and whether it is relevant:

| | Relevant | Nonrelevant |
|---|---|---|
| **Retrieved** | true positives (TP) | false positives (FP) |
| **Not retrieved** | false negatives (FN) | true negatives (TN) |

For the example: TP = 16, FP = 24, FN = 4, and TN = 10,000 − 16 − 24 − 4 = 9,956.

**Precision** is the fraction of retrieved documents that are relevant:

$$P = \frac{TP}{TP + FP} = \frac{16}{40} = 0.4.$$

**Recall** is the fraction of relevant documents that are retrieved:

$$R = \frac{TP}{TP + FN} = \frac{16}{20} = 0.8.$$

Each can be read as a conditional probability. Precision is $P(\text{relevant} \mid \text{retrieved})$, the chance that a retrieved document is relevant. Recall is $P(\text{retrieved} \mid \text{relevant})$, the chance that a relevant document is retrieved. Precision matters to a user scanning results, who pays for every nonrelevant document read. Recall matters to a user who must find everything, such as a lawyer, a patent examiner, or a systematic reviewer (see [[search-in-professional-domains|search in professional domains]]).

Recall has a practical difficulty that precision does not: it requires knowing every relevant document in the collection, including the ones the system missed. For a large collection that is rarely known exactly, which is why test collections estimate it from judged pools (see [[relevance-judgments|relevance judgments, pooling, and agreement]]).

## Why not accuracy?

In classification, the usual measure is **accuracy**, the fraction of all decisions that are correct:

$$\text{accuracy} = \frac{TP + TN}{TP + FP + FN + TN}.$$

For the example system, accuracy is $(16 + 9{,}956)/10{,}000 = 0.9972$. That sounds excellent, until it is compared with a system that retrieves nothing at all. Retrieving nothing produces 20 false negatives and 9,980 true negatives, for an accuracy of 0.998, *higher* than the useful system's.

The problem is the skew of the collection. Nearly every document is nonrelevant to any given query, so the true negatives dominate the accuracy and almost any behavior scores near 1. Users never see the true negatives and do not care about them. Precision and recall ignore the TN cell entirely, focusing on the retrieved documents and the relevant ones, which is where retrieval quality lies (Manning, Raghavan, and Schütze, 2008, §8.3).

## The trade-off

Precision and recall pull against each other. Recall never decreases as more documents are retrieved: retrieving the entire collection gives recall 1. Precision usually decreases, since each additional document is more likely to be nonrelevant once the best ones have been taken. Retrieving everything gives precision equal to the fraction of the collection that is relevant, here $20/10{,}000 = 0.002$. A system can raise either measure at the expense of the other, so neither one alone can say whether a system is better. A single number that combines them is needed.

## The F measure

The **F measure** combines precision and recall as a weighted harmonic mean:

$$F = \frac{1}{\alpha \dfrac{1}{P} + (1 - \alpha) \dfrac{1}{R}} = \frac{(\beta^2 + 1)\, P R}{\beta^2 P + R}, \qquad \beta^2 = \frac{1 - \alpha}{\alpha},$$

where $\alpha \in [0, 1]$, or equivalently $\beta \ge 0$, sets the relative importance of the two. With $\beta = 1$ they count equally, giving the **balanced F measure**

$$F_1 = \frac{2 P R}{P + R}.$$

Values of $\beta < 1$ emphasize precision, and $\beta > 1$ emphasize recall. For the example system:

| Measure | Value |
|---|---|
| $F_1$ | $2(0.4)(0.8)/(0.4 + 0.8) = 0.533$ |
| $F_{0.5}$ (precision emphasized) | 0.444 |
| $F_2$ (recall emphasized) | 0.667 |

The system's strength is recall, so it scores higher when recall is emphasized.

### Why a harmonic mean

The arithmetic mean would be easy to game. Retrieving every document gives $P = 0.002$ and $R = 1$, whose arithmetic mean is 0.501. That is almost as good as a system with precision and recall both at 0.5, while being useless. The harmonic mean is dominated by the smaller of the two values: for the retrieve-everything system, $F_1 = 0.004$. A high harmonic mean requires both precision and recall to be reasonably high, which matches what makes a retrieved set useful. More generally, the harmonic mean is always at most the geometric mean, which is at most the arithmetic mean, with equality only when $P = R$. The harmonic mean penalizes imbalance most severely of the three (Manning, Raghavan, and Schütze, 2008, §8.3).

The F measure originates in van Rijsbergen's effectiveness measure $E = 1 - F$ (van Rijsbergen, 1979). Its weighting parameter has a precise interpretation there: it expresses how many times as much the user values recall as precision.

## From sets to rankings

Precision, recall, and F evaluate a set. Most systems return a ranking, and its quality depends on where the relevant documents appear, not only on whether they appear. The same quantities can be computed for the top $k$ results of a ranking, for each $k$, which traces how precision and recall change as a user reads further down the list. That is the starting point of [[ranked-retrieval-evaluation|evaluating ranked results]].

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 8.3. Cambridge University Press.
- van Rijsbergen, C. J. (1979). *Information Retrieval*, 2nd edition, chapter 7. Butterworths.
