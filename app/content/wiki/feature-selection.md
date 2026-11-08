---
title: Feature Selection
summary: Choosing which terms a classifier should use. Why to select features, mutual information and the χ² statistic computed on the textbook's worked example, frequency-based selection, the terms each method picks for a Reuters category, how selection affects accuracy on Reuters, and the pitfalls of selecting features on test data.
tags: information retrieval, text classification, feature selection, mutual information
topic: text-classification
---

The training stories of the Reuters-21578 collection contain 18,135 distinct terms after stemming. A classifier deciding whether a story is about grain does not need most of them. *Wheat*, *tonne*, *corn*, and *USDA* say a great deal about grain, while *Tuesday* and *spokesman* say nothing. **Feature selection** keeps a subset of the terms and discards the rest before the classifier is trained. This article explains the reasons for doing so, the two standard measures for choosing terms, and what selection actually does to accuracy on Reuters, which turns out to be less than the textbook suggests.

## Why select features

Feature selection serves two purposes (Manning, Raghavan, and Schütze, 2008, §13.5):

- **Efficiency.** Fewer features mean smaller models and faster training and classification. For methods whose cost grows with the number of features, the saving can be large.
- **Removing noise features.** A term that by chance occurs more often in one class's training documents can mislead the classifier on new documents, a form of overfitting. Removing such **noise features** can improve accuracy.

The usual procedure is simple. For each class, compute a utility score for every term, rank the terms by it, and keep the top $k$. In a multilabel setting, each binary classifier gets its own set of features. The measures differ in what "utility" means.

## Mutual information

**Mutual information** (MI) measures how much knowing whether a term occurs in a document reduces uncertainty about whether the document belongs to the class. Let $U$ be a random variable that is 1 if the document contains term $t$ and 0 otherwise, and $C$ one that is 1 if the document is in class $c$ and 0 otherwise. Then

$$I(U; C) = \sum_{e_t \in \{1, 0\}} \sum_{e_c \in \{1, 0\}} P(U = e_t, C = e_c) \log_2 \frac{P(U = e_t, C = e_c)}{P(U = e_t)\, P(C = e_c)}.$$

The measure is zero when the term's occurrence is independent of the class and largest when the term predicts the class perfectly. In terms of document counts $N_{11}$ (documents containing the term and in the class), $N_{10}$ (containing the term, not in the class), $N_{01}$ (in the class, not containing the term), and $N_{00}$ (neither), with $N$ the total, it is

$$I = \frac{N_{11}}{N} \log_2 \frac{N N_{11}}{N_{1.} N_{.1}} + \frac{N_{01}}{N} \log_2 \frac{N N_{01}}{N_{0.} N_{.1}} + \frac{N_{10}}{N} \log_2 \frac{N N_{10}}{N_{1.} N_{.0}} + \frac{N_{00}}{N} \log_2 \frac{N N_{00}}{N_{0.} N_{.0}},$$

where $N_{1.} = N_{11} + N_{10}$ is the number of documents containing the term, $N_{.1} = N_{11} + N_{01}$ the number in the class, and similarly for $N_{0.}$ and $N_{.0}$. A cell with a count of zero contributes zero, since $x \log x \to 0$ as $x \to 0$. The other three cells must still be included. Skipping the whole term when one cell is zero is a common implementation mistake.

### A worked example

Manning, Raghavan, and Schütze (2008, §13.5.1) take the class *poultry* and the term *export* in the Reuters-RCV1 collection:

| | In *poultry* | Not in *poultry* |
|---|---|---|
| Contains *export* | $N_{11} = 49$ | $N_{10} = 27{,}652$ |
| Lacks *export* | $N_{01} = 141$ | $N_{00} = 774{,}106$ |

With $N = 801{,}948$, the formula gives $I \approx 0.0001105$ bits. The value is tiny in absolute terms because *poultry* is a rare class, so even a perfect predictor of it could remove little uncertainty about a random document. Only the ranking of MI values among terms matters for selection.

Mutual information in this sense, an expectation over all four cells, is what other authors call **information gain**. The name "mutual information" is sometimes used instead for the *pointwise* quantity $\log \frac{P(t, c)}{P(t)\,P(c)}$, which looks at only one cell. In Yang and Pedersen's (1997) comparison, information gain was among the best selection measures and pointwise mutual information among the worst, because it favors rare terms. Comparisons across papers should check which quantity is meant.

## The χ² statistic

The **χ² test** of independence asks whether the term's occurrence and the class's occurrence are independent. It compares the observed count in each cell with the count expected if they were:

$$X^2 = \sum_{e_t \in \{0, 1\}} \sum_{e_c \in \{0, 1\}} \frac{(N_{e_t e_c} - E_{e_t e_c})^2}{E_{e_t e_c}},$$

where the expected count $E_{e_t e_c}$ is $N$ times the product of the two marginal probabilities. For a two-by-two table there is a direct formula:

$$X^2 = \frac{N (N_{11} N_{00} - N_{10} N_{01})^2}{(N_{11} + N_{01})(N_{11} + N_{10})(N_{10} + N_{00})(N_{01} + N_{00})}.$$

For *export* and *poultry*, the expected count of documents in both is

$$E_{11} = N \times \frac{N_{1.}}{N} \times \frac{N_{.1}}{N} \approx 6.6,$$

but 49 are observed. The formula gives $X^2 \approx 284$, far above 10.83, the value needed to reject independence at the 0.001 level. *Export* is strongly associated with *poultry*, as one might expect for a category about the poultry trade.

χ² is a statistical test used here as a ranking score. The statistical objections to that use, such as the many tests run at once and the missing continuity correction for a two-by-two table, matter little, since only the ranking is used, not the significance level (Manning, Raghavan, and Schütze, 2008, §13.5.2). A real weakness is that a test of significance favors rare terms. A term that occurs in only a few documents, all of them in the class, is highly significant but says little about most documents, so χ² selects more such rare terms than mutual information does (§13.5.5).

## Frequency

The simplest measure keeps the terms that occur in the most documents of the class. It is cheap, and it removes rare terms that are likely to be noise. But it also keeps common words that occur everywhere, which have no power to distinguish the class.

## What each method selects

For the Reuters category *grain*, the ten terms each method chose from the training stories, after stemming:

| Method | Top ten terms |
|---|---|
| Mutual information | agricultur, corn, crop, depart, export, grain, lt, tonn, usda, wheat |
| χ² | agricultur, barlei, corn, crop, farmer, grain, maiz, tonn, usda, wheat |
| Frequency | agricultur, corn, export, from, grain, ha, mln, tonn, wheat, year |

χ² picks the most specific vocabulary, such as *barley*, *maize*, and *farmer*. Frequency picks generic words that happen to be common in grain stories, such as *from*, *has* (stemmed to `ha`), *mln*, and *year*. Mutual information's list includes `lt`, which is not a word at all. It is a fragment of the HTML entity `&lt;`, which the Reuters text uses to encode the opening angle bracket before company names. Because company names are rare in grain stories and common elsewhere, its *absence* is informative, and mutual information, which rewards negative as well as positive association, ranks it highly. The example is a reminder that feature selection inherits every artifact of [[tokenization|tokenization]].

## The effect on accuracy

Multinomial Naive Bayes was trained on the ten largest Reuters categories with the top $k$ features per category under each measure, and evaluated on the standard test stories:

| Features per category | MI micro / macro F1 | χ² micro / macro F1 | Frequency micro / macro F1 |
|---|---|---|---|
| 10 | 0.781 / 0.686 | 0.787 / 0.638 | 0.742 / 0.652 |
| 50 | 0.680 / 0.557 | 0.798 / 0.716 | 0.771 / 0.659 |
| 100 | 0.676 / 0.548 | 0.746 / 0.651 | 0.776 / 0.666 |
| 500 | 0.710 / 0.576 | 0.711 / 0.576 | 0.792 / 0.668 |
| 1,000 | 0.735 / 0.602 | 0.723 / 0.587 | 0.778 / 0.649 |
| 5,000 | 0.779 / 0.650 | 0.781 / 0.654 | 0.807 / 0.686 |
| All 18,135 | 0.835 / 0.721 | | |

In this setup, no feature set beat using all the features. The textbook reports that on a larger Reuters collection, RCV1, multinomial Naive Bayes with 10 to 100 features selected by mutual information outperformed the same classifier with all features by about 0.1 in F1 (Manning, Raghavan, and Schütze, 2008, §13.5.1). That did not happen here, and the curves are not even monotonic. Mutual information does worst between 50 and 100 features, where χ² does best. A plausible reason is that mutual information rewards negative association as well as positive, so it selects terms like `lt` whose *absence* indicates the class. A multinomial classifier can only use the terms present in a document, so such features waste much of a small budget.

The results still show the main practical value of selection. With only 50 features per category, 0.3 percent of the vocabulary, χ² selection came within 0.005 of the full model's macro-F1, though 0.037 below it on micro-F1, and the result was sensitive to the exact number of features. Yang and Pedersen (1997) reported the same finding with other classifiers: information gain and χ² could remove the great majority of terms with little or no loss of accuracy. Selection buys efficiency cheaply, and whether it also improves accuracy depends on the classifier, the collection, and the measure. Forman (2003), in a larger comparison, found a measure called bi-normal separation best overall, especially for highly skewed classes, with information gain a strong choice when only a few features are kept. The [[bernoulli-naive-bayes|Bernoulli model]], whose scores multiply over every vocabulary term, benefits from selection far more than the multinomial model does.

## Selecting on training data only

Feature selection uses the class labels, so it is part of training. Selecting features using all the labeled data, then splitting the data for training and testing or for cross-validation, lets the test labels influence which features the classifier sees. Test results then overstate how the classifier will do on new data. Selection must be repeated inside each training split, using only that split's labels (see [[classification-evaluation|evaluating classifiers]]).

## References

- Forman, G. (2003). An extensive empirical study of feature selection metrics for text classification. *Journal of Machine Learning Research*, 3, 1289–1305.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 13.5. Cambridge University Press.
- Yang, Y., and Pedersen, J. O. (1997). A comparative study on feature selection in text categorization. In *Proceedings of ICML 1997*, 412–420.
