---
title: Binary Independence Model
summary: The classic probabilistic retrieval model. It represents documents as sets of terms, assumes terms are independent given relevance, and turns the Probability Ranking Principle into a sum of per-term weights.
tags: information retrieval, probabilistic models, ranking
topic: probabilistic-retrieval
---

The **Binary Independence Model** (BIM) is the classic probabilistic model of retrieval, developed by Stephen Robertson and Karen Spärck Jones (1976). It takes the [[probability-ranking-principle|Probability Ranking Principle]] literally: rank documents by $P(R = 1 \mid d, q)$. Two simplifying assumptions, given in its name, make that probability computable. The result is a ranking function that is a plain sum of term weights, and in the special case where nothing is known about relevance, those weights become [[tf-idf|inverse document frequency]]. That connection matters because it gives a probabilistic justification for a heuristic widely used in practice.

## Assumptions

**Binary.** A document is represented only by which vocabulary terms it contains. Over a vocabulary of $M$ terms, document $d$ becomes a vector $\vec{x} = (x_1, \dots, x_M)$ with $x_t = 1$ if term $t$ occurs in $d$ and $x_t = 0$ otherwise. How often a term occurs, where it occurs, and how long the document is are all discarded. The query is represented the same way, as a vector $\vec{q}$.

**Independence.** Given the relevance class, terms occur independently of one another:

$$P(\vec{x} \mid R, q) = \prod_{t=1}^{M} P(x_t \mid R, q).$$

This is the same conditional independence assumption that underlies [[naive-bayes|Naive Bayes]] classification, and it is false in the same way. "Hong" and "Kong" are not independent. Like Naive Bayes, the BIM often ranks well anyway, because a ranking needs only the *order* of the scores to be right, not the probabilities themselves.

A third assumption is easy to overlook: terms that do not appear in the query are distributed identically in relevant and nonrelevant documents, so they cannot affect the ranking.

## Deriving the ranking function

The derivation follows Manning, Raghavan, and Schütze (2008, §11.3.1). Start from the quantity the PRP says to rank by and apply Bayes' rule:

$$P(R = 1 \mid \vec{x}, \vec{q}) = \frac{P(\vec{x} \mid R = 1, \vec{q}) \, P(R = 1 \mid \vec{q})}{P(\vec{x} \mid \vec{q})}.$$

The denominator $P(\vec{x} \mid \vec{q})$ is hard to estimate. It disappears if we rank by the **odds** of relevance instead, which are monotonic in the probability and so give the same ordering:

$$O(R \mid \vec{x}, \vec{q}) = \frac{P(R = 1 \mid \vec{x}, \vec{q})}{P(R = 0 \mid \vec{x}, \vec{q})} = \underbrace{\frac{P(R = 1 \mid \vec{q})}{P(R = 0 \mid \vec{q})}}_{O(R \mid \vec{q})} \cdot \frac{P(\vec{x} \mid R = 1, \vec{q})}{P(\vec{x} \mid R = 0, \vec{q})}.$$

The prior odds $O(R \mid \vec{q})$ are the same for every document, so they do not affect the ranking. Applying the independence assumption to the remaining ratio:

$$O(R \mid \vec{x}, \vec{q}) = O(R \mid \vec{q}) \cdot \prod_{t=1}^{M} \frac{P(x_t \mid R = 1, \vec{q})}{P(x_t \mid R = 0, \vec{q})}.$$

Now name the two probabilities that matter for each term:

- $p_t = P(x_t = 1 \mid R = 1, \vec{q})$, the probability that term $t$ appears in a **relevant** document.
- $u_t = P(x_t = 1 \mid R = 0, \vec{q})$, the probability that it appears in a **nonrelevant** document.

Assuming $p_t = u_t$ for terms not in the query, those terms contribute a factor of 1 and drop out. For query terms, split the product by whether the term is present in the document:

$$O(R \mid \vec{x}, \vec{q}) = O(R \mid \vec{q}) \cdot \prod_{t:\, x_t = q_t = 1} \frac{p_t}{u_t} \cdot \prod_{t:\, x_t = 0,\, q_t = 1} \frac{1 - p_t}{1 - u_t}.$$

The second product runs over query terms the document *lacks*, which is awkward to compute because it depends on what is missing. Multiply and divide by $\frac{1 - p_t}{1 - u_t}$ for the query terms the document *does* contain, and the expression regroups into one product over matching terms and one over all query terms:

$$O(R \mid \vec{x}, \vec{q}) = O(R \mid \vec{q}) \cdot \prod_{t:\, x_t = q_t = 1} \frac{p_t (1 - u_t)}{u_t (1 - p_t)} \cdot \prod_{t:\, q_t = 1} \frac{1 - p_t}{1 - u_t}.$$

The last product depends only on the query, so it is constant across documents and can be dropped along with the prior odds. Taking the logarithm, which preserves order and turns products into sums, gives the **retrieval status value**:

$$\mathrm{RSV}_d = \sum_{t:\, x_t = q_t = 1} c_t, \qquad c_t = \log \frac{p_t (1 - u_t)}{u_t (1 - p_t)} = \log \frac{p_t}{1 - p_t} + \log \frac{1 - u_t}{u_t}.$$

Each matching query term adds a fixed weight $c_t$. The weight is a **log odds ratio**: the log odds of the term appearing in a relevant document, minus the log odds of it appearing in a nonrelevant one. A term that appears much more often in relevant documents gets a large positive weight, a term that appears equally often in both gets a weight near zero, and a term that is more common in nonrelevant documents gets a negative weight. Because the score is a sum over terms the document contains, it can be computed directly from the postings lists of an [[inverted-index|inverted index]], visiting only documents that contain at least one query term.

## Estimating the term weights

### With relevance judgments

Suppose that for a query we know which documents are relevant. For each query term, a contingency table summarizes the collection:

| | Relevant | Nonrelevant | Total |
|---|---|---|---|
| Term present ($x_t = 1$) | $s$ | $\mathrm{df}_t - s$ | $\mathrm{df}_t$ |
| Term absent ($x_t = 0$) | $S - s$ | $(N - \mathrm{df}_t) - (S - s)$ | $N - \mathrm{df}_t$ |
| Total | $S$ | $N - S$ | $N$ |

Here $N$ is the collection size, $S$ the number of relevant documents, $\mathrm{df}_t$ the number of documents containing $t$, and $s$ the number of relevant documents containing $t$. The maximum likelihood estimates are $p_t = s/S$ and $u_t = (\mathrm{df}_t - s)/(N - S)$. These break down whenever a cell is zero, for example a term that appears in every relevant document makes $1 - p_t = 0$. The standard fix adds $\tfrac{1}{2}$ to each cell, giving the **Robertson–Spärck Jones weight**:

$$c_t = \log \frac{(s + \tfrac12) \,/\, (S - s + \tfrac12)}{(\mathrm{df}_t - s + \tfrac12) \,/\, (N - \mathrm{df}_t - S + s + \tfrac12)}.$$

**Worked example.** A collection has $N = 1000$ documents, and for the query *tropical fish* we know $S = 10$ are relevant. Using natural logarithms:

| Term | $\mathrm{df}_t$ | $s$ | $p_t$ | $u_t$ | $c_t$ with judgments | $c_t$ without |
|---|---|---|---|---|---|---|
| tropical | 50 | 8 | 0.80 | 0.042 | 4.33 | 2.94 |
| fish | 200 | 9 | 0.90 | 0.193 | 3.28 | 1.39 |

Without relevance information, *fish* looks like a weak term because it appears in a fifth of the collection. The judgments show it appears in nine of the ten relevant documents, and its weight more than doubles. This is exactly the evidence [[relevance-feedback|relevance feedback]] supplies.

### Without relevance judgments

At query time there are usually no judgments at all. Two approximations recover a usable model.

- **Nonrelevant documents look like the collection.** Relevant documents are a tiny fraction of most collections, so the term statistics of nonrelevant documents are close to those of the collection as a whole: $u_t \approx \mathrm{df}_t / N$.
- **A neutral guess for $p_t$.** With no evidence about relevant documents, Croft and Harper (1979) assumed that $p_t$ is the same for every query term. The usual choice is $p_t = 0.5$, which makes $\log \frac{p_t}{1 - p_t} = 0$.

The weight then reduces to

$$c_t = \log \frac{1 - u_t}{u_t} = \log \frac{N - \mathrm{df}_t}{\mathrm{df}_t} \approx \log \frac{N}{\mathrm{df}_t},$$

which is **inverse document frequency**. The heuristic weight of [[tf-idf|TF-IDF]] falls out of a probabilistic derivation as the special case of knowing nothing about relevance. The column "without" in the table above uses this form.

The exact form $\log \frac{N - \mathrm{df}_t}{\mathrm{df}_t}$ has a property the approximation hides: it is negative for any term that appears in more than half the collection. Under the model, a document containing such a term is slightly *less* likely to be relevant. Implementations usually either remove those terms as stopwords or switch to a variant that is always positive, a choice that resurfaces in [[okapi-bm25|BM25]].

### Between the two

Between full judgments and none, the model can bootstrap its own evidence by assuming the top-ranked documents are relevant and re-estimating $p_t$ from them. That is [[pseudo-relevance-feedback|pseudo-relevance feedback]]. Using judgments from a real user is [[relevance-feedback|relevance feedback]], which on the Cranfield collection raised the BIM's effectiveness on the documents the user had not yet seen by nearly half.

## In practice

My implementation for CSC 790 ([HW04 on GitHub](https://github.com/mdb42/information-retrieval/tree/main/HW04)) uses the no-judgment form: $p_t = 0.5$ and a smoothed $u_t = (\mathrm{df}_t + 0.5)/(N + 1)$, which makes each term's weight $\log_{10} \frac{N - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}$. The program collects every document that appears in at least one query term's postings and computes a score for each. Three details are worth noting for anyone reusing the code:

- **Negative weights.** As described above, any term in more than half the collection gets a negative weight. A stop list removes most such terms, but not all.
- **Unused judgments.** The assignment supplied relevance labels for each query's documents. The program loads them only to print beside each result. Feeding them into the Robertson–Spärck Jones weight above would turn the same code into relevance feedback.
- **Comment labels.** The code's comments describe $p_t$ as the probability of the term "in the collection" and $u_t$ as the probability "in the document". In the model they are the probabilities of the term in relevant and nonrelevant documents, respectively.

The same model later served as the search engine in the [Goodreads project](https://github.com/mdb42/goodreads), where it answered single queries over an index of 1,260,776 book reviews and 540,135 distinct terms in about 1.8 seconds on one machine, in Python.

## Strengths and limitations

The BIM has a clear derivation in which every assumption is stated, and it shows that IDF has a probabilistic meaning. It can use relevance information when it has some and degrade gracefully when it has none.

Its weaknesses come straight from the binary representation. A document that mentions *fish* forty times scores the same as one that mentions it once in passing, and a long document has more chances to contain any given term, which the model does nothing to correct. In experiments on the TREC-2 ad hoc topics, binary weights reached an average precision of 0.199, against 0.300 once term frequency and document length were added (Robertson and Walker, 1994). The same happens on the Cranfield collection: without relevance information, the BIM reaches a mean average precision of 0.220, against 0.294 for TF-IDF and 0.307 for BM25 (see [[comparing-ranking-models|comparing ranking models]]). Fixing those two weaknesses within the probabilistic framework is what produced [[okapi-bm25|Okapi BM25]].

## References

- Croft, W. B., and Harper, D. J. (1979). Using probabilistic models of document retrieval without relevance information. *Journal of Documentation*, 35(4), 285–295.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 11.3–11.4. Cambridge University Press.
- Robertson, S. E., and Spärck Jones, K. (1976). Relevance weighting of search terms. *Journal of the American Society for Information Science*, 27(3), 129–146.
- Robertson, S. E., and Walker, S. (1994). Some simple effective approximations to the 2-Poisson model for probabilistic weighted retrieval. In *Proceedings of SIGIR 1994*, 232–241.
