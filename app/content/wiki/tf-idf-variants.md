---
title: Variants of TF-IDF Weighting
summary: Refinements to the basic TF-IDF weight. Sublinear (logarithmic) term frequency, maximum term frequency normalization, the SMART notation for weighting schemes with a worked lnc.ltc example, and pivoted document length normalization.
tags: information retrieval, vector space model, TF-IDF, term weighting
topic: vector-space-model
---

Basic [[tf-idf|TF-IDF]] multiplies a term's raw count in a document by its inverse document frequency. Two of its assumptions do not hold up. The first is that importance grows in proportion to count, so a term occurring twenty times is twenty times as significant as one occurring once. The second, once [[cosine-similarity|cosine normalization]] is applied, is that dividing by a document's vector length makes documents of every length equally likely to be retrieved. Experiments on test collections from the 1970s onward produced a family of variants that correct both. This article describes the main ones, following Manning, Raghavan, and Schütze (2008, §6.4), and the compact notation the SMART system used to name combinations of them.

## Sublinear term frequency

A document that uses a term twenty times is probably more about it than one that uses it once, but not twenty times more. **Sublinear term frequency** dampens the count with a logarithm:

$$\mathit{wf}_{t,d} = \begin{cases} 1 + \log_{10} \mathit{tf}_{t,d} & \text{if } \mathit{tf}_{t,d} > 0, \\ 0 & \text{otherwise.} \end{cases}$$

| $\mathit{tf}$ | 1 | 2 | 10 | 20 | 100 |
|---|---|---|---|---|---|
| $\mathit{wf}$ | 1.0 | 1.3 | 2.0 | 2.3 | 3.0 |

Each tenfold increase in count adds only 1 to the weight. The TF-IDF weight becomes $\mathit{wf}_{t,d} \times \mathit{idf}_t$.

The effect on ranking can be large. For the query `car insurance`, with the Reuters IDF values from [[tf-idf|TF-IDF weighting]] (*car* 1.65, *insurance* 1.62), compare three documents:

| Document | Raw TF-IDF score | Sublinear score |
|---|---|---|
| A: *car* 100 times, no *insurance* | 165.00 | 4.95 |
| B: *car* once, *insurance* once | 3.27 | 3.27 |
| C: *car* 10 times, *insurance* twice | 19.74 | 5.41 |

With raw counts, document A, which never mentions insurance, outscores C by more than eight times. With sublinear weights, C, which matches both query terms, ranks first. Repetition still counts, but it can no longer outweigh matching more of the query. The [[cosine-similarity|novels example]] showed the same effect on document-to-document similarity.

## Maximum term frequency normalization

Another approach normalizes each term frequency by the largest term frequency in the same document:

$$\mathit{ntf}_{t,d} = a + (1 - a)\,\frac{\mathit{tf}_{t,d}}{\mathit{tf}_{\max}(d)},$$

where $\mathit{tf}_{\max}(d)$ is the frequency of the document's most frequent term and $a$ is a smoothing constant, typically 0.4 or 0.5. The smoothing keeps any term that occurs from getting a weight near zero. With $a = 0.4$ and $\mathit{tf}_{\max} = 10$, a term occurring once gets 0.46, five times 0.7, and ten times 1.0.

The idea is that a long document repeats everything more often, so its counts should be scaled relative to its own most frequent term. The method has known weaknesses (Manning, Raghavan, and Schütze, 2008, §6.4.2). A single unusually frequent term, such as a name repeated throughout a document, lowers the weights of all the others. And it cannot tell apart documents whose term frequencies are distributed very differently: a document with one dominant term and one whose terms are spread evenly can receive similar weights, although they probably differ in what they are about. It is used less than the other variants. **Augmented term frequency**, its form with $a = 0.5$, appears in classic query weighting schemes.

## The SMART notation

The SMART system named each weighting scheme with three letters for documents and three for queries, written `ddd.qqq`. The first letter gives the term frequency component, the second the document frequency component, and the third the normalization (Manning, Raghavan, and Schütze, 2008, §6.4.3). Salton and Buckley (1988) used an earlier version of the notation with different letters, in which their recommended scheme is written `tfc.nfx`. The letters below follow the later SMART usage:

| Letter | Term frequency | Letter | Document frequency | Letter | Normalization |
|---|---|---|---|---|---|
| n | natural: $\mathit{tf}$ | n | none: 1 | n | none |
| l | logarithm: $1 + \log \mathit{tf}$ | t | IDF: $\log(N/\mathit{df})$ | c | cosine |
| a | augmented: $0.5 + 0.5\,\mathit{tf}/\mathit{tf}_{\max}$ | p | probabilistic IDF: $\max(0, \log\frac{N - \mathit{df}}{\mathit{df}})$ | u | pivoted unique |
| b | Boolean: 1 if $\mathit{tf} > 0$ | | | b | byte size |

A widely used combination is **lnc.ltc**. Documents get logarithmic term frequency, no IDF, and cosine normalization. Queries get logarithmic term frequency, IDF, and cosine normalization. Putting IDF only on the query side is enough, since every query term's weight multiplies the corresponding document weight. It also means document weights do not change when the collection, and therefore every document frequency, changes.

### A worked lnc.ltc example

Manning, Raghavan, and Schütze (2008, Example 6.4 in §6.3.2) score the query `best car insurance` against a document containing *auto* and *car* once and *insurance* twice, such as *car insurance auto insurance*, using hypothetical document frequencies in a collection of $N = 1{,}000{,}000$ documents. They use a simpler weighting; under lnc.ltc the calculation is:

| Term | $\mathit{df}$ | Query: $\mathit{tf}$ | Query: $\mathit{tf}$ weight × IDF | Query: normalized | Document: $\mathit{tf}$ | Document: $1 + \log \mathit{tf}$ | Document: normalized | Product |
|---|---|---|---|---|---|---|---|---|
| auto | 5,000 | 0 | 0 | 0 | 1 | 1.0 | 0.52 | 0 |
| best | 50,000 | 1 | 1 × 1.3 = 1.3 | 0.34 | 0 | 0 | 0 | 0 |
| car | 10,000 | 1 | 1 × 2.0 = 2.0 | 0.52 | 1 | 1.0 | 0.52 | 0.27 |
| insurance | 1,000 | 1 | 1 × 3.0 = 3.0 | 0.78 | 2 | 1.3 | 0.68 | 0.53 |

The query vector's length is $\sqrt{1.3^2 + 2.0^2 + 3.0^2} \approx 3.83$, and the document's is $\sqrt{1^2 + 1^2 + 1.3^2} \approx 1.92$. The score is the sum of the products, $0.27 + 0.53 = 0.80$. *Insurance* contributes most: it has the highest IDF, so it carries the most weight in the query, and it occurs twice in the document.

## Pivoted length normalization

Cosine normalization makes a document's score independent of its length, which sounds fair. Singhal, Buckley, and Mitra (1996) tested whether it is. They grouped the documents of TREC collections by length and compared, for each group, the probability that a document in the group was **relevant** with the probability that it was **retrieved** under cosine normalization. Long documents turned out to be relevant more often than cosine normalization retrieved them, and short documents less often. Longer documents tend to cover more topics or cover one topic more fully, so they are more likely to contain what a searcher wants. Cosine normalization penalizes them too heavily.

Their correction rotates the normalization around a **pivot**. Where cosine normalization divides by the vector length $\lvert \vec{V}(d) \rvert$, pivoted normalization divides by

$$(1 - s)\,p + s\,\lvert \vec{V}(d) \rvert,$$

where $p$, the pivot, is typically the average vector length in the collection and $s < 1$ is the **slope**. With $s = 1$ this is ordinary cosine normalization. With $s < 1$, a document of exactly average length is unaffected, shorter documents are divided by more than their length, and longer documents by less. With $p = 10$ and $s = 0.75$:

| Vector length | Cosine divisor | Pivoted divisor | Effect on score |
|---|---|---|---|
| 5 | 5 | 6.25 | × 0.80 |
| 10 | 10 | 10.0 | unchanged |
| 20 | 20 | 17.5 | × 1.14 |
| 40 | 40 | 32.5 | × 1.23 |

The slope is tuned on a collection with relevance judgments, so that the probability of retrieval tracks the probability of relevance across lengths. Singhal and colleagues also found that the number of distinct terms in a document worked better than the vector length as the measure being pivoted, which is the "pivoted unique" (u) normalization in the SMART notation. Pivoted normalization brought substantial improvements on TREC collections. The same idea, a tunable interpolation between no length normalization and full normalization around the average document length, is the $b$ parameter of [[okapi-bm25|BM25]].

## Choosing a scheme

Salton and Buckley (1988) compared many combinations of these components on several test collections. Their general recommendations were to use term frequency with IDF and cosine normalization for documents, and augmented term frequency with IDF for queries, while noting that the best choice depends on the collection, especially on how long and varied its documents are. Later work replaced fixed choices with tuned parameters, as in pivoted normalization and BM25, chosen by measuring effectiveness on test collections with the methods of [[retrieval-evaluation|evaluation]]. The components themselves remain the building blocks: some dampened form of term frequency, some form of IDF, and some form of length normalization.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 6.4. Cambridge University Press.
- Salton, G., and Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. *Information Processing and Management*, 24(5), 513–523.
- Singhal, A., Buckley, C., and Mitra, M. (1996). Pivoted document length normalization. In *Proceedings of SIGIR 1996*, 21–29.
