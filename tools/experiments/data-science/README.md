# Data Science experiments

Scripts behind the numbers in the library's Data Science collection (`app/content/library/`, the
the collections that grew out of it, Databases among them). One script per article, named after it; each prints its
results, asserts every number the article shows, and writes its results to `data/<article>.json`.
Local only; `tools/` is not deployed.

## Interpreter

Run these scripts with the **system Python** (3.13 at the review pass of November 2026, with
NumPy 2.2.5, pandas 2.2.3, SciPy 1.15.2, scikit-learn 1.6.1 and matplotlib 3.10.1). The repository's
`.venv` has no pandas, and its older scikit-learn (1.5.2) changes at least one rounded value
(the random-forests table). Where an article names newer library versions (pandas 3.1.1, NumPy
2.5.x, SciPy 1.18.1), it says which results were checked under them; those runs used scratch
environments built for the review, not this repository's.

`data-visualization-tools.py` has sections that need seaborn and plotly, which the system Python lacks: there they
print "skipped", and they assert only under the versions pinned in `requirements-data-visualization-tools.txt`
(install them into a scratch venv).

## Data

Shared loaders (those that download public files keep them in the system temporary directory):

- `dsdata.py`: shared datasets such as the diabetes study (Efron et al., 2004, via scikit-learn) and Anscombe's quartet.
- `exploredata.py`: the table of 5,533 examined adults joined from ten NHANES files (Data Exploration).
- `psdata.py`: survey design variables and weights (Probability and Statistics in Practice).
- `sqldata.py`: the SQLite database of eleven NHANES 2017–2018 tables used by the Databases collection.

NHANES transport files are read through the Applied Statistics helper `statdata.read_xpt()`, which
restores exact zeros that `pandas.read_sas` returns as numbers near 5e-79.

## Conventions

Seeded simulations report the median and interquartile range of 30 runs unless an article states
otherwise. Values shown on a page are rounded half up from exact or unrounded results; sums of
floats in decision paths use `math.fsum`. Each script ends with a block headed
`== Review pass (Nov 2026)` that asserts the numbers added in the review-and-reference pass.

Rerunning a script may rewrite its data JSON with differences in the last floating-point digit;
such changes carry no information and need not be committed.
