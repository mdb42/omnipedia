---
title: Information Retrieval
summary: A collection on information retrieval, the study of finding in a large collection what satisfies a need for information. Ten classical units (indexing, Boolean, vector space and probabilistic retrieval, evaluation, classification, clustering, crawling and topic models) are the prerequisite for nine more, chosen for retrieval for language models: dense embeddings and vector search, neural ranking and hybrid retrieval, retrieval-augmented generation, efficient query processing, learning to rank, knowledge stores and memory, queries in conversation, and long context.
tags: information retrieval, search, dense retrieval, vector search, retrieval-augmented generation
type: topic
order: 7
---

Information retrieval is the study of finding, in a large collection, the material that satisfies a need for information. This collection covers it in nineteen units. Ten form the classical core: what retrieval is and how a search engine is built, text processing and the inverted index, Boolean, vector space and probabilistic retrieval, evaluation, classification, clustering, web crawling and topic models. They follow mainly Manning, Raghavan and Schütze (2008), with Croft, Metzler and Strohman (2010) for building an engine, and the original papers. The other nine are set by one purpose, storing and retrieving information for language models, and work from the original papers. Personalized ranking and the retrieval of images, audio and video have no unit.

Cranfield query 185 asks for *experimental studies on panel flutter*. Of the Cranfield collection's 1,400 aerodynamics abstracts, 542 contain at least one of its content words, and 9 are relevant ([[probabilistic-retrieval|Probabilistic Retrieval]] works through the query). A system sees only the words, and the words cannot tell it which 9. It can estimate, from the words and other evidence, how likely each abstract is to help, and rank the abstracts by that estimate. It is then judged by how well its ranking agrees with the people who decided which 9 were relevant.

The classical core builds the estimate in steps. A Boolean query returns a set and tends to retrieve too many documents or too few, so the vector space model gives every document a graded score. Probabilistic retrieval derives the score from what a ranking needs to estimate, the probability of relevance; BM25, its best-known result, is a standard first stage, and the neural re-rankers of the later units re-order its top results. Evaluation turns "better" into a measured difference across queries. The ranking models among them match words: under the vector space model or BM25, a document about *automobiles* scores zero for a query about *cars*. Topic models were the classical answer, relating documents through words that co-occur. The later units take up the same mismatch with learned vectors, because language models need text represented so that meaning can be matched, a way to search those representations quickly, a way to rank a short list precisely, and a way to hand what was found to the model and check what the model did with it.

Worked examples throughout are computed in full by scripts kept with the site's source (`tools/experiments/`), many of them using this site's own search engine as the test bed, described in [[how-this-search-works|How This Search Works]].

## The classical core: indexing, ranking and evaluation

Every later unit builds on these ten: the inverted index and the algorithms that answer queries from it, BM25 and the vector space model as first stages and baselines, and the measures by which each later method is judged.

- [[information-retrieval-foundations|Foundations of Information Retrieval]]: establishes what a retrieval system estimates and how a search engine is assembled, from the vocabulary of needs and relevance to an engine at web scale.
- [[text-processing-and-indexing|Text Processing and Indexing]]: builds the inverted index from raw bytes and records what each step loses, many of the steps measured on the 10,788 stories of the NLTK subset of Reuters-21578.
- [[boolean-retrieval|Boolean Retrieval]]: answers exact-match queries by combining sorted postings lists, and shows the model's limit, that a query retrieves too many documents or too few.
- [[vector-space-model|The Vector Space Model]]: replaces the yes-or-no match with a graded score from weighted term vectors, and shows the model's limit where its assumption that terms are unrelated fails.
- [[retrieval-evaluation|Retrieval Evaluation]]: shows how to decide, fairly and repeatably, that one system is better than another, from test collections to significance tests over topics.
- [[probabilistic-retrieval|Probabilistic Retrieval]]: derives ranking from the probability of relevance, through the Binary Independence Model to BM25, with four of the models (Boolean, TF-IDF, the BIM and BM25) compared on all 225 Cranfield queries.
- [[text-classification|Text Classification]]: shows how a program learns from labeled examples to assign documents to predefined classes, and how it is measured on documents it has not seen.
- [[text-clustering|Text Clustering]]: groups documents with no categories given and tests whether the groups mean anything, starting from the cluster hypothesis checked against Cranfield's judgments.
- [[web-crawling|Web Crawling]]: shows how a collection is gathered from servers that owe the crawler nothing, and the link analysis, PageRank and HITS, that a crawl makes possible.
- [[topic-modeling|Topic Modeling]]: represents documents by latent themes instead of words, so that a document can be related to text it shares no term with.

## Retrieval with learned representations

The route from sparse term vectors to learned ones, and from a single ranked list to a pipeline whose last reader is a language model.

- [[text-embeddings-and-dense-retrieval|Text Embeddings and Dense Retrieval]]: establishes how text becomes a vector such that near vectors mean related text, and where one vector per passage fails.
- [[vector-search|Vector Search]]: finds the nearest vectors among millions without comparing against all of them, with the accuracy given up stated as a number on one public vector set.
- [[neural-ranking-and-hybrid-retrieval|Neural Ranking and Hybrid Retrieval]]: ranks a short list with a model that reads the query and passage together, and combines lexical and learned retrieval into one list.
- [[retrieval-augmented-generation|Retrieval-Augmented Generation]]: asks of a language model the questions retrieval asked of a person reading a ranked list: whether it can use the passages it is given, whether its answer says what they say, and what reading them costs.

## Engines and ranking in depth

Two subjects that the classical core surveys in a few pages, each taken to full depth: how an engine answers fast in little memory, and how a ranking function is learned.

- [[efficient-query-processing|Efficient Query Processing]]: proves that MaxScore, WAND and Block-Max WAND return exactly the top results of scoring every posting, and stores, updates and caches the index in less memory and time.
- [[learning-to-rank-methods|Learning to Rank Methods]]: derives in full each method that [[learning-to-rank|Learning to Rank]] surveys, from RankNet to LambdaMART and learning from clicks.

## Knowledge and memory

Stores with more structure than a heap of passages, and stores the model keeps itself.

- [[knowledge-stores-and-memory|Knowledge Stores and Memory for Language Models]]: treats the stores a language model can draw on besides passages of text, from knowledge graphs to its own weights, and, as reading notes, the memory agents write for themselves.

## Queries and conversations

The query itself as the object of study, for a person at a search box and for a language model searching mid-conversation.

- [[queries-and-conversations|Queries and Conversations]]: studies the query before ranking begins: predicting how well it will be answered, deciding whether to retrieve at all, and rewriting a follow-up into a question that stands alone. Articles on clarifying questions, query intent and query autocompletion are planned.

## Long context

The context window as a store of its own: when it replaces retrieval, how much of it a model uses, and how to keep it small.

- [[long-context-and-context-management|Long Context and Context Management]]: treats the context window as a store with a capacity, a cost per use and attention as its own retrieval mechanism, and compares it with retrieval per query.

## Ranking by an estimate, for every kind of reader

From query 185 to a model's context window, a retrieval system never observes what its reader needs. It ranks by an estimate of usefulness built from imperfect evidence: terms and their counts, links, learned vectors, clicks. It is judged by how well that ranking serves the reader, whether the reader is an assessor marking abstracts relevant or a language model whose answer must say what its passages say. This site's own engine is one instance, fusing BM25F with a dense ranking. The transformer behind the later units' encoders and readers is built in [[language-models-from-scratch|Language Models from Scratch]].

## References

- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*. Addison-Wesley.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*. Cambridge University Press.
