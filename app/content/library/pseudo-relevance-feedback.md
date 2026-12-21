---
title: Pseudo-Relevance Feedback
summary: Relevance feedback without a searcher: the top-ranked documents are assumed relevant, and the query is expanded or reweighted from them. The method's history from local feedback and Croft and Harper's reweighting to local context analysis, relevance models and RM3; one term-based expansion on BM25 traced on Cranfield queries 180, 2 and 185; all 225 queries, with gains and losses grouped by how good the first ranking was; settings chosen on held-out queries; reweighting alone, including the round-by-round estimate of the BIM's probabilities on query 185; query drift on query 134; and when to apply it. Worked problems on expansion scores, average precision and reweighting.
tags: information retrieval, relevance feedback, query expansion, probabilistic models
parent: probabilistic-retrieval
---

Pseudo-relevance feedback assumes that the top $k$ results of a first retrieval are relevant, expands or reweights the query from them, and retrieves again. On Cranfield's 225 queries, adding 10 terms from BM25's top 10 at weight 0.5 raises MAP from 0.307 to 0.324 ($p = 0.021$), improving 128 and harming 91. In a grid over them, the best settings use 3 to 5 feedback documents; with 20, weight 0.25 beats 0.5. A setting tuned on 112 queries gains 0.019 on 113 held-out ones ($p = 0.060$). The largest loss, query 134's fall from 0.524 to 0.088 in average precision, is query drift toward a neighboring subject. Limits: one small collection, one expansion method; neither any predictor tried nor the count of relevant documents in the first top 10 reliably says which queries lose.

In [[relevance-feedback|Relevance Feedback]], a searcher read the top ten results for Cranfield query 180, *how does scale height vary with altitude in an atmosphere*, and marked three of them relevant. From those three abstracts the system learned words the searcher never typed: *perigee*, *orbit*, *satellite*, *density*. Searchers rarely do that much work. BM25's top ten for query 180 holds the same three relevant abstracts, and a system that simply assumes all ten are relevant learns six of the searcher's ten expansion words from them, with no one reading anything.

**Pseudo-relevance feedback**, also called blind feedback, is that assumption made into a method. It runs the query, *assumes* that the top $k$ results are relevant, applies a feedback method to them as if a searcher had judged them, and runs the revised query (Manning, Raghavan, and Schütze, 2008, §9.1.6). When the top documents are mostly about the query's subject, the terms drawn from them bring in relevant documents that use different words from the query. When they are about something else, the method learns that something else and can make the results worse. The technique lives with that tension. Cronen-Townsend, Zhou, and Croft (2004, abstract) describe query expansion as "shown to improve average retrieval performance" while it "can greatly degrade the performance of some individual queries".

This article assumes [[relevance-feedback|Relevance Feedback]] (Rocchio's formula, the Robertson–Spärck Jones weight and the offer weight), [[okapi-bm25|Okapi BM25]] and the [[binary-independence-model|Binary Independence Model]], and the experimental setup of [[comparing-ranking-models|Comparing Ranking Models]]. It is the home of pseudo-relevance feedback and of query drift. It follows Manning, Raghavan, and Schütze (2008, §9.1.6 and §11.3.4), Xu and Croft (1996, §3) for the method's early history, and the papers cited where each method appears. The table of four settings is computed by `tools/experiments/cranfield/cranfb.py`; every other Cranfield number, including those of the worked problems, by `tools/experiments/cranfield/prf_detail.py`; the figures are drawn by `tools/figures/pseudo-relevance-feedback.py`. Worked numbers are rounded at the last digit shown.

## From local feedback to relevance models

Using a query's own top-ranked documents as evidence goes back at least to 1977, and its early results were mixed. Xu and Croft (1996, §3.1) trace the idea, which they call **local feedback**, to Attar and Fraenkel (1977), who proposed the top-ranked documents for a query as material for building an automatic thesaurus, clustering their terms as quasi-synonyms.

**Reweighting from the top documents.** Croft and Harper (1979) worked on the problem the [[binary-independence-model|Binary Independence Model]] leaves open: its weight needs $p_t$, the probability that a relevant document contains term $t$, and at the start of a search no document has been judged. Their paper proposes strategies for "the initial search and an intermediate search", reports retrieval experiments on the 1,400-document Cranfield collection, the collection used on this page, and states that the intermediate search "is shown to be a useful substitute for a relevance feedback search" (abstract). Xu and Croft (1996, §3.1) describe the paper's use of the top-ranked documents: they re-estimate the probabilities of term occurrence in the relevant set, so the query terms' weights change and no terms are added. In the form used on this page, the Robertson–Spärck Jones (RSJ) weight is computed with the top $k$ documents standing in for the relevant set: $S = k$, and $s$ is the number of the top $k$ that contain the term. A query term found in all of the top documents gains weight, and one found in few of them loses it. Xu and Croft add that the experiment "produced effectiveness improvements, but was only carried out on a small test collection", and that experiments on other small collections "did not give promising results" (§3.1).

**Expanding with frequent terms.** The simple version adds to the query the terms that are common in the top-ranked documents. Manning, Raghavan, and Schütze (2008, §9.1.6) describe pseudo-relevance feedback as doing relevance feedback "as before" under the assumption that the top $k$ are relevant, so Rocchio's formula with the top $k$ as the relevant set and no nonrelevant set is one instance. Because the simple version adds common words from the top documents, Xu and Croft (1996, §3.1) note that its effectiveness depends on the proportion of relevant documents in the top ranks, and that queries retrieving few relevant documents "would seem likely to perform even worse after local feedback, since most words added to the query would come from non-relevant documents". In recent TREC conferences, however, they observe, "simple local feedback techniques appear to have performed quite well". Manning, Raghavan, and Schütze (2008, Figure 9.5) report the Cornell SMART system at TREC 4, where adding 20 terms to each query raised precision at 50 from 64.2% to 72.7% with lnc.ltc weighting and from 74.2% to 87.0% with Lnu.ltu. Xu and Croft (1996, §3.1) used a procedure similar to the Cornell group's for their own local feedback runs: the 50 most frequent terms and 10 phrases from the top documents were added, and the query reweighted by Rocchio's formula.

**Local context analysis** (Xu and Croft, 1996, §3.2) chose expansion concepts (noun phrases) from the top-ranked *passages*, scoring them by co-occurrence with the query terms in a way that favors concepts co-occurring with all of them. The passages were fixed windows of 300 words, used instead of whole documents. The authors give two reasons: a long document may be about several subjects, so a concept at its start and a query term at its end may co-occur by accident, and passages spare the cost of processing the parts of documents that are not needed. Adding 70 concepts, their best runs were 24.4% better than the baseline in 11-point average precision on TREC 3 (200 passages) and 23.5% better on TREC 4 (100 passages) (§4.2, Table 2). On a third collection, WEST, whose baseline average precision was already 53.8%, the gains were smaller, and too many passages made results worse than the baseline; halving the weight of the added concepts improved them. The authors read the high baseline as a sign that "the original queries are of very good quality and we should give them more emphasis" (§4.2). They also tested the worry about poor queries. Comparing their best runs on TREC 4's 49 queries, local feedback hurt 21 and improved 28, and local context analysis hurt 11 and improved 38; of the 9 queries with a baseline average precision under 5%, local feedback hurt 8 and improved 1, where local context analysis hurt 4 and improved 5 (§6). They read this as local feedback being "very sensitive to the number of relevant documents in the top ranked documents", and local context analysis "not so sensitive" (§6).

**Relevance models** (Lavrenko and Croft, 2001) put the estimate on a formal footing within [[language-models-for-retrieval|language modeling]]. Their abstract names "the need to estimate a relevance model: probabilities of words in the relevant class" as the primary obstacle of the classical probabilistic models, and proposes a way to estimate it "using the query alone". In the form given by Abdul-Jaleel et al. (2004, §3.1.4), the relevance model is a mixture of the top documents' language models, each weighted by how likely that document is to generate the query. The relevance model alone "throws away the original query", so they interpolate it linearly with the original query model; their baseline run with this interpolation was named UMassBaseRM3 (§3.6), and Lin (2018) cites the paper for the "RM3 variant of relevance models". **RM3** is the name used for the interpolated form. Lin (2018, §2) included RM3 among the "well-known (and in some cases, decades-old) ranking models" he tuned on the TREC 2004 Robust track collection (Robust04) to test his complaint (§1) that it "is not difficult to find neural ranking papers" claiming wins over "weak or inadequately-tuned baselines". BM25 with RM3, tuned by grid search on the same folds, reached an average precision of 0.2973 against 0.2971 for the best model of the first paper he examined: "on par" in his words, with precision at 20 slightly lower, and without the original runs he could not test significance (Table 1). None of the neural models of the second paper, whose main experiments were on another collection, came close to Anserini's RM3 run on that paper's folds (§2, Table 2). [[query-expansion|Query Expansion]] runs RM3 on Cranfield.

The progression the page draws from these sources is one of narrowing what the top documents are trusted to say: passages in place of whole documents, documents weighted by how well they match the query, and, once relevance models replaced the query, the original query mixed back in.

## Term-based expansion on BM25, traced on three queries

The experiments on this page use the simplest method, term-based expansion on top of [[okapi-bm25|BM25]], in four steps:

1. Rank with BM25 ($k_1 = 1.2$, $b = 0.75$) and take the top $k$ documents.
2. Score every term in those documents by $\sum_{d \in \text{top } k} \frac{\mathit{tf}_{t,d}}{L_d} \times \mathrm{IDF}(t)$: its frequency in each top document divided by the document's length $L_d$, summed, times its BM25 IDF. Dividing by length keeps one long document from dominating. Multiplying by IDF demotes words that are frequent everywhere.
3. Take the $n$ highest-scoring terms that are not already in the query.
4. Score documents with BM25 over the original terms plus the expansion terms. Each expansion term's contribution is multiplied by an expansion weight $w < 1$.

In the three traces below, $k = 10$, $n = 10$ and $w = 0.5$.

### Query 180: the searcher's words without the searcher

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

Six of the ten, *orbit*, *satellit*, *perige*, *densiti*, *air* and *km*, are among the ten offer-weight terms that the searcher's judgments produced in [[relevance-feedback|Relevance Feedback]]. Three of the seven nonrelevant abstracts help. Abstracts 548, 613 and 614 are a series on the contraction of satellite orbits under air drag, close in subject to the relevant ones, and they reinforce the same words. They also add *eccentr*, *oblat* and *contract*, which the relevant abstracts use less or not at all.

The four relevant abstracts outside the top 10 all move up: 621 from rank 30 to 8, 620 from 16 to 9, 1150 from 19 to 10, and 619 from 63 to 14. Average precision rises from 0.392 to 0.546. No searcher has seen anything, so the whole ranking counts and no residual collection is needed.

### Query 2: noise among the expansion terms

Query 180 is a favorable case, since six of its top ten abstracts share one subject. For Cranfield query 2, "what are the structural and aeroelastic problems associated with flight of high speed aircraft", the top 10 documents contain 5 relevant ones. The highest-scoring terms in them are, rounded to three or four decimals:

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

The query's own terms fill most of the top of the list, as they should, since BM25 retrieved the documents for containing them. Skipping those, the ten expansion terms are *aerodynam*, *thermo*, *dure*, *model*, *research*, *plant*, *angular*, *airplan*, *wing* and *control*. Several are sensible. Others show where the scoring is weak. *Thermo*, *plant* and *angular* each occur in only one of the ten documents and qualify through a high IDF, and *dure* (from *during*) and *research* are generic words that happened to be frequent there. With the expansion, the query's average precision rises from 0.223 to 0.249.

**Example (a rule that looks sensible and does not help here).** Requiring a term to occur in at least two of the top documents removes *thermo*, *plant* and *angular*, and lowers this query's average precision to 0.210, below the 0.223 it had with no expansion at all. The three places go to the next candidates that pass the rule: *engin* (in 2 of the ten documents, score 0.163), *tunnel* (in 3, score 0.158) and *load* (in 4, score 0.145). The single-document terms that looked like noise did less harm than the more widely shared words that replaced them. This is one query, and the result is an observation about it, not a verdict on the rule.

### Query 185: a good ranking has little to gain

For Cranfield query 185, *experimental studies on panel flutter*, BM25 already puts six of the nine relevant abstracts in the top 10, for an average precision of 0.784 (see [[okapi-bm25|Okapi BM25]]).

**Example (more relevant documents to learn from, and a small loss).** Query 185 loses a little under the same expansion, falling to 0.764, although six of the ten documents that feedback learns from are relevant, more than for query 180 or query 2. Some expansion terms, such as *buckl*, *width* and *length*, occur in most of the relevant abstracts in the top 10. But the highest-scoring one, *statu*, comes largely from the nonrelevant abstract 864, "status of flutter of flat and curved panels", which uses it three times in 35 tokens: dividing by length makes a short document's words count heavily. *Piston* comes from a single nonrelevant abstract, "some panel-flutter studies using piston theory". The relevant abstracts trade places (858 rises from rank 5 to 1, 856 falls from 1 to 7), and two of the three below the top 10 drift down. A ranking that is already good has little to gain and something to lose.

## Average gains and per-query losses on Cranfield

On all 225 Cranfield queries, term-based expansion on BM25 raises mean average precision (MAP) by a small, significant amount at the setting fixed in advance, and harms a large minority of queries at every setting tried. The setup is that of [[comparing-ranking-models|Comparing Ranking Models]]: 1,400 abstracts, relevance grades 1 to 4 treated as relevant, Lucene's 33-word stop list, the original Porter stemmer (NLTK 3.10.4) and BM25 with $k_1 = 1.2$, $b = 0.75$. Average precision is computed over the whole ranking, and each $p$ value is from a paired randomization test against BM25 without feedback, with 20,000 random sign assignments (see [[significance-testing|Comparing Systems with Significance Tests]]). Four settings were run:

| Top $k$ | Expansion terms | Expansion weight | MAP (baseline 0.307) | Queries improved | Queries harmed | $p$ |
|---|---|---|---|---|---|---|
| 10 | 10 | 0.5 | 0.324 | 128 | 91 | 0.021 |
| 5 | 10 | 0.5 | 0.328 | 130 | 90 | 0.002 |
| 10 | 20 | 0.5 | 0.317 | 122 | 99 | 0.234 |
| 10 | 10 | 1.0 | 0.316 | 108 | 111 | 0.322 |

The first setting, chosen in advance, raised MAP from 0.307 to 0.324, significant at the 0.05 level. The best of the four, 0.328 with five feedback documents, was selected on the same queries it is reported on, so it slightly overstates what a tuned setting would achieve on new queries.

The average conceals a large redistribution. In every setting, feedback harmed at least 90 of the 225 queries. Moving away from the first setting in any of the three directions tried changed the balance: five documents instead of ten helped, while twenty terms instead of ten, or weighting the expansion terms equally with the original ones, left the gain no longer significant. With equal weights, feedback harmed more queries (111) than it helped (108).

{{figure: per-query.svg | Left: the change in average precision for each of the 225 queries with the first setting (10 documents, 10 terms, weight 0.5), sorted. Notice that the 91 harmed queries, below zero, nearly balance the 128 improved ones, and the losses reach almost as far as the gains. Right: the same changes grouped by how many of the initial top 10 were relevant, with each group's mean as a bar. Queries with 3 or 4 relevant documents in their top 10 gain the most on average; with fewer, the mean gain is close to zero and the spread in both directions is wide.}}

### Which queries gain: relevant documents in the first top 10

Pseudo-relevance feedback rests on the assumption that the top documents are relevant, so the number of relevant documents in the first top 10 tests the premise directly. Xu and Croft's worry, that queries retrieving few relevant documents would get worse, held on TREC 4 for their local feedback on queries with a baseline average precision under 5% (8 of 9 harmed; 1996, §6). On Cranfield, with 10 feedback documents, 10 expansion terms and weight 0.5, and grouped by the number of relevant documents in the first top 10 rather than by baseline average precision, it does not hold on average. The two groupings differ, so the two results are not compared further here.

**Example (wrong examples that still help).** On Cranfield, 18 of the 32 queries with no relevant document in their top 10 improve, although feedback gives them nothing but wrong examples. The full grouping:

| Relevant in top 10 | Queries | Mean change in AP | Improved | Harmed |
|---|---|---|---|---|
| 0 | 32 | +0.004 | 18 | 14 |
| 1 | 50 | +0.013 | 28 | 20 |
| 2 | 51 | +0.003 | 22 | 25 |
| 3 | 44 | +0.030 | 29 | 15 |
| 4 | 21 | +0.051 | 16 | 5 |
| 5 or more | 27 | +0.025 | 15 | 12 |

The trend is there, but it is noisy. Queries with three or four relevant documents among the ten gain the most; query 180, with three, is one of them. Queries with none gain almost nothing on average (+0.004), yet more improve than not. One reading, the page's own, is that a document judged nonrelevant can still be about the right subject and supply useful terms, as abstracts 548, 613 and 614 did for query 180. Queries with five or more gain less than those with four, perhaps because their first rankings leave less room to improve, as query 185's did. The connection between the first ranking and the gain is real but too weak to predict an individual query's fate, which is the difficulty selective feedback runs into (see "Deciding when to apply it" below).

### Choosing the settings on held-out queries

The four settings above were all reported on the queries they were chosen on. To choose a setting fairly, the queries were split as in [[comparing-ranking-models|Comparing Ranking Models]] into 112 development and 113 test queries. A grid of $k \in \{3, 5, 10, 20\}$, $n \in \{5, 10, 20, 30\}$ and $w \in \{0.25, 0.5, 1.0\}$ was evaluated on the development queries. The best setting, $k = 3$, $n = 10$, $w = 0.5$, raised their MAP from 0.316 to 0.354.

**Example (half the gain survives).** The tuned setting gained 0.038 on the development queries and about half of that, 0.019, on the test queries. There it raised MAP from 0.2974 to 0.3166, with 59 queries improved and 49 harmed ($p = 0.060$). The gain is 0.0191 before rounding. To three decimals the two MAP values are 0.297 and 0.317, which differ by 0.020; the 0.019 is the difference of the unrounded values. The first setting, chosen in advance, gave 0.306 on the same test queries, a gain of 0.008. Tuning more than doubled the gain on unseen queries here, but on 113 queries that gain is not quite significant.

{{figure: grid.svg | MAP on all 225 queries for each number of feedback documents (rows) and expansion terms (columns), with expansion weight 0.5. Every cell beats BM25 alone (0.307) except three in the top row. Notice that row: with 20 feedback documents, adding more terms lowers MAP steadily, to 0.293 with 30 terms. The best cells use 3 to 5 documents.}}

The grid over all 225 queries shows where the settings matter. At weight 0.5, the best cells use 3 to 5 documents (0.335 with 3 documents and 10 terms), and with 20 documents MAP falls at each step from 5 terms (0.316) to 30 (0.293). The same grid at weight 0.25 changes the picture for the larger feedback sets. With 3 or 5 documents, weight 0.5 beat weight 0.25 in all eight cells; with 20 documents, weight 0.25 beat weight 0.5 in all four, holding MAP between 0.317 and 0.319 as terms were added. With 10 documents the two weights trade places as terms are added: 0.318 against 0.315 with 5 terms, but 0.313 against 0.317 with 30. Documents ranked 11 to 20 are relevant far less often than the first ten: BM25's precision over the 225 queries is 0.078 at ranks 11 to 20, against 0.234 at ranks 1 to 10 and 0.370 at ranks 1 to 3. That is consistent with a lower weight helping most when they are included; the grid does not isolate the cause.

## Reweighting the query's own terms

Croft and Harper's method, in the form used on this page, reweights the query's own terms with the RSJ weight computed from the top $k$ documents as the relevant set, and adds nothing. On Cranfield's 225 queries it gives smaller gains than expansion:

| Base model | Feedback documents | MAP before | MAP after | Improved | Harmed | $p$ |
|---|---|---|---|---|---|---|
| BM25 (RSJ weight replacing BM25's IDF) | 5 | 0.307 | 0.318 | 126 | 83 | 0.024 |
| BM25 (RSJ weight replacing BM25's IDF) | 10 | 0.307 | 0.315 | 125 | 86 | 0.12 |
| BIM | 10 | 0.220 | 0.243 | 137 | 75 | $< 0.001$ |

The BIM is the setting the method was designed for, and it gains the most there. As with explicit feedback in [[relevance-feedback|Relevance Feedback]], reweighting alone helps, and adding terms helps more.

### Estimating $p_t$ round by round

Manning, Raghavan, and Schütze (2008, §11.3.4) describe a gentler version than the one-step replacement above, which can be repeated: treat the previous estimate of $p_t$ as a prior worth $\kappa$ imaginary documents, add the evidence of the current top $\lvert V \rvert$ documents, and rank again. Their procedure for relevance feedback (eq. 11.25) becomes a pseudo-relevance feedback procedure when the top documents $V$ are taken as the relevant set.

**The formal version.** Let $V$ be the set of top-ranked documents and $V_t$ those of them that contain term $t$. The update is

$$p_t^{(k+1)} = \frac{\lvert V_t \rvert + \kappa\, p_t^{(k)}}{\lvert V \rvert + \kappa},$$

where $p_t^{(k)}$ is the estimate after $k$ rounds and $\kappa$ is the weight of the prior. In words, the estimate is a weighted average of the observed fraction $\lvert V_t \rvert / \lvert V \rvert$ and the previous estimate, with weights $\lvert V \rvert$ and $\kappa$. Manning, Raghavan, and Schütze suggest that, if the searcher judges roughly five documents, a value of around $\kappa = 5$ "is perhaps appropriate", so that a few documents cannot move the estimate far (§11.3.4). The run below starts from $p_t^{(0)} = 0.5$ and takes $\lvert V \rvert = 10$. As a simplification it keeps $u_t = \mathrm{df}_t / N$ fixed (the textbook's procedure also re-estimates $u_t$ from the top documents, eq. 11.27), and ranks with the BIM weight $c_t = \ln \frac{p_t}{1 - p_t} + \ln \frac{1 - u_t}{u_t}$.

For query 185, the BIM's first ranking, with every $p_t = 0.5$, puts *panel* and *flutter* in all ten top abstracts, *experiment* in six and *studi* in four. (BM25's top ten, used in Worked Problem 3, has *studi* in three.) The same counts hold after each of the three further rounds the script runs, so the update can be followed term by term:

| Term | $\mathrm{df}_t$ | $\lvert V_t \rvert$ | $p_t^{(0)}$, $c_t$ | $p_t^{(1)}$, $c_t$ | $p_t^{(2)}$, $c_t$ |
|---|---|---|---|---|---|
| panel | 45 | 10 | 0.5, 3.405 | 0.8333, 5.014 | 0.9444, 6.238 |
| flutter | 56 | 10 | 0.5, 3.178 | 0.8333, 4.787 | 0.9444, 6.011 |
| experiment | 339 | 6 | 0.5, 1.141 | 0.5667, 1.409 | 0.5889, 1.500 |
| studi | 240 | 4 | 0.5, 1.576 | 0.4333, 1.307 | 0.4111, 1.216 |

For *flutter*, the first update is $\frac{10 + 5 \times 0.5}{10 + 5} = \frac{12.5}{15} = 0.8333$ and the second $\frac{10 + 5 \times 0.8333}{15} = 0.9444$. Its weight after one round is $\ln \frac{0.8333}{0.1667} + \ln \frac{1{,}344}{56} = 1.609 + 3.178 = 4.787$.

The ranking changes once. The nine relevant abstracts stand at ranks 1, 2, 6, 7, 8, 10, 11, 16 and 18 at the start, an average precision of 0.659, and at ranks 1, 2, 4, 5, 6, 10, 11, 16 and 18 after the first round, 0.736. The next two rounds leave the ranking as it is. That 0.736, at the same nine ranks, is what the [[binary-independence-model|Binary Independence Model]] article reaches with full knowledge of the relevant set. On this query, estimating from the top ten did as well as estimating from the judgments.

The estimates keep moving although the ranking does not. With the top ten fixed, the update has the closed form $p_t^{(k)} = v + \left(p_t^{(0)} - v\right)\left(\frac{\kappa}{\lvert V \rvert + \kappa}\right)^{k}$ with $v = \lvert V_t \rvert / \lvert V \rvert$, which follows from subtracting $v$ from both sides of the update: $p_t^{(k+1)} - v = \frac{\kappa}{\lvert V \rvert + \kappa}\left(p_t^{(k)} - v\right)$. With $\kappa = 5$ and $\lvert V \rvert = 10$, each round closes two thirds of the remaining distance to the observed fraction. For *panel* and *flutter* that fraction is 1, where the weight is infinite, so their weights grow without bound as the rounds continue. The prior only slows this. Stopping once the ranking has converged, as the textbook's procedure does (§11.3.4, step 4), is what keeps the weights finite.

## Query drift: query 134

**Query drift** is the movement of an expanded query toward whatever subject its top documents share, when that subject is not the query's. Manning, Raghavan, and Schütze (2008, §9.1.6) give the standard illustration: if a query is about copper mines and the top several documents are all about mines in Chile, the expanded query may drift toward documents on Chile. On Cranfield, with term-based expansion on BM25 (10 documents, 10 terms, weight 0.5), the worst case is query 134.

Query 134 asks "is it possible to correlate the results on the creep buckling of widely different structures within the framework of a single theory". It has two relevant documents. The first BM25 ranking put one of them, document 1028 ("note on creep buckling of columns"), first, and the other at rank 42. That gives an average precision of $(1/1 + 2/42)/2 = 0.524$. The other nine documents of the top 10 were nonrelevant. Among them were:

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

Eight of the ten terms come only from nonrelevant documents. Several of them, *principl*, *weight*, *strength* and *analysi*, are the vocabulary of the weight-strength analysis papers. The revised query retrieved more of those papers. After feedback the top 7 are all nonrelevant, document 1028 falls to rank 8, and the second relevant document moves only from 42 to 39.

Average precision falls to $(1/8 + 2/39)/2 = 0.088$. The query has drifted from correlating creep buckling across structures toward the design of structures for weight and strength. That is a neighboring subject, and its top documents happened to share it. Its loss of 0.436 is the largest of the 225.

Even successful expansions carry noise, as the trace of query 2 showed: half of its ten expansion terms were generic or came from a single document. Feedback succeeds when the useful terms outweigh the noise, which, on the page's traces, is likelier when the top documents agree with one another and with the query.

The interactive plane in [[relevance-feedback|Relevance Feedback]] shows the geometry. Mark the nonrelevant documents as relevant there, which is in effect what pseudo-relevance feedback does when its assumption fails, and the query turns toward them instead of away.

## Deciding when to apply it

Pseudo-relevance feedback improves average effectiveness, and harms some queries badly, so a system would ideally apply it only to the queries it helps. Cronen-Townsend, Zhou, and Croft (2004, abstract) give the harm as the reason query expansion "has not been used in many operational systems": it "can greatly degrade the performance of some individual queries". The premise behind selective feedback is the one Xu and Croft (1996, §6) found for local feedback on TREC 4: feedback helps queries whose first results are good and tends to hurt those whose first results are poor.

**Query performance prediction** estimates, without judgments, how good a query's results are. One example is the clarity score of Cronen-Townsend, Zhou, and Croft (2002, abstract): the relative entropy between a language model of the query, built from the documents likely to generate it, and the collection's language model. For the expansion decision itself, Cronen-Townsend, Zhou, and Croft (2004, §2) compare language models of the unexpanded and the expanded ranked lists on the most important terms of the unexpanded one, and keep the unexpanded results when the expanded list has strayed from them. On five TREC test sets and one aggregate set, their selective expansion beat expanding every query on three (for example a MAP of 0.2115 against 0.2013 on TREC 6) and fell below it on two (0.2212 against 0.2524 on TREC 7); on the sixth the score distributions were too similar to set a threshold (Table 1).

On Cranfield the premise does not hold for the expansion used here. [[query-performance-prediction|Query Performance Prediction]] measures it: no predictor tried, nor BM25's actual average precision, shows a detectable association with the change from expansion, and no gate built on a predictor beats expanding every query in a majority of 30 random splits. The grouping by relevant documents in the top 10, above, points the same way: even the true count, which no predictor knows, separates the queries that gain from those that lose only weakly.

Pseudo-relevance feedback has a cost as well: a second retrieval, with the query lengthened by the expansion terms, whose postings lists must also be read. [[learned-sparse-retrieval|Learned Sparse Retrieval]] moves expansion out of query time: a trained model adds weighted related terms to the query and to each document as it encodes them, so there is no first retrieval whose top documents can mislead it, and the index stays an ordinary inverted index.

## Terms used on this page

- **Pseudo-relevance feedback** (blind feedback): feedback that takes the top $k$ documents of a first retrieval as relevant.
- **Local feedback**: Xu and Croft's name for feedback from the documents a query retrieves, as against global analysis of the whole collection.
- **Expansion term, expansion weight**: a term added to the query from the top documents, and the factor $w$ by which its contribution to a document's score is multiplied.
- **Feedback documents**: the top $k$ documents treated as relevant.
- **Local context analysis**: Xu and Croft's expansion by concepts from top-ranked passages, favoring those that co-occur with all the query terms.
- **Relevance model, RM3**: an estimate of the word distribution of the relevant class from the top documents, weighted by query likelihood; RM3 interpolates it with the original query.
- **Query drift**: the movement of an expanded query toward a subject its top documents share that is not the query's.
- **Query performance prediction**: estimating, without judgments, how well a query is answered.

## Worked problems

The problems are posed on the article's traces of Cranfield queries 180 and 185. `tools/experiments/cranfield/prf_detail.py` prints and asserts the result of each; the intermediate values are worked here by hand.

**Problem 1 (an expansion score by hand).** In query 180's top ten, *orbit* occurs in six abstracts: 6 times in one of 220 tokens, once in one of 102, twice in one of 70, and 5 times each in abstracts of 166, 94 and 143 tokens. It occurs in 17 of the 1,400 abstracts. Compute its expansion score.

*Solution.* The summed length-normalized frequency is

$$\frac{6}{220} + \frac{1}{102} + \frac{2}{70} + \frac{5}{166} + \frac{5}{94} + \frac{5}{143} = 0.0273 + 0.0098 + 0.0286 + 0.0301 + 0.0532 + 0.0350 = 0.1839.$$

The IDF is $\ln\left(1 + \frac{1{,}400 - 17 + 0.5}{17 + 0.5}\right) = \ln(1 + 79.06) = 4.383$. The score is $0.1839 \times 4.383 = 0.806$, the first row of the table for query 180. The 94-token abstract contributes the most, 0.0532, although the 220-token one uses the word more often: dividing by length is what makes a short abstract's words count heavily.

**Problem 2 (average precision before and after).** Query 180 has seven relevant abstracts. BM25 ranks them at 2, 3, 4, 16, 19, 30 and 63. After pseudo-relevance feedback they stand at 2, 3, 6, 8, 9, 10 and 14. Compute the average precision of each ranking.

*Solution.* Average precision averages the precision at each relevant document's rank. Before:

$$\frac{1}{7}\left(\frac{1}{2} + \frac{2}{3} + \frac{3}{4} + \frac{4}{16} + \frac{5}{19} + \frac{6}{30} + \frac{7}{63}\right) = \frac{2.7409}{7} = 0.392.$$

After:

$$\frac{1}{7}\left(\frac{1}{2} + \frac{2}{3} + \frac{3}{6} + \frac{4}{8} + \frac{5}{9} + \frac{6}{10} + \frac{7}{14}\right) = \frac{3.8222}{7} = 0.546.$$

The three relevant abstracts that were already in the top ten did not gain as a group: abstract 617 fell from rank 3 to 6 and abstract 622 rose from 4 to 3, so the third term drops from $3/4$ to $3/6$. The whole gain comes from the four that were below rank 15 and are now at 8, 9, 10 and 14.

**Problem 3 (Croft and Harper's reweighting of query 185).** BM25's top ten for query 185 contains *panel* and *flutter* in all ten abstracts, *experiment* in six and *studi* in three. The document frequencies are 45, 56, 339 and 240, and $N = 1{,}400$. Treating the ten as the relevant set, compute the Robertson–Spärck Jones weight of each term and compare it with the term's BM25 IDF.

*Solution.* With $S = 10$, the weight is $\ln \frac{(s + 0.5)/(10 - s + 0.5)}{(\mathrm{df}_t - s + 0.5)/(1{,}400 - \mathrm{df}_t - 10 + s + 0.5)}$.

| Term | $s$ | Relevant odds | Nonrelevant odds | Weight | BM25 IDF |
|---|---|---|---|---|---|
| panel | 10 | $10.5/0.5 = 21$ | $35.5/1{,}355.5 = 0.02619$ | $\ln 801.8 = 6.687$ | 3.427 |
| flutter | 10 | $10.5/0.5 = 21$ | $46.5/1{,}344.5 = 0.03459$ | $\ln 607.2 = 6.409$ | 3.211 |
| experiment | 6 | $6.5/4.5 = 1.444$ | $333.5/1{,}057.5 = 0.3154$ | $\ln 4.580 = 1.522$ | 1.417 |
| studi | 3 | $3.5/7.5 = 0.4667$ | $237.5/1{,}153.5 = 0.2059$ | $\ln 2.267 = 0.818$ | 1.762 |

The two terms found in every top abstract roughly double in weight, *experiment* barely moves, and *studi* loses more than half of its weight. Ranking with BM25 and these weights in place of the IDF raises the query's average precision from 0.784 to 0.825. On this query reweighting alone helped, where the term-based expansion traced earlier lowered average precision to 0.764.

**Problem 4 (the update in closed form).** In the round-by-round estimate with $\lvert V \rvert = 10$ and $\kappa = 5$, a term occurs in 6 of the top ten in every round and starts at $p_t^{(0)} = 0.5$. Find $p_t^{(1)}$, $p_t^{(2)}$ and the limit.

*Solution.* $p_t^{(1)} = \frac{6 + 5 \times 0.5}{15} = \frac{8.5}{15} = 0.5667$ and $p_t^{(2)} = \frac{6 + 5 \times 0.5667}{15} = \frac{8.8333}{15} = 0.5889$, the *experiment* row of the table. From the closed form, $p_t^{(k)} = 0.6 - 0.1 \times (1/3)^k$, which gives $0.6 - 0.0333 = 0.5667$ and $0.6 - 0.0111 = 0.5889$ again, and tends to 0.6, the observed fraction $6/10$. The prior is forgotten geometrically: after three rounds the estimate is within 0.004 of the fraction.

## Feedback learns what the top documents share

Pseudo-relevance feedback never observes relevance. It learns the vocabulary that the first ranking's top documents have in common, as its scoring weighs that vocabulary, and the result depends on whose subject that is. For query 180 the shared subject was the query's, carried even by three nonrelevant abstracts on satellite orbits, and average precision rose from 0.392 to 0.546. For query 134 it was a neighbor's, weight-strength analysis, and average precision fell from 0.524 to 0.088. For query 185, already at 0.784, one short nonrelevant abstract's word led the expansion and the query lost a little, while reweighting its own terms alone gained. Over all of Cranfield, ten terms from the top ten raised BM25's MAP from 0.307 to 0.324 while harming 91 queries, and neither the count of relevant documents on top nor any predictor tried says in advance which queries those will be.

[[query-expansion|Query Expansion]] covers the methods that know in advance which words go together and add them before the query runs, and returns to pseudo-relevance feedback in the language modeling framework with RM3 on Cranfield. [[query-performance-prediction|Query Performance Prediction]] measures whether any predictor can say which queries to expand, and proves why a gate fails when none is associated with the gain. [[learned-sparse-retrieval|Learned Sparse Retrieval]] learns expansion terms at indexing time, so that no first ranking has to be trusted.

## References

- Abdul-Jaleel, N., Allan, J., Croft, W. B., Diaz, F., Larkey, L., Li, X., Smucker, M. D., and Wade, C. (2004). UMass at TREC 2004: Novelty and HARD. In *Proceedings of TREC 2004*.
- Attar, R., and Fraenkel, A. S. (1977). Local feedback in full-text retrieval systems. *Journal of the ACM*, 24(3), 397–417. Cited from Xu and Croft (1996).
- Croft, W. B., and Harper, D. J. (1979). Using probabilistic models of document retrieval without relevance information. *Journal of Documentation*, 35(4), 285–295. Abstract only. The method's description is cited from Xu and Croft (1996).
- Cronen-Townsend, S., Zhou, Y., and Croft, W. B. (2002). Predicting query performance. In *Proceedings of SIGIR 2002*, 299–306.
- Cronen-Townsend, S., Zhou, Y., and Croft, W. B. (2004). A framework for selective query expansion. In *Proceedings of CIKM 2004*, 236–237.
- Lavrenko, V., and Croft, W. B. (2001). Relevance-based language models. In *Proceedings of SIGIR 2001*, 120–127.
- Lin, J. (2018). The neural hype and comparisons against weak baselines. *SIGIR Forum*, 52(2), 40–51.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §9.1.6 (Figure 9.5) and §11.3.4. Cambridge University Press. Online edition (2009); equation and figure numbers follow it.
- Xu, J., and Croft, W. B. (1996). Query expansion using local and global document analysis. In *Proceedings of SIGIR 1996*, 4–11.
