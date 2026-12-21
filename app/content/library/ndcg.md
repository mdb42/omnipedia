---
title: Discounted Cumulative Gain and nDCG
summary: A ranked measure for graded relevance. What binary measures miss on two rankings of six graded documents; how Järvelin and Kekäläinen built cumulated gain, its discount and its ideal-normalized form, and how the exponential gain arrived with web ranking; gain, discount and the ideal ranking defined, with the proof that the sorted order is best; a worked ranking traced at every cutoff with both gains; why the logarithm's base cancels and the original form's does not; how the gain and grades reverse comparisons, and what grades change on Cranfield; which formula trec_eval, BEIR, scikit-learn, LightGBM and XGBoost compute; related measures; three worked problems.
tags: information retrieval, evaluation, nDCG, graded relevance
parent: retrieval-evaluation
---

nDCG@$k$ sums a gain for each of the top $k$ documents, larger for higher grades and divided by the base-2 logarithm of its rank plus one, and divides by the same sum for the ideal ordering of judged documents. Grades 3, 2, 3, 0, 1, 2 score 0.961 with the grade as gain and 0.949 with gain $2^{\mathit{rel}} - 1$. The logarithm's base cancels; the gain does not, disagreeing on 6.2 percent of the pairs of orderings of those six documents. Checked in December 2026, trec_eval and BEIR use the grade; the Yahoo! challenge, LightGBM's lambdarank and XGBoost's default use the exponential gain. Limits: nDCG@$k$ can fall as $k$ grows; an ideal built from retrieved documents inflates it; on Cranfield, grades lowered BM25's nDCG@10 (0.368 against 0.385 binary) without reordering three models.

A search for `jaguar habitat` can return a survey of jaguar populations by range country, a general article about big cats that mentions jaguars in passing, and a page about the car. The survey is more useful than the article, and both are more useful than the car page. Judged as relevant or not, the survey and the article become the same thing. Take six documents for one query, graded 3 for highly relevant down to 0 for not relevant: one of grade 3, three of grade 1 and two of grade 0. Ranking U shows the three marginal documents first and the highly relevant one fourth. Ranking V shows the highly relevant document first, a nonrelevant one second, then the three marginal ones. Counting every grade above 0 as relevant, average precision gives U a perfect 1.000 and V 0.804, although a reader who wants the one good answer is better served by V. A measure for graded relevance has to see that difference, and discounted cumulative gain was built to.

**Discounted cumulative gain** (DCG) gives each document a gain that depends on its grade, discounts it by how far down the ranking the document stands, and sums the discounted gains. Its normalized form, **nDCG**, divides by the DCG of the best possible ordering, so that queries with many highly relevant documents and queries with few are scored on the same scale from 0 to 1. Järvelin and Kekäläinen introduced cumulated gain and its discounted form in 2000 and the normalized form in 2002. Manning, Raghavan and Schütze (2008, §8.4) note its "increasing adoption, especially when employed with machine learning approaches to ranking", and the BEIR benchmark scores every dataset by nDCG@10, as [[evaluating-embedding-models|Evaluating Embedding Models]] describes.

This page assumes [[ranked-retrieval-evaluation|Evaluating Ranked Results]], which builds the measures that read a ranking from the top, and [[mean-average-precision|Mean Average Precision]]; [[relevance|Relevance]] describes graded judgments and what they simplify. It is the home of cumulative gain, DCG and nDCG, of the gain and discount conventions, and of the ideal ranking. [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] is the home of rank-biased precision and expected reciprocal rank. The page follows Manning, Raghavan and Schütze (2008, §8.4, Eq. 8.9) and the original papers of Järvelin and Kekäläinen (2000, 2002). Its numbers are computed by `tools/experiments/eval_measures/worked_examples.py` and `cranfield_measures.py` in the site's repository and rounded to three decimals.

## Graded judgments and what a binary measure cannot see

Graded test collections judge each document on a small ordinal scale. Järvelin and Kekäläinen's own collection of newspaper articles used four levels (2000, §3.2, p. 43), which this page uses for its examples:

| Grade | Meaning in Järvelin and Kekäläinen (2000) |
|---|---|
| 3 | Highly relevant: "the topic is the main theme of the article" |
| 2 | Fairly relevant: "the topic of request is discussed briefly" |
| 1 | Marginally relevant: "the topic of the request is mentioned, but only in passing" |
| 0 | Irrelevant: "the document is not about the subject of the request" |

For the jaguar query, the survey would be a 3, the big-cats article a 1, and the car page a 0. Web search evaluations have used five levels: the dataset of the Yahoo! Learning to Rank Challenge grades each document from 4 (*perfect*) through *excellent*, *good* and *fair* to 0 (*bad*), and its guidelines reserve *perfect* for the destination page of a navigational query (Chapelle and Chang, 2011, §4.1, p. 5). Cranfield runs the other way, from 1 for a complete answer to 4 for a reference of minimum interest, as [[test-collections|Test Collections and the Cranfield Paradigm]] describes, so its grades must be turned around before they can serve as gains.

A binary measure cannot use any of these distinctions. On the rankings U and V described under "Graded against binary relevance" below, one highly relevant, three marginal and two nonrelevant documents, average precision gives a perfect score to the ranking that leaves the highly relevant document at rank 4. A measure that prefers the other ranking has to know the grades and has to care where each grade stands.

## From cumulated gain to the common formula

Discounted cumulative gain was built to reward the retrieval of highly relevant documents, which binary judgments do not separate from marginal ones. Järvelin and Kekäläinen (2002, p. 423) point to the threshold of the TREC collections of the time, where a document "needs to have at least one sentence pertaining to the request to count as relevant", so that a system finding excellent documents and one finding marginal ones could score alike.

Their 2000 paper proposed two methods. The first kept precision and recall and drew a separate precision-recall curve for each relevance level, with its own set of relevant documents (2000, §2.1, p. 42). The second was new: replace each document in a ranked list by its grade and add the grades from the top down, giving the **cumulated gain** at every rank (2000, §2.2, p. 42). They used the grades 0 to 3 directly as gains and noted the objection themselves, asking "whether a highly relevant document is (only) three times as valuable as a marginally relevant document"; they also reran their comparison with the marginal grade, and then the two lower grades, given no value (2000, §3.4, p. 44).

To make late documents count for less, they wanted a discount that reduces a document's value with rank "but not too steeply (e.g., as division by rank) to allow for user persistence", and chose to divide by the logarithm of the rank, so that with base 2 a document at rank 1024 keeps one tenth of its value (2000, §2.2, p. 42). As printed in 2000, the definition leaves rank 1 alone and divides every later rank $i$ by $\log_b i$. With a base above 2, the ranks between 2 and the base are then divided by a logarithm below 1, that is, multiplied. The 2002 article changes the definition: ranks below the base are left undiscounted, because discounting them "would give them a boost" (2002, §2.2, p. 425). The authors give a second reason later in the article: were the discount $\log_b i$ applied from rank 2 on, they argue, the choice of base would not change which method scores higher, since a change of base multiplies each $\log_b i$ by the same constant, so the base can model patience only if it also decides where discounting begins (2002, §4, pp. 439–440). On this site's check the argument holds only approximately. In that form rank 1 is not divided, so a change of base rescales every weight but rank 1's, and the order of two rankings can change: against the ideal 2, 1, 1, grades 2, 0, 0 score 0.551 and grades 0, 1, 1 score 0.449 with base 2, but 0.270 and 0.730 with base 10. The constant cancels exactly only when rank 1 is divided too, as in the common form below.

The 2002 article adds the normalization. The gain vector of a method is divided, rank by rank, by that of an ideal ranking built from all the documents judged for the topic, sorted by grade (2002, §§2.2–2.3, pp. 426–427). The authors set this apart from the sliding ratio, an older measure that normalizes by the ideal ordering of the retrieved list itself and so depends heavily on how long that list is (2002, §2.4, p. 428). Their case study scored five TREC-7 runs on 20 topics with three sets of gains for the four grades, 0-1-1-1, 0-0-0-1 and 0-1-10-100, and found that the weighting changed which runs looked best (2002, §§3.3 and 4, pp. 431–432 and 439). They call the choice of gain values "inherently quite arbitrary" and recommend testing several, from flat to steep (2002, §4, pp. 438–439). The number they tested for significance was not today's nDCG@$k$ averaged over queries: they averaged each topic's normalized vector over ranks 1 to 200, averaged that over topics, and compared runs with the Friedman test (2002, §§2.3 and 3.6, pp. 427 and 435–438).

Two features of the textbook's formula, the exponential gain and the discount by the logarithm of the rank plus one, appear in neither article. Burges and colleagues (2005, §6.1, Eq. 16), training the neural ranker [[ranknet|RankNet]] on web search results rated from 1 (poor match) to 5 (excellent match), scored rankings by nDCG at rank 15 with gain $2^{r} - 1$ and discount $1/\log(1 + j)$, citing Järvelin and Kekäläinen (2000) for the measure; the section states the formula without discussing the choice of gain. Chapelle and Chang (2011, §5.1.1, p. 11) record what followed: "Following (Burges et al., 2005), it became usual to assign exponentially high weight to highly relevant documents." The Yahoo! challenge used that gain with the discount $1/\log_2(1 + i)$ at rank 10, though it ranked the winners by expected reciprocal rank and reported nDCG for information. Manning, Raghavan and Schütze (2008, §8.4, Eq. 8.9) define nDCG with the same gain and discount. trec_eval, the program used to score TREC runs (Manning, Raghavan and Schütze, 2008, §8.8), describes its `ndcg` as "a traditional nDCG measure according to Jarvelin and Kekalainen", yet divides by $\log_2(i + 1)$ like Burges and colleagues and keeps the grade as the gain. The name therefore covers several formulas. Neither Burges and colleagues nor Chapelle and Chang give a reason for the exponential gain beyond the weight it puts on the highest grades.

## Gain, cumulation and discount

DCG is built in three steps, each repairing a fault of the one before. The grades of the top $k$ results are the raw material, and the first step simply adds them.

### Cumulative gain

**Cumulative gain** at $k$ is the sum of the grades of the top $k$ results:

$$\mathrm{CG}@k = \sum_{i=1}^{k} \mathit{rel}_i,$$

where $\mathit{rel}_i$ is the grade of the document at rank $i$. It rewards retrieving highly relevant documents, and it ignores where they stand.

**Example (cumulative gain is blind to order).** A ranking with grades 3, 0, 0 in its top three and one with grades 0, 0, 3 have the same CG@3, namely 3. Cumulative gain cannot tell a system that puts the survey first from one that leaves it at rank 3.

### The discount

**Discounted cumulative gain** divides each document's gain by a discount that grows with rank:

$$\mathrm{DCG}@k = \sum_{i=1}^{k} \frac{\mathit{gain}(\mathit{rel}_i)}{\log_2(i + 1)}.$$

The weight $1/\log_2(i + 1)$ is 1 at rank 1, 0.631 at rank 2 and 0.5 at rank 3. It keeps shrinking, but slowly: a document at rank 10 still counts for 0.289 of what it would at rank 1. The $+1$ keeps rank 1 from being divided by $\log_2 1 = 0$, and it discounts every rank after the first. Järvelin and Kekäläinen's 2002 definition with base 2 instead leaves ranks 1 and 2 undiscounted and divides rank $i \ge 2$ by $\log_2 i$ (2002, §2.2, Eq. 2); with base $b$ it leaves every rank below $b$ undiscounted.

{{figure: discounts.svg | The weight given to each rank by four discount functions. Notice that the common nDCG discount 1/log2(i+1) and Järvelin and Kekäläinen's original with base 2 fall slowly, still giving rank 20 about a quarter of rank 1's weight. A patience model in which the user continues with probability 0.8 after each result falls geometrically and gives rank 20 almost nothing; 1/i, the weight reciprocal rank gives to the first relevant result, falls fastest at the top.}}

A discount states how far down a reader is expected to go. Järvelin and Kekäläinen present the logarithm's base as a model of patience, base 2 for an impatient searcher and base 10 for a persistent one (2002, §3.3, p. 432, and §4, p. 439), and reject division by the rank as so sharp that "only the first documents would really matter" (p. 439). The figure shows how differently the discounts treat the tail. The logarithmic weights still give rank 20 about a quarter of rank 1's weight. A geometric discount, as in [[user-models-for-retrieval-metrics|rank-biased precision]], treats each result as a fresh chance to stop and gives rank 20 almost nothing. [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics]] derives measures from explicit models of reading.

### The gain

Two gains are in common use:

- **Linear gain**, $\mathit{gain}(\mathit{rel}) = \mathit{rel}$, the grade itself, as in Järvelin and Kekäläinen (2000) and in trec_eval;
- **Exponential gain**, $\mathit{gain}(\mathit{rel}) = 2^{\mathit{rel}} - 1$, as in Burges and colleagues (2005) and Manning, Raghavan and Schütze (2008, Eq. 8.9), which gives grades 0, 1, 2 and 3 the gains 0, 1, 3 and 7.

Under linear gain a grade-3 document is worth three grade-1 documents; under exponential gain it is worth seven, and more than two grade-2 documents. Which is right depends on whether one excellent answer is worth more than several partial ones. That is a question about readers and their tasks, and the formula cannot settle it, which is why Järvelin and Kekäläinen asked evaluators to try several gains (2002, §4, pp. 438–439).

DCG now rewards both grade and position, but its size still depends on the query. Normalization repairs that.

## Normalizing by the ideal ranking

DCG values cannot be compared across queries, because a query with many highly relevant documents can reach a far larger DCG than a query with few. **Normalized DCG** divides by the DCG of the best possible ranking, the **ideal DCG** (IDCG). The ideal ranking sorts all the documents judged for the query by grade, best first:

$$\mathrm{nDCG}@k = \frac{\mathrm{DCG}@k}{\mathrm{IDCG}@k}.$$

nDCG lies between 0 and 1, and it equals 1 exactly when the grades of the top $k$ results match those of the ideal ranking, rank by rank.

**Ties in grade do not make the ideal ambiguous.** Several documents usually share a grade, so several orderings are sorted by grade. They all have the same sequence of grades by rank, and DCG depends only on that sequence, so they all give the same IDCG.

**The cutoff is optional.** nDCG with no cutoff sums over the whole ranking and divides by the DCG of all the judged documents in ideal order; it is nDCG@$k$ with $k$ at least the length of the ranking and the number of judged documents. trec_eval's `ndcg` works this way, and its `ndcg_cut` reports the measure at cutoffs. A cutoff is usual because it states how far down the measure looks.

**The sorted order is the best possible**, so nDCG cannot exceed 1. If a document with the larger gain stands below one with the smaller gain, exchanging them moves the larger gain to the larger weight. For gains $g > g'$ and weights $w \ge w'$ (a rank beyond the cutoff has weight 0), the change in DCG is $(gw + g'w') - (gw' + g'w) = (g - g')(w - w') \ge 0$. Any ordering can be sorted by a sequence of such exchanges, none of which lowers DCG, so the sorted order attains the maximum. [[multi-stage-ranking|Multi-Stage Ranking]] uses the same argument to bound what any re-ranker of a fixed candidate set can reach.

**The ideal comes from all the judged documents, not from the retrieved ones.** This is Järvelin and Kekäläinen's choice: the ideal vector "is based on the recall base of the search topic rather than on the result of some IR technique" (2002, §2.2, p. 426). Built from the retrieved documents alone, the ideal rewards a system that finds few relevant documents. Suppose a query's judged documents have grades 3, 3, 2, 1, 0, 0, and a system retrieves two documents, graded 1 and 0. Its nDCG@2 is $1/(3 + 3 \times 0.631) = 0.204$. With the ideal built from the two retrieved documents, 1 then 0, nDCG@2 would be 1.000. The same dependence reaches incomplete judgments: DCG@10 needs grades only for the ten results shown, but IDCG@10 needs the best-graded documents of the topic, so a highly relevant document that no one judged is missing from the denominator. Problem 2 below shows the effect of one relevant document the system missed.

**A query with nothing relevant has no defined nDCG.** If no judged document has a positive gain, IDCG is zero. trec_eval leaves the score of such a query at 0 and includes it in the mean, as does scikit-learn's `ndcg_score`; some tools skip such queries. [[implementing-evaluation-measures|Implementing Evaluation Measures]] compares the conventions, which change the mean over queries.

## A worked ranking, rank by rank

A system returns six documents with grades 3, 2, 3, 0, 1, 2, and these are all the documents judged for the query, so the ideal ranking is 3, 3, 2, 2, 1, 0. The system's discounted gains, under both gains:

| Rank $i$ | Weight $1/\log_2(i+1)$ | System grade | Linear gain, discounted | Exponential gain, discounted |
|---|---|---|---|---|
| 1 | 1.000 | 3 | 3.000 | 7.000 |
| 2 | 0.631 | 2 | 1.262 | 1.893 |
| 3 | 0.500 | 3 | 1.500 | 3.500 |
| 4 | 0.431 | 0 | 0 | 0 |
| 5 | 0.387 | 1 | 0.387 | 0.387 |
| 6 | 0.356 | 2 | 0.712 | 1.069 |
| | | **DCG@6** | **6.861** | **13.848** |

The ideal ranking's DCG applies the same weights to the grades in sorted order:

| Rank $i$ | Weight | Ideal grade | Linear gain, discounted | Exponential gain, discounted |
|---|---|---|---|---|
| 1 | 1.000 | 3 | 3.000 | 7.000 |
| 2 | 0.631 | 3 | 1.893 | 4.417 |
| 3 | 0.500 | 2 | 1.000 | 1.500 |
| 4 | 0.431 | 2 | 0.861 | 1.292 |
| 5 | 0.387 | 1 | 0.387 | 0.387 |
| 6 | 0.356 | 0 | 0 | 0 |
| | | **IDCG@6** | **7.141** | **14.595** |

Dividing gives the two scores:

| Gain | nDCG@6 |
|---|---|
| Linear | 6.861 / 7.141 = 0.961 |
| Exponential | 13.848 / 14.595 = 0.949 |

The ranking is nearly ideal. Its main fault is a grade-2 document above a grade-3 one at ranks 2 and 3. The exponential gain penalizes that more, because it values the grade-3 document at 7 against 3 for the grade-2 one, where the linear gain has 3 against 2.

### nDCG at each cutoff

**Example (nDCG is not monotone in the cutoff).** DCG@$k$ can only grow as $k$ grows, but nDCG@$k$ can fall: for the worked ranking it is 1.000 at $k = 1$ and 0.871 at $k = 2$. Accumulating the rows of the two tables gives DCG and IDCG at every cutoff, and their ratio:

| Cutoff $k$ | DCG@$k$ (linear) | IDCG@$k$ (linear) | nDCG@$k$ (linear) | nDCG@$k$ (exponential) |
|---|---|---|---|---|
| 1 | 3.000 | 3.000 | 1.000 | 1.000 |
| 2 | 4.262 | 4.893 | 0.871 | 0.779 |
| 3 | 5.762 | 5.893 | 0.978 | 0.959 |
| 4 | 5.762 | 6.754 | 0.853 | 0.872 |
| 5 | 6.149 | 7.141 | 0.861 | 0.876 |
| 6 | 6.861 | 7.141 | 0.961 | 0.949 |

{{figure: dcg-by-cutoff.svg | Left: cumulative DCG of the system and of the ideal ranking at each cutoff, with linear gain; the shaded gap is what the system loses. Right: nDCG at each cutoff for both gains. Notice that nDCG is not monotone in k: it drops at rank 2, where the system has a grade-2 document and the ideal a grade-3, recovers at rank 3 when the system's second grade-3 document arrives, and drops again at rank 4, where the system has nothing relevant.}}

The ratio can fall because the ideal ranking also gains at every cutoff, and it gains the most it can. At rank 2 the system adds a grade-2 document and the ideal a grade-3 one, so the ratio drops; at rank 3 the order is reversed and it recovers. A system's nDCG@2 can therefore be worse than its nDCG@3, as here, and a value at one cutoff says little about another. At $k = 2$ the exponential gain is much harsher (0.779 against 0.871), because the ideal's second document is worth 7 under exponential gain and only 3 under linear.

The demo in [[ranked-retrieval-evaluation|Evaluating Ranked Results]] computes nDCG with either gain for any assignment of grades, and one of its presets loads this ranking.

## The base of the logarithm cancels

Papers sometimes use the natural logarithm or base 10 in the discount, and for the form $1/\log_b(i + 1)$ the choice does not change nDCG. Since $\log_b x = \ln x / \ln b$, changing the base from 2 to $b$ multiplies every weight by the same constant $\ln b / \ln 2$. DCG and IDCG are both multiplied by it, and it cancels in the ratio. The table checks this on the worked ranking, together with Järvelin and Kekäläinen's 2002 form at two bases:

| Discount | DCG@6 (linear) | IDCG@6 (linear) | nDCG@6 linear / exponential |
|---|---|---|---|
| $1/\log_2(i+1)$ | 6.861 | 7.141 | 0.961 / 0.949 |
| $1/\ln(i+1)$ | 9.899 | 10.302 | 0.961 / 0.949 |
| $1/\log_{10}(i+1)$ | 22.792 | 23.722 | 0.961 / 0.949 |
| Järvelin and Kekäläinen, $b = 2$ | 8.097 | 8.693 | 0.932 / 0.898 |
| Järvelin and Kekäläinen, $b = 10$ | 11.000 | 11.000 | 1.000 / 1.000 |

DCG itself changes with the base, so unnormalized DCG values are comparable only when they use the same base.

The 2002 form behaves differently, by design. Its discount is not a constant multiple of anything, because changing $b$ changes which ranks are undiscounted. With $b = 10$, ranks 1 to 9 are undiscounted and rank 10 is divided by $\log_{10} 10 = 1$, so the whole first page counts at face value. nDCG@6 then reduces to cumulative gain divided by ideal cumulative gain, and every ordering of the six documents scores 1. That is the authors' intent made visible: their base stands for how far a patient searcher reads before position starts to matter, and a reader who reads all six documents does not care about their order. In the common form a change of base only rescales every weight, rank 1's included, so it cancels and says nothing about patience.

## How the gain and the grades change a comparison

The base is harmless once the form is fixed. The gain and the decision to use grades at all are not, and both can reverse a comparison between two rankings.

### Linear against exponential gain

Two further rankings of the six documents of the worked example show the gains disagreeing. Their ideal ranking is still 3, 3, 2, 2, 1, 0. Each misses one of the grade-3 documents and shows a nonrelevant document in its place:

| Ranking | Top three grades | nDCG@3 linear | nDCG@3 exponential |
|---|---|---|---|
| X: 3, 0, 0, 2, 2, 1 | 3, 0, 0 | 0.509 | 0.542 |
| Y: 2, 2, 1, 3, 0, 0 | 2, 2, 1 | 0.638 | 0.418 |

Under linear gain, Y's three useful documents (2 + 2 + 1) beat X's single excellent one. Under exponential gain the excellent document is worth 7, against Y's 3 + 3 + 1 spread over lower ranks, and X wins. The two rankings also swap places at nDCG@6: 0.699 for X and 0.708 for Y under linear gain, 0.672 and 0.576 under exponential.

Such reversals are not rare. The six documents can be ordered in 180 distinguishable ways, which make 16,110 pairs of orderings, and the two gains rank 1,002 of those pairs (6.2 percent) in opposite orders at nDCG@6. The count describes these six grades only; a query with other grades would give another share.

### Graded against binary relevance

Graded judgments can also reverse the verdict of a binary measure, as the rankings U (grades 1, 1, 1, 3, 0, 0) and V (grades 3, 0, 1, 1, 1, 0) of one highly relevant, three marginal and two nonrelevant documents show. Average precision prefers U; nDCG prefers V under either gain:

**Example (binary and graded measures disagree).**

| Ranking | AP (grades above 0 relevant) | nDCG@6 linear | nDCG@6 exponential |
|---|---|---|---|
| U: 1, 1, 1, 3, 0, 0 | 1.000 | 0.750 | 0.601 |
| V: 3, 0, 1, 1, 1, 0 | 0.804 | 0.946 | 0.971 |

U puts all four relevant documents first, so average precision, which sees only relevant or not, scores it perfectly. But it makes the reader go through three marginal documents before the one that answers the need. V shows the answer first and pays for it with a nonrelevant document at rank 2, and nDCG prefers it by a wide margin. Which ranking is better depends on the reader, but only graded judgments let the question be asked.

### Grades on Cranfield

On Cranfield, grades changed the scores more than the comparison. The collection grades documents from 1 (a complete answer) to 4 (minimum interest), as [[test-collections|Test Collections and the Cranfield Paradigm]] describes. [[comparing-ranking-models|Comparing Ranking Models]] scores its runs of three models over the 225 queries with gain $5 - \text{grade}$, so a complete answer has gain 4. Recomputing nDCG@10 for the same runs with binary gains (every grade from 1 to 4 counted as 1) shows how much the grades matter there:

| Model | nDCG@10, graded | nDCG@10, binary |
|---|---|---|
| BIM | 0.268 | 0.282 |
| TF-IDF | 0.356 | 0.371 |
| BM25 | 0.368 | 0.385 |

All three scores are a little lower with grades, and the order of the models is the same under both. Query by query, graded and binary nDCG@10 give the difference between BM25 and TF-IDF opposite signs on 6 of the 225 queries. Problem 3 below traces why the graded score can be lower on one query, query 1: the ranking's relevant documents are of middle grades, while the ideal's first seven are all of the best grade the query has. The site has not measured how many of the 225 queries follow that pattern.

## Which formula a tool computes

Published nDCG values are comparable only when their formula is stated, because evaluation tools and learning-to-rank libraries default to different gains. The table gives what each computes, read from its source code or documentation on 20 December 2026 at the version named:

| Tool | Gain | Discount | Ideal ranking built from |
|---|---|---|---|
| trec_eval `ndcg` (GitHub source, and release 9.0.8) | the grade, unless gains are set on the command line | $1/\log_2(i+1)$, whole ranking | all judged documents |
| trec_eval `ndcg_cut` (same versions) | the grade in the judgments file | $1/\log_2(i+1)$, at cutoffs 5, 10, 15, 20, 30, 100, 200, 500 and 1000 by default | all judged documents |
| BEIR and MTEB evaluation code, through pytrec_eval (trec_eval 9.0.8 unless built from a local copy) | as `ndcg_cut` | as `ndcg_cut` | as `ndcg_cut` |
| scikit-learn 1.5.2 `ndcg_score` | the true score | $1/\log_2(i+1)$ by default (`log_base` in `dcg_score`) | the items passed to it |

pytrec_eval is a Python interface to trec_eval; its `setup.py` builds trec_eval 9.0.8, downloaded, unless a local copy is present. BEIR's `EvaluateRetrieval.evaluate` and MTEB's retrieval metrics request its `ndcg_cut` measure, and the MTEB retrieval tasks checked here, SciFact and ArguAna, take nDCG@10 as their main score. scikit-learn's default, unlike trec_eval's, averages over tied predicted scores, and because it builds the ideal from the items it is given, passing it only the retrieved documents builds the ideal from the retrieved documents, the case described under "Normalizing by the ideal ranking". The learning-to-rank libraries default to the exponential gain: LightGBM 4.5.0's `label_gain` for its lambdarank objective defaults to 0, 1, 3, 7, 15, ..., that is, $2^{\mathit{rel}} - 1$, and XGBoost 2.1.3's `ndcg_exp_gain` defaults to true, using $2^{\mathit{rel}} - 1$ and limiting grades to at most 31. A score from a BEIR table and a score from a ranker trained in one of these libraries can therefore be called nDCG@10 and still be computed with different gains on graded data. On binary judgments the gains coincide, since $2^1 - 1 = 1$.

## Related measures

**Expected reciprocal rank** (Chapelle, Metzler, Zhang and Grinspan, 2009) assumes a **cascade** model of readers: they read down the ranking and stop as soon as they are satisfied, and highly relevant documents are more likely to satisfy them. A highly relevant document near the top then lowers the value of everything below it, since the reader has probably stopped. It generalizes [[ranked-retrieval-evaluation|reciprocal rank]] to graded relevance. [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] is its home: it derives the formula from the cascade model and computes it for the worked ranking of this page (0.922) and for the rankings X, Y, U and V.

[[user-models-for-retrieval-metrics|Rank-biased precision]] uses a different model, in which the reader stops after each result with a fixed probability, whatever the result contained. These measures, nDCG and average precision differ mainly in their assumptions about how people read results.

**Alpha-nDCG**, for rankings that should cover several aspects of a query, keeps the discount and the normalization but lowers the gain of an aspect each time it reappears, so that a list that repeats itself scores less than one that covers more. [[result-diversification|Result Diversification]] defines it and shows why its ideal ranking is hard to compute.

## Terms used on this page

- **Grade**: a judged degree of relevance on an ordinal scale, here 0 (not relevant) to 3 (highly relevant).
- **Gain**: the value a measure assigns to a grade; **linear gain** is the grade itself, **exponential gain** is $2^{\mathit{rel}} - 1$.
- **Cumulative gain (CG@$k$)**: the sum of the grades of the top $k$ results.
- **Discount**: the factor by which a document's gain is divided according to its rank; here $\log_2(i + 1)$ unless stated, so its **weight** is $1/\log_2(i+1)$.
- **DCG@$k$**: the sum of the discounted gains of the top $k$ results.
- **Ideal ranking**: all documents judged for the query, sorted by grade, best first.
- **IDCG@$k$**: the DCG@$k$ of the ideal ranking.
- **nDCG@$k$**: DCG@$k$ divided by IDCG@$k$.

## Worked problems

The problems use the page's own rankings X and Y, the ten-result worked ranking of [[ranked-retrieval-evaluation|Evaluating Ranked Results]], and Cranfield query 1 as described in [[test-collections|Test Collections and the Cranfield Paradigm]]. The script `tools/experiments/eval_measures/worked_examples.py` recomputes the numbers.

**Problem 1 (the reversal at cutoff 3, step by step).** For the rankings X (grades 3, 0, 0, 2, 2, 1) and Y (grades 2, 2, 1, 3, 0, 0) of six documents whose ideal ranking is 3, 3, 2, 2, 1, 0, compute nDCG@3 under linear and under exponential gain, showing DCG and IDCG.

*Solution.* Under linear gain X scores 0.509 and Y 0.638; under exponential gain X scores 0.542 and Y 0.418. The weights at ranks 1 to 3 are 1, 0.631 and 0.5, and the ideal top three is 3, 3, 2.

| | Linear gain | Exponential gain |
|---|---|---|
| DCG@3 of X | $3 + 0 + 0 = 3.000$ | $7 + 0 + 0 = 7.000$ |
| DCG@3 of Y | $2 + 2(0.631) + 1(0.5) = 3.762$ | $3 + 3(0.631) + 1(0.5) = 5.393$ |
| IDCG@3 | $3 + 3(0.631) + 2(0.5) = 5.893$ | $7 + 7(0.631) + 3(0.5) = 12.917$ |
| nDCG@3 of X | $3.000/5.893 = 0.509$ | $7.000/12.917 = 0.542$ |
| nDCG@3 of Y | $3.762/5.893 = 0.638$ | $5.393/12.917 = 0.418$ |

The normalizer is the same for both rankings, so the reversal is already visible in DCG: 3.000 against 3.762 with linear gain, 7.000 against 5.393 with exponential. Under linear gain Y's three documents add up to more than X's one. Under exponential gain the single grade-3 document is worth 7, more than Y's $3 + 1.893 + 0.5$.

**Problem 2 (binary judgments).** The worked ranking of [[ranked-retrieval-evaluation|Evaluating Ranked Results]] has relevant documents at ranks 1, 3, 6 and 9 of ten, and a fifth relevant document that was not retrieved. Treating relevant as grade 1, compute nDCG@5 and nDCG@10.

*Solution.* nDCG@5 is 0.509 and nDCG@10 is 0.732. With grades 0 and 1 the two gains coincide, since $2^1 - 1 = 1$. A relevant document at rank $i$ adds $1/\log_2(i + 1)$:

$$\mathrm{DCG}@5 = 1 + \frac{1}{\log_2 4} = 1.500, \qquad \mathrm{DCG}@10 = 1 + 0.500 + \frac{1}{\log_2 7} + \frac{1}{\log_2 10} = 1 + 0.500 + 0.356 + 0.301 = 2.157.$$

The ideal ranking puts the five relevant documents at ranks 1 to 5, including the one the system missed:

$$\mathrm{IDCG}@5 = \mathrm{IDCG}@10 = 1 + 0.631 + 0.500 + 0.431 + 0.387 = 2.948.$$

So nDCG@5 $= 1.500/2.948 = 0.509$, the value the test in [[implementing-evaluation-measures|Implementing Evaluation Measures]] expects, and nDCG@10 $= 2.157/2.948 = 0.732$. The missed document lowers both, through the denominator. Had the ideal been built from the four retrieved relevant documents only, IDCG@10 would be 2.562 and nDCG@10 would be inflated to 0.842.

**Problem 3 (a real query with a reversed scale).** For Cranfield query 1, the judgments hold 7 documents of grade 2, 14 of grade 3 and 7 of grade 4, on Cranfield's scale where a lower grade is better, and none of grade 1. BM25's top ten contain, in order, a grade-3 document, the document coded −1, a grade-2 document and a grade-3 document, followed by six documents with no positive judgment. With gain $5 - \text{grade}$ for grades 1 to 4 and gain 0 otherwise, compute nDCG@10, and compare it with the value under binary gains.

*Solution.* nDCG@10 is 0.343 with graded gains and 0.425 with binary gains. The gains are 3 for grade 2, 2 for grade 3 and 1 for grade 4. The ranking's gains by rank are 2, 0, 3, 2, 0, 0, 0, 0, 0, 0, so

$$\mathrm{DCG}@10 = 2 + \frac{3}{\log_2 4} + \frac{2}{\log_2 5} = 2 + 1.500 + 0.861 = 4.361.$$

The ideal top ten holds the seven documents of gain 3 and then three of the fourteen of gain 2. The weights for ranks 1 to 10 are 1, 0.631, 0.5, 0.431, 0.387, 0.356, 0.333, 0.315, 0.301 and 0.289. The first seven sum to 3.638 and the last three to 0.906, so

$$\mathrm{IDCG}@10 = 3(3.638) + 2(0.906) = 10.914 + 1.811 = 12.725, \qquad \mathrm{nDCG}@10 = \frac{4.361}{12.725} = 0.343.$$

With binary gains, the three relevant documents at ranks 1, 3 and 4 give $\mathrm{DCG}@10 = 1 + 0.5 + 0.431 = 1.931$. The query has 28 relevant documents, so the ideal fills all ten ranks and $\mathrm{IDCG}@10 = 3.638 + 0.906 = 4.544$, giving $1.931/4.544 = 0.425$. The graded value is lower because the ranking's three relevant documents are of the middle grades, while the ideal's top seven are all of the best grade the query has. The reversed scale matters in the first step only: using the raw grades 2, 3 and 4 as gains would reward the least useful documents most.

## An nDCG value is a model of a reader

nDCG turns a ranking and a set of graded judgments into one number by fixing three things: how much each grade is worth, how fast a reader's attention fades down the list, and which ordering counts as perfect. Only one choice inside the common formula is free of consequence, the base of its logarithm, which cancels. The gain and the discount are claims about readers, and the ideal is a claim about what a perfect system could have shown. The gain decided whether X or Y was better and reversed 6.2 percent of the comparisons among the orderings of the worked ranking's six documents (grades 3, 3, 2, 2, 1, 0) at nDCG@6. Grades decided whether U or V was better. An ideal taken from the retrieved documents turned 0.204 into 1.000. Järvelin and Kekäläinen said as much in 2002, calling the gains arbitrary and asking that several be tried; the formula that spread afterward fixed one gain in some tools and another in others. Choices need not change a conclusion: on Cranfield, grades lowered every model's nDCG@10 without changing their order. Where they can, a reported nDCG is interpretable only with its gain, discount, cutoff and ideal stated.

Other pages take the subject further. [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] derives measures from explicit models of how a reader moves down a ranking and shows what the logarithmic discount does and does not assume. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] examines the judgments every measure takes as given, including how pooling and a second assessor change them. [[implementing-evaluation-measures|Implementing Evaluation Measures]] gives tested code for nDCG and compares it with trec_eval. [[lambdarank-and-lambdamart|LambdaRank and LambdaMART]] shows how a change in nDCG enters the training gradients of a learned ranker.

## References

- Burges, C., Shaked, T., Renshaw, E., Lazier, A., Deeds, M., Hamilton, N., and Hullender, G. (2005). Learning to rank using gradient descent. In *Proceedings of ICML 2005*, 89–96.
- Chapelle, O., and Chang, Y. (2011). Yahoo! Learning to Rank Challenge overview. In *Proceedings of the Learning to Rank Challenge*, PMLR 14, 1–24.
- Chapelle, O., Metzler, D., Zhang, Y., and Grinspan, P. (2009). Expected reciprocal rank for graded relevance. In *Proceedings of CIKM 2009*, 621–630. Cited from Chapelle and Chang (2011, §5.1.1).
- Järvelin, K., and Kekäläinen, J. (2000). IR evaluation methods for retrieving highly relevant documents. In *Proceedings of SIGIR 2000*, 41–48. Reprinted in *SIGIR Forum* 51(2), 2017, 243–250, which keeps the original page numbers; page numbers follow them.
- Järvelin, K., and Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM Transactions on Information Systems*, 20(4), 422–446.
- LightGBM. Parameters (`label_gain`), documentation of version 4.5.0. https://github.com/microsoft/LightGBM/blob/v4.5.0/docs/Parameters.rst
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §8.4, Eq. 8.9, and §8.8. Cambridge University Press. Online edition (2009); section and equation numbers follow it.
- MTEB (Massive Text Embedding Benchmark). Source code, `mteb/_evaluators/retrieval_metrics.py` and the SciFact and ArguAna task definitions, commit 925ed03. https://github.com/embeddings-benchmark/mteb
- National Institute of Standards and Technology. trec_eval, `m_ndcg.c` and `m_ndcg_cut.c`, commit 5a3423c and release 9.0.8. https://github.com/usnistgov/trec_eval
- scikit-learn developers. scikit-learn, `sklearn/metrics/_ranking.py` (`dcg_score`, `ndcg_score`), version 1.5.2. https://github.com/scikit-learn/scikit-learn
- BEIR (Benchmarking IR). Source code, `beir/retrieval/evaluation.py`, commit ef83d29. https://github.com/beir-cellar/beir
- pytrec_eval. README and `setup.py`, master branch. Accessed 20 December 2026. https://github.com/cvangysel/pytrec_eval
- XGBoost. Parameters (`ndcg_exp_gain`), documentation of version 2.1.3. https://github.com/dmlc/xgboost/blob/v2.1.3/doc/parameter.rst
