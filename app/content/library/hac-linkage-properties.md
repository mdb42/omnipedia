---
title: Linkage Properties of Agglomerative Clustering
summary: Why the linkages of hierarchical agglomerative clustering behave as they do, with proofs, on six points on a line. The distance-update rules and Lance and Williams's general form; merge heights that never decrease under single, complete and average linkage; group-average similarity from one vector sum per cluster; centroid linkage's subtracted term and the inversion it allows; single linkage as a minimum spanning tree; the priority-queue algorithm and best-merge persistence; and three exercises of Manning, Raghavan and Schütze solved in full, among them single linkage on a line in O(N log N).
tags: information retrieval, clustering, hierarchical clustering, proofs, algorithms
parent: text-clustering
---

Under single, complete and average linkage, agglomerative clustering never merges lower than before, because each linkage's updated distance to a merged cluster is at least the smaller of the two it replaces. Group-average clustering is also monotonic, needing one vector sum per cluster of unit vectors. Centroid linkage with Euclidean distance can invert the tree (three points merge at 4, then 3.6); with dot products it cannot. Single-link merges are minimum-spanning-tree edges, lightest first. Priority queues give $O(N^2 \log N)$ time; single linkage, alone of the four in keeping each cluster's best partner, needs $O(N^2)$, or $O(N \log N)$ on a line. Limits: every linkage computes $\Theta(N^2)$ similarities, which Manning, Raghavan and Schütze argue keeps the $\log N$ penalty small and rules out a million documents; they know no high-dimensional analogue of the line method.

Six points on a line, clustered from the bottom up, give trees whose merges climb. The method, hierarchical agglomerative clustering (HAC), merges the two closest clusters again and again. The points sit at $a = 0$, $b = 1$, $c = 2.5$, $d = 4.5$, $e = 5.7$ and $f = 9.5$, and the distance between two points is the difference of their positions. Single linkage merges them at heights 1, 1.2, 1.5, 2 and 3.8, complete linkage at 1, 1.2, 2.5, 5 and 9.5, and average linkage at 1, 1.2, 2, 3.93 and 6.76: each merge sits at least as high as the one before. Three points in the plane, at $(0, 0)$, $(4, 0)$ and $(2, 3.6)$, break the pattern under centroid linkage with Euclidean distance. The first two merge at distance 4, and their centroid is then only 3.6 from the third, so the second merge sits below the first.

The **linkage** is the rule that turns distances between documents into a distance between clusters. [[hierarchical-clustering|Hierarchical Clustering]] defines the four used here: single (the closest cross pair), complete (the farthest cross pair), average (the mean over cross pairs, with the group-average variant of Manning, Raghavan and Schütze (2008, §17.3, eq. 17.1, p. 389) taken over all pairs of the merged cluster) and centroid (the distance or similarity of the two centroids). What separates the six points from the three is each linkage's **update rule**, which computes the distance from any cluster to a newly merged cluster from distances already known. Under single, complete and average linkage that distance never falls below the smaller of the two distances it replaces; centroid linkage with squared Euclidean distance subtracts a term, and its tree can invert. Whether merge heights can fall, how fast the clustering runs and whether a cluster's best partner survives a merge all turn on that rule. The first matters most for reading a tree. Manning, Raghavan and Schütze call monotonic merging a "fundamental assumption in HAC" (§17.1, p. 378). An inversion, they write, contradicts the assumption that the best merge was chosen at each step (p. 378) and "that small clusters are more coherent than large clusters" (§17.4, p. 392).

This page assumes the HAC algorithm, the four linkages and dendrograms as [[hierarchical-clustering|Hierarchical Clustering]] presents them, and the dot product of unit-length vectors as [[cosine-similarity|Cosine Similarity]] presents it. It is the home of the proofs about the linkages: the update rules, monotonic merge heights, the group-average vector-sum formula, centroid inversions, single linkage as a minimum spanning tree, and the cost of HAC with best-merge persistence. It follows Manning, Raghavan and Schütze (2008, §§17.1–17.4, 17.8–17.10), with Kruskal (1956) for the minimum spanning tree and Gower and Ross (1969) for its link to single linkage. The page's computed numbers, and numerical checks of its proofs, come from `tools/experiments/clustering/hac_toy.py` in the site's repository, the script shared with [[hierarchical-clustering|Hierarchical Clustering]]; the figure is drawn by `tools/figures/hierarchical-clustering.py`.

## Updating cluster distances after a merge

After hierarchical agglomerative clustering (HAC) merges two clusters $i$ and $j$, it needs the distance from the new cluster $i \cup j$ to every other cluster $k$. Recomputing each from all document pairs would be slow. Single, complete and average linkage each have a rule that uses only the distances already known, with $D$ for a distance and $n_i$, $n_j$ for the sizes of $i$ and $j$:

| Linkage | Distance from $k$ to the merged cluster $i \cup j$ |
|---|---|
| Single | $\min(D_{ki}, D_{kj})$ |
| Complete | $\max(D_{ki}, D_{kj})$ |
| Average | $\dfrac{n_i D_{ki} + n_j D_{kj}}{n_i + n_j}$ |

All three rules follow from one observation: the cross pairs between $k$ and $i \cup j$ are the cross pairs with $i$ together with those with $j$. The smallest of all of them is the smaller of the two minima, and the largest is the larger of the two maxima. For the average, $k$ has $n_k n_i$ cross pairs with $i$ and $n_k n_j$ with $j$, so the mean over all of them is the size-weighted mean of the two averages.

**Example (the six points).** On the six points at 0, 1, 2.5, 4.5, 5.7 and 9.5, average linkage merges $\{a, b, c\}$ with $\{d, e\}$ fourth. Just before that merge, the average distance from $f$ to $\{a, b, c\}$ is $(9.5 + 8.5 + 7)/3 = 25/3 \approx 8.33$, and from $f$ to $\{d, e\}$ it is $(5 + 3.8)/2 = 4.4$. The rule gives the distance from $f$ to the merged five points as $(3 \times 25/3 + 2 \times 4.4)/5 = (25 + 8.8)/5 = 6.76$, which is the height of the last average-link merge.

Rules of this kind were scattered across separately programmed methods until Lance and Williams (1967) showed that the five conventional strategies are "special cases of a single linear system containing four parameters" (abstract). Lance (1980) later recalled the difficulty: in the late 1950s and early 1960s each new grouping method had to be programmed specially, and it "was becoming impossible to see the wood for the trees". In the notation of this page, their system reads

$$D_{k, i \cup j} = \alpha_i D_{ki} + \alpha_j D_{kj} + \beta D_{ij} + \gamma \, \lvert D_{ki} - D_{kj} \rvert .$$

Lance (1980) gives two settings. Nearest neighbor, which is single linkage, has $\alpha_i = \alpha_j = \tfrac{1}{2}$, $\beta = 0$ and $\gamma = -\tfrac{1}{2}$; indeed $\tfrac{1}{2}(x + y) - \tfrac{1}{2}\lvert x - y \rvert = \min(x, y)$. The squared-Euclidean-distance method has $\alpha_i = n_i/n$, $\alpha_j = n_j/n$, $\beta = -\alpha_i \alpha_j$ and $\gamma = 0$, where $n = n_i + n_j$; these match the centroid rule derived below (the identification is this page's: Lance names the method by its distance, not as centroid linkage). Two more settings follow from the table by the same kind of arithmetic (this page's, not Lance's): complete linkage is $\gamma = +\tfrac{1}{2}$ with the same $\alpha$ and $\beta$ as single linkage, and average linkage is $\alpha_i = n_i/n$, $\alpha_j = n_j/n$, $\beta = \gamma = 0$. Among the four, only the centroid rule has a negative $\beta$, a term that pulls the new distance down by an amount set by how far apart the merged clusters were. Of the four rules, the three without it never let merge heights fall, as the next proof shows, and an example below shows that the centroid rule can.

### Why merge heights never decrease

The three rules in the table share one property: each returns a value at least as large as the smaller of $D_{ki}$ and $D_{kj}$, and both of those were at least the height of the merge just made. So no later merge can come lower.

**Claim.** Under single, complete or cross-pair average linkage, the merge heights of HAC satisfy $h_1 \le h_2 \le \dots \le h_{N-1}$.

**Proof.** Suppose a step merges clusters $i$ and $j$ at height $h = D_{ij}$. HAC merges the closest pair, so $h$ is the smallest distance between any two clusters present at that step. In particular $D_{ki} \ge h$ and $D_{kj} \ge h$ for every other cluster $k$, and $D_{k\ell} \ge h$ for every pair of other clusters $k$ and $\ell$.

After the merge, the distances between clusters are of two kinds. Those between two clusters that took no part in the merge are unchanged, so they are still at least $h$. Those from a cluster $k$ to the new cluster $i \cup j$ come from the update rule:

- single: $\min(D_{ki}, D_{kj}) \ge h$, because both arguments are at least $h$;
- complete: $\max(D_{ki}, D_{kj}) \ge \min(D_{ki}, D_{kj}) \ge h$;
- average: a weighted mean with positive weights $n_i / (n_i + n_j)$ and $n_j / (n_i + n_j)$ that add to 1 is at least the smaller of the two values, so it is at least $\min(D_{ki}, D_{kj}) \ge h$.

So every distance present after the merge is at least $h$. The next merge takes place at the smallest of them, so its height is at least $h$. Applying this at every step gives the chain of inequalities. $\blacksquare$

The script checks the claim on the six points and, with SciPy's implementation, on 30 random sets of 25 points for each of the three linkages. It also runs the three update rules themselves on 30 random sets of 12 points each, checking every updated distance against its definition and every sequence of heights. The proof used only one property of a rule: the new distance is never below $\min(D_{ki}, D_{kj})$. A rule with a negative $\beta$ can lack it, and the centroid rule does.

### Group-average similarity from vector sums

Group-average clustering scores a candidate merge by the mean dot product over all pairs of distinct documents in the merged cluster, so computed naively each score costs one dot product per pair. Manning, Raghavan and Schütze (2008, §17.3, pp. 388–390) avoid that cost by a route other than an update rule: the squared length of a cluster's vector sum already contains every pairwise dot product, so one vector sum per cluster is enough.

**The formal version.** Let the documents be unit vectors, so each has dot product 1 with itself. Let clusters $\omega_i$ and $\omega_j$ hold $N_i$ and $N_j$ documents, and write $n = N_i + N_j$ for the size of the merged cluster $\omega = \omega_i \cup \omega_j$. It has $n(n - 1)$ ordered pairs of distinct documents. The group-average similarity is the mean dot product over those pairs (the textbook's eq. 17.1):

$$\text{SIM-GA}(\omega_i, \omega_j) = \frac{1}{n(n - 1)} \sum_{\vec{d}_m \in \omega} \; \sum_{\substack{\vec{d}_\ell \in \omega \\ \ell \ne m}} \vec{d}_m \cdot \vec{d}_\ell .$$

Counting each pair in both orders does not change the mean, because $\vec{d}_m \cdot \vec{d}_\ell = \vec{d}_\ell \cdot \vec{d}_m$. Now let $\vec{s} = \sum_{\vec{d}_m \in \omega} \vec{d}_m$ be the vector sum of the merged cluster. Expanding its dot product with itself, term by term, gives every ordered pair, including each document paired with itself:

$$\vec{s} \cdot \vec{s} = \sum_{m} \sum_{\ell} \vec{d}_m \cdot \vec{d}_\ell = \sum_{m} \sum_{\ell \ne m} \vec{d}_m \cdot \vec{d}_\ell + \sum_{m} \vec{d}_m \cdot \vec{d}_m = \sum_{m} \sum_{\ell \ne m} \vec{d}_m \cdot \vec{d}_\ell + n .$$

The last step uses the unit lengths: the $n$ self-similarities are 1 each. Solving for the double sum and dividing by $n(n - 1)$:

$$\text{SIM-GA}(\omega_i, \omega_j) = \frac{\lvert \vec{s} \rvert^2 - n}{n(n - 1)}, \qquad \vec{s} = \vec{s}_i + \vec{s}_j ,$$

where $\vec{s}_i$ and $\vec{s}_j$ are the vector sums of the two clusters. In words: square the length of the combined vector sum, remove the $n$ self-similarities, and divide by the number of ordered pairs. This is the textbook's eq. 17.3 (§17.3, p. 389). Keeping one vector sum per cluster gives each cluster similarity in time that does not depend on the cluster sizes, in place of $N_i N_j$ dot products.

**Example (three unit vectors).** For $\vec{d}_1 = (1, 0)$, $\vec{d}_2 = (0.6, 0.8)$ and $\vec{d}_3 = (0, 1)$, the formula gives the group-average similarity 0.467, the same as averaging the three pairs directly. The pairwise dot products are 0.6, 0.8 and 0, with mean $1.4 / 3 \approx 0.467$. The vector sum is $(1.6, 1.8)$, with squared length $2.56 + 3.24 = 5.8$, and $(5.8 - 3) / (3 \times 2) = 2.8 / 6 \approx 0.467$.

**Example (a common misstatement).** "Group-average similarity is the squared length of the centroid" is true only of the variant that counts self-similarities. Dividing $\vec{s} \cdot \vec{s}$ by all $n^2$ ordered pairs gives $\lvert \vec{s} / n \rvert^2$, the squared length of the centroid. For the three vectors above that is $5.8 / 9 \approx 0.644$, not 0.467. The textbook defines both (eq. 17.3 without self-similarities, eq. 17.4 with them) and prefers the version without, for two reasons (§17.3, p. 390). The self-similarities are a share $1/n$ of the $n^2$ pairs, larger in a small cluster, which favors small clusters. And with self-similarities two documents with similarity $s$ get cluster similarity $(1 + s)/2$ and not $s$, so a pair of documents would score differently than under the other three methods.

The derivation needs vectors, unit lengths and the dot product, and Manning, Raghavan and Schütze note that it rests on the distributivity of the dot product over vector addition and holds for the dot product only (§17.3, p. 389). Single and complete linkage need only a table of similarities, however it was computed. The vector sums have a cost of their own: a sum of many documents is dense. The textbook warns that with dense centroids group-average clustering can take $\Theta(M N^2 \log N)$ time for a vocabulary of $M$ terms, against $\Theta(M_{\text{ave}} N^2 \log N)$ for complete linkage, with $M_{\text{ave}}$ the average number of distinct terms in a document. For large vocabularies complete linkage can then be the faster of the two, unless the centroids are truncated or replaced by sparse medoids (§17.8, p. 398).

### Centroid linkage and inversions

Centroid linkage compared by Euclidean distance is the one linkage here whose merge heights can fall; the reason is a subtracted term in its update rule. With squared Euclidean distances between centroids, the rule is a size-weighted average like average linkage's, minus a term that grows with how far apart the two merged clusters were.

**The formal version.** Write $\vec{\mu}_i$, $\vec{\mu}_j$, $\vec{\mu}_k$ for the centroids of clusters $i$, $j$, $k$, with sizes $n_i$, $n_j$, and let $n = n_i + n_j$. The merged centroid is $\vec{m} = (n_i \vec{\mu}_i + n_j \vec{\mu}_j)/n$, so

$$\vec{\mu}_k - \vec{m} = \frac{n_i}{n} (\vec{\mu}_k - \vec{\mu}_i) + \frac{n_j}{n} (\vec{\mu}_k - \vec{\mu}_j).$$

Squaring, and writing the cross term with $\vec{u} = \vec{\mu}_k - \vec{\mu}_i$ and $\vec{w} = \vec{\mu}_k - \vec{\mu}_j$ as $2\,\vec{u} \cdot \vec{w} = \lvert \vec{u} \rvert^2 + \lvert \vec{w} \rvert^2 - \lvert \vec{u} - \vec{w} \rvert^2$, where $\vec{u} - \vec{w} = \vec{\mu}_j - \vec{\mu}_i$, gives

$$\lvert \vec{\mu}_k - \vec{m} \rvert^2 = \frac{n_i}{n} \lvert \vec{\mu}_k - \vec{\mu}_i \rvert^2 + \frac{n_j}{n} \lvert \vec{\mu}_k - \vec{\mu}_j \rvert^2 - \frac{n_i n_j}{n^2} \lvert \vec{\mu}_i - \vec{\mu}_j \rvert^2.$$

The first two terms are a weighted average, like the average-linkage rule. The third is *subtracted*, and it is large when the two clusters just merged were far apart. These are the parameters Lance (1980) gives for the squared-Euclidean-distance method, $\alpha_i = n_i/n$, $\alpha_j = n_j/n$ and $\beta = -\alpha_i \alpha_j$. The subtracted term can bring the new cluster closer to $k$ than $i$ and $j$ were to each other.

**Example (three points).** Put $d_1 = (0, 0)$, $d_2 = (4, 0)$ and $d_3 = (2, 3.6)$. The closest pair is $d_1$, $d_2$ at distance 4; $d_3$ is $\sqrt{2^2 + 3.6^2} \approx 4.12$ from each. Their centroid is $(2, 0)$, which is only 3.6 from $d_3$. By the formula, $\tfrac{1}{2}(16.96) + \tfrac{1}{2}(16.96) - \tfrac{1}{4}(16) = 12.96 = 3.6^2$. So the second merge happens at a *smaller* distance, 3.6, than the first, 4.

This is an **inversion**: in the dendrogram the second merge line is drawn below the first, and the tree no longer says that clusters merged later are less alike. Manning, Raghavan and Schütze give an example of the same shape, three almost equidistant points with similarity taken as negative distance (§17.4, Figure 17.12, p. 392).

{{figure: inversion.svg | A centroid-linkage inversion. Left: d1 and d2 are the closest pair, 4 apart, but their centroid (the cross) is only 3.6 from d3. Right: the dendrogram; notice that the second merge, at 3.6, sits below the first, at 4.}}

**Example (the same three points under single linkage).** Single linkage produces no inversion on these three points. It also merges $d_1$ and $d_2$ first, at 4. It then scores $d_3$ against $\{d_1, d_2\}$ by the nearer of the two points, about 4.12, so the second merge sits above the first. Complete and average linkage give the same 4.12 here, since $d_3$ is equally far from both points.

With dot-product similarity, centroid linkage cannot invert. The textbook defines centroid similarity as the dot product of the two centroids (eq. 17.5, p. 391). Expanding the two means and using the distributivity of the dot product,

$$\vec{\mu}_i \cdot \vec{\mu}_j = \Big( \frac{1}{n_i} \sum_{\vec{d}_m \in \omega_i} \vec{d}_m \Big) \cdot \Big( \frac{1}{n_j} \sum_{\vec{d}_\ell \in \omega_j} \vec{d}_\ell \Big) = \frac{1}{n_i n_j} \sum_{\vec{d}_m \in \omega_i} \sum_{\vec{d}_\ell \in \omega_j} \vec{d}_m \cdot \vec{d}_\ell ,$$

the mean dot product over cross pairs (eq. 17.6). So with dot products, centroid linkage is cross-pair average linkage on similarities, and its update rule is the size-weighted mean $(n_i S_{ki} + n_j S_{kj})/(n_i + n_j)$, by the same counting of cross pairs that gives the average-linkage rule. Merges now take the *largest* similarity. If a step merges $i$ and $j$ at similarity $s$, then $S_{ki} \le s$ and $S_{kj} \le s$ for every other cluster $k$, so their weighted mean is at most $s$; similarities between clusters untouched by the merge are unchanged and also at most $s$. Every similarity after the merge is therefore at most $s$, and the next merge comes at a similarity no higher. The inversion belongs to centroids compared by Euclidean distance.

**Example (a common misstatement).** "Centroid clustering is not monotonic" needs its measure stated. With centroids compared by Euclidean distance the three points above invert, at heights 4 and then 3.6. With centroids compared by dot product, the similarity of two clusters is the average over cross pairs, and no inversion can occur. The textbook states the claim without the qualification (§17.4, p. 391) just after defining centroid similarity as a dot product, and illustrates it with similarity taken as negative Euclidean distance (Figure 17.12, p. 392).

## Single linkage and the minimum spanning tree

Single linkage's long chains, which [[hierarchical-clustering|Hierarchical Clustering]] calls chaining, have an exact description: single-link HAC builds a minimum spanning tree. Treat the documents as the points of a graph, with an edge between every two documents whose weight is their distance. A **spanning tree** is a set of $N - 1$ edges that connects all $N$ points. A **minimum spanning tree** is one whose weights add up to the least possible total.

The two subjects met from opposite directions. Gower and Ross (1969, §2, pp. 56–57) note that algorithms for the minimum spanning tree were "frequently rediscovered because applications are very diverse", and list them: the shortest wire connecting a set of terminals, telephone lines among 49 cities, and a taxonomic method among others. Kruskal (1956, p. 48) opens by recalling that a typewritten translation "of obscure origin" of Borůvka's paper on the problem had raised some interest. Single-link cluster analysis came from numerical taxonomy, as a sorting of samples at increasing distance thresholds (Gower and Ross, 1969, §3, p. 58). Florek and colleagues had already related the minimum spanning tree to the taxonomic problem of describing how species are related (Florek et al., 1951, as reported by Gower and Ross, 1969, §2, p. 57). Gower and Ross set the connection out for single-link cluster analysis and showed that "all the information required for the SLCA of a set of points is contained in their MST" (summary, p. 54).

Kruskal's algorithm, Construction A of his paper (p. 49), builds a minimum spanning tree. It goes through the edges from lightest to heaviest and keeps an edge whenever its two ends are not yet connected by the edges already kept. The idea of the equivalence in one sentence: the groups of points connected by Kruskal's kept edges are the single-link clusters, and the next edge Kruskal keeps is the next single-link merge.

**Claim.** Single-link HAC and Kruskal's algorithm, breaking ties the same way, make the same choices. The $m$-th single-link merge joins the two clusters containing the ends of the $m$-th edge Kruskal keeps, at a height equal to that edge's weight.

**Proof.** By induction on $m$, we show that after $m$ steps the single-link clusters are the connected groups of Kruskal's kept edges. Before any step, both are the $N$ single points. Suppose the two agree after $m$ steps.

Kruskal's next kept edge is the lightest edge whose ends are not yet connected. Every lighter edge was already kept or skipped, and an edge is skipped only when its ends are already connected. Ends that are connected stay connected, so a skipped edge is never kept later. By the induction hypothesis, "not yet connected" means "in two different clusters". So Kruskal keeps the lightest edge that runs between two different clusters.

Single linkage merges the two clusters at the smallest single-link distance. The single-link distance of two clusters is the weight of the lightest edge between them. So the smallest single-link distance over all pairs of clusters is the weight of the lightest edge between any two different clusters. That is the same edge, and the merge height is its weight. Keeping the edge connects exactly the two groups that the merge joins, so the two still agree after $m + 1$ steps. $\blacksquare$

It remains to see that Kruskal's $N - 1$ kept edges form a minimum spanning tree, which is the classical correctness proof of the algorithm.

**Claim.** At every step of Kruskal's algorithm, the edges kept so far are contained in some minimum spanning tree.

**Proof.** With no edges kept, the claim holds for any minimum spanning tree. Suppose the kept edges $F$ are contained in a minimum spanning tree $T$, and Kruskal next keeps the edge $e$, which joins the connected groups $A$ and $B$ of $F$. If $e$ is in $T$, we are done. Otherwise, adding $e$ to $T$ closes a cycle, because $T$ already connects the ends of $e$. The cycle leaves $A$ along $e$, so it must return to $A$ along another edge $e'$ with one end in $A$ and one outside. The edge $e'$ is not in $F$, because no edge of $F$ leaves the group $A$. Its ends are in different groups, so Kruskal could have kept it, and Kruskal chose $e$ as the lightest such edge. So the weight of $e$ is at most that of $e'$. Replacing $e'$ by $e$ in $T$ gives a set of $N - 1$ edges that still connects every point, since any path that used $e'$ can go round the rest of the cycle. Its total weight is no larger than that of $T$. It is therefore a minimum spanning tree, and it contains $F$ and $e$. $\blacksquare$

At the end Kruskal has kept $N - 1$ edges contained in a minimum spanning tree, which has only $N - 1$ edges, so they are that tree. Two consequences follow. The single-link merge heights are the weights of a minimum spanning tree's edges in increasing order. And cutting the single-link dendrogram into $K$ clusters is the same as deleting the $K - 1$ heaviest edges of the tree, because that undoes the last $K - 1$ merges; Gower and Ross (1969, §3, p. 58) put it as obtaining the clusters at any level by deleting the tree's segments longer than that level. Where several edges tie, any of them may be chosen and the minimum spanning tree need not be unique (§2, p. 57), which is why the claim breaks ties the same way in both algorithms. Manning, Raghavan and Schütze note that their single-link algorithm is similar to Kruskal's (2008, §17.9, p. 399) and pose the connection as Exercise 17.5 (p. 401).

**Example (the six points).** The minimum spanning tree of the six points at 0, 1, 2.5, 4.5, 5.7 and 9.5 is the path $a$–$b$–$c$–$d$–$e$–$f$, with total weight 9.5. Kruskal keeps $a$–$b$ at 1, $d$–$e$ at 1.2, $b$–$c$ at 1.5, $c$–$d$ at 2 and $e$–$f$ at 3.8, and skips every other edge. Those five weights are the single-link merge heights, in the same order. The tree also shows chaining: $a$ and $e$ are 5.7 apart, farther than $e$ is from $f$ (3.8), yet single linkage puts them in one cluster before $f$ joins, because no edge on the path between them is longer than 2. Deleting the heaviest edge, $e$–$f$, leaves $\{a, b, c, d, e\}$ and $\{f\}$, the two-cluster cut of the single-link tree. The script checks the tree against SciPy's minimum-spanning-tree routine, here and on 30 random sets of 20 points.

The proof used the edge weights only to compare them. So any transformation of the distances that keeps their order, such as squaring them, leaves the minimum spanning tree and the single-link merges unchanged and only relabels the heights. Gower and Ross make this point and call it "a very desirable property when the distances are defined rather arbitrarily" (§4, p. 59). One consequence connects the two usual measures for documents: for unit vectors $\vec{x}$ and $\vec{y}$, $\lvert \vec{x} - \vec{y} \rvert^2 = 2 - 2\, \vec{x} \cdot \vec{y}$, so Euclidean distance falls exactly as cosine similarity rises, and single linkage builds the same tree from either. Complete linkage's merges are unchanged by such a transformation too, since its rule also only compares values, although its tree is not a minimum spanning tree. The proof does not carry over to average and centroid linkage, whose rules add distances.

## The cost of agglomerative clustering

Naive HAC is cubic, and a priority queue per cluster brings it to $O(N^2 \log N)$. The naive algorithm computes all $N^2$ document similarities, then at each of $N - 1$ merges scans every pair of clusters for the most similar, which Manning, Raghavan and Schütze give as $\Theta(N^3)$ (2008, §17.2.1, p. 385). With $m$ clusters left, a scan looks at about $m^2/2$ pairs. Adding this up for $m = N, N - 1, \dots, 2$ gives about $N^3/6$ comparisons.

The **priority-queue algorithm** avoids the repeated scans (Manning, Raghavan and Schütze, 2008, §17.2.1, Figure 17.8, p. 386). Each cluster keeps its similarities to all other clusters in a priority queue, so its best partner is always at the front.

1. Build one queue per document, holding its similarities to the other $N - 1$ documents: $O(N^2 \log N)$ in all, or $O(N^2)$ with a heap built in linear time.
2. To find the next merge, look at the front of each of the at most $N$ queues and take the best: $O(N)$.
3. After merging $i$ and $j$, go through every other cluster $k$: delete its entries for $i$ and $j$, compute the distance to the new cluster with the update rule, and insert it. That is a constant number of queue operations for each of up to $N$ clusters. With a priority queue that supports deleting any entry in $O(\log N)$, such as an indexed heap or a balanced search tree, the cost is $O(N \log N)$ per merge; the textbook states this condition as a queue "that supports deletion and insertion in $\Theta(\log N)$" (p. 387). The new cluster gets a fresh queue built from the same values.

With $N - 1$ merges, the total is $O(N^2 \log N)$. On the six points at 0, 1, 2.5, 4.5, 5.7 and 9.5, $c$'s queue starts as $b$ 1.5, $d$ 2, $a$ 2.5, $e$ 3.2, $f$ 7, nearest first. When $a$ and $b$ merge, the entries for $a$ and $b$ are deleted and one for $\{a, b\}$ is inserted. Under single linkage it is inserted at 1.5 and goes to the front. Under complete linkage it is inserted at 2.5 and goes behind $d$.

Single linkage can be done in $O(N^2)$, because its update rule keeps a cluster's best partner. The textbook calls this property **best-merge persistence**: if $j$ is the best partner of $k$, and $j$ then merges with some other cluster, the merged cluster is still the best partner of $k$. It is therefore enough to remember one best partner per cluster instead of a whole queue (Manning, Raghavan and Schütze, 2008, §17.2.1, Figure 17.9, pp. 387–388).

**Claim.** Under single linkage, let $j$ be a nearest cluster to $k$, so that $D_{kj} \le D_{k\ell}$ for every other cluster $\ell$. If $j$ merges with a cluster $i \ne k$, then $i \cup j$ is a nearest cluster to $k$, at the same distance $D_{kj}$.

**Proof.** The single-link update rule gives $D_{k, i \cup j} = \min(D_{ki}, D_{kj})$. Since $j$ is nearest to $k$, $D_{kj} \le D_{ki}$, so the minimum is $D_{kj}$. The distance from $k$ to every cluster $\ell$ other than $i$ and $j$ is unchanged by the merge, and it was at least $D_{kj}$. So no cluster is nearer to $k$ than $i \cup j$. $\blacksquare$

Two other cases complete the bookkeeping. A merge of two clusters $i$ and $\ell$, both different from $j$ and $k$, produces a cluster at distance $\min(D_{ki}, D_{k\ell}) \ge D_{kj}$ from $k$, so $j$ stays nearest. When $k$ itself merges with a cluster $i$, the distance from the new cluster to each other cluster $\ell$ is $\min(D_{k\ell}, D_{i\ell})$, one minimum of two stored values per cluster, and its nearest cluster is found by scanning those $N$ or fewer new values. In every case the work is $O(N)$ per merge: one pass to update the merged row, and one scan for the merged cluster's best partner. Every other cluster keeps its stored best partner, or replaces it by the merged cluster, by the claim and the case above. Over $N - 1$ merges that is $O(N^2)$.

**Example (complete linkage loses its best partner).** On the six points, the first complete-link merge changes $c$'s best partner from $b$ to $d$. Before any merge, $c$'s nearest point is $b$, at 1.5; $d$ is second, at 2. Then $a$ and $b$ merge, at height 1. Under complete linkage the distance from $c$ to $\{a, b\}$ is $\max(2.5, 1.5) = 2.5$, more than the 2 from $c$ to $d$, so the cluster that absorbed $c$'s best partner is no longer its best partner. Under single linkage the distance from $c$ to $\{a, b\}$ is $\min(2.5, 1.5) = 1.5$, and $\{a, b\}$ remains nearest, as the claim says. The textbook makes the same point with four points (Figure 17.10, p. 388) and gives the reason that "the complete-link merge criterion is non-local" and can be affected by distant points; in the six points, $a$ plays that part, since it sets the 2.5. Complete linkage therefore needs the whole queue, since after a merge a cluster's new best partner can be any cluster. Problem 2 of the worked problems gives a counterexample for group-average and centroid clustering.

How much the gap between $O(N^2)$ and $O(N^2 \log N)$ matters is limited by the similarities themselves. The textbook argues that the penalty is small in practice, because computing one similarity between two documents is "an order of magnitude slower than comparing two scalars in sorting", and all four of its HAC methods compute $\Theta(N^2)$ similarities (§17.2.1, p. 388). For the same reason some authors give the complexity of complete-link, group-average and centroid clustering as $\Theta(N^2)$ (§17.9, p. 399). Either way HAC stays quadratic, which the textbook says makes it infeasible for sets of 1,000,000 or more documents unless combined with a flat method such as k-means (§17.8, p. 398).

## Terms used on this page

- **Linkage.** The rule that gives the distance or similarity between two clusters from those between their documents: single (closest cross pair), complete (farthest cross pair), average (mean over cross pairs, or, in the textbook's group-average form, over all pairs of the merged cluster) or centroid.
- **Update rule.** The formula that gives the distance from a cluster to a newly merged cluster from distances already known.
- **Merge height.** The distance (or similarity) at which a merge takes place; the height of its line in the dendrogram.
- **Monotonic.** Of a hierarchical clustering: merge distances never decrease (merge similarities never increase) from one merge to the next.
- **Inversion.** A merge at a smaller distance than the merge before it.
- **Spanning tree; minimum spanning tree.** A set of $N - 1$ edges connecting $N$ points; one whose total weight is least.
- **Priority queue.** A structure that holds values and returns the best of them quickly, with insertions and deletions in $O(\log N)$.
- **Best-merge persistence.** The property that a cluster's best partner, once merged with a third cluster, leaves the merged cluster as the best partner.

## Worked problems

The three problems are Exercises 17.11, 17.6 and 17.10 of Manning, Raghavan and Schütze (2008, p. 401), restated in the site's own words. The exercises ask for proofs and contain no numbers; the counterexample in Problem 2 and the check of Problem 3 are the site's, and the script checks every number in them. Exercise 17.9 is solved in [[hierarchical-clustering|Hierarchical Clustering]].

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

The script runs group-average clustering on 30 random sets of 12 unit vectors, half of them with negative coordinates, and finds no increase in any sequence of merge similarities. It also checks the identity for $\Sigma$ on random sets of vectors, and the statement $(\ast)$ at every stage of those runs.

**Problem 2 (Exercise 17.6).** Show that single-link clustering is best-merge persistent and that group-average and centroid clustering are not.

Single link is best-merge persistent by the claim proved in the section on cost, read with similarities. If $S_{kj} \ge S_{k\ell}$ for every other cluster $\ell$, and $j$ merges with $i \ne k$, the new similarity is $\max(S_{ki}, S_{kj}) = S_{kj}$. Every other similarity of $k$ is unchanged and at most $S_{kj}$, so $i \cup j$ is a best partner of $k$.

For the other two methods, one counterexample serves both. Take four unit vectors in the plane at angles of 0°, 28°, 58° and 89° from the first axis, and call them $v_1$, $v_2$, $v_3$, $v_4$. The dot product of two unit vectors is the cosine of the angle between them; the table gives the six dot products, rounded to four places:

| | $v_2$ | $v_3$ | $v_4$ |
|---|---|---|---|
| $v_1$ | 0.8829 | 0.5299 | 0.0175 |
| $v_2$ | | 0.8660 | 0.4848 |
| $v_3$ | | | 0.8572 |

Between single documents every method uses the dot product itself. The largest entry is $v_1 \cdot v_2 = 0.8829$, so the first merge joins $v_1$ and $v_2$ under every method. Before that merge, the best partner of $v_3$ is $v_2$, at 0.8660, ahead of $v_4$ at 0.8572. After it, the similarity of $v_3$ to the merged cluster $\{v_1, v_2\}$ is:

- single link: $\max(0.5299, 0.8660) = 0.8660$, still ahead of $v_4$;
- group average: the mean over the three pairs of $\{v_1, v_2, v_3\}$, $(0.8829 + 0.8660 + 0.5299) / 3 \approx 0.7596$;
- centroid: the dot product of $v_3$ with the centroid of $v_1$ and $v_2$, which is the mean over the two cross pairs, $(0.5299 + 0.8660) / 2 \approx 0.6980$.

Both 0.7596 and 0.6980 are below $v_3 \cdot v_4 = 0.8572$. Under group-average and centroid clustering the best partner of $v_3$ is now $v_4$, not the cluster that absorbed its former best partner. So neither method is best-merge persistent. The distant $v_1$ is what moves the score: averaging brings its low similarity to $v_3$ into it, while single link ignores it.

**Problem 3 (Exercise 17.10).** For single-link clustering of $N$ points on a line, show that only about $N$ similarities need to be computed, and find the overall complexity.

Only the $N - 1$ distances between neighboring points are needed, and the whole clustering costs $O(N \log N)$. We work with distances and assume the points are distinct.

*Claim.* At every step, the closest two points that lie in different clusters are neighbors on the line: no other point lies between them.

*Proof.* Let $x < z$ be points in different clusters with a point $y$ strictly between them. The point $y$ cannot be in the cluster of $x$ and also in the cluster of $z$, since those differ. If $y$ is not in the cluster of $x$, then $x$ and $y$ are in different clusters at distance $y - x < z - x$. Otherwise $y$ is not in the cluster of $z$, and $y$ and $z$ are in different clusters at distance $z - y < z - x$. Either way $x$ and $z$ are not the closest such pair. $\blacksquare$

The single-link distance between two clusters is the distance of their closest cross pair. So each merge joins the clusters of two neighboring points, at a height equal to the gap between them. After the merge those two neighbors share a cluster, so that gap is never used again. There are $N - 1$ merges and $N - 1$ gaps, so every gap is used exactly once. Single-link merge heights never decrease, as the proof under "Why merge heights never decrease" shows, so the merges are the gaps in increasing order.

The algorithm follows. Sort the points, $O(N \log N)$. Compute the $N - 1$ gaps between neighbors, $O(N)$, in place of the $N(N - 1)/2$ distances of the general case. Sort the gaps, $O(N \log N)$, and report them in that order as the merges. Equal gaps may be taken in any order, as a tie rule decides. The merge for a gap joins the clusters that contain the two points on either side of it. A union-find structure names those clusters in near-constant time per merge, so the total stays within the bound. The total is $O(N \log N)$, against $O(N^2)$ for single linkage in general.

On the six points at 0, 1, 2.5, 4.5, 5.7 and 9.5, the gaps are 1, 1.5, 2, 1.2 and 3.8, from left to right. Sorted, they are 1, 1.2, 1.5, 2 and 3.8, the single-link merge heights. Five distances were needed, not all 15. The script confirms the same on 30 random sets of 40 points. In the terms of the minimum spanning tree, the claim says that the tree of points on a line is the path through them in order. The shortcut depends on the line: the textbook knows of no such algorithms in higher dimensions, where documents live (§17.8, p. 398).

## The update rule decides what a tree can be trusted for

Each property proved on this page was decided by one thing: how the linkage scores a merged cluster against the others. A rule that never returns less than the nearer of the two old distances gives a tree whose heights never fall, which is what lets a dendrogram be read as "clusters merged later are less alike". The centroid rule for squared Euclidean distance subtracts a term set by the distance between the merged clusters, and its tree can invert; compared by dot product, centroids average and cannot. Group-average similarity, which no rule on two old values can give, is still monotonic, and its vector sums make each score cheap while tying it to the dot product. Single linkage's rule keeps the nearer of the two old distances, so it builds a minimum spanning tree and keeps each cluster's best partner, which gives it an $O(N^2)$ algorithm where the others need priority queues. Because the rule only compares values, its merges, like complete linkage's, survive any order-preserving change of the distances. The same nearest-pair rule lets a chain of close neighbors pull distant points together.

[[hierarchical-clustering|Hierarchical Clustering]] applies these results: it reads dendrograms and their cuts, traces chaining and outliers on the six points, and compares the linkages with k-means on 30 samples of 600 Reuters stories. [[clustering-evaluation|Evaluating Clusterings]] gives the measures, such as purity and normalized mutual information, by which the cut of a tree is judged against classes chosen by people. [[k-means|The k-means Algorithm]] builds a flat clustering by a different route, moving centroids to lower one objective.

## References

- Gower, J. C., and Ross, G. J. S. (1969). Minimum spanning trees and single linkage cluster analysis. *Applied Statistics*, 18(1), 54–64.
- Kruskal, J. B. (1956). On the shortest spanning subtree of a graph and the traveling salesman problem. *Proceedings of the American Mathematical Society*, 7(1), 48–50.
- Lance, G. N. (1980). This Week's Citation Classic: Lance G N and Williams W T, A general theory of classificatory sorting strategies. 1. Hierarchical systems. *Current Contents*, 1 (7 January 1980), 27.
- Lance, G. N., and Williams, W. T. (1967). A general theory of classificatory sorting strategies: 1. Hierarchical systems. *The Computer Journal*, 9(4), 373–380. Abstract only, as reprinted in Lance (1980).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 17: §17.1 (p. 378), §17.2.1 (pp. 385–388, Figures 17.8–17.10), §17.3 (pp. 388–390), §17.4 (pp. 391–392, Figure 17.12), §17.8 (p. 398), §17.9 (p. 399) and Exercises 17.5, 17.6, 17.10 and 17.11 (p. 401). Cambridge University Press. Online edition (2009); page, equation, figure and exercise numbers follow it.
