---
title: Hypothesis Testing
summary: Deciding whether data are consistent with a stated value of a population mean. The logic of a test and the correct reading of its p-value, following the American Statistical Association's 2016 statement; one- and two-sided z and t tests and their equivalence to confidence intervals; Type I and Type II errors measured by simulation on NHANES blood pressures; and power curves and the sample size a test needs.
tags: statistics, biostatistics, hypothesis testing, p-value, power, sample size, inference
type: topic
course: mth-645
---

A confidence interval answers the question "how large is it?" A hypothesis test answers a narrower one: are the data consistent with a particular value? Ten patients in Student's 1908 sleep trial slept on average 1.58 hours longer with one drug than another; a test asks whether a difference that large is the kind of thing chance alone would produce if the drugs were equally effective. It does so by supposing they are, working out what that supposition predicts, and measuring how far the data fall from the prediction. The measure is the **$p$-value**, perhaps the most widely reported and most widely misread number in medical research.

This unit builds the test for a population mean from the same sampling distributions that gave the confidence intervals of the previous unit, so that tests and intervals turn out to be two readings of one calculation. It then asks how often a test reaches the wrong decision. A test can reject a hypothesis that is true or fail to reject one that is false, and the rates of these two errors, rather than the $p$-value of any single study, are what a test's design controls. The unit ends with power, the probability of detecting a difference that is really there, and with the sample size a study needs for its test to have a good chance of finding what it is looking for.

The examples use systolic blood pressures of adults from the National Health and Nutrition Examination Survey (NHANES), treated as a population whose true mean is known so that each decision can be checked against the truth, and Student's sleep data. The reading of $p$-values follows the American Statistical Association's 2016 statement and its six principles. Every number comes from a script in the site's repository.

## Articles

- [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]]: the logic of a test, the $z$ test with known $\sigma$ and the $t$ test with estimated $\sigma$, worked on NHANES samples and Student's sleep data, Fisher's 1925 treatment of the same data, a real difference that a study of 25 failed to detect, one- and two-sided alternatives, the proof that a test and an interval always agree, the $p$-value function, and the ASA's six principles for reading a $p$-value.
- [[type-i-and-type-ii-errors|Type I and Type II Errors]]: the two ways a test can be wrong, Neyman and Pearson's view of a test as a rule with controlled error rates, Type I error rates measured by simulation for normal and skewed populations, why $p$-values are uniform when the null hypothesis is true, Type II error rates and their trade-off with $\alpha$, how optional stopping, choosing the side and many tests inflate the Type I rate, and what share of significant results are false.
- [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]]: the power function of the $z$ test and power curves, the noncentral $t$ distribution for the $t$ test, the sample size formula derived and corrected for $t$, planning a study of older adults and a new sleep trial, what moves the required sample size, and why power computed after the study adds nothing to the $p$-value.

## Related topics

The tests use the pivots of [[confidence-intervals|Confidence Intervals]]: [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] derives the $t$ distribution, and [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]] shows why the side of a one-sided analysis must be fixed in advance and how to size a study for a target interval width. The next unit applies the same tests to two groups: [[paired-samples-t-test|the paired t-test]], [[two-sample-t-test|the two-sample t-test]] and [[sample-size-for-comparing-two-means|sample size for comparing two means]]. In information retrieval, [[significance-testing|Significance Testing]] works the paired $t$-test, the sign test, the Wilcoxon test, the randomization test and the bootstrap on comparisons of search engines, with the number of test queries needed and the problem of many comparisons. The analogy between a test's errors and a diagnostic test's false positives and false negatives is developed in [[sensitivity-and-specificity|Sensitivity and Specificity]] and [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]].

## References

- Greenland, S., Senn, S. J., Rothman, K. J., Carlin, J. B., Poole, C., Goodman, S. N., and Altman, D. G. (2016). Statistical tests, P values, confidence intervals, and power: a guide to misinterpretations. *European Journal of Epidemiology*, 31(4), 337–350.
- Neyman, J., and Pearson, E. S. (1933). On the problem of the most efficient tests of statistical hypotheses. *Philosophical Transactions of the Royal Society of London, Series A*, 231, 289–337.
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.1.3 (What are statistical tests?) and §7.2.2 (Are the data consistent with the assumed process mean?). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Wasserstein, R. L., and Lazar, N. A. (2016). The ASA statement on p-values: Context, process, and purpose. *The American Statistician*, 70(2), 129–133. https://doi.org/10.1080/00031305.2016.1154108
