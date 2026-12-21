---
title: Computing Vector Scores
summary: Ranking a collection by cosine similarity while reading only the postings of the query's terms. The CosineScore algorithm and why its scores are exact, what is stored at indexing time, a tested Python implementation traced on four Arctic sentences and on the car-insurance running example, top-K selection with a heap and the expected number of heap replacements, term-at-a-time against document-at-a-time evaluation, how systems came to limit accumulators, safe skipping with score bounds, and the inexact shortcuts (index elimination, champion lists, static and impact ordering, cluster pruning, tiers), three of them measured on Cranfield. Four worked problems.
tags: information retrieval, vector space model, query processing, algorithms
parent: vector-space-model
---

CosineScore computes exact cosine scores from the query terms' postings alone: it adds $w_{t,q}\,w_{t,d}$ to a per-document accumulator one term at a time, divides by document lengths stored at indexing time, and keeps the top $K$ in a min-heap, which changes only about $K \ln(J/K)$ times when $J$ scores arrive in random order (proved). Document-at-a-time evaluation gives the same scores with memory proportional to $K$. On Cranfield (1,400 abstracts, 225 queries, lnc.ltc), exact scoring creates a median of 1,027 accumulators per query, with mean average precision 0.294; skipping terms with IDF below 0.5, or champion lists of 50, each cost 0.007 of it, and cluster pruning with 37 random leaders did far worse at similar cost (30 seeds). Limits: one small single-subject collection; work was counted, not timed.

[[cosine-similarity|Cosine similarity]] puts a short headline about car insurance rates first among the four documents of the running example, scored for the query `best car insurance`. It gets there by a definition that sums over the whole vocabulary, for every document. Computed that way over millions of documents, it would mean millions of dot products over vectors with hundreds of thousands of components, nearly all of them zero. Yet Zobel and Moffat (2006, §3, p. 11) put the cost of a three-term query against a collection of about 12 million web documents at "well under a second on current desktop machines" in 2006. The same cosines can be had while doing almost none of the literal work.

Three facts make that possible. A document that shares no term with the query has a dot product of zero, so it never needs to be examined. The documents that do share a term are listed in the [[inverted-index|inverted index]]. And a document's length does not depend on the query, so it can be computed once, when the document is indexed. **CosineScore**, the algorithm built on these facts (Manning, Raghavan, and Schütze, 2008, §6.3.3), reads the query's postings lists one after another and adds each posting's contribution to a running total for its document, called an **accumulator**. Reading the lists in that way is **term-at-a-time** evaluation. It matters because every shortcut later on this page is measured against its exact scores, and because the argument that makes it exact also decides which of those shortcuts are exact.

This page assumes [[cosine-similarity|Cosine Similarity]], [[tf-idf|TF-IDF Weighting]] (where the running example is introduced), [[inverted-index|The Inverted Index]] and the docID-ordered merge of [[postings-intersection|Intersecting Postings Lists]]. It is the home of term-at-a-time scoring with accumulators, of top-$K$ selection with a heap and the expected count of heap replacements, of the comparison of term-at-a-time with document-at-a-time evaluation, and of the inexact top-$K$ shortcuts and their measurement on Cranfield. It follows Manning, Raghavan and Schütze (2008, §6.3.3, §7.1 and §7.2.1), Croft, Metzler and Strohman (2010, §5.7) and Zobel and Moffat (2006, §§3, 9, 10 and 13). The running-example traces and the Arctic example are computed by `tools/experiments/vsm/running_example.py`, the Cranfield measurements by `tools/experiments/vsm/cranfield_elimination.py`, and the page's two code blocks are run and checked by `tools/experiments/vsm/check_cosine_score.py`; the figure is drawn by `tools/figures/computing-vector-scores.py`. Index elimination and champion lists are deterministic; cluster pruning uses seeds 790 to 819.

## How CosineScore computes exact cosines

CosineScore processes the query one term at a time and accumulates partial scores (Manning, Raghavan, and Schütze, 2008, §6.3.3, Figure 6.14, pp. 124–125):

1. Prepare an **accumulator** for each document, initially zero, created when the document is first encountered.
2. For each query term $t$, compute the query weight $w_{t,q}$ and fetch the postings list of $t$.
3. For each posting $(d, \mathit{tf}_{t,d})$ in that list, compute the document weight $w_{t,d}$ and add $w_{t,d} \times w_{t,q}$ to $d$'s accumulator.
4. When every query term has been processed, divide each accumulator by the length of its document's vector, read from an array computed at indexing time.
5. Return the $K$ documents with the largest scores.

After step 3 has run for every query term, each accumulator holds the dot product of the query vector with the document vector. Only terms present in both contribute, and each such term contributes exactly once. Step 4 turns dot products into cosines. A document containing no query term never receives an accumulator. The work is proportional to the total length of the query terms' postings lists, not to the size of the collection.

**Example (skipping documents is not approximating).** A common worry is that a method which never looks at most documents must give approximate scores. CosineScore's scores are exact. The dot product is a sum over all terms, $\sum_t w_{t,q}\, w_{t,d}$, and the order in which a sum is added up does not change it. The literal method adds the products document by document. CosineScore adds the same products term by term, one row of the term-document matrix per query term, and leaves out exactly the products in which one factor is zero. Those products are zero, so the totals are the same numbers.

The query's own length can be left out too. Dividing every score by the same positive number does not change their order, so ranking by the dot product with the document's unit vector gives the same order as the full cosine (Manning, Raghavan, and Schütze, 2008, §7.1, p. 136, equation 7.1). The same reasoning lets a system that gives every query term the same weight replace each $w_{t,q}$ by 1 and turn step 3's multiply-and-add into an addition (§7.1, Figure 7.1).

Two choices about what is stored at indexing time shape the cost. The first is the document lengths. They are an attribute of the collection rather than of any query, so the array of lengths can be loaded once and shared by every query being evaluated, and Zobel and Moffat (2006, §9, p. 26) report that experiments with lengths approximated to 8 or 16 bits found a negligible effect on retrieval effectiveness. The second is what each posting holds. Storing a precomputed weight $w_{t,d}$ in every posting would take a floating-point number per posting. Manning, Raghavan and Schütze (2008, §6.3.3, p. 125) store the term frequency $\mathit{tf}_{t,d}$ in each posting instead, with $N/\mathit{df}_t$ once at the head of the list, and compute the weights as the list is read. Zobel and Moffat (2006, §13, p. 45) note that once postings were compressed, small integer frequencies became much cheaper to store than normalized weights.

## A tested implementation

The following Python implementation uses logarithmic term frequency for document weights. For query weights it uses IDF alone, ignoring how many times a term appears in the query. In the SMART notation of [[tf-idf-variants|Variants of TF-IDF Weighting]] this is lnc.btn, a simple choice that keeps the example short. As in Manning, Raghavan and Schütze's layout, each posting carries a term frequency and the weight is computed from it.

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

The document lengths are computed while indexing, as the square root of the sum of the squared document weights. The accumulators are a dictionary, a hash table keyed by docID, and that is a real design choice. Manning, Raghavan and Schütze's Figure 6.14 declares an array of $N$ accumulators, one per document. Croft, Metzler and Strohman (2010, §5.7.2, pp. 168–169) write that in practice accumulators are stored in a hash table. Zobel and Moffat (2006, §9, p. 24) give the trade-off: when a query contains common words, most accumulators are nonzero and the array of $N$ is the most space- and time-efficient structure, but most of those values are then trivially small.

### The four Arctic sentences, scored by hand

The first example is the four Arctic sentences of [[search-engine-architecture|The Architecture of a Search Engine]], with the query `arctic climate warming`. Analyzed as on that page and in [[inverted-index|The Inverted Index]] (lowercased, the eight-word [[stop-words|stop list]] removed, stemmed with the original Porter algorithm), they have these index terms:

| docID | Index terms |
|---|---|
| 1 | arctic, sea, ic, declin, climat, warm |
| 2 | warm, climat, threaten, arctic, seabird, food |
| 3 | climat, model, predict, warmer, winter, europ |
| 4 | seabird, arctic, field, guid |

Every term occurs once in each document that contains it, so every document weight is $1 + \log_{10} 1 = 1$. Documents 1, 2 and 3 have six terms each and length $\sqrt{6} \approx 2.449$. Document 4 has four and length $\sqrt{4} = 2$.

The query is analyzed to `arctic`, `climat` and `warm`, and the query weights are the IDF values. `arctic` appears in 3 of 4 documents, so its weight is $\log_{10}(4/3) \approx 0.125$. `climat` also appears in 3, for 0.125. `warm` appears in 2, for $\log_{10}(4/2) \approx 0.301$.

**Example (documents 3 and 4).** Documents 3 and 4 each contain one query term with weight 0.125, and document 4 ranks higher once the accumulators are divided by the lengths. It is shorter, so the same query term makes up a larger share of it. The accumulators and scores, rounded to three decimals, are:

| Document | Accumulated dot product | Length | Score |
|---|---|---|---|
| 1 | 0.125 + 0.125 + 0.301 = 0.551 | 2.449 | 0.225 |
| 2 | 0.125 + 0.125 + 0.301 = 0.551 | 2.449 | 0.225 |
| 4 | 0.125 | 2.000 | 0.062 |
| 3 | 0.125 | 2.449 | 0.051 |

The accumulated dot products, 0.551 and 0.125, are the TF-IDF scores of the hand calculation in [[search-engine-architecture|The Architecture of a Search Engine]], which ended in two ties. Length normalization breaks one of them. Documents 1 and 2 stay tied, since they contain the same query terms and have the same length.

The Arctic example also shows where the work goes. *Arctic* and *climat* have the lowest IDF, and their lists supply six of the eight postings read. They alone create the accumulators for documents 3 and 4. Skipping query terms with IDF below 0.2 would read only the two postings of *warm* and create two accumulators. The top two would still be documents 1 and 2, now each scoring 0.123. A query term that occurs in every document would be the extreme case: with IDF 0, its postings would create accumulators and add nothing to them. Skipping low-IDF terms in this way is index elimination, one of the inexact shortcuts measured on Cranfield below.

### The car-insurance running example, traced

Every term in the Arctic sentences occurs once, so they cannot show term frequency at work. The running example introduced in [[tf-idf|TF-IDF Weighting]], four documents and the query `best car insurance`, can. Its postings lists for the query's terms, written $(d, \mathit{tf})$, are

- best: $(d_2, 2), (d_3, 1), (d_4, 2)$
- car: $(d_1, 1), (d_2, 5), (d_4, 3)$
- insurance: $(d_1, 1), (d_3, 2)$

with IDFs 0.125, 0.125 and 0.301. The lnc lengths, computed at indexing time from $1 + \log_{10} \mathit{tf}$ over every term of each document, are 1.732, 2.362, 2.208 and 2.937 for $d_1$ to $d_4$. Given these postings, the code above adds to the accumulators as the table shows. Each entry is $(1 + \log_{10} \mathit{tf}) \times \mathit{idf}$, rounded to three decimals:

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

The last line of `cosine_score` keeps only the best $K$ scores, and it finds them with a heap rather than by sorting every score.

## Selecting the top K with a heap

The final step of CosineScore needs only the $K$ best documents, not a full sort of every scored document; many search engines use $K = 10$ for a first page of results (Manning, Raghavan, and Schütze, 2008, §6.3.3, p. 125). Selecting them with a **heap** is cheaper than sorting. A min-heap of size $K$ holds the best documents seen so far. Each new score is compared with the smallest in the heap and replaces it only if larger. Selection then takes $O(J \log K)$ time for $J$ scored documents, against $O(J \log J)$ for a full sort.

Manning, Raghavan and Schütze (2008, §7.1, p. 136) describe the other way round: build a heap over all $J$ scores in at most $2J$ comparisons, then read off each of the $K$ highest with about $\log J$ comparisons. Python's `heapq.nlargest`, used above, takes the first approach. In CPython 3.11 it fills a min-heap with the first $K$ items and replaces the root only when a new item is strictly larger; it calls `max` when $K = 1$ and sorts when $K$ is at least the number of items (when that number is known).

**Example (which end of the heap).** To keep the $K$ *largest* scores, the heap's root holds the smallest of them, so it is a min-heap. The test each new score must pass is whether it beats the worst of the current top $K$, and a min-heap keeps exactly that worst score at its root, readable in constant time. Only when a new score beats it does the heap change. The new score replaces the root, and the heap order is restored in $O(\log K)$ steps.

For a million matching documents and $K = 10$, a replacement restores a heap about $\log_2 10 \approx 3.3$ levels deep. A full sort needs about $\log_2 10^6 \approx 20$ comparisons per document. Most scores are rejected at the first comparison, and when the scores arrive in random order the number that are not can be computed exactly.

**Proposition.** Suppose $J$ distinct scores arrive in an order in which every arrangement is equally likely, and a min-heap keeps the $K$ largest seen so far. Then the expected number of scores that replace the root is $K(H_J - H_K)$, where $H_n = 1 + \tfrac{1}{2} + \dots + \tfrac{1}{n}$. That is about $K \ln(J/K)$.

**Proof.** The first $K$ scores fill the heap. For $j > K$, the $j$-th score replaces the root exactly when it is among the $K$ largest of the first $j$ scores. Among those $j$ scores each is equally likely to be the one that arrived last, so that happens with probability $K/j$. The expected number of replacements is the sum of these probabilities, $\sum_{j=K+1}^{J} K/j = K(H_J - H_K)$. Since $H_n$ is close to $\ln n$ plus a constant, the difference is close to $\ln J - \ln K$.

In words: the heap changes about $K$ times for every factor of $e$ by which the number of scores exceeds $K$. For $J = 10^6$ and $K = 10$ the exact value is 114.6, against $10 \ln 10^5 \approx 115.1$. Of a million scores, about 115 cause any heap work, and the rest cost one comparison each. The assumption matters. Scores that arrive in increasing order replace the root every time, which is the worst case, and documents arrive in docID order, which need not be random with respect to score.

## Term at a time or document at a time

CosineScore is **term-at-a-time**: it reads one postings list completely, then the next, and keeps an accumulator for every document seen so far. Its memory grows with the number of documents that contain any query term, and for a query with a common term that can be a large fraction of the collection.

The alternative is **document-at-a-time** evaluation. All of the query terms' postings lists are opened at once and advanced together in docID order, as in the multi-way merge of [[postings-intersection|Intersecting Postings Lists]]. Each document's full score is computed when it is reached, and the document is then either placed in the top-$K$ heap or discarded. Only $K$ scored documents need to be held at a time. Manning, Raghavan and Schütze (2008, §6.3.3, p. 126) note that Figure 6.14 does not fix the order of traversal, and that traversing the lists concurrently computes the scores one document at a time. Croft, Metzler and Strohman (2010, §5.7, pp. 166–169) present the two orders side by side on one query and observe that the computed scores are exactly the same.

{{figure: access-order.svg | The same eight postings of the running example, read in two orders. Term at a time (left) reads the whole list for best, then car, then insurance, and must keep a partial score for every document until the last pass. Document at a time (right) keeps a cursor in each list and finishes one document per step, d1 first. Notice that each document's score is final as soon as its column has been read.}}

On the running example with $K = 2$, document-at-a-time evaluation proceeds as the table shows. At each step the cursors that point at the smallest docID advance together, and that document's score is complete.

| Step | Document | Postings read | Score | Heap action | Heap after (smallest first) |
|---|---|---|---|---|---|
| 1 | $d_1$ | car, insurance | 0.246 | push | $d_1$ 0.246 |
| 2 | $d_2$ | best, car | 0.159 | push | $d_2$ 0.159, $d_1$ 0.246 |
| 3 | $d_3$ | best, insurance | 0.234 | 0.234 > 0.159: replace $d_2$ | $d_3$ 0.234, $d_1$ 0.246 |
| 4 | $d_4$ | best, car | 0.118 | 0.118 < 0.234: discard | $d_3$ 0.234, $d_1$ 0.246 |

The answer is the same as term-at-a-time, as it must be, since both add the same products. What differs is the state kept along the way. Term-at-a-time held four accumulators before it could rank anything. Document-at-a-time never held more than two scored documents and three cursors. On a real collection the difference is between memory proportional to the number of matching documents and memory proportional to $K$.

Memory is not the whole comparison. Croft, Metzler and Strohman (2010, §5.7.2, pp. 169–170) weigh it against reading the index: term-at-a-time reads each list from start to finish, which needs little disk seeking and little buffering, while document-at-a-time switches between lists and needs large buffers to reduce the cost of seeking. They add that neither is used in practice without further optimizations. Turtle and Flood (1995), in Zobel and Moffat's account (2006, §13, p. 45), argue that document-ordered processing may be more efficient in practical multiuser environments. Zobel and Moffat also report a later comparison that found document-ordered processing can be effective when some query terms are rare, and judge the distinction between the two orders unclear once the number of accumulators is limited.

## How systems came to limit the accumulators

Accumulator memory grows with the collection, and Zobel and Moffat (2006, §13, pp. 44–45) trace how systems came to bound it. Before about 1980, ranking was the exception in retrieval services: they quote a 1983 survey reporting that the "great majority" of interactive retrieval services used Boolean search, though some papers described systems that ranked documents. Early implementations of ranking assumed an array of accumulators, one for each document in the collection.

The first remedy was to stop early. Schemes of the 1980s avoided processing the lists of low-weight words, using term statistics to decide when further lists could no longer change which documents were at the top, though their order might still change. Zobel and Moffat give three reasons this fell short: for short queries the schemes cannot be effective, keeping the statistics up to date during evaluation costs a great deal, and, perhaps most seriously in their view, as collections grow the scores of the top documents draw close together, so the condition to stop is met too late to save much.

What worked was to bound the accumulators directly. One scheme fixed their number in advance: only documents in the first lists processed could receive one, and once the limit was reached evaluation either stopped or continued updating the existing accumulators without adding new ones. Another created an accumulator only when a posting's contribution $w_{t,q}\,w_{t,d}$ exceeded a threshold that rose as evaluation went on (§9, p. 25). In the context of TREC-style long queries, Zobel and Moffat report that limiting the accumulators to about 1 to 5 percent of the documents had no negative effect on retrieval effectiveness. With web-style queries both methods could be poor, and a variant that also discarded accumulators found too small kept the number below 1 percent of the documents on large web-like collections. The limiting method changes the ranking, they write, "arguably for the better", since a document that lacks the query's most selective terms is less likely to be relevant (§9, p. 25). By 2006, they write, all practical implementations used some method of limiting the number of accumulators (§13, p. 45).

Limiting accumulators is a bet of the same kind as the low-IDF skipping in the Arctic example: a document that matches only common terms is unlikely to belong at the top. Zobel and Moffat (2006, §10, p. 27) rest the reordering of postings by frequency, the impact ordering among the shortcuts below, on the same principle: the large contributions $w_{t,q}\,w_{t,d}$ should be processed first.

## Skipping documents that cannot reach the top K

The document-at-a-time trace of the running example shows a different kind of saving, one that costs nothing in the result. When $d_4$ is reached, the heap's smallest score, 0.234, is the bar to clear. Suppose the system knew in advance that no document lacking *insurance* can score above, say, 0.2. It could then skip every such document without computing its score, and the result would be the same. Methods of this kind store, for each term, the largest contribution it can make to any document's score, and use those upper bounds to skip documents, or whole stretches of a postings list, that cannot clear the bar.

Croft, Metzler and Strohman (2010, §5.7.3, pp. 175–176) illustrate the idea on the query `eucalyptus tree`, where *tree* is about 100 times as common as *eucalyptus*. Once the $K$ best documents so far contain both words, the smallest of their scores very likely exceeds the most that a document containing only *tree* can score, and from then on every such document can be passed over. For real lists they put the share of *tree*'s postings that could be skipped at 99 percent, and they stress that this method, MaxScore, "guarantees that the result of query processing will be exactly the same" as without it. Croft, Metzler and Strohman (2010, ch. 5, References and Further Reading, p. 183) credit MaxScore to Turtle and Flood (1995). WAND, due to Broder, Carmel, Herscovici, Soffer and Zien (2003), takes its name from a Boolean construct its authors call "Weak AND". They report, on TREC Web Track data, more than 90 percent fewer full evaluations "almost without any loss in precision or recall" (abstract); [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] gives the paper's own figures and the settings in which they hold.

For MaxScore and WAND alike, exactness holds only under conditions. The bounds must be true upper bounds for the scoring function in use, and the bar must be the $K$-th best score found so far. [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] states both methods in full, traces them, proves that they then return exactly the top $K$, ties included, and shows that raising the bar above the $K$-th score skips more and can miss some of the true top $K$. [[implementing-bm25|Implementing BM25]] runs document-at-a-time evaluation with exact per-term bounds on Cranfield, and [[search-at-scale|Search at Scale]] places safe skipping and early termination in a large engine.

## Shortcuts when exact scores cost too much

Safe skipping still guarantees the exact top $K$. Manning, Raghavan and Schütze (2008, §7.1.1, p. 137) describe a different bargain: heuristics that find $K$ documents likely to be among the $K$ highest-scoring, at much lower cost. Their justification is that the exact top $K$ by cosine are in any case not necessarily the $K$ best for the query, because cosine similarity is only a proxy for what the user finds relevant. Each heuristic first picks a set of contenders and then returns the $K$ best of them. The authors add that many of the heuristics need parameters tuned to the collection and the application, and that most suit free-text queries but not Boolean or phrase queries (p. 137). The heuristics are:

- **Index elimination.** Skip query terms whose IDF is below a threshold, like *arctic* and *climat* in the Arctic example: their lists are long and their contributions small, so the heuristic can be viewed as treating them as stop words (§7.1.2, pp. 137–138). Or consider only documents that contain several, or all, of the query terms, at the risk of finding fewer than $K$. Croft, Metzler and Strohman (2010, §5.7.3, p. 177) describe the same move in term-at-a-time systems, ignoring some very frequent query terms, as "not so different from using a stopword list".
- **Champion lists.** For each term, precompute a short list of the $r$ documents with the highest weights for it, and score only documents on the query terms' champion lists (§7.1.3, p. 138). The authors advise an $r$ large compared with $K$, and note that $r$ is fixed when the index is built while $K$ may be known only when the query arrives, so the union can hold fewer than $K$ documents.
- **Static quality ordering.** Give each document a query-independent quality score, combine it with the cosine, and order every postings list by decreasing quality, which keeps one common order across lists (§7.1.4, pp. 138–140). Croft, Metzler and Strohman (2010, §5.7.3, pp. 177–178) describe stopping early on such lists, with a quality measure such as [[pagerank|PageRank]], so that the documents left unread are those judged of lower quality.
- **Impact ordering.** Order each postings list by decreasing term frequency instead of by docID, so that the postings that add most to a score come first, and stop reading a list after a fixed number of postings or when the term frequency falls below a threshold. Processing the terms in decreasing order of IDF puts the likely largest contributions first (§7.1.5, pp. 140–141). The lists no longer share one order, so this requires term-at-a-time evaluation. Zobel and Moffat (2006, §10, pp. 27–28) go a step further by storing each posting's contribution with the length division already done, an impact. [[learned-sparse-retrieval|Learned Sparse Retrieval]] stores per-term weights set by a trained model in ordinary postings, so its scores are accumulated over postings in the same way.
- **Cluster pruning.** Choose about $\sqrt{N}$ documents at random as *leaders* and attach every other document, as a *follower*, to the leader nearest to it. At query time, compare the query with the leaders only, then score the followers of the nearest leader, or of the nearest few (§7.1.6, pp. 141–142). The authors' reason for random leaders is that they are fast to pick and likely to follow the distribution of the documents, so that a dense region of the space gets several leaders.
- **Tiered indexes.** Divide each postings list into tiers by term weight; in Manning, Raghavan and Schütze's example the first tier holds postings with term frequency above 20 and the second those above 10. Consult a lower tier only if the higher ones return fewer than $K$ results (§7.2.1, pp. 143–144).

Three of these, index elimination, champion lists and cluster pruning, are measured below on one collection with one scoring function, so that their costs can be compared.

### Index elimination measured on Cranfield

Skipping low-IDF query terms saves postings and costs effectiveness, and on Cranfield the two can be set side by side. The [[test-collections|Cranfield collection]] has 1,400 aerodynamics abstracts and 225 queries, analyzed with a 33-word stop list and the original Porter stemmer of NLTK 3.10. After stop-word removal its queries have a median of 11 distinct terms. They are full sentences, and they contain words common across the collection. So lnc.ltc scoring term at a time creates a median of 1,027 accumulators per query, for nearly three-quarters of the collection. The table gives what skipping query terms below an IDF threshold does:

| Skip terms with IDF below | Median accumulators | Postings read (all queries) | Median overlap with exact top 10 | Mean average precision |
|---|---|---|---|---|
| none (exact) | 1,027 | 465,318 | 10 | 0.294 |
| 0.5 | 816 | 322,731 | 9 | 0.287 |
| 0.75 | 563 | 182,094 | 8 | 0.281 |
| 1.0 | 276 | 78,779 | 6 | 0.234 |
| 1.5 | 47 | 13,191 | 3 | 0.140 |

An IDF of 0.5 corresponds to a term in about a third of the documents, and 1.0 to one in a tenth. Skipping only the commonest terms cuts the postings read by about a third and costs little: nine of the ten top results are unchanged at the median, and [[mean-average-precision|mean average precision]] falls by 0.007.

Pushed further, the savings keep growing but the results degrade quickly. At a threshold of 1.0 about a sixth of the postings are read, and mean average precision falls from 0.294 to 0.234, so by this measurement the terms that occur in between a tenth and a third of the Cranfield abstracts, which a threshold of 0.5 keeps and one of 1.0 skips, still carry much of the ranking. The right threshold is a trade-off measured on the collection at hand, which is why such shortcuts are tuned with [[retrieval-evaluation|evaluation]] rather than set by rule.

### Champion lists measured on Cranfield

Champion lists replace a cut on terms with a cut on documents. In this measurement every term's list holds the $r$ documents with the largest lnc weight for that term, with ties broken by docID. A query scores only the union of its terms' champion lists, and each of those documents gets its exact lnc.ltc score. The cost is counted in documents scored, the size of that union:

| $r$ | Median documents scored | Median overlap with exact top 10 (mean) | Mean average precision |
|---|---|---|---|
| exact | 1,027 | 10 | 0.294 |
| 10 | 93 | 7 (6.97) | 0.223 |
| 25 | 216 | 10 (9.16) | 0.268 |
| 50 | 375 | 10 (9.89) | 0.287 |
| 100 | 597 | 10 (10.00) | 0.293 |

With $r = 50$ a query scores a median of 375 documents, a little over a third of the 1,027 that exact scoring scores, and returns the exact top ten for at least half the queries. Mean average precision falls by 0.007, the same loss as the mildest index elimination. Lists of 10 are too short: three of the true top ten are missing at the median.

Champion lists can fail in a way that a table of averages hides. A document can be in the true top $K$ without being among the $r$ heaviest documents for any single query term, if it matches several terms moderately. The fourth worked problem shows this on the running example.

### Cluster pruning measured on Cranfield

Cluster pruning cuts the documents by where they lie rather than by their weight for each term. In this measurement 37 documents (the nearest whole number to $\sqrt{1400}$) are drawn at random as leaders. Every other document follows the leader with which its lnc vector has the largest cosine. A query is scored against the 37 leaders, and then against the members of the $b_2$ groups whose leaders scored highest. The cost is counted in documents compared with the query: the 37 leaders plus the members of the chosen groups. The leaders are random, so each setting is run with 30 seeds (790 to 819). The table gives the median over the seeds, with the quartiles in brackets:

| Groups searched $b_2$ | Documents compared (median query) | Mean overlap with exact top 10 | Mean average precision |
|---|---|---|---|
| 1 | 72 [68, 78] | 2.27 [2.17, 2.34] | 0.105 [0.094, 0.110] |
| 2 | 113 [109, 122] | 3.42 [3.27, 3.58] | 0.140 [0.127, 0.152] |
| 4 | 209 [199, 221] | 4.85 [4.69, 5.01] | 0.181 [0.174, 0.192] |
| 8 | 402 [387, 416] | 6.52 [6.34, 6.69] | 0.223 [0.214, 0.232] |

On Cranfield cluster pruning did much worse than champion lists at the same cost. Searching one group found about two of the true top ten. Searching eight groups, about 400 comparisons, reached the mean average precision that champion lists of 10 reach with 93 documents scored, and champion lists of 50 keep nearly all ten at a similar cost. The quartiles are narrow, so the result does not depend on a lucky or unlucky draw of leaders.

These are measurements on one small collection, not a general ranking of the methods. Two features of Cranfield are relevant, though the experiment does not separate their effects. Its 1,400 abstracts are all on aerodynamics, so the groups formed around random leaders are likely not well separated by subject, which is the opposite of the dense, distinct regions that justify random leaders. And its queries are sentences with a median of 11 terms, so a high-scoring document can lie in a different group from the leader that the query as a whole resembles most. Cluster pruning also differs in kind from the other two shortcuts: at query time it does not use the inverted index at all, only comparisons between vectors. [[inverted-file-indexes-for-vectors|Inverted File Indexes for Vectors]], used for approximate nearest-neighbor search over dense vectors, follow the same plan with the random leaders replaced by [[k-means|k-means]] centroids, and [[benchmarking-vector-indexes|Benchmarking Vector Indexes]] compares such indexes by the same trade-off measured here, recall against the work done per query.

## Terms used on this page

- **Accumulator**: a running total of one document's partial score, created when the document's first posting is read.
- **Term-at-a-time evaluation**: reading the query terms' postings lists one after another, adding each posting's contribution to its document's accumulator.
- **Document-at-a-time evaluation**: advancing all the query terms' postings lists together in docID order and finishing one document's score at each step.
- **Top $K$**: the $K$ documents with the largest scores, the only ones a ranked answer shows.
- **Min-heap**: a tree-shaped array whose root holds its smallest item; of size $K$, it keeps the $K$ largest scores seen, with the $K$-th best at the root.
- **Upper bound (of a term)**: the largest contribution a term can make to any document's score, stored so that documents that cannot reach the top $K$ can be skipped.
- **Safe** and **inexact** evaluation: a safe method returns exactly the top $K$ that scoring every document would; an inexact one returns $K$ documents likely to be among them.
- **Index elimination**, **champion list**, **static quality ordering**, **impact ordering**, **cluster pruning** (with **leaders** and **followers**) and **tiered index**: the inexact shortcuts, each defined in the section on shortcuts.
- **lnc.btn**, **lnc.ltc**: SMART labels for the weighting of documents and queries; [[tf-idf-variants|Variants of TF-IDF Weighting]] defines the letters.

## Worked problems

The four problems are the site's own, posed on the running example (four documents, the query `best car insurance` and its postings above) and on the Cranfield figures. Their numbers are computed by `tools/experiments/vsm/running_example.py` and `tools/experiments/vsm/cranfield_elimination.py`.

**Problem 1 (term at a time).** Score the running example for the query `auto insurance` with the page's `cosine_score` (lnc.btn), showing the accumulators after each postings list.

*Solution.* The ranking is $d_3$ (0.379), $d_1$ (0.174), $d_2$ (0.127), and $d_4$ never receives an accumulator. The postings lists are auto: $(d_2, 1), (d_3, 3)$ and insurance: $(d_1, 1), (d_3, 2)$. Both terms occur in two of the four documents, so both query weights are $\log_{10}(4/2) = 0.301$. Each posting adds $(1 + \log_{10} \mathit{tf}) \times 0.301$, rounded to three decimals:

| After the list of | $d_1$ | $d_2$ | $d_3$ |
|---|---|---|---|
| auto | | 1 × 0.301 = 0.301 | 1.477 × 0.301 = 0.445 |
| insurance | 1 × 0.301 = 0.301 | 0.301 | 0.445 + 1.301 × 0.301 = 0.836 |
| ÷ length | 0.301 / 1.732 = 0.174 | 0.301 / 2.362 = 0.127 | 0.836 / 2.208 = 0.379 |

Four postings are read and three accumulators created. The headline and the car review have the same accumulated dot product, 0.301, each from one occurrence of one query term. Dividing by the lengths separates them: the headline's three terms give it the shorter vector.

**Problem 2 (document at a time).** Evaluate the same query, `auto insurance`, document at a time with $K = 1$, showing the heap after each step.

*Solution.* The heap ends holding $d_3$ with 0.379, after one push, one discard and one replacement. The two cursors start at $d_2$ (auto) and $d_1$ (insurance), and at each step the cursors on the smallest docID advance:

| Step | Document | Postings read | Score | Heap action | Heap after |
|---|---|---|---|---|---|
| 1 | $d_1$ | insurance | 0.174 | push | $d_1$ 0.174 |
| 2 | $d_2$ | auto | 0.127 | 0.127 < 0.174: discard | $d_1$ 0.174 |
| 3 | $d_3$ | auto, insurance | 0.379 | 0.379 > 0.174: replace $d_1$ | $d_3$ 0.379 |

Both lists are then exhausted. The document $d_4$ is in neither list, so no cursor ever points at it. The scores equal those of Problem 1, and the state held at any moment is one scored document and two cursors, against three accumulators term at a time.

**Problem 3 (heap work on Cranfield).** A Cranfield query creates a median of 1,027 accumulators. If their scores reach a heap of $K = 10$ in random order, find the expected number that replace the root, and compare it with a full sort.

*Solution.* About 46 of the 1,027 scores change the heap. By the proposition on heap replacements the expected number is $K(H_J - H_K) = 10\,(H_{1027} - H_{10}) = 45.8$, and the approximation $K \ln(J/K) = 10 \ln 102.7$ gives 46.3. The other 971 or so scores, after the first ten, cost one comparison each. Each replacement moves an entry down a heap of 10, at most $\lfloor \log_2 10 \rfloor = 3$ levels. A full sort of 1,027 scores takes about $\log_2 1027 \approx 10$ comparisons per score. The saving is smaller than for a million scores, because $J/K$ is only about a hundred.

**Problem 4 (a champion list that misses the best document).** For the running example and the query `best car insurance`, build champion lists of $r = 1$ and of $r = 2$ documents per term from the lnc weights, and find the top $K = 2$ each returns.

*Solution.* With $r = 1$ the method returns $d_3$ and $d_2$ and misses $d_1$, the true first result. With $r = 2$ it returns the exact top two, $d_1$ and $d_3$. The lnc weight of a term in a document is $(1 + \log_{10} \mathit{tf})$ divided by the document's length, rounded here to three decimals:

| Term | Weights by document | Champion list, $r = 1$ | Champion list, $r = 2$ |
|---|---|---|---|
| best | $d_2$ 0.551, $d_3$ 0.453, $d_4$ 0.443 | $d_2$ | $d_2$, $d_3$ |
| car | $d_2$ 0.719, $d_1$ 0.577, $d_4$ 0.503 | $d_2$ | $d_2$, $d_1$ |
| insurance | $d_3$ 0.589, $d_1$ 0.577 | $d_3$ | $d_3$, $d_1$ |

With $r = 1$ the union of the lists is $\{d_2, d_3\}$. Their exact scores are 0.159 and 0.234 (the term-at-a-time trace of the running example), so the result is $d_3$, $d_2$. The headline $d_1$ has the highest exact score, 0.246, but it is second for *car* and second for *insurance* and so on no list: it wins by matching two terms moderately well, not one term best. With $r = 2$ the union is $\{d_1, d_2, d_3\}$, which contains both of the true top two, and scoring them gives $d_1$ (0.246) and $d_3$ (0.234). Champion lists judge a document one term at a time, and a document whose strength is spread over several terms can fall through.

## Exact where a bound proves it, measured where it does not

A ranked answer needs the order of the top $K$, not every score, and every saving of query-time work on this page either moves query-independent work to indexing time or leaves work undone. Some of the work left undone is provably irrelevant: products with a zero factor, the division by the query's length, the sorting of scores below the $K$-th, and documents whose upper bound cannot reach the $K$-th score found so far. Skipping it changes nothing, which is why CosineScore, the heap, MaxScore and WAND return exactly what scoring every document would. The rest is skipped on an expectation: that low-IDF terms add little, that a document good for a query is among the heaviest for one of its terms, that it lies near the leader the query resembles. Those are bets, and the running example and Cranfield priced them: skipping terms below IDF 0.5 and champion lists of 50 each lost 0.007 of mean average precision, champion lists of one document per term lost the running example's best document, and cluster pruning that searched one group found about two of the true top ten. Term-at-a-time and document-at-a-time evaluation are not among the savings; they add the same products in different orders and differ in memory and in how they read the lists.

[[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] proves when skipping by bounds is safe and what a raised threshold gives up. [[implementing-bm25|Implementing BM25]] runs the same accumulator loop with BM25 and measures document-at-a-time evaluation with exact bounds on Cranfield. [[tf-idf-variants|Variants of TF-IDF Weighting]] explains the SMART letters behind lnc.btn and lnc.ltc and compares the weightings. [[inverted-file-indexes-for-vectors|Inverted File Indexes for Vectors]] measures what replacing cluster pruning's random leaders with k-means centroids is worth.

## References

- Broder, A. Z., Carmel, D., Herscovici, M., Soffer, A., and Zien, J. (2003). Efficient query evaluation using a two-level retrieval process. In *Proceedings of CIKM 2003*, 426–434. Abstract only.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §5.7 (pp. 165–178) and chapter 5, References and Further Reading (p. 183). Addison-Wesley. Authors' PDF edition; page numbers follow it.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §6.3.3 (pp. 124–126), §7.1 (pp. 135–142) and §7.2.1 (pp. 143–144). Cambridge University Press. Online edition (2009); page numbers follow it.
- Turtle, H., and Flood, J. (1995). Query evaluation: Strategies and optimizations. *Information Processing and Management*, 31(6), 831–850. Cited from Croft, Metzler and Strohman (2010) and Zobel and Moffat (2006).
- Zobel, J., and Moffat, A. (2006). Inverted files for text search engines. *ACM Computing Surveys*, 38(2), article 6, §3 (pp. 10–11), §9 (pp. 24–26), §10 (pp. 27–28) and §13 (pp. 44–45).
