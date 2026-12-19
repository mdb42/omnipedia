---
title: Relevance
summary: The concept every retrieval model approximates and every evaluation measures. Its kinds, why people disagree about it, how information needs change during a search, and what systems can actually observe.
tags: information retrieval, foundations, relevance, evaluation
parent: information-retrieval-foundations
---

Relevance is a relationship between a document and a person's need at a moment, not a property of the document, and its kinds (topical, situational, cognitive) can disagree on every document. The field works with a simplification from the Cranfield experiments: topical, judged by an assessor against a written statement of the need, binary or graded, each document independently. That independence is what justifies ranking by probability of relevance. Assessors disagree substantially: on TREC-4 topics the relevant sets of three assessors overlapped by about 0.30 (Voorhees, 2000). Yet they rank systems in nearly the same order, so test collections support comparison, not absolute measurement. Clicks are best read as relative preferences, which agreed with explicit judgments 80.8 percent of the time (Joachims et al., 2005).

Consider three documents returned for the query `jaguar habitat loss`. The first is a 2009 conservation report on deforestation in the jaguar's range. The second is a recent peer-reviewed study on the same subject, written for ecologists and dense with population models. The third is a short magazine piece that summarizes the study. All three are about the topic of the query. A conservation biologist who has already read the 2009 report gains nothing from it and wants the study. A high-school student writing a report cannot use the study and wants the magazine piece. A journalist checking a claim may need all three. So which of the three documents is relevant? By topic, all three are. For a particular reader the answer changes: one document for the biologist, another for the student, all three for the journalist.

Every retrieval model in this course is a method for estimating **relevance**, and every evaluation measure compares a system's ranking to human judgments of it. Yet relevance is not a property of a document. It is a relationship between a document and a person's need at a particular moment, and it resists precise definition. [[what-is-information-retrieval|What Information Retrieval Is]] introduced the term; this article is its home, and later topics build on the distinctions made here.

Here is the route. First we follow a need from a person's head into a query, and see how it shifts as the person searches. Then we sort out the kinds of relevance, and judge the three jaguar documents by each. Next we look at the simplified version of relevance the field actually works with, and at what happens when two people judge the same documents. Finally we see what a working system can observe in place of the need itself, and the worked problems compute how far topical judgments and a reader's utility can part.

## From need to query

The previous article distinguished the information need from the query. Robert Taylor (1968), studying how librarians interview patrons at a reference desk, described four levels of a need (p. 182), each a narrower expression of the one before:

1. The **visceral** need: an unexpressed and perhaps unconscious sense that something is missing.
2. The **conscious** need: a mental description of the gap, often vague and rambling.
3. The **formalized** need: a rational statement of the question.
4. The **compromised** need: the question as it is actually put to a librarian or a system, shaped by what the person believes the system can answer.

A query typed into a search box is a compromised need. Its form reflects the searcher's beliefs about how the system works as much as the need itself. People who have learned that search engines match keywords type keywords, and people who expect a conversational system type questions.

Nicholas Belkin (1980) pushed the point further. His **anomalous state of knowledge** (ASK) hypothesis holds that people often search because their knowledge is incomplete, so they cannot fully specify what they need. A known-item search, for a document the searcher can already name, is a different case. The ASK hypothesis concerns searches that begin from a gap the searcher cannot yet describe. Retrieval systems therefore cannot assume that the query fully describes the need. At best it is a partial description, and the system's job includes helping the person discover what they are looking for.

If the query is only a partial description, is the need behind it at least stable while the person searches? Observations of real searchers say it is not.

## Needs change during a search

The classical model of retrieval assumes that a need is fixed. A person submits one query, the system returns one ranking, and the ranking is judged against the need as it was at the start. Observations of real searchers contradict this.

Marcia Bates (1989) described searching as **berrypicking**. A person starts with a broad query, reads a few results, and learns new terms and ideas from them. They follow a citation, reformulate, and gradually gather useful pieces from many sources. The need evolves with each step, and the useful result of the search is the accumulated collection, not any single ranked list.

Carol Kuhlthau (1991), studying students researching assignments, found that the process also has an emotional course. Uncertainty and anxiety are highest early, when the topic is still unformed, and confidence rises as a focus emerges. A document that is useless during exploration may become important once the person knows what they are looking for, and the reverse.

These observations do not invalidate ranked retrieval, but they explain several features of practical systems:

- query suggestions, related searches and snippets support reformulation;
- [[relevance-feedback|relevance feedback]] uses documents the searcher has judged to revise the query;
- session-aware ranking treats a sequence of queries as evidence about a single developing need.

They also mark a limit of laboratory evaluation, which typically scores one query at a time against fixed judgments.

A need that is partial and shifting can still be judged against a document. But the judgment depends on what we ask about the document, and researchers have found several distinct things to ask.

## Kinds of relevance

Because relevance depends on so much, researchers have distinguished several kinds of it. Tefko Saracevic's reviews of the literature (1975, 2007) and Stefano Mizzaro's history (1997) are the standard guides. The distinctions below are the ones most useful for understanding retrieval systems.

**System relevance**, also called algorithmic relevance, is relevance as a system estimates it. It is usually expressed as the score a ranking function assigns to a document for a query. It is computed, objective in the sense of being reproducible, and only a proxy for the others. Its scale depends on the model. A cosine similarity of 0.8 and a BM25 score of 8 are not comparable, and neither is a probability.

**Topical relevance** is whether a document is about the subject of the query. William Cooper (1971) gave an early formal account, which he called logical relevance, in terms of whether a document contains a statement that bears logically on the question. Logical relevance is stricter than topicality. A document can share the subject of a question without containing anything from which an answer follows. Topicality is the kind of relevance most classical retrieval models target, because word overlap is evidence of shared subject matter.

**Situational relevance**, a term from Patrick Wilson (1973), is whether a document bears on the person's actual situation: their task, their decision, and what they already know. A document can be topically relevant and situationally useless, because the reader already knows its contents or because it is too elementary or too advanced.

**Cognitive relevance**, also called psychological relevance (Harter, 1992), is whether the document changes the reader's state of knowledge. This definition makes relevance depend on reading order. The second of two documents saying the same thing is less relevant than the first, because the reader has already learned what it says.

**Affective relevance** refers to the effect a document has on the reader's motivation, interest or satisfaction.

When people are asked how they actually judge documents, they name many criteria besides topic. In a study of academic users, Carol Barry (1994) found criteria including:

- the depth and scope of a document;
- its novelty to the reader;
- the reputation of its author and source;
- its recency and its clarity;
- whether it was available to obtain.

Relevance as people experience it is a combination of these factors, and people weight them differently for different tasks.

### The opening example, judged several ways

Back to the three jaguar documents. Suppose the conservation biologist has already read the 2009 report, the student is writing for a general audience, and the journalist is checking a figure quoted in the press.

**Example (three readers, three documents).** The three readers agree on none of the three documents. The table shows why.

| Document | Topical | Biologist | Student | Journalist |
|---|---|---|---|---|
| 2009 conservation report | yes | no: already read | partly: dated, but readable | yes: the original source of the figure |
| Recent peer-reviewed study | yes | yes: new results | no: too technical | yes: the current figure |
| Magazine summary | yes | no: nothing new | yes: written for this reader | yes: shows how the figure was reported |

Every cell in the Topical column is "yes". An assessor judging topicality alone would mark all three documents relevant, and so would a system that matches *jaguar*, *habitat* and *loss*. The other columns are situational judgments, and on every one of the three documents at least two of the readers disagree. No single ranking of the three is best for all three people, and no system that sees only the query can tell which person is asking.

Cognitive relevance adds an ordering effect. Once the biologist has read the study, the magazine summary carries nothing new, so its value depends on what came before it in the list. Had the magazine piece come first, it would have told the biologist something, and the study would still have added detail. Relevance in this sense belongs to a sequence of documents, not to a document alone. That is exactly what the field's standard simplification, described next, sets aside.

## The simplification the field relies on

A system cannot observe a person's situation, prior knowledge or emotional state. To make retrieval tractable to build and to measure, the field has worked mostly with a narrower notion. The Cranfield experiments of the 1960s made it operational, and every test collection since has carried it (see [[history-of-information-retrieval|the history]]). In this version:

- relevance is **topical**, judged against a written statement of the need rather than the need itself;
- it is judged by an **assessor**, who is often not the person who had the need;
- it is **binary** (relevant or not) or **graded** on a small scale (for example, not relevant, relevant, highly relevant);
- each document is judged **independently** of the others.

The six Arctic documents of [[what-is-information-retrieval|the previous article]] were judged exactly this way: one yes or no per document, against a written statement of the thesis student's need, each document on its own.

Independence here means that an assessor judges each document without regard to the other documents seen. It is a different assumption from the statistical independence of terms used by the [[binary-independence-model|binary independence model]].

The last assumption is the most consequential for ranking. Here is the argument in one sentence: if each relevant document is worth the same whatever is ranked above it, the best ranking simply sorts documents by their individual probability of relevance. That is the [[probability-ranking-principle|Probability Ranking Principle]] (Robertson, 1977). The argument behind the sentence is short. The expected number of relevant documents among the top $k$ is the sum of their $k$ probabilities of relevance, and that sum is largest when it contains the $k$ largest probabilities, which is what sorting places first, for every $k$ at once. The article on the principle proves it step by step in its section "Why the ordering is optimal", by showing that exchanging any adjacent pair that is out of order raises the expected count at one cutoff and lowers it at none.

Cognitive relevance violates the assumption. Ten near-duplicate copies of the best document would each be judged relevant. But a ranking that lists all ten serves the reader worse than one that lists the best document followed by nine different ones. Methods for result **diversification** and **novelty** address this directly ([[result-diversification|Result Diversification]] proves their properties), and so do evaluation measures that penalize redundancy. The [[how-web-search-answers-a-query|web search article]] works one such method on the query `jaguar`.

The simplification is not naive. It makes it possible to compare two systems on the same queries with the same judgments, which is the basis of the experimental method described in [[retrieval-evaluation|evaluation]]. Whether systems that score better under the simplified definition also serve real users better is less certain. User studies have found that improvements measured this way do not always produce better performance on real search tasks (Hersh et al., 2000; Turpin and Hersh, 2001). The [[retrieval-evaluation|evaluation topic]] examines that gap.

The simplification still leaves one judge per document. The next section changes the judge: individual judgments move a great deal, and the comparison of systems moves very little.

## People disagree, and it matters less than expected

If relevance depends on the judge, two assessors given the same documents and the same need should disagree. They do. Ellen Voorhees (2000) had TREC topics judged by additional assessors and compared their judgments. The sets of documents that different assessors marked relevant overlapped by less than half. On TREC-4 topics, each judged by three assessors, the size of the intersection of the three relevant sets divided by the size of their union averaged about 0.30. For pairs of assessors the overlap was higher, up to about 0.49 (Voorhees, 2000).

A small constructed example shows what an overlap of that size means. Two assessors judge the same twelve pooled documents, labeled a to l, for one topic. Assessor A marks seven relevant, assessor B six:

| | Relevant documents | Count |
|---|---|---|
| Assessor A | a, b, c, e, g, j, l | 7 |
| Assessor B | a, c, d, g, j, k | 6 |
| Both | a, c, g, j | 4 |
| Either | a, b, c, d, e, g, j, k, l | 9 |

The overlap is $4/9 \approx 0.44$, inside the range Voorhees measured for pairs. The assessors agree on only four of the nine documents that either of them thought relevant, and each would call the other's judgments wrong on five documents.

The same table gives the kappa statistic, which [[relevance-judgments|Relevance judgments, pooling, and agreement]] derives: the agreement the two assessors reached beyond what chance would produce, as a share of the most they could have reached. The assessors agree on seven of the twelve documents: the four both marked relevant and the three neither did (f, h and i). So the observed agreement is $P(A) = 7/12 \approx 0.583$. Assessor A marks $7/12$ of the documents relevant and assessor B $6/12$. If each judged at random at those rates, they would agree with probability

$$P(E) = \frac{7}{12} \cdot \frac{6}{12} + \frac{5}{12} \cdot \frac{6}{12} = \frac{42 + 30}{144} = 0.5,$$

and

$$\kappa = \frac{P(A) - P(E)}{1 - P(E)} = \frac{7/12 - 1/2}{1/2} = \frac{1}{6} \approx 0.167.$$

This is Cohen's form of the statistic, which uses each assessor's own rate. The course text pools the two rates into one (both forms are in use, and the text prefers the pooled one as more conservative), $p = 13/24$, which gives $P(E) = (13/24)^2 + (11/24)^2 = 290/576 \approx 0.503$ and $\kappa \approx 0.161$. Either way the agreement is far below the 0.67 that Manning, Raghavan, and Schütze (2008, §8.5) give as the lower end of the acceptable range. An overlap of 0.44 is poor agreement by this measure as well. [[measures-of-agreement|Measures of Agreement]] extends kappa to more than two grades, weights it for ordered grades and gives its standard error, applied to the relevance grades behind this site's search evaluation.

Now score three systems by **precision at 5** (P@5), the fraction of each system's top five that is relevant, under each assessor's judgments.

**Example (poor agreement, same order of systems).** With agreement this poor, the three systems still come out in the same order under both assessors:

| System | Top five | P@5 under A | P@5 under B |
|---|---|---|---|
| S1 | a, c, g, b, d | 0.8 | 0.8 |
| S2 | a, e, j, f, h | 0.6 | 0.4 |
| S3 | f, i, k, l, h | 0.2 | 0.2 |

S2's score falls by a third when the judges change, yet the order of the systems is S1, S2, S3 under both. That is the pattern Voorhees found at scale, across many topics and real assessors. The example is built to show it and proves nothing by itself. [[relevance-judgments|Relevance judgments, pooling, and agreement]] repeats the experiment on the Cranfield collection with simulated second assessors. There, random disagreement swaps only systems with nearly equal scores, but an assessor whose disagreements happen to favor one system can reorder the comparison.

The striking result was what this did to system comparisons. When Voorhees ranked the participating retrieval systems by their scores under each assessor's judgments, the ranking of systems barely changed. Absolute scores moved substantially, but the order of systems was stable, apparently because the disagreements did not systematically favor some systems over others. This is why test collections remain useful even though their judgments are not "true" in any absolute sense. They support comparison between systems, not absolute measurement of quality.

Two words from measurement keep the two findings apart:

- Voorhees's result concerns **reliability**: whether comparisons are stable when the judges change.
- The user studies of Hersh and Turpin concern **validity**: whether those comparisons predict how well people complete real tasks.

[[relevance-judgments|Relevance judgments, pooling, and agreement]] returns to this with the derivation of the kappa statistic computed above. It also covers **pooling**, the method that makes judging large collections feasible by judging only the documents that some system ranked highly.

Assessors are an expensive, offline answer. A working system, answering a query right now, has no assessor at all. It uses signals it can observe, each of which stands in for some kind of relevance.

## What systems can observe

Since the need itself is hidden, a working system estimates relevance from signals it can observe. Each signal approximates some kind of relevance and misses others.

| Signal | What it approximates | What it misses |
|---|---|---|
| Query terms in the document, weighted by rarity | Topical relevance | Synonyms; whether the document is new to the reader or useful to them |
| Links and citations pointing to the document | Authority, popularity | Topicality; newer documents not yet linked |
| Freshness | Timeliness | Older documents that remain the best source |
| Clicks, dwell time, reformulations | Users' revealed preferences | Clicks reflect position and snippet appeal, not only relevance |
| The person's history and location | Situational relevance | Needs that depart from past behavior |

Click data deserves particular caution. People click the top results more often whatever they contain, so a raw click count largely measures where a result was shown. Joachims and colleagues (2005) showed with eye-tracking that clicks are informative mainly as *relative* judgments. People tend to scan results from the top down, so a click on the third result after passing over the first two suggests that the third was preferred to the two above it. Treating clicks as absolute relevance labels trains a system to repeat its own past rankings. [[learning-from-clicks|Learning from Clicks]] shows how a ranker can still be trained on logged clicks, by weighting each click by the inverse of the chance that its position was examined.

Joachims and colleagues turned that observation into explicit rules for reading clicks (2005, §5.3). The simplest, "Click > Skip Above", says that a clicked result is preferred to every result ranked above it that was not clicked. Their own example is a ranking of seven results in which the user clicks the first, third and fifth.

**Example (Click > Skip Above on clicks at l1, l3 and l5).** The rule produces three preferences: l3 over l2, l5 over l2, and l5 over l4. Each clicked result is preferred to each unclicked result above it, and l1 has nothing above it.

{{figure: click-preferences.svg | The Click > Skip Above rule on the example of Joachims and colleagues: seven results, clicks on l1, l3 and l5. Each arrow points from a clicked result to an unclicked result above it, giving three preferences: l3 over l2, l5 over l2, and l5 over l4. Notice what gets no arrow: l1, since nothing above it was passed over, and l6 and l7, which the user may never have read.}}

The rule extracts three preferences and no absolute judgments. It does not say that l1 is relevant, only that nothing suggests it was worse than what lay below it. It says nothing at all about results below the last click. Joachims and colleagues also define more conservative variants. "Last Click > Skip Above" reads preferences only from the click made last in time. If the user clicked l5 last, as Joachims and colleagues assume in their example, it leaves two of the three: l5 over l2 and l5 over l4.

How trustworthy are such preferences? In the first phase of their study, preferences extracted by Click > Skip Above agreed in direction with judges' explicit preferences between result summaries 80.8 percent of the time (2005, Table 4, whose error bar of 3.6 points is the larger side of a 95 percent binomial confidence interval). Chance would give 50 percent, and two judges agreed with each other 89.5 percent of the time. So clicks read as relative preferences come fairly close to explicit judgments. Relative evidence of this kind is what [[online-evaluation|online evaluation]] and click-trained rankers are built on.

## Where relevance appears in the course

Each later topic handles relevance in a different way, and the differences are a useful map of the course.

- [[boolean-retrieval|Boolean retrieval]] treats relevance as satisfaction of a logical condition. A document either meets the query or does not, which matches relevance only when the searcher can state the need exactly.
- The [[vector-space-model|vector space model]] replaces the condition with a degree of similarity between query and document. Similarity is a heuristic stand-in for topical relevance, with no explicit model of what relevance is.
- [[retrieval-evaluation|Evaluation]] makes relevance operational through assessors' judgments and builds measures such as precision, recall and nDCG on top of them. Graded judgments enter here, since nDCG rewards placing highly relevant documents above marginally relevant ones.
- [[probabilistic-retrieval|Probabilistic retrieval]] models relevance directly, as a random variable whose probability the system estimates from term statistics. It is the only family of ranking models in the course that names relevance in its equations.
- [[relevance-feedback|Relevance feedback]] uses relevance judgments from the searcher, rather than an assessor, to revise the query. It is the clearest case of a system responding to the searcher's own sense of relevance during a search.
- [[text-classification|Text classification]] reverses the setting: relevance to a standing category is learned from labeled examples, as in spam filtering or routing documents to the right team.

Ultimately a system is built to be useful, and relevance is the measurable stand-in for usefulness. Manning, Raghavan, and Schütze (2008, §8.6.2) call the true objective **user utility**, and note that relevance is a proxy for it. The same distinction returns when the reader of the retrieved passages is a language model ([[evaluating-retrieval-augmented-systems|Evaluating Retrieval-Augmented Systems]]): Salemi and Zamani (2024) score each passage by how well the model performs its task when given that passage alone, which is situational relevance with the model as the reader, and report that human relevance annotations, such as the provenance labels of the KILT benchmark, show only a minor correlation with the quality of the generated output.

## Worked problems

These problems are posed on this article's own examples (the three jaguar documents, the two assessors' twelve documents, and the click rules); none comes from the course text, whose exercises on judgments belong to [[relevance-judgments|the evaluation topic]]. The script `worked_examples.py` recomputes every number.

**Problem 1 (topical judgments against three readers' utility).** A system returns the three jaguar documents in some order. Score each of the six possible orders twice: by topical relevance, as precision at each cutoff, and by utility, as the number of documents each reader reads up to and including the first one that the table marks "yes" for that reader. Find the orders that are best under each score.

*Solution.* Topical judgments score all six orders the same, and utility separates them: two orders are best, two are worst, and no order is best for every reader. All three documents are topically relevant, so precision is $1/1$, $2/2$ and $3/3$ at cutoffs 1, 2 and 3 for every order. For utility, the biologist's only "yes" is the study, the student's is the magazine summary (the report is only "partly"), and the journalist's is every document. The rank of the first useful document, reader by reader:

| Order | Biologist | Student | Journalist | Total |
|---|---|---|---|---|
| report, study, magazine | 2 | 3 | 1 | 6 |
| report, magazine, study | 3 | 2 | 1 | 6 |
| study, report, magazine | 1 | 3 | 1 | 5 |
| study, magazine, report | 1 | 2 | 1 | 4 |
| magazine, report, study | 3 | 1 | 1 | 5 |
| magazine, study, report | 2 | 1 | 1 | 4 |

The two orders that place the report last have the smallest total, 4 documents read across the three readers. The two that place it first have the largest, 6. A topical evaluation calls all six orders perfect. No row is 1, 1, 1, because the biologist and the student need different documents first. That is the computed form of the statement that no single ranking is best for all three people. The totals also depend on a choice the topical score never has to make, which is how to weigh one reader against another.

**Problem 2 (lenient and strict combinations of two assessors).** Voorhees (2000) also built judgment sets from several assessors at once: the union, in which a document is relevant if any assessor marked it, and the intersection, in which all must have. Compute P@5 for S1, S2 and S3 under the union and the intersection of assessors A and B.

*Solution.* The order S1, S2, S3 holds under both, although every score changes. The union is the nine documents a, b, c, d, e, g, j, k, l, and the intersection is the four documents a, c, g, j.

| System | Top five | In the union | P@5, union | In the intersection | P@5, intersection |
|---|---|---|---|---|---|
| S1 | a, c, g, b, d | a, c, g, b, d | $5/5 = 1.0$ | a, c, g | $3/5 = 0.6$ |
| S2 | a, e, j, f, h | a, e, j | $3/5 = 0.6$ | a, j | $2/5 = 0.4$ |
| S3 | f, i, k, l, h | k, l | $2/5 = 0.4$ | none | $0/5 = 0.0$ |

With the two single assessors of the article, that makes four judgment sets. S1 scores 0.8, 0.8, 1.0 and 0.6 under them, S2 scores 0.6, 0.4, 0.6 and 0.4, and S3 scores 0.2, 0.2, 0.4 and 0.0. Within every set the order is S1, S2, S3. Across sets the scores are not comparable: S3 under the union ties S2 under assessor B. As in the article, the example is constructed to show the pattern and does not prove that it holds in general.

**Problem 3 (a strict third assessor).** A third assessor, C, marks only documents a and c relevant. Compute the overlap, the observed agreement and Cohen's kappa between A and C, compare them with the values for A and B, and compute P@5 for the three systems under C.

*Solution.* Assessors A and C have the same observed agreement as A and B, $7/12$, with a lower overlap ($2/7 \approx 0.29$ against $4/9 \approx 0.44$) and a higher kappa ($0.25$ against $0.167$).

- Overlap: both of C's documents are among A's seven, so the intersection has 2 documents and the union 7. The overlap is $2/7$.
- Observed agreement: the assessors agree on the 2 documents both marked relevant and on the 5 that A marked nonrelevant (d, f, h, i, k), none of which C marked. That is $7/12$.
- Chance agreement: A's rate is $7/12$ and C's is $2/12$, so $P(E) = \frac{7}{12} \cdot \frac{2}{12} + \frac{5}{12} \cdot \frac{10}{12} = \frac{14 + 50}{144} = \frac{4}{9}$.
- Kappa: $\kappa = \dfrac{7/12 - 4/9}{1 - 4/9} = \dfrac{5/36}{20/36} = \dfrac{1}{4}$.

The three measures answer different questions, and here they order the two pairs of assessors differently. Raw agreement cannot tell the pairs apart. Overlap looks only at documents someone marked relevant and is lower for the strict assessor. Kappa is higher because an assessor who marks so few documents would agree with A less often by chance. Under C, S1 has a and c in its top five, S2 has a, and S3 has neither: P@5 is 0.4, 0.2 and 0.0, and the order is S1, S2, S3 once more.

**Problem 4 (reading a second click pattern).** A user is shown seven results and clicks l2, l4 and l7, in that order. List the preferences that Click > Skip Above extracts, and those of Last Click > Skip Above.

*Solution.* Click > Skip Above gives seven preferences and Last Click > Skip Above gives four of them. The unclicked results are l1, l3, l5 and l6.

- The click on l2 passed over l1: l2 over l1.
- The click on l4 passed over l1 and l3: l4 over l1, l4 over l3.
- The click on l7 passed over l1, l3, l5 and l6: l7 over each of the four.

That is $1 + 2 + 4 = 7$. The click made last in time is on l7, so the conservative rule keeps only its four preferences. Had the user clicked l7 first and l2 last, the same three clicks would give the conservative rule a single preference, l2 over l1. Neither rule compares two clicked results with each other, and neither says anything about l1, l3, l5 and l6 among themselves. A click lower in the list yields more preferences than one higher up, because more unclicked results lie above it. In the article's example the three clicks gave $0 + 1 + 2 = 3$.

## What we have learned

Relevance is a relationship between a document and a person's need at a moment, not a property of the document. The need reaches the system only as a compromised query, and it shifts as the person searches. The jaguar documents showed that topical, situational and cognitive relevance can disagree on every document, and that order matters once a reader has learned something. The field works with a simplified version (topical, judged by an assessor, binary or graded, document by document), which makes systems comparable. Assessors disagree substantially, yet they tend to rank systems in the same order. In place of judgments, a working system observes proxies, and clicks are best read as relative preferences.

The rest of the course works mostly with topical relevance, binary or graded, because that is what can be modeled and measured. The kinds of relevance it leaves out mark where those models are most likely to fail. The next article, [[history-of-information-retrieval|A History of Information Retrieval]], shows how the field settled on this simplification and on the methods built around it, from the first mechanical selectors to neural rankers.

## References

- Barry, C. L. (1994). User-defined relevance criteria: An exploratory study. *Journal of the American Society for Information Science*, 45(3), 149–159.
- Bates, M. J. (1989). The design of browsing and berrypicking techniques for the online search interface. *Online Review*, 13(5), 407–424.
- Belkin, N. J. (1980). Anomalous states of knowledge as a basis for information retrieval. *Canadian Journal of Information Science*, 5, 133–143.
- Cooper, W. S. (1971). A definition of relevance for information retrieval. *Information Storage and Retrieval*, 7(1), 19–37.
- Harter, S. P. (1992). Psychological relevance and information science. *Journal of the American Society for Information Science*, 43(9), 602–615.
- Hersh, W., Turpin, A., Price, S., Chan, B., Kraemer, D., Sacherek, L., and Olson, D. (2000). Do batch and user evaluations give the same results? In *Proceedings of SIGIR 2000*, 17–24.
- Joachims, T., Granka, L., Pan, B., Hembrooke, H., and Gay, G. (2005). Accurately interpreting clickthrough data as implicit feedback. In *Proceedings of SIGIR 2005*, 154–161.
- Kuhlthau, C. C. (1991). Inside the search process: Information seeking from the user's perspective. *Journal of the American Society for Information Science*, 42(5), 361–371.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 8.1, 8.5, and 8.6. Cambridge University Press.
- Mizzaro, S. (1997). Relevance: The whole history. *Journal of the American Society for Information Science*, 48(9), 810–832.
- Robertson, S. E. (1977). The probability ranking principle in IR. *Journal of Documentation*, 33(4), 294–304.
- Salemi, A., and Zamani, H. (2024). Evaluating retrieval quality in retrieval-augmented generation. In *Proceedings of SIGIR 2024*, 2395–2400.
- Saracevic, T. (1975). Relevance: A review of and a framework for the thinking on the notion in information science. *Journal of the American Society for Information Science*, 26(6), 321–343.
- Saracevic, T. (2007). Relevance: A review of the literature and a framework for thinking on the notion in information science. Part II: Nature and manifestations of relevance. *Journal of the American Society for Information Science and Technology*, 58(13), 1915–1933.
- Taylor, R. S. (1968). Question-negotiation and information seeking in libraries. *College and Research Libraries*, 29(3), 178–194.
- Turpin, A. H., and Hersh, W. (2001). Why batch and user evaluations do not give the same results. In *Proceedings of SIGIR 2001*, 225–231.
- Voorhees, E. M. (2000). Variations in relevance judgments and the measurement of retrieval effectiveness. *Information Processing and Management*, 36(5), 697–716.
- Wilson, P. (1973). Situational relevance. *Information Storage and Retrieval*, 9(8), 457–471.
