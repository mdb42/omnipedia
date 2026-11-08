---
title: Index Construction
summary: Building an inverted index for a collection too large for memory. Why disk access patterns dominate, blocked sort-based indexing, single-pass in-memory indexing, distributed indexing with MapReduce, and keeping an index current as documents are added and deleted.
tags: information retrieval, indexing, inverted index, algorithms, distributed systems
topic: text-processing-and-indexing
---

The [[inverted-index|inverted index]] article built an index by collecting every (term, docID) pair in the collection, sorting them, and grouping the result. For four short documents that is trivial. The Reuters RCV1 collection used throughout Manning, Raghavan, and Schütze's textbook has about 800,000 documents and about 100 million (term, docID) pairs. At four bytes for each term identifier and four for each docID, that is 800 megabytes of pairs to sort, before positions or frequencies are added. A web collection has thousands of times as many. The sorting step that was trivial for four documents becomes the central engineering problem of indexing: how to sort and group far more data than fits in memory.

This article describes the standard algorithms, following Manning, Raghavan, and Schütze (2008, ch. 4). Two build an index on a single machine, one distributes the work across many, and a final group of methods keeps an index up to date as the collection changes.

## Why access patterns matter

Index construction is shaped by one fact about storage: reading data sequentially is far faster than reading it at scattered positions. On a spinning disk, moving the read head to a new position takes several milliseconds, during which tens or hundreds of kilobytes could have been read sequentially. Solid-state drives reduce the gap but do not eliminate it, and memory is faster still. An algorithm that sorts 100 million pairs on disk by accessing them in random order would spend nearly all its time seeking. Efficient construction algorithms therefore do as much work as possible in memory, write data to disk in large sequential blocks, and read it back sequentially.

## Blocked sort-based indexing

**Blocked sort-based indexing** (BSBI) applies the textbook method one memory-sized block at a time (Manning, Raghavan, and Schütze, 2008, §4.2):

1. Divide the collection into blocks small enough that each block's pairs fit in memory.
2. For each block:
   - parse the documents into (termID, docID) pairs, using a dictionary that maps each term to an integer **termID**;
   - sort the pairs in memory;
   - group them into postings lists for that block, and write the block's partial index to disk.
3. **Merge** the block indexes into the final index.

The merge reads all block files simultaneously, a small buffer from each, and repeatedly takes the smallest termID among the buffers. Postings for the same term from different blocks are concatenated, which keeps them in docID order, because the blocks cover increasing ranges of docIDs. A priority queue finds the smallest termID efficiently. Every block file is read once, sequentially, and the final index is written once, sequentially.

For RCV1, Manning, Raghavan, and Schütze describe ten blocks of about ten million pairs each. The cost is dominated by sorting, so the total running time grows as $\Theta(T \log T)$ for $T$ pairs.

BSBI has a weakness: it needs the mapping from terms to termIDs for the whole collection, kept in memory throughout the build. For a very large collection that dictionary may itself be too large, and, as [[term-statistics|Heaps' law]] predicts, it keeps growing as long as new documents arrive.

## Single-pass in-memory indexing

**Single-pass in-memory indexing** (SPIMI), described by Heinz and Zobel (2003), avoids both the global dictionary and the sort of pairs:

1. Process the documents as a stream. For each token, look up its term in a dictionary for the **current block only**. If the term is new to the block, create an empty postings list for it. Append the docID to the term's postings list, unless the list already ends with that docID, in which case only the posting's term frequency, if one is stored, is incremented.
2. When memory is full, sort the block's terms (not its pairs), write the block's dictionary and postings to disk in term order, and start a new block with an empty dictionary.
3. Merge the blocks as in BSBI.

Because each block has its own dictionary of actual terms, no global termID mapping is needed, and blocks can be arbitrarily large given enough memory. Because postings are appended directly to the list for their term, the pairs never need sorting. Only each block's distinct terms are sorted, and there are far fewer of those. Documents are processed in docID order, so each list is already sorted by docID. Building the blocks therefore takes time linear in the collection size, $\Theta(T)$, though the final merge of the blocks adds its own cost. Postings can also be compressed as blocks are written, which reduces the disk traffic of the merge.

The algorithm is simple enough that most straightforward indexers, including the indexers built on a dictionary of lists or sets in course projects, are essentially SPIMI without the block flushing. They work until the collection outgrows memory. The [[building-an-indexing-pipeline|pipeline article]] discusses this in the context of my own homework.

## Distributed indexing

When a collection is too large for one machine to index in reasonable time, construction is distributed. Manning, Raghavan, and Schütze (2008, §4.4) describe indexing with **MapReduce** (Dean and Ghemawat, 2004), a framework that runs a computation in two phases across a cluster:

- In the **map** phase, many **parsers** each process a portion of the collection, called a split. Each parser emits (term, docID) pairs and writes them to local files called **segments**, partitioned by term range. For example, with three partitions, terms beginning *a* to *f* go to one segment, *g* to *p* to a second, and *q* to *z* to a third.
- In the **reduce** phase, each **inverter** is assigned one term range. It collects that range's segment files from every parser, sorts the pairs, and writes the postings for its terms.

The framework handles scheduling, moves data between machines, and restarts tasks that fail. Partitioning by term range produces an index divided by term. As described in [[search-at-scale|search at scale]], large search engines usually serve indexes divided by document instead. The same framework can produce document-partitioned indexes by partitioning on docID, or a term-partitioned index can be reorganized after construction.

## Keeping the index current

Collections change. Documents are added, deleted, and modified, and an index built once and never updated soon becomes stale. Rebuilding from scratch is simple but slow, and a news or web index cannot wait. Manning, Raghavan, and Schütze (2008, §4.5) describe several schemes.

**Auxiliary index.** Keep the large main index on disk and a small **auxiliary index** in memory. New documents are indexed into the auxiliary index. Queries are run against both, and their results are combined. Deleted documents are recorded in an **invalidation bit vector**, one bit per docID, and filtered out of results. A modified document is treated as a deletion followed by an addition. When the auxiliary index fills memory, it is merged into the main index.

The cost of that merge is the problem. Each merge rewrites the entire main index, which keeps growing. If the auxiliary index holds $n$ postings and the collection eventually reaches $T$ postings, there are about $T/n$ merges, each touching up to $T$ postings, so the total work grows as $\Theta(T^2/n)$. For a large and growing collection that is too slow.

**Logarithmic merging.** Instead of a single main index, keep a series of indexes of sizes $n$, $2n$, $4n$, $8n$, and so on, with at most one of each size. When the in-memory index fills, write it to disk as an index of size $n$. If an index of that size already exists, merge the two into one of size $2n$. If one of size $2n$ already exists, merge again into one of size $4n$, and so on, like carrying digits when adding 1 in binary. Each posting is merged at most about $\log_2(T/n)$ times, so the total work falls to $\Theta(T \log(T/n))$. The price is that a query must consult up to $\log_2(T/n)$ indexes instead of two. Lester, Moffat, and Zobel (2005) analyzed a family of such **geometric partitioning** schemes, which let a system trade update cost against query cost.

This is how widely used systems work. Lucene writes new documents into small immutable **segments**, searches all current segments together, marks deleted documents in a per-segment bitmap, and merges segments in the background according to a policy that groups segments of similar size. That is logarithmic merging with refinements. Because a segment's postings are never modified once written, readers can search a fixed snapshot of the segments without locks while new segments are being written, and reopen the index to see newer ones.

**Deletions and statistics.** Deleted documents still occupy space, and their postings still count toward term statistics, until a merge physically removes them. Collection statistics such as document frequency and average document length are therefore approximate between merges. When deletions are few, the error is small, but a collection with heavy deletion should be merged regularly so that its statistics stay accurate.

## Summary

| Method | Main idea | Running time | Needs in memory |
|---|---|---|---|
| In-memory sort | Sort all (term, docID) pairs at once | $\Theta(T \log T)$ | All pairs |
| BSBI | Sort pairs block by block, then merge | $\Theta(T \log T)$ | One block of pairs and the global term-to-termID map |
| SPIMI | Append postings to per-block term lists, then merge | $\Theta(T)$ before the merge | One block's dictionary and postings |
| MapReduce | Parse in parallel, partition by term, invert in parallel | Divided across machines | One split per parser, one partition per inverter |
| Logarithmic merging | Keep indexes of doubling sizes and merge like binary carries | $\Theta(T \log(T/n))$ for updates | The current in-memory index |

The algorithms differ in how they use memory and disk, but they share one goal: the index is built and maintained by sequential passes over large blocks of data. The next article, [[index-compression|index compression]], reduces the size of those blocks, which cuts the disk traffic of every one of these algorithms at the cost of some decoding work.

## References

- Dean, J., and Ghemawat, S. (2004). MapReduce: Simplified data processing on large clusters. In *Proceedings of OSDI 2004*, 137–150.
- Heinz, S., and Zobel, J. (2003). Efficient single-pass index construction for text databases. *Journal of the American Society for Information Science and Technology*, 54(8), 713–729.
- Lester, N., Moffat, A., and Zobel, J. (2005). Fast on-line index construction by geometric partitioning. In *Proceedings of CIKM 2005*, 776–783.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 4. Cambridge University Press.
