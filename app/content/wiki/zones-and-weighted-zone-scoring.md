---
title: Zones and Weighted Zone Scoring
summary: Using document structure in retrieval. Metadata fields and parametric search, zone indexes, scoring documents by which zones match the query, and learning the zone weights from relevance judgments, with a derivation and a worked example.
tags: information retrieval, vector space model, ranking, zones, machine learning
topic: vector-space-model
---

A query word in a document's title says more than the same word buried in its body. A paper with *retrieval* in its title is very likely about retrieval. One that mentions *retrieval* once on page twelve may not be. Documents have structure, such as titles, authors, abstracts, and dates, and a retrieval system can use that structure in two ways. It can let users search particular parts of a document, and it can score documents higher when the query matches more important parts. This article covers both, following Manning, Raghavan, and Schütze (2008, §6.1). It ends with the first example in the course of a scoring function whose parameters are learned from data rather than set by hand.

## Fields and parametric search

Many documents carry **metadata**: structured attributes such as author, title, publication date, language, and format. Each attribute is a **field** with a limited set of values. Fields support **parametric search**, which restricts results by field values: articles by a particular author, published after 2020, in English. A digital library's advanced search form, with a box for each field, is the familiar interface.

A field is indexed separately from the text, in a structure suited to its values. Dates and numbers need range queries, so they are typically indexed in a search tree such as a B-tree, which can return every document dated between two values. A parametric query combined with a text query is evaluated as an intersection: the documents that satisfy the field conditions, intersected with those that match the text. This is the [[boolean-model|Boolean]] filtering that survives inside ranked search engines.

## Zones

**Zones** are like fields, except that their content is free text: a title, an abstract, a section heading, the body. A query can be restricted to a zone, for example *retrieval* in the title. Zones can be indexed in two ways:

- **Separate dictionaries.** Build a separate inverted index for each zone, or equivalently qualify each term with its zone in a single dictionary: `william.author`, `william.title`, `william.body`, each with its own postings list.
- **Zones in the postings.** Keep one dictionary entry per term and record, in each posting, which zones of the document contain the term: `william → 2.author, 2.title, 3.author, 4.title, ...`.

The second encoding keeps the dictionary small and puts all of a term's zone information for a document in one place. That is exactly what a scoring function needs when it combines evidence from several zones (Manning, Raghavan, and Schütze, 2008, §6.1).

## Weighted zone scoring

**Weighted zone scoring** assigns each of a document's $\ell$ zones a weight $g_1, \dots, g_\ell$, with each weight between 0 and 1 and the weights summing to 1. For a query $q$ and document $d$, let $s_i$ be 1 if the query matches zone $i$ of $d$ and 0 otherwise, where "matches" is defined by some Boolean condition, for example that the zone contains all the query terms. The score is

$$\text{score}(d, q) = \sum_{i=1}^{\ell} g_i \, s_i.$$

The score lies between 0 and 1. It is 1 when the query matches every zone and 0 when it matches none. Because each $s_i$ is a Boolean match, the method is sometimes called **ranked Boolean retrieval**: it ranks the documents that a Boolean query retrieves.

With three zones weighted author 0.2, title 0.3, and body 0.5, the example weights used by Manning, Raghavan, and Schütze, four documents would score:

| Document | Zones matching the query | Score |
|---|---|---|
| $d_1$ | title, body | 0.3 + 0.5 = 0.8 |
| $d_2$ | author | 0.2 |
| $d_3$ | body | 0.5 |
| $d_4$ | author, title, body | 0.2 + 0.3 + 0.5 = 1.0 |

The ranking is $d_4$, $d_1$, $d_3$, $d_2$. A match in the body counts for more than a match in the author field here because the weights say so. Choosing the weights is the hard part.

When a zone matches only if it contains all the query terms, the scores can be computed in one pass over the postings, by intersecting the query terms' postings document by document and adding $g_i$ for every zone in which all terms occur. This is a small extension of the [[postings-intersection|merge algorithm]] when zones are encoded in the postings.

## Learning the weights

Weights could be set by intuition, but they can also be learned from examples of relevance. This is a simple instance of **machine-learned relevance**, which the course meets again in [[learning-to-rank|learning to rank]] (Manning, Raghavan, and Schütze, 2008, §6.1.2).

Suppose there are two zones, title and body, so the score is

$$\text{score}(d, q) = g \cdot s_T(d, q) + (1 - g) \cdot s_B(d, q),$$

with a single weight $g$ to learn. The training data is a set of examples, each consisting of a query, a document, the two Boolean match values $s_T$ and $s_B$, and a human judgment $r$ that is 1 if the document is relevant to the query and 0 if not. A good $g$ makes the scores close to the judgments, so choose $g$ to minimize the total squared error

$$\varepsilon(g) = \sum_{\text{examples}} \big(r - \text{score}(d, q)\big)^2.$$

### Deriving the optimal weight

Examples in which both zones match score $g + (1 - g) = 1$, and examples in which neither matches score 0. In both cases the score does not depend on $g$, so those examples do not affect the choice. Only two kinds of example matter:

- **Title matches, body does not** ($s_T = 1$, $s_B = 0$): the score is $g$. The error is $(1 - g)^2$ if the document is relevant and $g^2$ if it is not.
- **Body matches, title does not** ($s_T = 0$, $s_B = 1$): the score is $1 - g$. The error is $g^2$ if the document is relevant and $(1 - g)^2$ if it is not.

Let $n_{10r}$ and $n_{10n}$ count the relevant and nonrelevant examples of the first kind, and $n_{01r}$ and $n_{01n}$ those of the second. Grouping terms with the same error,

$$\varepsilon(g) = (n_{10r} + n_{01n})(1 - g)^2 + (n_{10n} + n_{01r})\, g^2 + \text{constant}.$$

Setting the derivative to zero, $-2(n_{10r} + n_{01n})(1 - g) + 2(n_{10n} + n_{01r})\, g = 0$, gives

$$g = \frac{n_{10r} + n_{01n}}{n_{10r} + n_{10n} + n_{01r} + n_{01n}}.$$

The formula can be read directly. The numerator counts the examples in which trusting the title gives the right answer: the title matched and the document was relevant, or only the body matched and the document was not. The denominator counts all examples in which the two zones disagree. The optimal weight on the title is the fraction of disagreements that the title gets right.

### A worked example

Take ten training examples:

| $s_T$ | $s_B$ | Relevant? | Count |
|---|---|---|---|
| 1 | 1 | yes | 2 |
| 1 | 0 | yes | 2 |
| 1 | 0 | no | 1 |
| 0 | 1 | yes | 1 |
| 0 | 1 | no | 3 |
| 0 | 0 | no | 1 |

Here $n_{10r} = 2$, $n_{10n} = 1$, $n_{01r} = 1$, and $n_{01n} = 3$, so

$$g = \frac{2 + 3}{2 + 1 + 1 + 3} = \frac{5}{7} \approx 0.714.$$

Evaluating the error at several values of $g$ confirms the minimum:

| $g$ | 0 | 0.25 | 0.5 | 0.714 | 0.75 | 1 |
|---|---|---|---|---|---|---|
| $\varepsilon(g)$ | 5.000 | 2.938 | 1.750 | 1.429 | 1.438 | 2.000 |

In this training data, a title match is the more reliable signal, and the learned weight puts more than two-thirds of the score on it.

The same approach generalizes. With more zones, or with features that are not Boolean, minimizing squared error over the weights is a linear regression. Replacing the squared error with measures closer to ranking quality, and the linear combination with richer models, leads to modern learned ranking functions.

## Zones in ranked models

Weighted zone scoring uses only whether each zone matches. The rest of this topic develops scores based on how often each term occurs and how informative it is, beginning with [[tf-idf|TF-IDF]]. The two ideas combine naturally. A score can be computed per zone with TF-IDF and the zone scores combined with weights. Or, as in [[bm25f|BM25F]] (Robertson, Zaragoza, and Taylor, 2004), term frequencies from different zones can be weighted and summed before a single score is computed. Web search engines weight the title and the anchor text of incoming links separately from the body (see [[how-web-search-answers-a-query|how a web search engine answers a query]]), and enterprise and product search engines commonly weight titles and other fields.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 6.1. Cambridge University Press.
- Robertson, S., Zaragoza, H., and Taylor, M. (2004). Simple BM25 extension to multiple weighted fields. In *Proceedings of CIKM 2004*, 42–49.
