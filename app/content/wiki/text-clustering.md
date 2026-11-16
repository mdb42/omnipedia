---
title: Text Clustering
summary: Grouping documents by similarity without predefined categories. The cluster hypothesis tested on Cranfield, the k-means algorithm and why it converges, initialization and choosing K, measuring cluster quality with purity, NMI, and the Rand index, hierarchical clustering, and clustering Goodreads reviewers.
tags: information retrieval, clustering, unsupervised learning, k-means
type: topic
course: csc-790
---

[[text-classification|Classification]] learned the Reuters categories from stories that editors had labeled. Suppose nobody had labeled anything. Could a program still find the groups in 7,487 news stories, and would they be groups a person would recognize?

**Clustering** is the task of grouping documents by similarity, with no categories given in advance. It finds groups of documents more similar to one another than to the rest, and leaves people to decide what the groups mean. Clustering is the most common form of **unsupervised learning** in text processing, because unlabeled text is plentiful and labels are expensive.

Clustering serves retrieval in several ways:

- it can organize a result list into topics, giving a searcher an overview of an ambiguous query;
- it can structure a collection for browsing;
- it can speed up or improve retrieval by searching clusters instead of individual documents.

All of these rest on the **cluster hypothesis**: documents similar to each other tend to be relevant to the same needs.

Here is the route. First we test the cluster hypothesis on the relevance judgments of the Cranfield collection. Then we build **k-means**, the central algorithm, and trace it by hand on six points. Next we face the decisions k-means leaves open (where to start, how many clusters, which vectors) and ask how to tell whether a clustering is any good. Finally we build a tree of clusters instead of a flat set. Two datasets run through the unit: Cranfield for the hypothesis, and six categories of Reuters-21578 news stories for every experiment after it. A final article examines the reviewer clustering from my course project.

## Articles

### The idea

- [[cluster-hypothesis|Clustering and the cluster hypothesis]]: are documents that look alike relevant to the same queries? What clustering is for, hard and soft, flat and hierarchical clustering, and the cluster hypothesis tested on Cranfield four ways: nearest neighbors, similarity distributions, one query traced, and k-means clusters.

### K-means

- [[k-means|The k-means algorithm]]: how can two simple steps find good clusters, and why must they stop? The objective, the two alternating steps, six points traced by hand, the proof that each step lowers RSS, local minima, an interactive demo, and its cost.
- [[k-means-in-practice|K-means in practice]]: what does k-means leave to its user, and how much does each choice matter? Initialization and restarts, k-means++ worked out exactly on small examples, choosing K, feature scaling, and spherical k-means for text, with experiments on Reuters.

### Judging and comparing

- [[clustering-evaluation|Evaluating clusterings]]: how can a clustering be graded when there is no right answer? Internal and external criteria, purity, normalized mutual information, the Rand index, the adjusted Rand index, and the F measure, computed step by step on the textbook's example, and what each makes of degenerate and random clusterings.
- [[hierarchical-clustering|Hierarchical clustering]]: what if we want a tree of clusters instead of a fixed number? Agglomerative clustering traced by hand under single, complete, average, and centroid linkage, dendrograms, chaining and inversions, the priority-queue algorithm, and a comparison with k-means.

### A project

- [[goodreads-reviewer-clustering|Clustering Goodreads reviewers]]: the reviewer features, the five clusters, and how review length shaped them.

## Related topics

- [[text-classification|Text classification]] solves the supervised version of the same problem.
- [[cosine-similarity|Cosine similarity]] provides the similarity measure most text clustering uses.
- [[search-applications|Search applications]] describes clustering of search results and topic detection.
- [[topic-modeling|Topic modeling]] generalizes clustering by letting a document belong partly to several topics.

## Course materials

The reviewer clustering in our term project, written by my partner James R. Brown, is in the [Goodreads repository](https://github.com/mdb42/goodreads). The experiments on Reuters and Cranfield were written for this site.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapters 16–17. Cambridge University Press.
- Jain, A. K. (2010). Data clustering: 50 years beyond K-means. *Pattern Recognition Letters*, 31(8), 651–666.
