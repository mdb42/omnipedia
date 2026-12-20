---
title: The Inverted Index
summary: The data structure behind nearly every search engine, derived from the problem it solves. Scanning text, then the term-document incidence matrix and its sparsity on Reuters-21578; the density below which a list of postings is smaller than the matrix; dictionary and postings sorted by docID, and why Boolean merging needs that order; building an index by sorting (term, docID) pairs, worked on four Arctic sentences; finding a term by binary search, with a proved bound; storing lists of very different lengths; what a posting can carry (counts, positions, fields, scores) and what each makes possible; how inverted files displaced signature files and suffix arrays. Four worked problems.
tags: information retrieval, indexing, inverted index, data structures
parent: text-processing-and-indexing
---

An inverted index stores, for each term, the sorted list of documents containing it: the term-document incidence matrix with its zeros left out. On the 10,788 Reuters-21578 stories only 0.23 percent of the matrix's cells are 1s, so the 725,793 postings take 2.9 megabytes as 4-byte docIDs and the bit matrix 39.4; uncompressed postings are smaller exactly when density is below $1/32$. Sorting and grouping (term, docID) pairs builds it, and docID order lets lists be intersected in one pass. A sorted dictionary of $M$ terms finds a term, or a missing term's place, in at most $\lfloor \log_2 M \rfloor + 1$ steps (proved). DocIDs support Boolean queries, term frequencies ranking, positions phrase queries. Limits: sizes are uncompressed and construction fits in memory; four Arctic sentences, 34 percent dense, favor the matrix.

A search for the plays of Shakespeare that mention Brutus and Caesar but not Calpurnia can be answered by reading every play. Manning, Raghavan and Schütze (2008, §1.1, p. 3) open their textbook with this query and note that the collected works are a bit under one million words, small enough that a linear scan, "grepping" in the sense of the Unix tool, is all a simple query needs. They give three reasons to do more: collections of billions to trillions of words must be searched quickly, some queries ask for one word near another (*Romans* within five words of *countrymen*, which `grep` cannot express), and many searches want the best documents first, ranked, not every document that matches. Zobel and Moffat (2006, §11, p. 30) put a price on the alternative: for typical data and queries, building an index costs about 10 to 50 times as much as one string search, so where queries are rare or the data very volatile, such as a personal email folder, they judge scanning reasonable. For larger collections and frequent queries, the collection is processed once, in advance, into a structure, an index, that a query can consult without reading the text.

That structure is the **inverted index**: a **dictionary** of the collection's terms and, for each term, a **postings list** of the documents that contain it, kept in order of document number. It is called inverted because it reverses the way a document is usually seen, as a sequence of words: Croft, Metzler and Strohman (2010, §5.3, p. 130) put it that if we invert the idea, documents are associated with words. Manning, Raghavan and Schütze (2008, §1.1, p. 6) note that the name is redundant, since every index maps from terms back to where they occur; some researchers prefer *inverted file*, and both name the same structure. Zobel and Moffat (2006, §3, p. 8) call it the most efficient index structure for text query evaluation, and Croft, Metzler and Strohman (2010, §5.3, p. 129) write that all modern search engine indexes are based on it.

This page assumes the four Arctic sentences and their analysis (lowercasing, an eight-word stop list, the Porter stemmer) from [[search-engine-architecture|The Architecture of a Search Engine]], and the Reuters-21578 counts of [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]]. It is the home of the incidence matrix and its sparsity, of the dictionary and postings as a structure, of building an index by sorting when everything fits in memory, of the bound on binary search in a dictionary, and of what a posting can carry. It follows Manning, Raghavan and Schütze (2008, §§1.1–1.3 and §2.4) and Croft, Metzler and Strohman (2010, §5.3), with Harman et al. (1992) and Zobel and Moffat (2006) for the structures and their history. Every number about the Arctic sentences and Reuters is computed by `tools/experiments/indexing/toy_index.py` and `reuters_compression.py`.

## The incidence matrix answers Boolean queries without reading the text

The first index anyone would design records, for every term and every document, whether the term occurs in the document. With terms as rows and documents as columns, this is the **term-document incidence matrix**. Manning, Raghavan and Schütze (2008, §1.1, Figure 1.1, p. 4) give part of it for six plays:

| | Antony and Cleopatra | Julius Caesar | The Tempest | Hamlet | Othello | Macbeth |
|---|---|---|---|---|---|---|
| Antony | 1 | 1 | 0 | 0 | 0 | 1 |
| Brutus | 1 | 1 | 0 | 1 | 0 | 0 |
| Caesar | 1 | 1 | 0 | 1 | 1 | 1 |
| Calpurnia | 0 | 1 | 0 | 0 | 0 | 0 |
| Cleopatra | 1 | 0 | 0 | 0 | 0 | 0 |
| mercy | 1 | 0 | 1 | 1 | 1 | 1 |
| worser | 1 | 0 | 1 | 1 | 1 | 0 |

Each row is a bit vector saying which documents contain a term, and each column a bit vector saying which terms a document contains. A Boolean query becomes bitwise operations on rows. For *Brutus* AND *Caesar* AND NOT *Calpurnia*, we take the rows of *Brutus* (110100) and *Caesar* (110111), complement the row of *Calpurnia* (010000 becomes 101111), and combine them with AND:

$$110100 \;\text{AND}\; 110111 \;\text{AND}\; 101111 = 100100,$$

so the answer is *Antony and Cleopatra* and *Hamlet* (p. 4). No text is read; the query costs one pass over three rows. The four Arctic sentences give the same kind of answer for the query `arctic climate warming`, whose terms after analysis are `arctic`, `climat` and `warm`. Their rows over documents 1 to 4 are 1101, 1110 and 1100, and their AND is 1100: documents 1 and 2. [[boolean-model|The Boolean Retrieval Model]] treats these operations in general.

## Most cells of a large incidence matrix are zeros

The matrix fails on size. Manning, Raghavan and Schütze (2008, §1.1, pp. 4–6) take a modest collection of $N = 1$ million documents, each about 1,000 words long; at about 6 bytes a word, with spaces and punctuation, that is about 6 gigabytes of text, and they suppose about $M = 500{,}000$ distinct terms. The matrix has

$$M \times N = 500{,}000 \times 1{,}000{,}000 = 5 \times 10^{11}$$

cells, half a trillion, too many for a computer's memory. But the collection holds only about $10^{9}$ tokens, so at most $10^{9}$ cells can hold a 1, and fewer still, since repeated words in a document share a cell. The share of 1s is at most $10^{9} / (5 \times 10^{11}) = 0.2$ percent, and at least 99.8 percent of the matrix is zeros. A matrix of this kind is called **sparse**. Stored cell by cell, it spends nearly all of its space recording what is not there.

A real collection shows the same proportions. In the version distributed with the NLTK toolkit, Reuters-21578 (Lewis, 1997) has 10,788 news stories from 1987; lowercased and split into runs of letters, as in [[term-statistics|Term Statistics]], it has 29,187 distinct terms. Its incidence matrix has $29{,}187 \times 10{,}788 = 314{,}869{,}356$ cells, and only 725,793 of them contain a 1, 0.23 percent. At one bit per cell the matrix takes 39.4 megabytes. A list of the 725,793 (term, document) pairs, with each document number stored in 4 bytes, takes 2.9 megabytes, about a thirteenth as much, and [[index-compression|Index Compression]] shrinks that list without loss to between 0.733 and 0.868 megabytes, depending on the code.

The 1s are also spread very unevenly over the rows, as [[term-statistics|Zipf's law]] leads one to expect. The median term occurs in 2 of the 10,788 stories, and 59 percent of the terms occur in only one or two, so more than half of the matrix's rows hold at most two 1s among 10,788 cells. At the other end, 97 terms occur in 1,000 stories or more. The 12,769 terms that occur in one story each hold 1.8 percent of the 1s between them, and the 97 most widespread terms hold 33.1 percent. A structure that keeps only the 1s must therefore hold lists that range from one entry to thousands, a fact that returns when the lists are stored.

**Example (a small matrix is not sparse).** The incidence matrix of the four Arctic sentences is about a third full. The sentences produce 16 index terms, so the matrix has $16 \times 4 = 64$ cells, and it has 22 ones, one for each distinct (term, document) pair, which is 34 percent. Sparsity comes with scale: each of ten thousand news stories uses a vanishing share of a large vocabulary, while four short sentences on one subject share many of their few words.

### When a list of the 1s is smaller than the matrix

A list of the 1s is not always the smaller structure, and one inequality says when it is. Let the matrix have $M$ terms and $N$ documents, and let $P$ be its number of 1s. A matrix stored one bit per cell takes $MN$ bits. A list that stores each 1 as a 32-bit document number takes $32P$ bits. The list is smaller exactly when $32P < MN$, that is, when the **density** $P/(MN)$ is below $1/32 = 3.125$ percent. The script checks the inequality on 10,000 random matrix sizes.

The three collections of this page fall on both sides of the threshold:

| Collection | Cells $MN$ | 1s $P$ | Density | Matrix | List of 4-byte docIDs |
|---|---|---|---|---|---|
| Reuters-21578 | 314,869,356 | 725,793 | 0.23% | 39.4 MB | 2.9 MB |
| Four Arctic sentences | 64 | 22 | 34.4% | 8 bytes | 88 bytes |
| One million documents (above) | $5 \times 10^{11}$ | at most $10^{9}$ | at most 0.2% | 62.5 GB | at most 4 GB |

On Reuters the matrix is 13.6 times the size of the list. For the four Arctic sentences the matrix is the smaller structure, by a factor of 11. Real collections sit far below the threshold, so the list wins wherever indexing matters, and compression widens the gap: Zobel and Moffat (2006, §13, p. 44) report that a postings list coded with Elias or Golomb codes is almost always shorter than the corresponding bitmap, whatever the term's frequency.

## The inverted index keeps only the 1s, sorted by docID

The repair is to store only the 1s: for each term, the list of documents that contain it. That is the inverted index, and its two parts are named as follows (Manning, Raghavan and Schütze, 2008, §1.1, p. 6).

- The **dictionary** holds every term. For each term it stores the **document frequency** $\mathit{df}_t$, the number of documents that contain the term, and a pointer to the term's postings list. (Manning, Raghavan and Schütze use *dictionary* for the data structure and *vocabulary* for the set of terms; some authors say *lexicon*.)
- The **postings lists**, one per term, hold the identifiers of the documents in which the term occurs. Each entry is a **posting**, and all the lists together are the **postings**.

Each document is identified by a **document identifier** (docID), an integer usually assigned in the order the documents are indexed (§1.2, p. 7). Zobel and Moffat (2006, §3, p. 11) number documents from one, as this page does.

A book's index is the familiar model, and Croft, Metzler and Strohman (2010, §5.3, p. 130) draw the comparison: terms in alphabetical order, each followed by its page numbers in ascending order. The comparison holds for the structure and breaks at selection. A book's index maps a set of selected terms to pages (Zobel and Moffat, 2006, §3, p. 8), while a search engine indexes every term; Zobel and Moffat report that studies of retrieval effectiveness show all terms should be indexed, even numbers, and that experience with Web collections shows any visible part of a page may be used as a query term (p. 8).

The order within each list is the part that is easy to take for granted. Postings lists are kept **sorted by docID**, and the reason is the Boolean query. To answer `seabird AND warm`, a system must find the documents on both lists. If both lists are sorted, it can walk through them together, one pointer in each: when the two docIDs agree it records a match and advances both pointers, and otherwise it advances the pointer at the smaller docID, which cannot match anything later in the other list. The walk reads each list once, so it takes time proportional to their combined length (Manning, Raghavan and Schütze, 2008, §1.3, pp. 10–11). On the Arctic index, `seabird` has the list 2, 4 and `warm` the list 1, 2. The walk compares 2 with 1 and advances in `warm`, compares 2 with 2 and records document 2, then reaches the end of `warm` and stops. Manning, Raghavan and Schütze state the condition the walk rests on: the postings must be sorted by a single global ordering, and a numeric sort by docID is one simple way to achieve it (p. 11). Unsorted lists would have to be sorted at query time, a cost Zobel, Moffat and Ramamohanarao (1998, §3.2, p. 460) call illusory, because the lists should be kept sorted from the start. [[postings-intersection|Intersecting Postings Lists]] develops the merge and its faster variants, and [[skip-pointers|Skip Pointers]] lets the walk jump over stretches of a long list.

The document frequency earns its place in the dictionary for the same reason. A query that ANDs several terms is cheapest when it starts with the two shortest lists, since every intermediate result is then no longer than the shortest list; Manning, Raghavan and Schütze call this a first justification for keeping the frequency of terms in the dictionary, because the order can be chosen from in-memory data before any list is read (§1.3, pp. 11–12). The df is also what [[tf-idf|TF-IDF weighting]] and [[okapi-bm25|BM25]] need for every query term. It equals the length of the postings list, and it is stored separately so that it can be used before the list is read, or instead of reading it.

Sorting by docID pays a third time, in storage. Croft, Metzler and Strohman (2010, §5.3, p. 130) note that document-ordered lists also compress better, and Zobel and Moffat (2006, §3, p. 9) show why: a sorted list such as 7, 18, 19, 22, 23, 25, 63 can be stored as the gaps between its entries, 7, 11, 1, 3, 1, 2, 38, which are smaller numbers on average. [[index-compression|Index Compression]] turns those gaps into the 0.733 to 0.868 megabytes of the Reuters postings.

## Building the index by sorting (term, docID) pairs

An index is built in four steps (Manning, Raghavan and Schütze, 2008, §1.2, pp. 6–7):

1. Collect the documents to be indexed.
2. Tokenize each document.
3. Apply linguistic preprocessing (stop words, normalization, stemming) to produce index terms.
4. Index the documents: produce a list of (term, docID) pairs, sort it, and group it into a dictionary and postings.

The four Arctic sentences show each step:

| docID | Text |
|---|---|
| 1 | Arctic sea ice is declining as the climate warms. |
| 2 | A warming climate threatens Arctic seabirds and their food. |
| 3 | Climate models predict warmer winters in Europe. |
| 4 | Seabirds of the Arctic: a field guide. |

The analysis is the one used in [[search-engine-architecture|The Architecture of a Search Engine]]. Lowercase the text and keep runs of letters. Drop the eight stop words *a, and, as, in, is, of, the, their*. Stem the rest with the original Porter algorithm. The documents then produce these (term, docID) pairs, in document order:

```text
(arctic,1) (sea,1) (ic,1) (declin,1) (climat,1) (warm,1)
(warm,2) (climat,2) (threaten,2) (arctic,2) (seabird,2) (food,2)
(climat,3) (model,3) (predict,3) (warmer,3) (winter,3) (europ,3)
(seabird,4) (arctic,4) (field,4) (guid,4)
```

The stems are not words: *ice* becomes `ic` and *Europe* becomes `europ`. That does no harm, as [[porter-stemmer|The Porter Stemmer]] explains, because queries are stemmed by the same rules. The pairs arrive in the order of the text, which is the wrong order for an index: every term's documents are scattered through the list. Sorting the pairs by term, and then by docID, brings all occurrences of each term together, already in docID order:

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

The sort does the real work. After it, grouping is a single pass that compares each pair with the one before it, and the secondary sort by docID is what leaves each postings list in the order the Boolean merge needs. Manning, Raghavan and Schütze (2008, §1.2, p. 7, note 5) point out that the steps resemble the Unix commands `sort` and then `uniq`. Harman et al. (1992, §3.3) describe the same inversion for a file of words: sort on the word with duplicates retained, which takes time on the order of $n \log n$ for $n$ entries, then merge the duplicates to produce within-document frequencies.

### A repeated word merges into one posting

Merging repeated pairs is where information can be lost, and whether it is lost is a choice. Harman et al. (1992, §3.3) note that a system that does not use within-document frequencies can sort with duplicates removed, and one that does counts the duplicates as it merges them.

**Example (a repeated word).** If document 1 had read "Arctic sea ice is declining as the sea warms", the sentences would produce 22 pairs and 21 postings, where the original sentences produced 22 pairs and 22 postings. The new sentence trades *climate* for a second *sea*, so `climat` loses document 1, and the pair (sea, 1) appears twice. Merging leaves one posting for it. An index of docIDs alone then keeps no record that document 1 mentions the sea twice; keeping the count is the difference between the first two forms of posting in the section on what a posting carries. Croft, Metzler and Strohman (2010, §5.3.1, p. 133) make the same observation on their own example: a sentence that contains *fish* twice and one that contains it once are listed the same way.

### The sort grows with the collection

For four sentences the sort is instant. Reuters-21578 already produces 1,330,267 (term, docID) pairs, one for each of its tokens, which merge into 725,793 postings, and the collections that search engines index produce billions of pairs, far more than fit in memory. Sorting them then has to be done in blocks that fit in memory, written to disk and merged; [[index-construction|Index Construction]] establishes how, and how the cost of the disk shapes every method that does it.

## Finding a term in the dictionary

A query begins by looking up each of its terms in the dictionary, so the dictionary must support fast lookup. Two families of structure serve, hash tables and search trees, and [[wildcard-queries|Wildcard Queries]] is the home of their comparison (Manning, Raghavan and Schütze, 2008, §3.1, pp. 49–51). A hash table finds a term directly from a number computed from its characters, in a constant expected number of steps, and similar terms receive unrelated numbers, so it cannot list the terms that begin with a prefix. A search tree, or a sorted array searched by binary search, keeps the terms in order, so the terms with a common prefix sit together. Harman et al. (1992, §3.2) list sorted arrays, B-trees and tries as the sorted structures for an inverted file, all able to support range queries such as every keyword that starts with *comput*; a sorted array is searched by standard binary search, is easy to implement and reasonably fast, and is expensive to update. Croft, Metzler and Strohman (2010, §5.3, p. 130) note that index terms need not be alphabetized, since they are often found directly through a hash table, and Zobel and Moffat (2006, §3, p. 11) store the vocabulary in a B-tree in their core design.

This site's own search engine uses both kinds at once (`app/search.py`). Its postings are reached through a Python dictionary, a hash table, keyed by index term, which answers exact lookups. For prefix queries it keeps a separate sorted list of the surface words of its pages and finds the first word with the prefix by binary search (`expand_prefix`, with Python's `bisect`), then reads forward while the words still match.

In a sorted array, the sixteen Arctic terms sit at positions 0 to 15: *arctic*, *climat*, *declin*, *europ*, *field*, *food*, *guid*, *ic*, *model*, *predict*, *sea*, *seabird*, *threaten*, *warm*, *warmer*, *winter*. Binary search compares the sought term with the term in the middle of the range still possible and keeps the half where it must lie. Looking up `warm`:

| Step | Range searched | Middle position | Term there | Comparison |
|---|---|---|---|---|
| 1 | 0 to 15 | 7 | ic | `warm` is later, so search 8 to 15 |
| 2 | 8 to 15 | 11 | seabird | `warm` is later, so search 12 to 15 |
| 3 | 12 to 15 | 13 | warm | found |

Looking up `ocean`, which is not in the dictionary, takes one more step. After position 11 (*seabird*, later than `ocean`) the range is 8 to 10. Position 9 (*predict*) is also later, and position 8 (*model*) is earlier. The range is then empty, and the search ends with the information that `ocean` would sit between *model* and *predict*.

That last fact is what a hash table cannot provide. It is enough to find every term with a given prefix, since those terms are stored together, starting where the search ends. A search for the prefix *sea* lands at position 10 and reads forward through *sea* and *seabird*.

### How many steps a binary search takes

**Claim.** In a sorted dictionary of $M$ terms, binary search needs at most $\lfloor \log_2 M \rfloor + 1$ steps, whether or not the term is present, and some lookup needs exactly that many. The idea: every step that does not find the term discards at least half of the range.

*Proof.* Let the range searched hold $n$ positions, from $\mathit{lo}$ to $\mathit{hi}$, and let the middle position be $\mathit{mid} = \lfloor (\mathit{lo} + \mathit{hi})/2 \rfloor$. If the term at $\mathit{mid}$ is not the one sought, the search continues either to the left, in the $\mathit{mid} - \mathit{lo} = \lfloor (n-1)/2 \rfloor$ positions before $\mathit{mid}$, or to the right, in the $\mathit{hi} - \mathit{mid} = \lceil (n-1)/2 \rceil = \lfloor n/2 \rfloor$ positions after it. Either way at most $\lfloor n/2 \rfloor$ positions remain. Starting from $M$ positions, at most $\lfloor M/2^{j} \rfloor$ remain after $j$ unsuccessful steps. Step $j + 1$ can happen only if that number is at least 1, that is, if $2^{j} \le M$, or $j \le \lfloor \log_2 M \rfloor$. So there are at most $\lfloor \log_2 M \rfloor + 1$ steps.

For the second part, take a term later than every term in the dictionary. Every step sends the search to the right, where exactly $\lfloor n/2 \rfloor$ positions remain, so after $j$ steps exactly $\lfloor M/2^{j} \rfloor$ remain, and the search makes exactly $\lfloor \log_2 M \rfloor + 1$ steps. $\blacksquare$

In words: doubling the dictionary adds one step. The bound is 5 for the 16 Arctic terms, 15 for the 29,187 terms of Reuters-21578, and 19 for 400,000. Among the 16 terms, finding `winter`, the last, takes the five steps at positions 7, 11, 13, 14 and 15. The script checks that the worst case equals the bound for every dictionary size up to 2,000.

The dictionary is much smaller than the postings, so it can usually be kept in memory when the postings cannot; Manning, Raghavan and Schütze (2008, §1.2, Figure 1.3, p. 7) describe the dictionary as commonly kept in memory, with pointers to postings lists stored on disk. Zobel and Moffat (2006, §3, p. 8) give the proportions for a simple, uncompressed index of a newswire collection: 12 megabytes for the 400,000 words with their pointers and counts and 1.6 megabytes of document weights, against 280 megabytes for 70,000,000 document identifiers at four bytes each and 140 megabytes for their in-document frequencies, an index of about 435 megabytes, some 40 percent of the original data. [[dictionary-compression|Dictionary Compression]] stores a sorted dictionary as one string, in blocks, and keeps binary search possible.

## Storing postings lists of very different lengths

The postings lists of one index range from a single entry to thousands: on Reuters, from the 12,769 terms with one posting each to the 97 terms with 1,000 or more. That spread rules out the simplest layout. Manning, Raghavan and Schütze (2008, §1.2, p. 9) note that a fixed-length array per term would be wasteful, since some words occur in many documents and others in very few, and they compare two in-memory alternatives:

- **Singly linked lists** make it cheap to insert a document into a list, as when recrawled pages are updated, and extend naturally to skip pointers, which need extra pointers of their own.
- **Variable-length arrays** avoid the space of the pointers and are faster to traverse, because contiguous memory works well with a processor's caches. Where updates are relatively infrequent, they are the more compact and faster choice.

A hybrid keeps a linked list of fixed-length arrays for each term (p. 9).

On disk the choice is different. Manning, Raghavan and Schütze (p. 9) describe each list stored, perhaps compressed, as one contiguous run of postings without explicit pointers, which keeps the list small and reads it in as few disk seeks as possible. Zobel and Moffat (2006, §3, pp. 8–9) argue for contiguity from the sizes: on their Web data the list of a typical query term occupies 100 kilobytes to 1 megabyte and a common term's many times that, while for the great majority of terms the list is much less than a kilobyte, so no fixed block size suits both. A contiguous list can be read in a single operation and needs no next-block pointers. The cost falls on updates, which must manage fragments that vary from tiny to vast; in their experience the benefits of contiguity greatly outweigh these costs (p. 9). [[updating-an-index|Updating an Index]] works out what segments cost to write and to query as documents arrive and are deleted.

## What a posting carries decides which queries the index can answer

A posting can carry more than a docID, and what it carries determines what the system can compute without returning to the text. Croft, Metzler and Strohman (2010, §5.3, p. 131) put the principle in one sentence: the inverted file organization is dictated by the ranking function, and more complex ranking functions require more information in the index. Their §5.3 builds the forms in order, and each answers something the one before could not.

| Posting contents | Enables |
|---|---|
| docID only | [[boolean-retrieval|Boolean retrieval]] |
| docID and term frequency | Weighted ranking such as [[tf-idf|TF-IDF]] and [[okapi-bm25|BM25]] |
| docID, term frequency, and positions | Phrase and proximity queries, through a [[phrase-queries|positional index]] |
| Any of the above, separated by field | Searching or weighting titles, headings, or anchor text separately |
| A precomputed score | Ranking by adding stored numbers, at the cost of fixing the scoring when the index is built |

In the Arctic example, the postings of *climat* and *warm* look like this in the first three forms. Positions on this page are counted from 1 over all the words of a document, including the removed stop words, so that the original word distances are kept; in document 1, for instance, *climate* is the eighth word and *warms* the ninth. (This site's engine counts the same positions from 0, which is why [[search-engine-architecture|The Architecture of a Search Engine]] places `climat` at position 7 of document 1.)

| Term | docIDs | docID: tf | docID: positions |
|---|---|---|---|
| climat | 1, 2, 3 | 1:1, 2:1, 3:1 | 1:⟨8⟩, 2:⟨3⟩, 3:⟨1⟩ |
| warm | 1, 2 | 1:1, 2:1 | 1:⟨9⟩, 2:⟨2⟩ |

### Counts

A docID-only list gives every matching document the same evidence. Croft, Metzler and Strohman (2010, §5.3.2, p. 133) show the problem on four sentences about tropical fish: three of them contain both *tropical* and *fish*, and the document list gives no reason to prefer any. Adding to each posting the number of times the word occurs, its **term frequency**, lets the ranking prefer the sentence that uses *tropical* twice and *fish* three times. Word counts help separate documents about a subject from documents that mention it in passing (pp. 133–134). The second *sea* in the variant of Arctic document 1, which a docID-only index merges away, is exactly the information this form keeps.

### Positions

**Example (two documents, one phrase).** Both document 1 and document 2 contain `climat` and `warm`, but only document 2 contains the phrase *warming climate*. The phrase becomes `warm` followed by `climat`, so the position of `climat` must be one more than that of `warm`. In document 2 they are at 2 and 3. In document 1 they are at 9 and 8: document 1 says *climate warms*, the same two terms in the other order. The docID lists alone answer `warm AND climat` with both documents and cannot tell them apart. [[phrase-queries|Phrase and Proximity Queries]] develops the merge that checks positions.

Phrases are common enough to pay for. Manning, Raghavan and Schütze (2008, §2.4, p. 39) report that as many as 10 percent of web queries are phrase queries, and many more are phrases typed without quotation marks, such as names. Zobel and Moffat (2006, §3, p. 11) add the detail that makes positions useful: they count words, not bytes, so that they can show adjacency.

Each richer form costs space. On Reuters-21578 the docID-only index has 725,793 postings. A positional index must also store a position for each of the collection's 1,330,267 tokens, before any stop words are removed. Manning, Raghavan and Schütze (2008, §2.4.2, p. 43) give as a rough rule that a positional index is 2 to 4 times as large as a non-positional one, and that it changes the cost of a Boolean query from one bounded by the number of documents to one bounded by the number of tokens; most applications accept this because users expect phrase and proximity search.

### Fields

Documents have titles, headings, authors and bodies, and a match in a title says more than a match in a footnote. Croft, Metzler and Strohman (2010, §5.3.4, pp. 136–138) describe two simple ways to record fields, a separate index for each field or a few bits in each posting, and a case that defeats both. A book with the authors *W. Bruce Croft*, *Donald Metzler* and *Trevor Strohman* contains *croft* and *donald* next to each other, so the phrase query `"croft donald"` matches it, though no author has that name. Their remedy is an **extent** list, which records the start and end positions of each field so that a match can be required to fall within one field.

This site's engine (`app/search.py`) keeps its postings per field: for each term, each of five fields (title, summary, headings, body and the names of Greek letters in the mathematics) holds, for each page, the positions of the term in that field, packed four bytes to a position. Positions restart in each field, and a phrase is checked within one field at a time, so a phrase cannot run from the end of a title into the body. The ranking weights each field separately, as [[bm25f|BM25F]] describes.

### Scores and order

If the index is only ever used to compute one score, the score itself can be stored. Croft, Metzler and Strohman (2010, §5.3.5, pp. 138–139) give a list for *fish* whose postings read (1:3.6), (3:2.2), each number standing for everything the indexer knew about how much the document is about fish. Storing scores moves expensive computation out of query time, and it loses flexibility: the scoring cannot change once the index is built, and with the positions gone, phrase information cannot enter the score unless phrases get lists of their own (p. 139). This site's instant results use this form. The index the browser downloads stores, for each term, a list of pages in page order, each with its precomputed BM25F contribution, so the browser only adds numbers (`SearchIndex.export`). [[learned-sparse-retrieval|Learned Sparse Retrieval]] keeps the same structure and lets a trained model set the weight of each posting, and even add postings for terms a document lacks.

A list that stores scores need not be ordered by docID at all. Croft, Metzler and Strohman (§5.3.6, pp. 139–140) describe lists sorted by score, highest first, from which a single-word query reads only the first $k$ postings to find the top $k$ documents, where a document-ordered list must be scanned to the end. The order of a list, like its contents, is chosen for the query that will read it.

Some statistics belong to documents rather than terms. The length of each document, needed to normalize scores, is kept in a table of its own; Zobel and Moffat (2006, §3, p. 8) store such per-document values separately from the lists, and Croft, Metzler and Strohman (2010, §2.3.3, p. 22) describe document statistics, including document lengths in tokens, held in lookup tables for fast retrieval. Text for snippets comes from a document store, as [[search-engine-architecture|The Architecture of a Search Engine]] describes.

## Why inverted files displaced the alternatives

Inverted lists are old, and they still had to win an argument that lasted decades. Zobel and Moffat (2006, §13, p. 37) cite a review by Segesta and Reid-Green (2002) of an implementation of associative text indexing on punched cards and magnetic tape in 1953–58, whose indexes were, in modern terms, inverted lists represented as bitmaps: rows of the incidence matrix. Manual searching was reportedly easier than searching by computer. [[what-is-information-retrieval|What Information Retrieval Is]] tells how early experimental systems moved from serial files to inverted files once each query needed a short response.

The obstacle was a reputation for size. Haskin wrote in 1980 that "space estimates for storing [an inverted] index range from 50% to 300% of the space needed to store the text itself", and Zobel and Moffat (2006, §13, pp. 37–38) trace the figure to Bird et al. (1978), who reported that the inverted files of several systems of the time were 0.5 to 3 times the size of the indexed data. Those structures, they argue, were quite different from inverted files as understood now: each posting appears to have contained a search key, with redundant information and no compression. Zobel, Moffat and Ramamohanarao (1998, §5.1, p. 481) add Cárdenas (1975), who estimated up to 80 to 110 bits of index for each term occurrence, and say that these estimates, together with Haskin's 50 to 300 percent (which they cite to a 1981 paper of his), no longer reflect what inverted files can do. Harman et al. (1992, §3.1) still put the storage at 10 percent to 100 percent or more of the text, though the indexes built in the same chapter (§3.4.1) came to 8 to about 14 percent of their text.

While the reputation stood, other structures were pursued. A **signature file** gives each document a fixed-width bit string: each term sets a few bits, chosen by hashing (Croft, Metzler and Strohman, 2010, §5.3, p. 129, note 1), and the document's signature is the OR of its terms' bits. In the simplest organization a query term's bits are checked against every signature, and a document whose signature has all of them may contain the term, or may be a **false match** whose bits were set by other terms, so candidates must be checked against the text (Zobel and Moffat, 2006, §11, p. 32). Faloutsos (1985) judged the signature method the most promising "for the office environment", though he also reported that inversion was "adopted in most of the commercial systems", and Zobel and Moffat write that later work invalidated these conclusions; Harper (1982) found that all four commercial systems he tested used a form of inverted file (both cited from Zobel and Moffat, 2006, §13, p. 38).

Zobel, Moffat and Ramamohanarao (1998) set out to resolve the question by experiment, on over 250 megabytes of *Wall Street Journal* articles and a synthetic collection, for Boolean queries. Their conclusions, they write, "are unequivocal" (§7, p. 488): for typical document indexing, signature files were much larger, more expensive to build and update, poor at ranked and disjunctive queries and at documents of very different lengths, and slow, even on queries designed to favor them. For compressed inverted files they cite reported sizes of 6 to 10 percent of the indexed data from earlier work by Moffat, Zobel and colleagues, and about 15 percent at most for a collection that is updated. For bitsliced signature files they quote 25 to 40 percent, a figure their own experiments broadly bore out (§5.1, pp. 480–481). They also listed as fallacies the beliefs that lists must be sorted at query time or read with a random disk access per document (§3.2, p. 460). Croft, Metzler and Strohman (2010, §5.3, pp. 130–131) give the mechanism in brief: a signature file must scan every signature for every search, its matches are noisy, and its techniques are hard to generalize to ranked search, while an inverted file reads only the small fraction of the index that a query's terms need. They also set aside spatial structures such as k-d trees, which are not designed for the tens of thousands of dimensions that text has (p. 131).

A **suffix array** answers a different question. Manber and Myers (1993, §1) describe it as basically a sorted list of all the suffixes of a text, which answers "Is W a substring of A?" by binary search. Zobel and Moffat (2006, §11, pp. 31–32) weigh it for retrieval. Its strength is grep-style pattern matching, including patterns with wildcards; its costs are about 170 percent of the input's space for a word-level array, all of it held in memory for speed, with a pointer array that cannot be compressed because it is binary searched, and no equivalent of ranked querying. Much of what it offers, they note, can be had inside an inverted file by indexing the vocabulary alone with a suffix array or with character bigrams or trigrams, which is what [[wildcard-queries|Wildcard Queries]] does with its k-gram index.

Zobel and Moffat (2006, §13, p. 36) describe their survey as written "through the prism of current interests rather than a complete historical study", and the account above follows it: it is the case its sources make, told in order, not a full history of the field.

## Terms used on this page

- **Term-document incidence matrix**: a matrix with a row for each term and a column for each document, holding 1 where the term occurs in the document and 0 elsewhere.
- **Sparse**, **density**: a matrix is sparse when nearly all its cells are 0; its density is the share of cells that hold 1.
- **Inverted index** (or **inverted file**): a dictionary of terms and, for each term, a postings list.
- **Dictionary**: the structure that holds the terms, each with its document frequency and a pointer to its postings list.
- **Posting**, **postings list**, **postings**: one entry recording that a term occurs in a document; the list of them for one term, sorted by docID; all the lists together.
- **docID**: the integer that identifies a document in the index.
- **Document frequency** $\mathit{df}_t$: the number of documents that contain term $t$, equal to the length of its postings list.
- **Term frequency**: the number of times a term occurs in one document.
- **Positional index**: an index whose postings record the positions of each occurrence.
- **Extent**: a field recorded as the positions where it starts and ends.
- **Signature file**: an index giving each document a bit string set by hashing its terms, answered with possible false matches.
- **Suffix array**: a sorted array of pointers to every suffix of a text, searched by binary search.

## Worked problems

Problems 1 to 3 are Exercises 1.1 to 1.3 of Manning, Raghavan and Schütze (2008, §1.2, pp. 9–10), restated with their data. In them the documents are indexed as given: every word is a term, with no stop list and no stemming. Problem 4 is posed on this page's Arctic dictionary. Every result is checked in `tools/experiments/indexing/toy_index.py`.

**Problem 1 (Exercise 1.1: build an index).** Build the inverted index for these four documents.

| docID | Text |
|---|---|
| 1 | new home sales top forecasts |
| 2 | home sales rise in july |
| 3 | increase in home sales in july |
| 4 | july new home sales rise |

*Solution.* We follow the construction above: list the (term, docID) pairs, sort them, and group them. The documents have 5, 5, 6 and 5 words, so there are 21 pairs. Sorted by term and then by docID they are

```text
(forecasts,1) (home,1) (home,2) (home,3) (home,4) (in,2) (in,3) (in,3)
(increase,3) (july,2) (july,3) (july,4) (new,1) (new,4) (rise,2) (rise,4)
(sales,1) (sales,2) (sales,3) (sales,4) (top,1)
```

The pair (in, 3) occurs twice, because document 3 uses *in* twice. Merging it leaves 20 postings under 9 terms:

| Term | $\mathit{df}$ | Postings |
|---|---|---|
| forecasts | 1 | 1 |
| home | 4 | 1, 2, 3, 4 |
| in | 2 | 2, 3 |
| increase | 1 | 3 |
| july | 3 | 2, 3, 4 |
| new | 2 | 1, 4 |
| rise | 2 | 2, 4 |
| sales | 4 | 1, 2, 3, 4 |
| top | 1 | 1 |

The document frequencies add up to the number of postings: $1 + 4 + 2 + 1 + 3 + 2 + 2 + 4 + 1 = 20$.

**Problem 2 (Exercise 1.2: matrix and index).** For the four documents below, draw (a) the term-document incidence matrix and (b) the inverted index.

| docID | Text |
|---|---|
| 1 | breakthrough drug for schizophrenia |
| 2 | new schizophrenia drug |
| 3 | new approach for treatment of schizophrenia |
| 4 | new hopes for schizophrenia patients |

*Solution.* (a) The collection has ten distinct terms. Each row of the matrix has a 1 in the column of every document that contains the term:

| Term | d1 | d2 | d3 | d4 |
|---|---|---|---|---|
| approach | 0 | 0 | 1 | 0 |
| breakthrough | 1 | 0 | 0 | 0 |
| drug | 1 | 1 | 0 | 0 |
| for | 1 | 0 | 1 | 1 |
| hopes | 0 | 0 | 0 | 1 |
| new | 0 | 1 | 1 | 1 |
| of | 0 | 0 | 1 | 0 |
| patients | 0 | 0 | 0 | 1 |
| schizophrenia | 1 | 1 | 1 | 1 |
| treatment | 0 | 0 | 1 | 0 |

The column sums are the documents' lengths, 4, 3, 6 and 5, since no document repeats a word. The matrix has $10 \times 4 = 40$ cells and $4 + 3 + 6 + 5 = 18$ ones, a density of 45 percent, far above the threshold of $1/32$, so for this collection too the matrix is the smaller structure.

(b) The inverted index stores, for each row, the columns that hold a 1:

| Term | $\mathit{df}$ | Postings |
|---|---|---|
| approach | 1 | 3 |
| breakthrough | 1 | 1 |
| drug | 2 | 1, 2 |
| for | 3 | 1, 3, 4 |
| hopes | 1 | 4 |
| new | 3 | 2, 3, 4 |
| of | 1 | 3 |
| patients | 1 | 4 |
| schizophrenia | 4 | 1, 2, 3, 4 |
| treatment | 1 | 3 |

It has 18 postings, one for each 1 of the matrix.

**Problem 3 (Exercise 1.3: two Boolean queries).** For the collection of Problem 2, find the documents returned by (a) `schizophrenia AND drug` and (b) `for AND NOT (drug OR approach)`.

*Solution.* A document matches `x AND y` if it is on both postings lists, `x OR y` if it is on at least one of them, and `NOT x` if it is not on the list of `x`.

(a) The list of `schizophrenia` is 1, 2, 3, 4 and the list of `drug` is 1, 2. The documents on both are 1 and 2. The query returns documents 1 and 2.

(b) The list of `drug` is 1, 2 and the list of `approach` is 3, so `drug OR approach` matches documents 1, 2 and 3. The list of `for` is 1, 3, 4. Removing from it the documents that match `drug OR approach` leaves document 4 alone. The query returns document 4, *new hopes for schizophrenia patients*. The same answers can be read from the matrix of Problem 2: in (a) the rows of the two terms are 1111 and 1100, and both hold a 1 in columns 1 and 2. [[boolean-model|The Boolean Retrieval Model]] treats these operations in general.

**Problem 4 (binary search in the dictionary).** In the sorted dictionary of the sixteen Arctic terms, trace the lookups of `field` and of `zebra`, which is not a term. Compare the number of steps with the bound proved above.

*Solution.* The terms sit at positions 0 to 15 in the order *arctic*, *climat*, *declin*, *europ*, *field*, *food*, *guid*, *ic*, *model*, *predict*, *sea*, *seabird*, *threaten*, *warm*, *warmer*, *winter*. The middle of a range from $\mathit{lo}$ to $\mathit{hi}$ is position $\lfloor (\mathit{lo} + \mathit{hi})/2 \rfloor$.

For `field`:

| Step | Range searched | Middle position | Term there | Comparison |
|---|---|---|---|---|
| 1 | 0 to 15 | 7 | ic | `field` is earlier, so search 0 to 6 |
| 2 | 0 to 6 | 3 | europ | `field` is later, so search 4 to 6 |
| 3 | 4 to 6 | 5 | food | `field` is earlier, so search 4 to 4 |
| 4 | 4 to 4 | 4 | field | found |

For `zebra`:

| Step | Range searched | Middle position | Term there | Comparison |
|---|---|---|---|---|
| 1 | 0 to 15 | 7 | ic | `zebra` is later, so search 8 to 15 |
| 2 | 8 to 15 | 11 | seabird | `zebra` is later, so search 12 to 15 |
| 3 | 12 to 15 | 13 | warm | `zebra` is later, so search 14 to 15 |
| 4 | 14 to 15 | 14 | warmer | `zebra` is later, so search 15 to 15 |
| 5 | 15 to 15 | 15 | winter | `zebra` is later, and the range is empty |

The first lookup takes 4 steps and the second 5. The bound is $\lfloor \log_2 16 \rfloor + 1 = 5$, so the lookup of `zebra` reaches it, as the proof's second part predicts for a term later than every term in the dictionary. The search ends with the information that `zebra` would be stored after *winter*, the last term.

## Store what occurs, in the order the queries need

An inverted index is the incidence matrix with the zeros left out, and every other feature of it was chosen for an operation it must make cheap. The postings are sorted by docID because the Boolean merge needs a single order, and that order also makes the gaps small enough to compress. The dictionary keeps the document frequency because a query decides its order of work before reading any list. A sorted dictionary costs a few comparisons more than a hash table and buys prefix lookup; a variable-length array gives up cheap insertion for fast scanning. What a posting carries fixes which queries can be answered at all: only positions told document 2's *warming climate* apart from document 1's *climate warms*, and a stored score ranks fast but can never be recomputed. In the comparison its sources report, the signature file lost on speed, size and ranked queries, and the inverted file's reputation for size fell once compressed, contiguous lists were measured. Croft, Metzler and Strohman's rule that the ranking function dictates what a posting holds extends, on this page's reading of these cases, to the order of the lists and to the dictionary: every part of the layout is fixed by the operations it must serve, and an operation the layout was not built for is slow or impossible.

The pages that follow take each choice further. [[index-construction|Index Construction]] shows how the sort of (term, docID) pairs is done when the pairs do not fit in memory, in blocks written to disk and merged, and across many machines. [[dictionary-compression|Dictionary Compression]] stores the sorted dictionary as one string with shared prefixes coded once, roughly halving it while keeping binary search. [[index-compression|Index Compression]] encodes the docID gaps with variable-length codes and shows why compressed postings are faster to read as well as smaller. [[postings-intersection|Intersecting Postings Lists]] proves the costs of the merge and of faster ways to intersect lists of very different lengths, and [[phrase-queries|Phrase and Proximity Queries]] gives the merge that checks positions. [[updating-an-index|Updating an Index]] measures what it costs to keep lists contiguous while documents arrive and leave.

## References

- Bird, R. M., Newsbaum, J. B., and Trefftzs, J. L. (1978). Text file inversion: An evaluation. In *Proceedings of the 4th Workshop on Computer Architecture for Non-Numeric Processing*, 42–50. Cited from Zobel and Moffat (2006).
- Cárdenas, A. (1975). Analysis and performance of inverted data base structures. *Communications of the ACM*, 18(5), 253–263. Cited from Zobel, Moffat and Ramamohanarao (1998).
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §2.3.3 (p. 22) and §5.3 (pp. 129–140). Addison-Wesley. Authors' PDF edition; page numbers follow it.
- Faloutsos, C. (1985). Access methods for text. *ACM Computing Surveys*, 17(1), 49–74. Cited from Zobel and Moffat (2006).
- Harman, D., Fox, E., Baeza-Yates, R., and Lee, W. (1992). Inverted files. In W. B. Frakes and R. Baeza-Yates (Eds.), *Information Retrieval: Data Structures and Algorithms*, chapter 3 (pp. 28–43). Prentice Hall. HTML copy of the chapter, without page numbers; cited by section.
- Harper, D. J. (1982). An evaluation of four information storage and retrieval packages. Technical report 7, CSIRO Division of Computing Research, Canberra. Cited from Zobel and Moffat (2006).
- Haskin, R. L. (1980). Hardware for searching very large text databases. In *Proceedings of the Workshop on Computer Architecture for Non-Numeric Processing*, 49–56. Cited from Zobel and Moffat (2006).
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manber, U., and Myers, G. (1993). Suffix arrays: A new method for on-line string searches. *SIAM Journal on Computing*, 22(5), 935–948.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §§1.1–1.3 (pp. 3–12, including Exercises 1.1–1.3), §2.4 (pp. 39–43) and §3.1 (pp. 49–51). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Segesta, J., and Reid-Green, K. (2002). Harley Tillitt and computerized library searching. *IEEE Annals of the History of Computing*, 24(3), 23–34. Cited from Zobel and Moffat (2006).
- Zobel, J., and Moffat, A. (2006). Inverted files for text search engines. *ACM Computing Surveys*, 38(2), article 6.
- Zobel, J., Moffat, A., and Ramamohanarao, K. (1998). Inverted files versus signature files for text indexing. *ACM Transactions on Database Systems*, 23(4), 453–490.
