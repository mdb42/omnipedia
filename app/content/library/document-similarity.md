---
title: Finding Similar Documents
summary: Finding the most similar pairs of documents in a whole collection by cosine similarity. Why the number of comparisons grows with the square of the collection; three implementations (a Python loop, parallel workers, a sparse-matrix product) timed on 1,000 to 30,000 chunks of Gutenberg books; the memory a one-shot product needs; skipping pairs with the inverted index, its cost counted on the 10,788 Reuters-21578 stories of the NLTK subset; dropping the commonest terms, exact pruning by a similarity threshold, and hashing; how three weightings change the top pair of a four-document running example. Worked problems solve that example by hand.
tags: information retrieval, vector space model, cosine similarity, implementation, performance
parent: vector-space-model
---

A collection of $N$ documents has $N(N-1)/2$ pairs, 449,985,000 at 30,000. Comparing them by TF-IDF cosine, on 30,000 fifty-word chunks of Project Gutenberg books, took 715 seconds (median of five runs, one 8-core machine) with a Python loop, 131 with 16 worker processes and 27 with a sparse-matrix product. The inverted index skips pairs sharing no term, but in the NLTK subset of Reuters-21578 (10,788 stories), 84.2% of pairs share a word after a 33-word stop list; dropping also the 197 words in over 5% of stories leaves 25.3%. On a four-document running example, raw counts make the car review and car-loan page closest (0.563); TF-IDF and sublinear weights pick the car review and auto-insurance page (0.376, 0.632). Limits: the timings come from one machine; dropping terms makes scores approximate.

Four short documents make six pairs: a headline about car insurance rates, a car review that says *car* five times, an auto-insurance page that says *auto* where the others say *car*, and a longer page about car loans. Which two of them are most alike depends on how their words are weighted. With raw counts, the car review and the car-loan page come out closest, because both repeat *car* and *best*. With TF-IDF or sublinear weights, the car review and the auto-insurance page do, because they share *auto*, a rarer word. Six pairs are few enough to compare by hand. A collection of 30,000 documents makes nearly 450 million, and comparing them all becomes a problem of its own.

**All-pairs similarity** is the task of finding the most similar pairs of documents in a whole collection: the $k$ pairs with the highest cosine, or every pair above a threshold. [[cosine-similarity|Cosine similarity]] is symmetric, so the measure that scores a query against documents also scores documents against each other. Manning, Raghavan and Schütze (2008, §6.3.1, p. 122) describe the one-document form: a user picks a document and asks for others like it, the "more like this" feature of search results lists. Computed in advance for every document, the same comparisons serve PubMed's "more like this" browsing, which Elsayed, Lin and Oard (2008, §1) describe as a lookup of document-to-document scores computed offline, and they serve [[text-clustering|clustering]]. Bayardo, Ma and Srikant (2007, §1) add near-duplicate detection, query suggestion and collaborative filtering, where the vectors describe queries or users rather than documents.

This page assumes [[tf-idf|TF-IDF Weighting]], which introduces the four documents as its running example, and [[tf-idf-variants|Variants of TF-IDF Weighting]], which define the weights and the SMART notation used here, [[cosine-similarity|Cosine Similarity]], and [[computing-vector-scores|Computing Vector Scores]], which accumulates cosines from the postings of [[inverted-index|The Inverted Index]]. It is the home of all-pairs similarity: the count of pairs, the cost of comparing them by loop, by parallel workers and by sparse product, the inverted-index method and its cost, and the ways of cutting that cost. It follows Manning, Raghavan and Schütze (2008, §6.3.1, pp. 121–122, and §19.6, pp. 437–441), Bayardo, Ma and Srikant (2007) and Elsayed, Lin and Oard (2008). The running-example numbers are computed by `tools/experiments/vsm/running_example.py`, the Reuters counts by `tools/experiments/vsm/reuters_pairs.py` (exact, no sampling), the timings by `tools/experiments/vsm/all_pairs_timing.py` (results checked by `tools/experiments/vsm/check_all_pairs_timing.py`), and the figure by `tools/figures/document-similarity.py` from those results.

## Why comparing every pair is quadratic

A collection of $N$ documents has $N(N-1)/2$ distinct pairs, since each of the $N$ documents pairs with $N - 1$ others and each pair is counted twice that way:

| Documents | Pairs |
|---|---|
| 1,000 | 499,500 |
| 5,000 | 12,497,500 |
| 30,000 | 449,985,000 |
| 1,000,000 | about $5 \times 10^{11}$ |

Each comparison is a cosine between two sparse vectors. Multiplying the collection size by 30 multiplies the number of pairs by about 900. No constant-factor optimization changes that growth. Two things can still change: how small the constant is, and how many pairs are skipped without being computed.

## Three ways to compare every pair

Comparing every pair can be programmed as a loop, split across processes, or written as one product of sparse matrices. The three implementations measured below share one task: weight the collection, compare every pair and return the $k$ most similar pairs. Three weighting schemes appear on this page:

- **tf**: raw term frequency;
- **tf-idf**: term frequency times $\log_{10}(N/\mathit{df})$, as in [[tf-idf|TF-IDF weighting]];
- **wf-idf**: sublinear term frequency $1 + \log_{10} \mathit{tf}$ times the same IDF, as in [[tf-idf-variants|variants of TF-IDF]].

Each document's vector is weighted and its length computed once. Each comparison then reduces to a dot product over the terms the two documents share, divided by the two stored lengths. The implementations differ in how they organize those dot products:

- **Standard**: a single-process loop over the upper triangle of the pair matrix. Each document is stored as a dictionary of term weights. For each pair, the loop intersects the two dictionaries' keys, skips the pair if they share no term, computes the dot product over the shared terms, and keeps the best $k$ pairs in a min-heap.
- **Parallel**: the same computation divided into tiles, each covering a block of documents compared against another block. Each task copies its blocks' weight vectors to a worker process. The worker returns every pair with nonzero similarity, and the parent process selects the top $k$ with a heap.
- **Sparse**: the weighted collection as a sparse matrix in compressed sparse row (CSR) format. All pairwise cosines are computed at once by scikit-learn's `cosine_similarity`, with the result kept as a sparse matrix, and the top $k$ are selected with NumPy's `argpartition`, which finds the largest values without fully sorting.

The timings below use tf-idf, with $k = 10$. A program that offers all three implementations can choose among them by collection size behind a common interface, a design that [[designing-a-modular-search-engine|Designing a Modular Search Engine]] discusses.

## Timings of the three implementations

On collections of 1,000 to 30,000 documents, the sparse product was the fastest implementation at every size, and the parallel version overtook the loop between 2,000 and 3,000 documents.

The collections are cut from the 18 Project Gutenberg texts of NLTK's `gutenberg` corpus. Each text is lowercased and split into maximal runs of letters, and its words are cut into consecutive chunks of 50. The 42,711 chunks are shuffled with seed 790, and the collection of $N$ documents is the first $N$ of them, so each collection contains the smaller ones. The 33-word stop list of the Reuters counts below is removed, and nothing is stemmed. Each run starts from the term counts, weights them by TF-IDF, $\mathit{tf} \times \log_{10}(N/\mathit{df})$, computes the lengths for cosine normalization, compares every pair and returns the 10 most similar; on every run the three implementations returned the same ten scores. Each size was run five times, rotating the order of the implementations. The measurement was made on 20 December 2026 on one machine, an Intel Core i9-9900K (8 physical cores, 16 logical) under Windows 10, with Python 3.11.0, NumPy 2.4.6, SciPy 1.17.1 and scikit-learn 1.5.2; the parallel version used 16 worker processes. It was made by `tools/experiments/vsm/all_pairs_timing.py`, and its results are in `tools/experiments/vsm/data/all_pairs_timing.json`. The table gives the median time in seconds and, in parentheses, the fastest and slowest of the five runs, rounded to two decimals:

| Documents | Standard | Parallel | Sparse |
|---|---|---|---|
| 1,000 | 0.57 (0.56–0.63) | 4.03 (3.98–4.08) | 0.05 (0.05–0.05) |
| 2,000 | 2.33 (2.32–2.36) | 4.35 (4.33–4.57) | 0.15 (0.14–0.16) |
| 3,000 | 5.48 (5.43–5.61) | 5.12 (5.08–5.25) | 0.31 (0.30–0.32) |
| 4,000 | 10.26 (10.11–10.44) | 6.03 (6.02–6.07) | 0.52 (0.50–0.56) |
| 5,000 | 16.63 (16.53–16.77) | 7.24 (7.21–7.65) | 0.80 (0.78–0.81) |
| 15,000 | 176.97 (162.61–179.94) | 35.34 (32.72–35.55) | 6.59 (6.57–7.04) |
| 30,000 | 714.55 (673.84–727.34) | 131.11 (124.80–134.13) | 27.27 (25.52–28.26) |

**The quadratic growth is visible.** From 1,000 to 30,000 documents, the standard implementation's median time grew by a factor of 1,259, more than the factor of 901 in the number of pairs. Its cost per pair therefore rose with the collection, which the measurement does not explain.

**Parallelism has a fixed cost.** At 1,000 documents the parallel version took 3.5 seconds longer than the loop (4.03 against 0.57), seven times as long, and its median barely moved from 1,000 to 2,000 documents (4.03 to 4.35 seconds) while the number of pairs quadrupled. The site attributes the gap to a fixed cost: starting worker processes, copying weight vectors to them and returning every nonzero pair to the parent; the runs did not time these steps separately. The two crossed between 2,000 and 3,000 documents, and beyond that parallelism paid off, reaching a speedup of 5.4 at 30,000 documents with 16 workers on 8 physical cores.

**The sparse product was fastest at every size.** Running in a single process, it beat the loop by a factor of 26 at 30,000 documents and the parallel version by 4.8. Multiplying the weighted document matrix by its transpose combines two documents only through a term they share, so a pair with nothing in common is never visited, while the loop must at least check every pair. In effect, the sparse product carries out the inverted-index method of skipping pairs that share no term. On these chunks that saving is small: at 30,000 documents 74.0% of the 449,985,000 pairs share a term, and at every size the share lies between 73.2% and 74.4%, so the product still visits about three pairs in four. The site infers that most of its advantage comes from doing the arithmetic in compiled routines rather than a Python loop; the runs did not separate the two causes.

{{figure: benchmarks.svg | The timing table on logarithmic axes: the median of five runs at each size, with bars from the fastest to the slowest run, mostly smaller than the markers. On such a plot a cost proportional to N squared is a straight line of slope 2, drawn dotted through the standard implementation's first point. Notice that the standard implementation follows it and rises slightly above it at the largest sizes. The parallel version starts high, the fixed cost described in the text, and crosses the standard one between 2,000 and 3,000 documents. The sparse version is lowest at every size, and at the larger sizes its line is nearly parallel to the dotted one.}}

Logarithmic axes turn the question of how fast the cost grows into the slope of a line. If time is $c N^a$, then $\log(\text{time}) = \log c + a \log N$, a straight line of slope $a$. Over the three largest sizes, the least-squares slopes of the log of the median time against $\log N$, which the figure script prints, are 2.10 for the standard implementation, 1.60 for the parallel one and 1.97 for the sparse one.

The standard implementation and the sparse product are both in the quadratic regime over this range, which the site expects: three pairs in four share a term, and both methods do about the same work for each such pair. The parallel version grows more slowly. The measurement does not say why, and the following explanation is the site's hypothesis: part of its time is the fixed cost, which matters less as $N$ grows, so its slope would approach 2 at larger sizes. A run at a larger size would test it.

## Memory: a one-shot product stores every pair that shares a term

The sparse implementation is fast, but it computes the entire similarity matrix at once, and its memory grows with the number of document pairs that share at least one term. In a collection where common words survive [[stop-words|stop-word removal]], a large fraction of pairs share some term, so the "sparse" result can be nearly dense.

Reuters-21578 has 21,578 news stories. The subset distributed with the NLTK toolkit, the one [[term-statistics|term statistics]] measures, has 10,788 of them. In those 10,788 stories, 84% of the 58 million pairs share at least one word even after a 33-word stop list is removed. *Said* occurs in 6,784 of the 10,788 stories. At 30,000 documents, a dense matrix of 4-byte floats would need 3.6 gigabytes. A nearly full sparse matrix would need more, since it stores an index alongside each value. At a million documents the dense matrix would need 4 terabytes. In the timed collection of 30,000 Gutenberg chunks, 333,058,961 of the 449,985,000 pairs share a term, so the sparse product's result held a value for 74.0% of all pairs.

Unless the computation is restructured, the memory cost of a one-shot product is quadratic, like the time. One remedy is to process the matrix in blocks of rows, keeping only each block's results, or its best candidates, before moving on. Memory is then bounded by the block's size times $N$, and the arithmetic stays vectorized. `reuters_pairs.py` counts the Reuters pairs that way, 1,000 rows at a time. Bayardo, Ma and Srikant (2007, §4.6) handle collections larger than memory in the same spirit: they index documents until memory is full, match the rest of the collection against that partial index, then clear it and continue, a strategy they compare to the block nested loops of database joins.

## Skipping pairs with the inverted index

The standard and parallel implementations consider every pair, even pairs that share no terms and whose similarity is therefore zero. They check for shared terms before computing anything, but the check itself is made for every pair. The [[inverted-index|inverted index]] lets an algorithm touch only pairs that share a term. Treat each document in turn as a query, and accumulate dot products from the postings lists of its terms, exactly as in [[computing-vector-scores|computing vector scores]]. A pair that shares no term is never visited.

Issued naively, that method finds every similar pair twice, once from each side. Bayardo, Ma and Srikant (2007, §4.1) note the waste and, following earlier similarity-join work, build the index while scanning the collection instead, so that each document is matched only against the documents already indexed and each pair is generated once. Elsayed, Lin and Oard (2008, §3, Algorithm 1) state the same computation term by term: for each term, add the product of its two weights to the score of every pair of documents in its postings list. A term with document frequency $\mathit{df}_t$ then contributes one partial product to each of the $\mathit{df}_t(\mathit{df}_t - 1)/2$ pairs of documents containing it, and the whole computation makes

$$\sum_t \frac{\mathit{df}_t(\mathit{df}_t - 1)}{2}$$

partial products (Elsayed, Lin and Oard, 2008, §5, Equation 2). In words: the work is set by the lengths of the postings lists, not by $N^2$. Rare terms cost almost nothing, while a term in nearly every document costs nearly as much as comparing every pair. The commonest terms are also the ones IDF weights least, so under TF-IDF the terms that add the most work carry the smallest weights.

### Counting the work

The running example (four documents, introduced in [[tf-idf|TF-IDF weighting]]) shows the accounting on a small scale. Its postings lists have document frequencies 2 (*auto*), 3 (*best*), 3 (*car*), 2 (*insurance*), 1 (*loan*) and 2 (*rate*).

**Example (more products than pairs).** The inverted-index method computes nine partial products on the running example, more than its $4 \times 3 / 2 = 6$ pairs. Each list generates $\mathit{df}_t(\mathit{df}_t - 1)/2$ partial products, so the six terms generate $1 + 3 + 3 + 1 + 0 + 1 = 9$. Every one of the six pairs shares at least one term, so the method skips nothing here and does more multiplications than comparing every pair would. A pair that shares $m$ terms receives $m$ partial products, one from each shared term's list.

On a real collection the balance depends on the common terms. The table counts, for the 10,788 documents of the NLTK subset of Reuters-21578, the pairs that share at least one word and the partial products the inverted-index method would compute. Words are the maximal runs of letters in the lowercased text, without stemming; the counts were made with NLTK 3.10.4 and its Reuters corpus under Python 3.11.0, and they are exact.

| Terms indexed | Pairs sharing a term | Partial products | Products per pair |
|---|---|---|---|
| all words | 90.0% | 492.6 million | 8.47 |
| 33-word stop list removed | 84.2% | 254.9 million | 4.38 |
| also words in more than 10% of documents (60 words) | 42.0% | 68.4 million | 1.18 |
| also words in more than 5% of documents (197 words) | 25.3% | 31.8 million | 0.55 |

"Products per pair" divides the partial products by all 58,185,078 pairs. Read down the table:

- **All words.** The inverted-index method skips only the 10% of pairs that share nothing. It computes more than eight partial products for every pair in the collection, because nearly every pair shares *of*, *the* or *to* and each shared word adds a product.
- **Stop list removed.** The products halve, and *said* (in 6,784 of the 10,788 stories) becomes the commonest term.
- **Common words dropped.** Dropping the 197 words that occur in more than 5% of the stories, under 1% of the vocabulary of about 29,000 words, cuts the products by a factor of eight more. Three-quarters of all pairs are then never touched.

On Reuters, the saving that makes the inverted-index method fast comes from setting aside a small number of very common terms. The cost is that similarities are computed without them.

## Cutting the cost at the commonest terms

Three responses to the common terms appear in the sources: drop them and accept approximate scores, keep them out of the index while still counting them in the score, or replace the vectors by short signatures. The idea of setting very frequent words aside is old: [[stop-words|Stop Words]] traces a high-frequency cut-off on words to the late 1950s.

**Dropping the commonest terms.** Elsayed, Lin and Oard (2008, §4) computed pairwise similarities for the whole of AQUAINT-2, 906,000 newswire articles, on a 20-machine Hadoop cluster, with a symmetric variant of Okapi BM25 as the similarity rather than the cosine. After stemming and removing stop words, they discarded the 1% of terms with the highest document frequency, 9,093 of 909,326. The intermediate pairs (one per partial product) for the whole collection fell to 3.7 billion, against 8.1 trillion without the cut, and on subsets of 10% to 100% of the collection both running time and intermediate storage grew linearly with its size. The full collection took about two hours. The authors believe the cut is the key to the linear growth, since it "eliminates the head of the df distribution" (§5). They state that its effect on effectiveness "has not yet been characterized" (§5). A footnote adds: "More recent experiments suggest that a df-cut of 99.9% results in almost no loss of effectiveness on a query-by-example task, compared to no df-cut" (§5, note 6), that is, a cut of only the top 0.1% of terms. The paper reports no data for that. Web near-duplicate detection makes the same move: Manning, Raghavan and Schütze (2008, §19.6, p. 440) suggest removing common HTML tags and integers from the shingle computation, and Bayardo, Ma and Srikant (2007, §3) note that the implementation of Broder and colleagues removes the most frequent shingles, "though the actual effect of this heuristic is not quantified."

**Leaving common terms out of the index, exactly.** When only pairs above a similarity threshold are wanted, the common terms can be kept in the score and left out of the index. Bayardo, Ma and Srikant (2007, §4.2) order the terms from most to least frequent. For each document they leave its commonest terms unindexed for as long as the largest score those terms alone could add to any pair stays below the threshold, and they index only the rest. Any pair at or above the threshold must then share at least one indexed term, so it is found as a candidate, and the unindexed part of each candidate is added afterward to give the exact cosine. Their method computes the exact answer. They tested it on three datasets (about 5 million Google queries, the Orkut social network of almost 20 million users, and almost 800,000 DBLP records) at cosine thresholds from 0.5 to 0.9. Where an earlier exact inverted-index method finished, they found theirs 5 to 22 times faster; that method did not finish within 1,000 minutes on the query data below a threshold of 0.7, or on Orkut at all (§5.2, §7). On the DBLP data with cosine similarity, theirs was 16 to 700 times faster than an exact signature method, PartEnum, at the two highest thresholds, the only ones where PartEnum finished within 200 minutes; with Jaccard similarity it was at least ten times faster (§5.3). On Orkut the gain over their own version without the sort-order optimizations was smaller, and they give two reasons: disk input and output, and a limit of 1,000 friends per user that prevents very frequent features, which they call "a key source of inefficiency" (§5.2).

## Approximate methods: hashing to candidate pairs

For web-scale collections, systems also accept approximate answers. **Locality-sensitive hashing** assigns each document short signatures chosen so that similar documents are likely to share them. Candidate pairs are then only those that share a signature, and only they are compared exactly.

- **MinHash** signatures estimate the resemblance of two documents, the overlap of their sets of word sequences (shingles), the basis of [[near-duplicate-detection|near-duplicate detection]] on the web (Broder, 1997; Manning, Raghavan and Schütze, 2008, §19.6).
- **Random-projection** signatures estimate the angle between two vectors, and so their cosine (Charikar, 2002, §1). [[locality-sensitive-hashing|Locality-sensitive hashing]] derives the collision probability of these signatures, $1 - \theta/\pi$ for vectors at angle $\theta$, and measures the index built from them.

Both reduce the problem from all pairs to the candidate pairs that share a signature. Signatures do not remove the quadratic step by themselves: Manning, Raghavan and Schütze (2008, §19.6, pp. 440–441) still have to go from sketches to the pairs that share sketch values without a blowup quadratic in the number of documents, and they add super-shingles, a heuristic that skips pairs whose sketches have few shingles in common. Approximate is not always faster. On the DBLP data, Bayardo, Ma and Srikant (2007, §5.3) found their exact method 2 to 15 times faster for cosine similarity than LSH tuned to miss at most 5% of the qualifying pairs.

## The weighting decides which pair is most similar

The three weighting schemes find different "most similar" pairs, because each decides how much a shared term counts. With raw term frequency, documents that share heavily repeated common terms look similar whatever their subject. IDF reduces the influence of terms that appear in many documents, so pairs are matched on distinctive vocabulary. Sublinear weighting further reduces the influence of any one repeated term.

The running example shows all three effects on its six pairs. The cosines below use the schemes tf, tf-idf and wf-idf (raw counts, counts times IDF, and $1 + \log_{10} \mathit{tf}$ times IDF), each with cosine normalization (nnc, ntc and ltc in the SMART notation of [[tf-idf-variants|variants of TF-IDF]]), rounded to three decimals:

| Pair | tf | tf-idf | wf-idf |
|---|---|---|---|
| $d_1$, $d_2$ (headline, car review) | 0.527 | 0.239 | 0.148 |
| $d_1$, $d_3$ (headline, auto insurance) | 0.309 | 0.374 | 0.439 |
| $d_1$, $d_4$ (headline, car loans) | 0.562 | 0.275 | 0.324 |
| $d_2$, $d_3$ (car review, auto insurance) | 0.244 | **0.376** | **0.632** |
| $d_2$, $d_4$ (car review, car loans) | **0.563** | 0.154 | 0.149 |
| $d_3$, $d_4$ (auto insurance, car loans) | 0.087 | 0.011 | 0.031 |

The question of which two documents are most alike has three answers, one per column:

- **Raw counts.** The most similar pair is the car review and the car-loan page, which share the repeated words *car* and *best*. The three pairs involving *car* fill the top.
- **IDF.** It demotes *car* and *best*, which are in three of the four documents, and the pairs linked by rarer words rise. The headline and the auto-insurance page share *insurance*, and the car review and the auto-insurance page share *auto*.
- **Sublinear weighting.** It reduces the weight of the car review's five occurrences of *car*, which makes its vector point more toward *auto* and *best*. The review and the auto-insurance page become the clear top pair.

**Example (a top pair is not a shared subject).** Under wf-idf the car review and the auto-insurance page are the most similar pair, at 0.632, yet one is about buying a car and the other about insuring one. A tempting reading of the top pair is that its two documents are about the same thing. They share two words, one of them rare in this collection, and nothing in the vectors records what either page is about.

Exact duplicates are a case where the answer does not depend on the weighting: two documents with identical counts have identical vectors under every scheme, and their cosine is 1, the largest value a cosine can take.

## Terms used on this page

- **All-pairs similarity**: finding the most similar pairs of documents in a collection, the top $k$ or all above a threshold.
- **Partial product**: the product $w_{t,d_i}\,w_{t,d_j}$ of one term's weights in two documents; a cosine of normalized vectors is the sum of the partial products over the terms the two documents share.
- **Postings list**: the list of documents containing a term, kept by the inverted index; its length is the term's document frequency $\mathit{df}_t$.
- **Compressed sparse row (CSR)**: a sparse-matrix format that stores, row by row, only the nonzero values and their column indices.
- **Candidate pair**: a pair that an index or a signature proposes for exact comparison.
- **Signature** (or sketch): a short summary of a document, chosen so that similar documents are likely to share it.
- **SMART notation**: three letters naming the term frequency, document frequency and normalization components of a weighting scheme, defined in [[tf-idf-variants|Variants of TF-IDF Weighting]].

## Worked problems

The three problems are posed on the running example and on the figures of this page. All numbers are computed by `tools/experiments/vsm/running_example.py`.

**Problem 1 (all pairs on four documents).** For the four documents of the running example, compute the cosine similarity of every pair under each of three weightings: raw term frequency (tf), term frequency times $\log_{10}(N/\mathit{df})$ (tf-idf), and $1 + \log_{10} \mathit{tf}$ times the same IDF (wf-idf). Report the three most similar pairs under each.

*Solution.* The most similar pair is the car review and the car-loan page under tf, and the car review and the auto-insurance page under the other two weightings. The method is the one the implementations use: weight every document's vector once, divide it by its length once, and then take the dot product of each pair over the terms the two share.

*Raw term frequency.* The vectors are the columns of the count matrix. Their lengths are $\sqrt{1 + 1 + 1} = \sqrt{3} \approx 1.732$ for $d_1$, $\sqrt{1 + 4 + 25} = \sqrt{30} \approx 5.477$ for $d_2$, $\sqrt{9 + 1 + 4} = \sqrt{14} \approx 3.742$ for $d_3$ and $\sqrt{4 + 9 + 16 + 9} = \sqrt{38} \approx 6.164$ for $d_4$. Normalized:

| Term | $d_1$ | $d_2$ | $d_3$ | $d_4$ |
|---|---|---|---|---|
| auto | 0 | 0.183 | 0.802 | 0 |
| best | 0 | 0.365 | 0.267 | 0.324 |
| car | 0.577 | 0.913 | 0 | 0.487 |
| insurance | 0.577 | 0 | 0.535 | 0 |
| loan | 0 | 0 | 0 | 0.649 |
| rate | 0.577 | 0 | 0 | 0.487 |

Each cosine is a sum over shared terms, most easily written with the counts and the two lengths:

| Pair | Shared terms | Cosine |
|---|---|---|
| $d_1$, $d_2$ | car | $(1 \times 5)/(\sqrt{3}\sqrt{30}) = 0.527$ |
| $d_1$, $d_3$ | insurance | $(1 \times 2)/(\sqrt{3}\sqrt{14}) = 0.309$ |
| $d_1$, $d_4$ | car, rate | $(1 \times 3 + 1 \times 3)/(\sqrt{3}\sqrt{38}) = 0.562$ |
| $d_2$, $d_3$ | auto, best | $(1 \times 3 + 2 \times 1)/(\sqrt{30}\sqrt{14}) = 0.244$ |
| $d_2$, $d_4$ | best, car | $(2 \times 2 + 5 \times 3)/(\sqrt{30}\sqrt{38}) = 0.563$ |
| $d_3$, $d_4$ | best | $(1 \times 2)/(\sqrt{14}\sqrt{38}) = 0.087$ |

The top three are ($d_2$, $d_4$) at 0.563, ($d_1$, $d_4$) at 0.562 and ($d_1$, $d_2$) at 0.527. The first two are separated only in the fourth decimal, 0.5627 against 0.5620.

*TF-IDF.* The weighted vectors are the columns of the TF-IDF matrix in [[tf-idf|TF-IDF weighting]], with lengths 0.444, 0.737, 1.093 and 2.611, and the normalized vectors are tabulated in [[cosine-similarity|cosine similarity]]. For the two closest pairs:

- ($d_2$, $d_3$) share *auto* and *best*: $0.408 \times 0.827 + 0.339 \times 0.114 = 0.338 + 0.039 = 0.376$.
- ($d_1$, $d_3$) share *insurance*: $0.678 \times 0.551 = 0.374$.

The third is ($d_1$, $d_4$) at 0.275, through *car* and *rate*: $0.282 \times 0.144 + 0.678 \times 0.346 = 0.040 + 0.235$ (products from unrounded weights).

*wf-idf.* Each count $\mathit{tf}$ is replaced by $1 + \log_{10} \mathit{tf}$ before the IDF is applied. The headline's counts are all 1, so its vector is unchanged. The lengths are 0.444, 0.403, 0.606 and 1.090. Normalized:

| Term | $d_1$ | $d_2$ | $d_3$ | $d_4$ |
|---|---|---|---|---|
| auto | 0 | 0.748 | 0.734 | 0 |
| best | 0 | 0.404 | 0.206 | 0.149 |
| car | 0.282 | 0.527 | 0 | 0.169 |
| insurance | 0.678 | 0 | 0.647 | 0 |
| loan | 0 | 0 | 0 | 0.885 |
| rate | 0.678 | 0 | 0 | 0.408 |

The top pair is ($d_2$, $d_3$): $0.748 \times 0.734 + 0.404 \times 0.206 = 0.549 + 0.083 = 0.632$. Then ($d_1$, $d_3$), $0.678 \times 0.647 = 0.439$, and ($d_1$, $d_4$), $0.282 \times 0.169 + 0.678 \times 0.408 = 0.048 + 0.277 = 0.324$. The complete table of eighteen cosines is the one in "The weighting decides which pair is most similar". The car review's normalized weight on *car* falls from 0.913 under tf to 0.527 under wf-idf, and its normalized weight on *auto* rises from 0.183 to 0.748. That shift is what moves its nearest neighbor from the car-loan page to the auto-insurance page.

**Problem 2 (one document as a query).** Using the inverted index and the normalized TF-IDF vectors, accumulate the similarities of the car review $d_2$ to every other document, listing each partial product.

*Solution.* Five partial products give $d_3$ 0.376, $d_1$ 0.239 and $d_4$ 0.154. The car review contains *auto*, *best* and *car*, with normalized weights 0.408, 0.339 and 0.848. Reading the three postings lists and skipping $d_2$ itself:

| Postings list | Document | Partial product | Accumulator after |
|---|---|---|---|
| auto | $d_3$ | 0.408 × 0.827 = 0.338 | $d_3$ 0.338 |
| best | $d_3$ | 0.339 × 0.114 = 0.039 | $d_3$ 0.376 |
| best | $d_4$ | 0.339 × 0.096 = 0.032 | $d_4$ 0.032 |
| car | $d_1$ | 0.848 × 0.282 = 0.239 | $d_1$ 0.239 |
| car | $d_4$ | 0.848 × 0.144 = 0.122 | $d_4$ 0.154 |

(Accumulators are computed from unrounded products.) The lists of *insurance*, *loan* and *rate* are never opened, because $d_2$ does not contain those terms. This is CosineScore with a document in the place of the query, and with both sides normalized in advance. Doing the same for every document, and keeping only pairs in which the second document has the larger docID, computes each of the nine partial products of the collection exactly once.

**Problem 3 (sizes).** (a) A collection of 30,000 documents has one term that occurs in half of them. Find how many partial products that term alone generates in the inverted-index method, as a count and as a fraction of all pairs. (b) Find the memory needed for a dense similarity matrix of 4-byte values for the 10,788 Reuters stories.

*Solution.* (a) The term generates 112,492,500 partial products, a quarter of the number of pairs. A term in $\mathit{df}$ documents generates one product for each pair of them, $\mathit{df}(\mathit{df} - 1)/2 = 15{,}000 \times 14{,}999 / 2 = 112{,}492{,}500$. The collection has $30{,}000 \times 29{,}999 / 2 = 449{,}985{,}000$ pairs, and the ratio is 0.250. A term in a fraction $f$ of the documents costs about $f^2$ of the full quadratic computation, which is why a few very common terms dominate the work. (b) The matrix has $10{,}788^2 = 116{,}380{,}944$ entries, and at 4 bytes each that is 465.5 megabytes. Storing only the upper triangle, the 58,185,078 pairs, would halve it. At 30,000 documents the same matrix needs $9 \times 10^8 \times 4$ bytes, the 3.6 gigabytes of the memory section.

## Shared terms set both the work and the answer

All-pairs similarity is quadratic in the number of documents, in time and, for a one-shot product, in memory. Every method that works from postings lists or a sparse product, whether the inverted index, the sparse-matrix library or the threshold-based index of Bayardo, Ma and Srikant, spends its work where documents share terms, so the most widely shared terms decide the cost: 197 words cut the Reuters products by a factor of eight, and dropping 1% of the vocabulary cut the partial products for AQUAINT-2 from 8.1 trillion to 3.7 billion. Whether setting those terms aside also changes the answer is computed on this page only for the running example. There, dropping *car* and *best*, its commonest words, changes the top pair under raw counts, from the car review and the car-loan page to the car review and the auto-insurance page. Under TF-IDF and wf-idf the top pair stays the same, though its cosine rises from 0.376 to 0.832 under TF-IDF and from 0.632 to 0.750 under wf-idf. On Reuters and AQUAINT-2 the effect on results was not measured; Elsayed, Lin and Oard (2008, §5) say it "has not yet been characterized". On the running example the winning pair under wf-idf shares words without sharing a subject.

That last point is a limit of the model, not of any implementation. The vectors record which words a document uses, and nothing about what they mean or how they relate. [[learned-sparse-retrieval|Learned Sparse Retrieval]] keeps term vectors and the inverted index but lets a trained model set the weights and add related terms a text lacks. [[vector-space-model-limits|Strengths and Limits of the Vector Space Model]] sets out what else the model assumes, where those assumptions fail, and what came after it. [[near-duplicate-detection|Near-Duplicate Detection]] and [[locality-sensitive-hashing|Locality-Sensitive Hashing]] develop the signatures that trade exactness for speed.

## References

- Bayardo, R. J., Ma, Y., and Srikant, R. (2007). Scaling up all pairs similarity search. In *Proceedings of WWW 2007*, 131–140. Authors' revised copy (21 May 2007); section numbers follow it.
- Broder, A. Z. (1997). On the resemblance and containment of documents. In *Proceedings of Compression and Complexity of Sequences 1997*, 21–29. Author's copy.
- Charikar, M. S. (2002). Similarity estimation techniques from rounding algorithms. In *Proceedings of STOC 2002*, 380–388.
- Elsayed, T., Lin, J., and Oard, D. W. (2008). Pairwise document similarity in large collections with MapReduce. In *Proceedings of ACL-08: HLT, Short Papers*, 265–268.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §6.3.1 (pp. 121–122) and §19.6 (pp. 437–441). Cambridge University Press. Online edition (2009); page numbers follow it.
