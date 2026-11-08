---
title: The 2-Poisson Model and Eliteness
summary: A model of how often a term occurs in a document, based on whether the document is about the term's concept. Why a single Poisson distribution fails, the 2-Poisson mixture fitted to real Cranfield term counts, eliteness, and how the model's shape became BM25's term frequency saturation.
tags: information retrieval, probabilistic models, term frequency, BM25
topic: probabilistic-retrieval
---

In the Cranfield collection of 1,400 aerodynamics abstracts, the word *flutter* appears in 56 documents. If occurrences of a word were scattered at random through the text, like typing errors, its count per document would follow a Poisson distribution, and with the collection's average of 0.2 occurrences per document, essentially no document would contain it six or more times. In fact 22 documents do. The counts do not look random at all. Most documents never mention *flutter*. A small group mention it again and again, because they are about flutter.

That observation is the basis of the **2-Poisson model**, which describes a term's frequency in a document as depending on whether the document is about the term's concept. The model is too complex to use directly in ranking, but its shape is the source of the term frequency saturation in [[okapi-bm25|BM25]]. This article explains the model, fits it to real term counts, and follows the path from the model to the BM25 formula.

## Why a single Poisson fails

The **Poisson distribution** describes counts of events that occur independently at a constant average rate. With mean $\lambda$, the probability of exactly $k$ occurrences is

$$P(k) = \frac{e^{-\lambda} \lambda^k}{k!}.$$

If a term occurred at a constant rate throughout the collection, its count in a document would be Poisson with $\lambda$ equal to its average count per document. Fitting that model to four Cranfield terms, after stemming, and comparing its predictions with the actual number of documents at each count shows how badly it fails. For *flutter*:

| Occurrences in document | 0 | 1 | 2 | 3 | 4 | 5 | 6 or more |
|---|---|---|---|---|---|---|---|
| Documents observed | 1,344 | 7 | 3 | 8 | 8 | 8 | 22 |
| Single Poisson, $\lambda = 0.20$ | 1,144.6 | 230.6 | 23.2 | 1.6 | 0.1 | 0.0 | 0.0 |

The single Poisson predicts far too few documents with no occurrences, far too many with exactly one, and almost none with many. The real distribution has two humps: a large mass at zero and a long tail of documents that use the word heavily. The same pattern holds for every content-bearing term examined. Function words such as *the* behave much more like a single Poisson, since every document uses them at roughly the rate its length dictates.

## The 2-Poisson mixture

Bookstein and Swanson (1974) and Harter (1975) proposed that a content term divides the documents into two classes:

- **Elite** documents are about the concept the term represents. In them the term occurs at a high rate, $\lambda_E$.
- **Non-elite** documents are not about the concept. In them the term occurs only incidentally, at a low rate, $\lambda_N$.

If a fraction $\pi$ of documents is elite, the count of the term in a random document follows a **mixture** of two Poisson distributions:

$$P(k) = \pi\, \frac{e^{-\lambda_E} \lambda_E^k}{k!} + (1 - \pi)\, \frac{e^{-\lambda_N} \lambda_N^k}{k!}.$$

The three parameters can be estimated from the observed counts with the expectation-maximization algorithm. That algorithm alternates between estimating each document's probability of being elite and re-estimating the parameters from those probabilities. Fitted to the Cranfield counts:

| Term | Documents containing it | Elite fraction $\pi$ | $\lambda_E$ | $\lambda_N$ |
|---|---|---|---|---|
| flutter | 56 | 0.036 | 5.48 | 0.004 |
| shock | 240 | 0.121 | 4.41 | 0.063 |
| heat | 306 | 0.170 | 3.81 | 0.065 |
| boundary | 469 | 0.240 | 3.71 | 0.144 |

The mixture's predictions for *flutter* are 1,344.0, 7.0, 3.2, 5.7, 7.9, 8.6, and 23.6 documents at counts 0 through 6 or more. They are nearly identical to the observed 1,344, 7, 3, 8, 8, 8, and 22. About 3.6 percent of the documents, roughly 50, are elite for *flutter* and mention it about five and a half times on average. The rest almost never mention it. For the other three terms, the mixture is far closer than a single Poisson but not exact. For *shock* it predicts 22 documents with two occurrences where there are 38, and for *boundary* it misses the counts at three and four occurrences by about a dozen documents each. Two classes capture most of the structure, not all of it. *Boundary*, a very common concept in aerodynamics, has nearly a quarter of the collection in its elite set.

## Eliteness and relevance

The model's central idea is **eliteness**: a hidden property of a document-term pair, whether the document is about the term's concept. Term frequency is evidence of eliteness, and eliteness, not frequency itself, is what relates to relevance. A document relevant to a query about flutter is likely to be elite for *flutter*. Seeing the word many times makes eliteness more probable, but only up to a point. Once a document is clearly elite, further occurrences say little more.

Robertson, van Rijsbergen, and Porter (1981) built a retrieval model on this idea. Each query term's weight depended on the probabilities of eliteness in relevant and nonrelevant documents, combined with the two Poisson distributions. The resulting weight, as a function of term frequency, has a definite shape: zero when the term is absent, rising with frequency, and leveling off toward a maximum. But the full model needed four parameters per term, none of them directly observable because eliteness is hidden, and in experiments it gained little over simpler weights.

## From the model to BM25

Robertson and Walker (1994) took a different approach. Instead of estimating the 2-Poisson model, they designed a simple function with the same qualitative shape:

$$\frac{\mathit{tf}}{\mathit{tf} + k_1}.$$

It is 0 at $\mathit{tf} = 0$, increases with every occurrence, and approaches 1 as $\mathit{tf}$ grows. The single parameter $k_1$ controls how quickly it saturates. They multiplied it by the Robertson–Spärck Jones weight of the [[binary-independence-model|Binary Independence Model]], which stands in for the model's asymptotic maximum. They then added document length normalization, motivated by the same model. If a document is long because it is verbose, both of its Poisson rates are higher in proportion to its length, so its counts should be scaled down to be comparable with a shorter document's. The result, after experiments at TREC, was BM25 (see [[okapi-bm25|Okapi BM25]]), which also scales the saturation function by $k_1 + 1$ so that a single occurrence in a document of average length keeps the binary model's weight. Robertson and Zaragoza (2009) describe this step as fitting a simple curve to the shape of the model's weight function rather than estimating the model itself. The approach keeps the behavior that the theory predicts while avoiding parameters that cannot be estimated.

The data in this article show why saturation is right. For a term like *flutter*, a document with 2 occurrences is very probably elite, and one with 20 is no more elite than one with 6. Linear term frequency, as in raw [[tf-idf|TF-IDF]], keeps rewarding repetition long after eliteness is settled. The saturating curve stops.

## Limits

The 2-Poisson model is itself a simplification. It ignores document length, although longer documents naturally contain more occurrences. It assumes exactly two classes, though some terms seem to have degrees of aboutness. And it treats each term separately, ignoring that elite sets for related terms overlap. Its lasting value is not as a model to estimate but as an explanation of why term frequency matters and why its effect should diminish.

## References

- Bookstein, A., and Swanson, D. R. (1974). Probabilistic models for automatic indexing. *Journal of the American Society for Information Science*, 25(5), 312–316.
- Harter, S. P. (1975). A probabilistic approach to automatic keyword indexing. Part I: On the distribution of specialty words in a technical literature. *Journal of the American Society for Information Science*, 26(4), 197–206.
- Robertson, S. E., van Rijsbergen, C. J., and Porter, M. F. (1981). Probabilistic models of indexing and searching. In R. N. Oddy et al. (Eds.), *Information Retrieval Research*, 35–56. Butterworths.
- Robertson, S. E., and Walker, S. (1994). Some simple effective approximations to the 2-Poisson model for probabilistic weighted retrieval. In *Proceedings of SIGIR 1994*, 232–241.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
