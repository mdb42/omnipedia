---
title: Introduction to Unsupervised Learning
summary: Finding structure in data without labels. The setting as a question about the distribution of the inputs, why results cannot be scored directly, and clustering, outlier detection and dimension reduction as questions about where data are dense. All three put to the wine data with cultivars hidden: scaling, which turns raw k-means into bands of proline; the elbow and the silhouette for the number of clusters; a two-component map hiding the most isolated wines; bootstrap stability counted by resample. Worked problems prove that the best within-cluster sum of squares never rises with k, trace the instability of two clusters to nearly tied partitions, and show unusual wines masking one another.
tags: data science, unsupervised learning, clustering, outlier detection, dimension reduction, silhouette, k-means
parent: unsupervised-learning
---

Unsupervised learning looks for structure in inputs with no output to predict: groups of similar instances (clustering), instances unlike the rest (outlier detection) and a few variables that summarize many (dimension reduction). On the 178 wines of the wine data with the cultivar hidden, k-means with three clusters on standardized measurements puts 172 wines in a cluster dominated by their own cultivar (adjusted Rand index, ARI, 0.897); on raw measurements its clusters are bands of proline (ARI 0.371). The elbow of the within-cluster sum of squares, the mean silhouette (highest, 0.285, at three clusters) and bootstrap stability (median ARI 0.945 over 50 resamples, higher than with two, four or five clusters on 33, 49 and 48 of them) all favor three. Two principal components carry 55.4% of the variance; the five most isolated wines look ordinary there. Limits: one dataset; the proline bands, which mix the cultivars, have a median stability of 0.982 (worst resample 0.381, against 0.828), so label-free checks can rule results out but not confirm them.

A table of 178 wines gives 13 chemical measurements for each wine and, in one more column, the grape it was made from. The wine data (Aeberhard and Forina, 1992) are such a table, for wines grown in the same region of Italy; the measurements include alcohol, flavanoids, color intensity and proline, and 59 wines come from the first cultivar, 71 from the second and 48 from the third. [[introduction-to-supervised-learning|Introduction to Supervised Learning]] uses that column to train classifiers that name the cultivar of a new wine. Suppose instead that the column had never been recorded. There is no right answer to learn from, but three questions can still be put to the 13 measurements: whether the wines fall into natural groups, whether some wines are unlike all the others, and whether the measurements vary in 13 independent ways or a few underlying differences account for most of their variation.

Answering such questions from the inputs alone is **unsupervised learning**. Its difficulty is that no answer is held back to score a result against: a clustering, a list of outliers or a set of derived variables cannot be checked the way a classifier's predictions are checked against held-out labels. On the wine data the cultivar plays the part of that missing answer. It is hidden throughout the analysis and revealed only afterwards, which shows both what the methods find and which of their results depended on choices the data could not make: how to scale the measurements, how many clusters to ask for, which picture to look at and how many neighbors to count.

This page assumes the wine data and the supervised setting of [[introduction-to-supervised-learning|Introduction to Supervised Learning]], the effect of scale on distances shown in [[k-nearest-neighbors|K-Nearest Neighbors]], and resampling from [[bootstrap-method|The Bootstrap Method]]. It is the site's home of the three families of unsupervised methods as views of one problem, of checking a clustering by its stability under resampling, and of the neighbor rank of a nearest-neighbor outlier score; the silhouette is at home in [[clustering-evaluation|Evaluating Clusterings]] and the adjusted Rand index in [[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]]. It follows Hastie, Tibshirani and Friedman (2009, §14.1 and §14.3) and James, Witten, Hastie and Tibshirani (2021, ch. 12).

## Unsupervised learning asks about the distribution of the inputs

In supervised learning each instance has inputs $x = (x_1, \dots, x_p)$ and an output $y$, and the task is to predict $y$ from $x$. In unsupervised learning there is only $x$: $n$ instances, each described by $p$ features, and no output. James, Witten, Hastie and Tibshirani (2021, ch. 12, p. 495) describe the goal as discovering interesting things about the measurements: whether there is an informative way to visualize the data, and whether there are subgroups among the variables or among the observations. Hastie, Tibshirani and Friedman (2009, §14.1, p. 486) give a more formal statement. Treat the instances as draws from an unknown probability distribution $\Pr(X)$. Supervised learning asks about one aspect of the joint distribution of inputs and output, the conditional distribution $\Pr(Y \mid X)$, and mostly about its location; unsupervised learning asks about $\Pr(X)$ itself, which it must do "without the help of a supervisor or teacher providing correct answers or degree-of-error for each observation". Estimating $\Pr(X)$ directly works in two or three dimensions and fails in many, through the curse of dimensionality, so in practice methods settle for cruder descriptions of where $\Pr(X)$ is large (Hastie et al., 2009, §14.1, p. 486).

That view connects the main tasks, each of which asks where $\Pr(X)$ is large or small and how it is shaped. Hastie et al. (2009, §14.1, p. 486) describe principal components and related methods as looking for low-dimensional surfaces that represent high data density, which shows whether the variables can be treated as functions of a smaller set of "latent" variables, and cluster analysis as looking for regions that contain the modes of $\Pr(X)$. Outlier detection fits the same picture as the search for instances where $\Pr(X)$ is small; that extension is the site's.

- **Clustering** looks for separate regions of high density: groups of instances that are more similar to one another than to instances in other groups.
- **Outlier detection** looks for instances in regions of low density, unlike the rest.
- **Dimension reduction** asks whether the data lie close to a surface of fewer dimensions than the number of features, so that a few derived variables can describe them. When those derived variables are thought of as unobserved causes of the measured ones, they are called **latent variables**.

## Without an output, results cannot be scored directly

A supervised method has a clear measure of success: how well its predictions match outputs held back from fitting, estimated on a test set or by [[cross-validation]]. Unsupervised learning has no such measure. James et al. (2021, §12.1, p. 496) give the reason: a supervised model can be checked by how well it predicts the response on observations not used to fit it, but in unsupervised learning "there is no way to check our work because we don't know the true answer". Hastie et al. (2009, §14.1, p. 487) draw the consequence: one must "resort to heuristic arguments" both to motivate the methods and to judge their results, and they trace the heavy proliferation of proposed methods to this situation, "since effectiveness is a matter of opinion and cannot be verified directly".

Held-out data do not rescue the most common clustering criterion either. The within-cluster dissimilarity generally falls as clusters are added even when it is computed on an independent test set, because many cluster centers fill the feature space and lie close to every point, so cross-validation cannot choose the number of clusters (Hastie et al., 2009, §14.3.11, p. 519). James et al. (2021, §12.1, p. 496) note that unsupervised learning is often performed as part of an exploratory data analysis. Its results are then judged by whether they survive checking and whether they prove useful, and the wine data below show what such checks can and cannot settle.

## Three families of methods

Clustering, outlier detection and dimension reduction each come in several kinds, which differ in what they take a cluster, an outlier or an underlying variable to be.

### Clustering

A clustering method partitions the instances into groups without being told what the groups mean. Its basic ingredient is a measure of how far apart two instances are, most often the Euclidean distance between their feature vectors. Hastie et al. (2009, §14.3.3, p. 506) argue that choosing this measure matters far more to the success of a clustering than choosing the algorithm; the wine data below show how much rescaling the measurements alone changes what k-means finds. The main kinds of algorithm differ in what they take a cluster to be:

- **Partitioning methods** such as k-means fix the number of clusters $k$ in advance and look for the partition with the smallest spread around each cluster's center. [[k-means|The k-means Algorithm]] derives the algorithm and proves that it converges, and [[k-means-in-practice|K-means in Practice]] covers starting points, choosing $k$ and scaling.
- **Hierarchical methods** build a tree of nested clusters by repeatedly merging the two closest clusters, and leave the number of clusters to be chosen by cutting the tree ([[hierarchical-clustering|Hierarchical Clustering]]).
- **Density-based methods** such as DBSCAN take a cluster to be a region where points are crowded together, find clusters of any shape, and leave points in sparse regions unassigned ([[dbscan-outlier-detection|Detecting Outliers Using DBSCAN]]).
- **Model-based methods** assume the data come from a mixture of simple distributions, one per cluster, and estimate it. A mixture of normal distributions fitted by the expectation-maximization (EM) algorithm assigns each instance a probability of belonging to each cluster instead of a single label. Hastie et al. (2009, §14.3.7, p. 512) state that when every component is a normal distribution with the same covariance matrix $\sigma^2 I$, EM is a "soft" version of k-means, and that as $\sigma^2$ shrinks to zero the probabilities become 0 and 1 and the two methods coincide; [[model-based-clustering|Model-Based Clustering and the EM Algorithm]] derives EM and that limit. [[gaussian-mixture-models|Gaussian Mixture Models]], in the Statistics collection, treats mixtures with full covariance matrices, proves that their likelihood is unbounded, which makes fitting them delicate, and chooses the number of components by BIC. EM itself is a general algorithm for fitting models with unobserved variables, not a clustering method in its own right.

The articles under [[text-clustering|Text Clustering]], in the Information Retrieval collection, apply these ideas to documents, where similarity is measured between vectors of word weights. What makes clustering useful for search is the cluster hypothesis, that closely associated documents tend to be relevant to the same requests; [[cluster-hypothesis|Clustering and the Cluster Hypothesis]] tests it on the Cranfield collection and finds a strong tendency, not a rule.

### Outlier detection

An **outlier** or anomaly is an instance that differs markedly from the others: a data entry error, a faulty sensor reading, a fraudulent transaction or a genuinely rare case. Detecting outliers without labels means deciding what "differs markedly" means. A simple approach scores each instance by its distance to its nearest neighbors, so that isolated instances score high; DBSCAN labels as noise the instances that lie in no dense region. An outlier found in this way is relative to a choice of features, scaling, number of neighbors and threshold, and an unusual instance is not necessarily an error. [[detecting-outliers|Detecting Outliers]] covers checks on single variables, usually the first step, then the Mahalanobis distance for unusual combinations of several variables, and isolation forests and local outlier factors more briefly.

### Dimension reduction and latent variables

Many datasets have more features than independent sources of variation: measurements that move together because they reflect the same underlying property. **Principal component analysis** (PCA) replaces the features by a few uncorrelated weighted sums that keep as much of their variance as possible ([[principal-component-analysis|Principal Component Analysis]]). **Factor analysis** models the correlations among the features as the effect of a few unobserved factors, each feature also having a part of its own ([[factor-analysis|Factor Analysis]]). [[latent-semantic-indexing|Latent Semantic Indexing]] and the pages under [[topic-modeling|Topic Modeling]], in the Information Retrieval collection, apply the same ideas to text, finding latent dimensions or topics in the words of documents. [[probabilistic-latent-semantic-analysis|Probabilistic Latent Semantic Analysis]] is the latent-variable form of that idea: each document's words are a mixture of unobserved topics, fitted by the EM algorithm. [[svd-in-statistics|The Singular Value Decomposition in Statistics]], in the Statistics collection, proves that the leading principal components span the plane closest to the centered data.

Dimension reduction serves several purposes: drawing high-dimensional data in two or three dimensions, removing redundancy before another method is applied, and, in the latent-variable view, naming the underlying properties.

## Distances depend on units: k-means on raw and standardized wines

Clustering the wines starts with deciding when two wines are similar, and on the wine data that decision settles the answer. The 13 measurements have very different spreads: proline has a standard deviation of 314.9, while nonflavanoid phenols have one of 0.124 (sample standard deviations). In the Euclidean distance between two wines, differences in proline swamp everything else, as [[k-nearest-neighbors|K-Nearest Neighbors]] shows in detail. Run k-means with $k = 3$ on the raw measurements (scikit-learn 1.6.1, the best of 20 runs from k-means++ starts, seed 0) and its three clusters are three bands of proline, from 278 to 590, from 600 to 937 and from 970 to 1,680: exactly the partition k-means finds from proline alone (adjusted Rand index 1.000 between the two). Standardizing each measurement first, by subtracting its mean and dividing by its standard deviation, gives every measurement variance 1. Averaged over all pairs of wines, a measurement's squared difference is twice its variance (Hastie et al., 2009, §14.3.3, eq. 14.27, p. 505, with the variance's divisor $n$), so after standardizing each measurement makes the same average contribution to the squared distance between two wines. The two clusterings, compared afterwards with the cultivars (rows are clusters, numbered by their majority cultivar):

| Raw measurements | Proline | Cultivar 1 | Cultivar 2 | Cultivar 3 |
|---|---|---|---|---|
| cluster 1 | 970 to 1,680 | 46 | 1 | 0 |
| cluster 2 | 278 to 590 | 0 | 50 | 19 |
| cluster 3 | 600 to 937 | 13 | 20 | 29 |

| Standardized measurements | Cultivar 1 | Cultivar 2 | Cultivar 3 |
|---|---|---|---|
| cluster 1 | 59 | 3 | 0 |
| cluster 2 | 0 | 65 | 0 |
| cluster 3 | 0 | 3 | 48 |

On standardized data, 172 of the 178 wines are in the cluster dominated by their own cultivar; the six exceptions are all from cultivar 2. On raw data, the band of middling proline mixes all three cultivars. The **adjusted Rand index** (ARI) compares two partitions of the same instances: it is 1 for identical partitions and has expected value 0 for partitions that agree only by chance ([[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]] derives it). Against the cultivars it is 0.897 for the standardized clustering and 0.371 for the raw one. The cultivars enter only after the fact, in comparisons like this one: k-means never sees them, and in a real unsupervised problem this check would not exist.

Nothing in the data says which scaling is right. Standardizing expresses a judgment that each measurement should count equally, and the description of the data in the UCI repository suggests standardizing for some uses, giving as an example classifiers that are not scale invariant (Aeberhard and Forina, 1992). Hastie et al. (2009, §14.3.3, p. 506) caution that giving every attribute equal influence, "although this may seem reasonable, and is often recommended", can be "highly counterproductive": when some attributes separate the groups better than others, equal influence can obscure the groups. On the wine data standardizing brought the clusters much closer to the cultivars; where one measurement is known to matter more, weighting it more is equally legitimate.

## Choosing the number of clusters without labels

The number three was chosen above because the answer was known; without labels, $k$ must be chosen from the data. The **within-cluster sum of squares** (WCSS), the sum over clusters of the squared distances from each instance to its cluster's mean, is the quantity k-means minimizes. Its smallest achievable value with $k + 1$ clusters is never larger than with $k$ (Problem 1 under Worked problems proves it), so it cannot be minimized over $k$ and can only suggest a value through a bend in its curve, an "elbow". Hastie et al. (2009, §14.3.11, p. 519) give the reasoning behind the bend: if the data hold some number of well-separated groups, then up to that number each added cluster separates groups that were merged and the criterion falls steeply, while beyond it an added cluster must split a natural group, which lowers it less. They call the approach "somewhat heuristic". [[k-means-in-practice|K-means in Practice]] tries it on news stories.

A criterion that can fall as well as rise with $k$ is the **silhouette**, introduced by Rousseeuw (1987). For an instance $i$ in a cluster $A$ that has at least one other member, let

- $a(i)$ be the average distance from $i$ to the other members of $A$;
- $b(i)$ be the average distance from $i$ to the members of the nearest other cluster, the smallest such average over the clusters other than $A$.

The silhouette of $i$ is

$$s(i) = \frac{b(i) - a(i)}{\max\{a(i),\, b(i)\}}.$$

An instance alone in its cluster has no $a(i)$ and is given $s(i) = 0$ (Batool and Hennig, 2020, Definition 2.1). scikit-learn 1.6.1 does the same, and also returns 0 when $a(i) = b(i) = 0$, where the formula is undefined (scikit-learn developers, 2025). Because $a(i)$ and $b(i)$ are nonnegative, their difference is at most the larger of the two in absolute value, so $-1 \le s(i) \le 1$. The silhouette is near 1 when $i$ is much closer to its own cluster than to any other, near 0 when it lies about as close to the nearest other cluster as to its own, and negative when it is on average closer to another cluster than to its own. The mean silhouette over all instances summarizes a whole clustering. Choosing $k$ to make it largest is widespread, and Batool and Hennig (2020, §1) note that this use rests on "a far from comprehensive evaluation and theoretical basis". [[clustering-evaluation|Evaluating Clusterings]] works the silhouette on six points and sets it beside the criteria that need known classes.

For the first wine in the data, in the standardized three-cluster solution, the average distance to the other members of its cluster is $a = 3.148$, and the average distances to the members of the other two clusters are 5.707 and 6.746, so $b = 5.707$ and

$$s = \frac{5.707 - 3.148}{5.707} = 0.448.$$

Wine 72, a cultivar 2 wine, has $a = 4.763$ but an average distance of only 4.655 to one of the other clusters, so $s = (4.655 - 4.763)/4.763 = -0.023$: it is slightly closer, on average, to a cluster it was not assigned to. Seven of the 178 wines have negative silhouettes in this solution.

The table covers $k = 2$ to 8 on the standardized data, keeping for each $k$ the clustering with the smallest WCSS that k-means found in 1,000 runs from k-means++ starts (seed 0); with 20 runs, k-means stopped at a worse local minimum for six of the seven values of $k$. These are the lowest values found, not proven minima: other runs lower them slightly at $k = 4$, 6 and 8, to 1,168.61, 1,033.31 and 919.53, with mean silhouettes of 0.258, 0.199 and 0.206, which changes none of the conclusions below.

| $k$ | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|
| WCSS | 1,649.4 | 1,270.7 | 1,168.7 | 1,095.2 | 1,033.6 | 972.1 | 921.7 |
| mean silhouette | 0.259 | 0.285 | 0.260 | 0.233 | 0.196 | 0.202 | 0.204 |

{{figure: choosing-k.svg | Choosing the number of clusters for the standardized wine data without the labels. Left: the within-cluster sum of squares falls with every added cluster, most steeply up to k = 3. Right: the mean silhouette peaks at k = 3 (0.285), with k = 2 and k = 4 next (0.26).}}

Read by the size of its drops, the WCSS curve points to three clusters, and so does the silhouette. The total sum of squares, the WCSS of a single cluster, is 2,301.0, which is $177 \times 13$ because each of the 13 standardized measurements has sample variance 1. Going from one cluster to two removes 652 of it, and from two to three another 379; after that each added cluster removes about 100 or less (102 for the fourth, then 74, 62, 61 and 50). The mean silhouette is highest at $k = 3$, the number of cultivars. Its margin over $k = 2$ and $k = 4$ is small (0.285 against 0.259 and 0.260), and 0.285 is far from the values near 1 of clusters whose members are much closer to one another than to any other cluster. Only these two criteria were computed here. The gap statistic of Tibshirani, Walther and Hastie (2001), which compares the curve of the logarithm of the within-cluster dissimilarity with its expected value for data spread uniformly over a rectangle containing the data (Hastie et al., 2009, §14.3.11, p. 519), was not.

## A map in two principal components

Principal component analysis of the 13 standardized measurements, through the eigenvectors of their correlation matrix, finds that the first two components, two weighted sums of the measurements, carry 36.2% and 19.2% of their total variance, 55.4% together. Plotting each wine at its two component scores gives the projection onto a plane that keeps the most variance; the signs of the components, which PCA leaves open, are chosen so that flavanoids weigh positively in the first and color intensity in the second. [[principal-component-analysis|Principal Component Analysis]] derives the components and the rules for how many to keep.

{{figure: wine-map.svg | The 178 wines plotted at their first two principal component scores. Left: the three k-means clusters of the standardized data, found without labels; the five wines farthest from their fifth nearest neighbor in all 13 measurements are circled. Right: the same map marked by cultivar, revealed afterwards. The clusters match the cultivars closely. The circled wines look ordinary on the map, because what makes them unusual lies in directions the map does not show.}}

The clusters occupy three regions of the map, and cultivar 2 lies between the other two along the first component, with mean scores of 2.28, −0.04 and −2.74 for cultivars 1, 2 and 3. Running k-means on the two component scores alone, instead of all 13 measurements, gives nearly the same clusters (ARI 0.932 between the two clusterings) and almost the same agreement with the cultivars (ARI 0.895, against 0.897). On these data two derived variables keep almost all of the group structure. In the site's reading, this suggests that the cultivars differ mainly along a few combinations of the measurements; [[principal-component-analysis|Principal Component Analysis]] reads the map against the measurements in a biplot, where cultivar 1 lies toward the phenolic measurements and cultivar 3 away from them.

## Unusual wines: the distance to the fifth nearest neighbor

A simple outlier score for the wines is the distance from each wine to its fifth nearest neighbor among the other wines, in the standardized 13-dimensional space. A wine in a crowded region has close neighbors and a small score; an isolated wine has a large one. The median score is 2.302 and the 90th percentile 3.246. The five highest are all cultivar 2 wines:

| Wine | Distance to 5th neighbor | Most extreme measurements (standardized) |
|---|---|---|
| 122 | 5.072 | ash +3.15, flavanoids +3.05, alcalinity of ash +2.70 |
| 70 | 4.826 | magnesium +3.59, ash −2.25, nonflavanoid phenols −1.78 |
| 96 | 4.678 | magnesium +4.36, proanthocyanins +2.95 |
| 74 | 4.396 | alcalinity of ash +3.15, magnesium +2.75 |
| 111 | 4.365 | proanthocyanins +3.48, ash −1.99, alcohol −1.90 |

Wine 96 has a magnesium content of 162, more than four standard deviations above the mean; wine 122 has flavanoids of 5.08 and ash of 3.23, each more than three standard deviations high. Whether these are errors, unusual vintages or simply the tail of the distribution, the data cannot say. The public copy records nothing about individual wines beyond the 13 measurements and the cultivar, so the analysis can only point to them.

The five most isolated wines lie inside the clusters on the two-component map, because little of what makes them unusual lies in the map's plane. The share of a wine's squared standardized distance from the mean that falls in the plane of the first two components is 0.049 for wine 122 and between 0.149 and 0.229 for the other four, against a median of 0.599 over all 178 wines. Scored on the map itself, by the distance to the fifth nearest wine there, they rank between 61st and 114th of the 178. An outlier in the full space need not stand out in a projection, so outlier detection should use all the features that matter, not a picture of a few of them.

## Checking clusters without labels: stability and its limits

With the labels hidden, the three clusters could still have been checked for **stability**: if a structure is real, a slightly different sample should give much the same clusters. James et al. (2021, §12.4.3, p. 530) note that clustering methods are generally not very robust to perturbations of the data and recommend clustering subsets of the data to see how robust the clusters are. Here each check draws a bootstrap sample of 178 wines with replacement (seeds 0 to 49), clusters it with k-means (20 runs, seeded by the same number), and compares the result with the full-data clustering on the same wines by the ARI. The full-data clustering for each $k$ is the one k-means finds with 20 runs (seed 0). The table gives the median and interquartile range of the ARI over the 50 resamples.

| Data and $k$ | Median ARI | Interquartile range |
|---|---|---|
| standardized, $k = 2$ | 0.748 | 0.422 to 0.977 |
| standardized, $k = 3$ | 0.945 | 0.907 to 0.983 |
| standardized, $k = 4$ | 0.750 | 0.694 to 0.802 |
| standardized, $k = 5$ | 0.708 | 0.639 to 0.776 |
| raw, $k = 3$ | 0.982 | 0.945 to 1.000 |

Three clusters have the highest median of the standardized solutions. Each resample gives one ARI for every $k$, so the solutions can also be compared resample by resample. Against the 20-run references, three clusters had the higher ARI on 33 of the 50 resamples against two clusters (13 lower, 4 tied), on 49 against four and on 48 against five. These counts describe resamples of these 178 wines, not new samples of wine. No significance test is reported, because over resamples of one dataset its p-value depends on how many resamples are drawn.

The reference matters for $k \ne 3$, because the 20-run clusterings for $k = 2$, 4 and 5 are not the best partitions found, while for $k = 3$ the 20-run clustering reaches the lowest WCSS found in 1,000 runs. Measured against the best of 1,000 runs instead, the medians are 0.652, 0.945, 0.806 and 0.719 for $k = 2$ to 5, and three clusters again have the higher ARI on most resamples: on 38, 44 and 50 of the 50 against two, four and five clusters. For $k = 2$ the spread is the widest (interquartile range 0.422 to 0.977 against the 20-run reference), and Problem 2 below traces it to a family of nearly tied ways of splitting three groups in two.

Stability is not correctness. The raw-data clustering, which mixes the cultivars, has a higher median ARI than the standardized one, 0.982 against 0.945, and the higher ARI on 28 of the 50 resamples (17 lower, 5 tied), but its worst resample fell to 0.381 against 0.828. Neither clustering is the more stable on every resample. The raw clusters are bands of one variable, and in the site's reading such bands are easy to reproduce, since a resample has only to place two cut points in proline. A stable result can be stably uninteresting. The checks available without labels (internal criteria such as the silhouette, stability under resampling, agreement between methods) can rule results out, as instability counts against two clusters here, but none of them can show that a result is the meaningful one. That is finally a judgment about the domain: whether the groups correspond to something, whether the outliers turn out to be errors or discoveries, whether the derived variables can be interpreted. James et al. (2021, §12.4.3, p. 530) advise that clustering results should not be taken "as the absolute truth about a data set" but as "a starting point for the development of a scientific hypothesis and further study, preferably on an independent data set". Here the cultivars confirmed the clusters; in a real unsupervised problem no such confirmation exists, and the groups found might be valid and useful while matching no label anyone has recorded.

The stability check was run only with bootstrap samples. A bootstrap sample repeats some wines and leaves out about 37% of them (on average, $(1 - 1/178)^{178} \approx 0.367$), and repeated wines always share a cluster; whether subsamples drawn without replacement would rank $k = 2$ to 5 the same way, or rate the raw clustering as highly, was not measured.

## Supervised and unsupervised learning together

Supervised and unsupervised learning are often combined. Unsupervised methods prepare data for supervised ones: principal components can replace many correlated inputs, and cluster memberships can become new features. Clustering can suggest categories that people then label and a classifier learns. When only a few instances are labeled, the structure found in the unlabeled ones can help, the idea behind semi-supervised learning. The boundary between the two kinds of learning is set by the data available, not by the methods: the same k-means that finds groups in unlabeled wines was compared with the cultivars here once they were revealed.

## Terms used on this page

- **Adjusted Rand index (ARI)**: agreement between two partitions of the same instances, 1 for identical partitions and 0 on average for partitions that agree only by chance.
- **Bootstrap stability**: agreement, measured here by the ARI, between the clustering of a resample drawn with replacement and the full-data clustering of the same instances.
- **Clustering**: a partition of the instances into groups found without labels.
- **Dimension reduction**: describing data by fewer derived variables than measured features.
- **Elbow**: a bend in the curve of the within-cluster sum of squares against $k$, read as a suggested number of clusters.
- **Latent variable**: an unobserved variable thought of as a cause of several measured ones.
- **Masking**: a group of unusual points hiding its members from a score that looks only at their nearest neighbors.
- **Outlier**: an instance that differs markedly from the others.
- **Silhouette**: for one instance, $(b - a)/\max(a, b)$, where $a$ is its average distance to its own cluster and $b$ to the nearest other cluster; the mean silhouette averages it over all instances.
- **Standardizing**: subtracting each measurement's mean and dividing by its standard deviation.
- **Within-cluster sum of squares (WCSS)**: the sum over clusters of the squared distances from each instance to its cluster's mean; scikit-learn's `inertia_`.

## Worked problems

The three problems extend the wine analysis: one proves the property of the WCSS that the elbow relies on, one explains the instability of two clusters, and one shows how the outlier score can miss a small group of unusual wines. The page's script prints every number in them.

**Problem 1 (the elbow curve can only fall).** Prove that the smallest WCSS achievable with $k + 1$ clusters is never larger than the smallest achievable with $k$, and check how close runs from fewer starts come to the values in the table.

*Approach.* Take a best partition into $k$ clusters and build from it a partition into $k + 1$ clusters whose WCSS is no larger. The best $(k+1)$-partition can only do better still.

*The fact used.* For any finite set $C$ of points with mean $\bar{c}$ and any point $a$,
$$\sum_{x \in C} \lVert x - a \rVert^2 = \sum_{x \in C} \lVert x - \bar{c} \rVert^2 + \lvert C \rvert\, \lVert \bar{c} - a \rVert^2,$$
because the cross term $2 \sum_{x \in C} (x - \bar{c})^{\mathsf{T}} (\bar{c} - a)$ vanishes, the deviations from the mean summing to zero. So the mean is the point that minimizes the sum of squared distances to the set.

*Proof.* Let $W_k$ be the smallest WCSS over all partitions of $n$ points into $k$ clusters, attained by $C_1, \dots, C_k$, and suppose $n > k$, so that some cluster $C$ has at least two points. Pick $x_0 \in C$ and let $\bar{c}$ be the mean of $C$. Remove $x_0$ from $C$ and make it a cluster of its own, whose WCSS is 0. By the fact above, applied to $C \setminus \{x_0\}$ with $a = \bar{c}$, the WCSS of what remains of $C$ is at most
$$\sum_{x \in C \setminus \{x_0\}} \lVert x - \bar{c} \rVert^2 = \sum_{x \in C} \lVert x - \bar{c} \rVert^2 - \lVert x_0 - \bar{c} \rVert^2.$$
The other clusters are unchanged, so the new partition has WCSS at most $W_k - \lVert x_0 - \bar{c} \rVert^2 \le W_k$, and therefore $W_{k+1} \le W_k$. The inequality is strict whenever some point of a cluster with at least two points differs from its cluster's mean. In the standardized three-cluster solution, removing one wine from the cluster of 65 cultivar 2 wines lowers that cluster's WCSS from 558.697 to 529.963, below the bound $558.697 - \lVert x_0 - \bar{c} \rVert^2 = 530.405$.

*What the proof does not cover.* The proof is about the true minima $W_k$. k-means stops at a local minimum, and nothing makes local minima fall with $k$. The table's values are the best of 1,000 runs, which are upper bounds on $W_k$ and not proven equal to it (other runs lower three of them slightly, as noted under the table). With 20 runs the WCSS for $k = 2$ to 8 exceeds the table by 0.2, 0.0, 5.4, 7.1, 5.0, 9.3 and 17.5, largest at $k = 8$ but not rising at every step; with one run it is 1,190.5 at $k = 4$ and 1,094.0 at $k = 6$, against 1,168.7 and 1,033.6. On these data all three sequences (1, 20 and 1,000 runs) still fall at every step, and in each the drop from three to four clusters is less than a third of the drop from two to three, so the reading of the elbow does not depend on the number of runs. Where the curve bends most sharply needs a definition: by the second difference $W_{k-1} - 2W_k + W_{k+1}$ of the table's values (with $W_1 = 2{,}301.0$), the bend at $k = 3$ (277) only narrowly exceeds the bend at $k = 2$ (273).

**Problem 2 (why two clusters are unstable).** The bootstrap gave $k = 2$ a median ARI of 0.748 with an interquartile range from 0.422 to 0.977, the widest of any $k$. Find the cause.

*Approach.* With three cultivars and two clusters, one cultivar must share a cluster with another. If the data barely prefer one pairing, resamples will choose differently. Tabulate, for each resample, which cultivar most of cultivar 2 joins.

*Solution.* The reference clustering of the bootstrap check, found with 20 runs, holds 59 cultivar 1 and 54 cultivar 2 wines in one cluster, and 17 cultivar 2 and 48 cultivar 3 wines in the other (WCSS 1,649.69): cultivar 2 is split, with its majority joined to cultivar 1. The best two-cluster partition found, with 1,000 runs (WCSS 1,649.44), splits cultivar 2 the other way: 59 cultivar 1 and 28 cultivar 2 wines, against 43 cultivar 2 and 48 cultivar 3. The two partitions agree only at ARI 0.498, yet their WCSS differ by 0.25, or 0.015%.

They are two members of a larger family. Running k-means from 2,000 single starts (seeds 0 to 1,999) and grouping the local minima by how many cultivar 2 wines share the cluster of cultivar 3 gives 13 different cuts, at 17, 20, 21, 22, 23, 28, 33, 39, 40, 42, 43, 45 and 46 of the 71 cultivar 2 wines, all with WCSS between 1,649.44 and 1,655.88, within 0.4% of the best; every other local minimum found is more than 10% worse. The WCSS is nearly flat along the question of where to cut cultivar 2. In the site's reading, the reason is the arrangement on the map: cultivar 2 lies between the other two cultivars along the first principal component (mean scores 2.28, −0.04 and −2.74), so there is no natural place to cut three groups into two.

The bootstrap sees a coarse version of this. Over the 50 resamples, 27 clusterings put most of cultivar 2 with cultivar 1 and 23 put it with cultivar 3. The first kind agree closely with the 20-run reference (median ARI 0.977); the second kind disagree with it (median ARI 0.406). The ARI values form two groups, and the overall median of 0.748 lies between them and describes neither. Measured against the best partition instead, the same resamples give a median of 0.652 (interquartile range 0.530 to 0.906): no single reference is reproduced reliably. A low stability with a wide interquartile range can thus signal a family of nearly equivalent solutions rather than general noise. Reporting the distribution of the ARI, and the reference it is measured against, shows which case applies.

**Problem 3 (three unusual wines that hide one another).** The outlier score used the distance to the fifth nearest other wine. Recompute the five most isolated wines with the first to the tenth neighbor, and explain any change.

*Solution.* For the third to the eighth neighbor the top five are the same wines, 122, 70, 96, 74 and 111. With the first neighbor they are 74, 122, 60, 111 and 97, and with the second 122, 111, 74, 159 and 97: wines 70 and 96 drop out. The cause is that they are not alone. Wines 96 and 70 have the two highest magnesium values in the data (162 and 151), and wine 79, with 136, the fourth highest. The nearest other wine to both 70 and 96 is wine 79 (distances 2.752 and 2.971), and the next is each other (3.328). Each of the two has the other and wine 79 nearby, so its first and second neighbor distances are small, even though the group as a whole is far from everything else. Once the score reaches the third neighbor, it must leave the group and the isolation shows.

This is **masking**: a small group of unusual points hides each of its members from a score that looks only at the nearest one or two. The rule that follows is a counting argument. A member of a group of $g$ points has only $g - 1$ other members, so its $k$th nearest other point lies outside the group whenever $k \ge g$; when the other members are its nearest points, as they are for wines 70 and 96, it lies inside for every $k < g$. The neighbor rank must therefore be at least the size of the largest group of outliers one wants to find. Here $g = 3$, and the third neighbor is the first that restores wines 70 and 96. At the ninth and tenth neighbor the list changes again (wine 60 replaces 74). [[detecting-outliers|Detecting Outliers]] shows the same effect for z-scores, where two equal recording errors hide each other, and in [[dbscan-outlier-detection|Detecting Outliers Using DBSCAN]] a small group of unusual eruptions becomes a cluster of its own.

## Label-free checks can rule a structure out, not confirm it

Every result on this page depended on a choice the data could not make. Scaling turned k-means from three bands of proline (ARI 0.371 with the cultivars) into clusters that match the cultivars closely (0.897). The number of clusters rested on silhouette margins of 0.026 over two clusters and 0.025 over four, and on a bend that, measured by second differences, barely favors three over two; the bootstrap counts favored three more clearly, but the proline bands also score highly on stability (median ARI 0.982). The two-component map kept the group structure and hid the five most isolated wines, and the neighbor rank decided whether two of them counted as isolated at all. Without labels, a clustering can be checked for internal coherence, stability under resampling and agreement between methods, and these checks can count against a result, as instability counted against two clusters. They cannot certify one: on 50 bootstrap resamples the proline bands, which mix the cultivars, had a median ARI of 0.982 against 0.945 for the clustering that matched them, though a far worse worst case (0.381 against 0.828). What a structure means is settled outside the data, here by the hidden cultivars, in practice by knowledge of the domain or by new data.

[[k-means|The k-means Algorithm]] proves that k-means converges and shows where it stops short of the best partition, and [[k-means-in-practice|K-means in Practice]] measures what seeding, restarts and the choice of $k$ change on news stories. [[hierarchical-clustering|Hierarchical Clustering]] builds the tree of nested clusters under four linkages. [[dbscan-outlier-detection|Detecting Outliers Using DBSCAN]] defines clusters by density, which gives outliers a place of their own, and shows where one density threshold fails. [[principal-component-analysis|Principal Component Analysis]] derives the components behind the wine map and the rules for how many to keep, and [[factor-analysis|Factor Analysis]] states the latent-variable model, sets it beside principal component analysis and fits it to nine mental ability tests taken by 301 schoolchildren.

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
    km = KMeans(k, n_init=1000, random_state=0).fit(Z)   # many runs: the best WCSS
    print(k, round(km.inertia_, 1), round(silhouette_score(Z, km.labels_), 3))

labels = KMeans(3, n_init=20, random_state=0).fit(Z).labels_
print(adjusted_rand_score(wine.target, labels))   # 0.897: checked only because labels exist

scores = PCA(n_components=2).fit_transform(Z)     # the two-dimensional map

d5 = NearestNeighbors(n_neighbors=6).fit(Z).kneighbors(Z)[0][:, 5]   # 5th neighbor; 0th is itself
print(np.argsort(-d5)[:5] + 1)                    # wines 122, 70, 96, 74, 111
```

`inertia_` is the WCSS. In scikit-learn 1.6.1, the version that computed this page's numbers, `KMeans` starts from k-means++ by default and, with `n_init` left at its default of `'auto'`, makes a single run from such a start, so the 20 and 1,000 runs above are set explicitly (checked in the 1.6.1 docstring on 26 December 2026; scikit-learn developers, 2025). The parameters the code uses are unchanged in the 1.9.1 documentation (checked 23 November 2026). The signs of the scores from `PCA` may differ from the map's, whose signs the page's script fixes. The numbers in this article are computed by `tools/experiments/data-science/introduction-to-unsupervised-learning.py` in the site's repository, which asserts the values the page states.

## References

- Aeberhard, S., and Forina, M. (1992). Wine [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PC7J
- Batool, F., and Hennig, C. (2020). Clustering with the average silhouette width. arXiv:1910.11339v4.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Corrected 12th printing (2017), from the authors' site.
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Corrected printing of June 2023, from the authors' site.
- Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. *Journal of Computational and Applied Mathematics*, 20, 53–65. https://doi.org/10.1016/0377-0427(87)90125-7 Cited from Batool and Hennig (2020).
- scikit-learn developers (2025). KMeans, silhouette_score and silhouette_samples. *scikit-learn 1.6.1*, `sklearn/cluster/_kmeans.py` and `sklearn/metrics/cluster/_unsupervised.py`. Docstrings and source code read in the installed package on 26 December 2026.
- scikit-learn developers (2026). sklearn.metrics.silhouette_score. *scikit-learn 1.9.1 documentation* (accessed 23 November 2026). https://scikit-learn.org/stable/modules/generated/sklearn.metrics.silhouette_score.html
- Tibshirani, R., Walther, G., and Hastie, T. (2001). Estimating the number of clusters in a data set via the gap statistic. *Journal of the Royal Statistical Society: Series B (Statistical Methodology)*, 63(2), 411–423. https://doi.org/10.1111/1467-9868.00293 Cited from Hastie, Tibshirani and Friedman (2009, §14.3.11).
