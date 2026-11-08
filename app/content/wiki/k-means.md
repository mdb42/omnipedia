---
title: The K-means Algorithm
summary: The standard flat clustering algorithm. The residual sum of squares objective, the assignment and update steps, a worked example traced by hand, the proof that the algorithm converges, why it finds only a local minimum, and what it costs on text.
tags: information retrieval, clustering, K-means, algorithms
topic: text-clustering
---

K-means is the most widely used clustering algorithm, in text processing and well beyond it. It represents each cluster by a single point, its **centroid**, and alternates between two simple steps: assign every document to its nearest centroid, then move every centroid to the mean of its documents. The procedure is easy to state, fast enough for large collections, and guaranteed to stop. What it finds when it stops, and how much that depends on where it started, are the questions that [[k-means-in-practice|K-means in practice]] takes up. This article covers the algorithm itself, following Manning, Raghavan, and Schütze (2008, §16.4).

## The objective

Documents are represented as vectors, usually length-normalized [[tf-idf|TF-IDF]] vectors, so that the Euclidean distance between two documents reflects their [[cosine-similarity|cosine similarity]]. The goal is to divide $N$ document vectors $\vec{x}_1, \dots, \vec{x}_N$ into $K$ clusters $\omega_1, \dots, \omega_K$, where $K$ is chosen in advance. Each cluster has a centroid, the mean of its members:

$$\vec{\mu}(\omega_k) = \frac{1}{\lvert \omega_k \rvert} \sum_{\vec{x} \in \omega_k} \vec{x}.$$

A good clustering has members close to their centroids. K-means measures this with the **residual sum of squares** (RSS), the total squared distance from each document to its cluster's centroid:

$$\mathrm{RSS} = \sum_{k=1}^{K} \sum_{\vec{x} \in \omega_k} \lvert \vec{x} - \vec{\mu}(\omega_k) \rvert^2.$$

Smaller RSS means tighter clusters, and K-means tries to minimize it. Finding the clustering with the smallest possible RSS is computationally hard. It is NP-hard even for two clusters in general dimensions (Aloise, Deshpande, Hansen, and Popat, 2009), so K-means settles for a heuristic that improves the clustering step by step.

## The algorithm

The algorithm is usually credited to Stuart Lloyd, who described it in 1957 in a report published only in 1982 (Lloyd, 1982), and to James MacQueen, who gave it the name K-means (MacQueen, 1967).

1. **Initialize.** Choose $K$ starting centroids, for example $K$ documents picked at random.
2. **Assign.** Assign each document to the cluster whose centroid is nearest.
3. **Update.** Recompute each centroid as the mean of the documents now assigned to it.
4. **Repeat** steps 2 and 3 until the assignments stop changing, or another stopping criterion is met: a fixed number of iterations, centroids that no longer move, or RSS that falls by less than a threshold.

## A worked example

Six points in two dimensions, clustered into $K = 2$ clusters, with points $A$ and $B$ as the starting centroids:

| Point | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| Coordinates | (1, 1) | (1.5, 2) | (3, 4) | (5, 7) | (3.5, 5) | (4.5, 5) |

**Iteration 1.** With centroids at $A = (1, 1)$ and $B = (1.5, 2)$, point $A$ is nearest the first centroid, and every other point, including $B$ itself, is nearest the second. The clusters are $\{A\}$ and $\{B, C, D, E, F\}$, with RSS 74.5 measured from the starting centroids. Updating moves the second centroid to the mean of its five points, $(3.5, 4.6)$, and RSS falls to 20.7.

**Iteration 2.** Point $B$ is now nearer $(1, 1)$ than $(3.5, 4.6)$, so it changes cluster. The clusters are $\{A, B\}$ and $\{C, D, E, F\}$, with RSS 11.19. Updating moves the centroids to $(1.25, 1.5)$ and $(4, 5.25)$, and RSS falls to 7.875.

**Iteration 3.** No point changes cluster, so the centroids do not move, and the algorithm stops with RSS 7.875.

RSS fell at every step: 74.5, 20.7, 11.19, 7.875. That is not a coincidence.

## Why K-means converges

Each step can only lower RSS or leave it unchanged (Manning, Raghavan, and Schütze, 2008, §16.4):

- **The assignment step** moves each document to its nearest centroid. A document's contribution to RSS is its squared distance to its own cluster's centroid, so moving it to a nearer centroid can only reduce that contribution.
- **The update step** moves each centroid to the mean of its members. For a fixed set of points, the mean is the point that minimizes the sum of squared distances to them, so this too can only reduce RSS.

RSS therefore never increases. There are finitely many ways to assign $N$ documents to $K$ clusters, so the algorithm cannot keep improving forever. It must reach a clustering where neither step changes anything. In most cases it quickly reaches convergence, or a clustering close enough to it that further iterations would move only a few documents (Manning, Raghavan, and Schütze, 2008, §16.4). A small amount of care is needed with ties. A document equally close to two centroids should stay where it is, so the algorithm does not cycle.

## Local minima

Convergence is guaranteed, but only to a **local minimum**: a clustering that neither step can improve, which may still be far from the best possible. The result depends on the starting centroids. Starting from points that lie in the same natural group can split that group in two and merge two others. The standard remedies are to run K-means several times from different starting points and keep the clustering with the lowest RSS, and to choose starting points more carefully, as [[k-means-in-practice|K-means in practice]] describes and measures on Reuters.

## Cost

Each iteration computes the distance from each of $N$ documents to each of $K$ centroids, in a space of $M$ dimensions, so it costs $O(KNM)$. With $I$ iterations the total is $O(IKNM)$, linear in the number of documents, which is what makes K-means practical for large collections.

Text adds a wrinkle. Document vectors are sparse, but centroids, averages of many documents, are dense, since they contain every term that appears in any member. Distance computations with dense centroids lose the advantage of sparsity. Implementations often keep only each centroid's highest-weighted terms, or use the [[cosine-similarity|dot product]] between a sparse document and a dense centroid, which costs time proportional to the number of terms in the document rather than the vocabulary.

## Related algorithms

K-means is a special case of a more general method. The **expectation-maximization** (EM) algorithm fits a mixture of probability distributions. The [[two-poisson-model|2-Poisson model]] of term frequency can be fitted this way, as it was in that article. With Gaussian clusters of equal, fixed variance, as the variance shrinks, EM becomes K-means: the soft assignment of each document to clusters by probability becomes the hard assignment to the nearest centroid. EM with a full mixture model gives a **soft clustering**, assigning each document a degree of membership in every cluster (Manning, Raghavan, and Schütze, 2008, §16.5).

## References

- Aloise, D., Deshpande, A., Hansen, P., and Popat, P. (2009). NP-hardness of Euclidean sum-of-squares clustering. *Machine Learning*, 75(2), 245–248.
- Lloyd, S. P. (1982). Least squares quantization in PCM. *IEEE Transactions on Information Theory*, 28(2), 129–137.
- MacQueen, J. (1967). Some methods for classification and analysis of multivariate observations. In *Proceedings of the Fifth Berkeley Symposium on Mathematical Statistics and Probability*, 281–297.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 16.4–16.5. Cambridge University Press.
