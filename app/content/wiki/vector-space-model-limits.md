---
title: Strengths and Limits of the Vector Space Model
summary: What the vector space model does well, the assumptions behind it, and where they fail. Term independence and vocabulary mismatch, the lack of a theory of relevance, Rocchio relevance feedback with two worked examples, and the model's descendants in latent semantic indexing, BM25, and dense retrieval.
tags: information retrieval, vector space model, relevance feedback, Rocchio
topic: vector-space-model
---

The auto-insurance page $d_3$ of this topic's running example is exactly what a searcher typing `best car insurance` wants. It says *auto* three times and *insurance* twice. Yet under every weighting scheme in this topic, its three occurrences of *auto* earn it nothing, because the query says *car*. What does the vector space model assume that makes this happen, and what can be done about it?

The vector space model replaced the [[boolean-model|Boolean model]] as the default in research systems in the 1970s and became the foundation of ranked retrieval. Its central picture is of documents and queries as directions in a space of terms, compared by the angle between them. That picture is still how many people first think about search, and it returns, in a new form, in the dense embeddings of neural retrieval. It also rests on assumptions that are known to be false, and its failures are as instructive as its successes.

Here is the route. First we list what the model does well. Then we examine its two weak points: independent terms, and no theory of relevance. Next we repair a query with Rocchio relevance feedback. Finally we trace where the model's ideas went.

## Strengths

- **Ranking and partial matching.** Every document receives a graded score, so results can be ordered and documents that match part of a query are not lost. This removes the feast-or-famine problem of Boolean retrieval.
- **Term weighting.** The model provides a framework in which the importance of terms, through [[tf-idf|TF-IDF]] and its [[tf-idf-variants|variants]], can be expressed and tested. Weighting turned out to matter more than almost any other design choice.
- **Simplicity and speed.** Scores are sums of products over shared terms, computed directly from the [[inverted-index|inverted index]] as described in [[computing-vector-scores|computing vector scores]].
- **Symmetry.** The same measure compares queries with documents and documents with each other, supporting [[document-similarity|similar-document search]], [[text-clustering|clustering]], and classification.
- **Empirical strength.** Well-tuned vector space systems, such as SMART with pivoted normalization, were among the strongest performers in early TREC evaluations.

The same geometry causes the first weakness.

## The independence assumption

The model treats every term as a separate dimension, at right angles to every other. Geometrically, that says terms are unrelated: *car* is no closer to *automobile* than to *banana*. A query about cars has a cosine of zero with a document that only says *automobile*. This is the [[what-is-information-retrieval|vocabulary mismatch problem]] in geometric form, and the model can do nothing about it without help.

The running example has the problem built in. Its page $d_3$ is about auto insurance and says *auto* three times, but the query `best car insurance` asks for *car*, and the *auto* axis is at right angles to the *car* axis. Of $d_3$'s weight, only the parts on *best* and *insurance* count toward its cosine with the query, 0.516 under TF-IDF weighting (see [[cosine-similarity|cosine similarity]]). Its three occurrences of *auto* lengthen its vector and so, if anything, lower its score.

**Check your understanding.** Read the count matrix by rows instead of columns, so that each term is a vector over the four documents: *car* is $(1, 5, 0, 3)$ and *auto* is $(0, 1, 3, 0)$. Is the cosine of these two term vectors zero, as the model's axes assume?

It is 0.267, not 0, because the two words occur together in the car review. The model's own data contradicts its assumption. In a large collection, words with related meanings co-occur far more than unrelated ones, and that co-occurrence is exactly what the orthogonal axes ignore.

The opposite problem, polysemy, is equally invisible. *Jaguar* the animal and *Jaguar* the car share a dimension, so a query about one matches documents about the other.

Raghavan and Wong (1986) made a related criticism: treating terms as orthogonal basis vectors is inconsistent with the evident fact that terms are correlated.

## No theory of relevance

A more fundamental limitation concerns relevance itself. The vector space model says what to compute, a similarity, but not why similarity should predict relevance. As a result, there is no principled answer to questions such as these:

- How should term frequency be scaled?
- What should IDF be?
- How should long documents be treated?

Each was settled by trying alternatives on test collections, as the history of [[tf-idf-variants|weighting variants]] shows. [[probabilistic-retrieval|Probabilistic retrieval]] starts instead from the probability that a document is relevant. It derives a weighting closely resembling TF-IDF, along with explanations for its components. The two approaches converge in practice. The difference is whether the formula comes from a model of relevance or from experiment.

Neither weakness can be fixed by reweighting the same axes. But a query that points in the wrong direction can be moved.

## Improving the query: Rocchio relevance feedback

A query may point the wrong way because the searcher used different words from the relevant documents. **Relevance feedback** asks the searcher to mark some retrieved documents as relevant or not, and uses those judgments to revise the query. In the vector space model, the classic method is due to J. J. Rocchio (1971), who developed it in the SMART system.

Here is the idea in one sentence: move the query toward the average of the documents the searcher liked, and a little away from the average of those they rejected. The revised query is

$$\vec{q}_m = \alpha\, \vec{q}_0 + \beta\, \frac{1}{\lvert D_r \rvert} \sum_{\vec{d} \in D_r} \vec{d} \;-\; \gamma\, \frac{1}{\lvert D_{nr} \rvert} \sum_{\vec{d} \in D_{nr}} \vec{d},$$

where $\vec{q}_0$ is the original query, $D_r$ and $D_{nr}$ are the documents judged relevant and nonrelevant, and $\alpha$, $\beta$, $\gamma$ set how much each part counts. The query moves toward the **centroid**, the average vector, of the relevant documents and away from the centroid of the nonrelevant ones. Typical values are $\alpha = 1$, $\beta = 0.75$, and $\gamma = 0.15$, weighting positive evidence more than negative. Negative components of the result are set to zero (Manning, Raghavan, and Schütze, 2008, §9.1.1).

### A worked example

A searcher interested in the animal types `jaguar`. Over the terms (*jaguar*, *car*, *cat*, *speed*), the query is $\vec{q}_0 = (1, 0, 0, 0)$. The searcher marks two results relevant, $(1, 0, 1, 1)$ and $(1, 0, 1, 0)$, both about the cat, and one nonrelevant, $(1, 1, 0, 1)$, about the car. With $\alpha = 1$, $\beta = 0.75$, and $\gamma = 0.15$:

| Term | $\alpha \vec{q}_0$ | $\beta \times$ relevant centroid | $\gamma \times$ nonrelevant centroid | $\vec{q}_m$ |
|---|---|---|---|---|
| jaguar | 1 | 0.75 × 1 = 0.75 | 0.15 × 1 = 0.15 | 1.60 |
| car | 0 | 0 | 0.15 × 1 = 0.15 | −0.15 → 0 |
| cat | 0 | 0.75 × 1 = 0.75 | 0 | 0.75 |
| speed | 0 | 0.75 × 0.5 = 0.375 | 0.15 × 1 = 0.15 | 0.225 |

The revised query keeps *jaguar*, adds *cat* with a substantial weight, and gives *speed* a small one. It assigns *car* a negative weight that is clipped to zero. Documents about the animal that never use the word *jaguar* can now be retrieved through *cat*, which partly addresses vocabulary mismatch.

### Rocchio on the running example

Return to the query `best car insurance` and the four documents of the running example. Suppose the searcher sees the ranked list and marks the headline $d_1$ and the auto-insurance page $d_3$ relevant and the car review $d_2$ nonrelevant. Every vector is weighted by TF-IDF and normalized to unit length (the normalized table in [[cosine-similarity|cosine similarity]]), with the same $\alpha$, $\beta$ and $\gamma$.

**Check your understanding.** The original query has no weight on *auto*. Will the revised query gain one, and will its weight on *car* rise or fall?

It gains *auto*, from $d_3$, and *car* falls slightly, because the nonrelevant review is mostly *car*:

| Term | $\alpha \vec{q}_0$ | $\beta \times$ centroid of $d_1, d_3$ | $\gamma \times d_2$ | $\vec{q}_m$ |
|---|---|---|---|---|
| auto | 0 | 0.310 | 0.061 | 0.249 |
| best | 0.358 | 0.043 | 0.051 | 0.350 |
| car | 0.358 | 0.106 | 0.127 | 0.336 |
| insurance | 0.862 | 0.461 | 0 | 1.323 |
| loan | 0 | 0 | 0 | 0 |
| rate | 0 | 0.254 | 0 | 0.254 |

(Rounded to three decimals from unrounded values.) The revised query has learned *auto* from $d_3$, which is the vocabulary mismatch being repaired. It has strengthened *insurance*, which both relevant documents share. It has also picked up *rate*, which appears in the relevant headline only by accident of its wording. Feedback adds whatever the relevant documents contain, wanted or not.

{{figure: rocchio-plane.svg | The Rocchio update seen in the plane of two of the six terms, insurance and auto (the other four coordinates are not shown). The original query points along insurance. The relevant documents d1 and d3 (circles) have their centroid (plus sign) up and to the left, and the nonrelevant review d2 (cross) lies on the auto axis. Notice that the revised query is pulled toward the relevant centroid, gaining a component on auto that the original query lacked.}}

The cosines of the documents with the original and revised queries:

| Document | With $\vec{q}_0$ | With $\vec{q}_m$ |
|---|---|---|
| $d_1$ | 0.686 | 0.802 |
| $d_2$ | 0.425 | 0.348 |
| $d_3$ | 0.516 | 0.671 |
| $d_4$ | 0.086 | 0.117 |

Both relevant documents gain and the nonrelevant review loses, which is what the update was built to do. The car-loan page gains a little through *rate*. The ranking itself does not change here, since it was already right. But the gap between the relevant and nonrelevant documents has widened from 0.091 (0.516 against 0.425) to 0.323 (0.671 against 0.348). On a real collection that margin is what lets documents using *auto*, and never *car*, climb into the results.

### When feedback fails

Relevance feedback works well when the relevant documents resemble one another and differ from the nonrelevant ones. It fails, or goes unused, in three common situations:

- **Several kinds of relevant document.** Relevant documents fall into distinct groups.
- **Nothing relevant retrieved.** The initial query gives feedback nothing to learn from.
- **Unwilling searchers.** Searchers are often unwilling to make the judgments.

**Pseudo-relevance feedback** avoids the last problem by assuming the top few results are relevant. [[relevance-feedback|Relevance feedback]] and [[pseudo-relevance-feedback|pseudo-relevance feedback]] have their own articles, which extend this treatment to probabilistic models.

## Descendants

The model's ideas did not disappear when other models surpassed it. They were reworked.

**[[latent-semantic-indexing|Latent semantic indexing]]** (Deerwester et al., 1990) attacks the independence assumption directly. It factors the term-document matrix into a small number of latent dimensions, so that terms which occur in similar documents, such as *car* and *automobile*, are mapped close together. Queries and documents are compared by cosine in that reduced space. It is the first of the methods in [[topic-modeling|topic modeling]].

**BM25** keeps the vector space model's ingredients: a dampened term frequency, an IDF, and a tunable length normalization. But it motivates their form with a probabilistic model (see [[okapi-bm25|Okapi BM25]]). In many respects it is a pivoted, saturated TF-IDF with a theory behind it.

**Dense retrieval** returns to vectors and cosines, but with learned representations. A neural encoder maps queries and documents to vectors of several hundred to a few thousand dimensions in which related meanings lie close together. Retrieval is then nearest-neighbor search by dot product or cosine (see [[history-of-information-retrieval|the history]]). The geometry is the vector space model's. What changed is that the dimensions are learned from data rather than defined as words, which addresses the vocabulary mismatch that orthogonal term dimensions could not.

## What we have learned

The model's axes assume that terms are unrelated, which leaves the auto-insurance page unrewarded for *auto*. It has no theory of why similarity predicts relevance, so its weights were settled by experiment. Rocchio feedback moved the running example's query toward the liked documents and taught it *auto*. LSI, BM25 and dense retrieval each rework one of the model's ideas.

Throughout this topic, a scheme was judged by whether $d_1$ and $d_3$ came out on top of four documents. Real collections are too large for that. How do we measure whether one ranking is better than another? The next topic, [[retrieval-evaluation|retrieval evaluation]], answers that, beginning with [[test-collections|Test Collections and the Cranfield Paradigm]].

The running-example numbers are computed by `tools/experiments/vsm/running_example.py` in the site repository, and the figure by `tools/figures/vector-space-model-limits.py`.

## References

- Deerwester, S., Dumais, S. T., Furnas, G. W., Landauer, T. K., and Harshman, R. (1990). Indexing by latent semantic analysis. *Journal of the American Society for Information Science*, 41(6), 391–407.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 6 and section 9.1. Cambridge University Press.
- Raghavan, V. V., and Wong, S. K. M. (1986). A critical analysis of vector space model for information retrieval. *Journal of the American Society for Information Science*, 37(5), 279–287.
- Rocchio, J. J. (1971). Relevance feedback in information retrieval. In G. Salton (Ed.), *The SMART Retrieval System: Experiments in Automatic Document Processing*, 313–323. Prentice-Hall.
