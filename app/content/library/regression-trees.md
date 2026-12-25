---
title: Regression Trees
summary: How a tree predicts a number, on 442 diabetes patients. Why each leaf predicts its mean; the residual-sum-of-squares split criterion as a weighted comparison of two means; splitting by hand on eight patients; the depth-2 tree for all 442 and its staircase; why stopping at the first weak split fails, on a simulated checkerboard; cost-complexity (weakest-link) pruning derived and worked by hand; and the penalty chosen by cross-validation, with a nested estimate and a comparison with linear regression. Worked problems prove that the pruning recursion finds the best subtree, show why every single checkerboard split is worthless, and read what the nested estimate measured.
tags: data science, decision trees, regression, CART, pruning, cost-complexity pruning, weakest-link pruning, cross-validation
parent: tree-models-in-practice
---

A regression tree predicts each leaf's mean, the constant that minimizes squared error, and chooses each split to maximize the drop in residual sum of squares (RSS), $\frac{n_L n_R}{n}(\bar{y}_L - \bar{y}_R)^2$: the squared gap between the two sides' means, weighted toward balanced splits, so no split raises the training RSS. Cost-complexity pruning charges $\alpha$ per leaf; collapsing in turn the weakest links, the branches that save the least RSS per leaf, gives nested subtrees containing the best one for every $\alpha$ (Breiman et al., 1984, as Hastie et al. report; checked at 114 values on one tree). On 442 diabetes patients, 10-fold cross-validation chooses four leaves (training $R^2$ 0.433); repeating the whole procedure inside each fold gives a cross-validated $R^2$ of 0.332, against 0.484 for linear regression on the same folds. On a simulated checkerboard no single split has any population gain, so stopping at the first weak split finds nothing. Limits: one real dataset; the comparisons are untested, over folds that are not independent.

Disease progression one year after baseline varies widely among the 442 patients of a diabetes study (Efron, Hastie, Johnstone and Tibshirani, 2004): its mean is 152.13, and predicting that mean for everyone leaves a total sum of squares of 2,621,009. A regression tree with two levels of questions sorts the patients into four groups. It asks first whether the serum measurement S5 is at most 4.6, then, on each side, whether body mass index (BMI) is below a threshold near 27, and it predicts each group's average: 96.3 for the 171 patients low on both, 225.9 for the 108 high on both, and 159.7 and 162.7 for the two mixed groups. Those four numbers remove 0.433 of the squared error on these 442 patients, the data that chose them. Which questions to ask, why the answer is a group average, and how many questions to allow are what a regression tree method has to decide.

A **regression tree** is a decision tree whose outcome is a number: it cuts the inputs into rectangles by thresholds on one input at a time and predicts a constant in each. The method is the regression half of CART (Breiman, Friedman, Olshen and Stone, 1984), and squared error fixes every part of it: the constant in a leaf, the choice of each split, and the penalty used to cut a grown tree back. Trees matter because they need no decision about which inputs to transform or which interactions to include; their price, measured on this page, is that a tree spends data finding thresholds and so can describe its training data far better than it predicts new patients.

This page assumes the parts of a tree, recursive binary splitting and the instability of trees from [[introduction-to-decision-trees|Introduction to Decision Trees]]; the mean as the best constant under squared error from [[regression-loss-functions|Loss Functions for Regression]]; and K-fold and nested cross-validation from [[cross-validation|Cross-Validation]], with the one-standard-error rule of [[model-selection|Model Selection]]. It is the site's home of the split criterion for squared error, the identity that turns it into a comparison of two means, and cost-complexity (weakest-link) pruning. It follows James, Witten, Hastie and Tibshirani (2021, §8.1.1 and §8.1.3) and Hastie, Tibshirani and Friedman (2009, §9.2.2 and §9.2.4).

## What a leaf should predict

A leaf predicts its mean because squared error asks for it. Suppose the tree has already divided the inputs into regions $R_1, \dots, R_M$, and every case that falls in region $R_m$ receives the same prediction $c_m$. Judged by squared error, the best $c_m$ minimizes the sum over the region's training cases

$$\sum_{i \in R_m} (y_i - c_m)^2.$$

Setting the derivative with respect to $c_m$ to zero gives $-2 \sum_{i \in R_m} (y_i - c_m) = 0$, so $n_m c_m = \sum_{i \in R_m} y_i$ and

$$c_m = \bar{y}_{R_m},$$

the mean outcome of the $n_m$ training cases in the region; the second derivative, $2 n_m$, is positive, so this is a minimum (Hastie et al., 2009, eq. 9.11). [[regression-loss-functions|Loss Functions for Regression]] proves the same result for a constant prediction and shows that absolute error would ask for the median instead. What remains in a leaf, the sum of squared deviations from its mean, is the leaf's contribution to the **residual sum of squares**, and the RSS of the whole tree is

$$\mathrm{RSS} = \sum_{m=1}^{M} \sum_{i \in R_m} \bigl(y_i - \bar{y}_{R_m}\bigr)^2$$

(James et al., 2021, eq. 8.1). A good tree has a small RSS, and the algorithm's job is to choose regions that make it small.

## Choosing one split

A regression tree is grown one split at a time because searching all collections of rectangles at once is computationally infeasible (James et al., 2021, §8.1.1). A single split takes the cases in a node and divides them by one input $X_j$ and a threshold $s$ into

$$R_1(j, s) = \{X \mid X_j \le s\} \quad\text{and}\quad R_2(j, s) = \{X \mid X_j > s\},$$

and the best split is the pair $(j, s)$ that minimizes the RSS of the two halves,

$$\sum_{i:\, x_i \in R_1(j,s)} \bigl(y_i - \bar{y}_{R_1}\bigr)^2 + \sum_{i:\, x_i \in R_2(j,s)} \bigl(y_i - \bar{y}_{R_2}\bigr)^2.$$

The sources differ on where the boundary case $X_j = s$ goes. Hastie et al. (2009, eq. 9.12) put it on the left, as scikit-learn does and as this page does; James et al. (2021, eqs. 8.2 and 8.3) put it on the right. With thresholds placed between observed values, as below, the choice changes nothing. For each input, only thresholds between adjacent distinct values give different splits, so an input with $k$ distinct values in the node offers $k - 1$ candidates.

### A split compares two means

The reduction in RSS that a split achieves has a closed form that says what the criterion rewards. Write $n$ for the number of cases in the node, $\bar{y}$ for their mean, and $n_L, \bar{y}_L$ and $n_R, \bar{y}_R$ for the counts and means on the left and right. The derivation splits each deviation from the node mean into a deviation from its side's mean plus that side's offset, and the cross terms vanish.

**The derivation.** For a case on the left, $y_i - \bar{y} = (y_i - \bar{y}_L) + (\bar{y}_L - \bar{y})$. Squaring and summing over the left side, the cross term vanishes because deviations from $\bar{y}_L$ sum to zero, leaving $\sum_L (y_i - \bar{y}_L)^2 + n_L(\bar{y}_L - \bar{y})^2$. Doing the same on the right and adding,

$$\underbrace{\sum_{i} (y_i - \bar{y})^2}_{\text{RSS before}} = \underbrace{\sum_{L} (y_i - \bar{y}_L)^2 + \sum_{R} (y_i - \bar{y}_R)^2}_{\text{RSS after}} + n_L (\bar{y}_L - \bar{y})^2 + n_R (\bar{y}_R - \bar{y})^2.$$

The node mean is the weighted average of the side means, $\bar{y} = (n_L \bar{y}_L + n_R \bar{y}_R)/n$, so $\bar{y}_L - \bar{y} = n_R (\bar{y}_L - \bar{y}_R)/n$ and $\bar{y}_R - \bar{y} = -n_L (\bar{y}_L - \bar{y}_R)/n$. Substituting, the last two terms become $(n_L n_R^2 + n_R n_L^2)(\bar{y}_L - \bar{y}_R)^2 / n^2$, and since $n_L + n_R = n$,

$$\text{RSS before} - \text{RSS after} = \frac{n_L\, n_R}{n} \bigl(\bar{y}_L - \bar{y}_R\bigr)^2.$$

In words: a split removes the squared gap between its two means, times a factor that is largest for an even split. Three consequences follow. A split can never increase the RSS, because the reduction is a square times a positive number, so training error never rises as a tree grows; it stays the same only for a split whose two sides have equal means. Minimizing the RSS after a split is the same as maximizing this reduction. And the reduction rewards a large gap and a balanced split at once: a threshold that peels off a single case multiplies the squared gap by $(n-1)/n$, less than 1, while an even split multiplies it by $n/4$.

The identity also makes the search fast. Sort the node's cases by $X_j$ and move the threshold from left to right one case at a time, keeping running totals of $n_L$ and $\sum_L y_i$; the two means, and so each candidate's reduction, then cost a constant amount of work, and all thresholds on one input are scored in one pass after an $O(n \log n)$ sort.

## Eight patients by hand

The first eight patients in the diabetes data are enough to run the whole split search by hand. These are their BMI, their S5 (described in the scikit-learn documentation as "possibly log of serum triglycerides level") and their progression after one year:

| Patient | BMI | S5 | Progression $y$ |
|---|---|---|---|
| 1 | 32.1 | 4.8598 | 151 |
| 2 | 21.6 | 3.8918 | 75 |
| 3 | 30.5 | 4.6728 | 141 |
| 4 | 25.3 | 4.8903 | 206 |
| 5 | 23.0 | 4.2905 | 135 |
| 6 | 22.6 | 4.1897 | 97 |
| 7 | 22.0 | 3.9512 | 138 |
| 8 | 26.2 | 4.2485 | 63 |

The mean progression of the eight is 125.75, and predicting that mean for all of them leaves an RSS of 14,885.50. With eight distinct values, each input offers seven thresholds, placed at midpoints between adjacent values. The two tables give, for each threshold, the patients sent left, the two means and the RSS after the split (values rounded to two decimals).

| BMI ≤ | Left | Means (left, right) | RSS after |
|---|---|---|---|
| 21.8 | 2 | 75.00, 133.00 | 11,942.00 |
| 22.3 | 2, 7 | 106.50, 132.17 | 13,897.33 |
| 22.8 | 2, 7, 6 | 103.33, 139.20 | 12,473.47 |
| 24.15 | + 5 | 111.25, 140.25 | 13,203.50 |
| 25.75 | + 4 | 130.20, 118.33 | 14,621.47 |
| 28.35 | + 8 | 119.00, 146.00 | 13,792.00 |
| 31.3 | + 3 | 122.14, 151.00 | 14,156.86 |

| S5 ≤ | Left | Means (left, right) | RSS after |
|---|---|---|---|
| 3.9215 | 2 | 75.00, 133.00 | 11,942.00 |
| 4.07045 | 2, 7 | 106.50, 132.17 | 13,897.33 |
| 4.2191 | 2, 7, 6 | 103.33, 139.20 | 12,473.47 |
| 4.2695 | + 8 | **93.25, 158.25** | **6,435.50** |
| 4.48165 | + 5 | 101.60, 166.00 | 7,109.20 |
| 4.7663 | + 3 | 108.17, 178.50 | 7,465.33 |
| 4.87505 | + 1 | 114.29, 206.00 | 7,525.43 |

The first three rows agree because patients 2, 7 and 6 have the three lowest values of both inputs. After that the inputs diverge. On BMI, no threshold does better than isolating patient 2, which removes 2,943.50. On S5, the threshold 4.2695, halfway between patients 8 and 5, separates four patients with mean progression 93.25 from four with mean 158.25, and leaves an RSS of 3,264.75 on the left plus 3,170.75 on the right, 6,435.50 in all. The identity gives the reduction directly: $\frac{4 \times 4}{8}(158.25 - 93.25)^2 = 2 \times 65^2 = 8{,}450$, which is $14{,}885.50 - 6{,}435.50$. That is the best of the fourteen candidates, so the root asks whether S5 is at most 4.2695, and the split removes 0.568 of the RSS.

{{figure: eight-patients.svg | Left: the eight patients' progression against S5, with the root split (dashed) and the mean on each side; the green segments are the residuals whose squares make up the RSS. Right: the RSS after each of the seven possible splits on each input. S5 and BMI order the first three patients identically, so the curves start together; S5 then finds a split that halves the error, while BMI never does better than its first threshold.}}

The procedure then repeats inside each half, independently. The left node holds patients 2, 6, 7 and 8, with RSS 3,264.75. Its best split separates patient 8 (BMI 26.2, progression 63) from the other three (mean 103.33) and leaves an RSS of 2,044.67. Two thresholds achieve it, BMI at most 24.4 and S5 at most 4.2191, because patient 8 has both the largest BMI and the largest S5 of the four. The tie is broken by the order of the search: the script tries BMI first and keeps it, while scikit-learn draws the order of inputs at random from its `random_state`. The right node holds patients 1, 3, 4 and 5, with RSS 3,170.75. Its best split is S5 at most 4.87505, which separates patient 4 (progression 206) from the other three (mean 142.33) and leaves an RSS of 130.67. The depth-2 tree has four leaves, two of them holding a single patient, and its RSS of 2,175.33 against the starting 14,885.50 gives an $R^2$ of 0.854 on these eight patients. A leaf of one patient predicts that patient's own outcome, so part of that 0.854 is the tree repeating its data; how much would survive on new patients cannot be measured from eight.

## The tree for 442 patients

On all 442 patients the root search covers ten inputs. The table gives the best threshold for each and the share of the total sum of squares, 2,621,009, that it removes:

| Input | Best root split | Share of RSS removed |
|---|---|---|
| S5 | ≤ 4.6 | 0.292 |
| BMI | ≤ 27.25 | 0.278 |
| S4 | ≤ 3.705 | 0.179 |
| BP | ≤ 101.5 | 0.170 |
| S3 | ≤ 45.5 | 0.149 |
| S6 | ≤ 99.5 | 0.130 |
| S1 | ≤ 193.5 | 0.060 |
| S2 | ≤ 126.5 | 0.046 |
| age | ≤ 50.5 | 0.039 |
| sex | ≤ 1.5 | 0.002 |

S5 wins narrowly over BMI. A share in this table is the best that one threshold can do, which is a different measure from how well a straight line fits: the best single BMI threshold removes 0.278, the least-squares line on BMI 0.344 ([[simple-linear-regression|Simple Linear Regression]]). Splitting again within each half gives the depth-2 tree.

{{figure: diabetes-tree.svg | The depth-2 regression tree for the 442 patients, with the number of patients, mean progression and RSS in every node. The four leaves' RSS add up to 1,485,142, down from 2,621,009 at the root.}}

Both second-level splits use BMI, at slightly different thresholds: 26.95 among the 218 patients with low S5, 27.75 among the 224 with high S5. The leaves' RSS add up to 1,485,142, so the tree's $R^2$ on the training data is $1 - 1{,}485{,}142 / 2{,}621{,}009 = 0.433$. Each further level lowers the training RSS, as the identity guarantees: depth 1 reaches a training $R^2$ of 0.292, depth 3 (8 leaves) 0.501, depth 4 (16 leaves) 0.576, depth 6 (55 leaves) 0.745 and depth 10 (278 leaves) 0.965, and the fully grown tree, with 432 leaves, reproduces every training outcome exactly. None of these gains is evidence about new patients; the section on choosing the penalty measures that.

**Example (the root input as the most important input).** The input at a tree's root won one greedy comparison at one node, which does not make it the input that matters most, as a common reading of trees assumes. On the diabetes data, S5 is at the root because its best single threshold removes 0.292 of the RSS against BMI's 0.278, a margin of 0.013 (from the unrounded shares), and BMI then supplies both splits of the second level. That winner can change with the sample, and [[introduction-to-decision-trees|Introduction to Decision Trees]] measures how readily: depth-2 trees grown on 200 bootstrap samples of a breast cancer dataset kept the full-data root input in only 13 of them. Measures of importance that add up a variable's contribution over the whole tree, or over many trees, are taken up in [[random-forests|Random Forests]].

### A staircase instead of a line

With BMI as the only input, a tree's prediction is a step function of BMI. The first split, at 27.25, divides the patients into those predicted 120.8 and those predicted 204.8, a training $R^2$ of 0.278. Depth 2 adds thresholds at 24.35 and 33.15 and reaches 0.366, slightly above the straight line's 0.344; depth 4, with 16 leaves, reaches 0.408.

{{figure: bmi-steps.svg | Progression against BMI with regression trees of depth 1, 2 and 4 fitted to BMI alone, and the least-squares line (dotted). The trees' predictions are flat between thresholds. The depth-4 tree spends some of its 16 leaves on narrow intervals, such as the spike near BMI 25, that follow a few patients rather than a trend.}}

The steps show two properties of trees. Within the data, the depth-4 tree spends leaves on single patients or pairs: its leaf for BMI between 24.55 and 24.65 holds two patients and predicts 216.5, while the leaves on either side predict 155.1 and 114.4. Such a step is the split criterion at work, since two patients with a large gap from their neighbors' mean buy a real reduction in training RSS, and nothing in the training $R^2$ distinguishes it from a pattern. Outside the data the tree is flat. For a BMI of 60, far beyond the largest observed value of 42.2, the depth-1 tree predicts 204.8 and the depth-4 tree 242.0, the means of their last leaves (the depth-4 tree's last leaf, above 41.75, holds one patient), while the line predicts 496.2. Neither answer is supported by data ([[introduction-to-regression|Introduction to Regression]] treats extrapolation), but the tree's failure has a particular form: every prediction is an average of training outcomes, so a tree can never predict outside their range.

## Stopping at the first weak split fails

The training RSS always prefers the largest tree, so it cannot choose the size, and the obvious alternative is to stop growing early: stop when no split reduces the RSS by more than some amount, or when nodes become small. James et al. (2021, §8.1.1) call the first rule "too short-sighted", because "a seemingly worthless split early on in the tree might be followed by a very good split"; Hastie et al. (2009, §9.2.2) say the same.

A simulated example shows how short-sighted. Draw 400 points uniformly in the square $[-1, 1]^2$ and set $y = 10 + 5\,\mathrm{sign}(x_1 x_2) + \varepsilon$, with $\varepsilon$ normal with standard deviation 1 (seed 7). The outcome is high in two opposite quadrants and low in the other two, a checkerboard. Any single vertical or horizontal cut leaves both sides with roughly equal shares of high and low, so in this sample the best first split, $x_1 \le -0.960$ near the edge of the square, removes only 0.011 of the RSS, and trees limited to depth 2 (at least five points per leaf, as for all the checkerboard trees) reach a training $R^2$ of only 0.018. Worked problem 2 proves that in the population every single split has zero gain, so a sample's best first split is chosen by noise. A rule that stopped at the first unproductive split would return a tree that predicts the mean everywhere.

Allowed to continue, the tree finds the structure: training $R^2$ jumps to 0.351 at depth 3 and 0.816 at depth 4, and on 2,000 fresh test points the depth-4 tree, with 9 leaves, scores 0.815. The ceiling set by the noise is $25/26 = 0.962$, the signal's variance of 25 over the total of 26. In 200 further samples of the same size the best first split removed at most 0.044 of the RSS, so a rule requiring a 5% reduction would have stopped at the root every time, while the first depth at which the training $R^2$ passed 0.5 ranged from 2 to 7. The splits that matter become visible only after splits that do not, and growing first and cutting back afterward recovers them: in the seed-7 sample a tree grown to 64 leaves and pruned by 10-fold cross-validation, by the method of the next two sections, kept 9 leaves and scored 0.910 on the 2,000 test points.

## Cost-complexity pruning

Cost-complexity pruning answers the short-sightedness of stopping rules by growing a large tree $T_0$ first and then cutting it back. The candidates are the **subtrees** of $T_0$, the trees obtained by collapsing some internal nodes into leaves. There are far too many to evaluate each by cross-validation, so CART orders them by a penalized criterion (James et al., 2021, §8.1.1; Hastie et al., 2009, §9.2.2). For a tuning parameter $\alpha \ge 0$, the **cost complexity** of a subtree $T$ is

$$C_\alpha(T) = \sum_{m=1}^{|T|} \sum_{i:\, x_i \in R_m} \bigl(y_i - \bar{y}_{R_m}\bigr)^2 + \alpha\, |T|,$$

where $|T|$ is the number of leaves (James et al., 2021, eq. 8.4). The first term is the training RSS; the second charges $\alpha$ for every leaf. At $\alpha = 0$ the best subtree is $T_0$ itself. As $\alpha$ grows, leaves become more expensive and the best subtree shrinks, until for a large enough $\alpha$ it is the root alone. James et al. note that the criterion is "reminiscent of the lasso", which adds a penalty on the size of a linear model's coefficients to its RSS ([[ridge-and-lasso-regression|Ridge and Lasso Regression]]).

### The weakest link

Which subtrees appear as $\alpha$ grows can be worked out exactly, one branch at a time. Take an internal node $t$, write $R(t)$ for the RSS if $t$ were collapsed into a single leaf, and $R(T_t)$ for the RSS of the leaves of the branch $T_t$ below it, which has $|T_t|$ leaves. Collapsing $t$ changes the cost complexity by

$$\Delta C_\alpha = \bigl[R(t) + \alpha\bigr] - \bigl[R(T_t) + \alpha |T_t|\bigr] = R(t) - R(T_t) - \alpha \bigl(|T_t| - 1\bigr),$$

which is zero or negative, so that collapsing pays, once

$$\alpha \ge g(t) = \frac{R(t) - R(T_t)}{|T_t| - 1}.$$

In words, $g(t)$ is the reduction in RSS that the branch below $t$ buys per extra leaf. The internal node with the smallest $g(t)$ is the **weakest link**: as $\alpha$ rises from 0, its branch is the first worth removing. Collapse it, recompute $g$ for the nodes above it (their branches now have fewer leaves), and repeat. The result is a nested sequence of subtrees, each obtained from the one before by collapsing one weakest link, together with the values of $\alpha$ at which the switches happen; James et al. (2021, §8.1.1) note that branches are pruned "in a nested and predictable fashion", so the whole sequence is "easy" to obtain.

The argument so far shows when collapsing one branch pays. That the sequence contains, for every $\alpha$, the subtree that minimizes $C_\alpha$ is a result that Hastie et al. (2009, §9.2.2) state and refer to Breiman et al. (1984) and Ripley (1996) for; they add that for each $\alpha$ there is a unique smallest minimizing subtree. Worked problem 1 proves that the minimizer for any single $\alpha$ can be found exactly, by a recursion over the nodes, and checks the sequence against it on the diabetes data.

### Pruning the diabetes tree by hand

The depth-2 diabetes tree is small enough to prune by hand. Its three internal nodes give:

| Node | $R(t)$ | $R(T_t)$ | Leaves below | $g(t)$ |
|---|---|---|---|---|
| Root, S5 ≤ 4.6 | 2,621,009 | 1,485,142 | 4 | 378,622 |
| Low S5, BMI ≤ 26.95 | 706,499 | 558,148 | 2 | 148,351 |
| High S5, BMI ≤ 27.75 | 1,150,377 | 926,995 | 2 | 223,382 |

The weakest link is the BMI split among low-S5 patients: it reduces the RSS by 148,351 for its one extra leaf, the least of the three. For $\alpha$ between 0 and 148,351 the best subtree is the full four-leaf tree; at 148,351 that split is collapsed, leaving three leaves. The next link is the other BMI split, collapsed at $\alpha = 223{,}382$. The root now has two leaves below it with RSS 1,856,876, so its $g$ has become $(2{,}621{,}009 - 1{,}856{,}876)/1 = 764{,}133$, and above that value only the root remains.

scikit-learn's `cost_complexity_pruning_path` returns the same breakpoints divided by $n = 442$: 335.64, 505.39 and 1,728.81. Its user guide for version 1.6.1 (§1.10.9) says that scikit-learn "uses the total sample weighted impurity of the terminal nodes" for the cost, and for squared error a node's impurity is its mean squared error, so weighting it by the node's share of the cases gives the node's RSS divided by $n$. The penalty $\alpha$ is therefore on a per-observation scale in scikit-learn, and in RSS units on this page.

## Choosing the penalty by cross-validation

Pruning turns the choice of a tree's size into the choice of one number, and that number is chosen the way any [[model-selection|tuning parameter]] is: by estimating prediction error on data not used for fitting. James et al. (2021, Algorithm 8.1) put the steps together:

1. Grow a large tree on the training data, stopping only when each leaf has fewer than some minimum number of observations.
2. Compute the sequence of best subtrees as a function of $\alpha$.
3. Use $K$-fold [[cross-validation]] to choose $\alpha$: for each fold, repeat steps 1 and 2 on the other folds and measure the mean squared prediction error on the held-out fold, as a function of $\alpha$. Average over folds and pick the $\alpha$ with the smallest average error.
4. Return the subtree from step 2 for that $\alpha$.

For the diabetes data, a tree grown until a split would leave a leaf with fewer than five patients (scikit-learn's `min_samples_leaf=5`) has 69 leaves, depth 11 and a training $R^2$ of 0.762. Its pruning sequence has 57 values of $\alpha$, the last of which prunes to the root. Ten-fold cross-validation over the other 56, with the folds of [[multiple-linear-regression|Multiple Linear Regression]], gives these estimates of mean squared prediction error (standard error: the standard deviation of the ten fold MSEs over $\sqrt{10}$):

| Leaves | Training MSE | Cross-validated MSE (SE) |
|---|---|---|
| 69 (unpruned) | 1,413 | 4,833 (280) |
| 12 | 2,601 | 4,185 (162) |
| 6 | 3,058 | 3,932 (201) |
| 5 | 3,178 | 3,889 (225) |
| 4 | 3,360 | 3,868 (237) |
| 3 | 3,696 | 4,103 (235) |
| 2 | 4,201 | 4,461 (273) |

{{figure: pruning.svg | Training and cross-validated mean squared error along the pruning sequence for the diabetes data. Training error falls steadily as leaves are added. Cross-validated error is lowest at 4 leaves and climbs as the tree grows: the unpruned 69-leaf tree predicts new patients worse than a two-leaf tree.}}

The cross-validated error is lowest at four leaves ($\alpha$ = 181.82 per observation), and the four-leaf subtree is exactly the depth-2 tree of the section on 442 patients. Its estimated error, 3,868, corresponds to an $R^2$ of about 0.348 on new patients, against 0.433 on the training data, and the unpruned tree's 4,833 is worse than the two-leaf tree's 4,461. The leaf counts in the table belong to the subtrees of the tree grown on all 442 patients. Cross-validation is indexed by $\alpha$, and the sizes shown come from the full-data tree (James et al., 2021, §8.1.1, footnote 2); the same $\alpha$ can give trees of different sizes in different folds (Hastie et al., 2009, §9.2.5). The sequence also skips sizes: there is no eight-leaf subtree, because the step from nine leaves to seven removed two leaves at one value of $\alpha$.

The standard errors show that the curve is itself an estimate. The three-leaf tree's error, 4,103, lies within one standard error of the minimum (the margin ends at 4,105), so the **one-standard-error rule**, which picks the smallest model whose estimated error is within one standard error of the best (James et al., 2021, §6.1.3), would choose three leaves. These standard errors treat the ten folds as independent, and [[cross-validation|Cross-Validation]] shows that such standard errors tend to be too small, so the rule's margin is a rough scale. Whether the three-leaf tree predicts new patients better or worse than the four-leaf tree was not measured here; it would take a nested cross-validation of the rule itself, over repeated divisions into folds.

### The nested estimate

Choosing $\alpha$ on the same folds that report the error makes that error optimistic, because the minimum of 56 noisy estimates is more likely too small than too large ([[cross-validation|Cross-Validation]] treats nested cross-validation and this winner's curse). The nested estimate repeats the whole procedure inside each of the ten outer training folds: it grows the large tree, computes that tree's own pruning sequence and chooses $\alpha$ from it by an inner 5-fold cross-validation (inner folds shuffled with seed 1), then scores the chosen tree on the outer fold. It gives a cross-validated $R^2$ of 0.332 for the pruned tree. On the same ten folds, a tree fixed at depth 2 scores 0.322, the unpruned 69-leaf tree 0.173, and a fully grown tree $-0.211$, worse than predicting every new patient with the training mean. The pruned tree and the depth-2 tree differ by 0.011, with no test made; Worked problem 3 shows what trees the nested procedure actually chose.

## Trees against linear regression on the diabetes data

On the same ten folds, a linear regression on all ten inputs reaches a cross-validated $R^2$ of 0.484, against 0.332 for the pruned tree. No test was made, and the ten folds of one cross-validation are not independent, so this is a description of these folds, not a ranking with a stated confidence. James et al. (2021, §8.1.3) give the general expectation: if the relationship is well approximated by a linear model, linear regression "will likely work well, and will outperform a method such as a regression tree that does not exploit this linear structure", and which is better "depends on the problem at hand".

Hastie et al. (2009, §9.2.4) describe two limitations of trees that could produce such a gap. A tree's prediction surface is not smooth, which "can degrade performance in the regression setting, where we would normally expect the underlying function to be smooth". And a tree has difficulty with additive structure: if $Y$ depends on $X_1$ and $X_2$ through separate, added effects, a tree that splits first on $X_1$ "would have to split both nodes on $X_2$" to capture the second effect, and it is "given no special encouragement to find such structure". The diabetes tree has that shape. Its two second-level splits are on the same input at nearly the same threshold (BMI at 26.95 and 27.75), which is what an additive BMI effect would require of a tree with S5 at the root, and it spends two splits and both halves of the data to estimate it. In the four leaves the BMI step is nearly the same on both sides, 63.4 among low-S5 patients (96.3 to 159.7) and 63.2 among high-S5 patients (162.7 to 225.9), as an additive effect would make it. Reading the diabetes relationship as roughly additive and linear is the site's interpretation, consistent with the linear model's higher score; the page did not test it.

The tree's strengths lie elsewhere. It needs no decision about which inputs to transform or which interactions to include, it is unaffected by the scale of its inputs, and its four-leaf version can be read in one sentence: patients high on both S5 and BMI progressed most, by about 130 units on average more than patients low on both (225.9 against 96.3). James et al. (2021, §8.1.4) add that trees "are very easy to explain to people".

Three further properties are often overstated. Trees are insensitive to extreme input values, since a split depends on the inputs only through their order ([[introduction-to-decision-trees|Introduction to Decision Trees]] proves that a tree is unchanged by increasing transformations of its inputs). They are not insensitive to extreme outcome values: a leaf predicts a mean and splits are chosen by squared error, so one very large $y$ pulls its leaf's prediction and, by the identity of the section on one split, can buy a split of its own. scikit-learn's `criterion="absolute_error"` minimizes absolute error and predicts leaf medians instead (scikit-learn 1.6.1 docstring of `DecisionTreeRegressor`), which reduces that sensitivity; its user guide notes that it "fits much slower" than squared error (§1.10.7.2). How much it would change the diabetes tree was not measured here. And a tree offers no standard errors or confidence intervals for its predictions of the kind that linear regression gives under the assumptions set out in [[linear-regression-assumptions|Linear Regression Assumptions]].

The largest weakness is instability. Hastie et al. (2009, §9.2.4) attribute it to "the hierarchical nature of the process: the effect of an error in the top split is propagated down to all of the splits below it", and the narrow margin of S5 over BMI at the diabetes root is the kind of choice a different sample could reverse. Averaging many trees, as [[random-forests|Random Forests]] does, keeps the flexibility of trees while reducing much of that variance; on the same ten folds that page reports a cross-validated $R^2$ of 0.443 for a random forest on the diabetes data, between the pruned tree and the linear model.

## Terms used on this page

- **Cost complexity** $C_\alpha(T)$: a subtree's training RSS plus $\alpha$ times its number of leaves.
- **Nested cross-validation**: cross-validation of a whole procedure, here growing, pruning and choosing $\alpha$, repeated inside each outer training fold.
- **One-standard-error rule**: choose the smallest model whose cross-validated error is within one standard error of the minimum.
- **Recursive binary splitting**: growing a tree by choosing, in each node, the single split that most reduces the RSS, with no look-ahead.
- **Residual sum of squares (RSS)**: the sum of squared differences between each training outcome and its leaf's mean.
- **Subtree**: a tree obtained from a large tree by collapsing some of its internal nodes into leaves.
- **Weakest link**: the internal node with the smallest $g(t)$, the RSS its branch saves per extra leaf; the first branch worth removing as $\alpha$ rises.

## Worked problems

These problems were written for this article. The script `tools/experiments/data-science/regression-trees.py` computes the numbers in them and asserts them in its review blocks.

**Problem 1 (finding the best subtree for one penalty).** *For a fixed $\alpha$, find the subtree of the large tree $T_0$ that minimizes $C_\alpha$, prove that the method finds it and that the smallest minimizer is unique, and check that the weakest-link sequence of the 69-leaf diabetes tree always contains it.*

*Solution.* Write $C^*(t)$ for the smallest cost complexity that any pruning of the branch below node $t$ can have, counting only that branch's leaves. A pruning of the branch does one of two things. It collapses $t$ into a leaf, at cost $R(t) + \alpha$. Or it keeps the split at $t$ and prunes the two child branches. In the second case the cost is the sum of the two children's costs, and a choice made in one child places no constraint on the other, so the cheapest such pruning costs $C^*(\text{left}) + C^*(\text{right})$. Hence

$$C^*(t) = \min\bigl\{R(t) + \alpha,\; C^*(\text{left}) + C^*(\text{right})\bigr\}, \qquad C^*(t) = R(t) + \alpha \text{ for a leaf of } T_0.$$

Computing $C^*$ from the leaves upward, by induction on the height of the branch, gives the exact minimum over all subtrees at the root in one pass over the nodes. The minimizing subtree is read off by collapsing every node where the first term is no larger than the second.

Collapsing on ties gives the minimizer with the fewest leaves, and that minimizer is unique; the proof is another induction from the leaves. If collapsing $t$ is optimal, the collapsed branch is a minimizer with one leaf, and it is the only pruning with one leaf. If keeping the split is strictly better, every minimizer of the branch keeps it. Its cost is the sum of its two children's costs, so each child's part must itself be a minimizer of that child's branch (otherwise replacing it would lower the total). Its leaf count is the sum of the two parts' counts, so a minimizer with the fewest leaves uses, in each child, a minimizer with the fewest leaves, which by the induction hypothesis is unique.

The recursion solves one $\alpha$ at a time; weakest-link pruning gives the answers for all $\alpha$ at once as a short nested list, which is what makes cross-validation over $\alpha$ cheap. The two should agree, and on the diabetes tree they do. The script evaluated both at 114 values of $\alpha$: the 57 breakpoints of the pruning path, the 56 midpoints between consecutive breakpoints, and one value beyond the last. At every one, the subtree scikit-learn's pruning selected had the minimum cost the recursion computed, to within rounding error (largest relative difference below $10^{-15}$), and the same number of leaves. At a breakpoint the two choices tie in exact arithmetic, so the recursion treats costs within $10^{-12}$ of each other as tied; with a strict comparison, rounding error would decide some of them. This checks the result Hastie et al. report on one tree; the recursion proves only that the minimizer for any single $\alpha$ can be found.

**Problem 2 (why the checkerboard's first split is worthless).** *In the checkerboard example, $x_1$ and $x_2$ are independent and uniform on $[-1, 1]$ and $y = 10 + 5\,\mathrm{sign}(x_1 x_2) + \varepsilon$. Show that in the population every single split has zero gain, and explain what that means for a tree grown from a sample.*

*Solution.* Consider the split $x_1 \le s$. Since $\mathrm{sign}(x_1 x_2) = \mathrm{sign}(x_1)\,\mathrm{sign}(x_2)$ and $x_2$ is independent of $x_1$,

$$\mathrm{E}[y \mid x_1 \le s] = 10 + 5\,\mathrm{E}[\mathrm{sign}(x_1) \mid x_1 \le s]\;\mathrm{E}[\mathrm{sign}(x_2)] = 10,$$

because $x_2$ is symmetric about 0, so $\mathrm{E}[\mathrm{sign}(x_2)] = 0$. The same holds for $x_1 > s$ and, by symmetry, for any split on $x_2$. Both sides of every split have mean 10, so the population reduction in RSS, $\frac{n_L n_R}{n}(\bar{y}_L - \bar{y}_R)^2$ with population means in place of sample means, is zero for every threshold on either input. (A Monte Carlo check with two million points, at the thresholds $x_1 \le -0.5$, $0$ and $0.7$, gives means of $\mathrm{sign}(x_1 x_2)$ within 0.002 of zero.)

In a sample, the two side means differ only by noise, so the best first split is the threshold where the noise happens to separate the means most, and its location carries no information about the structure: in the seed-7 sample it was $x_1 \le -0.960$, near the edge of the square. Over 200 further samples of 400 points the best first split removed a median 0.015 of the RSS and at most 0.044.

The structure appears once the tree has cut near the true boundary. Inside the half $x_1 \le 0$, $\mathrm{sign}(x_1) = -1$, so $\mathrm{E}[y \mid x_1 \le 0, x_2 \le t] = 10 - 5\,\mathrm{E}[\mathrm{sign}(x_2) \mid x_2 \le t]$, which is not 10 for any $t$ strictly inside the range: a split on $x_2$ at 0 separates means of 15 and 5 and removes all of the signal variance in that half. The first depth with training $R^2$ above 0.5 varied across the 200 samples: depth 2 in 42 of them, 3 in 91, 4 in 41, 5 in 13, 6 in 9 and 7 in 4; the seed-7 sample reached it at depth 4. On the site's reading, the spread comes from where the noise-chosen early cuts land, near 0, where the structure is found at once, or near the edges, where it takes more levels; the script does not record the early cuts' positions, so this explanation is untested.

**Problem 3 (what the nested estimate measures).** *The nested cross-validation of the section on choosing the penalty gives the pruned tree an $R^2$ of 0.332. Which trees did it actually evaluate?*

*Solution.* In each of the ten outer folds the procedure grew a large tree on the other nine-tenths of the patients, computed that tree's pruning sequence, and chose $\alpha$ from it by an inner 5-fold cross-validation. The trees it chose had 6, 4, 5, 5, 6, 6, 6, 8, 5 and 4 leaves. Only two had four, the size chosen on all 442 patients. The full-data curve suggests why, on the site's reading: from 4 to 7 leaves the cross-validated error moves only from 3,868 to 3,985 (the script's value for 7 leaves, a row the table omits), less than any of the standard errors in that range (181 to 237), so a slightly different sample can move the minimum. The outer $R^2$ ranged from 0.062 to 0.604 across the ten folds, with a standard deviation of 0.151 and so a naive standard error of the mean of 0.048, which tends to be too small for the reason given in the section on choosing the penalty.

The whole procedure has to be inside the folds. A shortcut that takes the candidate values of $\alpha$ from the pruning sequence of the tree grown on all 442 patients, and makes only the choice among them inside the folds (with the same inner folds), gives 0.342 and sizes of 5 to 7 leaves. The difference, 0.009, is small against the standard error, and it is in the direction expected if candidates computed from all the data carry a little information about the held-out patients; that reading is the site's, and no test was made.

Two conclusions follow. The nested estimate describes the procedure "grow a large tree, then prune it by cross-validation", whatever size that procedure picks, not the four-leaf tree in particular. And the unnested minimum's implied $R^2$, 0.348, exceeds the nested 0.332 by 0.015, about a third of the naive standard error, so on these data the optimism of choosing $\alpha$ on the reporting folds was small compared with the uncertainty of either estimate. The optimism of the training fit was not: the four-leaf tree's training $R^2$ is 0.433, while a depth-2 tree, the same shape, scored 0.322 on the same ten folds, a gap of 0.112.

## A tree's fit flatters it until the search is repeated on new data

Every number a tree reports about its own choices is the winner of a search over its training data, and every one of them that this page could check against new cases overstated what the choice was worth. A split's gain is a squared gap between two means, never negative, so training error never rises with a split, until the fully grown diabetes tree reproduces all 442 outcomes while its cross-validated $R^2$ is $-0.211$; on the checkerboard the best first split in a sample removed 0.011 of the RSS where its population gain is exactly zero; and the minimum of a cross-validation curve implied an $R^2$ of 0.348 where the nested estimate, which repeats the search inside each fold, gave 0.332. The size of the overstatement varied: 0.015 for choosing the penalty, against 0.112 between the four-leaf tree's training $R^2$, 0.433, and the 0.322 a depth-2 tree scored on the same ten folds. The same search also misjudges in the other direction, when a split worthless on its own opens the way to strong ones below it, which is why a tree is grown large first and judged only after pruning, with the penalty chosen on data the fit did not use. On the diabetes data, even the honestly chosen tree, at 0.332 on ten folds, scored below a linear regression's 0.484 on the same folds (no test made), consistent with what James et al. and Hastie et al. say of trees when the structure is close to additive and linear.

[[classification-trees|Classification Trees]] replaces the RSS by impurity measures for a categorical outcome and shows that the Gini index is the RSS of the class indicators, so the identity of this page carries over to it. [[bagging|Bagging]] and [[random-forests|Random Forests]] average many trees to reduce the instability that pruning does not remove, and [[boosting|Boosting]] adds small trees in sequence, starting from the eight patients of this page. The Statistics collection's [[prediction-error-and-model-choice|Prediction Error and Model Choice]] proves how much a training error flatters a flexible fit and what cross-validation estimates.

## In Python

```python
import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.model_selection import KFold, cross_val_score
from sklearn.tree import DecisionTreeRegressor, export_text

data = load_diabetes(scaled=False)
X, y = data.data, data.target

tree = DecisionTreeRegressor(max_depth=2, random_state=0).fit(X, y)
print(export_text(tree, feature_names=data.feature_names))   # s5 <= 4.60, then bmi
print(tree.score(X, y))                                      # 0.433 on the training data

big = DecisionTreeRegressor(min_samples_leaf=5, random_state=0)
path = big.cost_complexity_pruning_path(X, y)                # alphas per observation
folds = KFold(10, shuffle=True, random_state=0)
scores = [cross_val_score(DecisionTreeRegressor(min_samples_leaf=5, random_state=0, ccp_alpha=a),
                          X, y, cv=folds, scoring="neg_mean_squared_error").mean()
          for a in path.ccp_alphas[:-1]]
best = path.ccp_alphas[int(np.argmax(scores))]               # about 181.8 per observation
pruned = DecisionTreeRegressor(min_samples_leaf=5, random_state=0, ccp_alpha=best).fit(X, y)
print(pruned.get_n_leaves())                                 # 4
```

`ccp_alpha` applies the pruning after the tree is grown; `max_depth`, `min_samples_split` and `min_samples_leaf` are the stopping rules applied while it grows. Wrapping the search in `GridSearchCV` and that in `cross_val_score` gives a nested estimate, but with the candidate values of $\alpha$ taken from `path`, computed on all the data, it is the shortcut of Problem 3 (0.342 with inner folds `KFold(5, shuffle=True, random_state=1)`); the full procedure recomputes the pruning path inside each outer training fold, as the script's `PruneByCV` estimator does. The code was run with scikit-learn 1.6.1. The numbers in this article are computed by `tools/experiments/data-science/regression-trees.py` in the site's repository.

## References

- Breiman, L., Friedman, J. H., Olshen, R. A., and Stone, C. J. (1984). *Classification and Regression Trees*. Wadsworth. Cited from Hastie, Tibshirani and Friedman (2009).
- Efron, B., Hastie, T., Johnstone, I., and Tibshirani, R. (2004). Least angle regression. *The Annals of Statistics*, 32(2), 407–499. Authors' preprint (9 January 2003); the data are described in §1 and Table 1.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning* (2nd ed.). Springer. Corrected 12th printing (13 January 2017).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Corrected printing of 21 June 2023.
- Ripley, B. D. (1996). *Pattern Recognition and Neural Networks*. Cambridge University Press. Cited from Hastie, Tibshirani and Friedman (2009).
- scikit-learn developers (2025). Decision trees. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/tree.html Accessed 24 December 2026.
