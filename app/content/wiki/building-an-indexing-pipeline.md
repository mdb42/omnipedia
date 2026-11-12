---
title: Building an Indexing Pipeline
summary: The decisions inside a working indexer, stage by stage, illustrated with my first course assignment. Reading and decoding files, assigning document identifiers, tokenizing, stemming, choosing a postings representation, measuring memory, and persisting the index.
tags: information retrieval, indexing, implementation, Python
topic: text-processing-and-indexing
---

The first assignment in the course was to build an inverted index over a directory of text documents. It had to remove stop words, stem terms, report the most frequent terms and the index's memory use, and save the index for later use. My solution, [HW01 in the information-retrieval repository](https://github.com/mdb42/information-retrieval/tree/main/HW01), does all of that in about 600 lines of Python using NLTK, including a parser for Boolean queries. It works, and on the assignment's collection it produces sensible results. Every article of this topic so far has described one decision of an indexing pipeline. What do those decisions look like inside an ordinary indexer, where many of them are made in a few lines?

Reading HW01 again after writing the rest of this topic shows how many of them are made without being noticed as decisions at all. This article walks through the pipeline stage by stage. For each stage it describes what the code does, which concept from the topic it embodies, and what I would change. The aim is not to criticize a homework assignment, which met its requirements, but to show where the theory of this topic meets real code.

Here is the route. First come reading files and assigning document identifiers. Then the single line that tokenizes, filters, and stems, and what it does to Reuters-21578. Next the postings representation and what it costs in memory. Finally saving the index and building it in parallel, followed by a table of the changes.

To make the stages concrete, the measurements below run HW01's choices over a larger collection than the assignment's. That collection is Reuters-21578 (Lewis, 1997), the 10,788 news stories that the [[term-statistics|term statistics]] and [[index-compression|index compression]] articles also use. The scripts apply the same NLTK tokenizer, filter, and stemmer, without stop-word removal.

## Reading files

The indexer lists the files in a directory, keeps those ending in `.txt`, and reads each one:

```python
with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
    text = f.read()
```

Specifying UTF-8 is right for most modern text. The `errors='ignore'` argument is the part to watch. It tells Python to drop any bytes that are not valid UTF-8, without reporting them. A file saved in Latin-1 containing *résumé* would be read as *rsum*, the silent deletion described in [[document-delineation|from bytes to documents]]. The program never fails, and the altered terms simply enter the index.

The bytes are easy to inspect. Latin-1 stores *é* as the single byte `0xE9`, which can never stand alone in valid UTF-8. Decoding `r\xe9sum\xe9` with `errors='ignore'` yields `rsum`.

**Check your understanding.** What does decoding the same bytes with `errors='replace'` yield, and why is that more useful?

It yields `r�sum�`. The two replacement characters, U+FFFD, mark exactly where the damage is. The word is still damaged, but now the damage can be counted and reported.

**What I would change:** decode with `errors='replace'`, count the replacement characters in each file, and report files with many of them. Those are almost certainly in another encoding and can be re-read with the right one. Choosing documents by extension suits a directory of `.txt` files. The course project's later requirement to handle several formats calls for a dispatcher that identifies each file's format and passes it to an appropriate text extractor.

## Assigning document identifiers

Each file receives an integer docID in the order the directory listing returns it. Directory listing order is not guaranteed, and it differs between operating systems and file systems. So the same collection can produce different docIDs on different machines, and results then look different even when nothing else has changed.

The two build modes also apply different rules. The single-process build skips empty files. The parallel build, which divides the files among worker processes, does not check for empty files, so they receive docIDs there. The same directory can therefore produce different document counts depending on which mode runs. That in turn changes any statistic that depends on the number of documents, such as [[tf-idf|inverse document frequency]].

**What I would change:** sort the filenames before assigning docIDs, and put the rules for skipping a file in one function that both build modes call.

## Tokenizing and filtering

The core of the indexer is one list comprehension:

```python
tokens = [self.stemmer.stem(word.lower())
          for word in nltk.word_tokenize(text)
          if word.isalpha() and word.lower() not in self.stopwords]
```

This line performs [[tokenization|tokenization]], [[token-normalization|case folding]], [[stop-words|stop-word removal]], and [[stemming-and-lemmatization|stemming]], in the order recommended in the [[stop-words|stop words]] article.

The `isalpha()` filter has a larger effect than it appears to. It keeps only tokens made entirely of letters. The [[tokenization|tokenization article]] opens with a sentence that NLTK's tokenizer splits into fifteen tokens:

> O'Neill's state-of-the-art C++ library wasn't released until 3/20/91 (see www.example.com).

**Check your understanding.** Using the NLTK row of that article's first table, which of the fifteen tokens survive `isalpha()`?

Five: *library*, *was*, *released*, *until*, and *see*. *O'Neill*, *state-of-the-art*, *C++*, the date, and the web address are all discarded, along with the punctuation the filter was meant to remove.

### The filter on a whole collection

On Reuters-21578 the tokenizer produces 1,549,426 tokens.

- The filter keeps the 82.4 percent that are purely alphabetic.
- It removes the 9.9 percent that are pure punctuation, as intended.
- It also removes another 7.7 percent, 119,961 tokens, that contain letters or digits.

Seven in ten of those are numbers, which in a financial newswire carry much of the content: prices, quantities, and dates. The most common of the rest are the possessive *'s*, which NLTK splits off as a token of its own, and the abbreviation *U.S.*, which occurs 4,919 times and is unsearchable after filtering. For the assignment's documents, the filter was a reasonable way to keep the vocabulary clean. For a general collection, it makes names with apostrophes, hyphenated terms, every number, and every technical identifier unsearchable.

**What I would change:** replace the filter with explicit rules. Drop pure punctuation, keep tokens that contain letters or digits, and decide deliberately what to do with apostrophes and hyphens, for example by indexing both the joined form and its parts. The query side must apply exactly the same rules, which leads to the next point.

## Stemming consistently

The stemmer is NLTK's `PorterStemmer()` with no arguments. By default, that class applies NLTK's extensions to the original Porter algorithm. It gives different stems from the original for words such as *dying*, *skies*, *news*, and *ice* (see [[porter-stemmer|the Porter stemmer]]). That is fine, provided queries are stemmed in exactly the same way.

In HW01 the query parser takes the index's stop list, but it creates its own `PorterStemmer()` with the same default settings and repeats the tokenizing and filtering rules in its own code. Rereading it for this article showed a consequence of that duplication that is easy to miss: the parser stems each query term twice. It stems once when it tokenizes the query and again when it looks the term up.

**Check your understanding.** The Porter stemmer turns *university* into `univers`. Does a second pass leave `univers` alone?

No. The stemmer is not idempotent: stemming a stem can shorten it further, and `univers` becomes `univ`. A query for *university* therefore looks up `univ`, which is not in the index, and silently matches nothing. *Decisively* goes from `decis` to `deci` in the same way. Most words survive a second stemming unchanged, which is why the effect went unnoticed in testing.

Reuters-21578 shows how often they do not. Of the collection's 27,959 distinct lowercase words, 1,060 (3.8 percent) have a stem that changes when stemmed again. These words account for 2.0 percent of all word occurrences. For 792 of them the doubly stemmed form is not a term in the index at all, so a query silently matches nothing. The other 268 behave differently, and less visibly, because the second stem is another word's stem. Examples of both kinds:

| Query word | Indexed as | Looked up as | Result |
|---|---|---|---|
| increase | `increas` | `increa` | matches only the misspellings *increaes* and *increas* |
| because | `becaus` | `becau` | no match |
| house | `hous` | `hou` | no match |
| financial | `financi` | `financ` | matches *finance* |
| japanese | `japanes` | `japan` | matches *Japan* |

*Increase* is the most frequent affected word in the collection, and a query for it finds only the few stories in which the wire misspelled it. Querying *japanese* returns the stories that mention *Japan*, which look plausible and hide the difference. In later assignments, as [[designing-a-modular-search-engine|designing a modular search engine]] describes, query processing reached into the index's private preprocessing method to achieve the same guarantee.

**What I would change:** make the analyzer, the combination of tokenizer, filter, stop list, and stemmer, a separate object that is saved with the index. Any program that loads the index then also loads the exact analysis that built it. Queries pass through that one analyzer exactly once.

## Representing postings

The index itself is a Python dictionary mapping each term to a **set** of docIDs:

```python
for term in set(tokens):
    self.index[term].add(doc_id)
```

Sets were a natural choice for the assignment. Python intersects them directly, which made the Boolean queries of the next assignment easy to implement. The representation has three consequences that the rest of the course makes visible:

- **No order.** Sets are unordered. The sorted-list merge described in [[postings-intersection|intersecting postings lists]], and the [[index-compression|gap encoding]] that depends on sorted lists, cannot be applied without sorting first.
- **No term frequencies.** A set records only whether a term occurs in a document, not how often. The separate `term_frequency` counter records each term's collection frequency. That is enough to list the most frequent terms, but not the within-document frequencies that [[tf-idf|TF-IDF]] and [[okapi-bm25|BM25]] need. When the vector space assignment arrived, the index had to be rebuilt to store frequencies. This was a direct instance of the principle from the [[search-engine-architecture|architecture article]] that a ranking function can only use what the index stored, and of the table of posting contents in [[inverted-index|the inverted index]].
- **Memory.** Every Python object carries overhead. On a 64-bit build of CPython, a small integer occupies 28 bytes, an empty dictionary 64, and a set containing a single integer 216. Most terms occur in only one or two documents, as [[term-statistics|Zipf's law]] predicts, so most of the index consists of tiny sets. A docID that would take 4 bytes as a raw integer, or one byte as a [[index-compression|variable byte code]], costs on the order of a hundred bytes in this representation.

**What I would change:** store each postings list as a sorted array of integers with a parallel array of term frequencies, using Python's `array` module or NumPy, and convert to gaps with variable byte encoding when saving.

## Measuring memory

The assignment required reporting the index's memory use. The code walks the index recursively, summing `sys.getsizeof` over every dictionary, set, and integer. It also reports the size of the index when serialized with `pickle`, labeled "Pickled (Compressed) Size".

The recursive measurement is the right approach for Python, since `getsizeof` alone reports only the outer container. The label describes the most visible effect, a smaller file, but pickle is a serialization format, not a compression method. The pickled index is smaller than the in-memory one mainly because it omits Python's per-object overhead. It is also smaller because pickle writes each small integer with a one-byte opcode followed by one or two bytes of value, a crude variable-length code of its own. Compressing it, with a general-purpose compressor such as gzip or with the integer codes of [[index-compression|index compression]], would shrink it much further.

The comparison between in-memory size, serialized size, and compressed size is itself instructive, and worth reporting as separate numbers. For the Reuters-21578 index built HW01's way, with 20,540 terms and 666,541 postings (sizes in megabytes, millions of bytes, rounded to two decimals):

| Representation | Size | Per posting |
|---|---|---|
| Dictionary of sets, in memory (recursive `getsizeof`) | 44.50 MB | 67 bytes |
| Pickle of the same dictionary | 2.25 MB | 3.4 bytes |
| Pickle compressed with gzip, level 9 | 1.34 MB | 2.0 bytes |
| Postings as sorted 32-bit arrays (payload only) | 2.67 MB | 4 bytes |
| Postings as variable byte gaps (payload only) | 0.76 MB | 1.1 bytes |

The in-memory form is about sixty times the size of the variable-byte postings. Most of that is the fixed cost of a Python set for every term. 45.8 percent of the terms occur in only one story, and each of those pays more than two hundred bytes for a container holding a single docID. The last two rows count only the postings, not the dictionary of terms, so they understate a complete index somewhat. The 20,540 terms themselves add 124,199 characters, about 0.12 MB as a single string.

## Saving and loading

The index is saved with `pickle` and can be exported to JSON for inspection. Pickle is convenient but has two drawbacks for anything beyond a course project:

- it is specific to Python;
- loading a pickle file can execute arbitrary code, so a pickled index should never be loaded from an untrusted source.

A simple documented format, such as a dictionary file and a postings file of encoded integers, avoids both problems. It is also the form that the [[index-construction|index construction]] algorithms naturally produce.

## Building in parallel

The parallel mode divides the files into chunks, gives each chunk to a worker process with a starting docID, and merges the workers' partial indexes. It resembles the parsing phase of the distributed indexing described in [[index-construction|index construction]]: workers parse their portions of the collection independently. MapReduce indexing partitions the work by term range and inverts each range in parallel. HW01 instead divides the work by document and merges all the partial indexes in a single process.

Each chunk receives a contiguous range of docIDs, so the merged postings could be kept in docID order if they were stored as sorted lists rather than sets. For a collection of a few thousand short files, the overhead of starting processes and transferring partial indexes between them can outweigh the gain. The benefit appears as collections grow. That is why the later assignments chose between sequential and parallel builds automatically, based on the number of documents.

## Summary of changes

| Stage | HW01 | Revised |
|---|---|---|
| Decoding | UTF-8, invalid bytes silently dropped | UTF-8 with replacement, errors counted and reported |
| Document order | Directory listing order | Sorted filenames |
| Skipping files | Different rules in sequential and parallel builds | One shared rule |
| Token filter | Letters only | Explicit rules for punctuation, digits, apostrophes, and hyphens |
| Analysis | Rules duplicated in index and query parser; queries stemmed twice | Analyzer object saved with the index and applied once to each query |
| Postings | Set of docIDs | Sorted array of docIDs with term frequencies |
| Storage | Pickle | Documented format with gap and variable byte encoding |

None of these changes was needed to complete the assignment. Each becomes necessary once a collection outgrows a homework directory, and each corresponds to a principle from earlier in this topic.

## What we have learned

A working indexer makes every decision this topic describes, often in a single line. On Reuters-21578, HW01's choices showed what each decision does at scale:

- `errors='ignore'` drops undecodable bytes without a trace;
- `isalpha()` removes 7.7 percent of the tokens, most of them numbers;
- a second stemming pass changes the stems of 3.8 percent of the distinct words;
- a dictionary of sets spends about sixty times the bytes of variable-byte postings.

The indexer then becomes the foundation for the [[boolean-retrieval|Boolean retrieval]] assignment that follows. With the index built, how does a system answer a query that combines terms with AND, OR, and NOT? The next topic begins with [[boolean-model|The Boolean Retrieval Model]], which takes up that question.

## References

- Bird, S., Klein, E., and Loper, E. (2009). *Natural Language Processing with Python*. O'Reilly Media.
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapters 1–2. Cambridge University Press.
- Python Software Foundation. *The Python Standard Library*: `pickle`, `array`, and `sys.getsizeof`. https://docs.python.org/3/library/
