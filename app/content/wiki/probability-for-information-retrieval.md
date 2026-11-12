---
title: Probability for Information Retrieval
summary: The probability needed for probabilistic retrieval models. Events and random variables, joint and conditional probability, the chain rule, Bayes' rule with a relevance example worked as counts, odds and log odds, conditional independence tested on real term counts, and estimating probabilities from counts with smoothing derived from a Beta prior.
tags: information retrieval, probability, probabilistic models
topic: probabilistic-retrieval
---

One percent of the documents in a collection are [[relevance|relevant]] to a query. A particular term appears in 80 percent of the relevant documents but only 5 percent of the others. The term is clearly good evidence. If a document contains it, how likely is the document to be relevant?

The answer, about 14 percent, follows from a few rules of probability. The same rules, applied term by term, produce the [[binary-independence-model|Binary Independence Model]] and the weight of every term in [[okapi-bm25|BM25]]. This article collects the probability the topic relies on, following Manning, Raghavan, and Schütze (2008, §11.1 and §11.3.2). Later articles build on its treatment of odds, conditional independence and smoothing. The numbers are computed by `tools/experiments/cranfield/probability_primer.py` and rounded as shown.

Here is the route. First we answer the opening question with Bayes' rule, once with probabilities and once with counts. Next we rewrite it in log odds, where evidence adds up. We then test the independence assumption on two real Cranfield terms. Finally we estimate probabilities from a handful of judged documents.

## Events, random variables, and the basic rules

[[rules-of-probability|The Rules of Probability]] introduces these at length; here is the minimum. A **probability** $P(A)$ measures how likely an event $A$ is, on a scale from 0 (impossible) to 1 (certain). Two rules follow from the axioms:

- The probabilities of all possible outcomes sum to 1.
- The **complement** of $A$, the event that $A$ does not happen, has probability $P(\bar{A}) = 1 - P(A)$.

A **random variable** assigns a value to each outcome. Many retrieval models use binary random variables. $R$ is 1 if a document is relevant and 0 if not, and $x_t$ is 1 if a document contains term $t$ and 0 if not. Writing $P(R = 1)$ means the probability that a document drawn at random is relevant.

## Joint and conditional probability

The **joint probability** $P(A, B)$ is the probability that both $A$ and $B$ occur. The **conditional probability** $P(A \mid B)$ is the probability of $A$ given that $B$ is known to have occurred:

$$P(A \mid B) = \frac{P(A, B)}{P(B)}, \qquad \text{provided } P(B) > 0.$$

Conditioning restricts attention to the outcomes in which $B$ happened. In retrieval, two conditional probabilities look alike and mean different things:

- $P(x_t = 1 \mid R = 1)$ is the fraction of relevant documents that contain $t$.
- $P(R = 1 \mid x_t = 1)$ is the fraction of documents containing $t$ that are relevant.

Confusing them is a common error. Retrieval needs the second, but data about relevant documents naturally gives the first. The opening example states the first (80 percent) and asks for the second.

Rearranging the definition gives the **chain rule**, $P(A, B) = P(A \mid B)\, P(B) = P(B \mid A)\, P(A)$. It extends to any number of events:

$$P(A, B, C) = P(A \mid B, C)\, P(B \mid C)\, P(C).$$

The **law of total probability** splits an event by cases: $P(B) = P(B \mid A)\, P(A) + P(B \mid \bar{A})\, P(\bar{A})$. These two rules are all we need to turn one conditional probability into the other.

## Bayes' rule

The chain rule writes the same joint probability two ways. Equating the two and dividing by $P(B)$ gives **Bayes' rule**:

$$P(A \mid B) = \frac{P(B \mid A)\, P(A)}{P(B)}.$$

$P(A)$ is the **prior** probability of $A$, before $B$ is observed. $P(A \mid B)$ is the **posterior**, after. $P(B \mid A)$ is the **likelihood** of the evidence under $A$.

**Check your understanding.** The term is sixteen times as common in relevant documents as in nonrelevant ones. Is a document that contains it more likely to be relevant than not?

It is not. The prior probability of relevance is $P(R = 1) = 0.01$. The term appears in relevant documents with probability $P(x_t = 1 \mid R = 1) = 0.8$, and in nonrelevant documents with probability $P(x_t = 1 \mid R = 0) = 0.05$. By Bayes' rule, with the denominator expanded by total probability,

$$P(R = 1 \mid x_t = 1) = \frac{0.8 \times 0.01}{0.8 \times 0.01 + 0.05 \times 0.99} = \frac{0.008}{0.0575} \approx 0.139.$$

The term is strong evidence, yet the prior is so low that the posterior stays at 14 percent. Reading the 80 percent as the answer is the confusion of the two conditional probabilities above. That is typical of retrieval. Relevant documents are rare, so any single clue is weak, and models must combine many clues. A screening test for a rare disease has the same structure ([[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]]).

### The same calculation as counts

Bayes' rule is easier to trust when it is done with counts. Imagine 10,000 documents with exactly the stated proportions:

| | Contain the term | Lack the term | Total |
|---|---|---|---|
| Relevant | 80 | 20 | 100 |
| Nonrelevant | 495 | 9,405 | 9,900 |
| Total | 575 | 9,425 | 10,000 |

Each row applies one conditional probability: 80 percent of the 100 relevant documents contain the term, and 5 percent of the 9,900 nonrelevant ones do. The question "how likely is a document containing the term to be relevant?" reads down the first column. Of the 575 documents that contain the term, 80 are relevant, and $80 / 575 = 0.139$. The 495 nonrelevant documents outnumber the 80 relevant ones because there are 99 times as many nonrelevant documents to begin with. Bayes' rule is exactly this division, written with probabilities instead of counts.

The same table answers the opposite question as well. A document that *lacks* the term is relevant with probability $20 / 9425 = 0.0021$, a fifth of the prior. The absence of a good term is evidence too, and the [[binary-independence-model|BIM]] uses it.

### How the prior controls the answer

The posterior depends as much on the prior as on the evidence. The figure plots the posterior against the prior for three strengths of evidence: the term above, a second term discussed below, and both together.

{{figure: posterior-vs-prior.svg | Posterior probability of relevance against the prior, with the prior on a log scale, for evidence with likelihood ratio 6, 16, and 96. Read along the vertical line at a prior of 0.01: the first term alone lifts the posterior to 0.139 and the two terms together to 0.492. Notice how far the curves shift with the prior. At 0.0001 even the combined evidence leaves the posterior below 0.01, while at 0.1 a single term already gives 0.64. The dotted diagonal is no evidence at all.}}

For a fixed query the prior is the same for every document, so it does not change the order in which documents are ranked. It does decide whether a score can be read as a probability. That distinction between ranking and calibration returns in the [[probability-ranking-principle|Probability Ranking Principle]].

One part of the calculation is awkward: the denominator $P(x_t)$ needs both classes at once. Odds remove it.

## Odds and log odds

The **odds** of an event are the ratio of its probability to the probability of its complement:

$$O(A) = \frac{P(A)}{1 - P(A)}.$$

A probability of 0.5 is odds of 1. Odds range from 0 to infinity, and they increase whenever the probability does, so ranking by odds gives the same order as ranking by probability.

In odds form, Bayes' rule becomes a multiplication. Write it once for $R = 1$ and once for $R = 0$ and divide; the shared denominator $P(x_t)$ cancels:

$$O(R \mid x_t) = \frac{P(R = 1 \mid x_t)}{P(R = 0 \mid x_t)} = \frac{P(x_t \mid R = 1)\, P(R = 1) / P(x_t)}{P(x_t \mid R = 0)\, P(R = 0) / P(x_t)} = O(R) \times \frac{P(x_t \mid R = 1)}{P(x_t \mid R = 0)}.$$

The second factor is the **likelihood ratio**: how much more probable the evidence is if the document is relevant. In the example:

- the prior odds are $0.01/0.99 \approx 0.0101$;
- the likelihood ratio is $0.8/0.05 = 16$;
- the posterior odds are $0.0101 \times 16 \approx 0.162$.

Converting back with $p = O / (1 + O)$ gives the probability 0.139 found above; in the table of counts the posterior odds are simply $80 : 495$. Losing the denominator is exactly why the BIM derivation ranks by odds rather than probability.

**Check your understanding.** By what factor does *lacking* the term change a document's odds of relevance?

By $P(x_t = 0 \mid R = 1) / P(x_t = 0 \mid R = 0) = 0.2 / 0.95 = 0.2105$, about a fifth. The posterior is 0.0021, as the table of counts gave.

Taking logarithms turns the multiplication into addition:

$$\log O(R \mid x_t) = \log O(R) + \log \frac{P(x_t \mid R = 1)}{P(x_t \mid R = 0)}.$$

Each piece of evidence now adds its log likelihood ratio, and a ranking function becomes a sum of term weights. The logarithm also preserves order, so the ranking is still unchanged.

{{figure: log-odds-line.svg | The two-term example on the log-odds scale (natural logs). The prior sits at −4.60. The first term adds log 16 = 2.77, reaching −1.82, a probability of 0.139. The second adds log 6 = 1.79, reaching −0.03, just short of even odds, a probability of 0.492. Notice that each arrow's length depends only on the evidence, not on where it starts.}}

On this scale a term weight is a distance, and a document's score is where its evidence carries it. A term that is equally common in relevant and nonrelevant documents has likelihood ratio 1 and weight 0. A term that is *rarer* in relevant documents has a negative weight and moves the score left.

Adding the second arrow to the first quietly assumed that the second term's evidence does not depend on the first.

## Conditional independence

Two events are **independent** if $P(A, B) = P(A)\, P(B)$. They are **conditionally independent given $C$** if

$$P(A, B \mid C) = P(A \mid C)\, P(B \mid C).$$

The BIM and [[naive-bayes|Naive Bayes]] assume that terms are conditionally independent given relevance. Then the likelihood ratio for a whole document is the product of the per-term ratios, and the log odds are a sum of per-term weights.

Suppose a second term appears in 60 percent of relevant documents and 10 percent of nonrelevant ones, a likelihood ratio of 6. If the two terms are conditionally independent given relevance, a document containing both has posterior log odds

$$\log 0.0101 + \log 16 + \log 6 = -4.5951 + 2.7726 + 1.7918 \approx -0.031,$$

using natural logarithms. That corresponds to odds of 0.970 and a probability of 0.492: two clues, each insufficient alone, raise a 1 percent prior to nearly even odds.

Real terms about the same subject tend to occur together, so this calculation overcounts correlated evidence. The models work anyway because ranking depends only on the order of the scores, a point taken up in the [[binary-independence-model|BIM article]].

### Two kinds of independence

Conditional independence and plain independence are different claims, and neither implies the other. In the example, the two terms are independent *within* the relevant documents and *within* the nonrelevant documents, by assumption.

**Check your understanding.** Across the whole collection, mixing both classes, do the two terms co-occur more often, less often, or exactly as often as plain independence predicts?

More often. The joint probability, by total probability over the two classes, is

$$P(t_1, t_2) = 0.01 \times 0.8 \times 0.6 + 0.99 \times 0.05 \times 0.1 = 0.00975,$$

while $P(t_1)\, P(t_2) = 0.0575 \times 0.105 = 0.00604$. The terms co-occur 1.61 times as often as independence predicts, purely because both are more common in the relevant documents. Relevance is a common cause, and conditioning on it removes the association it creates. That is what the BIM assumes: whatever links terms together runs through relevance.

### Testing the assumption on real counts

Is that close to true for real terms? The Cranfield collection of 1,400 aerodynamics abstracts, used throughout this topic as in [[comparing-ranking-models|comparing ranking models]], can answer. *Panel* occurs in 45 abstracts and *flutter* in 56. If they occurred independently, about $45 \times 56 / 1400 = 1.8$ abstracts would contain both. In fact 20 do, eleven times as many: panel flutter is a named phenomenon. Conditioning on relevance does not remove the association either. Take Cranfield query 185, *experimental studies on panel flutter*. Among the 1,391 abstracts not relevant to it, 11 contain both words, where independence within that class predicts 1.2. The terms are associated because they name one subject, and that subject is shared by relevant and nonrelevant documents alike.

A model that assumes conditional independence double counts. A document containing both words receives credit for *panel* and again for *flutter*, though the second adds little, because it nearly always accompanies the first. For ranking, the damage is limited when the overcounting is similar across the documents being compared. All the abstracts that mention panel flutter are inflated together. How the BIM fares on this very query is worked through in the [[binary-independence-model|BIM article]].

## Estimating probabilities from counts

Every formula so far took probabilities such as 0.8 as given. Models need numbers for quantities like $P(x_t = 1 \mid R = 1)$. The natural estimate is a relative frequency. If 8 of 10 known relevant documents contain $t$, estimate 0.8. This is the **maximum likelihood estimate**, the value that makes the observed data most probable.

Maximum likelihood estimates fail on small samples. If none of 10 relevant documents contains a term, the estimate is 0, and a log odds weight becomes infinite. If all 10 contain it, $1 - p = 0$ and the weight is again infinite. **Smoothing** adds a small pseudo-count to each outcome so that no estimate is exactly 0 or 1. Adding $\tfrac{1}{2}$ to each count, as in the Robertson–Spärck Jones weight (Robertson and Spärck Jones, 1976), gives

$$\hat{p} = \frac{s + \tfrac{1}{2}}{S + 1}$$

for a term in $s$ of $S$ relevant documents. Adding 1 instead (**Laplace smoothing**) is common in [[naive-bayes|Naive Bayes]]. Both can be justified as Bayesian estimates under a prior belief about the probability. Both pull small-sample estimates toward the middle, which is what a careful estimate from little evidence should do.

With only four judged relevant documents, the three estimators disagree sharply at the extremes:

| Relevant documents containing $t$ ($s$ of 4) | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Maximum likelihood $s/S$ | 0.000 | 0.250 | 0.500 | 0.750 | 1.000 |
| Add $\tfrac12$: $(s + \tfrac12)/(S + 1)$ | 0.100 | 0.300 | 0.500 | 0.700 | 0.900 |
| Add 1: $(s + 1)/(S + 2)$ | 0.167 | 0.333 | 0.500 | 0.667 | 0.833 |
| Log odds $\log \frac{p}{1-p}$, add $\tfrac12$ | −2.197 | −0.847 | 0.000 | 0.847 | 2.197 |

Under maximum likelihood the outer columns give log odds of minus and plus infinity, so one term absent from four documents would veto a document outright. The smoothed estimates keep the weight finite and say, in effect, that four observations are not enough to be certain.

**Check your understanding.** Cranfield query 185 has nine judged relevant abstracts, and all nine contain *panel*. What are the maximum likelihood and add-a-half estimates of $p_t$ for *panel*?

The maximum likelihood estimate is $9/9 = 1$, which makes the log odds infinite. Adding a half gives $9.5/10 = 0.95$, the value the [[binary-independence-model|BIM article]] uses.

### Where the pseudo-counts come from

Adding a half may look like an arbitrary patch. Here is the idea in one sentence: if the prior belief about $p$ is itself shaped like a set of counts, observed counts simply add to it.

**The formal version.** Treat the unknown probability $p$ as a random variable with a **Beta prior**, whose density is proportional to $p^{\alpha - 1} (1 - p)^{\alpha - 1}$. With $\alpha = 1$ this is uniform: every value of $p$ equally plausible.

1. **Likelihood.** Observing the term in $s$ of $S$ documents has probability proportional to $p^{s} (1 - p)^{S - s}$.
2. **Posterior.** By Bayes' rule the posterior density is proportional to prior times likelihood, $p^{s + \alpha - 1} (1 - p)^{S - s + \alpha - 1}$. This is again a Beta density, with the counts added to the prior's parameters. That is why the prior's parameter behaves like a count.
3. **Posterior mean.** The mean of a Beta density proportional to $p^{a - 1}(1 - p)^{b - 1}$ is $a / (a + b)$. Here that gives

$$E[p \mid s, S] = \frac{s + \alpha}{S + 2\alpha}.$$

With $\alpha = 1$ this is add-one (Laplace) smoothing, and with $\alpha = \tfrac12$ it is the add-a-half estimate above. As a check, numerically integrating the posterior for $s = 1$ of $S = 4$ reproduces the table's 0.300 and 0.333. A larger $\alpha$ expresses a stronger prior belief that $p$ is near one half, and needs more data to overcome. Manning, Raghavan, and Schütze (2008, §11.3.2 and §11.3.4) present the same idea. They use it again in relevance feedback, where the previous estimate of $p_t$ serves as the prior for the next.

## The quantities this topic uses

| Quantity | Meaning |
|---|---|
| $P(R = 1 \mid d, q)$ | What the [[probability-ranking-principle|Probability Ranking Principle]] says to rank by |
| $O(R \mid d, q)$ | The same ranking, without the hard-to-estimate denominator |
| $p_t = P(x_t = 1 \mid R = 1)$ | How often relevant documents contain term $t$ |
| $u_t = P(x_t = 1 \mid R = 0)$ | How often nonrelevant documents contain $t$, close to $\mathit{df}_t / N$ |
| $\log \frac{p_t (1 - u_t)}{u_t (1 - p_t)}$ | The log odds ratio weight of term $t$ in the BIM |

## What we have learned

A good term can leave a document unlikely to be relevant: sixteen-to-one evidence lifts a 1 percent prior only to 14 percent. In odds, Bayes' rule multiplies by a likelihood ratio, and in log odds each piece of evidence adds a weight. That sum assumes conditional independence, which *panel* and *flutter* violate. Smoothing keeps small-sample estimates finite, and its pseudo-counts are a Beta prior.

All of this assumes that ranking by probability of relevance is the right goal. The [[probability-ranking-principle|Probability Ranking Principle]] states when it is, and shows a case where it is not.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 11.1 and 11.3. Cambridge University Press.
- Robertson, S. E., and Spärck Jones, K. (1976). Relevance weighting of search terms. *Journal of the American Society for Information Science*, 27(3), 129–146.
