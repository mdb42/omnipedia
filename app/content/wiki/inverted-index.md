---
title: The Inverted Index
summary: The data structure behind nearly every search engine. Why scanning text and the term-document incidence matrix do not scale, the dictionary and postings lists, building an index by sorting term-document pairs, dictionary data structures, and what postings can store.
tags: information retrieval, indexing, inverted index, data structures
topic: text-processing-and-indexing
---

In the [[search-engine-architecture|architecture article]], the thesis student's query `arctic climate warming` was answered from a table that listed, for each term, the documents containing it. Why does it have that shape? The obvious alternative is to keep no index at all. Manning, Raghavan, and Schütze (2008, §1.1) open their textbook with such a case: which of Shakespeare's plays contain *Brutus* and *Caesar* but not *Calpurnia*? With the complete works on one computer, a person could scan the text of every play, the way the Unix tool `grep` does. So what structure answers such questions without reading the text again, and how do we build it?

Scanning works for a few megabytes. It fails for a billion documents, and it fails when thousands of queries arrive every second. It also gives no help with queries such as *Romans* within a few words of *countrymen*, or with ranking the results. The alternative is to process the collection once, in advance, into a structure that answers such questions directly. That structure is the **inverted index**, and almost every search engine uses one. The rest of this topic builds on it: the next two articles make it buildable at scale and small, and every retrieval model in the course reads its scores from it.

Here is the route. First we try the simplest possible index, the incidence matrix, and see it fail on size. Then we store only its 1s, which gives the inverted index. Next we build one by hand for the four Arctic sentences. Finally we decide how to store the dictionary and the postings, and what each posting should carry.

## The term-document incidence matrix

The simplest index records, for every term and every document, whether the term occurs in the document. Arranged with terms as rows and documents as columns, this is the **term-document incidence matrix**. Here is part of the matrix for six of Shakespeare's plays (Manning, Raghavan, and Schütze, 2008, §1.1):

| | Antony and Cleopatra | Julius Caesar | The Tempest | Hamlet | Othello | Macbeth |
|---|---|---|---|---|---|---|
| Antony | 1 | 1 | 0 | 0 | 0 | 1 |
| Brutus | 1 | 1 | 0 | 1 | 0 | 0 |
| Caesar | 1 | 1 | 0 | 1 | 1 | 1 |
| Calpurnia | 0 | 1 | 0 | 0 | 0 | 0 |
| Cleopatra | 1 | 0 | 0 | 0 | 0 | 0 |
| mercy | 1 | 0 | 1 | 1 | 1 | 1 |
| worser | 1 | 0 | 1 | 1 | 1 | 0 |

Each row is a bit vector saying which documents contain a term. Each column is a bit vector saying which terms a document contains. A Boolean query becomes bitwise operations on rows, so the question about *Brutus*, *Caesar*, and *Calpurnia* can be answered without touching the text. [[boolean-model|The Boolean retrieval model]] works through that computation.

### Where the matrix fails

The matrix fails on size. Consider a modest collection of $N = 1$ million documents, each about 1,000 words long, with a vocabulary of $M = 500{,}000$ distinct terms. The matrix has

$$M \times N = 500{,}000 \times 1{,}000{,}000 = 5 \times 10^{11}$$

cells, half a trillion. But the collection contains only about $10^{9}$ tokens in total. So at most $10^{9}$ cells can contain a 1, and fewer still, since repeated words in a document share a cell. At least 99.8 percent of the matrix is zeros. The matrix is extremely **sparse**. [[term-statistics|Zipf's law]] describes how its 1s are spread: most terms are rare, so most rows are almost entirely empty. Storing the matrix explicitly spends nearly all of its space recording what is not there.

A real collection shows the same proportions. Take Reuters-21578 (Lewis, 1997), the 10,788 news stories from 1987 that this topic measures throughout. Lowercased and split into runs of letters, as in the [[term-statistics|term statistics]] article, it has 29,187 distinct terms. Its incidence matrix has $29{,}187 \times 10{,}788 = 314{,}869{,}356$ cells. Only 725,793 of them contain a 1, or 0.23 percent.

- At one bit per cell, the matrix takes 39.4 megabytes.
- Listing the 725,793 (term, document) pairs instead, as 4-byte document numbers, takes 2.9 megabytes, about a thirteenth as much.
- The [[index-compression|compression]] article shrinks that list to well under one megabyte.

More than half of the terms (59 percent) occur in only one or two stories. So more than half of the matrix's rows hold at most two 1s among 10,788 cells.

**Check your understanding.** The thesis student's four Arctic sentences produce 16 index terms, so their incidence matrix has $16 \times 4 = 64$ cells. Is it sparse?

Not very. It has 22 ones, one for each distinct (term, document) pair, so about a third of its cells are filled. Sparsity comes with scale: each of ten thousand news stories uses a vanishing share of a large vocabulary.

## The inverted index

The repair is to store only the 1s. For each term, record the list of documents that contain it. That is the inverted index. It is called inverted because it reverses the natural organization of a collection. A document lists the terms it contains; the index lists, for each term, the documents that contain it.

The index has two parts:

- The **dictionary**, also called the vocabulary or lexicon, contains every term. For each term it stores the **document frequency** $\mathit{df}_t$, the number of documents containing the term, and a pointer to its postings list.
- The **postings lists**, one per term, contain the identifiers of the documents in which the term occurs. Each entry is a **posting**. Together the lists form the **postings file**.

Each document is identified by a **document identifier** (docID), usually an integer assigned in the order documents are indexed. Postings lists are kept **sorted by docID**, and the sorting is what makes Boolean queries efficient. Two sorted lists can be intersected in a single pass, advancing through both at once. The pass takes time proportional to the lists' combined length. [[postings-intersection|Intersecting postings lists]] develops that merge algorithm.

## Building an index by sorting

How do the lists get built? The basic construction method has four steps (Manning, Raghavan, and Schütze, 2008, §1.2):

1. Collect the documents to be indexed.
2. Tokenize each document.
3. Apply linguistic preprocessing (stop words, normalization, stemming) to produce index terms.
4. Index the documents: produce a list of (term, docID) pairs, sort it, and group it into a dictionary and postings.

Back to the thesis student's four sentences from the architecture article:

| docID | Text |
|---|---|
| 1 | Arctic sea ice is declining as the climate warms. |
| 2 | A warming climate threatens Arctic seabirds and their food. |
| 3 | Climate models predict warmer winters in Europe. |
| 4 | Seabirds of the Arctic: a field guide. |

The analysis is the one used there. Lowercase the text and keep runs of letters. Drop the eight stop words *a, and, as, in, is, of, the, their*. Stem the rest with the original Porter algorithm. The documents then produce these (term, docID) pairs, in document order:

```text
(arctic,1) (sea,1) (ic,1) (declin,1) (climat,1) (warm,1)
(warm,2) (climat,2) (threaten,2) (arctic,2) (seabird,2) (food,2)
(climat,3) (model,3) (predict,3) (warmer,3) (winter,3) (europ,3)
(seabird,4) (arctic,4) (field,4) (guid,4)
```

The stems are not words: *ice* becomes `ic` and *Europe* becomes `europ`. That does no harm, as [[porter-stemmer|the Porter stemmer]] explains, because queries are stemmed by the same rules. Sorting the pairs by term, then by docID, brings all occurrences of each term together, in docID order:

```text
(arctic,1) (arctic,2) (arctic,4) (climat,1) (climat,2) (climat,3)
(declin,1) (europ,3) (field,4) (food,2) (guid,4) (ic,1) (model,3)
(predict,3) (sea,1) (seabird,2) (seabird,4) (threaten,2) (warm,1)
(warm,2) (warmer,3) (winter,3)
```

Grouping consecutive pairs with the same term, and merging repeated pairs from the same document, gives the index:

| Term | $\mathit{df}$ | Postings |
|---|---|---|
| arctic | 3 | 1, 2, 4 |
| climat | 3 | 1, 2, 3 |
| seabird | 2 | 2, 4 |
| warm | 2 | 1, 2 |
| declin, europ, field, food, guid, ic, model, predict, sea, threaten, warmer, winter | 1 each | one document each |

{{figure: dictionary-and-postings.svg | The index of the four Arctic sentences drawn as a data structure. The dictionary on the left holds each term and its document frequency, sorted by term, and each entry points to a postings list of document numbers in increasing order. Notice how short most lists are: twelve of the sixteen terms have a single posting, and only arctic and climat reach three. In a real collection that spread covers several orders of magnitude.}}

The query `seabird AND warm` intersects the lists for `seabird` (2, 4) and `warm` (1, 2) and returns document 2.

### Three things that are easy to miss

First, the document frequency in the dictionary is just the length of the postings list. It is stored separately because query processing and term weighting need it before reading the list, or instead of reading it.

Second, the sort does the real work. After it, grouping is a single pass that compares each pair with the one before it.

Third, the merging of repeated pairs is where information can be lost.

**Check your understanding.** The sort above handled 22 pairs, and the index holds 22 postings. Suppose d1 had read "Arctic sea ice is declining as the sea warms." How many pairs and how many postings would there be?

There would be 22 pairs and 21 postings. The new sentence trades *climate* for a second *sea*, so `climat` loses d1, and the pair (sea, 1) appears twice. Merging leaves one posting for it. A docID-only index then keeps no record that d1 mentions the sea twice. Keeping the count is the difference between the first two rows of the table in [the section on postings](#storing-the-postings).

Sorting is the expensive step. For a collection whose pairs fit in memory, it is a single in-memory sort. For one whose pairs do not, it must be done in blocks and merged, which is the subject of [[index-construction|index construction]].

## Storing the dictionary

With the index built, how is a query term found in it? The dictionary is consulted for every query term, so it must support fast lookup. There are two main choices (Manning, Raghavan, and Schütze, 2008, §3.1):

- A **hash table** maps each term directly to its entry, giving lookup in constant expected time. It cannot find terms by prefix, since similar terms hash to unrelated positions. It must also be rebuilt or resized as the vocabulary grows.
- A **search tree**, usually a B-tree in disk-based systems, keeps terms in sorted order. Lookup takes logarithmic time. The tree supports prefix and range queries, such as all terms beginning with *auto*, which [[spelling-correction|spelling correction]] and wildcard queries need.

Large systems often use a sorted array of terms, searched by binary search and stored compactly, as described in [[index-compression|index compression]]. In the example, the sixteen terms sorted are *arctic*, *climat*, *declin*, *europ*, *field*, *food*, *guid*, *ic*, *model*, *predict*, *sea*, *seabird*, *threaten*, *warm*, *warmer*, *winter*, at positions 0 to 15. Looking up the student's `warm`:

| Step | Range searched | Middle position | Term there | Comparison |
|---|---|---|---|---|
| 1 | 0 to 15 | 7 | ic | `warm` is later, so search 8 to 15 |
| 2 | 8 to 15 | 11 | seabird | `warm` is later, so search 12 to 15 |
| 3 | 12 to 15 | 13 | warm | found |

Looking up `ocean`, which is not in the dictionary, takes one more step. After position 11 (*seabird*, later than `ocean`) the range is 8 to 10. Position 9 (*predict*) is also later, and position 8 (*model*) is earlier. The range is then empty, and the search ends with the information that `ocean` would sit between *model* and *predict*.

That last fact is what a hash table cannot provide. It is enough to find every term with a given prefix, since those terms are stored together, starting where the search ends. A search for the prefix *sea* lands at position 10 and reads forward through *sea* and *seabird*. A dictionary of $M$ terms needs about $\log_2 M$ comparisons: 4 for these 16 terms, 15 for the 29,187 terms of Reuters-21578, and 19 for 400,000. The dictionary is much smaller than the postings, so it can usually be kept in memory even when the postings cannot.

## Storing the postings

The other part of the index is the postings themselves. Postings lists vary enormously in length, from a single document for most terms to nearly every document for the most common ones. Two in-memory representations are common (Manning, Raghavan, and Schütze, 2008, §1.2):

- **linked lists**, which make insertion cheap;
- **variable-length arrays**, which use less space and are faster to scan because their contents are contiguous in memory.

In a simple static index on disk, each term's postings are stored as one contiguous run, so that a query reads each list sequentially. Indexes that are updated or compressed in blocks may split a list across several segments or blocks.

### What a posting carries

A posting can carry more than a docID, and what it carries determines what the system can do. The [[search-engine-architecture|architecture article]] showed how each ranking model depends on particular statistics. In summary:

| Posting contents | Enables |
|---|---|
| docID only | [[boolean-retrieval|Boolean retrieval]] |
| docID and term frequency | Weighted ranking such as [[tf-idf|TF-IDF]] and [[okapi-bm25|BM25]] |
| docID, term frequency, and positions | Phrase and proximity queries, through a [[phrase-queries|positional index]] |
| Any of the above, separated by field | Searching or weighting titles, headings, or anchor text separately |

In the Arctic example, the postings of *climat* and *warm* look like this in each form. Positions are counted over all the words of a document, including the removed stop words, so that the original word distances are kept. In d1, for instance, *climate* is the eighth word and *warms* the ninth.

| Term | docIDs | docID: tf | docID: positions |
|---|---|---|---|
| climat | 1, 2, 3 | 1:1, 2:1, 3:1 | 1:⟨8⟩, 2:⟨3⟩, 3:⟨1⟩ |
| warm | 1, 2 | 1:1, 2:1 | 1:⟨9⟩, 2:⟨2⟩ |

**Check your understanding.** Both d1 and d2 contain `climat` and `warm`. Which of them contains the phrase *warming climate*?

Only d2. The phrase becomes `warm` followed by `climat`, so the position of `climat` must be one more than that of `warm`. In d2 they are at 2 and 3. In d1 they are at 9 and 8: d1 says *climate warms*, the same two terms in the other order. The docID lists alone answer `warm AND climat` with both documents and cannot tell them apart. The [[phrase-queries|positional index]] article develops the merge that checks positions.

Each richer form costs space. On Reuters-21578 the docID-only index has 725,793 postings. A positional index must also store a position for each of the collection's 1,330,267 tokens, before any stop words are removed.

Collection-level statistics live elsewhere. The dictionary stores each term's document frequency, and a separate table stores each document's length and any document-level scores. Many systems also keep a **forward index**, mapping each document to its terms, or a copy of the document text. These serve for generating snippets and for computing features that depend on the whole document.

## Why the inverted index won

Was the inverted index the only candidate? Other structures have been proposed for text search:

- **Signature files** store a compact bit pattern for each document. After a careful comparison, Zobel, Moffat, and Ramamohanarao (1998) concluded that inverted files were faster, smaller, and more flexible than signature files for the text-indexing workloads they studied.
- **Suffix arrays** index every position in the text. They support arbitrary substring search, but they are large and hard to update.

The inverted index is space-efficient because it stores only what occurs. It is query-efficient because a query reads only the postings of its own terms. And it extends naturally to everything retrieval needs: frequencies, positions, fields, and compression.

## What we have learned

An inverted index is the incidence matrix with the zeros left out: a dictionary of terms with their document frequencies, and a sorted postings list for each. Building one means producing (term, docID) pairs, sorting them, and grouping them, as we did for the Arctic sentences. A sorted dictionary supports binary search and prefix lookup. What each posting carries fixes which queries the system can answer: only positions told d2's *warming climate* apart from d1's *climate warms*.

For four sentences, the sort took no time at all. Reuters-21578 already produces 725,793 pairs, and the collections that search engines index produce billions. How do we sort and group far more pairs than fit in memory? The next article, [[index-construction|Index Construction]], takes up that question.

## References

- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 1.1–1.2 and 3.1. Cambridge University Press.
- Zobel, J., and Moffat, A. (2006). Inverted files for text search engines. *ACM Computing Surveys*, 38(2), article 6.
- Zobel, J., Moffat, A., and Ramamohanarao, K. (1998). Inverted files versus signature files for text indexing. *ACM Transactions on Database Systems*, 23(4), 453–490.
