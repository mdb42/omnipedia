---
title: Confidence Intervals and Coverage
summary: What a confidence interval for a mean is and what its confidence level promises. The interval derived from the sampling distribution of the mean, a population of 5,247 adults' blood pressures from NHANES used to draw 100 intervals and then 300,000, coverage at three confidence levels, why the 95% describes the method rather than any one interval, the price of higher confidence, and what happens to coverage when the sample is not random.
tags: statistics, biostatistics, confidence intervals, coverage, sampling distribution, NHANES
topic: confidence-intervals
---

A health department wants to know the average systolic blood pressure of the adults it serves. Measuring everyone is out of the question, so it measures a random sample of 25 and finds a mean of 128.9 mm Hg. That number is the department's best single guess, but it is almost certainly not the true average: another 25 adults would have given a different mean. A useful report says how far off the guess might be. The standard way to say it is a **confidence interval**, a range computed from the sample, such as 121.0 to 136.8 mm Hg, together with a **confidence level**, such as 95%, that describes how reliable the method of computing such ranges is.

This article derives the interval for a population mean in the simplest case, where the population standard deviation is known, and then checks what the 95% means by drawing hundreds of thousands of samples from a population whose true mean is known. The realistic case, where the standard deviation must be estimated from the same sample, needs Student's $t$ distribution and is the subject of [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]]. One-sided intervals and the choice of sample size are in [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]].

## A population we can see

To check a method of estimation, we need a case where the answer is known. The National Health and Nutrition Examination Survey (NHANES) measures the blood pressure of a sample of US residents in a mobile examination center: three consecutive readings after five minutes of seated rest, with a fourth attempt if one is interrupted (National Center for Health Statistics, 2020). In the 2017 to 2018 cycle, 5,247 adults aged 18 and over had at least one of the three systolic readings. Averaging each adult's available readings among those three gives one value per person, and this article treats those 5,247 values as a complete **population**. That is a teaching device: NHANES is itself a sample, designed so that estimates for the whole country use sampling weights, and nothing here is an estimate of national blood pressure. What matters is that this population is real, it is not a textbook bell curve, and its mean is known exactly.

| Population summary | Value |
|---|---|
| Size $N$ | 5,247 adults |
| Mean $\mu$ | 126.36 mm Hg |
| Standard deviation $\sigma$ | 20.12 mm Hg |
| Median | 123.3 mm Hg |
| Range | 72.7 to 238.0 mm Hg |
| Skewness | 1.04 |

The distribution is skewed to the right: most adults are between 100 and 150, and a long tail of high values pulls the mean above the median ([[measures-of-center-and-spread|Measures of Center and Spread]] describes this population's shape in detail). A study would sample from this population without knowing $\mu$; here we sample from it knowing $\mu$, to see how often the method's answer is right.

## How far a sample mean wanders

Draw $n = 25$ adults at random and average their blood pressures. Call the result $\bar{X}$, with a capital letter because before the sample is drawn it is a random quantity; the value from one particular sample is written $\bar{x}$. The behavior of $\bar{X}$ over repeated samples is its **sampling distribution**, the subject of [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]]. Three facts about it are all this article needs. If the $n$ observations are drawn independently from a population with mean $\mu$ and standard deviation $\sigma$, then

1. the sampling distribution is centered at the population mean: $E(\bar{X}) = \mu$;
2. its standard deviation, called the **standard error** of the mean, is $\sigma/\sqrt{n}$;
3. for large enough $n$ it is approximately normal, whatever the shape of the population (the [[central-limit-theorem|central limit theorem]]); for a normal population it is exactly normal for every $n$.

For samples of 25 from the blood pressure population, the standard error is $20.12/\sqrt{25} = 4.025$ mm Hg, five times smaller than the spread of individuals. The figure shows this directly. The script drew 10,000 samples of 25 (with replacement, so the draws are independent) and recorded each mean. The means averaged 126.31 mm Hg and had a standard deviation of 4.009, against the theoretical 126.36 and 4.025, and their histogram is close to symmetric even though the population is not.

{{figure: sampling-distribution.svg | Top: systolic blood pressure of the 5,247 NHANES adults, skewed to the right with a standard deviation of 20.1 mm Hg. Bottom: the means of 10,000 random samples of 25 from the same population, on the same axis. They cluster around the population mean with a standard deviation of 4.0 mm Hg, and their distribution is nearly symmetric.}}

## From a probability statement to an interval

Standardizing the sample mean gives a quantity whose distribution does not depend on $\mu$ or $\sigma$:

$$Z = \frac{\bar{X} - \mu}{\sigma/\sqrt{n}} \sim N(0, 1)\ \text{(exactly or approximately)}.$$

Write $z_{1-\alpha/2}$ for the point that has probability $1 - \alpha/2$ below it under the standard normal curve. Then the middle of the curve between $-z_{1-\alpha/2}$ and $z_{1-\alpha/2}$ holds probability $1 - \alpha$, and $\alpha/2$ lies in each tail. For $1 - \alpha = 0.95$, $\alpha = 0.05$ and $z_{0.975} = 1.960$. So, before the sample is drawn,

$$P\left(-z_{1-\alpha/2} \le \frac{\bar{X} - \mu}{\sigma/\sqrt{n}} \le z_{1-\alpha/2}\right) = 1 - \alpha.$$

The event inside the parentheses can be rewritten without changing it. Multiplying through by $\sigma/\sqrt{n}$, which is positive, gives $-z_{1-\alpha/2}\,\sigma/\sqrt{n} \le \bar{X} - \mu \le z_{1-\alpha/2}\,\sigma/\sqrt{n}$. Subtracting $\bar{X}$ and multiplying by $-1$, which reverses both inequalities, gives

$$P\left(\bar{X} - z_{1-\alpha/2}\frac{\sigma}{\sqrt{n}} \le \mu \le \bar{X} + z_{1-\alpha/2}\frac{\sigma}{\sqrt{n}}\right) = 1 - \alpha.$$

This is the same event, so it has the same probability. Read carefully, it says something about the endpoints, not about $\mu$. The population mean is a fixed number. The endpoints are random, because they are built from $\bar{X}$. The statement is that the random interval

$$\left[\bar{X} - z_{1-\alpha/2}\frac{\sigma}{\sqrt{n}},\ \ \bar{X} + z_{1-\alpha/2}\frac{\sigma}{\sqrt{n}}\right]$$

will land on $\mu$ with probability $1 - \alpha$. Once a sample has been drawn and $\bar{x}$ substituted, the result is the **$100(1-\alpha)\%$ confidence interval** for $\mu$:

$$\bar{x} \pm z_{1-\alpha/2}\frac{\sigma}{\sqrt{n}}.$$

This is the interval given for a normal population with known standard deviation in the NIST/SEMATECH *e-Handbook of Statistical Methods* (§7.1.4), which writes $\bar{Y}$ and $N$ for the sample mean and sample size. Its parts have names. The **point estimate** is $\bar{x}$. The **margin of error** is $z_{1-\alpha/2}\,\sigma/\sqrt{n}$, the critical value times the standard error. The interval is point estimate plus or minus margin of error, a form that recurs for almost every interval in this course.

The trick of the derivation is worth naming because it is used again and again. The quantity $Z$ involves the unknown $\mu$ but has a known distribution; such a quantity is called a **pivot**. A probability statement about the pivot is inverted into a statement about the parameter. [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] uses the same inversion with a different pivot when $\sigma$ is unknown.

### One sample, three levels

The script's first sample of 25 adults (seed 1) has mean $\bar{x} = 128.88$ mm Hg. With $\sigma = 20.12$ treated as known, the standard error is 4.025, and the three common confidence levels give:

| Level $1 - \alpha$ | $z_{1-\alpha/2}$ | Margin of error | Interval (mm Hg) | Width |
|---|---|---|---|---|
| 90% | 1.645 | 6.62 | [122.26, 135.50] | 13.24 |
| 95% | 1.960 | 7.89 | [120.99, 136.77] | 15.78 |
| 99% | 2.576 | 10.37 | [118.51, 139.25] | 20.74 |

All three contain the true mean of 126.36. A real study would not know that, which is why the next sections ask how often the method succeeds.

## What 95% promises: a hundred intervals

The 95% is a property of the procedure. If many samples are drawn and an interval computed from each, about 95% of the intervals will contain $\mu$. The NIST handbook (§1.3.5.2) states it this way and adds the warning that matters: a particular computed interval either contains the true mean or does not, and the confidence level belongs to the method of calculation.

The figure makes the long-run statement visible. It shows the 95% intervals from the first 100 of the script's 10,000 samples of 25. Every interval has the same width, 15.78 mm Hg, because $\sigma$ is known; they differ only in where they are centered.

{{figure: hundred-intervals.svg | 95% confidence intervals from 100 random samples of 25 adults, each centered on its own sample mean (dot). The horizontal line is the true population mean, 126.4 mm Hg. Nine intervals, drawn thicker in orange, miss it: five lie entirely above, four entirely below. Each sample's analyst would have had no way to tell whether theirs was one of the nine.}}

Nine of the 100 intervals miss, rather than the five a 95% level suggests. That is not a failure of the method. The number of misses among 100 independent intervals is itself random, a binomial count with mean 5 and standard deviation 2.18 when the true miss rate is 5%, and nine or more misses happens with probability 0.063. One hundred intervals are enough to show the idea and too few to measure the rate.

## Measuring coverage

The proportion of intervals that contain the true value, over all possible samples, is the method's **coverage probability**. When the assumptions behind the derivation hold, coverage equals the confidence level; whether it does in a given situation is a question that simulation can answer. The script draws 10,000 samples for each of 30 random seeds, computes the interval from each, and records the share that contain $\mu = 126.36$. The table reports the median of the 30 shares and their interquartile range (IQR), the middle half of the 30 results.

| $n$ | Confidence level | Coverage, median of 30 runs | IQR |
|---|---|---|---|
| 25 | 90% | 0.9013 | 0.8986 to 0.9029 |
| 25 | 95% | 0.9510 | 0.9496 to 0.9518 |
| 25 | 99% | 0.9891 | 0.9886 to 0.9900 |
| 5 | 95% | 0.9524 | 0.9514 to 0.9536 |
| 100 | 95% | 0.9498 | 0.9485 to 0.9512 |

The intervals do what they claim, to within the simulation's own noise of about half a percentage point. Two details are worth noticing. The 99% interval covers slightly less often than promised, 98.9%: the population's long right tail leaves the sampling distribution of a mean of 25 slightly skewed and slightly heavier in its tails than a normal curve, and the far tails, which a 99% interval relies on, are where that small departure shows. And even samples of 5 achieve 95% coverage here. With $\sigma$ known, only the shape of the sampling distribution of $\bar{X}$ matters, and for this moderately skewed population five observations already make it nearly normal. The case where $\sigma$ is not known is different, and less forgiving, as [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] shows.

## Reading an interval correctly

Because the probability attaches to the procedure, some natural-sounding statements about a computed interval are wrong. Greenland and colleagues (2016) list common misinterpretations of statistical results, and several concern confidence intervals.

- **"There is a 95% probability that $\mu$ lies between 120.99 and 136.77."** Once the numbers are computed, nothing in this statement is random under the model: either 126.36 lies between them or it does not (it does). The 95% is the frequency with which intervals computed this way would contain the true value over very many studies, provided the assumptions used to compute them are correct (Greenland et al., 2016, misinterpretation 19). An interval that does carry a probability for the parameter needs additional assumptions, a prior distribution, and is a Bayesian credible interval, a different object.
- **"95% of future samples will have means inside this interval."** The interval is built to catch the population mean, not other sample means. A second study's mean wanders around $\mu$ independently of the first, so the two means differ by a quantity with standard error $\sqrt{2}\,\sigma/\sqrt{n}$, and the chance that the second falls within $1.96\,\sigma/\sqrt{n}$ of the first is $2\Phi(1.96/\sqrt{2}) - 1 = 0.834$, where $\Phi$ is the standard normal distribution function. Greenland et al. (2016, misinterpretation 22) give the same 83% figure. The script's simulation agrees: in 30 runs of 10,000 pairs of samples, the median share was 0.835.
- **"Values outside the interval have been ruled out."** The interval summarizes which values of $\mu$ are reasonably consistent with the data under the model. Calling a value outside it incompatible with the data depends on the assumptions behind the interval as well as on the data, and on a 95% cut-off that is arbitrary (Greenland et al., 2016, misinterpretation 20). A value just outside the interval is only slightly less consistent with the data than one just inside.

A useful way to hold all of this together is to say that we have 95% confidence in the procedure, and that the computed interval is the procedure's answer for this sample. The confidence describes the track record, not the case.

## The price of confidence

The table of three levels shows the trade. The interval is $\bar{x} \pm z_{1-\alpha/2}\,\sigma/\sqrt{n}$, and its width, $2z_{1-\alpha/2}\,\sigma/\sqrt{n}$, depends on three things:

- **The confidence level**, through $z_{1-\alpha/2}$. Moving from 90% to 99% raises the critical value from 1.645 to 2.576 and the width from 13.24 to 20.74 mm Hg. A 100% interval would have to be infinitely wide, which is to say useless; the confidence level is the price paid in width for reliability.
- **The spread of the population**, $\sigma$. More variable populations give wider intervals, and nothing about the analysis can change that.
- **The sample size**, through $\sqrt{n}$. Quadrupling the sample halves the width. This is the one factor a study controls, and choosing $n$ to reach a target width is the subject of [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]].

The choice of 95% is a convention, not a law. The NIST handbook (§1.3.5.2) notes that the choice is somewhat arbitrary and that 90%, 95% and 99% are the levels most used, with 95% the most common.

## What coverage depends on

The derivation used three assumptions: the observations are a random sample, they are independent of one another, and $\bar{X}$ has a normal sampling distribution with the stated $\sigma$. The simulation honored all three, which is why coverage came out at the nominal level. Of the three, the first is the one no formula can repair.

Suppose the department's sample came not from all adults but from a clinic whose patients are all 60 or older. In the NHANES population, the 1,923 adults aged 60 and over have a mean systolic pressure of 136.85 mm Hg, about 10.5 mm Hg above the all-adult mean of 126.36. The script repeated the coverage experiment drawing every sample of 25 from this older group and asking whether the 95% interval contained the all-adult mean. The median coverage over 30 runs was 0.274. The intervals are just as narrow as before and look just as authoritative, but nearly three quarters of them miss, because they are centered on the wrong population. The margin of error describes random sampling error only. It says nothing about bias from who was sampled, which has to be prevented by the design of the study.

Independence matters too. When observations are correlated, as with repeated measurements on the same person or patients clustered within hospitals, the standard error $\sigma/\sqrt{n}$ understates the real uncertainty and the interval is too narrow. [[linear-regression-assumptions|Linear Regression Assumptions]] shows the same failure for the interval around a regression slope, where correlated errors cut coverage roughly in half. The third assumption, normality of $\bar{X}$, is the most forgiving of the three for a mean, as the samples of 5 above showed, though it becomes important once $\sigma$ must be estimated.

## A short history

Results were long reported as an estimate plus or minus a multiple of its "probable error", the half-width of a 50% interval for a normal distribution; Student's 1908 paper, which introduced the $t$ distribution, is titled "The probable error of a mean" and still states its results in multiples of the probable error. Confidence intervals in the modern sense were proposed by Jerzy Neyman (1937) for the property this article has checked by simulation: computed repeatedly in valid applications, 95% intervals contain the true value 95% of the time on average (Greenland et al., 2016). Their competitor, the Bayesian interval that does give a probability for the parameter, requires a prior distribution; much of the confusion that Greenland et al. (2016) catalogue comes from reading one kind of interval as if it were the other.

## In Python

The interval needs only the normal quantile, available in the standard library.

```python
from statistics import NormalDist
import math

xbar, sigma, n = 128.88, 20.12, 25
for level in (0.90, 0.95, 0.99):
    z = NormalDist().inv_cdf(1 - (1 - level) / 2)
    margin = z * sigma / math.sqrt(n)
    print(level, round(z, 4), round(xbar - margin, 2), round(xbar + margin, 2))
# 0.9  1.6449 122.26 135.5
# 0.95 1.96   120.99 136.77
# 0.99 2.5758 118.51 139.25
```

Every number in this article, including the coverage simulations, is computed by `tools/experiments/applied-statistics/confidence-intervals-and-coverage.py` in the site's repository, which downloads the two NHANES files it uses from the CDC and checks their checksums.

## References

- Greenland, S., Senn, S. J., Rothman, K. J., Carlin, J. B., Poole, C., Goodman, S. N., and Altman, D. G. (2016). Statistical tests, P values, confidence intervals, and power: a guide to misinterpretations. *European Journal of Epidemiology*, 31(4), 337–350.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographic Variables and Sample Weights (DEMO_J) and Blood Pressure (BPX_J) data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Neyman, J. (1937). Outline of a theory of statistical estimation based on the classical theory of probability. *Philosophical Transactions of the Royal Society of London, Series A*, 236(767), 333–380.
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §1.3.5.2 (Confidence limits for the mean) and §7.1.4 (What are confidence intervals?). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Student (1908). The probable error of a mean. *Biometrika*, 6(1), 1–25.
