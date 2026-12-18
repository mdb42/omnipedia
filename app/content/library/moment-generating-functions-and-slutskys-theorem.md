---
title: Moment Generating Functions and Slutsky's Theorem
summary: The proofs behind the normal limit of a sample mean. The weak law of large numbers, proved from Chebyshev's inequality; the limit theorem for the standardized mean, proved with moment generating functions for every population that has one, with an exact list of what is assumed, proved and cited; and Slutsky's theorem, with the case proved that lets the sample standard deviation s replace sigma. Checked on the exponential distribution and on NHANES blood pressures. Worked problems on the moment generating function of a binomial count and its normal limit, a sample size from Chebyshev's inequality against the normal approximation, and the coverage of the interval with s for an exponential population.
tags: statistics, biostatistics, moment generating function, Slutsky's theorem, law of large numbers, Chebyshev's inequality, convergence in probability, convergence in distribution, sampling distribution, NHANES
parent: sampling-distributions
---

This article proves three results behind the normal limit of a sample mean. First, the weak law of large numbers: for independent observations with mean $\mu$ and finite variance $\sigma^2$, $P(\lvert\bar{X}_n - \mu\rvert \ge \varepsilon) \le \sigma^2/(n\varepsilon^2) \to 0$, by Chebyshev's inequality. Second, the central limit theorem $P(Z_n \le z) \to \Phi(z)$, proved with moment generating functions for every population whose moment generating function is finite near 0, which includes every finite population sampled with replacement; only Curtiss's continuity and uniqueness theorems are cited, and the finite-variance case is cited. Third, the case of Slutsky's theorem that lets $s$ replace $\sigma$ without changing the limit. On NHANES blood pressures, means standardized with $s$ fell outside $\pm 1.96$ in 6.57% of samples of 30 and 5.07% of samples of 400.

Draw 400 adults at random, with replacement, from the 5,247 adults with a blood pressure reading in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018 (National Center for Health Statistics, 2020), and standardize their mean with the sample standard deviation $s$. The result falls outside $\pm 1.96$ in 5.07% of samples, close to the 5% of the normal curve, although the blood pressures are skewed and $s$ is only an estimate. Why does the normal curve appear, and why does it survive the replacement of $\sigma$ by $s$? Because of two theorems, both proved here: the limit theorem for a standardized mean, proved for every population that has a moment generating function, and the case of Slutsky's theorem that covers a factor settling at 1.

[[central-limit-theorem|The Central Limit Theorem]] states the first of them, measures how fast it works and shows where it fails. For independent observations $X_1, X_2, \ldots$ with a common distribution of mean $\mu$ and finite variance $\sigma^2 > 0$, and $\bar{X}_n$ their mean, the standardized mean

$$Z_n = \frac{\bar{X}_n - \mu}{\sigma/\sqrt{n}}$$

satisfies $P(Z_n \le z) \to \Phi(z)$ for every $z$, where $\Phi$ is the standard normal distribution function. That is the Lindeberg–Lévy theorem, and its kind of convergence is called convergence in distribution. This article holds the proofs that article refers to.

First we prove the weak law of large numbers: the sample mean settles at $\mu$. Then we prove the limit theorem under one extra assumption, with moment generating functions. Finally we state Slutsky's theorem and prove the case that replaces $\sigma$ by $s$. Four worked problems at the end apply the results to a binomial count, the blood pressures and the exponential distribution. The article assumes [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]], [[normal-distribution|The Normal Distribution]] and the expectation rules of [[random-variables-expectation-and-variance|Random Variables, Expectation and Variance]].

## The mean settles at mu

### The law of large numbers

The standard deviation of a sample mean, $\sigma/\sqrt{n}$, goes to zero as the sample grows, so the mean settles at $\mu$. Here is the precise statement. A sequence of random variables $W_n$ **converges in probability** to a constant $c$ if, for every $\varepsilon > 0$, $P(\lvert W_n - c\rvert \ge \varepsilon) \to 0$ as $n \to \infty$.

**Theorem (weak law of large numbers).** Let $X_1, X_2, \ldots$ be independent random variables with a common mean $\mu$ and a common finite variance $\sigma^2$. Then $\bar{X}_n$ converges in probability to $\mu$: for every $\varepsilon > 0$,

$$P\big(\lvert \bar{X}_n - \mu\rvert \ge \varepsilon\big) \le \frac{\sigma^2}{n\varepsilon^2} \to 0.$$

The idea: the variance of the mean, $\sigma^2/n$, goes to zero, and a variable with a small variance is rarely far from its mean.

*Proof.* The second half of the idea is **Chebyshev's inequality**: a random variable $W$ with mean $m$ and variance $v$ satisfies $P(\lvert W - m\rvert \ge \varepsilon) \le v/\varepsilon^2$. ([[standard-scores-chebyshevs-inequality-and-grouped-data|Standard Scores, Chebyshev's Inequality and Grouped Data]] proves it for a list of values; the proof for a random variable is the same idea; [[probability-inequalities|Probability Inequalities: Markov, Chebyshev, Jensen and Cauchy–Schwarz]] gives the general statement, the case of equality and a one-sided form.) Let $I$ be the indicator of the event $\lvert W - m\rvert \ge \varepsilon$, equal to 1 when the event occurs and 0 otherwise. Then $(W - m)^2 \ge \varepsilon^2 I$ always: when the event occurs the left side is at least $\varepsilon^2$, and when it does not the right side is 0. The difference $(W - m)^2 - \varepsilon^2 I$ is a variable that is never negative, so its expected value is not negative, and by linearity

$$v = E\big[(W - m)^2\big] \ \ge\ \varepsilon^2 E[I] = \varepsilon^2\,P(\lvert W - m\rvert \ge \varepsilon).$$

Now take $W = \bar{X}_n$, which has mean $\mu$ and variance $\sigma^2/n$ by [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]]. $\square$

For the blood pressures, with $\sigma^2 = 405.01$, the bound says that a mean of 400 adults misses $\mu$ by 2 mm Hg or more with probability at most $405.01/(400 \times 4) = 0.253$. The script's samples did so 4.6% of the time (median of 30 seeds, 10,000 samples each), and the normal approximation gives 4.7%. The inequality is crude, since it must hold for every distribution, but it is enough to prove the law.

The law holds under weaker conditions than the proof uses. The mean of independent observations with a common distribution converges to $\mu$ whenever the mean $\mu$ exists, with no assumption on the variance, and it does so in a stronger sense, the strong law of large numbers. Those results are cited, not proved here (Billingsley, 1995, in its treatment of the laws of large numbers). [[laws-of-large-numbers|The Laws of Large Numbers]] proves the weak law under a finite mean alone and the strong law under a finite fourth moment, and cites the strong law in general.

## Why it is true: a proof for populations with a moment generating function

The proof of the Lindeberg–Lévy theorem in full generality uses characteristic functions and a continuity theorem from analysis (Billingsley, 1995, in its section on the central limit theorem). The argument below follows the approach that Grinstead and Snell (1997, §10.3) sketch for bounded variables, using moment generating functions instead; the remainder estimate in Step 3 is given here in full, for any population whose moment generating function is finite near 0. It is a complete proof under one extra assumption, with one theorem cited. To be exact about what is done:

- **Assumed**, beyond the hypotheses of the theorem: the population has a moment generating function that is finite near 0, as defined in the next paragraph.
- **Proved**: the full conclusion of the theorem, $P(Z_n \le z) \to \Phi(z)$ for every $z$, for every such population.
- **Cited, not proved**: the continuity theorem for moment generating functions (Curtiss, 1942, Theorems 1 and 3), stated below. Every other step is derived here.

Here is the plan in one sentence. The moment generating function of the standardized mean is the $n$th power of one observation's, evaluated at $t/\sqrt{n}$, and expanding it near zero shows that the power tends to $e^{t^2/2}$, the normal's.

**The extra assumption.** The **moment generating function** of a random variable $X$ is $M_X(t) = E[e^{tX}]$. Assume it is finite for all $t$ in some interval $(-h, h)$ around 0. This is stronger than a finite variance. It implies that all moments of $X$ are finite, and it fails for some distributions whose variance is finite, such as the lognormal. It holds for the exponential (for $t < 1$), the normal, and every bounded variable, including a draw from any finite population. (The theorem's hypothesis of independent draws then means sampling with replacement.)

**The cited theorem.** The **continuity theorem** (Curtiss, 1942, Theorem 3, with the uniqueness Theorem 1): if the $M_{Z_n}$ are finite on a common interval around 0 for all large $n$, and $M_{Z_n}(t) \to M_Z(t)$ for every $t$ in that interval, where $M_Z$ is the moment generating function of a random variable $Z$ and is finite there, then $P(Z_n \le z) \to P(Z \le z)$ at every $z$ where the distribution function of $Z$ is continuous. For a normal limit that is every $z$. The proof below meets the first condition in Step 2, which shows that $M_{Z_n}$ is finite on the same interval $\lvert t\rvert < h\sigma$ for every $n$. A separate result stands behind the statement, the uniqueness theorem: a moment generating function that is finite near 0 determines the distribution. Without it the limit could not be identified from $M_Z$. Both theorems are cited, and the rest is elementary. [[moment-generating-and-characteristic-functions|Moment Generating and Characteristic Functions]] sets both in the general theory; it cites them as well, and proves the uniqueness theorem for variables with finitely many values.

**Step 1: the target.** For a standard normal $Z$, completing the square in the exponent,

$$M_Z(t) = \int_{-\infty}^{\infty} e^{tz}\,\frac{e^{-z^2/2}}{\sqrt{2\pi}}\,dz = e^{t^2/2}\int_{-\infty}^{\infty} \frac{e^{-(z - t)^2/2}}{\sqrt{2\pi}}\,dz = e^{t^2/2},$$

because the last integrand is the normal density with mean $t$, which integrates to 1 ([[normal-distribution|The Normal Distribution]] proves it).

**Step 2: independence turns a sum into a power.** Standardize each observation, $Y_i = (X_i - \mu)/\sigma$, so that $E[Y_i] = 0$ and $E[Y_i^2] = 1$, and write the standardized mean as

$$Z_n = \frac{\bar{X} - \mu}{\sigma/\sqrt{n}} = \frac{1}{\sqrt{n}}\sum_{i=1}^n Y_i.$$

The standardized observation has a moment generating function too: $M_Y(t) = E[e^{t(X - \mu)/\sigma}] = e^{-\mu t/\sigma}M_X(t/\sigma)$, which is finite for $\lvert t\rvert < h\sigma$. For independent variables the expected value of a product of functions of them factors ([[expectation-variance-and-covariance|Expectation, Variance and Covariance]], Theorem 5), so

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

**Where each hypothesis enters.** Independence is used once, in Step 2. Without it the generating function of the sum does not factor, and the shared-component example of [[central-limit-theorem|The Central Limit Theorem]] shows that the conclusion can fail. The finite variance fixes the $s^2/2$ term in Step 3, the only term that survives the limit. Every feature of the population beyond its mean and variance is in the remainder $r$, which vanishes. That is the precise sense in which the normal limit forgets the shape of the population.

**The exponential as a test case.** The exponential with mean 1 has $M_X(t) = \int_0^\infty e^{tx}e^{-x}\,dx = 1/(1 - t)$ for $t < 1$, so $Y = X - 1$ has $M_Y(t) = e^{-t}/(1 - t)$. At $t = 0.5$, the values of $[M_Y(0.5/\sqrt{n})]^n$ for $n$ = 1, 10, 100, 1,000 and 10,000 are 1.2131, 1.1502, 1.1381, 1.1347 and 1.1336, approaching $e^{0.125} = 1.1331$.

**Dropping the extra assumption.** This paragraph describes the general proof and does not give it; the proof is in Billingsley (1995, in its section on the central limit theorem, as the Lindeberg–Lévy theorem). Replace $e^{tY}$ by $e^{itY}$, with $i = \sqrt{-1}$. The resulting **characteristic function** exists for every distribution, because $\lvert e^{itY}\rvert = 1$. The general proof follows the same four steps, with Lévy's continuity theorem in place of Curtiss's and a Taylor expansion in Step 3 that needs only a finite second moment. The Cauchy distribution shows what happens without one. Its characteristic function is $e^{-\lvert t\rvert}$, which has no quadratic term at 0, and the characteristic function of the mean of $n$ Cauchy variables is $(e^{-\lvert t\rvert/n})^n = e^{-\lvert t\rvert}$ again (Grinstead and Snell, 1997, §10.3). [[proof-of-the-central-limit-theorem|Convergence in Distribution and the Proof of the Central Limit Theorem]] gives the general proof in full, for every population with a finite variance, apart from two theorems on characteristic functions that it cites.

## Replacing sigma by s: Slutsky's theorem

The theorem standardizes the mean with the true $\sigma$. In practice $\sigma$ is unknown, and the statistic actually computed is

$$T_n = \frac{\bar{X}_n - \mu}{s_n/\sqrt{n}} = Z_n \cdot \frac{\sigma}{s_n},$$

where $s_n$ is the sample standard deviation and $Z_n$ the standardized mean of the theorem. For small samples its distribution is not normal: for a normal population it is Student's $t$ ([[chi-squared-and-t-distributions|The Chi-Squared and t Distributions]]). For large samples it has the same normal limit as $Z_n$. The reason is that the factor $\sigma/s_n$ settles at 1, and a factor that settles at 1 does not change a limit in distribution. The second half of that sentence is a theorem.

**Theorem (Slutsky).** Let $Z_n$ be random variables whose distribution functions converge to that of $Z$ at every point where the latter is continuous, and let $A_n$ and $B_n$ be random variables that converge in probability to constants $a$ and $b$. Then the distribution function of $A_nZ_n + B_n$ converges to that of $aZ + b$ at every point where the latter is continuous.

The general theorem is not proved here: it is proved in [[proof-of-the-central-limit-theorem|Convergence in Distribution and the Proof of the Central Limit Theorem]], and van der Vaart (1998, Chapter 2, "Stochastic Convergence") is the textbook reference for it. What this article needs is the case $a = 1$, $b = 0$ with a normal limit, and that case is proved here in full, in three parts. The general form is also the step that carries a normal limit from an estimate to a smooth function of it, such as a log odds ratio, in [[delta-method|The Delta Method]].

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

**What is proved and what is cited.** The corollary is proved here for every population with a moment generating function finite near 0, since such a population has moments of every order (each power $\lvert y\rvert^k$ is bounded by a multiple of $e^{c\lvert y\rvert}$, as $\lvert y\rvert^3$ was in Step 3), so both the proof of the central limit theorem above and Proposition 2 apply. That covers sampling with replacement from every finite population, the two NHANES populations among them (the script's samples are drawn with replacement). For a population with only a finite variance the corollary is still true, by citation at two points: the central limit theorem itself, and the law of large numbers for $V_n$ without a finite fourth moment (both in Billingsley, 1995, in its treatments of the central limit theorem and of the laws of large numbers). Proposition 1 needs no change. [[proof-of-the-central-limit-theorem|Convergence in Distribution and the Proof of the Central Limit Theorem]] proves that general case as its Corollary 1, with a weak law that needs only a finite mean in place of Proposition 2, and it also proves the general form of Slutsky's theorem cited above.

**The blood pressures as a test case.** The limit is the same with $s$ as with $\sigma$, but the approach to it differs. The script drew 10,000 samples from the blood pressures for each of 30 seeds and standardized each mean both ways (medians over the seeds):

| $n$ | With $\sigma$: above $+1.96$ | below $-1.96$ | With $s$: above $+1.96$ | below $-1.96$ | Both tails with $s$ |
|---|---|---|---|---|---|
| 30 | 0.0300 | 0.0195 | 0.0161 | 0.0496 | 0.0657 |
| 400 | 0.0264 | 0.0233 | 0.0211 | 0.0296 | 0.0507 |

At $n = 400$ the two-sided probability with $s$ is 5.07%, close to the limit of 5%. At $n = 30$ it is 6.57%, and the heavier tail has changed sides: with $\sigma$ the upper tail is too heavy, with $s$ the lower. That reversal is an observation from this experiment, not a result proved here. A reason consistent with it is that in a right-skewed population a sample with a low mean tends to have missed the large values, so its $s$ is small as well, which pushes $T_n$ further below zero. ([[normal-sampling-theory|Sampling Distributions from the Normal: Chi-Squared, t and F]] proves the dependence that this reason relies on: the sample mean and variance have covariance $\mu_3/n$, with $\mu_3$ the population's third central moment, and their correlation does not shrink as $n$ grows.) The tails with $\sigma$, by contrast, are close to what the Edgeworth term quoted in [[central-limit-theorem|The Central Limit Theorem]] predicts, although that expansion was stated for continuous populations and the blood pressures are not one: with $\gamma = 1.038$ and $n = 30$ the term $\gamma(1 - z^2)\varphi(z)/(6\sqrt{n})$ at $z = \pm 1.96$ gives tails of 0.0302 above and 0.0198 below, against 0.0300 and 0.0195 simulated. In samples of 30, $s$ was more than 10% away from $\sigma$ in 57% of samples; in samples of 400, in 3.6%.

## Worked problems

None of these problems is from the course text. They are posed here on the course's own data, the obese adults of [[binomial-distribution|The Binomial Distribution]] and this unit's blood pressures, and on the exponential distribution. The script `tools/experiments/applied-statistics/moment-generating-functions-and-slutskys-theorem.py` in the site's repository checks every number in this section. Decimals are rounded from unrounded values. The simulations in Problems 3 and 4 use 30 seeds of 10,000 samples each and report the median over the seeds. Such a median can fall exactly half-way between two four-place values (0.91745, say); the script computes it exactly from the counts and rounds it up.

**Problem 1 (the moment generating function of a binomial count).** *Of the 5,107 adults of [[binomial-distribution|The Binomial Distribution]], 2,099 are obese, a share $p = 0.4110$. Ten adults are drawn with replacement, and $X$ is the number who are obese. (a) Find the moment generating function of the indicator of obesity for one draw. (b) Find the moment generating function of $X$. (c) Recover the mean and the variance of $X$ by differentiating it.*

*Solution.* Write $q = 1 - p = 0.5890$.

(a) The indicator $X_1$ of one draw is 1 with probability $p$ and 0 with probability $q$. The moment generating function is the expected value of the function $e^{tX_1}$ of $X_1$, so

$$M_{X_1}(t) = E\big[e^{tX_1}\big] = q\,e^{t \cdot 0} + p\,e^{t \cdot 1} = q + pe^t,$$

which is finite for every $t$.

(b) The count is the sum $X = X_1 + \cdots + X_{10}$ of the ten indicators, and $e^{tX}$ is the product of the ten factors $e^{tX_i}$. The draws are with replacement, so the indicators are independent, and each has the function found in (a). By the factorization of Step 2 (for independent variables the expected value of a product is the product of the expected values),

$$M_X(t) = \prod_{i=1}^{10} E\big[e^{tX_i}\big] = (q + pe^t)^{10} = (0.5890 + 0.4110\,e^t)^{10}.$$

(c) First, why derivatives at 0 give moments. $X$ takes finitely many values, so $M_X(t) = \sum_x e^{tx}\,P(X = x)$ is a finite sum, and a finite sum is differentiated term by term:

$$M_X'(t) = \sum_x x\,e^{tx}\,P(X = x), \qquad M_X''(t) = \sum_x x^2 e^{tx}\,P(X = x).$$

At $t = 0$ every factor $e^{tx}$ is 1, so $M_X'(0) = E[X]$ and $M_X''(0) = E[X^2]$. Now differentiate the closed form, writing $n = 10$. By the chain rule,

$$M_X'(t) = n\,pe^t\,(q + pe^t)^{n-1}, \qquad M_X'(0) = np\,(q + p)^{n-1} = np = 10 \times 0.4110 = 4.1100.$$

By the product rule and the chain rule again,

$$M_X''(t) = n\,pe^t\,(q + pe^t)^{n-1} + n(n - 1)\,p^2e^{2t}\,(q + pe^t)^{n-2}, \qquad M_X''(0) = np + n(n - 1)p^2.$$

With the numbers, $E[X^2] = 4.1100 + 90 \times 0.1689 = 4.1100 + 15.2032 = 19.3133$ (each value is computed before rounding). The variance is

$$\operatorname{Var}(X) = M_X''(0) - \big(M_X'(0)\big)^2 = np + n(n - 1)p^2 - n^2p^2 = np - np^2 = np(1 - p),$$

and numerically $19.3133 - 4.1100^2 = 19.3133 - 16.8925 = 2.4208$, which is $10 \times 0.4110 \times 0.5890$. These are the mean $np$ and variance $np(1 - p)$ that [[binomial-distribution|The Binomial Distribution]] proves by two other routes. For a single draw, $n = 1$, the same formulas give mean $p$ and variance $p(1 - p) = 0.2421$. The script confirms that $(q + pe^t)^{10}$ equals $\sum_x e^{tx}P(X = x)$ summed over the binomial probabilities, and checks both derivatives against finite differences.

**Problem 2 (the limit of Step 4, computed for a binomial count).** *Let $X$ be the number of obese adults among $n$ drawn with replacement, as in Problem 1, and let $Z_n = (X - np)/\sqrt{npq}$ be the standardized count. (a) Find $M_{Z_n}(t)$. (b) Compute it at $t = 1$ and $t = 0.5$ for $n$ = 1, 10, 100 and 1,000, and compare with $e^{t^2/2}$. (c) Identify the remainder $r$ of Step 3 and show how it vanishes in these numbers.*

*Solution.* (a) Standardize one indicator: $Y_i = (X_i - p)/\sqrt{pq}$. When $X_i = 0$ its value is $-p/\sqrt{pq} = -\sqrt{p/q}$, and when $X_i = 1$ it is $q/\sqrt{pq} = \sqrt{q/p}$. Write $u = \sqrt{p/q} = 0.8353$ and $v = \sqrt{q/p} = 1.1971$. So $Y_i$ is $-u$ with probability $q$ and $v$ with probability $p$. It is standardized: $E[Y_i] = -uq + vp = -\sqrt{pq} + \sqrt{pq} = 0$ and $E[Y_i^2] = u^2q + v^2p = p + q = 1$. Its moment generating function is

$$M_Y(s) = q\,e^{-us} + p\,e^{vs}.$$

The standardized count is $Z_n = \big(\sum X_i - np\big)/\sqrt{npq} = \frac{1}{\sqrt{n}}\sum Y_i$, so by Step 2

$$M_{Z_n}(t) = \Big[M_Y\Big(\frac{t}{\sqrt{n}}\Big)\Big]^n = \Big[q\,e^{-ut/\sqrt{n}} + p\,e^{vt/\sqrt{n}}\Big]^n.$$

(b) The limits are $e^{1/2} = 1.6487$ at $t = 1$ and $e^{1/8} = 1.1331$ at $t = 0.5$. The last two columns of the table give $M_{Z_n}(t)$; the other three are for $t = 1$ and are explained in (c).

| $n$ | $n\,a_n$ at $t = 1$ | $n\,r(1/\sqrt{n})$ | $0.0603/\sqrt{n}$ | $M_{Z_n}(1)$ | $M_{Z_n}(0.5)$ |
|---|---|---|---|---|---|
| 1 | 0.6161 | 0.1161 | 0.0603 | 1.6161 | 1.1357 |
| 10 | 0.5240 | 0.0240 | 0.0191 | 1.6665 | 1.1353 |
| 100 | 0.5065 | 0.0065 | 0.0060 | 1.6574 | 1.1339 |
| 1,000 | 0.5020 | 0.0020 | 0.0019 | 1.6517 | 1.1334 |
| Limit | 0.5 | 0 | 0 | 1.6487 | 1.1331 |

At $t = 1$ the differences from the limit are $-0.0326$, 0.0178, 0.0086 and 0.0030. The value for $n = 1$ lies below the limit and the others above it, so the approach is not monotone. Between the tabulated sample sizes the value rises to its largest, 1.6667, at $n = 8$ and falls from there on. At $t = 0.5$ the four tabulated values fall, and at $n$ = 1,000 the difference is 0.0003, but here too the sequence first rises, from 1.1357 at $n = 1$ to 1.1362 at $n = 2$, and falls from there on. The rise and the fall are observations: the script checks them for every $n$ up to 10,000, and Step 4 proves only the limit.

(c) Step 4 writes $M_{Z_n}(t) = (1 + a_n)^n$ with $a_n = t^2/(2n) + r(t/\sqrt{n})$, and needs $n\,a_n \to t^2/2$. At $t = 1$ that is $n\,a_n = \frac{1}{2} + n\,r(1/\sqrt{n}) \to \frac{1}{2}$, and the second column shows it: 0.6161, 0.5240, 0.5065, 0.5020. The third column is the part that must vanish. It is $r(s)/s^2$ at $s = 1/\sqrt{n}$, the very ratio that Step 3 proves tends to 0.

For this population the remainder can be written out. $M_Y(s)$ is a sum of two exponential functions, each equal to its power series, so collecting the powers of $s$ gives

$$M_Y(s) = \sum_{k=0}^{\infty} \big(q(-u)^k + p\,v^k\big)\frac{s^k}{k!} = \sum_{k=0}^{\infty} E[Y^k]\,\frac{s^k}{k!} = 1 + 0 + \frac{s^2}{2} + \frac{E[Y^3]}{6}s^3 + \cdots.$$

So $r(s)$ begins with the term $E[Y^3]s^3/6$, where

$$E[Y^3] = -u^3q + v^3p = \frac{-p^2 + q^2}{\sqrt{pq}} = \frac{(q - p)(q + p)}{\sqrt{pq}} = \frac{q - p}{\sqrt{pq}} = 0.3618,$$

using $u^3q = p^2/\sqrt{pq}$ and $v^3p = q^2/\sqrt{pq}$. At $s = 1/\sqrt{n}$ the first term of $n\,r(1/\sqrt{n})$ is therefore $E[Y^3]/(6\sqrt{n}) = 0.0603/\sqrt{n}$, the fourth column. The third column approaches it as $n$ grows, 0.0020 against 0.0019 at $n$ = 1,000, and both go to 0 at the rate $1/\sqrt{n}$. Everything about the population beyond its mean and variance, here its skewness 0.3618, sits in that vanishing column.

Since $M_{Z_n}(t) \to e^{t^2/2}$ for every $t$ by Step 4, the continuity theorem gives $P(Z_n \le z) \to \Phi(z)$. That is the normal approximation to the binomial distribution, whose accuracy [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]] measures. The script also computes $E[e^{tZ_n}]$ directly from the binomial probabilities for each $n$ in the table and finds the same values.

**Problem 3 (a sample size from Chebyshev's inequality).** *Adults are drawn with replacement from the 5,247 blood pressures, which have $\sigma^2 = 405.01$ (405.0051 to four places). How large must $n$ be for the sample mean to be within 2 mm Hg of $\mu$ with probability at least 0.95? Answer (a) with the bound of the weak law and (b) with the normal approximation, and (c) explain why the answers differ.*

*Solution.* (a) The weak law gives $P(\lvert\bar{X}_n - \mu\rvert \ge 2) \le \sigma^2/(4n)$. The bound is at most 0.05 when

$$n \ \ge\ \frac{\sigma^2}{0.05 \times 4} = \frac{405.0051}{0.2} = 2{,}025.03,$$

so the smallest sample size the bound allows is $n$ = 2,026. For that $n$ and every larger one, the mean misses $\mu$ by 2 mm Hg or more with probability at most 0.05, and so is within 2 mm Hg with probability at least 0.95.

(b) By the limit theorem, $Z_n = (\bar{X}_n - \mu)/(\sigma/\sqrt{n})$ is approximately standard normal. The mean misses by 2 or more exactly when $\lvert Z_n\rvert \ge 2\sqrt{n}/\sigma$, so

$$P\big(\lvert\bar{X}_n - \mu\rvert \ge 2\big) \approx 2\Big(1 - \Phi\Big(\frac{2\sqrt{n}}{\sigma}\Big)\Big),$$

and the right side is 0.05 when $2\sqrt{n}/\sigma = 1.96$. With $\sigma = 20.125$,

$$n = \Big(\frac{1.96\,\sigma}{2}\Big)^2 = \frac{3.8416 \times 405.0051}{4} = 388.97,$$

so $n = 389$. At that sample size the standard error is 1.0204 mm Hg, 2 mm Hg is 1.9601 standard errors, and the approximate probability of a miss is 0.0500. The script's samples of 389 missed by 2 mm Hg or more in a share 0.0498 of samples (median over the seeds; interquartile range 0.0494 to 0.0514). For $n = 389$ Chebyshev's bound guarantees only that the probability is at most 0.2603.

(c) The first answer is 5.21 times the second. The factor does not depend on these data. Measure the allowed error in standard errors, $k = 2\sqrt{n}/\sigma$, so that $n = k^2\sigma^2/4$. Chebyshev's bound on the probability of missing by $k$ standard errors is $1/k^2$, which is 0.05 at $k = \sqrt{20} = 4.472$. The normal curve has 0.05 outside $k = 1.96$. The sample sizes are in the ratio of the squares, $20/3.8416 = 5.206$, whatever $\sigma$ and the accuracy asked for (the 5.21 above differs only through rounding each $n$ up to a whole number).

The two answers differ because they use different information. Chebyshev's inequality uses nothing but the variance, and it must hold for every distribution with that variance and for every $n$, so it has to allow for distributions far less concentrated than that of a mean. The normal approximation uses the shape of the distribution of the mean as well. They also differ in standing. The 2,026 is a guarantee, proved here. The 389 rests on an approximation: the limit theorem says the error of the approximation vanishes as $n$ grows and does not say how large it is at $n = 389$. The simulation above is an observation that it is small here, and the Berry–Esseen bound of [[central-limit-theorem|The Central Limit Theorem]] is the tool that bounds it. At $n$ = 2,026 the standard error is 0.4471 mm Hg, so 2 mm Hg is 4.473 standard errors, and the normal approximation puts the probability of a miss at $7.7 \times 10^{-6}$, against the guaranteed 0.05.

**Problem 4 (the interval with s for a skewed population).** *Observations are drawn independently from the exponential distribution with mean 1. For samples of $n$ = 10, 30, 100 and 1,000, how often does the interval $\bar{X}_n \pm 1.96\,s_n/\sqrt{n}$ contain $\mu = 1$? Say what the corollary of this article gives, and measure the rest.*

*Solution.* *What the corollary gives.* The exponential distribution has the moment generating function $1/(1 - t)$, finite for $t < 1$, so it falls under the case proved here in full, and $P(T_n \le z) \to \Phi(z)$ for every $z$. The interval contains $\mu$ exactly when

$$\bar{X}_n - 1.96\,\frac{s_n}{\sqrt{n}} \ \le\ \mu \ \le\ \bar{X}_n + 1.96\,\frac{s_n}{\sqrt{n}}, \quad\text{that is, when}\quad -1.96 \le T_n \le 1.96.$$

(Dividing by $s_n/\sqrt{n}$ needs $s_n > 0$, which fails only when all the observations are equal. For a continuous distribution and $n \ge 2$ that has probability 0.) The probability of that event is $P(T_n \le 1.96) - P(T_n < -1.96)$. The first term tends to $\Phi(1.96)$ by the corollary. The second has a strict inequality, which the corollary does not mention, so it is caught between two probabilities that the corollary does cover: for any $\delta > 0$,

$$P(T_n \le -1.96 - \delta) \ \le\ P(T_n < -1.96) \ \le\ P(T_n \le -1.96).$$

The outer terms tend to $\Phi(-1.96 - \delta)$ and $\Phi(-1.96)$ by the corollary. Now let $\eta > 0$. Since $\Phi$ is continuous, we can choose $\delta$ so small that $\Phi(-1.96 - \delta) > \Phi(-1.96) - \eta$. For all large $n$ the left term exceeds $\Phi(-1.96 - \delta) - \eta$, which is more than $\Phi(-1.96) - 2\eta$, and the right term is below $\Phi(-1.96) + \eta$. So for all large $n$

$$\Phi(-1.96) - 2\eta \ <\ P(T_n < -1.96) \ <\ \Phi(-1.96) + \eta.$$

Since $\eta$ was arbitrary, $P(T_n < -1.96) \to \Phi(-1.96)$. Therefore

$$P\Big(\bar{X}_n - 1.96\,\frac{s_n}{\sqrt{n}} \le \mu \le \bar{X}_n + 1.96\,\frac{s_n}{\sqrt{n}}\Big) \ \to\ \Phi(1.96) - \Phi(-1.96) = 0.9500.$$

That is all the corollary gives. It is a statement about the limit. It names no sample size at which the probability is close to 0.95, gives no rate, and does not say from which side the limit is approached.

*What the samples show.* For each $n$ the script drew 10,000 samples for each of 30 seeds and recorded the share of samples whose interval contained 1, the share whose interval lay entirely below 1 ($T_n < -1.96$) and the share whose interval lay entirely above 1 ($T_n > 1.96$):

| $n$ | Contains $\mu$ (median) | Interquartile range | Entirely below $\mu$ | Entirely above $\mu$ |
|---|---|---|---|---|
| 10 | 0.8689 | 0.8669 to 0.8727 | 0.1216 | 0.0094 |
| 30 | 0.9175 | 0.9158 to 0.9194 | 0.0729 | 0.0098 |
| 100 | 0.9383 | 0.9371 to 0.9400 | 0.0478 | 0.0135 |
| 1,000 | 0.9483 | 0.9474 to 0.9497 | 0.0310 | 0.0203 |

(Each column is a median over the seeds, so the three shares of a row need not add to exactly 1.) The share of intervals that contain $\mu$ rises toward 0.95 from below, and at $n$ = 1,000 the interquartile range still ends just short of 0.95. The misses are lopsided. At $n = 10$ the interval lies entirely below $\mu$ in a share 0.1216 of samples and entirely above it in 0.0094, and even at $n$ = 1,000 the two sides are 0.0310 and 0.0203. The direction agrees with the blood pressures above, and the same reason is consistent with it: in a right-skewed population a sample with a low mean tends to have a small $s$ as well, so its interval is both too low and too short. That is an explanation of the observation, not a result proved here.

The table is an observation from one seeded experiment on one population, not a consequence of the corollary. The corollary proves that these shares tend to 0.95; it does not prove that they are below 0.95 on the way, nor that 1,000 observations bring them within 0.002 of it. For another population the numbers would be different, and the limit the same.

## Summary

| Result | Statement |
|---|---|
| Normal MGF | $E[e^{tZ}] = e^{t^2/2}$ |
| Weak law of large numbers | $P(\lvert\bar{X}_n - \mu\rvert \ge \varepsilon) \le \sigma^2/(n\varepsilon^2) \to 0$ |
| With $s$ for $\sigma$ (Slutsky) | $P\big(\frac{\bar{X} - \mu}{s/\sqrt{n}} \le z\big) \to \Phi(z)$ |

## What we have learned

The sample mean converges in probability to $\mu$, by Chebyshev's inequality. Its standardized form has the normal limit: the proof here is complete for every population with a moment generating function finite near 0, with one cited theorem, and the general case is cited. A factor that converges in probability to 1 does not change a normal limit, so the limit is unchanged when $\sigma$ is replaced by $s$. For means of 400 blood pressures the two-sided tail probability with $s$ is 5.07%; for means of 30 it is 6.57%, and the approach to the limit differs from the one with $\sigma$. The worked problems add two measurements of what the theorems leave open. Chebyshev's bound guarantees a mean within 2 mm Hg of $\mu$ with probability 0.95 at $n$ = 2,026, where the normal approximation asks for 389. And for an exponential population the interval $\bar{X} \pm 1.96\,s/\sqrt{n}$ contained $\mu$ in a share 0.8689 of samples of 10 and 0.9483 of samples of 1,000.

With the sampling distribution of the mean established, the next unit turns it into an interval estimate, beginning with [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]].

Every number in the body of this article is computed by `tools/experiments/applied-statistics/central-limit-theorem.py` in the site's repository (its section on the moment generating function and the checks under "Reference pass"), which downloads the NHANES files from the CDC and checks their checksums. The numbers of the worked problems are computed and checked by `moment-generating-functions-and-slutskys-theorem.py` in the same directory.

## References
- Billingsley, P. (1995). *Probability and Measure* (3rd ed.). Wiley. The law of large numbers for independent identically distributed variables with a finite mean; the section on the central limit theorem (the Lindeberg–Lévy theorem, and a central limit theorem for dependent variables).
- Curtiss, J. H. (1942). A note on the theory of moment generating functions. *The Annals of Mathematical Statistics*, 13(4), 430–433. https://doi.org/10.1214/aoms/1177731541 Theorem 1 (uniqueness, p. 431) and Theorem 3 (the continuity theorem for moment generating functions, p. 432).
- Grinstead, C. M., and Snell, J. L. (1997). *Introduction to Probability* (2nd rev. ed.). American Mathematical Society. §10.3 (the moment generating function argument and the Cauchy average).
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographic Variables and Sample Weights (DEMO_J) and Blood Pressure (BPX_J) data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- van der Vaart, A. W. (1998). *Asymptotic Statistics*. Cambridge University Press. Chapter 2, "Stochastic Convergence", pp. 5–24.
