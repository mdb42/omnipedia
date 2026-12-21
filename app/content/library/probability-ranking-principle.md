---
title: The Probability Ranking Principle
summary: Why a search engine should sort documents by their probability of relevance, and what that order cannot promise. The principle's statement and its history from Maron to Cooper and Robertson; a proof by adjacent swaps that the sorted order maximizes expected precision at every cutoff; the Bayes rule under 1/0 loss, proved, with the threshold of one half; unequal retrieval costs, which keep the order and move the threshold; an ambiguous query on which the principle's order fails users who want one answer; the assumptions behind the proof; and why ranking needs no calibrated probabilities while stopping does. Running example: four documents with probabilities 0.2, 0.9, 0.5 and 0.6.
tags: information retrieval, probabilistic models, ranking
parent: probabilistic-retrieval
---

Sorting documents by decreasing probability of relevance maximizes the expected number of relevant documents, and so expected precision, at every cutoff at once. The sorted order also minimizes expected 1/0 loss at every cutoff, and the best set to return holds the documents more likely relevant than not. If a retrieved nonrelevant document costs $C_0$ and a missed relevant one $C_1$, the order is unchanged and the threshold moves to $C_0/(C_0 + C_1)$, the one point where probabilities must be calibrated. Limits: the proof assumes known probabilities and success counted document by document. On an ambiguous query whose two senses are meant by 60 and 40 percent of users, the principle's order gives 60 percent of them a relevant document in the top two; a diversified order gives all of them one.

Four documents are waiting to be shown for a query. The system believes their chances of being relevant are 0.2, 0.9, 0.5 and 0.6, and a user will read some number of them from the top of the list. The system does not know how many. Ranking by probability of relevance, highest chance first, is the obvious order. Whether it is the best order for every user, wherever each one stops, depends on what "best" is taken to mean, and the answer is yes for one meaning and no for another.

The **Probability Ranking Principle** (PRP) says to rank documents in decreasing order of their probability of [[relevance|relevance]] to the query, and claims that under stated conditions no other ordering does better. It is the theoretical justification for ranked retrieval. The classical probabilistic models, from the [[binary-independence-model|Binary Independence Model]] to [[okapi-bm25|Okapi BM25]], are attempts to estimate the quantity the principle says to sort by, or a score that sorts the same way.

This page assumes the notation of [[probability-for-information-retrieval|Probability for Information Retrieval]] and the measures of [[precision-and-recall|Precision, Recall, and the F Measure]]. It is the home of the Probability Ranking Principle, the Bayes optimal decision rule for retrieval under 1/0 loss, and the cost threshold for retrieving a document. It follows Manning, Raghavan, and Schütze (2008, §11.2), van Rijsbergen (1979, ch. 6) and Robertson and Zaragoza (2009, §§2.2–2.5). Its numbers are computed by `tools/experiments/cranfield/prp_examples.py` in the site's repository; they are exact sums of the stated probabilities, printed to the decimals shown.

## The principle as Robertson stated it

The Probability Ranking Principle treats relevance as a quantity the system cannot see. Write $R$ for the relevance of document $d$ to query $q$: a binary random variable equal to 1 if $d$ is relevant and 0 otherwise (Manning et al., 2008, §11.2.1). The system observes only representations of the document and the query, and from them it can at best estimate $P(R = 1 \mid d, q)$. Robertson and Zaragoza (2009, §2.3) put the setting this way: "the only information assumed to be absent is the actual relevance property itself".

The standard statement is Robertson's (1977), in the wording Manning et al. (2008, §11.2.1) quote from van Rijsbergen (1979, pp. 113–114):

> If a reference retrieval system's response to each request is a ranking of the documents in the collection in order of decreasing probability of relevance to the user who submitted the request, where the probabilities are estimated as accurately as possible on the basis of whatever data have been made available to the system for this purpose, the overall effectiveness of the system to its user will be the best that is obtainable on the basis of those data.

Two phrases carry the weight. "The best that is obtainable" leaves open what effectiveness means, and the sections below make it precise as expected precision at every cutoff and as expected loss. "On the basis of those data" concedes that the probabilities are estimates, so the promise is the best ranking the evidence allows, not the best ranking possible.

### Where the principle came from

The principle has no single author. Manning et al. (2008, §11.5) name Maron and Kuhns (1960) as the first major presentation of a probabilistic model of retrieval, and say that the idea of the PRP is "variously attributed to S. E. Robertson, M. E. Maron and W. S. Cooper"; Robertson and Spärck Jones (1976) called it the "Probabilistic Ordering Principle". Van Rijsbergen (1979, ch. 6) reports that Robertson attributes the principle to Cooper, "although Maron in 1964 already claimed its optimality".

By 1977 the principle had also been questioned, and by Cooper. The abstract of Robertson's 1977 paper says that the principle "has been brought into question by Cooper", that it can be justified under certain assumptions, and that it does not hold where those assumptions fail. It locates the difficulty in one place: "The major problem appears to lie in the way the principle considers each document independently of the rest." Van Rijsbergen (1979, ch. 6) adds that Robertson shows the principle to hold when effectiveness is measured by recall and fallout. The principle's standard statement thus arrived with its limits already in view. The ambiguous query below is, in this page's reading, a case of the kind the abstract describes.

## Why the sorted order is optimal at every cutoff

The four documents show what "best at every cutoff" means. Suppose the user reads the top $k$ documents, for some $k$ the system does not know in advance. The expected number of relevant documents among them is the sum of their probabilities of relevance, so the expected [[precision-and-recall|precision]] at $k$ is the average of those probabilities. The table compares the sorted order with the order in which the documents were listed:

| Ordering | P@1 | P@2 | P@3 | P@4 |
|---|---|---|---|---|
| By probability: 0.9, 0.6, 0.5, 0.2 | 0.900 | 0.750 | 0.667 | 0.550 |
| As given: 0.2, 0.9, 0.5, 0.6 | 0.200 | 0.550 | 0.533 | 0.550 |

For any fixed $k$, a sum of $k$ probabilities is largest when it takes the $k$ largest, and sorting puts exactly those at the top for every $k$ at once. So the sorted list maximizes expected precision at every cutoff simultaneously, wherever the user stops. At $k = 4$ the two orderings tie, because both include all four documents; the order matters only to users who stop earlier.

### The argument step by step

"Best at every cutoff at once" is stronger than "best at the cutoff the user picks", so it is worth proving. The plan in one sentence: fixing any one out-of-order adjacent pair helps one cutoff and harms none, and enough such fixes reach the sorted order.

1. **Expectation is additive.** Let $R_i$ be the relevance of the document at position $i$, and $p_i$ its probability of relevance. The number of relevant documents in the top $k$ is $R_1 + \dots + R_k$, and its expectation is $p_1 + \dots + p_k$, whatever the dependence between the $R_i$. Expected precision at $k$ is this sum divided by $k$.
2. **An adjacent swap changes one cutoff.** Take any ordering in which a document with probability $p_i$ sits directly above one with a larger probability $p_{i+1}$, and swap the two. For every cutoff $k < i$ neither document is in the top $k$, and for every $k > i$ both are, so those sums are unchanged. Only the cutoff $k = i$ changes: its top set now contains $p_{i+1}$ instead of $p_i$, and its sum rises by $p_{i+1} - p_i > 0$.
3. **Sort by repeated swaps.** Any ordering can be turned into the sorted one by repeatedly swapping adjacent pairs that are out of order, as bubble sort does. Each swap raises one cutoff's expected precision and leaves the others unchanged.
4. **Conclusion.** The sorted ordering is at least as good as every other ordering at every cutoff, so it is optimal for a user who stops at any $k$, and for any mixture of users who stop at different depths.

**Check on the four documents.** The ordering 0.9, 0.5, 0.6, 0.2 has one pair out of order. Its expected relevant counts at $k = 1, \dots, 4$ are 0.9, 1.4, 2.0, 2.2, against 0.9, 1.5, 2.0, 2.2 for the sorted order. The single swap that fixes it changes only $k = 2$, by $0.6 - 0.5$.

The conclusion reaches further than precision, by a generalization that is this page's own derivation (the sources state the result for precision and for 1/0 loss). Any measure that gives each position a weight $w_i$, with $w_1 \ge w_2 \ge \dots \ge 0$, and adds up $w_i R_i$ can be rewritten as $\sum_k (w_k - w_{k+1})(R_1 + \dots + R_k)$, taking $w$ as zero past the last position: a sum of top-$k$ counts with nonnegative coefficients. The sorted order maximizes the expectation of every top-$k$ count, so it maximizes the expectation of any such measure. Discounted cumulative gain with binary relevance is one. [[ndcg|Discounted Cumulative Gain and nDCG]] uses the same exchange argument to prove that its ideal ranking sorts by grade, and [[listwise-losses|Listwise Losses]] uses it to sort by expected normalized gain.

Step 1 is where the argument's assumptions hide. Additivity holds for any dependence, but it fixes the *expected number* of relevant documents as the measure of success. A user who wants one good answer is not served by an expected count, and the ambiguous query below shows the difference.

## The same idea as a decision: the Bayes rule under 1/0 loss

A ranking leaves the stopping point to the user. A system that must return a set, such as a filter or a classifier, has to decide for each document whether to return it at all, and the reasoning that ordered the documents also answers that. Under **1/0 loss**, each retrieved nonrelevant document and each missed relevant document costs one unit, and a correct decision costs nothing. The **Bayes optimal decision rule** is to retrieve $d$ if and only if

$$P(R = 1 \mid d, q) > P(R = 0 \mid d, q),$$

that is, if the document is more likely relevant than not (Manning et al., 2008, §11.2.1, eq. 11.6). By Bayes' rule the two sides share the factor $1/P(d \mid q)$, so the same test compares $P(d \mid R = 1, q)\,P(R = 1 \mid q)$ with $P(d \mid R = 0, q)\,P(R = 0 \mid q)$; van Rijsbergen (1979, ch. 6) writes the rule in this form, which is the one the [[binary-independence-model|Binary Independence Model]] goes on to estimate. Manning et al. (2008, §11.2.1, Theorem 11.1) state that the PRP "is optimal, in the sense that it minimizes the expected loss (also known as the Bayes risk) under 1/0 loss", and refer to Ripley (1996) for the proof. The proof is short enough to give here.

**Theorem (optimality under 1/0 loss).** Let each document $d$ have probability of relevance $p_d$. (a) Among all sets of documents a system could return, the set $\{d : p_d > \tfrac12\}$ has the least expected 1/0 loss. (b) Among all sets of exactly $k$ documents, the top $k$ of the ranking by decreasing $p_d$ has the least expected 1/0 loss, for every $k$.

**Proof.** Let $S$ be the set returned. The loss is the number of nonrelevant documents in $S$ plus the number of relevant documents outside $S$. A document in $S$ is nonrelevant with probability $1 - p_d$, and a document outside $S$ is relevant with probability $p_d$. Expectation is additive, whatever the dependence between documents, so the expected loss is

$$L(S) = \sum_{d \in S} (1 - p_d) + \sum_{d \notin S} p_d.$$

(a) Each document contributes one term to $L(S)$, and the choice for one document does not affect any other document's term. A document contributes $1 - p_d$ if returned and $p_d$ if not, so $L(S) \ge \sum_d \min(p_d,\, 1 - p_d)$ for every $S$. The set $\{d : p_d > \tfrac12\}$ attains this bound, because $1 - p_d < p_d$ exactly when $p_d > \tfrac12$. A document with $p_d = \tfrac12$ contributes $\tfrac12$ either way.

(b) Write $T = \sum_d p_d$ for the expected number of relevant documents in the collection. For a set $S$ of $k$ documents, $\sum_{d \in S}(1 - p_d) = k - \sum_{d \in S} p_d$ and $\sum_{d \notin S} p_d = T - \sum_{d \in S} p_d$, so

$$L(S) = k + T - 2 \sum_{d \in S} p_d.$$

Here $k$ and $T$ are fixed, so $L(S)$ is least when $\sum_{d \in S} p_d$ is greatest, and a sum of $k$ of the probabilities is greatest when it takes the $k$ largest. Those are the top $k$ of the sorted ranking. $\blacksquare$

Part (b) says that a ranking by probability minimizes the expected loss wherever it is cut, which is the ranking form of the theorem; van Rijsbergen (1979, ch. 6) makes the same point, that the optimality of the ranking principle "follows immediately from the optimality of the decision rule at any cut-off". Part (a) says where to cut.

**Example (the Bayes set for the four documents).** Under 1/0 loss the documents at 0.9 and 0.6 go into the returned set, and the one at 0.2 stays out. The one at exactly 0.5 is a tie: including it or leaving it out costs the same. If a system returns the top $k$ of the sorted four, the expected loss is the expected number of nonrelevant documents returned plus the expected number of relevant documents left out:

| Documents returned | none | top 1 | top 2 | top 3 | all 4 |
|---|---|---|---|---|---|
| Expected loss | 2.2 | 1.4 | 1.2 | 1.2 | 1.8 |

The formula of part (b) gives the same row: with $T = 2.2$, the top 2 cost $2 + 2.2 - 2(0.9 + 0.6) = 1.2$. The loss falls while the next document is more likely relevant than not (0.9, then 0.6) and rises once it is less likely (0.2). The document at exactly 0.5 costs as much to include as to leave out, which is why the top-2 and top-3 sets tie. Returning the top of the sorted list and stopping where the probability crosses one half is the Bayes rule.

## Unequal retrieval costs move the threshold, not the order

The threshold of one half comes from charging every error one unit, a choice van Rijsbergen (1979, ch. 6) calls "not so reasonable". In professional search a missed document can decide a case or a review ([[search-in-professional-domains|Search in Professional Domains]]), while a web searcher who finds one good page is usually satisfied. Following Manning et al. (2008, §11.2.2), let $C_1$ be the cost of failing to retrieve a relevant document and $C_0$ the cost of retrieving a nonrelevant one. Writing $p_d = P(R = 1 \mid d, q)$, the PRP with retrieval costs says that document $d$ should be retrieved next if, for every document $d'$ not yet retrieved,

$$C_0 (1 - p_d) - C_1\, p_d \;\le\; C_0 (1 - p_{d'}) - C_1\, p_{d'}.$$

The left side is the net expected cost of retrieving $d$: the cost incurred if it is nonrelevant, minus the cost saved by not missing it if it is relevant. Collecting the terms in $p_d$ shows how it varies:

$$C_0 (1 - p_d) - C_1\, p_d = C_0 - (C_0 + C_1)\, p_d.$$

This is a straight line in $p_d$ with slope $-(C_0 + C_1)$, which is negative whenever the costs are positive. The net cost therefore falls as $p_d$ rises, the document with the least net cost is the one with the greatest probability, and the rule with costs produces the same ordering as the rule without them.

What the costs change is where to stop. Retrieving a document is worthwhile when its net expected cost is negative:

$$C_0 (1 - p_d) < C_1\, p_d \quad\text{exactly when}\quad p_d > \frac{C_0}{C_0 + C_1}.$$

With equal costs the threshold is $\tfrac12$, the Bayes rule of the previous section.

**Example (a miss nine times as costly).** For the four documents, suppose missing a relevant document is nine times as costly as reading a nonrelevant one, $C_1 = 9 C_0$. The threshold falls to $C_0 / (C_0 + 9 C_0) = 1/10$, so every document with more than a 10 percent chance of relevance is worth returning, including the one at 0.2: all four go in. The order in which they are shown has not changed at all.

{{figure: cost-threshold.svg | Net expected cost of retrieving a document, in units of C0, against its probability of relevance. Notice that both lines fall as the probability rises, so both cost settings rank documents in the same order. What differs is where they cross zero: 0.5 when the two errors cost the same, 0.1 when missing a relevant document costs nine times as much. Below zero, retrieving the document is worth it.}}

The threshold is the one place where the PRP needs *calibrated* probabilities. To decide whether a document's probability exceeds 0.1, its score must actually be a probability. A ranking function such as BM25, whose scores are not probabilities, can produce the right order and still give no guidance on where to stop. Robertson and Zaragoza (2009, §2.5) make the same distinction for the models derived from the principle: the transformations that keep only the rank order serve ranking well, but adaptive filtering needs an explicit probability of relevance for each document, and the derivation "is not easily reversible" to give one. [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] defines when stated probabilities can be taken at their word and how to measure it.

## Where the principle fails: an ambiguous query

The proof maximizes the expected *number* of relevant documents. Many users want something else: one document that answers the question. When the relevance of documents is correlated, those two goals pull apart, and the PRP's order is no longer the best for the second.

Consider a query with two senses, such as *jaguar* the car and *jaguar* the animal. Suppose 60 percent of the users who type it mean the car and 40 percent the animal. Four documents are candidates: three about the car (A1, A2, A3), each relevant exactly when the user means the car, and one about the animal (B), relevant exactly when the user means the animal. Each A document has probability of relevance 0.6, and B has 0.4. The PRP ranks A1, A2, A3, B. A diversified ranking puts B second. The diversified ranking gives more users at least one relevant document in the top two, although it has fewer relevant documents there on average:

| Ordering | E[relevant in top 2] | P(at least one relevant in top 2) |
|---|---|---|
| PRP: A1, A2, A3, B | 1.2 | 0.6 |
| Diverse: A1, B, A2, A3 | 1.0 | 1.0 |

The PRP order wins on the measure it was proved for. Car users find two relevant documents in the top two, so the expectation is $2 \times 0.6 = 1.2$. But the 40 percent of users who meant the animal find nothing until position four. The diverse order gives every user at least one relevant document in the top two. Over all 24 orderings (the script enumerates them), 1.2 is the most relevant documents expected in the top two, and 1.0 the highest probability of at least one. The PRP order achieves the first and not the second.

{{figure: ambiguous-query.svg | The ambiguous query at cutoffs 1 to 4. Left: the PRP order has at least as many relevant documents expected at every cutoff, and more at cutoffs 2 and 3. Right: notice the gap at position 2, where the diverse order already reaches a relevant document for every user while the PRP order leaves 40 percent of users with nothing until position 4.}}

The failure comes from the measure fixed in step 1 of the proof. An expected count is blind to dependence, and the relevance of A1, A2 and A3 is not independent: if A1 is irrelevant to a user, so are A2 and A3. The PRP scores each document as if it were alone, so it cannot see that the second car document adds nothing for the users the first one failed. This is the problem Robertson's (1977) abstract locates in "the way the principle considers each document independently of the rest".

The probabilities in this example are shares of a population of users, and that is where Robertson and Zaragoza (2009, §2.3) place the known counter-examples: they "depend on probabilities defined over a population of users", and the principle "is safe for the case considered: an individual user". Their development assumes a single information need (§2.2), and an ambiguous query is exactly the case that assumption sets aside. [[result-diversification|Result Diversification]] starts from this failure and builds rankings that cover the senses of a query, and [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] works maximal marginal relevance on a `jaguar` example of its own.

## Assumptions the proof depends on

The optimality of the sorted order, at every cutoff and under 1/0 loss, rests on several assumptions, and an ambiguous query, whose users mean different things by the same words, breaks only one of them, the second below. Where an assumption fails in practice, its item names the page that takes the failure up.

1. **The probabilities are known.** The proof assumes the system has $P(R = 1 \mid d, q)$, not an estimate of it. Manning et al. (2008, §11.2.1) note that the proof "requires that all probabilities are known correctly. This is never the case in practice", and van Rijsbergen (1979, ch. 6) calls the assumption "extremely troublesome". A ranking is only as good as its estimates. Robertson's statement hedges on this point already, promising only the best effectiveness obtainable from the data available.
2. **Relevance is judged one document at a time, for one information need.** Robertson and Zaragoza (2009, §2.2) assume relevance to be "assessable without reference to other documents", call the assumption "at the least arguable", and consider a single information need "rather than the multiple needs or intents that might be represented by a single text query"; an ambiguous query falls outside both. The proof's arithmetic does not need independence, since additivity holds under any dependence; the assumption enters in taking the expected count as what serves the user. Manning et al. (2008, §11.3) call the corresponding independence assumption "incorrect" and "especially harmful in practice if it allows a system to return duplicate or near duplicate documents". A document's usefulness after the user has seen others is its **marginal relevance** (Manning et al., 2008, §8.5.1, after Carbonell and Goldstein, 1998), and maximal marginal relevance re-ranks to reduce redundancy while keeping relevance to the query ([[result-diversification|Result Diversification]]).
3. **Relevance is binary.** Users experience degrees of usefulness. Measures such as [[ndcg|nDCG]] were designed for graded relevance, and [[learning-to-rank|Learning to Rank]] trains rankers with losses built on such measures rather than on a binary probability. [[listwise-losses|Listwise Losses]] gives an explicit case in which one such loss's minimizer orders two documents against expected nDCG.
4. **The user reads down the list from the top.** The proof's cutoffs assume a user who reads the list in order and stops at some depth. Interfaces with snippets, images and answer boxes depart from that reading model. Users also examine lower positions less often, so their clicks favor whatever was ranked high; [[learning-from-clicks|Learning from Clicks]] models this with the examination hypothesis and corrects for it with inverse propensity weighting.
5. **One query at a time.** Van Rijsbergen (1979, ch. 6) warns that the principle "can only be shown to be true for one query". It does not say that performance averaged over many queries is optimized; that would need a stated way of averaging across queries.

None of this makes the PRP wrong. It makes it a theorem about an idealized setting, and the useful question for any ranking model becomes how closely its scores track the true probability of relevance.

## Estimating the probability

The four documents arrived with their probabilities attached, and real documents do not. The PRP gives no recipe for computing $P(R = 1 \mid d, q)$. With relevance judgments for every query-document pair one could estimate it directly, but judgments are expensive and the space of queries has no practical bound. Models therefore estimate it from features of the document and query, most simply from which query terms the document contains.

- The [[binary-independence-model|Binary Independence Model]] represents each document by the presence or absence of terms, assumes the terms conditionally independent given relevance, and derives a ranking that is monotonic in the probability of relevance.
- [[okapi-bm25|Okapi BM25]] keeps the probabilistic framing while adding term frequency and document length.
- [[inference-network-model|Bayesian Inference Networks]] compute a belief that the information need is met by propagating probabilities through a network of documents, concepts and query operators.
- [[language-models-for-retrieval|Language Models for Retrieval]] rank by a different quantity, $P(q \mid d)$, which can be connected back to the PRP under further assumptions.

**Example (a model need not output probabilities).** A common misreading is that a model following the PRP must output probabilities. It need not: any score that is a strictly increasing function of $P(R = 1 \mid d, q)$ produces the same ordering, so a model never needs calibrated probabilities to rank in the principle's order. Robertson and Zaragoza (2009, §2.4) call two such scores rank equivalent. The derivation of the Binary Independence Model uses this freedom at every step: it replaces probabilities with odds, drops factors that are constant for a query, and takes logarithms. Calibration matters only when the scores themselves are used, as in any stopping threshold, one half included.

## Terms used on this page

- **Probability of relevance**, $P(R = 1 \mid d, q)$: the system's probability that document $d$ is relevant to query $q$, given the data it has.
- **Probability Ranking Principle (PRP)**: rank documents in decreasing order of their probability of relevance.
- **Cutoff**: the depth $k$ at which a user stops reading a ranked list.
- **1/0 loss**: a cost of one unit for each retrieved nonrelevant document and each missed relevant document, and none for a correct decision.
- **Expected loss (Bayes risk)**: the loss averaged over the uncertainty in relevance.
- **Bayes optimal decision rule**: retrieve a document exactly when it is more likely relevant than not; the decision that minimizes expected 1/0 loss.
- **Retrieval costs** $C_0$ and $C_1$: the cost of retrieving a nonrelevant document and of failing to retrieve a relevant one.
- **Calibrated**: of a score, meaning that it can be read as a probability; needed for a stopping threshold, not for an order.
- **Rank equivalent**: of two scores, producing the same ordering.
- **Marginal relevance**: a document's usefulness given the documents the user has already seen.

## Worked problems

These three problems are the site's own, posed on new sets of documents so that each result of the page is used once. The script recomputes and asserts every number.

**Problem 1.** Five documents have probabilities of relevance 0.7, 0.3, 0.45, 0.85 and 0.1. Give the ranking the principle prescribes, its expected precision at each cutoff, and the set a system should return under 1/0 loss.

The principle sorts by decreasing probability: 0.85, 0.7, 0.45, 0.3, 0.1. The expected number of relevant documents in the top $k$ is the running sum, and expected precision divides it by $k$ (rounded to three decimals):

| Cutoff $k$ | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Expected relevant in top $k$ | 0.85 | 1.55 | 2.00 | 2.30 | 2.40 |
| Expected precision at $k$ | 0.850 | 0.775 | 0.667 | 0.575 | 0.480 |
| Expected 1/0 loss of returning the top $k$ | 1.70 | 1.30 | 1.40 | 1.80 | 2.60 |

By the swap argument no other ordering has a larger entry in the first two rows at any cutoff. The loss row uses $L = k + T - 2\sum_{d \in S} p_d$ with $T = 2.40$: for $k = 2$ it is $2 + 2.40 - 2(1.55) = 1.30$. Returning nothing costs $T = 2.40$. By part (a) of the theorem the best set holds the documents with probability above one half, which are the two at 0.85 and 0.7, and the table agrees: the loss is least, 1.30, at $k = 2$. The third document, at 0.45, is more likely nonrelevant than relevant, and adding it raises the loss by $(1 - 0.45) - 0.45 = 0.10$.

**Problem 2.** For the same five documents, find the set to return (a) when a missed relevant document costs three times as much as a retrieved nonrelevant one, and (b) when it costs a third as much. Confirm (a) by computing the expected cost of each cutoff.

The threshold is $C_0 / (C_0 + C_1)$. (a) With $C_1 = 3 C_0$ it is $1/4$, so the four documents with probability above 0.25 are returned: 0.85, 0.7, 0.45 and 0.3. (b) With $C_0 = 3 C_1$ it is $3/4$, and only the document at 0.85 is returned. The ranking is the same in both cases.

For the confirmation take $C_0 = 1$ and $C_1 = 3$. Returning the top $k$ has expected cost $\sum_{d \in S}(1 - p_d) + 3 \sum_{d \notin S} p_d$:

| Documents returned | none | top 1 | top 2 | top 3 | top 4 | all 5 |
|---|---|---|---|---|---|---|
| Expected cost | 7.20 | 4.80 | 3.00 | 2.20 | 2.00 | 2.60 |

For example, the top 4 cost $(0.15 + 0.30 + 0.55 + 0.70) + 3(0.10) = 2.00$. The cost is least at the top 4, as the threshold predicted. Each added document changes the cost by $(1 - p_d) - 3 p_d = 1 - 4 p_d$, which is negative exactly when $p_d > 1/4$.

**Problem 3.** A query has three senses, meant by 50, 30 and 20 percent of its users. Documents A1 and A2 are relevant exactly to the first sense, B to the second and C to the third. Compare the principle's ranking with the ranking A1, B, C, A2 on the expected number of relevant documents, on the probability of at least one relevant document, and on the expected reciprocal rank of the first relevant document.

The probabilities of relevance are 0.5, 0.5, 0.3 and 0.2, so the principle ranks A1, A2, B, C. A user of the first sense finds relevant documents wherever A1 and A2 stand, a user of the second only at B, and a user of the third only at C.

| Cutoff $k$ | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| PRP order, expected relevant in top $k$ | 0.5 | 1.0 | 1.3 | 1.5 |
| Diverse order, expected relevant in top $k$ | 0.5 | 0.8 | 1.0 | 1.5 |
| PRP order, P(at least one relevant in top $k$) | 0.5 | 0.5 | 0.8 | 1.0 |
| Diverse order, P(at least one relevant in top $k$) | 0.5 | 0.8 | 1.0 | 1.0 |

The principle's order is never worse on the expected count, as the proof guarantees, and strictly better at $k = 2$ and $k = 3$. The diverse order is never worse on the probability of at least one relevant document, and strictly better at the same two cutoffs. For the reciprocal rank, a user's first relevant document is at rank 1, 3 or 4 under the principle's order, according to sense, and at rank 1, 2 or 3 under the diverse order:

$$0.5 \times 1 + 0.3 \times \tfrac13 + 0.2 \times \tfrac14 = 0.650, \qquad 0.5 \times 1 + 0.3 \times \tfrac12 + 0.2 \times \tfrac13 = 0.717.$$

The diverse order is better for a user who wants one answer. Enumerating all 24 orderings, the script confirms that 0.717 is the largest expected reciprocal rank any ordering achieves, and that no ordering reaches both 1.0 expected relevant documents and probability 0.8 of at least one relevant document at $k = 2$. On this query the two goals cannot both be met at $k = 2$, and the principle's order is optimal for the first only.

## What the order can promise, and what it cannot

Given the probabilities, sorting by them is optimal for any measure that adds up, document by document, a value that grows with that document's own binary relevance, with weights that do not rise down the list: expected precision at every cutoff, discounted cumulative gain, expected 1/0 loss of every top-$k$ set, and their mixtures. The proof needs nothing but the additivity of expectation and adjacent swaps, which is why it holds whatever the dependence between documents. Two things lie outside that promise. The order does not say where to stop, which needs costs and calibrated probabilities. And it is not optimal for what a user values jointly over documents, such as one relevant document for each sense of an ambiguous query, as the *jaguar* query and the three-sense problem show.

The rest of probabilistic retrieval estimates the quantity the principle sorts by. The [[binary-independence-model|Binary Independence Model]] makes the first estimate, from nothing more than which query terms each document contains, and reduces it to a sum of term weights. [[okapi-bm25|Okapi BM25]] adds term frequency and document length to that estimate. [[result-diversification|Result Diversification]] takes up the joint value the principle cannot see, and [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] the probabilities a stopping threshold needs.

## References

- Carbonell, J., and Goldstein, J. (1998). The use of MMR, diversity-based reranking for reordering documents and producing summaries. In *Proceedings of SIGIR 1998*, 335–336. Abstract only.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 8.5.1, 11.2, 11.3 and 11.5. Cambridge University Press. Equation and theorem numbers follow the online edition (2009).
- Maron, M. E., and Kuhns, J. L. (1960). On relevance, probabilistic indexing and information retrieval. *Journal of the ACM*, 7(3), 216–244. Cited from Manning, Raghavan, and Schütze (2008, §11.5).
- Ripley, B. D. (1996). *Pattern Recognition and Neural Networks*. Cambridge University Press. Cited from Manning, Raghavan, and Schütze (2008, §11.2.1).
- Robertson, S. E. (1977). The probability ranking principle in IR. *Journal of Documentation*, 33(4), 294–304. Abstract only.
- Robertson, S. E., and Spärck Jones, K. (1976). Relevance weighting of search terms. *Journal of the American Society for Information Science*, 27(3), 129–146. Cited from Manning, Raghavan, and Schütze (2008, §11.5).
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- van Rijsbergen, C. J. (1979). *Information Retrieval* (2nd ed.), chapter 6. Butterworths. Quotations follow the edition the author published online; the page numbers 113–114 are those Manning, Raghavan, and Schütze (2008) give.
