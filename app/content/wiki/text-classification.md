---
title: Text Classification
summary: Assigning documents to predefined categories by learning from labeled examples. The classification problem, Naive Bayes and its two event models, feature selection, evaluation with micro- and macro-averaging, vector space classifiers, and experiments on Reuters-21578 and Goodreads reviews.
tags: information retrieval, text classification, machine learning
type: topic
course: csc-790
---

Retrieval answers a query that arrives once. Classification answers a question asked of every document as it arrives: is this spam, is this story about corporate earnings, how many stars does this review give? How can a program learn to do that from examples, and how do we know it has learned well?

**Text classification** is the task of assigning documents to predefined classes. The rules could be written by hand, and in some settings still are. The approach that dominates is **supervised learning**. A person labels a set of example documents, and an algorithm learns from them a function that labels new documents automatically.

Classification belongs in a retrieval course for three reasons:

- **It is retrieval's twin.** A [[search-applications|standing query]] that filters a stream of news is a binary classifier, and a ranking function is a classifier that has not yet chosen a threshold.
- **It shares retrieval's representations.** Documents are bags of terms built by the same [[text-processing-and-indexing|text processing]] and weighted by the same statistics.
- **It shares retrieval's probability.** Its first major method, **Naive Bayes**, rests on the same conditional independence assumption as the [[binary-independence-model|Binary Independence Model]]. The two are close relatives: one estimates the probability of relevance, the other the probability of a class.

Here is the route. First we set up the problem and watch a three-word rule hold its own against a learner. Then we build Naive Bayes in its two forms and ask why a false assumption works. Next we choose which terms to use and measure how well a classifier does. Then we classify documents by their position in the vector space. Finally we apply classification to ranking itself, learning a ranking function from relevance judgments. One dataset runs through most of the unit: Reuters-21578, the news collection the textbook uses, and above all its category *grain*. The article on learning to rank returns to Cranfield, the collection of the retrieval units, because ranking needs queries with relevance judgments. A final article examines my course project, which used Naive Bayes to predict the star ratings of Goodreads reviews.

## Articles

### The problem

- [[text-classification-problem|The text classification problem]]: what exactly does a classifier learn, and when is learning worth it? Standing queries, hand-written rules versus learning (with a three-word rule that beats Naive Bayes on *grain*), binary, multiclass, and multilabel tasks, and training and test data.

### Naive Bayes

- [[naive-bayes|Naive Bayes classification]]: how does Bayes' rule become a classifier for documents? The multinomial model's generative story and estimates, add-one smoothing and how the smoothing constant changes decisions, computing in log space, Naive Bayes as a linear classifier, and the textbook's worked example carried through every step.
- [[bernoulli-naive-bayes|The Bernoulli model and why Naive Bayes works]]: what changes when a document records only which terms it contains, and why does a false assumption classify well? The second event model, why the two models can disagree, how its weights are the Binary Independence Model's, and why its probabilities are badly calibrated.

### Doing it well

- [[feature-selection|Feature selection]]: which terms should a classifier use? Mutual information, the χ² statistic, and frequency, worked by hand on Reuters counts, with experiments showing why mutual information suits the multinomial model poorly.
- [[classification-evaluation|Evaluating classifiers]]: how good is a classifier, and how do we avoid fooling ourselves? Per-class precision and recall, micro- and macro-averaging computed on Reuters, the decision threshold and the precision-recall trade-off, confusion matrices, baselines, cross-validation, and why a classifier must be tested on documents it was not trained on.
- [[vector-space-classification|Vector space classification]]: can a document be classified by the documents it resembles? Rocchio and k nearest neighbors, their decision regions in an interactive two-dimensional example, a comparison with Naive Bayes on Reuters, and linear classifiers and the bias-variance trade-off.

### Classification applied to ranking

- [[learning-to-rank|Learning to rank]]: can a ranking function be learned from relevance judgments instead of designed? The textbook's two-feature classifier, pointwise, pairwise and listwise training (RankNet, LambdaRank, LambdaMART, ListNet), and an experiment on Cranfield in which four learned combinations of eight features barely improve on BM25.

### A project

- [[goodreads-rating-prediction|Predicting star ratings from review text]]: the Goodreads project, its results, and what I would change.

## Related topics

- [[binary-independence-model|The Binary Independence Model]] shares Naive Bayes's independence assumption and its log odds form.
- [[text-clustering|Clustering]] groups documents without predefined categories or labeled examples.
- [[retrieval-evaluation|Retrieval evaluation]] defines the precision, recall, and F measures that classification evaluation builds on, in [[precision-and-recall|precision and recall]].

## Course materials

The classifier I built with James R. Brown for our term project is in the [Goodreads repository](https://github.com/mdb42/goodreads). The experiments on Reuters were written for this site.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapters 13–14. Cambridge University Press.
- Sebastiani, F. (2002). Machine learning in automated text categorization. *ACM Computing Surveys*, 34(1), 1–47.
