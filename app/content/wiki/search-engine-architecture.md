---
title: The Architecture of a Search Engine
summary: The indexing process and the query process, a four-document collection carried through every stage, and why the contents of the index decide which ranking models are possible.
tags: information retrieval, foundations, search engines, indexing
topic: information-retrieval-foundations
---

A search engine answers most queries in well under a second, over a collection far too large to scan in that time. It can do this only because nearly all of the work happens before the query arrives. The documents are gathered, analyzed, and organized into an index in advance, and the query is answered by consulting the index, not the documents. That division of labor, between what is done ahead of time and what must be done at query time, determines the architecture of every search engine, from a desktop file search to a web engine.

This article describes the standard architecture, carries a small collection through every stage of it, and then examines the dependencies between stages. The later topics of the course each take one stage and treat it in depth. Here the aim is to see the whole system and how its parts constrain one another.

## Two processes

Croft, Metzler, and Strohman (2010, ch. 2) describe a search engine as two processes that share an index.

The **indexing process** runs offline, ahead of any query:

1. **Text acquisition** gathers the documents: crawling the web, reading a file system, or receiving a feed from a database or content system.
2. **Text transformation** converts each document into index terms. It extracts text from formats such as HTML and PDF, splits the text into tokens, and normalizes them.
3. **Index creation** builds the data structures that map terms to documents, records the statistics that ranking will need, and stores everything in a form that can be searched quickly.

The **query process** runs online, once for each query:

1. **User interaction** accepts the query, transforms it into terms using the same analysis applied to the documents, and later presents the results.
2. **Ranking** uses the index to find candidate documents and orders them by an estimate of relevance.
3. **Evaluation** logs queries and interactions and, mostly offline, measures effectiveness and efficiency from those logs, so that the system can be monitored and improved.

The same structure is often drawn as a single pipeline:

```text
crawl → parse and analyze → index → parse and expand query → retrieve and rank → present results
```

The first three stages form the document's path into the system. The last three form the query's path.

### Why the work is split this way

The split exists because the two processes face different constraints. Indexing can be slow, because it runs in the background, ahead of any query, and can be spread across many machines. Query processing must be fast, because a person is waiting. Anything that does not depend on the query should therefore be computed at indexing time: tokenizing documents, counting terms, computing document lengths and collection statistics, and, on the web, computing link-based authority scores. The query process is left with only the work that genuinely depends on the query.

The split is less clean in practice. A news search engine must make new articles searchable within minutes, so indexing becomes a continuous process that merges small fresh indexes into a large main one. Caches store the results of frequent queries, which in effect precomputes part of the query process. The [[search-at-scale|article on search at scale]] covers these mechanisms. The conceptual division still holds: work that can be moved before the query arrives should be.

## A small collection, end to end

The stages are easiest to understand on a collection small enough to follow by hand. Consider four documents:

| ID | Text |
|---|---|
| d1 | Arctic sea ice is declining as the climate warms. |
| d2 | A warming climate threatens Arctic seabirds and their food. |
| d3 | Climate models predict warmer winters in Europe. |
| d4 | Seabirds of the Arctic: a field guide. |

### Acquisition and parsing

In a real system, acquisition is a substantial problem in itself. A crawler must find documents, decide which to fetch and how often to revisit them, and avoid overloading the servers it visits; this is the subject of [[web-crawling|web crawling]]. Parsing must then extract clean text from each format. It has to strip HTML markup and scripts and separate a page's main content from its navigation menus. With PDF files, it must reconstruct reading order: a naive extractor reading a two-column scientific paper line by line across the page interleaves sentences from both columns and produces text that matches nothing. Character encodings must be identified correctly, or non-English text is corrupted before it reaches the index. Here the documents are already plain sentences, so parsing is trivial.

### Text analysis

Text analysis turns each document into a list of index terms. This example uses three common steps, each covered properly in [[text-processing-and-indexing|text processing and indexing]]:

- **Tokenization**: lowercase the text and split it into words, discarding punctuation.
- **Stop-word removal**: drop very frequent function words, here *a, and, as, in, is, of, the, their*.
- **Stemming**: reduce each word to a stem with the Porter stemmer (Porter, 1980), so that inflected forms of a word match one another.

The result, computed with the Porter algorithm as originally published:

| ID | Index terms |
|---|---|
| d1 | arctic, sea, ic, declin, climat, warm |
| d2 | warm, climat, threaten, arctic, seabird, food |
| d3 | climat, model, predict, warmer, winter, europ |
| d4 | seabird, arctic, field, guid |

Several features of this output are worth noting, because they recur in every real system. Stems are not words: *climate* becomes `climat`, and *ice* becomes `ic`. That does no harm, because the same rules are applied to queries and the stem only needs to be consistent, not readable. *Warms* and *warming* both become `warm`, which is the purpose of stemming. But *warmer* stays `warmer`, because the Porter rules do not remove *-er* from so short a stem, so d3 will not match a query about warming. Stemming trades errors in both directions. It fails to join some related words, as here, and it joins some unrelated ones: the Porter stemmer reduces both *university* and *universe* to `univers`.

### Index construction

The **inverted index** maps each term to its **postings list**: the documents that contain the term, here with the number of occurrences of the term in each (its **term frequency**, $tf$). The number of documents in a term's postings list is its **document frequency**, $df$.

| Term | $df$ | Postings (document: $tf$) |
|---|---|---|
| arctic | 3 | d1: 1, d2: 1, d4: 1 |
| climat | 3 | d1: 1, d2: 1, d3: 1 |
| seabird | 2 | d2: 1, d4: 1 |
| warm | 2 | d1: 1, d2: 1 |
| declin, europ, field, food, guid, ic, model, predict, sea, threaten, warmer, winter | 1 each | one document each |

The index is "inverted" because it reverses the natural organization of the collection. A document lists its words; the index lists, for each word, its documents. That reversal lets a query touch only the postings of its own terms rather than every document. For a query of three terms over a web-scale collection, that is the difference between reading three lists and reading billions of documents.

### Query processing

Suppose the query is `arctic climate warming`. The query goes through the same analysis as the documents and becomes `arctic`, `climat`, `warm`. This consistency is essential. If documents were stemmed and queries were not, `warming` would match nothing, because the index contains only `warm`. Every normalization that changes the form of index terms, such as case folding or stemming, must be mirrored at query time.

Query processing in real systems does more than this. It may correct spelling, recognize phrases and named entities, expand the query with synonyms, or rewrite it entirely. The [[how-web-search-answers-a-query|article on web search]] describes these steps.

### Retrieval and ranking

The simplest retrieval model is Boolean. The query `arctic AND climat AND warm` intersects the three postings lists:

$$\{d1, d2, d4\} \cap \{d1, d2, d3\} \cap \{d1, d2\} = \{d1, d2\}.$$

The result is a set, with no order and no partial credit: d3, which is about a warming climate, and d4, which is about the Arctic, are both excluded. [[postings-intersection|Intersecting postings lists]] covers how such intersections are computed efficiently.

A ranked model scores every document that contains at least one query term. A simple score sums, over the query terms in a document, the term frequency times a weight for the term's rarity:

$$\text{score}(q, d) = \sum_{t \in q \cap d} tf_{t,d} \cdot \log_{10} \frac{N}{df_t},$$

where $N = 4$ is the number of documents. The logarithmic factor is the **inverse document frequency** (IDF). A term found in every document gets weight $\log_{10} 1 = 0$, because its presence tells the system nothing. For this collection:

| Term | $df$ | IDF $= \log_{10}(4/df)$ |
|---|---|---|
| arctic | 3 | 0.125 |
| climat | 3 | 0.125 |
| warm | 2 | 0.301 |

Each term appears at most once per document, so each score is the sum of the IDF weights of the query terms the document contains:

| Document | Query terms present | Score |
|---|---|---|
| d1 | arctic, climat, warm | 0.125 + 0.125 + 0.301 = 0.551 |
| d2 | arctic, climat, warm | 0.551 |
| d3 | climat | 0.125 |
| d4 | arctic | 0.125 |

The ranking is d1 and d2 tied, then d3 and d4 tied. Even this tiny example shows the main problems of ranking. *Warm* counts more than *arctic* because it is rarer in this collection, not because it is more important to the searcher. The ties need breaking: a real system might prefer shorter documents, fresher ones, or more authoritative ones. And d3 is penalized for a stemming decision, not for its content. The [[vector-space-model|vector space model]] develops this kind of scoring properly, with length normalization and alternative weightings, and [[okapi-bm25|BM25]] refines it further.

### Presentation

The final stage turns the ranking into something a person can use. Each result is shown with a title, a link, and a **snippet**. The best snippets are **query-dependent**: rather than showing the first lines of the document, the system selects passages that contain the query terms. For a query such as `symptoms of influenza`, a snippet listing the symptoms lets the searcher judge the result, or even satisfy the need, without opening the page. Generating snippets requires access to the document text at query time, so search engines keep the text of each document, as a cached copy or in a separate document store, alongside the index.

## How the stages constrain one another

The pipeline diagram suggests independent stages, each passing its output to the next. In practice each stage limits what the stages after it can do, and the most important limits are set at indexing time.

**A ranking function can use only the document information that indexing stored.** The scoring above needed term frequencies and document frequencies; an index that recorded only which documents contain each term could support Boolean retrieval but not this ranking. The requirements grow with the model:

| Capability | What the index must store |
|---|---|
| [[boolean-retrieval|Boolean retrieval]] | Document IDs in each postings list |
| [[vector-space-model|Vector space ranking]] | Term frequencies, document frequencies, document lengths or vector norms |
| [[okapi-bm25|BM25]] | Term frequencies, document frequencies, each document's length, the average document length |
| Phrase and proximity queries | The position of each occurrence of each term |
| Field weighting (title versus body) | Postings separated by field, or field information in each posting |

None of these can be added at query time. If term positions are not stored, then for the phrase query `"new york university"` a document containing the phrase cannot be distinguished from one that mentions *new* in one paragraph and *York University* in another, short of re-reading every candidate document. Adding the capability means rebuilding the index. A positional index is typically two to four times larger than one that records only document IDs and frequencies (Manning, Raghavan, and Schütze, 2008, §2.4), so the decision trades storage and speed for query capability, and it has to be made before the system is in use.

**Ranking cannot repair analysis errors.** If the stemmer conflates *university* and *universe* and the index stores only stems, no ranking function can tell them apart, because the index no longer contains the distinction. If it fails to conflate *warmer* and *warm*, no ranking function can recover the match; only a change outside ranking, such as query expansion, can add it back. Choosing stop words has the same character: removing *the* and *who* saves space but makes the band *The Who* unsearchable. These decisions sit at the start of the pipeline and are easy to overlook, but they bound the effectiveness of everything after them.

**The query must be analyzed like the documents.** Any unintended difference between document and query analysis, such as a different tokenizer, a different stemmer version, or a stop-word list applied to one but not the other, produces silent mismatches. Well-designed systems define one analysis component and use it on both paths, a principle the [[designing-a-modular-search-engine|article on modular design]] builds into the structure of the code.

**Presentation feeds back into ranking.** What people click, skip, and reformulate is logged, and those logs become training data for ranking and query suggestion. [[relevance-feedback|Relevance feedback]] makes the loop explicit by asking the searcher to mark relevant results and re-running the query. The pipeline is therefore closer to a cycle: the output of the last stage changes the behavior of the earlier ones over time.

The consequence is that improving a search engine rarely means improving one stage in isolation. An excellent ranking function over an index that lost the relevant distinctions will still rank poorly. A carefully written query will fail if analysis and indexing cannot represent what it asks for.

## What the diagram leaves out

The architecture described here is an abstraction, and real systems add a great deal to it. A web search engine distributes its index across thousands of machines and replicates it for capacity, so that a single query is answered by many servers working in parallel. It ranks in several stages, applying a cheap function to many candidates and expensive models to only the best few hundred. It detects spam and near-duplicate pages, personalizes results, and updates its index continuously. Enterprise and domain-specific systems add access control, structured fields, and specialized vocabularies. The [[how-web-search-answers-a-query|web search]] and [[search-at-scale|scale]] articles describe these additions, and [[search-applications|search applications]] describes how the architecture is adapted to different settings.

The same underlying structure persists through all of them. Documents become terms, terms become an index, a query becomes terms analyzed the same way, and a ranking function uses the index to order candidates. The rest of the course examines each of those steps.

## References

- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, chapter 2. Addison-Wesley.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapters 1–2 and 6. Cambridge University Press.
- Porter, M. F. (1980). An algorithm for suffix stripping. *Program*, 14(3), 130–137.
