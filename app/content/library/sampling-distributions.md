---
title: Sampling Distributions
summary: The bridge from probability to inference, the course unit on the sampling distribution of the mean. A sample mean is a random quantity with a distribution of its own, centered on the population mean, narrower than the population by a factor of root n (with a finite population correction when sampling without replacement), and close to normal for large samples whatever the shape of the population, by the central limit theorem; how large is large enough, the Berry–Esseen bound, and where the theorem fails. Worked on NHANES blood pressure and C-reactive protein.
tags: statistics, biostatistics, sampling distribution, sample mean, standard error, central limit theorem, finite population correction, NHANES
type: topic
parent: statistics
---

A health department measures the blood pressure of 25 adults drawn at random and reports their mean. A different 25 would have given a different mean. This unit establishes how much a sample mean varies from sample to sample, and what shape that variation takes.

Both results need a change of viewpoint. A statistic computed from a random sample, such as the sample mean, is itself a random quantity. Its distribution over all possible samples is its **sampling distribution**. Almost every method in the rest of the course is a statement about one.

The units before this one describe data and the distribution of a single observation. The units after it estimate a population mean with a stated margin of error and test claims about it. This unit connects them, with three facts about the sample mean:

1. Its sampling distribution is centered on the population mean, so the sample mean is unbiased.
2. Its standard deviation, the **standard error**, is the population standard deviation divided by $\sqrt{n}$. Precision improves only with the square root of the sample size, and a correction applies when a large share of a finite population is sampled without replacement.
3. Its shape approaches the normal curve as $n$ grows, whatever the shape of the population. This is the **central limit theorem**.

The first two facts follow from the rules of expectation and variance. The third is a limit theorem, so the practical questions are how fast the limit is reached and when it is not reached at all.

Two examples run through the unit. The 5,247 adults with blood pressure measurements in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018 serve as a population whose parameters are known, so the theory can be checked by drawing samples from it. The same survey's measurements of C-reactive protein, a marker of inflammation with a skewness of 7.9, show how slowly the central limit theorem can work in practice. Every number comes from a script in the site's repository.

## Articles

- [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]] establishes that sample means are centered on the population mean and spread with standard error $\sigma/\sqrt{n}$. The population, the sample and the sampling distribution told apart. Every sample of a five-person population listed. Proofs that $E[\bar{X}] = \mu$ and that the standard error is $\sigma/\sqrt{n}$ for independent draws. The finite population correction $\sqrt{(N - n)/(N - 1)}$, derived from the covariance of draws without replacement and checked by simulation up to a sample of the whole population. The standard error versus the standard deviation, and the estimated standard error as a statistic with its own spread. How the skewness of the mean falls with $n$, and the sampling distribution of the median for comparison, derived in outline with the theorem cited. Worked problems from the course text, on the five-person population and on sample size. Later units build on this article for the sampling distribution and the standard error.
- [[central-limit-theorem|The Central Limit Theorem]] states why sample means are nearly normal and shows that how large a sample is large enough depends on the skewness of the population. The Lindeberg–Lévy theorem and what it does and does not claim. Exact distributions of exponential means. A proof that the skewness of a mean is $\gamma/\sqrt{n}$, and blood pressure against C-reactive protein, for which means of 30 are still strongly skewed. The Berry–Esseen bound. Failures under infinite variance (Cauchy and Pareto) and dependence. Worked problems from the course text and on the article's examples, and the theorem's history.
- [[moment-generating-functions-and-slutskys-theorem|Moment Generating Functions and Slutsky's Theorem]] establishes why the normal limit holds and why it survives when $\sigma$ is replaced by $s$. The weak law of large numbers, proved. A proof of the limit theorem by moment generating functions, complete for every population that has one, with the general case cited. Slutsky's theorem, with the case that replaces $\sigma$ by $s$ proved.

## Related topics

This unit builds on earlier ones and leads into the rest of the course.

- It uses the expectation and variance rules proved in [[random-variables-expectation-and-variance|Random Variables, Expectation and Variance]], the normal curve of [[normal-distribution|The Normal Distribution]], and the mean, standard deviation and skewness of [[measures-of-center-and-spread|Measures of Center and Spread]].
- The next unit, [[confidence-intervals|Confidence Intervals]], turns the sampling distribution into an interval estimate. It begins with [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]], and [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean: z and t]] handles the usual case where $\sigma$ is estimated.
- The sample proportion, a mean of zeros and ones, is treated in [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]].
- In the library, [[a-statistical-approach-to-model-evaluations|A Statistical Approach to Model Evaluations]] applies the same standard error to the scores of language models on benchmark questions.
- The information retrieval wiki's [[significance-testing|Significance Testing]] uses the bootstrap, which estimates a sampling distribution by resampling the data; [[plug-in-principle|The Plug-In Principle and Why the Bootstrap Works]] proves when that estimate is consistent.

## References

- Grinstead, C. M., and Snell, J. L. (1997). *Introduction to Probability* (2nd rev. ed.). American Mathematical Society.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018* data files and documentation. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
