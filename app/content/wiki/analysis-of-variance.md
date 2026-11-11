---
title: Analysis of Variance
summary: Comparing the means of more than two groups. One-way analysis of variance derived from the partition of the sum of squares, with the F test, its relation to the pooled t-test, its assumptions and Welch's version for unequal variances; and multiple comparison procedures that find which groups differ while controlling the family-wise error rate: Bonferroni, Holm and Tukey. Worked on NHANES blood pressures in four age groups.
tags: statistics, biostatistics, hypothesis testing, analysis of variance, ANOVA, F test, multiple comparisons, Bonferroni, Tukey HSD, inference
type: topic
course: mth-645
---

The previous unit compared two groups. Many studies have more: several doses of a drug, several treatment centers, several age groups. Testing every pair of groups with a $t$-test is tempting, and with four groups it means six tests whose chances of a false alarm accumulate. The analysis of variance replaces them with a single test of the hypothesis that all the group means are equal. It estimates the population variance twice, once from the variation within the groups and once from the variation of the group means around their overall mean, and compares the two: if the means are equal the estimates agree, and if not the second is inflated. Their ratio has Fisher's $F$ distribution when the null hypothesis holds.

The $F$ test says only that the means are not all equal. Finding which ones differ brings back the pairwise comparisons, now with procedures that keep the chance of any false alarm, the family-wise error rate, at the chosen level. This unit derives the analysis of variance from the partition of the total sum of squares, shows that for two groups it is exactly the pooled two-sample $t$-test, examines what unequal variances do to it and how Welch's version repairs them, and then develops the multiple comparison procedure the course uses, the Bonferroni correction, alongside Holm's and Tukey's refinements.

Both articles work one example: systolic blood pressures of 10 adults from each of four age groups in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018, in which both the mean and the spread of blood pressure rise with age. The notation follows the course's formula sheets: $k$ groups of sizes $n_i$ with $n = \sum n_i$, group means $\bar{x}_i$ and grand mean $\bar{x}$, the within-groups variance $s_W^2$ and the between-groups variance $s_B^2$, and the test statistic $F = s_B^2/s_W^2$ with $k - 1$ and $n - k$ degrees of freedom. Every number comes from a script in the site's repository.

## Articles

- [[one-way-anova|One-Way Analysis of Variance]]: the partition $SST = SSB + SSW$ and its degrees of freedom, the expected mean squares, the $F$ distribution of $s_B^2/s_W^2$ under the null hypothesis derived, the worked example and its ANOVA table ($F = 5.716$ on 3 and 36 degrees of freedom, $p = 0.0026$), the proof that $F = t^2$ for two groups, the assumptions with simulations of what unequal variances and unequal group sizes do together, Levene's test, Welch's analysis of variance (Welch, 1951) and its reduction to Welch's $t$-test, the analysis of variance as a regression on indicator variables, and a note on two-way designs and interaction.
- [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]]: the family-wise error rate of all pairwise $t$-tests by simulation, the Bonferroni correction proved from the union bound, Holm's step-down procedure (Holm, 1979) and its proof, Tukey's honestly significant difference from the studentized range, simultaneous confidence intervals, Scheffé's method for contrasts, why a significant $F$ test does not protect the comparisons that follow it, and the power each procedure gives up.

## Related topics

The unit builds on [[comparison-of-two-means|Comparison of Two Means]]: the within-groups variance generalizes the pooled variance of [[two-sample-t-test|the two-sample $t$-test]], the two-group analysis of variance is that test, and Welch's analysis of variance extends Welch's test in the same way. The library's [[multiple-linear-regression|Multiple Linear Regression]] covers indicator variables and interaction terms, which turn the analysis of variance into a regression and extend it to several factors. In information retrieval, [[significance-testing|Significance Testing]] meets the multiple comparisons problem when many search engine variants are compared with one baseline. For skewed data or outliers, [[kruskal-wallis-test|the Kruskal–Wallis test]] compares several groups by ranks, as the [[wilcoxon-rank-sum-test|Wilcoxon rank-sum test]] does for two.

## References

- Fisher, R. A. (1925). *Statistical Methods for Research Workers*. Oliver and Boyd. Chapter VII.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70.
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.4.3 (Are the means equal?) and §7.4.7 (How can we make multiple comparisons?). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Welch, B. L. (1951). On the comparison of several mean values: an alternative approach. *Biometrika*, 38(3–4), 330–336.
