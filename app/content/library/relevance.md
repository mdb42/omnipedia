---
title: Relevance
summary: What relevance is and how retrieval makes it measurable. Taylor's four levels of a need and why needs shift during a search; the kinds of relevance (system, topical, cognitive, situational, affective) and how they came to be named, judged on three documents for the query `jaguar habitat loss`; the simplification test collections rely on, and why independence justifies ranking by probability; assessor disagreement from Gull's abandoned test to Voorhees's TREC studies, worked on twelve documents with overlap, kappa and precision at 5; what systems observe instead, with clicks read as relative preferences; and four worked problems.
tags: information retrieval, foundations, relevance, evaluation
parent: information-retrieval-foundations
---

Relevance is a relationship between a document and a person's need at a moment, not a property of the document, and its kinds can disagree on every document. Test collections since Cranfield simplify it: topical, judged by an assessor against a written statement of the need, binary or graded, each document independently, justifying ranking by probability of relevance. On TREC-4 topics the relevant sets of three assessors overlapped by about 0.30 (Voorhees, 2000), yet the assessors ranked systems in nearly the same order: test collections support comparison, not absolute measurement. Clicks read as relative preferences matched explicit judgments 80.8 percent of the time, two judges each other 89.5 percent (34 students, Google; Joachims et al., 2005). Limits: stability holds for averages over topics; batch gains have not always reached users.

Consider three documents returned for the query `jaguar habitat loss`. The first is a 2009 conservation report on deforestation in the jaguar's range. The second is a later peer-reviewed study on the same subject, written for ecologists and dense with population models. The third is a short magazine piece that summarizes the study. All three are about the topic of the query. A conservation biologist who has already read the 2009 report gains nothing from it and wants the study. A high-school student writing a report cannot use the study and wants the magazine piece. A journalist checking a claim may need all three. By topic, then, all three documents are relevant. For a particular reader the answer changes: one document for the biologist, another for the student, all three for the journalist.

That changing answer is what the word needs to capture. **Relevance** is a relationship between a document and a person's need at a particular moment, not a property of the document, and it resists precise definition. It matters because every retrieval model is a method for estimating it and every evaluation measure compares a system's ranking with human judgments of it. A model that estimates the wrong kind of relevance, or an evaluation that measures it with the wrong judge, can look excellent and still fail the people who search.

This page builds on [[what-is-information-retrieval|What Information Retrieval Is]], which defines the information need and the query and separates topical from user relevance. It is the home of the kinds of relevance, of the levels of an information need, and of the assumptions that relevance judgments in evaluation rest on. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] is the home of pooling and of the derivation of the kappa statistic. The page follows Manning, Raghavan, and Schütze (2008, §§8.1, 8.5 and 8.6), Saracevic's two-part review (2007a, 2007b) and Mizzaro's history (1997), with the original papers.

## From need to query: four levels of a need

A need reaches a retrieval system only after several translations, and each loses something. Robert Taylor (1968) described them from the librarian's side of the desk. He drew on open-ended, taped interviews with special librarians and information specialists about how they work out what an inquirer wants (p. 180). From them he described four levels of a need, each a narrower expression of the one before (p. 182):

1. The **visceral** need: an unexpressed and perhaps unconscious sense that something is missing.
2. The **conscious** need: a mental description of the gap, often vague and rambling.
3. The **formalized** need: a rational statement of the question.
4. The **compromised** need: the question as it is actually put to a librarian or a system, shaped by what the person believes the system can answer.

Taylor presents the four as convenient points on a continuum, which "shade into one another" (p. 182), not as separate stages. Even the first is not fixed: the unexpressed need "will change in form, quality, concreteness, and criteria as information is added" (p. 182). At the fourth level, in his words, the question is "recast in anticipation of what the files can deliver" (p. 182).

A query typed into a search box is a compromised need. Its form reflects the searcher's beliefs about how the system works as much as the need itself. People who have learned that search engines match keywords type keywords, and people who expect a conversational system type questions.

Nicholas Belkin (1980) pushed the point further. His **anomalous state of knowledge** (ASK) hypothesis holds that people often search because their knowledge is incomplete, so they cannot fully specify what they need. A known-item search, for a document the searcher can already name, is a different case. The ASK hypothesis concerns searches that begin from a gap the searcher cannot yet describe. Retrieval systems therefore cannot assume that the query fully describes the need. At best it is a partial description, and the system's job includes helping the person discover what they are looking for.

## Needs change while the person searches

A query carries only part of a need, and the need itself moves while the person searches. Taylor (1968, p. 179) had already made the objection. Most experimental work with retrieval systems, he wrote, treats "the inquiry and the relevance of answers as single events. This is mistaken." The classical model of retrieval nevertheless assumes a fixed need. A person submits one query, the system returns one ranking, and the ranking is judged against the need as it was at the start.

Marcia Bates (1989) described searching as **berrypicking**. A person starts with a broad query, reads a few results, and learns new terms and ideas from them. They follow a citation, reformulate, and gradually gather useful pieces from many sources. The need evolves with each step, and the useful result of the search is the accumulated collection, not any single ranked list. Bates (§II) contrasts this with the classic model, in which a single query yields a single output set. Even Gerard Salton's iterative relevance feedback stays inside that model, she argues, because its point was to improve the representation of a static need. A user in such an experiment who changed the query after seeing some documents would have been "unfair", a violation of the experiment's design. Her evidence for the evolving search is earlier research she reviews, mostly in academic settings and especially in the social sciences and humanities. She suggests, without testing it, that many searches outside academia follow the same pattern.

Carol Kuhlthau (1991), studying students as they researched a topic, found that the search process also has an emotional side. Uncertainty and anxiety are highest early, when the topic is still unformed, and confidence rises as a focus emerges. A document that is useless during exploration may become important once the person knows what they are looking for, and the reverse.

What changes during a search is mostly the selection, not the standard of judgment. Saracevic (2007b, p. 2130) summarizes the studies of relevance over time. Users' criteria for judging relevance are fairly stable as a task progresses, while the documents they select change and the weights they give the criteria may shift. As a task becomes more focused, their judgments become more discriminating.

These observations do not invalidate ranked retrieval, but they explain several features of practical systems:

- query suggestions, related searches and snippets support reformulation;
- [[relevance-feedback|relevance feedback]] uses documents the searcher has judged to revise the query, which in Salton's design, in Bates's reading (1989, §II), refines the representation of a need assumed not to change;
- session-aware ranking treats a sequence of queries as evidence about a single developing need.

They also mark a limit of laboratory evaluation, which typically scores one query at a time against fixed judgments.

## Kinds of relevance, and how they came to be named

A need that is partial and shifting can still be judged against a document, but the judgment depends on what is asked about the document, and the field took decades to separate the questions. Saracevic (2007a, pp. 1928–1929) traces the first separation to two papers Brian Vickery gave at the 1958 International Conference on Scientific Information (Mizzaro, 1997, p. 816). Published in 1959, they distinguished "user relevance" from relevance to a sought subject. Most later distinctions refine one side of that pair. Saracevic's reviews of the literature (1975, 2007a, 2007b) and Stefano Mizzaro's history (1997) are the standard guides. The kinds below follow Saracevic's summary (2007a, p. 1931). This page uses it because its five kinds separate what a system can estimate from what it cannot.

**System relevance**, also called algorithmic relevance, is relevance as a system estimates it. It is usually expressed as the score a ranking function assigns to a document for a query. It is computed, objective in the sense of being reproducible, and only a proxy for the others. Its scale depends on the model. A cosine similarity of 0.8 and a BM25 score of 8 are not comparable, and neither is a probability.

**Topical relevance** is whether a document is about the subject of the query. William Cooper (1971) gave an early formal account, which he called logical relevance, in terms of whether a document contains a statement that bears logically on the question. In Mizzaro's statement of the definition (1997, pp. 815–816), a sentence is relevant to a question if it belongs to a minimal set of premises from which an answer to the question, or its negation, follows. A document is relevant if any of its sentences is. Logical relevance is stricter than topicality. A document can share the subject of a question without containing anything from which an answer follows. Topicality is the kind of relevance most classical retrieval models target, because word overlap is evidence of shared subject matter.

Cooper's definition relates sentences to a question, with no reader in it, and the next attempts put the reader back. In later papers, Mizzaro (1997, pp. 816–817) reports, Cooper himself argued that a retrieval system should be evaluated by utility, which depends on factors beyond topic such as accuracy, credibility, recency and authorship.

**Situational relevance**, a term from Patrick Wilson (1973), is whether a document bears on the person's actual situation: their task, their decision, and what they already know. Wilson built it as an improvement on Cooper's definition, adding the person's situation, their stock of information and their goals, and arguing that probable and inductive inference must supplement Cooper's deductive logic (Mizzaro, 1997, p. 816). A document can be topically relevant and situationally useless, because the reader already knows its contents or because it is too elementary or too advanced. Saracevic (2007a, p. 1931) treats situational relevance and utility as one kind.

**Cognitive relevance**, also called psychological relevance (Harter, 1992), is whether the document changes the reader's state of knowledge. Saracevic (2007a, p. 1931) also calls it pertinence. This definition makes relevance depend on reading order. The second of two documents saying the same thing is less relevant than the first, because the reader has already learned what it says. Harter draws the consequence that being on the topic is neither necessary nor sufficient for being relevant (as summarized by Mizzaro, 1997, p. 821).

**Affective relevance** refers to the effect a document has on the reader's motivation, interest or satisfaction. Saracevic (2007a, p. 1930) added it to the list in 1996, after Kuhlthau's model of the search process had shown affective as well as cognitive aspects. He calls it contentious: Cosijn and Ingwersen (2000) placed affective relevance not among the kinds but as a dimension, like time, running through them (as reported by Saracevic, 2007a, p. 1930).

Whether topical relevance underlies the others is still argued. In one view, which Saracevic (2007a, p. 1931) illustrates with Soergel's definitions, the kinds are nested. A document is pertinent if it is topically relevant and suited to the user, and useful if it is pertinent and tells the user something new. In the other view, documents can be relevant beyond their topic, by what a reader can infer from them. Saracevic labels topical relevance "weak" relevance and the relevance people derive beyond it "strong", and concludes that systems construct the weak kind, since word-based retrieval aims at topical relevance (pp. 1930–1931).

When people are asked how they actually judge documents, they name many criteria besides topic. Carol Barry (1994) interviewed 18 academic users about documents retrieved for their own work and sorted the criteria they named into 23 categories in seven groups (Saracevic, 2007b, p. 2128; Mizzaro, 1997, p. 822). They include the depth and scope of a document, its novelty to the reader, the reputation of its author and source, its recency and its clarity, and whether it was available to obtain. Relevance as people experience it is a combination of these factors, and people weight them differently for different tasks.

### The three jaguar documents judged by each kind

The three jaguar documents make the kinds concrete. Suppose the conservation biologist has already read the 2009 report, the student is writing for a general audience, and the journalist is checking a figure quoted in the press.

**Example (three readers, three documents).** The three readers agree on none of the three documents. The table shows why.

| Document | Topical | Biologist | Student | Journalist |
|---|---|---|---|---|
| 2009 conservation report | yes | no: already read | partly: dated, but readable | yes: the original source of the figure |
| Later peer-reviewed study | yes | yes: new results | no: too technical | yes: the current figure |
| Magazine summary | yes | no: nothing new | yes: written for this reader | yes: shows how the figure was reported |

Every cell in the Topical column is "yes". An assessor judging topicality alone would mark all three documents relevant, and so would a system that matches *jaguar*, *habitat* and *loss*. The other columns are situational judgments, and on every one of the three documents at least two of the readers disagree. No single ranking of the three is best for all three people, and no system that sees only the query can tell which person is asking.

Cognitive relevance adds an ordering effect. Once the biologist has read the study, the magazine summary carries nothing new, so its value depends on what came before it in the list. Had the magazine piece come first, it would have told the biologist something, and the study would still have added detail. Relevance in this sense belongs to a sequence of documents, not to a document alone. That is exactly what the field's standard simplification sets aside.

## The simplification test collections rely on

A system cannot observe a person's situation, prior knowledge or emotional state, so to make retrieval tractable to build and to measure, the field has worked mostly with a narrower notion of relevance. The Cranfield experiments of the 1960s made it operational, and every test collection since has carried it (see [[history-of-information-retrieval|A History of Information Retrieval]]). In this version:

- relevance is **topical**, judged against a written statement of the need rather than the need itself;
- it is judged by an **assessor**, who is often not the person who had the need;
- it is **binary** (relevant or not) or **graded** on a small scale (for example, not relevant, relevant, highly relevant);
- each document is judged **independently** of the others.

Saracevic (2007b, p. 2132) states the assumptions of Cranfield-style evaluation as five postulates: topical, binary (with any gradations collapsed) and independent, as above, and two that the list leaves implicit. Judgments are **stable**: they do not change as the judge's knowledge or task changes. And they are **consistent**: different judges would agree, or their disagreement would not affect the ranking of systems. Where only a pool of documents is judged (**pooling**: judging only the documents that some system ranked highly), a sixth assumption is that the pool contains all the relevant ones. He calls the postulates "stringent laboratory assumptions, easily challenged", and also notes that tests built on them produced numerous advanced retrieval procedures and systems over decades (pp. 2132–2133). Manning, Raghavan, and Schütze (2008, §8.5.1) list the same problems in their own terms: independence, binary assessments, relevance treated as absolute and objective, and information needs assumed not to change as the user reads.

The six Arctic documents of [[what-is-information-retrieval|What Information Retrieval Is]] were judged exactly this way: one yes or no per document, against a written statement of the thesis student's need, each document on its own.

Independence here means that an assessor judges each document without regard to the other documents seen. It is a different assumption from the statistical independence of terms used by the [[binary-independence-model|Binary Independence Model]].

Independence is the assumption with the largest consequence for ranking. If each relevant document is worth the same whatever is ranked above it, the best ranking simply sorts documents by their individual probability of relevance. That is the [[probability-ranking-principle|Probability Ranking Principle]] (Robertson, 1977). The argument behind the sentence is short. The expected number of relevant documents among the top $k$ is the sum of their $k$ probabilities of relevance, and that sum is largest when it contains the $k$ largest probabilities, which is what sorting places first, for every $k$ at once. The Probability Ranking Principle proves it step by step in its section "Why the ordering is optimal", by showing that exchanging any adjacent pair that is out of order raises the expected count at one cutoff and lowers it at none.

Cognitive relevance violates the assumption. Ten near-duplicate copies of the best document would each be judged relevant. But a ranking that lists all ten serves the reader worse than one that lists the best document followed by nine different ones. Manning, Raghavan, and Schütze (2008, §8.5.1) name this the gap between relevance and **marginal relevance**, whether a document still adds something after the reader has seen others, and note that duplicates are common on the web. Methods for result **diversification** and **novelty** address it directly ([[result-diversification|Result Diversification]] proves their properties), and so do evaluation measures that penalize redundancy. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] works one such method on the query `jaguar`.

The simplification is not naive. It makes it possible to compare two systems on the same queries with the same judgments, which is the basis of the experimental method described in [[retrieval-evaluation|Retrieval Evaluation]]. Whether systems that score better under the simplified definition also serve real users better is less certain. User studies have found that improvements measured this way do not always produce better performance on real search tasks (Hersh et al., 2000; Turpin and Hersh, 2001). In the first of these, an Okapi weighting raised average precision by 81 percent over a TF-IDF baseline in batch runs on earlier TREC interactive-track data (Hersh et al., 2000, Table 1). Then 24 searchers, 12 librarians and 12 graduate students, used both systems on new topics, scored by instance recall, the share of a topic's distinct answers a searcher found. The Okapi system's 18.2 percent advantage in instance recall was not statistically significant (§3).

## Assessors disagree, and system rankings hold

Cranfield-style test collections keep one judge per document, and the field learned early that the choice of judge matters. Saracevic (2007b, p. 2134) recounts the first evaluation that met the problem. Gull (1956) reported a comparison of two competing indexing systems, in which two groups searched the same 98 requests over the same 15,000 documents and each judged relevance separately. One group found 2,200 relevant documents and the other 1,998. The first had judged 1,640 documents relevant that the second had not, and the second 980 that the first had not. After the groups reconciled their judgments, they still agreed only 30.9 percent of the time, and the test was abandoned.

The 1960s made the disagreement an object of study. Cuadra and Katter (1967) identified 38 variables that affect relevance judgments, among them the style, specificity and difficulty of documents. They grouped them into classes that include the judge, the judgment situation and the way the judgment is expressed. Rees and Schultz (1967) found about 40 and reported that judgments were inconsistent (Mizzaro, 1997, pp. 817–818). Cuadra and Katter's finding that judgments are affected by the conditions around them put in question whether human judgment could serve as a reliable standard (Mizzaro, 1997, p. 817). Lesk and Salton (1968) asked a different question: not whether judges agree but whether it matters. Eight judges posed 48 queries to the SMART system over 1,268 abstracts and judged them; eight new judges then rejudged the queries. The two sets agreed on about 30 percent, yet three retrieval techniques kept a stable order under all four judgment sets: each set alone, their intersection and their union (Saracevic, 2007b, p. 2135).

Ellen Voorhees (2000) repeated the test at TREC scale. On each of the 49 TREC-4 topics, two secondary assessors rejudged up to 200 documents the primary assessor had judged relevant and 200 judged nonrelevant. Then 33 retrieval systems were scored under the different judgment sets (Saracevic, 2007b, pp. 2135–2136). The sets of documents that different assessors marked relevant overlapped by less than half. The size of the intersection of the three relevant sets divided by the size of their union averaged about 0.30. For pairs of assessors the overlap was higher, up to about 0.49: Voorhees's presentation of the study gives 0.421, 0.494 and 0.426 for the three pairs and 0.301 for all three (Voorhees, 1998, slide 7, "Quantifying Assessor Agreement"). A second study, in which assessors at the University of Waterloo rejudged 50 TREC-6 topics, gave an overlap of 33 percent (Saracevic, 2007b, p. 2136). Adding a judge can only shrink an intersection and enlarge a union, so overlap tends to fall as judges are added. Saracevic (2007b, p. 2137) reports the same pattern across studies, with overlap between different populations of judges hovering around 30 percent.

Disagreement on this scale did little to the comparison of systems. When Voorhees ranked the participating retrieval systems by their scores under each assessor's judgments, the ranking of systems barely changed. Absolute scores moved substantially, but the order of systems was stable. She concludes that "the relative performance of different retrieval strategies is stable despite marked differences in the relevance judgments used to define perfect retrieval" (Voorhees, 2000, p. 714, as quoted by Saracevic, 2007b, p. 2136). Swaps did occur, with a small probability. In presenting the study, Voorhees gave three reasons (1998, slide 17, "Why Is Relative Effectiveness Stable?"). Effectiveness is averaged over many topics. Most topics have a core set of relevant documents on which assessors agree. And retrieval systems rank that core above the more marginal documents. On that account, assessors disagree mostly about marginal documents, which systems tend to rank below the core, so the disagreement moves scores more than it moves the order of systems. This is why test collections remain useful even though their judgments are not "true" in any absolute sense. They support comparison between systems, not absolute measurement of quality.

A small constructed example shows what an overlap of that size means. Two assessors judge the same twelve pooled documents, labeled a to l, for one topic. Assessor A marks seven relevant, assessor B six:

| | Relevant documents | Count |
|---|---|---|
| Assessor A | a, b, c, e, g, j, l | 7 |
| Assessor B | a, c, d, g, j, k | 6 |
| Both | a, c, g, j | 4 |
| Either | a, b, c, d, e, g, j, k, l | 9 |

The overlap is $4/9 \approx 0.44$, inside the range Voorhees measured for pairs. The assessors agree on only four of the nine documents that either of them thought relevant, and each would call the other's judgments wrong on five documents.

The same table gives the kappa statistic, which [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] derives: the agreement the two assessors reached beyond what chance would produce, as a share of the most they could have reached. The assessors agree on seven of the twelve documents: the four both marked relevant and the three neither did (f, h and i). So the observed agreement is $P(A) = 7/12 \approx 0.583$. Assessor A marks $7/12$ of the documents relevant and assessor B $6/12$. If each judged at random at those rates, they would agree with probability

$$P(E) = \frac{7}{12} \cdot \frac{6}{12} + \frac{5}{12} \cdot \frac{6}{12} = \frac{42 + 30}{144} = 0.5,$$

and

$$\kappa = \frac{P(A) - P(E)}{1 - P(E)} = \frac{7/12 - 1/2}{1/2} = \frac{1}{6} \approx 0.167.$$

This is Cohen's form of the statistic, which uses each assessor's own rate. Manning, Raghavan, and Schütze (2008, §8.5) pool the two rates into one. Both forms are in use, and they present the pooled one because it is more conservative when judges differ systematically. Here the pooled rate is $p = 13/24$, which gives $P(E) = (13/24)^2 + (11/24)^2 = 290/576 \approx 0.503$ and $\kappa \approx 0.161$. Either way the agreement is far below 0.67. Manning, Raghavan, and Schütze (2008, §8.5) call kappa between 0.67 and 0.8 fair agreement and treat agreement below 0.67 as a dubious basis for an evaluation, adding that the cutoffs depend on the purpose. An overlap of 0.44 is poor agreement by this measure as well. The same section reports that, by kappa, agreement in TREC and in medical collections normally falls in the fair range, without saying which TREC judgments the statement rests on. That figure and Voorhees's 0.30 are not measured alike: 0.30 is the overlap of three assessors, and kappa compares two. For two assessors, write $a$ for the documents both judged relevant, $b$ and $c$ for those only one of them judged relevant, and $d$ for those both rejected. Then $\kappa = 2(ad - bc)/\big((a+b)(b+d) + (a+c)(c+d)\big)$. As $d$ grows, kappa rises toward $2a/(2a+b+c)$, which equals $2J/(1+J)$ for their overlap $J = a/(a+b+c)$, and it never passes that bound. Shared rejections therefore raise kappa only so far: they cannot by themselves turn a poor overlap into fair agreement. For assessors A and B ($a = 4$, $b = 3$, $c = 2$, $d = 3$) the bound is $8/13 \approx 0.615$, against the actual $1/6$. For Voorhees's pair overlaps of 0.421, 0.494 and 0.426 it is about 0.59, 0.66 and 0.60, all below the 0.67 where fair agreement begins (this page's arithmetic, checked by its script). [[measures-of-agreement|Measures of Agreement: Cohen's Kappa]] extends kappa to more than two grades, weights it for ordered grades and gives its standard error, applied to the relevance grades behind this site's search evaluation.

Now score three systems by **precision at 5** (P@5), the fraction of each system's top five that is relevant, under each assessor's judgments.

**Example (poor agreement, same order of systems).** With agreement this poor, the three systems still come out in the same order under both assessors:

| System | Top five | P@5 under A | P@5 under B |
|---|---|---|---|
| S1 | a, c, g, b, d | 0.8 | 0.8 |
| S2 | a, e, j, f, h | 0.6 | 0.4 |
| S3 | f, i, k, l, h | 0.2 | 0.2 |

S2's score falls by a third when the judges change, yet the order of the systems is S1, S2, S3 under both. That is the pattern Voorhees found at scale, across many topics and real assessors. The example is built to show it and establishes nothing by itself. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] repeats the experiment on the Cranfield collection with simulated second assessors. There, random disagreement swaps only systems with nearly equal scores, but an assessor whose disagreements happen to favor one system can reorder the comparison.

The stability has limits, and the same studies mark them. Saracevic (2007b, pp. 2135, 2138) found six studies of the question over some four decades. He calls the conclusion of no effect counter-intuitive and borne out by a small number of experiments, and notes that averaging over topics affects or even explains it. On single queries the judge matters: Burgin (1992) found no noticeable difference in overall performance across four sets of judgments but many differences on single queries. Wallis and Thom (1996), with seven queries and two new judges, found that the two techniques they compared did not rank the same way under every set, although their scores stayed close. And when only highly relevant documents count, the order of systems changes. Voorhees (2001) found that the systems best at finding highly relevant documents are not the ones best at finding relevant documents in general (Saracevic, 2007b, p. 2136).

Two words from measurement keep the findings apart. Voorhees's result concerns **reliability**, whether comparisons are stable when the judges change; the user studies of Hersh and Turpin concern **validity**, whether those comparisons predict how well people complete real tasks.

## What systems can observe in place of the need

Assessors are an expensive, offline answer, and a working system answering a query has no assessor at all. Since the need itself is hidden, it estimates relevance from signals it can observe. Each signal approximates some kind of relevance and misses others.

| Signal | What it approximates | What it misses |
|---|---|---|
| Query terms in the document, weighted by rarity | Topical relevance | Synonyms; whether the document is new to the reader or useful to them |
| Links and citations pointing to the document | Authority, popularity | Topicality; newer documents not yet linked |
| Freshness | Timeliness | Older documents that remain the best source |
| Clicks, dwell time, reformulations | Users' revealed preferences | Clicks reflect position and snippet appeal, not only relevance |
| The person's history and location | Situational relevance | Needs that depart from past behavior |

Click data deserves particular caution. People click the top results more often whatever they contain, so a raw click count largely measures where a result was shown. Joachims and colleagues (2005) studied this with eye-tracking on Google's results pages. In the first phase of their study, 34 undergraduates answered ten questions, and for 29 of them the authors recorded which result summaries they looked at before clicking (§3). Users' first clicks fell substantially more often on the first result than on the second, although they viewed the two summaries almost equally often (§4.1). The authors call this a "trust bias" (§5.2.1). Their conclusion is that clicks are informative mainly as *relative* judgments. People tend to scan results from the top down, so a click on the third result after passing over the first two suggests that the third was preferred to the two above it. Treating clicks as absolute relevance labels trains a system to repeat its own past rankings. [[learning-from-clicks|Learning from Clicks]] shows how a ranker can still be trained on logged clicks, by weighting each click by the inverse of the chance that its position was examined.

Joachims and colleagues turned that observation into explicit rules for reading clicks (2005, §5.3). The simplest, "Click > Skip Above", says that a clicked result is preferred to every result ranked above it that was not clicked. Their own example is a ranking of seven results in which the user clicks the first, third and fifth.

**Example (Click > Skip Above on clicks at l1, l3 and l5).** The rule produces three preferences: l3 over l2, l5 over l2, and l5 over l4. Each clicked result is preferred to each unclicked result above it, and l1 has nothing above it.

{{figure: click-preferences.svg | The Click > Skip Above rule on the example of Joachims and colleagues: seven results, clicks on l1, l3 and l5. Each arrow points from a clicked result to an unclicked result above it, giving three preferences: l3 over l2, l5 over l2, and l5 over l4. Notice what gets no arrow: l1, since nothing above it was passed over, and l6 and l7, which the user may never have read.}}

The rule extracts three preferences and no absolute judgments. It does not say that l1 is relevant, only that nothing suggests it was worse than what lay below it. It says nothing at all about results below the last click. Joachims and colleagues also define more conservative variants. "Last Click > Skip Above" reads preferences only from the click made last in time, on the reasoning that later clicks are better informed. If the user clicked l5 last, as Joachims and colleagues assume in their example, it leaves two of the three: l5 over l2 and l5 over l4.

The preferences come fairly close to explicit judgments. In the first phase of the study, preferences extracted by Click > Skip Above agreed in direction with judges' explicit preferences between result summaries 80.8 percent of the time (2005, Table 4, whose error bar of 3.6 points is the larger side of a 95 percent binomial confidence interval). Chance would give 50 percent, and two judges agreed with each other 89.5 percent of the time. Last Click > Skip Above agreed 83.1 percent of the time, a difference the authors found significant in the first phase but not the second. Under rankings the authors had deliberately degraded, by swapping or reversing Google's top results, the accuracy of Click > Skip Above did not change significantly (§5.3). The participants were students at one university searching one engine, so the numbers describe that setting. Relative evidence of this kind is what [[online-evaluation|online evaluation]] and click-trained rankers are built on.

## How ranking models and measures stand in for relevance

Each family of ranking models, and each evaluation measure, adopts its own operational version of relevance, and comparing them shows which kinds each one can and cannot represent.

- [[boolean-retrieval|Boolean retrieval]] treats relevance as satisfaction of a logical condition. A document either meets the query or does not, which matches relevance only when the searcher can state the need exactly.
- The [[vector-space-model|vector space model]] replaces the condition with a degree of similarity between query and document. Similarity is a heuristic stand-in for topical relevance, with no explicit model of what relevance is.
- [[retrieval-evaluation|Evaluation]] makes relevance operational through assessors' judgments and builds measures such as precision, recall and nDCG on top of them. Graded judgments enter here, since nDCG rewards placing highly relevant documents above marginally relevant ones.
- [[probabilistic-retrieval|Probabilistic retrieval]] models relevance directly, as a random variable whose probability the system estimates from term statistics. Of the ranking models listed here, it is the only one that names relevance in its equations.
- [[relevance-feedback|Relevance feedback]] uses relevance judgments from the searcher, rather than an assessor, to revise the query. It is the clearest case of a system responding to the searcher's own sense of relevance during a search.
- [[text-classification|Text classification]] reverses the setting: relevance to a standing category is learned from labeled examples, as in spam filtering or routing documents to the right team.

Ultimately a system is built to be useful, and relevance is the measurable stand-in for usefulness. Manning, Raghavan, and Schütze (2008, §8.6.2) describe the true objective as **user utility**, aggregate user happiness, and note that because it is elusive to measure, the standard methodology uses the relevance of search results as its proxy. The same distinction returns when the reader of the retrieved passages is a language model ([[evaluating-retrieval-augmented-systems|Evaluating Retrieval-Augmented Systems]]). Salemi and Zamani (2024) score each passage by how well the model performs its task when given that passage alone. In this page's terms, that is situational relevance with the model as the reader. They report (§1) that human relevance annotations, such as the provenance labels of the KILT benchmark, show only a minor correlation with the quality of the generated output.

## Terms used on this page

- **Relevance**: a relationship between a document and a person's need at a moment.
- **Visceral, conscious, formalized and compromised need**: Taylor's four levels of a need, from an unexpressed sense of a gap to the question as put to a system.
- **Anomalous state of knowledge** (ASK): a gap in knowledge that the searcher cannot yet describe.
- **Berrypicking**: Bates's model of a search whose need evolves and whose result is gathered piece by piece.
- **System (algorithmic) relevance**: the score a system assigns. **Topical relevance**: whether a document is about the query's subject. **Logical relevance**: Cooper's formal version of topicality.
- **Situational relevance** (utility): whether a document bears on the person's task and situation. **Cognitive relevance** (pertinence, psychological relevance): whether it changes what the reader knows. **Affective relevance**: its effect on motivation or satisfaction.
- **Marginal relevance**: what a document adds after the documents already seen.
- **Assessor**: a person who judges relevance for a test collection. **Overlap**: the intersection of assessors' relevant sets divided by their union.
- **Kappa**: agreement beyond chance, as a share of the most possible. **P@5**: the fraction of the top five results that is relevant.
- **Reliability** and **validity**: whether comparisons survive a change of judges, and whether they predict how people fare on real tasks.
- **Click > Skip Above**: the rule that a clicked result is preferred to every unclicked result above it.
- **User utility**: the satisfaction a system actually gives, for which relevance is the proxy.

## Worked problems

These problems are posed on this page's own examples (the three jaguar documents, the two assessors' twelve documents, and the click rules). The script `tools/experiments/foundations/worked_examples.py` recomputes every number.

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

With the two single assessors, that makes four judgment sets. S1 scores 0.8, 0.8, 1.0 and 0.6 under them, S2 scores 0.6, 0.4, 0.6 and 0.4, and S3 scores 0.2, 0.2, 0.4 and 0.0. Within every set the order is S1, S2, S3. Across sets the scores are not comparable: S3 under the union ties S2 under assessor B. As with the two single assessors, the example is constructed to show the pattern and does not establish that it holds in general.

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

That is $1 + 2 + 4 = 7$. The click made last in time is on l7, so the conservative rule keeps only its four preferences. Had the user clicked l7 first and l2 last, the same three clicks would give the conservative rule a single preference, l2 over l1. Neither rule compares two clicked results with each other, and neither says anything about l1, l3, l5 and l6 among themselves. A click lower in the list yields more preferences than one higher up, because more unclicked results lie above it. In the example of Joachims and colleagues, the three clicks at l1, l3 and l5 gave $0 + 1 + 2 = 3$.

## Relevance supports comparison, not absolute measurement

Relevance depends on who judges, when, and what they have already read, and it becomes measurable only when those are held fixed. Taylor objected in 1968 to treating relevance as a single event, and Bates argued that even relevance feedback assumed a need that does not move. The jaguar documents changed their answer with the reader and with the order of reading. Gull's two groups could not agree on which documents were relevant. Test collections fix the judge, the moment and the order by assumption. What survives the fixing is not a true score for any system but an order among systems, averaged over topics. Lesk and Salton found it with three techniques and Voorhees with dozens of TREC systems, and Voorhees attributed it to averaging and to a core of relevant documents on which assessors agree and which systems rank first. The order is weaker where that mechanism weakens: on single topics, for highly relevant documents, and for real users at real tasks. Clicks follow the same logic, since they yield preferences between results rather than labels for them. The kinds of relevance the simplification leaves out mark where the models built on it are most likely to fail.

Other pages take each part further. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] derives kappa, simulates pooling and a second assessor on Cranfield, and shows when a change of assessor does reorder systems. [[measures-of-agreement|Measures of Agreement: Cohen's Kappa]] extends kappa to graded judgments. [[probability-ranking-principle|The Probability Ranking Principle]] proves why independence makes sorting by probability optimal, and [[result-diversification|Result Diversification]] treats what to do when it fails. [[retrieval-evaluation|Retrieval Evaluation]] builds the measures on the simplified judgments. [[learning-from-clicks|Learning from Clicks]] and [[online-evaluation|Online Evaluation]] turn relative click evidence into training and comparison. [[evaluating-retrieval-augmented-systems|Evaluating Retrieval-Augmented Systems]] takes up the case where the reader is a language model. [[history-of-information-retrieval|A History of Information Retrieval]] shows how the field settled on this simplification and on the methods built around it, from the first mechanical selectors to neural rankers.

## References

- Barry, C. L. (1994). User-defined relevance criteria: An exploratory study. *Journal of the American Society for Information Science*, 45(3), 149–159.
- Bates, M. J. (1989). The design of browsing and berrypicking techniques for the online search interface. *Online Review*, 13(5), 407–424. Section numbers follow the version on the author's website.
- Belkin, N. J. (1980). Anomalous states of knowledge as a basis for information retrieval. *Canadian Journal of Information Science*, 5, 133–143.
- Burgin, R. (1992). Variations in relevance judgments and the evaluation of retrieval performance. *Information Processing and Management*, 28(5), 619–627. Cited from Saracevic (2007b); not read for this page.
- Cosijn, E., and Ingwersen, P. (2000). Dimensions of relevance. *Information Processing and Management*, 36(4), 533–550. Cited from Saracevic (2007a); not read for this page.
- Cooper, W. S. (1971). A definition of relevance for information retrieval. *Information Storage and Retrieval*, 7(1), 19–37.
- Cuadra, C. A., and Katter, R. V. (1967). Opening the black box of "relevance". *Journal of Documentation*, 23(4), 291–303. Cited from Mizzaro (1997) and Saracevic (2007b); not read for this page.
- Gull, C. D. (1956). Seven years of work on the organization of materials in the special library. *American Documentation*, 7(4), 320–329. Cited from Saracevic (2007b); not read for this page.
- Harter, S. P. (1992). Psychological relevance and information science. *Journal of the American Society for Information Science*, 43(9), 602–615.
- Hersh, W., Turpin, A., Price, S., Chan, B., Kraemer, D., Sacherek, L., and Olson, D. (2000). Do batch and user evaluations give the same results? In *Proceedings of SIGIR 2000*, 17–24.
- Joachims, T., Granka, L., Pan, B., Hembrooke, H., and Gay, G. (2005). Accurately interpreting clickthrough data as implicit feedback. In *Proceedings of SIGIR 2005*, 154–161.
- Kuhlthau, C. C. (1991). Inside the search process: Information seeking from the user's perspective. *Journal of the American Society for Information Science*, 42(5), 361–371.
- Lesk, M. E., and Salton, G. (1968). Relevance assessments and retrieval system evaluation. *Information Storage and Retrieval*, 4(4), 343–359. https://doi.org/10.1016/0020-0271(68)90029-6. Cited from Saracevic (2007b) and Mizzaro (1997); not read for this page.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 8.1, 8.5, and 8.6. Cambridge University Press.
- Mizzaro, S. (1997). Relevance: The whole history. *Journal of the American Society for Information Science*, 48(9), 810–832.
- Rees, A. M., and Schultz, D. G. (1967). *A Field Experimental Approach to the Study of Relevance Assessments in Relation to Document Searching*. Western Reserve University. Cited from Mizzaro (1997); not read for this page.
- Robertson, S. E. (1977). The probability ranking principle in IR. *Journal of Documentation*, 33(4), 294–304.
- Salemi, A., and Zamani, H. (2024). Evaluating retrieval quality in retrieval-augmented generation. In *Proceedings of SIGIR 2024*, 2395–2400.
- Saracevic, T. (1975). Relevance: A review of and a framework for the thinking on the notion in information science. *Journal of the American Society for Information Science*, 26(6), 321–343.
- Saracevic, T. (2007a). Relevance: A review of the literature and a framework for thinking on the notion in information science. Part II: Nature and manifestations of relevance. *Journal of the American Society for Information Science and Technology*, 58(13), 1915–1933.
- Saracevic, T. (2007b). Relevance: A review of the literature and a framework for thinking on the notion in information science. Part III: Behavior and effects of relevance. *Journal of the American Society for Information Science and Technology*, 58(13), 2126–2144.
- Taylor, R. S. (1968). Question-negotiation and information seeking in libraries. *College and Research Libraries*, 29(3), 178–194.
- Turpin, A. H., and Hersh, W. (2001). Why batch and user evaluations do not give the same results. In *Proceedings of SIGIR 2001*, 225–231.
- Voorhees, E. M. (1998). Variations in relevance judgments and the measurement of retrieval effectiveness [presentation slides for the SIGIR '98 paper of the same title, *Proceedings of SIGIR '98*, 315–323]. National Institute of Standards and Technology. https://www-nlpir.nist.gov/works/presentations/sigirdvi/ (slides 7 and 17).
- Voorhees, E. M. (2000). Variations in relevance judgments and the measurement of retrieval effectiveness. *Information Processing and Management*, 36(5), 697–716. Not read for this page; its figures are checked against Voorhees (1998) and Saracevic (2007b, pp. 2135–2136).
- Voorhees, E. M. (2001). Evaluation by highly relevant documents. In *Proceedings of SIGIR 2001*, 74–82. https://doi.org/10.1145/383952.383963. Cited from Saracevic (2007b); not read for this page.
- Wallis, P., and Thom, J. A. (1996). Relevance judgements for assessing recall. *Information Processing and Management*, 32(3), 273–286. Cited from Saracevic (2007b); not read for this page.
- Wilson, P. (1973). Situational relevance. *Information Storage and Retrieval*, 9(8), 457–471.
