---
title: Pseudo-Relevance Feedback
summary: Relevance feedback without a searcher. Assuming the top-ranked documents are relevant and expanding the query from them, the main methods from Croft and Harper to relevance models, an experiment on Cranfield showing average gains and per-query losses, query drift, and when to apply it.
tags: information retrieval, relevance feedback, query expansion, probabilistic models
topic: probabilistic-retrieval
---

[[relevance-feedback|Relevance feedback]] works, but searchers rarely provide the judgments it needs. **Pseudo-relevance feedback**, also called blind feedback, removes the searcher. Run the query, *assume* that the top $k$ results are relevant, apply a feedback method to them as if a searcher had judged them, and run the revised query. When the initial ranking is good, the top documents are mostly relevant, and the expansion terms drawn from them bring in relevant documents that share their vocabulary rather than the query's. When the initial ranking is poor, the method learns from the wrong documents and makes the results worse. That tension, a consistent average gain with a substantial minority of failures, defines the technique.

## Methods

**Probabilistic feedback.** Croft and Harper (1979) proposed using the top-ranked documents to estimate the [[binary-independence-model|Binary Independence Model]]'s probability $p_t$, which is unknown without judgments. The top $k$ documents stand in for the relevant set, and the Robertson–Spärck Jones weight is computed from them.

**Term-based expansion.** More commonly, candidate terms from the top $k$ documents are scored by how frequent they are in those documents, often multiplied by their IDF. The highest-scoring terms are added to the query with a reduced weight. Rocchio's formula, with the top $k$ documents as the relevant set and no nonrelevant set, is one instance.

**Local context analysis** (Xu and Croft, 1996) chose expansion terms by how often they co-occurred with query terms in the top-ranked *passages*, which reduced the influence of off-topic parts of long documents.

**Relevance models** (Lavrenko and Croft, 2001) put pseudo-relevance feedback on a probabilistic footing within [[language-models-for-retrieval|language modeling]]. They estimate a distribution over words for the relevant class, weighting each top document by how well it matches the query. The variant called **RM3** (Abdul-Jaleel et al., 2004), which interpolates the estimated relevance model with the original query, became a standard strong baseline. Lin (2018) argued that neural ranking papers often reported gains over weak baselines, and showed that a well-tuned BM25 with RM3 matched or exceeded the neural results reported in two such papers.

## An experiment on Cranfield

On the Cranfield collection, with BM25 as the initial ranking and the setup of [[comparing-ranking-models|comparing ranking models]], the following expansion was tested. Take the top $k$ documents and score every term in them by its summed, length-normalized frequency across those documents, times its IDF. Add the highest-scoring terms that are not already in the query, with BM25 weights scaled by an expansion weight. Results across all 225 queries:

| Top $k$ | Expansion terms | Expansion weight | MAP (baseline 0.307) | Queries improved | Queries harmed | $p$ |
|---|---|---|---|---|---|---|
| 10 | 10 | 0.5 | 0.324 | 128 | 91 | 0.021 |
| 5 | 10 | 0.5 | 0.328 | 130 | 90 | 0.002 |
| 10 | 20 | 0.5 | 0.317 | 122 | 99 | 0.234 |
| 10 | 10 | 1.0 | 0.316 | 108 | 111 | 0.322 |

The $p$ values are from a paired randomization test against BM25 without feedback. Several patterns appear:

- **The average gain is real but modest.** The first setting, chosen in advance, raised MAP from 0.307 to 0.324, significant at the 0.05 level. The best of the four, 0.328, was selected on the same queries it is reported on, so it slightly overstates what a tuned setting would achieve on new queries.
- **Many queries are harmed.** In every setting, feedback hurt at least 90 of the 225 queries. The average conceals a large redistribution: many queries gain, many lose.
- **Conservative settings work better.** Fewer feedback documents, fewer expansion terms, and a lower weight for the added terms gave the best results. With expansion terms weighted equally with the original query, feedback harmed more queries than it helped, and the average gain was no longer significant.

## Query drift

The failures have a common cause. If the top documents are not mostly relevant, the expansion terms come from whatever they are about, and the revised query moves toward that subject. This is **query drift**. The worst case in the experiment was query 134, which asks whether creep buckling results for different structures can be correlated within a single theory. The initial BM25 ranking scored well, with an average precision of 0.524, but only one of its top 10 documents was relevant. The expansion added terms such as *column*, *imperfection*, *hoop*, *strength*, and *load*, the vocabulary of the nonrelevant documents about the creep buckling of columns and weight-strength analysis. The revised query retrieved more of those, and average precision fell to 0.088.

Even successful expansions carry noise. For query 2, about structural and aeroelastic problems of high-speed aircraft, the added terms were *aerodynamic*, *thermo*, *during*, *model*, *research*, *plant*, *angular*, *airplane*, *wing*, and *control*. Several are sensible, and others, such as *during* and *research*, are generic words that happened to be frequent in the top documents.

## When to apply it

Since pseudo-relevance feedback helps queries whose initial results are good and hurts queries whose initial results are poor, the ideal system would apply it selectively. **Query performance prediction** estimates, without judgments, how good a query's initial results are. One example is the clarity score of Cronen-Townsend, Zhou, and Croft (2002), which measures how different the language of the top documents is from the collection as a whole. Such predictions can decide whether to apply feedback or how strongly to weight it. In practice, predictions are noisy enough that many systems apply feedback uniformly with conservative settings, accepting some losses for the average gain.

Pseudo-relevance feedback has a cost as well: a second retrieval with a query several times longer, which can take longer than the first retrieval did. In systems that rerank with neural models, its role has partly shifted. It may be used to expand queries before first-stage retrieval, where improving recall matters most. Or it may be replaced by learned query or document expansion.

## References

- Abdul-Jaleel, N., Allan, J., Croft, W. B., Diaz, F., Larkey, L., Li, X., Smucker, M. D., and Wade, C. (2004). UMass at TREC 2004: Novelty and HARD. In *Proceedings of TREC 2004*.
- Croft, W. B., and Harper, D. J. (1979). Using probabilistic models of document retrieval without relevance information. *Journal of Documentation*, 35(4), 285–295.
- Cronen-Townsend, S., Zhou, Y., and Croft, W. B. (2002). Predicting query performance. In *Proceedings of SIGIR 2002*, 299–306.
- Lavrenko, V., and Croft, W. B. (2001). Relevance-based language models. In *Proceedings of SIGIR 2001*, 120–127.
- Lin, J. (2018). The neural hype and comparisons against weak baselines. *SIGIR Forum*, 52(2), 40–51.
- Xu, J., and Croft, W. B. (1996). Query expansion using local and global document analysis. In *Proceedings of SIGIR 1996*, 4–11.
