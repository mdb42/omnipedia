---
title: Applied Statistics
summary: A collection on the statistics of health and medicine, from describing data, rates and diagnostic tests through probability distributions and the sampling distribution of the mean to confidence intervals, hypothesis tests, comparisons of means, analysis of variance, nonparametric methods and inference on proportions, with worked examples on public health data computed by published scripts.
tags: statistics, biostatistics, inference, confidence intervals, hypothesis testing
type: topic
order: 4
---

Statistics is the discipline of drawing conclusions from data that vary. Two patients given the same drug respond differently, two samples from the same population have different averages, and a screening test that is usually right is sometimes wrong. Applied statistics is the working toolkit for saying how much of what we see is signal and how much is chance: how to summarize data honestly, how to model the variation with probability, and how to turn a sample into an estimate with a stated margin of error or a test with a stated error rate.

This collection takes a biostatistical view of the subject, in which the data are usually measurements on people and the questions come from medicine and public health: how common a disease is, how good a diagnostic test is, whether a treatment changes an outcome, and how many patients a study needs.

## The course

The collection follows the site owner's course MTH 645, Applied Statistics. The course description: statistical concepts, methods and data analysis with emphasis on assumptions and the effects of violating them, using statistical software; statistical models, random sampling, the normal distribution, estimation, confidence intervals, tests and inferences for one and two populations, and analysis of variance. It followed the chapter order of Pagano and Gauvreau, *Principles of Biostatistics* (2nd ed.), and the twelve topics below are in that order. The notation follows the course's formula sheets: $z_{1-\alpha/2}$ and $t_{n-1,\,1-\alpha/2}$ for the quantiles that cut off the upper $\alpha/2$ of the standard normal and $t$ distributions (the sheets sometimes write $z_{\alpha/2}$ for the same point; these articles always use the subscript $1-\alpha/2$), $H_0$ and $H_A$ for the null and alternative hypotheses, $\bar{d}$ and $s_d$ for the mean and standard deviation of paired differences, and $s_p^2$, $s_W^2$ and $s_B^2$ for the pooled, within-groups and between-groups variances.

## How these articles are written

Each article teaches one method from the beginning, derives the results a student needs with every symbol defined, and checks the method by simulation where a simulation shows something a formula cannot. The examples use public health and medical data that anyone can obtain, such as the National Health and Nutrition Examination Survey (NHANES) of the US Centers for Disease Control and Prevention, or classic published data such as the sleep trial that Student used in 1908 to introduce the $t$ distribution, and synthetic data with a fixed random seed where a known truth is needed. Every number in an article is produced by a script in the site's repository (`tools/experiments/applied-statistics/`), and the figures are drawn from the same scripts' output. Definitions and results are cited to the NIST/SEMATECH *e-Handbook of Statistical Methods* and to the original papers.

The course stops before correlation and regression, which the [[data-science|Data Science]] collection covers: [[introduction-to-regression|Introduction to Regression]], [[simple-linear-regression|Simple Linear Regression]] (including confidence and prediction intervals for a fitted line), [[linear-regression-assumptions|Linear Regression Assumptions]] (including what violated assumptions do to interval coverage), [[multiple-linear-regression|Multiple Linear Regression]] and [[logistic-regression|Logistic Regression]]. The course wiki's [[significance-testing|Significance Testing]], written for comparing search engines, already works the paired $t$-test, sign test, Wilcoxon signed-rank test, randomization test and bootstrap on one example; the articles here link to it rather than repeat it.

Articles not yet written appear below as plain text.

## Descriptive Statistics

Before any inference, data have to be described: what kind of measurement each variable is, how its values are distributed, and which single numbers summarize its center and spread without misleading.

- [[types-of-numerical-data|Types of Numerical Data]]
- [[tables-and-graphs-for-data|Tables and Graphs for Data]]
- [[measures-of-center-and-spread|Measures of Center and Spread]]

## Rates and Standardization

Public health compares how often events happen in populations of different sizes and make-ups. Rates put counts on a common scale, and standardization removes the part of a difference between two populations that is due only to their age structure.

- [[rates-in-public-health|Rates in Public Health]]
- [[direct-and-indirect-standardization|Direct and Indirect Standardization]]

## Probability

The rules for reasoning about uncertain events, and the two measures epidemiology uses to compare the risk of disease between exposed and unexposed groups.

- [[rules-of-probability|The Rules of Probability]]
- [[conditional-probability-and-total-probability|Conditional Probability and the Law of Total Probability]]
- [[relative-risk-and-odds-ratio|Relative Risk and the Odds Ratio]]

## Screening and Diagnostic Tests

A diagnostic test is a classifier with medical consequences. This topic covers how its accuracy is measured, why a positive result for a rare disease is often a false alarm, and how the threshold between positive and negative trades one kind of error for the other. The course wiki's [[classification-evaluation|Evaluating Classifiers]] treats the same counts for text classification.

- [[sensitivity-and-specificity|Sensitivity and Specificity]]
- [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]]
- [[likelihood-ratios-for-diagnostic-tests|Likelihood Ratios for Diagnostic Tests]]
- [[roc-curves-for-diagnostic-tests|ROC Curves for Diagnostic Tests]]

## Theoretical Probability Distributions

Three distributions describe a large share of the data in medicine: the binomial for counts of successes in a fixed number of trials, the Poisson for counts of rare events, and the normal for measurements that vary symmetrically around a mean.

- [[binomial-distribution|The Binomial Distribution]]
- [[poisson-distribution|The Poisson Distribution]]
- [[normal-distribution|The Normal Distribution]]

## Sampling Distribution of the Mean

The bridge from probability to inference. A sample mean is itself a random quantity with a distribution of its own, centered on the population mean and narrower by a factor of $\sqrt{n}$, and close to normal for large samples whatever the shape of the population.

- [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]]
- [[central-limit-theorem|The Central Limit Theorem]]

## Confidence Intervals

An estimate is incomplete without a statement of how far it might be from the truth. This topic builds the confidence interval for a population mean from the sampling distribution, checks by simulation what its confidence level promises, derives Student's $t$ interval for the usual case where the standard deviation must be estimated, and covers one-sided bounds and the sample size needed for a given precision. Intervals for a proportion are in the last topic, and intervals for a regression slope in [[simple-linear-regression|Simple Linear Regression]].

- [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]]
- [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean: z and t]]
- [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]]

## Hypothesis Testing

The other half of inference: deciding whether data are consistent with a stated value of a parameter. The topic covers the logic of a test and its $p$-value, one- and two-sided tests for a mean, the two kinds of error, and the power of a test and the sample size it requires.

- [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]]
- [[type-i-and-type-ii-errors|Type I and Type II Errors]]
- [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]]

## Comparison of Two Means

Most studies compare two groups. When each subject is measured twice, the comparison reduces to one sample of differences; when the groups are independent, the test depends on whether their variances can be assumed equal. The paired $t$-test is worked in detail in [[significance-testing|Significance Testing]].

- [[paired-samples-t-test|The Paired Samples t-Test]]
- [[two-sample-t-test|The Two-Sample t-Test: Pooled and Welch]]
- [[sample-size-for-comparing-two-means|Sample Size for Comparing Two Means]]

## Analysis of Variance

Comparing more than two group means at once. One-way analysis of variance splits the variation in the data into a part between groups and a part within them, and multiple comparison procedures then find which groups differ without letting the error rate grow with the number of comparisons. A one-way analysis of variance is also a regression on indicator variables, as [[multiple-linear-regression|Multiple Linear Regression]] shows for categorical inputs.

- [[one-way-anova|One-Way Analysis of Variance]]
- [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]]

## Nonparametric Methods

Tests that rely on signs and ranks instead of a normal model, and so remain valid for skewed data, outliers and ordinal measurements, at some cost in power when the data are in fact normal.

- [[sign-and-signed-rank-tests|The Sign Test and the Wilcoxon Signed-Rank Test]]
- [[wilcoxon-rank-sum-test|The Wilcoxon Rank-Sum Test]]
- [[kruskal-wallis-test|The Kruskal-Wallis Test]]

## Inference on Proportions

Many outcomes in medicine are yes or no: the patient recovered or did not, the test was positive or negative. This topic approximates the binomial distribution by the normal, builds intervals and tests for one proportion and compares two, and shows why the textbook interval for a proportion can fail badly and what replaces it.

- [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]]
- [[confidence-intervals-for-a-proportion|Confidence Intervals for a Proportion]]
- [[tests-and-sample-size-for-a-proportion|Tests and Sample Size for a Proportion]]
- [[comparing-two-proportions|Comparing Two Proportions]]

## References

- NIST/SEMATECH. *e-Handbook of Statistical Methods*. National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., and Gauvreau, K. (2000). *Principles of Biostatistics* (2nd ed.). Duxbury.
- Student (1908). The probable error of a mean. *Biometrika*, 6(1), 1–25.
