---
title: Binary Independence Model
summary: The classic probabilistic retrieval model. It represents a document by the set of terms it contains, assumes terms independent given relevance, and turns the Probability Ranking Principle into a sum of per-term log odds ratios, the Bernoulli Naive Bayes classifier without its constant. The derivation step by step on Cranfield query 185, experimental studies on panel flutter; the Robertson–Spärck Jones weight with and without relevance judgments; how inverse document frequency emerges and where it turns negative; Greiff's estimate; the ties binary evidence cannot break; three misreadings; and four worked problems.
tags: information retrieval, probabilistic models, ranking
parent: probabilistic-retrieval
---

The Binary Independence Model (BIM) applies the [[probability-ranking-principle|Probability Ranking Principle]] to documents represented as sets of terms, with terms independent given relevance. It ranks by a sum of each matching query term's log odds ratio between relevant and nonrelevant documents: Bernoulli Naive Bayes without its constant. With judgments the weight is the smoothed Robertson–Spärck Jones weight; without them, a fixed guess for relevant documents and collection statistics for the rest reduce it to an IDF. On Cranfield query 185 all nine relevant abstracts rank in the top 20 of 542, in ties (average precision 0.659; 0.736 with the query's own judgments). Over 225 queries without judgments its mean average precision is 0.220 (BM25: 0.307). Limits: term counts and length are ignored, and the score is not a probability.

Cranfield query 185 asks for *experimental studies on panel flutter*. Of the collection's 1,400 aerodynamics abstracts, 542 contain at least one of its content words, and nine are judged relevant. The [[probability-ranking-principle|Probability Ranking Principle]] says to rank the 542 by their probability of relevance, but no system is given those probabilities. All it knows about each abstract, at the simplest, is which of the query's words the abstract contains. The Binary Independence Model is a way to get from that knowledge to a ranking that follows the probability.

The **Binary Independence Model** (BIM) takes the principle literally: rank documents by the probability that each is relevant to the query. Two simplifying assumptions, named in the model's title, make that probability computable: documents are binary vectors of term presence, and terms are independent of each other given relevance. The result is a ranking function that is a plain sum of term weights. When nothing is known about relevance, those weights become [[tf-idf|inverse document frequency]], which gives a theoretical justification for the most frequently used form of IDF (Manning, Raghavan and Schütze, 2008, §11.3.3, p. 227). Robertson and Spärck Jones (1976) introduced the main foundations of the model (same book, §11.5, p. 235).

This page assumes Bayes' rule, odds and add-a-half smoothing as [[probability-for-information-retrieval|Probability for Information Retrieval]] presents them, the principle as [[probability-ranking-principle|The Probability Ranking Principle]] states it, and average precision as [[mean-average-precision|Mean Average Precision]] defines it. It is the home of the BIM's derivation, the retrieval status value, the Robertson–Spärck Jones weight and its no-judgment form, and of the presence patterns of query 185. It follows Manning, Raghavan and Schütze (2008, §§11.3–11.4, pp. 222–235) and Robertson and Zaragoza (2009, §§2.4 and 3.1). The numbers on query 185 are computed by `tools/experiments/cranfield/bim_example.py`, with natural logarithms and rounded as printed, and the figures by `tools/figures/binary-independence-model.py`.

## The model's assumptions: term sets, independence given relevance, neutral non-query terms

**Binary.** The BIM represents a document only by which vocabulary terms it contains, the same set-of-terms view as [[boolean-model|The Boolean Retrieval Model]]. Over a vocabulary of $M$ terms, document $d$ becomes a vector $\vec{x} = (x_1, \dots, x_M)$, with $x_t = 1$ if term $t$ occurs in $d$ and $x_t = 0$ otherwise. How often a term occurs, where it occurs and how long the document is are all discarded. The query is represented the same way, as a vector $\vec{q}$ (Manning, Raghavan and Schütze, 2008, §11.3, p. 222).

**Independence given relevance.** Within the relevant documents, and separately within the nonrelevant ones, terms are assumed to occur independently of one another:

$$P(\vec{x} \mid R, q) = \prod_{t=1}^{M} P(x_t \mid R, q).$$

This is the conditional independence assumption of [[naive-bayes|Naive Bayes Classification]]. It is weaker than independence across the whole collection. Robertson and Zaragoza (2009, §2.4.2, pp. 341–342) point out that it predicts a positive association, over the whole collection, between two query terms that are both correlated with relevance: relevance itself induces the association. So the plain co-occurrence count of two query terms does not refute the BIM. *Panel* and *flutter* occur together in 20 Cranfield abstracts, eleven times the 1.8 that collection-wide independence predicts, and a model of conditional independence expects some excess of that kind: with these counts it predicts about 10 of the 20, the 9 relevant abstracts plus about 1.2 nonrelevant ones (the site's arithmetic from the tables below). The test is within a class. Among the 1,391 abstracts not relevant to query 185, 36 contain *panel*, 47 contain *flutter*, and 11 contain both, where independence within that class predicts $36 \times 47 / 1391 \approx 1.2$ ([[probability-for-information-retrieval|Probability for Information Retrieval]] makes the same count). The two words name one phenomenon, and the assumption fails for them even inside the class. Manning, Raghavan and Schütze (2008, §11.3, p. 222) call the assumption "far from correct" while noting that it "nevertheless often gives satisfactory results in practice"; on query 185, the model read as a classifier (below) shows what the failure costs: probabilities too high, though the two patterns it compares stay in the right order.

**Neutral non-query terms.** A third assumption is easy to overlook: a term that does not appear in the query is equally likely to occur in relevant and in nonrelevant documents, so it cannot affect the ranking (Manning, Raghavan and Schütze, 2008, §11.3.1, p. 225).

### What the model can see on query 185

The binary assumption has a concrete consequence, visible before any algebra. Query 185 has four terms after stop-word removal and stemming: *experiment*, *studi*, *panel* and *flutter*. Under the third assumption, only these four matter.

**Example (fifteen groups of abstracts).** However its weights turn out, the BIM can give the 1,400 Cranfield abstracts at most 16 different scores for query 185. It sees each abstract as one of $2^4 = 16$ presence-absence patterns of the four terms, and every abstract with the same pattern receives the same score. The abstracts fall into 15 of the 16 patterns (one, *studi* and *flutter* without the other two, is empty), and 858 of them contain none of the four terms. Whatever weights the model assigns, all it can do is put these 15 groups in some order. The rest of the derivation decides which order, and no choice of weights can split a group.

## Deriving the ranking function

The derivation transforms the probability of relevance until it becomes a sum over the query terms a document contains. Each step either applies a rule of probability or discards a factor that is the same for every document and so cannot change the ranking. It follows Manning, Raghavan and Schütze (2008, §11.3.1, pp. 224–225); Robertson and Zaragoza (2009, §2.4, pp. 338–342) give the same steps in another notation.

Five assumptions are used, each at the step that needs it: the binary representation (steps 1 and 4), conditional independence of terms given relevance (step 3), the neutrality of terms outside the query (step 5), and, from the Probability Ranking Principle itself, that ranking by probability of relevance is the goal and that a document's relevance does not depend on the other documents retrieved (step 1). Manning, Raghavan and Schütze (2008, §11.3, p. 223) note that the last of these is incorrect, and "especially harmful in practice" when it lets a system return duplicate or near-duplicate documents; [[result-diversification|Result Diversification]] drops it and chooses each result in view of those already chosen.

**Step 1. Bayes' rule.** By the binary assumption the document enters only as its vector $\vec{x}$, so the quantity the principle says to rank by is $P(R = 1 \mid \vec{x}, \vec{q})$. The principle's own assumptions allow each document to be scored alone. Bayes' rule turns the quantity around, so that it is expressed through how documents look in each relevance class:

$$P(R = 1 \mid \vec{x}, \vec{q}) = \frac{P(\vec{x} \mid R = 1, \vec{q}) \, P(R = 1 \mid \vec{q})}{P(\vec{x} \mid \vec{q})}.$$

**Step 2. Rank by odds.** The denominator $P(\vec{x} \mid \vec{q})$, the probability of seeing exactly this document vector, is hard to estimate. It disappears if we rank by the **odds** of relevance instead. The odds $O = P/(1 - P)$ increase whenever the probability $P$ does, so they give the same ordering; this step needs no assumption. Writing Bayes' rule for $R = 0$ as well and dividing, the denominators cancel:

$$O(R \mid \vec{x}, \vec{q}) = \frac{P(R = 1 \mid \vec{x}, \vec{q})}{P(R = 0 \mid \vec{x}, \vec{q})} = \underbrace{\frac{P(R = 1 \mid \vec{q})}{P(R = 0 \mid \vec{q})}}_{O(R \mid \vec{q})} \cdot \frac{P(\vec{x} \mid R = 1, \vec{q})}{P(\vec{x} \mid R = 0, \vec{q})}.$$

The prior odds $O(R \mid \vec{q})$ are the same for every document, so they do not affect the ranking.

**Step 3. Independence.** The remaining ratio compares the probability of a whole vector in the two classes, which would need an estimate for each of $2^M$ vectors. Conditional independence factors it into one ratio per term:

$$O(R \mid \vec{x}, \vec{q}) = O(R \mid \vec{q}) \cdot \prod_{t=1}^{M} \frac{P(x_t \mid R = 1, \vec{q})}{P(x_t \mid R = 0, \vec{q})}.$$

**Step 4. Two probabilities per term.** By the binary assumption each $x_t$ is 0 or 1, so each term needs only two numbers:

- $p_t = P(x_t = 1 \mid R = 1, \vec{q})$, the probability that term $t$ appears in a **relevant** document;
- $u_t = P(x_t = 1 \mid R = 0, \vec{q})$, the probability that it appears in a **nonrelevant** document.

A present term contributes the ratio $p_t / u_t$, and an absent term contributes $(1 - p_t)/(1 - u_t)$.

**Step 5. Drop the terms not in the query.** Here the third assumption enters. With $p_t = u_t$ for every term not in the query ($q_t = 0$), such a term contributes $p_t/u_t = 1$ when present and $(1 - p_t)/(1 - u_t) = 1$ when absent. The query terms are split by whether the document contains them:

$$O(R \mid \vec{x}, \vec{q}) = O(R \mid \vec{q}) \cdot \prod_{t:\, x_t = q_t = 1} \frac{p_t}{u_t} \cdot \prod_{t:\, x_t = 0,\, q_t = 1} \frac{1 - p_t}{1 - u_t}.$$

**Step 6. Move the absent terms into a constant.** The second product runs over the query terms the document *lacks*, which depends on what is missing. Multiply and divide by $\frac{1 - p_t}{1 - u_t}$ for each query term the document *does* contain. The multiplied copies complete the second product, so that it runs over all query terms, and the divided copies join the first:

$$O(R \mid \vec{x}, \vec{q}) = O(R \mid \vec{q}) \cdot \prod_{t:\, x_t = q_t = 1} \frac{p_t (1 - u_t)}{u_t (1 - p_t)} \cdot \prod_{t:\, q_t = 1} \frac{1 - p_t}{1 - u_t}.$$

The last product depends only on the query, so it is the same for every document and can be dropped along with the prior odds. The absent terms have not been ignored: their evidence has been folded into the weights of the present ones. Each present term's factor now records both "present rather than absent in a relevant document" and "present rather than absent in a nonrelevant one".

**Step 7. Take logarithms.** The logarithm preserves order and turns the product into a sum, the **retrieval status value** (RSV) of document $d$:

$$\mathrm{RSV}_d = \sum_{t:\, x_t = q_t = 1} c_t, \qquad c_t = \log \frac{p_t (1 - u_t)}{u_t (1 - p_t)} = \log \frac{p_t}{1 - p_t} + \log \frac{1 - u_t}{u_t}.$$

In words: each matching query term adds a fixed weight $c_t$, and the weight is a **log odds ratio**, the log odds of the term appearing in a relevant document minus the log odds of its appearing in a nonrelevant one. The weight is zero when the two odds are equal and positive when the term is more likely in relevant documents (Manning, Raghavan and Schütze, 2008, §11.3.1, p. 225); it is negative when the term is more likely in nonrelevant ones. Because the score is a sum over the terms a document contains, it can be accumulated from the postings lists of [[inverted-index|The Inverted Index]], visiting only documents that contain at least one query term (same page).

The RSV is not a probability, and nothing in steps 2, 6 and 7 tried to keep it one. Three things were dropped or transformed: the prior odds, the product over all query terms, and the scale, through the logarithm. Each is harmless for ranking and lost for calibration.

### The same model as a classifier

Until it dropped constants, the derivation never used the fact that the task is ranking. Keep the constants, and the BIM is a two-class classifier, with classes "relevant" and "nonrelevant": the Bernoulli form of Naive Bayes, which Manning, Raghavan and Schütze (2008, §11.3, p. 223, and §13.3, p. 263) describe as the same model, and which [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] treats in full. That classifier scores a class by its prior times one factor per vocabulary term, $P(x_t = 1 \mid c)$ if the term is present and $1 - P(x_t = 1 \mid c)$ if it is absent, under the same conditional independence. With two classes it decides by the sign of the log odds, and steps 2 to 6 computed exactly those log odds:

$$\log O(R \mid \vec{x}, \vec{q}) = \underbrace{\log O(R \mid \vec{q}) + \sum_{t:\, q_t = 1} \log \frac{1 - p_t}{1 - u_t}}_{\text{the same for every document}} \; + \; \mathrm{RSV}_d.$$

So the retrieval status value is the Bernoulli Naive Bayes decision function with its constant removed. A classifier compares the log odds with zero, so it needs the constant; a ranker compares documents with each other, so it does not. The parameters also come from different places. A classifier estimates them from labeled training documents for a fixed set of classes. In retrieval the classes are new for every query, and usually no document is labeled, which is why the estimation of $p_t$ and $u_t$ is the subject of the next section.

**Example (the classifier on query 185).** With the judged estimates of the next section, the script checks the identity for all 16 presence patterns. The prior log odds are $\log(9/1391) = -5.041$ and the constant is $-11.594$. An abstract with all four terms has log odds $-11.594 + 14.676 = 3.082$, a probability of 0.956, and both abstracts with that pattern are relevant. An abstract with only *panel* and *flutter* has probability 0.778 under the model, while 4 of the 12 abstracts with that pattern are relevant. The order of these two patterns is right and the probability is too high, which is consistent with a model that counts two associated terms as independent evidence. Manning, Raghavan and Schütze (2008, §13.4, p. 269) describe the same pattern for Naive Bayes in general: "NB classifiers estimate badly, but often classify well". A ranking needs only the order of the scores.

## Estimating the term weights

The derivation reduced everything to two numbers per query term, $p_t$ and $u_t$. They can be estimated from relevance judgments when some exist, or guessed from the collection when none do.

### With relevance judgments: the Robertson–Spärck Jones weight

Suppose that for a query we know which documents are relevant. For each query term, a contingency table summarizes the collection (Manning, Raghavan and Schütze, 2008, §11.3.2, p. 226):

| | Relevant | Nonrelevant | Total |
|---|---|---|---|
| Term present ($x_t = 1$) | $s$ | $\mathrm{df}_t - s$ | $\mathrm{df}_t$ |
| Term absent ($x_t = 0$) | $S - s$ | $(N - \mathrm{df}_t) - (S - s)$ | $N - \mathrm{df}_t$ |
| Total | $S$ | $N - S$ | $N$ |

Here $N$ is the collection size, $S$ the number of relevant documents, $\mathrm{df}_t$ the number of documents containing $t$, and $s$ the number of relevant documents containing $t$. The maximum likelihood estimates are $p_t = s/S$ and $u_t = (\mathrm{df}_t - s)/(N - S)$. They break down whenever a cell is zero: a term in every relevant document makes $1 - p_t = 0$, and the weight infinite. The standard repair adds $\tfrac{1}{2}$ to each of the four inner cells, which gives the **Robertson–Spärck Jones weight** (same page, equation 11.21; Robertson and Zaragoza, 2009, §3.1, p. 348, who note that there are also theoretical reasons for the pseudo-count of 0.5):

$$c_t = \log \frac{(s + \tfrac12) \,/\, (S - s + \tfrac12)}{(\mathrm{df}_t - s + \tfrac12) \,/\, (N - \mathrm{df}_t - S + s + \tfrac12)}.$$

It is still the log odds ratio of step 7, with $p_t$ and $u_t$ now smoothed estimates. Adding $\tfrac12$ to each inner cell raises each column total by 1, so the estimates are

$$p_t = \frac{s + \tfrac12}{S + 1}, \qquad u_t = \frac{\mathrm{df}_t - s + \tfrac12}{N - S + 1}.$$

Substituting them shows that the column totals cancel. For the relevant column, $1 - p_t = \frac{S - s + \frac12}{S + 1}$, so

$$\frac{p_t}{1 - p_t} = \frac{s + \tfrac12}{S - s + \tfrac12}.$$

For the nonrelevant column, $1 - u_t = \frac{(N - S + 1) - (\mathrm{df}_t - s + \frac12)}{N - S + 1} = \frac{N - \mathrm{df}_t - S + s + \frac12}{N - S + 1}$, so

$$\frac{u_t}{1 - u_t} = \frac{\mathrm{df}_t - s + \tfrac12}{N - \mathrm{df}_t - S + s + \tfrac12}.$$

The weight $c_t = \log \frac{p_t}{1 - p_t} - \log \frac{u_t}{1 - u_t}$ is the logarithm of the first ratio over the second, which is the formula above. Each estimate is the add-a-half estimate of [[probability-for-information-retrieval|Probability for Information Retrieval]], the posterior mean under a Beta prior with both parameters $\tfrac12$. The pseudo-counts keep every cell positive, so the weight is finite for any counts.

**Example (a hypothetical warm-up).** A collection has $N = 1000$ documents, and for the query *tropical fish* we know that $S = 10$ are relevant. The $p_t$ and $u_t$ columns are the unsmoothed estimates; the weights use the smoothed formula, with natural logarithms, and the column "without" uses no judgments (the form derived further below):

| Term | $\mathrm{df}_t$ | $s$ | $p_t$ | $u_t$ | $c_t$ with judgments | $c_t$ without |
|---|---|---|---|---|---|---|
| tropical | 50 | 8 | 0.80 | 0.042 | 4.33 | 2.94 |
| fish | 200 | 9 | 0.90 | 0.193 | 3.27 | 1.38 |

Without relevance information, *fish* looks like a weak term because it appears in a fifth of the collection. The judgments show that it appears in nine of the ten relevant documents, and its weight more than doubles. This is the evidence [[relevance-feedback|Relevance Feedback]] supplies.

### The weights on Cranfield query 185

Query 185 has $S = 9$ relevant abstracts among $N = 1400$. The four contingency tables, one row per term, with the four inner cells in the order of the table above:

| Term | $\mathrm{df}_t$ | Relevant, present ($s$) | Nonrelevant, present | Relevant, absent | Nonrelevant, absent |
|---|---|---|---|---|---|
| experiment | 339 | 5 | 334 | 4 | 1,057 |
| studi | 240 | 2 | 238 | 7 | 1,153 |
| panel | 45 | 9 | 36 | 0 | 1,355 |
| flutter | 56 | 9 | 47 | 0 | 1,344 |

Every relevant abstract contains both *panel* and *flutter*, so for those two terms the maximum likelihood estimate is $p_t = 9/9 = 1$ and the unsmoothed weight is infinite. Smoothing gives $p_t = 9.5/10 = 0.95$. The smoothed estimates and the two halves of each weight, rounded to three decimals:

| Term | $p_t$ | $u_t$ | $\log \frac{p_t}{1 - p_t}$ | $\log \frac{1 - u_t}{u_t}$ | $c_t$ with judgments | $c_t$ without |
|---|---|---|---|---|---|---|
| experiment | 0.550 | 0.240 | 0.201 | 1.151 | 1.352 | 1.140 |
| studi | 0.250 | 0.171 | −1.099 | 1.576 | 0.478 | 1.574 |
| panel | 0.950 | 0.026 | 2.944 | 3.615 | 6.559 | 3.394 |
| flutter | 0.950 | 0.034 | 2.944 | 3.343 | 6.287 | 3.170 |

The judgments act almost entirely through the first half of each weight. The second half, $\log \frac{1 - u_t}{u_t}$, changes by at most 0.22 (for *panel*) when judgments are added, because removing 9 relevant abstracts from 1,400 hardly alters the nonrelevant statistics. The first half is 0 without judgments. With them it contributes 2.94 to *panel* and *flutter*, since the judgments show both are nearly necessary, and each of their weights rises by 3.1 to 3.2 in all. *Studi* loses 1.1: it appears in only 2 of the 9 relevant abstracts, a lower rate than the no-judgment guess of one half, so its log odds in relevant documents turn negative.

{{figure: weights-query-185.svg | The four term weights for Cranfield query 185, without relevance judgments (circles) and with the nine judged relevant abstracts (squares). Panel and flutter nearly double, studi falls from 1.57 to 0.48 because only two of the nine relevant abstracts contain it, and experiment barely moves.}}

Now the 15 groups of abstracts can be ordered. The table lists each presence pattern in the order the no-judgment weights rank it, with the number of abstracts that have the pattern and how many of them are relevant:

| Query terms present | Abstracts | Relevant | RSV without judgments | RSV with judgments |
|---|---|---|---|---|
| experiment, studi, panel, flutter | 2 | 2 | 9.28 | 14.68 |
| studi, panel, flutter | 2 | 0 | 8.14 | 13.32 |
| experiment, panel, flutter | 4 | 3 | 7.70 | 14.20 |
| panel, flutter | 12 | 4 | 6.56 | 12.85 |
| experiment, studi, panel | 3 | 0 | 6.11 | 8.39 |
| experiment, studi, flutter | 4 | 0 | 5.88 | 8.12 |
| studi, panel | 4 | 0 | 4.97 | 7.04 |
| experiment, panel | 6 | 0 | 4.53 | 7.91 |
| experiment, flutter | 12 | 0 | 4.31 | 7.64 |
| panel | 12 | 0 | 3.39 | 6.56 |
| flutter | 20 | 0 | 3.17 | 6.29 |
| experiment, studi | 72 | 0 | 2.71 | 1.83 |
| studi | 153 | 0 | 1.57 | 0.48 |
| experiment | 236 | 0 | 1.14 | 1.35 |
| none | 858 | 0 | 0.00 | 0.00 |

Three things show in the table that the formulas alone do not.

- **The two rare terms decide which abstracts reach the top.** All nine relevant abstracts are among the twenty that contain both *panel* and *flutter*, the top four groups. Even without judgments the model puts them in its top 20 of 542 candidates, because the weights of the two rare terms outweigh those of the two common ones.
- **The common terms decide the order within the top 20.** Without judgments, *studi* outweighs *experiment* (1.57 against 1.14) because it is rarer, so the two "studies on panel flutter" abstracts, neither relevant, rank above the four "experiment panel flutter" abstracts, three of them relevant. The judgments reverse those two weights (0.48 against 1.35) and swap the two groups.
- **Ties are large.** The fourth group holds 12 abstracts with identical scores, four of them relevant, under either set of weights. The BIM cannot separate an abstract that mentions flutter once in passing from one devoted to it.

Breaking ties by document number, the relevant abstracts land at ranks 1, 2, 6, 7, 8, 10, 11, 16 and 18 without judgments, an [[mean-average-precision|average precision]] of 0.659. With judgments they land at 1, 2, 4, 5, 6, 10, 11, 16 and 18, an average precision of 0.736. The judgments improved the score by reordering groups, and left the twelve-way tie where it was. Term frequency is the information that would break the ties, and [[okapi-bm25|Okapi BM25]] adds it: on the same query, with Lucene's IDF, $k_1 = 1.2$ and $b = 0.75$, BM25 reaches 0.784.

Using a query's own judgments to score that same query, as here, shows what the weights mean, but it overstates what feedback achieves, since the judged documents are counted in the evaluation. The fair version, which evaluates only on documents the searcher has not judged, is in [[relevance-feedback|Relevance Feedback]].

### Without relevance judgments: how IDF emerges

At query time there are usually no judgments at all. Two approximations give a usable model.

- **Nonrelevant documents look like the collection.** Relevant documents are a very small fraction of most collections, so it is plausible to estimate the nonrelevant statistics from the whole collection: $u_t \approx \mathrm{df}_t / N$ (Manning, Raghavan and Schütze, 2008, §11.3.3, p. 227). Query 185 shows how close this is: the judged $u_t$ for *panel* is 0.026, and $\mathrm{df}_t / N = 45/1400 = 0.032$.
- **A constant for relevant documents.** With no evidence about relevant documents, Croft and Harper (1979) proposed using a constant; Manning, Raghavan and Schütze take $p_t$ to be the same for every query term, with $p_t = 0.5$ as their example, which makes $\log \frac{p_t}{1 - p_t} = 0$ (same page). Robertson and Zaragoza (2009, §3.1, p. 349) note that other values can be used.

The weight then reduces to

$$c_t = \log \frac{1 - u_t}{u_t} = \log \frac{N - \mathrm{df}_t}{\mathrm{df}_t} \approx \log \frac{N}{\mathrm{df}_t},$$

which is **inverse document frequency** (same page, equation 11.22). The last step is an approximation, and its error can be stated exactly: $\log \frac{N - \mathrm{df}_t}{\mathrm{df}_t} = \log \frac{N}{\mathrm{df}_t} + \log\bigl(1 - \frac{\mathrm{df}_t}{N}\bigr)$. The second term is close to $-\mathrm{df}_t / N$ when $\mathrm{df}_t$ is a small fraction of $N$, so the approximation holds for rare terms and fails for common ones. For *panel*, in 45 of 1,400 abstracts, the two forms are 3.405 and 3.438, a gap of 0.033. For *experiment*, in 339, they are 1.141 and 1.418, a gap of 0.277. So the heuristic weight of [[tf-idf|TF-IDF Weighting]] falls out of the probabilistic derivation as the special case of knowing nothing about relevance; that page weighs this argument for IDF against the others.

The column "without" in the tables above uses the smoothed form, which is the Robertson–Spärck Jones weight with $S = s = 0$, $\log \frac{N - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}$ (Manning, Raghavan and Schütze, 2008, §11.4.3, equation 11.31, p. 232). Setting $S = s = 0$ is equivalent to setting $p_t = 0.5$ (Robertson and Zaragoza, 2009, §3.1, p. 349), since $(0 + \tfrac12)/(0 + 1) = \tfrac12$.

{{figure: idf-forms.svg | Three forms of the no-judgment term weight against the fraction of the 1,400 Cranfield abstracts that contain the term. For rare terms, at the left, where query 185's four terms sit (dots), they agree. As terms become common they part: log N/df falls to zero at df = N, while the RSJ form crosses zero at df = N/2 and becomes negative. Lucene's form adds 1 inside the logarithm and stays positive, almost exactly on top of log N/df.}}

**Example (a term in half the collection).** With no judgments, a term that appears in exactly half the collection gets a weight of zero, since $N - \mathrm{df}_t = \mathrm{df}_t$ makes the fraction 1; the smoothed form gives the same. The model assumes the term is in half the relevant documents, and it is in half of all documents, so its presence says nothing either way.

**Negative weights for common terms.** The exact form $\log \frac{N - \mathrm{df}_t}{\mathrm{df}_t}$ has a property the approximation hides: it is negative for any term in more than half the collection. Under the model, a document containing such a term is less likely to be relevant, and the cause is the fixed $p_t = 0.5$: a term in 70 percent of all documents but assumed to be in only 50 percent of the relevant ones is evidence against relevance. Manning, Raghavan and Schütze (2008, §11.4.3, p. 233) say that the variant "behaves slightly strangely", and note that with a stop list it normally does not arise, and that each term's contribution can be given a floor of 0. [[okapi-bm25|Okapi BM25]] as implemented in Lucene adds 1 inside the logarithm instead, which keeps the weight positive.

**The weak point: the constant $p_t$.** The guess $p_t = 0.5$ is the weak point of the no-judgment model, and query 185 shows it both ways: it underrates *panel* and *flutter*, which the judged relevant abstracts always contain, and it overrates *studi*. Manning, Raghavan and Schütze (2008, §11.3.3, p. 227) report that Greiff (1998) argues the constant estimate is theoretically problematic and not observed empirically, and shows $p_t$ rising with $\mathrm{df}_t$; on his data analysis they call $p_t = \tfrac13 + \tfrac23\, \mathrm{df}_t / N$ "a plausible proposal".

**Example (Greiff's estimate on query 185).** The proposal lowers all four weights and leaves the ranking of query 185 unchanged. It gives $p_t$ = 0.495, 0.448, 0.355 and 0.360 for *experiment*, *studi*, *panel* and *flutter*, so every term's first half $\log \frac{p_t}{1 - p_t}$ is now negative: −0.021, −0.210, −0.598 and −0.575. The weights become 1.119, 1.364, 2.796 and 2.594. *Studi* still outweighs *experiment*, the 15 patterns keep their order, and the relevant abstracts stay at ranks 1, 2, 6, 7, 8, 10, 11, 16 and 18, an average precision of 0.659. For this query the estimate moves $p_t$ the wrong way for the two terms that matter, since their judged value is 0.95. That is one query, not an evaluation of the proposal.

### Between full judgments and none: feedback

Between full judgments and none, the model can re-estimate its weights from partial evidence. Manning, Raghavan and Schütze (2008, §11.3.4, pp. 228–229) describe the loop: start from the no-judgment estimates, retrieve, obtain judgments on some documents, re-estimate $p_t$ and $u_t$ from them, and repeat. With a searcher's judgments this is [[relevance-feedback|Relevance Feedback]]: on the Cranfield collection, when the top 10 of each of the 225 queries were judged and only the remaining documents were scored, one round of reweighting with the Robertson–Spärck Jones weight raised the BIM's mean average precision on the unjudged documents from 0.095 to 0.140. Assuming instead that the top-ranked documents are relevant gives [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]], which needs no searcher.

## What binary evidence cannot see

The BIM's limits follow from its representation, and query 185 shows the first of them from the inside: twelve abstracts tied at one score, four of them relevant.

- **Term frequency.** An abstract that mentions *flutter* forty times scores the same as one that mentions it once in passing, because the model's documents are sets.
- **Document length.** A long document has more chances to contain any given term, and the model does nothing to correct for that. Manning, Raghavan and Schütze (2008, §11.4.3, p. 232) note that the BIM "was originally designed for short catalog records and abstracts of fairly consistent length" and works reasonably there (the Cranfield collection, on this page's reading, is one such).
- **Term dependence.** The model cannot tell an abstract in which *panel* and *flutter* stand together from one in which they are far apart, and it counts their joint occurrence as two independent pieces of evidence. [[term-dependence-models|Term Dependence Models]] relax the assumption.

The first two limits were measured at scale when the model met full-text collections. Robertson and Walker (1994, Table 1) searched TREC disks 1 and 2, about 743,000 documents, with topics 101 to 150, and evaluated the top 1,000 documents per topic. With queries built from the title and concepts fields and no relevance information, the binary weights (their function BM1) reached an average precision of 0.199. Adding term frequency without a length correction (BM15) gave 0.214, and term frequency normalized by document length (BM11) gave 0.300. With longer queries that also used the narrative and description fields, the three reached 0.085, 0.074 and 0.263. The authors attribute BM11's advantage over BM15 to "the very large variation in document length in the test collection" (section "Applicability to Other Types of Database"). On Cranfield, with the shared pipeline of [[comparing-ranking-models|Comparing Ranking Models]], the BIM without relevance information reaches a mean average precision of 0.220 over 225 queries, against 0.294 for TF-IDF with lnc.ltc cosine weighting and 0.307 for BM25 at $k_1 = 1.2$, $b = 0.75$. Adding term frequency and length to the probabilistic weight, while keeping the weight, produced [[okapi-bm25|Okapi BM25]].

## Three misreadings of the model

**Example (misreading: "the BIM is TF-IDF with binary term frequency").** The two share an IDF-like weight only when there are no judgments. The BIM's weight is a log odds ratio that changes with relevance information by a stated rule: on query 185 the judgments move *panel* from 3.394 to 6.559 and *studi* from 1.574 to 0.478, while an IDF weight would stay where it was. Even with no judgments the weights differ for common terms, where the BIM's turns negative and IDF does not.

**Example (misreading: "absent query terms are ignored").** Their evidence is folded into the weights of the present terms in step 6 of the derivation. On query 185 without judgments, an abstract lacking *panel* forgoes the 3.394 that *panel* would have added. That is the same as being penalized for the absence relative to an abstract that has it, by exactly the amount the absence lowers the log odds.

**Example (misreading: "the RSV is the log odds of relevance").** It is the log odds less two dropped constants, the prior odds and the product over all query terms. On query 185 with judgments, the abstracts containing all four terms have an RSV of 14.676 and log odds of 3.082; the difference is the constant $-11.594$, which depends on the query. Scores can be compared across documents for one query, not across queries.

## Terms used on this page

- **Binary Independence Model** (BIM): the retrieval model that represents documents as sets of terms and assumes terms independent given relevance.
- **Presence pattern**: which of the query terms a document contains; documents with the same pattern receive the same BIM score.
- **Conditional independence given relevance**: independence of terms within the relevant documents and, separately, within the nonrelevant ones.
- $p_t$ and $u_t$: the probabilities that term $t$ appears in a relevant and in a nonrelevant document.
- **Odds** of an event with probability $P$: $P/(1 - P)$; **prior odds** $O(R \mid \vec{q})$: the odds of relevance before a document is seen.
- **Log odds ratio**: the log odds of an event in one class minus its log odds in another.
- **Term weight** $c_t$: the log odds ratio of term $t$ between relevant and nonrelevant documents.
- **Retrieval status value** (RSV): the sum of $c_t$ over the query terms a document contains.
- **Robertson–Spärck Jones weight**: $c_t$ estimated from a contingency table of judged counts with $\tfrac12$ added to each inner cell.
- **Inverse document frequency** (IDF): $\log(N/\mathrm{df}_t)$, which the no-judgment weight approximates for rare terms.

## Worked problems

The first two problems are adapted from Manning, Raghavan and Schütze (2008), Exercises 11.1 and 11.2 (p. 230), and posed on query 185. The third and fourth are the site's own. The script computes every number in them.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 11.1).** Derive the unsmoothed weight

$$c_t = \log \frac{s / (S - s)}{(\mathrm{df}_t - s) / \bigl((N - \mathrm{df}_t) - (S - s)\bigr)}$$

from the log odds ratio $c_t = \log \frac{p_t (1 - u_t)}{u_t (1 - p_t)}$ and the contingency table, and evaluate it for the four terms of query 185.

Read the two estimates off the table's columns. In the relevant column, $s$ of $S$ documents contain the term, so $p_t = s/S$ and $1 - p_t = (S - s)/S$. In the nonrelevant column, $\mathrm{df}_t - s$ of $N - S$ documents contain it, so $u_t = (\mathrm{df}_t - s)/(N - S)$ and $1 - u_t = \bigl((N - \mathrm{df}_t) - (S - s)\bigr)/(N - S)$, the bottom cell of that column over its total. In each odds the column total cancels:

$$\frac{p_t}{1 - p_t} = \frac{s}{S - s}, \qquad \frac{u_t}{1 - u_t} = \frac{\mathrm{df}_t - s}{(N - \mathrm{df}_t) - (S - s)}.$$

The weight is the logarithm of the first over the second, which is the formula. Each odds is the top cell of a column over its bottom cell, so the weight is the log of the table's cross-product ratio. For *experiment* the cells are 5, 334, 4 and 1,057, and the unsmoothed weight is $\log \frac{5/4}{334/1057} = 1.375$; for *studi* it is $\log \frac{2/7}{238/1153} = 0.325$. For *panel* and *flutter* the cell $S - s$ is 0 and the formula divides by zero, which is the reason for the smoothed form. The smoothed weights of the first two terms, 1.352 and 0.478, are close to the unsmoothed ones because none of their cells is small.

**Problem 2 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 11.2).** State the differences between standard vector space TF-IDF weighting and the BIM when no relevance information is available.

Both score a document by a sum over the query terms it contains, and both give rarer terms more weight. They differ in four ways.

- **Term frequency.** The BIM uses only presence. TF-IDF multiplies the term's weight by a function of its count in the document, such as $1 + \log \mathit{tf}$ ([[tf-idf|TF-IDF Weighting]]). On query 185 the BIM therefore has 15 distinct scores for 542 matching abstracts, with 12 abstracts tied across ranks 9 to 20, where a count-based score can separate them.
- **Document length.** The BIM has no length normalization. The vector space score divides by the document vector's length ([[cosine-similarity|Cosine Similarity]]).
- **The form of the rarity weight.** The BIM's weight is $\log \frac{N - \mathrm{df}_t}{\mathrm{df}_t}$, or its smoothed form, which is zero at $\mathrm{df}_t = N/2$ and negative above it. TF-IDF uses $\log \frac{N}{\mathrm{df}_t}$, which is never negative. The two agree for rare terms, as the figure of the three no-judgment forms shows.
- **Where the weight comes from.** The BIM's weight is derived: it is the log odds ratio under $p_t = 0.5$ and $u_t = \mathrm{df}_t / N$, and relevance information changes it by a stated rule. The TF-IDF weight has no such rule. Query term frequency and query normalization likewise appear in the vector space score and not in the BIM, whose query is a set.

The consequence for effectiveness is measured in [[comparing-ranking-models|Comparing Ranking Models]]: on Cranfield, over 225 queries, the BIM without relevance information reaches a mean average precision of 0.220 and TF-IDF with lnc.ltc weighting 0.294.

**Problem 3 (a term the judgments turn against).** For query 185 ($N = 1400$, $S = 9$), find the Robertson–Spärck Jones weight of a hypothetical term that occurs in 100 abstracts, none of them relevant, and compare it with the weight the term would get without judgments.

Here $\mathrm{df}_t = 100$ and $s = 0$. The four smoothed cells are $s + \tfrac12 = 0.5$, $S - s + \tfrac12 = 9.5$, $\mathrm{df}_t - s + \tfrac12 = 100.5$ and $N - \mathrm{df}_t - S + s + \tfrac12 = 1291.5$. Then

$$c_t = \log \frac{0.5 / 9.5}{100.5 / 1291.5} = \log \frac{0.0526}{0.0778} = \log 0.676 = -0.391.$$

Without judgments ($S = s = 0$) the weight is $\log \frac{1300.5}{100.5} = 2.560$. The term looked like good evidence because it is fairly rare. The judgments show that no relevant abstract contains it, so its presence now counts against a document. The smoothing keeps the penalty finite: the unsmoothed estimate $p_t = 0$ would give $-\infty$ and put every abstract containing the term below every abstract without it.

**Problem 4 (scoring from an inverted index).** Rank a collection by the BIM with no relevance information, computing the weights in base-10 logarithms with $p_t = 0.5$ and the smoothed $u_t = (\mathrm{df}_t + 0.5)/(N + 1)$, and give the ranking of query 185.

*Approach.* With these estimates the weight is

$$c_t = \log_{10} \frac{1 - u_t}{u_t} = \log_{10} \frac{N - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}, \qquad \mathrm{RSV}_d = \sum_{t \in q \cap d} c_t.$$

The steps, in order: build an inverted index of the documents after tokenizing them and removing stop words; for each distinct query term found in the index, compute $c_t$ once from $N$ and $\mathrm{df}_t$; walk that term's postings list and add $c_t$ to an accumulator for each document on it; sort the accumulators by decreasing score. Only documents on at least one query term's postings list receive a score, so the work is proportional to the total length of those lists and not to the size of the collection. Because the score is a sum of fixed per-term weights, each term also has an upper bound on its contribution, and [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] uses such bounds to skip documents that cannot reach the current top $k$ without changing it.

*Why it works.* Each step of the derivation either applied a rule of probability or dropped a factor common to all documents, so the sum of $c_t$ over matching terms orders documents as the model's probability of relevance does. The base of the logarithm multiplies every score by the same positive constant and cannot change the order. A term count is never consulted, because the model's documents are sets.

*Result on query 185.* The base-10 weights are 0.495 for *experiment*, 0.684 for *studi*, 1.474 for *panel* and 1.377 for *flutter*, each the natural-log weight of the table above divided by $\ln 10 = 2.303$. An abstract with all four terms scores 4.03. The ranking is the one in the pattern table: 542 abstracts scored, the relevant ones at ranks 1, 2, 6, 7, 8, 10, 11, 16 and 18 with ties broken by document number, an average precision of 0.659. Over all 225 Cranfield queries the same function reaches a mean average precision of 0.220 ([[comparing-ranking-models|Comparing Ranking Models]]).

## Weights choose the order of term patterns; only richer evidence splits them

Two assumptions, a set-of-terms representation and independence given relevance, turn the probability of relevance into a sum of term weights, each a log odds ratio that folds in the evidence of absent terms. Constants, scale and calibration are dropped along the way, which costs nothing for ranking and means the score is not a probability. With judgments, the Robertson–Spärck Jones weight is computed from counts; without them, a constant guess for relevant documents and collection statistics for nonrelevant ones give an IDF that turns negative for common terms. Every estimate on this page, from the judged weights to Greiff's, did one thing on query 185: it chose an order for the 15 presence patterns. None could split a pattern, so twelve abstracts, four of them relevant, stayed tied at one score. In the BIM, estimation decides the order of what the representation distinguishes, and only a representation that sees more can separate documents it treats as identical.

Term frequency is the missing evidence, but it cannot enter simply as a count, which would reward repetition without limit. [[two-poisson-model|The 2-Poisson Model and Eliteness]] treats a term's count as evidence of whether a document is about the term, and finds that the evidence levels off after a few occurrences. [[okapi-bm25|Okapi BM25]] turns that shape into a saturating term frequency factor with length normalization around the same weight, and [[relevance-feedback|Relevance Feedback]] measures what the Robertson–Spärck Jones weight gains from a searcher's partial judgments.

## References

- Croft, W. B., and Harper, D. J. (1979). Using probabilistic models of document retrieval without relevance information. *Journal of Documentation*, 35(4), 285–295. Cited from Manning, Raghavan and Schütze (2008, §11.3.3) and Robertson and Zaragoza (2009, §3.1).
- Greiff, W. R. (1998). A theory of term weighting based on exploratory data analysis. In *Proceedings of SIGIR 1998*, 11–19. Cited from Manning, Raghavan and Schütze (2008, §11.3.3).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §§11.3–11.5 (pp. 222–235, Exercises 11.1 and 11.2), §13.3 (p. 263) and §13.4 (p. 269). Cambridge University Press. Online edition (2009); page, equation and exercise numbers follow it.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Robertson, S. E., and Spärck Jones, K. (1976). Relevance weighting of search terms. *Journal of the American Society for Information Science*, 27(3), 129–146. Cited from Manning, Raghavan and Schütze (2008, §11.5) and Robertson and Zaragoza (2009, §3.1).
- Robertson, S. E., and Walker, S. (1994). Some simple effective approximations to the 2-Poisson model for probabilistic weighted retrieval. In *Proceedings of SIGIR 1994*, 232–241. Authors' reprint, whose header gives pp. 345–354; the proceedings record gives 232–241. Locations are its table and section names.
