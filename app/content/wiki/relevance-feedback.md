---
title: Relevance Feedback
summary: Improving a query from the searcher's judgments of initial results. Rocchio's vector-space method and probabilistic reweighting with the Robertson-Spärck Jones weight, choosing expansion terms, evaluating on the residual collection, an experiment on the Cranfield collection, and why explicit feedback is rarely used.
tags: information retrieval, relevance feedback, query expansion, probabilistic models
topic: probabilistic-retrieval
---

Searchers often find it hard to write a query that describes what they want, but easy to recognize a good document when they see one. **Relevance feedback** exploits that asymmetry. The system shows initial results, the searcher marks some of them relevant or not, and the system uses those judgments to build a better query and search again. The judgments supply what the original query lacked: examples of the vocabulary that relevant documents actually use.

Relevance feedback is one of the oldest ideas in retrieval and one of the most reliably effective, and it connects the course's two families of models. This article describes how feedback works in the vector space and probabilistic models, how to evaluate it fairly, and what an experiment on the Cranfield collection shows.

## Two ways to use judgments

Judgments can improve a query in two ways:

- **Reweighting** changes the weights of the terms already in the query. A query term found in most of the judged relevant documents should count for more, and one found mostly in nonrelevant documents for less.
- **Expansion** adds new terms drawn from the relevant documents. If the relevant documents keep using *nozzle* and *thrust* while the query said *rocket engine*, adding those words lets the query find relevant documents that never use the original ones. That addresses [[what-is-information-retrieval|vocabulary mismatch]] directly.

### In the vector space model: Rocchio

Rocchio's method (Rocchio, 1971), described with a worked example in [[vector-space-model-limits|strengths and limits of the vector space model]], moves the query vector toward the centroid of the judged relevant documents and away from the centroid of the judged nonrelevant ones. Because the centroids contain every term of the judged documents, Rocchio both reweights and expands. In practice the expansion is usually limited to the highest-weighted new terms.

### In the probabilistic model: the RSJ weight

The [[binary-independence-model|Binary Independence Model]] was designed for feedback. Its term weight

$$c_t = \log \frac{(s + \tfrac12) / (S - s + \tfrac12)}{(\mathit{df}_t - s + \tfrac12) / (N - \mathit{df}_t - S + s + \tfrac12)}$$

uses $S$, the number of documents judged relevant, and $s$, the number of those that contain term $t$. Without judgments, $S = s = 0$ and the weight reduces to an IDF. With judgments, terms that occur in many relevant documents gain weight. The BIM article's example shows *fish* rising from 1.39 to 3.28 when nine of ten relevant documents contain it. In [[okapi-bm25|BM25]], the same weight replaces the IDF component.

For expansion, candidate terms from the relevant documents must be ranked. Robertson (1990) proposed ranking them by their **offer weight**, $s \times c_t$, which balances how strongly a term indicates relevance against how many relevant documents it would help find. The top 10 to 30 candidates are typically added.

## Evaluating feedback fairly

Measuring feedback naively overstates it. After feedback, the documents the searcher judged relevant will rank at the top of the new results, so measures computed over the whole ranking improve even if the new query finds nothing new. The searcher has already seen those documents, so their reappearance is worth nothing.

The standard remedy is **residual collection** evaluation (Manning, Raghavan, and Schütze, 2008, §9.1.5). Remove the documents the searcher judged from the collection, and evaluate both the original ranking and the feedback ranking on what remains. The question becomes whether feedback helps find relevant documents the searcher has not yet seen. Residual scores are lower than full-collection scores, because the easiest relevant documents have been removed, so only before-and-after comparisons on the same residual collection are meaningful.

## An experiment on Cranfield

The Cranfield collection has 1,400 documents and 225 queries with relevance judgments. Each query was run with three models, using the setup of [[comparing-ranking-models|comparing ranking models]]. The judgments for the top 10 documents were then treated as the searcher's feedback, and feedback queries were evaluated on the residual collection:

| Method | Residual MAP before | Residual MAP after | Queries improved | Queries harmed |
|---|---|---|---|---|
| BIM, reweighted with the RSJ weight | 0.095 | 0.140 | 112 | 32 |
| BM25, with the RSJ weight replacing IDF | 0.115 | 0.157 | 133 | 59 |
| TF-IDF, with Rocchio ($\alpha = 1$, $\beta = 0.75$, $\gamma = 0.15$) | 0.114 | 0.258 | 151 | 45 |

All three improvements are statistically significant by a paired randomization test (see [[significance-testing|significance testing]]). Three observations follow:

- **Feedback works.** Even reweighting alone, without adding any terms, raises the BIM's residual effectiveness by nearly half, and BM25's by more than a third.
- **Expansion matters more than reweighting.** Rocchio, which adds terms from the judged documents, more than doubles residual MAP. The two reweighting methods only change the influence of the original query words. On a collection of technical abstracts, where relevant documents use a specialized vocabulary the query may not, new terms are the larger gain.
- **Feedback needs something to learn from.** For 56 of the 225 queries, the BIM's top 10 contained no relevant document. Feedback then has no positive examples, and the reweighted query can only move away from the nonrelevant ones.

## Why searchers rarely use it

Despite its effectiveness, explicit relevance feedback is rarely used in practice. Studies of web search logs found that few searchers used "more like this" features even when they were offered (Spink, Jansen, and Ozmultu, 2000). Judging documents takes effort, and searchers prefer to reformulate the query themselves. Feedback queries are also long, which makes them slower to evaluate. And searchers may not understand why the new results differ, which reduces trust.

The idea survived in less demanding forms:

- **Implicit feedback** infers judgments from behavior, such as clicks and dwell time, rather than asking for them (see [[online-evaluation|online evaluation]]).
- **Interactive query expansion** suggests expansion terms, or related queries, and lets the searcher choose.
- **[[pseudo-relevance-feedback|Pseudo-relevance feedback]]** assumes the top results are relevant and applies feedback with no searcher involvement at all.
- **Professional search** still uses explicit feedback heavily. Technology-assisted review in legal discovery is relevance feedback run until a recall target is met (see [[search-in-professional-domains|search in professional domains]]).

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 9. Cambridge University Press.
- Robertson, S. E. (1990). On term selection for query expansion. *Journal of Documentation*, 46(4), 359–364.
- Robertson, S. E., and Spärck Jones, K. (1976). Relevance weighting of search terms. *Journal of the American Society for Information Science*, 27(3), 129–146.
- Rocchio, J. J. (1971). Relevance feedback in information retrieval. In G. Salton (Ed.), *The SMART Retrieval System: Experiments in Automatic Document Processing*, 313–323. Prentice-Hall.
- Spink, A., Jansen, B. J., and Ozmultu, H. C. (2000). Use of query reformulation and relevance feedback by Excite users. *Internet Research*, 10(4), 317–328.
