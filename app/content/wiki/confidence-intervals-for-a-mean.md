---
title: Confidence Intervals for a Mean: z and t
summary: The interval for a population mean when the standard deviation is known (z) and when it must be estimated from the sample (t). Why substituting s for sigma breaks the z interval for small samples, Student's 1908 solution, the t distribution derived from the sampling distribution with every step shown, why the divisor is n - 1, Student's own sleep-drug data worked by hand, and how well the t interval holds up for skewed populations.
tags: statistics, biostatistics, confidence intervals, t distribution, Student, degrees of freedom
topic: confidence-intervals
---

[[confidence-intervals-and-coverage|Confidence Intervals and Coverage]] built the interval

$$\bar{x} \pm z_{1-\alpha/2}\frac{\sigma}{\sqrt{n}}$$

for a population mean $\mu$, and showed that it contains $\mu$ in the stated share of samples. It has one serious practical defect: it needs the population standard deviation $\sigma$, and a study that does not know the population mean rarely knows the population standard deviation either. The obvious repair is to use the sample standard deviation $s$ in its place. This article shows that the repair works for large samples and fails for small ones, follows Student's 1908 solution to the problem, derives the $t$ interval that replaced it, and works it on the data Student himself used: ten patients in a trial of two sleeping drugs.

## Two cases, one form

Both intervals in this article have the form point estimate plus or minus critical value times standard error:

| Case | Interval for $\mu$ | Critical value from |
|---|---|---|
| $\sigma$ known | $\bar{x} \pm z_{1-\alpha/2}\,\dfrac{\sigma}{\sqrt{n}}$ | standard normal |
| $\sigma$ unknown | $\bar{x} \pm t_{n-1,\,1-\alpha/2}\,\dfrac{s}{\sqrt{n}}$ | $t$ distribution, $n - 1$ degrees of freedom |

Here $\bar{x}$ is the sample mean of $n$ observations, $z_{1-\alpha/2}$ is the point with probability $1 - \alpha/2$ below it under the standard normal curve, and $t_{n-1,\,1-\alpha/2}$ is the corresponding point of the $t$ distribution with $n - 1$ degrees of freedom. The sample standard deviation is

$$s = \sqrt{\frac{1}{n-1}\sum_{i=1}^{n}(x_i - \bar{x})^2},$$

and $s/\sqrt{n}$ is the estimated standard error of the mean. Both intervals appear in this form, with $\bar{Y}$ and $N$ for $\bar{x}$ and $n$, in the NIST/SEMATECH *e-Handbook of Statistical Methods* (§7.1.4 for the first, §1.3.5.2 for the second). The rest of the article explains why the second has a different critical value, and why that value depends on $n$.

### When is $\sigma$ known?

Rarely, but not never. Student (1908) described the situation in routine laboratory work: when the same kind of experiment is repeated many times, a long series of results can pin down the standard deviation "once and for all", and that value can then be used for later short series. A modern equivalent is a measuring instrument whose error has been characterized by its manufacturer or by a calibration study. In those cases the variability is a property of the measurement process, established independently of the current sample, and the $z$ interval is appropriate. In most medical studies the variability between patients is part of what is unknown, and it has to be estimated from the same data as the mean.

## What goes wrong when s replaces sigma

Substituting $s$ for $\sigma$ in the $z$ interval gives $\bar{x} \pm 1.96\,s/\sqrt{n}$ at 95%. This was standard practice before 1908, and Student described it in the opening of his paper: the usual method assumed a normal distribution for the mean with standard deviation $s/\sqrt{n}$ and used the normal tables. He also saw the weakness. As the number of experiments decreases, $s$ itself becomes subject to an increasing error, and he complained that "no one has yet told us very clearly where the limit between 'large' and 'small' samples is to be drawn" (Student, 1908).

The size of the problem is easy to measure by simulation. The script `confidence-intervals-for-a-mean.py` draws samples of size $n$ from a standard normal population, 10,000 samples for each of 30 seeds, and records how often $\bar{x} \pm 1.96\,s/\sqrt{n}$ contains the true mean of 0. The table gives the median over the 30 runs.

| $n$ | 3 | 5 | 10 | 20 | 30 | 50 | 100 |
|---|---|---|---|---|---|---|---|
| Coverage of $\bar{x} \pm 1.96\,s/\sqrt{n}$ | 0.810 | 0.879 | 0.920 | 0.935 | 0.941 | 0.945 | 0.948 |

Even with a perfectly normal population, the interval that claims 95% covers 81% of the time with 3 observations, 88% with 5 and 92% with 10. It approaches 95% only as $n$ grows into the dozens.

The reason is visible in the interval's construction. Sometimes $s$ happens to be smaller than $\sigma$, and then the interval is too narrow; sometimes larger, and the interval is too wide. These do not cancel. The coverage of an interval of $\pm c$ true standard errors is $2\Phi(c) - 1$, where $\Phi$ is the standard normal distribution function, and this curve bends: below $c = 1.96$ it falls away quickly, above it it creeps toward 1. A too-narrow interval therefore loses more coverage than an equally too-wide one gains, because there is little probability left to catch. On top of that, $s$ is on average slightly smaller than $\sigma$. On balance coverage falls, and the smaller the sample, the more $s$ varies and the larger the loss. What is needed is a critical value that accounts for the variability of $s$, which means knowing the distribution of the ratio

$$T = \frac{\bar{X} - \mu}{S/\sqrt{n}},$$

where capital letters again mark quantities that are random before the sample is drawn. That was Student's problem.

## The t distribution

### Three facts about normal samples

Suppose $X_1, \dots, X_n$ are independent draws from a normal population with mean $\mu$ and standard deviation $\sigma$. Three facts about the sample mean and the sample variance $S^2$ hold.

**1. The mean is normal.** $\bar{X}$ has a normal distribution with mean $\mu$ and standard deviation $\sigma/\sqrt{n}$, so

$$Z = \frac{\bar{X} - \mu}{\sigma/\sqrt{n}}$$

is standard normal. This is the pivot of the known-$\sigma$ interval, as in [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]].

**2. The scaled variance is chi-squared.** A **chi-squared distribution with $\nu$ degrees of freedom**, written $\chi^2_\nu$, is the distribution of a sum of squares of $\nu$ independent standard normal variables. For a normal sample,

$$V = \frac{(n-1)S^2}{\sigma^2} = \sum_{i=1}^{n}\left(\frac{X_i - \bar{X}}{\sigma}\right)^2$$

has a $\chi^2_{n-1}$ distribution. It is a sum of $n$ squared standardized deviations, but they are not independent: deviations from the sample mean always sum to zero, so once $n - 1$ of them are known the last is determined. One degree of freedom is used up by estimating $\mu$ with $\bar{X}$, and $n - 1$ remain.

**3. The mean and the variance are independent.** For a normal population, and only for a normal population, $\bar{X}$ and $S^2$ are statistically independent: knowing how spread out a sample is tells nothing about where its mean fell. Student derived the distribution of the sample standard deviation of a normal sample in Section I of his paper and showed in Section II that it has no correlation with the sample mean.

Facts 2 and 3 need more machinery to prove than this article uses, and are taken as given here; the rest of the derivation follows from them by algebra.

### Dividing out sigma

The **$t$ distribution with $\nu$ degrees of freedom** is defined as the distribution of

$$T = \frac{Z}{\sqrt{V/\nu}},$$

where $Z$ is standard normal, $V$ is $\chi^2_\nu$, and the two are independent. Facts 1 to 3 supply exactly these ingredients with $\nu = n - 1$. Substituting them,

$$\frac{Z}{\sqrt{V/(n-1)}} = \frac{(\bar{X} - \mu)\big/(\sigma/\sqrt{n})}{\sqrt{S^2/\sigma^2}} = \frac{\bar{X} - \mu}{\sigma/\sqrt{n}} \cdot \frac{\sigma}{S} = \frac{\bar{X} - \mu}{S/\sqrt{n}}.$$

The unknown $\sigma$ cancels. The ratio that replaces $\sigma$ by $S$ therefore has a $t$ distribution with $n - 1$ degrees of freedom, whatever the values of $\mu$ and $\sigma$. That makes it a pivot, a quantity involving the unknown $\mu$ whose distribution is completely known. Its density is

$$f(t) = \frac{\Gamma\!\left(\frac{\nu+1}{2}\right)}{\sqrt{\nu\pi}\;\Gamma\!\left(\frac{\nu}{2}\right)}\left(1 + \frac{t^2}{\nu}\right)^{-(\nu+1)/2},$$

where $\Gamma$ is the gamma function, which extends the factorial to non-integers ($\Gamma(k) = (k-1)!$ for whole numbers $k$). This is the density given in the NIST handbook (§1.3.6.6.4), written there with the beta function, which is equivalent.

{{figure: t-densities.svg | The t densities with 1, 4 and 9 degrees of freedom against the standard normal. All are symmetric about zero and bell-shaped, but the t curves are lower in the middle and heavier in the tails, most of all with few degrees of freedom. With 9 degrees of freedom the difference is already modest.}}

The $t$ curve is symmetric and bell-shaped like the normal, but with heavier tails, and it approaches the normal as the degrees of freedom grow. The heavier tails are the variability of $S$ made visible: a sample whose $S$ happens to be small produces a large ratio. With 9 degrees of freedom, the probability of a value beyond $\pm 1.96$ is 0.082 rather than 0.05, and with 4 degrees of freedom it is 0.122. For $\nu > 2$ the variance of $T$ is $\nu/(\nu - 2)$, for example $9/7 = 1.29$ with 9 degrees of freedom, against 1 for the standard normal.

### Inverting the pivot

The derivation of the interval is now the same as for $z$. Let $t_{n-1,\,1-\alpha/2}$ be the point with probability $1 - \alpha/2$ below it under the $t$ curve with $n - 1$ degrees of freedom. By symmetry,

$$P\left(-t_{n-1,\,1-\alpha/2} \le \frac{\bar{X} - \mu}{S/\sqrt{n}} \le t_{n-1,\,1-\alpha/2}\right) = 1 - \alpha,$$

and rearranging the inequalities exactly as before gives

$$P\left(\bar{X} - t_{n-1,\,1-\alpha/2}\frac{S}{\sqrt{n}} \le \mu \le \bar{X} + t_{n-1,\,1-\alpha/2}\frac{S}{\sqrt{n}}\right) = 1 - \alpha.$$

For a normal population this holds exactly, for every sample size $n \ge 2$. The resulting **$t$ interval** is

$$\bar{x} \pm t_{n-1,\,1-\alpha/2}\frac{s}{\sqrt{n}}.$$

### Critical values

Because the $t$ distribution has heavier tails, its critical values are larger than the normal's, by a lot for small samples and by little for large ones. The values below are computed by the article's script (and agree with scipy to within $2 \times 10^{-11}$, and with the NIST handbook's printed table, §1.3.6.7.2, to its three decimals).

| $n$ | Degrees of freedom | $t_{n-1,\,0.95}$ | $t_{n-1,\,0.975}$ | $t_{n-1,\,0.995}$ |
|---|---|---|---|---|
| 2 | 1 | 6.314 | 12.706 | 63.657 |
| 3 | 2 | 2.920 | 4.303 | 9.925 |
| 5 | 4 | 2.132 | 2.776 | 4.604 |
| 10 | 9 | 1.833 | 2.262 | 3.250 |
| 20 | 19 | 1.729 | 2.093 | 2.861 |
| 30 | 29 | 1.699 | 2.045 | 2.756 |
| 100 | 99 | 1.660 | 1.984 | 2.626 |
| normal | $\infty$ | 1.645 | 1.960 | 2.576 |

The middle column gives the multiplier for a two-sided 95% interval. With two observations it is 12.7, an honest admission of how little two numbers say about spread. By $n = 30$ it is 2.045, about 4% above 1.96, and by $n = 100$ the difference is 1%. The often-quoted rule that the normal can replace $t$ "above 30" is a statement about this convergence, not a threshold where anything changes.

## Why the divisor is n - 1

The sample variance divides by $n - 1$ rather than $n$. The reason is that the sum of squared deviations from the sample mean is systematically smaller than the sum of squared deviations from the true mean, because $\bar{x}$ is by construction the value closest to the data. Adding and subtracting $\mu$ inside each deviation and expanding,

$$\sum_{i=1}^{n}(X_i - \bar{X})^2 = \sum_{i=1}^{n}(X_i - \mu)^2 - n(\bar{X} - \mu)^2.$$

(The cross term is $-2(\bar{X} - \mu)\sum_i (X_i - \mu) = -2n(\bar{X} - \mu)^2$, which combines with the $+n(\bar{X} - \mu)^2$ from the squares.) Taking expectations, each $(X_i - \mu)^2$ has expectation $\sigma^2$, and $(\bar{X} - \mu)^2$ has expectation $\sigma^2/n$, the squared standard error. So

$$E\left[\sum_{i=1}^{n}(X_i - \bar{X})^2\right] = n\sigma^2 - n\cdot\frac{\sigma^2}{n} = (n-1)\sigma^2.$$

Dividing by $n - 1$ therefore gives an estimate of $\sigma^2$ that is right on average, an **unbiased** estimate; dividing by $n$ gives one that is too small on average by the factor $(n-1)/n$. This holds for any population with a finite variance, not only normal ones. The script checks it with samples of 5 from a normal population with $\sigma^2 = 1$: over 30 runs of 10,000 samples, the average of $s^2$ was 0.998 with the divisor $n - 1$ and 0.798 with the divisor $n$, against the theoretical 1 and 0.8.

Student himself used the divisor $n$, which was the custom at the time, and tabulated the distribution of $z = (\bar{x} - \mu)/s$ with that $s$. The modern statistic is a rescaling of his: since $s_{n-1} = s_n\sqrt{n/(n-1)}$,

$$t = \frac{\bar{x} - \mu}{s_{n-1}/\sqrt{n}} = \frac{\bar{x} - \mu}{s_n}\sqrt{n-1} = z\sqrt{n-1}.$$

The two carry the same information, and give the same intervals once the matching table is used.

## Student's sleep data

"Student" was the pen name of William Sealy Gosset, an Oxford chemistry graduate employed by the Guinness brewery, which allowed its staff to publish only under pseudonyms (Trkulja and Hrabač, 2020). His paper's first illustration took data from a table published by Cushny and Peebles, from a within-patient trial of sleeping drugs at Kalamazoo (Senn and Richardson, 1994). Student's table gives, for each of ten patients, the average number of hours of sleep gained with each of two drugs and the difference between them. His citation does not quite match the original: he dated the paper 1904 and named the drugs as the two optical isomers of hyoscyamine hydrobromide, while the paper appeared in 1905 under the title "The action of optical isomers. II. Hyoscines". Senn and Richardson (1994) examine how the data were misquoted by Student and later by Fisher, and discuss the trial itself. This article uses Student's numbers as printed and calls the drugs simply drug 1 and drug 2.

Because the same patients took both drugs, the comparison reduces to one sample: the ten differences, drug 2 minus drug 1. The question is the mean difference $\mu$ in a population of such patients. (Treating paired data this way is the subject of [[paired-samples-t-test|The Paired Samples t-Test]]; the notation $\bar{d}$ and $s_d$ for the mean and standard deviation of the differences follows the course's formula sheets.)

| Patient | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Drug 1 | 0.7 | −1.6 | −0.2 | −1.2 | −0.1 | 3.4 | 3.7 | 0.8 | 0.0 | 2.0 |
| Drug 2 | 1.9 | 0.8 | 1.1 | 0.1 | −0.1 | 4.4 | 5.5 | 1.6 | 4.6 | 3.4 |
| Difference $d_i$ | 1.2 | 2.4 | 1.3 | 1.3 | 0.0 | 1.0 | 1.8 | 0.8 | 4.6 | 1.4 |
| $d_i - \bar{d}$ | −0.38 | 0.82 | −0.28 | −0.28 | −1.58 | −0.58 | 0.22 | −0.78 | 3.02 | −0.18 |

**Step 1, the mean.** The differences sum to 15.8, so $\bar{d} = 15.8/10 = 1.580$ hours.

**Step 2, the standard deviation.** The squared deviations in the last row sum to 13.616, so

$$s_d = \sqrt{\frac{13.616}{9}} = 1.2300 \text{ hours}.$$

**Step 3, the standard error.** $s_d/\sqrt{n} = 1.2300/\sqrt{10} = 0.3890$ hours.

**Step 4, the critical value.** With $n - 1 = 9$ degrees of freedom, $t_{9,\,0.975} = 2.2622$.

**Step 5, the interval.** The margin of error is $2.2622 \times 0.3890 = 0.8799$, and the 95% confidence interval for the mean extra sleep from drug 2 over drug 1 is

$$1.580 \pm 0.880 = [0.700,\ 2.460] \text{ hours}.$$

{{figure: sleep-interval.svg | The ten differences in Student's sleep data (dots; two patients share the value 1.3) and the 95% t interval for their mean, 0.70 to 2.46 hours. Nine patients slept longer on drug 2 and the tenth slept the same, and the interval lies well clear of zero. Patient 9, at 4.6 hours, is the one large difference.}}

The whole interval lies above zero: the data are consistent with drug 2 adding anything from about 0.7 to about 2.5 hours of sleep over drug 1, and not with the drugs being equally effective. At other levels, $t_{9,\,0.95} = 1.8331$ gives the 90% interval $[0.867, 2.293]$, and $t_{9,\,0.995} = 3.2498$ gives the 99% interval $[0.316, 2.844]$, which still excludes zero.

Had the normal critical value been used with $s_d$, the 95% interval would have been $1.580 \pm 1.96 \times 0.3890 = [0.818, 2.342]$, with a margin 13% narrower ($2.2622/1.96 = 1.154$). With ten observations, the simulation above says such an interval covers about 92% of the time, not 95%.

Student's own calculation was posed differently, as the probability that drug 2 is the better soporific. In his notation $z = 1.580/1.1669 = 1.354$, using the standard deviation with divisor $n$, and his table for ten experiments gave a probability of 0.9985, "or the odds are about 666 to one that 2 is the better soporific" (Student, 1908). The modern version of the same number is $t = 1.354 \times \sqrt{9} = 4.062$, and $P(T_9 \le 4.062) = 0.99858$. Reading this as the probability that the drug is better is not how a confidence statement is interpreted today; the same number reappears as a one-sided $p$-value in [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]] and [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]].

## When the population is not normal

The $t$ interval's exact 95% rests on all three facts about normal samples. Student (1908) assumed normality, noting that a small sample gives little information about the shape of the population anyway, and concluded that his curve represented the facts fairly well even when the population was not strictly normal. The simulation can test how fairly. The script repeated the coverage experiment for three populations: the normal population used above, the NHANES blood pressure population of [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]] (skewness 1.04), and a strongly skewed lognormal population (the exponential of a standard normal variable, skewness 6.18).

| $n$ | Normal, $t$ | Normal, 1.96 with $s$ | Blood pressure, $t$ | Blood pressure, 1.96 with $s$ | Lognormal, $t$ | Lognormal, 1.96 with $s$ |
|---|---|---|---|---|---|---|
| 3 | 0.949 | 0.810 | 0.939 | 0.795 | 0.837 | 0.675 |
| 5 | 0.951 | 0.879 | 0.934 | 0.859 | 0.821 | 0.741 |
| 10 | 0.950 | 0.920 | 0.936 | 0.904 | 0.841 | 0.808 |
| 30 | 0.950 | 0.941 | 0.943 | 0.933 | 0.883 | 0.873 |
| 100 | 0.951 | 0.948 | 0.948 | 0.945 | 0.917 | 0.915 |

{{figure: coverage-by-sample-size.svg | Coverage of the nominal 95% interval as the sample size grows, median of 30 runs of 10,000 samples. Solid: the t interval. Dashed: 1.96 times the estimated standard error. For a normal population the t interval is exact at every n. For blood pressure, moderately skewed, it is within two points of 95%. For a strongly skewed lognormal population both intervals fall well short, and even 100 observations do not bring coverage back to 95%.}}

For the normal population the $t$ interval is exact, as the theory says, from $n = 3$ upward. For blood pressure it loses one to two points of coverage at small $n$, roughly what Student's "fairly well" suggests, and much less than the $z$-with-$s$ interval loses. For the lognormal population both intervals fail: 84% coverage at $n = 10$ and still 92% at $n = 100$.

Much of the failure comes from the third fact. For a skewed population, the sample mean and standard deviation are no longer independent. In the script's samples of 10, their correlation was −0.02 for the normal population, 0.55 for blood pressure and 0.88 for the lognormal. With a long right tail, a sample that happens to miss the tail has both a low mean and a small standard deviation, so its interval is too low and too narrow at once. Almost all the misses are on one side: for the lognormal population at $n = 10$, 16.3% of intervals fell entirely below the true mean and 0.1% entirely above. For strongly skewed data, a transformation (often the logarithm, with the interval then describing the geometric mean) or a resampling method such as the [[bootstrap-method|bootstrap]] is usually a better choice, though with very small samples no method can make up for the missing information about the tail; [[significance-testing|Significance Testing]] works a bootstrap interval for a mean difference.

## Choosing between z and t

- Use $z$ when $\sigma$ comes from outside the sample: a known measurement process, or a value established by long experience. It is rare in medical research.
- Use $t$ whenever $\sigma$ is estimated from the same sample. It is exact for a normal population at every sample size, and for large samples it differs negligibly from $z$, so there is no sample size at which switching to $z$ is needed.
- Check the shape of the data before trusting either for a small sample. The $t$ interval tolerates moderate skewness; it does not tolerate strong skewness or outliers, which the nonparametric methods of a later topic, such as [[sign-and-signed-rank-tests|the sign and signed-rank tests]], are designed for.

The same pivot appears wherever a mean is divided by its estimated standard error: the interval for a regression slope in [[simple-linear-regression|Simple Linear Regression]] uses $t$ with $n - 2$ degrees of freedom, because two coefficients are estimated, and the two-sample intervals of [[two-sample-t-test|The Two-Sample t-Test]] use $n_1 + n_2 - 2$.

## In Python

scipy provides the $t$ quantiles and, through its one-sample test, the interval itself.

```python
import numpy as np
from scipy import stats

d = np.array([1.2, 2.4, 1.3, 1.3, 0.0, 1.0, 1.8, 0.8, 4.6, 1.4])
n, dbar, s = len(d), d.mean(), d.std(ddof=1)   # ddof=1: divisor n - 1
se = s / np.sqrt(n)
t = stats.t.ppf(0.975, df=n - 1)
print(round(dbar, 3), round(s, 4), round(t, 4))   # 1.58 1.23 2.2622
print(dbar - t * se, dbar + t * se)              # about 0.700 and 2.460

res = stats.ttest_1samp(d, popmean=0)
print(res.confidence_interval(0.95))             # the same interval
```

NumPy's `std` divides by $n$ unless told otherwise; `ddof=1` gives the sample standard deviation. Every number in this article is computed by `tools/experiments/applied-statistics/confidence-intervals-for-a-mean.py` in the site's repository, which implements the $t$ distribution directly and is checked against scipy 1.17.1.

## References

- Cushny, A. R., and Peebles, A. R. (1905). The action of optical isomers. II. Hyoscines. *The Journal of Physiology*, 32(5–6), 501–510.
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §1.3.5.2 (Confidence limits for the mean), §1.3.6.6.4 (t distribution), §1.3.6.7.2 (Critical values of the Student's t distribution) and §7.1.4 (What are confidence intervals?). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Senn, S., and Richardson, W. (1994). The first t-test. *Statistics in Medicine*, 13(8), 785–803.
- Student (1908). The probable error of a mean. *Biometrika*, 6(1), 1–25.
- Trkulja, V., and Hrabač, P. (2020). The role of t test in beer brewing. *Croatian Medical Journal*, 61(1), 69–72.
