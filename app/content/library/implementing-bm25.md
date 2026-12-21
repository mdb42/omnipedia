---
title: Implementing BM25
summary: How BM25 is computed over an inverted index, and what two systems that both report "BM25" actually share. What to store at indexing time, a tested Python class traced by hand on the four Arctic sentences, document-at-a-time scoring with upper bounds measured on Cranfield, the effect of k1 and b over a grid, the variants (IDF, the constant factor, stored lengths, repeated query terms) in Robertson and Zaragoza, Kamphuis and coauthors, Lucene 10.6.1 and rank_bm25 0.2.2, measured on Cranfield, and the same design in this site's search. Four worked problems on scoring, bounds, saturation and updating an index.
tags: information retrieval, BM25, implementation, Python
parent: probabilistic-retrieval
---

With each term's IDF and each document's length normalizer stored in advance, [[okapi-bm25|BM25]] costs a few arithmetic operations per posting; a 31-line Python class reproduces a hand calculation on four Arctic sentences exactly. On Cranfield (1,400 abstracts, 225 queries), simplified MaxScore with exact term bounds returned exhaustive scoring's top 10 for every query while completing 9.2 percent as many scores, a share that fell at each doubling of the collection. The defaults $k_1 = 1.2$, $b = 0.75$ give mean average precision 0.307, within 0.01 of the grid's best, 0.316, tuned on the test queries. Of four variants sharing the name, only the original Robertson–Spärck Jones IDF changed Cranfield MAP by more than 0.001 (−0.0046; $p = 0.048$, weak evidence across four tests). Limits: one small collection; work counted, not timed.

Every Cranfield experiment in this part of the collection ranks the same 1,400 abstracts again and again. The grid of $k_1$ and $b$ on this page alone ranks them for 225 queries at 132 settings, 29,700 rankings in all. A Cranfield query has about twelve terms after analysis and reaches, on average, 2,176 postings. Each ranking has to be cheap, and it has to compute the same function that other systems mean when they report "BM25". On the Robust04 collection, with the same index and the same parameters, Kamphuis, de Vries, Boytsov and Lin (2020, Table 2) measured an average precision of 0.2526 for the original formulation and 0.2531 for Lucene's: close, but not the same number.

An **implementation** of BM25 is the formula plus the decisions the formula leaves open. Some are about speed: which quantities are computed once, when a document is indexed, and which for every query. Others change the scores themselves: the form of the IDF, a constant factor in the numerator, how exactly document lengths are stored, and how a term repeated in the query is counted. Evaluation measures have the same structure, a formula plus conventions, as [[implementing-evaluation-measures|Implementing Evaluation Measures]] shows for trec_eval; here the conventions sit inside the ranking function.

This page assumes the formula and its parts as [[okapi-bm25|Okapi BM25]] derives them, the [[inverted-index|inverted index]], and the accumulators, top-$k$ heap and document-at-a-time evaluation of [[computing-vector-scores|Computing Vector Scores]]. It is the home of the design of a BM25 implementation (what to store and when), of BM25 traced on the four Arctic sentences, of upper-bound pruning measured on Cranfield, of the $k_1 \times b$ grid on Cranfield, and of the variants that share the name, compared in source code and measured on Cranfield. It follows Robertson and Zaragoza (2009, §§3.4.5–3.5.1), Kamphuis and coauthors (2020), and the source of Lucene 10.6.1, read on 20 December 2026. The numbers come from `tools/experiments/cranfield/bm25_impl.py` (the Arctic trace, pruning, the grid, the check against this site's code and the worked problems) and `bm25var.py` (the variants), and the figure from `tools/figures/implementing-bm25.py`.

## What a BM25 index stores before any query

The BM25 score of document $d$ for query $q$ is

$$\sum_{t \in q} \mathrm{IDF}(t) \cdot \frac{\mathit{tf}_{t,d}\,(k_1 + 1)}{\mathit{tf}_{t,d} + K_d}, \qquad K_d = k_1 \left(1 - b + b\, \frac{L_d}{L_{\mathrm{avg}}}\right).$$

Here $\mathit{tf}_{t,d}$ is the number of times term $t$ occurs in $d$, $L_d$ is the document's length, $L_{\mathrm{avg}}$ the average length over the collection, and $k_1$ and $b$ are the two parameters. The factor in brackets in $K_d$ is the length factor that [[okapi-bm25|Okapi BM25]] calls $B$; $K_d$ is $k_1 B$, and this page calls it the document's **normalizer**. Two parts of the score do not depend on the query. $\mathrm{IDF}(t)$ depends only on the term and the collection, so it can be stored in the dictionary beside the term. $K_d$ depends only on the document's length, the average length and the parameters, so it can be stored in an array indexed by document.

With both stored, each posting $(d, \mathit{tf})$ of a query term costs one addition ($\mathit{tf} + K_d$), one division, the multiplications by $k_1 + 1$ and by the stored IDF, and one addition into the document's running score. Storing $\mathrm{IDF}(t)\,(k_1 + 1)$ in place of the IDF would save one of the multiplications. The postings must hold term frequencies; an index built only for [[boolean-retrieval|Boolean retrieval]] need not.

Three of the stored quantities are easy to get subtly wrong.

**Document length.** Robertson and Zaragoza (2009, §3.4.5, p. 359) define $L_d$ as the sum of the document's term frequencies, the number of tokens, and $L_{\mathrm{avg}}$ as its average over the collection. Because length enters only through the ratio $L_d / L_{\mathrm{avg}}$, they write that the definition "is not critical": the number of characters, the number of words before parsing or even the number of distinct terms would give "very similar results". What the ratio does need is that $L_d$ and $L_{\mathrm{avg}}$ use the same definition. This page and its scripts count tokens after analysis, with stop words removed.

**Document frequency.** $\mathit{df}$ is the length of the term's postings list, the number of documents that contain the term, not its total number of occurrences.

**Both are collection statistics.** When a document is added or deleted, $N$, the document frequencies and $L_{\mathrm{avg}}$ change, and with them every IDF and every $K_d$, including those of documents that did not change; Problem 4 below works one case. An index that stores IDF and $K_d$ must recompute them, or score with stale values. Lucene takes the other side of this trade. In release 10.6.1 its `BM25Similarity` stores only an encoded length for each document; it computes the IDF from the collection statistics, and a table of 256 normalizers (stored as reciprocals) from $k_1$, $b$ and the average length, each time a query term is prepared for scoring (methods `idfExplain` and `scorer`). The IDF and normalizers then follow the index as the searcher last opened it, including deleted documents until their segments are merged away (`CollectionStatistics`: values "may include statistics on deleted documents that have not yet been merged away"), and $k_1$ and $b$ can change without reindexing.

## A BM25 class in 31 lines

The class below builds postings with term frequencies, stores the normalizers and IDFs, and scores term at a time.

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

The scoring loop is the term-at-a-time accumulator method of [[computing-vector-scores|Computing Vector Scores]], with the BM25 term weight in place of the cosine contribution. A term repeated in the query is scored once for each occurrence. The IDF is Lucene's form, $\ln\bigl(1 + (N - \mathit{df} + 0.5)/(\mathit{df} + 0.5)\bigr)$, which is never negative, because the argument of the logarithm is always greater than 1; [[okapi-bm25|Okapi BM25]] compares it with the original form. Because the class stores $K_d$, it fixes $k_1$ and $b$ when the index is built: changing either means recomputing the array, which Lucene's design avoids.

## The four Arctic sentences scored with BM25

The four Arctic sentences of [[search-engine-architecture|The Architecture of a Search Engine]] are small enough to score by hand:

1. Arctic sea ice is declining as the climate warms.
2. A warming climate threatens Arctic seabirds and their food.
3. Climate models predict warmer winters in Europe.
4. Seabirds of the Arctic: a field guide.

They are analyzed as on that page and in [[inverted-index|The Inverted Index]]: lowercased, split into runs of letters, the eight-word [[stop-words|stop list]] removed, and stemmed with the original [[porter-stemmer|Porter algorithm]]. The query is `arctic climate warming`, which analyzes to *arctic*, *climat* and *warm*. The parameters are $k_1 = 1.2$ and $b = 0.75$. The documents become:

| Document | Terms | Length $L_d$ |
|---|---|---|
| 1 | arctic sea ic declin climat warm | 6 |
| 2 | warm climat threaten arctic seabird food | 6 |
| 3 | climat model predict warmer winter europ | 6 |
| 4 | seabird arctic field guid | 4 |

Document 3 does not match *warm*, because the Porter rules leave *warmer* unchanged ([[search-engine-architecture|The Architecture of a Search Engine]] traces this).

### Step 1: the postings, IDFs and normalizers

For the three query terms the index holds these postings lists of (document, term frequency) pairs, with the IDF stored beside each term:

| Term | df | IDF | Postings |
|---|---|---|---|
| arctic | 3 | $\ln(1 + 1.5/3.5) = 0.3567$ | (1, 1), (2, 1), (4, 1) |
| climat | 3 | $\ln(1 + 1.5/3.5) = 0.3567$ | (1, 1), (2, 1), (3, 1) |
| warm | 2 | $\ln(1 + 2.5/2.5) = 0.6931$ | (1, 1), (2, 1) |

The average length is $(6 + 6 + 6 + 4)/4 = 5.5$, so the stored normalizers are

$$K_d = 1.2\left(0.25 + 0.75 \times \frac{L_d}{5.5}\right) = \begin{cases} 1.2818 & L_d = 6 \ (\text{documents 1, 2, 3}) \\ 0.9545 & L_d = 4 \ (\text{document 4}). \end{cases}$$

Every term occurs once where it occurs, so its **frequency factor**, the fraction $\mathit{tf}\,(k_1 + 1)/(\mathit{tf} + K_d)$, is $\frac{1 \times 2.2}{1 + K_d}$: 0.9641 for the three six-token documents and 1.1256 for document 4. Values are rounded to four decimals, and each product below is computed before rounding.

### Step 2: accumulators, term at a time

The search processes one query term at a time. It walks the term's postings list and adds each document's contribution to that document's **accumulator**, its running score. Accumulators are created on first touch, so a document that contains no query term never gets one.

| After processing | Doc 1 | Doc 2 | Doc 3 | Doc 4 |
|---|---|---|---|---|
| *arctic* | $0.3567 \times 0.9641 = 0.3439$ | 0.3439 | | $0.3567 \times 1.1256 = 0.4015$ |
| *climat* | 0.6878 | 0.6878 | 0.3439 | 0.4015 |
| *warm* | $0.6878 + 0.6931 \times 0.9641 = 1.3561$ | 1.3561 | 0.3439 | 0.4015 |

**Example (the same order as cosine, by a different mechanism).** BM25 and cosine scoring both rank document 4 above document 3, though each matches one query term and the two terms have the same IDF. Cosine scoring divides the whole score by the document's vector length, and document 4's is the smaller ([[computing-vector-scores|Computing Vector Scores]]). BM25 divides nothing by length after the fact. Document 4's four tokens give it a smaller $K_d$, so one occurrence earns a larger share of the frequency factor's limit $k_1 + 1 = 2.2$: 1.1256 against 0.9641. The final step selects the $k$ largest accumulators:

| Rank | Document | Terms matched | Score |
|---|---|---|---|
| 1 | 1 | arctic, climat, warm | $(0.3567 + 0.3567 + 0.6931) \times 0.9641 = 1.3561$ |
| 1 | 2 | arctic, climat, warm | 1.3561 |
| 3 | 4 | arctic | $0.3567 \times 1.1256 = 0.4015$ |
| 4 | 3 | climat | $0.3567 \times 0.9641 = 0.3439$ |

The `BM25Index` class returns exactly these scores: `bm25_impl.py` runs it on the same documents and asserts that its scores equal the step-by-step trace and the hand-calculated values above, to four decimals. Documents 1 and 2 stay tied, as they did under cosine scoring, because they match the same terms and have the same length.

## Skipping documents with upper bounds

Term-at-a-time scoring keeps an accumulator for every document that contains any query term, and it knows no document's final score until the last list is read. **Document-at-a-time** evaluation, described in [[computing-vector-scores|Computing Vector Scores]], opens every query term's postings list, advances through them together in document order, and finishes each document's score when its turn comes. Only the current top $k$ needs to be kept.

That order allows a shortcut: a document that cannot beat the weakest of the current top $k$ need not be scored. BM25's saturation makes the test possible, because it bounds each term's contribution. For $k_1 > 0$, a document of positive length and any frequency, $\frac{\mathit{tf}\,(k_1 + 1)}{\mathit{tf} + K_d} < k_1 + 1$, so no document can get more than $(k_1 + 1)\,\mathrm{IDF}(t)$ from term $t$. A tighter **upper bound** $U_t$ is the largest contribution that actually occurs in the term's postings list. It is one more number per term to store, and it holds only while the stored statistics do: after documents are added, a stored $U_t$ can fall below a contribution that now occurs, since a term's IDF can rise, as *warm*'s does in Problem 4 below.

Once the top $k$ is full, its smallest score is the **threshold** $\theta$. A document's bound is the sum of the bounds of the query terms it contains. If that bound does not exceed $\theta$, the document cannot enter the top $k$ and need not be scored. This is the idea behind MaxScore and WAND, which [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] states in full and proves safe, ties included; [[search-at-scale|Search at Scale]] places them in a large engine.

### The Arctic query with k = 1

With the bound $(k_1 + 1)\,\mathrm{IDF}$, *arctic* and *climat* can each contribute at most $2.2 \times 0.3567 = 0.7847$, and *warm* at most $2.2 \times 0.6931 = 1.5249$. Walking the documents in order and keeping only the best one:

| Document | Terms present | Bound | Threshold $\theta$ | Action | Score |
|---|---|---|---|---|---|
| 1 | arctic, climat, warm | 3.0943 | 0 | score it | 1.3561, becomes the top 1 |
| 2 | arctic, climat, warm | 3.0943 | 1.3561 | score it | 1.3561, not better |
| 3 | climat | 0.7847 | 1.3561 | skip: bound $\le \theta$ | not computed |
| 4 | arctic | 0.7847 | 1.3561 | skip: bound $\le \theta$ | not computed |

Documents 3 and 4 are never scored, and the answer is the same as exhaustive scoring gives: document 2 only ties document 1, so the document found first stays. On four documents the saving is two scores. On Cranfield, measured below, it is most of the work.

### Upper-bound pruning measured on Cranfield

The Cranfield queries are natural-language questions. Analyzed as for [[comparing-ranking-models|Comparing Ranking Models]] (by `cranexp.py`: lowercase alphanumeric tokens, a 33-word stop list, the original Porter algorithm as implemented in NLTK 3.10.4), they average 11.9 terms that occur in the index, repeats counted. Term at a time, a query reads on average 2,176 postings and creates 969 accumulators (median 1,027, maximum 1,359, of 1,400 abstracts), so most queries score most of the collection.

The script runs a document-at-a-time evaluation in the style of MaxScore, with exact per-term bounds and $k = 10$:

1. Sort the query terms by bound, smallest first. A term repeated in the query has its bound multiplied by its count.
2. Call the longest run of smallest-bound terms whose bounds add up to no more than $\theta$ the **non-essential** terms. A document containing only those cannot exceed $\theta$, so candidates are drawn only from the postings of the other, **essential** terms.
3. For each candidate, add the essential terms' contributions. Then add the non-essential ones in decreasing order of bound, abandoning the document as soon as its partial score plus the bounds still to be added is at most $\theta$.
4. As the top 10 fills and $\theta$ rises, more terms become non-essential.

The script's version is simplified: it tests whether a document is in each list directly, where MaxScore moves a cursor along each list, and it counts documents rather than measuring time.

The pruning cannot change the top 10 when the bounds are true bounds. A document is skipped, or its scoring abandoned, only when its score so far plus the bounds of the terms not yet added is at most $\theta$. Its full score is at most that sum, so it is at most $\theta$, the score of the tenth document already held. The threshold never falls, so the document could not enter the top 10 later either. A document that ties the tenth score exactly is the one case to check. The evaluation visits documents in increasing document number, so every document already held has a smaller number than the one being considered. A skipped document whose score equals $\theta$ therefore loses the tie to every held document with that score, both here and in the exhaustive ranking, which also breaks ties by the smaller document number. A later document can displace a held one only by scoring strictly more than $\theta$, so no tie is resolved differently. The argument assumes exact arithmetic. In floating point the two passes add contributions in different orders, so documents with equal true scores could in principle be ordered differently; on Cranfield no query was affected.

Across the 225 queries, the pruned evaluation returned the same top 10, in the same order, as exhaustive scoring for every query. It considered 510 candidate documents per query on average and completed the score of 89, which is 9.2 percent of the documents that term-at-a-time scoring scored in full.

On Cranfield the saving grows with the size of the collection. The script repeats the comparison on the first 175, 350 and 700 abstracts, with every collection statistic recomputed for the smaller collection:

| Abstracts | Scored exhaustively, per query | Scores completed with pruning | Completed, as a share |
|---|---|---|---|
| 175 | 127.2 | 44.6 | 35.1% |
| 350 | 253.2 | 56.8 | 22.4% |
| 700 | 492.7 | 69.5 | 14.1% |
| 1,400 | 969.3 | 89.2 | 9.2% |

Each doubling of the collection doubled the exhaustive work and added only 12 to 20 completed scores. The top 10 was identical to the exhaustive one for all 225 queries at every size. Our reading of the pattern: the threshold for the top 10 rises as more good documents are seen, while the number of documents able to beat it grows slowly. It is a measurement on nested parts of one small collection, not a law. The saving on another collection depends on its queries and its score distributions, and fewer completed scores need not mean less time: [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] reports a Python WAND that read fewer postings and ran slower than exhaustive evaluation.

## How k1 and b change effectiveness on Cranfield

The defaults $k_1 = 1.2$ and $b = 0.75$ are a starting point; Robertson and Zaragoza (2009, §3.5, pp. 360–361) report that experiments suggest values such as $0.5 < b < 0.8$ and $1.2 < k_1 < 2$ are "reasonably good in many circumstances", and that there is evidence that the optimal values depend on other factors, such as the type of documents or queries. Running the class's formula over a grid of values on all 225 Cranfield queries, with the setup of [[comparing-ranking-models|Comparing Ranking Models]], shows how much each parameter matters on this collection:

{{figure: parameter-grid.svg | Mean average precision of BM25 on all 225 Cranfield queries for each combination of k1 (rows) and b (columns). The bottom row, k1 = 0, ignores term frequency and is the same for every b. Notice how effectiveness rises steeply away from k1 = 0 and b = 0, then flattens into a broad plateau: the default (solid box, 0.307) is within 0.01 of the best value in the grid (dashed box, 0.316 at k1 = 6, b = 0.75).}}

Setting $k_1 = 0$ discards term frequency. The frequency factor becomes $\mathit{tf}/\mathit{tf} = 1$ for any document containing the term, and BM25 reduces to a sum of IDFs over the matching terms, a binary model much like the [[binary-independence-model|Binary Independence Model]] without relevance information. Its MAP, 0.225, is close to the 0.220 that [[comparing-ranking-models|Comparing Ranking Models]] measures for the BIM, whose IDF has a different form. Every larger $k_1$ in the grid does better at every $b$; at the defaults, term frequency is worth about 0.08 in MAP on this collection.

Setting $b = 0$ discards length normalization, and at $k_1 = 1.2$ MAP falls from 0.307 to 0.271. Setting $b = 1$ normalizes fully and costs a little (0.303 at $k_1 = 1.2$). Robertson and Zaragoza (2009, §3.4.5, p. 359) give two hypotheses for why documents differ in length: verbosity, which says to divide counts by length, and scope, an author covering more ground, which says not to; they argue for a mixture, which is what $b$ between 0 and 1 provides. That the small loss at $b = 1$ comes from abstracts that are long because they cover more is our reading, not a measurement.

The plateau is broad. Every combination with $k_1$ between 1.2 and 6 and $b$ between 0.5 and 0.9 lies between 0.301 and 0.316. A larger $k_1$ lets the score keep growing with term frequency for longer before it saturates, and on this collection that helps slightly. Measured by nDCG@10, the picture is the same: 0.368 at the defaults and 0.380 at the best grid point ($k_1 = 6$, $b = 0.5$). Values are rounded to three decimals.

The grid was evaluated on the same queries it is read on, so its best point is an optimistic estimate of what tuning would achieve on new queries. [[comparing-ranking-models|Comparing Ranking Models]] tunes on half the queries and tests on the other half, and finds a gain of 0.003 on the held-out half. Within the plateau, then, the parameters matter little on Cranfield.

## Variants that share the name

Systems that report "BM25" differ in four places: the IDF, a constant factor, the stored document length and repeated query terms. Robertson and Zaragoza (2009, §3.5.1, p. 361) list two of these, the constant factor and repeated query terms, among the differences between published versions, and Kamphuis, de Vries, Boytsov and Lin (2020) measured eight variants.

**The IDF.** The original Robertson–Spärck Jones form, $\ln \frac{N - \mathit{df} + 0.5}{\mathit{df} + 0.5}$, is negative for terms in more than half the collection. Lucene adds 1 inside the logarithm, which keeps it positive; ATIRE uses $\ln(N/\mathit{df})$ (Kamphuis and coauthors, 2020, §2 and Table 1).

**The $(k_1 + 1)$ factor.** It multiplies every term's contribution by the same constant, so, in Robertson and Zaragoza's words, it "does not affect the ranking produced"; it was included to make a single occurrence weigh the same as under the RSJ weight alone (§3.5.1, p. 361). Lucene removed it in version 8.0 (LUCENE-8563 in the 8.0.0 changes). Its migration notes add the condition: ordering is preserved "unless scores are computed from multiple fields using different similarities", where the factor no longer scales every part of a score alike.

**Document length.** Lucene stores each document's length in a single byte. In release 10.6.1, `Similarity.computeNorm` encodes the length with `SmallFloat.intToByte4`, which keeps short lengths exact and rounds longer ones down, keeping about four significant bits, and the scorer looks up one of 256 precomputed normalizers. Documents of somewhat different lengths are therefore normalized identically. Kamphuis and coauthors (2020, §3) found "negligible differences in effectiveness" between this and exact lengths, "contrary to 'popular opinion'", and negligible differences in retrieval time too.

**Repeated query terms.** The original BM25 gave a term's frequency in the query its own saturation, with a constant $k_3$. Robertson and Zaragoza (2009, §3.5.1, p. 361) report that experiments suggested that saturation was "unimportant", leading to a formula linear in the query count: "one could simply treat multiple occurrences of a term in the query as different terms". The `BM25Index` class does that. Lucene's development branch added an optional $k_3$ in March 2026 (pull request 15818); release 10.6.1 does not have it.

Kamphuis and coauthors (2020) implemented eight variants over one shared index (tokenization, stemming and stop words fixed), with $k_1 = 0.9$ and $b = 0.4$, Anserini's defaults, on three TREC newswire collections (Robust04, Core17 and Core18), measuring average precision and precision at 30. An ANOVA and Tukey's HSD found "no significant differences between any variant, on all test collections" (§3). They add that differences due to settings such as the stop list are often larger in the literature, and that "it might still be worthwhile to use a variant of BM25 that avoids negative ranking scores". The variant still matters for reproducibility: two papers reporting "BM25" on the same collection can report different numbers, as Kamphuis and coauthors' Robust04 figures for the original and Lucene forms, 0.2526 and 0.2531, show (Table 2).

Defaults differ between tools as well. The table gives three implementations, each read from its source on 20 December 2026.

| Implementation | IDF | $(k_1 + 1)$ factor | Stored length | Defaults |
|---|---|---|---|---|
| `BM25Index` on this page | $\ln\bigl(1 + \frac{N - \mathit{df} + 0.5}{\mathit{df} + 0.5}\bigr)$ | included | exact token count | $k_1 = 1.2$, $b = 0.75$ |
| Lucene 10.6.1, `BM25Similarity` | the same, with $N$ the number of documents that have the field | omitted | one byte, exact only for short lengths | $k_1 = 1.2$, $b = 0.75$ |
| rank_bm25 0.2.2, `BM25Okapi` | $\ln \frac{N - \mathit{df} + 0.5}{\mathit{df} + 0.5}$, each negative value replaced by $0.25$ times the mean of these IDFs over the vocabulary | included | exact token count | $k_1 = 1.5$, $b = 0.75$ |

Tools built on Lucene may change its defaults. Pyserini's `LuceneSearcher.set_bm25` defaults to $k_1 = 0.9$, $b = 0.4$ in release 2.5.0, the Anserini defaults that Kamphuis and coauthors used. Elasticsearch keeps Lucene's: its reference documentation (current version, accessed 20 December 2026) lists BM25 as the default similarity with $k_1 = 1.2$ and $b = 0.75$.

rank_bm25's floor shows how a repair for negative IDF can bring its own behavior. Only negative values are replaced, so a term in exactly half the documents keeps an IDF of exactly 0. On the four Arctic sentences, with rank_bm25's defaults, the 16 terms of the vocabulary have a mean original IDF of 0.5296, so the floor is $0.25 \times 0.5296 = 0.1324$, positive here (it is negative whenever that mean is). *Arctic* and *climat* (in three of four documents) are raised from −0.8473 to 0.1324, while *warm* (in two of four) stays at 0. The query word *warming* then contributes nothing to any document. Documents 1 and 2 still lead, with 0.2544 each, but only through *arctic* and *climat*; document 4 scores 0.1509 and document 3 0.1272. The floor depends on every term in the vocabulary, so the weight of *arctic* depends on words no query contains. `bm25_impl.py` transcribes `BM25Okapi` in plain Python and asserts these numbers.

### The variants measured on Cranfield

Running four variants against the class's form on the Cranfield collection, with the setup of [[comparing-ranking-models|Comparing Ranking Models]] and $k_1 = 1.2$, $b = 0.75$, gives a similar picture. The $p$ values are from a two-sided paired randomization test over the 225 per-query average precisions, with 20,000 random sign assignments and seed 1 (`bm25var.py`).

| Variant | MAP | Difference from the class's form | $p$ |
|---|---|---|---|
| Lucene's IDF, with $(k_1 + 1)$, repeated query terms counted (the class) | 0.3066 | | |
| Original RSJ IDF (can be negative) | 0.3020 | −0.0046 | 0.048 |
| $\ln(N/\mathit{df})$ IDF | 0.3065 | −0.0001 | 0.75 |
| Without the $(k_1 + 1)$ factor | 0.3066 | 0 | 1.0 |
| Query terms deduplicated | 0.3063 | −0.0003 | 0.87 |

Removing the constant factor changes nothing, as Robertson and Zaragoza's argument requires. Only the original IDF makes a difference that the test detects, and it is small; with four comparisons, a single $p$ of 0.048 is weak evidence. On Cranfield only one term, *flow*, occurs in more than half the documents, and under the original IDF its weight is negative, so containing it lowers a document's score. In a collection indexed without a stop list, every word in more than half the documents gets a negative weight under that form; we expect the effect to be larger there, but did not measure it. Deduplicating query terms affects only the 66 of 225 queries that repeat a term, and makes no measurable difference.

**Example (a negative IDF reverses a ranking).** On the Arctic sentences, the original RSJ IDF reverses the ranking for the query `arctic climate warming`. *Arctic* and *climat* each occur in three of the four documents, and *warm* in two. The original IDF of *arctic* and *climat* is $\ln(1.5/3.5) = -0.8473$, and that of *warm* is $\ln(2.5/2.5) = 0$. Every matching document scores below zero: document 3 −0.8169, document 4 −0.9537, and documents 1 and 2 −1.6338 each. The two documents that match every query word come last, and a document matching none would beat all four. A collection of four documents makes the effect extreme; Lucene's added 1 prevents it.

## From the class to a production engine

The `BM25Index` class of this page keeps everything in memory and scores every document that contains any query term. Production systems change three things.

First, postings are compressed on disk and decoded as they are read ([[index-compression|Index Compression]]).

Second, evaluation is document at a time with dynamic pruning, as traced on the Arctic sentences and measured on Cranfield. WAND goes further than the simple bound check, using the bounds to move past stretches of postings lists without scoring them ([[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]], [[search-at-scale|Search at Scale]]). [[block-max-indexes|Block-max indexes]] also store a bound for every block of a list, so that a skip can rest on the bound of the stretch being passed over.

Third, some systems store **impacts**: in place of the term frequency, the term's whole contribution to the document's score. Scoring then becomes pure addition, at the cost of fixing $k_1$, $b$ and the collection statistics at indexing time, since all of them are inside the stored number. [[learned-sparse-retrieval|Learned Sparse Retrieval]] scores with impacts learned by a model. Stored this way, a document is a sparse vector of impacts and its score a dot product with the query, which is how [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] writes BM25 before asking how far such a vector can be compressed.

For research, Anserini (Yang, Fang and Lin, 2017), built on Lucene, ships with support for standard TREC test collections, which its authors describe as "a convenient way to replicate competitive baselines" (§1). Pyserini calls Anserini's searchers from Python (its `LuceneSearcher` wraps `io.anserini.search.SimpleSearcher` in release 2.5.0). A baseline run with them names a tool, a version and its parameter settings, which is what a reader needs to reproduce a "BM25" number.

### The same formula in this site's search

The search box of this site is a working instance of the same design (`app/search.py`, read at this page's revision; [[how-this-search-works|How This Search Works]] describes the whole engine).

- **IDF.** It uses the Lucene form, as the `BM25Index` class does, $\ln\left(1 + \frac{N - \mathit{df} + 0.5}{\mathit{df} + 0.5}\right)$, with $\mathit{df}$ counted over whole pages.
- **Term score.** It forms the [[bm25f|BM25F]] pseudo frequency $x = \sum_f w_f\, \mathit{tf}_f / B_f$, with $B_f = 1 - b_f + b_f\, l_f / \bar{l}_f$ for each field, and scores a term as $\mathrm{IDF} \times \frac{x}{k_1 + x}$, with $k_1 = 1.2$ and every $b_f = 0.5$. For a single field of weight 1 this is $\mathrm{IDF} \times \frac{\mathit{tf}}{\mathit{tf} + k_1 B}$, the formula of this page without the constant $(k_1 + 1)$, as in Lucene since 8.0.
- **Lengths.** A field's length is counted in positions, and stop words, which are not indexed as terms, still occupy positions (kept so that phrase queries can check them). So field lengths include stop words.
- **Impacts.** When the site builds its search index, it computes the contribution of every (term, page) pair, rounded to four decimals, for the browser (`SearchIndex.export`). The instant results add those numbers and a title bonus, and a parity test (`tools/search/test_parity.py`) checks that they rank as the server's BM25F ranking does. For free-text queries the full results page goes further and fuses BM25F with a dense ranking ([[hybrid-retrieval|Hybrid Retrieval]]).

**Example (the single-field case, checked).** Scoring the Arctic sentences with the site's term score, one field of weight 1 and $b = 0.5$, gives 0.6238 for documents 1 and 2, 0.1582 for document 3 and 0.1752 for document 4. The `BM25Index` class with $b = 0.5$ gives 1.3725, 1.3725, 0.3480 and 0.3853. Each is exactly 2.2 times the site's value, the factor $k_1 + 1$, so the two rank identically. `bm25_impl.py` transcribes the site's two lines of scoring code and asserts the ratio. The check uses this page's analysis, with lengths that exclude stop words; the site's own engine, with its 33-word stop list and lengths that count stop words, scores documents 1 and 2 at 0.6182 and ties documents 3 and 4 at 0.1678 ([[search-engine-architecture|The Architecture of a Search Engine]]). Counting stop words in the stored lengths makes documents 3 and 4 equally long (seven positions each), so the order that BM25 gave them here disappears.

## Terms used on this page

- **Normalizer** $K_d$: $k_1 (1 - b + b\,L_d/L_{\mathrm{avg}})$, stored per document.
- **Frequency factor**: $\mathit{tf}\,(k_1 + 1)/(\mathit{tf} + K_d)$, the part of a term's contribution that depends on its count; it is below $k_1 + 1$.
- **Accumulator**: a document's running score during term-at-a-time evaluation.
- **Document-at-a-time evaluation**: reading all query terms' postings lists together in document order and finishing each document's score when it is reached.
- **Upper bound** $U_t$: the largest contribution term $t$ can make, either $(k_1 + 1)\,\mathrm{IDF}(t)$ or the largest that occurs in its postings list.
- **Threshold** $\theta$: the smallest score in the current top $k$.
- **Essential and non-essential terms**: in MaxScore, the terms whose postings supply candidates, and the smallest-bound terms whose bounds together cannot exceed $\theta$.
- **Impact**: a term's whole contribution to a document's score, stored in the postings in place of the term frequency.

## Worked problems

These problems are the site's own, posed on the four Arctic sentences with $k_1 = 1.2$ and $b = 0.75$. The script `tools/experiments/cranfield/bm25_impl.py` computes every number and asserts each one the solutions print.

**Problem 1 (another query).** Score the query `seabirds climate` against the four sentences and rank them.

*Solution.* The ranking is document 2 (1.0122), then 4 (0.7802), then 1 and 3 tied (0.3439). The query analyzes to *seabird* and *climat*. *Seabird* occurs once each in documents 2 and 4, so its IDF is $\ln(1 + 2.5/2.5) = 0.6931$. *Climat* has IDF 0.3567 and postings in documents 1, 2 and 3. Every frequency is 1, so the frequency factors are those of step 1: 0.9641 for the six-token documents and 1.1256 for document 4.

| Document | From *seabird* | From *climat* | Score |
|---|---|---|---|
| 1 | | $0.3567 \times 0.9641 = 0.3439$ | 0.3439 |
| 2 | $0.6931 \times 0.9641 = 0.6683$ | 0.3439 | 1.0122 |
| 3 | | 0.3439 | 0.3439 |
| 4 | $0.6931 \times 1.1256 = 0.7802$ | | 0.7802 |

Document 4 matches one term and beats two documents that also match one, because its term is the rarer one and its length the shorter.

**Problem 2 (two kinds of bound).** Find the best document for `seabirds climate` with a document-at-a-time pass and $k = 1$, first with the bound $(k_1 + 1)\,\mathrm{IDF}$ for each term, then with the exact bound, the largest contribution in the term's postings list. Say which documents each pass scores.

*Solution.* Both passes return document 2; the loose bound scores three documents, the exact bound two. The loose bounds are $2.2 \times 0.6931 = 1.5249$ for *seabird* and $2.2 \times 0.3567 = 0.7847$ for *climat*. The exact bounds are the largest entries of the table in Problem 1: 0.7802 for *seabird* (document 4) and 0.3439 for *climat*.

| Document | Terms | Loose bound | Action | Exact bound | Action | Threshold after |
|---|---|---|---|---|---|---|
| 1 | climat | 0.7847 | score: 0.3439 | 0.3439 | score: 0.3439 | 0.3439 |
| 2 | seabird, climat | 2.3096 | score: 1.0122 | 1.1241 | score: 1.0122 | 1.0122 |
| 3 | climat | 0.7847 | skip | 0.3439 | skip | 1.0122 |
| 4 | seabird | 1.5249 | score: 0.7802 | 0.7802 | skip | 1.0122 |

Document 4 separates them: its exact bound, 0.7802, is at most the threshold 1.0122, while its loose bound, 1.5249, is not. The loose bound assumes a term could reach its full saturation in some document. The exact bound records that no document in the list comes close, at the cost of one stored number per term.

**Problem 3 (how fast the frequency factor saturates).** For a six-token document of this collection, compute the frequency factor $\frac{\mathit{tf}\,(k_1 + 1)}{\mathit{tf} + K_d}$ for term frequencies 1, 2, 3 and 10, and express each as a share of its limit.

*Solution.* The first occurrence earns 43.8 percent of the limit and ten occurrences 88.6 percent. For a six-token document $K_d = 1.2818$, and the limit as $\mathit{tf}$ grows is $k_1 + 1 = 2.2$.

| $\mathit{tf}$ | Factor | Share of 2.2 |
|---|---|---|
| 1 | $2.2/2.2818 = 0.9641$ | 43.8% |
| 2 | $4.4/3.2818 = 1.3407$ | 60.9% |
| 3 | $6.6/4.2818 = 1.5414$ | 70.1% |
| 10 | $22/11.2818 = 1.9500$ | 88.6% |

The first occurrence earns 44 percent of everything the term can ever contribute, and the second adds 17 points more. This is why the loose bound of Problem 2 is loose for short documents with low counts: it sits at 100 percent.

**Problem 4 (one new document changes every stored number).** A fifth document, *Arctic climate report*, is added. Recompute the IDFs, the normalizers and the scores for the query `arctic climate warming`.

*Solution.* The ranking becomes documents 1 and 2 tied (1.3411), then 5 (0.6879), 4 (0.3133) and 3 (0.2659), and every stored number moves. The new document analyzes to *arctic*, *climat*, *report*, three tokens. Now $N = 5$ and the average length is $(6 + 6 + 6 + 4 + 3)/5 = 5.0$.

- *IDFs.* *Arctic* and *climat* now occur in 4 of 5 documents: $\ln(1 + 1.5/4.5) = 0.2877$, down from 0.3567. *Warm* still occurs in 2, but $N$ has grown: $\ln(1 + 3.5/2.5) = 0.8755$, up from 0.6931.
- *Normalizers.* $K_d = 1.2\,(0.25 + 0.75\,L_d/5)$, which is 1.38 for six tokens (it was 1.2818), 1.02 for four (0.9545) and 0.84 for three. The frequency factors for one occurrence are $2.2/2.38 = 0.9244$, $2.2/2.02 = 1.0891$ and $2.2/1.84 = 1.1957$.
- *Scores.* Documents 1 and 2: $(0.2877 + 0.2877 + 0.8755) \times 0.9244 = 1.3411$. Document 3: $0.2877 \times 0.9244 = 0.2659$. Document 4: $0.2877 \times 1.0891 = 0.3133$. Document 5: $2 \times 0.2877 \times 1.1957 = 0.6879$.

No word of documents 1 to 4 changed, yet every one of their scores did, because $N$, two document frequencies and the average length all moved. An index that kept the old IDFs and normalizers would now compute a slightly different function from a freshly built one; Lucene 10.6.1 avoids this once the searcher reopens the index, because it computes both from the statistics for each query.

## What an index stores fixes part of which BM25 it computes

The formula is cheap because almost everything in it can be computed before the query arrives: the IDF in the dictionary, $K_d$ in an array, each term's bound beside its postings, and in the limit the whole contribution as an impact. On the Arctic sentences the class reproduced the hand calculation exactly, and on Cranfield bounds let a document-at-a-time pass complete 9.2 percent as many scores as exhaustive scoring with the same top 10. The parameters sat on a broad plateau there, and the variants differed little in effectiveness, there and on the three newswire collections of Kamphuis and coauthors, except that the original IDF can turn weights negative.

Each stored number is also a decision fixed at indexing time. The class fixes $k_1$, $b$ and the collection statistics when it stores $K_d$ and the IDFs, so one new document leaves it computing an older function; an impact fixes everything; Lucene stores per document only a lossy length, and so fixes the precision of length but leaves the statistics (as of the index the searcher last opened) and the parameters to each query. Two systems can report "BM25" and differ in what they chose to store as well as in their formula. A BM25 number is reproducible when it names the tool, its version, the IDF form, the parameters and the analysis (tokenizer, stop list and stemmer), which Kamphuis and coauthors (2020, §3) note often moves results more than the choice of variant.

Several pages take this further. [[comparing-ranking-models|Comparing Ranking Models]] runs this BM25 against Boolean retrieval, TF-IDF and the BIM on Cranfield and tests whether the differences are larger than chance. [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] states MaxScore and WAND in full and proves them safe. [[rank-fusion|Rank Fusion]] combines rankings instead of choosing among them. [[dense-passage-retrieval|Dense Passage Retrieval]] sets a pretrained dense retriever beside this BM25 setup on Cranfield, and [[hybrid-retrieval|Hybrid Retrieval]] fuses the two.

## References

- Apache Software Foundation (2026). Lucene, release 10.6.1 (8 December 2026): `BM25Similarity.java`, `Similarity.java`, `CollectionStatistics.java` and `SmallFloat.java`; release 8.0.0: `CHANGES.txt` and `MIGRATE.txt` (LUCENE-8563); pull request 15818 (k3, March 2026). https://github.com/apache/lucene. Accessed 20 December 2026.
- Brown, D. (2022). rank_bm25, release 0.2.2 (16 February 2022): `rank_bm25.py`. https://github.com/dorianbrown/rank_bm25. Accessed 20 December 2026.
- Castorini (2026). Pyserini, release 2.5.0 (30 November 2026): `pyserini/search/lucene/_searcher.py`. https://github.com/castorini/pyserini. Accessed 20 December 2026.
- Elastic (2026). Similarity settings, *Elasticsearch Reference* (current version). https://www.elastic.co/docs/reference/elasticsearch/index-settings/similarity. Accessed 20 December 2026.
- Kamphuis, C., de Vries, A. P., Boytsov, L., and Lin, J. (2020). Which BM25 do you mean? A large-scale reproducibility study of scoring variants. In *Proceedings of ECIR 2020*, 28–34. Authors' preprint (https://cs.uwaterloo.ca/~jimmylin/publications/Kamphuis_etal_ECIR2020_preprint.pdf); sections and tables follow it.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Yang, P., Fang, H., and Lin, J. (2017). Anserini: Enabling the use of Lucene for information retrieval research. In *Proceedings of SIGIR 2017*, 1253–1256.
