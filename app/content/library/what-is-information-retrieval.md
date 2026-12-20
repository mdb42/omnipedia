---
title: What Information Retrieval Is
summary: What information retrieval is and why it is hard. The textbook definition; the vocabulary of information needs, queries, documents, collections and relevance; and why a system that sees only the query must rank by estimated relevance. Polysemy, synonymy, underspecified queries and the vocabulary mismatch Furnas and colleagues measured, worked by hand on six Arctic documents for the query `climate arctic biodiversity`, where AND and OR both fail. Why the collection is indexed before any query arrives. How retrieval differs from databases, natural language processing and recommendation, what is at stake when rankings decide what people read, and three worked problems.
tags: information retrieval, foundations
parent: information-retrieval-foundations
---

Information retrieval finds material that satisfies an information need in a collection too large to read at query time (Manning, Raghavan, and Schütze, 2008). Seeing only the query, a system can only estimate relevance. Word matching fails both ways: polysemy admits false matches, synonymy causes misses, and two people picked the same word for a thing under 20 percent of the time (Furnas et al., 1987). On six Arctic documents, AND on `climate arctic biodiversity` gives precision 0.50 and recall 0.33, OR gives 0.40 and 0.67; neither finds the relevant document sharing no query word. Scanning an illustrative petabyte takes 11.6 days per query, hence indexing. Unlike a database query, a retrieval query has no single correct answer. Limits: the documents are constructed; Furnas et al. measured naming, not searching.

A graduate student begins a thesis on how climate change is affecting Arctic biodiversity. The relevant literature is spread across ecology journals, climate assessments, government reports and field datasets, far more than one person can read. The student does not want every document that contains the words *climate*, *Arctic* and *biodiversity*. A report that discusses Arctic weather in its first section and tropical biodiversity in its last contains all three words and is useless. What the student wants is documents about a *relationship*: how a changing climate is altering which species live in the Arctic, and in what numbers. Some of the most useful documents may never use the word *biodiversity* at all. They speak instead of species ranges, population decline or sea-ice habitat. A system that sees only the words cannot know for certain which documents serve the student. It estimates, from the words and whatever other evidence it has, how likely each document is to serve, ranks the documents by that estimate, and is measured afterward against the judgments of people.

That gap, between the words a document contains and whether it serves the person asking, is the subject of **information retrieval**: the study of finding material, usually text, that satisfies an information need from within a large collection. It matters because the gap never closes. Every search engine, library catalog, email search box and retrieval step in front of a language model works across it. Manning, Raghavan, and Schütze (2008, ch. 1) observe that retrieval was once the work of reference librarians, paralegals and similar professional searchers. By 2008, they write, hundreds of millions of people did it every day through web search and email search.

This page assumes no earlier page. It is the home of the field's basic vocabulary (information need, query, document, collection), of the vocabulary mismatch problem, and of the contrast between data retrieval and information retrieval. [[relevance|Relevance]] is the home of relevance itself, and [[precision-and-recall|Precision, Recall, and the F Measure]] of the two measures this page uses on its example. The page follows Manning, Raghavan, and Schütze (2008, ch. 1 and §1.1), Croft, Metzler, and Strohman (2010, §§1.1–1.3) and van Rijsbergen (1979, ch. 1), with the original papers.

## The definition: a need, a collection, and a judgment by a person

The standard textbook definition of information retrieval names a need, a collection and a standard of success. It is that of Manning, Raghavan, and Schütze (2008, ch. 1):

> Information retrieval (IR) is finding material (usually documents) of an unstructured nature (usually text) that satisfies an information need from within large collections (usually stored on computers).

Each qualifier rules something in or out:

- *Material* is usually documents, but the same methods apply to passages, products, images, people and source code.
- *Unstructured* means the data has no schema that tells a program where the answer is. A news article has no field called `main_claim`. The textbook adds that almost no data are truly unstructured: text has headings, paragraphs and footnotes, often marked up explicitly. Retrieval also serves "semistructured" requests, such as a document whose title contains *Java* and whose body contains *threading* (Manning, Raghavan, and Schütze, 2008, ch. 1). What is missing is a structure that says what the text means.
- *Satisfies an information need* means success is defined by a person, not by a formal condition.
- *Large collections* means the system cannot read everything at query time. It must organize the collection in advance so that a request can be answered in a fraction of a second.

The last qualifier carries more weight than it seems to. Van Rijsbergen (1979, ch. 1, "Information retrieval") points out that retrieval is simple in principle: a person could read every document in the store, keep the relevant ones and discard the rest, and that would be "perfect" retrieval. It is impracticable because nobody has the time to read the collection. When computers became available for non-numerical work, he writes, many expected that a computer could do the reading instead. It soon became apparent that the natural-language text caused input and storage problems, and that the intellectual problem of characterizing what a document is about, so as to decide whether it is relevant, was left unsolved. Van Rijsbergen thought future hardware might ease the first. Two obstacles remain, and they are the two difficulties of retrieval. The first, that no one has time to read the whole store, is the size of the collection. The second, characterizing what a document is about, is the meaning of text.

An older definition, Gerard Salton's from 1968, describes the field by its activities instead of its goal. Retrieval is "concerned with the structure, analysis, organization, storage, searching, and retrieval of information" (quoted in Croft, Metzler, and Strohman, 2010, §1.1). Salton's definition lists the work a system does, and the textbook's names the standard that work is judged by. Together they give a working summary: information retrieval is the representation, organization and search of large collections of human-language data so that people can find what they need in them.

A narrower definition, which van Rijsbergen (1979, ch. 1) quotes from Lancaster, draws the field's edge in a different place. On it, a retrieval system "does not inform (i.e. change the knowledge of) the user on the subject of his inquiry"; it informs the user of the existence and whereabouts of documents that relate to the request. Van Rijsbergen notes that this excludes question-answering systems. The boundary has moved since: [[open-domain-question-answering|open-domain question answering]] and [[retrieval-augmented-generation|retrieval-augmented generation]] retrieve passages and then answer from them. Retrieval in the strict sense is still the first step of both.

## Need, query, document, collection and relevance

The definition of information retrieval names a need, a collection and a standard of success, and five terms describe their parts.

An **information need** is the gap in someone's knowledge that prompts a search. Manning, Raghavan, and Schütze (2008, §1.1) define it as "the topic about which the user desires to know more". It is internal and often only partly formed. A student preparing for a debate may need "the strongest arguments for and against nuclear power, with evidence for each." A patient may need to understand what a set of symptoms could mean. The need is what the system is ultimately trying to serve, and it is never directly observable.

A **query** is what the person gives the system to stand for the need: in the textbook's words, "what the user conveys to the computer in an attempt to communicate the information need" (Manning, Raghavan, and Schütze, 2008, §1.1). It is almost always a compressed and imperfect version of the need. The debate student might type `nuclear power pros and cons`, `is nuclear energy safe` or `cost of nuclear plants per megawatt`. Each query captures only part of the need. Croft, Metzler, and Strohman (2010, §1.2) give a one-word case: `cats` could be a request for where to buy cats or for a description of the Broadway musical. Web queries in particular are short, typically two or three words, so most of the need is left for the system to infer. In a log of about a billion requests to the AltaVista engine, the distinct queries with at least one term averaged 2.35 terms (Silverstein, Marais, Henzinger, and Moricz, 1999, Table 2).

A **document** is the unit the system returns. It may be a web page, a scientific article, an email, a product listing, a paragraph or a video. Choosing the unit is a design decision with consequences for both indexing and evaluation. If an entire book is one document, a query matches it when its terms appear hundreds of pages apart. If every sentence is a document, no single unit contains enough context to be judged. [[document-delineation|From Bytes to Documents]] treats the choice.

A **collection**, or corpus, is the set of documents the system can search. Collections range from one person's files to a company's internal documents to the indexed web, which changes continuously. The web's size is usually put at tens of billions of pages. That is an order of magnitude and not a count: no authoritative figure exists, and the sizes used later on this page are round numbers chosen for the arithmetic.

**Relevance** is the relationship between a document and an information need: whether the document helps. The textbook's definition puts the judgment with the person: a document is relevant "if it is one that the user perceives as containing information of value with respect to their personal information need" (Manning, Raghavan, and Schütze, 2008, §1.1). Relevance is the central concept of the field and the hardest to pin down. A document can be on topic but already known to the reader, out of date, too technical, or from an unreliable source. Croft, Metzler, and Strohman (2010, §1.2) name the distinction. A news story about a tornado in Kansas is *topically relevant* to the query `severe weather events`. The person who asked may still not count it relevant if she has seen it before, if it is five years old, or if it is in Chinese from a Chinese news agency. *User relevance* takes those features into account. Relevance also depends on who is asking. For the query `jaguar`, a page about the animal is relevant to a zoologist and irrelevant to someone shopping for a car. [[relevance|Relevance]] treats the concept in full.

**Example (matching the query is not relevance).** A document that contains all three words of the thesis student's query, `climate arctic biodiversity`, is not necessarily relevant, because relevance is defined with respect to the need, not the query. The Arctic weather report with a closing section on tropical biodiversity matches every query term and fails the need. A document can also match none of the terms and serve the need well. Lewis and Spärck Jones (1996, §3) give a case of the second kind. A reader who wants to learn about "cheap production methods for simple prefabricated housing" may be served by a document titled "Reed mat huts of Madagascar: design and construction". The title shares no word with the statement of the need. The six Arctic documents later on this page include one document of each kind.

## A retrieval system: an index built in advance, a ranking at query time

A retrieval system works with the query and the collection, never with the need, and its basic shape follows from that. It processes the collection in advance into an **index**, a data structure that maps terms to the documents containing them (the [[inverted-index|inverted index]] is the standard form). When a query arrives, the system works in four steps:

1. it analyzes the query the same way it analyzed the documents;
2. it uses the index to find candidate documents;
3. it scores each candidate by an estimate of its relevance;
4. it returns a **ranked list**.

[[search-engine-architecture|The Architecture of a Search Engine]] follows a small collection through each of these steps.

{{figure: ir-problem.svg | The retrieval problem. The need exists only in the searcher's head; the system sees the query, a few words standing in for it, and answers from an index built before the query arrived. Notice where success is judged: at the end of the loop, by the person reading the ranked list, who may then reformulate and try again. Every arrow loses information, which is why retrieval estimates relevance rather than computing it.}}

The diagram of the retrieval problem shows an asymmetry. Everything the system works with (the query, the index, the scores) sits on the system's side. The standard it is judged by sits with the searcher, where the system cannot reach. Retrieval models are methods for estimating well across that gap, and [[retrieval-evaluation|evaluation]] is the method for measuring, after the fact, how good the estimates were.

Each arrow loses something definite. The query compresses the need into a few words. The index keeps a representation of each document, not its meaning. Van Rijsbergen (1979, ch. 1, "An information retrieval system") stressed that most systems of his time stored only that representation: once a document had been processed, its text was lost. Systems that keep the full text still search a representation of it, and whatever the representation leaves out is lost to the match. Lewis and Spärck Jones (1996, §3) count this reduction of documents to their descriptions among three constraints that make retrieval uncertain. The other two are the variability of the words that express a concept and the underspecification of requests.

## Why matching words fails in both directions

Matching the words of a query against the words of a document fails because natural language does not map words to meanings one to one. Two failures follow:

- **Polysemy** is one word with several meanings. `python` may refer to a snake or a programming language, and `bank` to a river's edge or a financial institution. Polysemy produces false matches: documents that contain the query word in the wrong sense.
- **Synonymy** is several words with one meaning: *car* and *automobile*, *heart attack* and *myocardial infarction*. Synonymy produces misses: relevant documents that express the idea in other words.

{{figure: polysemy-synonymy.svg | Why word matching fails in both directions. Left: a query about the programming language and a page about the snake reduce to the same index term, so the page matches although it is useless (a false match). Right: a query for car and a page about automobiles share no index term, so the page is never found although it is exactly what was wanted (a miss). Notice that the matcher compares only the gray boxes; the meanings above them never reach it.}}

Polysemy does less damage to a query of several words than the one-word example suggests, for a reason that lies in the matching itself. When a document and a query match on several words, the individual words are likely to be used in the same sense in both. Lewis and Spärck Jones (1996, §7) report this from a study by Krovetz and Croft, and conclude that the matching process "itself has provided a kind of disambiguation." A page that contains *python*, *install* and *package* is unlikely to be about snakes. The mechanism tends to settle the sense of each word. It says nothing about the relation between them. The Arctic weather report with a section on tropical biodiversity uses all three of the student's words in their intended senses and still fails the need, because the words are present without the relationship the student asked about.

Queries add a further layer: **underspecification**. A two-word query rarely says which sense is intended, what kind of document is wanted, or how much the person already knows. Lewis and Spärck Jones (1996, §3) separate two kinds. A request is *vague* when the searcher may not realize it is ambiguous (*cheap* as economical, or *cheap* as low quality), and *incomplete* when the searcher has left out a detail that matters (*housing* where *temporary housing* was meant). They trace it to the searcher's ignorance before reading: a person searching in order to learn about a subject cannot yet describe it fully. The query `java` could be a request for a programming tutorial, a travel guide to the Indonesian island, or the history of coffee. The shortest queries are the ones the several-word mechanism cannot help, since there is only one word to match; Lewis and Spärck Jones (1996, §4) note that statistical retrieval depends on requests that "provide several terms for alternative matches." The system must commit to a ranking anyway. That is why web engines often diversify the top results to cover several plausible readings. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] works through the method on `jaguar`, and [[result-diversification|Result Diversification]] treats it in full, with maximal marginal relevance and its properties proved.

The two failures differ in one more way. A false match from polysemy usually shows up on the results page, where the searcher can see it and add a word to exclude it. A miss from synonymy is harder to notice: the document never appears, so the results page itself gives the searcher no sign that it exists. Misses are therefore the failure a searcher is least able to correct, and how far people's words for the same thing diverge has been measured.

## Vocabulary mismatch: two people rarely choose the same word

The vocabulary mismatch problem is synonymy at scale: the words a searcher uses for a concept often differ from the words an author used for it. Furnas, Landauer, Gomez, and Dumais (1987) ran a series of experiments in which people named common objects and operations. Examples were the commands a text editor should have and the keywords for recipes. Across five such domains, two people spontaneously chose the same main word for the same thing less than 20 percent of the time. The paper's abstract puts the probability that two people favor the same term below 0.20 in every one of the five domains. The experiments asked people to name things, not to search a collection, but the mismatch they measured is the one a searcher meets. An author describing "novel oncological therapies" and a searcher asking for "effective cancer treatments" may mean the same thing and share no words. Manning, Raghavan, and Schütze (2008, §1.1) give a retrieval example of the same kind: a person interested in *pipeline leaks* wants the documents that say *pipeline rupture* as well.

A system that matches only literal terms will therefore miss a large share of the relevant documents for almost any query. Much of the field's history consists of methods for closing that gap. They work by different mechanisms:

- **Normalization** maps variants of a word to one form, so that a document using a variant matches. Stemming conflates *retrieve*, *retrieval* and *retrieving* ([[stemming-and-lemmatization|Stemming and Lemmatization]]).
- **Term weighting** does not add any matches. It changes the order of the documents that do match, so that the distinctive words count most ([[tf-idf|TF-IDF Weighting]] and its successors). It addresses false matches and poor ordering, not misses.
- **Query expansion** adds related words that the searcher did not type, from thesauri or from the top results themselves ([[relevance-feedback|Relevance Feedback]] and [[query-expansion|Query Expansion]]).
- **Controlled vocabularies** assign each document standard subject headings from a fixed list, such as the U.S. National Library of Medicine's Medical Subject Headings, so that author and searcher meet on the indexer's term instead of their own. Van Rijsbergen (1979, ch. 1) describes the indexer's task as anticipating the terms a user would employ, and so as implicitly constructing queries for which the document is relevant.
- **Representations learned from data** place texts with related meanings near each other even when they share no word, from latent semantic indexing ([[topic-modeling|Topic Modeling]]) to the dense neural embeddings of [[text-embeddings-and-dense-retrieval|Text Embeddings and Dense Retrieval]].

None of these solves the problem completely, and each has costs, often some precision (the share of retrieved documents that are relevant) traded for recall (the share of relevant documents that are retrieved), or some efficiency for effectiveness. The trade has a cause. A change that lets more nonidentical words match can admit documents in which the match is wrong as well as those in which it is right. Lewis and Spärck Jones (1996, §3) state the pattern for indexing generally. Descriptions must be both normalizing and accurate, both discriminating and summarizing, and "variations in indexing that raise precision more often than not lower recall, and vice versa." Whether a method helps depends on the collection and its users.

## Six Arctic documents: false matches and misses checked by hand

The failures of word matching are easiest to see on a collection small enough to inspect. Six one-sentence documents stand in for the thesis student's literature. The need is evidence about how a changing climate is altering Arctic species. Three of the documents (B, C and D) serve it and three do not. The query is the obvious one, `climate arctic biodiversity`.

| Doc | Text | Query words present | Serves the need? |
|---|---|---|---|
| A | Arctic climate in 2023: a record warm summer, with a closing section on tropical biodiversity hotspots. | climate, arctic, biodiversity | no |
| B | Climate change and Arctic biodiversity: an assessment of species at risk. | climate, arctic, biodiversity | yes |
| C | Warming tundra lets red foxes push north into the range of the Arctic fox. | arctic | yes |
| D | Shrinking sea ice leaves polar bears and ringed seals with less habitat. | none | yes |
| E | Biodiversity in tropical rainforests is declining with deforestation. | biodiversity | no |
| F | Ice cores record the Arctic climate of the last 100,000 years. | climate, arctic | no |

A system that demands every query word, as a Boolean AND does, retrieves A and B and nothing else. Half of what it returns is useless, because A contains the three words without the relationship between them. And it finds only one of the three documents the student needs. Two measures count the two failures; [[precision-and-recall|Precision, Recall, and the F Measure]] is their home. **Precision** is the fraction of retrieved documents that serve the need. **Recall** is the fraction of the documents that serve the need that were retrieved. The AND result has precision $1/2 = 0.50$ and recall $1/3 \approx 0.33$.

**Example (loosening AND to OR).** A Boolean OR, which retrieves every document containing at least one query word, repairs only part of what the AND query missed. OR retrieves A, B, C, E and F. Recall rises to $2/3 \approx 0.67$, because C now gets in on the single word *arctic*. But precision falls to $2/5 = 0.40$, because E and F get in the same way. And D is still missing, since it contains none of the words. Loosening the condition trades precision for recall, and no Boolean condition on the query's words reaches a document that contains none of them.

Ranking by the number of query words present does better on recall than either set, since nothing is excluded. But the order is poor: A and B (three words each), then F (two), then C and E (one each), then D (none). The student must read all six documents to find all three useful ones. Each failure has a different cause:

- A is a **false match**: the words are present but not the relationship.
- C is a **partial mismatch**: the author wrote *warming* and *range* where the query said *climate* and *biodiversity*.
- D is a **complete mismatch**. It is entirely about Arctic species losing habitat to a warming climate, and it shares no word with the query at all.

D shows the limit of every method that scores a document by the query's own words. Under any score that adds nonnegative weights for the query words a document contains (a count of query words, TF-IDF or BM25), D scores zero, the lowest score possible, so no reweighting of the query's words can raise it on evidence of its own. Only a method that brings in words the searcher did not type, or that represents meaning rather than words, can find it.

The example is constructed, but the pattern is general, and the remedies each take one piece of it. [[tf-idf|Term weighting]] makes the rarer and more telling words count for more, which improves the order among documents that match. [[relevance-feedback|Relevance feedback]] would let the student mark B as good and add its words *species* and *risk* to the query. Lewis and Spärck Jones (1996, §4) describe the same mechanism, in which words from a document marked relevant can "promote a hitherto uninspected document." In a real collection many relevant documents share such words, though in this small one neither C nor D does. Representations learned from data can place *polar bears losing sea-ice habitat* near *Arctic biodiversity* without a shared word. One such method is [[dense-passage-retrieval|dense passage retrieval]] (Karpukhin et al., 2020), in which two neural encoders, one for queries and one for passages, map each to a vector, and passages are ranked by the inner product of the query's vector with theirs. [[learned-sparse-retrieval|Learned sparse retrieval]] keeps the inverted index but lets a trained model add to each document terms its text lacks, another way to reach a document like D.

## Why the collection is indexed before any query arrives

Size is the other difficulty of retrieval, besides meaning, and it would remain even if language were perfectly clear. For a small collection, reading every document at query time works. Manning, Raghavan, and Schütze (2008, §1.1) note that Shakespeare's collected works are a bit under one million words, and that a linear scan of them, "grepping" in the Unix sense, is all a simple query needs. They give three reasons to do more: to search collections of billions to trillions of words quickly, to allow more flexible matching such as one word within five words of another, and to rank documents rather than list them. The way to avoid scanning, they write, is to index the documents in advance.

The field learned this by trying the alternative. Van Rijsbergen (1979, ch. 1, "IR in perspective") records that early experimental retrieval systems kept their documents in serial files read from start to finish. That organization was efficient when many queries were processed together in a batch, and it proved inadequate once each query needed a short response in real time. The inverted file was adopted instead. He adds that for a long time no one realized that computers would not give an acceptable retrieval time on a large document set unless some logical structure was imposed on it.

A rough calculation shows why the index is not optional. Suppose, for illustration, a collection of 50 billion web pages averaging 20 kilobytes of text each. That is $5 \times 10^{10} \times 2 \times 10^{4} = 10^{15}$ bytes, a petabyte. Reading it once at a sustained gigabyte per second takes $10^{6}$ seconds, about 11.6 days, for a single query. An inverted index answers the same query by reading only the lists of documents for the query's few terms. At web scale even those lists are divided among thousands of machines. The sizes here are round numbers chosen to make the arithmetic easy, not measurements of any engine. No plausible choice of sizes changes the conclusion: scanning loses by a factor in the millions. The index has a price of its own. It holds a representation fixed before any query was seen, so a distinction the index did not record cannot be recovered at query time; [[search-engine-architecture|The Architecture of a Search Engine]] shows a case with a stemmer.

A retrieval system therefore has two objectives that pull against each other:

- **Effectiveness** is the quality of the ranking: how well it places relevant documents above nonrelevant ones.
- **Efficiency** is the cost of producing it: response time, memory, disk and machines.

Croft, Metzler, and Strohman (2010, §1.3) list the efficiency measures a deployed search engine is held to (response time, query throughput and indexing speed) and note that web engines must give subsecond responses to millions of queries a day. A ranking method that is more accurate but ten times slower may be unusable at that budget. Much of the engineering of search engines exists to make effective models affordable: compressed indexes, early termination, and multi-stage ranking.

## Data retrieval and information retrieval

Several neighboring fields also handle text and answer requests, and the clearest contrast is with database management systems. C. J. van Rijsbergen (1979, ch. 1, Table 1.1) drew the contrast as a distinction between *data retrieval* and *information retrieval*. The table below adapts his comparison; the row on data is added here, after Croft, Metzler, and Strohman (2010, §1.1), and the last row restates his "error response" in plainer terms:

| | Data retrieval (databases) | Information retrieval |
|---|---|---|
| Matching | Exact match | Partial or best match |
| Data | Structured records with a schema | Unstructured or semi-structured text |
| Inference | Deduction | Induction |
| Query language | Formal and artificial (SQL) | Natural language or keywords |
| Query specification | Complete | Incomplete |
| Items wanted | Those that match | Those that are relevant |
| Model | Deterministic | Probabilistic |
| Effect of a small error | The answer is wrong | The answer degrades gracefully |

The rows are connected. Van Rijsbergen describes inference in information retrieval as inductive: relations hold only with some degree of certainty, so confidence in an inference varies, and that is why he calls data retrieval deterministic and information retrieval probabilistic. A data-retrieval query is generally a complete specification of what is wanted, while an information-retrieval query is "invariably incomplete". He ties the difference partly to what is sought: relevant documents rather than exactly matching items. The extent of a match is then taken to indicate how likely an item is to be relevant. The same difference explains the last row. In data retrieval an error in matching fails to retrieve the wanted item, a total failure; in information retrieval a small error in matching generally does not affect performance significantly (van Rijsbergen, 1979, ch. 1). He grants that the boundary between the two is vague and keeps the distinction as a useful one.

A database query such as

```sql
SELECT name FROM employees
WHERE hire_date >= '2025-07-01' AND salary > 50000;
```

has a correct answer, and any system that returns a different set of rows is broken. A retrieval query such as `employees who might lead the new analytics team` has no single correct answer that follows from the query itself, only better and worse rankings. Croft, Metzler, and Strohman (2010, §1.1) put the contrast in banking terms. An account record's number and balance are well defined in both format and meaning, so a request for accounts with balances over 50,000 dollars is easy to answer. A news story about the merger of two banks is stored as text, and deciding whether it answers `bank merger` means comparing the meaning of texts.

The difference shapes the data structures each field uses. Databases rely on B-trees and hash indexes over typed fields, while retrieval systems rely on the inverted index over terms. It also shapes how each is evaluated. A database is tested for correctness. A retrieval system is measured statistically against human judgments, as described in [[retrieval-evaluation|Retrieval Evaluation]].

The same collection often supports both kinds of request. The difference lies in whether the request can be checked mechanically against the stored data:

| Collection | A data-retrieval request | An information-retrieval request |
|---|---|---|
| Library catalog | Books by Salton published after 1980 | A readable introduction to how search engines rank pages |
| Email archive | Messages from the finance team sent in May | The message in which someone agreed to the new budget |
| Online shop | Running shoes, size 10, under 80 dollars | Shoes comfortable enough to stand in all day |
| Court records | Cases filed in this district in 2024 | Earlier rulings on facts like these |

Each request on the left has an answer that any correct system returns exactly. Each request on the right needs a judgment about the meaning of text, and two careful people could disagree about the best answer. Lewis and Spärck Jones (1996, §8) give the condition that separates the columns: in data retrieval the stored information is "precoded for specific properties" and the categories a query can use have to be known in advance.

**Example (one query, both kinds).** A shopper types `waterproof hiking boots under 120 dollars for wide feet`, and the request mixes data retrieval with information retrieval. The price limit is data retrieval: a stored price either is or is not under 120 dollars. Waterproofing may be either, depending on whether the shop records it as an attribute. "For wide feet" is information retrieval unless the shop stores widths, because deciding whether a boot suits wide feet means reading descriptions and reviews. Which part is which depends on what the shop precoded, not on the words of the query.

In practice the two converge. Most relational databases offer full-text search, and most search engines support structured filters, such as restricting results to a price range or a date. An online store's search box usually runs a retrieval model over product descriptions and database-style filters over attributes in the same request ([[enterprise-personal-and-product-search|Enterprise, Personal, and Product Search]] works through such a catalog). Lewis and Spärck Jones (1996, §8) suggest a movement in the other direction too: retrieval techniques could relax a database query automatically when the exact one returns nothing. The distinction remains useful as a way of identifying which part of a problem is exact and which part depends on judgment.

## Retrieval and natural language processing

[[natural-language-processing|Natural language processing]] (NLP) aims to analyze, understand and generate human language: parsing, translation, summarization, sentiment analysis. Retrieval aims to find documents that serve a need, which may or may not require understanding them deeply. Whether understanding helps ranking was an open question for decades, and its history runs against a natural expectation.

The expectation was that a system which represented the language of a text better would retrieve better; Lewis and Spärck Jones (1996, §4) call such improvements "intuitively plausible". Retrieval research found otherwise for the methods then available. Croft, Metzler, and Strohman (2010, §1.2) note that retrieval models typically model the statistical properties of text rather than its linguistic structure. They count word occurrences and pay little attention to whether a word is a noun or an adjective. That view of text began with H. P. Luhn's word-frequency work in the 1950s, and it did not become popular in NLP until the 1990s. Lewis and Spärck Jones (1996, §4) review three decades of tests of indexing languages. Indexing by single words or word stems did at least as well as indexing by controlled vocabularies, whether produced by hand or by automatic language processing. Automatically combining single terms into multi-word phrases or more complex structures gave "only small and inconsistent improvements" over using several single terms in a query. Statistical methods that weight single terms gave significant improvements over Boolean querying. They conclude that the evidence then available did not show linguistically motivated indexing doing better than simple statistical indexing of single words.

They attach conditions to these tests. The tests used at most 30,000 documents, and usually far fewer; they mostly neglected non-European languages; and they searched titles and abstracts, not full texts (Lewis and Spärck Jones, 1996, §4). Typical effectiveness, they add, was in the range of 30 to 60 percent recall or precision, so there was room for improvement. Why linguistic sophistication added so little they leave partly open, listing several possibilities (§4). In §7, cautioning that simple NLP strategies may still add little, they give a reason, which is not a verdict against NLP: the basic statistical methods had already "picked some of the easy fruit off the tree". When a query and a document match on several words, the matching words are likely to be used in the same sense, so the match itself tends to disambiguate. Relevance feedback, for its part, can add words related to the query, much as a knowledge base of related terms would. So far, they add, choices among statistical retrieval methods had mattered more than choices among text representations. Their closing advice is to "test, test, and test again", because in retrieval it is easy to intuit wrongly that a method will work (§10).

The relationship has since changed. Retrieval uses NLP for query understanding, entity recognition and spelling correction. Neural language models trained on large corpora produce document representations that capture similarity of meaning beyond surface words, though they can still miss exact terms that lexical matching would catch. In the other direction, retrieval supplies NLP systems with evidence: [[open-domain-question-answering|question answering]] and [[retrieval-augmented-generation|retrieval-augmented generation]] both begin by retrieving passages for a language model to read. The fields share methods, but the questions they ask remain different. Retrieval asks which documents to show and in what order.

## Retrieval and recommendation

A recommender system differs from a retrieval system in having no explicit query. It suggests items using a person's past behavior, the behavior of similar people, or the features of the items themselves. A list of films "you might like" is a recommendation; a search for `science fiction films about first contact` is retrieval.

Recommendation is closely related to **information filtering**, in which a standing profile is matched against a stream of new documents using the same representations and matching functions as retrieval. Croft, Metzler, and Strohman (2010, §1.1) list filtering beside ad hoc search, classification and question answering among the tasks retrieval studies. [[search-applications|Search Applications]] describes filtering and its relationship to ad hoc search. Modern systems blur the line further. Search results are personalized using a person's history, and recommendations are retrieved by treating the person's profile as an implicit query.

## Choosing between retrieval and its neighbors

Retrieval and the three neighboring fields each fit a different kind of problem, and the choice of tool follows from the problem:

- precise questions over structured data belong to a database;
- questions about the language itself, such as what a sentence means or how to translate it, belong to NLP;
- proactive suggestions from patterns of behavior belong to a recommender;
- retrieval fits when the data is mostly text, the need can be stated only approximately, and the result must be ranked by how likely each item is to help.

Many real systems combine all four. What sets retrieval apart is that its answer is a ranking by estimated usefulness, and a ranking used by many people can be wrong in a systematic way, with the error repeated for every one of them.

## What is at stake when a ranking decides what people read

Retrieval systems decide what people see: their ranking is an estimate, and people act on it as if it were an answer. A search engine that ranks one source above another shapes what millions of people read about a medical treatment, a political candidate or a historical event. Few users look past the first page of results: in the AltaVista log of Silverstein et al. (1999, Table 7), only the first screen of ten results was viewed for 85 percent of queries. The ranking function therefore operates as a gatekeeper even when no person intends it to.

Several concerns follow from that role.

**Bias.** Rankings learned from data reproduce the patterns in the data. Safiya Noble (2018) documented searches for terms describing Black women that returned demeaning and sexualized results. The outcome was produced by the interaction of popularity signals, advertising, and the content that existed to be ranked. Image searches for occupations have shown similar skews. Kay, Matuszek, and Munson (2015) compared the share of women in the top image results for a set of occupations with the share of women working in each, and found women underrepresented and stereotypes exaggerated. Metaxa and colleagues (2021) repeated the comparison for gender and added race.

**Personalization and filter bubbles.** Tailoring results to each person's history improves relevance by most measures. But Eli Pariser (2011) argued that it can also narrow the range of views a person encounters, since the system learns to show more of whatever was clicked before. How strongly this happens in practice is still disputed.

**Fairness to providers.** Rankings allocate attention, and attention has economic value. A system that always favors already-popular items concentrates exposure, so that newer or smaller sources struggle to be seen at all, regardless of their quality. A ranking that spreads exposure more evenly departs, by construction, from an order by estimated relevance alone, so the two aims have to be weighed against each other.

**Opacity.** A Boolean query or a TF-IDF score can be explained term by term. A ranking produced by a learned model with thousands of features, or by a neural network, cannot be decomposed so directly. Explanation methods such as feature attribution approximate why a model scored a document as it did. They do not fully account for its behavior, which makes errors and biases harder to find and correct.

Olteanu and colleagues (2019) organized these concerns as FACTS-IR: fairness, accountability, confidentiality, transparency and safety. The practical consequence for system builders is that optimizing a single effectiveness metric is not the whole job. Every design choice in a ranking system encodes a judgment about whose needs count, including which signals to use, what to optimize, and how to evaluate.

## Terms used on this page

- **Information need**: the gap in a person's knowledge that prompts a search; never observed by the system.
- **Query**: what the person gives the system to stand for the need.
- **Document**: the unit the system returns. **Collection** (corpus): the set of documents it can search.
- **Relevance**: whether a document serves the need; *topical* relevance asks whether it is on the subject, *user* relevance whether it helps this person.
- **Index**: a structure built in advance that maps terms to the documents containing them; the **inverted index** is its standard form.
- **Polysemy** and **synonymy**: one word with several meanings, and several words with one meaning; they cause false matches and misses.
- **Underspecified query**: a query that leaves the sense, the kind of document or the searcher's knowledge unstated.
- **Vocabulary mismatch**: a searcher's words for a concept differing from an author's.
- **Precision** and **recall**: the fraction of retrieved documents that are relevant, and the fraction of relevant documents that are retrieved.
- **Effectiveness** and **efficiency**: the quality of a ranking, and the cost of producing it.
- **Data retrieval**: exact-match retrieval of precoded records, as in a database.
- **Information filtering**: matching a standing profile against a stream of new documents.

## Worked problems

The problems are posed on the six Arctic documents and on the illustrative web-scale sizes of this page. The script `tools/experiments/foundations/worked_examples.py` recomputes every number.

**Problem 1 (every AND and OR query on the three words).** Consider every query that can be built from the words *climate*, *arctic* and *biodiversity* using AND and OR alone, with no NOT. Find the largest precision and the largest recall any of them reaches on the six documents, and the queries that reach both.

*Solution.* The largest precision is $1/2$ and the largest recall is $2/3$, and the one-word query `arctic` reaches both. The argument uses one property of such queries. If a document satisfies a query built from AND and OR, then so does every document that contains the same query words and more, because adding a word can turn a part of the query from false to true and never the reverse.

- A and B contain all three words, so they satisfy every such query. D contains none, so it satisfies none. Every result therefore contains the nonrelevant A, the relevant B, and not the relevant D. Recall is at most $2/3$.
- If C is not retrieved, B is the only relevant document in the result, and with A present the precision is at most $1/2$.
- If C is retrieved, the query is satisfied by a document whose only query word is *arctic*. Then F, which contains *arctic* and *climate*, satisfies it too. The result contains A, B, C and F, with two relevant documents among at least four, so the precision is again at most $2/4 = 1/2$.

The script enumerates all 18 such queries (the Boolean functions of three inputs that never turn false when an input turns true, leaving out the two constant ones). They produce only six different result sets:

| Result set | Queries | Precision | Recall |
|---|---|---|---|
| A, B | 4 | $1/2$ | $1/3$ |
| A, B, E | 1 | $1/3$ | $1/3$ |
| A, B, F | 6 | $1/3$ | $1/3$ |
| A, B, C, F | 3 | $2/4$ | $2/3$ |
| A, B, E, F | 2 | $1/4$ | $1/3$ |
| A, B, C, E, F | 2 | $2/5$ | $2/3$ |

The fourth row is the best on both measures. It is the result of `arctic` alone, and also of `arctic OR climate` and `arctic OR (climate AND biodiversity)`, which differ from it only on combinations of words that no document here has (*climate* without *arctic*). The three-word AND query `climate AND arctic AND biodiversity` is the first row, so on this collection the single word does better than the conjunction: equal precision and twice the recall. No query of this kind retrieves D.

**Problem 2 (the count ranking, cutoff by cutoff).** Rank the six documents by the number of query words they contain, breaking ties alphabetically, and compute precision and recall after each rank. State how the tie between A and B changes the first row.

*Solution.* The order is A, B, F, C, E, D, with counts 3, 3, 2, 1, 1, 0. The relevant documents are B, C and D.

| Cutoff $k$ | Document at rank $k$ | Relevant so far | Precision at $k$ | Recall at $k$ |
|---|---|---|---|---|
| 1 | A | 0 | $0/1 = 0.00$ | $0/3 = 0.00$ |
| 2 | B | 1 | $1/2 = 0.50$ | $1/3 \approx 0.33$ |
| 3 | F | 1 | $1/3 \approx 0.33$ | $1/3 \approx 0.33$ |
| 4 | C | 2 | $2/4 = 0.50$ | $2/3 \approx 0.67$ |
| 5 | E | 2 | $2/5 = 0.40$ | $2/3 \approx 0.67$ |
| 6 | D | 3 | $3/6 = 0.50$ | $3/3 = 1.00$ |

A and B tie with three words each, and the count gives no reason to prefer either. If the tie is broken the other way, B is first and the first row becomes precision $1/1$ and recall $1/3$; the rows from $k = 2$ on are unchanged. C and E also tie, and exchanging them moves the second relevant document from rank 4 to rank 5. Under every tie-break, D is last, so recall reaches 1 only when all six documents have been read. Three rows repeat Boolean results. Cut after its top two documents the ranking is the AND result, cut after four it is the result of `arctic` alone from Problem 1, and cut after five it is the OR result, since the documents with at least one query word are exactly the first five.

**Problem 3 (scanning against reading postings).** With the illustrative sizes of this page (50 billion pages of 20 kilobytes, read at a gigabyte per second), find how many machines scanning in parallel would be needed to answer one query in 0.2 seconds. Then suppose each of three query terms occurs in 1 percent of the pages and each entry of a term's list takes 4 bytes. Find the time to read the three lists on one machine, and on 1,000 machines that each hold a thousandth of every list.

*Solution.* The scan needs 5 million machines for one query; the three lists take 6 seconds on one machine and 6 milliseconds on each of 1,000.

- Scan: the collection is $10^{15}$ bytes and one machine reads $10^{9}$ bytes per second, so one machine needs $10^{6}$ seconds. To finish in 0.2 seconds takes $10^{6} / 0.2 = 5 \times 10^{6}$ machines, all occupied by that one query.
- Lists: a term in 1 percent of $5 \times 10^{10}$ pages has $5 \times 10^{8}$ entries, which is $2 \times 10^{9}$ bytes at 4 bytes each. Three terms are $6 \times 10^{9}$ bytes, 6 seconds of reading on one machine. That is $10^{6}/6 \approx 167{,}000$ times less than the scan.
- Divided: with every list split evenly over 1,000 machines, each machine reads $6 \times 10^{9} / 1000 = 6 \times 10^{6}$ bytes, which takes 6 milliseconds, and the machines work at the same time.

The same thousand machines answer the next query 6 milliseconds later. The comparison ignores what the machines must then do with the lists (intersect and score them), and 4 bytes per entry is generous: [[index-compression|compression]] brings it to little more than one byte. [[search-at-scale|Search at Scale]] does the full estimate.

## The system estimates relevance and never observes it

A retrieval system never sees the need it serves. It sees a query that compresses the need into a few words. It matches the query against an index that fixed each document's representation before the query was asked, and it returns a ranking that only a person can judge. Every step between the need and the ranked list loses something, and each remedy for one loss pays with another. Loosening AND to OR bought recall with precision, normalizing words admits wrong matches with right ones, and indexing in advance buys speed at the price of whatever the index did not record. The six Arctic documents showed the hardest case, a relevant document that shares no word with the query. No Boolean query on those words retrieves it, and no score that adds nonnegative weights for them lifts it off the bottom of a ranking. What remains is estimation under uncertainty, judged afterward against people, and that is the sense in which a retrieval query, unlike a database query, has no single correct answer.

Other pages take up each part of that estimate. [[relevance|Relevance]] defines relevance as a relationship between a document and a person's need. It reports that assessors who disagree about which documents are relevant still rank systems in nearly the same order (Voorhees, 2000), so that relevance can be measured well enough to compare systems. [[precision-and-recall|Precision, Recall, and the F Measure]] develops the two measures used on the six documents, and [[retrieval-evaluation|Retrieval Evaluation]] shows how to decide, fairly and repeatably, that one system is better than another. [[history-of-information-retrieval|A History of Information Retrieval]] traces each part of a modern search engine to the problem it answered. [[search-engine-architecture|The Architecture of a Search Engine]] follows four short Arctic documents through the two processes, indexing and query processing, that share an index. The document that never uses the query's words is taken up by [[topic-modeling|Topic Modeling]] and, with learned vectors, [[text-embeddings-and-dense-retrieval|Text Embeddings and Dense Retrieval]].

## References

- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, chapter 1. Addison-Wesley.
- Furnas, G. W., Landauer, T. K., Gomez, L. M., and Dumais, S. T. (1987). The vocabulary problem in human-system communication. *Communications of the ACM*, 30(11), 964–971.
- Karpukhin, V., Oğuz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., and Yih, W. (2020). Dense passage retrieval for open-domain question answering. In *Proceedings of EMNLP 2020*, 6769–6781.
- Kay, M., Matuszek, C., and Munson, S. A. (2015). Unequal representation and gender stereotypes in image search results for occupations. In *Proceedings of CHI 2015*, 3819–3828.
- Krovetz, R., and Croft, W. B. (1992). Lexical ambiguity and information retrieval. *ACM Transactions on Information Systems*, 10(2), 115–141. Cited from Lewis and Spärck Jones (1996, §7); not read for this page.
- Lewis, D. D., and Spärck Jones, K. (1996). Natural language processing for information retrieval. *Communications of the ACM*, 39(1), 92–101. Section numbers follow the authors' final version, held in Karen Spärck Jones's paper archive at the University of Cambridge Computer Laboratory.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 1. Cambridge University Press.
- Metaxa, D., Gan, M. A., Goh, S., Hancock, J., and Landay, J. A. (2021). An image of society: Gender and racial representation and impact in image search results for occupations. *Proceedings of the ACM on Human-Computer Interaction*, 5(CSCW1), article 26.
- Noble, S. U. (2018). *Algorithms of Oppression: How Search Engines Reinforce Racism*. New York University Press.
- Olteanu, A., Garcia-Gathright, J., de Rijke, M., Ekstrand, M. D., et al. (2019). FACTS-IR: Fairness, accountability, confidentiality, transparency, and safety in information retrieval. *SIGIR Forum*, 53(2), 20–43.
- Pariser, E. (2011). *The Filter Bubble: What the Internet Is Hiding from You*. Penguin Press.
- Silverstein, C., Marais, H., Henzinger, M., and Moricz, M. (1999). Analysis of a very large web search engine query log. *SIGIR Forum*, 33(1), 6–12.
- van Rijsbergen, C. J. (1979). *Information Retrieval*, 2nd edition, chapter 1. Butterworths. Section names follow the edition the author published online.
- Voorhees, E. M. (2000). Variations in relevance judgments and the measurement of retrieval effectiveness. *Information Processing and Management*, 36(5), 697–716.
