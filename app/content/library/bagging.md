---
title: Bagging
summary: Bootstrap aggregating, Breiman's method of averaging a model over resampled copies of the data. Why the average of a method over training sets can only lower squared error, derived, and how the bootstrap imitates it; a seeded experiment on Friedman's problem measuring which methods bagging helps (fully grown and shallow trees) and which it leaves unchanged (least squares, nearest neighbors); how many bootstrap samples are enough; why bagging can make a poor classifier worse; and bagging in scikit-learn.
tags: data science, bagging, bootstrap, ensembles, variance reduction, decision trees, instability
parent: ensemble-techniques
---

Bagging (Breiman, 1996) averages one method's fits to $B$ bootstrap samples of the training data, or takes their vote. The ideal it imitates, the method's average over all training sets, has expected squared error lower than the single model's by exactly the variance of its prediction, so bagging leaves bias nearly unchanged and helps unstable methods. On Friedman's problem (100 training sets of 200 cases, $B = 50$) it cuts a fully grown tree's test MSE from 13.39 to 6.20 and a depth-2 tree's from 15.41 to 11.43, and changes least squares and 10-nearest neighbors by under 2%. About ten samples capture most of the gain. For classification there is no guarantee: aggregating a classifier that usually predicts the wrong class makes it consistently wrong.

Sixty points are drawn from a sine curve with noise, and a regression tree is grown on them until every leaf holds a single point. The tree passes through every point and jumps between them: it follows the noise as faithfully as the curve. Now draw 200 bootstrap samples from the same 60 points, grow a tree on each, and average the 200 trees. The average still bends toward the points, but the jumps are smaller and the curve is closer to the truth. Repeating the whole experiment on 200 fresh sets of 60 points measures the improvement: the expected squared error of the single tree's predictions is 0.1836, and of the average 0.1348, against a noise variance of 0.09 that no method can remove. The gain is all in variance, which falls from 0.0931 to 0.0441, while the squared bias stays near zero for both (0.0005 and 0.0007).

{{figure: one-input.svg | Sixty noisy points from sin(2πx) (dashed). Left: a fully grown regression tree interpolates the points, noise included. Right: five trees grown on bootstrap samples of the same points (thin) and the average of 200 such trees (thick), which follows the curve more closely.}}

This is **bagging**, short for **bootstrap aggregating**, introduced by Breiman (1996). It is the simplest of the ensemble methods surveyed in [[introduction-to-ensemble-models|Introduction to Ensemble Models]], and the first half of a [[random-forests|random forest]]; the trees it is most often applied to are the subject of the [[tree-models-in-practice|Tree Models in Practice]] unit. Its abstract states the condition for it to work: "The vital element is the instability of the prediction method." This article explains why averaging over bootstrap samples helps, measures which methods it helps, and shows where it fails.

## The method

Given a training set of $n$ cases and a method for fitting a model, bagging takes three steps:

1. Draw $B$ **bootstrap samples**: each is $n$ cases drawn at random with replacement from the training set, so some cases appear several times and others not at all.
2. Fit the model to each sample, giving $B$ fitted models $\hat{f}^{*1}, \dots, \hat{f}^{*B}$.
3. Predict with their average, $\hat{f}_{\text{bag}}(x) = \frac{1}{B}\sum_{b=1}^{B} \hat{f}^{*b}(x)$, for a numerical outcome, or with a vote among their predicted classes for a categorical one.

Each bootstrap sample contains about 63.2% of the distinct training cases, and each case is left out of about 36.8% of the samples, out of bag. [[random-forests|Random Forests]] derives these proportions and shows how the out-of-bag cases give a bagged model a built-in estimate of its own error, the **out-of-bag error**, without a separate test set. Everything said there about out-of-bag error applies to any bagged model.

## Why averaging over training sets helps

Breiman (1996, §4) explains bagging with an idealized version of it. A fitted model $\hat{f}(x)$ depends on the training set $\mathcal{L}$ it was fitted to, and $\mathcal{L}$ is random. Imagine fitting the same method to every possible training set of size $n$ from the population and averaging the results:

$$f_{\text{ag}}(x) = \mathbb{E}_{\mathcal{L}}\bigl[\hat{f}(x)\bigr].$$

This is the **aggregated predictor**. It cannot be computed, since it needs unlimited fresh data, but it can be compared with the single model. Fix $x$ and let $Y$ be a new outcome there, independent of $\mathcal{L}$. Adding and subtracting $f_{\text{ag}}(x)$,

$$\mathbb{E}\bigl[(Y - \hat{f}(x))^2\bigr] = \mathbb{E}\bigl[(Y - f_{\text{ag}}(x))^2\bigr] + 2\,\mathbb{E}\bigl[(Y - f_{\text{ag}}(x))(f_{\text{ag}}(x) - \hat{f}(x))\bigr] + \mathbb{E}\bigl[(f_{\text{ag}}(x) - \hat{f}(x))^2\bigr].$$

In the middle term, $Y$ is independent of $\mathcal{L}$ and $f_{\text{ag}}(x)$ is a constant, so the expectation factors into $\mathbb{E}[Y - f_{\text{ag}}(x)] \cdot \mathbb{E}[f_{\text{ag}}(x) - \hat{f}(x)]$, and the second factor is zero by the definition of $f_{\text{ag}}$. So

$$\mathbb{E}\bigl[(Y - \hat{f}(x))^2\bigr] = \mathbb{E}\bigl[(Y - f_{\text{ag}}(x))^2\bigr] + \operatorname{Var}_{\mathcal{L}}\bigl(\hat{f}(x)\bigr) \;\ge\; \mathbb{E}\bigl[(Y - f_{\text{ag}}(x))^2\bigr].$$

The aggregated predictor never has larger expected squared error than the single model, and the improvement is exactly the variance of the single model's prediction over training sets (Breiman, 1996, §4.1; Hastie, Tibshirani and Friedman, 2009, eq. 8.52). In the language of [[bias-variance-tradeoff|The Bias-Variance Tradeoff]], aggregation keeps the bias, since $f_{\text{ag}}$ is by definition the average prediction, and removes the variance. A method whose fitted model barely changes from one training set to another has little variance to remove, and $f_{\text{ag}}$ is close to $\hat{f}$. A method whose fitted model changes a lot, an **unstable** method, has much to gain.

Bagging approximates $f_{\text{ag}}$ by replacing fresh training sets from the population, which are not available, with bootstrap samples from the training set, which are. The bootstrap treats the training set as a stand-in for the population (see [[bootstrap-method|The Bootstrap Method]], and the Statistics unit [[resampling-methods|Resampling Methods]], whose article [[plug-in-principle|the plug-in principle]] proves when that substitution works), and the bagged prediction is a Monte Carlo estimate of the average of $\hat{f}$ over all possible bootstrap samples (Hastie et al., 2009, §8.7). The approximation is imperfect in two ways. The bootstrap samples all come from one training set, so they vary less than fresh training sets would, and the bagged model keeps the part of the variance that comes from which training set was drawn: this is the correlation between trees that [[random-forests|Random Forests]] measures. And each bootstrap sample contains only about 63% of the distinct cases, so each member is fitted to effectively less data than the original model, which can raise the bias slightly. The inequality is exact for $f_{\text{ag}}$, not for bagging, so for bagging it is a reason to expect improvement rather than a guarantee. Worked problem 2 gives a smooth, stable estimator that bagging makes worse.

## Which methods bagging helps

Breiman (1996), citing his earlier study of instability, singled out classification and regression trees, neural networks and subset selection in linear regression as unstable, and nearest-neighbor methods as stable. The difference can be measured. Friedman's (1991) first test problem, which Breiman used to evaluate bagging, has ten inputs uniform on $[0, 1]$ and the outcome

$$y = 10 \sin(\pi x_1 x_2) + 20 (x_3 - 0.5)^2 + 10 x_4 + 5 x_5 + \varepsilon, \qquad \varepsilon \sim N(0, 1),$$

so the noise variance is 1 and inputs 6 to 10 are irrelevant. One hundred training sets of 200 cases were drawn (seed 2024), and four methods were fitted to each, alone and bagged with $B = 50$: least squares on all ten inputs, 10-nearest-neighbor regression, a regression tree limited to depth 2 (four leaves), and a fully grown regression tree. Because the true function is known, each method's expected test error at 500 fixed test points splits into squared bias, variance and the noise variance of 1, as in [[bias-variance-tradeoff|The Bias-Variance Tradeoff]].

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

{{figure: which-methods.svg | Friedman's problem, 100 training sets of 200 cases: squared bias (blue) and variance (orange) for four methods, alone and bagged with 50 bootstrap samples (hatched). Bagging removes most of the variance of both trees and leaves least squares and nearest neighbors almost unchanged. The bias of each method is untouched or nearly so.}}

**Least squares is unchanged.** Its bagged and unbagged predictions differ by 0.072 on average, against a spread of predictions with standard deviation 4.13, and their correlation is 0.9998. The reason is that a least-squares fit is a linear function of the outcomes: refitting it to resampled data and averaging reproduces, approximately, the original fit. Hastie et al. (2009, §8.7) state the general principle: the bagged estimate differs from the original "only when the latter is a nonlinear or adaptive function of the data." Least squares on a fixed set of inputs is neither. Breiman (1996, §4.1) adds that for a stable method the bagged model can be slightly worse than the original, because it averages over the bootstrap's imitation of the population rather than the population itself, and in his subset-selection experiments (§5.3) bagging made the most stable regressions, those using many of the variables, worse rather than better. Here the difference is too small to see. The linear model's error is almost all bias, because a linear function cannot represent the sine and the quadratic term, and no amount of averaging linear functions produces a curve.

**Nearest neighbors are nearly unchanged.** A 10-nearest-neighbor prediction averages ten outcomes, and resampling changes which ten only at the margins. Its variance falls by a sixth, from 1.59 to 1.33, but its error is dominated by bias.

**Trees are transformed.** The fully grown tree has the lowest bias of the four methods and the highest variance, and bagging cuts its variance from 9.07 to 1.44, more than halving its test error, from 13.39 to 6.20. Breiman (1996, Table 8) reported a similar reduction on the same problem, from 11.4 to 6.1, a decrease of 46%; his single tree was pruned by cross-validation, which lowers its variance, so the starting point is better than this unpruned tree's. The bagged tree's squared bias rises slightly, from 3.32 to 3.76, the cost of fitting each member to a bootstrap sample with fewer distinct cases.

The depth-2 tree is the case to look at closely. It has only four leaves and high bias, and a simple model is easy to assume stable, yet on this problem, with 200 training cases, bagging removes more than two thirds of its variance (5.20 to 1.52). A shallow tree is unstable in a different way from a deep one. Its few splits are chosen by searching over all inputs and thresholds, and when two candidate splits are nearly as good, a small change in the data switches the choice and moves the whole prediction surface. Bühlmann and Yu (2002) analyze this mechanism: hard decisions, such as where to put a split point, make an estimator unstable, and bagging smooths them, lowering variance and mean squared error. Instability is a property of how a method responds to its data, not of how complex the fitted model looks; how much a shallow tree gains from bagging will vary with the problem and the sample size, and this experiment measures one case. Bagging cannot help with the depth-2 tree's bias, though: even bagged, its error (11.43) is nearly twice that of the bagged full tree.

The pattern matches Breiman's account and the inequality above. Bagging is worth applying to methods with low bias and high variance, and that is why it is almost always applied to deep, unpruned trees. The base models of a bagged ensemble should be flexible, not simple: simplicity reduces variance, which is the one thing bagging already supplies.

## How many bootstrap samples

The bagged prediction is an average of $B$ random members, and its error falls as $B$ grows, quickly at first. For the fully grown tree on Friedman's problem, averaging the first $B$ of the 50 bootstrap trees gives these expected test errors:

| Trees $B$ | 1 | 2 | 5 | 10 | 25 | 50 |
|---|---|---|---|---|---|---|
| Test MSE | 15.45 | 10.81 | 7.93 | 7.01 | 6.40 | 6.20 |

A single bootstrap tree (15.45) is worse than the tree grown on the full training set (13.39), since it sees fewer distinct cases. Two already beat it, ten capture most of the gain, and the improvement from 25 to 50 trees is small. The shape of the curve is exact: Worked problem 1 shows that the expected error of an average of $B$ bootstrap members is a constant plus a term proportional to $1/B$. Breiman (1996, §6.2) used 50 bootstrap samples for classification and 25 for regression, and found on one classification problem that the error rate barely changed beyond 25: "More than 25 bootstrap replicates is love's labor lost." More classes, he suggested, call for more samples. As [[random-forests|Random Forests]] explains, adding members to an average does not cause overfitting, so the only cost of a large $B$ is computation, and the out-of-bag error shows when the error has settled.

## Bagging classifiers

For classification, the members' predictions are combined by majority vote, or, when the members give class probabilities, by averaging the probabilities and choosing the most probable class. Breiman (1996, §6.1) found that the two gave virtually identical misclassification rates in every classification example he tried, and, on simulated data where the true probabilities are known, that bagged probability estimates were more accurate than a single tree's. scikit-learn's `BaggingClassifier` averages probabilities when the base model provides them and votes otherwise.

The inequality behind bagging is for squared error, and it does not carry over to misclassification error. Hastie et al. (2009, §8.7) give a stark example. Suppose the true class is 1 everywhere, and a classifier, depending on its training set, predicts 1 everywhere with probability 0.4 and 0 everywhere with probability 0.6. Its error rate is 0.6. A majority vote of independent copies of it predicts 0 more and more often: the vote of 11 copies has error 0.7535, of 101 copies 0.9791, and the aggregated classifier, the vote of infinitely many, is always wrong. Averaging made a bad classifier worse. Breiman (1996, §4.2) gives the general account. At a given input, ask whether a classifier, over training sets, predicts the most probable class more often than any other class. Where it does, the aggregated classifier always predicts that class, which is the best possible prediction there; where it does not, aggregation makes the classifier consistently wrong. Aggregation, he concluded, can turn good classifiers into nearly optimal ones and poor ones into worse ones. His summary: "Bagging unstable classifiers usually improves them. Bagging stable classifiers is not a good idea." This is the [[introduction-to-ensemble-models|majority vote]] calculation again, where voters better than chance improve with numbers and voters worse than chance get worse.

Stable classifiers barely move. On the breast cancer data (Wolberg, Mangasarian, Street and Street, 1993), with 10-fold cross-validation (the folds of [[random-forests|Random Forests]]) and 100 bootstrap samples:

| Classifier | Accuracy alone | Bagged | Same prediction |
|---|---|---|---|
| logistic regression | 0.977 | 0.974 | 565 of 569 |
| 5-nearest neighbors | 0.965 | 0.967 | 568 of 569 |
| 1-nearest neighbor | 0.953 | 0.956 | 567 of 569 |

Bagged and unbagged predictions differ on at most 4 of the 569 tumors, and the accuracy moves by 0.003 at most, within the noise of the estimate. Breiman (1996, §6.4) found bagged and unbagged nearest-neighbor classifiers to have identical error rates on six datasets and explained why: a bagged 1-nearest-neighbor classifier can change its prediction for a case only if the case's nearest training neighbor is missing from at least half the bootstrap samples, while each training case appears in about 63% of them. Worked problem 3 turns this into a number for these folds. A fully grown classification tree, by contrast, goes from a cross-validated accuracy of 0.923 to 0.961 when bagged on the same data ([[random-forests|Random Forests]]).

## Strengths and costs

Bagging is easy to apply: Breiman (1996) described it as a loop that sends bootstrap samples to an existing method and an average at the end. It needs no change to the method, it has essentially one setting, $B$, that is safe to make large, and its members can be fitted in parallel, since none depends on another. With the out-of-bag error it also comes with its own estimate of accuracy.

It improves only what it can average away. It reduces variance and does nothing for bias, so it cannot rescue a method that is systematically wrong, as the linear model and the shallow tree on Friedman's problem show; for that, the members must be combined in a way that corrects each other's errors, which is the idea of [[boosting]]. When one input dominates, the bootstrap trees are alike and their average keeps much of their shared variance; a [[random-forests|random forest]] lowers that floor by also randomizing the inputs considered at each split. And, like any ensemble, a bagged model loses the readability of its members: Breiman's conclusion was that with trees, "What one loses ... is a simple and interpretable structure. What one gains is increased accuracy."

## Worked problems

The problems extend the article's experiments, and the article's script checks each number.

**Problem 1 (the error of a bagged model as a function of $B$).** Show that the expected squared error of an average of $B$ bootstrap members has the form $A + V/B$, say what $A$ and $V$ are, and fit the form to the table of the fully grown tree on Friedman's problem.

*Solution.* Fix an input $x$ and a training set $\mathcal{L}$. The $B$ bootstrap samples are drawn independently, so the members' predictions $T_1, \dots, T_B$ at $x$ are independent and identically distributed given $\mathcal{L}$, with some mean $m(\mathcal{L})$ and variance $s^2(\mathcal{L})$. Their average $\bar T_B$ has mean $m(\mathcal{L})$ and variance $s^2(\mathcal{L})/B$ given $\mathcal{L}$. A new outcome $Y$ at $x$ is independent of the bootstrap draws, so, adding and subtracting $m(\mathcal{L})$ exactly as in the derivation of the aggregated predictor,

$$\mathbb{E}\bigl[(Y - \bar T_B)^2 \mid \mathcal{L}\bigr] = \mathbb{E}\bigl[(Y - m(\mathcal{L}))^2 \mid \mathcal{L}\bigr] + \frac{s^2(\mathcal{L})}{B}.$$

Averaging over training sets and test inputs gives $A + V/B$, where $A$ is the expected error of $m(\mathcal{L})$, the bagged model with infinitely many members, and $V$ is the average variance of a single bootstrap member around that limit. The form is exact in expectation for any method; only $A$ and $V$ depend on it.

A least-squares fit of $A + V/B$ to the six measured errors gives $A = 6.040$ and $V = 9.435$:

| Trees $B$ | 1 | 2 | 5 | 10 | 25 | 50 |
|---|---|---|---|---|---|---|
| Measured | 15.449 | 10.808 | 7.927 | 7.006 | 6.402 | 6.199 |
| $6.040 + 9.435/B$ | 15.475 | 10.758 | 7.927 | 6.984 | 6.418 | 6.229 |

No point is off by more than 0.050. The deviations are Monte Carlo noise: the curve is an average over 100 training sets, and each set's trees are reused for every $B$. Two points suffice to estimate the curve. From $B = 1$ and $B = 50$ alone, $V = 9.439$ and $A = 6.010$, which predicts 6.95 at $B = 10$ against the measured 7.01. The form answers the question of how many members are enough. The excess over the limit is $V/B$, so 10 trees are within about 0.94 of the infinitely bagged tree and 95 trees within 0.1. The same algebra is behind the floor $\rho\sigma^2$ in [[random-forests|Random Forests]]: $V/B$ is the part of the variance that more members remove, and $A$ keeps the rest.

**Problem 2 (bagging a smooth statistic adds bias).** Estimate $\mu^2$, the square of a population mean, by $\bar y^2$, and bag it: average $(\bar y^*)^2$ over bootstrap samples. Find the bagged estimator in closed form, and compare the two on the 60 points of the opening example, whose population has $\mu = 0$.

*Solution.* Given the sample, the bootstrap mean $\bar y^*$ averages $n$ draws with replacement, so it has mean $\bar y$ and variance $s_n^2/n$, where $s_n^2 = \frac1n \sum_i (y_i - \bar y)^2$. Since $\mathbb{E}[Z^2] = (\mathbb{E}Z)^2 + \operatorname{Var} Z$ for any random variable $Z$, the infinitely bagged estimator is

$$\mathbb{E}^*\bigl[(\bar y^*)^2\bigr] = \bar y^2 + \frac{s_n^2}{n}.$$

On the 60 points, $\bar y = -0.05678$ and $s_n^2 = 0.58491$, so $\bar y^2 = 0.003224$ and the bagged value is $0.003224 + 0.58491/60 = 0.012972$; 200,000 bootstrap samples (seed 7) give 0.012939.

Over training sets, the population has $\mu = 0$ and variance $\sigma^2 = \operatorname{Var}(\sin 2\pi X) + 0.3^2 = 0.5 + 0.09 = 0.59$. The plain estimator has bias $\mathbb{E}[\bar y^2] - \mu^2 = \sigma^2/n = 0.009833$. Bagging adds $\mathbb{E}[s_n^2]/n = (n - 1)\sigma^2/n^2$, which brings the bias to 0.019503, almost double. Over 20,000 simulated training sets (seed 8) the mean squared errors are $2.89 \times 10^{-4}$ plain and $5.69 \times 10^{-4}$ bagged, a ratio of 1.97. Treating $\bar y$ as normal, and $s_n^2$ as equal to $\sigma^2$ for the bagged estimator, gives the leading terms $3\sigma^4/n^2 = 2.90 \times 10^{-4}$ and $6\sigma^4/n^2 = 5.80 \times 10^{-4}$. The estimator is smooth and stable, so bagging has almost no variance to remove, and it pays for its imitation of the population with the bootstrap's own bias. This is the case Breiman (1996, §1) warns of: bagging "can slightly degrade the performance of stable procedures". Here the degradation is not slight in relative terms, because the quantity being estimated is zero and the whole error is the bias.

**Problem 3 (how often bagging can change a 1-nearest-neighbor prediction).** On the breast cancer folds, with 100 bootstrap samples, how many of the 569 tumors can the bagged 1-nearest-neighbor classifier be expected to classify differently from the plain one?

*Solution.* Each training fold holds 512 or 513 tumors. A given training case is missing from a bootstrap sample of size $n$ with probability $(1 - 1/n)^n$, so it is present with probability $q = 1 - (1 - 1/512)^{512} = 0.6325$ (to four places the same for 513). A member whose sample contains a test tumor's nearest neighbor predicts that neighbor's class. If the neighbor is in more than 50 of the 100 samples, more than half the members predict its class and the bagged vote agrees with the plain 1-nearest-neighbor classifier. The prediction can change only if the neighbor is in at most 50 samples, which happens with probability

$$\Pr\bigl(\text{Bin}(100, 0.6325) \le 50\bigr) = 0.0046,$$

or about 2.62 tumors of 569. That is an upper bound on the expected number of changes, since a member without the nearest neighbor uses the next nearest, which often has the same class. The experiment found 2 changed predictions. Breiman's (1996, §6.4) argument, made quantitative, accounts for the stability of nearest neighbors under bagging.

## Open questions

- **How does the depth-2 tree's gain depend on the sample size?** The experiment found bagging removes more than two thirds of its variance at $n = 200$. Repeating the bias-variance experiment at $n = 50$, 200 and 1,000 (100 training sets each, seeded) would show how the gain changes as the sample grows. Bühlmann and Yu (2002) characterize the reduction analytically only near the optimal split point, in a neighborhood that shrinks at the rate $n^{-1/3}$, so the measurement would add to their theory rather than repeat it.
- **Is the out-of-bag error an accurate estimate here?** Recording the out-of-bag error of each bagged full tree on the 100 Friedman training sets, beside its error at the 500 test points, would measure its bias and spread at $B = 50$, where about 18 trees are out of bag for each case.
- **Does subsampling match bagging?** Bühlmann and Yu (2002) propose subagging, which averages models fitted to subsamples drawn without replacement, and report that it is cheaper and about as accurate. With `BaggingRegressor(bootstrap=False, max_samples=0.5)` on the same 100 training sets, the comparison with the table above takes one change to the script.

## Where it leads

Bagging averages one method over bootstrap samples. That leaves the method's bias unchanged and removes the part of its variance that comes from the particular sample, so it transforms unstable methods such as deep trees and leaves stable ones alone, or slightly worse. It cannot fix a method that is wrong on average, as the depth-2 tree and least squares on Friedman's problem show. The next article, [[boosting|Boosting]], combines weak models in sequence so that each corrects the errors of those before it, and establishes that this reduces bias: boosted stumps follow a diagonal boundary that a single stump cannot draw and a bagged average of stumps, which are all nearly the same line, does not approach.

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
print(bag.oob_score_)        # out-of-bag R squared
```

`BaggingRegressor` and `BaggingClassifier` take any scikit-learn model as `estimator` (a decision tree by default) and fit `n_estimators` copies (default 10, usually too few). `max_samples` sets the size of each sample, by default the number of training cases, and `max_features` the fraction of inputs each member sees, by default 1.0, all inputs. (In 1.6.1 the default of `max_samples` is written 1.0, with the same meaning.) Setting `bootstrap=False` samples cases without replacement, and drawing a fraction of the inputs for each member gives the random subspace method; the documentation lists the papers behind these variants. `n_jobs=-1` fits the members on all processor cores. For trees, `RandomForestRegressor` and `RandomForestClassifier` with `max_features=None` are bagging, and with smaller `max_features` they are random forests. (Classes and defaults checked against scikit-learn 1.6.1, which runs the article's script, and the 1.9.1 documentation, November 2026.) The numbers in this article are computed by `tools/experiments/data-science/bagging.py` in the site's repository.

## References

- Breiman, L. (1996). Bagging predictors. *Machine Learning*, 24(2), 123–140. Quotations, section and table numbers follow the published article.
- Bühlmann, P., and Yu, B. (2002). Analyzing bagging. *The Annals of Statistics*, 30(4), 927–961.
- Friedman, J. H. (1991). Multivariate adaptive regression splines. *The Annals of Statistics*, 19(1), 1–67.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
