---
title: One-Sided Confidence Bounds and Sample Size
summary: Confidence bounds that limit a mean from one side only, derived from the same pivot as two-sided intervals and worked on Student's sleep data; their link to one-sided tests, why the side must be chosen before the data are seen (choosing afterwards doubles the miss rate), and how to choose a sample size for a target margin of error, with the t iteration and the chance that the finished interval is as narrow as planned. Worked problems on gestational ages and on sizing a one-sided sleep trial.
tags: statistics, biostatistics, confidence intervals, one-sided bounds, sample size, study design
parent: confidence-intervals
---

A one-sided $1 - \alpha$ confidence bound puts all of $\alpha$ in one tail: $\mu \ge \bar{x} - t_{n-1,\,1-\alpha}\,s/\sqrt{n}$, or with $z_{1-\alpha}\,\sigma/\sqrt{n}$ when $\sigma$ is known. It equals one end of the $1 - 2\alpha$ two-sided interval, is exact for a normal population, and excludes $\mu_0$ exactly when the one-sided test rejects. For Student's sleep data the 95% lower bound is 0.867 hours. Choosing the side after seeing the data makes a "95%" bound miss 10% of the time when $\mu$ equals the reference value. A half-width $E$ needs $n = (z_{1-\alpha/2}\,\sigma/E)^2$, rounded up and iterated with $t$: 26 patients for $\pm 0.5$ hours of sleep. Under normality only 0.556 of such trials reach that width; 90% assurance needs 34.

Some questions about a mean have only one interesting direction. A trial of a sleeping drug wants to know how much sleep the drug adds at the least; that it might add a great deal is welcome, but not the point. A safety study of a contaminant wants to know how high the average exposure could be; a low value needs no warning.

A two-sided interval answers both directions at once, and so it spends half its error allowance on the side nobody asked about. Can we spend all of it on the side that matters? A **one-sided confidence bound** does exactly that.

This article answers two practical questions that come up once intervals are in use. The first is how to state a one-sided result. We derive one-sided bounds from the same pivots as the two-sided intervals of [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]] and [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]], work them on Student's sleep data, and show by simulation why the side must be chosen in advance. The second question turns the interval around. Instead of asking how wide an interval a given sample produces, we ask how large a sample a study needs for an interval of a given width.

## Deriving a one-sided bound

The idea fits in a sentence. A two-sided 95% interval leaves 2.5% in each tail; a one-sided 95% bound leaves all 5% in one tail, so its critical value is smaller and its single endpoint sits closer to the sample mean.

To make it exact, start from the pivot for a mean when the standard deviation $\sigma$ is known,

$$Z = \frac{\bar{X} - \mu}{\sigma/\sqrt{n}},$$

which has a standard [[normal-distribution|normal distribution]] (exactly for a normal population, approximately for large samples from others). Here $\bar{X}$ is the mean of a sample of $n$ observations and $\mu$ is the population mean. A two-sided interval uses the event $-z_{1-\alpha/2} \le Z \le z_{1-\alpha/2}$, which leaves $\alpha/2$ in each tail. A one-sided bound uses an event that leaves all of $\alpha$ in one tail:

$$P\left(\frac{\bar{X} - \mu}{\sigma/\sqrt{n}} \le z_{1-\alpha}\right) = 1 - \alpha,$$

where $z_{1-\alpha}$ is the point with probability $1 - \alpha$ below it under the standard normal curve. For 95%, $z_{0.95} = 1.645$. Multiplying by $\sigma/\sqrt{n}$ and rearranging,

$$P\left(\mu \ge \bar{X} - z_{1-\alpha}\frac{\sigma}{\sqrt{n}}\right) = 1 - \alpha.$$

So the random quantity $\bar{X} - z_{1-\alpha}\,\sigma/\sqrt{n}$ falls below $\mu$ with probability $1 - \alpha$. Once the sample is in, it gives the **lower confidence bound**. The **upper confidence bound** uses the event in the other tail. The normal curve is symmetric, so $P(Z \ge -z_{1-\alpha}) = 1 - \alpha$ as well. Multiplying $(\bar{X} - \mu)/(\sigma/\sqrt{n}) \ge -z_{1-\alpha}$ by $\sigma/\sqrt{n}$ and rearranging,

$$P\left(\mu \le \bar{X} + z_{1-\alpha}\frac{\sigma}{\sqrt{n}}\right) = 1 - \alpha.$$

So the two bounds are

$$\mu \ge \bar{x} - z_{1-\alpha}\frac{\sigma}{\sqrt{n}}, \qquad \mu \le \bar{x} + z_{1-\alpha}\frac{\sigma}{\sqrt{n}}.$$

When $\sigma$ is estimated by the sample standard deviation $s$, the pivot $T = (\bar{X} - \mu)/(S/\sqrt{n})$ has a $t$ distribution with $n - 1$ degrees of freedom for a normal population ([[chi-squared-and-t-distributions|The Chi-Squared and t Distributions]] proves it). That distribution is symmetric too, so $P(T \le t_{n-1,\,1-\alpha}) = 1 - \alpha$ and $P(T \ge -t_{n-1,\,1-\alpha}) = 1 - \alpha$. Multiplying each inequality by $S/\sqrt{n}$, which is positive, and rearranging as above gives $P(\mu \ge \bar{X} - t_{n-1,\,1-\alpha}\,S/\sqrt{n}) = 1 - \alpha$ and $P(\mu \le \bar{X} + t_{n-1,\,1-\alpha}\,S/\sqrt{n}) = 1 - \alpha$. The bounds are

$$\mu \ge \bar{x} - t_{n-1,\,1-\alpha}\frac{s}{\sqrt{n}}, \qquad \mu \le \bar{x} + t_{n-1,\,1-\alpha}\frac{s}{\sqrt{n}}.$$

These are the one-sided intervals of the NIST/SEMATECH *e-Handbook of Statistical Methods* (§7.2.2.1). The handbook writes the lower bound as $\bar{Y} + t_{\alpha,\,N-1}\,s/\sqrt{N}$, with the negative quantile $t_{\alpha,\,N-1} = -t_{1-\alpha,\,N-1}$. Written as intervals they are $[\bar{x} - t_{n-1,\,1-\alpha}\,s/\sqrt{n},\ \infty)$ and $(-\infty,\ \bar{x} + t_{n-1,\,1-\alpha}\,s/\sqrt{n}]$: one end is a number, the other is unbounded.

The only change from the two-sided case is the critical value: $z_{1-\alpha}$ instead of $z_{1-\alpha/2}$, that is 1.645 instead of 1.960 at 95%. Two consequences are worth remembering:

- a 95% one-sided bound is the same number as the corresponding end of a 90% two-sided interval, since both use $z_{0.95}$ or $t_{n-1,\,0.95}$;
- conversely, a 95% two-sided interval is the pair of 97.5% one-sided bounds.

## Student's sleep data, one side at a time

Back to the ten patients of [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]]. Each took two sleeping drugs (Student, 1908). The differences in hours of sleep gained, drug 2 minus drug 1, have mean $\bar{d} = 1.580$, standard deviation $s_d = 1.2300$ and standard error $s_d/\sqrt{10} = 0.3890$ hours. The natural one-sided question is: how much more sleep does drug 2 give, at the least?

With 9 degrees of freedom, $t_{9,\,0.95} = 1.8331$, and the 95% lower bound is

$$\mu \ge 1.580 - 1.8331 \times 0.3890 = 1.580 - 0.713 = 0.867 \text{ hours}.$$

In words: the data are consistent with drug 2 adding at least about 0.87 hours over drug 1, with 95% confidence in the procedure. Here is how it compares with the other statements we could make:

| Statement | Critical value | Result (hours) |
|---|---|---|
| 95% two-sided interval | $t_{9,\,0.975} = 2.2622$ | $[0.700,\ 2.460]$ |
| 95% lower bound | $t_{9,\,0.95} = 1.8331$ | $\mu \ge 0.867$ |
| 95% upper bound | $t_{9,\,0.95} = 1.8331$ | $\mu \le 2.293$ |
| 99% lower bound | $t_{9,\,0.99} = 2.8214$ | $\mu \ge 0.483$ |

{{figure: sleep-bounds.svg | Three 95% statements about the mean extra sleep from drug 2 over drug 1, from the same ten patients. The two-sided interval runs from 0.70 to 2.46 hours. Notice that the lower bound, 0.87, sits higher than the interval's lower end: it spends all of its 5% error allowance on one side, and in exchange says nothing about how large the effect might be. The upper bound mirrors it. The dotted line is the sample mean, 1.58.}}

The lower bound is tighter on its side than the two-sided interval, 0.867 against 0.700. The price is silence about the other side. That trade is worth making only when the other side genuinely does not matter to the decision.

### The bound and the one-sided test

A lower bound answers the same question as a one-sided test, and the two always agree. Suppose the question is whether $\mu$ exceeds some value $\mu_0$, with null hypothesis $H_0: \mu \le \mu_0$ and alternative $H_A: \mu > \mu_0$. The test of [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]] rejects $H_0$ at level $\alpha$ when $t = (\bar{x} - \mu_0)/(s/\sqrt{n}) > t_{n-1,\,1-\alpha}$. Multiplying through by $s/\sqrt{n}$ and rearranging gives the same inequality as

$$\mu_0 < \bar{x} - t_{n-1,\,1-\alpha}\frac{s}{\sqrt{n}}.$$

So the test rejects exactly when $\mu_0$ lies below the $1 - \alpha$ lower bound. That article shows the same agreement for two-sided tests and intervals.

For the sleep data with $\mu_0 = 0$, the lower bound stays above zero up to a confidence level of 0.99858. The bound $\bar{d} - t_{9,\,1-\alpha}\,s_d/\sqrt{n}$ is above zero exactly when $t_{9,\,1-\alpha}$ is below $\bar{d}/(s_d/\sqrt{n}) = 1.580/0.3890 = 4.062$, that is, when the level $1 - \alpha$ is below $P(T_9 \le 4.062) = 0.99858$. That makes the one-sided $p$-value $1 - 0.99858 = 0.00142$. The confidence level 0.99858 agrees with the 0.9985 that Student reported in 1908 as the probability that drug 2 is the better soporific.

## Coverage, and a hazard of one-sided bounds

Does a one-sided bound keep its promise? The script `one-sided-confidence-bounds-and-sample-size.py` checks by simulation, drawing samples of 10 (10,000 samples for each of 30 seeds; medians reported). For a normal population, the 95% lower bound was below the true mean in 0.9496 of samples, and the upper bound above it in 0.9498. That is what the derivation promises.

The NHANES blood pressure population of [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]] tells a different story. It is skewed to the right, and its two sides behave differently: the lower bound covered in 0.9748 of samples, the upper bound in only 0.9115.

A two-sided interval partly hides this, because its misses on the two sides add up. A one-sided bound has only one side and inherits that side's error in full. [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] explains the cause: for a right-skewed population, samples that miss the long tail have both a low mean and a small standard deviation, so intervals err downward much more often than upward. For skewed data, an upper bound computed from a small sample deserves extra caution.

### The side must be chosen in advance

The guarantee of a one-sided bound depends on the side being fixed before the data are seen. It is tempting to look first. If $\bar{x}$ came out above some reference value $\mu_0$, report a lower bound to show how far above; if below, report an upper bound.

**Example (a bound chosen after looking).** An analyst who follows that rule and always reports a "95%" bound misses $\mu$ 10% of the time when the true mean equals the reference value $\mu_0$, twice the advertised rate. A lower bound misses when $\bar{x}$ lands far above $\mu$; an upper bound misses when it lands far below. Choosing after looking means using the lower bound exactly in the samples where $\bar{x}$ is high, which are the samples in which a lower bound is liable to miss. The same holds for the upper bound, so both 5% tails are exposed.

**The formal version.** Write $T = (\bar{X} - \mu)/(S/\sqrt{n})$ and $c = t_{n-1,\,0.95}$. The lower bound misses, $\bar{X} - c\,S/\sqrt{n} > \mu$, exactly when $T > c$. The upper bound misses, $\bar{X} + c\,S/\sqrt{n} < \mu$, exactly when $T < -c$. Suppose first that $\mu = \mu_0$. If $T > c$ then $\bar{X} > \mu = \mu_0$, so the rule reports the lower bound, and it misses. If $T < -c$ then $\bar{X} < \mu_0$, so the rule reports the upper bound, and it misses. If $-c \le T \le c$, neither bound misses, whichever is reported. So the reported bound misses exactly when $|T| > c$, and for a normal population that has probability $0.05 + 0.05 = 0.10$.

Now suppose $\mu > \mu_0$. If $T > c$ then $\bar{X} > \mu > \mu_0$, and the reported lower bound misses as before: probability 0.05. If $T < -c$, the upper bound would miss, but it is reported only when $\bar{X} < \mu_0$. So

$$P(\text{miss}) = 0.05 + P\left(T < -c \ \text{and}\ \bar{X} < \mu_0\right),$$

which lies between 0.05 and 0.10. The second term shrinks toward 0 as $\mu$ moves away from $\mu_0$, because $\bar{X}$ then rarely falls below $\mu_0$. The case $\mu < \mu_0$ is the mirror image: the roles of the two bounds are exchanged, and $P(\text{miss}) = 0.05 + P(T > c \ \text{and}\ \bar{X} > \mu_0)$.

The simulation agrees. For a normal population with samples of 10, the script chose the side according to whether $\bar{x}$ exceeded $\mu_0$, and recorded how often the reported 95% bound missed the true mean $\mu$.

| True mean minus $\mu_0$, in standard errors $\sigma/\sqrt{n}$ | 0 | 0.5 | 1 | 2 | 3 |
|---|---|---|---|---|---|
| Miss rate of the "95%" bound, simulated | 0.1006 | 0.1006 | 0.0997 | 0.0692 | 0.0518 |
| Exact, from the formula | 0.1000 | 0.1000 | 0.0992 | 0.0698 | 0.0513 |

The exact row evaluates $0.05 + P(T < -c \ \text{and}\ \bar{X} < \mu_0)$ by numerical integration over the chi-squared distribution of $(n-1)S^2/\sigma^2$. Given $S$, both conditions are conditions on the standard normal $Z = (\bar{X} - \mu)/(\sigma/\sqrt{n})$: $Z < -c\,S/\sigma$ and $Z < -\delta$, where $\delta$ is the column's distance in standard errors. Their joint probability is $\Phi(\min(-c\,S/\sigma,\ -\delta))$, which is then averaged over $S$.

When the true mean is at or near the reference value, the miss rate doubles from 5% to 10%. Only when the true mean is far from $\mu_0$, so that the side is almost always the same, does the rate fall back toward 5%. A "95%" bound chosen this way is really a 90% procedure. That is why the direction of a one-sided analysis belongs in the study protocol, written before the data arrive.

## How large a sample?

So far the sample was given and we asked how wide an interval it produces. Planning a study runs the other way. It usually starts from the precision wanted: a **margin of error** $E$, the half-width of the interval. How many observations does that take?

The answer comes from solving the margin-of-error formula for $n$. With $\sigma$ known, the two-sided interval's half-width is $z_{1-\alpha/2}\,\sigma/\sqrt{n}$. Setting it equal to $E$,

$$z_{1-\alpha/2}\frac{\sigma}{\sqrt{n}} = E \quad\Longrightarrow\quad n = \left(\frac{z_{1-\alpha/2}\,\sigma}{E}\right)^2,$$

rounded up to the next whole number, since rounding down would give a margin slightly larger than $E$. The NIST handbook (§7.2.2.2) gives the 95% case, $N \ge (1.96/\delta)^2\sigma^2$, in its own symbols. For a one-sided bound no further than $E$ from $\bar{x}$, the critical value is $z_{1-\alpha}$:

$$n = \left(\frac{z_{1-\alpha}\,\sigma}{E}\right)^2.$$

Two features of the formula govern every study budget.

- **The sample size grows with the square of $\sigma/E$.** Halving the margin of error quadruples the sample.
- **It does not depend on the size of the population.** A survey of a city and a survey of a country need the same $n$ for the same precision, provided the sample is a small fraction of the population.

The second can seem surprising. It follows from the [[sampling-distribution-of-the-mean|sampling distribution of the mean]]: the standard error $\sigma/\sqrt{n}$ involves the sample size, not the population size, once the sample is a small share of the whole. When it is not, a sample drawn without replacement has standard error $(\sigma/\sqrt{n})\sqrt{(N-n)/(N-1)}$ for a population of $N$, smaller than $\sigma/\sqrt{n}$; [[statistical-inference|Inferential Statistics in Python]] checks that formula by simulation on 5,182 NHANES adults.

### Planning a blood pressure survey

Suppose a health survey wants to estimate mean adult systolic blood pressure to within $E = 2$ mm Hg with 95% confidence. It takes $\sigma = 20.12$ mm Hg from an earlier survey (the NHANES value). Then

$$n = \left(\frac{1.960 \times 20.12}{2}\right)^2 = 388.77, \quad\text{so } n = 389.$$

A one-sided 95% bound within 2 mm Hg of the estimate needs $(1.645 \times 20.12/2)^2 = 273.8$, so 274.

{{figure: sample-size-curve.svg | Sample size needed to estimate mean systolic blood pressure (sigma 20.12 mm Hg) to within E mm Hg, for a two-sided 95% interval (solid) and a one-sided 95% bound (dashed), on a logarithmic axis. Follow the solid line leftward: each halving of E multiplies n by four, from 98 at E = 4 to 389 at E = 2 and 1,556 at E = 1.}}

| Half-width $E$ (mm Hg) | 1 | 2 | 3 | 4 | 5 | 8 | 10 |
|---|---|---|---|---|---|---|---|
| $n$, two-sided 95% | 1,556 | 389 | 173 | 98 | 63 | 25 | 16 |
| $n$, one-sided 95% | 1,096 | 274 | 122 | 69 | 44 | 18 | 11 |

### When sigma will be estimated: the t iteration

The formula used $z$, but the finished study will estimate $\sigma$ by $s$ and use the $t$ interval. Its critical value $t_{n-1,\,1-\alpha/2}$ is larger than $z_{1-\alpha/2}$, and it depends on the very $n$ being chosen. The usual remedy is to iterate:

1. compute $n$ with $z$;
2. look up $t$ for that $n$ and recompute;
3. repeat until $n$ stops changing.

The NIST handbook (§7.2.2.2) uses the same iteration for the sample size of a test.

As an example, suppose a new trial of drug 2 against drug 1 wants a 95% interval for the mean extra sleep with half-width $E = 0.5$ hours. It plans with $\sigma = 1.23$ hours, the standard deviation of Student's ten differences.

| Step | $n$ used for $t$ | $t_{n-1,\,0.975}$ | $(t\,\sigma/E)^2$ | Rounded up |
|---|---|---|---|---|
| start ($z = 1.960$) | | | 23.25 | 24 |
| 1 | 24 | 2.0687 | 25.90 | 26 |
| 2 | 26 | 2.0595 | 25.67 | 26 |

The iteration settles at 26 patients, two more than the $z$ formula gave. For the blood pressure survey, the same iteration moves from 389 to 392; with hundreds of observations, $t$ and $z$ barely differ.

### Will the interval actually be that narrow?

Suppose the sleep trial enrolls its 26 patients. Will its interval come out at $\pm 0.5$ hours?

A little over half the time. The formula makes the half-width equal to $E$ when the sample standard deviation $s$ happens to equal the planning value $\sigma$. But $s$ is random. It comes out above $\sigma$ in roughly half of all samples (for normal samples of 26, with probability $P(\chi^2_{25} > 25) = 0.46$), and then the finished interval is wider than planned.

The probability that the realized half-width is at most $E$ is sometimes called the **assurance** of the design. For a normal population it can be computed. The half-width $t_{n-1,\,1-\alpha/2}\,s/\sqrt{n}$ is at most $E$ exactly when $s^2 \le n\,E^2/t_{n-1,\,1-\alpha/2}^2$. Multiplying both sides by $(n-1)/\sigma^2$, that is the event

$$\frac{(n-1)s^2}{\sigma^2} \le \frac{(n-1)\,n\,E^2}{t_{n-1,\,1-\alpha/2}^2\,\sigma^2}.$$

The left side has a chi-squared distribution with $n - 1$ degrees of freedom (fact 2 of [[chi-squared-and-t-distributions|The Chi-Squared and t Distributions]], proved there), so the probability is the chi-squared distribution function at the right side.

For the sleep trial with $n = 26$, the assurance is 0.556, and the script's simulation of normal samples agrees at 0.556. Nearly half of such trials would end with an interval wider than the planned $\pm 0.5$ hours. Raising $n$ until the assurance reaches 90% requires 34 patients, 31% more. For the blood pressure survey, $n = 392$ gives an assurance of 0.521, and 90% assurance needs 426 adults.

Real populations add a further effect. The chi-squared calculation assumes normality, and the sample variance is more variable in populations with heavy tails. For independent draws from any population with a finite fourth moment,

$$\operatorname{Var}(S^2) = \frac{\sigma^4}{n}\left(\kappa - \frac{n-3}{n-1}\right),$$

where $\kappa$ is the population's kurtosis, its fourth central moment divided by $\sigma^4$. The formula is cited, not derived here (Casella and Berger, 2002, an exercise of Chapter 5, "Properties of a Random Sample"). It is proved as Theorem 6 of [[normal-sampling-theory|Sampling Distributions from the Normal: Chi-Squared, t and F]]. The script checks it by simulation on samples of 10 from the NHANES population, where it agrees to within 0.1%. For a normal population $\kappa = 3$ and it reduces to $2\sigma^4/(n-1)$, which agrees with the variance $2(n-1)$ of a $\chi^2_{n-1}$ variable. The NHANES blood pressure population has a kurtosis of 4.68. For samples of 426 the formula then gives a variance of $S^2$ that is 1.84 times the normal-population value. When the script drew samples of 426 from it, only 0.834 of the intervals came out within $\pm 2$ mm Hg, not 0.90. A planning value of $\sigma$ that is itself an estimate from a small pilot study adds yet more uncertainty. The sample size formula is the right starting point, and a careful plan adds a margin on top of it.

## Worked problems

The first problem is the second half of an exercise from the course text's chapter on confidence intervals (Pagano, Gauvreau and Mattie, 2022), restated in our words; its first half is solved in [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]]. The second and third are posed on the same sample and on Student's sleep data. Every number is recomputed by the article's script.

**Problem 1 (sample size for gestational ages).** *Among infants who undergo fetal surgery for congenital anomalies, gestational age at birth is approximately normal. A sample of 14 such infants had mean 29.6 weeks and standard deviation 3.6 weeks, and its 95% interval was 4.16 weeks long. Assuming now that the population standard deviation is known to be $\sigma = 3.6$ weeks, how large a sample gives a 95% confidence interval of length (a) 3 weeks and (b) 2 weeks?*

*Solution.* The answers are 23 and 50 infants. The length of an interval is twice its half-width, so a length of 3 weeks means $E = 1.5$ and a length of 2 weeks means $E = 1$. With $\sigma$ known, $n = (z_{0.975}\,\sigma/E)^2$, rounded up.

(a) $n = (1.960 \times 3.6/1.5)^2 = 4.704^2 = 22.13$, so 23 infants.

(b) $n = (1.960 \times 3.6/1)^2 = 7.056^2 = 49.79$, so 50 infants.

Cutting the length from 3 weeks to 2, a factor of $2/3$, multiplies the sample size by $(3/2)^2 = 2.25$, as the square in the formula requires: $49.79/22.13 = 2.25$.

The exercise takes $\sigma$ as known. If the new study will estimate it and use the $t$ interval, the iteration of this article applies. For (a), starting from 23: $t_{22,\,0.975} = 2.0739$ gives $(2.0739 \times 3.6/1.5)^2 = 24.77$, so 25; then $t_{24,\,0.975} = 2.0639$ gives 24.54, so 25 again. For (b), starting from 50: $t_{49,\,0.975} = 2.0096$ gives 52.34, so 53; then $t_{52,\,0.975} = 2.0066$ gives 52.19, so 53 again. The $t$ interval needs 25 and 53 infants. Even then, with 25 infants the chance that the realized length is 3 weeks or less is the assurance $P(\chi^2_{24} \le 24 \times 25 \times 1.5^2/(2.0639^2 \times 3.6^2)) = P(\chi^2_{24} \le 24.45) = 0.564$.

**Problem 2 (one-sided bounds for the same sample).** *For the 14 infants of problem 1 (mean 29.6 weeks, standard deviation 3.6 weeks, $\sigma$ unknown), find the 95% upper confidence bound and the 95% lower confidence bound for the mean gestational age, and say how they relate to a two-sided interval.*

*Solution.* The upper bound is $\mu \le 31.30$ weeks and the lower bound is $\mu \ge 27.90$ weeks. The estimated standard error is $3.6/\sqrt{14} = 0.9621$, and with 13 degrees of freedom $t_{13,\,0.95} = 1.7709$. The distance from the mean to either bound is $1.7709 \times 0.9621 = 1.704$, so the bounds are $29.6 + 1.704 = 31.30$ and $29.6 - 1.704 = 27.90$.

Each bound alone is a 95% statement. Together they are the ends of the 90% two-sided interval $[27.90, 31.30]$, because each leaves 5% in its own tail. The 95% two-sided interval, $[27.52, 31.68]$, is wider at both ends, since it uses $t_{13,\,0.975} = 2.1604$.

**Problem 3 (sizing a one-sided sleep trial).** *A new trial of drug 2 against drug 1 will report a 95% lower confidence bound for the mean extra sleep. How many patients are needed for the bound to lie within 0.5 hours of the sample mean, planning with $\sigma = 1.23$ hours?*

*Solution.* The trial needs 19 patients. With $\sigma$ treated as known, the one-sided formula gives $n = (z_{0.95}\,\sigma/E)^2 = (1.645 \times 1.23/0.5)^2 = 16.37$, so 17. The finished trial will use $t$, so iterate with $t_{n-1,\,0.95}$:

| Step | $n$ used for $t$ | $t_{n-1,\,0.95}$ | $(t\,\sigma/E)^2$ | Rounded up |
|---|---|---|---|---|
| start ($z = 1.645$) | | | 16.37 | 17 |
| 1 | 17 | 1.7459 | 18.45 | 19 |
| 2 | 19 | 1.7341 | 18.20 | 19 |

The iteration settles at 19. The two-sided interval of the same half-width needed 26 patients. The one-sided design saves seven patients, and in exchange the trial can say nothing about how large the effect might be.

## Summary

| Goal | Formula |
|---|---|
| Two-sided interval, $\sigma$ known | $\bar{x} \pm z_{1-\alpha/2}\,\sigma/\sqrt{n}$ |
| Two-sided interval, $\sigma$ estimated | $\bar{x} \pm t_{n-1,\,1-\alpha/2}\,s/\sqrt{n}$ |
| Lower bound | $\mu \ge \bar{x} - z_{1-\alpha}\,\sigma/\sqrt{n}$ or $\bar{x} - t_{n-1,\,1-\alpha}\,s/\sqrt{n}$ |
| Upper bound | $\mu \le \bar{x} + z_{1-\alpha}\,\sigma/\sqrt{n}$ or $\bar{x} + t_{n-1,\,1-\alpha}\,s/\sqrt{n}$ |
| Sample size, two-sided, half-width $E$ | $n = (z_{1-\alpha/2}\,\sigma/E)^2$, rounded up; iterate with $t$ |
| Sample size, one-sided, distance $E$ | $n = (z_{1-\alpha}\,\sigma/E)^2$, rounded up |

A one-sided bound moves all of the error allowance to the side that matters, which makes it tighter there and silent on the other side. It keeps its promise only if the side is fixed in advance, and for skewed data its one side can be noticeably less reliable than a two-sided interval suggests. Choosing a sample size is the margin-of-error formula solved for $n$. The answer is a starting point that the variability of $s$ and the shape of the population will push upward.

This closes the topic on confidence intervals. The next topic, hypothesis testing, uses the same pivots to decide whether the data are consistent with a stated value of the mean. It starts with [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]]. Sample sizes chosen to give a test enough power to detect a given difference, rather than an interval a given width, follow the same pattern with an extra term and are in [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]].

## In Python

```python
import math
from statistics import NormalDist
from scipy import stats

dbar, sd, n = 1.580, 1.2300, 10
print(dbar - stats.t.ppf(0.95, n - 1) * sd / math.sqrt(n))   # lower bound, about 0.867

sigma, E = 1.23, 0.5
m = math.ceil((NormalDist().inv_cdf(0.975) * sigma / E) ** 2)   # 24
while True:
    nxt = math.ceil((stats.t.ppf(0.975, m - 1) * sigma / E) ** 2)
    if nxt == m:
        break
    m = nxt
print(m)                                                        # 26
t = stats.t.ppf(0.975, m - 1)
print(stats.chi2.cdf((m - 1) * m * E**2 / (t * sigma) ** 2, m - 1))  # assurance, about 0.556
```

Every number in this article is computed by `tools/experiments/applied-statistics/one-sided-confidence-bounds-and-sample-size.py` in the site's repository.

## References

- Casella, G., and Berger, R. L. (2002). *Statistical Inference* (2nd ed.). Duxbury. The exercises of Chapter 5, "Properties of a Random Sample" (the variance of the sample variance).
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.2.2.1 (Confidence interval approach) and §7.2.2.2 (Sample sizes required). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Student (1908). The probable error of a mean. *Biometrika*, 6(1), 1–25.
