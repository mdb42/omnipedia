---
title: Relevance Judgments, Pooling, and Agreement
summary: Where the judgments in a test collection come from. Assessors and their instructions, pooling to make judging feasible and the biases it introduces, measures for incomplete judgments, the kappa statistic with a worked example, and crowdsourced and model-generated judgments.
tags: information retrieval, evaluation, relevance judgments, pooling, kappa
topic: retrieval-evaluation
---

Every measure in this topic is computed against **relevance judgments**: someone's decision, for a given information need, about which documents are relevant. The judgments are the most expensive part of a [[test-collections|test collection]] and the most fragile. A collection of a million documents and fifty topics would require fifty million decisions to judge exhaustively. At a few seconds each, that would take a single assessor decades. And as [[relevance|relevance]] explains, two careful assessors judging the same documents often disagree. This article covers how collections cope with both problems: pooling to reduce the number of judgments, and agreement statistics to measure how much the judgments can be trusted.

## Who judges, and how

In TREC, each topic is usually written by the assessor who later judges it, so that the person deciding relevance is the person whose need the topic describes. Assessors judge each document against the topic's narrative, which states what counts as relevant (see [[test-collections|test collections]]). They see documents one at a time, typically without knowing which system retrieved them or how highly, so that their judgments are not influenced by the systems being compared.

Judgments are usually binary. Graded judgments, which [[ndcg|nDCG]] is designed to use, cost more, since assessors must also decide how relevant each document is, and agreement between assessors is lower for fine distinctions.

## Pooling

Exhaustive judging is impossible for a large collection, but most documents are obviously nonrelevant to any given topic. **Pooling** judges only the documents some system found worth ranking highly. For each topic:

1. Collect the rankings submitted by all participating systems.
2. Take the top $k$ documents from each ranking, typically $k = 100$ in TREC's ad hoc tracks.
3. Judge the union of those documents, the **pool**.
4. Treat every document outside the pool as nonrelevant.

Pools overlap heavily, since good systems tend to find the same documents, so a pool is much smaller than the number of systems times $k$. With three systems contributing their top five documents,

```text
System A: 3, 7, 12, 5, 9
System B: 7, 3, 15, 22, 5
System C: 12, 40, 3, 7, 18
```

the pool is {3, 5, 7, 9, 12, 15, 18, 22, 40}: nine documents to judge instead of fifteen. With dozens of systems and $k = 100$, a TREC pool typically held on the order of a thousand or two documents per topic, out of hundreds of thousands or millions.

### Is pooling reliable?

Pooling misses relevant documents that no participating system ranked highly, and it treats them as nonrelevant. Zobel (1998) estimated that TREC pools missed a substantial fraction of relevant documents for many topics. He also found that the comparisons between systems remained reliable. Measured recall was therefore overestimated for every system, but the missing documents rarely changed which system ranked above which. For systems that took part in building the pool, pooled judgments support comparison well.

Two risks remain:

- **Reusability.** A new system, built after the pool, may retrieve relevant documents nobody judged, and it will be scored as if they were nonrelevant. The more different the new system is from the original participants, the more it is underestimated. Neural rankers evaluated on collections pooled from older term-matching systems are a contemporary example.
- **Bias at scale.** In very large collections, pools can be dominated by documents that contain the topic's title words, because most systems rank such documents highly. Relevant documents that use other vocabulary are then underrepresented. Buckley, Dimmick, Soboroff, and Voorhees (2007) found this bias in pools for large collections and showed it can distort comparisons.

### Measures for incomplete judgments

When many retrieved documents are unjudged, measures can avoid treating them as nonrelevant. **bpref** (Buckley and Voorhees, 2004) scores a ranking using only the judged documents, counting how often judged nonrelevant documents are ranked above judged relevant ones. **Inferred average precision** (Yilmaz and Aslam, 2006) estimates average precision from a random sample of the pool rather than the whole pool, which makes judging cheaper and gives unbiased estimates. A simpler safeguard, recommended in [[test-collections|test collections]], is to report the fraction of each system's top results that is unjudged.

## Measuring agreement

If judgments depend on the judge, their reliability can be measured by having two assessors judge the same documents and comparing the results. Simple percentage agreement is misleading, because two judges who both mark nearly everything nonrelevant will agree most of the time by chance. The **kappa statistic** corrects for chance:

$$\kappa = \frac{P(A) - P(E)}{1 - P(E)},$$

where $P(A)$ is the proportion of documents on which the judges agree and $P(E)$ is the proportion on which they would agree by chance, given how often each says "relevant". Kappa is 1 for perfect agreement, 0 for agreement no better than chance, and negative for systematic disagreement.

### A worked example

Manning, Raghavan, and Schütze (2008, §8.5) give the judgments of two assessors on 400 documents:

| | Judge 2: relevant | Judge 2: nonrelevant | Total |
|---|---|---|---|
| **Judge 1: relevant** | 300 | 20 | 320 |
| **Judge 1: nonrelevant** | 10 | 70 | 80 |
| **Total** | 310 | 90 | 400 |

The judges agree on $300 + 70 = 370$ documents, so $P(A) = 370/400 = 0.925$.

For chance agreement, the textbook pools the two judges' marginals. Of the 800 judgments made in total, $320 + 310 = 630$ were "relevant", so $P(\text{relevant}) = 630/800 = 0.7875$ and $P(\text{nonrelevant}) = 0.2125$. Two independent judges with those rates would agree with probability

$$P(E) = 0.7875^2 + 0.2125^2 = 0.6653.$$

Then

$$\kappa = \frac{0.925 - 0.6653}{1 - 0.6653} = 0.776.$$

The judges agreed on 92.5 percent of documents, but much of that is expected from chance, because both judged most documents relevant. Kappa reports the agreement beyond chance. Manning, Raghavan, and Schütze describe values above 0.8 as good agreement, 0.67 to 0.8 as fair, and below 0.67 as a dubious basis for evaluation. By that scale this pair's agreement is fair. They note that agreement on TREC and similar collections has generally fallen in the fair range. (A common variant, Cohen's kappa, computes chance agreement from each judge's own rates rather than pooled rates. The two give similar values when the judges' rates are similar.)

As [[relevance|relevance]] describes, Voorhees (2000) found that substituting one assessor's judgments for another's changed systems' scores substantially but rarely changed the order of systems. Moderate agreement is enough for comparative evaluation, which is what test collections are for.

## Cheaper judges

Since judgments are the bottleneck, cheaper sources have been studied extensively.

**Crowdsourcing** hires many non-expert workers through online platforms to judge documents, usually with several workers per document and quality checks such as documents with known answers. Alonso, Rose, and Stewart (2008) showed that crowdsourced judgments could be collected quickly and cheaply, with quality adequate for many purposes when aggregated across workers.

**Large language models** are the most recent candidate. Given a topic and a document, a model can be prompted to produce a relevance grade. Thomas, Spielman, Craswell, and Mitra (2024) reported that carefully prompted models produced judgments that agreed with searchers' own preferences about as well as human annotators did, and Faggioli and colleagues (2023) examined the opportunities and risks. The central risk is circularity. If the systems being evaluated are themselves built on language models, judgments from a similar model may favor them for reasons unrelated to relevance. Model-generated judgments are therefore usually validated against a sample of human judgments before they are trusted.

## References

- Alonso, O., Rose, D. E., and Stewart, B. (2008). Crowdsourcing for relevance evaluation. *SIGIR Forum*, 42(2), 9–15.
- Buckley, C., Dimmick, D., Soboroff, I., and Voorhees, E. (2007). Bias and the limits of pooling for large collections. *Information Retrieval*, 10(6), 491–508.
- Buckley, C., and Voorhees, E. M. (2004). Retrieval evaluation with incomplete information. In *Proceedings of SIGIR 2004*, 25–32.
- Faggioli, G., Dietz, L., Clarke, C. L. A., et al. (2023). Perspectives on large language models for relevance judgment. In *Proceedings of ICTIR 2023*, 39–50.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 8.5. Cambridge University Press.
- Thomas, P., Spielman, S., Craswell, N., and Mitra, B. (2024). Large language models can accurately predict searcher preferences. In *Proceedings of SIGIR 2024*, 1930–1940.
- Voorhees, E. M. (2000). Variations in relevance judgments and the measurement of retrieval effectiveness. *Information Processing and Management*, 36(5), 697–716.
- Yilmaz, E., and Aslam, J. A. (2006). Estimating average precision with incomplete and imperfect judgments. In *Proceedings of CIKM 2006*, 102–111.
- Zobel, J. (1998). How reliable are the results of large-scale information retrieval experiments? In *Proceedings of SIGIR 1998*, 307–314.
