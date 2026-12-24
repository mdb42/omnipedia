# Machine Learning part 2, Evaluating Model Performance, under the revised guide (2026-12-24)

The second part of the Machine Learning collection's wording pass, now placed after Supervised Learning. Pages:
`evaluating-model-performance` (the part's page), `bias-variance-tradeoff`, `binary-classification-metrics`,
`classification-loss-functions`, `regression-loss-functions`, `training-validation-and-test-sets`,
`cross-validation`, `bootstrap-method` and `model-selection`.

## Method

As in part 1: one writer per page under the shared brief, an independent reviewer (fact diff against the live page,
scripts rerun from a separate checkout, sources checked, library behaviour checked at scikit-learn 1.6.1), a fix round
by the writer and a re-check by the same reviewer. All eight articles ran in parallel; the part's page was written
from their final text. Scripts ran under the system Python 3.13 (NumPy 2.2.5, SciPy 1.15.2, scikit-learn 1.6.1) and
reproduced their committed JSON before and after the pass.

## Tests where the old pages ranked without one

Every comparison a page states now carries a paired test with its unit named (test patients or masses, training sets,
splits, simulated datasets), with Holm's correction within each page's family, or is given as a description without a
ranking. Several old rankings did not survive:

- Regression losses: of five model comparisons, only least absolute deviations against least squares on absolute error
  is significant; the 65-column model's higher error is not.
- Classification losses: the unpenalized model's and naive Bayes's higher log loss against the prevalence baseline are
  not significant (one mass carries most of each gap; each model is lower on most masses). The family of tests was
  chosen after an exploratory run, which the page says; the reviewer found stated comparisons outside the first family,
  and the family was widened to all fifteen, with a sign-flip test beside the t-test and their two disagreements
  explained.
- Bias-variance: the plane's advantage over the best nearest-neighbor rule on the diabetes data is not established
  under Nadeau and Bengio's corrected resampled t-test (the splits share patients), though a naive paired test gives
  p of about 1e-9.
- Training, validation and test sets: the refit on more patients is not significantly better (p = 0.115); leaky
  standardization is worse by 1.4 but not significantly after correction.
- Bootstrap: the 1-nearest-neighbor leave-one-out bootstrap, called nearly unbiased, is 3% high (Holm p < 0.001).

## Non-significance read as equality

Three reviews caught the converse error: "unbiased", "no more variable" and "indistinguishable" stated from tests that
failed to reject. Each now reports the numbers and "no detectable" difference, or an interval that bounds the
difference (cross-validation: leave-one-out at most 1% more variable than 10-fold for 1-nearest neighbor). The writer
brief for later parts says so.

## Other errors fixed in the old pages

- Bias-variance: the average line slopes down (−2.01), not up; training and test error first meet at k = 113; the
  $2p\sigma^2/n$ optimism holds whatever the bias; ties were not broken "toward the lower index".
- Binary metrics: average precision misrounded (0.950, not 0.951); the Youden maximum is reached on (0.3014, 0.3128],
  found with `roc_curve(drop_intermediate=False)` (the default dropped thresholds and gave a wider range).
- Classification losses: naive Bayes is less accurate than the three-feature model, not more; a margin claim credited
  to a textbook section that does not make it; the best temperature, chosen on the test set, is an optimistic bound.
- Regression losses: the median-regression line crosses least squares at BMI 30.8 rather than lying below it.
- Training, validation and test sets: the validation-test gap is 178 to 1,736 over all k, not "several hundred at
  every k"; a misrounded percentile (2,554).
- Cross-validation: 1-nearest neighbor's bias is not smaller at every K; Varma and Simon studied null data only; the
  nested estimate's difference from the plain one is traced to fold averaging and the k-d tree's tie order.
- Bootstrap: the .632 estimator's failure for 1-nearest neighbor is traced to its zero training error, as Efron and
  Tibshirani name, not to a flat learning curve.
- Model selection: unsourced claims on Cp, feasibility of best subset and AIC with many small effects replaced; a
  history section on best subset against the lasso (Hastie, Tibshirani and Tibshirani, arXiv v2).
- Every page claimed its script computes or checks every number; none did. Open questions sections were folded into
  the bodies as stated limits.

## Scripts, figures and tests

Each article's script gained appended blocks (no earlier output line changed; one script returns two more values from
an existing function without new random draws) that assert every number the page credits to it and run the new tests.
The model-selection figure marks the true model size by hatching as well as colour; the bootstrap figure's panels are
stacked so its tick labels meet the 11 px minimum, and its caption matches the page.

## Bibliography

The HuberRegressor documentation ids (2024, 2026) are aliased to the 1.6.1 entry; Airola et al. (2011), which no route
would serve for rereading, has a `removed` record. Mallows (1973), Akaike (1974), Youden (1950), DeLong et al. (1988)
and Cortes and Vapnik (1995) left some of these pages but stay cited elsewhere; Youden returns as "Cited from Ruopp et
al. (2008)." New: Ruopp et al. (2008), Breiman et al. (1984), Nadeau and Bengio (2000), Boyd and Vandenberghe (2004),
Golub, Heath and Wahba (1979), Stone (1977). Lock refreshed.

## Records

Ledger: nine `guide-rewrite-1` rows. Briefs, memos, reviews and fact diffs are archived in the owner's private notes,
with the untested causes and experiments the pages name.
