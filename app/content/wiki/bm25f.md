---
title: BM25F
summary: Extending BM25 to documents with fields such as title, body, and anchor text. Why adding separate per-field BM25 scores breaks term frequency saturation, how BM25F combines weighted, length-normalized field frequencies before saturating, a worked comparison, and how the field weights are chosen.
tags: information retrieval, probabilistic models, BM25, fields, ranking
topic: probabilistic-retrieval
---

A web page has a title, headings, a body, a URL, and the anchor text of links pointing to it. A query word in the title is stronger evidence than the same word in the body, as [[zones-and-weighted-zone-scoring|weighted zone scoring]] showed for Boolean matches. The obvious way to bring fields into [[okapi-bm25|BM25]] is to compute a BM25 score for each field separately and add them with weights. Robertson, Zaragoza, and Taylor (2004) showed that this obvious approach is subtly wrong, and proposed **BM25F**, which combines the fields before the term frequency saturation rather than after. BM25F became the standard way to rank structured documents with BM25 and was central to strong web search results at TREC.

## The problem with adding field scores

BM25's term frequency component, $\frac{\mathit{tf}\,(k_1 + 1)}{\mathit{tf} + k_1}$ for a document of average length, saturates. It rises quickly for the first few occurrences and then levels off at $k_1 + 1$. The saturation encodes the idea, from the [[two-poisson-model|2-Poisson model]], that once a document is clearly about a term's concept, further occurrences add little.

Adding per-field scores applies the saturation separately in each field. Each field's first occurrence then receives the steep early part of its own curve, and the sum can far exceed what any amount of evidence in a single field could produce. With two fields weighted title 3 and body 1, and $k_1 = 1.2$, the most a term can contribute is $(3 + 1) \times 2.2 = 8.8$ times its IDF under per-field summing, four times the maximum of 2.2 that BM25 allows for one field. A document that mentions a query term once in the title and once in the body is treated as though it contained two independent pieces of evidence, each scored on the steep early part of its own curve. Robertson and colleagues argued that occurrences in different fields are evidence about the same underlying question, whether the document is about the term, and should be combined before the diminishing returns are applied.

Adding per-field scores also makes the field weights hard to interpret. The weight multiplies a value that has already been saturated, so it scales the field's maximum contribution along with its first occurrence and has no reading in terms of occurrences. In BM25F, described next, an integer weight has a simple reading: a weight of 3 counts the field as if its text appeared three times (Robertson and Zaragoza, 2009, sec. 3.6.4).

## The BM25F formula

BM25F first forms a single **pseudo term frequency** for each term in each document. It weights each field's frequency and normalizes it by that field's length:

$$\widetilde{\mathit{tf}}_{t,d} = \sum_{f} w_f \, \frac{\mathit{tf}_{t,f,d}}{B_{f,d}}, \qquad B_{f,d} = (1 - b_f) + b_f\, \frac{l_{f,d}}{\bar{l}_f},$$

where $\mathit{tf}_{t,f,d}$ is the number of occurrences of $t$ in field $f$ of document $d$, $w_f$ is the field's weight, $l_{f,d}$ is the field's length in $d$, $\bar{l}_f$ is the average length of that field across the collection, and $b_f$ is a per-field length normalization parameter. The score then applies the saturation once:

$$\mathrm{BM25F}(d, q) = \sum_{t \in q} \mathrm{IDF}(t)\, \frac{\widetilde{\mathit{tf}}_{t,d}\,(k_1 + 1)}{\widetilde{\mathit{tf}}_{t,d} + k_1}.$$

Length normalization has moved inside the field sum, so each field is normalized by its own typical length. A long body and a long title are long in different senses, and a single document-level length would conflate them. The original 2004 proposal normalized by a single document length, the weighted sum of the field lengths. The per-field form shown here was used by Zaragoza and colleagues (2004) at TREC and is the version given by Robertson and Zaragoza (2009), who also omit the $(k_1 + 1)$ factor, which only rescales scores and does not change the ranking.

## A worked comparison

Take two fields, title with weight 3 and $b = 0.5$, and body with weight 1 and $b = 0.75$, with $k_1 = 1.2$ and a term with IDF 2.0. Three documents contain the term:

| Document | Title occurrences | Body occurrences | Sum of field scores | Pseudo tf | BM25F |
|---|---|---|---|---|---|
| X | 1 | 1 | 8.000 | 4.000 | 3.385 |
| Y | 0 | 4 | 3.385 | 4.000 | 3.385 |
| Z (body twice the average length) | 1 | 4 | 8.885 | 5.286 | 3.586 |

All fields are of average length except Z's body. Under per-field summing, X scores more than twice as high as Y, because its single title occurrence and single body occurrence each receive the steep first step of a separate saturation curve. Under BM25F, a title occurrence is worth three body occurrences, as the weights say, so X's pseudo frequency of 4 equals Y's, and the two documents score the same. Z has one more title occurrence than Y. Its body is long, so its four body occurrences are discounted by the length normalization. BM25F ranks it a little above X and Y. Per-field summing ranks it about 11 percent above X and far above Y, so the two methods disagree most about Y, the document whose evidence is all in one field.

## Choosing the weights

BM25F has more parameters than BM25: a weight and a length normalization parameter for every field, plus $k_1$. They are tuned on queries with relevance judgments, usually by optimizing a measure such as [[ndcg|nDCG]] over a grid or with coordinate search, one parameter at a time. Typical findings give high weights to the title and to anchor text, which are short and written to describe the page, and lower weights to the body. Anchor text is aggregated from all links pointing to a page, so its length varies enormously. Fields of such different lengths were the reason for giving each field its own $b$ (Zaragoza et al., 2004).

The number of parameters makes overfitting a real risk, and the [[test-collections|test collection]] discipline of tuning on development queries and reporting on separate test queries matters more here than for plain BM25.

## Where BM25F is used

BM25F was used in strong submissions to TREC web search tracks in the mid-2000s (Zaragoza et al., 2004), and the idea of combining field frequencies before saturating has carried into production search libraries. Elasticsearch, for example, offers a query type that searches several fields as if they were one combined field, in the spirit of BM25F. In systems that use [[learning-to-rank|learning to rank]], BM25F scores, or per-field BM25 scores, are common features, so that a learned model can decide how much each field should count.

## References

- Robertson, S., Zaragoza, H., and Taylor, M. (2004). Simple BM25 extension to multiple weighted fields. In *Proceedings of CIKM 2004*, 42–49.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Zaragoza, H., Craswell, N., Taylor, M., Saria, S., and Robertson, S. (2004). Microsoft Cambridge at TREC-13: Web and HARD tracks. In *Proceedings of the Thirteenth Text REtrieval Conference (TREC 2004)*.
