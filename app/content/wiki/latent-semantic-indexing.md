---
title: Latent Semantic Indexing
summary: Retrieval in a space of latent dimensions found by the singular value decomposition. Low-rank approximation and the Eckart–Young theorem, the textbook's five-term example, folding queries and new documents into the reduced space, an experiment on Cranfield in which LSI beat BM25 though not for the usual reason, and LSI's costs and limits.
tags: information retrieval, topic modeling, LSI, linear algebra
topic: topic-modeling
---

**Latent semantic indexing** (LSI), also called latent semantic analysis (LSA), was the first topic model, though it predates the name. Deerwester, Dumais, Furnas, Landauer, and Harshman (1990) proposed it to address the vocabulary problem described in [[what-is-topic-modeling|what is topic modeling]]: queries and relevant documents often use different words for the same thing. LSI replaces the thousands of term dimensions of the [[vector-space-model|vector space model]] with a few hundred dimensions found by a matrix factorization, in which terms that occur in similar documents lie close together. Queries and documents are then compared by [[cosine-similarity|cosine similarity]] in the smaller space. This article follows Manning, Raghavan, and Schütze (2008, chapter 18).

## The singular value decomposition

Write the collection as an $M \times N$ **term-document matrix** $C$, with one row for each of $M$ terms and one column for each of $N$ documents, holding term counts or [[tf-idf|TF-IDF]] weights. Every matrix has a **singular value decomposition** (SVD):

$$C = U \Sigma V^{\mathsf{T}}.$$

- $U$ is an $M \times r$ matrix whose columns are orthonormal: one row for each term, one column for each of $r$ dimensions, where $r$ is the rank of $C$.
- $\Sigma$ is an $r \times r$ diagonal matrix of **singular values** $\sigma_1 \ge \sigma_2 \ge \dots \ge \sigma_r > 0$.
- $V^{\mathsf{T}}$ is an $r \times N$ matrix with orthonormal rows: one column for each document.

The columns of $U$ are eigenvectors of $CC^{\mathsf{T}}$, the term co-occurrence matrix, whose entry for two terms measures how often they appear in the same documents. The columns of $V$ are eigenvectors of $C^{\mathsf{T}}C$, the document similarity matrix. The singular values are the square roots of their shared eigenvalues. Each dimension is a pattern of co-occurrence: a direction in term space along which documents vary together, with $\sigma_k^2$ its share of the squared Frobenius norm of $C$, a measure of how much of the collection it accounts for.

## Low-rank approximation

LSI keeps only the $k$ largest singular values and discards the rest:

$$C_k = U_k \Sigma_k V_k^{\mathsf{T}},$$

where $U_k$ and $V_k$ keep the first $k$ columns. The **Eckart–Young theorem** (Eckart and Young, 1936) states that $C_k$ is the best possible approximation of $C$ by a matrix of rank $k$: of all such matrices, it has the smallest Frobenius error, the square root of the sum of squared differences in every entry, and that error is $\sqrt{\sigma_{k+1}^2 + \dots + \sigma_r^2}$.

The approximation is not the goal in itself. Deerwester and colleagues argued that the discarded dimensions are mostly noise, the accidental choices of particular words by particular authors, while the kept dimensions capture the structure of association among terms. Forcing documents into $k$ dimensions makes documents that use related words similar even if they share none, because related words load on the same dimensions. Typical values of $k$ are a few hundred.

## A worked example

Manning, Raghavan, and Schütze (2008, §18.4) use five terms and six documents:

| | $d_1$ | $d_2$ | $d_3$ | $d_4$ | $d_5$ | $d_6$ |
|---|---|---|---|---|---|---|
| ship | 1 | 0 | 1 | 0 | 0 | 0 |
| boat | 0 | 1 | 0 | 0 | 0 | 0 |
| ocean | 1 | 1 | 0 | 0 | 0 | 0 |
| voyage | 1 | 0 | 0 | 1 | 1 | 0 |
| trip | 0 | 0 | 0 | 1 | 0 | 1 |

The singular values are 2.16, 1.59, 1.28, 1.00, and 0.39. Keeping $k = 2$, the documents' coordinates in the reduced space, the columns of $\Sigma_2 V_2^{\mathsf{T}}$, which equal $U_2^{\mathsf{T}} C$, are:

| | $d_1$ | $d_2$ | $d_3$ | $d_4$ | $d_5$ | $d_6$ |
|---|---|---|---|---|---|---|
| Dimension 1 | 1.62 | 0.60 | 0.44 | 0.97 | 0.70 | 0.26 |
| Dimension 2 | −0.46 | −0.84 | −0.30 | 1.00 | 0.35 | 0.65 |

The second dimension separates the sea (negative: *ship*, *boat*, *ocean*) from travel (positive: *voyage*, *trip*). Documents $d_2$ (*boat ocean*) and $d_3$ (*ship*) share no term, and their cosine in the original space is 0. In the reduced space it is 0.94, because *ship*, *boat*, and *ocean* co-occur and so load on the same dimensions. The Frobenius error of the rank-2 approximation is 1.67, equal to $\sqrt{1.28^2 + 1.00^2 + 0.39^2}$, as the theorem says.

## Queries and new documents

A query is a vector $\vec{q}$ in term space, so it must be mapped into the reduced space before it can be compared with documents. Since the document vectors satisfy $V_k^{\mathsf{T}} = \Sigma_k^{-1} U_k^{\mathsf{T}} C$, the same map applies to the query:

$$\vec{q}_k = \Sigma_k^{-1} U_k^{\mathsf{T}} \vec{q}.$$

Documents are then ranked by the cosine between $\vec{q}_k$ and their columns of $V_k^{\mathsf{T}}$. In the example, the query *boat ocean* matches only $d_1$ and $d_2$ in the original space. In the reduced space, $d_3$, which contains only *ship*, scores 0.94, while the travel documents score below zero.

The table above used the unscaled coordinates $U_k^{\mathsf{T}}\vec{x} = \Sigma_k V_k^{\mathsf{T}}$, while the query formula uses coordinates scaled by $\Sigma_k^{-1}$. In this example the cosine of $d_2$ and $d_3$ is 0.94 either way. Whether to scale by $\Sigma_k^{-1}$, by $\Sigma_k$, or not at all is a choice the theory does not settle, and it matters in practice, as the Cranfield experiment below shows. Without scaling, $U_k^{\mathsf{T}}\vec{x}$ is simply the projection of a vector onto the subspace spanned by the first $k$ dimensions, and every dimension keeps the weight it has in the data.

A new document can be **folded in** the same way, mapped into the existing space without recomputing the SVD. Folding in is cheap, but the dimensions do not change to reflect the new documents, so after many additions the SVD must be recomputed.

## An experiment on Cranfield

LSI was tested on the Cranfield collection of 1,400 aerodynamics abstracts and 225 queries, with the text processing of [[comparing-ranking-models|comparing ranking models]]. Documents and queries were weighted by logarithmic term frequency times IDF and normalized to unit length, giving a $4{,}803 \times 1{,}400$ term-document matrix. The baseline is cosine similarity in the full space with the same weights.

| Method | MAP | P@10 |
|---|---|---|
| Cosine, full space | 0.265 | 0.211 |
| LSI, $k = 50$ | 0.321 | 0.247 |
| LSI, $k = 100$ | 0.354 | 0.261 |
| LSI, $k = 200$ | 0.353 | 0.270 |
| LSI, $k = 300$ | 0.334 | 0.257 |
| LSI, $k = 500$ | 0.310 | 0.240 |
| LSI, $k = 800$ | 0.287 | 0.228 |
| [[okapi-bm25|BM25]], for comparison | 0.307 | |

These LSI runs project without scaling. Scaling by $\Sigma_k^{-1}$, as in the textbook's formula, did worse at every $k$, for example 0.327 at $k = 100$ and 0.170 at $k = 800$, probably because it inflates the weakest dimensions, which are the noisiest. The first 100 of the 1,398 dimensions hold 30.8 percent of the squared Frobenius norm, and the first 500 hold 72.5 percent, so even a good reduction discards most of the matrix.

Every value of $k$ tested beat the full-space cosine, and every value from 50 to 500 also beat BM25, the strongest model in [[comparing-ranking-models|comparing ranking models]], though at $k = 500$ only barely. At $k = 100$, LSI was better than BM25 on 142 of the 225 queries, and a randomization test gave $p < 0.0001$. The best $k$ was chosen on the same queries it is reported on, which slightly overstates it, but the gain does not depend on a single lucky choice. Mixing the full-space and LSI scores did no better than LSI alone.

### Where the gain came from

The usual explanation for LSI is that it retrieves relevant documents that share no words with the query. On Cranfield, that is not what happened. Only 61 of the 1,612 relevant query-document pairs share no term at all. Of the 2,250 top-ten results LSI returned for the 225 queries, just one shared no term with its query, and it was not relevant. LSI improved the ranking among documents that already matched.

A plausible reading is that the projection changes how much each match counts. In the full space, a match on a rare term that happens to appear in the query carries a large IDF weight even if the document is about something else. In the reduced space, a term counts through the dimensions it loads on, so a match on terms central to the query's subject, and supported by the document's other terms, counts for more than an isolated match. This is a form of smoothing, related in spirit to [[pseudo-relevance-feedback|pseudo-relevance feedback]], which also raised MAP on Cranfield, from 0.307 to 0.324, by using the vocabulary of documents that match well.

Cranfield is small and confined to one field, where patterns of co-occurrence are strong and consistent. On larger and more varied collections, results have been more modest. In Dumais's experiments on TREC, LSI achieved precision at or above that of the median participant, its best routing run had the top score on about a fifth of the topics, and it was reported slightly better on average than standard vector space retrieval at about 350 dimensions (Dumais, 1993, 1995; Manning, Raghavan, and Schütze, 2008, §18.4). The textbook also notes cases where it fell short of conventional indexing.

## Costs and limits

- **Computation.** The SVD of a large term-document matrix is expensive, and the reduced document vectors are dense, so the efficient sparse [[inverted-index|inverted index]] no longer applies. Each query must be compared with every document's $k$-dimensional vector.
- **Updates.** Folding in new documents degrades the space over time, and recomputing the SVD for a changing collection is costly.
- **Interpretation.** LSI dimensions are contrasts, with positive and negative entries, not topics. In Reuters, one LSI dimension had dividend announcements at one end and earnings tables at the other. Documents can have negative coordinates, which have no natural meaning.
- **Statistical basis.** Minimizing squared error implicitly assumes that word counts vary with Gaussian noise, a poor fit for counts that are mostly zero. [[probabilistic-latent-semantic-analysis|Probabilistic latent semantic analysis]] was proposed to put the same idea on a probabilistic footing suited to counts.

The experiments are `iir_lsi.py` and `cranfield_lsi.py` in `tools/experiments/topics/` in the site repository.

## References

- Deerwester, S., Dumais, S. T., Furnas, G. W., Landauer, T. K., and Harshman, R. (1990). Indexing by latent semantic analysis. *Journal of the American Society for Information Science*, 41(6), 391–407.
- Dumais, S. T. (1993). LSI meets TREC: A status report. In *Proceedings of the First Text REtrieval Conference (TREC-1)*, 137–152. NIST Special Publication 500-207.
- Dumais, S. T. (1995). Latent semantic indexing (LSI): TREC-3 report. In *Proceedings of the Third Text REtrieval Conference (TREC-3)*, 219–230. NIST Special Publication 500-225.
- Eckart, C., and Young, G. (1936). The approximation of one matrix by another of lower rank. *Psychometrika*, 1(3), 211–218.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 18. Cambridge University Press.
