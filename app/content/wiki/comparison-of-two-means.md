---
title: Comparison of Two Means
summary: Comparing the means of two groups, the most common question in medical research. Paired and independent designs and why the design decides the analysis; the paired t-test on Student's sleep data and repeated NHANES blood pressure readings; the pooled two-sample t-test and Welch's unequal-variance test with Satterthwaite's degrees of freedom, with simulations of when pooling fails and why a preliminary F test is discouraged; and the sample size for comparing two means, including the factor of 2 and the savings from pairing.
tags: statistics, biostatistics, hypothesis testing, paired t test, two-sample t test, Welch test, sample size, inference
type: topic
course: mth-645
---

The tests of the previous unit compared one mean with a fixed value. Most studies compare two groups instead: a treatment with a control, exposed with unexposed people, one drug with another. Neither group's mean is known, and the question is whether the difference between two sample means reflects a real difference between the populations they came from. The answer depends first on how the data were collected. When each subject is measured twice, or subjects come in matched pairs, the comparison reduces to a single sample of differences, and the variation between subjects drops out. When the two groups are independent, the variation in both enters the comparison, and the test then depends on whether the two populations can be assumed to share a variance.

This unit covers both designs. It derives the paired $t$-test from the variance of a difference and shows on Student's sleep data what ignoring the pairing does; derives the classical pooled two-sample $t$-test and Welch's test for unequal variances, with the Satterthwaite approximation that gives Welch's test its degrees of freedom; measures by simulation how badly pooling fails when variances and sample sizes are both unequal, and why testing the variances first does not solve the problem; and ends with the number of subjects a two-group study needs, which for independent groups is four times what a one-sample study needs, and for a paired design can be a small fraction of it.

The examples use systolic blood pressures from the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018: men and women, younger and older adults, and the repeated readings taken from each participant, which form a natural paired design with a known truth. Student's 1908 sleep data, from a trial in which every patient took both drugs, are the classic paired example. The notation follows the course's formula sheets, including $s_p^2$ for the pooled variance and $\delta = \mu_1 - \mu_2$ for the mean difference of paired data. Every number comes from a script in the site's repository.

## Articles

- [[paired-samples-t-test|The Paired Samples t-Test]]: paired and independent designs, the variance of a difference and where the gain from pairing comes from, the paired $t$-test as a one-sample test on the differences with its interval and one-sided bound, Student's sleep data analyzed as designed and with the pairing ignored ($p = 0.0028$ against $p = 0.079$), repeated NHANES readings, and the correlation below which pairing loses.
- [[two-sample-t-test|The Two-Sample t-Test: Pooled and Welch]]: the sampling distribution of a difference in means, the pooled variance and the $t$ distribution with $n_1 + n_2 - 2$ degrees of freedom derived, Welch's statistic and the Satterthwaite degrees of freedom derived by matching moments (Welch, 1947), worked examples on men and women and on younger and older adults, Type I error rates of both tests by simulation, the $F$ test for equal variances and the reasons it is discouraged, and intervals for the difference.
- [[sample-size-for-comparing-two-means|Sample Size for Comparing Two Means]]: the per-group sample size formula derived from the power of the two-sample test, the factor of 2, the exact noncentral $t$ answer and a simulation check, the optimal allocation when standard deviations differ, the cost of unequal group sizes, and how much a crossover design saves over parallel groups.

## Related topics

The unit builds on [[hypothesis-testing|Hypothesis Testing]]: [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]] for the one-sample $t$-test that a paired test applies to differences, and [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]] for the power function and the noncentral $t$ distribution. The $t$ distribution itself is derived in [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]]. Comparing more than two groups is the next unit, [[analysis-of-variance|Analysis of Variance]], whose within-groups variance generalizes the pooled variance. For skewed data or outliers, [[sign-and-signed-rank-tests|the sign and signed-rank tests]] replace the paired $t$-test and [[wilcoxon-rank-sum-test|the Wilcoxon rank-sum test]] the two-sample test. Two proportions are compared in [[comparing-two-proportions|Comparing Two Proportions]]. In information retrieval, [[significance-testing|Significance Testing]] applies paired tests to comparing two search engines over the same queries.

## References

- Box, G. E. P. (1953). Non-normality and tests on variances. *Biometrika*, 40(3–4), 318–335.
- Delacre, M., Lakens, D., and Leys, C. (2017). Why psychologists should by default use Welch's t-test instead of Student's t-test. *International Review of Social Psychology*, 30(1), 92–101.
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §1.3.5.3 (Two-sample t-test for equal means) and §7.3.1 (Do two processes have the same mean?). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Student (1908). The probable error of a mean. *Biometrika*, 6(1), 1–25.
- Welch, B. L. (1947). The generalization of "Student's" problem when several different population variances are involved. *Biometrika*, 34(1–2), 28–35.
