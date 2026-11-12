---
title: Precision, Recall, and the F Measure
summary: The basic measures for a retrieved set. The contingency table, precision and recall as conditional probabilities, why accuracy fails for retrieval, the trade-off between the two traced on a real Cranfield query, the F measure as a weighted harmonic mean and the meaning of its weight, its geometry over the precision-recall square, and averaging over queries.
tags: information retrieval, evaluation, precision, recall
topic: retrieval-evaluation
---

The thesis student's Boolean AND query returned two of the six Arctic documents, and only one of them served the need. Of the three documents the student needed, it found one. The OR query found two of the three, but brought three useless documents along. Both results are disappointing, in different ways. How do we put a number on each kind of disappointment, and then decide which result is better?

Two numbers do the first job. **Precision** is the fraction of retrieved documents that are relevant; **recall** is the fraction of relevant documents that are retrieved. [[what-is-information-retrieval|What information retrieval is]] introduced them on the Arctic documents: the AND query has precision 0.50 and recall 0.33, and the OR query has precision 0.40 and recall 0.67. This article is their full treatment, and the ranked measures of the following articles all build on it.

Here is the route. First we read precision and recall off a four-cell table. Then we see why accuracy fails for retrieval, and trace the trade-off down a Cranfield ranking. Finally we combine the two into the F measure and average it over queries.

Precision and recall are defined for an unordered set of retrieved documents: the output of a [[boolean-model|Boolean]] system, or the top portion of a ranking. This article follows Manning, Raghavan, and Schütze (2008, §8.3). The numbers in it are computed by `tools/experiments/eval_measures/worked_examples.py` and `cranfield_measures.py` in the site's repository and rounded to three decimals.

## The contingency table

For a larger example, suppose a collection holds 10,000 documents, of which 20 are relevant to a query. A system retrieves 40 documents, and 16 of them are relevant. How good is that?

Every document in the collection falls into one of four cells, according to whether it was retrieved and whether it is relevant:

| | Relevant | Nonrelevant |
|---|---|---|
| **Retrieved** | true positives (TP) | false positives (FP) |
| **Not retrieved** | false negatives (FN) | true negatives (TN) |

For the example: TP = 16, FP = 24, FN = 4, and TN = 10,000 − 16 − 24 − 4 = 9,956. Filled in, the table reads:

| | Relevant | Nonrelevant | Total |
|---|---|---|---|
| **Retrieved** | 16 | 24 | 40 |
| **Not retrieved** | 4 | 9,956 | 9,960 |
| **Total** | 20 | 9,980 | 10,000 |

**Precision** is the fraction of retrieved documents that are relevant, computed along the top row:

$$P = \frac{TP}{TP + FP} = \frac{16}{40} = 0.4.$$

**Recall** is the fraction of relevant documents that are retrieved, computed down the left column:

$$R = \frac{TP}{TP + FN} = \frac{16}{20} = 0.8.$$

The system found most of what mattered, but filled more than half its output with documents that do not. Whether that is good depends on the task, and that dependence is the main lesson of this article.

The two measures share a numerator and differ in the denominator. Precision divides by what the system chose to show; recall divides by what the collection contains. A system controls the first directly, by deciding how much to retrieve. It has no control over the second.

Each can be read as a conditional probability:

- precision is $P(\text{relevant} \mid \text{retrieved})$, the chance that a retrieved document is relevant;
- recall is $P(\text{retrieved} \mid \text{relevant})$, the chance that a relevant document is retrieved.

Precision matters to a user scanning results, who pays for every nonrelevant document read. Recall matters to a user who must find everything, such as a lawyer, a patent examiner, or a systematic reviewer (see [[search-in-professional-domains|search in professional domains]]).

Recall has a practical difficulty that precision does not. It requires knowing every relevant document in the collection, including the ones the system missed. For a large collection that is rarely known exactly, which is why test collections estimate it from judged pools (see [[relevance-judgments|relevance judgments, pooling, and agreement]]).

Four cells, but precision and recall use only three of them. Why leave out the fourth?

## Why not accuracy?

In classification, the usual measure is **accuracy**, the fraction of all decisions that are correct:

$$\text{accuracy} = \frac{TP + TN}{TP + FP + FN + TN}.$$

For the example system, accuracy is $(16 + 9{,}956)/10{,}000 = 0.9972$. That sounds excellent.

**Check your understanding.** A second system retrieves nothing at all. Is its accuracy higher or lower than 0.9972?

Higher. Retrieving nothing produces 20 false negatives and 9,980 true negatives, for an accuracy of 0.998. The useless system beats the useful one.

The problem is the skew of the collection. Nearly every document is nonrelevant to any given query, so the true negatives dominate the accuracy, and almost any behavior scores near 1. Users never see the true negatives and do not care about them. Precision and recall ignore the TN cell entirely. They focus on the retrieved documents and the relevant ones, which is where retrieval quality lies (Manning, Raghavan, and Schütze, 2008, §8.3).

## The trade-off

Precision and recall pull against each other.

- **Recall never decreases** as more documents are retrieved. Retrieving the entire collection gives recall 1.
- **Precision usually decreases**, since each additional document is more likely to be nonrelevant once the best ones have been taken. Retrieving everything gives precision equal to the fraction of the collection that is relevant, here $20/10{,}000 = 0.002$.

A system can raise either measure at the expense of the other, so neither one alone can say whether a system is better. The Arctic queries showed the same thing on a small scale: loosening AND to OR raised recall from 0.33 to 0.67 and lowered precision from 0.50 to 0.40.

The trade-off is easiest to see by taking a ranking and cutting it at every possible depth. Query 2 of the Cranfield collection asks *what are the structural and aeroelastic problems associated with flight of high speed aircraft*, and 24 of the collection's 1,400 documents are judged relevant to it. [[okapi-bm25|BM25]] ranks the documents, and each cutoff $k$ defines a retrieved set of the top $k$:

| Documents retrieved $k$ | Relevant among them | Precision | Recall | $F_1$ |
|---|---|---|---|---|
| 9 | 5 | 0.556 | 0.208 | 0.303 |
| 10 | 5 | 0.500 | 0.208 | 0.294 |
| 50 | 8 | 0.160 | 0.333 | 0.216 |
| 200 | 12 | 0.060 | 0.500 | 0.107 |
| 1,400 | 24 | 0.017 | 1.000 | 0.034 |

(The $F_1$ column is defined in the next section.)

{{figure: cranfield-sweep.svg | Precision, recall and F1 for BM25 on Cranfield query 2 as the number of documents retrieved grows from 1 to all 1,400, on a log scale. Notice that precision starts at 1 and falls, while recall climbs in steps, one step per relevant document. F1 peaks at 0.303 with 9 documents retrieved and then declines, because precision falls faster than recall rises. Recall reaches 1 only near the end of the ranking, since three relevant documents share no term with the query.}}

The first three results are relevant, so precision starts at 1. Then nonrelevant documents arrive faster than relevant ones and precision falls, with small upticks wherever a relevant document appears. Recall moves only when a relevant document is retrieved, so it is a staircase. Recall reaches 0.5 only when the twelfth relevant document arrives, at rank 173, by which point precision has fallen to 0.069.

The last three relevant documents contain none of the query's terms after stemming. BM25 gives them no score at all, so they are reached only after every scored document (783 of them) has been retrieved. They are the Cranfield counterparts of the Arctic document D, which shares no word with the student's query. No cutoff gives both high precision and high recall for this query. Choosing a cutoff is choosing a point on the trade-off, and comparing two points needs a single number that combines them.

## The F measure

The **F measure** combines precision and recall as a weighted harmonic mean. Here is the idea in one sentence: average not precision and recall themselves but their reciprocals, so that whichever of the two is small dominates the result.

### Definition

The harmonic mean of two numbers is the reciprocal of the mean of their reciprocals. A weighted version gives precision weight $\alpha$ and recall weight $1 - \alpha$, with $0 \le \alpha \le 1$:

$$F = \frac{1}{\alpha \dfrac{1}{P} + (1 - \alpha) \dfrac{1}{R}}.$$

Why average reciprocals? Because $1/P$ and $1/R$ are effort ratios.

- $1/P = (TP + FP)/TP$ is the number of documents retrieved per relevant document retrieved.
- $1/R = (TP + FN)/TP$ is the number of relevant documents in the collection per relevant document found.

Averaging these and inverting gives a measure that falls quickly when either ratio is large.

It is conventional to express the weighting by a single parameter $\beta$, which says how much more recall counts than precision. It is defined by $\beta^2 = (1 - \alpha)/\alpha$, so that $\alpha = 1/(\beta^2 + 1)$. In terms of $\beta$ the same measure takes the form

$$F_\beta = \frac{(\beta^2 + 1)\, P R}{\beta^2 P + R}, \qquad \beta^2 = \frac{1 - \alpha}{\alpha}.$$

The two forms are equal for every $P$ and $R$; showing it takes a few lines of algebra, which Manning, Raghavan, and Schütze leave to the reader. We check it on numbers instead. For the example system, $\alpha = 0.2$ gives $\beta = 2$, and the $\alpha$ form is $1/(0.2/0.4 + 0.8/0.8) = 1/1.5 = 0.667$. The $\beta$ form with $\beta = 2$ is $5(0.4)(0.8)/(4(0.4) + 0.8) = 1.6/2.4 = 0.667$. The script confirms the agreement at $\alpha = 0.2$, $0.5$ and $0.8$.

With $\beta = 1$, equivalently $\alpha = 1/2$, the two count equally, giving the **balanced F measure**

$$F_1 = \frac{2 P R}{P + R}.$$

Values of $\beta < 1$ emphasize precision, and $\beta > 1$ emphasize recall. For the example system:

| Measure | Value |
|---|---|
| $F_1$ | $2(0.4)(0.8)/(0.4 + 0.8) = 0.533$ |
| $F_{0.5}$ (precision emphasized) | 0.444 |
| $F_2$ (recall emphasized) | 0.667 |

The system's strength is recall, so it scores higher when recall is emphasized.

**Check your understanding.** Back to the thesis student. The AND query has $P = 0.50$, $R = 0.33$; the OR query has $P = 0.40$, $R = 0.67$. Which does $F_1$ prefer?

The OR query. Its $F_1$ is $2(0.4)(0.667)/(0.4 + 0.667) = 0.500$, against $2(0.5)(0.333)/(0.5 + 0.333) = 0.400$ for AND. OR gave up a little precision for a large gain in recall. A reader who weights precision more heavily reaches the opposite verdict: under $F_{0.5}$, AND scores 0.455 and OR 0.435. That is what the weight is for.

### F in terms of counts

Substituting $P = TP/(TP + FP)$ and $R = TP/(TP + FN)$ into $F_1$ and canceling $TP$ gives a form that uses the contingency table directly:

$$F_1 = \frac{2\,TP}{2\,TP + FP + FN}, \qquad F_\beta = \frac{(1 + \beta^2)\, TP}{(1 + \beta^2)\, TP + \beta^2 FN + FP}.$$

For the example, $F_1 = 32/(32 + 24 + 4) = 32/60 = 0.533$, and $F_2 = 80/(80 + 16 + 24) = 0.667$. This form makes two things plain.

- **The true negatives do not appear.** F inherits the indifference to TN that makes precision and recall suitable for retrieval.
- **$\beta^2$ is the price of a missed relevant document** relative to a retrieved nonrelevant one. $F_2$ counts each false negative four times as heavily as a false positive; $F_{0.5}$ counts it a quarter as much.

### What β means

Van Rijsbergen (1979, ch. 7) introduced the measure as an effectiveness $E = 1 - F$, and chose $\beta$ to express how many times as much the user values recall as precision. Here is the plan of the argument. We ask where a small gain in precision is worth exactly as much to $F_\beta$ as an equal gain in recall, and find that it happens where recall is $\beta$ times precision.

**The formal version.** Differentiating $F_\beta$ with respect to each argument,

$$\frac{\partial F_\beta}{\partial P} = \frac{(1 + \beta^2) R^2}{(\beta^2 P + R)^2}, \qquad \frac{\partial F_\beta}{\partial R} = \frac{(1 + \beta^2) \beta^2 P^2}{(\beta^2 P + R)^2}.$$

The two are equal exactly when $R^2 = \beta^2 P^2$, that is, when $R/P = \beta$. On that line, a small gain in precision is worth the same as an equal gain in recall. Below it, where recall is less than $\beta$ times precision, improving recall raises $F_\beta$ more. Above it, improving precision does. So $\beta$ is the ratio of recall to precision at which the user is indifferent between improving one or the other.

This is our derivation, checked numerically: at $P = 0.3$ the two derivatives agree at $R = 0.15$, $0.3$, and $0.6$ for $\beta = 0.5$, $1$, and $2$. Van Rijsbergen defines the user's relative importance as the ratio at which the two partial derivatives are equal. The online text of his chapter, however, writes that ratio as $P/R = \beta$. With $\alpha = 1/(\beta^2 + 1)$ the derivatives above are equal at $R/P = \beta$ instead.

### Why a harmonic mean

A common first reaction is that a plain average of precision and recall would do. It would be easy to game. Retrieving every document gives $P = 0.002$ and $R = 1$, whose arithmetic mean is 0.501. That is almost as good as a system with precision and recall both at 0.5, while being useless.

The harmonic mean is dominated by the smaller of the two values: for the retrieve-everything system, $F_1 = 0.004$. A high harmonic mean requires both precision and recall to be reasonably high, which matches what makes a retrieved set useful. More generally, the harmonic mean is always at most the geometric mean, which is at most the arithmetic mean, with equality only when $P = R$. The harmonic mean penalizes imbalance most severely of the three (Manning, Raghavan, and Schütze, 2008, §8.3).

The three means for a few systems show the pattern:

| System | $P$ | $R$ | Arithmetic | Geometric | Harmonic ($F_1$) |
|---|---|---|---|---|---|
| The example | 0.400 | 0.800 | 0.600 | 0.566 | 0.533 |
| Balanced | 0.500 | 0.500 | 0.500 | 0.500 | 0.500 |
| Retrieve everything | 0.002 | 1.000 | 0.501 | 0.045 | 0.004 |
| One result, relevant, of 20 | 1.000 | 0.050 | 0.525 | 0.224 | 0.095 |
| Lopsided | 0.900 | 0.100 | 0.500 | 0.300 | 0.180 |

When $P$ and $R$ are close, the three means barely differ. When they are far apart, the arithmetic mean stays near the average of the two, while the harmonic mean stays near the smaller. The fourth row is the precision-side counterpart of retrieving everything. A system that returns a single relevant document has perfect precision, and it scores better than the balanced system on the arithmetic mean.

### The geometry of the means

The difference is clearest as geometry. Every system is a point in the square of possible precision and recall values, and a measure assigns a value to each point. Its **contours**, the curves along which the measure is constant, show which systems it treats as equivalent.

{{figure: mean-contours.svg | Contours of the arithmetic mean (left) and of F1 (right) over the square of precision and recall. Notice that the arithmetic mean's contours are straight diagonal lines, so retrieving everything (top left corner) sits on the 0.5 contour alongside balanced systems. F1's contours are hyperbolas that hug the axes: near either edge F1 is close to zero whatever the other value, and the retrieve-everything system scores 0.004.}}

The arithmetic mean's contours are straight lines of slope −1: a unit of precision can always be traded for a unit of recall, wherever the system is. The $F_1$ contours bend. Solving $F_1 = c$ for recall gives $R = cP/(2P - c)$, a hyperbola with asymptotes $P = c/2$ and $R = c/2$. To reach $F_1 = 0.5$, a system needs recall of at least 1/3 even with perfect precision, and precision of at least 1/3 even with perfect recall. No amount of one compensates for too little of the other. Along the diagonal $P = R$, every mean equals the common value, which is why the contours of all three cross the diagonal at the same places.

Weighting moves the asymptotes. Solving $F_\beta = c$ gives $R = c\beta^2 P / ((1 + \beta^2) P - c)$, a hyperbola with asymptotes $P = c/(1 + \beta^2)$ and $R = c\beta^2/(1 + \beta^2)$. For $F_2 = 0.5$ these are $P = 0.1$ and $R = 0.4$. Inside the square, the contour runs from $P = 1/6$ at perfect recall to $R = 4/9 \approx 0.444$ at perfect precision. So a system can reach $F_2 = 0.5$ with poor precision, but not with poor recall. For $F_{0.5} = 0.5$ the roles swap.

Each contour bends most sharply at its vertex, which lies exactly on the line $R = \beta P$ where the two derivatives are equal. To see it, write the contour as $(P - a)(R - b) = ab$ with $a = c/(1 + \beta^2)$ and $b = c\beta^2/(1 + \beta^2)$. The vertex is at $P = a + \sqrt{ab}$, $R = b + \sqrt{ab}$, whose ratio is $\sqrt{b/a} = \beta$.

{{figure: f-beta-contours.svg | Contours of F0.5 (left) and F2 (right). The dashed line R = βP marks where gains in precision and recall are worth the same. Notice that with β = 0.5 the contours are nearly vertical over most of the square, so precision decides the score, and with β = 2 they are nearly horizontal, so recall decides. The example system at precision 0.4 and recall 0.8 scores 0.444 and 0.667.}}

## Averaging over queries

Precision, recall, and F are computed for one query, and there are two ways to combine them across a test collection.

- A **macro-average** computes the measure for each query and takes the mean, so every query counts equally.
- A **micro-average** pools the contingency tables of all queries into one and computes the measure from the totals. Every document decision counts equally, and queries with many relevant documents dominate.

Manning, Raghavan, and Schütze (2008, §13.6) describe the same distinction for text classification.

Suppose a second query retrieves 10 documents, 1 of them relevant, out of 2 relevant documents in the collection. Before looking at the table, predict which query the micro-average will resemble.

| | TP | FP | FN | $P$ | $R$ | $F_1$ |
|---|---|---|---|---|---|---|
| Query A (the example) | 16 | 24 | 4 | 0.400 | 0.800 | 0.533 |
| Query B | 1 | 9 | 1 | 0.100 | 0.500 | 0.167 |
| Macro-average (mean of rows) | | | | 0.250 | 0.650 | 0.350 |
| Micro-average (pooled counts) | 17 | 33 | 5 | 0.340 | 0.773 | 0.472 |

The micro-average is close to query A's values, because A contributes 16 of the 17 true positives. There is also a third number that is sometimes reported: $F_1$ computed from the macro-averaged precision and recall. It is $2(0.25)(0.65)/(0.25 + 0.65) = 0.361$, which is neither the mean $F_1$ (0.350) nor the micro $F_1$.

Retrieval evaluation macro-averages by convention, because each information need is taken to matter equally, and [[mean-average-precision|mean average precision]] is a macro-average. A reported F should state which of these it is.

## Common mistakes

- **Treating precision and recall as symmetric.** They are not interchangeable. Precision is under the system's control and can be measured from the retrieved documents alone. Recall depends on documents nobody has looked at, and is only an estimate when judgments are incomplete.
- **Reporting the F of averages as the average of Fs.** As the table above shows, $F_1$ of the mean precision and mean recall differs from the mean $F_1$.
- **Comparing F values with different β.** $F_1 = 0.533$ and $F_2 = 0.667$ describe the same system. A higher number under a different weighting is not an improvement.
- **Using F for a ranking.** F needs a set, so applying it to a ranking needs a cutoff, and the choice of cutoff can matter more than the system. The measures in [[ranked-retrieval-evaluation|evaluating ranked results]] avoid the choice by looking at every cutoff at once.

## What we have learned

Precision and recall read a retrieved set from two sides: how much of what was shown is relevant, and how much of what is relevant was shown. Both ignore the true negatives, which is why they suit retrieval where accuracy fails. They trade against each other. The F measure combines them as a harmonic mean, so neither can be neglected, and its $\beta$ is the recall-to-precision ratio at which a user is indifferent between gains in either.

All of this evaluates a set. Most systems return a ranking, whose quality depends on where the relevant documents appear. Computing precision and recall at every cutoff, and summarizing the result, is the subject of the next article, [[ranked-retrieval-evaluation|Evaluating Ranked Results]].

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 8.3 and 13.6. Cambridge University Press.
- van Rijsbergen, C. J. (1979). *Information Retrieval*, 2nd edition, chapter 7. Butterworths.
