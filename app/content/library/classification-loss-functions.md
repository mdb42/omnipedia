---
title: Loss Functions for Classification
summary: Scoring a classifier's probabilities rather than its decisions. The 0-1 loss and why training needs a surrogate; the absolute, squared (Brier) and log losses case by case; proper scoring rules derived, and why the absolute loss rewards claiming certainty; five classifiers compared on 190 held-out breast masses with paired tests, including an unpenalized 30-feature logistic model whose test log loss, 1.634, exceeds the 0.661 of predicting the prevalence, though not significantly; and the margin view of the logistic, hinge, exponential and squared training losses, with what each one's minimizer estimates. Worked problems find the minimizers, split the baseline's scores and rescale the scores under the hinge loss.
tags: data science, classification, loss functions, log loss, Brier score, proper scoring rules, hinge loss
parent: evaluating-model-performance
---

A loss on predicted probabilities is proper if reporting the true probability minimizes its expected value. The Brier score $(y - p)^2$ and log loss $-\ln p_{\text{true class}}$ are strictly proper; the absolute loss $|y - p|$ is not, and rewards claiming certainty. On 190 held-out breast masses, rounding a three-feature logistic model's probabilities to 0 or 1 lowers its absolute loss from 0.1211 to 0.0895 and raises its Brier score from 0.0724 to 0.0895. An unpenalized 30-feature logistic model has test AUC 0.977 but log loss 1.634, against 0.661 for predicting the prevalence; one mass carries most of the gap, the model's log loss is lower on 174 of the 190 masses, and a paired test of the mean finds the gap not significant (p = 0.28). With an L2 penalty that model has the lowest test losses of the five; paired tests support each of its leads except over the unpenalized fit by log loss, where two tests disagree. Minimized over all functions, the logistic, exponential and squared training losses recover the probability, the hinge loss only the likelier class. Limits: one split; scikit-learn 1.6.1; tests chosen after an exploratory run; the logistic loss is the only margin loss trained.

Two classifiers are scored on the same 190 breast masses. Both are right about nine times in ten: a logistic regression on three measurements of the cell nuclei classifies 91.1% of the masses correctly, and one on all 30 measurements, fitted without a penalty, 92.1%. Their mistakes are not alike. The first gives one malignant mass a 36% chance of malignancy, and its costliest error has a log loss of 4.05. The second, on one malignant mass, puts the log-odds of malignancy at $-166.9$, a probability of about $3 \times 10^{-73}$. Counting correct decisions cannot tell the two classifiers apart. Charged by the log loss, that one mistake costs 166.9, more than the 46.6 that the first classifier's log losses add up to over all 190 masses.

A **loss function** for classification charges each case according to the probability the classifier gave to what actually happened, so that a confident mistake costs more than a hesitant one. The same losses serve twice: as the criterion a training algorithm minimizes, and as a score for comparing fitted models on test data. In both roles the choice of loss decides what a model is rewarded for. Some losses reward a forecaster for reporting its honest probability and one common loss rewards exaggeration; some training losses produce scores that can be read as probabilities and one does not.

This page assumes the breast cancer biopsy data (Wolberg, Mangasarian, Street and Street, 1993), their stratified split and the three-feature logistic model of [[binary-classification-metrics|Binary Classification Metrics]], with its reliability diagrams, and the fitting of [[logistic-regression|Logistic Regression]] by maximum likelihood. The split holds 379 masses for training, 141 of them malignant, and 190 for testing, 71 of them malignant, with malignant coded 1; the three features are the mean radius, mean texture and mean smoothness of the nuclei. The page is the home of the losses on single binary probabilities, their comparison on data, and the margin view of the losses that train classifiers. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] is the home of proper scoring rules in general, and [[empirical-risk-minimization|Empirical Risk Minimization]] proves what each margin loss minimizes. The page follows Gneiting and Raftery (2007, §§2–3), Hastie, Tibshirani and Friedman (2009, §§10.4–10.6 and 12.3.2), James, Witten, Hastie and Tibshirani (2021, §9.5) and Bartlett, Jordan and McAuliffe (2006). The numbers it states on its own authority are computed by the site's script with scikit-learn 1.6.1; results from other pages are credited to them.

## The 0-1 loss and why it is not enough

The most direct loss for a classifier charges 1 for a wrong decision and 0 for a right one. Its average over a test set is the **error rate**, one minus accuracy. It is the loss a classifier ultimately answers to when decisions are all that matter and both kinds of error cost the same, and [[bias-variance-tradeoff|The Bias-Variance Tradeoff]] shows that the decomposition of expected error that adds exactly for squared error does not add for it.

The 0-1 loss has two shortcomings. As a measure, it ignores confidence: a malignant mass given probability 0.49 and one given 0.0001 are equally wrong. As a training criterion, it gives a fitting method nothing to follow. A small change in a model's coefficients changes the error count only when some case crosses the cutoff, so the training error rate is flat almost everywhere and jumps where it is not, and its gradient is zero wherever it exists. Bartlett, Jordan and McAuliffe (2006, §1) write that minimizing the training error rate directly "is computationally intractable for many nontrivial classes of functions", and they note that the 0-1 loss is non-convex: "while not a proof, this suggests a source of the difficulty". Fitting methods therefore minimize a convex **surrogate** loss in its place, and the choice of surrogate is much of what distinguishes logistic regression, support vector machines and boosting, as the section on the margin view shows.

## Losses on probabilities

Three losses compare a predicted probability with the outcome of a two-class case. Let $y \in \{0, 1\}$ be the observed class and $p$ the predicted probability that $y = 1$.

The **absolute loss** is $|y - p|$, the distance between the probability and the outcome. The **squared loss** is $(y - p)^2$, and its average over cases is the **Brier score**, which Gneiting and Raftery (2007, §3, Example 1) attribute to Brier (1950). Their form of the score, written for any number of classes, sums the squared differences over the classes; with two classes the sum counts the same difference twice, so it is twice the value used here. scikit-learn 1.6.1's `brier_score_loss` uses the one-class form, as do this page and its script; its documentation says that the score "always takes on a value between zero and one" (scikit-learn developers, 2025). The **log loss**, also called **cross-entropy**, is

$$L(y, p) = -\bigl[\,y \ln p + (1 - y) \ln(1 - p)\,\bigr],$$

which is $-\ln p$ when $y = 1$ and $-\ln(1 - p)$ when $y = 0$: the negative log of the probability given to what happened. All three losses are 0 for a certain and correct prediction, and all three depend on the probability alone, so the cutoff later used to turn the probability into a decision does not change them.

Three test masses, scored by the three-feature logistic model of [[binary-classification-metrics|Binary Classification Metrics]], show how the losses differ. The table gives each mass's class, its predicted probability of malignancy, the decision at the cutoff 0.5 and the three losses, rounded to three decimals:

| Mass | Class | $p$ | Decision at 0.5 | Absolute | Squared | Log |
|---|---|---|---|---|---|---|
| A | benign (0) | 0.333 | correct | 0.333 | 0.111 | 0.405 |
| B | malignant (1) | 0.952 | correct | 0.048 | 0.002 | 0.049 |
| C | malignant (1) | 0.358 | wrong | 0.642 | 0.412 | 1.028 |

Mass A was classified correctly but with a one-in-three chance of malignancy, and every loss charges for that hesitation, although the 0-1 loss charges nothing. Mass C was missed. The log loss charges it more than twice as much as mass A, 1.028 against 0.405, while the absolute loss charges it less than twice as much, 0.642 against 0.333.

{{figure: loss-per-case.svg | The three losses for one case, as a function of the probability given to the class that occurred. Absolute and squared loss are bounded by 1. Log loss is unbounded: it rises without limit as the probability given to the actual outcome approaches 0.}}

The difference between the losses grows with confidence. For a benign mass predicted malignant with probability 0.9, 0.99, 0.999 and 0.9999, the log loss is 2.30, 4.61, 6.91 and 9.21: each tenfold cut in the probability left for the actual outcome adds the same $\ln 10 = 2.30$. Over the same four predictions the squared loss goes from 0.81 to 0.98, 0.998 and 0.9998, and never passes 1. Between the first prediction and the last, the log loss quadruples and the squared loss rises by less than a quarter.

The log loss has two further readings. It is the negative log-likelihood of the outcome under the model, so minimizing average log loss on training data is maximum likelihood, the criterion that fits [[logistic-regression|logistic regression]]. And in information theory, $-\ln p$ is the surprise of an event of probability $p$, measured in nats (natural-log units; dividing by $\ln 2$ gives bits). With more than two classes the log loss is $-\ln p_{\text{true class}}$, the loss of [[multinomial-and-softmax-regression|multinomial (softmax) regression]] and the same quantity used to train the character model of [[bigram-language-model|The Bigram Language Model]]. [[likelihood-function|The Likelihood Function]] is the home of the first reading and [[entropy|Entropy]] of the second, and [[cross-entropy-and-kl-divergence|Cross-Entropy and Kullback–Leibler Divergence]] proves that the two agree: the average log loss is a cross-entropy.

## Proper scoring rules

A loss for comparing probabilities is judged by what it encourages a forecaster to report. Suppose that for some mass the true probability of malignancy is $q$, and a forecaster reports $r$. The expected loss of the report is the loss if the mass is malignant, weighted by $q$, plus the loss if it is benign, weighted by $1 - q$. A loss is **proper** if the expected loss is minimized by reporting $r = q$, so that honesty is the best policy, and **strictly proper** if $q$ is the only minimizer (Gneiting and Raftery, 2007, §2, eq. 1, where scores are rewards to be maximized rather than losses). [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] proves which rules are proper for any number of classes and relates them to calibration. For one binary forecast the three losses can be checked by differentiating.

**Squared loss.** The expected loss is $E(r) = q(1 - r)^2 + (1 - q)\,r^2$. Its derivative is $-2q(1 - r) + 2(1 - q)\,r = 2(r - q)$, which is zero only at $r = q$, and the second derivative, 2, is positive. The Brier score is strictly proper.

**Log loss.** The expected loss is $E(r) = -q \ln r - (1 - q) \ln(1 - r)$, with derivative $-q/r + (1 - q)/(1 - r)$. Setting it to zero gives $q(1 - r) = (1 - q)\,r$, so $r = q$; the derivative is negative below $q$ and positive above, so $r = q$ is the only minimizer. Log loss is strictly proper.

**Absolute loss.** The expected loss is $E(r) = q(1 - r) + (1 - q)\,r = q + r(1 - 2q)$, a straight line in $r$. If $q > 1/2$ its slope is negative and the expected loss is smallest at $r = 1$; if $q < 1/2$, at $r = 0$; if $q = 1/2$ the line is flat and every report does equally well. The absolute loss is minimized by reporting certainty in whichever class is more likely. It is not proper: it rewards a forecaster for exaggerating.

{{figure: expected-loss.svg | Expected loss of reporting probability r when the true probability is 0.7 (dotted line). Squared loss and log loss are smallest at r = 0.7. Absolute loss falls in a straight line to its minimum at r = 1: claiming certainty beats telling the truth.}}

At $q = 0.7$, the honest report $r = 0.7$ has expected absolute loss $0.7 \times 0.3 + 0.3 \times 0.7 = 0.42$, while reporting $r = 1$ has $0.30$.

**Example (a lower absolute loss is not a better forecast).** Rounding the three-feature model's 190 test probabilities to 0 or 1 at the cutoff 0.5 throws away all information about confidence, yet it lowers the average absolute loss. The table gives the three losses before and after rounding:

| Probabilities | Absolute loss | Brier score | Log loss |
|---|---|---|---|
| As fitted | 0.1211 | 0.0724 | 0.2453 |
| Rounded to 0 or 1 | 0.0895 | 0.0895 | infinite (3.2250 clipped) |

For rounded probabilities the absolute loss and the Brier score both equal the error rate, 17/190 = 0.0895, since each of the 17 errors costs 1 and each correct case 0. The absolute loss calls the rounding an improvement, and the Brier score calls it a loss. The log loss of a certain prediction that turns out wrong is infinite. In scikit-learn 1.6.1, `log_loss` clips every probability to $[\epsilon, 1 - \epsilon]$ with $\epsilon$ the machine epsilon of the input's floating-point type, about $2.2 \times 10^{-16}$ for double precision (scikit-learn developers, 2025), which turns each of the 17 errors into a loss of about 36 and gives 3.2250. A clipped value like this reflects the choice of $\epsilon$ as much as the model.

The absolute loss is therefore a poor criterion for comparing probabilities, though the mean absolute difference between probabilities and outcomes is sometimes reported. The Brier score and log loss are both strictly proper, and what separates them is how harshly each treats a confident error.

## Five classifiers compared on breast masses

Five models were fitted to the 379 training masses and scored on both the training and the test masses, so that the losses can be compared on models that differ in how extreme their probabilities are:

- **prevalence only**: every mass gets the training proportion of malignant cases, $141/379 = 0.372$, whatever its features;
- **logistic, 3 features**: the model of [[binary-classification-metrics|Binary Classification Metrics]], fitted without a penalty;
- **logistic, 30 features, no penalty**: all 30 standardized features, fitted without a penalty by scikit-learn's default solver;
- **logistic, 30 features, L2**: all 30 standardized features with scikit-learn's default penalty on the squared coefficients ($C = 1$);
- **naive Bayes, 30 features**: Gaussian naive Bayes on the standardized features.

The test masses give the first table; accuracy and AUC are rounded to three decimals and the losses to four:

| Model | Accuracy | AUC | Absolute loss | Brier score | Log loss |
|---|---|---|---|---|---|
| prevalence only | 0.626 | 0.500 | 0.4677 | 0.2340 | 0.6609 |
| logistic, 3 features | 0.911 | 0.964 | 0.1211 | 0.0724 | 0.2453 |
| logistic, 30, no penalty | 0.921 | 0.977 | 0.0782 | 0.0750 | 1.6339 |
| logistic, 30, L2 | 0.958 | 0.993 | 0.0679 | 0.0327 | 0.1087 |
| naive Bayes, 30 | 0.905 | 0.974 | 0.0944 | 0.0908 | 1.1549 |

The training masses give the second:

| Model | Accuracy | Brier score | Log loss |
|---|---|---|---|
| prevalence only | 0.628 | 0.2336 | 0.6600 |
| logistic, 3 features | 0.939 | 0.0407 | 0.1351 |
| logistic, 30, no penalty | 1.000 | 0.0000 | 0.0002 |
| logistic, 30, L2 | 0.992 | 0.0103 | 0.0440 |
| naive Bayes, 30 | 0.950 | 0.0493 | 0.4781 |

The log losses of the logistic models and naive Bayes are computed exactly, from log-odds or log-probabilities, not from clipped probabilities.

**The baseline.** The prevalence-only model's test log loss, 0.661, is the cross-entropy between the test set's share of malignant masses and the constant prediction 0.372; a model with a higher log loss does worse, on these masses, than one that ignores the features. A **skill score** expresses a model's loss relative to such a baseline, $1 - L_{\text{model}} / L_{\text{baseline}}$. For the three-feature model it is 0.691 by the Brier score and 0.629 by log loss. Gneiting and Raftery (2007, §2.3) note that scores are directly comparable when they refer to exactly the same set of cases, that comparing across sets confounds predictability with performance, and that skill scores of this kind "are generally improper, even if the underlying scoring rule S is proper". On one test set the denominator is shared by every model, so the skill scores order the models exactly as the losses do.

**What the table can and cannot rank.** The five models were scored on the same 190 test masses, so each comparison can be paired, mass by mass. The unit of independence is the test mass; the training set is fixed, so variation from one training sample to another is not measured. The table covers every comparison by the Brier score or the log loss that this page states, fifteen in all, each by two tests of the mean difference: the paired t-test, and a sign-flip randomization test (20,000 random sign assignments, seed 0), which keeps the size of each mass's difference and asks how often random signs give a mean as far from zero. Holm's correction is applied over the fifteen, separately for each test. The family and the use of both tests were chosen after an exploratory run of all pairwise comparisons, so these are not the p-values of a design fixed in advance. A negative difference favors the first model:

| Comparison | Loss | Mean difference | t-test p | Holm | Sign-flip p | Holm |
|---|---|---|---|---|---|---|
| logistic, 30, L2 − prevalence only | Brier | -0.2014 | < 0.001 | < 0.001 | < 0.001 | < 0.001 |
| logistic, 30, L2 − prevalence only | log | -0.5522 | < 0.001 | < 0.001 | < 0.001 | < 0.001 |
| logistic, 30, L2 − logistic, 3 features | Brier | -0.0397 | 0.002 | 0.016 | < 0.001 | 0.006 |
| logistic, 30, L2 − logistic, 3 features | log | -0.1366 | < 0.001 | 0.009 | < 0.001 | 0.002 |
| logistic, 30, L2 − logistic, 30, no penalty | Brier | -0.0423 | 0.002 | 0.016 | < 0.001 | 0.007 |
| logistic, 30, L2 − logistic, 30, no penalty | log | -1.5252 | 0.087 | 0.520 | < 0.001 | 0.002 |
| logistic, 30, L2 − naive Bayes, 30 | Brier | -0.0581 | 0.003 | 0.027 | 0.003 | 0.015 |
| logistic, 30, L2 − naive Bayes, 30 | log | -1.0462 | 0.001 | 0.016 | < 0.001 | < 0.001 |
| logistic, 3 features − logistic, 30, no penalty | Brier | -0.0026 | 0.887 | 0.887 | 0.888 | 0.948 |
| logistic, 3 features − logistic, 30, no penalty | log | -1.3886 | 0.124 | 0.621 | 0.005 | 0.027 |
| logistic, 3 features − naive Bayes, 30 | Brier | -0.0184 | 0.319 | 0.845 | 0.316 | 0.948 |
| logistic, 3 features − naive Bayes, 30 | log | -0.9096 | 0.004 | 0.029 | < 0.001 | 0.005 |
| naive Bayes, 30 − prevalence only | Brier | -0.1432 | < 0.001 | < 0.001 | < 0.001 | < 0.001 |
| logistic, 30, no penalty − prevalence only | log | +0.9731 | 0.282 | 0.845 | 0.334 | 0.948 |
| naive Bayes, 30 − prevalence only | log | +0.4940 | 0.138 | 0.621 | 0.138 | 0.554 |

After Holm's correction, at the 0.05 level, the two tests agree on 13 of the 15 comparisons. The penalized 30-feature model has a significantly lower Brier score than each of the other four models, and a significantly lower log loss than the prevalence-only model, the three-feature model and naive Bayes. The three-feature model has a significantly lower log loss than naive Bayes, and naive Bayes a significantly lower Brier score than the prevalence-only model. Neither test finds a significant difference between the Brier scores of the three-feature model and the unpenalized model (t-test p = 0.89) or naive Bayes (p = 0.32), or between the log losses of the unpenalized model (p = 0.28) or naive Bayes (p = 0.14) and the prevalence-only model's. The unpenalized model nonetheless had the lower log loss on 174 of the 190 masses, and naive Bayes on 172. The two tests disagree on the two log-loss comparisons with the unpenalized model, against the penalized model and against the three-feature model. In both, the mass given log-odds $-166.9$ carries most of the mean difference: $-0.864$ of $-1.525$ and $-0.878$ of $-1.389$. That mass inflates the standard deviation the t-test divides by, and the t-test's normal approximation fits a difference of this shape poorly. The sign-flip test keeps the mass's size and finds that the other masses' differences add to the same sign, but it assumes that each difference was equally likely to take either sign. Neither verdict is decisive, and the page ranks neither pair by log loss. [[power-analysis-for-evaluations|Power Analysis for Evaluations]] gives the arithmetic for planning a test set large enough to detect a given difference.

**The unpenalized 30-feature model** classifies every training mass correctly, with a training log loss of 0.0002. With 30 features and 379 masses, some combination of features separates the two classes perfectly, and the maximum likelihood coefficients do not exist: the likelihood keeps rising as the coefficients grow, a situation called separation in [[logistic-regression|Logistic Regression]]. ([[maximum-likelihood-estimation|Maximum Likelihood Estimation]] sets it among the other ways a likelihood can fail to have a maximum, and [[deviance-and-inference-for-glms|Deviance and Inference for Generalized Linear Models]] proves exactly when the logistic estimate exists.) The optimizer stops where its convergence test is met, at coefficients up to 29.9 in standardized units. Because there is no maximum to find, where it stops depends on the solver, and so do the exact test numbers that follow, which are for scikit-learn 1.6.1's default solver (lbfgs). With its `newton-cg` solver the worst single loss is 93.6 and the test log loss 0.906. On the test masses the lbfgs fit's accuracy is 0.921 and its AUC 0.977, against the three-feature model's 0.911 and 0.964; the accuracies differ by two correct decisions, and neither difference was tested. Its log loss, 1.634, is 2.47 times the baseline's. One malignant mass received log-odds of $-166.9$ and contributes a loss of 166.9 by itself; without it the average is still 0.759. The five worst cases account for 76.5% of the total, while the median case's loss rounds to zero. scikit-learn's clipped `log_loss` reports 0.9452 for this model, against the exact 1.6339, because clipping caps each error near 36. The model is right most of the time, and each of its five costliest errors has a log loss above 15: it gave the outcome that occurred a probability below $10^{-6}$. The gap between its training log loss, 0.0002, and its test log loss, 1.634, measures how far its fit to the training masses fails to carry over.

**The penalized 30-feature model** is the same model with its coefficients shrunk, the largest to 1.05. It has the highest accuracy and AUC and the lowest losses of the five on the test masses: accuracy 0.958, AUC 0.993, absolute loss 0.0679, Brier score 0.0327 and log loss 0.1087. Its accuracy and AUC were not tested; of its losses, the paired tests above support its lower Brier score against each other model and its lower log loss against all but the unpenalized fit. Against the unpenalized fit, the penalty gave up fit to the training masses (training log loss 0.044 against 0.0002), and the test log loss went from 1.634 to 0.1087, a difference on which the t-test and the sign-flip test disagree because one mass carries most of it. [[bias-variance-tradeoff|The Bias-Variance Tradeoff]] describes this trade of bias for variance; this page compared one training set, so the variance itself was not measured here.

**Naive Bayes** has an AUC of 0.974 and a log loss of 1.155, above the baseline's. Of its 190 test probabilities, 185 are below 0.01 or above 0.99, and 15 of its 18 errors were made at that confidence, as the calibration section of [[binary-classification-metrics|Binary Classification Metrics]] also shows. The Brier score, which caps each case's loss at 1, rates it well above the baseline (skill 0.612), while log loss rates it below (skill $-0.748$), a deficit the paired tests do not find significant (t-test p = 0.14). The two strictly proper losses disagree here because they disagree about confident errors: an error made with probability 0.9999 costs 0.9998 under the Brier score and 9.21 under log loss.

**The absolute loss column** ranks the unpenalized 30-feature model second and naive Bayes third, both ahead of the three-feature model. The paired tests find no significant difference between the three-feature model's Brier score and either of theirs (p = 0.89 and 0.32), a significantly lower log loss for the three-feature model than for naive Bayes, and, against the unpenalized model, a lower log loss by the sign-flip test only. On this site's reading, the improperness derived in the section on proper scoring rules accounts for part of that ranking: both models make extreme predictions, and the rounding example showed that pushing probabilities to 0 or 1 lowers the absolute loss even when it discards information. Accuracy also enters, since the absolute loss of rounded probabilities is the error rate: the unpenalized model is slightly more accurate than the three-feature one (0.921 against 0.911) and naive Bayes slightly less (0.905), and the effects of accuracy and extremity were not separated here.

**Which proper loss to report** depends on what a confident error costs. If a probability will be acted on as a probability, for instance multiplied by the costs of the two errors to choose a cutoff as in [[binary-classification-metrics|Binary Classification Metrics]], a model that is sometimes certain and wrong can do great harm, and log loss charges for it without limit. The same property makes the average log loss on a small test set depend on a few cases, as the paired tests above found. If occasional extreme errors are tolerable and a bounded measure is wanted, the Brier score is the steadier summary. Neither says how well a model ranks the cases, which the AUC measures, so a comparison that reports both losses beside the AUC shows calibration and ranking separately.

## Losses for training: the margin view

Classifiers are trained by minimizing a loss on the training data, usually with a penalty, and the losses of different methods can be compared on one axis. Recode the classes as $\tilde{y} = +1$ (malignant) and $\tilde{y} = -1$ (benign), and write the model's output as a real-valued score $f(x)$, classifying by its sign. The product

$$m = \tilde{y}\,f(x)$$

is the **margin**. It is positive when the classification is correct and negative when it is wrong, and it plays a role for classification like that of the residual in regression (Hastie, Tibshirani and Friedman, 2009, §10.6). Its size is measured in the units of the score; for a linear score, dividing it by the length of the coefficient vector gives the distance from the decision boundary ([[support-vector-machines|Support Vector Machines]]). Each training loss is a function of the margin:

- **Misclassification** (0-1): 1 if $m < 0$, else 0.
- **Logistic**: $\ln(1 + e^{-m})$. With $f$ the log-odds and $p = 1/(1 + e^{-f})$, a malignant case ($\tilde{y} = 1$) has log loss $-\ln p = \ln(1 + e^{-f})$, and a benign case ($\tilde{y} = -1$) has $-\ln(1 - p) = \ln(1 + e^{f})$. Both are $\ln(1 + e^{-m})$, so this is the log loss written in terms of the margin. On the 190 test masses, the average of $\ln(1 + e^{-m})$ over the three-feature model's scores is 0.2453, its log loss. Hastie et al. (2009) write the same loss this way in Table 12.1, and as $\ln(1 + e^{-2\tilde{y}f})$ in §10.5 (eq. 10.18), where $f$ is half the log-odds; this page uses the first convention throughout.
- **Hinge**: $\max(0, 1 - m)$, the loss of the [[support-vector-machines|support vector machine]]: the soft-margin machine is the minimizer of the hinge loss plus a ridge penalty (Hastie et al., 2009, §12.3.2, eq. 12.25; James et al., 2021, §9.5). It is exactly zero once a case is on the correct side with margin at least 1, so well-classified cases have no influence on the fit.
- **Exponential**: $e^{-m}$. AdaBoost is equivalent to forward stagewise additive modeling with this loss (Hastie et al., 2009, §10.4, eq. 10.8); [[boosting|Boosting]] derives it.
- **Squared**: $(\tilde{y} - f)^2 = (1 - m)^2$, since $\tilde{y}^2 = 1$: least squares applied to the $\pm 1$ labels.

{{figure: margin-losses.svg | Training losses as functions of the margin m = y f(x), with labels coded +1 and -1. The four training losses pass through 1 at m = 0; the logistic loss is divided by ln 2 to do so. Hinge, logistic and exponential losses fall as the margin grows; the exponential loss rises steeply for badly misclassified cases. Squared loss rises again for m > 1, penalizing cases that are classified correctly with confidence.}}

The shapes bear on how each method treats the training cases. The hinge, logistic and exponential losses never increase with the margin: the logistic and exponential losses always prefer a case classified more confidently, the hinge loss only until its margin reaches 1. The squared loss rises again past $m = 1$: it places growing weight on cases classified correctly with growing certainty, and so lessens the relative influence of the misclassified ones. Hastie et al. (2009, §10.6) conclude that squared-error loss "is not a good surrogate for misclassification error". For large negative margins, the hinge and logistic losses grow linearly while the exponential loss grows exponentially. Hastie et al. (2009, §10.6) argue that the exponential loss therefore concentrates its influence on badly misclassified cases, while the logistic loss spreads it more evenly and is "far more robust in noisy settings where the Bayes error rate is not close to zero, and especially in situations where there is misspecification of the class labels in the training data"; they add that AdaBoost's performance "has been empirically observed to dramatically degrade in such situations". [[boosting|Boosting]] reports the degradation on simulated data: with 20% of the training labels flipped, AdaBoost's median test error over 20 training sets fell to 0.146 at 69 rounds and climbed to 0.199 by 1,000. Of the margin losses, this page trains only with the logistic loss, so the contrast between the losses on mislabeled data is Hastie et al.'s argument and was not measured here. [[support-vector-machines|Support Vector Machines]] does compare two of the losses on one simulated problem: a straight line fitted by the hinge loss erred less than one fitted by the logistic loss, 0.2648 against 0.2907 on average for the tuned fits, and less on all 30 training sets.

What each loss estimates differs too. Minimized over all possible functions, given the true probability $P = \Pr(\tilde{y} = 1 \mid x)$, the logistic loss is minimized by the log-odds $\ln[P/(1 - P)]$, the squared loss by $2P - 1$ and the hinge loss by $\operatorname{sign}(P - 1/2)$ (Hastie et al., 2009, Table 12.1), and the exponential loss by half the log-odds (§10.5, eq. 10.16). [[empirical-risk-minimization|Empirical Risk Minimization]] proves all four as its Proposition 2, and Worked problem 1 below derives them at $P = 0.7$. All four minimizers have the sign of $P - 1/2$, the sign the Bayes classifier uses. Bartlett, Jordan and McAuliffe (2006, §2.2, Definition 1) call a loss **classification-calibrated** when, for every $P \ne 1/2$, the smallest expected loss over scores of the wrong sign or zero exceeds the smallest over all scores. They prove that this holds exactly when, for every distribution of the data, any sequence of score functions whose expected surrogate loss approaches its minimum has an error rate approaching the Bayes error rate, and, for a convex loss, exactly when the loss is differentiable at $m = 0$ with negative slope there (§2.3, Theorems 3 and 4). All four losses qualify: each is convex, with slope $-1/2$, $-1$, $-2$ and $-1$ at zero for the logistic, exponential, squared and hinge losses. Only the first three recover the probability itself, because each of their minimizers is an increasing function of $P$ that can be inverted. The hinge loss estimates only which class is more likely; the caption of Hastie et al.'s Table 12.1 says that it "estimates the mode of the posterior class probabilities". That is why a support vector machine's scores are not probabilities. Probabilities then need a separate calibration step, such as Platt scaling, which fits a logistic curve $1/(1 + e^{-(af + b)})$ to the scores on held-out data (Guo, Pleiss, Sun and Weinberger, 2017, §4.1).

Convexity is the other reason these surrogates are used. The logistic, hinge, exponential and squared losses are convex functions of the margin; the margin of a linear model is a linear function of its coefficients; a convex function of a linear function is convex, and so is a sum of convex functions and a ridge penalty (Boyd and Vandenberghe, 2004, §§3.2.1–3.2.2). So the training objective of a linear model under any of the four losses is convex, and every local minimum of a convex objective is a global one (Boyd and Vandenberghe, 2004, §4.2.2). Convexity does not promise that a minimum exists: the unpenalized 30-feature logistic model's objective has none, because its training data are separated. The 0-1 loss is not convex, and the argument does not apply to it.

## Terms used on this page

- **Loss function**: a charge for each case, computed from the prediction and the outcome; its average over cases scores a model.
- **Error rate**: the average 0-1 loss, one minus accuracy.
- **Surrogate loss**: a convex loss minimized in place of the 0-1 loss.
- **Absolute loss**: $|y - p|$ for a predicted probability $p$ and outcome $y \in \{0, 1\}$.
- **Brier score**: the average squared loss $(y - p)^2$, in the one-class form used by scikit-learn.
- **Log loss** (cross-entropy): $-\ln$ of the probability given to the outcome that occurred.
- **Proper, strictly proper**: a loss whose expected value is minimized by reporting the true probability; strictly, when that report is the only minimizer.
- **Skill score**: $1 - L_{\text{model}}/L_{\text{baseline}}$, a loss relative to a reference forecast on the same cases.
- **Separation**: training data that some combination of the features divides perfectly, so that the logistic likelihood has no maximum.
- **Margin**: $\tilde{y} f(x)$, the score signed by the class, with classes coded $+1$ and $-1$.
- **Hinge loss**: $\max(0, 1 - m)$, the training loss of the support vector machine.
- **Classification-calibrated**: a loss whose minimizer over all scores always has the sign of $P - 1/2$, in the strict form of Bartlett, Jordan and McAuliffe.
- **Platt scaling**: a logistic curve fitted to a classifier's scores to turn them into probabilities.
- **Temperature scaling**: division of every logit by one number, the temperature, chosen on held-out data; for two classes, Platt scaling with the intercept fixed at zero.

## Worked problems

The three problems extend the page on the three-feature logistic model and its 190 test masses. The script's review-pass block and its block of page values assert every number in them.

**Problem 1 (what each margin loss estimates).** At an input where the true probability of malignancy is $P = 0.7$, find the score $a$ that minimizes the expected logistic, exponential, squared and hinge losses, and say what each minimizer tells a user of the model.

*Solution.* Given $P$, the expected loss of the score $a$ is $C(a) = P\,\phi(a) + (1 - P)\,\phi(-a)$, since a malignant case has margin $a$ and a benign one $-a$.

- *Logistic*, $\phi(m) = \ln(1 + e^{-m})$: $C'(a) = -P/(1 + e^{a}) + (1 - P)/(1 + e^{-a})$. Multiplying by $(1 + e^{a})$ and using $(1 + e^{a})/(1 + e^{-a}) = e^{a}$ gives $-P + (1 - P)e^{a} = 0$, so $a^{*} = \ln[P/(1 - P)] = 0.8473$, the log-odds. The minimum is $0.6109$, the entropy of a 0.7 event in nats.
- *Exponential*, $\phi(m) = e^{-m}$: $C'(a) = -P e^{-a} + (1 - P)e^{a} = 0$ gives $e^{2a} = P/(1 - P)$, so $a^{*} = \tfrac{1}{2}\ln[P/(1 - P)] = 0.4236$, half the log-odds. The minimum is $2\sqrt{P(1 - P)} = 0.9165$.
- *Squared*, $\phi(m) = (1 - m)^2$: $C(a) = P(1 - a)^2 + (1 - P)(1 + a)^2$, with $C'(a) = 2(a - (2P - 1))$, so $a^{*} = 2P - 1 = 0.4$.
- *Hinge*, $\phi(m) = \max(0, 1 - m)$: $C$ is piecewise linear. On $[-1, 1]$ it equals $P(1 - a) + (1 - P)(1 + a) = 1 + a(1 - 2P)$, which falls with $a$ because $P > 1/2$; outside $[-1, 1]$ it only rises. So $a^{*} = 1$, with $C(1) = 2(1 - P) = 0.6$.

A numerical minimization in the script agrees with each closed form to four decimals. Each of the first three minimizers is an increasing function of $P$, so it can be inverted: the logistic score gives $P$ directly, the exponential score after doubling, the squared score as $(a + 1)/2$. The hinge minimizer is $+1$ for every $P > 1/2$, so a score trained by the hinge loss can say which class is more likely but not by how much. That is the exact content of the statement in the section on the margin view that a support vector machine needs a separate calibration step.

**Problem 2 (what the baseline's scores measure).** The prevalence-only model predicts 0.372 (the training share, $141/379$) for every test mass, and its test scores are a Brier score of 0.2340 and a log loss of 0.6609. Split each into a part no constant prediction could avoid and a part due to the constant being wrong.

*Solution.* With a fraction $q = 71/190$ of the test masses malignant and a constant forecast $r$, the Brier score is $q(1 - r)^2 + (1 - q) r^2$. Expanding and regrouping,

$$q(1 - r)^2 + (1 - q) r^2 = q(1 - q) + (q - r)^2.$$

The first term, 0.2340, is the score of the best constant, $r = q$; the second, $(71/190 - 141/379)^2 = 2.7 \times 10^{-6}$, is the price of using the training share. The log loss splits the same way, as the entropy of the test labels plus a Kullback–Leibler divergence:

$$-q \ln r - (1 - q)\ln(1 - r) = \underbrace{-q \ln q - (1 - q)\ln(1 - q)}_{0.6609} + \underbrace{q \ln\frac{q}{r} + (1 - q)\ln\frac{1 - q}{1 - r}}_{5.8 \times 10^{-6}}.$$

So the baseline scores are, to four decimals, the irreducible uncertainty of a 37% event. A skill score of 0.691 by the Brier score, as for the three-feature model, says that the features remove 69% of that uncertainty. The same decomposition, applied within bins of predicted probability rather than to one constant, gives the uncertainty, resolution and reliability terms that [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] proves for any proper score.

**Problem 3 (the hinge loss has no natural scale for a probability model).** Score masses A, B and C of the section on losses on probabilities by the hinge loss of their log-odds, then multiply all 190 test scores by a constant $c$ and recompute the mean hinge loss and the mean log loss. What changes, and what does not?

*Solution.* The margins are the log-odds signed by the class: A (benign, $p = 0.3327$) has $m = +0.6958$; B (malignant, $p = 0.9518$) has $m = +2.9837$; C (malignant, $p = 0.3579$) has $m = -0.5847$. Their hinge losses are $1 - 0.6958 = 0.3042$, 0 and $1 + 0.5847 = 1.5847$: A is classified correctly and still charged, because its margin is below 1. Over all 190 masses, the table gives both means at six scales, rounded to four decimals:

| Scale $c$ | 0.25 | 0.5 | 1 | 2 | 4 | 8 |
|---|---|---|---|---|---|---|
| Mean hinge loss | 0.2777 | 0.2390 | 0.2878 | 0.4283 | 0.7485 | 1.4040 |
| Mean log loss | 0.3248 | 0.2409 | 0.2453 | 0.3703 | 0.6781 | 1.3239 |

Multiplying by a positive $c$ changes no sign, so all six columns make the same 17 errors, yet the mean hinge loss runs from 0.2390 to 1.4040, a factor of almost six. The hinge loss measures distance from the boundary in units fixed by the score's scale. A support vector machine fixes that scale through its penalty on the coefficients, but a score from another model has no such anchor, so its hinge loss is not a measure of its quality. The log loss also changes with $c$, but for a reason: rescaling the log-odds changes the claimed confidence, and log loss is a proper score for it. On the test masses it is smallest at $c = 0.69$ (log loss 0.2300). That scale was chosen on the test masses themselves, so 0.2300 is an optimistic bound on what rescaling achieves there, not an honest test result; a scale chosen on the training masses was not tried here. A best scale below 1 is consistent with the unpenalized three-feature model being somewhat overconfident on new masses. Fitting $c$ on held-out data is the one-parameter recalibration known as temperature scaling, with $c$ in the role of one over the temperature; Guo et al. (2017, §4.2) choose the temperature by minimizing the log loss on a validation set, and [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] develops it.

## What minimizing a loss makes a model report

Each loss on this page can be judged by what minimizing it, in expectation, makes a forecaster or a fitting method report. The Brier score and log loss make it report the true probability. The absolute loss makes it report 0 or 1, and on the 190 test masses rounding the three-feature model's probabilities lowered its absolute loss from 0.1211 to 0.0895. Among the training losses, minimized over all functions, the logistic, exponential and squared losses make the score an increasing function of the probability, from which the probability can be read back, and the hinge loss makes it report only the likelier class. The 0-1 loss charges only for the side of the cutoff, and gives a fitting method no gradient to follow. The two strictly proper losses still differ on confident errors: log loss charged the unpenalized 30-feature model 166.9 for one mass, and on these 190 masses that unbounded charge left its higher average log loss not significantly different from the baseline's by a paired test over the masses (p = 0.28), although the model had the lower log loss on 174 of them. In that model's log-loss comparisons with the penalized and the three-feature models, where the same mass carries most of each difference, the paired t-test and the sign-flip test disagreed.

[[regression-loss-functions|Loss Functions for Regression]] makes the same comparison for numerical outcomes, where the mean, the median and the quantiles are the best constants under squared, absolute and pinball loss. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] proves the McCarthy–Savage characterization of every proper scoring rule by a convex function and splits any proper score into uncertainty, resolution and reliability. [[empirical-risk-minimization|Empirical Risk Minimization]] proves what each margin loss minimizes and reports when a small surrogate risk forces a small error rate. [[support-vector-machines|Support Vector Machines]] trains with the hinge loss and adds probabilities afterward, and [[boosting|Boosting]] derives AdaBoost from the exponential loss. [[cross-validation|Cross-Validation]] estimates any of these losses on data a model has not seen, the log loss among them.

## In Python

```python
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

data = load_breast_cancer()
X, y = data.data, 1 - data.target                 # malignant = 1
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=1/3, stratify=y, random_state=742)

model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_tr, y_tr)   # L2, C = 1
p = model.predict_proba(X_te)[:, 1]

print(log_loss(y_te, p))                  # 0.1087
print(brier_score_loss(y_te, p))          # 0.0327
print(np.mean(np.abs(y_te - p)))          # 0.0679, absolute loss (not proper)

baseline = np.full(len(y_te), y_tr.mean())
print(log_loss(y_te, baseline), brier_score_loss(y_te, baseline))   # 0.6609, 0.2340
```

Both functions take probabilities, the second column of `predict_proba`, not 0/1 predictions. In scikit-learn 1.6.1, `log_loss` clips probabilities to $[\epsilon, 1 - \epsilon]$ with $\epsilon$ the machine epsilon of their type, so for models that produce extreme probabilities the exact log loss is better computed from the log-odds: for a logistic model, `np.logaddexp(0, -m)` with `m` the margin, the output of `decision_function` signed by the class, which is finite for any score. The snippet and the script ran under scikit-learn 1.6.1 with Python 3.13. Every number in this article not credited to a source or another page, including the exact log losses of the unpenalized model and naive Bayes and the paired tests, is computed and asserted by `tools/experiments/data-science/classification-loss-functions.py` in the site's repository.

## References

- Bartlett, P. L., Jordan, M. I., and McAuliffe, J. D. (2006). Convexity, classification, and risk bounds. *Journal of the American Statistical Association*, 101(473), 138–156. Authors' preprint of 1 July 2005; section and theorem numbers follow it.
- Boyd, S., and Vandenberghe, L. (2004). *Convex Optimization*. Cambridge University Press.
- Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review*, 78(1), 1–3. Cited from Gneiting and Raftery (2007).
- Gneiting, T., and Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *Journal of the American Statistical Association*, 102(477), 359–378.
- Guo, C., Pleiss, G., Sun, Y., and Weinberger, K. Q. (2017). On calibration of modern neural networks. In *Proceedings of the 34th International Conference on Machine Learning*, PMLR 70 (pp. 1321–1330).
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Corrected 12th printing (2017).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Corrected printing of June 2023.
- scikit-learn developers (2025). log_loss and brier_score_loss, `sklearn/metrics/_classification.py`. *scikit-learn 1.6.1*, source code. Read in the installed package on 24 December 2026.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
