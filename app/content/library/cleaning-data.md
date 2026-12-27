---
title: Cleaning Data
summary: Finding values that are not what they seem, deciding what to do with each, and the check that catches each silent failure, on NHANES 2017–2018 and the NCHS weekly death counts. Refusal codes stored as weights, structural against unknown missing values, a stored zero that pandas 2.2.3, 3.1.1 and 3.1.2 read as 2^-260, units and self-reports, national totals beside their parts, counts that arrive as text, duplicates and suppressed counts; then Rubin's three missing-data mechanisms and a seeded simulation that deletes 30% of 5,247 systolic readings to measure what complete cases and mean, regression and stochastic regression imputation do to the mean, spread and correlation under each.
tags: data science, data wrangling, data cleaning, missing data, imputation, MCAR, MAR, MNAR, NHANES, data quality, pandas
parent: data-wrangling
---

In NHANES 2017–2018, 113 refusal and don't-know codes stored as self-reported weights double the mean (355.3 against 178.5 pounds); a check against the codebook's range finds all 113 but passes 56 weights inside the range yet more than 20 kg from the scale. pandas 2.2.3, 3.1.1 and 3.1.2 read a stored zero in a SAS transport file as a tiny positive number, so tests for zero fail; the codebook's minimum exposes it, its count does not. Summing every row of the NCHS weekly death file for 2019 doubles the national total although no key repeats; the file's national row exposes it. In 30 seeded runs deleting 30% of 5,247 real systolic readings, complete cases and mean imputation get the mean right only when deletion is completely at random, imputing from age recovers it when deletion depends on age, and no method tried recovers it when deletion depends on the pressure. Limits: one survey cycle, one death file, one simulated variable with one predictor; blood pressure uses the first three of four reading columns.

NHANES asks the people it interviews aged 16 and over how much they weigh. In the 2017–2018 weight history file, the 6,161 answers have a mean of 355.3 pounds and a standard deviation of 1,297.6. The median answer is 170 pounds, and nobody in the survey weighs 355 on average. The mean is wrong because 113 of the answers are not weights. They are codes, 7777 for "refused" (9 answers) and 9999 for "don't know" (104), stored in the same column as the weights (National Center for Health Statistics, 2020c). Once they are set aside, the 6,048 real answers have a mean of 178.5 pounds and a standard deviation of 48.7. No error was raised at any point: the codes are numbers in a numerical column, and every summary uses them.

**Cleaning** is the step of data wrangling that finds values like these and decides, with a stated reason, what to do about each: special codes, missing values, impossible or inconsistent values, units, rows at different levels of aggregation, duplicated records. Its failures are silent: a dirty value raises no error, so each kind has a check that compares the table with an independent statement of what it should hold, and each check has a blind spot. Missing values are the hardest case, because the right remedy depends on why they are missing.

This page assumes pandas' missing-value markers and Boolean masks from [[pandas|The pandas Package]], and reuses the 5,247 adults of [[introduction-to-data-wrangling|Introduction to Data Wrangling]]. It is the collection's home of special codes, structural and unknown missing values, the three missing-data mechanisms and single imputation. It follows the NHANES 2017–2018 codebooks and examination manual (National Center for Health Statistics, 2018, 2020a, 2020b, 2020c) and van Buuren (2018, §1.2–1.3 and §2.2.4). Numbers not credited to a source or another page are computed by `tools/experiments/data-science/cleaning-data.py` in the site's repository, run on 26 December 2026 with Python 3.13.5, pandas 2.2.3 and NumPy 2.2.5.

## Codes that look like data

Survey and administrative files encode non-answers as numbers outside the range of real values. NHANES uses codes made of sevens and nines (7 and 9, 77 and 99, 7777 and 9999), and each variable's codebook lists the codes it uses with their counts (National Center for Health Statistics, 2020b, 2020c). Four variables from the 2017–2018 files:

| Variable | Real values | Refused | Don't know |
|---|---|---|---|
| Education level, adults 20 and over (`DMDEDUC2`) | 1 to 5 | 7 (2 people) | 9 (11 people) |
| Annual household income (`INDHHIN2`) | 1 to 10, 12 to 15 | 77 (170) | 99 (220) |
| Self-reported height, inches (`WHD010`) | 49 to 82 | 7777 (1) | 9999 (128) |
| Self-reported weight, pounds (`WHD020`) | 72 to 484 | 7777 (9) | 9999 (104) |

The damage depends on the gap between the code and the real values. For height, 129 codes among 6,106 answers raise the mean from 66.3 inches to 275.7. For education, two 7s and eleven 9s among 5,569 answers move the mean of the codes from 3.51 to 3.53, an error too small to notice and therefore harder to catch. A mean of ordered codes is of doubtful meaning in the first place: [[types-of-numerical-data|Types of Numerical Data]] proves that recoding an ordinal rating can reorder group means. The income codes are not even ordered: 12 is "$20,000 and Over" and 13 "Under $20,000", brackets that overlap the others (National Center for Health Statistics, 2020b). The median depends only on order and is unaffected here (170 pounds and 66 inches with or without the codes), which is one reason to look at medians beside means while exploring.

The remedy is to replace each code by a missing value before any computation, using the codebook rather than guessing from the data:

```python
whq["WHD020"] = whq["WHD020"].replace({7777: np.nan, 9999: np.nan})
```

Setting the codes to missing is a decision too: it treats a refusal as carrying no information about weight. That is the usual choice, but people who refuse to give their weight may differ from those who answer, and the mechanisms later on this page say when that matters.

**The check: each column against its documented range.** `whq["WHD020"].between(72, 484)` is false for 113 non-missing weights, every code, and the same check on height finds all 129 codes. For a coded variable the codebook gives a count for every value, and comparing `value_counts()` with it value by value matches all seven education counts and the income codes 77 and 99. What the range check cannot see is a wrong value inside the range. Of the 5,637 people with both a self-reported and a measured weight, 56 differ by more than 20 kg, and all 56 self-reports lie between 72 and 484 pounds.

## Two kinds of missing

A missing value can mean that a true value exists and was not recorded, or that no value exists. In the NHANES 2017–2018 demographics file, education level is blank for 3,685 people, and every one of them is under 20 (ages 0 to 19). The question was asked only of adults 20 and over, and all 5,569 of them have a code (National Center for Health Statistics, 2020b, `DMDEDUC2`). Those blanks are not unknown educations; they are inapplicable. Pregnancy status is inapplicable for men. For females it was ascertained at ages 8 to 59 but released only at 20 to 44 because of "disclosure risks" (National Center for Health Statistics, 2020b, `RIDEXPRG`), so a blank for a woman of 50 is withheld, not inapplicable, like the suppressed death counts later on this page. Wickham (2014, §2.2) draws the same line: a missing value that "represents an observation that should have been made, but was not, so it is important to keep it", while "structural missing values, which represent measurements that cannot be made (e.g., the count of pregnant males) can be safely removed".

The distinction decides the remedy. An inapplicable value is never imputed, since there is nothing to estimate; the analysis is restricted to the people to whom the variable applies. An unknown value is a candidate for the remedies measured later on this page.

**The check: blanks against the codebook's target population.** The script confirms that every blank education belongs to someone under 20 and that every adult 20 and over has a code; a blank for an adult would make it fail. Here it passes, which licenses treating the 3,685 blanks as structural. It cannot say why an applicable value is missing; that question is the subject of the mechanisms below.

pandas marks a missing number with `NaN`, and `df.isna().sum()` counts the markers by column ([[pandas|The pandas Package]] covers NaN, `NaT` and the nullable types). Files also mark missing values with blank strings, sentinel numbers such as $-999$, codes like those above and, in the next section, zeros, so a count of `NaN` values begins the inventory of missing values and does not end it.

## A zero that is not zero

The diastolic blood pressure columns of the NHANES examination file contain zeros, which the documentation allows: "Diastolic BP can be zero" (National Center for Health Statistics, 2020a, Data Processing and Editing). The codebook gives no reason. The examination manual tells examiners to record as the diastolic pressure "the point at which the last muffled sound is heard" as the cuff deflates (National Center for Health Statistics, 2018, §3.1.3.8); on the site's reading, a 0 means that the sounds were still audible when the cuff pressure reached zero. The manual's averaging rule drops a zero when another diastolic reading is above zero and records an average of 0 when every reading is 0; it also leaves out the first reading whenever there is more than one (§3.1.4.3). The site's scripts make different choices, stated here so that they are visible: they treat every 0 as missing, because 0 is not a pressure, and those that compute a person's pressure average the available readings in the first three columns.

In pandas, treating 0 as missing is `replace(0, np.nan)`. Read the file with `pd.read_sas(path, format="xport")` in pandas 2.2.3, though, and the line does nothing. Before and after it, the first diastolic reading has 2,402 missing values; the 134 zeros are still there, and `(bpx.BPXDI1 == 0).sum()` returns 0.

The zeros have been read as 5.397605346934028e-79, which is exactly $2^{-260}$. The cause is in the file format. A SAS transport file stores every number in the IBM mainframe floating-point representation, which a reader must convert to the IEEE representation that modern computers use (SAS Institute, 2021, "Numeric Data Fields"). The reference conversion routine published with the format handles zero as a special case: when both halves of the stored value are zero it returns at once, "since the ieee number is zero" (SAS Institute, 2021, "Provided Subroutines"). The vectorized conversion in pandas 2.2.3 (the function `_parse_float_vec` in `pandas/io/sas/sas_xport.py`) applies the general formula to every value without that branch. For an all-zero field the formula's exponent becomes $(0 - 65) \times 4 + 1023 = 763$, and with an empty fraction the result is $2^{763 - 1023} = 2^{-260}$, a tiny positive number. Every stored zero read this way becomes that number, in any column: the script finds 394 such values in `BPX_J`, all in the four diastolic columns (134, 124, 127 and 9), and every one equals $2^{-260}$.

The behavior was reported to the pandas project on 10 January 2023 (issue 50670), and a fix that returns exact zeros was merged on 6 October 2026 for the 3.2 release (pandas development team, 2026). On 26 December 2026 the site read `BPX_J` with pandas 2.2.3 (NumPy 2.2.5), 3.1.1 and 3.1.2 (both with NumPy 2.5.5, in scratch environments built for the check); pandas 3.1.2, released on 30 November 2026, was then the latest release. All three returned the same 394 tiny values and no zeros.

The consequences are quiet. A printed table shows 0.0 for these values at most display precisions, so they look right, and a mean barely moves. But every test for zero fails, so any rule that treats zero specially, such as "a diastolic reading of 0 is missing", silently stops applying. For the 5,247 adults of [[introduction-to-data-wrangling|Introduction to Data Wrangling]], that page's script counts 83 zero diastolic readings in the first three columns (in 53 adults; 15 have only zeros); averaged in as values, they lower the mean diastolic pressure from 72.49 to 72.12 mm Hg, and they leave 15 adults with a diastolic pressure of 0 instead of no value.

**The check: the reader's output against the codebook's range.** For a measured variable the codebook gives a range and a count, not a count for each value: "0 to 136" with 6,302 values for the first diastolic reading (National Center for Health Statistics, 2020a). The count check passes, because 5.4e-79 lies inside the range: the reader returns 6,302 values in it, as the codebook says. The minimum does not match: the codebook's lowest value is 0, and the reader's is 5.4e-79. Comparing the minimum with the range catches the error, and so does a scan of every numerical column for values between 0 and $10^{-30}$. The repair maps those values back to zero right after reading:

```python
d = pd.read_sas(path, format="xport")
num = d.select_dtypes("number").columns
d[num] = d[num].mask(d[num].abs() < 1e-30, 0.0)
```

The threshold assumes that no real value in the file is that small, which holds in `BPX_J`: every value the scan finds there is exactly $2^{-260}$. The site's Data Science and Applied Statistics scripts read NHANES files through helpers that apply this repair (`statdata.read_xpt`, `distdata.fix_sas_zeros`), except where a script reads the raw file to show the failure, as this page's does. The lesson outlasts this file format: a rule that tests for an exact value should be tried on data where the answer is known.

## Units and self-reports

Self-reported height and weight sit in the same survey as measured ones, which allows a direct check. The weight history file stores weight in pounds and height in inches, converted from whatever unit the respondent used; weights were "standardized to weight in pounds using the conversion factor 2.2046 pounds per kilogram" (National Center for Health Statistics, 2020c, Data Processing and Editing). The examination file stores measured weight in kilograms and height in centimeters. Comparing the two needs a common unit; the script uses the exact definitions, 1 pound = 0.45359237 kilograms and 1 inch = 2.54 centimeters.

Forgetting the conversion produces numbers that look reasonable on their own. For the 5,637 people with both weights, the self-reported pounds average 178.9 and the measured kilograms 81.9; read as kilograms, the self-reports would suggest that people overstate their weight by a factor of 2.2. Converted, self-reported weight averages 81.16 kg against 81.88 kg measured: people report 0.71 kg less than they weigh on average (median difference $-0.17$ kg). The gap is larger for women ($-1.29$ kg) than for men ($-0.10$ kg). Part of the women's gap comes from the questionnaire, not from misreporting: an interviewer is told "IF PREGNANT, ASK FOR WEIGHT BEFORE PREGNANCY" (National Center for Health Statistics, 2020c, `WHD020`). The 53 women in these pairs who were pregnant at the examination report 5.91 kg less than they weigh, and without them the women's gap is $-1.20$ kg. Self-reported height exceeds measured height by 1.65 cm on average (1.89 cm for men, 1.43 for women), across 5,570 people.

These differences are small for each person but systematic, and they push any quantity built from self-reports in a predictable direction. Body mass index from reported height and weight averages 28.62 against 29.46 from the measurements, for the 5,498 people with all four values, and it is lower for 3,786 of them. Where both are available, the measured value is the one to use; where only the self-report is, the direction of its bias is worth stating.

**The check: one measurement against another.** The ratio of the mean self-report to the mean measurement is 2.185 without the conversion and 0.991 with it, so a forgotten conversion shows at once. The comparison cannot see a unit slip in one row among thousands: recording one respondent's kilograms as pounds moves the ratio from 0.9913 to 0.9912. Nor can it say what caused a large difference. The 56 people whose two weights differ by more than 20 kg may reflect errors of reporting or recording, or real changes between interview and examination. None of them recorded a pound figure within 5% of the measured kilograms, the pattern a kilogram figure entered as pounds would leave, so that one kind of slip is ruled out; the rest deserve a look before anything is decided.

Unit problems take other forms in other data: temperatures in both scales, currencies, percentages stored as 97.7 in one row and 0.977 in another. The defense is the same: find the unit of every numerical column in the documentation, and check each column's range against it.

## Totals beside their parts, and duplicates

The NCHS weekly death counts by state, 2014 to 2019, have one row for each of 54 jurisdictions in each week (National Center for Health Statistics, 2021). For MMWR year 2019, summing the all-cause deaths over every row gives 5,721,228. The United States had about half that. The jurisdictions include the United States itself, so its 2,845,957 deaths appear once as a total and again spread over the states. They also include New York City separately from New York State, and Puerto Rico. Summing the 50 states, the District of Columbia and New York City gives 2,845,957 exactly, which settles two questions at once: the "New York" rows exclude New York City (100,060 and 54,052 deaths), and Puerto Rico (29,314) is not part of the United States total.

Such rows are not duplicates in the usual sense. No two are identical, and the combination of jurisdiction, year and week is unique in every row. They mix levels of aggregation in one table, and the cleaning decision is which level the question needs. [[structuring-data|Structuring Data]] meets the same pattern in Census files, and [[enriching-data|Enriching Data]] handles the New York City rows during a join.

**The check: a total against a published total, not key uniqueness.** `w.duplicated(subset=["Jurisdiction of Occurrence", "MMWR Year", "MMWR Week"]).sum()` is 0, so a uniqueness check passes and cannot see the problem. Comparing the sum with the file's own national row can: the sum of every row is 2.01 times the national figure.

**Counts that arrive as text.** The weekly death file also shows a failure in reading. The site found the portal's classic CSV export answering with HTTP status 410 (Gone) on 26 December 2026; the 410 response gives the feature as deprecated on 7 October 2026 and shut off on 22 December 2026, and the dataset's metadata gives the view as last modified on 14 December 2026 and its rows as last updated on 21 January 2021. The current export, 3,030,630 bytes, quotes every non-empty field and writes counts with thousands separators ("3,381"). Read with `pd.read_csv` and no options, 12 of its 13 count columns arrive as text: dtype `object` under pandas 2.2.3, and `str` under pandas 3.1.1 (run in a scratch environment on 27 December 2026). The thirteenth, whose counts never reach 1,000 (at most 827), arrives as numbers. Summing a text column raises no error in either version: grouped by jurisdiction, the 2019 all-cause sum for the United States is the string "58,30558,36358,220...", the weekly counts joined end to end.

**The check: each count column's type.** `pd.api.types.is_numeric_dtype(df["All  Cause"])` is false under both versions (3.1.1 in the same scratch environment), so asserting it catches the text columns. A test for `dtype == object` catches them under pandas 2.2.3 and misses them under 3.1.1, where the dtype is `str` ([[pandas|The pandas Package]] shows the same change). `pd.read_csv(path, thousands=",")` reads the counts as integers. The site's loader also checks a SHA-256 hash of the parsed table, and it still matches the hash pinned before the export changed. That check has its own blind spot: the hash covers the jurisdiction, year, week, all-cause and cancer columns only, so it cannot see a change in the other causes this page sums; adding 1 to every septicemia count leaves it unchanged. [[data-engineering|Data Engineering]] treats file formats and the checks a pipeline runs on every load.

**Duplicates** proper are repeated records of the same unit. `df.duplicated()` marks rows identical in every column after their first appearance, `df.duplicated(subset=["SEQN"])` rows that repeat a key, and `drop_duplicates` removes them. Exact duplicates come from appending the same extract twice or from a join that matched too much, and the fix is to keep one. The respondent number `SEQN` is unique in each of the four NHANES files this page reads; appending the weight history file to itself gives 12,322 rows, `duplicated()` marks 6,161 of them, and `whq.SEQN.is_unique` turns false. Asserting that keys are unique wherever they should be catches duplicates where they first appear; [[enriching-data|Enriching Data]] does the same for joins with `validate`. Near-duplicates, the same person under two spellings of a name or the same transaction with two timestamps, need a rule for when two records describe the same unit, a problem of record linkage that no uniqueness check sees. [[near-duplicate-detection|Near-Duplicate Detection]] treats the same problem for web pages with shingles and MinHash, and its methods for finding candidate pairs without comparing every pair carry over to records.

## Counts suppressed below 10

The weekly death file withholds small numbers. In 47,649 cells, in 11,271 of its 16,902 rows, a cause-specific count is blank and the matching flag column says `Suppressed (counts 1-9)`. The flag states the rule, and so the reason each value is missing: it lies between 1 and 9.

That reason has consequences. Summing septicemia deaths over the 52 jurisdictions other than the United States and Puerto Rico for 2019 while skipping blanks, as pandas' `sum()` does by default, gives 33,374. The 1,215 suppressed cells hide between 1,215 and 10,935 more deaths, so the true total lies between 34,589 and 44,309; the United States row, which is not suppressed, gives 38,307. Skipping the blanks understates the total by 12.9%. For influenza and pneumonia, the known values sum to 44,641 against a national 49,516. Here the chance that a count is missing depends on the count itself, the hardest of the mechanisms in the next section, and the bias can be bounded only because the suppression rule is published.

**The check: blanks against flags, and a sum against the national row.** Over the whole file, every blank count has a suppression flag and every flag a blank, in all 13 count columns. Counting the blanks before summing (`s.isna().sum()`, 1,215 for septicemia in 2019) shows that a sum is partial; comparing it with the national row shows by how much.

## Why data are missing: three mechanisms

Whether a remedy for missing values works depends on why the values are missing. Rubin (1976) classified the possibilities, and van Buuren (2018, §1.2) summarizes the classification in terms of the probability that a value is missing:

- **Missing completely at random (MCAR).** "If the probability of being missing is the same for all cases", the data are MCAR, which "effectively implies that causes of the missing data are unrelated to the data". Van Buuren's example is a weighing scale that ran out of batteries.
- **Missing at random (MAR).** "If the probability of being missing is the same only within groups defined by the observed data". A scale may fail more often on a soft surface than on a hard one; if the surface was recorded, and the failures are MCAR within each surface, the data are MAR. Van Buuren calls MAR "more general and more realistic than MCAR" and adds: "Modern missing data methods generally start from the MAR assumption."
- **Missing not at random (MNAR).** Neither holds: "the probability of being missing varies for reasons that are unknown to us", including the case where the scale "produces more missing values for the heavier objects". In the formal statement the probability depends on unobserved information, "including $Y_\mathrm{mis}$ itself", the missing values (§2.2.4).

**Example (a misreading of "at random").** "Missing at random" does not mean random in the everyday sense; it means random once the observed variables are taken into account. The suppressed death counts are missing by a published, deterministic rule, and they are MNAR, because the rule depends on the missing count. And the data alone cannot settle which mechanism holds: "It is not possible to test MAR versus MNAR since the information that is needed for such a test is missing" (van Buuren, 2018, §2.2.4).

Real missingness can be examined against what is observed. Of the 5,533 adults who attended the NHANES examination, 286 have no systolic reading in the first three reading columns (3 of them have a fourth reading, which this page does not use). The rate is 6.0% at ages 18 to 39, 4.8% at 40 to 59, 3.9% at 60 to 79 and 8.4% at 80 and over (age is recorded as 80 for everyone 80 or older), and 5.6% for women against 4.7% for men. A chi-square test finds the variation with age larger than chance allows ($p = 0.0006$), and the difference between the sexes within chance ($p = 0.11$); Worked problem 3 gives the details. So the readings are not MCAR. Whether they are MAR, depending on age and sex but not otherwise on blood pressure, cannot be settled from these data: a reading may fail more often for reasons related to the pressure itself.

## What the remedies do: a simulation on real readings

The effect of each remedy can be measured by deleting values from data that are complete and comparing the results with the truth. The data here are real and the deletions simulated. The 5,247 adults with a systolic reading in the first three columns serve as the complete data; each adult's value is the mean of the available readings among the first three (the fourth column, present for 451 of them, is not used). Their mean systolic pressure is 126.36 mm Hg, its standard deviation 20.13, its correlation with age 0.487 and the least-squares slope on age 0.527 mm Hg per year. In each run, 30% of the systolic values are deleted by one of three mechanisms, with NumPy's `default_rng(seed)` for seeds 0 to 29:

- **MCAR:** each value is deleted with probability 0.30.
- **MAR:** the probability depends on age, $\Pr(\text{missing}) = 1/(1 + e^{-(a + 1.5 z_{\text{age}})})$, where $z_{\text{age}}$ is standardized age and the intercept $a$ is set by bisection so that the average probability is 0.30. The probability averages 2.5% for the youngest tenth of adults and 74.6% for the oldest tenth.
- **MNAR:** the same form, with standardized systolic pressure in place of age, so that high pressures are the most likely to be lost.

Four remedies are applied to each run's data, and each estimate is recorded:

- **Complete-case analysis** (listwise deletion) uses only the rows with a value.
- **Mean imputation** fills each gap with the mean of the observed values.
- **Regression imputation** fits a least-squares line of systolic pressure on age to the complete cases and fills each gap with the line's prediction.
- **Stochastic regression imputation** adds to each prediction a random draw from a normal distribution with the residual standard deviation of that fit.

A fifth simple remedy, pairwise deletion, computes each mean or covariance from all the rows observed for the variables it involves; van Buuren (2018, §1.3.2) notes that its estimates "can be biased if the data are not MCAR" and that the resulting covariance matrix may not be positive definite. With only one incomplete variable it would give the same mean, standard deviation and correlation as complete cases; it was not run here.

The table gives the median of each estimate over the 30 runs. The interquartile ranges over the runs, drawn in the figure for three of the four quantities, are at most 0.397 mm Hg wide for the mean, 0.506 for the standard deviation, 0.012 for the correlation and 0.017 for the slope.

| Mechanism | Method | Mean | SD | Correlation with age | Slope |
|---|---|---|---|---|---|
| (complete data) | | 126.36 | 20.13 | 0.487 | 0.527 |
| MCAR | complete cases | 126.35 | 20.07 | 0.487 | 0.526 |
| | mean imputation | 126.35 | 16.81 | 0.408 | 0.368 |
| | regression imputation | 126.34 | 17.66 | 0.554 | 0.526 |
| | stochastic regression | 126.28 | 20.11 | 0.485 | 0.526 |
| MAR | complete cases | 123.04 | 18.63 | 0.472 | 0.517 |
| | mean imputation | 123.04 | 15.63 | 0.360 | 0.305 |
| | regression imputation | 126.22 | 16.81 | 0.574 | 0.517 |
| | stochastic regression | 126.29 | 19.08 | 0.507 | 0.521 |
| MNAR | complete cases | 119.32 | 14.43 | 0.433 | 0.340 |
| | mean imputation | 119.32 | 12.06 | 0.356 | 0.230 |
| | regression imputation | 120.41 | 12.58 | 0.505 | 0.340 |
| | stochastic regression | 120.37 | 14.45 | 0.437 | 0.341 |

{{figure: missing-data-remedies.svg | Estimates of the mean, standard deviation and correlation with age of systolic pressure after deleting 30% of 5,247 real values by simulation, by mechanism and remedy: the marker is the median over 30 seeded runs and the bar the interquartile range; the dashed line is the value in the complete data. Complete cases and mean imputation get the mean right only under MCAR, the two regression imputations also under MAR, and no method under MNAR; mean and regression imputation shrink the spread under every mechanism.}}

**Complete-case analysis** is unbiased under MCAR, as van Buuren (2018, §1.3.1) states: "If the data are MCAR, listwise deletion produces unbiased estimates of means, variances and regression weights." In the runs, the interquartile range of each of its four estimates under MCAR contains the complete-data value. Under MAR its mean falls below the truth in all 30 runs (median 123.04): older adults, who have higher pressures, are the ones most often dropped. Its slope on age stays near the truth (median 0.517, interquartile range 0.511 to 0.527), because the deletion depended only on age, the regression's own input; Worked problem 2 derives both results. Under MCAR its cost is precision, since the estimates rest on 70% of the data; its standard errors are correct for that subset but "often larger relative to all available data" (van Buuren, 2018, §1.3.1).

**Mean imputation** gives the same mean as complete-case analysis by construction, since filling gaps with the observed mean leaves the mean unchanged. Everything else it damages. Under every mechanism, its standard deviation, correlation and slope fall below the complete-data values in all 30 runs. Under MCAR, filling 30% of values with one number shrinks the standard deviation from 20.13 to 16.81, the correlation with age from 0.487 to 0.408 and the slope from 0.527 to 0.368; Worked problem 1 derives these numbers. Van Buuren (2018, §1.3.3) puts it bluntly: mean imputation "will underestimate the variance, disturb the relations between variables, bias almost any estimate other than the mean and bias the estimate of the mean when data are not MCAR."

**Regression imputation** uses the observed age to predict each missing pressure. Under MAR it recovers the mean (median 126.22; the interquartile range contains 126.36), the improvement it is designed for. But the imputed values lie exactly on a line, so under every mechanism its standard deviation is too small and its correlation too large in all 30 runs (under MAR, 16.81 and 0.574 against 20.13 and 0.487). In van Buuren's (2018, §1.3.4) words, "regression imputation artificially strengthens the relations in the data. Correlations are biased upwards. Variability is underestimated."

**Stochastic regression imputation** puts scatter back by adding noise of the residual's size. Under MCAR the interquartile range of each of its four estimates contains the complete-data value. Under MAR it recovers the mean and the slope in the same sense, and its standard deviation, though below the truth in all 30 runs (median 19.08), is closer to it than that of each other method in all 30 runs. Its correlation is above the truth in all 30 runs (median 0.507), and farther from it than the complete-case correlation (median 0.472) in 21 of the 30. Treating the runs as the units of independence, a two-sided [[sign-and-signed-rank-tests|sign test]] gives $p = 1.9 \times 10^{-9}$ for each of the three spread comparisons and $p = 0.043$ for the correlation (the tests concern the simulated deletion on these 5,247 readings, not other samples of adults). The family holds the five method comparisons this page states: these four and, under MNAR, regression imputation against complete cases on the mean (30 of 30 runs, $p = 1.9 \times 10^{-9}$). With Holm's correction ([[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]]) over the five, all stay below 0.05. The family was set after the runs had been seen.

On the site's reading, which no run here isolates, the remaining bias under MAR comes from the imputation model's constant spread. Blood pressure varies more among older adults (a standard deviation of 21.03 mm Hg at 60 and over against 12.85 at 18 to 39, from the script of [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]]), and the model adds the same amount of noise at every age, so the older adults, whose values are mostly the ones imputed, receive too little. Van Buuren (2018, §1.3.5) notes the same limitation in his own example, where the data are heteroscedastic "but the imputation model assumes equal dispersion around the regression line". An imputation model whose residual spread depends on age would test this reading; it was not run.

**Under MNAR no method recovers the mean.** All 120 estimates of the mean (four methods in 30 runs) lie between 119.03 and 120.80 mm Hg, every one below 126.36. The observed data carry information about the lost values only through age, which is correlated with pressure (0.487), so imputing from age raises the median estimate from 119.32 to 120.41 and no further. Regression imputation comes closer to the truth than complete cases in all 30 runs (a comparison in the tested family above); that age is the channel is the site's account, consistent with the table and not separately tested. Van Buuren's (2018, §1.2) strategies for MNAR are "to find more data about the causes for the missingness, or to perform what-if analyses to see how sensitive the results are under various scenarios". The bounds on the suppressed septicemia deaths are an analysis of that second kind, made possible by a published rule.

Every single imputation, stochastic or not, shares one more defect: "The standard errors after single imputation are too small since the standard calculations make no distinction between the observed data and the imputed data" (van Buuren, 2018, §1.3.8). **Multiple imputation** creates several completed datasets with different random draws and combines their results, so that the spread between them carries the uncertainty that one completed dataset hides; van Buuren (2018) is a full treatment, and how well its intervals cover on these data was not measured here. Likelihood-based methods are the other route: they define a model for the observed data, so there is "no need to impute missing data or to discard incomplete cases", and van Buuren (2018, §1.6.3) lists the EM algorithm among the ways their parameters are estimated; [[em-algorithm|The EM Algorithm]] proves its properties.

## Outliers

An outlier is a value far from the others. It may be an error (a unit mix-up, a typing slip, a code like 9999) or a real extreme, and the cleaning question is which. Among the 5,176 adults with a measured height, measured weight and systolic reading, the heaviest weighs 219.6 kg, and the highest mean systolic pressure among the 5,247 adults is 238.0 mm Hg. Both are extreme, nothing in the documentation marks either as an error, and deleting them would remove real people from the data. The 9999-pound "weight" is impossible and is a code. The rule that follows is to decide from documentation and plausibility, not from distance alone: a value three standard deviations from the mean is a reason to look, not a reason to delete. [[detecting-outliers|Detecting Outliers]] and [[dbscan-outlier-detection|Detecting Outliers Using DBSCAN]] give methods for finding them.

## Cleaning in order, with a check at each step

The examples above suggest an order of work, each step with the check that showed its failure:

1. Read the codebook. List the special codes, the units, the ranges and the population to which each variable applies.
2. Replace special codes by missing values, separating inapplicable from unknown. Check each column against its documented range, and each coded variable's counts against the codebook's.
3. Check that the reader returned what the file contains: each column's minimum and maximum against the documented range, and each column's dtype against the documented type.
4. Convert units, and compare with a second measurement where one exists.
5. Check keys for uniqueness, and compare totals with a published total to find rows that are totals of other rows.
6. For each variable with missing values, count the blanks before any sum, look at who is missing by the variables that are observed, and choose a remedy whose assumptions fit. Report how many values were missing and what was done.
7. Record every decision in code, so that it can be read and repeated.

## Worked problems

The numbers are computed and asserted by the review block of `tools/experiments/data-science/cleaning-data.py`.

**Problem 1 (exactly what mean imputation does).** The simulation found that mean imputation under MCAR shrinks the standard deviation from 20.13 to 16.81, the correlation with age from 0.487 to 0.408 and the slope from 0.527 to 0.368 (medians over 30 runs). Derive these numbers rather than simulate them.

*The spread.* Let $m$ of the $n$ values be observed, with mean $\bar{y}_o$ and variance $s_o^2$, and fill the other $n - m$ with $\bar{y}_o$. The completed column still has mean $\bar{y}_o$, and each filled value contributes $(\bar{y}_o - \bar{y}_o)^2 = 0$ to the sum of squares. So the sum of squares is that of the observed values alone, $(m-1)s_o^2$, and the completed variance is

$$s_{\text{imp}}^2 = \frac{m-1}{n-1}\, s_o^2 .$$

This is an identity, not an approximation: in the run with seed 0, $m = 3{,}682$ of $n = 5{,}247$, and both sides equal 281.9748. Under MCAR $s_o^2$ is close to the full variance and $m/n$ close to $0.7$, so $s_{\text{imp}} \approx 20.13 \times \sqrt{0.7} = 16.84$, against the median of 16.81 over the 30 runs.

*The relation with age.* A filled row contributes $(x_i - \bar{x})(\bar{y}_o - \bar{y}_o) = 0$ to the sum of cross-products, so the covariance of age and the completed column comes from the observed rows only, about $m/n$ of the full covariance. Age itself is complete, so its variance does not change. The slope, covariance over the variance of age, is therefore shrunk by about $m/n$: $0.527 \times 0.7 = 0.369$ (median 0.368). The correlation divides the covariance by both standard deviations, and the standard deviation of the completed column is shrunk by about $\sqrt{0.7}$, so the correlation is shrunk by about $0.7/\sqrt{0.7} = \sqrt{0.7}$: $0.487 \times \sqrt{0.7} = 0.407$ (median 0.408). The bias grows with the fraction missing and does not shrink with more data, so mean imputation distorts the spread and the relations even under MCAR, the most favorable mechanism.

**Problem 2 (why complete cases keep the slope but lose the mean under MAR).** In the MAR runs, deletion depends on age only. Complete-case analysis then estimates the mean as 123.04, far from 126.36, but the slope as 0.517, close to 0.527 (medians over 30 runs). Explain both.

*The slope.* Write $R = 1$ when a value is observed. MAR on age means $\Pr(R = 1 \mid x, y) = \Pr(R = 1 \mid x)$. By Bayes' rule the distribution of pressure given age among the complete cases is

$$f(y \mid x, R = 1) = \frac{\Pr(R = 1 \mid x, y)\, f(y \mid x)}{\Pr(R = 1 \mid x)} = f(y \mid x),$$

the same as in the full data. Every conditional mean $E(Y \mid X = x)$ is therefore unchanged, and a regression of pressure on age fitted to the complete cases estimates the same regression function. What changes is the distribution of age, toward the young.

*The mean.* The overall mean averages $E(Y \mid X = x)$ over the distribution of age, and that distribution is what deletion changed. To first order in $1/n$ (the complete-case mean is a ratio of two random sums), its expectation is the retention-weighted mean $\sum_i y_i (1 - p_i) / \sum_i (1 - p_i)$, where $p_i$ is adult $i$'s probability of deletion. It equals 123.03, against the median of 123.04 over the runs.

*The small slope bias.* The argument for the slope assumes that the regression function is a straight line. It is not quite: a quadratic fitted to the complete data has a positive coefficient on age squared (0.0015), and mean pressure climbs from 113.2 at ages 18 to 29 to 139.8 at 70 to 80, faster in later life. A straight line fitted mostly to younger adults sees the flatter part of the curve. The retention-weighted least-squares slope, which approximates the expected complete-case slope in the same way, is 0.519, against 0.517 in the runs and 0.527 in the full data.

**Problem 3 (testing whether the real missing readings are MCAR).** Of the 5,533 examined adults, 286 have no systolic reading in the first three reading columns. Test whether the probability of a missing reading is the same in the four age groups, and the same for both sexes.

*Approach.* Under MCAR the probability of a missing reading is the same in every group, which is the hypothesis of independence between group and missingness in a contingency table. The chi-square test of [[chi-square-test-of-independence|The Chi-Square Test of Independence]] compares the observed counts with those expected under independence, $X^2 = \sum (O - E)^2 / E$.

*Result.* For the age groups, with 112, 79, 63 and 32 missing among 1,857, 1,658, 1,636 and 382 adults, $X^2 = 17.19$ on 3 degrees of freedom, $p = 0.0006$; the smallest expected count is 19.7, large enough for the chi-square approximation. For sex, 125 of 2,672 men and 161 of 2,861 women, $X^2 = 2.54$ on 1 degree of freedom, $p = 0.11$. Holm's correction over the two tests leaves both conclusions as they are. Missingness depends on age, so the readings are not MCAR. The test cannot say whether they are MAR, because that would need the missing pressures themselves. Like the other tests on this page, it treats the adults as a simple random sample.

**Problem 4 (the national row pins the suppressed total).** For septicemia in 2019 the 1,215 suppressed cells were bounded between 1,215 and 10,935 deaths. Use the national row to do better.

*Approach.* The all-cause counts showed that the 50 states, the District of Columbia and New York City add up exactly to the United States row. If the same holds for each cause, the suppressed cells must hold the difference between the national total and the known values.

*Result.* For septicemia that is $38{,}307 - 33{,}374 = 4{,}933$ deaths in 1,215 cells, an average of 4.06 per suppressed cell, inside the published range of 1 to 9. For influenza and pneumonia it is $49{,}516 - 44{,}641 = 4{,}875$ deaths in 1,039 cells (4.69 a cell), and for Alzheimer disease $121{,}100 - 118{,}308 = 2{,}792$ deaths in 504 cells (5.54 a cell). The national row identifies the total of the suppressed cells, on the assumption that each cause adds up as the all-cause counts do, but not how that total is divided among them, so a state-level analysis still has only the bounds. Using an unsuppressed total at a coarser level to recover the sum of suppressed cells at a finer level is a general cleaning move. It works here because the file publishes the national row in full, and the all-cause counts add up in every week of 2019, not only over the year. Week by week the same subtraction would recover a suppressed count exactly in any week where it was the only one suppressed; for septicemia in 2019 no week has a single suppressed cell, so none can be recovered that way.

## What a check can see

Every failure on this page passed without an error. A code averaged as a weight, a zero read as $2^{-260}$, a forgotten conversion, a national row summed with its states, counts read as text and a sum that skipped suppressed cells all produced numbers that looked like answers. Each was caught by comparing the table with an independent statement of what it should hold: a codebook's range or count, a second measurement of the same people, a published total, an expected type, a flag column. And each check saw only the property it compared. The count in the codebook's range passed the transport zeros, key uniqueness passed the national rows, the range check passed 56 weights more than 20 kg from the scale, and the loader's table hash covers five of the death file's columns.

Missing values are the case where the comparison runs out. Whether a remedy works depends on why values are missing; the data can show that missingness depends on an observed variable, as missingness among the 286 adults without a reading in the first three columns depends on age, but not whether it depends on the missing values themselves. In the simulation, the remedies that fit the mechanism recovered the mean, and when deletion depended on the pressure none did.

[[enriching-data|Enriching Data]] joins and stacks tables, with `validate` and `indicator` to catch joins that match too much or too little. [[data-engineering|Data Engineering]] runs checks like these on every load, including a schema check that flags the 113 weight codes. [[detecting-outliers|Detecting Outliers]] measures how unusual a value is and shows why the response depends on its cause.

## In Python

```python
import numpy as np
import pandas as pd

df.isna().sum()                                   # missing values per column
df["WHD020"] = df["WHD020"].replace({7777: np.nan, 9999: np.nan})
assert df["WHD020"].dropna().between(72, 484).all()   # the codebook's range
df["WHD020_kg"] = df["WHD020"] * 0.45359237      # pounds to kilograms

assert df["SEQN"].is_unique                       # one row per respondent
df = df.drop_duplicates()

# who is missing?
df.groupby("age_group")["sbp"].apply(lambda s: s.isna().mean())

# simple remedies (each with the costs shown above)
cc = df.dropna(subset=["sbp"])                                  # complete cases
df["sbp_mean"] = df.sbp.fillna(df.sbp.mean())                   # mean imputation
b1, b0 = np.polyfit(cc.age, cc.sbp, 1)
pred = b0 + b1 * df.age
df["sbp_reg"] = df.sbp.fillna(pred)                             # regression imputation
sd = np.std(cc.sbp - (b0 + b1 * cc.age), ddof=2)
rng = np.random.default_rng(0)
df["sbp_sto"] = df.sbp.fillna(pred + rng.normal(0, sd, len(df)))  # stochastic regression
```

scikit-learn's `SimpleImputer` and `IterativeImputer` implement mean and model-based imputation inside a modeling pipeline. In scikit-learn 1.6.1, the version the site's scripts run, `IterativeImputer` is marked "still experimental", and importing it raises an `ImportError` unless `from sklearn.experimental import enable_iterative_imputer` comes first (scikit-learn developers, 2025; run on 26 December 2026). The documentation for scikit-learn 1.10 says it "is no longer experimental and can be imported directly from sklearn.impute" (scikit-learn developers, 2026). The numbers in this article are computed by `tools/experiments/data-science/cleaning-data.py` in the site's repository from the public NHANES and NCHS files.

## References

- National Center for Health Statistics (2018). *National Health and Nutrition Examination Survey (NHANES): Physician Examination Procedures Manual* (April 2018). Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/data/nhanes/public/2017/manuals/2018-Physician-Examination-Manual-508.pdf
- National Center for Health Statistics (2020a). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Blood Pressure (BPX_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPX_J.htm
- National Center for Health Statistics (2020b). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Demographic Variables and Sample Weights (DEMO_J)*. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DEMO_J.htm
- National Center for Health Statistics (2020c). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Weight History (WHQ_J)*. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/WHQ_J.htm
- National Center for Health Statistics (2021). *Weekly Counts of Deaths by State and Select Causes, 2014–2019*. data.cdc.gov, dataset 3yf8-kanr. Metadata and current export consulted 26 December 2026. https://data.cdc.gov/d/3yf8-kanr
- pandas development team (2026). BUG: read_sas(..) interprets some zeros as 5.397605e-79. GitHub issue 50670, closed by pull request 70523 (milestone 3.2). https://github.com/pandas-dev/pandas/issues/50670
- Rubin, D. B. (1976). Inference and missing data. *Biometrika*, 63(3), 581–592. https://doi.org/10.1093/biomet/63.3.581 Cited from van Buuren (2018).
- SAS Institute (2021). *Record Layout of a SAS Version 5 or 6 Data Set in SAS Transport (Xport) Format* (technical paper, including the reference conversion routines; last updated October 2021). https://support.sas.com/content/dam/SAS/support/en/technical-papers/record-layout-of-a-sas-version-5-or-6-data-set-in-sas-transport-xport-format.pdf
- scikit-learn developers (2025). IterativeImputer. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/generated/sklearn.impute.IterativeImputer.html
- scikit-learn developers (2026). IterativeImputer. *scikit-learn 1.10.0 documentation* (consulted 26 December 2026). https://scikit-learn.org/stable/modules/generated/sklearn.impute.IterativeImputer.html
- van Buuren, S. (2018). *Flexible Imputation of Missing Data* (2nd ed.). Chapman and Hall/CRC. Online edition: https://stefvanbuuren.name/fimd/
- Wickham, H. (2014). Tidy data. *Journal of Statistical Software*, 59(10), 1–23. https://doi.org/10.18637/jss.v059.i10
