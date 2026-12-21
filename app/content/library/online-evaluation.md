---
title: Online Evaluation
summary: Evaluating retrieval systems with live users instead of fixed judgments. A/B tests, the metrics they compare and whose satisfaction those metrics stand for, and how many users a test needs; why a click is a relative judgment, with position and trust bias measured by eye tracking and simulated on Cranfield; interleaving, from the problem it answered to the field evidence for it; team-draft interleaving traced through every coin flip with an interactive demo, a proof that a random click favors neither ranking, and a case where it prefers the worse ranking; where its sensitivity comes from; evaluating from randomized logs; and how online and offline evaluation divide the work.
tags: information retrieval, evaluation, A/B testing, interleaving, clicks
parent: retrieval-evaluation
---

An A/B test needs about $16\sigma^2/\Delta^2$ users per group to detect a difference $\Delta$ with 80 percent power at the 0.05 level: 38,400 for a one-point gain in a 40 percent click rate, or 37,824 by the exact formula. In a Cranfield simulation with examination probability $1/r$, clicks fall more than tenfold from rank 2 to rank 10 while relevance falls about fourfold. Team-draft interleaving merges two rankings so that a random click favors neither. On Yahoo!, balanced interleaving needed 17.8 to 379 times less data than the best click metric in five of six comparisons (Chapelle et al., 2012); in the site's simulation, team-draft needed 29,000 impressions against 79,000 when users differ. Limits: interleaving gives only a preference, and a shared document can make it prefer the worse ranking.

Whether stemming helps BM25 on the Cranfield collection was settled by assessors. On its 225 queries, BM25 with the [[porter-stemmer|Porter stemmer]] reaches a [[mean-average-precision|mean average precision]] of 0.307 and without it 0.282, and [[significance-testing|Comparing Systems with Significance Tests]] works out that an effect of this size needs about 158 judged topics to be detected reliably. A search service with many users has a second witness: what those users do with the results. Radlinski, Kurup, and Joachims (2008, §1) list what that evidence offers: it costs essentially nothing to collect, it arrives in real time, and it reflects the values of the users rather than of judges far removed from their context. It is also hard to read. Put in front of simulated users, the same stemmer comparison shows what clicks reveal about it and how many users they take.

**Online evaluation** compares systems by exposing them to live users and measuring what the users do. A [[test-collections|test collection]] measures a system against fixed judgments of relevance. Manning, Raghavan, and Schütze (2008, §8.6.2) call those judgments a proxy, used in part because the real objective, aggregate user happiness, is elusive to measure. Online evaluation measures behavior that comes closer to that objective, and pays for it with noise and bias that judgments do not have. Deploying variant versions of a system and recording measures of user satisfaction, they write, "is frequently used by web search engines" (§8.6.3).

This page assumes the paired tests and the sample-size formula of [[significance-testing|Comparing Systems with Significance Tests]], and the reading of clicks as relative judgments in [[relevance|Relevance]]. It is the home of the sample size of an A/B test on a click rate, of balanced and team-draft interleaving with the proof that team-draft is fair to a random click, and of the reweighting estimator for randomized logs. It follows Manning, Raghavan, and Schütze (2008, §§8.6.2 and 8.6.3), Kohavi, Longbotham, Sommerfield, and Henne (2009), Joachims (2002), Radlinski, Kurup, and Joachims (2008) and Chapelle, Joachims, Radlinski, and Yue (2012). [[randomized-experiments|Randomized Experiments]] reads A/B tests and interleaving as randomized designs.

## A/B tests: one change, two groups of users

In an A/B test, users are divided at random between the current system and a version with one change, and the two groups' behavior is compared. Manning, Raghavan, and Schütze (2008, §8.6.3) describe the usual form. Precisely one thing changes, and a small share of traffic ("say, 1–10% of users") goes at random to the variant. Measures such as how often people click the top result, or any result on the first page, are then compared between the groups. Kohavi, Longbotham, Sommerfield, and Henne (2009, abstract) write that controlled experiments "embody the best scientific design for establishing a causal relationship between changes and their influence on user-observable behavior". The reason is the random assignment: it leaves chance as the only other source of a difference between the groups, a guarantee that [[randomized-experiments|Randomized Experiments]] proves.

**Example (a ranking change that users settled).** Kohavi and colleagues (2009, §2.4) describe Behavior-Based Search at Amazon, which surfaced for a query the items that people who had searched for the same string went on to buy. For the query "24", which most people associated with the television show, the existing search returned CDs of 24 Italian songs, clothing for 24-month-old toddlers and a 24-inch towel bar; the new algorithm returned the show's DVDs and related books. It had no semantic understanding of the query, which the authors call its strength and its weakness: it also surfaced items without the query's words. A search for "Sony HD DVD Player" returned Toshiba players, because, the authors explain, Sony made Blu-ray players and not HD DVD players, and many people who searched for one bought a Toshiba. With arguments on both sides, Amazon ran a controlled experiment. The authors report that an Amazon talk in April 2006 disclosed that the feature increased revenue by 3 percent. The verdict came from what customers did, measured in a quantity that no test collection records.

### What an A/B test on search measures

A test compares the groups on behavioral metrics. Those used for search include the following; Radlinski, Kurup, and Joachims (2008, §4.1) tested several of them, or close variants, as measures of ranking quality.

- **Click rate**: the fraction of queries with at least one click on a result. Its complement is the **abandonment rate**. (Click-through rate more often means clicks per result shown, and definitions vary.)
- **Time to first click** and **rank of first click**: how quickly users find something worth opening.
- **Reformulation rate**: how often a query is followed by another query in the same session, read as a sign that the first results failed.
- **Satisfied clicks**: clicks after which the user stays on the result for a while rather than returning at once. Fox, Karnawat, Mydland, Dumais, and White (2005) collected more than 30 behavioral measures and explicit satisfaction ratings from 146 people at work over six weeks (§7). Their best models for individual pages combined clickthrough, the time spent on the clicked result, and how the user left the result or ended the session (abstract; §5).
- **Session and long-term metrics**: queries per session, sessions per user, and whether users come back.

Kohavi and colleagues (2009, §3.1) recommend agreeing in advance on a single **overall evaluation criterion**, possibly a weighted combination of several metrics, so that trade-offs are made once and not argued for each experiment. They add that a good criterion "should not be short-term focused (e.g., clicks)" and should include factors that predict long-term goals, such as repeat visits.

Which metric is right depends on whose satisfaction the system serves. Manning, Raghavan, and Schütze (2008, §8.6.2) give the cases. Web searchers are satisfied when they find what they want, and one indirect measure of that is whether they return to the same engine. Advertisers are also users, and are satisfied when people click through to their sites and buy. An online store can measure the time to purchase or the fraction of searchers who become buyers, and must decide whether it is the shopper's or the store owner's satisfaction it optimizes. For an intranet search engine the relevant metric is more likely to be productivity: how much time employees spend looking for what they need. The metrics differ because the people differ, and their interests need not coincide, which is why a choice has to be made.

### How many users?

A/B tests need large samples. Behavioral metrics are noisy, users differ greatly from one another, and the effect of a single ranking change on a metric is usually small. The calculation below puts numbers on this: detecting a change of 0.2 points in a 40 percent click rate takes nearly a million users in each group.

The calculation follows the same reasoning as the topic count in [[significance-testing|Comparing Systems with Significance Tests]], with users in place of topics. Suppose each user in a group of $n$ issues one query and either clicks (1) or does not (0), with probability $p$. One user's outcome has variance $\sigma^2 = p(1 - p)$, and the group's observed click rate has variance $\sigma^2/n$. The difference between the two groups' rates, the quantity tested, has variance $2\sigma^2/n$ when the groups are the same size.

1. **The test.** Declare a difference when the observed difference is more than $z_{1-\alpha/2}$ standard errors from zero: 1.96 for a two-sided test at $\alpha = 0.05$.
2. **The power.** If the true difference is $\Delta$, the observed difference is centered on $\Delta$. It clears the threshold with probability $1 - \beta$ when $\Delta$ sits $z_{1-\beta}$ standard errors beyond it, that is, when $\Delta = (z_{1-\alpha/2} + z_{1-\beta}) \sqrt{2\sigma^2/n}$. For 80% power, $z_{0.8} = 0.842$.
3. **Solve for $n$:**

$$n = \frac{2 (z_{1-\alpha/2} + z_{1-\beta})^2 \sigma^2}{\Delta^2} = \frac{2 (1.960 + 0.842)^2 \sigma^2}{\Delta^2} = \frac{15.7\, \sigma^2}{\Delta^2} \approx \frac{16\, \sigma^2}{\Delta^2}.$$

The last form is the rule of thumb Kohavi, Longbotham, Sommerfield, and Henne (2009, §3.2, equation 2) give for 95% confidence and 80% power, with $n$ the number of users in each group. They note that replacing 16 by 21 gives 90% power. In words: the users needed in each group are about sixteen times the variance of one user's outcome, divided by the square of the difference to be detected.

For a click rate of 40 percent, $\sigma^2 = 0.4 \times 0.6 = 0.24$. Detecting an improvement of one percentage point, to 41 percent, needs $16 \times 0.24/0.01^2 = 38{,}400$ users per group by the rule. The rule uses one variance for both groups and rounds 15.7 up to 16. The exact formula keeps the unrounded constant and each group's own variance, $p_0(1 - p_0)$ for the control and $p_1(1 - p_1)$ for the treatment, whose sum replaces $2\sigma^2$ (results rounded to the nearest whole user, here and in the table below):

$$n = \frac{(z_{1-\alpha/2} + z_{1-\beta})^2 \,\bigl(p_0(1 - p_0) + p_1(1 - p_1)\bigr)}{\Delta^2} = \frac{7.849 \times (0.2400 + 0.2419)}{0.01^2} = 37{,}824.$$

**Example (half the difference, four times the users).** Detecting a one-point gain needs about 38,000 users per group, and detecting a half-point gain needs about four times as many: 153,600 by the rule, 151,005 by the exact formula. The script `tools/experiments/online/online_examples.py` computes the table and checks it by simulation:

| Improvement to detect | Relative change | Users per group (exact) | Rule of thumb |
|---|---|---|---|
| 2 points (40% to 42%) | 5% | 9,489 | 9,600 |
| 1 point | 2.5% | 37,824 | 38,400 |
| 0.5 points | 1.25% | 151,005 | 153,600 |
| 0.2 points | 0.5% | 942,643 | 960,000 |

The required sample grows with the inverse square of the difference. Halving the difference to detect quadruples the users, and detecting a 0.2-point change takes nearly a million users in each group. A service with millions of users can therefore detect a change too small for a smaller service to see. The same formula says what else can be done: lower the variance. Kohavi and colleagues (2009, §3.2.1) give an example. Detecting a 5 percent change in revenue per user takes over 409,000 users, and a 5 percent change in the conversion rate under 122,000, because a 0-or-1 purchase varies less than the amount spent. [[power-analysis-for-evaluations|Power Analysis for Evaluations]] derives the same calculation for comparisons of language models, where both models answer the same questions and pairing reduces the variance.

The simulation confirms the design. In 30 runs of 2,000 experiments with 38,400 users per group and a true difference of one point, the test detected it in 80.5 percent of experiments (median; IQR 80.0 to 81.1). With no true difference it declared one in 5.0 percent (median), as designed.

{{figure: sample-sizes.svg | Left: users needed in each group of an A/B test to detect an improvement in a 40 percent click rate with 80 percent power at the 0.05 level. Notice that on log scales the line is straight with slope minus two: ten times smaller a difference needs a hundred times more users. Right: impressions needed for 80 percent power in a simulation comparing stemmed and unstemmed BM25 on Cranfield queries, by A/B test (solid) and by interleaving (hatched), for simulated users who all behave alike and for users who differ in how much they click.}}

The formula treats each user as one independent observation. Kohavi and colleagues (2009, §3.1) likewise assume independent units and prefer randomizing by user. Often the unit randomized is the user but the metric is computed per query. A user's queries are then correlated, and the variance must be computed per user, not per query, or the test will be overconfident; [[clustered-standard-errors|Clustered Standard Errors]] gives the variance that respects such grouping. The formula also assumes the test is run once, at the planned size: checking the result as users arrive and stopping at the first significant difference declares a difference that is not there far more often than 5 percent of the time ([[random-walks-and-martingales|Random Walks and Martingales]], section "Peeking at an A/B test, measured").

The formula assumes, finally, that the metric means what it is meant to. For clicks, that holds only in part.

## What a click means

A click is evidence about relevance, but relative evidence. Joachims (2002, §2.2) made the point with data from LASER, a search engine for a university department's web site. Three retrieval functions that subjective judgments found substantially different in quality had almost the same average rank of clicked results: 6.26, 6.18 and 6.04, each with two standard errors of about one rank (Table 1, data from an earlier study of LASER). His explanation is that users scan only the first few results and click the relatively most promising of them, whatever their absolute relevance. A click therefore cannot be read as a relevance judgment on an absolute scale. It can be read as a preference: a user who clicks the third result after passing over the second probably preferred the third. [[relevance|Relevance]] gives the rules Joachims and colleagues later built on this idea, such as "Click > Skip Above", and how well they agree with explicit judgments.

### Position and trust, measured by eye tracking

Joachims, Granka, Pan, Hembrooke, and Gay (2005) tested the absolute reading directly. Students searched with Google while an eye tracker recorded which result summaries they looked at. The summaries at ranks 1 and 2 were viewed almost equally often, yet the first was clicked substantially more (§4.1). In one condition the top two results were swapped before display, and users still favored whatever appeared first. Consider the searches in the swapped condition where the second summary had been judged more relevant and the user clicked exactly one of the top two: 10 of those 17 clicks went to the first, less relevant, summary (§5.2.1, Table 3). The authors call this **trust bias**: users rely on the engine's ordering as well as on what they read.

The same study found a second dependence, which the authors call **quality bias** (§5.2.2). When the ranking was reversed, putting worse results on top, users clicked summaries that were on average less relevant, and the average number of clicks per query fell from 0.80 to 0.64 (§5.1). A click therefore depends on what else was on the page. That is the trouble with any metric that counts clicks on one system at a time, and it is why the comparisons below put two systems on the same page.

Other effects separate a click from the quality of a result:

- **Snippet attraction.** A click shows that the summary looked promising, not that the page was good. Chapelle and colleagues (2012, §11.1) note that clicks mostly measure the user's expectation of relevance, formed from the summary, while assessors judge the page itself.
- **Good abandonment.** A query with no clicks may mean failure, or that the answer was on the results page itself. Li, Huffman, and Tokuda (2009), studying abandoned queries from PC and mobile search in three locales, report that such **good abandonment** makes up a significant share of abandoned queries, significantly higher on mobile than on PC (abstract). A metric that counts every no-click query as a failure penalizes a system for answering the question on the page.
- **Metrics that can be gamed.** A change can raise a metric without helping users, for example by making summaries more enticing but less accurate. This is one reason Kohavi and colleagues (2009, §3.1) advise against a short-term criterion such as clicks.

Fox and colleagues' study above is the usual kind of check on a behavioral metric: whether it agrees with users' own ratings of satisfaction, collected in a smaller study.

### Position bias, modeled and simulated

The effect of position can be written as a model with two factors. A user clicks a result only if they **examine** it, which depends on its position, and if it looks **attractive** once examined, which depends on the document:

$$P(\text{click at rank } r) = P(\text{examine rank } r) \times P(\text{attractive} \mid \text{document}).$$

This is the position-based model, one of the click models described in the section on logs below, and [[learning-from-clicks|Learning from Clicks]] gives its history and uses it to train rankers. To see what such a model does to click counts, a simulation on Cranfield (`tools/experiments/cranfield/interleaving_sim.py`) applies one to BM25's top ten for each of the 225 queries. It assumes an examination probability of $1/r$ at rank $r$, for illustration and without fitting any log. Attractiveness is 0.9 for documents of Cranfield grade 1 or 2, 0.6 for grade 3, 0.3 for grade 4, and 0.05 for nonrelevant documents.

{{figure: position-bias.svg | Bars: the share of Cranfield queries for which BM25's result at each rank is relevant. Line: the simulated share for which that result is clicked, under a model where users examine rank r with probability 1 over r. Notice that relevance falls off slowly with rank, from about 0.4 to 0.1, while clicks fall off much faster, from 0.26 to 0.01, so a click count mostly records position.}}

In the simulation, the fraction of relevant results falls by a factor of about four from rank 2 to rank 10, but simulated clicks fall by a factor of more than ten. (Rank 1 has fewer relevant results than rank 2 for a reason specific to Cranfield. For 91 of the queries, BM25's first result is the document each query marks with the code −1, possibly the paper the question was written from, which the judgments do not count as relevant; see [[test-collections|Test Collections and the Cranfield Paradigm]].) A raw click count would give the top result more than twenty times the clicks of the tenth, although the share of relevant results at the two ranks differs by a factor of three.

A metric built from clicks has to deal with the examination factor. It can model the factor and correct for it, the route [[learning-from-clicks|Learning from Clicks]] takes to train a ranker as well as to evaluate one. Or it can arrange the experiment so that the factor affects both systems equally, the route interleaving takes. Preferences read from clicks are also training data: [[ranking-svm|Ranking SVM]] learns from them, as Joachims (2002) proposed.

## Interleaving

An A/B test compares groups of users, so every difference between users adds noise, and its click metrics carry position, trust and quality bias. **Interleaving** compares two rankings within a single results page. For each query, the rankings from systems A and B are merged into one list shown to the user, and clicks on results contributed by each system are credited to that system. Each **impression**, one query from one user with its merged list, is a direct comparison by the same user on the same query.

### Why interleaving was needed

The problem interleaving answered was that absolute click metrics are slow to say anything. Radlinski, Kurup, and Joachims (2008) built a search engine for the arXiv.org e-print archive, which received about 700 queries a day (§3.2.1). From a hand-tuned ranking function they made worse versions whose order of quality was known by construction: one that ignored most fields and one that also shuffled its top eleven results, and, separately, two that swapped two or four of the top five results with lower ones (§3.1). Each version was shown to a sixth of the users for about a month. None of eight absolute metrics, including abandonment rate, reformulation rate, clicks per query and time to first click, reliably reflected the known order: no metric showed a significant difference in the expected direction for more than three of the six pairs (§4.3, Table 2). The abandonment rate and the time to first click of the same original ranking also differed significantly between data collected over the Christmas break and in February. The authors conjecture a change in user population and context, whose effect on some metrics "can be of similar magnitude" to the differences in ranking quality (§4.3).

The remedy came from sensory analysis, where a taster asked to compare two products directly gives more reliable answers than one asked to rate each on a scale (§5). Joachims (2002, §§5.1 and 5.3) had already used such a design to compare a learned ranking with Google, MSNSearch and a meta-search baseline: the two rankings were combined into one so that, read from the top, the list always contained almost equally many of each ranking's top results, making the clicks a blind comparison. This is **balanced interleaving**.

Balanced interleaving has a flaw when two rankings are nearly the same. It credits each click by comparing how deep in each original ranking the user must have read, and Radlinski and colleagues (2008, §5.2) give a case where that comparison is unfair. Take A = (a, b, c, d) and B = (b, c, d, a). Depending on a coin flip, the merged list is (a, b, c, d) or (b, a, c, d). In either list a user who clicks one result at random credits A only when the click is on *a*, and B otherwise: B wins three times in four although the user expressed no preference. Chapelle and colleagues (2012, §3.1) give the reason: every document except *a* is ranked higher by B, and the depth compared is the smallest that includes the click. (The three in four is this page's arithmetic from the paper's crediting rule, and `tools/experiments/online/online_examples.py` checks it for both coin outcomes.) The paper's answer was a new merge, **team-draft interleaving**. On arXiv both methods got the direction right for every pair, and 20 of the 24 comparisons, over both methods and two ways of counting, were significant at the 95 percent level and the other four at 90 percent (§5.4, Table 3). The authors found no substantial evidence that either method was better, and the flaw in balanced interleaving "was not an issue in practice" (§5.4).

### Team-draft interleaving

In team-draft interleaving (Radlinski, Kurup, and Joachims, 2008, §5.2), the merge works like picking teams for a game. In each round a coin flip decides which system picks first. Each system then adds its highest-ranked result that is not already in the merged list, and that result joins the system's team. Here is an example, with the first four results of the rankings Chapelle, Joachims, Radlinski, and Yue (2012, Figure 1) use to illustrate the method:

```text
System A ranks:  a, b, c, d
System B ranks:  b, e, a, f
```

| Round | Coin flip | First pick | Second pick |
|---|---|---|---|
| 1 | A first | A adds *a* | B adds *b* |
| 2 | B first | B adds *e* | A adds *c* (its next result, *b*, is already shown) |
| 3 | A first | A adds *d* | B adds *f* (its next result, *a*, is already shown) |

The user sees *a, b, e, c, d, f*. If the user clicks *b* and *e*, both on B's team, then B wins this impression. Over many queries, the system that wins more impressions is preferred, and a sign test on the wins says whether the preference is significant.

### Every coin sequence

The coin flips are what make the method fair. With three rounds there are only $2^3 = 8$ sequences, so they can all be listed (`tools/experiments/online/online_examples.py`). Subscripts show the team of each result:

| Coins (first picker in rounds 1, 2, 3) | Interleaved list |
|---|---|
| A A A | $a_A, b_B, c_A, e_B, d_A, f_B$ |
| A A B | $a_A, b_B, c_A, e_B, f_B, d_A$ |
| A B A | $a_A, b_B, e_B, c_A, d_A, f_B$ |
| A B B | $a_A, b_B, e_B, c_A, f_B, d_A$ |
| B A A | $b_B, a_A, c_A, e_B, d_A, f_B$ |
| B A B | $b_B, a_A, c_A, e_B, f_B, d_A$ |
| B B A | $b_B, a_A, e_B, c_A, d_A, f_B$ |
| B B B | $b_B, a_A, e_B, c_A, f_B, d_A$ |

Each list has probability 1/8. In this example the teams never change: *a*, *c* and *d* always belong to A, and *b*, *e* and *f* to B. Only the positions change, and that is the purpose of the coins. Within each round, each team's pick is equally likely to be shown first, so neither team's results are systematically placed higher.

Credit then depends only on which results are clicked. Clicks on *b* and *e* make B win under all eight sequences; a click on *a* alone makes A win; clicks on *a* and *e* are a tie.

**Example (a random click favors neither system).** A user who ignores the content and clicks one result at random from the top $k$ of a team-draft list credits each system with probability exactly 1/2, for any $k$. A user who ignores the content cannot create a preference. Chapelle and colleagues (2012, §3.2) give this as the property that distinguishes team-draft from balanced interleaving, which fails it on A = (a, b, c, d) and B = (b, c, d, a) (§3.1).

**Why it holds.** Suppose both systems still have unshown results in every round considered. Round $j$ fills positions $2j - 1$ and $2j$ of the merged list with one result from each team, and a fair coin, independent of everything else, decides which team's result takes the upper position.

- If $k$ is even, the top $k$ consists of $k/2$ complete rounds and holds exactly $k/2$ results of each team, whatever the coins. A uniformly random click lands on team A with probability $(k/2)/k = 1/2$.
- If $k = 2j - 1$ is odd, the top $k$ holds $j - 1$ complete rounds, with $j - 1$ results of each team, and the upper position of round $j$, which belongs to A with probability 1/2. The expected number of A's results is $j - 1 + 1/2 = k/2$, so again the click lands on team A with probability $(k/2)/k = 1/2$.

With a single click, the clicked result's team wins the impression, so each system wins with probability 1/2. The script confirms it by enumeration for the example's rankings at $k = 1$ to 6.

The same property has a cost that Radlinski and colleagues (2008, §5.4) point out: under team-draft, any impression with a single click produces a strict preference, even when the two rankings are identical. That does not move the expected outcome, but it can add variance when the rankings are very similar. The simulation below measures this.

{{demo: team-draft-interleaving | Step through team-draft interleaving one pick at a time. Choose who picks first in each round, or let a coin decide, then click results in the merged list to see which team gets the credit. "Simulate 1,000 users" plays the method against simulated users and compares the outcome with the exact probabilities.}}

Over an experiment, Chapelle and colleagues (2012, equation 4) summarize the outcomes as

$$\Delta_{AB} = \frac{\text{wins}(A) + \tfrac{1}{2}\,\text{ties}(A, B)}{\text{wins}(A) + \text{wins}(B) + \text{ties}(A, B)} - 0.5,$$

counting only impressions with at least one click. In words: the share of clicked impressions that A wins, with ties split evenly, minus one half. Their example (§3.1): if A wins 40 percent of those impressions, B 30 percent, and 30 percent are ties, $\Delta_{AB} = 0.40 + 0.15 - 0.5 = 0.05$, and A is preferred.

### A case where team-draft errs

Fairness to a random user does not guarantee the right answer for real ones. Chapelle and colleagues (2012, §3.2) construct an ambiguous query. Of its users, 49 percent want document *a*, 49 percent want *b*, and 2 percent want *c*, and each user clicks only the first result that satisfies them. Ranking $R_1 = (a, b, \dots)$ satisfies 98 percent of users in its top two; $R_2 = (b, c, \dots)$ satisfies 51 percent. Enumerating the first coin flip:

- If $R_1$ picks first, the list starts $a_1, b_2$: *b* goes to $R_2$, because $R_2$ picks it before $R_1$ reaches it.
- If $R_2$ picks first, it starts $b_2, a_1$.

Either way *a* is credited to $R_1$, and *b* and, in the next round, *c* to $R_2$. The 49 percent who want *a* vote for $R_1$. The 49 percent who want *b*, plus the 2 percent who want *c*, vote for $R_2$, which wins 51 percent of the comparisons although it serves users far worse. The authors note that $R_2$ also wins under balanced interleaving. The two rankings share a document that each places in its top two. The credit for it goes to whichever ranking claims it, not to the one that placed it best. The demo's third example reproduces this.

The authors do not conclude that such cases distort real evaluations. If such errors fall equally in both directions, they argue, they add noise but do not change which system wins more often; whether an interleaving method exists that is unbiased without assumptions is an open question (§3.2, §11.2).

### The evidence at scale

Chapelle and colleagues (2012) assembled the field evidence for interleaving: team-draft on the Bing web search engine, balanced interleaving on Yahoo! web search, and both on arXiv. Four findings bear on its use.

- **Agreement with judgments.** Both methods agreed with expert relevance judgments whenever both outcomes were statistically significant (§5.4). On Yahoo!, the size of $\Delta_{AB}$ had a correlation of 0.69 with the difference in DCG@5 across six pairs of rankers, against at most 0.43 for any absolute click metric (§6.2, Table VIII).
- **Data needed.** On Yahoo!, compared with Clicks@1, the absolute metric that agreed with the judgments on every pair, balanced interleaving needed 17.8 to 379.1 times less data for five of the six pairs, and 0.69 times as much, that is more, for the sixth (§7.1, Table X). For one pair it reached a consistent preference in about an hour of traffic, against slightly more than a day for the separate buckets (§7.1, Figure 6). The authors summarize interleaving as needing "approximately 1–2 orders of magnitude less data than absolute metrics" (§12).
- **A click against a judgment.** On Bing, about ten interleaved queries with clicks gave the evaluation power of one judged query, a relation they call unclear across other collections and user populations (§8.2).
- **Why.** The authors conjecture two reasons for the sensitivity: interleaving is a paired test, paired on both queries and users, and it elicits a preference between two alternatives directly (§7.2). They mark this as a conjecture.

Two limits follow from the design. Interleaving gives a preference between two rankings, not a measurement of either. And it assumes that a ranking's value is the sum of clicks on its individual documents, so it is unclear how to evaluate a property of the whole list, such as diversity, or results not presented as a linear ranking (§11.2). Chapelle and colleagues add a third: interleaving needs an observable action, so it ignores the value of results that answer without a click (§11.2), the good abandonment of the section on clicks.

### Where the sensitivity comes from, simulated

The click simulation on Cranfield can test the authors' first conjecture where the truth is known. System A is BM25 with stemming and B is BM25 without it, the comparison of [[significance-testing|Comparing Systems with Significance Tests]], where A is better on the judgments (MAP 0.307 against 0.282). Each simulated impression is a random query and a user who clicks under the position-based model with examination probability $1/r$ and the attractiveness values of the position-bias simulation. The A/B test sends half the impressions to each system and compares clicks per query with a t-test. Interleaving shows every impression a team-draft list of the two top tens, and a sign test asks whether A wins more impressions than B.

For each design the script estimates the mean and variance of its per-impression statistic from 400,000 impressions. It computes the impressions needed for 80 percent power at 0.05 with the formula from the A/B section. It then checks by simulating experiments of that size: in 30 runs of 100 experiments, the median power came out between 0.78 and 0.81 across the designs, and the median false-positive rate with two identical systems between 0.04 and 0.05.

**Example (users who differ hurt the A/B test, not interleaving).** Suppose users differ in how much they click: some click almost everything they examine, others very little. In the simulation, the A/B test suffered from that variation and interleaving did not:

| Simulated users | A/B test | Interleaving | Ratio |
|---|---|---|---|
| All alike | 44,000 impressions (IQR 40,000 to 49,000) | 36,000 (33,000 to 41,000) | 1.2 |
| Differ in how much they click | 79,000 (71,000 to 94,000) | 29,000 (26,000 to 34,000) | 2.7 |

The figures are medians over 30 repetitions of the estimate, rounded to the nearest thousand, with interquartile ranges. In the first row the ranges overlap, so the advantage there is small and uncertain; in the second they are far apart.

In the second row each user's click probabilities are multiplied by a factor drawn from a gamma distribution with mean 1 and variance 2. That variation inflates the variance of clicks per query and nearly doubles the A/B test's requirement. Interleaving's requirement did not grow: its median fell from 36,000 to 29,000, with overlapping ranges. A user who clicks a lot does so on both systems' results within the same list, and the comparison is made inside that list. This is the pairing on users that Chapelle and colleagues conjecture, seen in a case built to show it.

With identical users, interleaving gains little here, for a reason specific to these two systems. They return the same top document for 68 percent of queries. When that shared document is clicked, the credit goes to whichever team the coin let claim it, adding noise rather than information: the variance Radlinski and colleagues warned of for similar rankings. In 56 percent of the impressions with identical users, and 71 percent with users who differ, neither team won, because the user clicked nothing or the clicks split evenly.

In the simulation, then, the size of interleaving's advantage depended on how much users differed and on how much the two rankings shared. The simulation is not a substitute for the field evidence; it shows a mechanism under assumed clicking behavior.

## Evaluating from logs

Both designs need live traffic for every idea tested, and showing users a bad ranking has a cost. Li, Chu, Langford, and Wang (2011, abstract) call offline evaluation critical "for protecting online user experiences". **Counterfactual evaluation** estimates how a new system would have performed from logs collected while a different system was serving. It requires that the old system randomized some of what it showed.

- **Replay.** Li and colleagues (2011, §§3.1 and 4.1) evaluated news recommendation on the Yahoo! Front Page from logs collected while the shown article was chosen uniformly at random. They keep only the logged events in which the random choice matches what the new policy would have chosen, and average the outcomes of those events. Because the logged choice was uniform among $K$ articles, each event is kept with probability exactly $1/K$, independent of everything else, so the kept events look as if the new policy had chosen them. They note that the method extends to any randomized logging policy by rejection sampling, at a cost in data (§3).
- **Reweighting.** More general estimators reweight each logged outcome by the inverse of the probability that the old system showed it. The formula and the reason it works are given below.
- **Click models.** Probabilistic models of how users scan and click, such as the position-based model (examine, then find attractive) and the cascade model of [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics]], separate the effect of position from the effect of relevance. They can turn logged clicks into estimated relevance judgments or simulate user behavior for offline evaluation. [[learning-from-clicks|Learning from Clicks]] gives their history.

**The reweighting estimator.** An outcome that the old system showed rarely stands for many occasions on which the new system would have shown it, so it is counted that many times. Suppose that on each of $n$ logged occasions the old system chose an action $a_i$ (a result, or a ranking) at random, with a known probability $p_i > 0$ of choosing the one it did, and observed an outcome $r_i$, such as a click. A new deterministic policy would choose $\pi_i$ on that occasion. The estimate of the new policy's mean outcome is

$$\hat{V} = \frac{1}{n} \sum_{i=1}^{n} \frac{r_i \cdot [a_i = \pi_i]}{p_i},$$

where $[a_i = \pi_i]$ is 1 when the logged action is the one the new policy would have taken and 0 otherwise. This is the Horvitz–Thompson estimator for sampling with unequal probabilities, whose home is [[survey-weights|Survey Weights and the Horvitz–Thompson Estimator]].

It is unbiased, and the proof is one line per occasion. Fix an occasion, and let $q(a)$ be the old system's probability of choosing action $a$ and $\mu(a)$ the expected outcome when $a$ is shown. The term's expectation is a sum over the actions the old system might have chosen:

$$\sum_{a} q(a) \cdot \frac{\mu(a)\,[a = \pi]}{q(a)} = \mu(\pi),$$

because only the term $a = \pi$ survives and its $q(\pi)$ cancels. That is the expected outcome under the new policy. The condition is $q(\pi) > 0$: the old system must have had some chance of doing whatever the new one would do. Replay is the special case in which the old system chose uniformly among $K$ actions: every $p_i$ is $1/K$, and the estimate is $K/n$ times the sum of the outcomes over the matching events. Replay divides that sum by the number of matching events instead, which is $n/K$ on average.

The price of unbiasedness is variance: a rarely shown action that matches gets a large weight $1/p_i$, so the estimate can swing on a few events. The size of the effect follows from the same sum. Write $m_2(a)$ for the expected squared outcome when $a$ is shown. One term's second moment is

$$\sum_{a} q(a) \cdot \frac{m_2(a)\,[a = \pi]}{q(a)^2} = \frac{m_2(\pi)}{q(\pi)},$$

so its variance is $m_2(\pi)/q(\pi) - \mu(\pi)^2$, and the variance of the estimate over $n$ independent occasions with the same probabilities is that divided by $n$. For a click, the outcome is 0 or 1, so $m_2(\pi) = \mu(\pi)$ and the variance of a term is $\mu(\pi)/q(\pi) - \mu(\pi)^2$. It grows as $1/q(\pi)$: halving the chance that the old system showed what the new one would show roughly doubles the number of logged events needed. In Problem 4 below it is $0.5/0.2 - 0.25 = 2.25$.

## Online and offline evaluation compared

Online and offline evaluation answer different questions, and they do not always agree. Manning, Raghavan, and Schütze (2008, §8.8) summarize a series of user studies by Hersh, Turpin and colleagues: improvements in effectiveness measured in batch experiments "do not always translate into an improved system for users" (Hersh et al., 2000; Turpin and Hersh, 2001), the gap that [[relevance|Relevance]] describes. The comparison below is the site's summary of this page and [[test-collections|Test Collections and the Cranfield Paradigm]].

| | Offline (test collections) | Online (live users) |
|---|---|---|
| Measures | Agreement with relevance judgments | User behavior |
| Speed | Minutes, repeatable at will | Hours to weeks, depending on traffic and design |
| Cost of a bad system | None | Real users see it |
| Sample needed | Judged topics: about 158 for the stemmer's effect | Users or impressions: thousands to a million in the examples here |
| Reproducibility | Exact | Low: users and content change |
| Available to | Anyone with the collection | Anyone operating a system with users |

Disagreements between the two can reveal judgments that do not reflect what users value as well as online metrics that do not measure what they were meant to. Chapelle and colleagues (2012, §11.1) give examples of the first kind from web search. For the query "adobe", the company's home page is usually considered the most relevant result, while most users click the link to download Acrobat Reader; for "bank of america", most users prefer the online banking page and editors tend to rate the home page more relevant. They conclude that expert judgments "should not necessarily be considered as ground truth" for relevance. Radlinski and colleagues' arXiv study gives one of the second kind: the same ranking's abandonment rate and time to first click differed significantly between the Christmas break and February, which the authors conjecture reflects a change in user population (2008, §4.3). The two methods also differ in who can use them. Radlinski and colleagues conclude that absolute metrics need substantially more data, "making them unsuitable for low-volume search applications like desktop search, personalized Web search, and intranet search" (§4.3), while both interleaving methods gave the right direction at arXiv's volume of about 700 queries a day (§§3.2.1 and 5.4). A researcher without a live system has only the offline methods, which is one reason [[test-collections|test collections]] and the measures built on them remain the field's shared instrument.

## Terms used on this page

- **A/B test** (controlled experiment): users randomly assigned to the current system or a version with one change, and the groups' behavior compared.
- **Overall evaluation criterion**: the single metric, possibly a weighted combination, on which an experiment is decided (Kohavi et al., 2009).
- **Click rate, abandonment rate**: the fraction of queries with at least one click, and with none. **Good abandonment**: a query with no click because the results page itself answered it.
- **Examination, attractiveness**: the two factors of the position-based model of a click. **Position bias**: more clicks on higher results whatever their quality. **Trust bias**: users' reliance on the engine's order. **Quality bias**: clicks that depend on the quality of the whole ranking.
- **Impression**: one query from one user, with the list shown.
- **Interleaving**: merging two rankings into one list and crediting clicks to the ranking that contributed each result. **Balanced interleaving**: the merge of Joachims (2002), credited by how deep in each ranking the user read. **Team-draft interleaving**: the merge of Radlinski, Kurup, and Joachims (2008), in which rankings pick results in turns decided by coin flips. **$\Delta_{AB}$**: the share of clicked impressions A wins, ties split, minus one half.
- **Counterfactual evaluation**: estimating a new system's performance from logs of another. **Replay**: keeping the logged events where a random choice matched the new policy. **Reweighting** (inverse propensity, Horvitz–Thompson): dividing each logged outcome by the probability that it was shown.

## Worked problems

The problems below are posed on this article's formulas and methods. Their numbers are recomputed and asserted in the "Reference pass" block of `tools/experiments/online/online_examples.py`.

**Problem 1 (a rarer click).** A service's click rate is 20 percent. Find the number of users per group needed to detect an improvement of one percentage point with 80 percent power at the 0.05 level, by the rule of thumb and by the exact formula, and compare with the 40 percent case.

*Solution.* 25,600 by the rule and 25,580 by the exact formula, two thirds of what the 40 percent case needs. The variance of one user's outcome is $\sigma^2 = 0.2 \times 0.8 = 0.16$, so the rule gives $16 \times 0.16/0.01^2 = 25{,}600$. The exact formula uses both groups' variances, $0.2 \times 0.8 = 0.1600$ and $0.21 \times 0.79 = 0.1659$:

$$n = \frac{7.849 \times (0.1600 + 0.1659)}{0.01^2} = 25{,}579.5 \approx 25{,}580.$$

The same absolute difference is easier to detect at 20 percent than at 40 percent because the variance $p(1 - p)$ is smaller: $0.16/0.24 = 2/3$. Relative to the click rate, though, one point is a 5 percent change at 20 percent and a 2.5 percent change at 40 percent, so the comparison is of unequal relative effects.

**Problem 2 (two rankings with the same first result).** System A ranks $a, b, c, d$ and system B ranks $a, c, d, e$. Enumerate the team-draft lists of length four over the two coin flips. Then find, for a user who clicks only $a$ and for a user who clicks only $c$, the probability that each system wins the impression.

*Solution.* A click on $a$ credits each system with probability 1/2, and a click on $c$ credits B with probability 3/4. The four coin sequences, with the team of each result as a subscript:

| Coins (first picker in rounds 1, 2) | Interleaved list |
|---|---|
| A A | $a_A, c_B, b_A, d_B$ |
| A B | $a_A, c_B, d_B, b_A$ |
| B A | $a_B, b_A, c_A, d_B$ |
| B B | $a_B, b_A, c_B, d_A$ |

In round 1, whichever system picks first takes $a$. The other then adds its best result not yet shown: $c$ for B, $b$ for A. In round 2 with A first after "A A", A adds $b$ and B adds $d$. After "B A", A's best unshown result is $c$, so $c$ joins team A, and B adds $d$. After "B B", B adds $c$, and A, whose $a$, $b$ and $c$ are all shown, adds $d$.

Unlike the article's main example, the teams here depend on the coins. Document $a$, which both systems rank first, belongs to whoever won the first flip, so a click on it says nothing about either system: 1/2 each. Document $c$ belongs to B in three of the four sequences and to A in one, so a click on it credits B with probability 3/4. That is reasonable, since B ranks $c$ second and A third, but in the sequence "B A" the credit goes to A. This is the noise that shared documents add, which the Cranfield simulation measured: when the shared top document is clicked, the credit is a coin flip.

**Problem 3 (summarizing an interleaving experiment).** Of 1,000 impressions with at least one click, A wins 450, B wins 380 and 170 are ties. Compute $\Delta_{AB}$, and test whether A wins more often than B.

*Solution.* $\Delta_{AB} = 0.035$, and the preference for A is significant at 0.05 ($p = 0.017$). By the formula, $\Delta_{AB} = (450 + 85)/1000 - 0.5 = 0.035$. For the test, each impression is one paired comparison of the two systems, so the [[significance-testing|sign test]] applies: drop the 170 ties, leaving 830 decided impressions with 450 wins for A. Under the null hypothesis the number of wins is binomial with 830 trials and probability 1/2, with mean 415 and standard deviation $\sqrt{830}/2 = 14.4$. The exact two-sided p-value is 0.017. The normal approximation with a continuity correction gives $z = (449.5 - 415)/14.4 = 2.40$, and nearly the same p-value.

**Problem 4 (reweighting a log).** An old system showed result $x$ with probability 0.8 and result $y$ with probability 0.2, at random. Users click $x$ with probability 0.3 and $y$ with probability 0.5. Find the click rate in the log, the expected value of the reweighting estimate for the policy "always show $y$", and the variance of one term of that estimate.

*Solution.* The log's click rate is 0.34, the estimate's expectation is 0.5, and one term has variance 2.25. The log mixes the two results: $0.8 \times 0.3 + 0.2 \times 0.5 = 0.34$, which is the value of the old system and not of either result. For the policy "always $y$", a logged event contributes $r/0.2$ when $y$ was shown and 0 otherwise. Its expectation is $0.2 \times 0.5/0.2 = 0.5$, the true click rate of $y$, as the proof above requires. A term equals $1/0.2 = 5$ with probability $0.2 \times 0.5 = 0.1$ and 0 otherwise, so its mean square is $25 \times 0.1 = 2.5$ and its variance is $2.5 - 0.5^2 = 2.25$. Had $y$ always been shown, a term would be a plain click indicator with variance $0.5 \times 0.5 = 0.25$. The log is worth one ninth as much per event for this question, because only a fifth of it concerns $y$ and those events carry a weight of five. In a simulated log of 200,000 events (seed 0) the estimate came to 0.502.

## Behavior is evidence where the design cancels the rest

What users do is evidence about a system to the extent that the design cancels the other causes of what they do, or a model accounts for them under its assumptions. Random assignment makes the two groups of an A/B test alike except by chance, at a price of tens of thousands to a million users for small effects on a click rate. Interleaving puts both rankings before the same user on the same query, and in team-draft coin flips remove position from the credit. On Yahoo! traffic, balanced interleaving needed 17.8 to 379 times less data than Clicks@1, the best click metric, for five of six pairs of rankers (Chapelle et al., 2012, Table X). A randomized log lets past behavior answer a question about a system that never ran. In each case the design cancels exactly what it was built to cancel and no more: team-draft is fair to a user who clicks at random, not to users whose intents meet a document both rankings share, and reweighting is unbiased only where the old system had some chance of doing what the new one would.

[[learning-from-clicks|Learning from Clicks]] turns the examination model and the reweighting into a way to train and evaluate a ranker from logged clicks, and measures the propensities by swapping results. [[randomized-experiments|Randomized Experiments]] proves what random assignment guarantees and reads both designs as randomized experiments with different estimands. [[power-analysis-for-evaluations|Power Analysis for Evaluations]] carries the sample-size calculation to paired comparisons of language models. [[implementing-evaluation-measures|Implementing Evaluation Measures]] returns to offline evaluation, the method open to everyone: the file formats, a tested implementation, and the places where correct implementations still disagree.

## References

- Chapelle, O., Joachims, T., Radlinski, F., and Yue, Y. (2012). Large-scale validation and analysis of interleaved search evaluation. *ACM Transactions on Information Systems*, 30(1), article 6. https://doi.org/10.1145/2094072.2094078
- Fox, S., Karnawat, K., Mydland, M., Dumais, S., and White, T. (2005). Evaluating implicit measures to improve web search. *ACM Transactions on Information Systems*, 23(2), 147–168.
- Hersh, W., Turpin, A., Price, S., Chan, B., Kraemer, D., Sacherek, L., and Olson, D. (2000). Do batch and user evaluations give the same results? In *Proceedings of SIGIR 2000*, 17–24. Cited from Manning et al. (2008, §8.8).
- Joachims, T. (2002). Optimizing search engines using clickthrough data. In *Proceedings of KDD 2002*, 133–142.
- Joachims, T., Granka, L., Pan, B., Hembrooke, H., and Gay, G. (2005). Accurately interpreting clickthrough data as implicit feedback. In *Proceedings of SIGIR 2005*, 154–161.
- Kohavi, R., Longbotham, R., Sommerfield, D., and Henne, R. M. (2009). Controlled experiments on the web: Survey and practical guide. *Data Mining and Knowledge Discovery*, 18(1), 140–181.
- Li, J., Huffman, S., and Tokuda, A. (2009). Good abandonment in mobile and PC internet search. In *Proceedings of SIGIR 2009*, 43–50. Abstract only.
- Li, L., Chu, W., Langford, J., and Wang, X. (2011). Unbiased offline evaluation of contextual-bandit-based news article recommendation algorithms. In *Proceedings of WSDM 2011*, 297–306. Authors' preprint (arXiv:1003.5956v2).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 8.6.2, 8.6.3 and 8.8. Cambridge University Press. Free online edition (2009).
- Radlinski, F., Kurup, M., and Joachims, T. (2008). How does clickthrough data reflect retrieval quality? In *Proceedings of CIKM 2008*, 43–52.
- Turpin, A. H., and Hersh, W. (2001). Why batch and user evaluations do not give the same results. In *Proceedings of SIGIR 2001*, 225–231. Cited from Manning et al. (2008, §8.8).
