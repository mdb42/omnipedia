---
title: Predicting Star Ratings from Review Text
summary: My CSC 790 term project with James R. Brown, which classified Goodreads reviews into one to five stars with multinomial Naive Bayes. The data and pipeline, what the results measure, why middle ratings are hard, and what I would change in light of the rest of this topic.
tags: information retrieval, text classification, Naive Bayes, sentiment analysis, project
topic: text-classification
---

For our term project in CSC 790, James R. Brown and I built a system that searches, classifies, and clusters book reviews from Goodreads. This article is about the classification part. The task was to predict a review's star rating, from one to five, from its text alone. It is a five-class [[text-classification-problem|text classification]] problem, a form of sentiment analysis, and a good test of what [[naive-bayes|Naive Bayes]] can and cannot do. The code is in the [Goodreads repository](https://github.com/mdb42/goodreads). Looking back at the project after writing the rest of this topic, I can describe both what it showed and how its evaluation should have been done differently.

## Data and pipeline

The reviews come from the UCSD Book Graph, a large collection of Goodreads data gathered for research on recommendation and review analysis (Wan and McAuley, 2018; Wan et al., 2019). Our desktop application, written in Python with a PyQt6 interface, loaded the data into SQLite and built an inverted index over 1.26 million reviews and 540,135 distinct terms for searching with the [[binary-independence-model|Binary Independence Model]]. For classification we worked with a set of 120,000 reviews and their ratings.

The classifier is multinomial Naive Bayes with add-one smoothing, implemented directly from the algorithm in Manning, Raghavan, and Schütze (2008, §13.2). Reviews pass through the same [[text-processing-and-indexing|text processing]] as the search index: tokenization, stop-word removal, and Porter stemming. We also implemented [[feature-selection|mutual information feature selection]], with χ² and frequency-based selection started but not finished, though the final runs used the full vocabulary.

## Results

| Measure | Value |
|---|---|
| Accuracy | 0.607 |
| Macro-averaged precision | 0.636 |
| Macro-averaged recall | 0.495 |
| Macro-averaged F1 | 0.517 |

The classifier chose the correct rating for about 61 percent of the 120,000 reviews. Its confusion matrix showed the pattern that sentiment classifiers commonly show. Reviews at the extremes, one star and five stars, were classified well, because their language is strongly positive or strongly negative. Reviews of two, three, and four stars were much harder, because they mix praise and criticism, and the words that distinguish a three-star review from a four-star one are subtle. Macro-averaged recall below 0.5, while accuracy is above 0.6, says the same thing in numbers: the classifier did well on the common classes and poorly on the rarer middle ones.

## What the numbers measure

Reviewing the code for this article, I found that both evaluations in the project score the model on the same reviews it was trained on. The training routine fits a single model to all 120,000 reviews and then evaluates it on them, and the separate evaluation routine does the same. Its documentation describes five-fold cross-validation, but the code does not implement it. The reported figures are therefore training-set results, and as [[classification-evaluation|evaluating classifiers]] explains, these overstate performance on new reviews. On Reuters, the same kind of comparison overstated Naive Bayes's macro-F1 by about 0.05. The gap for our classifier is probably of a similar order, since Naive Bayes is a simple model and 120,000 reviews is a large training set, but the held-out figure was not measured.

The comparison point matters too. Twenty percent is the accuracy of guessing at random among five equally likely ratings. Goodreads ratings are not equally likely: four- and five-star reviews are far more common than one- and two-star ones, so a classifier that always predicted the most common rating would score well above 20 percent. The honest baseline is that majority-class accuracy, which we did not report.

## What I would change

1. **Evaluate on held-out reviews.** Implement the five-fold cross-validation the code describes, or at least a fixed train and test split, and keep any feature selection or tuning inside the training folds.
2. **Report the majority-class baseline** alongside accuracy, so that readers can see how much the classifier learned beyond the class distribution.
3. **Treat the ratings as ordered.** Predicting four stars for a five-star review is a smaller error than predicting one star. Mean absolute error, or a confusion matrix read with that in mind, describes performance better than accuracy, and regression or ordinal classification methods use the order directly.
4. **Address class imbalance.** Naive Bayes's priors push predictions toward the common ratings. Comparing macro-averaged results, adjusting the priors, or rebalancing the training data would show how much of the low recall on middle ratings comes from imbalance.
5. **Fix the mutual information computation.** Our implementation skips a class's entire contribution when any of its four cell counts is zero, rather than treating only the empty cell as contributing zero. That understates the information of terms that perfectly separate a class, which are among the most useful.
6. **Compare stronger classifiers.** On Reuters, [[vector-space-classification|k nearest neighbors]] beat Naive Bayes clearly. Logistic regression or a support vector machine would be the natural next comparison, and a fine-tuned language model the current state of the art for sentiment.

None of this changes what the project demonstrated. A simple probabilistic classifier, written from scratch, can read a review and recognize strong sentiment reliably, and it struggles in exactly the places where human readers might also disagree about the rating.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 13. Cambridge University Press.
- Wan, M., and McAuley, J. (2018). Item recommendation on monotonic behavior chains. In *Proceedings of RecSys 2018*, 86–94.
- Wan, M., Misra, R., Nakashole, N., and McAuley, J. (2019). Fine-grained spoiler detection from large-scale review corpora. In *Proceedings of ACL 2019*, 2605–2610.
