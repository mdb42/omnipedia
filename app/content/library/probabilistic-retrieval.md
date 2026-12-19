---
title: Probabilistic Retrieval
summary: Ranking documents by an estimate of how likely they are to be relevant, from the Probability Ranking Principle through the Binary Independence Model and BM25 to inference networks and relevance feedback, with an experiment comparing the models on the Cranfield collection.
tags: information retrieval, probabilistic models
type: topic
parent: information-retrieval
---

Cranfield query 185 asks for *experimental studies on panel flutter*. Of the collection's 1,400 aerodynamics abstracts, 542 contain at least one of its content words, and 9 are relevant. A search engine cannot know which 9 those are. It sees only words, which are imperfect evidence of what a document is about and what the user wants. What should a system do with that uncertainty?

Probabilistic retrieval makes the uncertainty the starting point: the system estimates, for each document, a probability that it is relevant, and ranks by it. [[boolean-retrieval|Boolean retrieval]] asks whether a document *matches* a query. The [[vector-space-model|vector space model]] asks how *similar* the two are. Probabilistic retrieval asks how *likely* the document is to be [[relevance|relevant]], and ranks by the answer.

Here is the route. First comes the probability the derivations need, and the [[probability-ranking-principle|Probability Ranking Principle]], which shows that ranking by probability of relevance is optimal under stated conditions. The rest of the topic is the problem the principle leaves open: estimating that probability from evidence a system actually has.

- The [[binary-independence-model|Binary Independence Model]] estimates it from which query terms a document contains. The estimate becomes a sum of term weights. Along the way, inverse document frequency appears as the weight a term deserves when nothing is known about relevance.
- The [[two-poisson-model|2-Poisson model]] explains why the effect of term frequency should level off.
- [[okapi-bm25|Okapi BM25]] builds that saturation, together with document length normalization, into a ranking function. It has remained a standard baseline for three decades.
- [[inference-network-model|Bayesian inference networks]] take a different route. They represent a query's structure (its phrases, alternatives and weighted concepts) as a network through which evidence is combined.
- [[language-models-for-retrieval|Language models]] rank by a different probability: that of the document's own word distribution generating the query.
- [[term-dependence-models|Term dependence models]] relax the assumption that all of these share, that terms contribute independently.

Finally, the topic turns to relevance information supplied by a user or guessed by the system, and to implementing, comparing and combining the models.

A thread runs through all of these models. Each introduces an assumption it knows to be false, such as the independence of terms or the irrelevance of term counts, because the assumption makes the probabilities estimable. Each then succeeds or fails according to whether the assumption distorts the *ordering* of documents. The ordering is all a ranking needs to get right. Query 185 runs through the topic as the worked example. The [[comparing-ranking-models|comparison article]] closes it by running Boolean retrieval, TF-IDF, the BIM and BM25 on all 225 Cranfield queries. It shows what each model's assumptions cost or gain in practice, and [[rank-fusion|rank fusion]] then combines the rankings.

## Articles

### Foundations

- [[probability-for-information-retrieval|Probability for information retrieval]]: a document that contains a good term can still be unlikely to be relevant, and Bayes' rule says by how much. Conditional probability and Bayes' rule worked as counts, odds and log odds, conditional independence tested on Cranfield's *panel* and *flutter*, and smoothing derived from a Beta prior.
- [[probability-ranking-principle|The Probability Ranking Principle]]: sorting documents by probability of relevance is optimal under stated conditions. A proof that the sorted order is best at every cutoff and minimizes expected 1/0 loss, the version with retrieval costs and where to stop, and an ambiguous query on which the principle fails.

### Models

- [[binary-independence-model|The Binary Independence Model]]: the probability of relevance, computed from which query terms a document contains, reduces to a sum of term weights. The derivation of the retrieval status value step by step, the Robertson–Spärck Jones weight on query 185 with and without judgments, how IDF emerges, and the model's identity with Bernoulli Naive Bayes.
- [[two-poisson-model|The 2-Poisson model and eliteness]]: the tenth occurrence of a word should count for less than the second, because a count is evidence of a hidden yes-or-no property. The model of term frequency behind BM25's saturation curve, fitted to real Cranfield term counts, with a list of which steps toward BM25 are derived and which are approximations.
- [[okapi-bm25|Okapi BM25]]: term counts and document length enter the BIM's weight through one saturating curve and one length factor, without the 2-Poisson model's hidden parameters. The formula built in four steps, its saturation and length curves, query 185 scored by hand with the ties broken, and an interactive demo of $k_1$ and $b$.
- [[bm25f|BM25F]]: a word in a title should count for more than the same word in the body, and the fields must be combined before saturation. Why adding per-field BM25 scores breaks saturation, the formula that combines fields first, and a trace on this site's own search index.
- [[inference-network-model|Bayesian inference networks]]: a probabilistic model can take a structured query, with required words and weighted concepts. Operators derived from link matrices, INQUERY's term beliefs, and query 185 propagated through the network in two formulations.
- [[language-models-for-retrieval|Language models for retrieval]]: documents can be ranked by how likely each is to have produced the query. The query likelihood model, why it needs smoothing, Jelinek-Mercer and Dirichlet smoothing derived into an IDF-like weight and a length penalty, the equivalent ranking by Kullback–Leibler divergence, query 185 scored by hand, and an experiment in which query likelihood trails BM25 on Cranfield.
- [[term-dependence-models|Term dependence models]]: a ranking function can score ordered and unordered term proximity as well as single terms, as the sequential-dependence model of Metzler and Croft establishes.

### Using relevance information

- [[relevance-feedback|Relevance feedback]]: a searcher's judgments of a few results become a better query by moving the query toward the judged relevant documents. Rocchio and Ide drawn in two dimensions, the Robertson–Spärck Jones weight re-estimated on a real query, expansion terms chosen by offer weight, and fair evaluation on the residual collection over all of Cranfield.
- [[pseudo-relevance-feedback|Pseudo-relevance feedback]]: a system can assume its own top results are relevant and expand the query from them, at a risk. Query 180's expansion recovered without a searcher, query 185 slightly harmed, gains and losses over all of Cranfield grouped by how good the first ranking was, tuning on held-out queries, and query drift traced on a real failure.
- [[query-expansion|Query expansion]]: a query can gain the words it is missing, from a thesaurus built in advance or from the documents first retrieved. Interactive and automatic expansion, thesauri and query logs, an association thesaurus built from Cranfield that gains nothing on held-out queries, and relevance models (RM3), which do.

### In practice

- [[implementing-bm25|Implementing BM25]]: BM25 is computed from postings lists with pruning, and the functions that share its name differ in details that change scores. A tested implementation traced by hand on the four Arctic sentences, upper-bound pruning that completes fewer than a tenth of the scores on Cranfield, the effect of $k_1$ and $b$, and the variants that share the name.
- [[comparing-ranking-models|Comparing ranking models]]: on Cranfield, ranking beats Boolean matching and BM25 beats the BIM by more than chance, while BM25's lead over TF-IDF is not established. Boolean retrieval, TF-IDF, the BIM and BM25 on all 225 Cranfield queries, with precision-recall curves, per-query differences, significance tests and fair tuning.
- [[rank-fusion|Rank fusion]]: several rankings of the same documents can be merged into one, by scores or by ranks. CombSUM, CombMNZ, the Borda count, reciprocal rank fusion and Condorcet fusion, what is provable about them, and the unit's own rankers fused on Cranfield.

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
