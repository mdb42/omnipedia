---
title: Classification Trees
summary: How a tree predicts a category. The misclassification rate, Gini index and entropy as impurity measures, each the training loss of a leaf's class proportions; three readings of the Gini index and entropy as a log-likelihood; why the impurity must be strictly concave; splits by hand on the 23 Challenger flights; a three-class tree for 178 wines, with Gini and entropy compared by test; pruning breast cancer trees by cross-validation; and categorical inputs, with the bias toward many-valued inputs. Worked problems prove the ordering shortcut for categorical splits and its limit with three classes, bound where Gini and entropy can disagree, and measure how overconfident leaf proportions are as probabilities.
tags: data science, decision trees, classification, Gini index, entropy, information gain, categorical inputs, calibration
parent: tree-models-in-practice
---

A classification tree is grown like a regression tree, with the residual sum of squares replaced by the children's size-weighted impurity. The weighted Gini index of a split, times the number of cases, is the residual sum of squares of the one-hot class indicators about their leaf means, which is the total Brier score of the leaf proportions, and minimizing weighted entropy maximizes the likelihood of the leaf proportions. Both are strictly concave, so every split that changes the class proportions lowers them, while the misclassification rate stays unchanged whenever both children keep the parent's majority class. With two classes, ordering a categorical input's categories by class proportion finds the best Gini split (proved); with three, ordering by one class can fail. On 569 breast cancer tumors, pruning chosen by nested 10-fold cross-validation scored 0.933 against 0.923 unpruned, not significantly different (exact McNemar test, p = 0.21). Limits: small public datasets, one fold assignment each, and a fully grown tree's probabilities of 0 or 1, which 44 held-out tumors contradicted.

Seven of the 23 space shuttle flights before the Challenger accident showed thermal distress, erosion or blowby, in at least one of the six field-joint O-rings, and 16 did not (Draper, 1993). Asked to predict distress from the launch temperature, a tree looks for one threshold that sorts the flights. At 64.5 °F it finds a good one: the four coldest flights, launched at 53, 57, 58 and 63 °F, all showed distress, and only 3 of the 19 warmer flights did. Picking that threshold over the 14 others needs a score for how well a question sorts the flights into classes, and the residual sum of squares that scores a regression tree's splits has no meaning when the outcome is a category.

A **classification tree** predicts a category by the same sequence of threshold questions as a regression tree. Each leaf predicts the most common class among its training cases and reports the class proportions as estimated probabilities, and each split is chosen to make its two children as pure as possible, by a measure of **impurity** that is zero when a node holds one class. Three such measures are in common use, and they behave differently in exactly the cases that decide how a tree grows: one of them cannot see a split that leaves both sides with the parent's majority class, however much better it separates the classes.

This page assumes [[introduction-to-decision-trees|Introduction to Decision Trees]], for the parts of a tree, recursive binary splitting and the breast cancer data, and [[regression-trees|Regression Trees]], for the residual-sum-of-squares split criterion and cost-complexity pruning. The Brier score and log loss are those of [[classification-loss-functions|Loss Functions for Classification]], and cross-validation is that of [[cross-validation|Cross-Validation]]. The page is the site's home of the misclassification rate, the Gini index and entropy as impurity measures, of the readings and the concavity argument behind them, and of splits on categorical inputs; [[entropy|Entropy]] is the home of entropy itself. It follows James, Witten, Hastie and Tibshirani (2021, §8.1.2) and Hastie, Tibshirani and Friedman (2009, §9.2.3 and §9.2.4), with Quinlan (1986) for information gain.

## Impurity measures and the weighted split

An impurity measure scores how mixed the classes in a tree node are. A node is **pure** if all its training cases belong to one class; it then predicts that class with no training error. Write $\hat{p}_{mk}$ for the proportion of the training cases in node $m$ that belong to class $k$, for $k = 1, \dots, K$. An **impurity measure** is a function $i(\hat{p}_{m1}, \dots, \hat{p}_{mK})$ that is zero for a pure node and largest when the classes are equally represented. A split is scored by the impurity of its two children, each weighted by its share of the cases:

$$\frac{n_L}{n}\, i(\text{left}) + \frac{n_R}{n}\, i(\text{right}),$$

where $n$ is the number of cases in the node being split and $n_L$, $n_R$ the numbers sent left and right. The tree takes the split with the smallest weighted impurity (James et al., 2021, §8.1.2; Hastie et al., 2009, §9.2.3, p. 309, who note that the node impurities must be weighted by the numbers of cases in the two children).

Three impurity measures are in common use (James et al., 2021, §8.1.2, pp. 335–336). The **misclassification rate** is the fraction of the node's training cases that do not belong to its majority class,

$$E_m = 1 - \max_k \hat{p}_{mk}$$

(James et al., 2021, eq. 8.5). It is the training error the node makes on its own cases, each wrong label costing 1, and its weighted average over the leaves of a tree is the tree's training error rate. Before any split, the root of the Challenger tree predicts "no distress" for every flight and errs on 7, a misclassification rate of $7/23 = 0.3043$.

The **Gini index** is

$$G_m = \sum_{k=1}^{K} \hat{p}_{mk}\bigl(1 - \hat{p}_{mk}\bigr) = 1 - \sum_{k=1}^{K} \hat{p}_{mk}^2$$

(James et al., 2021, eq. 8.6); the two forms agree because the proportions sum to 1. It is the default criterion of scikit-learn's `DecisionTreeClassifier` (`criterion='gini'` in version 1.6.1).

The **entropy** is

$$D_m = -\sum_{k=1}^{K} \hat{p}_{mk} \log \hat{p}_{mk}$$

(James et al., 2021, eq. 8.7), with $0 \log 0$ taken as 0. With logarithms to base 2 it is measured in bits. Hastie et al. (2009, eq. 9.17) call the same quantity the cross-entropy or deviance. The reduction in entropy that a split produces is its **information gain**.

{{figure: impurity-curves.svg | The three impurity measures for a node with two classes, as a function of the proportion p of class 1. All three are zero for a pure node (p = 0 or 1) and largest at p = 0.5. Entropy (in bits) and the Gini index are curved; the misclassification rate is made of two straight lines, which is why it can miss improvements that the other two detect.}}

For two classes with proportions $p$ and $1 - p$, the three measures are $\min(p, 1-p)$, $2p(1-p)$ and $-p \log_2 p - (1-p)\log_2(1-p)$, the last in bits (Hastie et al., 2009, p. 309, give the three forms with the base of the logarithm left open). All three peak at $p = 0.5$, at 0.5, 0.5 and 1 bit respectively.

The weights keep a split from scoring well merely by carving off a few cases into a pure child. A child with one case is pure whatever the data. On the 23 Challenger flights, the plain average of the two children's Gini indices would rate the split that sets aside the single warmest flight, launched at 81 °F, at 0.2169: fifth best of the 15 thresholds on temperature, and better than every threshold from 66.5 to 78.5 °F. Weighted by size, the same split is the worst of the 15, at 0.4150.

## Three readings of the Gini index

The Gini index looks arbitrary until it is read in one of three equivalent ways, each a statement about the class proportions $\hat{p}_{mk}$ of one node. Hastie et al. (2009, §9.2.3, p. 310) give the second and third.

**Two random draws.** Draw two cases from the node at random, with replacement. They have the same class with probability $\sum_k \hat{p}_{mk}^2$, so they differ with probability $1 - \sum_k \hat{p}_{mk}^2 = G_m$. The Gini index is the chance that two random members of the node disagree. For all 23 Challenger flights it is 0.4234.

**A randomized classifier.** Suppose that, instead of predicting the majority class, the node labels each case by drawing a class at random with probabilities $\hat{p}_{mk}$. A case of class $k$, which occurs with probability $\hat{p}_{mk}$, is then mislabeled with probability $1 - \hat{p}_{mk}$, so the expected error rate is $\sum_k \hat{p}_{mk}(1 - \hat{p}_{mk}) = G_m$.

**The variance of class indicators.** Code class membership as $K$ indicator variables, $z_{ik} = 1$ if case $i$ is in class $k$ and 0 otherwise. Within node $m$ the mean of $z_{ik}$ is $\hat{p}_{mk}$, and the sum of its squared deviations from that mean is $n_m \hat{p}_{mk}(1 - \hat{p}_{mk})$, the variance of a 0/1 variable times the count. Adding over classes,

$$n_m G_m = \sum_{k=1}^{K} \sum_{i \in m} \bigl(z_{ik} - \hat{p}_{mk}\bigr)^2.$$

So the weighted Gini index of a split, multiplied by $n$, is exactly the total residual sum of squares of the $K$ indicator variables, each predicted by its mean on its own side of the split. A classification tree grown with the Gini index is a regression tree for the one-hot class indicators, and everything [[regression-trees|Regression Trees]] derives for the residual-sum-of-squares criterion carries over. James et al. (2021, §8.1.2, p. 336) describe the Gini index as "a measure of total variance across the K classes", and the indicator form shows the sense in which that is exact.

The right side of the identity has a second name. For one case, $\sum_k (\hat{p}_{mk} - z_{ik})^2$ is the Brier score of the forecast $\hat{p}_m$ in its form for $K$ classes, which for two classes is twice the binary form $(c - y)^2$ of [[classification-loss-functions|Loss Functions for Classification]] ([[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] gives both). So $n_m G_m$ is the node's total Brier score on its own training cases: the Gini index scores the leaf's class proportions as probability forecasts, by squared error.

The largest possible value follows from any of these readings. For fixed $K$, $\sum_k \hat{p}_{mk}^2$ is smallest when all proportions are equal (by the Cauchy–Schwarz inequality, $\sum_k \hat{p}_{mk}^2 \ge (\sum_k \hat{p}_{mk})^2 / K = 1/K$), so $G_m \le 1 - 1/K$: 0.5 for two classes, 0.667 for three. The bound 0.5 often quoted for the Gini index is the two-class case.

## Entropy as a log-likelihood

Entropy, the second curved impurity measure, has its own interpretation as the average number of bits needed to record the class of a case drawn from the node, using the best code for the node's class distribution ([[perplexity-and-source-coding|Perplexity and Source Coding]] proves the source coding bound); it reaches its maximum, $\log_2 K$ bits, when the classes are equally likely. A more useful reading for modeling connects it to the likelihood. A tree that predicts class probabilities $\hat{p}_{mk}$ in leaf $m$ assigns each training case of class $k$ in that leaf the probability $\hat{p}_{mk}$. The log-likelihood of the node's cases is then $\sum_k n_{mk} \log \hat{p}_{mk}$, where $n_{mk}$ is the number of class-$k$ cases, and with the proportions estimated from the node itself, $n_{mk} = n_m \hat{p}_{mk}$, this is

$$\sum_{k} n_m \hat{p}_{mk} \log \hat{p}_{mk} = -\,n_m D_m$$

with natural logarithms. Minimizing the weighted entropy of a split therefore maximizes the likelihood of a model that gives each leaf its own class probabilities, the same principle that fits [[logistic-regression|logistic regression]]. Put the other way, $n_m D_m$ is the node's total log loss on its own training cases: entropy scores the leaf's proportions as forecasts by the log loss, as the Gini index scores them by the Brier score. The scikit-learn documentation (version 1.6.1, §1.10.7.1) derives the same equivalence for a whole tree. On the 19 Challenger flights launched above 64.5 °F, 16 without distress and 3 with, 19 times the entropy in nats is 8.2871, and so is minus the maximized log-likelihood. ([[cross-entropy-and-kl-divergence|Cross-Entropy and Kullback–Leibler Divergence]] proves in general that an average negative log-likelihood is a cross-entropy, which is the sense of Hastie et al.'s name for it.)

The information gain of a split is a difference of entropies: the entropy of the node minus the weighted entropy of its children. [[mutual-information|Mutual Information]] proves that it equals the mutual information between the class and the side of the split a case falls on, and the same quantity scores terms in text [[feature-selection|feature selection]]. Information gain was the criterion of Quinlan's ID3. In Quinlan's notation (1986, §4, pp. 89–90), with $p$ cases of one class and $n$ of the other, $I(p, n)$ is the entropy in bits of the node, $E(A)$ the entropy expected after branching on attribute $A$, and ID3 chooses the attribute that maximizes $\text{gain}(A) = I(p, n) - E(A)$. ID3's tree branches once for each value of the chosen attribute, where CART, the method Hastie et al. (2009, §9.2) describe and scikit-learn implements in an optimized version (scikit-learn 1.6.1 documentation, §1.10.6), splits every node in two. That difference returns in the section on categorical inputs.

## Splitting the Challenger flights by hand

The 23 shuttle flights before the Challenger accident, used in [[logistic-regression|Logistic Regression]] (Draper, 1993), are small enough to split by hand: 7 flights with thermal distress in at least one field-joint O-ring and 16 without. At the root,

- misclassification: $7/23 = 0.3043$,
- Gini: $1 - (7/23)^2 - (16/23)^2 = 2 \times 7 \times 16 / 23^2 = 0.4234$,
- entropy: $-\tfrac{7}{23}\log_2\tfrac{7}{23} - \tfrac{16}{23}\log_2\tfrac{16}{23} = 0.8865$ bits.

Launch temperature takes 16 distinct values, so there are 15 thresholds to try, each midway between two neighboring values. For each, the table gives the flights on each side as (no distress, distress) and the weighted impurity of the split, rounded to four decimals.

| Temperature ≤ | Left | Right | Error | Gini | Entropy |
|---|---|---|---|---|---|
| 55.0 | (0, 1) | (16, 6) | 0.2609 | 0.3794 | 0.8086 |
| 57.5 | (0, 2) | (16, 5) | 0.2174 | 0.3313 | 0.7230 |
| 60.5 | (0, 3) | (16, 4) | 0.1739 | 0.2783 | 0.6278 |
| **64.5** | **(0, 4)** | **(16, 3)** | **0.1304** | **0.2197** | **0.5198** |
| 66.5 | (1, 4) | (15, 3) | 0.1739 | 0.2870 | 0.6657 |
| 67.5 | (4, 4) | (12, 3) | 0.3043 | 0.3826 | 0.8186 |
| 68.5 | (5, 4) | (11, 3) | 0.3043 | 0.3982 | 0.8441 |
| 69.5 | (6, 4) | (10, 3) | 0.3043 | 0.4094 | 0.8627 |
| 71.0 | (8, 6) | (8, 1) | 0.3043 | 0.3754 | 0.7966 |
| 72.5 | (9, 6) | (7, 1) | 0.3043 | 0.3891 | 0.8223 |
| 74.0 | (10, 6) | (6, 1) | 0.3043 | 0.4006 | 0.8440 |
| 75.5 | (11, 7) | (5, 0) | 0.3043 | 0.3720 | 0.7545 |
| 77.0 | (13, 7) | (3, 0) | 0.3043 | 0.3957 | 0.8122 |
| 78.5 | (14, 7) | (2, 0) | 0.3043 | 0.4058 | 0.8384 |
| 80.0 | (15, 7) | (1, 0) | 0.3043 | 0.4150 | 0.8632 |

All three measures pick the same split: temperature at most 64.5 °F. The four coldest flights (53, 57, 58 and 63 °F) all had distress, so the left child is pure, with all three impurities zero. The right child has 16 flights without distress and 3 with, so its Gini index is $2 \times 3 \times 16/19^2 = 0.2659$ and its entropy 0.6292 bits. Weighted by size, the split's Gini index is $\tfrac{4}{23} \times 0 + \tfrac{19}{23} \times 0.2659 = 0.2197$, a decrease of 0.2038 from the root, and its entropy is 0.5198 bits, an information gain of 0.3667 bits. The other input, the leak-check pressure, takes three values (50, 100 and 200 psi), and its better threshold reduces the Gini index only to 0.3891. The root asks about temperature.

{{figure: challenger-thresholds.svg | Weighted impurity of each possible split of the 23 flights on launch temperature, and the flights themselves (triangles had O-ring distress). All three measures are lowest at 64.5 °F, which separates the four coldest flights, all distressed, from the rest. Above 67 °F the misclassification rate is flat at 7/23 for every threshold, while the Gini index and entropy still distinguish better splits from worse.}}

The indicator identity of the Gini index can be checked on this split. The four indicator variables (one per class, on each side) have squared deviations from their side means that add up to 5.0526, and $23 \times 0.2197 = 5.0526$ (both computed before rounding).

The one-split tree also shows what a leaf's proportion claims. Every temperature at or below 64.5 °F lands in the pure left leaf and receives probability $4/4 = 1$ of distress. That includes the 31 °F forecast for the Challenger launch, 22 degrees below the coldest earlier flight. [[logistic-regression|Logistic Regression]] extends its fitted curve to 0.9996 there, with an interval from 0.482 to above 0.999 that shows how far it has extrapolated. The tree's prediction is the same at 31 °F as at 63 °F: a leaf's prediction is constant over its whole region, so the tree neither extends a trend beyond the data nor signals that it has left them, and its probability of 1 rests on four flights.

## Why the misclassification rate is not enough

On the 23 Challenger flights the misclassification rate is stuck at $7/23 = 0.3043$, the root's own error, for every threshold above 67 °F, because each of those splits leaves "no distress" as the majority on both sides. The error rate cannot tell those splits apart, although the Gini index and entropy rank them, from 0.3720 to 0.4150 in Gini.

The second level makes the point sharper. The warm branch holds 19 flights, 16 without distress and 3 with, and predicts "no distress", making 3 errors. Every possible split of these 19 flights, on temperature or pressure, leaves "no distress" as the majority in both children, so every split still makes exactly 3 errors and the misclassification rate sees no improvement anywhere. The Gini index does: its best split, temperature at most 69.5 °F, sends six flights without distress to the left, a pure child, and leaves 10 and 3 on the right, lowering the weighted Gini index from 0.2659 to 0.2429 and the entropy from 0.6292 to 0.5332 bits (entropy picks the same split). The split changes no prediction, but it puts six flights in a pure leaf. James et al. (2021, §8.1.2, p. 336) give this reason for growing with the other two measures: they are "more sensitive to node purity than is the classification error rate". Hastie et al. (2009, §9.2.3, pp. 309–310) make the same point with a split of 400 cases of each class that produces a pure node at the same misclassification rate as a split that does not.

**Why concavity decides.** The mechanism is curvature. For two classes, the parent's class proportion is the weighted average of the children's: with $w_L = n_L / n$ and $w_R = n_R / n$,

$$p = w_L\, p_L + w_R\, p_R.$$

If an impurity $i$ is strictly concave, so that its curve lies strictly above every chord, then

$$i(p) = i\bigl(w_L p_L + w_R p_R\bigr) > w_L\, i(p_L) + w_R\, i(p_R)$$

whenever $p_L \ne p_R$, by [[probability-inequalities|Jensen's inequality]]. The same holds for $K$ classes with the vectors of class proportions in place of $p$. The Gini index is strictly concave because it is 1 minus a sum of squares, and entropy because each term $-\hat{p} \log \hat{p}$ is strictly concave ([[entropy|Entropy]] proves concavity in general). So any split that changes the class proportions lowers the weighted Gini index and the weighted entropy. The misclassification rate, $\min(p, 1-p)$ for two classes, is a straight line on each side of $p = 0.5$. When $p_L$, $p_R$ and $p$ all lie on the same side, the weighted error of the children equals the parent's exactly, however different the children are. For any number of classes, the same holds whenever both children keep the parent's majority class $k^*$: their errors add to $n_L(1 - p_{L,k^*}) + n_R(1 - p_{R,k^*}) = n(1 - p_{k^*})$. The warm branch is this case: all its proportions of distress lie below 0.5.

**Impurities as entropies of scoring rules.** The three measures differ in exactly this respect because each is the expected loss of the node's best forecast under a different scoring rule. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] defines the entropy of a scoring rule as the expected loss of forecasting the true distribution $q$ itself, and finds it to be $1 - \sum_k q_k^2$ for the Brier score (its Theorem 2), the Gini index, and the Shannon entropy for the log score (its Theorem 3). For the zero-one score, which charges 1 unless the outcome is the forecast's most probable class, the expected loss of forecasting $q$ is $1 - \max_k q_k$, the misclassification rate; that page's Problem 2 derives the zero-one score from the convex function $\max_k q_k$. The same page proves, for rules with finite losses (its Theorem 4; the log score is treated directly), that a rule is strictly proper exactly when its generating convex function is strictly convex, and that the rule's entropy is minus that function. The strictly proper Brier and log scores therefore give strictly concave impurities, while the zero-one score, proper but not strictly, gives an impurity that is linear wherever the most probable class stays the same. This identification of the three impurity measures with the entropies of three scoring rules is this page's connection; the results it rests on are proved on the linked pages.

The same argument says why the weights must be the case counts. With other weights, $p$ would not be the weighted average of $p_L$ and $p_R$, and a split could appear to increase impurity, or, as the unweighted average on the Challenger flights showed, a split that sets aside one case could look good.

The misclassification rate keeps a role in pruning. When a tree is pruned, the goal is usually the accuracy of the final tree, and James et al. (2021, §8.1.2, p. 336) note that "the classification error rate is preferable if prediction accuracy of the final pruned tree is the goal"; Hastie et al. (2009, §9.2.3, p. 310) write that any of the three measures can guide cost-complexity pruning, "but typically it is the misclassification rate". Growing with the Gini index or entropy and choosing the pruned size by cross-validated accuracy combines the two.

## Three classes: the wine data

The wine data (Aeberhard and Forina, 1992) record 13 chemical measurements on 178 wines grown in one region of Italy, from three cultivars: 59 from the first, 71 from the second and 48 from the third. A tree with no split predicts the most common cultivar, the second, for every wine and is right on 39.9% of them. With three classes the root impurity is near its ceiling: Gini $1 - (59^2 + 71^2 + 48^2)/178^2 = 0.6583$ against a maximum of $0.6667$, and entropy 1.5668 bits against $\log_2 3 = 1.5850$.

The table gives the best root split for each of the five measurements that split best, with the weighted Gini index after the split and the cultivar counts on each side.

| Measurement | Threshold | Weighted Gini | Left | Right |
|---|---|---|---|---|
| proline | 755 | 0.4065 | (2, 67, 42) | (57, 4, 6) |
| color intensity | 3.82 | 0.4140 | (4, 60, 0) | (55, 11, 48) |
| alcohol | 12.78 | 0.4310 | (0, 62, 11) | (59, 9, 37) |
| OD280/OD315 | 2.115 | 0.4377 | (0, 7, 45) | (59, 64, 3) |
| flavanoids | 1.4 | 0.4380 | (0, 10, 47) | (59, 61, 1) |

Each of these splits isolates one cultivar from the other two in a different way. Proline, an amino acid, separates most of cultivar 1 (high proline) from cultivars 2 and 3; color intensity separates cultivar 2; OD280/OD315, an absorbance ratio, and flavanoids separate cultivar 3. Proline wins narrowly, by 0.0075 in weighted Gini over color intensity. Splitting each child once more gives a depth-2 tree.

{{figure: wine-tree.svg | The depth-2 classification tree for the 178 wines, with the counts of cultivars 1, 2 and 3 in each node and the Gini index of each leaf. Proline separates cultivar 1 at the root; below it, OD280/OD315 separates cultivar 3 from cultivar 2, and flavanoids separates cultivar 1 from a small group of eight wines that are mostly cultivar 3.}}

Every cultivar is the majority in at least one leaf, and the tree classifies 164 of the 178 wines correctly (0.921) on its own training data. The leaf proportions are its probability estimates: a wine with proline above 755 and flavanoids above 2.165 is assigned probability $57/59 = 0.966$ of cultivar 1. Nothing about the method needed to change for three classes. That is a real convenience compared with logistic regression, which needs a multinomial extension for more than two classes ([[multinomial-and-softmax-regression|Multinomial and Softmax Regression]]), but it has a cost: a leaf predicts only its majority class, so a rare class that is the majority in no leaf is never predicted at all.

Each leaf is a rectangle in the space of the inputs. Restricted to two inputs, proline and OD280/OD315, a depth-3 tree divides the plane into regions that can be drawn directly.

{{figure: wine-regions.svg | A depth-3 tree using only proline and OD280/OD315, drawn as regions of the plane shaded by predicted cultivar, with the 178 wines (circles: cultivar 1, triangles: 2, squares: 3). The boundaries are horizontal and vertical segments. Cultivar 1 occupies the high-proline, high-ratio corner and cultivar 3 the low-proline, low-ratio corner; the remaining regions are assigned to cultivar 2.}}

This two-input tree is right on 0.921 of the training wines and on 0.859 of wines held out in stratified 10-fold cross-validation (shuffled with seed 0, the folds used for every wine result below): training accuracy flatters a tree.

## Gini index or entropy: the choice on the wines

The Gini index and entropy are close as functions of the class proportions. For two classes, scaled to the same peak, entropy in bits and twice the Gini index never differ by more than 0.109 (Problem 2); with three classes, as for the wines, the gap reaches 0.2516 (at the uniform proportions, for example), yet James et al. (2021, §8.1.2, p. 336) call the two "quite similar numerically". On the 23 Challenger flights they chose the same split at both levels, although they order 5 of the 105 pairs of root thresholds differently. On the 178 wines they do not choose the same tree. With entropy as the criterion, the depth-2 tree splits first on flavanoids at 1.575 rather than on proline, then on color intensity at 3.825 and proline at 724.5.

Accuracy in stratified 10-fold cross-validation, the mean of the ten fold accuracies, by maximum depth, was as follows.

| Maximum depth | 1 | 2 | 3 | 4 | 5 | Unlimited |
|---|---|---|---|---|---|---|
| Gini | 0.635 | 0.814 | 0.888 | 0.888 | 0.888 | 0.882 |
| Entropy | 0.566 | 0.852 | 0.909 | 0.909 | 0.909 | 0.909 |

Counted wine by wine over the same folds, entropy's trees were right on more wines from depth 2 on, and none of the differences is significant. Entropy was right on 152 wines against 145 for Gini at depth 2, on 162 against 158 at depths 3, 4 and 5, and on 162 against 157 without a depth limit; at depth 1 Gini was ahead, 113 against 101. An exact [[mcnemars-test|McNemar test]] on the wines that one criterion's tree got right and the other's got wrong gives a smallest p-value of 0.167 (depth 2) before correction, and Holm's correction over the six depths ([[multiple-testing|Multiple Testing]]) raises every p-value to 1. The unit is the wine, but wines in the same fold were predicted by the same fitted tree, so they are not fully independent; the tests were chosen after the differences had been seen; and only one assignment of wines to folds was used. On these data the depth changed the count far more than the criterion: from depth 1 to depth 3, Gini's trees gained 45 correct wines (52 wines right only at depth 3, 7 only at depth 1; exact McNemar $p < 10^{-8}$) and entropy's 61 (63 against 2; $p < 10^{-15}$), while the two criteria differed by at most 12 wines at any one depth. These two tests, also with the wine as the unit, were added after the counts had been seen.

## Pruning a classification tree

A classification tree is pruned like a regression tree, to control the overfitting that [[introduction-to-decision-trees|Introduction to Decision Trees]] measures: grow a large tree, compute its cost-complexity pruning sequence (derived in [[regression-trees|Regression Trees]]), and choose the size by cross-validation, the procedure James et al. (2021, Algorithm 8.1) set out for regression trees. In scikit-learn the sequence is computed from the impurity used for growing. Its documentation (version 1.6.1, §1.10.9) notes that the cost $R(T)$ in the cost-complexity measure "is traditionally defined as the total misclassification rate of the terminal nodes", and that scikit-learn uses "the total sample weighted impurity of the terminal nodes" instead. The size is then chosen by cross-validated accuracy, the quantity of interest.

For the breast cancer data of [[introduction-to-decision-trees|Introduction to Decision Trees]] (Wolberg, Mangasarian, Street and Street, 1993), 569 tumors, the fully grown tree has 22 leaves and depth 7, classifies all 569 training tumors correctly, and has a 10-fold cross-validated accuracy of 0.923 (stratified folds, shuffled with seed 0, used for every breast cancer result on this page).

{{figure: pruning.svg | Cross-validated accuracy along the pruning sequence of the fully grown breast cancer tree. Accuracy rises from 0.893 for a two-leaf tree to 0.937 at 12 and 13 leaves, then falls back to 0.923 for the unpruned tree of 22 leaves.}}

Along the pruning sequence, cross-validated accuracy peaks at 0.937, reached exactly by the subtrees of 13 and of 12 leaves; the script takes the first, 13 leaves. Picking the best size on the same folds that report its accuracy is optimistic, as [[cross-validation|Cross-Validation]] shows for tuning in general. Repeating the whole procedure inside each outer training part (growing the tree, computing its pruning sequence and choosing $\alpha$ by an inner 5-fold cross-validation) gives an honest accuracy of 0.933. Held out in the same ten outer folds, the pruned trees were right on 531 tumors and the fully grown trees on 525. The difference is not significant: 11 tumors were right only under pruning and 5 only without it, and an exact McNemar test on these tumors gives p = 0.21 (the unit is the tumor; tumors in one fold were predicted by the same fitted tree, so they are not fully independent; the test was chosen after the difference had been seen). [[random-forests|Random Forests]] reports a 10-fold cross-validated accuracy of 0.961 for a forest on the same 569 tumors; no test of the forest against the pruned tree was made on this page.

## Categorical inputs

A numerical input with $k$ distinct values offers $k - 1$ splits. A categorical input with $q$ unordered categories offers many more, because a binary split can send any subset of the categories left and the rest right. Counting each partition once (swapping left and right gives the same split) and excluding the empty set, there are $2^{q-1} - 1$ possible splits (Hastie et al., 2009, §9.2.4, p. 310): 3 for three categories, 31 for six, 511 for ten and 524,287 for twenty.

**The bias toward many values, as Quinlan traced it.** Quinlan (1986, §7, pp. 100–102) tells how the problem surfaced. In a medical induction problem studied by Bratko's group, the gain criterion chose "age of patient", with nine value ranges, as the root, and specialists judged it less relevant than other attributes; Kononenko and colleagues suggested that the gain criterion "tends to favor attributes with many values". Quinlan's analysis supports them: if an attribute $A'$ is formed from $A$ by splitting one of its values in two, then $\text{gain}(A') \ge \text{gain}(A)$, with equality only when the two parts have the same class proportions, so a multiway split on a finer attribute never scores worse. An attribute with a different random value for every training case would have the maximum gain while carrying no information about the class. Kononenko and colleagues' system ASSISTANT required every test to be binary, splitting the values of an attribute into a subset and the rest. By Quinlan's account that removes the bias, but it requires examining $2^{v-1} - 1$ subsets for an attribute with $v$ values, which, he wrote, "would appear infeasible for an attribute with 20 values". Quinlan's own remedy is the **gain ratio**, $\text{gain}(A)/\mathrm{IV}(A)$, where $\mathrm{IV}(A)$ is the entropy of the attribute's own values, chosen among the attributes whose gain is at least average.

Binary splits do not end the matter. Hastie et al. (2009, §9.2.4, p. 310) warn that the partitioning algorithm itself "tends to favor categorical predictors with many levels": the number of partitions grows exponentially in $q$, and the more choices there are, the more likely one fits the data at hand, which "can lead to severe overfitting if q is large". The two accounts describe different effects, and this page draws the distinction: Quinlan's bias comes from scoring a multiway split, whose gain can only grow as values are refined, while Hastie et al.'s comes from searching many binary splits on the same data, akin to running many tests on one dataset, the problem [[multiple-testing|Multiple Testing]] treats.

**The ordering shortcut for two classes.** For two classes there is an exact shortcut: order the categories by the proportion of class 1 in each, and the best split, by the Gini index or entropy, is one of the $q - 1$ splits of that ordered list, as if the input were numerical (Hastie et al., 2009, §9.2.4, p. 310, who give the proofs as those of Breiman et al., 1984, and Ripley, 1996). Problem 1 proves it for the Gini index. The article's script checked the shortcut against a search of all 31 splits on 1,000 random two-class problems with six categories, and the ordering found the best Gini split in all 1,000 while examining 5. For more than two classes, Hastie et al. state that "no such simplifications are possible"; Problem 1 shows an ordering by one class's proportion missing the best split in 352 of 1,000 random three-class problems.

**Categorical inputs in scikit-learn.** A tree can split a categorical input directly by sending some of its categories to each branch (James et al., 2021, §8.1.2, p. 336), but scikit-learn's implementation "does not support categorical variables for now" (scikit-learn 1.6.1 documentation, §1.10 and §1.10.6). Categorical inputs are therefore usually converted to **one-hot** indicator columns, one per category (or one fewer, dropping a reference category). A split on an indicator at 0.5 then separates one category from all the others, so a grouping such as "categories A and C against the rest" takes several splits to express.

## Terms used on this page

- **Brier score**: for a forecast of class probabilities, the sum over classes of the squared difference between the forecast probability and the 0/1 indicator of the true class.
- **Entropy** $D_m$: $-\sum_k \hat{p}_{mk} \log \hat{p}_{mk}$, in bits with base-2 logarithms; [[entropy|Entropy]] is its home.
- **Gain ratio**: Quinlan's criterion, the information gain of an attribute divided by the entropy of the attribute's own values.
- **Gini index** $G_m$: $1 - \sum_k \hat{p}_{mk}^2$, the chance that two cases drawn with replacement from the node differ in class.
- **Impurity measure**: a function of a node's class proportions that is zero for a pure node and largest when the classes are equally represented.
- **Information gain**: the entropy of a node minus the size-weighted entropy of its children.
- **Leaf proportions** $\hat{p}_{mk}$: the share of leaf $m$'s training cases in class $k$, reported as the tree's probability estimates.
- **Log loss**: minus the natural logarithm of the probability a forecast gave the true class.
- **McNemar test (exact)**: a test of two classifiers on the same cases that uses only the cases exactly one of them gets right; with no difference, their split between the two is binomial with probability 1/2.
- **Misclassification rate** $E_m$: $1 - \max_k \hat{p}_{mk}$, the share of the node's cases outside its majority class.
- **One-hot indicators**: one 0/1 variable per class or category.
- **Pure node**: a node whose training cases all belong to one class.
- **Strictly proper scoring rule**: a rule for scoring probability forecasts under which, in expectation, only the true probabilities achieve the best score.
- **Weighted impurity of a split**: the children's impurities weighted by their shares of the node's cases.

## Worked problems

These problems were written for this article. The script `tools/experiments/data-science/classification-trees.py` computes every number in them and asserts it, in its review blocks.

**Problem 1 (the ordering shortcut, proved).** *A categorical input has $q$ categories. With two classes, prove that the best split by the Gini index is found by ordering the categories by their proportion of class 1 and trying the $q - 1$ cuts of that list. Then say what survives with three classes.*

*Solution.* The proof turns the Gini index into a residual sum of squares and then uses one exchange argument.

First, the reduction. With two classes, code class 1 as $z = 1$ and class 0 as $z = 0$. The indicator of class 0 is $1 - z$, whose squared deviations from its mean equal those of $z$, so the indicator identity of the Gini index gives $n \times (\text{weighted Gini}) = 2 \times \text{RSS}(z)$, each side predicted by its mean of $z$. Minimizing the weighted Gini index over splits is therefore minimizing the RSS of a numerical outcome $z$.

Second, the lemma for any numerical outcome. Let category $c$ hold $w_c$ cases with mean outcome $\mu_c$. For a split into groups $A$ and $B$, write each case's deviation from its group mean as its deviation from its category mean plus the category mean's deviation from the group mean. The cross term vanishes within each category, so

$$\text{RSS}(A, B) = W + \sum_{c \in A} w_c (\mu_c - \bar{\mu}_A)^2 + \sum_{c \in B} w_c (\mu_c - \bar{\mu}_B)^2,$$

where $W$, the sum of squares within categories, is the same for every split. The group mean $\bar{\mu}_A$ is the constant that minimizes $\sum_{c \in A} w_c (\mu_c - a)^2$ over $a$, so the minimum of RSS over splits equals the minimum over pairs of numbers $a < b$ and over assignments of each category to $a$ or $b$ of $W + \sum_c w_c (\mu_c - m_c)^2$, with $m_c$ the number category $c$ is assigned. For a fixed pair $a < b$ the best assignment is plain: send $c$ to $a$ when $\mu_c$ is closer to $a$, that is when $\mu_c \le (a + b)/2$. That sends to $a$ the categories with the smallest means, a cut of the list ordered by $\mu_c$. Taking $(a, b)$ at the joint optimum, a cut of the ordered list does at least as well as the best split. (If the cut puts every category on one side, the single group costs no less than any proper cut, since a split never increases the RSS.) So some cut of the ordered list is optimal. For a numerical outcome, Hastie et al. (2009, §9.2.4, p. 310) point to Fisher (1958) for the proof. For two classes, $\mu_c$ is category $c$'s proportion of class 1, which proves the shortcut for the Gini index.

The argument uses squared error, so it does not cover entropy. Hastie et al. (2009, §9.2.4) state the shortcut for entropy as well and give the proofs as those of Breiman et al. (1984) and Ripley (1996). The script's check, 1,000 random problems with six categories, runs on both: the ordering found the best split in all 1,000 for the Gini index and in all 1,000 for entropy, and the ordering by category mean found the best squared-error split of a numerical outcome in all 1,000, as the lemma guarantees.

With three classes the reduction still works, but $z$ becomes the vector of three class indicators and $\mu_c$ the vector of category $c$'s class proportions. The same argument, with vectors $a$ and $b$, sends each category to the nearer of two points, and the set of points nearer to $a$ than to $b$ is a half-plane, bounded by the perpendicular bisector of $a$ and $b$. So some best Gini split separates the categories' proportion vectors by a straight line, which need not follow the ordering by any single class. In 1,000 random three-class problems the ordering by the first class's proportion missed the best split in 352. The best of the three one-class orderings found it in all 1,000. That is an observation of this experiment, not a theorem: splits by a line include ones that no one-class ordering produces, and Hastie et al. (2009, §9.2.4, p. 310) state that for more than two classes "no such simplifications are possible". A search for problems on which the best of the three orderings fails was not made.

**Problem 2 (where Gini and entropy disagree).** *On the 15 root thresholds of the Challenger flights, find the pairs of splits that the Gini index and entropy rank in opposite order, explain the pattern, and bound how far apart two splits can be in Gini and still be reversed by entropy.*

*Solution.* Of the 105 pairs of thresholds, 5 are ordered differently: 67.5 against 77.0, 68.5 against 74.0, 68.5 against 78.5, 72.5 against 77.0, and 74.0 against 78.5 °F. Take the first. At 67.5 the children hold (4 without distress, 4 with) and (12, 3); at 77.0 they hold (13, 7) and (3, 0). The Gini index prefers 67.5 (0.3826 against 0.3957) and entropy prefers 77.0 (0.8122 against 0.8186 bits). In all five pairs, entropy prefers the split whose purest child is purer: 77.0 and 78.5 make a pure child of three and of two warm flights, and 74.0 makes a nearly pure one, six without distress and one with.

The slopes of the two curves near a pure node explain it. The Gini index $2p(1 - p)$ has slope $2 - 4p$, never more than 2. The binary entropy has slope $\log_2\bigl((1 - p)/p\bigr)$, which grows without bound as $p \to 0$: 3.17 bits at $p = 0.1$, 6.63 at $p = 0.01$. Moving a child from slightly mixed to pure therefore lowers its entropy by much more, relative to the peak, than its Gini index, and entropy rewards purifying a small group more than Gini does. This is the log loss's heavy charge for a confident forecast seen from the other side.

Away from the ends the two agree closely, and that gives the bound. Scaled to the same peak of 1, entropy in bits and $4p(1 - p)$, which is twice the Gini index, never differ by more than 0.109, the largest gap (0.1091, computed on the script's grid) falling near $p = 0.10$. Entropy is never below $4p(1 - p)$. To see it, write $p = (1 - x)/2$ with $-1 \le x \le 1$, so that $4p(1 - p) = 1 - x^2$. Expanding the logarithms in powers of $x$ gives the binary entropy in bits as $1 - \frac{1}{\ln 2}\sum_{n \ge 1} \frac{x^{2n}}{2n(2n - 1)}$. Each power $x^{2n}$ is at most $x^2$, and the coefficients add to $\sum_{n \ge 1} \bigl(\frac{1}{2n - 1} - \frac{1}{2n}\bigr) = \ln 2$, so the sum is at most $x^2 \ln 2$ and the entropy is at least $1 - x^2$, with equality only at $p = 0$, $\tfrac12$ and 1. (The script checks the series against the entropy at four values of $x$.) So each child's entropy is its doubled Gini index plus an amount between 0 and 0.109, and so is the weighted entropy of a split, since the weights sum to 1. If split $A$ has the smaller doubled weighted Gini index, entropy can rank $B$ ahead of $A$ only if $B$'s extra amount falls short of $A$'s by more than the gap in doubled Gini, so a reversal requires the doubled weighted Gini indices to differ by less than the largest gap, 0.1091. The five reversed pairs differ by at most 0.0261. In Gini units the bound is 0.055: with two classes, the two measures can disagree only on splits whose weighted Gini indices lie within 0.055 of each other, and the five reversed pairs on the Challenger flights lie within 0.013. That is the sense of James et al.'s remark that the two are "quite similar numerically". The bound is for two classes: with three, entropy in bits and twice the Gini index differ by up to 0.2516, for instance at equal proportions.

**Problem 3 (leaf proportions as probabilities).** *A tree reports its leaf's class proportions as probabilities. Measure how good those probabilities are on held-out breast cancer tumors, for the fully grown tree, the pruned tree at the cost-complexity parameter chosen by cross-validation, and trees of depth 4 and 2.*

*Solution.* Each tumor's probability of being benign is taken from a tree fitted without it, with the same ten folds as the article. A probability is judged by the Brier score, here in its binary form, the mean squared difference between the probability and the outcome coded 0 or 1, and by the log loss of [[classification-loss-functions|Loss Functions for Classification]]. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] proves both strictly proper: each is minimized in expectation only by the true probabilities. The pruned tree uses the $\alpha$ chosen on these same folds, so its row is slightly optimistic.

| Tree | Accuracy | Brier score | Confidently wrong | Log loss |
|---|---|---|---|---|
| Fully grown (22 leaves) | 0.923 | 0.0773 | 44 | infinite |
| Pruned at the cross-validated $\alpha$ | 0.937 | 0.0631 | 26 | infinite |
| Depth 4 | 0.942 | 0.0539 | 16 | infinite |
| Depth 2 | 0.910 | 0.0739 | 0 | 0.281 |

"Confidently wrong" counts held-out tumors given probability 0 for their true class. A fully grown tree's leaves are pure, so every probability it reports is 0 or 1. Its Brier score is then exactly its error rate, $44/569 = 0.0773$, and each of its 44 errors is a confidently wrong tumor. One such case makes the log loss infinite, since $-\log 0$ is infinite. Pruning and limiting depth leave mixed leaves and fewer of these certain errors. The depth-2 trees are not free of pure leaves: 3 of their 40 leaves over the ten folds are pure, and they give 42 tumors a probability of exactly 0 of being benign, but all 42 were malignant, so the depth-2 tree is the only one of the four with a finite log loss. It also has the lowest accuracy. The two scores disagree about the rest: by the Brier score the most accurate tree, depth 4, also scores lowest (no test was made of these differences), while by the log loss every tree but the depth-2 one is infinitely bad. Smoothed leaf proportions such as $(n_{mk} + 1)/(n_m + K)$ are never exactly 0 or 1. A larger leaf can still be pure, and an average of many trees, as in a [[random-forests|random forest]], is 0 or 1 only where every tree's leaf is pure and agrees. How much smoothing would lower the Brier score and log loss on these folds was not measured.

## Impurity is the training loss of a leaf's probabilities

A classification tree chooses each split by the loss its leaves' class proportions incur on their own training cases: the zero-one loss for the misclassification rate, the Brier score for the Gini index and the log loss for entropy. That reading explains how the three behave. The two strictly proper scores give strictly concave impurities, so every split that changes the class proportions lowers them; the zero-one loss leaves the error unchanged whenever both children keep the parent's majority class, as every split of the 19 warm Challenger flights did. With two classes, Gini and entropy scaled to the same peak differ by at most 0.109 and can reverse only splits whose weighted Gini indices lie within 0.055 of each other; on the 178 wines, with three classes, their cross-validated accuracies differed by at most 12 wines at any depth, none significantly. And for a fully grown tree, the proportions it was grown to fit are too confident when judged on cases it did not see: on 569 breast cancer tumors held out in 10-fold cross-validation, the fully grown tree gave all 44 of its errors probability 0 for the true class.

[[random-forests|Random Forests]] averages many trees grown on bootstrap samples, which in that page's experiment raised cross-validated accuracy on the same tumors from 0.923 to 0.961; [[bagging|Bagging]] treats the averaging for any unstable method, and [[boosting|Boosting]] grows trees in sequence. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] proves the properties of the Brier and log scores used here and shows how to judge and correct a model's probabilities. In the Statistics collection, [[entropy|Entropy]] proves the properties of entropy, and [[mutual-information|Mutual Information]] identifies the information gain of a split with the mutual information between the class and the split; in the Information Retrieval collection, [[feature-selection|Feature Selection]] uses the same quantity to choose terms for text classifiers.

## In Python

```python
from sklearn.datasets import load_wine
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.tree import DecisionTreeClassifier, export_text

wine = load_wine()
X, y = wine.data, wine.target            # cultivars coded 0, 1, 2

tree = DecisionTreeClassifier(max_depth=2, random_state=0).fit(X, y)
print(export_text(tree, feature_names=wine.feature_names, show_weights=True))
print(tree.score(X, y))                  # 0.921 on the training data
print(tree.predict_proba(X[:1]))         # the class proportions in wine 1's leaf

folds = StratifiedKFold(10, shuffle=True, random_state=0)
for criterion in ("gini", "entropy"):
    model = DecisionTreeClassifier(criterion=criterion, max_depth=3, random_state=0)
    print(criterion, cross_val_score(model, X, y, cv=folds).mean())   # 0.888 and 0.909
```

`show_weights=True` prints the class counts in each leaf, and `predict_proba` returns the leaf proportions, here 0.966, 0.034 and 0 for wine 1. The code was run with scikit-learn 1.6.1 under Python 3.13; `criterion='gini'` is the default in that version. `StratifiedKFold` keeps the proportions of the three cultivars about the same in every fold, which matters for small datasets with unequal classes. The numbers in this article are computed by `tools/experiments/data-science/classification-trees.py` in the site's repository.

## References

- Aeberhard, S., and Forina, M. (1992). Wine [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PC7J
- Breiman, L., Friedman, J. H., Olshen, R. A., and Stone, C. J. (1984). *Classification and Regression Trees*. Wadsworth. Cited from Hastie, Tibshirani and Friedman (2009).
- Draper, D. (1993). Challenger USA Space Shuttle O-Ring [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PW2T
- Fisher, W. D. (1958). On grouping for maximum homogeneity. *Journal of the American Statistical Association*, 53(284), 789–798. Cited from Hastie, Tibshirani and Friedman (2009).
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning* (2nd ed.). Springer. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Page numbers follow the corrected printing of 21 June 2023.
- Quinlan, J. R. (1986). Induction of decision trees. *Machine Learning*, 1(1), 81–106.
- Ripley, B. D. (1996). *Pattern Recognition and Neural Networks*. Cambridge University Press. Cited from Hastie, Tibshirani and Friedman (2009).
- scikit-learn developers (2025). Decision Trees. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/tree.html Accessed 24 December 2026.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
