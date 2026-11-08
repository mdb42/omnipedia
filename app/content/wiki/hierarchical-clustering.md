---
title: Hierarchical Clustering
summary: Building a tree of clusters by repeatedly merging the two most similar. The agglomerative algorithm, dendrograms and where to cut them, single, complete, and average linkage and how they behave, the cost, and a comparison with K-means on Reuters news stories.
tags: information retrieval, clustering, hierarchical clustering, algorithms
topic: text-clustering
---

[[k-means|K-means]] produces a flat set of $K$ clusters. Many uses of clustering want a hierarchy instead: broad groups at the top for an overview, divided into narrower ones for a closer look. Browsing a collection works this way, and so do taxonomies of topics; the original Scatter/Gather system produced such levels on the fly, by reclustering the groups a user selected. **Hierarchical clustering** builds that structure directly, as a tree of nested clusters, and does not need the number of clusters in advance. This article follows Manning, Raghavan, and Schütze (2008, chapter 17).

## Agglomerative clustering

The common approach is bottom-up, or **hierarchical agglomerative clustering** (HAC):

1. Start with every document in a cluster of its own.
2. Find the two most similar clusters and merge them.
3. Repeat until a single cluster contains everything.

Each merge is recorded, so the result is a binary tree with documents at the leaves and the whole collection at the root. Unlike K-means, HAC has no random starting point. Given the same documents and similarity measure, it always produces the same tree, apart from ties.

The opposite, top-down approach is **divisive clustering**: start with one cluster and repeatedly split one in two, for example with K-means using $K = 2$ (bisecting K-means). It is less common, though Steinbach, Karypis, and Kumar (2000) found bisecting K-means competitive with the best agglomerative methods on text, and it can be faster when only the top levels of the tree are needed.

## Dendrograms

The tree is drawn as a **dendrogram**, with documents along the bottom and each merge drawn as a horizontal line joining two branches, at a height given by the similarity of the clusters merged. Merges of very similar clusters sit near the bottom; the last, least similar merges sit near the top.

A flat clustering can be taken from the tree by **cutting** it:

- at a fixed similarity, keeping only merges above a threshold;
- at the number of clusters wanted, undoing the last $K - 1$ merges;
- at the largest gap between successive merge heights, where the next merge would join clusters much less similar than any merged before.

The tree holds every one of these clusterings at once, which is part of its appeal. A browsing interface can show the top levels and let users descend.

## Similarity between clusters

HAC needs the similarity of two clusters, not only of two documents. The choice, called the **linkage**, decides what the algorithm finds. With document similarity measured by [[cosine-similarity|cosine similarity]]:

- **Single linkage** uses the similarity of the *most* similar pair, one document from each cluster. Two clusters are close if any of their members are close.
- **Complete linkage** uses the similarity of the *least* similar pair. Two clusters are close only if all their members are close.
- **Average linkage** uses the average similarity over all pairs with one document in each cluster. The textbook's group-average variant averages over all pairs in the merged cluster, including pairs within each original cluster.
- **Centroid linkage** uses the similarity of the two clusters' centroids. With dot-product similarity on unit vectors, the average over cross pairs equals the dot product of the two centroids, so average linkage in this form and centroid linkage coincide. When centroids are compared by a distance instead, as in the textbook's example, centroid linkage can produce *inversions*, merges at a higher similarity than an earlier merge, so its dendrogram heights need not decrease toward the top. With dot-product similarity this cannot happen, because a merged cluster's similarity to any other cluster is a weighted average of its two parts' similarities.

### Chaining and outliers

Single linkage has a well-known weakness, **chaining**. Because one close pair is enough to merge two clusters, a sequence of documents each similar to the next can join documents at the two ends that have nothing in common. Single-link clusters tend to be long and straggly, and on text it often grows one giant cluster that absorbs documents one at a time. Single-link HAC is equivalent to building a minimum spanning tree of the documents and removing its longest edges.

Complete linkage avoids chaining. It prefers compact clusters with small diameters, but it is sensitive to outliers. A single document far from the rest greatly increases the diameter of any cluster it could join, and can change the whole clustering. Average linkage is a compromise between the two, and Manning, Raghavan, and Schütze (2008, chapter 17) recommend group-average clustering for documents.

## Cost

Naive HAC computes all $N^2$ document similarities, then at each of $N - 1$ merges scans every pair of clusters for the most similar, which costs $O(N^3)$ in total. Keeping a priority queue of similarities for each cluster reduces this to $O(N^2 \log N)$, and single linkage can be done in $O(N^2)$. These algorithms keep the $N \times N$ similarity matrix, so memory is quadratic as well.

That cost decides when HAC can be used. For the few hundred results of a query, it is fast. For a collection of millions of documents, the similarity matrix alone is far too large, and K-means, linear in $N$, is the practical choice. A common hybrid clusters a sample with HAC, uses the resulting clusters as starting centroids, and runs K-means on the whole collection. The Buckshot algorithm of Scatter/Gather works this way (Cutting, Karger, Pedersen, and Tukey, 1992).

## Comparison on Reuters

The four methods were compared on a random sample of 600 stories from the six-category Reuters collection of [[k-means-in-practice|K-means in practice]], with the same TF-IDF vectors, about half of them in the large `earn` category. Each dendrogram was cut into six clusters, and the lowest-RSS of ten k-means++ runs on the same sample was taken for comparison. The measures are defined in [[clustering-evaluation|evaluating clusterings]].

| Method | Purity | NMI | Rand index | Cluster sizes |
|---|---|---|---|---|
| Single linkage | 0.523 | 0.018 | 0.379 | 595, 1, 1, 1, 1, 1 |
| Complete linkage | 0.532 | 0.036 | 0.394 | 577, 9, 5, 4, 3, 2 |
| Average (centroid) linkage | 0.725 | 0.369 | 0.689 | 308, 261, 9, 9, 8, 5 |
| K-means | 0.753 | 0.409 | 0.691 | |

Single linkage chained almost everything into one cluster and left five individual stories apart at the top of the tree. Its NMI of 0.018 says the clusters carry almost no information about the categories. Complete linkage ran into a property of sparse text vectors. Many pairs of stories share no terms and have similarity exactly zero, and once clusters grow, nearly every pair of clusters contains such a pair. The last 27 merges all took place at complete-link similarity zero, so which clusters merged, and the six-cluster cut, were decided by how ties were broken, not by the data. In both cases the cut at six clusters does not reflect the categories, though the trees may hold sensible groups at lower levels.

Average linkage produced two large clusters and four small ones, with scores close to K-means. K-means was slightly better on all three measures. On this collection the choice of linkage mattered far more than the choice between average-link HAC and K-means.

## When to use which

- **Hierarchical clustering** suits small collections, such as a set of search results, and uses that need a hierarchy or an unknown number of clusters. It is deterministic, which makes results reproducible.
- **K-means** suits large collections and uses that need a fixed number of flat clusters. It is fast but depends on its starting point.
- **Average linkage** is the safest default for text. Single linkage is useful mainly for its connection to minimum spanning trees and for finding elongated structures, not for grouping documents by topic.

The experiment script is `tools/experiments/clustering/reuters_kmeans.py` in the site repository.

## References

- Cutting, D. R., Karger, D. R., Pedersen, J. O., and Tukey, J. W. (1992). Scatter/Gather: A cluster-based approach to browsing large document collections. In *Proceedings of SIGIR 1992*, 318–329.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 17. Cambridge University Press.
- Steinbach, M., Karypis, G., and Kumar, V. (2000). A comparison of document clustering techniques. In *KDD Workshop on Text Mining*.
