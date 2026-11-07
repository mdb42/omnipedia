---
title: Near-Duplicate Detection
summary: Finding pages whose content repeats other pages. Exact fingerprints, shingling and the Jaccard coefficient, estimating resemblance cheaply with MinHash sketches, simhash, and what the measures show on this site's own pages.
tags: information retrieval, web crawling, duplicate detection, hashing
topic: web-crawling
---

The web repeats itself. The same news story runs on dozens of sites, the same documentation is mirrored on many servers, and the same page is reachable under several URLs. Manning, Raghavan, and Schütze (2008, §19.6) cite estimates that as many as 40 percent of web pages duplicate other pages. Indexing every copy wastes storage, following the links of every copy wastes crawling, and showing every copy in a result list wastes the searcher's time, which is why [[how-web-search-answers-a-query|web search]] removes duplicates before showing results. This article describes how duplicates are found, first exact ones and then the much more common near-duplicates.

## Exact duplicates

An exact copy can be found with a **fingerprint**: a hash of the page's content, such as 64 bits of a cryptographic hash. Two pages with different fingerprints certainly differ. Two pages with the same fingerprint are, with overwhelming probability, identical. The [[crawler-architecture|crawler]]'s "content seen?" test keeps the fingerprints of all fetched pages and checks each new page against them.

Exact fingerprints are brittle. A copy that differs only in a date, an advertisement, or a navigation menu gets an entirely different hash. Broder, Glassman, Manasse, and Zweig (1997) found many such near-copies in a large web crawl, and exact matching alone misses them.

## Shingling

**Shingling** (Broder, Glassman, Manasse, and Zweig, 1997) compares documents by their overlapping word sequences. The **$k$-shingles** of a document are its sequences of $k$ consecutive words. For $k = 4$, the document *a rose is a rose is a rose* has three distinct 4-shingles: *a rose is a*, *rose is a rose*, and *is a rose is*. Each document is represented by its set of shingles, and two documents are compared with the **Jaccard coefficient** of their sets:

$$J(S_1, S_2) = \frac{\lvert S_1 \cap S_2 \rvert}{\lvert S_1 \cup S_2 \rvert}.$$

Identical documents score 1 and documents with no shingles in common score 0. Pages whose coefficient exceeds a threshold, such as 0.9, are treated as near-duplicates.

As a small example with $k = 3$, take $d_1$ = *a rose is a rose is a rose* and $d_2$ = *a rose is a flower which is a rose*. The document $d_1$ has 3 distinct shingles and $d_2$ has 7. They share 3 (*a rose is*, *rose is a*, *is a rose*), and their union has 7, so $J = 3/7 \approx 0.43$. With $k = 2$ the coefficient is $3/6 = 0.5$. Shorter shingles make documents look more alike, since short word sequences are common to many texts, and longer ones make the test stricter. Values of $k$ from about 4 to 10 words are typical.

## Estimating resemblance with MinHash

Comparing the full shingle sets of every pair of pages is out of the question for billions of pages. Broder (1997) showed how to estimate the Jaccard coefficient from a small, fixed-size **sketch** of each document.

Apply a random hash function $h$ to every shingle of both documents and take the minimum hash value of each set. The probability that the two minimums are equal is exactly the Jaccard coefficient:

$$P\left[\min_{s \in S_1} h(s) = \min_{s \in S_2} h(s)\right] = J(S_1, S_2).$$

The reason is that the shingle with the smallest hash in the union $S_1 \cup S_2$ is equally likely to be any element of the union. The two minimums agree exactly when that shingle lies in the intersection, which happens with probability $\lvert S_1 \cap S_2 \rvert / \lvert S_1 \cup S_2 \rvert$.

With one hash function, the estimate is either 0 or 1. With $m$ independent hash functions, the sketch of a document is its $m$ minimum values, and the fraction of positions where two sketches agree estimates $J$, with a standard error of about $\sqrt{J(1-J)/m}$. Manning, Raghavan, and Schütze (2008, §19.6) use sketches of 200 values. A page of thousands of words is reduced to 200 numbers, and comparing two pages costs 200 comparisons regardless of their length.

Even with sketches, comparing all pairs is quadratic. Large systems avoid it by grouping sketches that share values, for example by sorting on each sketch position or by hashing groups of positions together, so that only pages likely to be similar are compared at all. Hashing groups of sketch positions together is a form of **locality-sensitive hashing**.

## Simhash

A different fingerprint, **simhash** (Charikar, 2002), maps each document's weighted features to a single short bit string in such a way that documents with high cosine similarity get strings that differ in few bits. Manku, Jain, and Das Sarma (2007) used 64-bit simhash fingerprints to detect near-duplicates among 8 billion web pages, treating two pages as near-duplicates if their fingerprints differed in at most 3 bit positions. A single 64-bit fingerprint per page is far more compact than a sketch of 200 values, at the cost of a coarser measure of similarity.

## Duplicates on this site

The pages fetched in the [[crawler-architecture|crawl of this site]] were tested the same way. No two of the 82 pages, crawled before this topic was written, had the same exact fingerprint. For 2,000 randomly sampled pairs of pages, out of 3,321 possible, the 4-shingle Jaccard coefficient was:

| Text compared | Mean | Maximum |
|---|---|---|
| Whole page, including navigation and footer | 0.007 | 0.042 |
| Main content only | 0.005 | 0.036 |

The site has no near-duplicates, as expected for a set of distinct articles. The most similar sampled pair was two topic pages, Boolean Retrieval and Text Processing and Indexing, which share structural phrases such as their section headings. Their exact coefficient on main content was 0.036, and a 200-value MinHash sketch estimated it as 0.045, within the expected error of about 0.013.

The navigation and footer raised the similarity of pairs only slightly on average, because they are short compared with the articles. On sites with long menus, sidebars, and footers and short main content, such as product listings, shared boilerplate can make unrelated pages look alike. Extracting the main content before fingerprinting is then important, and it is also the basis of the change detection in [[monitoring-websites|monitoring websites]].

## References

- Broder, A. Z. (1997). On the resemblance and containment of documents. In *Proceedings of Compression and Complexity of Sequences 1997*, 21–29. IEEE.
- Broder, A. Z., Glassman, S. C., Manasse, M. S., and Zweig, G. (1997). Syntactic clustering of the web. *Computer Networks and ISDN Systems*, 29(8–13), 1157–1166.
- Charikar, M. S. (2002). Similarity estimation techniques from rounding algorithms. In *Proceedings of STOC 2002*, 380–388.
- Manku, G. S., Jain, A., and Das Sarma, A. (2007). Detecting near-duplicates for web crawling. In *Proceedings of WWW 2007*, 141–150.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 19.6. Cambridge University Press.
