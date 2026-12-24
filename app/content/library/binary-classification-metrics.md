---
title: Binary Classification Metrics
summary: How to judge a classifier that says yes or no, worked on a three-feature logistic regression for 190 held-out breast masses and on the 23 Challenger flights. The confusion matrix and its rates read in two directions; choosing a cutoff by Youden's index or by the costs of the two errors, and why the cost rule needs accurate probabilities; the ROC curve, with the proof that its area is the share of correctly ordered pairs; how prevalence changes precision but not the ROC curve; and calibration tested bin by bin, where naive Bayes ranks the masses about as well as the logistic model but states extreme probabilities.
tags: data science, classification, evaluation, ROC curve, AUC, calibration, class imbalance
parent: evaluating-model-performance
---

On 190 held-out masses from the Wisconsin breast-biopsy data (37.4% malignant), a three-feature logistic regression at the cutoff 0.5 has sensitivity 0.831, specificity 0.958 and precision 0.922. For accurate probabilities the cheapest cutoff is the cost of a false alarm over the sum of both costs: 1/11 when a miss costs ten false alarms. On the test masses it cost 84, against 81 for the cutoff that maximizes Youden's index on the training masses (a difference resting on 14 masses, not tested). Separately, the model's probabilities between 0.01 and 0.1 were too low (6 cancers among 35 masses, 1.4 expected; exact p = 0.027 after Holm's correction over six bins). The ROC curve's area is the probability that a random positive outscores a random negative, ties counting half. Precision depends on prevalence and the ROC curve does not: at 1% prevalence, precision would be 0.167. A Gaussian naive Bayes on all 30 features ranks the masses about as well as the three-feature logistic model (AUC 0.974 against 0.964; paired bootstrap 95% interval for the difference −0.013 to 0.033) but makes 15 of its 18 errors with probabilities below 0.01 or above 0.99. Limits: one split of 569 aspirated masses; illustrative costs; the 1% figure assumes unchanged behavior within each class.

A fine-needle aspirate draws a few cells from a breast mass, and a digitized image of them yields measurements of the cell nuclei: their size, the variation in their gray levels, the smoothness of their outlines. A logistic regression on three of those measurements turns them into a probability that the mass is malignant. The probability is not yet a decision. To act on it, the probability is compared with a **cutoff**, and every choice of cutoff trades one kind of mistake for another. At the cutoff 0.5, on 190 masses the model never saw, it tells the patients with 12 of the 71 cancers that their mass looks benign, and it sends the patients with 5 of the 119 benign masses for further procedures. Moving the cutoff changes both numbers, and no cutoff makes both zero.

**Binary classification metrics** are the numbers that summarize how a two-class classifier's outputs compare with the truth on cases it was not fitted to. They answer three different questions: how often each kind of decision is right at a fixed cutoff, how well the scores put the positive cases ahead of the negative ones across all cutoffs, and whether the probabilities themselves can be believed. A classifier can do well on one question and badly on another, as the logistic model and naive Bayes do on the same masses, so a single number never settles all three.

This page assumes logistic regression as [[logistic-regression|Logistic Regression]] fits it, the Bayes classifier of [[introduction-to-supervised-learning|Introduction to Supervised Learning]], and the held-out test set of [[training-validation-and-test-sets|Training, Validation, and Test Sets]]. It is the site's home of the confusion matrix for classifiers, the rates read from it, cutoffs chosen by Youden's index or by costs, the ROC curve and its area for classifiers, the precision-recall curve under changing prevalence, and the reliability diagram as a check of a classifier's probabilities. Precision, recall and F1 for text classification, with micro- and macro-averaging, are treated in [[classification-evaluation|Evaluating Classifiers]] in the Information Retrieval collection; the same ideas for a medical test, in [[roc-curves-for-diagnostic-tests|ROC Curves for Diagnostic Tests]] and [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]]; the uncertainty of a score measured on a test set, in [[statistics-of-model-evaluation|Statistics of Model Evaluation]]. The page follows James, Witten, Hastie and Tibshirani (2021, §4.4.2), Fawcett (2006), Elkan (2001), Saito and Rehmsmeier (2015) and Niculescu-Mizil and Caruana (2005).

## The breast biopsy data and the logistic model

The Breast Cancer Wisconsin (Diagnostic) data describe 569 fine-needle aspirates of breast masses, 212 from malignant masses and 357 from benign ones, each with 30 features computed from a digitized image of the cell nuclei: ten measurements of each nucleus, summarized over the image by their mean, their standard error and their "worst" value, the mean of the three largest (Wolberg, Mangasarian, Street and Street, 1993, in the description shipped with scikit-learn, which gives Street, Wolberg and Mangasarian, 1993, as the source of the features). The positive class here is **malignant**, coded 1. scikit-learn codes malignant as 0, so the labels are flipped before use.

The masses were split at random, keeping the proportion of malignant cases equal in both parts (a stratified split, seed 742), into 379 for training (141 malignant) and 190 for testing (71 malignant, a prevalence of 37.4%). Every measure on this page is computed on the 190 test masses unless it says otherwise. A logistic regression, fitted by maximum likelihood without a penalty as in [[logistic-regression|Logistic Regression]], uses three features, each standardized to mean 0 and standard deviation 1 on the training masses. In the dataset's own definitions:

- **mean radius** is the mean distance from the center of a nucleus to points on its outline;
- **mean texture** is the standard deviation of the gray-scale values;
- **mean smoothness** is the local variation in radius lengths.

The fitted log-odds of malignancy are $-1.2821 + 5.0718\,z_{\text{radius}} + 2.1145\,z_{\text{texture}} + 2.5424\,z_{\text{smoothness}}$, where each $z$ is a standardized feature. Larger, more variable and less smooth nuclei raise the probability of malignancy. Three features are deliberately few, so that the model makes enough errors to study: 17 of the 190 test masses are misclassified at the cutoff 0.5. With all 30 features and an L2 penalty, [[classification-loss-functions|Loss Functions for Classification]] reports a test accuracy of 0.958 on the same split. The numbers on this page come from the script `tools/experiments/data-science/binary-classification-metrics.py` (scikit-learn 1.6.1); rates are rounded to three decimals.

## The confusion matrix

A classifier's decisions on the 190 test masses at the cutoff 0.5 fall into four cells:

| | Predicted malignant | Predicted benign | Total |
|---|---|---|---|
| **Malignant** | 59 (true positives, TP) | 12 (false negatives, FN) | 71 |
| **Benign** | 5 (false positives, FP) | 114 (true negatives, TN) | 119 |
| **Total** | 64 | 126 | 190 |

This table is the **confusion matrix**. The diagonal holds the correct decisions and the off-diagonal cells the two kinds of error. A false positive is a false alarm, a benign mass called malignant; a false negative is a miss, a cancer called benign. The two errors have different consequences here, which is why the four counts matter and not only how many decisions are correct.

The layout is a convention, and conventions differ. This table puts the true class in rows and the positive class first. scikit-learn's `confusion_matrix` also puts true classes in rows, but orders the classes by label, so with malignant coded 1 the benign row and column come first. James et al. (2021, Table 4.6) put the *predicted* class in rows. A confusion matrix is read from its labels, never from its position.

## Rates conditioned on the truth and on the prediction

The common measures of a classifier's decisions are ratios of cells in the confusion matrix, and they divide into two families according to what they condition on: the true class or the prediction. James et al. (2021, §4.4.2 and Table 4.7) make the distinction by denominators: the true and false positive rates divide by the number of cases in each true class, the predictive values by the number of cases given each prediction. The values below are for the logistic model on the 190 test masses at the cutoff 0.5.

**Conditioning on the true class** answers: of the masses that are malignant (or benign), what did the classifier say?

- **Sensitivity**, also called **recall** or the **true positive rate** (TPR), is $\mathrm{TP}/(\mathrm{TP} + \mathrm{FN}) = 59/71 = 0.831$. The classifier finds 83.1% of the cancers.
- **Specificity**, or the **true negative rate**, is $\mathrm{TN}/(\mathrm{TN} + \mathrm{FP}) = 114/119 = 0.958$. It clears 95.8% of the benign masses.
- The **false positive rate** (FPR) is $1 - \text{specificity} = 5/119 = 0.042$, and the false negative rate is $1 - \text{sensitivity} = 0.169$.

**Conditioning on the prediction** answers: when the classifier says malignant (or benign), how often is it right?

- **Precision**, or **positive predictive value** (PPV), is $\mathrm{TP}/(\mathrm{TP} + \mathrm{FP}) = 59/64 = 0.922$.
- **Negative predictive value** (NPV) is $\mathrm{TN}/(\mathrm{TN} + \mathrm{FN}) = 114/126 = 0.905$.

The distinction is more than terminology. Sensitivity and specificity each use one row of the matrix, the cases of one true class, so they describe the classifier's behavior on each class separately and do not change when the classes are mixed in other proportions, as long as that behavior stays the same. Precision and NPV each use one column, which mixes cases from both classes, so they do change: the section on prevalence below shows precision falling from 0.922 to 0.167 when the same classifier meets a population where cancer is rarer. James et al. (2021, §4.4.2) note that medicine and biology describe a classifier or screening test by its sensitivity and specificity, and [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]] shows the predictive values of a medical test changing with the population tested. Text classification reports precision and recall instead, which leave out the true negatives; [[classification-evaluation|Evaluating Classifiers]] shows why: for a rare category nearly every document is a true negative, and accuracy then rewards a classifier that never says yes.

Three summaries combine the cells:

- **Accuracy** is $(\mathrm{TP} + \mathrm{TN})/N = 173/190 = 0.911$. A classifier that calls every mass benign scores 0.626, the share of benign masses, so the model's accuracy is read against that baseline rather than against zero.
- **Balanced accuracy**, the average of sensitivity and specificity, is $(0.831 + 0.958)/2 = 0.894$. It weights the two classes equally whatever their sizes. A classifier that ignores the input and calls a share $q$ of masses malignant at random has sensitivity $q$ and specificity $1 - q$ on average, so its balanced accuracy is 0.5.
- **F1**, the harmonic mean of precision and recall, is $2 \times 59/(2 \times 59 + 5 + 12) = 0.874$. Like precision and recall it leaves out the true negatives, the correctly cleared benign masses, which matter in a medical decision.

Each of these numbers answers a different question, and none determines the other cells. A report gives the confusion matrix, or enough rates to reconstruct it, with the class proportions.

## Choosing the cutoff

Lowering the cutoff makes the logistic model call more masses malignant. The number of true positives never falls, so sensitivity never falls, and specificity never rises. Precision has no such guarantee, because both its numerator and its denominator change. Lowering the cutoff past one test mass at a time (no two of the 190 probabilities are equal), precision stayed at 1 for the first 44 steps, through the 45 malignant masses that the model ranks above every benign one; after that it rose at each of the other 26 malignant masses and fell at each of the 119 benign ones. The table gives the four counts and the rates at seven cutoffs on the 190 test masses.

| Cutoff | TP | FP | FN | TN | Sensitivity | Specificity | Precision | Accuracy |
|---|---|---|---|---|---|---|---|---|
| 0.05 | 68 | 29 | 3 | 90 | 0.958 | 0.756 | 0.701 | 0.832 |
| 0.10 | 65 | 22 | 6 | 97 | 0.915 | 0.815 | 0.747 | 0.853 |
| 0.20 | 64 | 15 | 7 | 104 | 0.901 | 0.874 | 0.810 | 0.884 |
| 0.30 | 64 | 11 | 7 | 108 | 0.901 | 0.908 | 0.853 | 0.905 |
| 0.50 | 59 | 5 | 12 | 114 | 0.831 | 0.958 | 0.922 | 0.911 |
| 0.70 | 52 | 4 | 19 | 115 | 0.732 | 0.966 | 0.929 | 0.879 |
| 0.90 | 46 | 2 | 25 | 117 | 0.648 | 0.983 | 0.958 | 0.858 |

{{figure: cutoffs.svg | Sensitivity, specificity and precision on the 190 test masses as the cutoff moves from 0 to 1. Lowering the cutoff below 0.5 buys sensitivity with specificity: at 0.3 the classifier finds 64 of the 71 cancers instead of 59, at the cost of 6 more false alarms.}}

Nothing makes 0.5 special. A cutoff of 0.5 assigns each case to its more probable class, which is the Bayes classifier of [[introduction-to-supervised-learning|Introduction to Supervised Learning]]: it minimizes the expected number of errors when the probabilities are accurate and the two errors cost the same. James et al. (2021, §4.4.2) make the same point for a credit-default classifier and conclude that the choice of threshold "must be based on domain knowledge, such as detailed information about the costs associated with default". Two ways of choosing a different cutoff are common: one weighs the two error rates equally, the other weighs the two errors by their costs.

**Youden's index.** Youden's index (Youden, 1950) is the largest value over all cutoffs of $J = \text{sensitivity} + \text{specificity} - 1$, and the cutoff that reaches it is the best cutoff when sensitivity and specificity are given equal weight (Ruopp, Perkins, Whitcomb and Schisterman, 2008, §1). From the definition, $J$ is 0 for a classifier that ignores its input, whose sensitivity and specificity add to 1, and 1 for a perfect one. [[roc-curves-for-diagnostic-tests|ROC Curves for Diagnostic Tests]] uses the index to choose a cut-off for HbA1c. Maximizing $J$ treats a missed cancer and a false alarm as equally serious *as rates*: one percentage point of sensitivity is worth one of specificity. The cutoff is chosen on the training masses, not the test masses, so that the test results stay an honest estimate. On the 379 training masses the largest $J$ is 0.892 (sensitivity 0.950, specificity 0.941). One range of cutoffs reaches it, those above 0.3014 and up to 0.3128, and scikit-learn's `roc_curve` reports it by its upper end, 0.3128; no test mass has a probability in that range, so every cutoff in it gives the same test results. Applied to the test masses, the cutoff 0.3128 gives sensitivity 0.901 and specificity 0.908 (64 true positives, 11 false positives, 7 false negatives). The cutoff comes from one split; how far it would move under other splits was not measured here.

**Costs.** Suppose a false negative costs $c_{\mathrm{FN}}$ and a false positive $c_{\mathrm{FP}}$, in any common unit, and correct decisions cost nothing. For a mass with probability $p$ of malignancy, calling it malignant has expected cost $(1 - p)\,c_{\mathrm{FP}}$, the chance it is benign times the cost of a false alarm, and calling it benign has expected cost $p\,c_{\mathrm{FN}}$. Calling it malignant is cheaper when $p\,c_{\mathrm{FN}} > (1 - p)\,c_{\mathrm{FP}}$, that is, when

$$p > \frac{c_{\mathrm{FP}}}{c_{\mathrm{FP}} + c_{\mathrm{FN}}}.$$

In words: call the mass malignant when its probability exceeds the cost of a false alarm divided by the sum of the two costs. Elkan (2001, §1, eq. 2) derives the general form, with costs for correct decisions too, as the threshold for optimal decisions when the probabilities are correct. Equal costs give 0.5. If a missed cancer is judged ten times as costly as an unnecessary follow-up, the cutoff is $1/11 = 0.091$. On the test masses, with a false positive costing 1 and a false negative 10, the total cost is 125 at the cutoff 0.5 (5 false positives and 12 false negatives), 84 at 0.091 (24 and 6) and 81 at Youden's 0.3128 (11 and 7).

The cost-based cutoff did no better here than Youden's, which ignores costs. The two cutoffs differ on 14 test masses, 13 benign and 1 malignant, so the comparison rests on a handful of cases and no test of it was run. The cost formula assumes accurate probabilities, and on the test masses the logistic model's probabilities between 0.01 and 0.1 were too low: among the 35 test masses given probabilities in that range, 6 were malignant (17%), against an average predicted probability of 4%, or 1.4 cancers expected. The section on calibration below tests that gap. The site's reading is that this miscalibration is why the cutoff 0.091, which lies in that range, misses cancers that a lower cutoff would catch; recalibrating the probabilities on the training masses and applying the cost rule again would test the reading, and was not done here. For naive Bayes, whose probabilities are usually too extreme while its ranking of examples tends to be correct, Elkan (2001, §4.1) suggests determining the threshold empirically rather than from the formula. The lowest cost on the test masses in hindsight is 44, reached by one range of cutoffs, which ends at 0.0175. Because that cutoff was found by searching the masses it is scored on, 44 is the best any cutoff could do on these 190 masses, not an estimate of the cost on new ones.

Which costs to use is not a statistical question. For a diagnostic test, the costs of a missed cancer and of an unnecessary biopsy are clinical and personal judgments. What the statistics can do is make the consequences of each cutoff visible.

## ROC curves and AUC

The ROC curve shows every cutoff at once. Each cutoff gives one pair of rates, a true positive rate and a false positive rate, and plotting the true positive rate against the false positive rate for every possible cutoff traces the **receiver operating characteristic** (ROC) curve. The name is historic and "comes from communications theory" (James et al., 2021, §4.4.2). The curve starts at $(0, 0)$, where the cutoff is above every score and nothing is called positive, and ends at $(1, 1)$, where everything is. A classifier that ignores its input moves along the diagonal, and a perfect one goes straight up the left edge to $(0, 1)$ and then across. Both axes condition on the true class, so the curve inherits the property of sensitivity and specificity: it does not depend on the proportion of positives (Fawcett, 2006, §4.2).

### The Challenger flights by hand

The 23 shuttle flights before the Challenger accident (Draper, 1993), analyzed in [[logistic-regression|Logistic Regression]], give an ROC curve small enough to compute by hand. Seven flights had O-ring distress (at 53, 57, 58, 63, 70, 70 and 75 °F) and sixteen did not (66, 67, 67, 67, 68, 69, 70, 70, 72, 73, 75, 76, 76, 78, 79 and 81 °F). The fitted model ranks flights by temperature, colder meaning riskier, so each cutoff amounts to "flag every flight at or below $t$ °F". The table lists the points where the curve turns; the script prints all sixteen cutoffs.

| Flag at or below | TP | FP | TPR | FPR |
|---|---|---|---|---|
| (none) | 0 | 0 | 0 | 0 |
| 63 °F | 4 | 0 | 0.571 | 0 |
| 66 °F | 4 | 1 | 0.571 | 0.063 |
| 69 °F | 4 | 6 | 0.571 | 0.375 |
| 70 °F | 6 | 8 | 0.857 | 0.500 |
| 73 °F | 6 | 10 | 0.857 | 0.625 |
| 75 °F | 7 | 11 | 1 | 0.688 |
| 81 °F | 7 | 16 | 1 | 1 |

Moving the cutoff from 53 to 63 °F adds one distress flight at a time, and the curve climbs the left edge to 4 of 7. Each cool flight without distress, from 66 to 69 °F, moves it right by 1/16. At 70 °F two distress flights and two without are tied, so the curve moves diagonally, up 2/7 and right 2/16 at once. Fawcett (2006, §5) draws tied scores the same way: the diagonal is the average of the orders in which the tied cases could have been ranked.

### The area under the curve as a share of pairs

The **area under the curve** (AUC) has a direct meaning: it is the probability that a randomly chosen positive case receives a higher score than a randomly chosen negative case, with ties counted as one half. Fawcett (2006, §7) states the equivalence for classifiers and relates it to the Wilcoxon rank test, citing Hanley and McNeil (1982). The proof is a count of trapezoids. Let there be $N_+$ positive and $N_-$ negative cases, and lower the cutoff through the distinct score values one at a time. At a value $v$ shared by $a$ positives and $b$ negatives, the curve runs in a straight line from $(x, y)$ to $(x + b/N_-,\; y + a/N_+)$, where $y N_+$ is the number of positives scored above $v$. The area under that segment is a trapezoid of width $b/N_-$ and mean height $y + a/(2N_+)$:

$$\frac{b}{N_-}\Bigl(y + \frac{a}{2N_+}\Bigr) = \frac{1}{N_+ N_-}\Bigl(b \cdot yN_+ + \tfrac{1}{2}\, a b\Bigr).$$

The bracket pairs each of the $b$ negatives at $v$ with every positive scored above it, counting 1, and with each of the $a$ positives tied with it, counting one half. Summing over all values of $v$ meets every positive-negative pair exactly once, at the score of its negative member, so the total area is the share of pairs in which the positive is scored higher, with ties counting one half. For the Challenger flights there are $7 \times 16 = 112$ pairs of a distress flight and a flight without. The four coldest distress flights are colder than all 16 others: 64 pairs. Each 70 °F distress flight is colder than 8 flights and tied with 2: $8 + 2 \times 0.5 = 9$ pairs each, 18 together. The 75 °F distress flight is colder than 5 and tied with 1: 5.5 pairs. The total is $64 + 18 + 5.5 = 87.5$, and

$$\mathrm{AUC} = \frac{87.5}{112} = 0.781,$$

the same value as the trapezoid area under the curve and as scikit-learn's `roc_auc_score`. In words: on 78.1% of the pairs, counting ties as half, the colder flight is the one that had distress. This count is the Mann–Whitney $U$ statistic divided by the number of pairs, which is why the AUC is also called the concordance or $c$ statistic. [[roc-curves-for-diagnostic-tests|ROC Curves for Diagnostic Tests]] proves the same identity for a screening test on NHANES adults and gives the AUC three standard errors, two from formulas and one from the bootstrap.

{{figure: roc.svg | Left: the ROC curve of the 23 Challenger flights, ranked by temperature, with three cutoffs labeled; the shaded area is the AUC, 0.781. Right: the logistic model on the 190 test masses, AUC 0.964, with the cutoffs 0.5, 0.31 (Youden, chosen on the training set) and 0.1 marked. The dotted diagonal is a classifier that ignores its input.}}

### The biopsy classifier's curve

On the 190 test masses the logistic model's AUC is 0.964: of the $71 \times 119 = 8{,}449$ malignant-benign pairs, 8,147 are ranked correctly, and no two masses share a probability. On the 379 training masses it is 0.987, higher, as a model's performance on its own training data usually is. Reading the curve at a fixed false positive rate is often more useful than its area: allowing at most 5% false positives, the best sensitivity on the test masses is 0.873, and at 10% it is 0.901.

Three properties of the AUC follow from what it counts:

- It depends only on how the scores **rank** the cases. Any increasing transformation of the scores, such as replacing probabilities by log-odds or by their squares, leaves every pair's order, and so the AUC, unchanged. The AUC therefore says nothing about whether the probabilities are accurate; Fawcett (2006, §4.1) puts it that ROC graphs "measure the ability of a classifier to produce good relative instance scores".
- It averages over **all** cutoffs, including ones no one would use. A classifier with the higher AUC can be worse in part of ROC space: in Fawcett's (2006, §7, Fig. 8a) example it is worse at false positive rates above 0.6. In screening the region that matters is the low false positive rates, so two curves are compared there, not only by their areas.
- It does not depend on the **proportion** of positives, because both axes condition on the true class. That is a strength when a classifier is compared across populations, and a weakness when the positives are rare, as the next section shows.

## Prevalence and class imbalance

Prevalence changes what a positive call means without changing the classifier. The **prevalence** $\pi$ is the proportion of positive cases in the population where the classifier is used. The test set has $\pi = 71/190 = 0.374$. Every mass in the data was aspirated, and the data say nothing about how often a mass is malignant in any other population. Sensitivity and specificity describe the classifier on each class. Precision does not, and Bayes' rule shows how it depends on prevalence. Among all cases, a fraction $\pi \cdot \text{sensitivity}$ are true positives and a fraction $(1 - \pi)(1 - \text{specificity})$ are false positives, so

$$\text{precision} = \frac{\pi \cdot \text{sensitivity}}{\pi \cdot \text{sensitivity} + (1 - \pi)(1 - \text{specificity})}.$$

For the NPV the same count runs over the negative calls. A fraction $(1 - \pi)\,\text{specificity}$ of all cases are true negatives and a fraction $\pi\,(1 - \text{sensitivity})$ are false negatives, so

$$\mathrm{NPV} = \frac{(1 - \pi)\,\text{specificity}}{(1 - \pi)\,\text{specificity} + \pi\,(1 - \text{sensitivity})}.$$

With $\pi = 71/190$, sensitivity $59/71$ and specificity $114/119$, the first formula gives exactly $59/64 = 0.922$ and the second $114/126 = 0.905$, the values read from the confusion matrix of the 190 test masses.

Suppose the logistic model, at the cutoff 0.5 with sensitivity 0.831 and specificity 0.958, were applied where malignancy is rarer. The rows below are hypothetical populations, and they assume that the classifier's behavior on malignant and on benign masses would carry over unchanged:

| Prevalence | Precision (PPV) | NPV | Per 10,000 masses: cancers found | False alarms | Cancers missed |
|---|---|---|---|---|---|
| 37.4% (test set) | 0.922 | 0.905 | 3,105 | 263 | 632 |
| 10% | 0.687 | 0.981 | 831 | 378 | 169 |
| 1% | 0.167 | 0.998 | 83 | 416 | 17 |

At a prevalence of 1%, five of every six masses the classifier flags are benign. Nothing about the classifier changed. The benign masses outnumber the malignant ones 99 to 1, so even a 4.2% false positive rate produces five times as many false alarms as true detections (416 against 83 per 10,000). At the same time the NPV approaches 1, so a negative result becomes very reassuring. This is the base-rate effect of screening tests, and the reason a classifier's predictive values are quoted for a stated population; [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]] shows the same effect for HbA1c screening at prevalences from 0.5% to 50%.

The same change of prevalence can be made in the test data themselves, by giving each benign test mass a weight that brings the prevalence down to 10% or 1%; at the cutoff 0.5 the reweighted precision equals the table's value at each prevalence. Over all cutoffs, the ROC curve and its AUC of 0.964 are unchanged, since both axes are computed within one class. The **precision-recall curve**, which plots precision against recall for every cutoff, changes a great deal:

{{figure: precision-recall-prevalence.svg | Precision against recall for the logistic model at three prevalences, obtained by reweighting the benign test masses; the ROC curve is identical in all three. Each dotted line is the precision of flagging every mass, equal to the prevalence. The model flags the 45 most suspicious masses with no false alarms at any prevalence; at 1% prevalence the next mass, its first false alarm, brings precision down to 0.43.}}

The area under the step-shaped precision-recall curve, the **average precision**, falls from 0.950 at the test-set prevalence to 0.854 at 10% and 0.690 at 1%. (scikit-learn 1.6.1 computes it as $\sum_n (R_n - R_{n-1}) P_n$, the precision at each cutoff weighted by the gain in recall, without interpolation.) Saito and Rehmsmeier (2015) argue that for imbalanced data the precision-recall plot is the more informative of the two. In their simulation, with 1,000 positives and either 1,000 or 10,000 negatives, one point of an ROC curve stands for 500 true positives with 160 false positives in the balanced sample and 1,600 in the imbalanced one, a difference the ROC plot does not show and precision does (Results and Discussion, "Simulation", Fig. 5). Neither plot is wrong. The ROC curve describes the classifier; the precision-recall curve describes the classifier in a particular population.

Imbalance affects more than the choice of plot:

- **Accuracy stops being informative.** At a prevalence of 1%, calling every mass benign is 99% accurate and finds no cancers. Sensitivity and specificity, or precision and recall, reported with the prevalence, do not hide this, as [[classification-evaluation|Evaluating Classifiers]] shows for rare text categories.
- **The cutoff should follow the costs, not stay at 0.5.** A calibrated classifier's probabilities average to the prevalence, so at 1% prevalence at most 2% of cases can have a probability of 0.5 or more (a share above 2% would by itself push the average past 0.01), and a cutoff of 0.5 calls few cases positive whatever the costs. The cost rule above says where the cutoff belongs.
- **Reweighting the training data moves the cutoff.** Elkan (2001, §2, Theorem 1) shows how to change the number, or the weight, of negative training examples so that a learner that decides at one probability threshold decides at another. scikit-learn's `class_weight='balanced'` gives each class equal total weight in the likelihood. Refitting the biopsy model this way raises its intercept by 0.5211, close to $\ln(238/141) = 0.5235$, the log of the ratio of benign to malignant training masses, and leaves the slopes almost unchanged (5.0718 becomes 4.9915 for radius). At the cutoff 0.5 the weighted model gives 62 true positives and 9 false positives on the test masses; the unweighted model at the cutoff 0.372, the training prevalence, gives 62 and 7. The weighted model ranks the masses almost identically (AUC 0.963). What changes is that its probabilities no longer estimate the chance of malignancy in the population it was trained on, which matters wherever they are used as probabilities. Elkan (2001, §5) concludes, from his analysis of Bayesian and decision-tree learners, that changing the class balance has little effect on the classifiers they learn, and recommends learning from the training set as given and then moving the threshold.

## Calibration

A classifier is **calibrated** if its probabilities mean what they say: among all cases given a probability near 0.3, about 30% turn out positive. Calibration is separate from ranking. A model can rank cases perfectly and still give probabilities that are too extreme, too timid or shifted, and the AUC cannot tell, because it uses nothing but the order.

The standard check is a **reliability diagram**: group cases by their predicted probability, and in each group compare the average prediction with the observed proportion of positives. A calibrated classifier's points lie near the diagonal. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] treats the diagram with the expected calibration error and the scores that reward calibration. With 190 test masses the groups are small, so the bins below are chosen to keep the extremes separate. The table compares the logistic model with a Gaussian **naive Bayes** classifier on all 30 features, standardized on the training masses (scikit-learn's `GaussianNB`), which treats the features as independent normal variables within each class:

| Predicted probability | Logistic: masses (malignant) | Logistic: mean predicted | Logistic: observed share | Naive Bayes: masses (malignant) | Naive Bayes: observed share |
|---|---|---|---|---|---|
| below 0.01 | 68 (0) | 0.001 | 0.000 | 119 (8) | 0.067 |
| 0.01 to 0.1 | 35 (6) | 0.040 | 0.171 | 1 (1) | |
| 0.1 to 0.5 | 23 (6) | 0.273 | 0.261 | 1 (1) | |
| 0.5 to 0.9 | 16 (13) | 0.719 | 0.813 | 2 (1) | |
| 0.9 to 0.99 | 17 (15) | 0.965 | 0.882 | 1 (1) | |
| 0.99 and above | 31 (31) | 0.999 | 1.000 | 66 (59) | 0.894 |

Naive Bayes has so few masses in the middle bins that their observed shares are not given.

A bin's departure from the diagonal can be tested exactly. If the model's probabilities are right, and the test masses are independent of each other and of the training masses, the number of cancers in a bin is a sum of independent yes-or-no outcomes with the bin's predicted probabilities, and its distribution follows by multiplying them out. The two-sided p-value below is twice the smaller tail of that distribution, and Holm's correction is applied within each model's six bins. For the logistic model, the 0.01 to 0.1 bin holds 6 cancers where 1.405 were expected (p = 0.004, 0.027 after the correction), and no other bin departs from its expected count beyond chance (nominal p-values 0.239 and above). For naive Bayes, the 119 masses below 0.01 were expected to hold 0.016 cancers and held 8, and the 66 above 0.99 were expected to hold 65.99 and held 59 (both p below $10^{-20}$).

{{figure: calibration.svg | Reliability diagrams on the 190 test masses, with point size and label showing the number of masses in each bin. Left: the logistic model's points lie near the diagonal except in the 0.01 to 0.1 bin, where 6 of 35 masses were malignant against 1.4 expected, the one bin whose departure is significant after Holm's correction. Right: naive Bayes puts 185 of 190 masses below 0.01 or above 0.99, yet 8 of the 119 masses it gives less than a 1% chance are malignant, and 7 of the 66 it gives more than 99% are benign.}}

The two classifiers rank the masses about equally well: the AUC is 0.974 for naive Bayes and 0.964 for the logistic model, a difference of 0.010 with a 95% interval from −0.013 to 0.033 (unstratified paired bootstrap over the 190 test masses, 2,000 resamples, seed 0; the interval treats both fitted models as fixed and leaves out the variation from refitting on other training masses), and their accuracies at 0.5 are 0.905 and 0.911. Their probabilities are very different. Naive Bayes is almost always certain: 97.4% of its probabilities are below 0.01 or above 0.99. Of its 18 errors, 15 were made with a probability below 0.01 or above 0.99; the logistic model made none of its 17 errors with that much confidence. Niculescu-Mizil and Caruana (2005, §4) find the same push toward 0 and 1 in naive Bayes and attribute it to "the unrealistic assumption that the attributes are conditionally independent given the class"; their experiments used eight binary classification problems (§3). Elkan (2001, §4.1) calls the inaccurate probabilities of naive Bayes "well-known", usually too extreme, while its ranking of examples tends to be correct. The site's reading for these masses is the same mechanism: many of the 30 features measure related things (radius, perimeter and area all measure size), so a classifier that multiplies their evidence as if it were independent counts the same evidence several times. No experiment here isolates it. [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] shows the overcounting with a duplicated feature and measures the extreme probabilities on text.

Poorly calibrated probabilities can be repaired without changing the ranking, by fitting an increasing map from scores to probabilities on data not used to fit the model. Platt scaling fits a logistic curve to the scores, as [[support-vector-machines|Support Vector Machines]] uses it to give a support vector machine probabilities; isotonic regression fits any increasing step function. Niculescu-Mizil and Caruana (2005) compare the two on ten learning methods. A sigmoid suits the distortion of maximum-margin methods; for naive Bayes, whose reliability diagrams have an inverted sigmoid shape, isotonic regression "is a better choice" (§4). Isotonic regression is less constrained and overfits small calibration sets: with fewer than about 200 to 1,000 calibration cases, Platt scaling did better for all nine methods in their learning curves, and with 1,000 or more isotonic regression was always as good or better (§5). In scikit-learn, `CalibratedClassifierCV` implements both. The library's note on [[language-models-mostly-know-what-they-know|Language Models (Mostly) Know What They Know]] applies reliability diagrams to the answers of language models.

## Terms used on this page

- **Cutoff**: the probability at or above which a case is called positive.
- **Confusion matrix**: the table of true positives (TP), false positives (FP), false negatives (FN) and true negatives (TN) at one cutoff.
- **Sensitivity** (recall, true positive rate): the share of positive cases called positive. **Specificity**: the share of negative cases called negative. **False positive rate**: one minus the specificity.
- **Precision** (positive predictive value): the share of positive calls that are correct. **Negative predictive value**: the share of negative calls that are correct.
- **Prevalence**: the share of positive cases in the population where the classifier is used.
- **Accuracy**: the share of all decisions that are correct. **Balanced accuracy**: the average of sensitivity and specificity. **F1**: the harmonic mean of precision and recall.
- **Youden's index**: the largest value, over all cutoffs, of sensitivity plus specificity minus 1 ($J$ at one cutoff).
- **ROC curve**: the true positive rate against the false positive rate over all cutoffs. **AUC**: the area under it, the share of positive-negative pairs ranked correctly, ties counting half.
- **Precision-recall curve**: precision against recall over all cutoffs. **Average precision**: the area under its step form.
- **Positive likelihood ratio**: sensitivity divided by the false positive rate.
- **Calibrated**: having probabilities that match the observed share of positives among cases given them. **Reliability diagram**: the plot of observed share against mean predicted probability, bin by bin.
- **Platt scaling** and **isotonic regression**: maps fitted from scores to probabilities, a logistic curve and an increasing step function.

## Worked problems

The problems extend the article on its two datasets, the 190 test masses and the 23 Challenger flights. The final blocks of the script assert the numbers in them, in exact fractions where the inputs are counts.

**Problem 1 (the prevalence at which a positive call becomes a coin flip).** At the cutoff 0.5 the logistic model has sensitivity $59/71$ and specificity $114/119$ on the test masses. Below what prevalence is a mass the classifier flags more likely benign than malignant?

*Solution.* Precision equals one half when the true positives equal the false positives, that is, when $\pi \cdot \text{sensitivity} = (1 - \pi)(1 - \text{specificity})$. Solving for $\pi$,

$$\pi^{*} = \frac{1 - \text{specificity}}{\text{sensitivity} + (1 - \text{specificity})} = \frac{5/119}{59/71 + 5/119} = \frac{355}{7{,}376} = 0.0481.$$

Below a prevalence of 4.8%, more than half of the flagged masses are benign; at 1% the precision is 0.167, as the prevalence table gives. The same condition can be read through odds: the posterior odds of malignancy after a positive call are the prior odds $\pi/(1 - \pi)$ times the **positive likelihood ratio** $\text{sensitivity}/(1 - \text{specificity}) = 7{,}021/355 = 19.78$ ([[likelihood-ratios-for-diagnostic-tests|Likelihood Ratios for Diagnostic Tests]] proves this odds form of Bayes' theorem). A positive call multiplies the odds by about 20, so it brings them to even only from prior odds of about 1 to 20, which is the threshold above. A classifier's likelihood ratios, unlike its predictive values, can be carried from one population to another, on the same assumption the prevalence table made: that its behavior within each class does not change.

**Problem 2 (why balanced class weights move the intercept by $\ln(238/141)$).** Refitting the logistic model with `class_weight='balanced'` raised the fitted intercept by 0.5211, close to $\ln(238/141) = 0.5235$, and the weighted model at the cutoff 0.5 behaved like the unweighted model at the cutoff 0.372. Derive both facts.

*Solution.* Weighting gives each malignant case the weight $w_1$ and each benign case $w_0$ in the log loss. At an input where the true probability of malignancy is $p$, a model that reports $q$ has expected weighted loss

$$-\,w_1\, p \ln q \;-\; w_0 (1 - p) \ln(1 - q).$$

Its derivative in $q$ is $-w_1 p / q + w_0 (1 - p)/(1 - q)$, which is zero at $q^{*} = w_1 p / [w_1 p + w_0 (1 - p)]$, and the loss is convex in $q$, so this is the minimum. In log-odds, $\ln[q^{*}/(1 - q^{*})] = \ln[p/(1 - p)] + \ln(w_1/w_0)$: weighting adds the constant $\ln(w_1 / w_0)$ to the log-odds at every input. scikit-learn's balanced weights are $n/(2 n_c)$ for a class with $n_c$ cases (documentation for 1.6.1), so $w_1 / w_0 = n_0 / n_1 = 238/141$, and the shift is $\ln(238/141) = 0.5235$. A logistic model with an intercept can make exactly this shift by changing only its intercept, which is why the slopes barely moved. The derivation describes the minimizer over all functions of the input; on 379 masses the best weighted logistic fit is not exactly the unweighted fit shifted by a constant, as the slopes show by moving a little (radius from 5.0718 to 4.9915), and the fitted shift, 0.5211, differs slightly from 0.5235.

For the cutoffs: the weighted model calls a mass malignant when its log-odds exceed 0, that is, when the unweighted log-odds exceed $-\ln(238/141)$, which is a probability of $1/(1 + 238/141) = 141/379 = 0.372$, the training prevalence. That is why the two rules nearly agree (62 true positives each, with 9 and 7 false positives). For logistic regression this reaches the conclusion of Elkan (2001, §2, Theorem 1), that changing the number or weight of one class's training examples is equivalent, in principle, to moving the threshold; the connection is the site's.

**Problem 3 (the Challenger AUC from ranks).** Compute the Challenger AUC from the ranks of the 23 flights' scores, without listing pairs.

*Solution.* Rank the flights by score from lowest to highest (warmest to coldest), giving tied flights the average of their ranks. The four coldest distress flights take ranks 20 to 23. The four flights at 70 °F share ranks 10 to 13, so each gets 11.5, and the two at 75 °F share ranks 6 and 7, so each gets 6.5. The distress flights' rank sum is $R_+ = 6.5 + 11.5 + 11.5 + 20 + 21 + 22 + 23 = 115.5$. The Mann–Whitney statistic subtracts the smallest possible rank sum of 7 cases, $7 \times 8 / 2 = 28$:

$$U = R_+ - \frac{n_+(n_+ + 1)}{2} = 115.5 - 28 = 87.5, \qquad \mathrm{AUC} = \frac{U}{n_+ n_-} = \frac{87.5}{112} = 0.781.$$

The identity holds because the rank of a positive case is 1 plus the number of cases scored below it, with half of each tie, and the positives below it are exactly what the subtracted term removes. What remains counts, for each positive, the negatives scored below it plus half the tied ones: the pair count of the AUC's proof. Computing the AUC this way needs one sort, $O(n \log n)$ operations, rather than a pass over all $n_+ n_-$ pairs. scikit-learn 1.6.1's `roc_auc_score` also sorts once: it builds the curve from the sorted scores and adds up the trapezoids.

## Ranking, decisions and probabilities are separate questions

A classifier's scores can be judged by their order, by the decisions they give at a cutoff, and by whether they are believable as probabilities, and each measure on this page sees only one of the three. The AUC sees only order: naive Bayes on 30 features and the three-feature logistic model ranked the 190 test masses about equally well (a difference of 0.010, interval −0.013 to 0.033), while naive Bayes put 15 of its 18 errors beyond 0.01 or 0.99. The rates at a cutoff see only decisions, and they split again by what they condition on: sensitivity, specificity and the ROC curve describe the classifier within each true class and would carry over to a population with other proportions, if its behavior within each class did, while precision and the predictive values describe the classifier in one population and fell from 0.922 to 0.167 between 37.4% and 1% prevalence. A cutoff derived from costs needs the third property, accurate probabilities; on these masses the cost rule's cutoff fell in the one range where the logistic model's probabilities were significantly too low, and it did no better than Youden's, though the comparison rests on 14 masses.

[[classification-loss-functions|Loss Functions for Classification]] scores the probabilities themselves, case by case, and proves which scores reward honest probabilities; on the same 190 masses its script gives naive Bayes a log loss of 1.1549 against 0.2453 for the logistic model. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] proves that the Brier and log scores are strictly proper and decomposes them into reliability and resolution. [[roc-curves-for-diagnostic-tests|ROC Curves for Diagnostic Tests]] gives the AUC's standard error and compares two tests on the same patients, and [[paired-comparisons-of-models|Paired Comparisons of Models]] shows why pairing two models on the same cases shrinks the standard error of their difference, and what the paired bootstrap's share of resamples won does and does not test.

## In Python

```python
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (confusion_matrix, classification_report,
                             roc_auc_score, average_precision_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

data = load_breast_cancer()
X = data.data[:, [0, 1, 4]]           # mean radius, mean texture, mean smoothness
y = 1 - data.target                   # malignant = 1
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=1/3, stratify=y, random_state=742)

model = make_pipeline(StandardScaler(), LogisticRegression(penalty=None, tol=1e-10)).fit(X_tr, y_tr)
p = model.predict_proba(X_te)[:, 1]   # probability of malignancy

print(confusion_matrix(y_te, p >= 0.5))         # [[114   5]
                                                #  [ 12  59]]
print(confusion_matrix(y_te, p >= 0.3128))      # [[108  11]
                                                #  [  7  64]]
print(roc_auc_score(y_te, p))                   # 0.964
print(average_precision_score(y_te, p))         # 0.950
print(classification_report(y_te, p >= 0.5, target_names=["benign", "malignant"]))
```

The code was run with Python 3.13 and scikit-learn 1.6.1 on 24 December 2026, and printed the values in the comments (the two scores rounded to three decimals). In scikit-learn 1.10.0 `LogisticRegression` no longer takes a `penalty` argument: an unpenalized fit is requested with `alpha=0`, and `C=np.inf` still works but is deprecated from 1.10, to be removed in 1.14 (scikit-learn documentation for 1.10.0, checked 24 December 2026). `confusion_matrix` orders the classes by label, so with malignant coded 1 the first row and column are benign: the top-left entry is the true negatives and the bottom-right the true positives. `roc_auc_score` and `average_precision_score` take the probabilities, not the 0/1 predictions; given predictions, they would describe a single cutoff rather than the whole curve. `classification_report` prints precision, recall and F1 for each class, so the recall of the benign class is the specificity. `roc_curve` and `precision_recall_curve` return the points of the two curves. The script `tools/experiments/data-science/binary-classification-metrics.py` in the site's repository prints the numbers on this page, apart from arithmetic on its printed counts and the values credited to [[classification-loss-functions|Loss Functions for Classification]], and writes the data the figures are drawn from. Its last two blocks assert the worked problems' values, the confusion matrix at 0.5, four of the AUCs, the average precisions and precisions of the prevalence table, the counts of ties and of precision steps, the bootstrap interval, the calibration tests and the error counts; its other values, such as the cutoff table, are printed but not asserted.

## References

- Draper, D. (1993). Challenger USA Space Shuttle O-Ring [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PW2T
- Elkan, C. (2001). The foundations of cost-sensitive learning. In *Proceedings of the Seventeenth International Joint Conference on Artificial Intelligence* (pp. 973–978).
- Fawcett, T. (2006). An introduction to ROC analysis. *Pattern Recognition Letters*, 27(8), 861–874.
- Hanley, J. A., and McNeil, B. J. (1982). The meaning and use of the area under a receiver operating characteristic (ROC) curve. *Radiology*, 143(1), 29–36. Cited from Fawcett (2006).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer.
- Niculescu-Mizil, A., and Caruana, R. (2005). Predicting good probabilities with supervised learning. In *Proceedings of the 22nd International Conference on Machine Learning* (pp. 625–632).
- Ruopp, M. D., Perkins, N. J., Whitcomb, B. W., and Schisterman, E. F. (2008). Youden index and optimal cut-point estimated from observations affected by a lower limit of detection. *Biometrical Journal*, 50(3), 419–430. https://doi.org/10.1002/bimj.200710415
- Saito, T., and Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLOS ONE*, 10(3), e0118432.
- scikit-learn developers (2025). LogisticRegression, confusion_matrix, roc_auc_score and average_precision_score. *scikit-learn 1.6.1 documentation*. Consulted as the docstrings and source of the installed 1.6.1 release, 24 December 2026.
- scikit-learn developers (2026). LogisticRegression. *scikit-learn 1.10.0 documentation*. https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html Accessed 24 December 2026.
- Street, W. N., Wolberg, W. H., and Mangasarian, O. L. (1993). Nuclear feature extraction for breast tumor diagnosis. In *Biomedical Image Processing and Biomedical Visualization*, Proceedings of SPIE 1905 (pp. 861–870). Cited from Wolberg, Mangasarian, Street and Street (1993).
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B. Description consulted as shipped with scikit-learn 1.6.1.
- Youden, W. J. (1950). Index for rating diagnostic tests. *Cancer*, 3(1), 32–35. Cited from Ruopp et al. (2008).
