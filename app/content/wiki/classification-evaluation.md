---
title: Evaluating Classifiers
summary: How to measure a text classifier. Per-class precision, recall, and F1 and why accuracy misleads, micro- versus macro-averaging computed step by step on Reuters, the precision-recall trade-off as the decision threshold moves, confusion matrices for multiclass problems with a Reuters example, the baselines a result must beat, cross-validation, and why classifiers must be tested on documents they were not trained on, with the size of the difference measured on Reuters.
tags: information retrieval, text classification, evaluation
topic: text-classification
---

Per-class precision, recall and F1, $F_1 = 2\,\mathrm{TP}/(2\,\mathrm{TP} + \mathrm{FP} + \mathrm{FN})$, ignore true negatives, so they expose classifiers that accuracy flatters: on Reuters the Naive Bayes *corn* classifier has accuracy 0.968, below the 0.981 of never saying "corn", and F1 0.495. For multinomial Naive Bayes on the ten largest Reuters categories (all 18,135 terms, 3,019 test stories), micro-F1 is 0.835 and macro-F1 0.721; which average is higher depends on whether the large classes are the easy ones. A threshold chosen on a development split lifts *grain* from 0.710 to 0.807 F1. In one-of classification micro-F1 equals accuracy (0.952 on eight single-label categories, against 0.495 for the majority class). Testing on training data overstated macro-F1 by 0.051, and ten cross-validation folds spread by 0.059.

A classifier that labels every Reuters story "not about corn" is right 98 percent of the time, since only 56 of the 3,019 test stories are about corn. It is also useless. This article sets out which numbers to report for a classifier instead, and how to tell whether they will hold on documents it has never seen.

**Evaluating a classifier** means comparing its decisions with the true labels of documents held out from training, and summarizing the comparison. It inherits two problems from [[retrieval-evaluation|retrieval evaluation]]: skewed classes and the inadequacy of accuracy. It adds problems of its own, because there are many classes, because decisions depend on a threshold, and because the classifier was built from data.

Here is the route. First we measure one class at a time and see accuracy fail on *corn*. Then we combine ten classes in two ways that answer different questions. Next we move the decision threshold and watch the *grain* classifier improve without retraining. Then we turn to multiclass problems, confusion matrices, and the baselines a result must beat. Finally we measure what is lost by testing on training data, and how cross-validation helps. Unless stated otherwise, the classifier is multinomial [[naive-bayes|Naive Bayes]] with add-one smoothing and all 18,135 terms, one binary classifier for each of the ten largest categories. The numbers come from `tools/experiments/reuters/reuters_more.py`.

## Per-class measures

[[precision-and-recall|Precision and recall]] defines the measures for a retrieved set; here the "retrieved set" is the set of documents a classifier assigns to class $c$. Each test document falls into one of four cells: true positive (TP), false positive (FP), false negative (FN), or true negative (TN). In brief:

- **Precision** is the fraction of documents assigned to $c$ that belong to it, $P = \mathrm{TP}/(\mathrm{TP} + \mathrm{FP})$.
- **Recall** is the fraction of documents in $c$ that were assigned to it, $R = \mathrm{TP}/(\mathrm{TP} + \mathrm{FN})$.
- **F1** is their harmonic mean, $2PR/(P + R)$, which can also be written $2\,\mathrm{TP}/(2\,\mathrm{TP} + \mathrm{FP} + \mathrm{FN})$.

The second form of F1 follows by substitution. With $P = \mathrm{TP}/(\mathrm{TP} + \mathrm{FP})$ and $R = \mathrm{TP}/(\mathrm{TP} + \mathrm{FN})$, and $\mathrm{TP} > 0$,

$$\frac{2PR}{P + R} = \frac{2\,\mathrm{TP}^2 / \big((\mathrm{TP} + \mathrm{FP})(\mathrm{TP} + \mathrm{FN})\big)}{\mathrm{TP}\,\big((\mathrm{TP} + \mathrm{FN}) + (\mathrm{TP} + \mathrm{FP})\big) / \big((\mathrm{TP} + \mathrm{FP})(\mathrm{TP} + \mathrm{FN})\big)} = \frac{2\,\mathrm{TP}}{2\,\mathrm{TP} + \mathrm{FP} + \mathrm{FN}}.$$

When $\mathrm{TP} = 0$ and $\mathrm{FP} + \mathrm{FN} > 0$, the second form gives 0, which is the value F1 is assigned in that case. When all three counts are 0, F1 is undefined, and conventions differ.

True negatives appear in none of the three. That omission is deliberate. For skewed classes true negatives dominate, so accuracy, $(\mathrm{TP} + \mathrm{TN})/N$, rewards doing nothing.

**Example (accuracy below the do-nothing classifier).** The Naive Bayes classifier for *corn* has a lower accuracy than the classifier that never says "corn". It has 48 true positives, 90 false positives, and 8 false negatives on the 3,019 test stories. The remaining 2,873 stories are true negatives, so its accuracy is $(48 + 2{,}873)/3{,}019 = 0.968$, below the $2{,}963/3{,}019 = 0.981$ of the classifier that never says "corn". Yet the do-nothing classifier has F1 of zero. The *corn* classifier's F1 is 0.495, which says what the accuracy hides: it is wrong more often than right when it says "corn". Across the ten categories, accuracy ranges only from 0.939 to 0.985, while F1 ranges from 0.495 to 0.953.

## Combining classes: micro and macro

Ten categories give ten precisions, recalls, and F1 values. How should they become one number? [[precision-and-recall|Precision and recall]] defines the two standard averages for queries, and they carry over with classes in place of queries (Manning, Raghavan, and Schütze, 2008, §13.6; Sebastiani, 2002):

- **Macro-averaging** computes the measure for each class, then averages the per-class values. Every class counts equally.
- **Micro-averaging** pools the counts of all classes into one table, then computes the measure once. Every positive decision and every missed positive counts equally, so large classes dominate.

The textbook's example has two classes:

| Class | True positives | False positives | Precision |
|---|---|---|---|
| Class 1 | 10 | 10 | 10/20 = 0.50 |
| Class 2 | 90 | 10 | 90/100 = 0.90 |
| Macro-averaged precision | | | (0.50 + 0.90)/2 = 0.70 |
| Micro-averaged precision | 100 | 20 | 100/120 = 0.83 |

The micro average is close to the large class's precision, and the macro average gives the small class equal weight.

### Worked on Reuters

**Example (which average is higher).** For this classifier the micro-averaged F1 is the higher of the two. The two largest Reuters categories, *earn* and *acq*, are classified almost perfectly and the small ones are not, and the large, easy categories dominate the pooled counts. The order of the two averages is a fact about this classifier and these categories, not a general rule: Problem 3 below restricts the table to four categories and finds the macro average higher. The full counts for the ten Reuters categories, sorted by size, show by how much the averages differ:

| Category | In test set | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| earn | 1,087 | 1,051 | 79 | 36 | 0.930 | 0.967 | 0.948 |
| acq | 719 | 700 | 50 | 19 | 0.933 | 0.974 | 0.953 |
| crude | 189 | 180 | 71 | 9 | 0.717 | 0.952 | 0.818 |
| money-fx | 179 | 176 | 146 | 3 | 0.547 | 0.983 | 0.703 |
| grain | 149 | 142 | 109 | 7 | 0.566 | 0.953 | 0.710 |
| interest | 131 | 120 | 89 | 11 | 0.574 | 0.916 | 0.706 |
| trade | 117 | 104 | 170 | 13 | 0.380 | 0.889 | 0.532 |
| ship | 89 | 75 | 32 | 14 | 0.701 | 0.843 | 0.765 |
| wheat | 71 | 65 | 87 | 6 | 0.428 | 0.915 | 0.583 |
| corn | 56 | 48 | 90 | 8 | 0.348 | 0.857 | 0.495 |
| Pooled | 2,787 | 2,661 | 923 | 126 | | | |

**Micro-averaging** pools the counts in the last row: precision $2{,}661/(2{,}661 + 923) = 0.742$, recall $2{,}661/(2{,}661 + 126) = 0.955$, and F1 $2 \times 2{,}661/(2 \times 2{,}661 + 923 + 126) = 0.835$.

**Macro-averaging** averages the columns: mean precision 0.612, mean recall 0.925, and mean F1 $(0.948 + 0.953 + \dots + 0.495)/10 = 0.721$.

The two F1 values, 0.835 and 0.721, differ by more than 0.1 for the same classifier on the same data. The two largest categories, *earn* and *acq*, together hold 65 percent of the positive test instances, 1,806 of 2,787. They are classified almost perfectly, so they dominate the pooled counts. Small categories such as *corn* and *wheat* score below 0.6, and in the macro average each counts as much as *earn*. The micro average says the classifier makes mostly correct decisions. The macro average says it is much weaker on small categories.

Which matters depends on the application. A system routing news to desks of equal importance should care about the macro average. One measuring the overall error rate of an automated pipeline might report the micro average. Reporting both is standard.

Macro-averaged F1 has two definitions in use. The one above averages the per-class F1 values. The other computes F1 from macro-averaged precision and recall, here $2 \times 0.612 \times 0.925/(0.612 + 0.925) = 0.737$. The two differ whenever classes differ in their balance of precision and recall, so a reported macro-F1 should say which it is. This topic uses the average of per-class F1 throughout.

The table also shows a pattern that the averages hide. Recall is above 0.84 for every category, while precision is below 0.6 for six of them. The classifier is not uniformly mediocre. It is systematically too willing to say yes. That can be corrected without retraining, by moving the decision threshold.

## The threshold and the precision-recall trade-off

A binary classifier usually computes a score and compares it with a threshold. Naive Bayes computes the log odds $\log \hat{P}(c \mid d)/\hat{P}(\bar{c} \mid d)$ and says yes when it is above 0, which corresponds to a posterior probability above 0.5. Nothing requires that threshold. Raising it makes the classifier say yes less often, which usually raises precision and lowers recall. Lowering it does the opposite. Sweeping the threshold over every score traces the classifier's whole range of behavior, as a ranked list does in [[precision-and-recall|retrieval]]:

{{figure: grain-threshold.svg | Notice that F1 peaks far to the right of the default threshold of 0. This is the Naive Bayes classifier for grain on the 149 grain stories among the 3,019 test stories. Left: precision, recall and F1 as the threshold on the log odds moves; the default threshold is 0, and a threshold of 17.7 was chosen on a development split. Right: precision against recall over all thresholds, with the two thresholds marked. Moving the threshold from 0 to 17.7 gives up a little recall (0.95 to 0.87) for a large gain in precision (0.57 to 0.75).}}

At the default threshold the *grain* classifier has precision 0.566, recall 0.953, and F1 0.710. The F1 curve peaks far to the right of zero. Reading the best threshold off the test set would be cheating, so the threshold was chosen on held-out training data:

1. A classifier trained on 80 percent of the training stories (a random split, seed 790) scored the remaining 20 percent.
2. The threshold with the best F1 on them, a log odds of 17.7, was kept.
3. That threshold was applied to the classifier trained on all the training stories.

On the test stories it gives precision 0.751, recall 0.872, and F1 0.807, an improvement of almost 0.1 from changing one number. The best threshold in hindsight, read off the test set, gives 0.808. So the development split found nearly all of what was available. The same procedure helped the other weak categories:

| Category | F1 at threshold 0 | Threshold from development split | F1 at that threshold |
|---|---|---|---|
| grain | 0.710 | 17.7 | 0.807 |
| wheat | 0.583 | 7.1 | 0.659 |
| corn | 0.495 | 8.4 | 0.570 |
| trade | 0.532 | 27.9 | 0.594 |

The thresholds chosen on the development split are log odds of 7 to 28, posterior probabilities from 0.999 to above $1 - 10^{-12}$, nowhere near the nominal 0.5. That is the poor calibration of Naive Bayes described in [[bernoulli-naive-bayes|the Bernoulli model and why Naive Bayes works]]. Its scores rank stories well, but their scale is wrong. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] defines that error precisely and shows how to measure it with reliability decompositions and the expected calibration error. Tuning the threshold on held-out data is the cheapest correction, and it is standard practice for text classifiers that make binary decisions. Yang (2001) compared the common strategies; the one used here, a score threshold set separately for each category on held-out data, is the one that study calls SCut.

Sometimes a single number is wanted that does not depend on any threshold. The area under the precision-recall curve, or [[mean-average-precision|average precision]] over the ranking of test stories, summarizes the whole curve. For *grain* it is 0.833.

Another threshold-free picture is the ROC curve, which plots recall against the false positive rate, the share of the negative stories that are assigned to the class. The library's [[binary-classification-metrics|binary classification metrics]] derives it and its area. For classes as rare as these it is less informative than precision and recall. At the default threshold the *grain* classifier's 109 false positives are only $109/2{,}870 = 3.8$ percent of the 2,870 stories not about grain, which looks excellent, while its precision is 0.566: nearly half the stories it assigns are wrong.

## Multiclass problems

So far each category had its own yes-or-no classifier. What changes when each document must get exactly one class, as with the star rating of a review? **Accuracy**, the fraction of documents assigned the correct class, becomes meaningful again, because every document has one correct label. It is still incomplete. A **confusion matrix**, with true classes as rows and predicted classes as columns, shows which classes are confused with which. Per-class precision and recall, macro-averaged, show whether rare classes are handled at all.

Reuters can be turned into a multiclass problem by keeping only the stories that carry exactly one category label, from eight of the ten largest categories. (*Wheat* and *corn* drop out, since almost all their stories are also labeled *grain*.) That leaves 5,501 training and 2,190 test stories. A single multinomial Naive Bayes classifier chooses one of the eight classes for each.

**Example (the most confused pair).** Among these eight classes, the pair the classifier confuses most is *interest* and *money-fx*: the largest error in the matrix is *interest* stories predicted as *money-fx*. Interest rates and currency markets share vocabulary, so this is the pair one would have guessed.

{{figure: confusion-matrix.svg | Notice the dark cell off the diagonal in the interest row. This is the confusion matrix of multinomial Naive Bayes on the single-label Reuters stories of eight categories, with true classes as rows (test-set counts in brackets) and predicted classes as columns. Shading shows each cell's share of its row, so the diagonal is the recall of each class. Most stories fall on the diagonal. The largest error is interest stories predicted as money-fx, 28 of 81; ship stories are often predicted as crude or trade.}}

Accuracy is 0.952, against 0.495 for always predicting *earn*, the most common class. Macro-F1 is 0.852, and the matrix shows where the shortfall comes from:

- Only 48 of 81 *interest* stories are recognized, recall 0.593, and 28 of the rest are predicted as *money-fx*. Interest-rate stories and currency-market stories share much of their vocabulary, such as central banks, rates, and markets. The classifier resolves the ambiguous ones toward *money-fx*.
- *Ship* has recall 0.583, with 6 stories predicted as *crude*, plausibly tanker traffic, and 6 as *trade*.
- *Grain* has only 10 single-label test stories, so its F1 of 0.824 rests on 3 errors.

A single accuracy figure would show none of this.

In a one-of problem the micro average adds nothing to accuracy. Every misclassified story is one false positive, for the class it was given, and one false negative, for its true class. So the pooled counts have $\mathrm{FP} = \mathrm{FN}$, and micro-averaged precision, recall and F1 all equal accuracy. Problem 1 below gives the proof. Here the matrix has 2,085 stories on its diagonal and 105 off it, so all four are $2{,}085/2{,}190 = 0.952$. That is why multiclass results are reported as accuracy and macro-averaged F1.

For ordered classes, such as ratings from one to five stars, the confusion matrix reveals something accuracy hides. Predicting four stars for a five-star review is a smaller error than predicting one star, but accuracy counts both as simply wrong. Measures that account for distance, such as mean absolute error or weighted kappa, suit such problems better. The [[goodreads-rating-prediction|Goodreads project]] is an example.

## Baselines

An accuracy of 0.952 sounds high, and it is high compared with the 0.495 of always predicting *earn*. A score means little without such a point of comparison. Useful baselines include:

- **The majority class**, always predicting the most common class. For skewed multiclass problems this can be strong. In the [[goodreads-rating-prediction|Goodreads project]], 36.1 percent of reviews have four stars, so always predicting four stars is 36.1 percent accurate. On the single-label Reuters problem above it is 49.5 percent.
- **Chance**, predicting classes at random. For five equally likely classes, chance accuracy is 20 percent. This is the right comparison only when the classes are roughly balanced. When they are not, the majority-class baseline is the honest one.
- **A simple standard method**, such as Naive Bayes, which any more elaborate method should be shown to beat.
- **A hand-written rule**, where one is easy to write. For *grain*, the rule "the story contains *grain*, *wheat*, or *corn*" has F1 0.844 on the test stories, better than Naive Bayes at its default threshold (see [[text-classification-problem|the text classification problem]]).

A classifier's accuracy should be reported alongside the majority-class baseline, so that readers can see how much the classifier actually learned.

## Train, test, and the cost of evaluating on training data

Every number so far came from test stories the classifier never saw. That care matters. A classifier is fitted to its training data, so its performance on that data overstates its performance on new documents. The gap is caused by overfitting. Reported results must come from a **test set** kept entirely apart from training, including from any tuning of parameters or [[feature-selection|selection of features]] (Manning, Raghavan, and Schütze, 2008, §13.6; Sebastiani, 2002).

**Example (which average training data inflates more).** Evaluating on the training stories inflates macro-F1 more than micro-F1. The Naive Bayes classifiers were evaluated once on the 7,769 training stories they were built from and once on the 3,019 held-out test stories. Both averages are higher on the training stories. The larger inflation of macro-F1 is what one would expect: the small categories have the fewest training examples, so the classifier can fit them most closely, and the macro average gives them the most weight. The measurements:

| Evaluated on | Micro-F1 | Macro-F1 |
|---|---|---|
| The training stories | 0.861 | 0.772 |
| The held-out test stories | 0.835 | 0.721 |

Evaluating on training data overstated micro-F1 by 0.026 and macro-F1 by 0.051. The larger gap in the macro average suggests the inflation is greater for the small categories. Naive Bayes is a simple model, so its gap is modest. Flexible models can memorize their training data, and for them evaluation on training data can be arbitrarily misleading. A [[vector-space-classification|1-nearest-neighbor classifier]] evaluated on its own training documents finds each document as its own nearest neighbor. It scores almost perfectly, whatever its accuracy on new documents.

### Cross-validation

A test set spends labeled data that could have trained the classifier. When labeled data is scarce, **k-fold cross-validation** makes better use of it (Sebastiani, 2002):

1. Divide the data into $k$ parts.
2. Train on $k - 1$ of them and test on the remaining one.
3. Rotate through all $k$ parts, and average the results.

Every document is used for testing exactly once, and never by a model that was trained on it. Any step that uses the labels must happen inside each training fold, as [[feature-selection|feature selection]] explains.

Cross-validation also shows how much a score depends on which documents happened to be tested. Ten-fold cross-validation on the 7,769 Reuters training stories (folds assigned at random, seed 742) gave these results for the ten folds:

| Measure | Mean over 10 folds | Lowest fold | Highest fold | Official test set |
|---|---|---|---|---|
| Micro-F1 | 0.822 | 0.812 | 0.836 | 0.835 |
| Macro-F1 | 0.719 | 0.684 | 0.743 | 0.721 |

The fold-to-fold spread is 0.024 in micro-F1 and 0.059 in macro-F1. Each fold holds about 777 stories, so a small category such as *corn* has only about 18 positive examples in a fold. A few decisions move its F1, and with it the macro average, a long way. The official test set's scores fall inside the range of the folds. Consider two classifiers that differ by less than this spread on a single test set of similar size. That difference should not be taken as evidence that one is better without a significance test. [[significance-testing|Comparing systems with significance tests]] describes the paired tests, with queries as the unit; for classifiers the paired unit is the test document or the category. No significance test was run on this unit's Reuters comparisons, so differences between classifiers of a few hundredths in F1 are reported as measured and not as established. The library's [[cross-validation|cross-validation]] treats the procedure in general.

For parameter tuning, a third set, a **development set**, is held out from training and used to choose parameters. The library's [[training-validation-and-test-sets|training, validation and test sets]] covers the three-way split. The test set is then touched only once, at the end. The threshold experiment above and the choice of the smoothing constant in [[naive-bayes|Naive Bayes classification]] both work this way.

## Beyond accuracy

As with retrieval, the measures here are proxies for what users need. A spam filter's costs are asymmetric, since losing a real message is worse than letting one spam message through. Its threshold should reflect the costs, as in the [[probability-ranking-principle|cost-sensitive Probability Ranking Principle]]. A classifier that routes documents to people for review should be judged by the reviewers' workload and what they miss, not by F1 alone. The measures in this article are the starting point for such judgments, not a substitute for them.

## Worked problems

Problem 1 is Exercise 13.6 of the course text (Manning, Raghavan, and Schütze, 2008), restated in our own words. Problems 2 to 4 are posed on the Reuters counts in this article's tables. The arithmetic is rechecked at the end of `tools/experiments/reuters/reuters_more.py`.

**Problem 1.** In one-of classification every test document has exactly one true class and the classifier assigns it exactly one class. Show that (i) the total number of false positive decisions equals the total number of false negative decisions, and (ii) micro-averaged F1 equals accuracy.

*Solution.* Let there be $N$ test documents, of which $E$ are misclassified. Count the decisions class by class, as one binary decision per document per class.

(i) A correctly classified document is a true positive for its class and a true negative for every other class. It adds nothing to either error count. A misclassified document with true class $a$ and assigned class $b \ne a$ is a false negative for $a$, a false positive for $b$, and a true negative for every other class. It adds exactly one to the total of false negatives and exactly one to the total of false positives. Summing over the documents, the pooled counts are $\mathrm{FP} = E$ and $\mathrm{FN} = E$, so they are equal.

(ii) By the same count the pooled true positives are the correctly classified documents, $\mathrm{TP} = N - E$. Micro-averaged precision is $\mathrm{TP}/(\mathrm{TP} + \mathrm{FP}) = (N - E)/N$, and micro-averaged recall is $\mathrm{TP}/(\mathrm{TP} + \mathrm{FN}) = (N - E)/N$. Their harmonic mean is the same number, so micro-averaged F1 is $(N - E)/N$, which is the accuracy.

On the eight-class Reuters matrix above, $N = 2{,}190$ and the diagonal holds $687 + 112 + 1{,}056 + 7 + 48 + 81 + 21 + 73 = 2{,}085$ stories, so $E = 105$. Summing the off-diagonal entries by column gives the false positives of each class and by row the false negatives, and both sums are 105. Micro-averaged precision, recall and F1 and accuracy are all $2{,}085/2{,}190 = 0.952$. The identity fails for the any-of setup of the first sections, where a story can be assigned several categories or none: there the pooled counts were $\mathrm{FP} = 923$ and $\mathrm{FN} = 126$.

**Problem 2.** At the default threshold the *grain* classifier has 142 true positives, 109 false positives and 7 false negatives. At the threshold of 17.7 chosen on the development split, its precision is 0.751 and its recall is 0.872 on the same 149 grain stories. Recover the three counts at the new threshold, and say what the move bought and what it cost.

*Solution.* Recall is $\mathrm{TP}/149$, rounded to 0.872. $\mathrm{TP} = 130$ gives 0.8725, while 129 and 131 give 0.866 and 0.879, so $\mathrm{TP} = 130$ and $\mathrm{FN} = 149 - 130 = 19$. Precision is $130/(130 + \mathrm{FP})$, rounded to 0.751. $\mathrm{FP} = 43$ gives 0.7514, while 42 and 44 give 0.756 and 0.747, so $\mathrm{FP} = 43$. Check: $130/173 = 0.7514$, $130/149 = 0.8725$, and $F_1 = 2 \times 130/(2 \times 130 + 43 + 19) = 260/322 = 0.807$, the value in the table. Raising the threshold removed $109 - 43 = 66$ false positives and lost $142 - 130 = 12$ true positives. The classifier went from assigning $142 + 109 = 251$ stories to assigning 173.

**Problem 3.** Compute the micro- and macro-averaged F1 of the same classifier over the four smallest categories only: *trade*, *ship*, *wheat* and *corn*. Which is higher?

*Solution.* From the table of counts:

| Category | TP | FP | FN | F1 |
|---|---|---|---|---|
| trade | 104 | 170 | 13 | 0.532 |
| ship | 75 | 32 | 14 | 0.765 |
| wheat | 65 | 87 | 6 | 0.583 |
| corn | 48 | 90 | 8 | 0.495 |
| Pooled | 292 | 379 | 41 | |

Micro-averaged: precision $292/(292 + 379) = 0.435$, recall $292/(292 + 41) = 0.877$, and F1 $2 \times 292/(2 \times 292 + 379 + 41) = 584/1{,}004 = 0.582$. Macro-averaged F1 is $(0.532 + 0.765 + 0.583 + 0.495)/4 = 0.594$. Here the macro average is the higher one, the reverse of the ten-category result. Among these four, the largest category, *trade*, with 117 test stories, is one of the two worst, so the pooled counts are pulled down instead of up. Which average is higher depends on whether the large classes are the easy ones.

**Problem 4.** For the *trade* classifier (104 true positives, 170 false positives, 13 false negatives on 3,019 test stories), compute its accuracy, the accuracy of the classifier that never says "trade", and the F1 of each.

*Solution.* The *trade* classifier is wrong on $170 + 13 = 183$ stories, so its accuracy is $(3{,}019 - 183)/3{,}019 = 0.939$, the lowest of the ten categories. There are $104 + 13 = 117$ trade stories, so the classifier that never says "trade" is wrong on 117 and has accuracy $(3{,}019 - 117)/3{,}019 = 0.961$. By accuracy, doing nothing is the better classifier. By F1 it is not: the *trade* classifier has $2 \times 104/(2 \times 104 + 170 + 13) = 208/391 = 0.532$, and the do-nothing classifier has no true positives and an F1 of 0. The *trade* classifier finds 104 of the 117 trade stories; its accuracy is low only because its 170 false positives outnumber the 117 errors that silence would make.

## What we have learned

Per-class precision, recall, and F1 ignore true negatives, which is why they expose the *corn* classifier that accuracy flatters. Averaged over the ten Reuters categories, the same classifier scores 0.835 micro-F1 and 0.721 macro-F1: the first follows the large categories, the second weighs every category equally. Its errors are lopsided toward saying yes, and a threshold chosen on held-out training data lifts *grain* from 0.710 to 0.807 F1. Confusion matrices show which classes are mistaken for which, and baselines show how much was learned. Testing on training data overstated macro-F1 by 0.051, and ten folds of cross-validation varied by 0.059.

All the classifiers so far have been Naive Bayes, which asks which class would most probably have written a document. A different idea asks which labeled documents the new one most resembles, in the vector space that retrieval already built. [[vector-space-classification|Vector space classification]] develops that idea and compares it with Naive Bayes on Reuters.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 13.6 and 14.5. Cambridge University Press.
- Sebastiani, F. (2002). Machine learning in automated text categorization. *ACM Computing Surveys*, 34(1), 1–47.
- Yang, Y. (2001). A study of thresholding strategies for text categorization. In *Proceedings of SIGIR 2001*, 137–145.
