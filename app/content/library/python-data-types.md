---
title: Python Data Types
summary: The built-in types that analysis code is made of, the ways each returns a wrong answer without an error, and the check that catches each. Unlimited integers and Booleans that count, with a denominator that NaN moves from 36.2% to 34.3%; floats in IEEE 754 binary64, where 0.1 + 0.2 is not 0.3, round(2.675, 2) is 2.67, sum() changed in Python 3.12 and a tolerance cannot see a difference from zero; NaN, and missing values a NaN test misses; strings, f-strings and the bytes in which NHANES drug names arrive; the four containers, their measured costs and hashability; names, objects and aliasing; comprehensions.
tags: data science, Python, data types, floating point, IEEE 754, strings, lists, dictionaries, sets, mutability, aliasing, NHANES
parent: python-for-data-science
---

A `bool` is an `int`, so `sum(v >= 130 for v in sbp)` counts the 1,900 of 5,247 NHANES 2017 to 2018 adults with a mean systolic reading of at least 130 mm Hg. `nan >= 130` is `False`, so over all 5,533 rows the count is still 1,900, and dividing by the rows gives 34.3% instead of 36.2%, without error. In IEEE 754 binary64 floats, `0.1 + 0.2 == 0.3` is `False`, `round(2.675, 2)` is 2.67, and `sum([0.1] * 10)` is 1.0 under Python 3.13.5 but 0.9999999999999999 under 3.11.0. Read by `pandas.read_sas` (pandas 2.2.3 or 3.1.1), the prescription file's drug names are bytes, which never equal strings: a filter for `'MELOXICAM'` matches none of the 94 rows naming it. A mutable object bound to two names changes for both. Each failure but one has a check in the script, with its blind spot stated; no check on the page catches diastolic readings of 0, which the NHANES codebook counts as valid. Limits: CPython 3.13 on one Windows machine; object sizes and timings are implementation details.

Of the 5,247 NHANES 2017 to 2018 adults with a systolic blood pressure reading, 1,900 have a mean reading of at least 130 mm Hg. In plain Python the count is one line, `sum(v >= 130 for v in sbp)`, and it works because of three facts about Python's built-in types: a comparison produces a Boolean, a Boolean is an integer (`True` counts as 1), and `sum` adds integers. Run the same line over all 5,533 examined adults, with the 286 who have no reading held as NaN, and it still returns 1,900, because `nan >= 130` is `False`. Divided by the 5,533 rows, the count gives a share of 34.3%; divided by the 5,247 readings, 36.2%. Neither computation raises an error. What tells them apart is a count: 5,247 readings and 286 missing values make the table's 5,533 rows, and the share among people with a reading needs the first of these as its denominator.

An object's **type** fixes what its operations mean: whether `+` adds or joins, whether `==` compares exact values or rounded ones, whether a change made through one name reaches another. Most of the rules below never raise an error when a program assumes the wrong one; they return a value, and the value looks plausible. So almost every rule here comes with a check that compares the result with something computed another way: a count, a tolerance, an exact recomputation, a test of type or identity. A check that repeats the faulty step, such as a second filter written with the same string, shares its fault and cannot see it.

This page assumes the model of names bound to objects from [[python-and-jupyter|Programming with Python and Jupyter]]. It is the library's home for Python's built-in numbers, strings, bytes and containers, for floating-point representation as Python exposes it, and for aliasing; [[numpy|The NumPy Package]] and [[pandas|The pandas Package]] build arrays and tables on these types and change some of their rules. It follows the Python 3.13 documentation (the language reference, the built-in functions and types, and the floating-point tutorial) and Goldberg (1991) for floating point. Every number the page states on the site's own authority, other than those credited to another page, is printed by `tools/experiments/data-science/python-data-types.py` in the site's repository, run with Python 3.13.5 and pandas 2.2.3 under 64-bit Windows on a processor the script reports as "Intel64 Family 6 Model 158 Stepping 13" on 26 December 2026, with one check that also runs a Python 3.11.0 interpreter on the same machine. The script asserts each of them except the timings, of which earlier runs are reported as they were recorded. The data are the 5,533 adults examined in NHANES 2017 to 2018, joined from the public files as in [[exploratory-data-analysis|Performing Exploratory Data Analysis]], and the survey's prescription file.

## Integers and Booleans

### Integers of unlimited size

Python's `int` has no fixed size. `2**100` is 1267650600228229401496703205376, exactly, and 100 factorial, a number with 158 digits, is computed without loss. An integer object grows as needed: the object for 1 occupies 28 bytes and the object for $2^{100}$ 40 bytes. Integer arithmetic therefore never overflows, which is not true of the fixed-width integers of NumPy and pandas, where a result that exceeds the width wraps around silently. [[numpy|The NumPy Package]] shows a real case, the squared NHANES respondent numbers summed in `int32` to about a ninth of the true total, and compares it with the same sum in Python integers, which cannot wrap. Code that moves between the two kinds of integer can change its answer without warning.

Division has two operators. `7 / 2` is 3.5, a floating-point number, and `7 // 2` is 3, the floor of the quotient. The floor rounds toward minus infinity, not toward zero, so `-7 // 2` is $-4$, and the remainder follows the same convention: `-7 % 2` is 1. The two are tied together by the identity `x == (x//y)*y + (x%y)`, which the language reference states (Python Software Foundation, 2025e, §6.7): with the floor $-4$, the remainder must be $-7 - (-4)(2) = 1$.

### Booleans that count, and the denominator

`True` and `False` are the two values of type `bool`, which is a subclass of `int`: `isinstance(True, int)` is `True`, and `True + True` is 2. This is what makes counting with comparisons work, and what makes the mean of a list of Booleans a proportion: 1,900 of the 5,247 adults with a systolic reading is 36.2%.

The same rule makes a missing value disappear from a count without a trace. A missing measurement in NHANES tables read with pandas is NaN, the floating-point "not a number" value described under "NaN and missing values" below, and every ordered comparison with NaN is `False`: `nan >= 130` and `nan < 130` are both `False`. Over all 5,533 rows of the adults table, `sum(v >= 130 for v in all_sbp)` is still 1,900, and nothing marks the 286 rows that could not be compared. Divided by the length of the list, the count gives 34.3%, a share of everyone examined, in which a person without a reading counts as below 130.

The check is a count of what the denominator holds: the script counts 286 NaN among the 5,533 values with `math.isnan`, beside the 5,247 readings. The count shows that two denominators exist. It cannot say which one the question needs; that is a decision about the population, and here the question was about adults with a reading.

## Floating-point numbers

### The binary64 format

A `float` is a binary floating-point number. In the words of the Python tutorial, "almost all platforms map Python floats to IEEE 754 binary64 'double precision' values", which "contain 53 bits of precision" (Python Software Foundation, 2025a, §15.1, "Representation Error"); the double format has an 11-bit exponent and a width of 64 bits (Goldberg, 1991, section "The IEEE Standard", table of IEEE 754 format parameters). The script's `sys.float_info` reports the normal range, from about $2.2 \times 10^{-308}$ to $1.8 \times 10^{308}$ (smaller "subnormal" values exist, with fewer significant bits). Any decimal number of at most 15 significant digits survives conversion to a float and back (`sys.float_info.dig` is 15; Python Software Foundation, 2025g, entry "float_info"). The consequences follow from one observation that Goldberg (1991, section "Rounding Error", subsection "Floating-point Formats") makes at the start of his survey: although the decimal number 0.1 "has a finite decimal representation, in binary it has an infinite repeating representation", so it lies strictly between two floating-point numbers and is exactly representable by neither.

The float nearest to 0.1 is exactly

$$0.1000000000000000055511151231257827021181583404541015625 = \frac{3602879701896397}{2^{55}},$$

as `decimal.Decimal(0.1)` and `fractions.Fraction(0.1)` show, and as Worked problem 1 derives from the format: it is the nearest multiple of $2^{-56}$ to one tenth, larger by 0.4 of that spacing. Every literal `0.1` in a program means this number. What Python prints for it has changed between versions: older versions displayed 17 significant digits, `0.10000000000000001`, and since Python 3.1 the display is, "on most systems", the shortest decimal that identifies the same float, `0.1` (Python Software Foundation, 2025a, §15). The stored number is the same under both; only the printed digits differ.

### Rounded arithmetic

Arithmetic on floats is rounded at each step. "The IEEE standard requires that the result of addition, subtraction, multiplication and division be exactly rounded. That is, the result must be computed exactly and then rounded to the nearest floating-point number (using round to even)" (Goldberg, 1991, section "The IEEE Standard"). Each step is as accurate as the format allows, but the rounding errors of the inputs remain, and they show:

| Expression | Result |
|---|---|
| `0.1 + 0.2` | `0.30000000000000004` |
| `0.1 + 0.2 == 0.3` | `False` |
| `math.isclose(0.1 + 0.2, 0.3)` | `True` |
| `round(2.675, 2)` | `2.67` |
| `1e16 + 1 - 1e16` | `0.0` |
| `float(2**53 + 1) == float(2**53)` | `True` |

The documentation of `round` uses the 2.675 example itself: `round(2.675, 2)` "gives 2.67 instead of the expected 2.68", because "most decimal fractions can’t be represented exactly as a float" (Python Software Foundation, 2025d, entry "round"). The script shows the stored value, 2.67499999999999982236431605997495353221893310546875, slightly below the halfway point. `1e16 + 1` cannot be represented: the spacing between floats near $10^{16}$ is 2, so the exact sum lies halfway between $10^{16}$ and $10^{16} + 2$, the tie is resolved toward the neighbor with an even significand, $10^{16}$, and the 1 is lost entirely (Worked problem 2). Integers above $2^{53}$ are no longer all representable, because a 53-bit significand times a power of two of at least 2 can only be even. The relative spacing of floats near 1, the **machine epsilon**, is $2^{-52} \approx 2.22 \times 10^{-16}$ (`sys.float_info.epsilon`).

Python's `round` uses **round half to even**: when two candidates "are equally close, rounding is done toward the even choice" (Python Software Foundation, 2025d, entry "round"), so `round(0.5)` is 0, `round(1.5)` is 2 and `round(2.5)` is 2. Goldberg (1991, section "Exactly Rounded Operations", Theorem 5) gives Reiser and Knuth's reason for preferring it: when a number is repeatedly subtracted and added back with exactly rounded round-to-even arithmetic, the result settles after one step, while his worked example shows that rounding halves up can drift upward step after step. Worked problem 3 proves a related bound for a run of consecutive halves, and separates the tie rule from the representation error behind `round(2.675, 2)`. The rule itself changed with Python 3.0: "Exact halfway cases are now rounded to the nearest even result instead of away from zero" (Python Software Foundation, 2008), so `round(2.5)` returns 2 "rather than 3" as before.

### Comparing floats, and what a tolerance cannot see

Three habits follow from rounded arithmetic, each with a check and a limit.

Compare floats with a tolerance, such as `math.isclose(a, b)`, never with `==` unless both sides were computed the same way. `math.isclose` tests $|a - b| \le \max(r \cdot \max(|a|, |b|), t)$ with a relative tolerance $r$ of $10^{-9}$ and an absolute tolerance $t$ of 0 by default (Python Software Foundation, 2025f, entry "isclose"). This default cannot see that a number is near zero. `0.1 + 0.2 - 0.3` is 5.551115123125783e-17, and `math.isclose(0.1 + 0.2 - 0.3, 0.0)` is `False`; the documentation warns that `isclose(x, 0)` "is False for any nonzero x" with a relative tolerance below 1, and asks for "an appropriate positive abs_tol". With `abs_tol=1e-12` the script's comparison is `True`. A tolerance can also be too loose, and then it accepts a real difference. Its size is a statement about the data's precision, and no default supplies it; NumPy's `isclose` has other defaults (`rtol=1e-05, atol=1e-08` in the signature of NumPy 2.2.5), so the same comparison can pass in one library and fail in the other.

Do not use floats for quantities that must be exact in decimal, such as currency, where Python's `decimal` module or integer cents are appropriate. A `Decimal` is exact only if it is built from the decimal text: `Decimal("2.675")` rounded half up to two places gives 2.68, while `Decimal(2.675)`, built from the float, carries the float's error and gives 2.67 under the same rule. A check in exact arithmetic inherits any error in its input.

Be wary of subtracting nearly equal numbers that both carry rounding error, which Goldberg (1991, section "Cancellation") calls catastrophic cancellation: "cancellation can cause many of the accurate digits to disappear, leaving behind mainly digits contaminated by rounding error". [[numpy|The NumPy Package]] shows it in a variance computed by the shortcut formula $\overline{x^2} - \bar{x}^2$ in single precision, and checks the result against the two-pass formula, which subtracts the mean before squaring.

### Summation and the Python version

Adding 0.1 ten times in a loop gives 0.9999999999999999. The built-in `sum` gave the same through Python 3.11. From Python 3.12, "sum() now uses Neumaier summation to improve accuracy and commutativity when summing floats or mixed ints and floats" (Python Software Foundation, 2023), and the entry for `sum` records the change: "Summation of floats switched to an algorithm that gives higher accuracy and better commutativity on most builds" (Python Software Foundation, 2025d). Under Python 3.13.5, `sum([0.1] * 10)` returns 1.0; the same call under Python 3.11.0, run by the script on the same machine, returns 0.9999999999999999. `math.fsum`, which "Avoids loss of precision by tracking multiple intermediate partial sums" (Python Software Foundation, 2025f), returns 1.0 in both. Worked problem 4 shows that 1.0 is the correctly rounded answer. A program can therefore run without error under both versions and print different final digits, which is why results are stated with the version that produced them.

On the 5,247 systolic readings, a loop that adds them one by one ends at 663,010.000000001. Python 3.13.5's `sum` and `math.fsum` both give 663,010.0, which the script confirms is the exact sum of the stored values, computed in rational arithmetic with `fractions.Fraction`, rounded to the nearest float. The loop's total is off by $9/2^{33}$, about $10^{-9}$, in the fifteenth significant digit, and the mean is 126.36 at two decimals by every route. Whether a change of summation algorithm moves a printed digit anywhere in this collection's scripts was not measured. The site's scripts round printed values half up from exact or unrounded results and use `math.fsum` for sums of floats that decide a result (the README of `tools/experiments/data-science/`).

Two checks guard against this kind of drift. Comparing `sum` with `math.fsum` on the same data catches an inaccurate sum under any version. An assertion of the interpreter version, `assert sys.version_info >= (3, 12)` in this page's script, stops a run under an interpreter older than 3.12, whose `sum` may give other digits, instead of letting it print them; it does not stop a later version that changes the algorithm again. Neither check sees a change in a library the script calls, which is why the NumPy and pandas pages state their library versions too.

### NaN and missing values

IEEE 754 also defines special values: infinities and NaN ("not a number"), the result of undefined operations such as $0/0$ in floating point (Goldberg, 1991, section "Special Quantities"). pandas and NumPy use NaN as the marker for a missing measurement, which is why it matters here. NaN is not equal to anything, including itself: `nan == nan` is `False`, and the test for it is `math.isnan(x)` (or `pd.isna`). Python's containers check identity before equality: for container types such as lists, tuples, sets and dictionaries, the language reference defines `x in y` as equivalent to `any(x is e or x == e for e in y)` (Python Software Foundation, 2025e, §6.10.2). So with `nan = float("nan")`, the expression `nan in [nan]` is `True`, because it is the same object, while `float("nan") in [nan]` is `False`. Code that tests for missing values with `==` or `in` is wrong without raising an error.

A NaN test finds only the missing values that are stored as NaN. In the blood pressure file, 83 diastolic readings among 53 of the 5,533 adults are 0. The NHANES documentation allows them: its editing rules say "Diastolic BP can be zero", and its codebook counts the zeros among the valid values of the first reading (range 0 to 136, 6,302 values) (National Center for Health Statistics, 2020). So neither `math.isnan` nor a count against the codebook flags them, and no check on this page catches them. The script finds the 83 only because it was told to count zeros. Whether a zero is a measurement or a missing value is the analyst's decision, made by reading the documentation, and the site's data loader treats it as missing. [[cleaning-data|Cleaning Data]] treats such values in tables, among them a zero stored in a SAS transport file that pandas reads as $2^{-260}$, so that a test for zero fails.

## Strings and bytes

A `str` is an immutable sequence of Unicode characters. `len("café")` is 4 characters, although its UTF-8 encoding takes 5 bytes. Strings cannot be changed in place, `word[0] = "N"` raises `TypeError: 'str' object does not support item assignment`, so every string method returns a new string.

Text and numbers do not mix: `"120" + 1` raises `TypeError: can only concatenate str (not "int") to str`, and `"120" + "1"` is the string `"1201"`, a common bug when numbers are read from a file as text. `int("120") + 1` is 121.

**f-strings** are the standard way to put values into text. A format specification after a colon controls the output:

| Expression | Output |
|---|---|
| `f"{m:.1f}"` | `126.4` |
| `f"{n:,}"` | `5,533` |
| `f"{p:.1%}"` | `36.2%` |
| `f"{m=:.2f}"` | `m=126.36` |

where `m` is the mean systolic pressure of the 5,247 adults with a reading, `n` the number of adults and `p` the share of those with a reading at or above 130. The last form, with `=`, prints the expression as well as its value, which is useful for checking intermediate results.

Python 3 separates text from **bytes**, sequences of 8-bit values with no character encoding attached. Data files are bytes until decoded, and some readers return them undecoded. The NHANES prescription file, read with `pandas.read_sas` under pandas 2.2.3 (and, in a separate run on the same machine, under pandas 3.1.1 with NumPy 2.5.4), gives each generic drug name as bytes: all 19,643 rows of the column hold `bytes` values, 5,209 of them an empty `b''` where no name was recorded, and the first non-empty name is `b'ENALAPRIL; HYDROCHLOROTHIAZIDE'`. A bytes value never equals a string, `b'MELOXICAM' == 'MELOXICAM'` is `False`, so a filter written with the string `'MELOXICAM'` matches 0 rows, where the bytes `b'MELOXICAM'`, or the column decoded as this site's data loader decodes it with `value.decode("latin-1")`, matches 94. Both versions give these counts. Under pandas 3.1.1 the call also prints a `Pandas4Warning` that "the default will change from None to 'infer', and character columns will be decoded rather than returned as bytes". The warning names the encoding as "ISO-8859-1", the latin-1 that the site's loader uses, and the column decoded that way matches all 94 rows, so the same string filter written under one version would give 0 under pandas 3.1.1's default and 94 under the announced one, with no error in either.

Two checks catch the empty filter. Counting the types in the column, `Counter(type(v).__name__ for v in column)`, shows bytes before any filter is written. Counting the rows a filter keeps, and treating zero as an error, catches it after. A count above zero does not show that every intended row matched (a name spelled differently in the file would still be missed); that needs a total from another source.

## Containers

Python has four general-purpose built-in containers. They differ in whether their elements keep an order, whether they can be changed after creation, and how elements are found:

| Type | Example | Ordered | Mutable | Elements found by | Duplicates |
|---|---|---|---|---|---|
| list | `[120, 135]` | yes | yes | position | allowed |
| tuple | `(1, "female")` | yes | no | position | allowed |
| set | `{1, 2, 3}` | no | yes | value (hash) | removed |
| dict | `{"never": 3301}` | insertion order | yes | key (hash) | keys unique |

A **list** is the general sequence. A **tuple** is a fixed record, such as a pair of coordinates or the several values a function returns ([[python-functions|Python Functions]]). A **set** holds distinct values; the race codes of the NHANES adults, `{int(r) for r in adults.race}`, are the six codes 1, 2, 3, 4, 6 and 7. A **dict** maps keys to values. Iteration over a dictionary follows the order in which keys were inserted, a guarantee of the language since Python 3.7 and before that "an implementation detail of CPython from 3.6" (Python Software Foundation, 2025b, section "Mapping Types — dict").

### Costs of finding an element

Lists and tuples store their elements in a contiguous array of references, so access by position is immediate, while finding a value means comparing against the elements one by one. Sets and dictionaries are **hash tables**: an element's hash value tells Python where to look, so membership tests and lookups take, on average, about the same time however large the collection is. The difference is large even for small data. On this machine, searching the list of the 5,533 respondent numbers for a number that is not there took tens of microseconds, and searching a set of the same numbers tens of nanoseconds, about 1,000 times less: the ratio was from 915 to 1,016 in eight runs on 26 December 2026 (980, 1,016, 958, 979, 993, 915, 962 and 986; each run is listed in `tools/experiments/data-science/data/python-data-types-timing-runs.tsv`). Each time is the best of five repeats of `timeit`. A loop that checks membership in a list inside another loop over the same data is quadratic, and turning the list into a set once is often the whole fix. The cost of building the set, and the number of lookups at which it pays for itself, were not measured here.

The speed costs memory. The list of 5,533 numbers takes 47,160 bytes for its array of references and the tuple 44,304. The list was built by a comprehension, so it grew as elements were appended, and `sys.getsizeof` counts its spare slots too: 5,888 slots in all, the same size that the list `[v >= 130 for v in sbp]` of 5,247 Booleans reaches ("Comprehensions and generator expressions"). A list of the same 5,533 numbers made at once by `tolist()` takes 44,320 bytes. The set takes 524,504 bytes and a dictionary of the same keys 294,992. These are the sizes of the containers themselves: `sys.getsizeof` accounts "only the memory consumption directly attributed to the object", "not the memory consumption of objects it refers to" (Python Software Foundation, 2025g), so the 28-byte integer objects that all four refer to come on top. They are details of 64-bit CPython 3.13, and other versions can give different figures, as they can for the 28-byte integer and the generator object below.

### Hashability

Sets and dictionary keys must be **hashable**: "An object is hashable if it has a hash value which never changes during its lifetime" (Python Software Foundation, 2025c, entry "hashable"). Immutable built-in values are hashable, mutable containers are not. `{[1, 2]: "x"}` raises `TypeError: unhashable type: 'list'`, and so does a tuple that contains a list, `hash((1, [2]))`, because a tuple is hashable only if everything in it is. "Keys must be immutable" is the usual short form of the rule; "keys must be hashable" is the precise one.

### A misspelt key

Assignment to a key creates the key if it does not exist, so a misspelt key adds an entry instead of raising an error: after `d["curent"] = 1`, the dictionary `{"never": 0, "former": 0}` has three keys. Reading a missing key does raise `KeyError`, and `d.get(key, default)` reads with a fallback. Two checks catch the typo. Creating every key up front and updating with `d[key] += 1`, which reads before it writes, raises `KeyError: 'curent'`. Comparing the keys with the set expected, `set(d) - {"never", "former", "current"}`, returns `{'curent'}`. Neither sees a typo made the same way in the expected set and in the update, because the check then shares the mistake.

## Names, objects and aliasing

Assignment binds a name to an object, as [[python-and-jupyter|Programming with Python and Jupyter]] describes. With immutable objects such as numbers, strings and tuples, the distinction between the name and the object rarely matters, because the object cannot change. With mutable objects it decides what a program does.

{{figure: names-and-objects.svg | Three statements, three states of the program. After b = a, the two names refer to one list, so b.append(150) changes the list that a refers to as well. b = b + [160] builds a new list and rebinds b to it, so from then on a and b are different objects.}}

Several common mistakes are this one picture in different forms, and none raises an error.

**Repeated inner lists.** The expression `[ [0] * 3 ] * 3`, meant to build a 3 by 3 grid of zeros, makes a list containing the same inner list three times. Setting `grid[0][0] = 1` changes all three rows, giving rows `[1, 0, 0]`, `[1, 0, 0]` and `[1, 0, 0]`. A comprehension, `[ [0] * 3 for _ in range(3) ]`, makes three separate lists.

**Shallow copies.** `copy.copy(record)` makes a new dictionary whose values are the same objects as the original's. For a record `{"seqn": 1, "readings": [130, 128]}`, appending a reading to the original's list also changes the shallow copy's, since it is the same list; `copy.deepcopy` copies the nested list too and is unaffected.

**Immutable is not frozen.** A tuple cannot be changed, but the objects it holds can: appending to the list inside `(1, [130, 128])` gives `(1, [130, 128, 200])`.

**Augmented assignment.** For a list, `x += [3]` changes the list in place, so another name `y` bound to the same list sees `[1, 2, 3]`. For a tuple, which cannot change, `u += (3,)` creates a new tuple and rebinds `u`, leaving `v` as `(1, 2)`. The same operator mutates or rebinds depending on the type.

The test for "same object" is `is`, and for "equal value" is `==`; `is` is reserved for identity questions, chiefly `x is None`. Identity is also the check for each mistake above. The three rows of `[ [0] * 3 ] * 3` are one object, so `len({id(row) for row in grid})` is 1, against 3 for the comprehension's grid; `shallow["readings"] is record["readings"]` is `True` for the shallow copy and `False` for the deep one. Equality cannot serve here: before the first change, the shared rows and the separate rows are equal, and only identity tells them apart. The same aliasing question arises for arrays and tables, where it is called views and copies; NumPy and pandas answer it differently, and pandas changed its answer in version 3 ([[pandas|The pandas Package]]).

## Comprehensions and generator expressions

A **comprehension** builds a container from an iterable in one expression, optionally filtering:

```python
high = [round(v) for v in sbp if v >= 180]          # list: 95 adults
races = {int(r) for r in adults.race}               # set: {1, 2, 3, 4, 6, 7}
counts = {s: smk.count(s) for s in set(smk)}        # dict
```

A comprehension says what the result is rather than how to build it step by step. For counting, `collections.Counter(smk)` gives the smoking categories of the 5,533 adults directly, 3,301 never, 1,260 former and 972 current smokers, and the same dictionary as the explicit loop `d[s] = d.get(s, 0) + 1`, which the script checks. The three counts sum to 5,533, the number of adults, so the script's filter, which keeps only string statuses, dropped no one; comparing the counts' sum with the number of rows is the check that would show how many a filter dropped.

Parentheses instead of brackets make a **generator expression**, which produces its values one at a time instead of storing them. `sum(v >= 130 for v in sbp)` from the count of 1,900 is one: the generator object occupies 200 bytes however long the data, while the list `[v >= 130 for v in sbp]` occupies 47,160 bytes for its references. For a single pass over large data, the generator avoids building a list that is used once.

For numerical work on many values, neither lists nor comprehensions are the right tool. NumPy arrays hold numbers in a fixed-width binary form, compactly and with arithmetic that runs in compiled loops, which is the subject of [[numpy|The NumPy Package]].

## Worked problems

The four problems derive the floating-point facts stated above from the binary64 format itself. Each uses only the format (a sign, a 53-bit significand $m$ with $2^{52} \le m < 2^{53}$ for normal numbers, and a power of two) and the rule that every result is the representable number nearest the exact one, with ties going to the even significand (Goldberg, 1991, section "The IEEE Standard"). The script checks each step in exact rational arithmetic.

**Problem 1 (the stored value of 0.1).** Derive $3602879701896397 / 2^{55}$ without asking Python.

*Solution.* Since $2^{-4} = 0.0625 \le 0.1 < 0.125 = 2^{-3}$, a float near 0.1 has the form $m \times 2^{-4} \times 2^{-52} = m / 2^{56}$ with $2^{52} \le m < 2^{53}$. Consecutive floats there are $2^{-56}$ apart. The nearest one to $1/10$ has $m$ equal to the integer nearest $2^{56}/10 = 7{,}205{,}759{,}403{,}792{,}793.6$, which is $m = 7{,}205{,}759{,}403{,}792{,}794$; the fractional part 0.6 is not a tie, so no tie rule is needed. Then $m / 2^{56} = 3{,}602{,}879{,}701{,}896{,}397 / 2^{55}$ after cancelling a factor of 2, the value `Fraction(0.1)` reports. Rounding moved the number up by $0.4 \times 2^{-56}$, about $5.55 \times 10^{-18}$, which is why the decimal expansion of the stored value begins 0.1000000000000000055. The same computation for 2.675, which lies in $[2, 4)$ where the spacing is $2^{-51}$, gives $2.675 \times 2^{51}$ with fractional part 0.4, so it rounds down. The stored value is below 2.675 by about $1.78 \times 10^{-16}$, the fact behind `round(2.675, 2)`.

**Problem 2 (why `1e16 + 1 - 1e16` is 0).** Show that the 1 is lost, and predict `1e16 + 3`.

*Solution.* Since $2^{53} \approx 9.007 \times 10^{15} \le 10^{16} < 2^{54}$, floats in this range are $m \times 2^{53-52} = 2m$, so the spacing is 2 (`math.ulp(1e16)` is 2.0). The exact sum $10^{16} + 1$ lies exactly halfway between $10^{16} = 2 \times (5 \times 10^{15})$ and $10^{16} + 2 = 2 \times (5 \times 10^{15} + 1)$. The tie goes to the even significand, $5 \times 10^{15}$, so the sum rounds to $10^{16}$, and subtracting $10^{16}$ leaves 0. By the same rule $10^{16} + 3$ is halfway between significands $5 \times 10^{15} + 1$ (odd) and $5 \times 10^{15} + 2$ (even), so it rounds up to $10^{16} + 4$. Adding a small number to a large one can therefore lose it or round it up to twice its size, depending only on the last bit of the large one.

**Problem 3 (round half to even against half up).** For a run of $L$ consecutive halves, find the total rounding error of each rule, and show that half to even keeps it bounded while half up lets it grow with $L$. Then explain why `round(0.125, 2)` and `round(2.675, 2)` both end in a smaller digit than a person rounding by hand expects, and show that the two causes differ.

*Solution.* **Claim.** For the halves $k + \tfrac{1}{2}$, $k = a, a + 1, \ldots, a + L - 1$ (any integer $a$, any length $L \ge 1$), rounding half up has total error exactly $L/2$. Rounding half to even has total error 0 when $L$ is even and $\pm\tfrac{1}{2}$ when $L$ is odd: $-\tfrac{1}{2}$ if $a$ is even, $+\tfrac{1}{2}$ if $a$ is odd.

*Proof.* Half up rounds every $k + \tfrac{1}{2}$ to $k + 1$, an error of $+\tfrac{1}{2}$ each, so the $L$ errors total $L/2$. Half to even rounds $k + \tfrac{1}{2}$ to whichever of $k$ and $k + 1$ is even: down, with error $-\tfrac{1}{2}$, when $k$ is even, and up, with error $+\tfrac{1}{2}$, when $k$ is odd. Split the run into consecutive pairs $(a, a + 1), (a + 2, a + 3), \ldots$. Each pair holds one even and one odd $k$, so its two errors cancel. If $L$ is even the pairs use up the run and the total is 0. If $L$ is odd one term is left over, the last one, $k = a + L - 1$, which has the parity of $a$ because $L - 1$ is even; its error, $-\tfrac{1}{2}$ for even $a$ and $+\tfrac{1}{2}$ for odd $a$, is the total. $\square$

So half to even is not exactly unbiased on every run, but on a run of consecutive halves its total error never exceeds half a unit, while half up's grows linearly with the number of ties. **Example.** For $k = 0, \ldots, 99$ ($a = 0$, $L = 100$) the exact total is $\sum_{k=0}^{99} k + 50 = 4{,}950 + 50 = 5{,}000$; half up gives $5{,}050$ and half to even $5{,}000$. For $k = 0, 1, 2$ the half-to-even errors are $-\tfrac{1}{2}, +\tfrac{1}{2}, -\tfrac{1}{2}$, total $-\tfrac{1}{2}$, as the claim says for odd $L$ and even $a$. The script confirms both cases and checks the claim for every start from 0 to 9 and every length from 1 to 40. For ties scattered over data rather than in a run, the same pairing applies to the even and odd neighbors that occur, so the total error is small when the two occur about equally often and grows with the imbalance otherwise. In the NHANES systolic means no tie arises: every reading is even ([[types-of-numerical-data|Types of Numerical Data]]) and each mean averages one to three readings, so it is a whole number or a whole number plus a third or two thirds, never a half. The script finds 2,055 of the 5,247 means whole and 3,192 in thirds, with no exact tie at one decimal or at the integer, so the tie rule never decides how these means round.

Now the two calls. 0.125 is $1/8$, exactly representable, so `round(0.125, 2)` faces a true tie between 0.12 and 0.13 and goes to the even last digit, 0.12; rounding the exact value half up would give 0.13. Here the cause is the tie rule. 2.675 is not representable: by Problem 1 the stored value is below 2.675, so there is no tie at all, and both rules give 2.67 from the stored value; only the decimal 2.675, which the program never holds, rounds half up to 2.68. Here the cause is representation, and no choice of tie rule changes it. Rounding half up from an exact value avoids both effects. The site's scripts round printed values half up from exact or unrounded results (the README of `tools/experiments/data-science/`); a value rounded from an unrounded float keeps the representation error.

**Problem 4 (`sum([0.1] * 10)` by version).** What is the correctly rounded sum of ten copies of the stored 0.1, and how far from it are the loop and the two versions of `sum`?

*Solution.* Exactly, $10 \times 3{,}602{,}879{,}701{,}896{,}397 / 2^{55} = 36{,}028{,}797{,}018{,}963{,}970 / 2^{55} = 1 + 2^{-54}$, since $2^{55} = 36{,}028{,}797{,}018{,}963{,}968$. Above 1 the floats are $2^{-52}$ apart, so $1 + 2^{-54}$ is a quarter of a spacing above 1.0 and rounds to 1.0. That is the correctly rounded answer, and `math.fsum` returns it. The loop instead rounds after each of its ten additions, and the errors accumulate downward: it ends at $1 - 2^{-53}$, printed 0.9999999999999999, the largest float below 1. Python 3.11.0's `sum` gives the same value as the loop, as the script checks. Python 3.13.5's `sum` carries a compensation term that collects the rounding error of each addition (Neumaier's method, which the Python 3.12 release notes name) and adds it back at the end, which here recovers the correctly rounded 1.0. The difference between versions is one unit in the last place, and the newer version gives the correctly rounded value.

## Checks that do not share the mistake

Every failure on this page returned a value instead of raising an error: a share with the wrong denominator, a float that is not the decimal written, a sum whose last digit depends on the interpreter, a missing value stored as a number, a filter that matched no rows, a dictionary with an extra key, two rows that were one. Six of the seven have a check that compares the result with something produced another way: a count of the NaN values the denominator holds, a tolerance or a `Decimal` built from the decimal text, `math.fsum` or the exact sum in rational arithmetic beside a version assertion, a count of the types in a column and of the rows a filter keeps, the set of keys expected, an identity test. The seventh has none: the documentation counts the diastolic zeros as valid, so treating them as missing is a decision made by reading it, not a comparison. Each check also has a blind spot that the page states: a tolerance cannot see a difference from zero without an absolute part, a `Decimal` built from a float carries the float's error, a version assertion does not stop a later change, a count above zero does not show that every intended row matched, and a key check that repeats the typo passes it. A check helps as far as it does not share the step it checks.

[[python-functions|Python Functions]] carries the binding of names to objects into function calls, where passing an argument binds a parameter to the caller's object, and shows the mutable default that is created once and shared by every call. [[numpy|The NumPy Package]] replaces the containers with fixed-width arrays whose integers wrap and whose single-precision floats lose digits in the shortcut variance. [[pandas|The pandas Package]] adds labels, skips NaN in its reductions, and makes every selection behave as a copy under the copy-on-write rules of pandas 3. [[cleaning-data|Cleaning Data]] takes up missing values that are stored as codes and numbers rather than as NaN.

## References

- Goldberg, D. (1991). What every computer scientist should know about floating-point arithmetic. *ACM Computing Surveys*, 23(1), 5–48. https://doi.org/10.1145/103162.103163 (Consulted in the edited reprint, Appendix D of Sun Microsystems' *Numerical Computation Guide*, https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html; section names follow the reprint.)
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Blood Pressure (BPX_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPX_J.htm (Accessed 26 December 2026.)
- Python Software Foundation (2008). *What's New In Python 3.0*. Python 3.13 documentation. https://docs.python.org/3.13/whatsnew/3.0.html (Accessed 26 December 2026.)
- Python Software Foundation (2023). *What's New In Python 3.12*. Python 3.13 documentation. https://docs.python.org/3.13/whatsnew/3.12.html (Accessed 26 December 2026.)
- Python Software Foundation (2025a). *Floating-Point Arithmetic: Issues and Limitations*. The Python Tutorial. https://docs.python.org/3.13/tutorial/floatingpoint.html (Python 3.13 documentation, accessed 26 December 2026.)
- Python Software Foundation (2025b). *Built-in Types* (section "Mapping Types: dict"). Python 3 documentation. https://docs.python.org/3.13/builtins/stdtypes.html (Python 3.13 documentation, accessed 26 December 2026.)
- Python Software Foundation (2025c). *Glossary* (entry "hashable"). Python 3 documentation. https://docs.python.org/3.13/glossary.html (Python 3.13 documentation, accessed 26 December 2026.)
- Python Software Foundation (2025d). *Built-in Functions* (entries "round" and "sum"). Python 3 documentation. https://docs.python.org/3.13/builtins/functions.html (Python 3.13 documentation, accessed 26 December 2026.)
- Python Software Foundation (2025e). *The Python Language Reference*, section 6, "Expressions" (binary arithmetic operations; membership test operations). https://docs.python.org/3.13/reference/expressions.html (Python 3.13 documentation, accessed 26 December 2026.)
- Python Software Foundation (2025f). *math: Mathematical functions* (entries "fsum" and "isclose"). Python 3 documentation. https://docs.python.org/3.13/library/math.html (Python 3.13 documentation, accessed 26 December 2026.)
- Python Software Foundation (2025g). *sys: System-specific parameters and functions* (entries "float_info" and "getsizeof"). Python 3 documentation. https://docs.python.org/3.13/library/sys.html (Python 3.13 documentation, accessed 26 December 2026.)
