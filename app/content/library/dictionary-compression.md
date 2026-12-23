---
title: Dictionary Compression
summary: Storing the dictionary of an inverted index compactly enough to keep it in memory, with nothing lost. Fixed-width entries, the dictionary as one string, blocked storage and front coding, each removing a waste the layout before it leaves and each paid for in lookup time; their sizes for Reuters RCV1 and for the 29,187-term Reuters-21578 dictionary; a real block, computer to computerized, front-coded and decoded; why blocks of 16 save nothing over blocks of 8; the sorted, rarely changed dictionary the layouts assume, from prefix omission to web-scale dictionaries and Lucene's block tree; and a worked problem on block size.
tags: information retrieval, indexing, compression, dictionary, front coding
parent: text-processing-and-indexing
---

A lossless change of layout roughly halves an inverted index's dictionary. For the 400,000 terms of Reuters RCV1, fixed-width entries take 11.2 megabytes. One string of terms with 3-byte pointers takes 7.6, blocks of four terms sharing a pointer 7.1, and front coding of prefixes shared in blocks about 5.9, its 1.2-megabyte saving measured by Manning, Raghavan and Schütze (2008, §5.2). On the 29,187 terms of Reuters-21578 the same steps go from 817.2 to 422.5 kilobytes. Blocking with 3-byte pointers saves under 2 bytes per term however large the blocks, and on Reuters-21578 front-coded blocks of 16 are no smaller than blocks of 8. Limits: every saving costs lookup time, since a lookup scans its block, and the layouts assume a sorted dictionary that is not updated in place.

A search engine looks up every query term in its dictionary before it reads any postings. Four neighbors in the sorted dictionary of Reuters-21578 show how much of a plainly stored dictionary is waste: *computer*, *computerised*, *computerization* and *computerized*, of 8, 12, 15 and 12 characters. An array of fixed-width entries gives each of them a 20-byte field for its characters, whatever its length, and spells out the eight letters of *computer* four times. In that layout the whole Reuters-21578 dictionary takes 817.2 kilobytes, and the 400,000-term dictionary of Reuters RCV1 takes 11.2 megabytes (Manning, Raghavan and Schütze, 2008, §5.2.1, p. 91). Front-coded, as below, the four Reuters terms and their lengths fit in 28 bytes, and the whole Reuters dictionary in 422.5 kilobytes.

**Dictionary compression** stores the dictionary of an [[inverted-index|inverted index]], each term with its document frequency and a pointer to its postings list, in fewer bytes and without loss: every term, frequency and pointer can be recovered exactly. It changes how the dictionary is stored, not what it holds, unlike [[token-normalization|case folding]] or [[stemming-and-lemmatization|stemming]], which merge terms for good. The dictionary is much smaller than the postings, and the reason to compress it is memory. Manning, Raghavan and Schütze (2008, §5.2, pp. 90–91) name the number of disk seeks as one of the primary factors in a system's response time. The main goal of compressing the dictionary, in their account, is to keep it, or most of it, in main memory. They name the settings where memory is short: an enterprise server indexing a multiterabyte collection in many languages, phones and onboard computers, fast startup, and memory shared with other programs. The dictionary also keeps growing with the collection, as [[term-statistics|Heaps' law]] describes.

This page assumes [[inverted-index|The Inverted Index]], which defines the dictionary and the postings and proves that binary search in a sorted dictionary of $M$ terms takes at most $\lfloor \log_2 M \rfloor + 1$ steps. Vocabulary sizes come from [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]]. It is the home of the dictionary-as-a-string layout, blocked storage and front coding, with their byte arithmetic. It follows Manning, Raghavan and Schütze (2008, §5.2, pp. 90–95). [[index-compression|Index Compression]] treats the other part of the index, the postings.

## Fixed-width entries leave most of the term field empty

The simplest dictionary is a sorted array of fixed-width entries, searched by binary search. Manning, Raghavan and Schütze (2008, §5.2.1, p. 91, Figure 5.3) give each entry 20 bytes for the term, 4 bytes for its document frequency and 4 bytes for the pointer to its postings list. The term gets 20 bytes because few English terms have more than twenty characters. Four-byte pointers address a space of 4 gigabytes, and larger collections, such as the web, need longer ones (p. 91). At 28 bytes per entry, the 400,000 terms of Reuters RCV1 take $400{,}000 \times 28$ bytes, 11.2 megabytes.

Most of the term field is empty. The average English term is about eight characters long, so on average twelve of the 20 bytes are wasted. A term longer than 20 characters, such as *hydrochlorofluorocarbons*, cannot be stored at all (p. 91). The dictionary of Reuters-21578 (Lewis, 1997) shows both faults. With its text lowercased and cut into runs of letters, as in [[term-statistics|Term Statistics]], it has 29,187 terms averaging 6.99 characters. Four of them are longer than 20 characters, the longest 24. The fixed-width layout takes $29{,}187 \times 28 = 817{,}236$ bytes, 817.2 kilobytes, by this site's script (`tools/experiments/indexing/dictionary_compression.py`; kilobytes here are thousands of bytes, rounded to one decimal).

## The dictionary stored as one string

Dropping the fixed width removes the padding. All the terms, sorted, are written end to end in one long string (Manning, Raghavan and Schütze, 2008, §5.2.1, pp. 91–92, Figure 5.4). Each array entry holds, in place of its term, a pointer to where the term starts in the string. No length needs storing: the next entry's pointer marks where the current term ends. Binary search still runs over the array, whose entries are again of fixed size, and each comparison follows a pointer into the string.

A term pointer must be able to reach every position of the string. The terms of Reuters RCV1 fill about $400{,}000 \times 8 = 3.2$ million characters, and $\log_2 (3.2 \times 10^6) \approx 22$ bits, so a pointer takes 3 bytes (p. 92). Each entry then costs 4 bytes for the document frequency, 4 for the postings pointer, 3 for the term pointer and on average 8 bytes of string, 19 in all. The dictionary takes $400{,}000 \times 19$ bytes, 7.6 megabytes, a third less than the fixed-width 11.2 (p. 92).

On Reuters-21578 the string holds 203,992 characters. A pointer into it needs $\lceil \log_2 203{,}992 \rceil = 18$ bits, so 3 bytes as for RCV1, and each term costs $4 + 4 + 3 + 6.99 = 17.99$ bytes on average: 525.0 kilobytes for the dictionary, by the script.

Per term, what remains beyond the characters is bookkeeping: of the 19 bytes for an RCV1 term, 11 are fixed fields. Zobel, Moffat and Sacks-Davis (1993, §2, p. 291) expressed every index size as a percentage of the raw cost of a lexicon's strings. On their TREC lexicon of 805,590 words, whose strings took 7,348.3 Kb (their Kb are 1,024 bytes) with one terminating byte per word, they note that one four-byte pointer per word would already be "an overhead of 42.8%". The term pointers are the next thing a layout can remove.

## Blocked storage keeps one pointer for every k terms

A term pointer is needed only where a search must start reading the string. Blocked storage groups the sorted terms into blocks of $k$ and keeps a term pointer only for the first term of each block (Manning, Raghavan and Schütze, 2008, §5.2.2, pp. 92–93, Figure 5.5). The pointers no longer mark where each term ends, so each term in the string is preceded by one byte giving its length. The length byte tells a reader how many bytes to skip to reach the next term. A block drops $k - 1$ pointers of 3 bytes and adds $k$ length bytes, a net saving of $3(k - 1) - k = 2k - 3$ bytes per block.

For $k = 4$ the saving is $9 - 4 = 5$ bytes per block of four terms. The 400,000 terms of Reuters RCV1 form 100,000 blocks, which save 500,000 bytes and bring the dictionary from 7.6 to 7.1 megabytes (p. 92). On Reuters-21578, blocks of four bring the 525.0 kilobytes of the string layout to 488.6, by the script.

The saving is paid at lookup. Binary search now finds only the block, and the term is found by reading the block's terms in order, using each length byte to step to the next. Manning, Raghavan and Schütze (p. 93, Figure 5.6) count the steps on a dictionary of eight terms, each assumed equally likely to be sought. Binary search over the eight terms takes about 1.6 steps on average, and with blocks of four it takes 2 steps, 25 percent more.

Larger blocks save more per term, but less with each doubling, and never 2 bytes. Per term the saving is $(2k - 3)/k = 2 - 3/k$ bytes, which approaches 2 as $k$ grows and never reaches it. For RCV1 the dictionary can be brought "arbitrarily close" to $400{,}000 \times (4 + 4 + 1 + 8)$ bytes, 6.8 megabytes, but no lower. Meanwhile the scan within a block grows with $k$, and for large $k$ term lookup becomes "prohibitively slow" (p. 93). Worked Problem 1 below computes the sizes for $k = 8$ and $k = 16$ on a dictionary of a million terms.

## Front coding writes each shared prefix once

Sorting the dictionary puts terms that share a prefix next to each other: [[wildcard-queries|Wildcard Queries]] proves that the terms with a given prefix form one run of the sorted order. Blocked storage still spells the prefix out for every term. Front coding writes it once per block (Manning, Raghavan and Schütze, 2008, §5.2.2, pp. 93–95, Figure 5.7). With blocking alone, the four terms *automata*, *automate*, *automatic* and *automation* are stored as

```text
8automata8automate9automatic10automation
```

which is 40 characters as printed, and 39 bytes as stored, since each length is one byte. Front coding writes the common prefix *automat* once, followed by each term's remaining characters:

```text
8automat*a1◊e2◊ic3◊ion
```

Here `8automat*a` gives the first term, of length 8, with `*` marking the end of the shared prefix *automat*. Each later term is given by the number of its characters after the prefix, a `◊` standing for the prefix, and those characters: `1◊e` is *automate*, `2◊ic` is *automatic* and `3◊ion` is *automation*. In this notation the block shrinks from 40 printed characters to 22. Counted in bytes, it shrinks from 39 to 19. The script stores one byte for the length of the shared prefix in place of the `*`, one length byte for each term and no byte for a `◊`. Manning, Raghavan and Schütze report that front coding brings the RCV1 dictionary to about 5.9 megabytes, saving "another 1.2 MB, as we found in an experiment" (p. 95, Table 5.2). They do not describe the experiment. The 5.9 is the 7.1 megabytes of blocking, itself estimated from average term lengths, less that measured saving.

The Reuters-21578 block of *computer*, *computerised*, *computerization* and *computerized* shows where the savings come from. Blocked, the four terms take $9 + 13 + 16 + 13 = 51$ bytes, one length byte and the characters for each. All four share the prefix *computer*. Front-coded, in the textbook's notation,

```text
8computer*4◊ised7◊ization4◊ized
```

they take 28 bytes: 1 for the prefix length, 9 for the first term with its length byte, and $5 + 8 + 5$ for the other three. The script counts every block of the Reuters-21578 dictionary in the same way: one byte for the length of the shared prefix, the first term in full with its length byte, and each later term as a length byte plus the characters after the shared prefix. Front coding blocks of four brings the whole dictionary from 488.6 kilobytes to 422.5.

**Block prefix or predecessor.** The textbook's Figure 5.7 and this site's script code every term of a block against the prefix that the whole block shares. Brisaboa, Cánovas, Martínez-Prieto and Navarro (2011, §2.4, p. 4) call front coding "the folklore compression technique for lexicographically sorted dictionaries" and describe it in another form. Each entry is encoded against the one before it, as the length of their common prefix and the rest of the entry, in buckets whose first entry is stored whole. On the *computer* block the two forms differ. Coded against its predecessor, *computerization* shares *computeri* with *computerised*, and *computerized* shares *computeriz* with *computerization*, both longer than the *computer* the whole block shares. Every size on this page uses the block-prefix form.

## Decoding a front-coded block

A front-coded block is read from its start, and each term is rebuilt from the shared prefix. **Example (decoding a front-coded block).** The block `8computer*4◊ised7◊ization4◊ized` decodes to *computer*, *computerised*, *computerization* and *computerized*. The leading 8 says that the first term has eight characters. The `*` after *computer* says that all eight belong to the shared prefix. `4◊ised` then says: four more characters, *ised*, appended to the prefix, giving *computerised*. `7◊ization` gives *computerization* and `4◊ized` gives *computerized*. In the textbook's block, `8automat*a1◊e2◊ic3◊ion`, the `*` comes one character before the end of the first term: the prefix is *automat* and the first term is *automata*. The script decodes both blocks and checks the result.

A lookup that lands in a front-coded block must rebuild each term in turn until it finds the one it wants. That is the scan blocking already required, now with the prefix copied in at each step. Brisaboa and colleagues describe the search the same way for their form (2011, §2.4, p. 4). A binary search over the first entries of the buckets finds the bucket, then a sequential scan "rebuilds each element on the fly and compares it with the query". The bucket size sets the trade between time and space.

## Blocks of 16 save nothing over blocks of 8

On Reuters-21578, front coding with blocks of 16 takes 412.3 kilobytes, slightly more than the 412.1 of blocks of 8, while blocking without front coding keeps shrinking as the blocks grow. The table gives the script's sizes, in kilobytes, for both layouts and four block sizes.

| Terms per block, $k$ | Blocking | Blocking and front coding |
|---|---|---|
| 2 | 510.5 | 461.3 |
| 4 | 488.6 | 422.5 |
| 8 | 477.6 | 412.1 |
| 16 | 472.1 | 412.3 |

Two effects pull against each other, and the second wins at $k = 16$. Larger blocks keep fewer term pointers, and that saving is the same with or without front coding: from $k = 8$ to $k = 16$ the blocking column falls by 5.5 kilobytes. But the prefix a block shares must be a prefix of every term in it. So a block's shared prefix is never longer than the shared prefix of either half of the block, and in 1,217 of the 1,824 sixteen-term blocks of Reuters-21578 it is shorter than at least one half's (the script's count). The script prints the blocks that follow the *computer* block. The next four terms, *computerknowledge*, *computerland*, *computers* and *computing*, share only *comput*, and the four after them, *computors*, *computrac*, *coms* and *comsat*, only *com*. A block of eight that joins the first two blocks of four shares *comput*, two letters less than *computer*, and a block of sixteen that reaches *comsat* shares *com*. From $k = 8$ to $k = 16$ front coding saves the same 5.5 kilobytes of pointers and another 1.8 kilobytes of prefix-length bytes, one for each block it no longer has. The shorter shared prefixes add 7.5 kilobytes of characters, and the size rises by 0.2 kilobytes (the script checks all four figures). Every doubling of $k$ also lengthens the scan inside a block.

## The layouts compared on RCV1 and Reuters-21578

On Reuters RCV1, with 400,000 terms, each layout removes a different waste: the padding of a fixed-width field, then most of the term pointers, then the repeated prefixes. The sizes are those of Manning, Raghavan and Schütze (2008, §5.2, Table 5.2, p. 95). The first three follow from average term lengths and are derived on this page; the front-coded size is the one the authors measured.

| Layout | RCV1 size |
|---|---|
| Fixed-width entries | 11.2 MB |
| Dictionary as a string | 7.6 MB |
| String with blocking, $k = 4$ | 7.1 MB |
| Blocking and front coding, $k = 4$ | 5.9 MB |

On the 29,187 terms of Reuters-21578 every size is computed by the script from the terms themselves. Each layout's size is the sum of its parts.

| Layout | Bytes per term (or block) | Total |
|---|---|---|
| Fixed width | 20 + 4 + 4 = 28 | 817.2 kB |
| Dictionary as a string | 4 + 4 + 3 + 6.99 = 17.99 | 525.0 kB |
| Blocking, $k = 4$ | 4 + 4 + 1 length byte + 6.99, plus 3 per block | 488.6 kB |
| Blocking and front coding, $k = 4$ | as above, minus each block's repeated prefixes | 422.5 kB |

(Kilobytes are thousands of bytes, rounded to one decimal.) On both dictionaries the three steps together roughly halve the fixed-width size: 11.2 to about 5.9 megabytes on RCV1, and 817.2 to 422.5 kilobytes on Reuters-21578.

## What the layouts assume: a sorted dictionary that stays put

The layouts above assume a dictionary that is sorted, fits in memory, is of modest size and is not changed in place.

**Sorted and static.** Zobel, Moffat and Sacks-Davis (1993, §5.4, p. 298) observe that keeping a lexicon sorted is, "because of the complexity of update", only feasible if it is static. For sorted, static lexicons they suggest that "prefix-omission can be used within blocks", the characters of the remaining strings compressed and the block pointers compressed too, savings they did not quantify. Prefix omission was older still. Bratley and Choueka (1982) discussed it as a way to reduce the space of a permuted lexicon, as Zobel, Moffat and Sacks-Davis report (1993, §3, p. 292); [[wildcard-queries|Wildcard Queries]] tells that history. Manning, Raghavan and Schütze (2008, §5.2, p. 95) mention schemes with even greater compression built on minimal perfect hashing, a hash function that maps the $M$ terms onto the numbers 1 to $M$ without collisions. It cannot be adapted as terms arrive, because each new term causes a collision and requires a new hash function, so such schemes "cannot be used in a dynamic environment". This page's reading is that the layouts suit a dictionary written once, such as the dictionary of an index built in pieces and merged, which [[index-construction|Index Construction]] and [[updating-an-index|Updating an Index]] describe.

**In memory.** Even compressed, a dictionary may not fit in memory, for a very large collection or on small hardware. Manning, Raghavan and Schütze (p. 95) then partition it onto pages stored on disk and index the first term of each page with a [[wildcard-queries|B-tree]]. Most queries go to disk for their postings anyway. One more seek, to fetch the term's dictionary page, is in their words "a significant, but tolerable increase" in the time a query takes. The arrangement is blocking again, with a disk page as the block (the comparison is this page's).

**Of modest size.** Brisaboa and colleagues (2011, §1, pp. 1–2) note that by Heaps' law, with the exponent usually between 0.4 and 0.6, the dictionary of a terabyte collection "should occupy just a few megabytes". The law, they add, "does not model well the reality of Web search engines": typos, unique identifiers and many languages swell the vocabulary. Their example, ClueWeb09, has close to 200 million different words from a billion web pages in ten languages, a dictionary of "far more than 1GB". They suggest, as a possibility ("perhaps"), that little research had gone into compressing string dictionaries because their space had not been a serious problem, "and at most Front-Coding was sufficient" (p. 3). They tested four large dictionaries, among them the 25,609,784 ClueWeb09 words that occur at least three times (256.36 MB) (§4, p. 9). Front coding with its strings and lengths compressed further by a Hu–Tucker code was "an excellent choice in all cases", with the least space of the methods they tried except on URLs, where Re-Pair was smaller. Plain front coding was "almost everywhere dominated" by the compressed form. Their times are averages over 10 repetitions on one machine, and the version consulted is the authors' preprint.

**In Lucene.** The block-tree terms dictionary of Apache Lucene 10.0 arranges a field's terms in on-disk blocks of, by default, 25 to 48 entries (Lucene documentation, class `Lucene90BlockTreeTermsWriter`). Its terms index is a finite-state transducer that "maps a term prefix to the on-disk block that holds all terms starting with that prefix". A lookup takes the same two steps as in blocked storage, first to a block and then within it, with the block chosen by prefix rather than by a binary search over first terms (the comparison is this page's).

## Terms used on this page

- **Dictionary**: the list of an index's terms, each with its document frequency and a pointer to its postings list.
- **Document frequency**: the number of documents that contain a term.
- **Postings pointer**: the address of a term's postings list, stored in its dictionary entry.
- **Term pointer**: in the string layouts, the position in the dictionary string where a term, or a block of terms, begins.
- **Dictionary as a string**: the layout that writes all the sorted terms end to end in one string and gives each array entry a term pointer into it.
- **Blocked storage**: the layout that keeps one term pointer for each block of $k$ consecutive terms and precedes each term in the string by a length byte.
- **Front coding**: writing the prefix shared within a block once, and each term as its characters after that prefix; in the folklore form, each term is coded against the one before it.
- **Lossless compression**: storage in fewer bytes from which the original can be recovered exactly.

## Worked problems

The problem is adapted from Manning, Raghavan and Schütze's (2008) Exercise 5.2, with a larger dictionary, and solved in our own words. The script `tools/experiments/indexing/dictionary_compression.py` checks its arithmetic, every Reuters-21578 size on this page and both front-coded blocks.

**Problem 1 (block size on a larger dictionary; adapted from Manning, Raghavan and Schütze, 2008, Exercise 5.2).** A dictionary holds 1,000,000 terms laid out as RCV1's: 4 bytes of frequency, a 4-byte postings pointer, a 3-byte term pointer and on average 8 characters per term. Estimate its size with blocked storage for blocks of $k = 8$ and $k = 16$ terms.

*Solution.* The sizes are 17.375 and 17.1875 megabytes. As a string the dictionary takes $4 + 4 + 3 + 8 = 19$ bytes per term, 19 megabytes in all; the term pointer still fits in 3 bytes, since 8 million characters need 23 bits. A block of $k$ terms keeps one 3-byte term pointer instead of $k$, saving $3(k - 1)$ bytes, and adds one length byte for each of its $k$ terms. The net saving per block is $3(k - 1) - k = 2k - 3$ bytes.

- For $k = 8$ the saving is 13 bytes per block, and there are $1{,}000{,}000/8 = 125{,}000$ blocks: $125{,}000 \times 13 = 1{,}625{,}000$ bytes. The dictionary takes $19 - 1.625 = 17.375$ megabytes.
- For $k = 16$ the saving is 29 bytes per block over $62{,}500$ blocks: $1{,}812{,}500$ bytes, leaving $19 - 1.8125 = 17.1875$ megabytes.

The same formula gives 17.75 megabytes for $k = 4$ (5 bytes over 250,000 blocks) and, on RCV1's 400,000 terms, the 7.1 megabytes of the textbook's own blocks of four. Each doubling of $k$ saves less than the one before, 0.375 and then 0.1875 megabytes, while the longest scan inside a block doubles. The saving per term, $(2k - 3)/k$, can never reach 2 bytes, which is why the dictionary can approach 17 megabytes but never reach it.

## A sorted dictionary can omit what its neighbors let a lookup rebuild

Each layout on this page removed bytes that told a lookup nothing it could not work out from what was left. The string layout drops padding and lets the next entry's pointer mark where a term ends. Blocked storage drops term pointers, which counting the length bytes recovers, and front coding drops prefixes that the block's first term already spells. The last two do that recovery at lookup, in a scan that grows with the block, so their space is bought with sequential work on every query term. What makes the recovery possible is the sorted order: the order that lets binary search find a block is the order that puts each term beside the terms most like it. The gain fades as a block reaches past its nearest neighbors, which is why front-coded blocks of 16 are no smaller than blocks of 8 on Reuters-21578. The same order is the layouts' limit, because a dictionary that must stay sorted is cheap to read and costly to change, and the layouts suit one that is written once.

The postings hold most of an index's bytes. [[index-compression|Index Compression]] stores each postings list as the gaps between its docIDs and encodes the gaps with variable-length codes, shrinking the Reuters-21578 postings to about a quarter of their size. A gap, like a term in the folklore form of front coding, is written relative to its predecessor in a sorted list (the comparison is this page's). [[modern-postings-compression|Modern Postings Compression]] covers the codes that replaced those in search engines. [[wildcard-queries|Wildcard Queries]] shows how the same sorted order answers a prefix pattern as one run of the dictionary, and [[updating-an-index|Updating an Index]] derives what it costs to keep an index current when its pieces are written once and merged.

## References

- Apache Software Foundation. *Apache Lucene* 10.0.0 core API documentation: class `Lucene90BlockTreeTermsWriter`. https://lucene.apache.org/core/10_0_0/core/org/apache/lucene/codecs/lucene90/blocktree/Lucene90BlockTreeTermsWriter.html Accessed 20 December 2026.
- Bratley, P., and Choueka, Y. (1982). Processing truncated terms in document retrieval systems. *Information Processing and Management*, 18(5), 257–266. Cited from Zobel, Moffat and Sacks-Davis (1993).
- Brisaboa, N. R., Cánovas, R., Martínez-Prieto, M. A., and Navarro, G. (2011). Compressed string dictionaries. arXiv:1101.5506v1. Authors' preprint; section and page numbers follow it. A later version, with F. Claude added as an author, appeared in *Experimental Algorithms (SEA 2011)*, Lecture Notes in Computer Science 6630, 136–147.
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §5.2 (pp. 90–95, including Figures 5.3–5.7, Table 5.2 and Exercise 5.2). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Zobel, J., Moffat, A., and Sacks-Davis, R. (1993). Searching large lexicons for partially specified terms using compressed inverted files. In *Proceedings of the 19th International Conference on Very Large Data Bases (VLDB 1993)*, Dublin, 290–301.
