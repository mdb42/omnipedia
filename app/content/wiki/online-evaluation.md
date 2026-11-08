---
title: Online Evaluation
summary: Evaluating retrieval systems with real users instead of fixed judgments. A/B tests and their metrics, what clicks and abandonment do and do not mean, interleaving with a worked team-draft example, evaluating from logged data, and how online and offline evaluation complement each other.
tags: information retrieval, evaluation, A/B testing, interleaving, clicks
topic: retrieval-evaluation
---

A [[test-collections|test collection]] measures a system against fixed judgments made by assessors. A search engine with millions of users can measure something closer to what it actually cares about: how real people respond to its results. If a new ranking function leads users to find what they want sooner and come back more often, it is better for those users, whatever the assessors would have said. **Online evaluation** compares systems by exposing them to live traffic and measuring behavior. It is how large search services and online stores decide whether to ship a change.

## A/B testing

The simplest design is the **controlled experiment**, or A/B test. Users are randomly assigned to two groups. The control group sees the current system, the treatment group sees the new one, and the groups' behavior is compared over days or weeks. Random assignment ensures that any difference in behavior beyond chance is caused by the change, the same logic as a clinical trial (Kohavi, Longbotham, Sommerfield, and Henne, 2009).

Typical metrics for search include:

- **Click rate**: the fraction of queries with at least one click on a result. (Click-through rate more often means clicks per result shown, and definitions vary.)
- **Time to first click**, and **rank of first click**: how quickly users find something worth opening.
- **Reformulation rate**: how often users immediately rewrite a query, a sign the first results failed.
- **Satisfied clicks**: clicks after which the user stays on the page for a while, often defined by a dwell time threshold such as 30 seconds, rather than returning at once. Fox and colleagues (2005) found dwell time and how a session ended to be among the best behavioral predictors of users' own satisfaction ratings.
- **Session and long-term metrics**: queries per session, sessions per user, and whether users come back.

A/B tests need large samples. Behavioral metrics are noisy, users differ greatly from one another, and the effect of a single ranking change is usually small, so detecting it reliably can take millions of queries.

## What behavior means

Behavior is evidence about relevance, but indirect and biased evidence:

- **Position bias.** Users click higher results more often regardless of their quality, as described in [[relevance|relevance]]. A raw click count largely measures where results were placed.
- **Snippet attraction.** A click shows that the snippet looked promising, not that the page was good. A misleading snippet attracts clicks and disappoints.
- **Good abandonment.** A query with no clicks may mean failure, or it may mean the answer was on the results page itself, in a snippet or an answer box. Li, Huffman, and Tokuda (2009) found such **good abandonment** to be common, especially on mobile devices. A metric that counts every no-click query as a failure penalizes systems for answering questions directly.
- **Metric gaming.** A change can raise a metric without helping users, for example by making snippets more enticing but less accurate. Metrics need guardrails, secondary metrics that would reveal such side effects.

Because of these effects, online metrics are chosen and validated carefully, often by checking that they agree with explicit user satisfaction ratings in smaller studies.

## Interleaving

A/B tests compare groups of users, so differences between users add noise. **Interleaving** compares two rankings within a single user's results page. For each query, the rankings from systems A and B are merged into one list shown to the user, and clicks on results contributed by each system are credited to that system. Each impression is a direct comparison by the same user on the same query, which removes most of the variation between users.

In **team-draft interleaving** (Radlinski, Kurup, and Joachims, 2008), the merge works like picking teams. In each round a coin flip decides which system picks first. Each system then adds its highest-ranked result that is not already in the merged list, and that result is credited to the system's team. For example, with the rankings Chapelle et al. (2012) use to illustrate the method:

```text
System A ranks:  a, b, c, d
System B ranks:  b, e, a, f
```

| Round | Coin flip | First pick | Second pick |
|---|---|---|---|
| 1 | A first | A adds *a* | B adds *b* |
| 2 | B first | B adds *e* | A adds *c* (its next result, *b*, is already shown) |
| 3 | A first | A adds *d* | B adds *f* (its next result, *a*, is already shown) |

The user sees *a, b, e, c, d, f*. If the user clicks *b* and *e*, both credited to B, then B wins this impression. Over many queries, the system that wins more impressions is preferred.

Because each comparison is made within one user's single interaction, interleaving is far more sensitive than an A/B test. Chapelle, Joachims, Radlinski, and Yue (2012) found that in most comparisons it needed one to two orders of magnitude fewer queries than click metrics measured on separate groups of users. Its limitation is that it gives only a preference between two rankers, not an absolute measurement of either. It also cannot compare changes that affect more than the ranking, such as a new page layout.

## Evaluating from logs

Running a live experiment for every idea is slow, and showing users a bad ranking has a cost. **Counterfactual evaluation** estimates how a new ranker would have performed using logs collected while a different system was serving. This requires that the old system randomized some of what it showed. Li, Chu, Langford, and Wang (2011) evaluated news recommendation by **replay**: from logs collected while articles were chosen at random, keep only the events in which the logged choice matches what the new policy would have chosen, and average the outcomes of those events. More general estimators reweight each logged outcome by the inverse of the probability that the old system showed it. **Click models**, probabilistic models of how users scan and click, separate the effect of position from the effect of relevance. They can turn logged clicks into estimated relevance judgments or simulate user behavior for offline evaluation (Chuklin, Markov, and de Rijke, 2015).

## Online and offline together

Online and offline evaluation answer different questions, and organizations that can run both use both. They do not always agree. User studies have found that improvements on batch measures do not always produce better performance on real search tasks (Hersh et al., 2000; Turpin and Hersh, 2001), the gap noted in [[relevance|relevance]].

| | Offline (test collections) | Online (live users) |
|---|---|---|
| Measures | Agreement with relevance judgments | User behavior |
| Speed | Minutes, repeatable at will | Days or weeks |
| Cost of a bad system | None | Real users see it |
| Sensitivity | Depends on judgments and topic count | Very high with interleaving |
| Reproducibility | Exact | Low: users and content change |
| Available to | Anyone with the collection | Only operators of large services |

A common practice uses offline evaluation to screen ideas cheaply and safely, then confirms the promising ones online before deploying them. Disagreements between the two are informative. They reveal either judgments that do not reflect what users value or online metrics that do not measure what they were meant to. Research outside large companies relies almost entirely on offline evaluation, which is one reason [[test-collections|test collections]] and the measures in this topic remain central to the field.

## References

- Chapelle, O., Joachims, T., Radlinski, F., and Yue, Y. (2012). Large-scale validation and analysis of interleaved search evaluation. *ACM Transactions on Information Systems*, 30(1), article 6.
- Chuklin, A., Markov, I., and de Rijke, M. (2015). *Click Models for Web Search*. Morgan & Claypool.
- Fox, S., Karnawat, K., Mydland, M., Dumais, S., and White, T. (2005). Evaluating implicit measures to improve web search. *ACM Transactions on Information Systems*, 23(2), 147–168.
- Hersh, W., Turpin, A., Price, S., Chan, B., Kraemer, D., Sacherek, L., and Olson, D. (2000). Do batch and user evaluations give the same results? In *Proceedings of SIGIR 2000*, 17–24.
- Kohavi, R., Longbotham, R., Sommerfield, D., and Henne, R. M. (2009). Controlled experiments on the web: Survey and practical guide. *Data Mining and Knowledge Discovery*, 18(1), 140–181.
- Li, J., Huffman, S., and Tokuda, A. (2009). Good abandonment in mobile and PC internet search. In *Proceedings of SIGIR 2009*, 43–50.
- Li, L., Chu, W., Langford, J., and Wang, X. (2011). Unbiased offline evaluation of contextual-bandit-based news article recommendation algorithms. In *Proceedings of WSDM 2011*, 297–306.
- Radlinski, F., Kurup, M., and Joachims, T. (2008). How does clickthrough data reflect retrieval quality? In *Proceedings of CIKM 2008*, 43–52.
- Turpin, A. H., and Hersh, W. (2001). Why batch and user evaluations do not give the same results. In *Proceedings of SIGIR 2001*, 225–231.
