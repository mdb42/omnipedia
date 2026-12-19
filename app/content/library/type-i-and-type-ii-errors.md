---
title: Type I and Type II Errors
summary: The two ways a hypothesis test can reach the wrong decision, measured by simulation on NHANES blood pressures. Neyman and Pearson's framing of tests as rules with controlled error rates, why p-values are uniform when the null hypothesis is true, how the Type II error rate depends on the true mean and the sample size, the trade-off between the two errors, practices that inflate the Type I rate (optional stopping, choosing the side, many tests), and what an error rate does not say about a single study. Worked problems on the Type II error rate of a z test, on many tests and on false discoveries.
tags: statistics, biostatistics, hypothesis testing, Type I error, Type II error, power, Neyman-Pearson, NHANES
parent: hypothesis-testing
---

A Type I error rejects a true null hypothesis (probability $\alpha$); a Type II error fails to reject a false one (probability $\beta$; $1 - \beta$ is the power). When the test's assumptions hold and its statistic is continuous, the $p$-value is uniform under $H_0$ and the Type I rate is exactly $\alpha$. On right-skewed NHANES blood pressures at $n = 5$ (30 seeds of 10,000 samples), the two-sided $t$ test at 0.05 rejected a true null 6.6% of the time and the lower-tailed test 9.6%. For adults aged 60 and over, 10.5 mm Hg from the null, $\beta$ was 0.75 at $n = 10$ and 0.31 at 25. Optional stopping, choosing the side after looking and many tests inflate the Type I rate.

[[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]] ran two tests on samples of 25 from the NHANES blood pressure population, where the truth is known. The first tested whether all adults have mean systolic pressure 126.36 mm Hg, which they do. It found $p = 0.53$: no rejection, the right decision. The second tested whether adults aged 60 and over have the same mean, which they do not; theirs is 10.49 mm Hg higher. It found $p = 0.081$: no rejection, the wrong decision. Nothing in either calculation was faulty. A test decides on the basis of a random sample, and some samples mislead. This article measures how often they mislead, and in which direction.

A test can go wrong in two ways. A **Type I error** rejects a null hypothesis that is true; a **Type II error** fails to reject one that is false. The rates of the two errors, not the $p$-value of any one study, are what a test's design controls. This article is the course's home for those two rates; the power calculations of the next article build on them.

Here is the route. First we define the two errors and trace the idea to Neyman and Pearson. Then we measure the Type I rate by simulation on normal and skewed populations, and see why $p$-values are uniform when the null hypothesis is true. Next we measure the Type II rate and its trade-off with $\alpha$. Finally we look at practices that quietly raise the Type I rate, and at what an error rate does not say about a single result. The article assumes the tests and $p$-values of [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]].

## Two ways to be wrong

Every test ends in one of two decisions, and the null hypothesis is either true or false. So there are four possible outcomes.

| | Fail to reject $H_0$ | Reject $H_0$ |
|---|---|---|
| **$H_0$ true** | Correct decision, probability $1 - \alpha$ | **Type I error**, probability $\alpha$ |
| **$H_0$ false** | **Type II error**, probability $\beta$ | Correct decision, probability $1 - \beta$ |

A Type I error is rejecting a null hypothesis that is true. Examples are concluding that the older adults' mean differs when it does not, or that a drug works when it does not. Its probability is the significance level,

$$\alpha = P(\text{reject } H_0 \mid H_0 \text{ true}).$$

A Type II error is failing to reject a null hypothesis that is false: missing a real difference, as the second NHANES test did. Its probability is written $\beta$,

$$\beta = P(\text{fail to reject } H_0 \mid H_0 \text{ false}).$$

Its complement $1 - \beta$, the probability of rejecting a false null hypothesis, is the test's **power**.

The two rates are not symmetric. The analyst chooses $\alpha$ by setting the critical value. The NIST/SEMATECH *e-Handbook of Statistical Methods* (§7.1.3) notes that $\beta$, by contrast, "is not chosen by the user but is determined ... by the magnitude of the real discrepancy." Large departures from $H_0$ are easy to detect and small ones hard, and $\beta$ also grows as $\alpha$ is made smaller. "$H_0$ false" covers every value of $\mu$ other than $\mu_0$. So $\beta$ is not one number but a function of the true mean, and a statement such as "$\beta = 0.2$" is always about one particular alternative value.

The course used screening language earlier for diagnostic tests, and it fits here. A Type I error is a false positive and a Type II error a false negative. $1 - \alpha$ plays the part of specificity, and the power the part of sensitivity ([[sensitivity-and-specificity|Sensitivity and Specificity]]). The analogy is close, and it is used again at the end of this article.

The next section traces where the idea of two error rates came from, and why a test is judged by them.

## Tests as rules of behavior

The two kinds of error, and the idea of a test as a procedure judged by its error rates, are due to Jerzy Neyman and Egon Pearson. Their 1933 paper begins from a skeptical position. As far as a particular hypothesis is concerned, they wrote, no test based on probability "can by itself provide any valuable evidence of the truth or falsehood of that hypothesis." What a test can do is serve as a rule of behavior, "in following which we insure that, in the long run of experience, we shall not be too often wrong" (Neyman and Pearson, 1933, p. 291). Their example of such a rule is the one used throughout this topic. Compute a statistic from the data, reject the hypothesis if it exceeds a fixed value, and accept it otherwise.

They then named the two risks. "If we reject $H_0$, we may reject it when it is true; if we accept $H_0$, we may be accepting it when it is false" (p. 296). These two sources of error can rarely be eliminated completely, and which matters more depends on the case. Their illustration is Laplace's old question of how many judges' votes should be needed to convict. Is it worse to convict an innocent person or to acquit a guilty one? That depends on the consequences, they wrote, and "the use of these statistical tools in any given case, in determining just how the balance should be struck, must be left to the investigator." Their paper speaks of "errors of the first kind" (p. 297) and "errors of the second type" (p. 305); "Type I" and "Type II" are the modern names.

Fisher's significance tests and Neyman and Pearson's decision rules are different ideas that are now taught together. [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]] traced Fisher's tests to his 1925 handbook.

- The $p$-value is Fisher's graded measure of how unusual the data are under $H_0$.
- The fixed $\alpha$, the alternative hypothesis and $\beta$ are Neyman and Pearson's.

Rejecting when $p \le \alpha$ joins them, and the rest of this article uses that joined form.

The 1933 paper also says which test to use. Its main result (Section III, pp. 298–301), now called the **Neyman–Pearson lemma**, concerns a choice between two fully specified hypotheses. Among all tests whose chance of a Type I error is at most $\alpha$, the one with the smallest $\beta$ rejects when the ratio of the likelihood of the data under the alternative to that under the null is large enough. (For continuous data the cut-off can be set to give probability exactly $\alpha$; discrete data may need a randomized rule.)

For independent normal observations with known $\sigma$ and an alternative $\mu_1 > \mu_0$, the ratio is

$$\exp\left\{\frac{n(\mu_1 - \mu_0)\,\bar{x}}{\sigma^2} - \frac{n(\mu_1^2 - \mu_0^2)}{2\sigma^2}\right\},$$

an increasing function of $\bar{x}$. So "the ratio is large" means "$\bar{x}$ is large", and the cut-off for $\bar{x}$ is fixed by $\alpha$ alone, whatever $\mu_1$ is. The one-sided $z$ test is therefore the most powerful level-$\alpha$ test against every $\mu_1 > \mu_0$ at once: it is **uniformly most powerful**. Its chance of rejecting is at most $\alpha$ throughout $\mu \le \mu_0$ ([[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]] proves it), so the same holds for the composite null hypothesis.

With $\sigma$ unknown, no test is uniformly most powerful. A test is **unbiased** if its chance of rejecting is at most $\alpha$ under the null hypothesis and at least $\alpha$ under every alternative. Among the unbiased tests the one-sample $t$ test is uniformly most powerful, for one-sided and two-sided hypotheses about the mean of a normal population (Lehmann and Romano, 2005, Chapter 3, "Uniformly Most Powerful Tests", for the lemma and Chapter 5, "Unbiasedness: Applications to Normal Distributions; Confidence Intervals", for the $t$ test). The lemma and the optimality of the $t$ test are cited here, not proved. The lemma is proved in [[neyman-pearson-lemma|The Neyman–Pearson Lemma]], and the likelihood ratio tests built on it are the subject of [[likelihood-ratio-wald-and-score-tests|Likelihood Ratio, Wald and Score Tests]].

The figure shows the two error rates for the $z$ version of the older-adult test, with $n = 10$ and $\sigma = 21.02$ mm Hg treated as known. If $H_0$ is true, the statistic $z = (\bar{x} - 126.36)/(\sigma/\sqrt{n})$ follows the standard normal curve on the left, and the orange tails beyond $\pm 1.96$ are $\alpha$. If the true mean is 136.85, $z$ follows the same curve shifted right by $10.49/(21.02/\sqrt{10}) = 1.578$. The hatched part of that curve between the critical values is $\beta$, here 0.65.

{{figure: error-regions.svg | The two error rates of a two-sided z test at alpha = 0.05 with n = 10. Solid: the distribution of z if the null hypothesis (mean 126.4 mm Hg) is true; its orange tails beyond plus and minus 1.96 are the Type I error rate. Dashed: the distribution of z if the true mean is 136.8 mm Hg, the mean of adults aged 60 and over; the hatched area between the critical values is the Type II error rate, 0.65. Notice that moving the critical values outward shrinks the orange area and enlarges the hatched one.}}

The picture shows the rates in theory, for a normal statistic. The next two sections measure whether real tests on real data keep them.

## Measuring the Type I error rate

When the assumptions of a test hold, its Type I error rate equals $\alpha$ by construction: the critical value was chosen so that the rejection region has probability $\alpha$ under $H_0$. Whether the rate holds in a given situation is a question for simulation.

The script `type-i-and-type-ii-errors.py` draws samples with $H_0$ true and runs the $t$ test at $\alpha = 0.05$ on each. It records the share rejected: 10,000 samples for each of 30 seeds, reporting the median of the 30 shares. It does this for two populations, testing each population's own mean:

- a normal population;
- the NHANES blood pressure population (National Center for Health Statistics, 2020), whose distribution is skewed to the right (skewness 1.04).

**Example (which one-sided test is at risk).** For the right-skewed blood pressure population and a small sample, the one-sided test that rejects a true null too often is the lower-tailed one, $H_A: \mu < \mu_0$. In a right-skewed population, samples that miss the long upper tail have a low mean and a small standard deviation together. That combination produces large negative $t$ statistics far more often than the $t$ distribution predicts. The table measures how much.

| Population | $n$ | Two-sided | Upper-tailed ($H_A: \mu > \mu_0$) | Lower-tailed ($H_A: \mu < \mu_0$) |
|---|---|---|---|---|
| Normal | 5 | 0.0507 | 0.0499 | 0.0496 |
| Normal | 10 | 0.0502 | 0.0504 | 0.0497 |
| Normal | 100 | 0.0497 | 0.0503 | 0.0497 |
| Blood pressure | 5 | 0.0660 | 0.0225 | 0.0964 |
| Blood pressure | 10 | 0.0640 | 0.0258 | 0.0890 |
| Blood pressure | 25 | 0.0588 | 0.0325 | 0.0760 |
| Blood pressure | 100 | 0.0529 | 0.0399 | 0.0631 |

For the normal population, every version of the test holds its 5% to within the simulation's noise, about two tenths of a percentage point. For blood pressure, the two-sided test rejects a true null somewhat too often: 6.6% at $n = 5$, approaching 5% as $n$ grows.

The one-sided tests are lopsided. A test of $H_A: \mu < \mu_0$ rejects a true null nearly twice as often as promised at $n = 5$ and 10. The opposite test rejects it only about half as often. The cause is the one found for intervals in [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]]. A one-sided test in the direction opposite to the skew is the one at risk. With skewed data and a small sample, the two-sided test is the safer choice. The nonparametric tests of a later unit, which ask about the median rather than the mean, are an alternative.

A software default can break the level as well as a skewed population can. [[inference-for-proportions-and-means|Inference for Proportions and Means]] finds that scipy's two-sample `ttest_ind`, which pools the variances unless told otherwise, rejected a true null in 12.0% of simulated studies when the smaller of two normal groups had the larger variance; Welch's test kept 5.1%.

### The p-value is uniform when the null hypothesis is true

There is a neat way to see what controlling the Type I error rate means. When $H_0$ is true, the test's assumptions hold (for the $t$ test, independent draws from a normal population), and the test statistic has a continuous distribution, the $p$-value is equally likely to fall anywhere between 0 and 1.

The proof is two lines. For a two-sided $t$ test, $p \le a$ exactly when $|t| \ge t_{n-1,\,1-a/2}$, because the $p$-value falls as $|t|$ rises and equals $a$ at that critical value. Under $H_0$ that event has probability $a$. So

$$P(p \le a \mid H_0) = a \quad \text{for every } a \text{ between 0 and 1},$$

which is the definition of a uniform distribution on $[0, 1]$. Rejecting when $p \le 0.05$ therefore rejects a true null 5% of the time, and rejecting when $p \le 0.01$ does so 1% of the time.

The one-sided tests go the same way. For the upper-tailed $t$ test the $p$-value is $P(T_{n-1} \ge t)$, which falls as $t$ rises and equals $a$ at $t = t_{n-1,\,1-a}$. So $p \le a$ exactly when $t \ge t_{n-1,\,1-a}$, an event of probability $a$ when $\mu = \mu_0$. For the lower-tailed test, $p = P(T_{n-1} \le t) \le a$ exactly when $t \le -t_{n-1,\,1-a}$, again of probability $a$. The $z$ tests have the same proof with the normal distribution in place of $t$. Elsewhere in a composite null hypothesis, such as $\mu < \mu_0$ for the upper-tailed test, $P(p \le a) \le a$ by the boundary argument of [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]].

In each case the proof uses two properties. The $p$-value is computed from the statistic's actual null distribution, which for the $t$ test requires a normal population. And that distribution is continuous, so the tail beyond a critical value has probability exactly $a$ for every $a$. When the first property fails, as for the skewed blood pressures in the table above, the $p$-value is not exactly uniform: there the two-sided test at $n = 5$ gave $p \le 0.05$ in 6.6% of samples, not 5%. When both properties hold, the uniformity shows in practice: the library's [[statistical-inference|Inferential Statistics in Python]] compared two random groups of 30 NHANES adults by Welch's $t$ test and found $p < 0.05$ in 4.88% of 2,000 comparisons (median over 30 seeds). The general fact behind the second property is the probability integral transform (Theorem 4 of [[random-variables-and-distribution-functions|Random Variables and Distribution Functions]]): a statistic with a continuous distribution function gives a uniform $p$-value, and a discrete one gives $P(p \le a) \le a$.

**Example (where a null $p$-value lands).** With a true null hypothesis the $p$-value lands between 0.60 and 0.65 about 5% of the time, and $p = 0.6$ is no more surprising under $H_0$ than $p = 0.3$. The interval from 0.60 to 0.65 has width 0.05, so its probability is $0.65 - 0.60 = 0.05$, the same as the interval from 0 to 0.05. Neither value is more surprising than the other because under $H_0$ every value between 0 and 1 is equally likely. The left panel of the figure shows it.

{{figure: p-value-histograms.svg | Distribution of t-test p-values, in bins of width 0.05, median of 30 runs of 10,000 samples. Left: a true null hypothesis (normal population, n = 10); notice that every bin holds about 5% of samples, so p < 0.05 occurs 5% of the time. Middle and right: adults aged 60 and over tested against the all-adult mean, a false null hypothesis; the p-values pile up near zero, more so with 25 observations (69% below 0.05) than with 10 (25%). Even so, many samples from a real difference give large p-values.}}

When $H_0$ is false the $p$-values pile up near zero, and the share below $\alpha$ is the power. For the older adults with $n = 10$, 24.9% of samples gave $p < 0.05$ and 15.6% gave $p > 0.5$. A real difference of more than 10 mm Hg produced a $p$-value above one half in one study out of six. This is the ASA's sixth principle (Wasserstein and Lazar, 2016) in a single picture. A large $p$-value is common when the null hypothesis is false and the study is small, so it is not evidence that the null hypothesis is true.

That middle panel already measures the other error. The next section measures its size and names what controls it.

## Measuring the Type II error rate

The Type II error rate depends on four things:

- how far the truth is from $H_0$;
- the sample size;
- the variability of the data;
- $\alpha$.

Back to the older adults. Their true difference is 10.49 mm Hg and their standard deviation 21.02 mm Hg, so the difference is 0.499 standard deviations. The script measured $\beta$ for the two-sided $t$ test at $\alpha = 0.05$ by sampling from the 1,923 adults aged 60 and over. It compared the result with the value that theory gives for a normal population with the same mean and standard deviation. That theory uses the noncentral $t$ distribution, derived in [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]].

| $n$ | $\beta$, simulated from NHANES (IQR) | $\beta$, normal population theory | Power, simulated |
|---|---|---|---|
| 5 | 0.906 (0.904 to 0.908) | 0.860 | 0.094 |
| 10 | 0.752 (0.750 to 0.753) | 0.708 | 0.249 |
| 25 | 0.310 (0.307 to 0.311) | 0.332 | 0.690 |
| 50 | 0.044 (0.044 to 0.046) | 0.067 | 0.956 |

With 10 older adults, a study misses this real and substantial difference three times in four. With 25 it misses it about three times in ten. That puts the sample in [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]] that gave $p = 0.081$ among the ordinary outcomes of a study that size, not the unlucky ones. With 50 the miss rate falls below 5%.

In this experiment the real population departs from normal theory in both directions: the test is weaker than the theory predicts at $n = 5$ and 10, and stronger at $n = 25$ and 50. The older adults' pressures are skewed to the right (skewness 0.75). With a right-skewed population the sample mean and standard deviation rise and fall together, as [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] measured for the all-adult population. So the samples whose means are high enough to reject tend also to have large standard errors, which works against rejection. That is consistent with the loss of power at the small sample sizes. The gain at the larger ones is an observation from this simulation, and no general rule is claimed for it. For skewed data, the normal-theory figure is a guide, not a guarantee. Simulation from a realistic population is the way to check a particular design.

### The trade-off with alpha

For a fixed sample, making $\alpha$ smaller moves the critical values outward. That shrinks the region where a false null is rejected as well as the region where a true one is.

**Example (demanding much stronger evidence).** With 25 older adults, lowering $\alpha$ from 0.05 to 0.001 raises $\beta$ from 0.31 to about 0.90. The table shows the whole range.

| $\alpha$ | Critical value $t_{24,\,1-\alpha/2}$ | $\beta$, simulated | $\beta$, normal theory |
|---|---|---|---|
| 0.10 | 1.711 | 0.189 | 0.218 |
| 0.05 | 2.064 | 0.311 | 0.332 |
| 0.01 | 2.797 | 0.624 | 0.600 |
| 0.001 | 3.745 | 0.903 | 0.857 |

Cutting the Type I error rate from 5% to 0.1% raises the Type II error rate from 31% to 90%. At this sample size, a test that almost never raises a false alarm almost never raises a true one either. The NIST handbook (§7.1.3) states the same trade: the risk $\beta$ increases as the risk $\alpha$ decreases. For a fixed design, the only way to lower both is more information, usually a larger sample. [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]] plans for exactly that.

Which error to guard against more is a question about consequences, as Neyman and Pearson said.

- If $H_0$ is "the new treatment is no better than the old," a Type I error would put an ineffective treatment into use, and a small $\alpha$ is appropriate.
- If $H_0$ is "this exposure is harmless," a Type II error would leave a hazard in place. The cost of missing harm may justify a larger $\alpha$ or, better, a larger study.

The 0.05 convention is a default, not a judgment about the costs in any particular study.

## Practices that raise the Type I error rate

The guarantee $P(\text{reject} \mid H_0) = \alpha$ holds for a test specified in advance and run once. The ASA's fourth principle, "proper inference requires full reporting and transparency" (Wasserstein and Lazar, 2016), concerns the ways that guarantee is lost without any error in arithmetic. Here are three.

### Stopping when the result looks good

A common temptation is to test as data arrive and stop as soon as $p < 0.05$. The script simulated it. It drew samples from a normal population with $H_0$ true and ran a two-sided $t$ test after every 10 observations. It stopped at the first $p < 0.05$ or at a maximum sample size.

**Example (two looks).** With two looks, at 10 and 20 observations, the simulated chance of a false rejection is 8.6%. That is less than 10% (two chances of 5% added) and less than $1 - 0.95^2 = 9.75\%$ (two independent chances). The second test reuses the first 10 observations, so the two tests are positively correlated. A sample that was unremarkable at 10 tends to stay unremarkable at 20, and the second look adds less than an independent test would. Each further look still adds something.

| Largest $n$ allowed | 10 | 20 | 30 | 50 | 100 | 100, testing after every observation from 10 on |
|---|---|---|---|---|---|---|
| Chance of a false rejection | 0.050 | 0.086 | 0.111 | 0.146 | 0.198 | 0.286 |

{{figure: optional-stopping.svg | The chance that a true null hypothesis is rejected when a two-sided t-test at 0.05 is run after every 10 observations and data collection stops at the first p below 0.05. Notice that one look keeps the promised 5%, while two looks give 8.6% and ten looks, up to 100 observations, give 19.8%. Median of 30 runs of 10,000 simulated studies.}}

Each look is another chance for the $p$-value, which wanders when $H_0$ is true, to dip below 0.05. The chances accumulate. With ten looks the real error rate is four times the stated one, and with a test after every observation it passes 28%. With no limit on the sample size it reaches certainty: a test at a fixed level, repeated as the data accumulate, eventually rejects a true null hypothesis with probability 1. [[random-walks-and-martingales|Random Walks and Martingales]] proves this (Theorem 8) and builds tests that keep their level however often they are checked (Corollary 1).

Some designs must monitor accumulating data, such as clinical trials with planned interim analyses. They plan the looks in advance and use stopping boundaries that demand more evidence than a single test would. The boundaries are chosen so that the overall Type I error rate is controlled (ICH E9, 1998, §3.4 and §4.5). The problem is not looking but looking without accounting for it.

### Choosing the side after looking

[[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]] proved, and confirmed by simulation, that choosing a one-sided bound in whichever direction the sample mean fell doubles the miss rate from 5% to 10% when the true mean equals the reference value. The same is true of a one-sided test chosen after seeing the data, since the test and the bound are the same calculation. The chosen test rejects when $t \ge t_{n-1,\,0.95}$ if the sample mean is above $\mu_0$ and when $t \le -t_{n-1,\,0.95}$ if it is below, that is, whenever $|t| \ge t_{n-1,\,0.95}$. Such a "5%" test is a two-sided test at 10%.

### Many tests

Suppose $m$ independent tests are run at $\alpha = 0.05$ and every null hypothesis is true. Each test fails to reject with probability 0.95, so by independence all $m$ fail to reject with probability $0.95^m$. The chance that at least one rejects is therefore $1 - 0.95^m$, which is 0.40 for ten tests. The information retrieval wiki's [[significance-testing|Significance Testing]] works this arithmetic and the Bonferroni correction on comparisons of search engines. The unit on analysis of variance treats it for comparisons among group means in [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]], and the library's [[multiple-testing|Multiple Testing]] unit takes up studies that run thousands of tests at once.

The ASA statement adds that formal multiple testing is not needed for the problem to arise. Whenever a researcher chooses what to report based on the results, the reported $p$-values lose their meaning, unless the reader is told how the choice was made. [[selective-inference|Selective Inference and the Garden of Forking Paths]] measures how far they move and how to correct them.

## What an error rate does not say

$\alpha$ and $\beta$ are long-run frequencies over many uses of a test. They do not transfer to a single result. Greenland and colleagues (2016) list two misreadings that mirror each other.

- **"If you reject the test hypothesis because $P \le 0.05$, the chance you are in error ... is 5%."** (Misinterpretation 10.) If $H_0$ is in fact true, a rejection is an error with certainty; if it is false, a rejection is not an error at all. The 5% is the frequency of rejection over many studies in which $H_0$ and every other assumption are true.
- **"If you accept the null hypothesis because the null P value exceeds 0.05 and the power of your test is 90%, the chance you are in error ... is 10%."** (Misinterpretation 24.) The same reasoning applies. The 10% refers to many studies in which the particular alternative used to compute power is true.

A reader usually wants something else: "given that this result was significant, how likely is it that the effect is real?" That question has an answer only with one more ingredient, the share of tested hypotheses in which there is a real effect to find. The arithmetic is Bayes' theorem. It is the same arithmetic that turns a positive screening test into a probability of disease in [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]]:

- $\alpha$ plays the role of the false positive rate;
- power plays the role of sensitivity;
- the share of real effects plays the role of prevalence.

Suppose a field tests many hypotheses at $\alpha = 0.05$. A share $\pi$ of them are true effects, which the studies detect with power $1 - \beta$. Among all tests, a share $\pi(1 - \beta)$ are true positives and $(1 - \pi)\alpha$ false positives. So the share of significant results that are false is

$$\frac{(1 - \pi)\,\alpha}{(1 - \pi)\,\alpha + \pi\,(1 - \beta)}.$$

**Example (one real effect in ten).** In a field where one tested hypothesis in ten is a real effect, and studies have 80% power, 36% of significant results are false. Of every 1,000 tests, 100 are real effects and 80 of them reach significance. Of the 900 true nulls, 5%, or 45, also reach significance. So 45 of the 125 significant results are false: 0.360, more than a third. The table gives this case and three others.

| Share of tested hypotheses with a real effect $\pi$ | Power | Share of significant results that are false |
|---|---|---|
| 0.5 | 0.80 | 0.059 |
| 0.5 | 0.25 | 0.167 |
| 0.1 | 0.80 | 0.360 |
| 0.1 | 0.25 | 0.643 |

When real effects are common and studies well powered, about 6% of significant findings are false, close to what a naive reading of $\alpha$ suggests. When real effects are rare and studies small, nearly two thirds are. The $\alpha$ of each test is 0.05 in every row. This is one reason the ASA statement insists that a $p$-value be read with the design of the study and the external evidence for the effect. It is also one reason that low power matters even to someone who cares only about false positives. When the many tests belong to one study, this share is the positive false discovery rate on which [[q-values|q-values]] are built, and they estimate the share of true nulls from the $p$-values themselves.

## Worked problems

The three problems are posed on this article's own examples, to exercise the two error rates, the arithmetic of many tests and the share of false discoveries once each. The course text's exercises on hypothesis tests are solved in [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]], and its exercise on power in [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]]. Every number is recomputed by the article's script.

**Problem 1 (the Type II error rate of a $z$ test).** *For the older adults, the true mean is 10.4883 mm Hg above the null value and the standard deviation is 21.024 mm Hg (the article's 10.49 and 21.02 before rounding). Treating that standard deviation as known, find $\beta$ for the two-sided $z$ test with $n = 25$ at $\alpha = 0.05$ and at $\alpha = 0.01$.*

*Solution.* $\beta$ is 0.297 at $\alpha = 0.05$ and 0.532 at $\alpha = 0.01$. The standard error is $21.024/\sqrt{25} = 4.2048$, so the true mean lies $\lambda = 10.4883/4.2048 = 2.4944$ standard errors above the null value. (With the rounded 10.49 and 21.02, $\lambda$ is 2.495 and $\beta$ is 0.296 at $\alpha = 0.05$, which is why the unrounded values are used here.) Under the alternative the statistic $z$ is normal with mean $\lambda$ and standard deviation 1, as in the figure of the two error regions. The test fails to reject when $-z_{1-\alpha/2} < z < z_{1-\alpha/2}$, so

$$\beta = \Phi\left(z_{1-\alpha/2} - \lambda\right) - \Phi\left(-z_{1-\alpha/2} - \lambda\right).$$

At $\alpha = 0.05$: $\beta = \Phi(1.9600 - 2.4944) - \Phi(-1.9600 - 2.4944) = \Phi(-0.5344) - \Phi(-4.4544) = 0.2965 - 0.000004 = 0.297$.

At $\alpha = 0.01$: $\beta = \Phi(2.5758 - 2.4944) - \Phi(-2.5758 - 2.4944) = \Phi(0.0814) - \Phi(-5.0702) = 0.5324 - 0.0000002 = 0.532$.

Lowering $\alpha$ from 0.05 to 0.01 moves the upper critical value from below the center of the alternative distribution to just above it, so $\beta$ passes one half. The $t$ test, which must also estimate $\sigma$, has the larger values in the article's table of normal theory, 0.332 and 0.600.

**Problem 2 (how many tests before a false alarm is likely).** *Independent tests of true null hypotheses are run at $\alpha = 0.05$. (a) How many tests make the chance of at least one rejection exceed one half? (b) If ten tests are each run at 0.005 instead, what is the chance of at least one rejection? (c) Two independent studies test true null hypotheses. What is the chance that both report $p \le 0.05$?*

*Solution.* (a) Fourteen tests. The chance of at least one rejection among $m$ is $1 - 0.95^m$. It exceeds one half when $0.95^m < 0.5$, that is, when $m > \ln 0.5/\ln 0.95 = 13.51$. Directly, $1 - 0.95^{13} = 0.487$ and $1 - 0.95^{14} = 0.512$.

(b) The chance is $1 - 0.995^{10} = 0.0489$, just under 0.05. Dividing $\alpha$ by the number of tests is the Bonferroni correction of [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]], which keeps the chance of any false rejection at or below the original $\alpha$.

(c) The chance is $0.05 \times 0.05 = 0.0025$. Under a true null hypothesis each $p$-value is uniform on $[0, 1]$, so each is at most 0.05 with probability 0.05, and the studies are independent. A false finding that replicates in an independent study is twenty times rarer than a false finding.

**Problem 3 (false discoveries in a low-powered field).** *In a field, one tested hypothesis in five is a real effect and studies have 50% power. (a) What share of results significant at $\alpha = 0.05$ are false? (b) What does the share become if the field adopts $\alpha = 0.005$ and the power stays at 50%?*

*Solution.* (a) The share is 0.286. Of every 1,000 tests, 200 are real effects and half of them, 100, reach significance. Of the 800 true nulls, 5%, or 40, also reach significance. So 40 of the 140 significant results are false, $40/140 = 0.286$. The formula gives the same: $(0.8 \times 0.05)/(0.8 \times 0.05 + 0.2 \times 0.5) = 0.04/0.14$.

(b) The share becomes 0.038. Now 0.5% of the 800 true nulls, or 4, reach significance, against the same 100 true positives: $4/104 = 0.038$. The condition matters. For a fixed sample size, lowering $\alpha$ lowers the power as well, as the trade-off table showed, so holding the power at 50% requires larger studies.

## What we have learned

A test can be wrong in two ways. Its Type I error rate is fixed by the critical value, and it held at 5% for normal data; for skewed blood pressures it held roughly for two-sided tests but tilted badly for one-sided ones. Under a true null the $p$-value is uniform. The Type II rate is not chosen: for the older adults it was 75% with 10, 31% with 25, 4% with 50. Lowering $\alpha$ raises $\beta$. Optional stopping, choosing the side and selective reporting break the Type I guarantee without any arithmetic error. And an error rate describes a procedure, not the chance that one result is wrong.

The table of $\beta$ against $n$ points to the remedy for the older-adult study: a larger sample. How large, for a given difference and a given chance of finding it, is a calculation. The next article, [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]], derives the power of the test and turns it into a sample size.

## In Python

The error rates of a test can be checked for any population by simulation in a few lines.

```python
import numpy as np
from scipy import stats

rng = np.random.default_rng(0)
x = rng.standard_normal((10_000, 10))                # H0 true: mean 0
p = stats.ttest_1samp(x, 0, axis=1).pvalue
print((p < 0.05).mean())                             # about 0.05: Type I error rate

y = rng.normal(0.5, 1.0, (10_000, 10))               # H0 false: mean 0.5 sigma
p = stats.ttest_1samp(y, 0, axis=1).pvalue
print((p >= 0.05).mean())                            # about 0.71: Type II error rate
```

Every number in this article is computed by `tools/experiments/applied-statistics/type-i-and-type-ii-errors.py` in the site's repository, which samples from the NHANES 2017 to 2018 files and implements the $t$ and noncentral $t$ distributions directly; they were checked against scipy 1.17.1.

## References

- Greenland, S., Senn, S. J., Rothman, K. J., Carlin, J. B., Poole, C., Goodman, S. N., and Altman, D. G. (2016). Statistical tests, P values, confidence intervals, and power: a guide to misinterpretations. *European Journal of Epidemiology*, 31(4), 337–350.
- ICH (1998). *E9: Statistical Principles for Clinical Trials*. International Council for Harmonisation. https://database.ich.org/sites/default/files/E9_Guideline.pdf
- Lehmann, E. L., and Romano, J. P. (2005). *Testing Statistical Hypotheses* (3rd ed.). Springer. Chapter 3, "Uniformly Most Powerful Tests", and Chapter 5, "Unbiasedness: Applications to Normal Distributions; Confidence Intervals".
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographic Variables and Sample Weights (DEMO_J) and Blood Pressure (BPX_J) data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Neyman, J., and Pearson, E. S. (1933). On the problem of the most efficient tests of statistical hypotheses. *Philosophical Transactions of the Royal Society of London, Series A*, 231, 289–337.
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.1.3 (What are statistical tests?). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Wasserstein, R. L., and Lazar, N. A. (2016). The ASA statement on p-values: Context, process, and purpose. *The American Statistician*, 70(2), 129–133. https://doi.org/10.1080/00031305.2016.1154108
