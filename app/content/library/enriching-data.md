---
title: Enriching Data
summary: Adding information to a table by joining, stacking or deriving, each step beside the check that catches its silent failure. pandas joins with how, validate, indicator and pandas 3's anti joins; a join on a non-unique key that turns 2,808 rows into 12,315,888, predicted from key counts; weekly NCHS death counts joined to Census populations for 2019 state crude rates, checked against the published national rate; stacking two NHANES cycles whose household variables were recoded; derived features, and the right-closed lowest edge in pd.cut that drops 144 adults aged 18. Worked problems predict a join's size, account for 8,881 missing deaths and reconcile two binnings.
tags: data science, data wrangling, joins, merge, concatenation, record linkage, feature engineering, binning, pandas, NHANES, Census, mortality
parent: data-wrangling
---

Enriching a table (joining, stacking, deriving) fails without errors, so each step needs a check that fires on its failure. Joining 2,808 weekly NCHS death counts by state name to a Census file with 4,644 rows per state returned 12,315,888 rows, predictable from the key counts on each side; `validate="many_to_one"` refuses it. After `indicator=True` exposed New York City and four regional totals, the counts and Vintage 2019 populations give a 2019 United States crude death rate of 867.0 per 100,000 against the published 869.7; estimated from the first and last weeks, the MMWR year's dates account for all but 483 of the 8,881 missing deaths. State crude rates (deaths by state of occurrence) run from 602.9 (Utah) to 1,273.2 (West Virginia). `pd.cut` with a right-closed lowest edge dropped 144 adults aged 18 without a warning under pandas 2.2.3 and 3.1.1. Limits: each check sees only what it compares; one year of crude rates; the cause of the 483 deaths was not separated.

The National Center for Health Statistics (NCHS) publishes weekly counts of deaths for every state. In the 52 weeks of 2019, California recorded 268,775 deaths and West Virginia 22,817, which mostly says that California has more people. To compare states the counts need a denominator, and the denominator is in a different file from a different agency, the Census Bureau's population estimates. Combining the two gives a death rate per 100,000 people, and with it a different picture: West Virginia's rate, 1,273.2, is nearly twice California's, 680.2.

**Enriching** a dataset means adding information it does not contain, by joining another table, by stacking more records of the same kind, or by deriving new variables from existing ones. It is where wrangling most often goes wrong without a visible error, because a join that matches the wrong rows, or too many, still returns a table, and a sum over a column of text still returns a value. Each enrichment step leaves something that ought to hold afterward (a row count, a unique key, a total that matches a published figure, a numeric type), and comparing that quantity before and after is the check that catches the step's failure.

This page assumes pandas' Series, DataFrame and alignment by label from [[pandas|The pandas Package]], the Census population file and the MMWR weeks from [[structuring-data|Structuring Data]], and missing values from [[cleaning-data|Cleaning Data]]. It is the collection's home of joins in pandas (`merge` with `how`, `validate` and `indicator`), stacking with `pd.concat`, harmonizing variables recoded between survey releases, and derived features and binning with `pd.cut`. The relational theory of joins and their SQL syntax are in [[sql-joins|Join Queries]]. It follows the pandas documentation and Wickham (2014, §3.5). Every number not credited to a publication comes from `tools/experiments/data-science/enriching-data.py` in the site's repository, run on 26 December 2026 with Python 3.13.5 twice: with pandas 2.2.3 and NumPy 2.2.5, the installation the collection's scripts use, and with pandas 3.1.1 and NumPy 2.5.5 in a separate virtual environment. The two runs printed the same numbers, except that the second environment had no SciPy, so the page's one p-value comes from the first run (SciPy 1.15.2); where the versions behave differently, both are given.

## Joins and what each type keeps

A **join** (in pandas, a merge) combines two tables by matching the values of one or more **key** columns. Rows of the left table are paired with rows of the right table that have the same key, and the result has the columns of both.

```python
merged = left.merge(right, on="SEQN", how="left")
merged = left.merge(right, left_on="name", right_on="NAME", how="inner")   # keys named differently
```

The `how` argument decides what happens to rows whose key appears in only one table (pandas development team, 2024a):

- **inner** keeps only keys found in both tables;
- **left** keeps every row of the left table, with missing values in the right table's columns where there is no match;
- **right** does the same for the right table;
- **outer** keeps every key from either table, with missing values on whichever side has no match.

The NHANES 2017 to 2018 files show each case. The demographics file `DEMO_J` has 9,254 people and the blood pressure examination file `BPX_J` 8,704. A left join of demographics to blood pressure keeps 9,254 rows, 550 of them without examination data; an inner join keeps the 8,704 who were examined. The weight history questionnaire `WHQ_J` was put to participants aged 16 and over (National Center for Health Statistics, 2020b), and its 6,161 records are exactly the 6,161 participants of that age in the demographics file. It overlaps only partly with the body measurement file `BMX_J` (8,704 examined people of all ages). Their outer join has 9,037 rows: 5,828 people in both, 333 who answered the questionnaire but were not examined, and 2,876 examined people with no questionnaire, all of them aged 15 or under, below the questionnaire's age range.

A left, right or outer join fills the other table's columns with missing values wherever a key is unmatched; an inner join drops those rows instead. Neither is a free choice. An inner join of the questionnaire and the examination keeps the 5,828 examined participants aged 16 and over, so it quietly restricts every later result to them; that may be exactly what is wanted, but it should be stated.

### Checking keys: validate, indicator and row counts

A join checked by nothing is an act of faith; pandas offers two arguments that turn it into a checked operation, and a count of rows adds a third check.

`validate` declares how many rows each key should match on each side, and raises an error if the data disagree: `"one_to_one"` checks that the keys are unique in both tables, `"one_to_many"` in the left, and `"many_to_one"` in the right (pandas development team, 2024a). A respondent number identifies one participant in each NHANES file, so a join of two NHANES files on `SEQN` can declare `validate="one_to_one"`; every such join in this page's script passes it.

`indicator=True` adds a column `_merge` whose value is `both`, `left_only` or `right_only` for each row. Counting it with `value_counts()` gives the size of every part of the join in one line, which is the quickest way to see whether a join did what was expected. pandas 3.0 added two join types for the unmatched rows alone, `how="left_anti"` and `how="right_anti"`, which keep only the keys of one table that are not in the other (pandas development team, 2026). Under pandas 3.1.1 each lists the unmatched names of the death-rate example below in one call; pandas 2.2.3 does not accept them and raised an error on that example.

A third check is to count rows before and after. A left join on a key that is unique in the right table returns exactly as many rows as the left table had, because each left row meets at most one right row. If it returns more, the right key was not unique. The count says nothing about which rows were paired, and `validate` says nothing about whether the keys mean the same thing in both tables; the death-rate example below needs both, and a check of totals besides.

One behavior of pandas differs from SQL and deserves a warning. The pandas documentation, in its 2.2 and 3.1.2 versions alike (pandas development team, 2024a, 2026), notes that "If both key columns contain rows where the key is a null value, those rows will be matched against each other. This is different from usual SQL join behaviour and can lead to unexpected results." Rows with missing keys should be removed or examined before a join.

### When a join multiplies rows

A join on a key that repeats on both sides multiplies rows, and pandas raises no error. Suppose the 2019 weekly death counts, 2,808 rows (54 jurisdictions for 52 weeks), are joined by state name to the Census Bureau's 2021 population file, `sc-est2021-alldata6.csv` (U.S. Census Bureau, 2022). That file does not have one row per state: it has 4,644, one for each combination of sex, Hispanic origin, race and age (single years from 0 to 84, then 85 and over), including rows whose sex or origin is a total of other rows ([[structuring-data|Structuring Data]] describes it). The join pairs every weekly row of a state with all 4,644 of that state's population rows. The result has 12,315,888 rows, and the deaths column, summed over it, totals 12,965,606,820, about 2,266 times the 5,721,228 deaths in the weekly rows. Both numbers can be predicted before running the join, as the first worked problem shows. No error is raised, because a many-to-many join is a legitimate operation; it is simply not the one intended. A count of rows afterward, against the 2,808 that a join to one population per state would keep, shows the mistake at once.

`validate="many_to_one"` catches it before any rows are made:

```
MergeError: Merge keys are not unique in right dataset; not a many-to-one merge
```

That is the whole message under pandas 2.2.3; under pandas 3.1.1 the message goes on with a list of the duplicated keys, starting here with Alabama.

The fix is to reduce the right table to one row per key before joining, here by selecting the total rows or by summing the detailed ones. The general rule is to know the grain of each table, what one row represents, before joining it, and to state it with `validate`.

## State death rates from two agencies' files

The goal is the crude death rate of each state in 2019,

$$\text{crude rate} = \frac{\text{deaths}}{\text{population}} \times 100{,}000,$$

from two public files: the NCHS weekly death counts by state for 2014 to 2019 (National Center for Health Statistics, 2021) and the Census Bureau's Vintage 2019 estimates of state population on 1 July 2019 (U.S. Census Bureau, 2019). The midyear population stands in for the person-years lived during the year, which makes the result a rate in the strict sense, as [[rates-in-public-health|Rates in Public Health]] shows. [[crude-rates-and-their-precision|Crude Rates and Their Precision]] discusses what a crude rate measures and why it is not the right comparison between populations of different ages, which [[direct-and-indirect-standardization|Direct Standardization]] addresses.

**Step 1: make the grain match.** The deaths are weekly; the populations are annual. Summing the weekly all-cause counts for MMWR year 2019 gives one row per jurisdiction, 54 rows. The 52 MMWR weeks of 2019, the epidemiological weeks that [[structuring-data|Structuring Data]] explains, run from Sunday, 30 December 2018 to Saturday, 28 December 2019 (the file's first week of 2019 ends on 5 January and its last on 28 December), so this "year" has 364 days.

The sum needs numbers. The data portal's classic CSV export of the weekly file was found answering 410 Gone on 26 December 2026; its response gives the export as deprecated on 7 October 2026 and shut off on 22 December 2026. The newer export, which the site's loader has read since December 2026, writes counts with thousands separators ("3,381"), so `pd.read_csv` with no options reads the all-cause column as text under pandas 2.2.3 and 3.1.1. Summed by jurisdiction, the text raises no error (the national "total" begins `58,30558,363`), and the failure surfaces only when that sum is divided by a population (`TypeError`) after the join; a dtype check right after reading fires first, and with `thousands=","` the 2019 national total is 2,845,957. [[cleaning-data|Cleaning Data]] works through the case in full. A dtype check cannot see a column of the right type holding wrong numbers, which is what the comparison with a published total in Step 4 is for.

**Step 2: join with an indicator.** The Census file has 57 rows. An outer join on the name, with `indicator=True` and `validate="one_to_one"`:

```python
first = deaths.merge(pop, on="name", how="outer", indicator=True, validate="one_to_one")
first["_merge"].value_counts()      # both 53, right_only 4, left_only 1
```

`validate` passes, because each name occurs once on each side. The join's 58 rows, more than either table's 54 or 57, already say that some names failed to match; the indicator shows which.

{{figure: join-indicator.svg | The outer join of the 54 jurisdictions in the death counts with the 57 rows of the Census file, as reported by indicator=True. Fifty-three names match. New York City appears only in the death counts; the four Census regions appear only in the population file.}}

The unmatched rows explain themselves once listed. The death counts treat New York City as its own jurisdiction, separate from the rest of New York State; the Census file has no row for the city. The Census file has rows for the Northeast, Midwest, South and West regions, which are totals of states. An inner join would have dropped the 54,052 deaths in New York City without a word. A sum over all 57 Census rows would have counted every resident of the states three times, once in the national row, once in a region and once in a state: it comes to 987,912,263, three times the national population plus Puerto Rico's.

**Step 3: fix the keys, then join again.** New York City's deaths are added to New York State's, the Census rows are restricted to the nation, the states, the District of Columbia and Puerto Rico, and the join is repeated. Now all 53 rows match, `validate="one_to_one"` passes, and the 51 state and District of Columbia populations sum to 328,239,523, exactly the national figure, which confirms that the right rows were kept. The weekly file's national row is likewise the sum of the 50 states, the District of Columbia and New York City, without Puerto Rico, so the national rate divides deaths and population over the same territory.

**Step 4: compute and check.** For the United States, 2,845,957 deaths over a population of 328,239,523 gives a crude rate of 867.0 per 100,000. The published crude death rate for 2019 is 869.7 (Murphy, Kochanek, Xu and Arias, 2024, Table 6). The difference is 0.3%, and it lies in the deaths, not the population: the published rate rests on 2,854,838 deaths of United States residents (Murphy et al., 2024, Table 1, which excludes deaths of nonresidents), and that number divided by the same 328,239,523 people gives 869.7. The weekly file has 8,881 fewer deaths.

The MMWR year accounts for most of the 8,881. It is one day short of a calendar year, which accounts for about 7,800 of them at the year's average of 7,819 deaths a day; scaling the rate by 365/364 gives 869.4. It also runs from 30 December to 28 December rather than over the calendar year, and the weeks at its two ends had more deaths than the average week; the second worked problem estimates from those weeks that the actual dates leave 483 deaths, 0.02% of the total, unexplained. The file's description names a difference that could account for a residual of that size: its counts "may differ slightly from final data due to differences in processing, recoding, and imputation" (National Center for Health Statistics, 2021). The file also counts deaths by place of occurrence, while the published figure counts deaths of residents; nationally that matters only through deaths of people who live abroad, which the description does not address. Whether either makes up the 483 was not separated here. A small difference from an authoritative figure, explained down to 0.02%, is strong evidence that the join and the arithmetic are right; a large or unexplained one would send the analyst back.

The state rates range widely, and the table below sets the three lowest and three highest beside each state's share of residents aged 65 and over, computed from the Census Bureau's estimates for 1 July 2020 in the 2021 file above (U.S. Census Bureau, 2022). These rates divide the deaths that occurred in each state, as the weekly file counts them (National Center for Health Statistics, 2021), by its resident population, so a state whose hospitals treat residents of neighboring states counts deaths that rates by state of residence assign elsewhere; the size of that shift for each state was not measured here.

| State | Crude death rate, 2019, per 100,000 | Aged 65 and over, 2020 |
|---|---|---|
| Utah | 602.9 | 11.4% |
| Alaska | 615.5 | 12.8% |
| California | 680.2 | 14.7% |
| Maine | 1,102.4 | 21.2% |
| Tennessee | 1,105.7 | 16.7% |
| West Virginia | 1,273.2 | 20.4% |

New York, with New York City included, has 792.2 and Puerto Rico 917.9. On the site's reading of these two columns, age accounts for part of the spread, a reading the correlation is consistent with but does not establish. Across the 50 states and the District of Columbia, the crude rate and the share aged 65 and over have a Spearman rank correlation of 0.50 (51 jurisdictions; two-sided p = 0.0002, the chance of a correlation this large between two unrelated rankings of 51). Utah and Alaska have the lowest and third-lowest shares of older residents, and Maine and West Virginia the highest and third-highest. Tennessee does not fit: it has the second-highest crude rate and ranks 28th of 51, counting from the oldest, in its share aged 65 and over, so its share of older residents does not explain its rank. Separating age from the rest takes deaths by age, and [[direct-and-indirect-standardization|Direct Standardization]] shows, with 2021 figures, Maine's crude rate 49% above Alaska's while its age-adjusted rate is the lower of the two. Indirect standardization needs less from each state: its total deaths, which the weekly file provides, and its population by age, applied to a standard set of age-specific rates; [[indirect-standardization-and-the-standardized-mortality-ratio|Indirect Standardization and the Standardized Mortality Ratio]] compares Maine, Alaska, Florida and Utah that way with 2021 figures.

The example follows a sequence that applies to enriching a table from any external source:

1. Find a source with a key that matches.
2. Reduce both tables to the same grain, and check the types of the columns to be summed or divided.
3. Join with an indicator, and inspect every unmatched key.
4. Fix the keys at their source rather than dropping the rows.
5. Join again with `validate`.
6. Check the result against a total or a published figure.

Where two sources share no reliable key at all, as with people's names spelled differently in two registers, an exact join is impossible, and matching becomes a problem of record linkage: deciding which records in the two sources describe the same unit. [[near-duplicate-detection|Near-Duplicate Detection]] works through the related problem for web pages, including how to find candidate pairs without comparing every pair.

## Stacking records and harmonizing recoded variables

Joining adds columns. **Concatenation** adds rows: records of the same kind from another file, period or place. `pd.concat([a, b], ignore_index=True)` stacks two tables, aligning columns by name; a column present in only one table is filled with missing values for the other's rows, and `join="inner"` keeps only the shared columns instead (pandas development team, 2024b). Wickham (2014, §3.5, pp. 11–12) describes data "about a single type of observational unit spread out over multiple tables or files", which "are often split up by another variable, so that each represents a single year, person, or location". His remedy adds to each table "a new column that records the original file name" before combining them, and he notes that when the structure changes over time, with "different variables, the same variables with different names" and the like, each file may need tidying on its own before they are combined.

The NHANES demographics files of two survey cycles show the second case. Stacking 2015 to 2016 (`DEMO_I`, 9,971 people, 47 columns) and 2017 to 2018 (`DEMO_J`, 9,254 people, 46 columns), with a `cycle` column added, gives 19,225 rows and 52 columns. The respondent numbers do not overlap between cycles, so `SEQN` is still unique, which the script checks. But the column sets differ. Five columns exist only in 2015 to 2016 (`DMDHRAGE`, `DMDHRBR4`, `DMDHREDU`, `DMDHRMAR`, `DMDHSEDU`) and four only in 2017 to 2018 (`DMDHRAGZ`, `DMDHREDZ`, `DMDHRMAZ`, `DMDHSEDZ`); `join="inner"` keeps the 42 shared columns and `cycle`, 43 in all. All nine describe the household reference person, or for `DMDHSEDU` and `DMDHSEDZ` that person's spouse. NHANES defines the reference person as the first member aged 18 or over on the household roster who owns or rents the residence (National Center for Health Statistics, 2020a). The 2017 to 2018 documentation explains four of the changes: "Due to disclosure concerns, the household reference person's age in years variable was recoded to a categorical variable (<20, 20-39, 40-59, or 60+ years)", the reference person's and the spouse's education were recoded from five categories to three, and the reference person's marital status from six to three (National Center for Health Statistics, 2020a). The reference person's country of birth, `DMDHRBR4`, has no counterpart in the 2017 to 2018 file.

A recoded column is not a new name for the old one, so the two cycles cannot be stacked under one name directly. **Harmonizing** them means converting the more detailed version to the coarser one: cutting the 2015 to 2016 ages, which run from 18 to 80 (where 80 stands for 80 and over; National Center for Health Statistics, 2017), into the same four groups. Each row is a participant, and the variable describes the participant's household reference person, so the resulting shares are shares of participants by the age group of their household's reference person, not shares of households, and they are unweighted. They are 0.6%, 40.1%, 37.0% and 22.3% in the four groups for 2015 to 2016, and 1.3%, 36.9%, 36.4% and 25.5% for 2017 to 2018; the 2017 to 2018 shares come from the codebook's own counts (121, 3,411, 3,364 and 2,358 participants), which the script reproduces. Whether the rise in the oldest group, from 22.3% to 25.5%, is larger than sampling variation was not tested here: it needs the survey's weights and design, the subject of [[survey-weights|Survey Weights and the Horvitz–Thompson Estimator]]. Stacking files from two releases without reading each one's documentation would have put the 2015 to 2016 ages and the 2017 to 2018 codes 1 to 4 in neighboring columns, or, renamed carelessly, in the same one.

## Deriving features

The other form of enrichment computes new variables from existing ones: ratios and rates (deaths per population, as in the death-rate example), differences and changes, transformations such as logarithms, products of two variables, and categories cut from a number.

**Arithmetic on columns** is vectorized in pandas: `df["bmi"] = df.weight / (df.height / 100) ** 2` computes body mass index for every row at once. [[pandas|The pandas Package]] times the alternative, `df.apply` with a function of each row, at a few hundred times as long on one machine, and keeps it for logic that cannot be written as column arithmetic. Recomputing NHANES body mass index from measured weight and height this way for the 8,005 people with all three values reproduces the published `BMXBMI` exactly after rounding to one decimal (the largest difference before rounding is 0.05). A derived feature that duplicates a published one is a free check on both the derivation and the understanding of the units.

**Binning** cuts a number into categories with `pd.cut`, whose intervals are closed on the right by default, so the lowest edge itself falls outside the first interval (pandas development team, 2024c). Cutting the ages of the 5,856 adults in `DEMO_J` with edges 18, 40, 60 and 80 gives the intervals (18, 40], (40, 60] and (60, 80], which do not contain 18. The documentation states that "Out of bounds values will be NA" (pandas development team, 2024c), and the 144 adults aged exactly 18 receive a missing category without any warning, under pandas 2.2.3 and 3.1.1 alike. A count of missing values after binning, against the count before, fires on them. There are three remedies:

- lower the lowest edge, to 17 for whole-year ages;
- give `include_lowest=True`, which here makes the first interval (17.999, 40.0] and puts 2,050 adults in it;
- close the intervals on the left with `right=False`, which gives [18, 40), [40, 60) and [60, 81).

The edge values also move people between groups: with right-closed edges the 40-year-olds are in the younger group, and with left-closed edges in the older. The top edge needs the codebook too: `DEMO_J` codes every participant aged 80 and over as 80 (National Center for Health Statistics, 2020a), so the last group is open at the top, and 427 adults sit on that value. The bins should come from the subject and their edges be stated. The World Health Organization (2026) defines obesity in adults as a body mass index of 30 or more, and 2,236 of the 5,434 adults with a measured index meet it, 41.1%. That is an unweighted share of the examined sample, not an estimate of national prevalence, and it applies the adult cut point to the 18- and 19-year-olds, whom the WHO definitions assess by body mass index for age up to age 19.

Binning replaces every value in an interval by one label, so a model given the bins cannot tell an adult of 41 from one of 59. Binned variables serve tables, the groups of [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]] and communication; [[multiple-linear-regression|Multiple Linear Regression]] keeps the number and fits curvature with polynomial terms and interactions instead.

## Enrichment creates cleaning work

Every enrichment step can create new problems: a left join introduces missing values wherever there is no match; a stacked file brings columns that do not exist in the other; a ratio divides by zero where a denominator is zero, producing infinities that look like numbers; a derived variable inherits the missing values of every input. After each enrichment step the checks of [[cleaning-data|Cleaning Data]] apply again. The wrangling steps described in [[introduction-to-data-wrangling|Introduction to Data Wrangling]] form a loop rather than a line for this reason.

## Worked problems

The numbers are computed and asserted by the review block of `tools/experiments/data-science/enriching-data.py`, with the same results under pandas 2.2.3 and 3.1.1.

**Problem 1 (predicting the size of a join before running it).** The join of the 2019 weekly counts to the 2021 Census file by state name returned 12,315,888 rows and a deaths total of 12,965,606,820. Predict both numbers from the two tables without joining them.

*Approach.* An inner join pairs every left row with every right row that has the same key, so a key $k$ that appears $n_L(k)$ times on the left and $n_R(k)$ times on the right contributes $n_L(k)\, n_R(k)$ rows. The size of the join is $\sum_k n_L(k)\, n_R(k)$ over the keys found on both sides. Each left row is copied $n_R(k)$ times, so a column summed over the result is $\sum_k n_R(k) \times (\text{its sum over the left rows with key } k)$.

*Result.* Fifty-one names are on both sides, the 50 states and the District of Columbia. Each has 52 weekly rows on the left and 4,644 rows on the right, so the join has $51 \times 52 \times 4{,}644 = 12{,}315{,}888$ rows. The deaths of those 51 jurisdictions are $2{,}845{,}957 - 54{,}052 = 2{,}791{,}905$, the national total less New York City (the national, Puerto Rico and New York City rows find no match), and $4{,}644 \times 2{,}791{,}905 = 12{,}965{,}606{,}820$. The ratio to the total of the weekly rows, 2,266, is not a meaningful number in itself: it is 4,644 multiplied by the matched share of the rows' deaths, a total that counts the nation twice, once in its own row and once in its parts, and adds Puerto Rico. Counting the keys on each side with `value_counts()` before a join is enough to predict its size, and `validate` turns the prediction into a check.

**Problem 2 (where the missing 8,881 deaths went).** The weekly file gives 2,845,957 deaths for MMWR year 2019, against 2,854,838 deaths of residents in calendar 2019. Account for the difference using the file itself.

*Approach.* MMWR year 2019 runs from Sunday 30 December 2018 to Saturday 28 December 2019. Calendar 2019 drops two days from its start (30 and 31 December 2018) and adds three at its end (29, 30 and 31 December 2019). The file has no daily counts, but the first and last weeks of the MMWR year give the average daily deaths at each end.

*Result.* The week ending 5 January 2019 has 58,305 deaths, 8,329 a day, and the week ending 28 December 2019 has 58,466, 8,352 a day, both rounded to whole deaths. Both are well above the year's average of 7,819 a day: in the file, those two weeks rank fifth and third of the year's 52, and the lowest week, ending 24 August, had 51,024 deaths. The calendar-year estimate is

$$2{,}845{,}957 - 2 \times 8{,}329 + 3 \times 8{,}352 = 2{,}854{,}355,$$

483 short of the published total, or 0.02%. Correcting for the year's length at the average daily rate leaves about 1,060 deaths unexplained; using the dates themselves leaves less than half of that. The remaining 483 are of a size the weekly-average approximation could easily miss: an error of 2% in each of the five daily counts would amount to about 830 deaths. The file's description gives a second reason for a residual of this size: its counts come from the version of the National Vital Statistics System data "that provides the most timely access to the data" and "may differ slightly from final data due to differences in processing, recoding, and imputation" (National Center for Health Statistics, 2021). Place of occurrence does not obviously help: at the national level it only moves residents' deaths between states, and the description does not say whether deaths of foreign residents in the United States are included, which would push the weekly total up rather than down.

**Problem 3 (reconciling two sets of age bins).** With right-closed edges 18, 40, 60, 80 the three groups hold 1,906, 1,797 and 2,009 adults and 144 receive no group. With left-closed edges 18, 40, 60, 81 they hold 1,974, 1,732 and 2,150. Account for every difference.

*Approach.* The two binnings agree on every age except the edges. An age of exactly 18 is in no interval of $(18, 40]$ and is in $[18, 40)$; an age of exactly 40 moves from the first group to the second; an age of exactly 60 moves from the second to the third. Age 80 is in the last group either way.

*Result.* The adults aged exactly 18, 40 and 60 number 144, 76 and 141. Then $1{,}906 + 144 - 76 = 1{,}974$, $1{,}797 + 76 - 141 = 1{,}732$ and $2{,}009 + 141 = 2{,}150$, which accounts for every adult. The script checks the three equations. Two binnings with the same edges differ only by the counts at the edges, so counting the values that sit exactly on each edge is the quickest audit of a binning.

## What each enrichment step should leave unchanged

Every enrichment step on this page changed the table in a way that left some quantity fixed or predictable, and each check compared that quantity. A left join on a unique key keeps the left table's row count; the key counts on each side predict the 12,315,888 rows of a many-to-many join before it runs; the populations of the 50 states and the District of Columbia must sum to the national figure; a column of counts must be numeric; two binnings with the same edges differ only by the counts on the edges. Each of these checks responds to the failures that change its quantity and to no others. `validate` passed the first join of the death-rate example, since every name was unique on each side, and it was the indicator that named New York City and the four regions; the dtype check cannot see wrong numbers of the right type; the published national rate agreed to within 0.3%, and the MMWR dates, estimated from the year's first and last weeks, bring the gap down to 483 deaths, whose cause this page did not separate. A step is checked well when the quantity compared is one its likely failure would change.

[[data-engineering|Data Engineering]] follows joins like these into extract-transform-load pipelines and warehouses, and pins input files by cryptographic hashes as this site's scripts do. [[sql-joins|Join Queries]] proves the row count of a join in SQL and gives anti-joins there. [[direct-and-indirect-standardization|Direct Standardization]] removes the age differences that the state crude rates leave in, and [[survey-weights|Survey Weights and the Horvitz–Thompson Estimator]] derives the weights that turn unweighted NHANES shares like these into estimates for the population, and applies them to NHANES 2017 to 2018.

## In Python

```python
import pandas as pd

# read, and check that counts are numbers
weekly = pd.read_csv("weekly.csv", thousands=",")
assert pd.api.types.is_numeric_dtype(weekly["All  Cause"])

# join with checks
m = deaths.merge(pop, on="name", how="outer", validate="one_to_one", indicator=True)
print(m["_merge"].value_counts())
print(m.loc[m["_merge"] != "both", "name"].tolist())    # inspect every unmatched key

# fix keys at the source, then join again
deaths["name"] = deaths["name"].replace({"New York City": "New York"})
deaths = deaths.groupby("name", as_index=False)["deaths"].sum()
rates = deaths.merge(pop, on="name", how="inner", validate="one_to_one")
rates["crude"] = rates.deaths / rates["pop"] * 1e5

# stack two releases, recording the source
both = pd.concat([demo_i.assign(cycle="2015-2016"), demo_j.assign(cycle="2017-2018")],
                 ignore_index=True)
assert both.SEQN.is_unique

# derive and bin, then count what the bins lost
adults["bmi"] = adults.weight / (adults.height / 100) ** 2
adults["age_group"] = pd.cut(adults.age, [18, 40, 60, 81], right=False)
assert adults.age_group.isna().sum() == adults.age.isna().sum()
```

The numbers in this article are computed by `tools/experiments/data-science/enriching-data.py` in the site's repository from the public NCHS, Census Bureau and NHANES files.

## References

- Murphy, S. L., Kochanek, K. D., Xu, J., and Arias, E. (2024). Deaths: Final data for 2021. *National Vital Statistics Reports*, 73(8). National Center for Health Statistics. Tables 1 and 6. https://www.cdc.gov/nchs/data/nvsr/nvsr73/nvsr73-08.pdf
- National Center for Health Statistics (2017). *National Health and Nutrition Examination Survey 2015–2016 Data Documentation, Codebook, and Frequencies: Demographic Variables and Sample Weights (DEMO_I)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/DEMO_I.htm
- National Center for Health Statistics (2020a). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Demographic Variables and Sample Weights (DEMO_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DEMO_J.htm
- National Center for Health Statistics (2020b). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Weight History (WHQ_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/WHQ_J.htm
- National Center for Health Statistics (2021). *Weekly Counts of Deaths by State and Select Causes, 2014–2019*. data.cdc.gov, dataset 3yf8-kanr; description and metadata (https://data.cdc.gov/api/views/3yf8-kanr.json) accessed 26 December 2026. https://data.cdc.gov/d/3yf8-kanr
- pandas development team (2024a). pandas.DataFrame.merge. *pandas 2.2 API reference*. https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.DataFrame.merge.html
- pandas development team (2024b). pandas.concat. *pandas 2.2 API reference*. https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.concat.html
- pandas development team (2024c). pandas.cut. *pandas 2.2 API reference*. https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.cut.html
- pandas development team (2026). pandas.DataFrame.merge. *pandas 3.1.2 API reference* (accessed 26 December 2026). https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html
- U.S. Census Bureau, Population Division (2019). *Annual Estimates of the Resident Population for the United States, Regions, States, and Puerto Rico: April 1, 2010 to July 1, 2019* (Vintage 2019), file nst-est2019-alldata.csv. https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/national/totals/
- U.S. Census Bureau, Population Division (2022). *Annual State Resident Population Estimates for 6 Race Groups (5 Race Alone Groups and Two or More Races) by Age, Sex, and Hispanic Origin: April 1, 2020 to July 1, 2021* (Vintage 2021; released June 2022), file sc-est2021-alldata6. https://www2.census.gov/programs-surveys/popest/datasets/2020-2021/state/asrh/
- Wickham, H. (2014). Tidy data. *Journal of Statistical Software*, 59(10), 1–23. https://doi.org/10.18637/jss.v059.i10
- World Health Organization (2026). *Obesity and overweight* (fact sheet, 7 October 2026; accessed 26 December 2026). https://www.who.int/news-room/fact-sheets/detail/obesity-and-overweight
