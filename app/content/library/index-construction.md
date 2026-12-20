---
title: Index Construction
summary: Building an inverted index for a collection too large for memory. Why the order of disk access sets the design, with the textbook's 2007 hardware figures; blocked sort-based indexing (BSBI) and single-pass in-memory indexing (SPIMI), each costed, traced on four Arctic sentences and measured on Reuters-21578; distributed indexing with MapReduce, its term partitions and its failures; keeping an index current with an auxiliary index or logarithmic merging, whose bound is proved and simulated on Reuters, with Lucene's segments as a working system; what deletions do to collection statistics; three worked problems.
tags: information retrieval, indexing, inverted index, algorithms, distributed systems
parent: text-processing-and-indexing
---

Index construction sorts $T$ (term, docID) pairs under a memory limit. With the textbook's 2007 disk figures, Reuters-RCV1's 100 million pairs take 16 seconds to read in order and nearly six days from scattered positions, so every method sorts in memory and uses the disk sequentially. Blocked sort-based indexing (BSBI) sorts each block of pairs and merges, in $\Theta(T \log T)$, keeping a global term-to-termID map. Single-pass in-memory indexing (SPIMI) gives each block its own dictionary and builds the blocks in $\Theta(T)$. MapReduce spreads the work across machines. For a growing collection, logarithmic merging writes each posting at most $\lfloor \log_2 (T/n) \rfloor + 1$ times: simulated on Reuters-21578 with $n = 10{,}000$, 4.5 million postings written against 26.4 million for an auxiliary index. Limits: costs are counted, not timed; deletions leave statistics approximate until a merge.

Four sentences are indexed in an instant. [[inverted-index|The Inverted Index]] builds an index for the four Arctic sentences by collecting their 22 (term, docID) pairs, sorting them, and grouping the result. The Reuters-21578 news stories produce 725,793 such pairs. Reuters-RCV1, the model collection of Manning, Raghavan and Schütze (2008, §4.2, pp. 69–70), has about 800,000 documents and about 100 million tokens; at four bytes for each term identifier and four for each docID, its pairs take 0.8 gigabytes, before positions or frequencies are added. The same authors' example of a large collection, a billion documents of 1,000 tokens each (Table 4.4, p. 82), has $10^{12}$ tokens, ten thousand times RCV1's (this page's arithmetic). They also note that RCV1 itself could be indexed in memory, with compression, on a server that is not especially large (p. 72); the methods below exist for collections orders of magnitude beyond it. At that scale the sort that took no time for four sentences becomes the central engineering problem of indexing.

**Index construction**, or indexing, is the process that turns a collection into an inverted index; the program or machine that does it is the indexer (Manning, Raghavan and Schütze, 2008, ch. 4, p. 67). Its algorithms, in the same authors' words, are "governed by hardware constraints" (p. 67): how much fits in memory, how fast a disk delivers data in order and out of order, and how many machines are available and how often they fail. Every query a search engine answers reads an index that some indexer built, and how often that index can be rebuilt or updated sets how fresh the answers are.

This page assumes [[inverted-index|The Inverted Index]], which defines postings lists, docIDs and the in-memory construction by sorting, and uses Heaps' law from [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]]. It is the home of blocked sort-based indexing, single-pass in-memory indexing, term-partitioned index construction with MapReduce, and the auxiliary-index and logarithmic-merging schemes, with the bound on logarithmic merging proved. It follows Manning, Raghavan and Schütze (2008, §§4.1–4.5, pp. 67–80) and Croft, Metzler and Strohman (2010, §5.6, pp. 156–165), with Dean and Ghemawat (2004) for MapReduce. The Reuters measurements come from `tools/experiments/indexing/reuters_construction.py` and the Arctic traces from `tools/experiments/indexing/toy_index.py`.

## A disk rewards reading in order

The cost of index construction is set by one property of disk storage: reading data in one sequential run is far faster than reading the same data from scattered positions. On a spinning disk, each move of the read head to a new position, a seek, takes several milliseconds, and no data are transferred while it moves. Manning, Raghavan and Schütze (2008, §4.1, Table 4.1, p. 68) give typical figures for 2007: an average seek of 5 milliseconds and a transfer time of 0.02 microseconds per byte, which is 50 megabytes per second. Their own example: 10 megabytes stored as one chunk take as little as 0.2 seconds to read, and up to $0.2 + 100 \times (5 \times 10^{-3}) = 0.7$ seconds if stored in 100 separate chunks, because the head may have to move 100 times (p. 68). At those rates one seek costs as much time as transferring 250 kilobytes (this page's arithmetic, $5 \times 10^{-3} / (2 \times 10^{-8})$ bytes).

Sorting RCV1's pairs makes the gap concrete.

- Reading its 800 megabytes of pairs sequentially at the Table 4.1 rate takes $8 \times 10^{8} \times 2 \times 10^{-8} = 16$ seconds.
- Fetching the same 100 million pairs one at a time from random positions takes $10^{8} \times 5\ \text{ms} = 5 \times 10^{5}$ seconds, nearly six days, whatever the transfer rate.

The script computes both times. The exact figures vary from device to device; the argument below needs only that scattered access costs orders of magnitude more per byte than sequential access. Two more facts from the same section shape the algorithms. Operating systems read and write whole blocks, commonly of 8 to 64 kilobytes, so reading one byte can cost as much as reading its block. And the processor is free while the disk transfers data, so with an efficient decompression algorithm, reading compressed data and then decompressing them usually takes less time than reading the same data uncompressed (p. 69). An algorithm that sorted 100 million pairs on disk in random order would spend nearly all its time seeking. The algorithms below therefore do as much work as possible in memory, and write and read the disk in large sequential runs.

## Blocked sort-based indexing

Blocked sort-based indexing keeps the in-memory sort of [[inverted-index|The Inverted Index]] and applies it to one memory-sized piece of the collection at a time, which obeys the rule of reading and writing the disk only in order. **Blocked sort-based indexing** (BSBI) works this way (Manning, Raghavan and Schütze, 2008, §4.2, pp. 69–71, Figure 4.2):

1. Divide the collection into blocks small enough that each block's pairs fit in memory.
2. For each block:
    - parse the documents into (termID, docID) pairs, using a dictionary that maps each term to an integer **termID**;
    - sort the pairs in memory;
    - group them into postings lists for that block, and write the block's partial index to disk.
3. **Merge** the block indexes into the final index.

TermIDs replace terms because integers are cheaper to store and compare than strings. The map from terms to termIDs can be built on the fly while the collection is parsed, or in a first pass that collects the vocabulary before a second pass builds the index; all the methods in Manning and colleagues' chapter make a single pass (p. 69).

The merge opens all block files at once, keeps a small read buffer for each and one write buffer for the output, and repeatedly takes the smallest termID among the buffers, using a priority queue (p. 71). Postings for the same term from different blocks are concatenated. Concatenation keeps each list in docID order because the blocks cover increasing ranges of docIDs. Every block file is read once, sequentially, and the final index is written once, sequentially. Croft, Metzler and Strohman (2010, §5.6.2, pp. 157–158) describe the same merge of partial indexes stored in sorted order, and note how little memory it needs: in principle two terms, one posting and a few file pointers, though a real merge reads and writes large chunks to use the disk well. Their partial indexes may each number their documents from the start, so their merge renumbers the documents of the second index (p. 158); BSBI assigns docIDs across the whole collection, and the concatenation needs no renumbering.

For RCV1, Manning, Raghavan and Schütze assume that 10 million pairs fit in memory, which gives ten blocks (p. 71). The single sort of the whole collection has become ten local sorts and one merge.

### What BSBI costs

Every pair is parsed once, sorted once inside its block, and copied once by the merge, and only the sort costs more than a constant per pair.

**The count.** Let $T$ be the number of pairs, $n$ the number of pairs in a block, and $B = \lceil T/n \rceil$ the number of blocks. Let $E$ be the number of (term, block) entries, that is, the number of postings lists in all the block indexes together. Every such list holds at least one pair, so $E \le T$.

1. **Parsing.** Each pair needs one lookup in the term-to-termID map. With a hash table that is constant expected time, so parsing takes $\Theta(T)$ operations.
2. **Sorting.** A comparison sort of a block of $n$ pairs takes $\Theta(n \log n)$ comparisons. Over $B$ blocks that is $\Theta(Bn \log n) = \Theta(T \log n)$.
3. **Merging.** The priority queue holds one entry per block, at most $B$. Each of the $E$ entries is pushed once and popped once, at $O(\log B)$ comparisons each, and each of the $T$ postings is copied once. The merge takes $O(E \log B + T)$.

The total is $\Theta(T \log n) + O(E \log B + T)$. Since $n \le T$, $B \le T$ and $E \le T$, this is $O(T \log T)$. When the number of blocks is fixed, as with the ten blocks of RCV1, $n = T/B$ and $\log n = \log T - \log B$, so the sorting term alone is $\Theta(T \log T)$. That is Manning, Raghavan and Schütze's statement: BSBI has time complexity $\Theta(T \log T)$, because sorting is the step of highest complexity and $T$ bounds the number of items sorted (2008, §4.2, p. 71). They add that the time actually measured is usually dominated by parsing the documents and by the final merge (p. 72). Those are the two steps that read the whole collection and write the whole index, so a count of comparisons is not a prediction of running time.

### BSBI traced on the four Arctic sentences

The four sentences make the steps concrete. After the analysis of [[inverted-index|The Inverted Index]] (lowercasing, the eight stop words removed, Porter stemming), they are:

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

**Example (counting the pops).** The whole merge takes nineteen pops: one per (term, block) entry, nine from block 1 and ten from block 2. This is the quantity $E$ of the cost analysis. Only three termIDs, 1 (*arctic*), 5 (*climat*), and 8 (*seabird*), take two pops, because only they occur in both blocks. The final index:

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

The postings are the same as those of the single in-memory sort, but the lists come out in termID order, not alphabetical order. A dictionary sorted by term, which prefix search needs, takes a separate step. The merge also never compared docIDs. Every posting of block 1 has a smaller docID than every posting of block 2, so appending block 2's postings after block 1's keeps every list sorted.

At a larger scale, the same procedure runs on Reuters-21578 (Lewis, 1997), tokenized as in [[term-statistics|Term Statistics]]. Its 725,793 distinct (term, document) pairs, in blocks of about 100,000 pairs cut at story boundaries, produce eight block files and an eight-way merge. Each pop from the priority queue then costs about $\log_2 8 = 3$ comparisons. In the terms of the cost analysis, $T = 725{,}793$, $B = 8$ and $E = 80{,}987$. Sorting the eight blocks of pairs takes about $\sum n \log_2 n \approx 12.0$ million comparisons, and the merge's priority queue about $E \log_2 B \approx 0.24$ million. The sort is the dominant count, as the analysis says.

BSBI keeps one structure global: the map from terms to termIDs, which must stay in memory for the whole build so that every block numbers *arctic* the same way. Manning, Raghavan and Schütze (2008, §4.3, p. 73) note that for very large collections this structure does not fit in memory. As [[term-statistics|Heaps' law]] describes, the vocabulary also keeps growing for as long as new documents arrive.

## Single-pass in-memory indexing

The global term map is what single-pass in-memory indexing removes. Heinz and Zobel (2003) proposed a single-pass method that does not need the complete vocabulary of the collection in main memory, and built the inverted file in segments to reduce the cost of disk access (their abstract). Manning, Raghavan and Schütze (2008, §4.3, pp. 73–74) present a simplified form as **single-pass in-memory indexing** (SPIMI); they name what they left out, compression and the document frequency and housekeeping data kept with each term (§4.7, p. 83). The idea in one sentence: give each block its own dictionary of real terms, and append each posting straight to its term's list instead of sorting pairs.

1. Process the documents as a stream. For each token, look up its term in a dictionary for the **current block only**, best implemented as a hash table (p. 73). If the term is new to the block, create an empty postings list for it. Append the docID to the term's postings list. If the list already ends with that docID, increment only the posting's term frequency, if one is stored.
2. When memory is full, sort the block's terms (not its pairs), write the block's dictionary and postings to disk in term order, and start a new block with an empty dictionary.
3. Merge the blocks as in BSBI, comparing terms instead of termIDs.

Each block has its own dictionary of actual terms, so no global termID map is needed, and SPIMI "can index collections of any size as long as there is enough disk space available" (p. 73). Postings are appended directly to their term's list, which gives two advantages in Manning and colleagues' account (pp. 73–74). The pairs never need sorting, which makes it faster. And because each list already belongs to a known term, no termID is stored with each posting, which saves memory, so a block can hold more of the collection. A list does not know its final length, so it starts short and doubles its space when full. The doubling wastes some memory, but the authors report the block's total memory still lower than in BSBI (p. 74). The terms must be sorted before a block is written, so that the final merge can be a simple linear scan through each block (p. 74). Documents are processed in docID order, so each list is already sorted by docID. Postings and terms can also be compressed as blocks are written, which lets blocks grow larger still and take less space on disk (p. 74).

### What SPIMI costs

The count has the same three parts as for BSBI, with $T$ now the number of tokens, $m_b$ the number of distinct terms in block $b$, and $E = \sum_b m_b$ the number of dictionary entries written.

1. **Building the blocks.** Each token costs one lookup in the block's hash dictionary and at most one append to a postings list. A list that doubles its allocation when full makes $k$ appends cost $O(k)$ in total, because the copies made at the doublings add up to less than $2k$. So building all the blocks takes $\Theta(T)$ expected operations.
2. **Sorting the terms.** Block $b$ sorts its $m_b$ terms, $\Theta(m_b \log m_b)$ comparisons. Over all blocks that is at most $E \log m_{\max}$, where $m_{\max}$ is the largest block dictionary.
3. **Merging.** As in BSBI, $O(E \log B + T)$.

The total is $\Theta(T) + O(E \log m_{\max} + E \log B)$. Manning, Raghavan and Schütze state SPIMI's time complexity as $\Theta(T)$, on the grounds that no sorting of tokens is required and that all operations are at most linear in the size of the collection (2008, §4.3, p. 74). That holds whenever $E \log (m_{\max} B)$ is $O(T)$, which is the usual case, because vocabularies grow much more slowly than collections ([[term-statistics|Heaps' law]]).

**Example (a common misstatement).** "SPIMI runs in linear time" is true of building the blocks and of typical collections, and it is not a worst-case bound for the whole algorithm. If every token were a new term, then $E = T$, and sorting the terms of the blocks would cost $\Theta(T \log n)$, exactly BSBI's sorting cost. What SPIMI removes is the sorting of *pairs*: it sorts each block's distinct terms instead. On Reuters-21578 in the eight blocks measured below, the term sorts take about $\sum m_b \log_2 m_b \approx 1.08$ million comparisons, against about 12.0 million for BSBI's pair sorts, an eleventh as many.

### SPIMI traced on the four Arctic sentences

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

**Example (dictionary entries written).** The collection has 16 distinct terms, and the two SPIMI blocks write nineteen dictionary entries between them, nine plus ten. The three terms that occur in both blocks are written twice. That is the price of forgetting the vocabulary between blocks: a term occurring in several blocks has a dictionary entry in each, and the merge reunites them.

The price on a real collection can be measured. On Reuters-21578 in blocks of about 100,000 postings:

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

Each full SPIMI block holds a dictionary of about 11,000 terms, roughly constant from block to block. The map BSBI must keep in memory grows with the collection instead, as [[term-statistics|Heaps' law]] predicts, to 29,187 terms. Summed over the blocks, SPIMI writes 80,987 dictionary entries, 2.77 times the number of distinct terms, and the merge combines them. For this small collection either approach fits easily in memory. The difference matters when the global vocabulary runs to tens of millions of terms (44 million in the authors' large collection, Manning, Raghavan and Schütze, 2008, Table 4.4, p. 82), while each block's stays bounded by the block size.

The simplest indexer of all is SPIMI without the flush. Croft, Metzler and Strohman (2010, §5.6.1, pp. 156–157, Figure 5.8) give one: a hash table from each token to an array of document numbers, appended to document by document. They name its two limits. All the inverted lists must fit in memory, and it is sequential, with no obvious way to parallelize it, because every token goes through the one hash table; locking the table would allow parallel parsing but not use more than a handful of processor cores (p. 157). [[building-an-indexing-pipeline|Building an Indexing Pipeline]] measures what such an indexer costs in Python on Reuters-21578: a dictionary of sets takes 44.50 megabytes. SPIMI answers the first limit. The second needs more than one machine.

## Distributed indexing with MapReduce

Distributed indexing answers the limit that SPIMI leaves: a single machine, however well it uses its disk, may still be too slow for a collection such as the web. Manning, Raghavan and Schütze (2008, §4.4, p. 74) state that web search engines therefore build their indexes on clusters, and they describe construction with **MapReduce**, the framework of Dean and Ghemawat (2004). A cluster of commodity machines brings a new constraint: with hundreds or thousands of machines, individual machines fail at any time, so the work must be divided into chunks that can be assigned and, after a failure, reassigned (Manning, Raghavan and Schütze, 2008, §4.4, p. 75). A **master** node does the assigning. The input is cut into **splits**; 16 or 64 megabytes are good sizes, small enough to distribute the work evenly and large enough that there are not too many to manage. Splits are not assigned to machines in advance: each machine receives the next split when it finishes one, and a dead or lagging machine's split is given to another (p. 75; Dean and Ghemawat, 2004, §3.5, give the same range).

The computation runs in two phases (Manning, Raghavan and Schütze, 2008, §4.4, pp. 75–76):

- In the **map** phase, machines called **parsers** each process splits of the collection. Each parser emits (term, docID) pairs and writes them to files on its own disk called **segment files**, one for each **term partition**. For example, with three partitions, terms beginning *a* to *f* go to one segment file, *g* to *p* to a second, and *q* to *z* to a third.
- In the **reduce** phase, machines called **inverters** are each assigned one term partition. An inverter collects that partition's segment files from every parser, sorts the pairs, and writes the postings for its terms.

Traced on the Arctic sentences, with two parsers (documents 1 and 2, and documents 3 and 4) and the three term ranges above:

| Range | Parser 1 | Parser 2 | Inverter output |
|---|---|---|---|
| a–f | (arctic,1) (declin,1) (climat,1) (climat,2) (arctic,2) (food,2) | (climat,3) (europ,3) (arctic,4) (field,4) | arctic → 1, 2, 4; climat → 1, 2, 3; declin → 1; europ → 3; field → 4; food → 2 |
| g–p | (ic,1) | (model,3) (predict,3) (guid,4) | guid → 4; ic → 1; model → 3; predict → 3 |
| q–z | (sea,1) (warm,1) (warm,2) (threaten,2) (seabird,2) | (warmer,3) (winter,3) (seabird,4) | sea → 1; seabird → 2, 4; threaten → 2; warm → 1, 2; warmer → 3; winter → 3 |

Each inverter reads one row, from every parser, and sorts only that row's pairs. The output is the same index as BSBI's and SPIMI's, divided by term among the three inverters. Each segment file is written once by its parser and read once, sequentially, by its inverter, which keeps every read sequential and the network traffic low (p. 77). The merge of the single-machine methods has become the movement of segment files from parsers to inverters.

An inverter's task is itself the problem this page began with. Dean and Ghemawat (2004, §3.1) describe the reduce worker sorting all its intermediate data by key, and using an external sort when the data do not fit in memory. A partition too large for one inverter's memory is sorted on that inverter in blocks, as BSBI sorts a collection; Manning, Raghavan and Schütze assume that each segment file is small enough for one machine (p. 76); their Exercise 4.9 (p. 82) poses the harder case, a single postings list larger than one machine's disk, which no external sort fixes.

**Example (uneven partitions).** The rows of the Arctic trace are uneven: ten pairs in the first range against four in the middle one. The job finishes only when the slowest inverter does, so inverters need segment files of similar sizes, and for a new collection the distribution of terms may not be known in advance (Manning, Raghavan and Schütze, 2008, Exercise 4.10, p. 83). This page's reading of the Arctic rows: ranges cut by first letter balance poorly, because letters begin very different numbers of words and terms differ enormously in frequency. Manning, Raghavan and Schütze chose letter ranges "for ease of exposition", and note that in general key ranges need not correspond to contiguous terms or termIDs (p. 76). Dean and Ghemawat's default partitioning function is a hash of the key modulo the number of partitions, which they report "tends to result in fairly well-balanced partitions" (§4.1). They also recommend many more map and reduce tasks than machines, so that each machine works through many tasks, which balances the load as it runs and spreads a failed machine's work across all the others (§3.5).

A distributed index needs one more global structure: a single map from terms to termIDs, if termIDs are used, now spread across the cluster. Manning, Raghavan and Schütze (2008, §4.4, p. 75) mention a simple solution, a precomputed map for frequent terms copied to every node, with infrequent terms kept as strings, and then assume a consistent map shared by all nodes. Failures are handled by running work again. When a machine fails, its map tasks are run again even if they had finished, because their output sits on the failed machine's own disk, while finished reduce tasks wrote their output to a global file system and are kept (Dean and Ghemawat, 2004, §3.3). Croft, Metzler and Strohman (2010, §5.6.3, p. 163) give the condition that makes this safe: the map and reduce functions are idempotent, giving the same output when run again on the same input. The same condition lets the framework start backup copies of the last slow tasks near the end of a job; [[search-at-scale|Search at Scale]] reports what those backup tasks saved, and how Google's production indexing ran as a chain of such operations.

Partitioning by term range produces an index divided by term. Most large search engines prefer an index divided by document, which can be generated from the term-partitioned one (Manning, Raghavan and Schütze, 2008, §4.4, pp. 74–75), and in the Google indexing system of 2004 one of the five to ten MapReduce operations did exactly that (p. 77). [[search-at-scale|Search at Scale]] compares the two divisions for serving queries.

## Keeping the index current

Every method so far builds an index once, from a collection that does not change. Most collections do change: documents are added, deleted and modified, so new terms enter the dictionary and existing postings lists grow (Manning, Raghavan and Schütze, 2008, §4.5, p. 78). The simplest response is to rebuild the index from scratch periodically. Manning and colleagues call that a good solution when changes are few, a delay before new documents become searchable is acceptable, and there are resources to build the new index while the old one still answers queries (p. 78). When new documents must be searchable quickly, the index has to be updated.

### The auxiliary index

The auxiliary-index scheme keeps a large main index on disk and a small **auxiliary index** in memory (Manning, Raghavan and Schütze, 2008, §4.5, p. 78).

- New documents are indexed into the auxiliary index.
- Queries are run against both indexes, and their results are combined.
- Deleted documents are recorded in an **invalidation bit vector**, one bit per docID, and filtered out of results.
- A modified document is treated as a deletion followed by an addition.

Croft, Metzler and Strohman (2010, §5.6.4, pp. 164–165) describe the same pair of techniques under the names index merging and result merging. Merging a new index into the old one suits updates that come in large batches; for single documents, rewriting the whole index costs too much, and a small separate index searched beside the large one is better, with a deleted-document list checked during query processing.

The order of disk access shapes this scheme too. If each postings list were its own file, a merge would only extend each file, and the auxiliary index would exist to save seeks: writing each new document into the main index separately would take up to one disk seek per distinct term of the document (Manning, Raghavan and Schütze, 2008, §4.5, p. 78). Most file systems cannot efficiently handle very large numbers of files, however, so Manning and colleagues analyze the simplest alternative, the whole index stored as one large file (p. 78).

When the auxiliary index fills memory, it is merged into the main index, and the cost of that merge is the problem. Each merge rewrites the whole main index, and the main index keeps growing, so the total grows with the square of the collection. In symbols, let the auxiliary index hold $n$ postings and let the collection eventually reach $T$ postings, so that there are $j = T/n$ merges. The $k$th merge writes a main index of $kn$ postings. The total written is

$$n + 2n + \cdots + jn = n\,\frac{j(j+1)}{2} = \frac{T^2}{2n} + \frac{T}{2},$$

which is $\Theta(T^2/n)$, the order Manning, Raghavan and Schütze give, since each posting is touched in each of the $T/n$ merges (2008, §4.5, p. 79). For a large and growing collection that is too slow.

### Logarithmic merging

Logarithmic merging removes the quadratic cost by never rewriting a large index to absorb a small one. Instead of a single main index, it keeps a series of indexes of sizes $n$, $2n$, $4n$, $8n$, and so on, with at most one of each size (Manning, Raghavan and Schütze, 2008, §4.5, pp. 79–80, Figure 4.7). When the in-memory index fills, it is written to disk as an index of size $n$. If an index of that size already exists, the two are merged into one of size $2n$. If one of size $2n$ already exists, they are merged again into one of size $4n$, and so on. The pattern is the carrying of digits when 1 is added to a binary number, and Manning and colleagues point out its likeness to the binomial heap (pp. 79–80).

The total work falls to $\Theta(T \log(T/n))$, because each posting is processed once on each of at most $\log_2(T/n)$ levels (Manning, Raghavan and Schütze, 2008, §4.5, p. 80). The price is paid at query time: a query must consult up to $\log_2(T/n)$ indexes instead of two, and very large merges still happen occasionally, less often than before (p. 80). The chapter's further reading names Lucene as one of the first uses of the method (§4.7, p. 84). Lester, Moffat and Zobel (2005) proposed a mechanism of "controlled partitioning" that can be adapted to different balances of insertion and querying (their abstract). Croft, Metzler and Strohman (2010, §5.6.4, p. 165) present it as **geometric partitioning**, in which each index holds about $r$ times as much as the one before; with $r = 2$, ten indexes hold about 1,000 times the data that fits in memory. [[updating-an-index|Updating an Index]] derives the trade between postings written and indexes consulted for any size ratio between levels, and the cost of deletion.

**The bound, proved.** Write $I_i$ for the on-disk index of size $2^i n$, and count a posting as written each time it is part of an index or an intermediate merge result written to disk, as Figure 4.7 of Manning and colleagues writes each intermediate result.

*Claim.* A posting that is in $I_i$ has been written at most $i + 1$ times.

*Proof.* By induction on the flushes. An index $I_0$ created by flushing memory alone holds postings written once, and $0 + 1 = 1$. Otherwise the flush finds $I_0, I_1, \ldots, I_{i-1}$ all present and $I_i$ absent. It merges memory with $I_0$ and writes the result, merges that with $I_1$ and writes the result, and so on, $i$ merges in all, the last of which is the new $I_i$. A posting from memory is written by all $i$ merges, $i$ times. A posting from $I_m$, for $m < i$, had been written at most $m + 1$ times by the induction hypothesis. It joins at the merge with $I_m$ and is written by that merge and the $i - m - 1$ after it, so its count is at most $(m + 1) + (i - m) = i + 1$. $\blacksquare$

An index $I_i$ exists only if $2^i n \le T$, so $i \le \log_2(T/n)$. Every posting is therefore written at most $\lfloor \log_2 (T/n) \rfloor + 1$ times, and the total written is at most $T(\lfloor \log_2 (T/n) \rfloor + 1)$. The claim also bounds the count by the number of flushes. The index $I_i$ is first created at flush $2^i$, so after $j$ flushes every index present has $i \le \log_2 j$, and each posting has been written at most $\lfloor \log_2 j \rfloor + 1$ times. A query consults one index for each 1 in the binary form of $j$, which is also at most $\lfloor \log_2 j \rfloor + 1$. A flush that merges memory and all the carried indexes in one multiway pass writes fewer postings than this cascade; [[updating-an-index|Updating an Index]] counts that variant.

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

**Example (the indexes after flush 11).** After flush 11 the indexes on disk are $I_0$, $I_1$, and $I_3$, of sizes $n$, $2n$, and $8n$, because 11 is binary 1011. A query at that moment consults three indexes plus the one in memory.

The total written after eight flushes is $28n$. The auxiliary scheme, rewriting the whole main index at each flush, writes $n + 2n + \dots + 8n = 36n$ over the same eight flushes. The gap is small at first and widens quickly. After $j$ flushes the auxiliary scheme has written $n\,j(j+1)/2$ postings, which grows with the square of $j$.

The logarithmic total has a closed form when $j$ is a power of two. The table shows the cost of each flush: an odd flush writes $n$, and a flush whose number ends in $v \ge 1$ binary zeros makes $v$ carries and writes $2n + 4n + \cdots + 2^v n = (2^{v+1} - 2)n$. Among the flushes $1, \ldots, 2^k$ with $k \ge 1$:

- $2^{k-1}$ are odd, writing $2^{k-1} n$ in all;
- for each $v$ from 1 to $k - 1$, $2^{k-v-1}$ flushes end in exactly $v$ zeros, writing $2^{k-v-1}(2^{v+1} - 2)n = (2^k - 2^{k-v})n$ in all;
- one flush, the last, ends in $k$ zeros and writes $(2^{k+1} - 2)n$.

The middle group sums to $\left((k-1)2^k - (2^k - 2)\right)n$, using $\sum_{v=1}^{k-1} 2^{k-v} = 2^k - 2$. Adding the three groups,

$$2^{k-1}n + \left((k-2)2^k + 2\right)n + \left(2^{k+1} - 2\right)n = 2^k\left(k + \tfrac{1}{2}\right)n.$$

For $k = 3$ that is $8 \times 3.5\,n = 28n$, the table's total. With $T = 2^k n$ postings indexed, the total is $T(\log_2 (T/n) + \tfrac12)$: each posting is written $\log_2(T/n) + \tfrac12$ times on average, inside the bound of $\log_2(T/n) + 1$ proved above. The script checks the closed form, the cost of every flush and the bound for every $j$ up to 4,096.

### Both schemes simulated on Reuters-21578

A simulation on Reuters-21578 puts numbers on the two schemes. The stories are added in order, each contributing one posting per distinct term, with an in-memory index of $n = 10{,}000$ postings, flushed when it reaches that size. The 725,793 postings then cause 72 flushes:

{{figure: merge-cost.svg | Postings written to disk by merges while Reuters-21578 is indexed one story at a time, with room for 10,000 postings in memory. Notice how the two curves part: the auxiliary-index scheme rewrites an ever larger main index at every flush, so its cost grows quadratically, to 26.4 million postings written, 36 times the size of the final index. Logarithmic merging writes 4.5 million, 6.2 times the final size. The lower panel shows the price: the number of on-disk indexes a query must consult, besides the one in memory, rises and falls with the binary digits of the flush count, reaching six.}}

Both totals agree with the analysis.

- The auxiliary scheme writes about $P^2 / 2n$ postings for a final index of $P$ postings, here $725{,}793^2 / 20{,}000 \approx 26.3$ million, against 26.4 million simulated.
- Logarithmic merging writes each posting about once per level it passes through, roughly $P \log_2(P/n) \approx 4.5$ million in total (here 4.47 million). The proved bound holds as well: with 72 flushes no posting is written more than $\lfloor \log_2 72 \rfloor + 1 = 7$ times, a ceiling of $7P = 5.08$ million.

Raising $n$ to 50,000 reduces the auxiliary scheme to 5.3 million postings written and the logarithmic one to 2.1 million. More memory helps both, but it does not change the quadratic shape. In both simulations a merge's cost is counted as the number of postings it writes, including every intermediate result, as in the table above; the counts are not timings, and they leave out the cost of reading.

### Segments in Lucene

Lucene, the open-source search library, organizes an index in this way, and its documentation shows the scheme in a working system (Apache Lucene 10.0.0 documentation). An index may consist of several **segments**, each "a fully independent index, which could be searched separately"; new documents go into new segments, existing segments are merged, and a search may involve several segments (package `codecs.lucene100`, "Index Segments"). Added documents are buffered in memory and flushed to the directory, and a flush may trigger merges, which by default run in a background thread (`IndexWriter`). Deletions are recorded per segment in a file that says which documents are live (`.liv`, package `codecs.lucene100`). Lucene's default merge policy, `TieredMergePolicy` (`IndexWriterConfig`), "Merges segments of approximately equal size, subject to an allowed number of segments per tier", and weighs each segment by its share of deleted documents, favoring merges that reclaim them. Merging segments of similar size, with a bounded number of each size, is logarithmic merging with refinements; that reading is this page's.

Lucene never reuses a file name: a file saved to the index directory always receives a new name (package `codecs.lucene100`). A reader keeps seeing the index it opened, and sees newer segments only when it is reopened (`IndexWriter`). Each segment also stores its own vectors and nearest-neighbor graph for vector search (the `.vec` and `.vex` files, package `codecs.lucene100`), so the segment scheme of this section applies unchanged to retrieval with learned embeddings, and a merge must produce a graph for the merged segment. For those vector indexes the question of the first section, what must stay in memory and what can be read from disk, returns in [[vector-search-on-disk-and-with-filters|Vector Search on Disk and with Filters]], which stores a nearest-neighbor graph on a solid-state drive.

### Deletions and collection statistics

Deleted documents still occupy space, and their postings still count toward term statistics, until a merge physically removes them. With an invalidation bit vector, a deleted document's postings stay in their lists, so a term's document frequency, counted from postings, includes every deleted document that contains it; the overcount is the number of such documents, and it is small relative to the true count when deletions are few. Average document length is affected the same way. Manning, Raghavan and Schütze (2008, §4.5, p. 80) state the general difficulty: with several indexes and an invalidation bit vector, collection-wide statistics are harder to maintain, and the correct number of hits for a term "is no longer a simple lookup", which affects for example a spelling corrector that picks the alternative with the most hits. Their Exercise 4.12 (p. 83) asks the reader to show the opposite error, from idf computed on the main index alone, with the example of a rare term that suddenly occurs often, such as the name of a tropical storm. The reason (this page's): the main index misses the term's new documents, so its document frequency is too low and its idf too high. A merge repairs the deleted case, because postings of deleted documents are left out when an index is rewritten (Croft, Metzler and Strohman, 2010, §5.6.4, p. 164), which is why Lucene's merge policy favors merges that reclaim deleted documents. Manning and colleagues add that this complexity leads some large search engines to rebuild their indexes from scratch periodically and switch queries to the new index (p. 80).

## How the methods compare

The methods differ in what they keep in memory and in what stays global, a single structure that every part of the work must share. The last column is this page's reading of the sections above.

| Method | Main idea | Running time | Needs in memory | What stays global |
|---|---|---|---|---|
| In-memory sort | Sort all (term, docID) pairs at once | $\Theta(T \log T)$ | All pairs | Everything |
| BSBI | Sort pairs block by block, then merge | $\Theta(T \log T)$ | One block of pairs and the global term-to-termID map | The term-to-termID map |
| SPIMI | Append postings to per-block term lists, then merge | $\Theta(T)$ to build the blocks, plus sorting each block's terms and the merge | One block's dictionary and postings | Nothing until the merge |
| MapReduce | Parse in parallel, partition by term, invert in parallel | Divided across machines | One split per parser, one partition per inverter | The term partitions, and a shared termID map if termIDs are used |
| Logarithmic merging | Keep indexes of doubling sizes and merge like binary carries | $\Theta(T \log(T/n))$ for updates | The current in-memory index | Collection statistics, which queries must assemble across indexes |

## Terms used on this page

- **Index construction** (indexing): turning a collection into an inverted index; the indexer is the program or machine that does it.
- **Seek**: moving a disk's read head to a new position, during which no data are transferred.
- **TermID**: an integer standing for a term, assigned by a global map in BSBI.
- **Block**: the part of the collection processed in memory at one time; its partial index is written to disk.
- **Merge**: combining sorted partial indexes into one by reading each sequentially.
- **BSBI** (blocked sort-based indexing): sort each block's (termID, docID) pairs in memory, write, then merge.
- **SPIMI** (single-pass in-memory indexing): append postings to the lists of a per-block dictionary of terms, sort the terms, write, then merge.
- **MapReduce**: a framework that runs a computation as a map phase and a reduce phase on a cluster, with a master assigning tasks.
- **Split**: a piece of the input assigned to one map task.
- **Parser** and **inverter**: the machines of the map and reduce phases of index construction.
- **Term partition** and **segment file**: a range or set of terms assigned to one inverter, and a parser's file of pairs for one partition.
- **Auxiliary index**: a small in-memory index of new documents, searched beside the main index and merged into it when full.
- **Invalidation bit vector**: one bit per docID marking deleted documents, filtered out of results.
- **Flush**: writing the full in-memory index to disk.
- **Logarithmic merging** (geometric partitioning with ratio 2): indexes of sizes $n, 2n, 4n, \dots$, at most one of each, merged like binary carries.
- **Segment** (Lucene): an independent sub-index; an index is searched across its segments.

## Worked problems

The first problem is adapted from Exercise 4.1 of Manning, Raghavan and Schütze (2008, p. 72), with new numbers. The other two are posed on this page's Arctic sentences and its table of flushes. The script `tools/experiments/indexing/reuters_construction.py` checks every number of Problems 2 and 3; Problem 1's arithmetic is worked in full in its solution.

**Problem 1 (a sort on disk, adapted from Exercise 4.1).** Suppose sorting $T$ pairs takes $T \log_2 T$ comparisons, and that the sort runs on disk with an algorithm not designed for it, so that every comparison costs two disk seeks. With a seek time of 4 milliseconds, how long would the sort take for a collection of $T = 10^9$ pairs, ten times RCV1's?

*Solution.* About $2.39 \times 10^8$ seconds, which is 2,768 days, or about 7.6 years. First, $\log_2 10^9 = 9 \log_2 10 = 29.90$, so the sort makes $10^9 \times 29.90 = 2.99 \times 10^{10}$ comparisons. Each costs two seeks of $4 \times 10^{-3}$ seconds, that is $8 \times 10^{-3}$ seconds. The total is $2.99 \times 10^{10} \times 8 \times 10^{-3} = 2.39 \times 10^8$ seconds, and $2.39 \times 10^8 / 86{,}400 \approx 2{,}768$ days, which divided by 365.25 is about 7.6 years. The same number of comparisons in memory, at the $10^{-8}$ seconds per low-level operation of Table 4.1, would take $2.99 \times 10^{10} \times 10^{-8} \approx 299$ seconds, about five minutes, if each comparison were a single operation. That gap is why BSBI sorts in memory and touches the disk only in sequential passes.

**Problem 2 (queries and a deletion under logarithmic merging).** The four Arctic sentences arrive one at a time, in docID order, at an index that holds $n = 6$ postings in memory and uses logarithmic merging. Document 4 has just been added. (a) Which indexes exist, and how many postings have been written to disk? (b) Answer the query `arctic AND seabird`. (c) Document 2 is then deleted. Answer the query again, and give the document frequency the index reports for `arctic`.

*Solution.* (a) Two indexes are on disk, $I_1$ holding documents 1 and 2 and $I_0$ holding document 3, with document 4 in memory; 24 postings have been written. Documents 1, 2 and 3 have six distinct terms each, so each fills memory and causes a flush. Flush 1 writes document 1 as $I_0$, 6 postings. Flush 2 finds $I_0$ present, merges document 2 with it and writes $I_1$, 12 postings. Flush 3 finds no $I_0$ and writes document 3 as a new $I_0$, 6 postings. That is $6 + 12 + 6 = 24$, and the indexes present match the binary form of 3, which is 11. Document 4 has four postings and stays in memory.

(b) The answer is documents 2 and 4. Each document lives in exactly one index, so the query is answered in each index separately and the results are combined:

| Index | `arctic` | `seabird` | Intersection |
|---|---|---|---|
| $I_1$ (documents 1, 2) | 1, 2 | 2 | 2 |
| $I_0$ (document 3) | absent | absent | none |
| Memory (document 4) | 4 | 4 | 4 |

The union of the three intersections is 2, 4, the same answer the single index of the BSBI trace gives, where `arctic` has postings 1, 2, 4 and `seabird` has 2, 4.

(c) The answer is document 4 alone, and the reported document frequency of `arctic` is still 3. The deletion sets the bit of document 2 in the invalidation bit vector, which becomes 0100 for documents 1 to 4. No postings change. The query runs as before and returns 2, 4. The filter then drops document 2, whose bit is set, and leaves 4. The posting of document 2 is still in $I_1$'s list for `arctic`, so counting postings over the three indexes gives $2 + 0 + 1 = 3$, although only two live documents contain the term. The statistic is corrected when a merge next rewrites $I_1$ and leaves the invalidated document out.

**Problem 3 (sixteen flushes).** For logarithmic merging with flushes of exactly $n$ postings: (a) which indexes are on disk after flush 13; (b) how many postings does flush 12 write, and flush 16; (c) how many postings have been written in all after 16 flushes, and how many would the auxiliary-index scheme have written?

*Solution.* (a) $I_0$, $I_2$ and $I_3$, of sizes $n$, $4n$ and $8n$, because 13 is binary 1101. (b) Flush 12 writes $6n$ and flush 16 writes $30n$. The number 12 is binary 1100, ending in two zeros: memory merges with $I_0$ to write $2n$, and that merges with $I_1$ to write $4n$. The number 16 is binary 10000, ending in four zeros: the four carries write $2n + 4n + 8n + 16n = 30n$, which is $(2^{5} - 2)n$. (c) Logarithmic merging has written $72n$ and the auxiliary scheme $136n$. By the closed form with $k = 4$, the logarithmic total is $2^4 (4 + \tfrac12) n = 72n$. The auxiliary scheme writes $n \times 16 \times 17 / 2 = 136n$. After 16 flushes the auxiliary scheme has written almost twice as much, where after 8 flushes the ratio was $36/28$.

## Local pieces, and a merge that pays for them

Each method on this page meets the same difficulty: the result depends on the whole collection (one sorted order, one dictionary, one current index), and no single resource can hold the whole collection. Each answers it the same way, by doing the work in pieces that fit (a block of pairs in memory, a block's own dictionary, a term partition on one machine, a small index of new documents) and paying to combine them. The postings come out the same whichever way they are built: BSBI, SPIMI and MapReduce produce one index from the Arctic sentences, and the indexes of logarithmic merging answer a query as the single index does (Problem 2). The cost of the pieces appears at the combining step: 2.77 dictionary entries per distinct term for SPIMI on Reuters-21578, segment files carried between machines for MapReduce, 4.47 million postings written and up to six on-disk indexes, plus the one in memory, per query for logarithmic merging. And whatever depends on the whole collection is exact only after the combining: a document frequency counts deleted documents until a merge removes their postings, as a shard's idf in [[search-at-scale|Search at Scale]] departs from the global value until global statistics are shared. That reading, which joins the sections, is this page's.

Every one of these algorithms moves postings to and from disk, so their cost is set by how many bytes a posting takes. On Reuters-21578 that is 2.9 megabytes as plain 4-byte integers. [[dictionary-compression|Dictionary Compression]] and [[index-compression|Index Compression]] show how small the dictionary and the postings can be made without losing anything, and why the smaller postings are usually also faster to read; compressed blocks also let SPIMI hold more of the collection in each block. [[updating-an-index|Updating an Index]] derives the cost of every merge strategy between never merging and always merging, and what deletion costs to reclaim. [[search-at-scale|Search at Scale]] serves the finished index from many machines and follows index construction into Google's production pipeline.

## References

- Apache Software Foundation. *Apache Lucene* 10.0.0 core API documentation: `IndexWriter`, `IndexWriterConfig`, `TieredMergePolicy`, and package `org.apache.lucene.codecs.lucene100` (index file formats). https://lucene.apache.org/core/10_0_0/core/. Accessed 20 December 2026.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §5.6 (pp. 156–165). Addison-Wesley. Authors' PDF edition; page numbers follow it.
- Dean, J., and Ghemawat, S. (2004). MapReduce: Simplified data processing on large clusters. In *Proceedings of OSDI 2004*, 137–150. Authors' preprint ("To appear in OSDI 2004"); section numbers follow it.
- Heinz, S., and Zobel, J. (2003). Efficient single-pass index construction for text databases. *Journal of the American Society for Information Science and Technology*, 54(8), 713–729. Abstract only.
- Lester, N., Moffat, A., and Zobel, J. (2005). Fast on-line index construction by geometric partitioning. In *Proceedings of CIKM 2005*, 776–783. Abstract only.
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 4: chapter introduction (p. 67), §4.1 and Table 4.1 (pp. 68–69), §4.2 and Exercise 4.1 (pp. 69–72), §4.3 (pp. 73–74), §4.4 (pp. 74–78), §4.5 (pp. 78–80), Table 4.4 and Exercises 4.9 and 4.12 (pp. 82–83), §4.7 (pp. 83–84). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
