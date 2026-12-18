---
title: Theoretical Probability Distributions
summary: Random variables and the three distributions that describe much of the data in medicine. Probability mass and density functions, distribution functions, expectation and variance; the binomial for successes in a fixed number of independent trials, the Poisson for counts of rare events and events in time, and the normal for measurements; each derived and proved, and each tested on real data, including what happens when trials are clustered, when a rate varies, and when measurements are skewed. Worked on NHANES adults, Bortkiewicz's horse-kick deaths and NCHS weekly death counts.
tags: statistics, biostatistics, probability, random variables, expectation, variance, binomial distribution, Poisson distribution, normal distribution, overdispersion, normal probability plot, NHANES, mortality
type: topic
parent: statistics
---

Draw 10 adults at random from a survey population in which 41% are obese, and count the obese among them. Count the deaths in a state in one week. Measure one man's height. Each result is a number that depends on chance. The rules of probability alone do not say how likely each possible value is. A model of how the number arises does, and this unit builds three such models.

A **random variable** is a number whose value depends on the outcome of a random experiment. Its **distribution** gives the probability of each value, or of each range of values. This unit builds on [[probability|Probability]] and adds three theoretical distributions. Each is derived from a short list of assumptions, and together they describe a large share of the data in medicine and public health.

- The **binomial distribution** counts successes in a fixed number of independent trials that share one probability of success: patients who respond to a treatment, sampled adults who are obese.
- The **Poisson distribution** counts events that are individually rare in a large population, or that occur at random in time at a constant rate: deaths from a cause in a year, cases of a disease in a week.
- The **normal distribution** describes measurements that vary symmetrically around a mean. More important for the rest of the course, it describes the means of samples.

The three are linked. The Poisson is the limit of the binomial when trials are many and successes rare, and both approach the normal as their counts grow.

The unit runs in three steps, the first two of them in two articles each:

1. First, the language of random variables, expected values and variances, and the binomial distribution derived by counting sequences of trials.
2. Then, the Poisson distribution as a limit of the binomial and as a model of events in time, and how to tell when real counts vary more than it allows.
3. Finally, continuous random variables and the normal curve, and how to tell whether a set of measurements is close enough to normal.

Each article proves its distribution's mean and variance and tests it on real data, because the assumptions are where models fail in practice. The running examples are:

- adults of the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018, with their obesity, their three blood pressure readings and their heights;
- Bortkiewicz's counts of Prussian soldiers killed by horse kicks;
- the weekly death counts that the National Center for Health Statistics (NCHS) publishes for every state.

Every number comes from a script in the repository.

## Articles

1. [[random-variables-expectation-and-variance|Random Variables, Expectation and Variance]] establishes the language the three distributions are written in. Random variables, probability mass functions and distribution functions. Expected value and variance, with linearity of expectation, the variance of a sum with its covariances, and the additivity of variances for independent variables proved. Conditional expectation, with the laws of total expectation and total variance proved. Later articles use these rules.
2. [[binomial-distribution|The Binomial Distribution]] gives the probability of each count of successes among a fixed number of independent trials, and shows that only the mean of the count survives when the trials are not independent. Bernoulli trials, and the binomial probability derived by counting sequences. The mean $np$ and variance $np(1-p)$ proved two ways, and the mode, symmetry and skewness. Then the conditions failing: sampling without replacement; unequal probabilities, which shrink the variance; and dependence and clustering, which inflate it. The design effect $1 + (n-1)\rho$ is derived from the law of total variance and measured on repeated blood pressure readings and survey locations in NHANES. Worked problems adapted from the course text and on the survey locations.
3. [[poisson-distribution|The Poisson Distribution]] derives the distribution that counts of rare events follow, and shows how to tell when real counts vary more than it allows. The Poisson probability as the limit of the binomial, proved, with the speed of convergence measured and Le Cam's bound cited. Mean and variance both equal to $\lambda$, the skewness $1/\sqrt{\lambda}$, and sums of independent Poisson counts, all proved. The Poisson process derived from its three assumptions, time scaling and exponential waiting times. Bortkiewicz's horse-kick deaths and Fisher's index of dispersion. Last, the normal approximation and its unequal tails, and worked problems on the article's examples.
4. [[overdispersion-in-count-data|Overdispersion in Count Data]] establishes why real counts vary more than the Poisson model allows. Overdispersion in NCHS weekly death counts for 51 states and other areas: cancer deaths behave as Poisson counts, while deaths from all causes, with their winter peaks, vary nearly four times as much as the model allows in Iowa. A varying rate explains the excess, by the law of total variance; the negative binomial, derived as a gamma mixture of Poisson counts, models it. A worked problem on California's weekly deaths.
5. [[normal-distribution|The Normal Distribution]] shows that two numbers, a mean and a standard deviation, describe a whole set of measurements when the measurements follow the normal curve, and how to tell whether they do. Continuous random variables, densities and distribution functions. The normal density, with proofs that it integrates to 1 and has mean $\mu$ and variance $\sigma^2$. Standardization, proved for any linear change of scale, tables and software, and the 68–95–99.7 rule. Checking normality with histograms, normal probability plots and the Shapiro–Wilk test, on men's heights, which follow the curve closely, and systolic blood pressure, which does not. Log, reciprocal and Box–Cox transformations of blood pressure. Why the normal curve arises, with a forward link to the central limit theorem. Worked problems adapted from the course text and on the heights and pressures. Later units build on this article whenever they assume normal data or a normal sampling distribution.

## Related topics

This unit builds on earlier ones and leads into the rest of the course.

- It uses [[rules-of-probability|The Rules of Probability]] and [[conditional-probability-and-total-probability|Conditional Probability and the Law of Total Probability]].
- It uses the means and standard deviations of [[measures-of-center-and-spread|Measures of Center and Spread]], and the z-scores and empirical rule of [[standard-scores-chebyshevs-inequality-and-grouped-data|Standard Scores, Chebyshev's Inequality and Grouped Data]].
- The Poisson model underlies the confidence intervals for rates in [[crude-rates-and-their-precision|Crude Rates and Their Precision]], [[direct-and-indirect-standardization|Direct Standardization]] and [[indirect-standardization-and-the-standardized-mortality-ratio|Indirect Standardization and the Standardized Mortality Ratio]].
- The next unit, [[sampling-distributions|Sampling Distributions]], turns from the distribution of one observation to the distribution of a sample mean. It begins with [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]].
- The normal approximation to the binomial, with the sample proportion's standard error, is developed in [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]], at the start of [[inference-on-proportions|Inference on Proportions]].
- The information retrieval wiki uses the same distributions. [[probability-for-information-retrieval|Probability for Information Retrieval]] uses random variables for ranking documents. Its [[two-poisson-model|2-Poisson Model]] meets overdispersion in word counts, and [[crawl-freshness|Crawl Freshness]] models changes to web pages as a Poisson process.

## References

- Bortkiewicz, L. von (1898). *Das Gesetz der kleinen Zahlen*. B. G. Teubner, Leipzig.
- Fisher, R. A. (1925). *Statistical Methods for Research Workers*. Oliver and Boyd, Edinburgh (2nd ed., 1928).
- Grinstead, C. M., and Snell, J. L. (1997). *Introduction to Probability* (2nd rev. ed.). American Mathematical Society.
- National Center for Health Statistics (2021). *Weekly Counts of Deaths by State and Select Causes, 2014–2019*. data.cdc.gov dataset 3yf8-kanr.
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §1.3.6.6 (Gallery of distributions). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
