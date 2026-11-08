---
title: Clustering and the Cluster Hypothesis
summary: What document clustering is and what it is for in retrieval. Clustering as unsupervised learning, hard and soft, flat and hierarchical clustering, uses from search result clustering to cluster-based retrieval, and a test of the cluster hypothesis on the Cranfield collection.
tags: information retrieval, clustering, cluster hypothesis
topic: text-clustering
---

A search for `jaguar` returns pages about the animal, the car, and a version of the Mac operating system, interleaved in one ranked list. If the results were grouped by subject, the searcher could go straight to the group they meant. Grouping documents by similarity, with no list of categories given in advance, is **clustering**. This article defines the problem, describes what clustering is used for in retrieval, and tests the assumption that makes those uses work: that similar documents tend to be relevant to the same information needs.

## Clustering as unsupervised learning

A clustering algorithm takes a set of documents and a measure of similarity and partitions the documents into groups, or **clusters**. Documents within a cluster should be similar to each other, and documents in different clusters dissimilar (Manning, Raghavan, and Schütze, 2008, chapter 16). No labels are given. The algorithm discovers the structure, and its output is only as meaningful as the similarity measure and representation behind it. That is the essential difference from [[text-classification-problem|classification]]. A classifier learns categories that people defined and labeled. A clustering finds groups that people must then interpret, and the groups need not correspond to any categories a person would have chosen.

Clusterings differ along two dimensions:

- **Hard or soft.** A hard clustering assigns each document to exactly one cluster. A soft clustering gives each document a degree of membership in every cluster, which suits documents that cover several subjects. The [[topic-modeling|topic models]] of a later topic are soft clusterings of words and documents.
- **Flat or hierarchical.** A flat clustering produces one set of clusters with no relation among them, as [[k-means|K-means]] does. A [[hierarchical-clustering|hierarchical clustering]] produces a tree, from small, tight clusters at the bottom to large, general ones at the top.

## What clustering is for

Manning, Raghavan, and Schütze (2008, §16.1) list several uses in retrieval:

- **Search result clustering.** Group the top results for a query by subject, so that an ambiguous query's different senses become visible. Scatter/Gather applied this idea to retrieval results (Hearst and Pedersen, 1996), and some search engines have presented clustered results.
- **Collection browsing.** Organize a collection into clusters, or a hierarchy of them, that people can explore without knowing what to search for. The original Scatter/Gather system clustered whole collections and reclustered the groups a user selected (Cutting, Karger, Pedersen, and Tukey, 1992).
- **Language modeling and smoothing.** Estimate a document's term statistics partly from the documents in its cluster, which helps for short documents with few words of their own.
- **Cluster-based retrieval.** Compare the query with cluster centroids rather than every document, and retrieve whole clusters. This can save work, and, if similar documents share relevance, it can find relevant documents that share little vocabulary with the query.

Clustering is also widely used outside retrieval, for example to find groups of similar customers, as the [[goodreads-reviewer-clustering|Goodreads reviewer clustering]] does, and to detect near-duplicate documents.

## The cluster hypothesis

All of these uses depend on one assumption, stated by van Rijsbergen (1979) as the **cluster hypothesis**:

> Closely associated documents tend to be relevant to the same requests.

If it holds, a document's neighbors are a good guide to whether it is relevant, and grouping documents by similarity groups them by relevance. If it fails, clustering organizes documents in a way that has nothing to do with what searchers want.

The hypothesis can be tested with relevance judgments. Voorhees (1985) proposed a **nearest-neighbor test**: for each relevant document, look at its few most similar documents in the collection and count how many are also relevant to the same query. If the hypothesis holds, the count should be far higher than chance would give.

### A test on Cranfield

The test was run on the Cranfield collection of 1,400 aerodynamics abstracts, using the 225 queries and their relevance judgments, with documents represented as length-normalized TF-IDF vectors (logarithmic term frequency) after the text processing described in [[comparing-ranking-models|comparing ranking models]]. For each of the 1,606 relevance judgments (query and relevant document pairs) belonging to queries with at least two relevant documents, the five most similar other documents in the collection were found by [[cosine-similarity|cosine similarity]]:

| Measure | Value |
|---|---|
| Relevant documents among the five nearest neighbors, on average | 1.33 |
| The same, expected by chance | 0.037 |
| Relevant documents with at least one relevant neighbor among the five | 68.5% |
| Mean cosine between two documents relevant to the same query | 0.153 |
| Mean cosine between a relevant and a nonrelevant document | 0.044 |

A relevant document's nearest neighbors are about 36 times as likely to be relevant to the same query as a randomly chosen document is. Documents relevant to the same query are, on average, about three and a half times as similar to each other as they are to the rest of the collection. On Cranfield, the cluster hypothesis holds strongly.

The test also shows its limits. Nearly a third of the relevant documents had no relevant document among their five nearest neighbors, so similarity is a strong signal but far from a guarantee. Voorhees found that the strength of the effect varied across collections, and that collections where the hypothesis held well were not always ones where cluster-based retrieval beat document-based retrieval. A related property is used constantly without being called clustering. [[pseudo-relevance-feedback|Pseudo-relevance feedback]] assumes that the top-ranked documents are relevant and retrieves more documents like them, which is the cluster hypothesis applied to a ranking.

## The rest of this topic

The [[k-means|K-means algorithm]] is the standard method for flat clustering. [[k-means-in-practice|K-means in practice]] covers the decisions it leaves open, [[clustering-evaluation|evaluating clusterings]] explains how to measure the result, and [[hierarchical-clustering|hierarchical clustering]] presents the main alternative.

## References

- Cutting, D. R., Karger, D. R., Pedersen, J. O., and Tukey, J. W. (1992). Scatter/Gather: A cluster-based approach to browsing large document collections. In *Proceedings of SIGIR 1992*, 318–329.
- Hearst, M. A., and Pedersen, J. O. (1996). Reexamining the cluster hypothesis: Scatter/Gather on retrieval results. In *Proceedings of SIGIR 1996*, 76–84.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 16 introduction and section 16.1. Cambridge University Press.
- van Rijsbergen, C. J. (1979). *Information Retrieval*, 2nd edition, chapter 3. Butterworths.
- Voorhees, E. M. (1985). The cluster hypothesis revisited. In *Proceedings of SIGIR 1985*, 188–196.
