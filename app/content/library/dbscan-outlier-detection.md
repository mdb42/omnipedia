---
title: Detecting Outliers Using DBSCAN
summary: Density-based clustering, which finds groups of any shape as regions where points are crowded together and labels points in sparse regions as noise. The problem Ester, Kriegel, Sander and Xu (1996) set out to solve, their core, border and noise points worked by hand on twelve points, the algorithm and its cost, half-moons and rings, choosing Eps and MinPts with a sorted k-distance plot, the Old Faithful eruptions, what kind of outlier DBSCAN finds, and where one density threshold fails. Worked problems prove that MinPts = 2 gives single-link clustering, show what the processing order can change, and show that the k-distance plot counts non-core points, not noise.
tags: data science, unsupervised learning, clustering, DBSCAN, density-based clustering, outlier detection, anomaly detection
parent: unsupervised-learning
---

DBSCAN (Ester, Kriegel, Sander and Xu, 1996) calls a point a core point when at least MinPts points, itself included, lie within distance $\varepsilon$; clusters grow through chains of core points, border points lie within $\varepsilon$ of a core point, and every other point is noise. Proved here: the processing order changes only which cluster a border point joins, and MinPts $= 2$ gives single-link clustering cut at $\varepsilon$. On the 272 standardized Old Faithful eruptions, MinPts $= 4$ and $\varepsilon = 0.35$, read by eye from a sorted 3-distance plot, give clusters of 175 and 96 eruptions and one noise point; the plot counts the non-core points (seven), an upper bound on the noise. On 400-point half-moons and rings (one seed), MinPts $= 4$ and $\varepsilon = 0.2$ recovered the generating groups exactly (ARI 1.000). Limits: the result moves with $\varepsilon$ (43 noise eruptions at 0.15, one cluster at 0.5), and on synthetic data, with MinPts $= 4$, no $\varepsilon$ tested kept two tight clusters apart while clustering most of a diffuse third.

The Old Faithful geyser in Yellowstone National Park erupts repeatedly, with waits between eruptions that range from 43 to 96 minutes in the record used here. That record, the 272 eruptions distributed with R as `faithful` (source Härdle, 1991; its documentation notes that Azzalini and Bowman, 1990, use a more complete version), gives the length of each eruption and the waiting time until the next. Plotted, the eruptions fall into two groups: short eruptions of about two minutes followed by a wait of about 54 minutes, and long eruptions of about four and a quarter minutes followed by a wait of about 80. A clustering method such as [[k-means]] can find the two groups, but it assigns every eruption to one of them, including any that fit neither. On the standardized data, DBSCAN finds the same two groups and sets one eruption aside: a 2.38-minute eruption followed by a 71-minute wait, which lies between the groups.

**DBSCAN**, short for density-based spatial clustering of applications with noise, takes a different view of what a cluster is. A cluster is a region where points are crowded together, and a point in a sparse region belongs to no cluster at all: it is **noise**. Because it labels the points that belong nowhere, DBSCAN serves for **outlier detection** as much as for clustering. It also finds clusters of shapes that centroid-based methods cannot, and it is not told how many clusters to look for. In return it needs two parameters that say what "crowded" means, and much of the practical work is choosing them.

This page assumes k-means from [[k-means|K-Means Clustering]], single-link clustering and dendrograms from [[hierarchical-clustering|Hierarchical Clustering]], and the adjusted Rand index from [[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]]; [[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]] places density-based clustering among the other methods. It is the site's home of DBSCAN: its definitions, its algorithm, the sorted k-distance plot and DBSCAN's noise label as an outlier detector. It follows Ester et al. (1996, §§2–5) and Schubert, Sander, Ester, Kriegel and Xu (2017, §§2–4).

## The problem DBSCAN was designed for

Ester, Kriegel, Sander and Xu (1996, §1) wrote for spatial databases: large collections of points obtained from satellite images and other automatic equipment, in which one might want to find, in their example, "classes of houses along some river". They asked for three properties together: minimal domain knowledge needed to set the parameters, discovery of clusters of arbitrary shape, and good efficiency on databases of "significantly more than just a few thousand objects". The well-known clustering algorithms, they wrote, offered no solution to the combination (§1), and their survey (§2) says where each falls short.

Partitioning methods such as k-means and k-medoids need the number of clusters $k$ as input, knowledge they note is unavailable in many applications. They also assign each point to the cluster of its closest representative, so the partition is a Voronoi diagram and every cluster is convex. Hierarchical methods do not need $k$, but they need a termination condition, such as a critical distance between clusters, and the authors name the difficulty of deriving its parameters as the main problem with them. One hierarchical method that derives the condition automatically and finds non-convex clusters, Ejcluster, costs $O(n^2)$ for $n$ points because it computes the distance between every pair. A grid-based density method finds clusters of any shape but depends on the size of its cells, and its multidimensional histograms can be enormous to store and search.

Their starting point was what people see in a scatter plot (§3). Within each cluster the density of points is "considerably higher than outside of the cluster", and the density in areas of noise is lower than in any cluster. DBSCAN formalizes density in the simplest way: count the points within a fixed distance.

## Definitions

Let $D$ be the set of points and $\operatorname{dist}$ a distance, usually Euclidean; Ester et al. (1996, §3) note that any distance function works. DBSCAN has two parameters, a radius $\varepsilon$ (written Eps in the paper) and a count MinPts.

The obvious definition fails first. Requiring every point of a cluster to have at least MinPts points within $\varepsilon$ does not work, Ester et al. (1996, §3) explain, because a point on the edge of a cluster has far fewer neighbors than a point inside it: MinPts would have to be set so low that it no longer characterizes the cluster, particularly when there is noise. So the definitions separate the points inside a cluster from the points on its edge.

- The **$\varepsilon$-neighborhood** of a point $p$ is the set of points within distance $\varepsilon$ of it, including $p$ itself: $N_\varepsilon(p) = \{ q \in D : \operatorname{dist}(p, q) \le \varepsilon \}$ (Ester et al., 1996, Definition 1).
- A **core point** is a point whose $\varepsilon$-neighborhood contains at least MinPts points, counting itself. Core points lie inside dense regions.
- A point $p$ is **directly density-reachable** from $q$ if $p$ is in $N_\varepsilon(q)$ and $q$ is a core point (Definition 2). This relation is not symmetric: a point near the edge of a cluster can be reachable from a core point without being a core point itself, and then the core point is not reachable from it.
- $p$ is **density-reachable** from $q$ if there is a chain $q = p_1, p_2, \dots, p_k = p$ in which each point is directly density-reachable from the one before (Definition 3). Every point of the chain except possibly the last must be a core point.
- $p$ and $q$ are **density-connected** if both are density-reachable from some point $o$ (Definition 4). Two points on the edge of the same cluster are connected in this sense through the core points between them.

A **cluster** is a nonempty set of points that is maximal, in that every point density-reachable from a member is also a member, and connected, in that every two members are density-connected (Definition 5). **Noise** is every point that belongs to no cluster (Definition 6). The points of a cluster that are not core points are its **border points**.

So every point is exactly one of three kinds. A core point has at least MinPts points within $\varepsilon$. A border point has fewer, but lies within $\varepsilon$ of a core point. A noise point has fewer and lies within $\varepsilon$ of no core point. Being near a border point is not enough to join a cluster, because density-reachability passes only through core points. The pair ($\varepsilon$, MinPts) is a single density level, at least MinPts points per ball of radius $\varepsilon$, and every label DBSCAN gives is a statement about that level.

## Twelve points by hand

Take the twelve points in the figure, with $\varepsilon = 1.5$ and MinPts $= 4$.

{{figure: toy.svg | Twelve points with Eps = 1.5 and MinPts = 4. Core points (circles) have at least four points, counting themselves, within the dotted circles of radius 1.5. Border points e and s (squares) are within 1.5 of a core point but have too few neighbors of their own; s is within 1.5 of a core point in each cluster. Noise points m and n (crosses) are within 1.5 of no core point; m is close to the border point e, which does not count.}}

The first step is to count each point's neighborhood. Distances are Euclidean, rounded to two decimals in the table; the diagonal of a unit square is $\sqrt{2} = 1.41$, inside the radius, and a distance of exactly 1.5 counts, since the definition uses "at most".

| Point | Coordinates | Other points within 1.5 (distance) | $\lvert N_\varepsilon \rvert$ | Kind |
|---|---|---|---|---|
| a | (1, 1) | b (1.00), c (1.00), d (1.41) | 4 | core |
| b | (2, 1) | a (1.00), c (1.41), d (1.00) | 4 | core |
| c | (1, 2) | a (1.00), b (1.41), d (1.00), e (1.28) | 5 | core |
| d | (2, 2) | a (1.41), b (1.00), c (1.00), s (1.50) | 5 | core |
| e | (0.2, 3) | c (1.28), m (1.41) | 3 | border |
| f | (5, 1) | g (1.00), h (1.00), i (1.41) | 4 | core |
| g | (6, 1) | f (1.00), h (1.41), i (1.00) | 4 | core |
| h | (5, 2) | f (1.00), g (1.41), i (1.00), s (1.50) | 5 | core |
| i | (6, 2) | f (1.41), g (1.00), h (1.00) | 4 | core |
| s | (3.5, 2) | d (1.50), h (1.50) | 3 | border |
| m | (−0.8, 4) | e (1.41) | 2 | noise |
| n | (4, 4.5) | none | 1 | noise |

The core points a, b, c and d are all within 1.5 of one another, so they are density-connected and form one cluster; f, g, h and i form another. The two groups are not connected, because the only point between them, s, is not a core point: a chain of density-reachability cannot pass through it. The point e has only three points in its neighborhood, too few to be a core point, but it is within 1.5 of the core point c, so it is a border point of the first cluster. The point m is within 1.5 of e, but e is not a core point, so m is not density-reachable from anything and is noise, as is the isolated n. DBSCAN finds two clusters and two noise points without having been told how many clusters there are.

The point s is where the definitions and the algorithm part company. It is exactly 1.5 from the core point d and exactly 1.5 from the core point h, so by Definition 5 it belongs to both clusters. The algorithm, described next, gives each point a single label, and s goes to whichever cluster reaches it first. Run in alphabetical order, scikit-learn's implementation puts s in the cluster of a, b, c and d; run with f, g, h and i first, it puts s with them. Ester et al. (1996, §4.1, pp. 229–230) note this possibility, show that such a point must be a border point of both clusters, and call these "rare situations"; Schubert, Sander, Ester, Kriegel and Xu (2017, §2.2) add that the result is deterministic for a given order of the data but may change if the data are permuted, both in which border points go where and in how the clusters are numbered. Core points and noise points never depend on the order, and neither does the grouping of the core points; Problem 2 under Worked problems proves this from the definitions.

## The algorithm

The DBSCAN algorithm visits the points in turn (Ester et al., 1996, §4.1). When it reaches a point that has not yet been labeled, it retrieves the point's $\varepsilon$-neighborhood, a **region query**.

1. If the neighborhood has fewer than MinPts points, the point is provisionally labeled noise. It may be relabeled later as a border point if some core point reaches it.
2. Otherwise the point is a core point and starts a new cluster. All its neighbors join the cluster and go into a list of seeds. For each seed in turn, a region query is made; if the seed is also a core point, its unlabeled or noise-labeled neighbors join the cluster too, and those not yet seen are added to the list. A point already labeled noise is not added to the list, since it is known not to be a core point and its query would yield nothing new (§4.1, p. 229). When the list is empty, the cluster is complete: by Lemma 2 of the paper it contains exactly the points density-reachable from the starting point.
3. Continue with the next unlabeled point.

Each point triggers at most one region query. With a linear scan, a query compares a point with every other point, so the whole algorithm takes time proportional to $n^2$ for $n$ points. Ester et al. (1996, §4.1) assumed a spatial index such as an R*-tree, argued that a query for a small neighborhood traverses only a limited number of its paths, and gave an average cost of $O(\log n)$ per query and $O(n \log n)$ in all. Schubert et al. (2017, §§2.2 and 3.1–3.2) point out that this depends on the index answering small queries quickly, which holds in low dimensions with a well-chosen $\varepsilon$ but cannot be guaranteed; a large $\varepsilon$ that puts most of the data in each neighborhood brings back quadratic cost. Dimension matters too: on [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]], a k-d tree of depth 15 over 399,000 word vectors of 100 dimensions computed 96.9% of the distances a full scan would when finding each query's ten nearest neighbors (average over 100 queries); on the site's reading, a region query in such data is likewise close to a full scan.

The original timing comparison was against CLARANS, a k-medoids method (Ester et al., 1996, §5, Table 1, p. 231). On subsets of 1,252 to 12,512 points drawn from the 62,584 California landmarks of the SEQUOIA 2000 benchmark, run on HP 735/100 workstations with an R*-tree, DBSCAN took 3.1 to 41.7 seconds and CLARANS 758 to 80,638. The authors summarize this as "a factor of between 250 and 1900" that grows with the size of the database; dividing the table's times, the site gets factors from 245 at 1,252 points to 1,934 at 12,512. The table gives one time per size and no spread. Their comparison of accuracy, on three synthetic databases, was by visual inspection, since the two methods share no quantitative measure (§5).

## Clusters of any shape

DBSCAN grows clusters by chains of neighbors, so a cluster takes whatever shape the chain follows. The figure compares k-means and DBSCAN on two standard synthetic examples of 400 points each (scikit-learn's `make_moons` and `make_circles`, seed 742): two interleaved half-moons and two concentric rings.

{{figure: shapes.svg | Two interleaved half-moons (top) and two concentric rings (bottom), 400 points each. k-means with k = 2 (left) cuts each dataset with a straight boundary, because each point goes to the nearer of two centers. DBSCAN with Eps = 0.2 and MinPts = 4 (right) follows each shape and recovers the generating groups exactly.}}

The **adjusted Rand index** (ARI), which compares a clustering with known groups and is 1 for perfect agreement and near 0 for chance (see [[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]]), measures the difference. The generating groups are a check that neither method sees. k-means with $k = 2$ scores 0.263 on the moons and −0.002 on the rings: on the rings it does no better than chance, since no straight line separates a ring from the disk inside it. DBSCAN with MinPts $= 4$ and $\varepsilon = 0.2$ scores 1.000 on both. The choice of $\varepsilon$ matters, though, as the table of every value run shows.

| Eps | Moons: ARI | Moons: clusters, noise | Rings: ARI | Rings: clusters, noise |
|---|---|---|---|---|
| 0.10 | 0.490 | 4, 15 | 0.532 | 16, 4 |
| 0.15 | 0.985 | 2, 3 | 1.000 | 2, 0 |
| 0.20 | 1.000 | 2, 0 | 1.000 | 2, 0 |
| 0.25 | 0.000 | 1, 0 | 1.000 | 2, 0 |

On the moons, $\varepsilon = 0.1$ is too small and breaks the data into four clusters with 15 noise points, and $\varepsilon = 0.25$ is large enough to bridge the gap between the moons and merges everything into one cluster. The rings are more forgiving above the smallest value: each $\varepsilon$ tested from 0.15 to 0.25 recovers them exactly, while 0.1 breaks them into 16 clusters.

## Choosing the parameters

### MinPts

MinPts sets how many points make a neighborhood dense, and it smooths the density estimate. With MinPts $= 1$ every point is a core point and there is no noise. With MinPts $= 2$ DBSCAN joins any two points within $\varepsilon$, which is single-link [[hierarchical-clustering|hierarchical clustering]] cut at height $\varepsilon$, with the points left on their own labeled noise (Problem 1 under Worked problems proves this and checks it on Old Faithful). Ester et al. (1996, §4.2, p. 230) report that in their experiments the sorted $k$-distance graphs (described next) for $k > 4$ did not differ significantly from the one for $k = 4$ while costing considerably more to compute, and so fixed MinPts at 4 for two-dimensional data; with that choice they describe DBSCAN as needing "only one input parameter" (§6). A later rule from Sander and colleagues, described by Schubert et al. (2017, §4.1), sets MinPts to twice the number of dimensions, which also gives 4 in two dimensions; Schubert et al. suggest larger values for data that are noisy, very large, high-dimensional or full of duplicates.

### Eps and the sorted k-distance plot

Given MinPts, Ester et al. (1996, §4.2) proposed choosing $\varepsilon$ from a plot. For each point, compute the distance to its $k$th nearest neighbor, its **$k$-distance**; sort the points by it from largest to smallest; and plot the result. If $\varepsilon$ is set to some point's $k$-distance, every point with a $k$-distance at most that large is a core point. Points inside clusters have small $k$-distances and form a long, slowly declining stretch of the plot; isolated points have large ones and form a steep head at the left. Each value on the vertical axis is a density level, and with $k = \text{MinPts} - 1$ the plot lists, point by point, the radius at which each point becomes a core point. The threshold is "the first point in the first 'valley'", where the curve turns from steep to flat. Ester et al. treat the points to its left as noise and those to its right as clustered, and its $k$-distance is $\varepsilon$. With $k = \text{MinPts} - 1$, the points to the left are exactly the points that are not core points; some of them may still be border points, so the plot gives an upper bound on the noise, not its count (Problem 3 under Worked problems).

Ester et al. used the plot interactively, because "it is very difficult to detect the first 'valley' automatically" but easy for a person to see it (§4.2, p. 230): the system draws the plot, the user may enter an estimate of the percentage of noise from which the system proposes a threshold, and the user accepts it or picks another point. Whether a knee-detection rule would reproduce the values read by eye on this page's data was not tested here.

Counting conventions need care. The neighborhood count in the core-point condition includes the point itself, while "the $k$th nearest neighbor" usually does not, so the $k$-distance that matches MinPts is the distance to the $(\text{MinPts} - 1)$th other point (Schubert et al., 2017, §4.1). Ester et al. (1996, §4.2) pair the 4-distance graph with MinPts $= 4$ and note that the ball reaching a point's $k$th nearest neighbor holds $k + 1$ points for almost all points; in the site's reading, their pairing therefore demands one neighbor more than the core condition needs, so some points to the left of their threshold can already meet the core condition. On Old Faithful with MinPts $= 4$ and $\varepsilon = 0.35$, the 4-distance plot puts 10 eruptions to the left, 3 of them core points, where the 3-distance plot puts the 7 non-core points. scikit-learn's `min_samples` counts the point itself, as the definition does, so with `min_samples = 4` the plot uses the third nearest other point.

## Old Faithful

The two Old Faithful measurements are in different units with very different spreads: eruption time has a standard deviation of 1.141 minutes and waiting time 13.595 minutes (divisor $n - 1$). Without rescaling, waiting time accounts for 99.3% of the total squared Euclidean distance between pairs of eruptions, and eruption length would barely affect which points are neighbors. Each measurement is therefore standardized by subtracting its mean (3.488 and 70.897 minutes) and dividing by its standard deviation, as for [[k-nearest-neighbors|k-nearest neighbors]] and [[k-means-in-practice|k-means]].

With MinPts $= 4$, the sorted k-distance plot shows each eruption's distance to its third nearest other eruption, in standard units. The largest is 0.521, and the first six fall from 0.521 to 0.415. Then the curve drops to 0.366 for the seventh and 0.314 for the eighth, and after that it declines slowly: the median is 0.094. Read by eye, the valley lies between about 0.31 and 0.37, and $\varepsilon = 0.35$ is chosen from it. With MinPts $= 8$ the distances to the seventh nearest eruption are larger, as they must be at every rank: the largest ten fall from 0.617 to 0.462, and the median is 0.158.

{{figure: faithful-kdist.svg | Sorted k-distance plot for the 272 standardized Old Faithful eruptions: each eruption's distance to its third nearest neighbor (solid, for MinPts = 4) and seventh nearest (dashed, MinPts = 8), from largest to smallest, on a log scale of rank. The solid curve drops steeply over the first seven or eight eruptions and then flattens; Eps = 0.35 is read from that bend.}}

The table shows what each $\varepsilon$ gives with MinPts $= 4$:

| Eps | Clusters | Noise points | Cluster sizes |
|---|---|---|---|
| 0.15 | 7 | 43 | 125, 74, 10, 7, 6, 4, 3 |
| 0.20 | 3 | 16 | 162, 90, 4 |
| 0.25 | 3 | 6 | 168, 93, 5 |
| 0.30 | 3 | 3 | 168, 96, 5 |
| 0.35 | 2 | 1 | 175, 96 |
| 0.40 | 2 | 0 | 175, 97 |
| 0.50 | 1 | 0 | 272 |

Small values of $\varepsilon$ fragment the Old Faithful data and large ones merge it. At 0.15 the sparser edges of the two groups break off into small clusters and 43 eruptions, 16% of the data, are noise; at 0.5 the gap between the groups is bridged and there is one cluster. At 0.25 and 0.30 a third cluster of the same five eruptions appears, eruptions of 3.1 to 3.5 minutes with waits of 64 to 69 minutes, sitting in the sparse region between the main groups. At 0.30 the noise points are the 2.38-minute eruption, a 3.83-minute eruption followed by a 64-minute wait, and the longest eruption in the data, 5.1 minutes followed by a 96-minute wait. At $\varepsilon = 0.35$, the value read from the plot, the result is two clusters, 265 core points, 6 border points and one noise point.

{{figure: faithful-dbscan.svg | DBSCAN on the standardized Old Faithful data with Eps = 0.35 and MinPts = 4, plotted in the original units. The two clusters are short eruptions with short waits (triangles) and long eruptions with long waits (circles). The one noise point, a 2.38-minute eruption followed by a 71-minute wait, lies between them: its eruption is short but its wait is typical of long eruptions.}}

At $\varepsilon = 0.35$ the two clusters have mean eruption times of 2.03 and 4.29 minutes and mean waits of 54.3 and 80.0 minutes. On the 271 eruptions that DBSCAN clusters, k-means with $k = 2$ agrees almost perfectly (ARI 0.985); the difference is that k-means also assigns the 2.38-minute eruption to one of its two groups. Holding $\varepsilon = 0.35$ and varying MinPts changes the noise count from 1 (MinPts 3 or 4) to 2 (MinPts 6) and 8 (MinPts 8), with two clusters each time. Schubert et al. (2017, §4.2) suggest that a useful result usually leaves between 1% and 30% of the data as noise; one eruption in 272 is below that range, and $\varepsilon = 0.30$, with three noise eruptions (1.1%), is a defensible alternative that also separates the five intermediate eruptions as a small cluster of their own. The data do not settle the choice. At 0.30 and at 0.35 the result keeps the same two main groups, seven eruptions smaller at 0.30. At 0.35 only the 2.38-minute eruption, whose wait is typical of long eruptions, is set apart. At 0.30 eight are: it, the five intermediate eruptions, a 3.83-minute eruption with a 64-minute wait, and the longest eruption (5.1 minutes, 96-minute wait).

## DBSCAN as an outlier detector

DBSCAN finds outliers as a by-product of clustering, and that fixes what kind of outlier it finds: a point in a region whose density is below the level set by $\varepsilon$ and MinPts, and not within $\varepsilon$ of any core point. Four consequences follow.

- **The answer is a label, not a score.** A point is noise or it is not. Ranking points by how unusual they are needs a graded measure, such as the $k$-distance the sorted plot shows. The two can disagree: the eruption with the largest 3-distance, 0.521 (the 5.1-minute eruption with a 96-minute wait), is a border point of the long-eruption cluster at $\varepsilon = 0.35$, because it lies within $\varepsilon$ of a core point, while the one noise point has the second largest, 0.493.
- **Outliers are relative to the chosen density.** At $\varepsilon = 0.15$, 43 of the 272 eruptions are noise; at 0.40, none are. Calling a point an outlier is a statement about the data and the parameters together.
- **Small groups of unusual points can form their own cluster.** At $\varepsilon = 0.30$ five intermediate eruptions were dense enough among themselves to become a cluster instead of noise. Whether such a group is a cluster or a collection of anomalies is a question about the application.
- **A point can be unusual without being isolated.** A point in the middle of the data with an impossible combination of values in other variables, or an error that happens to land in a dense region, is not noise to DBSCAN.

[[detecting-outliers|Detecting Outliers]] covers outlier rules for single variables, which are often the first check, the Mahalanobis distance for unusual combinations of variables, and two detectors that give graded scores, the isolation forest and the local outlier factor. Whether those graded scores rank the eruptions DBSCAN sets aside highest was not measured here.

## Where one density threshold fails

DBSCAN uses one value of $\varepsilon$ and MinPts for the whole dataset, so it assumes that every cluster is at least as dense as that level and that clusters are separated by regions sparser than it. Ester et al. (1996, §4) chose the parameters to suit the "thinnest", least dense cluster, as the lowest density not considered noise, and noted (§4.1) that two clusters of different density that lie close together may then be merged. Their remedy was to run DBSCAN again on a detected cluster with a higher MinPts, which they called "no disadvantage" (§4.1, p. 229); it was not tested here.

{{figure: density.svg | Two tight clusters 0.26 apart at their nearest points, and one diffuse cluster to the right (seed 742), clustered with MinPts = 4. With Eps = 0.2 (left), the tight clusters are separated but 91 of the 100 diffuse points are noise, apart from a few fragments. With Eps = 0.5 (right), the diffuse cluster is found, but the tight pair merges into one cluster.}}

The synthetic data in the figure have two tight clusters of 150 points each, with standard deviation 0.15 and centers one unit apart, and a diffuse cluster of 100 points with standard deviation 0.9; the nearest points of the two tight clusters are 0.264 apart. With MinPts $= 4$ the script ran $\varepsilon$ = 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6 and 0.8. At every value up to 0.25 the tight clusters stayed apart and at least 64 of the 100 diffuse points were noise (91 at 0.2, 64 at 0.25). At every value from 0.3 up the tight pair merged, though the diffuse cluster's noise fell to 37 at 0.3 and 9 at 0.5. No value tested recovers all three. Methods that consider all densities at once, such as OPTICS and HDBSCAN*, were developed for this situation (Schubert et al., 2017, §2.1); HDBSCAN* (Campello, Moulavi and Sander, 2013) replaces the single $\varepsilon$ by a hierarchy over all densities. Whether it recovers all three clusters on these data was not run here.

Two further limits come from distances themselves:

- **High dimensions.** In many dimensions, distances between points become similar to one another (the curse of dimensionality, measured in [[k-nearest-neighbors|K-Nearest Neighbors]]), and a radius that separates dense from sparse is hard to find. Schubert et al. (2017, §3.3) note that $\varepsilon$ becomes hard to choose in high-dimensional data, and Ester et al. (1996, §6) listed applications to high-dimensional feature spaces, and the shape of the $k$-distance graph there, as questions for future research. Reducing the dimension first, for example with [[principal-component-analysis|principal component analysis]], is a common remedy; how much it helps on real data, such as the 13 measurements of the wine data, was not measured here.
- **Scale.** Like every distance-based method, DBSCAN depends on the units of the inputs, as the Old Faithful example showed: unscaled, waiting time carries 99.3% of the squared distance.

## Worked problems

The three problems prove three statements this article makes in passing about DBSCAN and check each on the standardized Old Faithful data. The script's review-pass block asserts the counts each check reports.

**Problem 1 (MinPts = 2 is single linkage).** Prove that DBSCAN with MinPts $= 2$ gives the clusters of single-link hierarchical clustering cut at height $\varepsilon$, with the clusters of one point labeled noise.

*Approach.* Describe both methods through the same graph: join two points by an edge when their distance is at most $\varepsilon$. Show that each method's clusters are the connected components of this graph.

*DBSCAN.* With MinPts $= 2$, a point is a core point exactly when some other point lies within $\varepsilon$ of it, that is, when it has an edge. If $p$ is directly density-reachable from $q$ and $p \ne q$, then $p$ lies within $\varepsilon$ of $q$, so $p$ too has an edge and is a core point. There are therefore no border points: every clustered point is a core point. A chain of density-reachability is then a path in the graph, and every path in the graph between core points is such a chain. So each cluster is a connected component with at least two points, and a point with no edge is within $\varepsilon$ of no core point, which makes it noise.

*Single linkage.* Single linkage merges two clusters at a height equal to the smallest distance between their members. Two points joined by a path of edges are merged by height $\varepsilon$, since each edge on the path has length at most $\varepsilon$. Two different components have every cross distance above $\varepsilon$, so no merge at height $\varepsilon$ or below joins them. Cutting the tree at $\varepsilon$ therefore leaves exactly the connected components, and the points without an edge remain clusters of one. [[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] proves the same fact in another form, as the equivalence of single linkage with Kruskal's minimum spanning tree algorithm.

*Check.* On the standardized eruptions, at $\varepsilon$ = 0.1, 0.15, 0.2, 0.25 and 0.35, DBSCAN with MinPts $= 2$ gives 26, 11, 6, 4 and 2 clusters with 44, 26, 8, 4 and 1 noise points. In every case the noise points are exactly the single-point clusters of the cut tree, the other clusters agree perfectly (ARI 1.000), and every clustered point is a core point. MinPts above 2 is what separates DBSCAN from single linkage: it stops a chain of isolated points, each within $\varepsilon$ of the next, from joining two clusters, the "chaining" for which single linkage is known ([[hierarchical-clustering|Hierarchical Clustering]]). A point in such a chain has only its two neighbors within $\varepsilon$, three points counting itself, so with MinPts $= 4$ it is not a core point and the chain cannot pass through it, as the point s showed in the twelve-point example.

**Problem 2 (what the processing order can change).** Prove that the core points, the noise points and the grouping of the core points into clusters do not depend on the order in which DBSCAN visits the points, and find how much the order can change on Old Faithful.

*Proof.* Whether a point is a core point depends only on how many points lie within $\varepsilon$ of it, which no order changes. A point is noise exactly when it is not a core point and no core point lies within $\varepsilon$ of it, again a property of distances alone. For the clusters, link two core points when they are within $\varepsilon$ of each other. A core point $q$ is density-reachable from a core point $p$ exactly when a chain of linked core points runs from $p$ to $q$, since every point of a chain except possibly the last is a core point. By Lemma 2 of Ester et al. (1996, §3), a cluster is the set of points density-reachable from any one of its core points. So the core points of each cluster form one connected component of the linked core points, whatever the order, and only the border points, which are not core points and can be within $\varepsilon$ of core points of two clusters, can be assigned differently.

*Check.* At $\varepsilon = 0.35$ and MinPts $= 4$ the six border eruptions are each within $\varepsilon$ of core points of one cluster only, so the order cannot change any assignment, only the numbering of the clusters. Running DBSCAN on 30 random orders of the data (seeds 0 to 29) agrees: every run gives the same partition (ARI 1 with the original order) and the same noise point. The twelve points showed the opposite case, a point exactly $\varepsilon$ from core points of both clusters.

**Problem 3 (what the k-distance plot counts).** With MinPts $= 4$, how many points does the sorted 3-distance plot place to the left of $\varepsilon$, and how does that number relate to the noise?

*Solution.* A point is a core point exactly when at least MinPts points, itself included, lie within $\varepsilon$ of it, that is, when its distance to its $(\text{MinPts} - 1)$th nearest other point is at most $\varepsilon$. So the points whose 3-distance exceeds $\varepsilon$, the points to the left of $\varepsilon$ on the plot, are exactly the non-core points. Noise points are among them, but so are border points. The plot therefore gives an upper bound on the noise, not its count. The table gives both counts at each $\varepsilon$ of the Old Faithful table.

| Eps | 3-distance above Eps (non-core) | Noise |
|---|---|---|
| 0.15 | 67 | 43 |
| 0.20 | 31 | 16 |
| 0.25 | 19 | 6 |
| 0.30 | 15 | 3 |
| 0.35 | 7 | 1 |
| 0.40 | 6 | 0 |
| 0.50 | 1 | 0 |

At the chosen $\varepsilon = 0.35$ the plot places seven eruptions to the left of the threshold; six of them are border points and one is noise. Reading the 3-distance plot as Ester et al. describe reading theirs, with the points to the left counted as noise, overstates the noise by a factor of seven here, and by a factor of more than three for every $\varepsilon$ in the table from 0.25 to 0.35; at 0.40 and 0.50 there is no noise at all, while six and one points are non-core. The bound is exact only when no non-core point lies within $\varepsilon$ of a core point, that is, when there are no border points.

## A cluster is what one density level connects

Every answer DBSCAN gives is a statement about one density level, at least MinPts points within $\varepsilon$. Core points are the points that meet it, clusters are what chains of such points connect, and noise is what lies within $\varepsilon$ of none of them. That lets a cluster take whatever shape its chains follow (the half-moons and rings, with MinPts $= 4$ and $\varepsilon = 0.2$) and leaves the number of clusters to the data, and it makes its outliers relative: on Old Faithful the count of noise eruptions ran from 43 at $\varepsilon = 0.15$ to none at 0.40, and at $\varepsilon = 0.35$ the most isolated eruption by 3-distance was clustered while the second most isolated was not. The same dependence sets its limits. With $k = \text{MinPts} - 1$, the sorted $k$-distance plot lists the radius at which each point becomes a core point, so it bounds the noise rather than counting it; and on the synthetic data with clusters of different density, with MinPts $= 4$, no $\varepsilon$ tested kept the tight pair apart while clustering most of the diffuse cluster. Lowering the demand to MinPts $= 2$ turns DBSCAN into single linkage cut at $\varepsilon$, and with it single linkage's chaining.

[[detecting-outliers|Detecting Outliers]] gives graded outlier scores, among them the local outlier factor, which compares each point's density with its neighbors' instead of with one global level, and rules for single variables. [[hierarchical-clustering|Hierarchical Clustering]] develops single linkage, the MinPts $= 2$ case, as a whole tree of merges rather than one cut, and [[hac-linkage-properties|Linkage Properties of Agglomerative Clustering]] proves its equivalence with Kruskal's minimum spanning tree algorithm. [[principal-component-analysis|Principal Component Analysis]] derives the most common way to reduce the dimension before distances are computed, and [[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]] places density-based clustering among the other families of methods.

## In Python

scikit-learn's `DBSCAN` takes $\varepsilon$ as `eps` and MinPts as `min_samples` (counting the point itself). Its `labels_` gives each point's cluster number, with $-1$ for noise, and `core_sample_indices_` lists the core points. The defaults, `eps=0.5` and `min_samples=5`, are fixed numbers that know nothing of the data's units; on the standardized Old Faithful data $\varepsilon = 0.5$ with MinPts $= 4$ already merges everything into one cluster.

```python
import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

# F: the 272 x 2 array of eruption time and waiting time, in minutes
Z = StandardScaler().fit_transform(F)

# sorted k-distance plot for min_samples = 4: the query point is its own first neighbor,
# so the last of 4 neighbors is the 3rd nearest other point
kdist = NearestNeighbors(n_neighbors=4).fit(Z).kneighbors(Z)[0][:, -1]
kdist = np.sort(kdist)[::-1]           # plot this against rank

db = DBSCAN(eps=0.35, min_samples=4).fit(Z)
labels = db.labels_
print(labels.max() + 1, (labels == -1).sum())      # 2 clusters, 1 noise point
print(len(db.core_sample_indices_))                # 265 core points
print(F[labels == -1])                             # one eruption: 2.383 min, 71 min wait
```

`StandardScaler` divides by the standard deviation computed with $n$ rather than $n - 1$, which makes every distance larger by the same factor, $\sqrt{n/(n-1)} = 1.002$. On these data the results at $\varepsilon = 0.35$ are unchanged; at the edge of the table, $\varepsilon = 0.15$, one more eruption becomes noise (44 instead of 43). The code was run with scikit-learn 1.6.1 and printed the values in its comments on 26 December 2026. The scikit-learn 1.6 documentation (checked 26 December 2026) and the 1.9.1 documentation (checked 23 November 2026) describe `eps`, `min_samples`, `labels_` and `core_sample_indices_` in the same way. The 1.6 documentation also notes that this implementation computes all neighborhood queries in bulk, so its memory can grow to $O(n^2)$ when `eps` is large and `min_samples` low, where the original algorithm needs linear memory, and it points to `OPTICS` as a lower-memory alternative. The numbers in this article are computed by `tools/experiments/data-science/dbscan-outlier-detection.py` in the site's repository, whose review-pass block checks the worked problems with assertions; it loads the Old Faithful data through `tools/experiments/data-science/dsdata.py`, which downloads the Rdatasets copy of R's `faithful` and checks its SHA-256 hash.

## References

- Azzalini, A., and Bowman, A. W. (1990). A look at some data on the Old Faithful geyser. *Applied Statistics*, 39(3), 357–365. https://doi.org/10.2307/2347385 Cited from R Core Team (2026).
- Campello, R. J. G. B., Moulavi, D., and Sander, J. (2013). Density-based clustering based on hierarchical density estimates. In *Advances in Knowledge Discovery and Data Mining (PAKDD 2013)*, Lecture Notes in Computer Science 7819 (pp. 160–172). Springer. https://doi.org/10.1007/978-3-642-37456-2_14
- Ester, M., Kriegel, H.-P., Sander, J., and Xu, X. (1996). A density-based algorithm for discovering clusters in large spatial databases with noise. In *Proceedings of the Second International Conference on Knowledge Discovery and Data Mining (KDD-96)* (pp. 226–231). AAAI Press.
- Härdle, W. (1991). *Smoothing Techniques with Implementation in S*. Springer. Cited from R Core Team (2026).
- R Core Team (2026). faithful: Old Faithful geyser data. Documentation of package datasets, R 4.6.0. https://svn.r-project.org/R/tags/R-4-6-0/src/library/datasets/man/faithful.Rd
- Schubert, E., Sander, J., Ester, M., Kriegel, H.-P., and Xu, X. (2017). DBSCAN revisited, revisited: Why and how you should (still) use DBSCAN. *ACM Transactions on Database Systems*, 42(3), Article 19. https://doi.org/10.1145/3068335
