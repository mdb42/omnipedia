---
title: Building an Indexing Pipeline
summary: An ordinary indexing pipeline in Python with NLTK, written plainly and then revised stage by stage, each decision linked to its article and measured on the 10,788 Reuters-21578 stories. Decoding with errors ignored or replaced; docIDs in a fixed order; the `isalpha()` token filter and what it drops; stemming queries once, with the analyzer that built the index; postings as Python sets against sorted arrays with frequencies; memory in Python objects, pickled, gzipped and as variable byte gaps; saving the index; building it in parallel by document. Three worked problems: one word decoded four ways, the filter on a newswire sentence, and what single-story terms cost.
tags: information retrieval, indexing, implementation, Python
parent: text-processing-and-indexing
---

On Reuters-21578 (10,788 stories, 1,549,426 NLTK tokens, no stop list), a plain Python indexer built with NLTK shows what each pipeline decision costs. Reading with `errors='ignore'` turns Latin-1 *résumé* into *rsum*. The `isalpha()` filter drops 7.7 percent of the tokens although they contain letters or digits, seven in ten of them numbers. Stemming query terms twice changes the stem of 1,060 of 27,959 distinct words (3.8 percent), and 792 of those queries then match nothing. A dictionary of Python sets takes 44.50 MB, about sixty times the 0.76 MB of variable-byte postings. Fixes: replacement decoding with error counts, sorted filenames, explicit token rules, one analyzer saved with the index, sorted arrays with frequencies. Limits: one collection, CPython 3.13 and NLTK 3.9.1; retrieval effectiveness is not measured.

A query for *increase* can miss nearly every story about an increase. Index the 10,788 Reuters-21578 news stories with a short Python program built on NLTK, and the word is everywhere in the index, stemmed to `increas`; it is the most frequent word that this failure touches. Yet if the query parser stems each query term twice, once as it tokenizes the query and again as it looks the term up, *increase* is looked up as `increa`. That is the stem of the misspellings *increaes* and *increas*, so the query returns only the few stories in which the wire misspelled the word. No error is raised, and the results look like the results of a rare word.

An **indexing pipeline** is the sequence of stages that turns a directory of files into a searchable [[inverted-index|inverted index]]: decode each file's bytes into characters, give each document an identifier, cut the text into tokens, decide which tokens become which terms, add the terms' postings to the index, and save it. Croft, Metzler and Strohman (2010, §5.6.1, pp. 156–157, Figure 5.8) give the simplest indexer as a few lines of pseudocode: parse each document into tokens, remove the duplicates, and append the document's number to each token's list in a hash table. They note that it serves small tasks, such as indexing less than a few thousand documents, and that it is limited in two ways: every inverted list must fit in memory, and it has no obvious way to run in parallel. Each stage has an article of its own. In a working program the stages meet, and a decision made for one stage decides what the next can do.

This page assumes the articles of [[text-processing-and-indexing|Text Processing and Indexing]], whose decisions it shows inside one ordinary indexer, and links to each for the full treatment rather than repeating it. It is the home of the worked indexing pipeline, of the double-stemming error, and of measuring an index's memory in Python. It follows Croft, Metzler and Strohman (2010, §5.3 and §5.6.1) and Manning, Raghavan and Schütze (2008, §1.2, §1.3, §2.2.1, §3.1 and §4.4), with Bird, Klein and Loper (2009) for NLTK and the Python Standard Library documentation for the library calls. The collection is Reuters-21578 (Lewis, 1997), the 10,788 news stories that [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]] and [[index-compression|Index Compression]] also use, as distributed with NLTK. Every measurement on the pipeline comes from `tools/experiments/indexing/pipeline_checks.py`, which applies the pipeline's NLTK tokenizer, filter and stemmer without stop-word removal; the counts were made with CPython 3.13.5 and NLTK 3.9.1, and another NLTK version changes some of them slightly.

## A plain indexer, stage by stage

The pipeline studied here has the shape of Croft, Metzler and Strohman's simple indexer, written in Python in its most direct form, with a stop list, a query parser and a parallel build added. Each stage exists because the previous one leaves something the next cannot use, and each has a plain version that the rest of the page measures and revises:

1. **Read and decode.** A tokenizer works on characters, and a file holds bytes. The plain version lists a directory, keeps the files ending in `.txt`, and decodes each as UTF-8 with undecodable bytes ignored.
2. **Assign docIDs.** Postings are lists of document numbers, so each document needs one. The plain version numbers the files in the order the directory listing returns them.
3. **Tokenize, filter, fold case, remove stop words, stem.** An index stores terms, and decoded text is a string. The plain version does all five steps in one list comprehension.
4. **Add postings.** A list of terms says nothing about where each occurs. The plain version maps each term to a Python set of docIDs.
5. **Measure and save.** An index held only in memory is lost when the program ends, and rebuilding it takes time. The plain version reports its memory and saves it with `pickle`.
6. **Parse queries.** A query must reach the same terms. The plain version's query parser repeats the analysis in its own code.

The plain version also has a parallel build that divides the files among worker processes. It raises no errors, and most queries return plausible results, because most words survive the second stemming unchanged. The sections below follow its stages in order and show, on Reuters-21578, what each plain choice does at scale.

## Reading files without hiding the damage

Decoding turns a file's bytes into the characters a tokenizer can split. The plain version reads each file this way:

```python
with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
    text = f.read()
```

UTF-8 is the right default for most modern text. The `errors='ignore'` argument tells Python to drop any bytes that are not valid UTF-8, without reporting them. A file saved in Latin-1 containing *résumé* is read as *rsum*, the silent deletion that [[document-delineation|From Bytes to Documents]] describes. The program never fails, and the altered terms simply enter the index.

The bytes show why. Latin-1 stores *é* as the single byte `0xE9`, which cannot stand alone in valid UTF-8. Decoding `r\xe9sum\xe9` with `errors='ignore'` yields `rsum`.

**Example (`errors='replace'`).** Decoding the same bytes with `errors='replace'` yields `r�sum�`. The two replacement characters, U+FFFD, mark exactly where the damage is. The word is still damaged, but now the damage can be counted and reported.

The revised pipeline decodes with `errors='replace'`, counts the replacement characters in each file, and reports the files with many of them. Those files are almost certainly in another encoding, and they can be read again with the right one. Choosing documents by the `.txt` extension suits a directory of plain-text files. A collection in several formats needs, in place of the extension test, a step that identifies each file's format and passes it to a matching text extractor, as [[document-delineation|From Bytes to Documents]] describes.

## Assigning document identifiers in a fixed order

DocIDs come next because the postings will be lists of them. Manning, Raghavan and Schütze (2008, §1.2, p. 7) assign successive integers to documents as they are first encountered, so the order of encounter becomes the order of the docIDs. The plain version encounters files in directory-listing order, and Python's documentation of `os.listdir` says that the list "is in arbitrary order" (Python Software Foundation, `os`). The order can differ between operating systems and file systems, so the same collection can receive different docIDs on different machines, and its results then look different even when nothing else has changed.

The plain version's two build modes also apply different rules for which files count. The sequential build skips empty files. The parallel build does not check, so empty files receive docIDs there. The same directory therefore produces different document counts depending on which mode runs, and every statistic that depends on the number of documents changes with it, such as the [[tf-idf|inverse document frequency]].

The revised pipeline sorts the filenames before assigning docIDs, and puts the rule for skipping a file in one function that both build modes call.

## Tokenizing and filtering: what `isalpha()` removes

Decoded text is one long string, and the index stores terms. The plain version makes them in one list comprehension:

```python
tokens = [self.stemmer.stem(word.lower())
          for word in nltk.word_tokenize(text)
          if word.isalpha() and word.lower() not in self.stopwords]
```

The line performs [[tokenization|tokenization]], a filter, [[token-normalization|case folding]], [[stop-words|stop-word removal]] and [[stemming-and-lemmatization|stemming]]. It checks the stop list after case folding and before stemming, the order whose reasons [[stop-words|Stop Words]] gives, so *The* and *the* both meet the list and the list never has to match stems.

The `isalpha()` filter removes more than it appears to. It keeps only tokens made entirely of letters. [[tokenization|Tokenization]] opens with a sentence that NLTK's tokenizer splits into fifteen tokens:

> O'Neill's state-of-the-art C++ library wasn't released until 3/20/91 (see www.example.com).

**Example (what survives the filter).** Five of the fifteen tokens survive `isalpha()`: *library*, *was*, *released*, *until* and *see*. *O'Neill*, *state-of-the-art*, *C++*, the date, the web address and the split-off pieces *'s* and *n't* are all discarded, along with the three punctuation tokens the filter was meant to remove.

On Reuters-21578, NLTK's tokenizer produces 1,549,426 tokens, and the filter sorts them three ways:

| Tokens | Share | Fate under `isalpha()` |
|---|---|---|
| Purely alphabetic | 82.4% | Kept |
| Pure punctuation | 9.9% | Dropped, as intended |
| Containing letters or digits, not purely alphabetic (119,961) | 7.7% | Dropped |

Seven in ten of the 119,961 tokens in the last row are numbers, which in a financial newswire carry much of the content: prices, quantities and dates. The most common of the rest are the possessive *'s*, which NLTK splits off as a token of its own, and the abbreviation *U.S.*, which occurs 4,919 times and cannot be searched after filtering. On a small directory of plain prose, the filter is a reasonable way to keep the vocabulary clean. On a general collection, it makes names with apostrophes, hyphenated terms, every number and every technical identifier unsearchable. The tokenizer had kept those tokens whole; the filter, written as if the tokenizer emitted only words and punctuation, throws them away.

The revised pipeline replaces the filter with explicit rules. It drops pure punctuation, keeps tokens that contain letters or digits, and decides deliberately what to do with apostrophes and hyphens, for example by indexing both the joined form and its parts. The query side must apply exactly the same rules, and that is where the plain version fails next.

## Stemming queries once, with the analyzer that built the index

The plain version's stemmer is NLTK's `PorterStemmer()` with no arguments. By default that class applies NLTK's extensions to the original Porter algorithm, and it gives different stems from the original for words such as *dying*, *skies*, *news* and *ice*, as [[porter-stemmer|The Porter Stemmer]] tabulates. Either version of the algorithm serves, provided queries are stemmed in exactly the same way: Manning, Raghavan and Schütze (2008, §2.2.1, p. 24) state the rule for tokenization, always to do the exact same tokenization of document and query words, and this page applies the same rule to every later step of the analysis.

The plain version's query parser takes the index's stop list, but it creates its own `PorterStemmer()` with the same default settings and repeats the tokenizing and filtering rules in its own code. The duplication has a consequence that is easy to miss: the parser stems each query term twice, once when it tokenizes the query and again when it looks the term up.

**Example (stemming a stem).** The Porter stemmer turns *university* into `univers`, and a second pass does not leave `univers` alone. The stemmer is not idempotent: stemming a stem can shorten it further, and `univers` becomes `univ`. A query for *university* therefore looks up `univ`, which is not in the index, and silently matches nothing. *Decisively* goes from `decis` to `deci` in the same way. Most words survive a second stemming unchanged, so the error does not show on most queries.

Reuters-21578 shows how often a word does not survive. Of the collection's 27,959 distinct lowercase words, 1,060 (3.8 percent) have a stem that changes when stemmed again, and these words account for 2.0 percent of all word occurrences. ([[porter-stemmer|The Porter Stemmer]] counts 1,134 of 28,390 words, 4.0 percent, for the same collection. It uses a regular-expression tokenizer and the original algorithm, where this count uses the NLTK tokenizer, the letters-only filter and NLTK's default mode.) For 792 of the 1,060 the doubly stemmed form is not a term in the index at all, so a query silently matches nothing. The other 268 fail less visibly, because the second stem is another word's stem. Examples of both kinds:

| Query word | Indexed as | Looked up as | Result |
|---|---|---|---|
| increase | `increas` | `increa` | matches only the misspellings *increaes* and *increas* |
| because | `becaus` | `becau` | no match |
| house | `hous` | `hou` | no match |
| financial | `financi` | `financ` | matches *finance*, *financing* and three other forms of *finance* |
| japanese | `japanes` | `japan` | matches *Japan* |

A query for *increase* finds only the few stories in which the wire misspelled it. A query for *japanese* returns the stories that mention *Japan*, which look plausible and hide the difference. The stem is defined by the stemmer and the number of times it runs, so two copies of the analysis, each correct when written, are enough to break matching.

The revised pipeline makes the **analyzer**, the combination of tokenizer, filter, stop list and stemmer with its mode, a separate object that is saved with the index. Any program that loads the index also loads the exact analysis that built it, and queries pass through that one analyzer exactly once. [[designing-a-modular-search-engine|Designing a Modular Search Engine]] builds such an analyzer as its own component, and weighs the shortcut of letting the query path call the index's private preprocessing method instead. This site's search engine analyzes query words with the same tokenizer, stop list and stemmer functions it used when indexing, as [[how-this-search-works|How This Search Works]] traces on its real index.

## Representing postings: sets against sorted arrays

The terms now go into the index. The plain version maps each term to a Python **set** of docIDs:

```python
for term in set(tokens):
    self.index[term].add(doc_id)
```

The `set(tokens)` call is the step that Croft, Metzler and Strohman's indexer describes as removing duplicate tokens, and the dictionary of sets is their hash table of inverted lists. Python intersects sets directly, so a Boolean AND of two terms is one expression. The representation has three consequences that later stages pay for:

- **No order.** Sets are unordered. Manning, Raghavan and Schütze (2008, §1.3, p. 11) note that the linear merge of two postings lists needs them sorted by a single global ordering, and the sorted-list merge of [[postings-intersection|Intersecting Postings Lists]], with the [[index-compression|gap encoding]] that depends on sorted lists, cannot be applied without sorting first.
- **No term frequencies.** A set records whether a term occurs in a document, not how often. A separate counter of each term's collection frequency is enough to list the most frequent terms, but not to supply the within-document frequencies that [[tf-idf|TF-IDF]] and [[okapi-bm25|BM25]] need, so a ranked model on top of this index needs the index rebuilt; [[search-engine-architecture|The Architecture of a Search Engine]] shows why a ranking function can use only what indexing stored. Croft, Metzler and Strohman (2010, §5.3, p. 131) write that "the inverted file organization is dictated by the ranking function"; [[inverted-index|The Inverted Index]] tabulates what each kind of posting supports.
- **Memory.** Every Python object carries overhead. On a 64-bit build of CPython 3.13, the version these measurements were run with, `sys.getsizeof` reports 28 bytes for a small integer, 64 for an empty dictionary, and 216 for a set containing a single integer. The figures differ between CPython versions. Most terms occur in only one or two documents, as [[term-statistics|Zipf's law]] predicts, so most of the index consists of tiny sets. A docID that would take 4 bytes as a raw integer, or one byte as a [[index-compression|variable byte code]], costs on the order of a hundred bytes in this representation.

The dictionary side has a consequence of its own. A Python dictionary is a hash table: it finds a term in constant expected time, and it cannot enumerate the terms that begin with a given prefix (Manning, Raghavan and Schütze, 2008, §3.1, p. 50). A query such as `mon*` would need the terms in sorted order as well, or one of the indexes described in [[wildcard-queries|Wildcard Queries]].

The revised pipeline stores each postings list as a sorted array of docIDs with a parallel array of term frequencies, using Python's `array` module or NumPy, and converts the docIDs to gaps with variable byte encoding when saving.

## Measuring memory: in memory, serialized and compressed

An index's memory decides when the simple indexer's first limit, every inverted list in memory, is reached, and Python makes it easy to measure wrongly. `sys.getsizeof` counts "only the memory consumption directly attributed to the object", "not the memory consumption of objects it refers to" (Python Software Foundation, `sys`), so on a dictionary it reports only the outer container. The plain version therefore walks the index recursively, summing `sys.getsizeof` over every dictionary, set and integer, which is the right approach. It also reports the size of the index serialized with `pickle`.

The pickled size is not a compressed size, although it is smaller. Pickle is a serialization format. The pickled index is smaller than the in-memory one mainly because it omits Python's per-object overhead. It is also smaller because pickle writes each small integer as a one-byte opcode followed by one or two bytes of value, a crude variable-length code of its own. Compressing it, with a general-purpose compressor such as gzip or with the integer codes of [[index-compression|Index Compression]], shrinks it much further.

The in-memory size, the serialized size and the compressed size answer different questions, so they are worth reporting as separate numbers. For the Reuters-21578 index built the plain way, with 20,540 terms and 666,541 postings (sizes in megabytes, millions of bytes, rounded to two decimals):

| Representation | Size | Per posting |
|---|---|---|
| Dictionary of sets, in memory (recursive `getsizeof`) | 44.50 MB | 67 bytes |
| Pickle of the same dictionary | 2.25 MB | 3.4 bytes |
| Pickle compressed with gzip, level 9 | 1.34 MB | 2.0 bytes |
| Postings as sorted 32-bit arrays (payload only) | 2.67 MB | 4 bytes |
| Postings as variable byte gaps (payload only) | 0.76 MB | 1.1 bytes |

The in-memory form is about sixty times the size of the variable byte postings. Most of that is the fixed cost of a Python set for every term. 45.8 percent of the terms occur in only one story, and each of those pays more than two hundred bytes for a container holding a single docID. The last two rows count only the postings, not the dictionary of terms, so they understate a complete index somewhat. The 20,540 terms themselves add 124,199 characters, about 0.12 MB as a single string, the dictionary-as-a-string layout of [[dictionary-compression|Dictionary Compression]].

## Saving and loading the index

The plain version saves the index with `pickle` and can export it to JSON for inspection. Pickle is convenient, and it has two drawbacks for an index that other programs or other people will load:

- its format is Python-specific, so non-Python programs may not be able to read it (Python Software Foundation, `pickle`);
- unpickling can execute arbitrary code, so a pickled index should never be loaded from an untrusted source (Python Software Foundation, `pickle`: "Only unpickle data you trust").

A simple documented format, such as a dictionary file and a postings file of encoded integers, avoids both problems. It is also the form that the [[index-construction|Index Construction]] algorithms naturally produce. The saved index is also where the analyzer belongs: writing the analyzer's configuration beside the postings is what lets a later program rebuild exactly the analysis the terms came from.

## Building in parallel by document

The plain version's parallel mode divides the files into chunks, gives each chunk to a worker process with a starting docID, and merges the workers' partial indexes. It resembles the parsing phase of the distributed indexing in [[index-construction|Index Construction]], where parsers process their portions of the collection independently. MapReduce indexing then partitions the work by term range and inverts each range in parallel (Manning, Raghavan and Schütze, 2008, §4.4, pp. 75–76). The plain version instead divides the work by document and merges all the partial indexes in a single process, so the merge stays sequential. Because each worker builds its own dictionary, the workers never share the hash table that Croft, Metzler and Strohman (2010, §5.6.1, p. 157) name as the barrier to parallelizing the simple indexer; the price is that merge.

Each chunk receives a contiguous range of docIDs, so the merged postings could be kept in docID order without a sort if they were stored as sorted lists rather than sets. For a collection of a few thousand short files, the cost of starting processes and transferring partial indexes between them can outweigh the gain, and the benefit appears as collections grow; the size at which it pays was not measured here. A pipeline that offers both modes can choose between them by the number of documents, provided both apply the same rule for skipping files.

## The plain and revised pipelines compared

Each revision above follows from the article on its stage. The table sets them side by side:

| Stage | Plain version | Revised |
|---|---|---|
| Decoding | UTF-8, invalid bytes silently dropped | UTF-8 with replacement, errors counted and reported |
| Document order | Directory listing order | Sorted filenames |
| Skipping files | Different rules in sequential and parallel builds | One shared rule |
| Token filter | Letters only | Explicit rules for punctuation, digits, apostrophes and hyphens |
| Analysis | Rules duplicated in index and query parser; queries stemmed twice | Analyzer object saved with the index and applied once to each query |
| Postings | Set of docIDs | Sorted array of docIDs with term frequencies |
| Storage | Pickle | Documented format with gap and variable byte encoding |

## Terms used on this page

- **Indexing pipeline**: the stages that turn files into an inverted index, from decoding to saving.
- **DocID**: the integer that identifies a document in the postings lists.
- **Postings list**: one term's list of the documents that contain it, here as a set or as a sorted array.
- **Analyzer**: the tokenizer, filter, stop list and stemmer (with its mode) applied to documents and queries alike.
- **Idempotent**: giving the same result when applied again to its own output; the Porter stemmer is not.
- **Replacement character**: U+FFFD (�), written by a decoder in place of bytes it cannot decode.
- **Variable byte code**: an integer code that uses as many bytes as a number needs, seven bits of value in each.
- **Serialization**: writing an in-memory structure to a file so that it can be read back; pickle is Python's.

## Worked problems

These three problems are posed on the plain pipeline's choices and are solved with the page's script, `tools/experiments/indexing/pipeline_checks.py`, which checks every answer. Manning, Raghavan and Schütze's exercises on these subjects (2008, chapters 1–2) are worked in the articles on the individual stages.

**Problem 1.** A file stores the word *Zürich* in Latin-1. Give its bytes, and what the plain version's `open(..., encoding='utf-8', errors='ignore')` reads. Then give what `errors='replace'` reads, and what a reader that assumes Latin-1 makes of the same word stored in UTF-8.

*Solution.* The bytes are `5A FC 72 69 63 68`. The plain version reads *Zrich*; with `errors='replace'` the result is *Z�rich*; and UTF-8 bytes read as Latin-1 give *ZÃ¼rich*.

Latin-1 stores each of the six characters in one byte, and *ü* is `FC`. In UTF-8 a byte beginning with the bits `11111` cannot start any sequence, so `FC`, which is `11111100`, is invalid wherever it stands. With `errors='ignore'` the decoder drops it and continues, leaving *Zrich*, a string that looks like a rare word and enters the index as one. With `errors='replace'` the decoder writes one replacement character, U+FFFD, in its place: *Z�rich*. Counting those characters, one here, is the report that the revised pipeline makes. In the other direction, UTF-8 stores *ü* as the two bytes `C3 BC`, and Latin-1 assigns a character to every byte, so no error is raised at all: the reader sees *Ã* and *¼* and produces *ZÃ¼rich*. Decoding the Latin-1 file as Latin-1 gives *Zürich* back intact, which is why the count of replacement characters is used to find the files that need another encoding.

**Problem 2.** Apply the plain version's tokenizing line, without the stop list, to the newswire-style sentence *U.S. oil prices rose 3.5 pct to $18.20 a barrel on Friday, OPEC's highest since mid-1986.* Say which tokens survive, which are lost, and what terms are indexed.

*Solution.* NLTK's tokenizer produces 20 tokens, 12 survive the filter, and the indexed terms are `oil`, `price`, `rose`, `pct`, `to`, `a`, `barrel`, `on`, `friday`, `opec`, `highest`, `sinc`.

| Kind | Tokens | Count |
|---|---|---|
| Alphabetic, kept | oil, prices, rose, pct, to, a, barrel, on, Friday, OPEC, highest, since | 12 |
| Contain letters or digits, dropped | U.S., 3.5, 18.20, 's, mid-1986 | 5 |
| Pure punctuation, dropped | `$` `,` `.` | 3 |

The tokenizer keeps *U.S.* and *mid-1986* whole and splits *OPEC's* into *OPEC* and *'s*. `isalpha()` then rejects every token with a period, digit, apostrophe or hyphen in it. The sentence is about a price, and after filtering it contains neither of its two numbers, nor the year, nor the country. The stemmer lowercases and stems the twelve survivors: *prices* becomes `price` and *since* becomes `sinc`, and the rest are unchanged apart from case. Here 60 percent of the tokens are kept and 25 percent are dropped although they carry content, against 82.4 and 7.7 percent for the whole collection. The sentence was chosen to be dense with figures.

**Problem 3.** In the Reuters index built the plain way, 9,401 of the 20,540 terms occur in a single story. Using the object sizes above, find what their sets cost in memory, and compare with the same postings as variable byte gaps.

*Solution.* The sets alone cost 2.03 megabytes, at least 108 times the variable byte postings. Each of the 9,401 terms has a set holding one docID, and a one-element set occupies 216 bytes: $9{,}401 \times 216 = 2{,}030{,}616$ bytes. That counts only the set objects, not the docID integers they point to or the dictionary's own entries for the terms. As a postings list, each of these terms has a single gap, the docID itself, which is at most 10,788 and so takes one or two bytes in a variable byte code: at most $9{,}401 \times 2 = 18{,}802$ bytes for all of them. The ratio is at least $2{,}030{,}616 / 18{,}802 \approx 108$. These single-story sets are 45.8 percent of the terms but only 4.6 percent of the 44.50 megabytes. The rest is the sets of the other terms, the term strings, the docID integers and the dictionary itself, which together bring the average to 66.8 bytes per posting.

## Each stage inherits the decisions of the stages before it

None of the plain choices raised an error, and each passed its damage to the next stage: a deleted byte became a false term (*rsum*), a filtered number became a query that cannot match (7.7 percent of the tokens), a second stemming changed the stems of 3.8 percent of the distinct words and left 792 of them matching nothing, and the absent frequencies fixed which ranking models the index can serve. The articles of [[text-processing-and-indexing|Text Processing and Indexing]] treat these decisions one at a time; a working indexer makes them all, often in a single line. The stages compose, and what one discards or leaves unrecorded no later stage can recover. The analysis that built the index is part of the index, and a query that does not pass through it once, in the same form, is searching a different index.

The index built here is what query processing reads. [[boolean-model|The Boolean Retrieval Model]] establishes how a system answers a query that combines terms with AND, OR and NOT from such an index, and [[postings-intersection|Intersecting Postings Lists]] shows why the sorted postings of the revised pipeline make that fast. [[designing-a-modular-search-engine|Designing a Modular Search Engine]] builds the shared analyzer as a component and tests it against hand computation. [[search-engine-architecture|The Architecture of a Search Engine]] follows the same bound through every stage of a full engine. [[index-construction|Index Construction]] removes the limit that every postings list fit in memory, and [[how-this-search-works|How This Search Works]] traces the same stages in this site's own engine.

## References

- Bird, S., Klein, E., and Loper, E. (2009). *Natural Language Processing with Python*. O'Reilly Media.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §5.3 (p. 131) and §5.6.1 (pp. 156–157, Figure 5.8). Addison-Wesley. Authors' PDF edition; page numbers follow it.
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §1.2 (p. 7), §1.3 (p. 11), §2.2.1 (p. 24), §3.1 (p. 50) and §4.4 (pp. 75–76), with the exercises of chapters 1–2. Cambridge University Press. Online edition (2009); page numbers follow it.
- Python Software Foundation. *The Python Standard Library*: `os` (`os.listdir`), `pickle`, `array` and `sys` (`sys.getsizeof`). https://docs.python.org/3/library/ (accessed 20 December 2026).
