---
title: Query Performance Prediction
summary: Estimating, without relevance judgments, how well a query will be answered. Pre-retrieval predictors (IDF, SCQ, query scope); the clarity score as a Kullback–Leibler divergence whose loss under ambiguity is proved exact; WIG as a normalized difference of log-likelihoods; NQC with a proved bound for BM25. All are measured against average precision on the 225 Cranfield queries with bootstrap intervals, through queries 185, 134 and 2. Gating pseudo-relevance feedback on a predictor fails on Cranfield, and a proved identity explains why: a gate gains only through the queries it skips. Worked problems: exact clarity under ambiguity, a collapsed clarity score, Pearson's dependence on scale, a failed gate, WIG from scores.
tags: information retrieval, query performance prediction, query difficulty, clarity score, WIG, NQC, Kullback–Leibler divergence, pseudo-relevance feedback, correlation, bootstrap, Cranfield
parent: queries-and-conversations
---

On the 225 Cranfield queries with BM25, predictors that read the ranked list correlate with average precision at Kendall's $\tau$ of 0.270 (WIG) and 0.258 (NQC), and 0.276 for an equal-weight clarity variant chosen after looking. Query-only predictors score lower, up to 0.185 (MaxSCQ, not separated from WIG or NQC by paired intervals). The clarity score is proved to be a Kullback–Leibler divergence that mixing two subjects lowers by exactly their Jensen–Shannon divergence; on Cranfield's long queries its weights mostly rest on one or two abstracts ($\tau = 0.140$). Gating pseudo-relevance feedback on a predictor fails: no predictor, nor the true AP, shows a detectable association with the gain, and no gate beats always expanding in a majority of 30 splits, as a proved identity explains. Limits: one small collection of long queries, one ranker, one expansion method; associations with the gain weaker than about $\lvert\tau\rvert = 0.17$ are not ruled out.

Cranfield query 185, *experimental studies on panel flutter*, is answered well. [[okapi-bm25|BM25]] gives it an average precision of 0.784, tenth best of the 225 queries. Query 134, which asks whether creep buckling results for widely different structures can be correlated within a single theory, reaches 0.524, and [[pseudo-relevance-feedback|pseudo-relevance feedback]] then drops it to 0.088, the largest loss of the collection. A searcher sees neither number, and a system without relevance judgments cannot compute them. It can only estimate them, from the query, the collection and its own ranking, and on Cranfield those estimates track the first number weakly and say nothing detectable about the second: which queries expansion will hurt.

**Query performance prediction** is that estimation. A **predictor** is a function $\phi(q)$ computed without relevance judgments, from the query $q$ and the collection, and possibly from the ranked list the system returns for $q$. It is judged by how well it orders queries: across a set of queries, a good predictor is high where the system's effectiveness (here, average precision) is high. Predictors that use only the query and collection statistics are **pre-retrieval**; those that read the ranked list are **post-retrieval**. A system that could tell its weak queries from its strong ones could treat them differently: show the results as they are, change the query, or ask the searcher. Carmel and Yom-Tov (2010) survey the subject in a short book under the name of estimating query difficulty.

This article assumes [[language-models-for-retrieval|Language Models for Retrieval]] (Jelinek–Mercer smoothing and query likelihood), [[cross-entropy-and-kl-divergence|Cross-Entropy and Kullback–Leibler Divergence]], [[correlation-coefficients|Correlation: Pearson, Spearman and Kendall]] and [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]], and the Cranfield setup of [[comparing-ranking-models|Comparing Ranking Models]]. It is the home of query performance prediction, of the clarity score, WIG and NQC, and of gating a query-level decision on a predictor. It follows Cronen-Townsend, Zhou and Croft (2002, §2) for the clarity score, Zhou and Croft (2007, §3.1) for WIG, Hauff (2010, §2.6) for the pre-retrieval predictors, and Cronen-Townsend, Zhou and Croft (2004, §2) for selective expansion. Every Cranfield number is computed by `tools/experiments/queries-and-conversations/query_performance_prediction.py`, which checks that each value it computes appears here, and the figure is drawn by `tools/figures/query-performance-prediction.py`. Worked numbers are rounded at the last digit shown.

## Scoring a predictor against average precision

A predictor is scored by running the system on many queries that have judgments, computing each query's average precision and each query's predictor value, and measuring the association between the two lists of numbers.

For queries $q_1, \dots, q_n$ let $y_i$ be the average precision (AP) of the system on $q_i$, as defined in [[ranked-retrieval-evaluation|ranked retrieval evaluation]], and $x_i = \phi(q_i)$. Three coefficients are used, all defined and bounded in [[correlation-coefficients|the correlation article]]: Pearson's $r$ measures linear association, Spearman's $\rho$ is Pearson's coefficient of the ranks, and Kendall's $\tau$ counts concordant against discordant pairs. Cronen-Townsend, Zhou and Croft (2002, §4.1) used Spearman's coefficient, Zhou and Croft (2007, §4.2) Pearson's, and Hauff (2010, §2.6.3) reports both Kendall's $\tau$ and Pearson's $r$. With ties, which occur here because several queries share an AP, Kendall's coefficient is the tie-corrected $\hat\tau_b$ of the correlation article.

The coefficients differ in what they ignore, and that decides which to trust.

**Proposition 1 (what each coefficient ignores).** (a) Replacing every $x_i$ by $g(x_i)$ for a strictly increasing function $g$ leaves Spearman's and Kendall's coefficients unchanged. (b) Replacing $x_i$ by $a x_i + b$ with $a > 0$ leaves Pearson's coefficient unchanged; a strictly increasing $g$ that is not affine can change it.

*Proof.* (a) A strictly increasing $g$ preserves every comparison: $x_i < x_j$ exactly when $g(x_i) < g(x_j)$, and equal values stay equal. So the ranks of the $x_i$ are unchanged, and with them Spearman's coefficient. Each pair keeps its sign of $x_j - x_i$, so each pair stays concordant, discordant or tied, and Kendall's coefficient is unchanged. (b) With $x_i' = a x_i + b$, the mean becomes $a\bar x + b$, every deviation $x_i' - \bar x' = a(x_i - \bar x)$, and Pearson's coefficient, the cosine of the deviation vectors, is unchanged because the positive factor $a$ cancels between numerator and norm. For the last claim one example is enough; Worked Problem 3 gives one on Cranfield, where taking the logarithm of a predictor moves Pearson's coefficient from 0.316 to 0.344 while Kendall's stays at 0.254. $\square$

Three consequences follow. The base of the logarithm is immaterial to all three coefficients for every predictor below except SCQ, since changing base multiplies a logarithm by a positive constant. SCQ adds 1 to a logarithm, so its base matters; we use the natural logarithm for it, as Hauff (2010, Eq. 2.11) writes it. A positive constant weight in front of a predictor is immaterial as well, which matters for WIG below. And a predictor's Pearson coefficient partly measures how linear its scale happens to be, so this article ranks predictors by Kendall's $\tau$ and reports Pearson's $r$ beside it for comparison with the literature.

**Intervals.** Each coefficient is computed from one sample of queries, and a different sample would give a different value. We resample the 225 queries with replacement 10,000 times (seed 20261123), recompute the coefficient each time, and report the 2.5th and 97.5th percentiles: the percentile interval of [[bootstrap-confidence-intervals|Bootstrap Confidence Intervals]]. Differences between two predictors are bootstrapped in the same way, from the same resamples, so that the pairing of the two predictors on each query is kept. The intervals describe variation over queries for this collection and this ranker; they say nothing about other collections.

## Pre-retrieval predictors: the rarity of the query's terms

A query made of rare words is specific, and the pre-retrieval predictors bet that specific queries are easier. They measure the rarity of a query's terms in different ways, before any document is ranked.

Let $N$ be the number of documents, $\mathit{df}_t$ the document frequency of term $t$, $\mathit{cf}_t$ its collection frequency (total occurrences), and let $q$ have $m$ distinct terms that occur in the collection. The definitions below are as Hauff (2010, §2.6.2) states them, with the natural logarithm.

- **AvIDF**: $\frac{1}{m}\sum_{t \in q} \ln \frac{N}{\mathit{df}_t}$, the mean inverse document frequency. Cronen-Townsend et al. (2002, §5) compared it with the clarity score and report its correlations (Table 3); of the term-weight predictors they tried, the average weights of Kwok's method correlated less than average IDF, and those of Wong and Yao's about as well as it.
- **MaxIDF**: $\max_{t \in q} \ln \frac{N}{\mathit{df}_t}$.
- **SCQ** (Zhao, Scholer and Tsegay, 2008, as defined by Hauff, 2010, Eq. 2.11): each term gets $\mathrm{SCQ}(t) = (1 + \ln \mathit{cf}_t)\,\ln\!\left(1 + \frac{N}{\mathit{df}_t}\right)$, which grows with the term's total frequency and with its rarity across documents, so it favors terms that occur in few documents but often within them. **AvSCQ** and **MaxSCQ** are the mean and the maximum over the query's terms.
- **Query scope** (He and Ounis, 2004, as defined by Hauff, 2010, Eq. 2.12): $\mathrm{QS} = -\ln \frac{N_q}{N}$, where $N_q$ is the number of documents that contain at least one query term. A query that touches fewer documents is predicted to do better.

We add the number of distinct terms $m$ as a baseline that knows nothing about the collection.

**Proposition 2.** For a query of one term, QS, AvIDF and MaxIDF are equal.

*Proof.* With one term $t$, the documents containing at least one query term are the documents containing $t$, so $N_q = \mathit{df}_t$ and $\mathrm{QS} = -\ln(\mathit{df}_t / N) = \ln(N/\mathit{df}_t)$. The mean and the maximum of a single value are that value. $\square$

Hauff (2010, §2.6.2) notes the same. The three predictors differ only in how a query's terms combine: the mean, the largest, or the union of their document sets.

Published results set expectations. On TREC queries (titles, except descriptions averaging 16.1 words for TREC-4), average IDF had Spearman correlations with AP between 0.289 and 0.474 on five query sets (Cronen-Townsend et al., 2002, Table 3). On the 1,804 query variants of the TREC-9 Query Track pooled together it fell near zero, 0.025 (Table 4), against 0.39 for the clarity score on the same variants (Table 2). Over several TREC collections, Hauff (2010, §2.6.3) found MaxSCQ the best of these predictors overall, but with a complete breakdown on one query set (topics 301 to 350), and found that the predictors' performance varied considerably from one query set to another, even within one collection.

## The clarity score: how unusual the selected documents' language is

The clarity score looks at the documents that a query's words select. If they share a vocabulary that is unusual for the collection, the query has picked out one coherent subject, and the system can probably find it. If they look like the collection at large, the query is vague or ambiguous. The score measures that unusualness as a divergence between two word distributions.

### The definition

Cronen-Townsend, Zhou and Croft (2002, §2.1) build a **query language model** in three steps. Each document $d$ has a smoothed unigram model, the Jelinek–Mercer mixture of [[language-models-for-retrieval|Language Models for Retrieval]] with document weight $\lambda = 0.6$ (their Eq. 3):

$$P(w \mid d) = \lambda\,\frac{\mathit{tf}_{w,d}}{L_d} + (1 - \lambda)\,P_c(w),$$

where $L_d$ is the length of $d$ and $P_c(w) = \mathit{cf}_w / T$ is the collection model, $T$ being the number of tokens in the collection. Each document is weighted by how likely its model is to generate the query: $P(q \mid d) = \prod_{t \in q} P(t \mid d)$, the product over the query's tokens (their Eq. 2), turned into $P(d \mid q)$ by Bayes' rule with a uniform prior over the set $R$ of documents containing at least one query term and zero prior elsewhere. The query model is the weighted average of the document models (their Eq. 1):

$$P(w \mid q) = \sum_{d \in R} P(w \mid d)\,P(d \mid q).$$

The authors note that this is the first of Lavrenko and Croft's two estimates of a relevance model (their footnote 1), the i.i.d. sampling estimate that [[query-expansion|Query Expansion]] derives and calls RM1. The **clarity score** is the relative entropy of the query model with respect to the collection model, in bits (their Eq. 4):

$$\mathrm{clarity}(q) = \sum_{w \in V} P(w \mid q)\,\log_2 \frac{P(w \mid q)}{P_c(w)},$$

summed over the vocabulary $V$. The paper estimated the query model from a sample of at most 500 documents; Cranfield is small enough that we use every document of $R$ exactly.

### What the definition guarantees

The clarity score is nonnegative, zero only for a query that selects the collection's own language, and it splits into a cross-entropy minus an entropy.

**Theorem 3 (clarity is a divergence).** $\mathrm{clarity}(q) = D(P(\cdot \mid q) \,\|\, P_c) \ge 0$, with equality exactly when the query model equals the collection model. Also,

$$\mathrm{clarity}(q) = H\big(P(\cdot \mid q), P_c\big) - H\big(P(\cdot \mid q)\big),$$

the cross-entropy of the query model under the collection model minus the query model's entropy, both in bits.

*Proof.* The first equality is the definition of the Kullback–Leibler divergence. If $P(w \mid d) > 0$, then $\mathit{tf}_{w,d} > 0$ or $P_c(w) > 0$, and $\mathit{tf}_{w,d} > 0$ implies $\mathit{cf}_w > 0$, that is $P_c(w) > 0$. So $P(w \mid q) > 0$ only where $P_c(w) > 0$, and the divergence is finite. (Every word of $V$ occurs in the collection, so in fact $P_c(w) > 0$ throughout.) Gibbs' inequality, proved in [[cross-entropy-and-kl-divergence|Cross-Entropy and Kullback–Leibler Divergence]], gives $D \ge 0$ with equality only when the two distributions agree. For the decomposition split the logarithm: $\sum_w P(w \mid q)\log_2 \frac{1}{P_c(w)} - \sum_w P(w \mid q)\log_2 \frac{1}{P(w \mid q)}$, which are the cross-entropy and the entropy. $\square$

The decomposition reads as the paper's own gloss (§2.2): the clarity score is the number of bits wasted on average when words drawn from the query model are encoded with a code built for the collection model. A query model concentrated on a few words has low entropy, and if those words are rare in the collection their code lengths are long, so the difference is large.

### Ambiguity lowers the score by an exact amount

Cronen-Townsend et al. (2002, §3) show by example that ambiguity lowers the clarity score: in TREC-7, *railroad train dog* scored lower than *railroad train caboose* and *obedience train dog* (Figure 3). The mechanism can be stated exactly.

**Theorem 4 (the cost of mixing two subjects).** Let the documents a query selects come from two subjects, with query models $P_A$ and $P_B$ that are zero wherever $P_c$ is zero (as mixtures of smoothed document models are), and mixing weight $0 < \pi < 1$, so that the query model is $M = \pi P_A + (1 - \pi) P_B$. Then

$$D(M \,\|\, P_c) = \pi\,D(P_A \,\|\, P_c) + (1 - \pi)\,D(P_B \,\|\, P_c) - J_\pi(P_A, P_B),$$

where $J_\pi(P_A, P_B) = \pi\,D(P_A \,\|\, M) + (1 - \pi)\,D(P_B \,\|\, M) \ge 0$ is the Jensen–Shannon divergence of the two subjects with weights $\pi$ and $1 - \pi$.

*Proof.* Wherever $P_A(w) > 0$ we have $M(w) \ge \pi P_A(w) > 0$ and $P_c(w) > 0$, so every term below is finite. There write $\log_2 \frac{M(w)}{P_c(w)} = \log_2 \frac{P_A(w)}{P_c(w)} - \log_2 \frac{P_A(w)}{M(w)}$, and the same with $P_B$. Then

$$\sum_w \pi P_A(w) \log_2 \frac{M(w)}{P_c(w)} = \pi\,D(P_A \,\|\, P_c) - \pi\,D(P_A \,\|\, M),$$

and, by the same steps with $P_B$ in place of $P_A$ and weight $1 - \pi$ in place of $\pi$,

$$\sum_w (1 - \pi) P_B(w) \log_2 \frac{M(w)}{P_c(w)} = (1 - \pi)\,D(P_B \,\|\, P_c) - (1 - \pi)\,D(P_B \,\|\, M).$$

Terms with $P_A(w) = 0$ or $P_B(w) = 0$ contribute 0 to their sums, by the convention for zero probabilities. The sum of the two left-hand sides is $\sum_w M(w) \log_2 \frac{M(w)}{P_c(w)} = D(M \,\|\, P_c)$, which gives the identity. Each $D(\cdot \,\|\, M)$ is nonnegative by Gibbs' inequality, so $J_\pi \ge 0$. (At $\pi = 0$ or 1 the query model is one subject and there is nothing to prove.) $\square$

In words: the clarity of a mixed result is the average clarity of its subjects minus a penalty, and the penalty is exactly how distinguishable the subjects are from each other. Two subjects with disjoint vocabularies, mixed half and half, lose one full bit (Worked Problem 1). The theorem makes exact the convexity of the divergence in its first argument, whose inequality form [[cross-entropy-and-kl-divergence|the divergence article]] proves.

### Query 185's clarity score, term by term

For Cranfield query 185, *experimental studies on panel flutter*, the set $R$ holds the 542 abstracts that contain at least one of its four stemmed terms *experiment*, *studi*, *panel*, *flutter*. Its clarity score is 1.169 bits. The weights $P(d \mid q)$ put 0.710 on abstract 856, 0.142 on abstract 857 and 0.034 on abstract 1008, all three judged relevant. The table lists the five largest contributions $P(w \mid q) \log_2 \frac{P(w \mid q)}{P_c(w)}$:

| Term | In the query | $P(w \mid q)$ | $P_c(w)$ | Contribution (bits) |
|---|---|---|---|---|
| panel | yes | 0.0543 | 0.00148 | 0.283 |
| flutter | yes | 0.0360 | 0.00180 | 0.155 |
| were | no | 0.0277 | 0.00373 | 0.080 |
| clamp | no | 0.0119 | 0.00046 | 0.056 |
| buckl | no | 0.0173 | 0.00276 | 0.046 |

The two topical query words lead, as in the paper's Figure 2, where *bank* contributed most (0.416) to a query about the prime lending rate without occurring in it. Here *clamp* and *buckl* (buckling) enter the same way, from the abstracts the query selects. So does *were*, an ordinary word that the analyzer used here does not stop (its stop list is the 33-word list of this site's search), which is frequent in abstracts 856 and 857 and counts as distinctive for that reason alone: the score measures unusual language, not topical language. A stop list holds only the most frequent function words; [[stop-words|Stop Words]] shows how such lists are built and what they leave in.

### Long queries collapse the weights onto one abstract

The weights in query 185's model are already concentrated: one abstract carries 0.710 of them. For longer queries the concentration is extreme, and Cranfield's queries are long. They average 11.86 tokens after stop-word removal and stemming, counting only terms that occur in the collection (median 11.0), against the "usually a few words" of the TREC titles in most of the paper's experiments (Table 1). The paper did test long queries: TREC-4's descriptions averaged 16.1 words, and the authors observed that "Query length does not seem to effect the correlation results much", since TREC-4's coefficient (0.490) was similar to the others (§4.1). So length alone did not break their estimate. Their estimate sampled up to 500 documents, and they also observed that query models estimated from too few documents give clarity scores that are too high (§6.2). Proposition 5 shows how, with all of $R$ weighted by $P(q \mid d)$, long queries leave the model resting on very few documents in effect; why TREC-4 escaped this, with its sampling and its descriptions, is open.

**Proposition 5.** For two documents $d, d'$ in $R$,

$$\frac{P(d \mid q)}{P(d' \mid q)} = \prod_{t \in q} \frac{P(t \mid d)}{P(t \mid d')},$$

the product running over the query's tokens. If every factor is bounded away from 1 in the same direction, the ratio grows geometrically with the number of tokens.

*Proof.* The prior is uniform on $R$, so Bayes' rule gives $P(d \mid q) = P(q \mid d) / \sum_{d'' \in R} P(q \mid d'')$; the normalizer cancels in the ratio, and $P(q \mid d)$ is the product over tokens. If each factor is at least $c > 1$, a query of $n$ tokens gives a ratio of at least $c^n$; if each is at most $1/c$, the ratio is at most $c^{-n}$. $\square$

A useful summary of concentration is the **effective number of documents**, $1 / \sum_d P(d \mid q)^2$: it equals $k$ when $k$ documents share the weight equally. Over the 225 queries its median is 1.53, with quartiles 1.02 and 3.29, and for 58.2% of the queries it is below 2. For most queries the "query model" is the model of one or two abstracts, and the clarity score measures how unusual the top abstract's vocabulary is, not how coherent a set of results is. Worked Problem 2 traces query 2, whose model is the model of one abstract to three decimal places. Across queries, Kendall's $\tau$ between clarity and the effective number of documents is $-0.622$: the fewer documents the weights rest on, the higher the score.

The remedy we test is a variant of our own, not the paper's, chosen after we had seen the collapse: average the same smoothed document models with equal weight over BM25's top 10, which removes the dependence of the weights on query length. Its effect is measured below. The 2004 follow-up by the same authors used equal weights on the top 100 documents for a related model of a ranked list (Cronen-Townsend, Zhou and Croft, 2004, §2), so equal weights have a precedent in this line of work.

## Predictors that read the retrieval scores: WIG and NQC

If the top-ranked documents score far above what the collection as a whole would score, or far above the rest of the list, the ranker has found something that matches the query distinctively. WIG measures the first gap and NQC the spread behind the second.

### WIG: the top documents' likelihood against the collection's

Zhou and Croft (2007, §3.1) define the **weighted information gain** of a ranked list $L$ for query $q$ (their Eq. 8):

$$\mathrm{WIG}(q) = \frac{1}{K} \sum_{d \in T_K(L)} \sum_{\xi \in F(q)} \lambda_\xi \log \frac{P(\xi \mid d)}{P(\xi \mid C)},$$

where $T_K(L)$ is the top $K$ documents of $L$, $F(q)$ is a set of features of the query (single terms and, in their full model, proximity features from the sequential dependence model of [[term-dependence-models|Term Dependence Models]]), and $P(\xi \mid C)$ is the feature's probability in the collection. For single terms the weight is $\lambda_T / \sqrt{\lvert T(q) \rvert}$ (their Eq. 6), with $\lambda_T = 0.8$; the authors chose the square root "to penalize a feature set of large size appropriately" (§3.1). We use single terms only, so $F(q)$ is the set of the query's $m$ distinct terms, with the same smoothed document model as the clarity score. We set $\lambda_T = 1$, so each weight is $1/\sqrt{m}$; a constant factor leaves all three correlation coefficients unchanged (Proposition 1).

**Proposition 6 (WIG is a difference of log-likelihoods).** With single-term features, $\lambda_T = 1$ and Jelinek–Mercer document models,

$$\mathrm{WIG}(q) = \frac{1}{\sqrt{m}}\left( \frac{1}{K}\sum_{d \in T_K(L)} \ln P(q \mid d) - \ln P(q \mid C) \right),$$

where $P(q \mid d) = \prod_{t \in q} P(t \mid d)$ over the distinct terms and $P(q \mid C) = \prod_{t \in q} P_c(t)$. Also, $P(q \mid C)$ is exactly the query likelihood of the whole collection treated as a single document.

*Proof.* The double sum is $\sum_d \sum_t [\ln P(t \mid d) - \ln P_c(t)] = \sum_d [\ln P(q \mid d) - \ln P(q \mid C)]$; dividing by $K$ and multiplying by $1/\sqrt{m}$ gives the formula. For the second claim, concatenate all documents into one document $D_C$ of length $T$. Its relative frequency of $t$ is $\mathit{cf}_t / T = P_c(t)$, so its smoothed model is $\lambda P_c(t) + (1 - \lambda) P_c(t) = P_c(t)$, and its query likelihood is $P(q \mid C)$. $\square$

So WIG is the average query log-likelihood of the top $K$ documents, measured from the score the collection itself would get, per square root of query length. Zhou and Croft built the collection's side the same way, as one document made by concatenating every document (§3.1). They found WIG robust to $K$ on the TREC Terabyte topics and best with a small $K$, such as 5, on the Robust 2004 topics (§4.2.1); we use $K = 5$, and $K = 1$, 10 and 20 as variants. For query 185 the five abstracts at the top of BM25's list have log-likelihoods averaging $-16.710$ against $-24.588$ for the collection, a difference of 7.879 before rounding, so $\mathrm{WIG} = 7.879/2 = 3.939$ (Worked Problem 5).

### NQC: the spread of the top scores

Shtok, Kurland, Carmel, Raiber and Markovits (2012) predict from the standard deviation of the retrieval scores of the top-ranked documents. Their abstract argues that, for retrieval methods based on surface-level similarity between document and query, that standard deviation can serve as a surrogate for the presumed amount of **query drift** in the list: the presence of aspects unrelated to the query. Only the abstract of that article was consulted. The predictor is known as NQC, **normalized query commitment**. Ganguly and Yilmaz (2023, §2.1) give its rationale as a query with a well-defined information need being likely to produce a more non-uniform distribution of retrieval scores, and restate the formula (their Eq. 2):

$$\mathrm{NQC}(q) = \frac{\sqrt{\frac{1}{k}\sum_{i=1}^{k} \big(s_i - \bar s\big)^2}}{s(C)},$$

where $s_1, \dots, s_k$ are the scores of the top $k$ documents, $\bar s$ their mean, and $s(C)$ a score of the query against the collection as a whole, which Ganguly and Yilmaz describe as computed by aggregating collection statistics such as IDF over the query terms. The normalizer makes the spreads of different queries comparable.

BM25 has no natural collection score, so we take as normalizer the sum of the BM25 inverse document frequencies $\mathrm{idf}_t = \ln\!\left(1 + \frac{N - \mathit{df}_t + 0.5}{\mathit{df}_t + 0.5}\right)$ over the query's tokens. That is this article's choice, justified by the following bound. The IDF is Lucene's form, which [[implementing-bm25|Implementing BM25]] compares with the other variants; unlike the original Robertson–Spärck Jones form it is never negative, which the proof uses.

**Proposition 7.** With BM25 parameters $k_1 > 0$ and $0 \le b \le 1$, every document's score is less than $(k_1 + 1)\sum_{t \in q} \mathrm{idf}_t$, the sum over the query's tokens, for any query with a term in the collection. Hence the normalized scores $s_i / \sum_t \mathrm{idf}_t$ lie in $[0, k_1 + 1)$, and NQC with this normalizer is less than $(k_1 + 1)/2$.

*Proof.* Each $\mathrm{idf}_t > 0$, since the argument of its logarithm exceeds 1 (because $N - \mathit{df}_t + 0.5 > 0$). Each token contributes $\mathrm{idf}_t \cdot \frac{\mathit{tf}\,(k_1 + 1)}{\mathit{tf} + k_1 B_d}$ with $B_d = 1 - b + b\,L_d / L_{\mathrm{avg}} > 0$. The fraction is 0 when $\mathit{tf} = 0$ and otherwise less than $k_1 + 1$, because $\mathit{tf} < \mathit{tf} + k_1 B_d$. Summing over tokens gives the first claim. Values in an interval of length $\ell$ have standard deviation at most $\ell/2$: for any $c$, $\frac{1}{k}\sum (s_i - \bar s)^2 \le \frac{1}{k}\sum (s_i - c)^2$, and with $c$ the interval's midpoint every $\lvert s_i - c \rvert \le \ell / 2$. With $\ell = k_1 + 1$ the spread is at most $(k_1 + 1)/2$. Equality would need every normalized score at 0 or at $k_1 + 1$; the upper end is never reached, so all scores would be 0 and the spread 0. So the inequality is strict. $\square$

On Cranfield, with $k_1 = 1.2$, the largest normalized score over all queries is 1.837, below the bound 2.2, and the largest NQC at $k = 100$ is 0.325, below 1.1. We use $k = 100$, with $k = 10$ and 50 as variants, and also report the raw standard deviation without normalization (SD@100).

## The predictors measured on Cranfield

**Setup.** The ranker is BM25 ($k_1 = 1.2$, $b = 0.75$; `cranexp.py`), its average precision computed over the top 1,000 for each of the 225 Cranfield queries. Its mean is 0.3066, the MAP that [[comparing-ranking-models|Comparing Ranking Models]] sets beside Boolean, TF-IDF and Binary Independence Model runs on the same queries. Every query has at least one relevant abstract. Post-retrieval predictors read BM25's list; the clarity score in the paper's form reads every abstract with a query term. The table gives each predictor's Pearson and Kendall coefficients with average precision and their 95% bootstrap intervals:

| Predictor | Pearson $r$ | 95% interval | Kendall $\tau$ | 95% interval |
|---|---|---|---|---|
| Distinct terms $m$ | −0.069 | −0.205 to 0.073 | −0.015 | −0.114 to 0.085 |
| AvIDF | 0.125 | −0.026 to 0.278 | 0.087 | −0.005 to 0.177 |
| MaxIDF | 0.051 | −0.090 to 0.194 | 0.016 | −0.081 to 0.113 |
| AvSCQ | 0.175 | 0.036 to 0.315 | 0.154 | 0.061 to 0.244 |
| MaxSCQ | 0.274 | 0.152 to 0.392 | 0.185 | 0.096 to 0.270 |
| Query scope | 0.141 | −0.024 to 0.312 | 0.099 | 0.009 to 0.189 |
| Clarity (paper's form) | 0.221 | 0.098 to 0.341 | 0.140 | 0.057 to 0.222 |
| Clarity, equal weights, top 10 (chosen after looking) | 0.419 | 0.311 to 0.522 | 0.276 | 0.196 to 0.354 |
| WIG, $K = 5$ | 0.414 | 0.300 to 0.521 | 0.270 | 0.188 to 0.349 |
| NQC, $k = 100$ | 0.392 | 0.261 to 0.510 | 0.258 | 0.173 to 0.343 |

Spearman's coefficients, for comparison with Cronen-Townsend et al.: 0.125 for AvIDF, 0.211 for the clarity score, 0.399 for WIG and 0.372 for NQC.

The variants, without intervals (Kendall's $\tau$): the clarity score with $P(d \mid q)$ weights over BM25's top 10 or top 50 instead of all of $R$, 0.129 and 0.139; with equal weights over the top 50, 0.231; WIG with $K = 1$, 10 and 20, 0.183, 0.243 and 0.195; NQC with $k = 10$ and 50, 0.201 and 0.291; the unnormalized standard deviation SD@100, 0.254.

{{figure: clarity-against-ap.svg | BM25's average precision against two clarity scores for the 225 Cranfield queries. On the left, the paper's query model, whose weights rest on one or two abstracts for most queries; on the right, the same document models averaged with equal weight over BM25's top 10, a variant chosen after looking at the data. Notice that the right panel's points rise more steadily with clarity: Kendall's tau is 0.276 there against 0.140 on the left.}}

**Differences, with paired bootstrap intervals** (Kendall's $\tau$, the first minus the second):

- equal-weight clarity minus the paper's clarity: 0.136, interval 0.042 to 0.231 (optimistic: the interval does not account for choosing the variant, and its cutoff, after looking);
- NQC minus AvIDF: 0.171, interval 0.032 to 0.310;
- the paper's clarity minus AvIDF: 0.053, interval −0.047 to 0.158;
- NQC minus the paper's clarity: 0.118, interval 0.004 to 0.230;
- WIG minus NQC: 0.012, interval −0.029 to 0.053;
- NQC minus MaxSCQ: 0.073, interval −0.044 to 0.190;
- WIG minus MaxSCQ: 0.086, interval −0.033 to 0.207;
- WIG minus the paper's clarity: 0.130, interval 0.023 to 0.235;
- equal-weight clarity minus WIG: 0.005, interval −0.085 to 0.094;
- equal-weight clarity minus NQC: 0.018, interval −0.070 to 0.105.

**What the experiment shows.** On Cranfield with BM25, the three predictors that read BM25's top documents (WIG, NQC, and the clarity score computed over BM25's top 10 with equal weights) reach Kendall coefficients of 0.258 to 0.276, and the paired intervals do not separate them. Every pre-retrieval predictor has a lower point estimate. NQC's advantage over AvIDF has an interval above zero, but the best pre-retrieval predictor, MaxSCQ, is not separated from WIG or NQC by its paired intervals. AvIDF's own interval includes zero, and so do those of MaxIDF and the query length. The clarity score in the paper's form is below WIG and NQC, with paired intervals for both differences above zero, the one against NQC only just. Its equal-weight variant does much better, consistent with the collapse of the weights that Proposition 5 describes. That variant was chosen after the paper's form had been seen to suffer from the collapse, and the top-10 cutoff was the better of two tried, so its advantage is an observation on this collection, not a tested hypothesis.

**The published correlations are higher, on other collections and rankers.** Cronen-Townsend et al. (2002, Table 1) report Spearman coefficients between 0.368 and 0.577 for the clarity score on TREC queries (titles, except descriptions averaging 16.1 words for TREC-4), with query-likelihood retrieval. Zhou and Croft (2007, Table 4) report Pearson coefficients of 0.574 for WIG and 0.333 for the clarity score on 100 Terabyte topics over GOV2, and on the Robust 2004 topics 0.468 and 0.464 (Table 5); their retrieval used the Markov random field model with proximity features (§4.1), and for the clarity score on the Terabyte topics they tried several parameter settings and report the highest correlation found (§4.2.1); on Robust 2004 they used the parameters of their earlier robustness-score paper (§4.2.1). The gap has candidate explanations that this experiment does not separate: Cranfield's queries are long sentences rather than titles, the collection is small, and the rankers differ.

**Queries 185 and 134 under the predictors.** Query 185 ranks 10th of 225 by AP; NQC ranks it 1st and WIG 12th, while the paper's clarity score ranks it 139th. Query 134 ranks 45th by AP, but NQC ranks it 158th and WIG 151st. Both predictors read BM25's list for query 134, whose first abstract, 1028, is relevant. Its WIG, 1.673, is below the mean over all queries, 2.221: the top five abstracts generate the query less readily, relative to the collection, than for most queries. Its NQC, 0.085, is below the mean, 0.111: its top scores are bunched. The predictors underrated query 134's initial ranking.

## Deciding whether to expand a query on a predictor

A predictor earns its keep only if some decision changes with it. Cronen-Townsend et al. (2002, §6) set thresholds on the clarity score to single out queries predicted to perform poorly "for special treatment", and planned a system that would cluster such a query's results by word usage and let the searcher choose a cluster or add words (§8). Expansion is the decision tested here. Pseudo-relevance feedback raises average effectiveness and harms some queries badly, and Xu and Croft (1996, §6) found, for their best local-feedback run on TREC-4, that it tended to hurt queries that performed poorly: of the 9 queries whose unexpanded average precision was below 5%, it hurt 8. If the harm fell on the poorly answered queries, a system could expand only the queries predicted to do well. On Cranfield that premise is not borne out, as shown below. The question is whether a predictor of AP is a predictor of the gain from expansion.

A gate that skips expansion for some queries changes the mean only through the queries it skips: it gains what expansion would have cost them and loses what it would have given them. If the predictor says nothing about which queries expansion hurts, skipping cannot be expected to help.

Write $\Delta_q$ for the change in AP when query $q$ is expanded. A **gate** with threshold $\theta$ expands $q$ exactly when $\phi(q) \ge \theta$.

**Theorem 8 (what a gate can gain).** Over queries $q_1, \dots, q_n$,

$$\mathrm{MAP}_{\text{gate}} - \mathrm{MAP}_{\text{always}} = -\frac{1}{n} \sum_{i:\ \phi(q_i) < \theta} \Delta_{q_i}.$$

If queries are drawn from a population in which $\phi(q)$ and $\Delta_q$ are independent and $E[\Delta_q] > 0$, then for every fixed $\theta$ the expected difference is $-P(\phi(q) < \theta)\,E[\Delta_q] \le 0$.

*Proof.* Expanded queries contribute the same AP under both policies; a skipped query contributes its unexpanded AP, which is its expanded AP minus $\Delta_q$. Averaging over the $n$ queries gives the identity. Under independence, the expectation of $\mathbf{1}[\phi(q) < \theta]\,\Delta_q$ factors into $P(\phi(q) < \theta)\,E[\Delta_q]$, and the expectation of the sum is $n$ times that. $\square$

So a gate can only help if the skipped queries have a negative mean change, which, in expectation, requires the predictor to be associated with $\Delta_q$, not with AP. A gate on one sample can still gain or lose by chance.

**The expansion.** Pseudo-relevance feedback as in `prf_detail.py`: BM25's top 10 abstracts are assumed relevant, the 10 best expansion terms are added with weight 0.5, and BM25 is rerun. Over the 225 queries its MAP is 0.3243 against BM25's 0.3066, a mean change of +0.0177; 127 queries improve and 91 lose (AP over the top 1,000; over the full ranking, as [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]] computes it, 128 improve).

**Do the predictors predict the change?** No predictor tried does detectably. The table gives Kendall's $\tau$ between each predictor and $\Delta_q$, with percentile intervals from the first 2,000 of the bootstrap resamples:

| Predictor | $\tau$ with $\Delta_q$ | 95% interval |
|---|---|---|
| AvIDF | 0.058 | −0.028 to 0.145 |
| AvSCQ | 0.079 | −0.006 to 0.160 |
| MaxSCQ | 0.011 | −0.078 to 0.099 |
| Query scope | 0.070 | −0.016 to 0.161 |
| Clarity (paper's form) | 0.039 | −0.052 to 0.127 |
| Clarity, equal weights, top 10 (chosen after looking) | 0.057 | −0.032 to 0.151 |
| WIG, $K = 5$ | −0.034 | −0.125 to 0.058 |
| NQC, $k = 100$ | −0.029 | −0.117 to 0.062 |
| BM25's actual AP | −0.011 | −0.105 to 0.078 |
| Drift score (negated) | −0.080 | −0.165 to 0.005 |

Every interval contains zero and lies between −0.17 and 0.17, so no predictor shows a detectable association with the gain; associations weaker than about $\lvert\tau\rvert = 0.17$ are not ruled out. The decisive row is BM25's actual AP: even the true initial performance shows no detectable association with the gain from expansion on Cranfield. On this sample the 20% of queries with the lowest WIG gained more than the average (+0.0296 against +0.0177), the opposite of the premise; that subgroup of 45 queries carries no interval.

The last row tests a predictor built for this decision. Cronen-Townsend, Zhou and Croft (2004, §2) compare a language model of the unexpanded list with one of the expanded list, with equal weight on each list's top 100 documents, by a weighted relative entropy restricted to the $T$ terms that contribute most to the unexpanded model's clarity; a high value means the expanded list has strayed from the query's most distinctive words, and expansion is skipped. We use $T = 10$, their Figure 1's setting (they report the method not very sensitive to $T$ between 5 and 50, §2), and the Jelinek–Mercer document models ($\lambda = 0.6$) used for the clarity score. On TREC their selective expansion beat expanding every query on three of the six test sets and fell short on two (Table 1; on the sixth the score distributions were too similar to set a threshold). On Cranfield the score shows no detectable association with the change either.

**The gates on one split.** For each predictor, $\theta$ is chosen on the 112 development queries of `cranexp.py`'s split to maximize their MAP (a threshold above every value means never expanding; ties go to the lower threshold, which expands more), and applied to the 113 test queries. On the test queries, never expanding gives MAP 0.2974, always expanding 0.3055, and an oracle that expands exactly the queries that gain 0.3344. The fitted gates expand most queries: 112 of 113 under the paper's clarity score and under WIG, 106 under NQC. Their test MAPs differ from always expanding by +0.0001 (clarity), 0.0000 (WIG), −0.0013 (NQC) and +0.0005 (AvIDF). The one gate that skipped many queries, query scope with 47 skipped, lost 0.0075 (Worked Problem 4).

**The gates on 30 random splits.** One split can mislead, so the procedure was repeated on 30 further random splits of the same sizes (seeds 1 to 30). The table gives the test-MAP difference of each gate from always expanding:

| Gate | Median | Quartiles | Better / worse / equal |
|---|---|---|---|
| AvIDF | −0.0024 | −0.0060 to −0.0008 | 4 / 25 / 1 |
| MaxSCQ | −0.0002 | −0.0013 to 0.0007 | 14 / 16 / 0 |
| Query scope | −0.0007 | −0.0085 to 0.0004 | 11 / 17 / 2 |
| Clarity (paper's form) | −0.0024 | −0.0045 to −0.0009 | 4 / 24 / 2 |
| Clarity, equal weights, top 10 (chosen after looking) | −0.0011 | −0.0053 to 0.0001 | 10 / 20 / 0 |
| WIG, $K = 5$ | −0.0013 | −0.0025 to 0.0000 | 7 / 21 / 2 |
| NQC, $k = 100$ | 0.0000 | −0.0013 to 0.0000 | 11 / 15 / 4 |
| Drift score | 0.0000 | −0.0005 to 0.0000 | 0 / 13 / 17 |
| BM25's actual AP | 0.0000 | −0.0001 to 0.0000 | 0 / 10 / 20 |
| Oracle (expand iff $\Delta_q > 0$) | +0.0265 | 0.0246 to 0.0283 | 30 / 0 / 0 |

For scale, always expanding beat never expanding by a median of 0.0166 (quartiles 0.0119 to 0.0213) on the same test halves. No gate built on a predictor (every row but the oracle) improved on always expanding in a majority of splits; the best they did was to learn to expand almost everything, and the rest lost a little. That is what Theorem 8 predicts when predictor and gain are unrelated: the identity charges every skipped query its expected gain. The oracle shows that there was something to gain, 0.0265 at the median, if the queries that expansion hurts could be recognized; on Cranfield none of these predictors recognizes them.

## What is proved here, what is cited, what the experiment shows

**Proved here:** which transformations of a predictor leave each correlation coefficient unchanged (Proposition 1); the equality of query scope, AvIDF and MaxIDF for one-term queries (Proposition 2); that the clarity score is a nonnegative divergence, zero only for the collection model, and equal to a cross-entropy minus an entropy (Theorem 3); the exact loss of clarity when two subjects are mixed, the Jensen–Shannon divergence between them (Theorem 4); the geometric concentration of the query model's weights with query length (Proposition 5); that single-term WIG is a normalized difference of query log-likelihoods and that the collection as one document has the collection model (Proposition 6); a bound on BM25 scores that makes the IDF sum a scale for NQC (Proposition 7); and the identity and the independence corollary for gated expansion (Theorem 8).

**Cited, not proved:** the definitions of the clarity score (Cronen-Townsend, Zhou and Croft, 2002), WIG (Zhou and Croft, 2007), NQC (Shtok et al., 2012, from the abstract; the formula as restated by Ganguly and Yilmaz, 2023), SCQ and query scope (as defined by Hauff, 2010), and the model-comparison score (Cronen-Townsend, Zhou and Croft, 2004); every published correlation and MAP quoted; Gibbs' inequality and the bootstrap's percentile interval, proved on the linked pages.

**What the experiment shows, on Cranfield with BM25 only:** post-retrieval predictors correlate with AP at Kendall $\tau$ of 0.258 to 0.276 and pre-retrieval predictors have lower point estimates (the best, MaxSCQ, not separated from WIG or NQC by paired intervals); the paper's clarity score suffers from the concentration of its weights on long queries, and an equal-weight variant (chosen after looking) does not; no predictor, nor the true initial AP, shows a detectable association with the gain from pseudo-relevance feedback (every interval within $\pm 0.17$), and no gate built on them beats expanding every query in a majority of 30 splits.

## Questions the experiment leaves open

- **Why did TREC-4's 16-word descriptions keep a clarity correlation of 0.490 while Cranfield's 12-token queries collapse?** Proposition 5 predicts that weighting all of $R$ by $P(q \mid d)$ degrades with query length, yet Cronen-Townsend et al. (2002, §4.1) saw no such effect with sampled estimates. Computing the paper's form, a sampled form and the equal-weight form on a collection with short and long formulations of the same topics, such as the title and description fields of TREC Robust 2004, and comparing Kendall's $\tau$ and the effective number of documents by query length, would answer it.
- **Is there any predictor of the gain from expansion on Cranfield?** None of the predictors tested here shows a detectable association with it, nor does the true initial AP. Candidates are the agreement between the first and the expanded list (for example the overlap of their top 10), or a model of $\Delta_q$ trained on development queries and tested by cross-validation; Theorem 8 gives the bar to clear, a negative mean change among skipped queries.
- **Could a predictor weight this site's fusion per query?** The site's full search results fuse BM25F and a dense ranking by reciprocal rank fusion with the same constant for every query (`app/hybrid.py`, $K = 60$). Computing WIG and NQC on the BM25F list for the site's evaluation queries (`tools/search/eval/`) would say whether predicted-poor queries gain from leaning on the dense ranking; any such claim needs the reweighted ranking's own top results pooled and judged first.
- **What does NQC's original normalizer do?** This article normalized BM25's spread by the IDF sum, its own choice. Reading Shtok et al. (2012) in full, and repeating the table with query-likelihood retrieval, where the collection score $\ln P(q \mid C)$ of Proposition 6 is the natural normalizer, would settle whether the choice matters.

## Terms used on this page

- **Query performance prediction**: estimating, without relevance judgments, how well a system answers a query.
- **Predictor**: a function of the query, the collection and possibly the ranked list, judged by its correlation with a measure such as average precision across queries.
- **Pre-retrieval, post-retrieval**: predictors that use only the query and collection statistics, and those that also read the ranked list.
- **Query language model**: the average of smoothed document models weighted by $P(d \mid q)$, the first of Lavrenko and Croft's relevance-model estimates.
- **Clarity score**: the Kullback–Leibler divergence, in bits, of the query language model from the collection model.
- **Effective number of documents**: $1 / \sum_d P(d \mid q)^2$, the number of equally weighted documents that would give the same concentration.
- **WIG** (weighted information gain): the mean log-likelihood ratio of the query's features in the top $K$ documents against the collection, per square root of the number of features.
- **NQC** (normalized query commitment): the standard deviation of the top $k$ retrieval scores divided by a score of the query against the collection.
- **Query drift**: the movement of a ranked list or an expanded query toward a subject its top documents share that is not the query's.
- **Gate**: a rule that applies a query-level operation (here, expansion) exactly when a predictor reaches a threshold; the **oracle** gate expands exactly the queries that gain.

## Worked problems

These problems extend the article: two exact cases of its theorems, a failure traced to its cause on Cranfield, the comparison that settles which coefficient to report, and WIG computed from scores. The script checks every number.

**Problem 1 (clarity in exact bits, and the cost of ambiguity).** (a) A collection model over four words is $P_c = (\tfrac12, \tfrac14, \tfrac18, \tfrac18)$ and a query model is $(\tfrac18, \tfrac18, \tfrac14, \tfrac12)$. Compute the clarity score and check Theorem 3's decomposition. (b) With a uniform collection model on four words, subject $A$ is $(\tfrac12, \tfrac12, 0, 0)$ and subject $B$ is $(0, 0, \tfrac12, \tfrac12)$. Compute the clarity of $A$, of $B$, and of mixtures with $\pi = \tfrac12$ and $\pi = \tfrac34$.

(a) The ratios $P(w \mid q)/P_c(w)$ are $\tfrac14, \tfrac12, 2, 4$, with logarithms $-2, -1, 1, 2$, so the clarity is $\tfrac18(-2) + \tfrac18(-1) + \tfrac14(1) + \tfrac12(2) = -\tfrac14 - \tfrac18 + \tfrac14 + 1 = \tfrac78$ bit. The cross-entropy is $\tfrac18 \cdot 1 + \tfrac18 \cdot 2 + \tfrac14 \cdot 3 + \tfrac12 \cdot 3 = \tfrac{21}{8}$ bits and the entropy $\tfrac18 \cdot 3 + \tfrac18 \cdot 3 + \tfrac14 \cdot 2 + \tfrac12 \cdot 1 = \tfrac{14}{8}$ bits; the difference is $\tfrac78$. Two words that the collection rarely uses carry three quarters of the query model, and that is where the bits come from.

(b) Each subject puts $\tfrac12$ on two words of collection probability $\tfrac14$, so its clarity is $\log_2 2 = 1$ bit. The half-and-half mixture is uniform, equal to the collection model, so its clarity is 0: Theorem 4 says $0 = \tfrac12 + \tfrac12 - J_{1/2}$, and indeed $J_{1/2} = \tfrac12 D(A \,\|\, M) + \tfrac12 D(B \,\|\, M) = \tfrac12 + \tfrac12 = 1$ bit, the whole average clarity. With $\pi = \tfrac34$ the mixture is $(\tfrac38, \tfrac38, \tfrac18, \tfrac18)$ and its clarity is $2 \cdot \tfrac38 \log_2 \tfrac32 + 2 \cdot \tfrac18 \log_2 \tfrac12 = \tfrac34 \log_2 \tfrac32 - \tfrac14 = 0.18872$ bit. The penalty is $J_{3/4} = \tfrac34 \log_2 \tfrac43 + \tfrac14 \log_2 4 = 0.81128$ bit, and $1 - 0.81128 = 0.18872$, as the theorem requires. A query that retrieves one subject three times as often as another has lost more than four fifths of its clarity, although the dominant subject is perfectly clear. This is the property that makes the score a measure of ambiguity, and also why it can call a query poor when the minority subject is merely noise.

**Problem 2 (why query 2's clarity is the clarity of one abstract).** Query 2 asks what structural and aeroelastic problems are associated with flight of high speed aircraft. Its clarity score is 2.101 bits, the 20th highest of 225, yet its AP is 0.223, 123rd. BM25 ranks abstracts 12 and 746 first and second; both are relevant. Explain the clarity score.

By Proposition 5 the ratio of the two abstracts' weights is the product of per-token ratios. In logarithms the nine tokens contribute 4.290 (*structur*), 3.587 (*aircraft*), 0.949 (*high*), 0.923 (*speed*), 0.746 (*flight*), −0.611 (*aeroelast*), −1.371 (*problem*), and 0 for *what* and *associ*, which neither abstract contains. The sum is $\ln P(q \mid 12) - \ln P(q \mid 746) = -44.935 - (-53.447) = 8.512$, a ratio of $e^{8.512} \approx 4{,}974$. Two tokens that abstract 12 contains (*structur* 6 times, *aircraft* twice) and abstract 746 lacks decide it, so $P(d \mid q)$ is 1.000 on abstract 12 to three decimals, and all the others together hold at most 0.0005. The query model is abstract 12's model, and its clarity is 2.101 against 2.102 for abstract 12 alone. With equal weights over BM25's top 10 the score is 0.719. The failure is one of estimation, not of the idea: a product of nine likelihoods is too sharp a weighting to average over a set of results.

**Problem 3 (which coefficient to report).** The unnormalized spread SD@100 has Pearson coefficient 0.316 with AP. Replace it by its logarithm, a strictly increasing transformation that ranks queries identically. What happens to the three coefficients, and what follows for comparing predictors?

Pearson's coefficient becomes 0.344, while Kendall's is 0.254 before and after, as Proposition 1 requires (Spearman's is unchanged too). The logarithm compresses the large spreads, and on this sample the relation with AP becomes more nearly linear. Nothing about the predictor's ability to order queries changed. So a difference of 0.03 in Pearson's coefficient between two predictors can come from their scales alone, while a difference in Kendall's coefficient cannot. That is why this article ranks by $\tau$, and why published Pearson coefficients computed on different scales (Zhou and Croft's Tables 4 to 6 against Cronen-Townsend et al.'s Spearman coefficients) are not directly comparable.

**Problem 4 (a failed gate, decomposed).** On `cranexp.py`'s split the query-scope gate expanded 66 of the 113 test queries and lost 0.0075 MAP against expanding all of them. Account for the loss with Theorem 8.

The gate skipped 47 queries, whose mean change under expansion was +0.0181, above the mean over all 113 test queries; the 66 queries it did expand had a mean change of only +0.0011. By the identity, the loss is $-\frac{1}{113} \sum_{\text{skipped}} \Delta_q = -\frac{47 \times 0.0181}{113} \approx -0.0075$, which the script confirms to machine precision from the unrounded changes. The threshold had been fitted to the development queries, where it skipped 41 queries with a mean change of −0.0005. By the same identity a fitted gate must have a negative total change among the development queries it skips: otherwise expanding every development query, which the fit also tries and prefers on a tie, would have scored at least as well there and been chosen. On the test queries the skipped ones gained more than average. This is Theorem 8's corollary at work on one sample: with no association between the predictor and the gain, a threshold that skips many queries forfeits their expected gain.

**Problem 5 (WIG from scores).** For query 185 the five abstracts at the top of BM25's list have log-likelihoods $\ln P(q \mid d)$ of −14.294, −15.901, −17.795, −17.643 and −17.914 under the smoothed models, summed over the query's four distinct terms, and the collection has $\ln P(q \mid C) = -24.588$. Compute WIG with $K = 5$ and interpret it.

The mean of the five is −16.710. By Proposition 6, WIG is its difference from the collection's −24.588, which before rounding is 7.879, divided by $\sqrt{4} = 2$: $\mathrm{WIG} = 3.939$, the value computed from the definition. In words, the top five abstracts generate the query about $e^{7.879} \approx 2{,}640$ times more readily than the collection as a whole does, on average in log terms; per square root of query length, the gain is 3.939 nats. The order of the five does not matter, only their level against the collection; NQC, by contrast, reads only their spread. The two measure different things and correlated with AP almost equally here.

## A predictor of quality is not a predictor of gain

On Cranfield with BM25, the predictors that read the ranked list, WIG, NQC and an equal-weight clarity score (the last a variant chosen after looking), reach Kendall coefficients of 0.258 to 0.276 with average precision, and the predictors that read only the query's words have lower point estimates, from near zero to 0.185; the best of them, MaxSCQ, is not separated from WIG or NQC by paired intervals. The clarity score is a Kullback–Leibler divergence, nonnegative and lowered by ambiguity by exactly the Jensen–Shannon divergence between the subjects mixed, but its estimate weighted over all of $R$ by $P(q \mid d)$ rests on one or two documents for most of Cranfield's long queries. WIG is a normalized difference between the top documents' query likelihood and the collection's.

Estimating how well a query is answered is a different task from estimating what an operation will do to it. Deciding per query whether to expand failed here: neither the predictors nor the true initial performance showed a detectable association with the gain from feedback, and a gate can help only through the queries it skips, whose gain it otherwise forfeits. The identity behind that failure holds for any operation applied query by query and scored by a mean over queries: when the operation helps on average, a gate gains in expectation only if its signal is associated with the operation's effect, not only with the query's quality.

[[deciding-whether-to-retrieve|Deciding Whether to Retrieve]] makes the same kind of decision for a language model: whether to retrieve at all, with the change in answer correctness in place of $\Delta_q$ and a cost charged for each retrieval. [[retrieval-in-a-loop|Retrieval in a Loop]] describes methods that make that decision from the model's own confidence (FLARE) or from trained tokens (Self-RAG). [[asking-clarifying-questions|Asking Clarifying Questions]] takes up a different response to an ambiguous query: asking instead of guessing. [[hybrid-retrieval|Hybrid Retrieval]] combines a lexical and a dense ranking the same way for every query, by [[rank-fusion|reciprocal rank fusion]] or by one interpolation weight chosen on held-out queries; a predictor that reads each list is one candidate for choosing that weight per query, untested here.

## References

- Carmel, D., and Yom-Tov, E. (2010). *Estimating the Query Difficulty for Information Retrieval*. Synthesis Lectures on Information Concepts, Retrieval, and Services. Morgan & Claypool. DOI 10.2200/S00235ED1V01Y201004ICR015; reissued by Springer, DOI 10.1007/978-3-031-02272-2. Abstract only.
- Cronen-Townsend, S., Zhou, Y., and Croft, W. B. (2002). Predicting query performance. In *Proceedings of SIGIR 2002*, 299–306. DOI 10.1145/564376.564429.
- Cronen-Townsend, S., Zhou, Y., and Croft, W. B. (2004). A framework for selective query expansion. In *Proceedings of CIKM 2004*, 236–237. DOI 10.1145/1031171.1031220.
- Ganguly, D., and Yilmaz, E. (2023). Query-specific variable depth pooling via query performance prediction. In *Proceedings of SIGIR 2023*, 2303–2307. DOI 10.1145/3539618.3592046. arXiv:2304.11752. Authors' preprint.
- Hauff, C. (2010). *Predicting the Effectiveness of Queries and Retrieval Systems*. PhD thesis, University of Twente. SIKS Dissertation Series 2010-05.
- He, B., and Ounis, I. (2004). Inferring query performance using pre-retrieval predictors. In *String Processing and Information Retrieval (SPIRE 2004)*, Lecture Notes in Computer Science 3246, 43–54. DOI 10.1007/978-3-540-30213-1_5. Cited from Hauff (2010).
- Shtok, A., Kurland, O., Carmel, D., Raiber, F., and Markovits, G. (2012). Predicting query performance by query-drift estimation. *ACM Transactions on Information Systems*, 30(2), article 11, 1–35. DOI 10.1145/2180868.2180873. Abstract only.
- Xu, J., and Croft, W. B. (1996). Query expansion using local and global document analysis. In *Proceedings of SIGIR 1996*, 4–11.
- Zhao, Y., Scholer, F., and Tsegay, Y. (2008). Effective pre-retrieval query performance prediction using similarity and variability evidence. In *Advances in Information Retrieval (ECIR 2008)*, Lecture Notes in Computer Science 4956, 52–64. DOI 10.1007/978-3-540-78646-7_8. Cited from Hauff (2010).
- Zhou, Y., and Croft, W. B. (2007). Query performance prediction in web search environments. In *Proceedings of SIGIR 2007*, 543–550. DOI 10.1145/1277741.1277835.
