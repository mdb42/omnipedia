---
title: Relative Risk and the Odds Ratio
summary: The two measures epidemiology uses to compare the risk of disease between exposed and unexposed groups. Risk, risk difference, relative risk, odds and the odds ratio from a 2 x 2 table; the identity OR = RR (1 - p2)/(1 - p1) and why the odds ratio approximates the relative risk only for rare outcomes; cohort, cross-sectional and case-control designs, with a proof that a case-control study estimates the odds ratio; the Katz and Woolf confidence intervals derived on the log scale, with their exact coverage; and Mantel-Haenszel adjustment for a confounder. Worked on obesity and diabetes among NHANES adults.
tags: statistics, biostatistics, epidemiology, relative risk, risk ratio, odds ratio, case-control study, cohort study, rare disease assumption, confidence intervals, delta method, Mantel-Haenszel, confounding, NHANES
topic: probability
---

Of the 2,099 obese adults in this unit's NHANES population, 432 have been diagnosed with diabetes, a share of 0.2058. Of the 3,008 adults who are not obese, 345 have, a share of 0.1147. The comparison can be stated in three ways:

- obese adults have diabetes 9.1 percentage points more often;
- they have it 1.79 times as often;
- their odds of diabetes are 2.00 times the odds of the others.

All three are correct, and they answer different questions. Which number should a study report, and which can it actually estimate?

The difference, the first, is the subject of [[comparing-two-proportions|Comparing Two Proportions]], which derives its test and confidence interval. This article treats the two ratios: the **relative risk**, which compares probabilities, and the **odds ratio**, which compares odds. The relative risk is the easier to interpret. The odds ratio is the more useful in practice, for a reason that has to do with how studies are designed. A study that recruits people because they have a disease, and compares them with people who do not, can estimate the odds ratio and cannot estimate the relative risk.

First we define the two measures and derive the identity that connects them, which shows when they are close and when they are not. Then we turn to study designs: we prove that a case-control study recovers the odds ratio, and show by simulation that it cannot recover the relative risk. Next we derive the standard confidence intervals for both measures on the logarithmic scale and check their coverage exactly. Finally we adjust a comparison for a confounding variable. The conditional probabilities the article rests on are developed in [[conditional-probability-and-total-probability|Conditional Probability and the Law of Total Probability]].

## The 2 x 2 table and the measures

An **exposure** is a characteristic that might affect the chance of an **outcome**, typically a disease. Classifying a population by both gives a $2 \times 2$ table. It is laid out here as in [[comparing-two-proportions|Comparing Two Proportions]] and the CDC's *Principles of Epidemiology* (2006, Lesson 3, §5):

| | Outcome | No outcome | Total |
|---|---|---|---|
| Exposed | $a$ | $b$ | $a + b$ |
| Unexposed | $c$ | $d$ | $c + d$ |

For obesity as the exposure and diagnosed diabetes as the outcome, among the 5,107 adults:

| | Diabetes | No diabetes | Total |
|---|---|---|---|
| Obese | 432 | 1,667 | 2,099 |
| Not obese | 345 | 2,663 | 3,008 |

The **risk** of the outcome in a group is the probability that a member of the group has it. It is a conditional probability: $p_1 = P(\text{outcome} \mid \text{exposed}) = a/(a + b)$ and $p_2 = P(\text{outcome} \mid \text{unexposed}) = c/(c + d)$. Here $p_1 = 432/2{,}099 = 0.2058$ and $p_2 = 345/3{,}008 = 0.1147$.

The **risk difference** is $p_1 - p_2 = 0.0911$. The **relative risk**, or **risk ratio**, is

$$\text{RR} = \frac{p_1}{p_2} = \frac{a/(a + b)}{c/(c + d)} = \frac{0.2058}{0.1147} = 1.794.$$

The **odds** of an event of probability $p$ is $p/(1 - p)$: the probability that it happens divided by the probability that it does not. Odds of 1 correspond to a probability of one half. Odds of 0.25, often written 1 to 4, correspond to a probability of 0.2. The conversion back is $p = \text{odds}/(1 + \text{odds})$.

In the table, the odds of diabetes are $p_1/(1 - p_1) = a/b = 432/1{,}667 = 0.2591$ for obese adults and $c/d = 345/2{,}663 = 0.1296$ for the others. The **odds ratio** is their ratio:

$$\text{OR} = \frac{p_1/(1 - p_1)}{p_2/(1 - p_2)} = \frac{a/b}{c/d} = \frac{ad}{bc} = \frac{432 \times 2{,}663}{1{,}667 \times 345} = 2.000.$$

The form $ad/bc$, the product of the diagonal cells over the product of the off-diagonal cells, gives the odds ratio its other name, the cross-product ratio.

All three measures indicate no association at the same point. The risk difference is 0, and both ratios are 1, exactly when $p_1 = p_2$. A ratio above 1 means the outcome is more common among the exposed, and a ratio below 1 that it is less common. Because the measures all vanish together, the test of $p_1 = p_2$ in [[comparing-two-proportions|Comparing Two Proportions]] is a test of $\text{RR} = 1$ and of $\text{OR} = 1$ at once.

The data are cross-sectional. NHANES records obesity and diabetes at the same examination, so the "risks" here are prevalences: proportions of people who have the condition, not probabilities of developing it over a period. Epidemiologists then speak of a **prevalence ratio** and a **prevalence odds ratio**. The arithmetic is the same. The distinction matters for interpretation, a point the section on study designs returns to.

### Properties of the two ratios

The two ratios agree that obese adults have more diabetes, but they behave differently in two ways.

**A ceiling.** The relative risk is bounded by the risk in the unexposed group: since $p_1 \le 1$, $\text{RR} \le 1/p_2$. With $p_2 = 0.1147$, no exposure could have a relative risk above 8.72 for diabetes in this population. The odds ratio has no such ceiling, since odds run from 0 to infinity.

**Reversing the outcome.** Instead of diabetes, we could just as well count the adults who are free of it.

**Check your understanding.** The relative risk of diabetes for obese adults is 1.794 and the odds ratio 2.000. What are the relative risk and the odds ratio of *not* having diabetes?

The odds ratio simply inverts. The odds of not having diabetes are $b/a$ and $d/c$, and their ratio is $bc/ad = 1/\text{OR}$: here 0.4999, the reciprocal of 2.000. The relative risk does not behave this way. The relative risk of not having diabetes is $(1 - p_1)/(1 - p_2) = 0.7942/0.8853 = 0.8971$, not $1/1.794 = 0.5573$. So "obese adults are 1.79 times as likely to have diabetes" and "obese adults are 0.90 times as likely to be free of it" describe the same table.

The odds ratio also treats exposure and outcome symmetrically. That property has large practical consequences, and the section on case-control studies proves it.

## How the two ratios are related

Here 2.000 and 1.794 are close but not equal. When can an odds ratio be read as a relative risk, and when is that a mistake? One identity answers both questions.

Dividing the odds ratio by the relative risk,

$$\frac{\text{OR}}{\text{RR}} = \frac{p_1/(1 - p_1)}{p_2/(1 - p_2)} \cdot \frac{p_2}{p_1} = \frac{1 - p_2}{1 - p_1},$$

so

$$\text{OR} = \text{RR} \times \frac{1 - p_2}{1 - p_1}.$$

For obesity and diabetes, $(1 - 0.1147)/(1 - 0.2058) = 1.115$, and $1.794 \times 1.115 = 2.000$. Two consequences follow from the identity.

**The odds ratio is always farther from 1 than the relative risk.** If $p_1 > p_2$, then $1 - p_1 < 1 - p_2$, the factor exceeds 1, and $\text{OR} > \text{RR} > 1$. If $p_1 < p_2$, the factor is below 1 and $\text{OR} < \text{RR} < 1$. An odds ratio read as if it were a relative risk therefore always exaggerates the association.

**The two are close when the outcome is rare in both groups.** If $p_1$ and $p_2$ are both small, both $1 - p_1$ and $1 - p_2$ are close to 1, and so is their ratio. This is the **rare disease assumption**, under which the odds ratio approximates the relative risk. Breslow and Day (1980, §2.8) state it for disease risks over a short study period. The CDC's *Principles of Epidemiology* (2006, Lesson 3, §5) gives the same rule of thumb for uncommon outcomes.

How rare is rare enough? It depends on both risks, not on one threshold. Holding the relative risk at 2:

| Risk in unexposed $p_2$ | Risk in exposed $p_1$ | Odds ratio |
|---|---|---|
| 0.01 | 0.02 | 2.020 |
| 0.05 | 0.10 | 2.111 |
| 0.10 | 0.20 | 2.250 |
| 0.20 | 0.40 | 2.667 |
| 0.30 | 0.60 | 3.500 |
| 0.40 | 0.80 | 6.000 |

The often-quoted cutoff of 10% leaves an odds ratio 12.5% above the relative risk when the exposure doubles the risk, and more for stronger exposures.

The NHANES data show the same pattern. Among adults aged 18 to 39, diagnosed diabetes is rare (3.4% of the obese, 1.2% of the others), and the two ratios nearly agree: $\text{RR} = 2.979$, $\text{OR} = 3.050$. Among adults aged 60 and over, 35% of the obese and 24% of the others have diabetes, and $\text{RR} = 1.487$ while $\text{OR} = 1.754$.

**Check your understanding.** More than half of the adults have hypertension. For obesity and hypertension, will the odds ratio be closer to the relative risk than it is for obesity and diabetes, or farther from it?

Farther, because both risks are large. The relative risk of hypertension for obese adults is 1.362 and the odds ratio 2.022. For diabetic adults against the others, the relative risk of hypertension is 1.581 and the odds ratio 3.786, more than twice as large.

{{figure: or-over-rr.svg | The ratio of the odds ratio to the relative risk, (1 - p2)/(1 - p1), against the risk p2 in the unexposed group, for relative risks of 1.5, 2 and 3. Notice that all three curves start at 1, where the two measures agree, and rise with the baseline risk, faster for stronger associations. Markers are NHANES comparisons: obesity (O) and diabetes (D) within three age groups and overall, and obesity and diabetes each against hypertension (H). For diabetes in young adults the ratio is 1.02; for diabetes and hypertension it is 2.4.}}

## Study designs and what they can estimate

So far the measures have been properties of a population. A study sees only a sample, and which measures it can estimate depends on how the sample is drawn.

**Cohort and cross-sectional studies.** A cohort study enrolls exposed and unexposed people who do not yet have the outcome and follows them over time. The proportion in each group who develop the outcome estimates $p_1$ and $p_2$ directly, and with them the risk difference, the relative risk and the odds ratio. A cross-sectional study, like NHANES, takes a sample of a population at one time and estimates the prevalence in each exposure group. All three measures are again available, as prevalence measures. Either kind of study may fix the number of exposed and unexposed people in advance, since that does not disturb the proportions within each group.

**Case-control studies.** When the outcome is rare, a cohort large enough to observe many cases would be enormous. A case-control study starts instead from the outcome. It collects people who have the disease (cases) and a comparison group who do not (controls), and then records each person's exposure. Philip Cole's introductory chapter in Breslow and Day (1980, §1.1) singles out the investigation of smoking and lung cancer by Doll and Hill (1952) as the prototype of the design.

The investigator chooses how many cases and controls to include. So the proportion of cases in the study says nothing about the risk of disease in the population, and neither do the proportions of cases among the exposed and the unexposed. The design estimates something else: the probability of exposure among cases, $P(E \mid D)$, and among controls, $P(E \mid D^c)$. Can anything about disease risk be recovered from those?

### The exposure odds ratio equals the disease odds ratio

From the case-control quantities one can form the **exposure odds ratio**: the odds of exposure among cases divided by the odds of exposure among controls. In population terms, with $E$ the exposure and $D$ the outcome,

$$\text{OR}_{\text{exposure}} = \frac{P(E \mid D)/P(E^c \mid D)}{P(E \mid D^c)/P(E^c \mid D^c)}.$$

Here is the plan of the proof: in each odds the two conditional probabilities share a denominator, which cancels, and both odds ratios reduce to the same four joint probabilities.

*Proposition.* The exposure odds ratio equals the disease odds ratio $\dfrac{P(D \mid E)/P(D^c \mid E)}{P(D \mid E^c)/P(D^c \mid E^c)}$.

*Proof.* By the definition of conditional probability, $P(E \mid D)/P(E^c \mid D) = P(E \cap D)/P(E^c \cap D)$: the common denominator $P(D)$ cancels. Likewise $P(E \mid D^c)/P(E^c \mid D^c) = P(E \cap D^c)/P(E^c \cap D^c)$. So

$$\text{OR}_{\text{exposure}} = \frac{P(E \cap D)\,P(E^c \cap D^c)}{P(E^c \cap D)\,P(E \cap D^c)}.$$

The same cancellation applied to the disease odds ratio, now of $P(E)$ and $P(E^c)$, gives

$$\frac{P(D \cap E)/P(D^c \cap E)}{P(D \cap E^c)/P(D^c \cap E^c)} = \frac{P(E \cap D)\,P(E^c \cap D^c)}{P(E \cap D^c)\,P(E^c \cap D)},$$

the same expression. $\square$

In counts, both are $ad/bc$: the cross-product ratio does not care whether the table is read by rows or by columns. In the NHANES population, the odds of obesity are $432/345 = 1.2522$ among diabetic adults and $1{,}667/2{,}663 = 0.6260$ among the others. Their ratio is 2.000, the disease odds ratio exactly.

The consequence is the reason case-control studies work. Sampling cases and controls at different rates multiplies the cases' column of the table by one constant and the controls' column by another. The cross-product ratio is unchanged by either. Provided cases are sampled without regard to exposure, and controls likewise, the odds ratio in the study estimates the odds ratio in the population. And if the disease is rare, that odds ratio is close to the relative risk. So a case-control study can estimate the relative risk after all, indirectly.

Breslow and Day (1980, §2.8) attribute this link between case-control and cohort studies to Cornfield (1951). They also stress the condition. If exposed controls are more or less likely to be sampled than unexposed controls, the odds ratio is biased.

The relative risk computed naively from a case-control table has no such protection. That is the share of cases among the exposed divided by the share among the unexposed. Its value depends on the ratio of controls to cases, which the investigator chose.

### A simulated case-control study

The proof says what should happen. A simulation shows it. Draw 150 diabetic adults and 150 non-diabetic adults at random from the NHANES population and record whether each is obese. One such sample (seed 7) gave:

| | Cases (diabetic) | Controls |
|---|---|---|
| Obese | 86 | 56 |
| Not obese | 64 | 94 |

The odds of obesity are $86/64 = 1.344$ among the cases and $56/94 = 0.5957$ among the controls. So the odds ratio is $1.344/0.5957 = 2.256$, against the population value of 2.000. The naive "relative risk" is $(86/142)/(64/158) = 1.495$.

**Check your understanding.** Suppose the study keeps its 150 cases but recruits three controls per case, 450 in all. Which of the two estimates should move, and which way?

The odds ratio should stay put, since tripling the controls' column leaves $ad/bc$ unchanged. The naive ratio should rise. Adding controls makes the cases a smaller share of each row, and as two shares become small, their ratio approaches the odds ratio, by the rare-disease argument above. Repeating each study 30 times with different random samples confirms both predictions:

| Design | Odds ratio: median (IQR) | Naive "relative risk": median (IQR) |
|---|---|---|
| 150 cases, 150 controls | 2.063 (1.856 to 2.255) | 1.427 (1.363 to 1.497) |
| 150 cases, 450 controls | 2.043 (1.873 to 2.225) | 1.701 (1.594 to 1.817) |
| Population | 2.000 | relative risk 1.794 |

The odds ratio estimates scatter around the population value under both designs. The naive ratio estimates neither population ratio, and it moves with the number of controls. In the expected tables of the two designs it is 1.409 and 1.675. Its value is set by the study design, not by the population.

{{figure: case-control.svg | Estimates from 30 simulated case-control studies of obesity and diabetes in the NHANES population, with one or three controls per case. Notice that the odds ratios (blue) center on the population odds ratio, 2.00 (dashed), whichever ratio of controls is chosen. The naive relative risks (orange) mostly fall below the population relative risk, 1.79 (dotted), and shift when the number of controls changes. White bars mark medians.}}

## Confidence intervals on the log scale

A study reports an estimated ratio, and like any estimate it needs a [[confidence-intervals|confidence interval]]. How should one be built for a ratio?

A ratio estimated from a sample is a ratio of random quantities, and its [[sampling-distribution-of-the-mean|sampling distribution]] is skewed: it cannot fall below 0, but it can be large. The logarithm removes the skew. On the log scale, a ratio of 2 and a ratio of 1/2 are equally far from 1, at $\pm\ln 2$. And the log of a ratio is a difference, $\ln \widehat{\text{RR}} = \ln \hat{p}_1 - \ln \hat{p}_2$, to which the reasoning for differences applies. The standard intervals are therefore built for the log of the ratio and transformed back.

Here is the plan. First we find the variance of the log of a proportion and of the log of an odds. Then we add the two groups' variances, build a normal interval for the log ratio, and exponentiate its ends.

### The delta method

The variance of a smooth function of an estimate follows from a first-order Taylor expansion. If $\hat\theta$ has mean close to $\theta$ and small variance, then $g(\hat\theta) \approx g(\theta) + g'(\theta)(\hat\theta - \theta)$, so

$$\operatorname{Var}\big(g(\hat\theta)\big) \approx g'(\theta)^2 \operatorname{Var}(\hat\theta).$$

This is the **delta method**, already used for the log of a rate ratio in [[rates-in-public-health|Rates in Public Health]].

**The log of a proportion.** With $\hat{p} = x/n$, $\operatorname{Var}(\hat{p}) = p(1 - p)/n$, and $g(p) = \ln p$ has $g'(p) = 1/p$:

$$\operatorname{Var}(\ln \hat{p}) \approx \frac{1}{p^2} \cdot \frac{p(1-p)}{n} = \frac{1 - p}{np}.$$

Estimating $p$ by $x/n$ gives $(1 - x/n)/x = 1/x - 1/n$.

**The log of the odds.** For $g(p) = \ln[p/(1-p)] = \ln p - \ln(1 - p)$, $g'(p) = 1/p + 1/(1 - p) = 1/[p(1 - p)]$, so

$$\operatorname{Var}\big(\ln \tfrac{\hat{p}}{1 - \hat{p}}\big) \approx \frac{1}{p^2(1-p)^2} \cdot \frac{p(1-p)}{n} = \frac{1}{np(1-p)}.$$

Estimating $p$ by $x/n$ gives $n/[x(n - x)] = 1/x + 1/(n - x)$.

### The Katz interval for the relative risk

The two groups are independent, so the variance of $\ln \widehat{\text{RR}} = \ln \hat{p}_1 - \ln \hat{p}_2$ is the sum of the two variances. Take $x = a$, $n = a + b$ in the exposed group and $x = c$, $n = c + d$ in the unexposed:

$$\operatorname{SE}(\ln \widehat{\text{RR}}) = \sqrt{\frac{1}{a} - \frac{1}{a + b} + \frac{1}{c} - \frac{1}{c + d}}.$$

The $100(1 - \alpha)\%$ interval for the relative risk is then

$$\exp\!\big(\ln \widehat{\text{RR}} \pm z_{1-\alpha/2}\operatorname{SE}\big) = \widehat{\text{RR}} \times e^{\pm z_{1-\alpha/2}\operatorname{SE}}.$$

This is the interval of Katz, Baptista, Azen and Pike (1978).

### Woolf's interval for the odds ratio

Similarly, $\ln \widehat{\text{OR}}$ is the difference of the two log odds, and the variances add:

$$\operatorname{SE}(\ln \widehat{\text{OR}}) = \sqrt{\frac{1}{a} + \frac{1}{b} + \frac{1}{c} + \frac{1}{d}},$$

with the interval $\widehat{\text{OR}} \times e^{\pm z_{1-\alpha/2}\operatorname{SE}}$. Breslow and Day (1980, §4.3) give it as the logit limits, from the normal approximation of Woolf (1955). The formula is symmetric in the four cells. So it is the same whether the table was sampled by exposure (rows) or by outcome (columns), which makes it the interval for case-control studies as well.

### A worked example

Suppose a study samples 200 obese and 200 non-obese adults from the NHANES population and records diabetes. One such sample (seed 7) gave $a = 35$ diabetic among the obese and $c = 16$ among the others, so $b = 165$ and $d = 184$. The risks are $\hat{p}_1 = 0.175$ and $\hat{p}_2 = 0.080$.

*Relative risk.* $\widehat{\text{RR}} = 0.175/0.080 = 2.188$, and $\ln 2.188 = 0.7828$.

$$\operatorname{SE} = \sqrt{\frac{1}{35} - \frac{1}{200} + \frac{1}{16} - \frac{1}{200}} = 0.2847,$$

so the interval for $\ln \text{RR}$ is $0.7828 \pm 1.96 \times 0.2847 = (0.2247,\ 1.3408)$. Exponentiating, the 95% interval for the relative risk is $(1.252,\ 3.822)$.

*Odds ratio.* $\widehat{\text{OR}} = (35 \times 184)/(165 \times 16) = 2.439$, and $\ln 2.439 = 0.8917$.

$$\operatorname{SE} = \sqrt{\frac{1}{35} + \frac{1}{165} + \frac{1}{16} + \frac{1}{184}} = 0.3203,$$

so the interval for $\ln \text{OR}$ is $(0.2641,\ 1.5194)$, and for the odds ratio $(1.302,\ 4.570)$.

Both intervals contain the population values, 1.794 and 2.000, and both exclude 1.

**Check your understanding.** The interval for the log relative risk is symmetric about 0.7828. Is the interval for the relative risk, $(1.252,\ 3.822)$, symmetric about 2.188?

It is not. It extends 0.936 below 2.188 and 1.635 above. Exponentiating stretches the upper end and compresses the lower one, so the asymmetry is inherited from the log scale. It matches the skew of the ratio's sampling distribution, which was the reason for working on the log scale in the first place.

scipy's `relative_risk` and `odds_ratio` (with `kind='sample'`) give the same intervals to the digits shown. Each interval also gives a test. The statistics $\ln \widehat{\text{RR}}/\operatorname{SE} = 2.749$ and $\ln \widehat{\text{OR}}/\operatorname{SE} = 2.784$ are referred to the standard normal. Both are close to the pooled two-proportion statistic $z = 2.848$ of [[comparing-two-proportions|Comparing Two Proportions]], and all give $p$-values below 0.01.

Back to the simulated case-control sample. Its Woolf interval is $2.256 \times e^{\pm 1.96 \times 0.2361} = (1.420,\ 3.583)$, with $\operatorname{SE} = \sqrt{1/86 + 1/56 + 1/64 + 1/94} = 0.2361$. No interval for the relative risk can be computed from it.

### Exact coverage

Both intervals rest on large-sample approximations. How well do they keep their 95% in samples of realistic size? Because the counts in each group are binomial, the actual coverage can be computed exactly, as for the intervals of [[confidence-intervals-for-a-proportion|Confidence Intervals for a Proportion]]. Sum, over every pair of counts $(a, c)$, the probability of that pair whenever its interval contains the true ratio.

A table with a zero cell has no finite log ratio. A common remedy, used here, adds 0.5 to every cell of such a table. The table gives the coverage for $n$ adults per group, at the population risks of obesity and diabetes and at the much smaller risks of adults aged 18 to 39:

| $n$ per group | Katz, all ages | Woolf, all ages | Katz, ages 18–39 | Woolf, ages 18–39 | P(a zero cell), 18–39 |
|---|---|---|---|---|---|
| 25 | 0.980 | 0.972 | 0.999 | 0.999 | 0.853 |
| 50 | 0.969 | 0.964 | 0.995 | 0.995 | 0.636 |
| 100 | 0.957 | 0.953 | 0.985 | 0.985 | 0.334 |
| 200 | 0.954 | 0.954 | 0.974 | 0.974 | 0.099 |
| 400 | 0.951 | 0.951 | 0.970 | 0.970 | 0.010 |
| 1,000 | 0.951 | 0.950 | 0.956 | 0.956 | 0.000 |

At these risks the log intervals err on the side of caution. Their coverage is at or above 95%, approaching it as the samples grow. With rare outcomes they are very conservative until the groups are large. Most small samples then contain few or no cases, and the intervals are very wide.

These results are for two particular pairs of risks and for samples of fixed size per exposure group. They should not be read as a general guarantee.

- With a common outcome and no association, both risks equal to one half, Woolf's interval covers the true odds ratio with probability 0.943 at 50 adults per group and 0.944 at 100, slightly below 95%.
- Breslow and Day (1980, §4.3) report Gart and Thomas's finding that the logit limits for the odds ratio are generally too narrow when calculated from small samples. They describe exact methods for small tables (§4.2), based on the conditional distribution of the table given its margins.

## Adjusting for a confounder

Back to smoking. The [[conditional-probability-and-total-probability|previous article]] found that former smokers have more diabetes than adults who never smoked, and that part of the difference is due to age. In ratio terms:

| Age group | Former: diabetic / total | Never: diabetic / total | RR | OR |
|---|---|---|---|---|
| 18–39 | 6 / 205 | 21 / 1,145 | 1.596 | 1.614 |
| 40–59 | 49 / 300 | 115 / 929 | 1.319 | 1.382 |
| 60 and over | 216 / 677 | 258 / 944 | 1.167 | 1.246 |
| All ages (crude) | 271 / 1,182 | 394 / 3,018 | 1.756 | 1.981 |

The crude relative risk is 1.756, with 95% interval $(1.528,\ 2.019)$. It exceeds the ratio in every age group, because former smokers are concentrated at older ages. A single summary that adjusts for age combines the age-specific tables instead.

The idea is to average the age-specific ratios, with weights that favor the tables carrying the most information. The **Mantel–Haenszel** estimator of a common odds ratio across $K$ tables does this. With $a_k, b_k, c_k, d_k$ the cells and $n_k$ the total of table $k$, it is

$$\widehat{\text{OR}}_{\text{MH}} = \frac{\sum_k a_k d_k/n_k}{\sum_k b_k c_k/n_k}.$$

It is a weighted average of the table odds ratios $a_k d_k/(b_k c_k)$, with weights $b_k c_k/n_k$. Mantel and Haenszel (1959) proposed it. Breslow and Day (1980, §4.4) recommend it for its simplicity, its consistency even with many small tables, and its immunity to zero cells.

The estimator of the same form for the relative risk is

$$\widehat{\text{RR}}_{\text{MH}} = \frac{\sum_k a_k (c_k + d_k)/n_k}{\sum_k c_k (a_k + b_k)/n_k}.$$

It is a weighted average of the table relative risks with weights $c_k(a_k + b_k)/n_k$. To see this, note that each numerator term is the table's relative risk times its weight,

$$\frac{a_k (c_k + d_k)}{n_k} = \frac{a_k/(a_k + b_k)}{c_k/(c_k + d_k)} \cdot \frac{c_k (a_k + b_k)}{n_k},$$

and the denominator is the sum of the weights. The same estimator is computed by `riskratio_pooled` in the `StratifiedTable` class of statsmodels, beside the Mantel–Haenszel odds ratio, `oddsratio_pooled`.

**Check your understanding.** The three age-specific relative risks are 1.596, 1.319 and 1.167. Where can the Mantel–Haenszel relative risk fall: anywhere, including near the crude 1.756, or only within a certain range?

Only between 1.167 and 1.596, since a weighted average with positive weights cannot leave the range of what it averages. For the smoking data,

$$\widehat{\text{OR}}_{\text{MH}} = \frac{128.860}{99.955} = 1.289, \qquad \widehat{\text{RR}}_{\text{MH}} = \frac{167.917}{139.013} = 1.208.$$

Adjusting for age, in three broad groups, removes most of the crude association. The relative risk falls from 1.756 to 1.208, close to the 1.23 found by direct standardization in the previous article. The weights favor the oldest group, which has the most diabetic adults and so the most information.

Three cautions apply. The first two carry over from the previous article.

- The data are cross-sectional, so they cannot show whether smoking preceded diabetes.
- Age is not the only difference between former and never smokers.
- A summary is meaningful only if the ratio is roughly constant across the groups. Here it falls with age, from about 1.6 to 1.2, and reporting the age-specific ratios is more informative than any single number.

Adjusting for several variables at once, continuous ones included, is the work of [[logistic-regression|Logistic Regression]]. Its coefficients are log odds ratios, the measure's most important use today.

## Which measure to report

| Question | Measure |
|---|---|
| How many extra cases does the exposure produce, per person? | Risk difference |
| How many times as likely is the outcome with the exposure? | Relative risk |
| The study sampled by outcome (case-control) | Odds ratio, read as an approximate relative risk only if the outcome is rare |
| The analysis adjusts for several variables (logistic regression) | Odds ratio |

The relative risk is the clearer measure for communicating risk. The risk difference is the one that measures public health impact: a large relative risk for a very rare outcome can mean few extra cases. The odds ratio's advantages are technical:

- it is estimable from every common design;
- it is symmetric in exposure and outcome;
- it is the natural parameter of logistic regression.

When the outcome is common, an odds ratio should not be described as if it were a relative risk, since it always overstates the association.

## Corrections to the course notes

- The unit's notes give the relative risk as $[a/(a+b)]/[c/(c+d)]$, the odds ratio as $ad/bc$, and the standard errors $\sqrt{1/a - 1/(a+b) + 1/c - 1/(c+d)}$ and $\sqrt{1/a + 1/b + 1/c + 1/d}$ of their logarithms. All of these agree with this article.
- They state that the relative risk can be used only in cohort studies or randomized trials. A cross-sectional study estimates it too, as a prevalence ratio; only the case-control design rules it out.
- They state that the odds ratio approximates the relative risk for outcomes below 10%. More precisely, the ratio of the two is $(1 - p_2)/(1 - p_1)$, which depends on both risks. It is 1.125 at a baseline risk of 10% when the exposure doubles the risk.
- Their remark that the odds ratio is invariant to the direction of the outcome is made precise above. Reversing the outcome only inverts it ($1/\text{OR}$), while the relative risk changes to a value that the original relative risk alone does not determine.

The course's formula sheets do not cover this unit.

## Summary

| Quantity | Formula |
|---|---|
| Risks | $p_1 = a/(a + b)$, $p_2 = c/(c + d)$ |
| Relative risk | $\text{RR} = p_1/p_2$ |
| Odds ratio | $\text{OR} = \dfrac{p_1/(1 - p_1)}{p_2/(1 - p_2)} = ad/bc$ |
| Their relation | $\text{OR} = \text{RR}\,(1 - p_2)/(1 - p_1)$; OR farther from 1; close when both risks are small |
| Katz interval | $\widehat{\text{RR}}\, e^{\pm z\sqrt{1/a - 1/(a+b) + 1/c - 1/(c+d)}}$ |
| Woolf interval | $\widehat{\text{OR}}\, e^{\pm z\sqrt{1/a + 1/b + 1/c + 1/d}}$ |
| Case-control | exposure odds ratio = disease odds ratio |
| Mantel–Haenszel | $\widehat{\text{OR}}_{\text{MH}} = \sum a_k d_k/n_k \big/ \sum b_k c_k/n_k$ |

## What we have learned

A $2 \times 2$ table supports three comparisons; for obesity and diabetes, a risk difference of 0.091, a relative risk of 1.794 and an odds ratio of 2.000. The identity $\text{OR} = \text{RR}\,(1 - p_2)/(1 - p_1)$ shows that the odds ratio is always the farther from 1, and that the two agree only for rare outcomes. The odds ratio earns its place through study design: its cross-product form is the same read by rows or by columns, so a case-control study still estimates it, while the naive relative risk reflects the investigator's choice. Both ratios get confidence intervals on the log scale, and Mantel–Haenszel weights adjust them for a confounder.

The next unit, [[screening-and-diagnostic-tests|Screening and Diagnostic Tests]], asks the same questions of a medical test. A test's accuracy is described by conditional probabilities given the true state, and the patient needs the reverse, which Bayes' theorem supplies. Its likelihood ratios turn out to be relative risks of a positive result, with the same log-scale intervals. The unit begins with [[sensitivity-and-specificity|Sensitivity and Specificity]].

## In Python

```python
from scipy.stats.contingency import relative_risk, odds_ratio

a, b, c, d = 35, 165, 16, 184                   # 200 obese, 200 not obese
rr = relative_risk(a, a + b, c, c + d)
print(rr.relative_risk, rr.confidence_interval())        # 2.188, (1.252, 3.822)
orr = odds_ratio([ [a, b], [c, d] ], kind='sample')
print(orr.statistic, orr.confidence_interval())          # 2.439, (1.302, 4.570)
```

scipy's default `kind='conditional'` returns the conditional maximum likelihood estimate of the odds ratio, which differs slightly from $ad/bc$. Every number in this article is computed by `tools/experiments/applied-statistics/relative-risk-and-odds-ratio.py` in the site's repository, from the NHANES files loaded by `probdata.py`; the worked intervals were checked against scipy 1.17.1.

## References

- Breslow, N. E., and Day, N. E. (1980). *Statistical Methods in Cancer Research, Volume I: The Analysis of Case-Control Studies*, §1.1, §2.8 (Estimation of the relative risk from case-control studies), §4.3 (logit limits) and §4.4 (the Mantel–Haenszel estimate). IARC Scientific Publications No. 32. International Agency for Research on Cancer.
- Centers for Disease Control and Prevention (2006). *Principles of Epidemiology in Public Health Practice: An Introduction to Applied Epidemiology and Biostatistics* (3rd ed., updated 2011), Lesson 3, Section 5: Measures of Association. SS1978. Office of Workforce and Career Development, CDC. https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson3/section5.html
- Cornfield, J. (1951). A method of estimating comparative rates from clinical data: Applications to cancer of the lung, breast, and cervix. *Journal of the National Cancer Institute*, 11(6), 1269–1275.
- Doll, R., and Hill, A. B. (1952). A study of the aetiology of carcinoma of the lung. *British Medical Journal*, 2(4797), 1271–1286.
- Katz, D., Baptista, J., Azen, S. P., and Pike, M. C. (1978). Obtaining confidence intervals for the risk ratio in cohort studies. *Biometrics*, 34(3), 469–474.
- Mantel, N., and Haenszel, W. (1959). Statistical aspects of the analysis of data from retrospective studies of disease. *Journal of the National Cancer Institute*, 22(4), 719–748.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: DEMO_J, BPX_J, BPQ_J, BMX_J, DIQ_J and SMQ_J data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- SciPy documentation. `scipy.stats.contingency.relative_risk` and `scipy.stats.contingency.odds_ratio`. https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.contingency.odds_ratio.html
- statsmodels documentation. `statsmodels.stats.contingency_tables.StratifiedTable`. https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.StratifiedTable.html
- Woolf, B. (1955). On estimating the relation between blood group and disease. *Annals of Human Genetics*, 19(4), 251–253.
