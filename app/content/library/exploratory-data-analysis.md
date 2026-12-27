---
title: Performing Exploratory Data Analysis
summary: A first look at a table with many features, on 5,533 NHANES 2017–2018 adults joined from ten public files. Why a pattern found by looking is a lead, not a result; a routine of six steps (question and provenance, structure, missing values, single columns, pairs, groups), each with what its summary hides and the check that reveals it: race codes averaged, lab results missing in blocks, waist missing twice as often from 70, values filled in below detection limits, a diastolic mean of 8 mm Hg; then current smokers' median blood cadmium, 3.88 times never smokers'. Worked problems test missingness, the fill value and correlation significance.
tags: data science, data exploration, exploratory data analysis, EDA, missing data, data quality, pandas, NHANES, Tukey
parent: data-exploration
---

On 5,533 NHANES 2017–2018 adults joined from ten public files, a six-step routine (question and provenance, structure, missing values, single columns, pairs, groups) finds what the summaries hide: race codes averaged into a mean of 3.504, which renumbering the groups changes to 2.562; 262 adults missing all six laboratory results; waist missing for 11.3% of adults aged 70 and over against 4.5% to 5.8% younger; 357 cadmium values filled in below a detection limit, which no summary in the column table marks; a diastolic mean of 8 mm Hg made by a processing rule. Current smokers' median blood cadmium is 3.88 times never smokers' (0.930 against 0.240 µg/L) under every fill tried, in the direction the survey's documentation states. Limits: one cycle, unweighted; blood pressure from the first three reading columns; every pattern was found by looking and is a lead until tested on other data.

A table of 5,533 adults and 20 columns, joined from ten public files of the National Health and Nutrition Examination Survey (NHANES) of 2017–2018, arrives looking ready for analysis: blood pressure, body measurements, five blood tests, smoking and prescription medicines for every adult the survey examined. A first call to pandas' `describe()` reports, among other things, that the race and Hispanic origin column has a mean of 3.504 and a standard deviation of 1.655. The number describes nothing. The column holds six codes, 1, 2, 3, 4, 6 and 7 (5 is unused), that name groups of people, and numbering the same groups 1 to 6 in order of size, a choice no more arbitrary than the survey's, gives a mean of 2.562 for exactly the same adults. No error was raised at any point: the codes are integers, and `describe()` summarizes integers.

**Exploratory data analysis** is the first systematic look at a dataset before any model is fitted to it: what each column holds and how it was recorded, which values are missing and in what pattern, what shapes the distributions take, how the columns relate, and what is wrong. Donoho (2017, §8.1) credits John Tukey with coining the term, cites Tukey's *Exploratory Data Analysis* (1977) as the original research on it (§8.5), and describes exploration as work "to sanity-check its most basic properties, and to expose unexpected features". Its failures are silent in the way the race mean is. Every summary and every display hides something, so each step below pairs a summary with the check or second display that reveals what it hides, and says what that check can still miss. Exploration also looks at one table many times, so what it finds is a hypothesis generated from the data, which the same data cannot fairly test.

This page assumes the plots of [[visualizing-one-feature|Visualizing Data with One Feature]] and [[visualizing-multiple-features|Visualizing Data with Multiple Features]] and the grouped summaries of [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]]. It is the collection's home of the routine of exploration and of missing-value patterns read as evidence of how data were collected; the mechanisms behind missing values and the remedies for them are at home in [[cleaning-data|Cleaning Data]], and unusual values in [[detecting-outliers|Detecting Outliers]]. It follows the NHANES 2017–2018 documentation of the ten files (National Center for Health Statistics, 2020) and, on exploration against confirmation, Nosek et al. (2018). Numbers not credited to a source or another page are computed and asserted by `tools/experiments/data-science/exploratory-data-analysis.py` in the site's repository, run on 27 December 2026 with Python 3.13.5, pandas 2.2.3, NumPy 2.2.5 and SciPy 1.15.2.

## Exploration and confirmation

Exploration generates hypotheses; confirmation tests them on data that did not suggest them. Nosek et al. (2018) describe the two modes as postdiction, which uses data already in hand "to generate hypotheses about why something occurred", and prediction, which acquires data "to test ideas about what will occur". Mistaking a postdiction for a prediction is "circular reasoning––generating a hypothesis based on observing data, and then evaluating the validity of the hypothesis based on the same data". The reason is mechanical. A pattern noticed while searching many views was selected for looking unusual, and the analyst cannot count the views that would have been examined had the data looked different, so a p-value computed afterwards has, in their words, "unknown diagnosticity" (Nosek et al., 2018, introduction and sections "Mental Constraints on Distinguishing Predictions and Postdictions" and "Standard Tools of Statistical Inference Assume Prediction").

Neither mode is a lesser one: generating postdictions "is vital for discovery of possibilities not yet considered". The remedies keep them apart. One is to split the data before looking: "One part is used for exploratory analysis to develop the models and predictions; the other part is sealed until exploration is complete" (section "Challenge 7: Few a Priori Expectations"; [[training-validation-and-test-sets|Training, Validation, and Test Sets]] does the same for model selection). Another is to treat a first analysis as exploratory and test what it found by running the study again (section "Challenge 5: Many Experiments"). For a public dataset that many people have analyzed, such as NHANES, Nosek et al. add that once others have observed a dataset, there are "inevitable risks for blinding", and ask "Who has observed the data?" (section "Challenge 3: Data Are Preexisting"). The routine below is exploration in this sense throughout, and the section on the cadmium finding says what confirming it would take.

## The NHANES table

The table has one row per adult aged 18 or over who was interviewed and examined at an NHANES mobile examination center (`RIDSTATR` = 2 in the demographics file), 5,533 adults in all. It is built by joining, on the respondent number `SEQN`, the demographics file to nine others: blood pressure, body measures, glycohemoglobin (HbA1c), total and HDL cholesterol, high-sensitivity C-reactive protein (CRP), blood metals (lead and cadmium), the smoking questionnaire, and the prescription medicines file reduced to one count per person (National Center for Health Statistics, 2020). Each adult's systolic and diastolic pressure is the mean of the available readings in the first three reading columns; the examination file also has a fourth column, for the fourth attempt that may be made "If a BP measurement is interrupted or incomplete" (BPX_J, Component Description), which this table does not read. NHANES is a complex survey: the blood pressure file's analytic notes say "Exam sample weights should be used for analyses", and [[survey-weights|Survey Weights and the Horvitz–Thompson Estimator]] shows why. This page describes the examined sample itself and ignores the weights, as the other pages of this part of the collection do, so none of its numbers estimates a quantity for the US population.

## Step 0: the question and the provenance

The first step computes nothing. It writes down two things. One is the question, even a vague one ("how do blood pressure, body size and blood markers relate in adults?"), because it decides which columns matter and which findings count as interesting. The other is the provenance of every column: who measured it, how, on whom, in what units, and with what codes for refusals, unknown values and results below a laboratory's limit of detection. For NHANES this is the documentation of each file, and several findings below can be explained only from it:

- The blood pressure documentation states that systolic and diastolic readings "can be even numbers only", that "If there is no systolic BP, there can be no diastolic BP", and that "Diastolic BP can be zero" (BPX_J, Data Processing and Editing).
- The laboratory files give each analyte's lower limit of detection and say that a result below it was replaced by "the lower limit of detection divided by the square root of 2" (PBCD_J and HSCRP_J, Detection Limits).
- The prescription file warns that `SEQN` "is not a unique identifier" there, because a person has one record per drug, and asks analysts to convert the file to one record per person before merging (RXQ_RX_J, Analytic Notes).
- The demographics file codes every age of 80 and over as 80, because single years beyond it were "a disclosure risk"; the weighted mean age of those participants is 85 (DEMO_J, notes on `RIDAGEYR`).
- The blood metals file states that smokers' blood cadmium levels "have been observed to be about twice as high compared to nonsmokers" (PBCD_J, Component Description).

The last item matters later: the cadmium difference between current and never smokers found in step 5 is one the documentation had already described.

## Step 1: structure

**Size and keys.** The table has 5,533 rows and 20 columns. `SEQN` is unique, and every join was made with pandas' `merge(..., validate="one_to_one")`, which raises an error if either side repeats a key, so no adult was duplicated by a join. [[enriching-data|Enriching Data]] shows what an unchecked join on a repeated key does.

**Types.** pandas reads 13 columns as floating point, 4 as integers, 2 as true or false (the detection-limit flags) and 1 as text (smoking status). The four integer columns are the respondent number, age, sex (1 and 2) and race and Hispanic origin (six codes). `describe()` summarizes all four as quantities, and the mean race code of 3.504 changes to 2.562 when the same six groups are numbered by size: a statistic that moves when nothing about the people moves is a statistic of the labels ([[types-of-numerical-data|Types of Numerical Data]] makes the argument for nominal data). The check is to compare each column's stored type with the type its documentation gives, and to convert coded categories to pandas' categorical type, with their labels, before any summary. What a type check alone cannot see is the difference itself: age, a measurement, and race, a set of labels, are both stored as 64-bit integers, so only the documentation separates them. Once converted, the race column is summarized by counts: 1,898 non-Hispanic White, 1,283 non-Hispanic Black, 793 non-Hispanic Asian, 752 Mexican American, 519 other Hispanic and 288 other or multiracial adults. Smoking status, derived from two questions, is never smoker for 3,301 adults (fewer than 100 cigarettes in their life), former for 1,260 (at least 100 and smoking "not at all" now) and current for 972 (every day or some days) (SMQ_J, `SMQ020` and `SMQ040`).

**Units and ranges.** Each numerical column's minimum and maximum, compared with its documented units and range, catches unit errors and codes for missing values stored as numbers ([[cleaning-data|Cleaning Data]] finds 113 such codes among self-reported weights). No minimum or maximum in the column table of step 3 is such a code, and step 3 examines the ranges.

## Step 2: missing values

{{figure: missingness.svg | Left: the number of the 5,533 adults missing each numerical column, from none for age to 387 (7.0%) for C-reactive protein. Right: the share missing by age group for four columns. Systolic pressure, cholesterol and cadmium stay between 2.7% and 8.0% in every age group with no steady rise or fall; waist circumference is missing for 4.5% to 5.8% of each group up to 69 and for 11.3% of adults aged 70 and over.}}

**How much.** Age is complete. CRP is missing for 387 adults (7.0%), cholesterol and HDL for 357 each, waist circumference for 349, diastolic pressure for 301, systolic pressure for 286 (no reading in the first three columns; 3 of them have a fourth), HbA1c for 272, cadmium and lead for 269, BMI for 99, height and weight for 89 and the medicine count for 9. Only 4,669 adults, 84.4%, have all fourteen numerical columns; an analysis restricted to complete rows (`dropna()`) would lose 864 adults, one in six. Whether those 864 differ from the 4,669 complete adults in age, sex or blood pressure was not measured here.

**Which together.** A count per column hides which columns are missing for the same people, and that pattern often records how the data were collected:

- Cholesterol and HDL are missing for exactly the same 357 adults.
- 262 adults (4.7%) are missing all six laboratory columns, and 396 are missing at least one, so most missing laboratory values belong to adults with no laboratory result at all. The documentation reports that about 95% of examined adults aged 18 and over gave a blood specimen (GHB_J, Analytic Notes), which is consistent with this block.
- Every adult missing systolic pressure is also missing diastolic, as the documentation's rule requires; 15 more have a systolic mean but no diastolic one, and they are exactly the 15 adults whose every diastolic reading in the first three columns is 0, which the table treats as missing (step 3).
- 266 adults have a height but no waist circumference.

The check behind the list is a table of missingness patterns (`df.isna().value_counts()`) or a count of pairs missing together, and Worked problem 1 measures how far the pattern is from what independent columns would give. What it cannot show is why a block is missing: the shared absence of cholesterol and HDL is consistent with a single specimen behind both, but no column in the table records the specimen.

**Who is missing.** The share missing overall hides differences between groups. For systolic pressure, cholesterol and cadmium the share missing varies between 2.7% and 8.0% across six age groups, with no steady rise or fall. Waist circumference is the exception: it is missing for 4.5% to 5.8% of adults in each age group up to 69, and for 11.3% (109 of 961) of those aged 70 and over. The examination file records a comment code but not a reason. Of the 349 missing waists, 265 carry the code "Could not obtain" (79 of the 109 among adults aged 70 and over), and 78 belong to adults with no height or weight either (BMX_J, `BMIWAIST`). The documentation adds only that technicians "used their discretion to obtain as many measures as practical for persons who used a wheelchair", and that values judged unrealistic in review "were deleted from the file" (BMX_J, Eligible Sample; Data Processing and Editing). Why older adults' waists could not be obtained is not recorded, and was not studied here. Whatever the reason, an analysis of waist circumference restricted to measured values under-represents the oldest adults. [[cleaning-data|Cleaning Data]] classifies the mechanisms that produce missing values (completely at random, at random, not at random) and measures what complete cases and imputation do under each; exploration's part is to measure the pattern and ask the question.

## Step 3: one column at a time

Each column next gets a summary row and a small plot.

{{figure: univariate-grid.svg | Histograms of the fourteen numerical columns, each on its own scale. Age, drawn with one bar per year, has a tall bar at its right end, where everyone 80 and over is recorded as 80; systolic pressure, weight, BMI, HDL and HbA1c are skewed to the right; CRP, cadmium and lead span orders of magnitude and are drawn on log axes; the number of prescription medicines is a count with 41% zeros. In the cadmium panel the 357 values filled in below the detection limit form the separate bar at the left end.}}

The table gives, for each column, the number of adults with a value, the number of distinct values (rounded to four decimals), and the usual summaries; skewness is SciPy's `stats.skew` with its default `bias=True`, without the small-sample correction that pandas' `skew()` applies (the script checks that the two differ on every column).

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

Each of the findings below is a question about how the values came to be.

**Skew and scale.** CRP, lead and cadmium have skewness between 5.30 and 9.26 and means well above their medians; the logarithms of all three are nearly symmetric (skewness 0.35, 0.27 and 0.34). On the raw scale a handful of large values dominates every mean, standard deviation and Pearson correlation computed from them, which is why step 4 compares Pearson's coefficient for them with Spearman's and with Pearson's on the logarithms ([[visualizing-one-feature|Visualizing Data with One Feature]] treats log axes). HbA1c, HDL, BMI, weight and systolic pressure are skewed to the right more moderately (1.04 to 3.19).

**Recording rules.** Age has 63 distinct values: every whole year from 18 to 79, and 80, which stands for 80 and over. The last value holds 382 adults, against 43 at 79 and 43 at 78. The mean age of 49.8 therefore understates the sample's true mean by an amount the table cannot recover: the documentation gives the weighted mean age of participants 80 and over as 85, but the individual ages are withheld. Systolic pressure has only 237 distinct values in 5,247 adults, because each reading is an even number and the mean of up to three even numbers takes few values; 1,839 of the means (35.0%) are themselves whole even numbers. HbA1c is reported to one decimal place, so it has 94 values. The count of distinct values is the check that exposes a recording rule; [[types-of-numerical-data|Types of Numerical Data]] describes these rules, and they matter for overplotting and for any method that assumes continuous values.

**Values that were not measured.** For blood cadmium the laboratory's lower limit of detection is 0.100 µg/L, and a result below it was replaced by $0.100/\sqrt{2} = 0.0707$, which the file stores as 0.07 (PBCD_J, Detection Limits; the codebook's range starts at 0.07). 357 adults, 6.8% of those measured, have this filled-in value. They are not 357 people with the same cadmium level; they are people whose level is somewhere below 0.100. CRP follows the same rule with a limit of 0.15 mg/L, stored as 0.11 for 12 adults, and lead with a limit of 0.070 µg/dL, stored as 0.05 for one adult. Summaries computed as if the filled value were measured treat a range as a point, and Worked problem 2 shows which summaries this moves.

A log-axis histogram is the usual second display for such a column. In the histogram grid of this step, which divides each logged column's range into 39 bins of equal ratio (40 edges, from the minimum to the maximum), the 357 filled cadmium values form a bar at the panel's left end, separated from the next bar (89 values) by an empty bin, an isolated spike that marks them. In the same grid CRP's 12 filled values and lead's one also fill the leftmost bin alone, but bins of a dozen and of one are invisible beside bins of hundreds, and no empty bin separates them from measured values. A finer log histogram in [[visualizing-one-feature|Visualizing Data with One Feature]] isolates CRP's 12, yet there too the comment code, not the picture, identifies them; the flag columns the laboratory files provide find every filled value, which is why the flags should travel with the data. A flag says that a value was below the limit, not where below it. The histogram can also fail silently: an earlier drawing of this grid left out all 357 filled values, because the computed lowest bin edge, $10^{\log_{10} 0.07}$, came out as 0.07000000000000002, slightly above the stored minimum, and values outside the edges are not counted. Comparing the bars' total with the column's count (4,907 against 5,264) found it, and the figure script now asserts that total for every panel.

**Extreme values.** The maxima include a weight of 242.6 kg, a BMI of 86.2, an HbA1c of 16.2%, an HDL of 189 mg/dL, a blood lead of 42.48 µg/dL and a CRP of 182.82 mg/L. Each file's review flagged improbable values: the body measures were checked against age and sex percentiles and unrealistic values deleted, and improbable laboratory results "were sent to the performing laboratory for confirmation" (BMX_J, PBCD_J, HSCRP_J and GHB_J, Data Processing and Editing). These values survived that review, and the next step for each would be a look at the rest of the person's record. The minimum diastolic pressure is a different case. One adult has a mean diastolic pressure of 8 mm Hg, and 21 have means below 40, of whom 8 have at least one reading of 0 among the first three and 13 have only low nonzero readings. The raw readings of the adult at 8 are 0, 0 and 8 mm Hg; the table treats readings of 0 as missing, following the convention of the site's other blood pressure pages, so the mean rests on the one reading of 8. Across the 5,533 adults, 83 diastolic readings in the first three columns are 0, in 53 adults; for 15 of them every reading is 0, which is why they have a systolic mean and no diastolic one. The minimum of a column is the summary that exposes such a value, and the raw readings explain it. [[detecting-outliers|Detecting Outliers]] carries this case in full, and [[cleaning-data|Cleaning Data]] explains what a diastolic reading of zero records and how a file reader can hide the zeros.

**Counts.** The number of prescription medicines is zero for 41.4% of adults, and 199 adults report ten or more, up to 22. A mean of 2.30 describes this distribution poorly; the share with none and the distribution among the others describe it better. The count is the file's `RXDCOUNT`, which includes medicines whose name the participant refused or did not know and leaves out prescription supplements, so it "does not provide a comprehensive count of all prescription products" (RXQ_RX_J, Analytic Notes).

**Example (two peaks that are not there).** Pooling men and women seems as if it should give body weight two peaks, one for each sex. It does not, and the reason is quantitative. An equal mixture of two normal distributions with a common standard deviation $\sigma$ has two peaks only if the means differ by more than $2\sigma$; [[visualizing-one-feature|Visualizing Data with One Feature]] proves the condition and finds that NHANES heights, whose sexes differ by 1.87 pooled standard deviations, fall short of it. Weight falls much further short: men average 88.2 kg and women 77.1 kg, a difference of 11.2 kg, or 0.50 of the pooled within-sex standard deviation of 22.3 kg. Weight is skewed to the right (skewness 1.12), so the normal-mixture condition is only a guide for it.

## Step 4: pairs

A correlation heatmap surveys all 91 pairs of the fourteen numerical columns, and scatter plots follow for the pairs it points to ([[visualizing-multiple-features|Visualizing Data with Multiple Features]]). The strongest Pearson correlations are expected ones: weight, BMI and waist circumference correlate at 0.894 to 0.905 with one another, and systolic pressure with age (0.487) and with diastolic pressure (0.453). One is informative about the data: the number of prescription medicines correlates with age at 0.506, more strongly than any other column does with age, and with HbA1c at 0.336, a pattern consistent with treatment for diabetes that this table, holding only a count of medicines, cannot confirm.

**Pearson against Spearman.** Pearson's coefficient measures straight-line association on the raw values; Spearman's is Pearson's coefficient of the ranks, so long tails do not dominate it ([[correlation-coefficients|Correlation: Pearson, Spearman and Kendall]]). Where the two disagree, the relation is not a straight line on the raw values, often because a long tail dominates Pearson's coefficient. Over the 91 pairs, 12 differ by more than 0.1, Spearman's being the larger in size in every one, and every one of the 12 involves CRP, lead, cadmium or HbA1c, the four most skewed columns. The largest gap is age and blood lead, 0.244 by Pearson's coefficient and 0.486 by Spearman's. Blood cadmium and blood lead correlate at 0.156 by Pearson's coefficient and 0.358 by Spearman's; on the log scale step 3 chose for them, Pearson's coefficient is 0.349, close to the rank correlation. The comparison is a cheap check for tails across all pairs at once.

**What both coefficients hide.** A rank correlation measures monotone association only, and a correlation of either kind can be made by a grouping. [[visualizing-multiple-features|Visualizing Data with Multiple Features]] finds both in this survey: diastolic pressure and age have a Pearson correlation of 0.035 and a Spearman correlation of 0.040, yet a quadratic in age explains 13.7% of the variance of diastolic pressure, which rises to a peak at age 50 and falls after it; and HDL cholesterol and height have a pooled correlation of −0.194 that is 0.006 among men and 0.035 among women, produced by the difference between the sexes. The scatter plot reveals the first and a grouped scatter plot the second. A correlation matrix is a map of where to look, not a result.

## Step 5: groups, and the cadmium finding

Breaking the distributions down by categorical features (sex, age group, race and ethnicity, smoking) is the last routine step, done with grouped summaries and grouped plots. For blood pressure it reproduces what other pages report: systolic pressure rises with age (correlation 0.487 in step 4), and in [[visualizing-multiple-features|Visualizing Data with Multiple Features]] women's mean systolic pressure is above men's in the age groups of the 50s, 60s and 70 and over, by 1.6, 1.2 and 7.0 mm Hg, after being below it at younger ages. For blood cadmium, grouping by smoking locates most of the long tail found in step 3 in one group.

{{figure: cadmium-smoking.svg | Blood cadmium on a log axis for never, former and current smokers, as a percentage of each group. The vertical line in each panel is the group's median; the dotted line is the laboratory's detection limit, and the bar to its left is the value filled in below it. Never smokers have a median of 0.24 µg/L and 9.3% below the limit; current smokers have a median of 0.93 µg/L, and their quartiles lie 3.56 and 3.69 times never smokers'.}}

The table gives, for the 5,264 adults with a cadmium result, each smoking group's size, median, geometric mean (the exponential of the mean logarithm, the natural center for a quantity read on a log scale), interquartile range and share below the detection limit, with filled values as stored.

| Smoking status | Adults | Median (µg/L) | Geometric mean | Interquartile range | Below detection limit |
|---|---|---|---|---|---|
| never | 3,128 | 0.240 | 0.245 | 0.160 to 0.390 | 9.3% |
| former | 1,218 | 0.315 | 0.307 | 0.200 to 0.480 | 4.9% |
| current | 918 | 0.930 | 0.903 | 0.570 to 1.440 | 0.7% |

The median blood cadmium of current smokers is 3.88 times that of never smokers, their geometric mean 3.68 times, and their lower and upper quartiles 3.56 and 3.69 times: the quartiles move with the center. Former smokers' median (0.315) lies between the two, nearer never smokers'; that comparison was not tested here. The tail belongs to the current smokers: 19 of the 20 highest cadmium values are theirs, and above the 95th percentile of 1.45 µg/L, 85.8% of adults are current smokers, against 17.4% of all adults with a cadmium result. The filled values belong to the others: of the 357 adults below the limit, 291 never smoked, 60 are former smokers and 6 are current smokers.

**Two checks on the comparison.** The first is the fill. Medians and quartiles are untouched by any fill value at or below the limit, because fewer than a quarter of each group is filled (at most 9.3%), and Worked problem 2 recomputes the geometric means with the fill at half the limit and at the limit itself: the ratio stays between 3.57 and 3.79. The second is age, which differs between groups and with which cadmium rises among never smokers (below). Current and never smokers have nearly the same mean age (47.4 and 47.5 years), so a difference in mean age cannot account for the difference between them; former smokers average 58.5. An age-stratified comparison was not made. Other differences between the groups, in sex, diet or occupation, were not examined.

**Against the documentation.** The blood metals documentation states that "Occupational exposure is the most common cause of elevated cadmium levels", which this table cannot check because it records no occupation (one of the 20 highest values is not a current smoker's). It names inhaled cigarette smoke as "a predominant source of exposure in smokers" and, for nonsmokers not exposed at work, food as "the largest source of exposure"; it gives smokers' levels as observed to be "about twice as high compared to nonsmokers", without saying in which population or by which measure (PBCD_J, Component Description). In this sample the ratio is well above two under either reading of "nonsmokers": 3.88 against never smokers, and 3.58 by medians (3.46 by geometric means) against never and former smokers together, whose median is 0.260 µg/L. The documentation's figure cannot be compared further without its source.

**Leads among never smokers.** Following the finding one step further shows how exploration generates questions. Among never smokers, cadmium rises with age (Spearman correlation 0.306), which on the site's reading is consistent with the documentation's statement that with chronic exposure cadmium accumulates in the body; and women who never smoked have a higher median than men who never smoked (0.290 against 0.190 µg/L). The women are also older on average (48.5 against 46.0 years, 1,890 women and 1,238 men), so part of the sex difference may be age, which was not separated here. Neither pattern was looked for, and neither is established by a grouped summary.

## How far a finding from exploration goes

The cadmium difference was found the way exploration finds things, by looking. Steps 2 to 5 computed 91 Pearson and 91 Spearman correlations, missingness by age group, and blood cadmium by smoking status and, among never smokers, by sex and age; the script does not record how many displays were looked at before the smoking comparison was chosen, and [[multiple-testing|Multiple Testing]] treats what such selection does to p-values. Two things make this finding stronger than a pattern found by searching. Its direction is stated in the survey's documentation, which step 0 reads and which does not rest on these summaries, so the direction is a documented expectation that the data match rather than a pattern the search produced. And its size, a shift by a factor of 3.56 to 3.88 across the quartiles and medians of 918 and 3,128 adults, is large beside the fill's effect on it (Worked problem 2). Its size relative to the documentation's "about twice", and the age and sex patterns among never smokers, are postdictions in Nosek et al.'s sense.

Confirming any of them would need a test stated before the data that test it are seen: for example, a regression of log cadmium on sex and age among never smokers, specified on this cycle and run on the 2015–2016 cycle's blood metals file (PBCD_I), whose documentation describes the same fill rule. Such a test was not run here. A model that treats values below the limit as censored, rather than filled, would remove the fill from the comparison entirely; it was not fitted here either.

## Recording what was found

An exploration ends with a written list, kept with the code that produced it. For this table:

1. Sex and race are coded categories; convert them to categorical types before any summary.
2. 864 adults (15.6%) are missing at least one numerical column; 262 are missing all six laboratory columns; waist is missing for 11.3% of adults aged 70 and over, most coded "Could not obtain".
3. CRP, cadmium and lead are nearly symmetric on log scales (skewness 0.27 to 0.35); summarize and correlate them there.
4. Age is top-coded at 80 (382 adults); blood pressures and HbA1c are recorded on coarse grids.
5. 357 cadmium values, 12 CRP values and one lead value are filled in below detection limits; keep the flags, and check that every histogram's bars add up to its column's count.
6. Of the 21 diastolic means below 40 mm Hg, 8 involve a reading of 0 treated as missing, and 15 adults have only zeros; decide on a rule for zeros, and look at the other 13 low means reading by reading.
7. Cadmium is strongly related to smoking in the direction the documentation states, and among never smokers to age and sex; candidate hypotheses for a confirmatory analysis on other data.

Items 1 to 6 are cleaning and structuring decisions, which [[cleaning-data|Cleaning Data]] and [[structuring-data|Structuring Data]] carry out; item 7 is a modeling question.

## Terms used on this page

- **Exploratory analysis**: looking at data to learn what they hold and to generate hypotheses; its findings are postdictions in the sense of Nosek et al. (2018).
- **Confirmatory analysis**: a test of a hypothesis stated before the data that test it are seen.
- **Lower limit of detection**: the concentration below which the laboratory reports no measured value; NHANES stores the limit divided by $\sqrt{2}$ instead and sets a flag.
- **Fill value**: the number stored in place of a result below the limit (0.07 µg/L for cadmium here).
- **Top-coding**: recording every value above a threshold as the threshold (age 80 here).
- **Missingness pattern**: which columns are missing together in each row.
- **Geometric mean**: the exponential of the mean of the logarithms.

## Worked problems

The problems test three judgments the routine makes: that the missing values are not independent, that the cadmium comparison does not depend on how values below the detection limit were filled, and that significance tests cannot sort the correlations of a table this large. The script computes and asserts every number in them.

**Problem 1 (how far missingness is from independent).** If each of the 14 numerical columns were missing independently of the others, with its observed share, how many adults would be complete? Compare with the 4,669 observed.

*Solution.* Under independence a row is complete with probability $\prod_j (1 - p_j)$, where $p_j$ is the share missing in column $j$. The product over the 14 columns is 0.559, so about 3,091 adults would be complete. In fact 4,669 are (84.4%), half again as many. Missing values are concentrated in fewer rows than independence predicts, because they arrive in blocks: 262 adults lack all six laboratory columns, and 78 of the 349 missing waists belong to adults with no height or weight either. The sharpest case is cholesterol and HDL. Under independence about 23.0 adults would be missing both; in fact all 357 missing one are missing the other. A pattern this far from independence points to a step of data collection as the cause, and a model that treats the columns as missing independently would be wrong.

**Problem 2 (does the fill value below the detection limit matter?).** The laboratory reports values below its detection limit of 0.100 µg/L as $0.100/\sqrt{2}$. Recompute the median and geometric mean of blood cadmium for never and current smokers with the fill at $0.100/2$ and at $0.100$, and explain which summaries move.

*Solution.* The median does not move at all: 0.240 µg/L for never smokers and 0.930 for current smokers under every fill. The reason holds whenever fewer than half of a group is below the limit. Only 9.3% of never smokers (291 of 3,128) are below it, so the median is a measured value above 0.100; replacing the filled values by any numbers at or below 0.100 keeps them below the median and leaves its rank and value unchanged. The same holds for current smokers (0.7% below). The geometric mean uses every value, so it moves (the middle row uses 0.0707, the unrounded fill):

| Fill value (µg/L) | Never smokers, geometric mean | Current smokers | Ratio |
|---|---|---|---|
| 0.050 | 0.238 | 0.901 | 3.79 |
| 0.0707 | 0.245 | 0.903 | 3.68 |
| 0.100 | 0.253 | 0.906 | 3.57 |

Across fills from half the limit to the limit itself, the ratio stays between 3.57 and 3.79. A lower fill lowers the never smokers' geometric mean more than the current smokers', because 9.3% of never smokers are filled against 0.7% of current smokers, so the ratio rises as the fill falls. Over this range of fills the comparison holds; a summary of never smokers alone, such as their geometric mean, ranges from 0.238 to 0.253 and should say which fill was used. The ratio of medians, 3.88, is untouched by any fill at or below the limit.

**Problem 3 (how small a correlation is "significant").** With about 5,000 adults, what absolute correlation is significantly different from zero at the 5% level, with and without a Bonferroni correction for the 91 pairs? How many of the 91 Pearson correlations exceed each threshold?

*Solution.* Under the null hypothesis of zero correlation, with normal data, $t = r\sqrt{n - 2}/\sqrt{1 - r^2}$ has the $t$ distribution with $n - 2$ degrees of freedom ([[correlation-coefficients|Correlation: Pearson, Spearman and Kendall]] proves this exact test). Solving for $r$ gives the threshold $|r| > t_c/\sqrt{n - 2 + t_c^2}$, where $t_c$ is the critical value. For $n = 5{,}000$ it is 0.028 at the 5% level and 0.049 at $0.05/91$ ([[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]]). Using each pair's own number of adults, 77 of the 91 correlations pass the first threshold and 66 pass the second. Significance therefore sorts almost nothing here: at $n = 5{,}000$ a correlation of 0.05, which accounts for 0.25% of the variance, passes even the corrected test. With samples of this size a correlation matrix is read for the size of each coefficient, as step 4 reads it, and a test is reserved for a hypothesis stated before the data that test it are seen. The exact test also assumes normal data, which CRP, lead and cadmium on the raw scale are far from (skewness 5.30 to 9.26), so for pairs involving them the thresholds are a guide only.

## Every summary hides something

Each step of the routine met a summary that hid a fact about how the data were made: a mean of labels, a missing count that concealed blocks and an age gradient, a top code, a coarse recording grid, filled values recorded as if measured, a minimum that rested on one reading, correlations dominated by tails. Each was exposed by comparing the table with something independent of the summary: the documentation, a missingness pattern, a breakdown by age, a count of distinct values, a flag column, the raw readings, a second coefficient or a second plot. And each check saw only what it compared. A type check passes race codes as integers, a log axis with these bins shows cadmium's fill but not CRP's, a rank correlation misses a curve that rises and falls, and a missingness pattern shows that values are missing together without saying why. What exploration produces is a list of decisions and of hypotheses, and the cadmium finding shows the difference between them: its direction was stated in the documentation and its size withstands every fill from half the limit to the limit, while its comparison with the documentation's ratio and the patterns among never smokers remain leads, to be tested on data not used to find them.

[[detecting-outliers|Detecting Outliers]] takes up the unusual values step 3 found, measures how unusual each is, and shows why the diastolic mean of 8 mm Hg and the weight of 242.6 kg call for opposite responses. [[cleaning-data|Cleaning Data]] classifies the mechanisms behind missing values and measures what the remedies do under each. [[multiple-testing|Multiple Testing]] treats the false discovery rate and what selecting hypotheses after seeing the data does to p-values, the theory behind treating a pattern found by looking as a lead.

## In Python

```python
import numpy as np
import pandas as pd

adults.shape                                    # (5533, 20)
adults.dtypes.value_counts()
adults["race"] = adults["race"].map(RACE).astype("category")   # RACE: code -> label, from the documentation
adults.describe(include="all").T                # one row per column

adults.isna().sum().sort_values()               # missing per column
adults.isna().value_counts().head()             # most common missingness patterns
adults.groupby(adults.age // 10 * 10)["waist"].apply(lambda s: s.isna().mean())

adults.select_dtypes("number").skew()
adults["sbp"].nunique(), (adults["age"] == 80).sum()
x = adults["cadmium"].dropna()
edges = np.logspace(np.log10(x.min() * 0.999), np.log10(x.max()), 40)   # lowest edge below the minimum
counts, _ = np.histogram(x, edges)
assert counts.sum() == len(x)                   # every value drawn
adults["cd_below"].sum()                        # the laboratory's flag: values below the limit

adults.select_dtypes("number").corr(method="spearman")
adults.groupby("smoking")["cadmium"].describe()
```

pandas' `skew()` is the bias-corrected coefficient, `scipy.stats.skew(x, bias=False)`, so it differs slightly from the column table of step 3, which uses SciPy's default. The table is built by `tools/experiments/data-science/exploredata.py`, which downloads the ten NHANES files, checks each against a SHA-256 hash and reads them with the Applied Statistics helper `statdata.read_xpt()`; the figures are drawn by `tools/figures/exploratory-data-analysis.py`.

## References

- Donoho, D. (2017). 50 years of data science. *Journal of Computational and Graphical Statistics*, 26(4), 745–766. https://doi.org/10.1080/10618600.2017.1384734 (Author's version of 18 September 2015, the text of his Tukey Centennial lecture; quotations and section numbers follow it.)
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographics (DEMO_J), Blood Pressure (BPX_J), Body Measures (BMX_J), Glycohemoglobin (GHB_J), Total Cholesterol (TCHOL_J), HDL Cholesterol (HDL_J), High-Sensitivity C-Reactive Protein (HSCRP_J), Lead, Cadmium, Total Mercury, Selenium and Manganese in Blood (PBCD_J), Smoking: Cigarette Use (SMQ_J) and Prescription Medications (RXQ_RX_J) data files and documentation. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017 Accessed 27 December 2026.
- National Center for Health Statistics (2018). *National Health and Nutrition Examination Survey 2015–2016 Data Documentation, Codebook, and Frequencies: Lead, Cadmium, Total Mercury, Selenium & Manganese - Blood (PBCD_I)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/PBCD_I.htm Accessed 27 December 2026.
- Nosek, B. A., Ebersole, C. R., DeHaven, A. C., and Mellor, D. T. (2018). The preregistration revolution. *Proceedings of the National Academy of Sciences*, 115(11), 2600–2606. https://doi.org/10.1073/pnas.1708274114 Consulted in PubMed Central (PMC5856500).
- Tukey, J. W. (1977). *Exploratory Data Analysis*. Addison-Wesley. Cited from Donoho (2017).
