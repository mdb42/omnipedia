---
title: Relative Risk and the Odds Ratio
summary: The two measures epidemiology uses to compare the risk of disease between exposed and unexposed groups. Risk, risk difference, relative risk, odds and the odds ratio from a 2 x 2 table; the identity OR = RR (1 - p2)/(1 - p1) and why the odds ratio approximates the relative risk only for rare outcomes; cohort, cross-sectional and case-control designs, with proofs that a case-control study estimates the odds ratio and cannot estimate the relative risk, and a simulated case-control study; and which measure to report. Worked on obesity and diabetes among NHANES adults, with worked problems on a second 2 x 2 table and on converting an odds ratio to a relative risk.
tags: statistics, biostatistics, epidemiology, relative risk, risk ratio, odds ratio, case-control study, cohort study, rare disease assumption, prevalence ratio, NHANES
parent: probability
---

With risks $p_1$ among the exposed and $p_2$ among the unexposed, $\text{OR} = \text{RR}\,(1 - p_2)/(1 - p_1)$. So the odds ratio is always farther from 1, and approximates the relative risk only when both risks are small: at a relative risk of 2 it is 2.020 for $p_2 = 0.01$ but 2.250 for $p_2 = 0.10$. The article proves that a case-control study estimates the odds ratio, since the exposure and disease odds ratios are equal, and that no calculation on its data can estimate the relative risk unless the odds ratio is 1. Among 5,107 NHANES adults, obesity gives a diabetes risk difference of 0.091, relative risk 1.794 and odds ratio 2.000; 30 simulated case-control studies recover the odds ratio (median 2.063 with one control per case, 2.043 with three).

Of the 2,099 obese adults in this unit's NHANES population, 432 have been diagnosed with diabetes, a share of 0.2058. Of the 3,008 adults who are not obese, 345 have, a share of 0.1147. The comparison can be stated in three ways:

- obese adults have diabetes 9.1 percentage points more often;
- they have it 1.79 times as often;
- their odds of diabetes are 2.00 times the odds of the others.

All three are correct, and they answer different questions. Which number should a study report, and which can it actually estimate? Both answers depend on the study's design: a study that samples a population or follows exposed and unexposed groups can estimate all three, and a study that starts from the people who have the disease can estimate only the last.

The difference, the first, is the subject of [[comparing-two-proportions|Comparing Two Proportions]], which derives its test and confidence interval. This article treats the two ratios: the **relative risk**, which compares probabilities, and the **odds ratio**, which compares odds. The relative risk is the easier to interpret. The odds ratio is the more useful in practice, for a reason that has to do with how studies are designed. A study that recruits people because they have a disease, and compares them with people who do not, can estimate the odds ratio and cannot estimate the relative risk.

First we define the two measures and derive the identity that connects them, which shows when they are close and when they are not. Then we turn to study designs: we prove that a case-control study recovers the odds ratio and cannot recover the relative risk, and show both by simulation. Finally we say which measure to report. Confidence intervals for the two ratios and adjustment for a confounding variable are in the next article, [[intervals-and-adjustment-for-relative-risk-and-odds-ratio|Intervals and Adjustment for Relative Risks and Odds Ratios]]. The conditional probabilities the article rests on are developed in [[conditional-probability-and-total-probability|Conditional Probability and the Law of Total Probability]].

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

**Example (the ratios for not having diabetes).** The relative risk of diabetes for obese adults is 1.794 and the odds ratio 2.000. For *not* having diabetes the odds ratio is 0.4999, the reciprocal of 2.000, and the relative risk is 0.8971, which is not the reciprocal of 1.794. The odds ratio simply inverts. The odds of not having diabetes are $b/a$ and $d/c$, and their ratio is $bc/ad = 1/\text{OR}$: here 0.4999, the reciprocal of 2.000. The relative risk does not behave this way. The relative risk of not having diabetes is $(1 - p_1)/(1 - p_2) = 0.7942/0.8853 = 0.8971$, not $1/1.794 = 0.5573$. So "obese adults are 1.79 times as likely to have diabetes" and "obese adults are 0.90 times as likely to be free of it" describe the same table.

**Example (a common misstatement: the odds ratio is invariant to the direction of the outcome).** The odds ratio is sometimes said not to change when the outcome is reversed. Precisely, it changes to its reciprocal, $1/\text{OR}$, so the strength of the association it reports is the same in both directions. The relative risk changes to $(1 - p_1)/(1 - p_2)$, a value that the original relative risk alone does not determine: it needs the two risks.

The odds ratio also treats exposure and outcome symmetrically. That property has large practical consequences, and the section on case-control studies proves it.

## How the two ratios are related

Here 2.000 and 1.794 are close but not equal. An odds ratio can be read as a relative risk when the outcome is rare in both groups, and reading it so is a mistake when the outcome is common. One identity shows both.

Dividing the odds ratio by the relative risk,

$$\frac{\text{OR}}{\text{RR}} = \frac{p_1/(1 - p_1)}{p_2/(1 - p_2)} \cdot \frac{p_2}{p_1} = \frac{1 - p_2}{1 - p_1},$$

so

$$\text{OR} = \text{RR} \times \frac{1 - p_2}{1 - p_1}.$$

For obesity and diabetes, $(1 - 0.1147)/(1 - 0.2058) = 1.115$, and $1.794 \times 1.115 = 2.000$. Two consequences follow from the identity.

**The odds ratio is always farther from 1 than the relative risk,** whenever the two risks differ and neither is 0 or 1. If $p_1 > p_2$, then $1 - p_1 < 1 - p_2$, the factor exceeds 1, and $\text{OR} > \text{RR} > 1$. If $p_1 < p_2$, the factor is below 1 and $\text{OR} < \text{RR} < 1$. An odds ratio read as if it were a relative risk therefore always exaggerates the association.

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

**Example (a common misstatement: the odds ratio approximates the relative risk below 10%).** The often-quoted cutoff of 10% leaves an odds ratio 12.5% above the relative risk when the exposure doubles the risk (2.250 against 2 in the table), and more for stronger exposures. The precise statement is the identity: the ratio of the two measures is $(1 - p_2)/(1 - p_1)$, which depends on both risks and not on the baseline risk alone.

The NHANES data show the same pattern. Among adults aged 18 to 39, diagnosed diabetes is rare (3.4% of the obese, 1.2% of the others), and the two ratios nearly agree: $\text{RR} = 2.979$, $\text{OR} = 3.050$. Among adults aged 60 and over, 35% of the obese and 24% of the others have diabetes, and $\text{RR} = 1.487$ while $\text{OR} = 1.754$.

**Example (a common outcome).** More than half of the adults have hypertension. For obesity and hypertension the odds ratio is farther from the relative risk than it is for obesity and diabetes, because both risks are large. The relative risk of hypertension for obese adults is 1.362 and the odds ratio 2.022. For diabetic adults against the others, the relative risk of hypertension is 1.581 and the odds ratio 3.786, more than twice as large.

{{figure: or-over-rr.svg | The ratio of the odds ratio to the relative risk, (1 - p2)/(1 - p1), against the risk p2 in the unexposed group, for relative risks of 1.5, 2 and 3. Notice that all three curves start at 1, where the two measures agree, and rise with the baseline risk, faster for stronger associations. Markers are NHANES comparisons: obesity (O) and diabetes (D) within three age groups and overall, and obesity and diabetes each against hypertension (H). For diabetes in young adults the ratio is 1.02; for diabetes and hypertension it is 2.4.}}

## Study designs and what they can estimate

So far the measures have been properties of a population. A study sees only a sample, and which measures it can estimate depends on how the sample is drawn.

**Cohort and cross-sectional studies.** A cohort study enrolls exposed and unexposed people who do not yet have the outcome and follows them over time. The proportion in each group who develop the outcome estimates $p_1$ and $p_2$ directly, and with them the risk difference, the relative risk and the odds ratio. A cross-sectional study, like NHANES, takes a sample of a population at one time and estimates the prevalence in each exposure group. All three measures are again available, as prevalence measures. Either kind of study may fix the number of exposed and unexposed people in advance, since that does not disturb the proportions within each group.

**Example (a common misstatement: the relative risk needs a cohort study or a trial).** It is sometimes said that the relative risk can be used only in cohort studies or randomized trials. A cross-sectional study estimates it too, as a prevalence ratio: the 1.794 of this article comes from one. Only a design that samples by outcome, the case-control study described next, rules it out.

**Case-control studies.** When the outcome is rare, a cohort large enough to observe many cases would be enormous. A case-control study starts instead from the outcome. It collects people who have the disease (cases) and a comparison group who do not (controls), and then records each person's exposure. Philip Cole's introductory chapter in Breslow and Day (1980, Chapter 1) singles out the investigation of smoking and lung cancer by Doll and Hill (1952) as the prototype of the design.

The investigator chooses how many cases and controls to include. So the proportion of cases in the study says nothing about the risk of disease in the population, and neither do the proportions of cases among the exposed and the unexposed. The design estimates something else: the probability of exposure among cases, $P(E \mid D)$, and among controls, $P(E \mid D^c)$. One measure of disease risk can be recovered from those two probabilities, the odds ratio, as the next section proves.

### The exposure odds ratio equals the disease odds ratio

From the case-control quantities one can form the **exposure odds ratio**: the odds of exposure among cases divided by the odds of exposure among controls. In population terms, with $E$ the exposure and $D$ the outcome,

$$\text{OR}_{\text{exposure}} = \frac{P(E \mid D)/P(E^c \mid D)}{P(E \mid D^c)/P(E^c \mid D^c)}.$$

Here is the plan of the proof: in each odds the two conditional probabilities share a denominator, which cancels, and both odds ratios reduce to the same four joint probabilities.

*Proposition.* Suppose each of the four events $E \cap D$, $E \cap D^c$, $E^c \cap D$ and $E^c \cap D^c$ has positive probability. Then the exposure odds ratio equals the disease odds ratio $\dfrac{P(D \mid E)/P(D^c \mid E)}{P(D \mid E^c)/P(D^c \mid E^c)}$.

*Proof.* By the definition of conditional probability, $P(E \mid D) = P(E \cap D)/P(D)$ and $P(E^c \mid D) = P(E^c \cap D)/P(D)$. In their ratio the common denominator $P(D)$ cancels: $P(E \mid D)/P(E^c \mid D) = P(E \cap D)/P(E^c \cap D)$. Among the controls the common denominator is $P(D^c)$, and $P(E \mid D^c)/P(E^c \mid D^c) = P(E \cap D^c)/P(E^c \cap D^c)$. So

$$\text{OR}_{\text{exposure}} = \frac{P(E \cap D)\,P(E^c \cap D^c)}{P(E^c \cap D)\,P(E \cap D^c)}.$$

For the disease odds ratio the conditioning events are $E$ and $E^c$. The common denominator $P(E)$ cancels in $P(D \mid E)/P(D^c \mid E) = P(D \cap E)/P(D^c \cap E)$, and $P(E^c)$ cancels in $P(D \mid E^c)/P(D^c \mid E^c) = P(D \cap E^c)/P(D^c \cap E^c)$. So the disease odds ratio is

$$\frac{P(D \cap E)/P(D^c \cap E)}{P(D \cap E^c)/P(D^c \cap E^c)} = \frac{P(E \cap D)\,P(E^c \cap D^c)}{P(E \cap D^c)\,P(E^c \cap D)},$$

the same expression. $\square$

In counts, both are $ad/bc$: the cross-product ratio does not care whether the table is read by rows or by columns. In the NHANES population, the odds of obesity are $432/345 = 1.2522$ among diabetic adults and $1{,}667/2{,}663 = 0.6260$ among the others. Their ratio is 2.000, the disease odds ratio exactly.

The consequence is the reason case-control studies work. Sampling cases and controls at different rates multiplies the cases' column of the table by one constant and the controls' column by another. The cross-product ratio is unchanged by either. If a fraction $f$ of the cases and a fraction $g$ of the controls are sampled, the expected counts are $fa$ and $fc$ among the cases and $gb$ and $gd$ among the controls, and

$$\frac{(fa)(gd)}{(gb)(fc)} = \frac{ad}{bc}.$$

Provided cases are sampled without regard to exposure, and controls likewise, the odds ratio in the study estimates the odds ratio in the population. Selection that depends on both exposure and outcome is the common-effect structure that [[confounding-and-causal-diagrams|Confounding and Causal Diagrams]] calls selection bias. And if the disease is rare, that odds ratio is close to the relative risk. So a case-control study can approximate the relative risk after all, indirectly, when the disease is known to be rare.

Breslow and Day (1980, §2.8) attribute this link between case-control and cohort studies to Cornfield (1951). They also stress the condition. If exposed controls are more or less likely to be sampled than unexposed controls, the odds ratio is biased.

The relative risk computed naively from a case-control table has no such protection. That is the share of cases among the exposed divided by the share among the unexposed. In the expected table it is

$$\frac{fa/(fa + gb)}{fc/(fc + gd)},$$

in which $f$ and $g$ do not cancel. Its value depends on the ratio of controls to cases, which the investigator chose.

The failure is not special to the naive ratio. No other calculation on the same data can do better, because the data do not contain the relative risk.

*Proposition.* A case-control study with fixed numbers of cases and controls observes the exposure of each person, so the distribution of its data depends on the population only through $\alpha = P(E \mid D)$ and $\beta = P(E \mid D^c)$. Unless the odds ratio is 1, no estimator computed from such a study can estimate the relative risk.

*Proof.* Write $\pi = P(D)$ for the prevalence of the outcome. By Bayes' theorem,

$$p_1 = P(D \mid E) = \frac{\alpha\pi}{\alpha\pi + \beta(1 - \pi)}, \qquad p_2 = P(D \mid E^c) = \frac{(1 - \alpha)\pi}{(1 - \alpha)\pi + (1 - \beta)(1 - \pi)}.$$

So the relative risk is

$$\frac{p_1}{p_2} = \frac{\alpha}{1 - \alpha} \cdot \frac{(1 - \alpha)\pi + (1 - \beta)(1 - \pi)}{\alpha\pi + \beta(1 - \pi)},$$

which involves $\pi$ as well as $\alpha$ and $\beta$. As $\pi$ tends to 0 it tends to $\alpha(1 - \beta)/[(1 - \alpha)\beta]$, the odds ratio, and as $\pi$ tends to 1 it tends to 1. So when the odds ratio is not 1 the relative risk takes different values at different prevalences. Two populations with the same $\alpha$ and $\beta$ and different $\pi$ give case-control data with exactly the same distribution, yet they have different relative risks, and no function of the data can be close to both. The odds ratio $\alpha(1 - \beta)/[(1 - \alpha)\beta]$ does not involve $\pi$, which is the previous proposition seen from the other side. $\square$

For obesity and diabetes, $\alpha = 432/777 = 0.5560$ and $\beta = 1{,}667/4{,}330 = 0.3850$. With those two values, prevalences of 0.01, 0.05, 0.1521 (the NHANES value) and 0.30 give relative risks of 1.986, 1.930, 1.794 and 1.618, all with the odds ratio 2.000. The approach of the relative risk to the odds ratio as the prevalence falls is the rare-disease approximation again.

### A simulated case-control study

The proof says what should happen. A simulation shows it. Draw 150 diabetic adults and 150 non-diabetic adults at random from the NHANES population and record whether each is obese. One such sample (seed 7) gave:

| | Cases (diabetic) | Controls |
|---|---|---|
| Obese | 86 | 56 |
| Not obese | 64 | 94 |

The odds of obesity are $86/64 = 1.344$ among the cases and $56/94 = 0.5957$ among the controls. So the odds ratio is $1.344/0.5957 = 2.256$, against the population value of 2.000. The naive "relative risk" is $(86/142)/(64/158) = 1.495$.

**Example (three controls per case).** Suppose the study keeps its 150 cases but recruits three controls per case, 450 in all. The odds ratio stays where it was, apart from sampling error, and the naive ratio rises. Tripling the controls' column leaves $ad/bc$ unchanged in the expected table. Adding controls makes the cases a smaller share of each row, and as two shares become small, their ratio approaches the odds ratio, by the rare-disease argument above. Repeating each study 30 times with different random samples agrees with both statements:

| Design | Odds ratio: median (IQR) | Naive "relative risk": median (IQR) |
|---|---|---|
| 150 cases, 150 controls | 2.063 (1.856 to 2.255) | 1.427 (1.363 to 1.497) |
| 150 cases, 450 controls | 2.043 (1.873 to 2.225) | 1.701 (1.594 to 1.817) |
| Population | 2.000 | relative risk 1.794 |

The odds ratio estimates scatter around the population value under both designs. The naive ratio estimates neither population ratio, and it moves with the number of controls. In the expected tables of the two designs it is 1.409 and 1.675. Its value is set by the study design, not by the population.

{{figure: case-control.svg | Estimates from 30 simulated case-control studies of obesity and diabetes in the NHANES population, with one or three controls per case. Notice that the odds ratios (blue) center on the population odds ratio, 2.00 (dashed), whichever ratio of controls is chosen. The naive relative risks (orange) mostly fall below the population relative risk, 1.79 (dotted), and shift when the number of controls changes. White bars mark medians.}}

## Intervals and adjustment

A study reports an estimate of a ratio, and an estimate needs a confidence interval. [[intervals-and-adjustment-for-relative-risk-and-odds-ratio|Intervals and Adjustment for Relative Risks and Odds Ratios]] derives the standard ones on the logarithmic scale: the Katz interval for the relative risk and Woolf's interval for the odds ratio. Woolf's formula is symmetric in the four cells, so it serves a case-control table as well, and for the simulated sample above it gives $(1.420,\ 3.583)$ around the estimate 2.256. The same article adjusts a comparison for a confounder with the Mantel–Haenszel estimators: for former against never smokers the relative risk falls from 1.756 to 1.208 after adjustment for age, and [[survey-weights|Survey Weights and the Horvitz–Thompson Estimator]] recomputes the crude ratio with the survey's weights. The theory of that adjustment, down to matched case-control pairs, is in [[mantel-haenszel-test|The Mantel–Haenszel Test]].

## Which measure to report

| Question | Measure |
|---|---|
| How many extra cases does the exposure produce, per person? | Risk difference |
| How many times as likely is the outcome with the exposure? | Relative risk |
| The study sampled by outcome (case-control) | Odds ratio, read as an approximate relative risk only if the outcome is rare |
| The analysis adjusts for several variables (logistic regression) | Odds ratio |

The relative risk is the clearer measure for communicating risk. The risk difference is the one that measures public health impact: a large relative risk for a very rare outcome can mean few extra cases. [[effect-sizes|Effect Sizes and Standardized Differences]] treats these measures as effect sizes, with the conversions of an odds ratio to a standardized difference and why they fail when spreads differ. The odds ratio's advantages are technical:

- it is estimable from every common design;
- it is symmetric in exposure and outcome;
- it is the natural parameter of logistic regression. (With the log or identity link in place of the logit, a regression estimates adjusted relative risks or risk differences instead; [[link-functions|Link Functions and the Structure of a Generalized Linear Model]] compares the choices.)

When the outcome is common, an odds ratio should not be described as if it were a relative risk, since it always overstates the association. An odds ratio common to the levels of a risk factor that is independent of the exposure can also change when that factor is left out of the analysis, with no confounding at all, while a common relative risk or risk difference does not; [[cox-proportional-hazards-model|The Cox Proportional Hazards Model]] (section "Non-collapsibility: omitting an independent covariate") gives an example and shows that the hazard ratio behaves the same way.

## Summary

| Quantity | Formula |
|---|---|
| Risks | $p_1 = a/(a + b)$, $p_2 = c/(c + d)$ |
| Relative risk | $\text{RR} = p_1/p_2$ |
| Odds ratio | $\text{OR} = \dfrac{p_1/(1 - p_1)}{p_2/(1 - p_2)} = ad/bc$ |
| Their relation | $\text{OR} = \text{RR}\,(1 - p_2)/(1 - p_1)$; OR farther from 1; close when both risks are small |
| Case-control | exposure odds ratio = disease odds ratio |

## Worked problems

These problems are posed on the unit's own data: tables of the 5,107 NHANES adults and the simulated samples that the article's script draws from them. Each is solved from the results above; none is taken from the course text. The script recomputes every number: every number in this article is computed by `tools/experiments/applied-statistics/relative-risk-and-odds-ratio.py` in the site's repository, from the NHANES files loaded by `probdata.py`.

**Problem 1.** Take hypertension as the exposure and diagnosed diabetes as the outcome. Of the 2,783 adults with hypertension 615 have diabetes, and of the 2,324 without hypertension 162 have. Find the risk difference, the relative risk and the odds ratio, check the identity that links the two ratios, and find both ratios for the outcome "no diabetes."

The table is $a = 615$, $b = 2{,}783 - 615 = 2{,}168$, $c = 162$, $d = 2{,}324 - 162 = 2{,}162$.

*Risks.* $p_1 = 615/2{,}783 = 0.2210$ and $p_2 = 162/2{,}324 = 0.0697$. The risk difference is $0.2210 - 0.0697 = 0.1513$, and the relative risk is $0.2210/0.0697 = 3.170$ (from the unrounded risks).

*Odds.* The odds of diabetes are $615/2{,}168 = 0.2837$ with hypertension and $162/2{,}162 = 0.0749$ without, so

$$\text{OR} = \frac{615 \times 2{,}162}{2{,}168 \times 162} = \frac{1{,}329{,}630}{351{,}216} = 3.786.$$

*The identity.* $(1 - p_2)/(1 - p_1) = 0.9303/0.7790 = 1.1942$, and $3.170 \times 1.1942 = 3.786$. The odds ratio is 19% larger than the relative risk, because the risk in the exposed group, 22%, is not small.

*The reversed outcome.* The relative risk of not having diabetes is $(1 - p_1)/(1 - p_2) = 0.7790/0.9303 = 0.8374$. It is not the reciprocal of 3.170, which is 0.3154. The odds ratio of not having diabetes is $bc/(ad) = 1/3.786 = 0.2641$.

**Problem 2.** (a) Show that $\text{RR} = \text{OR}/(1 - p_2 + p_2\,\text{OR})$, where $p_2$ is the risk in the unexposed group. (b) Check the formula on obesity and diabetes in the population. (c) Apply it to the odds ratio 2.256 of the article's first case-control sample, taking the baseline risk 0.1147 from the population.

(a) Write $o_2 = p_2/(1 - p_2)$ for the odds in the unexposed group. The odds in the exposed group are $\text{OR} \cdot o_2$, so by the conversion from odds to probability,

$$p_1 = \frac{\text{OR} \cdot o_2}{1 + \text{OR} \cdot o_2} = \frac{\text{OR} \cdot p_2}{(1 - p_2) + \text{OR} \cdot p_2},$$

on multiplying the numerator and the denominator by $1 - p_2$. Dividing by $p_2$ gives $\text{RR} = p_1/p_2 = \text{OR}/(1 - p_2 + p_2\,\text{OR})$. The denominator is 1 when $p_2 = 0$ and grows with $p_2$ when $\text{OR} > 1$, which is the rare-disease approximation and its failure in one formula.

(b) With $\text{OR} = 2.0003$ and $p_2 = 0.1147$, the denominator is $1 - 0.1147 + 0.1147 \times 2.0003 = 1.1147$, and $2.0003/1.1147 = 1.7944$, the population relative risk.

(c) With $\widehat{\text{OR}} = 2.256$, the denominator is $0.8853 + 0.1147 \times 2.256 = 1.1440$, and the implied relative risk is $2.256/1.1440 = 1.972$. A case-control study cannot supply $p_2$, so this conversion needs a baseline risk from another source. The result is above the population value 1.794 because this sample's odds ratio, 2.256, is above the population's 2.000. The formula converts the measure; it does not remove the sampling error.

## What we have learned

A $2 \times 2$ table supports three comparisons; for obesity and diabetes, a risk difference of 0.091, a relative risk of 1.794 and an odds ratio of 2.000. The identity $\text{OR} = \text{RR}\,(1 - p_2)/(1 - p_1)$ shows that the odds ratio is always the farther from 1, and that the two agree only for rare outcomes. The odds ratio earns its place through study design: its cross-product form is the same read by rows or by columns, so a case-control study still estimates it, while the naive relative risk reflects the investigator's choice, and no calculation on case-control data can recover the relative risk.

The next article, [[intervals-and-adjustment-for-relative-risk-and-odds-ratio|Intervals and Adjustment for Relative Risks and Odds Ratios]], gives both ratios confidence intervals on the log scale and adjusts them for a confounder with Mantel–Haenszel weights. It closes the unit.

## References

- Breslow, N. E., and Day, N. E. (1980). *Statistical Methods in Cancer Research, Volume I: The Analysis of Case-Control Studies*. IARC Scientific Publications No. 32. International Agency for Research on Cancer.
- Centers for Disease Control and Prevention (2006). *Principles of Epidemiology in Public Health Practice: An Introduction to Applied Epidemiology and Biostatistics* (3rd ed., updated 2011), Lesson 3, Section 5: Measures of Association. SS1978. Office of Workforce and Career Development, CDC. https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson3/section5.html
- Cornfield, J. (1951). A method of estimating comparative rates from clinical data: Applications to cancer of the lung, breast, and cervix. *Journal of the National Cancer Institute*, 11(6), 1269–1275.
- Doll, R., and Hill, A. B. (1952). A study of the aetiology of carcinoma of the lung. *British Medical Journal*, 2(4797), 1271–1286.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: DEMO_J, BPX_J, BPQ_J, BMX_J, DIQ_J and SMQ_J data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
