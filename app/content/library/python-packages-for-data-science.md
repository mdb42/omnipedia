---
title: Python Packages and Environments
summary: How Python finds, loads, installs and versions the libraries that analysis depends on, and checks for the ways this goes wrong without an error, with what each check misses. Modules, packages and distributions; what import does, with a module upgraded mid-session and a local statistics.py that replaces the standard library; pip, virtual environments and conda, and a package name that installs but is not the one meant; PEP 440 specifiers and pinning; one script under pandas 2.2.3, 2.3.3 and 3.1.1, where a chained assignment changes a table under the first two but not the third; and a map of the core packages.
tags: data science, Python, packages, pip, conda, virtual environments, dependencies, versions, reproducibility, NumPy, pandas, scikit-learn
parent: python-for-data-science
---

`import` returns the module cached in `sys.modules` or loads the first match on `sys.path`, whose first entry is the script's folder: a local `statistics.py` replaces the standard library, and a package upgraded mid-session keeps running at its old version, without an error. Version ranges do not fix behavior: `~=2.2` admits pandas 2.2 and 2.3 but not 3.x, and the chained assignment `df["sbp"][df["age"] > 60] = 0` changes the table under pandas 2.2.3 and 2.3.3 but not 3.1.1. The site's script checks module file paths, versions against installed metadata, the bare `pip` against the running interpreter (with no environment activated, it belonged to another Python installation), and results against hand-computed ones. Warnings turned into errors under 2.x stopped at two of the three lines 3.1.1 changes, not at the new string type. Limits: one machine; four lines of pandas in three versions; each check sees only what it compares (a version guard flags an upgrade that changed nothing here); a frozen version list records packages, not data.

The same two lines of pandas,

```python
df = pd.DataFrame({"sbp": [202.0, 121.0, 101.0], "age": [66, 18, 75]})
df["sbp"][df["age"] > 60] = 0.0
```

set the systolic pressures of the two people over 60 to zero under pandas 2.2.3, printing two warnings, and change nothing under pandas 3.1.1, printing a different warning. Both runs used Python 3.13.5 on the same computer; only the installed version of one library differed. An analysis that relies on the first behavior gives a different answer, without an error, when someone reruns it after an upgrade, and nothing in the analysis file says which version it was written for.

An analysis in Python runs on libraries that are not part of Python: NumPy, pandas, matplotlib, SciPy, scikit-learn and many more, each released on its own schedule and each depending on others. Which version of each one a script gets is decided by rules outside the script: which files are on the search path, what the running process has already loaded, which installer put what into which **environment** (the interpreter together with the libraries installed for it), and what a version requirement admits. Those rules choose without reporting the choice, so the result of an analysis depends on a set of decisions that the analysis file does not show.

This page assumes the kernel and hidden state of [[python-and-jupyter|Programming with Python and Jupyter]], which describes the notebook side of the same problem, and the names and objects of [[python-functions|Python Functions]]. It is the home of the import mechanism, installation with pip and conda, virtual environments, version specifiers and pinning in this collection. It follows the Python 3.13 documentation (the import system, §5 of the language reference), PEP 440 and the pip user guide. Its numbers come from `tools/experiments/data-science/python-packages-for-data-science.py`, run on 23 November 2026 and again on 26 December 2026 under Python 3.13.5 in the system installation (pandas 2.2.3, NumPy 2.2.5) and in fresh virtual environments with pandas 2.3.3 (NumPy 2.2.5) and pandas 3.1.1 (NumPy 2.5.4). The four-row pandas results of 23 November reproduced on 26 December; the checks on them (warnings as errors, the hand-computed result, the version guard), the other checks the sections below describe and the import count under pandas 2.3.3 were first run on 26 December.

## Modules, packages and distributions

A **module** is a file of Python code, `statistics.py` for instance, whose functions and variables become available when it is imported. A **package** is a directory of modules with an `__init__.py` file, which may contain further packages: `matplotlib` is a package and `matplotlib.pyplot` a module inside it. Python ships with a large **standard library** of modules (`math`, `statistics`, `json`, `sqlite3`, `csv`), and everything else is installed separately. What is installed is a **distribution**, the versioned archive that pip downloads and installs (Python Packaging Authority, 2026); its name can differ from the package it provides, as the distribution `scikit-learn` provides the package `sklearn`.

The difference matters whenever a name is copied from code into an installer. The installed metadata records which distribution provides each import name: in the system installation, `importlib.metadata.packages_distributions()["sklearn"]` is `["scikit-learn"]`, and the script asserts it. That check answers which installed distribution a name came from. It cannot say whether that distribution is the project the code's author meant, a question the section on pip returns to.

## What import does

```python
import numpy as np
from pandas import read_csv
```

The first statement makes the module `numpy` available under the name `np`; the second binds only the name `read_csv`. Either way the whole module is loaded: the `from` form first finds the module, "loading and initializing it if necessary", and then binds the names listed (Python Software Foundation, 2025e). `from ... import` changes which names are bound, not how much is loaded. The aliases `np`, `pd` and `plt` are conventions rather than rules, but conventions strong enough that other names make code harder to read. `from module import *` binds every public name of a module, which is the names in its `__all__` list or, without one, every name not beginning with an underscore (Python Software Foundation, 2025e). In analysis code it hides where names come from and silently replaces any name already bound with the same spelling.

Importing proceeds in steps that explain several common errors (Python Software Foundation, 2025a, §5.3):

1. Python looks the name up in `sys.modules`, the cache of modules already imported in this process. "The first place checked during import search is sys.modules" (§5.3.1); if the name is there, import binds it and stops. A second `import numpy` in the same session returns the same module object (the script checks that `sys.modules["numpy"] is np`).
2. Otherwise Python searches the directories in `sys.path` in order, and loads and executes the first matching module or package it finds, which runs all of its top-level code.

Importing pandas is not small. In a fresh interpreter, `import pandas` loaded 543 further modules under pandas 2.2.3, 554 under 2.3.3 and 565 under 3.1.1; under 2.2.3 and 3.1.1, 295 and 294 of them were modules of pandas itself and 99 and 100 of NumPy, which pandas imports for its own use. The script asserts the three counts for those versions. How long the import takes was not measured here.

### A package upgraded during a session

The module cache, `sys.modules`, is where a running session parts from the disk. Installing a new version replaces the files, but a process that has already imported the package keeps the module objects it built from the old files, and every later `import` returns them. A notebook kernel is such a process, so an upgrade installed while a notebook is open changes nothing in it, and no message says so.

The script reproduces this with a small distribution of its own, `demo_pkg`, written to a temporary folder at version 1.0, imported, and then rewritten on disk at version 2.0, both its files and its metadata, as an upgrade by pip replaces them. After the rewrite, the module reports `__version__` 1.0 while `importlib.metadata.version("demo_pkg")`, which reads the installed metadata, reports 2.0. That comparison is the check: for a package that sets `__version__`, as pandas and NumPy do, a mismatch between the module's own version and the installed one is a sign that the session is running code that is no longer on disk, or code from another copy than the one the metadata describes. The script runs it on pandas and NumPy, which agree in all three environments.

The usual repair has its own trap. `importlib.reload(demo_pkg)` reruns the package's `__init__.py`, and its `__version__` becomes 2.0, but its submodule `demo_pkg.core` still holds the 1.0 code: the rerun `__init__.py` imports `core`, finds it in `sys.modules`, and keeps it. The language reference describes reload as reusing the same module object and rerunning that module's code (§5.3.1), and the submodule is a module of its own. The version check is blind here too, since it reads only the package's `__version__`, which now agrees with the metadata. Restarting the kernel, which empties the cache, is the repair that leaves no old module behind.

### A local file that replaces a library

The order of `sys.path` matters because the first match wins. Its first entry is "the directory that contains the input script, if there is one. Otherwise, the first entry is the current directory, which is the case when executing the interactive shell, a -c command, or -m module" (Python Software Foundation, 2025b). The standard library and installed packages come later. A file in the working folder with the same name as a library therefore replaces the library. The script demonstrates this in a temporary folder containing a file `statistics.py` that defines its own `mean`. There,

```bash
python -c "import statistics; print(statistics.mean([1, 2, 3]))"
```

prints `local statistics.py, not the standard library` instead of 2. Run in isolated mode, `python -I -c ...`, which does not put the script's directory or the current directory on the path (Python Software Foundation, 2025d), the same command prints 2. The option `-P`, added in Python 3.11, leaves out that one entry and nothing else.

The check is to ask the module where it came from. `statistics.__file__` in that folder names the local file, outside the standard library's directory (`sysconfig.get_paths()["stdlib"]`); with `-P` or `-I` it names a file inside it. The script asserts all three cases. The check needs to know where the module should have come from, which is easy for the standard library and harder for an installed package, and it runs only where someone thinks to write it.

The usual victims are scripts named after what they are about: `random.py`, `statistics.py`, `numpy.py`, `pandas.py`. A script named `pandas.py` that begins with `import pandas` imports itself (Worked problem 3). The consequence reached this collection directly. The articles' scripts live in one folder, and the script for the NumPy article could not be called `numpy.py`, because any script in that folder that imports NumPy, directly or through pandas, would have found it first; it is called `numpy-package.py`, and the pandas and matplotlib scripts are named the same way. A name with a hyphen cannot be written in an `import` statement (`importlib.import_module` can still load it; the script checks both), so no other script's `import numpy` can pick it up.

## Installing packages

### pip and the Package Index

**pip** installs distributions from the **Python Package Index** (PyPI), the public repository of Python packages, and resolves their **dependencies**: installing pandas also installs the packages pandas declares it needs. Those declarations are part of the installed metadata and can be read with `importlib.metadata.requires("pandas")`. For pandas 2.2.3 they are NumPy (at least 1.26.0 on Python 3.12 and later), python-dateutil, pytz and tzdata; for pandas 3.1.1 they are NumPy 2.0.2 or later (2.3.3 or later on Python 3.14), python-dateutil and, on Windows and Emscripten only, tzdata. pytz is gone, and the minimum NumPy has moved to the 2.x series. The script asserts both lists. A distribution may be published as a **wheel**, a built archive whose files "only need to be moved to the correct location on the target system, to be installed" (Python Packaging Authority, 2026). NumPy 2.5.4 was installed from the prebuilt wheel PyPI publishes for CPython 3.13 on 64-bit Windows (`numpy-2.5.4-cp313-cp313-win_amd64.whl`, listed on PyPI on 26 December 2026), so nothing was built from source: the installed copy carries a `DELVEWHEEL` record naming that wheel file, written when the release wheel was repaired on the project's build machine, and pip's cache held no locally built wheel. The script prints the wheel tag and asserts the `DELVEWHEEL` record.

The pip documentation writes its commands as `python -m pip install pandas` rather than `pip install pandas`, explaining that this form "executes pip using the Python interpreter you specified as python" (Python Packaging Authority, 2025). It installs into that interpreter's environment, whereas a bare `pip` command is whichever one the shell finds first, which on a machine with several Pythons may belong to a different installation from the one the notebook kernel runs. The mismatch produces the confusing case of a package that installs successfully and then raises `ModuleNotFoundError` on import. In a notebook, IPython's `%pip` magic runs "the pip package manager within the current kernel" (IPython development team, 2026); a kernel that had already imported the package before the install still runs the old version, because import returns the module already in `sys.modules`.

`python -m pip` runs the running interpreter's pip by construction, so the check is on the bare command. `shutil.which("pip")` finds the `pip` the shell would run, and its `--version` line names the folder it was loaded from and its Python version. In all three environments of the 26 December runs, with no environment activated, the bare `pip` belonged to another Python installation, outside `sys.prefix` and reporting Python 3.11, while the script ran under Python 3.13.5; a `pip install` typed in that shell would have gone there. The script prints this finding and asserts nothing about it, since on a correctly set up machine the bare `pip` belongs to the running interpreter. Inside the two virtual environments, `python -m pip --version` shows pip loaded from inside `sys.prefix`. The system installation that runs this collection's scripts has no pip module at all: there `python -m pip` stops with "No module named pip", a loud failure. The check depends on the shell's search path at the moment it runs, and it says nothing about what pip installs.

An installer accepts any name that exists on the index, so a name that installs cleanly is not evidence that it is the package the code needs. The question arises with code drafted by an AI model. Spracklen et al. (2025) asked 16 code-generating models (three GPT models and 13 open models, the open ones chosen from the EvalPlus leaderboard of 20 January 2024) to answer coding prompts built from Stack Overflow questions and from the descriptions of popular PyPI and npm packages (§4.1, §4.2). They collected package names from `pip install` lines in the answers and by asking each model which packages its code or the task needed, and compared them with the list of names on PyPI on 10 January 2024 (§4.3). For Python, 15.8% of the recommended package names were not on PyPI, on average over the models (§5.1). A missing name fails at install; the authors' concern is that anyone can register one, after which it installs without error. They also note that the name in an `import` statement names a module, not a distribution, so a name cannot be read off the code with certainty (§4.3), the `sklearn` and `scikit-learn` case above. The study measured models ranked in January 2024, with names checked against PyPI's list of 10 January 2024, and it did not report analysis code separately. That a name which installs is no evidence that it is the intended project, whether the name came from a model or a forum answer, is this site's reading.

### Virtual environments

Installing every project's packages into one Python installation fails as soon as two projects need different versions of the same package. A **virtual environment** is a directory with its own `site-packages` folder, linked to a base Python installation. The standard library's `venv` module "supports creating lightweight 'virtual environments', each with their own independent set of Python packages installed in their site directories" (Python Software Foundation, 2025c):

```bash
python -m venv .venv                 # create
.venv\Scripts\activate               # activate (Windows); source .venv/bin/activate elsewhere
python -m pip install pandas==3.1.1  # installs into .venv only
```

Inside an environment `sys.prefix` differs from `sys.base_prefix`, which is how the script reports whether it is running in one. PEP 668 lets a Python installation mark itself as "externally managed", for example by an operating system's package manager, in which case tools such as pip "should neither install nor remove packages into the interpreter's global context, by default, and should instead guide the end user towards using a virtual environment" (Thomas et al., 2021, Abstract). The intent is the practice this section describes, one environment per project.

### conda

**conda** takes a different approach. Its documentation describes it as providing "package, dependency, and environment management for any language" (conda contributors, 2026a), so an environment can hold libraries that are not Python packages. conda installs from channels, locations where packages are stored; from conda 26.9 a conda-pypi channel also lets it install "supported pure Python wheels" from PyPI (conda contributors, 2026c). conda and pip can be mixed in one environment, but conda does not track what pip changes: "Once pip has been used, conda will be unaware of the changes", and the documentation advises installing as many packages as possible with conda first, then pip, and recreating the environment rather than running conda after pip (conda contributors, 2026b).

## Versions and pinning

Packages number their releases by the scheme of PEP 440, usually as major.minor.micro, and declare and accept ranges of versions with **specifiers** (Coghlan and Stufft, 2013). How the common specifiers match five released versions of pandas, as the script computes and asserts with the `packaging` library that pip itself uses:

| Specifier | 2.2.2 | 2.2.3 | 2.3.1 | 3.0.0 | 3.1.1 |
|---|---|---|---|---|---|
| `==2.2.3` | | yes | | | |
| `==2.2.*` | yes | yes | | | |
| `~=2.2` | yes | yes | yes | | |
| `>=2.2,<3` | yes | yes | yes | | |
| `>=2.2` | yes | yes | yes | yes | yes |

The **compatible release** operator `~=2.2` means "2.2 or later within the 2 series"; PEP 440 gives `~= 2.2` as equivalent to `>= 2.2, == 2.*` (Coghlan and Stufft, 2013, "Compatible release"). The number of components matters: `~=2.2.0` admits only the 2.2 series (Worked problem 1). The operator encodes the assumption, common but not guaranteed, that a change in the first number is the only kind that breaks code. pandas 3.0 is such a change: its release notes say that it "removed a lot of functionality that was deprecated in previous releases" and recommend to "first upgrade to pandas 2.3 and to ensure your code is working without warnings, before upgrading to pandas 3.0" (pandas development team, 2026).

**Pinning** records the exact version of every installed package, including dependencies of dependencies, usually in a `requirements.txt` file written by `python -m pip freeze > requirements.txt` and restored with `python -m pip install -r requirements.txt`. The pip documentation describes a frozen requirements file as one that "contains a pinned version of everything that was installed", for the purpose of repeatable installs (Python Packaging Authority, 2025). Pimentel et al. (2019, §IV-G) tried to run the 863,878 Python notebooks from GitHub that had an unambiguous execution order. Of those executions, 29.23% failed with `ImportError` or `ModuleNotFoundError`, errors the authors relate to missing dependencies, and `ImportError` alone was the most common exception. They recommend declaring dependencies in requirements files with "the versions of all packages" pinned, then testing them in a clean environment (§V).

This site pins more lightly. On 23 November 2026, and again on 26 December 2026, the production `requirements.txt` pinned eleven packages with `==` and an exact version (the script counts and asserts them): the packages the deployed site imports directly and, for the search encoder's runtime (onnxruntime), that package's own dependencies. The dependencies of the other packages, Flask's for example, are left for pip to resolve at install time, so a fresh install can receive versions that no one tested. How often that happens was not measured here. A separate `requirements-dev.txt` adds pinned tools used only for local work, such as matplotlib for the figures, and is never installed on the server.

A frozen file records the Python packages and nothing else: not the interpreter build, not compiled libraries that conda would manage, and not the data. Pinning the data, recording exactly which input files an analysis read, is the other half, which [[data-engineering|Data Engineering]] covers with the cryptographic hashes this site's scripts check before using any public file.

## One script under three versions of pandas

The script was run with no changes in the system installation and in virtual environments. The virtual environment of the first run held these versions; on 23 November 2026 a fresh one confirmed NumPy, pandas and matplotlib (SciPy and seaborn not rechecked):

| Package | System Python 3.13.5 | Virtual environment, Python 3.13.5 |
|---|---|---|
| NumPy | 2.2.5 | 2.5.4 |
| pandas | 2.2.3 | 3.1.1 |
| matplotlib | 3.10.1 | 3.11.2 |
| SciPy | 1.15.2 | 1.18.1 (not rechecked) |
| scikit-learn | 1.6.1 | not installed |
| seaborn | not installed | 0.13.2 (not rechecked) |

The reruns of 26 December 2026 used fresh environments holding only pandas and NumPy, pandas 2.3.3 with NumPy 2.2.5 and pandas 3.1.1 with NumPy 2.5.4. On that date PyPI listed pandas 3.1.2 as its newest release, which was not run here. The pandas part of the script prints, in all three versions:

| Code | pandas 2.2.3 and 2.3.3 | pandas 3.1.1 |
|---|---|---|
| `pd.Series(["a", "b"]).dtype` | `object`, no warning | `str`, no warning |
| `sub = df["sbp"]; sub.iloc[0] = 0` | changes `df` (`SettingWithCopyWarning`) | leaves `df` unchanged, no warning |
| `df["sbp"][df["age"] > 60] = 0` | changes `df` (`FutureWarning`, `SettingWithCopyWarning`) | leaves `df` unchanged (`ChainedAssignmentError` warning) |
| `df.loc[df["age"] > 60, "sbp"] = 0` | changes `df`, no warning | changes `df`, no warning |

The first row is pandas 3's new default string type and the next two are its copy-on-write rules; [[pandas|The pandas Package]] explains both. The release notes give the rule behind the third row: once "every single indexing step now behaves as a copy", chained assignment "will stop working" (pandas development team, 2026). The last row is the form that works in all three versions, and it is what both kinds of warning recommend. Three lines of the four give a different result under pandas 3.1.1, and only one of them warns there.

Three checks were run on these lines, and each sees something the others do not.

- **Warnings turned into errors.** With `warnings.simplefilter("error")`, the chained assignment raises `FutureWarning` under pandas 2.2.3 and 2.3.3, and `sub.iloc[0] = 0` raises `SettingWithCopyWarning`, so a script run this way under 2.x stops at two of the three lines that 3.1.1 changes. It does not stop at the string type, which changes with no warning in any of the three versions. The release notes promise no more: upgrading to 2.3 gives "deprecation warnings for a subset of those changes" (pandas development team, 2026). Under 3.1.1 the same setting catches the chained assignment, as `ChainedAssignmentError`, but not `sub.iloc[0] = 0`, which by then changes nothing and says nothing.
- **A result compared with a hand-computed one.** The two people over 60 should have pressures of zero and the 18-year-old 121, so the table should read 0, 121, 0. Asserting that catches the chained assignment under 3.1.1, whatever warnings are on. It sees only the values someone computed by hand, here three.
- **A version guard.** Comparing `importlib.metadata.version("pandas")` and the NumPy version with the versions the code was written for (2.2.3 and 2.2.5) at the top of a script reports a mismatch before any line runs; the script's guard, run after the four lines, reports both mismatches in the 3.1.1 environment and the pandas one in the 2.3.3 environment. It flags 2.3.3, which behaved identically, as readily as 3.1.1, which did not; and it sees only the packages it lists.

What the table shows for pinning is that the version belongs with the result. This collection's articles state the versions their scripts ran with whenever a number depends on them, and a warning is information: pandas 2.2 announced the change in behavior with a `FutureWarning` on exactly the line that later changed. Whether the warnings of 2.3.3 catch every changed line in this collection's other scripts was not tested; on these four lines they caught two of three.

## The core packages

Harris et al. (2020, "Scientific Python ecosystem" and Fig. 2) describe the scientific Python ecosystem as layers: NumPy, SciPy and matplotlib, "together with an advanced interactive environment such as IPython or Jupyter", form the foundation; widely used technique-specific libraries, scikit-learn among them, build on it; and many domain-specific projects build on those. The packages a data scientist meets first, and where this collection uses them:

**NumPy** (`import numpy as np`) provides the n-dimensional array, fixed-width numerical types, fast element-wise arithmetic, linear algebra and random number generation. pandas, matplotlib, SciPy and scikit-learn each declare NumPy as a requirement (the script reads their metadata in the system installation and asserts it). [[numpy|The NumPy Package]].

**pandas** (`import pandas as pd`) provides labeled tables (`DataFrame`) and columns (`Series`), with reading and writing of files and databases, alignment by label, missing-value handling, grouping, reshaping and joins. [[pandas|The pandas Package]] introduces it, and the Data Wrangling articles use it throughout, from [[introduction-to-data-wrangling|Introduction to Data Wrangling]] to [[enriching-data|Enriching Data]]; [[sql-queries-in-python|Queries in Python]] connects it to SQL databases.

**matplotlib** (`import matplotlib.pyplot as plt`) draws figures, from quick plots to publication graphics, and saves them as PNG, SVG or PDF. Every figure on this site is drawn with it. [[matplotlib|The matplotlib Package]].

**seaborn** (`import seaborn as sns`) is a declarative statistical plotting library built on matplotlib, which takes a DataFrame and column names and computes summaries such as density estimates and confidence intervals as it draws. [[data-visualization-tools|Tools for Visualizing Data]] compares it with matplotlib, plotly and others.

**SciPy** (`import scipy`) collects scientific algorithms: optimization, integration, interpolation, signal processing, sparse matrices and, in `scipy.stats`, probability distributions and statistical tests.

**statsmodels** (`import statsmodels.api as sm`) fits statistical models with an emphasis on inference: regression tables with standard errors, confidence intervals and tests, generalized linear models and time series models. The regression articles, from [[simple-linear-regression|Simple Linear Regression]] to [[logistic-regression|Logistic Regression]], develop the standard errors and tests such tables report.

**scikit-learn** (`import sklearn`) implements machine learning with a uniform interface: every model has `fit` and `predict`, every transformation `fit` and `transform`, and pipelines, cross-validation and model selection are built from those parts. The model evaluation and machine learning articles, such as [[cross-validation|Cross-Validation]] and [[random-forests|Random Forests]], use it.

The division between the last two is one of emphasis, not of capability. statsmodels is usually the choice when the question is about a coefficient and its uncertainty, scikit-learn when it is about predictions on new data, and the two often fit the same model: least squares and logistic regression are in both.

## Terms used on this page

- **Module**: a file of Python code that can be imported. **Package**: a directory of modules with an `__init__.py`.
- **Distribution**: the versioned archive pip installs; its name may differ from the import name (`scikit-learn` provides `sklearn`).
- **Environment**: an interpreter together with the libraries installed for it. **Virtual environment**: a directory with its own `site-packages`, linked to a base installation.
- **`sys.modules`**: the process's cache of imported modules. **`sys.path`**: the ordered list of places import searches.
- **Wheel**: a built distribution that installs by copying files.
- **Specifier**: a version requirement such as `~=2.2`. **Pinning**: recording the exact version of every installed package.

## Worked problems

The problems extend the article's three practical questions: what a requirement admits, what it guarantees, and how a file name can break an import. The script's review block checks each result, and the pandas results were observed in the environments named in the section on the three versions.

**Problem 1 (three spellings of "compatible").** Which released pandas versions among 2.2.2, 2.2.3, 2.3.1, 2.3.3, 3.0.0 and 3.1.1 do `~=2.2`, `~=2.2.0` and `~=2.2.3` admit?

*Solution.* PEP 440 defines `~= V.N` by dropping the last component of the version given and requiring a prefix match on what remains, together with `>= V.N` (Coghlan and Stufft, 2013). So `~=2.2` is `>= 2.2, == 2.*`, which admits 2.2.2, 2.2.3, 2.3.1 and 2.3.3 and excludes 3.0.0 and 3.1.1. `~=2.2.0` drops the last component of 2.2.0 and becomes `>= 2.2.0, == 2.2.*`: only 2.2.2 and 2.2.3. `~=2.2.3` is `>= 2.2.3, == 2.2.*`: only 2.2.3 here, and any later 2.2 bug-fix release if one appeared. The script confirms the three lists and that `~=2.2` agrees with `>= 2.2, == 2.*` on these and three older versions. The extra `.0` changes the meaning from "any 2.x from 2.2" to "any 2.2.x". A requirements file that means to accept bug fixes but not new features should use the three-component form.

**Problem 2 (does a range pin the opening example's result?).** The two lines of the opening example zero the two pressures under pandas 2.2.3 and change nothing under 3.1.1. Which of `==2.2.3`, `~=2.2` and `>=2.2` guarantee the 2.2.3 result?

*Solution.* `==2.2.3` admits one version, so it guarantees the result observed with that version. `>=2.2` admits both 2.2.3 and 3.1.1, which give different results, so it guarantees nothing about these lines. `~=2.2` excludes 3.x and admits the 2.2 and 2.3 series. To see what that range allows, the script was run under pandas 2.3.3 (with NumPy 2.2.5), the last 2.3 release on PyPI on 23 November 2026 and still on 26 December 2026. On both dates it behaved exactly like 2.2.3 on all four lines of the table, with the same `FutureWarning` and `SettingWithCopyWarning` on the chained assignment. That is consistent with the pandas 3.0 release notes, which describe copy-on-write as the default only from 3.0 and recommend 2.3 as the version in which to see the warnings first (pandas development team, 2026). It is an observation of two versions, not a proof for every release that `~=2.2` admits. A range constrains behavior only as far as the library's own compatibility promises go, which is why the frozen file of exact versions is the reproducible record and the range is a statement of intent.

**Problem 3 (a script named `pandas.py`).** A script named `pandas.py` that begins with `import pandas` imports itself. What exactly happens when it is run?

*Solution.* Running `python pandas.py` executes the file as the module `__main__`. Its first line, `import pandas`, looks for `pandas` in `sys.modules`, does not find it (the running file is registered as `__main__`, not as `pandas`), and searches `sys.path`, whose first entry is the script's own directory. There it finds `pandas.py` and executes it a second time, now as the module `pandas`. During that second execution `import pandas` finds the half-built module in `sys.modules` and returns it, so the recursion stops. The script's test file prints its name and `hasattr(pandas, "DataFrame")`, and the output has four lines: `running pandas` and `False` from the import, then `running __main__` and `False` from the original run. Both runs see the local file as `pandas`, and neither sees a `DataFrame`. The later error, typically `AttributeError: module 'pandas' has no attribute 'DataFrame'`, appears far from its cause, the file name. Printing `pandas.__file__`, as the test file does, names the cause at once. Renaming the file fixes it, and so does the hyphenated naming this collection's scripts use.

## Asking the process what it loaded

The failures on this page come from rules that choose without reporting the choice: the first match on the search path, the module already in the cache, whichever pip the shell finds, every version a range admits, and an installer that accepts any name on the index. None raises an error, and the code reads the same whichever way the choice went. The checks that caught them asked what was actually chosen and compared the answer with something recorded apart from it: the module's file against the standard library's folder, its version against the installed metadata, the bare `pip` against the interpreter running the script, the installed versions against the ones the code was written for, and a result against one computed by hand. Each check saw only what it compared. The version guard flagged an upgrade that changed nothing on these four lines, the metadata check passed a half-reloaded package, warnings missed a new string type, and no check on this page can say whether an installed distribution is the project the code's author meant. A frozen list of exact versions lets an environment's Python packages be installed again; the checks let the run that uses the environment see what it got.

[[numpy|The NumPy Package]] begins the tour of the libraries with the array the others are built on, and shows when a selection shares memory with its source. [[pandas|The pandas Package]] gives the copy-on-write rules behind the table's middle rows. [[data-engineering|Data Engineering]] pins the data as this page pins the code, by checking every downloaded file against a recorded hash.

## References

- Coghlan, A., and Stufft, D. (2013). *PEP 440: Version Identification and Dependency Specification*. Python Software Foundation. https://peps.python.org/pep-0440/
- conda contributors (2026a). *Conda Documentation* (home page). conda 26.11.1 documentation. https://docs.conda.io/projects/conda/en/stable/ (accessed 26 December 2026).
- conda contributors (2026b). *Managing environments*, "Using pip in an environment". conda 26.11.1 documentation. https://docs.conda.io/projects/conda/en/stable/user-guide/tasks/manage-environments.html (accessed 26 December 2026).
- conda contributors (2026c). *Installing packages from PyPI with conda*. conda 26.11.1 documentation. https://docs.conda.io/projects/conda/en/stable/user-guide/tasks/install-packages-from-pypi.html (accessed 26 December 2026).
- Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., Virtanen, P., Cournapeau, D., ... and Oliphant, T. E. (2020). Array programming with NumPy. *Nature*, 585(7825), 357–362. https://doi.org/10.1038/s41586-020-2649-2. Consulted in PubMed Central (PMC7759461).
- IPython development team (2026). *Built-in magic commands* (`%pip`). IPython 9.19.0 documentation. https://ipython.readthedocs.io/en/stable/interactive/magics.html (accessed 26 December 2026).
- pandas development team (2026). *What's new in 3.0.0 (January 21, 2026)*. pandas documentation. https://pandas.pydata.org/docs/whatsnew/v3.0.0.html. Consulted in the pandas 3.1.2 documentation, 26 December 2026.
- Pimentel, J. F., Murta, L., Braganholo, V., and Freire, J. (2019). A large-scale study about quality and reproducibility of Jupyter notebooks. In *Proceedings of the 16th International Conference on Mining Software Repositories (MSR 2019)* (pp. 507–517). IEEE. https://doi.org/10.1109/MSR.2019.00077. Authors' copy.
- Python Packaging Authority (2025). *User Guide*. pip documentation. https://pip.pypa.io/en/stable/user_guide/
- Python Packaging Authority (2026). *Glossary* ("Built Distribution", "Distribution Package"). Python Packaging User Guide. https://packaging.python.org/en/latest/glossary/ (accessed 26 December 2026).
- Python Software Foundation (2025a). *The Python Language Reference*, section 5, "The import system". https://docs.python.org/3.13/reference/import.html. Python 3.13 version, accessed 26 December 2026.
- Python Software Foundation (2025b). *The initialization of the sys.path module search path*. Python 3 documentation. https://docs.python.org/3.13/library/sys_path_init.html. Python 3.13 version, accessed 26 December 2026.
- Python Software Foundation (2025c). *venv: Creation of virtual environments*. Python 3 documentation. https://docs.python.org/3.13/library/venv.html. Python 3.13 version, accessed 26 December 2026.
- Python Software Foundation (2025d). *Command line and environment* (options "-I" and "-P"). Python 3 documentation. https://docs.python.org/3.13/using/cmdline.html. Python 3.13 version, accessed 26 December 2026.
- Python Software Foundation (2025e). *The import statement*. The Python Language Reference, section 7.11. https://docs.python.org/3.13/reference/simple_stmts.html. Python 3.13 version, accessed 26 December 2026.
- Spracklen, J., Wijewickrama, R., Sakib, A. H. M. N., Maiti, A., Viswanath, B., and Jadliwala, M. (2025). We have a package for you! A comprehensive analysis of package hallucinations by code generating LLMs. In *34th USENIX Security Symposium (USENIX Security 25)*. Consulted as arXiv:2406.10279v3 (2 March 2025).
- Thomas, G., Klose, M., Laíns, F., Stufft, D., Chung, T., Rivera, S., Hashman, E., and Gedam, P. (2021). *PEP 668: Marking Python base environments as "externally managed"*. Python Software Foundation. https://peps.python.org/pep-0668/
