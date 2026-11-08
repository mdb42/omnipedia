---
title: Probability for Information Retrieval
summary: The probability needed for probabilistic retrieval models. Events and random variables, joint and conditional probability, the chain rule, Bayes' rule with a relevance example, odds and log odds, conditional independence, and estimating probabilities from counts with smoothing.
tags: information retrieval, probability, probabilistic models
topic: probabilistic-retrieval
---

One percent of the documents in a collection are relevant to a query. A particular term appears in 80 percent of the relevant documents but only 5 percent of the others. If a document contains the term, how likely is it to be relevant? The answer, about 14 percent, follows from a few rules of probability. The same rules, applied term by term, produce the [[binary-independence-model|Binary Independence Model]] and the weight of every term in [[okapi-bm25|BM25]]. This article reviews the probability that the derivations in this topic rely on, using retrieval examples throughout and following Manning, Raghavan, and Schütze (2008, §11.1 and §11.3.2).

## Events, random variables, and the basic rules

A **probability** $P(A)$ measures how likely an event $A$ is, on a scale from 0 (impossible) to 1 (certain). Two rules follow from the axioms:

- The probabilities of all possible outcomes sum to 1.
- The **complement** of $A$, the event that $A$ does not happen, has probability $P(\bar{A}) = 1 - P(A)$.

A **random variable** assigns a value to each outcome. Many retrieval models use binary random variables. $R$ is 1 if a document is relevant and 0 if not, and $x_t$ is 1 if a document contains term $t$ and 0 if not. Writing $P(R = 1)$ means the probability that a document drawn at random is relevant.

## Joint and conditional probability

The **joint probability** $P(A, B)$ is the probability that both $A$ and $B$ occur. The **conditional probability** $P(A \mid B)$ is the probability of $A$ given that $B$ is known to have occurred:

$$P(A \mid B) = \frac{P(A, B)}{P(B)}, \qquad \text{provided } P(B) > 0.$$

Conditioning restricts attention to the outcomes in which $B$ happened. $P(x_t = 1 \mid R = 1)$ is the fraction of relevant documents that contain $t$. $P(R = 1 \mid x_t = 1)$ is the fraction of documents containing $t$ that are relevant. These are different quantities, and confusing them is a common error in probabilistic reasoning. Retrieval needs the second, but data about relevant documents naturally gives the first.

Rearranging the definition gives the **chain rule**, $P(A, B) = P(A \mid B)\, P(B) = P(B \mid A)\, P(A)$. It extends to any number of events:

$$P(A, B, C) = P(A \mid B, C)\, P(B \mid C)\, P(C).$$

The **law of total probability** splits an event by cases: $P(B) = P(B \mid A)\, P(A) + P(B \mid \bar{A})\, P(\bar{A})$.

## Bayes' rule

Equating the two forms of the chain rule and dividing by $P(B)$ gives **Bayes' rule**, which turns one conditional probability into the other:

$$P(A \mid B) = \frac{P(B \mid A)\, P(A)}{P(B)}.$$

$P(A)$ is the **prior** probability of $A$, before $B$ is observed. $P(A \mid B)$ is the **posterior**, after. $P(B \mid A)$ is the **likelihood** of the evidence under $A$.

For the opening example, the prior probability of relevance is $P(R = 1) = 0.01$, the term appears in relevant documents with probability $P(x_t = 1 \mid R = 1) = 0.8$, and in nonrelevant documents with probability $P(x_t = 1 \mid R = 0) = 0.05$. By Bayes' rule, with the denominator expanded by total probability,

$$P(R = 1 \mid x_t = 1) = \frac{0.8 \times 0.01}{0.8 \times 0.01 + 0.05 \times 0.99} = \frac{0.008}{0.0575} \approx 0.139.$$

The term is strong evidence, since it is sixteen times as common in relevant documents, yet a document containing it is still more likely nonrelevant than relevant. The prior is so low that even strong evidence leaves the posterior at 14 percent. That is typical of retrieval: relevant documents are rare, so any single clue is weak, and models must combine many clues.

## Odds and log odds

The **odds** of an event are the ratio of its probability to the probability of its complement:

$$O(A) = \frac{P(A)}{1 - P(A)}.$$

A probability of 0.5 is odds of 1. Odds range from 0 to infinity, and they increase whenever the probability does, so ranking by odds gives the same order as ranking by probability. In odds form, Bayes' rule becomes a multiplication:

$$O(R \mid x_t) = O(R) \times \frac{P(x_t \mid R = 1)}{P(x_t \mid R = 0)}.$$

The second factor is the **likelihood ratio**. In the example, the prior odds are $0.01/0.99 \approx 0.0101$, the likelihood ratio is $0.8/0.05 = 16$, and the posterior odds are $0.0101 \times 16 \approx 0.162$, which corresponds to the probability 0.139 found above. The troublesome denominator $P(x_t)$ has disappeared, which is exactly why the BIM derivation ranks by odds rather than probability.

Taking logarithms turns the multiplication into addition:

$$\log O(R \mid x_t) = \log O(R) + \log \frac{P(x_t \mid R = 1)}{P(x_t \mid R = 0)}.$$

Evidence now adds. Each piece of evidence contributes its log likelihood ratio, and a ranking function becomes a sum of term weights. The logarithm also preserves order, so the ranking is still unchanged.

## Conditional independence

Two events are **independent** if $P(A, B) = P(A)\, P(B)$. They are **conditionally independent given $C$** if

$$P(A, B \mid C) = P(A \mid C)\, P(B \mid C).$$

The BIM and [[naive-bayes|Naive Bayes]] assume that terms are conditionally independent given relevance. Then the likelihood ratio for a whole document is the product of the per-term ratios, and the log odds are a sum of per-term weights.

Suppose a second term appears in 60 percent of relevant documents and 10 percent of nonrelevant ones, a likelihood ratio of 6. If the two terms are conditionally independent given relevance, a document containing both has posterior log odds

$$\log 0.0101 + \log 16 + \log 6 = -4.5951 + 2.7726 + 1.7918 \approx -0.031,$$

using natural logarithms. That corresponds to odds of 0.970 and a probability of 0.492. Two pieces of evidence that are each strong but individually insufficient together raise a 1 percent prior to nearly even odds. Real terms are not conditionally independent, since terms about the same subject tend to occur together, so this calculation overcounts correlated evidence. The models work anyway because ranking depends only on the order of the scores, a point taken up in the [[binary-independence-model|BIM article]].

## Estimating probabilities from counts

Models need numbers for quantities like $P(x_t = 1 \mid R = 1)$. The natural estimate is a relative frequency. If 8 of 10 known relevant documents contain $t$, estimate 0.8. This is the **maximum likelihood estimate**, the value that makes the observed data most probable.

Maximum likelihood estimates fail on small samples. If none of 10 relevant documents contains a term, the estimate is 0, and a log odds weight becomes infinite. If all 10 contain it, $1 - p = 0$ and the weight is again infinite. **Smoothing** adds a small pseudo-count to each outcome so that no estimate is exactly 0 or 1. Adding $\tfrac{1}{2}$ to each count, as in the Robertson–Spärck Jones weight (Robertson and Spärck Jones, 1976), gives

$$\hat{p} = \frac{s + \tfrac{1}{2}}{S + 1}$$

for a term in $s$ of $S$ relevant documents. Adding 1 instead (**Laplace smoothing**) is common in [[naive-bayes|Naive Bayes]]. Both can be justified as Bayesian estimates under a prior belief about the probability, and both pull small-sample estimates toward the middle, which is what a careful estimate from little evidence should do.

## The quantities this topic uses

| Quantity | Meaning |
|---|---|
| $P(R = 1 \mid d, q)$ | What the [[probability-ranking-principle|Probability Ranking Principle]] says to rank by |
| $O(R \mid d, q)$ | The same ranking, without the hard-to-estimate denominator |
| $p_t = P(x_t = 1 \mid R = 1)$ | How often relevant documents contain term $t$ |
| $u_t = P(x_t = 1 \mid R = 0)$ | How often nonrelevant documents contain $t$, close to $\mathit{df}_t / N$ |
| $\log \frac{p_t (1 - u_t)}{u_t (1 - p_t)}$ | The log odds ratio weight of term $t$ in the BIM |

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 11.1 and 11.3.2. Cambridge University Press.
- Robertson, S. E., and Spärck Jones, K. (1976). Relevance weighting of search terms. *Journal of the American Society for Information Science*, 27(3), 129–146.
