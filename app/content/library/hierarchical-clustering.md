---
title: Hierarchical Clustering
summary: Building a tree of clusters by repeatedly merging the two closest. The agglomerative algorithm and its four linkages, six points on a line traced by hand under single, complete, average and centroid linkage, dendrograms, monotonicity and where to cut a tree, chaining and outliers, bisecting k-means traced on the same points, the quadratic cost and the Buckshot hybrid of Scatter/Gather, and the linkages against k-means on 30 samples of 600 Reuters stories, where ties at similarity zero decided complete linkage's clusters. A worked problem shows when a level of the tree is the best clustering of its size. The proofs of the linkages' properties are in a companion article.
tags: information retrieval, clustering, hierarchical clustering, algorithms
parent: text-clustering
---

Hierarchical agglomerative clustering (HAC) builds a tree by merging the two closest clusters $N - 1$ times, so it needs no number of clusters in advance and, apart from ties, always gives the same tree. The linkage, the rule for the distance between two clusters, decides the tree: on six points on a line, single and complete linkage part ways at the fourth merge. On 30 samples of 600 Reuters stories cut into six clusters, single linkage left at least 590 stories in one cluster every time, and ties at similarity zero decided complete linkage's cut. Average linkage came close to k-means (median NMI 0.394 against 0.384). Limits: one six-category Reuters set, one tie rule, only the six-cluster cut scored. HAC computes $O(N^2)$ similarities, which confines it, used alone, to small collections.

Six points on a line are enough to see what a tree of clusters has to decide. Put them at $a = 0$, $b = 1$, $c = 2.5$, $d = 4.5$, $e = 5.7$ and $f = 9.5$, and join the two closest groups again and again until one group is left. Under each of the four rules on this page, $a$ joins $b$ first, then $d$ joins $e$, then $c$ joins $\{a, b\}$. The fourth join depends on how the distance between two groups is measured. Measured by their closest pair, $\{a, b, c\}$ and $\{d, e\}$ are only 2 apart, through $c$ and $d$, so they join. Measured by their farthest pair, they are 5.7 apart, through $a$ and $e$, and $f$ joins $\{d, e\}$ at distance 5 instead. On a sample of 600 Reuters news stories, the choice of rule decided whether a cut into six clusters carried information about the news categories (NMI 0.369 when groups were compared by the average over all their cross pairs) or almost none (0.018 when compared by their closest pair).

**Hierarchical clustering** builds a tree of nested clusters instead of a single set of them. [[k-means|K-means]] split the Reuters stories into six flat clusters because it was asked for six. A tree holds a clustering at every level, from one cluster down to one document per cluster, so the number of clusters can be chosen afterwards, or not at all: broad groups at the top give an overview, and each divides into narrower ones for a closer look. The Scatter/Gather browser worked this way, reclustering on the fly the groups a user selected to show finer topics beneath them (Cutting, Karger, Pedersen and Tukey, 1992, §2.1). Trees are built from the bottom, by merging, or from the top, by splitting, and how the bottom-up method judges two clusters to be close decides what it finds.

This page assumes the k-means algorithm and its residual sum of squares from [[k-means|The k-means Algorithm]], the six-category Reuters-21578 set and its TF-IDF vectors from [[k-means-in-practice|K-means in Practice]], [[cosine-similarity|cosine similarity]], and purity, NMI and the Rand index as [[clustering-evaluation|Evaluating Clusterings]] defines them. It is the home of the agglomerative algorithm, the four linkages, dendrograms and their cuts, bisecting k-means and the six points on a line; [[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] proves the linkages' properties that this page uses. It follows Manning, Raghavan and Schütze (2008, §§17.1–17.6, 17.8 and 17.9). The six points, the divisive trace, the centroid identity and the worked problem are computed by `tools/experiments/clustering/hac_toy.py`, the single-sample Reuters comparison by `reuters_kmeans.py` and the 30 samples by `reuters_hac_samples.py`, in the same folder. Numbers are rounded as printed.

## Agglomerative clustering: merge the two closest clusters, N − 1 times

The common way to build the tree is bottom-up, by **hierarchical agglomerative clustering** (HAC):

1. Start with every document in a cluster of its own.
2. Find the two most similar clusters and merge them.
3. Repeat until a single cluster contains everything.

Each merge is recorded, so the result is a binary tree with documents at the leaves and the whole collection at the root. $N$ documents take exactly $N - 1$ merges, because each merge reduces the number of clusters by one. Unlike k-means, HAC has no random starting point: given the same documents and the same similarity measure, it always produces the same tree, apart from ties. Manning, Raghavan and Schütze (2008, §17.1, footnote 2) assume a deterministic rule for breaking ties. Ties sound like a corner case, but on sparse text vectors they decided a whole clustering, as the Reuters comparison below shows.

## Similarity between clusters: the linkage

Step 2 of agglomerative clustering hides the real decision. It needs the similarity of two clusters, not only of two documents. The rule that supplies it is called the **linkage**, and it decides what the algorithm finds. With document similarity measured by [[cosine-similarity|cosine similarity]], the four linkages of Manning, Raghavan and Schütze (2008, §§17.2–17.4) are these:

- **Single linkage** uses the similarity of the *most* similar pair, one document from each cluster. Two clusters are close if any of their members are close.
- **Complete linkage** uses the similarity of the *least* similar pair. Two clusters are close only if all their members are close.
- **Average linkage** uses the average similarity over all pairs with one document in each cluster, the cross pairs. This page's examples and its Reuters comparison use this form, which Steinbach, Karypis and Kumar (2000, §4) call UPGMA. The textbook's **group-average** variant averages over all pairs of distinct documents in the merged cluster, including pairs within each original cluster; a document's similarity to itself is left out (Manning, Raghavan and Schütze, 2008, §17.3, eq. 17.1). The textbook also calls group-average clustering "average-link clustering", so the name alone does not say which average is meant.
- **Centroid linkage** uses the similarity of the two clusters' centroids. With dot-product similarity, the average over cross pairs equals the dot product of the two centroids (Manning, Raghavan and Schütze, 2008, §17.4, eq. 17.6), so average linkage in the cross-pair form and centroid linkage coincide. When centroids are compared by a distance instead, centroid linkage behaves differently, as the section on inversions in [[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] shows.

**Why the cross-pair average is the centroid similarity.** The dot product distributes over sums, so a sum of dot products is the dot product of the sums. Let cluster $\omega_i$ hold $n_i$ documents with vectors $\vec{x}_1, \dots, \vec{x}_{n_i}$ and centroid $\vec{\mu}_i = \frac{1}{n_i} \sum_m \vec{x}_m$. Let $\omega_j$ hold $n_j$ documents $\vec{y}_1, \dots, \vec{y}_{n_j}$ with centroid $\vec{\mu}_j$. Then

$$\vec{\mu}_i \cdot \vec{\mu}_j = \Big( \frac{1}{n_i} \sum_{m} \vec{x}_m \Big) \cdot \Big( \frac{1}{n_j} \sum_{\ell} \vec{y}_\ell \Big) = \frac{1}{n_i n_j} \sum_{m} \sum_{\ell} \vec{x}_m \cdot \vec{y}_\ell .$$

The right side is the mean of the $n_i n_j$ cross-pair dot products. In words: the similarity of two centroids is the average similarity between the clusters' members. The identity uses nothing about the lengths of the vectors. When they have unit length, each dot product is a cosine similarity. `hac_toy.py` confirms the identity on random vectors.

Everything here can be stated with distances instead of similarities, merging the two *closest* clusters. Single linkage then uses the smallest cross-pair distance, complete linkage the largest, average linkage the mean cross-pair distance, and centroid linkage the distance between centroids. The six points below use distances, because points on a line make them easy to read.

## Six points on a line under four linkages

On the six points the linkages agree on which clusters join in the first three merges and part ways at the fourth. The points sit at $a = 0$, $b = 1$, $c = 2.5$, $d = 4.5$, $e = 5.7$ and $f = 9.5$, and the distance between two points is the difference of their positions. They form a loose chain from $a$ to $e$, with $f$ off on its own. The table gives every distance:

| | a | b | c | d | e | f |
|---|---|---|---|---|---|---|
| **a** | 0 | 1 | 2.5 | 4.5 | 5.7 | 9.5 |
| **b** | 1 | 0 | 1.5 | 3.5 | 4.7 | 8.5 |
| **c** | 2.5 | 1.5 | 0 | 2 | 3.2 | 7 |
| **d** | 4.5 | 3.5 | 2 | 0 | 1.2 | 5 |
| **e** | 5.7 | 4.7 | 3.2 | 1.2 | 0 | 3.8 |
| **f** | 9.5 | 8.5 | 7 | 5 | 3.8 | 0 |

**The first two merges** are the same for every linkage, because between single points all linkages agree: the smallest entry is $a$–$b$ at 1, then $d$–$e$ at 1.2.

**The third merge** joins $c$ to $\{a, b\}$ under every linkage, but at different heights, because the linkages measure the distance from $c$ to $\{a, b\}$ differently. The two cross distances are $c$–$b$ = 1.5 and $c$–$a$ = 2.5. Single linkage takes the smaller, 1.5; complete linkage the larger, 2.5; average linkage their mean, 2.0. In each case this is the smallest distance among the clusters left, $\{a, b\}$, $c$, $\{d, e\}$ and $f$.

**Example (the next merge under complete linkage).** With the three clusters $\{a, b, c\}$, $\{d, e\}$ and $f$ remaining, complete linkage merges $\{d, e\}$ and $f$ next. Complete linkage scores $\{a, b, c\}$ against $\{d, e\}$ by their farthest pair, $a$–$e$ at 5.7. It scores $\{d, e\}$ against $f$ by $d$–$f$ at 5, which is smaller, so $f$ joins $\{d, e\}$. The third pair, $\{a, b, c\}$ and $f$, is 9.5 apart.

**The fourth merge** is where the linkages disagree. The candidate distances between the three clusters $\{a, b, c\}$, $\{d, e\}$ and $f$ are these, with each linkage's choice in bold:

| Pair | Cross distances | Single | Complete | Average |
|---|---|---|---|---|
| {a, b, c} and {d, e} | 4.5, 5.7, 3.5, 4.7, 2, 3.2 | **2** | 5.7 | **3.93** |
| {d, e} and f | 5, 3.8 | 3.8 | **5** | 4.4 |
| {a, b, c} and f | 9.5, 8.5, 7 | 7 | 9.5 | 8.33 |

Single linkage sees the close pair $c$–$d$ at distance 2 and extends the chain. Complete linkage sees that $a$ and $e$ are 5.7 apart, which would make $\{a, \dots, e\}$ a wide cluster, and prefers $\{d, e, f\}$, whose widest pair is 5. Average linkage, at $23.6 / 6 \approx 3.93$ against 4.4, sides with single linkage this time. The full sequence of merges, with the distance at which each happened (rounded to two decimals), is this:

| Merge | Single link | Complete link | Average link |
|---|---|---|---|
| 1 | a + b at 1 | a + b at 1 | a + b at 1 |
| 2 | d + e at 1.2 | d + e at 1.2 | d + e at 1.2 |
| 3 | ab + c at 1.5 | ab + c at 2.5 | ab + c at 2 |
| 4 | abc + de at 2 | de + f at 5 | abc + de at 3.93 |
| 5 | abcde + f at 3.8 | abc + def at 9.5 | abcde + f at 6.76 |

Centroid linkage gives the same tree as average linkage here, with the same heights. On a line, the distance between two centroids equals the average cross distance whenever one cluster lies entirely to one side of the other. The reason is that every cross distance is then a difference taken the same way round. If every point $x$ of one cluster lies to the left of every point $y$ of the other, each distance is $y - x$. The mean of the differences $y - x$ over all cross pairs is the mean of the $y$ minus the mean of the $x$, which is the distance between the centroids. That holds at every merge of the six points, because the clusters compared are always runs of neighboring points. When the clusters interleave, the two differ: the clusters $\{0, 5\}$ and $\{2.5\}$ have the same centroid, distance 0, and average cross distance 2.5. In the plane the two differ as well, as the three points of the inversion example in [[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] show.

## Dendrograms, monotonicity and where to cut the tree

An agglomerative tree is drawn as a **dendrogram**, with documents along the bottom. Each merge is a horizontal line joining two branches, at a height given by the distance (or similarity) of the clusters merged. Merges of very similar clusters sit near the bottom; the last, least similar merges sit near the top (Manning, Raghavan and Schütze, 2008, §17.1).

{{figure: dendrograms.svg | The six points (top) and their dendrograms under three linkages. Each horizontal bar is a merge, drawn at the distance where it happened. Notice that the first two merges agree; then single link chains a to e together at heights 1.5 and 2, while complete link keeps {a, b, c} apart and pulls f into {d, e, f}. The dashed line cuts each tree into two clusters.}}

In every one of the three trees, each merge sits higher than the one before. Under single linkage on the six points the heights are 1, 1.2, 1.5, 2 and 3.8. Single, complete and average linkage always behave this way: merge heights never decrease. Manning, Raghavan and Schütze (2008, §17.1) call this property **monotonicity**, and a merge that sits lower than the one before it an **inversion**. They name centroid clustering as the only one of their four methods without monotonicity (§17.4). Their inversion example (Figure 17.12) measures similarity as negative Euclidean distance, although their definition of centroid similarity is the dot product of the centroids (eq. 17.5). With the dot product, centroid clustering is cross-pair average linkage under another name and is monotone; this reading is the site's, and [[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] proves monotonicity for single, complete and cross-pair average linkage from their distance-update rules, proves it for the textbook's group-average method in its Problem 1, and shows the inversion that centroids compared by Euclidean distance can produce. According to its abstract, Milligan (1979) extends Johnson's result on single and complete linkage, through the Lance and Williams recurrence formula, to four other common methods, and notes two methods whose trees can violate the ultrametric inequality. Monotonicity is what lets a dendrogram be read from the bottom up as a sequence of ever less similar merges; Manning, Raghavan and Schütze (2008, §17.4) say an inversion contradicts "the fundamental assumption that small clusters are more coherent than large clusters".

A flat clustering is taken from the tree by **cutting** it. Manning, Raghavan and Schütze (2008, §17.1) list several ways, three of which are these:

- cut at a fixed similarity, keeping only merges above a threshold;
- cut at the number of clusters wanted, undoing the last $K - 1$ merges;
- cut at the largest gap between successive merge heights, where the next merge would join clusters much less similar than any merged before.

On the six points, all three trees have their largest gap before the last merge: from 2 to 3.8 for single link, 5 to 9.5 for complete, and 3.93 to 6.76 for average. So the gap rule gives two clusters in each case: $\{a, b, c, d, e\}$ and $\{f\}$ for single and average linkage, $\{a, b, c\}$ and $\{d, e, f\}$ for complete.

**Example (three clusters from the complete-link tree).** Cutting the complete-link tree of the six points into three clusters, by undoing its last two merges, gives $\{a, b, c\}$, $\{d, e\}$ and $\{f\}$. Undoing the last merge separates $\{a, b, c\}$ from $\{d, e, f\}$, and undoing the one before separates $f$ from $\{d, e\}$. The single-link and average-link trees give the same three clusters, although at two clusters they differ from the complete-link tree.

The tree holds every one of these clusterings at once, which is part of its appeal: a browsing interface can show the top levels and let users descend.

## Chaining and outliers: what single and complete linkage look at

Single and complete linkage each judge two clusters by one pair of documents, and each pair can mislead. Manning, Raghavan and Schütze (2008, §17.2) call single linkage's criterion local, because it looks only where two clusters come closest, and complete linkage's non-local, because "the entire structure of the clustering can influence merge decisions".

Single linkage has a well-known weakness, **chaining**. Because one close pair is enough to merge two clusters, a sequence of documents each similar to the next can join documents at the two ends that have nothing in common. The six points show it at small scale: single linkage puts $a$ and $e$ in one cluster although they are 5.7 apart, farther than $e$ is from $f$, because each link along the chain is at most 2. The textbook's 30-story example from Reuters-RCV1 ends with eleven merges that each add a single document or a pair, which the authors read as a chain (Manning, Raghavan and Schütze, 2008, Figure 17.1 and §17.2). Single-link HAC is equivalent to building a minimum spanning tree of the documents and removing its longest edges; [[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] proves it.

{{figure: chaining.svg | Sixty-one points: two round groups joined by a thin line of points, and two points far above. Compare the panels, each cut into two clusters: single link merges both groups through the line and leaves only the two far points apart, while complete and average link separate the two groups, dividing the line between them and putting the far points with the right-hand group.}}

Complete linkage avoids chaining. It is equivalent to choosing the merge whose cluster has the smallest diameter, the largest distance between two members, so it prefers compact clusters; but a single document far from the rest greatly increases the diameter of any cluster it could join, and can change the whole clustering (Manning, Raghavan and Schütze, 2008, §17.2). On the six points, $f$ does this by pulling $d$ and $e$ away from $c$. Average linkage judges two clusters by all their cross pairs, so no single pair decides. Manning, Raghavan and Schütze (2008, §17.5) recommend group-average clustering for documents, because it "does not suffer from chaining, from sensitivity to outliers and from inversions". They name two exceptions. Documents that are not vectors cannot use it and should typically be clustered with complete linkage. Tasks that depend on local structure, such as detecting the first story about an event or finding duplicates, suit single linkage.

Permanence matters too. Manning, Raghavan and Schütze (2008, §17.6) note that bottom-up methods decide on local patterns early and cannot revise those decisions, while a top-down method sees the whole collection when it makes its first split; they add that there is evidence that divisive algorithms produce more accurate hierarchies "in some circumstances". Chaining is not one of the faults that permanence explains: every level of the single-link tree is the best clustering of its size by single link's own criterion (see the worked problem), so chaining comes from the criterion itself, one close pair being enough.

## Divisive clustering: bisecting k-means from the top

**Divisive clustering** builds the tree the other way, from the top: start with one cluster and repeatedly split one in two, so the first decision is made with the whole collection in view. It needs a flat clustering algorithm to do the splitting, and the usual choice is k-means with $K = 2$. The result is **bisecting k-means** (Steinbach, Karypis and Kumar, 2000, §3):

1. Start with all documents in one cluster.
2. Pick a cluster to split.
3. Split it in two with k-means. Do this several times from different seeds and keep the best split.
4. Repeat steps 2 and 3 until the wanted number of clusters is reached, or until every document is alone, which gives a full tree.

Steinbach, Karypis and Kumar kept the split with "the highest overall similarity", measured by the average pairwise similarity within each cluster, and split the largest remaining cluster each time. They report little difference between ways of picking the cluster. The trace below judges a split instead by its RSS, the residual sum of squares of [[k-means|The k-means Algorithm]] (the sum of squared distances from each point to its cluster's centroid), and splits the cluster with the largest RSS.

To keep the trace free of seeds, `hac_toy.py` takes for each split of the six points the exact lowest-RSS division, found by trying every one. All six points in one cluster have RSS 60.53. Of the 31 ways to divide them in two, the three best are these:

| Split | RSS |
|---|---|
| {a, b, c} and {d, e, f} | 16.79 |
| {a, b, c, d} and {e, f} | 18.72 |
| {a, b, c, d, e} and {f} | 22.45 |

The whole trace follows. Each row splits the cluster whose RSS is largest; the last column is the RSS summed over all clusters after the split.

| Step | Cluster split (its RSS) | Into | Total RSS after |
|---|---|---|---|
| 1 | abcdef (60.53) | abc, def | 16.79 |
| 2 | def (13.63) | de, f | 3.89 |
| 3 | abc (3.17) | ab, c | 1.22 |
| 4 | de (0.72) | d, e | 0.5 |
| 5 | ab (0.5) | a, b | 0 |

At step 2 the other divisions of $\{d, e, f\}$ are $d$ against $\{e, f\}$, with RSS 7.22, and $\{d, f\}$ against $e$, with 12.5. At step 3 the other divisions of $\{a, b, c\}$ score 1.125 and 3.125 against 0.5.

**Example (why step 3 repeats the split).** Started from the seeds $a$ and $f$, k-means with $K = 2$ stops at $\{a, b, c, d\}$ and $\{e, f\}$, RSS 18.72, not at the best split. In the first iteration $d$ is 4.5 from $a$ and 5 from $f$, so it joins $a$, while $e$ is 5.7 from $a$ and 3.8 from $f$. The centroids move to 2 and 7.6, no point changes sides, and the run stops. Started from the seeds $a$ and $b$, the left cluster grows from $\{a\}$ to $\{a, b\}$ to $\{a, b, c\}$, and the run stops at the best split, 16.79. A single run can return a local minimum, as [[k-means|The k-means Algorithm]] shows, so bisecting k-means keeps the best of several.

Divisive clustering is less common than HAC in retrieval (Manning, Raghavan and Schütze, 2008, §17.1). Still, Steinbach, Karypis and Kumar (2000, abstract and Table 2) found bisecting k-means "as good or better than the hierarchical approaches that we tested" on eight document collections. Its F-measure was higher than that of UPGMA, their best agglomerative method, on seven of the eight (on one of the seven, re0, by 0.0004; UPGMA won on tr45). They propose an explanation (§6): a document's nearest neighbors are often of other classes, and because of the way agglomerative clustering works, the "mistakes" it makes on them early "cannot be fixed once they happen", while k-means compares each document with a cluster centroid, which amounts to its average similarity to all the cluster's documents. Bisecting k-means is also faster when only the top levels of the tree are needed: each split is a k-means run, linear in the number of documents, while HAC is at least quadratic (Manning, Raghavan and Schütze, 2008, §17.6). On the six points, `hac_toy.py` finds that the top-down tree has the same clusters as the complete-link tree; that is an observation about these six points, not a general fact. [[generative-retrieval|Generative Retrieval]] describes semantic document identifiers built by a similar recursion of k-means, with $k$ groups at each split, so that a prefix of the identifier names a cluster.

## Cost: quadratic in the number of documents, and the Buckshot hybrid

HAC must compare every pair of documents, and that cost decides where it can be used. [[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] proves the facts this section uses: after a merge, each linkage finds the distance from the new cluster to every other from distances already known; with priority queues HAC takes $O(N^2 \log N)$ time; and because single linkage keeps each cluster's best merge across merges, it takes $O(N^2)$.

In practice the difference between those bounds matters less than the notation suggests. All four algorithms compute $O(N^2)$ document similarities, and computing a similarity between two documents is "an order of magnitude slower than comparing two scalars in sorting" (Manning, Raghavan and Schütze, 2008, §17.2.1). The algorithms also keep the $N \times N$ similarity matrix, so memory is quadratic as well.

For the few hundred results of a query, the cost is small: 600 documents have about 180,000 distinct pairs. A collection of a million documents is another matter. Its similarity matrix has $5 \times 10^{11}$ distinct pairs, about 2 terabytes at four bytes each, and Manning, Raghavan and Schütze (2008, §17.8) call HAC infeasible for sets of 1,000,000 or more documents unless it is combined with a flat algorithm such as k-means, which is linear in $N$. The combination they describe clusters a sample with HAC, uses the resulting clusters as starting centroids, and runs k-means on the whole collection.

Scatter/Gather's Buckshot algorithm is such a combination. Cutting, Karger, Pedersen and Tukey (1992, abstract) begin from two objections to clustering in retrieval: that it is "too slow for large corpora (with running time often quadratic in the number of documents)", and that it "does not appreciably improve retrieval". They argue that both arise only when clustering is used to improve conventional search, and use it instead for browsing. Browsing set its own requirement: a large set of documents had to be clustered within a time tolerable for user interaction, "less than a minute" in their example (§2.2). Their **Buckshot** algorithm (§5 and §5.1) meets it by running group-average agglomerative clustering on a random sample of $\sqrt{KN}$ documents, where $K$ is the number of clusters wanted, so the quadratic step costs time proportional to $KN$; it returns the centers of the $K$ clusters found, assigns every document to its nearest center, and in an interactive session refines the result with two rounds of reassignment (§6). The random sample makes Buckshot nondeterministic, which the authors suggest "might be interpreted as a feature", since a user can discard an unrevealing partition for a fresh one (§6). Steinbach, Karypis and Kumar (2000, §1) describe the division of labor in Scatter/Gather as k-means for its speed and agglomerative clustering for its quality.

## Linkages against k-means on 600 Reuters stories

On real text the difference between the linkages is larger than on six points. Single, complete and average linkage were compared with k-means on random samples of 600 stories from the six-category Reuters-21578 set of [[k-means-in-practice|K-means in Practice]] (stories whose only category is one of earn, acq, crude, trade, money-fx and interest), with the same TF-IDF vectors of unit length, so that dot products are cosine similarities. About half of each sample is in the large `earn` category: between 285 and 343 of the 600 stories over the 30 samples, and 51.7% of the first. Each dendrogram was cut into six clusters, and the lowest-RSS of ten k-means++ runs on the same sample was taken for comparison. The measures are defined in [[clustering-evaluation|Evaluating Clusterings]]. Average linkage here is the cross-pair form, so it is also centroid linkage with dot-product similarity.

The first table reports one sample, drawn with seed 0, so that its clusters can be examined one by one. Differences of a few hundredths between its rows carry no weight on their own; the 30 samples further down test which of them hold.

**Example (what the chaining figure predicts).** The chaining figure suggests that single linkage, cut into six clusters, should produce one giant cluster and a few stragglers, and the table bears that out. It also shows that complete linkage, which avoids chaining, did nearly as badly, for a reason the six points could not reveal.

| Method | Purity | NMI | Rand index | Cluster sizes |
|---|---|---|---|---|
| Single linkage | 0.523 | 0.018 | 0.379 | 595, 1, 1, 1, 1, 1 |
| Complete linkage | 0.532 | 0.036 | 0.394 | 577, 9, 5, 4, 3, 2 |
| Average (centroid) linkage | 0.725 | 0.369 | 0.689 | 308, 261, 9, 9, 8, 5 |
| K-means | 0.753 | 0.409 | 0.691 | |

Single linkage put 595 of the 600 stories in one cluster and left five individual stories apart at the top of the tree. Its NMI of 0.018 says the clusters carry almost no information about the categories. The site reads this as the chaining of the figure at scale; the experiment did not trace the merges that built the large cluster.

**Complete linkage and ties at similarity zero.** Complete linkage ran into a property of sparse text vectors. TF-IDF weights are not negative, so two stories have similarity exactly zero when they share no term; Manning, Raghavan and Schütze (2008, §17.8) note that an inverted index saves much of HAC's work when many documents share no terms. A complete-link similarity is zero as soon as one cross pair shares no term, and the larger two clusters grow, the likelier they are to contain such a pair. In the seed-0 sample, the last 27 merges before the six-cluster cut all took place at complete-link similarity zero. So those 27 merges, and with them the six-cluster cut, were decided by how ties were broken, not by the data.

The scripts' tie rule is this. They keep the cluster similarities in a table with one row per cluster. A merged cluster stays in the row of its earliest story, in the order the sample was drawn. Among pairs tied for the highest similarity, the scripts take the first one met when the table is read row by row: the pair whose earlier cluster comes first in the sample order, and among those the one with the earliest partner. No similarity is below zero, so once the highest complete-link similarity is zero, every remaining pair is tied at zero. The rule then merges the cluster holding the first story of the sample with the next cluster in sample order, again and again. The large complete-link cluster in the table is thus a product of the sample's random order. A different tie rule can give different clusters at this level; no other rule was run here.

In both failures the six-cluster cut does not reflect the categories, though the trees may hold sensible groups at lower levels, which were not scored.

Average linkage produced two large clusters and four small ones, with scores close to k-means. K-means was slightly better on all three measures in this sample. On this sample the choice of linkage mattered far more than the choice between average-link HAC and k-means.

**Thirty samples.** One sample cannot say which of these observations are stable. So the comparison was repeated on 30 samples of 600 stories, drawn with seeds 0 to 29, with the same procedure and the same tie rule; the sample above is seed 0. The table gives the median and, in parentheses, the interquartile range of each measure and of the size of the largest of the six clusters.

| Method | Purity | NMI | Rand index | Largest cluster |
|---|---|---|---|---|
| Single linkage | 0.525 (0.515 to 0.541) | 0.023 (0.017 to 0.025) | 0.379 (0.373 to 0.391) | 595 (594 to 595) |
| Complete linkage | 0.536 (0.525 to 0.551) | 0.051 (0.039 to 0.066) | 0.399 (0.392 to 0.409) | 581 (577 to 585) |
| Average (centroid) linkage | 0.738 (0.720 to 0.753) | 0.394 (0.368 to 0.442) | 0.720 (0.690 to 0.736) | 307 (297 to 316) |
| K-means | 0.729 (0.710 to 0.761) | 0.384 (0.358 to 0.447) | 0.672 (0.648 to 0.689) | 193 (182 to 221) |

The failures of single and complete linkage are stable. Single linkage left at least 590 of the 600 stories in one cluster in all 30 samples. Complete linkage made between 21 and 32 merges at similarity zero before the six-cluster cut in every sample, with a median of 28, so its cut was decided by the tie rule every time. Neither had a higher NMI than k-means in any sample.

The ranking of average linkage against k-means in the single sample is not stable. Over the 30 samples the two have nearly the same median purity and NMI. Average linkage had the higher NMI in 16 samples and the higher Rand index in 22. The [[chance-adjusted-clustering-measures|adjusted Rand index]], which `reuters_hac_samples.py` also prints, separates them more: median 0.422 (0.371 to 0.460) for average linkage against 0.222 (0.166 to 0.283) for k-means, higher for average linkage in 28 of the 30 samples. In every sample k-means split the `earn` stories: its largest cluster was always smaller than the `earn` category. A possible reason for the gap, the site's reading and not tested here, is that a measure that counts pairs of stories penalizes a split of the largest category heavily; which stories average linkage's large clusters held was not examined. Average linkage is also less dependable. In 3 of the 30 samples it put between 569 and 590 stories into one cluster, with NMI between 0.04 and 0.19, while no k-means cluster in any sample held more than 301 stories; the experiment does not show why those three samples failed. What holds across the samples is the last sentence of the single-sample reading: the choice of linkage mattered far more than the choice between average-link HAC and k-means.

These results sit inside a longer disagreement. Manning, Raghavan and Schütze (2008, §17.9) note that hierarchical clustering is often claimed to produce better clusterings than flat algorithms, while later experiments suggest the opposite, and they report no consensus. Steinbach, Karypis and Kumar (2000, §5) report regular k-means "generally better than UPGMA" on their collections, with the results not shown in the short version of their paper. On these 600-story samples, judged by NMI, the two came out close, and judged by the adjusted Rand index, average linkage came out ahead; whether Steinbach, Karypis and Kumar's nearest-neighbor explanation accounts for average linkage's three failures was not tested.

## Choosing between hierarchical clustering and k-means

Hierarchical clustering suits small collections, such as the results of one query, and uses that need a hierarchy or leave the number of clusters open. Apart from ties it is deterministic, so a run can be reproduced exactly, though on sparse text the tie rule itself can decide the clusters, as complete linkage on Reuters showed. K-means suits large collections and uses that need a fixed number of flat clusters; it is linear in $N$ but depends on its starting point. Among the linkages, Manning, Raghavan and Schütze (2008, §17.5) recommend group average for documents. On the 30 Reuters samples, the cross-pair average, the form used here, was the only linkage that came close to k-means. Single linkage is useful mainly for tasks that depend on local structure, such as duplicates and first stories, and for its connection to minimum spanning trees, not for grouping documents by topic.

## Terms used on this page

- **HAC (hierarchical agglomerative clustering):** building a tree bottom-up by merging the two most similar clusters until one remains.
- **Linkage:** the rule that turns similarities (or distances) between documents into a similarity between clusters.
- **Single, complete, average and centroid linkage:** the closest cross pair, the farthest cross pair, the mean over cross pairs, and the similarity of the centroids. **Group average** is the textbook's variant that averages over all pairs of the merged cluster.
- **Dendrogram:** the drawing of the tree, with each merge at the height of its similarity or distance.
- **Monotonicity:** merge heights, as distances, never decrease from one merge to the next (as similarities, they never increase); an **inversion** is a merge lower than the one before.
- **Cut:** a flat clustering read from the tree at a height, at a number of clusters, or at the largest gap.
- **Chaining:** single linkage joining distant documents through a sequence of close pairs.
- **Divisive clustering, bisecting k-means:** building the tree top-down by repeated splits, each made by k-means with two clusters.
- **RSS (residual sum of squares):** the sum of squared distances from each point to its cluster's centroid.
- **Combination similarity:** the similarity at which a cluster was formed (Manning, Raghavan and Schütze, 2008, §17.1); for single linkage, §17.5 gives an equivalent definition without the merge history, used in the worked problem.
- **Buckshot:** agglomerative clustering of a random sample of $\sqrt{KN}$ documents to find $K$ centers, followed by assignment of every document to its nearest center.

## Worked problems

The problem is adapted from Manning, Raghavan and Schütze (2008), Exercise 17.9, which asks it for seven clusters; it is restated in our own words with four, and solved with the site's examples. `hac_toy.py` checks every number in the solution. [[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] solves three further problems, adapted from the textbook's Exercises 17.11, 17.6 and 17.10.

**Problem 1 (is a level of the tree the best clustering of its size?).** A run of HAC finds that, among the clusterings in its tree, the one with $K = 4$ clusters scores highest on some chosen measure of quality. Is it the highest-scoring clustering among all clusterings with four clusters?

Not in general. The tree contains exactly one clustering with four clusters, the one left after $N - 4$ merges. Comparing it with the other levels of the same tree says nothing about the many other ways to form four clusters. HAC is greedy: each merge is the best available at that moment and is never undone, so a clustering that requires separating two documents merged early is out of reach. There is one exception, proved next. Two small cases after it show a better clustering of the same size outside the tree when the exception does not apply.

*The exception: single link judged by its own measure.* Manning, Raghavan and Schütze (2008, §17.5) define the combination similarity of a cluster for single link without reference to any merges. Divide the cluster into two parts in every possible way, take for each division the largest similarity between a document of one part and a document of the other, and take the smallest of those values. A singleton scores 1, its similarity to itself under cosine similarity, and a clustering scores the smallest value among its clusters. In other words, a cluster scores above a threshold $t$ exactly when its documents are connected by pairs of similarity above $t$. If they are, every division is crossed by such a pair. If they are not, the division into one connected piece and the rest has no crossing pair above $t$.

Assume all pairwise similarities are distinct and below 1. Let $s$ be the similarity of the last merge that produces the single-link level with $K$ clusters. Single link merges pairs in decreasing order of similarity, skipping pairs already in one cluster, as the minimum spanning tree section of [[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] shows. So the clusters of that level are the groups connected by pairs of similarity at least $s$, and the level scores at least $s$. It scores exactly $s$, because the two clusters joined at $s$ have no closer pair between them. Now take any clustering with at most $K$ clusters and suppose it scores above $s$. Then each of its clusters is connected by pairs of similarity above $s$. Those pairs connect the documents into the single-link level just before the merge at $s$, which has $K + 1$ groups. Each cluster lies inside one group, so there are at least $K + 1$ clusters, a contradiction. Hence no clustering with at most $K$ clusters scores above $s$, and the single-link level is the best of its size on this measure. Manning, Raghavan and Schütze (2008, §17.5) prove the same by induction on $K$. They add that in many document clustering applications, where roughly spherical clusters are wanted, single link is "optimal with respect to the wrong criterion". For complete link, judged by its own measure, the tree can miss the best clustering, as the next case shows; Manning, Raghavan and Schütze (2008, §17.5) state the same for group average.

*Complete linkage and diameter.* Complete linkage aims at clusters of small diameter, the largest distance between two members. Take four points on a line at 0, 3, 4 and 6.5. Complete linkage first merges 3 and 4, at distance 1, the smallest of the three gaps 3, 1 and 2.5. The next candidates are $\{3, 4\}$ with 6.5 at distance 3.5 (the farthest pair, 3 and 6.5), $\{3, 4\}$ with 0 at distance 4, and 0 with 6.5 at distance 6.5, so 6.5 joins $\{3, 4\}$ at 3.5. The two-cluster level, $\{0\}$ and $\{3, 4, 6.5\}$, has a cluster of diameter 3.5. The clustering $\{0, 3\}$, $\{4, 6.5\}$ has diameters 3 and 2.5. It is better by complete linkage's own measure, and the tree cannot contain it, because 3 and 4 were joined at the first step. Manning, Raghavan and Schütze (2008, §17.5) make the same point with four points of their own.

*The six points and RSS.* Score a clustering by its RSS, lower being better. The two-cluster level of the single-link and average-link trees of the six points is $\{a, b, c, d, e\}$ and $\{f\}$. The first cluster has centroid $13.7 / 5 = 2.74$, and the RSS is 22.45. The clustering $\{a, b, c\}$, $\{d, e, f\}$ has RSS 16.79, the lowest of all 31 two-way divisions, as the divisive trace found. On these points the complete-link tree does contain it. So the same measure can favor one tree over another, and no tree is guaranteed to hold the best clustering of a given size.

## Every merge is permanent, so the merge rule decides the tree

Agglomerative clustering never revisits a merge, so the tree is fixed by the linkage, which scores each merge from what it can see of two clusters, and where scores tie, by the rule that breaks the tie. On the six points, a rule that sees the closest pair and a rule that sees the farthest pair part ways at the fourth merge. On 30 samples of 600 Reuters stories, the two rules that judge clusters by a single pair failed every time at the six-cluster cut, single linkage by leaving at least 590 of the 600 stories in one cluster and complete linkage by running into ties at similarity zero that a tie rule, not the data, resolved; the rule that averages over all cross pairs came close to k-means on NMI, and still put most stories in one cluster in 3 of the 30 samples. The quadratic similarity matrix confines HAC to small collections, and the greedy order means a level of the tree need not be the best clustering of its size, except for single linkage judged by its own criterion.

[[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] proves the properties used here: the distance-update rules, monotonicity for single, complete and average linkage, the group-average vector-sum formula, centroid inversions, single linkage as a minimum spanning tree, and the cost of the priority-queue algorithm. [[clustering-evaluation|Evaluating Clusterings]] and [[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]] establish what purity, NMI, the Rand index and its adjusted form reward, which decides how the Reuters tables should be read. [[generative-retrieval|Generative Retrieval]] shows a top-down k-means tree turned into document identifiers whose prefixes are clusters.

## References

- Cutting, D. R., Karger, D. R., Pedersen, J. O., and Tukey, J. W. (1992). Scatter/Gather: A cluster-based approach to browsing large document collections. In *Proceedings of SIGIR 1992*, 318–329. Authors' final manuscript (MIT Open Access Articles); section numbers follow it.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 17. Cambridge University Press. Online edition (2009); equation, figure and exercise numbers follow it.
- Milligan, G. W. (1979). Ultrametric hierarchical clustering algorithms. *Psychometrika*, 44(3), 343–346. Abstract only.
- Steinbach, M., Karypis, G., and Kumar, V. (2000). A comparison of document clustering techniques. In *KDD Workshop on Text Mining*. Two-page workshop version; section and table numbers follow it.
