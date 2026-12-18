---
title: Introduction to Unsupervised Learning
summary: Finding structure in data that has no labels. The setting and why it is harder to judge than supervised learning, the three families of methods (clustering, outlier detection and dimension reduction) as three questions about where data are dense, and all three applied to the wine data with the cultivar hidden, including the effect of scaling, the silhouette worked by hand, a check by resampling, and outliers that a two-dimensional map hides. Worked problems prove that the best within-cluster sum of squares never rises with k, trace the instability of two clusters to a family of nearly tied partitions, and show three unusual wines masking one another.
tags: data science, unsupervised learning, clustering, outlier detection, dimension reduction, silhouette, k-means
parent: unsupervised-learning
---

Unsupervised learning finds structure in unlabeled inputs with three families of methods: clustering (regions of high density), outlier detection (instances in sparse regions) and dimension reduction (a few derived or latent variables). On the 178 wines of the wine data with the cultivar hidden, k-means with $k = 3$ on standardized measurements puts 172 wines in a cluster dominated by their own cultivar (ARI 0.897, against 0.371 on raw measurements). The elbow, the mean silhouette (highest, 0.285, at $k = 3$) and bootstrap stability (median ARI 0.945) all favor three clusters. Two principal components carry 55.4% of the variation, and the five most isolated wines look ordinary on that map. Label-free checks can rule results out but not confirm them: the raw-data clustering is even more stable (0.982).

The wine data (Aeberhard and Forina, 1992) describe 178 wines by 13 chemical measurements, among them alcohol, flavanoids, color intensity and proline. Each wine was made from one of three grape cultivars, and [[introduction-to-supervised-learning|Introduction to Supervised Learning]] uses that label to train classifiers that name the cultivar of a new wine. Suppose instead that the label had never been recorded, and only the 13 measurements were available. There is no right answer to learn from, but there are still questions to ask. Do the wines fall into natural groups? Are some wines unlike all the others? Do the 13 measurements really vary in 13 independent ways, or do a few underlying differences account for most of them?

Answering such questions from the inputs alone is **unsupervised learning**. In this article all three questions are put to the wine data with the cultivar hidden: a clustering method divides the wines into three groups, two summary variables computed from the measurements draw a map on which the groups are plain to see, and five wines stand out as farther from their neighbors than any others. Each of these results depended on choices the data could not make, and seeing which choices, and how to check them without labels, is the main subject here.

## The setting

In supervised learning each instance has inputs $x = (x_1, \dots, x_p)$ and an output $y$, and the task is to predict $y$ from $x$. In unsupervised learning there is only $x$: a set of $n$ instances, each described by $p$ features, and no output to predict. James, Witten, Hastie and Tibshirani (2021, ch. 12) describe the goal as discovering interesting things about the measurements: whether there is an informative way to visualize them, and whether there are subgroups among the instances or among the variables. Hastie, Tibshirani and Friedman (2009, §14.1) give a more formal statement. Treat the instances as draws from an unknown probability distribution $\Pr(X)$; supervised learning asks about one aspect of it, the conditional distribution of the output given the inputs, while unsupervised learning asks about $\Pr(X)$ itself, which, they write, it must do "without the help of a supervisor or teacher providing correct answers or degree-of-error for each observation".

That view connects the main tasks, each of which asks something about where $\Pr(X)$ is large and how it is shaped. Hastie et al. (2009, §14.1) describe clustering and dimension reduction in these terms, and outlier detection fits the same picture:

- **Clustering** looks for separate regions of high density, groups of instances that are more similar to one another than to instances in other groups.
- **Outlier detection** looks for instances in regions of low density, unlike the rest.
- **Dimension reduction** asks whether the data lie close to a surface of fewer dimensions than the number of features, so that a few derived variables can describe them. When those derived variables are thought of as unobserved causes of the measured ones, they are called **latent variables**.

### Why it is harder

Supervised learning has a clear measure of success: how well the predictions match outputs that were held back, estimated by a test set or [[cross-validation]]. Unsupervised learning has no such measure. There is no held-back answer to compare against, so there is no direct way to tell whether a set of clusters or a set of outliers is correct (James et al., 2021, §12.1). Hastie et al. (2009, §14.1) put the consequence bluntly: one must "resort to heuristic arguments" both to motivate the methods and to judge their results, and because effectiveness "is a matter of opinion and cannot be verified directly", the methods have proliferated. Unsupervised learning is therefore most often part of exploratory analysis, and its results are judged by whether they hold up under checking and whether they are useful.

## Three families of methods

### Clustering

A clustering method partitions the instances into groups, usually without being told what the groups mean. Its basic ingredient is a measure of how similar two instances are, most often the Euclidean distance between their feature vectors. The main kinds differ in what they take a cluster to be:

- **Partitioning methods** such as k-means fix the number of clusters $k$ in advance and look for the partition with the smallest spread around each cluster's center. The Academics section's [[k-means|k-means]] derives the algorithm and proves that it converges, and [[k-means-in-practice|K-means in Practice]] covers starting points, choosing $k$ and scaling.
- **Hierarchical methods** build a tree of nested clusters by repeatedly merging the closest pair, and leave the number of clusters to be chosen by cutting the tree ([[hierarchical-clustering|Hierarchical Clustering]]).
- **Density-based methods** such as DBSCAN define a cluster as a region where points are crowded together, find clusters of any shape, and leave points in sparse regions unassigned ([[dbscan-outlier-detection|Detecting Outliers Using DBSCAN]]).
- **Model-based methods** assume the data come from a mixture of simple distributions, one per cluster, and estimate it. A mixture of normal distributions fitted by the expectation-maximization (EM) algorithm assigns each instance a probability of belonging to each cluster instead of a single label; Hastie et al. (2009, §14.3.7) show that when every component is a round normal distribution with the same variance, EM is a "soft" version of k-means, and that as the variance shrinks to zero the probabilities become 0 and 1 and the two methods coincide ([[model-based-clustering|Model-Based Clustering and the EM Algorithm]] derives both). The Statistics collection's [[gaussian-mixture-models|Gaussian Mixture Models]] treats mixtures with full covariance matrices, proves the facts about their likelihood that make fitting them delicate, and chooses the number of components by BIC. EM itself is a general algorithm for fitting models with unobserved variables, not a clustering method in its own right.

The [[text-clustering|Text Clustering]] topic of the Academics section applies these ideas to documents, where similarity is measured between word-count vectors. What makes clustering useful for search is the cluster hypothesis, that similar documents tend to be relevant to the same information needs; [[cluster-hypothesis|Clustering and the Cluster Hypothesis]] tests it on the Cranfield collection and finds a strong tendency, not a rule.

### Outlier detection

An **outlier** or anomaly is an instance that differs markedly from the others: a fraudulent transaction, a faulty sensor reading, a data entry error, or a genuinely rare case. Detecting outliers without labels means deciding what "differs markedly" means. Simple approaches score each instance by how far it is from its nearest neighbors, so that isolated instances score high; DBSCAN labels as noise the instances that lie in no dense region. Outliers found in this way are relative to a choice of features, scaling and threshold, and an unusual instance is not necessarily an error. The Data Exploration topic's [[detecting-outliers|Detecting Outliers]] covers checks on single variables, which are usually the first step, and then the Mahalanobis distance, isolation forests and local outlier factors for unusual combinations of several variables.

### Dimension reduction and latent variables

Many datasets have more features than independent sources of variation: measurements that move together because they reflect the same underlying property. **Principal component analysis** (PCA) replaces the features by a few uncorrelated weighted sums that keep as much of their variance as possible ([[principal-component-analysis|Principal Component Analysis]]). **Factor analysis** models the correlations among the features as the effect of a few unobserved factors, each feature also having a part of its own ([[factor-analysis|Factor Analysis]]). The Academics section's [[latent-semantic-indexing|Latent Semantic Indexing]] and [[topic-modeling|topic models]] apply the same ideas to text, finding latent dimensions or topics in the words of documents. [[probabilistic-latent-semantic-analysis|Probabilistic Latent Semantic Analysis]] is the latent-variable version of that idea: each document's words are a mixture of unobserved topics, fitted by the EM algorithm mentioned above. The Statistics collection's [[svd-in-statistics|The Singular Value Decomposition in Statistics]] proves that the principal components span the plane closest to the centered data.

Dimension reduction serves several purposes: drawing high-dimensional data in two or three dimensions, removing redundancy and noise before another method is applied, and, in the latent-variable view, naming the underlying properties.

## Three questions put to the wine data

### Distances depend on units

Clustering the wines starts with deciding when two wines are similar. The measurements are in different units with very different spreads: proline, in milligrams per liter, has a standard deviation of 314.9, while nonflavanoid phenols have one of 0.124. In the Euclidean distance between two wines, differences in proline swamp everything else, as [[k-nearest-neighbors|K-Nearest Neighbors]] shows in detail. Running k-means with $k = 3$ (20 random starts) on the raw measurements effectively clusters the wines by proline. Standardizing each measurement first, by subtracting its mean and dividing by its standard deviation, gives every measurement an equal say. The two clusterings, compared afterwards with the cultivars (rows are clusters, numbered by their majority cultivar):

| Raw measurements | Cultivar 1 | Cultivar 2 | Cultivar 3 |
|---|---|---|---|
| cluster 1 | 46 | 1 | 0 |
| cluster 2 | 0 | 50 | 19 |
| other cluster | 13 | 20 | 29 |

| Standardized measurements | Cultivar 1 | Cultivar 2 | Cultivar 3 |
|---|---|---|---|
| cluster 1 | 59 | 3 | 0 |
| cluster 2 | 0 | 65 | 0 |
| cluster 3 | 0 | 3 | 48 |

On standardized data, 172 of the 178 wines are in the cluster dominated by their own cultivar; the six exceptions are all from cultivar 2. On raw data, one cluster mixes all three cultivars. The **adjusted Rand index** (ARI), which compares two partitions and is 1 for identical ones and close to 0 for unrelated ones (see [[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]]), is 0.897 for the standardized clustering and 0.371 for the raw one. Nothing in the data says which scaling is right; the choice expresses a judgment that each measurement should count equally. Standardizing is the usual default when features are in different units, but if one feature is known to matter more, weighting it more is equally legitimate.

### How many groups?

The number three was chosen because the answer was known. Without labels, $k$ must be chosen from the data. The **within-cluster sum of squares** (WCSS), the quantity k-means minimizes, can only fall as $k$ grows: the smallest WCSS achievable with $k + 1$ clusters is never larger than with $k$ (Problem 1 under Worked problems proves it). So it can only suggest a value through a bend in its curve (an "elbow" or "knee"; [[k-means-in-practice|K-means in Practice]] tries this on news stories). A measure that can fall as well as rise is the **silhouette** (Rousseeuw, 1987). For an instance $i$ in cluster $A$, let

- $a(i)$ be the average distance from $i$ to the other members of $A$;
- $b(i)$ be the average distance from $i$ to the members of the nearest other cluster, the smallest such average over the clusters other than $A$.

The silhouette of $i$ is

$$s(i) = \frac{b(i) - a(i)}{\max\{a(i),\, b(i)\}},$$

which lies between $-1$ and $1$ whenever it is defined, because $a(i)$ and $b(i)$ are both nonnegative, so their difference is at most the larger of the two in absolute value. The formula is undefined when $a(i) = b(i) = 0$, and for an instance alone in its cluster $a(i)$ has no members to average over; Rousseeuw (1987) sets $s(i) = 0$ for a cluster of one point, and scikit-learn does the same. It is near 1 when $i$ is much closer to its own cluster than to any other, near 0 when it lies between two clusters, and negative when it is on average closer to another cluster than to its own (Rousseeuw, 1987; scikit-learn developers, 2026). The mean silhouette over all instances summarizes a whole clustering. [[clustering-evaluation|Evaluating Clusterings]] works the silhouette on six points and sets it beside the external criteria that need known classes.

For the first wine in the data, in the standardized three-cluster solution, the average distance to the other members of its cluster is $a = 3.148$, and the average distances to the members of the other two clusters are 5.707 and 6.746, so $b = 5.707$ and

$$s = \frac{5.707 - 3.148}{5.707} = 0.448.$$

Wine 72, a cultivar 2 wine, has $a = 4.763$ but an average distance of only 4.655 to one of the other clusters, so $s = (4.655 - 4.763)/4.763 = -0.023$: it is slightly closer, on average, to a cluster it was not assigned to. Seven wines have negative silhouettes. The table below covers $k = 2$ to 8, keeping for each $k$ the clustering with the smallest WCSS found in 1,000 random starts (with only 20, k-means stopped at a worse local minimum for most values of $k$). These are the lowest values found, not necessarily the minima: further starts lower them slightly at $k = 4$, 6 and 8, to 1,168.61, 1,033.31 and 919.53, with mean silhouettes of 0.258, 0.199 and 0.206, which changes none of the conclusions below.

| $k$ | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|
| WCSS | 1,649.4 | 1,270.7 | 1,168.7 | 1,095.2 | 1,033.6 | 972.1 | 921.7 |
| mean silhouette | 0.259 | 0.285 | 0.260 | 0.233 | 0.196 | 0.202 | 0.204 |

{{figure: choosing-k.svg | Choosing the number of clusters for the standardized wine data without the labels. Left: the within-cluster sum of squares falls with every added cluster, most steeply up to k = 3. Right: the mean silhouette peaks at k = 3 (0.285), with k = 2 and k = 4 next (0.26).}}

The total sum of squares, the WCSS of a single cluster, is 2,301.0. Going from one cluster to two removes 652 of it, and from two to three another 379; after that each added cluster removes about 100 or less (102 for the fourth, then 74, 62, 62 and 50). The mean silhouette is highest at $k = 3$. Both point to three clusters, which happens to be the number of cultivars. The margin over $k = 2$ and $k = 4$ is small, though, and a mean silhouette of 0.285 indicates clusters that are distinguishable but far from cleanly separated. On other data these criteria often disagree, or point to a number of clusters that matches no known grouping.

### A map in two dimensions

Principal component analysis of the 13 standardized measurements finds that the first two components, two weighted sums of the measurements, carry 36.2% and 19.2% of their total variance, 55.4% together. Plotting each wine at its two component scores gives the best two-dimensional linear picture of the data.

{{figure: wine-map.svg | The 178 wines plotted at their first two principal component scores. Left: the three k-means clusters of the standardized data, found without labels; the five wines farthest from their fifth nearest neighbor in all 13 measurements are circled. Right: the same map marked by cultivar, revealed afterwards. The clusters match the cultivars closely. The circled wines look ordinary on the map, because what makes them unusual lies in directions the map does not show.}}

The clusters occupy three regions of the map. Running k-means on the two component scores alone, instead of all 13 measurements, gives nearly the same clusters (ARI 0.932 between the two clusterings) and almost the same agreement with the cultivars (ARI 0.895). For these data, two derived variables keep almost all of the group structure, which suggests that the cultivars differ mainly along a few combinations of the measurements, as [[principal-component-analysis|Principal Component Analysis]] shows by reading the components.

### Unusual wines

A simple outlier score is the distance from each wine to its fifth nearest neighbor among the other wines, in the standardized 13-dimensional space. A wine in a crowded region has close neighbors and a small score; an isolated wine has a large one. The median score is 2.302 and the 90th percentile 3.246. The five highest are all cultivar 2 wines:

| Wine | Distance to 5th neighbor | Most extreme measurements (standardized) |
|---|---|---|
| 122 | 5.072 | ash +3.15, flavanoids +3.05, alcalinity of ash +2.70 |
| 70 | 4.826 | magnesium +3.59, ash −2.25, nonflavanoid phenols −1.78 |
| 96 | 4.678 | magnesium +4.36, proanthocyanins +2.95 |
| 74 | 4.396 | alcalinity of ash +3.15, magnesium +2.75 |
| 111 | 4.365 | proanthocyanins +3.48, ash −1.99, alcohol −1.90 |

Wine 96 has a magnesium content of 162, more than four standard deviations above the mean; wine 122 has flavanoids of 5.08 and ash of 3.23, each more than three standard deviations high. Whether these are errors, unusual vintages or simply the tail of the distribution, the data cannot say; the analysis can only point to them. The map in the figure shows a further lesson. All five lie inside the clusters on the two-dimensional map, because their unusual values are in measurements that the first two components weight lightly. An outlier in the full space need not stand out in a projection, and outlier detection should use all the features that matter, not a picture of a few of them.

### Checking without labels

With labels hidden, how could the three clusters have been checked? One check is **stability**: if the structure is real, a slightly different sample should give much the same clusters. Draw a bootstrap sample of 178 wines with replacement, cluster it, and compare the result with the full-data clustering on the same wines by the ARI. Here the full-data clustering for each $k$ is the one k-means finds with 20 starts. Over 50 bootstrap samples, the standardized three-cluster solution has a median ARI of 0.945 (interquartile range 0.907 to 0.983), while solutions with $k = 2$, 4 or 5 are markedly less stable, with medians of 0.748, 0.750 and 0.708. For $k = 2$ the spread is the widest (interquartile range 0.422 to 0.977). The reference matters for $k \ne 3$, because the 20-start clusterings for $k = 2$, 4 and 5 are not the best partitions found. Measured against the best of 1,000 starts instead, the medians are 0.652, 0.945, 0.806 and 0.719 for $k = 2$ to 5, so three clusters remain the most stable by a clear margin. Problem 2 below traces the instability of $k = 2$ to a family of nearly tied ways of splitting three groups in two.

Stability is not correctness, though. The clustering of the raw measurements, which mixes the cultivars, is even more stable, with a median ARI of 0.982, because its clusters are simply bands of proline, and bands of one variable are easy to reproduce. A stable result can be stably uninteresting. The checks available without labels (internal criteria such as the silhouette, stability under resampling, agreement between methods) can rule results out, but cannot show that a result is the meaningful one. That is finally a judgment about the domain: whether the groups correspond to something, whether the outliers turn out to be errors or discoveries, whether the derived variables can be interpreted. Here the cultivars confirmed the clusters; in a real unsupervised problem no such confirmation exists, and the groups found might be valid and useful while matching no label anyone has recorded.

## Supervised and unsupervised together

The two kinds of learning are often combined. Unsupervised methods prepare data for supervised ones: principal components can replace many correlated inputs, and cluster memberships can become new features. Clustering can suggest categories that are then labeled by people and learned by a classifier. And when only a few instances are labeled, the structure found in the unlabeled ones can help, the idea behind semi-supervised learning. The boundary between the two is defined by the data available, not by the methods: the same k-means that finds groups in unlabeled data can be compared with labels when they exist, as was done here.

## Worked problems

The three problems extend the wine analysis: one proves the property of the WCSS that the elbow rule relies on, one explains the instability of two clusters, and one shows how the outlier score can miss a small group of unusual wines. The review-pass block of the article's script recomputes every number.

**Problem 1 (the elbow curve can only fall).** Prove that the smallest WCSS achievable with $k + 1$ clusters is never larger than the smallest achievable with $k$, and check how close the 20-start runs come to the values in the table.

*Approach.* Take a best partition into $k$ clusters and build from it a partition into $k + 1$ clusters whose WCSS is no larger. The best $(k+1)$-partition can only do better still.

*The fact used.* For any finite set $C$ with mean $\bar{c}$ and any point $a$,
$$\sum_{x \in C} \lVert x - a \rVert^2 = \sum_{x \in C} \lVert x - \bar{c} \rVert^2 + \lvert C \rvert\, \lVert \bar{c} - a \rVert^2,$$
because the cross term $2 \sum_{x \in C} (x - \bar{c})^{\mathsf{T}} (\bar{c} - a)$ vanishes, the deviations from the mean summing to zero. So the mean is the point that minimizes the sum of squared distances to the set.

*Proof.* Let $W_k$ be the smallest WCSS over all partitions into $k$ clusters, attained by $C_1, \dots, C_k$, and suppose $n > k$, so that some cluster $C$ has at least two points. Pick $x_0 \in C$ and let $\bar{c}$ be the mean of $C$. Remove $x_0$ from $C$ and make it a cluster of its own, whose WCSS is 0. By the fact above, applied to $C \setminus \{x_0\}$ with $a = \bar{c}$, the WCSS of what remains of $C$ is at most
$$\sum_{x \in C \setminus \{x_0\}} \lVert x - \bar{c} \rVert^2 = \sum_{x \in C} \lVert x - \bar{c} \rVert^2 - \lVert x_0 - \bar{c} \rVert^2.$$
The other clusters are unchanged, so the new partition has WCSS at most $W_k - \lVert x_0 - \bar{c} \rVert^2 \le W_k$, and therefore $W_{k+1} \le W_k$. The inequality is strict whenever some point differs from its cluster's mean. In the standardized three-cluster solution, removing one wine from the cluster of cultivar 2 lowers that cluster's WCSS from 558.697 to 529.963, below the bound $558.697 - \lVert x_0 - \bar{c} \rVert^2 = 530.405$.

*What the proof does not cover.* The proof is about the true minima $W_k$. k-means stops at a local minimum, and nothing makes local minima fall with $k$. The table's values are the best of 1,000 starts, which are upper bounds on $W_k$ and not proven equal to it (more starts lower three of them slightly, as noted under the table). With 20 starts the WCSS for $k = 2$ to 8 exceeds the table by 0.2, 0.0, 5.4, 7.1, 5.0, 9.3 and 17.5; with one start it is 1,190.5 at $k = 4$ and 1,094.0 at $k = 6$, against 1,168.7 and 1,033.6. On these data all three sequences still fall at every step, and in each the drop from three to four clusters is less than a third of the drop from two to three, so the reading of the elbow does not depend on the number of starts. "Bends most sharply" would need a definition: by the second difference of the table's values, the bend at $k = 3$ (277) only narrowly exceeds the bend at $k = 2$ (273). The excess grows with $k$ because there are more ways to place the extra centers badly.

**Problem 2 (why two clusters are unstable).** The bootstrap gave $k = 2$ a median ARI of 0.748 with an interquartile range from 0.422 to 0.977, the widest of any $k$. Find the cause.

*Approach.* With three cultivars and two clusters, one cultivar must share a cluster with another. If the data barely prefer one pairing, resamples will choose differently. Tabulate, for each resample, which cultivar most of cultivar 2 joins.

*Solution.* The reference clustering of the bootstrap check, found with 20 starts, holds 59 cultivar 1 and 54 cultivar 2 wines in one cluster, and 17 cultivar 2 and 48 cultivar 3 wines in the other (WCSS 1,649.69): cultivar 2 is split, with its majority joined to cultivar 1. The best two-cluster partition found, with 1,000 starts (WCSS 1,649.44), splits cultivar 2 the other way: 59 cultivar 1 and 28 cultivar 2 wines, against 43 cultivar 2 and 48 cultivar 3. The two partitions agree only at ARI 0.498, yet their WCSS differ by 0.25, or 0.015%.

They are two members of a larger family. Running k-means from 2,000 single starts and grouping the local minima by how many cultivar 2 wines share the cluster of cultivar 3 gives 13 different cuts, at 17, 20, 21, 22, 23, 28, 33, 39, 40, 42, 43, 45 and 46 of the 71 cultivar 2 wines, all with WCSS between 1,649.44 and 1,655.88, within 0.4% of one another; every other local minimum found is more than 10% worse. The WCSS is nearly flat along the question of where to cut cultivar 2, because cultivar 2 lies between the other two cultivars along the first principal component of the map, so there is no natural place to cut three groups into two.

The bootstrap sees a coarse version of this. Over the 50 resamples, 27 clusterings put most of cultivar 2 with cultivar 1 and 23 put it with cultivar 3. The first kind agree closely with the 20-start reference (median ARI 0.977); the second kind disagree with it (median ARI 0.406). The ARI values form two groups, and the overall median of 0.748 lies between them and describes neither. Measured against the best partition instead, the same resamples give a median of 0.652 (interquartile range 0.530 to 0.906): no single reference is reproduced reliably. A low stability with a wide interquartile range can thus signal a family of nearly equivalent solutions rather than general noise. Reporting the distribution of the ARI, and the reference it is measured against, shows which case applies.

**Problem 3 (three unusual wines that hide one another).** The outlier score used the distance to the fifth nearest other wine. Recompute the five most isolated wines with the first to the tenth neighbor, and explain any change.

*Solution.* For the third to the eighth neighbor the top five are the same wines, 122, 70, 96, 74 and 111. With the first neighbor they are 74, 122, 60, 111 and 97, and with the second 122, 111, 74, 159 and 97: wines 70 and 96 drop out. The cause is that they are not alone. Wines 96 and 70 have the two highest magnesium values in the data (162 and 151), and wine 79, with 136, the fourth highest. The nearest other wine to both 70 and 96 is wine 79 (distances 2.752 and 2.971), and the next is each other (3.328). Each of the three has the other two nearby, so its first and second neighbor distances are small, even though the group as a whole is far from everything else. Once the score reaches the third neighbor, it must leave the group and the isolation shows. This is **masking**: a small group of unusual points hides each of its members from a score that looks only at the nearest one or two. The rule that follows: a member of a group of $g$ points has only $g - 1$ other members, so its $k$th nearest other point lies outside the group exactly when $k \ge g$, and the neighbor rank must be at least the size of the largest group of outliers one wants to find. Here $g = 3$, and the third neighbor is the first that restores wines 70 and 96. At the ninth and tenth neighbor the list changes again (wine 60 replaces 74), because the score then measures sparseness over a wider region. [[detecting-outliers|Detecting Outliers]] shows the same effect for z-scores, where two equal recording errors hide each other, and in [[dbscan-outlier-detection|Detecting Outliers Using DBSCAN]] a small group of unusual eruptions becomes a cluster of its own.

## Open questions

- **Does the gap statistic also choose three clusters?** The gap statistic of Tibshirani, Walther and Hastie (2001) compares the WCSS curve with its value on reference data drawn uniformly over the range of the data. Computing it for $k = 1$ to 8 on the standardized wine data, with 50 seeded reference sets, would show whether a third criterion agrees with the elbow and the silhouette.
- **Does resampling without replacement rank the solutions the same way?** A bootstrap sample leaves out about 37% of the wines and repeats others, and repeated wines always share a cluster. Repeating the stability check with subsamples of 80% drawn without replacement, 50 seeds per $k$, would show whether the ordering of $k = 2$ to 5 and the high stability of the raw-data clustering depend on that.
- **Are the five isolated wines errors?** The public copy of the data records no provenance for individual wines, so the data alone cannot settle it. The original measurements, or a repeat analysis of the same wines, would; this site has neither.
- **Would a Gaussian mixture choose three components?** Fitting mixtures with full covariance matrices to the standardized data for 1 to 6 components, over 30 seeded starts each, and choosing by BIC as in [[gaussian-mixture-models|Gaussian Mixture Models]], would show whether a model-based method finds the cultivars and with what agreement.

## Where it leads

The rest of the unit takes each family in turn. The Academics section's [[k-means|k-means]] and [[hierarchical-clustering|Hierarchical Clustering]] cover the two classical clustering algorithms. [[dbscan-outlier-detection|Detecting Outliers Using DBSCAN]] defines clusters by density, which gives outliers a place of their own, and shows where one density threshold fails. [[principal-component-analysis|Principal Component Analysis]] derives the components behind the wine map and the rules for how many to keep, and [[factor-analysis|Factor Analysis]] states the latent-variable model that PCA is often mistaken for and fits it to nine mental ability tests.

## In Python

scikit-learn gives unsupervised methods the same `fit` interface as supervised ones, without the output.

```python
import numpy as np
from sklearn.cluster import KMeans
from sklearn.datasets import load_wine
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.neighbors import NearestNeighbors

wine = load_wine()
X = wine.data
Z = (X - X.mean(0)) / X.std(0, ddof=1)            # standardize

for k in range(2, 9):
    km = KMeans(k, n_init=1000, random_state=0).fit(Z)   # many starts: the best WCSS
    print(k, round(km.inertia_, 1), round(silhouette_score(Z, km.labels_), 3))

labels = KMeans(3, n_init=20, random_state=0).fit(Z).labels_
print(adjusted_rand_score(wine.target, labels))   # 0.897: checked only because labels exist

scores = PCA(n_components=2).fit_transform(Z)     # the two-dimensional map

d5 = NearestNeighbors(n_neighbors=6).fit(Z).kneighbors(Z)[0][:, 5]   # 5th neighbor; 0th is itself
print(np.argsort(-d5)[:5] + 1)                    # wines 122, 70, 96, 74, 111
```

`inertia_` is the WCSS. The code was run with scikit-learn 1.6.1; the parameters it uses are unchanged in the 1.9.1 documentation (checked 23 November 2026). The numbers in this article are computed by `tools/experiments/data-science/introduction-to-unsupervised-learning.py` in the site's repository, whose review-pass block checks the worked problems with assertions.

## References

- Aeberhard, S., and Forina, M. (1992). Wine [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PC7J
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer.
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer.
- Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. *Journal of Computational and Applied Mathematics*, 20, 53–65. https://doi.org/10.1016/0377-0427(87)90125-7
- scikit-learn developers (2026). sklearn.metrics.silhouette_score. *scikit-learn 1.9.1 documentation* (accessed 23 November 2026). https://scikit-learn.org/stable/modules/generated/sklearn.metrics.silhouette_score.html
- Tibshirani, R., Walther, G., and Hastie, T. (2001). Estimating the number of clusters in a data set via the gap statistic. *Journal of the Royal Statistical Society: Series B (Statistical Methodology)*, 63(2), 411–423. https://doi.org/10.1111/1467-9868.00293
