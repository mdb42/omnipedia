---
title: The Bootstrap Method
summary: Measuring an estimate's uncertainty by resampling the data with replacement. The plug-in idea and what a bootstrap sample contains; standard errors and percentile intervals for the median BMI of the 442 diabetes patients and for a regression slope, where resampling patients agrees with the heteroskedasticity-robust standard error; how many resamples are enough; simulation checks of standard errors and coverage for an exponential population; the sample maximum, where the bootstrap fails; and prediction error, from the naive bootstrap through the leave-one-out bootstrap to the .632 and .632+ estimators, compared with 10-fold cross-validation for a cubic and 1-nearest-neighbor regression. Worked problems on resample counts, Monte Carlo error and the bootstrap maximum.
tags: data science, bootstrap, resampling, standard error, confidence interval, out-of-bag, model evaluation
parent: evaluating-model-performance
---

The bootstrap estimates the standard error of almost any statistic by recomputing it on datasets resampled with replacement. For the median BMI of the 442 diabetes patients, 2,000 resamples give a standard error of 0.215 and a 95% percentile interval of 25.35 to 26.20. For the slope of progression on BMI, resampling whole patients gives 0.607, within 1% of White's heteroskedasticity-robust 0.613, against the textbook 0.674. In simulation it fails for a sample maximum, which no resample can exceed, and its percentile interval covered the mean of 10 exponential values in 85% of 4,000 samples. For prediction error over 1,000 simulated training sets of 40, the .632 and .632+ estimators were within 0.001 of the expected error for a cubic fit but 35% and 30% low for 1-nearest-neighbor regression, where 10-fold cross-validation was within 0.001. Limits: one dataset and four simulated designs; its authors studied the .632+ rule in detail only for classification with 0-1 loss.

The median body mass index (BMI) of the 442 patients in the diabetes study is 25.70. How precise that number is has no simple exact answer. For a mean there is a formula, the standard deviation divided by $\sqrt{n}$, which [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]] proves. For a median the large-sample standard error, outlined on the same page, is $1/[2f(m)\sqrt{n}]$, where $f(m)$ is the height of the population's density at its median $m$, a quantity the data estimate poorly. The same difficulty returns for a correlation, a ratio, a regression slope when the textbook assumptions fail, and the error rate of a fitted model.

The **bootstrap** gives one answer to all of these. If many samples of 442 patients could be drawn from the population, the spread of their medians would show the median's precision directly. Only one sample exists, so the bootstrap draws new samples of 442 from the sample itself, with replacement, computes the median of each, and takes their spread. It replaces a formula by computation, and its justification is the substitution of the sample's own distribution for the unknown population, which works when that substitution is close and fails, in ways this page measures, when it is not.

This page builds on [[cross-validation|Cross-Validation]] for prediction error and on [[simple-linear-regression|Simple Linear Regression]] for the slope. It is the site's home of the bootstrap as a working method: bootstrap standard errors and percentile intervals in use, the choice of the number of resamples, the leave-one-out bootstrap and the .632 and .632+ estimators of prediction error. The theory sits in the Statistics collection: [[plug-in-principle|The Plug-In Principle and Why the Bootstrap Works]] proves why resampling works, and [[bootstrap-confidence-intervals|Bootstrap Confidence Intervals]] derives the intervals. The page follows Hastie, Tibshirani and Friedman (2009, §7.11), James, Witten, Hastie and Tibshirani (2021, §5.2) and Efron and Tibshirani (1997, §2 and §3).

## Resampling the sample: the plug-in idea

The bootstrap's one step is to compute a standard error with the sample standing in for the population. Suppose $z_1, \dots, z_n$ are an independent sample from an unknown distribution $F$, and $\hat{\theta} = s(z_1, \dots, z_n)$ is a statistic such as their median. Its **standard error** is the standard deviation of $\hat{\theta}$ over repeated samples of size $n$ from $F$, and it cannot be computed because $F$ is unknown.

The **empirical distribution** $\hat{F}$ puts probability $1/n$ on each observed value; among all distributions it is the one that makes the observed sample most likely, which [[plug-in-principle|The Plug-In Principle and Why the Bootstrap Works]] proves (its Theorem 1). The bootstrap computes the standard error with $\hat{F}$ in place of $F$: it asks how much $\hat{\theta}$ would vary if the population were exactly the sample. This substitution is the **plug-in principle**. Drawing a sample of size $n$ from $\hat{F}$ means drawing $n$ times from the observed values, each time choosing each value with probability $1/n$, that is, sampling **with replacement**. Such a draw is a **bootstrap sample**, written $z^{*1}$. Hastie et al. (2009, ch. 7, Bibliographic Notes, p. 257) credit the bootstrap to Efron (1979).

The standard error under $\hat{F}$ could in principle be computed exactly by enumerating every possible bootstrap sample, but there are far too many for any real $n$. Instead we draw $B$ bootstrap samples at random, compute the statistic on each, $\hat{\theta}^{*1}, \dots, \hat{\theta}^{*B}$, and take their standard deviation (Hastie et al., 2009, eq. 7.53; James et al., 2021, eq. 5.8):

$$\widehat{\mathrm{SE}}_B = \sqrt{\frac{1}{B - 1} \sum_{b=1}^{B} \bigl(\hat{\theta}^{*b} - \bar{\theta}^{*}\bigr)^2}, \qquad \bar{\theta}^{*} = \frac{1}{B} \sum_{b=1}^{B} \hat{\theta}^{*b}.$$

In words: the bootstrap standard error is the ordinary standard deviation of the statistic over $B$ resampled datasets. Two approximations are stacked in it. The first, $\hat{F}$ for $F$, is the statistical one; its quality depends on the sample size and on the statistic, and no amount of computing improves it. The second, $B$ random resamples for all of them, is a Monte Carlo approximation, which more computing makes as accurate as wanted (Hastie et al., 2009, §7.11, call the formula "a Monte-Carlo estimate of the variance" under sampling from $\hat{F}$).

### What a bootstrap sample of the 442 patients contains

A bootstrap sample of the 442 diabetes patients is 442 draws with replacement from the 442. In the first one drawn by the article's script (seed 742), 179 patients appear once, 74 twice, 21 three times and 12 four or more times, while 156 do not appear at all. A given patient is missed by one draw with probability $1 - 1/n$, and by all $n$ draws with probability $(1 - 1/n)^n$, so the probability that the patient appears is

$$1 - \Bigl(1 - \frac{1}{n}\Bigr)^n \;\to\; 1 - e^{-1} \approx 0.632 \quad \text{as } n \to \infty$$

(Hastie et al., 2009, eq. 7.55). By exact calculation it is 0.6723 for $n = 5$, 0.6513 for $n = 10$ and 0.6325 for $n = 442$; over 10,000 bootstrap samples of the diabetes data, the share of distinct patients averaged 0.6327. The roughly 37% of cases left out of a sample are its **out-of-bag** cases. [[bagging|Bagging]] averages models fitted to bootstrap samples, and [[random-forests|Random Forests]] uses each tree's out-of-bag cases as a test set for that tree. The same number, 0.632, sets the weights of the prediction-error estimators later on this page.

The repeated cases matter differently to different methods, a point the site draws from how each method uses its data. A case drawn twice counts twice in a least-squares fit, as if it had weight 2, so a bootstrap regression is a reweighted regression on about 63% of the distinct cases. The 1-nearest-neighbor rule is unchanged by duplicates: the nearest distinct case is the same however often it was drawn. For 1-nearest neighbor, a bootstrap sample of 40 is therefore exactly a training set of its distinct cases, on average 25.5 of them ($40 \times 0.6368$).

## Standard errors and percentile intervals on the diabetes data

Two statistics of the 442 diabetes patients show the bootstrap at work: the median BMI, which has no simple exact standard error, and the least-squares slope of progression on BMI, which has a textbook standard error whose assumption fails. The resamples are drawn by the article's script with seed 742, $B = 2{,}000$ of them unless a subsection says otherwise.

### The median BMI

The bootstrap standard error of the median BMI of the 442 patients, from 2,000 resamples, is 0.215. The 2,000 bootstrap medians take only 34 distinct values, because a median is always one of the data values or the midpoint of two, and BMI is recorded to one decimal place. The bootstrap distribution of a median is lumpy for that reason, but its spread still estimates the median's standard error.

The bootstrap distribution also gives a confidence interval directly. The **percentile interval** at level 95% runs from the 2.5th to the 97.5th percentile of the $B$ bootstrap values: for the median BMI, 25.35 to 26.20. Its justification is not that the bootstrap values vary around $\hat{\theta}$ as $\hat{\theta}$ varies around the true value; that reasoning leads to a different interval, the **basic interval**, which reflects the percentiles through $\hat{\theta}$. The percentile interval is exact when some increasing transformation of the statistic has an error of fixed, symmetric shape that the bootstrap reproduces, because percentiles carry over to any increasing scale, and the transformation need not be known; [[bootstrap-confidence-intervals|Bootstrap Confidence Intervals]] proves this (its Theorem 1) and compares the two intervals. The condition holds only approximately, which is why the coverage of percentile intervals is measured by simulation below.

### The slope of progression on BMI

A least-squares regression of disease progression on BMI alone, as in [[simple-linear-regression|Simple Linear Regression]], gives a slope of 10.233 progression units per unit of BMI for the 442 patients. Its textbook standard error, from the formula that assumes errors of constant variance, is 0.674.

The bootstrap can resample a regression in two ways. **Pairs** (or case) resampling draws whole patients, each with their BMI and progression, and refits the line to each bootstrap sample. **Residual** resampling keeps the inputs fixed and adds resampled residuals to the fitted values; because every residual can land on every input, it assumes the errors are exchangeable across inputs, the same constant-variance assumption as the textbook formula. Pairs resampling makes no such assumption, since each patient's error stays attached to that patient's BMI. The script uses pairs resampling, and compares it with the textbook formula and with White's (1980) heteroskedasticity-consistent estimator, which, in the words of its abstract, "does not depend on a formal model of the structure of the heteroskedasticity" (it is labeled HC0 here, as in [[jackknife|The Jackknife]]):

| Standard error of the slope, 442 patients | Value |
|---|---|
| Textbook formula (constant error variance) | 0.674 |
| Bootstrap, resampling patients ($B = 2{,}000$) | 0.607 |
| Heteroskedasticity-robust (White, HC0) | 0.613 |

{{figure: slope-bootstrap.svg | The slope of progression on BMI in 2,000 bootstrap samples of the 442 patients. The bootstrap distribution is close to normal but narrower than the normal curve implied by the textbook standard error; the percentile interval (dashed) runs from 9.04 to 11.44.}}

The pairs bootstrap agrees with the robust standard error to within 1% (the ratio is 1.009) and not with the textbook one, which is larger than the robust one by 10%. Agreement is what the two methods' shared assumption leads one to expect: both measure the slope's variability without assuming a constant error variance. White's abstract notes that the robust and the usual estimators are approximately equal when the variance is constant and generally diverge otherwise; his formal test of that divergence was not run here. [[linear-regression-assumptions|Linear Regression Assumptions]] traces the direction of the difference on these patients: the 143 patients more than one standard deviation from the mean BMI, who weigh most in the slope, have a residual standard deviation of 59.3 against 64.0 for the others, so the robust standard error, which weights each patient's own squared residual, comes out smaller. That page also gives the HC3 variant, 0.6181, and [[jackknife|The Jackknife]] proves that leaving out one case at a time gives HC3 exactly. The 95% percentile interval, 9.04 to 11.44, is correspondingly narrower than the textbook $t$ interval, 8.91 to 11.56.

The bootstrap also estimates **bias**: the mean of the bootstrap slopes minus the original slope, here $+0.024$, about 4% of the bootstrap standard error. A bias estimate this small relative to the standard error is indistinguishable from resampling noise, and subtracting it would add that noise to the estimate without a reliable gain.

### How many resamples the standard error needs

The number of resamples $B$ controls only the [[monte-carlo-integration-and-importance-sampling|Monte Carlo error]], the variation that would disappear with infinitely many resamples; it does nothing about the error of using $\hat{F}$ for $F$. To see its size, the script computed the bootstrap standard error of the diabetes slope 200 times for each of several values of $B$:

| $B$ | Mean bootstrap SE | SD across 200 repetitions | Relative SD |
|---|---|---|---|
| 25 | 0.615 | 0.089 | 14.4% |
| 50 | 0.610 | 0.065 | 10.7% |
| 100 | 0.617 | 0.046 | 7.5% |
| 200 | 0.614 | 0.030 | 4.9% |
| 1,000 | 0.616 | 0.015 | 2.4% |

The relative error falls like $1/\sqrt{2(B - 1)}$, the sampling error of a standard deviation estimated from $B$ roughly normal values, which Worked problem 2 derives: about 7% at $B = 100$, and 5.0% at $B = 200$. The mean of the estimates hardly moves with $B$ (0.610 to 0.617), as expected when $B$ governs only the Monte Carlo error. Percentile intervals need more, because they rest on the tails of the bootstrap distribution: the 2.5th percentile of 200 values is set by the five smallest of them. This page uses $B = 2{,}000$ for intervals. Efron and Tibshirani (1997, §2) used $B = 50$ for prediction-error estimates in their simulations, a choice they base on an assessment of the Monte Carlo error. The cost of the computation is $B$ refits of the statistic; it was not timed here.

## Checking the bootstrap where the answer is known

On real data the true standard error is unknown, so the bootstrap cannot be checked there. In a simulation the population is known and the truth can be computed. The population in this section is an exponential distribution with mean 1, which is strongly skewed to the right; samples are drawn from it by the article's script with seed 742.

### The standard error of a median of 25 exponential values

For samples of $n = 25$ from the exponential population with mean 1, the true standard deviation of the sample median is 0.2019, by exact calculation. The median of 25 values is the 13th smallest. The smallest of $m$ independent exponential values with mean 1 is exponential with mean $1/m$, and by the memoryless property the values above it start afresh, so the gaps between successive order statistics are independent exponentials with means $1/25, 1/24, \dots$ (Rényi's representation). The 13th smallest is the sum of the first 13 gaps, so its variance is $\sum_{k=13}^{25} 1/k^2$, and the square root of that sum is 0.2019. A simulation of 200,000 samples gave 0.2014. The large-sample standard error of a median, $1/[2f(m)\sqrt{n}]$ with $f(m)$ the population density at the median ([[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]]), has $f(m) = 1/2$ for this population and gives $1/(2 \times \tfrac12 \times 5) = 0.200$; in practice $f(m)$ must itself be estimated, and how a density estimate would compare with the bootstrap was not measured here. For each of 1,000 samples of 25, the script computed the bootstrap standard error with $B = 1{,}000$.

{{figure: median-check.svg | Bootstrap standard errors of the median from 1,000 different samples of 25 exponential values. They center near the true value, about 0.20 (the line marks the simulated 0.201; the exact value is 0.2019), but any one of them can be far off: the middle 80% run from 0.13 to 0.30.}}

On average the bootstrap gets the standard error of the median about right: the 1,000 estimates have a mean of 0.2173 and a median of 0.2132, within 8% of the exact 0.2019. Any single estimate is much less accurate. The middle 80% run from 0.1298 to 0.3041, so one sample of 25 can give a standard error about a third too small (0.64 of the truth) or half too large (1.51). Raising $B$ would not narrow this spread: at $B = 1{,}000$ the Monte Carlo relative error is about $1/\sqrt{2 \times 999} = 2.2\%$, a small part of the spread, so the variation comes from the sample, not from the resampling. A sample of 25 carries limited information about the population's shape near its median, and the bootstrap, which sees the population only through the sample, inherits that limit.

### Coverage of percentile intervals for a skewed mean

A 95% confidence interval should contain the true value in 95% of samples, the property called coverage that [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]] defines and checks by simulation. For the mean of the exponential population, the script drew 4,000 samples at each of four sizes and computed two intervals from each: the textbook $t$ interval and the bootstrap percentile interval with $B = 2{,}000$. A coverage near 0.95 estimated from 4,000 samples has a Monte Carlo standard error of 0.0034.

| $n$ | $t$ interval | Bootstrap percentile |
|---|---|---|
| 10 | 0.896 | 0.854 |
| 20 | 0.919 | 0.903 |
| 40 | 0.938 | 0.933 |
| 80 | 0.940 | 0.934 |

{{figure: coverage.svg | Coverage of nominal 95% intervals for the mean of an exponential population, 4,000 samples at each size. Both intervals fall short with small samples; the bootstrap percentile interval falls shorter. Both approach 95% as n grows.}}

For this skewed population, the percentile interval covered the mean less often than the $t$ interval at every size, and the $t$ interval itself fell short of 95%. Both intervals were computed on the same samples, so the comparison is paired, with the simulated sample as the unit: at $n = 10$, 170 samples were covered by the $t$ interval and missed by the percentile interval and none the other way; at $n = 80$, 40 against 15. An exact McNemar test on these discordant samples gives Holm-adjusted $p < 0.01$ at each of the four sizes.

Part of the gap at small $n$ is width, by the site's calculation. The bootstrap distribution of a mean has the sample mean as its center and $s\sqrt{(n - 1)/n}/\sqrt{n}$ as its standard deviation, with $s$ the sample standard deviation ([[plug-in-principle|The Plug-In Principle and Why the Bootstrap Works]], Theorem 4, which gives the variance with divisor $n$). Were that distribution normal, its 2.5th and 97.5th percentiles would lie 1.96 of those standard deviations from the center, against $t_{n-1} = 2.262$ standard errors $s/\sqrt{n}$ for the $t$ interval at $n = 10$: a width ratio of $1.96\sqrt{0.9}/2.262 = 0.82$. At $n = 80$ the ratio is 0.98. The bootstrap distribution of a skewed sample's mean is not exactly normal, so these ratios are approximate.

The shortfall that both intervals share has another source. [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] shows it for the $t$ interval on a skewed lognormal population: the sample mean and standard deviation are positively correlated, so a sample that missed the long right tail has an interval that is too low and too narrow together, and nearly all the misses fall on one side. The bootstrap distribution is built from the same sample, so it is the site's reading that the percentile interval fails the same way, since resampling a sample that lacks the tail cannot restore it; the one-sidedness of the misses was not counted in this simulation. For the median of the exponential population, which does not depend on the tail, the percentile interval did well: coverage 0.952 at $n = 25$ and 0.946 at $n = 80$, both within two Monte Carlo standard errors of 0.95.

Refinements of the percentile interval adjust its endpoints for bias and skewness in the bootstrap distribution. The bias-corrected and accelerated (BCa) interval is the default method of SciPy's `scipy.stats.bootstrap`, in the code of SciPy 1.15.2, the version the script ran with, as in the SciPy 1.18.0 documentation (checked 23 November 2026); [[bootstrap-confidence-intervals|Bootstrap Confidence Intervals]] derives it and measures it, with the studentized interval, on C-reactive protein, a sample where none of the intervals reaches 95% coverage. Neither interval was run in this exponential simulation, so how much of the shortfall they recover here was not measured. A bootstrap interval for a difference in means is worked in [[significance-testing|Significance Testing]].

### Where the bootstrap fails: the sample maximum, and other limits

The bootstrap works when the statistic depends smoothly on the empirical distribution, as means, medians, regression coefficients and correlations do. It fails for statistics that depend on the extremes of the sample, and the sample maximum is the standard example. For 50 values drawn from a uniform distribution on $[0, 1]$, the population's maximum is 1, and the sample maximum is always below it. A bootstrap sample contains the sample's own maximum, and so reproduces it exactly, whenever that observation is drawn at least once, which happens with probability $1 - (1 - 1/50)^{50} = 0.636$. In 10,000 bootstrap samples of one such sample, 63.2% had exactly the original maximum. The bootstrap distribution therefore has a spike at the observed value and never goes beyond it, while the true sampling distribution is continuous and lies entirely below 1. [[plug-in-principle|The Plug-In Principle and Why the Bootstrap Works]] proves the failure (its Theorem 8): the maximum depends on the population only through its upper end, which the empirical distribution never reaches. Worked problem 3 computes the whole bootstrap distribution.

The other limits are less dramatic and more common. Each follows from the plug-in step: the bootstrap reproduces the variation of the sampling process it imitates, so it fails where that imitation is wrong.

- **The sample must represent the population.** A biased or tiny sample produces bootstrap samples with the same bias, and a precise-looking standard error around the wrong value.
- **The resampling must match how the data were collected.** Resampling individual observations assumes they are independent. Time series, repeated measurements on the same patients and clustered samples need resampling of blocks, patients or clusters instead, as [[bootstrap-for-dependent-data|Resampling Dependent and Clustered Data]] proves.
- **Selection steps must be resampled too.** If a model's inputs were chosen by a search, the usual standard errors of the chosen model are "not valid, since they do not account for the search process" (Hastie et al., 2009, §3.3.2). By the plug-in logic, a bootstrap accounts for the search only if the statistic it resamples is the output of the whole procedure, the search repeated on each bootstrap sample; resampling the final model alone ignores the search in the same way. [[model-selection|Model Selection]] shows what selection does to the chosen model's reported uncertainty.

## Estimating prediction error by the bootstrap

The bootstrap can also estimate how well a fitted model predicts new data, the question that [[cross-validation|Cross-Validation]] answers. Hastie et al. (2009, §7.11) note that, as with cross-validation, the bootstrap "seeks to estimate the conditional error" of the model fitted to the data in hand, "but typically estimates well only the expected prediction error", its average over training sets. The obvious bootstrap estimate does not work, and the reason leads to estimators that do.

### The naive bootstrap reuses training cases as test cases

The naive bootstrap estimate fits the model to each bootstrap sample and measures its error on the original dataset (Hastie et al., 2009, eq. 7.54):

$$\widehat{\mathrm{Err}}_{\text{boot}} = \frac{1}{B} \frac{1}{n} \sum_{b=1}^{B} \sum_{i=1}^{n} L\bigl(y_i, \hat{f}^{*b}(x_i)\bigr),$$

where $\hat{f}^{*b}$ is the model fitted to bootstrap sample $b$ and $L$ the loss. Its training and test data overlap: each bootstrap sample contains about 63% of the original cases, so each model is scored largely on cases it was fitted to. Hastie et al. (2009, §7.11) give an example. Take two equal classes and inputs that carry no information about them, so that every classifier has a true error rate of 0.5, and use the 1-nearest-neighbor classifier. A case that is in the bootstrap sample is its own nearest neighbor and is classified correctly; a case that is not is classified correctly half the time on average. The expected naive estimate is therefore $0.5 \times 0.368 = 0.184$, far below 0.5.

### The leave-one-out bootstrap

The leave-one-out bootstrap removes the overlap the way cross-validation does: each case is scored only by the models that did not see it. Let $C^{-i}$ be the set of bootstrap samples that do not contain case $i$. The **leave-one-out bootstrap** estimate is (Hastie et al., 2009, eq. 7.56)

$$\widehat{\mathrm{Err}}^{(1)} = \frac{1}{n} \sum_{i=1}^{n} \frac{1}{|C^{-i}|} \sum_{b \in C^{-i}} L\bigl(y_i, \hat{f}^{*b}(x_i)\bigr).$$

In words: average, over cases, the error of each case under the models that left it out. Each case is out of bag in about 37% of the bootstrap samples; for $n = 40$ and $B = 200$ the expected number of such models per case is $200 \times (39/40)^{40} = 72.6$. A case that happens to be in every sample has no such model; Hastie et al. (2009, §7.11) allow either choosing $B$ large enough or leaving those terms out, and the script leaves them out. This is the bootstrap analogue of the out-of-bag error of [[random-forests|Random Forests]], where each case is predicted by the trees that did not see it. A related procedure, common in practice, records the error on the out-of-bag cases separately for each bootstrap round and averages the rounds; it weights cases slightly differently, and the diabetes example below reports both.

The leave-one-out bootstrap has the opposite problem from the naive one. Each model is fitted to a bootstrap sample with only about $0.632n$ distinct cases, so it behaves roughly like a model fitted to a training set of that size, and its error is biased upward. Efron and Tibshirani (1997, §2, p. 551) report Efron's (1983, §8) more precise calculation that the leave-one-out bootstrap closely agrees with half-sample cross-validation, and Hastie et al. (2009, §7.11) say its bias "will roughly behave like that of twofold cross-validation": large when the learning curve, the expected error as a function of training-set size, is still falling steeply at half the sample size.

### From .632 to .632+: a correction and its counterexample

Efron (1983) proposed to cancel the two biases by mixing the optimistic training error $\overline{\mathrm{err}}$ with the pessimistic leave-one-out bootstrap (Hastie et al., 2009, eq. 7.57; Efron and Tibshirani, 1997, §3, eq. 24):

$$\widehat{\mathrm{Err}}^{(.632)} = 0.368 \cdot \overline{\mathrm{err}} + 0.632 \cdot \widehat{\mathrm{Err}}^{(1)}.$$

The weights come from the inclusion probability $1 - e^{-1} \approx 0.632$. Efron and Tibshirani (1997, §3) describe them as "suggested by an argument based on the fact that bootstrap samples are supported on approximately .632n of the original data points", and Hastie et al. (2009, §7.11) call the derivation complex and describe its effect informally: it pulls the leave-one-out bootstrap down toward the training error.

The estimator did well where it was first tested, and failed where it was not. Efron and Tibshirani (1997, §3) report that in Efron's 1983 article the .632 estimator "performed better than all competitors, but the simulation studies did not include highly overfit rules like nearest-neighbors", rules whose training error is 0. For such a rule the .632 estimate is simply 0.632 times the leave-one-out bootstrap. An example that both sources credit to Breiman, Friedman, Olshen and Stone (1984) shows what follows. In the no-information problem above, the 1-nearest-neighbor classifier has $\overline{\mathrm{err}} = 0$ and an expected $\widehat{\mathrm{Err}}^{(1)}$ of 0.5, so the expected .632 estimate is $0.632 \times 0.5 = 0.316$, while the truth is 0.5.

Efron and Tibshirani (1997, §3) repaired this with the **.632+** estimator, which puts more weight on $\widehat{\mathrm{Err}}^{(1)}$ the more the model overfits. It first estimates the **no-information error rate** $\hat{\gamma}$, the error the fitted model would make if inputs and outputs were unrelated, by scoring its predictions on all $n^2$ pairings of an outcome $y_i$ with an input $x_{i'}$ (Hastie et al., 2009, eq. 7.58). The **relative overfitting rate**

$$\hat{R} = \frac{\widehat{\mathrm{Err}}^{(1)} - \overline{\mathrm{err}}}{\hat{\gamma} - \overline{\mathrm{err}}}$$

runs from 0, when the leave-one-out bootstrap equals the training error (no overfitting), to 1, when it equals the no-information rate. The weight on $\widehat{\mathrm{Err}}^{(1)}$ is then $\hat{w} = 0.632 / (1 - 0.368 \hat{R})$, which runs from 0.632 to 1 (Hastie et al., 2009, eqs. 7.60 and 7.61):

$$\widehat{\mathrm{Err}}^{(.632+)} = (1 - \hat{w}) \cdot \overline{\mathrm{err}} + \hat{w} \cdot \widehat{\mathrm{Err}}^{(1)}.$$

In words: the .632+ estimate is the .632 estimate when the model does not overfit and the leave-one-out bootstrap when it overfits as much as a model could. Because $\hat{R}$ can fall outside $[0, 1]$, Efron and Tibshirani (1997, §3, eq. 31) cap $\widehat{\mathrm{Err}}^{(1)}$ at $\hat{\gamma}$ and set $\hat{R}$ to 0 when the bootstrap error does not exceed the training error; the script does the same. In the no-information example $\hat{R} = 1$ and the estimate has the correct expectation 0.5 (Hastie et al., 2009, §7.11). Efron and Tibshirani (1997, abstract) report that the .632+ rule "substantially outperforms cross-validation in a catalog of 24 simulation experiments", and state that their results "apply to any possible prediction rule" but that they "study only classification problems with 0-1 loss in detail"; the regression use below is outside that detailed study. They also describe their own case for its weights, an argument about how error grows with the distance of a test point from the training data, as "a reasonable plausibility argument for the .632+ rule, but not much more than that" (§6, p. 559).

### The estimators compared in simulation

The script compared the estimators on the simulated regression problem of [[cross-validation|Cross-Validation]]: training sets of 40 points with $x$ uniform on $[0, 1]$ and $y = \sin(5x)$ plus normal noise with standard deviation 0.3, fitted by a cubic (least squares) and by 1-nearest-neighbor regression, over 1,000 training sets (seed 742) with $B = 200$ and squared-error loss. The true conditional error of each fitted model is known (the noise variance plus the squared error against $\sin(5x)$ on a grid of 2,001 points), and its average over the training sets, the expected error, is the target. The bias column is each estimator's mean minus that expected error, and the SD column its standard deviation over the 1,000 training sets.

| Cubic (expected error 0.1051) | Mean | Bias | SD |
|---|---|---|---|
| Training error | 0.0828 | −0.0223 | 0.0189 |
| Naive bootstrap | 0.0941 | −0.0110 | 0.0217 |
| Leave-one-out bootstrap | 0.1190 | +0.0139 | 0.0289 |
| .632 | 0.1056 | +0.0006 | 0.0249 |
| .632+ | 0.1060 | +0.0009 | 0.0251 |
| 10-fold cross-validation | 0.1060 | +0.0009 | 0.0258 |

| 1-nearest neighbor (expected error 0.1844) | Mean | Bias | SD |
|---|---|---|---|
| Training error | 0.0000 | −0.1844 | 0.0000 |
| Naive bootstrap | 0.0690 | −0.1153 | 0.0174 |
| Leave-one-out bootstrap | 0.1900 | +0.0056 | 0.0477 |
| .632 | 0.1201 | −0.0643 | 0.0302 |
| .632+ | 0.1285 | −0.0559 | 0.0343 |
| 10-fold cross-validation | 0.1851 | +0.0007 | 0.0546 |

{{figure: error-estimators.svg | Estimates of prediction error over 1,000 simulated training sets (mean, with bars of one standard deviation); the dashed line is the true expected error. For the cubic, the .632 and .632+ estimators and 10-fold cross-validation all land close to the line. For the 1-nearest-neighbor rule, which fits its training data exactly, the .632 estimators are pulled far too low; the leave-one-out bootstrap (about 3% high) and cross-validation come closest.}}

Each bias was tested against zero with a $t$-test on the estimate minus the true conditional error, the training set as the unit (1,000 per method), with Holm's correction over the twelve rows. For the cubic, a "light fitting" situation in the phrase of Hastie et al. (2009, §7.11), the picture is the one those authors describe. Training error and the naive bootstrap are optimistic, the leave-one-out bootstrap is pessimistic by 13%, all three with Holm-adjusted $p < 0.001$, while the .632 and .632+ estimators and 10-fold cross-validation show no detectable bias (+0.0006, +0.0009 and +0.0009, Holm-adjusted $p = 1$). On the same training sets the .632 and .632+ means do not differ detectably from 10-fold cross-validation (paired $t$, $p = 0.21$ and $p = 0.82$; these and the paired test in the next paragraph are three tests outside the family of twelve, and Holm's correction over the three does not change their conclusions); their standard deviations, 0.0249 and 0.0251 against 0.0258, were not compared by a test.

For 1-nearest-neighbor regression the corrections fail. The training error is zero, so the .632 estimate is 0.632 times the leave-one-out bootstrap, 35% below the expected error. The .632+ estimator recovers little of the gap, 30% low, because the relative overfitting rate stays far from 1: the no-information error of 1-nearest neighbor here averaged 1.16, the squared difference between two outcomes drawn at random, so with a leave-one-out bootstrap error near 0.19, $\hat{R}$ averaged 0.17 (at most 0.37 over the 1,000 training sets) and the weight $\hat{w}$ averaged 0.67, close to 0.632. Both shortfalls have Holm-adjusted $p < 0.001$. The leave-one-out bootstrap itself is 3% high (+0.0056, Holm-adjusted $p < 0.001$), a bias a tenth the size of the .632's, and on the same training sets it averaged 0.0049 above 10-fold cross-validation (paired $t$, $p < 0.001$).

The definition of the .632 estimator shows exactly where the 1-nearest-neighbor failure comes from. Rewritten, $\widehat{\mathrm{Err}}^{(.632)} = \widehat{\mathrm{Err}}^{(1)} - 0.368\,\bigl(\widehat{\mathrm{Err}}^{(1)} - \overline{\mathrm{err}}\bigr)$: it subtracts a fixed share of the gap between the leave-one-out bootstrap and the training error, so its bias is the leave-one-out bootstrap's bias minus that amount. Averaged over the 1,000 training sets, for the cubic it subtracts $0.368 \times (0.1190 - 0.0828) = 0.0133$ from a leave-one-out bias of +0.0139, leaving +0.0006; for 1-nearest neighbor it subtracts $0.368 \times (0.1900 - 0) = 0.0699$ from a leave-one-out bias of +0.0056, leaving −0.0643, the two biases in the tables. The failure has two measured parts. The large one is the gap itself, which zero training error makes as large as the whole leave-one-out bootstrap; Efron and Tibshirani (1997, §3) name this cause: rules "like nearest-neighbors, where err = 0" make the .632 estimator "itself downwardly biased". The small one is that the leave-one-out bootstrap has little upward bias to remove. That part the site reads through the learning curve, a reading consistent with the numbers but not isolated by an experiment: the leave-one-out bootstrap scores 1-nearest-neighbor models fitted to about 25 distinct cases, and in the simulation of [[cross-validation|Cross-Validation]] the expected error of 1-nearest-neighbor regression falls by only 0.0091 between 20 and 40 training points, against 0.0237 for the cubic. The .632+ correction does not repair the large part, because its $\hat{R}$ measures how far the bootstrap error sits between training error and no-information error, and for 1-nearest neighbor the no-information error is far above both.

The no-information classification example of Hastie et al. (2009, §7.11), 1-nearest-neighbor classification with class labels independent of the inputs, came out close to the values they derive (0.184 for the naive bootstrap, 0.316 for the .632 estimator and 0.5, the true error, for the leave-one-out bootstrap): over 200 datasets of 50 cases in two equal classes with five irrelevant standard normal inputs and $B = 200$, the naive bootstrap averaged 0.184, the .632 estimator 0.319, the leave-one-out bootstrap 0.505 and the .632+ estimator 0.466. The .632+ estimate equals 0.5 when $\hat{R} = 1$, which here happens whenever the leave-one-out bootstrap reaches 0.5, since it is then capped at $\hat{\gamma} = 0.5$; in datasets where it came out below 0.5 by chance, $\hat{R}$ fell below 1 and the weight with it, and both effects pull the average below 0.505.

Hastie et al. (2009, §7.11.1) draw their own conclusion from four simulated problems: there, minimizing either cross-validation or the .632+ bootstrap estimate chose a model "fairly close to the best available", and cross-validation overestimated the error of the chosen model by 1%, 4%, 0% and 4% "with the bootstrap doing about the same"; for trees, they add, both "can underestimate the true error by 10%". In the simulation here, 10-fold cross-validation showed no detectable bias for either fit (+0.0009 and +0.0007, Holm-adjusted $p = 1$), while the .632 family showed none for the cubic and was 30% or more low for 1-nearest neighbor. The bootstrap's distinct contribution lies in the first half of this page, measuring the uncertainty of an estimate such as a median or a slope, which cross-validation does not provide.

### Out-of-bag error for the diabetes regression

For the least-squares regression of disease progression on all ten inputs of the 442 diabetes patients, the model of [[cross-validation|Cross-Validation]], with a training MSE of 2,859.7, the script drew 200 bootstrap rounds. Their out-of-bag sets held 140 to 181 patients (mean 162.9). The out-of-bag MSE averaged 3,081.3 over the rounds, with a standard deviation of 255.6; the leave-one-out bootstrap estimate is 3,074.2, every patient having been out of bag in at least 53 rounds. Both are above the 10-fold cross-validation estimate of 2,985.2 and the leave-one-out cross-validation value of 3,001.8 that [[cross-validation|Cross-Validation]] reports, as expected from models fitted to about 280 distinct patients rather than about 398 or 441. The .632 estimate, $0.368 \times 2{,}859.7 + 0.632 \times 3{,}074.2 = 2{,}995.3$, lands between the 10-fold and leave-one-out values.

**Misreading (the spread of out-of-bag errors as a confidence interval).** It is tempting to read the 2.5th and 97.5th percentiles of the per-round errors as a 95% confidence interval for the model's error. For the diabetes regression they are 2,503 and 3,557. They show how much a single round's estimate varies, each from about 160 patients and one bootstrap model; they are not an interval for the model's error. The leave-one-out bootstrap averages over all the rounds and is much less variable than any one of them, and an interval for it would need a further layer of resampling, which was not done here.

## Choosing the bootstrap in practice

The choices below rest on this page's measurements and the sources it cites; each names the section that supports it.

- **Number of resamples.** For a bootstrap standard error, the relative Monte Carlo error is about $1/\sqrt{2(B - 1)}$, 5.0% at $B = 200$ (the section on how many resamples, Worked problem 2). Percentile and BCa intervals rest on the tails of the bootstrap distribution and need more; this page uses 2,000, and SciPy's `scipy.stats.bootstrap` defaults to 9,999 (SciPy 1.15.2).
- **Which interval.** `scipy.stats.bootstrap` returns BCa unless `method="percentile"` or `method="basic"` is given. Small samples from a skewed population are the hard case: the percentile interval covered the mean of 10 exponential values in 85% of samples (the section on coverage). [[bootstrap-confidence-intervals|Bootstrap Confidence Intervals]] compares the kinds, and on C-reactive protein none of them reaches 95%.
- **Regression.** Resample whole cases (pairs) unless the errors are known to have constant variance. For the diabetes slope, pairs resampling agreed with the heteroskedasticity-robust standard error to within 1% (the section on the slope).
- **Dependent data.** Resample the independent units: patients, clusters or blocks of a time series, not single observations ([[bootstrap-for-dependent-data|Resampling Dependent and Clustered Data]]).
- **Model selection.** Repeat any variable selection or tuning inside each bootstrap sample, or the standard errors ignore the search (the section on where the bootstrap fails).
- **Extremes.** Do not bootstrap a sample maximum or minimum: the bootstrap distribution of the maximum has a spike at the observed maximum, with probability $1 - (1 - 1/n)^n$, and never goes beyond it, while the true sampling distribution is continuous (the section on where the bootstrap fails, Worked problem 3).
- **Prediction error.** In the simulation here, 10-fold cross-validation showed no detectable bias for either a cubic or 1-nearest-neighbor regression (+0.0009 and +0.0007), while the .632 and .632+ estimators showed none for the cubic but were 35% and 30% too low for 1-nearest neighbor, which fits its training data exactly. Out-of-bag error from bagged models (`oob_score=True`) applies the leave-one-out idea, predicting each case only with the models that did not see it.

## Terms used on this page

- **Bootstrap sample**: $n$ cases drawn with replacement from the $n$ observed cases.
- **Empirical distribution** $\hat{F}$: the distribution that puts probability $1/n$ on each observed case.
- **Plug-in principle**: estimating a property of the population by the same property of the empirical distribution.
- **Bootstrap standard error**: the standard deviation of a statistic over $B$ bootstrap samples.
- **Monte Carlo error**: the part of a bootstrap estimate's error that comes from using $B$ resamples instead of all of them.
- **Percentile interval**: the interval between two percentiles of the bootstrap values, such as the 2.5th and 97.5th for 95%.
- **Basic interval**: the percentile interval reflected through the original estimate.
- **Coverage**: the share of samples whose interval contains the true value.
- **Pairs and residual resampling**: resampling whole cases, or adding resampled residuals to fitted values with the inputs fixed.
- **Out-of-bag cases**: the cases a bootstrap sample leaves out, about 37% of them.
- **Leave-one-out bootstrap** $\widehat{\mathrm{Err}}^{(1)}$: the average error of each case under the models fitted to bootstrap samples without it.
- **No-information error rate** $\hat{\gamma}$: the fitted model's error over all pairings of outcomes with inputs.
- **Relative overfitting rate** $\hat{R}$: where the leave-one-out bootstrap sits between the training error (0) and the no-information error (1).
- **.632 and .632+ estimators**: weighted averages of the training error and the leave-one-out bootstrap, with fixed weights or with weights set by $\hat{R}$.
- **Learning curve**: expected prediction error as a function of training-set size.

## Worked problems

The problems extend the article on the diabetes resamples and its simulations. The article's script asserts the numbers in them, in exact fractions where possible.

**Problem 1 (how often each patient appears).** In the first bootstrap sample of the 442 patients, 156 did not appear, 179 appeared once, 74 twice, 21 three times and 12 four or more times. What counts should be expected, and is this sample typical?

*Solution.* Each of the 442 draws picks a given patient with probability $1/442$, independently, so the number of times that patient appears is binomial with $n = 442$ and $p = 1/442$ ([[binomial-distribution|The Binomial Distribution]]). The probability of appearing $j$ times is $\binom{442}{j} (1/442)^j (441/442)^{442 - j}$, which is within 0.001 of the Poisson probability $e^{-1}/j!$ for $j = 0$ to 3: 0.368, 0.368, 0.184 and 0.061. That closeness is expected: Le Cam's bound, quoted in [[poisson-distribution|The Poisson Distribution]], puts the total variation distance between $\text{Bin}(n, p)$ and $\text{Poisson}(np)$ at no more than $np^2$, here $1/442 = 0.0023$. Multiplying by 442 gives expected counts of 162.4, 162.8, 81.4, 27.1 and, for four or more, 8.3. The expected number of distinct patients is $442\,[1 - (441/442)^{442}] = 279.6$, the "about 280 distinct patients" of the diabetes out-of-bag section. The first sample's counts differ from these by amounts a chi-squared statistic measures at 5.52 on 4 degrees of freedom ($p = 0.24$), so it is an ordinary draw. Each patient's count is binomial, but the 442 counts are not independent: they must add to 442 draws, and jointly they are multinomial with 442 equal cell probabilities. So the five category counts above are not a multinomial sample of 442 independent patients, and the chi-squared reference is an approximation.

**Problem 2 (why the Monte Carlo error falls like $1/\sqrt{2B}$).** Derive the relative standard deviation of a bootstrap standard error computed from $B$ replicates, assuming the replicates are roughly normal, and compare it with the table of the section on how many resamples.

*Solution.* The bootstrap standard error is the sample standard deviation $s$ of $B$ replicates. If the replicates are normal with standard deviation $\sigma$, then $(B - 1) s^2/\sigma^2$ has a chi-squared distribution with $B - 1$ degrees of freedom, whose variance is $2(B - 1)$ (both facts are proved in [[chi-squared-and-t-distributions|The Chi-Squared and t Distributions]]), so $\operatorname{Var}(s^2) = 2\sigma^4/(B - 1)$. The delta method turns this into the variance of $s = \sqrt{s^2}$: the derivative of $\sqrt{v}$ at $v = \sigma^2$ is $1/(2\sigma)$, so $\operatorname{Var}(s) \approx \operatorname{Var}(s^2)/(4\sigma^2) = \sigma^2/[2(B - 1)]$, and the relative standard deviation is about $1/\sqrt{2(B - 1)}$. For $B$ = 25, 50, 100, 200 and 1,000 this gives 14.4%, 10.1%, 7.1%, 5.0% and 2.2%, against the observed 14.4%, 10.7%, 7.5%, 4.9% and 2.4%. The differences, at most 6.5% of the formula's value on the unrounded figures (7.3% on the table's rounded 2.4% at $B = 1{,}000$), are of the size expected from the precision of the table itself: each observed entry is a standard deviation of 200 repetitions, which by the same formula has a relative error of about $1/\sqrt{398} = 5\%$. Three of the five lie above the formula and one matches it to three decimals, which is also the direction expected if the slope replicates have somewhat heavier tails than the normal distribution the formula assumes. The formula gives a rule for choosing $B$: for a standard error with a relative Monte Carlo error of about 5%, $B = 200$ suffices, far fewer resamples than a percentile interval needs.

**Problem 3 (the bootstrap of a maximum does not depend on the data).** For 50 values from a uniform distribution on $[0, 1]$, compute the bootstrap probabilities that the resampled maximum equals the largest, second-largest and third-largest observed value, and compare with the true sampling distribution of the maximum.

*Solution.* A bootstrap sample's maximum is at most the $j$-th largest value $x_{(n - j + 1)}$ exactly when all $n$ draws avoid the $j - 1$ larger values, which has probability $((n - j + 1)/n)^n$. Differencing, with $n = 50$:

$$P^{*}\bigl(M^{*} = x_{(50)}\bigr) = 1 - \Bigl(\tfrac{49}{50}\Bigr)^{50} = 0.6358, \quad P^{*}\bigl(M^{*} = x_{(49)}\bigr) = \Bigl(\tfrac{49}{50}\Bigr)^{50} - \Bigl(\tfrac{48}{50}\Bigr)^{50} = 0.2343,$$

and $P^{*}(M^{*} = x_{(48)}) = 0.0846$. Together the top three order statistics take 95.5% of the bootstrap distribution, with the same probabilities whatever the data are, provided the three largest values are distinct (true with probability 1 for a continuous population; ties at the top merge the atoms). The true sampling distribution is quite different: the maximum $M$ is continuous, $P(M = 1) = 0$, and $P(n(1 - M) > t) = (1 - t/n)^n$, which tends to $e^{-t}$, an exponential distribution for the gap below 1. The bootstrap has no way to see the gap between $x_{(50)}$ and the population's upper limit, because no resample can exceed $x_{(50)}$. This is the failure of the plug-in step that [[plug-in-principle|The Plug-In Principle and Why the Bootstrap Works]] proves in its Theorem 8: the maximum depends on the population only through its upper end, which the empirical distribution never reaches.

## The bootstrap sees only the variation the sample can show

The bootstrap measures how much a statistic would vary if the sample were the population, and it is as good as that substitution. Where the empirical distribution stands in well for the population and the resampling copies how the data were drawn, it gives standard errors for statistics without a formula: for the diabetes slope it agreed with White's robust standard error to within 1% where the textbook formula did not. Where the answer depends on what a sample cannot contain, no amount of resampling supplies it: no resample exceeds the sample maximum. For prediction error, the bootstrap must also keep the cases it scores apart from the cases it fits, and the .632 correction then subtracts a fixed share of the gap between training error and the leave-one-out bootstrap; in the simulation here that left no detectable bias for the cubic, but for 1-nearest-neighbor regression, whose training error is zero, the gap far exceeded the leave-one-out bootstrap's own bias and the estimate was 35% low, where 10-fold cross-validation showed no detectable bias.

[[model-selection|Model Selection]] uses error estimates of this kind, with cross-validation and penalized criteria, to choose among models, and shows what the choice does to the chosen model's reported uncertainty. [[plug-in-principle|The Plug-In Principle and Why the Bootstrap Works]] proves that the bootstrap is consistent for means and smooth functions of means and fails for the sample maximum, and [[bootstrap-confidence-intervals|Bootstrap Confidence Intervals]] derives the basic, studentized and BCa intervals and measures their coverage on a skewed population. [[bootstrap-for-dependent-data|Resampling Dependent and Clustered Data]] carries the resampling to series and clusters, and [[bagging|Bagging]] and [[random-forests|Random Forests]] turn bootstrap samples from a tool for measuring uncertainty into a way of building models.

## In Python

```python
import numpy as np
from scipy import stats
from sklearn.datasets import load_diabetes

X, y = load_diabetes(return_X_y=True, scaled=False)
bmi = X[:, 2]
rng = np.random.default_rng(0)   # seed 0; the article's 0.215 and 0.607 come from seed 742,
                                 # and differences of this size are Monte Carlo error

# by hand: B bootstrap samples of the row indices
idx = rng.integers(0, len(y), size=(2000, len(y)))
med = np.median(bmi[idx], axis=1)
print(med.std(ddof=1), np.percentile(med, [2.5, 97.5]))   # 0.217, about 25.35 and 26.2

def slope(i):
    x, t = bmi[i], y[i]
    return np.cov(x, t)[0, 1] / np.var(x, ddof=1)

print(np.std([slope(i) for i in idx], ddof=1))            # 0.612

# SciPy: percentile or BCa intervals for any statistic
res = stats.bootstrap((bmi,), np.median, n_resamples=2000, method="percentile", rng=rng)
print(res.standard_error, res.confidence_interval)      # 0.214, (25.35, 26.2)
```

The block printed the values in its comments under SciPy 1.15.2, scikit-learn 1.6.1 and NumPy 2.2.5 on 24 December 2026. The `rng` keyword of `scipy.stats.bootstrap` was renamed from `random_state` in SciPy 1.15.0, and both keywords are still accepted at 1.15.2, according to the function's docstring; versions before 1.15 take only `random_state`. Drawing indices rather than rows keeps the cases together: the same `idx` resamples patients for any statistic computed from their BMI and progression jointly, as the slope is. scikit-learn's `sklearn.utils.resample(X, y, replace=True, random_state=...)` does the same for arrays and data frames, and the out-of-bag cases are those whose indices do not appear in the sample. For bagged models, `oob_score=True` computes out-of-bag error during fitting (see [[random-forests|Random Forests]]); both are in the code of scikit-learn 1.6.1. The numbers in this article are computed by `tools/experiments/data-science/bootstrap-method.py` in the site's repository, which asserts them; the numbers credited to [[cross-validation|Cross-Validation]] are that page's and are asserted by `tools/experiments/data-science/cross-validation.py`.

## References

- Breiman, L., Friedman, J., Olshen, R., and Stone, C. (1984). *Classification and Regression Trees*. Wadsworth. Cited from Efron and Tibshirani (1997, §3).
- Efron, B. (1979). Bootstrap methods: Another look at the jackknife. *The Annals of Statistics*, 7(1), 1–26. Cited from Hastie, Tibshirani and Friedman (2009, ch. 7, Bibliographic Notes, p. 257).
- Efron, B. (1983). Estimating the error rate of a prediction rule: Improvement on cross-validation. *Journal of the American Statistical Association*, 78(382), 316–331. Cited from Efron and Tibshirani (1997, §2 and §3).
- Efron, B., and Tibshirani, R. (1997). Improvements on cross-validation: The .632+ bootstrap method. *Journal of the American Statistical Association*, 92(438), 548–560.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Corrected 12th printing (13 January 2017).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer.
- White, H. (1980). A heteroskedasticity-consistent covariance matrix estimator and a direct test for heteroskedasticity. *Econometrica*, 48(4), 817–838. Abstract only.
