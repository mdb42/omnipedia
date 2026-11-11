---
title: The Normal Approximation to the Binomial
summary: How a sample proportion behaves from sample to sample. The binomial count and the sample proportion as sums of yes-or-no observations, their mean and standard error derived, the normal approximation and the continuity correction, checked against exact binomial and hypergeometric probabilities for samples of young adults from NHANES with hypertension as the outcome; why skewness, and so the product np, decides when the approximation can be trusted.
tags: statistics, biostatistics, binomial distribution, normal approximation, sample proportion, continuity correction, sampling distribution, NHANES, hypertension
topic: inference-on-proportions
---

Of the 1,698 adults aged 18 to 39 who had their blood pressure measured in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018, 389 had hypertension: a share of $389/1698 = 0.2291$. A study that could examine only 50 of them would see some number of hypertensive participants, perhaps 9, perhaps 14, and would report the share it saw as its estimate. How far that estimate can stray from 0.2291, and with what probability, is the question this article answers. Every interval and test for a proportion in the rest of the unit rests on the answer.

The answer comes in two forms. The exact form is the binomial distribution, which gives the probability of every possible count. The approximate form is a normal distribution with the right mean and standard deviation, which turns the questions into the same $z$ calculations used for means. The article derives both, checks the approximation against the exact probabilities, and shows that the shape of the binomial, measured by its skewness, decides when the approximation can be trusted.

## Hypertension as a yes-or-no outcome

The data are the nonpregnant adults examined in NHANES 2017 to 2018 who had at least one systolic and one diastolic reading: 5,196 people. Each person's systolic and diastolic pressures are the means of up to three readings (variables BPXSY1 to BPXSY3 and BPXDI1 to BPXDI3 in the file BPX_J; a diastolic reading of 0, recorded when the sounds persist to zero, is treated as missing). A person has **hypertension** if the mean systolic pressure is at least 130 mm Hg, or the mean diastolic pressure is at least 80 mm Hg, or the person reports currently taking medicine prescribed for high blood pressure (variable BPQ050A in the questionnaire file BPQ_J). This is the definition the National Center for Health Statistics used for the same survey years, following the 2017 American College of Cardiology and American Heart Association guideline (Ostchega et al., 2020). Sex (RIAGENDR), age in years (RIDAGEYR) and pregnancy status (RIDEXPRG) come from the demographics file DEMO_J.

| Group | Adults | With hypertension | Proportion |
|---|---|---|---|
| All | 5,196 | 2,849 | 0.5483 |
| Men | 2,547 | 1,492 | 0.5858 |
| Women | 2,649 | 1,357 | 0.5123 |
| Aged 18 to 39 | 1,698 | 389 | 0.2291 |
| Aged 40 to 59 | 1,575 | 920 | 0.5841 |
| Aged 60 and over | 1,923 | 1,540 | 0.8008 |
| Men aged 18 to 39 | 824 | 261 | 0.3167 |
| Women aged 18 to 39 | 874 | 128 | 0.1465 |

As in the earlier units, these adults are treated as a finite population to draw samples from, a population whose true proportions are known, so that every method can be checked against the truth. That is a teaching device. NHANES is a complex survey that oversamples some groups, and national estimates need its sampling weights; the published weighted prevalence for ages 18 to 39 is 22.4% (Ostchega et al., 2020), close to the unweighted 0.2291 here, while for all adults the unweighted share, 0.5483, is well above the published crude 48.2%, because older adults are oversampled.

## The count and the proportion

Draw one adult at random from the 1,698 and record $Y = 1$ if the person has hypertension and $Y = 0$ if not. This is a **Bernoulli variable** with success probability $p = 0.2291$. Its mean and variance follow from the definitions in two lines:

$$E[Y] = 1 \cdot p + 0 \cdot (1 - p) = p,$$

$$\operatorname{Var}(Y) = E[Y^2] - (E[Y])^2 = p - p^2 = p(1 - p),$$

using $Y^2 = Y$ for a variable that is 0 or 1. The standard deviation of a single yes-or-no observation is therefore $\sqrt{p(1-p)} = \sqrt{0.2291 \times 0.7709} = 0.4202$. Unlike a measurement such as blood pressure, a binary outcome has no separate spread parameter: once $p$ is known, so is the variance.

A sample of $n$ adults gives $n$ such observations $Y_1, \ldots, Y_n$. Their sum $X = Y_1 + \cdots + Y_n$ is the number with hypertension, and the **sample proportion** is

$$\hat{p} = \frac{X}{n} = \frac{1}{n}\sum_{i=1}^n Y_i,$$

the notation of the course's formula sheet. The sample proportion is a sample mean, the mean of zeros and ones. Everything known about sample means therefore applies to it, and the topic is a special case of [[sampling-distribution-of-the-mean|the sampling distribution of the mean]].

If the observations are independent with the same $p$, which holds exactly for sampling with replacement and very nearly for a small sample from a large population, then $X$ has the **binomial distribution** with parameters $n$ and $p$,

$$P(X = x) = \binom{n}{x} p^x (1 - p)^{n - x}, \qquad x = 0, 1, \ldots, n,$$

developed in [[binomial-distribution|The Binomial Distribution]]. Its mean and variance follow from the Bernoulli ones, since means add and variances of independent variables add:

$$E[X] = np, \qquad \operatorname{Var}(X) = np(1 - p).$$

Dividing $X$ by the constant $n$ divides the mean by $n$ and the variance by $n^2$:

$$E[\hat{p}] = p, \qquad \operatorname{Var}(\hat{p}) = \frac{p(1 - p)}{n}, \qquad \operatorname{SE}(\hat{p}) = \sqrt{\frac{p(1 - p)}{n}}.$$

So $\hat{p}$ is unbiased for $p$, and its **standard error** shrinks like $1/\sqrt{n}$. For samples of 50 young adults, $\operatorname{SE}(\hat{p}) = \sqrt{0.2291 \times 0.7709/50} = 0.0594$: a typical sample proportion lands about six percentage points from the truth.

Two features of the standard error matter later. It depends on the unknown $p$, which is what makes intervals for a proportion less simple than they first appear ([[confidence-intervals-for-a-proportion|Confidence Intervals for a Proportion]]). And it is largest at $p = 0.5$, where $p(1-p) = 0.25$, and shrinks toward zero as $p$ approaches 0 or 1; this is the reason $p = 0.5$ is the cautious planning value when a sample size has to be chosen without knowing $p$ ([[tests-and-sample-size-for-a-proportion|Tests and Sample Size for a Proportion]]).

### Sampling without replacement

A real sample of 50 from 1,698 people is drawn without replacement, so the observations are not quite independent: each hypertensive person drawn leaves slightly fewer for the rest of the sample. The count then has the **hypergeometric distribution**, with the same mean $np$ and a variance smaller by the factor $(N - n)/(N - 1)$, where $N$ is the population size. The square root of this factor, the **finite population correction**, is $\sqrt{1648/1697} = 0.9855$ here, which turns the standard error of 0.05943 into 0.05857.

The script drew 10,000 samples of 50 without replacement for each of 30 random seeds. The mean of the 10,000 sample proportions had median 0.22925 across the seeds (interquartile range 0.22894 to 0.22951), matching $p = 0.2291$, and their standard deviation had median 0.05851 (0.05822 to 0.05868), matching the corrected standard error. The correction is under 1.5% here and is ignored in what follows, as it usually is when the sample is a small fraction of the population; it matters when the fraction is large, and the [[tests-and-sample-size-for-a-proportion|tests article]] meets a case where it does.

## The normal approximation

The sample proportion is a mean of $n$ independent observations with mean $p$ and variance $p(1-p)$. By [[central-limit-theorem|the central limit theorem]], its distribution approaches a normal one as $n$ grows:

$$\hat{p} \approx N\!\left(p,\ \sqrt{\frac{p(1-p)}{n}}\right), \qquad Z = \frac{\hat{p} - p}{\sqrt{p(1-p)/n}} \approx N(0, 1),$$

in the formula sheet's notation, where the second argument of $N$ is the standard deviation. Equivalently, the count $X$ is approximately normal with mean $\mu = np$ and standard deviation $\sigma = \sqrt{np(1-p)}$. This special case of the central limit theorem, for sums of Bernoulli variables, is often called the de Moivre–Laplace theorem, after Abraham de Moivre and Pierre-Simon Laplace, who worked it out long before the general theorem.

The figure shows the binomial probabilities for samples of 10, 30 and 100 young adults with the approximating normal curve laid over them.

{{figure: binomial-and-normal.svg | Binomial probabilities (bars) for the number of hypertensive adults in samples of 10, 30 and 100 from a population with p = 0.229, with the normal curve of the same mean and standard deviation. At n = 10 (np = 2.3) the bars pile up against zero and trail off to the right, and the curve spills below zero where no count can be. At n = 30 the asymmetry is milder, and at n = 100 (np = 22.9) bars and curve nearly coincide.}}

## The continuity correction

The binomial puts its probability on whole numbers; the normal spreads it over the line. To use one for the other, each whole number $x$ is identified with the interval from $x - 0.5$ to $x + 0.5$, the stretch of the line the bar at $x$ covers. A probability for $X \le x$ is then the normal area up to $x + 0.5$, and a probability for $X \ge x$ is the area above $x - 0.5$:

$$P(X \le x) \approx \Phi\!\left(\frac{x + 0.5 - np}{\sqrt{np(1-p)}}\right), \qquad P(X \ge x) \approx 1 - \Phi\!\left(\frac{x - 0.5 - np}{\sqrt{np(1-p)}}\right),$$

where $\Phi$ is the standard normal distribution function. The first is the formula sheet's "$z$-score with continuity," $Z = (x + 0.5 - \mu)/\sigma$. Without the half unit, the approximation to $P(X \le x)$ leaves out half of the bar at $x$, and the approximation to $P(X = x)$, a single point under a continuous curve, is zero.

### A worked case

For samples of 50 young adults, $\mu = 50 \times 0.2291 = 11.455$ and $\sigma = \sqrt{50 \times 0.2291 \times 0.7709} = 2.972$. The probability of seeing 8 or fewer hypertensive adults is approximated by

$$z = \frac{8.5 - 11.455}{2.972} = -0.994, \qquad \Phi(-0.994) = 0.1600.$$

The table compares this and three other probabilities with the exact binomial value, with the normal approximation without the correction, and with the exact hypergeometric value for drawing 50 of the 1,698 without replacement.

| Event | Exact binomial | Normal, no correction | Normal, with correction | Hypergeometric |
|---|---|---|---|---|
| $X \le 8$ | 0.1599 | 0.1225 | 0.1600 | 0.1560 |
| $X \ge 16$ | 0.0900 | 0.0631 | 0.0867 | 0.0868 |
| $9 \le X \le 14$ | 0.6874 | 0.5998 | 0.6872 | 0.6947 |
| $X = 11$ | 0.1335 | 0 | 0.1321 | 0.1354 |

With the correction, the normal approximation is within 0.0033 of the binomial in every row; without it, the errors are up to 0.09 for the three ranges and 0.13 for the single count. The correction is not a refinement for purists: at this sample size it is most of the accuracy. The last column shows that the binomial itself is an approximation to sampling without replacement, here a slightly worse one than the corrected normal is to the binomial.

## When the approximation can be trusted

The approximation fails in a characteristic way. A binomial distribution with $p < 0.5$ is skewed to the right: it cannot go below zero, and its mean $np$ sits close to that wall when $np$ is small. A normal curve is symmetric and cannot follow. The **skewness** of $X$, its third central moment divided by $\sigma^3$, measures the asymmetry. For one Bernoulli variable, the third central moment is

$$E[(Y - p)^3] = p(1-p)^3 + (1-p)(-p)^3 = p(1-p)\left[(1-p)^2 - p^2\right] = p(1-p)(1-2p),$$

and third central moments of independent variables add, as variances do, so for the sum it is $np(1-p)(1-2p)$. Dividing by $\sigma^3 = [np(1-p)]^{3/2}$,

$$\text{skewness of } X = \frac{1 - 2p}{\sqrt{np(1-p)}}.$$

It is zero at $p = 0.5$ for every $n$, it shrinks like $1/\sqrt{n}$, and for a given $n$ it grows as $p$ moves toward 0 or 1. For the young adults it is 0.408 at $n = 10$, 0.235 at $n = 30$ and 0.129 at $n = 100$: the panels of the figure above.

The formula sheet's rule is to use the normal approximation when both $np \ge 5$ and $n(1-p) \ge 5$, and otherwise to use exact binomial probabilities; some texts require 10 rather than 5. The rule is a way of keeping the skewness small, since $np \ge 5$ with $p$ small means a skewness of at most about $1/\sqrt{5} = 0.45$. To see what it buys, the script computed, for each $n$, the largest error of the continuity-corrected approximation to $P(X \le x)$ over all $x$.

{{figure: approximation-error.svg | The largest error of the continuity-corrected normal approximation to the binomial distribution function, plotted against np, for three values of p. At the same np, the error is far larger for p = 0.05 than for p = 0.5, where the binomial is symmetric. The dotted line marks np = 5, the formula sheet's threshold. Errors fall slowly, roughly like one over the square root of n, and wobble because of the lattice of whole numbers.}}

| $p$ | $n$ | $np$ | Skewness | Largest error, with correction | Without correction |
|---|---|---|---|---|---|
| 0.5 | 10 | 5.0 | 0 | 0.0027 | 0.1230 |
| 0.2291 | 22 | 5.0 | 0.275 | 0.0175 | 0.1170 |
| 0.05 | 100 | 5.0 | 0.413 | 0.0267 | 0.1160 |
| 0.2291 | 100 | 22.9 | 0.129 | 0.0086 | 0.0556 |
| 0.05 | 200 | 10.0 | 0.292 | 0.0191 | 0.0831 |

At the threshold $np = 5$, the error of a probability computed from the normal curve is about 0.003 for a symmetric binomial, about 0.02 for $p = 0.23$, and about 0.03 for $p = 0.05$. Whether that is acceptable depends on the probability being computed: an error of 0.02 is small beside a probability of 0.5 and large beside a tail probability of 0.025. For $p = 0.2291$ the largest error stays below 0.01 only from $n = 74$ on ($np = 17$), and for $p = 0.05$ it is still above 0.01 at $n = 400$.

The tails are where it matters most, because confidence intervals and tests use them. For $p = 0.05$ and $n = 100$ ($np = 5$, at the threshold), the normal approximation says that $\hat{p}$ falls more than 1.96 standard errors from $p$ with probability 0.025 on each side. The exact probabilities are 0.0059 below and 0.0282 above, 0.0341 in all. The total is off by a third, and the split between the two sides is lopsided by a factor of almost five, because the left tail is cut off by the wall at zero. At $n = 400$ the two tails are 0.0190 and 0.0307, still unequal. Any method that assumes symmetric normal tails for $\hat{p}$ inherits this, which is the first of the two reasons, along with the lattice of whole numbers, that the textbook interval for a proportion behaves badly ([[confidence-intervals-for-a-proportion|Confidence Intervals for a Proportion]]).

Two further cautions about the rule. It is stated in terms of $p$, which in practice is unknown; checking it with $\hat{p}$ in place of $p$ is common but does not guarantee what the rule intends, a point Brown, Cai and DasGupta (2001, §2.3) make about the conditions attached to the textbook interval. And when $p$ is very small and $n$ large, so that $np$ is moderate but $p$ itself is tiny, the binomial is better approximated by the Poisson distribution with mean $np$, the subject of [[poisson-distribution|The Poisson Distribution]].

## Exact probabilities need no approximation

The normal approximation was indispensable when binomial probabilities had to be added by hand. Software computes them exactly for any $n$, and the formula sheet lists the exact form beside the approximation:

$$P(X \le x) = \sum_{k=0}^{x} \binom{n}{k} p^k (1 - p)^{n-k}.$$

The approximation keeps two roles. It explains the behavior of $\hat{p}$: its center, its spread, and how both depend on $n$ and $p$. And it gives closed-form intervals, tests and sample sizes that can be computed and reasoned about directly, as the rest of the unit shows. Where an exact calculation is available and the sample is small, the exact calculation should be used, and the [[tests-and-sample-size-for-a-proportion|tests article]] shows that even the exact methods have a cost of their own.

## Summary

| Quantity | Formula |
|---|---|
| Sample proportion | $\hat{p} = x/n$ |
| Mean and standard error of $\hat{p}$ | $E[\hat{p}] = p$, $\operatorname{SE}(\hat{p}) = \sqrt{p(1-p)/n}$ |
| Mean and standard deviation of $X$ | $\mu = np$, $\sigma = \sqrt{np(1-p)}$ |
| Normal approximation | $Z = (\hat{p} - p)/\sqrt{p(1-p)/n} \approx N(0, 1)$ |
| Continuity correction | $P(X \le x) \approx \Phi((x + 0.5 - \mu)/\sigma)$; $P(X \ge x) \approx 1 - \Phi((x - 0.5 - \mu)/\sigma)$ |
| Skewness of $X$ | $(1 - 2p)/\sqrt{np(1-p)}$ |
| Rule of thumb | $np \ge 5$ and $n(1-p) \ge 5$; otherwise exact binomial probabilities |
| Sampling without replacement | multiply the standard error by $\sqrt{(N - n)/(N - 1)}$ |

## In Python

```python
from math import sqrt
from scipy import stats

n, p = 50, 0.2291
mu, sigma = n * p, sqrt(n * p * (1 - p))
print(stats.binom.cdf(8, n, p))              # exact: about 0.1599
print(stats.norm.cdf((8 + 0.5 - mu) / sigma)) # with continuity correction: about 0.1600
print(stats.hypergeom.cdf(8, 1698, 389, n))   # without replacement: about 0.1560
```

Every number in this article is computed by `tools/experiments/applied-statistics/normal-approximation-to-the-binomial.py` in the site's repository, using the NHANES loader in `proportions.py` beside it; its binomial functions were checked against scipy 1.17.1.

## References

- Brown, L. D., Cai, T. T., and DasGupta, A. (2001). Interval estimation for a binomial proportion. *Statistical Science*, 16(2), 101–133.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographic Variables and Sample Weights (DEMO_J), Blood Pressure (BPX_J) and Blood Pressure and Cholesterol questionnaire (BPQ_J) data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.2.4 (Does the proportion of defectives meet requirements?). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Ostchega, Y., Fryar, C. D., Nwankwo, T., and Nguyen, D. T. (2020). *Hypertension Prevalence Among Adults Aged 18 and Over: United States, 2017–2018*. NCHS Data Brief No. 364. National Center for Health Statistics.
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
