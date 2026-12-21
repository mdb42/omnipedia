---
title: Evaluating Clusterings
summary: How to judge a clustering, and why each measure answers a narrower question than whether it is good. Internal criteria, with the silhouette worked on six points; the external measures purity, normalized mutual information (its bounds proved), homogeneity, completeness and the V-measure (proved equal to NMI at β = 1), the Rand index and the F measure, each computed on the seventeen-document example of Manning, Raghavan and Schütze and on its two degenerate clusterings; one Reuters clustering with purity 0.744 and NMI 0.382; worked problems on copying every document, subdividing a perfect clustering, and exchanging clusters with classes. Chance-corrected measures have their own article.
tags: information retrieval, clustering, evaluation
parent: text-clustering
---

External measures compare a clustering with classes chosen by people, and each answers a narrower question than whether it is good. On the seventeen documents of Manning, Raghavan and Schütze (2008, §16.3), purity is 0.706, normalized mutual information (NMI) 0.365, the Rand index 0.676, $F_1$ 0.476 and $F_5$ 0.456. Purity and mutual information peak at one document per cluster. NMI, proved here to equal the V-measure with $\beta = 1$, reduces that reward without removing it: the seventeen singletons score 0.543 against 0.365, and tie on the Rand index. The internal silhouette ranks two k-means clusterings of six points as RSS does (0.614 against 0.425), but not every pair. On 7,487 Reuters stories, one k-means clustering had purity 0.744 but NMI 0.382. Limits: the classes are assumed right; the examples are small.

K-means was run ten times, each from a different k-means++ start, on 7,487 Reuters news stories in six categories. The run with the lowest residual sum of squares put 74.4 percent of the stories in a cluster whose majority category is their own. By normalized mutual information, the same clustering scored 0.38 out of 1. Neither number says whether it is a good clustering, because they answer different questions. Purity asks whether each cluster is dominated by one category, and most of these are. NMI asks how much a story's cluster tells about its category, and here it tells little. Both are true of the same six clusters.

A classifier can be checked against the right answers. A clustering, by definition, has none: it was asked to find groups that no one specified. Judging one therefore means deciding what "good" should mean, and the main choices give different answers. A **clustering evaluation measure** turns one of those choices into a number. Internal measures judge the clustering's own geometry. External measures compare it with classes chosen by people, and they differ in what they count as agreement: documents that share their cluster's majority class, information about the class, or pairs of documents put together or kept apart correctly.

This page assumes [[k-means|The k-means Algorithm]], whose six points and residual sum of squares (RSS) it reuses, [[precision-and-recall|Precision, Recall, and the F Measure]] and [[entropy|Entropy]]. It is the home of purity, normalized mutual information, homogeneity, completeness and the V-measure, the Rand index and the F measure as measures of a clustering, and of the silhouette. [[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]] is the home of the adjusted Rand index and adjusted mutual information. The page follows Manning, Raghavan and Schütze (2008, §16.3) and Rosenberg and Hirschberg (2007, §2). Every number for the seventeen documents, their copies and the six points is computed and asserted by `tools/experiments/clustering/eval_worked.py` in the site's repository, and the main measures of the example and its degenerate clusterings also by `textbook_eval.py`, beside it; the Reuters numbers come from `reuters_kmeans.py` and `reuters_labels.py` in the same directory. Entropies are in nats, and values are rounded as printed.

## Internal and external criteria

An **internal criterion** scores a clustering by its own geometry: how similar documents are within clusters and how dissimilar across them. The residual sum of squares that [[k-means|k-means]] minimizes is one. Internal criteria need no labels, but, as Manning, Raghavan and Schütze (2008, §16.3) put it, "good scores on an internal criterion do not necessarily translate into good effectiveness in an application." A clustering can be tight and well separated along a distinction no one cares about. A comparison of algorithms by an internal criterion also tilts toward the algorithm that optimizes it: k-means minimizes RSS, so judging another method by RSS judges it on k-means's terms.

An **external criterion** compares the clustering with a set of classes chosen by people, such as the categories of a labeled collection, which Manning, Raghavan and Schütze (2008, §16.3) call a gold standard and use as a surrogate for the judgments of users. This measures what usually matters, whether the clusters correspond to distinctions people make. But it needs labels, and it assumes that the given classes are the right answer. On Reuters, [[k-means-in-practice|K-means in Practice]] finds coherent groups, such as dividend notices and loss reports, that are not the editors' categories.

The most direct option is to measure the clustering's effect on a task, such as the time users take to find an answer when search results are clustered. Manning, Raghavan and Schütze (2008, §16.3) call this "the most direct evaluation", and expensive, "especially if large user studies are necessary".

An external measure uses only the grouping given by the classes, not their names (Manning, Raghavan and Schütze, 2008, §16.3): it compares two partitions of the same documents. Most of this page is about external measures. The next section works one internal measure.

## The silhouette

RSS cannot compare clusterings with different numbers of clusters, because splitting one document off from a cluster never raises it. The document split off then costs nothing, and the rest are measured from their own mean, which minimizes their sum of squares, as [[k-means|The k-means Algorithm]] proves. With every document its own centroid, RSS is 0. The **silhouette** (Rousseeuw, 1987) is an internal measure that does not improve automatically as clusters are split: with every document alone in its cluster, every document's silhouette is 0 by the convention below, and so is their mean. Its idea in one sentence: for each document, compare how far it is from the rest of its own cluster with how far it is from the nearest other cluster.

Take a document $i$ in a cluster that has at least one other member, and a distance between documents. Define

- $a(i)$, the mean distance from $i$ to the other members of its own cluster;
- $b(i)$, the smallest value, over the other clusters, of the mean distance from $i$ to the members of that cluster.

The silhouette of the document is

$$s(i) = \frac{b(i) - a(i)}{\max\{a(i),\, b(i)\}}.$$

A document alone in its cluster has no $a(i)$, and it is given $s(i) = 0$ by convention (Batool and Hennig, 2020, Definition 2.1). Since $a(i)$ and $b(i)$ are not negative, their difference is at most the larger of them in absolute value, so $-1 \le s(i) \le 1$. A value near 1 means the document is much nearer its own cluster than any other. A negative value means that it is, on average, nearer the members of some other cluster than those of its own.

The mean of $s(i)$ over all documents scores the whole clustering: the average silhouette width, which Rousseeuw (1987) introduced with the silhouette (Batool and Hennig, 2020, §2), and which scikit-learn computes as `silhouette_score`. Kaufman and Rousseeuw (1990) suggest it for choosing the number of clusters of a partitioning around medoids, by taking the number that makes it largest, and it is widely used that way; Batool and Hennig (2020, §1) note that this use rests on "a far from comprehensive evaluation and theoretical basis".

**The six points.** The worked example of [[k-means|The k-means Algorithm]] has six points: $A = (1, 1)$, $B = (1.5, 2)$, $C = (3, 4)$, $D = (5, 7)$, $E = (3.5, 5)$ and $F = (4.5, 5)$. That article found two clusterings at which k-means stops: $\{A, B\}, \{C, D, E, F\}$ with RSS 7.875, the optimum, and $\{A, B, C\}, \{D, E, F\}$ with RSS 10.67. We use Euclidean distance (not squared), rounded to three decimals.

In the first clustering, $A$ has one companion, so $a(A)$ is the distance from $A$ to $B$, $\sqrt{0.5^2 + 1^2} = 1.118$. Its distances to $C$, $D$, $E$ and $F$ are 3.606, 7.211, 4.717 and 5.315, with mean $b(A) = 5.212$. So $s(A) = (5.212 - 1.118)/5.212 = 0.785$.

Point $C$ shows what the silhouette adds to RSS. Its distances to $D$, $E$ and $F$ are 3.606, 1.118 and 1.803, with mean 2.175. Its distances to $A$ and $B$ are 3.606 and 2.5, with mean 3.053. In the first clustering $a(C) = 2.175$ and $b(C) = 3.053$, so $s(C) = (3.053 - 2.175)/3.053 = 0.287$. In the second clustering the two means exchange roles, and $s(C) = (2.175 - 3.053)/3.053 = -0.287$. Placed with $A$ and $B$, point $C$ is on average nearer the other cluster's members than its own.

The table gives $a$, $b$ and $s$ for every point in both clusterings:

| Point | $a$, first | $b$, first | $s$, first | $a$, second | $b$, second | $s$, second |
|---|---|---|---|---|---|---|
| $A$ | 1.118 | 5.212 | 0.785 | 2.362 | 5.748 | 0.589 |
| $B$ | 1.118 | 4.113 | 0.728 | 1.809 | 4.650 | 0.611 |
| $C$ | 2.175 | 3.053 | 0.287 | 3.053 | 2.175 | −0.287 |
| $D$ | 2.722 | 6.657 | 0.591 | 2.281 | 5.640 | 0.596 |
| $E$ | 1.539 | 4.161 | 0.630 | 1.750 | 3.147 | 0.444 |
| $F$ | 1.621 | 4.779 | 0.661 | 1.531 | 3.787 | 0.596 |
| **Mean** | | | 0.614 | | | 0.425 |

The mean silhouette is 0.614 for the first clustering and 0.425 for the second. On these six points it ranks the two clusterings as RSS does, and it also names the misplaced point, which RSS does not. That agreement holds for these two clusterings, not in general. The same six points give a pair on which the measures disagree. The clustering $\{A, B, E\}, \{C, D, F\}$ has RSS 19.0 and mean silhouette 0.180. The clustering $\{A\}, \{B, C, D, E, F\}$ has a higher RSS, 20.7, and also a higher mean silhouette, 0.215. RSS prefers the first and the silhouette the second.

The silhouette shares the limits of every internal criterion. It rewards compact, well-separated groups whether or not anyone cares about the distinction they draw. It also needs the distance between every pair of documents, so its cost grows with the square of the collection size. None of the site's Reuters clustering experiments was scored with it.

The Davies–Bouldin index (Davies and Bouldin, 1979) is another internal measure, of clusters around centroids. As scikit-learn 1.5.2 computes it, each cluster's scatter is the mean distance of its members from its centroid. For each pair of clusters, the sum of their scatters is divided by the distance between their centroids. Each cluster takes its largest such ratio over the other clusters, and the index is the mean of these, so lower is better, with 0 the minimum.

## The seventeen-document example

Manning, Raghavan and Schütze (2008, Figure 16.4) group seventeen documents from three classes, drawn as x, o and ◇, into three clusters:

{{figure: example.svg | The seventeen documents of the textbook example. Each circle is a cluster; the symbols are the classes. Notice that every cluster has a clear majority class, but each also holds documents from other classes.}}

As a **contingency table**, with one row per cluster, one column per class, and the totals on the margins:

| Cluster | x | o | ◇ | Cluster size |
|---|---|---|---|---|
| 1 | 5 | 1 | 0 | 6 |
| 2 | 1 | 4 | 1 | 6 |
| 3 | 2 | 0 | 3 | 5 |
| **Class size** | 8 | 5 | 4 | 17 |

Every external measure on this page is a function of this table alone. Write $n_{kj}$ for the entry in row $k$ and column $j$, $n_k$ for the size of cluster $k$, $n_j$ for the size of class $j$, and $N = 17$ for the total. Two degenerate clusterings of the same documents serve as checks throughout: the seventeen **singletons**, one document per cluster, and the **single cluster** that holds all seventeen.

## Purity

**Purity** assigns each cluster to its most frequent class and counts the fraction of documents that match their cluster's class:

$$\mathrm{purity}(\Omega, C) = \frac{1}{N} \sum_k \max_j \lvert \omega_k \cap c_j \rvert,$$

where $\Omega = \{\omega_1, \dots, \omega_K\}$ are the clusters and $C = \{c_1, \dots, c_J\}$ the classes. In the seventeen-document example the row maxima are 5, 4 and 3, so purity is $12/17 = 0.706$. It is the accuracy a classifier would have if it labeled every document with its cluster's majority class.

Purity is easy to read and has one serious flaw: it rewards many clusters. Splitting a cluster never lowers purity, because the majority count of the whole is at most the sum of the majority counts of the parts: $\max_j (a_j + b_j) \le \max_j a_j + \max_j b_j$. With one document per cluster, every cluster is pure, and purity is 1. Purity can only compare clusterings with the same number of clusters.

Purity also has a floor above 0 on any given collection. Manning, Raghavan and Schütze (2008, Table 16.2) give 0 as the lower bound, a bound over all collections; for a given collection the floor is higher. Each row's maximum is at least that row's entry in any fixed column, so the sum of the row maxima is at least the size of any class. Purity is therefore at least the share of the largest class. In the example that is $8/17 = 0.471$, and the single cluster attains it.

## Normalized mutual information

Purity looks only at each cluster's majority. **Mutual information** uses the whole contingency table to measure how much a document's cluster reveals about its class:

$$I(\Omega; C) = \sum_k \sum_j \frac{n_{kj}}{N} \log \frac{N\, n_{kj}}{n_k\, n_j}.$$

Each term compares how often cluster $k$ and class $j$ occur together, $n_{kj}/N$, with how often they would if clusters and classes were independent, $(n_k/N)(n_j/N)$. Where they co-occur more than independence predicts, the logarithm is positive. It is the quantity that [[feature-selection|Feature Selection]] computes between terms and classes; here it is measured between clusters and classes. [[mutual-information|Mutual Information]] is its home.

In the seventeen-document example, with natural logarithms and rounded to four decimals, the seven nonzero cells contribute:

| Cell | $n_{kj}/N$ | $\log \dfrac{N n_{kj}}{n_k n_j}$ | Term |
|---|---|---|---|
| cluster 1, x | 5/17 | ln(85/48) = 0.5715 | 0.1681 |
| cluster 1, o | 1/17 | ln(17/30) = −0.5680 | −0.0334 |
| cluster 2, x | 1/17 | ln(17/48) = −1.0380 | −0.0611 |
| cluster 2, o | 4/17 | ln(68/30) = 0.8183 | 0.1925 |
| cluster 2, ◇ | 1/17 | ln(17/24) = −0.3448 | −0.0203 |
| cluster 3, x | 2/17 | ln(34/40) = −0.1625 | −0.0191 |
| cluster 3, ◇ | 3/17 | ln(51/20) = 0.9361 | 0.1652 |

The majority cells add information and the stray documents subtract a little, for a total of $I = 0.3919$ nats.

**Mutual information as a drop in entropy.** $I$ is never negative, and it is at most the entropy of the classes and at most the entropy of the clusters. The proof rewrites it: $I$ is the uncertainty about a document's class, minus the uncertainty that remains once its cluster is known. The **entropy** of the classes measures the first, and the **conditional entropy** of the classes given the clusters measures the second:

$$H(C) = -\sum_j \frac{n_j}{N} \log \frac{n_j}{N}, \qquad H(C \mid \Omega) = -\sum_k \sum_j \frac{n_{kj}}{N} \log \frac{n_{kj}}{n_k}.$$

Empty cells contribute nothing to either sum. Split the logarithm in the definition of $I$ as $\log \frac{N n_{kj}}{n_k n_j} = \log \frac{n_{kj}}{n_k} - \log \frac{n_j}{N}$. Then

$$I(\Omega; C) = \sum_k \sum_j \frac{n_{kj}}{N} \log \frac{n_{kj}}{n_k} - \sum_j \Big( \sum_k \frac{n_{kj}}{N} \Big) \log \frac{n_j}{N} = -H(C \mid \Omega) + H(C),$$

because the entries of column $j$ add up to $n_j$. Every term of $H(C \mid \Omega)$ is zero or positive, since $n_{kj} \le n_k$ makes each logarithm zero or negative. So

$$I(\Omega; C) = H(C) - H(C \mid \Omega) \le H(C).$$

Splitting the logarithm the other way, as $\log \frac{n_{kj}}{n_j} - \log \frac{n_k}{N}$, and using the fact that the entries of row $k$ add up to $n_k$, gives the mirror image:

$$I(\Omega; C) = H(\Omega) - H(\Omega \mid C) \le H(\Omega), \qquad H(\Omega) = -\sum_k \frac{n_k}{N} \log \frac{n_k}{N}, \quad H(\Omega \mid C) = -\sum_k \sum_j \frac{n_{kj}}{N} \log \frac{n_{kj}}{n_j},$$

where $H(\Omega \mid C) \ge 0$ because $n_{kj} \le n_j$.

$I$ is also never negative. The inequality $\log x \le x - 1$ holds for every $x > 0$, with equality only at $x = 1$. Apply it to each nonempty cell with $x = n_k n_j / (N n_{kj})$:

$$-I(\Omega; C) = \sum_{n_{kj} > 0} \frac{n_{kj}}{N} \log \frac{n_k n_j}{N n_{kj}} \le \sum_{n_{kj} > 0} \Big( \frac{n_k n_j}{N^2} - \frac{n_{kj}}{N} \Big) \le \sum_k \sum_j \frac{n_k n_j}{N^2} - 1 = 0.$$

The last step adds the empty cells' terms $n_k n_j / N^2$ and uses $\sum_k n_k = \sum_j n_j = N$. Both inequalities are equalities exactly when every cell has $n_{kj} = n_k n_j / N$, the count that independence predicts. So $I = 0$ exactly when the clusters carry no information about the classes.

The entropies in the example are

$$H(\Omega) = -2 \cdot \tfrac{6}{17} \ln \tfrac{6}{17} - \tfrac{5}{17} \ln \tfrac{5}{17} = 1.0951, \qquad H(C) = -\tfrac{8}{17} \ln \tfrac{8}{17} - \tfrac{5}{17} \ln \tfrac{5}{17} - \tfrac{4}{17} \ln \tfrac{4}{17} = 1.0551.$$

The conditional entropies are $H(C \mid \Omega) = 0.6632$ and $H(\Omega \mid C) = 0.7031$, and indeed $1.0551 - 0.6632 = 1.0951 - 0.7031 = 0.3919$ (the second difference is 0.3920 from the rounded figures). Knowing the cluster removes 0.3919 of the 1.0551 nats of uncertainty about the class.

**Singletons maximize it.** Like purity, mutual information reaches its maximum with one document per cluster. Each singleton cluster lies inside one class, so its one nonempty cell has $n_{kj} = n_k = 1$ and contributes $\log 1 = 0$ to $H(C \mid \Omega)$. Hence $H(C \mid \Omega) = 0$ and $I = H(C)$, the upper bound proved above. Knowing a document's singleton cluster tells everything about its class. The same holds for any clustering in which every cluster lies inside one class. [[mutual-information|Mutual Information]] proves the general statements behind this section, and that merging clusters can never raise the mutual information with the classes (its data processing inequality); [[entropy|Entropy]] is the home of entropy and conditional entropy.

**Normalized mutual information** divides by the average entropy of the clusters and the classes (Manning, Raghavan and Schütze, 2008, equation 16.2):

$$\mathrm{NMI}(\Omega, C) = \frac{I(\Omega; C)}{[H(\Omega) + H(C)]/2}.$$

In the seventeen-document example NMI is $0.3919 / 1.0751 = 0.365$, the 0.36 of Manning, Raghavan and Schütze (2008, Table 16.2). The base of the logarithm cancels in the ratio.

**Splitting a cluster never lowers $H(\Omega)$.** If a cluster of $n$ documents is split into parts of $a$ and $b$, its term $-\frac{n}{N}\log\frac{n}{N}$ is replaced by $-\frac{a}{N}\log\frac{a}{N} - \frac{b}{N}\log\frac{b}{N}$, which is larger by $\frac{n}{N}\big[-\frac{a}{n}\log\frac{a}{n} - \frac{b}{n}\log\frac{b}{n}\big] \ge 0$. Every clustering can be split step by step into singletons, so the singletons have the largest entropy. For them each of the $N$ clusters has $n_k/N = 1/N$, so $H(\Omega) = -N \cdot \frac{1}{N} \log \frac{1}{N} = \log N$. The entropy need not grow with the *number* of clusters: three clusters of 15, 1 and 1 documents have entropy 0.444, lower than the 0.691 of two clusters of 9 and 8. So the denominator penalizes fragmentation, not the count of clusters as such.

**Example (the normalization does not remove the reward).** Manning, Raghavan and Schütze (2008, §16.3) write that $H(\Omega)$ reaches its maximum $\log N$ at one document per cluster, "which ensures that NMI is low for $K = N$", and conclude: "Because NMI is normalized, we can use it to compare clusterings with different numbers of clusters." On the seventeen documents the singletons have $I = H(C) = 1.0551$ and $H(\Omega) = \log 17 = 2.8332$, so their NMI is $2 \times 1.0551 / (1.0551 + 2.8332) = 0.543$. That is above the 0.365 of the three-cluster clustering, although the singletons group nothing. In general the singletons score $2H(C)/[H(C) + \log N]$, which is low only when $\log N$ is large against $H(C)$. The normalization lowers the reward for fragmentation; it does not remove it.

**NMI lies between 0 and 1.** It is 0 exactly when $I = 0$, that is, when the clusters carry no information about the classes. For the upper end, $I \le H(\Omega)$ and $I \le H(C)$ were proved above. A number that is at most each of two others is at most their mean, so $I \le [H(\Omega) + H(C)]/2$ and NMI is at most 1. Manning, Raghavan and Schütze (2008, §16.3) call this average "a tight upper bound" and leave the proof as their Exercise 16.8; the two lines above are that proof. NMI equals 1 exactly when $I = H(\Omega) = H(C)$, that is, when both conditional entropies are 0. $H(C \mid \Omega) = 0$ means every cluster lies inside one class, and $H(\Omega \mid C) = 0$ means every class lies inside one cluster. Together they say that the clusters are the classes. (NMI is undefined in the one case where both entropies are 0, a single cluster and a single class.)

Other normalizations are also used. Strehl and Ghosh (2002, §2.2, equation 2) divide by the geometric mean of the two entropies, $\sqrt{H(\Omega) H(C)}$, preferring it "because of the analogy with a normalized inner product in Hilbert space". So NMI values from different sources are not always comparable. In the seventeen-document example the two normalizations agree to three decimals.

## Homogeneity, completeness and the V-measure

NMI is one number, and a clustering can fall short of the classes in two different ways. Its clusters can mix classes, or its classes can be spread over several clusters. Rosenberg and Hirschberg (2007, §2) score the two separately, using the two conditional entropies $H(C \mid \Omega)$ and $H(\Omega \mid C)$ of mutual information's decomposition.

**Homogeneity** is the fraction of the class uncertainty that the clusters remove:

$$h = 1 - \frac{H(C \mid \Omega)}{H(C)} = \frac{I(\Omega; C)}{H(C)}.$$

It is 1 exactly when every cluster lies inside one class. **Completeness** exchanges the roles:

$$c = 1 - \frac{H(\Omega \mid C)}{H(\Omega)} = \frac{I(\Omega; C)}{H(\Omega)},$$

and it is 1 exactly when every class lies inside one cluster. The second form of each follows from $I = H(C) - H(C \mid \Omega) = H(\Omega) - H(\Omega \mid C)$. By the bounds $0 \le I \le H(C)$ and $I \le H(\Omega)$, both lie between 0 and 1. Two conventions of Rosenberg and Hirschberg (2007, §2) cover the cases where a denominator is 0: $h = 1$ when there is a single class, and $c = 1$ when there is a single cluster.

The **V-measure** is their weighted harmonic mean (Rosenberg and Hirschberg, 2007, §2),

$$V_\beta = \frac{(1 + \beta)\, h\, c}{\beta h + c},$$

where $\beta > 1$ weights completeness more and $\beta < 1$ weights homogeneity more.

**The V-measure with $\beta = 1$ is NMI as defined above.** Substitute $h = I/H(C)$ and $c = I/H(\Omega)$, assuming neither entropy is 0, and multiply the numerator and denominator by $H(\Omega) H(C) / I$:

$$V_\beta = \frac{(1 + \beta)\, I^2 / [H(C) H(\Omega)]}{\beta I / H(C) + I / H(\Omega)} = \frac{(1 + \beta)\, I}{\beta H(\Omega) + H(C)}, \qquad V_1 = \frac{2I}{H(\Omega) + H(C)} = \mathrm{NMI}(\Omega, C).$$

So $V_1$ is exactly NMI normalized by the arithmetic mean of the entropies, the normalization of Manning, Raghavan and Schütze (2008, §16.3) and of this page. It is not the NMI of Strehl and Ghosh: dividing by the geometric mean gives $I / \sqrt{H(\Omega) H(C)} = \sqrt{h c}$, the geometric mean of homogeneity and completeness, not their harmonic mean.

In the seventeen-document example, $h = 0.3919/1.0551 = 0.3715$ and $c = 0.3919/1.0951 = 0.3579$, and $V_1 = 2 \times 0.3715 \times 0.3579 / (0.3715 + 0.3579) = 0.365$, the NMI. The clustering falls short about equally in both directions.

**Example (the two degenerate clusterings).** One document per cluster is perfectly homogeneous and far from complete; one cluster for everything is the reverse. For the seventeen singletons, $h = 1$ and $c = H(C)/\log N = 1.0551/2.8332 = 0.3724$, so $V_1 = 2c/(1 + c) = 0.7448/1.3724 = 0.543$, the singletons' NMI. For the single cluster, $I = 0$ gives $h = 0$; $c = 1$ by the convention, and $V_1 = 0$. The pair $(h, c)$ says which way a clustering falls short. NMI alone does not.

Rosenberg and Hirschberg (2007, §2) say that the measures can be compared across clusterings "regardless of the number of data points (n-invariance), the number of classes or the number of clusters." Two results on this page bound that claim. Copying every document the same number of times leaves $h$, $c$ and $V$ unchanged (Worked problem 1). But the singletons' completeness, $H(C)/\log N$, falls as the collection grows with the same class proportions, so the score of the same kind of clustering depends on $N$.

The V-measure is the score reported for clustering tasks in the Massive Text Embedding Benchmark (MTEB) for embedding models. There a mini-batch k-means with batch size 32, and with $K$ equal to the number of labels, is trained on the embedded texts and scored against their labels (Muennighoff, Tazi, Magne and Reimers, 2023, §3.2). [[evaluating-embedding-models|Evaluating Embedding Models]] describes the benchmark and what its scores do not measure.

## The Rand index

The **Rand index** (Rand, 1971) looks at pairs of documents instead of documents. It treats clustering as a series of decisions, one for each of the $\binom{N}{2}$ pairs: each pair is either put in the same cluster or not, and either belongs to the same class or not. These are the four cells that [[classification-evaluation|Evaluating Classifiers]] uses, with pairs of documents in place of documents (Manning, Raghavan and Schütze, 2008, §16.3):

| | Same class | Different classes |
|---|---|---|
| Same cluster | true positive (TP) | false positive (FP) |
| Different clusters | false negative (FN) | true negative (TN) |

The Rand index is the fraction of pair decisions that are correct:

$$\mathrm{RI} = \frac{TP + TN}{TP + FP + FN + TN}.$$

The four counts come from the contingency table by counting pairs, $\binom{n}{2} = n(n-1)/2$ for a group of $n$. For the seventeen-document example:

1. **All pairs.** The 17 documents form $\binom{17}{2} = 136$ pairs.
2. **Same cluster** (TP + FP): pairs inside a row's total, $\binom{6}{2} + \binom{6}{2} + \binom{5}{2} = 15 + 15 + 10 = 40$.
3. **Same cluster and same class** (TP): pairs inside a single cell, $\binom{5}{2} + \binom{4}{2} + \binom{3}{2} + \binom{2}{2} = 10 + 6 + 3 + 1 = 20$. Cells of 1 contribute no pairs. So FP $= 40 - 20 = 20$.
4. **Same class** (TP + FN): pairs inside a column's total, $\binom{8}{2} + \binom{5}{2} + \binom{4}{2} = 28 + 10 + 6 = 44$. So FN $= 44 - 20 = 24$.
5. **The rest** are true negatives: TN $= 136 - 20 - 20 - 24 = 72$.

The Rand index is $(20 + 72)/136 = 0.676$.

Most pairs in a collection with several classes belong to different classes, so true negatives dominate, and the Rand index tends to be high even for poor clusterings. In the example, 92 of the 136 pairs are of different classes.

**Example (the singletons tie the clustering).** The seventeen singletons put no pair together, so TP = FP = 0, the 44 same-class pairs are false negatives, and the 92 other pairs are true negatives. Their Rand index is $92/136 = 0.676$, the same as the three-cluster clustering's. The Rand index cannot tell this clustering from no clustering at all.

**Example (all seventeen documents in one cluster).** Every pair is now a same-cluster pair. All 44 same-class pairs become true positives and the other 92 false positives, with no negatives at all: TP = 44, FP = 92, FN = TN = 0. The Rand index is $44/136 = 0.324$. Lumping loses the 72 true negatives that carried most of the clustering's score.

## The F measure

The Rand index weighs the two kinds of pair error equally. When one matters more than the other, the pair counts also give [[precision-and-recall|precision and recall]]:

- $P = TP/(TP + FP)$, the fraction of same-cluster pairs that are same-class;
- $R = TP/(TP + FN)$, the fraction of same-class pairs that were put together.

The general form $F_\beta = (\beta^2 + 1)PR/(\beta^2 P + R)$, with $\beta > 1$ weighting recall more heavily, is explained in [[precision-and-recall|Precision, Recall, and the F Measure]]. Here a large $\beta$ penalizes false negatives, separating documents of the same class, more than false positives, grouping documents of different classes; Manning, Raghavan and Schütze (2008, §16.3) note that separating similar documents "is sometimes worse". Substituting $P$ and $R$ and clearing fractions gives a form in the counts alone:

$$F_\beta = \frac{(\beta^2 + 1)\, TP}{(\beta^2 + 1)\, TP + \beta^2\, FN + FP}.$$

In the seventeen-document example, $P = 20/40 = 0.5$ and $R = 20/44 = 0.455$. So $F_1 = 40/(40 + 24 + 20) = 0.476$ and $F_5 = 520/(520 + 600 + 20) = 0.456$, which Manning, Raghavan and Schütze (2008, §16.3) give as 0.48 and 0.456.

The weight changes which degenerate clustering does well. The seventeen singletons have no true positives, so every $F_\beta$ is 0. The single cluster has recall 1 and precision $44/136$; its $F_1$ is $88/(88 + 92) = 0.489$, and its $F_5$ is $1144/(1144 + 92) = 0.926$, about twice the three-cluster clustering's. A large $\beta$ rewards fewer clusters, and in this example even $F_1$ scores the single cluster slightly above the three clusters, 0.489 to 0.476.

## Correcting for chance

The Rand index and mutual information both give credit for agreement that would happen by chance. The **adjusted Rand index** (ARI) and **adjusted mutual information** (AMI) subtract what a random clustering with the same cluster sizes would score. Their expected value is 0 for such a clustering, and they are 1 when the clusters are the classes; both degenerate clusterings of the seventeen documents score 0 on both. For the three-cluster clustering the ARI is 0.243 and the AMI is 0.260. [[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]] derives both, and shows what every measure on this page makes of singletons, of a single cluster and of random clusterings.

## The measures side by side

Each measure counts a different kind of agreement, and the two degenerate clusterings show what each one rewards. The table gives every measure for the seventeen documents, rounded as in the sections above:

| Measure | Range | Three clusters | Seventeen singletons | One cluster |
|---|---|---|---|---|
| Purity | largest class share to 1 | 0.706 | 1 | 0.471 |
| NMI ($V_1$) | 0 to 1 | 0.365 | 0.543 | 0 |
| Homogeneity | 0 to 1 | 0.3715 | 1 | 0 |
| Completeness | 0 to 1 | 0.3579 | 0.3724 | 1 |
| Rand index | 0 to 1 | 0.676 | 0.676 | 0.324 |
| $F_1$ | 0 to 1 | 0.476 | 0 | 0.489 |
| $F_5$ | 0 to 1 | 0.456 | 0 | 0.926 |
| ARI | expected 0 by chance, at most 1 | 0.243 | 0 | 0 |
| AMI | expected 0 by chance, at most 1 | 0.260 | 0 | 0 |

Purity, NMI and homogeneity score the singletons above the three clusters, the Rand index scores them the same, and $F_5$ scores the single cluster about twice as high. Only the chance-corrected measures put the three-cluster clustering above both degenerate ones.

## Purity and NMI on Reuters

The Reuters collection behind the opening case is 7,487 news stories with exactly one of six categories, from Reuters-21578 as distributed with NLTK (library version 3.10.4), clustered with $K = 6$ on TF-IDF vectors as [[k-means-in-practice|K-means in Practice]] describes. Ten k-means runs from random starting centroids gave purity from 0.703 to 0.803, NMI from 0.372 to 0.496, and Rand index from 0.659 to 0.721.

The lowest-RSS clustering of ten runs seeded with k-means++ is the one of the opening. As a contingency table of clusters against categories ([[k-means-in-practice|K-means in Practice]]):

| Cluster | earn | acq | crude | trade | money-fx | interest |
|---|---|---|---|---|---|---|
| 1 | 413 | 2,069 | 94 | 0 | 2 | 3 |
| 2 | 515 | 0 | 0 | 0 | 0 | 0 |
| 3 | 835 | 0 | 0 | 0 | 0 | 0 |
| 4 | 866 | 1 | 0 | 0 | 0 | 0 |
| 5 | 512 | 0 | 0 | 0 | 0 | 0 |
| 6 | 777 | 222 | 279 | 326 | 305 | 268 |

K-means split the large `earn` category into four nearly pure clusters and put all of `trade`, nearly all of `money-fx` and `interest`, and three quarters of `crude` into cluster 6. Purity adds the row maxima, $2{,}069 + 515 + 835 + 866 + 512 + 777 = 5{,}574$, and divides by 7,487 to get 0.744. Cluster 6 counts as 777 correct documents, its `earn` majority, although it holds most of four other categories.

NMI is 0.382 for the same table. The site's reading of the gap, from the table and the definitions rather than from a computation that separates the causes: cluster 6 leaves most of the uncertainty about which of six categories its stories belong to, which raises $H(C \mid \Omega)$; and dividing `earn` among four nearly pure clusters (and the majority of a fifth) raises $H(\Omega)$, the denominator, without telling anything more about the category. Purity charges cluster 6 for its 1,400 stories outside `earn`, but not for how they spread over five categories, and it does not charge for the split of `earn` at all. So the two numbers of the opening do not conflict: purity says that most stories sit with their cluster's majority, and NMI says that the clusters reveal little about a story's category.

## Terms used on this page

- **Internal criterion**: a score computed from the clustering and the documents alone, such as RSS or the silhouette.
- **External criterion**: a score that compares the clustering with classes chosen by people.
- **Contingency table**: the counts $n_{kj}$ of documents in cluster $k$ and class $j$, with the cluster sizes $n_k$ and class sizes $n_j$ on the margins.
- **Silhouette** $s(i)$: $(b(i) - a(i))/\max\{a(i), b(i)\}$, from the mean distance $a(i)$ to the document's own cluster and the smallest mean distance $b(i)$ to another cluster; its mean over documents is the average silhouette width.
- **Purity**: the fraction of documents in their cluster's majority class.
- **Entropy** $H(C)$, $H(\Omega)$ and **conditional entropy** $H(C \mid \Omega)$, $H(\Omega \mid C)$: the uncertainty about a document's class or cluster, before and after the other is known.
- **Mutual information** $I(\Omega; C)$: $H(C) - H(C \mid \Omega)$, the information a document's cluster gives about its class.
- **Normalized mutual information** (NMI): $I(\Omega; C)$ divided by $[H(\Omega) + H(C)]/2$.
- **Homogeneity** $h$ and **completeness** $c$: $I/H(C)$ and $I/H(\Omega)$; **V-measure** $V_\beta$: their weighted harmonic mean.
- **True positive, false positive, false negative, true negative** (for pairs): a pair of documents in the same cluster and the same class, the same cluster and different classes, different clusters and the same class, and neither.
- **Rand index**: $(TP + TN)$ over all pairs; **F measure** $F_\beta$: the weighted harmonic mean of pair precision and pair recall.
- **Singletons**: the clustering with one document per cluster; **single cluster**: the clustering with every document in one.

## Worked problems

Each problem is adapted from an exercise of Manning, Raghavan and Schütze (2008), named in its heading, and solved in the site's own words. Problem 1 generalizes its exercise from two copies to any number and works three copies; Problems 2 and 3 add numerical cases of their own. The numbers are checked by `eval_worked.py`.

**Problem 1 (copying every document; adapted from Exercise 16.3).** Replace every document of the seventeen-document example by $m$ identical copies of itself, in the same class and the same cluster. (i) Is the set of $17m$ documents less difficult, equally difficult or more difficult to cluster than the 17? (ii) Which of purity, NMI, the Rand index and $F_5$ change? Work $m = 3$. (iii) Which measures are best suited to compare the quality of the two clusterings?

*Solution.* (i) Equally difficult. The $17m$ documents occupy the same 17 positions, $m$ at each. Every distance between positions is unchanged, and copies at one position are at the same distance from everything, so no distance-based rule has a reason to separate them. The task is the original one with every document counted $m$ times.

(ii) Every entry of the contingency table is multiplied by $m$, and so is $N$. For $m = 3$ the rows become 15, 3, 0; 3, 12, 3; and 6, 0, 9, with cluster sizes 18, 18 and 15 and class sizes 24, 15 and 12, for $N = 51$.

*Purity.* The row maxima are multiplied by $m$, and so is $N$, so purity is unchanged: $36/51 = 0.706$ for $m = 3$, as $12/17$.

*NMI.* Each term of the mutual information becomes $\frac{m n_{kj}}{mN} \log \frac{mN \cdot m n_{kj}}{m n_k \cdot m n_j}$. The factors of $m$ cancel inside and outside the logarithm, so every term is unchanged and $I = 0.3919$. The entropies depend only on the proportions $n_k/N$ and $n_j/N$, which are also unchanged. So NMI is still $0.365$, and so are $h$, $c$ and $V_1$.

*Pair counts.* Each pair of two different original documents becomes $m^2$ pairs of copies with the same status. Each original document also gives $\binom{m}{2}$ pairs of its own copies, all in the same cluster and the same class: new true positives. So

$$TP_m = m^2\, TP + N \binom{m}{2}, \qquad FP_m = m^2\, FP, \qquad FN_m = m^2\, FN, \qquad TN_m = m^2\, TN,$$

and the four add up to $\binom{mN}{2}$, as they must. With TP, FP, FN and TN equal to 20, 20, 24 and 72:

| $m$ | Pairs | TP | FP | FN | TN | Rand index | $P$ | $R$ | $F_5$ |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 136 | 20 | 20 | 24 | 72 | 0.676 | 0.5000 | 0.4545 | 0.456 |
| 2 | 561 | 97 | 80 | 96 | 288 | 0.686 | 0.5480 | 0.5026 | 0.504 |
| 3 | 1,275 | 231 | 180 | 216 | 648 | 0.689 | 0.5620 | 0.5168 | 0.518 |

For $m = 3$ the counts can be checked directly. Same-cluster pairs: $\binom{18}{2} + \binom{18}{2} + \binom{15}{2} = 153 + 153 + 105 = 411$. Pairs inside one cell: the cells 15, 12, 9 and 6 give $105 + 66 + 36 + 15 = 222$, and the three cells of 3 give three pairs each, so TP $= 231 = 9 \times 20 + 51$, and FP $= 411 - 231 = 180$. Same-class pairs: $\binom{24}{2} + \binom{15}{2} + \binom{12}{2} = 276 + 105 + 66 = 447$, so FN $= 447 - 231 = 216$, and TN $= 1{,}275 - 231 - 180 - 216 = 648$. The Rand index is $879/1{,}275 = 0.689$, and $F_5 = 26 \times 231/(26 \times 231 + 25 \times 216 + 180) = 6{,}006/11{,}586 = 0.518$. The row for $m = 2$ follows from the same formulas.

Purity and NMI stay the same. The Rand index and $F_5$ increase with $m$, and the increase is bounded. Divided by $m^2$, the true positives tend to $TP + N/2 = 28.5$ and the number of pairs to $136 + 8.5$, so the Rand index tends to $(28.5 + 72)/144.5 = 0.696$.

(iii) Purity and NMI. By (i) the clusterings are equally good, and of the four measures asked about, only these two say so. They depend on the table only through proportions. The pair-counting measures rise because of the copy pairs, which are true positives in every clustering that keeps the copies of a document together, so the rise reflects the copying, not the quality. The chance-adjusted measures change as well, and [[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]] says by how much and why.

**Problem 2 (subdividing a perfect clustering; adapted from Exercise 16.7).** Let $\Omega$ be a clustering whose clusters are exactly the classes $C$, and let $\Omega'$ be obtained by dividing some clusters of $\Omega$ into smaller ones. Show that $I(\Omega; C) = I(\Omega'; C)$, and find what the split does to NMI, purity and the Rand index on the seventeen documents.

*Solution.* Both mutual informations equal $H(C)$. By the decomposition $I = H(C) - H(C \mid \Omega)$, it is enough that $H(C \mid \Omega) = 0$, which holds whenever every cluster lies inside one class. For then each cluster $k$ has a single nonempty cell, with $n_{kj} = n_k$, and its term $-\frac{n_{kj}}{N} \log \frac{n_{kj}}{n_k}$ is 0. Every cluster of $\Omega$ is a class, so $I(\Omega; C) = H(C)$. Every cluster of $\Omega'$ is part of a cluster of $\Omega$, hence part of one class, so $I(\Omega'; C) = H(C)$ as well.

To see it in numbers, take the seventeen documents with their classes of 8, 5 and 4 as the clusters. Then $I = H(C) = 1.0551$ and NMI is 1. Now divide the x cluster into clusters of 5 and 3. The mutual information is still 1.0551, and purity is still 1. But $H(\Omega')$ rises from 1.0551 to 1.3664, so NMI falls to $1.0551 / \tfrac{1}{2}(1.3664 + 1.0551) = 0.871$. The split turns the $5 \times 3 = 15$ pairs between the two parts into false negatives, so the Rand index falls from 1 to $(29 + 92)/136 = 0.890$, and the ARI from 1 to 0.723. This is the reason for normalizing: mutual information, like purity, cannot tell a perfect clustering from a needlessly fine one.

**Problem 3 (exchanging clusters and classes; adapted from Exercise 16.9).** Mutual information is symmetric: exchanging the roles of clusters and classes leaves $I(\Omega; C)$ unchanged. Which of purity, the Rand index and the F measure are symmetric in the same sense?

*Solution.* The Rand index and $F_1$ are symmetric. Purity is not, and neither is $F_\beta$ for $\beta \ne 1$. Exchanging the roles turns the rows of the contingency table into its columns.

*Purity* takes the largest entry of each row; after the exchange it takes the largest entry of each column, a different quantity. With all seventeen documents in one cluster, purity is $8/17 = 0.471$. Exchange the roles: the three classes become three clusters, and the single cluster becomes a single class that contains everything. Every cluster is then pure, and purity is 1. (For the example's own table the two values happen to agree, because the column maxima are also 5, 4 and 3.)

*The Rand index.* A pair is a true positive if its documents share both a cluster and a class, and a true negative if they share neither. Both conditions treat clusters and classes alike, so TP and TN are unchanged. FP and FN exchange: in the example they become 24 and 20. The Rand index uses only $TP + TN$ and the total, so it is symmetric.

*The F measure.* Since FP and FN exchange, so do precision and recall. $F_1 = 2PR/(P + R)$ is unchanged by that. For $\beta \ne 1$, $F_\beta = (\beta^2 + 1)PR/(\beta^2 P + R)$ weights the two differently and changes unless $P = R$. In the example the exchange gives $P = 0.455$ and $R = 0.5$, and $F_5 = 26 \times 20/(26 \times 20 + 25 \times 20 + 24) = 0.498$ in place of 0.456.

Of the page's other measures, NMI, the ARI and the AMI are symmetric, because their formulas treat the rows and the columns alike. Homogeneity and completeness exchange with each other, so $V_1$ is symmetric and $V_\beta$ for $\beta \ne 1$ is not.

## What a measure counts decides what it rewards

Without a right answer, a clustering is judged against classes chosen by people, and each measure answers only the question its counting asks. Purity counts documents that share their cluster's majority, so splitting never hurts it and a mixed Reuters cluster still earned 777 correct documents. Mutual information counts what a cluster tells about a class, so singletons maximize it, and dividing by the entropies lowers that reward without removing it: the seventeen singletons outscore the three clusters, 0.543 to 0.365. The Rand index counts pairs, most of them of different classes, so the singletons tie the three clusters at 0.676, and copying documents raises it. Homogeneity and completeness say which way a clustering falls short, which NMI alone hides. The silhouette counts distances, so it needs no labels and, unlike RSS, gives singletons no credit, but it rewards any compact grouping, wanted or not. A clustering's score is a fact about the clustering and what the measure counts together; which measure to report depends on what the application must get right.

[[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]] derives the adjusted Rand index and adjusted mutual information, which subtract what chance would give, tests every measure on degenerate and random clusterings, and follows the measures on Reuters from 2 to 50 clusters. [[hierarchical-clustering|Hierarchical Clustering]] builds a tree of clusters in place of a fixed number and compares it with k-means on Reuters by these measures. [[evaluating-embedding-models|Evaluating Embedding Models]] shows where the V-measure is used today, to grade embedding models on clustering tasks. [[classification-evaluation|Evaluating Classifiers]] applies the same four cells to documents with known labels, where the right answers exist.

## References

- Batool, F., and Hennig, C. (2020). Clustering with the average silhouette width. arXiv:1910.11339v4.
- Davies, D. L., and Bouldin, D. W. (1979). A cluster separation measure. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, PAMI-1(2), 224–227. Cited from scikit-learn developers (2024).
- Kaufman, L., and Rousseeuw, P. J. (1990). *Finding Groups in Data: An Introduction to Cluster Analysis*. Wiley. Cited from Batool and Hennig (2020).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 16.3 and 16.6. Cambridge University Press. Figure, table, equation and exercise numbers follow the online edition (2009).
- Muennighoff, N., Tazi, N., Magne, L., and Reimers, N. (2023). MTEB: Massive text embedding benchmark. In *Proceedings of the 17th Conference of the European Chapter of the Association for Computational Linguistics*, 2014–2037.
- Rand, W. M. (1971). Objective criteria for the evaluation of clustering methods. *Journal of the American Statistical Association*, 66(336), 846–850. Cited from Manning, Raghavan, and Schütze (2008, §16.6).
- Rosenberg, A., and Hirschberg, J. (2007). V-measure: A conditional entropy-based external cluster evaluation measure. *Proceedings of the 2007 Joint Conference on Empirical Methods in Natural Language Processing and Computational Natural Language Learning (EMNLP-CoNLL)*, 410–420.
- Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. *Journal of Computational and Applied Mathematics*, 20, 53–65. Cited from Batool and Hennig (2020).
- scikit-learn developers (2024). *scikit-learn* 1.5.2, `sklearn/metrics/cluster/_unsupervised.py` (`silhouette_score`, `davies_bouldin_score`). Source code consulted 21 December 2026.
- Strehl, A., and Ghosh, J. (2002). Cluster ensembles: A knowledge reuse framework for combining multiple partitions. *Journal of Machine Learning Research*, 3, 583–617.
