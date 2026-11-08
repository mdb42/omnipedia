---
title: Discounted Cumulative Gain and nDCG
summary: A ranked measure for graded relevance. Gains for each relevance grade, logarithmic discounts by rank, normalization by the ideal ranking, the linear and exponential gain formulas computed on a worked example, and the measure's properties and pitfalls.
tags: information retrieval, evaluation, nDCG, graded relevance
topic: retrieval-evaluation
---

For the query `jaguar habitat`, a recent survey of jaguar populations by range country is more useful than a general article about big cats that mentions jaguars, and both are more useful than a page about the car. Binary judgments flatten all of this to relevant or not. Precision, recall, and [[mean-average-precision|average precision]] then reward a system equally for ranking the survey or the general article first. Most real search tasks have degrees of relevance, and a measure should reward placing the most relevant documents at the top.

**Discounted cumulative gain** (DCG), introduced by Järvelin and Kekäläinen (2000), does this. Its normalized form, **nDCG** (Järvelin and Kekäläinen, 2002), is the standard measure for web search evaluation and for most learning-to-rank research. It rests on two ideas. Documents contribute **gain** in proportion to how relevant they are, and the gain is **discounted** by how far down the ranking a document appears, because users are less likely to reach it.

## Graded judgments

Graded collections judge documents on a small ordinal scale, for example:

| Grade | Meaning |
|---|---|
| 3 | Highly relevant: directly and fully addresses the need |
| 2 | Relevant: substantially useful |
| 1 | Marginally relevant: touches on the need |
| 0 | Not relevant |

Web search evaluations have used five-point scales, from *perfect* to *bad*. The measure works with any numeric scale.

## Cumulative gain and the discount

Let $\mathit{rel}_i$ be the grade of the document at rank $i$. The **DCG** of the top $k$ results is

$$\mathrm{DCG}@k = \sum_{i=1}^{k} \frac{\mathit{gain}(\mathit{rel}_i)}{\log_2(i + 1)}.$$

The discount $1/\log_2(i + 1)$ is 1 at rank 1, 0.631 at rank 2, 0.5 at rank 3, and keeps shrinking, but slowly. A highly relevant document at rank 10 still counts for about 29 percent of what it would at rank 1. The logarithm models a user whose attention fades gradually down the page rather than stopping abruptly.

Two forms of the gain are common:

- **Linear gain**, $\mathit{gain}(\mathit{rel}) = \mathit{rel}$, the form closest to Järvelin and Kekäläinen's original.
- **Exponential gain**, $\mathit{gain}(\mathit{rel}) = 2^{\mathit{rel}} - 1$, popularized in web search and learning-to-rank research (Burges et al., 2005). It gives grades 0, 1, 2, and 3 gains of 0, 1, 3, and 7, strongly emphasizing the most relevant documents.

## Normalizing by the ideal ranking

DCG values cannot be compared across queries. A query with many highly relevant documents can reach a much larger DCG than one with few. **Normalized DCG** divides by the DCG of the best possible ranking, the **ideal DCG** (IDCG), obtained by sorting all the judged documents for the query by grade:

$$\mathrm{nDCG}@k = \frac{\mathrm{DCG}@k}{\mathrm{IDCG}@k}.$$

nDCG lies between 0 and 1, and equals 1 exactly when the grades of the top $k$ results match those of the ideal ranking.

## A worked example

A system returns six documents with grades 3, 2, 3, 0, 1, 2. Suppose these are all the judged documents for the query, so the ideal ranking is 3, 3, 2, 2, 1, 0.

| Rank $i$ | Discount $1/\log_2(i+1)$ | System grade | Linear gain, discounted | Exponential gain, discounted |
|---|---|---|---|---|
| 1 | 1.000 | 3 | 3.000 | 7.000 |
| 2 | 0.631 | 2 | 1.262 | 1.893 |
| 3 | 0.500 | 3 | 1.500 | 3.500 |
| 4 | 0.431 | 0 | 0 | 0 |
| 5 | 0.387 | 1 | 0.387 | 0.387 |
| 6 | 0.356 | 2 | 0.712 | 1.069 |
| | | **DCG@6** | **6.861** | **13.848** |

The ideal ranking gives IDCG@6 = 7.141 with linear gain and 14.595 with exponential gain, so

| Gain | nDCG@6 |
|---|---|
| Linear | 6.861 / 7.141 = 0.961 |
| Exponential | 13.848 / 14.595 = 0.949 |

The ranking is nearly ideal. Its main fault is placing a grade-2 document above a grade-3 one at ranks 2 and 3. The exponential form penalizes that more, because it values the grade-3 document much more highly than the grade-2 one.

## Properties

- **Graded and top-weighted.** nDCG uses the degree of relevance and the position, unlike precision at $k$, which uses neither, and AP, which uses only position.
- **Focused on the top.** DCG@10 needs grades only for the ten results shown. The ideal ranking still depends on knowing the best-graded documents for the topic, so incomplete judgments can distort nDCG through its denominator, as the pitfalls below explain.
- **Comparable across queries,** because each query is normalized to its own ideal.

## Pitfalls

- **Which formula?** The two gain functions give different values, and implementations also differ in their discounts. Järvelin and Kekäläinen's original applied no discount to ranks up to the logarithm's base. Published nDCG values are comparable only when the formula is stated, and evaluation tools should be checked for which form they compute.
- **What counts as ideal?** The ideal ranking should be built from all the judged documents for the query, not only from those the system retrieved. Building it from the retrieved documents alone makes a system that retrieves few relevant documents look perfect.
- **Queries with nothing relevant.** If no judged document has a positive grade, IDCG is zero and nDCG is undefined. Tools handle this differently, by skipping such queries or by scoring them 0 or 1, which can shift averages.

## Related measures

**Expected reciprocal rank** (Chapelle, Metzler, Zhang, and Grinspan, 2009) assumes a **cascade** model of users, who read down the ranking and stop as soon as they are satisfied, with highly relevant documents more likely to satisfy them. A highly relevant document near the top then reduces the value of everything below it, since the user has probably stopped. It generalizes [[ranked-retrieval-evaluation|reciprocal rank]] to graded relevance. [[mean-average-precision|Rank-biased precision]] uses a different model, in which the user stops after each result with a fixed probability, whatever the result contained. These measures, nDCG, and average precision differ mainly in their assumptions about how people read results, which is why choosing among them means choosing a model of the user.

## References

- Burges, C., Shaked, T., Renshaw, E., Lazier, A., Deeds, M., Hamilton, N., and Hullender, G. (2005). Learning to rank using gradient descent. In *Proceedings of ICML 2005*, 89–96.
- Chapelle, O., Metzler, D., Zhang, Y., and Grinspan, P. (2009). Expected reciprocal rank for graded relevance. In *Proceedings of CIKM 2009*, 621–630.
- Järvelin, K., and Kekäläinen, J. (2000). IR evaluation methods for retrieving highly relevant documents. In *Proceedings of SIGIR 2000*, 41–48.
- Järvelin, K., and Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM Transactions on Information Systems*, 20(4), 422–446.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 8.4. Cambridge University Press.
