---
title: Exploring Data with Groups and Pivot Tables
summary: Summarizing data group by group, and checking each grouped number against the rows behind it. Split-apply-combine (Wickham, 2011) and pandas groupby with aggregate, transform, filter and apply; size against count; refusal codes and missing group keys; frequency and contingency tables, their row and column percentages, and a margin summed with its parts; pivot tables and size-weighted margins; and a reversal in which adults with no usual place of health care have the lower mean systolic pressure overall but the higher in every age band, explained by age and removed by direct standardization. Worked on 5,247 NHANES 2017–2018 adults, unweighted.
tags: data science, data wrangling, exploratory data analysis, pandas, groupby, split-apply-combine, pivot table, contingency table, crosstab, Simpson's paradox, NHANES
parent: data-wrangling
---

Split-apply-combine (Wickham, 2011) is the pattern behind pandas `groupby`, `crosstab` and `pivot_table`, and several of its common failures raise no error. On 5,247 adults examined in NHANES 2017 to 2018 (unweighted), `groupby` drops the five whose self-rated health, a refusal or "don't know", was set to missing, so its groups hold 5,242; summing a contingency table's total column counts 10,464 for 5,232 adults. Comparing each total with the row count catches both. Adults with no usual place of health care are younger (14.8% against 41.7% aged 60 or over), so their crude mean systolic pressure is the lower (122.97 against 127.16 mm Hg) although it is the higher in each of three age bands, by 1.1 to 6.1. Direct standardization gives them +3.2 mm Hg, and no standard over those bands restores the crude order. Limits: a description of these adults, not national estimates; age is the only variable adjusted for.

The 5,247 adults examined in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018 with a systolic reading, built from the raw files in [[introduction-to-data-wrangling|Introduction to Data Wrangling]], have a mean systolic blood pressure of 126.36 mm Hg. That one number hides most of what the data say. Most first questions about a dataset ask which groups differ, by how much, and whether the answer changes when the groups are cut more finely. Men average 127.41 and women 125.37; adults aged 18 to 39 average 114.83 and those 60 and over 136.85. Split by sex within age, the comparison between men and women reverses: men's mean is 8.5 mm Hg above women's at 18 to 39 and 3.9 below it at 60 and over. A second comparison reverses as well. The 992 adults who say there is no place they usually go for health care have a lower mean than the 4,254 who have one, 122.97 against 127.16, yet a higher mean within every age band. Neither reversal comes with a warning, and neither do the quieter mistakes that grouping invites: rows that fall out of every group, totals counted twice, averages that weight their groups in a way nobody chose.

A **grouped summary** computes a statistic separately for each group of rows that share the value of one or more key variables, and sets the results side by side. It is the main numerical tool of exploring, the first step of wrangling, because a table of groups shows patterns and problems at once: groups too small to trust, codes that should not be there, keys that are missing. Every grouped number rests on choices the software makes without comment: which rows each group receives, which rows no group receives, and how the groups are weighted when they are combined again. Rows that no group receives, and rows counted twice, show up when a total is compared with the rows it should account for; rows that a group should not receive, such as refusal codes, show up against the codebook's list of codes; the weighting shows up in what each group is made of.

This page assumes pandas' Series, DataFrame and missing values from [[pandas|The pandas Package]], and the adults' table as built in [[introduction-to-data-wrangling|Introduction to Data Wrangling]]. It is the collection's home of grouped summaries in pandas: `groupby` and its four kinds of apply step, `size` against `count`, missing group keys, and `crosstab` and `pivot_table` with their margins. Simpson's paradox has its home in [[conditional-probability-and-total-probability|Conditional Probability and the Law of Total Probability]] and direct standardization in [[direct-and-indirect-standardization|Direct Standardization]]; this page works both on a difference in means. It follows Wickham (2011, §1–2) and the pandas user guide's "Group by: split-apply-combine". The adults, one row per person, are described as a group of people, not used to estimate figures for the United States, which would need the survey's weights, and no difference on this page is tested except in the third worked problem. The numbers come from `tools/experiments/data-science/grouping-and-pivot-tables.py` in the site's repository, which builds the adults from the public NHANES files and asserts the numbers shown here. It was run on 26 December 2026 with Python 3.13.5, under pandas 2.2.3 (NumPy 2.2.5, SciPy 1.15.2) and under pandas 3.1.1 (NumPy 2.5.5, SciPy 1.18.1, in a separate environment), and printed the same output under both.

## Split, apply, combine

Wickham (2011, p. 1) named a pattern that runs through data analysis: "you break up a big problem into manageable pieces, operate on each piece independently and then put all the pieces back together." He called it the **split-apply-combine** strategy and found it at every stage of an analysis (pp. 1–2): in preparing data ("group-wise ranking, standardization, or normalization"), in summarizing ("calculating marginal means, or conditioning a table of counts by dividing out group sums") and in modeling ("fitting separate models to each panel of panel data"). Among existing tools that use the strategy he lists Excel's pivot tables, "the SQL group by operator, and the by argument to many SAS procedures" (p. 2); the SQL form is the subject of [[sql-aggregate-functions|Aggregate Functions]]. He compares the strategy with map-reduce, in which "the map step corresponds to split and apply, and reduce corresponds to combine", adding that map-reduce's reductions are "much richer than those performed for data analysis" (p. 2); [[data-engineering|Data Engineering]] treats MapReduce. The pandas user guide describes group by in the same three steps: splitting the data into groups, "applying a function to each group independently" and combining the results (pandas development team, 2024).

The adults' table has one row per person, with sex, age, systolic and diastolic pressure (each the mean of up to three readings, with diastolic zeros set to missing), body mass index (BMI), self-rated health and whether the person has a usual place of care.

The three steps, on nine of the adults, the first three in the file from each age group:

{{figure: split-apply-combine.svg | Split-apply-combine on nine adults. The rows are split by age group, the mean systolic pressure is computed within each group, and the three results are combined into one table with a row per group. Each color marks a group, and the group name is also printed on every row.}}

- **Split** the rows into groups by the value of one or more key variables, here age group.
- **Apply** a function to each group separately, here the mean of systolic pressure: (111.33 + 113.33 + 118.67)/3 = 114.44 for the youngest group, 132.22 for the middle group and 153.89 for the oldest.
- **Combine** the results into a new table with one row per group.

Three people per group give unstable means; the oldest group's 153.89 owes much to one adult with a pressure of 202. With all 5,247 adults the same three lines of code give 114.83, 126.32 and 136.85. Wickham (2011, p. 2) notes that his plyr package assumes each piece is processed "only once and independently of all other pieces", so it cannot serve when "each iteration requires overlapping data (like a running mean)" or depends on the previous iteration. A grouped summary by age meets that assumption because each adult belongs to exactly one age group. Whether each row does reach exactly one group is the first thing worth checking, because when it fails nothing reports it.

## groupby in pandas

In pandas the split is `df.groupby(keys)`, and what follows it chooses the apply and combine steps. The pandas user guide sorts the apply step into aggregation, transformation and filtration, with the `apply` method for an operation that fits none of them (pandas development team, 2024). The commonest case, aggregation, reduces each group to one row:

```python
adults.groupby("age_group", observed=True).sbp.agg(["size", "mean", "std", "median"])
```

| Age group | Size | Mean | Standard deviation | Median |
|---|---|---|---|---|
| 18 to 39 | 1,745 | 114.83 | 12.85 | 113.33 |
| 40 to 59 | 1,579 | 126.32 | 18.56 | 124.00 |
| 60 and over | 1,923 | 136.85 | 21.03 | 134.00 |

The table shows more than the rise of the mean with age. The spread rises too, from a standard deviation of 12.85 mm Hg among adults aged 18 to 39 to 21.03 among those 60 and over, and in every group the median is below the mean, which is consistent with a right-skewed distribution; [[normal-distribution|The Normal Distribution]] measures the skew of the same 5,247 pressures. The age groups were made from age by `pd.cut(age, [17, 39, 59, 80])`, which closes each interval on the right; [[enriching-data|Enriching Data]] shows how edges of 18, 40, 60 and 80 would silently leave the adults aged exactly 18 out of every group.

### Size and count

Two counts look alike and are not. `size()` counts the rows in each group; `count()` counts the non-missing values of each column in each group. For the adults grouped by sex:

| Group | Rows (`size`) | Diastolic present (`count`) | BMI present (`count`) |
|---|---|---|---|
| Men | 2,547 | 2,541 | 2,512 |
| Women | 2,700 | 2,691 | 2,664 |

Every adult has a systolic pressure, but 35 men and 36 women have no BMI. A mean BMI by sex (29.25 for men, 30.07 for women) rests on the `count` column, not the `size` column, because pandas' mean skips missing values. Reporting the count next to every grouped statistic shows how much data each one rests on and exposes groups in which values are missing unevenly; a `size` printed beside a mean of a column with gaps overstates its base.

### Missing keys

A row whose key is missing belongs to no group, and by default `groupby` drops it. Self-rated health asks each person to rate their health in general, with the answers excellent, very good, good, fair and poor coded 1 to 5; the codebook adds 7 for refused and 9 for don't know (National Center for Health Statistics, 2020, HUQ_J, variable HUQ010). Three of the adults refused and two did not know; the site's loader sets those codes to missing, so that they are not taken for ratings (the section on frequency tables shows what happens otherwise). `groupby("health")` then returns five groups totaling 5,242 adults, and the five others vanish without a warning. The check is one line: the group sizes should add up to the number of rows, and here they add up to 5,242 against 5,247. `groupby("health", dropna=False)` keeps the five as a sixth group, and the sizes then add up to 5,247.

The sixth group's mean systolic pressure, 105.3 mm Hg, is far below every other group's. Five people are too few to show that adults who decline the question differ in blood pressure, and this page does not test it. The example shows only that a missing key may mark a different kind of respondent rather than a random one. Whether to keep such a group depends on the question; the size check makes it a decision rather than a default. It cannot see a key that is present but wrong, such as a rating entered in the wrong row.

### Transform, filter and apply

Not every apply step reduces a group to one row.

**Transform** returns a result the same length as the group, aligned with the original rows. Wickham's (2011, p. 1) example of group-wise standardization is a natural one here: a systolic pressure of 140 mm Hg is 0.68 standard deviations above the mean of all 5,247 adults, but relative to the person's own age group it is 1.96 standard deviations above the mean for an adult aged 18 to 39 and 0.15 for an adult of 60 or over.

```python
adults["z_in_group"] = (adults.groupby("age_group", observed=True).sbp
                        .transform(lambda s: (s - s.mean()) / s.std()))
```

**Filter** keeps or drops whole groups by a condition on the group. Requiring at least 100 adults in every age group keeps four of the five self-rated health groups (5,033 adults) and drops those who rated their health poor, of whom only 32 are aged 18 to 39.

**Apply** runs any function on each group's rows and combines whatever it returns, so the apply step can be a model. Fitting a least-squares line of systolic pressure on age separately for each sex ([[simple-linear-regression|Simple Linear Regression]]) gives, for men, $\widehat{\text{sbp}} = 108.58 + 0.374 \times \text{age}$ and, for women, $\widehat{\text{sbp}} = 92.06 + 0.673 \times \text{age}$:

```python
def line(d):
    slope, intercept = np.polyfit(d.age, d.sbp, 1)
    return pd.Series({"n": len(d), "intercept": intercept, "slope": slope})

cols = ["age", "sbp"]
adults.groupby("sex")[cols].apply(line)
```

In these lines women's pressure rises with age 1.8 times as fast as men's. The lines predict 119.8 mm Hg for a man of 30 and 112.3 for a woman of 30, but 134.8 and 139.2 at 70: they cross at about age 55. A straight line is a choice of model, and whether the rise is straight was not checked here; the pivot table of means by sex and age group shows the same crossing without a model.

## Frequency and contingency tables

The simplest grouped summary is a count. A **frequency table** gives the number of rows with each value of one categorical variable, `s.value_counts(dropna=False)` in pandas, and it is the first thing to look at for any category, because it shows which values actually occur. On the raw self-rated health codes of the 5,247 adults it shows seven values, not five:

| Code | 1 | 2 | 3 | 4 | 5 | 7 | 9 |
|---|---|---|---|---|---|---|---|
| Adults | 603 | 1,376 | 1,959 | 1,095 | 209 | 3 | 2 |

Codes 7 and 9 are the refusals and the don't-knows. Grouped as they come, they form two more "levels" of health, with mean systolic pressures of 106.89 and 103.00 mm Hg, and any computation that treats the code as a score ranks a refusal as worse than poor health. The check is to compare the set of codes in the column with the codebook's list and to set every code that is not an answer to missing; on the raw column it finds 7 and 9, and on the loader's column nothing. It cannot see a valid code recorded for the wrong answer. [[tables-and-graphs-for-data|Tables and Graphs for Data]] adds the relative and cumulative columns of a frequency table and the bar charts and histograms drawn from it, and [[cleaning-data|Cleaning Data]] treats special codes of this kind in general.

A **contingency table** (or cross-tabulation) counts the rows for every combination of two categorical variables, one on the rows and one on the columns. `pd.crosstab` builds one, with totals if asked:

```python
pd.crosstab(adults.age_group, adults.bp_category, margins=True)
```

The blood pressure categories are those of the 2017 American College of Cardiology and American Heart Association guideline, as defined in [[types-of-numerical-data|Types of Numerical Data]]. They need a diastolic pressure, so this table covers the 5,232 adults who have one. NHANES took each person's readings consecutively at one examination (National Center for Health Statistics, 2020, BPX_J), so the categories describe the readings of that day and are not diagnoses.

| Age group | Normal | Elevated | Stage 1 | Stage 2 | All |
|---|---|---|---|---|---|
| 18 to 39 | 1,142 | 234 | 267 | 99 | 1,742 |
| 40 to 59 | 568 | 229 | 409 | 372 | 1,578 |
| 60 and over | 382 | 352 | 419 | 759 | 1,912 |
| All | 2,092 | 815 | 1,095 | 1,230 | 5,232 |

**Example (a total summed with its parts).** "The number of adults is the sum of the All column" sounds right and gives 10,464, twice the 5,232 adults, because the All column ends with the All row, which is itself the total of the rows above it. Summing every cell of the table gives four times the number. The table with its margins is a display, not data to compute on. The check is that every total computed from it equals the row count it should describe: the corner cell is 5,232, and so is the sum of the twelve inner cells. [[structuring-data|Structuring Data]] meets the same failure in a published file whose rows include totals of other rows.

Counts are hard to compare across rows of different sizes, so contingency tables are usually read as percentages, and the choice of denominator decides the question answered. `normalize="index"` divides each row by its total, giving the distribution of categories within each age group:

| Age group | Normal | Elevated | Stage 1 | Stage 2 |
|---|---|---|---|---|
| 18 to 39 | 65.6% | 13.4% | 15.3% | 5.7% |
| 40 to 59 | 36.0% | 14.5% | 25.9% | 23.6% |
| 60 and over | 20.0% | 18.4% | 21.9% | 39.7% |

About two thirds of the adults aged 18 to 39 have readings in the normal category, and about two fifths of those 60 and over in stage 2. `normalize="columns"` answers the other question, the age distribution within each category: of the adults whose readings fall in stage 2, 61.7% are 60 or over and 8.0% are aged 18 to 39. "What share of older adults are in stage 2?" (39.7%) and "what share of the adults in stage 2 are older?" (61.7%) are different questions, and confusing them is a common error in reading such tables. The same distinction between conditioning on rows and on columns, $P(A \mid B)$ against $P(B \mid A)$, is the subject of [[conditional-probability-and-total-probability|Conditional Probability and the Law of Total Probability]].

## Pivot tables

A **pivot table** generalizes the contingency table: instead of counting the rows in each cell, it computes any statistic of a numerical variable over them. One key goes on the rows, another on the columns, and `aggfunc` names the statistic:

```python
adults.pivot_table(values="sbp", index="sex", columns="age_group",
                   aggfunc="mean", margins=True, observed=True)
```

| Mean systolic (mm Hg) | 18 to 39 | 40 to 59 | 60 and over | All |
|---|---|---|---|---|
| Men | 119.31 | 126.49 | 134.93 | 127.41 |
| Women | 110.83 | 126.18 | 138.85 | 125.37 |
| All | 114.83 | 126.32 | 136.85 | 126.36 |

The crossing found by the regression lines is visible directly. Among these adults, men's mean is 8.5 mm Hg above women's at 18 to 39, practically the same at 40 to 59, and 3.9 mm Hg below at 60 and over; these differences describe the 5,247 adults and were not tested. A table of means by sex alone, or by age alone, could not show this. The pivot table shows how the difference between two groups depends on a third variable, which a statistician calls an **interaction**.

Three practical points apply to every pivot table.

- **Margins are computed from the rows, not from the cells.** The "All" entries are means over all the adults in that row or column, so they weight each cell by its size. The mean of the three age-group means in the bottom row is 126.00 mm Hg, not the 126.36 in the corner, because the age groups have different sizes. `margins=True` gives the size-weighted version, which is usually the one wanted; the check on a hand-made margin is to compare it with the mean computed from all the rows at once.
- **Every cell needs its count.** A pivot table of means should be read with the contingency table of the same keys, here 824, 743 and 980 men and 921, 836 and 943 women in the three age groups. A mean from five people and a mean from 900 look alike in a pivot table. A combination with no rows has no mean, and pandas shows it as `NaN`: a fact about the data, not an error.
- **A pivot table is a groupby in another shape.** `adults.groupby(["sex", "age_group"], observed=True).sbp.mean().unstack()` gives the same body as the table above; `unstack` moves the second key from the rows to the columns. `pivot_table` adds the margins, but the computation is the same split-apply-combine.

Which variable goes on the rows is partly a matter of layout, since tables with few columns read better on narrow screens, and partly a matter of the comparison wanted: values side by side in a row are easier to compare than values in a column.

## When the groups differ in composition

Grouped comparisons have a trap that no row count exposes: two groups can differ in composition. NHANES asks every participant whether there is a place they usually go when they are sick or need advice about their health (National Center for Health Statistics, 2020, HUQ_J, variable HUQ030). Of the adults, 992 answered that there is no such place and 4,254 named one place or more than one; one did not know and is left out. Adults with no usual place of care have a crude mean systolic pressure of 122.97 mm Hg, against 127.16 for those with one: 4.2 mm Hg lower. Split by age, the comparison turns over:

| Mean systolic (mm Hg) | 18 to 39 | 40 to 59 | 60 and over | All ages (crude) |
|---|---|---|---|---|
| No usual place of care | 116.03 | 127.26 | 142.46 | 122.97 |
| Usual place of care | 114.24 | 126.15 | 136.38 | 127.16 |

In every age group the adults with no usual place of care have the higher mean, by 1.8, 1.1 and 6.1 mm Hg. The comparison reverses when the groups are combined. A reversal of this kind is known as **Simpson's paradox**, though nothing in it is contradictory. [[confounding-and-causal-diagrams|Confounding and Causal Diagrams]] reads Simpson's paradox as confounding, on diabetes among former and never smokers by age, and gives the backdoor criterion for deciding when adjusting for a variable is right.

{{figure: crude-and-age-specific.svg | Left: mean systolic pressure by age group; adults with no usual place of health care have the higher mean in every group. Right: the share aged 60 and over is 14.8% among adults with no usual place of care and 41.7% among those with one, which is why the crude means, 123.0 and 127.2, point the other way.}}

The explanation is in the age composition. A crude mean is a weighted average of the age-specific means, each weighted by the share of the group in that age band. Among the adults with no usual place of care, 58.3% are 18 to 39, 26.9% are 40 to 59 and 14.8% are 60 or over; among those with one, 27.4%, 30.8% and 41.7%. Their mean ages are 39.0 and 52.4 years (NHANES records ages of 80 and over as 80, which applies to 350 of the adults). Pressure rises steeply with age, so the crude mean of the group with the older age mix is pulled up by its composition, not by higher pressure at any given age. A crude death rate is a weighted average of age-specific rates in the same way, with the population's age shares as weights, as [[crude-rates-and-their-precision|Crude Rates and Their Precision]] proves.

The remedy is to compare the groups as if they had the same composition. **Direct standardization** applies each group's age-specific means to one standard set of weights. With the age distribution of all 5,247 adults as the standard (33.26% aged 18 to 39, 30.09% aged 40 to 59, 36.65% aged 60 and over),

$$\bar{y}^{\,\text{std}} = \sum_{k} w_k\, \bar{y}_k,$$

where $\bar{y}_k$ is the group's mean in age band $k$ and $w_k$ the standard share of that band. For adults with no usual place of care this is $0.3326 \times 116.03 + 0.3009 \times 127.26 + 0.3665 \times 142.46 = 129.10$, and for those with one 125.94. On a common age structure, adults with no usual place of care are 3.2 mm Hg higher, the opposite of the crude comparison. [[direct-and-indirect-standardization|Direct Standardization]] develops the method for death rates, works an example in which every age-specific rate fell while the crude rate rose, and gives the method's variance.

Standardization over three bands cannot see differences in age within a band, and the 60 and over band runs from 60 to 80. Here those differences run the other way: in every band the adults with no usual place of care are the younger, with mean ages of 27.35 against 28.35, 49.19 against 49.96 and 66.41 against 70.00 years. So age within the bands does not explain their higher means. With six bands of about ten years instead of three, their mean is higher in all six, by 0.98 to 8.31 mm Hg, though the smallest of the twelve cells holds 39 adults.

Two cautions remain. The standardized figure depends on the standard chosen, and it is a summary for comparison, not a description of either group as it is. And age is the only variable checked here: body mass index, sex and race and Hispanic origin may also differ between the groups and affect blood pressure, and an age-standardized comparison would still be confounded by any of them. How much of the 3.2 mm Hg would remain after adjusting for them was not computed; [[confounding-and-causal-diagrams|Confounding and Causal Diagrams]] says which variables it is right to adjust for. The age-specific gaps also carry sampling error of their own, which the third worked problem below measures.

## Worked problems

The three problems extend the reversal between adults with and without a usual place of care. Their numbers come from the worked-problems part of `tools/experiments/data-science/grouping-and-pivot-tables.py`, which gives the same results under pandas 2.2.3 and 3.1.1.

**Problem 1 (how much of the crude difference is age).** The crude means, 122.97 and 127.16 mm Hg, differ by $-4.2$ mm Hg, while every age-specific difference is positive. Split the crude difference exactly into a part due to the different age mixes and a part due to the different pressures within age groups.

*Approach.* Write $w_{gk}$ for the share of group $g$ in age band $k$ and $\bar{y}_{gk}$ for its mean there, with $g = 1$ for no usual place and $g = 2$ for a usual place. The crude mean of each group is $\bar{y}_g = \sum_k w_{gk} \bar{y}_{gk}$, as the section on composition stated. For each band,

$$w_{1k}\bar{y}_{1k} - w_{2k}\bar{y}_{2k} = (w_{1k} - w_{2k})\,\frac{\bar{y}_{1k} + \bar{y}_{2k}}{2} + (\bar{y}_{1k} - \bar{y}_{2k})\,\frac{w_{1k} + w_{2k}}{2},$$

which can be checked by multiplying out the right side: the cross terms $w_{1k}\bar{y}_{2k}$ and $w_{2k}\bar{y}_{1k}$ cancel and each remaining term appears twice with a factor of one half. Summing over $k$ splits $\bar{y}_1 - \bar{y}_2$ into a **composition** term, the difference in age shares valued at the average pressure of the band, and a **within-age** term, the difference in pressure weighted by the average share of the band.

*Result.* The composition term is $-7.0$ mm Hg and the within-age term $+2.8$, which add to the crude $-4.2$. The adults with no usual place of care would have a mean 7.0 mm Hg lower on account of their younger age mix alone; their higher pressure at each age gives back 2.8 of it. The split is exact for any two groups and any bands, because it is an identity applied band by band. It is not the only exact split, though. Valuing the share differences at $\alpha\bar{y}_{1k} + (1-\alpha)\bar{y}_{2k}$ and the mean differences at $(1-\alpha)w_{1k} + \alpha w_{2k}$ also adds up to $w_{1k}\bar{y}_{1k} - w_{2k}\bar{y}_{2k}$ for every $\alpha$ between 0 and 1 (multiplying out, the cross terms again cancel). The composition term is linear in $\alpha$, so its range is set by the two ends: $-6.4$ at $\alpha = 0$ (group 2's means) and $-7.6$ at $\alpha = 1$ (group 1's means), with the within-age term running from $+2.2$ to $+3.4$. The symmetric choice $\alpha = 1/2$ used above is the usual one; for every $\alpha$ from 0 to 1, the age composition term exceeds the whole crude difference in size.

**Problem 2 (does the answer depend on the standard?).** Direct standardization used the age distribution of all 5,247 adults. Would another standard over the same three bands reverse the comparison again?

*Approach and proof.* The standardized difference is $\sum_k w_k \bar{y}_{1k} - \sum_k w_k \bar{y}_{2k} = \sum_k w_k d_k$, where $d_k = \bar{y}_{1k} - \bar{y}_{2k}$ and the standard weights $w_k$ are nonnegative and sum to 1. A weighted average of numbers lies between the smallest and the largest of them, so the standardized difference lies between $\min_k d_k$ and $\max_k d_k$. Here $d = (1.80, 1.11, 6.07)$, all positive, so every standard over these bands gives a positive difference between 1.11 and 6.07 mm Hg. No choice of standard can restore the crude ordering. [[direct-and-indirect-standardization|Direct Standardization]] proves the companion result for rates, that lower rates at every age give a lower adjusted rate under any standard; the bound here is the same argument with both ends kept.

*Result.* With the age mix of all adults the difference is 3.16 mm Hg (the $129.10 - 125.94$ of the section on composition); with the age mix of the adults with no usual place, which is the youngest, it is 2.24; with the mix of those with a usual place, 3.37. The size depends on the standard, but the sign does not. When the $d_k$ have mixed signs, the same argument shows that the sign can depend on the standard, and then no single standardized figure summarizes the comparison.

**Problem 3 (are the age-specific gaps larger than chance?).** The three gaps of 1.8, 1.1 and 6.1 mm Hg rest on groups as small as 147 adults. Test each one.

*Approach.* Within each age band the two groups are independent samples whose spreads need not be equal, so the comparison is Welch's two-sample statistic $t = (\bar{y}_1 - \bar{y}_2) / \sqrt{s_1^2/n_1 + s_2^2/n_2}$ with the Welch–Satterthwaite degrees of freedom, as [[welch-t-test|Welch's t-Test and Unequal Variances]] derives. The unit of independence is the adult, treated as if drawn by simple random sampling. The three tests form one family, the question being whether any age band shows a gap, so Holm's correction is applied within it.

| Age group | $n_1$, $n_2$ | $s_1$, $s_2$ | Standard error | $t$ | Degrees of freedom | Two-sided p | Holm-adjusted p |
|---|---|---|---|---|---|---|---|
| 18 to 39 | 578, 1,167 | 13.47, 12.50 | 0.67 | 2.69 | 1,078 | 0.0074 | 0.0147 |
| 40 to 59 | 267, 1,311 | 21.38, 17.93 | 1.40 | 0.79 | 346 | 0.43 | 0.43 |
| 60 and over | 147, 1,776 | 23.91, 20.71 | 2.03 | 2.99 | 165 | 0.0032 | 0.0097 |

*Reading.* Under simple random sampling, the gaps among the youngest and the oldest adults are larger than sampling variation would usually produce, and both stay below 0.05 after Holm's correction; the middle gap is not. NHANES is not a simple random sample. [[survey-weights|Survey Weights and the Horvitz–Thompson Estimator]] gives two reference values for 5,182 of these adults: Kish's factor of 2.33 from the weights alone, which ignores clustering and stratification, and a design-based design effect of 3.45 for their mean systolic pressure; it notes that clustering raises real design effects and stratification can lower them. The design effect of a difference within an age band was not measured. On this page's computation, dividing each $t$ by $\sqrt{2.33}$ gives 1.76 and 1.96 (two-sided p about 0.08 and 0.05), and by $\sqrt{3.45}$ gives 1.45 and 1.61 (about 0.15 and 0.11), with the same degrees of freedom; with the 15 design degrees of freedom that survey-weights uses, the p-values would be larger still. These tests are a screen, not a final answer. A design-based test with the survey's strata, primary sampling units and examination weights was not run. In these adults the reversal is a fact of the data whatever the tests say. Problem 1 shows that the crude ordering comes from age composition, which here outweighs the within-age gaps ($-7.0$ against $+2.8$ mm Hg); the tests ask only whether gaps like these would recur beyond the sample.

## A grouped number is only as good as its rows and weights

Every grouped summary on this page came down to two questions: which rows each number rests on, and how those rows are weighted when groups are combined. pandas answers both without comment. It drops rows whose key is missing, so five adults fell out of the health groups; it computes a mean over the non-missing values, so a mean BMI rests on fewer adults than the group holds; its margins weight cells by their size, so 126.36 and not 126.00; and a crude mean weights each group by its own age mix, so adults with no usual place of care looked lower when, band by band, they were higher. Where rows are dropped or counted twice, comparing a total with the row count catches it; codes that are not answers need the codebook's list, and neither check sees a value that is present but wrong. Where the failure is a matter of weights, the check is to look at the composition of the groups being compared, and a standardized comparison is only as complete as the list of variables standardized for.

[[structuring-data|Structuring Data]] reshapes tables such as the NHANES examination file, which stores three readings side by side, into the one-row-per-observation form that grouping assumes. [[enriching-data|Enriching Data]] adds columns by joins, with the checks that catch a bad key, and derives group keys by binning. [[confounding-and-causal-diagrams|Confounding and Causal Diagrams]] gives the backdoor criterion for when the stratified rather than the combined comparison answers a question. [[visualizing-multiple-features|Visualizing Data with Multiple Features]] and [[exploratory-data-analysis|Performing Exploratory Data Analysis]] draw the same comparisons as plots and use grouped summaries within a whole exploratory analysis.

## In Python

```python
import pandas as pd

# adults: one row per adult with sex, age, care, sbp, dbp, bmi, health, bp_category
adults["age_group"] = pd.cut(adults.age, [17, 39, 59, 80], labels=["18-39", "40-59", "60+"])

adults.groupby("age_group", observed=True).sbp.agg(["size", "mean", "std", "median"])
cols = ["dbp", "bmi"]
adults.groupby("sex")[cols].agg(["size", "count"])               # rows against non-missing values
adults.groupby("health", dropna=False).sbp.agg(["size", "mean"])  # keep the missing-key group

pd.crosstab(adults.age_group, adults.bp_category, margins=True)
pd.crosstab(adults.age_group, adults.bp_category, normalize="index")   # row percentages

adults.pivot_table(values="sbp", index="sex", columns="age_group",
                   aggfunc="mean", margins=True, observed=True)

# direct standardization over age groups
spec = adults.pivot_table(values="sbp", index="care", columns="age_group",
                          aggfunc="mean", observed=True)
w = adults.age_group.value_counts(normalize=True).sort_index()
(spec * w).sum(axis=1)

# checks: every total against the rows it should account for
adults.groupby("health").size().sum() == len(adults)     # False here: 5,242 of 5,247
ct = pd.crosstab(adults.age_group, adults.bp_category, margins=True)
ct.loc["All", "All"] == adults.bp_category.notna().sum() # the corner, not ct["All"].sum()
set(adults.health.dropna()) <= {1, 2, 3, 4, 5}           # no refusal codes left as ratings
```

`observed=True` restricts grouping by a categorical key to the categories that occur. In pandas 2.2.3 the default is `False`, and `groupby` and `pivot_table` with a categorical key issue a `FutureWarning` when the argument is not given (checked on 26 December 2026; `crosstab` did not warn). pandas 3.0.0 changed the default to `True` for `groupby` (pandas development team, 2026a, 2026b) and for `pivot_table` (pandas development team, 2026c), so under pandas 3.1.1 the argument changes nothing here and is kept for code that must run under both.

## References

- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographic Variables and Sample Weights (DEMO_J), Blood Pressure (BPX_J), Body Measures (BMX_J) and Hospital Utilization and Access to Care (HUQ_J) data files and documentation. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- pandas development team (2024). Group by: split-apply-combine. *pandas 2.2 user guide*. https://pandas.pydata.org/pandas-docs/version/2.2/user_guide/groupby.html
- pandas development team (2026a). *What's new in 3.0.0 (January 21, 2026)*. pandas documentation. https://pandas.pydata.org/docs/whatsnew/v3.0.0.html
- pandas development team (2026b). pandas.DataFrame.groupby. *pandas 3.1.2 API reference* (accessed 26 December 2026). https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.groupby.html
- pandas development team (2026c). pandas.DataFrame.pivot_table. *pandas 3.1.2 API reference* (accessed 26 December 2026). https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.pivot_table.html
- Wickham, H. (2011). The split-apply-combine strategy for data analysis. *Journal of Statistical Software*, 40(1), 1–29. https://doi.org/10.18637/jss.v040.i01
