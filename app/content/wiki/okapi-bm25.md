---
title: Okapi BM25
summary: The ranking function that extended the Binary Independence Model with term frequency saturation and document length normalization, and has remained the standard lexical baseline for three decades.
tags: information retrieval, probabilistic models, ranking
topic: probabilistic-retrieval
---

**Okapi BM25** ("Best Match 25") is a ranking function for keyword search. It scores a document by summing, over the query terms it contains, a weight that combines how rare the term is in the collection, how often it occurs in the document, and how long the document is relative to the average. It was developed by Stephen Robertson, Steve Walker, and colleagues for the Okapi system at City University London and reached its standard form at TREC-3 in 1994 (Robertson and colleagues, 1995). It is the default similarity in Lucene, and therefore in Elasticsearch, OpenSearch, and Solr. Thirty years later it is still the baseline that new retrieval methods are measured against, and it has often beaten neural retrievers on collections they were not trained for.

## From BIM to BM25

The [[binary-independence-model|Binary Independence Model]] derives a principled term weight, but it sees only whether a term is present. Two things it ignores matter a great deal:

- **Term frequency.** A review that uses *mystery* twelve times is more likely to be about mysteries than one that uses it once.
- **Document length.** A long document contains more terms simply because it is long, so raw counts favor it unfairly.

The obvious fix, multiplying the weight by raw term frequency, overcorrects: the twelfth occurrence of a word is not twelve times as informative as the first. Robertson and Walker's route to a better function went through the [[two-poisson-model|2-Poisson model]], in which documents are either *elite* for a term, actually about its concept, or not, and term counts follow a different Poisson distribution in each group. The full model has too many parameters to estimate, so Robertson and Walker (1994) designed a simple function with the same shape: it starts at zero, rises with term frequency, and levels off at an asymptote. That function is the heart of BM25.

## The scoring function

For a query $q$ and document $d$:

$$\mathrm{BM25}(d, q) = \sum_{t \in q} \mathrm{IDF}(t) \cdot \frac{\mathrm{tf}_{t,d} \, (k_1 + 1)}{\mathrm{tf}_{t,d} + k_1 \left(1 - b + b \, \frac{L_d}{L_{\mathrm{avg}}}\right)}$$

| Symbol | Meaning |
|---|---|
| $\mathrm{tf}_{t,d}$ | Number of times term $t$ occurs in document $d$ |
| $L_d$, $L_{\mathrm{avg}}$ | Length of $d$ and the average document length, in tokens |
| $\mathrm{IDF}(t)$ | Rarity of $t$ in the collection, discussed below |
| $k_1$ | Controls how quickly term frequency saturates, typically 1.2 to 2.0 |
| $b$ | Controls the strength of length normalization, from 0 to 1, typically 0.75 |

Terms absent from the document have $\mathrm{tf} = 0$ and contribute nothing, so like the BIM the score can be accumulated directly from the postings lists of an [[inverted-index|inverted index]].

### Term frequency saturation

Write $K = k_1 \left(1 - b + b \, L_d / L_{\mathrm{avg}}\right)$. The term frequency component is then $\frac{\mathrm{tf}\,(k_1 + 1)}{\mathrm{tf} + K}$. It is zero when $\mathrm{tf} = 0$, increases with every additional occurrence, and approaches $k_1 + 1$ as $\mathrm{tf}$ grows without bound. The factor $(k_1 + 1)$ in the numerator is a normalization: for a document of average length, a single occurrence scores exactly 1. With $k_1 = 1.2$ and an average-length document:

| tf | 1 | 2 | 3 | 5 | 10 | 20 | limit |
|---|---|---|---|---|---|---|---|
| Component | 1.00 | 1.38 | 1.57 | 1.77 | 1.96 | 2.08 | 2.20 |

The second occurrence adds 0.38, the tenth adds very little. This diminishing return makes the score hard to inflate by repeating a keyword. The parameter $k_1$ sets the curve's shape. At $k_1 = 0$ the component is 1 for any $\mathrm{tf} > 0$, which recovers the binary model. As $k_1$ grows the curve approaches raw term frequency.

### Document length normalization

The factor $1 - b + b \, L_d / L_{\mathrm{avg}}$ is 1 for a document of average length, greater than 1 for longer documents, and less than 1 for shorter ones. It enters the denominator, so a long document needs more occurrences of a term to reach the same score. The parameter $b$ interpolates between no normalization ($b = 0$) and full normalization by length ($b = 1$). For three occurrences of a term with $k_1 = 1.2$ and $b = 0.75$:

| Document length | Half the average | Average | Twice the average |
|---|---|---|---|
| Component for tf = 3 | 1.76 | 1.57 | 1.29 |

Why not always normalize fully? Long documents are long for two different reasons. Some are *verbose*, saying the same thing at greater length, and those should be normalized. Others have *broader scope*, covering more topics, and in those a high term count is real evidence. Partial normalization, with $b$ near 0.75, is a compromise that works well across typical collections. Where most length variation is verbosity, a higher $b$ helps.

### The IDF component

BM25 inherits its IDF from the BIM's weight in the case with no relevance information:

$$\mathrm{IDF}(t) = \log \frac{N - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}$$

where $N$ is the number of documents and $\mathrm{df}_t$ the number containing $t$. As in the BIM, this is *negative* for terms in more than half of the collection, which can make adding a common word to a query lower the score of documents that contain it. Lucene avoids this by adding 1 inside the logarithm:

$$\mathrm{IDF}_{\text{Lucene}}(t) = \log \left(1 + \frac{N - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}\right)$$

In a collection of 1,000 documents, a term in 600 of them gets $-0.41$ under the first form and $0.51$ under Lucene's. For rare terms the two are nearly identical (4.55 and 4.56 for a term in 10 documents). When relevance judgments are available, the IDF can be replaced by the full Robertson–Spärck Jones weight from the BIM, which is how BM25 incorporates [[relevance-feedback|relevance feedback]].

### Long queries

The original formulation also saturates term frequency in the query, with a third parameter $k_3$:

$$\frac{(k_3 + 1)\,\mathrm{tf}_{t,q}}{k_3 + \mathrm{tf}_{t,q}}$$

For short keyword queries, where each term appears once, this factor is 1 and is usually omitted. It matters when the "query" is a paragraph or a whole document, as in finding similar documents. Even there, Robertson and Walker (1994) found that a very large $k_3$, which makes the factor linear in query term frequency, worked best, and Robertson and Zaragoza (2009) summarize the experiments as showing that saturation in the query is unimportant. Many implementations therefore simply count a repeated query term again.

## Tuning

Manning, Raghavan, and Schütze suggest $k_1$ (and $k_3$) between 1.2 and 2 and $b = 0.75$ when there is no data to tune on. Lucene's defaults are $k_1 = 1.2$ and $b = 0.75$. With a set of queries and relevance judgments, both parameters can be fitted by grid search against a measure such as [[mean-average-precision|MAP]] or [[ndcg|nDCG]]. The best values depend on the collection: short, uniform documents such as product titles or tweets are less sensitive to $b$, and collections of long, verbose documents usually favor stronger normalization.

## Variants

- **[[bm25f|BM25F]]** handles documents with fields such as title, body, and anchor text. It combines weighted term frequencies across fields first and saturates once, instead of adding separate per-field scores.
- **BM25L** and **BM25+** (Lv and Zhai, 2011a, 2011b) address a bias against very long documents. With strong length normalization, a term in a long document can contribute almost nothing, so a long relevant document may score below a short one that lacks the term. BM25+ adds a small constant lower bound to the contribution of any term that occurs at all.

## Why it still matters

BM25 has no learned parameters beyond $k_1$ and $b$, needs no training data, indexes quickly, and explains its scores term by term. On the Cranfield collection, with default parameters, it reaches the highest mean average precision of the classical models compared in [[comparing-ranking-models|comparing ranking models]], and [[implementing-bm25|implementing BM25]] gives a tested implementation. Neural retrievers outperform it on the collections they were trained on, but the BEIR benchmark (Thakur and colleagues, 2021) showed that across a varied set of unseen domains BM25 remained competitive with the neural retrievers of the time, and better on several collections. Production systems therefore commonly combine the two: BM25 retrieves a candidate set cheaply, and a neural model re-ranks it, or the two rankings are fused in hybrid search. Retrieval-augmented generation systems use the same pattern to find passages for a language model.

BM25 also embodies the gap the [[probability-ranking-principle|Probability Ranking Principle]] leaves open. Its scores are not probabilities, but they track the probability of relevance closely enough, across enough collections, that the ordering they produce is very hard to beat without training data.

## References

- Lv, Y., and Zhai, C. (2011a). When documents are very long, BM25 fails! In *Proceedings of SIGIR 2011*, 1103–1104.
- Lv, Y., and Zhai, C. (2011b). Lower-bounding term frequency normalization. In *Proceedings of CIKM 2011*, 7–16.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 11.4.3. Cambridge University Press.
- Robertson, S. E., and Walker, S. (1994). Some simple effective approximations to the 2-Poisson model for probabilistic weighted retrieval. In *Proceedings of SIGIR 1994*, 232–241.
- Robertson, S. E., Walker, S., Jones, S., Hancock-Beaulieu, M., and Gatford, M. (1995). Okapi at TREC-3. In *Overview of the Third Text REtrieval Conference (TREC-3)*, NIST Special Publication 500-225, 109–126.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., and Gurevych, I. (2021). BEIR: A heterogeneous benchmark for zero-shot evaluation of information retrieval models. In *Proceedings of the NeurIPS 2021 Datasets and Benchmarks Track*.
