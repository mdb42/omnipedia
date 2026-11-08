---
title: K-means in Practice
summary: The decisions K-means leaves to its user. Choosing starting centroids, restarts, and k-means++, choosing the number of clusters, scaling features, and spherical K-means for text, with experiments on Reuters news stories that show what each choice changes.
tags: information retrieval, clustering, K-means, experiments
topic: text-clustering
---

The [[k-means|K-means algorithm]] is fully specified once three things are fixed: the starting centroids, the number of clusters $K$, and the vectors being clustered. The algorithm makes none of these choices itself, and each one changes the result. This article covers them in turn and measures their effect on a real collection.

## The experiment

The test collection is the Reuters-21578 newswire collection (Lewis, 1997) used in [[text-classification|text classification]], restricted to stories with exactly one category from six: `earn` (earnings reports), `acq` (acquisitions), `crude` (oil), `trade`, `money-fx` (currency markets), and `interest` (interest rates). That leaves 7,487 stories, from the training and test portions together. The categories are very unequal in size: 3,918 `earn` stories and 2,292 `acq`, against 271 to 373 for each of the other four.

Each story was lowercased, split into alphabetic tokens, filtered against a short stop list, and stemmed with the [[porter-stemmer|Porter stemmer]]. Tokens of one letter were dropped. The 3,000 most widespread terms appearing in at least three stories became the features, weighted by [[tf-idf|TF-IDF]] with logarithmic term frequency and normalized to unit length. On unit vectors, squared Euclidean distance is $2 - 2\cos\theta$, so K-means distances follow [[cosine-similarity|cosine similarity]].

The categories play no part in the clustering. They are used afterward to judge it, with purity, normalized mutual information (NMI), and the Rand index (RI), which [[clustering-evaluation|evaluating clusterings]] defines. All three range from 0 to 1, higher meaning closer agreement with the categories.

## Starting centroids and restarts

K-means converges to a local minimum of the residual sum of squares (RSS), and which minimum it reaches depends on where it starts. The simplest initialization picks $K$ documents at random as the starting centroids. Running it ten times with $K = 6$, each from a different random start:

| Measure | Lowest of 10 runs | Highest of 10 runs |
|---|---|---|
| RSS | 6,532.6 | 6,594.5 |
| Purity | 0.703 | 0.804 |
| NMI | 0.372 | 0.496 |
| Rand index | 0.659 | 0.721 |
| Iterations to converge | 16 | 69 |

RSS varies by only about one percent, but the clusterings differ a great deal. Purity ranges over ten points and NMI over twelve. Many quite different partitions of the collection have nearly the same RSS, and the starting point decides which one is found.

The standard remedy is **restarts**: run K-means several times and keep the result with the lowest RSS. This is sound, since RSS is the quantity K-means is trying to minimize and the only one available when there are no labels. It does not guarantee the clustering a person would prefer. Of the ten random runs, the one with the lowest RSS had purity 0.788, good but not the best of the ten.

## k-means++

Random starting points can fall close together, in one dense region, leaving other regions without a centroid. **k-means++** (Arthur and Vassilvitskii, 2007) spreads them out. It picks the first centroid at random. Each later centroid is chosen at random with probability proportional to its squared distance from the nearest centroid already chosen, so points far from all existing centroids are likely to be picked. Arthur and Vassilvitskii proved that the expected RSS of this initialization alone is within a factor of $O(\log K)$ of the optimum, a guarantee random initialization lacks.

The same ten runs with k-means++ seeding:

| Measure | Lowest of 10 runs | Highest of 10 runs |
|---|---|---|
| RSS | 6,528.7 | 6,582.7 |
| Purity | 0.713 | 0.839 |
| NMI | 0.352 | 0.586 |
| Rand index | 0.652 | 0.778 |
| Iterations to converge | 15 | 54 |

k-means++ found a slightly lower RSS, both at best and at worst, and needed at most 54 iterations against 69. Its range of purity and NMI was, if anything, wider. Its lowest-RSS run had purity 0.745, NMI 0.382, and RI 0.652, lower on all three than the lowest-RSS random run. k-means++ does what it promises, finding tighter clusters faster, but tighter clusters are not necessarily the ones that match the categories people chose.

## What K-means found

The lowest-RSS k-means++ clustering, as a contingency table of clusters against categories:

| Cluster | earn | acq | crude | trade | money-fx | interest |
|---|---|---|---|---|---|---|
| 1 | 412 | 2,070 | 94 | 0 | 2 | 3 |
| 2 | 515 | 0 | 0 | 0 | 0 | 0 |
| 3 | 836 | 0 | 0 | 0 | 0 | 0 |
| 4 | 863 | 1 | 0 | 0 | 0 | 0 |
| 5 | 513 | 0 | 0 | 0 | 0 | 0 |
| 6 | 779 | 221 | 279 | 326 | 305 | 268 |

K-means divided `earn` into four nearly pure clusters and put all of `trade`, nearly all of `money-fx` and `interest`, and three quarters of `crude` together in one. The highest-weighted terms of each centroid show why. The four `earn` clusters are dividend announcements (`qtly`, `div`, `payout`), results reporting a loss, and two kinds of results tables, one marked by `st` and `qtr` (from "1st qtr", once the digits are stripped) and one by `nine` and `mth` (nine-month figures). These are formulaic notices with distinctive vocabularies, which K-means separates easily. The mixed cluster's top terms are `rate`, `billion`, `bank`, `trade`, and `market`, the shared language of economic news.

From K-means's point of view, this is a good clustering. Here, splitting a large, internally varied category lowered RSS more than separating four small categories with overlapping vocabulary. The clusters are coherent. They are just not the categories the Reuters editors chose. This is the general difficulty of judging a clustering against labels, taken up in [[clustering-evaluation|evaluating clusterings]].

## Choosing K

K-means needs $K$ in advance, and RSS cannot choose it directly, because RSS always falls as $K$ grows. With $K = N$, every document is its own cluster and RSS is zero. The lowest RSS found in five k-means++ runs for each $K$:

| K | 2 | 3 | 4 | 5 | 6 | 8 | 10 | 12 | 15 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|
| RSS | 6,848 | 6,684 | 6,639 | 6,591 | 6,529 | 6,474 | 6,399 | 6,354 | 6,284 | 6,199 |

Two approaches are common (Manning, Raghavan, and Schütze, 2008, §16.4.1):

- **Look for a knee.** Plot RSS against $K$ and choose the point after which adding clusters helps much less. Here the largest drop is from two clusters to three. After that, RSS falls by roughly 15 to 60 per added cluster with no clear knee, and nothing in the curve points to six, the number of categories.
- **Penalize complexity.** Choose the $K$ that minimizes $\mathrm{RSS}(K) + \lambda K$, where the penalty $\lambda$ charges for each additional cluster. The Akaike information criterion gives one principled choice, $\lambda = 2M$ for $M$ dimensions. With $M = 3{,}000$ that penalty is 6,000 per cluster, far more than any drop in the table, so AIC would choose the smallest $K$ here. The general difficulty is that the answer depends on $\lambda$, which moves the choice of $K$ to a choice of $\lambda$.

In practice $K$ is often set by the application. A search result clustering interface has room for perhaps five to ten clusters, and a browsing hierarchy for a manageable number of branches at each level.

## Feature scaling

K-means uses Euclidean distance, which adds up squared differences in each feature. A feature measured in large units therefore outweighs one measured in small units, regardless of which matters more. TF-IDF vectors mostly avoid the problem. Every coordinate is a term weight in the same units, the differences in scale that IDF introduces are intended, and length normalization removes differences in document length. Clustering other kinds of objects, described by features in different units, usually requires **standardizing** each feature, subtracting its mean and dividing by its standard deviation, so that each has the same spread.

The [[goodreads-reviewer-clustering|Goodreads reviewer clustering]] shows what happens otherwise. Its features were average review length, as recorded in the dataset (most likely in characters), with values in the thousands, and three features on scales of a few units to about ten. Length accounted for more than 99.99 percent of the distances, and the clusters became bands of review length.

## Spherical K-means

For text, what matters is usually the direction of a document vector, not its length. Standard K-means on unit vectors produces centroids that are shorter than unit length, since the mean of unit vectors pointing in different directions is shorter than any of them. **Spherical K-means** (Dhillon and Modha, 2001) normalizes each centroid back to unit length after the update step and assigns documents by cosine similarity to the centroids. It maximizes the total cosine similarity between documents and their centroids. Standard K-means on unit vectors assigns a document by its Euclidean distance to centroids of varying length, which is not the same as assigning by cosine, so the two can produce different clusterings.

## Summary

- Run K-means several times and keep the lowest RSS, but expect clusterings with similar RSS to differ substantially.
- k-means++ seeding gives slightly tighter clusters at almost no cost, and is the default in widely used libraries such as scikit-learn.
- RSS always decreases with $K$, so $K$ must come from a knee, a penalty, or the application.
- Put features on comparable scales before clustering, or the largest one will decide the result.
- K-means minimizes RSS, and on real collections that can mean splitting large categories and merging small ones.

The experiment script is `tools/experiments/clustering/reuters_kmeans.py` in the site repository.

## References

- Arthur, D., and Vassilvitskii, S. (2007). k-means++: The advantages of careful seeding. In *Proceedings of the Eighteenth Annual ACM-SIAM Symposium on Discrete Algorithms (SODA)*, 1027–1035.
- Dhillon, I. S., and Modha, D. S. (2001). Concept decompositions for large sparse text data using clustering. *Machine Learning*, 42(1–2), 143–175.
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 16.4. Cambridge University Press.
