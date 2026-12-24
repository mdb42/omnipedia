---
title: The Bias-Variance Tradeoff
summary: Why a model that fits its training data better can predict new data worse. Underfitting and overfitting; the split of expected squared error into noise, squared bias and variance, derived step by step; a seeded simulation of polynomials fitted to 20 noisy points from sin(5x) that measures each term and checks it against exact values; why training error misleads, and by how much for least squares; how more data moves the best degree; nearest-neighbor regression against a least-squares plane on the diabetes study, with a paired test; ways to move along the tradeoff; and where the classical picture stops, for classification and double descent.
tags: data science, bias-variance tradeoff, overfitting, underfitting, model complexity, k-nearest neighbors
parent: evaluating-model-performance
---

For squared error, the expected error of a prediction at a fixed input splits exactly into noise variance, squared bias and variance across training sets. In a seeded simulation (least-squares polynomials, 20 noisy points from $\sin(5x)$, noise standard deviation 0.3, 10,000 training sets), expected test error is lowest at degree 3, 0.1122, and 6.3 times higher at degree 12, while training error falls at every degree. For least squares with $p$ coefficients, $n$ points and noise variance $\sigma^2$, expected training error understates the error on fresh outcomes at the same inputs by $2p\sigma^2/n$, whatever the bias. Computed exactly for the same curve and noise, the best degree (of 0 to 12) is 4 with 40 to 160 points and 5 with 320 or 640. On the diabetes study, predicting progression from BMI and S5, a least-squares plane's mean test error over 100 random splits was below that of nearest neighbors at their best $k$, but a test corrected for overlapping splits does not establish the difference ($p = 0.35$). Limits: the split holds for squared error, not 0-1 loss; one simulated function and noise level; double descent was not measured.

Twenty measurements are taken at evenly spaced inputs between 0 and 1. The outcome follows a smooth curve, $\sin(5x)$, plus random noise with standard deviation 0.3. A straight line fitted by least squares slopes downward across the whole interval (by 2.01 per unit of $x$, on average over the noise), while the curve rises to a peak near $x = 0.31$ and then falls, so the line runs above the curve at both ends and below it near the peak. A polynomial of degree 12 passes close to almost every point, and between them it swings in ways the curve never does. A cubic does neither. If the experiment were repeated with fresh noise, the straight line would come out nearly the same each time, wrong in the same places every time. The degree-12 polynomial would come out different each time, right on average but erratic in any one fit. These two ways a fitted model fails, and the balance between them, are the subject of the bias-variance tradeoff.

Those two failures have names. The line **underfits**: its form is too rigid to follow the pattern. The degree-12 polynomial **overfits**: it is flexible enough to follow the noise as well as the pattern. Averaged over many repetitions of the experiment, the error of a prediction splits exactly into three parts: the noise no method can remove, the squared **bias** of the method's average prediction, and the **variance** of the prediction from one training set to the next. Making a model more flexible usually lowers the bias and raises the variance. That is the **bias-variance tradeoff**, and it is why [[regression-loss-functions|Loss Functions for Regression]], [[training-validation-and-test-sets|Training, Validation, and Test Sets]], [[cross-validation|Cross-Validation]] and [[model-selection|Model Selection]] all measure a model on data it was not fitted to.

This page assumes the regression function and the irreducible error as [[introduction-to-supervised-learning|Introduction to Supervised Learning]] defines them, least-squares fitting as in [[multiple-linear-regression|Multiple Linear Regression]], and the nearest-neighbor method of [[k-nearest-neighbors|K-Nearest Neighbors]]. It is the site's home of the bias-variance decomposition of expected squared error and of its measurement by simulation; [[optimism-and-degrees-of-freedom|Optimism and Effective Degrees of Freedom]] proves the optimism of the training error for any fitting rule. The page follows Hastie, Tibshirani and Friedman (2009, §7.2 to §7.4 and §7.10) and James, Witten, Hastie and Tibshirani (2021, §2.2.2, §3.5 and §10.8). Every number the site states on its own authority is printed, and asserted, by the seeded script `tools/experiments/data-science/bias-variance-tradeoff.py`.

## Flexibility, underfitting and overfitting

The **flexibility** or **complexity** of a model is the range of shapes it can take (James, Witten, Hastie and Tibshirani, 2021, §2.1.3). A straight line, $\hat{y} = b_0 + b_1 x$, can only tilt and shift. A polynomial of degree $d$ has $d + 1$ coefficients and up to $d - 1$ turning points. A regression with more inputs, more interaction terms or more polynomial terms is more flexible, as are a [[k-nearest-neighbors|nearest-neighbor]] predictor that averages fewer neighbors, a [[regression-trees|regression tree]] with more splits and a neural network with more units.

An underfit model is too rigid for the pattern in the data. It predicts poorly on the data it was fitted to and on new data alike, so the problem shows up in the training error. An overfit model is flexible enough to bend toward the particular noise in its training sample. It predicts its own training data well and new data poorly, and the training error hides the problem. [[multiple-linear-regression|Multiple Linear Regression]] shows a case on the diabetes data: a degree-3 polynomial in all ten inputs reached a training $R^2$ of 0.798 and a held-out $R^2$ averaging $-14.8$ over ten cross-validation folds.

{{figure: polynomial-fits.svg | Polynomials of degree 1, 3 and 12 fitted to 20 noisy points from sin(5x), the dashed curve. The thin curves are fits to 20 different simulated training sets; the thick curve is the average fit over 10,000 sets. Degree 1 is stable but wrong in the same places every time: high bias, low variance. Degree 3 is right on average and fairly stable. Degree 12 is right on average, but each fit swings widely, most of all near the ends: low bias, high variance.}}

The figure shows the two failures by repeating the experiment. Each thin curve is a fit to one simulated training set. For degree 1 the curves lie close together, but their average misses the true curve: the error is systematic. For degree 12 the average sits on the true curve, but individual fits scatter far from it: the error is random, and it depends on which sample happened to be drawn. The degree-3 fits lie close together and are centered on the truth.

## Deriving the decomposition

The expected squared error of a prediction splits into three terms, and the derivation needs nothing but adding and subtracting a quantity twice. The first step separates the noise in the new outcome from the error of the fit; the second separates the fit's systematic error from its random error. In each step a cross term vanishes, by independence in the first and by the definition of an average in the second.

**The setting.** Suppose the outcome at input $x$ is

$$Y = f(x) + \varepsilon,$$

where $f$ is the true regression function, the mean outcome at $x$, and $\varepsilon$ is noise with mean 0 and variance $\sigma^2$, independent of everything else. A training set $\mathcal{D}$ is drawn, a method is applied to it, and the result is a fitted function $\hat{f}$. Because $\mathcal{D}$ is random, so is $\hat{f}$: a different training set gives a different fit. Now fix a test input $x_0$ and draw a new outcome there, $Y_0 = f(x_0) + \varepsilon_0$, with noise $\varepsilon_0$ independent of the training set. The **expected test error** at $x_0$ is

$$\operatorname{Err}(x_0) = \mathbb{E}\bigl[(Y_0 - \hat{f}(x_0))^2\bigr],$$

averaged over both the training set and the new noise. It answers one question: if this method were used again and again on fresh training samples, how far off would its prediction at $x_0$ be on average, in squared units?

Write $f_0 = f(x_0)$ and $\hat{f}_0 = \hat{f}(x_0)$, and let $\bar{f}_0 = \mathbb{E}[\hat{f}_0]$ be the average prediction over training sets, the thick curve in the figure of fits.

**Step 1: separate the noise.** Since $Y_0 = f_0 + \varepsilon_0$,

$$\mathbb{E}\bigl[(Y_0 - \hat{f}_0)^2\bigr] = \mathbb{E}\bigl[\varepsilon_0^2\bigr] + 2\,\mathbb{E}\bigl[\varepsilon_0\,(f_0 - \hat{f}_0)\bigr] + \mathbb{E}\bigl[(f_0 - \hat{f}_0)^2\bigr].$$

The first term is $\sigma^2$. In the second, $\varepsilon_0$ is independent of the training set and therefore of $\hat{f}_0$, so the expectation factors into $\mathbb{E}[\varepsilon_0]\,\mathbb{E}[f_0 - \hat{f}_0] = 0$. What remains is $\sigma^2 + \mathbb{E}[(f_0 - \hat{f}_0)^2]$: the noise, plus the expected squared distance between the fit and the truth.

**Step 2: separate the systematic part from the random part.** Add and subtract the average prediction:

$$\mathbb{E}\bigl[(f_0 - \hat{f}_0)^2\bigr] = \mathbb{E}\bigl[\bigl((f_0 - \bar{f}_0) + (\bar{f}_0 - \hat{f}_0)\bigr)^2\bigr] = (f_0 - \bar{f}_0)^2 + 2\,(f_0 - \bar{f}_0)\,\mathbb{E}\bigl[\bar{f}_0 - \hat{f}_0\bigr] + \mathbb{E}\bigl[(\hat{f}_0 - \bar{f}_0)^2\bigr].$$

The first term is a constant, since neither $f_0$ nor $\bar{f}_0$ depends on the particular training set. The middle term is zero, because $\mathbb{E}[\hat{f}_0] = \bar{f}_0$ by definition. Putting the steps together,

$$\operatorname{Err}(x_0) = \underbrace{\sigma^2}_{\text{irreducible error}} + \underbrace{\bigl(\bar{f}_0 - f_0\bigr)^2}_{\text{squared bias}} + \underbrace{\mathbb{E}\bigl[(\hat{f}_0 - \bar{f}_0)^2\bigr]}_{\text{variance}}.$$

In words: the expected squared error of a prediction is the noise variance, plus the square of how far the method's average prediction misses the truth, plus how much the prediction moves from one training set to another. This is the decomposition in Hastie, Tibshirani and Friedman (2009, §7.3, eq. 7.9) and James et al. (2021, §2.2.2, eq. 2.7); neither book writes out the proof, and James et al. call it "beyond the scope of this book". Each term has a direct meaning:

- The **irreducible error** $\sigma^2$ is the variation of outcomes around their mean at $x_0$. No method can remove it, because even the true $f$ would make it, so it sets a floor under the expected test error. ([[conditional-expectation|Conditional Expectation and the Laws of Total Expectation and Variance]] proves the general statement: among all functions of the input, the conditional mean of the outcome has the least mean squared error.)
- The **bias** $\bar{f}_0 - f_0$ is how far the method's average prediction is from the truth: a systematic error that more training samples of the same size would not average away. It comes from the method's assumptions, such as a straight line where the truth is curved.
- The **variance** is how much the prediction at $x_0$ moves from one training set to another. It comes from the method's sensitivity to the particular sample.

**Example (one prediction does not have a bias part and a variance part).** "This model's error is mostly variance" cannot be said of a single prediction from a single fitted model. That prediction has an error, but the error does not split; only the average of squared errors over training sets does. The terms add because the cross terms vanish, not because they are three independent sources of error in any physical sense.

**Example (a constant prediction still has variance).** Predicting the training mean for every input looks like a model that never changes, so its variance is easy to take for zero. It is not: the training mean moves with the sample, and with 20 points and noise standard deviation 0.3 its variance is $\sigma^2/n = 0.0045$, the degree-0 row of the simulation below. Only a prediction fixed before the data are seen has no variance.

The result is for squared error. For other losses, such as the 0-1 loss of classification, a decomposition of this additive form does not hold; the section on where the classical picture stops gives Hastie et al.'s example. Averaging $\operatorname{Err}(x_0)$ over the test inputs $x_0$ gives the expected test error of the method as a whole, and the squared bias and variance averaged in the same way (James et al., 2021, §2.2.2).

## Measuring each term by simulation

None of the three terms can be computed from a single real dataset, because the true $f$ and the distribution of training sets are unknown. In a simulation both are known, so each term can be measured directly. The setting is the one of the twenty measurements:

- true function $f(x) = \sin(5x)$ on $[0, 1]$;
- $n = 20$ training inputs fixed at $x_i = (i - 0.5)/20$, so 0.025, 0.075, up to 0.975;
- noise standard deviation $\sigma = 0.3$, so the irreducible error is $\sigma^2 = 0.09$;
- 10,000 training sets, each with fresh noise (seed 742);
- polynomials of degree 0 to 12 fitted to each set by least squares;
- the error measured at 201 test inputs evenly spaced on $[0, 1]$.

For each degree and each test input, the 10,000 fitted values give a mean, which is compared with $f(x_0)$ to give the bias, and a variance. Averaging over the test inputs gives the table. As an independent check, each fitted model was also tested against a fresh noisy outcome at every test input, and the average squared error recorded. Values are rounded to four decimals.

| Degree | Squared bias | Variance | $\sigma^2$ | Sum | Measured test MSE | Training MSE |
|---|---|---|---|---|---|---|
| 0 | 0.5072 | 0.0045 | 0.09 | 0.6017 | 0.6022 | 0.5930 |
| 1 | 0.1756 | 0.0091 | 0.09 | 0.2747 | 0.2749 | 0.2527 |
| 2 | 0.0533 | 0.0138 | 0.09 | 0.1570 | 0.1573 | 0.1273 |
| 3 | 0.0036 | 0.0186 | 0.09 | 0.1122 | 0.1125 | 0.0750 |
| 4 | 0.0004 | 0.0237 | 0.09 | 0.1141 | 0.1143 | 0.0677 |
| 5 | 0.0000 | 0.0292 | 0.09 | 0.1192 | 0.1194 | 0.0629 |
| 6 | 0.0000 | 0.0356 | 0.09 | 0.1256 | 0.1258 | 0.0583 |
| 8 | 0.0000 | 0.0548 | 0.09 | 0.1448 | 0.1449 | 0.0493 |
| 10 | 0.0000 | 0.1149 | 0.09 | 0.2049 | 0.2048 | 0.0405 |
| 11 | 0.0000 | 0.2270 | 0.09 | 0.3170 | 0.3169 | 0.0361 |
| 12 | 0.0002 | 0.6172 | 0.09 | 0.7074 | 0.7073 | 0.0316 |

The sum of the three terms matches the directly measured test error to within 0.0005 at every one of the 13 degrees, as the derivation requires. (Degrees 7 and 9 follow the same pattern and are omitted; the script prints all thirteen.)

{{figure: decomposition.svg | The decomposition measured over 10,000 simulated training sets. Squared bias falls quickly and is near zero from degree 4 on; variance rises slowly, then steeply after degree 9. Their sum plus the noise variance, the expected test error, is U-shaped with its minimum at degree 3. Training MSE falls at every degree and passes below the noise level of 0.09 at degree 3, a sign that it rewards fitting noise.}}

The table shows the tradeoff in its classical form. Squared bias falls from 0.507 for a constant to 0.004 for a cubic, and is below 0.0005 from degree 4 on: $\sin(5x)$ on $[0, 1]$ is well approximated by a low-degree polynomial. (The 0.0002 at degree 12 is simulation noise; the exact value rounds to 0.0000 from degree 5 on.) Variance rises with every added coefficient, slowly at first and then steeply. The expected test error is lowest at degree 3, 0.1122, and degree 12 is 6.3 times worse, 0.7074, even though its bias is essentially zero: almost all of degree 12's error is variance. Degree 4 comes second, 0.0019 above degree 3.

**Example (the best model is where bias equals variance).** A common reading of the U-shaped curve puts its minimum where squared bias and variance are equal. Here they are far from equal at the minimum: at degree 3 the variance, 0.0186, is about 5.1 times the squared bias, 0.0036. What is minimized is their sum, and where it bottoms out depends on how fast each term changes, not on where the two curves cross.

Every number in the table can also be computed exactly, without simulation. A least-squares fit is linear in the outcomes: the fitted value at $x_0$ is $\hat{f}(x_0) = \mathbf{h}(x_0)^{\mathsf{T}} \mathbf{y}$ for a weight vector $\mathbf{h}(x_0)$ that depends only on the inputs. Its mean is therefore $\mathbf{h}(x_0)^{\mathsf{T}} \mathbf{f}$, where $\mathbf{f}$ holds the true values $f(x_i)$, and its variance is $\sigma^2 \lVert \mathbf{h}(x_0) \rVert^2$ (Hastie et al., 2009, eq. 7.11). The exact totals agree with the simulated ones to within 0.0033, the largest gap being at degree 11, where the variance is large and its simulated estimate least precise. The exact minimum is also at degree 3, 0.1121.

### Bias and variance at one test input

The averages over test inputs hide how the terms behave at a single point. At $x_0 = 0.9$, where $f(0.9) = -0.9775$, the 10,000 simulated fits give:

| Degree | Mean prediction | Bias | Standard deviation | Bias² + variance + 0.09 | Measured |
|---|---|---|---|---|---|
| 1 | −0.6609 | +0.3166 | 0.1149 | 0.2035 | 0.2041 |
| 3 | −0.9705 | +0.0071 | 0.1357 | 0.1085 | 0.1103 |
| 9 | −0.9756 | +0.0019 | 0.2228 | 0.1396 | 0.1427 |

The straight line predicts $-0.66$ on average at $x_0 = 0.9$, a bias of $+0.32$: near the right end the line runs above the falling curve, every time. Its predictions vary little from sample to sample (standard deviation 0.115). The cubic and the degree-9 polynomial are both nearly unbiased there and differ in their spread, 0.136 against 0.223. Each row's sum agrees with the directly measured squared error to within 0.0031. That gap is within 1.6 standard errors of the measured value, whose standard errors over the 10,000 sets are 0.0016 to 0.0025, so it is consistent with simulation error.

### Where the variance of a least-squares fit comes from

For a least-squares fit with $p$ coefficients and noise variance $\sigma^2$, the variance of the fitted values averaged over the $n$ training inputs is exactly $\sigma^2 p / n$ (Hastie et al., 2009, §7.3, the text before eq. 7.12; Worked problem 1 below proves it). Each coefficient adds the same amount, $\sigma^2 / n = 0.0045$ here. The script's exact calculation agrees: the average variance at the training inputs is 0.0045 for degree 0, 0.0180 for degree 3 and 0.0585 for degree 12, which is $0.0045 \times (d + 1)$.

Over the whole interval the variance of a high-degree fit is larger, 0.6172 for degree 12 against 0.0585 at the training inputs. A high-degree polynomial is pinned near the data points but free to swing between them, and most of all beyond the outermost points, 0.025 and 0.975; the fits in the figure show the swings near the ends. Variance is therefore a property of where predictions are made as well as of the model: a model can be stable where data are dense and erratic where they are sparse, the same danger that [[introduction-to-regression|Introduction to Regression]] describes for extrapolation. Worked problem 3 locates the variance input by input.

## Why training error misleads

The training MSE, the last column of the simulation's table, is the average squared residual on the 20 points each model was fitted to. It falls at every degree, from 0.593 to 0.032, and from degree 3 on it is below the noise variance of 0.09, the smallest expected squared error any predictor can achieve on new outcomes. A fitted model looks better on its own sample than it will on new outcomes, and a degree-12 polynomial with 13 coefficients and 20 points is partly memorizing its sample.

For least squares the understatement can be computed. Suppose a model with $p$ coefficients is fitted to $n$ points with noise variance $\sigma^2$. When the model has no bias, its expected training MSE is $\sigma^2 (1 - p/n)$: for degree 12, $0.09 \times (1 - 13/20) = 0.0315$, against the simulated 0.0316. Its expected error on fresh outcomes at the same inputs is $\sigma^2 (1 + p/n)$, the noise plus the average variance $\sigma^2 p / n$. The gap between the two, $2 p \sigma^2 / n$, is the **optimism** of the training error (Hastie et al., 2009, §7.4, eq. 7.24, for a linear fit with $p$ basis functions and additive errors). Worked problem 1 derives both expectations with the bias included and shows that the bias cancels from the gap, so the optimism is $2p\sigma^2/n$ whether the model is biased or not, and it grows in proportion to the number of coefficients.

Two remedies follow. One estimates the optimism and adds it back to the training error: Mallows' $C_p$ and AIC do this (Hastie et al., 2009, §7.5), and BIC replaces the factor 2 by $\log n$, so it penalizes coefficients more heavily once $n$ exceeds $e^2 \approx 7.4$ (§7.7); such criteria are tools of [[model-selection|Model Selection]]. [[optimism-and-degrees-of-freedom|Optimism and Effective Degrees of Freedom]] proves the identity behind the gap for any fitting rule, and [[akaike-information-criterion|Akaike's Information Criterion, Derived]] derives AIC's penalty from the log-likelihood. The other remedy, which works for any loss and any fitting method, is to measure error on data the model never saw, by a held-out test set or [[cross-validation|cross-validation]] (Hastie et al., 2009, §7.4). In expectation, the K-fold cross-validation estimate is the error of a model fitted to the smaller training part of each split, not to all the data ([[cross-validation-theory|What Cross-Validation Estimates]], section "What K-fold cross-validation estimates").

## More data shifts the balance

Variance falls as the amount of data grows, while bias depends mainly on the form of the model, so more data makes more flexible models affordable. The least-squares variance shows it directly: averaged over the training inputs it is $\sigma^2 p / n$, which shrinks as $n$ grows, while the bias of a polynomial of fixed degree changes little. Repeating the exact calculation with 80 training inputs instead of 20, spaced in the same way:

{{figure: sample-size.svg | Expected test error against polynomial degree with 20 training points (the simulation) and 80 (exact); circles mark each minimum. With 80 points the variance is much smaller, the curve is almost flat beyond degree 3, the best degree moves from 3 to 4, and degree 12 costs little: 0.106, against 0.707 with 20 points.}}

With $n = 80$ the minimum moves from degree 3 to degree 4 (0.0962, against the exact 0.1121 at degree 3 with $n = 20$), and degree 12 is only slightly worse (0.1063, against the exact 0.7065 with $n = 20$). The squared bias at each degree is almost unchanged (0.0532 against 0.0533 at degree 2, both exact); the gain is almost all in variance. Over more sample sizes, with the same function, noise level and spacing, the exact calculation puts the best degree at 3 for $n = 20$, 4 for 40, 80 and 160, and 5 for 320 and 640, among degrees 0 to 12. In this setting the best complexity grows with the amount of data, and slowly. A model that overfits a small study can be the right choice for a large one, so a fixed number of observations per coefficient cannot be the right rule everywhere. The script did not vary the noise level or the true function, so how the best degree moves with them was not measured here.

## Nearest neighbors on the diabetes data

On real data the three terms cannot be separated, because the truth is unknown, but the tradeoff still shows in the test error. The diabetes study records, for 442 patients, ten baseline measurements and a measure of disease progression one year later (Efron, Hastie, Johnstone and Tibshirani, 2004, §1); [[introduction-to-regression|Introduction to Regression]] and [[multiple-linear-regression|Multiple Linear Regression]] use it too. Here progression is predicted from two of the measurements, BMI and the serum measurement S5, by **k-nearest-neighbor regression**: to predict for a new patient, find the $k$ training patients closest in BMI and S5, each standardized with the training split's mean and standard deviation, and average their progression. [[k-nearest-neighbors|K-Nearest Neighbors]] describes the method; here it matters only that $k$ controls flexibility. With $k = 1$ each prediction copies a single patient, and with $k$ equal to the whole training set every prediction is the overall mean.

For nearest neighbors the decomposition takes a simple form. Treat the training inputs as fixed and let the noise be the only randomness. The prediction at $x_0$ is the mean of $k$ outcomes, each with variance $\sigma^2$, so its variance is $\sigma^2 / k$. Its bias is the gap between $f(x_0)$ and the average of $f$ at the $k$ neighbors, which Hastie et al. (2009, §7.3, eq. 7.10) say "will typically increase" as $k$ grows and the neighbors reach farther away:

$$\operatorname{Err}(x_0) = \sigma^2 + \Bigl[f(x_0) - \frac{1}{k}\sum_{\ell=1}^{k} f(x_{(\ell)})\Bigr]^2 + \frac{\sigma^2}{k},$$

where $x_{(\ell)}$ is the $\ell$-th nearest training input to $x_0$.

The 442 patients were split at random into 295 for training and 147 for testing, and the split repeated 100 times (seed 742). Ties in distance, which occur because 10 pairs of patients share the same BMI and S5, were broken by the patients' order in each shuffled training split, in effect at random. The table gives the mean squared errors averaged over the 100 splits, in squared units of progression, rounded to one decimal.

| $k$ | Training MSE | Test MSE | Test RMSE |
|---|---|---|---|
| 1 | 44.6 | 5,959.3 | 77.2 |
| 2 | 1,492.1 | 4,535.9 | 67.3 |
| 5 | 2,450.3 | 3,670.2 | 60.6 |
| 10 | 2,843.1 | 3,436.8 | 58.6 |
| 20 | 3,020.5 | 3,306.0 | 57.5 |
| 30 | 3,119.0 | 3,296.3 | 57.4 |
| 50 | 3,243.0 | 3,328.4 | 57.7 |
| 100 | 3,415.5 | 3,426.7 | 58.5 |
| 150 | 3,721.8 | 3,712.6 | 60.9 |

{{figure: knn-diabetes.svg | Nearest-neighbor regression of diabetes progression on BMI and S5, averaged over 100 random train/test splits, with flexibility increasing to the right. Training MSE falls to nearly zero at k = 1, while test MSE is lowest at k = 28 and rises steeply for small k. The dotted horizontal lines mark the test MSE of a least-squares plane on the same two inputs, below the best k on average, and of predicting the training mean.}}

With $k = 1$ the training error is almost zero, because each training patient is its own nearest neighbor; it is not exactly zero only because of the 10 shared pairs. The test error at $k = 1$, 5,959, is about as bad as predicting the training mean for everyone (5,935). As $k$ grows the test error falls to its minimum at $k = 28$, 3,295.9, an RMSE of 57.4, then rises slowly as the neighborhoods grow too wide. Mean training error stays below mean test error up to $k = 112$ and first reaches it at $k = 113$, where the model is too smooth to fit even its own data closely.

The minimum is shallow and located only roughly. $k = 29$ comes within 0.5 of $k = 28$, and every $k$ from 15 to 50 has a mean test MSE between 3,295.9 and 3,331.2. Across the 100 splits, the test MSE at $k = 28$ itself ranges from 2,954 to 3,754 between the 10th and 90th percentiles. Choosing a value under this uncertainty is the business of [[cross-validation|Cross-Validation]] and [[model-selection|Model Selection]].

A least-squares plane in the same two inputs has a mean test MSE of 3,223.1, lower than the best nearest-neighbor fit and lower than the mean at every $k$ from 1 to 150. The comparison favors nearest neighbors, whose $k = 28$ was chosen as the best on these same test sets. Paired by split, the plane's test MSE was lower than that of $k = 28$ on 75 of the 100 splits, by 72.8 on average (standard deviation of the differences 108.8). Because the splits share patients, their differences are not independent, and a plain paired t-test ($p \approx 10^{-9}$) overstates the evidence. The corrected resampled t-test of Nadeau and Bengio (2000, §3), which estimates the variance of the mean difference as $(1/100 + 147/295)$ times the variance of the 100 differences, in place of the plain test's $1/100$, to allow for the overlap, gives $t = -0.94$ with 99 degrees of freedom, $p = 0.35$; the authors note that this correction can overestimate or underestimate the variance, so the $p$-value is approximate. So the plane's lower mean is a description of these splits; the data do not establish that it predicts better. The comparison still shows the tradeoff between methods rather than within one. James et al. (2021, §3.5) explain when a parametric fit wins: when its form is close to the truth, a non-parametric method "incurs a cost in variance that is not offset by a reduction in bias". On these data the plane, with three coefficients, did at least as well on average as a nearest-neighbor fit tuned on the test sets themselves. [[cross-validation-theory|What Cross-Validation Estimates]] proves why the usual standard error of a cross-validated error is too small, the same overlap problem that the corrected test addresses here.

## Ways to move along the tradeoff

Every modeling decision that changes flexibility moves a model along the curve of bias against variance:

- **The form of the model**: polynomial degree, interaction terms, the number of inputs. Each added coefficient adds $\sigma^2/n$ to the average variance of a least-squares fit at its training inputs, and, for error at the training inputs, it pays off only if it removes more squared bias than that; over the whole interval a coefficient can cost far more (Worked problem 3).
- **Smoothing parameters**: $k$ in nearest neighbors, the depth of a tree, the number of hidden units in a network.
- **Regularization**: [[ridge-and-lasso-regression|ridge regression and the lasso]] keep all the inputs but shrink their coefficients toward zero. A shrunken fit is biased, deliberately, and has lower variance; if the decrease in variance exceeds the increase in squared bias, the shrinkage is worthwhile (Hastie et al., 2009, §7.3). The default penalty in scikit-learn's logistic regression, noted in [[logistic-regression|Logistic Regression]], is an example.
- **Averaging**: [[bagging|Bagging]] averages one method's fits to bootstrap samples; it derives that the ideal it imitates lowers expected squared error by exactly the variance of the prediction, leaving bias nearly unchanged. [[random-forests|Random Forests]] lowers the variance further by decorrelating the trees, at some cost in bias, and [[boosting|Boosting]] builds a flexible model from many rigid ones and measures the reduction in bias on a diagonal boundary that stumps cannot follow.
- **More data**, which lowers the variance of a least-squares fit at every degree, as the exact calculation with 80 points shows.

The tradeoff explains why parsimony often works. In the simulation, degrees 3 and 4 have expected test errors only 0.0019 apart, and degree 3 has the lower variance, 0.0186 against 0.0237. The one-standard-error rule turns that kind of near tie into a procedure: choose the simplest model whose estimated error is within one standard error of the best (Hastie et al., 2009, §7.10.1). Parsimony is a consequence of the tradeoff, not a principle that overrides it: with 320 points the exact calculation puts the best degree at 5, not 3, and when the truth is complex and the data plentiful, the more flexible model is the better one.

## Where the classical picture stops

**Classification.** The decomposition above is for squared error. For a classifier judged by its error rate, the 0-1 loss, the parts do not add. Hastie et al. (2009, §7.3.1) give the reason with an example: if the true probability of class 1 at some input is 0.9 and the expected value of a method's estimate is 0.6, the squared bias of the estimate is considerable, yet it adds no error beyond that of the best possible rule (whose error rate at that input is 0.1), because 0.6 is still on the right side of 0.5. In their words, "estimation errors that leave us on the right side of the decision boundary don't hurt". In their simulation the error rate is no longer the sum of squared bias and variance, and the two "seem to interact"; they conclude that the best tuning parameters "may differ substantially" between squared error and 0-1 loss. What does add for the error rate is a different split: [[empirical-risk-minimization|Empirical Risk Minimization]] divides a learned rule's excess error over the best possible classifier into an approximation error, the price of the class of rules, and an estimation error, the price of the sample, and [[vc-dimension|The VC Dimension]] proves how many examples empirical risk minimization needs to bring the second down. [[classification-loss-functions|Loss Functions for Classification]] treats the losses that act on probabilities, such as the squared loss, to which the decomposition here applies. The Information Retrieval collection's [[vector-space-classification|Vector Space Classification]] discusses the tradeoff for text classifiers, comparing linear classifiers with nearest neighbors.

**Double descent.** The U-shaped curve assumes that flexibility grows only by adding parameters that a model must fit exactly. When the number of parameters exceeds the number of observations, a least-squares fit can pass through every training point in infinitely many ways, and a method that picks the smallest of them, the minimum-norm solution, can predict well again. James et al. (2021, §10.8) demonstrate this **double descent** with natural spline fits to 20 points: test error rises to a peak where the number of basis functions equals the number of points, falls again beyond it "for a while, at least", and finally rises. Belkin, Hsu, Ma and Mandal (2019) report double descent for neural networks, random forests and boosting and argue that it reconciles the classical tradeoff with the practice of training very large models to zero training error. [[uniform-convergence|Why Classical Bounds Do Not Explain Deep Networks]] derives the exact risk of the minimum-norm fit in a Gaussian model of Belkin, Hsu and Xu, where the risk is infinite near the threshold. James et al. (2021, §10.8) explain why double descent does not contradict the tradeoff: the number of parameters stops measuring flexibility once a model interpolates, and their minimum-norm fit with 42 basis functions has lower variance than the one with 20. They add that most methods in their book do not show double descent, that a ridge penalty chosen well would have avoided the second peak and given lower test error, and that whether fitting to zero training error is advisable depends on the signal-to-noise ratio. The polynomial simulation on this page stops at degree 12, below the 20 points, so whether it shows double descent was not measured. The library's note on [[superposition-memorization-and-double-descent|Superposition, Memorization, and Double Descent]] describes a related observation in a toy neural network.

## Terms used on this page

- **Flexibility** (or complexity): the range of shapes a model can take; for a polynomial, its degree.
- **Underfitting**: a model too rigid for the pattern, wrong on training and new data alike.
- **Overfitting**: a model flexible enough to follow the noise of its training sample, right on it and wrong on new data.
- **Expected test error** $\operatorname{Err}(x_0)$: the squared error of a prediction at $x_0$ for a new outcome, averaged over training sets and the new noise.
- **Irreducible error**: the noise variance $\sigma^2$, the part of the expected test error that even the true regression function makes.
- **Bias**: the difference between a method's average prediction over training sets and the true mean outcome; its square enters the decomposition.
- **Variance**: the spread of a method's prediction at one input from one training set to another.
- **Training error** (training MSE): the average squared residual on the data a model was fitted to.
- **Optimism**: the amount by which expected training error falls short of the expected error on fresh outcomes at the same inputs; $2p\sigma^2/n$ for least squares with $p$ coefficients.
- **Interpolation threshold**: the smallest size at which a model can fit its training data exactly; for least squares, as many parameters as observations.
- **Minimum-norm solution**: among the many least-squares fits that interpolate the data beyond the threshold, the one with the smallest sum of squared coefficients.
- **Double descent**: test error that rises to a peak at the interpolation threshold and falls again beyond it.
- **Corrected resampled t-test**: Nadeau and Bengio's test for a mean difference over repeated random splits, which enlarges the variance estimate to allow for the overlap between splits.

## Worked problems

The problems extend the simulation of the twenty measurements: the 20 fixed inputs, $f(x) = \sin(5x)$ and $\sigma = 0.3$. Every number is computed exactly, with no simulation, by the article's script, which checks each with an assertion; values are rounded to four decimals.

**Problem 1 (the expected training error of least squares, with bias).** An unbiased least-squares fit with $p$ coefficients has expected training MSE $\sigma^2(1 - p/n)$ and average variance $\sigma^2 p / n$ at the training inputs. Derive both, without assuming that the fit is unbiased, and check the result against the training MSE column of the simulation's table.

*Solution.* Write the fitted values as $\hat{\mathbf{y}} = H \mathbf{y}$, with $H = A (A^{\mathsf{T}} A)^{-1} A^{\mathsf{T}}$ for the $n \times p$ design matrix $A$ (the pseudoinverse gives the same $H$). $H$ is symmetric and idempotent ($H H = H$), and its trace is $\operatorname{trace}\bigl((A^{\mathsf{T}} A)^{-1} A^{\mathsf{T}} A\bigr) = p$. Two facts follow.

- *Variance.* With $\mathbf{y} = \mathbf{f} + \boldsymbol{\varepsilon}$ and $\operatorname{Cov}(\boldsymbol{\varepsilon}) = \sigma^2 I$, $\operatorname{Cov}(\hat{\mathbf{y}}) = \sigma^2 H H^{\mathsf{T}} = \sigma^2 H$. The average of its diagonal is $\sigma^2 \operatorname{trace}(H) / n = \sigma^2 p / n$, whatever $\mathbf{f}$ is: 0.0045 per coefficient here.
- *Training error.* The residuals are $(I - H)\mathbf{y} = (I - H)\mathbf{f} + (I - H)\boldsymbol{\varepsilon}$. Squaring and taking expectations, the cross term vanishes because $\mathbb{E}[\boldsymbol{\varepsilon}] = \mathbf{0}$, and $\mathbb{E}[\boldsymbol{\varepsilon}^{\mathsf{T}} (I - H) \boldsymbol{\varepsilon}] = \sigma^2 \operatorname{trace}(I - H) = \sigma^2 (n - p)$, since $(I - H)^{\mathsf{T}}(I - H) = I - H$. So

$$\mathbb{E}[\text{training MSE}] = \sigma^2 \Bigl(1 - \frac{p}{n}\Bigr) + \frac{1}{n} \bigl\lVert (I - H) \mathbf{f} \bigr\rVert^2.$$

The second term is the average squared bias at the training inputs, because $H \mathbf{f} = \mathbb{E}[\hat{\mathbf{y}}]$. For degree 0 the two terms give $0.0855 + 0.5069 = 0.5924$ against the simulated 0.5930; for degree 1, $0.0810 + 0.1715 = 0.2525$ against 0.2527; for degree 3, $0.0720 + 0.0032 = 0.0752$ against 0.0750; for degree 12, $0.0315 + 0.0000 = 0.0315$ against 0.0316. The small gaps are the simulation's sampling error. The derivation also shows why the optimism does not depend on the bias. With fresh noise at the same inputs, the expected error is $\sigma^2 + \sigma^2 p / n$ plus the same bias term, so the gap between it and the expected training error is $2 \sigma^2 p / n$ for every $\mathbf{f}$: the bias term appears in both and cancels.

**Problem 2 (nearest neighbors on the same inputs).** Replace the polynomial by $k$-nearest-neighbor regression on the same 20 inputs, predicting at each of the 201 test inputs by the average of the $k$ nearest training outcomes. Compute the three terms exactly for each $k$ and compare the best $k$ with the best polynomial.

*Solution.* The training inputs are fixed, so the neighbors of each test input are fixed too, and the prediction at $x_0$ is the mean of $k$ outcomes. Its variance is $\sigma^2 / k$ and its mean is the average of $f$ over the $k$ neighbors, so the nearest-neighbor form of the decomposition (Hastie et al., 2009, eq. 7.10) gives the three terms with no simulation. Averaged over the test inputs:

| $k$ | Squared bias | Variance | Expected test error |
|---|---|---|---|
| 1 | 0.0025 | 0.0900 | 0.1825 |
| 2 | 0.0034 | 0.0450 | 0.1384 |
| 3 | 0.0058 | 0.0300 | 0.1258 |
| 4 | 0.0100 | 0.0225 | 0.1225 |
| 5 | 0.0166 | 0.0180 | 0.1246 |
| 10 | 0.0978 | 0.0090 | 0.1968 |
| 20 | 0.5072 | 0.0045 | 0.6017 |

The best is $k = 4$, at 0.1225. With $k = 20$ every prediction is the mean of all 20 outcomes, the degree-0 fit, and the row repeats the simulation table's first line. One convention matters: for 16 of the 201 test inputs the fourth and fifth nearest training inputs are equally far, so the 4-neighbor set depends on how the tie is broken. Breaking such ties toward the lower or toward the higher index changes no total for $k$ from 1 to 20 by more than 0.0007, and $k = 4$ is best either way.

The cubic's exact expected error is 0.1121 (0.1122 simulated), lower than the best nearest-neighbor fit. The two methods spend their flexibility differently. The cubic uses all 20 points to estimate 4 coefficients, so its average variance at the training inputs is $4 \times 0.0045 = 0.018$, while a 4-neighbor average uses only 4 points and has variance 0.0225 everywhere. The neighbor average also pays a bias wherever $\sin(5x)$ curves across its four neighbors. Those neighbors lie up to 0.1 from $x_0$ for $x_0$ between 0.075 and 0.925, and up to 0.175 nearer the ends of the interval (at $x_0 = 0$ they are 0.025, 0.075, 0.125 and 0.175 away), so its squared bias at $k = 4$ (0.0100) is nearly three times the cubic's (0.0036). Here the truth is smooth and well approximated by a few global terms, and the global fit wins; the diabetes example makes the same comparison on real data, where the plane's advantage over the best $k$ was not established.

**Problem 3 (where the variance of a high-degree fit sits).** The averaged variance of degree 12 is 0.6172 over the test inputs but only 0.0585 at the training inputs. Compute the exact variance of the fitted value at single inputs for degrees 3 and 12, and say which inputs carry the average.

*Solution.* The fitted value at $x_0$ is $\mathbf{h}(x_0)^{\mathsf{T}} \mathbf{y}$, so its variance is $\sigma^2 \lVert \mathbf{h}(x_0) \rVert^2$.

| Degree | $x_0 = 0.5$ | $x_0 = 0.025$ (outermost input) | $x_0 = 0$ (end of the interval) |
|---|---|---|---|
| 3 | 0.0102 | 0.0506 | 0.0741 |
| 12 | 0.0424 | 0.0900 | 32.17 |

At the outermost training input the degree-12 variance equals $\sigma^2 = 0.09$ to four decimals: the fit there all but copies that point's own outcome. Beyond it, at $x_0 = 0$, only 0.025 away, the variance is 32.17, about 357 times the noise variance. The 201 test inputs include five on each side beyond the outermost training inputs (0 to 0.02 and 0.98 to 1), and these ten carry 88% of the summed variance. The cubic's variance also rises toward the ends, but only by a factor of about 7 from the center to $x_0 = 0$. This is the precise sense in which a flexible fit is erratic where data are sparse: the danger is concentrated at the edges, which an average over the interval hides.

## The choice of model is a choice of which errors to risk

For squared error, the expected error of a method's prediction is the noise, plus a systematic part that comes from what the method assumes, plus a random part that comes from the sample it happened to see. Added flexibility usually moves error from the first of those two parts to the second. In the simulation the best degree, 3 with 20 points, sat where their sum was smallest, with the variance about five times the squared bias, not equal to it. The balance point moves with the data: in the exact calculation for the same curve and noise it is degree 4 with 40 to 160 points and 5 with 320 or 640. It moves with the method too, and on the diabetes study the plane's lower mean error than a tuned nearest-neighbor fit was not established once the overlap between splits was allowed for. "Reducing bias increases variance" describes what usually happens when flexibility is adjusted within one family of models with the data held fixed; with 80 points instead of 20, the variance of every polynomial fell while its bias stayed almost the same. Geman, Bienenstock and Doursat (1992, §1, p. 2) put the dilemma for neural networks as nonparametric estimators: "whereas incorrect models lead to high bias, truly model-free inference suffers from high variance". Training error cannot show where a model sits between those failures: in the simulation it fell at every degree while expected error turned up after degree 3, and for least squares it is optimistic by $2p\sigma^2/n$ in expectation, whatever the bias. Only data the model has not seen can show how the choice worked out. Two limits travel with the picture: for 0-1 loss the additive split fails, and once a model interpolates its data, the number of parameters stops measuring its flexibility.

[[binary-classification-metrics|Binary Classification Metrics]] turns to classifiers, whose errors are counted in a confusion matrix rather than averaged as squares, and [[classification-loss-functions|Loss Functions for Classification]] and [[regression-loss-functions|Loss Functions for Regression]] give the scores themselves. [[training-validation-and-test-sets|Training, Validation, and Test Sets]] sets out how data must be divided for a score to be honest and shows that the winner of a comparison looks better than it is. [[cross-validation|Cross-Validation]] replaces one division by many and measures the bias and variance of the estimates for different numbers of folds, and [[model-selection|Model Selection]] derives Mallows' $C_p$ from the optimism of the training error and compares the selection rules against a known truth. In the Statistics collection, [[optimism-and-degrees-of-freedom|Optimism and Effective Degrees of Freedom]] proves the optimism for any fitting rule, and [[cross-validation-theory|What Cross-Validation Estimates]] proves what quantity a cross-validated error estimates and why its usual standard error is too small.

## In Python

The simulation needs only NumPy. A minimal version, measuring squared bias and variance for one degree:

```python
import numpy as np

rng = np.random.default_rng(742)
f = lambda x: np.sin(5 * x)
x = (np.arange(20) + 0.5) / 20                # training inputs
grid = np.linspace(0, 1, 201)                 # test inputs
degree, sigma, R = 3, 0.3, 10_000

preds = np.empty((R, grid.size))
for r in range(R):
    y = f(x) + rng.normal(0, sigma, x.size)
    coef = np.polynomial.legendre.legfit(2 * x - 1, y, degree)
    preds[r] = np.polynomial.legendre.legval(2 * grid - 1, coef)

bias2 = np.mean((preds.mean(axis=0) - f(grid)) ** 2)
variance = np.mean(preds.var(axis=0))
print(bias2, variance, bias2 + variance + sigma ** 2)   # about 0.0036, 0.0186, 0.112
```

The polynomial is fitted in the Legendre basis on $[-1, 1]$, which gives the same fitted values as powers of $x$ but avoids the numerical trouble that powers cause at high degrees. The loop draws different noise from the article's script, which generates all 10,000 training sets at once, so its printed values agree with the table to about three decimals. For nearest neighbors, scikit-learn's `KNeighborsRegressor(n_neighbors=k)` fits the model, and a `StandardScaler` in a pipeline puts the inputs on a common scale. The numbers in this article are computed by `tools/experiments/data-science/bias-variance-tradeoff.py` in the site's repository, run with NumPy 2.2.5, SciPy 1.15.2 and scikit-learn 1.6.1 (which supplies the diabetes data).

## References

- Belkin, M., Hsu, D., Ma, S., and Mandal, S. (2019). Reconciling modern machine-learning practice and the classical bias–variance trade-off. *Proceedings of the National Academy of Sciences*, 116(32), 15849–15854. Authors' preprint, arXiv:1812.11118v2.
- Efron, B., Hastie, T., Johnstone, I., and Tibshirani, R. (2004). Least angle regression. *The Annals of Statistics*, 32(2), 407–499. Authors' preprint, arXiv:math/0406456.
- Geman, S., Bienenstock, E., and Doursat, R. (1992). Neural networks and the bias/variance dilemma. *Neural Computation*, 4(1), 1–58.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Twelfth printing.
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Corrected printing, June 2023.
- Nadeau, C., and Bengio, Y. (2000). Inference for the generalization error. In *Advances in Neural Information Processing Systems 12 (NIPS 1999)*. https://proceedings.neurips.cc/paper_files/paper/1999/hash/7d12b66d3df6af8d429c1a357d8b9e1a-Abstract.html
