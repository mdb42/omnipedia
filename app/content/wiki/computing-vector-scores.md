---
title: Computing Vector Scores
summary: Ranking a collection by cosine similarity without comparing the query with every document. Term-at-a-time scoring with accumulators, precomputed document lengths, selecting the top K with a heap, a tested implementation, and the shortcuts used when exact scores are too expensive.
tags: information retrieval, vector space model, query processing, algorithms
topic: vector-space-model
---

The [[cosine-similarity|cosine similarity]] between a query and a document is defined as a dot product over the whole vocabulary, divided by two vector lengths. Computing it literally, for every document in a collection of millions, would mean millions of dot products over vectors with hundreds of thousands of dimensions, nearly all of whose components are zero. A search engine answers in milliseconds because it computes almost none of that. A document that shares no terms with the query has a dot product of zero, so it never needs to be examined. The terms it does share are found in the [[inverted-index|inverted index]]. And the document lengths do not depend on the query, so they can be computed once at indexing time.

This article describes the standard algorithm, **CosineScore**, from Manning, Raghavan, and Schütze (2008, §6.3.3), gives a tested implementation, and discusses selecting the top results and the shortcuts used at scale.

## The algorithm

CosineScore processes the query one term at a time, accumulating partial scores:

1. Prepare an **accumulator** for each document, initially zero, created when the document is first encountered.
2. For each query term $t$:
   - compute the query weight $w_{t,q}$;
   - fetch the postings list of $t$;
   - for each posting $(d, \mathit{tf}_{t,d})$, compute the document weight $w_{t,d}$ and add $w_{t,d} \times w_{t,q}$ to $d$'s accumulator.
3. Divide each accumulator by the length of its document's vector, read from an array computed at indexing time.
4. Return the $K$ documents with the largest scores.

When step 2 finishes, each accumulator holds the dot product of the query vector with the document vector, because only terms present in both contribute, and each such term contributes exactly once. Step 3 turns dot products into cosines. Documents containing no query term never receive an accumulator. The work is proportional to the total length of the query terms' postings lists, not to the size of the collection.

Dividing by the query vector's length is unnecessary, because it scales every score equally and does not change the ranking.

## An implementation

The following Python implementation uses logarithmic term frequency for document weights and IDF alone for query weights, ignoring how many times a term appears in the query. In the SMART notation of [[tf-idf-variants|variants of TF-IDF]] this is lnc.btn, a simple choice that keeps the example short.

```python
import heapq
import math
from collections import defaultdict


def cosine_score(query_terms, postings, df, lengths, n_docs, k=10):
    """Term-at-a-time cosine scoring with accumulators.

    postings: {term: [(doc_id, tf), ...]}
    lengths:  {doc_id: Euclidean length of the document's weight vector}
    """
    scores = defaultdict(float)                      # the accumulators
    for term in set(query_terms):
        if term not in postings:
            continue
        w_tq = math.log10(n_docs / df[term])          # query weight: idf
        for doc_id, tf in postings[term]:
            w_td = 1 + math.log10(tf)                 # document weight: log tf
            scores[doc_id] += w_td * w_tq
    for doc_id in scores:
        scores[doc_id] /= lengths[doc_id]             # length normalization
    return heapq.nlargest(k, scores.items(), key=lambda item: item[1])
```

The document lengths are computed while indexing, as the square root of the sum of the squared document weights.

### A worked example

Take the four documents indexed in [[inverted-index|the inverted index]] article:

| docID | Index terms |
|---|---|
| 1 | new, home, sale, top, forecast |
| 2 | home, sale, rise, juli |
| 3 | increas, home, sale, juli |
| 4 | juli, new, home, sale, rise |

Every term occurs once in each document that contains it, so every document weight is $1 + \log_{10} 1 = 1$. Documents 1 and 4 have five terms each and length $\sqrt{5} \approx 2.236$. Documents 2 and 3 have four and length $\sqrt{4} = 2$.

For the query `july sales rise`, analyzed to `juli`, `sale`, and `rise`, the query weights are the IDF values: `juli` appears in 3 of 4 documents, so $\log_{10}(4/3) \approx 0.125$; `sale` appears in all 4, so $\log_{10}(4/4) = 0$; `rise` appears in 2, so $\log_{10}(4/2) \approx 0.301$. The accumulators and scores:

| Document | Accumulated dot product | Length | Score |
|---|---|---|---|
| 2 | 0.125 + 0 + 0.301 = 0.426 | 2.000 | 0.213 |
| 4 | 0.125 + 0 + 0.301 = 0.426 | 2.236 | 0.190 |
| 3 | 0.125 + 0 = 0.125 | 2.000 | 0.062 |
| 1 | 0 | 2.236 | 0 |

Documents 2 and 4 contain the same query terms and have equal dot products. Length normalization breaks the tie in favor of document 2, the shorter one, since the query terms make up a larger share of it. The example also shows a wasted step. *Sale* occurs in every document and has IDF 0, but processing its postings still creates an accumulator for document 1 and adds zero to the others. Real systems avoid such work, as described below.

## Selecting the top K

The final step needs only the $K$ best documents, typically 10 to 1,000, not a full sort of every scored document. Selecting them with a **heap** is cheaper than sorting. A min-heap of size $K$ holds the best documents seen so far. Each new score is compared with the smallest in the heap and replaces it only if larger, so selection takes $O(J \log K)$ time for $J$ scored documents, against $O(J \log J)$ for a full sort. Alternatively, a max-heap can be built over all $J$ scores in linear time, and the top $K$ extracted at a cost of $O(\log J)$ each (Manning, Raghavan, and Schütze, 2008, §7.1). Python's `heapq.nlargest`, used above, implements the first approach.

## Term-at-a-time and document-at-a-time

CosineScore is **term-at-a-time**: it reads one postings list completely, then the next, and keeps an accumulator for every document seen so far. Its memory use grows with the number of documents that contain any query term, which for a query with a common term can be a large fraction of the collection.

The alternative, compared with it by Turtle and Flood (1995), is **document-at-a-time** evaluation: open all of the query terms' postings lists at once and advance through them together in docID order, as in [[postings-intersection|multi-way intersection]]. Each document's full score is computed when it is reached and then either placed in the top-$K$ heap or discarded. Only $K$ documents need to be held in memory at a time. With an upper bound on how much each term can contribute to a score, the algorithm can also skip documents that cannot enter the top $K$, as the MaxScore and WAND methods do. Large search engines mostly use document-at-a-time evaluation for these reasons (see [[search-at-scale|search at scale]]).

## Shortcuts when exact scores cost too much

For very large collections, even the postings of a query's terms are too long to process completely. Manning, Raghavan, and Schütze (2008, §§7.1 and 7.2.1) describe heuristics that return the top $K$ documents approximately, accepting a small risk of missing one of the true top $K$ in exchange for much less work:

- **Index elimination.** Skip query terms with low IDF, like *sale* above, since their contributions are small and their postings lists long. Or consider only documents that contain several of the query terms.
- **Champion lists.** For each term, precompute a short list of the documents with the highest weights for it, and score only documents on the query terms' champion lists.
- **Static quality ordering.** Order postings by a query-independent quality score, such as [[pagerank|PageRank]], so that processing can stop early with good documents already found.
- **Tiered indexes.** Divide each postings list into tiers by term weight, for example documents in which the term occurs more than 20 times in the first tier, and consult lower tiers only if the first returns too few results.

Ranking does not require exact scores, only the right order at the top. That is why approximate methods are acceptable in practice, and why exact methods such as WAND, which skip documents only when they provably cannot reach the top $K$, are often fast enough not to need them.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 6.3.3, 7.1, and 7.2.1. Cambridge University Press.
- Turtle, H., and Flood, J. (1995). Query evaluation: Strategies and optimizations. *Information Processing and Management*, 31(6), 831–850.
