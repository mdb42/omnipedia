---
title: Probability Ranking Principle
summary: Why a search engine should sort documents by their probability of relevance, when that ordering is provably optimal, and where the assumptions behind it break down.
tags: information retrieval, probabilistic models, ranking
topic: probabilistic-retrieval
---

The **Probability Ranking Principle** (PRP) is the theoretical justification for ranked retrieval. It says that a system answering a query should order documents by decreasing probability of relevance to the user's information need, and that under certain conditions no other ordering can do better. Stephen Robertson gave it its standard formulation in 1977, crediting the idea to William Cooper. Every probabilistic retrieval model, from the [[binary-independence-model|Binary Independence Model]] to [[okapi-bm25|BM25]], is an attempt to estimate the quantity the PRP says to sort by.

## From matching to ranking

A [[boolean-retrieval|Boolean]] system partitions the collection into documents that satisfy the query and documents that do not. It has no principled way to order the first set, and on large collections that set is usually far too big to read. Ranked retrieval replaces the partition with an ordered list that the user reads from the top down, stopping whenever they choose.

The PRP formalizes what that list should optimize. Treat the relevance of document $d$ to query $q$ as a binary random variable:

$$R_{d,q} = \begin{cases} 1 & \text{if } d \text{ is relevant to } q \\ 0 & \text{otherwise} \end{cases}$$

The system cannot observe $R$. It observes only a representation of the document and of the query, and from these it can at best estimate $P(R = 1 \mid d, q)$. The PRP states that the best ranking is the one that sorts documents by this probability, highest first.

## Why the ordering is optimal

Suppose the user reads the top $k$ documents for some $k$ the system does not know in advance. Under **1/0 loss**, every non-relevant document retrieved costs one unit, every relevant document missed costs one unit, and everything else costs nothing. For any fixed $k$, the expected number of relevant documents among the top $k$ is the sum of their individual relevance probabilities. That sum is maximized by putting the $k$ highest probabilities first, and since sorting by probability does this for every $k$ at once, the sorted list is optimal no matter where the user stops: expected precision is maximized at every cutoff simultaneously.

The same reasoning gives the **Bayes optimal decision rule** for the unranked case: retrieve $d$ if and only if

$$P(R = 1 \mid d, q) > P(R = 0 \mid d, q).$$

This is the decision a classifier makes. The PRP is the stronger, ranking version of the same idea.

## The PRP with retrieval costs

Not all errors are equally expensive. In legal discovery or a systematic medical review, missing a relevant document is far worse than reading an extra irrelevant one. In a casual web search the opposite is closer to true. Let $C_1$ be the cost of failing to retrieve a relevant document and $C_0$ the cost of retrieving a non-relevant one. The generalized PRP says that document $d$ should be retrieved next if, for every document $d'$ not yet retrieved,

$$C_0 \cdot P(R = 0 \mid d) - C_1 \cdot P(R = 1 \mid d) \;\le\; C_0 \cdot P(R = 0 \mid d') - C_1 \cdot P(R = 1 \mid d').$$

The left side is the expected cost of choosing $d$, net of the cost it saves by not being missed. Because $P(R = 0 \mid d) = 1 - P(R = 1 \mid d)$, this expression decreases monotonically in $P(R = 1 \mid d)$ whenever the costs are positive, so for a single query the generalized rule produces the same ordering as the basic one. What the costs change is the *stopping point*: how far down the list it is worth going before the expected cost of the next document exceeds its expected benefit. That is the threshold a filtering system or an e-discovery review has to choose.

## Assumptions the proof depends on

The optimality result holds only under assumptions that real search rarely satisfies. Knowing which ones fail explains a large part of the later history of the field.

1. **The probabilities are known.** The proof assumes the system has $P(R = 1 \mid d, q)$, not an estimate of it. In practice the probabilities come from a model, and a ranking is only as good as its estimates. Robertson's original statement already hedges on this point, promising only the best effectiveness obtainable from the data the system actually has.
2. **Relevance is independent across documents.** The PRP scores each document in isolation. If the top three results are near-duplicates, the second and third add almost nothing for the user, but the PRP ranks them highly anyway. This is the motivation for diversity-aware ranking such as **Maximal Marginal Relevance** (Carbonell and Goldstein, 1998), which penalizes a candidate for similarity to documents already ranked above it.
3. **Relevance is binary.** Users experience degrees of usefulness. Evaluation measures such as [[ndcg|nDCG]] were designed for graded relevance, and modern [[learning-to-rank|learning-to-rank]] methods optimize them directly rather than a binary probability.
4. **The user reads top-down and the costs are uniform.** Interfaces with snippets, images, and answer boxes break the linear reading model the proof relies on.

None of this makes the PRP wrong. It makes it a statement about an idealized setting, and the useful question for any ranking model becomes how closely its scores track the true probability of relevance.

## Estimating the probability

The PRP gives no recipe for computing $P(R = 1 \mid d, q)$. With unlimited relevance judgments one could estimate it directly for each query-document pair, but judgments are expensive and queries are effectively unbounded. Models therefore estimate it from *features* of the document and query, most simply from which query terms the document contains.

- The [[binary-independence-model|Binary Independence Model]] represents each document by the presence or absence of terms, assumes the terms are conditionally independent, and derives a ranking that is monotonic in the probability of relevance.
- [[okapi-bm25|Okapi BM25]] keeps the same probabilistic framing while adding term frequency and document length, and became the strongest practical result of this line of work.
- [[language-models-for-retrieval|Query-likelihood language models]] rank by a different quantity, $P(q \mid d)$, which can be connected back to the PRP under further assumptions.
- [[naive-bayes|Naive Bayes]] classification uses the same independence assumption to estimate class probabilities rather than relevance.

A convenient consequence of the principle is that a model never needs calibrated probabilities to rank correctly. Any score that is a monotonic function of $P(R = 1 \mid d, q)$ produces the same ordering. The derivation of the BIM uses this freedom at every step, replacing probabilities with odds, dropping factors that are constant for a query, and taking logarithms.

## References

- Robertson, S. E. (1977). The probability ranking principle in IR. *Journal of Documentation*, 33(4), 294–304.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 11. Cambridge University Press.
- Carbonell, J., and Goldstein, J. (1998). The use of MMR, diversity-based reranking for reordering documents and producing summaries. *Proceedings of SIGIR 1998*, 335–336.
