---
title: K-Nearest Neighbors
summary: Predicting from the most similar known cases. Fix and Hodges's rule; Euclidean, Manhattan and Minkowski distances, votes and averages worked on eight points; why the inputs must share a scale (proline and the wine data); k as the control of flexibility on a simulated problem with a known Bayes error; Cover and Hart's large-sample bound, checked by simulation; the curse of dimensionality computed four ways; distance-weighted votes; and the cost of prediction. Worked problems derive the median distance to the nearest point in a ball, invert Cover and Hart's bound into a lower bound on the Bayes error, and trace why 101 neighbors lose the smallest wine cultivar.
tags: data science, k-nearest neighbors, classification, distance, feature scaling, curse of dimensionality, nonparametric methods
parent: supervised-learning
---

k-nearest neighbors predicts from the $k$ training instances closest to a query. On the wine data, 5-nearest neighbors has a ten-fold cross-validated accuracy of 0.675 on raw inputs, where proline supplies 99.77% of the squared distance over all pairs of wines, and 0.961 after standardizing. On a simulated two-class problem with Bayes error 0.1816, mean test error over 100 training sets of 200 is lowest, among odd $k$ up to 151, at $k = 21$ (0.1987), against 0.2555 at $k = 1$. Mean simulated 1-nearest-neighbor errors (ten training sets of each size) from 1,000 instances per class lie between 0.2497 and 0.2516, near the large-sample limit 0.2505 and under Cover and Hart's bound $2R^*(1 - R^*) = 0.2972$. Added noise inputs dilute the distance: 100 of them cut 5-nearest-neighbor wine accuracy from 0.961 to 0.813 (mean of 20 draws). On the wine data at $k = 101$, inverse-distance votes kept 0.972 where equal votes fell to 0.860. Limits: the bound needs data dense enough to fill the space; one simulated problem and two small datasets; only the weighted-against-equal differences, at six $k$, are tested for significance.

Eight labeled points lie in the plane, and a ninth point needs a label. Its nearest neighbor, one unit away at $(3, 4)$, is an A. The next three, at distances between 2.1 and 2.4, are all B. Asked to copy the label of the closest point, the answer is A; asked to take a vote among the three closest, the answer is B. Nothing about the data changed between the two answers, only how many neighbors were asked.

The **k-nearest-neighbor** method (k-NN) predicts in exactly this way. It finds the $k$ training instances most similar to the new one and lets their known outputs decide, by a vote for classification or an average for regression. It has no equations to fit and no coefficients to estimate: training consists of storing the data. The method rests on one assumption, that instances close in their inputs tend to have similar outputs, and the main difficulties below are ways that assumption can fail: a distance that measures the wrong thing, a neighborhood that reaches too far, or a space so large that no training instance is close to anything.

This page assumes the Bayes classifier, the Bayes error rate and the simulated two-class problem of [[introduction-to-supervised-learning|Introduction to Supervised Learning]]. It is the site's home of the nearest-neighbor classifier and regressor: distances, scaling for distance, the choice of $k$, Cover and Hart's bound, the curse of dimensionality as it affects local methods, and distance-weighted votes. Nearest-neighbor regression on the diabetes study appears in [[bias-variance-tradeoff|The Bias-Variance Tradeoff]], is tuned by [[cross-validation|Cross-Validation]] and is the model chosen on a validation set in [[training-validation-and-test-sets|Training, Validation, and Test Sets]]; [[vector-space-classification|Vector Space Classification]] applies the method to text. The page follows Hastie, Tibshirani and Friedman (2009, §2.3.2, §2.5 and §13.3), James, Witten, Hastie and Tibshirani (2021, §2.2.3), Cover and Hart (1967), Beyer, Goldstein, Ramakrishnan and Shaft (1999) and Hechenbichler and Schliep (2004).

## From Fix and Hodges to Cover and Hart

The nearest-neighbor rule began as an answer to classification without a model. Cover and Hart (1967, §I) credit the first rule of the kind, and the first analysis of its properties, to Fix and Hodges, in a 1951 report for the US Air Force School of Aviation Medicine. Fix and Hodges studied what Cover and Hart call the $k_n$-nearest-neighbor rule, a vote among the $k_n$ nearest of $n$ classified samples, and established its consistency, its error approaching the best possible, for sequences in which $k_n$ grows without limit while $k_n/n$ tends to zero. In a second report (1952) they studied its small-sample performance numerically under normal distributions.

That left a gap, which Cover and Hart (1967, §I) state: none of the earlier papers obtained analytical results in the nonparametric case for a finite sample or for a finite number of neighbors. Consistency says that enough neighbors in enough data reach the Bayes error rate. It says nothing about a fixed number of neighbors, such as one, whose vote never averages over more instances however large the sample. Cover and Hart answered for the single neighbor, in finite samples and in large ones. For any finite sample size, no $k$-nearest-neighbor rule with $k \ne 1$ has a lower probability of error than the single neighbor against every distribution: they exhibit two classes on separated unit disks where the single neighbor does strictly better (§III). And in large samples the single neighbor's error is at most twice the Bayes error rate, the result worked through in the section on one neighbor in large samples below.

## Measuring distance

Each instance is a vector of $p$ numerical inputs, a point in $p$-dimensional space, and the method needs a number that says how far apart two instances are. The usual one between $a = (a_1, \dots, a_p)$ and $b = (b_1, \dots, b_p)$ is the **Euclidean distance**, the length of the straight line between them:

$$d_2(a, b) = \sqrt{\sum_{j=1}^{p} (a_j - b_j)^2}.$$

The **Manhattan distance** adds the absolute differences instead, the distance traveled along a grid of streets:

$$d_1(a, b) = \sum_{j=1}^{p} |a_j - b_j|.$$

Both are members of the **Minkowski** family $d_q(a, b) = \bigl(\sum_j |a_j - b_j|^q\bigr)^{1/q}$, with $q = 2$ and $q = 1$ (Hechenbichler and Schliep, 2004, §2). Other data call for other measures. For documents, cosine similarity compares term vectors by their angle, so that a document's length does not count ([[cosine-similarity|Cosine Similarity]]). For categorical and mixed inputs, Hastie et al. (2009, §14.3.2 and §14.3.3) define dissimilarities attribute by attribute and combine them. [[similarity-measures-for-embeddings|Similarity Measures for Embeddings]] compares the Euclidean distance, the dot product and the cosine as rankings of learned vectors, and proves that the three rank alike for every query exactly when all stored vectors have one length.

### Eight points worked by hand

The query is $q = (3, 3)$, and each of the eight training points has a class, A or B, and a numerical output for regression. Sorted by Euclidean distance (distances rounded to three decimals):

| Point | Inputs | Class | Output | Euclidean | Manhattan |
|---|---|---|---|---|---|
| 1 | (3, 4) | A | 14 | 1.000 | 1.0 |
| 2 | (5.1, 3) | B | 9 | 2.100 | 2.1 |
| 3 | (1.5, 4.5) | B | 8 | 2.121 | 3.0 |
| 4 | (3, 0.6) | B | 6 | 2.400 | 2.4 |
| 5 | (4.5, 5) | A | 15 | 2.500 | 3.5 |
| 6 | (0.5, 1) | A | 12 | 3.202 | 4.5 |
| 8 | (6, 1) | B | 5 | 3.606 | 5.0 |
| 7 | (1, 6.2) | A | 13 | 3.774 | 5.2 |

For point 3, the Euclidean distance is $\sqrt{(1.5 - 3)^2 + (4.5 - 3)^2} = \sqrt{2.25 + 2.25} = 2.121$ and the Manhattan distance is $1.5 + 1.5 = 3$. The two measures rank the points differently: by Euclidean distance point 3 is third, by Manhattan distance fourth, behind point 4, which differs from the query in one coordinate only. The reason is general. For a difference confined to one coordinate the two distances are equal, and for a difference of the same Euclidean length spread over several coordinates the Manhattan distance is larger, by up to a factor $\sqrt{p}$ when the spread is even. With $k = 3$ the two distances therefore choose different neighbor sets (points 1, 2, 3 against 1, 2, 4), although here both sets vote B. The choice of distance decides who the neighbors are before any vote is taken.

{{figure: toy-neighbors.svg | The eight training points and the query (star). The dashed circle encloses its three nearest neighbors by Euclidean distance (one A, two B), the dotted circle its five nearest (two A, three B). The vote changes with k even though the data do not.}}

## Classification and regression by the nearest k

The k-nearest-neighbor algorithm is the same for both tasks (Hastie et al., 2009, §13.3):

1. Choose $k$ and a distance.
2. Compute the distance from the new instance to every training instance.
3. Take the $k$ training instances with the smallest distances, the **neighborhood** $N_k(x)$.
4. For classification, predict the most common class in $N_k(x)$; for regression, predict the average output, $\hat{f}(x) = \frac{1}{k} \sum_{i \in N_k(x)} y_i$.

Both predictions are estimates of the ideal ones. The fraction of the neighbors in class $j$ estimates $\Pr(Y = j \mid X = x)$, and the vote picks the largest estimate, as the Bayes classifier picks the largest true probability (James, Witten, Hastie and Tibshirani, 2021, §2.2.3, eq. 2.12). The average estimates the regression function $E(Y \mid X = x)$ by the mean output of nearby instances, because "there is typically at most one observation at any point $x$" (Hastie et al., 2009, §2.4, eq. 2.14, p. 19). Conditioning at a point is replaced by conditioning on a region near it, and how near is the question every later section returns to.

For the query $(3, 3)$ of the eight points, the votes are:

| $k$ | Neighbors | Votes A : B | Prediction |
|---|---|---|---|
| 1 | 1 | 1 : 0 | A |
| 3 | 1, 2, 3 | 1 : 2 | B |
| 5 | 1 to 5 | 2 : 3 | B |
| 7 | 1 to 6, 8 | 3 : 4 | B |

As a regression with $k = 3$, the prediction is the mean output of points 1, 2 and 3: $(14 + 9 + 8)/3 = 10.333$.

With two classes and an odd $k$ the vote cannot tie. With an even $k$, or more than two classes, it can, and a rule is needed. Hastie et al. (2009, §13.3, p. 465) break ties at random. scikit-learn's `KNeighborsClassifier` does not: in version 1.6.1, the version this page's script ran with, `predict` reaches the vote by one of three routes, an `argmax` of the class probabilities on the brute-force fast path for equal votes, and otherwise a mode of the neighbors' encoded labels (`_mode`, which calls SciPy's `mode`, or `weighted_mode` with distance weights). Each returns the first class among tied ones in the sorted list of class labels (`classes_`). That was checked in the 1.6.1 source code and by a two-point tie under each route, on 24 December 2026. A different tie, between the $k$th and $(k+1)$th neighbors at the same distance, can happen with rounded or repeated values; which of them is counted then depends on the order of the training data, as the documentation of the same version warns (scikit-learn developers, 2025).

## Inputs on a common scale

A distance treats every input alike, so an input measured in large units dominates it. The wine data (Aeberhard and Forina, 1992) record 13 chemical measurements on 178 wines from three cultivars. Their standard deviations range from 0.124 for nonflavanoid phenols to 14.3 for magnesium and 314.9 for proline, which runs from 278 to 1,680. Summed over all pairs of wines, proline contributes 99.77% of the squared Euclidean distance, magnesium 0.21%, and the other eleven measurements together 0.02%. Nearest neighbors on the raw measurements are, in effect, nearest neighbors on proline alone. Proline is recorded in whole units, and 44% of the wines (0.444) have two or more others equally near in proline; counting those ties, a wine's raw nearest neighbor is one of its nearest by proline for 0.607 of the wines, and it is never more than 31 units of proline farther than they are, against a standard deviation of 315. The other inputs only choose among wines of almost the same proline, and they barely move the classifier.

Ten-fold cross-validation (stratified, shuffled folds, random seed 0) measures the cost for 5-nearest neighbors:

| Inputs to 5-nearest neighbors | Cross-validated accuracy |
|---|---|
| raw measurements, all 13 | 0.675 |
| proline alone | 0.670 |
| standardized (mean 0, standard deviation 1) | 0.961 |
| rescaled to the range 0 to 1 | 0.955 |

On raw inputs the classifier is barely better than proline alone, and both are far worse than the same classifier after **standardizing** each input, subtracting its mean and dividing by its standard deviation. The nearest neighbor on raw inputs is the nearest on standardized inputs for only 0.056 of the wines: standardizing changes who the neighbors are, and that is what changes the accuracy.

After standardizing, each input contributes exactly 1/13 of the total squared distance over all pairs. The reason is an identity: for any values $a_1, \dots, a_n$ with mean $\bar a$, $\sum_{i<k} (a_i - a_k)^2 = n \sum_i (a_i - \bar a)^2$. Expanding $\sum_{i,k} \bigl((a_i - \bar a) - (a_k - \bar a)\bigr)^2$ over all ordered pairs gives $2n\sum_i (a_i - \bar a)^2$, because the cross terms sum to zero, and each unordered pair is counted twice. An input's share of the pair sum is therefore proportional to its variance, and standardizing makes the variances equal. Only the division matters: subtracting a mean moves every value by the same amount and leaves every distance unchanged, as Hechenbichler and Schliep (2004, §3) note. Rescaling each input to run from 0 to 1 (**min-max scaling**) equalizes ranges instead of variances and did nearly as well here, 0.955. Hastie et al. (2009, §13.3, p. 465) standardize each input before computing distances, "since it is possible that they are measured in different units".

Standardizing is not a neutral choice either. It gives every input equal weight, which is right if each matters equally and wrong if some are irrelevant, a problem the section on the curse of dimensionality measures with added noise inputs. And the means and standard deviations must be computed on the training data only and then applied to new data, or the scaling leaks information from the test set into the model ([[training-validation-and-test-sets|Training, Validation, and Test Sets]]).

## Choosing k

The number of neighbors $k$ controls how flexible the method is. With $k = 1$ each prediction copies a single training instance, so the boundary between classes follows every training point, and a single mislabeled or unusual point claims a region of its own. With $k$ equal to the size of the training set every prediction is the same, the most common class or the overall mean, and the inputs are ignored. Between the two extremes, increasing $k$ trades variance for bias, as [[bias-variance-tradeoff|The Bias-Variance Tradeoff]] derives for regression: the average of $k$ outputs varies less as $k$ grows, but the neighbors reach farther from the query, where the output may differ.

The simulated problem of [[introduction-to-supervised-learning|Introduction to Supervised Learning]] shows the effect against a known floor. Each of two equally likely classes is a mixture of three round normal clusters, the Bayes decision boundary bends around a cluster of class 0 centered at $(1.5, 0)$ among the clusters of class 1, and the Bayes error rate is 0.1816. On one training set of 200 instances (seed 742), tested on 20,000 new ones:

| $k$ | Training error | Test error |
|---|---|---|
| 1 | 0.000 | 0.2505 |
| 3 | 0.135 | 0.2303 |
| 7 | 0.195 | 0.2117 |
| 15 | 0.190 | 0.2006 |
| 31 | 0.190 | 0.1911 |
| 51 | 0.235 | 0.1971 |
| 101 | 0.300 | 0.2787 |
| 151 | 0.320 | 0.3068 |

{{figure: knn-regions.svg | Decision regions of the 1-nearest-neighbor (left) and 101-nearest-neighbor (right) classifiers on the same 200 training instances, with the Bayes boundary dashed. With one neighbor, every training point claims its own island; with 101, the boundary is smooth but has lost the cluster of class 0 in the middle.}}

With one neighbor the training error is zero, since every training instance is its own nearest neighbor, and the test error on this training set is 0.2505. With 101 neighbors, half the training set, each neighborhood stretches across clusters, and the boundary loses the bend that the Bayes boundary follows around the class 0 cluster at $(1.5, 0)$. Averaged over 100 training sets (seeds 1000 to 1099) and the same 20,000 test instances, the test error is lowest, among odd $k$ from 1 to 151, at $k = 21$, 0.1987, within two points of the Bayes error rate; it is 0.2555 at $k = 1$ and 0.2837 at $k = 151$. The curve is flat near its minimum: for every odd $k$ from 15 to 25 the mean test error lies between 0.1987 and 0.1997, so the choice within that range matters little on this problem. These are means over training sets. At $k = 21$ the 100 training sets' errors have a standard deviation of 0.0095 and a median of 0.1964.

{{figure: error-vs-k.svg | Training and test error of k-nearest neighbors against k (log scale), averaged over 100 training sets of the simulated problem. Training error rises from zero as k grows; test error falls to a minimum near k = 21 and rises again. The dotted line is the Bayes error rate, which no classifier can beat. Distance-weighted votes (dashed) are worse for small k and better for large k.}}

On real data the truth is unknown and $k$ is chosen by [[cross-validation|Cross-Validation]], which tunes $k$ for nearest-neighbor regression on the diabetes study; [[model-selection|Model Selection]] adds the one-standard-error rule, which prefers the simpler model when the curve is flat near its minimum, here the larger, smoother $k$. [[cross-validation-theory|What Cross-Validation Estimates]], one of the Statistics collection's pages on [[prediction-error-and-model-choice|Prediction Error and Model Choice]], proves what quantity a cross-validated error estimates and how it behaves. How close a $k$ chosen by cross-validation on each training set of 200 comes to the $k = 21$ found above with the truth known was not measured here.

## One neighbor in large samples: at most twice the Bayes error

The 1-nearest-neighbor rule ignores everything except the single closest training instance, and Cover and Hart (1967) bounded how much that costs once the training set is large. With two classes, write $\eta(x) = \Pr(Y = 1 \mid X = x)$. The step that needs their analysis, cited here and not proved, is the limit. Under the conditions of their theorem (§VI; with probability one, the input is a point of continuity of both class densities or a point of positive probability), as the training set grows without limit the nearest neighbor of the input converges to it, and the neighbor's label behaves like an independent draw that is class 1 with probability $\eta(x)$. Granting that, the algebra is short. The new instance is in class 1 with probability $\eta(x)$, and so, independently, is its neighbor; the rule errs when they differ, with probability

$$\eta(x)\bigl(1 - \eta(x)\bigr) + \bigl(1 - \eta(x)\bigr)\eta(x) = 2\eta(x)\bigl(1 - \eta(x)\bigr).$$

The Bayes classifier errs at $x$ with probability $r^*(x) = \min\bigl(\eta(x), 1 - \eta(x)\bigr)$ ([[empirical-risk-minimization|Empirical Risk Minimization]] proves it optimal in its Theorem 4), and $2\eta(1 - \eta) = 2r^*(1 - r^*)$ whichever of the two is smaller. Averaging over $x$, the large-sample error rate of the 1-nearest-neighbor rule is

$$R = E\bigl[2r^*(X)\bigl(1 - r^*(X)\bigr)\bigr] = 2R^*(1 - R^*) - 2\operatorname{Var}\bigl(r^*(X)\bigr) \le 2R^*(1 - R^*),$$

where $R^* = E[r^*(X)]$ is the Bayes error rate (Cover and Hart, 1967, eqs. 24 to 26). The second form follows from $E[(r^*)^2] = (R^*)^2 + \operatorname{Var}(r^*)$: $E[2r^* - 2(r^*)^2] = 2R^* - 2(R^*)^2 - 2\operatorname{Var}(r^*)$. Since $2R^*(1 - R^*) \le 2R^*$, the rule's large-sample error is at most twice the Bayes rate. It is also at least the Bayes rate itself, because $2r^*(1 - r^*) - r^* = r^*(1 - 2r^*) \ge 0$ at every $x$ when $r^* \le \frac{1}{2}$. In words: with unlimited data, one neighbor errs at least as often as the best possible rule and less than twice as often. Cover and Hart (abstract) put it this way: "it may be said that half the classification information in an infinite sample set is contained in the nearest neighbor". For $M$ classes they prove $R^* \le R \le R^*\bigl(2 - MR^*/(M - 1)\bigr)$ and state that both bounds are the tightest possible (abstract); Hastie et al. (2009, §13.3, eq. 13.5) give the general bound in another form.

On the simulated problem all three quantities can be computed by numerical integration over a grid. The Bayes error rate is $R^* = 0.1816$; integrating $2\eta(1 - \eta)$ over the input distribution gives the large-sample 1-nearest-neighbor error, 0.2505; and the bound $2R^*(1 - R^*)$ is 0.2972. Simulation, with ten training sets of each size (seeds 5000 to 5009) and the same 20,000 test instances, shows how quickly the limit is reached:

| Training instances per class | 1-NN test error (mean) | SD over 10 training sets | Median (IQR) |
|---|---|---|---|
| 100 | 0.2643 | 0.0125 | 0.2610 (0.0178) |
| 1,000 | 0.2497 | 0.0042 | 0.2504 (0.0078) |
| 10,000 | 0.2514 | 0.0026 | 0.2511 (0.0021) |
| 100,000 | 0.2516 | 0.0027 | 0.2519 (0.0040) |

The interquartile ranges use quartiles by linear interpolation.

From 1,000 instances per class on, the mean errors lie between 0.2497 and 0.2516, against the computed limit of 0.2505; on the site's reading the remaining differences are within the noise of a single test set of 20,000. Hastie et al. (2009, §13.3, p. 468) point out that the bound also works backward: "if the 1-nearest-neighbor rule has a 10% error rate, then asymptotically the Bayes error rate is at least 5%" (5.28% exactly, worked problem 2), so no method can have an error rate much below half that of the nearest neighbor. The catch, in their words, "is the asymptotic part, which assumes the bias of the nearest-neighbor rule is zero". The argument needs a neighbor at essentially the same point as the query, which needs a training set dense enough to fill the input space. The simulated problem has two inputs. How much more slowly the limit is approached when noise inputs are added, which change neither the Bayes rule nor the limit, was not measured here.

## The curse of dimensionality

Nearest-neighbor methods rely on there being training instances close to every query. In a few dimensions that is easy; in many it is impossible. Hastie et al. (2009, §2.5) call the breakdown, after Bellman (1961), the **curse of dimensionality**, and give several ways to see it, two of which follow; the third is the result of Beyer et al. (1999), and the fourth is an experiment of this site's. The script computes all four.

**Neighborhoods stop being local.** Suppose the inputs are spread uniformly over the unit cube in $p$ dimensions, and a neighborhood is a smaller cube that must hold a fraction $r$ of the data. Its volume is $r$, so its edge length is $e_p(r) = r^{1/p}$.

| Dimension $p$ | Edge to hold 1% of the data | Edge to hold 10% |
|---|---|---|
| 1 | 0.010 | 0.100 |
| 2 | 0.100 | 0.316 |
| 3 | 0.215 | 0.464 |
| 10 | 0.631 | 0.794 |
| 100 | 0.955 | 0.977 |

In ten dimensions, a neighborhood holding 1% of the data spans 63% of the range of every input. An average over such a neighborhood is no longer an average over similar instances.

**Every point is near the edge.** For $N$ points spread uniformly in the unit ball in $p$ dimensions, the median distance from the center to the nearest point is $d(p, N) = \bigl(1 - (\tfrac{1}{2})^{1/N}\bigr)^{1/p}$ (Hastie et al., 2009, eq. 2.24; derived in worked problem 1). With $N = 500$, the case Hastie et al. evaluate (§2.5, p. 23), it is 0.037 in two dimensions, 0.518 in ten, more than halfway to the boundary, and 0.936 in a hundred; simulations of 400 samples each (seed 742) give 0.037, 0.516 and 0.937. A prediction at the center of the data then has to extrapolate from points near the edge rather than interpolate between nearby ones, which Hastie et al. (§2.5) identify as the harder task.

**Distances become alike.** Beyer, Goldstein, Ramakrishnan and Shaft (1999, abstract and §1) show that under a broad set of conditions, much broader than independent and identically distributed coordinates, the distance from a query to its nearest data point approaches the distance to its farthest as the dimension grows, and they report that the effect "can occur for as few as 10-15 dimensions". [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]] states their conditions and proves the theorem. For 1,000 points uniform in the unit cube and 100 random queries (seed 742), the medians over the queries are:

| Dimension $p$ | Median nearest distance | Median farthest distance | Farthest / nearest |
|---|---|---|---|
| 2 | 0.014 | 1.070 | 79.0 |
| 10 | 0.506 | 1.873 | 3.66 |
| 100 | 3.334 | 4.764 | 1.43 |
| 1,000 | 12.176 | 13.607 | 1.12 |

In two dimensions the farthest point is dozens of times farther away than the nearest (79 times in this one draw of points and queries; the script does not repeat the draw). In a thousand dimensions the farthest point is only 12% farther away than the nearest, and "nearest" has lost most of its meaning. The theorem concerns the ratio: in the table, the gap between the median farthest and median nearest distances stays at about 1.4 from 10 to 1,000 dimensions while both distances grow.

{{figure: curse.svg | Two views of the curse of dimensionality. Left: the edge length of a sub-cube that holds a fraction r of uniformly spread data, for p = 1, 2, 3 and 10 inputs; in ten dimensions, 10% of the data needs 79% of each input's range. Right: the median ratio of the farthest to the nearest of 1,000 uniform points from a random query, falling toward 1 as the dimension grows (both axes logarithmic).}}

Uniform data are the case these calculations assume, and real data need not concentrate as fast: [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]] measures less concentration on 100-dimensional word vectors than on uniform data of the same size.

**Irrelevant inputs dilute the relevant ones.** Standardizing gives every input the same weight in the distance, so each input that carries no information adds noise to every distance. Columns of pure noise, drawn independently from a standard normal distribution, were added to the 13 wine measurements before standardizing, with 20 draws for each number of added columns (seeds 0 to 19), and each model was scored by the same ten-fold cross-validation; the table gives the mean over the 20 draws:

| Noise inputs added | 5-nearest neighbors | Logistic regression |
|---|---|---|
| 0 | 0.961 | 0.983 |
| 2 | 0.959 | 0.983 |
| 5 | 0.955 | 0.982 |
| 10 | 0.949 | 0.979 |
| 20 | 0.930 | 0.967 |
| 50 | 0.890 | 0.962 |
| 100 | 0.813 | 0.943 |

{{figure: noise-inputs.svg | Ten-fold cross-validated accuracy on the wine data as columns of pure noise are added to the 13 measurements (all standardized), averaged over 20 draws of the noise. Nearest neighbors loses accuracy steadily, from 0.961 to 0.813 with 100 noise inputs; logistic regression, which can give the noise small coefficients, falls from 0.983 to 0.943.}}

With 100 noise columns, nearest neighbors drops from 0.961 to 0.813 while logistic regression (scikit-learn 1.6.1, its default L2 penalty with $C = 1$) falls only to 0.943. Logistic regression fits a coefficient to each input and can give the useless ones small values, while the distance has no such dial; that is the site's reading, and the fitted coefficients on the noise columns were not inspected. Hastie et al. (2009, §2.5) draw the general contrast: by imposing heavy restrictions on the class of models, such as linearity, a method avoids the curse of dimensionality, and "if the assumptions are wrong, all bets are off". Choosing inputs with care, as [[feature-selection|Feature Selection]] does for text classifiers, or reducing their number first, for example with [[principal-component-analysis|Principal Component Analysis]], removes noise before the distance sees it. Neither was tried here, and whether a distance learned from the labels, such as scikit-learn's `NeighborhoodComponentsAnalysis`, recovers the lost accuracy was not measured.

## Weighting the votes by distance

A plain vote counts every neighbor equally, however far away, so a large neighborhood lets distant instances outvote near ones. A natural refinement gives closer neighbors more say. With **inverse-distance weights**, neighbor $i$ at distance $d_i$ counts $1/d_i$, and the class with the largest total weight wins; for regression, the prediction is the weighted mean $\sum_i y_i/d_i \big/ \sum_i 1/d_i$. Hechenbichler and Schliep (2004, §3) describe a general family, in which the $k$ distances are divided by the distance of the $(k+1)$th neighbor and turned into weights by a kernel function that decreases with distance; their "inversion kernel" $1/|d|$ gives the same vote as inverse-distance weights, since dividing every distance by one number scales every weight alike. They designed the weighting so that the method depends less on a bad choice of $k$: if $k$ is too large, a few neighbors with large weights dominate the rest. A [[nearest-neighbor-language-models|nearest neighbor language model]] weights by $e^{-d_i}$.

For the query $(3, 3)$ of the eight points, the weighted votes are:

| $k$ | Weight of A | Weight of B | Weighted prediction | Plain vote |
|---|---|---|---|---|
| 1 | 1.000 | 0 | A | A |
| 3 | 1.000 | 0.948 | A | B |
| 5 | 1.400 | 1.364 | A | B |
| 7 | 1.712 | 1.642 | A | B |

Point 1, at distance 1, has weight 1, while the three B points at 2.1 to 2.4 have weights of 0.42 to 0.48 each, so the close A outweighs the two nearest B points together. For this query the weighted prediction is A for every $k$ in the table, while the plain vote changes from A to B at $k = 3$. As a regression with $k = 3$, the weighted mean of outputs 14, 9 and 8 is 11.325, closer to the nearest point's 14 than the plain mean of 10.333.

Whether weighting improves accuracy depends on $k$ and on the data. On the simulated problem, averaged over the 100 training sets of 200 (seeds 1000 to 1099) and the 20,000 test instances used in the section on choosing $k$, inverse-distance weighting has the higher mean test error at every odd $k$ from 3 to 33 (0.2240 against 0.2142 at $k = 5$; 0.2060 against 0.1997 at $k = 15$) and the lower at every odd $k$ from 35 to 151 (0.2056 against 0.2204 at $k = 51$; 0.2267 against 0.2657 at $k = 101$); at $k = 1$ the two rules are the same. Its best, 0.2020 at $k = 29$, is close to the best plain vote, 0.1987 at $k = 21$. Those ranges describe means. At six values of $k$ the script also tests the differences, with paired t-tests whose unit is the training set (100 independent draws, all scored on the one test set of 20,000, so the test is conditional on that test set) and Holm's correction over the six: weighting had the lower error on 0 of the 100 training sets at $k = 5$, 5 at $k = 15$, 12 at $k = 21$ (87 higher, one equal) and 29 at $k = 29$ (70 higher, one equal), and on 91 at $k = 51$ and all 100 at $k = 101$. All six differences are significant at 0.05 after correction, the weakest at $k = 29$ (adjusted p = 0.0056) and the others with adjusted p below $10^{-15}$. One reading, consistent with these numbers and with Hechenbichler and Schliep's design aim though not tested separately: with large $k$ the weights let the nearby neighbors dominate the distant ones the large neighborhood takes in, and with small $k$ they give the single closest neighbor more influence than it already has, which adds variance.

On the wine and breast cancer data (Wolberg, Mangasarian, Street and Street, 1993), with standardized inputs and ten-fold cross-validation (stratified, shuffled folds, seed 0):

| $k$ | Wine, equal | Wine, weighted | Breast cancer, equal | Breast cancer, weighted |
|---|---|---|---|---|
| 1 | 0.955 | 0.955 | 0.953 | 0.953 |
| 5 | 0.961 | 0.961 | 0.965 | 0.965 |
| 15 | 0.978 | 0.972 | 0.960 | 0.961 |
| 25 | 0.977 | 0.977 | 0.953 | 0.954 |
| 51 | 0.956 | 0.972 | 0.949 | 0.949 |
| 101 | 0.860 | 0.972 | 0.933 | 0.940 |

The direction is similar on these two datasets. Near the best $k$ the two kinds of vote are within a point of each other; at $k = 51$ and 101 weighting is as good or better on both, and it protects against neighborhoods that are too wide. With 101 neighbors, more than half of the 160 or so wines in each training fold, the plain vote on the wine data falls to 0.860, because the smallest cultivar, 48 wines in all, is outnumbered in its own neighborhoods: 20 of its 48 wines are assigned to cultivar 2 and one to cultivar 1 (worked problem 3 traces how). The weighted vote stays at 0.972. On these three problems, weighting was cheap insurance against choosing $k$ too large rather than a way to beat a well-chosen $k$.

## The cost of prediction

A nearest-neighbor model costs nothing to fit and a great deal to use. A naive prediction computes the distance to all $n$ training instances, $p$ subtractions each, for every query, and the whole training set must be kept. Spatial data structures such as k-d trees and ball trees organize the training points so that many of them can be ruled out without computing their distances; scikit-learn's default (`algorithm='auto'`) chooses among them and brute-force search from the data passed to `fit` (scikit-learn developers, 2025). They lose their advantage as the dimension grows: [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]] measures a k-d tree on 100-dimensional word vectors that computed almost every distance anyway. Beyer et al. (1999, abstract and §1) trace the problem to the distances themselves and infer from the published experiments that, at 10 to 15 dimensions, a linear scan through all the points would often have outperformed the indexing methods proposed, on the workloads those papers studied. Approximate search methods trade a small chance of missing the true nearest neighbor for large gains in speed. [[vector-search|Vector Search]] treats such methods, among them the graph index [[hnsw|HNSW]], and [[benchmarking-vector-indexes|Benchmarking Vector Indexes]] measures the collection sizes below which an exact scan was faster, or simply the better choice. How much an approximate neighbor search costs a classifier in accuracy was not measured here.

The method's strengths are the reverse of its costs. It assumes nothing about the form of the relationship, so it can follow boundaries of any shape, including classes made of several separate clusters, as the 21-neighbor rule did within two points of the Bayes rate on the simulated problem. It handles any number of classes without modification. And each prediction comes with its own explanation: the training instances that produced it, which can be shown to a person. What it cannot offer is a global summary, such as a coefficient saying how much an input matters, since it has fitted none.

## Terms used on this page

- **Bayes error rate** $R^*$: the lowest error rate any classifier can reach on a problem; $r^*(x)$ is the Bayes classifier's error probability at the input $x$.
- **Curse of dimensionality**: the breakdown of local methods as the number of inputs grows, because neighborhoods that hold a fixed share of the data stop being local.
- **Euclidean, Manhattan and Minkowski distances**: the straight-line distance, the sum of absolute differences, and the family $d_q$ that contains both.
- **Inverse-distance weights**: votes or averages in which a neighbor at distance $d$ counts $1/d$.
- **k-nearest neighbors (k-NN)**: prediction by a vote or average over the $k$ training instances closest to the query.
- **Min-max scaling**: rescaling each input to run from 0 to 1.
- **Neighborhood** $N_k(x)$: the $k$ training instances closest to $x$.
- **Standardizing**: subtracting each input's mean and dividing by its standard deviation.

## Worked problems

These problems were written for this article; the first is adapted from Exercise 2.3 of Hastie et al. (2009), whose solution here is our own. The script `tools/experiments/data-science/k-nearest-neighbors.py` computes every number in them.

**Problem 1 (the nearest point to the center).** *For $N$ points spread uniformly and independently in the unit ball in $p$ dimensions, derive the median distance from the center to the nearest point, $d(p, N) = \bigl(1 - (\tfrac12)^{1/N}\bigr)^{1/p}$ (Hastie et al., 2009, eq. 2.24), and say what it means for $N = 500$.*

*Solution.* The volume of a ball of radius $r$ in $p$ dimensions is $r^p$ times the volume of the unit ball, so for one uniform point $X$, $P(\lVert X\rVert \le r) = r^p$ for $0 \le r \le 1$. The nearest of the $N$ points is farther than $r$ exactly when all $N$ are, and the points are independent, so

$$P\bigl(\min_i \lVert X_i\rVert > r\bigr) = (1 - r^p)^N.$$

This decreases from 1 at $r = 0$ to 0 at $r = 1$, so the median is the $r$ at which it equals one half: $1 - r^p = (\tfrac12)^{1/N}$, which gives the formula. For $N = 500$, $1 - (\tfrac12)^{1/500} = 0.0013853$, close to $\ln 2/500 = 0.0013863$ because $1 - e^{-u} \approx u$ for small $u$. So the median nearest point bounds a ball holding about 0.14% of the volume, and its radius is that fraction raised to the power $1/p$: 0.037 for $p = 2$, 0.518 for $p = 10$ and 0.936 for $p = 100$, the values in the section on the curse of dimensionality, which the simulations reproduced (0.037, 0.516 and 0.937). It is the edge-length calculation of "Neighborhoods stop being local" again, with a ball in place of a cube: holding a fixed small fraction of the data takes a radius that approaches the whole range as $p$ grows.

**Problem 2 (reading the Bayes error off a nearest-neighbor error).** *Turn Cover and Hart's two-class bound $R \le 2R^*(1 - R^*)$ into a lower bound on the Bayes error rate $R^*$, evaluate it for $R = 0.10$ and for the simulated problem's large-sample $R = 0.2505$, and explain why the bound is not attained there.*

*Solution.* The inequality $2R^*(1 - R^*) \ge R$ is $2(R^*)^2 - 2R^* + R \le 0$, a quadratic in $R^*$ whose roots are $\bigl(1 \pm \sqrt{1 - 2R}\bigr)/2$. It holds between the roots, and since $R^* \le \frac12$ only the lower root matters:

$$\frac{1 - \sqrt{1 - 2R}}{2} \;\le\; R^* \;\le\; R,$$

the upper bound being the other half of Cover and Hart's result. For $R = 0.10$ the lower bound is 0.0528, which Hastie et al. (2009, §13.3) round to "at least 5%". For the simulated problem, $R = 0.2505$ gives $0.1468 \le R^* \le 0.2505$, and the true value 0.1816 lies inside. The bound is not attained because of the variance term in $R = 2R^*(1 - R^*) - 2\operatorname{Var}\bigl(r^*(X)\bigr)$: the conditional Bayes error $r^*(x)$ varies over the plane, near 0 deep inside a cluster and near $\frac12$ on the boundary, with variance 0.0233 (standard deviation 0.153), and $2 \times 0.0233$ is the gap between 0.2972 and 0.2505. The bound is attained only when $r^*$ is the same everywhere with probability one, which is Cover and Hart's condition for equality (eq. 26).

The bound needs the asymptotic error. Plugging in the error measured with 100 training instances per class, 0.2643, gives 0.1567, still below 0.1816 here, but a finite-sample error carries the bias of a neighbor that is not at the query, and nothing guarantees that the resulting number is a valid lower bound.

**Problem 3 (why 101 neighbors lose the smallest cultivar).** *With standardized inputs and $k = 101$, the equal vote assigns 20 of the 48 cultivar 3 wines to cultivar 2 and one to cultivar 1 in ten-fold cross-validation, while the inverse-distance vote gets 47 of them right. Trace the cause in the neighborhoods.*

*Solution.* Each training fold holds 43 or 44 cultivar 3 wines, so a cultivar 3 wine can have at most 44 cultivar 3 wines among its 101 neighbors, and the other 57 or more neighbors come from cultivars 1 and 2. A plain vote is then lost whenever cultivar 1 or cultivar 2 supplies more neighbors than cultivar 3, or as many, since a tie goes to the class listed first; here cultivar 2 does so for 20 wines and cultivar 1 for one. Computing the neighborhoods fold by fold confirms it. For the 21 misclassified wines, the neighborhoods hold on average 15.6 wines of cultivar 1, 43.5 of cultivar 2 and 41.9 of cultivar 3. Cultivar 3's count ranges from 37 to 44, nearly all of the cultivar 3 wines available, and the 27 correctly classified wines have 42 to 44. The failure is arithmetic, not a matter of dissimilar chemistry: the nearest ten neighbors of the misclassified wines are cultivar 3 wines (a median of 10 out of 10, at least 5), but the vote counts the 91 farther wines as much as those ten. An equal vote cannot give a class more votes than it has training instances, so a $k$ above the smallest class's size lets larger classes outvote it in its own region; here $k = 101$ is more than twice 44.

Inverse-distance weights restore the near neighbors' say. For the same 21 wines, cultivar 3 receives between 40.0% and 58.1% of the total weight, the largest share for 20 of them, and the weighted vote classifies 47 of the 48 cultivar 3 wines correctly. The cure follows from the cause: keep $k$ well below the size of the smallest class, or weight the votes.

## A neighbor is only as near as its distance and its data

k-nearest neighbors makes one assumption, that instances close in their inputs have similar outputs, and its accuracy is the accuracy of that assumption as the distance and the data realize it. The distance decides who the neighbors are: the Euclidean and Manhattan distances chose different three neighbors for the same query, and on raw wine measurements proline supplied 99.77% of the squared distance, at 0.675 accuracy for 5-nearest neighbors against 0.961 standardized. The number of neighbors decides how far "near" reaches: on the simulated problem the mean test error fell from 0.2555 at one neighbor to 0.1987 at 21 and rose again, and at 101 neighbors the wine vote let distant wines outvote near ones, which inverse-distance weights largely undid (47 of the 48 wines of the smallest cultivar right). Density decides whether near means anything at all: Cover and Hart's large-sample analysis, which gives at most twice the Bayes error, assumes a neighbor at the query; with two inputs, the simulated problem's mean 1-nearest-neighbor errors were close to the limit it gives, 0.2505, from 1,000 instances per class on, while for uniform data in many dimensions every point lies near the edge, and for 1,000 uniform points in 1,000 dimensions the median farthest point is only 12% farther than the median nearest.

[[support-vector-machines|Support Vector Machines]] takes the opposite route to the same classification problem: instead of consulting the training instances near each query, it fits one boundary, placed with the widest margin, and bends it with kernels, among them the radial basis function, itself a function of the Euclidean distance that the wine inputs had to be scaled for. [[naive-bayes|Naive Bayes Classification]], in the Information Retrieval collection, models each class with independent inputs and so imposes a form where nearest neighbors imposes none. The same neighbor search, done at scale over learned vectors, is the subject of [[vector-search|Vector Search]], and [[vector-space-classification|Vector Space Classification]] classifies text by its nearest neighbors under cosine similarity.

## In Python

```python
from sklearn.datasets import load_wine
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_wine(return_X_y=True)
folds = StratifiedKFold(10, shuffle=True, random_state=0)

raw = KNeighborsClassifier(n_neighbors=5)
scaled = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5))
print(cross_val_score(raw, X, y, cv=folds).mean())      # 0.675
print(cross_val_score(scaled, X, y, cv=folds).mean())   # 0.961

search = GridSearchCV(scaled, {'kneighborsclassifier__n_neighbors': range(1, 52, 2),
                               'kneighborsclassifier__weights': ['uniform', 'distance']}, cv=folds)
search.fit(X, y)
print(search.best_params_)

model = scaled.fit(X, y)
dist, idx = model[-1].kneighbors(model[0].transform(X[:1]), n_neighbors=5)
print(idx, dist)                    # the five training wines nearest the first wine
```

`n_neighbors` sets $k$ (default 5), `weights='distance'` gives inverse-distance votes, and `metric` and `p` choose the distance: the default is Minkowski with `p=2`, the Euclidean distance, and `p=1` gives Manhattan (scikit-learn developers, 2025, for version 1.6.1, the version the script ran with). `KNeighborsRegressor` averages instead of voting. The `kneighbors` method returns the neighbors themselves, which is how a single prediction is explained. Putting the scaler in a pipeline makes cross-validation fit it to the training folds only. The experiments' numbers in this article are computed by `tools/experiments/data-science/k-nearest-neighbors.py` in the site's repository, and the simulated problem is defined in `tools/experiments/data-science/dsdata.py`.

## References

- Aeberhard, S., and Forina, M. (1992). Wine [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PC7J
- Bellman, R. E. (1961). *Adaptive Control Processes: A Guided Tour*. Princeton University Press. Cited from Hastie, Tibshirani and Friedman (2009, §2.5).
- Beyer, K., Goldstein, J., Ramakrishnan, R., and Shaft, U. (1999). When is "nearest neighbor" meaningful? In C. Beeri and P. Buneman (Eds.), *Database Theory: ICDT'99* (Lecture Notes in Computer Science, Vol. 1540, pp. 217–235). Springer. Technical report version (University of Wisconsin–Madison, Computer Sciences TR 1377, 1998); quotations follow its abstract.
- Cover, T. M., and Hart, P. E. (1967). Nearest neighbor pattern classification. *IEEE Transactions on Information Theory*, 13(1), 21–27.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- Hechenbichler, K., and Schliep, K. (2004). *Weighted k-nearest-neighbor techniques and ordinal classification* (Discussion Paper 399, SFB 386). Ludwig-Maximilians-Universität München.
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer.
- scikit-learn developers (2025). KNeighborsClassifier. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/generated/sklearn.neighbors.KNeighborsClassifier.html Accessed 24 December 2026.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
