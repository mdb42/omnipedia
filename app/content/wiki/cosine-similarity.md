---
title: Cosine Similarity
summary: Measuring how alike two term vectors are by the angle between them. Documents and queries as vectors, why angle works better than distance, the dot product and length normalization, worked comparisons of three novels, and scoring queries.
tags: information retrieval, vector space model, cosine similarity, ranking
topic: vector-space-model
---

Take a document and append a copy of it to itself. The new document says exactly the same things, in the same proportions, but every term frequency has doubled. A measure of similarity that treats the two as very different has missed the point. Yet if documents are points in space, with term frequencies as coordinates, the doubled document lies twice as far from the origin, and its distance from any query changes. Measuring the **angle** between vectors rather than the distance between points makes the two documents identical, because doubling a vector does not change its direction. That is the core idea of **cosine similarity**, the measure the vector space model (Salton, Wong, and Yang, 1975) uses to compare documents with queries and with one another.

This article sets up the vector representation, defines cosine similarity, and works through comparisons adapting examples from Manning, Raghavan, and Schütze (2008, §6.3). How to compute it efficiently for a whole collection is the subject of [[computing-vector-scores|computing vector scores]].

## Documents as vectors

Fix a vocabulary of $M$ terms. A document $d$ becomes a vector $\vec{V}(d)$ with one component per term, where the component for term $t$ is a weight, typically the [[tf-idf|TF-IDF]] weight of $t$ in $d$, and 0 if $t$ does not occur. A collection of $N$ documents is then an $M \times N$ **term-document matrix**, with one column per document. The matrix is very sparse, since each document contains a tiny fraction of the vocabulary. A search engine does not store it as a matrix; the [[inverted-index|inverted index]] stores the same nonzero entries, organized by row.

A query is treated the same way. The query `jealous gossip` is a vector with nonzero components for *jealous* and *gossip* and zeros elsewhere. Representing queries and documents in the same space is what makes it possible to compare them with a single measure.

## Angle, not distance

The natural measure of difference between two points is the **Euclidean distance**. For a query and a document it gives the wrong answer, for the reason in the opening paragraph. Consider two terms, a query $q = (1, 1)$, a document $d = (3, 1)$, and the doubled document $d' = (6, 2)$:

| | Euclidean distance from $q$ | Cosine similarity with $q$ |
|---|---|---|
| $d = (3, 1)$ | 2.00 | 0.894 |
| $d' = (6, 2)$ | 5.10 | 0.894 |

By distance, the doubled document is much less similar to the query, simply because it is longer. By angle, the two are identical. Since long documents have larger term frequencies whether or not they are more relevant, distance would systematically penalize them for their length. The angle depends only on the proportions among the terms.

## The cosine measure

The **dot product** of two vectors is the sum of the products of their components,

$$\vec{V}(d_1) \cdot \vec{V}(d_2) = \sum_{t} V_t(d_1)\, V_t(d_2),$$

which is large when the two vectors give large weights to the same terms. It also grows with the vectors' lengths. Dividing by both lengths gives the cosine of the angle $\theta$ between them:

$$\text{sim}(d_1, d_2) = \cos\theta = \frac{\vec{V}(d_1) \cdot \vec{V}(d_2)}{\lvert \vec{V}(d_1) \rvert \, \lvert \vec{V}(d_2) \rvert},$$

where $\lvert \vec{V} \rvert = \sqrt{\sum_t V_t^2}$ is the Euclidean length. With non-negative weights, the cosine ranges from 0, when the vectors share no terms and are at right angles, to 1, when they point in the same direction.

The division is **length normalization**. It is often done once, in advance, by scaling every vector to length 1. For unit vectors $\vec{v}(d) = \vec{V}(d) / \lvert \vec{V}(d) \rvert$, the cosine is simply the dot product, $\text{sim}(d_1, d_2) = \vec{v}(d_1) \cdot \vec{v}(d_2)$. Search engines store each document's length, or its normalized weights, at indexing time, so that query-time scoring only needs to multiply and add.

Normalization also connects angle and distance. For unit vectors, $\lvert \vec{v}_1 - \vec{v}_2 \rvert^2 = 2(1 - \cos\theta)$, so ranking by cosine is the same as ranking by Euclidean distance between the normalized vectors. The problem with distance was never distance itself, but distance between vectors of different lengths.

## Comparing three novels

Manning, Raghavan, and Schütze (2008, §6.3.1) compare three novels, Jane Austen's *Sense and Sensibility* (SaS) and *Pride and Prejudice* (PaP) and Emily Brontë's *Wuthering Heights* (WH), using the counts of three terms, *affection*, *jealous*, and *gossip*. The table below adds a fourth, *wuthering*, which occurs only in WH:

| Term | SaS | PaP | WH |
|---|---|---|---|
| affection | 115 | 58 | 20 |
| jealous | 10 | 7 | 11 |
| gossip | 2 | 0 | 6 |
| wuthering | 0 | 0 | 38 |

The textbook normalizes the raw counts directly. Here, instead, weight each count with logarithmic term frequency, $1 + \log_{10} \mathit{tf}$ (explained in [[tf-idf-variants|variants of TF-IDF]]), with no IDF. Normalize each vector to unit length:

| Term | SaS | PaP | WH |
|---|---|---|---|
| affection | 0.789 | 0.832 | 0.524 |
| jealous | 0.515 | 0.555 | 0.465 |
| gossip | 0.335 | 0 | 0.405 |
| wuthering | 0 | 0 | 0.588 |

The cosine similarities are the dot products of the columns:

| Pair | Cosine |
|---|---|
| SaS and PaP | 0.942 |
| SaS and WH | 0.789 |
| PaP and WH | 0.694 |

The two Austen novels are the most similar pair, which matches what a reader would expect. The same comparison using raw counts instead of logarithms is instructive. It gives 0.999 for SaS and PaP, but only about 0.47 for each Austen novel with *Wuthering Heights*. (The textbook, with raw counts and only the first three terms, reports 0.999 and 0.888.) The raw count of *affection*, 115 in SaS, dominates the vectors, so any two documents that use *affection* heavily look nearly identical, and *Wuthering Heights* looks very different mainly because of one term. Dampening term frequency spreads the weight more evenly across terms.

## Scoring a query

A query is scored against each document in the same way. The query `jealous gossip`, with each term weighted 1, has unit vector $(0, 1/\sqrt{2}, 1/\sqrt{2}, 0)$ over the four terms. Its cosine with each novel is the sum of the novel's normalized *jealous* and *gossip* weights, divided by $\sqrt{2}$:

| Novel | Cosine with `jealous gossip` |
|---|---|
| WH | 0.615 |
| SaS | 0.601 |
| PaP | 0.393 |

*Wuthering Heights* ranks first, narrowly. It uses *gossip* more than *Sense and Sensibility* does, even though its normalized *jealous* weight is lower. *Pride and Prejudice* ranks last because it never uses *gossip*, although it does use *jealous*. Unlike a [[boolean-model|Boolean AND]], cosine similarity gives the document partial credit for matching one of the two terms.

Normalizing the query vector does not change the ranking, since it divides every document's score by the same constant. It is kept so that scores are true cosines, between 0 and 1. Scores for different queries are still not comparable in any calibrated sense.

## Properties

- **Partial matching.** Any document sharing at least one term with the query receives a positive score, provided that term has a nonzero weight (a term in every document has IDF zero and contributes nothing), and documents matching more of the query, or matching its more heavily weighted terms, score higher.
- **Length independence, and its side effect.** Normalization removes the advantage long documents would otherwise have. In practice it overcorrects: on real collections, cosine normalization tends to rank short documents too highly relative to how often they are relevant. [[tf-idf-variants|Pivoted length normalization]] addresses this.
- **Symmetry.** $\text{sim}(a, b) = \text{sim}(b, a)$, so the same measure compares documents with each other, which is the basis of [[document-similarity|finding similar documents]] and of [[text-clustering|clustering]].
- **Term independence.** Each term is its own dimension, orthogonal to every other, so *car* and *automobile* are as unrelated as *car* and *banana*. This is the model's central limitation, discussed in [[vector-space-model-limits|strengths and limits of the vector space model]].

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 6.3. Cambridge University Press.
- Salton, G., Wong, A., and Yang, C. S. (1975). A vector space model for automatic indexing. *Communications of the ACM*, 18(11), 613–620.
