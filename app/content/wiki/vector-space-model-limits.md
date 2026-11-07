---
title: Strengths and Limits of the Vector Space Model
summary: What the vector space model does well, the assumptions behind it, and where they fail. Term independence and vocabulary mismatch, the lack of a theory of relevance, Rocchio relevance feedback with a worked example, and the model's descendants in latent semantic indexing, BM25, and dense retrieval.
tags: information retrieval, vector space model, relevance feedback, Rocchio
topic: vector-space-model
---

The vector space model replaced the [[boolean-model|Boolean model]] as the default in research systems in the 1970s and became the foundation of ranked retrieval. Its central picture of documents and queries as directions in a space of terms, compared by the angle between them, is still how many people first think about search, and it returns, in a new form, in the dense embeddings of neural retrieval. It also rests on assumptions that are plainly false, and its failures are as instructive as its successes. This article assesses the model, describes the best-known way of improving its queries, and traces where its ideas went.

## Strengths

- **Ranking and partial matching.** Every document receives a graded score, so results can be ordered and documents that match part of a query are not lost. This removes the feast-or-famine problem of Boolean retrieval.
- **Term weighting.** The model provides a framework in which the importance of terms, through [[tf-idf|TF-IDF]] and its [[tf-idf-variants|variants]], can be expressed and tested. Weighting turned out to matter more than almost any other design choice.
- **Simplicity and speed.** Scores are sums of products over shared terms, computed directly from the [[inverted-index|inverted index]] as described in [[computing-vector-scores|computing vector scores]].
- **Symmetry.** The same measure compares queries with documents and documents with each other, supporting [[document-similarity|similar-document search]], [[text-clustering|clustering]], and classification.
- **Empirical strength.** Well-tuned vector space systems, such as SMART with pivoted normalization, were among the strongest performers in early TREC evaluations.

## The independence assumption

The model treats every term as a separate dimension, at right angles to every other. Geometrically, that says terms are unrelated: *car* is no closer to *automobile* than to *banana*. A query about cars has a cosine of zero with a document that only says *automobile*. This is the [[what-is-information-retrieval|vocabulary mismatch problem]] in geometric form, and the model can do nothing about it without help.

The opposite problem, polysemy, is equally invisible. *Jaguar* the animal and *Jaguar* the car share a dimension, so a query about one matches documents about the other.

Raghavan and Wong (1986) made a related criticism. Treating terms as orthogonal basis vectors is inconsistent with the evident fact that terms are correlated, and the model gives no account of how its geometry relates to relevance. Each choice, the weights, the similarity measure, the normalization, is justified by experiment rather than derived from a definition of what makes a document relevant.

## No theory of relevance

That last point is the model's deepest limitation. The vector space model says what to compute, a similarity, but not why similarity should predict relevance. As a result, there is no principled answer to questions such as how term frequency should be scaled, what IDF should be, or how long documents should be treated. Each was settled by trying alternatives on test collections, as the history of [[tf-idf-variants|weighting variants]] shows. [[probabilistic-retrieval|Probabilistic retrieval]] starts instead from the probability that a document is relevant, and it derives a weighting closely resembling TF-IDF, along with explanations for its components. The two approaches converge in practice. The difference is whether the formula comes from a model of relevance or from experiment.

## Improving the query: Rocchio relevance feedback

If the query vector points in the wrong direction, perhaps because the searcher used different words from the relevant documents, one remedy is to move it. **Relevance feedback** asks the searcher to mark some retrieved documents as relevant or not, and uses those judgments to revise the query. In the vector space model, the classic method is due to J. J. Rocchio (1971), who developed it in the SMART system. The revised query is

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

The revised query keeps *jaguar*, adds *cat* with a substantial weight, gives *speed* a small one, and assigns *car* a negative weight that is clipped to zero. Documents about the animal that never use the word *jaguar* can now be retrieved through *cat*, which partly addresses vocabulary mismatch.

Relevance feedback works well when the relevant documents resemble one another and differ from the nonrelevant ones. It fails when relevant documents fall into several distinct groups, or when the initial query retrieves nothing relevant to learn from. Searchers are also often unwilling to make the judgments. **Pseudo-relevance feedback** avoids that by assuming the top few results are relevant. [[relevance-feedback|Relevance feedback]] and [[pseudo-relevance-feedback|pseudo-relevance feedback]] are treated fully in later articles.

## Descendants

The model's ideas did not disappear when other models surpassed it. They were reworked.

**Latent semantic indexing** (Deerwester et al., 1990) attacks the independence assumption directly. It factors the term-document matrix into a small number of latent dimensions, so that terms which occur in similar documents, such as *car* and *automobile*, are mapped close together. Queries and documents are compared by cosine in that reduced space. It is the first of the methods in [[topic-modeling|topic modeling]].

**BM25** keeps the vector space model's ingredients, a dampened term frequency, an IDF, and a tunable length normalization, but derives their form from a probabilistic model (see [[okapi-bm25|Okapi BM25]]). In many respects it is a pivoted, saturated TF-IDF with a theory behind it.

**Dense retrieval** returns to vectors and cosines, but with learned representations. A neural encoder maps queries and documents to vectors of a few hundred dimensions in which related meanings lie close together. Retrieval is then nearest-neighbor search by dot product or cosine (see [[history-of-information-retrieval|the history]]). The geometry is the vector space model's. What changed is that the dimensions are learned from data rather than defined as words, which addresses the vocabulary mismatch that orthogonal term dimensions could not.

## References

- Deerwester, S., Dumais, S. T., Furnas, G. W., Landauer, T. K., and Harshman, R. (1990). Indexing by latent semantic analysis. *Journal of the American Society for Information Science*, 41(6), 391–407.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 6 and section 9.1. Cambridge University Press.
- Raghavan, V. V., and Wong, S. K. M. (1986). A critical analysis of vector space model for information retrieval. *Journal of the American Society for Information Science*, 37(5), 279–287.
- Rocchio, J. J. (1971). Relevance feedback in information retrieval. In G. Salton (Ed.), *The SMART Retrieval System: Experiments in Automatic Document Processing*, 313–323. Prentice-Hall.
