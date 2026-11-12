---
title: One-Way Analysis of Variance
summary: Comparing the means of several independent groups with one test. The partition of the total sum of squares into between-groups and within-groups parts, the expected mean squares, the F distribution of s_B^2 / s_W^2 under the null hypothesis derived, a worked example on NHANES blood pressures in four age groups, why F equals t squared for two groups, the assumptions and what unequal variances do, Welch's analysis of variance, the link to regression on indicator variables, and a note on two-way designs and interaction.
tags: statistics, biostatistics, hypothesis testing, analysis of variance, ANOVA, F test, F distribution, Welch ANOVA, sums of squares, NHANES
topic: analysis-of-variance
---

Systolic blood pressure rises with age. Among the adults examined in the NHANES survey of 2017 to 2018, those aged 18 to 29 averaged 113.18 mm Hg and those aged 60 and over 136.85 mm Hg, with the two middle age groups in between. A study that measures ten people from each of four age groups sees four sample means that differ, as any four sample means will, and has to decide whether they differ by more than chance would make them. The [[two-sample-t-test|two-sample $t$-test]] answers that question for two groups. With four groups there are six pairs, and running six $t$-tests at the 0.05 level gives a chance of a false alarm well above 0.05; [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]] measures how much above. What is needed first is one test of the single hypothesis that all the population means are equal.

**Analysis of variance** provides it. The idea is to estimate the population variance in two ways: once from the spread of the observations within each group, which does not depend on whether the group means differ, and once from the spread of the group means around their overall mean, which is inflated when they do. If the means are equal, the two estimates agree apart from sampling error, and their ratio is near 1. If they are not, the second estimate is larger. The ratio has a known distribution when the null hypothesis is true, Fisher's $F$ distribution, and that gives the test.

This article derives the test, works it on NHANES blood pressures, and then examines its assumptions, in particular the assumption that the groups share a variance, which these data violate and which Welch's version of the test drops.

## Notation and hypotheses

The notation follows the course's formula sheet. There are $k$ groups. Group $i$ is a random sample of size $n_i$ from a population with mean $\mu_i$; its observations are $x_{i1}, \ldots, x_{in_i}$, with sample mean $\bar{x}_i$ and sample variance $s_i^2$. The groups are independent of one another, and $n = n_1 + \cdots + n_k$ is the total number of observations. The **grand mean** is the mean of all $n$ observations,

$$\bar{x} = \frac{1}{n}\sum_{i=1}^{k}\sum_{j=1}^{n_i} x_{ij} = \frac{\sum_{i} n_i \bar{x}_i}{\sum_i n_i},$$

which is the average of the group means weighted by the group sizes. It equals the plain average of the group means only when the groups are the same size; with unequal groups, averaging the group means directly is a common slip.

The hypotheses are

$$H_0: \mu_1 = \mu_2 = \cdots = \mu_k, \qquad H_A: \text{at least one pair of means differs}.$$

The alternative does not say which means differ, or how many; rejecting $H_0$ says only that the means are not all equal. Finding which ones differ is the job of [[multiple-comparisons-and-bonferroni|multiple comparison procedures]].

The model behind the test writes each observation as its group's mean plus an error,

$$x_{ij} = \mu_i + \varepsilon_{ij},$$

with the errors independent and normally distributed with mean 0 and a common variance $\sigma^2$. The NIST/SEMATECH *e-Handbook of Statistical Methods* (§7.4.3.2) states the same model in the form $\mu + \tau_i$, splitting each group mean into an overall level and a group effect. Both forms make the same three assumptions: independent observations, normal errors, and one variance for all groups.

## The partition of the sum of squares

The total variation in the data is measured by the **total sum of squares**, the squared deviations of all observations from the grand mean:

$$SST = \sum_{i=1}^{k}\sum_{j=1}^{n_i}(x_{ij} - \bar{x})^2.$$

Each deviation splits into a part within the group and a part between groups:

$$x_{ij} - \bar{x} = (x_{ij} - \bar{x}_i) + (\bar{x}_i - \bar{x}).$$

Squaring and summing over all observations,

$$\sum_{i}\sum_{j}(x_{ij} - \bar{x})^2 = \sum_{i}\sum_{j}(x_{ij} - \bar{x}_i)^2 + \sum_{i}\sum_{j}(\bar{x}_i - \bar{x})^2 + 2\sum_{i}(\bar{x}_i - \bar{x})\sum_{j}(x_{ij} - \bar{x}_i).$$

The cross term vanishes, because for each group the inner sum $\sum_j (x_{ij} - \bar{x}_i)$ is the sum of deviations from that group's own mean, which is zero. In the second term, $(\bar{x}_i - \bar{x})^2$ does not depend on $j$, so summing over the $n_i$ members of group $i$ multiplies it by $n_i$. The result is the identity

$$\underbrace{\sum_{i}\sum_{j}(x_{ij} - \bar{x})^2}_{SST} = \underbrace{\sum_{i} n_i(\bar{x}_i - \bar{x})^2}_{SSB} + \underbrace{\sum_{i}\sum_{j}(x_{ij} - \bar{x}_i)^2}_{SSW},$$

the **between-groups sum of squares** $SSB$, which measures how far the group means are from the grand mean, plus the **within-groups sum of squares** $SSW$, which measures how far the observations are from their own group's mean. The NIST handbook (§7.4.3.1) calls this decomposition the guiding principle of the analysis of variance; it names the two parts the treatment and error sums of squares, abbreviated $SST$ and $SSE$, so the handbook's $SST$ is this article's $SSB$. The within-groups sum can be computed from the group variances, since $\sum_j (x_{ij} - \bar{x}_i)^2 = (n_i - 1)s_i^2$:

$$SSW = (n_1 - 1)s_1^2 + (n_2 - 1)s_2^2 + \cdots + (n_k - 1)s_k^2.$$

The degrees of freedom split the same way. The total sum of squares has $n - 1$, since the $n$ deviations from the grand mean sum to zero. The within-groups sum has $n - k$: each group contributes $n_i - 1$, having lost one to its own mean. The between-groups sum has $k - 1$: it is built from $k$ group means whose weighted deviations from the grand mean sum to zero. And $(k - 1) + (n - k) = n - 1$.

## Two estimates of the variance

Dividing each sum of squares by its degrees of freedom gives a **mean square**, and the formula sheet names the two that matter:

$$s_W^2 = \frac{(n_1 - 1)s_1^2 + \cdots + (n_k - 1)s_k^2}{n_1 + n_2 + \cdots + n_k - k}, \qquad s_B^2 = \frac{n_1(\bar{x}_1 - \bar{x})^2 + \cdots + n_k(\bar{x}_k - \bar{x})^2}{k - 1}.$$

The **within-groups variance** $s_W^2$ is the [[two-sample-t-test|pooled variance]] $s_p^2$ of the two-sample $t$-test extended to $k$ groups: a weighted average of the group variances, each weighted by its degrees of freedom. The **between-groups variance** $s_B^2$ measures the spread of the group means. To see what each one estimates, take their expected values under the model.

**The within-groups variance.** Each $S_i^2$ is an unbiased estimate of $\sigma^2$, so $E[(n_i - 1)S_i^2] = (n_i - 1)\sigma^2$, and summing over groups gives $E[SSW] = (n - k)\sigma^2$. Therefore

$$E[s_W^2] = \sigma^2,$$

whether or not the group means are equal. The within-groups variance never sees the differences between groups, because every observation is measured from its own group's mean.

**The between-groups variance.** Write $\bar{\mu} = \sum_i n_i\mu_i / n$ for the weighted average of the population means, the quantity the grand mean estimates. Expanding the square, $SSB = \sum_i n_i\bar{X}_i^2 - n\bar{X}^2$. Each group mean has mean $\mu_i$ and variance $\sigma^2/n_i$, so $E[\bar{X}_i^2] = \mu_i^2 + \sigma^2/n_i$. The grand mean is $\bar{X} = \sum_i n_i\bar{X}_i/n$, with mean $\bar{\mu}$ and variance $\sum_i n_i^2(\sigma^2/n_i)/n^2 = \sigma^2/n$, so $E[\bar{X}^2] = \bar{\mu}^2 + \sigma^2/n$. Then

$$E[SSB] = \sum_i n_i\mu_i^2 + k\sigma^2 - n\bar{\mu}^2 - \sigma^2 = (k - 1)\sigma^2 + \sum_i n_i(\mu_i - \bar{\mu})^2,$$

using $\sum_i n_i\mu_i^2 - n\bar{\mu}^2 = \sum_i n_i(\mu_i - \bar{\mu})^2$, the same identity as for any weighted variance. Dividing by $k - 1$,

$$E[s_B^2] = \sigma^2 + \frac{\sum_i n_i(\mu_i - \bar{\mu})^2}{k - 1}.$$

When $H_0$ is true, every $\mu_i$ equals $\bar{\mu}$, the second term is zero, and $s_B^2$ is a second unbiased estimate of $\sigma^2$. When $H_0$ is false, $s_B^2$ estimates $\sigma^2$ plus a positive amount that grows with the differences between the means and with the group sizes. This is the whole logic of the test: compare the two estimates, and reject $H_0$ when $s_B^2$ is too much larger than $s_W^2$ to be chance. The NIST handbook (§7.4.3.3) puts it the same way: under the null hypothesis the two mean squares estimate the same quantity and their ratio should be close to 1.

A simulation confirms the two expectations. The script drew 300,000 sets of four normal samples of 10, with population means equal to the four NHANES age-group means and a common standard deviation of 17.057 mm Hg (the square root of the average of the four population variances), so that $\sigma^2 = 290.94$ and $\sum_i n_i(\mu_i - \bar{\mu})^2/(k - 1) = 1074.96$. The theory predicts $E[s_W^2] = 290.94$ and $E[s_B^2] = 1365.90$; the simulated averages, medians over 30 seeds of 10,000 sets each, were 290.63 and 1367.39.

## The F distribution under the null hypothesis

The test statistic is the ratio on the formula sheet,

$$F = \frac{s_B^2}{s_W^2}.$$

To use it, its distribution when $H_0$ is true has to be known. For normal populations with a common variance, three facts give it.

**1. $SSW/\sigma^2$ is chi-squared with $n - k$ degrees of freedom.** For a normal sample, $(n_i - 1)S_i^2/\sigma^2$ is chi-squared with $n_i - 1$ degrees of freedom, and independent chi-squared variables add; [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] defines the chi-squared distribution and states both facts. The groups are independent, so $SSW/\sigma^2 = \sum_i (n_i - 1)S_i^2/\sigma^2$ has $\sum_i (n_i - 1) = n - k$ degrees of freedom. This holds whether or not $H_0$ is true.

**2. Under $H_0$, $SSB/\sigma^2$ is chi-squared with $k - 1$ degrees of freedom.** When all means equal a common $\mu$, each $\bar{X}_i$ is normal with mean $\mu$ and variance $\sigma^2/n_i$, so the standardized means

$$Z_i = \frac{\sqrt{n_i}\,(\bar{X}_i - \mu)}{\sigma}, \qquad i = 1, \ldots, k,$$

are independent standard normal variables. Let $u$ be the unit vector $(\sqrt{n_1}, \ldots, \sqrt{n_k})/\sqrt{n}$. The grand mean satisfies $\bar{X} - \mu = \sum_i n_i(\bar{X}_i - \mu)/n = (\sigma/\sqrt{n})\,(u \cdot Z)$, and the shortcut $\sum_i n_i(a_i - \bar{a})^2 = \sum_i n_i a_i^2 - n\bar{a}^2$, applied to $a_i = \bar{X}_i - \mu$, gives

$$\frac{SSB}{\sigma^2} = \frac{\sum_i n_i(\bar{X}_i - \mu)^2 - n(\bar{X} - \mu)^2}{\sigma^2} = \sum_{i=1}^{k} Z_i^2 - (u \cdot Z)^2.$$

This is the squared length of $Z$ minus the squared length of its component along $u$, that is, the squared length of the part of $Z$ perpendicular to $u$. Rotate the coordinates so that $u$ becomes the first axis: if $Q$ is an orthogonal matrix whose first row is $u$, then $W = QZ$ has covariance matrix $QQ^{\mathsf{T}} = I$, so its components are again independent standard normal variables, $W_1 = u \cdot Z$, and $\lVert W\rVert^2 = \lVert Z\rVert^2$. Hence $SSB/\sigma^2 = W_2^2 + \cdots + W_k^2$, a sum of $k - 1$ independent squared standard normals: chi-squared with $k - 1$ degrees of freedom. One degree of freedom is lost to the grand mean, just as one is lost to the sample mean in an ordinary sample variance.

**3. $SSB$ and $SSW$ are independent.** $SSB$ is a function of the group means only, and $SSW$ of the group variances only. Within a normal sample the mean and the variance are independent (the third fact in [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]]), and the groups are independent of each other, so the collection of means is independent of the collection of variances.

A random variable of the form $(U/d_1)/(V/d_2)$, with $U$ and $V$ independent chi-squared variables on $d_1$ and $d_2$ degrees of freedom, has by definition the **$F$ distribution** with $d_1$ and $d_2$ degrees of freedom. Dividing the two chi-squared variables by their degrees of freedom,

$$F = \frac{\dfrac{SSB/\sigma^2}{k - 1}}{\dfrac{SSW/\sigma^2}{n - k}} = \frac{s_B^2}{s_W^2},$$

the unknown $\sigma^2$ cancels, and under $H_0$ the statistic has the $F$ distribution with $k - 1$ and $n - k$ degrees of freedom, written $F_{k-1,\,n-k}$ on the formula sheet. Large values are evidence against $H_0$, since a false null hypothesis inflates only the numerator, so the test is one-sided in $F$ even though the alternative allows the means to differ in any direction: the test at level $\alpha$ rejects when $F > F_{k-1,\,n-k,\,1-\alpha}$, the point with probability $1 - \alpha$ below it (the formula sheet calls it $F^*$), and the $p$-value is $P(F_{k-1,\,n-k} \ge F)$. When $H_0$ is false the ratio has a noncentral $F$ distribution, whose noncentrality $\sum_i n_i(\mu_i - \bar{\mu})^2/\sigma^2$ is the same quantity that appeared in $E[s_B^2]$; the larger it is, the more power the test has.

Fisher's *Statistical Methods for Research Workers* (1925) presented the analysis of variance as a general method. In it (§41) he reduced all of its tests to "the single problem of testing whether one estimate of variance derived from $n_1$ degrees of freedom is significantly greater than a second such estimate derived from $n_2$ degrees of freedom", and tabulated $z$, half the natural logarithm of the ratio of the two estimates; modern tables and software give the ratio itself.

{{figure: f-null-distribution.svg | The distribution of F for four groups of 10 when all population means are equal: 10,000 simulated values (bars) against the F density with 3 and 36 degrees of freedom (curve). Only 5% of the distribution lies beyond 2.87. The worked example's F of 5.72 is far out in the tail.}}

The simulation behind the figure checks the derivation: for four normal samples of 10 with equal means, the upper 5% point of the simulated $F$ was 2.8516 (median over 30 seeds; interquartile range 2.8397 to 2.8786), against $F_{3,\,36,\,0.95} = 2.8663$, and the test rejected in 4.93% of samples.

## A worked example: blood pressure by age

The National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018 measured the blood pressure of 5,247 adults, each person's value being the mean of up to three systolic readings. As in the other articles of this course, these adults are treated as a population to sample from. Divided into four age groups, they look like this:

| Age group (NHANES 2017–2018 adults) | Size | Mean (mm Hg) | Standard deviation (mm Hg) |
|---|---|---|---|
| 18–29 | 986 | 113.18 | 11.32 |
| 30–44 | 1,132 | 118.75 | 15.36 |
| 45–59 | 1,206 | 127.56 | 18.91 |
| 60 and over | 1,923 | 136.85 | 21.02 |

The survey records ages of 80 and over as 80, so the oldest group is open-ended. Mean blood pressure rises by about 24 mm Hg from the youngest group to the oldest, and the spread nearly doubles: the oldest group's standard deviation is 1.86 times the youngest's, a variance ratio of 3.45. That second fact matters below.

{{figure: age-group-populations.svg | Systolic blood pressure of the NHANES adults in four age groups. Boxes span the middle half of each group, whiskers run from the 5th to the 95th percentile, the vertical line is the median and the diamond the mean. The centers rise with age, and so does the spread: the groups do not share a variance.}}

The script drew 10 adults at random from each age group (seed 1):

| Age group | $n_i$ | $\bar{x}_i$ | $s_i$ | $s_i^2$ |
|---|---|---|---|---|
| 18–29 | 10 | 108.267 | 8.387 | 70.34 |
| 30–44 | 10 | 111.567 | 14.234 | 202.62 |
| 45–59 | 10 | 115.233 | 11.257 | 126.72 |
| 60 and over | 10 | 130.333 | 16.282 | 265.11 |

{{figure: worked-sample.svg | The worked sample: 10 adults from each age group (dots), each group's mean (bars) and the grand mean (dashed line). The between-groups sum of squares adds up the squared lengths of the arrows, each counted once per member of the group; the within-groups sum adds up the squared distances of the dots from their own group's bar.}}

**Step 1, the grand mean.** With equal group sizes it is the plain average of the group means: $\bar{x} = (108.267 + 111.567 + 115.233 + 130.333)/4 = 116.350$ mm Hg.

**Step 2, the between-groups sum of squares.** Each group contributes $n_i(\bar{x}_i - \bar{x})^2$: $10(108.267 - 116.350)^2 = 653.40$, then 228.80, 12.47 and 1955.34. Their sum is $SSB = 2850.01$, and most of it comes from the oldest group, whose mean is 14 mm Hg above the grand mean.

**Step 3, the within-groups sum of squares.** Each group contributes $(n_i - 1)s_i^2$: $9 \times 70.34 = 633.07$, then 1823.57, 1140.46 and 2386.00, for $SSW = 5983.09$ (the parts are rounded). Computing $SST$ directly from the 40 observations gives 8833.10, which is $SSB + SSW$, as the partition requires.

**Step 4, the two variance estimates.**

$$s_B^2 = \frac{2850.01}{4 - 1} = 950.00, \qquad s_W^2 = \frac{5983.09}{40 - 4} = 166.20.$$

With equal group sizes, $s_W^2$ is the plain average of the four sample variances. Its square root, $s_W = 12.89$ mm Hg, is the estimated common standard deviation.

**Step 5, the test.**

$$F = \frac{950.00}{166.20} = 5.716$$

on 3 and 36 degrees of freedom. The critical value at $\alpha = 0.05$ is $F_{3,\,36,\,0.95} = 2.8663$, and at $\alpha = 0.01$ it is 4.3771, so $H_0$ is rejected at both levels; the $p$-value is $P(F_{3,36} \ge 5.716) = 0.0026$.

The results are usually set out in an **ANOVA table**, in the layout of the NIST handbook (§7.4.3.3):

| Source | Sum of squares | df | Mean square | $F$ | $p$ |
|---|---|---|---|---|---|
| Between groups | 2850.01 | 3 | $s_B^2 = 950.00$ | 5.716 | 0.0026 |
| Within groups | 5983.09 | 36 | $s_W^2 = 166.20$ | | |
| Total | 8833.10 | 39 | | | |

The data are strong evidence that mean blood pressure is not the same in all four age groups, which is true of the populations. The test does not say which groups differ. The sample means suggest that the oldest group stands apart and that the three younger ones are close together, but in the population the 30–44 and 45–59 groups differ by 8.8 mm Hg; [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]] takes these samples and asks which pairwise differences they can establish.

A useful companion to the test is the share of the total variation that lies between groups,

$$\eta^2 = \frac{SSB}{SST} = \frac{2850.01}{8833.10} = 0.3227.$$

Age group accounts for about a third of the variation in these 40 blood pressures. Unlike $F$ and its $p$-value, $\eta^2$ does not grow with the sample size for a fixed pattern of means, so it describes the size of the effect, not the strength of the evidence; in the four populations, whose means differ by less relative to their spread than this sample's do, the between-groups share of the total sum of squares is 0.2119.

## Two groups: F is t squared

With $k = 2$ the analysis of variance and the pooled two-sample $t$-test are the same test. Write $d = \bar{x}_1 - \bar{x}_2$. The grand mean is $\bar{x} = (n_1\bar{x}_1 + n_2\bar{x}_2)/n$, so $\bar{x}_1 - \bar{x} = n_2 d/n$ and $\bar{x}_2 - \bar{x} = -n_1 d/n$. Then

$$SSB = n_1\left(\frac{n_2 d}{n}\right)^2 + n_2\left(\frac{n_1 d}{n}\right)^2 = \frac{n_1 n_2 (n_2 + n_1)}{n^2}\,d^2 = \frac{n_1 n_2}{n}\,d^2 = \frac{d^2}{1/n_1 + 1/n_2},$$

and with $k - 1 = 1$, $s_B^2 = SSB$. The within-groups variance for two groups is exactly the pooled variance, $s_W^2 = s_p^2$, on $n - 2 = n_1 + n_2 - 2$ degrees of freedom. So

$$F = \frac{s_B^2}{s_W^2} = \frac{d^2}{s_p^2\,(1/n_1 + 1/n_2)} = t^2,$$

the square of the pooled $t$ statistic. The distributions match too: if $T$ has a $t$ distribution with $\nu$ degrees of freedom, $T = Z/\sqrt{V/\nu}$ with $Z$ standard normal and $V$ chi-squared, so $T^2 = (Z^2/1)/(V/\nu)$, and $Z^2$ is chi-squared with 1 degree of freedom: $T^2$ has the $F_{1,\,\nu}$ distribution. Since $P(T^2 > c^2) = P(|T| > c)$, the $F$ test's $p$-value equals the two-sided $t$-test's, and $F_{1,\,\nu,\,1-\alpha} = t_{\nu,\,1-\alpha/2}^2$. Fisher (1925, §41) noted this equivalence: with only two classes, his test "would have been equivalent to testing the significance of $t$", and his table of $z$ for one degree of freedom in the numerator is just a transformed table of $t$.

For the 20 men and 20 women of [[two-sample-t-test|the two-sample $t$-test article]] (the same sample, seed 1), the analysis of variance gives $s_W^2 = 376.06 = s_p^2$, $s_B^2 = SSB = 170.844$, and $F = 0.4543$ on 1 and 38 degrees of freedom; the pooled test there gave $t = 0.6740$, and $0.6740^2 = 0.4543$. Both $p$-values are 0.5044, and the critical values agree: $F_{1,\,38,\,0.95} = 4.0982 = 2.0244^2$.

One consequence: the one-way analysis of variance is an extension of the pooled two-sample $t$-test, and it inherits that test's assumption of equal variances, with the same consequences when the assumption fails. A one-sided comparison of two groups ($H_A: \mu_1 > \mu_2$) has no counterpart in $F$, which squares away the sign; for that, the $t$-test is used.

## Assumptions

The derivation of the $F$ distribution used three assumptions: independent observations, normal populations, and a common variance. They do not matter equally.

**Independence** is the most important and the one no formula repairs. Within each group the observations must be independent, and the groups must be independent of each other. A common violation is a design in which the same subjects are measured under every condition, for example blood pressure measured on the same patients under three drugs: the measurements on one patient are correlated, the groups are not independent, and the one-way analysis overstates the variation that the comparison has to overcome. Such data call for a repeated-measures analysis, the many-condition counterpart of the [[paired-samples-t-test|paired $t$-test]], which is outside this article.

**Normality** matters less, especially with equal group sizes of moderate size, for the same reason as for the $t$-test: the statistic depends on the data through group means, which are close to normal by [[central-limit-theorem|the central limit theorem]]; [[two-sample-t-test|the two-sample $t$-test article]] shows how much more robust tests on means are than tests on variances. The simulations below agree: for the classical test, drawing from the actual NHANES age groups, which are right-skewed (skewness 0.75 to 1.10), gave the same error rates as drawing from normal populations with the same standard deviations. For strongly skewed data or outliers, the [[kruskal-wallis-test|Kruskal–Wallis test]] compares the groups by ranks.

**Equal variances** matter a great deal when the group sizes differ. The reason is visible in the expected mean squares. If the population variances $\sigma_i^2$ differ, the same algebra as above gives, under $H_0$,

$$E[SSW] = \sum_i (n_i - 1)\sigma_i^2, \qquad E[SSB] = \sum_i \left(1 - \frac{n_i}{n}\right)\sigma_i^2.$$

The two weightings of the group variances differ. With equal group sizes they agree (both are proportional to the plain average of the $\sigma_i^2$), so $s_B^2$ and $s_W^2$ still estimate the same quantity under $H_0$. With unequal sizes, $s_W^2$ gives the large groups the most weight while $s_B^2$ gives them the least. When the large groups have the small variances, $s_W^2$ is too small relative to $s_B^2$ and the test rejects too often; when the large groups have the large variances, the reverse.

The script measured the Type I error rate at $\alpha = 0.05$ for four populations with equal means and standard deviations equal to the NHANES age groups' (11.32, 15.36, 18.91 and 21.02 mm Hg), in three designs: equal groups of 10; group sizes 20, 15, 10 and 5, so that the largest group has the smallest spread; and sizes 5, 10, 15 and 20, the reverse. Each entry is the median over 30 seeds of 10,000 samples; the last column is the ratio $E[s_B^2]/E[s_W^2]$ under $H_0$, which is 1 when the test is fair.

| Group sizes (SDs increasing) | Classical $F$ | Welch's ANOVA | $E[s_B^2] / E[s_W^2]$ |
|---|---|---|---|
| 10, 10, 10, 10 | 0.056 | 0.051 | 1.000 |
| 20, 15, 10, 5 | 0.117 | 0.058 | 1.324 |
| 5, 10, 15, 20 | 0.027 | 0.053 | 0.783 |
| 20, 15, 10, 5, with equal SDs | 0.050 | 0.056 | 1.000 |

Sampling from the actual NHANES age groups, shifted to a common mean so that $H_0$ holds but their skewness and unequal spreads remain, gave nearly the same rates for the classical test (0.056, 0.116 and 0.026) and 0.052, 0.067 and 0.051 for Welch's.

The pattern is the one the [[two-sample-t-test|two-sample $t$-test]] showed. With equal group sizes the classical test is close to its nominal level even with a variance ratio of 3.45. With unequal sizes it fails in the direction the expected mean squares predict, rejecting a true null hypothesis more than twice as often as it should when the small groups are the variable ones. Unequal group sizes on their own do no harm (the last row): it is the combination with unequal variances that does. The common rule of thumb that the analysis needs caution when the largest group is more than twice the smallest can be stated more precisely: unequal sizes matter only in combination with unequal variances, and then even modest imbalance changes the error rate.

Testing the variances first is not a good way to decide. The **Levene test** (NIST handbook §1.3.5.10) is itself a one-way analysis of variance, applied to each observation's absolute deviation from its group's median (the median version, due to Brown and Forsythe, is the one NIST recommends for its robustness). On the worked sample, the mean absolute deviations were 6.133, 10.967, 7.500 and 13.800 mm Hg, and the test gave $W = 2.031$ on 3 and 36 degrees of freedom, $p = 0.127$: it did not detect a variance ratio of 3.45 between the populations. **Bartlett's test**, the classical alternative, is sensitive to non-normality, so that with non-normal data it "may simply be testing for non-normality" (NIST handbook §1.3.5.7). The case against a preliminary test of variances, made in [[two-sample-t-test|the two-sample $t$-test article]] for two groups, applies unchanged: the better course is a test that does not need the assumption.

## Welch's analysis of variance

Welch (1951) extended his unequal-variance $t$-test to $k$ groups. The statistic weights each group by the precision of its mean, $w_i = n_i/s_i^2$, the reciprocal of the estimated variance of $\bar{x}_i$. With $W = \sum_i w_i$ and the precision-weighted mean $\tilde{x} = \sum_i w_i\bar{x}_i / W$,

$$F_W = \frac{\dfrac{1}{k - 1}\displaystyle\sum_i w_i(\bar{x}_i - \tilde{x})^2}{1 + \dfrac{2(k - 2)}{k^2 - 1}\,\Lambda}, \qquad \Lambda = \sum_i \frac{(1 - w_i/W)^2}{n_i - 1},$$

referred to an $F$ distribution with $k - 1$ and

$$\nu_2 = \frac{k^2 - 1}{3\Lambda}$$

degrees of freedom. The numerator compares each group mean with the weighted mean in units of its own standard error, so a noisy group cannot dominate the comparison as it can in $s_W^2$. The denominator and $\nu_2$ come from an approximation of the same kind as the [[two-sample-t-test|Satterthwaite degrees of freedom]], and $\Lambda$ plays the same role: it is small when every group has many observations and grows when the comparison leans on a small, imprecise group. scipy's `f_oneway` with `equal_var=False` computes this statistic, and the script's implementation agrees with it to the printed digits.

**Two groups.** With $k = 2$ the correction term vanishes ($k - 2 = 0$), and the statistic reduces to Welch's $t$-test. Write $v_i = s_i^2/n_i = 1/w_i$. Then $1 - w_1/W = w_2/W = v_1/(v_1 + v_2)$, and likewise for group 2, so

$$\Lambda = \frac{v_1^2/(n_1 - 1) + v_2^2/(n_2 - 1)}{(v_1 + v_2)^2}, \qquad \nu_2 = \frac{1}{\Lambda} = \frac{(v_1 + v_2)^2}{v_1^2/(n_1 - 1) + v_2^2/(n_2 - 1)},$$

the Welch–Satterthwaite degrees of freedom. The numerator is $\sum_i w_i(\bar{x}_i - \tilde{x})^2 = \dfrac{w_1 w_2}{w_1 + w_2}\,d^2 = \dfrac{d^2}{v_1 + v_2}$, the square of Welch's $t$. For the 10 older and 30 younger adults of the two-sample article, Welch's ANOVA gives $F_W = 11.4332$ on 1 and 10.1881 degrees of freedom, and Welch's $t$ there was 3.3813 on 10.1881 degrees of freedom: $3.3813^2 = 11.4332$, and both $p$-values are 0.0068.

**The worked example.** For the four age groups the weights are $w_i = 10/s_i^2$: 0.14217, 0.04935, 0.07892 and 0.03772, summing to $W = 0.30815$. The youngest group, the least variable, gets nearly four times the weight of the oldest. The weighted mean is $\tilde{x} = 113.280$ mm Hg, below the grand mean of 116.350 because the precise groups are the younger ones. The numerator is 4.996; the terms of $\Lambda$ are 0.03224, 0.07837, 0.06149 and 0.08557, so $\Lambda = 0.25767$, the denominator is $1 + (4/15)(0.25767) = 1.06871$, and

$$F_W = \frac{4.996}{1.06871} = 4.675 \quad \text{on 3 and } \nu_2 = \frac{15}{3 \times 0.25767} = 19.40 \text{ degrees of freedom},$$

$p = 0.0128$. The conclusion is the same as the classical test's at the 0.05 level, with a larger $p$-value (0.0128 against 0.0026). Part of the difference is the statistic: the oldest group, whose mean stands farthest from the others, is also the most variable and gets the least weight. The rest is the degrees of freedom: referred to 36 instead of 19.40, the same $F_W$ would give $p = 0.0074$.

**Its level and its cost.** In the simulations above, Welch's ANOVA stayed within 0.008 of the 0.05 level except with the skewed NHANES populations and the most variable group the smallest (5), where it reached 0.067. With equal variances it gives up a little power. For four normal groups with a common standard deviation and means 0, 0.3, 0.6 and 0.9 standard deviations apart, the classical test rejected in 36.3% of samples of 10 per group and Welch's in 33.6%; with 5 per group, 17.5% against 15.1%. As for two groups, the choice is between a small, predictable loss of power and an error rate that depends on unknown variances. With equal group sizes the classical test is nearly safe; with unequal sizes and any reason to expect unequal spreads, Welch's version is the better default.

## ANOVA as regression

The one-way analysis of variance is a special case of linear regression. Code the age group with three indicator variables, one each for 30–44, 45–59 and 60 and over, with 18–29 as the baseline, and fit a [[multiple-linear-regression|multiple linear regression]] of blood pressure on them, as described there for categorical inputs. For the worked sample the fitted intercept is 108.267, the mean of the baseline group, and the three coefficients are 3.300, 6.967 and 22.067, the differences between each group's mean and the baseline's. The fitted value for every person is their group's mean, so the residual sum of squares is $SSW$ and the residual mean square is $s_W^2 = 166.20$; the regression's $R^2$ is 0.3227, which is $\eta^2$; and the regression's overall $F$ statistic, $(R^2/3)/((1 - R^2)/36) = 5.716$, is the ANOVA $F$. The null hypothesis that all four means are equal is the hypothesis that all three indicator coefficients are zero.

The regression view explains why the analysis of variance extends so readily: other factors, numerical covariates and interactions enter as more columns of the same design matrix, and the $F$ test compares the fit with and without them.

## More than one factor

The groups here are defined by one factor, age. Often observations are classified in two ways at once: by age group and by sex, or by drug and by dose. Fisher (1925, §42) described this case: each observation "belongs to one class of type A and to a different class of type B", the variance can be found separately between classes of each type, and what remains may include "an interaction of causes, so that a change in class of type A does not have the same effect in all B classes". A **two-way analysis of variance** splits the total sum of squares into a part for each factor, a part for their interaction and a within-cells part, and tests each against the within-cells mean square with its own $F$ ratio. An **interaction** means that the effect of one factor depends on the level of the other: for example, if the gap in blood pressure between men and women were different at different ages. When the interaction is present, the effect of either factor alone is an average over levels of the other that may describe no actual group.

In regression terms, a two-way analysis with interaction is a regression on the indicators for both factors and their products, the [[multiple-linear-regression|interaction terms]] of multiple regression. With the same number of observations in every cell, the sums of squares for the two factors and the interaction add up to the between-cells sum of squares exactly, as in the one-way partition. With unequal cell sizes they no longer separate uniquely, and the analysis is best done as a comparison of regression models.

## Summary

| | Classical one-way ANOVA | Welch's ANOVA |
|---|---|---|
| Hypotheses | $H_0: \mu_1 = \cdots = \mu_k$; $H_A$: at least one pair differs | Same |
| Statistic | $F = s_B^2/s_W^2$ | $F_W$, means weighted by $n_i/s_i^2$ |
| Null distribution | $F_{k-1,\,n-k}$, exact for normal populations with equal variances | Approximately $F_{k-1,\,\nu_2}$ |
| Two groups | Pooled $t$ squared | Welch's $t$ squared |
| When variances differ | Fine with equal $n_i$; wrong error rates with unequal $n_i$ | Holds its level, slightly liberal with very small groups |

## In Python

```python
import numpy as np
from scipy import stats

# the worked sample: 10 adults from each NHANES age group (mm Hg)
g1 = [114.7, 110.7, 110.0, 114.0, 118.7, 114.0, 96.7, 100.0, 110.0, 94.0]       # 18-29
g2 = [116.0, 116.7, 131.3, 110.7, 112.7, 88.7, 96.0, 121.3, 95.0, 127.3]        # 30-44
g3 = [108.0, 112.7, 137.0, 103.3, 116.7, 114.0, 108.7, 112.7, 106.0, 133.3]     # 45-59
g4 = [144.7, 156.0, 108.7, 134.0, 110.0, 122.7, 144.0, 126.0, 142.0, 115.3]     # 60+

print(stats.f_oneway(g1, g2, g3, g4))                   # F = 5.719, p = 0.0026
print(stats.f_oneway(g1, g2, g3, g4, equal_var=False))  # Welch: F = 4.672, p = 0.0128
print(stats.levene(g1, g2, g3, g4, center='median'))    # W = 2.028, p = 0.127
```

The values are rounded to 0.1 mm Hg, so the statistics differ slightly from the article's, which use the unrounded means of each person's readings ($F = 5.716$, $F_W = 4.675$, $W = 2.031$). The `equal_var` argument of `f_oneway` was added in scipy 1.16.0. In R, `oneway.test` performs Welch's analysis by default (its documentation describes it as generalizing "the commonly known 2-sample Welch test to the case of arbitrarily many samples"), and its argument `var.equal = TRUE` gives the classical $F$ test. Every number in this article is computed by `tools/experiments/applied-statistics/one-way-anova.py` in the site's repository, which implements the $F$ distribution directly and was checked against scipy 1.17.1.

## References

- Fisher, R. A. (1925). *Statistical Methods for Research Workers*. Oliver and Boyd. Chapter VII, §§41–42. Online edition: Classics in the History of Psychology, York University. https://psychclassics.yorku.ca/Fisher/Methods/
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographic Variables and Sample Weights (DEMO_J) and Blood Pressure (BPX_J) data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §1.3.5.7 (Bartlett's test), §1.3.5.10 (Levene test for equality of variances), §7.4.3.1 (One-way ANOVA overview), §7.4.3.2 (The one-way ANOVA model and assumptions) and §7.4.3.3 (The ANOVA table and tests of hypotheses about means). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- R Core Team. `oneway.test`: Test for Equal Means in a One-Way Layout. Documentation for package stats, R. https://stat.ethz.ch/R-manual/R-devel/library/stats/html/oneway.test.html
- SciPy. `scipy.stats.f_oneway`. SciPy reference documentation. https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.f_oneway.html
- Welch, B. L. (1951). On the comparison of several mean values: an alternative approach. *Biometrika*, 38(3–4), 330–336.
