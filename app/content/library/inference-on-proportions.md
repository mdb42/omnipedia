---
title: Inference on Proportions
summary: Estimating and testing the share of a population with a yes-or-no outcome. The sampling distribution of a sample proportion and its normal approximation; why the textbook interval for a proportion covers the truth less often than it claims, computed exactly, and the Wilson, Agresti–Coull and Clopper–Pearson intervals that replace it; the one-sample z test and exact binomial test, power and sample size; and the comparison of two proportions, including the chi-square test of a 2 x 2 table. Worked on hypertension in NHANES adults.
tags: statistics, biostatistics, proportions, binomial distribution, confidence intervals, hypothesis testing, chi-square test, sample size, inference, NHANES
type: topic
parent: statistics
---

Of 1,696 young adults examined in a national health survey, 389 had hypertension. A random sample of 40 of them contained 10. This unit establishes how far from the truth a share of 10 in 40 could be, how to test a claim about the true share, and how to compare it with another group's, for outcomes that are simply yes or no.

Many outcomes in medicine are of that kind: the patient has the condition or does not, recovered or did not, tested positive or negative. The quantity of interest is then a **proportion**, the share of a population with the outcome, and the data are counts. The earlier units built confidence intervals and tests for means of measurements. A proportion is also a mean, the mean of zeros and ones, so much of that machinery carries over. Two features of binary data change the details:

- The variance of a yes-or-no observation is fixed by its mean, $p(1-p)$. There is no separate spread to estimate, and a test of a stated proportion knows its standard error exactly.
- The count is a whole number. Its distribution is a lattice of separate probabilities, which a normal curve can only approximate.

The second feature has a consequence that surprises most people who meet it. The interval for a proportion found in nearly every textbook, $\hat{p} \pm z\sqrt{\hat{p}(1-\hat{p})/n}$, often covers the true proportion less often than its stated confidence level. Sometimes it covers much less, and not only in small samples. Because the count takes only $n + 1$ values, the coverage of any interval can be computed exactly rather than estimated by simulation. The unit uses that to compare the textbook interval with three alternatives:

- Wilson's score interval of 1927;
- the Agresti–Coull interval, built on Wilson's center;
- the Clopper–Pearson "exact" interval of 1934.

The same calculation measures the actual Type I error rates of the tests.

The unit takes four steps:

1. how a sample proportion varies from sample to sample, and when a normal curve describes it well;
2. intervals for one proportion, and why the textbook interval falls short;
3. tests for one proportion, their power, and the sample size a study needs;
4. the comparison of two proportions, including the chi-square test of a $2 \times 2$ table.

The examples use hypertension among adults examined in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018. Hypertension is defined as the National Center for Health Statistics defined it for those years: a mean systolic pressure of at least 130 mm Hg, a mean diastolic pressure of at least 80 mm Hg, or current use of blood pressure medication. The 5,182 nonpregnant adults with blood pressure readings serve as a population with known proportions. These run from 14.6% among women aged 18 to 39 to 80.0% among adults aged 60 and over. The notation follows the course text:

- $x$ events in a sample of $n$, and $\hat{p} = x/n$;
- a null value $p_0$ and an alternative $p_1$;
- for two groups, $\hat{p}_1$ and $\hat{p}_2$, and the pooled proportion $\hat{p}$.

Every number comes from a script in the site's repository, and each article ends with worked problems solved in full, among them three exercises from the course text.

## Articles

- [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]]: how far a sample proportion can stray from the truth. The NHANES hypertension data and their variables. The sample proportion as a mean of Bernoulli variables, with its mean and standard error derived. Sampling without replacement and the finite population correction, checked by simulation. The normal approximation and the continuity correction, against exact binomial and hypergeometric probabilities. The skewness of the binomial derived, and what the rule $np \ge 5$ does and does not guarantee.
- [[confidence-intervals-for-a-proportion|Confidence Intervals for a Proportion]]: why the textbook interval falls short, and what replaces it. The Wald interval and its coverage computed exactly, reproducing the published values of Brown, Cai and DasGupta (2001), and the two reasons it fails. Wilson's interval derived by inverting the test, and the Agresti–Coull interval, proved to contain it. The Clopper–Pearson interval from the binomial tails, with the proof that it never undercovers. Coverage and length of all four across sample sizes and proportions, and the rule of three for samples with no events.
- [[tests-and-sample-size-for-a-proportion|Tests and Sample Size for a Proportion]]: testing whether a proportion differs from a stated value, and how many observations it takes to tell. The one-sample $z$ test and why its standard error uses $p_0$. Its exact correspondence with the Wilson interval. The exact binomial test, and the actual Type I error rates of both, computed exactly. Power and the sample size formula derived, with the sawtooth that discreteness puts into exact power, and the sample size for estimating a proportion to a given margin of error.
- [[comparing-two-proportions|Comparing Two Proportions]]: whether two groups differ, and by how much. The pooled two-proportion $z$ test, and the interval for the difference with the unpooled standard error, with Newcombe's interval built on Wilson's. The chi-square test of a $2 \times 2$ table, with the proof that it is the square of the $z$ test. Yates' correction and Fisher's exact test, with its hypergeometric distribution derived. Risk difference, relative risk and odds ratio, and the sample size per group, checked by exact power and simulation.

## Related topics

This is the course's last unit, and it draws on most of the earlier ones:

- it applies the reasoning of [[confidence-intervals|Confidence Intervals]] and [[hypothesis-testing|Hypothesis Testing]] to counts;
- its sample size formulas parallel those for means in [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]] and [[sample-size-for-comparing-two-means|Sample Size for Comparing Two Means]];
- it rests on [[binomial-distribution|the binomial distribution]], [[normal-distribution|the normal distribution]] and [[central-limit-theorem|the central limit theorem]];
- the sign test in [[nonparametric-methods|Nonparametric Methods]] is its exact binomial test with $p_0 = 1/2$.

Relative risks and odds ratios, introduced in [[relative-risk-and-odds-ratio|Relative Risk and the Odds Ratio]], are estimated with adjustment for other variables by the library's [[logistic-regression|Logistic Regression]]. Tables larger than $2 \times 2$, paired and stratified tables, and agreement between raters are in the library's [[categorical-data-analysis|Categorical Data Analysis]]. Sensitivity, specificity and predictive values are proportions too; they are in [[screening-and-diagnostic-tests|Screening and Diagnostic Tests]]. The library's [[a-statistical-approach-to-model-evaluations|notes on error bars for evals]] apply the standard error of a proportion to language model benchmarks.

## References

- Brown, L. D., Cai, T. T., and DasGupta, A. (2001). Interval estimation for a binomial proportion. *Statistical Science*, 16(2), 101–133.
- Clopper, C. J., and Pearson, E. S. (1934). The use of confidence or fiducial limits illustrated in the case of the binomial. *Biometrika*, 26(4), 404–413.
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.2.4 (Does the proportion of defectives meet requirements?) and §7.3.3 (How can we determine whether two processes produce the same proportion of defectives?). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Ostchega, Y., Fryar, C. D., Nwankwo, T., and Nguyen, D. T. (2020). *Hypertension Prevalence Among Adults Aged 18 and Over: United States, 2017–2018*. NCHS Data Brief No. 364. National Center for Health Statistics.
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22(158), 209–212.
