---
title: Mean Average Precision
summary: The most widely reported single-number measure for ranked retrieval. Average precision for one query, worked step by step, its mean across queries, what it rewards and why it is top-heavy, the geometric mean variant for hard queries, and its interpretation as a user model.
tags: information retrieval, evaluation, MAP, average precision
topic: retrieval-evaluation
---

[[ranked-retrieval-evaluation|Precision at a fixed cutoff]] answers a narrow question, and a precision-recall curve answers a broad one in too many numbers. **Mean average precision** (MAP) sits between them. For each query it summarizes the whole ranking in one number that rewards finding every relevant document and finding them early, and it averages that number across queries. MAP was the principal measure in TREC's ad hoc evaluations for many years, and it remains one of the most widely reported measures in the literature (Manning, Raghavan, and Schütze, 2008, §8.4).

## Average precision for one query

For a single query with $R$ relevant documents, **average precision** (AP) is the average, over the relevant documents, of the precision at the rank where each one is retrieved. A relevant document that is never retrieved contributes a precision of zero. Writing $k_j$ for the rank of the $j$-th relevant document retrieved,

$$\text{AP} = \frac{1}{R} \sum_{j=1}^{R} P@k_j, \qquad \text{with } P@k_j = 0 \text{ if the } j\text{-th relevant document is not retrieved.}$$

Take the ranking from [[ranked-retrieval-evaluation|evaluating ranked results]]: 5 relevant documents, retrieved at ranks 1, 3, 6, and 9, with the fifth never retrieved.

| Relevant document | Rank | Precision at that rank |
|---|---|---|
| 1st | 1 | 1/1 = 1.000 |
| 2nd | 3 | 2/3 = 0.667 |
| 3rd | 6 | 3/6 = 0.500 |
| 4th | 9 | 4/9 = 0.444 |
| 5th | not retrieved | 0 |

$$\text{AP} = \frac{1.000 + 0.667 + 0.500 + 0.444 + 0}{5} = 0.522.$$

The division is by $R = 5$, the number of relevant documents, not by the 4 that were retrieved. Dividing by 4 would give 0.653 and would reward the system for having missed a relevant document. This is a common mistake in hand-written implementations, and it makes AP depend on how deep the ranking was cut.

## Averaging over queries

MAP is the mean of AP over a set of queries $Q$:

$$\text{MAP} = \frac{1}{\lvert Q \rvert} \sum_{q \in Q} \text{AP}(q).$$

A second query has 3 relevant documents, retrieved at ranks 2, 5, and 8. Its AP is $(1/2 + 2/5 + 3/8)/3 = (0.500 + 0.400 + 0.375)/3 = 0.425$. The MAP over the two queries is $(0.522 + 0.425)/2 = 0.474$.

Each query counts equally, however many relevant documents it has. This is a **macro-average**, and it reflects the view that each information need matters as much as any other. A query with 200 relevant documents does not dominate one with 2.

## What AP rewards

AP is **top-heavy**: a relevant document contributes more when it is ranked earlier, and moving a relevant document up affects the score more near the top of the ranking than near the bottom. In the example:

| Change to the ranking | AP |
|---|---|
| Original | 0.522 |
| Swap ranks 2 and 3, moving the 2nd relevant document from 3 to 2 | 0.589 |
| Swap ranks 9 and 10, moving the 4th relevant document from 9 to 10 | 0.513 |

A one-position move changes AP by 0.067 near the top of this ranking and by only 0.009 near the bottom.

AP also approximates the **area under the uninterpolated precision-recall curve**, since each relevant document advances recall by $1/R$ and contributes the precision at that point. A single number thus summarizes the entire curve. Buckley and Voorhees (2000) found MAP to be among the most stable measures for comparing systems: it ranks systems consistently across different topic sets, with about half the error rate of precision at 30 documents. That combination is why it became standard.

## Weaknesses

- **It needs complete judgments.** AP depends on $R$, the number of relevant documents, and on knowing which retrieved documents are relevant. With incomplete judgments, unjudged relevant documents are counted as nonrelevant and lower the score. Measures designed for incomplete judgments are discussed in [[relevance-judgments|relevance judgments, pooling, and agreement]].
- **It is hard to explain to users.** P@10 has an obvious meaning, while AP does not correspond to any simple thing a person experiences. Robertson (2008) gave it one: AP is the expected precision at the rank of a relevant document chosen at random, for a user who stops reading at that document. That is a coherent model of a user who wants every relevant document, but not of a user who wants one good answer.
- **It treats relevance as binary.** A highly relevant document and a marginally relevant one count the same. [[ndcg|nDCG]] uses graded relevance.

## The geometric mean

The arithmetic mean lets large gains on easy queries hide failures on hard ones. Consider two systems on four queries:

| | Query 1 | Query 2 | Query 3 | Query 4 | MAP | GMAP |
|---|---|---|---|---|---|---|
| System A | 0.40 | 0.40 | 0.40 | 0.02 | 0.305 | 0.189 |
| System B | 0.38 | 0.38 | 0.38 | 0.20 | 0.335 | 0.324 |

System B is slightly worse on three queries and much better on the fourth, where System A nearly fails. MAP prefers B by a little. The **geometric mean average precision** (GMAP), the geometric mean of the per-query AP values, prefers B by a lot, because a geometric mean is dominated by its smallest values. GMAP was introduced in TREC's Robust track, whose aim was to improve the worst-performing queries rather than the average (Voorhees, 2005), and Robertson (2006) later analyzed its properties. An AP of zero makes the geometric mean zero, so in practice a small constant is added to each AP before taking the logarithm.

## Other user models

Moffat and Zobel (2008) argued that a measure should be based on an explicit model of how users read. Their **rank-biased precision** assumes that after each result a user continues to the next with a fixed probability $p$, and scores a ranking by the expected rate at which the user encounters relevant documents. Unlike AP, it does not need to know the total number of relevant documents, and the parameter $p$ states directly how patient the user is assumed to be. [[ndcg|nDCG]], described next, is another measure built on a model of declining attention.

## References

- Buckley, C., and Voorhees, E. M. (2000). Evaluating evaluation measure stability. In *Proceedings of SIGIR 2000*, 33–40.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 8.4. Cambridge University Press.
- Moffat, A., and Zobel, J. (2008). Rank-biased precision for measurement of retrieval effectiveness. *ACM Transactions on Information Systems*, 27(1), article 2.
- Robertson, S. (2006). On GMAP: And other transformations. In *Proceedings of CIKM 2006*, 78–83.
- Robertson, S. (2008). A new interpretation of average precision. In *Proceedings of SIGIR 2008*, 689–690.
- Voorhees, E. M. (2005). The TREC robust retrieval track. *SIGIR Forum*, 39(1), 11–20.
