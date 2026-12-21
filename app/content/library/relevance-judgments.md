---
title: Relevance Judgments, Pooling, and Agreement
summary: Where a test collection's judgments come from and how far they can be trusted. Pooling, simulated on Cranfield with twelve runs; Zobel's leave-one-out test and the title-word bias found at TREC 2005; bpref, condensed lists and inferred AP worked on one ranking with two unjudged documents; the kappa statistic derived, worked on Manning, Raghavan and Schütze's two assessors and on rare relevance; a simulated second assessor whose disagreements are random or favor one run; crowdsourced and model-generated judgments; four worked problems.
tags: information retrieval, evaluation, relevance judgments, pooling, kappa
parent: retrieval-evaluation
---

Pooling judges only the union of many runs' top $k$; the rest count as nonrelevant. On Cranfield, with twelve runs, a depth-100 pool judges a fifth of the collection and finds 80% of the relevant documents. Pooled scores are inflated (BM25's MAP rises from 0.307 to 0.438 at depth 10), but the pool's own systems swap only one of 66 pairs ($\tau = 0.97$), much as Zobel (1998) found at TREC. Kappa, agreement beyond chance, is 0.776 for Manning, Raghavan and Schütze's example but 0.36 at the same 92.5% raw agreement when relevance is rare. A simulated second assessor moves MAP by about a third yet swaps a median 3 of 66 system pairs. Limits: one small collection; systems unlike the pool's, or an assessor favoring one, can be misranked.

Cranfield was judged in full. Each of its 1,400 abstracts was judged against each of its 225 queries, 315,000 decisions, so every Cranfield score on this site is computed against a judgment for every document. TREC could not work that way. For the 50 topics of the TREC-8 ad hoc track, 129 participating systems produced pools of more than 86,000 documents to judge, which took more than 700 assessor hours at a cost of about USD 15,000 (Faggioli et al., 2023, §1, note 1). Judging every document instead is out of reach: a collection of a million documents with fifty topics needs fifty million decisions, which at three seconds each is about 41,700 hours, more than twenty years of full-time work for one assessor at 2,000 hours a year. The running ranking of [[mean-average-precision|Mean Average Precision]] shows why judgments must reach beyond what one system retrieved. Its relevant documents sit at ranks 1, 3, 6 and 9, yet its recall is computed out of five: someone knew of a fifth relevant document that the system never retrieved.

Every measure of retrieval effectiveness is computed against **relevance judgments**: someone's decisions, for a written information need, about which documents are relevant. They are the most expensive part of a [[test-collections|test collection]] to produce (Buckley et al., 2007, §1), and they are imperfect in two ways that this page measures. Large collections are judged only in part, by **pooling**, so some relevant documents are never seen. And the judges disagree with one another, as [[relevance|Relevance]] documents, so the judgments that are made depend on who made them. Both imperfections change scores. Whether they change which system wins is the question that matters for comparison.

This page assumes [[test-collections|Test Collections and the Cranfield Paradigm]], which describes TREC's topics and how pooling came to replace complete judging, and [[relevance|Relevance]], which reports the studies of assessor disagreement; the measures are those of [[mean-average-precision|Mean Average Precision]]. It is the home of the pooling simulation on Cranfield, of the measures for incomplete judgments (bpref, condensed lists and inferred average precision), of the derivation of the kappa statistic, and of the simulated change of assessor. It follows Manning, Raghavan and Schütze (2008, §8.5) and the original papers: Zobel (1998), Buckley and Voorhees (2004), Buckley, Dimmick, Soboroff and Voorhees (2007) and Voorhees's presentation of her assessor study (1998).

## Who judges, and against what

TREC tried to have each topic judged by the assessor who wrote it, and its assessors judged every pooled document against the topic's narrative, with the documents sorted so that their ranks could not sway the judgment; [[test-collections|Test Collections and the Cranfield Paradigm]] gives the procedure. Voorhees's slides on her assessor study state the arrangement in one line: "Human assessors create topics and do relevance judging" (1998, slide 5). Alonso, Rose and Stewart (2008, p. 9) name the second thing that made TREC's scale possible, besides pooling: a large number of professional assessors, retired intelligence analysts, paid with funds from the sponsoring agencies.

Most of these judgments are binary. Manning, Raghavan and Schütze (2008, §8.5) give one reason: human agreement on even a binary judgment is "quite modest", which they take as a reason not to ask the builders of a test set for finer labels. [[ndcg|Discounted Cumulative Gain and nDCG]] uses graded judgments where a collection has them, as Cranfield does.

Careful judging of one document is affordable. Judging every document for every topic is not, so the first decision is which documents to judge at all.

## Pooling: judge only what some system ranked highly

**Pooling** judges, for each topic, only the documents that some system placed near the top of its ranking. The bet is that a relevant document will be ranked highly by at least one of many different systems: with enough systems and a deep enough pool, Zobel (1998, p. 309) writes, "there is some likelihood that most of the relevant documents will be found", and the method is perceived as fair because each system contributes the same number of documents. For each topic:

1. Collect the rankings submitted by the participating systems.
2. Take the top $k$ documents of each ranking, the **pool depth** $k$.
3. Judge the union of those documents, the **pool**.
4. Treat every document outside the pool as nonrelevant.

The rankings usually come from the systems to be evaluated, and the pool may also take in other sources, such as the results of Boolean keyword searches or documents found by expert searchers working interactively (Manning, Raghavan and Schütze, 2008, §8.5). Here are three systems, each contributing its top five documents:

```text
System A: 3, 7, 12, 5, 9
System B: 7, 3, 15, 22, 5
System C: 12, 40, 3, 7, 18
```

**Example (fifteen proposals, nine judgments).** The three systems propose fifteen documents, and the assessor must judge nine. The pool is {3, 5, 7, 9, 12, 15, 18, 22, 40}. Different systems rank many of the same documents highly, so a pool is much smaller than the number of systems times $k$. At TREC, pools of between 1,000 and 2,000 documents per topic were drawn from several dozen runs, for collections averaging about 800,000 documents (Buckley and Voorhees, 2004, §1, p. 25).

### Pooling simulated on Cranfield

How much a pool finds can be measured on Cranfield, because its judgments cover every document for every query ([[test-collections|Test Collections and the Cranfield Paradigm]] describes how they were made). The script `tools/experiments/cranfield/pooling.py` runs twelve systems over the 225 queries, chosen to differ the way the participants of a TREC track differ:

- BM25 with several parameter settings, with and without stemming and stop-word removal;
- TF-IDF cosine with and without stemming;
- query likelihood with Dirichlet smoothing, with and without stemming;
- the binary independence model;
- two deliberately weak systems: coordination-level matching (the number of query terms a document contains) and raw term-frequency sums.

Their MAP on the full judgments ranges from 0.311 down to 0.029. For each depth $k$, the pool for a query is the union of the twelve top-$k$ lists, and a relevant document counts as found if it is in the pool. The table gives, for each depth, the pool's size and what it finds, beside what the best single run finds in its own top $k$:

| Depth $k$ | Documents to judge per query | Share of 12 × $k$ | Share of the collection | Relevant documents found | Best single run alone |
|---|---|---|---|---|---|
| 1 | 3.8 | 32% | 0.3% | 11% | 5% |
| 5 | 17.8 | 30% | 1.3% | 34% | 23% |
| 10 | 33.7 | 28% | 2.4% | 45% | 34% |
| 20 | 63.8 | 27% | 4.6% | 56% | 46% |
| 50 | 148.4 | 25% | 10.6% | 70% | 60% |
| 100 | 277.1 | 23% | 19.8% | 80% | 71% |

{{figure: pool-depth.svg | Left: the share of Cranfield's 1,612 relevant query-document pairs that a pool contains, against pool depth, for the union of twelve runs and for the best single run on its own. Notice that the pool always finds more, and that neither curve levels off by depth 200. Right: the number of documents per query that the pool requires judging, against the 12 times k that would be needed if the runs never overlapped. Overlap cuts the work to about a quarter.}}

Three results stand out.

- **Overlap is heavy.** Twelve runs to depth 100 propose 1,200 documents per query, but only 277 are distinct, because the systems agree on most of what they rank highly.
- **Pooling beats any one system.** At every depth the script measures, from 1 to 200, the union finds between 6 and 11 percentage points more of the relevant documents than the best run's list of the same depth. Different systems miss different relevant documents.
- **The pool is far from complete at practical depths.** At depth 100 it judges a fifth of the collection and still misses a fifth of the relevant documents. Sixteen relevant pairs were not in any run's top 1,000.

Cranfield's queries are long and its documents are short abstracts, so the exact numbers do not transfer to TREC. The lesson does: a pool is a sample of the relevant documents, not a census. Zobel (1998, pp. 307 and 314) reached the same conclusion for TREC's pools, estimating that at best 50 to 70 percent of the relevant documents had been found.

## Whether pooled judgments can be trusted

A pool that misses relevant documents gets every system's score wrong. The scores matter less than the comparisons, and whether a pool distorts comparisons went unstudied until TREC built large collections and made them available (Buckley et al., 2007, §2). Zobel (1998, p. 307) named the risks: a fixed-depth pool could favor a "new" system that is a simple combination of two successful ones, and, if recall is measured, could "discriminate against a method that is based on novel principles". There was early evidence for the second. In the first years of TREC, Zobel and colleagues had tested a passage-retrieval method against the previous year's judgments and found it ranking highly documents that appeared relevant but that no official run had retrieved (Zobel, 1998, p. 311).

### Zobel's leave-one-out test

Zobel's test asks what would have happened to a system had it not contributed to the pool. Form the pool from all runs, remove the documents that only the chosen run contributed, and score that run against the reduced judgments; the difference from its official score measures how much contributing helped it (Zobel, 1998, p. 311). On TREC-5, with pools and measurement to depth 100, the average improvement from contributing was 0.5 percent and the largest, setting aside the poorest systems, 3.5 percent. The effect grew where many relevant documents lay outside the pool and where pools were shallow: 7 percent on average over the ten queries with the most relevant documents, 2.2 percent overall on TREC-3 and 19 percent on its ten fullest queries, and 2.3 percent on TREC-5 and 14 percent on TREC-3 with pools only 10 deep. Zobel concluded that the TREC methodology was "reasonably reliable, particularly for queries with smaller numbers of answers", that existing judgments could be used to evaluate new methods, and that such evaluations "should consider the number of unjudged documents being fetched", since a new method's performance "is probably being underestimated". He had begun, he writes, "expecting to discover that the TREC strategies might be seriously flawed" (p. 313).

The same paper found the other half of the picture. Scores measured against a pool overestimate recall, because relevant documents outside the pool vanish from its denominator; by extrapolating how many new relevant documents each extra level of depth brought in, Zobel estimated that a pool of depth 200 on TREC-5 would have found 32 percent more relevant documents than the depth-100 pool (p. 311).

### Scores rise, the order holds: the test on Cranfield

The Cranfield simulation can repeat both findings, because its complete judgments say what the right answer is. Comparing two orderings of systems needs a statistic. **Kendall's $\tau$** (developed in [[correlation-coefficients|Correlation: Pearson, Spearman and Kendall]]) takes every pair of systems, $\binom{12}{2} = 66$ pairs for twelve systems, and calls a pair concordant if both orderings put the same system first and discordant otherwise. Then

$$\tau = \frac{\text{concordant pairs} - \text{discordant pairs}}{\text{all pairs}}.$$

It is 1 for identical orderings and $-1$ for reversed ones. With no ties, each discordant pair out of 66 lowers it by $2/66 \approx 0.03$, so with $s$ discordant pairs $\tau = (66 - 2s)/66$. One swap gives $64/66 = 0.97$, two give 0.94, three give 0.91, four give 0.88, and the value 0.42 that appears below corresponds to 19 discordant pairs, $28/66$. Buckley and Voorhees (2004, §2) report the convention of earlier work in retrieval: orderings with $\tau$ above 0.9 are treated as equivalent, and below 0.8 as noticeably different.

**Scores rise, the order holds.** Judge every system against the depth-10 pool of all twelve runs, with unpooled documents counted as nonrelevant. Every system's MAP rises: BM25's goes from 0.307 to 0.438. The pool's missing relevant documents drop out of the denominator of recall, the overestimate Zobel described. Yet the ordering of the twelve systems has $\tau = 0.97$ against the true ordering (one swapped pair), and 1.0 at depth 20.

**Leave-one-out.** Removing each system's unique documents from the depth-10 pool before scoring it changed MAP by at most 0.0065, for the weakest run, raw term-frequency sums, which contributed the most documents nobody else retrieved (from 0.0411 to 0.0346). One system lost a place at depth 10 (BM25 with $k_1 = 3$, by 0.0022 in MAP), and none moved at depths 20 or 50.

### A system unlike the pool is underrated

Leave-one-out is mild here because each of the twelve has relatives among the others, which Buckley and colleagues (2007, §2) note as a limit of the test: if all runs come from similar systems, it cannot detect a bias they share. The risk appears when the pool comes from one family. In the next experiment only the four stemmed BM25 variants built the depth-10 pool, and the other eight were scored against it as if they were later systems. The table gives each system's true MAP, its MAP against the BM25 pool, the share of its top ten that the pool never judged, and its rank under both:

| System | True MAP | MAP against the BM25 pool | Top 10 unjudged | Rank: true → pool |
|---|---|---|---|---|
| BM25 $k_1 = 3$ (in pool) | 0.311 | 0.467 | 0% | 1 → 1 |
| BM25 (in pool) | 0.307 | 0.463 | 0% | 2 → 3 |
| BM25, stop words kept (in pool) | 0.306 | 0.464 | 0% | 3 → 2 |
| TF-IDF | 0.294 | 0.438 | 13% | 4 → 4 |
| BM25 unstemmed | 0.282 | 0.420 | 21% | 5 → 5 |
| Query likelihood | 0.277 | 0.419 | 16% | 6 → 6 |
| TF-IDF unstemmed | 0.274 | 0.398 | 29% | 7 → 8 |
| BM25 $b = 0$ (in pool) | 0.271 | 0.407 | 0% | 8 → 7 |
| Query likelihood unstemmed | 0.255 | 0.377 | 32% | 9 → 9 |
| BIM | 0.220 | 0.323 | 23% | 10 → 10 |
| Coordination | 0.172 | 0.258 | 38% | 11 → 11 |
| Raw TF | 0.029 | 0.037 | 88% | 12 → 12 |

The pool found 39 percent of the relevant documents. BM25 with $b = 0$, a member, is truly worse than unstemmed TF-IDF, an outsider, but the pool ranks it higher. Overall $\tau = 0.94$ (two swapped pairs); with a depth-5 pool it falls to 0.88.

The unjudged column is the warning sign that Zobel advised evaluators to consider and that [[test-collections|Test Collections and the Cranfield Paradigm]] lists among the rules for fair use. The members have no unjudged documents in their top ten, while the outsiders have 13 to 38 percent, and the weakest 88 percent. A system with a third of its top ten unjudged is being scored partly on a guess. Cranfield's runs are all variations on term matching, so the bias here is small, two swaps. How large it becomes for a system that retrieves by other means was not measured on Cranfield; Buckley and Voorhees (2004, §6) leave the same question open for their own measure, noting that "a sufficiently novel good system" might retrieve documents for different reasons than the pool's contributors did.

The question is live for dense retrievers scored on pools built by term matching. [[evaluating-embedding-models|Evaluating Embedding Models]] reports the BEIR authors' measurement on TREC-COVID: 6.4 percent of BM25's top ten had never been judged, against 31.8 percent for one dense retriever, and judging the missing documents raised the dense retrievers' scores. This site met the same problem in its own search evaluation. Its first topical judgments covered only the top 20 of its own lexical ranker, and against them, with unjudged pages counted as not relevant, that ranker led two dense encoders by more than 0.11 in nDCG@10, with 98 percent of its top tens judged against 61 percent of theirs ([[evaluating-embedding-models|Evaluating Embedding Models]]). [[dense-passage-retrieval|Dense Passage Retrieval]] explains why those judgments could not rank the two kinds of system. When [[hybrid-retrieval|Hybrid Retrieval]] widened the pool to the top 20 of three rankers, on the site's 60 topical queries the dense ranker alone was not distinguishable from the lexical one, and the fusion of the two was ahead of both.

### When the pool is small for the collection

Zobel's test found TREC's pools sound for the collections of the 1990s. The next warning came from one run. The TREC 2005 HARD and robust tracks built a collection, which Buckley, Dimmick, Soboroff and Voorhees (2007, §3.1) call the AQUAINT collection, from 50 older topics and a new set of news articles, with pools from 50 runs. One of those runs, sab05ror1, was a routing run: its queries were the 250 terms that occurred most often in the topics' relevant documents in the older collection, with weights tuned there, rather than words from the topic statements. It put 2,750 documents into the pools (50 topics to depth 55), and 405 of them were relevant documents that no other run had contributed. No run in the major ad hoc collections had ever contributed so high a share of unique relevant documents, and runs with many unique relevant documents had usually been manual runs or the best runs, while this one was of average effectiveness. Under the leave-one-out test its MAP fell from 0.266 to 0.202, a difference of 23 percent, the largest of any pool run (§3.2).

The explanation lay in the topics' title words. Systems that behave reasonably rank documents containing the title words first; the routing run did not use them. The documents it retrieved contained title words much less often than the other runs' did (a measure of title-word occurrence of 0.388 against an average of 0.600), and its unique relevant documents less often than the judged relevant set as a whole (0.530 against 0.719). The authors conclude that the 49 other runs had filled the pools with relevant documents containing title words, crowding out relevant documents that lacked them, so that the judgments were biased toward title words (§4). They argue that the cause is the size of the pool relative to the collection, since a pool of fixed size is an ever smaller sample as the document set grows, and that collections built in the same way on the much larger GOV2 document set are likely to show the same bias (abstract and §5).

## Measures for incomplete judgments

The usual measures cannot tell a document judged nonrelevant from one that was never judged. Buckley and Voorhees (2004) asked what happens to the comparison of systems when judgments become much less complete than TREC's, as they must for much larger or changing collections. They removed judgments at random from three TREC collections, keeping smaller and smaller fractions, and compared each measure's ranking of systems with its ranking under the full judgments (§4, pp. 28–29). They conclude that the usual measures are "not robust to substantially incomplete relevance judgments" (abstract). Their new measure, in the variant bpref-10 described below, kept $\tau$ above 0.9 until only half the judgments remained on their noisiest collection (TREC-10), and until a quarter remained on TREC-8; precision at 10, after an initial drop, stayed level and was slightly ahead of bpref-10 at 40 percent and below on TREC-10 (p. 29). The stability, they explain, comes from depending only on the relative ranks of judged relevant and judged nonrelevant documents: adding unjudged documents to a collection cannot change the score. Several devices avoid treating unjudged documents as simply nonrelevant:

- **bpref** (Buckley and Voorhees, 2004) scores a ranking using only the judged documents, by how often judged nonrelevant documents are ranked above judged relevant ones.
- **Condensed lists** (Sakai, 2007) remove the unjudged documents from the ranking and apply an ordinary measure to what is left.
- **Inferred average precision** (Yilmaz and Aslam, 2006) estimates average precision from a uniform random sample of the pool rather than the whole pool.
- **Rank-biased precision** reports, with each score, a residual: the most that the unjudged documents could add. [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] derives it, and gives 0.427 with a residual of 0.370 for the case worked below at $p = 0.8$.
- A simpler safeguard, following Zobel's advice to consider the number of unjudged documents a system fetches (1998, p. 311) and recommended in [[test-collections|Test Collections and the Cranfield Paradigm]], is to report the fraction of each system's top results that is unjudged.

The first three are worked below on the running ranking, in the situation that [[implementing-evaluation-measures|Implementing Evaluation Measures]] also uses: the documents at ranks 2 and 4 were never judged. The ten results then read R, ?, R, ?, N, R, N, N, R, N, where R is judged relevant, N judged nonrelevant and ? unjudged, and a fifth relevant document was not retrieved. The numbers are computed in `tools/experiments/eval_measures/worked_examples.py`.

### bpref

bpref counts, for each relevant document retrieved, the judged nonrelevant documents ranked above it, and scores the ranking by how small those counts are, ignoring unjudged documents altogether. Buckley and Voorhees define it for a topic with $R$ relevant documents as

$$\text{bpref} = \frac{1}{R} \sum_{r} \left(1 - \frac{\lvert n \text{ ranked higher than } r \rvert}{R}\right),$$

where $r$ is a relevant document and $n$ is a member of the first $R$ judged nonrelevant documents as retrieved by the system (2004, §2, p. 27). The sum has a term for each relevant document the system retrieved; a relevant document that was not retrieved adds nothing but still counts in the $1/R$. Restricting $n$ to the first $R$ judged nonrelevant documents keeps each term between 0 and 1.

With complete judgments the ten results read R, N, R, N, N, R, N, N, R, N and $R = 5$. Six nonrelevant documents are retrieved, and the first five of them are at ranks 2, 4, 5, 7 and 8. The table gives, for each relevant document, the count and its term:

| Relevant document at rank | Of the first five nonrelevant, ranked above it | Term $1 - \text{count}/5$ |
|---|---|---|
| 1 | 0 | 1.0 |
| 3 | 1 (rank 2) | 0.8 |
| 6 | 3 (ranks 2, 4, 5) | 0.4 |
| 9 | 5 (ranks 2, 4, 5, 7, 8) | 0.0 |
| not retrieved | | 0 |

So $\text{bpref} = (1.0 + 0.8 + 0.4 + 0.0)/5 = 0.44$, against an average precision of 0.522 for the same ranking.

Now leave ranks 2 and 4 unjudged. Only four judged nonrelevant documents remain, at ranks 5, 7, 8 and 10, fewer than $R$, so all four are used. The relevant documents at ranks 1 and 3 have none of them above, the one at rank 6 has one (rank 5), and the one at rank 9 has three (ranks 5, 7, 8):

$$\text{bpref} = \frac{1 + 1 + (1 - 1/5) + (1 - 3/5) + 0}{5} = \frac{3.2}{5} = 0.64.$$

Average precision with the unjudged documents counted as nonrelevant is still 0.522, because it cannot tell an unjudged document from a judged nonrelevant one. bpref moved from 0.44 to 0.64, because two documents that it had counted against the ranking are no longer evidence of anything. Neither behavior is right in itself. The two unjudged documents are in fact nonrelevant in this example, so here AP's assumption happens to be correct and bpref's score rose for lack of information. Had they been relevant, the true AP would be 0.786 (with $R = 7$ and relevant documents at ranks 1, 2, 3, 4, 6 and 9), and AP's 0.522 would be the one in error.

**Example (bpref is a share of preferences).** When at most $R$ nonrelevant documents are judged, bpref is the share of a fixed set of preferences that the ranking gets right. Binary judgments say that every relevant document is preferred to every judged nonrelevant one; Buckley and Voorhees (2004, §2) note that $N + R$ binary judgments define $N \times R$ such preferences. Pair each of the $R$ relevant documents with $R$ nonrelevant slots: the judged nonrelevant documents, plus empty slots if fewer than $R$ are judged, which count in the ranking's favor. That is $R^2$ pairs. A retrieved relevant document gets one pair right for each nonrelevant slot not ranked above it, which is $R$ minus its count, and an unretrieved one gets none. Summing and dividing by $R^2$ gives the formula. In the example with two unjudged documents, the four retrieved relevant documents get 5, 5, 4 and 2 of their five pairs right: $16/25 = 0.64$.

**Example (a common misstatement: one bpref).** Published bpref values are not all computed by the formula above. Buckley and Voorhees call that formula "excessively coarse" when a topic has one or two relevant documents, and for their experiments use a variant, **bpref-10**: $n$ ranges over the first $10 + R$ judged nonrelevant documents and the count is divided by $10 + R$ (2004, §2, p. 27). On the example it gives $(4 - 9/15)/5 = 0.68$ with complete judgments and $(4 - 4/15)/5 = 0.747$ with the two documents unjudged. trec_eval's `bpref` divides the count by the smaller of $R$ and the number of judged nonrelevant documents for the topic (National Institute of Standards and Technology, trec_eval source, `m_bpref.c`). With complete judgments that changes nothing here (0.44). With two documents unjudged the divisor is 4 and the value is $(1 + 1 + 3/4 + 1/4)/5 = 0.60$, not 0.64. A reported bpref should say which of the three it is.

bpref's protection has a condition, which its authors state. It is valid if, for a given system and rank, a relevant document is as likely to be in the judged pool as a nonrelevant one (Buckley and Voorhees, 2004, §6). A pool biased toward one kind of relevant document, as the AQUAINT pools were toward title words, breaks that condition, and removing the unjudged documents does not repair it.

### Condensed lists

Sakai (2007) proposed a simpler device: delete the unjudged documents from the ranking, and compute any standard measure on the condensed list. Here the condensed list is R, R, N, R, N, N, R, N, with relevant documents at ranks 1, 2, 4 and 7, and

$$\text{AP}' = \frac{1/1 + 2/2 + 3/4 + 4/7 + 0}{5} = \frac{3.321}{5} = 0.664.$$

This is what trec_eval's `-J` option computes: all unjudged documents are removed from the retrieved list before any measure is calculated, and the program's help text adds "DO NOT USE, unless you really know what you're doing" (trec_eval source, `trec_eval.c`). Like bpref, the condensed list uses only judged documents, and like bpref it rose when the two nonrelevant documents lost their judgments (from 0.522 to 0.664). Sakai (2009, §3.2) shows that, for a topic with at least as many judged nonrelevant documents as relevant ones, bpref itself can be written as a measure on a condensed list.

Sakai's later account (2009, §2) reports that the 2007 paper compared condensed-list measures with bpref on NTCIR data whose judgments had been thinned at random, and found them "simpler and better solutions than bpref" (§3.2). Random thinning leaves the judgments incomplete but unbiased. Sakai (2009) then formed judgments the way real pools go wrong, on TREC and NTCIR data. When one team's runs were left out of the pool, the condensed-list measures, bpref among them, overestimated that team's runs, while the usual measures underestimated them, and the overestimation tended to be the larger (§5, §8); the same happened to the runs left out when one team alone formed the pool (§6). With pools from one or a few teams, or shallow pools, the condensed versions of AP, Q-measure and nDCG were not necessarily more discriminative, that is better at detecting significant differences between systems, than the originals, though condensed AP and Q-measure stayed more discriminative than bpref (§6–8). Counting unjudged documents as nonrelevant and treating them as absent are two assumptions, and he concludes that the second is "no better than the former when the number of pooled systems or the number of pooled documents is small" (§8).

### Inferred average precision

Yilmaz and Aslam start from the fact that AP is an expectation: pick a relevant document at random, then pick a rank at random at or above it, and report whether the document there is relevant. For a relevant document at rank $k$, the second step picks rank $k$ itself with probability $1/k$, where the outcome is 1, and otherwise one of the $k - 1$ ranks above. They estimate the expected precision at rank $k$ as

$$\frac{1}{k} \cdot 1 + \frac{k - 1}{k} \cdot \frac{\lvert d_{\text{pool}} \rvert}{k - 1} \cdot \frac{\lvert \mathit{rel} \rvert}{\lvert \mathit{rel} \rvert + \lvert \mathit{nonrel} \rvert},$$

where, among the $k - 1$ documents above rank $k$, $d_{\text{pool}}$ are those in the pool, and $\mathit{rel}$ and $\mathit{nonrel}$ are those that were sampled and judged relevant or nonrelevant. Documents outside the pool are taken as nonrelevant, and the judged sample stands in for the unjudged part of the pool. (A small constant is added to the last fraction's counts to avoid dividing by zero when nothing above rank $k$ was judged.) Inferred AP averages these estimates over the relevant documents. The derivation assumes that the judged documents are a uniform random sample of the pool (Yilmaz and Aslam, 2006, note, §2).

On the example, taking all ten results to be in the pool: at rank 1 the estimate is 1. At rank 3, the judged documents above are one relevant and none nonrelevant: $1/3 + (2/3)(1) = 1.000$. At rank 6, two relevant and one nonrelevant: $1/6 + (5/6)(2/3) = 0.722$. At rank 9, three and three: $1/9 + (8/9)(3/6) = 0.556$. With the unretrieved relevant document counted as zero, inferred AP is $(1 + 1 + 0.722 + 0.556 + 0)/5 = 0.656$. The estimator treats each unjudged document above a rank as relevant with the same frequency as the judged ones there. Two hand-picked ranks are not a random sample, so the example shows the arithmetic and not the estimator's justification.

The table collects the values for the running ranking with ranks 2 and 4 unjudged:

| Treatment of the two unjudged documents | Value for the running ranking |
|---|---|
| AP, unjudged counted as nonrelevant | 0.522 |
| bpref (Buckley and Voorhees) | 0.64 |
| AP on the condensed list | 0.664 |
| Inferred AP | 0.656 |
| True AP if both are nonrelevant | 0.522 |
| True AP if both are relevant | 0.786 |

Pooling decides which documents get judged. The other half of the problem is whether the judgments themselves would come out the same with another judge.

## Measuring agreement between assessors

Agreement between two assessors who judge the same documents can be measured, but the plain percentage of documents on which they agree misleads. Two judges who both mark nearly everything nonrelevant agree most of the time whatever they think of the few documents that matter. The **kappa statistic** corrects for this. Manning, Raghavan and Schütze (2008, §8.5) introduce it as a measure common in the social sciences, "designed for categorical judgments", that "corrects a simple agreement rate for the rate of chance agreement":

$$\kappa = \frac{P(A) - P(E)}{1 - P(E)},$$

where $P(A)$ is the proportion of documents on which the judges agree and $P(E)$ is the proportion on which they would agree by chance, given how often each says "relevant". Kappa is 1 for perfect agreement, 0 for agreement no better than chance, and negative when judges agree less often than chance would make them.

### Where the formula comes from

Kappa is the share of the agreement that chance could not explain which the judges actually achieved. The derivation needs only a model of what chance agreement means.

Suppose judge 1 calls a fraction $p_1$ of the documents relevant and judge 2 a fraction $p_2$, and that each decides without regard to the other, as if flipping biased coins. They agree when both say relevant, with probability $p_1 p_2$, or both say nonrelevant, with probability $(1 - p_1)(1 - p_2)$. So the agreement expected by chance is

$$P(E) = p_1 p_2 + (1 - p_1)(1 - p_2).$$

Agreement beyond chance is then $P(A) - P(E)$. The most there could be is $1 - P(E)$, reached when the judges agree on every document. Kappa is the ratio of the two: the share of the possible above-chance agreement that the judges achieved.

Reading it this way explains its range. A pair who agree exactly as often as independent coin-flippers would score 0, whatever their raw agreement. Only a pair who agree less often than chance can score below 0.

### Two assessors on 400 documents

Manning, Raghavan and Schütze (2008, §8.5, Table 8.2) give the judgments of two assessors on 400 documents:

| | Judge 2: relevant | Judge 2: nonrelevant | Total |
|---|---|---|---|
| **Judge 1: relevant** | 300 | 20 | 320 |
| **Judge 1: nonrelevant** | 10 | 70 | 80 |
| **Total** | 310 | 90 | 400 |

The judges agree on $300 + 70 = 370$ documents, so $P(A) = 370/400 = 0.925$.

For chance agreement, the textbook pools the two judges' rates. Of the 800 judgments made in total, $320 + 310 = 630$ were "relevant". So $P(\text{relevant}) = 630/800 = 0.7875$ and $P(\text{nonrelevant}) = 0.2125$. Two independent judges with those rates would agree with probability

$$P(E) = 0.7875^2 + 0.2125^2 = 0.6653.$$

Then

$$\kappa = \frac{0.925 - 0.6653}{1 - 0.6653} = 0.776.$$

(The online edition prints $P(\text{relevant})$ as 0.7878 and $P(E)$ as 0.665; kappa is 0.776 either way.) The judges agreed on 92.5 percent of documents, but much of that is expected from chance, because both judged most documents relevant. Manning, Raghavan and Schütze take kappa above 0.8 as good agreement, 0.67 to 0.8 as fair, and below 0.67 as "a dubious basis for an evaluation", adding that the cutoffs depend on the purpose. By that scale this pair's agreement is fair, and they report that agreement measured within TREC and for medical collections "normally falls in the range of 'fair'". Other fields use other labels for the same numbers. The most quoted are those of Landis and Koch (1977, p. 165): below 0 poor, 0.00 to 0.20 slight, 0.21 to 0.40 fair, 0.41 to 0.60 moderate, 0.61 to 0.80 substantial, and 0.81 to 1.00 almost perfect, divisions that the authors call "clearly arbitrary" but useful as "benchmarks". On that scale 0.776 is "substantial", so a label for a kappa value means little without the scale it comes from.

### Pooled and Cohen's kappa

The form of kappa that computes chance agreement from each judge's own rates, as the derivation above does, is known as **Cohen's kappa**, after Cohen (1960). The pooled form uses one rate $p$ for both judges, $P(E) = p^2 + (1 - p)^2$. Manning, Raghavan and Schütze (2008, §8.5) say that both forms are used and that they present the pooled one "because it is more conservative in the presence of systematic differences in assessments across judges". For the 400 documents the judges' own rates are $p_1 = 320/400 = 0.8$ and $p_2 = 310/400 = 0.775$:

$$P(E) = 0.8 \times 0.775 + 0.2 \times 0.225 = 0.62 + 0.045 = 0.665, \qquad \kappa = \frac{0.925 - 0.665}{1 - 0.665} = 0.776.$$

The two rates are close, so the answers agree to three decimals. They part company when the judges' rates differ. Suppose judge 1 marks 70 of 400 documents relevant and judge 2 marks 10, all 10 of them among judge 1's 70. They agree on those 10 and on the 330 that neither marks, so $P(A) = 340/400 = 0.85$. For Cohen's version the rates are $p_1 = 70/400 = 0.175$ and $p_2 = 10/400 = 0.025$:

$$P(E) = 0.175 \times 0.025 + 0.825 \times 0.975 = 0.0044 + 0.8044 = 0.8088, \qquad \kappa = \frac{0.85 - 0.8088}{1 - 0.8088} = 0.216.$$

For the pooled version the single rate is $p = 80/800 = 0.1$:

$$P(E) = 0.1^2 + 0.9^2 = 0.82, \qquad \kappa = \frac{0.85 - 0.82}{1 - 0.82} = 0.167.$$

The pooled rate is the rate both judges would share if they had one underlying tendency to say "relevant", so under the pooled form a difference between their rates counts against their agreement; that is the sense in which it is more conservative. Cohen's form takes each judge's tendency as given and measures agreement only beyond it. (The 400-document kappas and the prevalence example below are computed in `tools/experiments/cranfield/pooling.py`, and the unequal-rates example in `tools/experiments/eval_measures/worked_examples.py`.)

### High agreement, low kappa

Kappa depends strongly on how common relevant documents are.

**Example (the same agreement, rare relevance).** With the same raw agreement as the pair on 400 documents, 370 of 400, but with relevant documents rare, as they usually are in retrieval, kappa falls from 0.776 to 0.36. Here is such a pair:

| | Judge 2: relevant | Judge 2: nonrelevant | Total |
|---|---|---|---|
| **Judge 1: relevant** | 10 | 15 | 25 |
| **Judge 1: nonrelevant** | 15 | 360 | 375 |
| **Total** | 25 | 375 | 400 |

Now $P(A) = 0.925$ as before, but each judge says "relevant" for only $p = 25/400 = 0.0625$ of the documents, so

$$P(E) = 0.0625^2 + 0.9375^2 = 0.0039 + 0.8789 = 0.8828, \qquad \kappa = \frac{0.925 - 0.8828}{1 - 0.8828} = 0.36.$$

The same 92.5 percent agreement now earns a kappa in the range Manning, Raghavan and Schütze call dubious, and the table shows why. Of the 40 documents that either judge called relevant, the judges agreed on only 10. Almost all of their agreement is on documents both rejected. Retrieval judgments usually look like this second table, since most documents are nonrelevant to most topics, and raw agreement reported alone hides it. [[measures-of-agreement|Measures of Agreement: Cohen's Kappa]] proves this effect of prevalence, one of the two known paradoxes of kappa, and treats Cohen's kappa in general.

Kappa says how much two assessors disagree. For evaluation the question is what the disagreement does to the comparison of systems, and kappa cannot answer it: it does not ask which documents the assessors disagree about.

## What a change of assessor does to the ranking of systems

Voorhees measured, for TREC, what a change of assessor does to the ranking of systems, and [[relevance|Relevance]] tells the study and its background. On the TREC-4 topics, two further assessors rejudged documents the original assessor had judged, and the overlap of the relevant sets (the documents both marked relevant divided by those either marked relevant) was 0.421, 0.494 and 0.426 for the three pairs (Voorhees, 1998, slide 7). Kendall's $\tau$ between the ranking of the participating systems under the original judgments and each of 100,002 rankings under other judgment sets, nearly all of them sampled from the three assessors' judgments topic by topic, averaged 0.938, with a minimum of 0.871 (slides 9 and 12). Manning, Raghavan and Schütze (2008, §8.5) summarize the experiments of this kind: the choice of judge "can make a considerable absolute difference to reported scores", but has generally had little effect on the relative effectiveness of the systems compared.

### A second assessor simulated on Cranfield

A simulation on Cranfield shows the mechanism and its limit. The script creates a second assessor for every query by rejudging the documents:

- it keeps each of the original assessor's relevant documents with a probability that falls with the grade: 0.9 for grade 1 (Cranfield's code for a complete answer), 0.8 for grade 2, 0.6 for grade 3 and 0.4 for grade 4 (minimum interest), on the assumption that marginal documents are where judges disagree;
- it marks as relevant 4 percent of the documents in the depth-20 pool that the original assessor did not mark relevant.

These numbers are assumptions, not data. They were chosen so that the overlap between the two assessors' relevant sets is about 0.45, inside the range of 0.42 to 0.49 that Voorhees reported for pairs of TREC-4 assessors.

**Example (scores move by a third, the order barely moves).** Under the simulated second assessor a typical system's MAP changes by about a third, and the ordering of the twelve systems changes in about 3 of its 66 pairs. Over 30 seeds (medians, with interquartile ranges):

| Quantity | Median | IQR |
|---|---|---|
| Overlap of relevant sets | 0.45 | 0.45 to 0.46 |
| Cohen's kappa, over the depth-20 pool and both assessors' relevant documents | 0.60 | 0.59 to 0.61 |
| Mean absolute change in a system's MAP | 0.067 | 0.065 to 0.072 |
| The same, relative to the system's MAP | 31% | 29% to 33% |
| Kendall's $\tau$ between the two orderings of the 12 systems | 0.91 | 0.91 to 0.94 |
| Pairs of systems that swap, out of 66 | 3 | 2 to 3 |

{{figure: assessor-substitution.svg | Each line joins a system's rank under the original Cranfield judgments (left) to its rank under a simulated second assessor (right), with its MAP under the second assessor; raw TF, last under both, is left out. Each panel shows the simulation run with the median Kendall's tau. Left: an assessor whose disagreements are random. Notice that scores fall by about a third but only systems with nearly equal scores trade places. Right: an assessor who tends to accept documents that one run, unstemmed TF-IDF (thick line), ranks highly. Notice that run jump from seventh to first, with the other unstemmed runs (dashed) rising with it.}}

Scores move by about a third of their value, but the ordering hardly moves. The disagreements in this simulation are random with respect to the systems, so they fall on every system alike: every system loses credit for some of the documents it found and gains credit for some it ranked highly. A system that is better at finding the first assessor's relevant documents is, on average, also better at finding the second's, and only systems whose scores were nearly tied trade places. Voorhees offered a related account for TREC: effectiveness is averaged over many topics, most topics have a core of relevant documents on which assessors agree, and systems rank that core above the more marginal documents (1998, slide 17).

**Example (an assessor who shares one system's reading).** The right-hand panel shows the limit. The second assessor there is as plausible by the agreement statistics as the first, with an overlap of 0.48 and a kappa of 0.63, both slightly higher than for the random assessor. But this assessor's extra relevant documents are drawn from the top five of one particular run, unstemmed TF-IDF, as if the assessor shared that system's notion of what each query is about. Kendall's $\tau$ falls to 0.42, and the favored run goes from seventh to first in all 30 seeds.

Agreement statistics measure how much two assessors disagree, not whether the disagreement lines up with the systems being compared, and in this simulation only the second kind reordered the comparison. Voorhees's finding is that, for TREC's human assessors, the disagreement behaved like the left panel. It is a finding about those assessors and those systems, not a guarantee for every source of judgments.

## Cheaper judges: crowds and language models

Judgments are the costly part of a collection, so cheaper sources have been tried. Each raises the question of a change of assessor again, for a new judge: its disagreements with careful assessors fall alike on every system.

**Crowdsourcing** hires many non-expert workers through online platforms. Alonso, Rose and Stewart (2008) described the approach on Amazon Mechanical Turk. From their own use they report that an experiment requiring thousands of judgments was completed in a couple of days, and that a task such as judging one query-result pair from a short summary is typically paid one cent (p. 14). Quality is controlled with qualification tests that workers must pass, by rejecting work that is plainly careless, and by having several workers judge each item (pp. 13–14).

**Large language models** are the most recent candidate: a model is given a topic and a document and prompted for a relevance grade. Thomas, Spielman, Craswell and Mitra (2024) compared labels from GPT-4 (with local modifications) with the original TREC assessors' labels on a stratified sample of 3,000 query-document pairs from TREC-Robust 2004. Across 32 prompt variants, Cohen's kappa ranged from 0.20 to 0.64 (Table 1; the paper's comparison with earlier studies gives 0.62 as the top), against 0.24 to 0.52 for crowd workers and 0.58 for workers in a controlled lab in an earlier rejudging of 120 documents from the same collection by Damessie and colleagues (§4.1). Agreement also varied, unpredictably, when a prompt was paraphrased (§4.3). From their use at Bing, judged against labels from searchers themselves, they report that the model has proved more accurate than any third-party labeller, staff included (§5.1–5.2); the paper gives no figures for this comparison. Faggioli and colleagues (2023, §5.2) found weaker agreement with an earlier model: on TREC-8, GPT-3.5 matched the assessors on 90 percent of the documents they had judged nonrelevant but on only 47 percent of those they had judged relevant.

The risk is the simulated assessor who shares one run's reading, in a new form. Faggioli and colleagues (2023, §7.2) note that disagreements between people "do not have an effect on the evaluation unless there are systematic causes", and ask whether model judgments differ from users' systematically. Thomas and colleagues (2024, §6) add that model-generated labels "may also show bias towards rankers that themselves incorporate LLMs". For that reason model judgments are checked against a sample of human judgments before they are trusted. This site's own topical judgments are an example: most of the first pool was graded by a language model whose agreement with the owner's grades was measured on 150 calibration pairs (quadratic-weighted kappa 0.85), as [[hybrid-retrieval|Hybrid Retrieval]] reports. [[evaluating-retrieval-augmented-systems|Evaluating Retrieval-Augmented Systems]] reviews model judges, [[language-models-as-judges|Language Models as Judges]] derives the bias that a judge's errors put into a score and its correction, and [[prediction-powered-inference|Prediction-Powered Inference]] combines a validation sample of human judgments with many model judgments into a confidence interval that is valid however wrong the model is.

## Terms used on this page

- **Relevance judgment**: an assessor's decision that a document is or is not relevant (or how relevant it is) to a written information need.
- **Pooling**: judging, for each topic, only the union of the top $k$ documents of many runs, and counting every other document as nonrelevant. **Pool depth**: that $k$.
- **Unjudged document**: a retrieved document outside the pool, counted as nonrelevant by the usual measures.
- **Leave-one-out test**: rescoring a run after removing from the judgments the documents that only it contributed to the pool (Zobel, 1998).
- **Kendall's $\tau$**: concordant minus discordant pairs, divided by all pairs, between two orderings of the same systems.
- **bpref**: a measure computed from judged documents only, by how many judged nonrelevant documents are ranked above each relevant one.
- **Condensed list**: a ranking with its unjudged documents removed, scored by an ordinary measure.
- **Inferred average precision**: an estimate of average precision from a random sample of the pool's judgments.
- **Overlap**: the documents both assessors marked relevant divided by those either marked relevant.
- **Kappa**: agreement beyond chance as a share of the most possible; Cohen's form takes chance from each judge's own rate, the pooled form from their common rate.

## Worked problems

Problem 1 is adapted from an exercise of Manning, Raghavan and Schütze (2008, §8.5.1), with new judgments. Problems 2 to 4 are posed on this page's own examples. The numbers of Problems 2 to 4 are recomputed in `tools/experiments/eval_measures/worked_examples.py`.

**Problem 1 (two judges and a system).** Two judges rated 10 documents for one information need (1 relevant, 0 nonrelevant):

| Document | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Judge 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| Judge 2 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |

A system returns the set {2, 3, 5, 6, 8}. (a) Compute kappa for the two judges, in Cohen's form and in the pooled form. (b) Compute the system's precision, recall and $F_1$ if a document counts as relevant only when both judges say so. (c) Compute them if a document counts as relevant when either judge says so.

*Solution.* (a) Cohen's kappa is 0.40 and the pooled kappa 0.394. The judges agree on documents 1, 2 and 3 (both 1) and on documents 7 to 10 (both 0), seven in all, so $P(A) = 7/10 = 0.7$. Judge 1 marks 5 of the 10 relevant and judge 2 marks 4, so the own rates are $p_1 = 0.5$ and $p_2 = 0.4$, and

$$P(E) = 0.5 \times 0.4 + 0.5 \times 0.6 = 0.5, \qquad \kappa = \frac{0.7 - 0.5}{1 - 0.5} = 0.40.$$

Pooling the rates, 9 of the 20 judgments are "relevant", so $p = 0.45$ and

$$P(E) = 0.45^2 + 0.55^2 = 0.2025 + 0.3025 = 0.505, \qquad \kappa = \frac{0.7 - 0.505}{1 - 0.505} = \frac{0.195}{0.495} = 0.394.$$

The pooled value is the lower, because the judges' rates differ (0.5 against 0.4) and the pooled form counts that difference against them. Either way the agreement is far below 0.67, the point below which Manning, Raghavan and Schütze call judgments a dubious basis for evaluation.

(b) Under the strict rule the relevant set is {1, 2, 3}. The system's five documents include two of them, documents 2 and 3: precision $2/5 = 0.4$, recall $2/3 = 0.667$, and $F_1 = 2(0.4)(0.667)/(0.4 + 0.667) = 0.5$.

(c) Under the lenient rule the relevant set is {1, 2, 3, 4, 5, 6}. The system's documents 2, 3, 5 and 6 are in it, and document 8 is not: precision $4/5 = 0.8$, recall $4/6 = 0.667$, and $F_1 = 2(0.8)(0.667)/(0.8 + 0.667) = 0.727$.

The same output has a precision of 0.4 or 0.8 according to how two disagreeing judges are combined. Recall is 0.667 under both rules, by coincidence: the strict rule shrinks the relevant set from six to three and the system's relevant documents from four to two. With agreement this low, the rule for combining judges moves the scores as much as a difference between systems might.

**Problem 2 (a pool of three runs).** In the pooling example above, systems A, B and C each contribute five documents. Suppose the relevant documents are 3, 7, 15 and 40, all in the pool, and one more, document 60, that no system retrieved. Compute each system's average precision against the pool's judgments and against the complete judgments, and compare the orderings.

*Solution.* Against the pool, A, B and C score 0.500, 0.750 and 0.479; against the complete judgments they score 0.400, 0.600 and 0.383; the ordering B, A, C is the same. The pool knows four relevant documents, the complete judgments five. The table gives each system's relevant ranks and both scores:

| System | Ranking | Relevant at ranks | Sum of precisions | AP, pool ($R = 4$) | AP, complete ($R = 5$) |
|---|---|---|---|---|---|
| A | 3, 7, 12, 5, 9 | 1, 2 | $1 + 1 = 2$ | 0.500 | 0.400 |
| B | 7, 3, 15, 22, 5 | 1, 2, 3 | $1 + 1 + 1 = 3$ | 0.750 | 0.600 |
| C | 12, 40, 3, 7, 18 | 2, 3, 4 | $1/2 + 2/3 + 3/4 = 1.917$ | 0.479 | 0.383 |

Every pooled score is exactly $5/4$ of the true one. The missing relevant document was retrieved by nobody, so it changes no system's sum of precisions; it changes only the divisor, and by the same factor for all. That is the mechanism behind "scores rise, the order holds" in the Cranfield simulation, in its cleanest form. It also shows the condition: the factor is common only when the unjudged relevant documents are missed by every system being compared. A fourth system that retrieved document 60 would have it counted as nonrelevant, and it alone would be scored too low.

**Problem 3 (Kendall's τ from a table).** In the table of the one-family pool, the column "Rank: true → pool" shows the twelve systems' ranks under the complete judgments and under the BM25 pool. Find the discordant pairs and compute $\tau$.

*Solution.* Two pairs are discordant and $\tau = 62/66 = 0.94$. A pair of systems is discordant when their order differs between the two rankings. Reading down the column, the pool exchanges ranks 2 and 3 (BM25 and BM25 with stop words kept) and ranks 7 and 8 (unstemmed TF-IDF and BM25 with $b = 0$). Each exchange is of neighbors, so it reverses exactly one pair. Every other system keeps its rank. With 2 discordant and 64 concordant pairs, $\tau = (64 - 2)/66 = 0.939$, the 0.94 given with the table.

**Problem 4 (bpref for the second worked query).** The second query of [[mean-average-precision|Mean Average Precision]] has three relevant documents, retrieved at ranks 2, 5 and 8 of ten, with every other result judged nonrelevant. Compute bpref, and compare it with the query's average precision of 0.425.

*Solution.* bpref is $2/9 = 0.222$. Here $R = 3$, and the first three judged nonrelevant documents are at ranks 1, 3 and 4. The relevant document at rank 2 has one of them above it, for a term of $1 - 1/3 = 2/3$. The relevant documents at ranks 5 and 8 have all three above them, for terms of 0. So $\text{bpref} = (2/3 + 0 + 0)/3 = 0.222$. The value is about half the average precision. Once $R$ nonrelevant documents stand above a relevant one, bpref gives it no credit at all, wherever it is, while AP still credits the documents at ranks 5 and 8 with precisions 0.4 and 0.375. With few relevant documents the measure is coarse, the reason Buckley and Voorhees give for bpref-10.

## Errors that fall alike on every system leave the comparison standing

Judgments are never complete and never the only possible ones, and a test collection works anyway when its errors fall alike on every system being compared. A relevant document that no system retrieved lowers every system's average precision by the same factor, as the three-run pool shows exactly; Cranfield's twelve-run pool judged every system's own top ten, so its errors fell nearly alike, and it inflated every MAP and kept the order of its own systems but for one pair ($\tau = 0.97$), as Zobel found at TREC; and a second assessor whose disagreements were random moved scores by a third while swapping only nearly tied systems. When the errors line up with some systems more than others, the comparison can change: on Cranfield by two swaps when one family of term-matching runs built the pool, and by nineteen of 66 pairs in the median of 30 simulated assessors who shared one run's reading of the queries; at TREC 2005, a run that did not rely on title words found 405 relevant documents that the other runs' pools had crowded out. The statistics that describe judgments, the share of relevant documents found and kappa, measure how many errors there are, not whom they favor. bpref and the condensed lists protect against missing judgments on a condition their authors state, that the pool is not biased toward some systems or some kind of relevant document; where that fails, as when one team's runs were left out of the pool, Sakai found them overestimating the runs left out. A new source of judgments, a crowd or a language model, raises the same question again, and the answer has to be measured.

With the judgments fixed, one system can still beat another by a small margin over a set of topics. [[significance-testing|Comparing Systems with Significance Tests]] shows how to decide whether such a margin is a real difference or an accident of which topics were chosen. [[online-evaluation|Online Evaluation]] replaces assessors' judgments with what users do, and [[language-models-as-judges|Language Models as Judges]] and [[prediction-powered-inference|Prediction-Powered Inference]] show how to correct scores computed from an imperfect judge.

## References

- Alonso, O., Rose, D. E., and Stewart, B. (2008). Crowdsourcing for relevance evaluation. *SIGIR Forum*, 42(2), 9–15.
- Buckley, C., Dimmick, D., Soboroff, I., and Voorhees, E. (2007). Bias and the limits of pooling for large collections. *Information Retrieval*, 10(6), 491–508. Authors' preprint (NIST, dated 17 July 2007); section numbers follow it.
- Buckley, C., and Voorhees, E. M. (2004). Retrieval evaluation with incomplete information. In *Proceedings of SIGIR 2004*, 25–32.
- Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1), 37–46. Cited from Landis and Koch (1977, p. 163).
- Faggioli, G., Dietz, L., Clarke, C. L. A., et al. (2023). Perspectives on large language models for relevance judgment. In *Proceedings of ICTIR 2023*, 39–50. arXiv version 2 (18 November 2023), arXiv:2304.09161; section numbers follow it.
- Landis, J. R., and Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, 33(1), 159–174.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 8.5. Cambridge University Press. Text, Table 8.2 and the exercise consulted in the free online edition (2009).
- National Institute of Standards and Technology. trec_eval. https://github.com/usnistgov/trec_eval (files `m_bpref.c` and `trec_eval.c`; accessed 20 December 2026).
- Sakai, T. (2007). Alternatives to bpref. In *Proceedings of SIGIR 2007*, 71–78. Cited from Sakai (2009).
- Sakai, T. (2009). On the robustness of information retrieval metrics to biased relevance assessments. *Information and Media Technologies*, 4(2), 547–557 (reprinted from *Journal of Information Processing*, 17, 156–166).
- Thomas, P., Spielman, S., Craswell, N., and Mitra, B. (2024). Large language models can accurately predict searcher preferences. In *Proceedings of SIGIR 2024*, 1930–1940. arXiv version 3 (16 May 2024), arXiv:2309.10621; section numbers follow it.
- Voorhees, E. M. (1998). Variations in relevance judgments and the measurement of retrieval effectiveness [presentation slides for the SIGIR '98 paper of the same title, *Proceedings of SIGIR '98*, 315–323]. National Institute of Standards and Technology. https://www-nlpir.nist.gov/works/presentations/sigirdvi/ (slides 5, 7, 9, 12 and 17).
- Yilmaz, E., and Aslam, J. A. (2006). Estimating average precision with incomplete and imperfect judgments. In *Proceedings of CIKM 2006*, 102–111. Cited from Yilmaz and Aslam (2006, note).
- Yilmaz, E., and Aslam, J. A. (2006). Inferred AP: Estimating average precision with incomplete judgments [note]. National Institute of Standards and Technology, TRECVID 2006 materials. https://www-nlpir.nist.gov/projects/tv2006/infap/inferredAP.pdf
- Zobel, J. (1998). How reliable are the results of large-scale information retrieval experiments? In *Proceedings of SIGIR 1998*, 307–314.
