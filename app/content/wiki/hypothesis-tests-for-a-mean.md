---
title: Hypothesis Tests for a Mean
summary: How a test of a population mean works and what its p-value says. The logic of a test, the z test with known standard deviation and the t test with estimated standard deviation, worked on NHANES blood pressures and Student's sleep data, one- and two-sided alternatives, why a test and a confidence interval always agree, and the American Statistical Association's six principles for reading a p-value.
tags: statistics, biostatistics, hypothesis testing, p-value, t test, z test, NHANES
topic: hypothesis-testing
---

Ten patients each took two sleeping drugs, and on average they slept 1.58 hours longer with the second than with the first. [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] turned that number into a 95% confidence interval, 0.70 to 2.46 hours, which answers the question "how large is the difference?" A different question is often asked first: are the data consistent with the two drugs being equally effective? Ten patients is a small sample, and some of the 1.58 hours is surely chance. A **hypothesis test** asks whether a difference this large is the kind of thing chance alone would be expected to produce.

This article builds the test for a population mean from the same sampling distributions that gave the intervals. It defines the parts of a test, works the $z$ test on NHANES blood pressures and the $t$ test on Student's sleep data, treats one- and two-sided alternatives, and proves that a test and an interval are two readings of one calculation. It ends with how a $p$-value should and should not be read, following the American Statistical Association's 2016 statement. The two ways a test can be wrong are the subject of [[type-i-and-type-ii-errors|Type I and Type II Errors]], and choosing a sample large enough for a test to find what it is looking for is in [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]].

## The logic of a test

A test reasons the way a skeptic does. Start by supposing the uninteresting explanation is true: the drugs are equally effective, and any difference in sleep is chance. Work out what data that supposition predicts. Then compare the data actually observed with the prediction. If the observed data would be very unusual under the supposition, that is evidence against it; if they are ordinary, the supposition survives, though it has not been shown true.

The parts of this argument have names.

- The **null hypothesis** $H_0$ is the statement being tested, usually that a parameter equals a particular value: $H_0: \mu = \mu_0$. For the sleep data, $\mu$ is the mean extra sleep from drug 2 over drug 1 in a population of such patients, and $\mu_0 = 0$.
- The **alternative hypothesis** $H_A$ says which departures from $H_0$ the test is meant to detect: $H_A: \mu \ne \mu_0$ for departures in either direction, or $H_A: \mu > \mu_0$ or $H_A: \mu < \mu_0$ for one direction only.
- The **test statistic** measures how far the data fall from what $H_0$ predicts, in units that make its distribution known when $H_0$ is true. For a mean, it is the distance from the sample mean to $\mu_0$ in standard errors.
- The **$p$-value** is the probability, computed supposing $H_0$ and every other assumption of the model are true, of a test statistic at least as far from what $H_0$ predicts as the one observed.
- The **significance level** $\alpha$, chosen before the data are seen, is the threshold: $H_0$ is rejected when $p \le \alpha$. Equivalently, it is rejected when the test statistic falls in the **rejection region**, the set of values that has probability $\alpha$ under $H_0$; its boundaries are the **critical values**.

The American Statistical Association's statement on $p$-values gives the informal definition this way: "a p-value is the probability under a specified statistical model that a statistical summary of the data (e.g., the sample mean difference between two compared groups) would be equal to or more extreme than its observed value" (Wasserstein and Lazar, 2016). The NIST/SEMATECH *e-Handbook of Statistical Methods* (§7.1.3.1) gives the same definition in terms of the test statistic and recommends deciding in advance how small a $p$-value will lead to rejection, which is the same thing as choosing $\alpha$.

The vocabulary of the decision is deliberately lopsided. A test either rejects $H_0$ or **fails to reject** it. It never accepts or proves $H_0$, because data that are consistent with $\mu = 0$ are also consistent with many values near 0, and the test was not designed to tell them apart.

## The z test: when sigma is known

The test statistic comes from the pivot used for confidence intervals in [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]]. If $X_1, \dots, X_n$ are independent draws from a population with mean $\mu$ and known standard deviation $\sigma$, then

$$Z = \frac{\bar{X} - \mu}{\sigma/\sqrt{n}}$$

has a standard normal distribution, exactly for a normal population and approximately for a large sample from any population. If $H_0: \mu = \mu_0$ is true, substituting $\mu_0$ for $\mu$ gives a quantity computable from the data whose distribution is known:

$$z = \frac{\bar{x} - \mu_0}{\sigma/\sqrt{n}} \sim N(0, 1) \text{ under } H_0.$$

This is the **one-sample $z$ test**. For $H_A: \mu \ne \mu_0$, values of $z$ far from zero in either direction count against $H_0$, so the two-sided $p$-value adds both tails:

$$p = P(|Z| \ge |z|) = 2\left[1 - \Phi(|z|)\right],$$

where $\Phi$ is the standard normal distribution function. At level $\alpha$ the rejection region is $|z| \ge z_{1-\alpha/2}$, which is $|z| \ge 1.960$ at $\alpha = 0.05$.

### A test where the answer is known

The NHANES blood pressure population of [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]] lets us watch a test at work with the truth in view. The 5,247 adults examined in the 2017 to 2018 survey have a mean systolic blood pressure of $\mu = 126.36$ mm Hg and a standard deviation of $\sigma = 20.12$ mm Hg. That article's first random sample of 25 adults had mean $\bar{x} = 128.88$. Testing $H_0: \mu = 126.36$, which here we know to be true,

$$z = \frac{128.88 - 126.36}{20.12/\sqrt{25}} = \frac{2.52}{4.025} = 0.626, \qquad p = 2[1 - \Phi(0.626)] = 0.531.$$

The sample mean is about six tenths of a standard error from the hypothesized value, and a distance at least that large happens in 53% of samples when $H_0$ is true. There is no evidence against $H_0$, and the test does not reject it. The 95% interval from the same sample, $[120.99, 136.77]$, contains 126.36, as the section on intervals below shows it must.

## The t test: when sigma is estimated

When $\sigma$ is unknown, it is replaced by the sample standard deviation $s$, and [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] derived the consequence: for a normal population, $(\bar{X} - \mu)/(S/\sqrt{n})$ has a $t$ distribution with $n - 1$ degrees of freedom. Under $H_0: \mu = \mu_0$,

$$t = \frac{\bar{x} - \mu_0}{s/\sqrt{n}} \sim t_{n-1} \text{ under } H_0,$$

and the two-sided $p$-value is $2\,P(T_{n-1} \ge |t|)$, with rejection region $|t| \ge t_{n-1,\,1-\alpha/2}$. This is the **one-sample $t$ test**, given in this form in the NIST handbook (§7.2.2), which writes $\bar{Y}$ and $N$ for $\bar{x}$ and $n$. It is the test used in practice for a mean, since $\sigma$ is rarely known.

### Student's sleep data

The ten differences in hours of sleep, drug 2 minus drug 1, were worked in [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]]: $\bar{d} = 1.580$, $s_d = 1.2300$, and the estimated standard error is $s_d/\sqrt{10} = 0.3890$ hours. The test of equal effectiveness follows in four steps.

**Step 1, the hypotheses.** $H_0: \mu = 0$, the drugs give the same sleep on average; $H_A: \mu \ne 0$, they do not. The alternative is two-sided because, before the trial, a difference in either direction would have mattered.

**Step 2, the test statistic.**

$$t = \frac{\bar{d} - 0}{s_d/\sqrt{n}} = \frac{1.580}{0.3890} = 4.062,$$

with $n - 1 = 9$ degrees of freedom. The observed mean difference is about four standard errors from zero.

**Step 3, the $p$-value.** Under $H_0$, $t$ follows the $t$ distribution with 9 degrees of freedom, and

$$p = 2\,P(T_9 \ge 4.062) = 0.0028.$$

**Step 4, the decision.** At $\alpha = 0.05$ the critical value is $t_{9,\,0.975} = 2.2622$, and $4.062$ exceeds it; equivalently, $0.0028 < 0.05$. $H_0$ is rejected. It would also be rejected at $\alpha = 0.01$, whose critical value is $t_{9,\,0.995} = 3.2498$.

{{figure: null-distribution.svg | What the null hypothesis predicts for Student's sleep data: the t distribution with 9 degrees of freedom. The orange tails beyond plus or minus 2.262 hold 5% of the probability and form the rejection region at alpha = 0.05. The observed t of 4.06 lies far out in the right tail; the p-value is the area beyond plus and minus 4.06, too small to see at this scale (0.0028).}}

The conclusion is that the data are hard to reconcile with equal effectiveness: if the drugs were equally effective and the model's assumptions held, a mean difference at least four standard errors from zero would occur in about 3 samples in 1,000. The confidence interval adds what the test does not, how large the difference plausibly is: 0.70 to 2.46 hours.

Using the normal distribution with $s_d$ in place of $\sigma$ would have given $p = 2[1 - \Phi(4.062)] = 0.00005$, a $p$-value nearly sixty times smaller. The $t$ distribution's heavier tails are the price of estimating $\sigma$ from ten numbers, and ignoring them overstates the evidence, just as it understates the width of an interval.

### Fisher's version

R. A. Fisher's *Statistical Methods for Research Workers* (1925), a handbook written for working scientists, used the same data as its example of the significance of the mean of a small sample (§24, Ex. 19), quoted from Student's paper. Fisher compared the statistic with his table of $t$: for 9 degrees of freedom only one value in a hundred exceeds 3.250 by chance, so "the difference between the results is clearly significant." He then checked the conclusion a second way. Of the nine differences that are not zero, all are positive, and if the drugs were equally effective each sign would be like a coin toss, so all nine would agree by chance only twice in $2^9 = 512$ trials. This is the sign test, developed in [[sign-and-signed-rank-tests|The Sign Test and the Wilcoxon Signed-Rank Test]]; Fisher preferred the $t$ test because it uses "the actual values and not merely of their signs" (Fisher, 1925, §24).

The book is also the source usually cited for the convention of 0.05. Discussing the normal distribution, Fisher wrote that the deviation for which $P = .05$ "is 1.96 or nearly 2; it is convenient to take this point as a limit in judging whether a deviation is to be considered significant or not" (Fisher, 1925, §12). The reason he gave was convenience.

## A sample where the effect is real

Adults aged 60 and over in the NHANES population, 1,923 of them, have a mean systolic pressure of 136.85 mm Hg, 10.49 mm Hg above the all-adult mean. Suppose a study draws 25 of them and asks whether older adults' mean differs from the all-adult value, testing $H_0: \mu = 126.36$ against $H_A: \mu \ne 126.36$. Here we know $H_0$ is false. The script's sample (seed 1) gave $\bar{x} = 133.19$ and $s = 18.76$, so

$$t = \frac{133.19 - 126.36}{18.76/\sqrt{25}} = \frac{6.83}{3.751} = 1.820, \qquad p = 2\,P(T_{24} \ge 1.820) = 0.081.$$

The critical value is $t_{24,\,0.975} = 2.0639$, and the test does not reject $H_0$ at the 0.05 level, although the difference it was looking for is real and clinically meaningful. The 95% interval, $[125.44, 140.93]$, shows why: it includes the null value, and it also includes differences of 14 mm Hg. Twenty-five people were too few to settle the question. A study that reported this result as "no difference between older adults and the general population" would be reporting the opposite of the truth. How often a study of this size misses a real difference of this size is a question about its power, answered in [[type-i-and-type-ii-errors|Type I and Type II Errors]]: about 31% of the time.

## One-sided and two-sided tests

Sometimes only one direction of departure matters. A one-sided test puts all of $\alpha$ in one tail. The three forms of the test for a mean, as listed in the NIST handbook (§7.2.2), are:

| Null hypothesis | Alternative | Reject $H_0$ at level $\alpha$ when | $p$-value |
|---|---|---|---|
| $\mu = \mu_0$ | $\mu \ne \mu_0$ | $\lvert t \rvert \ge t_{n-1,\,1-\alpha/2}$ | $2\,P(T_{n-1} \ge \lvert t \rvert)$ |
| $\mu \le \mu_0$ | $\mu > \mu_0$ | $t \ge t_{n-1,\,1-\alpha}$ | $P(T_{n-1} \ge t)$ |
| $\mu \ge \mu_0$ | $\mu < \mu_0$ | $t \le -t_{n-1,\,1-\alpha}$ | $P(T_{n-1} \le t)$ |

The $z$ test has the same table with $z$ and the normal distribution in place of $t$ and $T_{n-1}$.

The one-sided nulls are composite: $H_0: \mu \le \mu_0$ contains many values of $\mu$. The test statistic is still computed at the boundary value $\mu_0$, and that is enough. If the true mean is below $\mu_0$, the sample mean tends to fall even further from the rejection region than it would at $\mu_0$, so the chance of rejecting is at most $\alpha$; the boundary is the worst case, and controlling the error there controls it everywhere in $H_0$.

For the sleep data, a one-sided alternative $H_A: \mu > 0$, that drug 2 gives more sleep, has $p = P(T_9 \ge 4.062) = 0.0014$, half the two-sided value. This is the number that [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]] found as the confidence level 0.99858 at which the lower bound reaches zero, and it agrees with the 0.9985 that Student (1908) reported as the probability that drug 2 is the better soporific. Student's reading of it is not the modern one, as the section on reading a $p$-value explains.

A one-sided test is more sensitive in its chosen direction and blind in the other. Two cautions follow.

- **The side must be chosen before the data are seen.** For the older adults above, the two-sided $p$ was 0.081, while a test of $H_A: \mu > 126.36$ would give $p = P(T_{24} \ge 1.820) = 0.041$, below 0.05. Choosing the one-sided test after seeing which way the sample mean fell would turn a nonsignificant result into a significant one, and [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]] showed by simulation that doing so doubles the error rate from 5% to 10%. A one-sided test is legitimate when the protocol specifies it in advance, for a question that genuinely has one direction, such as whether a new treatment is at least as good as the standard.
- **Two-sided is not always right either.** Greenland and colleagues (2016, misinterpretation 14) list "one should always use two-sided $p$-values" among common errors: when the question of interest is one-sided, a one-sided $p$-value is the appropriate one, provided the report says so and why.

## Tests and intervals are the same calculation

The test and the confidence interval were built from the same pivot, and they always agree. For the two-sided $t$ test at level $\alpha$:

The test fails to reject $H_0: \mu = \mu_0$ exactly when $|t| < t_{n-1,\,1-\alpha/2}$, that is, when

$$-t_{n-1,\,1-\alpha/2} < \frac{\bar{x} - \mu_0}{s/\sqrt{n}} < t_{n-1,\,1-\alpha/2}.$$

Multiplying through by $s/\sqrt{n}$, which is positive, and rearranging each inequality to isolate $\mu_0$,

$$\bar{x} - t_{n-1,\,1-\alpha/2}\frac{s}{\sqrt{n}} < \mu_0 < \bar{x} + t_{n-1,\,1-\alpha/2}\frac{s}{\sqrt{n}}.$$

That is exactly the statement that $\mu_0$ lies inside the $100(1-\alpha)\%$ confidence interval. So the $100(1-\alpha)\%$ interval is the set of values $\mu_0$ that a two-sided level-$\alpha$ test would not reject, and a value is rejected exactly when it lies outside the interval. The NIST handbook (§7.2.2.1) states the same equivalence: the 95% interval includes the null value if, and only if, the hypothesis would not be rejected at the 5% level. The one-sided version, a test against a lower confidence bound, is derived in [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]].

The equivalence can be drawn. Computing the two-sided $p$-value for every hypothesized value $\mu_0$, not only for zero, gives a curve that peaks at $p = 1$ when $\mu_0$ equals the sample mean and falls away on both sides.

{{figure: p-value-function.svg | The two-sided p-value of the t test for Student's sleep data, computed for every hypothesized mean mu0 rather than only for zero. It equals 1 at the sample mean, 1.58 hours, and crosses p = 0.05 exactly at 0.70 and 2.46, the ends of the 95% confidence interval. The null value of zero, far out on the left, has p = 0.0028.}}

| Hypothesized mean $\mu_0$ (hours) | 0 | 0.5 | 0.70 | 1.0 | 1.58 | 2.0 | 2.46 | 3.0 |
|---|---|---|---|---|---|---|---|---|
| Two-sided $p$ | 0.0028 | 0.0215 | 0.050 | 0.170 | 1.000 | 0.308 | 0.050 | 0.0053 |

The curve makes two points that a single test hides. The value zero is not special to the data; it is one of many hypotheses, and the data are about as incompatible with a mean of 3 hours ($p = 0.0053$) as with a mean of zero. And the values inside the interval are not all equally compatible with the data: 1.58 fits perfectly and 0.70 only barely. Greenland and colleagues (2016) recommend thinking of $p$-values this way, as a measure of the compatibility between the data and each candidate value under the model, and note that the exclusive focus on the null value obscures the close relationship between $p$-values and intervals.

A practical consequence is that an interval carries everything the test does and more. Reporting $\bar{d} = 1.58$ hours, 95% interval 0.70 to 2.46, tells a reader that a test of zero rejects at 0.05, that a test at 0.01 would also reject (the 99% interval, $[0.316, 2.844]$, excludes zero too), and how large the effect plausibly is.

## Reading a p-value

The $p$-value is among the most misread numbers in science. In 2016 the American Statistical Association, for the first time, issued a statement on a matter of statistical practice: six principles for the use and interpretation of $p$-values, written for researchers, practitioners and science writers who are not primarily statisticians (Wasserstein and Lazar, 2016). The editorial that accompanies it explains that the board was responding in part to concern about the reproducibility of published research, and that the statement deliberately left out alternative hypotheses, error types and power, which the next two articles of this topic take up. The principles, with what each means for a test of a mean:

**1. "P-values can indicate how incompatible the data are with a specified statistical model."** The smaller the $p$-value, the greater the incompatibility of the data with the null hypothesis, if the assumptions used to compute it hold. For the sleep data the model includes $\mu = 0$, but also that the ten differences are independent draws from a normal population. A small $p$-value casts doubt on the model as a whole, of which the null hypothesis is one part.

**2. "P-values do not measure the probability that the studied hypothesis is true, or the probability that the data were produced by random chance alone."** The $p$-value is computed by supposing $H_0$ is true, so it cannot also be the probability that $H_0$ is true. $p = 0.0028$ for the sleep data does not mean there is a 0.28% chance that the drugs are equally effective; nor, read the other way, is $1 - p = 0.9972$ the probability that drug 2 is better. Student's 1908 reading of the one-sided value as "the odds are about 666 to one that 2 is the better soporific" is exactly this inversion, and it is the first misinterpretation in Greenland and colleagues' list (2016, misinterpretation 1). Turning a $p$-value into a probability for a hypothesis needs a prior probability for the hypothesis and Bayes' theorem, the same structure as turning a test result into the probability of disease in [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]].

**3. "Scientific conclusions and business or policy decisions should not be based only on whether a p-value passes a specific threshold."** Nothing happens at 0.05 except a convention. The older-adult sample above has $p = 0.081$: by the threshold, "not significant"; by the interval, a mean between 0.9 mm Hg below and 14.6 mm Hg above the all-adult value. The interval describes what the data say; the word "nonsignificant" describes only which side of a convenient line the $p$-value fell.

**4. "Proper inference requires full reporting and transparency."** A $p$-value means what it says only if it was not selected for being small. Running several analyses and reporting the one that reached significance, choosing the side of a test after looking, or stopping data collection as soon as $p$ dips below 0.05 all make the reported $p$-value uninterpretable. [[type-i-and-type-ii-errors|Type I and Type II Errors]] measures how much each practice inflates the error rate.

**5. "A p-value, or statistical significance, does not measure the size of an effect or the importance of a result."** The $t$ statistic is the estimated effect divided by its standard error, and the standard error shrinks like $1/\sqrt{n}$, so any nonzero difference becomes significant with enough data and any difference can fail to be significant with too little. The script checked both directions on the NHANES population.

| Situation | True difference from $\mu_0$ | $n$ | Median $p$ | Share of samples with $p < 0.05$ |
|---|---|---|---|---|
| All adults, $H_0: \mu = 125$ | 1.36 mm Hg | 5,000 | $1.9 \times 10^{-6}$ | 0.998 |
| Aged 60 and over, $H_0: \mu = 126.36$ | 10.49 mm Hg | 10 | 0.142 | 0.248 |

A difference of 1.36 mm Hg, too small to matter to any patient, gives a typical $p$-value of two in a million with 5,000 people. A difference of 10.5 mm Hg, large enough to matter a great deal, gives a typical $p$-value of 0.14 with 10 people and is detected in only a quarter of samples. The $p$-value mixes the size of the effect with the size of the study; the estimate and its interval keep them apart.

**6. "By itself, a p-value does not provide a good measure of evidence regarding a model or hypothesis."** In particular, a large $p$-value is not evidence for the null hypothesis. The NHANES sample of 25 from all adults gave $p = 0.53$ for $H_0: \mu = 126.36$, which happens to be true; the older-adult sample gave $p = 0.081$ for the same $H_0$, which is false. Neither number, alone, says which case it came from. Greenland and colleagues (2016, misinterpretations 4 to 6) list the forms this error takes, from reading a nonsignificant result as showing that the test hypothesis is true to concluding that "no effect was observed", and point to the interval as the remedy: it shows at once whether the data exclude effects that would matter.

The statement closes by noting that some statisticians supplement or replace $p$-values with approaches that emphasize estimation, such as confidence intervals, or with Bayesian methods and likelihood ratios. Its last sentence is the shortest summary of all six principles: "No single index should substitute for scientific reasoning."

## Assumptions

The $t$ test inherits the assumptions of the $t$ interval: independent observations from a single population, and, for exact error rates in small samples, a normal population. [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] showed that the $t$ interval tolerates moderate skewness and fails for strong skewness, and the test, being the same calculation, behaves the same way. One detail matters more for tests than for intervals. For a right-skewed population such as blood pressure, a one-sided test of $H_A: \mu < \mu_0$ rejects a true null much more often than $\alpha$, and the opposite one-sided test much less often, because samples that miss the long tail have both a low mean and a small standard deviation. [[type-i-and-type-ii-errors|Type I and Type II Errors]] measures the size of the effect. The paired design of the sleep trial reduces to a one-sample test on the differences, and is developed further in [[paired-samples-t-test|The Paired Samples t-Test]]; for skewed data or outliers, [[sign-and-signed-rank-tests|the sign and signed-rank tests]] make weaker assumptions.

The same tests, applied to the per-topic differences between two search engines, are worked in the information retrieval wiki's [[significance-testing|Significance Testing]], alongside the sign test, the Wilcoxon test, the randomization test and the bootstrap on one example where they disagree.

## In Python

```python
import numpy as np
from scipy import stats

d = np.array([1.2, 2.4, 1.3, 1.3, 0.0, 1.0, 1.8, 0.8, 4.6, 1.4])
res = stats.ttest_1samp(d, popmean=0)
print(res.statistic, res.pvalue)                  # 4.062, 0.00283
print(stats.ttest_1samp(d, 0, alternative='greater').pvalue)   # 0.00142
print(res.confidence_interval(0.95))              # about (0.700, 2.460)

# z test with known sigma: no library call needed
from statistics import NormalDist
z = (128.88 - 126.36) / (20.12 / 25 ** 0.5)
print(z, 2 * (1 - NormalDist().cdf(abs(z))))      # 0.626, 0.531
```

`ttest_1samp` reports a two-sided $p$-value unless `alternative` is set; the side should come from the study's question, not from the result. Every number in this article is computed by `tools/experiments/applied-statistics/hypothesis-tests-for-a-mean.py` in the site's repository, which implements the $t$ distribution directly and was checked against scipy 1.17.1.

## References

- Fisher, R. A. (1925). *Statistical Methods for Research Workers*. Edinburgh: Oliver and Boyd. §12 (The normal distribution) and §24 (The significance of the mean of a unique sample), Ex. 19. Online edition: Classics in the History of Psychology, York University. https://psychclassics.yorku.ca/Fisher/Methods/
- Greenland, S., Senn, S. J., Rothman, K. J., Carlin, J. B., Poole, C., Goodman, S. N., and Altman, D. G. (2016). Statistical tests, P values, confidence intervals, and power: a guide to misinterpretations. *European Journal of Epidemiology*, 31(4), 337–350.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographic Variables and Sample Weights (DEMO_J) and Blood Pressure (BPX_J) data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.1.3.1 (Critical values and p values), §7.2.2 (Are the data consistent with the assumed process mean?) and §7.2.2.1 (Confidence interval approach). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Student (1908). The probable error of a mean. *Biometrika*, 6(1), 1–25.
- Wasserstein, R. L., and Lazar, N. A. (2016). The ASA statement on p-values: Context, process, and purpose. *The American Statistician*, 70(2), 129–133. https://doi.org/10.1080/00031305.2016.1154108
