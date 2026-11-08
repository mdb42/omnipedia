---
title: Evaluating Classifiers
summary: How to measure a text classifier. Per-class precision, recall, and F1, micro- versus macro-averaging with worked examples, accuracy and confusion matrices for multiclass problems, the baselines a result must beat, and why classifiers must be tested on documents they were not trained on, with the size of the difference measured on Reuters.
tags: information retrieval, text classification, evaluation
topic: text-classification
---

A classifier that labels every Reuters story "not about corn" is right 98 percent of the time, since only 56 of the 3,019 test stories are about corn. It is also useless. Evaluating classifiers raises the problems familiar from [[retrieval-evaluation|retrieval evaluation]], namely skewed classes and the inadequacy of accuracy, along with two problems of its own. With many classes, results must be combined, and there are two ways to do it that answer different questions. And a classifier is built from data, so it must be evaluated on data it did not learn from. This article covers both, using the Reuters experiments from this topic.

## Per-class measures

For a binary classifier deciding whether documents belong to class $c$, each test document falls into one of four cells: true positive, false positive, false negative, or true negative, as in [[precision-and-recall|precision and recall]]. **Precision** is the fraction of documents assigned to $c$ that belong to it, **recall** the fraction of documents in $c$ that were assigned to it, and **F1** their harmonic mean. For skewed classes these are far more informative than accuracy, for the reason in the corn example: true negatives dominate, so accuracy rewards doing nothing.

## Combining classes: micro and macro

A collection with many classes produces a precision, recall, and F1 for each. There are two ways to summarize them (Manning, Raghavan, and Schütze, 2008, §13.6; Sebastiani, 2002):

- **Macro-averaging** computes the measure for each class, then averages the per-class values. Every class counts equally.
- **Micro-averaging** pools the counts of all classes, the total true positives, false positives, and false negatives, into one table, then computes the measure once. Every positive decision and every missed positive counts equally, so large classes dominate.

The textbook's example has two classes:

| Class | True positives | False positives | Precision |
|---|---|---|---|
| Class 1 | 10 | 10 | 10/20 = 0.50 |
| Class 2 | 90 | 10 | 90/100 = 0.90 |
| Macro-averaged precision | | | (0.50 + 0.90)/2 = 0.70 |
| Micro-averaged precision | 100 | 20 | 100/120 = 0.83 |

The micro average is close to the large class's precision, and the macro average gives the small class equal weight.

On the ten largest Reuters categories, multinomial [[naive-bayes|Naive Bayes]] scored a micro-averaged F1 of 0.835 and a macro-averaged F1 of 0.721. The gap reflects the per-category results. The two largest categories, *earn* and *acq*, together hold 65 percent of the positive test instances, 1,806 of 2,787, and are classified almost perfectly, with F1 above 0.94. Small categories such as *corn* and *wheat* score below 0.6. The micro average says the classifier makes mostly correct decisions. The macro average says it is much weaker on small categories. Which matters depends on the application: a system routing news to desks of equal importance should care about the macro average, while one measuring the overall error rate of an automated pipeline might report the micro average. Reporting both is standard.

## Multiclass problems

When each document belongs to exactly one of several classes, as with the star rating of a review, **accuracy**, the fraction of documents assigned the correct class, becomes meaningful again, because every document has one correct label. It is still incomplete. A **confusion matrix**, with true classes as rows and predicted classes as columns, shows which classes are confused with which. Per-class precision and recall, macro-averaged, show whether rare classes are handled at all.

For ordered classes, such as ratings from one to five stars, the confusion matrix reveals something accuracy hides. Predicting four stars for a five-star review is a smaller error than predicting one star, but accuracy counts both as simply wrong. Measures that account for distance, such as mean absolute error or weighted kappa, suit such problems better. The [[goodreads-rating-prediction|Goodreads project]] is an example.

## Baselines

A score means little without a point of comparison. Useful baselines include:

- **The majority class**, always predicting the most common class. For skewed multiclass problems this can be strong. In the [[goodreads-rating-prediction|Goodreads project]], 36.1 percent of reviews have four stars, so always predicting four stars is 36.1 percent accurate.
- **Chance**, predicting classes at random. For five equally likely classes, chance accuracy is 20 percent. This is the right comparison only when the classes are roughly balanced. When they are not, the majority-class baseline is the honest one.
- **A simple standard method**, such as Naive Bayes, which any more elaborate method should be shown to beat.

A classifier's accuracy should be reported alongside the majority-class baseline, so that readers can see how much the classifier actually learned.

## Train, test, and the cost of evaluating on training data

A classifier is fitted to its training data, so its performance on that data overstates its performance on new documents, a gap caused by overfitting. Reported results must come from a **test set** kept entirely apart from training, including from any tuning of parameters or [[feature-selection|selection of features]] (Manning, Raghavan, and Schütze, 2008, §13.6; Sebastiani, 2002).

The size of the gap can be measured directly. The Naive Bayes classifiers trained on Reuters were evaluated twice, once on the 7,769 training stories they were built from and once on the 3,019 held-out test stories:

| Evaluated on | Micro-F1 | Macro-F1 |
|---|---|---|
| The training stories | 0.861 | 0.772 |
| The held-out test stories | 0.835 | 0.721 |

Evaluating on training data overstated micro-F1 by 0.026 and macro-F1 by 0.051. The larger gap in the macro average suggests the inflation is greater for the small categories, where the classifier fits its few training examples most closely. Naive Bayes is a simple model, so its gap is modest. For flexible models, which can memorize their training data, evaluation on training data can be arbitrarily misleading.

When labeled data is scarce, **k-fold cross-validation** makes better use of it. Divide the data into $k$ parts, train on $k - 1$ of them and test on the remaining one, rotate through all $k$ parts, and average the results (Sebastiani, 2002). Every document is used for testing exactly once, and never by a model that was trained on it. Any step that uses the labels must happen inside each training fold, as [[feature-selection|feature selection]] explains. For parameter tuning, a third set, a **development set**, is held out from training and used to choose parameters, so that the test set is touched only once, at the end.

## Beyond accuracy

As with retrieval, the measures here are proxies for what users need. A spam filter's costs are asymmetric, since losing a real message is worse than letting one spam message through, so its threshold should reflect the costs, as in the [[probability-ranking-principle|cost-sensitive Probability Ranking Principle]]. A classifier that routes documents to people for review should be judged by the reviewers' workload and what they miss, not by F1 alone. The measures in this article are the starting point for such judgments, not a substitute for them.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 13.6 and 14.5. Cambridge University Press.
- Sebastiani, F. (2002). Machine learning in automated text categorization. *ACM Computing Surveys*, 34(1), 1–47.
