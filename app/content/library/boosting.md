---
title: Boosting
summary: Building a strong model from a sequence of weak ones. AdaBoost worked by hand on ten points, then derived as forward stagewise additive modeling with the exponential loss, with the training-error bound of Freund and Schapire; why a diagonal boundary defeats bagged stumps but not boosted ones, and what mislabeled data do to AdaBoost; gradient boosting as gradient descent in function space, worked on eight diabetes patients; shrinkage and the trade-off between the learning rate and the number of trees, measured on Friedman's problem; and boosting on real data.
tags: data science, boosting, AdaBoost, gradient boosting, exponential loss, shrinkage, ensembles, decision trees
parent: ensemble-techniques
---

Boosting adds weak models in sequence, with weights, each emphasizing what the ensemble so far gets wrong. AdaBoost (Freund and Schapire, 1997) fits an additive model stagewise under the exponential loss $e^{-yf}$: its score estimates half the log-odds, and its training error is at most $\prod_m 2\sqrt{\text{err}_m(1 - \text{err}_m)}$, which falls exponentially while every round beats chance by a fixed margin. Gradient boosting (Friedman, 2001) fits each tree to the negative gradient of any differentiable loss. It reduces bias: on a diagonal boundary, 400 boosted stumps misclassify 4.2% of test points, 400 bagged stumps 24.7%. It can overfit, especially with mislabeled data. On Friedman's problem (30 training sets of 500), boosted depth-3 trees at learning rates up to 0.1 reach a median test MSE of 2.52, a random forest 4.47.

Two hundred points are scattered on the unit square and labeled by which side of the diagonal $x_1 + x_2 = 1$ they fall on (an example after Hastie, Tibshirani and Friedman, 2009, Fig. 8.12). A decision stump, a tree with a single split, can only draw a horizontal or vertical line, so the best it can do here is a horizontal line a little above the middle of the square, which misclassifies a quarter of new points (test error 0.258 on 10,000 of them). Averaging 400 stumps fitted to bootstrap samples, as [[bagging]] does, hardly helps (0.247): every bootstrap sample leads to nearly the same line, and an average of nearly identical horizontal lines is still a horizontal line. A stump is wrong here because of bias, not variance, and averaging cannot remove bias.

**Boosting** combines stumps differently. It fits them one after another, each to a version of the data that emphasizes the points the previous ones got wrong, and adds them up with weights. With 400 stumps, AdaBoost, the best-known boosting algorithm, builds a staircase that follows the diagonal and misclassifies 4.2% of the test points.

{{figure: diagonal-boundary.svg | 200 training points labeled by the diagonal (dashed). Left: one decision stump. Middle: the average of 400 stumps fitted to bootstrap samples, almost the same horizontal line. Right: AdaBoost with 400 stumps, a staircase that follows the diagonal. Test error on 10,000 new points in parentheses. After Hastie et al. (2009), Fig. 8.12.}}

This article works AdaBoost by hand, derives it from a loss function, generalizes it to gradient boosting, and measures the settings that matter in practice. The overview in [[introduction-to-ensemble-models|Introduction to Ensemble Models]] places boosting beside bagging and stacking.

## From weak learners to a strong one

Boosting began as a question in computational learning theory. A **weak learner** is a method guaranteed only to do slightly better than random guessing on any distribution of training cases; a strong learner can reach any desired accuracy. Freund and Schapire (1997, §4) recount that Schapire had shown that any weak learner can be converted, or "boosted", into a strong one, and that Freund had then found a much more efficient method, boost-by-majority. Both work by calling the weak learner repeatedly, each time on a different distribution over the training cases that puts more weight on the hard ones, and combining the results. Boost-by-majority had a practical drawback: it needed to know in advance how much better than chance the weak learner would be. Freund and Schapire's new algorithm adjusted to the errors the weak learner actually made, so they called it **AdaBoost**, for adaptive boosting.

## AdaBoost

Code the two classes as $y = +1$ and $y = -1$. AdaBoost keeps a weight $w_i$ on each of the $n$ training cases, starting with $w_i = 1/n$, and repeats, for $m = 1, 2, \dots, M$:

1. Fit a classifier $G_m(x)$, with values $\pm 1$, to the training data using the weights $w_i$.
2. Compute its weighted error rate, $\text{err}_m = \sum_i w_i\, I(y_i \ne G_m(x_i)) \big/ \sum_i w_i$.
3. Compute its coefficient, $\beta_m = \frac{1}{2} \ln\bigl[(1 - \text{err}_m)/\text{err}_m\bigr]$.
4. Multiply the weight of each misclassified case by $e^{\beta_m}$ and of each correctly classified case by $e^{-\beta_m}$, then divide all weights by their sum.

The final classifier is the sign of the weighted sum $F(x) = \sum_{m=1}^{M} \beta_m G_m(x)$. A classifier with error rate near 0 gets a large coefficient, one with error near one half a coefficient near 0, and the weights shift toward the cases the latest classifier missed. This is the form derived below. Freund and Schapire (1997) state it differently, shrinking the weights of correctly classified cases by $\text{err}_m / (1 - \text{err}_m)$ and leaving the others alone, and Hastie, Tibshirani and Friedman (2009, Algorithm 10.1) use the coefficient $2\beta_m$; both give the same weights after normalization and the same classifier.

The weak learner has to accept weights. A decision tree does, by using weighted counts in its split criterion. A method that cannot use weights can be given a sample drawn from the training cases with probabilities $w_i$ instead (Freund and Schapire, 1997, §4.1).

## AdaBoost by hand

Ten points lie on a line at $x = 1, 2, \dots, 10$, with labels $+ + + - - + + + - -$. No single threshold separates them: the classes alternate in four runs. The weak learner is a stump that chooses a threshold $t$ and predicts one class for $x \le t$ and the other for $x > t$, whichever choice has the smallest weighted error. (This constructed example has no data behind it; its numbers are computed by the article's script.)

**Round 1.** All weights are 0.1. The best stump predicts $+$ for $x \le 8.5$ and $-$ above. It misclassifies points 4 and 5, so $\text{err}_1 = 0.2$ and $\beta_1 = \frac{1}{2}\ln(0.8/0.2) = \frac{1}{2}\ln 4 = 0.6931$. The two misclassified weights are multiplied by $e^{0.6931} = 2$ and the other eight by $e^{-0.6931} = 0.5$, giving 0.2 and 0.05; these add to $2 \times 0.2 + 8 \times 0.05 = 0.8$, and dividing by 0.8 gives new weights of 0.25 for points 4 and 5 and 0.0625 for the rest. Points 4 and 5 now carry half the total weight.

**Round 2.** On the new weights, the best stump predicts $+$ for $x \le 3.5$ and $-$ above. It gets 4 and 5 right and misclassifies points 6, 7 and 8, whose weights add to $3 \times 0.0625 = 0.1875$, so $\text{err}_2 = 0.1875$ and $\beta_2 = 0.7332$. After reweighting, points 1 to 3, 9 and 10 have weight 0.0385, points 4 and 5 have 0.1538, and points 6 to 8 have 0.1667.

**Round 3.** The best stump now predicts $-$ for $x \le 5.5$ and $+$ above. It misclassifies points 1, 2, 3, 9 and 10, with total weight $5 \times 0.0385 = 0.1923$, so $\beta_3 = 0.7175$.

{{figure: adaboost-by-hand.svg | AdaBoost on ten points (circles +1, squares −1), three rounds of stumps. In each round the marker area shows the case weight (printed below it) and the dashed line the stump's threshold, with the class it predicts on each side. Each stump concentrates on the cases the previous ones got wrong. Bottom: the combined score F(x) = 0.6931 G₁ + 0.7332 G₂ + 0.7175 G₃, whose sign classifies all ten points correctly.}}

The combined score, $F(x) = 0.6931\,G_1(x) + 0.7332\,G_2(x) + 0.7175\,G_3(x)$, takes four values:

| Points | $G_1$ | $G_2$ | $G_3$ | $F(x)$ | Label |
|---|---|---|---|---|---|
| 1, 2, 3 | + | + | − | 0.7088 | + |
| 4, 5 | + | − | − | −0.7576 | − |
| 6, 7, 8 | + | − | + | 0.6775 | + |
| 9, 10 | − | − | + | −0.7088 | − |

Its sign is right for all ten points, although each stump alone gets at least two wrong. Two details are worth noticing. After round 2 the combined classifier is worse than after round 1: $F = 0.6931 - 0.7332 = -0.0400$ for points 6 to 8, which flips them to the wrong side, and the training error rises from 0.2 to 0.3. AdaBoost does not promise that each round lowers the error; the third stump repairs the damage. And after every reweighting, the stump just fitted has a weighted error of exactly one half on the new weights: in round 1, points 4 and 5 carry 0.5 of the weight. Freund and Schapire (1997, §4.1) note this property: the update "exactly removes the advantage of the last hypothesis", so the next round cannot simply repeat the last stump.

## AdaBoost as stagewise fitting of an additive model

AdaBoost was designed from learning theory, but Hastie et al. (2009, §10.4) show that it also follows from a statistical recipe. The final score $F(x) = \sum_m \beta_m G_m(x)$ is an **additive model**: a sum of simple functions with coefficients. Fitting all the terms at once to minimize a loss over the training data is hard. **Forward stagewise additive modeling** (Hastie et al., 2009, Algorithm 10.2) adds one term at a time and never revisits earlier terms: starting from $f_0(x) = 0$, at step $m$ choose the coefficient $\beta$ and the function $G$ to minimize

$$\sum_{i=1}^{n} L\bigl(y_i,\, f_{m-1}(x_i) + \beta\, G(x_i)\bigr),$$

and set $f_m(x) = f_{m-1}(x) + \beta_m G_m(x)$. AdaBoost is this recipe with the **exponential loss**

$$L(y, f) = e^{-y f}.$$

The product $y f$ is the **margin** of [[classification-loss-functions|Loss Functions for Classification]]: positive when the sign of $f$ is right, negative when it is wrong. The exponential loss is small for large positive margins and grows exponentially for negative ones.

**The weights appear.** With the exponential loss, the criterion at step $m$ is

$$\sum_{i} e^{-y_i (f_{m-1}(x_i) + \beta G(x_i))} = \sum_{i} w_i^{(m)} e^{-\beta y_i G(x_i)}, \qquad w_i^{(m)} = e^{-y_i f_{m-1}(x_i)}.$$

The factor $w_i^{(m)}$ depends only on the model so far, not on $\beta$ or $G$, so it acts as a weight on case $i$. It is large for cases the current model gets wrong by a wide margin.

**The classifier minimizes the weighted error.** For a classifier with values $\pm 1$, $y_i G(x_i)$ is $+1$ when $G$ is right and $-1$ when it is wrong. Splitting the sum into the two groups, and writing $W = \sum_i w_i^{(m)}$ and $\text{err}$ for the weighted error rate of $G$,

$$\sum_i w_i^{(m)} e^{-\beta y_i G(x_i)} = e^{-\beta} \sum_{y_i = G(x_i)} w_i^{(m)} + e^{\beta} \sum_{y_i \ne G(x_i)} w_i^{(m)} = W \bigl[ e^{-\beta} (1 - \text{err}) + e^{\beta}\, \text{err} \bigr].$$

For any $\beta > 0$, this is $W\bigl[e^{-\beta} + (e^{\beta} - e^{-\beta})\,\text{err}\bigr]$, increasing in err, so the best $G$ is the one with the smallest weighted error: step 1 of AdaBoost (Hastie et al., 2009, eqs. 10.10 to 10.11).

**The coefficient.** Setting the derivative with respect to $\beta$ to zero, $-e^{-\beta}(1 - \text{err}) + e^{\beta}\,\text{err} = 0$, so $e^{2\beta} = (1 - \text{err})/\text{err}$ and

$$\beta_m = \frac{1}{2} \ln \frac{1 - \text{err}_m}{\text{err}_m},$$

step 3 (Hastie et al., 2009, eq. 10.12). It is positive whenever the classifier beats chance, $\text{err}_m < 1/2$.

**The reweighting.** The next step's weights are $w_i^{(m+1)} = e^{-y_i f_m(x_i)} = w_i^{(m)} e^{-\beta_m y_i G_m(x_i)}$: multiplied by $e^{\beta_m}$ for misclassified cases and $e^{-\beta_m}$ for the others, step 4. Only the relative weights matter, so the weights can be normalized to sum to 1 at each step. With normalized weights the sum after the update is

$$Z_m = e^{\beta_m}\, \text{err}_m + e^{-\beta_m} (1 - \text{err}_m) = 2\sqrt{\text{err}_m (1 - \text{err}_m)},$$

and dividing by it gives each misclassified case its old weight times $1/(2\,\text{err}_m)$ and each correctly classified case its old weight times $1/(2(1 - \text{err}_m))$. The misclassified cases then hold $\text{err}_m / (2\,\text{err}_m) = 1/2$ of the total weight, which is why the last classifier always has weighted error one half. In round 1 of the example, $Z_1 = 2\sqrt{0.2 \times 0.8} = 0.8$, the sum computed there.

Hastie et al. (2009, §10.5) note that this equivalence was discovered about five years after AdaBoost was introduced; the discovery was published by Friedman, Hastie and Tibshirani (2000), who also derived from it the LogitBoost algorithm for the logistic loss. It changed how boosting is understood: not as a clever reweighting scheme, but as a greedy fit of an additive model to a particular loss, which suggests replacing the loss.

## What AdaBoost estimates, and its training error

**The score estimates half the log-odds.** Over all functions $f$, the expected exponential loss given $x$ is minimized by

$$f^*(x) = \frac{1}{2} \ln \frac{\Pr(y = 1 \mid x)}{\Pr(y = -1 \mid x)}$$

(Hastie et al., 2009, eq. 10.16). The proof takes one line. Write $P = \Pr(y = 1 \mid x)$. The expected loss at $x$ is $P e^{-f} + (1 - P) e^{f}$, a convex function of $f$ whose derivative $-P e^{-f} + (1 - P) e^{f}$ vanishes when $e^{2f} = P/(1 - P)$, which is $f^*$. So AdaBoost's score estimates half the log-odds that the case belongs to class $+1$, and $\Pr(y = 1 \mid x)$ can be estimated as $1/(1 + e^{-2F(x)})$. The logistic loss of [[logistic-regression|logistic regression]] has the same minimizer up to the factor of one half, which is why the two losses lead to the same classification rule in the limit of infinite data ([[classification-loss-functions|Loss Functions for Classification]]).

**The training error falls exponentially.** Count a case as misclassified when its margin $y_i F(x_i)$ is negative or zero (a score of exactly 0 is a tie, which the sign rule does not resolve); then $e^{-y_i F(x_i)} \ge 1$; when it is classified correctly, $e^{-y_i F(x_i)} > 0$. So the training error is at most the average exponential loss. That loss is exactly the product of the normalizers. To see it, write $w_i^{(m)}$ now for the normalized weights, starting from $w_i^{(1)} = 1/n$. The update is $w_i^{(m+1)} = w_i^{(m)} e^{-\beta_m y_i G_m(x_i)} / Z_m$, and chaining it over $M$ rounds gives

$$w_i^{(M+1)} = \frac{1}{n} \cdot \frac{e^{-y_i \sum_m \beta_m G_m(x_i)}}{\prod_m Z_m} = \frac{e^{-y_i F(x_i)}}{n \prod_m Z_m}.$$

The new weights add up to 1, so summing over $i$ gives $\frac{1}{n}\sum_i e^{-y_i F(x_i)} = \prod_m Z_m$. Hence

$$\frac{1}{n}\sum_{i=1}^{n} I\bigl(y_i F(x_i) \le 0\bigr) \;\le\; \frac{1}{n}\sum_{i=1}^{n} e^{-y_i F(x_i)} \;=\; \prod_{m=1}^{M} 2\sqrt{\text{err}_m (1 - \text{err}_m)},$$

the bound of Freund and Schapire (1997, Theorem 6), who state it as $2^M \prod_m \sqrt{\text{err}_m (1 - \text{err}_m)}$. If every round's classifier beats chance by some margin $\gamma$, with $\text{err}_m \le 1/2 - \gamma$, each factor is at most $2\sqrt{(1/2 - \gamma)(1/2 + \gamma)} = \sqrt{1 - 4\gamma^2}$, because $e(1 - e)$ increases on $[0, 1/2]$. Since $1 + u \le e^{u}$ for every real $u$, $1 - 4\gamma^2 \le e^{-4\gamma^2}$, so each factor is at most $e^{-2\gamma^2}$, and the training error falls at least as fast as $e^{-2M\gamma^2}$. In the example the factors are 0.8, 0.7806 and 0.7882, and the average exponential loss after three rounds is their product, 0.4922, which the training error, 0, respects.

On the diagonal data the bound behaves the same way over many more rounds. The average exponential loss equals the product of the normalizers at every round, and the training error is always below it.

| Stumps | 1 | 5 | 10 | 20 | 50 | 100 | 200 | 400 |
|---|---|---|---|---|---|---|---|---|
| Training error | 0.215 | 0.145 | 0.050 | 0.020 | 0.005 | 0 | 0 | 0 |
| Exponential loss | 0.8216 | 0.4455 | 0.3376 | 0.2226 | 0.1141 | 0.0598 | 0.0280 | 0.0086 |
| Test error | 0.2585 | 0.1512 | 0.0729 | 0.0449 | 0.0345 | 0.0301 | 0.0390 | 0.0416 |

The training error first reaches 0 at round 53, returns briefly to small positive values until round 80 and stays at 0 after that, but the exponential loss keeps falling, because AdaBoost keeps widening the margins of cases already classified correctly; Hastie et al. (2009, §10.4) show the same pattern on a simulated problem.

{{figure: adaboost-training.svg | Left: AdaBoost with stumps on the diagonal data. The average exponential loss (which equals Freund and Schapire's bound) falls steadily; the training error (dashed) falls below it and reaches zero; the test error is lowest at round 95. Right: median test error over 20 training sets, with clean labels and with 20% of the training labels flipped. With mislabeled data the test error rises steadily as rounds are added.}}

## Does boosting overfit?

A bound on the training error says nothing about new data, and boosting can overfit. On the diagonal data the test error is lowest, 0.0290, at round 95, and rises to 0.0416 by 400 rounds as the staircase starts to bend around individual training points. The rise is slow, and much smaller than the gain from the first 50 rounds. Schapire, Freund, Bartlett and Lee (1998) studied the opposite pattern, which they describe as a recurring observation in experiments with boosting: test error that does not rise, and often keeps falling, after the training error reaches zero. They related it to the distribution of the training **margins** $y_i F(x_i) / \sum_m \beta_m$, bounded the test error in terms of that distribution, and showed that boosting is especially effective at increasing the margins. The margin bound for linear classifiers proved in [[rademacher-complexity|Rademacher Complexity]] is of the same kind, and that article cites the bounds of Koltchinskii and Panchenko (2002) for combined classifiers such as boosting. On the diagonal data the test error rises after round 95; whether the normalized margins keep growing there has not been measured in this article, and Open question 2 below proposes measuring it.

Mislabeled data are a harder test. Twenty training sets of 200 points (fewer than the 30 used elsewhere in this collection) were each boosted twice, once with clean labels and once with 20% of the labels flipped, and tested against clean labels. With clean labels the median test error levels off at about 0.053 and stays there through 1,000 rounds. With flipped labels it reaches its minimum, 0.146, at 69 rounds and then climbs, to 0.199 at 1,000. The spread over the 20 sets is given in Open question 1 below. The cause is the exponential loss. A mislabeled point sits on the wrong side of the true boundary, so a good classifier gives it a large negative margin, and its weight $e^{-y_i F(x_i)}$ grows exponentially; later stumps are increasingly spent on fitting the flipped labels. Hastie et al. (2009, §10.6) make this argument: the exponential loss concentrates far more influence on badly misclassified cases than the logistic loss, which spreads it more evenly, and the performance of AdaBoost has been observed to "dramatically degrade" when training labels are wrong. The logistic loss (binomial deviance), which gradient boosting, described next, can use in place of the exponential loss, is in their words "far more robust" in that situation. With data like these, the number of rounds is a tuning parameter, chosen on validation data or by [[cross-validation]].

## Gradient boosting

Forward stagewise fitting works with any loss, but only the exponential loss gives a step as simple as AdaBoost's. Friedman (2001) found a general method by viewing the fitting as numerical optimization. Think of the model's predictions at the $n$ training cases, $\mathbf{f} = (f(x_1), \dots, f(x_n))$, as the parameters to be optimized, and the training loss $\sum_i L(y_i, f(x_i))$ as the function to minimize. **Steepest descent** would move $\mathbf{f}$ in the direction of the negative gradient, whose components are

$$r_{im} = -\left[\frac{\partial L(y_i, f(x_i))}{\partial f(x_i)}\right]_{f = f_{m-1}}, \qquad i = 1, \dots, n.$$

These **pseudo-residuals** say how each training prediction should change to reduce the loss fastest. But the gradient is defined only at the training cases, and a model must predict elsewhere. Friedman's solution is to fit a regression tree to the pseudo-residuals by least squares, the tree being the member of the base-learner family that points most nearly in the direction of the negative gradient, and to take a step along it. For trees he also chose each leaf's step separately, a line search within each leaf (Friedman, 2001, §4.3). In the form Hastie et al. (2009, Algorithm 10.3) give for trees, the algorithm is:

1. Start from the best constant, $f_0(x) = \arg\min_c \sum_i L(y_i, c)$. Then, for $m = 1$ to $M$, repeat steps 2 to 5.
2. Compute the pseudo-residuals $r_{im}$ at the current model $f_{m-1}$.
3. Fit a regression tree with $J$ leaves to the $r_{im}$, giving leaf regions $R_{1m}, \dots, R_{Jm}$.
4. In each leaf, choose the value $\gamma_{jm} = \arg\min_\gamma \sum_{x_i \in R_{jm}} L(y_i, f_{m-1}(x_i) + \gamma)$.
5. Update $f_m(x) = f_{m-1}(x) + \nu \sum_{j} \gamma_{jm} I(x \in R_{jm})$.

The factor $\nu$ is the **learning rate**, discussed below. Friedman's algorithms take $\nu = 1$ at first, and he introduced the learning rate later in the same paper (§5). The loss enters only through the pseudo-residuals and the leaf values:

- **Squared error**, $L = \frac{1}{2}(y - f)^2$: the pseudo-residual is the ordinary residual $y_i - f_{m-1}(x_i)$, and each leaf's value is the mean residual in it. Gradient boosting fits trees to the residuals of the model so far.
- **Absolute error**, $L = |y - f|$: the pseudo-residual is the sign of the residual, and each leaf's value is the median residual in it, which makes the fit resistant to outliers ([[regression-loss-functions|Loss Functions for Regression]]).
- **Logistic loss** for classification: the pseudo-residual is $y_i - p_i$, the difference between the 0/1 outcome and the current predicted probability. With $f$ the log-odds and $p = 1/(1 + e^{-f})$, the loss is $L = -[y f - \ln(1 + e^{f})]$, and its derivative is $-(y - p)$. The leaf values of step 4 have no closed form in general, and Friedman (2001, §4.5), following Friedman, Hastie and Tibshirani (2000), approximates each by a single Newton–Raphson step. He codes the classes $\pm 1$ and models half the log-odds; in the 0/1 coding with $f$ the full log-odds, which scikit-learn uses, the step is $\gamma_{jm} = \sum r_{im} / \sum p_i (1 - p_i)$ over the cases in the leaf: minus the first derivative of the leaf's loss divided by its second. Worked problem 1 carries this out.

So gradient boosting extends boosting to regression, to robust losses and to probability estimation, with a regression tree as the weak learner throughout (Friedman, 2001; Hastie et al., 2009, Table 10.2). The ranker LambdaMART replaces the exact minimization of step 4 by one Newton step in each leaf, which [[lambdarank-and-lambdamart|LambdaRank and LambdaMART]] derives; the [[learning-to-rank-methods|Learning to Rank Methods]] unit places it among the other methods that learn a ranking from judged results.

## Gradient boosting by hand

[[regression-trees|Regression Trees]] grew a tree by hand on the first eight patients of the diabetes study (Efron, Hastie, Johnstone and Tibshirani, 2004), predicting disease progression from BMI and the serum measurement S5. The same eight patients show gradient boosting with squared error, stumps on either input, and a learning rate of $\nu = 0.5$:

| Patient | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| BMI | 32.1 | 21.6 | 30.5 | 25.3 | 23.0 | 22.6 | 22.0 | 26.2 |
| S5 | 4.8598 | 3.8918 | 4.6728 | 4.8903 | 4.2905 | 4.1897 | 3.9512 | 4.2485 |
| Progression $y$ | 151 | 75 | 141 | 206 | 135 | 97 | 138 | 63 |

**Start.** The best constant under squared error is the mean, $f_0 = 125.75$. The training residual sum of squares (RSS) is 14,885.50.

**Round 1.** The residuals $y_i - 125.75$ are 25.25, −50.75, 15.25, 80.25, 9.25, −28.75, 12.25 and −62.75. The best stump for them is the root split found in [[regression-trees|Regression Trees]], S5 at most 4.2695, which puts patients 2, 6, 7 and 8 on the left with mean residual −32.5 and the other four on the right with mean residual +32.5. Half of each step is added: predictions become $125.75 - 16.25 = 109.5$ on the left and $125.75 + 16.25 = 142$ on the right. The RSS falls to 8,548.00. With $\nu = 1$ the step would be the whole tree, and the RSS would be 6,435.50.

**Round 2.** The new residuals are 9, −34.5, −1, 64, −7, −12.5, 28.5 and −46.5. Patient 4, with residual 64, is now the largest error, and the best stump isolates it: S5 at most 4.87505, with mean residual 64 on the right and −9.1429 for the other seven. Half of each is added, and the RSS falls to 5,037.14.

**Round 3.** The residuals are 13.57, −29.93, 3.57, 32.00, −2.43, −7.93, 33.07 and −41.93. The best stump splits at S5 at most 4.7663, separating patients 1 and 4 (mean residual 22.7857) from the rest (−7.5952). After the update the predictions are 148.82 for patient 1, 185.39 for patient 4, 133.63 for patients 3 and 5, and 101.13 for patients 2, 6, 7 and 8, and the RSS is 3,998.77. scikit-learn's `GradientBoostingRegressor` with the same settings gives the same eight predictions.

{{figure: eight-patients.svg | Gradient boosting on eight diabetes patients (numbered), with stumps and learning rate 0.5. Every stump in the first three rounds splits on S5, so the model is a step function of S5: F₁ after one round (dashed), F₂ (dash-dot), F₃ (solid), starting from the mean, 125.75 (dotted). Each round refines the steps where the residuals are largest.}}

Each round fits the current errors, not the original outcomes, and each takes only half a step. The model creeps toward the data rather than jumping to it. If the rounds continue, it gets there: after 10 rounds the RSS is 1,553.81, after 50 it is 35.79, and after 200 it is 0.0006. As the rounds continue, boosting fits the eight patients as closely as we like, noise included, which is why the number of rounds has to be limited.

## Shrinkage: the learning rate and the number of trees

Friedman (2001, §5) found that scaling each update by a learning rate $0 < \nu \le 1$ improved predictions considerably, more than limiting the number of trees alone. Shrinkage introduces a trade-off: a smaller $\nu$ needs more trees to reach the same fit, so the two must be chosen together. In his simulations smaller values of $\nu$ gave lower test error, with diminishing returns below about 0.125, and required correspondingly more trees. Hastie et al. (2009, §10.12.1) give the practical rule that has followed: set $\nu$ small, below 0.1, and choose the number of trees by early stopping on validation data. The price is computation, since the number of trees, and with it the cost, grows as $\nu$ falls.

The trade-off can be measured on Friedman's (1991) first test problem, used throughout this topic: ten inputs uniform on $[0, 1]$, five of them irrelevant, and

$$y = 10 \sin(\pi x_1 x_2) + 20 (x_3 - 0.5)^2 + 10 x_4 + 5 x_5 + \varepsilon, \qquad \varepsilon \sim N(0, 1).$$

Thirty training sets of 500 cases were drawn (seed 11), and gradient boosting with squared error and trees of depth 3 was run on each with five learning rates. The test error at 2,000 test points, including the noise variance of 1, was recorded after every tree.

| Learning rate $\nu$ | Best number of trees | Test MSE there | Best per run, median (IQR) | Test MSE at the last tree |
|---|---|---|---|---|
| 1 | 8 | 6.334 | 6.125 (5.584 to 6.527) | 7.314 (1,000 trees) |
| 0.5 | 38 | 3.550 | 3.516 (3.358 to 3.730) | 3.619 (1,000) |
| 0.1 | 349 | 2.524 | 2.522 (2.462 to 2.615) | 2.559 (2,000) |
| 0.05 | 919 | 2.526 | 2.520 (2.448 to 2.576) | 2.532 (3,000) |
| 0.01 | 3,467 | 2.522 | 2.518 (2.424 to 2.584) | 2.527 (5,000) |

The second and third columns are read from the median curve over the 30 runs; the fourth gives the median and interquartile range of each run's own best test error. A random forest of 500 trees ($m = 7$) on the same training sets has a median test error of 4.473, and a single fully grown tree 10.442.

{{figure: learning-rate.svg | Gradient boosting on Friedman's problem with trees of depth 3: median test error over 30 training sets against the number of trees, for five learning rates (dots mark the minima). Without shrinkage (ν = 1) the error bottoms out after 8 trees and then rises. Smaller learning rates need more trees but reach lower error, and the curves for ν = 0.1 and below level off at about 2.52, well below a random forest (dotted).}}

The table shows Friedman's pattern. Without shrinkage, boosting overfits after 8 trees, and its best error, 6.334, is worse than the random forest's. Halving the step size gets to 3.550. A learning rate of 0.1 reaches 2.524, and smaller rates reach essentially the same error, 2.52, with 3 and 10 times as many trees. Small learning rates also make the number of trees less critical: at $\nu = 0.01$ the error at 5,000 trees, 2.527, is barely above the minimum. Friedman (2001, §5) observed that the reason shrinkage helps so much was not clear, and noted that shrinking each step is not the same as shrinking the final model, which in his experiments helped only marginally.

The other main setting is the size of the trees. A tree with $d$ splits can involve at most $d$ inputs in each term it adds, so the depth limits the order of interactions the boosted model can represent (James, Witten, Hastie and Tibshirani, 2021, §8.2.3). With stumps, $d = 1$, the model is a sum of functions of one input each, an additive model; [[stacking|Stacking]] shows boosted stumps failing on the interaction in Friedman's problem that depth-3 trees capture. James et al. (2021, §8.2.3) list the three tuning parameters of boosted trees as the number of trees, the learning rate and the number of splits, and note that boosting, unlike bagging and random forests, can overfit if the number of trees is too large, "although this overfitting tends to occur slowly if at all". A further refinement, fitting each tree to a random half of the cases, is described by Hastie et al. (2009, §10.12.2) as both faster and often more accurate.

## Boosting on real data

On the diabetes data, with the 10-fold cross-validation folds of [[multiple-linear-regression|Multiple Linear Regression]] and a learning rate of 0.05, the cross-validated $R^2$ depends on the number of trees and their depth:

| Tree depth | 50 trees | 100 | 200 | 300 | 500 | 1,000 | Best (trees) |
|---|---|---|---|---|---|---|---|
| 1 (stumps) | 0.396 | 0.439 | 0.448 | 0.449 | 0.443 | 0.432 | 0.449 (246) |
| 2 | 0.447 | 0.458 | 0.447 | 0.428 | 0.397 | 0.344 | 0.459 (106) |
| 3 | 0.447 | 0.442 | 0.409 | 0.390 | 0.354 | 0.314 | 0.450 (70) |

Deeper trees reach their best sooner and then overfit faster: with 1,000 trees, depth 3 has fallen to 0.314 while stumps still score 0.432. At their best the three are within 0.01 of each other and within 0.02 of the random forest (0.443; [[random-forests|Random Forests]]), and all fall short of least squares on the ten inputs, 0.484. These data appear close to linear, and with 442 patients the flexible methods tried in this collection find little beyond a linear model. The best values in the table were picked with the test folds in view, so they are optimistic. Choosing the number of trees inside each training fold, by early stopping on a fifth of the fold, gives honest $R^2$ values of 0.424, 0.420 and 0.414 for depths 1, 2 and 3, lower both because the choice is made without the test fold and because each model is fitted to only four fifths of its training fold.

On the breast cancer data (Wolberg, Mangasarian, Street and Street, 1993), with the stratified folds of [[random-forests|Random Forests]], AdaBoost with stumps reaches a cross-validated accuracy of 0.975 with 100 stumps and 0.977 with 500, against 0.961 for a random forest and 0.923 for a single tree, and the same as logistic regression (0.977; [[bagging|Bagging]]). Gradient boosting with trees of depth 2, a learning rate of 0.05 and early stopping reaches 0.960.

## Boosting and bagging compared

| | Bagging | Boosting |
|---|---|---|
| Members fitted | independently, in parallel | in sequence, each depending on the last |
| Data each member sees | a bootstrap sample | all cases, reweighted (AdaBoost) or with residuals as targets (gradient boosting) |
| Typical members | deep trees: low bias, high variance | stumps or small trees: high bias, low variance |
| Combination | plain average or vote | weighted sum |
| Mainly reduces | variance | bias, and also variance (Breiman, 1998) |
| More members | never overfits (error settles) | can overfit, usually slowly |
| Noisy labels | robust | sensitive, especially with the exponential loss |
| Main settings | number of members | number of trees, learning rate, tree size |

The two are often presented as opposites, bagging for variance and boosting for bias, and the diagonal example shows the clearest case, where only boosting can help. The difference is less sharp in practice. Hastie et al. (2009, §10.1) argue that the resemblance between boosting and bagging-style committees is "at best superficial": boosting is a way of fitting an additive model. Nor is boosting only a bias reducer. Breiman (1998), decomposing the test error of classifiers into bias and variance, found that combining versions of an unstable classifier "either through bagging or arcing reduces variance significantly", arcing being his name for AdaBoost-style adaptive resampling. On Friedman's problem with 500 training cases, boosted depth-3 trees beat the random forest by a wide margin, 2.52 against 4.47, and still reach about 2.53 to 2.56 at the last tree for learning rates of 0.1 and below, so the gap does not depend on choosing the number of trees with the test data in view. That is one smooth simulated problem. On the diabetes and breast cancer data above, boosting and the random forest are within 0.02 of each other. A random forest needs little tuning and tolerates noisy labels; a boosted model needs its number of trees, learning rate and tree size chosen, and on Friedman's problem that tuning paid off.

## Worked problems

The problems extend the article's two hand-worked examples, and the article's script checks each number.

**Problem 1 (gradient boosting with the logistic loss on the ten points).** Code the ten points' labels as 1 for $+$ and 0 for $-$. Carry out one round of gradient boosting with the logistic loss, a stump and $\nu = 1$, with the leaf values from Friedman's Newton step, and compare them with the exact leaf minimization of step 4.

*Solution.* Six of the ten labels are 1, so the best constant log-odds is $f_0 = \ln(6/4) = 0.4055$, a probability of $p_0 = 0.6$ for every point. The pseudo-residuals $y_i - p_0$ are $0.4$ for the six positives and $-0.6$ for the four negatives, and the deviance (twice the logistic loss summed over the points) is 13.4602. A least-squares stump on these residuals splits at $x \le 8.5$, the threshold AdaBoost chose in round 1: the left leaf holds points 1 to 8 (six positives, two negatives) and the right leaf points 9 and 10 (both negative).

Each $p_i(1 - p_i)$ is $0.6 \times 0.4 = 0.24$. The left leaf's residuals add to $6 \times 0.4 - 2 \times 0.6 = 1.2$, so its Newton step is $1.2 / (8 \times 0.24) = 0.625$. The right leaf's add to $-1.2$, so its step is $-1.2 / (2 \times 0.24) = -2.5$. The new log-odds are $0.4055 + 0.625 = 1.0305$ on the left and $0.4055 - 2.5 = -2.0945$ on the right, which scikit-learn's `GradientBoostingClassifier` reproduces, and the deviance falls to 9.4689.

The exact leaf values tell a different story in each leaf. On the left, the best constant probability for six positives in eight is 0.75, a log-odds of $\ln 3$, so the exact step is $\ln 3 - \ln 1.5 = \ln 2 = 0.6931$; the Newton step, 0.625, falls a little short. On the right, both points are negative, and the loss keeps falling as the log-odds go to $-\infty$: the exact step does not exist. The Newton step, $-2.5$, is finite because it is taken from the curvature at the starting point. With the exact left value and the right leaf driven toward $-\infty$, the deviance would approach $-2(6 \ln 0.75 + 2 \ln 0.25) = 8.9974$. Friedman's reason for the Newton step is that the exact value has no closed form; this example shows a further benefit, our observation rather than his: the Newton step also avoids giving a leaf that holds one class only an infinite value, which every later round would inherit.

**Problem 2 (when the training error must be zero).** Show that AdaBoost's training error is zero as soon as the product of its normalizers falls below $1/n$, and find when that happens on the ten points.

*Solution.* Each misclassified case, one with $y_i F(x_i) \le 0$, has $e^{-y_i F(x_i)} \ge 1$, so if any case is misclassified the average exponential loss is at least $1/n$. Contrapositively, an average below $1/n$ means no case is misclassified, and the average equals the product of the normalizers, as derived above. On the ten points, $1/n = 0.1$. Continuing AdaBoost past three rounds, the weighted errors stay between 0.1875 and 0.2 for 60 rounds, and the product falls to 0.4922 after round 3, 0.3040 after round 5, 0.1161 after round 9 and 0.0913 after round 10. The bound therefore guarantees zero training error from round 10. The error is in fact zero from round 3: the condition is sufficient, not necessary. The general rate gives a cruder answer. Every weighted error is at most 0.2, so $\gamma \ge 0.3$, each factor is at most $e^{-0.18}$, and $e^{-0.18M} < 0.1$ requires $M > \ln 10 / 0.18 = 12.8$, so 13 rounds.

**Problem 3 (gradient boosting with absolute error on the eight patients).** Repeat the first round of the eight-patient example with the absolute-error loss: start from the best constant, fit a stump to the pseudo-residuals, set each leaf to the minimizing value of step 4, and take half a step.

*Solution.* The best constant under absolute error is the median. The eight outcomes in order are 63, 75, 97, 135, 138, 141, 151 and 206, so $f_0 = (135 + 138)/2 = 136.5$, with a sum of absolute errors of 266. The pseudo-residuals are the signs of $y_i - 136.5$: $+1$ for patients 1, 3, 4 and 7, and $-1$ for the others. The least-squares stump on these signs splits at S5 at most 4.48165, with patients 2, 5, 6, 7 and 8 on the left and 1, 3 and 4 on the right; only patient 7 is on the side of the other sign. Step 4 sets each leaf to the median of the residuals $y_i - f_0$ in it. On the left these are $-61.5$, $-1.5$, $-39.5$, $1.5$ and $-73.5$, with median $-39.5$; on the right $14.5$, $4.5$ and $69.5$, with median $14.5$. Half of each is added: predictions of 116.75 on the left and 143.75 on the right, which scikit-learn's `GradientBoostingRegressor(loss='absolute_error')` reproduces. The sum of absolute errors falls from 266 to 227.

Two things differ from the squared-error round. The stump is chosen by the signs alone, so patient 4's large residual, 69.5, counts no more than patient 3's, 4.5. It splits at S5 at most 4.48165 rather than at 4.2695, the split of round 1 under squared error, and so puts patient 5, whose outcome lies just below the median, on the left. And the leaf values are medians, so the right leaf moves by 14.5 rather than by the mean residual, 29.5. This is the resistance to outliers that [[regression-loss-functions|Loss Functions for Regression]] describes, at work inside one round.

## Open questions

- **Does the logistic loss remove the label-noise degradation?** On the 20 diagonal training sets with 20% of labels flipped, AdaBoost's median test error climbs from 0.146 at 69 rounds (interquartile range over the sets 0.123 to 0.173) to 0.199 at 1,000 (0.179 to 0.220); with clean labels it is 0.054 (0.049 to 0.061) at 1,000. Running gradient boosting with the logistic loss and stumps on the same 20 sets (seed 9), with and without shrinkage, would test Hastie et al.'s (2009, §10.6) argument that the deviance is far more robust there.
- **Do the margins grow while the test error rises?** Schapire et al. (1998) link boosting's resistance to overfitting to its training margins. Recording the distribution of normalized margins $y_i F(x_i) / \sum_m \beta_m$ on the diagonal data at each round, beside the test error that rises after round 95, would show whether this example fits their explanation or is an exception to it.
- **Why does incremental shrinkage help so much?** Friedman (2001, §5) wrote that decreasing the learning rate "clearly improves performance, usually dramatically", that shrinking the final model instead "provides at best marginal improvement", and that "the mystery underlying the success of incremental shrinkage is currently under investigation". Comparing the two on Friedman's problem, with the 30 seeded training sets of this article, and recording how the fitted trees differ, is a concrete start.
- **How much do the honest diabetes scores vary?** The early-stopped $R^2$ values (0.424, 0.420 and 0.414) come from one set of folds. Repeating with 30 seeded fold assignments and reporting the median and interquartile range would show whether depth makes any reliable difference on these data.

## Where it leads

Boosting builds a strong model from weak ones by fitting them in sequence, each to the current errors: AdaBoost by reweighting the cases under the exponential loss, gradient boosting by fitting trees to the negative gradient of any differentiable loss. Shrinkage and the number of trees control its overfitting, and on Friedman's problem it beat the random forest by a wide margin. The next article, [[stacking|Stacking]], combines models of different kinds, and establishes why the combining model must be fitted to predictions made on data the base models did not see.

## In Python

```python
import numpy as np
from sklearn.ensemble import AdaBoostClassifier, GradientBoostingRegressor
from sklearn.tree import DecisionTreeClassifier

# AdaBoost with stumps (the default base model)
ada = AdaBoostClassifier(DecisionTreeClassifier(max_depth=1), n_estimators=400, random_state=0)

# Gradient boosting on Friedman's problem
rng = np.random.default_rng(11)
X = rng.random((500, 10))
y = (10 * np.sin(np.pi * X[:, 0] * X[:, 1]) + 20 * (X[:, 2] - 0.5) ** 2
     + 10 * X[:, 3] + 5 * X[:, 4] + rng.normal(0, 1, 500))
gb = GradientBoostingRegressor(n_estimators=3000, learning_rate=0.05, max_depth=3,
                               n_iter_no_change=20, validation_fraction=0.2, random_state=0)
gb.fit(X, y)
print(gb.n_estimators_)          # number of trees kept by early stopping
```

`AdaBoostClassifier` implements the algorithm above for two or more classes (the multiclass extension is called SAMME); with two classes its stored coefficients (`estimator_weights_`) are $2\beta_m$, the form of Hastie et al.'s Algorithm 10.1, which gives the same classifier; its default base model is a stump, and its `learning_rate` multiplies each coefficient, as $\nu$ does in gradient boosting. Older tutorials show `algorithm="SAMME.R"`, a variant using class probabilities. It has been removed: scikit-learn 1.6 deprecated the `algorithm` argument itself, since only SAMME remained, and the 1.9.1 documentation no longer lists it. (The classes and defaults in this section were checked against scikit-learn 1.6.1, which runs the article's script, and the 1.9.1 documentation, November 2026.) `GradientBoostingRegressor` and `GradientBoostingClassifier` implement gradient boosting with `loss` (squared error by default for regression, the logistic loss for classification), `learning_rate` (default 0.1), `n_estimators` (default 100), `max_depth` (default 3) and `subsample` for fitting each tree to a random fraction of the cases. Setting `n_iter_no_change` holds out `validation_fraction` of the training data and stops adding trees when the validation loss stops improving, and `staged_predict` returns the predictions after each tree, which is how the curves in this article were drawn. For large datasets, `HistGradientBoostingRegressor` and `HistGradientBoostingClassifier` bin the inputs first and are much faster; the scikit-learn documentation describes them as inspired by LightGBM. The numbers in this article are computed by `tools/experiments/data-science/boosting.py` in the site's repository.

## References

- Breiman, L. (1998). Arcing classifiers (with discussion). *The Annals of Statistics*, 26(3), 801–849. Checked at the abstract.
- Efron, B., Hastie, T., Johnstone, I., and Tibshirani, R. (2004). Least angle regression. *The Annals of Statistics*, 32(2), 407–499.
- Freund, Y., and Schapire, R. E. (1997). A decision-theoretic generalization of on-line learning and an application to boosting. *Journal of Computer and System Sciences*, 55(1), 119–139. Section and theorem numbers and quotations follow the authors' preprint of December 19, 1996.
- Friedman, J. H. (1991). Multivariate adaptive regression splines. *The Annals of Statistics*, 19(1), 1–67.
- Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. *The Annals of Statistics*, 29(5), 1189–1232. The 1999 IMS Reitz Lecture; section numbers and quotations follow the author's revision of April 19, 2001.
- Friedman, J., Hastie, T., and Tibshirani, R. (2000). Additive logistic regression: A statistical view of boosting (with discussion). *The Annals of Statistics*, 28(2), 337–407.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer.
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer.
- Koltchinskii, V., and Panchenko, D. (2002). Empirical margin distributions and bounding the generalization error of combined classifiers. *The Annals of Statistics*, 30(1), 1–50.
- Schapire, R. E., Freund, Y., Bartlett, P., and Lee, W. S. (1998). Boosting the margin: A new explanation for the effectiveness of voting methods. *The Annals of Statistics*, 26(5), 1651–1686.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
