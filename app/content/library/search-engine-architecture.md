---
title: The Architecture of a Search Engine
summary: How a search engine divides its work between an indexing process that runs before any query and a query process that runs for each one, after Croft, Metzler and Strohman. Four Arctic sentences carried by hand through acquisition, analysis, the inverted index, Boolean retrieval, a TF-IDF score and snippets, then through this site's own engine with BM25F and an interactive trace. Why each term's BM25 contribution can be computed in advance, what cannot be, and how every stage bounds the stages after it: positions, stemming, stop words and logs. Index sizes at three dates, and four worked problems.
tags: information retrieval, foundations, search engines, indexing
parent: information-retrieval-foundations
---

Croft, Metzler, and Strohman (2010, §2.2) describe a search engine as two processes sharing an index: indexing (acquisition, text transformation, index creation) before any query, and query processing (user interaction, ranking, evaluation) for each. Work independent of the query is done in advance, in BM25 down to each term's contribution to a document's score, so this site's instant results rank free-text queries exactly as its server's BM25F ranking does. On four Arctic sentences, `arctic climate warming` gives the Boolean set {d1, d2}; TF-IDF scores both 0.551 and this site's BM25F ($k_1 = 1.2$, $b = 0.5$) 0.6182, in the same order. Ranking can use only what indexing stored and cannot recover a match the stemmer lost (*warmer* against *warm*). Limits: the documents are constructed; web and distributed engines are treated elsewhere.

Four one-sentence documents stand in for the Arctic literature a thesis student is searching. Two are about a warming climate in the Arctic, one about warmer European winters, one is a field guide to Arctic seabirds, and the query is `arctic climate warming`. A person reading the four sees at once which two fit best. A search engine has to reach a similar answer from the words alone, in a fraction of a second, over a collection it could never read in that time. [[what-is-information-retrieval|What Information Retrieval Is]] puts a single scan of an illustrative petabyte at about 11.6 days. So nearly all of an engine's work on its documents is done before anyone types a query, and the four sentences show what that work produces.

The **architecture of a search engine** is the division of that work into components, with the structures that carry results from one to the next. Croft, Metzler, and Strohman (2010, §2.1) note that there is "no universal agreement" on the definition, and describe a software architecture as generally consisting of components, the interfaces they provide and the relationships between them. An indexing process turns documents into an **index** before any query arrives; a query process answers each query from the index. The division decides more than speed. A decision made at indexing time, such as how to stem *warmer*, limits what every later query can match.

This page assumes the vocabulary of [[what-is-information-retrieval|What Information Retrieval Is]] (information need, query, document, collection, index). It is the home of the two-process architecture, of the four Arctic sentences as a worked trace through every stage, and of the ways the stages limit one another. Each stage has its own page, linked where it appears. The page follows Croft, Metzler, and Strohman (2010, §§2.1–2.3) and Manning, Raghavan, and Schütze (2008, chs. 1–2, §4.5, §6.2, §7.2.4 and §8.7), with this site's own search code as a second, working instance.

## Two processes that share an index

Croft, Metzler, and Strohman (2010, §2.2) divide a search engine's components between two processes that share an index. The indexing process builds the structures that make searching possible; the query process uses those structures and a person's query to produce a ranked list of documents.

The **indexing process** runs ahead of any query:

1. **Text acquisition** gathers the documents: crawling the web, scanning a file system, or monitoring a feed such as a stream of news stories. It also builds a **document data store** holding each document's text and metadata (§2.3.1).
2. **Text transformation** converts each document into **index terms**, the parts of a document that are stored in the index and used in searching. It extracts text from formats such as HTML and PDF, splits the text into tokens, and normalizes them.
3. **Index creation** gathers the statistics that ranking will need, computes term weights, and inverts the stream of terms per document into lists of documents per term (§2.3.3).

The **query process** runs once for each query:

1. **User interaction** accepts the query, transforms it into index terms with the same analysis that was applied to the documents, and later builds the results display, snippets included.
2. **Ranking** uses the index to find candidate documents and orders them by scores from a retrieval model.
3. **Evaluation** logs queries and interactions and, mostly offline, measures effectiveness and efficiency from those logs and from relevance judgments, so that the ranking can be tuned (§2.3.6).

Croft and colleagues name the two goals this design serves: effectiveness, retrieving the most relevant documents possible, and efficiency, processing queries as quickly as possible (§2.1). They call the general design, whose components have been used for decades, a useful compromise between those competing goals. In their words, "the efficiency of ranking depends on the indexes, and the effectiveness depends on the retrieval model" (§2.2).

The same structure is often drawn as a single pipeline:

```text
crawl → parse and analyze → index → parse and expand query → retrieve and rank → present results
```

The first three stages form the document's path into the system, and the last three the query's path. The two paths meet in the index, and they share one piece of code before it: the analysis that turns text into index terms.

{{figure: two-processes.svg | The two processes of a search engine, after Croft, Metzler and Strohman (2010, §2.2). The indexing process (top) turns documents into an index before any query arrives; the query process (bottom) answers each query from that index. The colored dashed line marks the one piece of code both processes share, text analysis, which must treat a query exactly as it treated the documents; the gray dashed arrow carries logs to evaluation. The gray labels name the code of this site's own search engine that does each job. The document data store, which also serves snippets, is not drawn.}}

The search box at the top of this site is a complete, small instance of the two processes:

- When the site starts, `app/wiki.py` reads the article files (acquisition).
- `app/search.py` strips their Markdown and analyzes the text (transformation).
- The `SearchIndex` class builds an inverted index with term positions, stored separately for the title, summary, headings and body of each article (index creation).
- A query is parsed by `app/query.py`, analyzed by the same function used on the articles, scored with BM25F, and returned with highlighted snippets. For free-text queries the full results page then fuses that ranking with a dense ranking, whose passage vectors are also computed before any query ([[how-this-search-works|How This Search Works]]).

Its evaluation runs offline. A file of about sixty known-item queries, each paired with the article it should find, scores the ranking whenever its parameters are tuned (`tools/search/evaluate.py`). The build fails if any article is not the top result for its own title. Because nothing in this engine is hidden, it can be traced stage by stage, and the section on this site's search engine traces it on the four Arctic sentences. [[how-this-search-works|How This Search Works]] describes the engine in full on its real index, from fields and positional postings to spelling correction and the tests that keep the instant results in step with the server.

## Why the work is divided before and after the query

The indexing process and the query process face different constraints, and the division follows from them. Indexing can be slow: it runs in the background, ahead of any query, and can be spread across many machines. Query processing must be fast, because a person is waiting. Croft, Metzler, and Strohman (2010, §2.3.3) state the consequence for term weights: some weights need information about the query, but "by doing as much calculation as possible during the indexing process, the efficiency of the query process will be improved". Anything that does not depend on the query belongs on the indexing side:

- tokenizing documents and counting terms;
- computing document lengths and collection statistics such as document frequencies;
- on the web, computing link-based authority scores, which Croft and colleagues place in text transformation (§2.3.2).

The query process is left with the work that depends on the query. On the four Arctic sentences that is little: analyze three words, look up three lists, add a few numbers.

The division is less clean in practice, in both directions. A news search engine must make new articles searchable within minutes, so indexing cannot wait for a full rebuild. Manning, Raghavan, and Schütze (2008, §4.5) describe one remedy: a large main index and a small auxiliary index in memory for new documents, searched together and merged from time to time. [[index-construction|Index Construction]] covers it. In the other direction, a cache that stores the results of frequent queries in effect moves part of the query process before the query. [[caching-in-search-engines|Caching in Search Engines]] derives how often such a cache answers when query popularity follows a Zipf law. The division still holds as a rule of design: work that can be moved before the query arrives usually is, because the query is the one moment when time is short.

The two-process diagram names the stages without showing what each produces. Data small enough to follow by hand shows that.

## Four Arctic sentences, end to end by hand

Four short documents, a miniature of the literature on the Arctic and a warming climate, are enough to show what every stage produces:

| ID | Text |
|---|---|
| d1 | Arctic sea ice is declining as the climate warms. |
| d2 | A warming climate threatens Arctic seabirds and their food. |
| d3 | Climate models predict warmer winters in Europe. |
| d4 | Seabirds of the Arctic: a field guide. |

The query followed through every stage is `arctic climate warming`.

### Acquisition and parsing

In a real system, acquisition is a substantial problem in itself. A crawler must find documents, decide which to fetch and how often to revisit them, and avoid overloading the servers it visits; [[web-crawling|Web Crawling]] treats these problems.

Parsing must then extract clean text from each format, and each format has its own trap:

- With HTML, the parser has to strip markup and scripts and separate a page's main content from its navigation menus.
- With PDF files, it must reconstruct reading order. A naive extractor reading a two-column scientific paper line by line across the page interleaves sentences from both columns and produces text that matches nothing.
- Character encodings must be identified correctly, or non-English text is corrupted before it reaches the index. Croft, Metzler, and Strohman (2010, §2.3.1) note that any application handling several languages must convert documents into one consistent encoding first.

Here the documents are already plain sentences, so parsing has nothing to do.

### Text analysis

Text analysis turns each document into a list of index terms. The example uses three common steps, each treated in full in [[text-processing-and-indexing|Text Processing and Indexing]]:

- **[[tokenization|Tokenization]]**: lowercase the text and split it into words, discarding punctuation.
- **[[stop-words|Stop-word removal]]**: drop very frequent function words, here *a, and, as, in, is, of, the, their*.
- **[[stemming-and-lemmatization|Stemming]]**: reduce each word to a stem with the Porter stemmer (Porter, 1980), so that inflected forms of a word match one another.

The result, computed with the Porter algorithm as originally published:

| ID | Index terms |
|---|---|
| d1 | arctic, sea, ic, declin, climat, warm |
| d2 | warm, climat, threaten, arctic, seabird, food |
| d3 | climat, model, predict, warmer, winter, europ |
| d4 | seabird, arctic, field, guid |

Three features of this output recur in every system that stems.

- **Stems are not words.** *Climate* becomes `climat`, and *ice* becomes `ic`. That does no harm, because the same rules are applied to queries. A stem needs to be consistent, not readable.
- **Variants join.** *Warms* and *warming* both become `warm`, which is the purpose of stemming.
- **Some variants do not.** *Warmer* stays `warmer`, because the Porter rules remove *-er* only when what remains has at least two vowel-consonant sequences, and *warm* has one.

**Example (a match the stemmer loses).** d3 is about winters getting warmer, and it does not match the query word *warming*. *Warming* becomes `warm` and *warmer* stays `warmer`, so the two never meet in the index. Stemming errs in both directions. It fails to join some related words, as here, and it joins some unrelated ones: the Porter stemmer reduces both *university* and *universe* to `univers`. Croft, Metzler, and Strohman (2010, §2.3.2) report that stemming generally produces small improvements in ranking effectiveness. Aggressive stemming causes errors of the second kind: it can retrieve documents about varieties of fish for the query *fishing*.

The analysis was settled before the query existed. Whatever it did to d3 is now part of the index.

### Index construction

The **[[inverted-index|inverted index]]** maps each term to its **postings list**: the documents that contain the term. Here each posting also records the number of occurrences of the term in the document, its **term frequency** $tf$. The number of documents in a term's postings list is its **document frequency** $df$.

| Term | $df$ | Postings (document: $tf$) |
|---|---|---|
| arctic | 3 | d1: 1, d2: 1, d4: 1 |
| climat | 3 | d1: 1, d2: 1, d3: 1 |
| seabird | 2 | d2: 1, d4: 1 |
| warm | 2 | d1: 1, d2: 1 |
| declin, europ, field, food, guid, ic, model, predict, sea, threaten, warmer, winter | 1 each | one document each |

The index is "inverted" because it reverses the organization of a document file, which lists for every document the terms it contains (Croft, Metzler, and Strohman, 2010, §2.2). The index lists, for each term, its documents. That reversal lets a query touch only the postings of its own terms. For a query of three terms over a web-scale collection, the difference is between reading three lists and reading billions of documents.

### Query analysis

The query `arctic climate warming` goes through the same analysis as the documents and becomes `arctic`, `climat`, `warm`. This consistency is essential. If documents were stemmed and queries were not, `warming` would match nothing, because the index contains only `warm`. Every normalization that changes the form of index terms, such as case folding or stemming, must be mirrored at query time. Croft, Metzler, and Strohman (2010, §2.3.2) make the same point for tokenizing, which must treat document and query text "in the same manner so that they can be easily compared".

Query processing in real systems does more than this. It may correct spelling, recognize phrases and named entities, expand the query with related words, or rewrite it entirely. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] follows these steps through a web engine.

### Boolean retrieval

The simplest retrieval model is Boolean: return exactly the documents that contain every query term.

**Example (the Boolean result).** Only d1 and d2 satisfy `arctic AND climat AND warm`. Intersecting the three postings lists of the index gives

$$\{d1, d2, d4\} \cap \{d1, d2, d3\} \cap \{d1, d2\} = \{d1, d2\}.$$

The result is a set, with no order and no partial credit. d3, which is about a warming climate, and d4, which is about the Arctic, are both excluded. [[postings-intersection|Intersecting Postings Lists]] covers how such intersections are computed efficiently.

### Ranked retrieval with a TF-IDF score

The Boolean set leaves two problems: it cannot say which of d1 and d2 is better, and it gives d3 and d4 nothing for matching part of the query. A ranked model scores every document that contains at least one query term. Each query term a document contains adds points, and rarer terms add more, because a term found in many documents says little about any one of them. The simplest score of that kind sums, over the query terms in a document, the term frequency times a weight for the term's rarity:

$$\text{score}(q, d) = \sum_{t \in q \cap d} tf_{t,d} \cdot \log_{10} \frac{N}{df_t},$$

where $N = 4$ is the number of documents, $tf_{t,d}$ is the term frequency of term $t$ in document $d$, and $df_t$ is its document frequency. The logarithmic factor is the **inverse document frequency** (IDF), in the form $\log N/df_t$ that Manning, Raghavan, and Schütze (2008, §6.2.1) and Croft, Metzler, and Strohman (2010, §2.3.3) give. A term found in every document gets weight $\log_{10} 1 = 0$, because its presence tells the system nothing. For this collection, rounded to three decimal places:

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

The ranking is d1 and d2 tied, then d3 and d4 tied. Even this tiny example shows the main problems of ranking:

- *Warm* counts more than *arctic* because it is rarer in this collection, not because it is more important to the searcher.
- The ties need breaking. A real system might prefer shorter documents, fresher ones, or more authoritative ones.
- d3 is penalized for a stemming decision, not for its content.

Every number in these tables could have been stored before the query arrived: the document frequencies, the IDF weights, even the product for each term and document. Only the choice of which three terms to add up waited for the query.

This score is the simplest form of [[tf-idf|TF-IDF Weighting]]. [[vector-space-model|The Vector Space Model]] develops it with length normalization and alternative weightings, and [[okapi-bm25|Okapi BM25]] refines it further.

### Presentation and the document store

The final stage turns the ranking into something a person can use. Each result is shown with a title, a link and a **snippet**. The best snippets are **query-dependent**: rather than showing the first lines of the document, the system selects passages that contain the query terms. For a query such as `symptoms of influenza`, a snippet listing the symptoms lets the searcher judge the result, or even satisfy the need, without opening the page.

Unlike a score, which the engine assembles from numbers stored per term, a query-dependent snippet cannot be prepared in advance. Nobody knows which passage to show until the query names its terms, and the passage has to be cut from the document's text. Manning, Raghavan, and Schütze (2008, §8.7) state the difficulty: such a summary "cannot be precomputed", and an engine that kept only a positional index cannot easily reconstruct the text around a match. The remedy is to keep the text. Croft, Metzler, and Strohman (2010, §2.3.1) give this as a reason for the document data store: generating summaries "would take far too long" if the engine had to fetch the original documents and process them again. Manning and colleagues (§7.2.4) draw a complete search system the same way, with a copy of each parsed document kept in a cache beside the indexes. An engine that cannot know in advance which passage a query will want keeps all of them.

## The same collection in this site's search engine

The hand-worked TF-IDF calculation on the four Arctic sentences (d1 to d4) used a formula chosen to be easy to compute. This site's own search code (`app/search.py`) shows where a working engine differs from it, and on the query `arctic climate warming` its scores differ while its order is the same. Each of the four Arctic sentences is placed in the body field of an otherwise empty article. The numbers come from `tools/experiments/foundations/site_engine_trace.py`, which builds the index with the site's own classes. Scores are rounded to four decimal places.

### Analysis in this site's engine

This site's engine folds accents and case and splits the text into runs of letters and digits. It then drops the words on a 33-word stop list and stems the rest with the Porter algorithm. Its stop list is longer than the eight words of the hand calculation. For these sentences it removes the same words, so the index terms are identical to those of the hand-worked text analysis:

| ID | Tokens (stop words in brackets) | Length |
|---|---|---|
| d1 | arctic sea ice [is] declining [as] [the] climate warms | 9 |
| d2 | [a] warming climate threatens arctic seabirds [and] [their] food | 9 |
| d3 | climate models predict warmer winters [in] europe | 7 |
| d4 | seabirds [of] [the] arctic [a] field guide | 7 |

One detail is easy to miss. The engine removes stop words from the index terms but still counts their positions, and it keeps the positions of the stop words themselves in a separate table. A document's length is therefore its number of tokens including stop words, and the term *climat* sits at position 7 of d1, not position 4. Counting positions this way keeps phrase queries correct when a phrase contains a stop word, as [[phrase-queries|Phrase and Proximity Queries]] explains. The average length of the four documents is $(9 + 9 + 7 + 7)/4 = 8$.

### The positional index for the query's terms

The site's index stores, for each term, each document that contains it and the positions where it occurs, per field. For the query's three terms, with every occurrence in the body field:

| Term | $df$ | Postings (document: positions) |
|---|---|---|
| arctic | 3 | d1: [0], d2: [4], d4: [3] |
| climat | 3 | d1: [7], d2: [2], d3: [0] |
| warm | 2 | d1: [8], d2: [1] |

The term frequencies of the hand-built index are the lengths of these position lists. The whole vocabulary is 16 terms, the same 16 as in the hand calculation.

### Parsing the query

In this site's engine, the query `arctic climate warming` goes first to the query parser. The parser recognizes the site's query language: quoted phrases, `+` and `-` signs, field prefixes such as `title:`, and the Boolean operators AND, OR and NOT. This query has none of them, so the parser returns a *free-text* query, in which any document containing at least one term is a candidate. Analysis then turns the three words into the index terms `arctic`, `climat` and `warm`, by the same function that analyzed the documents. Had the query been typed as `arctic AND climate AND warming`, the parser would have built a Boolean tree instead, and only d1 and d2, the intersection of the hand calculation, would have matched.

### Scoring with BM25F

This site's engine ranks with [[bm25f|BM25F]], a variant of [[okapi-bm25|BM25]] for documents with several fields. With only a body field it reduces to BM25 with $k_1 = 1.2$ and $b = 0.5$.

BM25 keeps the TF-IDF rule that each matching term adds points and rarer terms add more. It adds two corrections. A match in a short document counts a little more than one in a long document, and repeated occurrences of a term add less and less. Each term contributes

$$\text{IDF}(t) \cdot \frac{tf'}{k_1 + tf'}, \qquad tf' = \frac{tf}{1 - b + b \cdot L_d / \bar L},$$

where $L_d$ is the document's length, $\bar L$ the average length, $k_1$ sets how quickly repeated occurrences stop adding, and $b$ sets how strongly length is normalized. The formula is stated here, not derived. [[okapi-bm25|Okapi BM25]] derives the saturating factor and the length normalization from a probabilistic model of term frequencies, and [[bm25f|BM25F]] derives the form for several fields. Three differences from the hand-worked TF-IDF score are visible in the formula, and the trace shows each of them.

**A different IDF.** The engine uses $\text{IDF}(t) = \ln\left(1 + \frac{N - df_t + 0.5}{df_t + 0.5}\right)$, the form used by Lucene. It never reaches zero, so even a term found in every document counts a little. The reason takes one line: $df_t \le N$ makes the fraction at least $0.5/(N + 0.5)$, which is positive, so the logarithm's argument exceeds 1 and the logarithm is positive. For *arctic* and *climat*, $\ln(1 + 1.5/3.5) = 0.3567$; for *warm*, $\ln(1 + 2.5/2.5) = \ln 2 = 0.6931$. The rarer term still counts about twice as much.

**Length normalization.** The divisor $1 - b + b L_d/\bar L$ is $1.0625$ for d1 and d2, which are longer than average, and $0.9375$ for d3 and d4, which are shorter. A single occurrence in a short document is worth slightly more than one in a long document.

**Saturation.** $tf'/(k_1 + tf')$ grows with term frequency but can never exceed 1, so the tenth occurrence of a word adds far less than the first.

| Document | Divisor | $tf'$ | $tf'/(k_1 + tf')$ | Term contributions | Score |
|---|---|---|---|---|---|
| d1 | 1.0625 | 0.9412 | 0.4396 | arctic 0.1568, climat 0.1568, warm 0.3047 | 0.6182 |
| d2 | 1.0625 | 0.9412 | 0.4396 | arctic 0.1568, climat 0.1568, warm 0.3047 | 0.6182 |
| d3 | 0.9375 | 1.0667 | 0.4706 | climat 0.1678 | 0.1678 |
| d4 | 0.9375 | 1.0667 | 0.4706 | arctic 0.1678 | 0.1678 |

Each figure is rounded separately. The three printed contributions of d1 add to 0.6183, while the score, 0.61824 before rounding, prints as 0.6182.

The ranking agrees with the hand computation: d1 and d2 tied above d3 and d4 tied. (The engine breaks exact ties alphabetically by title; these documents have no titles, so they keep their original order.) On this query the refinements change the scores but not the order.

**Example (a query on which the two scores disagree).** For the one-word query `arctic`, TF-IDF gives d1, d2 and d4 the same score of 0.125, and BM25F puts d4 first, with 0.1678 against 0.1568 for d1 and d2. All three contain *arctic* once, but d4 is shorter: one occurrence among 7 tokens counts for more than one among 9. Whether that is the right call is a question for [[retrieval-evaluation|Retrieval Evaluation]], which measures rankings against people's judgments.

### Snippets and spelling

In this site's engine, each result is shown with the sentence that contains the most distinct query terms, with the matching words highlighted. Here every document is a single sentence, so d2's snippet is the whole sentence with *warming*, *climate* and *Arctic* marked. The highlighter stems each word of the sentence and marks those whose stems are query terms, so the query word *warming* also lights up *warms* in d1. The index keeps each article's sentences, and the analyzed terms of each sentence, computed at startup, beside its postings (`app/search.py`). At query time the snippet code counts each sentence's overlap with the query terms and highlights the sentence it picks.

The engine also corrects spelling before it gives up on a word. Take the query `arctic climat warmng`:

- The stem of *warmng* is not in the index, so the engine looks for an indexed word within a small edit distance and finds *warming*, one insertion away.
- *climat* is a subtler case. It stems to an indexed term, so it would match, but no document ever uses the word as typed, and the engine offers the usual spelling *climate*.

It runs the corrected query `arctic climate warming` and says so above the results ("Showing results for ..."). That is the second of the three rewriting policies described in [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]]. [[spelling-correction|Spelling Correction and Phonetic Matching]] covers the methods.

### An interactive trace of the pipeline

The demo below runs the same pipeline on the four Arctic sentences, for any query. It shows the stop words dropped, the stems, the postings each term retrieves, the Boolean intersection, and the ranking under both the hand-worked TF-IDF score and the site's BM25F. Three queries show the main points, and Problem 2 below computes the second:

- `warmer winters`, which only d3 matches, because the stemmer keeps *warmer* apart from *warm*;
- `the seabirds of europe`, whose Boolean intersection is empty while the ranked list still has three documents;
- `arctic`, where the two scores disagree.

The demo treats every query as free text. It has no query parser, so quotes, signs and the words AND, OR and NOT are not operators here (the last three are stop words and vanish). Its stemmer gives the same stems as the site's on every word the site's pages use, and `tools/experiments/foundations/pipeline_trace_check.py` compares its scores with the engine's on 13 queries.

{{demo: pipeline-trace | The search pipeline stage by stage on the four-document collection. Type a query or choose an example; every stage updates. The scores agree with this site's search engine on the same documents to every printed digit.}}

### The same code at full size

The same code indexes the whole site when it starts. Three snapshots show how the index grows with the collection. Early in November 2026 the site held 152 articles and topic pages. The index then had roughly 9,600 distinct terms, 97,000 postings (term and article pairs) and 330,000 recorded positions, built from about 460,000 tokens in a second or two. A query such as `how a search engine answers a query` matched every article, because *how* occurs in nearly all of them. It was ranked in a few milliseconds on a laptop, with [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] first.

By mid-November 2026 the indexed pages numbered about 680. All the figures for this second snapshot are approximate. The index had about 27,000 distinct terms, 470,000 postings and 1.7 million recorded positions, from about 2.4 million tokens. The same query matched all but a few of the pages and was ranked in about ten milliseconds, with the same article first. Building the index took on the order of ten seconds.

On 20 December 2026 the second part of `site_engine_trace.py`, run on a local copy of the site's content with the engine as it stood that day, counted 895 pages, about 34,500 distinct terms, about 666,000 postings and about 2.68 million positions, from about 3.88 million tokens. The median build took about 14 seconds and the median query about 10 milliseconds on that machine (timings depend on the hardware), with the same article still first.

From the first snapshot to the second, the pages grew by a factor of about 4.5 and the tokens by about 5.2, while the vocabulary grew by a factor of only about 2.8. From the first to the third, by the rounded figures, the factors are approximately 5.9, 8.4 and 3.6. Each snapshot was measured with the engine of its day, and the analyzer changed between them (in its handling of parentheses, Greek letters and stop words), so the vocabulary factors mix the growth of the collection with changes to the tokenizer. New pages mostly reuse words the index already has, the pattern that [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]] describes as Heaps' law. All three sets of figures are snapshots and move as the site grows; the script recomputes them for the current pages. A collection of this size needs none of the machinery of [[search-at-scale|Search at Scale]]: one process holds the whole index in memory, and a query touches only a handful of postings lists.

## Precomputing each term's contribution to a score

The BM25 score that this site's engine ranks with is a sum with one contribution per query term, and each contribution depends only on the term and the document. It is built from the term's document frequency, the number of documents, the term's frequency in the document, the document's length and the average length. No quantity in one term's contribution refers to another term of the query. Each contribution can therefore be computed once, at indexing time, for every term and every document that contains it. Croft, Metzler, and Strohman (2010, §2.3.5) give the general form of such scores as a sum, over terms, of a query term weight times a document term weight. The document side of that sum is what can be stored in advance.

This site does exactly that for the instant results that appear as a reader types. The server exports, for each term, the list of articles containing it with each article's precomputed contribution. For the four Arctic sentences the export for *arctic* is d1 0.1568, d2 0.1568 and d4 0.1678. The browser answers a query by adding up the numbers for its terms. It contains no stemmer and no scoring formula; a typed word is mapped to its index term through an exported word list. Yet for any free-text query in words the site's pages use, it ranks exactly as the server's BM25F ranking does, because every part of the score that could be computed in advance was. (The instant results do no spelling correction and are hidden for quotes, operators and fields, and the server's full results add the dense ranking; [[how-this-search-works|How This Search Works]] gives the details.) The price is flexibility: changing a ranking parameter such as $b$ means recomputing every exported weight.

The same line between what can and cannot be precomputed separates the two neural designs described in [[history-of-information-retrieval|A History of Information Retrieval]]. A dense retriever encodes each document with no query in view, so its vectors are computed at indexing time (Karpukhin et al., 2020). A [[cross-encoder-reranking|cross-encoder re-ranker]] reads the query and the document together, so it can precompute nothing about the pair, and it is applied only to a short list of candidates (Nogueira and Cho, 2019). [[sentence-and-passage-encoders|Sentence and Passage Encoders]] sets the two designs, called bi-encoders and cross-encoders, side by side. [[learned-sparse-retrieval|Learned Sparse Retrieval]] applies the principle to a trained model in another way: the model sets each term's weight in each document at indexing time, so a query is still answered from an inverted index of precomputed weights.

Work that reads the query and the document together stays at query time, and engines pay for it only where the candidate list is short. The query-dependent snippet is a familiar case: the engine stores the text in advance and chooses the passage only once the query arrives. The cross-encoder is a newer one, for the same reason.

## How the stages constrain one another

The pipeline diagram suggests independent stages, each passing its output to the next. In practice each stage limits what the stages after it can do, and the most important limits are set at indexing time, before any query is known.

**A ranking function can use only the document information that indexing stored.** The TF-IDF and BM25F scores on the four Arctic sentences needed term frequencies and document frequencies, and BM25F also needed document lengths. An index that recorded only which documents contain each term could support Boolean retrieval but not this ranking. Croft, Metzler, and Strohman (2010, §2.3.3) note that the statistics an index must record are "determined by the retrieval model". The requirements grow with the model:

| Capability | What the index must store |
|---|---|
| [[boolean-retrieval|Boolean retrieval]] | Document IDs in each postings list |
| [[vector-space-model|Vector space ranking]] | Term frequencies, document frequencies, document lengths or vector norms |
| [[okapi-bm25|BM25]] | Term frequencies, document frequencies, each document's length, the average document length |
| Phrase and proximity queries | The position of each occurrence of each term |
| Field weighting (title versus body) | Postings separated by field, or field information in each posting |
| Query-dependent snippets | The text of each document, in a document store beside the index |

None of the index structures can be added at query time. The text could in principle be fetched again from the originals, which Croft, Metzler, and Strohman (2010, §2.3.1) say would take far too long for summaries.

**Example (a phrase query without positions).** An index that stores document IDs and term frequencies but no positions cannot answer the phrase query `"new york university"` correctly from the index alone. It cannot distinguish a document containing the phrase from one that mentions *new* in one paragraph and *York University* in another, short of re-reading every candidate document. Adding the capability means rebuilding the index. As a rough rule, a positional index is two to four times as large as one without positions (Manning, Raghavan, and Schütze, 2008, §2.4.2). The decision trades storage and speed for query capability, and it has to be made before the system is in use.

**Ranking cannot repair analysis errors.** If the stemmer conflates *university* and *universe* and the index stores only stems, no ranking function can tell them apart, because the index no longer contains the distinction. If it fails to conflate *warmer* and *warm*, as on d3, no ranking function can recover the match. Only a change outside ranking, such as query expansion, can add it back.

Stop words have the same character. Removing *the* and *who* saves space but makes the band *The Who* unsearchable. Every word of `to be or not to be` is on this site's 33-word stop list (`STOP` in `app/search.py`), so the query analyzes to no terms at all and finds nothing, quoted or not. Manning, Raghavan, and Schütze (2008, §2.2.2) name song titles and verse made entirely of stop words among the queries that stop lists hurt disproportionately. They report that retrieval systems have moved over time from large stop lists (200 to 300 terms) to small ones (7 to 12) to none. Web search engines, they add, generally use no stop list.

Designers who cannot afford to lose a distinction at indexing time move the decision to query time. Croft, Metzler, and Strohman (2010, §2.3.2) describe search applications that use a very small stop list, perhaps only *the*, on documents and a longer one on queries. Others do no stemming of documents and instead add word variants to the query. This site's engine does a version of the first: stop words are not index terms, but their positions are stored, so a quoted phrase such as `"rate of change"` checks the *of* between its index terms. The check runs only in the gaps between index terms, so a phrase made only of stop words, such as `"to be or not to be"`, still finds nothing. The cost is a larger index and more work per query. Manning, Raghavan, and Schütze (2008, §2.2.2) judge the cost of keeping stop words small in modern systems. Compression shrinks their long postings lists, and term weighting gives them little influence on the ranking.

**The query must be analyzed like the documents.** Any unintended difference between document and query analysis produces silent mismatches: a different tokenizer, a different stemmer version, or a stop list applied to one but not the other. Well-designed systems define one analysis component and use it on both paths, a principle [[designing-a-modular-search-engine|Designing a Modular Search Engine]] builds into the structure of the code. Query-side stop lists and query-side stemming are designed exceptions: they work because the index keeps every form the query side may ask for.

**Presentation feeds back into ranking.** What people click, skip and reformulate is logged. Croft, Metzler, and Strohman (2010, §2.3.6) note that clicked and browsed documents "tend to be relevant", so click logs can be used to evaluate and train ranking; query logs also serve spell checking, query suggestion and caching. [[learning-from-clicks|Learning from Clicks]] shows why the signal is biased: people see the top of a list far more often than the bottom, so counting clicks rewards whichever ranker collected them. [[relevance-feedback|Relevance Feedback]] makes the loop explicit by asking the searcher to mark relevant results and re-running the query. The pipeline is therefore closer to a cycle: the output of the last stage changes the behavior of the earlier ones over time.

The consequence is that improving a search engine rarely means improving one stage in isolation. An excellent ranking function over an index that lost the relevant distinctions will still rank poorly. A carefully written query will fail if analysis and indexing cannot represent what it asks for.

## What the two-process diagram leaves out

The two-process architecture is an abstraction, and real systems add a great deal to it. Croft, Metzler, and Strohman (2010, §2.3) list components that the four Arctic sentences never needed. Classifiers label spam and advertising; index distribution spreads the index across machines and sites; a query broker assembles results from many machines. Scoring runs term at a time or document at a time, with optimizations that are safe (the scores are unchanged) or unsafe (sometimes faster, so their effect has to be evaluated). A web search engine also:

- distributes its index across thousands of machines and replicates it for capacity, so that a single query is answered by many servers working in parallel;
- ranks in several stages, applying a cheap function to many candidates and expensive models to only the best few hundred;
- detects spam and near-duplicate pages, personalizes results, and updates its index continuously.

Enterprise and domain-specific systems add access control, structured fields and specialized vocabularies. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] and [[search-at-scale|Search at Scale]] describe the web and distributed additions. [[efficient-query-processing|Efficient Query Processing]] proves the safe scoring optimizations, and [[search-applications|Search Applications]] adapts the architecture to other settings.

## Terms used on this page

- **Index term**: a part of a document stored in the index and used in searching, here a stem such as `climat`.
- **Inverted index**: for each index term, the list of documents that contain it.
- **Postings list**: one term's list of documents in the inverted index, each entry a **posting**.
- **Term frequency** ($tf$): the number of occurrences of a term in a document.
- **Document frequency** ($df$): the number of documents that contain a term.
- **Inverse document frequency** (IDF): a weight that falls as document frequency rises.
- **Stop word**: a frequent function word left out of the index terms.
- **Stemming**: reducing words to a common stem so that inflected forms match.
- **Document data store**: the stored text and metadata of each document, kept beside the index.
- **Snippet**: the passage shown with a result; **query-dependent** when chosen for the query's terms.

## Worked problems

These problems are posed on the four Arctic sentences and the page's two scoring formulas. Every number is recomputed by the reference-pass block of `site_engine_trace.py`, with the site's own index classes for Problems 1 and 2 and the engine's constants for Problems 3 and 4.

**Problem 1 (a second query through every stage).** Carry the query `arctic seabirds` through analysis, Boolean retrieval, the TF-IDF score and BM25F on the four documents. Find where the two rankings differ.

*Solution.* Both scores put d2 and d4 above d1, and they differ in the order of d2 and d4: TF-IDF ties them and BM25F puts d4 first.

- Analysis: `arctic` is already a stem, and `seabirds` becomes `seabird`. Neither is a stop word.
- Postings: `arctic` has d1, d2, d4 ($df = 3$) and `seabird` has d2, d4 ($df = 2$). The Boolean AND is $\{d1, d2, d4\} \cap \{d2, d4\} = \{d2, d4\}$.
- TF-IDF: the weights are $\log_{10}(4/3) = 0.125$ and $\log_{10}(4/2) = 0.301$. d2 and d4 contain both terms once and score $0.125 + 0.301 = 0.426$. d1 contains only `arctic` and scores 0.125.
- BM25F: the IDF values are 0.3567 for `arctic` and 0.6931 for `seabird`. The saturated frequency $tf'/(k_1 + tf')$ of a single occurrence is 0.4396 in the 9-token documents d1 and d2 and 0.4706 in the 7-token documents d3 and d4, as in the BM25F scoring table.

| Document | `arctic` | `seabird` | BM25F score | TF-IDF score |
|---|---|---|---|---|
| d4 | $0.3567 \times 0.4706 = 0.1678$ | $0.6931 \times 0.4706 = 0.3262$ | 0.4940 | 0.426 |
| d2 | $0.3567 \times 0.4396 = 0.1568$ | $0.6931 \times 0.4396 = 0.3047$ | 0.4615 | 0.426 |
| d1 | 0.1568 | none | 0.1568 | 0.125 |

The difference comes from length normalization alone. d2 and d4 contain the same query terms the same number of times, and d4 is two tokens shorter. For the searcher the preference happens to be reasonable, since d4 is a field guide to Arctic seabirds and d2 mentions them in passing, but the score does not know that. It knows only the lengths.

**Problem 2 (an empty intersection and a ranked list).** For the query `the seabirds of europe`, find the Boolean AND result and both rankings.

*Solution.* The AND result is empty, and both scores rank d3 first, then the two seabird documents: tied under TF-IDF, d4 above d2 under BM25F.

- Analysis: *the* and *of* are stop words. The index terms are `seabird` and `europ`.
- Postings: `seabird` has d2, d4 and `europ` has d3 only. No document has both, so the intersection is empty. A Boolean engine returns nothing, although three documents each match one of the two terms.
- TF-IDF: `europ` occurs in one document of four, so its weight is $\log_{10}(4/1) = 0.602$. d3 scores 0.602, and d2 and d4 score 0.301 each.
- BM25F: the IDF of `europ` is $\ln(1 + 3.5/1.5) = \ln(10/3) = 1.2040$. d3 scores $1.2040 \times 0.4706 = 0.5666$, d4 scores $0.6931 \times 0.4706 = 0.3262$, and d2 scores $0.6931 \times 0.4396 = 0.3047$.

Both formulas put d3 first because `europ` is the rarest term in the collection, not because d3 is about seabirds. It is not: the highest-ranked document is about European winters. Rarity is evidence that a term discriminates between documents, and it is no evidence about which term the searcher cared more about.

**Problem 3 (a term in every document).** Compute both IDF formulas for a term whose document frequency is 1, 2, 3 and 4 in a collection of four documents. Show that the engine's form stays positive for every collection size, and find its value for a term that occurs in all of a million documents.

*Solution.* The logarithmic form reaches zero at $df = N$ and the engine's form does not: at $df = N = 4$ it is 0.1054, and at $df = N = 10^6$ it is about $5 \times 10^{-7}$.

| $df$ | $\log_{10}(4/df)$ | $\ln\left(1 + \frac{4 - df + 0.5}{df + 0.5}\right)$ |
|---|---|---|
| 1 | 0.602 | $\ln(1 + 3.5/1.5) = 1.2040$ |
| 2 | 0.301 | $\ln(1 + 2.5/2.5) = 0.6931$ |
| 3 | 0.125 | $\ln(1 + 1.5/3.5) = 0.3567$ |
| 4 | 0.000 | $\ln(1 + 0.5/4.5) = 0.1054$ |

For any $N$ and any $df \le N$, the fraction $(N - df + 0.5)/(df + 0.5)$ has a numerator of at least 0.5 and a positive denominator, so it is positive and the logarithm of one plus it is positive. It decreases as $df$ grows, because the numerator falls and the denominator rises, so its smallest value is at $df = N$: $\ln(1 + 0.5/(N + 0.5))$. For $N = 10^6$ that is $\ln(1 + 4.9999975 \times 10^{-7}) \approx 5.0 \times 10^{-7}$, using $\ln(1 + x) \approx x$ for small $x$. So a word in every document is not ignored, but in a large collection it counts for almost nothing. In four documents it counts for 0.1054, nearly a third of the weight of *arctic*.

**Problem 4 (saturation in numbers).** For a document of average length, so that $tf' = tf$, and $k_1 = 1.2$, compute the factor $tf/(k_1 + tf)$ for $tf = 1, 2, 5, 9$ and $10$. Compare what the first, second and tenth occurrences add.

*Solution.* The first occurrence adds 0.4545, the second 0.1705 and the tenth 0.0105, about one forty-third of the first.

| $tf$ | $tf/(1.2 + tf)$ |
|---|---|
| 1 | $1/2.2 = 0.4545$ |
| 2 | $2/3.2 = 0.6250$ |
| 5 | $5/6.2 = 0.8065$ |
| 9 | $9/10.2 = 0.8824$ |
| 10 | $10/11.2 = 0.8929$ |

The second occurrence adds $0.6250 - 0.4545 = 0.1705$ and the tenth adds $0.8929 - 0.8824 = 0.0105$. The ratio of the first to the tenth is $0.4545/0.0105 \approx 43$. The factor stays below 1 for every $tf$, because the denominator exceeds the numerator by $k_1$. Under the hand-worked TF-IDF score, in which the score is proportional to $tf$, the tenth occurrence would add exactly as much as the first. Saturation limits how far repetition alone can raise a score: fifty occurrences give a factor of $50/51.2 = 0.9766$, against 0.8065 for five.

## What is computed before the query bounds what the query can find

A search engine is fast because it decides most things before the query arrives, and it is limited by the same decisions. The four Arctic sentences showed both sides. Every weight in the TF-IDF and BM25F tables could be stored in advance, and this site's instant results match the server's BM25F ranking because they were. But the analysis that made those weights also kept *warmer* apart from *warm*, and no later stage could give d3 its match back. An index and the store beside it answer well the questions they were built for: Boolean questions need document IDs, ranking needs frequencies and lengths, phrases need positions, snippets need the text. What they did not store, no query can recover. Where a distinction is too valuable to lose, designers move the decision back to query time and pay for it with work per query. A short stop list on documents, stemming on the query side, stored text for snippets and a cross-encoder over a short list are all decisions of that kind.

Other pages take each part further. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] follows one query through a web engine: intent, rewriting, retrieval from a sharded index, ranking signals and the results page. [[search-at-scale|Search at Scale]] works out how an index too large for one machine is split into shards, replicated and cached. [[inverted-index|The Inverted Index]] and [[text-processing-and-indexing|Text Processing and Indexing]] build the indexing process in full, and [[okapi-bm25|Okapi BM25]] derives the score this site ranks with.

## References

- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, chapter 2 (§§2.1–2.3, pp. 13–27). Addison-Wesley. Cited from the authors' PDF edition.
- Karpukhin, V., Oğuz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., and Yih, W. (2020). Dense passage retrieval for open-domain question answering. In *Proceedings of EMNLP 2020*, 6769–6781.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapters 1–2, §4.5, §6.2, §7.2.4 and §8.7. Cambridge University Press. Cited from the online edition (2009).
- Nogueira, R., and Cho, K. (2019). Passage re-ranking with BERT. arXiv:1901.04085.
- Porter, M. F. (1980). An algorithm for suffix stripping. *Program*, 14(3), 130–137.
