---
title: Vector Space Classification
summary: Classifying documents by their position in the vector space of terms. The contiguity hypothesis, Rocchio classification with class centroids and why it fails for diffuse classes, k nearest neighbors and its dependence on k, a comparison with Naive Bayes on Reuters, and linear classifiers and the bias-variance trade-off.
tags: information retrieval, text classification, vector space model, nearest neighbors
topic: text-classification
---

[[naive-bayes|Naive Bayes]] classifies a document by asking which class would most probably have generated its words. A different approach asks which documents the new one most resembles. In the [[vector-space-model|vector space model]], every document is a weighted term vector, and [[cosine-similarity|cosine similarity]] measures how alike two documents are. If documents of the same class lie near one another in that space, a new document can be classified by where it falls. This is **vector space classification**. It reuses the representation built for retrieval rather than a probabilistic model of text. This article describes its two classic methods, Rocchio and k nearest neighbors, and compares them with Naive Bayes on Reuters.

## The contiguity hypothesis

Vector space classifiers rest on the **contiguity hypothesis**: documents in the same class form a contiguous region of the space, and regions of different classes do not overlap (Manning, Raghavan, and Schütze, 2008, ch. 14). Whether it holds depends on the representation. With TF-IDF vectors, documents about grain share vocabulary such as *wheat*, *tonnes*, and *harvest*, and so cluster together. A class defined by something other than topic, such as the author's gender or a document's date, may not form a region at all, and no vector space classifier will learn it well.

## Rocchio classification

**Rocchio classification** represents each class by its **centroid**, the average of the length-normalized vectors of its training documents, and assigns a new document to the class whose centroid is nearest. It adapts the centroid computation of [[vector-space-model-limits|Rocchio relevance feedback]] to classification. Training is a single pass to compute the centroids, and classification needs one similarity per class. For two classes, the boundary between them is a hyperplane, so Rocchio is a **linear classifier**.

Its weakness is the assumption that one point can represent a class. That works when a class's documents form one roughly spherical cloud. It fails when a class is spread out or made of several separate groups. In a binary setup, the "not in class" side is exactly that kind of class: the centroid of all non-grain stories averages together earnings reports, acquisitions, currency news, and everything else, and lies near none of them (Manning, Raghavan, and Schütze, 2008, §14.2).

## k nearest neighbors

**k nearest neighbors** (kNN) keeps every training document and classifies a new document by looking at the $k$ training documents most similar to it. In its simplest form, the class held by the majority of the neighbors wins. A common refinement weights each neighbor's vote by its similarity, so closer neighbors count more. kNN needs no training at all, and it can represent classes of any shape, since a class is just the set of regions where its examples lie. It is not a linear classifier.

The choice of $k$ matters. With $k = 1$, the classifier copies the label of the single most similar document, which makes it sensitive to noise and to mislabeled training examples. Larger values smooth over noise, but if $k$ is too large, the neighborhood takes in documents from other classes and the classifier drifts toward predicting the most common classes. Small odd values such as 3 or 5 are common, and values from 10 to 100 are also used for text.

kNN's cost falls at classification time, when the new document must be compared with the training documents. With an [[inverted-index|inverted index]] over the training set, only training documents sharing a term with the new one are compared, using the same accumulation as [[computing-vector-scores|computing vector scores]]. In effect, kNN classification is a search with the new document as the query.

## A comparison on Reuters

The three classifiers were run on the ten largest Reuters-21578 categories, with the same training and test stories and the same text processing as in [[naive-bayes|Naive Bayes classification]]. One binary classifier was built per category. For the vector space methods, documents were represented as length-normalized TF-IDF vectors with logarithmic term frequency. Rocchio compared a story's cosine similarity with two length-normalized centroids, one for the category's training stories and one for all other training stories. kNN weighted each neighbor's vote by its cosine similarity and assigned the category when the neighbors in it held more than half the total weight.

| Classifier | Micro-F1 | Macro-F1 |
|---|---|---|
| Rocchio | 0.715 | 0.593 |
| kNN, $k = 1$ | 0.745 | 0.703 |
| Multinomial Naive Bayes | 0.835 | 0.721 |
| kNN, $k = 5$ | 0.819 | 0.763 |
| kNN, $k = 10$ | 0.846 | 0.786 |
| kNN, $k = 30$ | 0.875 | 0.793 |

Rocchio did worst, as the diffuse "not in category" class predicts. With a single neighbor, kNN was noisy and fell below Naive Bayes on micro-F1. With 10 neighbors it edged past Naive Bayes on micro-F1 and clearly beat it on macro-F1, and with 30 it was the best of the three on both. Its macro-F1 of 0.793 at $k = 30$, against 0.721 for Naive Bayes, suggests that its advantage is larger on the small categories, which carry more weight in the macro average. A plausible reason is that kNN can follow the shape of a small class's region rather than averaging the class away.

These results agree with the broader literature. In Yang and Liu's (1999) comparison on Reuters, support vector machines and kNN were the strongest of the methods tested, and Naive Bayes the weakest, with the largest differences on categories with few training examples. The comparison has limits. Naive Bayes was not tuned here, Rocchio's negative centroid could be improved, and kNN's threshold could be adjusted per category.

## Linear classifiers and the bias-variance trade-off

Rocchio and Naive Bayes are both linear classifiers. Each defines, for a pair of classes, a hyperplane in the term space and assigns documents according to which side they fall on. They differ only in how they choose the hyperplane. Other linear methods choose it more directly. **Support vector machines** choose the hyperplane that separates the classes with the largest margin. Joachims (1998) found that they substantially outperformed the methods then standard for text, and they remained the strongest text classifiers for many years. **Logistic regression** chooses it to maximize the likelihood of the training labels and usually produces much better calibrated probabilities than Naive Bayes.

The comparison between linear classifiers and kNN illustrates the **bias-variance trade-off** (Manning, Raghavan, and Schütze, 2008, §14.6). A linear classifier has high bias: it can only draw a flat boundary, and it errs consistently where the true boundary is curved. In exchange it has low variance, since small changes in the training data move the boundary little. kNN has low bias, since it can follow any boundary, and high variance, since its decisions depend on exactly which training documents lie nearby. With a single neighbor, the variance dominates. Raising $k$ trades some of that variance for bias, and on Reuters the trade improved accuracy up to at least $k = 30$. Which side of the trade-off wins depends on the data. Here, kNN's flexibility beat the two linear classifiers. But a well-trained linear classifier such as a support vector machine usually matches or beats kNN on text, whose many features make classes close to linearly separable, and it classifies far faster. Today, fine-tuned neural language models dominate it, by learning a nonlinear representation of the text on which a simple final layer can separate the classes.

## References

- Joachims, T. (1998). Text categorization with support vector machines: Learning with many relevant features. In *Proceedings of ECML 1998*, 137–142.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 14. Cambridge University Press.
- Yang, Y., and Liu, X. (1999). A re-examination of text categorization methods. In *Proceedings of SIGIR 1999*, 42–49.
