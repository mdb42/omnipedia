---
title: Bayesian Inference Networks
summary: Retrieval as probabilistic inference in a network of documents, terms, query concepts, and the information need. The structure of the Turtle-Croft network, how term beliefs are estimated, the operators of the INQUERY query language computed on an example, and the model's descendants in Indri.
tags: information retrieval, probabilistic models, Bayesian networks, INQUERY
topic: probabilistic-retrieval
---

The [[binary-independence-model|Binary Independence Model]] and [[okapi-bm25|BM25]] estimate the probability of relevance from the query terms a document contains, treating the terms as independent and the query as a flat list. Real information needs have structure. A searcher may want documents about heat transfer *or* heat flux, *and* about turbine blades. They may count a phrase as more important than its separate words, or one concept as twice as important as another. **Bayesian inference networks**, introduced to retrieval by Howard Turtle and W. Bruce Croft (1990, 1991), represent such structure explicitly. Documents, terms, query concepts, and the information need become nodes in a network, and ranking becomes probabilistic inference: for each document, compute the belief that observing it satisfies the information need.

The model was implemented in the INQUERY system (Callan, Croft, and Harding, 1992), which performed strongly in early TREC evaluations, and its query language survives in the Indri search engine.

## Bayesian networks in brief

A **Bayesian network** is a directed acyclic graph whose nodes are random variables and whose edges express direct dependence. Each node has a conditional probability distribution given its parents. The joint distribution of all the variables factorizes into these local distributions, which makes it possible to represent a complicated distribution compactly and to compute the probability of one variable given evidence about others. In general, inference in such networks is computationally hard. The retrieval network is structured so that the computation needed for ranking is simple.

## The retrieval network

The Turtle-Croft network has two parts (Turtle and Croft, 1991).

The **document network** is built once, at indexing time:

- **document nodes** $d_j$, one per document, representing the event that the document is observed;
- **representation nodes** $r_k$, one per index term or concept, representing the event that the concept is present.

An edge from $d_j$ to $r_k$ carries the probability that the concept is present given the document, the term's **belief** in that document. The original network also has text representation nodes between the two layers, one for each form of a document's text, such as an abstract or a full text. With one text form per document, as assumed here, they can be left out.

The **query network** is built for each query:

- **query concept nodes**, which combine representation nodes according to the query's operators;
- **query nodes**, one for each query, when several formulations of the same need are combined;
- a single **information need node** $I$ at the top.

To rank documents, each document node in turn is set to true, meaning that this document is observed, with all others false. The beliefs are then propagated up through the network to compute $P(I \mid d_j)$. Documents are ranked by that belief. Since only one document is observed at a time and each representation node depends only on that document, propagation reduces to evaluating the query's operators on the term beliefs, which is fast.

## Estimating term beliefs

The belief that concept $r_k$ is present in document $d_j$ is estimated from term statistics, in the spirit of [[tf-idf|TF-IDF]]. INQUERY's default form combined a normalized term frequency and a normalized IDF with a **default belief**:

$$\mathrm{bel}(r_k \mid d_j) = \alpha + (1 - \alpha) \cdot \mathit{ntf}_{k,j} \cdot \mathit{nidf}_k,$$

with $\alpha = 0.4$. Here $\mathit{ntf}$ is a saturating, length-normalized term frequency between 0 and 1, and $\mathit{nidf}$ is IDF scaled to lie between 0 and 1. The default belief means that a term absent from a document still has belief 0.4 rather than 0. Absence of a word is weak evidence that the concept is absent, since the document may express it in other words. This choice makes a strict conjunction partly satisfiable by a document that lacks one term, softening the AND operator in the way the worked example below shows.

## Query operators

The query network combines beliefs with operators, each a canonical form of conditional probability that avoids specifying an exponentially large table. For parent beliefs $p_1, \dots, p_n$, the main INQUERY operators are:

| Operator | Belief | Meaning |
|---|---|---|
| `#and` | $\prod_i p_i$ | all concepts present, treated as independent |
| `#or` | $1 - \prod_i (1 - p_i)$ | at least one concept present |
| `#not` | $1 - p$ | concept absent |
| `#sum` | $\frac{1}{n} \sum_i p_i$ | average evidence |
| `#wsum` | $\sum_i w_i p_i \,/\, \sum_i w_i$ | weighted average |
| `#max` | $\max_i p_i$ | strongest single concept |

With beliefs restricted to 0 and 1, `#and`, `#or`, and `#not` reduce to Boolean logic. With graded beliefs they give graded scores. `#sum` and `#wsum` behave like the vector space model's weighted sums. One network thus contains the Boolean, vector space, and probabilistic approaches as special cases, which was one of the model's main theoretical attractions. Turtle and Croft (1991) showed that combining several formulations of the same query, such as a natural language and a Boolean version, in one network improved effectiveness over any one alone.

### A worked example

A document has beliefs 0.62 for *heat*, 0.55 for *transfer*, and 0.48 for *flux*. For the query structure *heat* and (*transfer* or *flux*):

| Query | Belief |
|---|---|
| `#or(transfer flux)` | $1 - (1 - 0.55)(1 - 0.48) = 0.766$ |
| `#and(heat #or(transfer flux))` | $0.62 \times 0.766 = 0.475$ |
| `#sum(heat #or(transfer flux))` | $(0.62 + 0.766)/2 = 0.693$ |
| `#wsum(2 heat 1 #or(transfer flux))` | $(2 \times 0.62 + 0.766)/3 = 0.669$ |
| `#max(heat #or(transfer flux))` | 0.766 |

A second document contains *heat* with belief 0.62 but neither *transfer* nor *flux*. Both get the default belief 0.4, so `#or` gives $1 - 0.6 \times 0.6 = 0.64$, and `#and` gives $0.62 \times 0.64 = 0.397$. The document ranks below the first, which matched more of the query, but it is not excluded, as it would be by a Boolean AND.

## Strengths and limits

The inference network gave retrieval a single probabilistic framework in which several kinds of evidence could be combined. These included multiple document representations, multiple query formulations, phrases, proximity operators, and field restrictions. Its structured query language let expert searchers state their needs precisely and still receive ranked results, a combination that suited professional search well.

Its limits are the usual ones for probabilistic models. The operators assume independence among their inputs, which is no more true here than in the BIM, so the network models the structure of the query rather than dependence between terms. Term beliefs come from heuristic formulas rather than estimated probabilities, with constants such as the default belief tuned by experiment, and the network's structure is fixed by the query language rather than learned.

## Descendants

The model's query language and combination of evidence carried forward. Metzler and Croft (2004) combined inference networks with [[language-models-for-retrieval|language models]], keeping most of INQUERY's operators but estimating the beliefs at the representation nodes from smoothed language models instead of the TF-IDF formula. The combined model was implemented in the **Indri** search engine (Croft, Metzler, and Strohman, 2010, §7.4). Indri's structured queries, with operators for phrases, unordered windows, weighted combinations, and fields, were widely used in research. They form the basis of influential models of term dependence, which reward query terms that appear near one another, such as the Markov random field model of Metzler and Croft (2005). In that sense the inference network's main legacy is a language for expressing how evidence should be combined, which [[learning-to-rank|learning to rank]] later replaced with combinations learned from data.

## References

- Callan, J. P., Croft, W. B., and Harding, S. M. (1992). The INQUERY retrieval system. In *Proceedings of the Third International Conference on Database and Expert Systems Applications (DEXA)*, 78–83.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, section 7.4. Addison-Wesley.
- Metzler, D., and Croft, W. B. (2004). Combining the language model and inference network approaches to retrieval. *Information Processing and Management*, 40(5), 735–750.
- Metzler, D., and Croft, W. B. (2005). A Markov random field model for term dependencies. In *Proceedings of SIGIR 2005*, 472–479.
- Turtle, H., and Croft, W. B. (1990). Inference networks for document retrieval. In *Proceedings of SIGIR 1990*, 1–24.
- Turtle, H., and Croft, W. B. (1991). Evaluation of an inference network-based retrieval model. *ACM Transactions on Information Systems*, 9(3), 187–222.
