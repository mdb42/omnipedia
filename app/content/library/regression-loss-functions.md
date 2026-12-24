---
title: Loss Functions for Regression
summary: How a regression model's errors are reduced to one number, and what each choice measures. Mean squared error, its root and mean absolute error computed by hand on five diabetes patients, with the bounds that tie RMSE to MAE; the mean, median and quantiles as the best constants under squared, absolute and pinball loss, and the error models under which squared and absolute loss are likelihoods; Huber's loss and what one corrupted value does to a fitted line and to a test score; five models compared on 148 held-out patients, with paired tests; the two versions of test $R^2$; and the pitfalls of percentage errors.
tags: data science, regression, loss functions, MSE, RMSE, MAE, robust regression
parent: evaluating-model-performance
---

Minimizing squared, absolute or pinball loss makes a model estimate the conditional mean, median or $\tau$-quantile of the outcome, proved here for a constant prediction. RMSE lies between MAE and $\sqrt{n}$ times MAE; for normal errors their ratio is $\sqrt{\pi/2} = 1.2533$. On one seeded split of a diabetes study (294 training, 148 test patients), one corrupted training value raised the least-squares slope on BMI from 9.97 to 15.53, while the least absolute deviations and Huber slopes moved under half a unit; one corrupted test value multiplied the test MSE by 5.25 and left the median absolute error unchanged. A 65-column model fits its training data best but has test RMSE 61.27 against 55.54 for three inputs, a gap not significant in a paired test over the test patients (Holm-adjusted p = 0.31). Percentage errors need an outcome with a true zero. Limits: one split; the tests take the test patient as the unit, conditional on the one training set.

A least-squares line through five patients from a diabetes study predicts each one's disease progression after a year from body mass index (BMI), and it misses each of them. Its residuals, the observed values minus the predictions, are $-11.83$, $-48.03$, $-15.76$, $+68.95$ and $+6.67$ progression units. To say how well the line predicts, or to compare it with another line, those five numbers have to become one. Squaring them and averaging gives one answer; averaging their sizes gives another; and when a few errors are large the two answers can rank models differently. Patient 4, whose miss is the largest, carries 45.6% of the total size of the misses but 63.4% of their total square.

A **loss function** assigns a cost to each error, and the average cost over a set of cases is a **regression metric**. The choice matters in three places. A model is fitted by minimizing a loss, and the loss decides what the fitted model estimates: the mean of the outcome, its median or some other quantile. A model is evaluated by a metric on cases it was not fitted to, and the metric decides which errors the evaluation notices. And models are compared by a metric, which can rank them differently from another metric when their errors differ in shape rather than size.

This page assumes the least-squares line of [[simple-linear-regression|Simple Linear Regression]] and the models with several inputs of [[multiple-linear-regression|Multiple Linear Regression]]. It is the site's home of the regression metrics (MSE, RMSE, MAE, median absolute error and MAPE), of the best constant under squared, absolute and pinball loss, and of Huber's loss as a defense against outliers; [[classification-loss-functions|Loss Functions for Classification]] treats losses on classes and probabilities. The running example is the diabetes study of Efron, Hastie, Johnstone and Tibshirani (2004, §1 and Table 1): 442 patients, ten baseline measurements and a measure of disease progression one year after baseline. The page follows Hastie, Tibshirani and Friedman (2009, §2.4, §2.6.3 and §10.6) and Hyndman and Koehler (2006, §2.1 and §2.2).

## Three metrics computed by hand

The five patients' residuals are the starting point. Write $e_i = y_i - \hat{y}_i$ for the residual of case $i$, the observed value minus the prediction, over $n$ cases. The three standard metrics are the **mean squared error**, its square root and the **mean absolute error**:

$$\mathrm{MSE} = \frac{1}{n}\sum_{i=1}^{n} e_i^2, \qquad \mathrm{RMSE} = \sqrt{\mathrm{MSE}}, \qquad \mathrm{MAE} = \frac{1}{n}\sum_{i=1}^{n} |e_i|.$$

For the five patients (squares computed from unrounded residuals and rounded to one decimal):

| Patient | Residual $e$ | $e^2$ | $\lvert e \rvert$ |
|---|---|---|---|
| 1 | −11.83 | 139.8 | 11.83 |
| 2 | −48.03 | 2,306.7 | 48.03 |
| 3 | −15.76 | 248.4 | 15.76 |
| 4 | 68.95 | 4,753.9 | 68.95 |
| 5 | 6.67 | 44.4 | 6.67 |
| Sum | 0 | 7,493.22 | 151.23 |

So $\mathrm{MSE} = 7{,}493.22/5 = 1{,}498.64$, $\mathrm{RMSE} = \sqrt{1{,}498.64} = 38.71$ and $\mathrm{MAE} = 151.23/5 = 30.25$. The residuals sum to zero because the line was fitted by least squares with an intercept, and their sum of squares is the residual sum of squares (RSS) that least squares minimized, so the MSE of a least-squares fit on its own data is RSS$/n$.

The **units** of the three metrics differ. MSE is in squared progression units, which have no direct meaning. RMSE and MAE are in progression units, the scale of the outcome: the line misses these patients by about 30 to 39 units. MAE is the average size of a miss. RMSE is a root-mean-square size, which weights large misses more heavily.

The **weighting** differs too. Patient 4's residual of 68.95 is 45.6% of the sum of absolute residuals but 63.4% of the sum of squared residuals. Squaring makes a residual twice as large count four times as much, so MSE and RMSE are dominated by the largest errors, and MAE much less so.

### RMSE lies between MAE and √n times MAE

For any set of residuals, $\mathrm{RMSE} \ge \mathrm{MAE}$. The difference of their squares is

$$\mathrm{RMSE}^2 - \mathrm{MAE}^2 = \frac{1}{n}\sum_i |e_i|^2 - \Bigl(\frac{1}{n}\sum_i |e_i|\Bigr)^2,$$

which is the variance of the absolute residuals over the $n$ cases, and a variance is never negative. The two metrics are equal only when every residual has the same size. The more the sizes of the errors vary, the more RMSE exceeds MAE, so the ratio RMSE/MAE is a rough indicator of how much a few large errors dominate; that reading is the site's, a description of the ratio and not a test. For normally distributed errors with mean 0 and standard deviation $\sigma$, the expected absolute error is $\sigma\sqrt{2/\pi}$ (Problem 2 below derives it), so the ratio is $\sqrt{\pi/2} = 1.2533$. For the five patients it is $38.71/30.25 = 1.280$.

In the other direction, $\mathrm{RMSE} \le \sqrt{n}\,\mathrm{MAE}$, with equality when one case carries all of the error. The reason is that $\sum_i e_i^2 \le \bigl(\sum_i |e_i|\bigr)^2$: the square of the sum adds the cross products $2|e_i||e_j|$, which are never negative and are all zero only when at most one $e_i$ is nonzero. Dividing by $n^2$ and taking square roots gives $\mathrm{RMSE}/\sqrt{n} \le \mathrm{MAE}$. For the five patients the bounds read $30.25 \le 38.71 \le \sqrt{5} \times 30.25 = 67.63$.

Since RMSE is an increasing function of MSE, the two always rank models in the same order on the same cases. They carry the same information about the ranking, and RMSE is often preferred to MSE because it is on the same scale as the data (Hyndman and Koehler, 2006, §2.1).

## What each loss is estimating

A loss function does more than score a model: it determines what a model fitted by minimizing it estimates. The simplest case shows this exactly. Predict every one of the 442 patients with one constant $c$, and ask which $c$ minimizes each loss.

**Squared loss.** The average squared error, $\frac{1}{n}\sum (y_i - c)^2$, has derivative $-\frac{2}{n}\sum (y_i - c)$, which is zero when $c = \frac{1}{n}\sum y_i = \bar{y}$, and the second derivative, 2, is positive. The best constant under squared loss is the **mean**.

**Absolute loss.** The average absolute error, $\frac{1}{n}\sum |y_i - c|$, is not differentiable where $c$ equals some $y_i$. Away from those points its slope is $\frac{1}{n}$ times the number of $y_i$ below $c$ minus the number above, because raising $c$ a little lengthens the miss for every value below it and shortens it for every value above. The slope is negative while fewer than half the values lie below $c$ and positive once more than half do, so the minimum is where the counts balance: the **median**.

For the 442 patients the mean progression is 152.13 and the median 140.5. The distribution has a longer right tail (skewness 0.44), which pulls the mean above the median. Each constant wins on its own loss:

| Constant prediction | MSE | RMSE | MAE |
|---|---|---|---|
| mean, 152.13 | 5,929.9 | 77.01 | 65.76 |
| median, 140.5 | 6,065.2 | 77.88 | 65.04 |

{{figure: best-constant.svg | The error of predicting every patient's progression with one constant c. Mean squared error is a parabola with its minimum at the mean, 152.1. Mean absolute error is piecewise linear with its minimum at the median, 140.5. Each loss prefers its own center.}}

The same holds for models with inputs. A model fitted by minimizing expected squared error estimates the **conditional mean** of the outcome given the inputs, and one fitted by minimizing expected absolute error estimates the **conditional median**; for error distributions symmetric about zero the two are the same (Hastie, Tibshirani and Friedman, 2009, §2.4, eq. 2.18, p. 20, and §10.6, p. 349). [[conditional-expectation|Conditional Expectation and the Laws of Total Expectation and Variance]] proves the squared-error half: among all functions of the inputs, the conditional mean has the least expected squared error. The argument for the median is the one above, applied to the distribution of the outcome at each value of the inputs. The choice of loss is therefore a choice of target. A plan for the average patient's resources wants the mean; a prediction meant to be as likely too high as too low for an individual patient is a median.

**Squared and absolute loss as likelihoods.** Squared and absolute loss each correspond to a model of the errors. If the errors are independent and normal with variance $\sigma^2$, the log-likelihood of the data is a constant minus $\sum_i e_i^2 / (2\sigma^2)$, so for every $\sigma$ the coefficients that maximize the likelihood are the ones that minimize the sum of squares (Hastie et al., 2009, §2.6.3, eqs. 2.34 and 2.35; [[maximum-likelihood-estimation|Maximum Likelihood Estimation]] proves it for a line). If instead the errors follow a Laplace (double exponential) distribution, with density $\frac{1}{2b}e^{-|e|/b}$ for a scale $b > 0$, the log-likelihood is $-n\ln(2b) - \sum_i |e_i|/b$, and for every $b$ it is largest where $\sum_i |e_i|$ is smallest: least absolute deviations is maximum likelihood under Laplace errors. The two log-densities differ in how they fall: quadratically in $e$ for the normal and linearly for the Laplace, so a large error lowers the Laplace likelihood far less, and a fit under that model has less reason to bend toward it.

### Quantile loss

Absolute loss is the special case $\tau = 1/2$ of the **quantile** or **pinball** loss. For a level $\tau$ between 0 and 1,

$$\rho_\tau(e) = \begin{cases} \tau\, e & e \ge 0, \\ (\tau - 1)\, e & e < 0, \end{cases}$$

which charges $\tau$ per unit for under-prediction (a positive residual) and $1 - \tau$ per unit for over-prediction. The best constant follows from the slope, as for the median. Away from the data values, raising $c$ by a small amount lowers the loss of each of the $n_{>}$ values above $c$ at the rate $\tau$ and raises the loss of each of the $n_{<}$ values below it at the rate $1 - \tau$, so the average loss has slope $\bigl[(1 - \tau)\,n_{<} - \tau\,n_{>}\bigr]/n$. With $n_{<} + n_{>} = n$ this is $(n_{<} - \tau n)/n$: negative while fewer than a fraction $\tau$ of the values lie below $c$ and positive once more do. The minimum is where that fraction passes $\tau$, which is the $\tau$-quantile of the data. At $\tau = 1/2$ the two rates are equal and the argument is the one for the median. At $\tau = 0.9$ the best constant has 90% of the observations at or below it (Problem 1 below finds it for the 442 patients: 265).

Koenker and Bassett (1978, abstract, p. 33) showed that the minimization problem yielding the ordinary sample quantiles generalizes to the linear model, giving a new class of statistics they named **regression quantiles**, with the estimator that minimizes the sum of absolute residuals as an important special case. Such a model describes how a chosen quantile of the outcome, rather than its mean, depends on the inputs. Quantile loss suits problems where the two directions of error have different costs, such as stocking enough supplies to meet demand nine days in ten.

## Robustness to outliers

Squared error's emphasis on large residuals also makes it fragile, and the derivative of the loss says by how much. The derivative is the pull a residual exerts on the fit. For squared loss $e^2/2$, the pull is $e$ itself: a residual ten times larger pulls ten times harder, without limit. For absolute loss the pull is $\pm 1$ whatever the size of the residual. Hastie et al. (2009, §10.6, p. 349) summarize the consequence: on finite samples squared-error loss "places much more emphasis on observations with large absolute residuals", so it is far less robust, and its performance degrades for long-tailed errors and grossly mismeasured outcomes. The **Huber loss** (Huber, 1964, as cited by Hastie et al., 2009, §10.6) is quadratic for small residuals and linear for large ones:

$$\rho_\delta(e) = \begin{cases} \tfrac{1}{2} e^2 & |e| \le \delta, \\ \delta\,|e| - \tfrac{1}{2}\delta^2 & |e| > \delta. \end{cases}$$

Within $\delta$ of zero it behaves like least squares; beyond $\delta$ its pull is capped at $\delta$, as with absolute loss. Hastie et al. (2009, §10.6, eq. 10.23) write the same loss scaled by 2 and describe criteria of this kind as resistant to gross outliers "while being nearly as efficient as least squares for Gaussian errors". The threshold $\delta$ is in the units of the residuals. scikit-learn's `HuberRegressor` (version 1.6.1) estimates a scale $\sigma$ for the residuals along with the coefficients and applies squared loss where $|e/\sigma|$ is below its threshold `epsilon`, absolute loss above it; the default is `epsilon=1.35` (scikit-learn developers, 2025). That default was used throughout this page and not tuned; how the best threshold depends on the data, and on the metric that judges the fit, was not measured here.

{{figure: loss-shapes.svg | Left: squared, absolute and Huber losses (threshold 1) as functions of the residual. Right: their derivatives, the pull each residual exerts on the fit. The pull of a squared residual grows without limit; absolute and Huber losses cap it, so one wild value cannot drag the fit arbitrarily far.}}

### One bad value in the training data

A single corrupted value shows the difference between the three losses. The 442 patients were split at random into 294 for training and 148 for testing (scikit-learn's `train_test_split`, `random_state=742`), and progression was regressed on BMI three ways: by least squares, by least absolute deviations (median regression) and by Huber regression (threshold 1.35 on the estimated scale, no penalty). Then one training value was corrupted. The training patient with the highest BMI, 42.2, had a progression of 242; it was changed to 2,420, the kind of error a misplaced decimal point produces. Each method was refitted, and every fit was scored on the 148 untouched test patients:

| Method | Training data | Intercept | BMI slope | Test RMSE | Test MAE |
|---|---|---|---|---|---|
| Least squares | clean | −105.97 | 9.974 | 59.39 | 49.99 |
| Least squares | one bad value | −245.37 | 15.528 | 64.16 | 52.02 |
| Least absolute deviations | clean | −153.98 | 11.531 | 58.00 | 47.70 |
| Least absolute deviations | one bad value | −164.40 | 12.000 | 58.41 | 47.87 |
| Huber | clean | −129.58 | 10.845 | 59.11 | 49.32 |
| Huber | one bad value | −141.19 | 11.315 | 59.33 | 49.27 |

{{figure: bad-value.svg | The 294 training patients, BMI against progression. One patient's progression of 242 (circled) was recorded as 2,420, far above the plot. The least-squares line swings up to chase it, its slope rising from 10.0 to 15.5. The least absolute deviations and Huber lines, fitted with the bad value too, stay with the cloud of points.}}

One value in 294 raised the least-squares slope by more than half, from 9.97 to 15.53, and its test RMSE from 59.39 to 64.16. The corrupted patient has the highest BMI in the training data, which gives it high **leverage**: a point whose input lies far from the center of the inputs pulls the fitted line toward itself ([[linear-regression-assumptions|Linear Regression Assumptions]]; [[regression-diagnostics|Leverage, Influence and Residual Diagnostics]] proves the leverage formulas). The two robust fits moved by less than half a unit of slope (0.47 each), and their test RMSE and MAE changed by less than half a unit.

On the clean data the three lines differ too. The least absolute deviations line is steeper than the least-squares line, so the two cross, at a BMI of 30.8: below it the median-regression line lies under the least-squares line (76.6 against 93.5 at a BMI of 20), and above it, where 50 of the 294 training patients lie, it lies over it. The outcome's right skew overall, with its mean above its median, does not by itself say which line is higher at a given BMI, since the shape of the distribution of progression may change with BMI; that reading is the site's, and the conditional distributions were not examined here.

Robust losses are not a substitute for looking at the data. A value of 2,420 where every other value is below 350 should be found and corrected before any model is fitted. Robust fitting matters where bad values cannot all be found, as in large automated pipelines, or where the error distribution has heavy tails.

### One bad value in the test data

The same fragility affects evaluation. The model with three inputs (BMI, blood pressure and the serum measurement S5), fitted by least squares to the clean 294 training patients, has test MSE 3,085.0, RMSE 55.54, MAE 45.48 and **median absolute error** (the median of the $|e_i|$) 38.51 on the 148 test patients. Changing one test patient's progression from 163 to 1,630, with the model's prediction for that patient 235.3, changes them as follows:

| Metric | Clean test data | One bad value | Factor |
|---|---|---|---|
| MSE | 3,085.0 | 16,191.9 | 5.25 |
| RMSE | 55.54 | 127.25 | 2.29 |
| MAE | 45.48 | 54.41 | 1.20 |
| Median absolute error | 38.51 | 38.51 | 1.00 |

One value in 148 multiplied the MSE by more than five and the RMSE by more than two. The MAE rose by a fifth, and the median absolute error did not move, because changing one residual that already lay above the median leaves the median where it was. The RMSE/MAE ratio of the corrupted test set is $127.25/54.41 = 2.34$, far above the 1.22 of the clean one, so a large gap between RMSE and MAE, or a sudden change in RMSE, is a reason to look at the largest residuals before drawing conclusions. The choice among these metrics should still follow from what the errors cost. If large errors are disproportionately harmful, RMSE measures what matters, and its sensitivity is the point. If every unit of error costs the same, MAE does.

## Comparing models on held-out patients

A metric computed on the data a model was fitted to measures fit, not prediction. Five least-squares models were fitted to the 294 training patients of the seeded split (294 training and 148 test patients, `random_state=742`) and evaluated on its 148 test patients. They range from the training mean alone to all ten baseline variables with every square and pairwise product (degree 2, 65 columns), the polynomial models of [[multiple-linear-regression|Multiple Linear Regression]].

| Model | Columns | Training RMSE | Training MAE | Test MSE | Test RMSE | Test MAE | Test $R^2$ |
|---|---|---|---|---|---|---|---|
| training mean only | 0 | 78.77 | 67.69 | 5,476.2 | 74.00 | 64.10 | −0.053 |
| BMI | 1 | 64.13 | 53.44 | 3,526.9 | 59.39 | 49.99 | 0.322 |
| BMI, BP, S5 | 3 | 56.05 | 46.51 | 3,085.0 | 55.54 | 45.48 | 0.407 |
| all ten | 10 | 53.27 | 43.18 | 3,096.9 | 55.65 | 44.26 | 0.404 |
| all ten, degree 2 | 65 | 47.32 | 37.04 | 3,754.3 | 61.27 | 48.14 | 0.278 |

Training error falls with every added column, from an RMSE of 78.77 to 47.32. Test error does not. The degree-2 model, which fits its training data best by a wide margin, has a higher test RMSE (61.27) than the three-input and ten-input models (55.54 and 55.65), close to that of BMI alone. The gap between its training RMSE and its test RMSE is the pattern of overfitting that [[bias-variance-tradeoff|The Bias-Variance Tradeoff]] explains.

How much of this ranking the 148 test patients establish is a separate question. Each model's errors are measured on the same patients, so the comparison is paired: for each patient, take the difference between two models' squared (or absolute) errors and test whether the mean difference is zero ([[paired-comparisons-of-models|Paired Comparisons of Models]] shows why a paired comparison has the smaller standard error). Five such two-sided [[paired-samples-t-test|paired t-tests]] were run, with Holm's correction over the five ([[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]]). The unit is the test patient, and the tests are conditional on the one training set: they ask whether these fitted models differ on patients like the test patients, not whether the methods would differ on another training sample.

| Comparison | Mean difference per patient | First model lower for | p | Holm-adjusted p |
|---|---|---|---|---|
| three inputs against all ten, squared error | −11.90 | 74 of 148 | 0.93 | 0.93 |
| three inputs against all ten, absolute error | 1.22 | 74 of 148 | 0.35 | 0.70 |
| degree 2 against three inputs, squared error | 669.32 | 73 of 148 | 0.08 | 0.31 |
| degree 2 against all ten, squared error | 657.43 | 68 of 148 | 0.08 | 0.31 |
| least absolute deviations against least squares on BMI, absolute error | −2.29 | 88 of 148 | 0.0025 | 0.012 |

The squared-error differences are dominated by a few patients: for degree 2 against three inputs, the five largest per-patient differences carry 99.3% of the summed difference. The t-test's normal approximation is therefore rough, so the script also ran a sign-flip randomization test of each mean difference (20,000 random sign assignments over the 148 patients, seed 0), which gave the same verdicts for all five comparisons (Holm-adjusted p = 0.93, 0.68, 0.29, 0.29 and 0.013, in the table's order). The degree-2 model's higher test MSE is not established by these tests: it has the lower squared error for 73 of the 148 patients against the three-input model, so its excess in mean squared error comes from the sizes of the per-patient differences, not their number. On the site's reading, the clearer sign of overfitting here is its gap between training and test RMSE (47.32 against 61.27), where the three-input model's two errors are close (56.05 and 55.54).

The three-input and ten-input models are where the metrics disagree. By test RMSE the three-input model is slightly better (55.54 against 55.65); by test MAE the ten-input model is (44.26 against 45.48). Their errors differ in shape rather than size: the ten-input model has the smaller typical error (median absolute error 38.25 against 38.51) and the larger worst error (163.2 against 153.2). Neither difference is significant on these patients (p = 0.93 for squared error and 0.35 for absolute error before correction), and each model has the smaller squared error for 74 of the 148. How much a single holdout estimate varies from one random split to another is measured in [[training-validation-and-test-sets|Training, Validation, and Test Sets]], and [[cross-validation|Cross-Validation]] averages over many splits; neither was applied to these five models here.

**$R^2$ on test data** is $1 - \mathrm{MSE}/\mathrm{MSE}_{\text{baseline}}$, the share of a baseline's squared error that the model removes, and it has two common versions, which differ in the baseline. scikit-learn's `r2_score`, used in the table, compares the model with the mean of the *test* outcomes (checked in the version 1.6.1 code), a prediction that could only be made after seeing them. Compared instead with the *training* mean, a baseline available before the test outcomes are seen, the values are higher on this split: 0.356 for BMI, 0.437 for three inputs, 0.434 for all ten, 0.314 for degree 2, and 0.000 for the training mean itself. The test patients in this split average 141.1 against 157.7 in training, which is why the training mean scores $-0.053$ by scikit-learn's version. Either way, $R^2$ on new data can be negative, as [[simple-linear-regression|Simple Linear Regression]] notes, and the version should be stated.

## Percentage errors

Errors relative to the size of the outcome are frequently used in forecasting to compare accuracy across data sets, because they do not depend on the outcome's scale (Hyndman and Koehler, 2006, §2.2). The **mean absolute percentage error** is

$$\mathrm{MAPE} = \frac{100\%}{n}\sum_{i=1}^{n} \left|\frac{y_i - \hat{y}_i}{y_i}\right|.$$

For the three-input model on the 148 test patients it is 49.2%, while the median absolute percentage error is 29.2%. The mean is pulled up by patients with small progression values: one patient with progression 25 and a prediction of 140 contributes an error of 460%. The 18 test patients with progression below 60 account for 37.5% of the MAPE.

Hyndman and Koehler (2006, §2.2) describe the general problems. Percentage errors are infinite or undefined when an actual value is zero, have an extremely skewed distribution when an actual value is close to zero, which makes the MAPE often substantially larger than the median version, as here, and "assume a meaningful zero", so they make no sense for temperatures in degrees Fahrenheit or Celsius. Dividing the MAE by the mean outcome instead gives one relative number that no single small outcome can inflate; here it is $45.48/141.1 = 32.2\%$ (the site's arithmetic, not one of Hyndman and Koehler's measures). Progression scores are an index rather than a quantity with a natural zero, so percentage errors are a poor fit for this example. Which relative measure ranks the five models most stably across splits was not measured here.

## Training loss and evaluation loss

The loss used to fit a model and the metric used to judge it need not be the same. Least squares is fitted by minimizing squared error, and it is reasonable to report its MAE as well, because MAE describes the typical size of an error in a way readers grasp. What the evaluation needs is a metric that reflects what errors cost in the application, computed on data the model has not seen. When the two losses differ, the model is not optimizing what is being measured. On this split, with MAE as the measure, the median regression of progression on BMI did better than least squares on the clean data: test MAE 47.70 against 49.99, a lower absolute error for 88 of the 148 test patients, and a paired t-test with Holm-adjusted p = 0.012, one of five paired tests on these test patients, Holm-corrected, reported in the section "Comparing models on held-out patients". That result is conditional on the one training set; whether median regression has the lower test MAE over repeated splits of these data was not measured here.

## Terms used on this page

- **Conditional mean, median, quantile**: the mean, median or $\tau$-quantile of the outcome among cases with given input values.
- **Huber loss** $\rho_\delta$: squared loss within $\delta$ of zero and absolute loss, continued smoothly, beyond it.
- **Leverage**: how far a case's inputs lie from the center of the inputs, and so how strongly it can pull a least-squares fit.
- **Loss function**: the cost assigned to one error; a **regression metric** is its average over a set of cases.
- **MAE, MSE, RMSE**: mean absolute error, mean squared error and its square root.
- **MAPE**: mean absolute percentage error, the mean of $|e_i/y_i|$ in percent.
- **Median absolute error**: the median of the absolute residuals.
- **Pinball (quantile) loss** $\rho_\tau$: $\tau$ per unit of under-prediction and $1 - \tau$ per unit of over-prediction.
- **Residual** $e_i$: the observed value minus the prediction.

## Worked problems

The problems extend the article on the 442 progression values of the diabetes study. The script `tools/experiments/data-science/regression-loss-functions.py` computes and asserts the numbers in them.

**Problem 1 (the best constant for a 90% quantile).** Under the pinball loss with $\tau = 0.9$, which constant prediction of progression is best for the 442 patients, and how does the slope argument of the quantile section single it out?

*Solution.* The slope of the average pinball loss between data values is $(n_{<} - \tau n)/n$, where $n_{<}$ counts the values below $c$. Here $\tau n = 0.9 \times 442 = 397.8$, not a whole number, so the slope changes sign at a single data value: the smallest $c$ with more than 397.8 values at or below it. Sorting the 442 progressions, 395 values lie below 265 and 398 are at or below it (three patients have exactly 265). Just below 265 the slope is $(395 - 397.8)/442 < 0$; just above, $(398 - 397.8)/442 > 0$. So the best constant is 265, the 398th smallest value, with an average pinball loss of 13.983, and a search over every distinct value confirms it. Had $\tau n$ been a whole number, the slope would have been zero between two consecutive order statistics, and every constant between them would be equally good, as any value between the two middle observations is a median of an even number of values.

**Problem 2 (the two bounds on RMSE).** Prove that $\mathrm{RMSE}/\mathrm{MAE} = \sqrt{\pi/2}$ for normal errors with mean 0, check both bounds on the five patients, and compare the ratio with the ones measured on the diabetes data.

*Solution.* For $Z$ standard normal, by symmetry,

$$\mathbb{E}|Z| = 2 \int_0^\infty z\, \frac{e^{-z^2/2}}{\sqrt{2\pi}}\, dz = \frac{2}{\sqrt{2\pi}} \Bigl[-e^{-z^2/2}\Bigr]_0^\infty = \frac{2}{\sqrt{2\pi}} = \sqrt{2/\pi}.$$

An error $\sigma Z$ therefore has expected absolute value $\sigma\sqrt{2/\pi}$ and root mean square $\sigma$, so the ratio is $\sqrt{\pi/2} = 1.2533$; one million simulated normal draws (seed 742) give 1.2533 as well. For the five patients the bounds read $\mathrm{MAE} = 30.25 \le \mathrm{RMSE} = 38.71 \le \sqrt{5}\,\mathrm{MAE} = 67.63$, and the ratio 1.280 lies a little above the normal value. On the 148 test patients the ratio runs from 1.154 for the training mean to 1.273 for the degree-2 model (74.00/64.10 and 61.27/48.14 in the comparison table). The value for the training mean is close to the ratio for errors spread uniformly over an interval centered at zero, $(1/\sqrt{3})/(1/2) = 1.155$, a distribution with no tail beyond its ends. Against these values, the 2.34 of the corrupted test set ($127.25/54.41$) shows one case dominating the squared error. Reading a ratio as a sign of heavy tails is the site's rule of thumb, and no threshold for it is derived here.

**Problem 3 (Huber's center of the progression values).** Compute the Huber estimate of the center of the 442 progressions, with scikit-learn's default threshold $\epsilon = 1.35$ applied to a scale fixed in advance at the normalized median absolute deviation. Then replace the largest value, 346, by 3,460 and recompute the mean, the median and the Huber estimate. Finally, compare scikit-learn's `HuberRegressor`, which estimates the scale jointly with the center.

*Solution.* The Huber estimate $\hat{c}$ minimizes $\sum_i \rho_\delta(y_i - c)$. Its derivative is $-\sum_i \psi(y_i - c)$, where $\psi(e) = \max(-\delta, \min(\delta, e))$ is the residual clipped at $\pm\delta$. The sum $\sum_i \psi(y_i - c)$ is continuous and decreasing in $c$, so its root can be found by bisection. A robust scale comes from the median absolute deviation (MAD): the median is 140.5, the median of $|y_i - 140.5|$ is 59.5, and $1.4826 \times 59.5 = 88.21$ estimates the standard deviation (the factor makes the MAD consistent for a normal distribution). Then $\delta = 1.35 \times 88.21 = 119.09$. Bisection gives $\hat{c} = 149.84$, between the median (140.5) and the mean (152.13) and closer to the mean; 399 of the 442 values lie within $\delta$ of it and are treated as by least squares.

After the corruption the mean rises by $(3{,}460 - 346)/442 = 7.05$, to 159.18, and the median stays at 140.5. The Huber estimate does not move at all. The value 346 was already $346 - 149.84 = 196.16$ above the center, beyond $\delta$, so its pull was already capped at $\delta$, and at 3,460 the pull is the same $\delta$. As long as a wild value stays beyond the threshold, its size does not matter: this is the capped derivative of the robustness section in exact form.

`HuberRegressor` (scikit-learn 1.6.1, no penalty), fitted with a single constant input so that only the intercept is free, gives a center of 144.87 with an estimated scale of 61.99. For a fixed scale its center is the Huber center with threshold $1.35 \times 61.99 = 83.69$, which bisection reproduces: the smaller threshold leaves only 301 of the 442 values in the quadratic zone, and the center lies nearer the median. Its answer also does not move when 346 becomes 3,460, for the same reason.

## The loss decides what is estimated and which errors count

A loss function is not a neutral summary of errors. It fixes the target of a fit: squared loss leads to the conditional mean, absolute loss to the conditional median and pinball loss to a chosen quantile, as the best constants for the 442 patients showed exactly (152.13, 140.5 and, at $\tau = 0.9$, 265). And it fixes which errors an evaluation notices: one corrupted test value multiplied the MSE by 5.25 and left the median absolute error unchanged, and one corrupted training value moved the least-squares slope from 9.97 to 15.53 while the capped pull of absolute and Huber losses held their slopes within half a unit, on that split. RMSE and MAE are tied by $\mathrm{MAE} \le \mathrm{RMSE} \le \sqrt{n}\,\mathrm{MAE}$, and where they rank two models differently, as for the three-input and ten-input models on these 148 patients (neither difference significant), the models' errors differ in shape rather than size. Differences between models on one test set of 148 need a paired test before they rank the models: of the five tests here, only median regression's lower absolute error survived Holm's correction.

[[training-validation-and-test-sets|Training, Validation, and Test Sets]] takes up the condition every comparison here relied on, that errors are measured on patients the model was not fitted to, and measures how much one holdout estimate varies. [[cross-validation|Cross-Validation]] replaces the single split by many, and [[bias-variance-tradeoff|The Bias-Variance Tradeoff]] decomposes the expected squared error that MSE estimates. [[classification-loss-functions|Loss Functions for Classification]] follows the same question, which prediction a loss rewards, for classes and probabilities.

## In Python

```python
import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.linear_model import HuberRegressor, LinearRegression, QuantileRegressor
from sklearn.metrics import (mean_absolute_error, mean_squared_error,
                             median_absolute_error, r2_score, root_mean_squared_error)
from sklearn.model_selection import train_test_split

data = load_diabetes(scaled=False)
X, y = data.data[:, [2, 3, 8]], data.target          # BMI, BP, S5
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=1/3, random_state=742)

pred = LinearRegression().fit(X_tr, y_tr).predict(X_te)
print(mean_squared_error(y_te, pred))       # 3085.0
print(root_mean_squared_error(y_te, pred))  # 55.54
print(mean_absolute_error(y_te, pred))      # 45.48
print(median_absolute_error(y_te, pred))    # 38.51
print(r2_score(y_te, pred))                 # 0.407 (relative to the test-set mean)

# robust fits of progression on BMI alone
bmi_tr = X_tr[:, :1]
lad = QuantileRegressor(quantile=0.5, alpha=0, solver="highs").fit(bmi_tr, y_tr)
hub = HuberRegressor(epsilon=1.35, alpha=0).fit(bmi_tr, y_tr)
print(lad.intercept_, lad.coef_, hub.intercept_, hub.coef_)   # -153.98 [11.53] -129.58 [10.84]
```

The code was run with scikit-learn 1.6.1 under Python 3.13 on 24 December 2026, and the comments give its output, each rounded once from the unrounded value. `root_mean_squared_error` was added in scikit-learn 1.4; in earlier versions, take the square root of `mean_squared_error`. `QuantileRegressor` with `quantile=0.5` fits least absolute deviations, and `alpha=0` turns off its default L1 penalty (`alpha=1.0`). `HuberRegressor` has a small default L2 penalty, `alpha=0.0001`, set to zero here; the article's script also raises its iteration limit from the default 100 to 10,000, which leaves these coefficients unchanged at the printed precision. The numbers in this article are computed by `tools/experiments/data-science/regression-loss-functions.py` in the site's repository.

## References

- Efron, B., Hastie, T., Johnstone, I., and Tibshirani, R. (2004). Least angle regression. *The Annals of Statistics*, 32(2), 407–499. arXiv version (math/0406456).
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- Huber, P. J. (1964). Robust estimation of a location parameter. *The Annals of Mathematical Statistics*, 35(1), 73–101. Cited from Hastie, Tibshirani and Friedman (2009, §10.6).
- Hyndman, R. J., and Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting*, 22(4), 679–688. Authors' preprint (2 November 2005); section numbers follow it.
- Koenker, R., and Bassett, G. (1978). Regression quantiles. *Econometrica*, 46(1), 33–50. Abstract only.
- scikit-learn developers (2025). HuberRegressor. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/generated/sklearn.linear_model.HuberRegressor.html Accessed 24 December 2026.
