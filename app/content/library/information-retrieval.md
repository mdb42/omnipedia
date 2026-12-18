---
title: Information Retrieval
summary: A collection that continues the information retrieval course on this site past its last unit, toward storing and retrieving information for language models, with embeddings and dense retrieval, vector search, neural ranking, retrieval-augmented generation, efficient query processing, learning to rank, knowledge stores and memory, queries and conversations, and long context and context management. Units not yet written are listed as plain text.
tags: information retrieval, search, dense retrieval, vector search, retrieval-augmented generation
type: topic
order: 5
---

Information retrieval is the study of finding, in a large collection, the items that answer a need for information. The course I took as CSC 790 covered its classical core in ten units: Boolean and ranked retrieval, indexing, the vector space and probabilistic models, evaluation, classification, clustering, web crawling and topic models. This collection continues from where the course stopped. Its direction is set by one purpose: storing and retrieving information for language models, which need text represented so that meaning can be matched, a way to search those representations quickly, a way to rank a short list precisely, and a way to hand what was found to the model and check what the model did with it.

The units are written as reference material. Each result that can be derived is derived on the page, each claim about how well a method works is cited to the paper that measured it, and the page says which is which. Worked examples are computed in full by scripts kept with the site's source (`tools/experiments/`). Many of them use this site's own search engine as the test bed, described in [[how-this-search-works]]. Material that is still changing quickly is confined to named, published methods and carries the date it was written.

Units and articles that are not yet written appear below as plain text.

## The course

The ten units of the course are listed on the [course page](/library/information-retrieval) and are the prerequisite for everything below.

- [[information-retrieval-foundations|Foundations of Information Retrieval]]
- [[text-processing-and-indexing|Text Processing and Indexing]]
- [[boolean-retrieval|Boolean Retrieval]]
- [[vector-space-model|The Vector Space Model]]
- [[retrieval-evaluation|Retrieval Evaluation]]
- [[probabilistic-retrieval|Probabilistic Retrieval]]
- [[text-classification|Text Classification]]
- [[text-clustering|Text Clustering]]
- [[web-crawling|Web Crawling]]
- [[topic-modeling|Topic Modeling]]

## Retrieval with learned representations

The route from sparse term vectors to learned ones, and from a single ranked list to a pipeline.

- [[text-embeddings-and-dense-retrieval|Text Embeddings and Dense Retrieval]]: how text becomes a vector such that near vectors mean related text, how an encoder is trained for retrieval, and where one vector per passage fails.
- [[vector-search|Vector Search]]: finding the nearest vectors among millions without comparing against all of them, with the accuracy given up stated as a number.
- [[neural-ranking-and-hybrid-retrieval|Neural Ranking and Hybrid Retrieval]]: ranking a short list with a model that reads the query and passage together, the designs between that and a single vector, and combining lexical and learned retrieval.
- [[retrieval-augmented-generation|Retrieval-Augmented Generation]]: what happens after retrieval when the reader is a language model.

## Engines and ranking

Classical subjects that the course introduced and that these units take to full depth.

- [[efficient-query-processing|Efficient Query Processing]]: answering a query without scoring every posting, storing the index in less memory, and updating it without rebuilding.
- [[learning-to-rank-methods|Learning to Rank Methods]]: the methods behind [[learning-to-rank]], each derived in full, and learning from clicks.

## Knowledge and memory

Stores with more structure than a heap of passages, and stores the model keeps itself.

- [[knowledge-stores-and-memory|Knowledge Stores and Memory for Language Models]]: entities and the links from text to them, knowledge graphs and how they are queried, ranking entities, embeddings that predict missing facts, the model's weights as the index, and, as reading notes, the memory agents write for themselves.

## Queries and conversations

The query itself as the object of study, for a person at a search box and for a language model searching mid-conversation.

- [[queries-and-conversations|Queries and Conversations]]: predicting how well a query will be answered, deciding whether to retrieve at all, rewriting a follow-up question into one that stands alone, and, planned, asking clarifying questions, recognizing intent and completing a query as it is typed.

## Long context

The context window as a store of its own: when it replaces retrieval, how much of it a model uses, and how to keep it small.

- [[long-context-and-context-management|Long Context and Context Management]]: long context against retrieval and the cost of each per query, measuring what a model reads in a long context, compressing retrieved passages, and compacting a conversation's history.

## Later

No further units are planned yet.
