---
title: Implementing BM25
summary: A tested implementation of BM25 over an inverted index. What to precompute at indexing time, scoring with accumulators traced step by step, document-at-a-time scoring with upper bounds, a hand-checked example on the four Arctic sentences, the effect of k1 and b on Cranfield, the variants that different systems compute under the same name, and an experiment showing how much the variants matter.
tags: information retrieval, BM25, implementation, Python
topic: probabilistic-retrieval
---

Query 185's average precision of 0.784, and every other BM25 number in this unit, came from scoring Cranfield's 1,400 abstracts thousands of times over. A typical Cranfield query has about twelve terms and touches about two thousand postings. How should the scoring be organized so that it stays cheap? And when two systems both report "BM25", are they computing the same thing?

[[okapi-bm25|BM25]] is a short formula, and a working implementation is about thirty lines. The decisions that matter are what to compute in advance, so that query time involves only a few multiplications per posting, and which of several slightly different versions of the formula to compute. Systems that all claim to use "BM25" differ in their IDF, in whether they include a constant factor, in how they store document lengths, and in how they treat repeated query terms.

Here is the route. First we give a compact implementation and trace it by hand on the course's four Arctic sentences. Then we show how a document-at-a-time evaluation skips most of the work while returning the same top results. Finally we measure on Cranfield how $k_1$ and $b$ affect effectiveness, and how much the variants matter. The article assumes the formula above and the accumulator method of [[computing-vector-scores|computing vector scores]].

## What to precompute

The BM25 score of document $d$ for query $q$ is

$$\sum_{t \in q} \mathrm{IDF}(t) \cdot \frac{\mathit{tf}_{t,d}\,(k_1 + 1)}{\mathit{tf}_{t,d} + K_d}, \qquad K_d = k_1 \left(1 - b + b\, \frac{L_d}{L_{\mathrm{avg}}}\right).$$

Here $\mathit{tf}_{t,d}$ is the number of times term $t$ occurs in $d$, $L_d$ is the document's length, and $L_{\mathrm{avg}}$ the average length over the collection. Two parts of this do not depend on the query:

- $\mathrm{IDF}(t)$ depends only on the term and the collection, so it can be stored in the dictionary with each term.
- $K_d$ depends only on the document's length, the average length, and the parameters, so it can be stored in an array indexed by document.

Precomputing both leaves a single expression to evaluate for each posting $(d, \mathit{tf})$ of each query term: one addition, one multiplication by the IDF, and one division. The postings must store term frequencies. An index built only for [[boolean-retrieval|Boolean retrieval]] need not (see [[inverted-index|the inverted index]]).

Three quantities are easy to get subtly wrong:

- **Document length** $L_d$ is the number of tokens after analysis (stop words removed, if the index removes them). It is not the number of distinct terms, and not the length of the raw text. Whatever the definition, $L_{\mathrm{avg}}$ must use the same one.
- **Document frequency** $\mathit{df}$ is the length of the term's postings list: the number of documents containing the term, not its total number of occurrences.
- **Both are collection statistics.** When documents are added or deleted, $N$, $\mathit{df}$, and $L_{\mathrm{avg}}$ change, and with them every IDF and every $K_d$. Real systems recompute them periodically, or compute them per index segment and accept small inconsistencies.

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

The scoring loop is the term-at-a-time accumulator method of [[computing-vector-scores|computing vector scores]], with the BM25 term weight in place of the cosine contribution. The IDF uses Lucene's form, which is never negative (see [[okapi-bm25|Okapi BM25]]). Thirty lines are easy to get wrong, so the next step is to run them on something small enough to check by hand.

## A hand-checked example: the Arctic sentences

The four Arctic sentences have followed the course from the [[search-engine-architecture|architecture article]] through [[inverted-index|the inverted index]] to [[computing-vector-scores|computing vector scores]]:

1. Arctic sea ice is declining as the climate warms.
2. A warming climate threatens Arctic seabirds and their food.
3. Climate models predict warmer winters in Europe.
4. Seabirds of the Arctic: a field guide.

They are analyzed exactly as in those articles: lowercased, split into runs of letters, the eight-word [[stop-words|stop list]] removed, and stemmed with the original [[porter-stemmer|Porter algorithm]]. The query is `arctic climate warming`, which analyzes to *arctic*, *climat* and *warm*. The parameters are $k_1 = 1.2$ and $b = 0.75$. The documents become:

| Document | Terms | Length $L_d$ |
|---|---|---|
| 1 | arctic sea ic declin climat warm | 6 |
| 2 | warm climat threaten arctic seabird food | 6 |
| 3 | climat model predict warmer winter europ | 6 |
| 4 | seabird arctic field guid | 4 |

Document 3 does not match *warm*: as the architecture article noted, the Porter rules leave *warmer* unchanged.

### Step 1: what the index stores

Building the index produces, for the three query terms, these postings lists of (document, term frequency) pairs, with the IDF stored beside each term:

| Term | df | IDF | Postings |
|---|---|---|---|
| arctic | 3 | $\ln(1 + 1.5/3.5) = 0.3567$ | (1, 1), (2, 1), (4, 1) |
| climat | 3 | $\ln(1 + 1.5/3.5) = 0.3567$ | (1, 1), (2, 1), (3, 1) |
| warm | 2 | $\ln(1 + 2.5/2.5) = 0.6931$ | (1, 1), (2, 1) |

The average length is $(6 + 6 + 6 + 4)/4 = 5.5$, so the stored normalizers are

$$K_d = 1.2\left(0.25 + 0.75 \times \frac{L_d}{5.5}\right) = \begin{cases} 1.2818 & L_d = 6 \ (\text{documents 1, 2, 3}) \\ 0.9545 & L_d = 4 \ (\text{document 4}). \end{cases}$$

Every term occurs once where it occurs, so its frequency factor is $\frac{1 \times 2.2}{1 + K_d}$: 0.9641 for the three longer documents and 1.1256 for document 4. Values are rounded to four decimals, and each product below is computed before rounding.

### Step 2: accumulators, term at a time

The search processes one query term at a time. It walks the term's postings list and adds each document's contribution to that document's accumulator. Accumulators are created on first touch, so a document that contains no query term never gets one.

| After processing | Doc 1 | Doc 2 | Doc 3 | Doc 4 |
|---|---|---|---|---|
| *arctic* | $0.3567 \times 0.9641 = 0.3439$ | 0.3439 | | $0.3567 \times 1.1256 = 0.4015$ |
| *climat* | 0.6878 | 0.6878 | 0.3439 | 0.4015 |
| *warm* | $0.6878 + 0.6931 \times 0.9641 = 1.3561$ | 1.3561 | 0.3439 | 0.4015 |

**Check your understanding.** Documents 3 and 4 each match one query term, and the two terms have the same IDF. Under cosine scoring, document 4 ranked higher because it is shorter. Do these scores agree?

They do, by a different mechanism. Cosine divides the whole score by the document's vector length. Here, instead, document 4's four tokens give it a smaller $K_d$, so one occurrence earns a larger share of the saturation curve: 1.1256 of the possible 2.2, against 0.9641. The final step selects the $k$ largest accumulators:

| Rank | Document | Terms matched | Score |
|---|---|---|---|
| 1 | 1 | arctic, climat, warm | $(0.3567 + 0.3567 + 0.6931) \times 0.9641 = 1.3561$ |
| 1 | 2 | arctic, climat, warm | 1.3561 |
| 3 | 4 | arctic | $0.3567 \times 1.1256 = 0.4015$ |
| 4 | 3 | climat | $0.3567 \times 0.9641 = 0.3439$ |

The `BM25Index` class above returns exactly these scores (`tools/experiments/cranfield/bm25_impl.py` runs it on the same documents). Documents 1 and 2 stay tied, as they did under cosine scoring, because they match the same terms and have the same length.

## Document at a time, with upper bounds

Term-at-a-time scoring needs an accumulator for every document that contains any query term. It also cannot know any document's final score until the last list is read. The alternative, described in [[computing-vector-scores|computing vector scores]], is **document-at-a-time** evaluation. It opens every query term's postings list, advances through them together in document order, and finishes each document's score when its turn comes. Only the current top $k$ needs to be kept.

Here is the idea in one sentence: a document that cannot beat the weakest of the current top $k$ need not be scored. Saturation makes that check possible, because it bounds each term's contribution. Since $\frac{\mathit{tf}\,(k_1 + 1)}{\mathit{tf} + K_d} < k_1 + 1$ for any frequency, no document can get more than $(k_1 + 1)\,\mathrm{IDF}(t)$ from term $t$. A tighter bound is the largest contribution that actually occurs in the term's postings list, which can be computed once at indexing time.

Once the top $k$ is full, its smallest score is a **threshold** $\theta$. A document's bound is the sum of the bounds of the terms it contains. If that bound does not exceed $\theta$, the document cannot enter the top $k$ and need not be scored. This is the principle behind the MaxScore and WAND algorithms (see [[search-at-scale|search at scale]]).

### The example, with $k = 1$

With the bound $(k_1 + 1)\,\mathrm{IDF}$, *arctic* and *climat* can each contribute at most $2.2 \times 0.3567 = 0.7847$, and *warm* at most $2.2 \times 0.6931 = 1.5249$. Walking the documents in order, keeping only the best one:

| Document | Terms present | Bound | Threshold $\theta$ | Action | Score |
|---|---|---|---|---|---|
| 1 | arctic, climat, warm | 3.0943 | 0 | score it | 1.3561, becomes the top 1 |
| 2 | arctic, climat, warm | 3.0943 | 1.3561 | score it | 1.3561, not better |
| 3 | climat | 0.7847 | 1.3561 | skip: bound $\le \theta$ | not computed |
| 4 | arctic | 0.7847 | 1.3561 | skip: bound $\le \theta$ | not computed |

Documents 3 and 4 are never scored, and the answer is the same as before (document 2 only ties document 1, so the first one found stays). On four documents the saving is two scores; on a real collection it is most of the work.

### How much it saves on Cranfield

The Cranfield collection has 1,400 documents, and its queries are long natural-language questions, averaging 11.9 analyzed terms. Term at a time, a query touches on average 2,176 postings and creates 969 accumulators (median 1,027, maximum 1,359). So most queries score most of the collection.

A document-at-a-time evaluation in the style of MaxScore, with exact per-term bounds and $k = 10$, works as follows:

1. Sort the query terms by bound, smallest first.
2. Call the longest run of smallest-bound terms whose bounds add up to no more than $\theta$ the **non-essential** terms. A document containing only those cannot reach $\theta$. So candidates are drawn only from the postings of the other, **essential** terms.
3. For each candidate, add the essential terms' contributions. Then add the non-essential ones in decreasing order of bound, stopping as soon as the partial score plus the remaining bounds falls to $\theta$ or below.
4. As the top 10 fills and $\theta$ rises, more terms become non-essential.

Pruning cannot change the top 10 when the bounds are true bounds: a skipped document's score is at most its bound, which is at most $\theta$. Across the 225 queries, the pruned evaluation returned the same top 10, in the same order, as exhaustive scoring for every query. It considered 510 candidate documents per query on average and completed the score of 89. That is 9.2 percent of the documents that term-at-a-time scoring scored in full. The saving grows with collection size. The threshold for the top 10 rises as more good documents are seen, while the number of documents that can beat it stays small.

Speed is half the story; the other half is what the parameters do to the ranking.

## The effect of $k_1$ and $b$

The defaults $k_1 = 1.2$ and $b = 0.75$ are a starting point. Running the implementation over a grid of values on all 225 Cranfield queries, with the setup of [[comparing-ranking-models|comparing ranking models]], shows how much each parameter matters:

{{figure: parameter-grid.svg | Mean average precision of BM25 on all 225 Cranfield queries for each combination of k1 (rows) and b (columns). The bottom row, k1 = 0, ignores term frequency and is the same for every b. Notice how effectiveness rises steeply away from k1 = 0 and b = 0, then flattens into a broad plateau: the default (solid box, 0.307) is within 0.01 of the best value in the grid (dashed box, 0.316 at k1 = 6, b = 0.75).}}

Reading the grid row by row and column by column:

- **$k_1 = 0$ discards term frequency.** The frequency factor becomes $\mathit{tf}/\mathit{tf} = 1$ for any document containing the term. BM25 then reduces to a sum of IDFs over matching terms, a binary model much like the [[binary-independence-model|BIM]] without relevance information. Its MAP, 0.225, is close to the BIM's 0.220. Every larger $k_1$ does better: term frequency is worth about 0.08 in MAP here.
- **$b = 0$ discards length normalization.** At $k_1 = 1.2$, MAP falls from 0.307 to 0.271. Cranfield's abstracts vary in length by a factor of more than ten, and without normalization the long ones win too often.
- **$b = 1$ normalizes fully** and costs a little (0.303 at $k_1 = 1.2$). Full normalization treats all of a long document's length as verbosity. Yet some long abstracts are long because they cover more, as the [[okapi-bm25|BM25 article]] explains.
- **The plateau is broad.** Every combination with $k_1$ between 1.2 and 6 and $b$ between 0.5 and 0.9 lies between 0.301 and 0.316. Larger $k_1$ lets the score keep growing with term frequency for longer before it saturates, and it helps slightly on this collection.

Measured by nDCG at 10, the picture is the same: 0.368 at the defaults and 0.380 at the best grid point ($k_1 = 6$, $b = 0.5$). Values are rounded to three decimals. This grid was evaluated on all the queries, so its best point is an optimistic estimate of what tuning would achieve on new queries. The [[comparing-ranking-models|comparison article]] tunes on half the queries and tests on the other half, and finds a gain of 0.003.

Within the plateau, then, the parameters matter little. Does the exact form of the formula matter more?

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

Removing the constant factor changes nothing, as expected. Only the original IDF makes a measurable difference, and it is small. On Cranfield only one term, *flow*, occurs in more than half the documents. Its negative weight penalizes documents about the collection's most common subject. On collections where stop-word removal is light, more terms cross the halfway point and the effect can grow. Counting repeated query terms twice, which matters for 66 of the 225 queries, makes no meaningful difference.

**Check your understanding.** In the Arctic sentences, *arctic* and *climat* each occur in three of the four documents, and *warm* in two. What would the original RSJ IDF do to the query `arctic climate warming`?

It would reverse the ranking. The original IDF of *arctic* and *climat* is $\ln(1.5/3.5) = -0.8473$, and that of *warm* is $\ln(2.5/2.5) = 0$. Every matching document scores below zero: document 3 −0.8169, document 4 −0.9537, and documents 1 and 2 −1.6338 each. The two documents that match every query word come last, and a document matching none would beat all four. A tiny collection makes the effect extreme; Lucene's added 1 prevents it.

## Scaling up

The implementation above keeps everything in memory and scores every document that contains any query term. Production systems change three things:

1. **Compressed postings on disk**, decoded as they are read (see [[index-compression|index compression]]).
2. **Document-at-a-time evaluation with dynamic pruning**, as traced above. Methods such as WAND go further than the simple bound check. They use the bounds to jump over long stretches of postings lists without decoding them (see [[computing-vector-scores|computing vector scores]] and [[search-at-scale|search at scale]]).
3. **Precomputed impacts.** Some systems store, in place of the term frequency, the term's entire contribution to the document's score, quantized to a few bits. Scoring then becomes pure addition, at the cost of fixing $k_1$ and $b$ at indexing time. This site's search box does the same for its instant results: the server precomputes each term's [[bm25f|BM25F]] contribution to each article, and the browser only adds.

For research, toolkits such as Anserini (Yang, Fang, and Lin, 2017), built on Lucene, and its Python interface Pyserini provide BM25 with documented settings and published baselines on standard collections. That makes results reproducible.

## What we have learned

The formula is cheap because almost everything in it can be computed before the query arrives: the IDF in the dictionary, $K_d$ in an array, and three operations per posting. On the Arctic sentences the implementation reproduced the hand calculation exactly. Bounding each term's contribution let a document-at-a-time pass skip two of the four documents; on Cranfield it completed 9.2 percent as many scores as exhaustive scoring, with the same top 10. The parameters sit on a broad plateau, and the variants differ little in effectiveness, though enough to break reproducibility.

All of this measured one model against itself. How does it compare with Boolean retrieval, TF-IDF and the BIM on the same collection? [[comparing-ranking-models|Comparing ranking models]] runs all four and tests whether the differences are real.

## References

- Kamphuis, C., de Vries, A. P., Boytsov, L., and Lin, J. (2020). Which BM25 do you mean? A large-scale reproducibility study of scoring variants. In *Proceedings of ECIR 2020*, 28–34.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Yang, P., Fang, H., and Lin, J. (2017). Anserini: Enabling the use of Lucene for information retrieval research. In *Proceedings of SIGIR 2017*, 1253–1256.
