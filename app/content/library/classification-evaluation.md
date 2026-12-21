---
title: Evaluating Classifiers
summary: How to measure a text classifier, worked on Reuters-21578 with multinomial Naive Bayes. Per-class precision, recall and F1, and why accuracy rewards a classifier that never says yes; micro- and macro-averaging over ten categories, and the reversal of their order over the four smallest; the decision threshold, why its default of one half fails for Naive Bayes, and a threshold chosen on a development split; average precision and the ROC curve for rare classes; one-of classification, the confusion matrix and the proof that micro-F1 equals accuracy; baselines and when published results are comparable; the inflation from testing on training stories; cross-validation and the spread of a score; four worked problems.
tags: information retrieval, text classification, evaluation
parent: text-classification
---

Precision, recall and F1 leave out true negatives, so they expose what accuracy hides: on Reuters-21578 the Naive Bayes classifier for *corn* has accuracy 0.968, below the 0.981 of never saying "corn", and F1 0.495. Over the ten largest categories (one binary multinomial classifier each, all 18,135 terms, 3,019 test stories), micro-F1 is 0.835 and macro-F1 0.721; over the four smallest the order reverses (0.582 and 0.594), so the order depends on whether the large classes are the easy ones. A threshold chosen on a development split lifts *grain* from 0.710 to 0.807 F1. In one-of classification micro-F1 equals accuracy (0.952 on eight single-label categories, against 0.495 for the majority class). Testing on training stories overstated macro-F1 by 0.051. Limits: one classifier, one collection, and no significance tests.

A classifier that labels every Reuters news story "not about corn" is right about 2,963 of the 3,019 test stories, 98 percent of them, because only 56 are about corn. It never finds a corn story. The Naive Bayes classifier trained for *corn* finds 48 of the 56, yet its accuracy is lower, 0.968, because it also assigns 90 stories that are not about corn. Judged by accuracy, doing nothing wins. Evaluating a text classifier is the problem of choosing numbers that do not reward doing nothing, and of measuring them so that they hold for documents the classifier has never seen.

**Evaluating a classifier** means comparing its decisions with the true labels of documents held out from its training, and summarizing the comparison in numbers chosen for what the application needs. It inherits from [[retrieval-evaluation|retrieval evaluation]] the problem of rare positives and the failure of accuracy. It adds three problems of its own. A collection has many classes, whose results must be combined into one number. A classifier's decisions depend on a threshold that someone chose. And a classifier is built from data, so the data it has seen flatters it.

This page assumes [[precision-and-recall|Precision, Recall, and the F Measure]], the home of precision, recall, F and their averages over queries, and the multinomial classifier of [[naive-bayes|Naive Bayes Classification]]. It is the home of per-class evaluation of text classifiers, micro- and macro-averaging over classes, thresholds tuned on a development set, the confusion matrix of a one-of problem, and held-out evaluation of classifiers. It follows Manning, Raghavan and Schütze (2008, §13.6 and §14.5) and Sebastiani (2002, §4.1, §6.1 and §7). Unless a section says otherwise, the classifier is multinomial Naive Bayes with add-one smoothing over all 18,135 terms of the training stories, one binary classifier for each of the ten largest categories of the ModApte split of Reuters-21578 as distributed with NLTK (library version 3.10.4): 7,769 training and 3,019 test stories. The numbers are computed by `tools/experiments/reuters/reuters_more.py` in the site's repository, except the evaluation on training stories, computed by `resubstitution.py` in the same directory; they are rounded to three decimals.

## Per-class precision, recall and F1

A binary classifier for one class $c$ makes a yes-or-no decision about each test document, and each decision falls into one of four cells: a true positive (TP, assigned to $c$ and in $c$), a false positive (FP, assigned but not in $c$), a false negative (FN, in $c$ but not assigned) or a true negative (TN, neither). [[precision-and-recall|Precision, Recall, and the F Measure]] defines the measures for a retrieved set; here the "retrieved set" is the set of documents the classifier assigns to $c$.

- **Precision** is the fraction of the documents assigned to $c$ that belong to it, $P = \mathrm{TP}/(\mathrm{TP} + \mathrm{FP})$.
- **Recall** is the fraction of the documents in $c$ that were assigned to it, $R = \mathrm{TP}/(\mathrm{TP} + \mathrm{FN})$.
- **F1** is their harmonic mean, $2PR/(P + R)$, which equals $2\,\mathrm{TP}/(2\,\mathrm{TP} + \mathrm{FP} + \mathrm{FN})$ when $\mathrm{TP} > 0$.

[[precision-and-recall|Precision, Recall, and the F Measure]] derives the count form by substitution. When $\mathrm{TP} = 0$ and $\mathrm{FP} + \mathrm{FN} > 0$, the count form gives 0, the value F1 is assigned in that case. When all three counts are 0, F1 is undefined, and conventions differ.

True negatives appear in none of the three measures, and the omission is the point. **Accuracy**, $(\mathrm{TP} + \mathrm{TN})/N$ for $N$ test documents, counts them. For a small class nearly every document is a true negative of any classifier that rarely says yes, so accuracy rewards saying no. Manning, Raghavan and Schütze (2008, §13.6, p. 280) put it in one line: "The always-no classifier is 99% accurate for a class with relative frequency 1%." They regard accuracy as appropriate when the class holds a high share of the documents, "perhaps 10% to 20% and higher", and recommend precision, recall and F1 for small classes. Of the ten Reuters categories, only *earn* and *acq* reach that range in the test set, with 1,087 and 719 of the 3,019 stories.

**Example (accuracy below the do-nothing classifier).** The Naive Bayes classifier for *corn* has a lower accuracy than the classifier that never says "corn". It has 48 true positives, 90 false positives and 8 false negatives on the 3,019 test stories. The remaining 2,873 stories are true negatives, so its accuracy is $(48 + 2{,}873)/3{,}019 = 0.968$, below the $2{,}963/3{,}019 = 0.981$ of the classifier that never says "corn". The do-nothing classifier has no true positives and an F1 of zero. The *corn* classifier's F1 is 0.495, and its precision, $48/138 = 0.348$, says what the accuracy hides: when it says "corn", it is wrong more often than right. Across the ten categories, accuracy ranges only from 0.939 to 0.985, while F1 ranges from 0.495 to 0.953.

The danger is not only in reporting. Sebastiani (2002, §7.1.2) notes that when categories are rare, the "trivial rejector", which assigns no document to any category, tends to outperform every non-trivial classifier under accuracy. Tuning parameters on a validation set to maximize accuracy may result in choices that "make the classifier behave very much like the trivial rejector". A measure is a decision about which errors count, and a measure that counts the true negatives decides in favor of silence.

## Micro- and macro-averaging over categories

Ten categories give ten precisions, ten recalls and ten values of F1, and a single summary needs a rule for combining them. [[precision-and-recall|Precision, Recall, and the F Measure]] defines the two standard rules for queries, and they carry over with classes in place of queries (Manning, Raghavan and Schütze, 2008, §13.6, pp. 280–281; Sebastiani, 2002, §7.1.1).

- **Macro-averaging** computes the measure for each class, then averages the per-class values. Every class counts equally.
- **Micro-averaging** pools the counts of all classes into one contingency table, then computes the measure once. Every document decision counts equally, so large classes dominate.

Manning, Raghavan and Schütze (2008, §13.6, Table 13.8, p. 282) give a two-class example. Class 1 has 10 true positives and 10 false positives, precision 0.5; class 2 has 90 and 10, precision 0.9. The macro-averaged precision is $(0.5 + 0.9)/2 = 0.7$, and the micro-averaged precision is $100/(100 + 20) = 0.83$, much closer to the larger class. Micro-averaged results, they conclude (p. 281), "are therefore really a measure of effectiveness on the large classes in a test collection".

### The averages on ten Reuters categories

**Example (which average is higher).** For this classifier on the ten largest Reuters categories, micro-F1 is the higher of the two averages, 0.835 against 0.721. The two largest categories, *earn* and *acq*, are classified almost perfectly and the small ones are not, and the large, easy categories dominate the pooled counts. The order of the two averages is a fact about this classifier and these categories, not a general rule: Problem 3 below restricts the table to the four smallest categories and finds the macro average higher. The full counts, sorted by the number of test stories in each category:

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

**Micro-averaging** uses the pooled row: precision $2{,}661/(2{,}661 + 923) = 0.742$, recall $2{,}661/(2{,}661 + 126) = 0.955$, and F1 $2 \times 2{,}661/(2 \times 2{,}661 + 923 + 126) = 0.835$.

**Macro-averaging** averages the columns: mean precision 0.612, mean recall 0.925, and mean F1 $(0.948 + 0.953 + \dots + 0.495)/10 = 0.721$.

The two F1 values differ by more than 0.1 for the same classifier on the same stories. *Earn* and *acq* together hold 1,806 of the 2,787 positive test labels (story–category pairs), 65 percent, and with F1 near 0.95 they carry the pooled counts. *Corn* and *wheat* score below 0.6, and in the macro average each counts as much as *earn*. The micro average says that most of the classifier's decisions are right; the macro average says that it is much weaker on the small categories.

Which matters depends on the application, as Sebastiani (2002, §7.1.1) puts it: the ability to do well on categories with few positive training examples "will be emphasized by macroaveraging and much less so by microaveraging". A system routing news to desks of equal importance needs the macro average; one in which every story–category decision matters equally, whatever its category, is better described by the micro average. Manning, Raghavan and Schütze (2008, §13.6, p. 281) advise that for a sense of effectiveness on small classes "you should compute macroaveraged results". The averaging rule is a choice of what counts equally, a category or a decision, and a reported F1 should name it.

Macro-averaged F1 also has two definitions in use. The one above averages the per-class F1 values. The other computes F1 from the macro-averaged precision and recall, here $2 \times 0.612 \times 0.925/(0.612 + 0.925) = 0.737$. The two differ whenever classes differ in their balance of precision and recall, so a reported macro-F1 should say which it is. This page uses the average of per-class F1 throughout.

The table also shows a pattern that both averages hide. Recall is above 0.84 for every category, while precision is below 0.6 for six of them: *money-fx*, *grain*, *interest*, *trade*, *wheat* and *corn*. The classifier is not uniformly mediocre. It says yes too readily, and the next section traces that to its threshold.

## The decision threshold and the precision-recall trade-off

A binary classifier usually computes a score for each document and says yes when the score passes a threshold. Naive Bayes computes the log odds $\log \hat{P}(c \mid d)/\hat{P}(\bar{c} \mid d)$, where $\hat{P}(c \mid d)$ is its estimate of the probability that document $d$ belongs to $c$ and $\bar{c}$ is the complement of $c$. It says yes when the log odds are above 0, that is, when the estimated probability is above one half. Raising the threshold makes the classifier say yes less often, which usually raises precision and lowers recall; lowering it does the opposite. Sweeping it over every score traces the classifier's whole range of behavior, as cutting a ranked list at every depth does for a ranking in [[precision-and-recall|Precision, Recall, and the F Measure]].

**Why the default is one half, and why it fails here.** One half is the right threshold only if the probabilities are right. [[probability-ranking-principle|The Probability Ranking Principle]] proves that when every error costs the same, returning exactly the documents whose probability exceeds one half minimizes the expected number of errors. Unequal costs move the threshold to $C_0/(C_0 + C_1)$, where $C_0$ is the cost of a false positive and $C_1$ that of a false negative. Sebastiani (2002, §7.1.3) gives the same threshold in terms of the utilities of the four cells, following Lewis (1995a), equal to one half for "standard" effectiveness. Both results assume that a document given probability 0.9 belongs to the class nine times in ten. Naive Bayes's probabilities do not behave that way. [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] measures their calibration on these Reuters scores, ten categories times 3,019 test stories: of the decisions given probabilities from 0.5 to 0.9, 12.5 percent were in the category; from 0.9 to 0.999, 20.5 percent; from 0.999 to 0.999999, 44.9 percent; and above 0.999999, 85.5 percent. Every one of those decisions is a yes at the default threshold, and in the first three groups most of them are wrong. The probabilities are far too close to 0 and 1, so the threshold of one half lets through many stories that are not in the category. Naive Bayes's scores rank stories well, but their scale is wrong, so the threshold has to be found from data rather than from probability.

{{figure: grain-threshold.svg | Notice that F1 peaks far to the right of the default threshold of 0. This is the Naive Bayes classifier for grain on the 149 grain stories among the 3,019 test stories. Left: precision, recall and F1 as the threshold on the log odds moves; the default threshold is 0, and a threshold of 17.7 was chosen on a development split. Right: precision against recall over all thresholds, with the two thresholds marked. Moving the threshold from 0 to 17.7 gives up a little recall (0.95 to 0.87) for a large gain in precision (0.57 to 0.75).}}

At the default threshold the *grain* classifier has precision 0.566, recall 0.953 and F1 0.710, and its F1 curve peaks far to the right of zero. Reading the best threshold off the test set would use the test labels to tune the classifier, so the threshold was chosen on data held out from training:

1. A classifier trained on 80 percent of the training stories (a random split, seed 790) scored the remaining 20 percent, the **development set**.
2. The threshold with the best F1 on the development set, a log odds of 17.7, was kept.
3. That threshold was applied to the classifier trained on all the training stories.

On the test stories it gives precision 0.751, recall 0.872 and F1 0.807, a gain of almost 0.1 from changing one number. The best threshold in hindsight, read off the test set at a log odds of 20.4, gives 0.808, so for *grain* the development split found nearly all of what was available. The same procedure was run for the three other weak categories it was tried on:

| Category | F1 at threshold 0 | Threshold from development split | F1 at that threshold | Best F1 on the test set, in hindsight |
|---|---|---|---|---|
| grain | 0.710 | 17.7 | 0.807 | 0.808 |
| wheat | 0.583 | 7.1 | 0.659 | 0.691 |
| corn | 0.495 | 8.4 | 0.570 | 0.582 |
| trade | 0.532 | 27.9 | 0.594 | 0.607 |

The development threshold raised F1 in all four categories, and for *wheat* it recovered less of the available gain than for *grain*: 0.659 against a possible 0.691. The thresholds are log odds of 7 to 28, estimated probabilities from 0.999 to above $1 - 10^{-12}$, nowhere near one half. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] defines the error this corrects and measures it with reliability diagrams and the expected calibration error. One mismatch is built into the procedure, in this page's reading: the threshold was chosen for a classifier trained on 80 percent of the stories and applied to one trained on all of them, whose log odds are computed from larger counts.

The policy used here, a separate score threshold for each category chosen to maximize effectiveness on a validation set, is one of the policies Sebastiani (2002, §6.1) describes. He calls it CSV thresholding and notes that Yang calls it SCut. Another, proportional thresholding (PCut), chooses each threshold so that the share of validation documents assigned to the category is as close as possible to its share of the training documents. A third, fixed thresholding (RCut), assigns a fixed number of categories to every document. Sebastiani reports that Yang (1999) found the per-category threshold better than proportional thresholding, and the fixed number of categories consistently worse than both. Fan and Lin (2007, §3) describe the per-category method as "the SCut method in (Yang, 2001)". They report, from Yang (2001) and their own experiments, that it can overfit when a category has very few positive examples, giving a threshold "either too hight [sic] or too low". Whether that explains the shortfall for *wheat* was not tested here.

Sometimes a single number is wanted that does not depend on any threshold. The area under the precision-recall curve, or [[mean-average-precision|average precision]] over the ranking of the test stories by score, summarizes the whole curve. For *grain* it is 0.833.

Another threshold-free picture is the ROC curve, which plots recall against the **false positive rate**, the share of the negative stories that are assigned to the class. [[binary-classification-metrics|Binary Classification Metrics]] treats the curve and its area. For classes as rare as these it shows less than precision and recall do, for the reason Manning, Raghavan and Schütze (2008, §8.4, p. 162) give for retrieval: the true negatives are so many that the false positive rate stays near 0. At the default threshold the *grain* classifier's 109 false positives are only $109/2{,}870 = 3.8$ percent of the 2,870 stories not about grain, which looks excellent, while its precision is 0.566: nearly half the stories it assigns are wrong.

## One-of classification and the confusion matrix

The Reuters categories are not exclusive: a story about a wheat export deal can be about *grain*, *wheat* and *trade* at once. Manning, Raghavan and Schütze (2008, §14.5, p. 306) call such a task **any-of** classification and solve it, as the sections above do, with one binary classifier per class. In a **one-of** task the classes are mutually exclusive, and each document gets exactly one, as with the language of a document or the star rating of a review. **Accuracy**, the fraction of documents assigned their correct class, means something again in a one-of task, because every document has one correct label and a classifier cannot score well by declining to choose. It is still incomplete. A **confusion matrix**, with true classes as rows and predicted classes as columns, shows "for each pair of classes $\langle c_1, c_2 \rangle$, how many documents from $c_1$ were incorrectly assigned to $c_2$" (Manning, Raghavan and Schütze, 2008, §14.5, p. 307). Per-class precision and recall, macro-averaged, show whether the rare classes are handled at all.

Reuters can be turned into a one-of problem by keeping only the stories that carry exactly one category label, from eight of the ten largest categories. *Wheat* and *corn* drop out: of the 283 *wheat* stories in the split, 280 are also labeled *grain*, and of the 237 *corn* stories, 235. That leaves 5,501 training and 2,190 test stories. A single multinomial Naive Bayes classifier chooses one of the eight classes for each.

**Example (the most confused pair).** Among these eight classes, the largest error in the matrix is *interest* stories predicted as *money-fx*: 28 of the 81 *interest* test stories. Manning, Raghavan and Schütze (2008, §14.5, p. 307) describe a Reuters confusion matrix with errors of the same kind, in which a classifier separates three financial classes (*money-fx*, *trade*, *interest*) from three agricultural ones but "makes many errors within these two groups"; the largest error here also falls inside the financial group.

{{figure: confusion-matrix.svg | Notice the large count off the diagonal in the interest row: 28 of the 81 interest stories are predicted as money-fx. This is the confusion matrix of multinomial Naive Bayes on the single-label Reuters stories of eight categories, with true classes as rows (test-set counts in brackets) and predicted classes as columns. Shading shows each cell's share of its row, so the diagonal is the recall of each class. Most stories fall on the diagonal. Ship stories are often predicted as crude or trade.}}

Accuracy is 0.952, against 0.495 for always predicting *earn*, the most common class. Macro-F1 is 0.852, and the matrix shows where the shortfall comes from:

- Only 48 of the 81 *interest* stories are recognized, recall 0.593, and 28 of the rest are predicted as *money-fx*. A plausible reading, not checked against the stories' terms, is that interest-rate and currency-market stories share much of their vocabulary.
- *Ship* has recall 0.583, with 6 of its 36 stories predicted as *crude* and 6 as *trade*.
- *Grain* has only 10 single-label test stories, so its F1 of 0.824 rests on 3 errors.

A single accuracy figure shows none of this.

In a one-of problem the micro average adds nothing to accuracy. Every misclassified story is one false positive, for the class it was given, and one false negative, for its true class, so the pooled counts have $\mathrm{FP} = \mathrm{FN}$, and micro-averaged precision, recall and F1 all equal accuracy (Manning, Raghavan and Schütze, 2008, §13.6, p. 281, posed as their Exercise 13.6; Problem 1 below gives the proof). Here the matrix has 2,085 stories on its diagonal and 105 off it, so all four are $2{,}085/2{,}190 = 0.952$. A one-of result is therefore reported as accuracy, which already is the micro average, together with macro-averaged F1.

For ordered classes, such as ratings from one to five stars, the confusion matrix reveals something accuracy hides. Predicting four stars for a five-star review is a smaller error than predicting one star, but accuracy counts both as one wrong decision. A measure that charges by distance does not: the mean absolute error of the predicted rating, or weighted kappa, which [[measures-of-agreement|Measures of Agreement: Cohen's Kappa]] derives as a measure of agreement that gives partial credit between ordered categories.

## Baselines and comparable results

An accuracy of 0.952 sounds high, and it is high compared with the 0.495 of always predicting *earn*. A score means little without such a point of comparison. Four baselines recur:

- **The majority class**, always predicting the most common class. For a skewed one-of problem it can be strong: on the single-label Reuters problem above it is 0.495.
- **Chance**, predicting classes at random. For five equally likely classes, chance accuracy is 20 percent. It is the right comparison only when the classes are roughly balanced; when they are not, the majority class is the stronger baseline.
- **A simple standard method**, such as Naive Bayes. Manning, Raghavan and Schütze (2008, §13.6, p. 283) write: "Many practitioners have had the experience of being unable to build a fancy classifier for a certain problem that consistently performs better than NB."
- **A hand-written rule**, where one is easy to write. For *grain*, the rule "the story contains *grain*, *wheat* or *corn*" has F1 0.844 on the test stories, better than Naive Bayes at its default threshold, 0.710 ([[text-classification-problem|The Text Classification Problem]]).

Baselines matter most when results come from different papers. The Reuters collection accounted for most of the experimental work on text classification up to Sebastiani's survey, and he observes (2002, §7.2) that this "does not always translate into reliable comparative results", because the experiments were run in "subtly different conditions". He reports that Yang (1999), testing three classifiers on five versions of Reuters, showed that a lack of compliance with three conditions (the same collection, the same split between training and test documents, and the same evaluation measure) "may make the experimental results hardly comparable among each other". The problem shows on this page's own numbers. Manning, Raghavan and Schütze (2008, §13.6, Table 13.9, p. 282) report 82 for Naive Bayes micro-averaged over the ten largest categories, from Dumais et al. (1998), against 0.835 here. Those numbers are break-even scores, the point where precision equals recall, not F1 at a fixed threshold (p. 282). The ModApte split as they describe it has 9,603 training and 3,299 test documents (p. 280), and their Table 13.7 gives *trade* 369 training and 119 test documents, against 368 and 117 in the NLTK version used here. The two numbers measure different things on different documents and say nothing about which Naive Bayes is better. Manning, Raghavan and Schütze make the general point about their own table: "one is struck by the degree to which the cited papers' results differ", partly because of the break-even scores, and this is "unfortunately typical of what happens when comparing different results in text classification" (§13.6, pp. 282–283).

Sebastiani (2002, §7.3), following Yang (1999), separates two ways of comparing classifiers. A **direct comparison** tests both on the same collection under the same conditions, "the more reliable method". An **indirect comparison** relates classifiers tested on different collections through one or more baseline classifiers run on both, which indicate how hard each collection is. A baseline reported beside every result is what makes the second possible, and it shows readers how much the classifier learned beyond what the baseline gets for free.

## Testing on training documents inflates the score

Every Reuters result on this page outside this section was measured on the 3,019 test stories, which the classifier never saw. A classifier is fitted to its training data, so its performance on that data overstates its performance on new documents. Sebastiani (2002, §4.1) states the rule: the test documents "cannot participate in any way in the inductive construction of the classifiers", and if they did, "the experimental results obtained would likely be unrealistically good". The same holds for any tuning of parameters and any [[feature-selection|selection of features]]: Manning, Raghavan and Schütze (2008, §13.6, p. 283) warn that trying many values of a parameter and keeping the one that is best on the test set makes the test result overstate accuracy on new data.

**Example (which average training data inflates more).** Evaluating on the training stories inflates macro-F1 about twice as much as micro-F1. The same ten Naive Bayes classifiers were evaluated once on the 7,769 training stories they were built from and once on the 3,019 held-out test stories:

| Evaluated on | Micro-F1 | Macro-F1 |
|---|---|---|
| The training stories | 0.861 | 0.772 |
| The held-out test stories | 0.835 | 0.721 |

Evaluating on training data overstated micro-F1 by 0.025 and macro-F1 by 0.051 (differences of the unrounded values). The micro average is dominated by *earn* and *acq*, so the larger gap in the macro average is consistent with more inflation in the other eight categories, which the macro average weighs equally. The per-category figures were not part of this measurement, so the page does not say which categories carry the gap. For Naive Bayes the gap is a few hundredths. A [[vector-space-classification|1-nearest-neighbor classifier]] shows how far the gap can go. Evaluated on its own training documents, it finds each document as its own nearest neighbor and returns that document's label, so it scores almost perfectly, failing only where documents with identical term vectors carry different labels, whatever its accuracy on new documents.

## Cross-validation and the spread of a score

A test set spends labeled data that could have trained the classifier. **k-fold cross-validation** uses all of it for both purposes (Sebastiani, 2002, §4.1):

1. Divide the labeled documents into $k$ disjoint parts.
2. Train on $k - 1$ of them and test on the remaining one.
3. Rotate through all $k$ parts, and average the $k$ results.

Every document is used for testing exactly once, and never by a classifier trained on it. Any step that uses the labels, such as [[feature-selection|feature selection]], must happen inside each training fold, or the held-out fold has helped build the classifier that is tested on it.

Cross-validation also shows how much a score depends on which documents happened to be held out. Ten-fold cross-validation on the 7,769 Reuters training stories (folds assigned at random, seed 742) gave these results:

| Measure | Mean over 10 folds | Lowest fold | Highest fold | Official test set |
|---|---|---|---|---|
| Micro-F1 | 0.822 | 0.812 | 0.836 | 0.835 |
| Macro-F1 | 0.719 | 0.684 | 0.743 | 0.721 |

The spread from the lowest fold to the highest is 0.024 in micro-F1 and 0.059 in macro-F1. Each fold holds about 777 stories, so a small category such as *corn*, with 181 training stories, has only about 18 positive examples in a fold. A few decisions move its F1, and with it the macro average, a long way. The official test set's scores fall inside the range of the folds.

The spread measures how much one classifier's score moves with the sample of held-out documents. It does not by itself decide whether two classifiers differ: two classifiers tested on the same documents can be compared decision by decision, and a paired test does that. [[significance-testing|Comparing Systems with Significance Tests]] describes the paired tests for retrieval, with queries as the unit. For classifiers, Yang and Liu (1999, §4) use two units: at the micro level, a sign test and a test of proportions over the individual document–category decisions; at the macro level, sign and t-tests over the per-category F1 values. No significance test was run on this page's Reuters comparisons, so differences between classifiers of a few hundredths in F1 are reported as measured and not as established. [[cross-validation|Cross-Validation]] treats the procedure in general.

## Development sets and the single use of the test set

A **development set**, also called held-out data, is held out from the training documents and used to choose parameters; the test set is then used once, at the end. Manning, Raghavan and Schütze (2008, §13.6, pp. 283–284) put the rule strictly: "you should never run any program on or even look at the test set while developing a text classification system". Those who run many variant systems on one test set and keep the tweaks that worked, they add, have "implicitly tuned their system to the test data". Sebastiani (2002, §4.1) gives the same reason for keeping the validation set apart from the test set: "for the same reason why we do not test a classifier on the documents it has been trained on, we do not test it on the documents it has been optimized on." [[training-validation-and-test-sets|Training, Validation, and Test Sets]] covers the three-way split in general.

The threshold experiment above works this way, and so does the choice of the smoothing constant on a development split in [[naive-bayes|Naive Bayes Classification]]. Sebastiani (2002, §4.1) adds one practical point: once evaluation is done, a classifier is usually retrained on all the labeled documents, and the evaluated score is then "a pessimistic estimate" of the final classifier's, since that classifier was trained on more data.

## Error costs that F1 does not price

Precision, recall and F1 count errors; an application pays for them, and not at one rate. Sebastiani (2002, §7.1.3) gives spam filtering as the standard case: failing to discard a piece of junk mail is "a less serious mistake than discarding a legitimate message". A measure that charges the two errors equally cannot rank filters by what they cost their users. Utility measures assign a gain or loss to each of the four cells, and the threshold then follows from the costs, as [[probability-ranking-principle|The Probability Ranking Principle]] derives, provided the probabilities are calibrated. Sebastiani notes the price: utility values are "extremely application-dependent", so two classifiers evaluated by utility are comparable only under the same utility matrix. In this page's reading, the same holds for a classifier that routes documents to people for review: what matters is the reviewers' workload and what they miss, which precision and recall describe only through a choice of how much each is worth.

## Terms used on this page

- **True positive, false positive, false negative, true negative** (TP, FP, FN, TN): a document assigned to the class and in it, assigned and not in it, in it and not assigned, and neither.
- **Precision**, **recall** and **F1**: $\mathrm{TP}/(\mathrm{TP} + \mathrm{FP})$, $\mathrm{TP}/(\mathrm{TP} + \mathrm{FN})$, and their harmonic mean $2\,\mathrm{TP}/(2\,\mathrm{TP} + \mathrm{FP} + \mathrm{FN})$.
- **Accuracy**: the fraction of all decisions that are correct, true negatives included.
- **False positive rate**: $\mathrm{FP}/(\mathrm{FP} + \mathrm{TN})$, the share of the negative documents assigned to the class.
- **Macro-average** and **micro-average**: the mean of a measure over classes, and the measure computed from contingency tables pooled over classes.
- **Threshold**: the score above which a binary classifier says yes; for Naive Bayes, a value of the log odds.
- **Development set** (held-out data, validation set): labeled documents held out from training and used to choose parameters, kept apart from the test set.
- **Any-of** and **one-of** classification: classes that a document may hold any number of, and classes of which each document holds exactly one.
- **Confusion matrix**: for a one-of problem, the count of documents of each true class assigned to each predicted class.
- **k-fold cross-validation**: training on $k - 1$ of $k$ parts of the data and testing on the remaining one, in rotation.

## Worked problems

Problem 1 is adapted from Manning, Raghavan and Schütze (2008), Exercise 13.6, and checked on this page's matrix. Problems 2 to 4 are posed on the Reuters counts in this page's tables. The arithmetic is rechecked at the end of `tools/experiments/reuters/reuters_more.py`.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 13.6).** In one-of classification every test document has exactly one true class and the classifier assigns it exactly one class. Show that (i) the total number of false positive decisions equals the total number of false negative decisions, and (ii) micro-averaged F1 equals accuracy.

*Solution.* Let there be $N$ test documents, of which $E$ are misclassified. Count the decisions class by class, as one binary decision per document per class.

(i) A correctly classified document is a true positive for its class and a true negative for every other class. It adds nothing to either error count. A misclassified document with true class $a$ and assigned class $b \ne a$ is a false negative for $a$, a false positive for $b$, and a true negative for every other class. It adds exactly one to the total of false negatives and exactly one to the total of false positives. Summing over the documents, the pooled counts are $\mathrm{FP} = E$ and $\mathrm{FN} = E$, so they are equal.

(ii) By the same count the pooled true positives are the correctly classified documents, $\mathrm{TP} = N - E$. Micro-averaged precision is $\mathrm{TP}/(\mathrm{TP} + \mathrm{FP}) = (N - E)/N$, and micro-averaged recall is $\mathrm{TP}/(\mathrm{TP} + \mathrm{FN}) = (N - E)/N$. The harmonic mean of two equal numbers is that number, so micro-averaged F1 is $(N - E)/N$, which is the accuracy.

On the eight-class Reuters matrix, $N = 2{,}190$ and the diagonal holds $687 + 112 + 1{,}056 + 7 + 48 + 81 + 21 + 73 = 2{,}085$ stories, so $E = 105$. Summing the off-diagonal entries by column gives the false positives of each class and by row the false negatives, and both sums are 105. Micro-averaged precision, recall and F1 and accuracy are all $2{,}085/2{,}190 = 0.952$. The identity fails for the any-of setup of the ten binary classifiers, where a story can be assigned several categories or none: there the pooled counts were $\mathrm{FP} = 923$ and $\mathrm{FN} = 126$.

**Problem 2 (counts behind a tuned threshold).** At the default threshold the *grain* classifier has 142 true positives, 109 false positives and 7 false negatives. At the threshold of 17.7 chosen on the development split, its precision is 0.751 and its recall 0.872 on the same 149 grain stories. Recover the three counts at the new threshold, and say what the move bought and what it cost.

*Solution.* The counts are $\mathrm{TP} = 130$, $\mathrm{FP} = 43$ and $\mathrm{FN} = 19$. Recall is $\mathrm{TP}/149$, rounded to 0.872. $\mathrm{TP} = 130$ gives 0.8725, while 129 and 131 give 0.866 and 0.879, so $\mathrm{TP} = 130$ and $\mathrm{FN} = 149 - 130 = 19$. Precision is $130/(130 + \mathrm{FP})$, rounded to 0.751. $\mathrm{FP} = 43$ gives 0.7514, while 42 and 44 give 0.756 and 0.747, so $\mathrm{FP} = 43$. Check: $130/173 = 0.7514$, $130/149 = 0.8725$, and $F_1 = 2 \times 130/(2 \times 130 + 43 + 19) = 260/322 = 0.807$, the value in the table. Raising the threshold removed $109 - 43 = 66$ false positives and lost $142 - 130 = 12$ true positives. The classifier went from assigning $142 + 109 = 251$ stories to assigning 173.

**Problem 3 (the averages over the four smallest categories).** Compute the micro- and macro-averaged F1 of the same classifier over the four smallest categories only: *trade*, *ship*, *wheat* and *corn*. Which is higher?

*Solution.* The macro average is higher, 0.594 against 0.582. From the table of counts:

| Category | TP | FP | FN | F1 |
|---|---|---|---|---|
| trade | 104 | 170 | 13 | 0.532 |
| ship | 75 | 32 | 14 | 0.765 |
| wheat | 65 | 87 | 6 | 0.583 |
| corn | 48 | 90 | 8 | 0.495 |
| Pooled | 292 | 379 | 41 | |

Micro-averaged: precision $292/(292 + 379) = 0.435$, recall $292/(292 + 41) = 0.877$, and F1 $2 \times 292/(2 \times 292 + 379 + 41) = 584/1{,}004 = 0.582$. Macro-averaged F1 is $(0.532 + 0.765 + 0.583 + 0.495)/4 = 0.594$. This is the reverse of the ten-category result. Among these four, the largest category, *trade*, with 117 test stories, is one of the two worst, so the pooled counts are pulled down instead of up. Which average is higher depends on whether the large classes are the easy ones.

**Problem 4 (accuracy against F1 for *trade*).** For the *trade* classifier (104 true positives, 170 false positives, 13 false negatives on 3,019 test stories), compute its accuracy, the accuracy of the classifier that never says "trade", and the F1 of each.

*Solution.* The *trade* classifier is wrong on $170 + 13 = 183$ stories, so its accuracy is $(3{,}019 - 183)/3{,}019 = 0.939$, the lowest of the ten categories. There are $104 + 13 = 117$ trade stories, so the classifier that never says "trade" is wrong on 117 and has accuracy $(3{,}019 - 117)/3{,}019 = 0.961$. By accuracy, doing nothing is the better classifier. By F1 it is not: the *trade* classifier has $2 \times 104/(2 \times 104 + 170 + 13) = 208/391 = 0.532$, and the do-nothing classifier has no true positives and an F1 of 0. The *trade* classifier finds 104 of the 117 trade stories; its accuracy is low only because its 170 false positives outnumber the 117 errors that silence would make.

## What a classifier's score depends on

A classifier's score is fixed as much by three choices as by the classifier: which errors the measure counts, what the average counts equally, and which documents it was measured on. Counting the true negatives made silence the most accurate *corn* classifier. Counting each decision equally put micro-F1 above macro-F1 on ten Reuters categories and below it on the four smallest. Choosing the threshold on a development split rather than from Naive Bayes's miscalibrated probabilities raised *grain* from 0.710 to 0.807 F1. Measuring on the training stories added 0.051 to macro-F1, and changing which stories were held out moved it by up to 0.059 across ten folds. None of these choices is wrong in itself; a number reported without them cannot be checked or compared.

[[vector-space-classification|Vector Space Classification]] measures a second family of classifiers, Rocchio and k nearest neighbors, with the measures set out here, and compares them with Naive Bayes on Reuters; it uses a different set of ten categories (the two largest, *grain* and seven categories ranked 11 to 17 by training size), so its Naive Bayes averages are not comparable with this page's. [[learning-to-rank|Learning to Rank]] turns classification back toward retrieval, learning a ranking function from relevance judgments and evaluating it with ranking measures. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] defines calibration, measures it with reliability diagrams and the expected calibration error, and repairs it by temperature scaling; miscalibration is the kind of error that made the default threshold fail here. [[significance-testing|Comparing Systems with Significance Tests]] supplies the paired tests that decide whether a difference between two classifiers is real.

## References

- Dumais, S., Platt, J., Heckerman, D., and Sahami, M. (1998). Inductive learning algorithms and representations for text categorization. In *Proceedings of CIKM 1998*, 148–155. Cited from Manning, Raghavan, and Schütze (2008, Table 13.9).
- Fan, R.-E., and Lin, C.-J. (2007). A study on threshold selection for multi-label classification. Department of Computer Science, National Taiwan University. Undated technical report; the year is that of the PDF consulted.
- Lewis, D. D. (1995a). Evaluating and optimizing autonomous text classification systems. In *Proceedings of SIGIR 1995*, 246–254. Cited from Sebastiani (2002, §7.1.3).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 8.4, 13.6 and 14.5. Cambridge University Press. Page, table and exercise numbers follow the online edition (2009).
- Sebastiani, F. (2002). Machine learning in automated text categorization. *ACM Computing Surveys*, 34(1), 1–47. Section numbers follow the author's preprint, arXiv:cs/0110053v1 (2001).
- Yang, Y. (1999). An evaluation of statistical approaches to text categorization. *Information Retrieval*, 1(1–2), 69–90. Cited from Sebastiani (2002).
- Yang, Y. (2001). A study of thresholding strategies for text categorization. In *Proceedings of SIGIR 2001*, 137–145. Cited from Fan and Lin (2007).
- Yang, Y., and Liu, X. (1999). A re-examination of text categorization methods. In *Proceedings of SIGIR 1999*, 42–49.
