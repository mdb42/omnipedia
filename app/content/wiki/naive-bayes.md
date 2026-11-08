---
title: Naive Bayes Classification
summary: The standard probabilistic text classifier. Bayes' rule applied to documents, the conditional independence assumption, the multinomial model and its estimates, add-one smoothing, computing in log space, the textbook's worked example, cost, and results on Reuters-21578.
tags: information retrieval, text classification, Naive Bayes, probabilistic models
topic: text-classification
---

Naive Bayes is the classifier most text classification courses teach first. It is derived in a few lines from Bayes' rule, it trains in a single pass over the data, it handles tens of thousands of features without difficulty, and it is often more accurate than its assumptions would suggest. On the ten largest categories of the Reuters-21578 news collection, the version built in this article reaches a micro-averaged F1 of 0.835. It rests on the same conditional independence assumption as the [[binary-independence-model|Binary Independence Model]]: the terms of a document are treated as independent of one another once the class is known. This article derives the classifier, explains how its probabilities are estimated, and works through the textbook's example, following Manning, Raghavan, and Schütze (2008, §13.2). The [[probability-for-information-retrieval|probability primer]] covers the background.

## From Bayes' rule to a classifier

The probability that document $d$ belongs to class $c$ follows from Bayes' rule:

$$P(c \mid d) = \frac{P(d \mid c)\, P(c)}{P(d)}.$$

To classify, choose the class with the highest posterior probability, the **maximum a posteriori** (MAP) class. $P(d)$ is the same for every class, so it can be dropped:

$$c_{\text{map}} = \arg\max_{c \in \mathbb{C}} P(d \mid c)\, P(c).$$

$P(c)$, the **prior**, is how common the class is. $P(d \mid c)$ is the probability of seeing this document if it belongs to class $c$, and estimating it is the difficulty. A document is a sequence of tokens $\langle t_1, t_2, \dots, t_{n_d} \rangle$, and there are far too many possible sequences to estimate their probabilities directly.

## The naive assumption

Naive Bayes assumes that each token is generated independently of the others, given the class, and that its position does not matter:

$$P(d \mid c) = \prod_{k=1}^{n_d} P(t_k \mid c).$$

This is the **multinomial** model. A document is treated as a bag of words drawn one at a time from a class-specific distribution over the vocabulary, so a term occurring three times contributes its probability three times. The assumption is false, since *Hong* makes *Kong* far more likely, and word order matters. It is the same assumption the BIM makes, and it is "naive" for the same reason. Lewis (1998) traced the assumption's long history in retrieval and classification, where it has been used since the 1960s. Why the classifier works well anyway is the subject of [[bernoulli-naive-bayes|the Bernoulli model and why Naive Bayes works]].

The classifier becomes

$$c_{\text{map}} = \arg\max_{c} \; P(c) \prod_{k=1}^{n_d} P(t_k \mid c).$$

## Estimating the parameters

The parameters are estimated from the training set by relative frequencies:

$$\hat{P}(c) = \frac{N_c}{N}, \qquad \hat{P}(t \mid c) = \frac{T_{ct}}{\sum_{t' \in V} T_{ct'}},$$

where $N_c$ is the number of training documents in class $c$, $N$ the total number of training documents, and $T_{ct}$ the number of occurrences of term $t$ in the training documents of class $c$, counting repeats.

### Smoothing

The relative frequency is zero for any term that never occurs in a class's training documents. One such term in a test document makes the whole product zero, however strongly the rest of the document points to that class. With tens of thousands of terms and limited training data, this happens constantly. **Add-one smoothing**, or Laplace smoothing, adds 1 to every count:

$$\hat{P}(t \mid c) = \frac{T_{ct} + 1}{\sum_{t' \in V} T_{ct'} + B},$$

where $B = \lvert V \rvert$ is the vocabulary size, added to the denominator so that the probabilities still sum to 1. Every term then has a small nonzero probability in every class. A more general form adds a constant $\alpha$ instead of 1. It can be tuned, and smaller values often work better for text.

### Computing in log space

Multiplying hundreds of probabilities, each much smaller than 1, produces numbers too small to represent in floating point. Taking logarithms turns the product into a sum, and the logarithm preserves order:

$$c_{\text{map}} = \arg\max_{c} \left[ \log \hat{P}(c) + \sum_{k=1}^{n_d} \log \hat{P}(t_k \mid c) \right].$$

Each term adds evidence for or against each class, weighted by its log probability, and the prior is a starting bias toward common classes. For two classes, the difference of the two sums is a **log odds**, a weighted sum over the document's terms. Naive Bayes is therefore a **linear classifier**, in the same family as the BIM's sum of term weights.

## A worked example

Manning, Raghavan, and Schütze (2008, §13.2) use four training documents, three in class *China* ($c$) and one not ($\bar{c}$, labeled *Japan* below):

| Document | Text | Class |
|---|---|---|
| 1 | Chinese Beijing Chinese | China |
| 2 | Chinese Chinese Shanghai | China |
| 3 | Chinese Macao | China |
| 4 | Tokyo Japan Chinese | Japan |
| test | Chinese Chinese Chinese Tokyo Japan | ? |

The vocabulary has $B = 6$ terms. The *China* documents contain 8 tokens, five of them *Chinese*, and the *Japan* document contains 3 tokens. The priors are $\hat{P}(c) = 3/4$ and $\hat{P}(\bar{c}) = 1/4$. The smoothed conditional probabilities of the test document's terms:

| Term | China | Japan |
|---|---|---|
| Chinese | $(5 + 1)/(8 + 6) = 6/14 = 0.429$ | $(1 + 1)/(3 + 6) = 2/9 = 0.222$ |
| Tokyo | $(0 + 1)/(8 + 6) = 1/14 = 0.071$ | $(1 + 1)/(3 + 6) = 2/9 = 0.222$ |
| Japan | $(0 + 1)/(8 + 6) = 1/14 = 0.071$ | $(1 + 1)/(3 + 6) = 2/9 = 0.222$ |

The test document has *Chinese* three times, *Tokyo* once, and *Japan* once:

$$\hat{P}(c \mid d) \propto \tfrac{3}{4} \cdot \left(\tfrac{3}{7}\right)^3 \cdot \tfrac{1}{14} \cdot \tfrac{1}{14} \approx 0.0003,$$

$$\hat{P}(\bar{c} \mid d) \propto \tfrac{1}{4} \cdot \left(\tfrac{2}{9}\right)^3 \cdot \tfrac{2}{9} \cdot \tfrac{2}{9} \approx 0.0001.$$

The classifier chooses *China*. In log space, using natural logarithms, the scores are −8.108 and −8.907, with the same winner. The three occurrences of *Chinese*, a term much more probable in the *China* class, outweigh the evidence of *Tokyo* and *Japan*. The [[bernoulli-naive-bayes|Bernoulli model]] decides the same example the other way.

## Cost

Training reads every token once to count it, then computes a probability for every term in every class: $O(\lvert \mathbb{D} \rvert L_{\text{ave}} + \lvert \mathbb{C} \rvert \lvert V \rvert)$, where $L_{\text{ave}}$ is the average document length. Classifying a document adds one log probability per token per class: $O(\lvert \mathbb{C} \rvert L_d)$. Both are as cheap as a learning method can be, since even reading the data takes as long as training. That speed is a large part of why Naive Bayes is used on very large collections, such as the 120,000 reviews of my [[goodreads-rating-prediction|Goodreads project]].

## Results on Reuters-21578

The experiments in this topic use the ten largest categories of Reuters-21578 with its standard training and test split: 7,769 training stories and 3,019 test stories. A separate binary classifier was trained for each category, as is usual for multilabel collections. Text was lowercased, tokenized into alphabetic words, filtered with a short stop list (Lucene's English list plus *said*) and by removing one-letter tokens, and stemmed with the original [[porter-stemmer|Porter algorithm]]. With all 18,135 terms of the training vocabulary and add-one smoothing, multinomial Naive Bayes reached a micro-averaged F1 of 0.835 and a macro-averaged F1 of 0.721 on the test stories.

The per-category results show where it struggles:

| Category | F1 | Category | F1 |
|---|---|---|---|
| acq | 0.953 | interest | 0.706 |
| earn | 0.948 | money-fx | 0.703 |
| crude | 0.818 | wheat | 0.583 |
| ship | 0.765 | trade | 0.532 |
| grain | 0.710 | corn | 0.495 |

Large categories with distinctive vocabulary, such as *earn* and *acq* (acquisitions), are classified almost perfectly. Small categories that overlap with others, such as *wheat* and *corn*, nearly all of whose stories are also labeled *grain*, are much harder, because their stories share most of their vocabulary with stories about grain in general. [[classification-evaluation|Evaluating classifiers]] explains the two averages, and [[vector-space-classification|vector space classification]] compares other classifiers on the same data.

## References

- Lewis, D. D. (1998). Naive (Bayes) at forty: The independence assumption in information retrieval. In *Proceedings of ECML 1998*, 4–15.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 13.2. Cambridge University Press.
