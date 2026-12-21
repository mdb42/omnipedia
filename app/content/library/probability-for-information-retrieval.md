---
title: Probability for Information Retrieval
summary: The probability behind probabilistic retrieval, worked on one constructed example and on Cranfield query 185. Conditional probability and the two conditionals that are easily confused; Bayes' rule as a formula and as counts; how the prior decides whether a score is a probability; odds and log odds, where evidence adds; conditional independence given relevance, how it differs from plain independence, and its failure for panel and flutter, traced to unequal association in relevant and nonrelevant abstracts; maximum likelihood and add-½ and add-1 estimates, derived as Beta posterior means; the notation of the probabilistic models; four worked problems.
tags: information retrieval, probability, probabilistic models
parent: probabilistic-retrieval
---

Bayes' rule multiplies the prior odds by a likelihood ratio: in a constructed example, a term in 80 percent of relevant and 5 percent of other documents lifts a 1 percent prior only to 0.139. If terms are conditionally independent given relevance, their log likelihood ratios add, as in the Binary Independence Model. On Cranfield query 185, *panel* and *flutter* break that assumption: multiplying their ratios inflates ninefold the odds of an abstract with both, to probability 0.881 where counting gives 0.45. Adding $\alpha$ to each count gives the posterior mean under a symmetric $\text{Beta}(\alpha, \alpha)$ prior; $\alpha = \tfrac12$ gives the Robertson–Spärck Jones estimate. Limits: the Cranfield counts rest on one query, stop list and stemmer, unjudged abstracts count as nonrelevant, and the overcount's effect on ranking is not measured.

A search engine sees words, and from them it must judge how likely each document is to be relevant. Take an invented collection in which one percent of the documents are [[relevance|relevant]] to a query, and a term that appears in 80 percent of the relevant documents but in only 5 percent of the others. A document contains the term. The term is good evidence, and yet the document is relevant with a probability of only about 14 percent. Among 10,000 such documents, 80 relevant ones contain the term, and so do 495 that are not relevant.

The rule behind that answer is **Bayes' rule**, which turns the probability of the evidence given relevance, the quantity that judged documents supply, into the probability of relevance given the evidence, the quantity a ranking needs. Applied to many terms at once, in odds and under an assumption of independence, the same rule produces the [[binary-independence-model|Binary Independence Model]] and the inverse document frequency factor of [[okapi-bm25|Okapi BM25]]. Each step of that construction depends on a piece of probability: conditional probability, odds, conditional independence and estimation from few counts.

This page assumes only the axioms of probability, which [[rules-of-probability|The Rules of Probability]] develops at length, and the meaning of relevance from [[relevance|Relevance]]. It is the home of the probability notation used by the probabilistic retrieval models ($R$, $x_t$, $p_t$ and $u_t$), of the odds and log-odds forms of Bayes' rule in retrieval, and of the conditional independence assumption tested on Cranfield's *panel* and *flutter*. It follows Manning, Raghavan and Schütze (2008, §11.1 and §11.3.1 to §11.3.4) and Robertson and Zaragoza (2009, §2.4 and §3.1). Its numbers are computed by `tools/experiments/cranfield/probability_primer.py` in the site's repository and rounded as shown.

## Events, random variables and the basic rules

The probability models of retrieval are built from events and binary random variables. An **event** is a set of possible outcomes, such as "the document drawn is relevant". Its **probability** $P(A)$ measures how likely the event $A$ is, on a scale from 0 (impossible) to 1 (certain). The probabilities of a set of outcomes that are exhaustive and mutually exclusive sum to 1. In particular the **complement** of $A$, the event that $A$ does not happen, has probability $P(\bar{A}) = 1 - P(A)$. [[rules-of-probability|The Rules of Probability]] derives these from the axioms.

A **random variable** is a function from outcomes to numbers; an event is the set of outcomes on which a random variable takes a given value (Manning, Raghavan and Schütze, 2008, §11.1). The retrieval models use binary random variables. $R$ is 1 if a document is relevant to the query and 0 if not, and $x_t$ is 1 if a document contains term $t$ and 0 if not. Writing $P(R = 1)$ means the probability that a document drawn at random from the collection is relevant.

## Joint and conditional probability

Two retrieval quantities look alike and mean different things, and conditional probability separates them. The **joint probability** $P(A, B)$ is the probability that both $A$ and $B$ occur. The **conditional probability** $P(A \mid B)$ is the probability of $A$ given that $B$ is known to have occurred:

$$P(A \mid B) = \frac{P(A, B)}{P(B)}, \qquad \text{provided } P(B) > 0.$$

Conditioning restricts attention to the outcomes in which $B$ happened. So $P(x_t = 1 \mid R = 1)$ is the fraction of relevant documents that contain $t$, while $P(R = 1 \mid x_t = 1)$ is the fraction of documents containing $t$ that are relevant. Retrieval needs the second, but a set of judged relevant documents gives the first. In the invented collection, where a term occurs in 80 percent of relevant documents, the 80 percent is the first; the question asked of it is the second.

Rearranging the definition gives the **chain rule**, $P(A, B) = P(A \mid B)\, P(B) = P(B \mid A)\, P(A)$, which gives what Manning, Raghavan and Schütze (2008, §11.1, Eq. 11.1) call the "fundamental relationship between joint and conditional probabilities". It extends to any number of events:

$$P(A, B, C) = P(A \mid B, C)\, P(B \mid C)\, P(C).$$

The **law of total probability** (their partition rule) splits an event by cases: $P(B) = P(B \mid A)\, P(A) + P(B \mid \bar{A})\, P(\bar{A})$. The chain rule and the law of total probability are all we need to turn one conditional probability into the other.

## Bayes' rule

Bayes' rule follows from the chain rule, which writes the same joint probability two ways. Equating the two and dividing by $P(B)$ gives

$$P(A \mid B) = \frac{P(B \mid A)\, P(A)}{P(B)}.$$

$P(A)$ is the **prior** probability of $A$, before $B$ is observed. $P(A \mid B)$ is the **posterior**, after. $P(B \mid A)$ is the **likelihood** of the evidence under $A$.

**Example (strong evidence, low posterior).** A document that contains the term of the invented collection is still more likely to be nonrelevant than relevant, although the term is sixteen times as common in relevant documents as in nonrelevant ones. The prior probability of relevance is $P(R = 1) = 0.01$. The term appears in relevant documents with probability $P(x_t = 1 \mid R = 1) = 0.8$, and in nonrelevant documents with probability $P(x_t = 1 \mid R = 0) = 0.05$. By Bayes' rule, with the denominator expanded by total probability,

$$P(R = 1 \mid x_t = 1) = \frac{0.8 \times 0.01}{0.8 \times 0.01 + 0.05 \times 0.99} = \frac{0.008}{0.0575} \approx 0.139.$$

The term is strong evidence, yet the prior is so low that the posterior stays at 14 percent. Reading the 80 percent as the answer confuses the two conditional probabilities: the rate at which relevant documents contain the term says nothing until it is compared with the rate among the others, and weighed against how many others there are. In this example a single clue is not enough, and a model has to combine several. A screening test for a rare disease has the same structure ([[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]]).

### Bayes' rule as counts

Bayes' rule is easier to check when it is done with counts. Take 10,000 documents with exactly the invented collection's proportions:

| | Contain the term | Lack the term | Total |
|---|---|---|---|
| Relevant | 80 | 20 | 100 |
| Nonrelevant | 495 | 9,405 | 9,900 |
| Total | 575 | 9,425 | 10,000 |

Each row applies one conditional probability: 80 percent of the 100 relevant documents contain the term, and 5 percent of the 9,900 nonrelevant ones do. The question "how likely is a document containing the term to be relevant?" reads down the first column. Of the 575 documents that contain the term, 80 are relevant, and $80 / 575 = 0.139$. The 495 nonrelevant documents outnumber the 80 relevant ones because there are 99 times as many nonrelevant documents to begin with. Bayes' rule is this division, written with probabilities instead of counts.

The same table answers the opposite question. A document that *lacks* the term is relevant with probability $20 / 9425 = 0.0021$, about a fifth of the prior. The absence of a good term is evidence too, and the [[binary-independence-model|Binary Independence Model]] uses it.

### How the prior controls the answer

In the invented collection the posterior depends as much on the prior as on the evidence. The figure plots the posterior against the prior for three strengths of evidence: the term above, a second term introduced in the section on conditional independence, and both together.

{{figure: posterior-vs-prior.svg | Posterior probability of relevance against the prior, with the prior on a log scale, for evidence with likelihood ratio 6, 16, and 96. Read along the vertical line at a prior of 0.01: the first term alone lifts the posterior to 0.139 and the two terms together to 0.492. Notice how far the curves shift with the prior. At 0.0001 even the combined evidence leaves the posterior below 0.01, while at 0.1 a single term already gives 0.64. The dotted diagonal is no evidence at all.}}

For a fixed query the prior is the same for every document (Manning, Raghavan and Schütze, 2008, §11.3.1), so it does not change the order in which documents are ranked. It does decide whether a score can be read as a probability. That distinction between ranking and calibration returns in [[probability-ranking-principle|The Probability Ranking Principle]], and [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] defines when stated probabilities can be taken at their word and how to measure it.

## Odds and log odds

Odds remove the awkward part of Bayes' rule, the denominator $P(x_t)$, which needs both classes at once. The **odds** of an event are the ratio of its probability to the probability of its complement:

$$O(A) = \frac{P(A)}{1 - P(A)}.$$

A probability of 0.5 is odds of 1. Odds range from 0 to infinity, and they increase whenever the probability does, so ranking by odds gives the same order as ranking by probability.

In odds form, Bayes' rule becomes a multiplication. We write it once for $R = 1$ and once for $R = 0$ and divide; the shared denominator $P(x_t)$ cancels:

$$O(R \mid x_t) = \frac{P(R = 1 \mid x_t)}{P(R = 0 \mid x_t)} = \frac{P(x_t \mid R = 1)\, P(R = 1) / P(x_t)}{P(x_t \mid R = 0)\, P(R = 0) / P(x_t)} = O(R) \times \frac{P(x_t \mid R = 1)}{P(x_t \mid R = 0)}.$$

The second factor is the **likelihood ratio**: how much more probable the evidence is if the document is relevant. It is the comparison between the two classes that the 80 percent alone could not supply. The same identity, with two models in place of relevance and nonrelevance, is the Bayes factor of [[bayes-factors|Bayes Factors and Posterior Model Probabilities]]: posterior odds between models equal their prior odds times the ratio of their marginal likelihoods. In the invented collection:

- the prior odds are $0.01/0.99 \approx 0.0101$;
- the likelihood ratio is $0.8/0.05 = 16$;
- the posterior odds are $0.0101 \times 16 \approx 0.162$.

Converting back with $p = O / (1 + O)$ gives the probability 0.139 found above; in the table of counts the posterior odds are $80 : 495$. Manning, Raghavan and Schütze (2008, §11.3.1) rank by odds in the derivation of the Binary Independence Model for this reason: the odds give the same order as the probability, and the common denominator can be ignored.

**Example (the evidence of an absent term).** *Lacking* the term of the invented collection multiplies a document's odds of relevance by $P(x_t = 0 \mid R = 1) / P(x_t = 0 \mid R = 0) = 0.2 / 0.95 = 0.2105$, about a fifth. The posterior odds are $0.0101 \times 0.2105 = 0.00213$, and the posterior probability is $0.00213 / 1.00213 = 0.0021$, as the table of counts gave.

Taking logarithms turns the multiplication into addition:

$$\log O(R \mid x_t) = \log O(R) + \log \frac{P(x_t \mid R = 1)}{P(x_t \mid R = 0)}.$$

Each piece of evidence now adds its log likelihood ratio, and a ranking function becomes a sum of term weights. The logarithm also preserves order, so the ranking is unchanged. A model that is linear on the log-odds scale is also the form of [[logistic-regression|logistic regression]], which fits the weights to labeled outcomes by maximum likelihood instead of deriving them from per-class term rates.

{{figure: log-odds-line.svg | The two-term example on the log-odds scale (natural logs). The prior sits at −4.60. The first term adds log 16 = 2.77, reaching −1.82, a probability of 0.139. The second adds log 6 = 1.79, reaching −0.03, just short of even odds, a probability of 0.492. Notice that each arrow's length depends only on the evidence, not on where it starts.}}

On the log-odds scale a term weight is a distance, and a document's score is where its evidence carries it. A term that is equally common in relevant and nonrelevant documents has likelihood ratio 1 and weight 0, however common it is. A term that is *rarer* in relevant documents has a negative weight and moves the score down.

## Conditional independence given relevance

Adding a second term's log likelihood ratio to the first's assumes that the second term's evidence does not depend on the first. That assumption has a name. Two events are **independent** if $P(A, B) = P(A)\, P(B)$. They are **conditionally independent given $C$** if

$$P(A, B \mid C) = P(A \mid C)\, P(B \mid C).$$

The Binary Independence Model and [[naive-bayes|Naive Bayes]] assume that terms are conditionally independent given relevance (Manning, Raghavan and Schütze, 2008, §11.3.1). Then the likelihood ratio for a whole document is the product of the per-term ratios, and the log odds are a sum of per-term weights. Without the assumption, a model would need the probability of every pattern of present and absent terms in each class, a number of patterns that doubles with each term; Robertson and Zaragoza (2009, §2.4.2, p. 341) give the obvious reason for making the assumption: it leads "to a simple and tractable (even if approximate) scoring function".

Suppose a second term of the invented collection appears in 60 percent of relevant documents and 10 percent of nonrelevant ones, a likelihood ratio of 6. If the two terms are conditionally independent given relevance, a document containing both has posterior log odds

$$\log 0.0101 + \log 16 + \log 6 = -4.5951 + 2.7726 + 1.7918 \approx -0.031,$$

using natural logarithms. That corresponds to odds of 0.970 and a probability of 0.492: two clues, neither enough alone, raise a 1 percent prior to nearly even odds.

### Conditional independence is not independence

Conditional independence and plain independence are different claims, and neither implies the other. In the invented collection the two terms are independent *within* the relevant documents and *within* the nonrelevant documents, by construction, and yet they are associated across the collection. The converse fails as well. Toss two fair coins independently. Let $A$ be the event that the first comes up heads, $B$ that the second does, and $C$ that the two agree. Then $P(A, B) = \tfrac14 = P(A)\,P(B)$, but given $C$, $P(A, B \mid C) = \tfrac12$ while $P(A \mid C)\,P(B \mid C) = \tfrac14$: independent events need not be conditionally independent.

**Example (conditionally independent, yet associated).** Across the whole invented collection, mixing both classes, the two terms co-occur more often than plain independence predicts. The joint probability, by total probability over the two classes, is

$$P(t_1, t_2) = 0.01 \times 0.8 \times 0.6 + 0.99 \times 0.05 \times 0.1 = 0.00975,$$

while $P(t_1)\, P(t_2) = 0.0575 \times 0.105 = 0.00604$. The terms co-occur 1.61 times as often as independence predicts, because both are more common in the relevant documents. Relevance is a common cause, and conditioning on it removes the association it creates. Robertson and Zaragoza (2009, §2.4.2, pp. 341–342) make the general point: for two query terms both correlated with relevance, the pair of assumptions predicts "a positive association between the two terms over the whole collection", so that "the model says that this positive association is induced by relevance to the query", which they call "clearly an over-simplification, but perhaps not such a bad one".

### Panel and flutter on Cranfield

For real terms the assumption can be far from true, and two terms of the [[test-collections|Cranfield collection]] show it. The collection holds 1,400 aerodynamics abstracts and is the running example of the probabilistic retrieval articles, as in [[comparing-ranking-models|Comparing Ranking Models]]. The script reads it through the `ir_datasets` package, indexes each abstract's title and text with a 33-word stop list and the original Porter stemmer of NLTK 3.10, and counts stems, so *panels* counts as *panel*. *Panel* occurs in 45 abstracts and *flutter* in 56. If they occurred independently, about $45 \times 56 / 1400 = 1.8$ abstracts would contain both. In fact 20 do, eleven times as many: panel flutter is a named phenomenon.

Conditioning on relevance does not remove this association. Cranfield query 185 asks for *experimental studies on panel flutter*, and nine abstracts are judged relevant to it. All nine contain both words. Among the 1,391 abstracts not judged relevant, 36 contain *panel*, 47 contain *flutter* and 11 contain both, where independence within that class predicts $36 \times 47 / 1391 = 1.22$. The terms are associated because they name one subject, and relevant and nonrelevant abstracts share that subject.

**What the independent model gets wrong.** A model that assumes conditional independence gives an abstract containing both words credit for *panel* and again for *flutter*. The size of the error can be derived exactly. Write the probability of both terms in a class $c$ as $P(a, b \mid c) = \rho_c\, P(a \mid c)\, P(b \mid c)$, so that $\rho_c$ is the class's **co-occurrence ratio**: how many times as often the terms occur together in that class as independence predicts. The true posterior odds of an abstract containing both are

$$O(R) \times \frac{P(a, b \mid R = 1)}{P(a, b \mid R = 0)} = O(R) \times \frac{P(a \mid R = 1)}{P(a \mid R = 0)} \times \frac{P(b \mid R = 1)}{P(b \mid R = 0)} \times \frac{\rho_1}{\rho_0}.$$

The independent model computes the same product without the last factor, so it overstates the odds by the factor $\rho_0 / \rho_1$: the co-occurrence ratio among nonrelevant documents divided by the ratio among relevant ones. For query 185, $\rho_1 = 1$, since all nine relevant abstracts contain both words, and $\rho_0 = 11 \times 1391 / (36 \times 47) = 9.04$, the 11 abstracts with both words against the 1.22 that independence predicts. The model's odds are therefore 9.04 times the true odds, which Problem 4 below confirms from the raw counts: the model gives probability 0.881, where 9 of the 20 abstracts containing both words, 0.45, are relevant.

The derivation shows what the model needs. Independence within each class is sufficient, but it is not necessary: for an abstract containing both terms, the factor is 1 whenever the two classes have the same co-occurrence ratio. The **linked dependence** assumption asks this of every pattern of presence and absence: the ratio of a pattern's probability among relevant documents to its probability among nonrelevant ones equals the product of the single-term ratios (Robertson and Zaragoza, 2009, §2.4.2, p. 342, note 5). Robertson and Zaragoza describe it as "essentially" the assumption "that the degree of statistical association between the terms is the same in the relevant as in the non-relevant subsets", and report that Cooper (1995) "demonstrated that we can arrive at the same transformation" from it. For two terms that both occur, linked dependence requires equal co-occurrence ratios in the two classes, so *panel* and *flutter*, with ratios of 1 and 9.04, violate this weaker condition too.

For ranking, the damage depends on which documents are compared. All 20 abstracts that contain both words receive the same inflated score, so the overcount does not reorder them among themselves; this page does not compute how it moves them against abstracts with other terms. Robertson and Zaragoza (2009, §2.4.2, p. 341) argue that Naive Bayes models are "well known to be remarkably good, simple and robust, despite significant deviations from independence", and add: "Experimental evidence in IR provides some support for this general statement." [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] shows when double counting leaves a decision unchanged. How the Binary Independence Model ranks this very query is worked in [[binary-independence-model|Binary Independence Model]], and [[term-dependence-models|Term Dependence Models]] score pairs of terms directly.

## Estimating probabilities from counts

Every formula so far took probabilities such as 0.8 as given; a model needs numbers for quantities like $P(x_t = 1 \mid R = 1)$, estimated from a few judged documents. The natural estimate is the relative frequency: if 8 of 10 known relevant documents contain $t$, estimate 0.8. Manning, Raghavan and Schütze (2008, §11.3.2) note that this is the **maximum likelihood estimate**, "because this value makes the observed data maximally likely". [[maximum-likelihood-estimation|Maximum Likelihood Estimation]] proves this for a proportion and treats the method in general, including estimates that fall at 0 or 1, and Problem 1 below proves it in this page's notation.

Maximum likelihood estimates fail on small samples. If none of 10 relevant documents contains a term, the estimate is 0, and a log odds weight becomes minus infinity. If all 10 contain it, $1 - p = 0$ and the weight is plus infinity. Robertson and Zaragoza (2009, §3.1, p. 348) note that the ratio and the logarithm together "may yield (positive or negative) infinities as estimates", and Robertson and Spärck Jones (1994, §3, p. 6) give the reason to correct for it: "one should in particular not assume that because a term has not been in any relevant documents so far, it never will be". **Smoothing** adds a small **pseudo-count** to each outcome so that no estimate is exactly 0 or 1. Adding $\tfrac{1}{2}$ to each count gives the Robertson–Spärck Jones weight (Robertson and Spärck Jones, 1976; Robertson and Zaragoza, 2009, §3.1, Eq. 3.2), whose estimate of $p_t$ for a term in $s$ of $S$ relevant documents is

$$\hat{p} = \frac{s + \tfrac{1}{2}}{S + 1}.$$

Manning, Raghavan and Schütze (2008, §11.3.2) call adding a half "a simple form of smoothing". Adding 1 instead (**Laplace smoothing**) is common in [[naive-bayes|Naive Bayes]]. Both pull small-sample estimates toward one half, and both are Bayesian estimates under a prior belief about the probability, as the derivation below shows.

With only four judged relevant documents, the three estimators disagree sharply at the extremes:

| Relevant documents containing $t$ ($s$ of 4) | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Maximum likelihood $s/S$ | 0.000 | 0.250 | 0.500 | 0.750 | 1.000 |
| Add $\tfrac12$: $(s + \tfrac12)/(S + 1)$ | 0.100 | 0.300 | 0.500 | 0.700 | 0.900 |
| Add 1: $(s + 1)/(S + 2)$ | 0.167 | 0.333 | 0.500 | 0.667 | 0.833 |
| Log odds $\log \frac{p}{1-p}$, add $\tfrac12$ | −2.197 | −0.847 | 0.000 | 0.847 | 2.197 |

Under maximum likelihood the outer columns give log odds of minus and plus infinity, so one term absent from four documents would veto a document outright. The smoothed estimates keep the weight finite: four observations are not enough to be certain.

**Example (*panel* in query 185).** Cranfield query 185 has nine judged relevant abstracts, and all nine contain *panel*. The maximum likelihood estimate of $p_t$ for *panel* is $9/9 = 1$, which makes the log odds infinite. Adding a half gives $9.5/10 = 0.95$, the value the [[binary-independence-model|Binary Independence Model]] uses.

### Pseudo-counts as a Beta prior

Adding a half can look like an arbitrary patch. It is not: if the prior belief about $p$ has the shape of a set of counts, observed counts add to it, and the add-$\alpha$ estimate is the mean of the result.

**The formal version.** Treat the unknown probability $p$ as a random variable with a **Beta prior**, whose density is proportional to $p^{\alpha - 1} (1 - p)^{\alpha - 1}$ for some $\alpha > 0$. With $\alpha = 1$ this is uniform: every value of $p$ equally plausible.

1. **Likelihood.** Observing the term in $s$ of $S$ documents, the documents treated as independent, has probability proportional to $p^{s} (1 - p)^{S - s}$.
2. **Posterior.** By Bayes' rule the posterior density is proportional to prior times likelihood, $p^{s + \alpha - 1} (1 - p)^{S - s + \alpha - 1}$. This is again a Beta density, with the counts added to the prior's parameters; a prior with this property is called [[conjugate-priors|conjugate]]. That is why the prior's parameter behaves like a count.
3. **Posterior mean.** The mean of a Beta density proportional to $p^{a - 1}(1 - p)^{b - 1}$ is $a / (a + b)$, as shown below. Here $a = s + \alpha$ and $b = S - s + \alpha$, which gives

$$E[p \mid s, S] = \frac{s + \alpha}{S + 2\alpha}.$$

**The mean of a Beta density.** Write $I(a, b) = \int_0^1 p^{a - 1} (1 - p)^{b - 1}\, dp$ for $a, b > 0$. The density is $p^{a-1}(1-p)^{b-1} / I(a, b)$, so its mean is $\int_0^1 p \cdot p^{a-1}(1-p)^{b-1}\, dp \,/\, I(a, b) = I(a + 1, b) / I(a, b)$. Two facts give the ratio.

- Since $p + (1 - p) = 1$, multiplying the integrand of $I(a, b)$ by it splits the integral: $I(a, b) = I(a + 1, b) + I(a, b + 1)$.
- Integrating by parts, with $p^{a}$ differentiated and $(1 - p)^{b - 1}$ integrated to $-(1 - p)^{b} / b$,
$$I(a + 1, b) = \left[ -\frac{p^{a} (1 - p)^{b}}{b} \right]_0^1 + \frac{a}{b} \int_0^1 p^{a - 1} (1 - p)^{b}\, dp = \frac{a}{b}\, I(a, b + 1).$$
The bracket vanishes at both ends because $a$ and $b$ are positive.

Substituting $I(a, b + 1) = \tfrac{b}{a}\, I(a + 1, b)$ into the first fact gives $I(a, b) = I(a + 1, b)\,(1 + \tfrac{b}{a})$, so $I(a + 1, b) / I(a, b) = a / (a + b)$.

**Check on the table.** With $\alpha = 1$ the posterior mean is add-one (Laplace) smoothing, and with $\alpha = \tfrac12$ it is the add-a-half estimate. For $s = 1$ of $S = 4$ the formula gives $1.5 / 5 = 0.300$ and $2 / 6 = 0.333$, the table's entries, and the script's numerical integration of the two posteriors agrees to four decimal places. A larger $\alpha$ expresses a stronger prior belief that $p$ is near one half, and needs more data to overcome. [[choosing-priors|Choosing a Prior]] treats the choice of $\alpha$ itself: add-one is the uniform prior, add-half is Jeffreys' prior, and on the Cranfield abstracts the strength of a Dirichlet prior is chosen from the data.

Manning, Raghavan and Schütze (2008, §11.3.2) present the add-a-half estimate as a Bayesian prior of pseudo-counts, with the size of the pseudo-count as "the strength of our belief in uniformity", and call it a form of maximum a posteriori (MAP) estimation. The two descriptions agree, by a step the site adds: the mode of a Beta density with parameters $a, b > 1$ is $(a - 1)/(a + b - 2)$, so the same value $(s + \alpha)/(S + 2\alpha)$ is the posterior mode under a Beta prior with parameter $\alpha + 1$ and the posterior mean under one with parameter $\alpha$. In relevance feedback they use the idea again (§11.3.4, Eq. 11.25), letting the previous estimate of $p_t$ act as the prior for the next with a weight $\kappa$ of pseudo-counts, and, in the absence of other evidence and assuming that the user is perhaps "indicating roughly 5 relevant or nonrelevant documents", they suggest that "a value of around $\kappa = 5$ is perhaps appropriate".

## The notation of the probabilistic models

The probabilistic retrieval models of this collection share the quantities below, in the notation of Manning, Raghavan and Schütze (2008, §11.3.1 to §11.3.3).

| Quantity | Meaning |
|---|---|
| $P(R = 1 \mid d, q)$ | What the [[probability-ranking-principle|Probability Ranking Principle]] says to rank by |
| $O(R \mid d, q)$ | The same ranking, without the hard-to-estimate denominator |
| $p_t = P(x_t = 1 \mid R = 1)$ | How often relevant documents contain term $t$ |
| $u_t = P(x_t = 1 \mid R = 0)$ | How often nonrelevant documents contain $t$, close to $\mathit{df}_t / N$ when relevant documents are a small fraction of the collection |
| $\log \frac{p_t (1 - u_t)}{u_t (1 - p_t)}$ | The log odds ratio weight of term $t$ in the Binary Independence Model |
| $\hat p_t = \frac{s + \frac12}{S + 1}$, $\hat u_t = \frac{\mathit{df}_t - s + \frac12}{N - S + 1}$ | Add-½ estimates of $p_t$ and $u_t$ from $S$ judged relevant documents, $s$ of which contain $t$, in a collection of $N$ documents, with every document not judged relevant counted as nonrelevant |

The approximation $u_t \approx \mathit{df}_t / N$ rests on the assumption that relevant documents are a very small part of the collection (Manning, Raghavan and Schütze, 2008, §11.3.3). Substituting the two add-½ estimates into the log odds ratio gives a weight a system can compute from counts alone. With no relevance judgments ($S = s = 0$), $\hat p_t = \tfrac12$, and the weight reduces to $\log \frac{N - \mathit{df}_t + \frac12}{\mathit{df}_t + \frac12}$, an inverse document frequency (Robertson and Zaragoza, 2009, §3.1, Eq. 3.3). By the same formula, a term in more than half of the documents gets a negative weight; Robertson and Spärck Jones (1994, §3, p. 6) note that this approximation "does not work with very frequent terms", which it gives "a large negative weight", and suggest forcing such weights to a small positive value. The [[binary-independence-model|Binary Independence Model]] derives the weight and works it on query 185.

## Terms used on this page

- **Prior, posterior, likelihood:** the probability of a hypothesis before the evidence, after it, and the probability of the evidence under the hypothesis.
- **Odds:** $P(A)/(1 - P(A))$; **log odds** are their logarithm.
- **Likelihood ratio:** the probability of the evidence if a document is relevant divided by its probability if not; it multiplies the prior odds to give the posterior odds.
- **Conditional independence given relevance:** within the relevant documents, and within the nonrelevant documents, the presence of one term tells nothing about another.
- **Co-occurrence ratio** (this page's term): the number of documents of a class containing two terms, divided by the number independence within that class predicts.
- **Linked dependence:** the assumption that, for each pattern of presence and absence of the terms, the ratio of its probability among relevant documents to its probability among nonrelevant ones is the product of the terms' own ratios; for two terms that both occur, it requires their co-occurrence ratio to be the same in both classes.
- **Maximum likelihood estimate:** the parameter value under which the observed data are most probable; for a proportion, the relative frequency.
- **Smoothing, pseudo-count:** adding a small count to each outcome so that no estimated probability is exactly 0 or 1.
- **Beta prior, conjugate prior:** a prior density proportional to $p^{a-1}(1-p)^{b-1}$; conjugate because the posterior after binary observations is again a Beta density.

## Worked problems

Problem 1 is adapted from Manning, Raghavan and Schütze (2008), Exercise 11.3, in this page's notation; the solution is the site's own. Problems 2 to 4 are posed on this page's examples, and the script recomputes and asserts every number in them.

**Problem 1 (the maximum likelihood estimate of $p_t$; adapted from Manning, Raghavan and Schütze (2008), Exercise 11.3).** A term's presence is observed in each of the $S$ relevant documents of a collection, and the term occurs in $s$ of them. Taking those $S$ observations as the data, show that the value of $p_t = P(x_t = 1 \mid R = 1)$ that maximizes the probability of the data is $s / S$.

Each relevant document contains the term with probability $p$ and lacks it with probability $1 - p$, and the observations are treated as independent. The probability of a particular set of observations with $s$ presences and $S - s$ absences is therefore the **likelihood**

$$L(p) = p^{s} (1 - p)^{S - s}, \qquad 0 \le p \le 1.$$

Suppose first that $0 < s < S$. Then $L(0) = L(1) = 0$ and $L(p) > 0$ in between, so the maximum is at an interior point where the derivative vanishes. The logarithm is increasing, so $\log L$ has its maximum at the same point, and

$$\frac{d}{dp} \log L(p) = \frac{s}{p} - \frac{S - s}{1 - p} = 0 \iff s(1 - p) = (S - s)\,p \iff p = \frac{s}{S}.$$

The second derivative, $-s/p^2 - (S - s)/(1 - p)^2$, is negative everywhere on $0 < p < 1$, so this single stationary point is the maximum. In the two remaining cases the formula still holds. If $s = 0$, then $L(p) = (1 - p)^S$ decreases in $p$ and is largest at $p = 0 = s/S$. If $s = S$, then $L(p) = p^S$ increases and is largest at $p = 1 = s/S$. So the maximum likelihood estimate is $s/S$ in every case. For *panel* in query 185 it is $9/9 = 1$, the boundary case that makes the unsmoothed weight infinite.

**Problem 2 (the prior at which one term tips the balance).** In the invented collection the prior is 0.01, and the first term has $P(x_1 = 1 \mid R = 1) = 0.8$ and $P(x_1 = 1 \mid R = 0) = 0.05$. For which priors does the first term alone make a document that contains it more likely relevant than not?

A posterior above one half is posterior odds above 1. In odds form the posterior odds are the prior odds times the likelihood ratio 16, so the condition is $O(R) > 1/16$. Converting with $p = O/(1 + O)$, which increases with $O$, the prior must exceed $\tfrac{1/16}{1 + 1/16} = 1/17 \approx 0.0588$. At the example's prior of 0.01 the posterior is 0.139; at a prior of exactly $1/17$ it is exactly one half. In the figure of posterior against prior, the curve for likelihood ratio 16 crosses 0.5 at that point.

**Problem 3 (one term present, one absent).** With the same prior and the two terms of the invented collection (the second has probabilities 0.6 and 0.1 of occurring in relevant and nonrelevant documents), find the probability of relevance of a document that contains the first term and lacks the second, assuming conditional independence.

Under conditional independence the likelihood ratios multiply. Presence of the first term contributes $0.8 / 0.05 = 16$. Absence of the second contributes $(1 - 0.6)/(1 - 0.1) = 0.4/0.9 = 0.4444$. The posterior odds are

$$0.010101 \times 16 \times 0.4444 = 0.07183,$$

and the probability is $0.07183 / 1.07183 = 0.0670$. In log odds this is $-4.5951 + 2.7726 - 0.8109 \approx -2.633$. The missing second term multiplies the odds by 0.444 and so roughly halves the 0.139 that the first term alone gave: absence is evidence, with a negative weight.

**Problem 4 (the overcount on query 185, from the raw counts).** In Cranfield, counting Porter stems, *panel* occurs in 45 abstracts, *flutter* in 56 and both in 20. All nine abstracts judged relevant to query 185 (*experimental studies on panel flutter*) contain both words. (a) Find $P(\textit{flutter} \mid \textit{panel})$ and $P(\textit{panel} \mid \textit{flutter})$ over the collection and check Bayes' rule on them. (b) Find the true probability of relevance to query 185 of an abstract containing both words, and the probability a model would compute by multiplying the two terms' likelihood ratios as if they were conditionally independent.

(a) Of the 45 abstracts with *panel*, 20 contain *flutter*, so $P(\textit{flutter} \mid \textit{panel}) = 20/45 = 0.444$, eleven times the unconditional $56/1400 = 0.040$. Of the 56 with *flutter*, 20 contain *panel*: $P(\textit{panel} \mid \textit{flutter}) = 20/56 = 0.357$. Bayes' rule gives the same value from the other direction: $\tfrac{20}{45} \times \tfrac{45}{1400} \big/ \tfrac{56}{1400} = \tfrac{20}{56}$.

(b) By counting, 20 abstracts contain both words and 9 of them are relevant, so the true probability is $9/20 = 0.45$, odds of $9 : 11 = 0.818$. For the model's figure we need each term's rate in the two classes. All 9 relevant abstracts contain each word. Among the 1,391 abstracts not judged relevant, $45 - 9 = 36$ contain *panel* and $56 - 9 = 47$ contain *flutter*. The prior odds are $9/1391$, and the likelihood ratios are $1 \big/ \tfrac{36}{1391} = 38.64$ and $1 \big/ \tfrac{47}{1391} = 29.60$. Their product with the prior odds is

$$\frac{9}{1391} \times \frac{1391}{36} \times \frac{1391}{47} = \frac{9 \times 1391}{36 \times 47} = 7.40,$$

a probability of $7.40 / 8.40 = 0.881$. The independence assumption nearly doubles the probability (0.881 against 0.45) and inflates the odds by a factor of 9.04 (the ratio of 7.40 to 0.818, computed before rounding). That factor is the ratio $\rho_0 / \rho_1$ of the section on *panel* and *flutter*: the co-occurrence ratio among the nonrelevant abstracts, 11 observed against $36 \times 47 / 1391 = 1.22$ predicted, divided by the ratio of 1 among the relevant ones. The double counting does not reorder the 20 abstracts that contain both words, since all receive the same inflated score.

## Relevance evidence is a contrast between two classes

In every calculation on this page, what a term says about relevance is a comparison between relevant and nonrelevant documents, applied to the prior. The 80 percent of the invented collection means nothing until it is set against the 5 percent and the 99-to-1 prior, and then a sixteen-to-one likelihood ratio lifts a 1 percent prior only to 14 percent. An absent term is evidence when it is rarer among relevant documents than among the others, and a term equally common in both has weight zero. Independence fails for *panel* and *flutter*, but what the model's odds lose is again a contrast: the ninefold inflation is the co-occurrence ratio among nonrelevant abstracts against the ratio among relevant ones, and it would vanish if the two were equal. Smoothing keeps the contrast finite when a handful of judged documents cannot support certainty, and with no judgments at all it leaves only the nonrelevant side, an inverse document frequency.

Several pages take the subject further. [[probability-ranking-principle|The Probability Ranking Principle]] proves that sorting by probability of relevance is optimal under stated conditions and shows an ambiguous query on which it fails. [[binary-independence-model|Binary Independence Model]] derives the log odds ratio weight from these rules and computes it on query 185 with and without judgments. [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] shows when double counting leaves a classification unchanged. [[relevance-feedback|Relevance Feedback]] re-estimates the Robertson–Spärck Jones weight from a searcher's judgments, and [[choosing-priors|Choosing a Prior]] chooses the strength of a smoothing prior from the Cranfield abstracts.

## References

- Cooper, W. S. (1995). Some inconsistencies and misidentified modeling assumptions in probabilistic information retrieval. *ACM Transactions on Information Systems*, 13(1), 100–111. https://doi.org/10.1145/195705.195735. Cited from Robertson and Zaragoza (2009).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §11.1 and §11.3.1 to §11.3.4, and Exercise 11.3. Cambridge University Press. Online edition (2009); quotations and the exercise number follow it.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Robertson, S. E., and Spärck Jones, K. (1976). Relevance weighting of search terms. *Journal of the American Society for Information Science*, 27(3), 129–146. Cited from Robertson and Zaragoza (2009).
- Robertson, S. E., and Spärck Jones, K. (1994). Simple, proven approaches to text retrieval. Technical Report UCAM-CL-TR-356, University of Cambridge Computer Laboratory. Version with updates to February 2006.
