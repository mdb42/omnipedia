---
title: Pseudo-Relevance Feedback
summary: Relevance feedback without a searcher. Assuming the top-ranked documents are relevant and expanding the query from them, the main methods from Croft and Harper to relevance models, an expansion traced term by term on three queries, experiments on Cranfield showing average gains and per-query losses, tuning on held-out queries, query drift in detail, and when to apply it.
tags: information retrieval, relevance feedback, query expansion, probabilistic models
topic: probabilistic-retrieval
---

In the [[relevance-feedback|relevance feedback]] article, a searcher read the top ten results for Cranfield query 180, *how does scale height vary with altitude in an atmosphere*, and marked three of them relevant. From them the system learned words the searcher never typed: *perigee*, *orbit*, *satellite*, *density*. Searchers rarely do that much work. Could the system instead assume its own top results are relevant, and learn the same words from them?

**Pseudo-relevance feedback**, also called blind feedback, does that. It runs the query, *assumes* that the top $k$ results are relevant, applies a feedback method to them as if a searcher had judged them, and runs the revised query. When the initial ranking is good, the top documents are mostly relevant, and the terms drawn from them bring in relevant documents that use different words from the query. When the initial ranking is poor, the method learns from the wrong documents and makes the results worse. That tension defines the technique: a consistent average gain, with a substantial minority of failures.

Here is the route. First we survey the main methods. Then we trace one expansion on query 180, on a noisier query, and on the unit's running query 185. Next we measure it on all 225 Cranfield queries: who gains, who loses, and how to choose its settings fairly. Finally we take apart one failure, query drift, and ask when feedback should be applied at all.

## Methods

**Probabilistic feedback.** Croft and Harper (1979) used the top-ranked documents to estimate the [[binary-independence-model|Binary Independence Model]]'s probability $p_t$, which is unknown without judgments. The top $k$ documents stand in for the relevant set. The Robertson–Spärck Jones weight is computed from them, with $S = k$ and $s$ the number of the top $k$ that contain the term. A query term found in all of the top documents gains weight, and one found in few of them loses it. No new terms are added.

**Term-based expansion.** More commonly, candidate terms from the top $k$ documents are scored by how frequent they are in those documents, often multiplied by their IDF. The highest-scoring terms are added to the query with a reduced weight. Rocchio's formula is one instance, with the top $k$ documents as the relevant set and no nonrelevant set.

**Local context analysis** (Xu and Croft, 1996) chose expansion terms by how often they co-occurred with query terms in the top-ranked *passages*. Working with passages reduced the influence of off-topic parts of long documents.

**Relevance models** (Lavrenko and Croft, 2001) put pseudo-relevance feedback on a probabilistic footing within [[language-models-for-retrieval|language modeling]]. They estimate a distribution over words for the relevant class, weighting each top document by how well it matches the query. The variant called **RM3** (Abdul-Jaleel et al., 2004) interpolates the estimated relevance model with the original query. It became a standard strong baseline. Lin (2018) argued that neural ranking papers often reported gains over weak baselines. He showed that a well-tuned BM25 with RM3 matched or exceeded the neural results reported in two such papers.

## The expansion used here, traced

The experiments below use the simplest method, term-based expansion on top of [[okapi-bm25|BM25]], in four steps:

1. Rank with BM25 ($k_1 = 1.2$, $b = 0.75$) and take the top $k$ documents.
2. Score every term in those documents by $\sum_{d \in \text{top } k} \frac{\mathit{tf}_{t,d}}{L_d} \times \mathrm{IDF}(t)$: its frequency in each top document divided by the document's length $L_d$, summed, times its BM25 IDF. Dividing by length keeps one long document from dominating. Multiplying by IDF demotes words that are frequent everywhere.
3. Take the $n$ highest-scoring terms that are not already in the query.
4. Score documents with BM25 over the original terms plus the expansion terms. Each expansion term's contribution is multiplied by an expansion weight $w < 1$.

Throughout this section, $k = 10$, $n = 10$ and $w = 0.5$.

### Query 180, without a searcher

BM25's top 10 for query 180 holds the same three relevant abstracts the searcher marked (616, 617 and 622) and seven nonrelevant ones. Pseudo-relevance feedback treats all ten as relevant. Its ten expansion terms, with their scores rounded to three decimals:

| Expansion term | Score | In how many of the top 10 | In how many of the 3 relevant |
|---|---|---|---|
| orbit | 0.806 | 6 | 3 |
| satellit | 0.732 | 6 | 3 |
| perige | 0.659 | 6 | 3 |
| h | 0.649 | 4 | 2 |
| densiti | 0.428 | 7 | 3 |
| air | 0.419 | 6 | 3 |
| eccentr | 0.359 | 4 | 1 |
| km | 0.324 | 3 | 3 |
| oblat | 0.312 | 3 | 1 |
| contract | 0.281 | 3 | 0 |

Six of the ten, *orbit*, *satellit*, *perige*, *densiti*, *air* and *km*, are among the ten offer-weight terms that the searcher's judgments produced. Three of the seven nonrelevant abstracts (548, 613 and 614) help: they are a series on the contraction of satellite orbits under air drag, close in subject to the relevant ones. They also add *eccentr*, *oblat* and *contract*, which the relevant abstracts use less or not at all.

The four relevant abstracts outside the top 10 all move up: 621 from rank 30 to 8, 620 from 16 to 9, 1150 from 19 to 10, and 619 from 63 to 14. Average precision rises from 0.392 to 0.546. No searcher has seen anything, so the whole ranking counts and no residual collection is needed.

### Query 2: a noisier expansion

Query 180 is a good case, since six of its top ten abstracts share one subject. For Cranfield query 2, "what are the structural and aeroelastic problems associated with flight of high speed aircraft", the top 10 documents contain 5 relevant ones. The highest-scoring terms in them are, rounded to three or four decimals:

| Term | In query | $\sum \mathit{tf}/L$ | IDF | Score | Top-10 documents containing it |
|---|---|---|---|---|---|
| aircraft | yes | 0.2236 | 2.975 | 0.665 | 8 |
| aeroelast | yes | 0.1351 | 4.327 | 0.585 | 5 |
| structur | yes | 0.1721 | 2.567 | 0.442 | 4 |
| flight | yes | 0.1788 | 2.336 | 0.418 | 8 |
| high | yes | 0.1585 | 1.779 | 0.282 | 6 |
| aerodynam | | 0.1272 | 2.055 | 0.261 | 6 |
| speed | yes | 0.1666 | 1.566 | 0.261 | 6 |
| thermo | | 0.0426 | 5.992 | 0.255 | 1 |
| dure | | 0.0721 | 3.323 | 0.240 | 3 |
| model | | 0.1043 | 2.066 | 0.215 | 5 |
| problem | yes | 0.1419 | 1.466 | 0.208 | 7 |
| research | | 0.0647 | 3.176 | 0.206 | 4 |
| plant | | 0.0329 | 5.741 | 0.189 | 1 |
| angular | | 0.0323 | 5.741 | 0.185 | 1 |
| airplan | | 0.0459 | 3.827 | 0.176 | 2 |
| wing | | 0.0938 | 1.822 | 0.171 | 3 |
| control | | 0.0537 | 3.126 | 0.168 | 5 |

The query's own terms dominate the top of the list, as they should, since BM25 retrieved the documents for containing them. Skipping those, the ten expansion terms are *aerodynam*, *thermo*, *dure*, *model*, *research*, *plant*, *angular*, *airplan*, *wing*, and *control*. Several are sensible. Others show the scoring's weak points:

- *thermo*, *plant*, and *angular* each occur in only one of the ten documents. They qualify through a high IDF.
- *dure* (from *during*) and *research* are generic words that happened to be frequent there.

A rule that required a term to occur in at least two of the top documents would remove the first three. With the expansion, the query's average precision rises from 0.223 to 0.249.

### Query 185: little room to improve

For the unit's running query, *experimental studies on panel flutter*, BM25 already puts six of the nine relevant abstracts in the top 10, for an average precision of 0.784 (see [[okapi-bm25|Okapi BM25]]).

**Check your understanding.** Six of the ten documents that feedback learns from are relevant, more than for query 180 or query 2. Should query 185 gain the most?

It loses a little, falling to 0.764. Some expansion terms, such as *buckl*, *width* and *length*, occur in most of the relevant abstracts in the top 10. But the highest-scoring one, *statu*, comes largely from the nonrelevant abstract 864, "status of flutter of flat and curved panels", which uses it three times in 35 tokens. Dividing by length makes a short document's words count heavily. *Piston* comes from a single nonrelevant abstract on piston theory. The relevant abstracts trade places (858 rises from rank 5 to 1, 856 falls from 1 to 7), and two of the three below the top 10 drift down. A ranking that is already good has little to gain and something to lose.

## An experiment on Cranfield

On the Cranfield collection, with the setup of [[comparing-ranking-models|comparing ranking models]], the expansion was run with four settings. Results across all 225 queries:

| Top $k$ | Expansion terms | Expansion weight | MAP (baseline 0.307) | Queries improved | Queries harmed | $p$ |
|---|---|---|---|---|---|---|
| 10 | 10 | 0.5 | 0.324 | 128 | 91 | 0.021 |
| 5 | 10 | 0.5 | 0.328 | 130 | 90 | 0.002 |
| 10 | 20 | 0.5 | 0.317 | 122 | 99 | 0.234 |
| 10 | 10 | 1.0 | 0.316 | 108 | 111 | 0.322 |

The $p$ values are from a paired randomization test against BM25 without feedback (see [[significance-testing|significance testing]]). Several patterns appear:

- **The average gain is real but modest.** The first setting, chosen in advance, raised MAP from 0.307 to 0.324, significant at the 0.05 level. The best of the four, 0.328, was selected on the same queries it is reported on. So it slightly overstates what a tuned setting would achieve on new queries.
- **Many queries are harmed.** In every setting, feedback hurt at least 90 of the 225 queries. The average conceals a large redistribution: many queries gain, many lose.
- **Conservative settings work better.** Fewer feedback documents, fewer expansion terms, and a lower weight for the added terms gave the best results. With expansion terms weighted equally with the original query, feedback harmed more queries than it helped. The average gain was then no longer significant.

{{figure: per-query.svg | Left: the change in average precision for each of the 225 queries with the first setting (10 documents, 10 terms, weight 0.5), sorted. Notice that the 91 harmed queries (orange) nearly balance the 128 improved ones (blue), and the losses reach almost as far as the gains. Right: the same changes grouped by how many of the initial top 10 were relevant, with each group's mean as a bar. Queries with 3 or 4 relevant documents in their top 10 gain the most on average; with fewer, the mean gain is close to zero and the spread in both directions is wide.}}

### When the assumption holds

The figure's right panel tests the premise of the method directly.

**Check your understanding.** Queries with no relevant document in their top 10 give feedback nothing but wrong examples. Should most of them be harmed?

Not on Cranfield: 18 of those 32 queries improve. The full grouping:

| Relevant in top 10 | Queries | Mean change in AP | Improved | Harmed |
|---|---|---|---|---|
| 0 | 32 | +0.004 | 18 | 14 |
| 1 | 50 | +0.013 | 28 | 20 |
| 2 | 51 | +0.003 | 22 | 25 |
| 3 | 44 | +0.030 | 29 | 15 |
| 4 | 21 | +0.051 | 16 | 5 |
| 5 or more | 27 | +0.025 | 15 | 12 |

The trend is there, but it is noisy. Queries with three or four relevant documents among the ten gain the most; query 180, with three, is one of them. Queries with none gain almost nothing on average (+0.004), yet more improve than not: a document that is not judged relevant can still be about the right subject and supply useful terms. Queries with five or more gain less than those with four, perhaps because their initial rankings leave less room to improve, as query 185's did. The connection between the initial ranking and the gain is real but too weak to predict an individual query's fate. Selective feedback, discussed below, runs into that difficulty.

Could a better setting than these be found without fooling ourselves?

### Tuning on held-out queries

To choose a setting fairly, the queries were split as in [[comparing-ranking-models|comparing ranking models]] into 112 development and 113 test queries. A grid of $k \in \{3, 5, 10, 20\}$, $n \in \{5, 10, 20, 30\}$, and $w \in \{0.25, 0.5, 1.0\}$ was evaluated on the development queries. The best setting, $k = 3$, $n = 10$, $w = 0.5$, raised their MAP from 0.316 to 0.354.

**Check your understanding.** The tuned setting gained 0.038 on the development queries. How much should we expect on the test queries?

About half. On the test queries, the same setting raised MAP from 0.297 to 0.317, a gain of 0.019, with 59 queries improved and 49 harmed ($p = 0.060$). The first setting, chosen in advance, gave 0.306 on the same test queries. So tuning more than doubles the gain on unseen queries here, but on 113 queries that gain is not quite significant.

{{figure: grid.svg | MAP on all 225 queries for each number of feedback documents (rows) and expansion terms (columns), with expansion weight 0.5. Every cell beats BM25 alone (0.307) except three in the top row. Notice that row: with 20 feedback documents, adding more terms lowers MAP steadily, to 0.293 with 30 terms. The best cells use 3 to 5 documents.}}

The grid shows the same conservatism as the table. Using 20 feedback documents lets in documents ranked 11 to 20, which on Cranfield are more often nonrelevant than relevant. Every extra expansion term drawn from them makes the query worse.

### Probabilistic feedback without expansion

Croft and Harper's method reweights the query's own terms, using the top $k$ as the relevant set, and adds nothing. It gives smaller gains:

- With BM25 (the RSJ weight replacing BM25's IDF), MAP rose from 0.307 to 0.318 with $k = 5$ ($p = 0.024$) and to 0.315 with $k = 10$ ($p = 0.12$).
- With the BIM, the setting it was designed for, MAP rose from 0.220 to 0.243 with $k = 10$ ($p < 0.001$), improving 137 queries and harming 75.

As with explicit feedback, reweighting alone helps, but adding terms helps more.

## Query drift

The failures have a common cause. If the top documents are not mostly relevant, the expansion terms come from whatever they are about, and the revised query moves toward that subject. This is **query drift**.

The worst case in the experiment was query 134, which asks "is it possible to correlate the results on the creep buckling of widely different structures within the framework of a single theory". It has two relevant documents. The initial BM25 ranking put one of them, document 1028 ("note on creep buckling of columns"), first, and the other at rank 42. That gives an average precision of $(1/1 + 2/42)/2 = 0.524$. The other nine documents of the top 10 were nonrelevant. Among them were:

- four papers titled "principles of creep buckling weight-strength analysis" (one adding "of aircraft structures");
- two other notes on the creep buckling of columns;
- a unified theory of creep buckling under normal loads.

Pseudo-relevance feedback treated all ten as relevant. The expansion terms, and how many of the top 10 contain each:

| Expansion term | In how many of the top 10 | In the relevant document 1028 |
|---|---|---|
| column | 8 | yes |
| imperfect | 3 | no |
| principl | 4 | no |
| weight | 4 | no |
| hoop | 1 | no |
| strength | 4 | no |
| initi | 4 | no |
| load | 5 | no |
| analysi | 5 | no |
| transient | 3 | yes |

Eight of the ten terms come only from nonrelevant documents. Several of them, *principl*, *weight*, *strength*, and *analysi*, are the vocabulary of the weight-strength analysis papers. The revised query retrieved more of those papers:

- after feedback, the top 7 are all nonrelevant;
- document 1028 falls to rank 8;
- the second relevant document moves only from 42 to 39.

Average precision falls to $(1/8 + 2/39)/2 = 0.088$. The query has drifted from correlating creep buckling across structures toward the design of structures for weight and strength. That is a neighboring subject, and its top documents happened to share it. Its loss of 0.436 is the largest of the 225.

Even successful expansions carry noise, as the trace of query 2 above showed: about half of its expansion terms were generic or came from a single document. Feedback succeeds when the useful terms outweigh the noise. That is likelier when the top documents agree with one another and with the query.

The [[relevance-feedback|relevance feedback]] article's interactive plane shows the geometry. Mark the nonrelevant documents as relevant there, which is in effect what pseudo-relevance feedback does when its assumption fails. The query then turns toward them instead of away.

## When to apply it

Pseudo-relevance feedback helps queries whose initial results are good and hurts queries whose initial results are poor. So the ideal system would apply it selectively. **Query performance prediction** estimates, without judgments, how good a query's initial results are. One example is the clarity score of Cronen-Townsend, Zhou, and Croft (2002). It measures how different the language of the top documents is from the collection as a whole. Such predictions can decide whether to apply feedback or how strongly to weight it.

In practice, predictions are noisy enough that many systems apply feedback uniformly with conservative settings, accepting some losses for the average gain. The Cranfield grouping above illustrates why. Even knowing the true number of relevant documents in the top 10, which no predictor does, separates the winners from the losers only weakly.

Pseudo-relevance feedback has a cost as well: a second retrieval with a query several times longer, which can take longer than the first retrieval did. In systems that rerank with neural models, its role has partly shifted. It may be used to expand queries before first-stage retrieval, where improving recall matters most. Or it may be replaced by learned query or document expansion.

## What we have learned

Assuming the top results are relevant lets feedback run without a searcher. On query 180 it recovered six of the searcher's ten expansion terms and raised average precision from 0.392 to 0.546. Over all of Cranfield, conservative settings raised BM25's MAP from 0.307 to 0.324, while harming 91 queries. Query 185, already near its best, lost a little; query 134 drifted toward its nonrelevant neighbors.

Feedback of either kind learns new words only after a first retrieval, from documents the query happened to find. Could a system know in advance which words go together, and add them before the query runs? [[query-expansion|Query expansion]] takes up that question, and returns to pseudo-relevance feedback in the language modeling framework.

## References

- Abdul-Jaleel, N., Allan, J., Croft, W. B., Diaz, F., Larkey, L., Li, X., Smucker, M. D., and Wade, C. (2004). UMass at TREC 2004: Novelty and HARD. In *Proceedings of TREC 2004*.
- Croft, W. B., and Harper, D. J. (1979). Using probabilistic models of document retrieval without relevance information. *Journal of Documentation*, 35(4), 285–295.
- Cronen-Townsend, S., Zhou, Y., and Croft, W. B. (2002). Predicting query performance. In *Proceedings of SIGIR 2002*, 299–306.
- Lavrenko, V., and Croft, W. B. (2001). Relevance-based language models. In *Proceedings of SIGIR 2001*, 120–127.
- Lin, J. (2018). The neural hype and comparisons against weak baselines. *SIGIR Forum*, 52(2), 40–51.
- Xu, J., and Croft, W. B. (1996). Query expansion using local and global document analysis. In *Proceedings of SIGIR 1996*, 4–11.
