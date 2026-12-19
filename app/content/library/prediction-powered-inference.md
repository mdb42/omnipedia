---
title: Prediction-Powered Inference
summary: How a few human labels and many labels from a model judge combine into a confidence interval that is valid however wrong the judge is. The rectifier and the prediction-powered estimator, with its unbiasedness, variance and the coverage of its interval proved; the exact condition under which it beats the interval from human labels alone; power tuning (PPI++) with the optimal weight derived and shown never to lose asymptotically; the finite-pool difference and regression estimators; stratification, including by the judge's own grade; and sample splitting and cross-prediction for judges tuned on the labels. Checked on the 150 search-result pairs that this site's owner and a model judge both graded, and by a seeded simulation of coverage and width. Worked problems show what reducing graded labels to relevant or not costs, find the number of human labels an interval needs with and without the judge, take apart a judge too weak to help, and enumerate every sample of a six-pair population.
tags: statistics, model evaluation, prediction-powered inference, PPI, PPI++, LLM as judge, relevance judgments, difference estimator, regression estimator, control variates, stratified sampling, cross-prediction, confidence intervals, coverage
parent: statistics-of-model-evaluation
---

With $n$ human labels and $N$ judge labels on units drawn from one distribution, the prediction-powered estimator $\tilde f_N - (\bar f_n - \bar Y_n)$ (Angelopoulos et al., 2023) is unbiased for the mean human label whatever the judge does. Its variance is $(\sigma_{f-Y}^2 + r\sigma_f^2)/n$ with $r = n/N$, and its interval covers at $1 - \alpha$ as $n$ and $N$ grow (Theorems 1 and 2). It beats the human labels alone exactly when $(1 + r)\sigma_f^2 < 2\sigma_{Yf}$, whatever the judge's bias (Theorem 3). Power tuning (PPI++) weights the judge by a regression slope and never loses in the limit. On 150 search-result pairs graded by the owner and a model judge (correlation 0.856), simulated PPI intervals over 30 seeds were 0.52 to 0.60 times the classical width. Every guarantee needs the human-graded items to be a random sample, which these 150 are not.

This site's search is evaluated on topical queries whose pooled results were graded for relevance from 0 to 3, mostly by a model judge. When the pool was first graded it held 1,200 query–page pairs, and a model judge (Claude Sonnet 5.5, skimming each page) graded all of them but one, which was left for the owner: 1,199 pairs. The site's owner graded 150 of the same pairs. On those 150 pairs the judge's mean grade is 1.58 and the owner's is 1.71: the judge is the stricter of the two. Grades from the judge are cheap and plentiful, grades from the owner are expensive and few, and the quantity of interest is on the owner's scale. How can many judge grades and a few human grades be combined into a confidence interval for a human-scale mean that stays valid however wrong the judge is, and is narrower than the interval the human grades give alone?

**Prediction-powered inference** (PPI), introduced by Angelopoulos, Bates, Fannjiang, Jordan and Zrnic (2023), is the answer this article develops. It uses the judge's grades on everything, measures the judge's average error on the items a person also graded, and subtracts that error. The correction term is called the **rectifier**. The result is an estimator that is unbiased whatever the judge does, and whose variance is small when the judge's errors vary little from item to item, even if the judge is biased.

Here is the route. First we set out the running example and the two easy answers, using the human labels alone and trusting the judge, and show what is wrong with each. Then we define the rectifier, prove that the prediction-powered estimator is unbiased, derive its variance and prove that its interval has the stated coverage in large samples. Next we derive the exact condition under which the judge helps, and the power-tuned version of Angelopoulos, Duchi and Zrnic (2026), PPI++, whose optimal weight we derive and which never does worse than the human labels alone in large samples. Finally we treat the finite pool that an evaluation actually has, stratification (including stratification by the judge's own grade), and judges tuned on the same labels, and we say what the guarantee does not cover. The article assumes [[standard-errors-for-benchmark-scores|Standard Errors for Benchmark Scores]] for the interval from human labels alone, the weak law and Slutsky's theorem from [[laws-of-large-numbers|The Laws of Large Numbers]] and [[proof-of-the-central-limit-theorem|Convergence in Distribution and the Proof of the Central Limit Theorem]], and, for the finite pool, [[survey-sampling-designs|Survey Sampling Designs]]. Why model judges err, and how their agreement with people is measured, is the subject of the companion article [[language-models-as-judges|Language Models as Judges]]; this article treats only the inference. The numbers are computed by `tools/experiments/statistics/prediction-powered-inference.py`.

## The running example: two judges of the same 150 pairs

The search evaluation's records are in `tools/search/eval/`. The pages graded for each topical query were pooled from the top results of the rankers named in the pool file's `ranks` column (pooling and the biases it introduces are simulated on Cranfield in [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]]), and graded against a written judging guide: 0 when the page says nothing about the stated need beyond the query's words, 1 when it mentions the need without a paragraph on it, 2 when it has such a paragraph, and 3 when the need is its main subject or has a substantial section devoted to it. The owner graded 150 pairs, 25 queries with six pages each, in a randomized checklist with ranks hidden. The skim judge graded 1,199 of the 1,200 pairs pooled at the time (one was left for the owner). [[measures-of-agreement|Measures of Agreement]] analyzes the agreement of these grades: exact agreement 0.68 and quadratic-weighted kappa 0.85 for the owner against the skim judge. This article uses only the grades, never the queries.

The owner's grades (rows, the human label $Y$) against the skim judge's (columns, the judge's label $f$) on the 150 pairs:

| Owner \ Judge | 0 | 1 | 2 | 3 | Total |
|---|---|---|---|---|---|
| **0** | 27 | 4 | 0 | 0 | 31 |
| **1** | 5 | 18 | 9 | 0 | 32 |
| **2** | 2 | 12 | 20 | 3 | 37 |
| **3** | 0 | 1 | 12 | 37 | 50 |
| **Total** | 34 | 35 | 41 | 40 | 150 |

The owner's mean grade is $256/150 = 1.7067$ and the judge's $237/150 = 1.58$. The judge is lower by $19/150 = 0.1267$ on average: 16 pairs sit above the diagonal of the table (judge higher) and 32 below it (judge lower), and 3 of the 32 differ by two grades.

**How the 150 pairs were chosen, and why it matters.** In the pool as it stood when they were graded (commit 7f5ee41), the 150 pairs are the pages at ranks 1, 2, 3, 6, 10 and 18 of the `baseline` ranker (the live search at the time) for 25 of the 60 topical queries. They are a systematic sample by rank, not a random sample of the pool, and their grades are higher than the pool's: the skim judge's mean over all 1,199 pairs is 1.10, against 1.58 on these 150. Every guarantee below requires that the human-graded items be a random sample of the items the estimate is about. So no interval of this article is valid for the owner's mean grade over the whole pool, and the article does not estimate it. A model-based correction that assumes the judge's error rates, given the owner's grade, are the same on these pairs as on the pool is a different route, valid only under that assumption ([[language-models-as-judges|Language Models as Judges]] develops it for a binary label). Instead it uses the 150 pairs in two honest ways. In the simulations, the 150 pairs define a distribution: a population item is a pair drawn at random from the table, so the joint behavior of owner and judge is real while the sampling is controlled. In the section on finite pools, the 150 pairs are themselves the population, and human labels are drawn from them at random. What it would take to estimate the owner's grade over the whole pool is set out at the end.

**Notation.** A unit is an item to be graded, here a query–page pair, with features $X$ (everything the judge sees) and human label $Y$. The judge is a fixed function $f$, and $f(X)$ is its label. There are $n$ labeled units $(X_1, Y_1), \ldots, (X_n, Y_n)$ and $N$ unlabeled units $\tilde X_1, \ldots, \tilde X_N$, all drawn independently from one distribution, with $Y$ unobserved on the unlabeled ones. The target is $\theta = E[Y]$, the mean human label; in the unit's notation of [[statistics-of-model-evaluation|Statistics of Model Evaluation]] it is the population mean $\mu$ of a score, written $\theta$ here as in the papers. We write $\mu_f = E[f(X)]$, $\sigma_Y^2 = \operatorname{Var}(Y)$, $\sigma_f^2 = \operatorname{Var}(f(X))$, $\sigma_{Yf} = \operatorname{Cov}(Y, f(X))$, $\rho = \sigma_{Yf}/(\sigma_Y\sigma_f)$, $\sigma_{f-Y}^2 = \operatorname{Var}(f(X) - Y)$ and $r = n/N$. Means are $\bar Y_n = \frac1n\sum_{i=1}^n Y_i$, $\bar f_n = \frac1n\sum_{i=1}^n f(X_i)$ on the labeled units and $\tilde f_N = \frac1N\sum_{j=1}^N f(\tilde X_j)$ on the unlabeled ones. Intervals are at level $1 - \alpha$ with $z_{1-\alpha/2}$ the normal quantile ($z_{0.975} = 1.96$).

For the distribution that puts mass $1/150$ on each pair of the table, these are exact:

| Quantity | Value |
|---|---|
| $\theta = E[Y]$ | 1.7067 |
| $\mu_f = E[f(X)]$ | 1.58 |
| $\sigma_Y^2$ | 1.2873 |
| $\sigma_f^2$ | 1.2303 |
| $\sigma_{Yf}$ | 1.0768 |
| $\sigma_{f-Y}^2$ | 0.3640 |
| $\rho$ | 0.856 |

(The variances divide by 150, since they are the variances of that distribution.)

## Two easy answers, and what is wrong with each

**Use the human labels alone.** The **classical** estimate is $\bar Y_n$, with interval $\bar Y_n \pm z_{1-\alpha/2}\,s_Y/\sqrt n$, where $s_Y$ is the sample standard deviation. [[standard-errors-for-benchmark-scores|Standard Errors for Benchmark Scores]] proves that it is unbiased with variance $\sigma_Y^2/n$ and that the interval's coverage tends to $1 - \alpha$. It is valid, and it ignores the judge entirely. With $n = 25$ owner grades, its expected width is 0.890 grade points on a scale of 0 to 3.

**Trust the judge.** The **imputation** estimate treats the judge's labels as if they were human labels: $\tilde f_N$, with interval $\tilde f_N \pm z_{1-\alpha/2}\,\tilde s_f/\sqrt N$. It is narrow, because $N$ is large, but it estimates $\mu_f$, not $\theta$. Its bias is $\mu_f - \theta$, which does not shrink as $N$ grows, while the interval's half-width shrinks like $1/\sqrt N$. So for any judge with $\mu_f \ne \theta$ the interval's coverage tends to 0. For the skim judge at $N = 1{,}199$, the standard error is $\sqrt{1.2303/1{,}199} = 0.0320$, the bias is 3.95 standard errors, and the normal approximation gives coverage $\Phi(1.96 - 3.95) - \Phi(-1.96 - 3.95) = 0.023$. In the simulation below the imputation interval covered the owner's mean in a median 0.023 of 2,000 replications (interquartile range over 30 runs 0.019 to 0.025, at $n = 25$), with width 0.126.

**Example (a judge that agrees well is still not a substitute).** A natural reading of kappa 0.85 is that the judge's grades can stand in for the owner's. They cannot, for the purpose of an interval: agreement measures how often and how far individual grades differ, while the imputation interval fails because of the average difference, 0.1267, which a kappa of 0.85 does not reveal. [[measures-of-agreement|Measures of Agreement]] shows that a difference of mean grades lowers quadratic kappa only a little below the correlation of the grades, and tests the owner's leniency against the full-read judge separately. The narrower the imputation interval becomes, the more surely it misses.

## The rectifier

The idea in one sentence: since $\theta = \mu_f - (\mu_f - \theta)$, estimate $\mu_f$ from the many judge labels and the judge's average error $\mu_f - \theta$ from the few units that have both labels.

Angelopoulos et al. (2023) call that average error the rectifier. For a mean it is

$$\Delta = E[f(X) - Y] = \mu_f - \theta,$$

so that $\theta = \mu_f - \Delta$. The **prediction-powered estimator** replaces each expectation by its sample mean, taking $\mu_f$ from the unlabeled units and $\Delta$ from the labeled ones:

$$\hat\theta_{\mathrm{PP}} = \tilde f_N - \hat\Delta_n, \qquad \hat\Delta_n = \frac1n\sum_{i=1}^n \big(f(X_i) - Y_i\big) = \bar f_n - \bar Y_n.$$

This is their estimator for the mean (their Section 1.3 and Algorithm 1). They note that it is the **difference estimator** of model-assisted survey sampling, a connection taken up in the section on finite pools below. For the skim judge the rectifier is $\Delta = 1.58 - 1.7067 = -0.1267$: the judge's grades must be raised by about an eighth of a grade on average.

**Theorem 1 (the prediction-powered estimator).** Suppose $f$ is fixed in advance, the $n + N$ units are independent draws from one distribution, and $Y$ and $f(X)$ have finite variances. Then

$$E[\hat\theta_{\mathrm{PP}}] = \theta, \qquad \operatorname{Var}(\hat\theta_{\mathrm{PP}}) = \frac{\sigma_{f-Y}^2}{n} + \frac{\sigma_f^2}{N}.$$

*Proof.* Because $f$ does not depend on the data, $f(\tilde X_1), \ldots, f(\tilde X_N)$ are independent with mean $\mu_f$ and variance $\sigma_f^2$, so $E[\tilde f_N] = \mu_f$ and $\operatorname{Var}(\tilde f_N) = \sigma_f^2/N$. Likewise the differences $f(X_i) - Y_i$ are independent with mean $\Delta$ and variance $\sigma_{f-Y}^2$, so $E[\hat\Delta_n] = \Delta$ and $\operatorname{Var}(\hat\Delta_n) = \sigma_{f-Y}^2/n$. Linearity of expectation gives $E[\hat\theta_{\mathrm{PP}}] = \mu_f - \Delta = \theta$. The two means are functions of disjoint sets of independent units, so they are independent, and the variance of their difference is the sum of their variances. $\square$

Nothing in the proof asks the judge to be accurate, calibrated, or unbiased. A judge that is wrong by a constant, or wrong in a way that depends on the item, leaves $\hat\theta_{\mathrm{PP}}$ unbiased. The judge's quality enters only through $\sigma_{f-Y}^2$, the variance of its errors.

**Example (bias costs nothing; inconsistency costs).** Add 1 to every grade the judge gives. Then $\Delta$ rises by 1, $\hat\Delta_n$ rises by exactly 1 on every sample, $\tilde f_N$ rises by exactly 1, and $\hat\theta_{\mathrm{PP}}$ does not change at all. What does cost precision is an error that varies from item to item: $\sigma_{f-Y}^2$ is the variance of the error, not its mean square.

For a binary label there is an older correction that also removes a judge's bias: rescale the judge's rate by its sensitivity and specificity, estimated on the human-labeled items (the Rogan–Gladen estimator, derived with its variance in [[language-models-as-judges|Language Models as Judges]]). The rectifier needs no model of how the judge errs: it subtracts the average error, whatever its form.

**Check on the running example.** With $n = 25$ owner grades and $N = 1{,}199$ judge grades, Theorem 1 gives a variance of $0.3640/25 + 1.2303/1{,}199$. The classical variance is $1.2873/25$. The ratio is 0.3027: the prediction-powered estimator has about 30 percent of the classical variance, as much precision as $25/0.3027 = 82.6$ owner grades used alone.

## The interval and its coverage

Theorem 1 gives the exact variance. An interval needs it estimated, and needs the estimator approximately normal. Both pieces of $\hat\theta_{\mathrm{PP}}$ are means of independent terms, so each is approximately normal, and a sum of independent approximately normal pieces is approximately normal. The proof below makes that precise when both $n$ and $N$ grow.

The variance estimate replaces each population variance by a sample variance:

$$\hat V = \frac{s_{f-Y}^2}{n} + \frac{\tilde s_f^2}{N},$$

with $s_{f-Y}^2$ the sample variance of $f(X_i) - Y_i$ over the labeled units and $\tilde s_f^2$ that of $f(\tilde X_j)$ over the unlabeled ones, each with divisor one less than the sample size. (Algorithm 1 of Angelopoulos et al. divides by $n$ and $N$; the two choices agree in the limit.) The interval is

$$C_{\mathrm{PP}} = \hat\theta_{\mathrm{PP}} \pm z_{1-\alpha/2}\sqrt{\hat V}.$$

**Theorem 2 (coverage).** Under the conditions of Theorem 1, suppose $\sigma_f^2 > 0$ and $\sigma_{f-Y}^2 > 0$, and let $n \to \infty$ and $N \to \infty$ with $n/N \to r$ for some $r \in [0, \infty)$. Then $(\hat\theta_{\mathrm{PP}} - \theta)/\sqrt{\hat V}$ converges in distribution to the standard normal, and $P(\theta \in C_{\mathrm{PP}}) \to 1 - \alpha$.

This is the paper's Proposition 1 for the mean, which states $\liminf P(\theta \in C_{\mathrm{PP}}) \ge 1 - \alpha$; for the mean the limit is exactly $1 - \alpha$.

*Proof.* Write $V = \sigma_{f-Y}^2/n + \sigma_f^2/N$ for the exact variance, and standardize the two pieces separately:

$$Z_N = \frac{\sqrt N(\tilde f_N - \mu_f)}{\sigma_f}, \qquad W_n = \frac{\sqrt n(\bar Y_n - \bar f_n + \Delta)}{\sigma_{f-Y}}.$$

Each has mean 0 and variance 1, the two are independent, and by the Lindeberg–Lévy central limit theorem ([[proof-of-the-central-limit-theorem|Convergence in Distribution and the Proof of the Central Limit Theorem]]) each converges in distribution to a standard normal. Since $\hat\theta_{\mathrm{PP}} - \theta = (\tilde f_N - \mu_f) - (\hat\Delta_n - \Delta)$,

$$\frac{\hat\theta_{\mathrm{PP}} - \theta}{\sqrt V} = a_n Z_N + b_n W_n, \qquad a_n^2 = \frac{\sigma_f^2/N}{V}, \quad b_n^2 = \frac{\sigma_{f-Y}^2/n}{V},$$

with $a_n, b_n \ge 0$ and $a_n^2 + b_n^2 = 1$. Multiplying the numerator and denominator by $n$ shows $a_n^2 = (n/N)\sigma_f^2 / (\sigma_{f-Y}^2 + (n/N)\sigma_f^2)$, which tends to $a^2 = r\sigma_f^2/(\sigma_{f-Y}^2 + r\sigma_f^2)$; then $b_n \to b = \sqrt{1 - a^2}$.

*Step 1: the standardized sum is asymptotically normal.* By independence its characteristic function is $\varphi_{Z_N}(a_nt)\,\varphi_{W_n}(b_nt)$. Compare $\varphi_{Z_N}(a_nt)$ with $\varphi_{Z_N}(at)$. Since $\lvert e^{iu} - e^{iv}\rvert \le \lvert u - v\rvert$ for real $u, v$,

$$\lvert\varphi_{Z_N}(a_nt) - \varphi_{Z_N}(at)\rvert \le E\big[\lvert a_n - a\rvert\,\lvert t\rvert\,\lvert Z_N\rvert\big] \le \lvert a_n - a\rvert\,\lvert t\rvert\,\sqrt{E[Z_N^2]} = \lvert a_n - a\rvert\,\lvert t\rvert \to 0,$$

using $E\lvert Z\rvert \le \sqrt{E[Z^2]}$. And $\varphi_{Z_N}(at) \to e^{-a^2t^2/2}$, because convergence in distribution implies convergence of characteristic functions at every point (proved on the same page, from the criterion of bounded continuous functions). So $\varphi_{Z_N}(a_nt) \to e^{-a^2t^2/2}$, and in the same way $\varphi_{W_n}(b_nt) \to e^{-b^2t^2/2}$. Their product tends to $e^{-(a^2 + b^2)t^2/2} = e^{-t^2/2}$, the characteristic function of the standard normal, and Lévy's continuity theorem (cited on that page) gives $(\hat\theta_{\mathrm{PP}} - \theta)/\sqrt V \xrightarrow{d} N(0, 1)$.

*Step 2: the estimated variance can replace the true one.* By the weak law of large numbers ([[laws-of-large-numbers|The Laws of Large Numbers]]), the sample mean of the squares converges in probability to the mean square and the sample mean to the mean (so its square converges to the squared mean, by continuous mapping); hence $s_{f-Y}^2 \to \sigma_{f-Y}^2$ and $\tilde s_f^2 \to \sigma_f^2$ in probability. Then

$$\frac{\hat V}{V} = \frac{s_{f-Y}^2 + (n/N)\tilde s_f^2}{\sigma_{f-Y}^2 + (n/N)\sigma_f^2} \xrightarrow{p} 1,$$

because numerator and denominator both converge to $\sigma_{f-Y}^2 + r\sigma_f^2 > 0$. By Slutsky's theorem (stated, with the case that replaces $\sigma$ by $s$ proved, in [[moment-generating-functions-and-slutskys-theorem|Moment Generating Functions and Slutsky's Theorem]]), $(\hat\theta_{\mathrm{PP}} - \theta)/\sqrt{\hat V} = \big[(\hat\theta_{\mathrm{PP}} - \theta)/\sqrt V\big]\sqrt{V/\hat V} \xrightarrow{d} N(0,1)$.

*Step 3: coverage.* $\theta \in C_{\mathrm{PP}}$ exactly when $\lvert\hat\theta_{\mathrm{PP}} - \theta\rvert/\sqrt{\hat V} \le z_{1-\alpha/2}$. The standard normal distribution function is continuous, so the probability of this event tends to $\Phi(z_{1-\alpha/2}) - \Phi(-z_{1-\alpha/2}) = 1 - \alpha$. $\square$

The degenerate cases are simpler. If $\sigma_f^2 = 0$ the judge gives every item the same grade, $\tilde f_N$ and $\bar f_n$ both equal that grade, $\hat\theta_{\mathrm{PP}} = \bar Y_n$, and the interval is the classical one. If $\sigma_{f-Y}^2 = 0$ the judge's error is the same on every item, $\hat\Delta_n = \Delta$ exactly, and only the first piece varies.

**Check by simulation.** Draw the $n + N$ units independently from the table (each pair with probability $1/150$), with $N = 1{,}199$, the size of the skim-judged pool. In each of 30 runs (seeds 20261123 to 20261152), 2,000 replications give a coverage, the share of intervals containing $\theta = 1.7067$, and a mean width. Medians over the 30 runs, with interquartile ranges in parentheses:

| $n$ | Classical | PPI | PPI++ |
|---|---|---|---|
| 10 | 0.912 (0.907–0.915) | 0.894 (0.889–0.899) | 0.888 (0.885–0.893) |
| 25 | 0.935 (0.932–0.939) | 0.939 (0.937–0.943) | 0.927 (0.924–0.931) |
| 50 | 0.942 (0.939–0.946) | 0.946 (0.944–0.949) | 0.941 (0.938–0.945) |
| 100 | 0.949 (0.945–0.951) | 0.948 (0.944–0.950) | 0.946 (0.942–0.949) |

Median widths, with the width $2z_{0.975}\sqrt V$ from the exact variance in parentheses (no width's interquartile range spanned more than 0.014):

| $n$ | Classical | PPI | PPI++ |
|---|---|---|---|
| 10 | 1.390 (1.406) | 0.727 (0.758) | 0.769 (0.736) |
| 25 | 0.885 (0.890) | 0.483 (0.489) | 0.479 (0.473) |
| 50 | 0.628 (0.629) | 0.355 (0.357) | 0.344 (0.343) |
| 100 | 0.444 (0.445) | 0.267 (0.268) | 0.254 (0.253) |

The PPI++ column is explained below. Three observations of this experiment:

- *The PPI interval is between 0.52 and 0.60 times as wide as the classical one*, as Theorem 1 predicts (the ratio grows with $n$ because $r = n/N$ grows), and its coverage is as close to 0.95 as the classical interval's from $n = 25$ on.
- *Coverage is a large-sample property.* At $n = 10$ every interval covers less than 0.95, the classical one included (0.912): with ten grades on a four-point scale both the normal approximation and the estimated variance are rough. Theorem 2 is a limit theorem and promises nothing at $n = 10$. How fast the normal approximation to a mean takes hold, and how skewness slows it, is measured in [[central-limit-theorem|The Central Limit Theorem]]. Angelopoulos et al. also give nonasymptotic intervals for bounded labels (their Appendix C.2 and Proposition E.1), not developed here.
- *Imputation fails at every $n$*, with coverage about 0.02, as computed in the previous section: more human labels cannot help an estimator that does not use them.

## When does the judge help?

Theorem 1 makes the comparison with the classical interval exact. In words: the judge helps when its errors vary less than the human labels do, after paying for the noise of estimating $\mu_f$ from a finite $N$.

**Theorem 3 (when PPI beats the classical estimator).** Under the conditions of Theorem 1, $\operatorname{Var}(\hat\theta_{\mathrm{PP}}) < \operatorname{Var}(\bar Y_n)$ if and only if

$$(1 + r)\,\sigma_f^2 < 2\sigma_{Yf}, \qquad\text{equivalently}\qquad \rho > \frac{(1 + r)}{2}\,\frac{\sigma_f}{\sigma_Y} \quad (\sigma_Y, \sigma_f > 0).$$

*Proof.* Multiply both variances by $n$: the comparison is $\sigma_{f-Y}^2 + r\sigma_f^2 < \sigma_Y^2$. Expand $\sigma_{f-Y}^2 = \sigma_f^2 + \sigma_Y^2 - 2\sigma_{Yf}$; the inequality becomes $\sigma_f^2 + r\sigma_f^2 - 2\sigma_{Yf} < 0$, which is the first form. Divide by $2\sigma_Y\sigma_f > 0$ for the second. $\square$

Three things are worth reading off. The condition does not involve the bias $\mu_f - \theta$ at all, in agreement with the example of the previous section. In the limit $r \to 0$ (judge labels without end) and when the judge's labels are as variable as the human ones ($\sigma_f = \sigma_Y$), the judge helps exactly when the correlation exceeds one half; for $r > 0$ the threshold is $(1 + r)/2$. And a judge that is positively correlated with people but too weakly can make the interval *wider* than the human labels alone.

For the skim judge with $n = 25$, the threshold is $\frac12(1 + 25/1{,}199)(0.9776) = 0.499$, and $\rho = 0.856$ is far above it. The precision gained is measured by the ratio of the two variances, which tends to $\sigma_{f-Y}^2/\sigma_Y^2 = 0.2827$ as $N$ grows: with an unlimited supply of judge grades, each owner grade is worth $1/0.2827 \approx 3.5$ owner grades used alone.

**Example (a judge too weak to help).** Construct a weaker judge from the skim judge: it gives the skim judge's grade with probability one half, and otherwise a grade drawn independently from the skim judge's own distribution of grades (34, 35, 41 and 40 in 150). Its mean and variance are those of the skim judge, its covariance with the owner is half as large, 0.5384, and its correlation is 0.428. That is below the threshold of 0.499, so Theorem 3 predicts that PPI loses: the variance ratio at $n = 25$ is 1.1391. The simulation, run on this judge's exact joint distribution with the same seeds, agrees. Median coverage and width (exact width in parentheses):

| $n$ | Classical | PPI | PPI++ |
|---|---|---|---|
| 10 | 0.911 (0.907–0.914) | 0.918 (0.915–0.921) | 0.892 (0.883–0.894) |
| 25 | 0.937 (0.933–0.940) | 0.937 (0.935–0.940) | 0.925 (0.920–0.929) |
| 50 | 0.944 (0.939–0.946) | 0.945 (0.943–0.948) | 0.940 (0.936–0.944) |
| 100 | 0.946 (0.943–0.951) | 0.948 (0.945–0.954) | 0.945 (0.942–0.949) |

| $n$ | Classical | PPI | PPI++ |
|---|---|---|---|
| 10 | 1.389 (1.406) | 1.436 (1.493) | 1.186 (1.272) |
| 25 | 0.886 (0.890) | 0.936 (0.949) | 0.785 (0.806) |
| 50 | 0.628 (0.629) | 0.673 (0.677) | 0.564 (0.571) |
| 100 | 0.444 (0.445) | 0.486 (0.487) | 0.403 (0.405) |

The PPI interval is valid but wider than the classical one at every $n$. Yet the weak judge still carries information: its correlation with the owner is 0.428, not 0. The fault is in the weight. PPI gives the judge's labels a weight of 1, which is right only for a judge whose errors are small; a weaker judge should count for less. That is the next section.

## Power tuning: PPI++

Here is the idea in one sentence: multiply the judge's labels by a weight $\lambda$, which keeps the estimator unbiased for every $\lambda$, and choose the $\lambda$ that minimizes the variance.

Angelopoulos, Duchi and Zrnic (2026) introduce the weighted estimator for general losses (their problem (P)) and, for the mean (their Example 6.1),

$$\hat\theta_\lambda = \bar Y_n + \lambda\big(\tilde f_N - \bar f_n\big).$$

With $\lambda = 0$ it is the classical estimator; with $\lambda = 1$ it is $\tilde f_N - (\bar f_n - \bar Y_n) = \hat\theta_{\mathrm{PP}}$. For any fixed $\lambda$ it is the prediction-powered estimator of Theorem 1 for the rescaled judge $\lambda f$, since $\hat\theta_\lambda = \lambda\tilde f_N - (\lambda\bar f_n - \bar Y_n)$. So Theorems 1 and 2 apply to it unchanged, with $f$ replaced by $\lambda f$: it is unbiased, and its interval has asymptotic coverage $1 - \alpha$.

**Theorem 4 (the optimal weight).** Under the conditions of Theorem 1 with $\sigma_f^2 > 0$,

$$n\operatorname{Var}(\hat\theta_\lambda) = \sigma_Y^2 - 2\lambda\sigma_{Yf} + (1 + r)\lambda^2\sigma_f^2,$$

which is smallest at

$$\lambda^* = \frac{\sigma_{Yf}}{(1 + r)\,\sigma_f^2}, \qquad\text{where}\qquad n\operatorname{Var}(\hat\theta_{\lambda^*}) = \sigma_Y^2\Big(1 - \frac{\rho^2}{1 + r}\Big) \le \sigma_Y^2.$$

*Proof.* By Theorem 1 applied to the judge $\lambda f$, $n\operatorname{Var}(\hat\theta_\lambda) = \operatorname{Var}(\lambda f(X) - Y) + (n/N)\operatorname{Var}(\lambda f(X)) = \lambda^2\sigma_f^2 + \sigma_Y^2 - 2\lambda\sigma_{Yf} + r\lambda^2\sigma_f^2$. This is a quadratic in $\lambda$ with positive leading coefficient $(1 + r)\sigma_f^2$; setting its derivative $-2\sigma_{Yf} + 2(1 + r)\lambda\sigma_f^2$ to zero gives $\lambda^*$. Substituting, the minimum is $\sigma_Y^2 - \sigma_{Yf}^2/((1 + r)\sigma_f^2) = \sigma_Y^2\big(1 - \rho^2/(1 + r)\big)$, using $\sigma_{Yf}^2 = \rho^2\sigma_Y^2\sigma_f^2$. Since $\rho^2 \ge 0$, it is at most $\sigma_Y^2$, the classical value at $\lambda = 0$. $\square$

This is the paper's Proposition 2 specialized to the mean, where it gives the same $\lambda^*$. The optimal weight is a regression slope: when $r = 0$ it is the slope of the least-squares regression of $Y$ on $f(X)$, so a judge whose grades run on a compressed or stretched scale is rescaled to the human one. The factor $1 + r$ shrinks it when the judge's own mean is estimated from few unlabeled units. With the optimal weight, the variance ratio against the classical estimator is $1 - \rho^2/(1 + r)$; as $N$ grows it tends to $1 - \rho^2$, the share of the human labels' variance that a linear function of the judge's label cannot explain. In Monte Carlo language this is a **control variate** with the optimal coefficient, the subject of the planned article [[monte-carlo-integration-and-importance-sampling|Monte Carlo Integration and Importance Sampling]].

The paper also points out that the augmented inverse propensity weighted (AIPW) estimator of the missing-data literature, with the judge in place of the estimated regression function, is this estimator with $\lambda = 1/(1 + r)$ (their equation 4, which averages the judge's labels over all $n + N$ units). For $n = 25$ and $N = 1{,}199$ that weight is 0.9796.

The optimal weight depends on unknown moments, and is estimated. The plug-in of Example 6.1 of the paper is

$$\hat\lambda = \frac{\widehat{\operatorname{Cov}}_n(Y, f(X))}{(1 + n/N)\,\widehat{\operatorname{Var}}_{n+N}(f(X))},$$

the sample covariance over the labeled units divided by $(1 + n/N)$ times the sample variance of the judge's labels over all $n + N$ units. The interval is $\hat\theta_{\hat\lambda} \pm z_{1-\alpha/2}\sqrt{\hat V_{\hat\lambda}}$ with $\hat V_{\hat\lambda} = s^2_{Y - \hat\lambda f}/n + \hat\lambda^2\,\widehat{\operatorname{Var}}_{n+N}(f(X))/N$. The weight is estimated from the same labeled units that the estimator uses, so $\hat\theta_{\hat\lambda}$ is no longer exactly unbiased. It is asymptotically as good as if $\lambda^*$ were known:

**Theorem 5 (an estimated weight costs nothing in the limit).** Under the conditions of Theorem 2, let $\lambda_\infty = \sigma_{Yf}/((1 + r)\sigma_f^2)$, the limit of $\lambda^*$, and suppose $\operatorname{Var}(Y - \lambda_\infty f(X)) > 0$. Then $\sqrt n\,(\hat\theta_{\hat\lambda} - \hat\theta_{\lambda_\infty}) \xrightarrow{p} 0$. Consequently $\sqrt n(\hat\theta_{\hat\lambda} - \theta)$ converges in distribution to a normal with mean 0 and variance $\sigma_Y^2(1 - \rho^2/(1 + r))$, the optimal limit of Theorem 4, and the interval with $\hat V_{\hat\lambda}$ has asymptotic coverage $1 - \alpha$.

*Proof.* The weight $\lambda^*$ of Theorem 4 changes with $n/N$, so $\lambda^* f$ is not one fixed judge along the sequence; the proof compares with the fixed judge $\lambda_\infty f$ instead. Subtracting the two estimators, $\hat\theta_{\hat\lambda} - \hat\theta_{\lambda_\infty} = (\hat\lambda - \lambda_\infty)(\tilde f_N - \bar f_n)$. First, $\hat\lambda \xrightarrow{p} \lambda_\infty$: the sample covariance and variance converge in probability to $\sigma_{Yf}$ and $\sigma_f^2 > 0$ by the weak law, $n/N \to r$, and the ratio is a continuous function of these limits (the continuous mapping theorem of the central limit theorem page). Second, $\sqrt n(\tilde f_N - \bar f_n)$ has mean 0 and variance $\sigma_f^2(1 + n/N)$, which is bounded, so by Chebyshev's inequality it is bounded in probability. The product of a sequence bounded in probability and one tending to 0 in probability tends to 0 in probability (Lemma 4 of that page). So $\sqrt n(\hat\theta_{\hat\lambda} - \hat\theta_{\lambda_\infty}) \xrightarrow{p} 0$.

Now $\hat\theta_{\lambda_\infty}$ is the prediction-powered estimator for the fixed judge $\lambda_\infty f$. If $\sigma_{Yf} \ne 0$, that judge has $\operatorname{Var}(\lambda_\infty f(X)) > 0$ and, by hypothesis, $\operatorname{Var}(\lambda_\infty f(X) - Y) > 0$, so Theorem 2 applies: $\sqrt n(\hat\theta_{\lambda_\infty} - \theta)$ is asymptotically normal with variance $\operatorname{Var}(Y - \lambda_\infty f(X)) + r\lambda_\infty^2\sigma_f^2$, which is the quadratic of Theorem 4 at $r$ evaluated at its minimizer, $\sigma_Y^2(1 - \rho^2/(1 + r))$. If $\sigma_{Yf} = 0$, then $\lambda_\infty = 0$, $\hat\theta_{\lambda_\infty} = \bar Y_n$ is the classical mean, and the Lindeberg–Lévy theorem gives the normal limit with variance $\sigma_Y^2$, which is the same formula with $\rho = 0$. Slutsky's theorem then carries the limit over to $\hat\theta_{\hat\lambda}$. For the interval, $n\hat V_{\hat\lambda}$ converges in probability to $\operatorname{Var}(Y - \lambda_\infty f(X)) + r\lambda_\infty^2\sigma_f^2$ by the weak law and continuous mapping, the same positive limit, so the standardized estimator with $\hat V_{\hat\lambda}$ tends to the standard normal, and Step 3 of Theorem 2 applies. $\square$

The paper's Corollary 4 states the same normal limit for general losses.

**Check on the running example.** For the skim judge, $\lambda^*$ is 0.8574 at $n = 25$, and the variance ratio falls from 0.3027 (PPI) to 0.2828; the limiting ratio is $1 - \rho^2 = 0.2679$. Here the judge is good enough that tuning gains little, and in the simulation PPI++ is a little narrower than PPI from $n = 25$ on and a little wider at $n = 10$, where $\hat\lambda$ is estimated from ten pairs. For the weak judge the gain is the whole point: $\lambda^* = 0.4287$ at $n = 25$, the variance ratio is 0.8207 instead of PPI's 1.1391, and the simulated PPI++ interval is narrower than the classical one at every $n$ (0.785 against 0.886 at $n = 25$). Its coverage is a little lower than the others' at small $n$ (0.925 at $n = 25$), which is the price of estimating the weight from the same few labels; by $n = 100$ the three coverages are within 0.003 of one another.

## A finite pool: the difference and regression estimators

An evaluation usually has a fixed pool of items, all graded by the judge, from which a person grades a random sample. The target is then the mean human label over the pool, a fixed number, and the randomness comes only from which items the person grades. This is the setting of design-based survey sampling, and Angelopoulos et al. treat it in their Appendix B. It is also the one place where the site's records support a real experiment: take the 150 calibration pairs as the pool, let the owner's grades be known only on a random sample of them, and estimate the owner's mean over all 150, which is $\theta = 1.7067$.

Let the pool be units $k = 1, \ldots, N$ with human labels $y_k$ and judge labels $f_k$, all $f_k$ known. A simple random sample $s$ of $n$ units is drawn without replacement and their $y_k$ observed. Write $\bar f_U = \frac1N\sum_k f_k$ for the judge's mean over the pool, $e_k = y_k - f_k$, and $S_e^2 = \frac{1}{N-1}\sum_k (e_k - \bar e_U)^2$ for the pool variance of the errors, as in [[survey-sampling-designs|Survey Sampling Designs]].

**Theorem 6 (the difference estimator).** The estimator

$$\hat\theta_{\mathrm{D}} = \bar f_U + \frac1n\sum_{k \in s}(y_k - f_k)$$

is exactly unbiased for $\bar y_U = \frac1N\sum_k y_k$, with $\operatorname{Var}(\hat\theta_{\mathrm{D}}) = (1 - n/N)\,S_e^2/n$, and $(1 - n/N)\,s_e^2/n$ is exactly unbiased for that variance, where $s_e^2$ is the sample variance of the $e_k$ in $s$. For any fixed $\lambda$, the same holds for $\bar y_s + \lambda(\bar f_U - \bar f_s)$ with $e_k$ replaced by $y_k - \lambda f_k$, and its variance is smallest at $\lambda = S_{yf}/S_f^2$, the pool's regression slope of $y$ on $f$.

*Proof.* $\bar f_U$ is a known constant, and $\frac1n\sum_{k \in s} e_k$ is the sample mean of the variable $e$ under simple random sampling. Theorem 1 of [[survey-sampling-designs|Survey Sampling Designs]] gives that it is unbiased for $\bar e_U = \bar y_U - \bar f_U$ with variance $(1 - n/N)S_e^2/n$, and its Theorem 2 that $s_e^2$ is unbiased for $S_e^2$. Adding the constant $\bar f_U$ changes neither variance and moves the mean to $\bar y_U$. For the weighted version apply the same argument to $y_k - \lambda f_k$, whose pool variance is $S_y^2 - 2\lambda S_{yf} + \lambda^2 S_f^2$, a quadratic minimized at $\lambda = S_{yf}/S_f^2$. $\square$

Two differences from the independent-sampling theory stand out. Unbiasedness and the variance formula are exact for every $n$, not limits. And the optimal weight has no factor $1 + r$, because the judge's mean over the pool is known exactly rather than estimated from a separate sample. With the slope estimated from the sample, $\hat\lambda = s_{yf}/s_f^2$, this is the classical **regression estimator** of survey sampling, the finite-pool form of PPI++; like $\hat\theta_{\hat\lambda}$, it is no longer exactly unbiased. Coverage of the normal intervals rests on a central limit theorem for sampling without replacement, which Angelopoulos et al. state as their Proposition E.4, for $n$ and $N$ growing with $n/N$ tending to a limit in $(0, 1)$.

**Check on the 150 pairs.** Thirty runs (seeds 20261123 + 1000 + $k$, $k = 0, \ldots, 29$) of 2,000 samples each, with $n = 20$ or 40 owner grades drawn at random from the 150 pairs. The last estimator is explained in the next section. Median coverage (interquartile range), median mean width, the median standard deviation of the estimates over the 2,000 samples, and the exact standard error from the theorems:

| $n$ | Estimator | Coverage | Width | SD of estimates | Exact SE |
|---|---|---|---|---|---|
| 20 | Classical | 0.938 (0.934–0.940) | 0.925 | 0.2357 | 0.2370 |
| 20 | Difference (PPI) | 0.929 (0.926–0.934) | 0.486 | 0.1252 | 0.1260 |
| 20 | Regression (PPI++) | 0.917 (0.914–0.921) | 0.466 | 0.1269 | none |
| 20 | Stratified by judge grade | 0.926 (0.922–0.928) | 0.475 | 0.1234 | 0.1234 |
| 40 | Classical | 0.943 (0.938–0.948) | 0.603 | 0.1547 | 0.1541 |
| 40 | Difference (PPI) | 0.942 (0.937–0.944) | 0.319 | 0.0822 | 0.0820 |
| 40 | Regression (PPI++) | 0.935 (0.933–0.939) | 0.308 | 0.0814 | none |
| 40 | Stratified by judge grade | 0.938 (0.934–0.942) | 0.314 | 0.0809 | 0.0808 |

The simulated standard deviations match the exact standard errors to within Monte Carlo error, as Theorem 6 requires. With 20 owner grades and the judge, the difference estimator's standard error, 0.1260, is smaller than the classical one with 40 owner grades, 0.1541. The regression estimator's interval is the narrowest of the four at $n = 40$ but covers least often at $n = 20$ (0.917): the estimated slope makes its variance estimate optimistic in small samples (its mean width corresponds to a standard error of 0.119, against a spread of 0.1269 in its estimates), as the estimated weight did in the simulation. These are observations of this pool and these sample sizes.

## Stratified PPI

A judge may be good on some kinds of item and poor on others, or biased in opposite directions on different kinds. Fisch, Maynez, Hofer, Dhingra, Globerson and Cohen (2024) propose **stratified prediction-powered inference**: split the items into strata defined before sampling, run PPI within each stratum, and combine the stratum estimates with the strata's known weights. The idea in one sentence: a rectifier estimated separately in each stratum removes the part of the judge's error that differs between strata, which a single rectifier leaves in the variance.

Let strata $h = 1, \ldots, H$ have known weights $w_h = P(X \in A_h)$, and draw $n_h$ labeled and $N_h$ unlabeled units independently within each stratum, as in their setup. Write $\theta_h$, $\sigma_{f-Y,h}^2$ and $\sigma_{f,h}^2$ for the stratum's mean of $Y$ and variances, and $\hat\theta_h$ for the prediction-powered estimator computed within stratum $h$.

**Theorem 7 (stratified PPI).** (a) The estimator $\hat\theta_{\mathrm{S}} = \sum_h w_h\hat\theta_h$ is unbiased for $\theta$, with

$$\operatorname{Var}(\hat\theta_{\mathrm{S}}) = \sum_{h=1}^H w_h^2\Big(\frac{\sigma_{f-Y,h}^2}{n_h} + \frac{\sigma_{f,h}^2}{N_h}\Big).$$

(b) With proportional allocation, $n_h = w_hn$ and $N_h = w_hN$, this is never larger than the unstratified variance of Theorem 1, and the same holds for the weighted estimators with one weight $\lambda$ used in every stratum. (c) If the strata are the values of the judge's label, so that $f(X)$ is constant within each stratum, then $\hat\theta_{\mathrm{S}} = \sum_h w_h\bar Y_h$, the stratified mean of the human labels, and with proportional allocation $n\operatorname{Var}(\hat\theta_{\mathrm{S}}) = E[\operatorname{Var}(Y \mid f(X))]$, which is at most $n$ times the variance of PPI with the recalibrated judge $g(f(X))$, for every function $g$ (in particular $g(f) = \lambda f$, the estimators of Theorem 4) and every $N$.

*Proof.* (a) Each $\hat\theta_h$ is unbiased for $\theta_h$ with the variance in brackets by Theorem 1 applied within the stratum, the strata are sampled independently, and $\sum_h w_h\theta_h = E[Y] = \theta$ by the law of total expectation.

(b) Put $n_h = w_hn$, $N_h = w_hN$ in (a): $\operatorname{Var}(\hat\theta_{\mathrm{S}}) = \frac1n\sum_h w_h\sigma_{f-Y,h}^2 + \frac1N\sum_h w_h\sigma_{f,h}^2 = \frac1n E[\operatorname{Var}(f(X) - Y \mid H)] + \frac1N E[\operatorname{Var}(f(X) \mid H)]$, where $H$ is the stratum of the unit. By the law of total variance ([[conditional-expectation|Conditional Expectation and the Laws of Total Expectation and Variance]]), $\operatorname{Var}(U) = E[\operatorname{Var}(U \mid H)] + \operatorname{Var}(E[U \mid H]) \ge E[\operatorname{Var}(U \mid H)]$ for any $U$ with finite variance. Applied to $U = f(X) - Y$ and to $U = f(X)$, each term is at most the corresponding term $\sigma_{f-Y}^2/n$ and $\sigma_f^2/N$ of Theorem 1. For a common weight $\lambda$, apply the same argument with $\lambda f$ in place of $f$.

(c) If $f$ equals the constant $c_h$ on stratum $h$, then within the stratum $\tilde f_{N_h} = c_h$ and $\bar f_{n_h} = c_h$, so $\hat\theta_h = c_h - (c_h - \bar Y_h) = \bar Y_h$, and $\sigma_{f,h}^2 = 0$, $\sigma_{f-Y,h}^2 = \operatorname{Var}(Y \mid f(X) = c_h)$. Part (b)'s formula gives $n\operatorname{Var}(\hat\theta_{\mathrm{S}}) = E[\operatorname{Var}(Y \mid f(X))]$. For any function $g$, $g(f(X))$ is a function of $f(X)$, so the law of total variance conditioning on $f(X)$ gives $\operatorname{Var}(Y - g(f(X))) = E[\operatorname{Var}(Y \mid f(X))] + \operatorname{Var}(E[Y \mid f(X)] - g(f(X))) \ge E[\operatorname{Var}(Y \mid f(X))]$. By Theorem 1 with the judge $g(f)$, $n$ times the variance of that PPI estimator is $\operatorname{Var}(Y - g(f(X))) + r\operatorname{Var}(g(f(X)))$, which is at least $\operatorname{Var}(Y - g(f(X)))$. $\square$

Part (b) is Proposition 1 of Fisch et al., proved here for the mean. The proof also gives the equality case: equality in the law of total variance means $\operatorname{Var}(E[U \mid H]) = 0$, so stratification gains nothing exactly when the stratum means of $f(X) - Y$ and of $f(X)$ (equivalently, of $Y$ and of $f(X)$) are the same in every stratum, which is their condition. Part (c) says that when the judge's label takes few values, stratifying on it uses the judge as well as any recalibration of it can: the estimator in effect learns $E[Y \mid f(X)]$ for each grade, while PPI++ fits only a straight line. Stratifying the human sample by the judge's grades is also what the site's judging guide asks of the person who checks a model judge. Part (c) needs the weights $w_h$ known; in a finite pool they are, since the judge graded every item ($N_h/N$).

Fisch et al. also derive the allocation of the labeled sample across strata that minimizes the variance (their Proposition 3). For the labeled part of (a), $\sum_h w_h^2\sigma_{f-Y,h}^2/n_h$ is minimized subject to $\sum_h n_h = n$ by $n_h \propto w_h\sigma_{f-Y,h}$, which is Neyman's allocation applied to the judge's errors; [[survey-sampling-designs|Survey Sampling Designs]] proves it (its Theorem 5) by the Cauchy–Schwarz inequality. Strata where the judge's errors vary most get more human labels.

**Check on the running example.** The owner's mean grade within the judge's grades 0, 1, 2 and 3 is 0.265, 1.286, 2.073 and 2.925. These are close to a straight line in the judge's grade, so (c) gains little over PPI++ here: $E[\operatorname{Var}(Y \mid f(X))] = 0.3421$, against $\min_\lambda\operatorname{Var}(Y - \lambda f(X)) = \sigma_Y^2(1 - \rho^2) = 0.3448$ and $\operatorname{Var}(Y - f(X)) = 0.3640$ for plain PPI. In the finite-pool experiment above, stratifying the owner's sample by the judge's grade (allocations 5, 5, 5, 5 for $n = 20$ and 9, 9, 11, 11 for $n = 40$: proportional to the judge's 34, 35, 41 and 40, rounded to whole numbers) gave the smallest exact standard errors, 0.1234 and 0.0808. Its variance is the stratified-sampling variance of Theorem 3 of [[survey-sampling-designs|Survey Sampling Designs]] with the finite population corrections $1 - n_h/N_h$, which part (c) approximates when the strata are large.

## When the judge was tuned on the labels: splitting and cross-prediction

Every theorem so far assumes that $f$ is fixed before the labeled data are seen. That fails if the judge's prompt, its examples, or a recalibration of its grades were chosen by looking at the same human labels used for the rectifier. The rectifier would then be estimated on items the judge was fitted to, where its errors are smaller than elsewhere, and the interval would be too short.

**Proposition 8 (sample splitting).** Split the labeled units at random into a training part and an estimation part of size $n_2$, choose or fit the judge $f$ using only the training part (and anything independent of the estimation part), and compute $\hat\theta_{\mathrm{PP}}$ and its interval from the estimation part and the unlabeled units. Then, conditionally on the training part, Theorems 1 and 2 hold with $n_2$ in place of $n$. Unconditionally, the estimator is unbiased with variance $E[\sigma_{f-Y}^2]/n_2 + E[\sigma_f^2]/N$, the expectations taken over the fitted judge; and the interval's coverage tends to $1 - \alpha$ if the training part has a fixed size (its distribution does not change as $n_2$ and $N$ grow) and the fitted judge has $\sigma_f^2 > 0$ and $\sigma_{f-Y}^2 > 0$ with probability 1, or if the training part can produce only finitely many judges, each with positive variances.

*Proof.* Conditionally on the training part, $f$ is a fixed function, and the estimation part and the unlabeled units are still independent draws from the original distribution, independent of the training part. So the conditions of Theorem 1 hold conditionally, and its conclusions hold for the conditional expectation and variance given the training part. The conditional mean is $\theta$ for every outcome of the training part, so the estimator is unbiased by the law of total expectation, and by the law of total variance its variance is the average of the conditional variances plus the variance of a constant, which is the stated formula. For coverage, Theorem 2 applied conditionally gives conditional coverage tending to $1 - \alpha$ for every fitted judge with positive variances. If the training part has a fixed size, this holds for almost every outcome of it, the conditional coverage is a probability bounded by 1, and the unconditional coverage, its average over the training part, tends to $1 - \alpha$ by the bounded convergence theorem. If the training part can produce only finitely many judges, the unconditional coverage is a finite weighted average of conditional coverages, each tending to $1 - \alpha$. $\square$

(Choosing one prompt from a fixed list is the finite case. When the training part grows with $n$ and the possible judges are unlimited, the unconditional limit needs the conditional convergence to be uniform enough over the judges, which this article does not prove.)

Splitting wastes the training part for estimation. **Cross-prediction** (Zrnic and Candès, 2024) uses every labeled unit for both, as cross-validation does: the labeled data are cut into $K$ folds, a judge $f^{(j)}$ is fitted on all folds but fold $j$, and

$$\hat\theta_{+} = \frac{1}{KN}\sum_{j=1}^K\sum_{i=1}^N f^{(j)}(\tilde X_i) - \frac1n\sum_{j=1}^K\sum_{i \in I_j}\big(f^{(j)}(X_i) - Y_i\big),$$

where $I_j$ is fold $j$ and the folds have equal size $n/K$. It is unbiased, by the argument the authors give: unit $i$ in fold $j$ was not used to fit $f^{(j)}$, so conditionally on the other folds it is a fresh draw, and $E[f^{(j)}(X_i)] = E[f^{(j)}(\tilde X_{i'})]$ for every unlabeled unit $i'$; summing, the two terms' expectations differ by exactly $\theta$. Its asymptotic normality is harder, because the $K$ fitted judges depend on overlapping data. Zrnic and Candès prove it (their Theorem 1) under a **stability** condition (their Assumption 1): the fitted judges must converge to their average model as $n$ grows, which they expect of any reasonably stable learning algorithm ("intuitively, any algorithm not too sensitive to perturbing a single data point"), and which they note may fail if the number of folds grows. That theorem is cited, not proved, here. For a model judge whose prompt was tuned on human labels, the condition concerns how much the chosen prompt would change if a few labels changed, which is hard to check; sample splitting needs no such condition.

## What the guarantee does not cover

The conditions of the theorems are few, and each one excludes a common practice.

- *The human-labeled items must be a random sample of the items the estimate is about.* The 150 calibration pairs of the running example are not: they were taken at fixed ranks, and their judge grades average 1.58 against 1.10 over the pool. An estimate of the owner's mean grade over the whole pool would need the owner to grade a random sample of the pool, or a stratified random sample with known weights, and would then be covered by Theorem 6 or by the stratified version of the previous sections. The guarantee is about the population the labeled sample was drawn from, and nothing else. Angelopoulos et al. (their Section 4.2) extend PPI to some known shifts between the labeled and unlabeled distributions, covariate shift with a known likelihood ratio and certain label shifts; those extensions are cited, not treated, here.
- *The judge must be fixed before the labels are used.* Otherwise use splitting or cross-prediction (previous section).
- *The target is the human label's mean, whatever the human label measures.* Here that is the owner's grading, not relevance in any absolute sense. PPI corrects the judge toward the person who supplied the labels, with that person's own leniency: the owner graded higher than both model judges, so on these pairs a PPI estimate on the owner's scale is higher than the judge's mean.
- *Means only, in this article.* nDCG and other evaluation measures are nonlinear functions of many grades. Angelopoulos et al. extend the method to quantiles and to regression coefficients and other minimizers of convex losses (their Section 2 and Theorem 1), and Angelopoulos, Duchi and Zrnic give the efficient intervals for these targets; neither extension is derived here. A difference between two systems' mean scores on the same items is itself a mean, of the paired differences, so Theorems 1 to 7 apply to it directly ([[paired-comparisons-of-models|Paired Comparisons of Models]] treats the classical version).
- *Large-sample intervals.* The coverage theorems are limits, and the simulations show coverage a few points short of 0.95 with ten or twenty human labels.

## What is proved, what is cited, what the experiment shows

*Proved on this page:* the unbiasedness and exact variance of the prediction-powered estimator of a mean (Theorem 1); the asymptotic normality of its standardized form and the coverage of its interval as $n$ and $N$ grow with $n/N \to r$ (Theorem 2); the exact condition $(1 + r)\sigma_f^2 < 2\sigma_{Yf}$ for it to beat the classical estimator (Theorem 3); the variance of the power-tuned estimator for every weight, the optimal weight $\lambda^* = \sigma_{Yf}/((1 + r)\sigma_f^2)$ and the optimal variance $\sigma_Y^2(1 - \rho^2/(1 + r))/n$ (Theorem 4); that the plug-in weight leaves the limit unchanged (Theorem 5); the exact unbiasedness and variance of the finite-pool difference estimator and the optimal finite-pool weight (Theorem 6); the variance of stratified PPI, its advantage under proportional allocation, and the result that stratifying on the judge's grade attains $E[\operatorname{Var}(Y \mid f(X))]$ (Theorem 7); the validity of sample splitting conditionally on the training part, and unconditionally when that part has a fixed size or yields finitely many judges (Proposition 8); the unbiasedness of the cross-prediction estimator.

*Cited:* the general framework of prediction-powered inference for convex estimation problems, its nonasymptotic intervals and its distribution-shift extensions (Angelopoulos et al., 2023); power tuning for general losses, its asymptotic normality and the AIPW connection (Angelopoulos, Duchi and Zrnic, 2026); stratified PPI for general losses and its optimal allocation (Fisch et al., 2024); the central limit theorem for cross-prediction under its stability condition (Zrnic and Candès, 2024); the central limit theorem for sampling without replacement (Angelopoulos et al., 2023, Proposition E.4); Lévy's continuity theorem, through the page that cites it.

*What the experiments show:* on draws from the joint distribution of the owner's and the skim judge's grades on 150 pairs, the PPI interval was 0.52 to 0.60 times as wide as the classical one and covered as often from 25 human labels on; the imputation interval covered about 2 percent of the time; for a judge weakened to correlation 0.428, PPI was wider than the classical interval and PPI++ narrower; on the 150 pairs as a finite pool, the difference, regression and stratified estimators had about half the classical standard error. These are observations of these runs, with these grades and seeds.

## Worked problems

The problems extend the article on the running example and on a small exact population; this unit has no course assignments. Each one settles a design choice or exposes a failure.

**Problem 1 (graded or binary labels?).** *Many evaluations reduce grades to relevant or not before estimating anything. If the target is the share of pairs the owner grades 2 or 3, and the judge's label is likewise whether it grades 2 or 3, how much of the judge's value survives? Compare the limiting variance ratios $\sigma_{f-Y}^2/\sigma_Y^2$ and $1 - \rho^2$ with those of the graded labels.*

From the table, the owner calls $37 + 50 = 87$ pairs relevant (share 0.58) and the judge $41 + 40 = 81$ (share 0.54). The binary error $f - Y$ is $-1$ on the 15 pairs the owner calls relevant and the judge does not (cells (2,0), (2,1), (3,0), (3,1): $2 + 12 + 0 + 1$) and $+1$ on the 9 pairs the judge calls relevant and the owner does not (cell (1,2); cells (0,2), (0,3), (1,3) are empty). So $\Delta = (9 - 15)/150 = -0.04$ and $E[(f - Y)^2] = 24/150 = 0.16$, giving $\sigma_{f-Y}^2 = 0.16 - 0.04^2 = 0.1584$. The variance of a 0/1 label is $p(1 - p)$: $\sigma_Y^2 = 0.58 \times 0.42 = 0.2436$ and $\sigma_f^2 = 0.54 \times 0.46 = 0.2484$. From $\sigma_{f-Y}^2 = \sigma_f^2 + \sigma_Y^2 - 2\sigma_{Yf}$, $\sigma_{Yf} = 0.1668$ and $\rho = 0.678$. The limiting ratios are $0.1584/0.2436 = 0.650$ for PPI and $1 - \rho^2 = 0.540$ for PPI++, against 0.2827 and 0.2679 for the graded labels. Thresholding throws away most of what the judge knows: the two judges' grades mostly differ by one step, and a one-step difference that crosses the threshold between 1 and 2 becomes a full disagreement while one that does not cross it vanishes. With binary labels, each owner label is worth about $1/0.650 \approx 1.5$ owner labels alone instead of 3.5. If the binary share is the quantity wanted, the judge's graded label can still serve as the predictor, since Theorems 1 and 4 allow any fixed function of the judge's output as $f$. With the graded label predicting the owner's binary label, the correlation is 0.725 and the limiting PPI++ ratio $1 - \rho^2$ falls to 0.474; stratifying on the judge's four grades (Theorem 7(c), where the owner's share of relevant pairs is 0.059, 0.371, 0.780 and 1 within the judge's grades 0 to 3) gives $E[\operatorname{Var}(Y \mid f(X))]/\sigma_Y^2 = 0.467$. Reduce the target if the question requires it, but not the judge's output.

**Problem 2 (how many owner grades an interval needs).** *For a 95% interval of half-width 0.2 grade points, how many owner grades are needed with the classical interval, with PPI and with PPI++ (optimal weight), when the judge has graded $N = 1{,}199$ items? Use the variances of the running example's table as if they were known.*

The half-width $1.96\sqrt{V}$ is at most 0.2 when $V \le (0.2/1.96)^2$. Classical: $1.2873/n \le (0.2/1.96)^2$ gives $n \ge 123.6$, so 124. PPI: by Theorem 1, $0.3640/n + 1.2303/1{,}199 \le (0.2/1.96)^2$; the second term uses up about a tenth of the allowance, and the smallest whole $n$ is 39. PPI++: Theorem 4 with $r = n/1{,}199$; the smallest whole $n$ is 36. With an unlimited number of judge grades the requirements would be 123.6, 35.0 and 33.1 (before rounding up). The judge saves about 85 of 124 owner grades; tuning saves three more. (These variances describe the 150 calibration pairs; a pool with a different mix of relevant pages would have different variances, so a real plan would estimate them from a pilot, as [[power-analysis-for-evaluations|Power Analysis for Evaluations]] does for comparisons.)

**Problem 3 (a judge too weak to help).** *For the weakened judge of the example (correlation 0.428 with the owner, the same variance as the skim judge), decide by Theorem 3 whether PPI beats the classical estimator at $n = 25$, $N = 1{,}199$, and find the optimal weight and the variance ratio of PPI++.*

The threshold is $\frac{1 + r}{2}\frac{\sigma_f}{\sigma_Y}$ with $r = 25/1{,}199$ and $\sigma_f/\sigma_Y = \sqrt{1.2303/1.2873} = 0.9776$, which is 0.499. The correlation 0.428 is below it, so PPI loses; Theorem 1 gives its variance ratio, 1.1391. Theorem 4 gives $\lambda^* = 0.5384/((1 + 25/1{,}199) \times 1.2303) = 0.4287$ and the ratio $1 - \rho^2/(1 + 25/1{,}199)$ with $\rho = 0.4278$, which is 0.8207. The judge is worth using, at less than half the weight PPI gives it.

**Problem 4 (every sample of a six-pair population).** *A pool has six pairs with human grades $y = (0, 1, 1, 2, 3, 3)$ and judge grades $f = (0, 0, 1, 1, 2, 3)$. A person grades a simple random sample of two. Verify Theorem 6 by listing all samples, and compare with the classical estimator.* With two human labels no large-sample theorem says anything; Theorem 6 is exact, and this is the smallest case on which to see it.

The target is $\bar y_U = 10/6 = 5/3$ and the judge's mean $\bar f_U = 7/6$. The errors $e = y - f$ are $(0, 1, 0, 1, 1, 0)$, with mean $1/2$ and $S_e^2 = 6 \times (1/4)/5 = 3/10$. There are $\binom62 = 15$ samples. The difference estimate is $7/6$ plus the mean of the two sampled errors: both errors 0 (the 3 samples from units 1, 3 and 6) gives $7/6$; both 1 (the 3 samples from units 2, 4 and 5) gives $7/6 + 1 = 13/6$; one of each (9 samples) gives $7/6 + 1/2 = 5/3$. The average is $(3 \times 7/6 + 3 \times 13/6 + 9 \times 5/3)/15 = 25/15 = 5/3$: unbiased. The variance over the 15 samples is $(3(1/2)^2 + 3(1/2)^2 + 0)/15 = 1/10$, and Theorem 6 gives $(1 - 2/6)(3/10)/2 = 1/10$. The classical estimate $\bar y_s$ has variance $(1 - 2/6)S_y^2/2$ with $S_y^2 = 22/15$, which is $22/45$, nearly five times as large. The script checks both variances by enumeration.

## Open questions

- *Is the skim judge as good on the whole pool as on the 150 top-ranked pairs?* Every variance above was measured on pairs at ranks 1 to 18 of 25 queries, whose grades run high. Settled by the owner grading a random sample of the current pool, stratified by the judge's grade as Theorem 7 recommends (about 40 pairs, by Problem 2), and computing $s_{f-Y}^2$ within each stratum; that sample would also give the first valid interval for the owner's mean grade over the pool.
- *Can nDCG@10 on the owner's scale be estimated the same way?* nDCG is a ratio of sums of gains over a query's pages, not a mean of labels. Settled by applying the M-estimation form of PPI++ (Angelopoulos, Duchi and Zrnic, 2026, Section 4) or a per-query difference estimator to the gains, and measuring coverage by simulation on the 150 pairs as this article's script does for the mean grade.
- *Which interval keeps its coverage with 10 to 20 human labels on a four-point scale?* In this article's experiments the normal intervals covered between 0.888 and 0.938 (medians) with 10 or 20 human labels. Settled by rerunning the script's simulation with t quantiles, with the nonasymptotic intervals of Angelopoulos et al. (2023, Appendix C.2), and with a bootstrap of the rectifier ([[bootstrap-confidence-intervals|Bootstrap Confidence Intervals]]).
- *How much does tuning a judge's prompt on the calibration labels shorten the interval falsely?* Proposition 8 says splitting avoids the problem but not how large it is. Settled by choosing among several judging prompts by agreement on one half of a human-graded random sample, and comparing the rectifier estimated on that half with the one estimated on the other half, over repeated random splits.

## Summary

| Estimator | Formula | Variance (times $n$) | Reference |
|---|---|---|---|
| Classical | $\bar Y_n$ | $\sigma_Y^2$ | [[standard-errors-for-benchmark-scores]] |
| Imputation | $\tilde f_N$ | biased by $\mu_f - \theta$ | this page |
| PPI | $\tilde f_N - (\bar f_n - \bar Y_n)$ | $\sigma_{f-Y}^2 + r\sigma_f^2$ | Theorems 1, 2 |
| PPI beats classical | | iff $(1 + r)\sigma_f^2 < 2\sigma_{Yf}$ | Theorem 3 |
| PPI++ | $\bar Y_n + \lambda(\tilde f_N - \bar f_n)$ | $\sigma_Y^2(1 - \rho^2/(1 + r))$ at $\lambda^* = \frac{\sigma_{Yf}}{(1 + r)\sigma_f^2}$ | Theorems 4, 5 |
| Finite pool | $\bar f_U + \bar e_s$ | $(1 - n/N)S_e^2$ (exact) | Theorem 6 |
| Stratified | $\sum_h w_h\hat\theta_h$ | $\le$ PPI's (proportional); $E[\operatorname{Var}(Y \mid f)]$ on the judge's grades | Theorem 7 |
| Judge fitted on labels | split, or cross-predict | Theorems 1, 2 on the held-out part | Proposition 8 |

## What we have learned

A model judge's labels can enter a confidence interval for a human-scale mean without being trusted. The judge supplies the many labels; a random sample of human labels supplies the rectifier, the judge's average error, which is subtracted. The estimator is unbiased whatever the judge does, its interval covers in large samples, and its width depends on how much the judge's errors vary, not on their average: on the site's 150 pairs a stricter judge with correlation 0.856 nearly halved the interval's width. A weaker judge can widen it, and power tuning repairs that by weighting the judge by a regression slope, which never loses to the human labels alone in the limit. In a fixed pool the same estimators are the difference and regression estimators of survey sampling, with exact variances, and stratifying the human sample on the judge's grade uses the judge as well as any recalibration can.

The theory leaves open what makes a judge's errors small or large, and how its bias and agreement with people are measured. That is the subject of [[language-models-as-judges|Language Models as Judges]]. How many human labels a comparison of two systems needs, with or without a judge, follows from the variances here and the methods of [[power-analysis-for-evaluations|Power Analysis for Evaluations]].

## References

- Angelopoulos, A. N., Bates, S., Fannjiang, C., Jordan, M. I., and Zrnic, T. (2023). Prediction-powered inference. *Science*, 382(6671), 669–674. https://doi.org/10.1126/science.adi6000. Read in the arXiv version, arXiv:2301.09633v4; section, algorithm, proposition and appendix numbers are from that version.
- Angelopoulos, A. N., Duchi, J. C., and Zrnic, T. (2026). PPI++: Efficient prediction-powered inference. *The Annals of Applied Statistics*, 20(3), 2235–2252. https://doi.org/10.1214/26-AOAS2215. Read in the arXiv version, arXiv:2311.01453v2 (March 2024); section, example and corollary numbers are from that version.
- Fisch, A., Maynez, J., Hofer, R. A., Dhingra, B., Globerson, A., and Cohen, W. W. (2024). Stratified prediction-powered inference for effective hybrid evaluation of language models. In *Advances in Neural Information Processing Systems 37*, 111489–111514. https://doi.org/10.52202/079017-3541. Read in the arXiv version, arXiv:2406.04291v2, titled "Stratified prediction-powered inference for hybrid language model evaluation"; proposition numbers are from that version.
- Zrnic, T., and Candès, E. J. (2024). Cross-prediction-powered inference. *Proceedings of the National Academy of Sciences*, 121(15), e2322083121. https://doi.org/10.1073/pnas.2322083121
