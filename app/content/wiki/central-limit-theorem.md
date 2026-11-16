---
title: The Central Limit Theorem
summary: Why sample means are approximately normal whatever the shape of the population, and how far to trust it. The Lindeberg–Lévy theorem stated and read carefully; exact distributions of exponential means; how fast the approximation works, with the skewness of a mean proved to fall as one over root n, and NHANES blood pressure against the far more skewed C-reactive protein; the Berry–Esseen bound; failures under infinite variance (Cauchy, Pareto) and dependence; a proof by moment generating functions for every population that has one, with the general case cited; the weak law of large numbers proved; and Slutsky's theorem, with the case that replaces sigma by s proved. Worked problems on albumin means, exponential means, C-reactive protein and correlated observations.
tags: statistics, biostatistics, central limit theorem, sampling distribution, normal approximation, Berry–Esseen theorem, moment generating function, Cauchy distribution, heavy tails, C-reactive protein, NHANES
topic: sampling-distributions
---

C-reactive protein (CRP) is made by the liver and is one of the most sensitive, though nonspecific, indicators of inflammation. A high-sensitivity assay for it is used mainly to assess the risk of cardiovascular disease (National Center for Health Statistics, 2020b). Among the 5,146 adults of the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018 with a measurement, its distribution is about as far from a bell curve as a medical measurement gets. The median is 1.94 mg/L, the mean 4.17 and the largest value 182.8. The skewness is 7.9, against 1.0 for systolic blood pressure, and the top 1% of adults account for 15.6% of the total. Yet the means of random samples of 400 of these adults have a nearly normal distribution, while the means of samples of 30 are clearly skewed. Why should averaging make such a distribution normal at all, and why does it take so many observations?

The **central limit theorem** answers the first question and, read carefully, the second too. It says that the mean of many independent observations with finite variance has a distribution close to normal, whatever the shape of the population. It takes so many observations of CRP because the skewness of a mean falls only in proportion to $1/\sqrt{n}$, and CRP starts from 7.9. [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]] established the center and spread of a sample mean, $\mu$ and $\sigma/\sqrt{n}$, for any population. This article concerns its shape.

First we state the theorem and read it closely, because its popular paraphrase is wrong in several ways. Then we watch it work exactly on exponential means, measure how fast it works on blood pressure and CRP, and bound its error. Next we see where it fails: infinite variance and dependence. Finally we prove it for every population that has a moment generating function, show that the limit survives when $\sigma$ is replaced by its estimate $s$, and trace its history.

## The theorem

The version used throughout an introductory course is the one for independent, identically distributed observations, proved in this generality by Lindeberg (1922) and Lévy (1925). In plain words: standardize the mean so that it has mean 0 and standard deviation 1, and its probabilities approach those of the standard normal curve.

**Theorem (Lindeberg–Lévy).** Let $X_1, X_2, \ldots$ be independent random variables with a common distribution that has mean $\mu$ and finite variance $\sigma^2 > 0$, and let $\bar{X}_n = \frac{1}{n}\sum_{i=1}^n X_i$. Then for every real number $z$,

$$\lim_{n \to \infty} P\left(\frac{\bar{X}_n - \mu}{\sigma/\sqrt{n}} \le z\right) = \Phi(z),$$

where $\Phi$ is the standard normal distribution function.

Multiplying numerator and denominator by $n$ gives the same statement for the sum $S_n = \sum X_i$, standardized as $(S_n - n\mu)/(\sigma\sqrt{n})$. That is the form in which Grinstead and Snell (1997, Theorems 9.4 and 9.6) state it. In practice it is used as an approximation for a fixed, large $n$. In this site's notation, where the second argument is the standard deviation,

$$\bar{X} \approx N\!\left(\mu,\ \frac{\sigma}{\sqrt{n}}\right), \qquad S_n \approx N\!\left(n\mu,\ \sigma\sqrt{n}\right).$$

The conclusion is a statement about distribution functions, called **convergence in distribution**: the probability that the standardized mean is at most $z$ approaches the normal probability, for every $z$. The hypotheses are three:

- the observations are independent;
- they have one common distribution;
- that distribution has a finite variance.

Nothing is assumed about its shape. It may be skewed, discrete, bimodal or bounded.

## What it says and what it does not

The theorem is often paraphrased as "large samples are normal". That is wrong in several ways at once.

**Example (a large sample is not a normal sample).** A study collects CRP from 400 adults. A histogram of the 400 values will not be close to a normal curve. A sample of 400 CRP values has the same skewed shape as the population, only more of it. What becomes normal is the distribution of the *mean* over repeated samples. The theorem says nothing about the data themselves.

**Example (a common misstatement).** "Sample means follow a normal distribution." They follow it approximately, with an error that the sections below measure. Only for a normal population is the normal distribution of the mean exact, for every $n$.

The other points are subtler.

- **It is about the standardized mean.** The sample mean itself does not approach a normal distribution. It piles up at $\mu$, since its standard deviation $\sigma/\sqrt{n}$ goes to zero. That is the law of large numbers, stated and proved at the end of this section. The theorem describes the shape of the fluctuations around $\mu$ on the scale of $\sigma/\sqrt{n}$.
- **It gives no sample size.** A limit says what happens eventually, not when. How large $n$ must be depends on the population, and the next sections measure it.
- **It is about distribution functions.** The count of successes in $n$ trials, a sum of zeros and ones, never has a density. Its distribution function approaches the normal one, which is why approximating it needs the continuity correction of [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]].
- **It uses the true $\sigma$.** Replacing $\sigma$ by the sample standard deviation $s$ changes the distribution for small samples: that is Student's $t$, in [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean: z and t]]. For large samples $s$ is close to $\sigma$ and the limit is the same. That needs a separate argument, Slutsky's theorem, which the section "Replacing sigma by s" below states and, for this case, proves.
- **It needs finite variance and independence.** Both conditions can fail in practice, and the theorem then fails too, as shown below.

The theorem covers more than means of measurements.

- A binomial count is a sum of independent Bernoulli variables, so it is approximately normal for large $n$: the de Moivre–Laplace theorem.
- A Poisson count with a large mean $\lambda$ is a sum of many independent Poisson counts with small means, so it too is approximately normal, as [[poisson-distribution|The Poisson Distribution]] uses.
- A sample proportion is a sample mean of zeros and ones.

**Example (a common misstatement).** "The central limit theorem applies to medians too." The theorem as stated concerns means and sums, and does not cover statistics that are neither. A sample median has a sampling distribution of its own, with a different standard error: 1.11 times that of the mean for samples of 25 blood pressures, as [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]] shows. The median is also approximately normal in large samples, but by a different theorem, cited there.

### The law of large numbers

The first point above used the fact that the sample mean settles at $\mu$. Here is the precise statement. A sequence of random variables $W_n$ **converges in probability** to a constant $c$ if, for every $\varepsilon > 0$, $P(\lvert W_n - c\rvert \ge \varepsilon) \to 0$ as $n \to \infty$.

**Theorem (weak law of large numbers).** Let $X_1, X_2, \ldots$ be independent random variables with a common mean $\mu$ and a common finite variance $\sigma^2$. Then $\bar{X}_n$ converges in probability to $\mu$: for every $\varepsilon > 0$,

$$P\big(\lvert \bar{X}_n - \mu\rvert \ge \varepsilon\big) \le \frac{\sigma^2}{n\varepsilon^2} \to 0.$$

The idea: the variance of the mean, $\sigma^2/n$, goes to zero, and a variable with a small variance is rarely far from its mean.

*Proof.* The second half of the idea is **Chebyshev's inequality**: a random variable $W$ with mean $m$ and variance $v$ satisfies $P(\lvert W - m\rvert \ge \varepsilon) \le v/\varepsilon^2$. ([[measures-of-center-and-spread|Measures of Center and Spread]] proves it for a list of values; the proof for a random variable is the same idea.) Let $I$ be the indicator of the event $\lvert W - m\rvert \ge \varepsilon$, equal to 1 when the event occurs and 0 otherwise. Then $(W - m)^2 \ge \varepsilon^2 I$ always: when the event occurs the left side is at least $\varepsilon^2$, and when it does not the right side is 0. The difference $(W - m)^2 - \varepsilon^2 I$ is a variable that is never negative, so its expected value is not negative, and by linearity

$$v = E\big[(W - m)^2\big] \ \ge\ \varepsilon^2 E[I] = \varepsilon^2\,P(\lvert W - m\rvert \ge \varepsilon).$$

Now take $W = \bar{X}_n$, which has mean $\mu$ and variance $\sigma^2/n$ by [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]]. $\square$

For the blood pressures, with $\sigma^2 = 405.01$, the bound says that a mean of 400 adults misses $\mu$ by 2 mm Hg or more with probability at most $405.01/(400 \times 4) = 0.253$. The script's samples did so 4.6% of the time (median of 30 seeds, 10,000 samples each), and the normal approximation gives 4.7%. The inequality is crude, since it must hold for every distribution, but it is enough to prove the law.

The law holds under weaker conditions than the proof uses. The mean of independent observations with a common distribution converges to $\mu$ whenever the mean $\mu$ exists, with no assumption on the variance, and it does so in a stronger sense, the strong law of large numbers. Those results are cited, not proved here (Billingsley, 1995, in its treatment of the laws of large numbers).

## Watching it work: exponential means

For one population the distribution of a sample mean can be computed exactly, so we can watch the theorem work without simulation noise. The **exponential distribution** with mean 1 is the waiting time for an event in a [[poisson-distribution|Poisson process]] with rate 1. It has standard deviation 1 and skewness 2, a strong right skew.

The sum of $n$ independent exponential waiting times is the time to the $n$th event of the Poisson process, which has a gamma density (Grinstead and Snell, 1997, §9.3, Example 9.8). So the mean of $n$ exponential values has a gamma distribution with shape $n$ and scale $1/n$. The probability that the standardized mean is at most $z$ is then a regularized incomplete gamma function, computable exactly for any $n$.

{{figure: exponential-means.svg | Exact density of the standardized mean of n exponential observations, against the standard normal curve (dashed). For n = 1 it is the exponential itself, shifted and cut off sharply at -1. Follow the curves as n grows: by n = 5 the curve is rounded but still leans to the left with a long right tail, and by n = 30 it is close to the normal curve, with its peak still slightly left of zero.}}

The table compares the exact distribution with the normal in two ways that matter for inference. One is the largest gap between the two distribution functions over all $z$. The other is the probability in each tail beyond $\pm 1.96$, which the normal puts at 0.025.

**Example (which tail is too heavy).** The exponential is skewed to the right. At $n = 30$ the upper tail beyond $+1.96$ holds more than 2.5% and the lower tail less: 3.4% and 1.4%, as the table shows. A right-skewed population leaves its means with a long right tail and a short left one.

| $n$ | Largest gap $\sup_z \lvert F_n(z) - \Phi(z)\rvert$ | $P(Z > 1.96)$ | $P(Z < -1.96)$ | Both tails |
|---|---|---|---|---|
| 1 | 0.1587 | 0.0518 | 0.0000 | 0.0518 |
| 5 | 0.0596 | 0.0433 | 0.0004 | 0.0438 |
| 10 | 0.0421 | 0.0393 | 0.0058 | 0.0451 |
| 30 | 0.0243 | 0.0340 | 0.0140 | 0.0481 |
| 100 | 0.0133 | 0.0302 | 0.0192 | 0.0494 |
| 1,000 | 0.0042 | 0.0267 | 0.0232 | 0.0499 |
| 10,000 | 0.0013 | 0.0255 | 0.0244 | 0.0500 |

Three things stand out.

- **The gap shrinks like $1/\sqrt{n}$.** $\sqrt{n}$ times the gap is 0.1587 at $n = 1$ and 0.1330 from $n = 30$ on. That constant has a simple source. Take a continuous population with skewness $\gamma$ and a finite third moment. The Edgeworth expansion (Feller, 1971, ch. XVI) gives the distribution function of the standardized mean as $F_n(z) = \Phi(z) + \gamma(1 - z^2)\varphi(z)/(6\sqrt{n})$ plus terms smaller than $1/\sqrt{n}$. Here $\varphi$ is the standard normal density. The correction term is largest in size at $z = 0$, where it is $\gamma\varphi(0)/(6\sqrt{n})$. With $\gamma = 2$ that is $0.1330/\sqrt{n}$, and the script finds the largest gap ever closer to $z = 0$ as $n$ grows.
- **The tails converge more slowly than their sum.** At $n = 30$, where the popular rule of thumb would call the approximation good, the upper tail holds 3.4% instead of 2.5% and the lower tail 1.4%.
- **The errors in the two tails nearly cancel.** So a two-sided probability (4.81% at $n = 30$) is accurate long before either one-sided probability is.

So a two-sided 95% interval for the mean of a moderately skewed population can have nearly the right coverage while its misses fall mostly on one side. One-sided bounds for such data deserve more caution ([[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]]). For strongly skewed data even the two-sided coverage suffers: [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean: z and t]] finds this for lognormal data, with nearly all the misses on one side.

## How fast: skewness falls as one over root n

The slow convergence of the tails comes from skewness, and the skewness of a sample mean can be computed exactly. Write $\gamma = E[(X - \mu)^3]/\sigma^3$ for the skewness of the population. Here is the idea: in the cube of a sum of independent centered terms, only the cubes of single terms have nonzero expectation. There are $n$ of them, against a variance of $n\sigma^2$, so the skewness falls like $n/n^{3/2}$.

**Proposition.** If $X_1, \ldots, X_n$ are independent with common mean $\mu$, variance $\sigma^2$ and skewness $\gamma$, then the skewness of $\bar{X}$ is $\gamma/\sqrt{n}$.

*Proof.* Let $Y_i = X_i - \mu$, so that $E[Y_i] = 0$, $E[Y_i^2] = \sigma^2$ and $E[Y_i^3] = \gamma\sigma^3$. The skewness of $\bar{X}$ is that of $\sum Y_i$, since shifting by a constant and multiplying by the positive constant $1/n$ leave skewness unchanged. Expanding the cube,

$$E\Big[\Big(\sum_{i=1}^n Y_i\Big)^3\Big] = \sum_{i=1}^n \sum_{j=1}^n \sum_{k=1}^n E[Y_i Y_j Y_k].$$

In any term whose three indices are not all equal, some index occurs exactly once (if $i = j \ne k$, it is $k$; if all three differ, it is each of them). That variable is independent of the product of the others, so the expectation factors and contains $E[Y_k] = 0$ as a factor. Only the $n$ terms with $i = j = k$ survive, and the sum is $n\gamma\sigma^3$. The variance of the sum is $n\sigma^2$, so its skewness is

$$\frac{n\gamma\sigma^3}{(n\sigma^2)^{3/2}} = \frac{\gamma}{\sqrt{n}}. \qquad \square$$

The skewness falls, but slowly, and its starting value matters as much as $n$. To bring the skewness of the mean down to 0.2 takes $n = (\gamma/0.2)^2$ observations. Systolic blood pressure, with $\gamma = 1.04$, needs 27. The exponential, with $\gamma = 2$, needs 100.

**Example (the sample size CRP needs).** CRP has skewness 7.89. Bringing the skewness of its mean down to 0.2 takes about 1,557 observations: $(\gamma/0.2)^2$ with $\gamma = 7.892$. That is nearly sixty times the 27 that blood pressure needs.

**Example (a common misstatement).** "A sample of 30 is large enough for the central limit theorem." Guidelines of this kind, such as $n \ge 15$ for roughly symmetric populations, $n \ge 30$ for moderately skewed ones and $n \ge 50$ for highly skewed ones, are reasonable for blood pressure, but no fixed number covers strongly skewed data. The skewness of a mean is $\gamma/\sqrt{n}$, so CRP, with skewness 7.9, has means of 30 more skewed than individual blood pressures. The rule of thumb of 30, which Grinstead and Snell (1997, §9.3) also give for sums, is a starting point. It should be compared with the skewness of the data and with the tail that matters, since one-sided probabilities converge more slowly than two-sided ones.

The script checked the proposition on the two NHANES populations. It drew 10,000 samples with replacement for each of 30 seeds, and recorded the skewness of the 10,000 means and the shares of standardized means beyond $\pm 1.96$ (with the true $\sigma$). Medians over the seeds:

| Population | $n$ | Skewness of means | $\gamma/\sqrt{n}$ | Above $+1.96$ | Below $-1.96$ |
|---|---|---|---|---|---|
| Blood pressure | 5 | 0.460 | 0.464 | 0.0367 | 0.0113 |
| Blood pressure | 30 | 0.188 | 0.189 | 0.0300 | 0.0193 |
| Blood pressure | 100 | 0.106 | 0.104 | 0.0278 | 0.0215 |
| Blood pressure | 400 | 0.049 | 0.052 | 0.0265 | 0.0231 |
| CRP | 5 | 3.521 | 3.530 | 0.0460 | 0.0000 |
| CRP | 30 | 1.440 | 1.441 | 0.0481 | 0.0000 |
| CRP | 100 | 0.772 | 0.789 | 0.0430 | 0.0033 |
| CRP | 400 | 0.389 | 0.395 | 0.0340 | 0.0133 |
| CRP | 1,000 | 0.249 | 0.250 | 0.0316 | 0.0180 |

The measured skewness matches $\gamma/\sqrt{n}$ throughout. For blood pressure, means of 30 are close to normal, with tails of 3.0% and 1.9%. For CRP, means of 30 are more skewed than the blood pressures of individual adults. In the median seed none of the 10,000 means fell below the lower cutoff, and all of the 4.8% in the two tails was in the upper one. Means of 1,000 still put 3.2% above and 1.8% below.

{{figure: crp-means.svg | Top: high-sensitivity C-reactive protein in 5,146 NHANES adults, piled up near zero with a long right tail; the mean (orange line) is 4.17 mg/L, more than twice the median. Bottom: standardized means of 10,000 samples of 30 (orange) and of 400 (green), against the standard normal curve (dashed). Notice that means of 30 are still strongly skewed, with nothing below -2 and a long right tail, while means of 400 are much closer to normal but still lean.}}

What makes CRP slow is that a few adults with very high values supply much of its variance: 8.1% of the adults are above 10 mg/L, and the top 1% hold 15.6% of the total. A sample of 30 usually contains none of the top 1%, so its mean is a little below $\mu$. Occasionally it contains one, which pulls the mean far above. The normal approximation becomes good only when a typical sample contains many of the rare large values. A practical sign of trouble, before any theory, is a sample in which one or two observations make up a large share of the total.

Some of those high values may not describe a person's usual level. CRP is an acute-phase protein whose level may rise within six hours of an inflammatory stimulus (National Center for Health Statistics, 2020b), so a high value may reflect an inflammation at the time of the blood draw. And not every CRP result is a measured value. Results below the assay's detection limit, 0.15 mg/L, are stored by NHANES as the limit divided by $\sqrt{2}$, 0.11 mg/L (National Center for Health Statistics, 2020b). Twelve of the 5,146 adults have such a value. They affect only the far left of the population distribution and none of the conclusions here.

## The Berry–Esseen bound

The skewness explains the shape of the error. How large can the error be, for a population we have not simulated? Andrew Berry (1941) and Carl-Gustav Esseen (1942) showed independently that it shrinks like $1/\sqrt{n}$, with a constant set by how far the population is from normal. Precisely, for independent identically distributed observations with a finite third absolute central moment $\rho = E\big[\lvert X - \mu\rvert^3\big]$,

$$\sup_z \left|P\left(\frac{\bar{X}_n - \mu}{\sigma/\sqrt{n}} \le z\right) - \Phi(z)\right| \le \frac{C\rho}{\sigma^3\sqrt{n}}$$

for a universal constant $C$, the same for every distribution. The theorem is cited, not proved here. The ratio $\rho/\sigma^3$ is at least 1 and grows with skewness and heavy tails. That it is at least 1 follows from the Cauchy–Schwarz inequality, $(E[UV])^2 \le E[U^2]\,E[V^2]$. The inequality has a one-line proof: for every real $t$, $E[(U - tV)^2] = E[U^2] - 2tE[UV] + t^2E[V^2] \ge 0$, a quadratic in $t$ that is never negative, so its discriminant $4(E[UV])^2 - 4E[U^2]E[V^2]$ is at most 0. (If $E[V^2] = 0$ the expression is not a quadratic, but then $V$ is 0 with probability 1 and both sides of the inequality are 0.) For the standardized variable $Y = (X - \mu)/\sigma$, taking $U = \lvert Y\rvert$ and $V = 1$ gives $(E\lvert Y\rvert)^2 \le E[Y^2] = 1$, and taking $U = \lvert Y\rvert^{1/2}$ and $V = \lvert Y\rvert^{3/2}$ gives $1 = (E[Y^2])^2 \le E\lvert Y\rvert \cdot E\lvert Y\rvert^3 \le E\lvert Y\rvert^3 = \rho/\sigma^3$. For the two NHANES populations the ratio is 1.868 for blood pressure and 7.960 for CRP. So the worst error in any probability computed from the normal approximation shrinks like $1/\sqrt{n}$, faster for populations close to normal. The best value of $C$ has been narrowed over decades. Shevtsova (2011) proved $C < 0.4748$, and Esseen (1956) showed that no constant below $(\sqrt{10} + 3)/(6\sqrt{2\pi}) = 0.4097$ can work for every distribution.

For the exponential population, $\sigma = 1$ and

$$\rho = \int_0^\infty \lvert x - 1\rvert^3 e^{-x}\,dx = \int_0^1 (1 - x)^3 e^{-x}\,dx + \int_1^\infty (x - 1)^3 e^{-x}\,dx = \Big(\frac{6}{e} - 2\Big) + \frac{6}{e} = \frac{12}{e} - 2 = 2.4146.$$

The second integral is $e^{-1}\int_0^\infty u^3 e^{-u}\,du = 6/e$ after substituting $u = x - 1$, since $\int_0^\infty u^3 e^{-u}\,du = 3! = 6$. For the first, substitute $u = 1 - x$, which turns it into $e^{-1}\int_0^1 u^3 e^{u}\,du$. Integrating by parts three times gives the antiderivative $e^u(u^3 - 3u^2 + 6u - 6)$, as differentiating it confirms: the derivative is $e^u(u^3 - 3u^2 + 6u - 6) + e^u(3u^2 - 6u + 6) = u^3e^u$. So

$$\int_0^1 (1 - x)^3 e^{-x}\,dx = e^{-1}\Big[e^u(u^3 - 3u^2 + 6u - 6)\Big]_0^1 = e^{-1}\big(-2e + 6\big) = \frac{6}{e} - 2.$$

**Example (a common misstatement).** "The Berry–Esseen bound is $C\rho/(\sigma^3\sqrt{n})$ with $\rho$ the third absolute moment." The precise statement has $\rho$ the third absolute *central* moment, $E[\lvert X - \mu\rvert^3]$, and bounds the largest difference between the two distribution functions over all $z$. For the exponential the uncentered moment $E[X^3] = 6$ would put 6 where the bound has 2.4146.

The bound $0.4748 \times 2.4146/\sqrt{n}$ is 0.2093 at $n = 30$ and 0.1146 at $n = 100$, against exact gaps of 0.0243 and 0.0133.

{{figure: berry-esseen.svg | The largest gap between the distribution function of the standardized exponential mean and the normal one, computed exactly (blue), and the Berry–Esseen bound (orange), on logarithmic axes. Notice that both fall with slope -1/2, like 1/root n, and that from n = 2 on the bound sits about 8.6 times above the actual gap.}}

The bound is a guarantee, not an estimate. For this population it overstates the error by a factor of about 8.6 at every $n$ from 2 on, while getting the rate exactly right. Its value is that it holds for every population with the stated moments, with no simulation. It makes precise the informal statement that skewed and heavy-tailed populations need larger samples. It also shows that the guarantee can be weak where it matters. An error of 0.01 in a distribution function is small for a probability near one half and large for a tail probability of 0.025.

Every result so far assumed the theorem's hypotheses. The next section shows what happens when they do not hold.

## Where it fails

### Infinite variance

The theorem assumes a finite variance, and the assumption is not a technicality. The **Cauchy distribution**, with density $1/(\pi(1 + x^2))$, is symmetric about 0 but so heavy-tailed that it has no mean at all: the integral $\int_0^\infty x/(\pi(1 + x^2))\,dx = \big[\ln(1 + x^2)/(2\pi)\big]_0^\infty$ is infinite.

**Example (averaging Cauchy observations).** The mean of 1,000 Cauchy observations locates the center, 0, no better than a single observation does. The average of $n$ independent Cauchy variables has exactly the same Cauchy distribution as a single one, for every $n$. That fact is cited (Grinstead and Snell, 1997, §10.3, prove it with characteristic functions). Averaging does not help at all.

Between the two extremes are distributions with a finite mean and infinite variance. The **Pareto distribution** with shape 1.5 and minimum 1 has density $1.5\,x^{-2.5}$ for $x \ge 1$. Its mean is $\int_1^\infty x \cdot 1.5\,x^{-2.5}\,dx = 1.5\big[-2x^{-1/2}\big]_1^\infty = 3$, and its second moment $\int_1^\infty 1.5\,x^{-1/2}\,dx$ is infinite. The law of large numbers holds, in the version that needs only a finite mean, and sample means do settle at 3. But the variance is infinite, and the sample means fluctuate around 3 on a scale that shrinks only like $n^{-1/3}$, not $n^{-1/2}$. Their limiting distribution is skewed and not normal: one of the stable distributions of the generalized central limit theorem. The rate and the limit are cited, not derived here (Gnedenko and Kolmogorov, 1954).

The script measured the interquartile range of the sample mean, which exists even when the variance does not, for 2,000 samples of each size and 30 seeds:

| $n$ | Exponential | Pareto, shape 1.5 | Cauchy |
|---|---|---|---|
| 1 | 1.100 | 1.308 | 1.998 |
| 10 | 0.424 | 1.163 | 2.009 |
| 100 | 0.135 | 0.688 | 2.005 |
| 1,000 | 0.043 | 0.358 | 1.991 |

{{figure: heavy-tails.svg | Interquartile range of the sample mean against the sample size, on logarithmic axes. Compare the slopes. For the exponential, with finite variance, the range falls by the factor root 10 = 3.16 for every tenfold increase in n. For the Pareto with shape 1.5, whose variance is infinite, it falls more slowly. For the Cauchy, which has no mean, it does not fall at all: the mean of 1,000 observations is as uncertain as a single one.}}

- For the exponential, the range falls by 3.15 and 3.16 per tenfold increase in $n$ beyond $n = 10$: the $\sqrt{10} = 3.162$ the theorem predicts.
- For the Pareto, it falls by 1.69 and then 1.92, approaching the $10^{1/3} = 2.154$ of its stable limit only slowly.
- For the Cauchy, it stays at 2, the distance between the quartiles $-1$ and $1$ of the standard Cauchy distribution. (Its distribution function is $\tfrac12 + \arctan(x)/\pi$, which is $\tfrac34$ at $x = 1$.) Half of all sample means lie beyond $\pm 1$ whatever $n$ is.

Data with infinite variance are not only a mathematical curiosity. Vilfredo Pareto proposed his distribution to describe incomes. Quantities with a few enormous values, such as costs and insurance claims, are sometimes modeled with tails this heavy, and a moderate sample cannot check the shape of such a tail. Any variable measured in a finite population has a finite variance, CRP included, so the theorem does apply to it in the end. But a variance dominated by a handful of values behaves, for samples of ordinary size, much like an infinite one.

### Dependence

The theorem's other condition is independence. Dependence need not destroy approximate normality: central limit theorems exist for sequences whose dependence dies away with distance (Billingsley, 1995, proves one in its section on the central limit theorem). But the standard error is no longer $\sigma/\sqrt{n}$.

Take a sequence in which each observation is correlated 0.5 with the one before it: a first-order autoregressive process, with correlation $r^k$ between observations $k$ apart, where $r = 0.5$. For observations with standard deviation 1, the script found the standard deviation of the mean of 25 to be 0.3364 (exact value 0.3370). The exact value comes from the formula for the variance of a sum with its covariances ([[random-variables-expectation-and-variance|Random Variables, Expectation and Variance]]). Each observation has variance 1, observations $k$ apart have covariance $r^k$, and there are $2(n - k)$ ordered pairs of positions $k$ apart, so

$$\operatorname{Var}(\bar{X}) = \frac{1}{n^2}\Big[n + 2\sum_{k=1}^{n-1}(n - k)\,r^k\Big].$$

For $n = 25$ and $r = 0.5$ the bracket is 71.0000, the variance $71/625 = 0.1136$ and its square root 0.3370. The independent formula gives $1/\sqrt{25} = 0.2$, so the true value is 1.685 times larger. For $n = 100$ the ratio is 1.720, approaching the large-sample value $\sqrt{(1 + 0.5)/(1 - 0.5)} = \sqrt{3} = 1.732$. That limit follows from the formula: $n\operatorname{Var}(\bar{X}) = 1 + 2\sum_{k=1}^{n-1}(1 - k/n)\,r^k$, and as $n$ grows the sum tends to the geometric series $\sum_{k \ge 1} r^k = r/(1 - r)$, because $\sum_{k=1}^{n-1}(1 - k/n)\,r^k$ differs from $\sum_{k \ge 1} r^k$ by the tail $\sum_{k \ge n} r^k = r^n/(1 - r)$ plus $\frac{1}{n}\sum_{k=1}^{n-1} k\,r^k \le \frac{1}{n}\cdot\frac{r}{(1 - r)^2}$, and both tend to 0 (for $0 \le r < 1$). Hence $n\operatorname{Var}(\bar{X}) \to 1 + 2r/(1 - r) = (1 + r)/(1 - r)$, which is 3 for $r = 0.5$. An interval built with $\sigma/\sqrt{n}$ would be far too narrow. [[linear-regression-assumptions|Linear Regression Assumptions]] measures the same failure for correlated regression errors.

Dependence can also stop the theorem altogether. Suppose every observation in a sample shares one common component: $X_i = W + E_i$. Here $W$ is a single exponential variable (minus its mean of 1) shared by the whole sample, and the $E_i$ are independent standard normal errors. This is the situation when every measurement in a study is made with one miscalibrated instrument whose offset is itself random. Then $\bar{X} = W + \bar{E}$, and however large $n$ is, the shared $W$ never averages out.

- The variance of the mean is $1 + 1/n$, which tends to 1, not 0. It is the sum of the variance 1 of $W$ and the variance $1/n$ of $\bar{E}$, since the two are independent.
- Its skewness, $2/(1 + 1/n)^{3/2}$, rises toward the skewness 2 of $W$ instead of falling to 0. The third central moment of a sum of two independent variables is the sum of their third central moments, by the cube expansion in the proof of the proposition above. That of $W$ is $2 \times 1^3 = 2$, and that of $\bar{E}$ is 0, since a mean of normal variables is normal and so symmetric. Dividing 2 by the variance to the power $3/2$ gives the formula. The script found 0.691, 1.700, 1.948 and 1.982 for $n$ = 1, 10, 100 and 1,000, against theoretical values 0.707, 1.734, 1.970 and 1.997.

Clustered data are the realistic middle ground. There, correlation within clusters inflates the standard error by the design effect of [[binomial-distribution|The Binomial Distribution]].

### Unequal distributions

The identical-distribution assumption, by contrast, can be relaxed a great deal. Lindeberg (1922) gave a condition under which sums of independent variables with different distributions are still asymptotically normal. Feller showed that the condition is also necessary when no single term is a large share of the total variance (Grinstead and Snell, 1997, §9.2). Roughly, the theorem holds as long as no single observation dominates the sum. That is why it applies to sums of contributions of different sizes, such as a patient's total exposure from many sources, provided none of them is overwhelming.

We have seen what the theorem claims, how fast it works and where it fails. The next section shows why it is true.

## Why it is true: a proof for populations with a moment generating function

The proof of the Lindeberg–Lévy theorem in full generality uses characteristic functions and a continuity theorem from analysis (Billingsley, 1995, in its section on the central limit theorem). The argument below follows the approach that Grinstead and Snell (1997, §10.3) sketch for bounded variables, using moment generating functions instead; the remainder estimate in Step 3 is given here in full, for any population whose moment generating function is finite near 0. It is a complete proof under one extra assumption, with one theorem cited. To be exact about what is done:

- **Assumed**, beyond the hypotheses of the theorem: the population has a moment generating function that is finite near 0, as defined in the next paragraph.
- **Proved**: the full conclusion of the theorem, $P(Z_n \le z) \to \Phi(z)$ for every $z$, for every such population.
- **Cited, not proved**: the continuity theorem for moment generating functions (Curtiss, 1942), stated below. Every other step is derived here.

Here is the plan in one sentence. The moment generating function of the standardized mean is the $n$th power of one observation's, evaluated at $t/\sqrt{n}$, and expanding it near zero shows that the power tends to $e^{t^2/2}$, the normal's.

**The extra assumption.** The **moment generating function** of a random variable $X$ is $M_X(t) = E[e^{tX}]$. Assume it is finite for all $t$ in some interval $(-h, h)$ around 0. This is stronger than a finite variance. It implies that all moments of $X$ are finite, and it fails for some distributions whose variance is finite, such as the lognormal. It holds for the exponential (for $t < 1$), the normal, and every bounded variable, including a draw from any finite population. (The theorem's hypothesis of independent draws then means sampling with replacement.)

**The cited theorem.** The **continuity theorem** (Curtiss, 1942): if $M_{Z_n}(t) \to M_Z(t)$ for every $t$ in an interval around 0, and $M_Z$ is finite there, then $P(Z_n \le z) \to P(Z \le z)$ at every $z$ where the distribution function of $Z$ is continuous. For a normal limit that is every $z$. The theorem contains the fact that a moment generating function that is finite near 0 determines the distribution, since otherwise the limit could not be identified from $M_Z$. The rest is elementary.

**Step 1: the target.** For a standard normal $Z$, completing the square in the exponent,

$$M_Z(t) = \int_{-\infty}^{\infty} e^{tz}\,\frac{e^{-z^2/2}}{\sqrt{2\pi}}\,dz = e^{t^2/2}\int_{-\infty}^{\infty} \frac{e^{-(z - t)^2/2}}{\sqrt{2\pi}}\,dz = e^{t^2/2},$$

because the last integrand is the normal density with mean $t$, which integrates to 1 ([[normal-distribution|The Normal Distribution]] proves it).

**Step 2: independence turns a sum into a power.** Standardize each observation, $Y_i = (X_i - \mu)/\sigma$, so that $E[Y_i] = 0$ and $E[Y_i^2] = 1$, and write the standardized mean as

$$Z_n = \frac{\bar{X} - \mu}{\sigma/\sqrt{n}} = \frac{1}{\sqrt{n}}\sum_{i=1}^n Y_i.$$

The standardized observation has a moment generating function too: $M_Y(t) = E[e^{t(X - \mu)/\sigma}] = e^{-\mu t/\sigma}M_X(t/\sigma)$, which is finite for $\lvert t\rvert < h\sigma$. For independent variables the expected value of a product of functions of them factors, so

$$M_{Z_n}(t) = E\Big[\prod_{i=1}^n e^{tY_i/\sqrt{n}}\Big] = \prod_{i=1}^n E\big[e^{tY_i/\sqrt{n}}\big] = \Big[M_Y\Big(\frac{t}{\sqrt{n}}\Big)\Big]^n.$$

(For discrete variables the product rule is the computation of $E[XY]$ in [[random-variables-expectation-and-variance|Random Variables, Expectation and Variance]] with $n$ factors in place of two: the joint probabilities of $n$ independent variables are products, so the $n$-fold sum of $\prod g_i(x_i)\prod P(X_i = x_i)$ splits into the product of $n$ single sums. For continuous variables it is the rule cited in [[normal-distribution|The Normal Distribution]].) The right side is finite whenever $\lvert t\rvert/\sqrt{n} < h\sigma$, so for every $n$ on the interval $\lvert t\rvert < h\sigma$.

**Step 3: expand near zero.** The claim is that

$$M_Y(s) = 1 + \frac{s^2}{2} + r(s), \qquad \frac{r(s)}{s^2} \to 0 \text{ as } s \to 0.$$

Taylor's theorem for the exponential function, with the remainder in Lagrange's form, gives for every real $x$

$$e^x = 1 + x + \frac{x^2}{2} + R(x), \qquad \lvert R(x)\rvert \le \frac{\lvert x\rvert^3 e^{\lvert x\rvert}}{6}.$$

Put $x = sY$ and take expected values. Since $E[Y] = 0$ and $E[Y^2] = 1$, linearity gives $M_Y(s) = 1 + s^2/2 + r(s)$ with $r(s) = E[R(sY)]$, and

$$\lvert r(s)\rvert \le \frac{\lvert s\rvert^3}{6}\,E\big[\lvert Y\rvert^3 e^{\lvert sY\rvert}\big].$$

It remains to bound the last expected value by a constant. Fix $c$ with $0 < c < h\sigma$. The function $y^3e^{-cy/2}$ is bounded on $y \ge 0$, say by $K$, so $\lvert Y\rvert^3 \le Ke^{c\lvert Y\rvert/2}$. For $\lvert s\rvert \le c/2$,

$$\lvert Y\rvert^3 e^{\lvert sY\rvert} \le Ke^{c\lvert Y\rvert/2}\,e^{c\lvert Y\rvert/2} = Ke^{c\lvert Y\rvert} \le K\big(e^{cY} + e^{-cY}\big),$$

and the expected value of the right side is $K\big(M_Y(c) + M_Y(-c)\big)$, finite by the assumption. Call it $B$. Then $\lvert r(s)\rvert \le B\lvert s\rvert^3/6$ for $\lvert s\rvert \le c/2$, so $\lvert r(s)\rvert/s^2 \le B\lvert s\rvert/6 \to 0$. This bound is where the extra assumption does its work.

**Step 4: take the limit.** Fix $t$ and let $a_n = t^2/(2n) + r(t/\sqrt{n})$, so that $M_{Z_n}(t) = (1 + a_n)^n$. Then $a_n \to 0$, and

$$n\,a_n = \frac{t^2}{2} + t^2\,\frac{r(t/\sqrt{n})}{(t/\sqrt{n})^2} \to \frac{t^2}{2}$$

(for $t = 0$ everything equals 1 trivially). For $t \ne 0$ the limit $t^2/2$ is positive, so $a_n$ is positive, and in particular not zero, for all large $n$. Since $\ln(1 + a)/a \to 1$ as $a \to 0$,

$$\ln M_{Z_n}(t) = n\ln(1 + a_n) = n a_n \cdot \frac{\ln(1 + a_n)}{a_n} \to \frac{t^2}{2},$$

so $M_{Z_n}(t) \to e^{t^2/2} = M_Z(t)$. By the continuity theorem, $P(Z_n \le z) \to \Phi(z)$ for every $z$. $\square$

**Where each hypothesis enters.** Independence is used once, in Step 2. Without it the generating function of the sum does not factor, and the shared-component example shows that the conclusion can fail. The finite variance fixes the $s^2/2$ term in Step 3, the only term that survives the limit. Every feature of the population beyond its mean and variance is in the remainder $r$, which vanishes. That is the precise sense in which the normal limit forgets the shape of the population.

**The exponential as a test case.** The exponential with mean 1 has $M_X(t) = \int_0^\infty e^{tx}e^{-x}\,dx = 1/(1 - t)$ for $t < 1$, so $Y = X - 1$ has $M_Y(t) = e^{-t}/(1 - t)$. At $t = 0.5$, the values of $[M_Y(0.5/\sqrt{n})]^n$ for $n$ = 1, 10, 100, 1,000 and 10,000 are 1.2131, 1.1502, 1.1381, 1.1347 and 1.1336, approaching $e^{0.125} = 1.1331$.

**Dropping the extra assumption.** This paragraph describes the general proof and does not give it; the proof is in Billingsley (1995, in its section on the central limit theorem, as the Lindeberg–Lévy theorem). Replace $e^{tY}$ by $e^{itY}$, with $i = \sqrt{-1}$. The resulting **characteristic function** exists for every distribution, because $\lvert e^{itY}\rvert = 1$. The general proof follows the same four steps, with Lévy's continuity theorem in place of Curtiss's and a Taylor expansion in Step 3 that needs only a finite second moment. The Cauchy distribution shows what happens without one. Its characteristic function is $e^{-\lvert t\rvert}$, which has no quadratic term at 0, and the characteristic function of the mean of $n$ Cauchy variables is $(e^{-\lvert t\rvert/n})^n = e^{-\lvert t\rvert}$ again (Grinstead and Snell, 1997, §10.3).

## Replacing sigma by s: Slutsky's theorem

The theorem standardizes the mean with the true $\sigma$. In practice $\sigma$ is unknown, and the statistic actually computed is

$$T_n = \frac{\bar{X}_n - \mu}{s_n/\sqrt{n}} = Z_n \cdot \frac{\sigma}{s_n},$$

where $s_n$ is the sample standard deviation and $Z_n$ the standardized mean of the theorem. For small samples its distribution is not normal: for a normal population it is Student's $t$ ([[confidence-intervals-for-a-mean|Confidence Intervals for a Mean: z and t]]). For large samples it has the same normal limit as $Z_n$. The reason is that the factor $\sigma/s_n$ settles at 1, and a factor that settles at 1 does not change a limit in distribution. The second half of that sentence is a theorem.

**Theorem (Slutsky).** Let $Z_n$ be random variables whose distribution functions converge to that of $Z$ at every point where the latter is continuous, and let $A_n$ and $B_n$ be random variables that converge in probability to constants $a$ and $b$. Then the distribution function of $A_nZ_n + B_n$ converges to that of $aZ + b$ at every point where the latter is continuous.

The general theorem is cited, not proved here: van der Vaart (1998, in its chapter on stochastic convergence, as Slutsky's lemma) proves the statements for a product and for a sum that combine to give it. What this article needs is the case $a = 1$, $b = 0$ with a normal limit, and that case is proved here in full, in three parts.

**Proposition 1 (a factor that settles at 1).** Let $Z_n$ be random variables with $P(Z_n \le z) \to \Phi(z)$ for every $z$, and let $R_n$ be positive random variables that converge in probability to 1. Then $P(R_nZ_n \le z) \to \Phi(z)$ for every $z$.

The idea: when $R_n$ is within $\varepsilon$ of 1, the event $R_nZ_n \le z$ is caught between two events about $Z_n$ alone, with cut-offs close to $z$, and $\Phi$ is continuous.

*Proof.* Fix $z$ and $\varepsilon$ with $0 < \varepsilon < 1$. Let $a$ be the smaller and $b$ the larger of the two numbers $z/(1 + \varepsilon)$ and $z/(1 - \varepsilon)$. Let $G_n$ be the event $\lvert R_n - 1\rvert \le \varepsilon$. On $G_n$, $R_n$ lies between $1 - \varepsilon$ and $1 + \varepsilon$, so $z/R_n$ lies between $a$ and $b$. Since $R_n > 0$, the event $R_nZ_n \le z$ is the event $Z_n \le z/R_n$. So on $G_n$,

$$Z_n \le a \quad\Longrightarrow\quad R_nZ_n \le z \quad\Longrightarrow\quad Z_n \le b.$$

The first implication says that the event $\{Z_n \le a\}$, apart from outcomes outside $G_n$, is contained in $\{R_nZ_n \le z\}$. The second says that $\{R_nZ_n \le z\}$, apart from outcomes outside $G_n$, is contained in $\{Z_n \le b\}$. Writing $q_n = P(\lvert R_n - 1\rvert > \varepsilon)$ for the probability of the outcomes outside $G_n$,

$$P(Z_n \le a) - q_n \ \le\ P(R_nZ_n \le z) \ \le\ P(Z_n \le b) + q_n.$$

As $n \to \infty$, $q_n \to 0$ because $R_n$ converges in probability to 1, and $P(Z_n \le a) \to \Phi(a)$ and $P(Z_n \le b) \to \Phi(b)$ by hypothesis. Now let $\eta > 0$. Because $\Phi$ is continuous and $a$ and $b$ both tend to $z$ as $\varepsilon \to 0$, we can choose $\varepsilon$ so small that $\Phi(a) > \Phi(z) - \eta$ and $\Phi(b) < \Phi(z) + \eta$. With that $\varepsilon$, the displayed inequality shows that for all large $n$

$$\Phi(z) - 2\eta \ <\ P(R_nZ_n \le z) \ <\ \Phi(z) + 2\eta.$$

Since $\eta$ was arbitrary, $P(R_nZ_n \le z) \to \Phi(z)$. $\square$

**Proposition 2 (the sample standard deviation settles at sigma).** Let $X_1, X_2, \ldots$ be independent with a common distribution that has mean $\mu$, variance $\sigma^2 > 0$ and a finite fourth moment $E[(X - \mu)^4]$. Then $s_n^2/\sigma^2$ converges in probability to 1, and so does $\sigma/s_n$.

The idea: $s_n^2$ is, up to a factor $n/(n - 1)$ and a small correction, the mean of the independent variables $(X_i - \mu)^2$, whose mean is $\sigma^2$, and the law of large numbers applies to that mean.

*Proof.* Write $V_n = \frac{1}{n}\sum_{i=1}^n (X_i - \mu)^2$. Expanding $(X_i - \bar{X}_n)^2 = \big((X_i - \mu) - (\bar{X}_n - \mu)\big)^2$ and summing over $i$, the cross term is $-2(\bar{X}_n - \mu)\sum(X_i - \mu) = -2n(\bar{X}_n - \mu)^2$, so

$$(n - 1)s_n^2 = \sum_{i=1}^n (X_i - \bar{X}_n)^2 = nV_n - n(\bar{X}_n - \mu)^2, \qquad s_n^2 = \frac{n}{n - 1}\Big(V_n - (\bar{X}_n - \mu)^2\Big).$$

The variables $(X_i - \mu)^2$ are independent, with mean $\sigma^2$ and variance $E[(X - \mu)^4] - \sigma^4$, finite by assumption. So the weak law of large numbers proved above applies to their mean: $V_n$ converges in probability to $\sigma^2$. It also applies to $\bar{X}_n$ itself. Now fix $\delta$ with $0 < \delta < 1$, and suppose that three things hold:

$$\lvert V_n - \sigma^2\rvert \le \frac{\delta\sigma^2}{3}, \qquad (\bar{X}_n - \mu)^2 \le \frac{\delta\sigma^2}{3}, \qquad \frac{n}{n - 1} \le 1 + \frac{\delta}{3}.$$

Then $V_n - (\bar{X}_n - \mu)^2$ lies between $\sigma^2(1 - 2\delta/3)$ and $\sigma^2(1 + \delta/3)$, and multiplying by $n/(n-1)$, which is between 1 and $1 + \delta/3$,

$$1 - \delta \ \le\ 1 - \frac{2\delta}{3} \ \le\ \frac{s_n^2}{\sigma^2} \ \le\ \Big(1 + \frac{\delta}{3}\Big)^2 = 1 + \frac{2\delta}{3} + \frac{\delta^2}{9} \ \le\ 1 + \delta.$$

The third condition holds for all large $n$. The first fails with a probability that tends to 0, by the law for $V_n$. The second fails exactly when $\lvert\bar{X}_n - \mu\rvert > \sigma\sqrt{\delta/3}$, also with a probability that tends to 0. So $P(\lvert s_n^2/\sigma^2 - 1\rvert > \delta) \to 0$, which is the first claim.

For the second, $\sigma/s_n = (s_n^2/\sigma^2)^{-1/2}$, and the function $u \mapsto u^{-1/2}$ is continuous at $u = 1$. So for every $\varepsilon > 0$ there is a $\delta$ between 0 and 1 such that $\lvert u - 1\rvert \le \delta$ implies $\lvert u^{-1/2} - 1\rvert \le \varepsilon$. Then $P(\lvert \sigma/s_n - 1\rvert > \varepsilon) \le P(\lvert s_n^2/\sigma^2 - 1\rvert > \delta) \to 0$. Here the ratio needs a definition when $s_n = 0$, which has positive probability when the draws come, with replacement, from a finite population: all $n$ draws can be the same person. Define $R_n = \sigma/s_n$ when $s_n > 0$ and $R_n = 1$ when $s_n = 0$. The event $s_n = 0$ is contained in the event $\lvert s_n^2/\sigma^2 - 1\rvert > \delta$ for every $\delta < 1$, so its probability tends to 0, and the inequality above holds for this $R_n$: outside the event $\lvert s_n^2/\sigma^2 - 1\rvert > \delta$, $s_n$ is positive and $\lvert R_n - 1\rvert \le \varepsilon$. $\square$

**Corollary (the central limit theorem with s).** Under the hypotheses of Proposition 2, and whenever the central limit theorem holds for $Z_n$,

$$\lim_{n \to \infty} P\left(\frac{\bar{X}_n - \mu}{s_n/\sqrt{n}} \le z\right) = \Phi(z) \quad \text{for every } z.$$

*Proof.* When $s_n > 0$, $T_n = R_nZ_n$ with the $R_n$ of Proposition 2. On the event $s_n = 0$, whose probability tends to 0, $T_n$ is undefined; give it the value $Z_n$ there, as $R_n = 1$ does, so that $T_n = R_nZ_n$ always. The choice does not matter: two events $A$ and $B$ that differ only on outcomes with $s_n = 0$ satisfy $\lvert P(A) - P(B)\rvert \le P(s_n = 0)$, so a change on events of vanishing probability does not alter a limit of probabilities. The central limit theorem gives $P(Z_n \le z) \to \Phi(z)$, Proposition 2 gives $R_n \to 1$ in probability, and Proposition 1 gives the conclusion. $\square$

**What is proved and what is cited.** The corollary is proved here for every population with a moment generating function finite near 0, since such a population has moments of every order (each power $\lvert y\rvert^k$ is bounded by a multiple of $e^{c\lvert y\rvert}$, as $\lvert y\rvert^3$ was in Step 3), so both the proof of the central limit theorem above and Proposition 2 apply. That covers sampling with replacement from every finite population, the two NHANES populations among them (the script's samples are drawn with replacement). For a population with only a finite variance the corollary is still true, by citation at two points: the central limit theorem itself, and the law of large numbers for $V_n$ without a finite fourth moment (both in Billingsley, 1995, in its treatments of the central limit theorem and of the laws of large numbers). Proposition 1 needs no change.

**The blood pressures as a test case.** The limit is the same with $s$ as with $\sigma$, but the approach to it differs. The script drew 10,000 samples from the blood pressures for each of 30 seeds and standardized each mean both ways (medians over the seeds):

| $n$ | With $\sigma$: above $+1.96$ | below $-1.96$ | With $s$: above $+1.96$ | below $-1.96$ | Both tails with $s$ |
|---|---|---|---|---|---|
| 30 | 0.0299 | 0.0195 | 0.0161 | 0.0496 | 0.0657 |
| 400 | 0.0263 | 0.0232 | 0.0211 | 0.0296 | 0.0507 |

At $n = 400$ the two-sided probability with $s$ is 5.07%, close to the limit of 5%. At $n = 30$ it is 6.57%, and the heavier tail has changed sides: with $\sigma$ the upper tail is too heavy, with $s$ the lower. That reversal is an observation from this experiment, not a result proved here. A reason consistent with it is that in a right-skewed population a sample with a low mean tends to have missed the large values, so its $s$ is small as well, which pushes $T_n$ further below zero. The tails with $\sigma$, by contrast, are close to what the Edgeworth term quoted earlier predicts, although that expansion was stated for continuous populations and the blood pressures are not one: with $\gamma = 1.038$ and $n = 30$ the term $\gamma(1 - z^2)\varphi(z)/(6\sqrt{n})$ at $z = \pm 1.96$ gives tails of 0.0302 above and 0.0198 below, against 0.0299 and 0.0195 simulated. In samples of 30, $s$ was more than 10% away from $\sigma$ in 57% of samples; in samples of 400, in 3.6%.

## A short history

The theorem grew out of the binomial distribution, and its conditions were sharpened over two centuries.

- Abraham de Moivre approximated binomial probabilities by the normal curve in the 1730s, using what is now called Stirling's formula for factorials (Grinstead and Snell, 1997, §9.1).
- Pierre-Simon Laplace extended the approximation to other probabilities of success and to sums of other kinds of errors in the early nineteenth century (Fischer, 2011).
- Aleksandr Lyapunov proved the theorem for independent variables with different distributions under a condition on their third moments, using characteristic functions (Fischer, 2011).
- Jarl Waldemar Lindeberg (1922) found the weaker condition that bears his name, which covers the identically distributed case with finite variance.
- Paul Lévy (1925) developed the characteristic function method into the form used in modern proofs, and the identically distributed theorem is named after both men.
- William Feller showed that Lindeberg's condition cannot be weakened when no term dominates (Fischer, 2011; Grinstead and Snell, 1997, §9.2).

The name is George Pólya's. His 1920 paper called it the "central" limit theorem, for its central place in probability theory (Pólya, 1920).

## Worked problems

The first problem is an exercise from the course text's chapter on the sampling distribution of the mean (Pagano, Gauvreau and Mattie, 2022), restated in our own words with its data. The other three are posed on this article's exponential population, on CRP and on the autoregressive sequence. The script named under "In Python" checks every number.

**Problem 1 (mean albumin levels in samples of 20).** *Among adults in the United States, the concentration of the protein albumin in cerebrospinal fluid is roughly symmetric, with mean 29.5 mg/100 ml and standard deviation 9.25 mg/100 ml. Samples of 20 are drawn repeatedly and the mean of each is computed. (a) Find the mean of the sample means. (b) Find their standard deviation, and its other name. (c) Compare it with the standard deviation of the albumin levels. (d) Describe the shape of the distribution of the sample means. (e) Find the proportion of sample means greater than 33 mg/100 ml. (f) Find the proportion less than 28 mg/100 ml. (g) Find the proportion between 29 and 31 mg/100 ml.*

*Solution.* (a) The sample mean is unbiased, so the sample means average $\mu = 29.5$ mg/100 ml.

(b) Their standard deviation is $\sigma/\sqrt{n} = 9.25/\sqrt{20} = 2.0684$ mg/100 ml. It is called the standard error of the mean.

(c) It is smaller than the standard deviation of individual levels by the factor $\sqrt{20} = 4.472$: means of 20 vary less than a quarter as much as single measurements.

(d) Approximately normal, by the central limit theorem. The problem does not say that albumin levels are normal, so the normal shape is an approximation and not exact. The approximation should be good at $n = 20$ because the population is described as roughly symmetric: its skewness $\gamma$ is near 0, so the skewness of the mean, $\gamma/\sqrt{20}$, is nearer still. The problem gives no third moment, so the error cannot be bounded with the Berry–Esseen inequality, and the answers to (e) to (g) carry that unquantified approximation.

(e) The z-score of 33 is $(33 - 29.5)/2.0684 = 1.692$, and $P(\bar{X} > 33) \approx 1 - \Phi(1.692) = 0.0453$.

(f) The z-score of 28 is $(28 - 29.5)/2.0684 = -0.725$, and $P(\bar{X} < 28) \approx \Phi(-0.725) = 0.2342$.

(g) The z-scores of 29 and 31 are $-0.242$ and $0.725$, and

$$P(29 < \bar{X} < 31) \approx \Phi(0.725) - \Phi(-0.242) = 0.7658 - 0.4045 = 0.3613.$$

So about 4.5% of the sample means exceed 33, about 23.4% fall below 28, and about 36.1% lie between 29 and 31.

**Problem 2 (an exponential mean, exactly and approximately).** *For the exponential population with mean 1, find the probability that the mean of 10 observations exceeds 1.5: exactly, by the normal approximation, and with the first Edgeworth correction.*

*Solution.* *Exactly.* The mean exceeds 1.5 when the sum of the 10 observations exceeds 15. The sum is the time of the 10th event of a Poisson process with rate 1, and that time is later than 15 exactly when at most 9 events have occurred by time 15. The number of events by time 15 is Poisson with mean 15, so

$$P(\bar{X} > 1.5) = \sum_{k=0}^{9} \frac{e^{-15}\,15^k}{k!} = 0.0699.$$

*Normal approximation.* The standard error is $1/\sqrt{10}$, so $z = (1.5 - 1)\sqrt{10} = 1.581$ and $1 - \Phi(1.581) = 0.0569$. The approximation is too small by nearly a fifth, on the side the right skew predicts.

*With the Edgeworth correction.* The expansion quoted above adds $\gamma(1 - z^2)\varphi(z)/(6\sqrt{n})$ to $\Phi(z)$. With $\gamma = 2$, $z = 1.581$ and $\varphi(1.581) = 0.1143$, the term is

$$\frac{2\,(1 - 2.5)(0.1143)}{6\sqrt{10}} = -0.0181,$$

so the distribution function is lowered by 0.0181 and the upper tail raised to $0.0569 + 0.0181 = 0.0750$. The correction has the right sign and overshoots the exact 0.0699: at $n = 10$ the terms of the expansion beyond the first still matter.

**Problem 3 (skewness and the Berry–Esseen bound).** *(a) Find the smallest sample size at which the mean of CRP values has skewness at most 0.5. (b) For the exponential population, compute the Berry–Esseen bound at $n = 400$ and compare it with the exact largest gap.*

*Solution.* (a) The skewness of the mean is $\gamma/\sqrt{n}$ with $\gamma = 7.8924$ to four decimals. It is at most 0.5 when $n \ge (7.8924/0.5)^2 = 249.2$, so the smallest sample size is 250: the skewness is 0.5002 at $n = 249$ and 0.4992 at $n = 250$.

(b) The bound is $C\rho/(\sigma^3\sqrt{n}) = 0.4748 \times 2.4146/\sqrt{400} = 0.0573$. The script computes the exact gap from the gamma distribution of the sum: 0.0066. The first Edgeworth term predicts $0.1330/\sqrt{400} = 0.0066$ as well. The bound is 8.62 times the true gap, the same factor as at the other sample sizes in the table: it guarantees an error below 0.0573 in every probability, where the true worst error is 0.0066.

**Problem 4 (the mean of four correlated observations).** *Four observations with variance 1 come from the autoregressive sequence of this article, with correlation $0.5^k$ between observations $k$ apart. Find the standard deviation of their mean, and compare it with the value for independent observations and with the large-sample ratio.*

*Solution.* Use the formula for the variance of the mean with $n = 4$ and $r = 0.5$. There are $2(4 - k)$ ordered pairs of positions $k$ apart: 6 pairs one apart, 4 pairs two apart and 2 pairs three apart. So

$$\operatorname{Var}(\bar{X}) = \frac{1}{16}\Big[4 + 2\big(3(0.5) + 2(0.25) + 1(0.125)\big)\Big] = \frac{4 + 2(2.125)}{16} = \frac{8.25}{16} = 0.515625.$$

The standard deviation is $\sqrt{0.515625} = 0.7181$. Independent observations would give $1/\sqrt{4} = 0.5$, so the correlation inflates the standard error by the factor 1.436. The factor grows with $n$: it is 1.685 at $n = 25$, 1.720 at $n = 100$, and tends to $\sqrt{3} = 1.732$. It is smaller for small $n$ because the weights $1 - k/n$ that multiply $r^k$ in $n\operatorname{Var}(\bar{X}) = 1 + 2\sum_k (1 - k/n)\,r^k$ are smaller: each observation has fewer neighbors to be correlated with.

## Summary

| Result | Statement |
|---|---|
| Lindeberg–Lévy | independent, identical, finite $\sigma^2$: $P\big(\frac{\bar{X} - \mu}{\sigma/\sqrt{n}} \le z\big) \to \Phi(z)$ |
| Working form | $\bar{X} \approx N(\mu, \sigma/\sqrt{n})$, $S_n \approx N(n\mu, \sigma\sqrt{n})$ |
| Skewness of the mean | $\gamma/\sqrt{n}$; $n = (\gamma/0.2)^2$ brings it to 0.2 |
| Berry–Esseen | $\sup_z \lvert F_n(z) - \Phi(z)\rvert \le C\rho/(\sigma^3\sqrt{n})$, $\rho = E\lvert X - \mu\rvert^3$, $0.4097 \le C < 0.4748$ |
| Normal MGF | $E[e^{tZ}] = e^{t^2/2}$ |
| Weak law of large numbers | $P(\lvert\bar{X}_n - \mu\rvert \ge \varepsilon) \le \sigma^2/(n\varepsilon^2) \to 0$ |
| With $s$ for $\sigma$ (Slutsky) | $P\big(\frac{\bar{X} - \mu}{s/\sqrt{n}} \le z\big) \to \Phi(z)$ |
| Fails | infinite variance (Cauchy: mean of $n$ is Cauchy); a shared component; dependence changes the standard error |

## What we have learned

The central limit theorem makes the standardized mean of independent observations with finite variance approximately normal, whatever the population looks like. It says nothing about the data themselves and gives no sample size. Speed depends on skewness, which falls only as $\gamma/\sqrt{n}$: means of 30 blood pressures are close to normal, and means of 30 CRP values are not. One-sided tail probabilities converge more slowly than two-sided ones. With infinite variance or a shared component, the theorem fails outright, and ordinary correlation changes the standard error. The theorem is proved here for every population with a moment generating function and cited in general; the limit is unchanged when $\sigma$ is replaced by $s$.

With the sampling distribution of the mean in hand, the course can turn it around. If a sample mean lands within about two standard errors of $\mu$ in 95% of samples, then $\mu$ lies within two standard errors of the sample mean in those samples. That observation is the confidence interval, and the next unit begins with it in [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]].

## In Python

The exact distribution of an exponential mean, and a simulation for any population:

```python
import numpy as np
from scipy import stats

n = 30
# exponential with mean 1: the sum of n values is gamma(n); P(Z > 1.96) exactly
print(stats.gamma.sf(n + 1.96 * np.sqrt(n), a=n))    # about 0.0340
print(stats.gamma.cdf(n - 1.96 * np.sqrt(n), a=n))   # about 0.0140

# simulation from a finite population pop (any array of values)
rng = np.random.default_rng(0)
pop = rng.lognormal(size=5000)
means = rng.choice(pop, (10_000, n)).mean(axis=1)
z = (means - pop.mean()) / (pop.std() / np.sqrt(n))
print((z > 1.96).mean(), (z < -1.96).mean(), stats.skew(means))
```

Every number in this article is computed by `tools/experiments/applied-statistics/central-limit-theorem.py` in the site's repository, which downloads the NHANES files from the CDC and checks their checksums; the figures are drawn by `tools/figures/central-limit-theorem.py`.

## References

- Berry, A. C. (1941). The accuracy of the Gaussian approximation to the sum of independent variates. *Transactions of the American Mathematical Society*, 49(1), 122–136.
- Billingsley, P. (1995). *Probability and Measure* (3rd ed.). Wiley. The law of large numbers for independent identically distributed variables with a finite mean; the section on the central limit theorem (the Lindeberg–Lévy theorem, and a central limit theorem for dependent variables).
- Curtiss, J. H. (1942). A note on the theory of moment generating functions. *Annals of Mathematical Statistics*, 13(4), 430–433.
- Esseen, C.-G. (1942). On the Liapounoff limit of error in the theory of probability. *Arkiv för Matematik, Astronomi och Fysik*, 28A(9), 1–19.
- Esseen, C.-G. (1956). A moment inequality with an application to the central limit theorem. *Skandinavisk Aktuarietidskrift*, 39, 160–170.
- Feller, W. (1971). *An Introduction to Probability Theory and Its Applications*, Vol. II (2nd ed.). Wiley. Chapter XVI (Edgeworth expansions).
- Fischer, H. (2011). *A History of the Central Limit Theorem: From Classical to Modern Probability Theory*. Springer.
- Gnedenko, B. V., and Kolmogorov, A. N. (1954). *Limit Distributions for Sums of Independent Random Variables*. Addison-Wesley.
- Grinstead, C. M., and Snell, J. L. (1997). *Introduction to Probability* (2nd rev. ed.). American Mathematical Society. §9.1–9.3 (the central limit theorem and its history) and §10.3 (the moment generating function proof and the Cauchy average).
- Lévy, P. (1925). *Calcul des probabilités*. Gauthier-Villars, Paris.
- Lindeberg, J. W. (1922). Eine neue Herleitung des Exponentialgesetzes in der Wahrscheinlichkeitsrechnung. *Mathematische Zeitschrift*, 15, 211–225.
- National Center for Health Statistics (2020a). *National Health and Nutrition Examination Survey 2017–2018*: Demographic Variables and Sample Weights (DEMO_J) and Blood Pressure (BPX_J) data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- National Center for Health Statistics (2020b). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation: High-Sensitivity C-Reactive Protein (HSCRP_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/HSCRP_J.htm
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Pólya, G. (1920). Über den zentralen Grenzwertsatz der Wahrscheinlichkeitsrechnung und das Momentenproblem. *Mathematische Zeitschrift*, 8, 171–181.
- Shevtsova, I. (2011). On the absolute constants in the Berry–Esseen type inequalities for identically distributed summands. arXiv:1111.6554.
- van der Vaart, A. W. (1998). *Asymptotic Statistics*. Cambridge University Press. The chapter on stochastic convergence (Slutsky's lemma).
