---
title: Analysis of Variance
summary: Comparing the means of more than two groups. One-way analysis of variance derived from the partition of the sum of squares, with the F test, its relation to the pooled t-test, its assumptions and Welch's version for unequal variances; and multiple comparison procedures that find which groups differ while controlling the family-wise error rate: Bonferroni, Holm and Tukey. Worked on NHANES blood pressures in four age groups.
tags: statistics, biostatistics, hypothesis testing, analysis of variance, ANOVA, F test, multiple comparisons, Bonferroni, Tukey HSD, inference
type: topic
parent: statistics
---

Ten adults from each of four age groups have their blood pressure measured, and the four sample means differ, as any four sample means will. The oldest group averages 130 mm Hg and the youngest 108. The previous unit compared two groups; with four there are six pairs, and six $t$-tests at the 0.05 level give a false alarm far more often than 5% of the time. One test of whether the four population means differ at all is needed.

The **analysis of variance** is that test. It estimates the population variance twice. The first estimate comes from the variation within the groups, and the second from the variation of the group means around their overall mean. If the population means are equal, the two estimates agree; if they are not, the second is inflated. Their ratio has Fisher's $F$ distribution when the null hypothesis holds, and a large ratio is evidence against it.

The unit has two parts.

1. **Whether the group means differ at all.** The total sum of squares splits into a part between groups and a part within them, and the ratio of the two variance estimates gives the $F$ test. Its $F$ distribution under the null hypothesis is proved. For two groups it is exactly the pooled $t$-test. When the groups do not share a variance, Welch's version takes over.
2. **Which groups differ.** A significant $F$ test says only that the means are not all equal. Finding which ones differ brings back the pairwise comparisons. This time they come with procedures that keep the **family-wise error rate**, the chance of any false alarm, at the chosen level, and the proofs that they do.

The articles work one example: systolic blood pressures of 10 adults from each of four age groups in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018. In these data both the mean and the spread of blood pressure rise with age. The first and the last end with worked problems, built on the course text's exercise on blood pressure in four groups of diabetic patients defined by tobacco use. The notation follows the course text (Pagano, Gauvreau and Mattie, 2022):

- $k$ groups of sizes $n_i$, with $n = \sum n_i$;
- group means $\bar{x}_i$ and grand mean $\bar{x}$;
- the within-groups variance $s_W^2$ and the between-groups variance $s_B^2$;
- the test statistic $F = s_B^2/s_W^2$, with $k - 1$ and $n - k$ degrees of freedom.

Every number comes from a script in the site's repository.

## Articles

- [[one-way-anova|One-Way Analysis of Variance]]: one test compares several means by comparing two estimates of one variance. The partition $SST = SSB + SSW$ and its degrees of freedom, the expected mean squares, and the $F$ distribution of $s_B^2/s_W^2$ under the null hypothesis, proved in full by a rotation of the standardized group means. The worked example and its ANOVA table ($F = 5.716$ on 3 and 36 degrees of freedom, $p = 0.0026$). The proof that $F = t^2$ for two groups. The assumptions, with simulations of what unequal variances and unequal group sizes do together, and Levene's test. Welch's analysis of variance (Welch, 1951) and its reduction to Welch's $t$-test. Worked problems on the course text's exercise. This article is the course's home of the $F$ distribution.
- [[two-way-analysis-of-variance|Two-Way Analysis of Variance]]: the one-way analysis is a regression on indicator variables, and that view extends it to two factors and their interaction. The regression identities, the partition of the sum of squares for a two-way layout with equal cell sizes, proved, the three $F$ tests proved from projections, with expected mean squares and power, and an example on age group and sex.
- [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]]: procedures that find which groups differ once the $F$ test rejects. The family-wise error rate of all pairwise $t$-tests, measured by simulation. The union bound and the Bonferroni correction, both proved, and Holm's step-down procedure (Holm, 1979) with its proof. Tukey's honestly significant difference from the studentized range, simultaneous confidence intervals and Scheffé's method for contrasts, with its proof. Then why a significant $F$ test does not protect the comparisons that follow it, and the power each procedure gives up. On the worked sample, all three procedures find the oldest group above the two youngest and cannot establish the other four differences.

## Related topics

The unit builds on [[comparison-of-two-means|Comparison of Two Means]]. The within-groups variance generalizes the pooled variance of [[two-sample-t-test|the two-sample $t$-test]], the two-group analysis of variance is that test, and Welch's analysis of variance extends [[welch-t-test|Welch's test]] in the same way. The chi-squared distribution, from which the $F$ distribution is built, is defined in [[chi-squared-and-t-distributions|The Chi-Squared and t Distributions]].

The library's [[multiple-linear-regression|Multiple Linear Regression]] covers indicator variables and interaction terms. These turn the analysis of variance into a regression and extend it to several factors. In information retrieval, [[significance-testing|Significance Testing]] meets the multiple comparisons problem when many search engine variants are compared with one baseline.

The next unit, [[nonparametric-methods|Nonparametric Methods]], drops the assumption of normal populations. For skewed data or outliers, [[kruskal-wallis-test|the Kruskal–Wallis test]] compares several groups by ranks, as the [[wilcoxon-rank-sum-test|Wilcoxon rank-sum test]] does for two.

## References

- Fisher, R. A. (1925). *Statistical Methods for Research Workers*. Oliver and Boyd. Chapter VII.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70.
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.4.3 (Are the means equal?) and §7.4.7 (How can we make multiple comparisons?). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Welch, B. L. (1951). On the comparison of several mean values: an alternative approach. *Biometrika*, 38(3–4), 330–336.
