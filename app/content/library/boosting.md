---
title: Boosting
summary: Weak models fitted in sequence, each to data reweighted toward the current errors, and added with weights. A diagonal boundary that bagged stumps cannot draw and boosted stumps can; AdaBoost worked by hand on ten points, derived as forward stagewise fitting under the exponential loss, with what its score estimates and its training-error bound; overfitting, margins and flipped labels; gradient boosting as descent in function space, worked on eight diabetes patients; the learning rate and the number of trees on Friedman's simulated problem; the diabetes and breast cancer data; boosting against bagging. Worked problems on the logistic and absolute-error losses and on when the bound forces zero training error.
tags: data science, boosting, AdaBoost, gradient boosting, exponential loss, shrinkage, ensembles, decision trees
parent: ensemble-techniques
---

Boosting fits weak models in sequence, each aimed at the current errors, and adds them with weights. AdaBoost (Freund and Schapire, 1997) is forward stagewise fitting of an additive model under the exponential loss: its score estimates half the log-odds, and its training error is bounded by a product of per-round factors that falls exponentially while every round beats chance by a fixed margin. Gradient boosting (Friedman, 2001) fits each tree to the negative gradient of any differentiable loss. On a diagonal boundary (one training set), 400 boosted stumps misclassified 0.0416 of 10,000 test points and 400 bagged stumps 0.2467. On Friedman's simulated problem (30 training sets of 500), boosted depth-3 trees (learning rate 0.1, 2,000 trees) had a median test MSE of 2.559 and a random forest 4.473, lower in all 30 sets. Limits: simulated problems and two small datasets; with 20% of training labels flipped, AdaBoost's median test error rose from 0.146 at 69 rounds to 0.199 at 1,000; on the diabetes data boosted stumps with early stopping fell short of least squares.

Two hundred points are scattered on the unit square and labeled by which side of the diagonal $x_1 + x_2 = 1$ they fall on, an example modeled on one of Hastie, Tibshirani and Friedman (2009, §8.7, Fig. 8.12). A decision stump, a tree with a single split, can draw only a horizontal or a vertical line. The best one here splits at $x_2 = 0.587$, a horizontal line a little above the middle of the square, and misclassifies 2,585 of 10,000 new points. Averaging 400 stumps fitted to bootstrap samples, as [[bagging|Bagging]] does, gives 2,467 errors, and a combination of 400 stumps fitted in sequence gives 416.

**Boosting** is that sequential combination. It fits weak models one after another, each to a version of the training data that gives more weight to the cases the models so far get wrong, and adds them with weights. AdaBoost, the algorithm of Freund and Schapire (1997), does this with stumps on the diagonal and builds a staircase that follows the boundary. Boosting matters because it builds a flexible model out of one that is wrong in a systematic way, which averaging cannot do: [[bagging|Bagging]] derives that averaging removes variance and keeps bias, and the diagonal shows the difference.

This page assumes [[bagging|Bagging]] and the vote and weighted vote of [[introduction-to-ensemble-models|Introduction to Ensemble Models]], regression trees from [[regression-trees|Regression Trees]], the margin and the exponential and logistic losses from [[classification-loss-functions|Loss Functions for Classification]], the absolute-error loss from [[regression-loss-functions|Loss Functions for Regression]], and [[cross-validation|Cross-Validation]]. It is the site's home of AdaBoost, forward stagewise additive modeling, gradient boosting and shrinkage. It follows Freund and Schapire (1997, §4), Hastie, Tibshirani and Friedman (2009, Chapter 10), Friedman (2001, §§3 to 5) and James, Witten, Hastie and Tibshirani (2021, §8.2.3).

## A boundary that averaged stumps cannot draw

On the diagonal data, one stump, 400 bagged stumps and AdaBoost with 400 stumps were fitted to the same 200 training points (seed 742) and tested on the same 10,000 new points.

{{figure: diagonal-boundary.svg | 200 training points labeled by the diagonal (dashed). Left: one decision stump. Middle: the vote of 400 stumps fitted to bootstrap samples, almost the same horizontal line. Right: AdaBoost with 400 stumps, a staircase that follows the diagonal. Test error on 10,000 new points in parentheses. After Hastie et al. (2009), Fig. 8.12.}}

The single stump's test error is 0.2585 and the bagged stumps' 0.2467. The difference is small but not noise in the test set: on the same 10,000 points the bagged vote was right where the single stump was wrong 144 times, and wrong where it was right 26 times (exact McNemar test, the test point as the unit, Holm-adjusted $p < 0.001$ in the family of nine tests listed at the end of the comparison of boosting and bagging). That test holds the one training set and the one set of bootstrap samples fixed, so it says nothing about other training sets or other bootstrap draws. The vote stays close to a horizontal line because its members mostly agree: 356 of the 400 bootstrap stumps split on $x_2$, at thresholds with median 0.563, and 44 on $x_1$. Hastie et al. (2009, §8.7, p. 286) give the mechanism for their version of the example (100 points, 50 bootstrap samples): the single split falls near the middle of the range and contributes little away from the center, and bagging only estimates the class probabilities of that one rule, which "doesn't help in this and many other examples where a greater enlargement of the model class is needed." In the terms of [[bias-variance-tradeoff|The Bias-Variance Tradeoff]], the site reads the stump's error here as mostly bias, which averaging keeps; bias and variance were not computed for this example.

AdaBoost's 400 stumps reach a test error of 0.0416. It was right where the bagged vote was wrong at 2,243 test points and wrong where the vote was right at 192 (exact McNemar test, Holm-adjusted $p < 0.001$). Hastie et al. (2009, §8.7, Fig. 8.12) report test errors of 0.166 for bagging and 0.065 for boosting on their version. A sum of axis-aligned steps can approximate a diagonal line if the steps are placed where the current sum is wrong, and placing them there is what the sequence does.

## From weak learners to a strong one

Boosting began as a question in computational learning theory. A **weak learner** is a method guaranteed only to do slightly better than random guessing, on whatever distribution over the training cases it is given; a strong learner can reach any desired accuracy. Freund and Schapire (1997, §4) recount the sequence. Schapire had shown that any weak learning algorithm "can be efficiently transformed or 'boosted' into a strong learning algorithm"; Freund then gave the boost-by-majority algorithm, "considerably more efficient than Schapire's". Both call the weak learner repeatedly, each time on a different distribution over the cases that raises the probability of the harder ones, and combine the results. Boost-by-majority had what Freund and Schapire call an important practical deficiency: it needed to know in advance how much better than chance the weak learner would be, a bias that is usually unknown and varies from one distribution to the next, and it could not take advantage of rounds in which the weak learner did much better than that worst case. Their new algorithm measures each round's error and sets its parameters from it. They called it **AdaBoost** "because, unlike previous algorithms, it adjusts adaptively to the errors of the weak hypotheses" (§4.1).

The same paper records an observation that Schapire et al. (1998) later set out to explain. Freund and Schapire (1997, §4.3) report that initial experiments "indicate that AdaBoost tends not to over-fit; on many problems, even after hundreds of rounds of boosting, the generalization error continues to drop, or at least does not increase." The section on overfitting below takes up what became of that observation.

## The AdaBoost algorithm

AdaBoost keeps a weight on each training case and refits the weak learner to the reweighted data each round. Code the two classes as $y = +1$ and $y = -1$. AdaBoost starts each of the $n$ training cases at weight $w_i = 1/n$ and repeats, for $m = 1, 2, \dots, M$:

1. Fit a classifier $G_m(x)$, with values $\pm 1$, to the training data using the weights $w_i$.
2. Compute its weighted error rate, $\text{err}_m = \sum_i w_i\, I(y_i \ne G_m(x_i)) \big/ \sum_i w_i$.
3. Compute its coefficient, $\beta_m = \frac{1}{2} \ln\bigl[(1 - \text{err}_m)/\text{err}_m\bigr]$.
4. Multiply the weight of each misclassified case by $e^{\beta_m}$ and of each correctly classified case by $e^{-\beta_m}$, then divide all weights by their sum.

The final classifier is the sign of the weighted sum $F(x) = \sum_{m=1}^{M} \beta_m G_m(x)$. A classifier with error rate near 0 gets a large coefficient, one with error near one half a coefficient near 0, and the weights shift toward the cases the latest classifier missed. This is the form derived from a loss function below. Freund and Schapire (1997, §4.1, Fig. 2) state it differently, multiplying the weights of correctly classified cases by $\text{err}_m / (1 - \text{err}_m)$ and leaving the others alone, and Hastie et al. (2009, §10.1, Algorithm 10.1) use the coefficient $2\beta_m$; both give the same weights after normalization and the same classifier. After normalization, step 4 multiplies each misclassified weight by $1/(2\,\text{err}_m)$ and each correctly classified weight by $1/(2(1 - \text{err}_m))$, a form derived in the section on stagewise fitting.

The weak learner has to accept weights. A decision tree does, by using weighted counts in its split criterion. A method that cannot use weights can be given a sample drawn from the training cases according to the weights instead (Freund and Schapire, 1997, §4.1, footnote 1).

## AdaBoost by hand on ten points

Ten points lie on a line at $x = 1, 2, \dots, 10$, with labels $+ + + - - + + + - -$. No single threshold separates them: the classes alternate in four runs. The weak learner is a stump that chooses a threshold $t$ and predicts one class for $x \le t$ and the other for $x > t$, whichever choice has the smallest weighted error. This constructed example has no data behind it; the article's script computes its numbers, rounded here to four decimal places, and in each round below exactly one stump attains the smallest weighted error.

**Round 1.** All weights are 0.1. The best stump predicts $+$ for $x \le 8.5$ and $-$ above. It misclassifies points 4 and 5, so $\text{err}_1 = 0.2$ and $\beta_1 = \frac{1}{2}\ln(0.8/0.2) = \frac{1}{2}\ln 4 = 0.6931$. The two misclassified weights are multiplied by $e^{0.6931} = 2$ and the other eight by $e^{-0.6931} = 0.5$, giving 0.2 and 0.05; these add to $2 \times 0.2 + 8 \times 0.05 = 0.8$, and dividing by 0.8 gives new weights of 0.25 for points 4 and 5 and 0.0625 for the rest. Points 4 and 5 now carry half the total weight.

**Round 2.** On the new weights, the best stump predicts $+$ for $x \le 3.5$ and $-$ above. It gets 4 and 5 right and misclassifies points 6, 7 and 8, whose weights add to $3 \times 0.0625 = 0.1875$, so $\text{err}_2 = 0.1875$ and $\beta_2 = 0.7332$. After reweighting, points 1 to 3, 9 and 10 have weight 0.0385, points 4 and 5 have 0.1538, and points 6 to 8 have 0.1667.

**Round 3.** The best stump now predicts $-$ for $x \le 5.5$ and $+$ above. It misclassifies points 1, 2, 3, 9 and 10, with total weight $5 \times 0.0385 = 0.1923$, so $\beta_3 = 0.7175$.

{{figure: adaboost-by-hand.svg | AdaBoost on ten points (circles +1, squares −1), three rounds of stumps. In each round the marker area shows the case weight (printed below it) and the dashed line the stump's threshold, with the class it predicts on each side. Each stump concentrates on the cases the previous ones got wrong. Bottom: the combined score F(x) = 0.6931 G₁ + 0.7332 G₂ + 0.7175 G₃, whose sign classifies all ten points correctly.}}

The combined score after three rounds, $F(x) = 0.6931\,G_1(x) + 0.7332\,G_2(x) + 0.7175\,G_3(x)$, takes four values:

| Points | $G_1$ | $G_2$ | $G_3$ | $F(x)$ | Label |
|---|---|---|---|---|---|
| 1, 2, 3 | + | + | − | 0.7088 | + |
| 4, 5 | + | − | − | −0.7576 | − |
| 6, 7, 8 | + | − | + | 0.6775 | + |
| 9, 10 | − | − | + | −0.7088 | − |

Its sign is right for all ten points, although each stump alone gets at least two wrong. Two details in the trace matter later. After round 2 the combined classifier is worse than after round 1: $F = 0.6931 - 0.7332 = -0.0400$ for points 6 to 8, which flips them to the wrong side, and the training error rises from 0.2 to 0.3. AdaBoost does not promise that each round lowers the training error; here the third stump repairs the damage, and the quantity that does fall every round, the average exponential loss, appears in the section on the training-error bound. And after every reweighting, the stump just fitted has a weighted error of exactly one half on the new weights: after round 1, points 4 and 5 carry 0.5 of the weight. Freund and Schapire (1997, §4.1, footnote 2) note the property for classifiers with two values: the update "exactly removes the advantage of the last hypothesis", so the next round cannot usefully repeat the last stump.

## AdaBoost as stagewise fitting of an additive model

AdaBoost was designed from learning theory, but Hastie et al. (2009, §10.4) show that it also follows from a statistical recipe, and the recipe explains each of its steps. The final score $F(x) = \sum_m \beta_m G_m(x)$ is an **additive model**: a sum of simple functions with coefficients. Fitting all the terms at once to minimize a loss over the training data is hard. **Forward stagewise additive modeling** (Hastie et al., 2009, §10.3 and Algorithm 10.2) adds one term at a time and never revisits earlier terms: starting from $f_0(x) = 0$, at step $m$ choose the coefficient $\beta$ and the function $G$ to minimize

$$\sum_{i=1}^{n} L\bigl(y_i,\, f_{m-1}(x_i) + \beta\, G(x_i)\bigr),$$

and set $f_m(x) = f_{m-1}(x) + \beta_m G_m(x)$. Friedman (2001, §3) distinguishes this from stepwise methods, which readjust the terms already entered when a new one is added. AdaBoost is this recipe with the **exponential loss**

$$L(y, f) = e^{-y f}.$$

The product $y f$ is the **margin** of [[classification-loss-functions|Loss Functions for Classification]]: positive when the sign of $f$ is right, negative when it is wrong. The exponential loss is small for large positive margins and grows exponentially for negative ones. The derivation below shows that minimizing it one term at a time produces, in order, AdaBoost's weights, its choice of classifier, its coefficient and its reweighting.

**The weights appear.** With the exponential loss, the criterion at step $m$ is

$$\sum_{i} e^{-y_i (f_{m-1}(x_i) + \beta G(x_i))} = \sum_{i} w_i^{(m)} e^{-\beta y_i G(x_i)}, \qquad w_i^{(m)} = e^{-y_i f_{m-1}(x_i)}.$$

The factor $w_i^{(m)}$ depends only on the model so far, not on $\beta$ or $G$, so it acts as a weight on case $i$ (Hastie et al., 2009, eq. 10.9). It is large for cases the current model gets wrong by a wide margin. The weights are not a device added to the method: they are what the loss looks like from the current fit.

**The classifier minimizes the weighted error.** For a classifier with values $\pm 1$, $y_i G(x_i)$ is $+1$ when $G$ is right and $-1$ when it is wrong. Splitting the sum into the two groups, and writing $W = \sum_i w_i^{(m)}$ and $\text{err}$ for the weighted error rate of $G$,

$$\sum_i w_i^{(m)} e^{-\beta y_i G(x_i)} = e^{-\beta} \sum_{y_i = G(x_i)} w_i^{(m)} + e^{\beta} \sum_{y_i \ne G(x_i)} w_i^{(m)} = W \bigl[ e^{-\beta} (1 - \text{err}) + e^{\beta}\, \text{err} \bigr].$$

For any $\beta > 0$, this is $W\bigl[e^{-\beta} + (e^{\beta} - e^{-\beta})\,\text{err}\bigr]$, increasing in err, so the best $G$ is the one with the smallest weighted error: step 1 of AdaBoost (Hastie et al., 2009, eqs. 10.10 and 10.11).

**The coefficient.** Setting the derivative with respect to $\beta$ to zero, $-e^{-\beta}(1 - \text{err}) + e^{\beta}\,\text{err} = 0$, so $e^{2\beta} = (1 - \text{err})/\text{err}$ and

$$\beta_m = \frac{1}{2} \ln \frac{1 - \text{err}_m}{\text{err}_m},$$

step 3 (Hastie et al., 2009, eq. 10.12). It is positive whenever the classifier beats chance, $\text{err}_m < 1/2$. It is half the log-odds that the classifier is right on the weighted data: the weight that [[introduction-to-ensemble-models|Introduction to Ensemble Models]] gives a voter of known accuracy, halved, and halving every weight changes no vote.

**The reweighting.** The next step's weights are $w_i^{(m+1)} = e^{-y_i f_m(x_i)} = w_i^{(m)} e^{-\beta_m y_i G_m(x_i)}$: multiplied by $e^{\beta_m}$ for misclassified cases and $e^{-\beta_m}$ for the others, step 4. Only the relative weights matter, so the weights can be normalized to sum to 1 at each step. With normalized weights the sum after the update is

$$Z_m = e^{\beta_m}\, \text{err}_m + e^{-\beta_m} (1 - \text{err}_m) = 2\sqrt{\text{err}_m (1 - \text{err}_m)},$$

since $e^{\beta_m} = \sqrt{(1 - \text{err}_m)/\text{err}_m}$. Dividing by $Z_m$ gives each misclassified case its old weight times $1/(2\,\text{err}_m)$ and each correctly classified case its old weight times $1/(2(1 - \text{err}_m))$. The misclassified cases then hold $\text{err}_m / (2\,\text{err}_m) = 1/2$ of the total weight, which is why the last classifier always has weighted error one half. In round 1 of the ten points, $Z_1 = 2\sqrt{0.2 \times 0.8} = 0.8$, the sum computed there.

Hastie et al. (2009, §10.5) note that this equivalence "was only discovered five years after" AdaBoost's inception; their bibliographic notes to Chapter 10 credit Friedman, Hastie and Tibshirani (2000) with analyzing AdaBoost statistically, deriving the exponential criterion and showing that it estimates the log-odds. In their abstract, Friedman, Hastie and Tibshirani (2000) describe boosting as "an approximation to additive modeling on the logistic scale" and develop "more direct approximations"; Friedman (2001, §4.6) refers to their K-class LogitBoost procedure. The equivalence turns AdaBoost from a reweighting scheme into a greedy fit of an additive model to one particular loss, and a loss can be replaced.

## What AdaBoost's score estimates

AdaBoost's score estimates half the log-odds of the class, because that is what minimizes the expected exponential loss. Over all functions $f$, the expected exponential loss given $x$ is minimized by

$$f^*(x) = \frac{1}{2} \ln \frac{\Pr(y = 1 \mid x)}{\Pr(y = -1 \mid x)}$$

(Hastie et al., 2009, §10.5, eq. 10.16). The proof takes one line. Write $P = \Pr(y = 1 \mid x)$. The expected loss at $x$ is $P e^{-f} + (1 - P) e^{f}$, a convex function of $f$ whose derivative $-P e^{-f} + (1 - P) e^{f}$ vanishes when $e^{2f} = P/(1 - P)$, which is $f^*$. So the score of a boosted model, to the extent that it minimizes the expected loss, estimates half the log-odds that a case belongs to class $+1$, and $\Pr(y = 1 \mid x)$ can be estimated as $1/(1 + e^{-2F(x)})$ (Hastie et al., 2009, eq. 10.17). The logistic loss of [[logistic-regression|Logistic Regression]] has the same minimizer up to the factor of one half (Hastie et al., 2009, §10.5), and [[classification-loss-functions|Loss Functions for Classification]] compares the minimizers of the margin losses. The result concerns the minimizer over all functions; a model fitted to finite data with a limited number of stumps estimates it with error, and how well AdaBoost's probabilities are calibrated was not measured here.

## The training-error bound

AdaBoost's training error is bounded by its average exponential loss, and that loss is exactly the product of the per-round normalizers $Z_m$. Count a case as misclassified when its margin $y_i F(x_i)$ is negative or zero (a score of exactly 0 is a tie, which the sign rule does not resolve); then $e^{-y_i F(x_i)} \ge 1$, and when it is classified correctly, $e^{-y_i F(x_i)} > 0$. So the training error is at most the average exponential loss. To see that this loss is the product of the normalizers, write $w_i^{(m)}$ for the normalized weights, starting from $w_i^{(1)} = 1/n$. The update is $w_i^{(m+1)} = w_i^{(m)} e^{-\beta_m y_i G_m(x_i)} / Z_m$, and chaining it over $M$ rounds gives

$$w_i^{(M+1)} = \frac{1}{n} \cdot \frac{e^{-y_i \sum_m \beta_m G_m(x_i)}}{\prod_m Z_m} = \frac{e^{-y_i F(x_i)}}{n \prod_m Z_m}.$$

The new weights add up to 1, so summing over $i$ gives $\frac{1}{n}\sum_i e^{-y_i F(x_i)} = \prod_m Z_m$. Hence

$$\frac{1}{n}\sum_{i=1}^{n} I\bigl(y_i F(x_i) \le 0\bigr) \;\le\; \frac{1}{n}\sum_{i=1}^{n} e^{-y_i F(x_i)} \;=\; \prod_{m=1}^{M} 2\sqrt{\text{err}_m (1 - \text{err}_m)},$$

the bound of Freund and Schapire (1997, §4.2, Theorem 6), who state it as $2^M \prod_m \sqrt{\text{err}_m (1 - \text{err}_m)}$ and prove it by a different route. In words: the fraction of training cases misclassified after $M$ rounds is at most a product of one factor per round, and each factor is below 1 whenever that round beats chance. Each factor is also the smallest value over $\beta$ of the step-$m$ criterion on normalized weights, so the average exponential loss falls in every round with $\text{err}_m < 1/2$, even when the training error rises, as it did in round 2 of the ten points.

**The rate.** If every round's classifier beats chance by some margin $\gamma$, with $\text{err}_m \le 1/2 - \gamma$, each factor is at most $2\sqrt{(1/2 - \gamma)(1/2 + \gamma)} = \sqrt{1 - 4\gamma^2}$, because $e(1 - e)$ increases on $[0, 1/2]$. Since $1 + u \le e^{u}$ for every real $u$, $1 - 4\gamma^2 \le e^{-4\gamma^2}$, so each factor is at most $e^{-2\gamma^2}$, and the training error falls at least as fast as $e^{-2M\gamma^2}$ (Freund and Schapire, 1997, §4.2, eqs. 21 and 22). On the ten points the factors are 0.8, 0.7806 and 0.7882, and the average exponential loss after three rounds is their product, 0.4922, which the training error, 0, respects.

**Check on the diagonal data.** The script computed the average exponential loss and the product of the normalizers at every one of 400 rounds; they agree to rounding error at every round, and the training error is never above them.

| Stumps | 1 | 5 | 10 | 20 | 50 | 100 | 200 | 400 |
|---|---|---|---|---|---|---|---|---|
| Training error | 0.215 | 0.145 | 0.050 | 0.020 | 0.005 | 0 | 0 | 0 |
| Exponential loss | 0.8216 | 0.4455 | 0.3376 | 0.2226 | 0.1141 | 0.0598 | 0.0280 | 0.0086 |
| Test error | 0.2585 | 0.1512 | 0.0729 | 0.0449 | 0.0345 | 0.0301 | 0.0390 | 0.0416 |

The training error first reaches 0 at round 53, is positive again in 8 later rounds, the last of them round 80, and stays at 0 after that. The exponential loss keeps falling after the training error is 0, which, since every margin is then positive, means that the margins of correctly classified cases are still being pushed up. Hastie et al. (2009, §10.4, Fig. 10.3) show the same pattern with stumps on a simulated problem, where the training error reaches zero at about 250 iterations and the exponential loss keeps decreasing.

{{figure: adaboost-training.svg | Left: AdaBoost with stumps on the diagonal data. The average exponential loss (which equals Freund and Schapire's bound) falls steadily; the training error (dashed) falls below it and reaches zero; the test error is lowest at rounds 95 and 97. Right: median test error over 20 training sets, with clean labels and with 20% of the training labels flipped. With mislabeled data the test error rises steadily as rounds are added.}}

The bound concerns the training data only. It says nothing about the test error, which on the diagonal data stopped falling long before the exponential loss did.

## How boosting overfits: rounds, margins and flipped labels

Boosting can overfit, slowly on clean data and steadily on data with wrong labels. On the diagonal data the test error is lowest, 0.0290, at round 95 (and again at round 97), and rises to 0.0416 by round 400 as the staircase starts to bend around individual training points. The rise, 0.0126, is less than 6% of the fall over the first 50 rounds, 0.224 (from 0.2585 to 0.0345). These are measurements on one training set, and the rounds of one run are not independent, so the shape of the curve after round 95 is a description, not a tested trend.

**Example (the misreading that boosting does not overfit).** A reader who knows Freund and Schapire's early report, quoted in the section on weak learners, or the margin theory below, might expect AdaBoost's test error never to rise as rounds are added. On the diagonal data it rose from 0.0290 to 0.0416, and with mislabeled training data, below, it rose much more. James et al. (2021, §8.2.3, p. 347) put the practical position: unlike bagging and random forests, boosting "can overfit if B is too large, although this overfitting tends to occur slowly if at all", $B$ being the number of trees, and they choose it by cross-validation. Freund and Schapire (1997, §4.3) themselves discuss choosing the number of rounds on a validation set.

**The margin explanation.** Schapire, Freund, Bartlett and Lee (1998, abstract) call the pattern Freund and Schapire had reported "one of the surprising recurring phenomena observed in experiments with boosting": test error that "usually does not increase" as the combined classifier grows, and "often is observed to decrease even after the training error reaches zero." They relate it to the distribution of the training **margins**, for AdaBoost the normalized margins $y_i F(x_i) / \sum_m \beta_m$, bound the test error in terms of that distribution, and show "theoretically and experimentally that boosting is especially effective at increasing the margins of the training examples." They state that their bounds, although "too loose to give practical quantitative predictions", "do give a qualitative explanation of the shape of the observed learning curves" (§1). Hastie et al. (2009, Chapter 10, bibliographic notes) judge the bounds associated with boosting in general "too loose to be of practical importance." [[rademacher-complexity|Rademacher Complexity]] proves a margin bound for linear classifiers and describes later bounds of the same kind for combined classifiers. On the diagonal data the test error rises after round 95; whether the normalized margins keep growing there was not measured, so this example has not been checked against the margin account.

**Mislabeled data.** Twenty training sets of 200 points (seed 9) were each boosted twice, once with clean labels and once with 20% of the labels flipped, and tested against clean labels on the same 10,000 test points. Twenty is fewer than the 30 runs used for Friedman's problem below. With clean labels the median test error over the 20 sets levels off: 0.0532 at 50 rounds and 0.0536 at 1,000 (interquartile range over the sets 0.0491 to 0.06055; a median or quartile of 20 error counts can fall on half a test point, and such values are given to five places). With flipped labels the median is lowest, 0.1460, at 69 rounds (interquartile range 0.1233 to 0.1732) and then climbs, to 0.19905 at 1,000 (0.1791 to 0.21955). The rise from round 69 to round 1,000 averaged 0.0470 and was positive in 17 of the 20 sets (paired $t$-test, the training set as the unit, Holm-adjusted $p < 0.001$); round 69 was chosen as the minimum of the median curve after seeing it, which favors finding a rise.

The exponential loss offers an explanation of why flipped labels hurt AdaBoost; it is Hastie et al.'s argument, and the experiment here does not isolate it. A mislabeled point sits on the wrong side of the true boundary, so a good classifier gives it a large negative margin, and its weight $e^{-y_i F(x_i)}$ grows exponentially in that margin; later stumps are increasingly spent on the flipped labels. Hastie et al. (2009, §10.6, pp. 347–348) argue that the exponential criterion "concentrates much more influence on observations with large negative margins" than the binomial deviance, the logistic loss, which spreads the influence more evenly and is therefore "far more robust in noisy settings where the Bayes error rate is not close to zero, and especially in situations where there is misspecification of the class labels in the training data"; they add that AdaBoost's performance "has been empirically observed to dramatically degrade in such situations." Gradient boosting with the logistic loss was not run on these 20 training sets, so whether it removes the rise here was not measured. With data like these, the number of rounds is a setting to choose on validation data or by [[cross-validation|Cross-Validation]].

## Gradient boosting: descent in function space

Forward stagewise fitting works with any loss, but only the exponential loss gives a step as simple as AdaBoost's, and the squared and absolute errors of regression have no weighted-error step at all. Friedman (2001, §§2 and 3) found a general method by viewing the fitting as numerical optimization. Think of the model's predictions at the $n$ training cases, $\mathbf{f} = (f(x_1), \dots, f(x_n))$, as the parameters to be optimized, and the training loss $\sum_i L(y_i, f(x_i))$ as the function to minimize. **Steepest descent** would move $\mathbf{f}$ in the direction of the negative gradient, whose components are

$$r_{im} = -\left[\frac{\partial L(y_i, f(x_i))}{\partial f(x_i)}\right]_{f = f_{m-1}}, \qquad i = 1, \dots, n.$$

These **pseudo-residuals** say how each training prediction should change to reduce the loss fastest. But the gradient is defined only at the training cases, and a model must predict elsewhere. Friedman's solution is to fit a member of the base-learner family to the pseudo-residuals by least squares, the member most nearly parallel to the negative gradient (§3, eq. 11), and to take a step along it. For regression trees he went further and chose each leaf's step separately, the best constant update in each leaf under the loss (§4.3, eq. 18). In the form Hastie et al. (2009, §10.10, Algorithm 10.3) give for trees, the algorithm is:

1. Start from the best constant, $f_0(x) = \arg\min_c \sum_i L(y_i, c)$. Then, for $m = 1$ to $M$, repeat steps 2 to 5.
2. Compute the pseudo-residuals $r_{im}$ at the current model $f_{m-1}$.
3. Fit a regression tree with $J$ leaves to the $r_{im}$ by least squares, giving leaf regions $R_{1m}, \dots, R_{Jm}$.
4. In each leaf, choose the value $\gamma_{jm} = \arg\min_\gamma \sum_{x_i \in R_{jm}} L(y_i, f_{m-1}(x_i) + \gamma)$.
5. Update $f_m(x) = f_{m-1}(x) + \nu \sum_{j} \gamma_{jm} I(x \in R_{jm})$.

The factor $\nu$ is the **learning rate**, discussed in the section on shrinkage. Friedman's algorithms take $\nu = 1$ at first, and he introduced the learning rate later in the same paper (§5, eq. 36). The loss enters only through the pseudo-residuals and the leaf values (Hastie et al., 2009, Table 10.2):

- **Squared error**, $L = \frac{1}{2}(y - f)^2$: the pseudo-residual is the ordinary residual $y_i - f_{m-1}(x_i)$, and each leaf's value is the mean residual in it (Friedman, 2001, §4.1). Gradient boosting fits trees to the residuals of the model so far.
- **Absolute error**, $L = |y - f|$: the pseudo-residual is the sign of the residual, and each leaf's value is the median residual in it (Friedman, 2001, §4.3), which makes the fit resistant to outliers ([[regression-loss-functions|Loss Functions for Regression]]).
- **Logistic loss** for classification: with labels coded 0 and 1, $f$ the log-odds and $p = 1/(1 + e^{-f})$, the loss is $L = -[y f - \ln(1 + e^{f})]$, its derivative is $-(y - p)$, and the pseudo-residual is $y_i - p_i$, the difference between the outcome and the current predicted probability. The leaf values of step 4 have no closed form, and Friedman (2001, §4.5), following Friedman, Hastie and Tibshirani (2000), approximates each by a single Newton–Raphson step. He codes the classes $\pm 1$ and models half the log-odds; in the 0/1 coding with $f$ the full log-odds, which scikit-learn 1.6.1 uses, the step is $\gamma_{jm} = \sum r_{im} / \sum p_i (1 - p_i)$ over the cases in the leaf, minus the first derivative of the leaf's loss divided by its second (`_update_terminal_regions` in the code of scikit-learn 1.6.1). Worked problem 1 carries this out.

So gradient boosting extends boosting to regression, to robust losses and to probability estimation, with a regression tree as the weak learner throughout (Friedman, 2001, abstract and §4). With the exponential loss it returns to AdaBoost's criterion: the documentation of scikit-learn's `GradientBoostingClassifier` says that with `loss='exponential'` "gradient boosting recovers the AdaBoost algorithm" (1.6.1). The ranker LambdaMART fits gradient-boosted trees to pairwise gradients and takes one Newton step in each leaf, which [[lambdarank-and-lambdamart|LambdaRank and LambdaMART]] derives; [[learning-to-rank-methods|Learning to Rank Methods]] places it among the other methods that learn a ranking from judged results.

## Gradient boosting by hand on eight patients

[[regression-trees|Regression Trees]] grew a tree by hand on the first eight patients of the diabetes study (Efron, Hastie, Johnstone and Tibshirani, 2004), predicting disease progression from BMI and the serum measurement S5. The same eight patients show gradient boosting with squared error, stumps on either input, and a learning rate of $\nu = 0.5$; the script's values are rounded to two decimal places, and split points and leaf means to four or five:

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

Each round fits the current errors, not the original outcomes, and each takes only half a step, so the model creeps toward the data rather than jumping to it. If the rounds continue, it gets there: after 10 rounds the RSS is 1,553.81, after 50 it is 35.79, and after 200 it is 0.0006. With enough rounds, boosting fits the eight patients as closely as we like, noise included, and the number of rounds has to be limited for that reason.

## Shrinkage: the learning rate and the number of trees

Scaling each update by a learning rate $0 < \nu \le 1$ trades more trees for a better fit, and on Friedman's simulation and on the problem below, the trade paid. Friedman (2001, §5) frames the setting as regularization: the number of terms $M$ is a natural control, and he notes that regularization through shrinkage "has often been found" to give better results than restricting the number of terms, with a citation to earlier work on shrinkage. The two controls interact, as Friedman states: decreasing $\nu$ increases the best value of $M$, so the two should be chosen together, and computation grows in proportion to $M$. In his simulation (5,000 training cases, a randomly generated target function, trees of 11 leaves, $\nu$ from 1 down to 0.03), smaller values of $\nu$ gave lower error, with "a diminishing return for $\nu < 0.125$", and needed correspondingly more trees (§5, Table 1). He concludes that "decreasing the learning rate clearly improves performance, usually dramatically", and states that the qualitative nature of these results is "fairly universal", on other target functions and tree sizes whose results he does not show. Hastie et al. (2009, §10.12.1, p. 365) give the practical rule that followed: set $\nu$ very small ($\nu < 0.1$) and choose $M$ by early stopping.

The trade-off can be measured on Friedman's (1991, §4.3) first test problem, which [[bagging|Bagging]] and [[random-forests|Random Forests]] also use: ten inputs uniform on $[0, 1]$, five of them irrelevant, and

$$y = 10 \sin(\pi x_1 x_2) + 20 (x_3 - 0.5)^2 + 10 x_4 + 5 x_5 + \varepsilon, \qquad \varepsilon \sim N(0, 1).$$

Thirty training sets of 500 cases were drawn (seed 11), and gradient boosting with squared error and trees of depth 3 was run on each with five learning rates. The test error at 2,000 test points, including the noise variance of 1, was recorded after every tree.

| Learning rate $\nu$ | Best number of trees | Test MSE there | Best per run, median (IQR) | Test MSE at the last tree |
|---|---|---|---|---|
| 1 | 8 | 6.334 | 6.125 (5.584 to 6.527) | 7.314 (1,000 trees) |
| 0.5 | 38 | 3.550 | 3.516 (3.358 to 3.730) | 3.619 (1,000) |
| 0.1 | 349 | 2.524 | 2.522 (2.462 to 2.615) | 2.559 (2,000) |
| 0.05 | 919 | 2.526 | 2.520 (2.448 to 2.576) | 2.532 (3,000) |
| 0.01 | 3,467 | 2.522 | 2.518 (2.424 to 2.584) | 2.527 (5,000) |

The second and third columns are read from the median curve over the 30 runs; the fourth gives the median and interquartile range of each run's own best test error; the last gives the median at the last tree recorded. The second to fourth columns choose the number of trees with the test points in view and are therefore optimistic; the last does not. A random forest of 500 trees ($m = 7$) on the same training sets has a median test error of 4.473 (interquartile range 4.327 to 4.603), and a single fully grown tree 10.442.

{{figure: learning-rate.svg | Gradient boosting on Friedman's problem with trees of depth 3: median test error over 30 training sets against the number of trees, for five learning rates (dots mark the minima). Without shrinkage (ν = 1) the error bottoms out after 8 trees and then rises. Smaller learning rates need more trees; ν = 1 and 0.5 bottom out far above the rest, and the curves for ν = 0.1 and below level off at about 2.52, well below a random forest (dotted).}}

The table shows Friedman's pattern on a different problem. Without shrinkage, boosting overfits after 8 trees, and even each run's own best, chosen on the test points, was worse than the random forest in all 30 training sets, by 1.665 on average (paired $t$-test, the training set as the unit, Holm-adjusted $p < 0.001$). Halving the step reaches 3.550 (not tested against the other rates). A learning rate of 0.1 reaches 2.524, and the smaller rates reach 2.526 and 2.522 with 2.6 and 9.9 times as many trees. Run to the last tree recorded, 2,000 trees for the rate of 0.1 and 5,000 for 0.01, the rate of 0.01 had lower test error in 22 of the 30 training sets, by 0.047 on average (paired $t$-test, Holm-adjusted $p = 0.002$). The two runs differ in how far past the median curve's best number of trees each went, about 5.7 times its 349 trees for 0.1 and 1.4 times its 3,467 for 0.01, as well as in rate, so the test compares the two settings, not the rates alone. Small learning rates also make the number of trees less critical: at $\nu = 0.01$ the median error at 5,000 trees, 2.527, is within 0.01 of the median curve's minimum, 2.522. Why shrinking each step helps so much is not settled. Friedman (2001, §5) wrote that "the reason for this is less clear", reported that shrinking the final model instead "provides at best marginal improvement over no shrinkage" (on evidence he does not show), and called it "the mystery underlying the success of incremental shrinkage". That comparison was not run here.

**Tree size.** A tree with $d$ splits can involve at most $d$ inputs, so the size of the trees limits the order of the interactions the boosted model can represent (James et al., 2021, §8.2.3, p. 347; Hastie et al., 2009, §10.11, p. 362). With stumps, $d = 1$, the model is a sum of functions of one input each, an additive model. On 30 training sets of 300 cases from Friedman's problem, [[stacking|Stacking]] reports a median test error of 3.924 for boosted stumps and 3.447 for boosted depth-3 trees, which can represent the interaction of $x_1$ and $x_2$ (a difference not tested there). The sources differ on a default. Hastie et al. (2009, §10.11, p. 363) write that "experience so far indicates that $4 \le J \le 8$ works well", $J$ being the number of leaves, with results "fairly insensitive" within that range; James et al. (2021, §8.2.3, p. 347) write that "often $d = 1$ works well" and give 0.01 or 0.001 as typical learning rates. A depth-3 tree, as used here, has at most 8 leaves.

**Subsampling.** Fitting each tree to a random fraction of the cases, drawn without replacement, is stochastic gradient boosting. Hastie et al. (2009, §10.12.2, p. 365) give one half as a typical fraction and write that the sampling reduces computing time by the same fraction and "in many cases it actually produces a more accurate model"; in their simulated example, subsampling with shrinkage did slightly better than the alternatives and subsampling without shrinkage did poorly. It was not run here.

## Boosting on the diabetes and breast cancer data

On two small real datasets, boosting did not significantly beat least squares, logistic regression or a random forest. On the diabetes data (442 patients, ten baseline measurements), with the 10-fold cross-validation folds of [[multiple-linear-regression|Multiple Linear Regression]] and a learning rate of 0.05, the cross-validated $R^2$ depends on the number of trees and their depth:

| Tree depth | 50 trees | 100 | 200 | 300 | 500 | 1,000 | Best (trees) |
|---|---|---|---|---|---|---|---|
| 1 (stumps) | 0.396 | 0.439 | 0.448 | 0.449 | 0.443 | 0.432 | 0.449 (246) |
| 2 | 0.447 | 0.458 | 0.447 | 0.428 | 0.397 | 0.344 | 0.459 (106) |
| 3 | 0.447 | 0.442 | 0.409 | 0.390 | 0.354 | 0.314 | 0.450 (70) |

On this one assignment of folds, deeper trees reached their best sooner and then fell faster (not tested): with 1,000 trees, depth 3 has fallen to 0.314 while stumps still score 0.432. The best values in the table were picked with the test folds in view, so they are optimistic. Choosing the number of trees inside each training fold, by early stopping on a fifth of the fold, gives $R^2$ values of 0.424, 0.420 and 0.414 for depths 1, 2 and 3. These are lower both because the choice is made without the test fold and because each model is fitted to only four fifths of its training fold. They come from one assignment of folds, and the differences between depths were not tested. Least squares on the ten inputs scores 0.484 on the same folds. Against it, the early-stopped boosted stumps had the smaller squared error for only 198 of the 442 patients and a pooled mean squared error of 3,350.8 against 2,987.3 (paired $t$-test on the per-patient squared errors, the patient as the unit, Holm-adjusted $p = 0.003$); patients in one fold share a fitted model, so they are not fully independent. A random forest on the same folds scores 0.443 ([[random-forests|Random Forests]]). The site reads the result as the outcome being close to linear in these inputs at this sample size; no experiment here isolates that reading.

On the breast cancer data (Wolberg, Mangasarian, Street and Street, 1993; 569 tumors), with the stratified folds of [[random-forests|Random Forests]], AdaBoost with stumps reaches a cross-validated accuracy of 0.975 with 100 stumps and 0.977 with 500; gradient boosting with trees of depth 2, a learning rate of 0.05 and early stopping reaches 0.960. A random forest scores 0.961 and a single tree 0.923 on the same folds ([[random-forests|Random Forests]]), and logistic regression 0.977 ([[bagging|Bagging]]). Pooled over the folds, AdaBoost with 500 stumps was right on 556 of the 569 tumors, the random forest on 547 and logistic regression on 556. Against the forest, AdaBoost was right alone on 15 tumors and the forest on 6 (exact McNemar test, the tumor as the unit, Holm-adjusted $p = 0.16$); against logistic regression, 8 and 8 (Holm-adjusted $p = 1$). Neither difference is significant, and with 21 and 16 discordant tumors the tests have little power, so they do not show that the methods are equally accurate.

## Boosting and bagging compared

Bagging and boosting both combine many fits of one method, and they differ in what each member sees and how the members are combined:

| | Bagging | Boosting |
|---|---|---|
| Members fitted | independently, in parallel | in sequence, each depending on the last |
| Data each member sees | a bootstrap sample | all cases, reweighted (AdaBoost) or with pseudo-residuals as targets (gradient boosting) |
| Typical members | deep trees: low bias, high variance | stumps or small trees: high bias, low variance |
| Combination | plain average or vote | weighted sum |
| More members | error settles; does not overfit | can overfit, on clean data usually slowly |
| Mislabeled training data | not measured here | AdaBoost's test error rose with the rounds on the diagonal data |
| Main settings | number of members | number of trees, learning rate, tree size |

The two are often presented as opposites, bagging for variance and boosting for bias, and the diagonal boundary is the clearest case for that view: bagged stumps lowered one stump's test error by 0.0118 and boosted stumps by 0.2169. Hastie et al. (2009, §10.1) go further and call the connection between boosting and committee methods such as bagging "at best superficial", because boosting fits an additive model. The bias-variance division is less clean than the opposition suggests, and two sources pull it in different directions. Breiman (1998, abstract), defining bias and variance for classifiers, reports that unstable classifiers "can have low bias on a large range of data sets" and that "combining multiple versions either through bagging or arcing reduces variance significantly", arcing being his name for adaptive resampling of the AdaBoost kind; he also reports arcing more successful than bagging in reducing test error. Schapire et al. (1998, §5.3) answer that some of the evidence for Breiman's view, that boosting mainly reduces variance, comes from boosting C4.5 or CART, methods whose error is mostly variance, and report that boosting can also be highly effective with base learners whose error is dominated by bias: on Breiman's "ringnorm" problem, boosting cut the error of stumps from 40.6% to 12.2% while the stumps' variance, by Breiman's definitions, rose from 6.7% to 8.0% (an increase they did not test for significance). On the diagonal data, where on the site's reading the stump's error is mostly bias, boosting removed most of the error.

On Friedman's problem with 500 training cases, boosted depth-3 trees with $\nu = 0.1$ at their last tree, a number not chosen on the test points, had a median test MSE of 2.559 against the random forest's 4.473, and were lower in all 30 training sets, by 1.893 on average (paired $t$-test, the training set as the unit, Holm-adjusted $p < 0.001$). That is one smooth simulated problem. On the diabetes and breast cancer data above, boosting and the random forest are within 0.02 of each other in $R^2$ or accuracy. A random forest needs little tuning; a boosted model needs its number of trees, learning rate and tree size chosen, and on Friedman's problem that tuning paid off.

The family of nine tests on this page was declared after the numbers in the tables were known: the two McNemar tests on the diagonal test points, the rise under flipped labels, three comparisons on Friedman's problem (the rate of 0.1 at its last tree against the forest, the rate of 1 at each run's best against the forest, and the rate of 0.1 at 2,000 trees against 0.01 at 5,000), boosted stumps against least squares on the diabetes data, and AdaBoost against the random forest and against logistic regression on the breast cancer data. Holm's correction is applied within it.

## Terms used on this page

- **Weak learner**: a method guaranteed only to beat random guessing, on any distribution over the training cases.
- **AdaBoost**: boosting by reweighting the training cases, with coefficient $\beta_m = \frac12 \ln[(1 - \text{err}_m)/\text{err}_m]$ for each round's classifier.
- **Additive model**: a sum of simple functions with coefficients; **forward stagewise** fitting adds one term at a time and never revisits earlier terms.
- **Exponential loss**: $e^{-yf}$ for labels $\pm 1$, the loss AdaBoost minimizes stagewise.
- **Margin**: $y f(x)$, positive when the sign of the score is right; the **normalized margin** divides it by $\sum_m \beta_m$.
- **Pseudo-residuals**: the negative gradient of the loss at the current fit, one per training case, the targets of each tree in gradient boosting.
- **Learning rate** (shrinkage) $\nu$: the factor that scales each tree's contribution.
- **Stochastic gradient boosting**: gradient boosting with each tree fitted to a random subsample of the cases.

## Worked problems

The problems extend the article's two hand-worked examples. The article's script prints every number in them and asserts it.

**Problem 1 (gradient boosting with the logistic loss on the ten points).** Code the ten points' labels as 1 for $+$ and 0 for $-$. Carry out one round of gradient boosting with the logistic loss, a stump and $\nu = 1$, with the leaf values from Friedman's Newton step, and compare them with the exact leaf minimization of step 4.

*Solution.* The Newton step falls a little short of the exact value in the mixed leaf and stays finite in the pure leaf, where the exact value does not exist. Six of the ten labels are 1, so the best constant log-odds is $f_0 = \ln(6/4) = 0.4055$, a probability of $p_0 = 0.6$ for every point. The pseudo-residuals $y_i - p_0$ are $0.4$ for the six positives and $-0.6$ for the four negatives, and the deviance (twice the logistic loss summed over the points) is 13.4602. A least-squares stump on these residuals splits at $x \le 8.5$, the threshold AdaBoost chose in round 1: the left leaf holds points 1 to 8 (six positives, two negatives) and the right leaf points 9 and 10 (both negative).

Each $p_i(1 - p_i)$ is $0.6 \times 0.4 = 0.24$. The left leaf's residuals add to $6 \times 0.4 - 2 \times 0.6 = 1.2$, so its Newton step is $1.2 / (8 \times 0.24) = 0.625$. The right leaf's add to $-1.2$, so its step is $-1.2 / (2 \times 0.24) = -2.5$. The new log-odds are $0.4055 + 0.625 = 1.0305$ on the left and $0.4055 - 2.5 = -2.0945$ on the right, which scikit-learn's `GradientBoostingClassifier` reproduces, and the deviance falls to 9.4689.

The exact leaf values differ in each leaf. On the left, the best constant probability for six positives in eight is 0.75, a log-odds of $\ln 3$, so the exact step is $\ln 3 - \ln 1.5 = \ln 2 = 0.6931$; the Newton step, 0.625, falls a little short. On the right, both points are negative, and the loss keeps falling as the log-odds go to $-\infty$: the exact step does not exist. The Newton step, $-2.5$, is finite because it is taken from the curvature at the starting point. With the exact left value and the right leaf driven toward $-\infty$, the deviance would approach $-2(6 \ln 0.75 + 2 \ln 0.25) = 8.9974$. Friedman's (2001, §4.5) reason for the Newton step is that the exact value has no closed form; this example shows a further effect, an observation of this site rather than his: the Newton step also keeps a leaf that holds one class only from receiving an infinite value, which every later round would inherit.

**Problem 2 (when the training error must be zero).** Show that AdaBoost's training error is zero as soon as the product of its normalizers falls below $1/n$, and find when that happens on the ten points.

*Solution.* The condition is sufficient but not necessary: on the ten points it guarantees zero training error from round 10, while the error is zero from round 3. Each misclassified case, one with $y_i F(x_i) \le 0$, has $e^{-y_i F(x_i)} \ge 1$, so if any case is misclassified the average exponential loss is at least $1/n$. Contrapositively, an average below $1/n$ means no case is misclassified, and the average equals the product of the normalizers, as derived in the section on the training-error bound. On the ten points, $1/n = 0.1$. Continuing AdaBoost for 60 rounds, the weighted errors stay between 0.1875 and 0.2, and the product falls to 0.4922 after round 3, 0.3040 after round 5, 0.1161 after round 9 and 0.0913 after round 10. The bound therefore guarantees zero training error from round 10. The general rate gives a cruder answer. Every weighted error is at most 0.2, so $\gamma \ge 0.3$, each factor is at most $e^{-0.18}$, and $e^{-0.18M} < 0.1$ requires $M > \ln 10 / 0.18 = 12.8$, so 13 rounds.

**Problem 3 (gradient boosting with absolute error on the eight patients).** Repeat the first round of the eight-patient example with the absolute-error loss: start from the best constant, fit a stump to the pseudo-residuals, set each leaf to the minimizing value of step 4, and take half a step.

*Solution.* The round moves the predictions to 116.75 and 143.75 and lowers the sum of absolute errors from 266 to 227. The best constant under absolute error is the median. The eight outcomes in order are 63, 75, 97, 135, 138, 141, 151 and 206, so $f_0 = (135 + 138)/2 = 136.5$, with a sum of absolute errors of 266. The pseudo-residuals are the signs of $y_i - 136.5$: $+1$ for patients 1, 3, 4 and 7, and $-1$ for the others. The least-squares stump on these signs splits at S5 at most 4.48165, with patients 2, 5, 6, 7 and 8 on the left and 1, 3 and 4 on the right; only patient 7 is on the side of the other sign. Step 4 sets each leaf to the median of the residuals $y_i - f_0$ in it. On the left these are $-61.5$, $-1.5$, $-39.5$, $1.5$ and $-73.5$, with median $-39.5$; on the right $14.5$, $4.5$ and $69.5$, with median $14.5$. Half of each is added: predictions of 116.75 on the left and 143.75 on the right, which scikit-learn's `GradientBoostingRegressor(loss='absolute_error')` reproduces. The sum of absolute errors falls from 266 to 227.

Two things differ from the squared-error round. The stump is chosen by the signs alone, so patient 4's large residual, 69.5, counts no more than patient 3's, 4.5. It splits at S5 at most 4.48165 rather than at 4.2695, the split of round 1 under squared error, and so puts patient 5, whose outcome lies just below the median, on the left. And the leaf values are medians, so the right leaf moves by 14.5 rather than by its mean residual, 29.5. This is the resistance to outliers that [[regression-loss-functions|Loss Functions for Regression]] describes, at work inside one round.

## Boosting is greedy descent on a loss

Boosting builds a strong model from weak ones by fitting them in sequence to the current errors, and each version of it is a greedy, stagewise minimization of a loss, whose choice decides what the method attends to. Under the exponential loss the weights are $e^{-y_i F(x_i)}$, the score estimates half the log-odds, the training error is bounded by a product that falls in every round that beats chance, and a mislabeled case's weight grows exponentially with its margin; Hastie et al. argue that this is why AdaBoost degrades with wrong labels, and on the diagonal data its median test error with 20% of labels flipped rose from 0.146 to 0.199 between rounds 69 and 1,000. Under absolute error each tree sees only the signs of the residuals and each leaf moves by a median; under the logistic loss each leaf takes a Newton step. The size of each step matters as well as its direction: on Friedman's problem, learning rates of 0.1 and below reached median test errors near 2.52 at their best numbers of trees (2.53 to 2.56 at the last tree), while a learning rate of 1, even with each run's number of trees chosen on the test points, was worse than a random forest (4.473) in all 30 training sets. On the diagonal boundary the sequence cut the stumps' test error from 0.2585 to 0.0416, where averaging reached 0.2467; on the diabetes data boosted stumps with early stopping fell short of least squares, and on the breast cancer data its differences from a random forest and from logistic regression were not significant.

[[stacking|Stacking]] combines models of different kinds and establishes why the combining model must be fitted to predictions made on data the base models did not see. [[random-forests|Random Forests]] reduces the variance of bagged trees by randomizing the inputs each split may use. [[lambdarank-and-lambdamart|LambdaRank and LambdaMART]] applies gradient-boosted trees to ranking.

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
print(gb.n_estimators_)          # number of trees kept by early stopping: 244
```

The block draws one training set of 500 cases from Friedman's problem (not one of the article's 30) and printed the value in its comment under scikit-learn 1.6.1 and NumPy 2.2.5 on 24 December 2026. `AdaBoostClassifier` implements the algorithm of this page for two or more classes (the multiclass extension is called SAMME); with two classes its stored coefficients (`estimator_weights_`) are $2\beta_m$, the form of Hastie et al.'s Algorithm 10.1, which gives the same classifier. Its default base model is a stump, its default number of members 50, and its `learning_rate` (default 1.0) multiplies each coefficient, as $\nu$ does in gradient boosting. Older tutorials show `algorithm="SAMME.R"`, a variant using class probabilities. It has been removed: in scikit-learn 1.6.1 the `algorithm` argument accepts only `"SAMME"`, is deprecated, has no effect and is marked for removal in 1.8. `GradientBoostingRegressor` and `GradientBoostingClassifier` implement gradient boosting with `loss` (squared error by default for regression, the logistic loss for classification, with `'exponential'` as AdaBoost's loss), `learning_rate` (default 0.1), `n_estimators` (default 100), `max_depth` (default 3) and `subsample` for fitting each tree to a random fraction of the cases. Setting `n_iter_no_change` holds out `validation_fraction` of the training data and stops adding trees when the validation loss stops improving, and `staged_predict` returns the predictions after each tree, which is how the curves on this page were computed. For large datasets, `HistGradientBoostingRegressor` and `HistGradientBoostingClassifier` bin the inputs first; their docstrings describe the implementation as inspired by LightGBM. (Classes and defaults checked in the code and docstrings of scikit-learn 1.6.1, which runs the article's script, on 24 December 2026.) The numbers on this page are computed by `tools/experiments/data-science/boosting.py` in the site's repository, which asserts them; the numbers credited to [[random-forests|Random Forests]], [[bagging|Bagging]], [[stacking|Stacking]] and [[multiple-linear-regression|Multiple Linear Regression]] are those pages' and come from their own scripts.

## References

- Breiman, L. (1998). Arcing classifiers (with discussion). *The Annals of Statistics*, 26(3), 801–849. Abstract only.
- Efron, B., Hastie, T., Johnstone, I., and Tibshirani, R. (2004). Least angle regression. *The Annals of Statistics*, 32(2), 407–499.
- Freund, Y., and Schapire, R. E. (1997). A decision-theoretic generalization of on-line learning and an application to boosting. *Journal of Computer and System Sciences*, 55(1), 119–139.
- Friedman, J. H. (1991). Multivariate adaptive regression splines. *The Annals of Statistics*, 19(1), 1–67. Section and equation numbers follow the author's technical report of the same title (SLAC-PUB-4960 Rev, Stanford Linear Accelerator Center, August 1990).
- Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. *The Annals of Statistics*, 29(5), 1189–1232.
- Friedman, J., Hastie, T., and Tibshirani, R. (2000). Additive logistic regression: A statistical view of boosting (with discussion). *The Annals of Statistics*, 28(2), 337–407. Abstract only.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Page numbers follow the corrected printing of 21 June 2023.
- Schapire, R. E., Freund, Y., Bartlett, P., and Lee, W. S. (1998). Boosting the margin: A new explanation for the effectiveness of voting methods. *The Annals of Statistics*, 26(5), 1651–1686. Section numbers and quotations follow the authors' version of 7 May 1998.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
