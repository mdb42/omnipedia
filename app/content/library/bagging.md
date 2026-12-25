---
title: Bagging
summary: Bootstrap aggregating (Breiman, 1996), averaging one method's fits to bootstrap samples, worked on sixty noisy points from a sine curve. Why the ideal aggregate lowers expected squared error by exactly the prediction's variance, and why bagging only approximates it; a seeded experiment on Friedman's problem measuring which methods bagging helps (deep and depth-2 trees, 10-nearest neighbors slightly) and which it leaves unchanged (least squares); how many bootstrap samples are enough; why voting can make a poor classifier worse, and stable classifiers on the breast cancer data; bagging in scikit-learn. Worked problems on the error as a function of B, a smooth statistic made worse, and 1-nearest neighbor.
tags: data science, bagging, bootstrap, ensembles, variance reduction, decision trees, instability
parent: ensemble-techniques
---

Bagging (Breiman, 1996) averages one method's fits to $B$ bootstrap samples of the training data, or takes their vote. The ideal it imitates, the method's average over all training sets, has expected squared error lower than the single model's by exactly the variance of its prediction; bagging only approximates that ideal. On Friedman's simulated problem (100 training sets of 200 cases, $B = 50$), bagging cut a fully grown tree's expected test MSE from 13.39 to 6.20 and a depth-2 tree's from 15.41 to 11.43, lowered 10-nearest neighbors' by 1.8% and left least squares with no significant change (paired tests over training sets). For the full tree, ten samples captured most of the gain. For classification there is no such guarantee: where a classifier, over training sets, favors a class other than the most probable one, aggregating makes it consistently wrong. Limits: one simulated problem at one sample size, unpruned trees; bagging a smooth statistic nearly doubled its error in a worked problem.

A regression tree grown until every leaf holds a single point passes through every training point. Sixty points drawn from the curve $\sin(2\pi x)$ with noise of standard deviation 0.3 show what that costs: the tree has 60 leaves and jumps from point to point, following the noise as faithfully as the curve. Grow 200 trees instead, each on a bootstrap sample of the same 60 points, and average them: that is bagging. The average still bends toward the points, but its jumps are smaller and it lies closer to the curve. Repeating the whole experiment on 200 fresh sets of 60 points measures the gain: the expected squared error of the single tree's predictions is 0.1836 and of the average 0.1348, against a noise variance of 0.09 that no method can remove. The gain is all in variance, which falls from 0.0931 to 0.0441, while the squared bias stays near zero for both (0.0005 and 0.0007).

**Bagging**, short for **bootstrap aggregating**, was introduced by Breiman (1996). It needs nothing from the method except the ability to be refitted, and Breiman's abstract states the condition for it to help: "The vital element is the instability of the prediction method." A method is **unstable** when a small change in its training data can change its fitted model a lot. A fully grown tree is the standard case, and bagging such trees is the first half of a [[random-forests|random forest]].

This page assumes bootstrap samples and out-of-bag cases from [[bootstrap-method|The Bootstrap Method]], the split of expected squared error into noise, squared bias and variance from [[bias-variance-tradeoff|The Bias-Variance Tradeoff]], regression trees from [[regression-trees|Regression Trees]], the instability of trees from [[introduction-to-decision-trees|Introduction to Decision Trees]], and the majority vote of [[introduction-to-ensemble-models|Introduction to Ensemble Models]]. It is the site's home of bagging: the aggregated predictor and its inequality, which methods bagging helps and why, the number of bootstrap samples, and bagging classifiers. [[random-forests|Random Forests]] is the site's home of out-of-bag error for tree ensembles. The page follows Breiman (1996, in the author's 1994 technical report; see References), Hastie, Tibshirani and Friedman (2009, §8.7) and Bühlmann and Yu (2002).

## The bagging procedure

Bagging turns one fitting method into an ensemble in three steps. Given a training set of $n$ cases and a method for fitting a model:

1. Draw $B$ **bootstrap samples**: each is $n$ cases drawn at random with replacement from the training set, so some cases appear several times and others not at all.
2. Fit the model to each sample, giving $B$ fitted models $\hat{f}^{*1}, \dots, \hat{f}^{*B}$.
3. Predict with their average, $\hat{f}_{\text{bag}}(x) = \frac{1}{B}\sum_{b=1}^{B} \hat{f}^{*b}(x)$, for a numerical outcome, or with a vote among their predicted classes for a categorical one.

On the sixty points, the method is a regression tree grown to single-point leaves, $B = 200$, and the bagged prediction at each $x$ is the mean of the 200 trees' predictions there.

{{figure: one-input.svg | Sixty noisy points from sin(2πx) (dashed). Left: a fully grown regression tree interpolates the points, noise included. Right: five trees grown on bootstrap samples of the same points (thin) and the average of 200 such trees (thick), which follows the curve more closely.}}

Each bootstrap tree in the figure is itself as jagged as the original, since it too is grown to single-point leaves; the averaging, not any one member, smooths the curve. A bootstrap sample contains on average about 63.2% of the distinct training cases (for large $n$), a proportion that [[bootstrap-method|The Bootstrap Method]] derives, so each case is left out of about 36.8% of the samples, **out of bag**. Predicting each case with only the members whose samples left it out gives the **out-of-bag error**, an estimate of the bagged model's error without a separate test set; the construction applies to any bagged model, and [[random-forests|Random Forests]] measures it for tree ensembles. The members are fitted independently of one another, so they can be fitted in parallel.

## Why averaging over training sets helps

Averaging helps because a fitted model is a random quantity: it depends on the training set, which is random, and averaging a random quantity removes its variance and keeps its mean. Breiman (1996, §4) makes this exact for an idealized version of bagging, and Hastie et al. (2009, §8.7, eq. 8.52, p. 285) write it as a decomposition. The derivation below shows that the ideal average never has larger expected squared error than the single model, and that the improvement is exactly the single model's variance.

**The aggregated predictor.** A fitted model $\hat{f}(x)$ depends on the training set $\mathcal{L}$ it was fitted to, a random sample of $n$ cases from a population. Imagine fitting the same method to every possible training set of size $n$ from the population and averaging the results:

$$f_{\text{ag}}(x) = \mathbb{E}_{\mathcal{L}}\bigl[\hat{f}(x)\bigr].$$

This is the **aggregated predictor**. It cannot be computed, since it needs unlimited fresh data, but it can be compared with the single model. Fix $x$ and let $Y$ be a new outcome there, independent of $\mathcal{L}$. Adding and subtracting $f_{\text{ag}}(x)$,

$$\mathbb{E}\bigl[(Y - \hat{f}(x))^2\bigr] = \mathbb{E}\bigl[(Y - f_{\text{ag}}(x))^2\bigr] + 2\,\mathbb{E}\bigl[(Y - f_{\text{ag}}(x))(f_{\text{ag}}(x) - \hat{f}(x))\bigr] + \mathbb{E}\bigl[(f_{\text{ag}}(x) - \hat{f}(x))^2\bigr].$$

In the middle term, $Y$ is independent of $\mathcal{L}$ and $f_{\text{ag}}(x)$ is a constant, so the expectation factors into $\mathbb{E}[Y - f_{\text{ag}}(x)] \cdot \mathbb{E}[f_{\text{ag}}(x) - \hat{f}(x)]$, and the second factor is zero by the definition of $f_{\text{ag}}$. The last term is the variance of $\hat{f}(x)$ over training sets. So

$$\mathbb{E}\bigl[(Y - \hat{f}(x))^2\bigr] = \mathbb{E}\bigl[(Y - f_{\text{ag}}(x))^2\bigr] + \operatorname{Var}_{\mathcal{L}}\bigl(\hat{f}(x)\bigr) \;\ge\; \mathbb{E}\bigl[(Y - f_{\text{ag}}(x))^2\bigr].$$

In words: the aggregated predictor never has larger expected squared error than the single model, and the difference is exactly the variance of the single model's prediction over training sets. Breiman (1996, §4) reaches the same inequality from $(\mathbb{E}Z)^2 \le \mathbb{E}Z^2$ and concludes that how much lower the aggregate's error is depends on how unstable the method is. In the terms of [[bias-variance-tradeoff|The Bias-Variance Tradeoff]], aggregation keeps the bias, since $f_{\text{ag}}$ is by definition the average prediction, and removes the variance. A method whose fitted model barely changes from one training set to another has little variance to remove, and $f_{\text{ag}}$ is close to $\hat{f}$; an unstable method has much to gain.

**From the ideal to bagging.** Bagging replaces fresh training sets from the population, which are not available, with bootstrap samples from the training set, which are. The bootstrap treats the training set as a stand-in for the population ([[plug-in-principle|The Plug-In Principle and Why the Bootstrap Works]] proves when that substitution works), and the bagged prediction is a Monte Carlo estimate of the average of $\hat{f}$ over all bootstrap samples of the training set, the "true" bagging estimate in the words of Hastie et al. (2009, §8.7, p. 282). Breiman (1996, §4) notes that this puts bagging between two currents: for an unstable method it can gain through aggregation, while for a stable one the bootstrap's imitation of the population makes the bagged model less accurate than the aggregate, and so than the method itself, which is nearly equal to the aggregate.

**Check on the sixty points.** The derivation predicts what the ideal would achieve. The aggregate keeps the single tree's squared bias and has no variance, so its expected error would be the noise variance plus that bias, $0.09 + 0.0005 = 0.0905$. Bagging reached 0.1348. It removed about half of the tree's variance (0.0931 to 0.0441), not all of it. The remainder is the bagged model's own variance over training sets: all 200 bootstrap samples come from one training set of 60 points, so the bagged curve still depends on which 60 points were drawn.

The inequality is exact for $f_{\text{ag}}$, not for bagging, so for bagging it is a reason to expect improvement rather than a guarantee. Bagging can also raise bias, since each member is fitted to a bootstrap sample rather than to the population; Worked problem 2 gives a smooth, stable estimator whose bias bagging nearly doubles.

## Which methods bagging helps

Breiman (1996, §1), citing his earlier study of instability, names neural networks, classification and regression trees and subset selection in linear regression as unstable, and nearest-neighbor methods as stable. Instability can be measured directly as variance across training sets, on a problem whose true function is known. Friedman's (1991) first test problem, which Breiman (1996, §3) used to evaluate bagged regression trees, has ten inputs uniform on $[0, 1]$ and the outcome

$$y = 10 \sin(\pi x_1 x_2) + 20 (x_3 - 0.5)^2 + 10 x_4 + 5 x_5 + \varepsilon, \qquad \varepsilon \sim N(0, 1),$$

so the noise variance is 1 and inputs 6 to 10 are irrelevant. The article's script drew one hundred training sets of 200 cases (seed 2024) and fitted four methods to each, alone and bagged with $B = 50$: least squares on all ten inputs, 10-nearest-neighbor regression, a regression tree limited to depth 2 (four leaves), and a fully grown regression tree. Because the true function is known, each method's expected test error at 500 fixed test points splits into squared bias, variance and the noise variance of 1, as in [[bias-variance-tradeoff|The Bias-Variance Tradeoff]]. The table gives the three terms; test MSE is their sum, with the noise.

| Method | | Squared bias | Variance | Test MSE | Change |
|---|---|---|---|---|---|
| least squares | alone | 5.03 | 0.43 | 6.46 | |
| | bagged | 5.02 | 0.44 | 6.46 | 0.0% |
| 10-nearest neighbors | alone | 7.21 | 1.59 | 9.80 | |
| | bagged | 7.30 | 1.33 | 9.63 | −1.8% |
| depth-2 tree | alone | 9.21 | 5.20 | 15.41 | |
| | bagged | 8.90 | 1.52 | 11.43 | −25.8% |
| fully grown tree | alone | 3.32 | 9.07 | 13.39 | |
| | bagged | 3.76 | 1.44 | 6.20 | −53.7% |

{{figure: which-methods.svg | Friedman's problem, 100 training sets of 200 cases: squared bias (lower part of each bar) and variance (upper part) for four methods, alone and bagged with 50 bootstrap samples (hatched, labeled). Bagging removes most of the variance of both trees and leaves least squares and nearest neighbors almost unchanged. The bias of each method changes little.}}

Each change was tested with a paired $t$-test on the test MSE of the single and the bagged model fitted to the same training set, the training set as the unit (100 per method). The family of eight tests on this page, these four, the sixty points of the opening and the three classifiers on the breast cancer data below, was declared after the table's numbers were known, and Holm's correction is applied within it. Bagging lowered the error of both trees on all 100 training sets and of 10-nearest neighbors on 92 of them (mean gain 0.177; all three Holm-adjusted $p < 0.001$); for least squares it was lower on 46 of 100, with no significant difference (unadjusted $p = 0.44$, Holm-adjusted $p = 1$). On the sixty points, the bagged average beat the single tree on all 200 training sets (mean gain 0.0488, Holm-adjusted $p < 0.001$).

**Least squares is unchanged within the precision of the experiment.** Its bagged and unbagged predictions differ by 0.072 on average, against a spread of predictions with standard deviation 4.13, and their correlation is 0.9998. Hastie et al. (2009, §8.7, p. 282) state the principle: the bagged estimate differs from the original "only when the latter is a nonlinear or adaptive function of the data." They state, leaving the proof to their Exercise 8.4, that a smoother that is linear in the outcomes, bagged with a parametric bootstrap, reproduces the original fit as $B$ grows, and say that "the same is approximately true" for the ordinary bootstrap used here (p. 283); Bühlmann and Yu (2002, §2) open their analysis with the same point, that a linear predictor remains the same under bagging. Least squares on a fixed set of inputs is linear in the outcomes. Breiman (1996, §5.3) found the stable end of the scale worse off under bagging: in his subset-selection simulations, past a certain number of variables the bagged regressions had larger prediction error than the unbagged ones, and he explains that regression on all variables is a fairly stable procedure. Here no such loss is detectable. The linear model's error is almost all bias, because no linear function represents the sine and the quadratic term, and an average of linear functions is linear.

**Nearest neighbors gain a little.** A 10-nearest-neighbor prediction already averages ten outcomes. Bagging lowered its variance by about a sixth, from 1.59 to 1.33, and its squared bias rose from 7.21 to 7.30, so the net gain was 1.8%: small, but consistent across training sets (92 of 100). The site reads the small size of the gain as a consequence of the averaging the method already does, since a bootstrap sample changes which ten cases are averaged only at the margin; no experiment here isolates that cause.

**Trees are transformed.** The fully grown tree has the lowest bias of the four methods and the highest variance, and bagging cuts its variance from 9.07 to 1.44, more than halving its test error, from 13.39 to 6.20. The ideal aggregate would have kept the tree's squared bias, 3.32, with no variance, an expected error of $1 + 3.32 = 4.32$; bagging reached 6.20, for the reason the check on the sixty points gives: its samples all come from one training set. In Breiman's (1996, §3, Table 3) run on the same problem, with 200 training cases, 25 bootstrap samples and trees pruned by 10-fold cross-validation both alone and bagged, the error fell from 11.4 to 6.2, a decrease of 46%. His single tree's error is below this unpruned tree's 13.39, as expected of pruning, which lowers variance; his test set and training sets were his own, so the two runs agree in direction and size rather than in detail. The bagged tree's squared bias here rose from 3.32 to 3.76. The site attributes the rise to each member's being fitted to a bootstrap sample with about 63% of the distinct cases; no experiment here isolates that cause.

**The depth-2 tree is unstable too.** It has only four leaves and high bias, and a simple model is easy to assume stable, yet on this problem, with 200 training cases, bagging removed more than two thirds of its variance (5.20 to 1.52). A shallow tree's few splits are each chosen by a search over all inputs and thresholds, and [[introduction-to-decision-trees|Introduction to Decision Trees]] shows how much that choice moves: depth-2 trees fitted to 200 bootstrap samples of the 569 breast cancer tumors kept the full-data tree's root input, worst radius, only 13 times, and paired bootstrap trees disagreed on a median 6.3% of the diagnoses. Bühlmann and Yu (2002, abstract and §3) analyze this kind of instability. In their account hard decisions, such as where to put a split point, make an estimator unstable, and bagging smooths them, lowering variance and mean squared error; their rigorous results are for stumps and for trees with finitely many splits, under subagging, a variant described below. They add that bagging "works also well for stumps which involve only three parameters" (§1), so its success is not confined to large models. Instability is a property of how a method responds to its data, not of how complex the fitted model looks. This experiment measured the depth-2 tree at one sample size, $n = 200$; how its gain changes with $n$ was not measured. Bagging cannot help with the depth-2 tree's bias: even bagged, its error (11.43) is 1.84 times that of the bagged full tree.

The four methods line up as the derivation predicts. Bagging is worth applying to methods with low bias and high variance, which is why it is usually applied to deep, unpruned trees. Its base models should be flexible rather than simple: simplicity reduces variance, which is the one thing bagging already supplies.

## How many bootstrap samples

The bagged prediction is an average of $B$ random members, and its error falls as $B$ grows, quickly at first. For the fully grown tree on Friedman's problem (100 training sets of 200 cases), averaging the first $B$ of the 50 bootstrap trees gives these expected test errors:

| Trees $B$ | 1 | 2 | 5 | 10 | 25 | 50 |
|---|---|---|---|---|---|---|
| Test MSE | 15.45 | 10.81 | 7.93 | 7.01 | 6.40 | 6.20 |

A single bootstrap tree (15.45) is worse than the tree grown on the full training set (13.39), since it sees fewer distinct cases. Two already beat it, ten capture most of the gain, and the improvement from 25 to 50 trees is small. The shape of the curve follows from the averaging: Worked problem 1 shows that the expected error of an average of $B$ bootstrap members is a constant plus a term proportional to $1/B$, and fits it to these six points.

Breiman (1996, §6.2) used 50 bootstrap samples for classification and 25 for regression, and says that this "does not mean that 50 or 25 were necessary or sufficient". On his simulated waveform classification problem the bagged error rate was 21.8% with 10 samples, 19.5% with 25, and 19.4% with 50 and with 100, against 29.0% unbagged, from which he concludes: "More than 25 bootstrap replicates is love's labor lost." His sense, which he gives as no more than that, is that fewer samples are needed for a numerical outcome and more as the number of classes grows. Adding members to an average does not cause overfitting, as [[random-forests|Random Forests]] explains, so the cost of a large $B$ is computation, and the out-of-bag error shows when the error has settled.

## Bagging classifiers

For classification, the members' predictions are combined by majority vote or, when the members give class probabilities, by averaging the probabilities and choosing the most probable class. Breiman (1996, §6.1) computed the averaged-probability version in every classification example he worked on and found its misclassification rate "always virtually identical" to the vote's. On the waveform problem, where the true class probabilities can be computed, the bagged trees' probability estimates had an average error of 0.124 against 0.189 for a single tree. Hastie et al. (2009, §8.7, p. 283) warn against reading the vote shares as probabilities: if the true probability of class 1 at a point is 0.75 and every member predicts class 1, the vote share is 1. They add that averaging the members' probabilities tends to give a bagged classifier with lower variance, especially for small $B$. scikit-learn's `BaggingClassifier` averages probabilities for members that provide them and counts votes for members that do not (the code of scikit-learn 1.6.1).

**Aggregation can make a classifier worse.** The inequality behind bagging is for squared error, and Hastie et al. (2009, §8.7, p. 285) note that it does not hold for classification under 0-1 loss. Their example (p. 286): suppose the true class is 1 everywhere, and a classifier, depending on its training set, predicts 1 everywhere with probability 0.4 and 0 everywhere with probability 0.6. Its error rate is 0.6. A majority vote of independent copies of it predicts 0 more and more often: by exact calculation the vote of 11 copies has error 0.7535 and of 101 copies 0.9791, and the aggregated classifier, the vote of infinitely many, is always wrong. Breiman (1996, §4) gives the general account. At a given input, ask whether the classifier, over training sets, predicts the most probable class more often than any other class. Where it does, the aggregated classifier always predicts that class, the best possible prediction there; where it does not, aggregation makes the classifier consistently wrong. Aggregating, he concludes, "can therefore transform good predictors into nearly optimal ones", but "poor predictors can be transformed into worse ones", and: "Bagging unstable classifiers usually improves them. Bagging stable classifiers is not a good idea." The same arithmetic governs the vote in [[introduction-to-ensemble-models|Introduction to Ensemble Models]], where independent voters better than chance improve with numbers and voters worse than chance get worse. Bagged members are not independent, which Hastie et al. (2009, p. 286) call "the main caveat" of the voting argument.

**Stable classifiers barely move.** On the breast cancer data (Wolberg, Mangasarian, Street and Street, 1993; 569 tumors), with the stratified 10-fold cross-validation of [[random-forests|Random Forests]] and 100 bootstrap samples:

| Classifier | Accuracy alone | Bagged | Same prediction |
|---|---|---|---|
| logistic regression | 0.977 | 0.974 | 565 of 569 |
| 5-nearest neighbors | 0.965 | 0.967 | 568 of 569 |
| 1-nearest neighbor | 0.953 | 0.956 | 567 of 569 |

Bagged and unbagged predictions differ on at most 4 of the 569 tumors, and no difference in accuracy is significant: for logistic regression 3 tumors were right only alone and 1 only bagged, for 5-nearest neighbors 0 and 1, for 1-nearest neighbor 0 and 2 (exact McNemar tests on these discordant tumors, the tumor as the unit, Holm-adjusted $p = 1$ in the family of eight). With so few discordant tumors the tests have little power, so the result says that bagging changed almost no predictions, not that it cannot change accuracy. Breiman (1996, §6.3) found bagged and unbagged nearest-neighbor classifiers to have identical error rates on six datasets, among them the original Wisconsin breast cancer data (699 cases, 9 variables), a different dataset from the 569 tumors here. He explains why: a bagged nearest-neighbor classifier can change its prediction for a case only if the case's nearest training neighbor is missing from at least half the bootstrap samples, while each training case appears in about 63% of them. Worked problem 3 turns this into a number for these folds. A fully grown classification tree, by contrast, goes from a cross-validated accuracy of 0.923 to 0.961 when bagged on the same tumors and folds, right on 547 tumors against 525; [[random-forests|Random Forests]] reports the counts and does not test bagging against the single tree separately.

## What bagging costs and what it cannot fix

Bagging is easy to apply: Breiman (1996, §6.4) describes it as a loop in front of an existing method, which selects each bootstrap sample and sends it to the method, and a back end that aggregates. It needs no change to the method, it has essentially one setting, $B$, that is safe to make large, and its members can be fitted in parallel, since none depends on another. With the out-of-bag error it also comes with its own estimate of accuracy; how close that estimate came to the test error in this page's experiments was not measured.

It improves only what it can average away. It reduces variance and does little for bias, so it cannot rescue a method that is systematically wrong, as least squares and the depth-2 tree on Friedman's problem show; for that the members must be combined so that they correct each other's errors, the idea of [[boosting|Boosting]]. Breiman (1996, §4) names a second limit: where a method is already close to the best accuracy the data allow, no amount of bagging will improve it much. When one input dominates, the bootstrap trees are alike and their average keeps much of their shared variance: in 500 bagged trees fitted to the 569 breast cancer tumors, only five measurements appear at the root, worst perimeter at 207 of them, and [[random-forests|Random Forests]] lowers that floor by also randomizing the inputs considered at each split. Bühlmann and Yu (2002, abstract; §3.2.1 for the half) propose **subagging**, averaging over subsamples drawn without replacement (often half the data), which they describe as computationally cheaper while "showing approximately the same accuracy as bagging"; it was not run here. Like any ensemble, a bagged model gives up the readable structure of its members. Breiman (1996, §6.4) puts the exchange in two sentences: "What one loses, with the trees, is a simple and interpretable structure. What one gains is increased accuracy." Hastie et al. (2009, §8.7, p. 286) add that the models bagging helps most are often unstable because of the emphasis on interpretability, which bagging then removes.

## Terms used on this page

- **Bootstrap sample**: $n$ cases drawn with replacement from the $n$ training cases.
- **Bagging** (bootstrap aggregating): averaging, or voting among, one method's fits to $B$ bootstrap samples.
- **Aggregated predictor** $f_{\text{ag}}$: the average of a method's fitted models over all training sets of size $n$ from the population.
- **Unstable method**: one whose fitted model changes a lot when the training data change a little; measured here as variance across training sets.
- **Out-of-bag cases**: the cases a bootstrap sample leaves out, about 37% of them; the **out-of-bag error** scores each case with the members that did not see it.
- **Subagging**: averaging over subsamples drawn without replacement instead of bootstrap samples.

## Worked problems

The problems extend the article's experiments. The article's script prints every number in them and asserts it.

**Problem 1 (the error of a bagged model as a function of $B$).** Show that the expected squared error of an average of $B$ bootstrap members has the form $A + V/B$, say what $A$ and $V$ are, and fit the form to the table of the fully grown tree on Friedman's problem.

*Solution.* Fix an input $x$ and a training set $\mathcal{L}$. The $B$ bootstrap samples are drawn independently, so the members' predictions $T_1, \dots, T_B$ at $x$ are independent and identically distributed given $\mathcal{L}$, with some mean $m(\mathcal{L})$ and variance $s^2(\mathcal{L})$. Their average $\bar T_B$ has mean $m(\mathcal{L})$ and variance $s^2(\mathcal{L})/B$ given $\mathcal{L}$. A new outcome $Y$ at $x$ is independent of the bootstrap draws, so, adding and subtracting $m(\mathcal{L})$ as in the derivation of the aggregated predictor (the cross term vanishes because $\bar T_B - m(\mathcal{L})$ has mean zero given $\mathcal{L}$ and $Y$),

$$\mathbb{E}\bigl[(Y - \bar T_B)^2 \mid \mathcal{L}\bigr] = \mathbb{E}\bigl[(Y - m(\mathcal{L}))^2 \mid \mathcal{L}\bigr] + \frac{s^2(\mathcal{L})}{B}.$$

Averaging over training sets and test inputs gives $A + V/B$, where $A$ is the expected error of $m(\mathcal{L})$, the bagged model with infinitely many members, and $V$ is the average variance of a single bootstrap member around that limit. The form is exact in expectation for any method; only $A$ and $V$ depend on it.

A least-squares fit of $A + V/B$ to the six measured errors gives $A = 6.040$ and $V = 9.435$:

| Trees $B$ | 1 | 2 | 5 | 10 | 25 | 50 |
|---|---|---|---|---|---|---|
| Measured | 15.449 | 10.808 | 7.927 | 7.006 | 6.402 | 6.199 |
| $6.040 + 9.435/B$ | 15.475 | 10.758 | 7.927 | 6.984 | 6.418 | 6.229 |

No point is off by more than 0.050. The site reads the deviations as Monte Carlo noise: the curve is an average over 100 training sets, and each set's trees are reused for every $B$, so the six points are not independent. Two points suffice to estimate the curve. From $B = 1$ and $B = 50$ alone, $V = 9.439$ and $A = 6.010$, which predicts 6.95 at $B = 10$ against the measured 7.01. The form answers the question of how many members are enough. The excess over the limit is $V/B$, so 10 trees are within about 0.94 of the infinitely bagged tree and 95 trees within 0.1. The same algebra is behind the floor $\rho\sigma^2$ in [[random-forests|Random Forests]]: $V/B$ is the part of the variance that more members remove, and $A$ keeps the rest.

**Problem 2 (bagging a smooth statistic adds bias).** Estimate $\mu^2$, the square of a population mean, by $\bar y^2$, and bag it: average $(\bar y^*)^2$ over bootstrap samples. Find the bagged estimator in closed form, and compare the two on the 60 points of the opening example, whose population has $\mu = 0$.

*Solution.* Given the sample, the bootstrap mean $\bar y^*$ averages $n$ draws with replacement, so it has mean $\bar y$ and variance $s_n^2/n$, where $s_n^2 = \frac1n \sum_i (y_i - \bar y)^2$. Since $\mathbb{E}[Z^2] = (\mathbb{E}Z)^2 + \operatorname{Var} Z$ for any random variable $Z$, the infinitely bagged estimator is

$$\mathbb{E}^*\bigl[(\bar y^*)^2\bigr] = \bar y^2 + \frac{s_n^2}{n}.$$

On the 60 points, $\bar y = -0.05678$ and $s_n^2 = 0.58491$, so $\bar y^2 = 0.003224$ and the bagged value is $0.003224 + 0.58491/60 = 0.012972$; 200,000 bootstrap samples (seed 7) give 0.012939.

Over training sets, the population has $\mu = 0$ and variance $\sigma^2 = \operatorname{Var}(\sin 2\pi X) + 0.3^2 = 0.5 + 0.09 = 0.59$. The plain estimator has bias $\mathbb{E}[\bar y^2] - \mu^2 = \sigma^2/n = 0.009833$. Bagging adds $\mathbb{E}[s_n^2]/n = (n - 1)\sigma^2/n^2$, which brings the bias to 0.019503, almost double. Over 20,000 simulated training sets (seed 8) the mean squared errors are $2.89 \times 10^{-4}$ plain and $5.69 \times 10^{-4}$ bagged, a ratio of 1.97. Treating $\bar y$ as normal, and $s_n^2$ as equal to $\sigma^2$ for the bagged estimator, gives the leading terms $3\sigma^4/n^2 = 2.90 \times 10^{-4}$ and $6\sigma^4/n^2 = 5.80 \times 10^{-4}$. The estimator is smooth and stable, so bagging has almost no variance to remove, and it pays for its imitation of the population with the bootstrap's own bias. This is the case Breiman (1996, §1) warns of, that bagging "can slightly degrade the performance of stable procedures". Here the degradation is not slight in relative terms, because the quantity being estimated is zero and the whole error is the bias.

**Problem 3 (how often bagging can change a 1-nearest-neighbor prediction).** On the breast cancer folds, with 100 bootstrap samples, how many of the 569 tumors can the bagged 1-nearest-neighbor classifier be expected to classify differently from the plain one?

*Solution.* Each training fold holds 512 or 513 tumors. A given training case is missing from a bootstrap sample of size $n$ with probability $(1 - 1/n)^n$, so it is present with probability $q = 1 - (1 - 1/512)^{512} = 0.6325$ (to four places the same for 513). A member whose sample contains a test tumor's nearest neighbor predicts that neighbor's class, up to a small change in scaling: each member is a pipeline that standardizes the inputs on its own bootstrap sample, so its distances differ slightly from the plain classifier's. If the neighbor is in more than 50 of the 100 samples, more than half the members predict its class and the bagged classifier, which averages the members' predictions (each a single class for 1-nearest neighbor), agrees with the plain one. The prediction can change only if the neighbor is in at most 50 samples, which happens with probability

$$\Pr\bigl(\text{Bin}(100, 0.6325) \le 50\bigr) = 0.0046,$$

or about 2.62 tumors of 569. That is approximately an upper bound on the expected number of changes (exactly one, but for the members' own scaling), since a member without the nearest neighbor uses the next nearest, which often has the same class. The experiment found 2 changed predictions, both from wrong to right. Breiman's (1996, §6.3) argument, made quantitative, accounts for the stability of nearest neighbors under bagging.

## Bagging removes variance, not bias

Bagging averages one method over bootstrap samples, and the most its ideal can gain is the method's variance, a measure of its instability. The ideal it imitates removes exactly the variance of the prediction and keeps the bias; bagging removes part of that variance, because its samples all come from one training set, and it can add bias, as the nearly doubled bias of the bagged $\bar y^2$ shows. On Friedman's problem it transformed the fully grown tree, the method with low bias and high variance (13.39 to 6.20), helped even a four-leaf tree whose splits are unstable (15.41 to 11.43), and did little for bias: bagged, the depth-2 tree still had nearly twice the bagged full tree's error. For classification under 0-1 loss even the ideal carries no guarantee, and at an input where a classifier predicts some other class more often than the most probable one, aggregation makes it consistently wrong there.

[[random-forests|Random Forests]] makes bagged trees less alike by choosing among a random subset of inputs at each split, measures how far that lowers the floor of correlated variance, and uses the out-of-bag cases to estimate error. [[boosting|Boosting]] combines weak models in sequence so that each corrects the errors of those before it, and so reduces bias: on a diagonal boundary that a single stump cannot draw, 400 bagged stumps had a test error of 0.2467 against 0.2585 for one stump, while AdaBoost with 400 stumps had 0.0416. [[stacking|Stacking]] combines different methods through a model fitted to their predictions.

## In Python

```python
import numpy as np
from sklearn.ensemble import BaggingRegressor
from sklearn.tree import DecisionTreeRegressor

rng = np.random.default_rng(2024)
X = rng.random((200, 10))
y = (10 * np.sin(np.pi * X[:, 0] * X[:, 1]) + 20 * (X[:, 2] - 0.5) ** 2
     + 10 * X[:, 3] + 5 * X[:, 4] + rng.normal(0, 1, 200))

bag = BaggingRegressor(DecisionTreeRegressor(), n_estimators=50,
                       oob_score=True, random_state=0, n_jobs=-1)
bag.fit(X, y)
print(bag.oob_score_)        # out-of-bag R squared: 0.697
```

The block draws one training set of 200 cases from Friedman's problem (not one of the article's 100) and printed the value in its comment under scikit-learn 1.6.1 and NumPy 2.2.5 on 24 December 2026. `BaggingRegressor` and `BaggingClassifier` take any scikit-learn model as `estimator` (a decision tree when none is given) and fit `n_estimators` copies, by default 10; on Friedman's problem 10 bagged trees left the expected test error at 7.01 against 6.20 with 50. `max_samples` sets the size of each sample, by default the number of training cases (written 1.0 in 1.6.1 and `None` in the 1.10.0 documentation, with the same meaning), and `max_features` the fraction of inputs each member sees, by default 1.0, all of them. Setting `bootstrap=False` samples cases without replacement, called pasting, and drawing a subset of the inputs for each member gives the random subspace method, and drawing both gives random patches; the documentation lists the papers behind these variants. `n_jobs=-1` fits the members on all processor cores. A `RandomForestRegressor` with `max_features=1.0`, its default for regression in 1.6.1, considers every input at every split and so bags trees; with a smaller `max_features` it is a random forest. `RandomForestClassifier` defaults to `"sqrt"`. (Classes and defaults checked in the code of scikit-learn 1.6.1, which runs the article's script, and in the 1.10.0 documentation, on 24 December 2026.) The numbers in this article are computed by `tools/experiments/data-science/bagging.py` in the site's repository, which asserts them; the numbers credited to [[random-forests|Random Forests]], [[introduction-to-decision-trees|Introduction to Decision Trees]] and [[boosting|Boosting]] are those pages' and are computed by their own scripts.

## References

- Breiman, L. (1996). Bagging predictors. *Machine Learning*, 24(2), 123–140. Consulted in the author's technical report of the same title (Technical Report 421, Department of Statistics, University of California, Berkeley, September 1994); the page's sections, tables, values and quotations follow it and may differ from the published article's.
- Bühlmann, P., and Yu, B. (2002). Analyzing bagging. *The Annals of Statistics*, 30(4), 927–961. Consulted in the authors' preprint, Explaining Bagging (Research Report 92, Seminar für Statistik, ETH Zürich, May 2000); the page's sections and quotations follow it and may differ from the published article's.
- Friedman, J. H. (1991). Multivariate adaptive regression splines. *The Annals of Statistics*, 19(1), 1–67. Cited from Breiman (1996, §3).
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
