---
title: Test Collections and the Cranfield Paradigm
summary: How a fair comparison of retrieval systems is built. The three parts of a test collection and why judgments follow the written need rather than the query; how Cleverdon's team judged Cranfield, and what even exhaustive screening missed; the distributed collection's contents, measured by script, including its undefined code −1; how complete judging gave way to TREC's pools and MS MARCO's shallow labels; four rules for fair use, with an experiment in which a BM25 setting tuned on half of Cranfield's queries loses most of its gain on the other half; what the scores leave out of user utility; four worked problems.
tags: information retrieval, evaluation, test collections, TREC
parent: retrieval-evaluation
---

A test collection fixes documents, written information needs, and relevance judgments made against the needs, not query words (Manning, Raghavan and Schütze, 2008, §8.1). Cranfield's distributed form has 1,400 abstracts and 225 queries judged exhaustively: 1,612 relevant pairs, median 6 per query, so per-query scores are coarse. Yet exhaustive screening found only 517 of the 711 relevant judgments not drawn from the questioners' citations (Cleverdon, Mills and Keen, 1966, p. 31). TREC judges pools of top-ranked documents; MS MARCO, editors' marks on about ten passages per question. Over 30 random splits of Cranfield, the best of 35 BM25 settings gained over the default a median 0.0071 in MAP where chosen and 0.0020 on held-out queries. Limits: one collection and grid; the reading of Cranfield's code −1 is the site's.

Stemming looks like a clear improvement on the Cranfield collection. With the Porter stemmer, BM25's mean average precision over 225 queries rises from 0.282 to 0.307. Yet the same change makes 83 of those queries worse, one of them by 0.45 in average precision. Whether the stemmer "helps" is a statement about a particular set of documents, a particular set of needs, and particular people's decisions about which documents meet each need. Fix those three, share them, and anyone can rerun the comparison and get the same numbers. Leave any of them to the person running the experiment, and two people testing the same stemmer can reach different answers without either making a mistake.

That fixed and shared apparatus is a **test collection**: a document collection, a set of information needs each written out in full, and relevance judgments recording which documents meet each need. Running systems against test collections and comparing their scores is the **Cranfield paradigm**, after the experiments Cyril Cleverdon led at the College of Aeronautics, Cranfield, beginning in the late 1950s (Manning, Raghavan and Schütze, 2008, §§8.2 and 8.8). Manning, Raghavan and Schütze call retrieval "a highly empirical discipline", in which new techniques must show "superior performance ... on representative document collections" (chapter 8, introduction). The Cranfield comparisons of ranking methods in [[comparing-ranking-models|Comparing Ranking Models]] and [[relevance-feedback|Relevance Feedback]] are measurements of this kind, so what the collection contains and how it was judged limits what they can show.

This page assumes the vocabulary of [[what-is-information-retrieval|What Information Retrieval Is]] (information need, query, relevance), its six Arctic documents, and the simplified notion of relevance that [[relevance|Relevance]] describes. It is the home of the test collection, of the Cranfield judgments and the distributed collection, and of pooling's origins. [[history-of-information-retrieval|A History of Information Retrieval]] tells the Cranfield experiments and TREC as events in the field's history; this page tells how their judgments were built. It follows Manning, Raghavan and Schütze (2008, §§8.1, 8.2, 8.5 and 8.6), Sanderson's survey of test-collection evaluation (2010, chapters 2, 3 and 6), and Cleverdon, Mills and Keen's report on building the Cranfield collection (1966, chapter 3).

## The three parts of a test collection

A test collection has three parts (Manning, Raghavan and Schütze, 2008, §8.1):

1. **A document collection.** A fixed set of documents, from 1,400 abstracts in Cranfield to millions of web pages and passages in the collections below.
2. **A set of information needs.** Each need is written out in full, not only as a query. Results vary so much from one need to another that a score has to be averaged over many. Manning, Raghavan and Schütze give a rule of thumb: "50 information needs has usually been found to be a sufficient minimum" (§8.1). [[significance-testing|Comparing Systems with Significance Tests]] measures what a set of that size can and cannot detect. The needs are best written by experts in the documents' subject (§8.5). Random combinations of query terms make poor needs, because they do not resemble the needs that real users have (same section).
3. **Relevance judgments.** For each need, a decision about each document, or each judged document, recording whether it is relevant. The standard decision is binary, relevant or nonrelevant (§8.1); some collections grade relevance on a small scale. In TREC's usage the file of judgments is the **qrels**, for query relevance judgments.

The third part carries the most weight, because it decides what the score rewards. It also has to say what a document is relevant to, and the answer is the information need, not the query.

### Judgments follow the need, not the query

Relevance is assessed against an information need. Manning, Raghavan and Schütze (2008, §8.1) give the need

> Information on whether drinking red wine is more effective at reducing your risk of heart attacks than white wine.

and a Boolean query a searcher might write for it, `wine AND red AND white AND heart AND attack AND effective`. "A document is relevant if it addresses the stated information need, not because it just happens to contain all the words in the query" (same section).

**Example (all the words, and not the need).** Take two documents of our own. The first contains all six query words but is about the effect of heart attacks on wine sales. The second compares the effects of red and white wine on cardiovascular risk and never uses the word *effective*. Judged against the query's words, the first is the better match. Judged against the need, only the second is relevant. The thesis student's document A in [[what-is-information-retrieval|What Information Retrieval Is]] is the same case: it holds all three query words, *climate*, *arctic* and *biodiversity*, without the relationship the student needs. A collection judged against needs measures whether a system finds documents that serve the person. A collection judged against queries would measure only whether it matches words, and a system that matched words perfectly would score perfectly while failing the reader.

The need is often not overt. Manning, Raghavan and Schütze (§8.1) give the one-word query *python*: the person may want to buy a pet snake or to learn the programming language, and a system cannot tell which. The person can still judge the results against the need they had. To evaluate a system, then, the need has to be written down, so that an assessor can judge against it.

### TREC topics write the need down

TREC, the evaluation series the U.S. National Institute of Standards and Technology (NIST) has run since 1992 (§8.2), writes each need as a structured **topic**. Sanderson (2010, §3.1, p. 277) gives its main fields:

- a **title** of a few words, like a query a person might type into a search engine;
- a **description** of the need, in no more than one sentence;
- a **narrative** that says more completely which documents the searcher would consider relevant.

Topic 200, for instance, has the title "Impact of foreign textile imports on U.S. textile industry" (Sanderson, 2010, Figure 3.1, p. 278). Its narrative goes on to say that the impact may be positive or negative, and what counts as the textile industry. TREC tried to have each topic judged by the person who wrote it (p. 279), so that, where this could be arranged, the judge and the author of the need were the same, as they had been at Cranfield.

The title imitates a query, but participants commonly ran their systems on the title and description together. After studies of web search logs found that 53 percent of queries were a single word, TREC shortened its titles and encouraged runs on the title alone (Sanderson, 2010, §3.6.2, p. 289, reporting Rose and Stevens). The judging rule was liberal and binary: "a document is judged relevant if any piece of it is relevant (regardless of how small the piece is in relation to the rest of the document)" (TREC's instructions to assessors, quoted by Sanderson, 2010, p. 279). A document with one relevant sentence and a document wholly about the topic are both simply relevant.

## Judging Cranfield: authors, students and what both missed

The first problem a test collection has to solve is who decides what is relevant. An early comparison of two indexing systems had stalled on it: each team judged relevance for itself, and the two sets of judgments differed so much that the test was abandoned ([[relevance|Relevance]] tells the story with its numbers). Cleverdon later wrote that after seeing the problems that independently formed judgments created, he decided to centralize relevance judgments for his collections (Sanderson, 2010, p. 255, citing Cleverdon, 1991). His first experiment sidestepped the problem: each of its 1,200 questions was written from one document in the collection, and a search succeeded if it found that document (Sanderson, 2010, §2.1, pp. 256–257; [[history-of-information-retrieval|A History of Information Retrieval]] tells that experiment and the criticism it drew). For the second, Cleverdon wanted questions that real researchers had asked, and judgments of every document against every question.

### How the judgments were made

Cleverdon, Mills and Keen (1966, chapter 3) built the collection in three stages, and each stage answered a limit of the one before.

1. **Questions and first judgments from authors.** The project collected 271 recent papers in high-speed aerodynamics and aircraft structures, the **base documents**, and wrote to each author (p. 19). The author was asked to state the basic problem behind the research as a search question and to add up to three supplementary questions (p. 19). The author was also asked to grade the relevance of up to ten of the papers the base document cited (pp. 19, 21). By the end of September 1963, 182 authors had replied, with 641 questions. The cited papers gave 1,018 documents, the base documents 173 more (9 were already among the cited papers), and 209 further papers from similar sources brought the collection to 1,400 (p. 21).
2. **Screening every document against each of 361 selected questions.** An author knows the papers they cited, but other documents in the collection could also be relevant. Five postgraduate students with a knowledge of aerodynamics examined every document against each of 361 selected questions: over 1,500 hours of work in the summer of 1963 and, in theory, over half a million individual decisions (pp. 21–22). They were told to be liberal and include documents that were only possibly relevant, since the author would make the final decision (p. 22). To these the project added documents found by **bibliographic coupling**, documents sharing seven or more references with one of a question's cited relevant papers. Of the 213 documents coupling produced, only 15 had already been picked by the students (p. 23).
3. **Final judgments from authors.** The documents from the screening and from coupling went back to each question's author, "the final arbiter of relevance" (p. 22). Questions dropped out along the way: of the 641 received, 279 were left with usable judgments (pp. 23–24).

The base documents raised a problem of their own, since each question had been written from one of them. To "avoid any possible bias in the results", the report says, "these base documents are always completely deleted from the results when the questions to which they gave rise are being tested" (p. 21).

The authors graded each document on five levels (p. 21):

- 1, "References which are a complete answer to the question";
- 2, "References of a high degree of relevance, the lack of which either would have made the research impracticable or would have resulted in a considerable amount of extra work";
- 3, "References which were useful, either as general background to the work or as suggesting methods of tackling certain aspects of the work";
- 4, "References of minimum interest";
- 5, "References of no interest".

Grade 1 was expected to be rare for a basic question: the report notes that if a complete answer to the main question had existed, "there would have been no necessity for the research to be done" (p. 21). The counts agree. Of the 171 grade-1 judgments, 158 were for supplementary questions and 13 for basic ones (Tables 3.5 and 3.7). Lower numbers are better on this scale, the reverse of most modern graded scales, which matters when grades are used as gains in [[ndcg|Discounted Cumulative Gain and nDCG]].

### What the screening missed

The report's own counts show that the three stages did not find every relevant document. Its counts are judgments, pairs of a question and a document; a document accepted for two questions counts twice (p. 28). Over the 279 questions the authors accepted 1,961 judgments: 1,250 from their own citations, 592 from the students' screening and 119 from bibliographic coupling alone (Table 3.4, p. 25). Two lessons follow, and both are the site's arithmetic on those counts.

- **One source of candidates misses much of the relevant set.** The authors' citations supplied $1{,}250$ of the $1{,}250 + 592 + 119 = 1{,}961$ accepted judgments, 64 percent. More than a third of what the authors themselves judged relevant was not among the cited papers listed for them. To explain why authors graded the additional papers lower, the report suggests that they may have known many of them and cited only those they thought most relevant (p. 28); so the share measures what a citation list leaves out, not what authors did not know.
- **Exhaustive screening was not complete either.** The judgments that did not come from the citations number $592 + 119 = 711$. The report credits the students with 517 of them, 73 percent (p. 31). The 517 is the 592 less 75 documents that an author accepted for a second question although they had been submitted for another (p. 31). The students' screening missed the other 194, among them the 119 that only coupling found.

The report names two possible reasons: the students read some questions more strictly than their authors did, and the task was large enough that human error was inevitable (p. 31). It does not claim completeness: those who did the screening "would not claim to have found every possibly relevant document" (p. 22), and "absolute perfection could not be achieved unless each author examined every document in the collection himself" (p. 32). "Every document was judged" means that every document was considered, not that every relevant one was found. Screening and coupling each found relevant documents that the citations had not supplied, and coupling found 119 that the screening missed: the judgments are complete only with respect to the methods used to find candidates. The same limit returns, at larger scale, in the pooling of the collections that followed.

## What the distributed Cranfield collection contains

The version distributed for research today, loaded here with the ir_datasets library, has 1,400 documents and 225 questions. Manning, Raghavan and Schütze (2008, §8.2) count 1,398 abstracts; two of the 1,400 records have fewer than three words. The report's 279 usable questions included 58 that were really two questions in one, so most of its tests used the other 221 (Cleverdon, Mills and Keen, 1966, p. 32). None of the sources consulted here says how the 225 distributed questions were chosen. The script `tools/experiments/cranfield/collection_stats.py` measures the collection; word counts are of raw text, and index terms are counted after removing a 33-word stop list and applying NLTK's Porter stemmer (NLTK 3.10.4, original algorithm):

| Quantity | Value |
|---|---|
| Documents | 1,400 (title and abstract; median about 150 words) |
| Queries | 225 (median 17 words; 12.0 index terms on average) |
| Query-document pairs | 315,000 |
| Relevant pairs (grades 1–4) | 1,612 |
| Relevant documents per query | mean 7.2, median 6, quartiles 4 and 9, range 1 to 39 |
| Queries with three or fewer relevant documents | 54 |

{{figure: relevant-per-query.svg | Left: the number of relevant documents per Cranfield query. Most queries have between two and nine, and a long right tail pulls the mean of 7.2 above the median of 6. Right: the 1,612 relevant query-document pairs by grade. Grade 3, useful background, is the largest group, and only 128 pairs are complete answers.}}

Two features of these counts matter for evaluation.

First, most queries have few relevant documents, so one document moves a query's score a long way.

**Example (one document, a third of the recall).** For a query with three relevant documents, recall, the fraction of the relevant documents that a system retrieves ([[precision-and-recall|Precision, Recall, and the F Measure]] defines it), can take only the values 0, 1/3, 2/3 and 1. A system that finds one of the three has recall 1/3; a change that finds a second raises it to 2/3. Cranfield has 54 queries with three or fewer relevant documents. Per-query scores on Cranfield are therefore coarse, and they vary widely between queries. That variation is why [[significance-testing|Comparing Systems with Significance Tests]] pairs the scores of two systems query by query rather than comparing their averages.

Second, the judgments are graded, and most fall in the middle grades: 734 of the 1,612 relevant pairs are grade 3. A binary measure that counts grades 1 to 4 as relevant treats a "minimum interest" reference the same as a complete answer.

### The code −1

Each query also has exactly one entry with the code −1, so the judgment file lists 1,837 entries: 1,612 relevant pairs and 225 entries of −1. The notes distributed with the judgments do not define −1. They quote Cleverdon's five grades and add only that no grade-5 judgments are included. The documentation of the ir_datasets library (MacAvaney et al., 2021) labels −1 "References of no interest", Cleverdon's wording for grade 5. But the same table also reverses grades 1 to 4 relative to the distributed notes, labeling 4 "a complete answer", so it is not an independent account of what the code meant.

For query 1 the −1 document is 486, *similarity laws for aerothermoelastic testing*, whose title restates the query. On the site's reading, which no source consulted here states, −1 marks the base document from which the question was drawn, the document the report deleted from the results when testing its question (p. 21). The data fit that reading:

- the 225 entries of −1 name only 128 distinct documents, as expected when one author's paper gave rise to several questions;
- BM25 ranks the −1 document first for 91 of the 225 queries and in the top ten for 162, as the paper a question was written from would be expected to rank.

The experiments on this site count it as nonrelevant, since they treat only grades 1 to 4 as relevant. If the reading is right, systems lose some credit at rank 1 that the original experiments, which removed the base document, would not have charged.

### One query and its judgments

Query 1 shows what the judgments look like:

> what similarity laws must be obeyed when constructing aeroelastic models of heated high speed aircraft.

| Grade | Documents | Example title |
|---|---|---|
| 1, complete answer | none | |
| 2, high relevance | 7 | *scale models for thermo-aeroelastic research* (184) |
| 3, useful | 14 | *the design and testing of supersonic flutter models* (880) |
| 4, minimum interest | 7 | *photo-thermoelasticity* (462) |

Twenty-eight of the 1,400 documents are relevant to it; every other document was considered and not accepted. No narrative states what counts as relevant, as a TREC topic would. The author who asked the question decided, against the need behind it rather than its words.

## From complete judging to pools

Cranfield could be judged completely because it was small. By the early 1960s commercial systems were searching the subject keywords of tens of thousands of documents, and by the mid-1970s searching hundreds of thousands was routine, yet test collections stayed orders of magnitude smaller. Sanderson (2010, §2.6.3, pp. 270–271) finds that a key reason appears to be researchers' insistence on knowing the total number of relevant documents for each query. Sampling a collection to estimate the relevant documents not yet found, or judging only the documents that several searchers retrieved, had been proposed, but he finds little evidence that anyone used these ideas to build larger collections (p. 271).

### The ideal test collection and pooling

In 1975 Karen Spärck Jones and C. J. van Rijsbergen proposed an "ideal" test collection: large, built on stated principles by a dedicated project, and distributed to the community by a curator. For judging it they proposed **pooling**: for each topic, assessors judge only the documents retrieved by "independent searches using any available information and device" (Sanderson, 2010, pp. 271–274; the quotation is on p. 272). The report's impact was at first limited. INSPEC, a collection of 12,684 abstracts whose judgments were made on the union of seven searches by intermediaries, appears to be the first shared collection built by pooling, and its builders appear not to have known of the proposal (p. 272).

TREC, which began in November 1992 (Sanderson, 2010, chapter 3, p. 275), answered the problem of scale; Sanderson points to Voorhees and Harman (2005) for its detailed history. The independent searches still had to come from somewhere. In Sanderson's account, Donna Harman and her colleagues appear to have been the first to see that if documents and topics were distributed at little or no cost, many research groups would run their systems and submit the results, and those results could form the pool (p. 276). Each run listed up to 1,000 documents per topic; the top 100 of each run (most often; 50 in more recent years) were merged into the pool, and assessors judged every pooled document, sorted by document number so that the ranks could not influence them (pp. 278–279). Judgments exist only for documents that some submitted run placed in its top $k$ (Manning, Raghavan and Schütze, 2008, §8.2), and the standard measures count every other document as nonrelevant. The early TRECs each had 50 topics (§8.2). The judging effort now grew with the number of runs and the pool depth instead of with the size of the collection.

### What pools miss

Pooling raises the question that Cranfield's screening raised: how many relevant documents lie outside the judged set, and does it matter? Harman judged documents at ranks 101 to 200 for a sample of TREC-2's runs and topics and all of TREC-3's, and found a further 11 percent and 21 percent of relevant documents (Sanderson, 2010, §6.2, p. 322). What matters for comparison is whether the missing documents favor some systems. Zobel (1998) removed from the pool the relevant documents found only by one run, rescored that run, and found that its rank among the runs changed little; the pools appeared to be an unbiased sample (p. 323). A later study removed the relevant documents found only by manual runs, the richest source of relevant documents, and found the runs ranked somewhat differently on the reduced pools than on the full ones (p. 323). Sanderson finds only one reported run that would have scored poorly had it not contributed to its pool. Buckley and colleagues (2007), studying it, found that most relevant documents in one collection's pool contained a word from the topic's title, while that run retrieved many relevant documents without the title words (p. 324). [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] simulates pooling on Cranfield and measures who loses.

The topics carried a selection of their own. TREC rejected candidate topics with too many or too few relevant documents, and Sanderson notes that keeping only topics with a middling number risked biasing the topic sets (2010, §3.6.2, pp. 288–289). Candidate topics were also rejected "if they seemed ambiguous" (TREC-5 overview, quoted on p. 289), whereas a real query can be as ambiguous as *python*.

### Shallow judgments for many queries

MS MARCO took the opposite course from Cranfield. It pairs about one million questions sampled from Bing's search logs with passages drawn from web documents, about 8.8 million in all (Bajaj et al., 2016, abstract). For each question an editor saw about ten passages retrieved by Bing and marked the ones used to write an answer, and those marks are the relevance labels (§§3 and 3.1). The authors call the labels incomplete: "there are likely passages in the collection that contain the answer to a question but have not been annotated" (§3.1). They released the passages and labels to benchmark retrieval models that "benefit from supervised training on large datasets" (§3.1). The learned sparse rankers of [[learned-sparse-retrieval|Learned Sparse Retrieval]], DeepCT, doc2query and SPLADE, were trained and reported on MS MARCO's passages.

### The major collections

The table lists the collections that Manning, Raghavan and Schütze (2008, §8.2) describe as the most standard, with MS MARCO added.

| Collection | Contents | Judgments |
|---|---|---|
| Cranfield | 1,400 abstracts of aerodynamics papers (1,398 in Manning, Raghavan and Schütze's count), 225 queries | Every query against every document. "Nowadays too small for anything but the most elementary pilot experiments" (§8.2). |
| TREC ad hoc (TREC 1–8, 1992–1999) | About 1.89 million documents, mostly newswire, with 450 topics | Pooled. TRECs 6 to 8 give 150 topics over about 528,000 documents. |
| GOV2 | About 25 million web pages | Used by NIST for evaluations on larger collections. |
| CLEF | Collections in European languages | Cross-language retrieval. |
| NTCIR | Collections in East Asian languages | Cross-language retrieval. |
| Reuters-21578, RCV1 | 21,578 and 806,791 newswire stories | Used mainly for [[text-classification|Text Classification]]. |
| MS MARCO | About 8.8 million web passages and about one million questions from Bing's logs | Editors' marks on about ten passages per question; incomplete, as its authors state. |

Sizes are from Manning, Raghavan and Schütze (2008, §8.2), except MS MARCO (Bajaj et al., 2016).

Read together, the collections trade **depth** of judgment for **breadth** of queries; the framing is the site's. Cranfield judged every document for a few hundred questions, which is possible only for a small collection. TREC judged pools of the top-ranked documents for fifty topics a year. MS MARCO judged a handful of passages for each of a million questions, enough to train learned rankers on many queries. The shallower the judgments, the less safe it is to treat an unjudged document as nonrelevant.

## Using a collection fairly

A test collection is a shared instrument, and it can be misused in ways that inflate a result without anyone intending it. Four rules guard against such misuse. Each concerns something chosen after the collection was fixed: settings, ideas, an average, or a system the pool never saw.

### Tune on development topics, report on test topics

Every retrieval method has parameters: BM25's $k_1$ and $b$, the slope of pivoted normalization, the number of feedback terms. Tuning them on the topics whose results are reported "overstates the expected performance of the system", because the weights are set "to maximize performance on one particular set of queries rather than for a random sample of queries" (Manning, Raghavan and Schütze, 2008, §8.1). The remedy is to tune on one or more **development** collections and report the score on the **test** collection as an unbiased estimate (same section).

The effect is large next to the gains that tuning finds. The experiment in `collection_stats.py` measures it on Cranfield. A grid of 7 values of $k_1$ (0.3 to 3.0) and 5 values of $b$ (0 to 1) gives 35 settings of BM25. The score is mean average precision (MAP), which [[mean-average-precision|Mean Average Precision]] defines; here it is enough that it averages, over the queries, a score between 0 and 1 that is higher when relevant documents are ranked earlier. On all 225 queries the best setting, $k_1 = 3.0$ and $b = 0.5$, reaches a MAP of 0.312, against 0.307 for the usual default $k_1 = 1.2$, $b = 0.75$.

Reporting that gain of 0.005 would mean reporting a number chosen because it was the largest of 35. To see how much of such a gain carries over to new queries, the experiment splits the queries at random into a tuning half (112 queries) and a held-out half (113), chooses the best of the 35 settings on the tuning half, and measures that setting's gain over the default on both halves.

**Example (the gain shrinks on held-out queries).** Over 30 random splits (seeds 0 to 29), the median gain of the chosen setting on the held-out half was about a quarter of its median gain on the tuning half:

| Gain in MAP over the default | Median | Interquartile range |
|---|---|---|
| On the tuning half, where the setting was chosen | +0.0071 | +0.0059 to +0.0106 |
| On the held-out half | +0.0020 | −0.0004 to +0.0043 |

{{figure: tuning-optimism.svg | Each pair of points is one random split of the queries, sorted by the gain on the tuning half. Circles: the gain of the best BM25 setting on the half used to choose it. Diamonds: the gain of the same setting on the other half. The tuning-half gains are always positive and grow from left to right by construction; the held-out gains are smaller, scatter around a small positive value, and fall below zero in 8 of 30 splits. The largest apparent gains come with some of the worst held-out results.}}

The mechanism is selection. The setting that wins on the tuning half wins partly because it suits the particular queries in that half, and those queries are not in the other half. Choosing the best of 35 settings picks up that luck along with any real advantage. The held-out half played no part in the choice, so the gain measured there carries none of the luck of the selection, which is why Manning, Raghavan and Schütze call a score on separate test topics an unbiased estimate (§8.1).

The figure shows a pattern that makes the effect hard to notice from inside one experiment. On this run, the ten splits with the largest tuning gains averaged −0.0019 on their held-out halves, and the ten with the smallest averaged +0.0045. Part of this is mechanical: the two halves always make up the same 225 queries, so a setting that does unusually well on one half must do correspondingly less well on the other. On this collection and grid, then, an unusually large gain on the tuning topics was a sign of a lucky split as much as of a good setting.

### Distrust gains found by searching many ideas on one collection

The same selection works across papers. A research community that tries many ideas on the same collections, and reports the ones that worked, is choosing the best of many settings on a fixed set of topics; that reading is the site's, by analogy with the experiment above. Manning, Raghavan and Schütze (2008, §8.5.1) warn that "any results based on one collection are heavily skewed by the choice of collection, queries, and relevance judgment set". Armstrong, Moffat, Webber and Zobel (2009) examined results on TREC's ad hoc, web, Terabyte and Robust collections as reported at SIGIR from 1998 to 2008 and CIKM from 2004 to 2008. Their abstract reports that dozens of experiments claimed improvements, often statistically significant, yet there was "little evidence of improvement in ad-hoc retrieval technology over the past decade". Baselines were "generally weak, often being below the median original TREC system", and in "only a handful of experiments" was the best TREC automatic run exceeded. The authors question the value of a significant result over a weak baseline, and propose regular comparison of new results with earlier ones over time. Testing on collections that a method was not tuned on serves the same purpose: BEIR runs retrievers trained elsewhere, mostly on MS MARCO, on 18 datasets, MS MARCO among them, without further training ([[evaluating-embedding-models|Evaluating Embedding Models]] describes it, and [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] reports what it found).

### Report per-query results, not only averages

On Cranfield, with BM25 at $k_1 = 1.2$ and $b = 0.75$ (measured by `tools/experiments/cranfield/significance.py`), Porter stemming raises MAP from 0.282 to 0.307, yet it makes 83 of the 225 queries worse, one of them by 0.45 in average precision. Meanwhile the scores of either system vary between queries with a standard deviation of about 0.23, nine to ten times the difference between the two means. Results are "highly variable over different documents and information needs" (Manning, Raghavan and Schütze, 2008, §8.1), and an average can hide a method that helps some queries greatly and harms many slightly. For the stemmer, the average says it helps, and more than a third of the queries say otherwise. [[significance-testing|Comparing Systems with Significance Tests]] works through this comparison query by query and asks whether the average gain is larger than the variation between queries.

### Check new systems for unjudged documents

A collection judged by pooling has judgments only for the documents its original systems retrieved. A new system may retrieve relevant documents that nobody judged, and the standard measures count them as nonrelevant. Reporting what share of a new system's top documents are unjudged shows whether this is happening. In the pooling simulation of [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]], with a pool of each contributing run's top ten, the runs that contributed had none of their top ten documents unjudged; the other runs had between 13 and 38 percent unjudged, and the weakest 88 percent.

## What a test collection measures

A common misreading is that a high score on a test collection means users will be satisfied. A test collection measures something narrower: how well a system ranks documents against fixed judgments of topical relevance, averaged over a set of needs. Manning, Raghavan and Schütze (2008, §8.6.2) call what we would really like to measure **user utility**, aggregate user happiness, which depends on relevance, speed and the user interface. They note that user happiness "is elusive to measure, and this is part of why the standard methodology uses the proxy of relevance of search results". They take relevance to be the most important factor, since "blindingly fast, useless answers do not make a user happy" (chapter 8, introduction). But speed of indexing and searching, the expressiveness of the query language and the size of the collection are qualities a test collection does not score; they are measured separately, and all but expressiveness are straightforward to measure (§8.6.1).

Utility also depends on whose happiness counts (§8.6.2). A web search engine's searchers are happy when they find what they want, and one indirect measure is whether they return to the same engine. Its advertisers are happy when searchers click through to their sites and buy. On a shopping site the measure may be the time to purchase or the fraction of searchers who become buyers, and the builder must decide whether the searcher's or the store owner's happiness is being optimized. In an enterprise, the measure is more likely to be productivity. A test collection takes none of these sides: it scores the ranking against one assessor's view of each need.

How well the proxy predicts users is contested, and Sanderson (2010, §6.5, pp. 337–340) sorts the evidence into three groups. Several studies found little or no correlation. In the first to test a collection's verdict directly, two systems significantly different on a small test collection produced no significant difference in the behavior of users who searched with them, and a repetition on another collection found the same. Other studies found some correlation, for instance between DCG on relevance judgments and separately judged satisfaction. And when users were shown two systems' results together, as in interleaving, they preferred the better system by a statistically significant margin. Sanderson observes that many of the negative studies lacked statistical significance, which may mean that they could not measure users accurately enough rather than that no difference existed, and that faced with a poorer system, users tend to adapt or work around it. Manning, Raghavan and Schütze's own view is that the standard measures, "although a simplification, are good enough", and they cite document length normalization, developed within TREC, as a technique that improved effectiveness in operational settings (§8.5.1). They also report that Hersh, Turpin and colleagues showed in a series of papers that gains in batch experiments "do not always translate into an improved system for users" (§8.8). [[relevance|Relevance]] works one of those studies, and [[online-evaluation|Online Evaluation]] measures behavior directly.

## Terms used on this page

- **Test collection**: documents, written information needs, and relevance judgments, fixed in advance and shared.
- **Cranfield paradigm**: comparing systems by running them against a test collection and computing a measure from the judgments.
- **Information need**: what the person wants to know, as opposed to the query they type; judgments are made against it.
- **Topic**: TREC's written form of an information need, with a title, a description and a narrative.
- **Qrels**: the file of relevance judgments, one line per judged pair of a topic and a document.
- **Base document**: in the Cranfield project, the paper whose author supplied a question; it was removed from the results when that question was tested.
- **Pooling**: judging, for each topic, only the union of the top-ranked documents from many runs, and counting every other document as nonrelevant.
- **Development and test topics**: topics used for tuning a system's parameters, and separate topics on which its score is reported.

## Worked problems

The problems below are posed on this page's own data: the six Arctic documents, the counts measured on Cranfield, and the counts quoted from the Cranfield report. Each number is recomputed in `tools/experiments/eval_measures/worked_examples.py`.

**Problem 1 (judgments for the Arctic documents).** Write the relevance judgments for the thesis student's six documents as a qrels file with topic number 1, and use them to score the result sets of the AND query, which returns A and B, and of the OR query, which returns A, B, C, E and F.

*Solution.* The judgments are made against the need, evidence about how a changing climate is altering Arctic species, and [[what-is-information-retrieval|What Information Retrieval Is]] records that B, C and D serve it and A, E and F do not. One line per document, in the order topic, iteration, document, grade:

```text
1 0 A 0
1 0 B 1
1 0 C 1
1 0 D 1
1 0 E 0
1 0 F 0
```

Every document is judged, so nothing is left to assume. Three documents are relevant. The AND result holds one of them (B) among two documents: precision $1/2 = 0.50$ and recall $1/3 = 0.33$. The OR result holds two of them (B and C) among five: precision $2/5 = 0.40$ and recall $2/3 = 0.67$. These are the values from which [[precision-and-recall|Precision, Recall, and the F Measure]] starts. Document A is the instructive line. It contains all three query words and its grade is 0, because the judgment was made against the need and not against the query.

**Problem 2 (how much judging Cranfield took, and how much of it found something).** From the table of the distributed collection, find the number of decisions that exhaustive judging requires, the share of them that are "relevant", and the mean number of relevant documents per query.

*Solution.* Exhaustive judging takes one decision for every pair of a query and a document: $225 \times 1{,}400 = 315{,}000$ decisions. Of these, 1,612 are relevant at some grade, a share of $1{,}612 / 315{,}000 = 0.0051$, or about one decision in 195. The mean number of relevant documents per query is $1{,}612 / 225 = 7.2$. Two consequences follow from the same division. A system that marked every pair nonrelevant would be right 99.5 percent of the time, which is why [[precision-and-recall|Precision, Recall, and the F Measure]] rejects accuracy as a measure for retrieval. And more than 99 percent of the judging effort went into confirming that documents are not relevant, which is the effort that [[relevance-judgments|pooling]] saves.

**Problem 3 (what each source of candidates contributed).** From the counts of the Cranfield report (1,250 accepted judgments from the authors' citations, 592 from the students' screening, 119 from bibliographic coupling only, and 517 credited to the students on p. 31, the 592 less 75 documents accepted against a second question), find the share of the accepted judgments that the authors' citations supplied, and the share of the remaining judgments that the students found.

*Solution.* The accepted judgments number $1{,}250 + 592 + 119 = 1{,}961$. The authors' citations supplied $1{,}250 / 1{,}961 = 0.637$ of them, so 36 percent of what the authors accepted as relevant was not among the cited papers put before them. The report suggests that the authors may well have known many of the additional papers and cited only those they thought most relevant (p. 28), so the figure measures what a citation list leaves out, not what its authors did not know. The judgments from the other two sources number $592 + 119 = 711$, and the students are credited with $517 / 711 = 0.727$ of them. A screening of every document against every question, by people told to be liberal, still left more than a quarter of these to be found another way.

**Problem 4 (how much of a tuned gain survives).** In the tuning experiment, how many settings were compared, what gain did the best of them show on all 225 queries, and what share of the median gain on the tuning half remained on the held-out half?

*Solution.* The grid has $7 \times 5 = 35$ settings. On all 225 queries the best setting scores 0.312 against the default's 0.307, a gain of 0.005. In the 30 random splits the median gain was 0.0071 on the tuning half and 0.0020 on the held-out half, and $0.0020 / 0.0071 = 0.28$: about 28 percent of the tuning-half gain remained. This is a ratio of two medians over the same 30 splits; it describes this collection and this grid, and it is not a general constant. The direction has a general reason: the best of many settings on a sample is chosen partly for its luck on that sample, so on new queries its expected gain is smaller.

## A score is only as fair as the choices behind it

Every number on a test collection rests on choices: which documents were put before the judges, which questions and topics were kept, which settings were tried, which runs formed the pool. A choice made with a particular document or system in view can tilt the score toward it. That is why Cleverdon removed each question's base document from its results, why a BM25 setting chosen on half of Cranfield's queries kept only about a quarter of its median gain on the other half, and why a pool can shortchange a run unlike the runs that built it. Each single method of looking that Cranfield used left relevant documents unfound: the citations missed what the screening found, and the screening missed what bibliographic coupling found. A fair comparison therefore fixes its documents and needs in advance, judges without knowing which system found a document (TREC's assessors saw each pool sorted by document number), tunes on other topics, reports per-query results beside the average, and says how much of a new system's top results was never judged.

The pages that follow turn the judgments into scores and test them. [[precision-and-recall|Precision, Recall, and the F Measure]] defines the simplest scores for an unordered set of results and shows why accuracy fails for retrieval. [[mean-average-precision|Mean Average Precision]] and [[ndcg|Discounted Cumulative Gain and nDCG]] score a ranking, the second with graded judgments such as Cranfield's. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] simulates pooling on Cranfield, measures what it misses, and asks what a change of assessor does to the ranking of systems. [[significance-testing|Comparing Systems with Significance Tests]] asks when a difference such as the stemmer's is larger than the variation between queries. [[online-evaluation|Online Evaluation]] measures what users do rather than what assessors judge.

## References

- Armstrong, T. G., Moffat, A., Webber, W., and Zobel, J. (2009). Improvements that don't add up: Ad-hoc retrieval results since 1998. In *Proceedings of CIKM 2009*, 601–610. Abstract only.
- Bajaj, P., Campos, D., Craswell, N., et al. (2016). MS MARCO: A human generated machine reading comprehension dataset. arXiv:1611.09268. Version 3 (2018).
- Buckley, C., Dimmick, D., Soboroff, I., and Voorhees, E. (2007). Bias and the limits of pooling for large collections. *Information Retrieval*, 10(6), 491–508. Cited from Sanderson (2010).
- Cleverdon, C. W. (1991). The significance of the Cranfield tests on index languages. In *Proceedings of SIGIR 1991*, 3–12. Cited from Sanderson (2010).
- Cleverdon, C. W., Mills, J., and Keen, M. (1966). *Factors Determining the Performance of Indexing Systems*, Volume 1: *Design*, Part 1: *Text*. Aslib Cranfield Research Project, Cranfield. Page numbers follow the page-by-page transcription kept by NIST's information retrieval library (https://www-nlpir.nist.gov/projects/irlib/pubs/cranv1p1/), accessed 20 December 2026.
- MacAvaney, S., Yates, A., Feldman, S., Downey, D., Cohan, A., and Goharian, N. (2021). Simplified data wrangling with ir_datasets. In *Proceedings of SIGIR 2021*, 2429–2436. The page's claims rest only on the library's Cranfield documentation, https://ir-datasets.com/cranfield.html, accessed 20 December 2026.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 8 (introduction and §§8.1, 8.2, 8.5, 8.5.1, 8.6.1, 8.6.2 and 8.8). Cambridge University Press. Online edition (2009); section numbers checked against it.
- Sanderson, M. (2010). Test collection based evaluation of information retrieval systems. *Foundations and Trends in Information Retrieval*, 4(4), 247–375.
- Spärck Jones, K., and van Rijsbergen, C. J. (1975). *Report on the Need for and Provision of an "Ideal" Information Retrieval Test Collection*. British Library Research and Development Report 5266. Computer Laboratory, University of Cambridge. Cited from Sanderson (2010).
- Voorhees, E. M., and Harman, D. K. (Eds.) (2005). *TREC: Experiment and Evaluation in Information Retrieval*. MIT Press. Cited from Sanderson (2010, p. 275), as the detailed history of TREC.
- Zobel, J. (1998). How reliable are the results of large-scale information retrieval experiments? In *Proceedings of SIGIR 1998*, 307–314. Cited from Sanderson (2010).
