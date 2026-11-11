---
title: ROC Curves for Diagnostic Tests
summary: The trade-off between sensitivity and specificity as the cut-off of a continuous test moves. The empirical ROC curve with tied results; the area under it as the probability that a person with the condition scores higher than one without, proved and computed as the Mann-Whitney statistic; its standard error by Hanley and McNeil, by DeLong's method and by the bootstrap; comparing two tests on the same patients; the slope of the curve as a likelihood ratio; and choosing the cut-off by Youden's index or by expected cost with prevalence, with iso-cost lines. Worked on HbA1c, BMI and age as screens for a diabetic fasting glucose in NHANES adults.
tags: statistics, biostatistics, diagnostic tests, ROC curve, AUC, Mann-Whitney, Wilcoxon rank-sum, Youden index, DeLong test, Hanley-McNeil, cut-off, expected cost, diabetes, HbA1c, NHANES
topic: screening-and-diagnostic-tests
---

The 6.5% threshold for HbA1c is one choice among many. [[sensitivity-and-specificity|Sensitivity and Specificity]] found that at 6.5% the test catches 47.0% of the adults whose fasting plasma glucose (FPG) is in the diabetic range and clears 98.7% of the others, and [[likelihood-ratios-for-diagnostic-tests|Likelihood Ratios for Diagnostic Tests]] found evidence for the condition in HbA1c values well below the threshold. Lowering the threshold catches more cases and flags more people without the condition. The **receiver operating characteristic (ROC) curve** displays that trade-off for every possible threshold at once, and the area under it summarizes how well the measurement separates the two groups regardless of where the threshold is put.

ROC graphs come from signal detection theory, where they plotted the rate of hits against the rate of false alarms (Fawcett, 2006, §1). The library's [[binary-classification-metrics|Binary Classification Metrics]] introduces the ROC curve for a machine-learning classifier and works a small example by hand; this article develops the statistics a diagnostic study needs: ties in a measured test, the connection to the rank-sum test, standard errors, the comparison of two tests on the same patients and the choice of a clinical cut-off. The data are the 1,975 adults of the National Health and Nutrition Examination Survey (NHANES) 2017 to 2018 who had no diabetes diagnosis, 115 of whom have an FPG of 126 mg/dL or more, the reference definition used throughout this unit.

## From cut-offs to a curve

Call a result positive when the HbA1c is at or above a cut-off $c$. Each cut-off gives a sensitivity, the true positive rate $\mathrm{TPR}(c)$, and a false positive rate $\mathrm{FPR}(c) = 1 - \mathrm{Sp}(c)$:

| Cut-off | TP (of 115) | Sensitivity | FP (of 1,860) | False positive rate | $\mathrm{Se} + \mathrm{Sp} - 1$ |
|---|---|---|---|---|---|
| 5.5% | 109 | 0.948 | 944 | 0.508 | 0.440 |
| 5.7% | 98 | 0.852 | 595 | 0.320 | 0.532 |
| 5.9% | 91 | 0.791 | 303 | 0.163 | 0.628 |
| 6.0% | 86 | 0.748 | 217 | 0.117 | 0.631 |
| 6.2% | 72 | 0.626 | 90 | 0.048 | 0.578 |
| 6.5% | 54 | 0.470 | 25 | 0.013 | 0.456 |
| 6.8% | 39 | 0.339 | 7 | 0.004 | 0.335 |
| 7.0% | 28 | 0.243 | 4 | 0.002 | 0.241 |

As the cut-off falls, both rates can only rise, because every person positive at a higher cut-off is still positive at a lower one. Plotting $\mathrm{TPR}$ against $\mathrm{FPR}$ for every cut-off gives the ROC curve, which runs from $(0, 0)$, where the cut-off is above every value and nobody is positive, to $(1, 1)$, where everybody is. A test that carries no information about the condition has the same distribution in both groups, so each cut-off flags the same fraction of each, and its curve is the diagonal. A perfect test reaches $(0, 1)$, all cases found with no false positives.

{{figure: roc-three-scores.svg | ROC curves of three measurements as screens for an FPG of 126 mg/dL or more, on the 1,942 adults with all three recorded. HbA1c bows far toward the top left (area 0.887); age and BMI, which are risk factors rather than measurements of glucose, are much closer to the dotted diagonal of an uninformative test. The two marked points on the HbA1c curve are the ADA cut-off of 6.5% and the cut-off of 6.0% that maximizes Youden's index.}}

HbA1c is reported to one decimal place, so the 1,975 adults have only 48 distinct values and the empirical curve has 49 points. At each value, cases and non-cases with that exact HbA1c switch from negative to positive together, and the curve moves diagonally, up by the share of cases and right by the share of non-cases at that value. Joining the points with straight lines is the standard convention; Fawcett (2006, §5) explains the diagonal segment as the expected curve over the possible orderings of the tied results, and the proof below shows that the area under it counts each tied pair as one half.

## The area under the curve

The **area under the ROC curve (AUC)** is 0.5 for an uninformative test and 1 for a perfect one. Its value has a direct interpretation. Let $X$ be the result of a randomly chosen person with the condition and $Y$ that of a randomly chosen person without it, independently.

*Proposition.* For the empirical ROC curve of $n_1$ cases and $n_0$ non-cases, with tied points joined by straight segments,

$$\mathrm{AUC} = \frac{1}{n_1 n_0}\sum_{i=1}^{n_1}\sum_{j=1}^{n_0}\left[\mathbf{1}(x_i > y_j) + \tfrac12\,\mathbf{1}(x_i = y_j)\right],$$

the proportion of case and non-case pairs in which the case has the higher result, counting ties as one half. It is the sample estimate of $P(X > Y) + \tfrac12 P(X = Y)$.

*Proof.* List the distinct values from the highest down, $v_1 > v_2 > \cdots$. At $v_k$, let $a_k$ cases and $b_k$ non-cases have that value, and let $A_{k}$ be the number of cases with values above $v_k$. Lowering the cut-off past $v_k$ moves the curve right by $b_k/n_0$, from height $A_k/n_1$ to height $(A_k + a_k)/n_1$. The area under that segment is a trapezoid, its width times its average height:

$$\frac{b_k}{n_0}\cdot\frac{1}{n_1}\left(A_k + \frac{a_k}{2}\right) = \frac{1}{n_1 n_0}\left(b_k A_k + \tfrac12\,a_k b_k\right).$$

Each of the $b_k$ non-cases at $v_k$ is exceeded by exactly the $A_k$ cases above $v_k$ and tied with the $a_k$ cases at $v_k$, so $b_k A_k$ counts the pairs in which one of these non-cases is below a case, and $a_k b_k$ the pairs in which it is tied with one. Summing over $k$ counts every non-case once, so the total area is the number of pairs with the case higher, plus half the number tied, divided by $n_1 n_0$. $\square$

For HbA1c there are $115 \times 1{,}860 = 213{,}900$ case and non-case pairs. In 187,328 the case has the higher HbA1c, in 5,817 the two are tied, and in 20,755 the non-case is higher, so

$$\mathrm{AUC} = \frac{187{,}328 + 5{,}817/2}{213{,}900} = \frac{190{,}236.5}{213{,}900} = 0.8894.$$

The trapezoid area under the 49-point curve gives the same 0.8894. A randomly chosen adult with a diabetic fasting glucose has the higher HbA1c than a randomly chosen adult without one about 89% of the time, counting ties as half. Hanley and McNeil (1982) give this interpretation and attribute the underlying result, that the area under the ROC curve equals the probability of correctly ranking a randomly chosen abnormal and normal case, to Green and Swets's *Signal Detection Theory and Psychophysics* (1966).

### The connection to the rank-sum test

The double sum is the Mann–Whitney statistic $U$ of [[wilcoxon-rank-sum-test|The Wilcoxon Rank-Sum Test]], computed for the cases, and the AUC is $U/(n_1 n_0)$, the estimate of the probability that article calls $\theta$. Equivalently, rank all 1,975 HbA1c values together with tied values sharing the mean of their ranks; the cases' ranks sum to $W = 196{,}906.5$, and $U = W - n_1(n_1 + 1)/2 = 196{,}906.5 - 6{,}670 = 190{,}236.5$. The script computes the AUC this way, which takes one sort instead of a quarter of a million comparisons.

Two consequences follow. First, testing whether a measurement has any discriminating power, $H_0\colon \mathrm{AUC} = 0.5$, is the rank-sum test; here $W$ is 14.07 standard deviations above its null mean of 113,620 (with the correction for ties), so the evidence is overwhelming, as it would be for any measurement this closely tied to the reference definition. Second, the AUC depends on the results only through their order. Any increasing transformation of the scale (logarithms, mmol/mol instead of percent) leaves the AUC unchanged, and so does the prevalence, since the AUC is a comparison between one case and one non-case. Fawcett (2006, §7) states the equivalence with the Wilcoxon statistic for classifier scores.

### A single cut-off as a curve

A test reported only as positive or negative has a curve with one interior point, $(1 - \mathrm{Sp}, \mathrm{Se})$, joined to the corners. Its area is two triangles and a rectangle, which simplify to $(\mathrm{Se} + \mathrm{Sp})/2$. For HbA1c dichotomized at 6.5% this is $(0.470 + 0.987)/2 = 0.728$, against 0.889 for the full measurement: reporting only "positive" or "negative" discards a large part of the discriminating power. The quantity $2\,\mathrm{AUC} - 1 = \mathrm{Se} + \mathrm{Sp} - 1$ for one cut-off is Youden's index, which reappears below.

## How precise is an AUC?

The AUC is an estimate, and its standard error is needed to report an interval or to compare tests.

**Hanley and McNeil (1982)** derived the variance of $U/(n_1 n_0)$ from the theory of the Wilcoxon statistic:

$$\mathrm{SE}(\widehat{\mathrm{AUC}}) = \sqrt{\frac{A(1 - A) + (n_1 - 1)(Q_1 - A^2) + (n_0 - 1)(Q_2 - A^2)}{n_1 n_0}},$$

where $A$ is the AUC, $Q_1$ is the probability that two randomly chosen cases both rank above one randomly chosen non-case, and $Q_2$ is the probability that one randomly chosen case ranks above two randomly chosen non-cases. $Q_1$ and $Q_2$ depend on the shapes of the two distributions. Hanley and McNeil found that the approximations

$$Q_1 = \frac{A}{2 - A}, \qquad Q_2 = \frac{2A^2}{1 + A},$$

which hold exactly when the results follow exponential distributions, give standard errors close to those of other models and slightly conservative in the range of areas of interest. With $A = 0.8894$, $Q_1 = 0.8008$ and $Q_2 = 0.8373$, and the standard error is 0.0202.

**DeLong, DeLong and Clarke-Pearson (1988)** replaced the approximations with an estimate from the data. Each case $i$ gets a "placement value" $V_{10}(x_i)$, the fraction of non-cases it exceeds (ties counted as one half), and each non-case $j$ a value $V_{01}(y_j)$, the fraction of cases that exceed it. Both sets average to the AUC, and

$$\widehat{\mathrm{Var}}(\widehat{\mathrm{AUC}}) = \frac{s_{10}^2}{n_1} + \frac{s_{01}^2}{n_0},$$

with $s_{10}^2$ and $s_{01}^2$ the sample variances of the two sets of placement values. For HbA1c the standard error is 0.0177.

**The bootstrap** resamples the 115 cases and the 1,860 non-cases separately, with replacement, and recomputes the AUC each time. With 2,000 resamples and 30 seeds, the median bootstrap standard error was 0.0176 (interquartile range 0.0173 to 0.0178).

DeLong's method and the bootstrap agree closely; the Hanley–McNeil formula, whose exponential approximation its authors found slightly conservative for areas of 0.8 or more, is about 0.0025 larger. The 95% interval from DeLong's standard error is $0.889 \pm 1.96 \times 0.0177 = (0.855, 0.924)$. The standard error is driven by the 115 cases far more than by the 1,860 non-cases: in DeLong's formula the cases' term is 0.00030 and the non-cases' 0.000009. A study with few cases has an imprecise AUC however many non-cases it includes.

## Comparing two tests

Is HbA1c a better screen than BMI? On the 1,942 adults whose BMI was recorded (113 cases), the AUCs are 0.887 for HbA1c, 0.657 for BMI and 0.676 for age, with DeLong standard errors 0.0180, 0.0244 and 0.0216. The course notes compare two AUCs with

$$z = \frac{\mathrm{AUC}_1 - \mathrm{AUC}_2}{\sqrt{\mathrm{SE}_1^2 + \mathrm{SE}_2^2}},$$

which is right when the two AUCs come from independent samples of patients. When both tests are measured on the same patients, as here and in most diagnostic studies, the two estimates are correlated, and the variance of their difference is $\mathrm{SE}_1^2 + \mathrm{SE}_2^2 - 2\,\mathrm{Cov}$. DeLong's method estimates the covariance from the same placement values, computed for each test on the same people. Hanley and McNeil (1983) gave an earlier correction based on the correlation between the tests.

For HbA1c against BMI, the estimated correlation between the two AUCs is 0.115. The difference is $0.887 - 0.657 = 0.2307$; its paired standard error is 0.0286, giving $z = 8.06$, against 0.0303 and $z = 7.61$ from the unpaired formula. The conclusion does not change here, because the difference is large. For BMI against age the correlation is negative, $-0.254$, and the difference $-0.019$ has a paired standard error of 0.0365 ($z = -0.53$, $p = 0.599$): the two risk factors are about equally weak screens. A positive correlation, the usual case for two tests of the same condition, makes the unpaired formula too conservative, and a negative one makes it too liberal.

## Choosing the cut-off

The ROC curve shows the options; choosing among them needs a criterion.

### Youden's index

Youden (1950) proposed rating a test by $J = \mathrm{Se} + \mathrm{Sp} - 1$, the vertical distance from the diagonal to the point on the curve. Choosing the cut-off that maximizes $J$ treats a point of sensitivity and a point of specificity as equally valuable. For HbA1c the maximum, $J = 0.6312$, is at 6.0% (sensitivity 0.748, false positive rate 0.117), with 5.9% close behind at 0.6284. The point closest to the corner $(0, 1)$, another common criterion, is 5.9% here. The ADA's 6.5% gives $J = 0.456$.

A cut-off chosen to maximize $J$ on a data set gives an optimistic estimate of $J$ on that data set, for the same reason that a model looks better on its training data; the honest estimate comes from new data or cross-validation, as the library's [[binary-classification-metrics|Binary Classification Metrics]] illustrates. More basically, Youden's criterion ignores both the prevalence and the consequences of the two errors.

### Expected cost

Suppose a missed case costs $C_{\mathrm{FN}}$ and a false positive costs $C_{\mathrm{FP}}$, in any common unit, and correct results cost nothing. Among adults screened, a fraction $\pi$ have the condition, and each is missed with probability $1 - \mathrm{TPR}(c)$; a fraction $1 - \pi$ do not, and each is flagged with probability $\mathrm{FPR}(c)$. The expected cost per adult screened is

$$\mathrm{Cost}(c) = \pi\,C_{\mathrm{FN}}\,[1 - \mathrm{TPR}(c)] + (1 - \pi)\,C_{\mathrm{FP}}\,\mathrm{FPR}(c).$$

All points of ROC space with the same expected cost lie on a straight line, since the cost is linear in the two rates. Setting the cost constant and solving for $\mathrm{TPR}$ gives lines of slope

$$m = \frac{(1 - \pi)\,C_{\mathrm{FP}}}{\pi\,C_{\mathrm{FN}}},$$

and lines further to the upper left have lower cost. The best cut-off is where the highest such line touches the curve. Fawcett (2006, §6) calls these iso-performance lines and derives the same slope. When the condition is rare, $(1 - \pi)/\pi$ is large and the lines are steep, favoring a strict cut-off with few false positives, unless missed cases are judged much more costly.

The slope of the ROC curve between two cut-offs is (change in TPR)/(change in FPR), which is the likelihood ratio of the results between them, as defined in [[likelihood-ratios-for-diagnostic-tests|Likelihood Ratios for Diagnostic Tests]]. The tangency condition therefore has a direct reading: call a result positive exactly when its likelihood ratio exceeds $m$, that is, when its post-test odds exceed $C_{\mathrm{FP}}/C_{\mathrm{FN}}$. On a curve whose slope decreases steadily (a concave curve), this is the same as choosing the cut-off.

With the NHANES prevalence, $\pi = 0.0582$:

| $C_{\mathrm{FN}} / C_{\mathrm{FP}}$ | Slope $m$ | Best cut-off | Sensitivity | False positive rate | False positives per 1,000 | Missed cases per 1,000 |
|---|---|---|---|---|---|---|
| 1 | 16.17 | 6.8% | 0.339 | 0.004 | 3.5 | 38.5 |
| 5 | 3.23 | 6.2% | 0.626 | 0.048 | 45.6 | 21.8 |
| 10 | 1.62 | 6.1% | 0.687 | 0.073 | 68.4 | 18.2 |
| 50 | 0.32 | 5.5% | 0.948 | 0.508 | 478.0 | 3.0 |

{{figure: iso-cost-lines.svg | The HbA1c ROC curve (the left part, false positive rates up to 0.62) with the lowest-cost iso-cost line for three cost ratios. When a missed case costs the same as a false positive, the line is steep and touches the curve at a strict cut-off, 6.8%; when a miss costs 10 times as much it touches at 6.1%, and at 50 times at 5.5%, where half of the adults without the condition are flagged.}}

The table makes the role of prevalence concrete. With equal costs, the best rule flags almost nobody, because at 5.8% prevalence nearly every flagged person would otherwise be a false positive; it misses two thirds of the cases. Only when a missed case is judged several times as costly as an unnecessary confirmatory test does the best cut-off move into the range that a screening program would use. Neither 6.0% (Youden) nor 6.5% (the ADA) is optimal for any of these cost ratios in this population, and that is not a defect of either: a diagnostic threshold in a guideline must serve many populations and purposes at once, while the cost calculation answers one question for one population. What the calculation does show is that a cut-off is a decision, which depends on the prevalence and on judgments of cost that statistics cannot supply.

A different criterion fixes one error rate and optimizes the other. Allowing at most 5% false positives, the most sensitive HbA1c cut-off is 6.2%, with sensitivity 0.626. The area under the part of the curve over a range of false positive rates, the partial AUC, summarizes a test over that range when only strict cut-offs are of practical interest.

## What the ROC curve does not show

The ROC curve inherits the properties of sensitivity and specificity. It does not depend on the prevalence, so it describes the test but not what a positive result means for a patient; for that, the predictive values of [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]] are needed at the chosen cut-off. It does depend on the spectrum of cases and non-cases, so a curve from a study of severe cases and healthy controls lies above the curve the test will achieve in screening, for the reasons given in [[sensitivity-and-specificity|Sensitivity and Specificity]]. And its area averages over all cut-offs, including those no one would use; two tests with the same AUC can differ greatly in the region that matters.

## Corrections to the course notes

The unit's notes describe the construction of the ROC curve, the reading of its corners and diagonal, $\mathrm{AUC} = P(X_{\text{diseased}} > X_{\text{healthy}})$ and the standard error of Hanley and McNeil as here. Stated more precisely: the AUC interpretation counts ties as one half, which matters for a test reported to one decimal place; and the two quantities $Q_1$ and $Q_2$ in the standard error, which the notes call complex functions of the true and false positive rates, are the probabilities of two cases outranking one non-case and of one case outranking two non-cases, with the approximations $A/(2 - A)$ and $2A^2/(1 + A)$. The notes' $z$-statistic for comparing two AUCs, $(\mathrm{AUC}_1 - \mathrm{AUC}_2)/\sqrt{\mathrm{SE}_1^2 + \mathrm{SE}_2^2}$, applies to AUCs from independent groups of patients; when both tests are measured on the same patients the covariance must be subtracted, as in DeLong's method. The notes' cost criterion $c_1(1 - \mathrm{Sensitivity}) + c_2(1 - \mathrm{Specificity})$ leaves out the prevalence; the expected cost per person weights the two terms by $\pi$ and $1 - \pi$. Without the weights, equal costs give Youden's cut-off of 6.0%; with them, the equal-cost optimum in this population is 6.8%. The notes' other criteria, Youden's index and the distance to $(0, 1)$, are as stated.

## Summary

| Quantity | Formula | HbA1c |
|---|---|---|
| ROC point at cut-off $c$ | $(\mathrm{FPR}(c), \mathrm{TPR}(c))$ | 6.5%: (0.013, 0.470) |
| AUC | $U/(n_1 n_0)$, $P(X > Y) + \tfrac12 P(X = Y)$ | 0.889 (0.855, 0.924) |
| One cut-off as a curve | $(\mathrm{Se} + \mathrm{Sp})/2$ | 0.728 at 6.5% |
| Youden's index | $\max_c [\mathrm{Se}(c) + \mathrm{Sp}(c) - 1]$ | 0.631 at 6.0% |
| Iso-cost slope | $(1 - \pi)\,C_{\mathrm{FP}}/(\pi\,C_{\mathrm{FN}})$ | 16.2 for equal costs |

## In Python

```python
import numpy as np
from scipy.stats import mannwhitneyu
from sklearn.metrics import roc_auc_score, roc_curve

def auc_ci(score, disease, z=1.96):
    """AUC with DeLong's standard error (ties counted as 1/2)."""
    s, d = np.asarray(score, float), np.asarray(disease, bool)
    x, y = s[d], s[~d]
    v10 = np.array([(np.sum(xi > y) + 0.5 * np.sum(xi == y)) / len(y) for xi in x])
    v01 = np.array([(np.sum(x > yj) + 0.5 * np.sum(x == yj)) / len(x) for yj in y])
    auc = v10.mean()
    se = np.sqrt(v10.var(ddof=1) / len(x) + v01.var(ddof=1) / len(y))
    return auc, auc - z * se, auc + z * se

# a1c: HbA1c values; fpg_high: FPG >= 126 (both arrays from NHANES 2017-2018)
# roc_auc_score(fpg_high, a1c)                        -> 0.8894
# mannwhitneyu(a1c[fpg_high], a1c[~fpg_high]).statistic / (115 * 1860)  -> 0.8894
# auc_ci(a1c, fpg_high)                               -> (0.8894, 0.855, 0.924)
# fpr, tpr, thresholds = roc_curve(fpg_high, a1c)     # the points of the curve
```

`roc_curve` returns a point for each distinct value at which the curve changes direction (all 49 with `drop_intermediate=False`); tied values produce the diagonal segments described above, and `roc_auc_score` counts ties as one half. Every number in this article is computed by `tools/experiments/applied-statistics/roc-curves-for-diagnostic-tests.py` in the site's repository, from the NHANES files loaded by `screendata.py`, which implements the Hanley–McNeil and DeLong standard errors directly.

## References

- DeLong, E. R., DeLong, D. M., and Clarke-Pearson, D. L. (1988). Comparing the areas under two or more correlated receiver operating characteristic curves: A nonparametric approach. *Biometrics*, 44(3), 837–845.
- Fawcett, T. (2006). An introduction to ROC analysis. *Pattern Recognition Letters*, 27(8), 861–874.
- Green, D. M., and Swets, J. A. (1966). *Signal Detection Theory and Psychophysics*. Wiley. Cited through Hanley and McNeil (1982).
- Hanley, J. A., and McNeil, B. J. (1982). The meaning and use of the area under a receiver operating characteristic (ROC) curve. *Radiology*, 143(1), 29–36.
- Hanley, J. A., and McNeil, B. J. (1983). A method of comparing the areas under receiver operating characteristic curves derived from the same cases. *Radiology*, 148(3), 839–843.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: DEMO_J, DIQ_J, BMX_J, GLU_J and GHB_J data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Youden, W. J. (1950). Index for rating diagnostic tests. *Cancer*, 3(1), 32–35.
