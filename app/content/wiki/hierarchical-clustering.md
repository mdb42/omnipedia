---
title: Hierarchical Clustering
summary: Building a tree of clusters by repeatedly merging the two most similar. The agglomerative algorithm traced by hand under single, complete, average, and centroid linkage, dendrograms and where to cut them, chaining, outliers and inversions, the priority-queue algorithm and its cost, and a comparison with k-means on Reuters news stories. With a bisecting k-means trace, proofs of monotonicity, of the group-average vector-sum formula, of the minimum-spanning-tree equivalence and of best-merge persistence, and four worked exercises.
tags: information retrieval, clustering, hierarchical clustering, algorithms
topic: text-clustering
---

[[k-means|K-means]] split the Reuters stories into six flat clusters, because we asked for six. Many uses of clustering want a hierarchy instead: broad groups at the top for an overview, divided into narrower ones for a closer look. Browsing a collection works this way, and so do taxonomies of topics. The original Scatter/Gather system produced such levels on the fly, by reclustering the groups a user selected. Can a tree of clusters be built directly, without choosing $K$ at all, and how does it compare with k-means?

It can. **Hierarchical clustering** builds that structure directly, as a tree of nested clusters, and does not need the number of clusters in advance. How it compares with k-means depends on how the similarity of two clusters is measured. On 30 samples of 600 Reuters stories, one such measure came close to k-means and two others failed every time, as the comparison near the end shows.

Here is the route. First we state the bottom-up algorithm, its top-down counterpart, and the choice the bottom-up algorithm depends on, the similarity between clusters. Then we trace it by hand on six points under four such choices and read the results as dendrograms. Next come cheap distance updates, inverted trees, chaining and the minimum spanning tree, each with its proof. Finally we count the cost, compare the methods with k-means on 600 Reuters stories, and solve four exercises of the course text. The article follows Manning, Raghavan, and Schütze (2008, chapter 17).

## Agglomerative clustering

The common approach is bottom-up, or **hierarchical agglomerative clustering** (HAC):

1. Start with every document in a cluster of its own.
2. Find the two most similar clusters and merge them.
3. Repeat until a single cluster contains everything.

Each merge is recorded, so the result is a binary tree with documents at the leaves and the whole collection at the root. $N$ documents take exactly $N - 1$ merges. Unlike k-means, HAC has no random starting point. Given the same documents and similarity measure, it always produces the same tree, apart from ties.

### Divisive clustering

The opposite, top-down approach is **divisive clustering**: start with one cluster and repeatedly split one in two. It needs a flat clustering algorithm to do the splitting, and the usual choice is k-means with $K = 2$. The result is **bisecting k-means** (Steinbach, Karypis, and Kumar, 2000):

1. Start with all documents in one cluster.
2. Pick a cluster to split.
3. Split it in two with k-means. Do this several times from different seeds and keep the best split.
4. Repeat steps 2 and 3 until the wanted number of clusters is reached, or until every document is alone, which gives a full tree.

Steinbach, Karypis, and Kumar judged a split by the average pairwise similarity within the clusters and split the largest remaining cluster each time. They report little difference between ways of picking the cluster. The trace below judges a split by its RSS and splits the cluster with the largest RSS, the residual sum of squares defined in [[k-means|the k-means article]].

The six points of the worked example below sit on a line at $a = 0$, $b = 1$, $c = 2.5$, $d = 4.5$, $e = 5.7$ and $f = 9.5$. To keep the trace free of seeds, the script takes for each split the exact lowest-RSS division, found by trying every one. All six points in one cluster have RSS 60.53. Of the 31 ways to divide them in two, the three best are these:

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

**Example (why step 3 repeats the split).** Started from the seeds $a$ and $f$, k-means with $K = 2$ stops at $\{a, b, c, d\}$ and $\{e, f\}$, RSS 18.72, not at the best split. In the first iteration $d$ is 4.5 from $a$ and 5 from $f$, so it joins $a$, while $e$ is 5.7 from $a$ and 3.8 from $f$. The centroids move to 2 and 7.6, no point changes sides, and the run stops. Started from the seeds $a$ and $b$, the left cluster grows from $\{a\}$ to $\{a, b\}$ to $\{a, b, c\}$, and the run stops at the best split, 16.79. A single run can return a local minimum, as [[k-means|the k-means article]] showed, so bisecting k-means keeps the best of several.

Divisive clustering is less common than HAC. Still, Steinbach, Karypis, and Kumar (2000) found bisecting k-means competitive with the best agglomerative method on text. Its F-measure was higher than that of average linkage on seven of their eight document collections (on one of the seven, re0, by 0.0004; average linkage won on tr45). It is also faster when only the top levels of the tree are needed. Each split is a k-means run, linear in the number of documents, while HAC is at least quadratic (Manning, Raghavan, and Schütze, 2008, §17.6). The top-down tree of the six points has the same clusters as the complete-link tree found below. That is an observation about these six points, not a general fact.

## Similarity between clusters

Step 2 hides the real decision. It needs the similarity of two clusters, not only of two documents. The choice, called the **linkage**, decides what the algorithm finds. With document similarity measured by [[cosine-similarity|cosine similarity]]:

- **Single linkage** uses the similarity of the *most* similar pair, one document from each cluster. Two clusters are close if any of their members are close.
- **Complete linkage** uses the similarity of the *least* similar pair. Two clusters are close only if all their members are close.
- **Average linkage** uses the average similarity over all pairs with one document in each cluster, the cross pairs. This article's examples and its Reuters comparison use this form. The textbook's **group-average** variant averages over all pairs of distinct documents in the merged cluster, including pairs within each original cluster; a document's similarity to itself is left out (Manning, Raghavan, and Schütze, 2008, §17.3).
- **Centroid linkage** uses the similarity of the two clusters' centroids. With dot-product similarity, the average over cross pairs equals the dot product of the two centroids (Manning, Raghavan, and Schütze, 2008, §17.4). So average linkage in the cross-pair form and centroid linkage coincide. When centroids are compared by a distance instead, centroid linkage behaves differently, as the section on inversions below shows.

**Why the cross-pair average is the centroid similarity.** The dot product distributes over sums, so a sum of dot products is the dot product of the sums. Let cluster $\omega_i$ hold $n_i$ documents with vectors $\vec{x}_1, \dots, \vec{x}_{n_i}$ and centroid $\vec{\mu}_i = \frac{1}{n_i} \sum_m \vec{x}_m$. Let $\omega_j$ hold $n_j$ documents $\vec{y}_1, \dots, \vec{y}_{n_j}$ with centroid $\vec{\mu}_j$. Then

$$\vec{\mu}_i \cdot \vec{\mu}_j = \Big( \frac{1}{n_i} \sum_{m} \vec{x}_m \Big) \cdot \Big( \frac{1}{n_j} \sum_{\ell} \vec{y}_\ell \Big) = \frac{1}{n_i n_j} \sum_{m} \sum_{\ell} \vec{x}_m \cdot \vec{y}_\ell .$$

The right side is the mean of the $n_i n_j$ cross-pair dot products. The identity uses nothing about the lengths of the vectors. When they have unit length, each dot product is a cosine similarity. The script confirms the identity on random vectors.

Everything here can be stated with distances instead of similarities, merging the two *closest* clusters. Single linkage then uses the smallest cross-pair distance, complete linkage the largest, average linkage the mean cross-pair distance, and centroid linkage the distance between centroids. The worked example uses distances, because points on a line make them easy to read.

## A worked example

The linkage can change the tree. On six points on a line, three linkages agree on which clusters join in the first three merges and part ways at the fourth. The points sit at $a = 0$, $b = 1$, $c = 2.5$, $d = 4.5$, $e = 5.7$ and $f = 9.5$, with the distance between two points the difference of their positions. They form a loose chain from $a$ to $e$, with $f$ off on its own:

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

**Example (the next merge under complete linkage).** With the three clusters $\{a, b, c\}$, $\{d, e\}$ and $f$ remaining, complete linkage merges $\{d, e\}$ and $f$ next. Complete linkage scores $\{a, b, c\}$ against $\{d, e\}$ by their farthest pair, $a$–$e$ at 5.7. It scores $\{d, e\}$ against $f$ by $d$–$f$ at 5, which is smaller, so $f$ joins $\{d, e\}$. The third pair, $\{a, b, c\}$ and $f$, is 9.5 apart.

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

Centroid linkage gives the same tree as average linkage here, with the same heights. On a line, the distance between two centroids equals the average cross distance whenever one cluster lies entirely to one side of the other. The reason is that every cross distance is then a difference taken the same way round. If every point $x$ of one cluster lies to the left of every point $y$ of the other, each distance is $y - x$. The mean of the differences $y - x$ over all cross pairs is the mean of the $y$ minus the mean of the $x$, which is the distance between the centroids. That holds at every merge of this example, because the clusters compared are always runs of neighboring points. When the clusters interleave, the two differ: the clusters $\{0, 5\}$ and $\{2.5\}$ have the same centroid, distance 0, and average cross distance 2.5. In the plane the two differ as well, as the three points of the inversion example below show.

## Dendrograms

The tree is drawn as a **dendrogram**, with documents along the bottom. Each merge is a horizontal line joining two branches, at a height given by the distance (or similarity) of the clusters merged. Merges of very similar clusters sit near the bottom; the last, least similar merges sit near the top.

{{figure: dendrograms.svg | The six points (top) and their dendrograms under three linkages. Each horizontal bar is a merge, drawn at the distance where it happened. Notice that the first two merges agree; then single link chains a to e together at heights 1.5 and 2, while complete link keeps {a, b, c} apart and pulls f into {d, e, f}. The dashed line cuts each tree into two clusters.}}

Notice also that in every tree each merge sits higher than the one before. Under single linkage the heights are 1, 1.2, 1.5, 2 and 3.8. Single, complete and average linkage always behave this way: merge heights never decrease. The textbook calls this property **monotonicity** (Manning, Raghavan, and Schütze, 2008, §17.1) and names centroid clustering as the only one of its four methods without it (§17.4). Its inversion example measures similarity as negative Euclidean distance, although its definition of centroid similarity is the dot product of the centroids. With the dot product, centroid clustering is monotone, as the section on inversions below shows. The next section proves monotonicity for single, complete and cross-pair average linkage from their distance-update rules. Problem 1 of the worked problems proves it for the textbook's group-average method. Milligan (1979) gives general conditions on update rules under which it holds. Monotonicity is what lets a dendrogram be read as "clusters merged later are less alike". The section on inversions below shows a linkage that lacks it.

A flat clustering can be taken from the tree by **cutting** it:

- at a fixed similarity, keeping only merges above a threshold;
- at the number of clusters wanted, undoing the last $K - 1$ merges;
- at the largest gap between successive merge heights, where the next merge would join clusters much less similar than any merged before.

In the example, all three trees have their largest gap before the last merge: from 2 to 3.8 for single link, 5 to 9.5 for complete, and 3.93 to 6.76 for average. So the gap rule gives two clusters in each case: $\{a, b, c, d, e\}$ and $\{f\}$ for single and average linkage, $\{a, b, c\}$ and $\{d, e, f\}$ for complete.

**Example (three clusters from the complete-link tree).** Cutting the complete-link tree into three clusters, by undoing its last two merges, gives $\{a, b, c\}$, $\{d, e\}$ and $\{f\}$. Undoing the last merge separates $\{a, b, c\}$ from $\{d, e, f\}$, and undoing the one before separates $f$ from $\{d, e\}$. The single-link and average-link trees give the same three clusters, although at two clusters they differ from the complete-link tree.

The tree holds every one of these clusterings at once, which is part of its appeal. A browsing interface can show the top levels and let users descend.

## Updating cluster distances

After a merge, HAC needs the distance from the new cluster $i \cup j$ to every other cluster $k$. Recomputing it from all document pairs would be slow, but each linkage has a rule that uses only the distances already known (sizes are written $n_i$, $n_j$):

| Linkage | Distance from $k$ to the merged cluster $i \cup j$ |
|---|---|
| Single | $\min(D_{ki}, D_{kj})$ |
| Complete | $\max(D_{ki}, D_{kj})$ |
| Average | $\dfrac{n_i D_{ki} + n_j D_{kj}}{n_i + n_j}$ |

The single and complete rules hold because the cross pairs between $k$ and $i \cup j$ are the cross pairs with $i$ together with those with $j$. The smallest of all of them is the smaller of the two minima, and the largest is the larger of the two maxima. The average rule holds for the same reason: $k$ has $n_k n_i$ cross pairs with $i$ and $n_k n_j$ with $j$, so the mean over all of them is the size-weighted mean of the two averages. In the example, after $\{a, b, c\}$ and $\{d, e\}$ merge, the distance from $f$ to the new cluster is $(3 \times 8.33 + 2 \times 4.4) / 5 = 6.76$, matching the last merge in the table. Rules of this kind, which give the new distance from $D_{ki}$, $D_{kj}$, $D_{ij}$ and the cluster sizes alone, were put in one general form by Lance and Williams (1967).

### Why merge heights never decrease

Here is the idea in one sentence: each of the three rules returns a value between $D_{ki}$ and $D_{kj}$, and both of those were at least the height of the merge just made.

**Claim.** Under single, complete or cross-pair average linkage, the merge heights satisfy $h_1 \le h_2 \le \dots \le h_{N-1}$.

**Proof.** Suppose a step merges clusters $i$ and $j$ at height $h = D_{ij}$. HAC merges the closest pair, so $h$ is the smallest distance between any two clusters present at that step. In particular $D_{ki} \ge h$ and $D_{kj} \ge h$ for every other cluster $k$, and $D_{k\ell} \ge h$ for every pair of other clusters $k$ and $\ell$.

After the merge, the distances between clusters are of two kinds. Those between two clusters that took no part in the merge are unchanged, so they are still at least $h$. Those from a cluster $k$ to the new cluster $i \cup j$ come from the update rule:

- single: $\min(D_{ki}, D_{kj}) \ge h$, because both arguments are at least $h$;
- complete: $\max(D_{ki}, D_{kj}) \ge \min(D_{ki}, D_{kj}) \ge h$;
- average: a weighted mean with positive weights $n_i / (n_i + n_j)$ and $n_j / (n_i + n_j)$ that add to 1 is at least the smaller of the two values, so it is at least $\min(D_{ki}, D_{kj}) \ge h$.

So every distance present after the merge is at least $h$. The next merge takes place at the smallest of them, so its height is at least $h$. Applying this at every step gives the chain of inequalities. $\blacksquare$

The script confirms it on the six points and, with a library implementation, on 30 random sets of 25 points for each linkage. It also runs the three update rules themselves on 30 random sets of 12 points each, checking every updated distance against its definition and every sequence of heights. The proof used only one property of a rule: the new distance is never below $\min(D_{ki}, D_{kj})$. The centroid rule derived below subtracts a term and lacks that property.

### Group-average similarity from vector sums

For group-average clustering with dot-product similarity, the textbook gives an even cheaper form than an update rule. Here is the idea in one sentence: the squared length of a cluster's vector sum already contains every pairwise dot product, so one vector sum per cluster is enough.

**The formal version.** Let the documents be unit vectors, so each has dot product 1 with itself. Let clusters $\omega_i$ and $\omega_j$ hold $N_i$ and $N_j$ documents, and write $n = N_i + N_j$ for the size of the merged cluster $\omega = \omega_i \cup \omega_j$. It has $n(n - 1)$ ordered pairs of distinct documents. The group-average similarity is the mean dot product over those pairs:

$$\text{SIM-GA}(\omega_i, \omega_j) = \frac{1}{n(n - 1)} \sum_{\vec{d}_m \in \omega} \; \sum_{\substack{\vec{d}_\ell \in \omega \\ \ell \ne m}} \vec{d}_m \cdot \vec{d}_\ell .$$

Counting each pair in both orders does not change the mean, because $\vec{d}_m \cdot \vec{d}_\ell = \vec{d}_\ell \cdot \vec{d}_m$. Now let $\vec{s} = \sum_{\vec{d}_m \in \omega} \vec{d}_m$ be the vector sum of the merged cluster. Expanding its dot product with itself, term by term, gives every ordered pair, including each document paired with itself:

$$\vec{s} \cdot \vec{s} = \sum_{m} \sum_{\ell} \vec{d}_m \cdot \vec{d}_\ell = \sum_{m} \sum_{\ell \ne m} \vec{d}_m \cdot \vec{d}_\ell + \sum_{m} \vec{d}_m \cdot \vec{d}_m = \sum_{m} \sum_{\ell \ne m} \vec{d}_m \cdot \vec{d}_\ell + n .$$

The last step uses the unit lengths: the $n$ self-similarities are 1 each. Solving for the double sum and dividing by $n(n - 1)$:

$$\text{SIM-GA}(\omega_i, \omega_j) = \frac{\lvert \vec{s} \rvert^2 - n}{n(n - 1)}, \qquad \vec{s} = \vec{s}_i + \vec{s}_j ,$$

where $\vec{s}_i$ and $\vec{s}_j$ are the vector sums of the two clusters. This is the formula of the textbook's §17.3 (Manning, Raghavan, and Schütze, 2008). Keeping one vector sum per cluster gives each cluster similarity in time that does not depend on the cluster sizes, in place of $N_i N_j$ dot products.

**Example (three unit vectors).** For $\vec{d}_1 = (1, 0)$, $\vec{d}_2 = (0.6, 0.8)$ and $\vec{d}_3 = (0, 1)$, the formula gives the group-average similarity $0.467$, the same as averaging the three pairs directly. The pairwise dot products are 0.6, 0.8 and 0, with mean $1.4 / 3 \approx 0.467$. The vector sum is $(1.6, 1.8)$, with squared length $2.56 + 3.24 = 5.8$, and $(5.8 - 3) / (3 \times 2) = 2.8 / 6 \approx 0.467$.

**Example (a common misstatement).** "Group-average similarity is the squared length of the centroid" is true only of the variant that counts self-similarities. Dividing $\vec{s} \cdot \vec{s}$ by all $n^2$ ordered pairs gives $\lvert \vec{s} / n \rvert^2$, the squared length of the centroid. For the three vectors above that is $5.8 / 9 \approx 0.644$, not 0.467. The textbook defines both and prefers the version without self-similarities. It gives two reasons (§17.3). The $n$ self-similarities are a larger share of the $n^2$ pairs in a small cluster, which favors small clusters. And with self-similarities, two documents with similarity $s$ get cluster similarity $(1 + s)/2$ and not $s$, unlike the other three methods.

The derivation needs vectors, unit lengths and the dot product. Single and complete linkage need only a table of similarities, however it was computed.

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

**Example (the same three points under single linkage).** Single linkage produces no inversion on these three points. It also merges $d_1$ and $d_2$ first, at 4. It then scores $d_3$ against $\{d_1, d_2\}$ by the nearer of the two points, about 4.12, so the second merge sits above the first. Complete and average linkage give the same 4.12 here, since $d_3$ is equally far from both points.

That fits the monotonicity of single, complete and average linkage proved above. With dot-product similarity, centroid linkage coincides with cross-pair average linkage, by the identity proved under the list of linkages. The proof of monotonicity carries over to similarities with every inequality reversed, so centroid linkage in that form is monotone. The inversion belongs to centroids compared by Euclidean distance.

**Example (a common misstatement).** "Centroid clustering is not monotonic" needs its measure stated. With centroids compared by Euclidean distance the three points above invert, at heights 4 and then 3.6. With centroids compared by dot product, the similarity of two clusters is the average over cross pairs, and no inversion can occur.

## Chaining and outliers

Single linkage has a well-known weakness, **chaining**. Because one close pair is enough to merge two clusters, a sequence of documents each similar to the next can join documents at the two ends that have nothing in common.

The example shows it at small scale. Single linkage puts $a$ and $e$ in one cluster although they are 5.7 apart, farther than $e$ is from $f$, because each link along the chain is at most 2. Single-link clusters tend to be long and straggly. On text, single linkage can grow one giant cluster that absorbs documents one at a time. The textbook's 30-story example ends with eleven merges that each add a single document or a pair (Manning, Raghavan, and Schütze, 2008, §17.2), and all 30 Reuters samples below end in one giant cluster. Single-link HAC is equivalent to building a minimum spanning tree of the documents and removing its longest edges; the subsection after the figure proves it.

{{figure: chaining.svg | Sixty-one points: two round groups joined by a thin line of points, and two points far above. Compare the panels, each cut into two clusters: single link merges both groups through the line and leaves only the two far points apart, while complete and average link separate the two groups, dividing the line between them and putting the far points with the right-hand group.}}

Complete linkage avoids chaining. It prefers compact clusters with small diameters, but it is sensitive to outliers. A single document far from the rest greatly increases the diameter of any cluster it could join, and can change the whole clustering. In the example, $f$ does this by pulling $d$ and $e$ away from $c$. Average linkage is a compromise between the two. Manning, Raghavan, and Schütze (2008, §17.5) recommend group-average clustering for documents, because it suffers from neither chaining, nor sensitivity to outliers, nor inversions. They name two exceptions. Documents that are not vectors cannot use it and should be clustered with complete linkage. Tasks that depend on local structure, such as detecting the first story about an event or finding duplicates, suit single linkage.

### Single linkage and the minimum spanning tree

Single linkage's chains have an exact description. Treat the documents as the points of a graph, with an edge between every two documents whose weight is their distance. A **spanning tree** is a set of $N - 1$ edges that connects all $N$ points. A **minimum spanning tree** is one whose weights add up to the least possible total.

Kruskal's (1956) algorithm builds one. It goes through the edges from lightest to heaviest and keeps an edge whenever its two ends are not yet connected by the edges already kept. Here is the idea of the equivalence in one sentence: the groups of points connected by Kruskal's kept edges are the single-link clusters, and the next edge Kruskal keeps is the next single-link merge.

**Claim.** Single-link HAC and Kruskal's algorithm, breaking ties the same way, make the same choices. The $m$-th single-link merge joins the two clusters containing the ends of the $m$-th edge Kruskal keeps, at a height equal to that edge's weight.

**Proof.** By induction on $m$, we show that after $m$ steps the single-link clusters are the connected groups of Kruskal's kept edges. Before any step, both are the $N$ single points. Suppose the two agree after $m$ steps.

Kruskal's next kept edge is the lightest edge whose ends are not yet connected. Every lighter edge was already kept or skipped, and an edge is skipped only when its ends are already connected. Ends that are connected stay connected, so a skipped edge is never kept later. By the induction hypothesis, "not yet connected" means "in two different clusters". So Kruskal keeps the lightest edge that runs between two different clusters.

Single linkage merges the two clusters at the smallest single-link distance. The single-link distance of two clusters is the weight of the lightest edge between them. So the smallest single-link distance over all pairs of clusters is the weight of the lightest edge between any two different clusters. That is the same edge, and the merge height is its weight. Keeping the edge connects exactly the two groups that the merge joins, so the two still agree after $m + 1$ steps. $\blacksquare$

It remains to see that Kruskal's $N - 1$ kept edges form a minimum spanning tree, which is the classical correctness proof of the algorithm.

**Claim.** At every step, the edges Kruskal has kept are contained in some minimum spanning tree.

**Proof.** With no edges kept, the claim holds for any minimum spanning tree. Suppose the kept edges $F$ are contained in a minimum spanning tree $T$, and Kruskal next keeps the edge $e$, which joins the connected groups $A$ and $B$ of $F$. If $e$ is in $T$, we are done. Otherwise, adding $e$ to $T$ closes a cycle, because $T$ already connects the ends of $e$. The cycle leaves $A$ along $e$, so it must return to $A$ along another edge $e'$ with one end in $A$ and one outside. The edge $e'$ is not in $F$, because no edge of $F$ leaves the group $A$. Its ends are in different groups, so Kruskal could have kept it, and Kruskal chose $e$ as the lightest such edge. So the weight of $e$ is at most that of $e'$. Replacing $e'$ by $e$ in $T$ gives a set of $N - 1$ edges that still connects every point, since any path that used $e'$ can go round the rest of the cycle. Its total weight is no larger than that of $T$. It is therefore a minimum spanning tree, and it contains $F$ and $e$. $\blacksquare$

At the end Kruskal has kept $N - 1$ edges contained in a minimum spanning tree, which has only $N - 1$ edges, so they are that tree. Two consequences follow. The single-link merge heights are the weights of a minimum spanning tree's edges in increasing order. Cutting the single-link dendrogram into $K$ clusters is the same as deleting the $K - 1$ heaviest edges of the tree, because that undoes the last $K - 1$ merges. Gower and Ross (1969) showed that a minimum spanning tree holds everything needed for the single-link clustering. The course text poses the connection as its Exercise 17.5.

**Example (the six points).** The minimum spanning tree of the six points is the path $a$–$b$–$c$–$d$–$e$–$f$, with total weight 9.5. Kruskal keeps $a$–$b$ at 1, $d$–$e$ at 1.2, $b$–$c$ at 1.5, $c$–$d$ at 2 and $e$–$f$ at 3.8, and skips every other edge. Those five weights are the single-link merge heights of the worked example, in the same order. Deleting the heaviest edge, $e$–$f$, leaves $\{a, b, c, d, e\}$ and $\{f\}$, the two-cluster cut of the single-link tree. The script checks the tree against SciPy's minimum-spanning-tree routine, here and on 30 random sets of 20 points.

## Cost

Naive HAC computes all $N^2$ document similarities, then at each of $N - 1$ merges scans every pair of clusters for the most similar. With $m$ clusters left, a scan looks at about $m^2/2$ pairs. Adding this up for $m = N, N - 1, \dots, 2$ gives about $N^3/6$ comparisons, $O(N^3)$ in total.

The **priority-queue algorithm** avoids the repeated scans (Manning, Raghavan, and Schütze, 2008, §17.2.1). Each cluster keeps its similarities to all other clusters in a priority queue, so its best partner is always at the front.

1. Build one queue per document, holding its similarities to the other $N - 1$ documents: $O(N^2 \log N)$ in all, or $O(N^2)$ with a heap built in linear time.
2. To find the next merge, look at the front of each of the at most $N$ queues and take the best: $O(N)$.
3. After merging $i$ and $j$, go through every other cluster $k$: delete its entries for $i$ and $j$, compute the distance to the new cluster with the update rule above, and insert it. That is a constant number of queue operations for each of up to $N$ clusters. With a priority queue that supports deleting any entry in $O(\log N)$, such as an indexed heap or a balanced search tree, the cost is $O(N \log N)$ per merge. The new cluster gets a fresh queue built from the same values.

With $N - 1$ merges, the total is $O(N^2 \log N)$. In the example, $c$'s queue starts as $b$ 1.5, $d$ 2, $a$ 2.5, $e$ 3.2, $f$ 7, nearest first. When $a$ and $b$ merge, the entries for $a$ and $b$ are deleted and one for $\{a, b\}$ is inserted. Under single linkage it is inserted at 1.5 and goes to the front. Under complete linkage it is inserted at 2.5 and goes behind $d$.

Single linkage can be done in $O(N^2)$. It has a property the others lack, which the textbook calls **best-merge persistence**: if $j$ is the best partner of $k$, and $j$ then merges with some other cluster, the merged cluster is still the best partner of $k$. It is therefore enough to remember one best partner per cluster instead of a whole queue (Manning, Raghavan, and Schütze, 2008, §17.2.1).

**Claim.** Under single linkage, let $j$ be a nearest cluster to $k$, so that $D_{kj} \le D_{k\ell}$ for every other cluster $\ell$. If $j$ merges with a cluster $i \ne k$, then $i \cup j$ is a nearest cluster to $k$, at the same distance $D_{kj}$.

**Proof.** The single-link update rule gives $D_{k, i \cup j} = \min(D_{ki}, D_{kj})$. Since $j$ is nearest to $k$, $D_{kj} \le D_{ki}$, so the minimum is $D_{kj}$. The distance from $k$ to every cluster $\ell$ other than $i$ and $j$ is unchanged by the merge, and it was at least $D_{kj}$. So no cluster is nearer to $k$ than $i \cup j$. $\blacksquare$

Two other cases complete the bookkeeping. A merge of two clusters $i$ and $\ell$, both different from $j$ and $k$, produces a cluster at distance $\min(D_{ki}, D_{k\ell}) \ge D_{kj}$ from $k$, so $j$ stays nearest. When $k$ itself merges with a cluster $i$, the distance from the new cluster to each other cluster $\ell$ is $\min(D_{k\ell}, D_{i\ell})$, one minimum of two stored values per cluster. Its nearest cluster is then found by scanning those $N$ or fewer new values. In every case the work is $O(N)$ per merge: one pass to update the merged row, and one scan for the merged cluster's best partner. Every other cluster keeps its stored best partner, or replaces it by the merged cluster, by the claim and the case above. Over $N - 1$ merges that is $O(N^2)$ (Manning, Raghavan, and Schütze, 2008, Figure 17.9).

**Example (complete linkage loses its best partner).** In the worked example, the first complete-link merge changes $c$'s best partner from $b$ to $d$. Before any merge, $c$'s nearest point is $b$, at 1.5; $d$ is second, at 2. Then $a$ and $b$ merge, at height 1. Under complete linkage the distance from $c$ to $\{a, b\}$ is $\max(2.5, 1.5) = 2.5$, which is more than the 2 from $c$ to $d$. So the cluster that absorbed $c$'s best partner is no longer $c$'s best partner. Under single linkage the distance from $c$ to $\{a, b\}$ is $\min(2.5, 1.5) = 1.5$, and $\{a, b\}$ remains nearest, as the claim says. Complete linkage therefore needs the whole queue: after a merge, a cluster's new best partner can be any cluster. Problem 2 of the worked problems gives a counterexample for group-average and centroid clustering.

In practice the difference matters less than the notation suggests. All these algorithms compute $O(N^2)$ document similarities, and computing a similarity between two documents costs far more than a comparison inside a queue. They also keep the $N \times N$ similarity matrix, so memory is quadratic as well.

That cost decides when HAC can be used. For the few hundred results of a query, it is fast: 600 documents have about 180,000 distinct pairs. A collection of a million documents is another matter. Its similarity matrix has $5 \times 10^{11}$ distinct pairs, about 2 terabytes at four bytes each, and k-means, linear in $N$, is the practical choice. A common hybrid clusters a sample with HAC, uses the resulting clusters as starting centroids, and runs k-means on the whole collection. The Buckshot algorithm of Scatter/Gather works this way (Cutting, Karger, Pedersen, and Tukey, 1992).

## Comparison on Reuters

Six points showed how the linkages differ, and the difference is larger on real text. The four methods were compared on a random sample of 600 stories from the six-category Reuters collection of [[k-means-in-practice|K-means in practice]], with the same TF-IDF vectors. About half of the sample is in the large `earn` category. Each dendrogram was cut into six clusters, and the lowest-RSS of ten k-means++ runs on the same sample was taken for comparison. The measures are defined in [[clustering-evaluation|evaluating clusterings]].

The first table reports one sample, drawn with a fixed seed, so that its clusters can be examined one by one. Differences of a few hundredths between its rows carry no weight. The second table, further down, repeats the comparison on 30 samples.

**Example (what the chaining figure predicts).** Judging from the chaining figure, single linkage should do worst when its tree is cut into six clusters, with one giant cluster and a few stragglers. The table confirms it. It also shows that complete linkage did nearly as badly, for a reason the six points could not reveal.

| Method | Purity | NMI | Rand index | Cluster sizes |
|---|---|---|---|---|
| Single linkage | 0.523 | 0.018 | 0.379 | 595, 1, 1, 1, 1, 1 |
| Complete linkage | 0.532 | 0.036 | 0.394 | 577, 9, 5, 4, 3, 2 |
| Average (centroid) linkage | 0.725 | 0.369 | 0.689 | 308, 261, 9, 9, 8, 5 |
| K-means | 0.753 | 0.409 | 0.691 | |

Single linkage chained almost everything into one cluster and left five individual stories apart at the top of the tree. That is the behavior of the chaining figure, at scale. Its NMI of 0.018 says the clusters carry almost no information about the categories.

Complete linkage ran into a property of sparse text vectors. Many pairs of stories share no terms and have similarity exactly zero. Once clusters grow, nearly every pair of clusters contains such a pair. The last 27 merges before the six-cluster cut all took place at complete-link similarity zero. So which clusters merged, and the six-cluster cut, were decided by how ties were broken, not by the data.

The script's tie rule is this. It keeps the cluster similarities in a table with one row per cluster. A merged cluster stays in the row of its earliest story, in the order the sample was drawn. Among pairs tied for the highest similarity, it takes the first one met when the table is read row by row. That is the pair whose earlier cluster comes first in the sample order, and among those the one with the earliest partner. TF-IDF weights are not negative, so no similarity is below zero. Once the highest complete-link similarity is zero, every remaining pair is therefore tied at zero. The rule then merges the cluster holding the first story of the sample with the next cluster in sample order, again and again. The large complete-link cluster in the table is thus a product of the sample's random order. Another tie rule would give other clusters at this level.

In both cases the cut at six clusters does not reflect the categories, though the trees may hold sensible groups at lower levels.

Average linkage produced two large clusters and four small ones, with scores close to k-means. K-means was slightly better on all three measures in this sample. On this sample the choice of linkage mattered far more than the choice between average-link HAC and k-means.

**Thirty samples.** One sample cannot say which of these observations are stable. So the comparison was repeated on 30 samples of 600 stories, drawn with seeds 0 to 29, with the same procedure and the same tie rule. The sample above is seed 0. The table gives the median and the interquartile range of each measure, and of the size of the largest of the six clusters.

| Method | Purity | NMI | Rand index | Largest cluster |
|---|---|---|---|---|
| Single linkage | 0.525 (0.515 to 0.541) | 0.023 (0.017 to 0.025) | 0.379 (0.373 to 0.391) | 595 (594 to 595) |
| Complete linkage | 0.536 (0.525 to 0.551) | 0.051 (0.039 to 0.066) | 0.399 (0.392 to 0.409) | 581 (577 to 585) |
| Average (centroid) linkage | 0.738 (0.720 to 0.753) | 0.394 (0.368 to 0.442) | 0.720 (0.690 to 0.736) | 307 (297 to 316) |
| K-means | 0.729 (0.710 to 0.761) | 0.384 (0.358 to 0.447) | 0.672 (0.648 to 0.689) | 193 (182 to 221) |

The failures of single and complete linkage are stable. Single linkage left at least 590 of the 600 stories in one cluster in all 30 samples. Complete linkage made between 21 and 32 merges at similarity zero before the six-cluster cut in every sample, with a median of 28, so its cut was decided by the tie rule every time.

The ranking of average linkage against k-means in the single sample is not stable. Over the 30 samples the two have nearly the same median purity and NMI. Average linkage had the higher NMI in 16 samples and the higher Rand index in 22. It is also less dependable. In 3 of the 30 samples it put between 569 and 590 stories into one cluster, with NMI between 0.04 and 0.19, while k-means never did. What holds across the samples is the last sentence of the single-sample reading: the choice of linkage mattered far more than the choice between average-link HAC and k-means.

## When to use which

- **Hierarchical clustering** suits small collections, such as a set of search results, and uses that need a hierarchy or an unknown number of clusters. It is deterministic, which makes results reproducible.
- **K-means** suits large collections and uses that need a fixed number of flat clusters. It is fast but depends on its starting point.
- **Group-average linkage** is the default the textbook recommends for documents (§17.5). On the 30 Reuters samples above, the cross-pair average was also the only linkage that came close to k-means. Single linkage is useful mainly for its connection to minimum spanning trees and for finding elongated structures, not for grouping documents by topic.

## Worked problems

The four problems are exercises of chapter 17 of the course text (Manning, Raghavan, and Schütze, 2008), numbered as in the printed book and restated in our own words. The solutions are ours, and the script checks every number in them.

**Problem 1 (Exercise 17.11).** Prove that single-link, complete-link and group-average clustering are monotonic: the similarities $s_1, s_2, \dots, s_{N-1}$ of successive merges satisfy $s_1 \ge s_2 \ge \dots \ge s_{N-1}$.

The exercise is stated with similarities, so HAC merges the pair of clusters with the *largest* similarity. Write $S_{k\ell}$ for the similarity of clusters $k$ and $\ell$. Suppose a step merges $i$ and $j$ at similarity $s = S_{ij}$, the largest similarity between any two clusters present. It is enough to show that every similarity present after the merge is at most $s$, because the next merge takes place at the largest of them. Similarities between two clusters that took no part in the merge are unchanged, so they are at most $s$. That leaves the similarity of each other cluster $k$ to $i \cup j$.

*Single link.* The new similarity is the largest over all cross pairs, $\max(S_{ki}, S_{kj})$. Both arguments are at most $s$, so the maximum is at most $s$.

*Complete link.* The new similarity is the smallest over all cross pairs, $\min(S_{ki}, S_{kj}) \le S_{ki} \le s$.

*Group average.* Here the similarity of two clusters is the mean dot product over all pairs of distinct documents in their union. It is not a function of $S_{ki}$ and $S_{kj}$ alone, so a different argument is needed. For a set of documents $\omega$, write $p(\omega)$ for its number of unordered pairs of distinct documents and $\Sigma(\omega)$ for the sum of the dot products of those pairs. Then $\text{SIM-GA}(\omega_k, \omega_\ell) = \Sigma(\omega_k \cup \omega_\ell) / p(\omega_k \cup \omega_\ell)$. For a single document, $p = 0$ and $\Sigma = 0$.

We prove more than is asked, by induction over the merges. The statement $(\ast)$ is: at every stage, each cluster $\omega$ present satisfies $\Sigma(\omega) \ge t \, p(\omega)$ for every similarity $t$ between two clusters present. In words, every cluster's internal average is at least as large as any merge still on offer. At the start every cluster is a single document, and $(\ast)$ reads $0 \ge 0$.

Suppose $(\ast)$ holds and the step merges $i$ and $j$ at the largest similarity $s$. Take another cluster $k$. Every pair of documents in $i \cup j \cup k$ lies within one of the three clusters or crosses between two of them. Adding the pairs of $i \cup j$, $i \cup k$ and $j \cup k$ counts each crossing pair once and each pair within a cluster twice. So

$$\Sigma(i \cup j \cup k) = \Sigma(i \cup j) + \Sigma(i \cup k) + \Sigma(j \cup k) - \Sigma(i) - \Sigma(j) - \Sigma(k),$$

and the same identity holds with $p$ in place of $\Sigma$. Now bound each term. First, $\Sigma(i \cup j) = s \, p(i \cup j)$ by the definition of $s$. Next, $\Sigma(i \cup k) \le s \, p(i \cup k)$ and $\Sigma(j \cup k) \le s \, p(j \cup k)$, because $s$ is the largest similarity present. Finally, $\Sigma(i) \ge s \, p(i)$, $\Sigma(j) \ge s \, p(j)$ and $\Sigma(k) \ge s \, p(k)$ by $(\ast)$. Therefore

$$\Sigma(i \cup j \cup k) \le s \, \big[ p(i \cup j) + p(i \cup k) + p(j \cup k) - p(i) - p(j) - p(k) \big] = s \, p(i \cup j \cup k).$$

Dividing by $p(i \cup j \cup k)$ gives $\text{SIM-GA}(i \cup j, k) \le s$. So every similarity present after the merge is at most $s$, and the next merge has $s' \le s$.

It remains to check that $(\ast)$ still holds after the merge. Let $t$ be any similarity now present, so $t \le s$. A cluster $\omega$ that took no part in the merge had $\Sigma(\omega) \ge s \, p(\omega)$, and $s \, p(\omega) \ge t \, p(\omega)$ because $p(\omega) \ge 0$. The new cluster has $\Sigma(i \cup j) = s \, p(i \cup j) \ge t \, p(i \cup j)$. So $(\ast)$ holds at the next stage, and the induction is complete. $\blacksquare$

The script runs group-average clustering on 30 random sets of 12 unit vectors and finds no increase in any sequence of merge similarities. It also checks the pair-count identity for all cluster sizes from 1 to 6.

**Problem 2 (Exercise 17.6).** Show that single-link clustering is best-merge persistent and that group-average and centroid clustering are not.

Single link is best-merge persistent by the claim proved under Cost, read with similarities. If $S_{kj} \ge S_{k\ell}$ for every other cluster $\ell$, and $j$ merges with $i \ne k$, the new similarity is $\max(S_{ki}, S_{kj}) = S_{kj}$. Every other similarity of $k$ is unchanged and at most $S_{kj}$, so $i \cup j$ is a best partner of $k$.

For the other two methods, one counterexample serves both. Take four unit vectors in the plane at angles of 0°, 28°, 58° and 89° from the first axis, and call them $v_1$, $v_2$, $v_3$, $v_4$. The dot product of two unit vectors is the cosine of the angle between them:

| | $v_2$ | $v_3$ | $v_4$ |
|---|---|---|---|
| $v_1$ | 0.8829 | 0.5299 | 0.0175 |
| $v_2$ | | 0.8660 | 0.4848 |
| $v_3$ | | | 0.8572 |

Between single documents every method uses the dot product itself. The largest entry is $v_1 \cdot v_2 = 0.8829$, so the first merge joins $v_1$ and $v_2$ under every method. Before that merge, the best partner of $v_3$ is $v_2$, at 0.8660, ahead of $v_4$ at 0.8572. After it, the similarity of $v_3$ to the merged cluster $\{v_1, v_2\}$ is:

- single link: $\max(0.5299, 0.8660) = 0.8660$, still ahead of $v_4$;
- group average: the mean over the three pairs of $\{v_1, v_2, v_3\}$, $(0.8829 + 0.8660 + 0.5299) / 3 \approx 0.7596$;
- centroid: the dot product of $v_3$ with the centroid of $v_1$ and $v_2$, which is the mean over the two cross pairs, $(0.5299 + 0.8660) / 2 \approx 0.6980$.

Both 0.7596 and 0.6980 are below $v_3 \cdot v_4 = 0.8572$. Under group-average and centroid clustering the best partner of $v_3$ is now $v_4$, not the cluster that absorbed its former best partner. So neither method is best-merge persistent. The cause is the distant $v_1$: averaging brings its low similarity to $v_3$ into the score, while single link ignores it.

**Problem 3 (Exercise 17.10).** For single-link clustering of $N$ points on a line, show that only about $N$ similarities need to be computed, and find the overall complexity.

Only the $N - 1$ distances between neighboring points are needed, and the whole clustering costs $O(N \log N)$. We work with distances and assume the points are distinct.

*Claim.* At every step, the closest two points that lie in different clusters are neighbors on the line: no other point lies between them.

*Proof.* Let $x < z$ be points in different clusters with a point $y$ strictly between them. The point $y$ cannot be in the cluster of $x$ and also in the cluster of $z$, since those differ. If $y$ is not in the cluster of $x$, then $x$ and $y$ are in different clusters at distance $y - x < z - x$. Otherwise $y$ is not in the cluster of $z$, and $y$ and $z$ are in different clusters at distance $z - y < z - x$. Either way $x$ and $z$ are not the closest such pair. $\blacksquare$

The single-link distance between two clusters is the distance of their closest cross pair. So each merge joins the clusters of two neighboring points, at a height equal to the gap between them. After the merge those two neighbors share a cluster, so that gap is never used again. There are $N - 1$ merges and $N - 1$ gaps, so every gap is used exactly once. Single-link merge heights never decrease, as proved above, so the merges are the gaps in increasing order.

The algorithm follows. Sort the points, $O(N \log N)$. Compute the $N - 1$ gaps between neighbors, $O(N)$, in place of the $N(N - 1)/2$ distances of the general case. Sort the gaps, $O(N \log N)$, and report them in that order as the merges. Equal gaps may be taken in any order, as a tie rule decides. The merge for a gap joins the clusters that contain the two points on either side of it. A union-find structure names those clusters in near-constant time per merge, so the total stays within the bound. The total is $O(N \log N)$, against $O(N^2)$ for single linkage in general.

On the six points the gaps are 1, 1.5, 2, 1.2 and 3.8, from left to right. Sorted, they are 1, 1.2, 1.5, 2 and 3.8, the single-link merge heights of the worked example. Five distances were needed, not all 15. The script confirms the same on 30 random sets of 40 points. In the terms of the minimum spanning tree, the claim says that the tree of points on a line is the path through them in order.

**Problem 4 (Exercise 17.9).** A run of HAC finds that, among the clusterings in its tree, the one with $K = 7$ clusters scores highest on some chosen measure of quality. Is it the highest-scoring clustering among all clusterings with seven clusters?

Not in general. The tree contains exactly one clustering with seven clusters, the one left after $N - 7$ merges. Comparing it with the other levels of the same tree says nothing about the many other ways to form seven clusters. HAC is greedy: each merge is the best available at that moment and is never undone, so a clustering that requires separating two documents merged early is out of reach. There is one exception, proved next. Two small cases after it show a better clustering of the same size outside the tree when the exception does not apply.

*The exception: single link judged by its own measure.* The course text (§17.5) defines the combination similarity of a cluster for single link without reference to any merges. Divide the cluster into two parts in every possible way, take for each division the largest similarity between a document of one part and a document of the other, and take the smallest of those values. A singleton scores 1, and a clustering scores the smallest value among its clusters. In other words, a cluster scores above $t$ exactly when its documents are connected by pairs of similarity above $t$. If they are, every division is crossed by such a pair. If they are not, the division into one connected piece and the rest has no crossing pair above $t$.

Assume all pairwise similarities are distinct and below 1. Let $s$ be the similarity of the last merge that produces the single-link level with $K$ clusters. Single link merges pairs in decreasing order of similarity, skipping pairs already in one cluster, as the minimum spanning tree section showed. So the clusters of that level are the groups connected by pairs of similarity at least $s$, and the level scores at least $s$. It scores exactly $s$, because the two clusters joined at $s$ have no closer pair between them. Now take any clustering with at most $K$ clusters and suppose it scores above $s$. Then each of its clusters is connected by pairs of similarity above $s$. Those pairs connect the documents into the single-link level just before the merge at $s$, which has $K + 1$ groups. Each cluster lies inside one group, so there are at least $K + 1$ clusters, a contradiction. Hence no clustering with at most $K$ clusters scores above $s$, and the single-link level is the best of its size on this measure. The course text proves the same by induction on $K$ (Manning, Raghavan, and Schütze, 2008, §17.5). It adds that this is optimality for a criterion that rewards chains, which is often not the one wanted. For complete link and group average, judged by their own measures, the tree can miss the best clustering, as the text's four points show next.

*Complete linkage and diameter.* Complete linkage aims at clusters of small diameter, the largest distance between two members. Take four points on a line at 1, 4, 5 and 8, spaced like the four points of the textbook's example in §17.5. Complete linkage first merges 4 and 5, at distance 1. The next candidates are $\{4, 5\}$ with 1 and $\{4, 5\}$ with 8, both at distance 4, and 1 with 8 at distance 7. Whichever of the tied pairs is taken, the two-cluster level has a cluster of diameter 4. The clustering $\{1, 4\}$, $\{5, 8\}$ has diameters 3 and 3. It is better by complete linkage's own measure, and the tree cannot contain it, because 4 and 5 were joined at the first step.

*The six points and RSS.* Score a clustering by its RSS, lower being better. The two-cluster level of the single-link and average-link trees is $\{a, b, c, d, e\}$ and $\{f\}$. The first cluster has centroid $13.7 / 5 = 2.74$, and the RSS is 22.45. The clustering $\{a, b, c\}$, $\{d, e, f\}$ has RSS 16.79, the lowest of all 31 two-way divisions, as the divisive trace found. On these points the complete-link tree does contain it. So the same measure can favor one tree over another, and no tree is guaranteed to hold the best clustering of a given size.

## What we have learned

Hierarchical agglomerative clustering merges the two closest clusters until one remains, and records the merges as a dendrogram that holds a flat clustering at every level. Divisive clustering builds a tree from the top by repeated splitting. The linkage decides the agglomerative tree. On the six points, single and complete linkage parted ways at the fourth merge. Single, complete and average linkage never lower the merge height, which follows from their update rules. Centroids compared by Euclidean distance can invert the tree. Single-link merges are the edges of a minimum spanning tree taken in order of weight, which explains chaining. Priority queues bring the cost down to $O(N^2 \log N)$, and best-merge persistence brings single linkage down to $O(N^2)$, but the quadratic similarity matrix limits HAC to small collections. On one sample of 600 Reuters stories, single and complete linkage failed for different reasons, and average linkage came close to k-means.

This closes the unit on clustering. Every collection in it, Cranfield and Reuters, was already in hand. On the web, a collection has to be gathered first: a program fetches every page, follows its links, and decides what to fetch next without overloading anyone's server. [[what-a-web-crawler-does|What a web crawler does]] begins the next unit, on web crawling, and describes how such a program works.

The worked example, the inversion, the divisive trace, the proofs' numerical checks and the worked problems are recomputed by `tools/experiments/clustering/hac_toy.py`, the single-sample Reuters comparison by `tools/experiments/clustering/reuters_kmeans.py`, and the 30 samples by `reuters_hac_samples.py`, in the site repository.

## References

- Cutting, D. R., Karger, D. R., Pedersen, J. O., and Tukey, J. W. (1992). Scatter/Gather: A cluster-based approach to browsing large document collections. In *Proceedings of SIGIR 1992*, 318–329.
- Gower, J. C., and Ross, G. J. S. (1969). Minimum spanning trees and single linkage cluster analysis. *Applied Statistics*, 18(1), 54–64.
- Kruskal, J. B. (1956). On the shortest spanning subtree of a graph and the traveling salesman problem. *Proceedings of the American Mathematical Society*, 7(1), 48–50.
- Lance, G. N., and Williams, W. T. (1967). A general theory of classificatory sorting strategies: 1. Hierarchical systems. *The Computer Journal*, 9(4), 373–380.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 17. Cambridge University Press.
- Milligan, G. W. (1979). Ultrametric hierarchical clustering algorithms. *Psychometrika*, 44(3), 343–346.
- Steinbach, M., Karypis, G., and Kumar, V. (2000). A comparison of document clustering techniques. In *KDD Workshop on Text Mining*.
