---
title: Benchmarking Vector Indexes
summary: How approximate nearest neighbor indexes are compared, and what the comparison gives on word vectors. The four axes (recall, query cost, build cost, memory), operating points and the Pareto frontier; how ANN-Benchmarks runs its experiments and what it found; six indexes (k-d tree, locality-sensitive hashing, inverted file, product quantization, IVFADC, HNSW) on 5,000 GloVe vectors over 30 seeds, with the counting convention their ranking depends on; build cost and memory; the comparison at 50,000 and 399,000 vectors; and the size below which an exact scan was faster, or simply better, shown on this site's passage vectors. Worked problems on frontiers, cost accounting and break-even sizes.
tags: information retrieval, vector search, benchmarking, evaluation, nearest neighbor search, recall
parent: vector-search
---

Approximate nearest neighbor indexes are compared by frontiers of operating points in recall, query cost, build cost and memory. On 5,000 GloVe word vectors (NumPy, medians over 30 seeds), reaching a recall@10 of 0.9 cost, per query, HNSW 716 distance computations, re-ranked product quantization 956 equivalents (a scanned code charged a tenth of a distance), an inverted file 1,157 and an exact scan 5,000. The inverted file's share of a scan fell from 23.1 percent at 5,000 vectors to 3.8 percent at 399,000; in wall-clock time it overtook a scan between 10,000 and 20,000 vectors of 100 dimensions. Over 11,264 site passage vectors a scan took about a millisecond and remained the better choice: exact, with nothing to build. Limits: one word-vector set, NumPy code, one loaded machine.

On 5,000 GloVe word vectors, a graph index returns more than nine of a query's ten nearest neighbors, on average, after 716 distance computations. An inverted file needs 1,157, and an exact scan computes all 5,000. By that count the graph of [[hnsw|Hierarchical Navigable Small World Graphs]] wins. Its links, though, take a third as much memory as the vectors, against 2.4 percent for the inverted file's structure, and in the implementation used here the graph took 36 seconds to build against 0.7. And at this size an exact scan answered a query in less than a tenth of a millisecond on the machine used, sooner than an inverted file in all but one of 27 timed rounds. Each index wins on a different quantity, and the winner changes with the size of the collection.

To **benchmark** an index is to measure the trade it offers: how much of the true answer it returns against what a query costs, what the index costs to build, and how much memory it holds. No index has one number. Each has parameters that move it along a curve, so a comparison of two indexes is a comparison of two curves, and which curve looks better depends on the cost that is counted and on the machine that pays it.

This page assumes the indexes it compares, each defined and measured in its own article: the exact scan, the k-d tree and recall@$k$ in [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]], then [[locality-sensitive-hashing|Locality-Sensitive Hashing]], [[inverted-file-indexes-for-vectors|Inverted File Indexes for Vectors]], [[product-quantization|Product Quantization]] and [[hnsw|Hierarchical Navigable Small World Graphs]]. It is the site's home of operating points and the Pareto frontier for vector indexes, of the ANN-Benchmarks tool, and of the size at which an index starts to beat an exact scan. It follows Aumüller, Bernhardsson and Faithfull (2020, §2 to §4) for ANN-Benchmarks and Douze et al. (2026, §3, §5 and Appendix A) for the Faiss authors' account of the trade-offs, both consulted in their arXiv versions (1807.05614v2 and 2401.08281v4), whose section, table and figure numbers the page uses. Every number of the experiments and the worked problems is computed by `tools/experiments/vectors/benchmarking-vector-indexes.py` in the site's repository, which fails if a number it checks is missing from the page; the HNSW counts are read from the runs made for the HNSW article.

## Four axes of an approximate index

An approximate index gives up exactness to save work, so one number cannot describe it. The Faiss authors name the quantities in play as accuracy, search time, memory usage and index building time, and observe that usually only some of them matter: building time does not when a very large number of searches run on a fixed index, and memory does not when the vectors fit in memory several times over (Douze et al., 2026, §3.2 and §3.3). They call the quantities that matter the active constraints, and accuracy is always one, "because if it did not matter, returning random results would be sufficient" (§3.3). The ANN-Benchmarks tool records the size of an index, its build time, the time of each query and the number of distance computations (Aumüller, Bernhardsson, and Faithfull, 2020, Table 1), although, as its authors note, "none of the currently included algorithms report the number of distance computations" (§2.2). This page uses the four axes in the following form.

- **Recall@10** is the share of the ten true nearest neighbors among the ten returned, averaged over the queries, as [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]] defines it; the Faiss authors write it 10-recall@10 (§3.2). It is measured against exact search, not against relevance judgments. A returned vector counts if it is one of the true nearest, whether or not it would serve a reader; the Faiss authors call accuracy against exact search "an intermediate goal", because the end result also depends on how well the distance matches what the application wants matched (§3.2), and the relevance-based recall of [[ranked-retrieval-evaluation|Evaluating Ranked Results]] asks that second question.
- **Query cost** is usually measured in **queries per second** (QPS), the number of queries answered in a second of wall-clock time. That is what a user of the index feels, and it depends on the processor, the memory, the compiler and the care of the programmer. The indexes compared here are written in NumPy for reading, not for speed, and were measured on a shared machine. So the primary cost on this page is a count that does not depend on the machine, the number of **distance computations** per query, which the ANN-Benchmarks authors call "more suited for comparing algorithms on a more abstract level" (§3.1). Wall-clock time is a secondary figure, given in relative terms.
- **Build cost** is the work of constructing the index, in distance computations and, secondarily, in seconds.
- **Memory** is the bytes the index holds beyond the vectors, and whether it needs the vectors at all.

A count of distance computations is a model of the cost, not the cost. It treats every comparison alike and leaves out everything that is not a comparison, and the sections below find where that model and the clock part ways.

## Operating points and the Pareto frontier

Every index has parameters of two kinds. **Build parameters** fix the structure: the number of cells of an inverted file, the number of links per element of a graph. **Query parameters** can be changed for each query on a built index: the number of cells probed, the size of the candidate list. One setting of all the parameters, with the recall and the cost it produces, is an **operating point**. Sweeping a query parameter traces a curve of operating points for one built index.

An operating point is **dominated** if another point of the same index has at least its recall at no more than its cost, and is better in one of the two. The points that are not dominated form the **Pareto frontier** of the index: for each cost, the best recall the index reaches, and for each recall, the least it costs. Comparing indexes means comparing frontiers. The Faiss authors define the same set as the settings "that are the fastest for a given accuracy, or equivalently, that have the highest accuracy for a given time budget" (Douze et al., 2026, §3.4), and ANN-Benchmarks plots it by default (Aumüller, Bernhardsson, and Faithfull, 2020, §3.7).

Finding a frontier is itself a search. With one query parameter it is a sweep over its values. With several, the settings to try multiply, and the Faiss authors prune them using the fact that each parameter moves speed and accuracy in opposite fixed directions: in the example of their Figure 1, an index with three parameters had 5,808 combined settings, of which 398 were run and 87 were Pareto-optimal (§3.4). The experiments on this page sweep one query parameter per built index, or two for IVFADC, over a fixed grid. Worked problem 1 below computes a frontier by hand, and the comparison on 5,000 vectors ends with a dominated point taken from its own numbers.

## How ANN-Benchmarks runs a comparison

ANN-Benchmarks is a benchmarking tool for in-memory approximate nearest neighbor implementations, described by Aumüller, Bernhardsson and Faithfull (2020). This section reports its design as the paper gives it. The tool may have changed since the paper was written, and nothing here is a claim about its present state.

**What is compared.** The authors "are explicitly comparing algorithm implementations", since two implementations of the same algorithm can perform differently (§3.1). Each library is installed by a build file, most of which fetch the latest version from the library's repository (§3.1), and it needs only a small interface: configure parameters, receive the data, answer queries (§3.1). The framework stores every run's returned neighbors and times, and computes the quality measures from them afterward, so adding a measure means writing a short function over stored results (§3.6).

**Data and truth.** Each dataset file holds the data points, the query points, the distance measure, and the true 100 nearest neighbors of each query with their distances (§3.2). Most datasets take a pseudorandomly selected ten thousand points out of the data as queries; others come with their own query sets (§3.2). The paper's evaluation uses seven datasets (Table 3), among them one million SIFT image descriptors of 128 dimensions under Euclidean distance and 1,183,514 GloVe word vectors of 100 dimensions under the angular distance. The GloVe vectors of this page are a different release, 400,000 words of 100 dimensions.

**Recall by distance.** Their recall counts a returned point as correct if its distance to the query is at most the distance of the true $k$th neighbor, which treats points at equal distances alike, and an approximate version accepts points within a factor $1 + \varepsilon$ of that distance (§2.1). [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]] compares these with the definition by identity used on this site; on data without ties the two agree, and the paper replaces the intuitive definition because it is fragile when distances tie (§2.1).

**Configurations.** A configuration file lists, for each implementation, the build arguments and the query arguments to try, and the framework expands their combinations. For each combination of build arguments it builds one structure, then runs the whole query set once for each combination of query arguments, so a built structure is reused across query settings (§3.3).

**The experiment loop.** Each implementation runs in its own container, restricted by default to a single processor in a single thread, which "makes the comparison between implementations fairer, since all implementations run on the same grounds" (§3.5). Queries are sent one at a time, and the time of each is recorded (§3.4, §3.6). Memory is measured as the growth of the process while the structure is built (§3.4). A run is stopped if it exceeds a time limit (§3.4); in the paper's evaluation each parameter setting was given five hours to build the index and answer the queries (§4). A separate batch mode hands over all queries at once and gives the implementation all of the machine, the mode the authors call particularly useful on graphics processors, and its results are always shown apart from the others (§3.5, §3.7).

**Presentation.** The standard plot shows recall on the horizontal axis and queries per second, on a logarithmic scale, on the vertical, one line per implementation, each line the Pareto frontier over all of that implementation's runs (§3.7, Figure 4). Other figures plot the index size divided by the queries per second against recall (Figure 5), and the shortest build time of an index reaching a recall of at least 0.9 (Figure 10).

This page's measurements keep three features of that design, as the site's choice: the truth is computed once by exact search and shared by all indexes, every index answers the same queries, and each index is reported by its frontier, not by a single point.

## What ANN-Benchmarks found

The paper's summary (§4.5) is that graph-based implementations gave "by far the best performance on most of the datasets", with HNSW often the fastest, and that their downside was the long time needed to build them. For "small and quick-to-build" indexes, it names the inverted file of Faiss as a suitable choice that still answers queries well. On their GloVe set at ten neighbors, HNSW was the fastest over all recall values, and the Faiss inverted file "comes in at third place, only losing to the other graph-based approaches at very high recall values" (§4.2). The authors add that the implementations usually agreed on which datasets were hard and on their order relative to each other, with exceptions (§4.2, §4.5), and two of the exceptions concern HNSW and the inverted file, both measured on this page.

- **A dataset built against global structure.** In the synthetic Rand-Euclidean set, every query has a few close neighbors planted among points with no global structure. Three graph-based implementations solved it easily, but no tested setting of HNSW reached a recall beyond 0.86, and SW-Graph failed too; the authors read this as the "small-world" structure of those two methods hurting performance on such data. The same set was "very easy" for Annoy, a tree-based implementation, and for the Faiss inverted file (§4.2).
- **A text-derived dataset.** On NYTimes, built from TF-IDF descriptors embedded in 256 dimensions by a Johnson–Lindenstrauss transform, the Faiss inverted file did not achieve a recall above 0.7 at the tested settings (§4 and Table 3; the recall in §4.2).

On build time, for the shortest build of an index reaching a recall@10 of at least 0.9 on their GloVe data, the paper reports about 2 seconds for the Faiss inverted file and almost 5 hours for HNSW in one library, and adds that the HNSW implementation in Faiss built an index of that recall in 1,700 seconds (§4.3, Figure 10). The same paragraph notes that the inverted file needed a larger index, taking around 13 seconds to build, for the query speeds of its main plot. The pair of HNSW times is the paper's point about implementations in one line: the same algorithm, two codes, about a tenfold difference in build time. Finally, very few of the implementations could tune themselves to a requested recall, only three accepted recall as an input, and the rest left the user to search for a good setting (§4, §4.2).

## Six indexes on the same 5,000 word vectors

The comparison on this site uses the 5,000 most frequent words of a GloVe base set as the stored vectors: GloVe vectors of 100 dimensions trained on Wikipedia 2014 and Gigaword 5, scaled to unit length, with 1,000 query words held out of the 400,000 at random. The truth is the exact ten nearest neighbors of each query among those 5,000. The size is set by the slowest build. The HNSW of [[hnsw|Hierarchical Navigable Small World Graphs]] is a Python loop around NumPy, one build of 5,000 vectors took it a median of 36 seconds on the machine used, and thirty builds of anything much larger were out of reach. Five thousand vectors is a collection no one would index, and the comparison should be read for the shape of the frontiers, not as a case for indexing at that size. The section on collection size follows the indexes that can be built at larger sizes.

Every randomized index is built 30 times, with seeds 0 to 29, and each figure is the median over the builds. The indexes, and the parameter that moves each along its curve, are these.

| Index | Built with | Query parameter swept |
|---|---|---|
| k-d tree | leaves of 16 vectors | leaves opened before stopping (exact when unlimited) |
| LSH, random hyperplanes | 64 tables of $r = 6$ or $r = 8$ bits | tables used, 1 to 64 |
| IVF-Flat | $K = 71$ cells, about $\sqrt{5{,}000}$ | cells probed $w$ |
| Product quantization, re-ranked | $M = 10$ sub-vectors, $k^* = 256$ | short-list size $R$ re-ranked exactly |
| IVFADC, re-ranked | $K = 71$ cells, the same quantizer on residuals | $w$ and $R$ |
| HNSW | $M = 16$ links, `efConstruction` = 100 | `efSearch` |

The symbol $M$ means two different things in this table, as it does in the two papers that introduced these indexes: the number of sub-vectors of a product quantizer, and the number of links per element of the graph. The HNSW counts are not recomputed here. They are read from the runs made for [[hnsw|Hierarchical Navigable Small World Graphs]], on the same 5,000 vectors with the same queries and the same 30 seeds. The k-d tree has no randomness and was run once, on the first 200 queries.

## Counting the cost of compressed indexes

A distance computation is one full 100-dimensional distance or dot product, and an exact scan computes $N$ of them per query. The other indexes are counted as their articles count them: the vectors compared for the k-d tree; the candidates plus the hyperplane dot products for LSH; the $K$ centroids plus the vectors on the probed lists for IVF-Flat; the distances evaluated during the walk for HNSW.

The two compressed indexes need a convention, because most of their work is not distance computation. Building the lookup tables of a product quantizer is the arithmetic of $k^* = 256$ distances, and re-ranking $R$ candidates is $R$ more. Scanning a code is ten table reads and additions, where a distance is a hundred multiplications and additions. The tables below charge a scanned code $M/m = 1/10$ of a distance computation, where $m = 100$ is the dimension, and call the total **distance-computation equivalents**. That is fair as arithmetic. It is not a claim about time, since a table read and a multiplication do not cost the same on any machine, and several of the rankings below depend on the figure chosen.

How much they depend on it can be computed. Write $c$ for the cost of a scanned code in distance computations. At its cheapest settings for the recalls 0.8, 0.9 and 0.95 of the table in the next section ($R$ = 100, 200 and 500), re-ranked product quantization costs $356 + 5{,}000\,c$, $456 + 5{,}000\,c$ and $756 + 5{,}000\,c$. HNSW is the cheaper of the two only while $c$ is above 0.015, 0.052 and 0.094 at those three recalls, and IVF-Flat only while $c$ is above 0.056, 0.140 and 0.202. At a recall of 0.5 both are cheaper than the quantizer for every $c$. The convention $c = 0.1$ puts HNSW ahead of the quantizer at all four recalls, and puts the quantizer behind IVF-Flat at 0.8 and ahead of it at 0.9 and 0.95. The two closest calls are HNSW against the quantizer at 0.95 (break-even 0.094) and the quantizer against IVF-Flat at 0.9 (0.140). In the NumPy code of these articles a scanned code cost about as much time as ten distances, not a tenth of one, as the section on counted cost and measured time reports. Every comparison of query cost on this page that involves the two compressed indexes is made in the $c = 0.1$ accounting.

## Which index is cheapest at each recall

On the 5,000 GloVe vectors, in the accounting that charges a scanned code a tenth of a distance, HNSW has the cheapest tested setting at each of the four recall targets 0.5, 0.8, 0.9 and 0.95, and re-ranked product quantization has it for targets between 0.919 and 0.947 and between 0.959 and 0.998. The figure shows each index's frontier.

{{figure: recall-cost-5000.svg | Recall@10 against distance computations per query, on a logarithmic scale, for six indexes on 5,000 GloVe vectors: the Pareto frontier of each index, medians over 30 seeds. The dashed line is the cost of an exact scan. Read each curve from left to right as its query parameter grows. Notice the order at a recall of 0.9, which is HNSW, then re-ranked product quantization, then IVF-Flat in this accounting, where a scanned code counts as a tenth of a distance; that the order changes elsewhere (for a target between 0.919 and 0.947, the quantizer's point at 0.947 costs less than the graph's next point, at 0.959); that the two LSH curves and the stopped k-d tree stay far to the right of them, and that IVFADC passes the dashed line before it reaches a recall of 0.9.}}

The table gives the cheapest operating point of each index that reaches a given recall@10.

| Index | Recall 0.5 | Recall 0.8 | Recall 0.9 | Recall 0.95 |
|---|---|---|---|---|
| HNSW | 157 (3.1%) | 430 (8.6%) | 716 (14.3%) | 1,227 (24.5%) |
| IVF-Flat | 254 (5.1%) | 634 (12.7%) | 1,157 (23.1%) | 1,766 (35.3%) |
| Product quantization, re-ranked | 776 (15.5%) | 856 (17.1%) | 956 (19.1%) | 1,256 (25.1%) |
| LSH, $r = 6$ | 1,396 (27.9%) | 2,418 (48.4%) | not reached | not reached |
| IVFADC, re-ranked | 1,140 (22.8%) | 4,369 (87.4%) | 8,574 (171.5%) | 8,974 (179.5%) |
| k-d tree | 5,000 (100%) | 5,000 (100%) | 5,000 (100%) | 5,000 (100%) |

Entries are distance computations per query, or equivalents for the two compressed indexes, with the share of an exact scan in parentheses. Each is the cost of the cheapest tested setting whose median recall reaches the target, so the recall actually obtained is somewhat above the target: 0.919 for HNSW at `efSearch` = 100, 0.907 for IVF-Flat at $w = 17$, 0.947 for product quantization at $R = 200$.

- **The graph is cheapest at each of the four targets of the table, but not at every recall.** At a recall of 0.9 HNSW computes 716 distances, a seventh of a scan, where IVF-Flat computes 1,157; against IVF-Flat the comparison involves no convention, and against re-ranked product quantization it does at every target above 0.5. Between the targets, the tested settings are coarse and the cheapest one changes hands several times. A target of 0.342 or less is met by one probe of IVF-Flat at 131 computations, or by a cheaper setting of another index for the lowest targets. Above it, reading "from $a$ to $b$" as a target above $a$ and at most $b$, the stored curves give HNSW from 0.342 to 0.547, from 0.592 to 0.919, and from 0.947 to 0.959, where its runs stop at `efSearch` = 200; IVF-Flat from 0.547 to 0.592 (three probes, 254, against the graph's next setting at 270) and above 0.998; and re-ranked product quantization from 0.919 to 0.947, where HNSW's next setting costs 1,227 and the quantizer's 956, and from 0.959 to 0.998. The ANN-Benchmarks paper found HNSW faster than the Faiss inverted file on its far larger GloVe set, in queries per second with the libraries it tested (§4.2); the order here between those two agrees in direction and is not a replication.
- **The inverted file is second among the indexes that keep the vectors, and its curve is smooth.** Its recall is 0.342 with one probe at 131 comparisons and 0.8995 with 16 probes at 1,091, slightly short of 0.9, which it passes at 17 probes. Every operating point is reachable, one cell at a time.
- **Product quantization costs less than it seems only in this accounting.** Its 956 equivalents at a recall of 0.947 are 256 for the tables, 200 exact distances for re-ranking, and 500 for reading all 5,000 codes. The count has a floor: the 5,000 codes are read whatever the short-list size, so the index cannot go below 756 equivalents plus its short-list. IVF-Flat is cheaper up to a recall of 0.86 (12 probes, 830 computations), and HNSW up to its point at 0.919 and again from 0.947 to 0.959. The quantizer's strength is on another axis, memory, in the section on build cost and memory.
- **Hyperplane LSH needs a large share of the collection.** With keys of six bits and all 64 tables it reaches a recall of 0.831 at 2,418 computations, nearly half a scan, and it does not reach 0.9 on the grid. With eight bits it stops at 0.466. [[locality-sensitive-hashing|Locality-Sensitive Hashing]] derives this from the angles between these vectors and their neighbors, and finds the same on the full set.
- **The k-d tree offers nothing between a poor answer and a scan.** Stopped after 128 of its leaves it has compared 1,250 vectors and has a recall of 0.479. Run to the end it is exact and has compared all 5,000, as [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]] finds for a tree in a hundred dimensions.
- **IVFADC costs the most here, for a reason the count makes plain.** It builds a set of lookup tables for every probed cell, the arithmetic of 256 distances each, and a cell of this index holds about 70 vectors, so building the tables costs more than three times what comparing the query with the cell's vectors directly would. At 32 probes the tables alone are 8,192 computations, more than the scan. Jégou, Douze and Schmid (2011, §V.E) make a related remark about their own design: for small datasets the coarse quantizer "may be the bottleneck", and the plain asymmetric scan "may be preferred". Johnson, Douze and Jégou (2021, §5.2) decompose the distance so that most of the table arithmetic is computed once per query instead of once per probed cell, at the price of a precomputed table whose size grows with the number of cells; [[product-quantization|Product Quantization]] describes it, and the code here does not use it. The index is built for lists of thousands of codes, and a benchmark at the wrong scale shows it at its worst.

**Example (a dominated point).** IVFADC with 16 probes and a short-list of 500 has a recall of 0.899 at 4,769 equivalents. With 16 probes and a short-list of 200 it has 0.892 at 4,469. Neither dominates the other: the first has the better recall and the second the lower cost. But IVF-Flat with 17 probes has a recall of 0.907 at 1,157, better than both on both axes. Within IVFADC's own frontier the two points survive, and on a plot with IVF-Flat they are beside the point. A frontier describes one index; the comparison is between frontiers.

## Build cost and memory

Recall against query cost is two of the four axes. The table gives the other two for the six indexes, on the same 5,000 GloVe vectors.

| Index | Build work | Memory beyond the vectors | Needs the vectors |
|---|---|---|---|
| Exact scan | none | none | yes |
| k-d tree | sorting only, no distances | 56,828 bytes | yes |
| LSH, $r = 6$, 64 tables | 1.92 million hyperplane dot products | 1,498,928 bytes | yes |
| IVF-Flat, $K = 71$ | 7.5 million distances (21 passes of k-means) | 48,976 bytes | yes |
| Product quantization | at most 26.9 million distance equivalents | 152,400 bytes | only to re-rank |
| IVFADC | both of the above | 201,376 bytes | only to re-rank |
| HNSW, $M = 16$ | 6.8 million distances | 661,376 bytes | yes |

The vectors themselves take $5{,}000 \times 400 = 2{,}000{,}000$ bytes, at four bytes per coordinate. The build work of k-means is the number of passes over the data times $NK$ distances; the product quantizer's is the same with $k^* = 256$ in place of $K$, in sub-vector arithmetic. The HNSW figures are medians over the 30 builds of its article.

The inverted file is the smallest structure by far, 2.4 percent of the size of the vectors, and it builds with about as many distance computations as the graph. In wall-clock time the two builds were far apart on this machine, 0.7 seconds against 36, and that is a statement about implementations: k-means here is a few matrix products inside NumPy, and the graph build is a Python loop. The ANN-Benchmarks paper measured the same order between libraries on its GloVe set, about 2 seconds for the Faiss inverted file against 1,700 seconds and almost 5 hours for two HNSW implementations (§4.3).

The graph's links take a third as much memory as the vectors they connect, and the 64 hash tables three quarters as much. The product quantizer is the only index in the table that can let go of the vectors. Its 152,400 bytes, of which 102,400 are the codebooks, replace 2,000,000, and at this size the codebooks are most of it. On the full base set of 399,000 vectors the same quantizer takes 4.1 megabytes in place of 159.6.

## How the comparison changes with the size of the collection

An index is built to save work that grows with $N$, so its standing should improve as $N$ grows. The indexes that can be built quickly were run again on the 50,000 most frequent base words, with 30 seeds, and the inverted file and the product quantizer were measured on all 399,000 base vectors in their own articles. The table gives the cheapest tested setting that reaches a recall@10 of 0.9.

| Base vectors $N$ | IVF-Flat, $K \approx \sqrt{N}$ | Product quantization, re-ranked | HNSW |
|---|---|---|---|
| 5,000 | 17 probes of 71 cells: 1,157 (23.1%) | $R = 200$: 956 equivalents (19.1%) | 716 (14.3%) |
| 50,000 | 24 probes of 224 cells: 5,770 (11.5%) | $R = 500$: 5,756 equivalents (11.5%) | one build: 2,347 (4.7%) |
| 399,000 | 19 probes of 632 cells: 15,259 (3.8%) | $R = 1{,}000$: 41,156 equivalents (10.3%) | not built |

Entries are distance computations per query, or equivalents, with the share of a scan in parentheses. The three bases are nested, the queries are the same, and the truth is recomputed for each base, so the neighbors being sought differ from row to row: these are three related experiments, not one experiment scaled. The quantizer of the last row was trained on a sample of 50,000 vectors and reaches a recall of 0.942 at the setting shown; its next smaller short-list, 500, reaches 0.890. The HNSW entry at 50,000 is a single build with seed 0, made for [[hnsw|Hierarchical Navigable Small World Graphs]] and read from its results, at `efSearch` = 200 with a recall of 0.919; it has no spread to report and is not a median like the others.

- **The inverted file gains steadily.** From 5,000 to 399,000 vectors the scan grows 80-fold and the inverted file's cost 13-fold, so its share of a scan falls from 23.1 percent to 3.8 percent. Its cost model, $K + wN/K$ with equal lists, predicts growth as $\sqrt{N}$ at a fixed number of probes, about 9-fold here, and the number of probes needed for the same recall stayed within 17 to 24, so the model is roughly borne out.
- **The product quantizer's share stops falling near 10 percent.** In this accounting it reads every code at a tenth of a distance, so it can never cost less than a tenth of a scan, however large the collection. The quantizer alone does not prune; in the combined index that is the job of the inverted file in front of it. IVFADC was not run at the larger sizes. The arithmetic moves in its favor as the lists grow and has not turned by 399,000 vectors: a list of 631 codes costs 63 equivalents to scan against 256 to build its tables, where a list of 70 cost 7 against the same 256.
- **Hyperplane LSH stays behind at the larger size.** With keys of 12 bits and 64 tables on the 50,000 vectors it reaches a recall of 0.333 at 1,619 computations, where the inverted file reaches 0.701 at 1,639.
- **The graph is nearly missing from the larger rows**, because it could not be built thirty times at those sizes in this implementation: its one build of 50,000 vectors took 393 seconds. That build reaches a recall of 0.919 with 2,347 distance computations, 4.7 percent of a scan, less than half of what the inverted file needs there. The benchmark's own build cost decided its contents: the index whose frontier is the best in the figure, and in its single run at the next size, is the one that could not be included on equal terms.

## An index on small collections, counted in distance computations

By the count of distance computations, an inverted file pays for itself on even the smallest collections used here. Two real sets of text vectors were indexed: Cranfield's 1,400 aerodynamics abstracts, the test collection of [[test-collections|Test Collections and the Cranfield Paradigm]], and 11,264 passages of this site's pages, each encoded by the pair-trained MiniLM as a vector of 384 dimensions for the experiments of [[text-embeddings-and-dense-retrieval|Text Embeddings and Dense Retrieval]]; the passage set is the site as it stood at one commit. An inverted file with $K = \lfloor \sqrt{N} \rfloor$ cells was built on each set with 30 seeds and judged against exact search of the same vectors, with the 225 Cranfield queries and the 60 topical queries of the site's dense-retrieval experiments.

| Collection | $N$ | Cells $K$ | Probes for recall@10 of 0.9 | Distance computations | Share of a scan |
|---|---|---|---|---|---|
| Cranfield abstracts | 1,400 | 37 | 6 | 288 | 20.5% |
| Site passages (encoded for an experiment) | 11,264 | 106 | 4 | 616 | 5.5% |

On the site's passages four probes return 0.908 of the true ten neighbors for a twentieth of the comparisons, and eight probes return 0.957 for a tenth. These passage vectors were easier to partition than the word vectors: at a similar size, the 5,000 GloVe vectors needed 17 probes for the same recall. On this site's reading, which no experiment here isolates, passages of one page, or of pages on one subject, lie close together and fall into the same cells. [[computing-vector-scores|Computing Vector Scores]] asks the same question of sparse vectors, measuring on Cranfield what inexact shortcuts such as champion lists and cluster pruning lose against an exact cosine ranking.

## An index on small collections, measured in time

In wall-clock time an inverted file overtook an exact scan only between 10,000 and 20,000 vectors of 100 dimensions; on the site's 384-dimensional passage vectors, which partition well, it was already faster in every round at 11,264. The table gives the time of one query, answered alone, for an exact scan and for an inverted file at the smallest number of probes whose recall@10 is at least 0.9. Both are written with the same NumPy operations in 32-bit floating point, a matrix-vector product and a partial sort, with the matrix products limited to four threads, and the inverted file stores its vectors grouped by cell. The index is the one built with seed 0, with $K$ the integer part of $\sqrt{N}$, which is why its probes and distance computations differ slightly from the 30-seed medians of the section on small collections counted in distance computations. The two were timed alternately. One round times a pass of the scan over 200 queries (60 for the site's passages) and then a pass of the index over the same queries, for every collection in turn; there were three sessions of nine rounds, 27 rounds in all. The table gives the median time over the 27 rounds, the median and the range of the ratio of index time to scan time within a round, and the number of rounds in which the index was the faster.

| Collection | $N$ | Dimensions | Probes, distance computations | Scan, ms | Index, ms | Index time over scan time: median (range) | Rounds won by the index, of 27 |
|---|---|---|---|---|---|---|---|
| Cranfield abstracts | 1,400 | 384 | 5, 250 | 0.068 | 0.061 | 0.91 (0.69 to 1.81) | 20 |
| GloVe | 5,000 | 100 | 17, 1,140 | 0.085 | 0.128 | 1.46 (0.87 to 2.51) | 1 |
| GloVe | 10,000 | 100 | 21, 2,039 | 0.143 | 0.194 | 1.33 (0.99 to 2.21) | 1 |
| Site passages (encoded for an experiment) | 11,264 | 384 | 4, 627 | 0.955 | 0.112 | 0.12 (0.08 to 0.19) | 27 |
| GloVe | 20,000 | 100 | 18, 2,641 | 0.320 | 0.227 | 0.67 (0.47 to 1.47) | 24 |
| GloVe | 50,000 | 100 | 24, 5,656 | 1.241 | 0.393 | 0.33 (0.24 to 0.43) | 27 |
| GloVe | 100,000 | 100 | 30, 10,561 | 2.780 | 0.764 | 0.26 (0.19 to 0.38) | 27 |
| GloVe | 399,000 | 100 | 18, 14,336 | 15.230 | 0.643 | 0.04 (0.03 to 0.06) | 27 |

These times were taken on 17 November 2026 on a machine shared with other work. Between 12 and 17 Python processes, nearly all of them other jobs, were running at the start and end of each session. The ranges show how much one round can differ from the next under that load, and a single pass that is not interleaved is not reliable at the sizes where the two are close. Only what the 27 rounds agree on is stated below.

- **At 5,000 and 10,000 word vectors the scan was faster as well as exact.** The index took about one and a half times as long at 5,000 and a third longer at 10,000, and won one round of 27 at each size, although it does 23 and 20 percent of the scan's distance computations. Its work is spread over a product with the centroids, a selection of cells, and one small product per probed cell. On this site's reading, which the timings do not isolate, the fixed cost of each of those steps outweighs the arithmetic saved at this size, while the scan is one product over the whole collection.
- **From 50,000 word vectors the index was faster in every round**, by a factor of three at 50,000 and of more than twenty at 399,000. At 20,000 it was faster in 24 rounds of 27, with a median ratio of 0.67 and single rounds as high as 1.47. So in these sessions the break-even for vectors of 100 dimensions lay between 10,000 and 20,000, and the upper end of that range is not far from even.
- **On Cranfield's 1,400 vectors neither was reliably faster.** The index won 20 rounds of 27 with a median ratio of 0.91, and both took well under a tenth of a millisecond.
- **On the 11,264 passage vectors the index was faster in every round**, with four probes taking 0.112 milliseconds where the scan took 0.955. These vectors partition well, and each has 384 coordinates to multiply, so the scan does nearly four times the arithmetic per vector of a GloVe scan.

The Faiss authors give the same order of magnitude as a rule of thumb: non-exhaustive search is "the cornerstone of fast search implementations" for datasets larger than around ten thousand vectors (Douze et al., 2026, §5).

## When an exact scan is the right index

The size below which a scan is the right choice is larger than the size below which it is faster, because a scan has properties an index lacks. On the 11,264 passage vectors the index was faster in every round, and a scan would still be the better choice. The scan's whole cost was about a millisecond. It is exact, where the index returned nine of ten neighbors. It needs no building and no rebuilding when pages change, where k-means on these vectors took over a second and must be redone or patched as the collection moves. And it has no parameters to choose. At a millisecond per query there is little left to save.

The Faiss authors' guide to choosing an index, drawn for Euclidean nearest neighbor search on a processor, reaches the same answer by its first questions (Douze et al., 2026, Appendix A.5 and Figure 10). A workload that needs exact results goes to a flat index, an exact scan. So does one that will run fewer queries than the square root of the collection size: "Flat index (or no indexing at all)". A database of fewer than 10,000 vectors stays in the flat family, which scans every vector: the exact flat index, or, where speed matters more than accuracy, a scan of compact product-quantization codes followed by exact re-ranking. Only larger collections reach the graph and inverted-file branches. The query-count question is the build-cost axis, on this page's reading of the figure, which gives no reason for it: one pass of k-means with $K = \sqrt{N}$ cells computes $N\sqrt{N}$ distances, as many as $\sqrt{N}$ exact scans, so a workload of fewer than $\sqrt{N}$ queries is answered exactly for less than the index costs to build, and the inverted files here took 21 passes.

This site's search already has a dense stage, and it is a scan. For free-text queries its full results fuse [[bm25f|BM25F]] with a dense ranking from the pair-trained MiniLM ([[how-this-search-works|How This Search Works]]), and `app/dense.py` computes that ranking as one product of the query vector with every stored passage vector, keeping each page's best passage, on one BLAS thread by default (the code as read on 22 December 2026). The passages it holds are those of the site at each build, not the 11,264 of the experiment, and its scan was not timed here. The timings of the experiment support that design: at the experiment's size, with four threads, an index would save a fraction of a millisecond at the price of exactness, a build and a parameter. The question would be worth asking again at a few hundred thousand passages, where the table's last rows show a scan costing ten milliseconds or more and the index a fraction of one.

## Counted cost and measured time

The count of distance computations ranked the product quantizer well, and in NumPy its scan was slow. Reading ten table entries for each of 399,000 codes took about 150 milliseconds per query in a run of `product-quantization.py`, the script of [[product-quantization|Product Quantization]], where the exact scan of the same vectors takes 15 in the timing table of the section on small collections measured in time. That is about ten times as long for a scanned code as for a distance, against the tenth that this page's accounting charges. The two were timed at different moments on a loaded machine, so the ratio is rough, but its direction is not in doubt. On this site's reading, NumPy has a fast routine for a matrix product and none for table lookups. Compiled libraries implement the table scan with the processor's vector instructions: Faiss interleaves the codes of consecutive vectors in memory so that one vector permutation performs many lookups at once, in its "FastScan" indexes for 4-bit codes (Douze et al., 2026, Appendix A.3).

The Faiss authors state the condition under which a count stands for time: "Beyond a certain scale, search time is determined by the number of distance computations performed between the query vector and database vectors" (§5.4). The timings on this page show both sides of that condition. At 399,000 word vectors the count and the clock agreed that the inverted file beat the scan; at 5,000 they disagreed, on this site's reading because the uncounted work of choosing cells and handling lists outweighed the counted work saved. A count is also blind to the difference between an operation the machine does well and one it does badly, which is why the quantizer's count and its time parted ways even at full size. That is the reason benchmarks of real systems report time, and the reason this page reports both.

## What is derived here, what is cited, and what the experiments show

**Derived on this page.** Nothing new is proved. The page uses, from the other articles on vector search, the fact that an index which re-ranks its candidates by exact distance returns a true neighbor exactly when it is among the candidates, proved for the inverted file in [[inverted-file-indexes-for-vectors|Inverted File Indexes for Vectors]]; the cost model $K + wN/K$; and the identity that makes the asymmetric estimate of [[product-quantization|Product Quantization]] a sum of table entries. The break-even values of $c$ are solved from the counts, the comparison of one k-means pass with $\sqrt{N}$ scans is counted from the cost of k-means, and the break-even sizes of worked problem 3 are derived from the cost model.

**Cited.** The design and the findings of ANN-Benchmarks, from Aumüller, Bernhardsson and Faithfull (2020), in its arXiv version of July 2018; the tool may have changed since. The active constraints, the Pareto-optimal settings, the rule of thumb and the decision tree for small collections, the condition under which counts determine time, and the vectorized table scan, from Douze et al. (2026). The remark on small datasets, from Jégou, Douze and Schmid (2011), and the table decomposition, from Johnson, Douze and Jégou (2021). The HNSW measurements, from the runs of [[hnsw|Hierarchical Navigable Small World Graphs]].

**Measured.** Every figure in the tables: medians over 30 seeds on subsets of one set of word vectors and on two small sets of text embeddings, with indexes written in NumPy. The distance-computation counts do not depend on the machine. The times do, and they also depend on the implementation to a degree the counts hide: they were taken on a shared and loaded machine on 17 November 2026, in three sessions of nine alternating rounds, and are reported with their ranges. None of this ranks the methods in general. It shows how the comparison is made and what it gave here.

## Terms used on this page

- **Recall@10**: the share of a query's ten true nearest neighbors among the ten an index returns, averaged over the queries; judged against exact search, not against relevance.
- **Distance computation**: one full-dimensional distance or dot product; the machine-independent unit of query and build cost on this page.
- **Distance-computation equivalent**: for a compressed index, distance computations plus scanned codes charged $c = 1/10$ of a distance each.
- **Queries per second (QPS)**: queries answered in a second of wall-clock time on a given machine.
- **Build parameter, query parameter**: a setting fixed when the index is built, against one that can change for each query.
- **Operating point**: one setting of all the parameters, with the recall and the cost it produces.
- **Dominated point**: an operating point with no more recall and no less cost than another point of the same index, and worse in one of the two.
- **Pareto frontier**: the operating points of an index that are not dominated.
- **Active constraint**: in the Faiss authors' term, a quantity that matters for an application; accuracy always does.
- **Break-even**: the value of a cost, a size or a convention at which two choices cost the same.

## Worked problems

These problems are posed on the measurements of this page, and the script recomputes every number.

**Problem 1 (a frontier by hand).** *Five operating points of the IVFADC index on the 5,000 vectors are given as (recall@10, equivalents): A (0.781, 2,269), B (0.795, 2,369), C (0.615, 4,289), D (0.787, 4,319), E (0.861, 4,369). Which are on the Pareto frontier of these five?*

Sort the points by cost, which is the order given, and walk through them, keeping the best recall among the points already passed. A point is on the frontier exactly when its recall is higher than that of every cheaper point.

| Point | Cost | Recall | Best recall among cheaper points | On the frontier |
|---|---|---|---|---|
| A | 2,269 | 0.781 | none | yes |
| B | 2,369 | 0.795 | 0.781 | yes |
| C | 4,289 | 0.615 | 0.795 | no: B is cheaper and better |
| D | 4,319 | 0.787 | 0.795 | no: B is cheaper and better |
| E | 4,369 | 0.861 | 0.795 | yes |

The frontier is A, B, E. The points C and D are settings with no use: they probe 16 cells with a short-list too small to hold the neighbors those cells contain, and B, with 8 probes and a longer short-list, does better for a little over half the cost. A benchmark that reported only C for this index would have understated it, and one that reported only E would have hidden that most of E's cost buys little over B. A comparison shows the frontier for that reason.

**Problem 2 (accounting for a compressed index).** *On the full base set of 399,000 vectors, product quantization with $M = 10$ and $k^* = 256$ reaches a recall@10 of 0.942 when the 1,000 best by estimate are re-ranked, and the inverted file with 632 cells reaches the same recall with 32 probes and 24,902 distance computations. Compare the two in distance-computation equivalents and in memory.*

The product quantizer builds its tables at the cost of 256 distances, re-ranks 1,000 candidates exactly, and reads all 399,000 codes at a tenth of a distance each:

$$256 + 1{,}000 + \frac{399{,}000}{10} = 41{,}156 \text{ equivalents},$$

10.3 percent of a scan. The inverted file spends 24,902, or 6.2 percent. By this count the inverted file does 60 percent of the work of the quantizer for the same recall, and the quantizer's work is almost all in reading codes.

Memory goes the other way. The inverted file must hold the vectors, 159.6 megabytes, with 1.85 megabytes of its own. The quantizer's codes and codebooks take 4.1 megabytes. It needs the vectors only for the 1,000 it re-ranks, and those can be read from slower storage. So the answer depends on which axis is short. If the vectors fit in memory, the inverted file is cheaper to search. If they do not, the quantizer is the index that still works, and the combination of the two, the IVFADC of [[product-quantization|Product Quantization]], is the design built for that case, at a scale where its lists are long enough to pay for their tables.

**Problem 3 (a break-even size from the cost model).** *Under the equal-lists model, an inverted file with $K = \sqrt{N}$ cells and $w$ probes costs $(1 + w)\sqrt{N}$ distance computations. Above what collection size is that less than a scan, for $w = 4$ and for $w = 17$? Why is the size at which an index pays off in practice so much larger?*

With $K = \sqrt{N}$ the cost is $K + wN/K = \sqrt{N} + w\sqrt{N} = (1 + w)\sqrt{N}$. It is below $N$ when $1 + w < \sqrt{N}$, that is, when

$$N > (1 + w)^2 .$$

For $w = 4$, the number of probes that reached a recall of 0.9 on the site's passage vectors, the break-even size is 25 vectors. For $w = 17$, the number that reached it on the 5,000 GloVe vectors, it is 324. By the count of distance computations an inverted file is ahead of a scan for any collection worth the name.

In practice the size is much larger, for the reasons the timing table shows. The count treats a comparison with a centroid, a comparison with a vector on a list and a comparison in a scan as the same thing, and leaves out the selection of the cells and the handling of the lists. In the measurements of this page the inverted file became faster than a scan somewhere between 10,000 and 20,000 vectors of 100 dimensions on the machine used, thirty to sixty times the model's 324. And the model says nothing about the value of an exact answer or the cost of building and maintaining the index, which is what decides the matter for a collection of eleven thousand passages.

## The scarce resource chooses the index

An index is described by a frontier of operating points on four axes, and which index is best depends on which of them is scarce and on the size of the collection. On 5,000 GloVe vectors, counted in distance computations, the graph reached a recall of 0.9 with 716 and the inverted file with 1,157; counted in memory, the product quantizer replaced 2,000,000 bytes of vectors with 152,400; timed in build, the inverted file took 0.7 seconds against the graph's 36 in these NumPy implementations, though the two builds counted about as many distances (7.5 and 6.8 million); and timed on the machine used, the exact scan beat the inverted file in all but one of 27 rounds. As the collection grew, the inverted file's share of a scan fell from 23.1 percent to 3.8 percent and the clock came round to it between 10,000 and 20,000 vectors of 100 dimensions, while the quantizer's share stayed near a tenth of a scan in an accounting whose charge for a scanned code was about a hundredth of what NumPy actually took.

A cost count ranks indexes by the work it counts, and it stands for time only where that work dominates and each counted operation costs what the count assumes. The ANN-Benchmarks design answers the same problem from the other side, by timing whole implementations on one core against one shared truth, so that its rankings are of implementations and say so. On the eleven thousand passage vectors of the site's experiment, the count and the clock both favored the index, and a scan was still the better choice, because it is exact, needs no build and cost about a millisecond; the site's own dense ranking is a scan.

The subject continues on other pages. [[vector-search-on-disk-and-with-filters|Vector Search on Disk and with Filters]] changes the axes themselves: it counts the round trips a graph search would make if the vectors lived on a solid-state drive, and measures what a filter that passes only a small share of the collection does to each strategy, where filtering first and scanning exactly what passes can be the cheapest strategy that keeps its recall. [[neural-ranking-and-hybrid-retrieval|Neural Ranking and Hybrid Retrieval]] takes the short list that a first stage returns and ranks it with a model that reads the query and the passage together, and [[hybrid-retrieval|Hybrid Retrieval]] measures, on this site's queries, the fusion of BM25F with the dense ranking that this site computes by a scan.

## References

- Aumüller, M., Bernhardsson, E., and Faithfull, A. (2020). ANN-Benchmarks: A benchmarking tool for approximate nearest neighbor algorithms. *Information Systems*, 87, 101374. Consulted in the arXiv version (1807.05614v2, July 2018); section, table and figure numbers follow it.
- Douze, M., Guzhva, A., Deng, C., Johnson, J., Szilvasy, G., Mazaré, P.-E., Lomeli, M., Hosseini, L., and Jégou, H. (2026). The Faiss library. *IEEE Transactions on Big Data*, 12(2), 346–361. Consulted in the arXiv version (2401.08281v4); section, figure and appendix numbers follow it.
- Jégou, H., Douze, M., and Schmid, C. (2011). Product quantization for nearest neighbor search. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 33(1), 117–128. Consulted in the authors' version (HAL inria-00514462).
- Johnson, J., Douze, M., and Jégou, H. (2021). Billion-scale similarity search with GPUs. *IEEE Transactions on Big Data*, 7(3), 535–547. Consulted in the arXiv version (1702.08734v1); section numbers follow it.
