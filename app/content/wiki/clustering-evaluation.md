---
title: Evaluating Clusterings
summary: How to tell whether a clustering is good. Internal criteria and their limits, and the external criteria purity, normalized mutual information, the Rand index, and the F measure, each computed on the textbook's worked example, and their behavior on K-means clusterings of Reuters.
tags: information retrieval, clustering, evaluation
topic: text-clustering
---

A classifier can be checked against the right answers. A clustering, by definition, has none: it was asked to find groups no one specified. Judging one therefore means deciding what "good" should mean, and the main choices give different answers. This article describes the two families of criteria, defines the four standard external measures, and works through each on the example in Manning, Raghavan, and Schütze (2008, §16.3), whose numbers were recomputed for this article.

## Internal and external criteria

An **internal criterion** scores a clustering by its own geometry: how similar documents are within clusters and how dissimilar across them. The residual sum of squares that [[k-means|K-means]] minimizes is one. Internal criteria need no labels, but a high score does not mean the clustering is useful. A clustering can be tight and well separated along a dimension no one cares about. Internal criteria also favor whichever algorithm optimizes them, so they cannot fairly compare algorithms.

An **external criterion** compares the clustering with a set of classes chosen by people, such as the categories of a labeled collection. This measures what usually matters, whether the clusters correspond to distinctions people make, but it requires labels, and it assumes that the given classes are the right answer. As [[k-means-in-practice|K-means in practice]] shows on Reuters, an algorithm can find coherent groups that simply differ from the editors' categories.

A third option, the most direct, is to measure the clustering's effect on a task, such as how much faster users find relevant documents when results are clustered. This is the most informative and the most expensive.

The rest of this article covers external criteria.

## The worked example

Seventeen documents from three classes, which the textbook draws as x, o, and ◇, are grouped into three clusters:

| Cluster | x | o | ◇ | Size |
|---|---|---|---|---|
| 1 | 5 | 1 | 0 | 6 |
| 2 | 1 | 4 | 1 | 6 |
| 3 | 2 | 0 | 3 | 5 |

Each cluster has a clear majority class, but each contains documents from other classes too.

## Purity

**Purity** assigns each cluster to its most frequent class and counts the fraction of documents that match their cluster's class:

$$\mathrm{purity}(\Omega, C) = \frac{1}{N} \sum_k \max_j \lvert \omega_k \cap c_j \rvert,$$

where $\Omega = \{\omega_1, \dots, \omega_K\}$ are the clusters and $C = \{c_1, \dots, c_J\}$ the classes. In the example the majorities are 5, 4, and 3, so purity is $12/17 \approx 0.71$.

Purity is easy to understand and has one serious flaw: it rewards many clusters. Splitting a cluster never lowers purity, and with one document per cluster, every cluster is pure, and purity is 1. Purity can only compare clusterings with the same number of clusters.

## Normalized mutual information

**Mutual information** measures how much a document's cluster reveals about its class:

$$I(\Omega; C) = \sum_k \sum_j \frac{\lvert \omega_k \cap c_j \rvert}{N} \log \frac{N \lvert \omega_k \cap c_j \rvert}{\lvert \omega_k \rvert \lvert c_j \rvert}.$$

It is the same quantity used for [[feature-selection|feature selection]], here measured between clusters and classes rather than terms and classes. Like purity, it reaches its maximum with one document per cluster. **Normalized mutual information** divides by the average entropy of the clusters and the classes:

$$\mathrm{NMI}(\Omega, C) = \frac{I(\Omega; C)}{[H(\Omega) + H(C)]/2}.$$

The entropy $H(\Omega)$ tends to grow with the number of clusters, so the denominator penalizes fragmentation. NMI ranges from 0, when the clusters carry no information about the classes, to 1, when they match exactly. Other normalizations are also used, such as the geometric mean of the two entropies (Strehl and Ghosh, 2002), so NMI values from different sources are not always comparable. For the example, NMI is 0.365, the textbook's 0.36.

## The Rand index

The **Rand index** (Rand, 1971) views clustering as a series of decisions about pairs of documents. Each of the $\binom{N}{2}$ pairs is either put in the same cluster or not, and either belongs to the same class or not:

| | Same class | Different classes |
|---|---|---|
| Same cluster | true positive (TP) | false positive (FP) |
| Different clusters | false negative (FN) | true negative (TN) |

The Rand index is the fraction of pair decisions that are correct:

$$\mathrm{RI} = \frac{TP + TN}{TP + FP + FN + TN}.$$

In the example, the 17 documents form 136 pairs. Pairs in the same cluster number $\binom{6}{2} + \binom{6}{2} + \binom{5}{2} = 40$. Of these, the true positives are pairs of the same class within a cluster: $\binom{5}{2} + \binom{4}{2} + \binom{3}{2} + \binom{2}{2} = 20$, so FP is 20. Counting the same-class pairs split across clusters gives FN = 24, which leaves TN = 72. The Rand index is $(20 + 72)/136 \approx 0.68$.

Because most pairs in a collection with several classes belong to different classes, true negatives dominate, and the Rand index tends to be high even for poor clusterings. The **adjusted Rand index** (Hubert and Arabie, 1985) corrects for this by subtracting the value expected for a random clustering with the same cluster and class sizes and rescaling, so that chance agreement scores near zero and perfect agreement 1.

## The F measure

The pair counts also give [[precision-and-recall|precision and recall]]: $P = TP/(TP + FP)$, the fraction of same-cluster pairs that are same-class, and $R = TP/(TP + FN)$, the fraction of same-class pairs that were put together. In the example, $P = 20/40 = 0.5$ and $R = 20/44 \approx 0.455$, so $F_1 \approx 0.48$.

The F measure lets an evaluator weigh the two kinds of error. Separating similar documents is a false negative; grouping dissimilar ones is a false positive. Setting $\beta > 1$ weights recall more heavily, which penalizes false negatives more. With $\beta = 5$ the example scores $F_5 \approx 0.46$, close to its recall.

## The measures on Reuters

The measures disagree in useful ways. On the six-category Reuters collection in [[k-means-in-practice|K-means in practice]], ten random-start K-means runs with $K = 6$ gave purity from 0.703 to 0.804 and NMI from 0.372 to 0.496, while the Rand index stayed between 0.659 and 0.721. The lowest-RSS clustering found with k-means++ split the large `earn` category into four clusters and put nearly all of three small categories, and three quarters of a fourth, into one. Its purity was 0.745, because most clusters are dominated by one category, while its NMI was only 0.382, because the clusters say little about which of the small categories a story belongs to.

The other caution is the classes themselves. A low external score can mean the algorithm failed, or that it found a different and equally sensible structure. Reading the contingency table, and the terms that characterize each cluster, is usually more informative than any single number.

## Summary

| Measure | Range | Rewards more clusters? | Example value |
|---|---|---|---|
| Purity | 0 to 1 | Yes, reaching 1 at one document per cluster | 0.71 |
| NMI | 0 to 1 | No, the normalization penalizes fragmentation | 0.36 |
| Rand index | 0 to 1 | Not directly, but inflated by the many true negatives | 0.68 |
| F measure | 0 to 1 | Adjustable through β | $F_1$ 0.48, $F_5$ 0.46 |

The script that recomputes the example is `tools/experiments/clustering/textbook_eval.py` in the site repository.

## References

- Hubert, L., and Arabie, P. (1985). Comparing partitions. *Journal of Classification*, 2(1), 193–218.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 16.3. Cambridge University Press.
- Rand, W. M. (1971). Objective criteria for the evaluation of clustering methods. *Journal of the American Statistical Association*, 66(336), 846–850.
- Strehl, A., and Ghosh, J. (2002). Cluster ensembles: A knowledge reuse framework for combining multiple partitions. *Journal of Machine Learning Research*, 3, 583–617.
