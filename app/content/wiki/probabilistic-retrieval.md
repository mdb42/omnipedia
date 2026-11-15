---
title: Probabilistic Retrieval
summary: Ranking documents by an estimate of how likely they are to be relevant, from the Probability Ranking Principle through the Binary Independence Model and BM25 to inference networks and relevance feedback, with an experiment comparing the models on the Cranfield collection.
tags: information retrieval, probabilistic models
type: topic
course: csc-790
---

Cranfield query 185 asks for *experimental studies on panel flutter*. Of the collection's 1,400 aerodynamics abstracts, 542 contain at least one of its content words, and 9 are relevant. A search engine cannot know which 9 those are. It sees only words, which are imperfect evidence of what a document is about and what the user wants. What should a system do with that uncertainty?

Probabilistic retrieval makes the uncertainty the starting point. [[boolean-retrieval|Boolean retrieval]] asks whether a document *matches* a query. The [[vector-space-model|vector space model]] asks how *similar* the two are. Probabilistic retrieval asks how *likely* the document is to be [[relevance|relevant]], and ranks by the answer.

Here is the route. First comes the probability the derivations need, and the [[probability-ranking-principle|Probability Ranking Principle]], which shows that ranking by probability of relevance is optimal under stated conditions. The rest of the topic is the problem the principle leaves open: estimating that probability from evidence a system actually has.

- The [[binary-independence-model|Binary Independence Model]] estimates it from which query terms a document contains. The estimate becomes a sum of term weights. Along the way, inverse document frequency appears as the weight a term deserves when nothing is known about relevance.
- The [[two-poisson-model|2-Poisson model]] explains why the effect of term frequency should level off.
- [[okapi-bm25|Okapi BM25]] builds that saturation, together with document length normalization, into a ranking function. It has remained a standard baseline for three decades.
- [[inference-network-model|Bayesian inference networks]] take a different route. They represent a query's structure (its phrases, alternatives and weighted concepts) as a network through which evidence is combined.
- [[language-models-for-retrieval|Language models]] rank by a different probability: that of the document's own word distribution generating the query.

Finally, the topic turns to relevance information supplied by a user or guessed by the system, and to implementing and comparing the models.

A thread runs through all of these models. Each introduces an assumption it knows to be false, such as the independence of terms or the irrelevance of term counts, because the assumption makes the probabilities estimable. Each then succeeds or fails according to whether the assumption distorts the *ordering* of documents. The ordering is all a ranking needs to get right. Query 185 runs through the topic as the worked example. The [[comparing-ranking-models|comparison article]] closes it by running Boolean retrieval, TF-IDF, the BIM and BM25 on all 225 Cranfield queries. It shows what each model's assumptions cost or gain in practice.

## Articles

### Foundations

- [[probability-for-information-retrieval|Probability for information retrieval]]: if a document contains a good term, how likely is it to be relevant? Conditional probability and Bayes' rule worked as counts, odds and log odds, conditional independence tested on Cranfield's *panel* and *flutter*, and smoothing derived from a Beta prior.
- [[probability-ranking-principle|The Probability Ranking Principle]]: why should documents be sorted by probability of relevance? A proof that the sorted order is best at every cutoff, the version with retrieval costs and where to stop, and an ambiguous query on which the principle fails.

### Models

- [[binary-independence-model|The Binary Independence Model]]: how can the probability of relevance be computed from which terms a document contains? The derivation of the retrieval status value step by step, the Robertson–Spärck Jones weight on query 185 with and without judgments, and how IDF emerges.
- [[two-poisson-model|The 2-Poisson model and eliteness]]: why should the tenth occurrence of a word count for less than the second? The model of term frequency behind BM25's saturation curve, fitted to real Cranfield term counts.
- [[okapi-bm25|Okapi BM25]]: how can term counts and document length enter the BIM's weight without the 2-Poisson model's hidden parameters? The formula built in four steps, its saturation and length curves, query 185 scored by hand with the ties broken, and an interactive demo of $k_1$ and $b$.
- [[bm25f|BM25F]]: how should a word in a title count compared with the same word in the body? Why adding per-field BM25 scores breaks saturation, the formula that combines fields first, and a trace on this site's own search index.
- [[inference-network-model|Bayesian inference networks]]: can a probabilistic model take a structured query, with required words and weighted concepts? Operators derived from link matrices, INQUERY's term beliefs, and query 185 propagated through the network in two formulations.
- [[language-models-for-retrieval|Language models for retrieval]]: can documents be ranked by how likely each is to have produced the query? The query likelihood model, why it needs smoothing, Jelinek-Mercer and Dirichlet smoothing derived into an IDF-like weight and a length penalty, query 185 scored by hand, and an experiment in which query likelihood trails BM25 on Cranfield.

### Using relevance information

- [[relevance-feedback|Relevance feedback]]: how can a searcher's judgments of a few results become a better query? Rocchio and Ide drawn in two dimensions, the Robertson–Spärck Jones weight re-estimated on a real query, expansion terms chosen by offer weight, and fair evaluation on the residual collection over all of Cranfield.
- [[pseudo-relevance-feedback|Pseudo-relevance feedback]]: what if the system assumes its own top results are relevant? Query 180's expansion recovered without a searcher, query 185 slightly harmed, gains and losses over all of Cranfield grouped by how good the first ranking was, tuning on held-out queries, and query drift traced on a real failure.
- [[query-expansion|Query expansion]]: can a query gain the words it is missing before anything is retrieved? Interactive and automatic expansion, thesauri and query logs, an association thesaurus built from Cranfield that gains nothing on held-out queries, and relevance models (RM3), which do.

### In practice

- [[implementing-bm25|Implementing BM25]]: how is BM25 computed cheaply, and is every "BM25" the same? A tested implementation traced by hand on the four Arctic sentences, upper-bound pruning that completes fewer than a tenth of the scores on Cranfield, the effect of $k_1$ and $b$, and the variants that share the name.
- [[comparing-ranking-models|Comparing ranking models]]: does each model in the course beat the one before it, and by more than chance? Boolean retrieval, TF-IDF, the BIM and BM25 on all 225 Cranfield queries, with precision-recall curves, per-query differences, significance tests and fair tuning.

## Related topics

- [[vector-space-model|The vector space model]], whose TF-IDF weighting the BIM explains in probabilistic terms.
- [[naive-bayes|Naive Bayes classification]], which relies on the same conditional independence assumption as the BIM.
- [[retrieval-evaluation|Retrieval evaluation]], which supplies the measures used to compare the models.

## Course materials

My implementation of the Binary Independence Model for the course is [HW04 on GitHub](https://github.com/mdb42/information-retrieval/tree/main/HW04), and it later became the search engine for the [Goodreads project](https://github.com/mdb42/goodreads).

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 11. Cambridge University Press.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Turtle, H., and Croft, W. B. (1991). Evaluation of an inference network-based retrieval model. *ACM Transactions on Information Systems*, 9(3), 187–222.
