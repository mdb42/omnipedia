---
title: Confidence Intervals
summary: Estimating a population mean with a stated margin of error. The confidence interval built from the sampling distribution of the mean and what its confidence level promises, checked by simulation on NHANES blood pressures; Student's t interval for the usual case where the standard deviation is estimated; one-sided bounds; and the sample size needed for a given precision.
tags: statistics, biostatistics, confidence intervals, inference
type: topic
parent: statistics
---

A sample of 25 adults has a mean systolic blood pressure of 128.9 mm Hg. Another 25 would have given a different number. So the single number is not enough: a report also has to say how far from the true population mean 128.9 could be. The statement that does so has a name.

A **confidence interval** is a range computed from a sample, such as 121.0 to 136.8 mm Hg, reported with a confidence level, such as 95%. The level describes how often the method of computing such ranges captures the true value. It is a property of the method, not of any one interval, and most misreadings of intervals come from forgetting that.

This is where the course turns from probability to inference. The previous topic showed how far a sample mean tends to fall from the population mean. Turning that statement around gives an interval around the sample mean that contains the population mean in a stated share of samples. The topic builds that interval in three steps:

1. first in the simplest case, where the population standard deviation is known, checking by simulation what the 95% really promises;
2. then in the realistic case, where the standard deviation is estimated from the same sample, which needs Student's $t$ distribution;
3. finally for questions with only one interesting direction, and for the reverse question of how large a sample a study needs.

Two examples run through the articles: systolic blood pressures of adults from the National Health and Nutrition Examination Survey (NHANES), and the sleep-drug trial that Student analyzed in 1908. Every number comes from a script in the site's repository.

## Articles

- [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]]: establishes what "95% confidence" promises, namely that the method captures the true mean in 95% of samples. The interval for a mean with known standard deviation, derived from the sampling distribution. A hundred intervals, then 300,000, drawn from 5,247 NHANES adults whose mean is known. How to read an interval, what higher confidence costs, and what happens when the sample is not random. Worked problems on the blood pressures of women with diabetes and on the NHANES population.
- [[chi-squared-and-t-distributions|The Chi-Squared and t Distributions]]: proves that for a sample from a normal population the ratio of the mean's error to its estimated standard error has Student's $t$ distribution with $n - 1$ degrees of freedom. The chi-squared and $t$ distributions defined, with their densities and moments, and a full proof by rotation that the scaled variance of a normal sample is chi-squared and independent of the mean. Worked problems on the rotation by hand and on an interval for the standard deviation.
- [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean: z and t]]: shows that estimating the standard deviation from the sample changes the critical value from the normal to Student's $t$. Why the plain substitution fails for small samples, and Student's repair, resting on the theorem of the previous article. Critical values, why the divisor is $n - 1$, and Student's sleep data worked by hand. How the $t$ interval fares for skewed populations. Worked problems on gestational ages and on a sample of two.
- [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]]: derives the bounds for questions with only one interesting direction, and the number of observations a target precision needs. Lower and upper bounds, their link to one-sided tests, and why the side must be chosen before the data are seen. Sample size for a target margin of error, the $t$ iteration, and the chance that the finished interval is as narrow as planned. Worked problems on gestational ages and on the sleep trial.

## Related topics

The interval rests on [[sampling-distribution-of-the-mean|the sampling distribution of the mean]] and [[central-limit-theorem|the central limit theorem]], from the previous unit of the course. The next unit, hypothesis testing, uses the same pivots to decide whether data are consistent with a stated mean: [[hypothesis-tests-for-a-mean|hypothesis tests for a mean]].

Intervals for a proportion, and why the textbook interval for one can fail badly, are in [[confidence-intervals-for-a-proportion|confidence intervals for a proportion]]. Intervals for a regression slope and for a fitted line are in [[simple-linear-regression|Simple Linear Regression]], and [[linear-regression-assumptions|Linear Regression Assumptions]] shows what violated assumptions do to their coverage. In information retrieval, [[significance-testing|significance testing]] applies the paired $t$-test and the bootstrap to comparing search engines.

## References

- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.1.4 (What are confidence intervals?), §7.2.2.1 (Confidence interval approach) and §7.2.2.2 (Sample sizes required). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Student (1908). The probable error of a mean. *Biometrika*, 6(1), 1–25.
