---
title: Finding Similar Documents
summary: Comparing every pair of documents in a collection with cosine similarity. Why the problem is quadratic, three implementations and their benchmarks from my course assignment, sparse matrices, inverted-index methods that skip pairs sharing no terms, and approximate methods for very large collections.
tags: information retrieval, vector space model, cosine similarity, implementation, performance
topic: vector-space-model
---

Cosine similarity is symmetric: it compares any two vectors, not only a query with a document. Comparing documents with each other supports a range of tasks. It can find duplicates and near-duplicates, suggest related articles, offer a "more like this" link, and group documents for [[text-clustering|clustering]]. The most demanding form of the task is **all-pairs similarity**: find the $k$ most similar pairs of documents in an entire collection. That was the third assignment in the course, and this article uses my solution, [HW03 on GitHub](https://github.com/mdb42/information-retrieval/tree/main/HW03), to show why the problem is hard and how much the implementation matters.

## Why all-pairs is quadratic

A collection of $N$ documents has $N(N-1)/2$ distinct pairs:

| Documents | Pairs |
|---|---|
| 1,000 | 499,500 |
| 5,000 | 12,497,500 |
| 30,000 | 449,985,000 |
| 1,000,000 | about $5 \times 10^{11}$ |

Each comparison is a [[cosine-similarity|cosine similarity]] between two sparse vectors. Multiplying the collection size by 30 multiplies the number of pairs by about 900. No amount of constant-factor optimization changes that growth, so the practical questions are how small the constant can be made, and how many of the pairs can be skipped without computing them.

## The assignment

HW03 asked for the most similar document pairs in a collection under three weighting schemes:

- **tf**: raw term frequency;
- **tf-idf**: term frequency times $\log_{10}(N/\mathit{df})$, as in [[tf-idf|TF-IDF weighting]];
- **wf-idf**: sublinear term frequency $1 + \log_{10} \mathit{tf}$ times the same IDF, as in [[tf-idf-variants|variants of TF-IDF]].

Each document's vector is weighted and its length precomputed once, so each comparison reduces to a dot product over the terms the two documents share, divided by the two stored lengths.

I wrote three implementations behind a common interface, with a factory that chooses among them at run time (see [[designing-a-modular-search-engine|designing a modular search engine]]):

- **Standard**: a single-process loop over the upper triangle of the pair matrix. Each document is stored as a dictionary of term weights. For each pair, the code intersects the two dictionaries' keys, skips pairs with no common terms, computes the dot product over the shared terms, and keeps the best $k$ pairs in a min-heap.
- **Parallel**: the same computation divided into tiles, each covering a block of documents compared against another block. Each task copies its blocks' weight vectors to a worker process, the worker returns every pair with nonzero similarity, and the parent process selects the top $k$ with a heap.
- **Sparse**: the weighted collection as a sparse matrix in compressed sparse row (CSR) format, with all pairwise cosines computed at once by scikit-learn's `cosine_similarity`, and the top $k$ selected with NumPy's `argpartition`, which finds the largest values without fully sorting.

## Benchmarks

I measured all three on collections of increasing size, on my own machine. Times are in seconds. Because the program computes all three weighting schemes on every run, each time covers three all-pairs passes plus building the model:

| Documents | Standard | Parallel | Sparse |
|---|---|---|---|
| 1,000 | 2.84 | 11.96 | 1.01 |
| 2,000 | 9.90 | 15.17 | 1.99 |
| 3,000 | 18.52 | 18.06 | 3.00 |
| 4,000 | 31.82 | 22.33 | 4.07 |
| 5,000 | 48.57 | 25.76 | 4.97 |
| 15,000 | 449.50 | 101.26 | 20.97 |
| 30,000 | 1,928.29 | 368.93 | 55.89 |

**The quadratic growth is visible.** From 1,000 to 30,000 documents, the standard implementation's time grew by a factor of 679, approaching the factor of 901 in the number of pairs.

**Parallelism has a fixed cost.** Starting worker processes, copying weight vectors to them, and returning every nonzero pair to the parent costs several seconds, so the parallel version was four times slower than the standard one at 1,000 documents. The two crossed between 2,000 and 3,000 documents, and beyond that parallelism paid off, reaching a fivefold speedup at 30,000. The factory's threshold of 2,500 documents for choosing the parallel version came from this measurement.

**Sparse matrices win twice.** The sparse implementation, running in a single process, was the fastest at every size, by a factor of 35 over the standard version at 30,000 documents and nearly 7 over the parallel one. Part of the advantage is that its arithmetic runs in compiled routines rather than a Python loop. The other part is that it does less work. Multiplying the weighted document matrix by its transpose only combines documents that share a term, so pairs with nothing in common are never visited. That is the inverted-index strategy described below, carried out by a sparse-matrix library.

## The memory wall

The sparse implementation computes the entire similarity matrix at once. Its time is excellent, but its memory grows with the number of document pairs that share at least one term. In a collection where common words survive [[stop-words|stop-word removal]], a large fraction of pairs share some term, so the "sparse" result can be nearly dense. At 30,000 documents, a dense matrix of 4-byte floats would need 3.6 gigabytes, and a nearly full sparse matrix would need more, since it stores an index alongside each value. At a million documents the dense matrix would need 4 terabytes. The time cost is quadratic, and so, unless the computation is restructured, is the memory cost. The standard remedy is to process the matrix in blocks of rows, keeping only each block's best candidates before moving on, which preserves the speed of vectorized code while bounding memory.

## Skipping pairs with the inverted index

The standard and parallel implementations consider every pair, even pairs that share no terms and whose similarity is therefore zero. They check for shared terms before computing anything, but the check itself is made for every pair. The [[inverted-index|inverted index]] lets an algorithm touch only pairs that share a term. Treat each document in turn as a query, and accumulate dot products from the postings lists of its terms, exactly as in [[computing-vector-scores|computing vector scores]]. Every pair that shares no term is never visited.

The work then depends on the postings lists rather than on $N^2$. A term with document frequency $\mathit{df}_t$ contributes a partial product to each of the roughly $\mathit{df}_t^2 / 2$ pairs of documents containing it. Rare terms cost almost nothing, while a very common term costs nearly as much as the full quadratic computation. Since common terms also have low IDF and contribute little to similarity, practical systems drop or down-weight them, accepting slightly approximate scores in exchange for a large saving.

When only pairs above a similarity threshold are wanted, much more can be skipped. Bayardo, Ma, and Srikant (2007) showed how to index only part of each vector, the part needed to guarantee that any pair above the threshold is found, so that most low-similarity pairs are never considered. Their method computes the exact answer far faster than examining all pairs.

## Approximate methods

For web-scale collections, even these methods are too slow, and systems accept approximate answers. **Locality-sensitive hashing** assigns each document short signatures chosen so that similar documents are likely to share them. Candidate pairs are then only those that share a signature, and only they are compared exactly. MinHash signatures estimate the overlap between documents' sets of word sequences, the basis of [[how-web-search-answers-a-query|near-duplicate detection]] on the web (Broder, 1997). Random-projection signatures estimate cosine similarity directly (Charikar, 2002). Both reduce the problem from all pairs to the few pairs that matter.

## What the weighting changes

The three weighting schemes find different "most similar" pairs. With raw term frequency, documents that share heavily repeated common terms look similar regardless of subject. IDF reduces the influence of terms that appear everywhere, so pairs are matched on distinctive vocabulary. Sublinear weighting further reduces the influence of any one repeated term. In a collection containing exact or near duplicates, those pairs rank at the top under every scheme, with cosine values at or near 1, which is why duplicate detection is often the first practical use of an all-pairs comparison.

## References

- Bayardo, R. J., Ma, Y., and Srikant, R. (2007). Scaling up all pairs similarity search. In *Proceedings of WWW 2007*, 131–140.
- Broder, A. Z. (1997). On the resemblance and containment of documents. In *Proceedings of Compression and Complexity of Sequences 1997*, 21–29.
- Charikar, M. S. (2002). Similarity estimation techniques from rounding algorithms. In *Proceedings of STOC 2002*, 380–388.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 6.3 and 19.6. Cambridge University Press.
