---
title: Test Collections and the Cranfield Paradigm
summary: The standard apparatus for evaluating retrieval systems. Documents, information needs expressed as topics, and relevance judgments; the major collections from Cranfield to TREC, CLEF, NTCIR, and MS MARCO; and the rules for using a collection without fooling oneself.
tags: information retrieval, evaluation, test collections, TREC
topic: retrieval-evaluation
---

Suppose a new stemmer is proposed, and the question is whether it improves retrieval. Trying it on a few queries and looking at the results is not enough: a few queries prove little, and the next person to try it will choose different ones. A fair comparison needs the same documents, the same information needs, and the same judgments of which documents satisfy each need, fixed in advance and shared by everyone. That combination is a **test collection**. Comparing systems by running them against test collections is called the **Cranfield paradigm**, after the experiments in which Cyril Cleverdon introduced it, run from the late 1950s to the mid-1960s (Cleverdon, 1967; see [[history-of-information-retrieval|the history]]).

This article describes what a test collection contains, surveys the collections that shaped the field, and sets out the rules for using one fairly. The articles that follow define the measures computed from it.

## The three components

A test collection has three parts (Manning, Raghavan, and Schütze, 2008, §8.1):

1. **A document collection.** A fixed set of documents, from a few thousand abstracts to hundreds of millions of web pages.
2. **A set of information needs.** Each need is written out in full, not just as a query. Fifty is a common minimum, for reasons explained in [[significance-testing|significance testing]].
3. **Relevance judgments.** For each need, a judgment of whether each document, or each judged document, is relevant. The judgments are usually binary, relevant or not, and sometimes graded on a small scale. In TREC terminology the judgment file is the **qrels**, for query relevance judgments.

### Needs, not queries

Relevance is judged against the information need, not the query. Manning, Raghavan, and Schütze give the example of the need

> Information on whether drinking red wine is more effective at reducing your risk of heart attacks than white wine.

expressed as the Boolean query `wine AND red AND white AND heart AND attack AND effective`. A document that contains all six words but discusses, say, the effect of heart attacks on wine sales, is not relevant, because it does not address the need. A document that compares the effects of red and white wine on cardiovascular risk without using the word *effective* is relevant. Judging against the need is what makes a test collection measure whether a system finds useful documents, rather than whether it matches words.

For this reason TREC writes each information need as a structured **topic** with three fields:

- a **title**: a few words, like a typical query;
- a **description**: one sentence stating the need;
- a **narrative**: a paragraph saying exactly what counts as relevant and what does not.

Systems may be run with only the title, to imitate short user queries, or with the description too. The assessors always judge against the narrative.

## Major collections

| Collection | Contents | Notes |
|---|---|---|
| Cranfield | 1,398 abstracts of aerodynamics articles, 225 queries | Judged exhaustively for every query and document. Too small for modern use, but the origin of the method. |
| TREC ad hoc | About 1.89 million documents, mostly newswire, with 450 topics over TREC 1–8 | The workhorse of the 1990s. Judged by pooling. |
| GOV2 | About 25 million pages from U.S. government websites | Used in TREC's Terabyte track to test retrieval at web scale. |
| CLEF | Collections in many European languages | Emphasis on cross-language and multilingual retrieval. |
| NTCIR | Collections in Japanese, Chinese, and Korean | East Asian languages and cross-language retrieval. |
| Reuters-21578, RCV1 | Newswire stories with topic categories | Used mainly for [[text-classification|text classification]]. |
| MS MARCO | About 8.8 million web passages and about one million real Bing queries | Shallow judgments, typically one relevant passage per query. Used to train and test neural rankers. |

Sizes are from Manning, Raghavan, and Schütze (2008, §8.2), except MS MARCO (Bajaj et al., 2016).

The collections illustrate a trade-off between **depth** and **breadth** of judgment. Cranfield judged every document for every query, which is possible only for a small collection. TREC judged a pool of the top-ranked documents from many systems for each of about fifty topics a year (Voorhees and Harman, 2005), described in [[relevance-judgments|relevance judgments, pooling, and agreement]]. MS MARCO judged very few documents for each of a very large number of queries, enough to train learned rankers, which need many queries. Shallow judgments make it unsafe to treat unjudged documents as nonrelevant, which shapes the measures used with such collections.

## Using a collection fairly

A test collection is a shared instrument, and it can be misused in ways that inflate results without anyone intending it.

**Separate development from testing.** Every retrieval method has parameters: BM25's $k_1$ and $b$, the slope of pivoted normalization, the number of feedback terms. If they are tuned on the same topics on which results are reported, the reported score measures how well the method fits those topics, not how well it will perform on new ones. The standard practice is to tune on a **development** set of topics and report results on a separate **test** set (Manning, Raghavan, and Schütze, 2008, §8.1), ideally used once.

**Beware repeated reuse.** Even with that discipline, a research community that tests hundreds of ideas on the same collection will eventually find some that work there by chance. Results that hold across several collections are more trustworthy than a large gain on one.

**Report per-query results, not only averages.** Systems differ far more across queries than between each other, and an average can hide a method that helps a few queries greatly and harms many slightly. [[significance-testing|Significance tests]] use the per-query results.

**Check for unjudged documents.** A collection judged by pooling has judgments only for the documents that its original systems retrieved. A new system may retrieve relevant documents that nobody judged, and standard measures count them as nonrelevant. Reporting how many of a new system's top documents are unjudged reveals whether this is happening.

## What a test collection measures

A test collection measures how well a system ranks documents against fixed judgments of topical relevance, averaged over a set of needs. That is a simplified version of what users care about, as [[relevance|relevance]] explains. It leaves out how fast results arrive, how well snippets help, whether the user's need changed during the session, and whether the user was satisfied. Manning, Raghavan, and Schütze (2008, §8.6) call the true goal **user utility**, and relevance judgments a proxy for it. The proxy has served the field well. Methods that improve scores on test collections have generally improved real systems, though, as noted in [[relevance|relevance]], user studies show the correspondence is imperfect. Complementary methods that measure behavior directly are covered in [[online-evaluation|online evaluation]].

## References

- Bajaj, P., Campos, D., Craswell, N., et al. (2016). MS MARCO: A human generated machine reading comprehension dataset. arXiv:1611.09268 (version 3, 2018).
- Cleverdon, C. W. (1967). The Cranfield tests on index language devices. *Aslib Proceedings*, 19(6), 173–194.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 8.1, 8.2, and 8.6. Cambridge University Press.
- Voorhees, E. M., and Harman, D. K. (Eds.) (2005). *TREC: Experiment and Evaluation in Information Retrieval*. MIT Press.
