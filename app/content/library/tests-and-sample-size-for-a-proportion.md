---
title: Tests and Sample Size for a Proportion
summary: Testing whether a population proportion equals a stated value. The one-sample z test and why its standard error uses the null value, its exact equivalence to Wilson's interval, the exact binomial test, and the actual Type I error of each computed exactly; power and the sample size formula derived from it, with the sawtooth that discreteness puts in exact power; and the sample size needed to estimate a proportion to a given margin. Worked on hypertension among young men in NHANES against the national prevalence. Worked problems on post-traumatic stress disorder among 746 clinic patients, the power of a study of young women, and the sample size for a margin of four points.
tags: statistics, biostatistics, hypothesis testing, proportions, z test, exact binomial test, power, sample size, NHANES, hypertension
parent: inference-on-proportions
---

To test $H_0: p = p_0$, the $z$ statistic $(\hat{p} - p_0)/\sqrt{p_0(1-p_0)/n}$ uses the null value in its standard error, and inverted it gives Wilson's interval, not the textbook one. Computed exactly for $p_0 = 0.224$ and $10 \le n \le 200$, its Type I error at nominal 5% oscillates around 0.05, from 0.020 to 0.071. The exact binomial test never exceeds 0.05 but averages 0.042, and the test with the estimated standard error averages 0.063 and reaches 0.189. The sample size for a test is $n = \big[(z_{1-\alpha/2}\sqrt{p_0(1-p_0)} + z_{1-\beta}\sqrt{p_1(1-p_1)})/(p_1 - p_0)\big]^2$. For NHANES young men (true 0.3175 against 0.224) it gives 168 for 80% power, where the exact power is 0.788. Estimating $p$ within a margin $E$ needs $z_{1-\alpha/2}^2\,p(1-p)/E^2$, at most $z_{1-\alpha/2}^2/(4E^2)$.

Among US adults aged 18 to 39, an estimated 22.4% had hypertension in 2017 to 2018 by the definition of the 2017 ACC/AHA guideline (Ostchega et al., 2020). A study asks whether the proportion among young men is different. A random sample of 60 men aged 18 to 39 from the National Health and Nutrition Examination Survey (NHANES) contains 15 with hypertension. That is $\hat{p} = 0.250$, close to 0.224, and a test finds no evidence of a difference. Should we conclude that young men are like young adults in general?

We should not. The sample came from the 822 men aged 18 to 39 defined in [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]], and their true proportion is 0.3175, almost ten points higher. The test was not wrong in any formal sense. It was a test that could see a difference of that size only about 44% of the time. A **test for a proportion** asks whether the data are consistent with a stated value $p_0$, and how well it can answer depends on how many observations it has.

First we set out the one-sample $z$ test of the course text, and find the interval that matches it. Then comes its exact binomial counterpart, and the actual error rates of both, computed exactly. Finally we derive how many observations a study of a proportion needs, whether it aims to test a hypothesis or to estimate the proportion to a given precision, and solve three problems in full. The logic of tests, $p$-values and errors is that of [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]] and [[type-i-and-type-ii-errors|Type I and Type II Errors]], and is not repeated here.

## The one-sample z test

To test $H_0: p = p_0$ against $H_A: p \ne p_0$, the course text uses

$$z = \frac{\hat{p} - p_0}{\operatorname{SE}_0}, \qquad \operatorname{SE}_0 = \sqrt{\frac{p_0(1 - p_0)}{n}},$$

and refers $z$ to the standard [[normal-distribution|normal distribution]]. The two-sided $p$-value is $2P(Z \ge |z|)$, and the test at level $\alpha$ rejects when $|z| \ge z_{1-\alpha/2}$. For a one-sided alternative such as $H_A: p > p_0$, the $p$-value is $P(Z \ge z)$ and the test rejects when $z \ge z_{1-\alpha}$. The NIST/SEMATECH *e-Handbook of Statistical Methods* (§7.2.4) gives the same statistic. Its rule for when the normal approximation may be used is $\min\{np_0,\ n(1 - p_0)\} \ge 5$.

The standard error uses $p_0$, not $\hat{p}$. The rule is worth stating on its own: for a test use $p_0$, for an interval use $\hat{p}$.

**Example (a standard error known without the sample).** A test of a mean must estimate the standard deviation from the sample, but the test of a proportion computes its standard error without looking at the sample at all. The reason is that a test computes probabilities on the assumption that $H_0$ is true. If $p = p_0$, the variance of $\hat{p}$ is known exactly, $p_0(1-p_0)/n$, and there is nothing to estimate. For a mean, the null hypothesis fixes the mean but says nothing about the standard deviation, which must be estimated from the sample. For a proportion, the null hypothesis fixes both.

### The worked test

Back to the sample of 60 men. It has $x = 15$, so $\hat{p} = 15/60 = 0.2500$. Against $p_0 = 0.224$, with $np_0 = 13.4$ and $n(1-p_0) = 46.6$ both above 5,

$$\operatorname{SE}_0 = \sqrt{\frac{0.224 \times 0.776}{60}} = 0.05382, \qquad z = \frac{0.2500 - 0.224}{0.05382} = 0.483,$$

and the two-sided $p$-value is $2P(Z \ge 0.483) = 0.629$. The data are entirely consistent with $p = 0.224$. The 95% Wilson interval, $(0.158,\ 0.372)$, contains 0.224. It also contains 0.3175, the true value: the sample cannot distinguish the two.

### The NIST example

The handbook (§7.2.4) works a one-sided test in manufacturing: 26 defective wafers among 200 made by a new process, against a historical defect rate of at most $p_0 = 0.10$. The script reproduces its statistic,

$$z = \frac{0.13 - 0.10}{\sqrt{0.10 \times 0.90/200}} = 1.414.$$

This is below $z_{0.95} = 1.645$, so the test does not conclude that the new process is worse; the one-sided $p$-value is 0.079. The script also reproduces the handbook's one-sided 95% Wilson lower bound for the defect rate, 0.09577. It lies below 0.10, the same conclusion reached from the interval.

That agreement between a test and an interval is not automatic, as the next section shows.

## Tests and intervals: which ones match

A test at level $\alpha$ and a $1 - \alpha$ [[confidence-intervals|confidence interval]] correspond when the interval contains exactly the null values the test does not reject. For a mean, the $t$ test and the $t$ interval correspond in this way, as [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]] shows. For a proportion, the $z$ test and the textbook (Wald) interval do not, because they use different standard errors.

The interval that matches the $z$ test is Wilson's (1927). [[confidence-intervals-for-a-proportion|Confidence Intervals for a Proportion]] derives it as the set of $p$ satisfying $|\hat{p} - p| \le z\sqrt{p(1-p)/n}$. That is precisely the set of $p_0$ for which the $z$ test does not reject. The script confirmed this for every possible count from 0 to 60 with $p_0 = 0.224$: the test rejects if and only if 0.224 lies outside the 95% Wilson interval. With the Wald interval the agreement fails for some counts. The consistent pairing, then, is the $z$ test with the Wilson interval, one more reason to prefer the Wilson interval in reports. In the terms of [[likelihood-ratio-wald-and-score-tests|Likelihood Ratio, Wald and Score Tests]], the $z$ test is a score test and the textbook interval is the inversion of a Wald test; that article sets a third test, the likelihood ratio test, beside them.

Some texts and software test with the estimated standard error $\sqrt{\hat{p}(1-\hat{p})/n}$ instead, which is the test the Wald interval inverts. For the worked sample the two statistics are nearly equal ($0.465$ against $0.483$). The proportion test in statsmodels is of this kind unless told otherwise, as [[inference-for-proportions-and-means|Inference for Proportions and Means]] shows on NHANES adults, with the actual error rates of its tests. Over repeated samples the difference matters, as the section on actual Type I error rates shows.

## The exact binomial test

When $n$ is small or $p_0$ is near 0 or 1, the normal approximation is unreliable. The alternative, which the course text also names, is then the exact binomial test. Under $H_0$ the count $X$ is binomial with parameters $n$ and $p_0$, so the probability of any result can be computed exactly. A one-sided $p$-value is a binomial tail probability, for example $P_{p_0}(X \ge x)$ for $H_A: p > p_0$. ([[neyman-pearson-lemma|The Neyman–Pearson Lemma]] shows that a one-sided test of this form is the most powerful test of its size, and why a count cannot reach every size without randomizing.)

For a two-sided test there is no single obvious rule, because the binomial is not symmetric. The rule scipy's `binomtest` uses, and the one used here, adds the probabilities of every outcome that is no more likely under $H_0$ than the one observed:

$$p\text{-value} = \sum_{k:\ P_{p_0}(X = k) \le P_{p_0}(X = x)} P_{p_0}(X = k).$$

For the worked sample, the counts no more likely than 15 under $p_0 = 0.224$ with $n = 60$ have total probability 0.642. That is the exact $p$-value, close to the $z$ test's 0.629. For the NIST wafers, the exact one-sided $p$-value $P(X \ge 26)$ with $p_0 = 0.10$ and $n = 200$ is 0.1005, against the normal approximation's 0.079. Even at $n = 200$ the two differ noticeably in the tail, for the reasons explained in [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]].

The test is built from binomial probabilities, and its Type I error rate can never exceed $\alpha$.

**Proof.** Write $f(k) = P_{p_0}(X = k)$. The test rejects at the counts in $R = \{x : p\text{-value}(x) \le \alpha\}$. If $R$ is empty the error rate is 0. Otherwise let $x^\circ$ be a count in $R$ with the largest probability $f(x^\circ)$. Every count $x$ in $R$ then has $f(x) \le f(x^\circ)$, so $R$ is contained in the set of counts no more likely than $x^\circ$. The total probability of that set is, by definition, the $p$-value of $x^\circ$. Hence

$$P_{p_0}(X \in R) \le \sum_{k:\ f(k) \le f(x^\circ)} f(k) = p\text{-value}(x^\circ) \le \alpha. \qquad\square$$

Like the Clopper–Pearson interval, though, it usually falls short of $\alpha$, which costs power.

## The actual Type I error rates

A test's stated level is a promise about its Type I error rate. Is the promise kept? For any test of a proportion this can be computed exactly, by adding the binomial probabilities under $p_0$ of all the counts the test rejects. At $n = 60$ and $p_0 = 0.224$, the $z$ test rejects when $x \le 7$ or $x \ge 20$, and the exact test when $x \le 7$ or $x \ge 21$. Their actual Type I error rates are 0.0612 and 0.0446.

**Example (the test the Wald interval inverts).** The test with the estimated standard error is the test the Wald interval inverts: it rejects $p_0$ exactly when $p_0$ lies outside the Wald interval. Its actual error rate at $p_0$ is therefore one minus the Wald interval's coverage at $p_0$, which is above 0.05 wherever that coverage falls short of 0.95. At $n = 60$ it rejects when $x \le 8$ or $x \ge 21$, with an error rate of 0.0749. Over all sample sizes from 10 to 200 it averages 0.0634, and it reaches 0.1892 at $n = 13$. A test that rejects too often is the mirror image of an interval that misses too often.

{{figure: actual-size.svg | The actual Type I error rate of two nominal 5% tests of p = 0.224, computed exactly for every sample size from 10 to 200. Notice that the solid line, the z test with the null standard error, oscillates around 0.05, from 0.020 to 0.071, and exceeds 0.05 at about 45% of sample sizes. The exact binomial test (dashed) never exceeds 0.05 but is often well below it, averaging 0.042. Both jump between neighboring n because the count is a whole number.}}

| Test ($p_0 = 0.224$, $\alpha = 0.05$, $10 \le n \le 200$) | Lowest | Highest | Mean | Share of $n$ above 0.05 |
|---|---|---|---|---|
| $z$ test, null SE | 0.0203 | 0.0705 ($n = 29$) | 0.0492 | 45.5% |
| Exact binomial test | 0.0114 | 0.0498 ($n = 85$) | 0.0422 | 0% |
| $z$ test, estimated SE | 0.0439 | 0.1892 ($n = 13$) | 0.0634 | 85.9% |

The $z$ test with the null standard error keeps its promise on average, with oscillations of a point or two in either direction. The version with the estimated standard error is too liberal on average, and badly so at small $n$. The exact test is conservative, as its construction guarantees. None of the three can hit 0.05 exactly at most sample sizes. With a whole-number count only a few error rates are achievable, and a nonrandomized test must choose one of them.

So much for errors when $H_0$ is true. The opening example was about the other kind: a real difference that the test missed.

## Power

Here is the idea. The rejection region is fixed by the null distribution of $\hat{p}$, but the chance of landing in it is computed under the alternative, and the two distributions have different standard deviations.

Suppose the true proportion is $p_1 \ne p_0$. Consider the upper half of the rejection region, $\hat{p} \ge p_0 + z_{1-\alpha/2}\operatorname{SE}_0$. The lower half has negligible probability when $p_1 > p_0$, as for means. Under the alternative, $\hat{p}$ is approximately normal with mean $p_1$ and a different standard deviation, $\sqrt{p_1(1-p_1)/n}$. Standardizing with it,

$$1 - \beta \approx P\!\left(\hat{p} \ge p_0 + z_{1-\alpha/2}\sqrt{\frac{p_0(1-p_0)}{n}}\right) = \Phi\!\left(\frac{(p_1 - p_0)\sqrt{n} - z_{1-\alpha/2}\sqrt{p_0(1-p_0)}}{\sqrt{p_1(1-p_1)}}\right),$$

after multiplying numerator and denominator by $\sqrt{n}$. For $p_1 < p_0$ it is the lower half of the rejection region, $\hat{p} \le p_0 - z_{1-\alpha/2}\operatorname{SE}_0$, that matters, and standardizing in the same way gives

$$1 - \beta \approx P\!\left(\hat{p} \le p_0 - z_{1-\alpha/2}\sqrt{\frac{p_0(1-p_0)}{n}}\right) = \Phi\!\left(\frac{(p_0 - p_1)\sqrt{n} - z_{1-\alpha/2}\sqrt{p_0(1-p_0)}}{\sqrt{p_1(1-p_1)}}\right).$$

Both cases are the first expression with $|p_1 - p_0|$ in place of $p_1 - p_0$. The structure is that of [[power-and-sample-size-for-a-mean|the power of a test of a mean]], with one difference. The standard deviation under the alternative, $\sqrt{p_1(1-p_1)}$, is not the one under the null, $\sqrt{p_0(1-p_0)}$, because for a proportion the variance moves with the mean.

Back to the 60 young men, with $p_0 = 0.224$, $p_1 = 0.3175$ and $n = 60$:

$$1 - \beta \approx \Phi\!\left(\frac{0.0935\sqrt{60} - 1.96\sqrt{0.224 \times 0.776}}{\sqrt{0.3175 \times 0.6825}}\right) = 0.421.$$

The exact power is the binomial probability under $p_1$ of the rejection region $x \le 7$ or $x \ge 20$, and it is 0.444. Drawing 10,000 samples of 60 from the 822 men for each of 30 seeds gave a median rejection rate of 0.4423 (interquartile range 0.4405 to 0.4445). The exact binomial test, whose upper rejection region starts one count later, has power 0.339. The sample of 60 in the opening was, in effect, a coin toss weighted slightly against detection.

## Sample size for a test

The number of men that would have given the test a fair chance comes from the same expression. Setting the power expression equal to $1 - \beta$ means its argument must equal $z_{1-\beta}$:

$$(p_1 - p_0)\sqrt{n} - z_{1-\alpha/2}\sqrt{p_0(1-p_0)} = z_{1-\beta}\sqrt{p_1(1-p_1)},$$

and solving for $n$ gives the formula of the course text:

$$n = \left(\frac{z_{1-\alpha/2}\sqrt{p_0(1-p_0)} + z_{1-\beta}\sqrt{p_1(1-p_1)}}{p_1 - p_0}\right)^2 \ \text{(two-sided)},$$

with $z_{1-\alpha}$ in place of $z_{1-\alpha/2}$ for a one-sided test, rounded up. The NIST handbook (§7.2.4.2) gives the same formulas, citing Fleiss, Levin and Paik for the derivation. Each standard deviation is attached to the quantile it belongs to:

- $z_{1-\alpha/2}$ places the critical value, using the null distribution;
- $z_{1-\beta}$ measures the distance from the critical value to $p_1$, using the alternative distribution.

For a study of young men powered to detect $p_1 = 0.3175$ against $p_0 = 0.224$:

| Test | Power | $n$ from the formula |
|---|---|---|
| Two-sided, $\alpha = 0.05$ | 80% | 167.11, so 168 |
| Two-sided, $\alpha = 0.05$ | 90% | 228.53, so 229 |
| One-sided, $\alpha = 0.05$ | 80% | 132.77, so 133 |
| One-sided, $\alpha = 0.05$ | 90% | 188.03, so 189 |

The script then drew a sample of 168 men. Of them, 57 had hypertension: $\hat{p} = 0.339$, $z = 3.58$, $p = 0.0003$ (exact test, $p = 0.0006$), with Wilson interval $(0.272,\ 0.414)$, which excludes 0.224. Repeated 10,000 times for each of 30 seeds, the $z$ test rejected with median rate 0.818. That is above the planned 0.80, although the binomial calculation below gives 0.788 at this $n$. The reason is that 168 is a fifth of the 822 men, and sampling without replacement from a small population makes $\hat{p}$ less variable. (The finite population correction of [[normal-approximation-to-the-binomial|the normal approximation article]] is $\sqrt{654/821} = 0.89$ here.)

### The sawtooth in exact power

**Example (168 men, computed exactly).** The formula says 168 men give 80% power. Computed exactly from the binomial, the power of the $z$ test at $n = 168$ is 0.788, short of 0.80, and adding one more man does not always add power. For a binomial count, the exact power of a test does not rise smoothly with $n$. The table below shows 167 men doing better than 168.

{{figure: power-sawtooth.svg | Exact power of the two-sided 5% z test (solid) and exact binomial test (dashed) of p = 0.224 when the true proportion is 0.318, for every n from 100 to 260. Notice the sawtooth: adding one observation can lower the power by as much as six points near n = 100 and three near n = 170. The vertical line marks n = 168 from the normal formula, where the exact power of both tests is 0.788, short of 0.80. The z test first reaches 0.80 at n = 159 but dips below it again until n = 176.}}

| $n$ | 164 | 165 | 166 | 167 | 168 | 169 | 170 | 171 | 172 |
|---|---|---|---|---|---|---|---|---|---|
| $z$ test | 0.777 | 0.792 | 0.807 | 0.820 | 0.788 | 0.802 | 0.816 | 0.829 | 0.798 |
| Exact test | 0.777 | 0.792 | 0.757 | 0.773 | 0.788 | 0.802 | 0.768 | 0.783 | 0.798 |

Each tooth comes from the critical count. As $n$ grows with the critical count fixed, the rejection region covers more of the alternative distribution and power rises. When the critical count steps up by one, power drops. For the $z$ test the formula's 168 itself falls short, with exact power 0.788, while 166, 167 and 169 exceed 0.80. The power stays above 0.80 for every larger $n$ only from 176 on. For the exact test, which is more conservative, the corresponding values are 169 and 186. Fleiss, Levin and Paik's continuity correction, which NIST reports as $n + 1/|p_1 - p_0|$, gives $167.11 + 1/0.0935 = 177.8$. Here that is a reasonable allowance for planning an analysis with the exact test or with a continuity-corrected statistic.

The practical lesson: the normal formula is a sound starting point. But for a study that will be analyzed with an exact test, or where the margin matters, the exact power should be computed at the chosen $n$ and at a few values around it.

## Sample size for estimating a proportion

Many studies do not test a hypothesis but estimate a prevalence. The design question is then how many observations give a 95% interval of half-width at most $E$, the **margin of error**. Setting the Wald margin equal to $E$,

$$z_{1-\alpha/2}\sqrt{\frac{p(1-p)}{n}} = E \quad\Longrightarrow\quad n = \frac{z_{1-\alpha/2}^2\,p(1 - p)}{E^2},$$

rounded up. The formula needs a planning value for $p$, the very quantity the study is meant to estimate. Because $p(1-p)$ is at most $1/4$, at $p = 0.5$, the choice $p = 0.5$ gives a sample size that is enough whatever $p$ turns out to be: $n = z_{1-\alpha/2}^2/(4E^2)$.

| Margin $E$ | Planning $p$ | $n$ (95%) |
|---|---|---|
| 0.05 | 0.5 | 384.15, so 385 |
| 0.03 | 0.5 | 1,067.07, so 1,068 |
| 0.01 | 0.5 | 9,603.65, so 9,604 |
| 0.05 | 0.23 | 272.13, so 273 |
| 0.03 | 0.23 | 755.91, so 756 |
| 0.02 | 0.23 | 1,700.81, so 1,701 |

Halving the margin quadruples the sample, and a planning value well away from 0.5 saves a good deal. For one more planning case, take $p = 0.20$ and $E = 0.03$. With $z = 1.96$ the formula gives $1.96^2 \times 0.16/0.0009 = 682.95$, so 683 participants.

The formula has the same blind spot as its counterpart for means in [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]]. It sets the margin equal to $E$ at the planning value of $p$, so about half of all studies will see a wider one.

**Example (what the cautious planning value buys).** Planning with the true prevalence of young men, 0.3175, and $E = 0.05$ gives $n = 333$. Planning with $p = 0.5$ gives 385. The extra 52 participants buy a guarantee. With 333 men, the realized Wald half-width is at most 0.05 with probability 0.492. With 385, the half-width is at most 0.05 in every possible sample, with an expected value of 0.046. The cautious planning value removes the coin toss from the design.

The estimation formula is the test formula with $z_{1-\beta} = 0$, that is, with power one half. [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]] found the same relation for means. In both forms the sample size should then be increased for expected nonresponse or dropout: divide by the expected response rate, or by one minus the dropout rate.

## Worked problems

The first problem is the last five parts of an exercise from the course text's chapter on inference on proportions (Pagano, Gauvreau and Mattie, 2022), restated in our own words with its data; its parts are relabeled (a) to (e) here, and its first three parts, on estimation, are solved in [[confidence-intervals-for-a-proportion|Confidence Intervals for a Proportion]]. The other two are posed on this unit's NHANES populations. The script named under "In Python" checks every number.

**Problem 1 (post-traumatic stress disorder against a reported 7%).** *In a random sample of 746 patients treated in Veterans Affairs primary care clinics, 86 had post-traumatic stress disorder (PTSD). An earlier study reported a prevalence of 7% among primary care patients in the general population. (a) State the hypotheses for testing whether the proportion among Veterans Affairs patients is the same. (b) Carry out the test at the 0.01 level with the normal approximation. (c) Find the $p$-value and say in words what it means. (d) State the decision and the conclusion. (e) Repeat the test with the exact binomial method, and say whether the conclusion changes.*

*Solution.* (a) With $p$ the proportion with PTSD among patients of Veterans Affairs primary care clinics, $H_0: p = 0.07$ against $H_A: p \ne 0.07$. The question asks whether the proportion is "the same", with no direction given in advance, so the alternative is two-sided.

(b) The approximation is justified: $np_0 = 746 \times 0.07 = 52.2$ and $n(1 - p_0) = 693.8$, both far above 5. The sample proportion is $\hat{p} = 86/746 = 0.1153$, and

$$\operatorname{SE}_0 = \sqrt{\frac{0.07 \times 0.93}{746}} = 0.009342, \qquad z = \frac{0.1153 - 0.07}{0.009342} = 4.847.$$

At the 0.01 level the test rejects when $|z| \ge z_{0.995} = 2.576$. In terms of the count, it rejects when $x \le 34$ or $x \ge 71$, and 86 is well inside that region.

(c) The two-sided $p$-value is $2P(Z \ge 4.847) = 1.25 \times 10^{-6}$, about one in 800,000. In words: if the true proportion among these patients were 7%, a sample of 746 would give a sample proportion at least as far from 7% as the observed 11.5%, in either direction, about once in 800,000 samples. It is not the probability that the null hypothesis is true.

(d) Since $p < 0.01$, reject $H_0$. The data give strong evidence that the proportion with PTSD among Veterans Affairs primary care patients differs from 7%, and the sample proportion says it is higher. The 99% Wilson interval from the companion problem, $(0.0885,\ 0.1488)$, excludes 0.07, as it must: it is the set of null values this test does not reject at the 0.01 level.

(e) Under $H_0$ the count is $\text{Binomial}(746, 0.07)$. The exact two-sided $p$-value, the total probability of all counts no more likely than 86, is $7.4 \times 10^{-6}$; the one-sided probability $P(X \ge 86)$ is $4.9 \times 10^{-6}$. The conclusion is the same: reject $H_0$ at the 0.01 level. The exact $p$-value is about six times the normal one. Both are far below any level in use, so the difference does not matter here, but it shows again that the normal approximation is least accurate, in relative terms, far out in a tail.

**Problem 2 (the power of a study of young women).** *Among the 874 women aged 18 to 39 in the NHANES population, 128 have hypertension, a proportion of 0.1465. A study will test $H_0: p = 0.224$ against a two-sided alternative at $\alpha = 0.05$ in a sample of young women. (a) Find the power with 60 women, by the normal approximation and exactly. (b) Find the sample sizes the formula gives for 80% and 90% power, and the exact power at each.*

*Solution.* (a) Here $p_1 = 0.1465$ is below $p_0 = 0.224$, a difference of 0.07755 (from the unrounded $128/874$), so the lower half of the rejection region does the work. With $\sqrt{p_0(1-p_0)} = \sqrt{0.224 \times 0.776} = 0.4169$ and $\sqrt{p_1(1-p_1)} = \sqrt{0.1465 \times 0.8535} = 0.3536$,

$$1 - \beta \approx \Phi\!\left(\frac{0.07755\sqrt{60} - 1.960 \times 0.4169}{0.3536}\right) = \Phi(-0.612) = 0.270.$$

Exactly: with 60 observations the $z$ test rejects when $x \le 7$ or $x \ge 20$, as found in the section on actual Type I error rates. Under $p = 0.1465$,

$$P(X \le 7) + P(X \ge 20) = 0.3319 + 0.0002 = 0.332.$$

The exact binomial test, which rejects when $x \le 7$ or $x \ge 21$, has the same power to three decimals. So 60 women give about one chance in three of detecting the difference. The normal approximation, 0.270, is six points too low here. The formula places the critical value at $60\,(0.224 - 1.960 \times 0.05382) = 7.11$ on a continuous scale, while the count takes whole values and every count up to 7 is rejected. The alternative's mean, $60 \times 0.1465 = 8.8$, is close to that critical count, where a fraction of a count changes the probability a good deal. The approximation was a little low for the young men too, 0.421 against 0.444.

(b) From the sample size formula with $z_{0.80} = 0.8416$ and $z_{0.90} = 1.2816$:

$$n = \left(\frac{1.960 \times 0.4169 + 0.8416 \times 0.3536}{0.07755}\right)^2 = 206.63, \qquad n = \left(\frac{1.960 \times 0.4169 + 1.2816 \times 0.3536}{0.07755}\right)^2 = 268.32,$$

so 207 women for 80% power and 269 for 90%. The exact power of the $z$ test is 0.797 at $n = 207$ and 0.888 at $n = 269$, each a little short of its target. That is the sawtooth of the section on exact power again, and a reason to compute exact power at the chosen $n$ and at a few values around it. The study of women needs more observations than the study of men (207 against 168), mainly because the difference to be detected is smaller, 0.0775 against 0.0935. The smaller standard deviation under the alternative, 0.3536 against 0.4655 for the men, offsets part of that.

**Problem 3 (a margin of four points).** *A survey of young men is to estimate their hypertension prevalence with a 95% margin of error of at most 0.04. Find the sample size when planning with the true prevalence, 0.3175, and with the cautious value 0.5, and say what each plan delivers.*

*Solution.* Planning with 0.3175 gives 521 men, and planning with 0.5 gives 601. From the formula $n = z_{1-\alpha/2}^2\,p(1-p)/E^2$ with $z^2 = 3.8415$ and $E^2 = 0.0016$:

$$n = \frac{3.8415 \times 0.3175 \times 0.6825}{0.0016} = 520.28 \to 521, \qquad n = \frac{3.8415 \times 0.25}{0.0016} = 600.23 \to 601.$$

With 521 men the realized Wald half-width, $1.96\sqrt{\hat{p}(1-\hat{p})/521}$, depends on the sample. Computed exactly from the binomial distribution with $p = 0.3175$, it is at most 0.04 with probability 0.505. The plan meets its target in about half of all surveys, as the article said of the formula in general. With 601 men the half-width is at most $1.96\sqrt{0.25/601} = 0.0400$ whatever the sample shows, so the target is met with certainty, and the expected half-width is 0.0372. The 80 extra men, 15% more, turn an even chance into a guarantee.

## Summary

| Quantity | Formula |
|---|---|
| Test statistic | $z = (\hat{p} - p_0)/\sqrt{p_0(1-p_0)/n}$ |
| Validity check | $np_0 \ge 5$ and $n(1-p_0) \ge 5$; otherwise the exact binomial test |
| Interval that matches the $z$ test | Wilson |
| Power (two-sided, approximate) | $\Phi\big((\lvert p_1 - p_0\rvert\sqrt{n} - z_{1-\alpha/2}\sqrt{p_0(1-p_0)})/\sqrt{p_1(1-p_1)}\big)$ |
| Sample size for a test | $n = \big[(z_{1-\alpha/2}\sqrt{p_0(1-p_0)} + z_{1-\beta}\sqrt{p_1(1-p_1)})/(p_1 - p_0)\big]^2$, rounded up; check exact power nearby |
| Sample size for a margin $E$ | $n = z_{1-\alpha/2}^2\,p(1-p)/E^2$; $p = 0.5$ when nothing is known |

## What we have learned

The test of a proportion knows its standard error under the null hypothesis, $\sqrt{p_0(1-p_0)/n}$, so it estimates nothing. Inverted, it gives Wilson's interval, not the textbook one. Computed exactly, its actual error rate oscillates around 0.05. The exact binomial test never exceeds 0.05 but averages 0.042, and the test with the estimated standard error runs too high. Power and sample size follow the pattern for means, with a different standard deviation under each hypothesis. The 60 young men of the opening had only 44% power; 168 men would have had about 80%, give or take the sawtooth of exact power. The sign test of [[sign-and-signed-rank-tests|the nonparametric unit]] is this exact binomial test with $p_0 = 0.5$, applied to the signs of paired differences.

So far one group has been compared with a fixed number. In practice the comparison is more often between two groups, both sampled: young men against young women, treatment against control. [[comparing-two-proportions|Comparing Two Proportions]] extends the test, the interval and the sample size to that case.

## In Python

```python
from math import sqrt, ceil
from statistics import NormalDist
from scipy import stats

x, n, p0 = 15, 60, 0.224
z = (x / n - p0) / sqrt(p0 * (1 - p0) / n)
print(z, 2 * stats.norm.sf(abs(z)))                # about 0.483, 0.629
print(stats.binomtest(x, n, p0).pvalue)            # exact test: about 0.642

q = NormalDist().inv_cdf
p1 = 0.3175
n_req = ((q(0.975) * sqrt(p0 * (1 - p0)) + q(0.80) * sqrt(p1 * (1 - p1))) / (p1 - p0)) ** 2
print(ceil(n_req))                                 # 168
```

Every number in this article is computed by `tools/experiments/applied-statistics/tests-and-sample-size-for-a-proportion.py` in the site's repository; its exact binomial test agrees with scipy's `binomtest` to within $10^{-13}$.

## References

- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: DEMO_J, BPX_J and BPQ_J data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.2.4 (Does the proportion of defectives meet requirements?), §7.2.4.1 (Confidence intervals) and §7.2.4.2 (Sample sizes required). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Ostchega, Y., Fryar, C. D., Nwankwo, T., and Nguyen, D. T. (2020). *Hypertension Prevalence Among Adults Aged 18 and Over: United States, 2017–2018*. NCHS Data Brief No. 364. National Center for Health Statistics.
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- SciPy documentation. `scipy.stats.binomtest`. https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html
- Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22(158), 209–212.
