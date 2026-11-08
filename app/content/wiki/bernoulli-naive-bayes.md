---
title: The Bernoulli Model and Why Naive Bayes Works
summary: The second event model for Naive Bayes, which records only which terms are present and absent. Its estimates, the worked example where it disagrees with the multinomial model, how the two compare on Reuters as the vocabulary grows, and why a classifier built on a false independence assumption classifies well while estimating probabilities badly.
tags: information retrieval, text classification, Naive Bayes, probabilistic models
topic: text-classification
---

[[naive-bayes|Naive Bayes]] needs a model of how a class generates a document, and there are two natural choices. The **multinomial** model treats a document as a sequence of words drawn one at a time from the class's distribution over the vocabulary, so repeated words count repeatedly. The **Bernoulli** model treats a document as the outcome of one coin flip per vocabulary term, heads if the term appears and tails if not, so it records which terms are present and also which are absent. The two can classify the same document differently, and they behave differently as the vocabulary grows. This article describes the Bernoulli model, compares the two, and then takes up a broader question: why a classifier based on an assumption known to be false works as well as it does.

## The Bernoulli model

For each class $c$ and each term $t$ in the vocabulary $V$, the model has a parameter $P(t \mid c)$, the probability that a document of class $c$ contains $t$ at least once. A document is represented as the set of terms it contains, and its probability given the class multiplies over the *whole vocabulary*:

$$P(d \mid c) = \prod_{t \in V} \begin{cases} P(t \mid c) & \text{if } t \in d, \\ 1 - P(t \mid c) & \text{if } t \notin d. \end{cases}$$

The parameters are estimated from document counts, smoothed by adding one to each of the two outcomes:

$$\hat{P}(t \mid c) = \frac{N_{ct} + 1}{N_c + 2},$$

where $N_{ct}$ is the number of training documents of class $c$ that contain $t$ and $N_c$ the number of training documents of class $c$. This is the same document representation as the [[binary-independence-model|Binary Independence Model]], whose probabilities $p_t$ and $u_t$ are Bernoulli parameters for the relevant and nonrelevant classes.

## Where the two models disagree

The worked example of [[naive-bayes|Naive Bayes classification]] has three training documents of class *China* and one of class *Japan*, and the test document *Chinese Chinese Chinese Tokyo Japan*. The multinomial model chose *China*. The Bernoulli estimates (Manning, Raghavan, and Schütze, 2008, §13.3):

| Term | China, $(N_{ct} + 1)/(3 + 2)$ | Japan, $(N_{ct} + 1)/(1 + 2)$ | In the test document? |
|---|---|---|---|
| Chinese | 4/5 = 0.8 | 2/3 | yes |
| Japan | 1/5 = 0.2 | 2/3 | yes |
| Tokyo | 1/5 = 0.2 | 2/3 | yes |
| Beijing | 2/5 = 0.4 | 1/3 | no |
| Macao | 2/5 = 0.4 | 1/3 | no |
| Shanghai | 2/5 = 0.4 | 1/3 | no |

$$\hat{P}(\textit{China} \mid d) \propto \tfrac{3}{4} \times 0.8 \times 0.2 \times 0.2 \times (1 - 0.4)^3 \approx 0.005,$$

$$\hat{P}(\textit{Japan} \mid d) \propto \tfrac{1}{4} \times \left(\tfrac{2}{3}\right)^3 \times \left(1 - \tfrac{1}{3}\right)^3 \approx 0.022.$$

The Bernoulli model chooses *Japan*. The decisive difference is that it ignores the three occurrences of *Chinese*, counting the term once. In the multinomial model those occurrences multiplied the odds for *China* by $(27/14)^3 \approx 7.2$; here the single presence of *Chinese* multiplies them only by $0.8/(2/3) = 1.2$, far too little to offset *Japan* and *Tokyo*, which are present in the one Japan document but in none of the China documents. The model also counts absences: *Beijing*, *Macao*, and *Shanghai* each appear in China documents, so their absence from the test document counts against *China*, though the decision would be *Japan* even without them. Which answer is right depends on whether repetition and absence carry information in the collection at hand.

## Which model is better?

McCallum and Nigam (1998) compared the two on several text collections. The Bernoulli model performed well with small vocabularies, but its accuracy fell as the vocabulary grew. The multinomial model improved with larger vocabularies and was better overall. One reason is the absence terms. With a vocabulary of tens of thousands of terms, the product over absent terms dominates the Bernoulli score, and most of those absences are uninformative. Long documents also suffer, since a long document is likely to contain many terms that are rare in its class.

The Reuters experiments used throughout this topic show the same pattern. Using the terms selected by mutual information for each category (see [[feature-selection|feature selection]]):

| Features per category | Bernoulli micro-F1 | Bernoulli macro-F1 |
|---|---|---|
| 50 | 0.789 | 0.679 |
| 100 | 0.765 | 0.643 |
| 500 | 0.673 | 0.536 |
| 1,000 | 0.664 | 0.530 |

Of the sizes tried, the Bernoulli model does best with 50 features and degrades steadily as more are added. At 50 features it actually beats the multinomial model with the same features (0.789 against 0.680 micro-F1). But the multinomial model with all 18,135 features reaches 0.835 micro-F1 and 0.721 macro-F1, better than any Bernoulli setting. The Bernoulli model suits short documents and small, carefully chosen vocabularies, and the multinomial model suits everything else.

## Why Naive Bayes works

Both models assume that terms occur independently given the class. For text this is badly wrong: words come in phrases, topics bring clusters of related words, and a document that mentions *Hong* almost certainly mentions *Kong*. Yet Naive Bayes is competitive with far more elaborate methods on many text tasks. The explanation lies in what classification requires.

**Classification needs only the right winner.** A classifier is correct if the true class receives the highest score. The scores need not be accurate probabilities. Domingos and Pazzani (1997) showed that Naive Bayes is optimal under zero-one loss, the loss that counts only whether the chosen class is correct, in many situations where the independence assumption is violated. Violations distort the estimated probabilities, often by large factors, but frequently not enough to change which class is largest.

**Violations push toward the same answer.** Correlated words that indicate a class are counted as independent evidence, so their contribution is counted more than once. When the correlated words all point to the true class, the overcounting makes the classifier more confident without changing its decision.

**The probabilities are poorly calibrated.** The price of double counting is that Naive Bayes's probability estimates are extreme, usually very close to 0 or 1 (Manning, Raghavan, and Schütze, 2008, §13.4). A Naive Bayes classifier that reports 0.999 is not right 99.9 percent of the time. Where calibrated probabilities matter, as in setting a threshold that trades precision for recall, or combining a classifier's output with other evidence, the scores must be recalibrated or another method used.

**Simple models resist overfitting.** With little training data, a model with few parameters, one probability per term per class and nothing for interactions between terms, cannot fit noise in those interactions. Naive Bayes therefore does relatively well on small training sets, which is common in practice.

Its weaknesses are also well understood. Rennie, Shih, Teevan, and Karger (2003) identified several systematic biases in multinomial Naive Bayes for text, such as favoring classes with more training data. They showed that simple corrections, including training on the complement of each class and transforming term frequencies, brought it close to support vector machines. On the Reuters categories here, a [[vector-space-classification|k-nearest-neighbor classifier]] with 10 or more neighbors does better, which is typical of comparisons between Naive Bayes and stronger methods.

## References

- Domingos, P., and Pazzani, M. (1997). On the optimality of the simple Bayesian classifier under zero-one loss. *Machine Learning*, 29(2–3), 103–130.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 13.3–13.4. Cambridge University Press.
- McCallum, A., and Nigam, K. (1998). A comparison of event models for Naive Bayes text classification. In *AAAI-98 Workshop on Learning for Text Categorization*, 41–48.
- Rennie, J. D. M., Shih, L., Teevan, J., and Karger, D. R. (2003). Tackling the poor assumptions of Naive Bayes text classifiers. In *Proceedings of ICML 2003*, 616–623.
