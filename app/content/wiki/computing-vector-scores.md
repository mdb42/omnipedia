---
title: Computing Vector Scores
summary: Ranking a collection by cosine similarity without comparing the query with every document. Term-at-a-time scoring with accumulators, precomputed document lengths, selecting the top K with a heap, a tested implementation, both evaluation orders traced on the running example, and the shortcuts used when exact scores are too expensive, measured on Cranfield.
tags: information retrieval, vector space model, query processing, algorithms
topic: vector-space-model
---

[[cosine-similarity|Cosine similarity]] put the four documents of this topic's running example in the right order for `best car insurance`. It did so by a definition that sums over the whole vocabulary, for every document. Computed literally for a collection of millions, that would mean millions of dot products over vectors with hundreds of thousands of dimensions, nearly all of whose components are zero. Yet a search engine answers in milliseconds. How does it compute the same cosines while doing almost none of that work?

Three facts make it possible. A document that shares no terms with the query has a dot product of zero, so it never needs to be examined. The terms it does share are found in the [[inverted-index|inverted index]]. And the document lengths do not depend on the query, so they can be computed once at indexing time. The standard algorithm built on these facts is **CosineScore** (Manning, Raghavan, and Schütze, 2008, §6.3.3).

Here is the route. First we state CosineScore and show why it computes exact cosines. Then we give a tested Python implementation and run it by hand, first on the thesis student's four Arctic sentences and then on the car-insurance running example. Next we select the top results with a heap and compare the two orders in which postings can be read. Finally we measure, on the Cranfield collection, what the shortcuts used at scale save and what they cost.

## The algorithm

CosineScore processes the query one term at a time, accumulating partial scores:

1. Prepare an **accumulator** for each document, initially zero, created when the document is first encountered.
2. For each query term $t$, compute the query weight $w_{t,q}$ and fetch the postings list of $t$.
3. For each posting $(d, \mathit{tf}_{t,d})$ in that list, compute the document weight $w_{t,d}$ and add $w_{t,d} \times w_{t,q}$ to $d$'s accumulator.
4. When every query term has been processed, divide each accumulator by the length of its document's vector, read from an array computed at indexing time.
5. Return the $K$ documents with the largest scores.

After step 3 has run for every query term, each accumulator holds the dot product of the query vector with the document vector. Only terms present in both contribute, and each such term contributes exactly once. Step 4 turns dot products into cosines. Documents containing no query term never receive an accumulator. The work is proportional to the total length of the query terms' postings lists, not to the size of the collection.

A common worry is that skipping most documents must make the scores approximate. It does not. The dot product is a sum over all terms, $\sum_t w_{t,q}\, w_{t,d}$, and the order of a sum does not matter. The naive method sums it document by document. CosineScore sums the same products term by term, one row of the term-document matrix per query term, and skips every product in which either factor is zero. It computes exactly the same numbers.

Dividing by the query vector's length is unnecessary. It scales every score equally and does not change the ranking.

## An implementation

The following Python implementation uses logarithmic term frequency for document weights. For query weights it uses IDF alone, ignoring how many times a term appears in the query. In the SMART notation of [[tf-idf-variants|variants of TF-IDF]] this is lnc.btn, a simple choice that keeps the example short.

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

### A worked example: the Arctic sentences

Start with the collection the course has carried since the [[search-engine-architecture|architecture article]]: the thesis student's four Arctic sentences and the query `arctic climate warming`. Analyzed as in [[inverted-index|the inverted index]] article (lowercased, the eight-word [[stop-words|stop list]] removed, stemmed with the original Porter algorithm), they have these index terms:

| docID | Index terms |
|---|---|
| 1 | arctic, sea, ic, declin, climat, warm |
| 2 | warm, climat, threaten, arctic, seabird, food |
| 3 | climat, model, predict, warmer, winter, europ |
| 4 | seabird, arctic, field, guid |

Every term occurs once in each document that contains it, so every document weight is $1 + \log_{10} 1 = 1$. Documents 1, 2 and 3 have six terms each and length $\sqrt{6} \approx 2.449$. Document 4 has four and length $\sqrt{4} = 2$.

The query is analyzed to `arctic`, `climat` and `warm`, and the query weights are the IDF values. `arctic` appears in 3 of 4 documents, so its weight is $\log_{10}(4/3) \approx 0.125$. `climat` also appears in 3, for 0.125. `warm` appears in 2, for $\log_{10}(4/2) \approx 0.301$.

**Check your understanding.** Documents 3 and 4 each contain one query term with weight 0.125. Which ranks higher once the accumulators are divided by the lengths?

Document 4, because it is shorter: the same query term makes up a larger share of it. The accumulators and scores are:

| Document | Accumulated dot product | Length | Score |
|---|---|---|---|
| 1 | 0.125 + 0.125 + 0.301 = 0.551 | 2.449 | 0.225 |
| 2 | 0.125 + 0.125 + 0.301 = 0.551 | 2.449 | 0.225 |
| 4 | 0.125 | 2.000 | 0.062 |
| 3 | 0.125 | 2.449 | 0.051 |

The accumulated dot products, 0.551 and 0.125, are the scores of the architecture article's hand calculation, which ended in two ties. Length normalization breaks one of them. Documents 1 and 2 stay tied, since they contain the same query terms and have the same length.

The example also shows where the work goes. *Arctic* and *climat* have the lowest IDF, and their lists supply six of the eight postings read. They alone create the accumulators for documents 3 and 4. Skipping query terms with IDF below 0.2 would read only the two postings of *warm* and create two accumulators. The top two would still be documents 1 and 2, now each scoring 0.123. A query term that occurs in every document would be the extreme case: with IDF 0, its postings would create accumulators and add nothing to them. Real systems take such shortcuts, as described below.

### Tracing the running example

Every term in the Arctic sentences occurs once, so they cannot show term frequency at work. The running example of this topic, introduced in [[tf-idf|TF-IDF weighting]], can. Its postings lists for the query `best car insurance`, written $(d, \mathit{tf})$, are

- best: $(d_2, 2), (d_3, 1), (d_4, 2)$
- car: $(d_1, 1), (d_2, 5), (d_4, 3)$
- insurance: $(d_1, 1), (d_3, 2)$

with IDFs 0.125, 0.125 and 0.301. The lnc lengths, computed at indexing time from $1 + \log_{10} \mathit{tf}$ over every term of each document, are 1.732, 2.362, 2.208 and 2.937 for $d_1$ to $d_4$. Given these postings, the code above adds to the accumulators as follows. Each entry is $(1 + \log_{10} \mathit{tf}) \times \mathit{idf}$, rounded to three decimals:

| After the list of | $w_{t,q}$ | $d_1$ | $d_2$ | $d_3$ | $d_4$ |
|---|---|---|---|---|---|
| best | 0.125 | | 1.301 × 0.125 = 0.163 | 0.125 | 0.163 |
| car | 0.125 | 0.125 | 0.163 + 1.699 × 0.125 = 0.375 | 0.125 | 0.163 + 1.477 × 0.125 = 0.347 |
| insurance | 0.301 | 0.125 + 0.301 = 0.426 | 0.375 | 0.125 + 1.301 × 0.301 = 0.517 | 0.347 |
| ÷ length | | 0.426 / 1.732 = **0.246** | 0.375 / 2.362 = 0.159 | 0.517 / 2.208 = **0.234** | 0.347 / 2.937 = 0.118 |

The accumulator for $d_1$ does not exist until the second list, since $d_1$ does not contain *best*. Before normalization $d_3$ leads, because it has two occurrences of *insurance*. After it, the short headline $d_1$ edges ahead. The top two are $d_1$ and $d_3$, the two documents about car insurance. Running the code confirms it:

```python
import math

docs = {
    'd1': {'car': 1, 'insurance': 1, 'rate': 1},
    'd2': {'auto': 1, 'best': 2, 'car': 5},
    'd3': {'auto': 3, 'best': 1, 'insurance': 2},
    'd4': {'best': 2, 'car': 3, 'loan': 4, 'rate': 3},
}
postings, lengths = {}, {}
for d, counts in docs.items():
    for t, tf in counts.items():
        postings.setdefault(t, []).append((d, tf))
    lengths[d] = math.sqrt(sum((1 + math.log10(tf)) ** 2 for tf in counts.values()))
df = {t: len(p) for t, p in postings.items()}

print(cosine_score(['best', 'car', 'insurance'], postings, df, lengths, len(docs), k=2))
# [('d1', 0.2459...), ('d3', 0.2339...)]
```

The last line of `cosine_score` keeps only the best $K$ scores. How should it find them?

## Selecting the top K

The final step needs only the $K$ best documents, typically 10 to 1,000, not a full sort of every scored document. Selecting them with a **heap** is cheaper than sorting. A min-heap of size $K$ holds the best documents seen so far. Each new score is compared with the smallest in the heap and replaces it only if larger. Selection then takes $O(J \log K)$ time for $J$ scored documents, against $O(J \log J)$ for a full sort.

Alternatively, a max-heap can be built over all $J$ scores in linear time, and the top $K$ extracted at a cost of $O(\log J)$ each (Manning, Raghavan, and Schütze, 2008, §7.1). Python's `heapq.nlargest`, used above, implements the first approach.

**Check your understanding.** To keep the $K$ *largest* scores, should the heap's root hold the largest of them or the smallest?

The smallest, so a min-heap. The question each new score must answer is "is it better than the worst of the current top $K$?", and a min-heap keeps exactly that worst score at its root, readable in constant time. Only when a new score beats it does the heap change. The new score replaces the root, and the heap order is restored in $O(\log K)$ steps.

For a million matching documents and $K = 10$, a replacement restores a heap about $\log_2 10 \approx 3.3$ levels deep. A full sort needs about $\log_2 10^6 \approx 20$ comparisons per document. Most scores are rejected at the first comparison.

## Term-at-a-time and document-at-a-time

CosineScore is **term-at-a-time**: it reads one postings list completely, then the next, and keeps an accumulator for every document seen so far. Its memory use grows with the number of documents that contain any query term. For a query with a common term, that can be a large fraction of the collection.

The alternative, compared with it by Turtle and Flood (1995), is **document-at-a-time** evaluation. Open all of the query terms' postings lists at once and advance through them together in docID order, as in [[postings-intersection|multi-way intersection]]. Each document's full score is computed when it is reached, and the document is then either placed in the top-$K$ heap or discarded. Only $K$ documents need to be held in memory at a time.

With an upper bound on how much each term can contribute to a score, the algorithm can also skip documents that cannot enter the top $K$, as the MaxScore and WAND methods do. Large search engines mostly use document-at-a-time evaluation for these reasons (see [[search-at-scale|search at scale]]).

{{figure: access-order.svg | The same eight postings of the running example, read in two orders. Term at a time (left) reads the whole list for best, then car, then insurance, and must keep a partial score for every document until the last pass. Document at a time (right) keeps a cursor in each list and finishes one document per step, d1 first. Notice that each document's score is final as soon as its column has been read.}}

On the running example with $K = 2$, document-at-a-time evaluation proceeds as follows. At each step the cursors that point at the smallest docID advance together, and that document's score is complete.

| Step | Document | Postings read | Score | Heap action | Heap after (smallest first) |
|---|---|---|---|---|---|
| 1 | $d_1$ | car, insurance | 0.246 | push | $d_1$ 0.246 |
| 2 | $d_2$ | best, car | 0.159 | push | $d_2$ 0.159, $d_1$ 0.246 |
| 3 | $d_3$ | best, insurance | 0.234 | 0.234 > 0.159: replace $d_2$ | $d_3$ 0.234, $d_1$ 0.246 |
| 4 | $d_4$ | best, car | 0.118 | 0.118 < 0.234: discard | $d_3$ 0.234, $d_1$ 0.246 |

The answer is the same as term-at-a-time, as it must be. What differs is the state kept along the way. Term-at-a-time held four accumulators before it could rank anything. Document-at-a-time never held more than two scored documents and three cursors. On a real collection the difference is between memory proportional to the number of matching documents and memory proportional to $K$.

The trace also shows where skipping comes from. When $d_4$ is reached, the heap's smallest score, 0.234, is the bar to clear. Suppose the system knew in advance that no document lacking *insurance* can score above, say, 0.2. It could then skip every such document without computing its score. MaxScore and WAND precompute, for each term, the largest contribution it can make to any document. They use these bounds to skip documents, or whole stretches of a postings list, that cannot clear the bar.

## Shortcuts when exact scores cost too much

For very large collections, even the postings of a query's terms are too long to process completely. Manning, Raghavan, and Schütze (2008, §§7.1 and 7.2.1) describe heuristics that return the top $K$ documents approximately. They accept a small risk of missing one of the true top $K$ in exchange for much less work:

- **Index elimination.** Skip query terms with low IDF, like *arctic* and *climat* in the Arctic example, since their contributions are small and their postings lists long. Or consider only documents that contain several of the query terms.
- **Champion lists.** For each term, precompute a short list of the documents with the highest weights for it, and score only documents on the query terms' champion lists.
- **Static quality ordering.** Order postings by a query-independent quality score, such as [[pagerank|PageRank]], so that processing can stop early with good documents already found.
- **Tiered indexes.** Divide each postings list into tiers by term weight, for example documents in which the term occurs more than 20 times in the first tier. Consult lower tiers only if the first returns too few results.

### Index elimination measured

How much does skipping low-IDF terms save, and what does it cost? The Cranfield collection has 1,400 abstracts and 225 queries, with a median of 11 distinct terms per query after stop-word removal. Its queries are full sentences that contain common words of the field. So lnc.ltc scoring term at a time creates a median of 1,027 accumulators per query, for nearly three-quarters of the collection. Skipping query terms below an IDF threshold changes the picture as follows:

| Skip terms with IDF below | Median accumulators | Postings read (all queries) | Median overlap with exact top 10 | Mean average precision |
|---|---|---|---|---|
| none (exact) | 1,027 | 465,318 | 10 | 0.294 |
| 0.5 | 816 | 322,731 | 9 | 0.287 |
| 0.75 | 563 | 182,094 | 8 | 0.281 |
| 1.0 | 276 | 78,779 | 6 | 0.234 |
| 1.5 | 47 | 13,191 | 3 | 0.140 |

An IDF of 0.5 corresponds to a term in about a third of the documents, and 1.0 to one in a tenth. Skipping only the commonest terms cuts the postings read by about a third and costs little. Nine of the ten top results are unchanged, and [[mean-average-precision|mean average precision]] falls by 0.007.

Pushed further, the savings keep growing but the results degrade quickly. Terms that occur in a tenth of an abstract collection still carry much of a query's meaning. The right threshold is a trade-off measured on the collection at hand, which is why such shortcuts are tuned with [[retrieval-evaluation|evaluation]] rather than set by rule.

Ranking does not require exact scores, only the right order at the top. That is why approximate methods are acceptable in practice. It is also why exact methods such as WAND, which skip documents only when they provably cannot reach the top $K$, are often fast enough not to need them.

## What we have learned

CosineScore computes exact cosines by reading only the postings of the query's terms: accumulate the products term by term, divide by lengths stored at indexing time, and keep the top $K$ in a min-heap. Document-at-a-time evaluation computes the same scores with memory proportional to $K$, and its bounds let it skip documents that cannot win. When even that is too slow, index elimination and its relatives trade a little effectiveness for much less work, as Cranfield measured.

The code used one weighting, lnc.btn, chosen to keep it short. The running example has already met several others, with and without IDF on each side, with and without logarithms. What do those letters mean, and which combination should a system use? The next article, [[tf-idf-variants|Variants of TF-IDF Weighting]], takes up that question.

The running-example traces and the Arctic example are computed by `tools/experiments/vsm/running_example.py`. The code blocks are run and checked, on both examples, by `tools/experiments/vsm/check_cosine_score.py`. The Cranfield measurements come from `tools/experiments/vsm/cranfield_elimination.py` (deterministic), and the figure from `tools/figures/computing-vector-scores.py`, all in the site repository.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 6.3.3, 7.1, and 7.2.1. Cambridge University Press.
- Turtle, H., and Flood, J. (1995). Query evaluation: Strategies and optimizations. *Information Processing and Management*, 31(6), 831–850.
