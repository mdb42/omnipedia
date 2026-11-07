---
title: Probabilistic Retrieval
summary: Ranking documents by an estimate of how likely they are to be relevant, from the Probability Ranking Principle to BM25.
tags: information retrieval, probabilistic models
type: topic
course: csc-790
---

Every retrieval system works with uncertainty. A query is a few words standing in for an information need the system cannot observe, and a document's index entry is a lossy summary of what it is about. Whether a given document will satisfy a given user is never known in advance. Probabilistic retrieval makes that uncertainty the starting point: instead of asking whether a document *matches* a query, as [[boolean-retrieval|Boolean retrieval]] does, or how *similar* it is, as the [[vector-space-model|vector space model]] does, it asks how *likely* the document is to be relevant, and ranks by the answer.

The theoretical anchor is the [[probability-ranking-principle|Probability Ranking Principle]], which shows that ranking by probability of relevance is optimal under stated conditions. The rest of the topic is the problem the principle leaves open: estimating that probability from evidence a system actually has. The [[binary-independence-model|Binary Independence Model]] estimates it from which query terms a document contains and turns the estimate into a sum of term weights. Along the way it explains inverse document frequency as the weight a term deserves when nothing is known about relevance. [[okapi-bm25|Okapi BM25]] adds term frequency and document length to the same framework and became the most durable ranking function in the field. More expressive models, such as Bayesian inference networks, represent the dependencies among documents, concepts, and queries that the simpler models assume away.

A thread runs through all of these models. Each one introduces an assumption it knows to be false, such as the independence of terms or the irrelevance of term counts, because the assumption makes the probabilities estimable. Each then succeeds or fails according to whether the assumption distorts the *ordering* of documents, which is all a ranking needs to get right.

## Articles

### Foundations

- [[probability-for-information-retrieval|Probability for information retrieval]]: conditional probability, Bayes' rule, odds, and log odds, with the identities the derivations depend on.
- [[probability-ranking-principle|Probability Ranking Principle]]: why sorting by probability of relevance is optimal, the version with retrieval costs, and the assumptions that fail in practice.

### Models

- [[binary-independence-model|Binary Independence Model]]: documents as sets of terms, the derivation of the retrieval status value, and how IDF emerges.
- [[robertson-sparck-jones-weight|Robertson–Spärck Jones weight]]: the term weight at the center of the BIM, its smoothing, and how it behaves with and without relevance data.
- [[two-poisson-model|The 2-Poisson model and eliteness]]: the model of term frequency that motivated BM25's saturation curve.
- [[okapi-bm25|Okapi BM25]]: term frequency saturation, document length normalization, the IDF component, and tuning.
- [[bm25f|BM25F]]: extending BM25 to documents with fields such as title, body, and anchor text.
- [[inference-network-model|Bayesian inference networks]]: retrieval as inference over a network of documents, concepts, and queries, as in the INQUERY system.

### Using relevance information

- [[relevance-feedback|Relevance feedback]]: re-estimating term weights from documents a user has judged.
- [[pseudo-relevance-feedback|Pseudo-relevance feedback]]: assuming the top results are relevant, and when that assumption backfires.

### In practice

- [[implementing-bm25|Implementing BM25 over an inverted index]]: score accumulation, term-at-a-time and document-at-a-time evaluation, and precomputing what can be precomputed.
- [[comparing-ranking-models|Comparing ranking models]]: Boolean, vector space, BIM, and BM25 on the same collection, and how to evaluate the comparison.

## Related topics

- [[vector-space-model|The vector space model]], whose TF-IDF weighting the BIM explains in probabilistic terms.
- [[language-models-for-retrieval|Language models for retrieval]], which rank by the probability of generating the query rather than the probability of relevance.
- [[naive-bayes|Naive Bayes classification]], which relies on the same conditional independence assumption as the BIM.
- [[retrieval-evaluation|Retrieval evaluation]], where measures such as MAP and nDCG decide whether one ranking is actually better than another.

## Course materials

My implementation of the Binary Independence Model for the course is [HW04 on GitHub](https://github.com/mdb42/information-retrieval/tree/main/HW04), and it later became the search engine for the [Goodreads project](https://github.com/mdb42/goodreads).

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 11. Cambridge University Press.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Turtle, H., and Croft, W. B. (1991). Evaluation of an inference network-based retrieval model. *ACM Transactions on Information Systems*, 9(3), 187–222.
