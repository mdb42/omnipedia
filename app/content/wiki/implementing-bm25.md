---
title: Implementing BM25
summary: A tested implementation of BM25 over an inverted index. What to precompute at indexing time, scoring with accumulators, a hand-checked example, the variants that different systems compute under the same name, and an experiment showing how much the variants matter.
tags: information retrieval, BM25, implementation, Python
topic: probabilistic-retrieval
---

[[okapi-bm25|BM25]] is a short formula, and a working implementation is about thirty lines. The decisions that matter are what to compute in advance, so that query time involves only a few multiplications per posting, and which of several slightly different versions of the formula to compute. Systems that all claim to use "BM25" differ in their IDF, in whether they include a constant factor, in how they store document lengths, and in how they treat repeated query terms. This article gives a compact implementation, checks it against a hand calculation, and measures on the Cranfield collection how much the variants matter.

## What to precompute

The BM25 score of document $d$ for query $q$ is

$$\sum_{t \in q} \mathrm{IDF}(t) \cdot \frac{\mathit{tf}_{t,d}\,(k_1 + 1)}{\mathit{tf}_{t,d} + K_d}, \qquad K_d = k_1 \left(1 - b + b\, \frac{L_d}{L_{\mathrm{avg}}}\right).$$

Two parts of this do not depend on the query:

- $\mathrm{IDF}(t)$ depends only on the term and the collection, so it can be stored in the dictionary with each term.
- $K_d$ depends only on the document's length, the average length, and the parameters, so it can be stored in an array indexed by document.

Precomputing both leaves, for each posting $(d, \mathit{tf})$ of each query term, a single expression to evaluate. The postings must store term frequencies, which an index built only for [[boolean-model|Boolean retrieval]] need not (see [[inverted-index|the inverted index]]).

## An implementation

```python
import heapq
import math
from collections import Counter, defaultdict


class BM25Index:
    def __init__(self, docs, k1=1.2, b=0.75):
        """docs: {doc_id: list of analyzed terms}"""
        self.k1, self.b = k1, b
        self.N = len(docs)
        self.postings = defaultdict(list)            # term -> [(doc_id, tf), ...]
        lengths = {}
        for doc_id, terms in docs.items():
            lengths[doc_id] = len(terms)
            for term, tf in Counter(terms).items():
                self.postings[term].append((doc_id, tf))
        avgdl = sum(lengths.values()) / self.N
        # Everything that does not depend on the query is computed once, here.
        self.norm = {d: k1 * (1 - b + b * L / avgdl) for d, L in lengths.items()}
        self.idf = {t: math.log(1 + (self.N - len(p) + 0.5) / (len(p) + 0.5))
                    for t, p in self.postings.items()}

    def search(self, query_terms, k=10):
        scores = defaultdict(float)                  # accumulators, term at a time
        for term in query_terms:
            idf = self.idf.get(term)
            if idf is None:
                continue
            for doc_id, tf in self.postings[term]:
                scores[doc_id] += idf * tf * (self.k1 + 1) / (tf + self.norm[doc_id])
        return heapq.nlargest(k, scores.items(), key=lambda item: item[1])
```

The scoring loop is the term-at-a-time accumulator method of [[computing-vector-scores|computing vector scores]], with the BM25 term weight in place of the cosine contribution. The IDF uses Lucene's form, which is never negative (see [[okapi-bm25|Okapi BM25]]).

### A hand-checked example

Using the four documents from [[inverted-index|the inverted index]] (after analysis: 1 *new home sale top forecast*, 2 *home sale rise juli*, 3 *increas home sale juli*, 4 *juli new home sale rise*) and the query `juli rise`, with $k_1 = 1.2$ and $b = 0.75$:

- The average length is $(5 + 4 + 4 + 5)/4 = 4.5$.
- $K_d = 1.2\,(0.25 + 0.75 \times L_d / 4.5)$, which is 1.1 for documents 2 and 3 (length 4) and 1.3 for documents 1 and 4 (length 5).
- $\mathrm{IDF}(\textit{juli}) = \ln(1 + 1.5/3.5) = 0.3567$, since *juli* occurs in 3 documents, and $\mathrm{IDF}(\textit{rise}) = \ln(1 + 2.5/2.5) = 0.6931$, since *rise* occurs in 2.
- Each term occurs once where it occurs, so its frequency factor is $2.2/(1 + K_d)$: 1.0476 for the shorter documents and 0.9565 for the longer ones.

| Document | Terms matched | Score |
|---|---|---|
| 2 | juli, rise | $(0.3567 + 0.6931) \times 1.0476 = 1.0998$ |
| 4 | juli, rise | $(0.3567 + 0.6931) \times 0.9565 = 1.0042$ |
| 3 | juli | $0.3567 \times 1.0476 = 0.3737$ |

The implementation returns exactly these scores. Documents 2 and 4 match the same terms, and length normalization ranks the shorter one first.

## Variants that share a name

Kamphuis, de Vries, Boytsov, and Lin (2020) compared eight variants of BM25, drawn from the literature and from widely used systems, on three newswire test collections. The differences among implementations include:

- **The IDF.** The original Robertson–Spärck Jones form, $\log \frac{N - \mathit{df} + 0.5}{\mathit{df} + 0.5}$, is negative for terms in more than half the collection. Lucene adds 1 inside the logarithm to keep it positive. Others use $\log(N/\mathit{df})$.
- **The $(k_1 + 1)$ factor.** It scales every score by the same constant and so cannot change a ranking (Robertson and Zaragoza, 2009). Lucene has omitted it since version 8.
- **Document length.** Some systems store lengths exactly. Lucene stores them in a single byte, with lossy encoding, so documents of somewhat different lengths are normalized identically.
- **Repeated query terms.** A term appearing twice in the query may be counted twice, counted once, or weighted by a saturated query frequency with the parameter $k_3$. Robertson and Zaragoza (2009) report that the saturation was found unimportant, so counting each occurrence as a separate term is the usual choice.

They found that the differences in effectiveness among the variants were small and that none was statistically significant. The variant still matters for reproducibility, since two papers reporting "BM25" on the same collection can produce different numbers.

### How much they matter on Cranfield

Running the variants on the Cranfield collection, with the setup of [[comparing-ranking-models|comparing ranking models]], gives a similar picture:

| Variant | MAP | Difference from Lucene form | $p$ |
|---|---|---|---|
| Lucene IDF, with $(k_1 + 1)$, repeated terms counted | 0.3066 | | |
| Original RSJ IDF (can be negative) | 0.3020 | −0.0046 | 0.048 |
| $\log(N/\mathit{df})$ IDF | 0.3065 | −0.0001 | 0.75 |
| Without the $(k_1 + 1)$ factor | 0.3066 | 0 | 1.0 |
| Query terms deduplicated | 0.3063 | −0.0003 | 0.87 |

Removing the constant factor changes nothing, as expected. Only the original IDF makes a measurable difference, and it is small. On Cranfield only one term, *flow*, occurs in more than half the documents, and its negative weight penalizes documents about the collection's most common subject. On collections where stop-word removal is light, more terms cross the halfway point and the effect can grow. Counting repeated query terms twice, which matters for 66 of the 225 queries, makes no meaningful difference.

## Scaling up

The implementation above keeps everything in memory and scores every document that contains any query term. Production systems change three things:

1. **Compressed postings on disk**, decoded as they are read (see [[index-compression|index compression]]).
2. **Document-at-a-time evaluation with dynamic pruning**, using each term's maximum possible contribution, which BM25's bounded saturation makes easy to compute. Methods such as WAND skip documents that cannot enter the top $k$ (see [[computing-vector-scores|computing vector scores]] and [[search-at-scale|search at scale]]).
3. **Precomputed impacts.** Some systems store, in place of the term frequency, the term's entire BM25 contribution to the document, quantized to a few bits. Scoring then becomes pure addition, at the cost of fixing $k_1$ and $b$ at indexing time.

For research, toolkits such as Anserini (Yang, Fang, and Lin, 2017), built on Lucene, and its Python interface Pyserini provide BM25 with documented settings and published baselines on standard collections, which makes results reproducible.

## References

- Kamphuis, C., de Vries, A. P., Boytsov, L., and Lin, J. (2020). Which BM25 do you mean? A large-scale reproducibility study of scoring variants. In *Proceedings of ECIR 2020*, 28–34.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Yang, P., Fang, H., and Lin, J. (2017). Anserini: Enabling the use of Lucene for information retrieval research. In *Proceedings of SIGIR 2017*, 1253–1256.
