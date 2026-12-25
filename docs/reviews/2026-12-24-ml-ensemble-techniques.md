# Machine Learning part 4, Ensemble Techniques, under the revised guide (2026-12-24)

The fourth part of the Machine Learning collection's wording pass, after Supervised Learning, Evaluating Model
Performance and Decision Trees. Pages: `ensemble-techniques` (the part's page), `introduction-to-ensemble-models`,
`bagging`, `random-forests` (moved here from the trees part in #423, now after Bagging), `boosting` and `stacking`.

## Method

As in parts 1 to 3: one writer per page under the shared brief, an independent reviewer (fact diff against the live
page, scripts rerun from a separate checkout, sources and scikit-learn 1.6.1 checked), a fix round by the writer and a
re-check by the same reviewer. The part's page was written from the final articles. Scripts ran under the system
Python 3.13 and reproduced their committed output before and after the pass; `stacking.py` rewrites its JSON with
differences in the last floating-point digit (at most 5.2e-16 relative), which were not committed.

## Tests

Every article now declares one family of tests for the whole page, with Holm's correction, and says that the family
was set after the numbers were known: seven on Introduction to Ensemble Models, eight on Bagging, ten on Random Forests,
nine on Boosting and thirteen on Stacking. Comparisons outside a family are marked untested where they are made. Where
a per-dataset family would have made a result significant (Stacking's in-sample against out-of-fold stack on the
diabetes data, 0.083 page-wide against 0.043), the page-wide family was kept, because the boundary would have been
chosen after the result was seen.

What changed on the pages:
- Introduction: no combination of the five stumps or of the three diabetes models differs significantly from its best
  member. Dietterich's condition (accurate and diverse members) is shown not to suffice for a vote by a construction of
  the site's own (three voters each right on 6 of 10 cases, majority right on 4, no weighted vote above 0.6).
- Bagging: 10-nearest neighbors gains slightly but significantly (lower on 92 of 100 training sets), where the old page
  said "nearly unchanged"; least squares shows no significant difference, where it said "unchanged".
- Random Forests: the forest beats one tree in cross-validation on the tumors, and m = 7 beats bagging, m = 5 and m = 1
  on Friedman's problem at 100 trees; m = 5 against m = 7 with infinitely many trees is not significant, where the old
  page called m = 7 "probably better".
- Boosting: bagged stumps beat one stump slightly but significantly on the diagonal problem ("hardly helps" before);
  the learning-rate comparison is stated as two settings (0.01 at 5,000 trees, 0.1 at 2,000), with each run's distance
  past its own best named as a confound.
- Stacking: on the diabetes data only the unconstrained in-sample stack's shortfall against least squares survives
  correction; Friedman's problem now carries the evidence that in-sample level-one data leak.

## Ties and rounding

One stump's test error on the diagonal problem is exactly 0.2585 (2,585 of 10,000), a tie at three places that the old
Boosting and Bagging pages rounded to 0.258; both pages and the figure now give four places. Three noise-experiment
quartiles on Boosting are exact halves at four places and are given to five (0.19905, 0.21955, 0.06055), asserted as
integer counts. The minimum test error of the boosting curve ties at rounds 95 and 97.

## Other errors fixed in the old pages

- Introduction: a sentence credited the Rank Fusion page's result to weaker members (that page attributes it to shared
  nonrelevant documents); Dietterich's representational reason stated more strongly than his "may"; a Hoeffding step
  applied without its condition.
- Bagging: Breiman's sections, table and the Friedman #1 value now follow the technical report consulted (6.2, where
  the old page had 6.1; the published article, which may differ, could not be fetched); "doubles" is "nearly doubles" (1.98); Problem 3's bound is approximate,
  because each bagged pipeline rescales on its own bootstrap sample.
- Random Forests: out-of-bag error is below test error from 100 trees on, not "near" it; Strobl et al. at the source's
  strength; the root count is of the root input at any threshold.
- Boosting: ESL page 286, not 287; Schapire et al. say "some", not much, of Breiman's evidence; attributions of
  shrinkage and LogitBoost; "did not beat simpler models" (AdaBoost beat a single tree).
- Stacking: Breiman used 10-fold level-one data in his tree experiments, leave-one-out in his definition and
  simulations; Hastie et al.'s "better results can be obtained" quoted rather than strengthened; a gap credited to
  naive Bayes of which it accounts for 36%.
- Part page: "unit" wording, a site-plan paragraph, and an unsupported "every number is recomputed, with assertions".

## Scripts, figures and bibliography

Each article's script gained appended blocks asserting every number the page credits to it (Stacking also stores fold
data inside its loops, three inserted lines that change no output; Boosting's three four-place asserts became integer
counts). The diagonal figure's titles give four places. Sources refused to automated download (Springer, Project
Euclid) were not fetched from mirrors: the pages cite the authors' technical reports or preprints with version notes,
or mark the work "Cited from" the page's source, or "Abstract only.". Koltchinskii and Panchenko left the Boosting page
(the Rademacher Complexity page describes their bounds). Lock refreshed.

## Records

Ledger: six `guide-rewrite-1` rows. Briefs, memos, reviews and fact diffs are archived in the owner's private notes,
with the untested causes and experiments the pages name.
