---
title: Structuring Data
summary: Giving data a consistent shape, type and scale, with each silent failure beside the check that catches it. Tidy data and the ways real files break it; NHANES blood pressure readings reshaped wide to long, where the first systolic reading runs 0.34 mm Hg above the second; Census rows that hold totals; counts exported as text, state codes that lose a leading zero, ordered income codes and one-hot encoding; dates, day-first misreadings and MMWR weeks; rescaling by z-scores, minimum and maximum, or median and interquartile range, where meters instead of centimeters change about 84% of nearest neighbors. Run under pandas 2.2.3 and 3.1.1.
tags: data science, data wrangling, tidy data, reshaping, melt, pivot, wide and long data, data types, dates, feature scaling, standardization, normalization, one-hot encoding, pandas
parent: data-wrangling
---

Tidy data (Wickham, 2014) put each variable in a column and each observation in a row. In long form, one row per reading, NHANES 2017–2018 blood pressures show the first systolic reading 0.34 mm Hg above the second (paired $t = 4.65$; 4,811 adults, unweighted, survey design not modeled). Most faults here raise no error; the script runs a check on each: the 2021 Census state file sums to four times the population, since it holds totals as rows; state codes read as numbers lose a leading zero; a join on them raises an error, and the obvious repair, `astype(str)`, then drops 7 of 51 states without one; `stack()` drops missing readings under pandas 2.2.3 and keeps them under 3.1.1. Nearest neighbors by height and weight change for about 84% of adults when height is in meters, not centimeters. Limits: each check sees only what it compares (the population total also passes two wrong tables); one machine, two pandas versions.

The NHANES examination of 2017 to 2018 measured blood pressure three times in a row, 30 seconds apart, and allowed a fourth attempt when the examiner could not hear one of them (National Center for Health Statistics, 2018, §3.1.3.8). The file stores the readings side by side, one row per person, in columns named `BPXSY1` to `BPXSY4` for systolic and `BPXDI1` to `BPXDI4` for diastolic pressure. That layout suits some questions, such as each person's mean pressure, and not others. Does the first reading tend to run higher than the later ones? Among the 4,811 adults with both a first and a second systolic reading, it does, by 0.34 mm Hg on average. But answering needs the reading number as a variable, and in this file the reading number is in no column. It is part of the column names.

**Structuring** is the step of wrangling that gives data a consistent shape, consistent types and, where a method needs it, consistent scales. Most of what goes wrong in it raises no error. pandas reads a file's layout, its headers and the text of its values, and acts on them as written: it melts the columns it is given, sums every row a table holds, infers a column's type from what the column contains and a date's format from its first value. Whether any of that matches what the values mean is not something the software can see, so each step here is paired with a check that compares the result with something the step did not produce.

This page assumes pandas' Series, DataFrame and dtypes from [[pandas|The pandas Package]], and the NHANES files and the 5,247 adults with a systolic reading from [[introduction-to-data-wrangling|Introduction to Data Wrangling]]. It is the collection's home of tidy data, reshaping between wide and long layouts, conversion of types and codes, one-hot encoding as a wrangling step, date parsing and epidemiological weeks, and the rescaling of numerical features. It follows Wickham (2014, §2 and §3), the pandas documentation and the publishers' documentation for each file. Every number of the site's own comes from `tools/experiments/data-science/structuring-data.py` in the site's repository, run on 26 December 2026 with Python 3.13.5 on one machine, twice: with pandas 2.2.3 and NumPy 2.2.5 (the installation the collection's scripts use), and with pandas 3.1.1 and NumPy 2.5.5 in a separate virtual environment. Where the two differ, both values are given. The data are three public sources: the NHANES examination files, the Census Bureau's population estimates and the National Center for Health Statistics (NCHS) weekly death counts.

## Tidy data

Wickham (2014, §2.1) starts from the observation that the same values can be laid out in many tables, and that a vocabulary of rows and columns "is simply not rich enough to describe why the two tables represent the same data". He adds semantics (§2.2, p. 3): "Every value belongs to a variable and an observation. A variable contains all values that measure the same underlying attribute (like height, temperature, duration) across units. An observation contains all values measured on the same unit (like a person, or a day, or a race) across attributes." A dataset is **tidy** when its layout matches its meaning (§2.3, p. 4):

1. Each variable forms a column.
2. Each observation forms a row.
3. Each type of observational unit forms a table.

Wickham calls this "Codd's 3rd normal form (Codd 1990), but with the constraints framed in statistical language", and adds: "Messy data is any other arrangement of the data." The relational side is covered in [[relational-databases|Relational Databases]].

Tidiness matters because most operations act on whole variables. A mean, a filter, a grouping or a model formula names columns. If a variable is spread over several columns, or several variables are packed into one, each operation needs its own way of reaching the values, and in Wickham's words that "slows analysis and invites errors" (§2.3, p. 5). In tidy data every variable is reached the same way, by its column name.

Wickham (§3, p. 5) lists the five most common ways real datasets are messy:

- column headers are values, not variable names;
- multiple variables are stored in one column;
- variables are stored in both rows and columns;
- multiple types of observational units are stored in the same table;
- a single observational unit is stored in multiple tables.

He observes that most messy datasets, "including types of messiness not explicitly described above", can be tidied with three tools: melting (turning columns into rows), string splitting and casting (turning rows back into columns). The sections below meet three of the problems in public files: headers that are values, two variables in one header, and, on this page's reading, totals stored beside their parts. The fifth, one unit spread over several tables, is met in [[enriching-data|Enriching Data]], which stacks two NHANES cycles into one table.

Wickham also separates two kinds of missing value (§2.2, pp. 3–4). A missing value that "represents an observation that should have been made, but was not" is important to keep; a structural one, a measurement that cannot be made, "can be safely removed". The distinction returns in the NHANES readings below.

## Wide and long

The NHANES readings are a case of Wickham's first problem. The columns `sys_1`, `sys_2` and `sys_3` (the first three systolic columns, renamed here for readability) hold three values of a variable, the reading number, as column headers. Each row is an observation of a person, but the observation the question is about is a reading.

**Melting** fixes this. Each reading column becomes a set of rows, keyed by the person and the reading number:

```python
long = pd.wide_to_long(wide, stubnames=["sys", "dia"], i="SEQN", j="reading", sep="_")
```

`wide_to_long` handles several variables (systolic and diastolic) that share the same suffixes; the pandas documentation describes it as "similar to melt() with more customization for column matching" (pandas development team, 2024b). For the 5,247 adults the wide table has 5,247 rows and 7 columns; the long one has 15,741 rows (three per adult) and 4 columns: `SEQN`, `reading`, `sys` and `dia`.

{{figure: wide-and-long.svg | The same readings of three adults in wide form (one row per person, the reading number hidden in the column names) and long form (one row per reading, the reading number a column of its own). The color bar and the repeated SEQN both mark which person a row belongs to. Missing readings become explicit rows of NaN in long form.}}

The long form makes missing readings visible. Adult 93705 has only a third reading and adult 93708 only a second and third; in long form each missing reading is a row with `NaN`. Among the adults, 4,730 have all three systolic readings, 439 have two and 78 have one, so dropping the empty rows leaves $3 \times 4{,}730 + 2 \times 439 + 78 = 15{,}146$ readings. In Wickham's terms these are observations that should have been made and were not, which is why the long table keeps them as rows until a question decides otherwise: a count of missing readings per person needs them; a mean of the readings present does not.

**Checking a reshape.** Two checks cost a line each, and the script runs both. The first is a row count: a reshape that keeps missing values explicit must return the number of rows times the number of columns reshaped, here $3 \times 5{,}247 = 15{,}741$, and one that drops them must return the number of values present, 15,146. The count matters because the same line can do either. `wide.stack()` on the three systolic columns returns 15,146 rows under pandas 2.2.3, whose `stack` drops missing values by default (pandas development team, 2024c), and 15,741 under pandas 3.1.1, where the release notes record that `stack`'s new implementation became the default (pandas development team, 2026, "Other Removals"). Neither version warns. The second check is a round trip: pivoting the long table back must reproduce the wide one exactly, and it does. Neither check can see a column that was never chosen. The file's fourth reading, present for 451 of the 5,247 adults, is left out here, as in [[introduction-to-data-wrangling|Introduction to Data Wrangling]], and both checks pass without it, because both are computed from the columns the code named. Three further adults have a fourth systolic reading and none of the first three, so they are not among the 5,247.

With the reading number a column, the question about the first reading is a one-line grouped mean. For the 4,730 adults with all three readings, so that every reading number covers the same people, the mean systolic pressure is 125.74 mm Hg at the first reading, 125.40 at the second and 124.96 at the third. For the 4,811 adults with both a first and a second reading, the first is higher in 44.9% of cases, equal in 16.1%, and higher on average by 0.34 mm Hg. A paired test on the 4,811 differences gives $t = 4.65$, a decline larger than chance would readily produce if the adults were independent (the first worked problem below, which also says what the test ignores). The NHANES documentation says that its three consecutive readings and other measurements serve "to obtain an accurate BP" (National Center for Health Statistics, 2020, *Blood Pressure (BPX_J)*), and the examination manual excludes the first reading from a person's average whenever a later one exists (National Center for Health Statistics, 2018, §3.1.4.3, pp. 3-19–3-20). The rule is consistent with the decline measured here; the manual gives no reason for it.

The inverse operation, **pivoting** or casting, turns rows back into columns: `long.pivot(index="SEQN", columns="reading", values=["sys", "dia"])` rebuilds a table of 5,247 rows. Neither layout is wrong in itself. The wide layout suits a per-person analysis and is how a person's record is entered; the long layout suits per-reading analysis, plotting and modeling. Wickham (2014, §3.1, p. 6) avoids the words "wide" and "long", "because they are imprecise", preferring to ask which columns are variables, but they are the common names for the two layouts, and the pandas documentation uses them: in "wide" format "there is one row for each subject", in "long" format "multiple rows for each subject where applicable" (pandas development team, 2024b, "pivot()").

## Headers that hold values, and rows that hold totals

The Census Bureau's file of 2021 state population estimates by age, sex, race and Hispanic origin (`sc-est2021-alldata6.csv`; U.S. Census Bureau, 2022) has 236,844 rows and 12 columns, and shows two problems at once.

**Header values.** The estimates are in three columns, `ESTIMATESBASE2020`, `POPESTIMATE2020` and `POPESTIMATE2021`. The year is a variable stored in the headers. Melting the two population columns gives a `year` column with values 2020 and 2021 and a `population` column, 473,688 rows in all:

```python
melted = census.melt(id_vars=["NAME", "SEX", "ORIGIN", "RACE", "AGE"],
                     value_vars=["POPESTIMATE2020", "POPESTIMATE2021"],
                     var_name="year", value_name="population")
melted["year"] = melted.year.str.removeprefix("POPESTIMATE").astype(int)
```

**Totals stored as rows.** Each of the 50 states and the District of Columbia has 4,644 rows: three values of `SEX`, three of `ORIGIN`, six race groups and 86 single years of age (0 to 84, and 85 for 85 and over), $3 \times 3 \times 6 \times 86 = 4{,}644$. The file layout defines `SEX` 0 and `ORIGIN` 0 as "0 = Total" (U.S. Census Bureau, 2022, file layout), so some rows are sums of other rows in the same table. Summing the 2021 column over every row gives 1,327,574,980, exactly four times the United States population of 331,893,745, because every person is counted once in a detailed row, once in a sex total, once in an origin total and once in a row that totals both. Keeping only `SEX > 0` and `ORIGIN > 0` leaves 105,264 detailed rows for each year (210,528 in the melted table), and their 2021 values sum to the total. On this page's reading these rows are a form of Wickham's fourth problem: two kinds of unit, people in a detailed cell and a sum over cells, in one table. Wickham (2014, §3.4, p. 11) ties that problem to normalization, "where each fact is expressed in only one place", and warns that otherwise "it is possible for inconsistencies to occur"; a total row states again a fact that its detailed rows already hold.

**Checking a total.** A common check compares a sum with a figure known from outside the step, here the rows the layout marks as totals of both sex and origin. Run on every row the check fires (a ratio of 4), and on a filter that keeps `SEX > 0` alone it fires again (a ratio of 2). But it passes three different tables: the detailed rows, the rows with `SEX > 0` and `ORIGIN == 0`, and the rows with `SEX == 0` and `ORIGIN > 0` each sum to 331,893,745. The two wrong tables have the right total and lack a breakdown the analysis may need, by sex or by origin. A check that identifies the total rows themselves is stronger: in every one of the 78,948 combinations of state, origin, race and age, the `SEX` 0 row equals the sum of the `SEX` 1 and 2 rows, and the same holds for `ORIGIN` in every combination of state, sex, race and age, which the script asserts. That check confirms which rows are totals and that the file is consistent with itself; it cannot say whether the estimates are right. The 2019 national and state file carries totals in another form, with rows for the United States and the four Census regions alongside the states, and the weekly deaths file has rows for the United States beside its states ([[cleaning-data|Cleaning Data]]).

**Two variables in one header.** The NCHS weekly death counts by state, 2014 to 2019 (National Center for Health Statistics, 2021), have one column for each of eleven causes of death, with names such as `Septicemia (A40-A41)` and `Malignant neoplasms (C00-C97)`. Each header holds a value of two variables: a cause name and its range of codes in the International Classification of Diseases, 10th revision (ICD-10). This is Wickham's second problem, which he meets in a tuberculosis file whose headers join sex and age (§3.2, pp. 8–9). Melting the eleven columns gives 185,922 rows, and a regular expression splits the old header into two columns:

```python
parts = long.cause_col.str.extract(r"^(?P<cause>.*) \((?P<icd10>[^)]*)\)$")
```

The pattern anchors on the last parenthesis, which matters in this file: some cause names contain commas (`Nephritis, nephrotic syndrome and nephrosis`) and some code lists do too (`J00-J06,J30-J39,J67,J70-J98`), so splitting on commas would cut both. The same file has an `All  Cause` column with two spaces in its name. Code that types the name with one space fails with a `KeyError`, which at least is loud; renaming columns to a consistent form right after reading removes the trap, and [[data-engineering|Data Engineering]] normalizes the names when it loads the file into a database.

## Types

A column's type decides what operations mean on it. pandas infers each type from the values it reads, and most of the mismatches below arrive without an error.

**Counts read as text.** The weekly deaths file, as the data portal exported it on 26 December 2026, writes every count of 1,000 or more with a comma ("3,381"). Read with `pd.read_csv` and no options, 12 of its 13 count columns come back as text (dtype `object` under pandas 2.2.3, `str` under 3.1.1). The thirteenth, for symptoms and ill-defined conditions (R00–R99), has no count above 827 and reads as numbers: the same file and format, typed differently by the values each column happens to hold. Passing `thousands=","` reads every count as a number (pandas development team, 2024a). [[cleaning-data|Cleaning Data]] shows what a sum over the text columns returns and the check that catches it.

**Numbers that are identifiers or codes.** Every column of the three NHANES files used here (46 columns in the demographics file, 21 in each of the blood pressure and body measures files) arrives as a 64-bit floating-point number. The transport format stores "All numeric data fields" as floating-point numbers, in the IBM mainframe representation (SAS Institute, 2021, "Numeric Data Fields", p. 11), and pandas converts them to `float64`. The person number `SEQN` reads as 93703.0 and sex as 1.0 or 2.0. Nothing about the values is wrong, but an identifier should never be averaged, and a code should not be treated as a quantity. Converting the person number to an integer and sex and race to pandas categories reduces the memory of those three columns from 222,096 to 55,868 bytes for the 9,254 rows of the demographics file under pandas 2.2.3 (55,588 under pandas 3.1.1), and, more usefully, makes their roles explicit:

```python
demo = demo.astype({"SEQN": "int32", "RIAGENDR": "category", "RIDRETH3": "category"})
```

**Identifiers that look like numbers.** The opposite problem appears in text files. The Census files identify each state by a two-digit code, `01` for Alabama. `pd.read_csv` infers that the column is numeric and reads it as the integer 1, losing the leading zero. Joining that column to the 2021 file's codes read as text does not fail silently: under both versions pandas refuses with `ValueError: You are trying to merge on object and int64 columns` (`str` in place of `object` under 3.1.1). The silent failure is the obvious repair. Converting the integers back with `astype(str)` gives `"1"`, not `"01"`, and a left join of the 51 states of the 2021 file with the 2019 file's state rows then matches 44 of them, raising nothing: Alabama, Alaska, Arizona, Arkansas, California, Colorado and Connecticut, the seven states with codes below 10, get missing populations. The check is that every key of one table is found in the other (`st21.STATE.isin(s19.STATE).all()`), which is `False` here and `True` after `str.zfill(2)` restores the zeros. Reading with `dtype={"STATE": str}` keeps the code as text in the first place (pandas development team, 2024a). In the 2019 Census file the `REGION` column holds 0 to 4 for the nation and the four regions, and `X` for Puerto Rico, a value the file layout defines as "Not Applicable" (U.S. Census Bureau, 2019). That one letter makes pandas read the entire column as text (dtype `object` under pandas 2.2.3, `str` under 3.1.1), and the filter `REGION == 1` then selects no rows at all, while `REGION == "1"` selects the 10 rows of the Northeast. Checking `df.dtypes` after every read catches both surprises; it cannot catch a code that is numeric in type and nominal in meaning, the case that follows.

**Codes whose numbers do not follow their meaning.** The NHANES household income variable `INDHHIN2` records annual household income in dollars, in categories coded 1 to 10 for ranges from "0 to 4,999" up to "65,000 to 74,999", then 12 for "20,000 and Over", 13 for "Under 20,000", 14 for "75,000 to 99,999" and 15 for "100,000 and Over", with 77 for "Refused" and 99 for "Don't know" (National Center for Health Statistics, 2020, *DEMO_J*, codebook; the codebook's labels also carry dollar signs). The documentation explains the two coarse codes in its notes on family income, to which the household income notes refer: a respondent "not willing or able to provide an exact dollar figure" was asked whether income was below or above 20,000 dollars and then to choose a range from a card, and those "unable to report greater detail" are recorded in the two coarse categories. The code numbers therefore do not run in order of income. Their mean, 12.50, is meaningless, and sorting by code puts "20,000 and Over" between the ranges ending at 74,999 and starting at 75,000 dollars.

The structured form is an ordered categorical variable with the twelve detailed ranges in income order. It covers 7,925 people; 448 gave only the coarse answer, 390 refused or did not know, and 491 have no value. The coarse answers overlap the detailed ranges, so they cannot be placed in the order, and they need a decision of their own, a cleaning question. That decision should be made in code. Building the ordered categorical from labels that include the coarse answers and the refusals turns them into missing values: 8,763 labels go in and 7,925 come out, with no warning under pandas 2.2.3, while pandas 3.1.1 warns that such construction "is deprecated and will raise in a future version". The check is a count of present values before and after the conversion, which fires on the 838 lost labels ($448 + 390$) and passes when the script sets them to missing first. With the order fixed, statistics that need only order become possible, such as the median category of the detailed answers, 45,000 to 54,999 dollars. [[types-of-numerical-data|Types of Numerical Data]] explains which statistics an ordinal variable supports, shows that two groups' mean codes can change places under another increasing coding, and proves when they cannot.

### One-hot encoding

Most models need numerical inputs, and a nominal variable such as race and Hispanic origin (six groups, coded 1, 2, 3, 4, 6 and 7 in NHANES) must not enter a model as its code, which would impose an order and spacing the groups do not have. **One-hot encoding** replaces it with one indicator column per category, 1 for that category and 0 otherwise:

```python
pd.get_dummies(adults.race, prefix="race", dtype=int)                    # 6 columns, each row sums to 1
pd.get_dummies(adults.race, prefix="race", drop_first=True, dtype=int)   # 5 columns
```

Because the six indicators always sum to 1, which the script checks on every adult, a regression with an intercept can use only five. `drop_first=True` drops the first category in sorted order, here Mexican American, the first of the six names alphabetically, which becomes the baseline. [[multiple-linear-regression|Multiple Linear Regression]] derives why one indicator must go and how the coefficients are read.

## Dates

A date stored as text, such as `10/25/2014` in the weekly deaths file, sorts as text and cannot be subtracted. `pd.to_datetime(s, format="%m/%d/%Y")` converts it. Without a format, pandas since version 2.0 uses "a consistent format, determined by the first non-NA value" (pandas development team, 2023, "Datetimes are now parsed with a consistent format"). In the script, under pandas 2.2.3 and 3.1.1, `01/02/2016` is read as 2 January (month first, the default), and a later `25/12/2016` raises a `ValueError` rather than being read day first. A column whose every date has a day of 12 or less raises nothing, whichever order was meant. Giving the format states the decision in the code rather than leaving it to whichever row comes first. Converted, the file's 313 distinct week-ending dates run from 4 January 2014 to 28 December 2019, and every one is a Saturday.

**Checking dates.** A check on dates must be able to see a swap of day and month, so the script makes one: it reads every week-ending date day first wherever that gives a valid date. That changes 112 of the 313 distinct dates (6,048 rows), the dates whose day is 12 or less and differs from the month. Since MMWR weeks begin on a Sunday (below), every true week-ending date is a Saturday; 100 of the 112 swapped dates are not, and the check fires on them, while 12 swapped dates land on Saturdays and pass. A second check, that consecutive weeks of each jurisdiction are 7 days apart, finds a wrong gap beside every one of the 6,048 swapped rows, and both checks pass on the dates read with the correct format. The spacing check uses more of what the file means (the weeks are consecutive) and so sees more.

A converted date is easy to decompose into year, month and weekday, but the decomposition must match the meaning of the data. The weekly deaths are tallied by **MMWR week**, the epidemiological week used by the Centers for Disease Control and Prevention. Its rules are that each week begins on a Sunday and that week 1 of a year "is the first week of the year that has at least four days in the calendar year"; when 1 January falls on a Thursday, Friday or Saturday, the week containing it is the last week, 52 or 53, of the previous year, and "December 29, 30, and 31 could potentially fall into MMWR week #1 of the following MMWR year" (Centers for Disease Control and Prevention, n.d., p. 2). In the file, MMWR year 2014 has 53 weeks and the others 52; week 53 of 2014 ends on 3 January 2015 and week 52 of 2015 on 2 January 2016. Taking the calendar year of the week-ending date as the year would misassign those 108 rows (two weeks for each of 54 jurisdictions). The variable "year" has two definitions here, and the file's own `MMWR Year` column is the one consistent with its counts.

**Checking a key.** Jurisdiction, year and week should identify a row. With `MMWR Year` they do, with no duplicate. With the calendar year, 54 rows are duplicates: week 52 of MMWR year 2015 joins week 52 of 2016 in calendar 2016. The uniqueness check fires on that, and cannot see the other misassigned week, week 53 of 2014, which moves into calendar 2015, a year with no week 53 of its own to collide with. [[enriching-data|Enriching Data]] uses the MMWR year when it sums the 2019 weeks.

## Scaling numerical features

Shape and type make data usable; scale matters for methods that combine features. Distance-based methods such as [[k-nearest-neighbors|k-nearest neighbors]] and k-means, and variance-based ones such as [[principal-component-analysis|principal component analysis]], treat a difference of one unit in any feature alike, so the feature with the largest spread dominates. [[k-means-in-practice|K-means in Practice]] discusses the choice for clustering, and [[k-nearest-neighbors|K-Nearest Neighbors]] measures what it costs in accuracy on the wine data; this section shows the effect on who is near whom.

The examples use the 5,176 adults with a height, a weight and a systolic pressure (the mean of their available readings, as in [[introduction-to-data-wrangling|Introduction to Data Wrangling]]):

| Feature | Mean | Standard deviation | Median | IQR | Min | Max |
|---|---|---|---|---|---|---|
| Age (years) | 49.75 | 18.52 | 51.00 | 30.25 | 18 | 80 |
| Height (cm) | 166.47 | 10.04 | 166.00 | 14.72 | 139.0 | 197.7 |
| Weight (kg) | 82.54 | 22.89 | 79.00 | 28.12 | 36.2 | 219.6 |
| Systolic (mm Hg) | 126.19 | 19.90 | 123.33 | 24.67 | 72.67 | 238.0 |

### Units decide distances

Consider the nearest neighbor of each adult by height and weight, measured by Euclidean distance. The squared distance between two people adds the squared difference in height to the squared difference in weight. With height in centimeters and weight in kilograms, the two variances are $10.04^2$ and $22.89^2$, so weight contributes 83.9% of the mean squared distance over all pairs of adults and height 16.1% (the second worked problem proves that the average squared difference over pairs is twice the variance). Express height in meters instead, a choice with no bearing on the people, and height's share falls to 0.002%; distance becomes weight alone. For 84.0% of the adults the nearest neighbor changes when height is converted from centimeters to meters. Measurements recorded to 0.1 cm and 0.1 kg produce ties: 7.0% of the adults have two or more equally near neighbors in centimeters, 2.0% in meters. The 84.0% takes the first of tied neighbors, NumPy's `argmin` rule; over every way of breaking the ties, the share lies between 83.4% and 84.7%, which the script computes exactly. For the first adult in the data (158.3 cm, 79.5 kg), the nearest neighbor in centimeters is a person of 158.2 cm and 79.9 kg; in meters it is a person of exactly the same weight but 159.8 cm tall.

A distance computed on raw features therefore reflects the units in which they happened to be recorded. Rescaling puts the features on a common footing.

### Three rescalings

**Standardization** replaces each value by its **z-score**, its distance from the mean in standard deviations ([[standard-scores-chebyshevs-inequality-and-grouped-data|Standard Scores, Chebyshev's Inequality and Grouped Data]] introduces it on the same blood pressures):

$$z_i = \frac{x_i - \bar{x}}{s},$$

where $\bar{x}$ is the feature's mean and $s$ its standard deviation. The result has mean 0 and standard deviation 1, and units cancel, so the choice of centimeters or meters no longer matters. For the first adult, aged 66 with a systolic pressure of 202 (rounded to three decimals here and below), the z-scores are 0.878 for age, $-0.814$ for height, $-0.133$ for weight and 3.809 for systolic pressure: an unusually high pressure stands out at once.

**Min-max scaling**, often called normalization, maps each feature onto $[0, 1]$:

$$x_i' = \frac{x_i - x_{\min}}{x_{\max} - x_{\min}}.$$

It gives the first adult 0.774, 0.329, 0.236 and 0.782. Every feature then has the same range. The range is set by the two most extreme values, and that is its weakness. The heaviest adult weighs 219.6 kg, so min-max scaling puts 95.7% of the adults below 0.5 on weight, with a median of 0.233. One extreme person compresses nearly everyone else into the lower half of the scale, and half of them into its lower quarter.

**Robust scaling** uses the median and the interquartile range (IQR, the distance between the 25th and 75th percentiles), which extreme values barely move:

$$x_i' = \frac{x_i - \operatorname{median}(x)}{\operatorname{IQR}(x)}.$$

The first adult's values become 0.496, $-0.523$, 0.018 and 3.189. [[measures-of-center-and-spread|Measures of Center and Spread]] explains why the median and IQR resist outliers.

The three differ in what sets the scale: the standard deviation, which every value moves; the two extremes alone; or the middle half of the data. That decides which suits a feature. Min-max scaling gives bounded features the same range, and lets one extreme value compress the rest, as the weights show; robust scaling keeps a long tail or a few outliers from setting the scale. Each is a shift and a positive rescaling of the feature, so none changes the shape of its distribution: a skewed feature stays skewed. Changing shape needs a transformation such as the logarithm or the Box–Cox family, which [[normal-distribution|The Normal Distribution]] applies to systolic pressure and body mass index.

Standardization changes neighbors too. Standardizing height and weight changes the nearest neighbor of 30.0% of the adults compared with the raw centimeter and kilogram values (between 27.6% and 33.2% over every way of breaking ties), and standardizing all four features, compared with the same four in raw units, changes it for 34.8% (with `argmin`'s tie rule). There is no neutral choice. Raw units weight features by their spread in whatever units were used; standardization weights them equally. If one feature is known to matter more, weighting it more is legitimate, but it should be a decision. No check can settle the choice the way a count settles a reshape, because the weights are part of the question being asked.

### Two details

**Which standard deviation.** A sample standard deviation divides by $n - 1$ and a population one by $n$. pandas' `std()` uses $n - 1$ by default; scikit-learn's `StandardScaler` and `preprocessing.scale` use $n$, "a biased estimator for the standard deviation, equivalent to numpy.std(x, ddof=0)", a choice the documentation calls "unlikely to affect model performance" (scikit-learn developers, 2025, "Notes"). For 5,176 adults the two differ by a factor of $\sqrt{n/(n-1)} = 1.000097$, negligible here and larger for small samples, and it explains why z-scores computed in the two libraries do not match exactly.

**Fit on the training data.** When data are split for model evaluation, the means, standard deviations, minima and maxima used for scaling must be computed from the training set alone and then applied unchanged to the test set. Otherwise information from the test set leaks into the model. In a 70/30 split of these adults (NumPy's `default_rng(0)`), the training set's weight has mean 82.86 kg and standard deviation 23.08, against 82.54 and 22.89 for all the data; the difference is small, but the principle does not depend on its size. [[training-validation-and-test-sets|Training, Validation, and Test Sets]] covers the split, and scikit-learn keeps the two steps apart: `fit` computes the parameters and `transform` applies them.

## Worked problems

The numbers are computed by `tools/experiments/data-science/structuring-data.py`, which asserts each one, with the same results under pandas 2.2.3 and 3.1.1.

**Problem 1 (is the first reading really higher?).** In long form, 4,811 adults have both a first and a second systolic reading, and the first is higher by 0.34 mm Hg on average. Decide whether that is more than chance.

*Approach.* The two readings come from the same person, so the right comparison works on each person's difference $d_i = x_{i1} - x_{i2}$ rather than on two separate groups, as in [[two-sample-t-test|The Two-Sample t-Test]], which would add the large differences between people to the noise ([[sample-size-for-comparing-two-means|Sample Size for Comparing Two Means]] shows that a paired design needs $(1 - \rho)$ times as many subjects as one arm of a parallel design, where $\rho$ is the correlation between the two measurements). This is the paired comparison of [[paired-samples-t-test|The Paired Samples t-Test]]: $t = \bar{d} / (s_d / \sqrt{n})$, with $\bar{d}$ and $s_d$ the mean and standard deviation of the $n$ differences.

*Result.* The differences have mean 0.344, standard deviation 5.13 and standard error $5.13 / \sqrt{4{,}811} = 0.074$, so $t = 4.65$, and an approximate 95% confidence interval for the mean difference is 0.20 to 0.49 mm Hg. With 4,810 degrees of freedom the $t$ distribution and the normal agree for practical purposes. The same test on the second and third readings, for the 5,036 adults who have both, gives a mean decline of 0.44 mm Hg and $t = 6.37$. In these adults the readings fall slightly from one to the next.

*What it does and does not show.* The test treats the adults as independent and ignores the survey design. The readings are recorded in even numbers, so each difference is a multiple of 2 (16.1% are exactly 0); the test rests on the mean of 4,811 such differences, whose distribution the central limit theorem makes close to normal whatever the spacing of the values. The survey design was not checked: for $t$ to fall below 2, the design effect of the paired difference would have to exceed $(4.65/2)^2 = 5.4$, and a design-based standard error from the NHANES strata and clusters, as in [[survey-weights|Survey Weights and the Horvitz–Thompson Estimator]], would settle it. The test cannot say why the readings fall. Getting used to the procedure, the rest between readings and the cuff itself are candidates that no experiment here separates.

**Problem 2 (why variances decide distances).** The article says that height contributes 16.1% of a squared Euclidean distance in centimeters and about 0.002% in meters. Prove the identity behind those shares.

*Claim.* For values $x_1, \dots, x_n$ with sample variance $s^2 = \sum_i (x_i - \bar{x})^2 / (n - 1)$, the average of $(x_i - x_j)^2$ over all $n(n-1)$ ordered pairs of different people is exactly $2s^2$.

*Proof.* The terms with $i = j$ are zero, so the sum over pairs with $i \neq j$ equals the sum over all $i$ and $j$:

$$\sum_{i}\sum_{j} (x_i - x_j)^2 = \sum_i \sum_j \left(x_i^2 - 2x_i x_j + x_j^2\right) = 2n\sum_i x_i^2 - 2\Big(\sum_i x_i\Big)^2 = 2n\sum_i (x_i - \bar{x})^2.$$

The last step uses $\sum_i x_i^2 - n\bar{x}^2 = \sum_i (x_i - \bar{x})^2$. Dividing by $n(n-1)$ gives $2s^2$. A squared Euclidean distance on two features is the sum of the two squared differences, so its average over pairs is $2s_h^2 + 2s_w^2$, with $s_h$ and $s_w$ the standard deviations of height and weight, and height's share is $s_h^2 / (s_h^2 + s_w^2) = 10.04^2 / (10.04^2 + 22.89^2) = 16.1\%$. In meters the height variance is divided by $100^2$, and the share falls to 0.0019%. The script checks the identity for both features to a relative error below $10^{-9}$, and for weight against a brute-force sum over all pairs of the first 400 adults. [[k-nearest-neighbors|K-Nearest Neighbors]] proves the same identity in its form for unordered pairs and uses it on the wine data.

*Scope.* The identity is about the average over all pairs. A particular adult's nearest neighbor is decided by the few pairs that are close, where the shares can differ, which is why the article counts how many neighbors change rather than inferring it from the shares.

**Problem 3 (a scaler meets data it was not fitted on).** In the 70/30 split, min-max scaling is fitted on the training adults and applied to the test adults. What happens at the edges, and to the standardized values?

*Result.* The training weights run from 36.8 to 219.6 kg and the test weights from 36.2 to 198.7. The lightest test adult is below the training minimum, so the scaled value is $(36.2 - 36.8) / (219.6 - 36.8) = -0.003$, outside $[0, 1]$, the only test value outside; the largest test value is 0.886. Standardized with the training mean and standard deviation, the test weights have mean $-0.046$ and standard deviation 0.973, not 0 and 1.

*Why this is correct behavior.* A scaler fitted on the training rows is a fixed transformation, and new data need not fall inside the training range or have the training moments. Code that assumes scaled values lie in $[0, 1]$, for example to index a lookup table, fails on such rows. Refitting the scaler on the test rows would hide the problem by leaking test information, the error that "Fit on the training data" above describes. The safe pattern is to fit once, transform everything with the same parameters, and decide explicitly what to do with values outside the training range.

## A layout is a claim about meaning

pandas acts on a table as written, and that is why the faults on this page were silent. It melted the three columns it was given and not the fourth, summed total rows with their parts to four times the population, took a state's code for a number, read counts written with commas as text, set coarse income answers to missing because they were not among the categories, and kept or dropped missing readings in `stack()` according to its version. Each check that caught one compared the result with a fact about the data's meaning that the step did not produce: the number of readings expected, the rows the layout marks as totals, the keys of another file, the calendar's Saturdays and seven-day weeks, the count of labels before a conversion. The checks whose limits the page tested each had a blind spot of that shape: the population total passed two tables that lack a breakdown, the round trip passed without the fourth reading, the Saturday check passed 12 swapped dates, and the key check missed the week that moved into a year with no collision. Rescaling is the one choice here that no check can settle, because the weights it gives the features are part of the question. Choosing a check means asking what the likely fault would change, and comparing that. Structuring makes the variables reachable; it does not make their values trustworthy.

[[cleaning-data|Cleaning Data]] takes up the values themselves: the income codes 77 and 99, the zeros that the transport-file reader returns as tiny numbers, and what the common remedies for missing values do. [[enriching-data|Enriching Data]] joins the weekly deaths to population estimates, which needs the totals and the MMWR years of this page, and [[data-engineering|Data Engineering]] loads the same file into a database and covers the formats and hashes that make a pipeline repeatable.

## In Python

```python
import pandas as pd
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler

# wide to long and back, with the checks
long = pd.wide_to_long(wide, stubnames=["sys", "dia"], i="SEQN", j="reading", sep="_").reset_index()
assert len(long) == 3 * len(wide)                       # explicit missing rows kept
back = long.pivot(index="SEQN", columns="reading", values=["sys", "dia"])
long.dropna(subset=["sys"]).groupby("reading").sys.mean()

# reading with explicit types; checking them
census = pd.read_csv("sc-est2021-alldata6.csv", dtype={"STATE": str})
weekly = pd.read_csv("3yf8-kanr.csv", thousands=",")
assert left.STATE.isin(right.STATE).all()               # every key found before a join
weekly.columns = weekly.columns.str.lower().str.replace(r"\W+", "_", regex=True)

# dates with an explicit format, checked against what they mean
weekly["week_end"] = pd.to_datetime(weekly["week_ending_date"], format="%m/%d/%Y")
assert (weekly.week_end.dt.day_of_week == 5).all()      # every week ends on a Saturday

# an ordered category with its real order; labels outside it set to missing first
income = pd.Categorical(labels.where(labels.isin(ordered_labels)), categories=ordered_labels, ordered=True)

# scaling, fitted on training rows only
scaler = StandardScaler().fit(X_train)          # also MinMaxScaler(), RobustScaler()
Z_train, Z_test = scaler.transform(X_train), scaler.transform(X_test)
```

## References

- Centers for Disease Control and Prevention (n.d.). *MMWR Weeks*. National Notifiable Diseases Surveillance System. https://ndc.services.cdc.gov/wp-content/uploads/MMWR_Week_overview.pdf
- National Center for Health Statistics (2018). *National Health and Nutrition Examination Survey (NHANES): Physician Examination Procedures Manual* (April 2018). Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/data/nhanes/public/2017/manuals/2018-Physician-Examination-Manual-508.pdf
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Demographic Variables and Sample Weights (DEMO_J)* and *Blood Pressure (BPX_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DEMO_J.htm
- National Center for Health Statistics (2021). *Weekly Counts of Deaths by State and Select Causes, 2014–2019*. data.cdc.gov, dataset 3yf8-kanr. https://data.cdc.gov/d/3yf8-kanr (export at https://data.cdc.gov/api/v3/views/3yf8-kanr/export.csv, accessed 26 December 2026).
- pandas development team (2023). *What's new in 2.0.0 (April 3, 2023)*. pandas 2.2.3 documentation. https://pandas.pydata.org/pandas-docs/version/2.2/whatsnew/v2.0.0.html
- pandas development team (2024a). pandas.read_csv. *pandas 2.2 API reference*. https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.read_csv.html
- pandas development team (2024b). Reshaping and pivot tables. *pandas 2.2 user guide*. https://pandas.pydata.org/pandas-docs/version/2.2/user_guide/reshaping.html
- pandas development team (2024c). pandas.DataFrame.stack. *pandas 2.2 API reference*. https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.DataFrame.stack.html
- pandas development team (2026). *What's new in 3.0.0 (January 21, 2026)*. pandas documentation. https://pandas.pydata.org/docs/whatsnew/v3.0.0.html
- SAS Institute (2021). *Record Layout of a SAS Version 5 or 6 Data Set in SAS Transport (Xport) Format* (technical paper). https://support.sas.com/content/dam/SAS/support/en/technical-papers/record-layout-of-a-sas-version-5-or-6-data-set-in-sas-transport-xport-format.pdf
- scikit-learn developers (2025). StandardScaler. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/generated/sklearn.preprocessing.StandardScaler.html
- U.S. Census Bureau, Population Division (2019). *Annual Population Estimates, Estimated Components of Resident Population Change, and Rates of the Components of Resident Population Change for the United States, States, and Puerto Rico: April 1, 2010 to July 1, 2019* (NST-EST2019-alldata; released December 2019), file layout. https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2010-2019/nst-est2019-alldata.pdf
- U.S. Census Bureau, Population Division (2022). *Annual State Resident Population Estimates for 6 Race Groups (5 Race Alone Groups and Two or More Races) by Age, Sex, and Hispanic Origin: April 1, 2020 to July 1, 2021* (Vintage 2021; released June 2022), file sc-est2021-alldata6.csv and its file layout document. https://www2.census.gov/programs-surveys/popest/datasets/2020-2021/state/asrh/
- Wickham, H. (2014). Tidy data. *Journal of Statistical Software*, 59(10), 1–23. https://doi.org/10.18637/jss.v059.i10
