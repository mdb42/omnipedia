---
title: How a Web Search Engine Answers a Query
summary: The path of one short web query, `jaguar`, from the search box to the results page. How short queries are, Broder's three intents and what they change, spelling correction from query logs and how visibly to rewrite, the 2003 Google serving path, conjunctive candidate retrieval and its limits, ranking evidence from the page, from other pages' links and from users, combined by a learned model, and why ranking runs in stages, with illustrative cost and latency arithmetic. Duplicate removal, maximal marginal relevance worked on five `jaguar` pages, snippets and other parts of the page, the log as evidence for the next query, and four worked problems.
tags: information retrieval, web search, query processing, ranking
parent: information-retrieval-foundations
---

A web search engine infers the need behind a query of a few words (2.35 on average in a 1999 study of AltaVista's log) and checks it against logged behavior. It classifies the intent (navigational, informational or transactional, after Broder, 2002), rewrites the query, retrieves candidates from a sharded index, and ranks them in stages with text, link and click evidence combined by a learned model. Cost forces the stages: in illustrative numbers, a model taking 1 millisecond per document needs over five hours for 20 million matching pages and a third of a second for 300. On an invented `jaguar` example, maximal marginal relevance puts an animal page second whenever the relevance weight is below 14/17. Limits: production systems are proprietary, and the serving path described dates from 2003.

Someone types `jaguar` into a web search engine. The word names an animal and a car maker, and the person has said nothing about which one they mean. The engine is expected to answer within a second, and in practice answers in a few hundred milliseconds (Yang and Gerasoulis, 2013, §6.2). It searches an index of billions of pages (Croft, Metzler, and Strohman, 2010, §7.5). In the same second it receives queries that need quite different treatment. The query `facebook` almost certainly asks to go to one website, so the best results page has one useful link at the top. The query `best budget smartphone` asks for a comparison of current products, and a page that was the best answer two years ago is now a poor one. The query `barack obama biography` asks for stable facts from an authoritative source, and freshness hardly matters. The engine has to tell these requests apart from their words alone, and for `jaguar` the words do not settle it.

Answering a web query means turning a few typed words into a ranked page of results. The engine infers the intent, rewrites the words, retrieves candidates from an index spread over many machines, ranks them with many kinds of evidence, and assembles the page. Three things set the web apart from the small collection of [[search-engine-architecture|The Architecture of a Search Engine]]. The collection is adversarial, because page authors gain from ranking well (Manning, Raghavan, and Schütze, 2008, §19.2.2). It offers evidence a closed collection lacks: links between pages, and the behavior of millions of searchers. And its size makes careful scoring of every matching page impossible, so ranking runs in stages.

This page assumes [[search-engine-architecture|The Architecture of a Search Engine]], which builds an engine on four Arctic sentences, and the idea of an underspecified query from [[what-is-information-retrieval|What Information Retrieval Is]]. It is the home of the web query path. That includes Broder's taxonomy of intent, the three ways an engine can rewrite a query, and the 2003 Google serving path. It also includes the families of ranking evidence, the arithmetic that forces ranking into stages, and maximal marginal relevance worked on the `jaguar` example. It follows Manning, Raghavan, and Schütze (2008, §§8.5–8.8, 19.2, 19.4, 19.6, 21.1–21.2), Croft, Metzler, and Strohman (2010, §§6.2–6.3, 7.5–7.6), Barroso, Dean, and Hölzle (2003) and Yang and Gerasoulis (2013, §§3–6).

## Web queries are a few words long

Web queries are short, and most searchers look only at the first screen of results. Silverstein, Marais, Henzinger, and Moricz (1999) analyzed an AltaVista log of about a billion search requests collected over six weeks. They found three things:

- distinct queries averaged 2.35 terms (Table 2);
- for 85 percent of queries, only the first page of results was requested (85.2 percent, Table 7);
- most sessions contained a single query (77.6 percent, Table 6).

Users also rarely typed operators: 79.6 percent of distinct queries contained none (Table 3). The authors are careful about what the short sessions mean. A one-query session may end because the need was met at once, or because the user gave up. It may also end because the user did not know the query could be changed, and the log cannot tell these apart (§3.3).

Later studies of other engines found similar figures. In a sample of more than a million queries to the Excite engine, Spink, Wolfram, Jansen, and Saracevic (2001) found a mean of 2.4 terms per query. They report that most people used few terms, modified few queries and viewed few pages of results. Manning and colleagues (2008, §19.4) summarize a range of studies as placing the average web query between 2 and 3 keywords.

Two consequences follow for the engine. First, it must infer most of the need, because the query states little of it. A one-word query such as `jaguar` gives the engine one term to match and no word to say which sense is meant. Second, the top few results carry most of the weight. In Manning and colleagues' account, one of the two principles that helped Google grow was "a focus on relevance, specifically precision rather than recall in the first few results" (§19.4). Evaluation measures for web search, described in [[retrieval-evaluation|Retrieval Evaluation]], weight the top positions heavily.

## Three kinds of need behind a query

Andrei Broder (2002) classified web queries by the need behind them, not by their words:

- **Navigational** queries seek a particular site the user has in mind: `facebook`, `irs`, `united airlines`. There is usually one correct result, and success means placing it first.
- **Informational** queries seek information assumed to exist on one or more pages: `how do vaccines work`, `causes of the 1929 crash`. Several pages may serve the need, and the user may read more than one.
- **Transactional** queries seek a site where something further will be done: shopping, downloading, booking, or using a service. `buy running shoes` and `convert pdf to word` are transactional.

Broder estimated the proportions two ways at AltaVista: a pop-up survey with 3,190 valid returns, collected between June and November 2001, and an inspection of 400 queries from the daily log. Informational queries were the largest group (an estimated 39 percent in the survey and 48 percent in the log). Navigational queries made up roughly a fifth to a quarter (24.5 and 20 percent), and transactional queries about a third (an estimated 36 percent and 30 percent). Broder calls the log figures very "soft", because inferring intent from a query "is at best an inexact science, but usually a wild guess". Manning and colleagues (2008, §19.4.1) adopt the three classes and add that some queries fall into more than one class and others into none. Rose and Levinson (2004) refined the taxonomy with subcategories, such as informational queries that ask for advice or for a list. The query `jaguar` shows why the classes overlap: it may be navigational for a car buyer looking for the manufacturer's site and informational for someone who wants to read about the animal.

**Example (the thesis student's query).** The thesis student's query from [[what-is-information-retrieval|What Information Retrieval Is]], `climate arctic biodiversity`, is informational. No single site is the answer, and the student will want to read several sources. So the engine should fill the top of the page with several good, different documents, not one official site.

The intent changes what a good answer looks like. For a navigational query the best measure of satisfaction is precision at 1, the share of queries whose first result is relevant (Manning et al., 2008, §19.4.1; [[ranked-retrieval-evaluation|Evaluating Ranked Results]]). The user wants the home page first and has no use for "a plethora of documents" containing the name. An informational query is served by several good sources, often from different perspectives. A transactional query is served by pages where the action can be completed.

Whether each intent also needs its own ranking function is less clear. Croft, Metzler, and Strohman (2010, §7.5, pp. 280–283) summarize TREC experiments on a crawl of the .gov domain. That collection lacked user-behavior features and some page metadata, such as how often a page is updated (pp. 280, 283). For navigational searches the most useful evidence was the text of the title, body and headings, the anchor text of links to the page, PageRank and the number of inlinks. Topical searches needed only the body text and term proximity; the other evidence neither helped nor hurt them. Query expansion by [[pseudo-relevance-feedback|pseudo-relevance feedback]], which adds terms from the top-ranked documents to the query, helped topical searches and made navigational ones worse. Since intent is hard to determine reliably and the benefits of expansion are variable, they report, expansion is generally not used. Because the evidence needed to find good transactional sites "seems to be similar" to that for navigational ones (p. 283), they conclude that the same ranking algorithm can be used for the different categories of web search. In this page's reading, intent need not choose a separate ranking function. It enters one ranking as evidence, decides what the engine adds around the ranking, and decides which techniques, such as expansion, are safe to apply.

Engines classify queries along more dimensions than Broder's three. Yang and Gerasoulis (2013, §4.1) list detecting the query's language and the user's location. Their list also includes deciding whether a query wants time-sensitive results, or information about an entity such as a person, an organization or a product. These decisions prioritize some kinds of results and can bring in results from vertical searches: their example is `white house`, which can trigger news, map and image results. Intent also enters the ranking as evidence about pages. Among the document classifiers in the Yahoo learning-to-rank data is one for the type of page, "navigational destination vs informational" (Chapelle and Chang, 2011, §4.2).

## Reading the words of the query

Before the index is consulted, the query is analyzed and often changed. The analysis begins with the normalization applied to documents, as [[search-engine-architecture|The Architecture of a Search Engine]] traces on four Arctic sentences: [[tokenization|tokenization]], case folding, and a matching treatment of word variants. Web engines then go further, because the words a person types are often not the words that would find what they want.

### Spelling correction from query logs

Roughly 10 to 15 percent of the queries sent to web search engines contain spelling errors (Cucerzan and Brill, 2004, §1.1; Croft et al., 2010, §6.2.2). A dictionary is a poor guide to correcting them. Web queries are full of names, products and new words that no dictionary holds, and a large dictionary also lets more errors through as valid words (Cucerzan and Brill, 2004, §1.1). Query logs hold better evidence, though not in a simple form. Frequency alone does not mark a query as correct: Cucerzan and Brill note that the misspelled `britny spears` is far more popular than correctly spelled queries such as `bayesian nets`.

Cucerzan and Brill built their corrector on a regularity of the logs instead. In their log, the name *Albert Einstein* appeared 4,834 times spelled correctly. Its most frequent misspelling, *albert einstien*, appeared 525 times, and in general correct spellings tend to be more frequent than misspellings (§4, Table 1). Their corrector therefore works in steps. At each step it replaces the query with the most probable string within a small weighted edit distance, judged by word and word-pair frequencies from the query log together with a model of typing errors (§§4–5). It stops when no such string is more probable. The query `anol scwartegger` took three steps to become `arnold schwarzenegger`, and a fourth found nothing better. On 1,044 queries sampled from a daily log and annotated by two people, the system agreed with the annotators on 81.8 percent (§6, Table 2). On the 180 misspelled queries the full system agreed on 67.2 percent. A version with no dictionary at all still reached 61.1 percent, against 52.8 percent for a version with a dictionary and no query log.

The corrector also has to use context. Croft and colleagues (2010, §6.2.2) give the query `fish tink`: *tank* and *think* are each one edit from *tink*, and both are common words, but *tank* is far more likely after *fish*. [[spelling-correction|Spelling Correction and Phonetic Matching]] covers the edit-distance, k-gram and noisy-channel methods behind such correctors.

### Phrases, names and stop words

The engine identifies phrases (`new york times`), [[entity-linking|named entities]] (people, places, products), and operators the user typed explicitly, such as quotation marks or a minus sign. [[stop-words|Stop words]] need care here. Most stop words can be ignored in matching, but some queries consist mostly of them. The query `the who` names a band, and `to be or not to be` is a quotation. Dropping the stop words destroys both. Yang and Gerasoulis (2013, §3.2) use the band as their example and report that a search engine typically indexes every word and removes some stop words at query time, when appropriate. The decision is moved to the query, where the rest of the query can inform it.

### Expansion and rewriting

The engine may add terms the user did not type, such as morphological variants, synonyms (`nyc` and `new york city`), and expansions of abbreviations. Jones, Rey, Madani, and Greiner (2006) generated substitutions from query logs. When users often follow one query with another, the second is a candidate rewrite of the first. In a conversation a different rewrite is needed: a follow-up that leans on earlier turns must become a query that stands alone, as [[conversational-query-rewriting|Rewriting Questions in a Conversation]] describes. [[query-expansion|Query Expansion]] treats the methods that add terms.

## How visibly to change a query

How visibly the engine changes a query is itself a design decision. Yang and Gerasoulis (2013, §4.1) distinguish three choices:

1. **Suggest without rewriting.** The original query is run and an alternative is offered ("Did you mean ...?"). They describe this as useful when the engine is not certain the correction is needed for most users.
2. **Rewrite with notice.** The engine runs the altered query and tells the user that it has ("Showing results for ...").
3. **Rewrite silently.** The engine expands or alters the query without telling the user. Their example: results for `NJ tax return` may be supplemented with results for `new jersey tax return`.

Silent rewriting carries the most risk, because a user who cannot see the change cannot undo it. Yang and Gerasoulis add that rewriting "has to be conservative based on query context": *VA* abbreviates *Virginia*, and it can also stand for the U.S. Department of Veterans Affairs. A rewrite that expands *VA* to *Virginia* in a query about veterans' benefits would quietly answer a different question.

**Example (choosing a policy for `arctic climat warmng`).** The second policy, rewriting with notice, fits this query. *Warmng* matches nothing in the index, and *warming* is one insertion away, so a correction is very likely right. Running the corrected query and saying so lets the user undo it if the guess was wrong. This site's own engine does exactly that, as [[search-engine-architecture|The Architecture of a Search Engine]] traces; [[how-this-search-works|How This Search Works]] shows how its corrector picks the nearest word that some page uses.

Every rewrite trades recall against precision at the scale of a whole query. An added term or substitution finds more pages, and each risks drifting from what the user meant. The trade-off cuts differently by intent: in TREC experiments on web pages, pseudo-relevance feedback helped topical searches and hurt navigational ones (Croft et al., 2010, §7.5).

## The path of a query through a data center

A widely cited public account of a large engine's serving path is the one Google engineers gave in 2003 (Barroso, Dean, and Hölzle, 2003, pp. 22–24). When a user submits a query, the browser's DNS lookup is answered by a load-balancing system. It picks one of several clusters around the world, taking into account the user's distance from each and the capacity each has free. From then on the query stays inside that cluster. A hardware load balancer passes it to one of many identical web servers, which coordinates everything else and finally formats the results page.

{{figure: query-serving.svg | The path of a query through a web search engine, as described by Barroso, Dean, and Hölzle (2003). DNS picks a cluster and a load balancer picks a web server. The web server then runs two phases: index servers, one pool per shard, return their best document identifiers, and document servers turn the merged top identifiers into titles, URLs and snippets. Notice that the document servers are reached only after ranking, and only for the winners; a spell checker and an ad server work on the same query in parallel.}}

Query execution then has two phases.

**Phase one: the index servers.** The index is too large for one machine, so it is split into **shards**. Each shard holds the complete [[inverted-index|inverted index]] for a randomly chosen subset of the documents, and each shard is served by a pool of replicas. One machine from each pool receives the query, intersects the postings lists of the query words for its own documents, scores the matches, and returns its best document identifiers. A relatively inexpensive merging step combines these lists into one ranking.

**Phase two: the document servers.** The top identifiers go to the document servers, which are sharded the same way and hold copies of the pages themselves. They fetch each page and produce its title, URL and query-specific snippet.

Meanwhile the web server has also sent the query to a spell-checking service and to an ad-serving system, and it assembles all of these into the page.

The stages of answering a query map onto that picture. Query understanding happens at the web server and its helper services. Candidate retrieval and the first rounds of scoring happen inside each index shard, close to the postings. Snippets are made by the document servers, after ranking, and only for the handful of results that will be shown.

The same paper gives a sense of the scale in 2003. A single query read "hundreds of megabytes of data" and consumed "tens of billions of CPU cycles" (p. 22). Google combined more than 15,000 commodity PCs to serve a peak of thousands of queries per second. Five years earlier, the prototype Brin and Page (1998, §5.3) described answered most queries in between 1 and 10 seconds, with no query caching. Yang and Gerasoulis (2013, §6.2) report that an engine is typically required to answer within a second and in practice delivers results in a few hundred milliseconds.

Later engines added layers to the same shape. In the engine Yang and Gerasoulis built at Ask.com (2013, §§4.3–4.4), a multi-level cache is consulted first, because "often over 50%" of queries can reuse previously computed results. The index is split into tiers, and in their experience up to 70 percent of queries are answered from the first tier without searching the others. Ranking runs hierarchically, with each partition selecting its top results before an aggregation module combines them, and snippets are computed afterward from a page repository. The shape of sharded lookup, merging, and then a separate pass over the winners is the same. [[search-at-scale|Search at Scale]] treats the distributed machinery, and [[caching-in-search-engines|Caching in Search Engines]] derives the hit rate a result cache can reach when query popularity follows a Zipf law.

## Retrieving candidates

The rewritten query is executed against the inverted index. On the web, even a precise query matches far too many pages to score carefully; a two-word query can match millions. For a one-word query such as `jaguar` the conjunction is trivial: every page containing the word is a match. The engine therefore first retrieves a manageable set of **candidates** using a fast, simple criterion, and ranks only those carefully.

The usual criterion is conjunctive. By default, Yang and Gerasoulis (2013, §4.2) report, query terms are treated as a conjunction: a page matches only if it contains them all. It is a default, not a law. At AltaVista, as Silverstein and colleagues (1999, §2.1) describe it, a simple query was a collection of words "ORed together". The conjunction also loses relevant pages. Croft, Metzler, and Strohman (2010, §7.5, p. 281) report that only about 50 percent of the pages judged relevant in the TREC topical web searches contain all the query terms. They recommend that a ranking strongly favor pages containing every term rather than filter out the rest. Filtering, they warn, is especially risky for topical searches and for small collections such as a single site.

Candidate retrieval also has to stop somewhere. The Google prototype stopped scanning once it had found a fixed number of matching documents, 40,000 at the time. Its authors acknowledged that "it is possible that sub-optimal results would be returned" (Brin and Page, 1998, §4.5). Engines also draw candidates from rewritten forms of the query, aggregating the results of several rewrites (Yang and Gerasoulis, 2013, §4.1), so a candidate need not contain every term the user typed. Tiered indexes and early termination (Manning et al., 2008, §§7.1–7.2.1), described in [[search-at-scale|Search at Scale]] and [[efficient-query-processing|Efficient Query Processing]], keep this step fast.

The aim at this stage is high recall at low cost. It must not lose the documents that would rank highest, but it does not need to order them correctly. Ordering is the next stage's job.

## Evidence from the page, from other pages and from users

Web ranking combines evidence of two kinds. **Query-dependent signals** describe the relationship between the query and a page; **query-independent signals** describe the page whatever the query. Croft, Metzler, and Strohman (2010, §7.5) sort the hundreds of features that commercial engines use into five groups. These are page content, page metadata, anchor text, links and user behavior.

### Query-dependent signals

- **Text match**: how well the page's words match the query, measured by functions such as [[tf-idf|TF-IDF]] and [[okapi-bm25|BM25]]. These are computed for the title, headings, body and URL, either separately or combined across fields as in [[bm25f|BM25F]]. The Google prototype gave each kind of occurrence (title, anchor, URL, large or small font) its own weight. It let counts "taper off so that more than a certain count will not help" (Brin and Page, 1998, §4.5.1).
- **Proximity**: whether the query terms appear close together, which distinguishes a page about *climate policy* from one that mentions *climate* and *policy* in different sections. The same prototype sorted the distance between matched words into 10 bins, "ranging from a phrase match to 'not even close'" (§4.5.1).
- **Anchor text**: the words in links that point to the page. Brin and Page (1998, §2.2) argue that "anchors often provide more accurate descriptions of web pages than the pages themselves". They propagated anchor text to the target page "mostly because anchor text can help provide better quality results". Manning and colleagues (2008, §21.1.1) give the case: when their book was written, IBM's home page did not contain the word *computer* anywhere in its HTML, while links to it often did. Indexed under the page they point to, the anchor words let the page be found by the words other people use for it. Searching for `big blue` on most engines returned IBM's home page first, consistent with the company's nickname (§21.1.1). By the same mechanism, links whose words say *jaguar* and point to the car maker's home page can lift that page for a navigational `jaguar`, whatever its own text says. [[history-of-information-retrieval|A History of Information Retrieval]] tells how links became evidence.
- **Click history**: how users responded when the page was shown for this or similar queries. As [[relevance|Relevance]] explains, clicks are biased toward higher positions, so they are useful mainly as relative evidence.

### Query-independent signals

- **Link-based authority**, such as [[pagerank|PageRank]], which treats a link as an endorsement and rates a page highly if pages that are themselves highly rated link to it (Manning et al., 2008, §21.2). Croft and colleagues (2010, §7.5) note that such evidence is independent of the query and can be calculated at indexing time.
- **Quality and spam indicators** computed when the page is indexed. Ntoulas, Najork, Manasse, and Fetterly (2006) report that most of the spam pages in their sample could be detected from content features alone. Such features include unusually repetitive text and a page stuffed with popular words. Croft and colleagues (2010, §9.1.5) describe one of them: pages that compress well are much more likely to be spam, because repeated terms and phrases compress easily.
- **Freshness**, estimated from when a page was created or last substantively changed.
- **Page properties** such as language, the region it targets, and how fast and reliably its host serves it (Yang and Gerasoulis, 2013, §5.1).

The adversary shapes where ranking evidence comes from. Manning and colleagues (2008, §19.2.2) trace the first generation of spam to engines whose scores rested on term frequencies. A page that repeated *maui golf real estate* many times ranked highly for that query. Spammers soon rendered the repetitions in the background color, so that only the indexer saw them. In this page's reading, that is why so much evidence comes from outside the page. Text a page writes about itself can be written to be found, while a link from another site or a click by a searcher is harder for the page's author to fake, though links and clicks can be faked too. Manning and colleagues (2008, §21.1.1) make the anchor half of the point, crediting anchor text with "tapping the power of the community of web page authors".

Some signals matter only for certain queries. Freshness barely matters for `barack obama biography` and dominates for `best budget smartphone`, where a review from two years ago describes phones no longer sold. For a query about a news event, the most useful pages may be only hours old. Such pages have had little time to gather links and clicks, so the engine must recognize that a query has become newsworthy and rank with evidence of recency (Dong et al., 2010). Location matters for `pizza delivery` and not for `pythagorean theorem`. Yang and Gerasoulis (2013, §5.1) list both cases among the features a query classifier can supply: the region a query comes from, and whether it matches a current news topic.

## Combining the evidence with a learned model

No hand-written formula combines this many signals well across every kind of query. Web engines use [[learning-to-rank|learning to rank]]: each candidate becomes a vector of signal values, and a model trained on human relevance judgments and on behavioral data learns how to combine them. Croft and colleagues (2010, §7.6) credit the huge query logs of web engines for these techniques: they supplied training data in quantities that test collections never had.

The classical retrieval models survive inside these systems as features, and BM25 computed over fields is among the strongest of them. Yahoo released data from its engine for a public learning-to-rank competition: about 36,000 queries, 883,000 documents and 700 features in all. One of its two sets has 519 features and the other 596 (Chapelle and Chang, 2011, §1, Tables 1 and 2). The organizers describe one feature, a text-match score that combines BM25F with a term-proximity model, as "one of the most predictive features for relevance" (§4.4). Their baselines show how far that one feature goes, measured by NDCG, which rewards relevant documents near the top and scales scores so that a perfect ranking gets 1 ([[ndcg|Discounted Cumulative Gain and nDCG]]). On the test queries of the first set, the feature alone reached an NDCG of 0.73214, against 0.79013 for gradient-boosted trees trained on all the features (Table 5). [[features-for-ranking|Features for Ranking]] sorts such features by whether they depend on the query, the page or both, and shows what normalizing them within each query does.

## Why ranking runs in stages

Web ranking runs in stages. A cheap function scores all candidates, and progressively more expensive models re-rank smaller and smaller subsets (Wang, Lin, and Metzler, 2011). The final stages can include neural models that read the query and the page text together. The BERT re-ranker of Nogueira and Cho (2019) is the best-known early example. It re-scored the top 1,000 passages that BM25 retrieved for each query. The measure was MRR@10: the reciprocal of the rank of the first relevant passage within the top ten, averaged over queries and reported on a scale of 100 ([[ranked-retrieval-evaluation|Evaluating Ranked Results]]). On the MS MARCO development set the re-ranker raised it from 16.7 for BM25 alone to 36.5 with BERT Large (34.7 with BERT Base; Table 1). [[cross-encoder-reranking|Cross-Encoder Re-ranking]] treats such models, and [[multi-stage-ranking|Multi-Stage Ranking]] proves the limits a first stage sets for the later ones.

The arithmetic behind the cascade is easiest to see with numbers attached. The table below follows one query through the stages. The counts are illustrative orders of magnitude, not figures published for any engine:

| Stage | Documents considered | Cost per document |
|---|---|---|
| Pages in the index | 50,000,000,000 | none: never touched |
| Pages containing the query terms | 20,000,000 | a few postings entries |
| Candidates scored by a cheap first-stage function | 100,000 | a BM25-like sum over postings |
| Re-ranked by a learned model with hundreds of features | 300 | feature lookup and a model evaluation |
| Shown on the first page | 10 | snippet generation from the stored page |

Each stage but the last cuts the set by a factor of a hundred or more, and each spends far more per document than the stage before.

**Example (why the expensive model cannot see every match).** Suppose the expensive model takes one millisecond per document. Running it on all twenty million matching pages would take twenty million milliseconds, which is 20,000 seconds, more than five hours of computation for one query. Over the 300 survivors of the earlier stages it costs a third of a second, and that work can itself be spread across machines.

The same reasoning sets the **latency budget**. A results page expected in about 200 milliseconds might, again for illustration, divide its time like this:

| Step | Milliseconds |
|---|---|
| Network, from browser to front end and back | 60 |
| Front end: parsing, spelling, query rewriting | 10 |
| Sending the query to every index shard | 5 |
| Candidate retrieval and first-stage scoring, in parallel on each shard | 50 |
| Merging the shards' results | 5 |
| Re-ranking the top few hundred | 40 |
| Snippets from the document servers | 20 |
| Assembling the page | 10 |
| Total | 200 |

Every stage has its own slot in such a budget. A new ranking feature is judged not only by how much it improves the ranking but by whether it fits in its slot. The first-stage slot is also only as fast as the slowest shard, since the merge must wait for all of them. [[search-at-scale|Search at Scale]] treats that problem under tail latency.

## Removing copies from the results

Much of the web is copied. The same article appears on many sites, the same page is reachable at several URLs, and mirrors reproduce entire sites. Manning and colleagues (2008, §19.6) cite estimates that as many as 40 percent of web pages duplicate other pages. A results page that shows five copies of one article wastes four positions.

Engines detect exact duplicates with fingerprints, short digests of a page's content: two pages with equal fingerprints are checked and one is declared a copy (§19.6). Fingerprints miss the widespread case of pages that differ only in a few characters, such as a line giving the time of the last change. Engines detect these near-duplicates with **shingling** (Broder, Glassman, Manasse, and Zweig, 1997; Manning et al., 2008, §19.6). Each page is reduced to a sample of its overlapping word sequences, and pages that share most of their sample are treated as copies. Manning and colleagues describe the test as eliminating near-duplicates from indexing, so that much of the work is done before any query. Yang and Gerasoulis (2013, §§3.3.1, 4.4) describe the other place the work can go. Removing copies offline needs very high precision, so major engines have often removed only a small share offline and kept the rest in the live index; duplicates are then detected "among top results matching a query", and only one is shown. The trade-off is cost against risk: offline removal makes serving cheaper, and query-time removal avoids discarding a page wrongly.

The method has known limits. Croft and colleagues (2010, ch. 3, References and Further Reading, p. 70) summarize a study by Henzinger (2006) on 1.6 billion pages. Neither shingling nor a rival method, simhash, worked well for pages on the same site, because shared boilerplate makes different pages look alike. Across sites, 38 percent of the pairs that shingling declared near-duplicates were correct, against 50 percent for simhash. [[near-duplicate-detection|Near-Duplicate Detection]] covers the method in detail, and [[web-crawling|Web Crawling]] covers where it fits in gathering the collection.

## Diversifying the answer to an ambiguous query

Results are also checked against one another, not only against the query. For an ambiguous query such as `jaguar`, a ranking that places the ten most relevant pages about the car first fails every user who meant the animal. A document's usefulness depends on what the user has already seen. Manning and colleagues (2008, §8.5.1) separate relevance from *marginal* relevance: whether a document "still has distinctive usefulness" after others have been examined. Duplicates are the extreme case. [[relevance|Relevance]] treats the gap between relevance and marginal relevance. [[result-diversification|Result Diversification]] treats the methods that select each result to be both relevant and different from those already selected. Diversity also spreads the engine's bet. When the query does not say which sense is meant, a results page that shows both senses near the top loses less if the guess about the majority sense is wrong.

Carbonell and Goldstein (1998) introduced the approach as **maximal marginal relevance** (MMR). Here is the idea in one sentence: score each remaining document by its relevance minus its similarity to the documents already chosen, and pick the best. Formally, at each step MMR selects the candidate $d$ that maximizes

$$\lambda\,\mathrm{sim}_1(d, q) - (1 - \lambda) \max_{d' \in S} \mathrm{sim}_2(d, d'),$$

where $q$ is the query and $S$ is the set of documents already selected. The similarity functions $\mathrm{sim}_1$ and $\mathrm{sim}_2$ need not be the same, and $\lambda$ between 0 and 1 sets the balance between relevance and novelty. Croft and colleagues (2010, §10.2) give the same form for choosing a set of tags that are relevant without being redundant.

A small example shows the selection at work. Five candidates for `jaguar` have been retrieved: three pages about the car (car1, car2, car3) and two about the animal (cat1, cat2). Their similarities to the query, $\mathrm{sim}_1$, are 0.90, 0.85, 0.80, 0.70 and 0.60. Pages about the same sense are similar to each other ($\mathrm{sim}_2 = 0.8$) and pages about different senses are not ($\mathrm{sim}_2 = 0.1$). These numbers are invented to make the arithmetic clear. With $\lambda = 1$, MMR ignores novelty and returns car1, car2, car3: every one of the top three is about the car.

**Example (MMR with $\lambda = 0.7$).** With $\lambda = 0.7$, car1 is chosen first, as before, and the second page chosen is cat1. The table shows each step.

| Candidate | Step 1 | Step 2 | Step 3 |
|---|---|---|---|
| car1 | **0.630** | chosen | chosen |
| car2 | 0.595 | 0.355 | **0.355** |
| car3 | 0.560 | 0.320 | 0.320 |
| cat1 | 0.490 | **0.460** | chosen |
| cat2 | 0.420 | 0.390 | 0.180 |

Step by step:

1. Nothing has been selected yet, so the penalty is zero and each score is $0.7 \times \mathrm{sim}_1$. car1 wins.
2. Every remaining car page pays a penalty of $0.3 \times 0.8 = 0.24$ for its similarity to car1. The animal pages pay only $0.3 \times 0.1 = 0.03$. car2 drops to $0.595 - 0.24 = 0.355$ and cat1 to $0.49 - 0.03 = 0.46$, so cat1 is chosen.
3. cat2 is now penalized for resembling cat1 ($0.42 - 0.24 = 0.18$), and car2 takes third place.

The result, car1, cat1, car2, gives a user who meant the animal a relevant page in second place.

The balance point can be found exactly. cat1 beats car2 at step 2 when

$$0.7\lambda - 0.1(1 - \lambda) > 0.85\lambda - 0.8(1 - \lambda).$$

Moving the penalties to the left and the relevance terms to the right gives $0.8(1 - \lambda) - 0.1(1 - \lambda) > 0.85\lambda - 0.7\lambda$, that is, $0.7(1 - \lambda) > 0.15\lambda$. Expanding the left side gives $0.7 - 0.7\lambda > 0.15\lambda$, and adding $0.7\lambda$ to both sides gives $0.7 > 0.85\lambda$, so $\lambda < 0.7/0.85 = 14/17 \approx 0.82$. Above that value the second car page is relevant enough to outweigh its redundancy. In words: an animal page reaches second place whenever the weight on relevance is below about 0.82. In a real engine $\lambda$ is tuned, and the similarities come from the ranking model and from document representations rather than being assigned by hand.

## Snippets: showing why a result matched

Each result is shown with a snippet, and on the web the snippet is chosen for the query. Tombros and Sanderson (1998) found that query-biased summaries let users judge relevance more accurately and quickly than fixed summaries such as the first lines of a page. Manning and colleagues (2008, §8.8) cite the study as demonstrating the advantages of such dynamic summaries. Croft and colleagues (2010, §6.3.1) describe snippet selection as a variant of Luhn's 1958 summarizer, with the query words as the significant words. For a text document such as a news story, sentences are ranked by features such as the number of query terms they contain and the longest run of contiguous query words. Web pages are less structured, and their snippets are often taken from the page's meta description or from a web directory instead (§6.3.1, p. 216).

A query-dependent snippet needs the document text at query time. In the 2003 Google design the winners go to document servers, which must have "an online, low-latency copy of the entire Web" (Barroso et al., 2003, p. 24). Opening and scanning the original files would be far too slow. Engines keep the text in a local document store, often compressed, and generate snippets only for the few results actually shown (Turpin, Tsegay, Hawking, and Williams, 2007; Croft et al., 2010, §6.3.1). Sentence boundaries can be marked at indexing time, so that the query-time work is only choosing among them.

On the web, snippets also change what a click means. A snippet that answers the question removes the need to click at all. A query with no clicks is therefore ambiguous evidence: it may be a success, or a user who gave up. Silverstein and colleagues (1999, §3.3) faced the same uncertainty with one-query sessions.

## A results page assembled from several systems

The results pages Yang and Gerasoulis describe (2013, §4.4) are assembled from several sources besides the ranked web pages. Vertical results, such as images, news, videos and maps, come from separate specialized indexes. The engine must decide which verticals the query warrants and where to place them (Arguello, Diaz, Callan, and Crespo, 2009). Yang and Gerasoulis (2013, §4.4) describe the query being routed to such channels as well as to the web index, with the top results of each combined on one page. Advertisements are retrieved and ranked by a separate system with its own auction, in which advertisers bid on keywords and the bid is one factor in which advertisement appears (Croft et al., 2010, §6.3.2). The 2003 Google design already sent each query to an ad server in parallel with the index servers (Barroso et al., 2003, p. 24). A results page can also carry a generated summary that [[attribution-and-citation|cites retrieved pages]], which is [[retrieval-augmented-generation|retrieval-augmented generation]] applied to web search. Each of these components is itself a retrieval problem with its own index and its own ranking.

## The results page as evidence for the next query

The results page is also a measurement. The engine logs the query, the ranking, and the user's behavior: which results were clicked, how long the user stayed on a page before returning, and whether they reformulated the query. A query rewritten immediately suggests the first ranking failed. A click followed by a long visit and no further search suggests success. Such signals become ranking features. For a query and a document, the Yahoo data includes the probabilities of a click, a last click and a click followed by a long dwell (Chapelle and Chang, 2011, §4.2). It also includes the probability of a skip, in which a document is passed over for one below it. Croft and colleagues (2010, §7.5) report that clickthrough and browsing data can have a significant effect on ranking effectiveness.

These logs train the spelling corrector, the query rewriter, the intent classifiers, and the ranking model itself. They also feed controlled experiments. In an A/B test, precisely one thing is changed, and a small fraction of traffic (say 1 to 10 percent of users) is randomly sent to the variant. Measures such as clicks on the top result are then compared with those of users who see the current system (Manning et al., 2008, §8.6.3).

The loop has hazards:

- **Position bias.** Because people examine the top of a list far more often than the bottom, a model trained naively on clicks learns to keep its current top results where they are. [[learning-from-clicks|Learning from Clicks]] shows why counting clicks rewards the ranker that collected them, and how weighting each click by the chance that its position was examined corrects for it. Engines also train on judgments by people: each document in the Yahoo data was judged by a professional editor following written guidelines (Chapelle and Chang, 2011, §4.1).
- **Manipulation.** Anyone who can fake clicks or links can influence rankings. Manning and colleagues (2008, §19.2.2) call the contest between search engine optimizers and engines "an unending struggle". The research area of adversarial information retrieval has grown up around it.
- **Privacy.** Query logs record what people search for, which can be sensitive. Croft and colleagues (2010, §8.3) note the concern when logs are shared or used to build user profiles, and that anonymizing them can reduce their usefulness.

## Terms used on this page

- **Intent**: the need behind a query; in Broder's taxonomy navigational, informational or transactional.
- **Query rewriting**: changing a query before retrieval, by correction, expansion or substitution, with or without telling the user.
- **Shard**: one of the pieces into which the index is split, each holding the index for a subset of the documents.
- **Candidates**: the documents retrieved by a cheap criterion for careful ranking.
- **Query-dependent signal**: evidence about a page's match to this query, such as text match, proximity or anchor text.
- **Query-independent signal**: evidence about a page whatever the query, such as PageRank or a spam score.
- **Anchor text**: the words of a link, indexed as a description of the page the link points to.
- **Cascade**: ranking in stages, each applying a more expensive model to fewer documents.
- **Latency budget**: the division of a results page's response time among the stages that produce it.
- **Near-duplicate**: a page that differs from another only in small details; detected by methods such as shingling.
- **Maximal marginal relevance (MMR)**: selecting each result by its relevance minus its similarity to results already chosen.
- **Vertical**: a specialized index, such as images or news, whose results appear on the web results page.

## Worked problems

These problems are posed on the page's own examples: the five `jaguar` candidates, the illustrative cascade and the illustrative latency budget. The script `tools/experiments/foundations/worked_examples.py` recomputes every number.

**Problem 1 (MMR with relevance and novelty weighted equally).** Run MMR on the five `jaguar` candidates with $\lambda = 0.5$ and give the first three selections with every score.

*Solution.* The selection is car1, cat1, car2, the same as for $\lambda = 0.7$, with a wider margin at step 2. Each score is $0.5\,\mathrm{sim}_1$ minus $0.5$ times the largest similarity to a page already chosen.

| Candidate | Step 1 | Step 2 | Step 3 |
|---|---|---|---|
| car1 | **0.450** | chosen | chosen |
| car2 | 0.425 | 0.025 | **0.025** |
| car3 | 0.400 | 0.000 | 0.000 |
| cat1 | 0.350 | **0.300** | chosen |
| cat2 | 0.300 | 0.250 | $-0.100$ |

1. Nothing is selected, so each score is $0.5\,\mathrm{sim}_1$: 0.45, 0.425, 0.40, 0.35, 0.30. car1 wins.
2. The car pages pay $0.5 \times 0.8 = 0.4$ for resembling car1, and the animal pages pay $0.5 \times 0.1 = 0.05$. car2 falls to $0.425 - 0.4 = 0.025$, car3 to $0.40 - 0.4 = 0$, cat1 to $0.35 - 0.05 = 0.30$ and cat2 to $0.30 - 0.05 = 0.25$. cat1 wins, and at this $\lambda$ even cat2 is ahead of both remaining car pages.
3. The largest similarity of car2 and car3 to a chosen page is still 0.8 (to car1), so their scores do not change. cat2 now resembles cat1 and pays 0.4: $0.30 - 0.4 = -0.10$. car2 wins with 0.025.

**Problem 2 (the selection for every $\lambda$).** Find the top three that MMR returns on this example for every $\lambda$ strictly between 0 and 1.

*Solution.* There are three regimes, separated at $\lambda = 14/17 \approx 0.824$ and $\lambda = 7/8 = 0.875$:

| Range of $\lambda$ | Top three |
|---|---|
| $0 < \lambda < 14/17$ | car1, cat1, car2 |
| $14/17 < \lambda < 7/8$ | car1, car2, cat1 |
| $7/8 < \lambda < 1$ | car1, car2, car3 |

- Step 1 has no penalty, so car1, with the largest $\mathrm{sim}_1$, is first for every $\lambda > 0$.
- Step 2 is the comparison solved in the section on diversifying an ambiguous query: cat1 beats car2 exactly when $\lambda < 0.7/0.85 = 14/17$. The other two candidates never win this step. car3 has the same penalty as car2 and a lower $\mathrm{sim}_1$, and cat2 has the same penalty as cat1 and a lower $\mathrm{sim}_1$.
- Step 3 when cat1 was second: car2 and cat2 each resemble one chosen page, so each pays $0.8(1 - \lambda)$. The penalties cancel and car2 wins on relevance, $0.85 > 0.60$, for every $\lambda$. car3 has the same penalty and less relevance than car2.
- Step 3 when car2 was second: car3 pays $0.8(1 - \lambda)$ and cat1 pays $0.1(1 - \lambda)$; cat2 pays the same as cat1 with less relevance, so it never wins. car3 wins when $0.8\lambda - 0.8(1 - \lambda) > 0.7\lambda - 0.1(1 - \lambda)$, that is, $0.1\lambda > 0.7(1 - \lambda)$, so $0.8\lambda > 0.7$ and $\lambda > 7/8$.

So an animal page is in the top three for every $\lambda$ below $7/8$, and in second place for every $\lambda$ below $14/17$. At the two boundary values the scores tie and the result depends on how ties are broken. The script checks the table at every multiple of 0.01. These thresholds belong to this example's invented similarities and say nothing about the right $\lambda$ for a real engine.

**Problem 3 (what fits in the re-ranking slot).** The illustrative budget gives re-ranking 40 milliseconds for 300 documents. Find the time allowed per document. Then suppose the model takes 1 millisecond per document on one machine: find how many documents fit in the slot, and how many machines working in parallel would cover all 300.

*Solution.* The slot allows about 0.133 milliseconds per document; at 1 millisecond per document only 40 documents fit, and 8 machines are needed for 300.

- $40 / 300 \approx 0.133$ milliseconds per document.
- At 1 millisecond each, one machine scores $40/1 = 40$ documents in 40 milliseconds.
- Covering 300 documents at 40 per machine takes $300/40 = 7.5$, so 8 machines, each scoring its share at the same time.

The cascade example computed the two totals: 0.3 seconds for the 300 survivors on one machine, and $2 \times 10^{7}$ milliseconds, which is 20,000 seconds or about 5.56 hours, for all twenty million matches. Parallel hardware can close a gap of a factor of 7.5. It cannot close a gap of $2 \times 10^{7}/40 = 500{,}000$, which is why the earlier stages exist.

**Problem 4 (a new feature against the budget).** A proposed ranking feature adds 0.05 milliseconds per document to the re-ranking stage of Problem 3, which otherwise uses its slot exactly. Find the new page time if all 300 documents are still re-ranked, and the number of documents that can be re-ranked if the 40-millisecond slot is kept.

*Solution.* Re-ranking all 300 takes 55 milliseconds and the page takes 215; keeping the slot means re-ranking 218 documents instead of 300.

- The cost per document rises from $40/300 \approx 0.1333$ to $0.1833$ milliseconds, so 300 documents take $300 \times 0.1833 = 55$ milliseconds, 15 more than the slot.
- The page total becomes $200 - 40 + 55 = 215$ milliseconds.
- Within 40 milliseconds, $40 / 0.1833 \approx 218.2$, so 218 documents.

The feature therefore has two prices: its own computation, and the 82 candidates that are no longer re-ranked if the time is held. Whether it is worth having depends on whether the better ordering of 218 documents outweighs never looking at the other 82, and that is settled by measurement, with the methods of [[retrieval-evaluation|Retrieval Evaluation]].

## A short query is answered by a guess the engine hedges and checks

A two-word query cannot say what its author wants, so every stage of a web engine acts on an inference about the need and arranges to recover when the inference is wrong. Broder judged even a person's reading of intent from a logged query to be "usually a wild guess". The spelling corrector bets that the more frequent nearby form was meant, and the engine shows the correction so that a wrong bet can be undone. Silent rewrites mostly add results from a rewritten form to those of the original query, and *VA* shows why even these have to be conservative. Conjunctive retrieval bets that relevant pages contain every query word, which held for only about half of the relevant pages in TREC's topical web searches (Croft et al., 2010, §7.5). Ranking draws on evidence the user never typed, from the words other people put in links to the clicks of earlier searchers. Diversification spreads the bet across the senses of `jaguar` rather than staking the whole first screen on one. Then the log records how each bet turned out and trains the next ranking. Cost decides how much care each guess gets: in the illustrative cascade, the expensive model sees 300 pages, never the twenty million that match.

Other pages take each part further. [[search-at-scale|Search at Scale]] works out how an index too large for one machine is divided into shards, replicated, cached and tiered, how it is kept fresh, and how a query is answered when the merge must wait for the slowest shard. [[multi-stage-ranking|Multi-Stage Ranking]] proves what a first stage's recall limits for the stages after it. [[learning-to-rank|Learning to Rank]] and [[features-for-ranking|Features for Ranking]] build the learned combination of evidence, and [[learning-from-clicks|Learning from Clicks]] derives how clicks can train it without rewarding the ranker that collected them. [[result-diversification|Result Diversification]] proves the properties of maximal marginal relevance and its successors, [[spelling-correction|Spelling Correction and Phonetic Matching]] builds the correctors, and [[near-duplicate-detection|Near-Duplicate Detection]] proves the MinHash theorem that makes shingling cheap.

## References

- Arguello, J., Diaz, F., Callan, J., and Crespo, J.-F. (2009). Sources of evidence for vertical selection. In *Proceedings of SIGIR 2009*, 315–322. Not read for this page.
- Barroso, L. A., Dean, J., and Hölzle, U. (2003). Web search for a planet: The Google cluster architecture. *IEEE Micro*, 23(2), 22–28.
- Brin, S., and Page, L. (1998). The anatomy of a large-scale hypertextual Web search engine. *Computer Networks and ISDN Systems*, 30(1–7), 107–117.
- Broder, A. (2002). A taxonomy of web search. *SIGIR Forum*, 36(2), 3–10.
- Broder, A. Z., Glassman, S. C., Manasse, M. S., and Zweig, G. (1997). Syntactic clustering of the Web. *Computer Networks and ISDN Systems*, 29(8–13), 1157–1166. Cited from Manning et al. (2008, §§19.6–19.7); not read for this page.
- Carbonell, J., and Goldstein, J. (1998). The use of MMR, diversity-based reranking for reordering documents and producing summaries. In *Proceedings of SIGIR 1998*, 335–336. Cited from Croft et al. (2010, §10.2) and Manning et al. (2008, §8.5.1); not read for this page.
- Chapelle, O., and Chang, Y. (2011). Yahoo! Learning to Rank Challenge overview. In *Proceedings of the Learning to Rank Challenge*, PMLR 14, 1–24.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §§6.2–6.3, 7.5–7.6, 8.3, 9.1.5, 10.2 and the further reading of chapter 3. Addison-Wesley. Cited from the authors' PDF edition.
- Cucerzan, S., and Brill, E. (2004). Spelling correction as an iterative process that exploits the collective knowledge of web users. In *Proceedings of EMNLP 2004*, 293–300.
- Dong, A., Chang, Y., Zheng, Z., Mishne, G., Bai, J., Zhang, R., Buchner, K., Liao, C., and Diaz, F. (2010). Towards recency ranking in web search. In *Proceedings of WSDM 2010*, 11–20. Cited from Chapelle and Chang (2011, §4.2); not read for this page.
- Jones, R., Rey, B., Madani, O., and Greiner, W. (2006). Generating query substitutions. In *Proceedings of WWW 2006*, 387–396. Cited from Croft et al. (2010, §6.3.2); not read for this page.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §§7.1–7.2, 8.5–8.8 and chapters 19 and 21. Cambridge University Press. Cited from the online edition (2009).
- Nogueira, R., and Cho, K. (2019). Passage re-ranking with BERT. arXiv:1901.04085.
- Ntoulas, A., Najork, M., Manasse, M., and Fetterly, D. (2006). Detecting spam web pages through content analysis. In *Proceedings of WWW 2006*, 83–92. Abstract only read; method cited from Croft et al. (2010, §9.1.5).
- Rose, D. E., and Levinson, D. (2004). Understanding user goals in web search. In *Proceedings of WWW 2004*, 13–19. Not read for this page.
- Silverstein, C., Marais, H., Henzinger, M., and Moricz, M. (1999). Analysis of a very large web search engine query log. *SIGIR Forum*, 33(1), 6–12.
- Spink, A., Wolfram, D., Jansen, B. J., and Saracevic, T. (2001). Searching the web: The public and their queries. *Journal of the American Society for Information Science and Technology*, 52(3), 226–234. Not read for this page.
- Tombros, A., and Sanderson, M. (1998). Advantages of query biased summaries in information retrieval. In *Proceedings of SIGIR 1998*, 2–10. Cited from Manning et al. (2008, §8.8); not read for this page.
- Turpin, A., Tsegay, Y., Hawking, D., and Williams, H. E. (2007). Fast generation of result snippets in web search. In *Proceedings of SIGIR 2007*, 127–134. Cited from Manning et al. (2008, §8.8); not read for this page.
- Wang, L., Lin, J., and Metzler, D. (2011). A cascade ranking model for efficient ranked retrieval. In *Proceedings of SIGIR 2011*, 105–114. Abstract only read.
- Yang, T., and Gerasoulis, A. (2013). Web search engines: Practice and experience. Authors' preprint, sites.cs.ucsb.edu/~tyang/papers/2013bookchapter.pdf, whose section numbers this page follows. Also published as ch. 51 of *Computing Handbook*, 3rd ed., Vol. 1 (Chapman & Hall/CRC, 2014); publisher's listing not checked.
