---
title: Cross-Validation
summary: Estimating a fitting procedure's prediction error by holding out each part of the data in turn. K-fold and leave-one-out cross-validation on ten folds of the 442 diabetes patients; the leverage shortcut that gives leave-one-out for least squares from one fit, derived and checked, with generalized cross-validation; a seeded simulation measuring the bias and variance of the estimates for 2 to 40 folds, with tests; why the estimate describes the procedure rather than the fitted model, and why its naive standard error is too small; tuning nearest neighbors and nested cross-validation, on the diabetes data and on pure noise; and the variants in scikit-learn.
tags: data science, cross-validation, model evaluation, leave-one-out, nested cross-validation, resampling
parent: evaluating-model-performance
---

K-fold cross-validation estimates a fitting procedure's prediction error by holding out each of $K$ folds in turn and scoring the model fitted to the rest. On 442 diabetes patients, 10-fold cross-validation of a ten-input linear regression gives an MSE of 2,987.3 (training MSE 2,859.7). For least squares, leave-one-out needs one fit: each held-out residual is the ordinary residual over one minus its leverage. In a seeded simulation (2,000 training sets of 40 points), the bias followed the learning curve (22% for 2-fold with a cubic, under 2% from 10 folds), and leave-one-out was less variable than 10-fold for the cubic and at most 1% more variable for 1-nearest neighbor. For the cubic, the 10-fold estimate was essentially uncorrelated with the fitted model's own error ($-0.03$), and its naive standard error was too small (0.0228 against 0.0267). On the diabetes data, the minimum of a nearest-neighbor tuning curve was about 2% below the nested estimate. Limits: one real dataset, one simulated problem, two methods.

A single split of the 442 diabetes patients into training and test sets gives an estimate of prediction error that depends heavily on which patients landed where. Over 2,000 random splits with 44 test patients, the test MSE of a ten-input linear regression ran from about 2,300 to 3,800 in the middle 80% of splits ([[training-validation-and-test-sets|Training, Validation, and Test Sets]]). Holding out more patients steadies the estimate but takes them from fitting: with 221 held out, the middle 80% narrowed to 2,819 to 3,358, while the mean rose from 3,006 to 3,081, because a model fitted to fewer patients predicts worse.

**Cross-validation** escapes the choice by taking turns. The data are divided into parts, each part is held out once while the model is fitted to the rest, and the errors on the held-out parts are combined. Every observation is used for testing exactly once, by a model that did not see it. Hastie, Tibshirani and Friedman (2009, §7.10, p. 241) open their account with "Probably the simplest and most widely used method for estimating prediction error is cross-validation." What it estimates is subtler than it looks: not the error of the model fitted to the data at hand, but the average error of the fitting procedure on training sets of the size it uses, and that distinction runs through every result below.

This page assumes the holdout split, the separate jobs of validation and test data, the winner's curse and leakage from [[training-validation-and-test-sets|Training, Validation, and Test Sets]]; the ten-input regression and its matrix form from [[multiple-linear-regression|Multiple Linear Regression]]; nearest-neighbor regression from [[k-nearest-neighbors|K-Nearest Neighbors]]; and the simulated curve $\sin(5x)$ from [[bias-variance-tradeoff|The Bias-Variance Tradeoff]]. It is the site's home of the K-fold and leave-one-out procedures as they are used, the leverage shortcut applied to cross-validation, and nested cross-validation; [[cross-validation-theory|What Cross-Validation Estimates]] proves the theory beneath them. It follows Hastie et al. (2009, §7.10 and §7.12) and James, Witten, Hastie and Tibshirani (2021, §5.1).

## K-fold cross-validation

K-fold cross-validation divides the $n$ observations at random into $K$ groups of roughly equal size, the **folds**. For $k = 1, \dots, K$, it fits the model to all the data except fold $k$ and computes the loss on the observations in fold $k$.

{{figure: k-fold.svg | Five-fold cross-validation. In each round one fold is held out for validation and the model is fitted to the other four; after five rounds every observation has been predicted once by a model that did not see it.}}

To write the estimate, let $\kappa(i)$ be the fold that contains observation $i$, and let $\hat{f}^{-k}$ be the model fitted with fold $k$ removed. The cross-validation estimate of prediction error is the average loss of each observation's held-out prediction (Hastie et al., 2009, eq. 7.48):

$$\mathrm{CV}(\hat{f}) = \frac{1}{n} \sum_{i=1}^{n} L\bigl(y_i, \hat{f}^{-\kappa(i)}(x_i)\bigr).$$

In words: predict each observation with the one model that did not see it, and average the losses. For squared error, $L(y, \hat{y}) = (y - \hat{y})^2$, this is the mean squared error of the $n$ held-out predictions. James et al. (2021, eq. 5.3) define the estimate instead as the average of the $K$ per-fold MSEs; the two agree exactly when the folds have equal sizes and nearly otherwise. Hastie et al. (2009, §7.10.1, p. 243) recommend $K = 5$ or $K = 10$ "as a good compromise", for reasons the simulation below examines.

### The diabetes data in ten folds

The ten-input linear regression of [[multiple-linear-regression|Multiple Linear Regression]], with the same ten random folds (two of 45 patients and eight of 44), gives these held-out MSEs:

| Fold | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| MSE | 3,112.0 | 3,766.9 | 2,346.3 | 3,501.1 | 2,651.4 | 3,359.2 | 2,644.8 | 3,098.3 | 2,254.6 | 3,117.8 |

The average of the ten fold MSEs is 2,985.2; the MSE pooled over all 442 held-out predictions is 2,987.3. The training MSE of the same model fitted to all 442 patients is 2,859.7, so the training error understates the cross-validated error by about 4%, a modest gap for a model with eleven coefficients and 442 observations. The fold MSEs range from 2,255 to 3,767, with a standard deviation of 498.1. Each is a holdout estimate from about 44 patients, as noisy as the single splits of the second paragraph. Their average is much steadier, as the section on repeated fold assignments measures.

### What to do with the K models

Cross-validation fits $K$ models, and none of them is the final model. They exist to estimate how well the *procedure* (fit a linear regression on these ten inputs) predicts. The model to use is then fitted to all $n$ observations (Hastie et al., 2009, §7.10.1). Its error is reported as the cross-validation figure, which describes models fitted to $n(K - 1)/K$ observations, here 397 or 398, slightly fewer than the final model gets. The section on the bias of the estimates measures what that difference costs.

If a test set has been kept back, as [[training-validation-and-test-sets|Training, Validation, and Test Sets]] recommends whenever the data allow, cross-validation runs on the remaining data only. It replaces the validation set, not the test set.

## Leave-one-out cross-validation and the leverage shortcut

The extreme case $K = n$ holds out one observation at a time: fit to the other $n - 1$, predict the one left out, and repeat for every observation. This is **leave-one-out cross-validation** (LOOCV); [[jackknife|The Jackknife]] leaves observations out in the same way to estimate a statistic's bias and variance. Leave-one-out has no randomness, since there is only one way to leave out each observation, and each fit uses almost all the data. In general it costs $n$ fits. For least-squares regression it costs one, and the reason also explains why training error is optimistic.

### The leverage shortcut

Write the linear model in matrix form as in [[multiple-linear-regression|Multiple Linear Regression]]: $A$ is the $n \times p$ matrix of inputs with a column of ones, $x_i^{\mathsf{T}}$ is its $i$th row, $M = A^{\mathsf{T}} A$, the coefficients are $b = M^{-1} A^{\mathsf{T}} y$, and the fitted values are $\hat{y} = A b = H y$ with the **hat matrix** $H = A M^{-1} A^{\mathsf{T}}$. The diagonal entry

$$h_i = x_i^{\mathsf{T}} M^{-1} x_i$$

is the **leverage** of observation $i$: how much its own outcome contributes to its own fitted value, $\partial \hat{y}_i / \partial y_i = h_i$. [[linear-regression-assumptions|Linear Regression Assumptions]] gives its form for a single input. In a model with an intercept, leverages lie between $1/n$ and 1 and add up to $p$, the number of coefficients (Worked problem 1 proves both).

The derivation below shows that the prediction for $y_i$ from the fit without it can be read off the full fit. Removing observation $i$ changes $M$ and $A^{\mathsf{T}} y$ by one term each; one matrix identity turns the change into a factor $1/(1 - h_i)$; and that factor, carried through, divides the residual.

**The derivation.** The fit without observation $i$ uses $M - x_i x_i^{\mathsf{T}}$ in place of $M$ and $A^{\mathsf{T}} y - x_i y_i$ in place of $A^{\mathsf{T}} y$. The inverse of a matrix changed by one outer product has a closed form, the Sherman–Morrison formula, proved in [[regression-diagnostics|Leverage, Influence and Residual Diagnostics]]:

$$\bigl(M - x_i x_i^{\mathsf{T}}\bigr)^{-1} = M^{-1} + \frac{M^{-1} x_i \, x_i^{\mathsf{T}} M^{-1}}{1 - h_i}.$$

Multiplying on the left by $x_i^{\mathsf{T}}$ and using $x_i^{\mathsf{T}} M^{-1} x_i = h_i$,

$$x_i^{\mathsf{T}} \bigl(M - x_i x_i^{\mathsf{T}}\bigr)^{-1} = x_i^{\mathsf{T}} M^{-1} \Bigl(1 + \frac{h_i}{1 - h_i}\Bigr) = \frac{x_i^{\mathsf{T}} M^{-1}}{1 - h_i}.$$

The prediction for $y_i$ from the fit without it is therefore

$$\hat{y}_{(-i)} = \frac{x_i^{\mathsf{T}} M^{-1}\bigl(A^{\mathsf{T}} y - x_i y_i\bigr)}{1 - h_i} = \frac{\hat{y}_i - h_i y_i}{1 - h_i},$$

and its error, after putting $y_i$ over the same denominator,

$$y_i - \hat{y}_{(-i)} = \frac{y_i (1 - h_i) - \hat{y}_i + h_i y_i}{1 - h_i} = \frac{y_i - \hat{y}_i}{1 - h_i}.$$

The **deleted residual** is the ordinary residual divided by $1 - h_i$. Leave-one-out cross-validation for least squares is then (James et al., 2021, eq. 5.2; Hastie et al., 2009, eq. 7.51)

$$\mathrm{CV}_{(n)} = \frac{1}{n} \sum_{i=1}^{n} \Bigl(\frac{y_i - \hat{y}_i}{1 - h_i}\Bigr)^2,$$

computed from one fit to all the data. The sum of the squared deleted residuals is Allen's PRESS (prediction sum of squares) statistic, as Golub, Heath and Wahba (1979, abstract) call it, and Hastie et al. (2009, ch. 7 bibliographic notes) name Allen (1974), Stone (1974) and Stone (1977) as the key references for cross-validation. The formula also shows why the training error is optimistic: each training residual is the held-out residual shrunk by the factor $1 - h_i$, because each observation pulls the fit toward itself, and points of high leverage pull hardest.

The shortcut is not special to least squares. A version with the diagonal of $S$ in place of the leverages holds "for many linear fitting methods" $\hat{y} = S y$ (Hastie et al., 2009, eq. 7.51), such as [[ridge-and-lasso-regression|ridge regression]] and smoothing splines. [[cross-validation-theory|What Cross-Validation Estimates]] proves exactly when it holds (its Lemma 1 and Theorem 1): when the fit without a point keeps the other points' weights, divided by $1 - S_{ii}$, which is true of ridge regression, penalized splines and kernel smoothers but not of nearest neighbors. For logistic regression, trees and most other methods there is no such formula, and the model is refitted $n$ times.

### Checking the shortcut on the diabetes data

For the ten-input regression, 442 separate refits and the shortcut give the same leave-one-out estimate, 3,001.753, and the 442 deleted residuals agree to within $2 \times 10^{-11}$. The leverages run from 0.0072 to 0.1276 and sum to 11, the number of coefficients. The patient with the highest leverage has an ordinary residual of $-37.31$; divided by $1 - 0.1276$, it becomes $-42.77$ when that patient is left out. With BMI as the only input, the leverages are all below 0.032 and leave-one-out (3,923.0) is barely above the training MSE (3,890.5).

### Generalized cross-validation

Replacing each $h_i$ by their average $p/n$ gives **generalized cross-validation** (GCV), which Golub, Heath and Wahba (1979) introduced for choosing the penalty of ridge regression and describe as "a rotation-invariant version of Allen's PRESS" (abstract):

$$\mathrm{GCV} = \frac{1}{n} \sum_{i=1}^{n} \Bigl(\frac{y_i - \hat{y}_i}{1 - p/n}\Bigr)^2 = \frac{\text{training MSE}}{(1 - p/n)^2}.$$

It needs only the trace of $H$ (Hastie et al., 2009, eq. 7.52). For the ten-input model it is 3,007.5, close to the exact leave-one-out value of 3,001.8. Since $1/(1 - x)^2 \approx 1 + 2x$ for small $x$, GCV is approximately the training MSE times $1 + 2p/n$ (Hastie et al., 2009, §7.10.1), the same correction for optimism that underlies Mallows' $C_p$ and AIC in [[model-selection|Model Selection]]; Stone (1977) showed that AIC and leave-one-out cross-validation are asymptotically equivalent, as Hastie et al. (2009, ch. 7 bibliographic notes) report. [[optimism-and-degrees-of-freedom|Optimism and Effective Degrees of Freedom]] proves that the optimism of any linear smoother's training error is set by the trace of $S$ in place of $p$ (its Theorems 1 and 2). Holding data out and penalizing the training error are two routes to the same quantity.

## How accurate the estimates are: a simulation

A cross-validation estimate is itself an estimator, with a bias and a variance, and the number of folds trades one against the other. The usual account runs as follows (James et al., 2021, §5.1.4). Each training part has $n(K - 1)/K$ observations. With few folds, the models are fitted to noticeably less data than the final model, so they are worse and the estimate is biased upward. With $K = n$ the bias almost disappears, but the $n$ fitted models are nearly identical, so their errors are highly correlated, and "the mean of many highly correlated quantities has higher variance than does the mean of many quantities that are not as highly correlated". James et al. conclude that leave-one-out "has higher variance than does k-fold CV with k < n"; Hastie et al. (2009, §7.10.1, p. 242) say more carefully that leave-one-out "can have high variance", and scikit-learn's user guide says that it "often results in high variance" (scikit-learn developers, 2025a, §3.1.2.1.3). The first half of the account follows from how the training parts shrink. The second can be measured in a simulation where the true error is known, and here it held for neither method.

### The simulated problem

Training sets of $n = 40$ points are drawn with $x$ uniform on $[0, 1]$ and $y = \sin(5x) + \varepsilon$, $\varepsilon \sim N(0, 0.3^2)$, the curve and noise of [[bias-variance-tradeoff|The Bias-Variance Tradeoff]] with 40 random inputs instead of 20 fixed ones. Two methods are fitted: a cubic polynomial by least squares, which is stable, and 1-nearest-neighbor regression, which predicts each new point by the outcome of its single closest training point and is very unstable. For each of 2,000 training sets (seed 742), the script computes the **conditional error** $\mathrm{Err}_{\mathcal{T}}$, the expected squared error of that particular fitted model on a new point,

$$\mathrm{Err}_{\mathcal{T}} = \sigma^2 + \int_0^1 \bigl(\hat{f}(x) - f(x)\bigr)^2 \, dx,$$

with $\sigma^2 = 0.09$ and the integral evaluated on 2,001 grid points, and its cross-validation estimates for several $K$. The **expected error** $\mathrm{Err}$ is the average of $\mathrm{Err}_{\mathcal{T}}$ over training sets: 0.1050 for the cubic and 0.1840 for 1-nearest neighbor. The tables give the mean, bias against $\mathrm{Err}$ and standard deviation of each estimate over the 2,000 training sets; "10-fold × 10" averages ten 10-fold runs with different random folds.

| Cubic | 2-fold | 5-fold | 10-fold | 20-fold | LOOCV | 10-fold × 10 |
|---|---|---|---|---|---|---|
| Mean estimate | 0.1279 | 0.1083 | 0.1057 | 0.1050 | 0.1046 | 0.1059 |
| Bias | +0.0229 | +0.0033 | +0.0007 | +0.0000 | −0.0004 | +0.0009 |
| Standard deviation | 0.0858 | 0.0292 | 0.0267 | 0.0258 | 0.0255 | 0.0260 |

| 1-nearest neighbor | 2-fold | 5-fold | 10-fold | 20-fold | LOOCV | 10-fold × 10 |
|---|---|---|---|---|---|---|
| Mean estimate | 0.1946 | 0.1871 | 0.1850 | 0.1845 | 0.1840 | 0.1848 |
| Bias | +0.0106 | +0.0031 | +0.0010 | +0.0005 | +0.0000 | +0.0008 |
| Standard deviation | 0.0627 | 0.0567 | 0.0554 | 0.0556 | 0.0551 | 0.0534 |

{{figure: cv-estimates.svg | Left: the expected error of a cubic fitted to n points (the learning curve), marked at the training sizes that 2-, 5- and 10-fold and leave-one-out cross-validation use with 40 points. Right: their estimates over 2,000 training sets (box: middle half; whiskers: 10th to 90th percentile; diamond: mean). Two-fold is biased upward by about the learning curve's rise from 40 points to 20 (0.0229 against 0.0237); the others are nearly unbiased, and their spreads are close (standard deviations 0.0292 to 0.0255).}}

### Bias follows the learning curve

The expected error of a cubic fitted to 20 points is 0.1289, to 32 points 0.1094, to 36 points 0.1068 and to 39 points 0.1058, each estimated from 2,000 separate training sets of that size. The 2-, 5-, 10-fold and leave-one-out means lie 0.0010 to 0.0013 below these values, all four on the same side, which on the site's reading is the shared sampling noise of the one set of 2,000 training sets they all use (not tested); for 1-nearest neighbor the matching means lie 0.0002 to 0.0015 above its learning curve. So cross-validation estimates the expected error of a model fitted to the training part, and its bias as an estimate of the error at $n = 40$ is the rise of the learning curve over the data it withholds (Hastie et al., 2009, §7.10.1, who state it for a curve with "a considerable slope"; [[cross-validation-theory|What Cross-Validation Estimates]] proves the expectation exactly, its Theorem 3). With 40 observations, 2-fold cross-validation fits a cubic to 20 points, where the curve is steep, and overstates the error by 22%. From 10 folds on, the cubic's bias is under 2% (0.7% as measured at 10 folds, 1.5% by the learning curve from 36 to 40 points). The 1-nearest-neighbor learning curve is flatter between 20 and 40 points (it falls by 0.0091 against the cubic's 0.0237), so its 2-fold bias is smaller, 0.0106 against 0.0229, about half. From 5 folds on, the biases of both methods are a few thousandths or less and do not order the two methods consistently.

### Variance from 2 folds to leave-one-out

For the cubic, the standard deviation of the estimate fell at every step from 2 to 5 to 10 folds to leave-one-out (0.0858, 0.0292, 0.0267, 0.0255), and leave-one-out was the least variable of the single runs. For 1-nearest neighbor it fell from 2 to 5 folds (0.0627 to 0.0567) and then stayed within 0.0017 (5-fold 0.0567, 10-fold 0.0554, 20-fold 0.0556, leave-one-out 0.0551). The script tests the three steps between 2-fold, 5-fold, 10-fold and leave-one-out for each method by a bootstrap over the 2,000 training sets, the independent unit (4,000 resamples, seed 20261224), with Holm's correction over the six differences of standard deviation. All three steps are significant for the cubic (adjusted $p < 0.005$ each). For 1-nearest neighbor only the step from 2 to 5 folds is (adjusted $p < 0.005$); from 5 to 10 folds (unadjusted $p = 0.06$) and from 10 folds to leave-one-out (unadjusted $p = 0.35$) the differences are not. A difference that is not significant is not shown to be zero, so the script also gives the bootstrap 95% interval for the standard deviation of leave-one-out minus that of 10-fold: $-0.0020$ to $-0.0005$ for the cubic, so leave-one-out was less variable, and $-0.0011$ to $+0.0004$ for 1-nearest neighbor, so any rise from 10-fold to leave-one-out was under 1% of the standard deviation. The 2-fold estimate is the most variable for both methods; for the cubic, on the site's reading, partly because some cubics fitted to 20 random points extrapolate wildly into gaps in the data, a cause the script does not isolate.

The simulation does not stand alone against the textbook account. Bengio and Grandvalet (2004, §7, Experiment 2) decompose the variance of K-fold cross-validation for linear regression on simulated data with and without outliers and conclude from those experiments that there is "no general trend": the minimum variance "can be reached for K = n or for an intermediate value of K". Hastie et al. (2009, §7.12) report that in their own simulation, best-subset linear regression on 100 training sets, the figure "suggests both CV curves are approximately unbiased for Err, with 10-fold having less variance" than leave-one-out. Which way it goes depends on the method, the loss and the data; for which methods on this problem the textbook ordering holds was not measured here. The recommendation of $K = 5$ or 10 survives on other grounds: it is cheaper than leave-one-out, its bias here was a few percent at 5 folds and under 2% from 10, and it can be repeated with new random folds.

### Repeating the fold assignment helps a little

Ten-fold cross-validation repeated with ten different random fold assignments, and averaged, lowered the standard deviation from 0.0267 to 0.0260 for the cubic and from 0.0554 to 0.0534 for 1-nearest neighbor (the script does not test these two differences). Repetition removes the noise of the fold assignment, not the noise of the data. On the diabetes data, 200 different random assignments of the same 442 patients to ten folds (seed 742) gave estimates with a mean of 3,008.7 and a standard deviation of 21.4 (range 2,962 to 3,061); averaging ten assignments at a time cut that standard deviation to 6.8 (20 such averages). Both are small next to the uncertainty that comes from having only 442 patients, for which even the naive standard error below, itself too small, is 157.5.

## What cross-validation estimates

A natural hope is that cross-validation estimates $\mathrm{Err}_{\mathcal{T}}$, the error of the model actually fitted to the data at hand. It does so poorly. In the simulation, the correlation across the 2,000 training sets between the 10-fold estimate and $\mathrm{Err}_{\mathcal{T}}$ was $-0.03$ for the cubic and $+0.47$ for 1-nearest neighbor.

{{figure: cv-vs-true.svg | Ten-fold cross-validation estimates against the true conditional error of the model fitted to each of 2,000 training sets. For the cubic the estimate carries essentially no information about which training sets produced better models; for the unstable 1-nearest-neighbor rule it carries some.}}

For the cubic, the conditional error varies little between training sets (standard deviation 0.0124), much less than the estimate does (0.0267), and the variation the estimate does have is unrelated to it. Hastie et al. (2009, §7.12) report the same pattern for best-subset regression, with correlations that are "for the most part" negative, and conclude that "cross-validation and related methods may provide reasonable estimates of the expected error Err", having stated in §7.10 that cross-validation "typically estimates well only the expected prediction error". Bates, Hastie and Tibshirani (2024, §3.1, Theorem 1) prove why for ordinary least squares when the linear model holds with homoskedastic normal errors: given the inputs, the cross-validation estimate is independent of the conditional error, so it is closer in mean squared error to the average error of models fitted to training sets with the same inputs than to the error of the model at hand (their Corollary 1). The cubic here does not contain $\sin(5x)$, so the theorem's linear model does not hold exactly; the correlation of $-0.03$ is consistent with it. For the 1-nearest-neighbor rule, whose fitted models differ more from one training set to the next (standard deviation of $\mathrm{Err}_{\mathcal{T}}$ 0.0251), the estimate tracked the conditional error partly, and no theorem here says how much it should.

**Example (the cross-validated error as the fitted model's error).** The common reading is that 2,987.3, the 10-fold estimate for the ten-input regression, is the expected squared error of the regression fitted to these 442 patients. It is better read as a statement about the procedure: this is how well a linear regression on these ten inputs, fitted to 397 or 398 patients from this population, predicts on average. In the cubic simulation the two readings come apart measurably, because the estimate moved with a standard deviation of 0.0267 across training sets while the error it was hoped to track moved by 0.0124, uncorrelated with it.

## Why the naive standard error is too small

It is common to report the standard deviation of the $K$ fold errors divided by $\sqrt{K}$ as the standard error of the cross-validation estimate, as in the diabetes example: $498.1 / \sqrt{10} = 157.5$. The formula would be right if the fold errors were independent. They are not: each pair of training parts shares $(K - 2)/(K - 1)$ of its observations, and an observation used to test one fold helped fit the models that test all the others. In the simulation, this naive standard error averaged 0.0228 for the cubic with 10 folds, while the estimates actually varied with a standard deviation of 0.0267 (bootstrap 95% interval 0.0255 to 0.0279, so the gap is not resampling noise); for 1-nearest neighbor with 10 folds the figures were 0.0369 and 0.0554 (0.0536 to 0.0573).

[[cross-validation-theory|What Cross-Validation Estimates]] derives the exact variance under a symmetric covariance model (its Theorem 5) and shows that the fold-level naive variance is too small, in expectation, by exactly the covariance between two folds' errors whenever that covariance is positive. Bengio and Grandvalet (2004, §4, Theorem 6) prove that no estimator of the variance of K-fold cross-validation computed from the cross-validation errors of a single run (an analytic function of them) is unbiased under all distributions, so the shortfall cannot be repaired from those errors alone in general; their abstract notes that naive estimators can "grossly underestimate" the variance. Bates et al. (2024, §1) find that naive intervals can have miscoverage rates "two to three times larger than the nominal rate", and they propose a nested cross-validation estimate of the variance whose intervals had approximately correct coverage in many of their examples where the naive ones failed (abstract; §4 and §5). How well their intervals cover in the 40-point simulation here was not measured. The naive standard error remains useful as a rough scale, which is how the [[model-selection|one-standard-error rule]] uses it, but it is not an exact standard error.

## Tuning with cross-validation

When a model has a hyperparameter, cross-validation estimates the error for each candidate value, and the value with the smallest estimate is chosen; the final model is fitted to all the data with that value (Hastie et al., 2009, eq. 7.49). For nearest-neighbor regression of diabetes progression on BMI and the serum measurement S5, standardized within each training part, with $k$ from 1 to 100 and the same ten folds, the cross-validated MSE is 5,633.2 at $k = 1$, falls to its minimum of 3,226.3 at $k = 22$, and rises slowly to 3,362.0 at $k = 100$. The final model uses $k = 22$ and all 442 patients. The pruned trees of [[regression-trees|Regression Trees]] are chosen the same way, and [[model-selection|Model Selection]] adds the one-standard-error rule, which prefers a simpler model when the curve is flat near its minimum (Worked problem 3 applies it here).

### Nested cross-validation

The minimum of a cross-validation curve, 3,226.3, is not an honest estimate of the tuned model's error. It is the [[training-validation-and-test-sets|winner's curse]] again: among 100 noisy estimates, the smallest is the one most likely to be too small. Choosing $k$ is part of the procedure, so an estimate of the procedure's error has to repeat the choice inside each fold, where the held-out fold plays no part in it. This is **nested cross-validation**:

1. Split the data into $K$ outer folds.
2. For each outer fold $k$: on the other $K - 1$ folds, run an ordinary (inner) cross-validation to choose the hyperparameter; fit the model with that value to those $K - 1$ folds; predict the outer fold $k$.
3. Average the outer-fold errors.

On the diabetes data, with ten outer folds and ten inner folds (inner folds shuffled with seed 1), the nested estimate is 3,301.0, against 3,226.3 for the minimum of the curve: the curve's minimum is about 2% lower. The values of $k$ chosen in the ten outer training parts were 17, 19, 20, 20, 20, 21, 21, 21, 32 and 68, so the tuning itself is variable. Varma and Simon (2006) measured the effect on simulated gene-expression data with no difference between the classes, 40 samples of 6,000 features in each dataset (Results). Tuned by 10-fold cross-validation, shrunken-centroid classifiers had a mean cross-validated error of 37.8%, and tuned by leave-one-out, support vector machines one of 41.7%, against a true error of 50.0% for both (Table 1). The shrunken-centroid estimate was below 30% on 18.5% of the datasets; for the support vector machines the abstract gives 38% and Table 1 gives 22.2% for what appears to be the same count. A nested procedure, they conclude, "provides an almost unbiased estimate of the true error" (abstract); in their shrunken-centroid case it slightly overestimated it, 54.2% against 50.0%, which they attribute to each model in the nested loop being fitted to 39 samples rather than 40 (Results).

The same experiment can be run on data with no signal at all. Fifty cases have ten standard normal inputs and an outcome drawn independently of them from a standard normal distribution, so no prediction can beat the true mean of 0, whose expected squared error is 1. Nearest-neighbor regression with $k$ from 1 to 40 is tuned by 10-fold cross-validation, over 300 simulated datasets (seed 742); the true error of each tuned model is computed on 5,000 fresh inputs:

| Estimate | Mean over 300 datasets |
|---|---|
| Minimum of the cross-validation curve | 0.985 |
| Nested cross-validation | 1.057 |
| True error of the tuned model | 1.063 |

The minimum of the curve claims an error below 1 in 54.7% of the datasets, better than any possible predictor; the nested estimate is within 0.006 of the truth on average. The script stores only these means, so whether that small gap differs from zero was not tested.

Nested cross-validation estimates the error of the procedure; it does not choose the final hyperparameter. That is still done by an ordinary cross-validation on all the data, as above. When the data allow a separate test set, the test set does the same job as the outer loop. Keeping the choice and the estimate on separate data is the sample splitting that [[selective-inference|Selective Inference and the Garden of Forking Paths]] compares with other ways of making a selected result honest, and the same rule applies to every step that looks at the outcomes: [[training-validation-and-test-sets|Training, Validation, and Test Sets]] reproduces the error of selecting inputs before cross-validation, which reported a 1.3% error for a classifier on pure noise.

## Variants

The K-fold scheme has variants for data that are not a simple random sample of independent cases, and for when the fold assignment itself is a concern. scikit-learn 1.6.1 implements each of these as a splitter (scikit-learn developers, 2025a, §3.1.2):

- **Stratified K-fold**, for classification, makes each fold's class proportions approximately match the whole dataset's. The user guide recommends it when the classes are imbalanced (§3.1.2.2). [[training-validation-and-test-sets|Training, Validation, and Test Sets]] measures how far the malignant share of an unstratified test set of the breast cancer biopsies can stray, and [[classification-evaluation|Evaluating Classifiers]] shows the fold-to-fold spread of text classification scores.
- **Repeated K-fold** runs the procedure several times with different random folds and averages, reducing the variance due to the fold assignment, as measured above.
- **Repeated random subsampling** (scikit-learn's `ShuffleSplit`, which its user guide calls random permutations cross-validation) draws a fresh random training and validation split each time, so observations can be held out several times or never.
- **Leave-$p$-out** holds out every possible subset of $p$ observations. With $p = 1$ it is leave-one-out; with $p = 2$ it already needs $n(n - 1)/2$ fits, and unlike K-fold its test sets overlap (§3.1.2.1.4).
- **Grouped** cross-validation keeps all records of a patient, a site or a document collection in the same fold (§3.1.2.4), and **time-series** cross-validation trains on the past and tests on the future (§3.1.2.6). Both prevent the forms of [[training-validation-and-test-sets|leakage]] that a random assignment of correlated records would allow.

K-fold cross-validation with $K < n$ uses one of the many ways to divide the data into $K$ folds, while leave-one-out and leave-$p$-out use every possible held-out set of their size. The difference mattered little here: the variation from the choice of folds was small next to the variation from the data, as the 200 fold assignments of the diabetes data showed (a standard deviation of 21.4 against a naive standard error of 157.5), and in the simulation repeating the folds lowered the standard deviation of the estimate only from 0.0267 to 0.0260 for the cubic.

For classification, cross-validation works with any loss: the error rate, the log loss of [[classification-loss-functions|Loss Functions for Classification]], or a ranking measure such as AUC from [[binary-classification-metrics|Binary Classification Metrics]] (James et al., 2021, §5.1.5, use the error rate). The [[bootstrap-method|bootstrap]] offers another way to estimate prediction error by resampling, with its own corrections for the overlap between training and test data.

## Terms used on this page

- **Conditional error** $\mathrm{Err}_{\mathcal{T}}$: the expected error on new cases of the model fitted to one particular training set $\mathcal{T}$.
- **Deleted residual**: the error of the prediction for an observation from the fit without it; for least squares, the ordinary residual divided by $1 - h_i$.
- **Expected error** $\mathrm{Err}$: the average of the conditional error over training sets of a given size from the population.
- **Fold**: one of the $K$ parts into which K-fold cross-validation divides the data.
- **Generalized cross-validation (GCV)**: leave-one-out for a linear fit with every leverage replaced by their average.
- **Leave-one-out cross-validation (LOOCV)**: K-fold cross-validation with $K = n$.
- **Leverage** $h_i$: the $i$th diagonal entry of the hat matrix, how much an observation's outcome moves its own fitted value.
- **Naive standard error**: the standard deviation of the $K$ fold errors divided by $\sqrt{K}$.
- **Nested cross-validation**: cross-validation of a procedure that includes its own tuning by an inner cross-validation in each outer training part.

## Worked problems

The problems extend the article on the diabetes data and its ten folds. The script's review-pass block computes and asserts every number in them.

**Problem 1 (the range and sum of the leverages).** Prove that in a least-squares model with an intercept every leverage lies between $1/n$ and 1, and that the leverages add up to the number of coefficients $p$. Check the three facts on the two diabetes models.

*Solution.* The hat matrix $H = A M^{-1} A^{\mathsf{T}}$ is symmetric, and it is idempotent: $H H = A M^{-1} (A^{\mathsf{T}} A) M^{-1} A^{\mathsf{T}} = H$.

- *Sum.* $\operatorname{trace}(H) = \operatorname{trace}(M^{-1} A^{\mathsf{T}} A) = \operatorname{trace}(I_p) = p$, by the cyclic property of the trace.
- *Upper bound.* The diagonal of $H H = H$ reads $h_i = \sum_j H_{ij}^2 = h_i^2 + \sum_{j \ne i} H_{ij}^2 \ge h_i^2$, so $0 \le h_i \le 1$.
- *Lower bound.* The column of ones $\mathbf{1}$ is a column of $A$, so $H \mathbf{1} = \mathbf{1}$, and with $J = \mathbf{1}\mathbf{1}^{\mathsf{T}}$, $H J = J$ and $J H = (H J)^{\mathsf{T}} = J$. Then $(H - J/n)^2 = H - 2J/n + J^2/n^2 = H - J/n$, because $J^2 = nJ$. So $H - J/n$ is also symmetric and idempotent, and the argument of the upper bound gives its diagonal, $h_i - 1/n$, as at least 0.

On the data, the leverages of the BMI-only model sum to 2.000000 and those of the ten-input model to 11.000000. The smallest are 0.00226, equal to $1/n = 1/442$ to five decimals (the patient whose BMI is nearest the mean, since a single input's leverage is $1/n$ plus a term that grows with the distance from the mean), and 0.00719; the largest are 0.0314 and 0.1276. A leverage of exactly 1 would mean the fit passes through that point whatever its outcome: the shortcut would divide by zero, and the fit without that point would not be determined.

**Problem 2 (a shortcut for K-fold cross-validation of least squares).** Generalize the leverage shortcut from one held-out point to one held-out fold, and check it on the ten folds.

*Solution.* Let fold $k$ hold the rows $A_k$ and outcomes $\mathbf{y}_k$, let $H_{kk} = A_k M^{-1} A_k^{\mathsf{T}}$ be the block of the hat matrix for those rows, and $\mathbf{e}_k = \mathbf{y}_k - \hat{\mathbf{y}}_k$ their ordinary residuals from the fit to all the data. Removing the fold replaces $M$ by $M - A_k^{\mathsf{T}} A_k$, whose inverse is given by the Woodbury identity, the many-row version of Sherman–Morrison:

$$\bigl(M - A_k^{\mathsf{T}} A_k\bigr)^{-1} = M^{-1} + M^{-1} A_k^{\mathsf{T}} (I - H_{kk})^{-1} A_k M^{-1}.$$

Multiplying on the left by $A_k$ gives $A_k M^{-1} + H_{kk}(I - H_{kk})^{-1} A_k M^{-1} = (I - H_{kk})^{-1} A_k M^{-1}$, since $I + H_{kk}(I - H_{kk})^{-1} = (I - H_{kk})^{-1}$. The fold's predictions from the fit without it are therefore

$$\hat{\mathbf{y}}_{(k)} = (I - H_{kk})^{-1} A_k M^{-1}\bigl(A^{\mathsf{T}} \mathbf{y} - A_k^{\mathsf{T}} \mathbf{y}_k\bigr) = (I - H_{kk})^{-1}\bigl(\hat{\mathbf{y}}_k - H_{kk} \mathbf{y}_k\bigr),$$

and the held-out residuals are

$$\mathbf{y}_k - \hat{\mathbf{y}}_{(k)} = (I - H_{kk})^{-1}\bigl[(I - H_{kk})\mathbf{y}_k - \hat{\mathbf{y}}_k + H_{kk}\mathbf{y}_k\bigr] = (I - H_{kk})^{-1} \mathbf{e}_k.$$

With one point in the fold, $H_{kk}$ is the number $h_i$, and this is the deleted residual of the leave-one-out section. The formula needs $I - H_{kk}$ to be invertible, which holds when the other folds still determine the coefficients; here the largest eigenvalue of any $H_{kk}$ is 0.2682. On the ten folds, one fit and ten solves of size 44 or 45 give a pooled cross-validated MSE of 2,987.292, equal to the ten refits to within $2 \times 10^{-11}$ in every residual, and to the 2,987.3 of the K-fold section.

**Problem 3 (the one-standard-error rule for nearest neighbors).** Apply the one-standard-error rule of [[model-selection|Model Selection]] to the choice of $k$ for nearest-neighbor regression on BMI and S5, with the same ten folds. Which $k$ does it choose, and what does "simplest" mean here?

*Solution.* For nearest neighbors the simplest model is the smoothest, the largest $k$, since every prediction averages more patients. The cross-validated MSE is smallest at $k = 22$, 3,226.3. The standard deviation of the ten fold MSEs at $k = 22$, divided by $\sqrt{10}$, gives a standard error of 131.5, so the threshold is 3,357.9. The largest $k$ whose cross-validated MSE is below it is $k = 86$, at 3,357.1; $k = 100$, at 3,362.0, is slightly above. BMI and S5 have many tied values, so these numbers depend on how ties in distance are broken; the article's script breaks them by row order. scikit-learn's `KNeighborsRegressor` (version 1.6.1, the version the script ran with; same folds and per-fold scaling) gives a minimum of 3,228.2 at $k = 22$, a standard error of 130.1 and again $k = 86$ with its default search, and 3,225.3 and $k = 85$ with `algorithm='brute'`. The rule moves the choice from 22 to 86, a much smoother fit, because the curve rises by only 136 between $k = 22$ and $k = 100$, about one standard error. As with the subset sizes of [[model-selection|Model Selection]], the rule reads a flat curve as permission to simplify, and the standard error it uses is itself too small, as the section on the naive standard error showed. Whether $k = 86$ predicts better or worse than $k = 22$ on new patients was not measured here; it would take a nested cross-validation of the rule itself.

## Cross-validation scores the procedure, not the model

Cross-validation estimates how well a fitting procedure predicts when it is fitted to a training part of a given size from the same population, and every result on this page follows from that. Its $K$ models are discarded because they only sample the procedure. Its bias is the rise of the procedure's learning curve over the withheld data: 22% for 2-fold with a cubic on 40 points, under 2% for the cubic from 10 folds. In the simulation, the 10-fold estimate for the cubic was essentially uncorrelated with the error of the model actually fitted ($-0.03$), consistent with what Bates, Hastie and Tibshirani prove for least squares when the normal linear model holds: given the inputs, the two are independent. A hyperparameter chosen by looking at the curve becomes part of the procedure, so only a nested loop, or a test set, scores it honestly. And the training parts overlap, so the held-out errors are correlated: the naive standard error, which treats them as independent, was too small (0.0228 against 0.0267 for the cubic). Against the textbook account, leave-one-out was less variable than 10-fold for the cubic and at most 1% more variable for 1-nearest neighbor.

[[cross-validation-theory|What Cross-Validation Estimates]] proves these properties in general: the shortcut for every self-stable linear smoother, the expectation of K-fold cross-validation as the error at $n - n/K$ points, its independence from the fitted model's error in the normal linear model, and the variance of the estimate with the shortfall of its naive standard error. [[bootstrap-method|The Bootstrap Method]] resamples with replacement instead; in the same simulated problem it finds the .632 and .632+ estimators nearly unbiased for the cubic but about 30% to 35% too low for 1-nearest neighbor, where 10-fold cross-validation stays accurate. [[model-selection|Model Selection]] uses cross-validation with the search inside the folds, alongside $C_p$, AIC and BIC, and compares the rules against a known truth.

## In Python

```python
import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GridSearchCV, KFold, cross_val_score
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_diabetes(return_X_y=True, scaled=False)
folds = KFold(n_splits=10, shuffle=True, random_state=0)

mse = -cross_val_score(LinearRegression(), X, y, cv=folds, scoring="neg_mean_squared_error")
print(mse.mean(), mse.std(ddof=1) / np.sqrt(10))      # 2985.2 157.5

# leave-one-out by the leverage shortcut
A = np.column_stack([np.ones(len(y)), X])
H = A @ np.linalg.solve(A.T @ A, A.T)
e = y - H @ y
print(np.mean((e / (1 - np.diag(H))) ** 2))           # 3001.8

# nested CV: k chosen by an inner 10-fold CV inside each outer training part
knn = make_pipeline(StandardScaler(), KNeighborsRegressor())
inner = GridSearchCV(knn, {"kneighborsregressor__n_neighbors": range(1, 101)},
                     cv=KFold(10, shuffle=True, random_state=1), scoring="neg_mean_squared_error")
nested = -cross_val_score(inner, X[:, [2, 8]], y, cv=folds, scoring="neg_mean_squared_error")
print(nested.mean())                                  # 3296.3
```

scikit-learn's scorers follow the convention that higher return values are better, so error measures come negated: `"neg_mean_squared_error"` returns $-\text{MSE}$ for each fold, and the minus sign in front of `cross_val_score` turns the values back into MSEs (scikit-learn developers, 2025b, §3.4.3.1). Measures that are already larger-is-better, such as `"r2"`, are not negated. Passing an integer as `cv` uses folds without shuffling, stratified for classifiers with binary or multiclass outcomes (scikit-learn developers, 2025c); passing a `KFold` object with `shuffle=True` and a seed gives random folds that can be reproduced. Putting the scaler inside the pipeline refits it within every training part, and wrapping `GridSearchCV` in `cross_val_score` gives nested cross-validation. With scikit-learn 1.6.1 its result, 3,296.3, differs from the 3,301.0 above for two reasons, which the script separates. Averaging the ten outer fold MSEs, as `cross_val_score` does, instead of pooling the 442 squared errors gives 3,299.6 with the script's own neighbors. The rest comes from ties: with its default search, which for these data is a k-d tree, scikit-learn breaks ties among patients at equal distance differently, which changes the chosen $k$ in two of the ten outer folds (69 for 68 and 19 for 20) as well as which neighbors are averaged. The other searches break ties in their own ways: with `algorithm="brute"` the nested estimate is 3,295.8 and with `"ball_tree"` 3,297.4. For leave-one-out with any model, `cv=LeaveOneOut()` refits $n$ times. The numbers in this article are computed by `tools/experiments/data-science/cross-validation.py` in the site's repository, which also runs this code and checks its printed values.

## References

- Allen, D. M. (1974). The relationship between variable selection and data agumentation and a method for prediction. *Technometrics*, 16(1), 125–127. Cited from Golub, Heath and Wahba (1979) and Hastie, Tibshirani and Friedman (2009).
- Bates, S., Hastie, T., and Tibshirani, R. (2024). Cross-validation: What does it estimate and how well does it do it? *Journal of the American Statistical Association*, 119(546), 1434–1445. Authors' preprint, arXiv:2104.00673v4 (18 July 2022); section, theorem and corollary numbers follow it.
- Bengio, Y., and Grandvalet, Y. (2004). No unbiased estimator of the variance of K-fold cross-validation. *Journal of Machine Learning Research*, 5, 1089–1105.
- Golub, G. H., Heath, M., and Wahba, G. (1979). Generalized cross-validation as a method for choosing a good ridge parameter. *Technometrics*, 21(2), 215–223. https://doi.org/10.1080/00401706.1979.10489751
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer.
- scikit-learn developers (2025a). Cross-validation: evaluating estimator performance. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/cross_validation.html Accessed 24 December 2026.
- scikit-learn developers (2025b). Metrics and scoring: quantifying the quality of predictions. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/model_evaluation.html Accessed 24 December 2026.
- scikit-learn developers (2025c). cross_val_score. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/generated/sklearn.model_selection.cross_val_score.html Accessed 24 December 2026.
- Stone, M. (1974). Cross-validatory choice and assessment of statistical predictions. *Journal of the Royal Statistical Society, Series B*, 36(2), 111–147. Cited from Hastie, Tibshirani and Friedman (2009).
- Stone, M. (1977). An asymptotic equivalence of choice of model by cross-validation and Akaike's criterion. *Journal of the Royal Statistical Society, Series B*, 39(1), 44–47. https://doi.org/10.1111/j.2517-6161.1977.tb01603.x Cited from Hastie, Tibshirani and Friedman (2009).
- Varma, S., and Simon, R. (2006). Bias in error estimation when using cross-validation for model selection. *BMC Bioinformatics*, 7, 91.
