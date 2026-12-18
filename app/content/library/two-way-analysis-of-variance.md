---
title: Two-Way Analysis of Variance
summary: The analysis of variance as a regression on indicator variables, and its extension to two factors and their interaction. The two-way model and its assumptions; the partition of the total sum of squares of a layout with equal cell sizes, proved; the three F tests proved from projections of a normal vector, with their expected mean squares; an example on NHANES blood pressures by age group and sex computed term by term; the interaction the sample missed and the power the test had to find it; the error rates when the assumptions fail. Worked problems on a 2 x 2 layout by hand, additivity, the one-way analysis compared and a sample size for the interaction.
tags: statistics, biostatistics, hypothesis testing, analysis of variance, two-way ANOVA, interaction, indicator variables, regression, sums of squares, NHANES
parent: analysis-of-variance
---

With $r$ observations in each of the $ab$ cells of a two-factor layout, the total sum of squares splits exactly into parts for each factor, their interaction and within cells. The parts are perpendicular projections of the data, so for normal errors with a common variance each $F$ ratio has the $F$ distribution under its own null hypothesis, whatever the other effects. On 5 NHANES adults per age-by-sex cell, age group is significant ($F = 7.827$, $p = 0.0005$); sex ($p = 0.284$) and the interaction are not, though the population has an interaction that this design detects with probability 0.11. With equal cells, error rates stayed within one percentage point of 0.05 when cell variances differed fivefold; unequal cells break the partition.

[[one-way-anova|One-Way Analysis of Variance]] compared the systolic blood pressures of four age groups in the NHANES survey of 2017 to 2018. Each of those adults is also a man or a woman, so the same blood pressures can be classified two ways at once. Does the gap between men and women depend on the age group? In a sample of 5 men and 5 women from each age group, the test built in this article finds no evidence that it does: the interaction of age group and sex has $F = 0.429$ on 3 and 32 degrees of freedom, $p = 0.733$.

A **two-way analysis of variance** asks three questions of such data: whether the first factor matters, whether the second does, and whether the effect of one depends on the level of the other. It answers each with its own $F$ ratio, as the one-way analysis answers its single question.

First we show that the one-way analysis of variance is a regression on indicator variables, which is the view that extends to several factors. Then we write down the two-way model and its assumptions, and prove the partition of the sum of squares for equal cell sizes. We prove that each of the three ratios has an $F$ distribution when its null hypothesis holds. Next we work the example on age group and sex term by term, and ask what its non-significant interaction means, given that the NHANES population has one. Then we check the assumptions by simulation. Four worked problems close the article. The article assumes [[one-way-anova|One-Way Analysis of Variance]]: its notation, its worked sample of 10 adults from each of four age groups, the sums of squares $SSB$, $SSW$ and $SST$, the share $\eta^2 = SSB/SST$, and the theorem on the $F$ distribution.

## ANOVA as regression

The method grows beyond one factor through another view of the same analysis: the one-way analysis of variance is a special case of linear regression.

Code the age group with three indicator variables, one each for 30–44, 45–59 and 60 and over, with 18–29 as the baseline. Then fit a [[multiple-linear-regression|multiple linear regression]] of blood pressure on them, as described there for categorical inputs. For the worked sample of [[one-way-anova|One-Way Analysis of Variance]] the fitted intercept is 108.267, the mean of the baseline group. The three coefficients are 3.300, 6.967 and 22.067, the differences between each group's mean and the baseline's. Every quantity of the analysis of variance reappears:

- the fitted value for every person is their group's mean, so the residual sum of squares is $SSW$ and the residual mean square is $s_W^2 = 166.20$. The reason: with an intercept and one indicator for each other group, the model can assign any four values $m_1, \ldots, m_4$ to the four groups. Least squares minimizes $\sum_i\sum_j (x_{ij} - m_i)^2$, and each inner sum is smallest at $m_i = \bar{x}_i$, because the mean minimizes the sum of squared deviations ([[measures-of-center-and-spread|Measures of Center and Spread]]);
- the regression's $R^2$, one minus the residual share of the total sum of squares, is $1 - SSW/SST = SSB/SST = 0.3227$, which is $\eta^2$;
- the regression's overall $F$ statistic is the ANOVA $F$. Dividing the numerator and denominator of $F$ by $SST$,
$$F = \frac{SSB/3}{SSW/36} = \frac{R^2/3}{(1 - R^2)/36} = 5.716.$$

The null hypothesis that all four means are equal is the hypothesis that all three indicator coefficients are zero.

The regression view explains why the analysis of variance extends so readily. Other factors, numerical covariates and interactions enter as more columns of the same design matrix, and the $F$ test compares the fit with and without them.

## More than one factor

The groups of the one-way analysis are defined by one factor, age. Often observations are classified in two ways at once: by age group and by sex, or by drug and by dose. Fisher (1925, §42) described this case: each observation "belongs to one class of type A and to a different class of type B", the variance can be found separately between classes of each type, and what remains may include "an interaction of causes, so that a change in class of type A does not have the same effect in all B classes". When the experimenter sets the factors, as in Fisher's field trials, [[factorial-and-block-designs|Blocking and Factorial Designs]] analyzes factorial and blocked experiments from the randomization itself rather than from a normal model.

A **two-way analysis of variance** splits the total sum of squares into four parts: one for each factor, one for their interaction and a within-cells part. It tests each of the first three against the within-cells mean square with its own $F$ ratio. An **interaction** means that the effect of one factor depends on the level of the other: for example, the gap in blood pressure between men and women might be different at different ages. When the interaction is present, the effect of either factor alone is an average over levels of the other, and that average may describe no actual group.

## The two-way model and its assumptions

Before any sum of squares, the three questions need a precise form. They are questions about population means, so they need a model for the observations.

**The model.** Let factor A have $a$ levels and factor B have $b$, and let each of the $ab$ cells hold $r$ observations $x_{ijl}$, for $l = 1, \ldots, r$. The **cell-means model** says that

$$x_{ijl} = \mu_{ij} + \varepsilon_{ijl},$$

where $\mu_{ij}$ is the population mean of cell $(i, j)$ and the errors $\varepsilon_{ijl}$ are independent normal variables with mean 0 and a common variance $\sigma^2$. Three assumptions are packed into that sentence:

- the observations are independent, within cells and between them;
- each cell's population is normal;
- every cell has the same variance $\sigma^2$.

They are the assumptions of the one-way analysis, applied to the $ab$ cells as groups.

**Effects.** The model says nothing yet about rows and columns. To ask about them, split each cell mean into four parts. Write $\bar\mu_{i\cdot}$ for the plain average of the cell means in row $i$, $\bar\mu_{\cdot j}$ for the average in column $j$, and $\mu$ for the average of all $ab$ cell means. Define

$$\alpha_i = \bar\mu_{i\cdot} - \mu, \qquad \beta_j = \bar\mu_{\cdot j} - \mu, \qquad \gamma_{ij} = \mu_{ij} - \bar\mu_{i\cdot} - \bar\mu_{\cdot j} + \mu.$$

Then $\mu_{ij} = \mu + \alpha_i + \beta_j + \gamma_{ij}$ exactly, because the right side adds back what the definitions subtract. The $\alpha_i$ are the **main effects** of A, the $\beta_j$ those of B and the $\gamma_{ij}$ the **interaction effects**. They satisfy $\sum_i \alpha_i = 0$ and $\sum_j \beta_j = 0$, since a set of averages deviates from its own average by amounts that sum to zero. For the same reason $\sum_j \gamma_{ij} = \bar\mu_{i\cdot}b - \bar\mu_{i\cdot}b - \mu b + \mu b = 0$ in every row, and $\sum_i \gamma_{ij} = 0$ in every column.

**The three hypotheses.** In these terms the three questions are:

- $H_A$: every $\alpha_i = 0$. The rows have equal means, averaged with equal weight over the columns.
- $H_B$: every $\beta_j = 0$, the same statement for the columns.
- $H_{AB}$: every $\gamma_{ij} = 0$. Then $\mu_{ij} = \mu + \alpha_i + \beta_j$, and the cell means are **additive**: the difference between two rows is $\alpha_i - \alpha_{i'}$ in every column.

Each hypothesis can hold while the others fail. For instance, $H_A$ can hold with a strong interaction, if the row differences in one column cancel those in another. That is why $H_A$ should be read as a statement about averages over B, and why an interaction, when present, comes first in interpreting the table.

**Example (the NHANES cells).** The 5,247 adults of the course pages split into eight cells by age group and sex, from 480 men aged 18 to 29 to 980 men aged 60 and over. Their mean systolic pressures, in mm Hg, are:

| Age group | Men | Women | Men minus women |
|---|---|---|---|
| 18–29 | 117.26 | 109.31 | 7.95 |
| 30–44 | 123.18 | 115.02 | 8.16 |
| 45–59 | 126.88 | 128.17 | −1.29 |
| 60 and over | 134.93 | 138.85 | −3.92 |

The plain average of the eight means is $\mu = 124.20$. The age effects are $-10.92$, $-5.10$, 3.33 and 12.69, and the sex effects are $\beta_1 = 1.36$ for men and $\beta_2 = -1.36$ for women. The interaction effects for men are 2.61, 2.72, $-2.01$ and $-3.32$, and those for women are their negatives, since each row of $\gamma$ sums to zero. So this population has an interaction: men's pressures exceed women's by about 8 mm Hg below age 45, and fall below them after. The gap averaged over the four age groups is $\beta_1 - \beta_2 = 2.73$ (from the unrounded effects), a number that describes none of the four groups well. Whether a sample of 40 can detect this interaction is taken up after the example.

The averages here are plain averages of the cell means, not averages over people. The NHANES cells differ in size, so the mean of all men, weighted by the cell sizes, is not $\mu + \beta_1$. In a balanced sample, with the same $r$ in every cell, the sample's marginal means are plain averages of its cell means, and they estimate exactly these effects.

## The partition of the sum of squares

The sample counterparts of the four parts of $\mu_{ij}$ split the data the same way.

**The partition for equal cell sizes.** Write $\bar{x}_{ij}$ for a cell mean, $\bar{x}_{i\cdot}$ for the mean of all $br$ observations at level $i$ of A, $\bar{x}_{\cdot j}$ for the mean of all $ar$ observations at level $j$ of B, and $\bar{x}$ for the grand mean. Each deviation from the grand mean is a sum of four parts,

$$x_{ijl} - \bar{x} = (\bar{x}_{i\cdot} - \bar{x}) + (\bar{x}_{\cdot j} - \bar{x}) + (\bar{x}_{ij} - \bar{x}_{i\cdot} - \bar{x}_{\cdot j} + \bar{x}) + (x_{ijl} - \bar{x}_{ij}),$$

and squaring and summing over all observations gives

$$SST = \underbrace{br\sum_i(\bar{x}_{i\cdot} - \bar{x})^2}_{SS_A} + \underbrace{ar\sum_j(\bar{x}_{\cdot j} - \bar{x})^2}_{SS_B} + \underbrace{r\sum_i\sum_j(\bar{x}_{ij} - \bar{x}_{i\cdot} - \bar{x}_{\cdot j} + \bar{x})^2}_{SS_{AB}} + \underbrace{\sum_i\sum_j\sum_l(x_{ijl} - \bar{x}_{ij})^2}_{SS_E},$$

because all six cross terms vanish. Write $A_i$, $B_j$, $C_{ij}$ and $E_{ijl}$ for the four parts in the order above. With equal cell sizes, $\bar{x}_{i\cdot}$ is the plain average of the cell means in row $i$, $\bar{x}_{\cdot j}$ of those in column $j$, and $\bar{x}$ of all the row means or all the column means. So:

- $\sum_l E_{ijl} = 0$ in every cell, since deviations from a cell's own mean sum to zero. The other three parts are constant within a cell, so their cross terms with $E$ vanish.
- $\sum_j C_{ij} = b\bar{x}_{i\cdot} - b\bar{x}_{i\cdot} - b\bar{x} + b\bar{x} = 0$ for every $i$, and $\sum_i C_{ij} = a\bar{x}_{\cdot j} - a\bar{x} - a\bar{x}_{\cdot j} + a\bar{x} = 0$ for every $j$. Since $A_i$ does not depend on $j$ and $B_j$ does not depend on $i$, the cross terms of $C$ with $A$ and with $B$ vanish.
- $\sum_i A_i = 0$, so $\sum_i\sum_j A_i B_j = (\sum_i A_i)(\sum_j B_j) = 0$.

The first three parts add up to the between-cells sum of squares $r\sum_i\sum_j(\bar{x}_{ij} - \bar{x})^2$, the $SSB$ of a one-way analysis that treats the $ab$ cells as groups, and $SS_E$ is that analysis's $SSW$. The degrees of freedom split the same way: $a - 1$ for A, $b - 1$ for B, $(a - 1)(b - 1)$ for the interaction and $ab(r - 1)$ within cells, which add up to $abr - 1$.

The partition is an identity about numbers. It holds for any data, normal or not. Whether the parts can be compared by $F$ ratios is a question about their distributions, which the next section answers.

## Why each ratio has an F distribution

The test of each hypothesis divides a mean square by the within-cells mean square,

$$F_A = \frac{SS_A/(a - 1)}{SS_E/[ab(r - 1)]}, \qquad F_B = \frac{SS_B/(b - 1)}{SS_E/[ab(r - 1)]}, \qquad F_{AB} = \frac{SS_{AB}/[(a - 1)(b - 1)]}{SS_E/[ab(r - 1)]}.$$

**Theorem.** Under the cell-means model with $r \ge 2$, each ratio has the $F$ distribution with its numerator degrees of freedom and $ab(r - 1)$ denominator degrees of freedom when its own null hypothesis holds, whatever the other effects are. When the hypothesis fails, the ratio has the noncentral $F$ distribution with noncentrality

$$\lambda_A = \frac{br\sum_i \alpha_i^2}{\sigma^2}, \qquad \lambda_B = \frac{ar\sum_j \beta_j^2}{\sigma^2}, \qquad \lambda_{AB} = \frac{r\sum_i\sum_j \gamma_{ij}^2}{\sigma^2}.$$

Here is the idea in one sentence: each sum of squares is the squared length of the data vector's projection onto its own subspace, the subspaces are perpendicular, and [[normal-sampling-theory|Sampling Distributions from the Normal: Chi-Squared, t and F]] proves that perpendicular projections of a normal vector are independent chi-squared variables. The proof below checks that the four parts really are such projections, finds their ranks, and reads off the noncentralities. The plan is the one-way proof of [[one-way-anova|One-Way Analysis of Variance]], with five subspaces in place of three.

**The formal version.** List the $n = abr$ observations as a vector $\mathbf{x}$. Group the observations into classes of equal size, and let $M$ be the $n \times n$ matrix that replaces each observation by the mean of its class. Its entry in row $u$ and column $v$ is $1/s$ if observations $u$ and $v$ share a class of size $s$, and 0 otherwise. Four groupings are needed: all observations in one class ($M_1$), the rows ($M_R$), the columns ($M_C$) and the cells ($M_{\text{cell}}$).

*Step 1: the averaging matrices.* Each $M$ is symmetric, by its definition. Each is idempotent, $M^2 = M$, because averaging a vector that is already constant on every class changes nothing. Products of two of them follow three rules:

- *A finer and a coarser grouping.* Every cell lies inside one row, so averaging over cells and then over rows gives the row means: the cells of a row have equal size $r$, so the average of their $b$ cell means is the row mean. In the other order, the row means are already constant on each cell, and averaging over the cell leaves them alone. So $M_R M_{\text{cell}} = M_{\text{cell}} M_R = M_R$. In the same way $M_C M_{\text{cell}} = M_{\text{cell}}M_C = M_C$, and $M_1$ times any of the others, in either order, is $M_1$.
- *Rows and columns.* Averaging the row means over a column gives $\frac1a\sum_i \bar{x}_{i\cdot} = \bar{x}$, because the column holds $r$ observations from every row. So $M_C M_R = M_1$, and by the same argument $M_R M_C = M_1$.
- *The trace.* The diagonal entry of $M$ for an observation is $1/s$, where $s$ is the size of its class. A class contributes $s \times 1/s = 1$ to the trace, so the trace of $M$ is the number of classes: 1, $a$, $b$ and $ab$.

Equal cell sizes were used in the first two rules. They are where balance enters the theory.

*Step 2: the five projections.* Define

$$P_0 = M_1, \quad P_A = M_R - M_1, \quad P_B = M_C - M_1, \quad P_{AB} = M_{\text{cell}} - M_R - M_C + M_1, \quad P_E = I - M_{\text{cell}}.$$

Applied to $\mathbf{x}$, they give the four parts of the partition and the grand mean: $P_A\mathbf{x}$ has entries $\bar{x}_{i\cdot} - \bar{x}$, $P_{AB}\mathbf{x}$ has entries $\bar{x}_{ij} - \bar{x}_{i\cdot} - \bar{x}_{\cdot j} + \bar{x}$, and so on. So $SS_A = \lVert P_A\mathbf{x}\rVert^2$, and likewise for the others. Their sum is $I$, since the terms cancel in pairs.

Each $P$ is symmetric, as a combination of symmetric matrices. The rules of Step 1 give three products that do most of the work:

$$M_R P_{AB} = M_R - M_R - M_1 + M_1 = 0, \qquad M_C P_{AB} = M_C - M_1 - M_C + M_1 = 0, \qquad M_1 P_{AB} = 0.$$

The third holds because $M_1$ times each of the four terms is $M_1$, and the signs cancel. Also $M_{\text{cell}}P_{AB} = M_{\text{cell}} - M_R - M_C + M_1 = P_{AB}$. Taking transposes, the same products hold with $P_{AB}$ on the left. Now the ten products of two different projections. The products in the other order are their transposes, so they are zero as well.

| Product | Expansion | Value |
|---|---|---|
| $P_0P_A$ | $M_1M_R - M_1$ | 0 |
| $P_0P_B$ | $M_1M_C - M_1$ | 0 |
| $P_0P_{AB}$ | $M_1P_{AB}$ | 0 |
| $P_0P_E$ | $M_1 - M_1M_{\text{cell}}$ | 0 |
| $P_AP_B$ | $M_RM_C - M_RM_1 - M_1M_C + M_1$ | $M_1 - M_1 - M_1 + M_1 = 0$ |
| $P_AP_{AB}$ | $M_RP_{AB} - M_1P_{AB}$ | 0 |
| $P_BP_{AB}$ | $M_CP_{AB} - M_1P_{AB}$ | 0 |
| $P_AP_E$ | $M_R - M_RM_{\text{cell}} - M_1 + M_1M_{\text{cell}}$ | $M_R - M_R - M_1 + M_1 = 0$ |
| $P_BP_E$ | $M_C - M_CM_{\text{cell}} - M_1 + M_1M_{\text{cell}}$ | $M_C - M_C - M_1 + M_1 = 0$ |
| $P_{AB}P_E$ | $P_{AB} - P_{AB}M_{\text{cell}}$ | $P_{AB} - P_{AB} = 0$ |

Each $P$ is idempotent. Since the five sum to $I$, $P = P(P_0 + P_A + P_B + P_{AB} + P_E) = P^2$, because every product of $P$ with another projection is 0. A symmetric idempotent matrix is a projection matrix, and its rank equals its trace (Lemma 2 of the article on normal sampling theory). By the trace rule of Step 1, the ranks are

$$1, \quad a - 1, \quad b - 1, \quad ab - a - b + 1 = (a - 1)(b - 1), \quad n - ab = ab(r - 1).$$

These are the degrees of freedom of the partition, and they add up to $n$.

*Step 3: the distributions.* Under the model, $\mathbf{x}$ has independent normal coordinates with common variance $\sigma^2$ and mean vector $\mathbf{m}$, whose entry for an observation in cell $(i, j)$ is $\mu_{ij}$. Theorem 2 of [[normal-sampling-theory|the article on normal sampling theory]] applies to the five projections. The vectors $P_A\mathbf{x}$, $P_B\mathbf{x}$, $P_{AB}\mathbf{x}$ and $P_E\mathbf{x}$ are independent. Each $\lVert P\mathbf{x}\rVert^2/\sigma^2$ is noncentral chi-squared, with the rank of $P$ as its degrees of freedom and $\lVert P\mathbf{m}\rVert^2/\sigma^2$ as its noncentrality.

The projections of $\mathbf{m}$ are the effects of the model. Applied to $\mathbf{m}$, the averaging matrices produce the population means: $P_A\mathbf{m}$ has entry $\bar\mu_{i\cdot} - \mu = \alpha_i$ for each of the $br$ observations in row $i$, so $\lVert P_A\mathbf{m}\rVert^2 = br\sum_i\alpha_i^2$. In the same way $\lVert P_B\mathbf{m}\rVert^2 = ar\sum_j\beta_j^2$ and $\lVert P_{AB}\mathbf{m}\rVert^2 = r\sum_i\sum_j\gamma_{ij}^2$. Finally $P_E\mathbf{m} = \mathbf{0}$, since $\mathbf{m}$ is constant on each cell. So $SS_E/\sigma^2$ is central chi-squared with $ab(r - 1)$ degrees of freedom, whatever the means.

Under $H_A$ every $\alpha_i$ is zero, so $SS_A/\sigma^2$ is central chi-squared with $a - 1$ degrees of freedom. It is independent of $SS_E$, so $F_A$ is the ratio that defines the $F$ distribution with $a - 1$ and $ab(r - 1)$ degrees of freedom, and $\sigma^2$ cancels. The values of the $\beta_j$ and $\gamma_{ij}$ do not enter, because $SS_A$ depends on $\mathbf{m}$ only through $P_A\mathbf{m}$. When $H_A$ fails, the numerator is noncentral with noncentrality $\lambda_A$, which is by definition the noncentral $F$ distribution. The arguments for B and for the interaction are the same three sentences with $P_B$ or $P_{AB}$ in place of $P_A$, and $\lambda_B$ or $\lambda_{AB}$ in place of $\lambda_A$. $\blacksquare$

The library proves the same result by another route, as a corollary on proportional cell counts in [[unbalanced-designs-and-types-of-sums-of-squares|Unbalanced Designs and the Types of Sums of Squares]]. That route also shows what fails when the counts are unequal.

**Expected mean squares.** A shorter calculation, which needs no normality, shows why the ratios compare the right things. Write $\mathbf{x} = \mathbf{m} + \boldsymbol\varepsilon$. For a symmetric matrix $P$,

$$\mathbf{x}^{\mathsf{T}}P\mathbf{x} = \mathbf{m}^{\mathsf{T}}P\mathbf{m} + 2\,\mathbf{m}^{\mathsf{T}}P\boldsymbol\varepsilon + \boldsymbol\varepsilon^{\mathsf{T}}P\boldsymbol\varepsilon.$$

The middle term has expectation 0. The last is $\sum_u\sum_v P_{uv}\varepsilon_u\varepsilon_v$, and $E[\varepsilon_u\varepsilon_v]$ is $\sigma^2$ when $u = v$ and 0 otherwise, so its expectation is $\sigma^2$ times the trace of $P$. For a projection, $\mathbf{m}^{\mathsf{T}}P\mathbf{m} = \lVert P\mathbf{m}\rVert^2$. Dividing by the degrees of freedom,

$$E[MS_A] = \sigma^2 + \frac{br\sum_i\alpha_i^2}{a - 1}, \quad E[MS_B] = \sigma^2 + \frac{ar\sum_j\beta_j^2}{b - 1}, \quad E[MS_{AB}] = \sigma^2 + \frac{r\sum_i\sum_j\gamma_{ij}^2}{(a - 1)(b - 1)}, \quad E[MS_E] = \sigma^2.$$

Each mean square estimates $\sigma^2$ plus a multiple of the squared effects it is meant to detect. So each $F$ ratio is near 1 under its null hypothesis and is pushed upward by its own effects only.

## The worked example in full

Back to the 40 adults. The script drew 5 men and 5 women at random from each of the four NHANES age groups (seed 1), so $a = 4$, $b = 2$ and $r = 5$. Each value is the mean of an adult's systolic readings. The cell means and variances, in mm Hg and mm Hg squared, are:

| Age group | Men: mean | Men: variance | Women: mean | Women: variance | Both |
|---|---|---|---|---|---|
| 18–29 | 110.933 | 47.24 | 111.333 | 97.11 | 111.133 |
| 30–44 | 122.267 | 62.36 | 110.133 | 150.09 | 116.200 |
| 45–59 | 126.133 | 485.64 | 121.600 | 130.36 | 123.867 |
| 60 and over | 138.800 | 302.76 | 136.933 | 109.91 | 137.867 |
| All ages | 124.533 | | 120.000 | | 122.267 |

The margins are plain averages of the cell means, as balance allows: the men's mean, 124.533, is the average of the four men's cells.

**Age group.** Each age-group mean is based on $br = 10$ observations:

| Age group | $\bar{x}_{i\cdot} - \bar{x}$ | $10(\bar{x}_{i\cdot} - \bar{x})^2$ |
|---|---|---|
| 18–29 | −11.133 | 1,239.51 |
| 30–44 | −6.067 | 368.04 |
| 45–59 | 1.600 | 25.60 |
| 60 and over | 15.600 | 2,433.60 |

The terms add to $SS_A = 4{,}066.76$ before rounding.

**Sex.** Each sex mean is based on $ar = 20$ observations. The deviations are $\pm 2.267$, and each contributes $20 \times 2.267^2 = 102.76$, so $SS_B = 205.51$.

**Interaction.** The interaction residual of a cell is $\bar{x}_{ij} - \bar{x}_{i\cdot} - \bar{x}_{\cdot j} + \bar{x}$. For the youngest men it is $110.933 - 111.133 - 124.533 + 122.267 = -2.467$. All eight:

| Age group | Men | Women | $5 \times (\text{residual})^2$, each |
|---|---|---|---|
| 18–29 | −2.467 | 2.467 | 30.42 |
| 30–44 | 3.800 | −3.800 | 72.20 |
| 45–59 | 0.000 | 0.000 | 0.00 |
| 60 and over | −1.333 | 1.333 | 8.89 |

Each row of residuals sums to zero, and so does each column, as the effects of the model do. With two columns, the two residuals of a row are equal and opposite. Each is half the row's gap between men and women minus half the overall gap of 4.533. For the 30–44 group, $(12.133 - 4.533)/2 = 3.800$. So the interaction sum of squares measures how far the four gaps, $-0.40$, 12.13, 4.53 and 1.87, stray from their average. It is $SS_{AB} = 2 \times (30.42 + 72.20 + 0.00 + 8.89) = 223.02$.

**Within cells.** Each cell contributes $(r - 1)s_{ij}^2 = 4s_{ij}^2$, the sum of its squared deviations: 188.98 and 388.44 for the youngest men and women, 249.42 and 600.36, 1,942.58 and 521.42, and 1,211.02 and 439.64. These add to $SS_E = 5{,}541.87$, with $8 \times 4 = 32$ degrees of freedom, so $MS_E = 173.18$. The same number is the average of the eight cell variances, since every cell has the same size.

**The table.**

| Source | Sum of squares | df | Mean square | $F$ | $p$ |
|---|---|---|---|---|---|
| Age group | 4,066.76 | 3 | 1,355.59 | 7.827 | 0.0005 |
| Sex | 205.51 | 1 | 205.51 | 1.187 | 0.284 |
| Interaction | 223.02 | 3 | 74.34 | 0.429 | 0.733 |
| Within cells | 5,541.87 | 32 | 173.18 | | |
| Total | 10,037.16 | 39 | | | |

The four sums of squares add up to the total, as the partition requires, and the first three add up to the between-cells sum of squares, 4,495.29. The 5% critical values are $F_{3,\,32,\,0.95} = 2.901$ and $F_{1,\,32,\,0.95} = 4.149$.

Age group is significant, as in the one-way analysis. The men's mean is 4.53 mm Hg above the women's, but with 20 of each that difference is well within chance ($p = 0.284$). The interaction is not significant either. In this sample the gap between men and women runs from $-0.40$ mm Hg in the youngest group to 12.13 in the 30–44 group. The test says that differences of that size between the four gaps are what samples of five would often show by chance.

## Is there an interaction the sample missed?

The population has an interaction: the gap between men and women falls from about 8 mm Hg before age 45 to $-3.92$ at 60 and over. Yet the sample's test gave $p = 0.733$. Is the test at fault? No. The power calculation shows that a sample of this size would detect the interaction only about one time in nine.

**Example (a non-significant interaction is not evidence of additivity).** At five adults per cell, the interaction test had an 11% chance of detecting the population's interaction, so its $p = 0.733$ says little about additivity. Under the normal model with a common variance, the theorem on the $F$ distribution gives that power exactly. Take the eight population cell means of the NHANES table and, for $\sigma^2$, the average of the eight cell variances, 281.45 ($\sigma = 16.78$). The NHANES cell variances differ by a factor of 5.10, so this is an approximation, and the simulation from the cells themselves below shows how good it is. The squared effects sum to $\sum\alpha_i^2 = 317.23$, $\sum\beta_j^2 = 3.72$ and $\sum\gamma_{ij}^2 = 58.58$. With $r = 5$ the noncentralities are

$$\lambda_A = \frac{10 \times 317.23}{281.45} = 11.27, \qquad \lambda_B = \frac{20 \times 3.72}{281.45} = 0.264, \qquad \lambda_{AB} = \frac{5 \times 58.58}{281.45} = 1.041.$$

The power of each test is the probability that a noncentral $F$ variable with these parameters exceeds the 5% critical value. The script computes it from the noncentral $F$ distribution, written as a Poisson mixture of central ones; the mixture form for the noncentral chi-squared is Theorem 5 of [[normal-sampling-theory|the article on normal sampling theory]]. It gives 0.760 for age group, 0.079 for sex and 0.110 for the interaction. A simulation of 30 seeds of 10,000 samples from normal populations with these means and variance agreed. The rejection rates had medians over the seeds of 0.7598 (interquartile range 0.7580 to 0.7632), 0.0798 (0.0781 to 0.0810) and 0.1096 (0.1084 to 0.1135). The expected mean squares agreed as well. Their formula values are 1,338.9 for age, 355.8 for sex, 379.1 for the interaction and 281.45 within cells, and the means over all 300,000 simulated samples were 1,338.55, 356.00, 379.03 and 281.29.

Sampling from the NHANES cells themselves, with their unequal variances and skewness, gave powers with medians of 0.7692 (0.7676 to 0.7724), 0.0846 (0.0804 to 0.0863) and 0.1195 (0.1173 to 0.1219), over the same number of samples. So the common-variance normal theory describes these data well at this sample size, erring by about one percentage point on the low side.

The sample's interaction test was therefore not misleading. It was weak: an interaction of this size, against a within-cell standard deviation of 16.78 mm Hg, is invisible to five per cell nine times out of ten. Reading $p = 0.733$ as "men and women differ by the same amount at every age" would be the misreading. Worked problem 4 finds the sample size the question needs.

## Assumptions

The proof used independence, normality within cells and a common variance. As in the one-way analysis, they differ in importance, and balance protects against the third.

**Independence** cannot be checked from the cell summaries, and nothing in the analysis repairs a failure of it. If the same patients were measured under every combination of two treatments, the observations in different cells would be correlated, and a repeated-measures analysis would be needed.

**Equal variances.** The NHANES cell variances range from $9.72^2$ to $21.95^2$, a ratio of 5.10. With equal cell sizes, unequal variances still leave every mean square fair on average. When all three null hypotheses hold, $\mathbf{m}$ projects to zero, and $E[\mathbf{x}^{\mathsf{T}}P\mathbf{x}]$ is $\sum_u P_{uu}\sigma_u^2$, where $\sigma_u^2$ is the variance of observation $u$. In a balanced layout every diagonal entry of a projection is the same: for $P_A$ it is $1/(br) - 1/n = (a - 1)/n$, and in general it is the rank divided by $n$. So each mean square has expectation equal to the plain average of the eight cell variances, the same for numerator and denominator. That is the two-way form of the one-way article's result for equal group sizes.

Fair on average is not the same as exact. The script measured the Type I error rate at $\alpha = 0.05$, with every null hypothesis true and 5 per cell. Each entry is the median over 30 seeds of 10,000 samples, with the interquartile range over the seeds in parentheses:

| Populations | Age group | Sex | Interaction |
|---|---|---|---|
| Normal, common SD 16.78 | 0.0491 (0.0484 to 0.0510) | 0.0496 (0.0481 to 0.0520) | 0.0495 (0.0484 to 0.0512) |
| Normal, the eight NHANES cell SDs | 0.0581 (0.0568 to 0.0597) | 0.0510 (0.0500 to 0.0524) | 0.0582 (0.0565 to 0.0595) |
| The NHANES cells, shifted to a common mean | 0.0565 (0.0552 to 0.0590) | 0.0497 (0.0488 to 0.0512) | 0.0558 (0.0545 to 0.0566) |

The tests with 3 numerator degrees of freedom run a little above their level, by less than one percentage point. The test for sex holds its level.

**Normality.** The last row samples the actual NHANES cells, which are right-skewed, after shifting each to the same mean. The error rates are no worse than for normal populations with the same variances. As in the one-way analysis, the numerators depend on the data through cell means. The skewness of a mean of five is that of a single observation divided by $\sqrt{5}$, and in this experiment that was too little to raise the error rates.

## Unequal cell sizes

With unequal cell sizes the rules of Step 1 fail: the average of a row's cell means is no longer its row mean, and $M_RM_C$ is no longer $M_1$. The cross terms of the partition no longer vanish. The sums of squares for the two factors and the interaction no longer add up to the between-cells sum. The share credited to each factor then depends on the order in which the terms are fitted (Scheffé, 1959, discusses the two-way layout with unequal numbers in the cells). In regression terms, a two-way analysis with interaction is a regression on the indicators for both factors and their products, the [[multiple-linear-regression|interaction terms]] of multiple regression. With unequal counts the analysis is done as a comparison of regression models, and [[unbalanced-designs-and-types-of-sums-of-squares|Unbalanced Designs and the Types of Sums of Squares]] shows which hypothesis each order of fitting tests.

## Worked problems

The course text's chapter on the analysis of variance develops the one-way analysis and multiple comparisons (Pagano, Gauvreau and Mattie, 2022). These problems were posed for this article, on samples from the same NHANES adults. The script `tools/experiments/applied-statistics/two-way-analysis-of-variance.py` recomputes every number.

**Problem 1 (a 2 × 2 layout by hand).** *Three men and three women were drawn from the youngest and from the oldest age group (seed 1), and each value was rounded to a whole mm Hg:*

| Age group | Men | Women |
|---|---|---|
| 18–29 | 95, 122, 107 | 103, 107, 97 |
| 60 and over | 153, 125, 122 | 125, 121, 149 |

*Compute the two-way analysis of variance, and show that the interaction $F$ is the square of the $t$ statistic for the interaction contrast $\mu_{11} - \mu_{12} - \mu_{21} + \mu_{22}$.*

*Solution.* Age group is significant ($F = 12.281$ on 1 and 8 degrees of freedom, $p = 0.0080$); neither sex ($F = 0.221$, $p = 0.6508$) nor the interaction ($F = 0.066$, $p = 0.8041$) is.

The cell means are 108.000 and 102.333 for the young men and women, and 133.333 and 131.667 for the older men and women. The row means are 105.167 and 132.500, the column means 120.667 and 117.000, and the grand mean 118.833. Here $a = b = 2$ and $r = 3$, so each row and each column mean rests on 6 observations.

- $SS_A = 6\,[(105.167 - 118.833)^2 + (132.500 - 118.833)^2] = 12 \times 13.667^2 = 2{,}241.33$.
- $SS_B = 6\,[(120.667 - 118.833)^2 + (117.000 - 118.833)^2] = 12 \times 1.833^2 = 40.33$.
- The interaction residual of the young men's cell is $108.000 - 105.167 - 120.667 + 118.833 = 1.000$. In a 2 × 2 table the four residuals are $\pm 1$, alternating, since each row and column sums to zero. So $SS_{AB} = 3 \times 4 \times 1^2 = 12.00$.
- The deviations within the young men's cell are $-13$, 14 and $-1$, with squares adding to 366. The other cells give 50.667, 584.667 and 458.667. So $SS_E = 1{,}460.00$ on $4 \times 2 = 8$ degrees of freedom, and $MS_E = 182.50$.

The total is $SS_T = 3{,}753.67$, which the four parts add up to. Each effect has one degree of freedom, so $F_A = 2{,}241.33/182.50 = 12.281$, $F_B = 0.221$ and $F_{AB} = 12.00/182.50 = 0.066$, each against $F_{1,\,8,\,0.95} = 5.318$.

For the contrast, $\hat{c} = 108.000 - 102.333 - 133.333 + 131.667 = 4.000$. It is a sum of four independent cell means, each with variance $\sigma^2/3$, so its estimated standard error is $\sqrt{4 \times 182.50/3} = 15.599$. Then $t = 4.000/15.599 = 0.256$ on 8 degrees of freedom, and $t^2 = 0.066 = F_{AB}$. The identity holds for every 2 × 2 layout. Each residual is $\pm\hat{c}/4$, so $SS_{AB} = 4r(\hat{c}/4)^2 = r\hat{c}^2/4$. The squared $t$ statistic is

$$t^2 = \frac{\hat{c}^2}{4\,MS_E/r} = \frac{r\hat{c}^2/4}{MS_E} = \frac{SS_{AB}}{MS_E} = F_{AB}.$$

The same holds for the main effects, with the contrasts of the two row means and of the two column means. With two levels per factor, each $F$ test is a two-sided $t$-test.

**Problem 2 (additivity).** *Show that $SS_{AB} = 0$ exactly when the cell means are additive, that is, when $\bar{x}_{ij} = u_i + v_j$ for some numbers $u_i$ and $v_j$. Then find what one cell that departs from additivity by $d$ does to $SS_{AB}$.*

*Solution.* $SS_{AB} = 0$ exactly in the additive case, and one cell moved by $d$ from an additive table gives $SS_{AB} = rd^2(a - 1)(b - 1)/(ab)$.

$SS_{AB}$ is $r$ times a sum of squared residuals, so it is zero exactly when every residual $\bar{x}_{ij} - \bar{x}_{i\cdot} - \bar{x}_{\cdot j} + \bar{x}$ is zero. If the cell means are additive, then, with $\bar{u}$ and $\bar{v}$ the averages of the $u_i$ and $v_j$, $\bar{x}_{i\cdot} = u_i + \bar{v}$, $\bar{x}_{\cdot j} = \bar{u} + v_j$ and $\bar{x} = \bar{u} + \bar{v}$. The residual is $u_i + v_j - u_i - \bar{v} - \bar{u} - v_j + \bar{u} + \bar{v} = 0$. Conversely, if every residual is zero, then $\bar{x}_{ij} = \bar{x}_{i\cdot} + (\bar{x}_{\cdot j} - \bar{x})$, which is additive with $u_i = \bar{x}_{i\cdot}$ and $v_j = \bar{x}_{\cdot j} - \bar{x}$.

Now start from an additive table and add $d$ to the mean of cell $(1, 1)$. The mean of row 1 rises by $d/b$, the mean of column 1 by $d/a$ and the grand mean by $d/(ab)$, while all residuals started at zero. So the new residuals are:

- in cell $(1, 1)$: $d(1 - 1/b - 1/a + 1/(ab)) = d(a - 1)(b - 1)/(ab)$;
- elsewhere in row 1: $d(-1/b + 1/(ab)) = -d(a - 1)/(ab)$;
- elsewhere in column 1: $-d(b - 1)/(ab)$;
- in the other $(a - 1)(b - 1)$ cells: $d/(ab)$.

Squaring, weighting by the number of cells of each kind and multiplying by $r$,

$$SS_{AB} = \frac{rd^2}{(ab)^2}(a - 1)(b - 1)\big[(a - 1)(b - 1) + (a - 1) + (b - 1) + 1\big] = \frac{rd^2(a - 1)(b - 1)}{ab},$$

since the bracket is $ab$. The script checks a 4 × 2 table with additive cell means 110, 104 / 116, 110 / 125, 119 / 137, 131 and five observations per cell: $SS_{AB} = 0$. Raising the first cell by $d = 8$ gives residuals 3 and $-3$ in the first row and $\mp 1$ elsewhere, and $SS_{AB} = 5 \times 64 \times 3/8 = 120$. A single departure is spread over the whole table, so the interaction test sees only $(a - 1)(b - 1)/(ab)$ of it, here three-eighths.

**Problem 3 (what the second factor buys).** *Analyze the 40 adults of the worked example by age group alone, as in [[one-way-anova|One-Way Analysis of Variance]], and compare the test for age group with the two-way test.*

*Solution.* The one-way test gives $F = 8.174$ on 3 and 36 degrees of freedom, $p = 0.0003$, a little stronger than the two-way test's $F = 7.827$ on 3 and 32.

The between-groups sum of squares is the same 4,066.76 in both, since the age-group means are the same numbers. The one-way within-groups sum of squares is everything the two-way analysis splits off below age group:

$$SSW = SS_B + SS_{AB} + SS_E = 205.51 + 223.02 + 5{,}541.87 = 5{,}970.40,$$

on $1 + 3 + 32 = 36$ degrees of freedom, so $s_W^2 = 165.84$. The two-way analysis removes sex and the interaction from the error, but they explain little: 428.53 on 4 degrees of freedom, a mean square of 107.13, below $MS_E$. So the two-way error mean square, 173.18, is larger than the one-way one, and the test for age group is slightly weaker. A second factor sharpens the tests of the first only when it explains more than its share of the variation, as a factor such as body mass index might. Its other use is to answer its own question, which here was whether the gap between the sexes varies with age.

**Problem 4 (a sample size for the interaction).** *How many adults per cell would give the interaction test 80% power at the 5% level against the NHANES population's interaction, with $\sigma^2 = 281.45$? How many for the test of sex?*

*Solution.* 53 per cell, 424 adults in all, for the interaction; 149 per cell, 1,192 adults, for sex.

The noncentrality grows in proportion to $r$: $\lambda_{AB} = r \times 58.58/281.45 = 0.2081r$, on 3 and $8(r - 1)$ degrees of freedom. The power is 0.110 at $r = 5$, 0.190 at 10, 0.363 at 20, 0.667 at 40 and 0.942 at 80. Searching upward, it first reaches 0.8 at $r = 53$, where it is 0.8010 (at $r = 52$ it is 0.7926). For sex, $\lambda_B = r \times 4 \times 3.72/281.45 = 0.0529r$ on 1 degree of freedom, and the power first reaches 0.8 at $r = 149$; at $r = 80$ it is only 0.537. The average gap between the sexes, 2.73 mm Hg, is smaller than the variation of the gap across age groups, so the interaction is the easier of the two to detect.

## What we have learned

A one-way analysis of variance is a regression on indicator variables for the groups: the fitted values are the group means, $R^2$ is $\eta^2$, and the overall $F$ of the regression is the ANOVA $F$. With two factors and equal cell sizes, the cell means split into main effects and interaction effects. The total sum of squares splits into parts for each factor, for their interaction and within cells, and these are perpendicular projections of the data vector. That fact proves that each ratio of mean squares has an $F$ distribution under its own null hypothesis, and gives the noncentrality that sets its power. On the 40 blood pressures classified by age group and sex, age group was significant and neither sex nor the interaction was. Yet the population has an interaction, which five adults per cell had only an 11% chance of detecting. With equal cell sizes the tests stay close to their level when the cell variances differ by a factor of five and the populations are skewed.

With unequal cell sizes the parts no longer add up, and the analysis becomes a comparison of regression models. That is the subject of [[unbalanced-designs-and-types-of-sums-of-squares|Unbalanced Designs and the Types of Sums of Squares]] and of the library's [[multiple-linear-regression|Multiple Linear Regression]]. Whichever test rejects, it says only that some means differ, not which. [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]] takes up that question for the four age groups.

## In Python

```python
import numpy as np
from scipy import stats

# Worked problem 1: rows 18-29 and 60+, columns men and women, 3 adults per cell (mm Hg)
Y = np.array([[[95, 122, 107], [103, 107, 97]],
              [[153, 125, 122], [125, 121, 149]]], dtype=float)
a, b, r = Y.shape
cell = Y.mean(axis=2)
row, col, grand = cell.mean(axis=1), cell.mean(axis=0), cell.mean()
ss = {'A': b * r * ((row - grand) ** 2).sum(),
      'B': a * r * ((col - grand) ** 2).sum(),
      'AB': r * ((cell - row[:, None] - col[None, :] + grand) ** 2).sum()}
df = {'A': a - 1, 'B': b - 1, 'AB': (a - 1) * (b - 1)}
sse, dfe = ((Y - cell[:, :, None]) ** 2).sum(), a * b * (r - 1)
for k in ss:
    F = (ss[k] / df[k]) / (sse / dfe)
    print(k, round(ss[k], 3), round(F, 3), round(stats.f.sf(F, df[k], dfe), 4))
# A 2241.333 12.281 0.008
# B 40.333 0.221 0.6508
# AB 12.0 0.066 0.8041
```

The marginal means are taken as plain averages of the cell means, which is correct only for a balanced layout. In R, `aov(y ~ age * sex)` gives sequential sums of squares, which for a balanced layout are the ones computed here. Every number in this article is computed by `tools/experiments/applied-statistics/two-way-analysis-of-variance.py` in the site's repository. The regression identities of the first section come from `one-way-anova.py`, the script this article shares with [[one-way-anova|One-Way Analysis of Variance]].

## References

- Fisher, R. A. (1925). *Statistical Methods for Research Workers*. Oliver and Boyd. Chapter VII, §42. Online edition: Classics in the History of Psychology, York University. https://psychclassics.yorku.ca/Fisher/Methods/
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographic Variables and Sample Weights (DEMO_J) and Blood Pressure (BPX_J) data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Scheffé, H. (1959). *The Analysis of Variance*. Wiley.
