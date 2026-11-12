---
title: Index Construction
summary: Building an inverted index for a collection too large for memory. Why disk access patterns dominate, blocked sort-based indexing, single-pass in-memory indexing, distributed indexing with MapReduce, and keeping an index current as documents are added and deleted.
tags: information retrieval, indexing, inverted index, algorithms, distributed systems
topic: text-processing-and-indexing
---

The [[inverted-index|inverted index]] article built an index for the thesis student's four Arctic sentences by collecting their 22 (term, docID) pairs, sorting them, and grouping the result. Reuters-21578 produces 725,793 such pairs. The Reuters RCV1 collection used throughout Manning, Raghavan, and Schütze's textbook has about 800,000 documents and about 100 million pairs. At four bytes for each term identifier and four for each docID, that is 800 megabytes of pairs to sort, before positions or frequencies are added. A web collection has thousands of times as many. The sort that took no time for four sentences becomes the central engineering problem of indexing. How do we sort and group far more data than fits in memory?

This article describes the standard answers, following Manning, Raghavan, and Schütze (2008, ch. 4). Here is the route. First we see why the speed of a disk depends on the order in which it is read, a fact that shapes every algorithm here. Then come two ways to build an index on one machine, blocked sort-based indexing and single-pass in-memory indexing, each traced on the Arctic sentences and measured on Reuters-21578. Next we spread the work across many machines with MapReduce. Finally we keep an index current as documents arrive, and simulate the cost of two ways of doing so.

## Why access patterns matter

Index construction is shaped by one fact about storage: reading data sequentially is far faster than reading it at scattered positions. On a spinning disk, moving the read head to a new position takes several milliseconds. In that time, tens or hundreds of kilobytes could have been read sequentially. Solid-state drives reduce the gap but do not eliminate it, and memory is faster still.

How large is the gap? Assume, for illustration, a disk that needs 5 milliseconds per seek and then transfers 100 megabytes per second.

- Reading RCV1's 800 megabytes of pairs sequentially takes $800 / 100 = 8$ seconds.
- Fetching the same 100 million pairs one at a time from random positions takes $10^{8} \times 5\ \text{ms} = 5 \times 10^{5}$ seconds, nearly six days.

The exact figures vary from device to device, but the ratio of several orders of magnitude does not. An algorithm that sorted 100 million pairs on disk in random order would spend nearly all its time seeking. Efficient construction algorithms therefore do as much work as possible in memory. They write data to disk in large sequential blocks and read it back sequentially.

## Blocked sort-based indexing

The simplest way to obey that rule is to keep the sorting method and apply it to one memory-sized piece at a time. **Blocked sort-based indexing** (BSBI) works this way (Manning, Raghavan, and Schütze, 2008, §4.2):

1. Divide the collection into blocks small enough that each block's pairs fit in memory.
2. For each block:
    - parse the documents into (termID, docID) pairs, using a dictionary that maps each term to an integer **termID**;
    - sort the pairs in memory;
    - group them into postings lists for that block, and write the block's partial index to disk.
3. **Merge** the block indexes into the final index.

The merge reads all block files simultaneously, a small buffer from each, and repeatedly takes the smallest termID among the buffers. A priority queue finds that smallest termID efficiently. Postings for the same term from different blocks are concatenated. That keeps them in docID order, because the blocks cover increasing ranges of docIDs. Every block file is read once, sequentially, and the final index is written once, sequentially.

For RCV1, Manning, Raghavan, and Schütze describe ten blocks of about ten million pairs each. The cost is dominated by sorting, so the total running time grows as $\Theta(T \log T)$ for $T$ pairs.

### BSBI on the Arctic sentences

The four sentences make the steps concrete. After the analysis of the inverted index article (lowercasing, the eight stop words removed, Porter stemming), they are:

| docID | Terms |
|---|---|
| 1 | arctic sea ic declin climat warm |
| 2 | warm climat threaten arctic seabird food |
| 3 | climat model predict warmer winter europ |
| 4 | seabird arctic field guid |

Suppose memory holds only about a dozen pairs, so the collection is processed in two blocks of two documents. BSBI first needs termIDs. Assigning them in order of first appearance gives:

| Term | arctic | sea | ic | declin | climat | warm | threaten | seabird |
|---|---|---|---|---|---|---|---|---|
| termID | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |

| Term | food | model | predict | warmer | winter | europ | field | guid |
|---|---|---|---|---|---|---|---|---|
| termID | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |

This map is global. When block 2 meets *arctic*, it must use the same number, 1, that block 1 used. Each block's pairs are written as (termID, docID), first as parsed, then after sorting:

```text
Block 1 (docs 1, 2), as parsed:
(1,1) (2,1) (3,1) (4,1) (5,1) (6,1) (6,2) (5,2) (7,2) (1,2) (8,2) (9,2)
sorted:
(1,1) (1,2) (2,1) (3,1) (4,1) (5,1) (5,2) (6,1) (6,2) (7,2) (8,2) (9,2)

Block 2 (docs 3, 4), as parsed:
(5,3) (10,3) (11,3) (12,3) (13,3) (14,3) (8,4) (1,4) (15,4) (16,4)
sorted:
(1,4) (5,3) (8,4) (10,3) (11,3) (12,3) (13,3) (14,3) (15,4) (16,4)
```

Grouping each sorted block gives its partial index, which is written to disk:

- Block 1: 1 → 1, 2; 2 → 1; 3 → 1; 4 → 1; 5 → 1, 2; 6 → 1, 2; 7 → 2; 8 → 2; 9 → 2.
- Block 2: 1 → 4; 5 → 3; 8 → 4; 10 → 3; 11 → 3; 12 → 3; 13 → 3; 14 → 3; 15 → 4; 16 → 4.

The merge keeps a priority queue holding the next termID from each block. It pops the smallest, appends that block's postings for the term to the output, and pushes the block's following termID. The first pop is termID 1 from block 1, giving the list (1, 2). The second is termID 1 from block 2, extending it to (1, 2, 4). TermIDs 2, 3, and 4 occur only in block 1 and are copied straight through. TermID 5 then grows from (1, 2) to (1, 2, 3).

**Check your understanding.** How many pops does the whole merge take?

Nineteen: one per (term, block) entry, nine from block 1 and ten from block 2. Only three termIDs, 1 (*arctic*), 5 (*climat*), and 8 (*seabird*), take two pops, because only they occur in both blocks. The final index:

| termID | Term | Postings |
|---|---|---|
| 1 | arctic | 1, 2, 4 |
| 2 | sea | 1 |
| 3 | ic | 1 |
| 4 | declin | 1 |
| 5 | climat | 1, 2, 3 |
| 6 | warm | 1, 2 |
| 7 | threaten | 2 |
| 8 | seabird | 2, 4 |
| 9 | food | 2 |
| 10–14 | model, predict, warmer, winter, europ | 3 each |
| 15–16 | field, guid | 4 each |

The postings are the same as those of the in-memory sort, but the lists come out in termID order, not alphabetical order. A dictionary sorted by term, needed for prefix search, is a separate step. Notice also that the merge never compared docIDs. Every posting of block 1 has a smaller docID than every posting of block 2, so appending block 2's postings after block 1's keeps every list sorted.

At a larger scale, the same procedure runs on Reuters-21578 (Lewis, 1997), tokenized as in the [[term-statistics|term statistics]] article. Its 725,793 distinct (term, document) pairs, in blocks of 100,000 pairs, produce eight block files and an eight-way merge. Each pop from the priority queue then costs about $\log_2 8 = 3$ comparisons.

BSBI has a weakness: it needs the mapping from terms to termIDs for the whole collection, kept in memory throughout the build. For a very large collection that dictionary may itself be too large. And, as [[term-statistics|Heaps' law]] predicts, it keeps growing as long as new documents arrive.

## Single-pass in-memory indexing

Can we drop the global map? **Single-pass in-memory indexing** (SPIMI), described by Heinz and Zobel (2003), avoids both the global dictionary and the sort of pairs. Here is the idea in one sentence: give each block its own dictionary of real terms, and append each posting straight to its term's list instead of sorting pairs.

1. Process the documents as a stream. For each token, look up its term in a dictionary for the **current block only**. If the term is new to the block, create an empty postings list for it. Append the docID to the term's postings list. If the list already ends with that docID, increment only the posting's term frequency, if one is stored.
2. When memory is full, sort the block's terms (not its pairs), write the block's dictionary and postings to disk in term order, and start a new block with an empty dictionary.
3. Merge the blocks as in BSBI.

Each block has its own dictionary of actual terms, so no global termID mapping is needed, and blocks can be arbitrarily large given enough memory. Postings are appended directly to the list for their term, so the pairs never need sorting. Only each block's distinct terms are sorted, and there are far fewer of those. Documents are processed in docID order, so each list is already sorted by docID. Building the blocks therefore takes time linear in the collection size, $\Theta(T)$, though the final merge of the blocks adds its own cost. Postings can also be compressed as blocks are written, which reduces the disk traffic of the merge.

### SPIMI on the same sentences

With the same two blocks, SPIMI never assigns termIDs. Block 1 starts with an empty dictionary and reads document 1. *Arctic*, *sea*, *ic*, *declin*, *climat*, and *warm* are all new to the block, so each gets a list containing 1. Document 2 then appends 2 to the existing lists of *warm*, *climat*, and *arctic*, and creates new lists for *threaten*, *seabird*, and *food*. When memory is full, the block's nine terms, not its twelve postings, are sorted, and the block is written in term order:

| Block 1 (docs 1, 2) | Block 2 (docs 3, 4) |
|---|---|
| arctic → 1, 2 | arctic → 4 |
| climat → 1, 2 | climat → 3 |
| declin → 1 | europ → 3 |
| food → 2 | field → 4 |
| ic → 1 | guid → 4 |
| sea → 1 | model → 3 |
| seabird → 2 | predict → 3 |
| threaten → 2 | seabird → 4 |
| warm → 1, 2 | warmer → 3 |
| | winter → 3 |

Block 2 builds a fresh dictionary that knows nothing of block 1. All ten of its terms are new to it, including *arctic*, *climat*, and *seabird*, which block 1 has already seen. Only the other seven are new to the collection. The merge then works exactly as in BSBI, comparing terms instead of termIDs. It produces the same postings, this time already in alphabetical order. The only sort was of the terms of each block.

**Check your understanding.** The collection has 16 distinct terms. How many dictionary entries do the two SPIMI blocks write between them?

Nineteen, nine plus ten. The three terms that occur in both blocks are written twice. That is the price of forgetting the vocabulary between blocks: a term occurring in several blocks has a dictionary entry in each.

How large is that price on a real collection? Measured on Reuters-21578 in blocks of about 100,000 postings:

| Block | Postings | Terms in this block (SPIMI) | Terms seen so far (BSBI's map) |
|---|---|---|---|
| 1 | 100,129 | 10,851 | 10,851 |
| 2 | 100,002 | 10,564 | 15,252 |
| 3 | 100,061 | 10,972 | 18,815 |
| 4 | 100,223 | 10,623 | 21,529 |
| 5 | 100,113 | 10,793 | 24,046 |
| 6 | 100,052 | 10,762 | 26,228 |
| 7 | 100,045 | 11,342 | 28,548 |
| 8 | 25,168 | 5,080 | 29,187 |

Each SPIMI block holds a dictionary of about 11,000 terms, roughly constant from block to block. The map BSBI must keep in memory grows with the collection instead, as [[term-statistics|Heaps' law]] predicts, to 29,187 terms. Summed over the blocks, SPIMI writes 80,987 dictionary entries, 2.77 times the number of distinct terms, and the merge combines them. For this small collection either approach fits easily in memory. The difference matters when the global vocabulary runs to hundreds of millions of terms, while each block's stays bounded by the block size.

The algorithm is simple enough that most straightforward indexers are essentially SPIMI without the block flushing. That includes the indexers built on a dictionary of lists or sets in course projects. They work until the collection outgrows memory. The [[building-an-indexing-pipeline|pipeline article]] discusses this in the context of my own homework.

## Distributed indexing

What if one machine, however well it uses its disk, is still too slow? Then construction is distributed. Manning, Raghavan, and Schütze (2008, §4.4) describe indexing with **MapReduce** (Dean and Ghemawat, 2004), a framework that runs a computation in two phases across a cluster:

- In the **map** phase, many **parsers** each process a portion of the collection, called a split. Each parser emits (term, docID) pairs and writes them to local files called **segments**, partitioned by term range. For example, with three partitions, terms beginning *a* to *f* go to one segment, *g* to *p* to a second, and *q* to *z* to a third.
- In the **reduce** phase, each **inverter** is assigned one term range. It collects that range's segment files from every parser, sorts the pairs, and writes the postings for its terms.

On the Arctic sentences, with two parsers (documents 1 and 2, and documents 3 and 4) and the three term ranges above:

| Range | Parser 1 | Parser 2 | Inverter output |
|---|---|---|---|
| a–f | (arctic,1) (declin,1) (climat,1) (climat,2) (arctic,2) (food,2) | (climat,3) (europ,3) (arctic,4) (field,4) | arctic → 1, 2, 4; climat → 1, 2, 3; declin → 1; europ → 3; field → 4; food → 2 |
| g–p | (ic,1) | (model,3) (predict,3) (guid,4) | guid → 4; ic → 1; model → 3; predict → 3 |
| q–z | (sea,1) (warm,1) (warm,2) (threaten,2) (seabird,2) | (warmer,3) (winter,3) (seabird,4) | sea → 1; seabird → 2, 4; threaten → 2; warm → 1, 2; warmer → 3; winter → 3 |

Each inverter reads one row, from every parser, and sorts only that row's pairs. The rows are uneven: ten pairs in the first range against four in the middle one. Ranges split by first letter are rarely balanced, because letters begin very different numbers of words and terms differ enormously in frequency. Ranges chosen so that the partitions carry similar amounts of work are better, since the job finishes only when the slowest inverter does.

The framework handles scheduling, moves data between machines, and restarts tasks that fail. Partitioning by term range produces an index divided by term. As described in [[search-at-scale|search at scale]], large search engines usually serve indexes divided by document instead. The same framework can produce document-partitioned indexes by partitioning on docID, or a term-partitioned index can be reorganized after construction.

## Keeping the index current

Every method so far builds an index once. But collections change. Documents are added, deleted, and modified, and an index built once and never updated soon becomes stale. Rebuilding from scratch is simple but slow, and a news or web index cannot wait. Manning, Raghavan, and Schütze (2008, §4.5) describe several schemes.

### The auxiliary index

Keep the large main index on disk and a small **auxiliary index** in memory.

- New documents are indexed into the auxiliary index.
- Queries are run against both indexes, and their results are combined.
- Deleted documents are recorded in an **invalidation bit vector**, one bit per docID, and filtered out of results.
- A modified document is treated as a deletion followed by an addition.

When the auxiliary index fills memory, it is merged into the main index. The cost of that merge is the problem. Here is the idea in one sentence: each merge rewrites the whole main index, and the main index keeps growing, so the total grows with the square of the collection. In symbols, if the auxiliary index holds $n$ postings and the collection eventually reaches $T$ postings, there are about $T/n$ merges. Each touches up to $T$ postings, so the total work grows as $\Theta(T^2/n)$. For a large and growing collection that is too slow.

### Logarithmic merging

Instead of a single main index, keep a series of indexes of sizes $n$, $2n$, $4n$, $8n$, and so on, with at most one of each size. When the in-memory index fills, write it to disk as an index of size $n$. If an index of that size already exists, merge the two into one of size $2n$. If one of size $2n$ already exists, merge again into one of size $4n$, and so on. The pattern is the carrying of digits when 1 is added to a binary number.

Each posting is merged at most about $\log_2(T/n)$ times, so the total work falls to $\Theta(T \log(T/n))$. The price is that a query must consult up to $\log_2(T/n)$ indexes instead of two. Lester, Moffat, and Zobel (2005) analyzed a family of such **geometric partitioning** schemes, which let a system trade update cost against query cost.

The first few flushes show the binary-counter behavior. Write $I_0, I_1, I_2, \dots$ for on-disk indexes of sizes $n, 2n, 4n, \dots$:

| Flush | Before | Merges | After | Postings written | Indexes on disk |
|---|---|---|---|---|---|
| 1 | none | none | $I_0$ | $n$ | 1 |
| 2 | $I_0$ | memory + $I_0$ | $I_1$ | $2n$ | 1 |
| 3 | $I_1$ | none | $I_0, I_1$ | $n$ | 2 |
| 4 | $I_0, I_1$ | memory + $I_0$, then + $I_1$ | $I_2$ | $2n + 4n = 6n$ | 1 |
| 5 | $I_2$ | none | $I_0, I_2$ | $n$ | 2 |
| 6 | $I_0, I_2$ | memory + $I_0$ | $I_1, I_2$ | $2n$ | 2 |
| 7 | $I_1, I_2$ | none | $I_0, I_1, I_2$ | $n$ | 3 |
| 8 | $I_0, I_1, I_2$ | three carries | $I_3$ | $2n + 4n + 8n = 14n$ | 1 |

The set of indexes present after flush $j$ matches the binary digits of $j$: after flush 6, binary 110, there are indexes of sizes $2n$ and $4n$.

**Check your understanding.** Which indexes are on disk after flush 11?

$I_0$, $I_1$, and $I_3$, of sizes $n$, $2n$, and $8n$, because 11 is binary 1011. A query at that moment consults three indexes plus the one in memory.

The total written after eight flushes is $28n$. The auxiliary scheme, rewriting the whole main index at each flush, writes $n + 2n + \dots + 8n = 36n$ over the same eight flushes. The gap is small at first and widens quickly. The auxiliary scheme's total grows with the square of the number of flushes, the logarithmic one only slightly faster than linearly.

### Both schemes on Reuters-21578

Simulating both on Reuters-21578 makes the difference concrete. The stories are added in order, each contributing one posting per distinct term, with an in-memory index of $n = 10{,}000$ postings. The 725,793 postings then cause 72 flushes:

{{figure: merge-cost.svg | Postings written to disk by merges while Reuters-21578 is indexed one story at a time, with room for 10,000 postings in memory. Notice how the two curves part: the auxiliary-index scheme rewrites an ever larger main index at every flush, so its cost grows quadratically, to 26.4 million postings written, 36 times the size of the final index. Logarithmic merging writes 4.5 million, 6.2 times the final size. The lower panel shows the price: the number of separate indexes a query must consult rises and falls with the binary digits of the flush count, reaching six.}}

Both totals agree with the analysis.

- The auxiliary scheme writes about $P^2 / 2n$ postings for a final index of $P$ postings, here $725{,}793^2 / 20{,}000 \approx 26.3$ million.
- Logarithmic merging writes each posting about once per level it passes through, roughly $P \log_2(P/n) \approx 4.5$ million in total (here 4.47 million).

Raising $n$ to 50,000 reduces the auxiliary scheme to 5.3 million postings written and the logarithmic one to 2.1 million. More memory helps both, but it does not change the quadratic shape. In both simulations a merge's cost is counted as the number of postings it writes, including every intermediate result, as in the table above.

This is how widely used systems work. Lucene writes new documents into small immutable **segments** and searches all current segments together. It marks deleted documents in a per-segment bitmap and merges segments in the background, according to a policy that groups segments of similar size. That is logarithmic merging with refinements. A segment's postings are never modified once written. Readers can therefore search a fixed snapshot of the segments without locks while new segments are being written, and reopen the index to see newer ones.

**Deletions and statistics.** Deleted documents still occupy space, and their postings still count toward term statistics, until a merge physically removes them. Collection statistics such as document frequency and average document length are therefore approximate between merges. When deletions are few, the error is small. A collection with heavy deletion should be merged regularly so that its statistics stay accurate.

## Summary

| Method | Main idea | Running time | Needs in memory |
|---|---|---|---|
| In-memory sort | Sort all (term, docID) pairs at once | $\Theta(T \log T)$ | All pairs |
| BSBI | Sort pairs block by block, then merge | $\Theta(T \log T)$ | One block of pairs and the global term-to-termID map |
| SPIMI | Append postings to per-block term lists, then merge | $\Theta(T)$ before the merge | One block's dictionary and postings |
| MapReduce | Parse in parallel, partition by term, invert in parallel | Divided across machines | One split per parser, one partition per inverter |
| Logarithmic merging | Keep indexes of doubling sizes and merge like binary carries | $\Theta(T \log(T/n))$ for updates | The current in-memory index |

## What we have learned

Building an index is sorting under a memory limit, and the disk rewards only long sequential reads and writes. BSBI sorts one block of pairs at a time and merges, but keeps a global term map that grows with the collection. SPIMI gives each block its own dictionary and never sorts pairs, at the cost of writing a term once per block, 2.77 times over on Reuters-21578. MapReduce spreads parsing and inverting across machines. For a changing collection, logarithmic merging cut the merge traffic on Reuters from 26.4 million postings to 4.5 million, at the price of more indexes per query.

Every one of these algorithms moves postings to and from disk, so their cost is set by how many bytes a posting takes. On Reuters-21578 that is 2.9 megabytes as plain 4-byte integers. How small can the postings and the dictionary be made without losing anything, and does making them smaller slow down search? The next article, [[index-compression|Index Compression]], takes up that question.

## References

- Dean, J., and Ghemawat, S. (2004). MapReduce: Simplified data processing on large clusters. In *Proceedings of OSDI 2004*, 137–150.
- Heinz, S., and Zobel, J. (2003). Efficient single-pass index construction for text databases. *Journal of the American Society for Information Science and Technology*, 54(8), 713–729.
- Lester, N., Moffat, A., and Zobel, J. (2005). Fast on-line index construction by geometric partitioning. In *Proceedings of CIKM 2005*, 776–783.
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 4. Cambridge University Press.
