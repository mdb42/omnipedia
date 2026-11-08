---
title: Comparing Systems with Significance Tests
summary: Deciding whether a difference in effectiveness is real. Why per-query variation dominates, paired tests over topics, the t-test, sign test, and randomization test on one worked example that they disagree about, how many topics are needed, multiple comparisons, and practical significance.
tags: information retrieval, evaluation, statistics, significance testing
topic: retrieval-evaluation
---

System B has a mean average precision of 0.470 on ten topics, and system A has 0.434. Is B better? The answer depends on more than the two means. Average precision varies greatly from topic to topic: the same system may score 0.9 on an easy topic and 0.05 on a hard one, and the difference between two systems is usually much smaller than the difference between topics. A difference of 0.036 could be a real improvement, or it could be the result of which ten topics happened to be chosen. **Significance testing** is the standard way to decide, by asking how likely a difference this large would be if the two systems were really equally effective.

The course did not cover significance testing, but anyone comparing retrieval systems needs it. This article explains the reasoning, works three common tests on one example, and covers the pitfalls.

## Topics are the unit

The comparison is between two systems run on the same topics, so the evidence is **paired**. For each topic there is one score for A and one for B, and the quantity of interest is the per-topic difference. Pairing removes the topic-to-topic variation, which dominates the raw scores, and leaves the system-to-system variation. Treating the two systems' scores as independent samples would bury a consistent difference under the variation between topics.

The example data, average precision on ten topics:

| Topic | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | Mean |
|---|---|---|---|---|---|---|---|---|---|---|---|
| System A | 0.42 | 0.31 | 0.55 | 0.28 | 0.61 | 0.47 | 0.35 | 0.52 | 0.39 | 0.44 | 0.434 |
| System B | 0.45 | 0.36 | 0.54 | 0.33 | 0.66 | 0.49 | 0.41 | 0.58 | 0.37 | 0.51 | 0.470 |
| B − A | 0.03 | 0.05 | −0.01 | 0.05 | 0.05 | 0.02 | 0.06 | 0.06 | −0.02 | 0.07 | 0.036 |

B is better on eight topics and worse on two, by small margins.

Each test starts from a **null hypothesis**, that the two systems are equally effective so the differences are only noise, and computes a **p-value**: the probability of a difference at least as large as the one observed if the null hypothesis were true. A small p-value, conventionally below 0.05, is taken as evidence that the difference is real.

## The paired t-test

The **paired t-test** treats the differences $d_1, \dots, d_n$ as a sample from a normal distribution and asks whether its mean is zero. The test statistic is

$$t = \frac{\bar{d}}{s_d / \sqrt{n}},$$

where $\bar{d}$ is the mean difference and $s_d$ the standard deviation of the differences. Here $\bar{d} = 0.036$, $s_d = 0.0306$, and $n = 10$:

$$t = \frac{0.036}{0.0306 / \sqrt{10}} = 3.72,$$

with $n - 1 = 9$ degrees of freedom. The two-sided p-value is 0.005. Under the t-test, the improvement is significant.

The t-test assumes the differences are roughly normal. Per-topic differences in IR measures often are not, since they are bounded between −1 and 1 and sometimes dominated by a few topics. With fifty or more topics the test is fairly robust to this, but with few topics the assumption matters.

## The sign test

The **sign test** ignores how large each difference is and counts only its direction. If the systems were equal, each topic would be equally likely to favor either system, so the number of topics favoring B would follow a binomial distribution with probability 1/2. B wins 8 of 10. The probability of 8 or more wins out of 10 by chance is $(\binom{10}{8} + \binom{10}{9} + \binom{10}{10})/2^{10} = 56/1024$, and doubling for a two-sided test gives $p = 0.109$. Under the sign test, the improvement is **not** significant.

The sign test makes no distributional assumption, but it discards the information in the sizes of the differences. A topic B wins by 0.07 counts the same as one it wins by 0.02. With few topics it has little power to detect real differences.

## The randomization test

The **randomization test**, also called a permutation test, asks directly how unusual the observed difference would be if the labels "A" and "B" were arbitrary. If the systems were equivalent, then on each topic, swapping which score belongs to which system would be equally plausible, which flips the sign of that topic's difference. With 10 topics there are $2^{10} = 1{,}024$ ways to assign signs. For each, compute the mean difference, and count how many are at least as extreme as the observed 0.036. In this example, 14 of the 1,024 assignments are, so

$$p = \frac{14}{1024} = 0.014.$$

The improvement is significant, though less decisively than under the t-test. For larger topic sets, enumerating every assignment is infeasible, and a random sample of, say, 100,000 assignments is used instead:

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
    return extreme / trials
```

## Why the tests disagree

| Test | p-value | Significant at 0.05? |
|---|---|---|
| Paired t-test | 0.005 | yes |
| Randomization test | 0.014 | yes |
| Sign test | 0.109 | no |

The tests use different information and make different assumptions. The sign test uses only directions. The t-test uses magnitudes and assumes normality. The randomization test uses magnitudes and assumes only that the labels are exchangeable under the null hypothesis. Smucker, Allan, and Carterette (2007) compared tests on TREC data and found that the t-test, the randomization test, and the bootstrap generally agreed with one another, while the sign test and the Wilcoxon signed-rank test often gave different answers. They recommended the randomization test, noted that the t-test led to the same conclusions on their data, and advised against the sign and Wilcoxon tests for comparing IR systems.

## How many topics?

Fewer topics mean noisier comparisons. Voorhees and Buckley (2002) estimated, from TREC data, how often a conclusion that one system beats another would reverse on a different set of topics of the same size. With 50 topics, the conventional size of a TREC track, a difference in MAP had to be fairly large, several points in absolute terms, before the error rate became small. With 25 topics the required difference was larger still. Small topic sets can show a significant difference, as this example does, but small effects measured on them are fragile. Sakai (2016), reviewing a decade of papers in SIGIR and TOIS, found that many papers reported too little to assess their tests. Among those that could be assessed, some experiments were far too small to detect real differences, while others were so large that trivially small differences became significant. Sakai recommended reporting effect sizes alongside p-values and choosing sample sizes in advance from the effect sizes found in earlier studies.

## Pitfalls

**Multiple comparisons.** Testing twenty variants against a baseline at the 0.05 level will, on average, find one "significant" difference even if none is real. When many comparisons are made, the threshold must be adjusted, for instance with the Bonferroni correction, which divides the significance level by the number of comparisons, or with methods designed for comparing many systems at once (Carterette, 2012).

**Statistical versus practical significance.** With enough topics, a tiny difference becomes statistically significant without being worth anything to users. A p-value says whether a difference is likely real, not whether it matters. Reporting the size of the difference, ideally with a confidence interval, answers the second question.

**Reusing the test set.** A significance test assumes the test topics were not used to develop the system. Tuning on the test topics, discussed in [[test-collections|test collections]], invalidates the test however small the p-value.

**Choosing the test after seeing the result.** Running several tests and reporting the one that gives significance inflates the error rate just as multiple comparisons do. The test should be chosen in advance.

## References

- Carterette, B. (2012). Multiple testing in statistical analysis of systems-based information retrieval experiments. *ACM Transactions on Information Systems*, 30(1), article 4.
- Sakai, T. (2016). Statistical significance, power, and sample sizes: A systematic review of SIGIR and TOIS, 2006–2015. In *Proceedings of SIGIR 2016*, 5–14.
- Smucker, M. D., Allan, J., and Carterette, B. (2007). A comparison of statistical significance tests for information retrieval evaluation. In *Proceedings of CIKM 2007*, 623–632.
- Voorhees, E. M., and Buckley, C. (2002). The effect of topic set size on retrieval experiment error. In *Proceedings of SIGIR 2002*, 316–323.
