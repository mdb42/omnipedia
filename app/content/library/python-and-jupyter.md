---
title: Programming with Python and Jupyter
summary: How Python runs analysis code, how a Jupyter notebook runs it differently, and the checks that catch the difference. Python's history from 1991, with behavior that changed between versions without an error; why a language with slow loops became the language of data science; compilation to bytecode, names bound to objects and strong dynamic typing; the kernel, cells and execution counts; hidden state, in three cells on 5,247 NHANES adults that print 16.85, 2.25 or 126.36 by order of execution; three checks run on them, with what each misses; and the evidence on notebook reproducibility from 863,878 GitHub notebooks.
tags: data science, Python, Jupyter, notebooks, IPython, bytecode, reproducibility, hidden state, NHANES
parent: python-for-data-science
---

CPython compiles a whole file or notebook cell to bytecode before running any of it, and binds names to objects typed dynamically but strongly. A Jupyter kernel keeps one namespace per session, so outputs depend on the order cells ran: for the 5,247 NHANES 2017 to 2018 adults with a systolic reading, three cells print a mean of 16.85 kPa in order, 2.25 with the conversion cell run twice and 126.36 out of order, without error. In a simulated kernel, rerunning the saved cells from a fresh start caught both faults and a deleted helper cell; an assertion that the mean lies between 90 and 180 mm Hg caught the two faults but neither the deleted cell nor a mistyped constant. Pimentel et al. (2019) reran 863,878 Python notebooks from GitHub repositories of 2013 to April 2018 in the order their execution counts record: 24.11% ran without errors and 4.03% reproduced their stored results. Limits: the kernel is simulated; a fresh rerun shows that outputs come from the code, not that the code is right; the rates describe GitHub before 2018.

Suppose an analysis notebook has three cells. The first selects the adults of the 2017 to 2018 National Health and Nutrition Examination Survey (NHANES) who have a systolic blood pressure reading, the second converts the readings from millimeters of mercury to kilopascals, and the third prints their mean:

```python
bp = adults.loc[:, ["age", "sbp"]].dropna()     # cell A
bp["sbp"] = bp["sbp"] / KPA                     # cell B: mm Hg to kPa (KPA = 7.50062)
result = round(bp["sbp"].mean(), 2)             # cell C
```

Run from top to bottom, the notebook reports 16.85 kPa for the 5,247 adults. Run cell B a second time, as happens when someone edits it and presses Shift-Enter, and cell C reports 2.25, because the readings have now been divided twice. Run cell C before cell B and it reports 126.36, the mean in mm Hg, under a heading that says kilopascals. None of these runs raises an error, and the saved notebook may show any of the three numbers next to code that looks correct.

The state of a running notebook, the variables its kernel holds, is the product of every cell executed so far, in the order they ran, including cells since edited or deleted. Little of that history shows in the document, and a notebook whose outputs depend on it has **hidden state**. Analysis code meets hidden state more than most code, because it is run a piece at a time against data held in memory, in an order a person chooses rather than one the file fixes. Hidden state never raises an error by itself; it is found only by a check that compares the stored outputs, or the values in memory, with something they do not share.

The page assumes no other page, and [[why-data-science|Why Data Science]] and [[data-science-lifecycle|The Data Science Lifecycle]] give the reasons the rest of the collection keeps returning to checks of this kind. It is the home of how CPython runs code (compilation to bytecode, names and objects), of the notebook's kernel and execution counts, of hidden state and the checks that find it, and of the evidence on how often public notebooks reproduce. It follows the Python 3 documentation (the glossary, the `dis` module and the What's New notes for 3.0 and 3.12), the Jupyter and nbformat documentation, and Pimentel et al. (2019, §III to §VI). Its numbers come from `tools/experiments/data-science/python-and-jupyter.py`, run with Python 3.13.5 and pandas 2.2.3 (one check also runs a Python 3.11.0 interpreter on the same machine).

## Python's history and its version breaks

Guido van Rossum created Python in the early 1990s at the Stichting Mathematisch Centrum (CWI) in the Netherlands, as a successor of a language called ABC (Python Software Foundation, 2025b). He released version 0.9.0 to the Usenet group alt.sources on 20 February 1991; version 1.0.0 followed on 26 January 1994 (van Rossum, 2009).

For anyone reading old analysis code, the event that matters most is Python 3.0, released on 3 December 2008, which its release notes call "the first ever *intentionally backwards incompatible* Python release" (Python Software Foundation, 2025c). Some of its changes stop old code with an error: `print` became a function, so a Python 2 `print x` is a syntax error. Others change the answer without one. Text strings became Unicode, with a separate `bytes` type for binary data, and dividing two integers with `/` began to return a floating-point result, with `//` kept for the truncating division (Python Software Foundation, 2025c). So `7 / 2` is `3.5` in Python 3 and was `3` in Python 2, and a Python 2 line such as `share = flagged / total` on two integer counts, run under Python 3, prints a different number and no warning. The script checks the Python 3 side (`7 / 2` gives 3.5 and `7 // 2` gives 3); no Python 2 interpreter was run. Support for Python 2.7 stopped on 1 January 2020, and its final release, 2.7.18, came out on 20 April 2020 (Peterson, 2008). Python 2 code was still common for years after 3.0: among the notebooks in GitHub repositories created from 2013 to April 2018 that Pimentel et al. (2019, §III.B) collected, Python 2.7 was the single most used version, in 36.00% of the Python notebooks, while Python 3 versions together accounted for 63.91%.

Minor versions of Python 3 change details too. From Python 3.12 the built-in `sum` "uses Neumaier summation to improve accuracy and commutativity when summing floats" (Python Software Foundation, 2023, "Other Language Changes"), so `sum([0.1] * 10)` prints 0.9999999999999999 under Python 3.11.0 and 1.0 under 3.13.5; this page's script runs both interpreters on the same machine and checks both outputs, and [[python-data-types|Python Data Types]] explains the arithmetic. Neither result is an error, and code tested under 3.11 gives a different sum under 3.13. The check that catches this kind of drift is a recorded and asserted version: this page's script stops unless it runs under Python 3.13, so a number this script prints cannot silently come from another interpreter. The check sees only the version it names; a change in a library the script imports needs its own pinned version, which [[python-packages-for-data-science|Python Packages and Environments]] takes up.

## Why data science uses a language with slow loops

Python was not designed for numerical work, and a loop written in plain Python is slow: each step finds the types of its operands at run time, as the bytecode section below shows, and creates a new object for each intermediate result. In the timed runs of [[numpy|The NumPy Package]], vectorized NumPy code was many times faster than the same computation written as a Python loop, both for standardizing blood pressure readings and for a sum of squares of a million numbers; that page gives the measured ranges, the runs and the machine. Memory, which does not depend on timing, points the same way: in that page's script, a Python list of 5,232 floating-point numbers occupies 172,728 bytes, counting the list and the number objects it points to, against 41,856 bytes (8 per number) in an array.

The language became the common language of data science in spite of this, and Harris et al. (2020) give the history that explains it from the array libraries' side. The Numeric package, written in C, "was developed in the mid-1990s"; a reimplementation called Numarray followed; and "in 2005 NumPy emerged as a ‘best of both worlds’ unification" of the two (Harris et al., 2020, opening section). They describe the result as an ecosystem in which "NumPy underpins almost every Python library that does scientific or numerical computation" (opening section), and Python itself as "an open-source, general-purpose interpreted programming language well suited to standard programming tasks such as cleaning data, interacting with web resources and parsing text" (section "Scientific Python ecosystem"). Where speed matters most, "it is easy to write low-level, hand-optimized code, usually in C or Fortran, to manipulate NumPy arrays" (section "Discussion"). On the site's reading of that history, the combination of a readable general-purpose language for the surrounding work and compiled libraries for the arithmetic is the pattern every later article in this collection follows: the analysis is written in Python and the arithmetic is done by NumPy, pandas, scikit-learn and the rest.

The trade-offs follow from the same split. Code that cannot be written as operations on whole arrays stays as slow as the loop above; libraries differ in their conventions; and a program's results depend on the versions of every package it imports, which can change an answer without an error, as [[python-packages-for-data-science|Python Packages and Environments]] shows.

## How Python runs code

### Compilation, then execution

Python is often called an interpreted language, and the Python glossary itself says so, adding that "the distinction can be blurry because of the presence of the bytecode compiler" (Python Software Foundation, 2025a, entry "interpreted"). The standard implementation, CPython, does not translate and run a file one line at a time. It first compiles the whole file (or the whole cell, in a notebook) into **bytecode**, "the internal representation of a Python program in the CPython interpreter" (Python Software Foundation, 2025a, entry "bytecode"), and then a loop in the interpreter executes the bytecode instructions. The difference shows whenever a syntax error comes late in a file:

```python
print("line 1 ran")
x = (1 +
```

Executing this source prints nothing. It fails with `SyntaxError: '(' was never closed`, reported on line 2, before line 1 has run, because the compiler rejected the whole text; the script runs it and checks this. Errors that depend on values, such as dividing by zero or using a name that does not exist, are found only when the line containing them executes. Syntax errors are found first, for the whole unit, and in a notebook the unit is the cell.

### Bytecode and run-time types

The bytecode is a short list of simple instructions. The function

```python
def avg(a, b):
    return (a + b) / 2
```

compiles in Python 3.13.5 to six instructions: `RESUME`, `LOAD_FAST_LOAD_FAST` (load both arguments), `BINARY_OP` (add), `LOAD_CONST` (the 2), `BINARY_OP` (divide) and `RETURN_VALUE`, as the standard library's `dis` module shows. The exact instructions are a detail of the interpreter. The `dis` documentation calls bytecode "an implementation detail of the CPython interpreter" and makes no guarantee that it "will not be added, removed, or changed between versions of Python" (Python Software Foundation, 2025d); it lists `LOAD_FAST_LOAD_FAST` as added in version 3.13, and Python 3.11.0 compiles the same function to seven instructions, with two separate `LOAD_FAST` loads.

Nothing in either listing says what kind of numbers `a` and `b` are. Each `BINARY_OP` finds the types of its operands when it runs and dispatches to the matching operation: integer addition, floating-point addition, or the concatenation of two lists. That run-time dispatch is what makes Python flexible, and, repeated for every element of a large dataset, it is the per-element cost that the NumPy timings above measure.

### Names, objects and dynamic typing

An assignment such as `predicted = 90` is often described as storing 90 "in" a variable. A model that explains more of Python's behavior is that a program contains **objects**, each with a type, a value and an identity, and **names** that are bound to objects. The assignment creates (or finds) an integer object with value 90 and binds the name `predicted` to it. A name has no type of its own: `predicted = "ninety"` later in the program binds the same name to a string object. That is what **dynamic typing** means. It does not mean that types are loose: `"120" + 1` raises `TypeError: can only concatenate str (not "int") to str`, because Python does not guess how to add a string and an integer. Python is dynamically but strongly typed.

Binding several names to one object is where the model matters, and where a silent failure starts. After

```python
a = [120, 135]
b = a
b.append(150)
```

the list that `a` names is `[120, 135, 150]`, because `b = a` bound a second name to the same list and `append` changed that list. Nothing warns that `a` changed. The check is to ask whether two names share an object: `a is b` is `True` here, as the script prints. The statement `b = b + [160]`, by contrast, builds a new list and rebinds `b` to it, leaving `a` as it was, and `a is b` becomes `False`. [[python-data-types|Python Data Types]] follows the consequences of shared objects through the errors they cause in analysis code, and [[python-functions|Python Functions]] shows that passing an argument to a function binds a name in the same way. In a notebook the same model explains hidden state: the kernel's namespace is a set of names bound to objects, and a cell that changes an object in place changes it for every later cell.

## Jupyter

### From IPython to Jupyter

Interactive computing in Python began with the read-eval-print loop of the standard interpreter: type a statement, see its result, keep the variables. Since late 2001, the IPython project "has provided tools to extend Python's interactive capabilities beyond those shipped by default with the language" (Pérez and Granger, 2007, section "IPython"). The Jupyter documentation calls IPython a precursor of Jupyter that remains "the default Python kernel bundled with JupyterLab and Jupyter Notebook", and says that the name Jupyter "comes from the three programming languages the project originally supported", "Julia (ju), Python (pyt) and R (r)" (Project Jupyter, 2025). Kluyver et al. (2016) present Jupyter notebooks as "a document format for publishing code, results and explanations in a form that is both readable and executable". On the site's reading, that pairing is also where notebooks go wrong: the document a person reads and the computation a kernel ran are kept in one file and need not agree.

### Kernels, cells and execution counts

A notebook is two programs working together. The editor (JupyterLab, the classic Notebook interface, or an editor such as Visual Studio Code) shows the document. The **kernel** is a separate process, one per open notebook, that runs the code; the Jupyter documentation describes it as a read-eval-print loop that "holds the data and objects you create with your notebook code in a long-running program on your computer" (Project Jupyter, 2025). When a cell is run, the editor sends its text to the kernel, the kernel compiles and executes it in one shared namespace, and the outputs come back and are displayed under the cell.

Cells come in two kinds. **Code cells** contain code; each run is numbered by the kernel, and the number is shown as `In [7]:` beside the cell. **Markdown cells** contain formatted text, headings and, on most installations, mathematics. The file saved to disk, with the extension `.ipynb`, follows the nbformat 4 schema, a JSON schema: it records the cells, their outputs (text, tables, images) and, for each code cell, an `execution_count`, which "must be an integer or `null`" (nbformat, 2025), the number of the run that produced the stored output. The file therefore holds both the code and a record of one particular history of running it.

### Hidden state

Because the kernel keeps one namespace for the life of the session, the values a cell sees are the result of every cell executed before it, in the order they ran. Pimentel et al. (2019, §III.A, Fig. 2) distinguish three ways the namespace stops matching the document: a cell run again, a cell edited after it ran, and a cell removed after it ran. The opening notebook shows the re-run cell and a fourth, related fault, cells run out of document order. The script for this page simulates a kernel by executing the cell texts in one shared namespace, on the 5,247 NHANES adults with a systolic reading:

| Order of execution | What happened | Printed mean |
|---|---|---|
| A, B, C | top to bottom | 16.85 |
| A, B, B, C | cell B re-run after an edit | 2.25 |
| A, C, B | cell C run before cell B | 126.36 |

The removed cell is the one whose fault stays invisible longest. Suppose the conversion is written with a helper function, `to_kpa`, defined in a cell D that is later deleted because it looked unused. The notebook keeps working, since the function still exists in the kernel, and reports 16.85. Restart the kernel and run all cells from the top, and the conversion cell fails with `NameError: name 'to_kpa' is not defined`. The notebook as saved could never have produced its own output, although that output is correct.

## Checks that catch hidden state, and what each misses

Hidden state is caught only by comparing what the notebook claims with something its live kernel did not produce. The script applies the first two checks below to the four histories above (the three orders and the deleted cell) and the third to the three orders, in the same simulated kernel, and asserts each outcome.

**Restart and run all.** Start a fresh namespace and run every cell of the saved document in order, then compare the outputs with the stored ones. In the simulation this check caught all three faulty histories: the re-run and the reordering stored 2.25 and 126.36 where the fresh run gives 16.85, and the deleted cell turned a stored 16.85 into a `NameError`. The clean history matched. The restart is the part that matters. Running all cells again in the same kernel, without restarting, gives 16.85 in the deleted-cell history, because `to_kpa` is still defined there, and leaves the counts 5, 6, 7 with no sign of the fault but a gap at the start. Pimentel et al. (2019, §IV.F) suggest that re-running all cells without restarting the kernel is a possible cause of notebooks whose only gap is at the start.

What restart-and-run-all cannot see is a fault in the code itself. A wrong constant, a misread file or a filter that drops the wrong rows gives the same wrong number on every fresh run, and the check reports agreement. [[data-science-lifecycle|The Data Science Lifecycle]] shows a case of exactly this kind: a misread stored zero that admits 123 adults to a screening analysis on every run, which a count of rows against the publisher's codebook catches.

**An assertion inside the cell.** A check can also live in the notebook, so that it runs whenever the cell does. The site gave cell C the assertion that the mean lies between 90 and 180 mm Hg, converted to kPa (11.999 to 23.998), a range the site chose as plausible for the mean systolic pressure of a group of adults. The assertion stopped the re-run history (mean 2.25) and the reordered one (126.36) with an `AssertionError`, and passed the clean history. It passed the deleted-cell history too, because there the number in memory was right; only the restart finds that the document cannot produce it. Nor can a range see an error that stays inside the range: with the constant mistyped as 7.0 instead of 7.50062, the assertion passes and the cell prints 18.05. An assertion checks what its author thought to state, and nothing else.

**Cells that are safe to re-run.** A cell that writes its result to a new name, `sbp_kpa = bp["sbp"] / KPA`, with cell C reading `sbp_kpa`, does not change its input, so running it twice gives the same state as running it once. In the simulation the re-run history then printed 16.85, and running C before B in a fresh kernel raised `NameError: name 'sbp_kpa' is not defined` instead of printing a mean in the wrong unit. The rewrite removes one fault and turns another from a wrong number into an error. It does not help if an earlier session left `sbp_kpa` defined with an old value; the restart is still needed for that.

The execution counts give a fourth, weaker check that needs no rerun: in document order, a count lower than the one above it shows that cells ran out of order, and a missing number shows a run whose cell no longer carries that count. Worked problem 3 reads the counts of the four histories: they flag every faulty one, and tell the reordering from the other two, but not the re-run cell from the deleted one or whether either changed an output. A cell edited after it ran, and not run again, leaves no sign in the counts at all.

## What happens to notebooks in practice

Pimentel, Murta, Braganholo and Freire (2019) measured how often public notebooks reproduce. From GitHub repositories created between 1 January 2013 and 16 April 2018 they kept 1,159,166 unique notebooks from 264,023 repositories (§III.B). They tried to re-execute the 863,878 Python notebooks with an unambiguous execution order, following the order recorded in the execution counts, in conda environments built from each repository's declared dependencies or, where none were declared, from the whole Anaconda distribution (§III.A, §IV.G). Of the 863,878, 24.11% ran without errors and 4.03% produced the same results as the outputs stored in the file (§IV.G). Among notebooks with an unambiguous execution order, 36.36% had cells out of order and 76.90% had at least one gap in their execution counts (§IV.F). The authors count gaps as a sign that a notebook is susceptible to hidden state, not proof that it has any, since a re-run or removed cell that changes nothing leaves a gap too (§III.A). The most common failures were missing modules (`ImportError` and `ModuleNotFoundError`, 29.23% of executions), names used before definition (`NameError`, 14.53%), and missing data files (`FileNotFoundError` and `IOError`, 12.59% of the notebooks), which the authors attribute to absolute paths and to data left out of repositories (§IV.G).

The authors qualify their figures, and the qualifications limit what the rates show. They ran cells in execution-count order rather than top to bottom, and note that this design may itself cause some `NameError` failures and may explain part of the low 4.03% (§IV.G). They note that a notebook execution or installation could change system dependencies before the next, since executions were not isolated (§VI), and they write that their "bloated anaconda environments" probably explain why notebooks from repositories without declared dependencies failed on missing modules less often, 31.24% against 45.18% (§IV.G); on the site's reading, rebuilt environments can only approximate the originals. Some notebooks were never meant to be rerun: a keyword search, which they call "very susceptible to false positives and false negatives", flags 21.83% as exercises, and they presume that committed notebooks, the only ones studied, receive more attention than scratch notebooks (§VI). The study did not separate run-to-run variation, such as unseeded random numbers and timestamps, from faults in the recorded history, and its rates describe GitHub before April 2018, not notebooks now. The causes the authors name, "missing dependencies, the presence of hidden states and out-of-order executions, and data accessibility" (§IV.G), are the faults of the opening example; on the site's reading, none of them is a property of Python, and all are properties of how notebooks are kept.

## Practices that make a notebook reproducible

Pimentel et al. (2019, §V) close with eight practices. The list below keeps those that bear on analysis (their practices 3 to 8), and adds two of the site's own, drawn from the checks above and from the seeded scripts of this collection:

- **Re-run the notebook top to bottom before committing** (their practice 8), from a restarted kernel. It is the one check among these that tests whether the stored outputs come from the stored code, and it resets the execution counts to 1, 2, 3, so a reader of the file can see that the outputs came from one run in document order.
- **Declare dependencies in requirement files and "pin the versions of all packages"** (practice 4), then test them in a clean environment (practice 5), and put imports at the beginning of the notebook (practice 6). [[python-packages-for-data-science|Python Packages and Environments]] shows how.
- **Use relative paths** for the data in the repository (practice 7). A notebook that reads `C:\Users\me\Downloads\data.csv` runs on one computer. [[data-engineering|Data Engineering]] describes how this site's scripts download each public file and check it against a recorded SHA-256 hash, so that the data, not only the code, are pinned.
- **Move code into functions, classes and modules, and test them** (practice 3). A function defined in a notebook can be tested only by running the notebook; a function in a `.py` file can be imported by the notebook and by a test.
- **Make cells safe to re-run** (the site's). A cell that changes its input in place, like cell B, gives a different answer each time it runs; writing the result to a new name makes it give the same one.
- **Seed every random number generator** (the site's). A bootstrap or a train-test split without a seed gives different numbers on every run, which a rerun then reports as a difference that is not hidden state. [[numpy|The NumPy Package]] shows NumPy's seeded generators.

A notebook can also be run without the editor, with `jupyter nbconvert --to notebook --execute analysis.ipynb`; by default the kernel is named in the notebook's metadata, and an error stops the run and raises `CellExecutionError` (nbconvert, 2025). That makes restart-and-run-all something a scheduled job or a continuous-integration check can do.

## Notebooks, scripts and the editor

Notebooks are best at what the opening example described: exploring data a step at a time, with results, plots and notes beside the code that produced them. Scripts, plain `.py` files run from start to finish by `python analysis.py`, have no hidden state, because every run starts from an empty namespace, and they work naturally with version control, testing and scheduling. The two combine: exploration in a notebook, with settled code moved into modules and scripts, and editors that run parts of a script interactively against a kernel blur the line. Research groups also extend what a notebook can display: [[pysvelte|PySvelte]], an unsupported library that Anthropic published in December 2021, lets a researcher write an interactive visualization once as a web component and call it from a notebook like a Python function.

This site takes the script side for everything it publishes. Each article's numbers come from a script in `tools/experiments/data-science/`, run from a fresh interpreter, which downloads its data, checks them against recorded hashes, seeds its random numbers, prints the values the article quotes and asserts many of them. A reader can rerun the script and compare. The same discipline can be kept in a notebook, but a script makes the fresh start the default rather than a habit. A script that runs cleanly has passed only the restart check: it reproduces its own numbers, wrong ones included, and the asserts and counts against outside figures are what test them.

## Worked problems

The problems use the opening notebook and the function `avg`; the script checks every number in them.

**Problem 1 (one number behind three outputs).** Show that the three printed means, 16.85, 2.25 and 126.36, are all determined by one number, the mean of the 5,247 readings in mm Hg, and that no rounding accident could make two of the runs agree.

*Solution.* The mean is linear: for readings $x_1, \ldots, x_n$ and a constant $k$, $\frac{1}{n}\sum_i (x_i / k) = \frac{1}{k} \cdot \frac{1}{n}\sum_i x_i$, because dividing every term by $k$ divides the sum by $k$. So cell B, run once, divides the mean $m$ by $k = 7.50062$, and run twice divides it by $k^2$. The script computes $m$ exactly, as a fraction, from the stored readings: $m = 126.3598\ldots$, so $m/k = 16.8466\ldots$ and $m/k^2 = 2.2460\ldots$. Rounded half up to two places they are 126.36, 16.85 and 2.25, the three numbers the simulated kernel printed. None of the three exact values lies within 0.0001 of a half-way point at the second decimal, so floating-point error in the kernel's arithmetic, which is far smaller, cannot move any of them across a rounding boundary. The three outputs therefore differ only through the order of execution. The same argument covers any cell that rescales a column in place: each extra run divides the printed mean by the same factor $k$, so the possible outputs form a geometric sequence $m, m/k, m/k^2, \ldots$, and the term printed tells how many times the cell ran. It also shows why the range assertion of the checks section catches every extra run: one extra division takes the mean from 16.85 to 2.25, below the lower bound of 11.999.

**Problem 2 (bytecode is not part of the language).** The body says that `avg` compiles to six instructions. Is that a fact about Python or about one interpreter?

*Solution.* About one interpreter. The script compiles `avg` under the Python 3.13.5 it runs in (six instructions: `RESUME`, `LOAD_FAST_LOAD_FAST`, `BINARY_OP`, `LOAD_CONST`, `BINARY_OP`, `RETURN_VALUE`) and asks a Python 3.11.0 interpreter on the same machine to do the same. Python 3.11.0 gives seven: `RESUME`, `LOAD_FAST`, `LOAD_FAST`, `BINARY_OP`, `LOAD_CONST`, `BINARY_OP`, `RETURN_VALUE`. The `dis` documentation lists the combined load as added in version 3.13 and says bytecode is "an implementation detail of the CPython interpreter" (Python Software Foundation, 2025d). What is stable across the two versions is the argument of the bytecode section, not the instruction count: neither listing records the types of `a` and `b`, so both dispatch on types at run time.

**Problem 3 (reading the execution counts).** For each of the four histories in the hidden-state section, what execution counts does the saved notebook show, and which histories can a reader detect from the file alone?

*Solution.* A cell's stored count is the number of its last run. Following Pimentel et al. (2019, §III.A), two signs can be read from the counts in document order: a count lower than the one above it (cells run out of order), and a missing number (a "skip": a run whose cell is no longer shown with that count).

| History | Saved counts for A, B, C | Out of order | Missing counts |
|---|---|---|---|
| A, B, C | 1, 2, 3 | no | none |
| A, B, B, C | 1, 3, 4 | no | 2 |
| A, C, B | 1, 3, 2 | yes | none |
| A, D, B, C, then D deleted | 1, 3, 4 | no | 2 |

The clean run shows neither sign, and each of the other three shows one, so every faulty history among these four is detectable. The counts single out the reordering, the only history out of order, but do not separate the other two: the re-run cell B and the deleted cell D leave identical counts, 1, 3, 4, although the first printed a wrong number and the second a right one. Nor do the counts rule a fault out. A cell edited after it ran, and not run again, keeps its old count and its old output, so the counts can read 1, 2, 3 over code that no longer produces them; the script edits cell B's constant after a clean run and the counts stay 1, 2, 3 with no sign, and Pimentel et al. (2019, §III.A) note that their count-based analysis does not consider this kind of hidden state. Running all cells again without a restart, in the kernel that still holds `to_kpa`, stores 5, 6, 7, in order, over an output the saved document cannot produce; only the gap at the start remains. The authors also note that their "unambiguous" order "does not guarantee that the notebook outputs represent a single execution" (§III.A). The counts show only that the stored outputs may not come from one top-to-bottom run. Only rerunning the notebook from a fresh kernel shows whether they do.

## A saved output records one history, not the code

A notebook stores two things that need not agree: the code in its cells and the outputs of one particular history of running them. In the simulated kernel, re-running, reordering and deleting cells printed 2.25, 126.36 and a correct 16.85 that the saved document could not reproduce, all without an error; outside the notebook, a change of Python version turned `sum([0.1] * 10)` from 0.9999999999999999 into 1.0, also without one. Restarting the kernel and rerunning the saved cells caught all three notebook faults, because a fresh namespace holds none of the old history. The range assertion caught the two that moved the mean out of its range and missed the deleted cell and a constant mistyped as 7.0. The execution counts flagged the re-run, reordered and deleted-cell histories but could not tell the re-run cell from the deleted one, and a cell edited after it ran, and not run again, left them no sign. None of these checks tests whether the code is right; a fresh run reproduces a wrong constant as faithfully as a right one. Of the 863,878 public notebooks Pimentel et al. reran in their execution-count order, 4.03% reproduced their stored results, and the causes the authors name include hidden state and out-of-order execution beside missing dependencies and inaccessible data.

[[python-data-types|Python Data Types]] turns to the values the code computes with, where integers that wrap, floating-point comparisons and missing values give wrong answers without an error. [[python-functions|Python Functions]] shows mutable defaults and arguments shared with the caller, the function-level form of an object changed in place. [[python-packages-for-data-science|Python Packages and Environments]] shows pinned environments and the same code giving different answers under two versions of a library.

## References

- Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., Virtanen, P., Cournapeau, D., ... and Oliphant, T. E. (2020). Array programming with NumPy. *Nature*, 585(7825), 357–362. https://doi.org/10.1038/s41586-020-2649-2. Consulted in PubMed Central (PMC7759461).
- Kluyver, T., Ragan-Kelley, B., Pérez, F., Granger, B., Bussonnier, M., Frederic, J., ... and Jupyter Development Team (2016). Jupyter Notebooks: a publishing format for reproducible computational workflows. In F. Loizides and B. Schmidt (Eds.), *Positioning and Power in Academic Publishing: Players, Agents and Agendas* (pp. 87–90). IOS Press. https://doi.org/10.3233/978-1-61499-649-1-87 Abstract only.
- nbconvert (2025). *Executing notebooks*. nbconvert documentation (latest). https://nbconvert.readthedocs.io/en/latest/execute_api.html (Accessed 26 December 2026.)
- nbformat (2025). *The Notebook file format*. Project Jupyter. https://nbformat.readthedocs.io/en/latest/format_description.html
- Pérez, F., and Granger, B. E. (2007). IPython: A system for interactive scientific computing. *Computing in Science & Engineering*, 9(3), 21–29. https://doi.org/10.1109/MCSE.2007.53
- Peterson, B. (2008). *PEP 373: Python 2.7 Release Schedule*. Python Software Foundation. https://peps.python.org/pep-0373/
- Pimentel, J. F., Murta, L., Braganholo, V., and Freire, J. (2019). A large-scale study about quality and reproducibility of Jupyter notebooks. In *Proceedings of the 16th International Conference on Mining Software Repositories (MSR 2019)* (pp. 507–517). IEEE. https://doi.org/10.1109/MSR.2019.00077 Authors' copy; section numbers follow it.
- Project Jupyter (2025). *What is Jupyter?* Jupyter documentation. https://docs.jupyter.org/en/latest/what_is_jupyter.html
- Python Software Foundation (2023). *What's New In Python 3.12*. Python 3 documentation. https://docs.python.org/3/whatsnew/3.12.html
- Python Software Foundation (2025a). *Glossary* (entries "bytecode" and "interpreted"). Python 3 documentation. https://docs.python.org/3/glossary.html (3.15.3 edition, accessed 26 December 2026.)
- Python Software Foundation (2025b). *History and License*. Python 3 documentation. https://docs.python.org/3/license.html
- Python Software Foundation (2025c). *What's New In Python 3.0*. Python 3 documentation. https://docs.python.org/3/whatsnew/3.0.html
- Python Software Foundation (2025d). *dis: Disassembler for Python bytecode*. Python 3 documentation. https://docs.python.org/3/library/dis.html (3.15.3 edition, accessed 26 December 2026.)
- van Rossum, G. (2009). A brief timeline of Python. *The History of Python* (blog), 20 January 2009. https://python-history.blogspot.com/2009/01/brief-timeline-of-python.html
