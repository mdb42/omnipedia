# Data Science part 4, Data Exploration, under the revised guide (2026-12-27)

The fourth part of the Data Science collection's wording pass. Pages: `data-exploration` (the part's page),
`visualizing-one-feature`, `visualizing-multiple-features`, `data-visualization-best-practices`,
`data-visualization-tools`, `exploratory-data-analysis` and `detecting-outliers`.

## Framing

The collection's thread (owner, 2026-12-26) is checking work across many steps. In exploration the silent failure is a
display or summary that hides what is there. Each page now says what a display hides, has its script compute and
assert the hidden thing, and names the second look that shows it and what that look can still hide. Examples:
- a box plot over Old Faithful's two clusters;
- a correlation of 0.035 over a curve that a quadratic explains to 13.7%;
- hexagonal-bin counts that run from 21 to 112 adults with the cell size;
- a red and green pair that falls from 119.8 to 7.3 in lightness under simulated deuteranopia;
- two slipped decimals that hold each other's z-scores below 3;
- a log histogram whose computed bin edge dropped 357 filled-in cadmium values.

Exploration's findings are treated as leads: the cadmium difference between smokers and never smokers is reported with
the number of looks behind it, the direction the survey's documentation already states, and what a confirmation would
need.

## A figure that hid values

The univariate grid on Performing Exploratory Data Analysis drew its log panels with bins from
`np.logspace(log10(min), log10(max), 40)`. In floating point, $10^{\log_{10} 0.07}$ is 0.07000000000000002, just above
the stored minimum, so the cadmium panel left out all 357 values filled in below the detection limit (its bars totalled
4,907 of 5,264), and the lead panel left out its maximum. The writer found it by comparing bar totals with the column's
count. The figure script now pins the end edges to the data and asserts every panel's total, and the age panel draws one
bar per year (40 equal bins over 63 integer ages drew a comb). The page tells the case in a few sentences.

## Method

As in parts 1 to 3: one writer per page under a shared brief, an independent reviewer (fact diff against the live
page, scripts rerun from a separate checkout, sources checked, figures rendered), a fix round by the writer and a
re-check by the same reviewer; the part's page was written last from the final articles. Scripts ran under the system
Python 3.13.5 (NumPy 2.2.5, pandas 2.2.3, SciPy 1.15.2, scikit-learn 1.6.1, matplotlib 3.10.1). Each script gained
appended blocks asserting every number its page gives; earlier output lines and the committed JSON are unchanged.
seaborn and plotly are not in the system Python: their sections of `data-visualization-tools.py` run in a scratch
environment pinned in `tools/experiments/data-science/requirements-data-visualization-tools.txt` (seaborn 0.13.2, plotly
7.3.0) and print "skipped" elsewhere.

## Corrections to the old pages

Among them:
- **Detecting Outliers.**
  - The 8 mm Hg diastolic mean is not "far below any other": the next two are 12 and 27, both also from zero readings.
  - The Mahalanobis distance and the isolation forest do not depend on scaling; only the local outlier factor does.
  - scikit-learn 1.6.1's `MinCovDet` returns the plain covariance of the kept points, without the consistency factor.
    The page gives both counts: 207 from scikit-learn, 178 with the factor.
- **Visualizing Data with Multiple Features.**
  - A correlation of 0.04 called "as close to zero as any pair" ranks 16th of 66.
  - "The same in all six panels" was false.
  - Transparency reduces the draw-order bias but does not remove it.
- **Best Practices for Visualizing Data.** "No palette of eight keeps every pair distinct" was false: Okabe and Ito's
  palette keeps every pair at least 17.03 apart.
- **Tools for Visualizing Data.**
  - matplotlib's 3D plots can be rotated.
  - plotly's pandas backend is not a drop-in replacement.
  - A box plot of CRP has the same box but different whiskers depending on whether the log is applied before or
    after the statistic (32 against 422 points beyond).
- **Performing Exploratory Data Analysis.**
  - 35.0%, not 35.1%, of systolic means are whole even numbers.
  - Only 8 of the 21 diastolic means below 40 involve a zero reading.
- **Visualizing Data with One Feature.**
  - A bandwidth was misrounded (1.23, not 1.22).
  - Problem 1 no longer credits Schilling et al. with the generalization, which they call equivalent to Robertson and
    Fryer's conditions.
  - The CRP "shoulder above 20 mg/L" is a thin stretch: 2 values strictly between 20 and 26 mg/L. It begins at the
    top of the assay's measurement range (0.15 to 20.0 mg/L, with higher specimens diluted 1:15), and its cause is
    reported as a lead.

Works the writers could not consult were removed or marked "Cited from"; their bibliography ids are aliased or recorded
as removed in `overrides.json`.

## For the owner

- **Works refused to automated fetches**, which could return if read:
  - Breunig et al. (2000), on the local outlier factor (ACM, 403);
  - Tukey (1980) (JSTOR browser check, Taylor & Francis 403);
  - the multiple-features classics: Chambers et al. 1983, Carr et al. 1987, Becker, Cleveland and Shyu 1996,
    Inselberg 1985, Wegman 1990 (DTIC and Auckland 403, datavis.ca 503);
  - Muntner et al.'s supplement, which names the blood pressure categories (PubMed Central bot check, Europe PMC 403).
    The best-practices page calls the names its own labels for the guideline's ranges. Types of Numerical Data cites
    Carey and Whelton (2018) for the same names.
- **The fourth reading column** remains open (part 3); these pages say "the first three readings".
- **Part pages.** The part's page keeps entries of 6 to 8 sentences, as the merged part 3 page does, where the guide's
  collection-page rule asks for one or two; and it states what the part leaves out as scope only. Both follow the
  part 3 precedent pending a decision for part pages.
- **Old open questions** survive in the writers' memos (heatmap seriation, automatic opacity, axis order for parallel
  coordinates, the CRP gap's cause) until a Discussion tab exists.

## Lesson

A figure's computed bin edges silently dropped the values the page was written about. Old caption and text described a
bar that the figure did not draw, and the earlier review passed it. That figure script now asserts that each histogram's
bars add up to its count; the same check belongs in any figure that bins data, and reviewers render figures rather than
read their captions (added to the brief).
