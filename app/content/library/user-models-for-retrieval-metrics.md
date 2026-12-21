---
title: User Models Behind Retrieval Metrics: RBP and ERR
summary: Retrieval measures derived as expected gain under a model of how a user reads a ranking. Precision at k and the DCG discount read as reading models; rank-biased precision derived from a persistent reader, with the residual that bounds what unjudged documents could add and the pooling problem it answered; click evidence against position-only models, the cascade model and expected reciprocal rank; average precision under Robertson's stopping model; and the C/W/L frame that writes most of them as one reader. Running examples: the worked ranking, second query and graded example of the neighboring articles, and three models on Cranfield, with each derived identity checked by simulation.
tags: information retrieval, evaluation, user models, rank-biased precision, expected reciprocal rank, cascade model
parent: retrieval-evaluation
---

A retrieval measure can be derived as a reader's expected gain under a model of reading a ranking. Rank-biased precision (Moffat and Zobel, 2008) assumes a reader who continues after each result with fixed probability; it needs no count of relevant documents, and a residual bounds what unjudged documents could add (0.107 on a worked ranking scoring 0.427 at persistence 0.8). Expected reciprocal rank (Chapelle and colleagues, 2009) assumes a reader who stops at the first satisfying document, so each document is discounted by those above it; sorting by grade maximizes it. Average precision is the expected precision of a reader stopping at a uniformly chosen relevant document (Robertson, 2008). Limits: persistence and grade mappings are assumed, not measured; none of these measures lets a reader abandon a poor ranking.

Two people type the same query and get the same ten results. One reads a result or two and stops; the other reads on, perhaps onto a second page. In the worked ranking of [[ranked-retrieval-evaluation|Evaluating Ranked Results]], relevant documents stand at ranks 1, 3, 6 and 9, and a fifth relevant document was never retrieved. The first reader is served at once by the document at rank 1. The second meets four relevant documents in ten and then nothing. Precision at 10 gives the ranking 0.4 and average precision gives it 0.522, whoever is reading. Neither number says which reader it describes, and neither warns when part of the ranking was never judged: if the documents at ranks 2 and 4 had never been judged and were counted as nonrelevant, average precision would still report 0.522, with no sign that two of the top four results are unknown.

A **user model**, or browsing model, is a probability model of how a person moves down a ranking: where they start, when they go on, and when they stop. Given a user model and a value for each document, a measure is the expected value the user collects, and the measure's parameter states which reader it scores. Rank-biased precision (RBP; Moffat and Zobel, 2008) was built this way from a reader who continues past each result with a fixed probability, and expected reciprocal rank (ERR; Chapelle, Metzler, Zhang and Grinspan, 2009) from a reader who stops when a document satisfies them. The model decides what a measure rewards. Under RBP a relevant document's credit depends only on its rank; under ERR it also depends on the documents above it, so a second excellent answer below a first one counts for little.

This page assumes [[ranked-retrieval-evaluation|Evaluating Ranked Results]] (precision at $k$, reciprocal rank), [[mean-average-precision|Mean Average Precision]] and [[ndcg|Discounted Cumulative Gain and nDCG]], and reuses their worked ranking, their second query and the graded example. It is the home of rank-biased precision and its residual, the cascade model as a basis for measures, expected reciprocal rank, Robertson's user model for average precision, and the C/W/L frame of Moffat and colleagues, which describes most of these measures as one reader. It follows the papers: Moffat and Zobel (2008, §§3 and 4), Chapelle and colleagues (2009, §§1 to 6), Robertson (2008), and Moffat, Bailey, Scholer and Thomas (2017, §4). Every number not attributed to a paper is computed by `tools/experiments/eval_measures/user_models.py` in the site's repository, which asserts each identity derived below, exactly where it is exact and by seeded simulation where it is an expectation over simulated users. Values are rounded to three decimals.

## A measure as the expected gain of a reader

A user model turns a measure into an expectation in three steps: say how likely the reader is to look at each rank, say what each document looked at is worth, and take the expected value. Write $r_i$ for the gain of the document at rank $i$: 1 or 0 for binary judgments, or a number between 0 and 1 computed from a grade. Two kinds of model appear on this page. In a **position-based** model, the chance that the reader looks at rank $i$ depends only on $i$, so the measure is a weighted sum $\sum_i w_i r_i$ whose weights are fixed before any document is seen; precision at $k$, DCG and RBP are of this kind. In a **cascade** model, the chance of reaching rank $i$ depends on the documents above it, because a good document can end the search; reciprocal rank and ERR are of this kind. Robertson's model of average precision also has its reader stop only at relevant documents, but at a point fixed in advance, as its section below explains.

**Precision at $k$** is the simplest position-based case. The reader looks at exactly the first $k$ results and no more. Each relevant one is worth 1, and the effort is $k$ documents, so the gain per document read is

$$P@k = \frac{1}{k} \sum_{i=1}^{k} r_i.$$

The weights are $w_i = 1/k$ for $i \le k$ and 0 beyond. They sum to 1, so $P@k$ is also the probability that a document drawn uniformly from the top $k$ is relevant; the script draws 200,000 such documents for each $k$ and finds the relevant share within 0.004 of $P@k$. For the worked ranking, $P@5 = 2/5 = 0.4$ and $P@10 = 4/10 = 0.4$. The model's weakness is visible in its weights: the reader is certain to read rank $k$ and certain not to read rank $k + 1$.

**The DCG discount** softens the cliff. In its common form ([[ndcg|Discounted Cumulative Gain and nDCG]] gives the variants), DCG weights rank $i$ by $1/\log_2(i + 1)$, which falls slowly and never reaches zero. Järvelin and Kekäläinen (2002, §2.2), whose own form leaves ranks before the logarithm's base $b$ undiscounted and divides by $\log_b i$ from there on, motivate the discount by the reader: the further down a relevant document stands, the less valuable it is, "because the less likely it is that the user will ever examine the document due to time, effort, and cumulated information from documents already seen". They chose the logarithm as a function that falls "not too steeply (e.g., as division by rank) to allow for user persistence", with the base to be set for sharper or smoother discounts; in their case study base 2 models impatient users and base 10 persistent ones (§3.3). The discount is a chosen function, then, not one derived from a model of when readers stop.

Read as probabilities of looking at each rank, these weights fail in one precise way: they cannot be scaled to sum to 1 over an unbounded ranking, because their sum diverges. Since $\log_2(i + 1) \le i$ for every $i \ge 1$ (both sides are 1 at $i = 1$, and from there each step raises the left side by $\log_2((i+2)/(i+1)) \le \log_2(3/2) < 1$ and the right side by 1), each weight is at least $1/i$, and the harmonic series $\sum 1/i$ has no finite sum. The script shows the growth: the first 10 weights sum to 4.54, the first 100 to 20.94, the first 1,000 to 123.09. Moffat and Zobel (2008, §4.6) made this point against DCG: its maximum "grows without limit as the answer ranking is deepened", and for Järvelin and Kekäläinen's form with $b = 2$ the constant that scales it to 1 is 21.79 at depth 100 and 123.99 at depth 1,000, so a scaled score could fall by a factor of almost 5 when the evaluation is deepened.

So DCG needs a cutoff, and then a normalizer. With a cutoff of 10, the ten weights sum to 4.544. Dividing by that sum makes them probabilities, 0.220 for rank 1 down to 0.064 for rank 10, and the worked ranking's binary DCG@10 of 2.157 becomes $2.157/4.544 = 0.475$: the chance that a document drawn with those probabilities is relevant. nDCG divides by the ideal ranking's DCG instead (2.948 here, giving 0.732), which answers a different question: how close the ranking is to the best one possible for this query. That division needs every relevant document to be known, which is the objection Moffat and Zobel raise against it (2008, §4.6). RBP was designed to need neither a cutoff nor a count of relevant documents.

## Rank-biased precision: a reader who goes on with fixed probability

Rank-biased precision was proposed against average precision, and the trouble it answered was practical. Large test collections are judged by pooling: only the top documents of many runs are judged, and every other document counts as nonrelevant (as [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] describes). Counting unjudged documents as nonrelevant ought to make every score a lower bound that more judging can only raise. Moffat and Zobel (2008, §3.1) found that average precision does not behave that way. It divides by $R$, the number of relevant documents for the query, and their examples show a newly found relevant document lowering the score as well as raising it. On the 61 systems of TREC-5 (50 queries), mean average precision computed from a judging pool of depth 10 was almost always higher than from the pool of depth 100 actually judged, and the order of the systems changed (their Figure 2; Kendall's $\tau$ between the two orders, 0.898, is in §5). They also argued that no plausible reader stands behind the measure: the user it implies pauses at each relevant document to write down the precision so far, and averages the numbers only after reading every document in the collection (§3.1).

A reader who goes on with probability $p$ after every result reaches rank $i$ with probability $p^{i-1}$, and RBP is the number of relevant documents that reader expects to meet for each document read.

**The persistence model.** The reader always reads the first result. After each result, whatever it was, the reader goes on to the next with probability $p$ and stops with probability $1 - p$, independently each time. The parameter $p$, between 0 and 1, is the reader's **persistence**. To reach rank $i$ the reader must go on $i - 1$ times, so

$$P(\text{reader reaches rank } i) = p^{\,i-1}.$$

Moffat and Zobel (2008, §4.1) state these assumptions, including that each decision to stop is independent of whether the last document read was relevant, and point to eye-tracking experiments in which users scanned results from the top as support for the first of them.

**Derivation.** Two expectations are needed. The expected number of documents read is the sum over ranks of the probability of reading each, a geometric series:

$$\sum_{i=1}^{\infty} p^{\,i-1} = \frac{1}{1 - p}.$$

With $p = 0.5$ the reader reads 2 documents on average, with $p = 0.8$ five, and with $p = 0.95$ twenty. The expected number of relevant documents read, by the same reasoning, is $\sum_i r_i\, p^{\,i-1}$. Rank-biased precision is the ratio of the two, the expected rate at which the reader meets relevant documents:

$$\mathrm{RBP} = (1 - p) \sum_{i=1}^{\infty} r_i\, p^{\,i-1}.$$

In words: RBP is the expected number of relevant documents met per document read, for a reader whose persistence is $p$. This is the formula of Moffat and Zobel (2008, §4.1), who derive it the same way, as expected utility divided by the expected number of documents inspected. The weight of rank $i$ is $(1 - p)\,p^{\,i-1}$, and it has a second reading: it is the probability that the reader reaches rank $i$ and then stops, that is, the probability that rank $i$ is the last document read. So RBP is also the probability that the last document the reader reads is relevant. The weights form a geometric distribution and sum to 1, so RBP is at least 0 and below 1. At $p = 0$ the reader looks only at the first result, and RBP is precision at 1 (§4.2).

**On the worked ranking.** The relevant documents are at ranks 1, 3, 6 and 9, so the sum has four terms, $p^0 + p^2 + p^5 + p^8$. With $p = 0.8$:

$$\mathrm{RBP} = 0.2 \times (1 + 0.640 + 0.328 + 0.168) = 0.2 \times 2.135 = 0.427.$$

The table gives the same ranking for three readers. The last column, the residual, is explained in the next section.

| Persistence $p$ | Documents read on average | RBP of the worked ranking | Residual at depth 10 |
|---|---|---|---|
| 0.5 | 2 | 0.643 | 0.001 |
| 0.8 | 5 | 0.427 | 0.107 |
| 0.95 | 20 | 0.167 | 0.599 |

The impatient reader's score is dominated by the relevant document at rank 1, which alone contributes $1 - p = 0.5$. The persistent reader spreads the same total weight of 1 over many more ranks, so each of the four relevant documents counts for little, and most of the weight lies beyond rank 10, where this ranking has nothing. A simulation of 200,000 readers for each $p$ agrees with all three readings: with $p = 0.8$ the simulated readers read 5.004 documents on average, saw 0.4268 relevant documents per document read, and ended on a relevant document 42.71 percent of the time, against 0.4271 exactly.

**Example (RBP does not use the number of relevant documents).** The fifth relevant document, which the system never retrieved, appears nowhere in the calculation, and RBP would be the same if the query had four relevant documents or forty. Average precision divides by $R$, and nDCG divides by an ideal built from all the judged documents; RBP needs neither. That is its practical attraction for collections where $R$ is unknown. It is also why RBP is not normalized per query. The best possible ranking for a query with $R$ relevant documents puts them at ranks 1 to $R$ and scores $(1 - p)(1 + p + \dots + p^{R-1}) = 1 - p^R$, which is below 1. For $R = 5$ and $p = 0.8$ the ceiling is $1 - 0.8^5 = 0.672$, so the worked ranking's 0.427 is 64 percent of what was attainable for this reader. Moffat and Zobel give the case of five relevant documents at $p = 0.95$, where RBP must stay below 0.23, and decline to divide by the ceiling, since the score "still reflects the average rate at which utility is gained by that particular user" (2008, §4.2).

### The residual: what unjudged documents could still add

The geometric series that defines RBP also bounds exactly what the unexamined part of a ranking could change, which is the property Moffat and Zobel built the measure to have (2008, §4.4).

Suppose a ranking is judged completely down to depth $d$ and nothing is known beyond. The weight of all the ranks after $d$ is

$$(1 - p) \sum_{i=d+1}^{\infty} p^{\,i-1} = (1 - p) \cdot \frac{p^{\,d}}{1 - p} = p^{\,d}.$$

If every one of those documents were nonrelevant, RBP would be the value computed from the top $d$; if every one were relevant, it would be larger by $p^d$. So the true value lies in an interval of width $p^d$ above the computed one. Moffat and Zobel call the width the **residual**. Unjudged documents within the top $d$ are handled the same way: each could add its own weight if it turned out relevant, so with $U$ the set of unjudged ranks in the top $d$,

$$\text{residual} = (1 - p) \sum_{i \in U} p^{\,i-1} \;+\; p^{\,d}, \qquad \mathrm{RBP}_{\text{base}} \;\le\; \mathrm{RBP} \;\le\; \mathrm{RBP}_{\text{base}} + \text{residual},$$

where the base value counts unjudged documents as nonrelevant. Both bounds are attained, by the all-nonrelevant and the all-relevant completions. In words: the computed score is a lower bound, and the residual is the most that any judgments still missing could add.

For the worked ranking at depth 10 the residual is $p^{10}$, the last column of the table above, and $p^{10}$ is also the chance that the reader goes past rank 10 at all. With $p = 0.5$ it is 0.001: ten results settle the score, and only about one impatient reader in a thousand would open a second page of ten results, as Moffat and Zobel put it (§4.2). With $p = 0.95$ it is 0.599, more than three times the score itself: about 60 percent of such readers go past the first ten results, so ten results say little about what they find, and the measure reports that openly. The missed fifth relevant document shows what the residual covers. Had it been at rank 11, it would add $(1 - p)\,p^{10} = 0.021$ at $p = 0.8$, well inside the residual of 0.107.

**Example (two unjudged documents).** Suppose, as in [[implementing-evaluation-measures|Implementing Evaluation Measures]], that the documents at ranks 2 and 4 were never judged. The base value is unchanged, 0.427 at $p = 0.8$, and the residual grows by the weights of those two ranks: $0.2 \times (0.8 + 0.8^3) + 0.8^{10} = 0.262 + 0.107 = 0.370$. The score is reported as 0.427 with a residual of 0.370, that is, somewhere between 0.427 and 0.797. If both documents are in fact relevant, the true value at depth 10 is 0.690, inside the interval. Average precision gives a single number in the same situation, 0.522, with no indication that two of the top four results are unknown.

**How deep to judge.** The residual of a fully judged ranking falls below a tolerance $\varepsilon$ once $p^d \le \varepsilon$, that is, from depth $d = \lceil \ln \varepsilon / \ln p \rceil$. For $\varepsilon = 0.01$ that is depth 7 at $p = 0.5$, depth 21 at $p = 0.8$ and depth 90 at $p = 0.95$; Moffat and Zobel's tolerance of 0.0001, enough for four decimal places, gives depths 14, 42 and 180 (2008, §4.4). The depth grows roughly as the expected number of documents read, because $-\ln p$ is close to $1 - p$ when $p$ is near 1, so $d \approx \ln(1/\varepsilon)/(1 - p)$. The choice of $p$ is therefore also a statement of how much judging the measure needs.

**What Moffat and Zobel found in TREC-5.** On the same 61 systems, with the pool cut back from depth 100 to depth 10, mean RBP at $p = 0.5$ and $p = 0.8$ was almost unchanged, and the order of the systems hardly moved (Kendall's $\tau$ of 1.000 and 0.986), while at $p = 0.95$ depth 10 was not enough ($\tau = 0.891$) (2008, §4.2, Figure 4, and §5). Where the scores did change, adding judgments raised them, as a lower bound should. Their comparison of system orderings found RBP at $p = 0.5$ closest to reciprocal rank, at $p = 0.8$ to precision at 10, and at $p = 0.95$ in good agreement with precision at 10, R-precision and average precision (§5, Table III). All of these measurements come from one evaluation campaign of newswire retrieval; the authors report similar results, not shown, on the runs of TREC-8 (§5).

### What RBP rewards

Moving a relevant document up one place, from rank $k$ to rank $k - 1$, past a nonrelevant one, exchanges the weight $(1 - p)p^{k-1}$ for $(1 - p)p^{k-2}$. The gain is

$$(1 - p)\,p^{\,k-2} - (1 - p)\,p^{\,k-1} = (1 - p)^2\, p^{\,k-2},$$

whatever the rest of the ranking contains. With $p = 0.8$ the move from rank 3 to 2 gains 0.032 and the move from rank 9 to 8 gains 0.008. Compare [[mean-average-precision|average precision]], where the same move gains $j/(Rk(k-1))$, with $j$ the moved document's position among the relevant documents (one more than the number of relevant documents above it) and $R$ the number that exist. In RBP each document's contribution is independent of every other document. That independence is the mark of a position-based model, and it is the assumption the cascade model drops.

### Choosing the persistence

The persistence $p$ is a choice, and Moffat and Zobel treat it as part of an experiment's design: it states the reader the experiment is about and, through the residual, how deep the judging must go (2008, §4.5). They suggest a high $p$ for searches meant to find most of the relevant material and a smaller one for web search, which also makes the evaluation cheaper, and they report that relatively shallow pools give reliable scores when $p$ is at most about 0.8. One measurement bears on the choice. Chapelle and colleagues estimated from the click logs of a commercial web search engine the probability that each of the top ten positions is examined, using a model in which examination depends on position alone, and report that RBP's weights with $p = 0.7$ closely approximate it (2009, §3, Figure 1). That estimate concerns one engine's web users, and it was made under the position-only assumption that the next section calls into question.

## The cascade model and expected reciprocal rank

The persistence model has the reader go on or stop without regard to what it has read, and Moffat and Zobel already named the alternative: a reader whose probability of going on differs after a relevant document and after a nonrelevant one would still give a measure of the same kind (2008, §4.3). They left it there. Evidence that position alone cannot explain how people read a results page came from the logs of web search engines.

**What position alone cannot explain.** Chapelle and colleagues (2009, §3, Figure 2) report a case from the logs of a commercial search engine, for the query `myspace` in its UK market. Shown first, `www.myspace.com` had a click-through rate of 0.97. Shown second, below `uk.myspace.com`, which itself drew 0.97 in first place, it had 0.11. Averaged over queries, the first position draws roughly twice the clicks of the second; here the ratio was about nine. The explanation they give is the one a position-based model cannot express: a user satisfied by the first result rarely looks at the second.

**The cascade model.** Craswell, Zoeter, Taylor and Ramsey (2008) tested four hypotheses about the position bias of clicks by perturbing the rankings of a major web search engine. Simple position models fitted the clicks poorly; a cascade model, in which users read from the top and stop at the first result worth clicking, best explained the bias at early ranks. In the account Chapelle and colleagues give of that model (2009, §3), the user examines results from the top, one at a time, and clicks each with a probability that depends on the document. A user who clicks is always satisfied and stops; a user who does not click goes on to the next result. The probability of a click at rank $i$ is then the document's own probability times the probability that every document above was passed over. [[online-evaluation|Online Evaluation]] describes the family of click models this belongs to, and [[learning-from-clicks|Learning from Clicks]] uses the position-based alternative to correct logged clicks for position bias, noting where the cascade model departs from it.

**From clicks to a measure.** Chapelle, Metzler, Zhang and Grinspan (2009) turned the cascade into a measure for graded judgments, presenting it as RBP with the more accurate user model that Moffat and Zobel had left open (§§1 and 5). Let $R_i$ be the probability that the document at rank $i$ satisfies the reader (Chapelle and colleagues' symbol; it is not $R$, the number of relevant documents). The reader examines results from the top and stops at the first one that satisfies them, so the reader stops at rank $r$ when the documents at ranks 1 to $r - 1$ all failed to satisfy and the one at rank $r$ succeeded (§3, equation 2):

$$P(\text{reader stops at rank } r) = R_r \prod_{i=1}^{r-1} (1 - R_i).$$

A reader who stops at rank $r$ has read $r$ documents to be satisfied once, and the measure scores that outcome $1/r$, as reciprocal rank does. **Expected reciprocal rank** is the expectation of that score (2009, §4, equation 5):

$$\mathrm{ERR} = \sum_{r=1}^{n} \frac{1}{r}\, R_r \prod_{i=1}^{r-1} (1 - R_i).$$

In words: ERR is the expected reciprocal of the rank at which the reader is satisfied, with a reader whom nothing satisfies contributing 0. The choice of $1/r$ is the authors' own: they define a general cascade measure as the expectation of any utility of the stopping rank and say that nothing makes $1/r$ special, naming $1/\log_2(r+1)$ as an alternative (§4, Definition 1). It remains to say where $R_i$ comes from. Chapelle and colleagues note that the mapping can be chosen in different ways, and take one that maps the relevance grade $g$ of a document to a probability with the same exponential form as the gain of [[ndcg|nDCG]] (§4, equation 4):

$$R(g) = \frac{2^{g} - 1}{2^{\,g_{\max}}}, \qquad g \in \{0, 1, \dots, g_{\max}\}.$$

With grades 0 to 3 the probabilities are 0, 1/8, 3/8 and 7/8. Even a document of the top grade leaves a chance of $1/2^{g_{\max}}$ that the reader reads on.

**Two properties follow at once.** First, ERR lies between 0 and 1. The stopping probabilities are those of disjoint events, so they sum to at most 1, and each is multiplied by $1/r \le 1$. Second, ERR generalizes reciprocal rank. If every relevant document satisfied with probability 1 and every nonrelevant one with probability 0, the reader would stop at the first relevant document with certainty, the only nonzero term would be that rank's, and ERR would be exactly the reciprocal rank (Chapelle and colleagues state this case, with every $R_i$ equal to 0 or 1, in their §5). With the mapping above this limit is never reached, because $R(g_{\max}) < 1$. At the other extreme, when every $R_i$ is small the product is close to 1 and ERR is close to $\sum_r R_r/r$, a position-based sum with weights $1/r$; Chapelle and colleagues give this limit to show that ERR behaves more like DCG on queries with only marginally relevant documents (§5).

**On the graded example.** The graded example of [[ndcg|Discounted Cumulative Gain and nDCG]] has grades 3, 2, 3, 0, 1, 2 at ranks 1 to 6, with $g_{\max} = 3$. The table follows a reader down the ranking:

| Rank $r$ | Grade | $R_r$ | Probability of reaching rank $r$ | Probability of stopping there | Contribution, divided by $r$ |
|---|---|---|---|---|---|
| 1 | 3 | 0.875 | 1.000 | 0.8750 | 0.8750 |
| 2 | 2 | 0.375 | 0.125 | 0.0469 | 0.0234 |
| 3 | 3 | 0.875 | 0.0781 | 0.0684 | 0.0228 |
| 4 | 0 | 0 | 0.0098 | 0 | 0 |
| 5 | 1 | 0.125 | 0.0098 | 0.0012 | 0.0002 |
| 6 | 2 | 0.375 | 0.0085 | 0.0032 | 0.0005 |
| | | | | **ERR** | **0.922** |

Each "reaching" probability is the one above it times $1 - R$ of the rank above: $0.125 = 1 - 0.875$, then $0.125 \times 0.625 = 0.0781$, and so on. The first document alone supplies 0.875 of the 0.922. The second grade-3 document, at rank 3, adds only 0.023, although nDCG credits it with half its gain there, because only 7.8 percent of readers are still reading by rank 3. A fraction 0.0053 of readers reach the end unsatisfied.

**Example (diminishing returns).** The same grade-3 document at rank 3 contributes $0.875/3 = 0.292$ when the two documents above it are nonrelevant, and $(1/8)(1/8)(7/8)/3 = 0.005$ when they are both of grade 3. Under a cascade, a document's worth depends on what stands above it. No position-based measure can express that, since its weights are fixed in advance. It is ERR's argument for itself, made by Chapelle and colleagues with a ranking of twenty documents graded good against one with a perfect document followed by nineteen bad ones: the reader of the second is satisfied at once and never sees the bad ones, while DCG, under most settings, prefers the first (§1). Alpha-nDCG, in [[result-diversification|Result Diversification]], builds diminishing returns into the gain instead: a document's credit for each piece of information it holds shrinks by a factor for every earlier result that already held it.

**The simulation.** The script simulates 400,000 cascade readers on the graded example, each stopping at rank $r$ with the probabilities above and scoring $1/r$. Their mean score is 0.9219, against the formula's 0.9220. The satisfied readers' mean stopping rank is 1.206, and its reciprocal, 0.829, is not ERR: as with [[ranked-retrieval-evaluation|mean reciprocal rank]], the mean of the reciprocals is not the reciprocal of the mean.

**On the rankings that divided the gain formulas.** [[ndcg|Discounted Cumulative Gain and nDCG]] uses pairs of rankings on which its two gain formulas disagree. ERR takes a side in each:

| Ranking (grades by rank) | nDCG@6, linear gain | nDCG@6, exponential gain | ERR |
|---|---|---|---|
| X: 3, 0, 0, 2, 2, 1 | 0.699 | 0.672 | 0.894 |
| Y: 2, 2, 1, 3, 0, 0 | 0.708 | 0.576 | 0.583 |
| U: 1, 1, 1, 3, 0, 0 | 0.750 | 0.601 | 0.358 |
| V: 3, 0, 1, 1, 1, 0 | 0.946 | 0.971 | 0.886 |

ERR prefers X to Y by a wide margin, where linear-gain nDCG narrowly prefers Y: the single excellent document at rank 1 satisfies seven readers in eight before anything else is read. It prefers V to U more strongly than either form of nDCG does, because U makes the reader pass three documents that each satisfy with probability 1/8 before the one that satisfies with probability 7/8. These four rankings were chosen because measures disagree on them. They illustrate how ERR weighs a ranking; they are not evidence about how often it disagrees with nDCG in general.

**With binary judgments.** For the worked ranking, with relevant as grade 1 and $g_{\max} = 1$, each relevant document satisfies with probability 1/2:

$$\mathrm{ERR} = \frac{1}{2} + \frac{1}{2}\cdot\frac{1}{2}\cdot\frac{1}{3} + \frac{1}{4}\cdot\frac{1}{2}\cdot\frac{1}{6} + \frac{1}{8}\cdot\frac{1}{2}\cdot\frac{1}{9} = 0.500 + 0.083 + 0.021 + 0.007 = 0.611.$$

Its reciprocal rank is 1. The difference is the model's allowance for a relevant document that does not end the search.

**What the click logs showed.** Chapelle and colleagues tested ERR against behavior, not against other measures. From the logs of a commercial search engine in two markets, restricted to sessions whose top five or top ten results had all been judged on a five-grade scale (up to about 187 million sessions in one dataset), they computed for each configuration of query and results a set of click measures, such as the mean reciprocal rank of the clicks, and correlated them with each judgment-based measure, weighting configurations by how often they occurred (§§6.1 and 6.2). ERR had the highest correlation of the five judgment-based measures for every click measure in all four datasets (Table 2). In the first market at depth 5, for example, the correlation with the mean reciprocal rank of clicks was 0.480 for ERR, 0.395 for reciprocal rank, 0.376 for average precision, 0.220 for DCG and 0.217 for nDCG; for average precision and reciprocal rank, only the two top grades counted as relevant, a mapping that gave them higher correlations than counting the middle grade too (Table 3). The gap between ERR and DCG was largest for navigational, short and frequent queries (Tables 4 and 5, Figure 4), and ERR also correlated best, in the first market, with the difference in clicks between two simulated rankers (§6.3, Table 6). The authors read these results as evidence that ERR reflects user satisfaction better than DCG and argue that it should replace DCG for evaluating web search engines (§8). The correlations are moderate, clicks are an indirect signal of satisfaction, and the evidence comes from one engine's web traffic.

## Average precision as a user model

Average precision was defined in [[mean-average-precision|Mean Average Precision]] without any reader in view, and its critics said none could be found. Moffat and Zobel (2008, §3.1) found its implied reader implausible, and Moffat, Webber and Zobel (2007) had argued, in Robertson's quotation, that "there is no plausible search model that corresponds to MAP, because no user knows in advance the number of relevant answers in the collection they are addressing" (Robertson, 2008, §3). Robertson (2008) supplied a model and argued that the user needs no such knowledge.

**Robertson's model.** Robertson starts from Cooper's (1968) expected search length, in which a user steps down the ranking until a satisfaction point that can occur only at a relevant document (Robertson, 2008, §2). Different users need different amounts: one is satisfied by the first relevant document, another needs the third. Let $p_s(n)$ be the probability that a user's stopping point is the relevant document at rank $n$. A user who stops at rank $n$ has read $n$ documents, and the natural score for that outcome is the precision there. The expected precision at the stopping point is

$$\mathrm{NCP} = \sum_{n} p_s(n)\, P@n,$$

which Robertson calls Normalised Cumulative Precision (§2.1). Two choices of the stopping distribution recover familiar measures.

- If the stopping point is **uniform over all the relevant documents** of the query, each with probability $1/R$, and a relevant document that was not retrieved scores a precision of 0, then $\mathrm{NCP} = \frac{1}{R}\sum_{n} P@n \cdot \mathit{rel}(n)$, which is average precision exactly. Here $\mathit{rel}(n)$ is 1 if the document at rank $n$ is relevant and 0 otherwise.
- If every user stops at the **first** relevant document, NCP is the precision at that rank, which is $1/k$ for a first relevant document at rank $k$: reciprocal rank.

For the worked ranking the five equally likely outcomes are precisions of 1.000, 0.667, 0.500, 0.444 and 0, with mean 0.522, the AP. In the script, 200,000 simulated users with a uniformly chosen stopping point averaged 0.5227.

**What the model assumes.** It assumes that a user is as likely to need all five relevant documents as to need one. Robertson notes that this is probably wrong, since many users stop after few relevant documents (§2.1). The frame makes the alternative easy to state. If the chance of stopping at the $j$-th relevant document is proportional to $1/2^j$, the same five precisions average to 0.781, much closer to reciprocal rank. On the objection about $R$, Robertson's answer is that the stopping probabilities may depend on $R$ across a population of users without any user knowing $R$; he suggests, for instance, that topics with many relevant documents may on the whole be harder ones that a user needs to read more about (§3). He also marks the difference from RBP: in RBP the chance of stopping does not depend on relevance and is conditioned on the user having reached the rank, while in his model the stopping point is a target fixed in advance, reached only at a relevant document (§2.2). He calls both models "very simplistic" and concludes that AP is as well justified from a user's point of view as RBP (§§2.2 and 3).

The disagreement is not settled by the model. Read as a reader who decides at each rank whether to go on, Robertson's population of users requires each decision to depend on relevant documents not yet seen, including their positions further down; Moffat, Bailey, Scholer and Thomas (2017, §4) write average precision in that form and give this reliance on unseen documents as one reason the measure has been criticized. Robertson's reading and theirs describe the same number by two different stochastic structures, a predetermined target and a rank-by-rank decision, and the papers on this page do not decide which better fits real users.

## One reader, three descriptions: the C/W/L frame

Every measure on this page so far but ERR can be described by the same reader seen three ways, a description that Moffat, Thomas and Scholer introduced in 2013 and that Moffat, Bailey, Scholer and Thomas set out in 2017 (§4); the name C/W/L, for its three functions, is used by Azzopardi, Thomas and Moffat (2019), whose evaluation tool implements it. The **weight** $W(i)$ is the share of the reader's attention given to rank $i$, with the weights summing to 1, and the measure is $\sum_i r_i W(i)$, the expected gain per document inspected. The **conditional continuation probability** $C(i) = W(i+1)/W(i)$ is the probability that a reader who has inspected rank $i$ goes on to rank $i + 1$. The **last-rank probability** $L(i) = (W(i) - W(i+1))/W(1)$ is the probability that rank $i$ is the last one inspected. Any one of the three determines the others, so a measure can be specified by saying only how its reader decides to continue, and the expected depth of inspection is $1/W(1)$ (2017, §4).

Written as continuation probabilities, the measures differ in a single function:

| Measure | Continuation probability $C(i)$ | Expected depth |
|---|---|---|
| Precision at $k$ | 1 before rank $k$, 0 at rank $k$ | $k$ |
| DCG@10, weights normalized | $\log_2(i+1)/\log_2(i+2)$ before rank 10, 0 at rank 10 | 4.544 |
| RBP | $p$ at every rank | $1/(1-p)$ |
| Reciprocal rank | $1 - r_i$: go on unless rank $i$ is relevant | depends on the ranking |
| ERR's reader (not its score) | $1 - R_i$: go on unless rank $i$ satisfied | depends on the ranking |

The DCG row follows from its weights: $W(i+1)/W(i) = \log_2(i+1)/\log_2(i+2)$, and the expected depth $1/W(1)$ is $1/0.220 = 4.544$, the sum of the ten discounts; the C/W/L tool reports the same expected depth, 4.5436, for its nDCG@10 (Azzopardi, Thomas and Moffat, 2019, Table 1). The site draws one consequence from the row. The DCG reader leaves after the first result with probability $1 - 1/\log_2 3 = 0.369$, but after the ninth with probability only $1 - \log_2 10/\log_2 11 = 0.040$: a reader who grows more persistent the further they have read, whatever they have found. The RBP reader is equally likely to leave at every rank, and the ERR reader leaves according to what they have found. Moffat and colleagues write the ERR reader as $C(i) = 1 - r_i$, with the gain mapped to a probability (2017, §4), and average precision only with a $C(i)$ that looks ahead to the relevant documents not yet seen.

That continuation function describes ERR's reader but not ERR's score. Under C/W/L the score is the reader's expected gain per document inspected, while ERR is the expectation of $1/r$ at the stopping rank, and with graded gains the two differ. On the graded example, the C/W/L score of the reader with $C(i) = 1 - R_i$, taking $R_i$ as the gain, is 0.808, where ERR is 0.922; on the worked ranking with $g_{\max} = 1$ it is 0.294, where ERR is 0.611. With gains of 0 and 1 only, ERR is reciprocal rank and the frame fits. The same group later corrected the 2017 statement: real-valued gains break ERR's connection with reciprocal rank, which "means that ERR cannot be described via a C(·) function", as Azzopardi, Mackenzie and Moffat (2021) had shown (Moffat, Mackenzie, Thomas and Azzopardi, 2022, §2). They extend the frame with a fourth function, which aggregates the gain a reader collects, and under it ERR fits (2022, §3).

Seen this way, choosing a measure is choosing a continuation function, and the frame lets the function be asked for properties. Moffat and colleagues, adapting a list from their earlier work, give five they consider desirable in a model of real readers: the decision depends only on what has been seen; the weights fall with rank but never reach zero; the probability of continuing does not fall with depth; it falls as relevance is found; and it grows with the amount of relevant material the reader set out to find (2017, §4, Table I). By their assessment, RBP meets the first three, fails adaptivity because its $C(i)$ ignores what has been found, and is goal-sensitive only if $p$ is set per query; reciprocal rank and ERR adapt but fail the second, third and fifth; and average precision adapts but fails the other four, the first because it depends on unseen documents. Their measure INST lets the continuation probability rise with depth and with the relevance still wanted, and fall as relevance is found. They acknowledge that only limited user studies bear on the five properties, and that the inferred continuation probabilities supporting them come from a single experiment (2017, §4).

## The measures side by side

On the worked ranking, with binary judgments, the measures of this page and its neighbors give the following values, each the expectation of a different quantity under a different reader:

| Measure | User model | Uses $R$? | Value |
|---|---|---|---|
| P@10 | reads exactly ten results | no | 0.400 |
| Reciprocal rank | stops at the first relevant result | no | 1.000 |
| Average precision | stops at a relevant result chosen uniformly among all $R$ | yes | 0.522 |
| nDCG@10 | logarithmic weights, normalized by the ideal ranking | yes, through the ideal | 0.732 |
| RBP, $p = 0.5$ | continues with probability 0.5 | no | 0.643 (residual 0.001) |
| RBP, $p = 0.8$ | continues with probability 0.8 | no | 0.427 (residual 0.107) |
| RBP, $p = 0.95$ | continues with probability 0.95 | no | 0.167 (residual 0.599) |
| ERR, $g_{\max} = 1$ | cascade; a relevant result satisfies with probability 1/2 | no | 0.611 |

The values are not comparable with one another: each is an expectation of a different quantity under a different model. What can be compared is what each model claims about the reader, and that is the basis for choosing. A measure whose model fits the application's users is the better instrument for that application, whatever its number.

### On Cranfield

Cranfield's judgments are graded, and the site's Cranfield scripts keep the grades, so both measures can be computed on the [[binary-independence-model|BIM]], TF-IDF and BM25 runs of [[comparing-ranking-models|Comparing Ranking Models]]. RBP uses binary relevance (grades 1 to 4 relevant). ERR uses the gain $5 - \text{grade}$ of [[ndcg|Discounted Cumulative Gain and nDCG]], so $g_{\max} = 4$ and the stopping probabilities are $15/16$ for a complete answer, then $7/16$, $3/16$ and $1/16$ for grades 2, 3 and 4. That mapping is the site's choice for this collection, following the form of Chapelle and colleagues; Cranfield's grades were not designed for it. Means over the 225 queries, with rankings of depth 1,000:

| Model | MAP | RBP, $p = 0.5$ | RBP, $p = 0.8$ | RBP, $p = 0.95$ | ERR |
|---|---|---|---|---|---|
| BIM | 0.220 | 0.241 | 0.191 | 0.102 | 0.186 |
| TF-IDF | 0.294 | 0.324 | 0.259 | 0.130 | 0.245 |
| BM25 | 0.307 | 0.343 | 0.268 | 0.131 | 0.255 |

Every measure orders the three models the same way, BM25 first; they differ in how far apart they place them. BM25 leads TF-IDF by 0.018 under the impatient reader of $p = 0.5$ and by 0.002 under the persistent reader of $p = 0.95$. That agrees with the averaged precision-recall curves of [[ranked-retrieval-evaluation|Evaluating Ranked Results]], where BM25's lead over TF-IDF is larger at low recall levels than at high ones. Per query, BM25 beats TF-IDF on 121 queries and loses on 91 under RBP with $p = 0.95$, and wins 126 and loses 87 under ERR. These are observations on one small collection of exhaustively judged abstracts, with no test of significance.

The residual shows what a shallower evaluation would have cost. Evaluated to depth 10 only, BM25's mean RBP is 0.343 with a residual of 0.001 at $p = 0.5$, 0.259 with a residual of 0.107 at $p = 0.8$, and 0.100 with a residual of 0.599 at $p = 0.95$. The full-depth values (0.343, 0.268, 0.131) lie inside all three intervals, near their lower ends, because few of the documents below rank 10 are relevant.

## What these reading models leave out

- **The parameters are assumptions.** RBP's $p$ and ERR's mapping from grades to probabilities are chosen, not measured, on this page. Moffat and Zobel report results at $p = 0.5$, 0.8 and 0.95 (2008, §§4 and 5), and Chapelle and colleagues suggest learning the mapping from clicks (2009, §7.3); the right values for a service are an empirical question about its users, answerable from logs of the kind [[online-evaluation|Online Evaluation]] describes.
- **The models are simple.** None of the measures on this page lets a reader skip a result, return to an earlier one, or abandon a poor ranking to rewrite the query. Moffat and colleagues point out that on a ranking with no relevant documents at all, both average precision and ERR predict a reader who goes on inspecting indefinitely, whereas real users tend to abandon early and reformulate (2017, §4). Chapelle and colleagues discuss a cascade extended, in earlier click-model work, with a fixed probability of abandoning after each unsatisfying result, and the measure it gives (2009, §7.2). The evidence for the cascade assumption is from web search: click logs of commercial engines (Craswell and colleagues, 2008; Chapelle and colleagues, 2009, §6), not a general result about reading.
- **RBP is not normalized.** Its ceiling for a query is $1 - p^R$, so means over queries mix different ceilings, as means of precision at $k$ do (Moffat and Zobel, 2008, §4.2).
- **ERR's top-heaviness is extreme.** With a top-graded document at rank 1, at most $1/2^{g_{\max}}$ of the score's range is left for everything below. That suits a need one document can meet, and it suits poorly a need for many documents; in the C/W/L terms above, ERR's reader has no target amount of relevant material.

## Terms used on this page

- **User model** (browsing model): a probability model of how a reader moves down a ranking, from which a measure is derived as an expected gain.
- **Position-based model**: a user model in which the chance of looking at a rank depends only on the rank.
- **Cascade model**: a user model in which the reader examines results from the top and stops at the first that satisfies them, so reaching a rank depends on the documents above it.
- **Persistence** ($p$): in RBP, the probability that the reader goes on after each result.
- **Residual**: in RBP, the most that unjudged documents and the unexamined tail could add to a score; $p^d$ plus the weights of unjudged ranks in the top $d$.
- **Satisfaction probability** ($R_i$): in ERR, the probability that the document at rank $i$ satisfies the reader, computed from its grade.
- **Stopping distribution** ($p_s(n)$): in Robertson's model, the probability that a user's need is met at the relevant document at rank $n$.
- **Conditional continuation probability** ($C(i)$): in the C/W/L frame, the probability that a reader who has inspected rank $i$ goes on to rank $i + 1$; with the weights $W(i)$ and last-rank probabilities $L(i)$ it describes a measure's reader.
- **Expected depth**: the expected number of documents a measure's reader inspects, $1/W(1)$.

## Worked problems

The problems below are posed on the rankings of this page and its neighbors. Each answer is asserted in `tools/experiments/eval_measures/user_models.py`.

**Problem 1 (RBP of the second worked query).** The second query of [[mean-average-precision|Mean Average Precision]] has relevant documents at ranks 2, 5 and 8 of ten judged results. Compute its RBP at $p = 0.8$ with its residual, and compare the ordering of the two worked queries under RBP and under average precision.

*Solution.* RBP is 0.284 with a residual of 0.107; both measures score the first query higher. The weights of ranks 2, 5 and 8 are $0.2 \times 0.8^1$, $0.2 \times 0.8^4$ and $0.2 \times 0.8^7$:

$$\mathrm{RBP} = 0.2 \times (0.800 + 0.410 + 0.210) = 0.2 \times 1.419 = 0.284.$$

All ten results are judged, so the residual is $0.8^{10} = 0.107$. The first query scores 0.427 and the second 0.284 under RBP, against 0.522 and 0.425 under AP. RBP separates them more. AP divides the second query's sum by its smaller $R = 3$, which raises its score; RBP makes no such adjustment, and sees only that the second ranking's first result is not relevant.

**Problem 2 (the residual as a judging budget).** A team will judge every run to a fixed depth and wants the residual of RBP to be at most 0.05. Find the depth required at $p = 0.5$, 0.8 and 0.95.

*Solution.* Depths 5, 14 and 59. The residual of a ranking judged to depth $d$ is $p^d$, so the condition is $d \ge \ln 0.05/\ln p$. At $p = 0.5$: $\ln 0.05/\ln 0.5 = 4.32$, so $d = 5$ ($0.5^5 = 0.031$, while $0.5^4 = 0.0625$ is too large). At $p = 0.8$: $13.4$, so $d = 14$ ($0.8^{14} = 0.044$). At $p = 0.95$: $58.4$, so $d = 59$ ($0.95^{59} = 0.048$). The depth grows roughly in proportion to the expected number of documents read, $1/(1 - p)$: 2, 5 and 20, because $-\ln p$ approaches $1 - p$ as $p$ approaches 1.

**Problem 3 (the ordering that maximizes ERR).** For the six judged documents of the graded example, with grades 3, 3, 2, 2, 1 and 0, find the ordering with the largest ERR and the one with the smallest, and prove that the first is the largest for any set of documents.

*Solution.* The descending order 3, 3, 2, 2, 1, 0 has the largest ERR, 0.933, and the ascending order the smallest, 0.289. The script confirms both over all 180 distinguishable orderings.

*Proof that sorting by grade is best.* Take any ranking and two adjacent ranks $r$ and $r + 1$ holding documents with stopping probabilities $a$ at rank $r$ and $b$ at rank $r + 1$, where $a < b$. Let $Q$ be the probability of reaching rank $r$. The two ranks contribute

$$Q\left(\frac{a}{r} + \frac{(1 - a)\,b}{r + 1}\right).$$

After exchanging the two documents they contribute $Q\left(\frac{b}{r} + \frac{(1 - b)\,a}{r + 1}\right)$. The difference, new minus old, is

$$Q\left(\frac{b - a}{r} - \frac{b - a}{r + 1}\right) = Q\,(b - a)\left(\frac{1}{r} - \frac{1}{r + 1}\right) \ge 0,$$

since the terms in $ab$ cancel. The probability of reaching rank $r + 2$ is $Q(1 - a)(1 - b)$ in both orders, so no later term changes, and no earlier term involves these documents. So moving a higher grade above a lower one never lowers ERR. Any ranking can be sorted into descending order by such exchanges, and therefore the descending order has the largest ERR. Run in the other direction, moving a lower grade above a higher one never raises ERR, and any ranking can be sorted into ascending order by such exchanges, so the ascending order has the smallest. The graded example's own ranking, 3, 2, 3, 0, 1, 2, scores 0.922, within 0.011 of the best, because its first document is already of the top grade.

**Problem 4 (the cost of two unjudged documents, for three readers).** With ranks 2 and 4 of the worked ranking unjudged, compute the base RBP and the residual at depth 10 for $p = 0.5$, 0.8 and 0.95, and say for which reader the missing judgments matter most relative to the tail.

*Solution.* The base values are those of the complete judgments, 0.643, 0.427 and 0.167, since the two documents were counted as nonrelevant before. The two unjudged ranks add $(1 - p)(p + p^3)$ to the residual:

| $p$ | Weight of ranks 2 and 4 | Tail $p^{10}$ | Residual |
|---|---|---|---|
| 0.5 | $0.5 \times (0.5 + 0.125) = 0.313$ | 0.001 | 0.313 |
| 0.8 | $0.2 \times (0.8 + 0.512) = 0.262$ | 0.107 | 0.370 |
| 0.95 | $0.05 \times (0.95 + 0.857) = 0.090$ | 0.599 | 0.689 |

For the impatient reader almost all of the uncertainty comes from the two unjudged documents, which stand where that reader reads; for the persistent reader most of it comes from the unexamined tail, and the two documents add little. Judging effort is best spent where the model's weight is: at the top for small $p$, and in depth for large $p$.

## A measure's parameter is a claim about its reader

Each measure this page derives is an expected gain under a stated rule for when the reader stops, and once the rule is written down, its consequences can be computed rather than argued. The persistence model makes RBP a lower bound with an exact residual, so a score can say how much of it the judgments leave open; the cascade makes a document's worth depend on what stands above it; and Robertson's stopping points show that average precision has a reader too, one who needs a uniformly random share of the relevant documents. What no formula supplies is the fit between the rule and the people who use a system. On the worked ranking the same ten results score 0.643, 0.427 or 0.167 depending on the persistence assumed, and on Cranfield the order of three models held under every measure here while BM25's lead over TF-IDF shrank from 0.018 to 0.002 as the reader grew more persistent. Choosing a measure is choosing whose experience it reports.

[[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] turns to the judgments these measures consume: who makes them, why pooling leaves most documents unjudged, and what that does to comparisons of systems, the problem the residual puts a number on. [[online-evaluation|Online Evaluation]] measures users directly, through clicks and interleaving, the kind of data from which a persistence or a satisfaction probability could be estimated. [[learning-from-clicks|Learning from Clicks]] uses click models of the kind behind ERR to correct logged clicks for position bias. [[significance-testing|Comparing Systems with Significance Tests]] asks when per-query differences such as BM25's 121 wins and 91 losses under RBP are more than chance.

## References

- Azzopardi, L., Mackenzie, J., and Moffat, A. (2021). ERR is not C/W/L: Exploring the relationship between expected reciprocal rank and other metrics. In *Proceedings of ICTIR 2021*, 231–237. Cited from Moffat, Mackenzie, Thomas and Azzopardi (2022).
- Azzopardi, L., Thomas, P., and Moffat, A. (2019). cwl_eval: An evaluation tool for information retrieval. In *Proceedings of SIGIR 2019* (4 pages).
- Chapelle, O., Metzler, D., Zhang, Y., and Grinspan, P. (2009). Expected reciprocal rank for graded relevance. In *Proceedings of CIKM 2009*, 621–630.
- Cooper, W. S. (1968). Expected search length: A single measure of retrieval effectiveness based on the weak ordering action of retrieval systems. *American Documentation*, 19(1), 30–41. Cited from Robertson (2008).
- Craswell, N., Zoeter, O., Taylor, M., and Ramsey, B. (2008). An experimental comparison of click position-bias models. In *Proceedings of WSDM 2008*, 87–94. Abstract only.
- Järvelin, K., and Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM Transactions on Information Systems*, 20(4), 422–446.
- Moffat, A., Bailey, P., Scholer, F., and Thomas, P. (2017). Incorporating user expectations and behavior into the measurement of search effectiveness. *ACM Transactions on Information Systems*, 35(3), article 24. Authors' accepted version; section numbers follow it.
- Moffat, A., Mackenzie, J., Thomas, P., and Azzopardi, L. (2022). A flexible framework for offline effectiveness metrics. In *Proceedings of SIGIR 2022* (10 pages).
- Moffat, A., Thomas, P., and Scholer, F. (2013). Users versus models: What observation tells us about effectiveness metrics. In *Proceedings of CIKM 2013*, 659–668. Cited from Moffat, Bailey, Scholer and Thomas (2017).
- Moffat, A., Webber, W., and Zobel, J. (2007). Strategic system comparisons via targeted relevance judgments. In *Proceedings of SIGIR 2007*, 375–382. Cited from Robertson (2008).
- Moffat, A., and Zobel, J. (2008). Rank-biased precision for measurement of retrieval effectiveness. *ACM Transactions on Information Systems*, 27(1), article 2.
- Robertson, S. (2008). A new interpretation of average precision. In *Proceedings of SIGIR 2008*, 689–690.
