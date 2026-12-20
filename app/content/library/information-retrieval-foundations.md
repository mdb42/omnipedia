---
title: Foundations of Information Retrieval
summary: What a retrieval system estimates and how a search engine is built. The problem and its vocabulary, relevance and why assessors disagree, the field's history as problems and the ideas that answered them, an engine's two processes from four documents to a billion, the settings where search is used, from filtering to legal discovery, and an engine whose parts can be replaced. Two examples run through: the query `climate arctic biodiversity` and the ambiguous `jaguar`.
tags: information retrieval, search engines
type: topic
parent: information-retrieval
---

The articles below cover what a retrieval system is for and how a search engine is assembled: the problem and its vocabulary, relevance, the history of the field, the architecture of an engine from a handful of documents to the web, the settings in which search is used, and the design of an engine whose parts can be replaced. Its articles draw on Manning, Raghavan and Schütze (2008): chapter 1 for the definition, chapter 8 for relevance, chapters 19–21 for the web and chapters 4, 5 and 20 for scale. Croft, Metzler and Strohman (2010, ch. 1–2) is the source for the architecture, van Rijsbergen (1979, ch. 1) for the contrast with databases and Sanderson and Croft (2012) for the history, and the articles also cite the original papers. They use precision, recall, TF-IDF and BM25 on small examples without deriving them; building the index, the ranking models and their evaluation each have their own part of the collection.

A thesis student types `climate arctic biodiversity` into a search box. Some of the most useful documents may never use the word *biodiversity*; they speak of species ranges or sea-ice habitat instead. Some documents that contain all three words are useless, such as a report that discusses Arctic weather in its first section and tropical biodiversity in its last. A second searcher types `jaguar`, which could mean an animal or a car, and the word alone does not say which.

In both cases the machine sees only the words, never the need behind them, and a web engine must answer from an index of billions of pages in well under a second. It cannot know what either searcher needs. It organizes the pages in advance into an index, estimates from the words and other evidence how likely each page is to help, and returns the pages in the order of that estimate. Several articles cut the student's question down to a few one-sentence documents, small enough to check by hand, and `jaguar` returns where a query's meaning is ambiguous.

**Information retrieval** is the study of finding material, usually text, that satisfies an information need from within a large collection. Each part of the definition hides a difficulty. The need exists in someone's head and reaches the system only as a few typed words. The material is written by thousands of authors who never anticipated the query. "Satisfies" is a human judgment that no system can observe directly. Retrieval systems manage this uncertainty instead of removing it: they rank documents by an estimate of how likely each one is to be useful, and they are judged by how well that ranking agrees with people.

## What a retrieval system estimates, and where its methods came from

A system that ranks by estimated usefulness needs to know what it is estimating, and the methods it estimates with each began as the answer to a particular problem.

- [[what-is-information-retrieval|What Information Retrieval Is]]: shows why matching words fails in both directions, admitting false matches and missing documents that use other words. On six Arctic documents, neither AND nor OR on the student's three words finds the relevant document that shares none of them. It defines the basic vocabulary, separates retrieval from databases, [[natural-language-processing|natural language processing]] and recommendation, and asks what is at stake when systems decide what people see.
- [[relevance|Relevance]]: defines relevance as a relationship between a document and a person's need at a moment, not a property of the document, and reports that assessors who disagree about which documents are relevant still rank systems in nearly the same order (Voorhees, 2000), so test collections support comparison rather than absolute measurement. The agreement statistics are computed on twelve documents judged by two assessors.
- [[history-of-information-retrieval|A History of Information Retrieval]]: traces each part of a modern search engine to the problem it answered, from microfilm selectors and edge-notched cards through Luhn's word counts, the Cranfield experiments, SMART and TREC to link analysis, learned ranking and neural retrieval, and argues that new methods rarely replace old ones and more often absorb them.

## How a search engine is built, from four documents to the web

Reading a large collection at query time is out of the question, so nearly all of an engine's work happens before the query arrives, and the query is answered from an [[inverted-index|inverted index]].

- [[search-engine-architecture|The Architecture of a Search Engine]]: describes a search engine, after Croft, Metzler and Strohman, as two processes sharing an index, offline indexing and online query processing, and carries four short Arctic documents through every stage, by hand and through this site's own engine. Ranking can use only what the index stored, so it cannot recover a match the stemmer lost.
- [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]]: follows one query through a web engine, from its intent (navigational, informational or transactional) and its rewriting to cheap candidate generation and staged scoring with costlier models on fewer documents, then duplicate removal, diversity for the ambiguous `jaguar`, and snippets.
- [[search-at-scale|Search at Scale]]: works out how one query reaches an index spread over many machines, sized for an illustrative billion documents: the index's size sets the number of shards, the query load sets the number of replicas, and a query sent to every shard waits for the slowest.

## Where search is used, and what each setting changes

A search engine's parts also serve tasks other than ranked web search. Each such task or setting changes something web search takes for granted: whether there is a query, what form the answer takes, what evidence there is to rank with, or what counts as success.

- [[search-applications|Search Applications]]: compares the tasks built from a search engine's parts, from routing and filtering to question answering, by three things each can change: whether there is a query, whether the need is temporary or standing, and the form of the output; expert finding and multimedia retrieval change none of them and are ad hoc search over people and media. A filter's delivery threshold is derived from what each mistake costs and worked on a twelve-document stream.
- [[search-in-professional-domains|Search in Professional Domains]]: explains how legal, medical, patent and scholarly search work where a missed document is costly and the searcher cannot see what was missed, so that recall, authority and controlled vocabularies matter more than speed. A systematic review search is built block by block on thirty citations printed in full.
- [[enterprise-personal-and-product-search|Enterprise, Personal, and Product Search]]: shows what is left to rank with when links and clicks are scarce: access control and its cost inside an organization, sparse link structure, items that people already know exist and re-find by date or sender, and catalog records ranked toward a purchase, with facet counts on a small catalog.

## Designing an engine whose parts can be replaced

Comparing two ranking models is fair only if everything but the model stays fixed.

- [[designing-a-modular-search-engine|Designing a Modular Search Engine]]: shows how to build an engine so that one part can change while the rest stays fixed, by putting text analysis, indexing, query processing and ranking behind narrow interfaces, each replaceable and testable on its own, with a Python sketch run on the four Arctic documents. This site's own search engine is a second example.

## An index built in advance, a ranking judged by people

A retrieval system never observes the need it serves. In ranked search, whatever does not depend on the query is computed in advance into an index. At query time the system estimates usefulness from the words and whatever other evidence the setting provides: links and clicks on the web, dates and senders in a person's own mail, a catalog's attributes in a store. Inside an organization, what the searcher is allowed to see limits what may be shown. The ranking is then judged against assessors' judgments, and assessors who disagree about which documents are relevant still rank systems in nearly the same order. The settings change the evidence and what counts as success. Filtering reverses the structure: it stores the need and scores each document as it arrives, and it still estimates usefulness and is judged against people's judgments.

Later parts of the collection take this structure further. [[text-processing-and-indexing|Text Processing and Indexing]] builds the inverted index from raw bytes and records what each step loses. [[boolean-retrieval|Boolean Retrieval]] and [[vector-space-model|The Vector Space Model]] are the steps toward the estimate, from a set to a graded score, and [[probabilistic-retrieval|Probabilistic Retrieval]] makes it explicit, deriving ranking from the probability of relevance through the Binary Independence Model to BM25. [[retrieval-evaluation|Retrieval Evaluation]] shows how to decide, fairly and repeatably, that one system is better than another. The document that never uses the query's words is taken up by [[topic-modeling|Topic Modeling]] and, with learned vectors, [[text-embeddings-and-dense-retrieval|Text Embeddings and Dense Retrieval]].

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapters 1, 4, 5, 8 and 19–21. Cambridge University Press.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, chapters 1–2. Addison-Wesley.
- van Rijsbergen, C. J. (1979). *Information Retrieval*, 2nd edition. Butterworths.
- Sanderson, M., and Croft, W. B. (2012). The history of information retrieval research. *Proceedings of the IEEE*, 100 (Special Centennial Issue), 1444–1451.
- Voorhees, E. M. (2000). Variations in relevance judgments and the measurement of retrieval effectiveness. *Information Processing and Management*, 36(5), 697–716.
