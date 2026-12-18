---
title: The pandas Package
summary: An introduction to pandas through NHANES data, with the behavior that differs between pandas 2.2 and 3.1. Series, DataFrame and Index, and the automatic alignment by label that McKinney designed in (dividing 8,704 readings by 9,254 ages gives 9,254 results, 6,302 of them numbers); dtypes, NaN in float columns, nullable Int64 and the new str dtype; loc against iloc, where a sorted table makes loc[0:2] return 1,022 rows; Boolean masks and operator precedence; copy-on-write and the end of chained assignment; method chains; and row-wise apply, about 300 times slower than vectorized arithmetic.
tags: data science, Python, pandas, DataFrame, Series, index, alignment, missing values, copy-on-write, method chaining, NHANES
parent: python-for-data-science
---

pandas (McKinney, 2010) attaches labels to NumPy arrays, and every operation between two objects first aligns them by label. Dividing the 8,704 first systolic readings by the 9,254 ages gives 9,254 entries, 6,302 of them numbers, matched by respondent number. Missing numbers are NaN, so a whole-number column with gaps becomes `float64` unless converted to the nullable `Int64`. `loc` selects by label, slices including both ends, and `iloc` by position, so after sorting `loc[0:2]` returns 1,022 rows. Since pandas 3.0, copy-on-write makes every selection behave as a copy, chained assignment no longer changes the table, and text defaults to the `str` dtype. Row-wise `apply` ran 280 to 430 times slower than vectorized arithmetic. Results compare pandas 2.2.3 and 3.1.1.

The 2017 to 2018 NHANES demographics file has one row for each of the 9,254 people interviewed, with their age. The blood pressure file has one row for each of the 8,704 who were examined, with up to three systolic readings; the first reading is present for 6,302 of them. Put each file's column in a pandas `Series` labeled by the respondent number, divide the first systolic reading by age, and the result has 9,254 entries: one for every respondent in either file, with a number for the 6,302 who have both a reading and an age, and a missing value for the rest. The rows were matched by respondent number, not by position, and nothing had to be sorted or joined first. The same division on the bare NumPy arrays fails, `operands could not be broadcast together with shapes (8704,) (9254,)`, and if the lengths had happened to agree, it would have divided each reading by some other person's age without complaint.

Matching by label is the central idea of pandas. Wes McKinney, who began building the library in early 2008 while working at AQR Capital Management, a quantitative investment firm (McKinney, 2022), described it in the paper that introduced it: "the data have been automatically aligned based on their labels and added together. The result object contains the union of the labels between the two objects so that no information is lost" (McKinney, 2010). Tables with labeled rows and columns, missing values and columns of different types are the form in which most real data arrive, and pandas is the standard Python library for them.

This article introduces pandas' data structures, its types, how to select data, the copy-on-write rules of pandas 3, and the style of writing transformations as chains of methods. The Data Wrangling articles use pandas throughout and are the place for its larger operations: grouping and pivot tables in [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]], reshaping and types in [[structuring-data|Structuring Data]], missing values in [[cleaning-data|Cleaning Data]], and joins in [[enriching-data|Enriching Data]]. All results come from `tools/experiments/data-science/pandas-package.py` in the site's repository, run twice on the same machine with Python 3.13.5: once with pandas 2.2.3 and NumPy 2.2.5, once with pandas 3.1.1 and NumPy 2.5.4. Where the two differ, both results are given. Both runs were repeated on 23 November 2026, the second in a fresh virtual environment with the same versions, and every result reproduced except the timings.

## Series, DataFrame and Index

A **Series** is a one-dimensional array of values with an **index**, a label for each value. A **DataFrame** is a table: an ordered collection of columns, each a Series, sharing one row index, with a second index of column names. The name comes from "panel data, which is a term for 3-dimensional data sets encountered in statistics and econometrics" (McKinney, 2010); the three-dimensional `Panel` object of the early versions was removed in pandas 0.25.0 in 2019 (pandas development team, 2019), and the two-dimensional DataFrame became the library's center.

The **Index** is more than a list of row names. McKinney (2010) explains that an Index stores its labels both as an array and as a hash table mapping labels to positions, so that looking up a label or testing membership takes constant time. His 2010 design required the labels to be unique and hashable. Current pandas also accepts duplicate labels, and `loc` then returns every row with the label (Worked problem 2), so checking uniqueness is worthwhile: `age.index.is_unique` is `True` for the respondent numbers. `age.loc[93705]` returns 66, the age of respondent 93705, by label. The default index, when none is given, is the integers 0, 1, 2, ..., which look like positions but are labels, a distinction that matters for `loc` below.

### Alignment

Every operation between two pandas objects first aligns them on their labels. In the opening example, `sys1 / age` produced a Series whose index is the union of the two indexes, `age.index.union(sys1.index)`, which the script confirms: here every examined person was also interviewed, so the union is the 9,254 interviewed respondents. Reversing the order of one Series before an operation makes no difference: `sys1 - sys1.iloc[::-1]` is zero everywhere, since each value is matched with itself by label. Arithmetic between a DataFrame and a Series aligns the Series' index with the DataFrame's columns by default, and assigning a Series to a DataFrame column aligns it with the DataFrame's rows.

Alignment is why pandas code can combine data from different sources so concisely, and also why it can surprise. Values whose labels have no partner become missing rather than raising an error, so a typo in an index, or respondent numbers stored as floats in one table and integers in another, produces a column of missing values instead of a failure. The habit that catches this is to count missing values after every combining step, as the wrangling articles do.

## Types

Each column has one **dtype**. Reading a file assigns them, and they are often not what the data mean. Every column of an NHANES file arrives as `float64`, including the respondent number, which reads as 93703.0, because of the file format ([[structuring-data|Structuring Data]] explains and converts them). A dtype also says nothing about the kind of measurement: the race and Hispanic origin code is stored as a number, but it is a nominal label, and [[types-of-numerical-data|Types of Numerical Data]] shows that its mean over 5,247 of these adults can be 3.509 or 2.550 depending on the labels chosen.

### Missing values in numerical columns

pandas marks a missing number with NaN, the floating-point "not a number" value. McKinney (2010) gave the reasons and the cost: NaN was chosen "for performance reasons", because it "propagates in floating-point operations in a natural way", but it "cannot be used in integer-type arrays". So a column of whole numbers with any missing value becomes `float64`. The first systolic reading, all even whole numbers, is `float64` with 2,402 NaN values, and `s.astype("int64")` fails with `IntCastingNaNError: Cannot convert non-finite values (NA or inf) to integer`.

pandas later added **nullable** dtypes that keep a separate mask of missing positions: `Int64` (capital I), `Float64`, `boolean` and `string`. `s.astype("Int64")` converts the readings, shows missing values as `<NA>`, and computes the mean of the 6,302 present readings as 121.33. The missing-value marker of these types, `pd.NA`, propagates through comparisons as well as arithmetic: `pd.NA + 1` is `<NA>`, and so is `pd.NA == pd.NA`, which is neither `True` nor `False` but unknown, where a comparison with NaN gives `False` (and `!=` gives `True`). For the logical operators `&`, `|` and `~`, `pd.NA` follows three-valued (Kleene) logic, "similarly to R, SQL and Julia", so that `True | pd.NA` is `True` and `False & pd.NA` is `False` (pandas development team, 2026c); SQL's NULL behaves the same way ([[sql-operators-and-clauses|Special Operators and Clauses]]). `df.convert_dtypes()` converts a whole table to the nullable types; on four columns of the adults table it gives `Int64` for the respondent number, `Float64` for systolic pressure, `string` for smoking status and `boolean` for a below-detection-limit flag.

### Strings and categories

Before pandas 3, text columns had dtype `object`, an array of references to arbitrary Python objects. pandas 3.0 made a dedicated string dtype the default: "pandas will start inferring columns containing string data as the new `str` data type", which can hold only strings or missing values, and is "backed by PyArrow under the hood, if installed, otherwise falling back to being backed by NumPy object-dtype" (pandas development team, 2026a). The script shows the change directly: `pd.Series(["a", "b"]).dtype` is `object` under pandas 2.2.3 and `str` under 3.1.1, and the adults' smoking-status column likewise. Without PyArrow installed, as here, the memory used is the same, 301,986 bytes for the 5,533 values in both versions. Code that tests `dtype == object` to find text columns behaves differently under pandas 3.

A column with a few distinct values repeated many times is better stored as a **category**: an array of small integer codes plus a table of the distinct values. Smoking status, with three values, takes 5,806 bytes as a category in pandas 2.2.3 and 5,698 in 3.1.1, about 2% of the string column, with codes of dtype `int8`. Categories can also carry an order (for age groups, say), which sorting and plotting respect.

## Selecting data

### Columns, loc and iloc

`df["sbp"]` selects one column as a Series; `df[cols]`, with a list such as `cols = ["age", "sbp"]`, selects a DataFrame of those columns. Rows and columns together are selected with two indexers that differ in what they read:

- **`loc`** selects by label. Slices of labels include both ends.
- **`iloc`** selects by integer position, like Python lists and NumPy arrays. Slices exclude the end.

On a table with the default index the two look interchangeable, apart from the endpoint: `adults.loc[0:2]` returns 3 rows, labels 0, 1 and 2, and `adults.iloc[0:2]` returns 2. They stop looking alike after any operation that reorders or filters rows, because the labels travel with the rows. Sorted by systolic pressure in descending order, the table's first three labels are 3174, 846 and 5176; `srt.iloc[0:3]` returns those three rows, the highest pressures, while `srt.loc[0:2]` returns the 1,022 rows that lie between label 0 and label 2 in the new order (Worked problem 2 counts them). `srt.loc[labels]`, with a list `labels = [0, 1, 2]`, returns the three rows labeled 0, 1 and 2, wherever they now are. The rule is to use `iloc` for positions and `loc` for labels, and never to rely on the default index meaning both.

### Boolean masks

A comparison on a column gives a Boolean Series, and indexing with it keeps the rows where it is `True`: `adults[adults.age >= 60]`. Conditions are combined with `&` (and), `|` (or) and `~` (not), element by element. Each condition needs its own parentheses, because `&` and `|` bind more tightly than comparisons. Without them,

```python
adults[adults.age >= 60 & adults.sex == 2]
```

is read as `adults.age >= (60 & adults.sex) == 2`, a chained comparison, which Python evaluates with an implicit `and` between two Series and fails with `ValueError: The truth value of a Series is ambiguous` (Worked problem 3 shows what the two halves compute). The same error comes from writing `and` instead of `&`. Parenthesized, `(adults.age >= 60) & (adults.sex == 2)` selects 996 women aged 60 and over, as does the string form `adults.query("age >= 60 and sex == 2")`.

Negation and missing values need care. A comparison with NaN is `False`, so `adults.sbp >= 130` is `True` for 1,900 adults and `False` for the other 3,633, including the 286 with no reading. `~(adults.sbp >= 130)` therefore selects 3,633 adults, while `adults.sbp < 130` selects 3,347. "Not high" and "low" differ by exactly the missing values.

## Copy-on-write

In pandas 2 and earlier, whether a selection was a view sharing memory with its source or an independent copy depended on the operation, the dtypes and the memory layout, and the documentation described the behavior as "tricky to understand" (pandas development team, 2026b). The script's example, on a three-row copy of the adults table:

```python
col = df["sbp"]
col.iloc[0] = 0.0
```

Under pandas 2.2.3 this changes `df` as well, with a `SettingWithCopyWarning`, because `col` happened to be a view. Under pandas 3.1.1 `df` is unchanged.

pandas 3.0 adopted **copy-on-write** as its only mode. Its rule is simple to state: "any subset or returned series/dataframe always behaves as a copy of the original, and thus never modifies the original" (pandas development team, 2026a). Underneath, pandas still shares memory wherever it can and copies only when one of the objects is modified, which is where the name comes from; the sharing is invisible, and only the behavior of a copy is promised. Two consequences show up in everyday code.

**Chained assignment no longer works.** `df["sbp"][df["age"] >= 60] = 0` selects a column and then assigns into it, two indexing steps. Under pandas 2.2.3 it changed `df`, with a `FutureWarning` and a `SettingWithCopyWarning`; under pandas 3.1.1 it leaves `df` unchanged and issues a `ChainedAssignmentError` warning, as the migration guide says chained assignment will "consistently never work and raise a `ChainedAssignmentError` warning" (pandas development team, 2026b). The form that works in every version is a single `loc` assignment: `df.loc[df["age"] >= 60, "sbp"] = 0`. The `SettingWithCopyWarning` itself is gone in pandas 3, and the defensive `.copy()` calls written to silence it are no longer needed.

**Arrays taken from a table are read-only when they share its memory.** `adults["age"].to_numpy()` is writeable under pandas 2.2.3 and read-only under 3.1.1, since writing into it would change the table behind the user's back. The migration guide states the rule: the array is read-only "if the array shares data with the initial DataFrame", and a copy when the table consists of more than one array (pandas development team, 2026b).

The `inplace=True` argument of many methods predates these rules. It modifies the object and returns `None` (as `sort_values(inplace=True)` does in the script), so it cannot be used in a chain. Under copy-on-write, assigning the result back to the same name, `df = df.sort_values("sbp")`, is the clearer form: once the old object is no longer referenced, later changes to `df` need no copy (pandas development team, 2026b). pandas 3.1 goes further and deprecates `inplace` for `sort_values` and the other methods that never really worked in place (pandas development team, 2026d); under pandas 3.1.1 the script's call prints a `Pandas4Warning` that the keyword "is deprecated and will be removed in a future version".

## Method chains

Because most methods return a new object, a sequence of transformations can be written as one expression, each step applied to the result of the last:

```python
table = (
    adults
    .dropna(subset=["sbp"])
    .assign(age_group=lambda d: pd.cut(d.age, [17, 39, 59, 80], labels=["18-39", "40-59", "60+"]),
            sex=lambda d: d.sex.map({1: "male", 2: "female"}))
    .groupby(["age_group", "sex"], observed=True)
    .sbp.agg(["count", "mean"])
    .round(1)
    .unstack("sex")
)
```

| Age group | Women | Men | Women: mean systolic | Men: mean systolic |
|---|---|---|---|---|
| 18 to 39 | 921 | 824 | 110.8 | 119.3 |
| 40 to 59 | 836 | 743 | 126.2 | 126.5 |
| 60 and over | 943 | 980 | 138.8 | 134.9 |

The counts add up to the 1,745, 1,579 and 1,923 adults of the three age groups in [[introduction-to-data-wrangling|Introduction to Data Wrangling]]. Younger women have lower systolic pressure than younger men, the difference vanishes in middle age, and over 60 it reverses.

`assign` adds columns and takes functions (here lambdas) that receive the intermediate table, so each step can refer to columns created earlier in the chain without naming a temporary variable; `pipe(f)` passes the table to any function `f`. A chain reads in the order the operations happen, leaves no half-finished intermediate tables in a notebook's namespace, and never modifies `adults`, which makes it safe to re-run ([[python-and-jupyter|Programming with Python and Jupyter]]). It is harder to inspect in the middle; when a step needs checking, the chain can be cut there and the intermediate result examined.

## Vectorized, not row by row

pandas operations on whole columns run in compiled code over NumPy arrays ([[numpy|The NumPy Package]]). `DataFrame.apply(f, axis=1)` instead calls a Python function once per row, building a Series for each row first. Computing body mass index from weight and height for 5,434 adults:

```python
row = sub.apply(lambda r: r.weight / (r.height / 100) ** 2, axis=1)
vec = sub.weight / (sub.height / 100) ** 2
```

gives the same values both ways, and agrees with the BMI that NHANES publishes to within 0.05 (the published value is rounded to one decimal). In four runs of the script the row-wise version took between 280 and 330 times as long as the vectorized one under pandas 2.2.3, and between 340 and 380 times as long under pandas 3.1.1. Reruns on 23 November 2026, with other processes using the machine, gave 430 and 405. As with NumPy, the times depend on the machine, and the ratio is the useful part: `apply` along rows is a last resort for logic that cannot be written with column operations, `np.where` or `Series.map`.

## Missing values, briefly

Most pandas reductions skip missing values by default: `adults.sbp.mean()` is 126.36, the mean of the 5,247 values present, while `adults.sbp.mean(skipna=False)` is NaN, and `adults.sbp.count()` reports the 5,247 that were used out of 5,533 rows. Skipping is convenient and silent, so a reported mean should come with its count. `df.isna().sum()` counts missing values per column; in the adults table the most incomplete are C-reactive protein (387 missing), cholesterol and HDL cholesterol (357 each) and waist circumference (349). Deciding what to do about them is a question about the data rather than about pandas, and [[cleaning-data|Cleaning Data]] takes it up.

## Worked problems

The problems explain three of the article's numbers from the data and the rules. The script's review block checks each one under pandas 2.2.3 and 3.1.1, which agree on all of them.

**Problem 1 (9,254 entries, 6,302 numbers).** Show that the opening division must give exactly 9,254 entries with 6,302 numbers, and that no entry is infinite although some ages are 0.

*Solution.* Alignment indexes the result by the union of the two indexes. The script checks that every respondent number in the blood pressure file is also in the demographics file, so the union is the demographics index itself, with 9,254 labels. An entry is a number when both operands are present at its label. No age is missing, so the entry is a number exactly when the first systolic reading is present, for the 6,302 people counted in the opening. A division by an age of 0 would give an infinite value. But blood pressure was measured only from age 8, the youngest age with a reading in the file, so every infant's reading is NaN, and NaN divided by 0 is NaN. The script finds no infinite entries. The count of numbers therefore depends on two facts about the survey, that the examined are a subset of the interviewed and that infants have no readings, and not on any property of pandas. Where either fails, counting missing values after the step, as the body recommends, is the way to notice.

**Problem 2 (counting `srt.loc[0:2]`).** Why does a label slice of what looks like three labels return 1,022 rows, and what happens when the labels are not unique?

*Solution.* A label slice `loc[a:b]` finds the position of label `a` and the position of label `b` in the index as it stands and returns every row from the first to the second, both included. After sorting by systolic pressure, label 0 (respondent 93705, systolic 202) is at position 21 and label 2 is at position 1,042, so the slice holds $1{,}042 - 21 + 1 = 1{,}022$ rows, whatever their labels. Reversed, `srt.loc[2:0]` is empty, because position 1,042 comes after position 21. A duplicated endpoint label can break the rule. When the first row is also given the label 0, so that the two copies of 0 sit at positions 0 and 21 of an index that is not sorted, `loc[0:2]` raises `KeyError: 'Cannot get left slice bound for non-unique label: 0'`, while `loc[0]` returns both rows labeled 0. When the copies are adjacent, pandas treats them as one block and the slice works: in the index `[3, 0, 0, 1, 2]`, `loc[0:2]` returns the 4 rows from the first 0 to the 2 (all three checked under pandas 2.2.3 and 3.1.1). So label slicing on a reordered table is well defined only when each endpoint label occurs once or in one unbroken run, and it then selects by position between two labels, not by label value. For a range of values, a mask such as `srt[srt.index.isin(range(3))]` says what is meant.

**Problem 3 (what the unparenthesized mask computes).** In `adults.age >= 60 & adults.sex == 2`, what are the two comparisons that Python tries to combine?

*Solution.* `&` binds more tightly than `>=` and `==`, so `60 & adults.sex` is computed first, as a bitwise AND of 60 with each sex code. In binary 60 is 111100, while the codes 1 and 2 are 01 and 10, so every result is 0: the script finds the single value 0. The chained comparison then means `(adults.age >= 0) and (0 == 2)`, element by element. The first half is `True` for all 5,533 adults. The second is `False` everywhere. Python's `and` asks for the truth value of the first Series, a whole column of Booleans, which pandas refuses to give, and that raises the `ValueError`. The error is fortunate: had pandas returned one of the two Series instead, the filter would have selected nobody or everybody without complaint. The rule that each condition needs its own parentheses removes the question entirely.

## Open questions

- **How many chained assignments in published analysis code change meaning under pandas 3?** Scanning a corpus of notebooks and scripts for the pattern `df[col][mask] = value`, and running the matches under pandas 2.3 and 3.1, would measure how much code the copy-on-write change silently altered.
- **Does PyArrow change the memory of the new `str` dtype on this data?** Without PyArrow both versions used 301,986 bytes for the smoking column. Repeating the measurement with PyArrow installed, and for columns with many distinct values, would show when the new default saves memory.
- **Is row-wise `apply` slower in pandas 3?** The original runs gave ratios of 280 to 330 under pandas 2.2.3 and 340 to 380 under 3.1.1. Alternating the two versions on an idle machine, 30 times each, would settle whether the difference is real.

## Where it leads

This article established pandas' labeled structures and the rules that decide how they match, store and select data, including the copy-on-write rules of pandas 3. [[matplotlib|The matplotlib Package]] turns the results into figures, and the Data Wrangling articles, from [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]] to [[enriching-data|Enriching Data]], put pandas to work on the full NHANES files.

## References

- McKinney, W. (2010). Data structures for statistical computing in Python. In S. van der Walt and J. Millman (Eds.), *Proceedings of the 9th Python in Science Conference (SciPy 2010)* (pp. 56–61). https://doi.org/10.25080/Majora-92bf1922-00a
- McKinney, W. (2022). *Python for Data Analysis: Data Wrangling with pandas, NumPy, and Jupyter* (3rd ed.). O'Reilly Media. Open edition: https://wesmckinney.com/book/
- pandas development team (2019). *What's new in 0.25.0 (July 18, 2019)* (section "Removal of prior version deprecations/changes"). pandas documentation. https://pandas.pydata.org/docs/whatsnew/v0.25.0.html
- pandas development team (2026a). *What's new in 3.0.0 (January 21, 2026)*. pandas documentation. https://pandas.pydata.org/docs/whatsnew/v3.0.0.html
- pandas development team (2026b). *Migration Guides: Copy-on-Write (CoW)*. pandas 3.1.1 documentation. https://pandas.pydata.org/docs/user_guide/migration.html
- pandas development team (2026c). *Working with missing data*. pandas 3.1.1 documentation. https://pandas.pydata.org/docs/user_guide/missing_data.html
- pandas development team (2026d). *What's new in 3.1.0 (October 22, 2026)* (section "Deprecated inplace keyword for various methods"). pandas documentation. https://pandas.pydata.org/docs/whatsnew/v3.1.0.html
