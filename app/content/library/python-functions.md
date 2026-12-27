---
title: Python Functions
summary: Writing functions for analysis code, and the checks that catch the function rules that give wrong answers without an error. A function that averages NHANES blood pressure readings; how arguments are matched to parameters, keyword-only and positional-only parameters, and a misspelt option lost in **kwargs; the mutable default evaluated once; pass by assignment and a function that changes its caller's DataFrame; scope, UnboundLocalError and a global read at call time; closures and the late binding that makes three cutoffs act as one; functions passed to pandas, whose groupby apply changed between versions; type hints that Python does not check at run time.
tags: data science, Python, functions, arguments, scope, closures, lambda, type hints, pass by assignment, NHANES
parent: python-for-data-science
---

Python fills parameters from positional arguments, then keywords, then defaults, and rejects ambiguous calls. Under Python 3.13.5 several rules give wrong answers without an error, each with a check: a list default, evaluated once, accumulates across calls; a function that assigns a column changes its caller's DataFrame; a global is read at call time; lambdas made in a loop over cutoffs of 120, 130 and 140 mm Hg all test against 140, flagging 1,113 of the 5,247 NHANES 2017 to 2018 adults with a systolic reading at each; a helper that reads its own options loses a misspelt one in `**kwargs`; type hints are never checked at run time. `groupby(...).apply` passes the grouping column to its function under pandas 2.2.3, with a warning hidden in imported modules, and not under 3.1.1. Limits: each check sees only what it compares; point tests at 110 and 150 mm Hg pass the late-bound code, and the check for globals misses a global read inside a generator expression, as in the page's example.

NHANES measured each examined person's blood pressure up to three times. Person 93808 has systolic readings of 120, 122 and 122 mm Hg and diastolic readings of 0, 48 and 48. Person 93705 has only a third reading, 202 over 62; the first two are missing. An analysis needs one number per person, the mean of the readings that exist, and for the diastolic pressure it needs to decide what a recorded 0 means: the survey documentation notes that "Diastolic BP can be zero" (National Center for Health Statistics, 2020), and [[introduction-to-data-wrangling|Introduction to Data Wrangling]] explains why and treats such zeros as missing when averaging. The rule is the same for every person, so it belongs in a function:

```python
def mean_reading(readings, drop_zero=False):
    """Return the mean of the readings that are present (not NaN), or NaN if there are none."""
    vals = [r for r in readings if not math.isnan(r) and not (drop_zero and r == 0)]
    return sum(vals) / len(vals) if vals else math.nan
```

For person 93808 it gives a systolic mean of 121.33, and a diastolic mean of 32.0 with the zero counted, 48.0 with `drop_zero=True`. For person 93705 it gives 202.0 and 62.0, from the one reading each, and for a person with no readings it returns NaN instead of failing with a division by zero. Applied to all 8,704 people in the file, the choice of `drop_zero` changes the diastolic mean of 194 of the 6,714 who have a reading (Worked problem 1), and nothing in the output says which choice was made.

A **function** names a computation, so that it can be used many times, tested once and changed in one place. Being tested once is what makes a function the unit of checking in analysis code: a rule written once can be compared with a case worked by hand, such as person 93808's 48.0, and every later use inherits the comparison. Python's rules for calling functions also produce several behaviors that give a plausible wrong answer rather than an error, silent failures: a default that remembers earlier calls, a function that changes the table it was given, a test that compares with the wrong cutoff. Each has a check that catches it, and each check has inputs it cannot see.

This page assumes the model of names bound to objects in [[python-data-types|Python Data Types]] and the notebook's hidden state in [[python-and-jupyter|Programming with Python and Jupyter]]. It is the home of argument matching, default values, pass by assignment, scope, closures and type hints. It follows the Python tutorial (Python Software Foundation, 2025b, §4.8 and §4.9) and the language reference (2025a, §6.3.4; 2025c, §4.2). Every result comes from `tools/experiments/data-science/python-functions.py`, run with Python 3.13.5, pandas 2.2.3, NumPy 2.2.5, scikit-learn 1.6.1 and matplotlib 3.10.1; its first sections were rerun on 23 November 2026, and the checks were added and the whole script run on 26 December 2026. The script was also run with pandas 3.1.1 and NumPy 2.5.4 in a separate environment without scikit-learn and matplotlib, which skips the steps that need them; its results are the same except where the page gives both versions.

## Definition and return

A definition starts with `def`, the function's name and its **parameters** in parentheses; the indented **body** follows. `def` is an ordinary statement: when it executes, it creates a function object and binds the name to it, which is why a function must be defined before the line that calls it runs (though not necessarily before that line in the file: a call inside another function's body is fine as long as the definition has executed by the time the call happens).

`return` ends the call and gives its value. A function that finishes without `return` returns `None`, which gives no error at the point of the mistake: a function whose last line is `x * 2` instead of `return x * 2` returns `None`, and the `None` travels on until something fails far from the cause. A function returns one object, but the object can be a tuple, and **unpacking** assigns its parts to several names at once:

```python
def summary(values):
    return min(values), max(values), sum(values) / len(values)

lo, hi, avg = summary([118, 126, 131])     # 118, 131, 125.0
```

**Checking a function against a hand-computed case.** The simplest check of a function is a call whose answer is known without it. Person 93808's diastolic readings give 48.0 by hand once the zero is dropped, and `assert mean_reading([0.0, 48.0, 48.0], drop_zero=True) == 48.0` passes; the same kind of assertion on a function `no_return(x)` whose body is the bare line `x * 2`, `no_return(3) == 6`, is `False`, so the mistake surfaces at the test rather than downstream. A test sees only the cases it calls: a function that is right for three readings and wrong when all are missing passes a test that never calls it with missing readings, which is why `mean_reading` is also called on `[nan, nan]`.

The string on the first line of the body is the **docstring**, which `help(mean_reading)` and editors display. By convention (Goodger and van Rossum, 2001) it starts with a one-line summary phrased as a command ("Return the mean ...") rather than as a description ("Returns the mean ..."), and goes on to describe the arguments and the return value. In analysis code it is also where assumptions belong, such as what the function does with missing values and with zeros.

## Matching arguments to parameters

The values given in a call are **arguments**; the names in the definition are **parameters**. Python matches them in a fixed order: positional arguments fill parameters from the left, then keyword arguments fill parameters by name, then defaults, "calculated, once, when the function is defined", fill whatever remains, and any parameter still unfilled is an error (Python Software Foundation, 2025a, §6.3.4). With

```python
def linear(b0, b1, x):
    return b0 + b1 * x
```

`linear(3, 5, 2)` and `linear(x=2, b0=3, b1=5)` both return 13. The rules forbid ambiguity rather than guess, and under Python 3.13.5 the three calls below fail with these messages:

| Call | Result |
|---|---|
| `linear(1, 2, b1=3)` | `TypeError: linear() got multiple values for argument 'b1'` |
| `linear(1, 2)` | `TypeError: linear() missing 1 required positional argument: 'x'` |
| `linear(b0=1, 2, 3)` | `SyntaxError: positional argument follows keyword argument` |

The last is rejected when the code is compiled, before anything runs. Keyword arguments are the safer habit for any function with more than two or three parameters, which includes most library functions: `pd.cut(ages, bins=[17, 39, 59, 80], labels=["18-39", "40-59", "60+"])` reads correctly and survives a change in the order of the parameters, while the positional version does neither.

### Defaults, keyword-only and positional-only parameters

A parameter with a **default**, written `factor=1.0`, can be omitted from a call. Two markers in the parameter list restrict how the others may be passed. Parameters after a bare `*` are **keyword-only** (Talin, 2006; Python 3.0), and parameters before a `/` are **positional-only** (Hastings, Galindo Salgado, Corchero and Vander Weele, 2018; Python 3.8):

```python
def scale(values, /, factor=1.0, *, center=False):
    m = sum(values) / len(values) if center else 0.0
    return [(v - m) * factor for v in values]
```

`scale([1, 2, 3], 2)` returns `[2.0, 4.0, 6.0]` and `scale([1, 2, 3], center=True)` returns `[-1.0, 0.0, 1.0]`. `scale([1, 2, 3], 2, True)` fails, because `center` can only be named (`TypeError: scale() takes from 1 to 2 positional arguments but 3 were given`), and `scale(values=[1, 2, 3])` fails because `values` cannot be. Keyword-only parameters keep Boolean switches readable: a call that ends in `True, False` says nothing, one that ends in `center=True, inplace=False` says what it does. The libraries that ran use them: in scikit-learn 1.6.1 all three parameters of `StandardScaler` (`copy`, `with_mean`, `with_std`) are keyword-only, and in pandas 2.2.3 every parameter of `DataFrame.sort_values` after `by`, `inplace` among them, is keyword-only (the script reads both signatures).

### Variable numbers of arguments

A parameter written `*args` collects any extra positional arguments into a tuple, and `**kwargs` collects extra keyword arguments into a dictionary:

```python
def describe(*cols, **opts):
    return cols, opts

describe("sbp", "dbp", digits=1)        # (('sbp', 'dbp'), {'digits': 1})
```

The same symbols in a call do the reverse, spreading a sequence into positional arguments and a dictionary into keyword arguments: `describe(*args, **kwargs)` with `args = ("sbp", "dbp")` and `kwargs = {"digits": 1}` gives the same result. Their main use in practice is passing options through: a plotting helper that accepts `**kwargs` and hands them to matplotlib lets its caller set any option matplotlib knows, without the helper listing them. pyplot does the same: in matplotlib 3.10.1, `plt.plot` passes its `**kwargs` on to `gca().plot`, the method of the current Axes (the script reads its source).

**Example (a misspelt option that vanishes).** A `**kwargs` parameter accepts every keyword, including misspelt ones. A helper that reads its options with `opts.get("digits", 2)` returns the mean systolic pressure of the 5,247 adults as 126.0 when called with `digits=0`, and as 126.36, with no error, when called with `digit=0`: the misspelt key sits unread in the dictionary. Where the options reach matplotlib, matplotlib rejects unknown names: `plt.plot([1, 2], colour='red')` raises `AttributeError: Line2D.set() got an unexpected keyword argument 'colour'`. A helper that consumes options itself needs the same check, three lines that compare the keys with the names it knows and raise `TypeError` on any other; the script's checked version rejects `digit=0`. The check sees only names; a correctly spelt option with a wrong value passes it.

### The mutable default

A default value is evaluated once, when the `def` statement runs, not on each call. The Python tutorial puts it as an "Important warning: The default value is evaluated only once. This makes a difference when the default is a mutable object such as a list, dictionary, or instances of most classes" (Python Software Foundation, 2025b, §4.9.1). A function meant to start a new list of flagged respondents on each call,

```python
def add_flag(seqn, flagged=[]):
    flagged.append(seqn)
    return flagged
```

returns `[93705]` on the first call and `[93705, 93706]` on the second, since both calls append to the one list created with the function. The list is visible in `add_flag.__defaults__`, which after the two calls is `([93705, 93706],)`. The standard form uses `None` as a sentinel and creates the list inside the body, where it is created on every call:

```python
def add_flag(seqn, flagged=None):
    if flagged is None:
        flagged = []
    flagged.append(seqn)
    return flagged
```

The rule extends beyond lists: any default that is mutable, or that is computed from something that changes (the current time, a global setting), is fixed at definition time.

**Checking for mutable defaults.** Two checks catch the list default. A test that calls the function more than once and compares each result with a hand-computed one fails on the original (its third call in the script returns `[93705, 93706, 93707]` where `[93707]` was meant) and passes on the fixed form (a second call returns `[93706]`). A scan of signatures needs no call: reading `__defaults__` and `__kwdefaults__` of every module-level function the script defines and flagging any list, dictionary or set finds exactly one, `add_flag`. The scan cannot see nested functions or lambdas, a mutable default of another type (a DataFrame, or an instance of a class), a default computed from changing state, or whether the function ever modifies its default; the two-call test sees only the calls it makes.

## What a function can change

When a function is called, each parameter name is bound to the argument object, exactly as an assignment would bind it. The tutorial calls this "call by value (where the value is always an object reference, not the value of the object)", and adds in a footnote that "call by object reference would be a better description" (Python Software Foundation, 2025b, §4.8); it is also called pass by assignment. Two consequences follow from [[python-data-types|Python Data Types]]. A function that **mutates** a mutable argument changes the caller's object, because there is only one object. A function that **rebinds** its parameter to a new object changes nothing for the caller.

```python
def append_reading(readings):
    readings.append(200)        # mutates: the caller's list changes

def replace_readings(readings):
    readings = [0, 0]           # rebinds the local name only
```

After `r = [202, 202]`, `append_reading(r)` leaves `r` as `[202, 202, 200]`, and `replace_readings(r)` leaves it unchanged.

The same holds for DataFrames, which are mutable. Under pandas 2.2.3, and again under pandas 3.1.1, a function that adds a column with `df["sbp_kpa"] = df["sbp"] / 7.50062` adds it to the caller's table; a function that filters with `df = df[df.age >= 60]` creates a new table and rebinds its local name, so the caller's table still has all 5,533 rows while the function's result has the 2,018 aged 60 and over. Both styles are legitimate, but a function should do one or the other deliberately and say so in its docstring. The safest default for analysis code is the second: take inputs, return outputs, and leave the arguments alone. Such a function can be called twice, in any order, without changing its answer, which is the property that makes notebook cells safe to re-run ([[python-and-jupyter|Programming with Python and Jupyter]]). How copy-on-write in pandas 3 changed which selections share data with the table they came from is set out in [[pandas|The pandas Package]].

**Checking what a call changed.** A copy taken before the call and compared after it shows whether the function touched its argument: `snapshot = frame.copy()`, then the call, then `frame.equals(snapshot)`. The script finds `False` after the column-adding function and `True` after the filtering one, with 5,533 rows still in the caller's table. The comparison covers only the object compared; a function that changes a global variable, a file, or another table it reaches by name passes it.

## Scope

A name used in a function is looked up in four scopes in turn, often abbreviated **LEGB**: the **local** scope of the function, the scopes of any **enclosing** functions, the module's **global** scope, and the **built-in** names such as `len` and `sum`. Which scope a name belongs to is decided when the function is compiled, not when the line runs. The language reference states the rule: "If a name is bound in a block, it is a local variable of that block, unless declared as nonlocal or global" (Python Software Foundation, 2025c, §4.2.1), and the block is the whole function body.

That is why this function fails:

```python
count = 0

def increment():
    count += 1
```

`count += 1` assigns to `count`, so `count` is local to `increment` throughout its body, including at the moment the right-hand side reads it, before any local value exists. Under Python 3.13.5 the call raises `UnboundLocalError: cannot access local variable 'count' where it is not associated with a value`. A local variable's scope is not "from its first assignment onward", a description sometimes given; it is the entire function, and reading it before assignment is an error rather than a fallback to the global.

The declaration `global count` inside the function makes the name refer to the module's variable, and after one call `count` is 1. In an enclosing function, `nonlocal n` does the same for the enclosing function's variable, which allows a counter that remembers its state between calls (the script's counter returns 1, 2, 3). Both are occasionally useful, but a function that changes global state has effects that cannot be seen from its arguments and return value, and the explicit alternative, passing values in and returning them, is easier to test.

**Example (a global read at call time).** The `UnboundLocalError` is loud. Its quiet counterpart is a function that reads a global without assigning it, and so uses whatever value the global holds when the function is called. With `CUTOFF = 130` in a notebook, `n_high(sbp)`, which returns `sum(v >= CUTOFF for v in values)`, counts 1,900 of the 5,247 adults; after a later cell sets `CUTOFF = 140`, the same call, unchanged, returns 1,113. A check exists in the standard library: `inspect.getclosurevars(f).globals` lists the globals a function refers to, with their current values (Python Software Foundation, 2025e). Under Python 3.13.5 it returns `{'CUTOFF': 140}` for a version of `n_high` written as a `for` loop, but `{}` for the version above, because the name is read inside the generator expression, which Python compiles as a separate code object that the check does not inspect (the script finds `CUTOFF` in that inner object). The thorough fix is the one the check was standing in for: make the cutoff a parameter.

### Closures

A function defined inside another can use the enclosing function's variables, and keeps access to them after the enclosing function has returned. Such a function is a **closure**. A standardizer for systolic pressure, built from the mean (126.36) and standard deviation (20.13) of the 5,247 NHANES adults with a reading:

```python
def make_standardizer(mean, sd):
    def z(x):
        return (x - mean) / sd
    return z

z_sbp = make_standardizer(126.36, 20.13)
z_sbp(140)       # 0.678
z_sbp(120)       # -0.316
```

The script builds `z_sbp` from the unrounded mean and standard deviation and prints its values to three places. The returned function carries the two values with it (they are visible in `z_sbp.__closure__`). The values it returns are z-scores, which [[standard-scores-chebyshevs-inequality-and-grouped-data|Standard Scores, Chebyshev's Inequality and Grouped Data]] defines and checks against the empirical rule on NHANES measurements. This is the pattern behind fitted transformations in scikit-learn, whose `StandardScaler` stores the training mean and standard deviation and applies them to new data; a closure is the same idea without a class. The two differ in one detail: `StandardScaler` uses the standard deviation with divisor $n$, "equivalent to numpy.std(x, ddof=0)" (scikit-learn developers, 2025), while 20.13 above has divisor $n - 1$ (Worked problem 2 measures the difference).

Closures capture **variables, not values**. A closure looks a variable up when it is called, so closures created in a loop all see the loop variable's final value:

```python
cutoffs = [120, 130, 140]
tests = [lambda x: x >= c for c in cutoffs]
[t(125) for t in tests]          # [False, False, False]
```

All three functions compare against 140, the last value of `c`. Binding the value at definition time, with a default argument, gives the intended tests: `lambda x, c=c: x >= c` returns `[True, False, False]` for 125. This late binding is the deliberate counterpart of the early-evaluated defaults above, and the two together explain most surprises with functions created in loops.

**Checking the cutoff tests.** Applied to the 5,247 adults, the late-bound tests flag 1,113 people at each of the three cutoffs, where the intended tests flag 3,038, 1,900 and 1,113. Two checks on the counts catch it. For tests of the form `x >= c`, the count can stay the same from one cutoff to the next only if nobody lies between the two cutoffs, and 1,925 adults have a mean of at least 120 and below 140 mm Hg; and the count at 130 can be compared with the 1,900 that [[python-data-types|Python Data Types]] computes in one line. A test on single values catches it only at values between the cutoffs: at 125 and 135 the two versions disagree, but at 110 both give `[False, False, False]` and at 150 both give `[True, True, True]`, so a test written with those two values passes the faulty code. On the data, the two versions disagree for exactly those 1,925 adults and agree for the other 3,322.

## Functions as values

A function is an object like any other. It can be bound to another name, stored in a list, passed as an argument and returned, as `make_standardizer` returns `z`. Much of the data science libraries' interface is built on passing functions:

```python
def summarize(values, how):
    return round(how(values), 2)

summarize(vals, min)                               # 72.67
summarize(vals, max)                               # 238.0
summarize(vals, lambda v: sum(v) / len(v))         # 126.36
```

Here `vals` holds the 5,247 adults' mean systolic pressures. The argument is the function itself, `min`, not a call to it, `min(...)`. A **lambda** is an expression that creates a small unnamed function, limited to a single expression; it suits a key or a short transformation and little else. Python's `sorted` takes a `key` function that computes the value to sort by. With the mean systolic pressure of each smoking group in a dictionary, `{'current': 125.84, 'former': 130.17, 'never': 125.02}`, the call `sorted(by_group, key=by_group.get)` orders the groups by their means, `['never', 'current', 'former']`, and `key=lambda g: (len(g), g)` sorts by name length and then alphabetically. pandas takes functions in the same way in `groupby(...).agg`, `apply`, `assign` and `pipe`, as [[pandas|The pandas Package]] and [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]] show; scikit-learn takes scoring and distance functions.

**Example (what a library passes to the function changes between versions).** A function passed to a library receives whatever that version of the library gives it. Under pandas 2.2.3, `adults.loc[:, ["sex", "sbp", "dbp"]].groupby("sex").apply(lambda t: t.mean())` hands each group's table to the lambda with the grouping column `sex` still in it, so the result has three columns, `sex`, `sbp` and `dbp`; with `include_groups=False` it has two, with the same means. pandas 2.2.3 issues a `DeprecationWarning` that the grouping columns "will be excluded" in a future version, and the pandas 3.0.0 release notes list as removed the option of including them ("Other Removals"; pandas development team, 2026). Under pandas 3.1.1 the same line returned two columns, `sbp` and `dbp`, with no warning. Under 2.2.3 the warning is the only sign, and it is easy to miss. Python's default filters show a `DeprecationWarning` only when the code that triggers it is in `__main__` (Python Software Foundation, 2025d, "Default Warning Filter"). In the script's test under pandas 2.2.3, an `apply` call of the same form, on a three-row table, printed the warning when run as a top-level line and printed nothing when it sat in a function imported from a module, the place where reusable analysis code is meant to live. The documentation advises testing with these warnings visible: a test runner such as unittest's shows them, and a plain run can pass `-W default` (or `-W error`, to stop at the first one) (2025d, "Updating Code For New Versions of Dependencies"); with `-W error::DeprecationWarning`, the imported call stopped with an error. Under pandas 3.1.1 the three runs printed no warning and returned only `x`. A check on the result's shape also catches this case: asserting that the columns are `['sbp', 'dbp']` fails under the 2.2.3 default and passes under 3.1.1. Neither check sees a change that keeps the warning silent and the shape the same; for that case the version itself has to be fixed, by the pinned environments that [[python-packages-for-data-science|Python Packages and Environments]] explains.

## Type hints

Parameters and return values can carry **annotations**, and PEP 484, adopted in Python 3.5, standardized their use as **type hints** describing the intended types (van Rossum, Lehtosalo and Langa, 2014):

```python
def double(x: int) -> int:
    """Return twice x."""
    return x * 2
```

Python stores the annotations, `double.__annotations__` is `{'x': int, 'return': int}`, but does not check them. `double("ab")` returns `"abab"` without complaint. PEP 484 is explicit that apart from storing them in the `__annotations__` attribute, "no type checking happens at runtime"; it assumes a separate checker run before the code. A static checker such as mypy, or an editor, reads the annotations and reports calls that do not match before the code runs. Hints document intent (that a function expects a DataFrame and returns a Series, say). No static checker was run on the script, so how many of this page's failures one would report was not measured here.

**Checking types at run time.** A function that must reject bad input checks it itself. With `if not isinstance(x, int): raise TypeError(...)`, `double_checked("ab")` raises `TypeError: expected int, got str`. The check inherits Python's own type relations: `True` is an instance of `int` ([[python-data-types|Python Data Types]] explains why a Boolean is an integer), so `double_checked(True)` returns 2 without complaint.

## Functions in analysis code

The rules above suggest a few habits that make analysis code easier to trust. Write a function as soon as the same computation appears twice, and give it the rule that varies as a parameter, as `drop_zero` above, rather than copying the code with a change. Prefer functions that take their inputs as arguments, the cutoff included, and return new results to functions that modify their arguments or read and write global variables. Use `None` for mutable defaults. Put the assumptions in the docstring. Give each function at least one call whose answer was worked out by hand, as an assertion. And move functions that a notebook relies on into a module, where they can be imported, reused and tested. Pimentel, Murta, Braganholo and Freire (2019) recommend this after studying 1,159,166 unique notebooks from GitHub (1,423,676 before duplicates were removed): of the 1,005,689 with valid Python syntax, 53.94% define functions, but only 10.30% import a module from their own repository, and 1.54% import a known testing module or one whose name contains "test" or "mock" (§IV-C, §IV-D). In their words, "most users do not extract code into modules. This hinders the reuse and test of the notebooks" (§V). A function moved into a module needs its warnings made visible when it is run outside a test runner, since under Python's default filters a module hides the `DeprecationWarning` that the same line at the top level of a script shows.

## Worked problems

The problems extend three of the article's functions on the NHANES files; the script's review block checks each number.

**Problem 1 (what `drop_zero` changes across the survey).** Person 93808 shows that dropping zeros changes a diastolic mean. Apply `mean_reading` to all 8,704 people in the blood pressure file and count how many results change, and how.

*Solution.* A result can change only for a person with at least one recorded zero, and the change takes one of two forms. If every present reading is zero, `drop_zero=True` leaves no readings, and the function returns NaN where it returned 0.0. If some readings are positive, removing the zeros removes terms that were pulling the mean down: with $z$ zeros among $k$ readings whose positive values sum to $S$, the mean rises from $S/k$ to $S/(k - z)$, which is larger whenever $S > 0$ and $z \ge 1$. Of the 8,704 people, 6,714 have at least one diastolic reading and 194 have at least one zero. For 82 of the 194 all present readings are zero, so their mean becomes missing. For the other 112 the mean rises, by a median of 18.83 mm Hg and at most 58.67 (readings of 0, 0 and 88, whose mean rises from 29.33 to 88.0). The parameter therefore matters for 194 of 6,714 people, about 2.9%. Its effect on a group mean depends on whether the 82 people become missing or stay at zero, which is the decision [[introduction-to-data-wrangling|Introduction to Data Wrangling]] makes explicit. The docstring of `mean_reading` should say which rule it applies. The counts are themselves a check: a run that reports 6,714 people with a reading and 82 who become missing can be compared with the next run, and a change in either says that something upstream changed: the file, the rule or the code that applies it.

**Problem 2 (the closure against `StandardScaler`).** The closure `z_sbp` uses the standard deviation with divisor $n - 1$; scikit-learn's `StandardScaler` uses divisor $n$. Does the choice change $z(140)$?

*Solution.* With $S = \sum_i (x_i - \bar{x})^2$, the two standard deviations are $s_1 = \sqrt{S/(n-1)}$ and $s_0 = \sqrt{S/n}$, so $s_1 / s_0 = \sqrt{n/(n-1)}$ whatever the data. For $n = 5{,}247$ this ratio is 1.0000953. Every standardized value under divisor $n$ is larger by exactly that factor: $z_0(140) = 0.6778$ against $z_1(140) = 0.6777$ to four places, and both are 0.678 to three. The script fits `StandardScaler` (scikit-learn 1.6.1) to the same 5,247 readings and confirms that its `scale_` is $s_0 = 20.12474$ and its $z(140)$ is $z_0$. The difference is a factor of about $1 + 1/(2n)$, negligible for a sample of thousands. For a sample of 10 it is $\sqrt{10/9} \approx 1.054$, a 5% change in every standardized value, so code that reimplements a fitted scaler must use the same divisor as the library it is compared with. [[measures-of-center-and-spread|Measures of Center and Spread]] defines the sample variance with divisor $n - 1$ and works it by hand on eleven NHANES pressures. [[descriptive-statistics|Summarizing Data with pandas]] compares the default divisors of pandas and NumPy on the same readings. The divisors of other libraries' fitted transformations were not checked here.

**Problem 3 (three ways to bind the cutoff).** Show directly that the three late-bound tests share one variable, and give three corrections.

*Solution.* Each closure keeps a reference to a *cell*, a small object that holds the current value of a variable of the enclosing scope. In `[lambda x: x >= c for c in cutoffs]` the comprehension has a single variable `c`, kept separate from the surrounding code and rebound on each pass, so the three lambdas hold the same cell. The script checks that their `__closure__` attributes point to one cell object, whose content after the loop is 140. The value is looked up when a test is called, by which time the loop has finished. Three corrections each create a separate binding at definition time:

- a default argument, `lambda x, c=c: x >= c`, evaluated once when each lambda is created (the "defaults are evaluated once" rule of the mutable-default section, used here on purpose);
- `functools.partial(lambda c, x: x >= c, c)`, which stores the current value of `c` in the partial object;
- a factory, `def make_test(c): return lambda x: x >= c`, called once per cutoff, so each call has its own scope and its own cell. The script confirms three distinct cells.

All three return `[True, False, False]` for 125. The factory is the closure pattern of `make_standardizer` again, which is why that function worked: each call created new variables `mean` and `sd`.

## A check sees a silent failure only where the failure shows

Each behavior on this page gives an answer rather than an error: a default that remembers earlier calls, a column added to the caller's table, a global read at call time, three cutoff tests that are one test, a misspelt option, a type hint that is not enforced at run time, a grouping column that pandas 2.2.3 passes and pandas 3.1.1 does not. Each but one was caught by looking at something the wrong answer does not change: a second call compared with a hand-computed result, a copy of the table taken before the call, the counts at three cutoffs set beside the 1,925 adults between them, the names a helper accepts, the type of an argument, the columns a result should have. The check for globals missed the page's own `n_high`, which reads `CUTOFF` inside a generator expression, and saw the read only in the loop version. Every check has a blind spot, and the script found four: point tests at 110 and 150 pass the late-bound code, `getclosurevars` misses a global read inside a generator expression, `isinstance` accepts `True` as an integer, and reading a run's warnings misses one raised in an imported module. A check is worth what it compares, and on which inputs.

[[python-packages-for-data-science|Python Packages and Environments]] turns from code that analysts write to the libraries they install, and shows how a script records the versions it ran with. [[pandas|The pandas Package]] gives pandas' own rules for when a selection shares data with its table, under pandas 2.2 and 3.1. [[data-science-lifecycle|The Data Science Lifecycle]] follows the same idea through a whole project, where a misread zero passed the checks that shared the faulty file reader and was caught by a row count from the data's codebook.

## References

- Goodger, D., and van Rossum, G. (2001). *PEP 257: Docstring Conventions*. Python Software Foundation. https://peps.python.org/pep-0257/
- Hastings, L., Galindo Salgado, P., Corchero, M., and Vander Weele, E. N. (2018). *PEP 570: Python Positional-Only Parameters*. Python Software Foundation. https://peps.python.org/pep-0570/
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Blood Pressure (BPX_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPX_J.htm
- pandas development team (2026). *What's new in 3.0.0 (January 21, 2026)*. pandas documentation. https://pandas.pydata.org/docs/whatsnew/v3.0.0.html
- Pimentel, J. F., Murta, L., Braganholo, V., and Freire, J. (2019). A large-scale study about quality and reproducibility of Jupyter notebooks. In *Proceedings of the 16th International Conference on Mining Software Repositories (MSR 2019)* (pp. 507–517). IEEE. https://doi.org/10.1109/MSR.2019.00077. Authors' copy.
- Python Software Foundation (2025a). *The Python Language Reference*, section 6.3.4, "Calls". https://docs.python.org/3.13/reference/expressions.html#calls. Python 3.13 version.
- Python Software Foundation (2025b). *The Python Tutorial*, section 4, "More Control Flow Tools" (4.8 Defining Functions; 4.9.1 Default Argument Values). https://docs.python.org/3.13/tutorial/controlflow.html. Python 3.13 version.
- Python Software Foundation (2025c). *The Python Language Reference*, section 4.2, "Naming and binding". https://docs.python.org/3.13/reference/executionmodel.html. Python 3.13 version.
- Python Software Foundation (2025d). *warnings: Warning control*. Python 3 documentation. https://docs.python.org/3.13/library/warnings.html. Python 3.13 version.
- Python Software Foundation (2025e). *inspect: Inspect live objects* (entry "getclosurevars"). Python 3 documentation. https://docs.python.org/3.13/library/inspect.html. Python 3.13 version.
- scikit-learn developers (2025). *sklearn.preprocessing.StandardScaler*. scikit-learn documentation. https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html
- Talin (2006). *PEP 3102: Keyword-Only Arguments*. Python Software Foundation. https://peps.python.org/pep-3102/
- van Rossum, G., Lehtosalo, J., and Langa, Ł. (2014). *PEP 484: Type Hints*. Python Software Foundation. https://peps.python.org/pep-0484/
