---
title: Stop Words
summary: The very common words an indexer may leave out, and what leaving them out saves and costs. Why the commonest words say little about a document, from Luhn's frequency cut-off to the published lists of van Rijsbergen, Fox and SMART; lists built from a collection's own counts, and domain stop words such as Reuters' *said*; the savings on Reuters-21578 and Reuters-RCV1, larger in a positional index; the queries that removal destroys; why compression, term weighting and early termination shrank the gain; keeping common words at query time or as word pairs; and what neural rankers do with function words. Five worked problems.
tags: information retrieval, text processing, stop words
parent: text-processing-and-indexing
---

A stop list of very common words shrinks an index in its postings, not its dictionary, and more in a positional index than in a nonpositional one. On the 10,788 Reuters-21578 stories, Lucene's 33-word list removes 26.2 percent of the tokens and 14.3 percent of document postings; on Reuters-RCV1, 30 words remove 32.0 and 14.0 percent. The losses are permanent: *to be or not to be* disappears, and under NLTK's list *flights to London* and *flights from London* become one query. Compression and term weighting, the article argues, now give most of the gain without the loss: on Cranfield, BM25's mean average precision was 0.307 with Lucene's list removed, 0.306 with it kept. Practice moved to short lists or none. Limits: uncompressed savings on two newswire collections; one ranking measurement.

Some words are too common to tell one document from another. When [[search-engine-architecture|The Architecture of a Search Engine]] turned four sentences about the Arctic into index terms, it dropped eight words before indexing anything: *a*, *and*, *as*, *in*, *is*, *of*, *the* and *their*. Words like these head the frequency ranking that [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]] measures. In the 10,788 Reuters-21578 news stories, the 25 most frequent terms make up 32.3 percent of the 1,330,267 tokens, so leaving such words out shrinks an index considerably. The same habit has costs. Under a typical English stop list, the query `to be or not to be` disappears entirely. The band *The Who* becomes the single word `who`, which many lists also contain. *Flights to London* and *flights from London* become the same query, and *vitamin A* loses its letter. Whether savings like these justify failures like those depends on what else a search system has for coping with common words, and that has changed a great deal since the first lists were drawn up.

**Stop words** are extremely common words that seem to be of little value in selecting the documents a user needs, and that are therefore left out of an index's vocabulary entirely; the list of them is a **stop list** (Manning, Raghavan and Schütze, 2008, §2.2.2, p. 27). Most are function words, the articles, prepositions, conjunctions, pronouns and auxiliary verbs that "have little meaning apart from other words" (Croft, Metzler and Strohman, 2010, §4.3.3, p. 90). They matter for two reasons that pull against each other: no other words account for so much of an index, and some queries depend on nothing else. Two of the failures above, *to be or not to be* and *flights to London*, are Manning, Raghavan and Schütze's own examples (p. 27), and Croft, Metzler and Strohman give *to be or not to be* and *down under* (§2.3.2, p. 20). *The Who*, *flights from London* and *vitamin A* are added here.

This page assumes [[tokenization|Tokenization]], which produces the tokens a stop list is checked against, and the frequency distribution that [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]] states and fits. It is the home of stop lists and of the trade between what they save and what they destroy. It follows Manning, Raghavan and Schütze (2008, §2.2.2, p. 27, and §5.1, pp. 86–90) and Croft, Metzler and Strohman (2010, §4.3.3, pp. 90–91, and §6.2.1, p. 190), with Luhn (1958) for the origin of the idea.

## Why the commonest words say little about a document

A term helps retrieval when its presence separates documents about something from documents that are not. *The* occurs in 6,951 of the 10,788 Reuters-21578 stories, 64 percent of them, so knowing that a story contains *the* says almost nothing about what the story is about. Croft, Metzler and Strohman (2010, §4.3.3, p. 90) name the two properties that set such words apart. They are extremely common, so recording them takes a lot of space. And because of both their commonness and their function, they rarely indicate anything about relevance on their own. That second property comes with a condition that the rest of this page keeps meeting: it holds when the system is "considering individual words in the retrieval process and not phrases".

How much of a text such words account for follows from Zipf's law, which [[term-statistics|Term Statistics]] states: the collection frequency of the $i$th most frequent term is roughly proportional to $1/i$. If that held exactly over a vocabulary of $M$ terms, the $k$ most frequent terms would carry a share $H_k/H_M$ of all tokens, where $H_k = 1 + \tfrac12 + \cdots + \tfrac1k$ is the $k$th harmonic number. For the round vocabulary of 400,000 terms that Manning, Raghavan and Schütze (2008, Table 4.2, p. 70) use for Reuters-RCV1, $H_{400{,}000} = 13.476$. The 25 most frequent terms would then carry $H_{25}/H_{400{,}000} = 3.816/13.476 = 28.3$ percent of the tokens, and the 30 most frequent $3.995/13.476 = 29.6$ percent (this page's arithmetic, to three decimals). Under that idealized law, a few dozen words account for more than a quarter of everything a positional index records.

A real collection behaves much the same. In Reuters-21578, tokenized as in Term Statistics (lowercased runs of letters), the 25 most frequent of 29,187 terms make up 32.3 percent of the 1,330,267 tokens. The figure shows the 30 most frequent, marked by whether two widely used stop lists contain them:

- the 33-word English list of the Lucene search library, which this site's own search also uses (`STOP` in `app/search.py`);
- the 198-word English list distributed with NLTK.

{{figure: top-terms.svg | The 30 most frequent terms of Reuters-21578 as a share of all tokens, marked by stop list. Solid bars are on Lucene's 33-word list and NLTK's 198-word list, hatched bars on NLTK's list only, and dotted bars on neither. Function words such as the, of, and to lead, but notice the dotted bars: 11 of the top 30, including said, mln, vs, dlrs, pct, and cts, are on neither list, and lt, s, and u are fragments rather than words.}}

Three kinds of term crowd the top of the Reuters ranking:

- **Function words**, which every general stop list contains.
- **The house vocabulary of a financial newswire**: *said*, *mln* (million), *vs* (versus, in tables of results), *dlrs* (dollars), *pct* (percent), *cts* (cents), *shr* (share), and *net*.
- **Fragments created by earlier stages**: `s` from possessives and from *U.S.*, `u` from *U.S.*, and `lt` from an undecoded markup entity, described in [[document-delineation|From Bytes to Documents]].

**Example (a stop word on no list).** In Reuters, *said* behaves as a stop word in every sense that matters: it occurs in 63 percent of the stories, nearly as many as *the* (64 percent), and says almost nothing about any one story. Neither Lucene's list nor NLTK's contains it. Whether a word carries information is a property of the collection as much as of the language.

The same ranking is therefore a diagnostic of the whole pipeline as well as the raw material for a stop list: the newswire's jargon and the fragments `lt` and `s` show up in it before they show up anywhere else.

## From Luhn's frequency cut-off to published stop lists

Luhn (1958) described a program for the IBM 704 that chose sentences from a technical article to serve as its abstract. He proposed that how often a word occurs in an article measures its significance (p. 159), and the proposal fails at once at the top of the ranking: many of the most frequent words of an article are words "too common to have the type of significance being sought", and counting them would add "noise" (p. 160). Luhn offered two remedies. One compares the words of the text with a stored common-word list. The other, which he called simpler, sets a high-frequency cut-off by statistical methods, together with a lower cut-off, so that only a middle band of frequencies is taken to indicate significance (p. 160). His program used the first: common words "such as pronouns, prepositions, and articles" were deleted by a table-lookup routine (p. 162). In his first example, a 2,326-word article from *Scientific American*, 170 of the 741 different words were common words (Exhibit 1, p. 163).

Luhn also noted a case where the two remedies part. A word that is not a common word can still be frequent enough in one text to fall beyond the cut-off, and its place there, he wrote, would indicate its loss of discriminating power; the example he suggests is the word *cell* in an article on biology (p. 160). A list fixed in advance would keep such a word, and a cut-off computed from the text removes it.

Van Rijsbergen (1979, chapter 2) describes removing high-frequency words with a stop list as "one way of implementing Luhn's upper cut-off". His Table 2.1 gives "a portion of such a list", 250 words, and he says that removal can reduce "the size of the total document file" by between 30 and 50 per cent; he gives no measurement. The list includes *not*, *who*, *from*, *can*, *may* and *will*, words that several queries below depend on.

Fox (1989) found the lists in use departing from that frequency criterion. He observed that stop lists were supposed to contain only the most frequent words, yet in practice they had tended to include infrequent words and leave out many frequent ones, apparently because their compilers had not consulted empirical studies of word frequency, and in the second case also because many frequent words might still be important as index terms. He rebuilt a list from counts. From the 278 words that occur more than 300 times in the 1,014,000-word Brown corpus, he removed 32 as too important as potential index terms, added 26 that he expected to be very frequent in certain kinds of text, and added 149 more because the finite-state filter the list was meant for could remove them "at almost no cost". The result has 421 words. By this page's count, 175 of the 421 were chosen for reasons other than their frequency in the Brown corpus: even a list built from counts is shaped by judgment and by the machinery that applies it.

The SMART retrieval system's English list, which Lewis, Yang, Rose and Li (2004, §7, pp. 386–387) trace to the SMART system (Salton, 1971), is longer still. The copy they distribute as Online Appendix 11 with Reuters-RCV1, and whose words they removed in preparing the collection's benchmark document vectors, has 571 lines and 570 distinct words, since *would* appears twice. It contains *said* and *says*, which a list built for news would want, alongside words such as *appreciate*, *unfortunately* and *value*.

## Building a stop list for a collection

The procedure that Manning, Raghavan and Schütze (2008, §2.2.2, p. 27) call the general strategy follows Luhn's frequency criterion and adds a person:

1. Count the collection frequency of every term, the total number of times it occurs in the collection.
2. Sort the terms by that frequency and take the most frequent ones.
3. Filter the candidates by hand for their meaning in the domain of the documents being indexed.

Croft, Metzler and Strohman (2010, §4.3.3, p. 91) explain why the hand-filtering step is there: taking simply the top $n$ words, 50 for example, can put words on the list that matter for some queries. More often, they report, a standard list is used, or a list of frequent words and standard stop words is edited by hand to remove words that may be significant in the application. A list can also be specific to one field of a document: they suggest *click*, *here* and *privacy* as reasonable stop words for the anchor text of links.

Frequency is not the only possible criterion. Lo, He and Ounis (2005) compared four ways of ranking candidates, all inspired by Zipf's law: by term frequency, normalized term frequency, inverse document frequency and normalized inverse document frequency (§2), with a method of their own that samples terms and scores how informative each is by Kullback–Leibler divergence (§3). Their control was the list from Fox's 1992 chapter on lexical analysis, which they call the classical list, and their test was average precision on four TREC collections (§4). The frequency-based lists were reliable but costly to compute. The sampling method was far cheaper, and in the authors' summary comparable in effectiveness (§6), though on its own it scored below the classical list on two of the four collections, WT10G (0.1900 against 0.2000) and DOTGOV (0.1180 against 0.1223) (Table 7). Their clearest gain came from merging: the classical list combined with the best list derived by normalized IDF scored higher than the classical list alone on all four collections, and the difference was significant at the 0.05 level on two of them, WT2G (0.2712 against 0.2569) and WT10G (0.2109 against 0.2000) (Table 9). On the Web collections the derived lists added *http*, *html* and *web* (§5.1, Table 6).

A stop list is also specific to a language. An English list contains English words, so applied to French or German text it leaves their articles and prepositions in place; each language needs its own counts and its own review.

### Domain-specific stop words

General lists go wrong in specialized collections in both directions, and the cases below point the same way: the collection, not the language, decides which words are empty.

- **Missing stop words.** Reuters' *said* occurs in 63 percent of the stories and is on neither general list. Luhn's *cell* can be frequent enough in an article on biology to lose its discriminating power. Lo, He and Ounis found *http*, *html* and *web* empty in Web collections, and Croft, Metzler and Strohman single out *click* and *here* in anchor text.
- **Wrongly listed words.** General lists contain words that matter in some domains. Legal text distinguishes *may* from *shall*, as described in [[search-in-professional-domains|Search in Professional Domains]], and van Rijsbergen's list contains *may*. In a collection about information technology, *IT* is not the pronoun *it*, which Lucene's list contains, and once case is folded the two are one token.

A stop list for a specialized collection is therefore derived from that collection's own counts and reviewed by someone who knows the domain, which is the general strategy of Manning, Raghavan and Schütze with its hand-filtering step taken seriously.

## What removal saves, and in which index

Removing stop words at indexing time has three benefits that Croft, Metzler and Strohman (2010, §4.3.3, p. 90) list: it decreases index size, increases retrieval efficiency, and in their judgment generally improves retrieval effectiveness. Each has a mechanism.

- **A smaller index.** The postings lists of the most frequent terms are the longest, so dropping a few dozen terms removes a disproportionate share of the postings.
- **Faster queries.** A query containing *the* would otherwise have to read and merge one of the longest lists in the index. The same length is why a postings cache with a fixed memory budget weighs each list's use against its size, as [[caching-in-search-engines|Caching in Search Engines]] shows.
- **Less noise in ranking.** Without weighting, a match on a function word would add as much to a document's score as a match on a content word.

How large the first saving is depends on what the index stores. In a [[phrase-queries|positional index]], every occurrence of every term is a posting, so a stop list saves the share of tokens it covers. In an index with one posting per document, it saves the share of document postings: the sum of the listed terms' document frequencies.

**Example (which index shrinks more).** For each of the four stop lists measured below, the positional index of Reuters-21578 shrinks by a larger share than the index with one posting per document. The most frequent words occur many times in each document that contains them, and a positional index pays for every occurrence. *The* averages ten occurrences per story that contains it (9.97), so removing it deletes ten positional postings for each document posting. Problem 2 states the condition in general: removing a term saves a larger share of the positional index exactly when the term occurs more often per document that contains it than the collection as a whole does per document posting.

The table gives the savings on Reuters-21578 for the two published lists and for lists of the same lengths made of the collection's most frequent terms:

| Stop list | Tokens removed | Document postings removed |
|---|---|---|
| Lucene, 33 words | 26.2% | 14.3% |
| NLTK, 198 words | 34.3% | 23.2% |
| The 33 most frequent terms | 35.8% | 19.1% |
| The 198 most frequent terms | 57.2% | 42.8% |

{{figure: stoplist-savings.svg | Share of tokens (solid line) and of document postings (dashed line) removed by a stop list made of the k most frequent terms of Reuters-21578, for k from 1 to 1,000 on a logarithmic axis. The circles and squares mark Lucene's 33-word list and NLTK's 198-word list. Notice that the solid line stays above the dashed one at every size, and that both published lists sit below the curves: they save less than frequency-derived lists of the same size because they contain words that are rare in this collection.}}

The positional saving is close to twice the document-level saving for the short lists: 26.2 against 14.3 percent for Lucene's list, 35.8 against 19.1 for the 33 most frequent terms. The published lists save less than the frequency-derived lists of the same length because they were not built from this collection. Only 146 of NLTK's 198 entries ever appear as tokens. Some, such as *wasn't*, contain an apostrophe that this tokenizer splits on. Others, such as *yourselves*, are rare in news. Three of Lucene's own 33 words rank only 273rd, 407th and 705th in Reuters, while the newswire's own frequent terms, such as *said* and *mln*, are on neither list. The numbers are computed by `tools/experiments/textproc/stopwords.py`.

### The same measurement on Reuters-RCV1

Reuters-21578 is small. Manning, Raghavan and Schütze (2008, §5.1, Table 5.1, p. 87) report the same kind of measurement for Reuters-RCV1, a collection of about 800,000 newswire stories. Each line of their table adds one preprocessing step to the line above it, except that the two stop-list lines both start from the case-folding line. Its counts are:

| Step | Distinct terms | Nonpositional postings | Tokens |
|---|---|---|---|
| Unfiltered | 484,494 | 109,971,179 | 197,879,290 |
| No numbers | 473,723 | 100,680,242 | 179,158,204 |
| Case folding | 391,523 | 96,969,056 | 179,158,204 |
| 30 stop words | 391,493 | 83,390,443 | 121,857,825 |
| 150 stop words | 391,373 | 67,001,847 | 94,516,599 |
| Stemming | 322,383 | 63,812,300 | 94,516,599 |

The number of tokens is the number of position entries in a positional index, and the number of nonpositional postings is the size of an index with one posting per document. The reductions below are recomputed from those counts to one decimal place by `tools/experiments/textproc/stopwords.py`. The table itself prints whole percentages, and each of its figures is within one point of the value here.

| Step, measured from | Terms | Nonpositional postings | Tokens |
|---|---|---|---|
| Case folding, from no numbers | 17.4% | 3.7% | 0.0% |
| 30 stop words, from case folding | 0.0% | 14.0% | 32.0% |
| 150 stop words, from case folding | 0.0% | 30.9% | 47.2% |
| Stemming, from 150 stop words | 17.6% | 4.8% | 0.0% |

Three things can be read from the two tables.

- **A stop list hardly changes the dictionary.** On Reuters-RCV1, removing 30 words removes 30 of 391,523 terms, and removing 150 removes 150. All of the saving is in the postings.
- **The saving is larger in a positional index**, as on Reuters-21578: 32.0 percent of the tokens against 14.0 percent of the nonpositional postings for the 30 words, and 47.2 against 30.9 percent for the 150.
- **Thirty words are about thirty percent of the text.** Manning, Raghavan and Schütze (2008, §5.1, p. 86) call this the rule of 30: the 30 most common words account for 30 percent of the tokens in written text, "31% in the table". Their counts give 32.0. On Reuters-21578 the 30 most frequent terms are 34.6 percent of the tokens, and an exact Zipf law over 400,000 terms gives $H_{30}/H_{400{,}000} = 29.6$ percent.

Case folding and stemming do the opposite of a stop list. On Reuters-RCV1 each removes about 17 percent of the terms and only a few percent of the postings, since merging two terms merges two postings only in the documents that contain both. They are the subjects of [[token-normalization|Token Normalization]] and [[stemming-and-lemmatization|Stemming and Lemmatization]].

Manning, Raghavan and Schütze's §5.1 adds a caution that the rest of this page develops. A stop list of 150 words cuts the postings by a quarter or more, but "this size reduction does not carry over to the size of the compressed index", because the postings lists of frequent words need only a few bits per posting after compression (Manning, Raghavan and Schütze, 2008, §5.1, p. 86).

## What removal costs

The costs of a stop list are the queries in which function words carry the meaning. Manning, Raghavan and Schütze (2008, §2.2.2, p. 27) give the main kinds: the phrase query `"President of the United States"`, which contains two stop words and is more precise than *President* AND `"United States"`; *flights to London*, whose meaning is likely lost if *to* is removed; Vannevar Bush's article *As We May Think*, which becomes a search for *think* if its first three words are removed; and song titles and verse made entirely of words commonly on stop lists, such as *To be or not to be* and *Let It Be*. The failures fall into three groups:

- **Phrases and names**: *The Who*, *Let It Be*, *President of the United States*, *To be or not to be*.
- **Relations**: *flights to London* against *flights from London*, *with* against *without* in a [[enterprise-personal-and-product-search|product search]].
- **Words that are stop words in one sense and content words in another**: *can* (a container), *will* (a legal document), *US* (the country), *IT* (the field), *vitamin A*.

What survives depends on the list.

**Example (a short list and a long one).** *The Who* and the pair of flight queries keep their meaning under Lucene's list but lose it under NLTK's, because Lucene's short list contains neither *who* nor *from*. The table gives what each list leaves of six queries, as computed by `tools/experiments/textproc/stopwords.py`:

| Query | After Lucene's 33 words | After NLTK's 198 words |
|---|---|---|
| to be or not to be | (nothing) | (nothing) |
| the who | who | (nothing) |
| flights to london | flights london | flights london |
| flights from london | flights from london | flights london |
| vitamin a | vitamin | vitamin |
| let it be | let | let |

With the short list, *The Who* survives as one word and the two flight queries stay distinct. The longer list loses both. Neither list can save *to be or not to be*.

These losses are permanent for that index. A word removed at indexing time cannot be recovered at query time, because the index no longer records where it occurred. No later improvement in query processing or ranking can restore the phrase *to be or not to be* to an index that discarded every word in it. The only remedy is to rebuild the index from the original text, if it was kept. Croft, Metzler and Strohman (2010, §4.3.3, p. 90) name the consequence from the user's side: removing stop words "can cause perfectly valid queries to return no results".

## Why the gain from removal shrank

The costs of a stop list are permanent, and they have not changed. What changed is the gain. Manning, Raghavan and Schütze (2008, §2.2.2, p. 27) describe the trend in information retrieval systems as a sequence:

1. quite large stop lists of 200 to 300 terms;
2. very small lists of 7 to 12 terms;
3. no stop list at all.

Web search engines, they add, generally do not use stop lists. They point to three developments that let a system cope with common words without removing them (§2.2.2, p. 27). Each reduces what removal gains and leaves its costs where they were:

- **Compression.** The postings lists of frequent terms consist of very small gaps between document numbers, which [[index-compression|Index Compression]] stores in very few bits (§5.3). The long lists of common words therefore cost much less space than their length suggests.
- **Term weighting.** Weighting schemes such as [[tf-idf|TF-IDF]] and [[okapi-bm25|BM25]] give terms that occur in most documents very low weights (§6.2.1, p. 117). In the standard form $\log(N/\mathit{df})$, where $N$ is the number of documents and $\mathit{df}$ the number that contain the term, a term occurring in every document has an inverse document frequency of exactly zero. The treatment differs between formulas. In the form $\log\big((N - \mathit{df} + 0.5)/(\mathit{df} + 0.5)\big)$ the fraction falls below 1, and the weight below zero, exactly when $\mathit{df} > N/2$, as [[okapi-bm25|Okapi BM25]] shows; Lucene avoids this by adding 1 inside the logarithm. Weighting removes the noise in ranking without discarding the words.
- **Early termination.** With postings sorted by their contribution to the score, a system can stop scanning a list once the remaining weights are small, so common words "do not cause a large additional processing cost for the average query" even though their lists are very long (§2.2.2, p. 27, and §7.1.5). [[search-at-scale|Search at Scale]] describes such techniques, including one in which almost all postings of the common word *tree* in the query *eucalyptus tree* are skipped.

Their conclusion is that for most modern systems the additional cost of including stop words "is not that big", in index size or in query time (p. 27). Croft, Metzler and Strohman (2010, §2.3.2, p. 20) are more favorable to removal: depending on the retrieval model, removing these words "usually has no impact" on effectiveness "and may even improve it somewhat". The two textbooks agree on the costs; they weigh the remaining gain differently. Manning, Raghavan and Schütze (§5.1, p. 87) also place stop-word removal, with case folding and stemming, among the forms of lossy compression: methods that discard information, which make sense when the lost information is unlikely ever to be used.

Open-source search libraries are consistent with the shift. In Lucene 10.0.0 the English analyzer's default list has 33 words (`ENGLISH_STOP_WORDS_SET` in `EnglishAnalyzer`), the same 33 that this site's search uses. Elasticsearch's standard analyzer applies no stop list unless one is configured: its `stopwords` parameter "Defaults to `_none_`" (Elastic, standard analyzer reference, accessed 20 December 2026).

### The weighting argument on Reuters

The weighting argument can be checked directly on Reuters-21578. Here $N = 10{,}788$ is the number of stories, $\mathit{df}$ is a term's document frequency, and the logarithms are base 10.

**Example (a small weight is not zero).** *The* is one of the most widespread words in Reuters, yet its inverse document frequency does not reach zero. A term's weight is zero only if it occurs in every document, and 3,837 Reuters stories, about a third, never use *the*. Its weight is $\log_{10}(10{,}788/6{,}951) = 0.191$, small but not zero:

| Term | Document frequency | $\log_{10}(N/\mathit{df})$ |
|---|---|---|
| of | 7,622 | 0.151 |
| the | 6,951 | 0.191 |
| said | 6,784 | 0.201 |
| not | 2,480 | 0.638 |
| oil | 1,038 | 1.017 |
| wheat | 327 | 1.518 |
| cocoa | 78 | 2.141 |

Most of the stories without *the* are short tables of company results (median length 29 words), such as `Shr 14 cts vs nine cts`; 2,623 of the 3,837 contain the string *vs*. Even so, weighting has already done most of what removal would:

- A match on *cocoa* is worth about eleven times a match on *the* (2.141 against 0.191).
- *Said* is weighted like a stop word without being on either list.
- *Not*, on both lists, carries more than three times the weight of *the*. Removing it would discard a word whose presence can reverse the meaning of a query.

Weighting does by degrees, and separately for each collection, what a general stop list does all at once and for every collection: *said* is light in Reuters because Reuters uses it, not because anyone listed it.

### The effect on ranking, measured once

The savings above are in space. The effect of a stop list on the quality of a ranking has been measured on this site once, in the experiments of the evaluation articles; the scripts behind this article do not measure it. The collection is Cranfield, 1,400 abstracts with 225 queries and relevance judgments. Two runs rank with [[okapi-bm25|BM25]] after Porter stemming. One removes Lucene's 33 words from documents and queries, and the other keeps them. Mean average precision, defined in [[mean-average-precision|Mean Average Precision]], is 0.307 with the words removed and 0.306 with them kept (the table of systems in [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]]). [[significance-testing|Comparing Systems with Significance Tests]] cites that difference of 0.001, not significant even on all 225 queries.

This is one collection, one ranking function and one short list, so it is an observation and not a general result. It agrees with the weighting argument: a ranking function that already gives the listed words small weights loses or gains almost nothing when they are removed. The figures are quoted from those articles and were not recomputed for this one.

## Keeping stop words without paying for them

Once compression and weighting have made common words cheap, the question becomes how to keep them available for the queries that need them while ordinary queries ignore them. Croft, Metzler and Strohman (2010, §4.3.3, p. 91) give the principle: if storage allows, it is best to index all words, since stop words "can always be removed from queries"; if space forces removal, "as few as possible should be removed in order to maintain maximum flexibility". Four techniques follow from it.

- **Remove stop words at query time, not at indexing time.** The index keeps every word. Ordinary queries ignore stop words, while phrase queries, or words marked with an operator, keep them; Croft, Metzler and Strohman (§4.3.3, p. 91, and §6.2.1, p. 190) mention systems that remove stop words from a query unless the word is preceded by a plus sign. The decision can then be made per query, and changed later without rebuilding the index. The rescue depends on searchers using the operators: in a sample of web queries they cite, about 1.5 percent used quotes and fewer than 0.5 percent a plus sign (§6.2.1, note 4, p. 190).
- **Use a shorter list for documents than for queries.** Search applications may stop only a very small list, "perhaps just containing 'the'", when processing documents, and use a longer list for the default processing of queries (Croft, Metzler and Strohman, 2010, §2.3.2, p. 20).
- **Index common-word pairs.** A word pair that contains a stop word, such as *the who* or *to be*, can be indexed as a single term in addition to its parts. The pairs add terms and postings to the index, but each is much rarer than its stop word alone, so phrase queries containing one are answered from a short list. Lucene's `CommonGramsFilter` implements this: it constructs "bigrams for frequently occurring terms while indexing", and single terms "are still indexed too".
- **Rely on weighting.** Keep stop words in both the index and the query, and let low weights make them nearly irrelevant to ranking, except when they distinguish one phrase from another. Manning, Raghavan and Schütze (2008, §7.1.2, p. 138) describe a query-time version: a system may traverse only the postings of terms whose IDF exceeds a threshold, so that "low-idf terms are treated as stop words"; on the query *catcher in the rye*, only *catcher* and *rye* are read.

This site's engine takes a middle route. Its 33 stop words are not index terms, but their positions are kept in a separate table that only phrase matching reads, so the phrase `"rate of change"` checks the *of* between its index terms. A query made only of stop words still finds nothing, because it has no index term to look up (`STOP`, `stop_positions` and `_phrase_ok` in `app/search.py`; [[how-this-search-works|How This Search Works]] traces both cases).

For a small index, removing a short stop list remains a reasonable simplification, provided it is applied identically to documents and queries and its effect on phrase queries is understood. For anything larger or longer-lived, keeping the words leaves the decision to query time, where it can still be changed.

## Stop words in neural ranking

Neural ranking models give a further reason to keep function words, because they read a query as a sentence. Dai and Callan (2019) fine-tuned BERT to re-rank the top 100 documents of a bag-of-words run on Robust04, a news collection of about 500,000 documents with 249 queries, each in a short keyword form (the title) and a longer natural-language form (the description) (§4). BERT was fine-tuned and evaluated with five-fold cross-validation, and all runs report nDCG@20 (§4, Table 3):

| Query form | SDM (Indri's sequential dependency model) | BERT-MaxP |
|---|---|---|
| Title | 0.427 | 0.469 |
| Description | 0.404 | 0.529 |
| Description, stop words and punctuation removed | 0.427 | 0.503 |

The baselines already applied standard stop-word removal and stemming, while BERT read raw text (§4); the keyword versions remove stop words and punctuation from the query text itself, by a list the paper does not give (§5.2). SDM, which weights words by term frequencies alone (§5.2), did worse on the longer queries and recovered when they were cut to their keywords. BERT did better on the longer queries and lost part of that gain when the same words were removed. The authors' reading is that stop words and punctuation "do not define the information need" but "build the structures in a language", which BERT captures (§5.2). Their attention example shows the mechanism they propose: for the query *Where are wind power installations located?* and the sentence *There were 1,200 wind power installations in Germany*, the document word *in* receives the strongest attention from the query word *where* (§5.1, Figure 2). The comparison has limits. It is one news collection; the keyword versions remove stop words and punctuation together, so the table does not separate the two; Table 3 reports no significance tests; the baselines' own stop-word removal means the SDM column does not isolate a stop list's effect; and the same table finds that BERT did not use the negative conditions in the narratives, the longest form of the queries, since removing them did not hurt (§5.2). Keeping *not* can help only a model that uses negation, and in this experiment BERT did not use the negative conditions it was given.

Many systems retrieve candidates with a classical model and re-rank them with a neural one, as [[cross-encoder-reranking|Cross-Encoder Re-ranking]] describes. In such a system the second stage must see the original text with its stop words, taken from a document store if necessary, even if the first-stage index drops them or gives them little weight.

A learned first stage can make the stop-list decision text by text instead of once for the language. On Cranfield query 185, *experimental studies on panel flutter*, a pretrained SPLADE model gives the word *on* weight zero while keeping the content words, as [[learned-sparse-retrieval|Learned Sparse Retrieval]] shows.

## Where stop-word removal fits in the pipeline

Stop-word removal takes the tokens produced by [[tokenization|Tokenization]], and its position relative to the other steps of analysis matters:

- Checking tokens against the list after [[token-normalization|case folding]] lets *The* and *the* match the same list entry.
- Checking them before [[stemming-and-lemmatization|stemming]] avoids comparing the list against stems, which may not resemble the words on it. If stemming runs first, the stop list must be stemmed too.

Whichever order is chosen, it must be the same for documents and queries.

## Terms used on this page

- **Stop word**: a very common word left out of an index's vocabulary, or ignored in a query.
- **Stop list**: the list of stop words a system removes.
- **Function word**: a word with little meaning apart from other words, such as an article, preposition or conjunction.
- **Collection frequency**: the number of times a term occurs in the whole collection.
- **Document frequency**: the number of documents that contain a term.
- **Positional index**: an index that records every position at which each term occurs, one posting per token.
- **Nonpositional (document) posting**: one entry per term and document that contains it.
- **Inverse document frequency (IDF)**: a weight that falls as a term's document frequency rises, here $\log_{10}(N/\mathit{df})$.
- **Common-word pair**: a pair of adjacent words containing a stop word, indexed as one term beside its parts.

## Worked problems

The first problem is Manning, Raghavan and Schütze's Exercise 5.1 (2008, §5.1, p. 90). The other four are posed on the Reuters-21578 measurements and the two stop lists of this page. Every Reuters-21578 number is recomputed and checked in `tools/experiments/textproc/stopwords.py`. The Reuters-RCV1 counts are copied from the book's tables, and the script derives the sizes and percentages from them.

**Problem 1 (index size after each step).** Assuming one machine word per posting, find the size of the uncompressed nonpositional index of Reuters-RCV1 after each preprocessing step of Manning, Raghavan and Schütze's Table 5.1, and compare the results with the uncompressed size in their Table 5.6.

*Solution.* A machine word is taken as 32 bits, or 4 bytes, the unit Table 5.6 uses. The size is the number of nonpositional postings times 4 bytes, with a megabyte as $10^{6}$ bytes:

| Step | Nonpositional postings | Bytes | Size |
|---|---|---|---|
| Unfiltered | 109,971,179 | 439,884,716 | 440 MB |
| No numbers | 100,680,242 | 402,720,968 | 403 MB |
| Case folding | 96,969,056 | 387,876,224 | 388 MB |
| 30 stop words | 83,390,443 | 333,561,772 | 334 MB |
| 150 stop words | 67,001,847 | 268,007,388 | 268 MB |
| Stemming | 63,812,300 | 255,249,200 | 255 MB |

Table 5.6 (p. 103) gives 400.0 MB for "postings, uncompressed (32-bit words)". That figure is $100{,}000{,}000 \times 4$ bytes: it uses the round figure of Table 4.2 (p. 70) for Reuters-RCV1, listed there as tokens, which stands for the postings count of the case-folding line. The exact count on that line, 96,969,056, is 3.0 percent below the round number and gives 388 MB. All of the preprocessing together takes the uncompressed index from 440 MB to 255 MB, a reduction of 42 percent. Table 5.6 reaches 101 MB from the 400 MB line by compression alone, with no stop list and no stemming, which is the comparison behind the argument that compression took over much of what stop lists were for.

**Problem 2 (removing one word).** Find the share of a positional index and of a nonpositional index of Reuters-21578 that removing *the* alone would save. State the condition under which removing a term saves a larger share of the positional index.

*Solution.* *The* occurs 69,277 times in 6,951 stories. A positional index holds one entry per token, 1,330,267 in all, so removing *the* saves $69{,}277 / 1{,}330{,}267 = 5.21$ percent. A nonpositional index holds one posting per (term, document) pair, 725,793 in all, so removing *the* saves $6{,}951 / 725{,}793 = 0.96$ percent. The positional saving is 5.4 times the nonpositional one.

In general, let a term have collection frequency $\mathit{cf}$ and document frequency $\mathit{df}$, and let the collection have $T$ tokens and $P$ nonpositional postings. The positional share is $\mathit{cf}/T$ and the nonpositional share is $\mathit{df}/P$. The first is larger exactly when

$$\frac{\mathit{cf}}{\mathit{df}} > \frac{T}{P},$$

that is, when the term occurs more often per document that contains it than the collection as a whole, which has $T/P$ occurrences per document posting. For Reuters-21578, $T/P = 1{,}330{,}267 / 725{,}793 = 1.83$ occurrences per posting, and *the* has $69{,}277 / 6{,}951 = 9.97$. The ratio of the two, $9.97 / 1.83 = 5.4$, is the factor found above.

**Problem 3 (how common a word must be to weigh almost nothing).** With $N = 10{,}788$ stories and the weight $\log_{10}(N/\mathit{df})$, find the document frequency above which a term's weight falls below 0.1, and decide whether any term of Reuters-21578 reaches it. Find the weight of *to*.

*Solution.* The weight is below 0.1 when $N/\mathit{df} < 10^{0.1}$, that is, when $\mathit{df} > N \times 10^{-0.1} = 10{,}788 \times 0.7943 = 8{,}569$. Such a term occurs in more than 79 percent of the stories. No term of the collection does: the largest document frequency is 7,622, for *of*, whose weight is $\log_{10}(10{,}788/7{,}622) = 0.151$. *To* occurs in 6,944 stories, so its weight is $\log_{10}(10{,}788/6{,}944) = 0.191$, the same as that of *the* to three decimals.

A weight of zero would need a term in all 10,788 stories. So on this collection weighting makes the commonest words weak and makes none of them vanish. Nine terms occur in more than half of the stories and so have weights below $\log_{10} 2 = 0.301$: *a*, *and*, *for*, *in*, *lt*, *of*, *said*, *the* and *to*. Two of the nine, *said* and the fragment *lt*, are on neither stop list. These nine are also the terms whose weight would be negative under the form $\log\big((N - \mathit{df} + 0.5)/(\mathit{df} + 0.5)\big)$, which falls below zero exactly when $\mathit{df} > N/2$.

**Problem 4 (four more queries).** Give what Lucene's 33-word list and NLTK's 198-word list leave of the queries `who are you`, `as you like it`, `the the` and `take that`.

*Solution.* Lucene's list contains *are*, *as*, *it*, *the* and *that* among these words. NLTK's list contains those and also *who* and *you*.

| Query | After Lucene's 33 words | After NLTK's 198 words |
|---|---|---|
| who are you | who you | (nothing) |
| as you like it | you like | like |
| the the | (nothing) | (nothing) |
| take that | take | take |

The band name *The The* disappears under both lists, as *to be or not to be* did, and *Take That* is reduced to an ordinary verb under both. The short list keeps two words of each of the first two queries. That is enough to match documents containing those words, but the phrases themselves are no longer in the index.

**Problem 5 (a common-word pair as a term).** On Reuters-21578, compare the work of answering the phrase query *to be* from a positional index with the work of answering it from a pair term `to be`, as the common-grams method would store it.

*Solution.* *To* occurs 36,401 times in 6,944 stories, and *be* occurs 6,357 times in 2,928 stories. Both occur in 2,846 stories. A positional index answers the phrase by reading the positions of both words in those stories and keeping the places where *be* directly follows *to*. The two position lists hold $36{,}401 + 6{,}357 = 42{,}758$ entries in all.

The phrase itself occurs 1,637 times, in 1,238 stories. An index that also stores the pair `to be` as a term answers the query from that one list of 1,238 document postings, or 1,637 positions. That is about a twenty-sixth of the positions of the two words. The pair's list also settles what the document lists cannot: of the 2,846 stories that contain both words, 1,608 do not contain the phrase.

The price is the extra term and its postings, paid for every pair that is indexed. The method indexes only pairs that contain a very common word, which are the pairs whose separate lists are longest.

## A stop list fixes in advance what the collection and the query should decide

Read together, the cases on this page say that whether a word carries information is not a property of the word. It depends on the collection: *said* is empty in Reuters and on no general list, *cell* can be nearly empty in an article on biology, *http* in a Web crawl. It depends on the query: *the*, *who*, *to* and *from* are noise in most queries and carry the meaning of *The Who* or *flights from London*. And it depends on the reader: in Dai and Callan's experiment on Robust04, a ranker that weights words by frequency did better when a long query was cut to its keywords, and BERT did better with the full query. A stop list makes that judgment once, at indexing time, for every collection it is applied to and every query that will ever be asked, and the judgment cannot be revised without the original text. Luhn's *cell* already showed the tension in 1958: a list fixed in advance keeps a word that the text itself has emptied. On this page's reading, the developments this page follows have each made deciding early less necessary or moved the decision later and made it finer: compression made the long lists cheap, term weighting made common words light by degrees and per collection, query-time removal and common-word pairs keep the words for the queries that need them, and learned models weigh *on* or *in* text by text. On Reuters-21578 the trade is in the numbers: Lucene's 33 words remove 26.2 percent of the tokens of a positional index and erase *to be or not to be* beyond recovery, while weighting already gives *the* about an eleventh of the weight of *cocoa*.

The tokens that survive still come in many superficial variants. *The* and *THE*, *résumé* and *resume*, *U.S.A.* and *USA* are different strings, and an index that stores strings exactly will treat them as different words. [[token-normalization|Token Normalization]] establishes which variants can safely count as the same term and measures what each merge does to the Reuters vocabulary. [[stemming-and-lemmatization|Stemming and Lemmatization]] carries those merges from spelling to morphology. [[index-compression|Index Compression]] shows how gap codes shrink the long postings lists of common words, and [[tf-idf|TF-IDF Weighting]] derives the weights that make them light.

## References

- Apache Software Foundation. *Apache Lucene* 10.0.0: source of `org.apache.lucene.analysis.en.EnglishAnalyzer` (`ENGLISH_STOP_WORDS_SET`) and documentation of `org.apache.lucene.analysis.commongrams.CommonGramsFilter`. https://lucene.apache.org/core/
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §2.3.2 (p. 20), §4.3.3 (pp. 90–91) and §6.2.1 (p. 190). Addison-Wesley. Authors' PDF edition.
- Dai, Z., and Callan, J. (2019). Deeper text understanding for IR with contextual neural language modeling. In *Proceedings of SIGIR 2019*, 985–988. arXiv version (1905.09217).
- Elastic. *Elasticsearch* reference: Standard analyzer. https://www.elastic.co/docs/reference/text-analysis/analysis-standard-analyzer. Accessed 20 December 2026.
- Fox, C. (1989). A stop list for general text. *SIGIR Forum*, 24(1–2), 19–21. Abstract only.
- Lewis, D. D., Yang, Y., Rose, T. G., and Li, F. (2004). RCV1: A new benchmark collection for text categorization research. *Journal of Machine Learning Research*, 5, 361–397. §7 (pp. 386–387) and Online Appendix 11 (the SMART stop list), from a mirror of the JMLR appendix.
- Lo, R. T.-W., He, B., and Ounis, I. (2005). Automatically building a stopword list for an information retrieval system. In *Proceedings of the 5th Dutch-Belgian Information Retrieval Workshop (DIR 2005)*, Utrecht. Also in *Journal on Digital Information Management*, volume 3 (2005).
- Luhn, H. P. (1958). The automatic creation of literature abstracts. *IBM Journal of Research and Development*, 2(2), 159–165.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §2.2.2 (p. 27), §5.1 (pp. 86–90), §5.3 (Table 5.6, p. 103), Table 4.2 (p. 70), §6.2.1 (p. 117) and §7.1 (pp. 137–141). Cambridge University Press. Online edition (2009); page numbers follow it.
- Salton, G., editor (1971). *The SMART Retrieval System: Experiments in Automatic Document Processing*. Prentice-Hall. Cited from Lewis, Yang, Rose and Li (2004).
- van Rijsbergen, C. J. (1979). *Information Retrieval*, 2nd edition, chapter 2 and Table 2.1. Butterworths. Online edition, University of Glasgow.
