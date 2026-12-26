# Machine Learning part 6, Unsupervised Learning, under the revised guide (2026-12-26)

The sixth and last part of the Machine Learning collection's wording pass, after Supervised Learning, Evaluating Model
Performance, Decision Trees, Ensembles and Artificial Neural Networks. Pages: `unsupervised-learning` (the part's
page), `introduction-to-unsupervised-learning`, `dbscan-outlier-detection`, `factor-analysis` and
`principal-component-analysis`. K-Means Clustering and Hierarchical Clustering are Information Retrieval pages, revised
in that collection's pass, and were not changed.

## Method

As in parts 1 to 5: one writer per page under the shared brief, an independent reviewer (fact diff against the live
page, scripts rerun from a separate checkout, sources and scikit-learn 1.6.1 checked), a fix round by the writer and a
re-check by the same reviewer. The part's page was written from the final articles. Lines added to the brief from
part 5: a theorem keeps its hypotheses beside it; a property of the data is computed on the data the page uses; round
once; and the memo records, for every downloaded document, its URL, the kind of site and whether an earlier attempt was
refused (reviewers check the record). Scripts ran under the system Python 3.13 and reproduced their committed output
before the pass; the appended blocks change no earlier output line.

## Tests

- Introduction to Unsupervised Learning: the writer first compared clusterings across the 50 bootstrap resamples with
  paired tests. The review showed that such a p-value measures Monte Carlo error, not evidence about wine: on the same
  scheme it went from 0.053 at 50 resamples to 0.001 at 400 while the counts moved toward an even split. The page now
  gives counts (higher, lower, tied), medians and the worst resample, and says why no test is reported. The old page's
  "even more stable" for the raw-data clustering is now the counts: higher median (0.982 against 0.945) and higher on
  28 of 50 resamples, but a worst resample of 0.381 against 0.828. The brief and the review instructions now exclude
  resamples and folds of one dataset from the paired-test rule.
- Factor Analysis: the likelihood ratio tests of one to four factors are read as a fixed sequence (stop at the first
  non-rejection), which keeps the familywise error at the nominal level without adjustment; the argument is marked as
  the site's. A Holm correction proposed in the first draft was replaced.

## Other errors fixed in the old pages

- Introduction: the raw-data clusters are exactly k-means on proline alone (ARI 1.000), now shown with their bands;
  the reason the five isolated wines look ordinary on the map was wrong for one of them and is now measured (4.9% to
  22.9% of each wine's squared distance lies in the map's plane, against a median of 59.9%); a WCSS drop misrounded (62
  for 61.5); "the 20-start excess grows with k" was false at six clusters; proline's units, given by neither the UCI
  page nor scikit-learn, were dropped.
- DBSCAN: the paper gives O(n^2) for one hierarchical method (Ejcluster), not for hierarchical methods of the time;
  the CLARANS speed-up keeps the paper's words with its conditions, and its own Table 1 gives 245 to 1,934 (the site's
  arithmetic); the rings result now reports the radius that fails as well; "a sixth" of the eruptions is 43 of 272;
  the k-distance plot's reading holds for k = MinPts - 1, and Ester et al.'s own pairing (MinPts = 4 with the
  4-distance) puts 10 eruptions left of the radius, 3 of them core points (now asserted).
- Factor Analysis: the Likelihood Ratio, Wald and Score Tests page proves the one-parameter case and states Wilks's
  theorem for several parameters, not the general result; "Chicago-area schools" had no source for both schools (R's
  documentation says a Chicago suburb, for the 145 children of Harman's matrix); Spearman's question and his
  light-and-weight result restated with his own scope and page; the two-factor fit has three residual correlations
  above 0.2, not two.
- Principal Component Analysis: the "three purposes" were misattributed to James et al.; "a z-score of 12 is flagged
  by every rule" narrowed to the rule computed; five near-duplicate measurements give a first eigenvalue of at least 5
  (derived, under correlation-matrix PCA and exact copies) rather than "make the first component"; the opening's
  closest-plane result credited to The Singular Value Decomposition in Statistics, which proves it; the 0.895 agreement
  of k-means on two component scores with the cultivars is now computed by the page's own script; scikit-learn
  statements cite 1.6.1, the version that ran; the name "Kaiser criterion", given by no source consulted, was dropped
  from this page and from Factor Analysis (the rule is described as keeping eigenvalues above 1).
- Part page: "unit", "Academics section" and site-plan wording removed; claims about neighbouring pages checked on
  them (Covariance Matrices and Quadratic Forms cites the spectral theorem and proves what follows from it).
- Machine Learning (collection page): its entry for this part said the stability check shows "a stable answer can
  still be the wrong one" and credited the singular value decomposition to Latent Semantic Indexing; corrected to the
  introduction's finding and to The Singular Value Decomposition in Statistics. The collection page is otherwise
  unchanged until its own rewrite.

## Sources not consulted

Publishers refused automated downloads of Schubert et al. (2017) (DBSCAN) and Rousseeuw (1987) (Introduction); no
other copy was used. Schubert's claims are unchanged from the November text, which its citation audit checked; the
silhouette's single-point convention is now cited from Batool and Hennig (2020). Kaiser (1958) is cited from its
abstract. Jolliffe and Cadima (2016) was read in PubMed Central, the publisher's deposit of the version of record,
after the publisher's site refused the download.

## Scripts and bibliography

Each article's script gained an appended block asserting every number the page credits to it. Bibliography: Horn
(1965), cited only for a removed open question and never consulted, is recorded as removed; the scikit-learn PCA entry
is cited at version 1.6.1 (the old id aliases to it); new entries for R documentation (Old Faithful, varimax,
Harman74.cor), Harman (1976), scikit-learn's FactorAnalysis at 1.6.1 and Batool and Hennig (2020) on the
Introduction. Lock refreshed.

## Records

Ledger: five `guide-rewrite-1` rows. Briefs, memos, reviews and fact diffs are archived in the owner's private notes,
with the untested causes and experiments the pages name.
