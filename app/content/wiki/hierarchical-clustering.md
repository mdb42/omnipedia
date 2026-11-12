---
title: Hierarchical Clustering
summary: Building a tree of clusters by repeatedly merging the two most similar. The agglomerative algorithm traced by hand under single, complete, average, and centroid linkage, dendrograms and where to cut them, chaining, outliers and inversions, the priority-queue algorithm and its cost, and a comparison with k-means on Reuters news stories.
tags: information retrieval, clustering, hierarchical clustering, algorithms
topic: text-clustering
---

[[k-means|K-means]] split the Reuters stories into six flat clusters, because we asked for six. Many uses of clustering want a hierarchy instead: broad groups at the top for an overview, divided into narrower ones for a closer look. Browsing a collection works this way, and so do taxonomies of topics. The original Scatter/Gather system produced such levels on the fly, by reclustering the groups a user selected. Can a tree of clusters be built directly, without choosing $K$ at all, and how does it compare with k-means?

**Hierarchical clustering** builds that structure directly, as a tree of nested clusters, and does not need the number of clusters in advance.

Here is the route. First we state the bottom-up algorithm and the choice it depends on, the similarity between clusters. Then we trace it by hand on six points under four such choices and read the results as dendrograms. Next come cheap distance updates, inverted trees and chaining. Finally we count the cost and compare the methods with k-means on 600 Reuters stories. The article follows Manning, Raghavan, and Schütze (2008, chapter 17).

## Agglomerative clustering

The common approach is bottom-up, or **hierarchical agglomerative clustering** (HAC):

1. Start with every document in a cluster of its own.
2. Find the two most similar clusters and merge them.
3. Repeat until a single cluster contains everything.

Each merge is recorded, so the result is a binary tree with documents at the leaves and the whole collection at the root. $N$ documents take exactly $N - 1$ merges. Unlike k-means, HAC has no random starting point. Given the same documents and similarity measure, it always produces the same tree, apart from ties.

The opposite, top-down approach is **divisive clustering**: start with one cluster and repeatedly split one in two, for example with k-means using $K = 2$ (bisecting k-means). It is less common. Still, Steinbach, Karypis, and Kumar (2000) found bisecting k-means competitive with the best agglomerative methods on text, and it can be faster when only the top levels of the tree are needed.

## Similarity between clusters

Step 2 hides the real decision. It needs the similarity of two clusters, not only of two documents. The choice, called the **linkage**, decides what the algorithm finds. With document similarity measured by [[cosine-similarity|cosine similarity]]:

- **Single linkage** uses the similarity of the *most* similar pair, one document from each cluster. Two clusters are close if any of their members are close.
- **Complete linkage** uses the similarity of the *least* similar pair. Two clusters are close only if all their members are close.
- **Average linkage** uses the average similarity over all pairs with one document in each cluster. The textbook's group-average variant averages over all pairs in the merged cluster, including pairs within each original cluster.
- **Centroid linkage** uses the similarity of the two clusters' centroids. With dot-product similarity on unit vectors, the average over cross pairs equals the dot product of the two centroids (Manning, Raghavan, and Schütze, 2008, §17.4). So average linkage in this form and centroid linkage coincide. When centroids are compared by a distance instead, centroid linkage behaves differently, as the section on inversions below shows.

Everything here can be stated with distances instead of similarities, merging the two *closest* clusters. Single linkage then uses the smallest cross-pair distance, complete linkage the largest, and so on. The worked example uses distances, because points on a line make them easy to read.

## A worked example

How much can the linkage change the tree? Six points on a line show it. They sit at $a = 0$, $b = 1$, $c = 2.5$, $d = 4.5$, $e = 5.7$ and $f = 9.5$, with the distance between two points the difference of their positions. They form a loose chain from $a$ to $e$, with $f$ off on its own:

| | a | b | c | d | e | f |
|---|---|---|---|---|---|---|
| **a** | 0 | 1 | 2.5 | 4.5 | 5.7 | 9.5 |
| **b** | 1 | 0 | 1.5 | 3.5 | 4.7 | 8.5 |
| **c** | 2.5 | 1.5 | 0 | 2 | 3.2 | 7 |
| **d** | 4.5 | 3.5 | 2 | 0 | 1.2 | 5 |
| **e** | 5.7 | 4.7 | 3.2 | 1.2 | 0 | 3.8 |
| **f** | 9.5 | 8.5 | 7 | 5 | 3.8 | 0 |

**The first two merges** are the same for every linkage, because between single points all linkages agree: the smallest entry is $a$–$b$ at 1, then $d$–$e$ at 1.2.

**The third merge** joins $c$ to $\{a, b\}$ under every linkage, but at different heights, because the linkages measure the distance from $c$ to $\{a, b\}$ differently. The two cross distances are $c$–$b$ = 1.5 and $c$–$a$ = 2.5. Single linkage takes the smaller, 1.5; complete the larger, 2.5; average their mean, 2.0. In each case this is the smallest distance among the clusters left, $\{a, b\}$, $c$, $\{d, e\}$, $f$.

**Check your understanding.** Three clusters now remain: $\{a, b, c\}$, $\{d, e\}$ and $f$. Under complete linkage, which two merge next?

$\{d, e\}$ and $f$. Complete linkage scores $\{a, b, c\}$ against $\{d, e\}$ by their farthest pair, $a$–$e$ at 5.7. It scores $\{d, e\}$ against $f$ by $d$–$f$ at 5, which is smaller, so $f$ joins $\{d, e\}$.

**The fourth merge** is where the linkages disagree. The candidate distances for the three clusters $\{a, b, c\}$, $\{d, e\}$ and $f$ are:

| Pair | Cross distances | Single | Complete | Average |
|---|---|---|---|---|
| {a, b, c} and {d, e} | 4.5, 5.7, 3.5, 4.7, 2, 3.2 | **2** | 5.7 | **3.93** |
| {d, e} and f | 5, 3.8 | 3.8 | **5** | 4.4 |
| {a, b, c} and f | 9.5, 8.5, 7 | 7 | 9.5 | 8.33 |

Single linkage sees the close pair $c$–$d$ at distance 2 and joins the chain. Complete linkage sees that $a$ and $e$ are 5.7 apart, which would make $\{a, \dots, e\}$ a wide cluster, and prefers $\{d, e, f\}$, whose widest pair is 5. Average linkage, at $23.6 / 6 \approx 3.93$ against 4.4, sides with single linkage this time. The full sequence of merges, with the distance at which each happened (rounded to two decimals):

| Merge | Single link | Complete link | Average link |
|---|---|---|---|
| 1 | a + b at 1 | a + b at 1 | a + b at 1 |
| 2 | d + e at 1.2 | d + e at 1.2 | d + e at 1.2 |
| 3 | ab + c at 1.5 | ab + c at 2.5 | ab + c at 2 |
| 4 | abc + de at 2 | de + f at 5 | abc + de at 3.93 |
| 5 | abcde + f at 3.8 | abc + def at 9.5 | abcde + f at 6.76 |

Centroid linkage gives the same tree as average linkage here. On a line, the distance between two centroids equals the average cross distance whenever one cluster lies entirely to one side of the other. That is true at every merge of this example. In the plane the two differ.

## Dendrograms

The tree is drawn as a **dendrogram**, with documents along the bottom. Each merge is a horizontal line joining two branches, at a height given by the distance (or similarity) of the clusters merged. Merges of very similar clusters sit near the bottom; the last, least similar merges sit near the top.

{{figure: dendrograms.svg | The six points (top) and their dendrograms under three linkages. Each horizontal bar is a merge, drawn at the distance where it happened. Notice that the first two merges agree; then single link chains a to e together at heights 1.5 and 2, while complete link keeps {a, b, c} apart and pulls f into {d, e, f}. The dashed line cuts each tree into two clusters.}}

Notice also that in every tree each merge sits higher than the one before. Under single linkage the heights are 1, 1.2, 1.5, 2 and 3.8. Single, complete and average linkage always behave this way: merge heights never decrease. The textbook calls this property **monotonicity** (Manning, Raghavan, and Schütze, 2008, §17.1) and names centroid clustering as the only one of its four methods without it (§17.4); its group-average method averages over all pairs in the merged cluster. For the cross-pair average used here, monotonicity is a standard result, covered by Milligan's (1979) conditions on the distance-update rules of the next section. It is what lets a dendrogram be read as "clusters merged later are less alike". The section on inversions below shows a linkage that lacks it.

A flat clustering can be taken from the tree by **cutting** it:

- at a fixed similarity, keeping only merges above a threshold;
- at the number of clusters wanted, undoing the last $K - 1$ merges;
- at the largest gap between successive merge heights, where the next merge would join clusters much less similar than any merged before.

In the example, all three trees have their largest gap before the last merge: from 2 to 3.8 for single link, 5 to 9.5 for complete, and 3.93 to 6.76 for average. So the gap rule gives two clusters in each case: $\{a, b, c, d, e\}$ and $\{f\}$ for single and average linkage, $\{a, b, c\}$ and $\{d, e, f\}$ for complete.

**Check your understanding.** Cut the complete-link tree into three clusters instead of two, by undoing its last two merges. What are the three clusters?

$\{a, b, c\}$, $\{d, e\}$ and $\{f\}$. Undoing the last merge separates $\{a, b, c\}$ from $\{d, e, f\}$, and undoing the one before separates $f$ from $\{d, e\}$. The single-link and average-link trees give the same three clusters, although at two clusters they differ from the complete-link tree.

The tree holds every one of these clusterings at once, which is part of its appeal. A browsing interface can show the top levels and let users descend.

## Updating cluster distances

After a merge, HAC needs the distance from the new cluster $i \cup j$ to every other cluster $k$. Recomputing it from all document pairs would be slow, but each linkage has a rule that uses only the distances already known (sizes are written $n_i$, $n_j$):

| Linkage | Distance from $k$ to the merged cluster $i \cup j$ |
|---|---|
| Single | $\min(D_{ki}, D_{kj})$ |
| Complete | $\max(D_{ki}, D_{kj})$ |
| Average | $\dfrac{n_i D_{ki} + n_j D_{kj}}{n_i + n_j}$ |

The average rule holds because the cross pairs between $k$ and $i \cup j$ are the cross pairs with $i$ plus those with $j$, so their mean is the size-weighted mean of the two averages. In the example, after $\{a, b, c\}$ and $\{d, e\}$ merge, the distance from $f$ to the new cluster is $(3 \times 8.33 + 2 \times 4.4) / 5 = 6.76$, matching the last merge in the table.

For group-average clustering with dot-product similarity, the textbook gives an even cheaper form. The sum of the dot products of all pairs of distinct documents in a cluster, counting each pair in both orders, equals the squared length of the cluster's vector sum minus the self-similarities. So keeping one vector sum per cluster gives each cluster similarity in constant time (Manning, Raghavan, and Schütze, 2008, §17.3).

### Centroid linkage and inversions

The rule for centroid linkage, with squared Euclidean distances between centroids, is the one place where something surprising happens. Here is the idea in one sentence: the update rule is a weighted average like average linkage's, minus a term that grows with how far apart the two merged clusters were.

**The formal version.** Write $\vec{\mu}_i$, $\vec{\mu}_j$, $\vec{\mu}_k$ for the centroids and $n = n_i + n_j$. The merged centroid is $\vec{m} = (n_i \vec{\mu}_i + n_j \vec{\mu}_j)/n$, so

$$\vec{\mu}_k - \vec{m} = \frac{n_i}{n} (\vec{\mu}_k - \vec{\mu}_i) + \frac{n_j}{n} (\vec{\mu}_k - \vec{\mu}_j).$$

Squaring, and writing the cross term with $\vec{u} = \vec{\mu}_k - \vec{\mu}_i$ and $\vec{w} = \vec{\mu}_k - \vec{\mu}_j$ as $2\,\vec{u} \cdot \vec{w} = \lvert \vec{u} \rvert^2 + \lvert \vec{w} \rvert^2 - \lvert \vec{u} - \vec{w} \rvert^2$, where $\vec{u} - \vec{w} = \vec{\mu}_j - \vec{\mu}_i$, gives

$$\lvert \vec{\mu}_k - \vec{m} \rvert^2 = \frac{n_i}{n} \lvert \vec{\mu}_k - \vec{\mu}_i \rvert^2 + \frac{n_j}{n} \lvert \vec{\mu}_k - \vec{\mu}_j \rvert^2 - \frac{n_i n_j}{n^2} \lvert \vec{\mu}_i - \vec{\mu}_j \rvert^2.$$

The first two terms are a weighted average, like the average-linkage rule. The third is *subtracted*, and it is large when the two clusters just merged were far apart. That can make the new cluster closer to $k$ than $i$ and $j$ were to each other.

Three points show it. Put $d_1 = (0, 0)$, $d_2 = (4, 0)$ and $d_3 = (2, 3.6)$. The closest pair is $d_1$, $d_2$ at distance 4 ($d_3$ is $\sqrt{2^2 + 3.6^2} \approx 4.12$ from each). Their centroid is $(2, 0)$, which is only 3.6 from $d_3$. By the formula, $\tfrac{1}{2}(16.96) + \tfrac{1}{2}(16.96) - \tfrac{1}{4}(16) = 12.96 = 3.6^2$. So the second merge happens at a *smaller* distance, 3.6, than the first, 4.

This is an **inversion**. In the dendrogram the second merge line is drawn below the first, and the tree no longer says that clusters merged later are less alike (Manning, Raghavan, and Schütze, 2008, §17.4, give an example of the same shape).

{{figure: inversion.svg | A centroid-linkage inversion. Left: d1 and d2 are the closest pair, 4 apart, but their centroid (the cross) is only 3.6 from d3. Right: the dendrogram; notice that the second merge, at 3.6, sits below the first, at 4.}}

**Check your understanding.** Cluster the same three points with single linkage instead. Is there an inversion?

No. Single linkage also merges $d_1$ and $d_2$ first, at 4. It then scores $d_3$ against $\{d_1, d_2\}$ by the nearer of the two points, about 4.12, so the second merge sits above the first. Complete and average linkage give the same 4.12 here, since $d_3$ is equally far from both points.

That fits the monotonicity of single, complete and average linkage noted under dendrograms. With dot-product similarity, centroid linkage coincides with average linkage, as noted above, so it shares that property. The inversion belongs to centroids compared by Euclidean distance.

## Chaining and outliers

Single linkage has a well-known weakness, **chaining**. Because one close pair is enough to merge two clusters, a sequence of documents each similar to the next can join documents at the two ends that have nothing in common.

The example shows it at small scale. Single linkage puts $a$ and $e$ in one cluster although they are 5.7 apart, farther than $e$ is from $f$, because each link along the chain is at most 2. Single-link clusters tend to be long and straggly. On text, single linkage often grows one giant cluster that absorbs documents one at a time. Single-link HAC is equivalent to building a minimum spanning tree of the documents and removing its longest edges.

{{figure: chaining.svg | Sixty-one points: two round groups joined by a thin line of points, and two points far above. Compare the panels, each cut into two clusters: single link merges both groups through the line and leaves only the two far points apart, while complete and average link separate the two groups, dividing the line between them and putting the far points with the right-hand group.}}

Complete linkage avoids chaining. It prefers compact clusters with small diameters, but it is sensitive to outliers. A single document far from the rest greatly increases the diameter of any cluster it could join, and can change the whole clustering. In the example, $f$ does this by pulling $d$ and $e$ away from $c$. Average linkage is a compromise between the two, and Manning, Raghavan, and Schütze (2008, chapter 17) recommend group-average clustering for documents.

## Cost

Naive HAC computes all $N^2$ document similarities, then at each of $N - 1$ merges scans every pair of clusters for the most similar. With $m$ clusters left, a scan looks at about $m^2/2$ pairs. Adding this up for $m = N, N - 1, \dots, 2$ gives about $N^3/6$ comparisons, $O(N^3)$ in total.

The **priority-queue algorithm** avoids the repeated scans (Manning, Raghavan, and Schütze, 2008, §17.2.1). Each cluster keeps its similarities to all other clusters in a priority queue, so its best partner is always at the front.

1. Build one queue per document, holding its similarities to the other $N - 1$ documents: $O(N^2 \log N)$ in all, or $O(N^2)$ with a heap built in linear time.
2. To find the next merge, look at the front of each of the at most $N$ queues and take the best: $O(N)$.
3. After merging $i$ and $j$, go through every other cluster $k$: delete its entries for $i$ and $j$, compute the distance to the new cluster with the update rule above, and insert it. That is a constant number of queue operations, $O(\log N)$ each, for each of up to $N$ clusters: $O(N \log N)$ per merge. The new cluster gets a fresh queue built from the same values.

With $N - 1$ merges, the total is $O(N^2 \log N)$. In the example, $c$'s queue starts as $b$ 1.5, $d$ 2, $a$ 2.5, $e$ 3.2, $f$ 7, nearest first. When $a$ and $b$ merge, the entries for $a$ and $b$ are deleted and one for $\{a, b\}$ is inserted. Under single linkage it is inserted at 1.5 and goes to the front. Under complete linkage it is inserted at 2.5 and goes behind $d$.

Single linkage can be done in $O(N^2)$. It has a property the others lack, which the textbook calls **best-merge persistence**: if $j$ is the best partner of $k$, and $j$ then merges with some other cluster, the merged cluster is still the best partner of $k$. It is therefore enough to remember one best partner per cluster instead of a whole queue (Manning, Raghavan, and Schütze, 2008, §17.2.1). Complete linkage does not have this property, because a merge can make a cluster's former best partner worse; the textbook's Figure 17.10 shows a case.

In practice the difference matters less than the notation suggests. All these algorithms compute $O(N^2)$ document similarities, and computing a similarity between two documents costs far more than a comparison inside a queue. They also keep the $N \times N$ similarity matrix, so memory is quadratic as well.

That cost decides when HAC can be used. For the few hundred results of a query, it is fast: 600 documents have about 180,000 distinct pairs. A collection of a million documents is another matter. Its similarity matrix has $5 \times 10^{11}$ distinct pairs, about 2 terabytes at four bytes each, and k-means, linear in $N$, is the practical choice. A common hybrid clusters a sample with HAC, uses the resulting clusters as starting centroids, and runs k-means on the whole collection. The Buckshot algorithm of Scatter/Gather works this way (Cutting, Karger, Pedersen, and Tukey, 1992).

## Comparison on Reuters

Six points showed how the linkages differ. Does the difference survive on real text? The four methods were compared on a random sample of 600 stories from the six-category Reuters collection of [[k-means-in-practice|K-means in practice]], with the same TF-IDF vectors. About half of the sample is in the large `earn` category. Each dendrogram was cut into six clusters, and the lowest-RSS of ten k-means++ runs on the same sample was taken for comparison. The measures are defined in [[clustering-evaluation|evaluating clusterings]].

**Check your understanding.** Judging from the chaining figure, which linkage should do worst on these stories when its tree is cut into six clusters, and what should its six clusters look like?

Single linkage, with one giant cluster and a few stragglers. The table confirms it, and shows that complete linkage did nearly as badly, for a reason the six points could not reveal.

| Method | Purity | NMI | Rand index | Cluster sizes |
|---|---|---|---|---|
| Single linkage | 0.523 | 0.018 | 0.379 | 595, 1, 1, 1, 1, 1 |
| Complete linkage | 0.532 | 0.036 | 0.394 | 577, 9, 5, 4, 3, 2 |
| Average (centroid) linkage | 0.725 | 0.369 | 0.689 | 308, 261, 9, 9, 8, 5 |
| K-means | 0.753 | 0.409 | 0.691 | |

Single linkage chained almost everything into one cluster and left five individual stories apart at the top of the tree. That is the behavior of the chaining figure, at scale. Its NMI of 0.018 says the clusters carry almost no information about the categories.

Complete linkage ran into a property of sparse text vectors. Many pairs of stories share no terms and have similarity exactly zero. Once clusters grow, nearly every pair of clusters contains such a pair. The last 27 merges all took place at complete-link similarity zero. So which clusters merged, and the six-cluster cut, were decided by how ties were broken, not by the data. In both cases the cut at six clusters does not reflect the categories, though the trees may hold sensible groups at lower levels.

Average linkage produced two large clusters and four small ones, with scores close to k-means. K-means was slightly better on all three measures. On this collection the choice of linkage mattered far more than the choice between average-link HAC and k-means.

## When to use which

- **Hierarchical clustering** suits small collections, such as a set of search results, and uses that need a hierarchy or an unknown number of clusters. It is deterministic, which makes results reproducible.
- **K-means** suits large collections and uses that need a fixed number of flat clusters. It is fast but depends on its starting point.
- **Average linkage** is the safest default for text. Single linkage is useful mainly for its connection to minimum spanning trees and for finding elongated structures, not for grouping documents by topic.

## What we have learned

Hierarchical agglomerative clustering merges the two closest clusters until one remains, and records the merges as a dendrogram that holds a flat clustering at every level. The linkage decides the tree. On the six points, single and complete linkage parted ways at the fourth merge. Centroids compared by Euclidean distance can invert the tree; the other linkages cannot. Priority queues bring the cost down to $O(N^2 \log N)$, but the quadratic similarity matrix limits HAC to small collections. On 600 Reuters stories, single and complete linkage failed for different reasons, and average linkage came close to k-means.

This closes the unit on clustering. Every collection in it, Cranfield and Reuters, was already in hand. Where does a collection come from in the first place? On the web, a program has to fetch every page, follow its links, and decide what to fetch next without overloading anyone's server. [[what-a-web-crawler-does|What a web crawler does]] begins the next unit, on web crawling.

The worked example and the inversion are recomputed by `tools/experiments/clustering/hac_toy.py`, and the Reuters comparison by `tools/experiments/clustering/reuters_kmeans.py`, in the site repository.

## References

- Cutting, D. R., Karger, D. R., Pedersen, J. O., and Tukey, J. W. (1992). Scatter/Gather: A cluster-based approach to browsing large document collections. In *Proceedings of SIGIR 1992*, 318–329.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 17. Cambridge University Press.
- Milligan, G. W. (1979). Ultrametric hierarchical clustering algorithms. *Psychometrika*, 44(3), 343–346.
- Steinbach, M., Karypis, G., and Kumar, V. (2000). A comparison of document clustering techniques. In *KDD Workshop on Text Mining*.
