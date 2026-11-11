---
title: Sampling Distributions
summary: The bridge from probability to inference, the course unit on the sampling distribution of the mean. A sample mean is a random quantity with a distribution of its own, centered on the population mean, narrower than the population by a factor of root n (with a finite population correction when sampling without replacement), and close to normal for large samples whatever the shape of the population, by the central limit theorem; how large is large enough, the Berry–Esseen bound, and where the theorem fails. Worked on NHANES blood pressure and C-reactive protein.
tags: statistics, biostatistics, sampling distribution, sample mean, standard error, central limit theorem, finite population correction, NHANES
type: topic
course: mth-645
---

The units before this one describe data and the probability distributions of single observations. The units after it estimate a population mean with a stated margin of error and test claims about it. What connects them is a change of viewpoint: a statistic computed from a random sample, such as the sample mean, is itself a random quantity, because a different sample would have given a different value. Its distribution over all possible samples is its **sampling distribution**, and almost every method in the rest of the course is a statement about one.

For the sample mean, three facts carry most of the weight. The sampling distribution is centered on the population mean, so the sample mean is unbiased. Its standard deviation, the **standard error**, is the population standard deviation divided by $\sqrt{n}$, so precision improves only with the square root of the sample size. And its shape approaches the normal curve as $n$ grows, whatever the shape of the population, which is the **central limit theorem**. The first two are proved from the rules of expectation and variance, and the second gets a correction when a large share of a finite population is sampled without replacement. The third is a limit theorem, and the practical questions are how fast the limit is reached and when it is not reached at all.

The examples treat the 5,247 adults with blood pressure measurements in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018 as a population whose parameters are known, so that the theory can be checked by drawing samples from it. The same survey's measurements of C-reactive protein, a marker of inflammation with a skewness of 7.9, show how slowly the central limit theorem can work in practice. Every number comes from a script in the site's repository.

## Articles

- [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]]: the population, the sample and the sampling distribution; every sample of a five-person population enumerated; proofs that $E[\bar{X}] = \mu$ and that the standard error is $\sigma/\sqrt{n}$ for independent draws; the finite population correction $\sqrt{(N - n)/(N - 1)}$ derived from the covariance of draws without replacement and checked by simulation up to a sample of the whole population; the standard error versus the standard deviation, and the estimated standard error as a statistic with its own spread; how the skewness of the mean falls with $n$; and the sampling distribution of the median for comparison.
- [[central-limit-theorem|The Central Limit Theorem]]: the Lindeberg–Lévy theorem and what it does and does not claim; exact distributions of exponential means; a proof that the skewness of a mean is $\gamma/\sqrt{n}$, and blood pressure against C-reactive protein, for which means of 30 are still strongly skewed; the Berry–Esseen bound; failures under infinite variance (Cauchy and Pareto) and dependence; a proof sketch by moment generating functions; and the theorem's history.

## Related topics

The unit rests on the expectation and variance rules proved in [[binomial-distribution|The Binomial Distribution]], the normal distribution of [[normal-distribution|The Normal Distribution]] and the mean, standard deviation and skewness of [[measures-of-center-and-spread|Measures of Center and Spread]]. The next unit, [[confidence-intervals|Confidence Intervals]], turns the sampling distribution into an interval estimate, starting with [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]], and [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean: z and t]] handles the usual case where $\sigma$ is estimated. The sample proportion, a mean of zeros and ones, is treated in [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]]. In the library, [[a-statistical-approach-to-model-evaluations|A Statistical Approach to Model Evaluations]] applies the same standard error to the scores of language models on benchmark questions, and the information retrieval wiki's [[significance-testing|Significance Testing]] uses the bootstrap, which estimates a sampling distribution by resampling the data.

## References

- Grinstead, C. M., and Snell, J. L. (1997). *Introduction to Probability* (2nd rev. ed.). American Mathematical Society.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018* data files and documentation. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
