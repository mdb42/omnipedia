---
title: Performing Exploratory Data Analysis
summary: A systematic first look at a dataset with many features, worked on 5,533 NHANES 2017-2018 adults joined from ten public files. Tukey's idea of exploratory analysis and how it differs from confirmatory; a routine of six steps (question and provenance, structure, missing values, one column at a time, pairs, groups) with what each step found, among them coded categories that summarize to a meaningless mean, lab results missing in blocks, a waist measurement missing twice as often after 70, values filled in at a detection limit, and a diastolic pressure of 8 mm Hg; and the finding the routine leads to, blood cadmium almost four times as high in current smokers as in people who never smoked. Worked problems show how far the missing values are from independent, how the fill value below a detection limit moves each summary, and how small a correlation is statistically significant among 5,000 adults.
tags: data science, data exploration, exploratory data analysis, EDA, missing data, data quality, pandas, NHANES, Tukey
parent: data-exploration
---

A six-step routine (question and provenance, structure, missing values, single columns, pairs, groups), run on 5,533 NHANES 2017 to 2018 adults, finds what a model fitted at once would miss: race codes averaged into a meaningless mean (3.504), lab results missing in a block of 262 adults with no blood sample, waist missing for 11.3% of adults aged 70 and over against at most 5.8% younger, 357 cadmium values filled in below a detection limit, and a diastolic mean of 8 mm Hg made by a processing rule. Grouping yields a finding robust to the fill: current smokers' median blood cadmium is 3.88 times never smokers' (0.930 against 0.240 µg/L). Each finding is a hypothesis until tested on data not used to find it.

A table of 5,533 adults and 20 columns, joined from ten public files of the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018, arrives ready for analysis: blood pressure, body measurements, five blood tests, smoking and prescription medicines for every adult the survey examined. A first call to `describe()` reports, among other things, that the mean of the race and ethnicity column is 3.504. That number means nothing, because the column holds codes, and the fact that it was computed at all is the first finding of the exploration. Six steps later the same routine has found lab results missing in blocks, a waist measurement that fails twice as often for the oldest adults, hundreds of values that were never measured but filled in, a diastolic blood pressure of 8 mm Hg created by a processing rule, and one strong relationship that no one asked about: blood cadmium is almost four times as high in current smokers as in people who have never smoked.

This article presents a systematic routine for that first look at a dataset with many features, and follows it through the NHANES table step by step. The individual plots it uses are covered in [[visualizing-one-feature|Visualizing Data with One Feature]] and [[visualizing-multiple-features|Visualizing Data with Multiple Features]], the work of repairing what it finds in the Data Wrangling topic ([[introduction-to-data-wrangling|Introduction to Data Wrangling]], [[cleaning-data|Cleaning Data]]), and the methods for unusual values in [[detecting-outliers|Detecting Outliers]].

## What exploratory analysis is

John Tukey gave the activity its name and its program. In *Exploratory Data Analysis* (1977) he compared it to detective work: looking at data to see what they seem to say, with simple arithmetic and many pictures, before, and as a guide to, the formal work of estimating and testing. He contrasted it with **confirmatory** analysis, which tests a hypothesis stated in advance and quantifies the evidence, and he argued that both are needed (Tukey, 1980): exploration without confirmation finds patterns that may be chance, and confirmation without exploration tests the wrong hypotheses on data it has not understood.

In data science practice, exploration has three overlapping aims:

- **Data quality.** Find what is wrong or strange in the data: coding errors, impossible values, missing values and their pattern, artifacts of collection and processing. These are cheap to fix early and expensive to discover after a model is built on them.
- **Structure.** Learn the shapes of the distributions, the relationships among the features and the groups in the data, which decide what transformations, models and summaries are appropriate.
- **Questions.** Produce hypotheses worth testing and questions worth asking of the people who collected the data.

The steps below are a routine, not a recipe. Each step can send the analyst back to an earlier one, and the most useful findings often come from following something odd that a step turned up.

## The data

The table has one row per adult aged 18 or over who was interviewed and examined at an NHANES mobile examination center, 5,533 adults in all. It is built by joining, on the respondent number `SEQN`, the demographics file to nine others: blood pressure (each adult's mean of up to three readings), body measures, glycohemoglobin (HbA1c), total and HDL cholesterol, high-sensitivity C-reactive protein (CRP), blood metals (lead and cadmium), the smoking questionnaire, and the prescription medicines file, reduced to one count per person (National Center for Health Statistics, 2020). NHANES is a complex survey whose [[survey-weights|sampling weights]] would be needed to estimate quantities for the US population; this exploration describes the examined sample itself and ignores the weights, as the other articles on the site do.

## Step 0: the question and the provenance

Before computing anything, two things should be written down. The first is the question, even a vague one ("how do blood pressure, body size and blood markers relate in adults?"), because it decides which columns matter and which findings are interesting. The second is the provenance of every column: who measured it, how, on whom, in what units, and with what codes for refusals, unknown values and values below a laboratory's detection limit. For NHANES this is the codebook of each file, and several findings below are explained, or only explainable, by it. The blood pressure documentation states that a diastolic reading can be zero; the laboratory files state their detection limits and how values below them were filled in; the prescription file warns that it has one row per medicine, not per person, and must be reduced before joining. Exploration without the codebook rediscovers its contents slowly and sometimes wrongly.

## Step 1: structure

**Size and keys.** The table has 5,533 rows and 20 columns. `SEQN` is unique, and every join was checked to be one-to-one (pandas' `merge(..., validate="one_to_one")` raises an error otherwise), so no adult was duplicated or silently dropped by a join. [[enriching-data|Enriching Data]] shows what an unchecked join on a non-unique key can do.

**Types.** pandas reads 13 columns as floating point, 4 as integers, 2 as true or false (the detection-limit flags) and 1 as text (smoking status). The integers are the problem. Sex is stored as 1 and 2, and race and Hispanic origin as six codes from 1 to 7 (5 is unused). `describe()` treats them as numbers and reports a mean race code of 3.504 with standard deviation 1.655, numbers with no meaning, since the codes are labels whose order is arbitrary ([[types-of-numerical-data|Types of Numerical Data]]). Converting such columns to a categorical type, with their labels, before anything else prevents nominal codes from being averaged, correlated or fed to a model as quantities. The race counts are then the right summary: 1,898 non-Hispanic White, 1,283 non-Hispanic Black, 793 non-Hispanic Asian, 752 Mexican American, 519 other Hispanic and 288 other or multiracial adults.

**Units and ranges.** Each numerical column's minimum and maximum, compared with its documented units and a plausible range, catches unit errors and codes for missing values stored as numbers (the "9999" of many files). In this table the special codes were removed during preparation; the ranges are examined in step 3.

## Step 2: missing values

{{figure: missingness.svg | Left: the number of the 5,533 adults missing each numerical column, from none for age to 387 (7.0%) for C-reactive protein. Right: the share missing by age group for four columns. Missingness is roughly flat with age, except for waist circumference, which is missing for 11.3% of adults aged 70 and over against about 5% at younger ages.}}

**How much.** Age is complete; CRP is missing for 387 adults (7.0%), cholesterol and HDL for 357, waist circumference for 349, diastolic pressure for 301, systolic for 286 and body measurements for 89 to 99. Only 4,669 adults, 84.4%, have all fourteen numerical columns. An analysis that silently drops incomplete rows, as many model-fitting functions do, would lose one adult in six.

**Which together.** Missing values in different columns are rarely independent, and their joint pattern often reveals how the data were collected:

- Cholesterol and HDL are missing for exactly the same 357 adults: they come from the same blood specimen and the same laboratory run.
- 262 adults are missing all six laboratory columns, and 396 are missing at least one, so most missing lab values belong to adults who gave no blood sample at all.
- Every adult missing systolic pressure is also missing diastolic, as the protocol requires ("if there is no systolic BP, there can be no diastolic BP"); 15 more have a systolic but no usable diastolic reading, which step 3 explains.
- 266 adults have a height but no waist circumference.

**Who is missing.** Comparing missingness across groups shows whether the complete cases are representative. For systolic pressure, cholesterol and cadmium the share missing varies only between about 3% and 8% across age groups, with no steady trend. Waist circumference is the exception: it is missing for between 4.5% and 5.8% of adults in each age group up to 69, and for 11.3% of those aged 70 and over. The codebook records a reason code but not a reason: of the 349 missing waists, 265 carry the comment "could not obtain" (79 of the 109 among adults 70 and over), and 78 belong to adults with no height or weight either. The documentation adds only that technicians "used their discretion to obtain as many measures as practical for persons who used a wheelchair" (National Center for Health Statistics, 2020). Whatever the cause, an analysis of waist circumference that drops missing values will under-represent the oldest adults. The mechanisms behind missing values and the remedies, from complete-case analysis to imputation, are the subject of [[cleaning-data|Cleaning Data]]; exploration's job is to measure the pattern and ask the question.

## Step 3: one column at a time

The next step looks at every column's distribution, with a summary table and a small plot of each.

{{figure: univariate-grid.svg | Histograms of the fourteen numerical columns, each on its own scale. Age has a tall bar at 80, where everyone 80 and over is recorded; systolic pressure, weight, BMI, HDL and HbA1c are skewed to the right; CRP, cadmium and lead span orders of magnitude and are drawn on log axes (orange), where cadmium shows an isolated bar at its left end; the number of prescription medicines is a count with 41% zeros.}}

| Column | n | Distinct | Mean | Median | SD | Skewness | Min | Max |
|---|---|---|---|---|---|---|---|---|
| age (years) | 5,533 | 63 | 49.8 | 51.0 | 18.6 | −0.06 | 18 | 80 |
| systolic (mm Hg) | 5,247 | 237 | 126.4 | 123.3 | 20.1 | 1.04 | 72.7 | 238.0 |
| diastolic (mm Hg) | 5,232 | 163 | 72.5 | 72.7 | 12.0 | 0.18 | 8.0 | 135.3 |
| height (cm) | 5,444 | 505 | 166.4 | 165.9 | 10.1 | 0.14 | 138.3 | 197.7 |
| weight (kg) | 5,444 | 1,022 | 82.5 | 78.9 | 23.0 | 1.12 | 32.6 | 242.6 |
| BMI (kg/m²) | 5,434 | 409 | 29.7 | 28.5 | 7.4 | 1.26 | 14.2 | 86.2 |
| waist (cm) | 5,184 | 810 | 100.2 | 98.9 | 17.2 | 0.48 | 56.4 | 169.5 |
| HbA1c (%) | 5,261 | 94 | 5.84 | 5.60 | 1.09 | 3.19 | 3.8 | 16.2 |
| cholesterol (mg/dL) | 5,176 | 250 | 186.9 | 183.0 | 41.2 | 0.67 | 76 | 446 |
| HDL (mg/dL) | 5,176 | 107 | 53.2 | 51.0 | 15.6 | 1.31 | 10 | 189 |
| CRP (mg/L) | 5,146 | 1,191 | 4.17 | 1.94 | 8.20 | 7.89 | 0.11 | 182.82 |
| cadmium (µg/L) | 5,264 | 287 | 0.479 | 0.310 | 0.566 | 5.30 | 0.07 | 13.03 |
| lead (µg/dL) | 5,264 | 491 | 1.25 | 0.92 | 1.41 | 9.26 | 0.05 | 42.48 |
| prescription medicines | 5,524 | 22 | 2.30 | 1 | 3.08 | 1.79 | 0 | 22 |

Several things stand out, each a question about how the values came to be.

**Skew and scale.** CRP, lead and cadmium have skewness of 5 to 9 and means far above their medians; on a log scale their skewness falls to 0.35, 0.27 and 0.34. Any analysis of them, from a correlation to a regression, is better done on the logarithms ([[visualizing-one-feature|Visualizing Data with One Feature]] discusses log scales). HbA1c, HDL, BMI, weight and systolic pressure are moderately right-skewed.

**Recording rules.** Age has 63 distinct values: the whole years 18 to 79 and 80, which stands for 80 and over. The histogram's last bar holds 382 adults, against 43 at 79 and 43 at 78. Systolic pressure has only 237 distinct values in 5,247 adults, because the readings are even numbers and the mean of up to three of them takes few values; 35.1% of the means are whole even numbers. HbA1c is reported to one decimal place, so it has 94 values. These are properties of the measurement process, described in [[types-of-numerical-data|Types of Numerical Data]], and they matter for plots (overplotting) and for any method that assumes continuous data.

**Values that were not measured.** On a log axis, cadmium has a separate bar at 0.07 µg/L. The laboratory's detection limit for blood cadmium is 0.100 µg/L, and results below it are recorded as the limit divided by $\sqrt{2}$, 0.0707, which the file stores as 0.07 (National Center for Health Statistics, 2020). 357 adults, 6.8% of those measured, have this filled-in value. They are not 357 people with the same cadmium level; they are people whose level is somewhere below 0.100. Treating the filled value as a measurement understates the uncertainty and can distort a distribution or a model fitted to it. CRP has the same rule, with 12 adults at its filled value, and so does lead, with one. A flag column recording which values are below the limit, which the files provide, should travel with the data.

**Extreme values.** The maxima include a weight of 242.6 kg, a BMI of 86.2, an HbA1c of 16.2%, an HDL of 189 mg/dL, a blood lead of 42.48 µg/dL and a CRP of 182.82 mg/L. All are possible, and the next step for each would be a look at the rest of the person's record. The minimum diastolic pressure is a different case. One adult has a mean diastolic pressure of 8 mm Hg, and 21 have means below 40. The raw readings of the adult at 8 are 0, 0 and 8 mm Hg. The blood pressure documentation says only that a diastolic reading can be zero ([[cleaning-data|Cleaning Data]] discusses these zeros and how a file reader can hide them); in preparing the table, readings of 0 were treated as missing, following the convention of the site's other blood pressure articles, and the mean of the one remaining reading is 8. The value is an artifact of a processing decision interacting with an unusual measurement, and it would not exist under a different rule. [[detecting-outliers|Detecting Outliers]] takes up this case.

**Counts.** The number of prescription medicines is zero for 41.4% of adults, and 199 adults report ten or more, up to 22. A mean of 2.30 describes this distribution poorly; the share with none and the distribution among the others are better summaries.

## Step 4: pairs

With the columns understood one at a time, the next step looks at how they relate, using a correlation heatmap to survey all pairs and scatter plots for the pairs it points to, as described in [[visualizing-multiple-features|Visualizing Data with Multiple Features]]. The strongest correlations in this table are expected: weight, BMI and waist circumference correlate at about 0.9 with one another, systolic pressure with age (0.487) and with diastolic pressure (0.453). Two are informative about the data: the number of prescription medicines correlates with age at 0.506, the strongest relation of age with anything in the table, and with HbA1c at 0.336, a pattern consistent with treatment for diabetes, which this table, holding only a count of medicines, cannot confirm.

The pairs worth a second look are those where Pearson's and Spearman's coefficients ([[correlation-coefficients|Correlation: Pearson, Spearman and Kendall]]) disagree, which flags skew and extreme values. Blood cadmium and blood lead correlate at 0.156 by Pearson's coefficient and 0.358 by Spearman's, a sign that their association is hidden by the long tails of both. The visualization article also found in this table a near-zero correlation hiding a curve (diastolic pressure and age) and a correlation produced entirely by a difference between the sexes (HDL and height). Those findings are the reason a correlation matrix is a map of where to look, not a result.

## Step 5: groups, and a finding

Breaking the distributions down by categorical features (sex, age group, race and ethnicity, smoking) is the last routine step, done with grouped summaries ([[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]]) and grouped plots. For most columns it confirms what is known: blood pressure rises with age and the gap between men and women reverses after 50. For blood cadmium, it turns the isolated bar and the long tail found in step 3 into a finding.

{{figure: cadmium-smoking.svg | Blood cadmium on a log axis for never, former and current smokers, as a percentage of each group. The vertical line in each panel is the group's median; the dotted line is the laboratory's detection limit, and the bar to its left is the value filled in below it. Never smokers have a median of 0.24 µg/L and 9.3% below the limit; current smokers have a median of 0.93 µg/L, and their whole distribution is shifted by about a factor of four.}}

| Smoking status | Adults | Median (µg/L) | Geometric mean | Interquartile range | Below detection limit |
|---|---|---|---|---|---|
| never | 3,128 | 0.240 | 0.245 | 0.160 to 0.390 | 9.3% |
| former | 1,218 | 0.315 | 0.307 | 0.200 to 0.480 | 4.9% |
| current | 918 | 0.930 | 0.903 | 0.570 to 1.440 | 0.7% |

The median blood cadmium of current smokers is 3.88 times that of never smokers, and their geometric mean (the exponential of the mean logarithm, the natural center for a quantity analyzed on a log scale) is 3.68 times as high. Former smokers are only slightly above never smokers. The tail belongs to the smokers: of the 20 highest cadmium values in the table, 19 are current smokers, and above the 95th percentile of 1.45 µg/L, 85.8% are current smokers, against 17.4% of all adults with a cadmium measurement. The filled-in values below the detection limit, conversely, belong almost entirely to non-smokers.

The NHANES laboratory documentation explains the finding: inhaled cigarette smoke is a predominant source of cadmium for smokers, and food is the largest source for non-smokers without occupational exposure (National Center for Health Statistics, 2020). The documentation states that smokers' blood cadmium has been observed to be about twice that of non-smokers; in this sample, comparing current with never smokers, the ratio is closer to four, a difference worth a note but not a surprise, since "smokers" and "non-smokers" can be defined in several ways.

Following the finding one step further shows how exploration generates questions. Among never smokers, cadmium still rises with age (Spearman correlation 0.306), consistent with an element that accumulates in the body over time, and women who never smoked have a higher median than men who never smoked (0.290 against 0.190 µg/L). Neither pattern was looked for, and neither is established by a plot: each is a hypothesis that would need a model with the other variables, and ideally data not used to find it, before it was reported as a result.

## Recording what was found

An exploration ends with a written list, kept with the code that produced it. For this table:

1. Sex and race are coded categories; convert to categorical types before any summary.
2. 15.6% of adults are missing at least one numerical column; lab values are missing in a block of 262 adults with no blood sample; waist is missing for 11.3% of adults 70 and over.
3. CRP, cadmium and lead are close to log-normal in shape (skewness 0.27 to 0.35 after taking logarithms); analyze on log scales.
4. Age is top-coded at 80 (382 adults); blood pressures and HbA1c are recorded on coarse grids.
5. 357 cadmium, 12 CRP values and one lead value are filled in below detection limits; keep the flags.
6. Diastolic means below 40 mm Hg arise from readings of 0 treated as missing; decide on a rule for zeros.
7. Cadmium is strongly related to smoking, and among never smokers to age and sex; a candidate question for a confirmatory analysis.

The list is the bridge to the next stages: items 1 to 6 are cleaning and structuring decisions, item 7 a modeling question.

## Exploration and confirmation

Exploration searches many views of the data for anything interesting, and some of what it finds will be chance. With 14 numerical columns there are 91 pairs, and several group comparisons for each; a few will look striking by luck alone ([[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]]). A pattern found by searching cannot be tested fairly on the same data, because the search has already selected it for looking unusual. The remedies follow Tukey's division of labor: treat exploratory findings as hypotheses, test them on data not used to find them, or set aside a test set at the start and explore only the rest ([[training-validation-and-test-sets|Training, Validation, and Test Sets]]), and report how many things were looked at. A finding as strong and as well explained as the cadmium difference survives such scrutiny easily; the age and sex patterns among never smokers are exactly the kind that need it.

## Other routines, and a common example corrected

Exploratory analysis is often presented as four steps: understand the data, identify relationships, describe shapes, and detect outliers and missing data. The routine here keeps those steps and adds two that such lists leave implicit: recording the question and the provenance of every column before starting, since several findings above can only be interpreted from the codebook, and looking at groups as well as pairs.

**Example (a bimodal distribution that is not).** Body weight or height, pooled over men and women, is a common textbook example of a distribution with two peaks. For height it is not one: a mixture of two groups has two peaks only if their means are far enough apart relative to their spreads, more than twice the common standard deviation for equal groups, and for human height they are not ([[visualizing-one-feature|Visualizing Data with One Feature]] proves the condition and works it out on the NHANES heights). Weight is further still from two peaks in this sample: men average 88.2 kg and women 77.1 kg, a difference of 11.2 kg, or 0.50 of the pooled standard deviation of 22.3 kg, far below the 2 that two equal normal groups would need. Weight is right-skewed (skewness 1.12), so the normal-mixture condition is only a guide for it. The classification of missing values as missing completely at random, at random, or not at random (MCAR, MAR, MNAR) belongs with the remedies and is covered in [[cleaning-data|Cleaning Data]].

## Worked problems

The problems test three judgments the routine makes: that the missing values are not independent, that the cadmium comparison does not depend on how values below the detection limit were filled, and that significance tests cannot sort the correlations of a table this large. The review-pass block of the article's script checks every number.

**Problem 1 (how far missingness is from independent).** If each of the 14 numerical columns were missing independently of the others, with its observed share, how many adults would be complete? Compare with the 4,669 observed.

*Solution.* Under independence a row is complete with probability $\prod_j (1 - p_j)$, where $p_j$ is the share missing in column $j$. The product over the 14 columns is 0.559, so about 3,091 adults would be complete. In fact 4,669 are (84.4%), half again as many. Missing values are concentrated in fewer rows than independence predicts, because they arrive in blocks: no blood sample means six lab columns missing at once, no examination of the body means height, weight, BMI and waist at once. The sharpest case is cholesterol and HDL. Under independence, about 23.0 adults would be missing both; in fact all 357 missing one are missing the other. A missingness pattern this far from independence says that the cause is a step of data collection, which the codebook names, and that a model of missingness column by column would be wrong.

**Problem 2 (does the fill value below the detection limit matter?).** The laboratory reports values below its detection limit of 0.100 µg/L as $0.100/\sqrt{2}$. Recompute the median and geometric mean of blood cadmium for never and current smokers with the fill at $0.100/2$ and at $0.100$, and explain which summaries move.

*Solution.* The median does not move at all: 0.240 µg/L for never smokers and 0.930 for current smokers under every fill. The reason is general. Only 9.3% of never smokers (291 of 3,128) are below the limit, fewer than half, so the median is an order statistic of measured values above 0.100; replacing the filled values by any numbers at or below 0.100 keeps them below the median and leaves its rank and value unchanged. The geometric mean uses every value, so it moves:

| Fill value (µg/L) | Never smokers, geometric mean | Current smokers | Ratio |
|---|---|---|---|
| 0.050 | 0.238 | 0.901 | 3.79 |
| 0.0707 | 0.245 | 0.903 | 3.68 |
| 0.100 | 0.253 | 0.906 | 3.57 |

Across fills from half the limit to the limit itself, the ratio stays between 3.57 and 3.79. A lower fill lowers the never smokers' geometric mean more than the current smokers', because 9.3% of never smokers are filled against 0.7% of current smokers, so the ratio rises as the fill falls. The finding is robust to the fill; a summary of never smokers alone, such as their geometric mean, ranges from 0.238 to 0.253 and should say which fill was used. (The ratio of medians, 3.88, is untouched by the fill.) Methods that treat the values below the limit as censored rather than filled exist for regression on such data; they are a modeling step beyond exploration.

**Problem 3 (how small a correlation is "significant").** With about 5,000 adults, what absolute correlation is significantly different from zero at the 5% level, with and without a Bonferroni correction for the 91 pairs? How many of the 91 Pearson correlations exceed each threshold?

*Solution.* Under the null hypothesis of zero correlation in a normal population, $t = r\sqrt{n - 2}/\sqrt{1 - r^2}$ has the $t$ distribution with $n - 2$ degrees of freedom ([[correlation-coefficients|Correlation: Pearson, Spearman and Kendall]] proves this exact test). Solving for $r$ gives the threshold $|r| > t_c/\sqrt{n - 2 + t_c^2}$, where $t_c$ is the critical value. For $n = 5{,}000$ it is 0.028 at the 5% level and 0.049 at $0.05/91$. Using each pair's own number of adults, 77 of the 91 correlations pass the first threshold and 66 pass the second. Significance therefore sorts almost nothing: a correlation of 0.05, which explains 0.25% of the variance, passes even the corrected test. With samples of this size a correlation matrix is read for the size of each coefficient, as step 4 does, and a test is reserved for a hypothesis stated in advance, as the section on confirmation says.

## Open questions

- **Does the cadmium difference by sex among never smokers survive adjustment?** Women who never smoked have a higher median than men (0.290 against 0.190 µg/L). A regression of log cadmium on sex and age among never smokers, fitted on this cycle and checked on the 2015 to 2016 cycle, would test it as a confirmatory hypothesis.
- **Why is waist circumference "could not obtain" for older adults?** The codebook gives no reason. Cross-tabulating the comment code with other examination fields, such as the body measures comments on other measurements, would show whether the missing waists belong to adults who could not stand.
- **How much does a censored-data model change the cadmium comparison?** Problem 2 brackets the fill. A Tobit or survival-type model of log cadmium with left censoring at the detection limit would give an estimate that uses no fill at all.
- **Do the missingness blocks bias the complete cases?** Comparing the 4,669 complete adults with the 864 incomplete ones on the columns both groups have (age, sex, blood pressure) would measure how unrepresentative a complete-case analysis is.

## Where it leads

A systematic first look at a table follows a routine: write down the question and the provenance, check the structure, measure the missing values and their pattern, look at every column, then pairs, then groups, and record what was found. On the NHANES table the routine found coded categories summarized as numbers, missing values in blocks, a top-coded age, values filled in below detection limits, a processing artifact in diastolic pressure, and one strong relation, cadmium with smoking, robust to how the filled values are treated. Every finding is a hypothesis or a cleaning decision; none is a result until it is tested on data not used to find it. The next article, [[detecting-outliers|Detecting Outliers]], takes up the unusual values that step 3 found and asks how to label them and what to do with them. The repairs belong to [[cleaning-data|Cleaning Data]], and the confirmatory side to the Statistics collection, starting from [[multiple-testing|Multiple Testing]] for the many comparisons an exploration makes.

## In Python

```python
import pandas as pd

adults.shape                                    # (5533, 20)
adults.dtypes.value_counts()
adults["race"] = adults["race"].map(RACE).astype("category")   # RACE: code -> label, from the codebook
adults.describe(include="all").T                # one row per column

adults.isna().sum().sort_values()               # missing per column
adults.isna().value_counts().head()             # most common missingness patterns
adults.groupby(adults.age // 10 * 10)["waist"].apply(lambda s: s.isna().mean())

adults.select_dtypes("number").skew()
adults.hist(bins=40, figsize=(10, 8))           # one histogram per numerical column
adults["sbp"].nunique(), (adults["age"] == 80).sum()

adults.select_dtypes("number").corr(method="spearman")
adults.groupby("smoking")["cadmium"].describe()
```

Every number in this article is computed by `tools/experiments/data-science/exploratory-data-analysis.py` in the site's repository, from the table built by `tools/experiments/data-science/exploredata.py`, which downloads the ten NHANES files, checks each against a SHA-256 hash and reads them with the Applied Statistics helper `statdata.read_xpt()`; the figures are drawn by `tools/figures/exploratory-data-analysis.py`.

## References

- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographics (DEMO_J), Blood Pressure (BPX_J), Body Measures (BMX_J), Glycohemoglobin (GHB_J), Total Cholesterol (TCHOL_J), HDL Cholesterol (HDL_J), High-Sensitivity C-Reactive Protein (HSCRP_J), Lead, Cadmium, Total Mercury, Selenium and Manganese in Blood (PBCD_J), Smoking: Cigarette Use (SMQ_J) and Prescription Medications (RXQ_RX_J) data files and documentation. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Tukey, J. W. (1977). *Exploratory Data Analysis*. Addison-Wesley.
- Tukey, J. W. (1980). We need both exploratory and confirmatory. *The American Statistician*, 34(1), 23–25.
