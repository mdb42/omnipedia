---
title: Mean Average Precision
summary: Average precision summarizes one ranking in one number, and mean average precision averages it over queries. Worked step by step on a ten-result ranking and drawn as the area under the precision-recall steps; where the measure came from, from the 11-point average of early TREC to Buckley's non-interpolated average after TREC-1; per-query values for BM25 on Cranfield; why AP is top-heavy, derived from the formula; what AP assumes, with Robertson's user model; the geometric mean of TREC's 2004 Robust track for poorly served queries; four worked problems.
tags: information retrieval, evaluation, MAP, average precision
parent: retrieval-evaluation
---

Average precision (AP) averages the precision at the rank of each relevant document over all relevant documents, a missed one counting zero; mean average precision (MAP) is its mean over queries. On a ranking with relevant documents at ranks 1, 3, 6 and 9 and a fifth never retrieved, AP is 0.522, not the 0.653 of dividing by four. AP equals the area under the uninterpolated precision-recall steps, and it is top-heavy: there, moving a relevant document up one place gains 0.067 from rank 3 and 0.011 from rank 9. For BM25 on Cranfield's 225 queries, the median AP is 0.250, and the geometric mean, introduced at TREC in 2004 to stress poorly served queries, is 0.171 against a MAP of 0.307. Limits: AP assumes binary relevance and complete judgments.

A search system returns ten results, and four of them are relevant, at ranks 1, 3, 6 and 9. A fifth relevant document exists in the collection, and the system never returned it. This is the worked ranking of [[ranked-retrieval-evaluation|Evaluating Ranked Results]], where its precision at 5 is 0.4, its R-precision 0.4, and its 11-point interpolated average 0.566. The first two numbers look at one cutoff, the first five results. They stay at 0.4 if the fourth relevant document moves up from rank 9 to rank 7, or if the missing one is found at rank 11. The third number sees those changes, but only through eleven interpolated values. A measure that rewards a system both for finding every relevant document and for finding each one early has to look at every relevant document.

**Average precision** (AP) does that for one query: it stops at each relevant document, notes the precision there, and averages those precisions over all the relevant documents, so that a document never retrieved counts zero. **Mean average precision** (MAP) is the mean of AP over a set of queries. Manning, Raghavan and Schütze (2008, §8.4) call MAP the "most standard among the TREC community" of the measures for ranked results, one that "provides a single-figure measure of quality across recall levels".

This article assumes [[ranked-retrieval-evaluation|Evaluating Ranked Results]], which defines precision at $k$, the precision-recall curve, interpolated precision and R-precision, and the macro-average of [[precision-and-recall|Precision, Recall, and the F Measure]]. Its Cranfield numbers come from the BIM, TF-IDF and BM25 runs of [[comparing-ranking-models|Comparing Ranking Models]]. It is the home of average precision, mean average precision and the geometric mean of average precisions. It follows Manning, Raghavan and Schütze (2008, §8.4), with Harman (1994) and the trec_eval source for the measure's origin, Voorhees (2005) for the geometric mean and Robertson (2008) for AP's user model. The numbers are computed by `tools/experiments/eval_measures/worked_examples.py` and `cranfield_measures.py` in the site's repository and rounded to three decimals unless stated.

## Average precision for one query

Average precision summarizes the ranking for one query by the precision at each relevant document. For a query with $R$ relevant documents, it is the average, over those $R$ documents, of the precision at the rank where each one is retrieved. A relevant document that is never retrieved contributes a precision of zero. Writing $k_j$ for the rank of the $j$-th relevant document retrieved,

$$\text{AP} = \frac{1}{R} \sum_{j=1}^{R} P@k_j, \qquad \text{with } P@k_j = 0 \text{ if the } j\text{-th relevant document is not retrieved.}$$

The same quantity can be written as a sum over every rank of the ranking, which is how it is usually computed. Let $\mathit{rel}(k)$ be 1 if the document at rank $k$ is relevant and 0 otherwise, and $n$ the length of the ranking. Then

$$\text{AP} = \frac{1}{R} \sum_{k=1}^{n} P@k \cdot \mathit{rel}(k).$$

The factor $\mathit{rel}(k)$ switches off the nonrelevant ranks, leaving one term per retrieved relevant document. Missing relevant documents contribute nothing to the sum but still count in $R$.

The worked ranking has 5 relevant documents, retrieved at ranks 1, 3, 6 and 9, with the fifth never retrieved. The table gives each one's precision and its share of AP.

| Relevant document | Rank | Precision at that rank | Contribution $P@k_j / R$ |
|---|---|---|---|
| 1st | 1 | 1/1 = 1.000 | 0.200 |
| 2nd | 3 | 2/3 = 0.667 | 0.133 |
| 3rd | 6 | 3/6 = 0.500 | 0.100 |
| 4th | 9 | 4/9 = 0.444 | 0.089 |
| 5th | not retrieved | 0 | 0 |

**Example (divide by the relevant, not the retrieved).** The AP of the worked ranking is 0.522, because the sum of the four precisions is divided by 5, the number of relevant documents, and not by 4, the number of them that were retrieved:

$$\text{AP} = \frac{1.000 + 0.667 + 0.500 + 0.444 + 0}{5} = 0.522.$$

Dividing by 4 would give 0.653. It would reward the system for having missed a relevant document, and it would make AP depend on how deep the ranking was cut. The wrong denominator is easy to write even in print. The overview of TREC-2 describes the measure in words as averaging the precisions "over the total number of retrieved relevant documents for that topic" (Harman, 1994, §4.2), although it also calls the measure the area under the non-interpolated curve, which only division by every relevant document gives. trec_eval's current code and NIST's 2007 description divide by every relevant document and count one not retrieved as zero (`m_map.c`; National Institute of Standards and Technology, 2007, §2.1). Reading the overview's sentence as a different denominator is the site's reading; the overview does not discuss it, and the sources do not say what TREC-2's scoring code computed.

### AP as an area

Average precision of one query is an area under its precision-recall curve. Each relevant document advances recall by exactly $1/R$, and its contribution to AP is its precision times $1/R$: the area of a rectangle of width $1/R$ (the recall step) and height $P@k_j$ (the precision at the step). So AP is the total area of these rectangles. Equivalently, it is the area under the precision-recall curve when precision between recall steps is held at its value at the relevant document that ends the step.

{{figure: ap-as-area.svg | Average precision of the worked ranking drawn as area. Each relevant document contributes a rectangle 0.2 wide (one fifth of the recall axis) and as tall as the precision at its rank: 0.200, 0.133, 0.100 and 0.089. Notice the empty last fifth of the recall axis, where the never-retrieved fifth relevant document would have stood. The rectangles total 0.522. Open circles are the raw points of the precision-recall curve, including the nonrelevant ranks, which add no area.}}

Manning, Raghavan and Schütze (2008, §8.4) say that average precision "approximates the area under the uninterpolated precision-recall curve". The raw curve is a set of points, and its area depends on how they are joined; with the step rule of the figure, the agreement is exact. The picture explains three properties of AP.

- **A missed relevant document is an empty strip** on the recall axis, so it costs AP $1/R$ times whatever precision it would have had.
- **A nonrelevant document never adds area**, but it lowers the height of every rectangle to its right.
- **AP is not the interpolated area.** The rectangles are uninterpolated, so AP differs from the area under the interpolated curve. The [[ranked-retrieval-evaluation|11-point average]] of the same ranking is 0.566, higher than 0.522, because interpolation raises each point to the best precision further along.

## From eleven interpolated points to one average

Average precision gradually took over from an older single number in the TREC evaluations: it was a TREC measure by TREC-2, while the older number was still used through the eighth TREC ad hoc evaluation. The sources record when it appeared and who developed it, but not why TREC came to prefer it. The traditional summary of a ranking was the 11-point interpolated average precision: interpolated precision read at recall 0.0, 0.1, ..., 1.0 and averaged. Manning, Raghavan and Schütze (2008, §8.4) note that it was used "for instance in the first 8 TREC Ad Hoc evaluations". Its fixed recall levels sample the curve rather than follow it, and its interpolation credits each recall level with the best precision reached later. On the worked ranking, the 11-point average is 0.566 where AP is 0.522.

The non-interpolated average was already one of TREC's measures by its second year. The trec_eval documentation of `map`, in a source file dated 2008, records its history in one line: "Developed by Chris Buckley after TREC 1" (trec_eval source, `m_map.c`). The overview of TREC-2 lists two single-value measures (Harman, 1994, §4.2). The first is the non-interpolated average precision, which "corresponds to the area under an ideal (non-interpolated) recall/precision curve". The second is precision after 100 documents, useful as "a clearly comprehended retrieval point", and the more so because only the top 100 documents retrieved for each topic were judged. The name was not Buckley's choice. In the same documentation he calls it "unfortunately inaccurate": trec_eval computes `map` for each topic, and one topic's value should not be called both a mean and an average. He kept the name, which was "dictated by common usage and the need to distiguish [sic] map from Precision averaged over topics", after giving up his attempts to call it something else (`m_map.c`).

Later work measured how reliably MAP ranks systems. Buckley and Voorhees (2000) proposed a new way of examining the accuracy of evaluation measures, and they report that precision at 30 documents has about twice the average error rate of average precision. Manning, Raghavan and Schütze (2008, §8.4) state that "MAP has been shown to have especially good discrimination and stability". Their notes to the chapter point to Buckley and Voorhees (2000) for the error rates of precision at $k$, MAP and R-precision (§8.8). trec_eval calls `map` "the main single-valued number used to compare the entire rankings of two or more retrieval methods" (`m_map.c`).

## Averaging over queries

Mean average precision is the mean of AP over a set of queries $Q$:

$$\text{MAP} = \frac{1}{\lvert Q \rvert} \sum_{q \in Q} \text{AP}(q).$$

A second query has 3 relevant documents, retrieved at ranks 2, 5, and 8. Its AP is $(1/2 + 2/5 + 3/8)/3 = (0.500 + 0.400 + 0.375)/3 = 0.425$. The MAP of the worked ranking and this query is $(0.522 + 0.425)/2 = 0.474$.

Each query counts equally in MAP, however many relevant documents it has. This is a **macro-average**, as defined in [[precision-and-recall|Precision, Recall, and the F Measure]], and Manning, Raghavan and Schütze (2008, §8.4) describe its effect as "weighting each information need equally in the final reported number". A query with 200 relevant documents does not dominate one with 2.

### MAP on a real collection

The average precision of one system varies widely from query to query, and on Cranfield the spread is far larger than the difference between systems. The BM25 run of [[comparing-ranking-models|Comparing Ranking Models]] ($k_1 = 1.2$, $b = 0.75$, the top 1,000 documents of each query) has a MAP of 0.307 over Cranfield's 225 queries, and the individual APs span the whole range from 0 to 1.

{{figure: cranfield-ap-by-query.svg | Average precision of BM25 on each of Cranfield's 225 queries, sorted from best to worst. Three queries score 1 and four score 0. Notice the long tail of queries below 0.1, and that the mean (MAP, 0.307) lies above the median (0.250), pulled up by the queries with high AP.}}

The table gives the distribution of BM25's per-query APs, as `cranfield_measures.py` computes them.

| Statistic of per-query AP (BM25, Cranfield) | Value |
|---|---|
| Mean (MAP) | 0.307 |
| Median | 0.250 |
| Lower and upper quartiles | 0.111 and 0.483 |
| Queries with AP = 1 | 3 |
| Queries with AP = 0 | 4 |
| Queries with AP below 0.1 | 53 |
| Share of the total AP from the best quarter of queries | 0.527 |

The best quarter of the queries contributes more than half of the sum that MAP averages. A change to the system that helps those queries a little can therefore move MAP as much as one that rescues many hard queries; the geometric mean, in its own section below, changes that weighting.

The spread also matters for comparing systems. BM25 and TF-IDF differ in MAP by 0.012 on Cranfield, while the middle half of BM25's per-query APs alone spans 0.37. On this collection, differences between systems are small next to differences between queries. Manning, Raghavan and Schütze (2008, §8.4) describe the same pattern in general terms: there is "normally more agreement in MAP for an individual information need across systems than for MAP scores for different information needs for the same system". They conclude that a set of test queries "must be large and diverse enough to be representative". A comparison of two systems therefore needs [[significance-testing|significance tests]] over the per-query values, not a look at the two means. [[comparing-ranking-models|Comparing Ranking Models]] finds that BM25's lead of 0.012 over TF-IDF is not significant on these queries (paired randomization test, $p = 0.075$).

The number of relevant documents does not explain the spread. Cranfield queries have between 1 and 39 relevant documents (median 6), and the correlation between that count and BM25's AP is −0.10 (Pearson's $r$). Some queries are hard for reasons the count does not capture. [[query-performance-prediction|Query Performance Prediction]] tries to estimate each query's AP without any judgments, and scores its predictors by their correlation with BM25's per-query AP on these 225 queries.

## What AP rewards

Average precision is **top-heavy**: within one query, a relevant document contributes more when it is ranked earlier, and moving a relevant document up one place changes the score more near the top of the ranking than near the bottom.

**Example (the same move, near the top and near the bottom).** In the worked ranking (ten results, relevant at ranks 1, 3, 6 and 9, a fifth relevant document never retrieved), swapping ranks 2 and 3 changes AP more than seven times as much as swapping ranks 9 and 10. The first swap moves the second relevant document up one place, and the second moves the fourth relevant document down one place:

| Change to the ranking | AP |
|---|---|
| Original | 0.522 |
| Swap ranks 2 and 3, moving the 2nd relevant document from 3 to 2 | 0.589 |
| Swap ranks 9 and 10, moving the 4th relevant document from 9 to 10 | 0.513 |

A one-position move changes AP by 0.067 near the top of this ranking, and by only 0.009 near the bottom.

**Why it happens.** A one-place move of a relevant document past a nonrelevant one changes only that document's own precision, so the change in AP is the change in a single fraction, and that change shrinks with the square of the rank.

**The formal version.** Suppose the $j$-th relevant document moves from rank $k$ to rank $k - 1$, swapping places with a nonrelevant document. The relevant documents before it are unaffected. So are those after it, since the number of documents and the number of relevant documents above each of them do not change. Only the moved document's own precision changes, from $j/k$ to $j/(k-1)$. So

$$\Delta\text{AP} = \frac{1}{R}\left(\frac{j}{k - 1} - \frac{j}{k}\right) = \frac{j}{R\,k\,(k - 1)}.$$

The other one-place moves follow from the same accounting, and together they cover every swap of two adjacent ranks.

**A relevant document moves down past a nonrelevant one**, from rank $k$ to rank $k + 1$. Again only its own precision changes, from $j/k$ to $j/(k+1)$, so

$$\Delta\text{AP} = \frac{1}{R}\left(\frac{j}{k + 1} - \frac{j}{k}\right) = -\frac{j}{R\,k\,(k + 1)}.$$

This is the previous formula read backward: moving up from $k + 1$ to $k$ gains $j/(R(k+1)k)$. In the worked ranking, the swap of ranks 9 and 10 has $j = 4$, $k = 9$: a loss of $4/(5 \times 9 \times 10) = 0.009$, from 0.522 to 0.513.

**Two relevant documents, or two nonrelevant ones, trade places.** AP does not change. The sequence of judgments by rank is the same before and after the swap, and AP depends only on that sequence, not on which document stands where.

The script checks these three cases on every pattern of relevant and nonrelevant documents over eight ranks, with one further relevant document left unretrieved. Any reordering of a ranking is a sequence of adjacent swaps, so the change in AP from any reordering is a sum of such terms.

For a given $j$ the gain falls off as $1/k^2$. Across a ranking, where $j/k$ is roughly the precision at that depth, it is about $P@k/(Rk)$: smaller deeper down, both because $k$ is larger and because precision has usually fallen. The table moves each relevant document of the worked ranking up one place in turn.

| Move | $j$ | $k$ | $\Delta$AP $= j/(5k(k-1))$ | New AP |
|---|---|---|---|---|
| 2nd relevant, rank 3 to 2 | 2 | 3 | 0.067 | 0.589 |
| 3rd relevant, rank 6 to 5 | 3 | 6 | 0.020 | 0.542 |
| 4th relevant, rank 9 to 8 | 4 | 9 | 0.011 | 0.533 |

**Deep documents count for little.** The same accounting explains why a deep evaluation cutoff changes AP little. Suppose the fifth relevant document of the worked ranking had been retrieved after all. At rank 11 it would add $(5/11)/5$, and AP would be 0.613. At rank 20 AP would be 0.572; at rank 100, 0.532; at rank 1,000, 0.523. A relevant document found very deep is worth almost nothing. In NIST's 2007 description of the TREC measures, a run usually submits 1,000 documents for each topic, fewer when fewer are retrieved (National Institute of Standards and Technology, 2007, §2.1), and a relevant document beyond the submitted list counts as not retrieved. On the worked ranking, the missing document found at rank 1,000 would raise AP by only 0.001, from 0.522 to 0.523, so a cutoff at that depth costs this ranking almost nothing.

## What average precision assumes

Average precision leans on three assumptions, about the judgments, about relevance and about the user, and each can fail.

**Complete judgments.** AP depends on $R$, the number of relevant documents, and on knowing which retrieved documents are relevant. With incomplete judgments, unjudged relevant documents are counted as nonrelevant and lower the score. In the worked ranking (ten results, relevant at ranks 1, 3, 6 and 9, a fifth relevant document never retrieved), suppose the document at rank 2 had never been judged but was in fact relevant. The true AP would be computed with $R = 6$ and relevant documents at ranks 1, 2, 3, 6 and 9: $(1 + 1 + 1 + 4/6 + 5/9)/6 = 0.704$, against the 0.522 reported. NIST's description of the TREC measures reports that bpref and MAP are very highly correlated when judgments are complete (National Institute of Standards and Technology, 2007, §3.1). With incomplete judgments, it reports, rankings of systems by MAP no longer correlate highly with the original ranking, while rankings by bpref still do. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] defines bpref and the other measures designed for incomplete judgments.

**Binary relevance.** A highly relevant document and a marginally relevant one count the same, although, as the `jaguar habitat loss` documents of [[relevance|Relevance]] show, some relevant documents serve a need far better than others. Robertson (2008, §1) lists binary relevance among AP's assumptions, with the assumption that each document's relevance is independent of the others the user has seen. [[ndcg|Discounted Cumulative Gain and nDCG]] uses graded judgments.

**A user model, found late.** Precision at 10 has an obvious meaning, and AP has none that a user experiences directly. In 2008 Robertson could still write that AP "is usually regarded as being a system-oriented measure, not based on a user model" (§1). Moffat, Webber and Zobel (2007) argued that no plausible search model corresponds to MAP, "because no user knows in advance the number of relevant answers" (cited from Robertson, 2008, §3). Robertson (2008, §2.1) gave one. Suppose each user stops at some relevant document, and the stopping point is equally likely to be any of the $R$ relevant documents, with precision zero at one never retrieved. The expected precision at the stopping point is then exactly AP. Robertson reads the stopping probabilities as a population of users with different recall requirements (§2.1), and argues that no user needs to know $R$ for the model to hold (§3). He calls the model "very simple and naïve" (§2.1), since users are probably much more likely to stop after a few relevant documents than after many. A model in which every user stops at the first relevant document gives reciprocal rank instead.

The interpretation can be checked on the worked ranking. Pick one of the five relevant documents at random, each with probability 1/5, and record the precision at its rank, or 0 if it was not retrieved. The five possible outcomes are 1.000, 0.667, 0.500, 0.444 and 0. Their expected value is $2.611/5 = 0.522$, which is AP. The arithmetic is the definition of AP rewritten as an expectation; the interpretation lies in reading the random choice as a model of where users stop. [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] sets this model beside the models of rank-biased precision and expected reciprocal rank.

Rank-biased precision, which that article derives and credits to Moffat and Zobel, starts from a user model instead of finding one afterward. It assumes a user who goes on past each result with a fixed probability $p$, whatever that result was (Robertson, 2008, §2.2, contrasts the two models). Its formula needs no count of the relevant documents, its parameter states how patient the user is assumed to be, and on the worked ranking it gives 0.427 at $p = 0.8$. The demo in [[ranked-retrieval-evaluation|Evaluating Ranked Results]] computes AP alongside the other measures for any ranking, and shows the top-heaviness directly: moving a relevant document up one rank near the top changes AP far more than the same move near the bottom.

## The geometric mean for poorly served queries

The arithmetic mean in MAP lets large gains on queries that already go well hide failures on hard ones. TREC's Robust track was started in 2003 to investigate methods for improving the consistency of retrieval. Its first year found, in Voorhees's summary, that optimizing average effectiveness by the standard measures "further improves the effectiveness of the already-effective topics, sometimes at the expense of the poor performers" (Voorhees, 2005, p. 1). Two measures devised that year to emphasize the poor topics did so, but were unstable with 50 topics. In 2004 the track introduced the **geometric mean average precision** (GMAP), the geometric mean of the per-query AP values. Voorhees (2005, §4.2) states the problem it addresses with a case: if one topic's AP doubles from 0.02 to 0.04 while another's falls 5% from 0.4 to 0.38, MAP does not change.

**Example (a small lead in MAP, a large one in GMAP).** System B is slightly worse than System A on three queries and much better on the fourth, where A nearly fails. MAP prefers B by 0.030, and GMAP prefers B by 0.135:

| | Query 1 | Query 2 | Query 3 | Query 4 | MAP | GMAP |
|---|---|---|---|---|---|---|
| System A | 0.40 | 0.40 | 0.40 | 0.02 | 0.305 | 0.189 |
| System B | 0.38 | 0.38 | 0.38 | 0.20 | 0.335 | 0.324 |

The geometric mean is the exponential of the mean logarithm:

$$\text{GMAP} = \exp\left(\frac{1}{\lvert Q \rvert} \sum_{q \in Q} \log \text{AP}(q)\right).$$

This form shows why it rewards gains on hard queries. On the log scale, raising AP from 0.02 to 0.20 is the same improvement as raising it from 0.1 to 1: a tenfold increase. Raising it from 0.40 to 0.42 is a small one wherever it happens. Voorhees (2005, §4.2) puts it as emphasizing scores close to 0 "while minimizing differences between larger scores". She finds that GMAP "is also a stable measure" (§4.2), though it paid for its emphasis in some stability. On the 2004 runs its error rate was larger than that of MAP and of precision at 10 for topic sets of equal size, but much smaller than that of the two 2003 measures (§4.2, Tables 5 and 8). Voorhees credits Steve Robertson and Chris Buckley with the measure's development (Acknowledgements), and Robertson (2006) discusses its status and how it should be understood.

An AP of zero makes the logarithm undefined and the geometric mean zero, so each AP is kept away from zero before taking the logarithm, and the conventions differ. The 2004 overview added 0.00001 to every score before taking the log and subtracted it after exponentiating (Voorhees, 2005, §4.2). trec_eval's `gm_map` instead replaces each AP by the larger of it and 0.00001 (`m_gm_map.c`; National Institute of Standards and Technology, 2007, §3.2). The choice of floor changes the value of GMAP whenever a query scores zero, so a reported GMAP should name it.

On Cranfield, with trec_eval's floor, GMAP is between 50 and 57 percent of MAP for each of the three models:

| Model | MAP | GMAP |
|---|---|---|
| BIM | 0.220 | 0.110 |
| TF-IDF | 0.294 | 0.166 |
| BM25 | 0.307 | 0.171 |

The 53 queries on which BM25's AP is below 0.1 weigh heavily on the log scale. BM25 leads TF-IDF by 4.2 percent in MAP and by 3.1 percent in GMAP (computed before rounding), so on this collection its lead is slightly smaller when the poorly served queries count for more.

## Terms used on this page

- **Average precision (AP):** for one query with $R$ relevant documents, the sum of the precisions at the ranks of the retrieved relevant documents, divided by $R$.
- **Mean average precision (MAP):** the arithmetic mean of AP over a set of queries.
- **Geometric mean average precision (GMAP):** the geometric mean of AP over a set of queries, with each AP kept above a small floor.
- **Macro-average:** an average in which each query counts once, whatever its number of relevant documents.
- **R-precision:** the precision of the top $R$ results, where $R$ is the number of relevant documents.
- **Top-heavy:** of a measure, giving a change near the top of a ranking more weight than the same change further down.

## Worked problems

Problems 1 and 2 are adapted from Manning, Raghavan and Schütze (2008), Exercise 8.8 and parts e to h of Exercise 8.9, with new rankings; the solutions are the site's own. Problems 3 and 4 are posed on the worked ranking and the second query. The numbers of all four problems are recomputed in `tools/experiments/eval_measures/worked_examples.py`.

**Problem 1 (two systems, one information need; adapted from Manning, Raghavan and Schütze (2008), Exercise 8.8).** An information need has 5 relevant documents in the collection. Two systems return these top twelve results, the top of the ranking on the left:

```text
System 1:  R R N N N N N N N R R R
System 2:  N N R R R R R N N N N N
```

(a) Find the average precision of each system, and say which is higher. (b) Say whether the result makes sense, and what it shows about a good score. (c) Find the R-precision of each system, and say whether it ranks the systems the same way.

*Solution.* (a) System 1 scores 0.616 and System 2 scores 0.563, so System 1 is higher. System 1 has its relevant documents at ranks 1, 2, 10, 11 and 12, with precisions $1/1$, $2/2$, $3/10$, $4/11$ and $5/12$:

$$\text{AP}_1 = \frac{1 + 1 + 0.3000 + 0.3636 + 0.4167}{5} = \frac{3.0803}{5} = 0.616.$$

System 2 has them at ranks 3 to 7, with precisions $1/3$, $2/4$, $3/5$, $4/6$ and $5/7$:

$$\text{AP}_2 = \frac{0.3333 + 0.5000 + 0.6000 + 0.6667 + 0.7143}{5} = \frac{2.8143}{5} = 0.563.$$

Both systems retrieve all five relevant documents in their twelve results, so both sums have five nonzero terms, and both have the same precision at 12, $5/12$. With one information need, MAP is the same as AP.

(b) It makes sense once the top-heaviness is taken into account. System 2 has all five relevant documents by rank 7, while System 1 needs twelve ranks, so System 2 is better for a user who wants everything quickly. But System 1 has relevant documents at ranks 1 and 2, and those two alone contribute $(1 + 1)/5 = 0.400$, more than two thirds of System 2's whole score. Its three late documents add only $(0.3000 + 0.3636 + 0.4167)/5 = 0.216$. A good AP comes mainly from placing some relevant documents at the very top; where the last ones fall matters much less.

(c) With $R = 5$, R-precision is the precision of the top five. System 1 has R R N N N, so $2/5 = 0.4$. System 2 has N N R R R, so $3/5 = 0.6$. R-precision prefers System 2, the opposite of AP. Manning, Raghavan and Schütze (2008, §8.4) note that R-precision "turns out to be highly correlated with MAP empirically"; a correlation across many rankings leaves room for single pairs, such as this one, on which the two disagree. R-precision reads one point of the curve, at rank 5, where System 2 has three relevant documents and System 1 two; AP reads every relevant document and weights the early ones most.

**Problem 2 (how wrong a truncated AP can be; adapted from Manning, Raghavan and Schütze (2008), Exercise 8.9, parts e to h).** A ranked list of 15 documents from a collection of 5,000 has relevant documents at ranks 1, 3, 4, 8 and 15, and the collection holds 7 relevant documents. (a) Taking the 15 documents as the system's complete result, find the average precision. Now suppose the system in fact ranked all 5,000 documents and these are its first 15. Find (b) the largest and (c) the smallest average precision it could have. (d) If only the top 15 are judged and the value in (a) is reported, find how large the error can be.

*Solution.* (a) $\text{AP} = 0.4643$. The five retrieved relevant documents have precisions $1/1$, $2/3$, $3/4$, $4/8$ and $5/15$, and the two that were not retrieved count zero:

$$\text{AP} = \frac{1 + 0.6667 + 0.7500 + 0.5000 + 0.3333}{7} = \frac{3.2500}{7} = 0.4643.$$

(b) The largest value is 0.5767. The first five terms are fixed. The two remaining relevant documents contribute most when they come as early as possible, at ranks 16 and 17, with precisions $6/16 = 0.3750$ and $7/17 = 0.4118$:

$$\text{AP}_{\max} = \frac{3.2500 + 0.3750 + 0.4118}{7} = \frac{4.0368}{7} = 0.5767.$$

(c) The smallest value is 0.4647. The two documents contribute least at the last two ranks, 4,999 and 5,000, with precisions $6/4{,}999 = 0.0012$ and $7/5{,}000 = 0.0014$:

$$\text{AP}_{\min} = \frac{3.2500 + 0.0026}{7} = 0.4647.$$

That each relevant document contributes more the earlier it stands follows from the one-place formula of the section on what AP rewards: every move up past a nonrelevant document raises AP.

(d) The reported 0.4643 can be too low by as much as $0.5767 - 0.4643 = 0.1124$, and by at least $0.4647 - 0.4643 = 0.0004$. It is never too high: counting the unseen relevant documents as zero gives a lower bound on the true AP. The error is one-sided and can be about a quarter of the reported value. This is the effect of a cutoff seen from the other side: documents found very deep add almost nothing, but documents immediately past the cutoff add a good deal.

**Problem 3 (a query with no relevant documents).** A third query is added to the worked ranking and the second query, and it has no relevant document in the collection. Find the MAP of the three queries under the two conventions in use.

*Solution.* MAP is 0.474 if such queries are skipped and 0.316 if they are scored zero. For a query with $R = 0$ the definition of AP divides by zero, so a convention is needed. Skipping the query averages over the two queries that have relevant documents: $(0.522 + 0.425)/2 = 0.474$. Scoring it zero, as the code in [[implementing-evaluation-measures|Implementing Evaluation Measures]] does, gives $(0.522 + 0.425 + 0)/3 = 0.316$. Neither is wrong, and the two differ by a third of the value, so a reported MAP should say which was used.

**Problem 4 (the two means on the worked queries).** Find the geometric mean of the average precisions of the worked ranking and the second query, compare it with their MAP, and explain the direction of the difference.

*Solution.* The geometric mean is 0.471, slightly below the MAP of 0.474. With two values the geometric mean is the square root of the product: $\sqrt{0.522 \times 0.425} = \sqrt{0.2219} = 0.471$. It is below the arithmetic mean $(0.522 + 0.425)/2 = 0.474$, as [[precision-and-recall|the ordering of the means]] requires whenever the values differ. The gap is small here because the two values are close. In the four-query example of the section on the geometric mean, where one value is 0.02, the gap for System A is 0.305 against 0.189.

## Each average decides whom the measure serves

Average precision is an average twice over, and each average is a choice. Within a query it averages precision over the relevant documents, so a missed document counts zero and a document found very deep counts almost nothing. In the worked ranking, finding the missing document at rank 1,000 raises AP from 0.522 to 0.523, while moving the second relevant document from rank 3 to 2 raises it to 0.589. Robertson's model reads that average as a population of users whose stopping points are spread evenly over the relevant documents. Across queries, MAP takes the arithmetic mean, so on Cranfield the best quarter of BM25's queries supplies more than half of the total. The geometric mean of the Robust track gives more weight to the queries below 0.1, and BM25's lead over TF-IDF shrinks from 4.2 to 3.1 percent. Even a query without relevant documents changes MAP from 0.474 to 0.316, depending on whether the average includes it. A MAP is therefore not a property of a system alone, but of a system, a set of queries and the conventions of the average.

Several pages take the subject further. [[ndcg|Discounted Cumulative Gain and nDCG]] replaces binary relevance with graded judgments and a discount by rank. [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] derives rank-biased precision and expected reciprocal rank from explicit user models and compares them with Robertson's model of AP. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] shows how pooled judgments are made and which measures tolerate incomplete ones. [[significance-testing|Comparing Systems with Significance Tests]] tests differences in MAP over per-query values, and [[implementing-evaluation-measures|Implementing Evaluation Measures]] implements AP and MAP and lists where tools disagree.

## References

- Buckley, C., and Voorhees, E. M. (2000). Evaluating evaluation measure stability. In *Proceedings of SIGIR 2000*, 33–40. Abstract only.
- Harman, D. (1994). Overview of the Second Text REtrieval Conference (TREC-2). In D. K. Harman (Ed.), *The Second Text REtrieval Conference (TREC-2)*, NIST Special Publication 500-215. National Institute of Standards and Technology. Text version at https://www-nlpir.nist.gov/projects/irlib/pubs/sp500215/sp500215_text/01_007.txt (§4.2, pp. 7–8).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §8.4, §8.8, and Exercises 8.8 and 8.9. Cambridge University Press. Online edition (2009); quotations and exercise numbers follow it.
- Moffat, A., Webber, W., and Zobel, J. (2007). Strategic system comparisons via targeted relevance judgments. In *Proceedings of SIGIR 2007*, 375–382. Cited from Robertson (2008).
- National Institute of Standards and Technology. (2007). Common evaluation measures. Appendix to *Proceedings of the Sixteenth Text REtrieval Conference (TREC 2007)*. https://trec.nist.gov/pubs/trec16/appendices/measures.pdf
- National Institute of Standards and Technology. trec_eval, source files `m_map.c` and `m_gm_map.c`. https://github.com/usnistgov/trec_eval. Accessed 20 December 2026.
- Robertson, S. (2006). On GMAP: And other transformations. In *Proceedings of CIKM 2006*, 78–83. Abstract only.
- Robertson, S. (2008). A new interpretation of average precision. In *Proceedings of SIGIR 2008*, 689–690.
- Voorhees, E. M. (2005). Overview of the TREC 2004 robust retrieval track. In *Proceedings of the Thirteenth Text REtrieval Conference (TREC 2004)*, NIST Special Publication 500-261. https://trec.nist.gov/pubs/trec13/papers/ROBUST.OVERVIEW.pdf
