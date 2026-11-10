---
title: Confidence Intervals
summary: Estimating a population mean with a stated margin of error. The confidence interval built from the sampling distribution of the mean and what its confidence level promises, checked by simulation on NHANES blood pressures; Student's t interval for the usual case where the standard deviation is estimated; one-sided bounds; and the sample size needed for a given precision.
tags: statistics, biostatistics, confidence intervals, inference
type: topic
course: mth-645
---

A sample mean is a single best guess at a population mean, and it is almost never exactly right: another sample would have given a different value. A **confidence interval** reports how far off the guess might be. It is a range computed from the sample, together with a confidence level, such as 95%, that describes how often the method of computing such ranges captures the true value. The level is a property of the method, not of any one interval, and the first article of this topic shows what that means by drawing hundreds of thousands of samples from a population whose mean is known.

The topic is where the course turns from probability to inference. The sampling distribution of the mean says how far a sample mean tends to fall from the population mean; turning that probability statement around gives an interval around the sample mean that contains the population mean in a stated share of samples. The simplest interval assumes the population standard deviation is known. The realistic one estimates it from the same sample, which needs Student's $t$ distribution, and the topic derives it and checks how well it holds up when the population is skewed. It ends with one-sided bounds, for questions with only one interesting direction, and with the reverse question of how large a sample a study needs for an interval of a given width.

The examples use systolic blood pressures of adults from the National Health and Nutrition Examination Survey (NHANES) and the sleep-drug trial that Student analyzed in 1908. Every number comes from a script in the site's repository.

## Articles

- [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]]: the interval for a mean with known standard deviation, derived from the sampling distribution; a hundred intervals and then 300,000 drawn from a population of 5,247 NHANES adults; coverage at three confidence levels; how to read an interval correctly; the price of higher confidence; and what happens to coverage when the sample is not random.
- [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean: z and t]]: why substituting the sample standard deviation breaks the z interval for small samples, Student's solution, the $t$ distribution derived step by step, why the divisor is $n - 1$, Student's sleep data worked by hand, and how the $t$ interval fares for skewed populations.
- [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]]: lower and upper bounds from the same pivots as two-sided intervals, their link to one-sided tests, why the side must be chosen before the data are seen, and how to choose a sample size for a target margin of error, including the $t$ iteration and the chance that the finished interval is as narrow as planned.

## Related topics

The interval rests on [[sampling-distribution-of-the-mean|the sampling distribution of the mean]] and [[central-limit-theorem|the central limit theorem]], from the previous unit of the course. The next unit, hypothesis testing, uses the same pivots to decide whether data are consistent with a stated mean: [[hypothesis-tests-for-a-mean|hypothesis tests for a mean]]. Intervals for a proportion, and why the textbook interval for one can fail badly, are in [[confidence-intervals-for-a-proportion|confidence intervals for a proportion]]. Intervals for a regression slope and for a fitted line are in [[simple-linear-regression|Simple Linear Regression]], and [[linear-regression-assumptions|Linear Regression Assumptions]] shows what violated assumptions do to their coverage. In information retrieval, [[significance-testing|significance testing]] applies the paired $t$-test and the bootstrap to comparing search engines.

## References

- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.1.4 (What are confidence intervals?) and §7.2.2 (Confidence interval approach and sample sizes). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Student (1908). The probable error of a mean. *Biometrika*, 6(1), 1–25.
