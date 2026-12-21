---
title: Comparing Systems with Significance Tests
summary: Deciding whether a difference in retrieval effectiveness is real. Why the topic is the unit of evidence and the comparison is paired; the paired t-test, sign test, Wilcoxon signed-rank test, randomization test and shifted bootstrap, each worked by hand on a ten-topic example built so that they disagree, and why the bootstrap's null distribution is narrower; how the field's choice of test changed from van Rijsbergen (1979) to TREC comparisons and a 2019 simulation; BM25 with and without stemming on Cranfield's 225 queries, paired and unpaired; how many topics an experiment needs, measured on Cranfield subsets and planned by formula; many comparisons; four worked problems.
tags: information retrieval, evaluation, statistics, significance testing
parent: retrieval-evaluation
---

Retrieval systems are compared by paired tests over topics, because per-topic differences scatter far less than scores do. For BM25 with and without the Porter stemmer on Cranfield's 225 queries (MAP 0.307 against 0.282), every paired test finds the 0.024 gain significant ($p$ 0.0003 to 0.0019); an unpaired t-test gives 0.27. On a ten-topic example built to split them, five tests range from $p = 0.0002$ (shifted bootstrap) to 0.109 (sign test). On TREC runs the t, randomization and bootstrap tests agreed (Smucker, Allan and Carterette, 2007); a 2019 simulation found the first two reliable and the bootstrap prone to false alarms. About 158 topics give 80% power for the stemmer's effect; Cranfield subsets of 50 detected it 32% of the time. Limits: one collection, one measure; many comparisons need a correction.

BM25 with the [[porter-stemmer|Porter stemmer]] reaches a [[mean-average-precision|mean average precision]] of 0.307 on Cranfield's 225 queries, and 0.282 without it. Whether the stemmer helps looks settled, until one sees how much average precision moves from query to query: for either system its standard deviation across queries is 0.23–0.24, roughly ten times the gain. The same system scores near 1 on some queries and near 0 on others. Compared as two lists of 225 scores, the systems are not significantly different ($p = 0.27$). Compared query by query, the stemmer wins 129 times, loses 83 times, and the gain is significant at $p = 0.001$. The data are the same; the question asked of them is not.

A **significance test** asks how surprising an observed difference would be if the two systems were equally effective, and reports the answer as a p-value. The general logic of a test, the p-value and its common misreadings have their home in [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]]. Three things are particular to comparing retrieval systems: the evidence comes in pairs, one pair of scores per topic; topic sets are small, often 50; and per-topic scores are bounded and often skewed, so the assumptions of the classical tests are in doubt. Which test to trust under those conditions has been argued in the field since at least 1968.

This article assumes [[test-collections|Test Collections and the Cranfield Paradigm]] and [[mean-average-precision|Mean Average Precision]], and the statistics of [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]] and [[paired-samples-t-test|The Paired Samples t-Test]]. It is the home of significance testing for retrieval comparisons: which test to use on per-topic scores, how many topics an experiment needs, and what many comparisons do. The tests themselves are derived on the statistics pages it links. It follows Smucker, Allan and Carterette (2007, 2009), Sakai (2014, 2016) and Urbano, Lima and Hanjalic (2019). The Cranfield numbers and every Monte Carlo figure are computed by `tools/experiments/cranfield/significance.py` (30 seeds; medians and interquartile ranges reported), the hand-sized numbers and worked problems by `tools/experiments/eval_measures/worked_examples.py`, and the figures by `tools/figures/significance-testing.py`. Worked numbers are rounded at the last digit shown.

## Topics are the unit of evidence

In a retrieval comparison both systems are run on the same topics, so the evidence is **paired**: for each topic there is one score for system A and one for system B, and the quantity of interest is the per-topic difference. A topic that is hard for one system is usually hard for the other, so the difference cancels much of the topic-to-topic variation that dominates the raw scores and leaves the system-to-system variation. Treating the two systems' scores as independent samples would bury a consistent difference under the variation between topics; [[paired-samples-t-test|The Paired Samples t-Test]] derives why pairing removes that variation.

A small example built for this page makes the tests' differences visible. On ten topics, system B has a MAP of 0.470 and system A has 0.434. Average precision on each topic:

| Topic | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | Mean |
|---|---|---|---|---|---|---|---|---|---|---|---|
| System A | 0.42 | 0.31 | 0.55 | 0.28 | 0.61 | 0.47 | 0.35 | 0.52 | 0.39 | 0.44 | 0.434 |
| System B | 0.45 | 0.36 | 0.54 | 0.33 | 0.66 | 0.49 | 0.41 | 0.58 | 0.37 | 0.51 | 0.470 |
| B − A | 0.03 | 0.05 | −0.01 | 0.05 | 0.05 | 0.02 | 0.06 | 0.06 | −0.02 | 0.07 | 0.036 |

B is better on eight topics and worse on two, by small margins. A difference of 0.036 could be a real improvement, or the result of which ten topics happened to be chosen.

Each test starts from a **null hypothesis**: that the two systems are equally effective, so the differences are only noise. It computes a **p-value**, the probability of a difference at least as large as the one observed if the null hypothesis were true. A small p-value, conventionally below 0.05, is taken as evidence that the difference is real. A p-value is not the probability that the systems are equal, nor a measure of how large the difference is; [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]] sets out these and the other misreadings. The five tests below differ in what they compute from the ten differences, and so in the question they answer.

## The paired t-test

The **paired t-test** treats the per-topic differences $d_1, \dots, d_n$ as a sample from a normal distribution and asks whether its mean is zero. The test statistic is

$$t = \frac{\bar{d}}{s_d / \sqrt{n}},$$

where $\bar{d}$ is the mean difference and $s_d$ the standard deviation of the differences. In the ten-topic example, $\bar{d} = 0.036$, $s_d = 0.0306$ and $n = 10$:

$$t = \frac{0.036}{0.0306 / \sqrt{10}} = 3.72,$$

with $n - 1 = 9$ degrees of freedom. The two-sided p-value is 0.005, and under the t-test the improvement is significant.

**Stated exactly.** The null hypothesis is that the per-topic differences are independent draws from a normal distribution with mean zero. Under it, $t$ follows Student's t distribution with $n - 1$ degrees of freedom, and the two-sided p-value is $P(\lvert T \rvert \ge \lvert t \rvert)$ for $T$ with that distribution. [[paired-samples-t-test|The Paired Samples t-Test]] derives the test, with its assumptions.

### The t-test on ten topics, step by step

Each step of the paired t-test on the ten-topic example has a reason.

**1. The mean difference.** $\bar{d} = (0.03 + 0.05 - 0.01 + \dots + 0.07)/10 = 0.36/10 = 0.036$. This is the estimate of how much better B is.

**2. How much the differences scatter.** Each difference's deviation from the mean, and its square:

| Topic | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| $d_i$ | 0.03 | 0.05 | −0.01 | 0.05 | 0.05 | 0.02 | 0.06 | 0.06 | −0.02 | 0.07 |
| $d_i - \bar{d}$ | −0.006 | 0.014 | −0.046 | 0.014 | 0.014 | −0.016 | 0.024 | 0.024 | −0.056 | 0.034 |
| $(d_i - \bar{d})^2 \times 10^4$ | 0.36 | 1.96 | 21.16 | 1.96 | 1.96 | 2.56 | 5.76 | 5.76 | 31.36 | 11.56 |

The squares sum to $84.4 \times 10^{-4} = 0.00844$. The sample variance divides by $n - 1 = 9$ rather than 10, because the deviations are measured from $\bar{d}$, which was fitted to these same ten numbers and so sits closer to them than the true mean would; dividing by 9 corrects that bias, as [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] derives. So $s_d^2 = 0.00844/9 = 0.000938$ and $s_d = 0.0306$.

**3. The standard error of the mean.** A mean of $n$ independent differences varies less than one difference does, by a factor of $\sqrt{n}$: $s_d/\sqrt{10} = 0.0306/3.162 = 0.00968$. If the experiment were repeated on ten new topics, $\bar{d}$ would typically land about 0.01 away from where it landed this time.

**4. The ratio.** $t = 0.036/0.00968 = 3.72$: the observed mean is 3.7 standard errors from zero.

**5. The reference distribution.** If the true mean difference were zero and the differences normal, $t$ would follow Student's t distribution with 9 degrees of freedom. It has heavier tails than the [[normal-distribution|normal distribution]], because $s_d$ is itself an estimate from only ten numbers and is sometimes too small; [[chi-squared-and-t-distributions|The Chi-Squared and t Distributions]] derives it. For a two-sided test at 0.05 the critical value is 2.262 (against 1.96 for the normal). The probability of $|t| \geq 3.72$ is 0.0048. That number is the area in the two tails of the t density beyond $\pm 3.72$, computed by software (the script integrates the density numerically and agrees with scipy). A printed table gives the same verdict without it: the two-sided 0.005 critical value for 9 degrees of freedom is 3.690, and 3.72 lies just beyond it, so $p$ is just under 0.005.

The same numbers give a 95% [[confidence-intervals|confidence interval]] for the true difference, $\bar{d} \pm 2.262 \times 0.00968 = [0.014, 0.058]$. The interval excludes zero exactly when the two-sided test is significant at 0.05, and it says more than the p-value: the data are consistent with an improvement as small as 0.014 or as large as 0.058.

The t-test assumes that the differences are roughly normal. Per-topic differences in retrieval measures often are not: they are bounded between −1 and 1 and sometimes dominated by a few topics. How much that matters is an empirical question, and the field's answer is told under "How the field chose its test" below. On TREC runs of 50 topics, Smucker, Allan and Carterette (2007, §§4, 5.2) found the t-test's p-values agreeing closely with those of the randomization test, which does not assume normality. The sign test and the Wilcoxon test drop the assumption in other ways, and pay for it in other ways.

## The sign test

The **sign test** ignores how large each per-topic difference is and counts only its direction. If the systems were equally effective, each topic would be equally likely to favor either system, so the number of topics favoring B would follow a [[binomial-distribution|binomial distribution]] with probability 1/2.

**Example (eight wins in ten is not enough).** B wins 8 of the 10 topics of the ten-topic example, and under the sign test that is not significant at 0.05. If each topic were a fair coin, the probability of 8 or more wins out of 10 is $(\binom{10}{8} + \binom{10}{9} + \binom{10}{10})/2^{10} = (45 + 10 + 1)/1024 = 56/1024$, and doubling for a two-sided test gives $p = 112/1024 = 0.109$. Under the sign test, the improvement is **not** significant.

**Stated exactly.** The null hypothesis is that on each topic a positive and a negative difference are equally likely, independently across topics. Topics with a difference of exactly zero are dropped, leaving $n'$ topics. Under the null hypothesis the number $W$ of positive differences is binomial with $n'$ trials and probability 1/2. With $w$ positive differences observed and $m = \max(w, n' - w)$, the two-sided p-value is $2\,P(W \ge m)$, capped at 1. [[sign-and-signed-rank-tests|The Sign Test and the Wilcoxon Signed-Rank Test]] treats it as an exact binomial test.

The sign test makes no assumption about the shape of the differences, but it discards their sizes: a topic B wins by 0.07 counts the same as one it wins by 0.02. With few topics it therefore has little power to detect real differences. Its indifference to size was once its recommendation. Van Rijsbergen (1979, ch. 7, "Significance tests") chose it for retrieval experiments because it "makes very few assumptions", and because a test that counts only directions does not let the result be "unduly influenced by excellent retrieval performance on one query". Worked problem 1 below shows the cost of that choice when the claim to be tested is a difference in means.

Ties need a decision. Van Rijsbergen advised fixing in advance how small a difference counts as a tie, since a measure computed to many decimal places can differ only in the tenth. Smucker, Allan and Carterette (2007, §2.3) tested this variant on one pair of TREC 3 runs and found it sensitive to the threshold: a minimum difference of 0.01 in average precision gave $p = 0.3604$, and one of 0.05 gave 0.0987.

## The Wilcoxon signed-rank test

The **Wilcoxon signed-rank test** sits between the sign test and the tests that use the raw per-topic differences. It replaces each difference by the rank of its absolute size, then gives the rank the difference's sign. The test statistic is the smaller of the two rank sums, the positive and the negative (Smucker, Allan and Carterette, 2007, §2.2). Tied absolute values share the average of the ranks they span. In the ten-topic example, working in hundredths:

| Topic | 3 | 6 | 9 | 1 | 2 | 4 | 5 | 7 | 8 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| $\lvert d_i \rvert \times 100$ | 1 | 2 | 2 | 3 | 5 | 5 | 5 | 6 | 6 | 7 |
| Rank | 1 | 2.5 | 2.5 | 4 | 6 | 6 | 6 | 8.5 | 8.5 | 10 |
| Sign | − | + | − | + | + | + | + | + | + | + |

The negative ranks are topic 3's 1 and topic 9's 2.5, so $W^- = 3.5$. The positive ranks sum to $W^+ = 55 - 3.5 = 51.5$, since the ranks always total $n(n+1)/2 = 55$. Under the null hypothesis each rank is equally likely to carry either sign. Enumerating all $2^{10} = 1{,}024$ sign patterns, 12 give a smaller rank sum of 3.5 or less. The exact two-sided p-value is therefore $12/1024 = 0.012$.

The 12 patterns can be listed. A negative rank sum of at most 3.5 can be made only from the three smallest ranks, 1 (topic 3), 2.5 (topic 6) and 2.5 (topic 9), since the next rank is 4. The sets of topics given a negative sign are: none (sum 0); topic 3 (sum 1); topic 6 (2.5); topic 9 (2.5); topics 3 and 6 (3.5); topics 3 and 9 (3.5). Topics 6 and 9 together give 5, which is too large. That is six patterns, the observed one among them, and each has a mirror image in which the same topics are the only positive ones, so that the positive rank sum is the small one. Six and six make 12.

The ranks keep the order of the magnitudes but not the magnitudes themselves: topic 10's difference of 0.07 counts 10, and topic 1's 0.03 counts 4, although one is more than twice the other. Wilcoxon (1945) offered the test as a way to "obtain a rapid approximate idea of the significance of the differences", and replacing differences by ranks is what made its null distribution possible to tabulate by hand (Smucker, Allan and Carterette, 2007, §2.2). That null distribution is the randomization distribution described next, applied to ranks instead of differences, and the sign test is the same thing applied to signs alone (§§2.2–2.3). Van Rijsbergen (1979, ch. 7) set the Wilcoxon test aside for retrieval data because it assumes that the differences are continuous and symmetric, "neither of which is normally met in IR data".

## The randomization test

The **randomization test**, also called a permutation test, asks directly how unusual the observed difference would be if the labels "A" and "B" were arbitrary. If the systems were equivalent, then on each topic, swapping which score belongs to which system would be equally plausible. A swap flips the sign of that topic's difference. With 10 topics there are $2^{10} = 1{,}024$ ways to assign signs. For each, we compute the mean difference and count how many are at least as extreme as the observed 0.036. In the ten-topic example, 14 of the 1,024 assignments are, so

$$p = \frac{14}{1024} = 0.014.$$

The improvement is significant, though less decisively than under the t-test.

**Stated exactly.** The null hypothesis is that, on every topic, the two systems' scores are exchangeable: the pair $(a_i, b_i)$ was as likely to occur as $(b_i, a_i)$, independently across topics. Exchanging a pair turns $d_i$ into $-d_i$, so under the null hypothesis the $2^n$ vectors $(\pm d_1, \dots, \pm d_n)$ are equally likely. The statistic is the mean difference $\bar{d}$, and the two-sided p-value is the fraction of the $2^n$ sign assignments whose mean is at least $\lvert \bar{d} \rvert$ in absolute value, the observed assignment included. No distribution is assumed for the differences, and the topics are not assumed to be a random sample from anything. The name recalls experiments in which the experimenter assigns treatments at random, so that the null distribution is created by the assignment itself ([[randomized-experiments|Randomized Experiments]]); in a system comparison the exchangeability is an assumption instead. The test can use any statistic, which is the property its advocates in retrieval stress (Smucker, Allan and Carterette, 2007, §5.2): the median difference, or a difference in another measure, is tested the same way.

For larger topic sets, enumerating every assignment is infeasible, and a random sample of, say, 100,000 assignments is used instead. The observed assignment counts as one of the sample: if $b$ of $B$ sampled assignments are at least as extreme, the p-value is $(b + 1)/(B + 1)$, not $b/B$, which [[permutation-tests|Permutation Tests]] proves valid at every $B$ (Theorem 6):

```python
import random


def randomization_test(a, b, trials=100_000, seed=0):
    """Two-sided paired randomization test on per-topic scores a and b."""
    rng = random.Random(seed)
    diffs = [y - x for x, y in zip(a, b)]
    observed = abs(sum(diffs) / len(diffs))
    extreme = 0
    for _ in range(trials):
        total = sum(d if rng.random() < 0.5 else -d for d in diffs)
        if abs(total / len(diffs)) >= observed - 1e-12:
            extreme += 1
    return (extreme + 1) / (trials + 1)
```

{{figure: randomization-null.svg | The randomization test's null distribution for the ten-topic example: the mean difference for each of the 1,024 ways of assigning signs to the ten differences, each equally likely if the systems are equivalent. Notice that the distribution is symmetric about zero and mostly lies between about -0.03 and +0.03. Only the 14 assignments in the two marked tails, 7 on each side, are at least as far from zero as the observed 0.036.}}

The 14 extreme assignments come in mirror pairs. The observed assignment itself is one, and flipping every sign gives its mirror image at −0.036. Six more reach at least +0.036:

- making topic 3, topic 9, or both positive raises the mean to 0.038, 0.040, or 0.042;
- three further patterns trade one of those gains for a loss elsewhere: topics 6 and 9 flipped (0.036), topics 3, 6 and 9 (0.038), and topics 1, 3 and 9 (0.036).

Each of the seven has a mirror on the negative side, so the two-sided p-value is twice the one-sided $7/1024$.

A Monte Carlo p-value is itself an estimate. With 100,000 samples, 30 runs of the sampled test with different seeds gave a median of 0.0137 and an interquartile range of 0.0135 to 0.0140, around the exact 0.0137. (These were computed with numpy's generator in `tools/experiments/cranfield/significance.py`; the code above with seed 0 gives 0.0146.) The sampling error, a few ten-thousandths, is negligible for deciding at 0.05, and worth remembering when a p-value is reported to four places.

### What the randomization test responds to

The randomization test responds to the consistency of a difference across topics, not only to its mean.

**Example (the whole gain on one topic).** Suppose the whole 0.36 of total improvement came from one topic: nine differences of zero and one of 0.36. The mean difference is the same 0.036, and the randomization test's p-value is now 1. Every sign assignment gives a mean of either +0.036 or −0.036, so all 1,024 are as extreme as the observed one. The t-test gives $p = 0.34$. One topic carrying the whole gain is no evidence that the next topic will show any gain, and both tests say so.

## The bootstrap

The **bootstrap** takes a different route to the same question. It treats the ten topics as a sample from a population of possible topics, and imitates drawing new samples by resampling the ten observed differences **with replacement**: a bootstrap sample of ten might contain topic 7 three times and topic 3 not at all. Repeating this many times, and computing the mean difference of each resample, gives the bootstrap distribution of the mean. [[bootstrap-method|The Bootstrap Method]] treats the method in general, and [[paired-comparisons-of-models|Paired Comparisons of Models]] applies the paired bootstrap to model evaluations.

Two things are read from the bootstrap distribution of the ten-topic example:

- A **confidence interval.** The 2.5th and 97.5th percentiles of 100,000 resampled means are 0.017 and 0.053 (identical to three decimals over 30 seeds). This is the [[bootstrap-confidence-intervals|percentile interval]], the bootstrap's counterpart of the t interval [0.014, 0.058], and here it is narrower.
- A **p-value by the shift method** (Smucker, Allan and Carterette, 2007, §2.4). The bootstrap distribution is centered on the observed mean, not on zero. The shift method moves it to have mean zero, takes that as the null distribution, and counts the resampled means at least 0.036 from zero. Here that gives $p = 0.00016$ (median of 30 seeds; IQR 0.00014 to 0.00019), almost a hundred times smaller than the randomization test's 0.014.

The shift is an approximation: it assumes that the null distribution has the same shape as the bootstrap distribution, where the other tests construct their null distributions directly (Smucker, Allan and Carterette, 2007, §2.4). Its null hypothesis is also of a different kind. The bootstrap, like the t-test, takes the two systems' scores to be random samples from a population, and Smucker, Allan and Carterette argue (§5.2) that this rarely holds in retrieval: TREC topics are "hand selected" to meet criteria such as the number of relevant documents they are expected to have, and neither the assessors nor the documents are random either.

{{figure: bootstrap-vs-randomization.svg | Two null distributions for the same ten differences, both drawn as probability densities so their heights can be compared. Bars: the randomization distribution. Line: the shifted bootstrap distribution from 2,000 resamples. Notice that the bootstrap is visibly narrower and taller. The dashed lines mark the observed difference of plus or minus 0.036; the randomization distribution still has a little mass beyond them, the bootstrap almost none.}}

### Why the bootstrap's null distribution is narrower

On the ten-topic example the bootstrap's null distribution is narrower than the randomization test's because flipping signs leaves the observed effect inside the null distribution's spread, while shifting the bootstrap removes it. The two spreads can be computed exactly.

Flipping signs at random gives each difference a mean of zero and a variance of $d_i^2$, so the randomization distribution of $\bar{d}$ has variance $\sum d_i^2 / n^2$. Resampling with replacement draws from the ten values, whose variance is $\sum (d_i - \bar{d})^2 / n$, so the bootstrap mean has variance $\sum (d_i - \bar{d})^2 / n^2$. Since $\sum d_i^2 = \sum (d_i - \bar{d})^2 + n\bar{d}^2$, the randomization null is wider by exactly the term that the observed effect contributes. The two standard deviations are

$$\sqrt{0.0214}/10 = 0.0146 \quad \text{versus} \quad \sqrt{0.00844}/10 = 0.0092.$$

How much wider depends on the size of the effect relative to its scatter, and on the number of topics only through a factor $n/(n-1)$. Because $\sum (d_i - \bar{d})^2 = (n-1)s_d^2$, the extra term is $\frac{n}{n-1}(\bar{d}/s_d)^2$ times the scatter term. In the ten-topic example $\bar{d}/s_d = 0.036/0.0306 = 1.18$, and the extra term, 0.01296, is 1.54 times the scatter term, 0.00844. For BM25 with and without stemming on Cranfield, $\bar{d}/s_d = 0.22$ and the extra term is about 5% of the scatter term, so the two null distributions nearly coincide. The number of topics matters mainly through the differences a test is needed for. A difference at the edge of significance at 0.05 has $t$ equal to the critical value, 2.262 at ten topics and 2.010 at fifty, and so $\bar{d}/s_d = t/\sqrt{n}$ is about 0.72 at ten topics and 0.28 at fifty. The extra term is then $t^2/(n-1)$ times the scatter term: 0.57 at ten topics and 0.08 at fifty. On small topic sets, then, the borderline cases are the ones where the shifted bootstrap's null distribution is noticeably narrower than the randomization test's. This derivation is the site's. It is consistent with what Smucker, Allan and Carterette measured: on TREC runs of 50 topics, a "small but noticeable systematic bias towards smaller p-values for the bootstrap" (2007, §4), a bias that grew as they cut the topic sets to 40, 30, 20 and 10 (2009, §3).

[[plug-in-principle|The Plug-In Principle and Why the Bootstrap Works]] gives the theory: the bootstrap replaces the population of topics by the empirical distribution of the observed ones, and the page proves the exact bootstrap variance used above and that the bootstrap is consistent for the mean as the sample grows. Ten topics are far from that limit.

## Why the five tests disagree

On the ten-topic example, four tests find the improvement significant at 0.05 and the sign test does not:

| Test | Uses | p-value | Significant at 0.05? |
|---|---|---|---|
| Paired t-test | magnitudes, assumes normality | 0.005 | yes |
| Randomization test | magnitudes, exact | 0.014 | yes |
| Wilcoxon signed-rank | ranks of magnitudes | 0.012 | yes |
| Bootstrap, shift method | magnitudes, resampled | 0.0002 | yes |
| Sign test | directions only | 0.109 | no |

The tests use different information and make different assumptions:

- the sign test uses only directions;
- the Wilcoxon test uses the order of the magnitudes, not the magnitudes;
- the t-test uses the magnitudes and assumes that the differences are a normal random sample;
- the randomization test uses the magnitudes and assumes only that the labels are exchangeable under the null hypothesis;
- the bootstrap uses the magnitudes and assumes that the topics are a random sample from a population that the observed ten represent well.

The ten-topic example was built to make the tests disagree, but real runs do it too. Smucker, Allan and Carterette (2007, §§2.1–2.6) worked one pair of runs submitted to TREC 3, scored on its 50 topics: system A had a MAP of 0.258 and system B 0.206. The two-sided p-values were 0.0138 for the randomization test (100,000 samples), 0.0107 for the shifted bootstrap, 0.0153 for the t-test, 0.0560 for the Wilcoxon test and 0.3222 for the sign test, on 29 wins in 50. The three tests that use the differences themselves agree; the two that replace them with ranks or signs would not have found it significant at 0.05. Hull's advice, as Smucker, Allan and Carterette (§5.2) report it, was to compute several tests and, where they disagree, look again at the experiment and at what each test assumes. On the ten-topic example the five tests disagree because each answers its own question about the same ten numbers.

## How the field chose its test

The choice of test for retrieval comparisons has changed over four decades, first by argument and then by measurement.

**No test fits (1979).** Van Rijsbergen (1979, ch. 7, "Significance tests") agreed with an earlier finding "that there are no known statistical tests applicable to IR". Of parametric tests, the t-test among them, he wrote: "Parametric tests are inappropriate because we do not know the form of the underlying distribution." The Wilcoxon test needs symmetric, continuous differences. He settled on the sign test, which "can be used conservatively" although its own assumptions are not fully met.

**An argument for the t-test (1993).** Hull (1993) described a wider range of tests and noted, in his abstract, that they "have often been ignored in the past" because most assume normality, which "is not strictly valid for the standard performance measures"; the assumption can be checked with diagnostic plots, and non-parametric tests used where it fails. He argued that the t-test "is relatively robust to many violations of normality", seriously compromised only by "heavy skewness" or "large outliers" (p. 334, as quoted by Sakai, 2014, p. 5), especially with large samples, as Urbano, Lima and Hanjalic (2019, §2) summarize him. They also note that this was an argument without empirical results.

**The t-test is more reliable than the rank tests (2005).** Sanderson and Zobel (2005) supplied evidence of one kind. Splitting TREC ad hoc topics into halves of 25 and asking how often the halves agreed (as Urbano, Lima and Hanjalic, 2019, §2, describe the method), they found the t-test "highly reliable (more so than the sign or Wilcoxon test)", and "far more reliable than simply showing a large percentage difference" in a measure (abstract).

**Three tests agree, two do not (2007).** Smucker, Allan and Carterette (2007) computed all five tests, and a sign test with a minimum difference, for every pair of the 18,820 pairs of ad hoc runs submitted to TRECs 3 and 5 to 8, each pair scored by MAP on 50 topics (§3). On the 11,986 pairs where some test gave $p \ge 0.0001$, the randomization, t and bootstrap tests differed from one another by a root mean square of about 0.01 in p-value, while the Wilcoxon test differed from each of them by 0.153 and the sign test by about 0.26 (§4, Table 1). They concluded that the Wilcoxon and sign tests "should no longer be used" (§1), and that their use "should be discontinued for measuring the significance of a difference between means" (abstract), on the principle that "a test should test the same statistic that a researcher reports" (§1); they recommended the randomization test. All their runs had 50 topics, which they called "a large sample"; at smaller sizes, they wrote, a researcher "must be wary of the t-test" (§5.2).

**The t-test still agrees on ten topics (2009).** Smucker, Allan and Carterette (2009) then cut the same run pairs to 40, 30, 20 and 10 topics. Agreement among the three tests fell as topics fell (for pairs with $0.0001 < p < 0.5$, the root mean square difference between the randomization and t tests rose from 0.005 at 50 topics to 0.027 at 10; Table 1), and the bootstrap's bias toward smaller p-values grew. With fewer topics the randomization test also "tended to produce smaller p-values than the t-test for p-values less than 0.1" (abstract). They "found little to no evidence to reject the t-test", which "appears suitable even for smaller sample sizes when the test statistic is the mean", and they still recommended the randomization test for a distribution-free test or a statistic other than the mean (§4).

**Error rates with a known answer (2019).** Agreement between tests is not the same as being right: two tests can agree and both be wrong. Urbano, Lima and Hanjalic (2019) simulated new topics from models fitted to TREC ad hoc and web runs, so that the true difference was known, and computed over 500 million p-values across five measures, topic sets of 25, 50 and 100, and a range of significance levels (§1.2). They conclude that the t and permutation tests "maintain the Type I error rate at the α level", making the simpler t-test their first recommendation; that the shifted bootstrap "shows a systematic bias towards small p-values and is therefore more prone to Type I errors", a bias that larger topic sets reduce but that leads them to propose its discontinuation too; and that the Wilcoxon and sign tests should be discontinued "for being unreliable" (§1.2). Their conclusions rest on how well the simulation reproduces real runs.

Practice moved in the same direction. In Sakai's (2016, §5) review of SIGIR and TOIS papers from 2006 to 2015, 65% of the 464 papers that tested a difference between two systems used the paired t-test and 21% the Wilcoxon test, and the share using the Wilcoxon test was lower in 2015 than in 2006.

## A real comparison: does stemming help on Cranfield?

Stemming helps BM25 on Cranfield, and every paired test says so. The two systems are BM25 ($k_1 = 1.2$, $b = 0.75$) with and without the Porter stemmer, run on all 225 Cranfield queries and scored by average precision (`tools/experiments/cranfield/significance.py`). On a comparison like this, with many topics, the tests agree, and the reason for pairing becomes visible.

{{figure: stemming-per-query.svg | Left: each query's average precision without stemming (horizontal) and with it (vertical). Notice that the points spread along the whole diagonal, from near 0 to 1, because queries differ greatly in difficulty. Right: the per-query differences, sorted. Most are small, 129 queries gain and 83 lose, and a few large gains and losses dominate the tails. The mean difference, +0.024, is the dashed line.}}

Pairing shrinks the scatter that a test must see through. Average precision ranges from near 0 to 1 across queries, with standard deviations of 0.24 with the stemmer and 0.23 without it. The per-query differences have a standard deviation of 0.109, less than half as much, because a query that is hard for one system is hard for the other. The mean difference is 0.024 (MAP 0.307 against 0.282).

**Example (the same data, unpaired).** If the pairing is ignored, and the two systems' 225 scores are compared as two independent samples, the difference is no longer significant, as the last row of the table shows:

| Test | Statistic | Two-sided p |
|---|---|---|
| Paired t-test | $t = 0.0243/(0.1093/\sqrt{225}) = 3.34$, 224 df | 0.0010 |
| Randomization (20,000 samples, 30 seeds) | mean difference 0.0243 | 0.0007 (IQR 0.0006 to 0.0008) |
| Bootstrap, shift method (20,000 samples, 30 seeds) | mean difference 0.0243 | 0.0011 (IQR 0.0009 to 0.0012) |
| Wilcoxon signed-rank (13 zero differences dropped) | rank sums | 0.0003 |
| Sign test | 129 wins, 83 losses, 13 ties | 0.0019 |
| Unpaired t-test (wrongly ignoring the pairing) | $t = 1.11$ | 0.27 |

Every paired test finds the improvement significant, and the three that use the magnitudes agree closely, as Smucker, Allan and Carterette (2007) found on TREC. The 95% intervals agree too: the t interval is [0.010, 0.039] and the bootstrap percentile interval [0.010, 0.039].

The last row is the mistake that pairing prevents. Treated as two independent samples of 225 scores, the same data give $p = 0.27$. The unpaired statistic divides the same difference of means by a standard error built from the two systems' own standard deviations, 0.239 with stemming and 0.228 without ([[two-sample-t-test|The Two-Sample t-Test]] derives it):

$$t = \frac{0.02434}{\sqrt{\dfrac{0.2394^2}{225} + \dfrac{0.2277^2}{225}}} = \frac{0.02434}{0.02203} = 1.105,$$

which the table rounds to 1.11 (1.1051 before rounding; with the inputs cut to three figures the quotient would come out as 1.10).

The unpaired test judges the difference against the scatter between queries, 0.23, instead of the scatter of the differences, 0.11. The paired standard error is $0.1093/\sqrt{225} = 0.0073$, a third of the unpaired 0.0220, and that factor of three is the whole difference between $t = 3.34$ and $t = 1.11$. The unpaired test answers a question about two unrelated samples of queries, which is not the experiment that was run.

The size of the effect, the mean difference divided by the standard deviation of the differences, is $0.0243/0.1093 = 0.22$. Unlike the p-value, it does not grow with the number of topics, and it decides how many topics are needed to see the difference reliably.

## How many topics an experiment needs

Fewer topics mean noisier comparisons. Voorhees and Buckley (2002) used TREC results to estimate how often a conclusion that one system beats another would reverse on a different set of topics of the same size. They computed these error rates directly for topic sets of up to 25 topics, extrapolated to larger sets, and reported that the rates were "larger than anticipated", so that researchers "need to take care when concluding one method is better than another, especially if few topics are used" (abstract). Sanderson and Zobel (2005, abstract) drew a consequence for building collections: assessor effort "would be better spent building test collections with more topics, each assessed in less detail". Small topic sets can show a significant difference, as the ten-topic example does, but small effects measured on them are fragile.

Sakai (2016) reviewed 840 SIGIR full papers and 215 TOIS papers from 2006 to 2015 to find experiments that were too small or too large. Most could not be checked: of the 565 papers that reported significance tests, 365 (65%) gave neither p-values nor test statistics (§5). Of the 133 papers whose tests could be analyzed, 38 (29%) had a power of 0.99 or more, so large that a very small effect would be found significant, and 9 (7%) had a power of 0.50 or less (§4.6, Table 6). Sakai observed overpowered experiments that used proprietary data from search-engine companies (§5), and the underpowered papers he discussed in detail were all user studies with few participants (§4.6.2). Sakai recommended reporting [[effect-sizes|effect sizes]] beside p-values, above all for experiments so large that any difference is significant, and, for underpowered user experiments, running pilot studies or taking effect sizes from similar earlier studies to choose the sample size (§5).

### What smaller topic sets would have shown on Cranfield

Cranfield's 225 queries allow a direct look at what smaller topic sets would have shown. For three comparisons with different true differences, the script draws random subsets of $n$ queries (300 subsets for each size, repeated over 30 seeds; medians reported). It records two things:

- how often the subset shows the opposite sign to the full set;
- how often a paired t-test on the subset finds a significant difference in the right direction. This is the **power** of the experiment.

**Example (fifty topics detect the stemmer one time in three).** The stemming improvement is significant on all 225 queries ($p = 0.001$). An experiment with the conventional 50 topics, drawn from the same queries, detects it only 32 percent of the time:

| Queries | Stemming: wrong sign | Stemming: detected | TF-IDF vs BIM: wrong sign | TF-IDF vs BIM: detected |
|---|---|---|---|---|
| 10 | 23% | 6% | 5% | 28% |
| 25 | 12% | 15% | 0.3% | 67% |
| 50 | 3% | 32% | 0% | 94% |
| 100 | 0% | 66% | 0% | 100% |

{{figure: topic-set-size.svg | Left: how often a random subset of Cranfield queries gets the direction of a difference wrong, for three comparisons. Right: how often a paired t-test on the subset detects the difference. Notice that for stemming (a MAP gain of 0.024), 25 queries get the direction wrong about one time in nine and detect it about one time in seven, while 100 queries detect it two times in three. For TF-IDF against BIM (0.074), 50 queries almost always suffice. For keeping stop words (0.001, not significant even on all 225 queries) more queries do not help.}}

The subsets are drawn from a fixed pool of 225, so at 100 queries they share much of their content with the full set and the power is slightly overstated. For truly new topics the normal approximation below gives 61 percent at 100 rather than 66.

### Planning the number of topics

The power of a comparison can be planned before it is run, as [[power-analysis-for-evaluations|Power Analysis for Evaluations]] does for model evaluations. The formula is the sample-size formula for a test of a mean, which [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]] derives from the power function; here the observations are topics. In short, a two-sided test at level $\alpha$ detects a true mean difference $\delta$ with probability $1 - \beta$ when $\delta$ is $z_{1-\alpha/2} + z_{1-\beta}$ standard errors from zero. The standard error is $s_d/\sqrt{n}$, so solving for $n$:

$$n \approx (z_{1-\alpha/2} + z_{1-\beta})^2 \left(\frac{s_d}{\delta}\right)^2.$$

For $\alpha = 0.05$ and 80% power, $(1.960 + 0.842)^2 = 7.85$. With the stemming numbers, $s_d/\delta = 0.1093/0.0243 = 4.49$, so $n \approx 7.85 \times 20.2 \approx 158$ topics. (With the unrounded inputs, $s_d = 0.10933$ and $\delta = 0.02434$, the script gives 158.4; with the four-figure values printed here the product is 158.8.) A collection of 50 topics is too small for an effect of this size, whatever the p-value of a particular run turns out to be. Sakai (2016, §3.1) computes the same kind of "future sample size" from the effect sizes of published experiments. The same formula, applied to users instead of topics, sizes [[online-evaluation|online experiments]], and [[evaluating-embedding-models|Evaluating Embedding Models]] applies it to comparisons of embedding models with BM25 on Cranfield.

## Many comparisons inflate false alarms

Testing twenty variants against a baseline at the 0.05 level will, on average, find one "significant" difference even if none is real. When many comparisons are made, the threshold must be adjusted. The Bonferroni correction divides the significance level by the number of comparisons. When finding several real improvements matters more than avoiding every false one, the [[false-discovery-rate|false discovery rate]] is a weaker standard that keeps more power.

**Example (twenty useless variants).** If none of twenty variants truly differs from the baseline, and each is tested independently at 0.05, the chance that at least one appears significant is about 64 percent. Each test avoids a false alarm with probability $0.95$, so the chance that at least one of $m$ raises a false alarm, the **family-wise error rate**, is $1 - 0.95^m$: 0.40 for ten variants, 0.64 for twenty. The Bonferroni correction tests each variant at $0.05/m$. The chance that at least one of several events happens is never more than the sum of their chances, so the family-wise rate is then at most $m \times 0.05/m = 0.05$, whether or not the tests are independent. [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]] proves this and gives sharper procedures, such as Holm's, which [[closed-testing|Closed Testing]] derives from a general principle.

{{figure: multiple-comparisons.svg | The chance that at least one of m useless variants appears significantly different from a baseline, in a simulation on Cranfield's per-query differences. Notice that testing each at 0.05 (round markers), the chance follows the curve 1 minus 0.95 to the power m and passes 60 percent at twenty variants. With the Bonferroni correction (diamonds), it stays at or below 5 percent.}}

The simulation behind the figure builds variants that are truly no better than BM25. For each query, a variant's score differs from BM25's by the size of the real stemming difference on that query, with a random sign. Each variant is then compared with BM25 by a paired t-test on the 225 queries, 1,000 times for each $m$ and over 30 seeds. With twenty variants, at least one was "significant" in 63 percent of experiments (theory: 64 percent); with Bonferroni, in 3.8 percent. The price of the correction is power. A real improvement must now clear $0.05/20 = 0.0025$, which for the stemming effect needs about 300 topics rather than 158 by the formula above.

Comparing every pair among many systems multiplies the tests faster. With $m$ systems there are $m(m-1)/2$ pairs, and Sakai (2014, p. 6) gives the family-wise rate of independent tests at level $\alpha$ as $1 - (1 - \alpha)^{m(m-1)/2}$: for ten systems and 0.05, about 0.90. He recommends testing first whether all $m$ systems are equally effective by an analysis of variance, then finding which pairs differ by Tukey's honestly significant difference test or its randomized version (Carterette, 2012); [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]] derives Tukey's test, and [[comparing-systems-across-tasks|Comparing Systems Across Many Tasks]] compares twelve retrieval runs on Cranfield with Friedman's rank test. Carterette (2012, abstract) carried the argument further: experiments on a reusable test collection are simultaneous tests of many hypotheses on a fixed set of data, and modeling them as such "can cause p-values from statistical hypothesis tests to increase by orders of magnitude".

## A p-value is not the size of a difference

With enough topics or queries, a tiny difference becomes statistically significant without being worth anything to users. A p-value says whether a difference is likely to be real, not whether it matters. Sakai (2016, §4.6.1) gives a case from a 2014 SIGIR paper: a difference of 0.0224 in MAP, averaged over 5,352,460 search impressions, gave $t = 16.0$ with an effect size of 0.007; Sakai adds that "even such a small effect may possibly translate to a subtantial (sic) increase in profit for search engine businesses". Reporting the size of the difference, with a confidence interval, answers the question the p-value does not.

## Tests assume untouched topics and a test chosen in advance

**Reusing the test topics.** A significance test assumes that the test topics were not used to develop the system. Tuning on the test topics, discussed in [[test-collections|Test Collections and the Cranfield Paradigm]], invalidates the test however small the p-value.

**Choosing the test after seeing the result.** Running several tests and reporting the one that gives significance inflates the error rate just as multiple comparisons do; [[type-i-and-type-ii-errors|Type I and Type II Errors]] measures how much related practices, such as stopping when the result looks good, raise the error rate. The test should be chosen in advance. Computing several tests is still useful as a check, as Hull advised (Smucker, Allan and Carterette, 2007, §5.2), as long as the conclusion does not depend on picking the most favorable one. [[selective-inference|Selective Inference and the Garden of Forking Paths]] shows what can still be done with a result chosen after looking.

## Terms used on this page

- **Paired comparison:** two systems scored on the same topics, analyzed through the per-topic differences.
- **Null hypothesis:** the hypothesis that the two systems are equally effective; each test states it in its own form.
- **p-value:** the probability, under the null hypothesis, of a difference at least as extreme as the one observed.
- **Exchangeable:** of a topic's pair of scores, equally likely to have occurred with the labels swapped; the randomization test's null hypothesis.
- **Shift method:** the bootstrap test that moves the bootstrap distribution of the mean difference to mean zero and uses it as the null distribution.
- **Power:** the probability that a test detects a difference of a given size; one minus the Type II error rate.
- **Effect size:** here, the mean per-topic difference divided by the standard deviation of the differences, $\bar{d}/s_d$.
- **Family-wise error rate:** the probability that at least one of a family of tests raises a false alarm.

## Worked problems

The problems below are the site's own, posed on this article's data and on one further small example, chosen so that each test is worked once more. The numbers are recomputed in `tools/experiments/eval_measures/worked_examples.py`, which enumerates the exact null distributions.

**Problem 1 (nine small gains and one large loss).** On ten topics, system B beats system A by 0.01 in average precision on nine topics and loses by 0.20 on the tenth. Apply the sign test, the paired t-test, the randomization test and the Wilcoxon signed-rank test, two-sided, and say what each concludes.

*Solution.* The sign test finds B significantly better ($p = 0.021$); the t-test and the randomization test find no difference ($p = 0.61$ and $p = 1$), with a mean that favors A; the Wilcoxon test is in between ($p = 0.092$).

*Sign test.* Nine positive differences of ten, none zero. $P(W \ge 9) = (\binom{10}{9} + \binom{10}{10})/1024 = 11/1024$, so $p = 22/1024 = 0.021$.

*Paired t-test.* The mean difference is $(9 \times 0.01 - 0.20)/10 = -0.011$: on average B is worse. The deviations from the mean are $0.021$ nine times and $-0.189$ once, so the sum of squares is $9(0.000441) + 0.035721 = 0.03969$, $s_d^2 = 0.03969/9 = 0.00441$ and $s_d = 0.0664$. The standard error is $0.0664/\sqrt{10} = 0.0210$ and $t = -0.011/0.0210 = -0.524$, with 9 degrees of freedom: $p = 0.61$. The 95% interval is $-0.011 \pm 2.262 \times 0.0210 = [-0.059, 0.037]$.

*Randomization test.* The observed total is $-0.11$. Under any assignment of signs the total is $\pm 0.20$ plus a sum of nine terms $\pm 0.01$, which lies between $-0.09$ and $0.09$, so its absolute value is at least $0.20 - 0.09 = 0.11$. Every one of the 1,024 assignments is at least as extreme as the observed one, and $p = 1$.

*Wilcoxon.* The nine differences of size 0.01 tie for ranks 1 to 9 and each gets the average, 5; the difference of size 0.20 gets rank 10. So $W^- = 10$ and $W^+ = 45$. The patterns with a negative rank sum of at most 10 are: no negative sign (1 pattern), one small difference negative (9 patterns, sum 5), two small differences negative ($\binom{9}{2} = 36$ patterns, sum 10), and the large difference alone negative (1 pattern, sum 10): 47 patterns. With their mirror images, $94/1024 = 0.092$.

The tests disagree here about the direction as well as the significance, and each answers its own question correctly. B wins on most topics, which is what the sign test measures. B loses on average, because one loss outweighs nine wins, which is what the mean measures. The sign test's indifference to one large loss is the property van Rijsbergen (1979, ch. 7) valued; when the claim is a difference in MAP, it lets the sign test declare the system with the lower MAP significantly better. This is the case for Smucker, Allan and Carterette's rule that a test should test the statistic the researcher reports.

**Problem 2 (the sign test on Cranfield).** With stemming, BM25 gains on 129 Cranfield queries, loses on 83 and ties on 13. Compute the sign test's two-sided p-value, and compare it with a normal approximation.

*Solution.* $p = 0.0019$. The 13 ties are dropped, leaving $n' = 212$ queries, of which 129 are wins. Under the null hypothesis the number of wins is binomial with 212 trials and probability 1/2, so it has mean 106 and standard deviation $\sqrt{212}/2 = 7.28$. The exact tail, summed by the script, gives $2\,P(W \ge 129) = 0.0019$. The normal approximation with a continuity correction gives $z = (128.5 - 106)/7.28 = 3.09$, and a two-sided tail of 0.0020, close to the exact value. The sign test's p-value is larger than the paired t-test's 0.0010, and both are far below 0.05.

**Problem 3 (how many topics for a larger effect).** TF-IDF beats the binary independence model on Cranfield by a mean of 0.0737 in average precision, with a standard deviation of the per-query differences of 0.1579. Find the number of topics that gives 80 percent power at the 0.05 level, and compare it with the simulation's table.

*Solution.* About 36 topics. The effect size is $0.0737/0.1579 = 0.467$, so $s_d/\delta = 2.14$ and

$$n \approx 7.85 \times 2.14^2 = 7.85 \times 4.59 = 36.0.$$

The subset simulation above agrees: with 25 queries the difference was detected 67 percent of the time, and with 50 queries 94 percent, so 80 percent falls between them. The stemming effect, at an effect size of 0.22, needed 158 topics. Halving the effect size roughly quadruples the topics, since $n$ grows with the inverse square of the effect size: $(0.467/0.223)^2 = 4.4$ and $158/36 = 4.4$.

**Problem 4 (five variants).** Five variants of a system are each compared with the baseline at the 0.05 level, and none truly differs from it. Find the chance of at least one significant result if the tests are independent, and the level each test must use under the Bonferroni correction.

*Solution.* The chance is $1 - 0.95^5 = 0.226$, and the corrected level is $0.05/5 = 0.01$. Each test is silent with probability 0.95, and five independent tests are all silent with probability $0.95^5 = 0.774$. With each test at 0.01, the chance of at least one false alarm is at most $5 \times 0.01 = 0.05$, by the bound on the probability of a union stated above, whether or not the tests are independent. For independent tests it is $1 - 0.99^5 = 0.049$.

## A test answers the question its statistic asks

A significance test answers one question: how surprising its statistic would be under its own null hypothesis. Most of the disagreements on this page come from asking it a neighboring question. The unpaired t-test asked about two unrelated samples of queries and found nothing in a gain that the paired tests put at $p = 0.001$. The sign test asked who wins more often, and in Problem 1 called the system with the lower MAP significantly better. The twentieth useless variant passed a test that was never meant to be the best of twenty, and a difference of 0.0224 over five million impressions answered whether, not how much. The shifted bootstrap asks the right question with an approximation of its null distribution that ten topics cannot support. When the comparison is a difference in mean effectiveness over a few dozen topics, the paired t-test and the randomization test give nearly the same answer: they agreed on TREC runs of 10 to 50 topics (Smucker, Allan and Carterette, 2007, 2009), and in a 2019 simulation both held the false-alarm rate at the level set, on 25 to 100 topics (Urbano, Lima and Hanjalic, 2019). The number of topics, more than the choice between them, decides what an experiment can detect.

The library takes the subject further on several pages. [[online-evaluation|Online Evaluation]] replaces assessors' judgments on a fixed set of topics with the behavior of live users, and sizes those experiments with the same power formula. [[comparing-systems-across-tasks|Comparing Systems Across Many Tasks]] compares many systems at once with Friedman's test and its corrections. [[permutation-tests|Permutation Tests]] proves the randomization test exact under exchangeability, and [[a-statistical-approach-to-model-evaluations|Adding Error Bars to Evals]] applies the same paired design to language models scored on the same questions.

## References

- Carterette, B. (2012). Multiple testing in statistical analysis of systems-based information retrieval experiments. *ACM Transactions on Information Systems*, 30(1), article 4, 1–34. Abstract only; the recommendation of a randomized Tukey test is cited from Sakai (2014).
- Hull, D. (1993). Using statistical testing in the evaluation of retrieval experiments. In *Proceedings of SIGIR 1993*, 329–338. Abstract only; the quotation (p. 334) is cited from Sakai (2014), and the advice to compare tests from Smucker, Allan and Carterette (2007).
- Sakai, T. (2014). Statistical reform in information retrieval? *SIGIR Forum*, 48(1), 3–12.
- Sakai, T. (2016). Statistical significance, power, and sample sizes: A systematic review of SIGIR and TOIS, 2006–2015. In *Proceedings of SIGIR 2016*, 5–14.
- Sanderson, M., and Zobel, J. (2005). Information retrieval system evaluation: effort, sensitivity, and reliability. In *Proceedings of SIGIR 2005*, 162–169. Abstract only; the topic-splitting method is cited from Urbano, Lima and Hanjalic (2019).
- Smucker, M. D., Allan, J., and Carterette, B. (2007). A comparison of statistical significance tests for information retrieval evaluation. In *Proceedings of CIKM 2007*, 623–632.
- Smucker, M. D., Allan, J., and Carterette, B. (2009). Agreement among statistical significance tests for information retrieval evaluation at varying sample sizes. In *Proceedings of SIGIR 2009*, 630–631.
- Urbano, J., Lima, H., and Hanjalic, A. (2019). Statistical significance testing in information retrieval: An empirical analysis of Type I, Type II and Type III errors. In *Proceedings of SIGIR 2019*, 505–514. Authors' preprint (arXiv:1905.11096v2); section numbers follow it.
- van Rijsbergen, C. J. (1979). *Information Retrieval* (2nd ed.), ch. 7. Butterworths. Online edition at the author's site, which has no page numbers; accessed 20 December 2026.
- Voorhees, E. M., and Buckley, C. (2002). The effect of topic set size on retrieval experiment error. In *Proceedings of SIGIR 2002*, 316–323. Abstract only.
- Wilcoxon, F. (1945). Individual comparisons by ranking methods. *Biometrics Bulletin*, 1(6), 80–83. Cited from Smucker, Allan and Carterette (2007).
