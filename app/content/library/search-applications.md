---
title: Search Applications
summary: Tasks built from a search engine's parts besides ranked search, compared by three things each can change: the query, how long the need lasts, and the form of the output. Dissemination, filtering and the two senses of routing; a filter's delivery threshold derived from the TREC 2002 linear utility and worked on an invented twelve-document stream; why it needs calibrated estimates; filtering beside retrieval. Then classification, clustering, summarization, information extraction, topic detection and tracking, expert finding, question answering and multimedia retrieval (expert finding and multimedia retrieval being ad hoc search over people and media); the settings of ad hoc search split by what a miss costs, and three worked problems.
tags: information retrieval, search applications, filtering, question answering
parent: information-retrieval-foundations
---

Ranked search is one of many tasks built from a search engine's parts. This page's own framework compares them by three changes: whether there is a query, whether the need is temporary or standing, and the output's form. Most tasks change at least one; expert finding and multimedia retrieval change none: they are ad hoc search over people or media. Under the TREC 2002 utility (credit 2 per relevant document delivered, debit 1 per non-relevant one), a filter should deliver a document whose estimated probability of relevance exceeds one third, in general debit over credit plus debit; the rule needs calibrated estimates. On an invented twelve-document stream it delivers seven, for utility 5 (scaled 0.667; delivering nothing scores 0.333). Limits: the stream is invented; event tracking fits loosely.

A thesis student who once searched for `climate arctic biodiversity` will want papers on the subject for a year. New papers keep appearing, and nobody wants to repeat the same search every morning. So a filter watches the stream of new documents and delivers the ones it judges relevant. The first document to arrive gets an estimated probability of relevance of 0.55. The filter must decide now whether to deliver it, because the document will not come back, and it cannot wait to compare it with the documents still to come. Over a stream of twelve invented documents, five of them relevant, a filter that delivers whenever its estimate exceeds one third delivers seven: four relevant, three not. One relevant document slips past. Whether that was a good result depends on what the student counts as a gain and as a loss, and that count, not the filter, sets the threshold.

A **search application** is any task built from the operations of retrieval: representing text, comparing representations, and estimating relevance. Ranked search for a one-off query, called **ad hoc search**, is the task those operations were mostly developed for. Croft, Metzler, and Strohman (2010, §1.1, Table 1.1) name filtering, classification and question answering as other tasks. They keep tasks apart from the settings where search is used, such as web, enterprise and desktop search, and from the content searched (text, images, video, audio). Croft and colleagues call those settings applications; this page keeps "application" for tasks. This page compares tasks by three properties of ad hoc search that a task can change: whether there is a query, whether the need is temporary or standing, and the form of the output. The three-way comparison is the page's own. Its second property comes from Belkin and Croft (1992, "General Concepts of Information Retrieval and Information Filtering"), who contrast retrieval's "one-time goal and one-time query" with filtering's "long-term goals or interests". A task whose output is a decision rather than a list must make a choice that a ranked list leaves to its reader.

This page assumes [[what-is-information-retrieval|What Information Retrieval Is]] for the vocabulary of needs, queries and relevance, and [[search-engine-architecture|The Architecture of a Search Engine]] for the parts these tasks reuse. It is the home of the filter's delivery threshold, of the TREC 2002 linear utility worked on the twelve-document stream, and of the comparison of tasks and of ad hoc settings. It follows Croft, Metzler, and Strohman (2010, §1.1 and §10.4.1) and Manning, Raghavan, and Schütze (2008, §1.1, §11.2, the opening of ch. 13 and §14.7). For filtering it follows Belkin and Croft (1992) and Robertson and Soboroff (2002), and for each other task its original papers.

## Ad hoc search: a query, a temporary need, a ranked list

**Ad hoc retrieval** answers a person's temporary need from a collection that stays relatively still. Manning, Raghavan, and Schütze (2008, §1.1, p. 5) call it "the most standard IR task": the need is communicated "by means of a one-off, user-initiated query". Croft, Metzler, and Strohman (2010, §1.1) explain the name differently: the range of possible queries "is huge and not prespecified". Either way, ad hoc search fixes three things that the other tasks on this page change. There is an explicit query. The need lasts as long as the search. The output is a ranked list of documents.

A ranked list leaves one decision open: how far down to read. The probability ranking principle orders documents by their probability of relevance. That order is best for whatever number of results the reader chooses to examine (Manning, Raghavan, and Schütze, 2008, §11.2.1). The system never has to say where relevance ends. Tasks that return a set, a label or an answer have to say it, and so need what a ranking does not: a threshold, and probabilities worth thresholding.

Web search and desktop search are two settings of ad hoc search, not separate tasks: both keep all three of its values. They differ in the collection.

**Web search** operates over the largest and most heterogeneous collection. It holds billions of pages of every quality, written in many languages, many of them designed to manipulate rankings. Its distinctive resources are the link graph and the behavior of very large numbers of users. Its distinctive problems are scale, spam, and freshness. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] and [[search-at-scale|Search at Scale]] treat it in detail.

**Desktop and personal search** operates over the opposite kind of collection: one person's files, email, and messages. Croft, Metzler, and Strohman (2010, §1.1) call desktop search "the personal version of enterprise search". The collection is small, private, and made up of many formats. It has no link graph and almost no shared behavioral data, since each collection has a single user. The searcher usually knows that the item exists and is trying to find it again. That task is called **known-item search**, and [[enterprise-personal-and-product-search|Enterprise, Personal, and Product Search]] examines it. Enterprise search, product search, digital libraries and the professional systems of [[search-in-professional-domains|Search in Professional Domains]] lie between the web and the desktop.

## Standing needs: dissemination, filtering, and routing

Ad hoc search turns around when the need stays put and the documents move. Croft, Metzler, and Strohman (2010, §10.4.1, p. 423) put the contrast in two sentences. In ad hoc search, people enter many different queries while the collection stays relatively static. In filtering, the need stays the same while new documents keep arriving. Manning, Raghavan, and Schütze (2008, opening of ch. 13, p. 253) call such a need ongoing, against the transient needs of ad hoc search. A person tracking a subject over months, like the thesis student, wants new documents delivered as they appear.

A standing query has to earn its recall over time. Manning and colleagues' example is a reader tracking multicore computer chips with the Boolean query `multicore AND computer AND chip`, run each morning against the day's newswire. It misses articles that say *multicore processors* instead. Refined over time, it grows into something like `(multicore OR multi-core) AND (chip OR processor OR microprocessor)` (ch. 13, p. 253).

**Selective dissemination of information** (SDI) was proposed by Hans Peter Luhn (1958). It stores each user's interests as a **profile**, in effect a standing query, and matches every incoming document against every profile. Documents that match are sent to the corresponding user. Alerting services for scientific literature, saved searches, and news alerts are its descendants. Belkin and Croft (1992, introduction) judge that SDI, "one of the original functions of information retrieval systems", "appears to be identical to most information filtering applications".

**Filtering** makes a binary decision for each document in a stream: deliver it or discard it. Spam filtering is the most familiar case, with a single profile representing unwanted mail. Belkin and Croft (1992, introduction) note what that case implies: a profile can describe what a person does not want as well as what they want. A filter differs from a ranking system in when it decides. A ranking system can defer the decision, placing a borderline document in tenth place. A filter in the streaming setting must commit as each document arrives. The TREC filtering track built this into its rules. A decision is made "without reference to future documents" (Robertson and Soboroff, 2002, §1). In the adaptive task a decision, once made, is final, with no backtracking or temporary caching (§2.2). Its yearly reports run from TREC-4 in 1995 to TREC 2002. In 2002 the stream was the Reuters RCV1 corpus of about 800,000 news stories from 1996 and 1997, with 100 new topics (§2.1). In adaptive filtering, one of the track's three subtasks, a system began with a topic statement and three relevant documents, and learned from the judgments it received on the documents it delivered (§2.2).

**Routing** has two meanings, and the difference matters for what the task changes. In one sense it directs each document to one or more destinations, such as a customer message to the right support team or a news story to the right desk. Belkin and Croft (1992, introduction) call text routing, in this sense, "essentially identical to filtering", and Manning, Raghavan, and Schütze (2008, §14.7) call it the push model of document distribution. In the TREC sense, routing ranks documents for a profile and assigns none of them. TREC 2002 routing systems returned the top 1,000 documents of the test set for each topic (Robertson and Soboroff, 2002, §2.2). Manning and colleagues write that routing in this sense "merely ranks documents according to relevance to a class without assigning them" (§14.7). Routing in the TREC sense changes only the need. It keeps a ranked list, and it keeps the reader's freedom to stop anywhere.

A filter with many profiles ranks profiles, not documents. Croft, Metzler, and Strohman (2010, §10.4.1, pp. 430–431) describe how. The profiles are indexed, and each incoming document is turned into a "query" that retrieves a ranked list of profiles. The document goes only to the profiles whose score is above a threshold. The ranking reverses the roles of ad hoc search, and the threshold is where the filter's decision lies.

### Deciding to deliver: a threshold from the utility measure

The rule for setting a filter's threshold follows from how the filter is scored. Because a filter produces a set rather than an order, the ranking measures of [[ranked-retrieval-evaluation|Evaluating Ranked Results]] cannot score it. Robertson and Soboroff (2002, §2.3) state the reason: many of the standard measures of ranked retrieval "(such as average precision) are not applicable" to an unranked set. The TREC 2002 filtering track used a **linear utility** instead. It gives a credit of 2 for each relevant document delivered and a debit of 1 for each non-relevant document delivered (§2.3):

$$\text{T11U} = 2R^{+} - N^{+},$$

where $R^{+}$ is the number of relevant documents delivered and $N^{+}$ the number of non-relevant ones. A document that is discarded earns nothing either way. The track also ran a second measure, an F measure weighted toward precision, as an alternative subtask (§2.3).

The rule follows from one comparison: deliver a document when its expected credit outweighs its expected debit. A relevant delivery earns twice what a non-relevant one costs. So the filter can afford to deliver documents that are more likely irrelevant than relevant.

**The formal version.** Suppose the filter estimates that an arriving document is relevant with probability $p$. Delivering it earns 2 with probability $p$ and loses 1 with probability $1 - p$, so its expected contribution is

$$2p - (1 - p) = 3p - 1.$$

Discarding it contributes 0. Delivery is worthwhile exactly when $3p - 1 > 0$, that is, when $p > 1/3$. That is the rule the track report states for this measure ("retrieve if P(rel) > .33", §2.3). In general, let the credit for a relevant delivery be $a > 0$ and the debit for a non-relevant one be $b > 0$. Delivering a document with probability $p$ of relevance has expected contribution

$$ap - b(1 - p) = (a + b)p - b,$$

which is positive exactly when $p > b/(a + b)$. With $a = 2$ and $b = 1$ this is $p > 1/3$, as above. A user who finds non-relevant documents more costly raises $b$, and the threshold rises with it: with $a = 1$ and $b = 3$ it is $3/4$. With equal credit and debit, $a = b$, it is $1/2$: deliver what is more likely relevant than not. Belkin and Croft (1992, "The Filtering Model") give this decision for a filter "assuming that the costs of decision errors are equal". Manning, Raghavan, and Schütze (2008, §11.2.1) give it as the Bayes optimal decision under 1/0 loss.

The same comparison covers a penalty for missing a relevant document. Croft, Metzler, and Strohman (2010, §10.4.1, p. 432) write the general linear utility with a coefficient for each of the four outcomes. Manning, Raghavan, and Schütze (2008, §11.2.2) model the cost of not retrieving a relevant document. If each relevant document discarded costs $m \ge 0$, delivering beats discarding when $ap - b(1 - p) > -mp$, that is, when $p > b/(a + m + b)$. This derivation is the page's own. A penalty for a miss lowers the threshold exactly as a larger credit for a hit does. The TREC measure sets $m = 0$. With no credit for a hit ($a = 0$), writing $C_0 = b$ for the cost of a non-relevant delivery and $C_1 = m$ for the cost of a miss, it is the threshold $C_0/(C_0 + C_1)$ that [[probability-ranking-principle|The Probability Ranking Principle]] derives.

### The rule on a twelve-document stream

Twelve invented documents arrive for one profile, five of them relevant. The profile could be a standing interest like the thesis student's. The table gives the filter's estimates, the judgments, and the decisions at the threshold $1/3$. The values are computed by `tools/experiments/foundations/filtering_utility.py`.

| Arrival | Estimate $p$ | Relevant? | Expected gain $3p - 1$ | Decision | Realized gain |
|---|---|---|---|---|---|
| 1 | 0.55 | no | +0.65 | deliver | −1 |
| 2 | 0.92 | yes | +1.76 | deliver | +2 |
| 3 | 0.09 | no | −0.73 | discard | 0 |
| 4 | 0.41 | yes | +0.23 | deliver | +2 |
| 5 | 0.74 | no | +1.22 | deliver | −1 |
| 6 | 0.28 | no | −0.16 | discard | 0 |
| 7 | 0.63 | yes | +0.89 | deliver | +2 |
| 8 | 0.15 | no | −0.55 | discard | 0 |
| 9 | 0.81 | yes | +1.43 | deliver | +2 |
| 10 | 0.37 | no | +0.11 | deliver | −1 |
| 11 | 0.22 | yes | −0.34 | discard | 0 |
| 12 | 0.04 | no | −0.88 | discard | 0 |

The filter delivers seven documents, four relevant and three not, for $\text{T11U} = 2 \times 4 - 3 = 5$. Document 11 shows what a filter gives up. It is relevant, but its estimate fell below the threshold when it arrived, and it is gone. A ranking system would have placed it ninth, where a persistent reader could still find it.

Utility is unbounded below, and its scale depends on how many relevant documents a topic has. A single very poor topic, the track report notes, "might completely swamp" any number of good ones (§2.3). The track therefore normalized utility before averaging over topics. The best possible utility here is $\text{MaxU} = 2 \times 5 = 10$, delivering every relevant document and nothing else. The normalized utility is $\text{T11NU} = 5 / 10 = 0.5$. The scaled utility clips it at a floor $\text{MinNU} = -0.5$, below which the user is assumed to have stopped reading, and rescales to the range 0 to 1:

$$\text{T11SU} = \frac{\max(\text{T11NU}, \text{MinNU}) - \text{MinNU}}{1 - \text{MinNU}} = \frac{0.5 + 0.5}{1.5} = 0.667.$$

A filter that delivers nothing scores $\text{T11SU} = 0.5 / 1.5 = 0.333$, a baseline that a poor filter can fall below. The track drew that baseline on its result plots (§3.2). The 2002 report counts it "a welcome result" that most adaptive systems now did better than a system that never delivers anything (§4.3).

### Moving the threshold

Moving the threshold on the twelve-document stream trades deliveries against mistakes. Expected utility is the sum of $3p - 1$ over the delivered documents, and realized utility uses the judgments. The values are computed by `tools/experiments/foundations/filtering_utility.py`, with expected utility rounded to two places and T11SU to three:

| Threshold | Delivered | Relevant | Non-relevant | T11U | Expected utility | T11SU |
|---|---|---|---|---|---|---|
| 0 (deliver all) | 12 | 5 | 7 | 3 | 3.63 | 0.533 |
| 0.20 | 9 | 5 | 4 | 6 | 5.79 | 0.733 |
| 1/3 | 7 | 4 | 3 | 5 | 6.29 | 0.667 |
| 0.39 | 6 | 4 | 2 | 6 | 6.18 | 0.733 |
| 0.50 | 5 | 3 | 2 | 4 | 5.95 | 0.600 |
| 0.80 | 2 | 2 | 0 | 4 | 3.19 | 0.600 |
| 0.95 (deliver none) | 0 | 0 | 0 | 0 | 0.00 | 0.333 |

{{figure: filtering-utility.svg | Utility of the twelve-document stream as the delivery threshold moves from 0 to 1, with each document marked at its estimate (circles relevant, crosses not). Notice that the two curves peak in different places. The solid expected-utility curve is highest on a plateau that contains the threshold one third, where it reaches 6.29. The dashed realized utility jumps by plus 2 or minus 1 each time the threshold passes a relevant or non-relevant document, and on this short stream it happens to peak elsewhere, at 6.}}

**Example (a common misreading of the threshold table).** The fact that a threshold of 0.20 would have realized a utility of 6, where the threshold $1/3$ realized 5, does not show the derived threshold to be wrong. The derivation maximizes expected utility, and the expected utility is highest at $1/3$, as the table shows. Every document above that threshold adds a positive expected gain and every document below it a negative one. On a finite stream the maximum is a plateau, here every threshold from 0.28 up to just below 0.37, the nearest estimates on either side of $1/3$. The realized utility peaks at other thresholds because twelve documents are too few for chance to average out.

### Calibration: the condition the rule needs

The threshold rule is right on average only if the estimates are **calibrated**, meaning that among documents given $p = 0.4$, about 40 percent are relevant. The derivation multiplies each credit and debit by $p$. If the filter's 0.4 in fact means 0.2, the expected gains it adds up are wrong, and documents near the threshold land on the wrong side of it. Belkin and Croft (1992, "The Filtering Model") draw the consequence for filtering: the problem of setting the threshold "becomes the more general problem of obtaining accurate probability estimates". Manning, Raghavan, and Schütze (2008, §11.2.1) note that the optimality of the decision rule requires probabilities known correctly, which "is never the case in practice".

A ranked list asks less. Any estimate that puts the documents in the right order gives the right ranking, whether or not 0.4 means 40 percent. Robertson and Soboroff (2002, §2.3) make a related point about the measure: good ranking algorithms "seem to be relatively independent of the evaluation measure used", while good classification algorithms "need to relate very strongly" to it. The link to calibration is this page's. Croft, Metzler, and Strohman (2010, §10.4.1, p. 426) add a practical difficulty: a score threshold has to be tuned, and its scores must be comparable across profiles and over time.

Early in a profile's life the filter has seen little feedback, and its estimates are poor. Two groups in the 2002 track named the threshold as their focus, CLIPS (threshold adaptation) and IRIT (threshold calibration), and Microsoft Research Cambridge's rewritten component updated profiles and thresholds after each delivered document (Robertson and Soboroff, 2002, §3.1).

### Filtering and retrieval as two sides of one coin

Filtering and retrieval share their parts. Belkin and Croft (1992, "Probabilistic Models of Retrieval and Filtering" and "Conclusion") built a probabilistic model of each and concluded that they are "indeed two sides of the same coin". The representations, matching functions and term weights are the same. In this page's words, the roles of the query and the collection are exchanged; their model compares one incoming document with many profiles. The exchange is not a mirror image: in their model, documents and profiles are not symmetric, because the information need behind a profile is never observed. Of the differences they list ("General Concepts of Information Retrieval and Information Filtering"), two are the ones this page's framework uses. Retrieval serves "a one-time goal and one-time query", filtering "long-term goals or interests". Retrieval selects from "a relatively static database", filtering from "a dynamic datastream". They add that a filter's profiles are assumed to be good specifications of interests, where a query is always regarded as imperfect, and that timeliness matters far more to filtering.

The time dimension changes probability estimation in both directions, by Belkin and Croft's account ("The Filtering Model"). It is harder because collection statistics such as document frequency must be estimated from samples of documents already seen, while the stream is still arriving. It is easier because a profile lasts long enough to collect many examples of documents that satisfied it, so the filter has more chances to learn from feedback.

It also inverts the index. An inverted index of documents suits many documents compared with one query. A filter compares one document with perhaps thousands of profiles. So Belkin and Croft propose indexing each incoming document at filtering time and building inverted lists of the profiles' concepts. Croft, Metzler, and Strohman (2010, §10.4.1, pp. 430–431) describe indexing millions of profiles in the same way. [[search-engine-architecture|The Architecture of a Search Engine]] shows an engine computing in advance whatever does not depend on the query. In filtering the side that stays still is the profiles, so they are what gets indexed in advance.

Filtering also leads to classification. A profile trained on labeled examples of wanted and unwanted documents is a classifier. Croft, Metzler, and Strohman (2010, §10.4.1, p. 423) treat filtering as a supervised learning task whose training data may be no more than a single query. Manning, Raghavan, and Schütze (2008, opening of ch. 13, p. 254) find the methods for routing, filtering and text classification "essentially the same".

## Organizing collections: classification and clustering

Classification and clustering do not answer a query at all. They organize a collection so that people can browse it, or so that later retrieval works better. On this page's framework, both remove the query and replace the ranked list with labels or groups.

**Classification**, also called categorization, assigns documents to predefined categories: a news article to *sports* or *politics*, an email to *spam* or *not spam*, a medical paper to its subject headings. The categories are fixed in advance, and a classifier learns to assign them from labeled examples. Belkin and Croft (1992, introduction) separate it from filtering on exactly that point: the categories are static, where profiles change. Classification is supervised learning, and [[text-classification|Text Classification]] covers its classic text methods. [[naive-bayes|Naive Bayes Classification]] makes the same kind of conditional independence assumption as the [[binary-independence-model|Binary Independence Model]], with classes in place of relevance. Feature selection identifies the terms that best separate the classes.

Sahami, Dumais, Heckerman, and Horvitz (1998) applied Naive Bayes to junk email, and their threshold can be read as the filter's decision rule with lopsided costs. Losing a legitimate message costs far more than seeing a piece of junk (Introduction). So they classified a message as junk only if its probability of being junk was greater than 99.9 percent ("Using Domain-Specific Features", pp. 58–59). By this page's arithmetic, if discarding a legitimate message costs $c$ times as much as reading a junk one, discarding is worthwhile when the probability of junk exceeds $c/(1 + c)$. A threshold of 0.999 corresponds to $c = 999$. The paper states no cost ratio; it says the threshold is used "to reflect the asymmetric cost of errors" (p. 60), and the ratio of 999 is this page's reading. The authors did not believe that Naive Bayes, given its independence assumption, gives accurate probability estimates, but judged the 99.9 percent threshold "still reasonable" after examining the values it produced (p. 59). So the ratio of 999 is nominal: it holds only as far as the scores are calibrated, which the paper did not measure. They argued that the technology was "mature enough for deployment" (abstract).

**Clustering** groups documents by similarity without predefined categories. The groups emerge from the data, which makes clustering unsupervised. It serves two purposes in retrieval. As a browsing interface, it shows the structure of a collection or a result set. Results for `jaguar`, grouped by similarity, would separate the animal pages from the car pages without anyone naming the senses in advance. The Scatter/Gather system clustered a collection so that users could browse it by choosing clusters and having the system re-cluster their choices (Cutting, Karger, Pedersen, and Tukey, 1992). It was later applied to clustering search results (Hearst and Pedersen, 1996). As a retrieval aid, clustering relies on the **cluster hypothesis**: documents that are similar to each other tend to be relevant to the same requests (van Rijsbergen, 1979). If that holds, retrieving a whole cluster can find relevant documents that share few words with the query.

[[cluster-hypothesis|Clustering and the Cluster Hypothesis]] treats both uses and tests the hypothesis, and [[text-clustering|Text Clustering]] covers k-means, hierarchical methods, and how clusters are evaluated.

**Example (headings chosen beforehand).** Suppose the thesis student's results were shown under the headings *sea ice*, *species ranges*, and *policy*, chosen by a librarian beforehand. That is classification, because the categories were defined in advance and the system must assign documents to them. If the system instead found its own groups and the student had to name them afterwards, it would be clustering.

The difference between classification and clustering is the source of the categories. In the standard supervised setting, classification needs labeled training data and produces categories that people defined in advance. Clustering needs no labels and produces groups that people must then interpret. The need axis fits both loosely. A classifier serves a standing need, but an organization's rather than one person's, and a clustering of a result set serves whatever temporary need produced the results.

## Condensing documents: summarization

**Summarization** produces a shorter version of a document or a set of documents, and so changes the output's form from a list to text. Luhn (1958) supplied an early and influential method: score each sentence by the significant words it contains, and select the highest-scoring sentences. This is **extractive** summarization, which selects passages from the source. **Abstractive** summarization writes new text that paraphrases the source. It became practical with neural language models. Nenkova and McKeown (2011) survey the methods.

Summarization appears in retrieval in two places. The **snippet** shown for a search result is usually a query-biased summary, built by selecting the passages most related to the query (Tombros and Sanderson, 1998). The query is optional in summarization: a snippet is built for one, and a summary of a document in general is built without. **Multi-document summarization** condenses many retrieved documents into one overview. It is the task behind generated answers that cite several sources, and it has to avoid repeating what several sources say in common. For questions about a whole corpus, Edge and colleagues pre-write summaries of communities in a graph of extracted entities and combine them into one answer ([[from-local-to-global-a-graphrag-approach|From Local to Global: A GraphRAG Approach to Query-Focused Summarization]]).

## Extracting facts: information extraction

Summarization condenses text into shorter text; information extraction condenses it into records. **Information extraction** (IE) fills structured records from unstructured text. From a news report of a corporate acquisition, an extractor identifies the acquiring company, the acquired company, the price, and the date. Its two basic components are **named entity recognition**, which finds mentions of people, organizations, places, and dates, and **relation extraction**, which identifies how the entities are connected. The U.S. Message Understanding Conferences of the late 1980s and 1990s defined and evaluated these tasks (Grishman and Sundheim, 1996). On this page's framework, the query becomes a schema of facts to fill, and the output becomes records. Belkin and Croft (1992, introduction) mark the same shift from the other side: extraction systems emphasize "the extraction of facts", and which documents are relevant is "a secondary issue".

Retrieval and extraction support each other. Extraction improves retrieval by adding structure to the index, such as [[entity-oriented-search|entity fields]]. These allow a search for documents mentioning a particular company rather than any document containing the word. Retrieval makes extraction practical at scale by selecting the documents worth processing. [[knowledge-graphs|Knowledge graphs]], which answer factual questions directly on search results pages, combine curated structured sources with facts extracted from text. Dong and colleagues (2014) describe one such system, which fuses facts extracted from web pages with an existing curated knowledge base and attaches a probability to each.

## Following events: topic detection and tracking

A news stream adds time, and with it a new kind of target: the event. **Topic detection and tracking** (TDT) organizes a stream of news by event. A DARPA program in the late 1990s defined its tasks (Allan, 2002):

- **segmentation**: dividing a continuous stream, such as a transcribed broadcast, into separate stories;
- **first story detection**: recognizing the first story about an event not seen before;
- **tracking**: given a few stories about an event, finding the later stories about it;
- **detection**: grouping stories by event without any examples, a form of clustering in a stream.

TDT combines filtering, because the documents arrive over time, with clustering, because the groups are not known in advance. It changes all three of the framework's properties: no query or a few example stories, a standing interest in events as they unfold, and stories grouped by event. Yet its hardest problem lies on none of them. An event is narrower than a topic. Two stories about two different earthquakes share most of their vocabulary but describe different events, and a tracker must tell them apart. First story detection proved especially hard, because a new event often looks very much like an old one of the same kind. The framework places TDT correctly and says nothing about why it is difficult. News aggregators that group coverage of the same story perform the detection task.

## Finding people: expert search

Sometimes the answer to a need is a person, not a document. The thesis student, for instance, might be better served by the name of someone who studies sea-ice habitat than by another paper. **Expert finding** ranks people by their expertise on a topic, using the documents associated with them: what they have written, the projects they have worked on, the messages they have sent. The TREC Enterprise track (2005–2008) evaluated expert finding on organizational collections; Balog et al. (2012) review its tasks and results.

Balog, Azzopardi, and de Rijke (2006) formalized two approaches. A **candidate model** builds a profile of each person from their documents and ranks the profiles against the query. A **document model** first ranks documents, then credits each relevant document's associated people. Both reuse document ranking; they differ in whether evidence is pooled per person before or after the query is scored.

On this page's three properties, expert finding is ad hoc search: an explicit query, a temporary need and a ranked list. What changes is what is retrieved: people, reached through documents. The task matters most inside organizations, where knowing who to ask is often worth more than any document (Balog et al., 2012).

## Answering questions

**Question answering** (QA) returns an answer rather than a document. Croft, Metzler, and Strohman (2010, §1.1) describe its goal as returning "a specific answer found in the text, rather than a list of documents". For `Who wrote the Federalist Papers?` the ideal response is three names, not a ranked list of pages. The TREC QA track, starting in 1999, evaluated systems on short factual questions (Voorhees, 1999). The architecture that emerged has dominated [[open-domain-question-answering|open-domain question answering]] since:

1. retrieve documents or passages likely to contain the answer;
2. extract candidate answers from them;
3. rank the candidates.

IBM's Watson, which won the quiz show *Jeopardy!* in 2011, was an elaborate version of that pipeline (Ferrucci et al., 2010). Neural reading-comprehension models replaced the extraction step with a model that reads a passage and identifies the answer span. Chen, Fisch, Weston, and Bordes (2017) combined such a reader with a TF-IDF retriever over Wikipedia. [[dense-passage-retrieval|Dense passage retrieval]] later replaced that kind of sparse retriever with two trained encoders, one for questions and one for passages.

[[rag-sequence-and-rag-token|Retrieval-augmented generation]] (Lewis et al., 2020) extends the same design: retrieve passages, then have a language model generate an answer from them. In later designs the model also takes part in retrieval, rewriting its query or retrieving again as its answer unfolds, as [[retrieval-in-a-loop|Retrieval in a Loop]] surveys. [[deciding-whether-to-retrieve|Deciding Whether to Retrieve]] treats the choice to retrieve at all as a decision under cost.

**Example (the retriever bounds the answer).** A retrieval-augmented system answers from the top five retrieved passages, and none of them mentions the answer. A better generator cannot reliably fix that. The retrieval step limits the quality of the answer, since a generator cannot use evidence it was never given. The converse fails too: good evidence does not guarantee that the generator uses it correctly. [[evaluating-retrieval-augmented-systems|Evaluating Retrieval-Augmented Systems]] treats how the two failures are told apart. An answer that cites retrieved passages can at least be checked against them. A question-answering system also makes the decision a ranked list leaves open. Cutting retrieval at five passages decides, before the generator reads anything, which evidence the answer can use.

## Beyond text: multimedia retrieval

Images, audio, and video have no words to index directly, apart from any speech or visible text they contain. Multimedia retrieval must therefore either find words for them or compare their content directly.

**Text surrogates** are the oldest approach and remain effective: captions, file names, surrounding page text, and the anchor text of links to an image. In 2010, Croft, Metzler, and Strohman wrote that the technology for searching non-text documents "relies on text descriptions of their content rather than the contents themselves" (§1.1). Progress was being made, they added, on comparing images directly. For an image found by the query `jaguar`, the surrounding text is often what says whether it shows the animal or the car. Spoken audio and video can be transcribed by speech recognition. Text in images and video frames can be read by optical character recognition. Both are then indexed as text. In the early years of the TRECVID video retrieval evaluations, many of the strongest video search systems relied heavily on transcripts of the spoken soundtrack (Smeaton, Over, and Kraaij, 2006, §5.4.2).

**Content-based retrieval** compares features computed from the media itself: color, texture, and shape for images, and spectral fingerprints for audio. Audio fingerprinting is a notable success. A recording can be identified from a few seconds of noisy audio by matching patterns of spectral peaks against an index of fingerprints (Wang, 2003). For general image retrieval, Smeulders and colleagues (2000) identified the **semantic gap**. Low-level features capture what an image looks like, not what it depicts. Two images can therefore look alike while showing different things, and the reverse.

Learned representations have narrowed that gap. Models trained on large collections of images with their captions map images and text into a shared vector space, so that a text query can be compared directly with images (Radford et al., 2021). Retrieval then becomes nearest-neighbor search in that space, the same operation as dense text retrieval, which [[history-of-information-retrieval|A History of Information Retrieval]] describes.

On this page's three properties, multimedia retrieval, like expert finding, is ad hoc search. A text query against images is still an explicit query for a temporary need, answered with a ranked list. What changes is the content retrieved, one of the dimensions Croft, Metzler, and Strohman (2010, §1.1, Table 1.1) keep apart from tasks. That is why its central problem, the semantic gap, is one of representation.

## How the applications relate

The framework's three properties take a fixed set of values. The query is explicit (typed for the occasion), standing (a stored profile or specification) or absent. The need is temporary or standing. The output is a ranked list, a decision for each document, category labels, groups, text, records or an answer. A cell that names two values means the task comes in both forms. The last column records what is retrieved, the content dimension that Croft, Metzler, and Strohman (2010, §1.1, Table 1.1) keep apart from tasks and from settings.

| Application | Query | Need | Output | What is retrieved |
|---|---|---|---|---|
| Ad hoc search | Explicit | Temporary | Ranked list | Documents |
| Filtering, SDI | Standing | Standing | Decision for each document | Documents |
| Routing (push) | Standing | Standing | Decision for each document (a destination) | Documents |
| Routing (TREC) | Standing | Standing | Ranked list | Documents |
| Classification | None | Standing | Category labels | Documents |
| Clustering | None, or explicit when a result set is grouped | Temporary or standing | Groups | Documents |
| Summarization | Explicit or none | Temporary or standing | Text | Passages |
| Information extraction | Standing (a schema of facts) | Temporary or standing | Records | Facts |
| Topic detection and tracking | None, or standing (example stories) | Standing | Groups | Stories, grouped by event |
| Expert finding | Explicit | Temporary | Ranked list | People, through documents |
| Question answering | Explicit | Temporary | Answer | Answers, with their passages |
| Multimedia retrieval | Explicit (text or an example) | Temporary | Ranked list | Images, audio or video |

Read as a test of the framework, the table sorts the tasks cleanly. Every row from filtering to question answering differs from ad hoc search in at least one of the three properties. Expert finding and multimedia retrieval differ in none: they are ad hoc search over another unit or another kind of content, as web and desktop search are ad hoc search over other collections. What separates them is the last column. Topic detection and tracking differs in all three properties, but its hard problem, telling one event from another of the same kind, lies on none of them. The properties explain filtering's hard problem, the threshold, only because its output is a decision.

Nearly all of these tasks reuse, with modest changes:

- the representations built in [[text-processing-and-indexing|Text Processing and Indexing]];
- the weighting and similarity of [[vector-space-model|The Vector Space Model]];
- the probability estimates of [[probabilistic-retrieval|Probabilistic Retrieval]];
- the measures of [[retrieval-evaluation|Retrieval Evaluation]].

Classification and clustering add learning, from labeled examples and from structure in unlabeled data. The tasks that end in a decision add a threshold, and with it the need for calibrated estimates.

### Ad hoc search across settings

Ad hoc search itself varies with its setting, the collection and the people searching it. The two tables below summarize the settings. Each row condenses the page that treats the setting in detail: [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]], [[enterprise-personal-and-product-search|Enterprise, Personal, and Product Search]], and [[search-in-professional-domains|Search in Professional Domains]]. The first table describes what the system searches and how people ask.

| Setting | Collection | Typical query | Freshness |
|---|---|---|---|
| Web | Billions of pages, open, partly adversarial | Short keywords; navigational, informational, or transactional | News pages change many times a day; most pages far less often |
| Enterprise | An organization's repositories, versioned and permissioned | Short; often for one official document | The current version of a policy or procedure |
| Personal | One person's files, mail, and messages | A known item, remembered by date, sender, or type | Items just received |
| Product | A structured catalog of records | Product type plus attributes | Prices and stock change continuously |
| Legal | Case law and statutes; in discovery, a party's files and mail | Boolean with proximity operators; in discovery, a request for responsive documents | Later decisions change what is good law |
| Patent | Patents and technical literature in many languages | A whole patent application | Prior art is fixed by the filing date |
| Systematic review | Literature databases such as MEDLINE | A long Boolean strategy of controlled and free-text terms | Searches are rerun before publication |

The second table describes what success means in each setting and how it is measured.

| Setting | Priority | Cost of a miss | Typical evaluation |
|---|---|---|---|
| Web | Precision in the first few results | Low: other good pages exist | Graded judgments at the top ([[ndcg|nDCG]]), clicks and [[online-evaluation|online experiments]] |
| Enterprise | Finding the one right document | A wrong or obsolete answer | Success at rank n on answers located by hand or from site maps (Fagin et al., 2003, §5.1; Hawking, 2004, §4.3); test collections such as the TREC Enterprise track's (Craswell, de Vries and Soboroff, 2005) |
| Personal | The one known item | The user knows the system failed | User studies and logged behavior |
| Product | Precision toward a purchase | A lost sale | Purchases and other behavioral measures |
| Legal discovery | Recall at acceptable precision | Documents withheld that should have been produced | Recall and precision estimated from sampled review |
| Patent | Recall | An invalid patent or a lost dispute | Recall and recall-oriented measures such as PRES (defined in [[search-in-professional-domains|Search in Professional Domains]]) |
| Systematic review | Recall | A biased summary of the evidence | Recall, and the number of citations screened |

**Example (the settings that need recall).** Three of these settings care most about recall rather than about the first few results: legal discovery, patents, and systematic reviews. Their task is to find everything, and one missed document can change the outcome. The "Priority" and "Cost of a miss" columns of the second table show the split.

Read down the "Priority" column and the settings divide into two groups.

- **The top of the ranking.** Where one good answer satisfies the need (web, product) or the target is a single item (enterprise, personal), the measures concentrate on the first few results.
- **Everything.** Where the task is to find everything (legal discovery, patents, systematic reviews), the measures are built on [[precision-and-recall|recall]]. Searchers accept long result lists and Boolean query languages to get it.

The same split separates the evaluation measures of [[retrieval-evaluation|Retrieval Evaluation]]: precision at $k$ and nDCG for the first group, recall and recall-oriented measures for the second. The split follows the "Cost of a miss" column. In the filter's terms, a large penalty $m$ for a missed relevant document lowers the threshold $b/(a + m + b)$, so more documents have to be examined. Reading this column through that threshold is the page's own connection; the settings themselves are ranked searches, where the reader, not a threshold, decides how far down to go.

## Terms used on this page

- **Ad hoc search**: ranked search for a one-off query against a relatively static collection.
- **Profile**: a stored description of a standing interest, used as a standing query.
- **Selective dissemination of information** (SDI): matching each new document against stored profiles and sending matches to their users.
- **Filtering**: deciding for each document in a stream whether to deliver it.
- **Routing**: sending each document to destinations (push sense), or ranking documents for a profile without assigning them (TREC sense).
- **Linear utility**: a filter's score, credit for relevant documents delivered minus debit for non-relevant ones; T11U in TREC 2002.
- **Calibrated estimate**: a probability of relevance that matches the share of relevant documents among those given it.
- **Classification**: assigning documents to categories defined in advance, learned from labeled examples.
- **Clustering**: grouping documents by similarity without predefined categories.
- **Cluster hypothesis**: similar documents tend to be relevant to the same requests.
- **Known-item search**: searching for an item the searcher knows exists.
- **Semantic gap**: the difference between what low-level media features capture and what an image or recording depicts.

## Worked problems

These problems are posed on the twelve-document stream and the TREC 2002 utility measure. The reference-pass block of `tools/experiments/foundations/filtering_utility.py` recomputes every number.

**Problem 1 (expected utility at the derived threshold, by hand).** Compute the expected utility of the filter at the threshold $1/3$ from the estimates, show that it cannot be raised by moving the threshold to 0.27 or to 0.37, and compare the number of relevant documents the estimates predict for the whole stream with the number there are.

*Solution.* The expected utility is 6.29; it falls to 6.13 at 0.27 and to 6.18 at 0.37; and the estimates predict 5.21 relevant documents where there are 5.

- The seven delivered documents have estimates 0.55, 0.92, 0.41, 0.74, 0.63, 0.81 and 0.37, which sum to 4.43. Each contributes $3p - 1$, so the total is $3 \times 4.43 - 7 = 13.29 - 7 = 6.29$.
- Lowering the threshold to 0.27 adds document 6, with $p = 0.28$ and expected gain $3 \times 0.28 - 1 = -0.16$: $6.29 - 0.16 = 6.13$.
- Raising it to 0.37 removes document 10, with $p = 0.37$ and expected gain $+0.11$: $6.29 - 0.11 = 6.18$.
- Any threshold from 0.28 up to just below 0.37 delivers the same seven documents, so the expected utility is 6.29 on that whole range. Every document outside the set has a negative expected gain and every document inside a positive one, so no other set of deliveries has a higher expected utility.
- The twelve estimates sum to 5.21. If the estimates are calibrated, that sum is the expected number of relevant documents in the stream. The judgments give 5.

The last line is a weak check of calibration: it compares one total, on twelve documents. It does not show that documents given 0.4 are relevant 40 percent of the time, which would need many documents at each level.

**Problem 2 (a reader for whom mistakes cost more).** A second reader gains 1 from each relevant document delivered and loses 3 for each non-relevant one. Find the threshold, the documents delivered from the same stream, and the realized and expected utility. Then score the first reader's seven deliveries with the second reader's utility.

*Solution.* The threshold is $3/4$; the filter delivers documents 2 and 9 for a utility of 2 (expected 0.92); and the first reader's deliveries would cost this reader 5.

- Threshold: $b/(a + b) = 3/(1 + 3) = 3/4$.
- Only documents 2 ($p = 0.92$) and 9 ($p = 0.81$) exceed it. Both are relevant, so the realized utility is $1 \times 2 - 3 \times 0 = 2$.
- The expected contribution of a delivery is $p - 3(1 - p) = 4p - 3$: $4 \times 0.92 - 3 = 0.68$ and $4 \times 0.81 - 3 = 0.24$, total 0.92.
- The seven documents delivered at the threshold $1/3$ are four relevant and three not. For this reader that is $1 \times 4 - 3 \times 3 = -5$, with expected utility $4 \times 4.43 - 7 \times 3 = 17.72 - 21 = -3.28$.

The same stream, the same estimates and the same filter are worth $+5$ to one reader and $-5$ to the other. The threshold is not a property of the filter. It is set by what a mistake costs the reader, so the measure has to be chosen before a filter can be tuned. Robertson and Soboroff (2002, §2.3) say the same of classification algorithms in general.

**Problem 3 (scaled utility below the baseline).** Compute T11SU for three filters on the stream: one that delivers exactly the five documents the threshold $1/3$ discarded, one that delivers the seven non-relevant documents and nothing else, and one that delivers nothing.

*Solution.* The scores are 0.200, 0 and 0.333: both active filters are worse than delivering nothing.

- The discarded documents are 3, 6, 8, 11 and 12, of which only 11 is relevant. $\text{T11U} = 2 \times 1 - 4 = -2$ and $\text{T11NU} = -2/10 = -0.2$. That is above the floor of $-0.5$, so $\text{T11SU} = (-0.2 + 0.5)/1.5 = 0.200$.
- Seven non-relevant deliveries give $\text{T11U} = -7$ and $\text{T11NU} = -0.7$, which is below the floor. The clipped value is $-0.5$ and $\text{T11SU} = (-0.5 + 0.5)/1.5 = 0$. The same score is reached at $\text{T11U} = -5$ already, where $\text{T11NU}$ equals the floor: the measure does not distinguish a bad filter from a worse one past that point.
- Delivering nothing gives $\text{T11U} = 0$, $\text{T11NU} = 0$ and $\text{T11SU} = 0.5/1.5 = 0.333$.

The scale therefore reads as follows on this stream: 1 for delivering exactly the five relevant documents, 0.667 for the filter at the threshold $1/3$, 0.333 for silence, and anything lower for a filter whose deliveries do more harm than good.

## The score is shared; the cost of a mistake sets the decision

Every task on this page begins the same way, by representing text and estimating how well each document fits a need. The tasks part at what they do with that estimate. Ad hoc search sorts by it and leaves the reader to decide where to stop, so it needs only the right order. A filter, a spam classifier or a question-answering system must decide where relevance ends. The right place follows from what each kind of mistake costs: $1/3$ for the TREC 2002 utility and $1/2$ for equal costs, and 0.999 on the probability of junk for a filter that must not lose legitimate mail, which means delivering any message with more than a 0.1 percent chance of being legitimate. A decision of that kind is only as good as the calibration of the estimates it thresholds, which a ranking does not need. The settings of ad hoc search split along the same line, by what a missed document costs. The three-property comparison sorts the tasks by what they change; expert finding and multimedia retrieval change none of the three, because they are ad hoc search over people and over media.

Other pages take these tasks further. [[search-in-professional-domains|Search in Professional Domains]] describes how lawyers, patent examiners and systematic reviewers search when a miss is expensive, and why they still write Boolean strategies and estimate recall by sampling. [[enterprise-personal-and-product-search|Enterprise, Personal, and Product Search]] treats the settings without the web's links and clicks: permissions in enterprise search, re-finding in personal search, and structured records in product search. [[probability-ranking-principle|The Probability Ranking Principle]] proves that ranking by probability of relevance is optimal and derives the threshold for retrieval with costs. [[text-classification|Text Classification]] develops the classifiers that filters become, and [[open-domain-question-answering|Open-Domain Question Answering]] follows the retrieve-then-read design from TREC-8 to dense retrievers.

## References

- Allan, J. (Ed.) (2002). *Topic Detection and Tracking: Event-based Information Organization*. Kluwer Academic Publishers.
- Balog, K., Azzopardi, L., and de Rijke, M. (2006). Formal models for expert finding in enterprise corpora. In *Proceedings of SIGIR 2006*, 43–50.
- Balog, K., Fang, Y., de Rijke, M., Serdyukov, P., and Si, L. (2012). Expertise retrieval. *Foundations and Trends in Information Retrieval*, 6(2–3), 127–256.
- Belkin, N. J., and Croft, W. B. (1992). Information filtering and information retrieval: Two sides of the same coin? *Communications of the ACM*, 35(12), 29–38. Cited from the reprint in the UMass CIIR publications archive (the introduction; "Models of Information Retrieval and Filtering", with "General Concepts of Information Retrieval and Information Filtering", "Probabilistic Models of Retrieval and Filtering" and "The Filtering Model"; and "Conclusion").
- Chen, D., Fisch, A., Weston, J., and Bordes, A. (2017). Reading Wikipedia to answer open-domain questions. In *Proceedings of ACL 2017*, 1870–1879.
- Craswell, N., de Vries, A. P., and Soboroff, I. (2005). Overview of the TREC-2005 Enterprise track. In *Proceedings of the Fourteenth Text REtrieval Conference (TREC 2005)*.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §1.1 (pp. 3–4) and §10.4.1 (pp. 423–432). Addison-Wesley. Cited from the authors' PDF edition.
- Cutting, D. R., Karger, D. R., Pedersen, J. O., and Tukey, J. W. (1992). Scatter/Gather: A cluster-based approach to browsing large document collections. In *Proceedings of SIGIR 1992*, 318–329.
- Dong, X. L., Gabrilovich, E., Heitz, G., Horn, W., Lao, N., Murphy, K., Strohmann, T., Sun, S., and Zhang, W. (2014). Knowledge Vault: A web-scale approach to probabilistic knowledge fusion. In *Proceedings of KDD 2014*, 601–610.
- Fagin, R., Kumar, R., McCurley, K. S., Novak, J., Sivakumar, D., Tomlin, J. A., and Williamson, D. P. (2003). Searching the workplace web. In *Proceedings of WWW 2003*, 366–375.
- Ferrucci, D., Brown, E., Chu-Carroll, J., et al. (2010). Building Watson: An overview of the DeepQA project. *AI Magazine*, 31(3), 59–79.
- Grishman, R., and Sundheim, B. (1996). Message Understanding Conference-6: A brief history. In *Proceedings of COLING 1996*, 466–471.
- Hawking, D. (2004). Challenges in enterprise search. In *Proceedings of the 15th Australasian Database Conference (ADC 2004)*, 15–24.
- Hearst, M. A., and Pedersen, J. O. (1996). Reexamining the cluster hypothesis: Scatter/Gather on retrieval results. In *Proceedings of SIGIR 1996*, 76–84.
- Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. In *Advances in Neural Information Processing Systems 33*.
- Luhn, H. P. (1958). A business intelligence system. *IBM Journal of Research and Development*, 2(4), 314–319.
- Luhn, H. P. (1958). The automatic creation of literature abstracts. *IBM Journal of Research and Development*, 2(2), 159–165.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §1.1 (p. 5), §11.2 (pp. 221–222), the opening of ch. 13 (pp. 253–254) and §14.7 (p. 314). Cambridge University Press. Cited from the online edition (2009).
- Nenkova, A., and McKeown, K. (2011). Automatic summarization. *Foundations and Trends in Information Retrieval*, 5(2–3), 103–233.
- Radford, A., Kim, J. W., Hallacy, C., et al. (2021). Learning transferable visual models from natural language supervision. In *Proceedings of ICML 2021*, 8748–8763.
- Robertson, S., and Soboroff, I. (2002). The TREC 2002 filtering track report. In *Proceedings of the Eleventh Text REtrieval Conference (TREC 2002)*.
- Sahami, M., Dumais, S., Heckerman, D., and Horvitz, E. (1998). A Bayesian approach to filtering junk e-mail. In *Learning for Text Categorization: Papers from the AAAI Workshop*, Technical Report WS-98-05, 55–62.
- Smeaton, A. F., Over, P., and Kraaij, W. (2006). Evaluation campaigns and TRECVid. In *Proceedings of the 8th ACM International Workshop on Multimedia Information Retrieval*, 321–330.
- Smeulders, A. W. M., Worring, M., Santini, S., Gupta, A., and Jain, R. (2000). Content-based image retrieval at the end of the early years. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 22(12), 1349–1380.
- Tombros, A., and Sanderson, M. (1998). Advantages of query biased summaries in information retrieval. In *Proceedings of SIGIR 1998*, 2–10.
- van Rijsbergen, C. J. (1979). *Information Retrieval*, 2nd edition, chapter 3. Butterworths.
- Voorhees, E. M. (1999). The TREC-8 question answering track report. In *Proceedings of the Eighth Text REtrieval Conference (TREC-8)*, 77–82.
- Wang, A. (2003). An industrial-strength audio search algorithm. In *Proceedings of the 4th International Conference on Music Information Retrieval (ISMIR 2003)*.
