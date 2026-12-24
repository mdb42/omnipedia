# Machine Learning part 1, Supervised Learning, under the revised guide (2026-12-24)

The first part of the Machine Learning collection's wording pass (owner, 2026-12-24: the collection follows Databases;
the owner left the order of its parts to Claude). Pages: `supervised-learning` (the part's page),
`introduction-to-supervised-learning`, `k-nearest-neighbors` and `support-vector-machines`. `naive-bayes`, listed in
this part, belongs to the Information Retrieval collection and was not revised.

## Method

As for Databases: one writer per page under a brief built from the IR and Databases lessons, an independent reviewer
(fact diff against the live page, scripts rerun from a separate checkout, sources and library behaviour checked at
scikit-learn 1.6.1), a fix round by the writer, and a re-check by the same reviewer. The part's page was written last,
from the final articles. Scripts ran under the system Python 3.13 (NumPy 2.2.5, SciPy 1.15.2, scikit-learn 1.6.1);
all three reproduced their committed JSON before the pass (one value differed in its last floating-point digit).

## Order of the collection

The collection now reads Supervised Learning, Evaluating Model Performance, Decision Trees, Ensemble Techniques,
Artificial Neural Networks, Unsupervised Learning. The old order began with evaluation, whose articles use
classifiers the reader had not met. The collection page's sections, summary and one sentence were changed to match;
the page itself is rewritten at the end of the collection. Random Forests is to move after Bagging in the Ensembles
part.

## Errors fixed in the old pages

- All three articles named scikit-learn 1.5.2 as the version that ran and cited 1.9.1 documentation; the numbers come
  from 1.6.1, and library claims (the k-NN tie rule, GaussianNB's `var_smoothing`, SVC's defaults) were checked in the
  installed 1.6.1 code.
- Introduction: the input density and the regression function shared the symbol $f(x)$ (now $f_X(x)$); Problem 3 said
  more data does not improve the logistic line, when its own solution shows a gain of 0.0020; naive Bayes was placed
  in a collection it is not in.
- Support vector machines: at $C = 0.001$ the machine was said to predict benign for every mass (true of the training
  set only; one test mass is predicted malignant); ESL equation numbers corrected (4.48, 4.49 to 4.52); the Mercer
  citation overstated; the γ table's training set misidentified (seed 742, not the first of the 30).
- Two "independent check with a different sampler" ranges that no script prints were removed.
- Every page claimed that its script computes or checks every number; none did (see below).

## A correction withdrawn

The k-NN writer replaced the old sentence "raw nearest neighbors are, in effect, nearest neighbors by proline" with a
count of 0.427. The reviewer found the count was an artifact of `argmin` breaking ties: proline repeats values, so 44%
of wines have several equally near neighbors by proline. Counting ties, the raw nearest neighbor is one of the
proline-nearest for 0.607 of the wines and never more than 31 units farther (SD 315). The old reading was restored with
these numbers. The writer brief for later parts now asks for ties to be counted before comparing argmin or top-1
results.

## Scripts and tests

Each article's script gained an appended block (no earlier output line changed) that asserts every number the page
credits to it, about 260 checked values for k-NN, 100 for the introduction and 84 assert statements for SVMs. Paired
t-tests that the old pages lacked now run in the scripts, with Holm's correction within each family; the unit is the
training set, and every set is scored on one fixed test set, which the pages state. Docstrings that claimed "every
number is asserted" now say what is.

## Bibliography

Old scikit-learn documentation ids for KNeighborsClassifier and GaussianNB are aliased to the 1.6.1 entries
(`overrides.json`); Bottou et al. (1994) is new, marked "Cited from Cortes and Vapnik (1995)."; lock refreshed.

## Records

Ledger: four `guide-rewrite-1` rows. Briefs, memos, reviews and fact diffs are archived in the owner's private notes.
Untested causes and experiments the pages name are listed there for the experiment pass after the collection.
