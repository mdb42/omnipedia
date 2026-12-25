# Machine Learning part 3, Decision Trees, under the revised guide (2026-12-24)

The third part of the Machine Learning collection's wording pass, after Supervised Learning and Evaluating Model
Performance. Pages: `tree-models-in-practice` (the part's page), `introduction-to-decision-trees`, `regression-trees`
and `classification-trees`. `random-forests` moved to the Ensemble Techniques part, after Bagging (its parent, and the
lists on the collection page and the Ensemble Techniques page); its text is revised with that part.

## Method

As in parts 1 and 2: one writer per page under the shared brief, an independent reviewer (fact diff against the live
page, scripts rerun from a separate checkout, sources and scikit-learn 1.6.1 behaviour checked), a fix round by the
writer and a re-check by the same reviewer. The part's page was written from the final articles. Scripts ran under the
system Python 3.13 and reproduced their committed JSON before and after the pass.

## Tests and ties

- Introduction: the exhaustive depth-2 search's held-out gain over the greedy tree (24 tumors against 13, exact McNemar
  p = 0.099) and depth 4 against the fully grown tree (Holm 0.069) are not significant, so "not only a training-set
  effect" and "the deepest splits are fitting noise" were withdrawn. The best depth-2 tree is not unique: 26 trees tie
  at 22 errors. The writer first counted 13 (the root thresholds); the reviewer found two equally good second-level
  thresholds under each, the same kind of miss the brief's rule on ties is meant to prevent.
- Regression trees: the tree against linear regression and the pruned tree against the depth-2 tree are descriptions
  on the same folds, with no test made; the closing compares like with like (a depth-2 tree's training R² 0.433
  against its cross-validated 0.322).
- Classification trees: Gini against entropy on the wines is not significant at any depth (Holm), pruning's gain on
  the tumors is not significant (p = 0.21), and depth 1 against depth 3 is (p < 10⁻⁸ for both criteria); tests added
  after the counts were seen are marked so. The best pruning size is an exact tie between 13 and 12 leaves.

## Other errors fixed in the old pages

- Introduction: the invariance claim now concerns the division of the training data under strictly increasing
  transformations; worst radius measures the largest cell nuclei, not tumor size; the claim that the best tree cannot
  be found by trying all trees is limited to trees beyond the shallowest; the instability mechanism, credited to a book
  that gives none, now comes from Hastie et al. (§9.2.4); ESL's p. 334 follows Quinlan's C4.5 (1993), not ID3.
- Regression trees: two misrounded differences (0.015, 0.009) and two more found in review (0.013, 0.011); a reading
  of the site's placed after a citation; a claim about another page that the page does not make; nested
  cross-validation credited to the wrong page.
- Classification trees: three of the depth-2 tree's forty leaves are pure, not "all mixed"; "the tree chosen for
  accuracy is not the tree chosen for its probabilities" holds for log loss only; only smoothed proportions never reach
  0 or 1; the bound on how far entropy and twice the Gini index can differ (0.109) holds for two classes, with a proof
  replacing a grid check, and the three-class gap (0.2516) is stated.
- Part page: two Information Retrieval pages misplaced, an unsourced claim about tabular data, and a prose line under
  References that the bibliography parsed as a work.
- scikit-learn claims now cite the 1.6.1 documentation or source; notes on 1.9.1 that could not be checked are gone.

## Scripts, figures and tests

Each article's script gained appended blocks (no earlier output line changed) asserting every number the page credits
to it; the introduction's script stores each tumor's held-out result once instead of running the exhaustive
cross-validation twice. Two figures changed: the S5 axis now says "possibly log of serum triglycerides", as the
dataset's description does, and the diagonal figure names the tree's boundary by its shape as well as its colour.

## Bibliography

Bertsimas and Dunn (2017) and Coppersmith et al. (1999), which Springer would not serve for rereading, have `removed`
records; Breiman et al. (1984), Fisher (1958) and Ripley (1996) are marked "Cited from Hastie, Tibshirani and Friedman
(2009)"; Quinlan (1993) is new. Lock refreshed.

## Records

Ledger: four `guide-rewrite-1` rows. Briefs, memos, reviews and fact diffs are archived in the owner's private notes,
with the untested causes and experiments the pages name.
